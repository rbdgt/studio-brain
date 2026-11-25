"""Reading and writing one rig: the same file the validator, the runbook and the agent read.

Phase 4, slice 1b (ROADMAP.md). A rig is a **fact**, so it is written through
`SetupConfiguration` and never from a hand-built dict - and it is written in the file's own
style, because a writer with opinions turns 295 carefully grouped lines into 1,200 and no
diff is reviewable any more.

What a save guarantees:

- the document is the schema model (`model_dump(by_alias=True, exclude_none=True)`), so
  `from`/`to` survive and only deltas are stored;
- **no new error**: the candidate is judged against the file it replaces, and a write that
  would introduce an error is refused (pre-existing errors never block an unrelated edit);
- **no stale overwrite**: a save names the timestamp it read, so a canvas tab cannot silently
  eat an edit made in a text editor;
- **no partial file**: temp file + `os.replace`.

Style, in one place: a mapping whose values are all scalars stays on one line
(`- {id: midi_1, ...}` - that is how the 122 Drehbank knobs stay 122 lines), `settings:` is a
block, empty blocks are printed because an explicit empty block is unambiguous for a machine
reader, and connections are grouped under `# --- <signal>` headings so the file stays
scannable. Prose comments a human wrote cannot be preserved - PyYAML drops comments - so facts
belong in fields, and `notes:` is the place for the paragraph that used to be a comment.

    python setupfile.py --setup fsh_live --check    # is the file in canonical form? (exit 1 = no)
    python setupfile.py --setup fsh_live --write    # rewrite it in canonical form
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any, Optional

import yaml

from schema import SetupConfiguration
from validation import (
    Finding,
    load_device_classes,
    load_inventory,
    owned_cable_rows,
    validate_configuration,
)

ROOT = Path(__file__).resolve().parent
SCHEMA_COMMENT = "# yaml-language-server: $schema=../schemas/setup.schema.json"
#: A crash mid-write must never leave half a rig: write a sibling, then replace.
TEMP_SUFFIX = ".tmp"
#: Wide enough that a control or a connection is never wrapped onto a second line.
WIDTH = 1000


class SetupFileError(Exception):
    """The rig cannot be written: it would add an error, or it changed under us."""


class SetupFileChanged(SetupFileError):
    """Somebody edited the file after this session read it."""


class _CompactDumper(yaml.SafeDumper):
    """Default block style is what turns a compact rig into a thousand lines."""

    def increase_indent(self, flow: bool = False, indentless: bool = False) -> None:
        """Indent block sequences under their key (`  - unit_id: ...`), as the rig files do.

        PyYAML writes a sequence flush with its key by default, which re-indents every
        participant and every control on a rewrite - a diff of hundreds of lines for a change
        that moved nothing.
        """
        return super().increase_indent(flow, False)


class _Block(dict):
    """A mapping the writer keeps in block style: `settings` reads better as one delta per line."""


def _flat(value: Any) -> bool:
    """True for a scalar, or a list of scalars - the things that fit on one line."""
    if isinstance(value, dict):
        return False
    if isinstance(value, (list, tuple)):
        return all(not isinstance(item, (dict, list, tuple)) for item in value)
    return True


def _represent_mapping(dumper: yaml.SafeDumper, value: dict) -> yaml.nodes.Node:
    """One line per control/connection; a block as soon as a mapping or a list of mappings is inside."""
    flow = all(_flat(item) for item in value.values())
    return dumper.represent_mapping("tag:yaml.org,2002:map", value, flow_style=flow)


def _represent_float(dumper: yaml.SafeDumper, value: float) -> yaml.nodes.Node:
    """`bpm: 145` and `x: 420` instead of `145.0` - an integral float is an integer to a reader."""
    return dumper.represent_int(int(value)) if value.is_integer() else dumper.represent_float(value)


_CompactDumper.add_representer(dict, _represent_mapping)
_CompactDumper.add_representer(_Block, lambda dumper, value: dumper.represent_mapping(
    "tag:yaml.org,2002:map", value, flow_style=False
))
_CompactDumper.add_representer(float, _represent_float)


def document(setup: SetupConfiguration) -> dict[str, Any]:
    """The rig as plain data, built by the model: aliases, no nulls, deltas only."""
    return setup.model_dump(by_alias=True, exclude_none=True)


def _settings_as_blocks(data: dict[str, Any]) -> dict[str, Any]:
    """`settings` stays one delta per line; every other mapping follows the flat/block rule."""
    for participant in data.get("participants") or []:
        if isinstance(participant.get("settings"), dict):
            participant["settings"] = _Block(participant["settings"])
    return data


def _headings(text: str, setup: SetupConfiguration) -> str:
    """`  # --- midi` before each run of connections, so the file keeps its group markers.

    The writer cannot restore the prose headings a human wrote (PyYAML drops comments), so it
    re-emits the only grouping that is in the data: the signal a connection carries.
    """
    lines = text.splitlines()
    previous: Optional[str] = None
    for connection in setup.connections:
        if connection.signal == previous:
            continue
        previous = connection.signal
        anchor = f"  - {{id: {connection.id},"
        for index, line in enumerate(lines):
            if line.startswith(anchor):
                lines.insert(index, f"  # --- {connection.signal}")
                break
        else:  # pragma: no cover - a rendered connection is always found
            raise SetupFileError(f"{setup.setup_id}: rendered output lost connection {connection.id!r}")
    return "\n".join(lines) + "\n"


def render(setup: SetupConfiguration) -> str:
    """The rig as the text this project writes: schema pointer, compact style, signal headings."""
    dumped = yaml.dump(
        _settings_as_blocks(document(setup)),
        sort_keys=False,
        allow_unicode=True,
        Dumper=_CompactDumper,
        width=WIDTH,
    )
    return SCHEMA_COMMENT + "\n" + _headings(dumped, setup)


def load(path: Path) -> tuple[SetupConfiguration, float]:
    """Read a rig and the timestamp it had, so a later save can refuse a stale overwrite."""
    text = path.read_text(encoding="utf-8")
    setup = SetupConfiguration.model_validate(yaml.safe_load(text) or {})
    return setup, path.stat().st_mtime


def _moved(actual: float, expected: float) -> bool:
    """Timestamps come from the same filesystem record; this only absorbs float noise."""
    return abs(actual - expected) > 1e-6


def atomic_write(path: Path, text: str) -> Path:
    """Write beside `path`, then replace it: a crash can never leave half a file behind.

    The one way this project puts text on disk, so a rig and its layout cannot disagree about
    what "saved" means.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + TEMP_SUFFIX)
    temporary.write_text(text, encoding="utf-8", newline="\n")
    os.replace(temporary, path)
    return path


