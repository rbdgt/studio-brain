"""Creating a device class - layer 1 - so gear can be onboarded without editing YAML.

ROADMAP phase 7, owner decision 2026-11-24: *a stranger's gear must be addable without editing
YAML, or the tool is only for its author*. `builder` assembles the document (it is the merge layer
that keeps every block a form cannot edit), `schema.DeviceDefinition` judges it, and this module
decides only what a **file** needs: an id that can be a file name, at least one port, and a refusal
that never overwrites a class.

What it deliberately does not do: rewrite an existing class. The hand-written classes carry prose
and formatting a dump would destroy, and enriching one stays the builder's (or an agent's) job -
`new_device` is the door a machine *comes in* through.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from pydantic import ValidationError

import ids
from atomicfile import atomic_write
from builder import build_device_document, render_device_yaml
from schema import DeviceDefinition

ROOT = Path(__file__).resolve().parent
#: What a class id may look like: it is a file name, a `device_id` in the inventory, and prose.
DEVICE_ID_HINT = "lowercase letters, digits and underscores, starting with a letter (e.g. acme_thing)"
#: A slug that would start with a digit cannot start a file name, so it gets a prefix.
SLUG_PREFIX = "dev_"


class DeviceFileError(Exception):
    """The class cannot be created: it needs a name, a port, or a file name that is still free."""

    #: A refusal is the request's fault; the one exception is a missing class, which is not raised here.
    status = 400


def device_id_from(manufacturer: object, model: object) -> str:
    """The id a maker and a model suggest: `ZOOM` + `L6max` -> `zoom_l6max`."""
    return ids.slug(manufacturer, model, prefix=SLUG_PREFIX)


def is_device_id(text: object) -> bool:
    """True when `text` can name a class file - never a template (`_example.yaml`) or a digit."""
    return ids.is_token(text)


def _first_message(problem: ValidationError) -> str:
    """`ports.0.connector: Input should be ...` - a refusal a person can act on."""
    first = problem.errors()[0]
    location = ".".join(str(part) for part in first.get("loc", ()))
    message = str(first.get("msg", "invalid"))
    return f"{location}: {message}" if location else message


def new_device(
    identity: Any,
    ports: Any,
    *,
    device_id: object = None,
    power: Optional[dict[str, Any]] = None,
    root: Path = ROOT,
) -> tuple[Path, DeviceDefinition]:
    """Create `devices/<device_id>.yaml` from what the owner typed about one machine.

    Refusals, in the order a person meets them: a manufacturer and a model, at least one port (a
    class with none is schema-legal but unplannable), an id that can be a file name, and an id that
    is not already taken. `power` is written only when it is stated; every other block stays absent,
    because a class may never carry a spec nobody was told.
    """
    if not isinstance(identity, dict):
        raise DeviceFileError("identity must be an object with a manufacturer and a model")
    for field in ("manufacturer", "model"):
        value = identity.get(field)
        if not isinstance(value, str) or not value.strip():
            raise DeviceFileError(f"a class needs a {field}")
    if not isinstance(ports, list) or not ports:
        raise DeviceFileError(
            "a class needs at least one port - a machine with no jack cannot be patched or planned"
        )
    identifier = device_id if device_id is not None else device_id_from(identity["manufacturer"], identity["model"])
    if not is_device_id(identifier):
        raise DeviceFileError(f"{identifier!r} cannot name a class - use {DEVICE_ID_HINT}")
    path = root / "devices" / f"{identifier}.yaml"
    if path.exists():
        raise DeviceFileError(
            f"devices/{identifier}.yaml already exists - edit that class, do not re-add the machine"
        )

    document = build_device_document({}, identity=identity, ports=ports)
    if power is not None:
        # `power` is a preserved block for the builder's form, so it is applied after the merge
        # rather than through it - and only when the owner actually stated something.
        document["power"] = power
    try:
        text = render_device_yaml(document)
        device = DeviceDefinition.model_validate(document)
    except ValidationError as problem:
        raise DeviceFileError(f"{identifier}: {_first_message(problem)}") from problem
    atomic_write(path, text)
    return path, device


if __name__ == "__main__":  # pragma: no cover - a convenience, not a second interface
    raise SystemExit("devicefile is a library: create classes through the canvas or `app.py`")
