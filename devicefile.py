"""Creating a device class - layer 1 - so gear can be onboarded without editing YAML.

ROADMAP phase 7, owner decision 2026-11-24: *a stranger's gear must be addable without editing
YAML, or the tool is only for its author*. `builder` assembles the document (it is the merge layer
that keeps every block a form cannot edit), `schema.DeviceDefinition` judges it, and this module
decides only what a **file** needs: an id that can be a file name, at least one port, and a refusal
that never overwrites a class.

What it does with an existing class: **rewrites it, in canonical form, and only that.** Until item
106(b) this module refused - "the hand-written classes carry prose and formatting a dump would
destroy". That reason is gone: the prose lives in `notes` as data now, and what a dump still cannot
carry is *comments*, which is why a real class may carry exactly one (line 1, the schema pointer) and
a test enforces it. `rewrite()` is the seam a `PATCH /api/devices/{id}` will sit on, so the canvas
and the files cannot disagree about what a class looks like.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Optional

import yaml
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


def render(document: dict[str, Any]) -> str:
    """One class document as its canonical file text - the only renderer, shared with `PATCH`.

    Validation is not optional here: `builder.render_device_yaml` judges the document before it
    renders, so text can never exist that the schema would refuse.
    """
    return render_device_yaml(document)


def rewrite(path: Path, document: dict[str, Any]) -> Path:
    """Rewrite an existing class in canonical form, atomically. Returns `path`.

    A class is not a draft: a half-written one is a studio that no longer loads, so the write goes
    through `atomicfile` exactly like `new_device` and `setupfile` do.
    """
    atomic_write(path, render(document))
    return path


def canonicalise(targets: list[Path]) -> list[Path]:
    """Rewrite every class under `targets` (a file or a directory) in canonical form.

    This is the remedy a failing canonical-form test names, and it exists so that message is true.
    `_example.yaml` is skipped: it is the hand-authored template, the one file allowed to look
    hand-written.
    """
    rewritten: list[Path] = []
    for target in targets:
        files = sorted(target.glob("*.yaml")) if target.is_dir() else [target]
        for path in files:
            if path.name.startswith("_"):
                continue
            before = path.read_text(encoding="utf-8")
            document = yaml.safe_load(before) or {}
            if render(document) != before:
                rewrite(path, document)
                rewritten.append(path)
    return rewritten


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Render device classes in canonical form.")
    parser.add_argument(
        "--canonicalise",
        nargs="+",
        required=True,
        metavar="PATH",
        help="class files, or directories of them; `devices` is the usual target",
    )
    args = parser.parse_args(argv)
    rewritten = canonicalise([Path(item) for item in args.canonicalise])
    for path in rewritten:
        print(f"canonicalised {path}")
    print(f"{len(rewritten)} file(s) rewritten")
    return 0


if __name__ == "__main__":  # pragma: no cover - a convenience, not a second interface
    raise SystemExit(main())
