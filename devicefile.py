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
a test enforces it.

Three seams, one writer: `new_device()` creates a class, `patch_device()` edits one through
`builder.build_device_document` (so a form keeps every block it cannot edit), and `rewrite()` is the
canonical form they both produce. `PATCH /api/devices/{id}` sits on `patch_device`, so the canvas and
the files cannot disagree about what a class looks like.
"""

from __future__ import annotations

import argparse
import hashlib
import threading
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import ValidationError

import ids
from atomicfile import atomic_write
from builder import FORM_KEYS, build_device_document, render_device_yaml
from schema import DeviceDefinition

ROOT = Path(__file__).resolve().parent
#: What a class id may look like: it is a file name, a `device_id` in the inventory, and prose.
DEVICE_ID_HINT = "lowercase letters, digits and underscores, starting with a letter (e.g. acme_thing)"
#: A slug that would start with a digit cannot start a file name, so it gets a prefix.
SLUG_PREFIX = "dev_"
#: The sections a form may edit. Everything else - `power`, `parts`, `part_settings`,
#: `port_settings`, `configurable_settings`, `channel_model`, `routing` - is kept verbatim: a CC map,
#: a part layout or a price is not something a browser form has any business rewriting.
EDITABLE_SECTIONS = ("identity", "ports", "notes")
#: Every section `builder.build_device_document` understands. A section the form did not touch is
#: passed back from the file, so the builder re-merges it onto itself instead of dropping it (`None`
#: means "remove this block", which is right for a form field and wrong for a block nobody opened).
FORM_SECTIONS = tuple(key for key in FORM_KEYS if key != "schema_version")
#: One lock for read-merge-write on a class, so two `PATCH`es cannot both pass the fingerprint check.
DEVICE_LOCK = threading.Lock()


class DeviceFileError(Exception):
    """The class cannot be created: it needs a name, a port, or a file name that is still free."""

    #: A refusal is the request's fault; the one exception is a missing class, which is not raised here.
    status = 400


class DeviceFileNotFound(DeviceFileError):
    """The class a caller named is not on disk - a 404, not a malformed request."""

    status = 404


class DeviceFileChanged(DeviceFileError):
    """Somebody edited the class after this session read it - the write would undo that edit."""

    status = 409

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.hint = {"reload": True}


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


def save_document(path: Path, document: dict[str, Any]) -> Path:
    """Save a class a form composed: canonical, validated, and atomic. Returns `path`.

    The Streamlit builder used to render text itself and call `Path.write_text`, so its save was
    neither atomic (a crash mid-write left half a class) nor name-checked. Both belong to the one
    writer, which is why this exists and `rewrite` delegates to it.
    """
    atomic_write(path, render(document))
    return path


def path_from_filename(name: object, root: Path = ROOT) -> Path:
    """`devices/<id>.yaml` from a file name a form supplied - refusing a path.

    The builder form's target filename is free text, so it is checked before it ever meets `Path`:
    an optional `.yaml` suffix is dropped, and the stem must be a device id, so a typed
    `../../x` cannot walk out of `devices/`.
    """
    text = str(name or "").strip()
    if text.lower().endswith(".yaml"):
        text = text[: -len(".yaml")]
    return document_path(text, root)


def rewrite(path: Path, document: dict[str, Any]) -> Path:
    """Rewrite an existing class in canonical form, atomically. Returns `path`.

    A class is not a draft: a half-written one is a studio that no longer loads, so the write goes
    through `atomicfile` exactly like `new_device` and `setupfile` do.
    """
    return save_document(path, document)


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


def document_path(device_id: object, root: Path = ROOT) -> Path:
    """`devices/<device_id>.yaml`, refusing anything that is not an id.

    A `device_id` arrives from a URL, so it is checked with the same rule a file name needs before it
    ever meets `Path`: an id cannot walk out of `devices/`.
    """
    if not is_device_id(device_id):
        raise DeviceFileError(f"{device_id!r} cannot name a class - use {DEVICE_ID_HINT}")
    return root / "devices" / f"{device_id}.yaml"


def fingerprint(text: str) -> str:
    """What a class file's content hashes to - the token a `PATCH` must still be talking about.

    A content hash, not an mtime: a canvas holding an old picture of a class cannot overwrite an edit
    somebody made in an editor since, and it costs nothing to compute.
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def preserved_keys(document: dict[str, Any]) -> list[str]:
    """The blocks this form does not edit and the writer therefore keeps verbatim."""
    # `schema_version` is kept by the writer too, but it is a pointer, not something a person reads.
    return [key for key in document if key != "schema_version" and key not in EDITABLE_SECTIONS]


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError as problem:
        raise DeviceFileNotFound(f"{path.parent.name}/{path.name} does not exist") from problem


