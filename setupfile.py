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
import re
from pathlib import Path
from typing import Any, Optional

import yaml

import cablebox
from pydantic import ValidationError

from schema import Inventory, SetupConfiguration, SetupConnection, SetupLayout, SetupParticipant
from validation import (
    LAYOUT_SUFFIX,
    Finding,
    Layers,
    Report,
    as_bool,
    as_int,
    declared_setting,
    load_layers,
    port_link_ok,
    resolved_settings,
    setting_default,
    validate_configuration,
    value_is_legal,
)

ROOT = Path(__file__).resolve().parent
SCHEMA_COMMENT = "# yaml-language-server: $schema=../schemas/setup.schema.json"
#: A crash mid-write must never leave half a rig: write a sibling, then replace.
TEMP_SUFFIX = ".tmp"
#: Wide enough that a control or a connection is never wrapped onto a second line.
WIDTH = 1000


class SetupFileError(Exception):
    """The rig cannot be written: it would add an error, or it changed under us.

    `findings` carries the errors a refused write would have introduced, and `hint` is a
    permission the caller may act on (`{"cascade": true}`, `{"reload": true}`) - so a UI
    can offer the retry without ever learning a finding code.
    """

    def __init__(
        self,
        message: str,
        *,
        findings: tuple[Finding, ...] = (),
        hint: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.findings = tuple(findings)
        self.hint = hint


class SetupFileChanged(SetupFileError):
    """Somebody edited the file after this session read it."""


class RigNotFound(SetupFileError):
    """The rig a caller named is not on disk - a 404, not a malformed request."""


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


#: One shape for a setup id, because it is a file name, a document reference and a menu value.
SETUP_ID_HINT = "lowercase letters, digits and underscores, starting with a letter (e.g. studio_b)"


def setup_id_from(name: str) -> str:
    """The id a human name suggests: `Studio B!` -> `studio_b`.

    It never makes the id unique on its own - a clash is refused by `new_rig`, because setup ids
    are quoted in prose (PROJECT_STATE, the handoff, the runbook) and an unannounced `_2` would
    quietly make those references point at the wrong rig.
    """
    cleaned = "".join(
        character if (character.isascii() and character.isalnum()) else "_"
        for character in name.strip().lower()
    )
    slug = "_".join(part for part in cleaned.split("_") if part)
    if slug and slug[0].isdigit():
        slug = f"rig_{slug}"
    return slug


def is_setup_id(text: object) -> bool:
    """True when `text` can name a rig file: ascii, starts with a letter, no separators."""
    return (
        isinstance(text, str)
        and bool(text)
        and text[0].isascii()
        and text[0].isalpha()
        and all(character.isascii() and (character.isalnum() or character == "_") for character in text)
    )


def new_rig(
    name: object,
    *,
    setup_id: object = None,
    mode: object = None,
    root: Path = ROOT,
) -> tuple[Path, SetupConfiguration]:
    """Create an empty rig at `setups/<setup_id>.yaml`, and nothing else.

    `name` is the label a person reads and the schema requires; `setup_id` is the file name and the
    id every document cites, so it is derived from the name when it is not given. The rig is empty
    on purpose - no participants, no cables, no clock: a new rig is a canvas to build in (ROADMAP
    phase 4), and creating one is never the same act as making it the active rig in the room.
    """
    label = name.strip() if isinstance(name, str) else ""
    if not label:
        raise SetupFileError("a rig needs a name")
    identifier = setup_id if setup_id is not None else setup_id_from(label)
    if not is_setup_id(identifier):
        raise SetupFileError(f"{identifier!r} cannot name a rig - use {SETUP_ID_HINT}")
    try:
        setup = SetupConfiguration(setup_id=identifier, name=label, mode=mode)
    except ValidationError as problem:
        raise SetupFileError(f"{identifier}: {problem.errors()[0]['msg']}") from problem
    path = root / "setups" / f"{identifier}.yaml"
    if path.exists():
        raise SetupFileError(f"setups/{identifier}.yaml already exists - choose another name")
    return save(path, setup), setup


def rig_path(setup_id: str, root: Path = ROOT) -> Path:
    """`setups/<setup_id>.yaml` - where a rig file lives, and nowhere else."""
    return root / "setups" / f"{setup_id}.yaml"


def layout_file(setup_id: str, root: Path = ROOT) -> Path:
    """`setups/<setup_id>.layout.yaml` - presentation beside the rig, and it follows a rename."""
    return root / "setups" / f"{setup_id}{LAYOUT_SUFFIX}"


def _remove_sheets(setup_id: str, root: Path) -> list[Path]:
    """Delete one rig's derived build sheets (`runbooks/<id>.{md,html}`) - nothing is lost by it."""
    removed: list[Path] = []
    for suffix in (".md", ".html"):
        path = root / "runbooks" / f"{setup_id}{suffix}"
        if path.is_file():
            path.unlink()
            removed.append(path)
    return removed


def _loaded_rig(identifier: object, root: Path) -> SetupConfiguration:
    """The rig `identifier` names, or a refusal that says what is missing - never a path guess."""
    if not is_setup_id(identifier):
        raise SetupFileError(f"{identifier!r} cannot name a rig - use {SETUP_ID_HINT}")
    path = rig_path(identifier, root)
    if not path.is_file():
        raise RigNotFound(f"setups/{identifier}.yaml does not exist")
    try:
        setup, _stamp = load(path)
    except ValidationError as problem:
        raise SetupFileError(
            f"setups/{identifier}.yaml: {problem.error_count()} validation error(s)"
        ) from problem
    return setup


def _label(name: object, fallback: str) -> str:
    """The label a person reads: the given one, or the source's own when none was given."""
    if name is None:
        return fallback
    label = name.strip() if isinstance(name, str) else ""
    if not label:
        raise SetupFileError("a rig needs a name")
    return label


def _target_id(name: object, setup_id: object) -> str:
    """The id a lifecycle operation will use: `setup_id` when given, else derived from the name."""
    if setup_id is not None:
        identifier = setup_id
    else:
        identifier = setup_id_from(name.strip() if isinstance(name, str) else "")
    if not is_setup_id(identifier):
        raise SetupFileError(f"{identifier!r} cannot name a rig - use {SETUP_ID_HINT}")
    return identifier


def _validated(setup: SetupConfiguration) -> SetupConfiguration:
    """A copy is still a fact: it is judged by the model before it is written anywhere."""
    try:
        return SetupConfiguration.model_validate(setup.model_dump(by_alias=True, exclude_none=True))
    except ValidationError as problem:
        raise SetupFileError(f"{setup.setup_id}: {problem.errors()[0]['msg']}") from problem


def _repointed_layout(setup_id: str, new_setup_id: str, root: Path = ROOT) -> Optional[str]:
    """The layout text with only its `setup_id` line changed, or `None` when there is no layout.

    The same rule as `inventory.yaml` applies: a move must not reformat what it did not have to
    change, so one line is rewritten rather than the document re-rendered.
    """
    path = layout_file(setup_id, root)
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    document = yaml.safe_load(text) or {}
    if not isinstance(document, dict) or "setup_id" not in document:
        raise SetupFileError(f"{path.name}: not a layout document - it names no setup_id")
    document["setup_id"] = new_setup_id
    try:
        SetupLayout.model_validate(document)
    except ValidationError as problem:
        raise SetupFileError(f"{path.name}: {problem.errors()[0]['msg']}") from problem
    return re.sub(
        r"^setup_id:[^\n]*$", f"setup_id: {new_setup_id}", text, count=1, flags=re.MULTILINE
    )


#: The line in `inventory.yaml` that names the rig the room currently carries.
ACTIVE_SETUP_LINE = re.compile(r"^active_setup:[^\n]*$", re.MULTILINE)
#: Where a missing `active_setup` line is inserted: just above the first key that holds data.
ACTIVE_SETUP_ANCHOR = re.compile(r"^(?:units|cables):", re.MULTILINE)


def _active_setup(root: Path) -> Optional[str]:
    """`inventory.yaml -> active_setup`, or `None` when nothing (or no inventory) says."""
    path = root / "inventory.yaml"
    if not path.is_file():
        return None
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    value = document.get("active_setup")
    return value if isinstance(value, str) else None


def set_active_setup(setup_id: Optional[str], *, root: Path = ROOT) -> bool:
    """Point `inventory.yaml -> active_setup` at one rig, or clear it with `None`.

    The inventory is the owner's file - comments, serials and paid prices live in it - so exactly
    one line is rewritten and everything else is preserved verbatim, then parsed back through
    `Inventory` before it is written. Clearing is spelled `null`, never a missing key: a dangling id
    is the very thing this operation exists to prevent. Returns True when the file changed.
    """
    path = root / "inventory.yaml"
    if not path.is_file():
        return False
    if setup_id is not None and not is_setup_id(setup_id):
        raise SetupFileError(f"{setup_id!r} cannot name a rig - use {SETUP_ID_HINT}")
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
    if updated == text:
        return False

    before = yaml.safe_load(text) or {}
    after = yaml.safe_load(updated) or {}
    try:
        Inventory.model_validate(after)
    except ValidationError as problem:
        raise SetupFileError(
            f"inventory.yaml: the edit would not load - {problem.error_count()} error(s)"
        ) from problem
    expected = dict(before)
    expected["active_setup"] = setup_id
    if after != expected:
        raise SetupFileError("inventory.yaml: the edit changed more than active_setup")
    atomic_write(path, updated)
    return True


def duplicate_rig(
    identifier: object,
    *,
    name: object = None,
    setup_id: object = None,
    root: Path = ROOT,
) -> tuple[Path, SetupConfiguration]:
    """Copy a rig under a new id: its machines, settings, cables, clock - and how it is drawn.

    The copy is an ordinary rig afterwards: nothing links the two, and editing one never touches
    the other. `name` defaults to `<name> copy`, and the id is derived from the name (or given) - a
    clash is refused rather than suffixed, because ids are quoted in prose. Nothing is made active:
    "active" means the rig the room currently carries, which a copy is not.
    """
    source = _loaded_rig(identifier, root)
    label = _label(name, f"{source.name} copy")
    target = _target_id(label, setup_id)
    destination = rig_path(target, root)
    if destination.exists():
        raise SetupFileError(f"setups/{target}.yaml already exists - choose another name")
    copy = _validated(source.model_copy(update={"setup_id": target, "name": label}))

    save(destination, copy)
    moved = _repointed_layout(source.setup_id, target, root)
    if moved is not None:
        atomic_write(layout_file(target, root), moved)
    return destination, copy


def rename_rig(
    identifier: object,
    *,
    name: object = None,
    setup_id: object = None,
    root: Path = ROOT,
) -> tuple[Path, SetupConfiguration]:
    """Give a rig a new id and/or a new name, and carry the things that point at it.

    A rename is one move of three files plus one pointer: `setups/<id>.yaml`,
    `setups/<id>.layout.yaml` (which names its rig too), the derived sheets that carry the old id,
    and `inventory.yaml -> active_setup` when it named this rig. Prose is **not** rewritten -
    PROJECT_STATE, the handoff and past build sheets quote ids by hand - so a rename is the owner's
    cue to correct those references.

    `name` is the label a person reads; `setup_id` is the file name and the id every document
    cites, derived from the name when it is not given. A name that slugs to the current id is a
    relabel: the file stays where it is and only the label changes.
    """
    setup = _loaded_rig(identifier, root)
    if name is None and setup_id is None:
        raise SetupFileError("a rename needs a name or a setup_id")
    label = _label(name, setup.name)
    target = _target_id(label, setup_id)

    if target == setup.setup_id:
        if label == setup.name:
            raise SetupFileError(f"{setup.setup_id} is already called {label!r}")
        relabelled = _validated(setup.model_copy(update={"name": label}))
        return save(rig_path(target, root), relabelled), relabelled

    destination = rig_path(target, root)
    if destination.exists():
        raise SetupFileError(f"setups/{target}.yaml already exists - choose another name")
    renamed = _validated(setup.model_copy(update={"setup_id": target, "name": label}))

    # The new file exists before anything points at it; the old one goes last, so a failure in the
    # middle leaves two readable files rather than a rig the pointer names and the disk lacks.
    save(destination, renamed)
    moved = _repointed_layout(setup.setup_id, target, root)
    if moved is not None:
        atomic_write(layout_file(target, root), moved)
    if _active_setup(root) == setup.setup_id:
        set_active_setup(target, root=root)
    rig_path(setup.setup_id, root).unlink()
    if moved is not None:
        layout_file(setup.setup_id, root).unlink()
    _remove_sheets(setup.setup_id, root)
    return destination, renamed


def delete_rig(identifier: object, *, root: Path = ROOT) -> dict[str, Any]:
    """Delete a rig and everything that exists only for it.

    The rig file, its layout and its derived sheets go, and `inventory.active_setup` is **cleared**
    when it named this rig - an active id that points at nothing is a dangling fact. Nothing else is
    touched: units, classes and owned cables are not a rig's to delete. The pointer is cleared
    first, so a failure there leaves the rig exactly where it was.
    """
    setup = _loaded_rig(identifier, root)
    path = rig_path(setup.setup_id, root)
    cleared = _active_setup(root) == setup.setup_id
    if cleared:
        set_active_setup(None, root=root)
    removed = _remove_sheets(setup.setup_id, root)
    layout = layout_file(setup.setup_id, root)
    if layout.is_file():
        layout.unlink()
        removed.append(layout)
    path.unlink()
    removed.append(path)
    return {
        "deleted": setup.setup_id,
        "files": sorted(item.relative_to(root).as_posix() for item in removed),
        "active_setup": None if cleared else _active_setup(root),
    }


def _finding_key(finding: Finding) -> tuple[str, str, str, str]:
    """What makes an error "the same one": its code and the object it names, never its wording."""
    return (finding.code, finding.unit_id or "", finding.connection_id or "", finding.setting or "")


def judge(setup: SetupConfiguration, *, root: Path = ROOT, layers: Optional[Layers] = None) -> Report:
    """The arbiter's verdict on one in-memory rig, with the layers loaded once."""
    layers = layers if layers is not None else load_layers(root)
    return validate_configuration(
        setup, layers.devices, layers.units, allow_new_gear=False, cables=layers.cables
    )


def new_errors(
    before: SetupConfiguration,
    after: SetupConfiguration,
    *,
    root: Path = ROOT,
    layers: Optional[Layers] = None,
) -> list[Finding]:
    """The errors the candidate *adds*. A write may never make a rig worse, nor have to fix it."""
    layers = layers if layers is not None else load_layers(root)
    known = {_finding_key(finding) for finding in judge(before, root=root, layers=layers).errors}
    return [
        finding for finding in judge(after, root=root, layers=layers).errors if _finding_key(finding) not in known
    ]


def write(
    path: Path,
    before: SetupConfiguration,
    after: SetupConfiguration,
    *,
    root: Path = ROOT,
    expected_mtime: Optional[float] = None,
    layers: Optional[Layers] = None,
) -> tuple[Path, Report]:
    """The one way a rig is written: no new error, no stale overwrite, no partial file.

    Returns the written path and the arbiter's report for the rig it just wrote, so a caller need
    not load the layers and validate the whole rig a second time to answer with the new graph.
    """
    layers = layers if layers is not None else load_layers(root)
    known = {_finding_key(finding) for finding in judge(before, root=root, layers=layers).errors}
    if before.participants and not after.participants:
        raise SetupFileError(
            f"{after.setup_id}: removing every machine is a delete the canvas does one at a time, "
            "not an edit - an empty rig is only legal as a new file"
        )
    report = judge(after, root=root, layers=layers)
    problems = [finding for finding in report.errors if _finding_key(finding) not in known]
    if problems:
        raise SetupFileError(
            "; ".join(f"{finding.code}: {finding.message}" for finding in problems),
            findings=tuple(problems),
        )
    return save(path, after, expected_mtime=expected_mtime), report


def connection_id(setup: SetupConfiguration, signal: str) -> str:
    """`<signal>_<n>` at the next free integer, the ids the rigs already use (`midi_6`, `audio_13`)."""
    taken = {connection.id for connection in setup.connections}
    numbers = [
        int(item.rsplit("_", 1)[-1])
        for item in taken
        if item.startswith(f"{signal}_") and item.rsplit("_", 1)[-1].isdigit()
    ]
    candidate = max(numbers, default=0) + 1
    while f"{signal}_{candidate}" in taken:
        candidate += 1
    return f"{signal}_{candidate}"


def _port(device: Any, port_id: str) -> Any:
    for port in device.ports:
        if port.id == port_id:
            return port
    raise SetupFileError(f"{device.identity.model} has no port {port_id!r}")


def _inferred_cable(port_a: Any, port_b: Any) -> Optional[str]:
    """The catalogue's answer to 'what joins these jacks', as the cable string a rig stores.

    `None` when the catalogue models no such cable: an unnamed cable is honest, and the sheet says
    it is unpriced, where a guessed name would be a fact nobody checked.
    """
    item = cablebox.infer(port_a.connector, port_b.connector, signal=port_a.signal)
    return item.name if item is not None else None


def add_connection(
    setup: SetupConfiguration,
    *,
    from_endpoint: str,
    to_endpoint: str,
    cable: Optional[str] = None,
    length_cm: Optional[int] = None,
    root: Path = ROOT,
) -> tuple[SetupConfiguration, SetupConnection]:
    """One legal cable, or a refusal that names the rule it broke.

    The validator decides - `port_link_ok` at the settings this rig resolves to - so the canvas
    can never create a link the arbiter would call impossible. The cable's `signal` comes from
    the source port, never from the client.
    """
    layers = load_layers(root)
    devices, units = layers.devices, layers.units
    participants = {participant.unit_id: participant for participant in setup.participants}

    sides: dict[str, tuple[Any, Any, dict[str, Any]]] = {}
    for side, endpoint in (("from", from_endpoint), ("to", to_endpoint)):
        unit_id, _, port_id = (endpoint or "").partition(".")
        participant = participants.get(unit_id)
        unit = units.get(unit_id)
        if participant is None or unit is None:
            raise SetupFileError(f"{side}: {endpoint!r} is not a participant of {setup.setup_id}")
        device = devices.get(unit.device_id)
        if device is None:
            raise SetupFileError(
                f"{side}: {unit_id} names device class {unit.device_id!r}, which does not load"
            )
        sides[side] = (device, _port(device, port_id), resolved_settings(device, participant))

    (device_a, port_a, settings_a), (device_b, port_b, settings_b) = sides["from"], sides["to"]
    verdict = port_link_ok(
        device_a, port_a, device_b, port_b, cable=cable, settings_a=settings_a, settings_b=settings_b
    )
    if not verdict.ok:
        codes = ", ".join(sorted({finding.code for finding in verdict.findings})) or "not legal"
        raise SetupFileError(f"{from_endpoint} -> {to_endpoint}: {codes}")

    try:
        connection = SetupConnection(
            id=connection_id(setup, port_a.signal),
            signal=port_a.signal,
            **{"from": from_endpoint, "to": to_endpoint},
            cable=cable if cable is not None else _inferred_cable(port_a, port_b),
            length_cm=length_cm,
        )
    except ValidationError as problem:
        raise SetupFileError(
            f"{from_endpoint} -> {to_endpoint}: {problem.error_count()} invalid field(s)"
        ) from problem
    return setup.model_copy(update={"connections": [*setup.connections, connection]}), connection


def remove_connection(setup: SetupConfiguration, connection_id_value: str) -> SetupConfiguration:
    """Delete one cable. Nothing else stores it, so nothing else has to be cleaned up."""
    remaining = [connection for connection in setup.connections if connection.id != connection_id_value]
    if len(remaining) == len(setup.connections):
        raise SetupFileError(
            f"{setup.setup_id} has no connection {connection_id_value!r} - it is no longer in the file",
            hint={"reload": True},
        )
    return setup.model_copy(update={"connections": remaining})


def update_connection(
    setup: SetupConfiguration,
    connection_id_value: str,
    *,
    cable: Any = ...,
    length_cm: Any = ...,
) -> SetupConfiguration:
    """Set a cable's type and length. `...` means "leave it", `None` means "not stated"."""
    for index, connection in enumerate(setup.connections):
        if connection.id != connection_id_value:
            continue
        update: dict[str, Any] = {}
        if cable is not ...:
            update["cable"] = cable
        if length_cm is not ...:
            update["length_cm"] = length_cm
        try:
            replacement = SetupConnection.model_validate(
                {**connection.model_dump(by_alias=True), **update}
            )
        except ValidationError as problem:
            raise SetupFileError(
                f"{connection_id_value}: {problem.error_count()} invalid field(s)"
            ) from problem
        connections = list(setup.connections)
        connections[index] = replacement
        return setup.model_copy(update={"connections": connections})
    raise SetupFileError(
        f"{setup.setup_id} has no connection {connection_id_value!r} - it is no longer in the file",
        hint={"reload": True},
    )


def _canonical_setting_value(setting: Any, value: Any) -> Any:
    """Normalise a JSON scalar to the vocabulary the rig stores: `on`/`off`, an int, a channel."""
    if setting.kind == "bool":
        flag = as_bool(value)
        if flag is None:
            raise ValueError(f"{value!r} is not on/off")
        return "on" if flag else "off"
    if setting.kind == "int":
        number = as_int(value)
        if number is None:
            raise ValueError(f"{value!r} is not an integer")
        return number
    if setting.kind == "channel":
        if isinstance(value, str):
            token = value.strip().upper()
            return int(token) if token.isdigit() else token
        return value
    return value


def _same_setting_value(setting: Any, left: Any, right: Any) -> bool:
    """True when two scalars are the same value, despite JSON's `True` vs the panel's `on`."""
    if left is None or right is None:
        return left is None and right is None
    if setting.kind == "bool":
        return as_bool(left) == as_bool(right)
    if setting.kind in ("int", "channel"):
        return str(left).strip().upper() == str(right).strip().upper()
    return left == right


def set_setting(
    setup: SetupConfiguration,
    unit_id: str,
    key: str,
    value: Any,
    *,
    root: Path = ROOT,
) -> SetupConfiguration:
    """Set one participant setting for this rig, or clear it with `None`.

    The class owns the schema, so the operation refuses an undeclared key, a lane the setting is
    not available on, and an illegal value before anything is built. A value equal to the
    documented factory default is **removed** rather than stored: a rig keeps deltas only, so a
    corrected class default is never shadowed by a stale copy.
    """
    if not isinstance(key, str) or not key:
        raise SetupFileError("a setting key is required")
    layers = load_layers(root)
    participant = next((item for item in setup.participants if item.unit_id == unit_id), None)
    if participant is None:
        raise SetupFileError(f"{unit_id} is not part of {setup.setup_id}")
    unit = layers.units.get(unit_id)
    if unit is None:
        raise SetupFileError(f"{unit_id!r} is not a unit in inventory.yaml - add the unit, not just the class")
    device = layers.devices.get(unit.device_id)
    if device is None:
        raise SetupFileError(f"{unit_id} names device class {unit.device_id!r}, which does not load")

    lane_id = key.split(".")[0] if "." in key else None
    scope, lane, setting = declared_setting(device, key)
    if scope == "part" and lane is None:
        raise SetupFileError(f"{key}: {unit.device_id} does not declare part {lane_id!r}")
    if scope == "port" and lane is None:
        raise SetupFileError(f"{key}: {unit.device_id} does not have port {lane_id!r}")
    if setting is None:
        raise SetupFileError(f"{key}: not declared by {unit.device_id}")
    if scope == "part" and setting.parts and lane.id not in setting.parts:
        raise SetupFileError(f"{key}: {setting.id} exists only for parts {', '.join(setting.parts)}")
    if scope == "port" and setting.ports and lane.id not in setting.ports:
        raise SetupFileError(f"{key}: {setting.id} exists only for ports {', '.join(setting.ports)}")

    stored: Any = None
    if value is not None:
        try:
            stored = _canonical_setting_value(setting, value)
        except ValueError as problem:
            raise SetupFileError(f"{key}: {problem}") from problem
        if not value_is_legal(setting, stored):
            raise SetupFileError(
                f"{key} = {value!r} is not legal (kind={setting.kind}"
                + (f", options={setting.options}" if setting.options else "")
                + (f", range={setting.minimum}..{setting.maximum}" if setting.kind in ("int", "channel") else "")
                + ")"
            )
        if _same_setting_value(setting, stored, setting_default(setting, lane)):
            stored = None

    settings = dict(participant.settings)
    if stored is None:
        settings.pop(key, None)
    else:
        settings[key] = stored
    updated = participant.model_copy(update={"settings": settings})
    participants = [updated if item.unit_id == unit_id else item for item in setup.participants]
    return setup.model_copy(update={"participants": participants})


def add_participant(
    setup: SetupConfiguration,
    unit_id: str,
    *,
    role: Optional[str] = None,
    root: Path = ROOT,
) -> SetupConfiguration:
    """Add a machine from the inventory.

    An unowned machine is added like any other: the rig simply becomes theoretical until the
    unit is in the room, which the validator reports as info and the sheet states plainly.
    """
    units = load_layers(root).units
    if unit_id not in units:
        raise SetupFileError(f"{unit_id!r} is not a unit in inventory.yaml - add the unit, not just the class")
    if unit_id in {participant.unit_id for participant in setup.participants}:
        raise SetupFileError(f"{unit_id} is already part of {setup.setup_id}")
    participant = SetupParticipant.model_validate({"unit_id": unit_id, "role": role})
    update: dict[str, Any] = {"participants": [*setup.participants, participant]}
    return setup.model_copy(update=update)


def remove_participant(
    setup: SetupConfiguration, unit_id: str, *, cascade: bool = False
) -> tuple[SetupConfiguration, list[str]]:
    """Remove a machine; its cables go with it, but only when the caller says so.

    A machine cannot be unplugged by deleting it quietly, so one that is still cabled is refused
    unless `cascade` is set - and the clock master is cleared, because a rig whose master is not
    a participant is invalid by construction.
    """
    if unit_id not in {participant.unit_id for participant in setup.participants}:
        raise SetupFileError(
            f"{unit_id} is not part of {setup.setup_id} - it is no longer in the file",
            hint={"reload": True},
        )
    touching = [
        connection.id
        for connection in setup.connections
        if unit_id in {connection.from_endpoint.partition(".")[0], connection.to_endpoint.partition(".")[0]}
    ]
    if touching and not cascade:
        raise SetupFileError(
            f"{unit_id} still has cables ({', '.join(touching)}) - pass cascade to remove them",
            hint={"cascade": True},
        )

    doomed = set(touching)
    update: dict[str, Any] = {
        "participants": [participant for participant in setup.participants if participant.unit_id != unit_id],
        "connections": [connection for connection in setup.connections if connection.id not in doomed],
    }
    timebase = setup.timebase
    if timebase is not None and timebase.master == unit_id:
        update["timebase"] = timebase.model_copy(update={"master": None})
    return setup.model_copy(update=update), touching


def remove(
    path: Path,
    after: SetupConfiguration,
    *,
    root: Path = ROOT,
    expected_mtime: Optional[float] = None,
    layers: Optional[Layers] = None,
) -> tuple[Path, Report]:
    """A removal is never blocked: fewer cables cannot make a rig physically impossible.

    The write is still atomic and still refuses a stale overwrite, and the report is the arbiter's
    verdict on the smaller rig - so the canvas paints what the removal caused instead of being
    refused by it. That is the difference from `write()`, which refuses anything that would *add*
    an error.
    """
    layers = layers if layers is not None else load_layers(root)
    return save(path, after, expected_mtime=expected_mtime), judge(after, root=root, layers=layers)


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