def save(path: Path, setup: SetupConfiguration, *, expected_mtime: Optional[float] = None) -> Path:
    """Write the rig atomically, refusing to overwrite a file that moved since it was read."""
    if expected_mtime is not None and path.exists() and _moved(path.stat().st_mtime, expected_mtime):
        raise SetupFileChanged(f"{path.name} changed on disk since it was read - reload before saving")
    return atomic_write(path, render(setup))


def _finding_key(finding: Finding) -> tuple[str, str, str, str]:
    """What makes an error "the same one": its code and the object it names, never its wording."""
    return (finding.code, finding.unit_id or "", finding.connection_id or "", finding.setting or "")


def new_errors(before: SetupConfiguration, after: SetupConfiguration, *, root: Path = ROOT) -> list[Finding]:
    """The errors the candidate *adds*. A write may never make a rig worse, nor have to fix it."""
    devices, _device_problems = load_device_classes(root)
    inventory, _inventory_problem = load_inventory(root)
    units = {unit.unit_id: unit for unit in inventory.units} if inventory is not None else {}
    cables = owned_cable_rows(inventory)

    def errors(setup: SetupConfiguration) -> list[Finding]:
        return validate_configuration(setup, devices, units, allow_new_gear=False, cables=cables).errors

    known = {_finding_key(finding) for finding in errors(before)}
    return [finding for finding in errors(after) if _finding_key(finding) not in known]


def write(
    path: Path,
    before: SetupConfiguration,
    after: SetupConfiguration,
    *,
    root: Path = ROOT,
    expected_mtime: Optional[float] = None,
) -> Path:
    """The one way a rig is written: no new error, no stale overwrite, no partial file."""
    problems = new_errors(before, after, root=root)
    if problems:
        raise SetupFileError("; ".join(f"{finding.code}: {finding.message}" for finding in problems))
    return save(path, after, expected_mtime=expected_mtime)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Write one rig in canonical form.")
    parser.add_argument("--setup", required=True, help="setup_id or path to a setup YAML")
    parser.add_argument("--root", default=str(ROOT), help="repository root to read from")
    parser.add_argument("--write", action="store_true", help="rewrite the file (default: report only)")
    parser.add_argument("--check", action="store_true", help="exit 1 unless the file is already canonical")
    args = parser.parse_args(argv)

    root = Path(args.root)
    path = Path(args.setup)
    if not path.is_file():
        path = root / "setups" / f"{args.setup}.yaml"
    if not path.is_file():
        print(f"error: no setup at {args.setup!r}")
        return 1

    setup, stamp = load(path)
    canonical = render(setup)
    current = path.read_text(encoding="utf-8")
    if current == canonical:
        print(
            f"{setup.setup_id}: canonical "
            f"({len(current.splitlines())} lines, {len(setup.connections)} connections)"
        )
        return 0
    if args.write:
        # Re-rendering the same rig cannot add an error, so this is the one path that skips the
        # guard: `write()` exists for edits, which is where a new error could appear.
        save(path, setup, expected_mtime=stamp)
        print(
            f"{setup.setup_id}: rewritten "
            f"({len(current.splitlines())} -> {len(canonical.splitlines())} lines)"
        )
        return 0
    print(
        f"{setup.setup_id}: NOT canonical "
        f"({len(current.splitlines())} -> {len(canonical.splitlines())} lines)"
    )
    return 1 if args.check else 0


if __name__ == "__main__":
    raise SystemExit(main())