def load_document(device_id: object, *, root: Path = ROOT) -> tuple[dict[str, Any], str]:
    """One class as it is on disk right now, with the fingerprint a later write must still match."""
    path = document_path(device_id, root)
    text = _read(path)
    document = yaml.safe_load(text) or {}
    if not isinstance(document, dict):
        raise DeviceFileError(f"devices/{path.name} is not a class document")
    return document, fingerprint(text)


def load_class(device_id: object, *, root: Path = ROOT) -> tuple[dict[str, Any], str, list[str]]:
    """The form payload as data: the editable sections, the fingerprint, and what is kept verbatim.

    Only the three sections a form may edit are handed out. A CC map or a price band is not part of
    the picture a browser gets, so it cannot be sent back either.
    """
    document, stamp = load_document(device_id, root=root)
    editable = {key: document.get(key) for key in EDITABLE_SECTIONS}
    return editable, stamp, preserved_keys(document)


def _merged(loaded: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """The document a patch produces: `changes` applied, every other section re-merged from the file.

    The guard is the point. `builder` removes a section whose value is `None` - correct for a form
    field, catastrophic for a block nobody opened - so a section the patch does not name must come out
    exactly as the builder would have written it without this patch. Otherwise the write is refused.
    """
    baseline = build_device_document(loaded, **{key: loaded.get(key) for key in FORM_SECTIONS})
    document = build_device_document(
        loaded,
        **{key: changes[key] if key in changes else loaded.get(key) for key in FORM_SECTIONS},
    )
    for key in FORM_SECTIONS:
        if key in changes:
            continue
        if document.get(key) != baseline.get(key):
            raise DeviceFileError(
                f"a patch of {', '.join(sorted(changes))} would have altered {key!r}, "
                "which this form does not edit - refusing to write"
            )
    return document


def patch_device(
    device_id: object,
    changes: Any,
    *,
    expected: Optional[str] = None,
    root: Path = ROOT,
) -> tuple[Path, DeviceDefinition, dict[str, Any]]:
    """Rewrite one class from what a form changed, in canonical form. `expected` is its fingerprint.

    What it refuses is the rule set: a section this form does not edit (a CC map, a part layout, a
    price band, an id - all of them a YAML job), a class left with no ports, a document the schema
    would not accept, a class that is not there, and a file somebody else has changed since it was
    read. What it does **not** do is guess: an absent section is re-read from the file and kept.
    """
    if not isinstance(changes, dict):
        raise DeviceFileError("body must be a JSON object of sections")
    unknown = sorted(str(key) for key in changes if key not in EDITABLE_SECTIONS)
    if unknown:
        raise DeviceFileError(
            f"this form edits {', '.join(EDITABLE_SECTIONS)} - not {', '.join(unknown)}. "
            "Every other block is kept verbatim (a CC map, parts, settings and prices are a YAML "
            "job), and a class id is never renamed because the inventory points at it."
        )
    if "ports" in changes:
        ports = changes["ports"]
        if not isinstance(ports, list) or not ports:
            raise DeviceFileError(
                "a class needs at least one port - a machine with no jack cannot be patched or planned"
            )
    if "identity" in changes and not isinstance(changes["identity"], dict):
        raise DeviceFileError("identity must be an object with a manufacturer and a model")

    with DEVICE_LOCK:
        path = document_path(device_id, root)
        text = _read(path)
        if expected is not None and expected != fingerprint(text):
            raise DeviceFileChanged(
                f"devices/{path.name} changed on disk since it was read - reload before saving"
            )
        loaded = yaml.safe_load(text) or {}
        if not isinstance(loaded, dict):
            raise DeviceFileError(f"devices/{path.name} is not a class document")
        if "identity" not in changes and not isinstance(loaded.get("identity"), dict):
            raise DeviceFileError(
                f"devices/{path.name} has no identity block to keep - fix it by hand"
            )
        try:
            document = _merged(loaded, changes)
            rewritten = render(document)
        except ValidationError as problem:
            raise DeviceFileError(f"{path.stem}: {_first_message(problem)}") from problem
        atomic_write(path, rewritten)

    device = DeviceDefinition.model_validate(document)
    return path, device, {
        "device_id": path.stem,
        "fingerprint": fingerprint(rewritten),
        "changed": sorted(str(key) for key in changes),
        "preserved": preserved_keys(document),
    }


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
