"""Writing layer 2: the units that exist, and the rig the room currently carries.

`inventory.yaml` is the owner's file - comments, serials and paid prices live in it - so every
operation here edits **text**, never a re-dump, and then proves that only the thing it meant to
change changed: `add_unit` appends one block inside `units:`, `set_active_setup` rewrites one line.
Both results are parsed back through `schema.Inventory` before they reach the disk, because a broken
inventory is a studio that no longer loads.

A unit is existence, not configuration: `unit_id` + `device_id` + what the owner says. How a machine
is configured belongs to `setups/<setup_id>.yaml`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import ValidationError

import ids
from atomicfile import atomic_write
from schema import Inventory

ROOT = Path(__file__).resolve().parent
#: A unit id is a YAML key people quote, so it has the same shape as a rig id.
UNIT_ID_HINT = "lowercase letters, digits and underscores, starting with a letter (e.g. acme_thing_1)"

#: The line that names the rig the room currently carries.
ACTIVE_SETUP_LINE = re.compile(r"^active_setup:[^\n]*$", re.MULTILINE)
#: Where a missing `active_setup` line is inserted: just above the first key that holds data.
ACTIVE_SETUP_ANCHOR = re.compile(r"^(?:units|cables):", re.MULTILINE)
#: The list form, which has no block to append a unit to.
EMPTY_UNITS = re.compile(r"^units:\s*\[\s*\]\s*$", re.MULTILINE)
#: The first key after the last unit: a unit appended below it is not a unit at all.
CABLES_KEY = re.compile(r"^cables:", re.MULTILINE)


class InventoryFileError(Exception):
    """The inventory cannot be written as asked - a refusal that writes nothing."""

    status = 400


class UnknownClass(InventoryFileError):
    """A unit may not point at a class that does not exist - a 404, not a malformed request."""

    status = 404


def is_unit_id(text: object) -> bool:
    """True when `text` can name a unit."""
    return ids.is_token(text)


def _committed(path: Path, text: str, updated: str, expected: dict[str, Any]) -> bool:
    """Write `updated` only when it parses and says exactly what the caller meant."""
    if updated == text:
        return False
    after = yaml.safe_load(updated) or {}
    try:
        Inventory.model_validate(after)
    except ValidationError as problem:
        raise InventoryFileError(
            f"inventory.yaml: the edit would not load - {problem.error_count()} error(s)"
        ) from problem
    if after != expected:
        raise InventoryFileError("inventory.yaml: the edit changed more than it meant to")
    atomic_write(path, updated)
    return True


def _next_unit_id(device_id: str, taken: set[str]) -> str:
    """`<device_id>_<n>` at the next free integer - the shape the file already uses."""
    numbers = [
        int(item[len(device_id) + 1 :])
        for item in taken
        if item.startswith(f"{device_id}_") and item[len(device_id) + 1 :].isdigit()
    ]
    candidate = max(numbers, default=0) + 1
    while f"{device_id}_{candidate}" in taken:
        candidate += 1
    return f"{device_id}_{candidate}"

def _unit_block(values: dict[str, Any]) -> list[str]:
    """The block as this file writes units: the two ids quoted, one field per line."""
    block = [
        f'  - unit_id: {json.dumps(values["unit_id"], ensure_ascii=False)}',
        f'    device_id: {json.dumps(values["device_id"], ensure_ascii=False)}',
        f'    owned: {"true" if values["owned"] else "false"}',
    ]
    for field in ("label", "notes"):
        if values.get(field):
            block.append(f'    {field}: {json.dumps(values[field], ensure_ascii=False)}')
    return block


def _insert_unit(text: str, block: list[str]) -> str:
    """Put the block inside `units:`, above the comment header that introduces `cables:`."""
    lines = text.splitlines()
    newline = "\n" if text.endswith("\n") else ""

    empty = next((index for index, line in enumerate(lines) if EMPTY_UNITS.match(line)), None)
    if empty is not None:
        lines[empty : empty + 1] = ["units:", *block]
        return "\n".join(lines) + newline

    cables = next((index for index, line in enumerate(lines) if CABLES_KEY.match(line)), None)
    anchor = len(lines) if cables is None else cables
    while anchor > 0 and (
        not lines[anchor - 1].strip() or lines[anchor - 1].lstrip().startswith("#")
    ):
        anchor -= 1  # a comment block introduces what follows it, so it belongs to `cables:`
    lines[anchor:anchor] = ["", *block]
    return "\n".join(lines) + newline

def add_unit(
    device_id: object,
    *,
    unit_id: object = None,
    label: Optional[str] = None,
    owned: bool = True,
    notes: Optional[str] = None,
    root: Path = ROOT,
) -> str:
    """Add one machine to the gear pool and return its `unit_id`.

    The class must exist, because a unit is an *instance* of one (`UnknownClass`, a 404). The id is
    derived as `<device_id>_<n>` unless one is given, and a duplicate is refused rather than
    suffixed. `owned` defaults to True: a wizard is told about gear the owner has, while an unowned
    row is the planning case - which stays possible by asking for it.
    """
    if not ids.is_token(device_id):
        raise InventoryFileError(f"{device_id!r} cannot name a class - it is not a device_id")
    if not (root / "devices" / f"{device_id}.yaml").is_file():
        raise UnknownClass(f"no device class {device_id!r} in devices/ - create it before its unit")

    path = root / "inventory.yaml"
    if not path.is_file():
        raise InventoryFileError("inventory.yaml does not exist - a studio needs its gear pool")
    text = path.read_text(encoding="utf-8")
    before = yaml.safe_load(text) or {}
    units = list(before.get("units") or [])
    taken = {str(unit.get("unit_id")) for unit in units if isinstance(unit, dict)}

    identifier = unit_id if unit_id is not None else _next_unit_id(str(device_id), taken)
    if not is_unit_id(identifier):
        raise InventoryFileError(f"{identifier!r} cannot name a unit - use {UNIT_ID_HINT}")
    if identifier in taken:
        raise InventoryFileError(f"{identifier} already exists in inventory.yaml - choose another id")

    values: dict[str, Any] = {"unit_id": identifier, "device_id": device_id, "owned": bool(owned)}
    if label:
        values["label"] = label.strip()
    if notes:
        values["notes"] = notes.strip()

    updated = _insert_unit(text, _unit_block(values))
    expected = dict(before)
    expected["units"] = [*units, values]
    _committed(path, text, updated, expected)
    return identifier


def active_setup(root: Path = ROOT) -> Optional[str]:
    """`inventory.yaml -> active_setup`, or `None` when nothing (or no inventory) says."""
    path = root / "inventory.yaml"
    if not path.is_file():
        return None
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    value = document.get("active_setup")
    return value if isinstance(value, str) else None


def set_active_setup(setup_id: Optional[str], *, root: Path = ROOT) -> bool:
    """Point `inventory.yaml -> active_setup` at one rig, or clear it with `None`.

    The inventory is the owner's file, so exactly one line is rewritten and everything else is
    preserved verbatim, then parsed back through `Inventory` before it is written. Clearing is
    spelled `null`, never a missing key: a dangling id is the very thing this operation exists to
    prevent. Returns True when the file changed.
    """
    path = root / "inventory.yaml"
    if not path.is_file():
        return False
    if setup_id is not None and not ids.is_token(setup_id):
        raise InventoryFileError(f"{setup_id!r} cannot name a rig - it is not a setup_id")
    text = path.read_text(encoding="utf-8")
    line = yaml.safe_dump({"active_setup": setup_id}, sort_keys=False, allow_unicode=True).rstrip("\n")
    if ACTIVE_SETUP_LINE.search(text):
        updated = ACTIVE_SETUP_LINE.sub(line, text, count=1)
    elif setup_id is None:
        return False  # a missing key already means "nothing is active"
    else:
        anchor = ACTIVE_SETUP_ANCHOR.search(text)
        if anchor is not None:
            updated = text[: anchor.start()] + line + "\n" + text[anchor.start() :]
        else:
            updated = text + ("" if text.endswith("\n") else "\n") + line + "\n"

    expected = dict(yaml.safe_load(text) or {})
    expected["active_setup"] = setup_id
    return _committed(path, text, updated, expected)
