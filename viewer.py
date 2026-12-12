"""The canvas's server: read the view model, ask the validator, save node positions.

Phase 3, slice 2 and phase 4, slice 1 (ROADMAP.md). `graph.py` builds the model and
`validation.py` is the arbiter, so this module is only the seam a browser talks to and it
adds no judgement of its own:

    GET  /api/setups                        which rigs exist, and which is active
    POST /api/setups                        start an empty rig
    POST /api/setups/{setup_id}/duplicate   copy a rig (and its layout) under a new id
    POST /api/setups/{setup_id}/rename      move a rig: id, layout and `active_setup`
    DELETE /api/setups/{setup_id}           delete a rig, its layout and its sheets
    GET  /api/setups/{setup_id}/graph       exactly graph.build_graph()
    POST /api/link-ok                       "may this cable go here?" -> port_link_ok()
    PUT  /api/setups/{setup_id}/layout      positions and colour tokens -> setups/<id>.layout.yaml
    POST /api/setups/{setup_id}/connections           draw a cable (gated by port_link_ok)
    DELETE /api/setups/{setup_id}/connections/{id}    remove a cable
    POST /api/setups/{setup_id}/participants          add a machine from the inventory
    DELETE /api/setups/{setup_id}/participants/{unit}?cascade=true
    GET  /api/setups/{setup_id}/participants/{unit}/settings    the Device tab's form
    PATCH /api/setups/{setup_id}/participants/{unit}/settings   one setting, or null to clear it
    GET  /api/devices/{device_id}                   one class: the sections a form may edit, its fingerprint
    PATCH /api/devices/{device_id}                  edit identity/ports/notes -> canonical rewrite
    POST /api/setups/{setup_id}/undo | /redo
    GET  /api/setups/{setup_id}/runbook.{html,md}     the build sheet, streamed (never written)
    GET  /api/health                        is the SPA built?
    GET  /                                  the built canvas, or the command that builds it

Every read is a passthrough. **The browser sends an operation, never a rig**: an edit is
loaded from disk, applied to that model, checked by `setupfile.write` - no new error, no stale
overwrite, atomic replace - and written back. A canvas holding an old picture therefore cannot
clobber a text editor's edit, and cannot create what the validator would call impossible.
Every write answers with `{graph, changed, revision, can_undo, can_redo}`, so the canvas
re-renders what the server says instead of composing rig state. Undo/redo is an in-memory
`History`: the file stays the truth, git the durable record.

`web/dist` is derived and gitignored, so the page can legitimately be absent: `canvas_state()`
classifies it as missing/stale/built, the CLI prints one line about it, and `/` explains the
npm command instead of answering a browser with JSON.

Starlette and uvicorn are already in the environment (they arrive with streamlit/mcp) and
are declared in `pyproject.toml`, so the Python side adds no dependency - only the
frontend in `web/` brings a toolchain.

    python viewer.py --port 8765      # serve web/dist plus the API
    python viewer.py --api-only       # API only, for the Vite dev proxy
    python viewer.py --check          # every rig builds; no server, no browser
"""

from __future__ import annotations

import argparse
import threading
from pathlib import Path
from typing import Any, Optional, Sequence

import yaml

import devicefile
import graph
import inventoryfile
import runbook
import setupfile
from schema import (
    CATEGORIES,
    CONNECTOR_TYPES,
    PORT_DIRS,
    SIGNAL_LEVELS,
    SIGNAL_TYPES,
    SetupConfiguration,
)
from validation import (
    Layers,
    endpoint_parts,
    is_setup_file,
    load_inventory,
    load_layers,
    load_setup,
    port_link_ok,
    resolved_settings,
)

ROOT = Path(__file__).resolve().parent
DIST = Path("web") / "dist"
#: The install step is `cd web; npm install`, never `npm --prefix web install`: npm resolves the
#: install root from the working directory, and the repository root has no `package.json`, so the
#: prefixed form dies with ENOENT (measured 2026-12-08, item 130a). A build *script* is unaffected,
#: because a script runs in its own project - which is why only the install half carries the `cd`.
BUILD_HINT = "cd web; npm install; cd ..; npm --prefix web run build"
REBUILD_HINT = "npm --prefix web run build"
#: What a build is made of. `web/dist` is derived, so it lags whenever one of these changes.
BUILD_INPUTS = ("src", "index.html", "vite.config.js", "package.json")


class ViewerError(Exception):
    """A request the canvas got wrong; it becomes a JSON error with this status.

    `hint` is a permission the client may retry with - never a finding code, so the renderer
    stays unable to judge anything the validator did not say.
    """

    def __init__(self, message: str, status: int = 400, hint: Optional[dict[str, Any]] = None):
        super().__init__(message)
        self.status = status
        self.hint = hint


def setup_catalogue(root: Path = ROOT) -> dict[str, Any]:
    """Every runnable rig, plus the one `inventory.yaml` calls active.

    Underscore files are formatting references (`setups/_example.yaml`), never rigs - the
    same rule `validation.py --all` and the MCP `list_setups` follow.
    """
    inventory, _problem = load_inventory(root)
    rows: list[dict[str, Any]] = []
    for path in sorted((root / "setups").glob("*.yaml")):
        if not is_setup_file(path):
            continue
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        rows.append(
            {
                "setup_id": document.get("setup_id") or path.stem,
                "name": document.get("name") or path.stem,
                "mode": document.get("mode"),
            }
        )
    active = inventory.active_setup if inventory is not None else None
    for row in rows:
        row["active"] = row["setup_id"] == active
    return {"active_setup": active, "setups": rows}


def graph_payload(ref: str, root: Path = ROOT) -> dict[str, Any]:
    """The view model, unchanged. A renderer is the only thing that should read this."""
    return graph.build_graph(ref, root=root)


def link_verdict(
    setup: Any,
    devices: dict[str, Any],
    units: dict[str, Any],
    from_endpoint: str,
    to_endpoint: str,
    cable: Optional[str] = None,
) -> dict[str, Any]:
    """Ask the validator about one cable, at the settings this rig actually resolves to.

    Pure: objects in, a verdict out. The canvas may show the answer; it may never store it.
    """
    endpoints: dict[str, tuple[str, str]] = {}
    for side, endpoint in (("from", from_endpoint), ("to", to_endpoint)):
        if not isinstance(endpoint, str) or "." not in endpoint:
            raise ViewerError(f"{side} must be '<unit_id>.<port_id>'", 400)
        unit_id, port_id = endpoint_parts(endpoint)
        if not unit_id or not port_id:
            raise ViewerError(f"{side} must be '<unit_id>.<port_id>'", 400)
        endpoints[side] = (unit_id, port_id)

    participants = {participant.unit_id: participant for participant in setup.participants}
    resolved: dict[str, tuple[Any, dict[str, Any]]] = {}
    for side, (unit_id, _port_id) in endpoints.items():
        participant = participants.get(unit_id)
        if participant is None:
            raise ViewerError(f"{unit_id!r} is not a participant of {setup.setup_id}", 404)
        unit = units.get(unit_id)
        if unit is None:
            raise ViewerError(f"{unit_id!r} is not a unit in inventory.yaml", 404)
        device = devices.get(unit.device_id)
        if device is None:
            raise ViewerError(f"{unit_id!r} names device class {unit.device_id!r}, which does not load", 404)
        resolved[side] = (device, resolved_settings(device, participant))

    device_a, settings_a = resolved["from"]
    device_b, settings_b = resolved["to"]
    verdict = port_link_ok(
        device_a,
        endpoints["from"][1],
        device_b,
        endpoints["to"][1],
        cable=cable,
        settings_a=settings_a,
        settings_b=settings_b,
    )
    return {
        "ok": verdict.ok,
        "severity": verdict.severity,
        "cable": cable,
        "from": {"unit_id": endpoints["from"][0], "port_id": endpoints["from"][1]},
        "to": {"unit_id": endpoints["to"][0], "port_id": endpoints["to"][1]},
        "findings": [graph.finding_dict(finding) for finding in verdict.findings],
    }


def link_payload(
    ref: str,
    from_endpoint: str,
    to_endpoint: str,
    cable: Optional[str] = None,
    root: Path = ROOT,
) -> dict[str, Any]:
    """Load the rig and its layers, then ask `link_verdict`."""
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        raise ViewerError(problem.message if problem else f"setup {ref!r} not found", 404)
    layers = load_layers(root)
    return link_verdict(setup, layers.devices, layers.units, from_endpoint, to_endpoint, cable)


def vocabulary_payload() -> dict[str, Any]:
    """The option lists a person chooses from when onboarding a class - the schema's own.

    A wizard that hard-coded these would be a second home for facts the schema owns, and the copy
    would be wrong the first time a connector or a category is added. Pure data, no judgement.
    """
    return {
        "categories": list(CATEGORIES),
        "port_dirs": list(PORT_DIRS),
        "signals": list(SIGNAL_TYPES),
        "connectors": list(CONNECTOR_TYPES),
        "levels": list(SIGNAL_LEVELS),
    }


def settings_payload(ref: str, unit_id: str, root: Path = ROOT) -> dict[str, Any]:
    """One machine's settings form, as the view model derives it - a read, never a judgement."""
    return graph.setting_form(ref, unit_id, root=root)


def device_payload(device_id: str, root: Path = ROOT) -> dict[str, Any]:
    """One class as the class editor needs it: the three sections it may edit, and what it keeps.

    Partial on purpose. A CC map, a part layout or a price band is not in the picture the browser gets,
    so it cannot be sent back either; `preserved` names those blocks without handing them out.
    `fingerprint` is what the `PATCH` must still carry, which is what stops a tab holding an old
    picture from overwriting an edit somebody made in an editor since.
    """
    try:
        editable, stamp, preserved = devicefile.load_class(device_id, root=root)
    except devicefile.DeviceFileError as problem:
        raise ViewerError(str(problem), problem.status) from problem
    return {"device_id": device_id, "fingerprint": stamp, "preserved": preserved, **editable}


def patch_device_payload(device_id: str, body: Any, root: Path = ROOT) -> dict[str, Any]:
    """Apply the body's sections to one class through the writer, and answer with its new state.

    Flat body so the request reads as the edit it is: `{"fingerprint": "...", "notes": {...}}`. Every
    key but `fingerprint` is a section, and the writer refuses one it does not edit - so the browser
    cannot rewrite a CC map, and a class id is never renamed.
    """
    if not isinstance(body, dict):
        raise ViewerError("body must be a JSON object of sections", 400)
    expected = body.get("fingerprint")
    if expected is not None and not isinstance(expected, str):
        raise ViewerError("fingerprint must be the string GET answered with", 400)
    changes = {key: value for key, value in body.items() if key != "fingerprint"}
    if not changes:
        raise ViewerError(f"nothing to change - send one of {', '.join(devicefile.EDITABLE_SECTIONS)}", 400)
    try:
        _path, _device, report = devicefile.patch_device(
            device_id, changes, expected=expected, root=root
        )
    except devicefile.DeviceFileError as problem:
        raise ViewerError(str(problem), problem.status, getattr(problem, "hint", None)) from problem
    return report


def runbook_payload(
    ref: str,
    fmt: str,
    root: Path = ROOT,
    sections: Optional[Sequence[str]] = None,
) -> str:
    """One rig's build sheet, rendered in memory by `runbook.py` - never a second writer.

    `html` is the A4 page the browser prints to PDF; `md` is the field guide for a file. Nothing
    is written: the CLI keeps its one home in `runbooks/`, and the canvas streams the same text.

    `sections` is the caller's choice of parts (`runbook.SECTIONS`), and `None` prints the whole
    sheet. An unknown part is a **400**, because a page quietly missing a section is the failure
    that wastes a trip to the room; an unreadable rig stays a 404.
    """
    if fmt not in ("html", "md"):
        raise ViewerError(f"unknown sheet format {fmt!r}; use 'html' or 'md'", 404)
    try:
        chosen = runbook.resolve_sections(sections)
    except runbook.UnknownSection as problem:
        raise ViewerError(str(problem), 400) from problem
    try:
        book = runbook.build_runbook(ref, root=root)
    except runbook.RunbookError as problem:
        raise ViewerError(str(problem), 404) from problem
    if fmt == "html":
        return runbook.render_html(book, sections=chosen)
    return runbook.render_markdown(book, sections=chosen)


#: One layout file, two writers (a drag and a swatch): read-merge-write under one lock.
LAYOUT_LOCK = threading.Lock()


def write_layout(ref: str, payload: Any, root: Path = ROOT) -> dict[str, Any]:
    """Save what the canvas changed about how the rig looks: positions and/or colour tokens.

    The stored file is read, merged and written as one step, so a colour click can never erase the
    positions another request just saved, and the rig file is never opened. An id the rig does not
    have is refused (the client only sends what it drew); an entry the rig *has lost* - a machine
    added and then undone, a cable removed - is dropped from the file on the next save, because
    presentation follows the rig and nothing else ever prunes it. An unknown tone is refused by the
    schema.
    """
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        raise ViewerError(problem.message if problem else f"setup {ref!r} not found", 404)
    if not isinstance(payload, dict):
        raise ViewerError("body must be a JSON object", 400)

    positions = payload.get("positions")
    device_colors = payload.get("device_colors")
    cable_colors = payload.get("cable_colors")
    if positions is None and device_colors is None and cable_colors is None:
        raise ViewerError("send positions, device_colors or cable_colors", 400)
    if positions is not None and (not isinstance(positions, dict) or not positions):
        raise ViewerError("positions must be a non-empty object keyed by unit_id", 400)

    known_units = {participant.unit_id for participant in setup.participants}
    known_cables = {connection.id for connection in setup.connections}
    for field, block, known in (
        ("positions", positions, known_units),
        ("device_colors", device_colors, known_units),
        ("cable_colors", cable_colors, known_cables),
    ):
        if block is None:
            continue
        if not isinstance(block, dict):
            raise ViewerError(f"{field} must be an object keyed by id", 400)
        unknown = sorted(str(key) for key in block if key not in known)
        if unknown:
            raise ViewerError(f"{field}: not in {setup.setup_id}: {', '.join(unknown)}", 400)

    with LAYOUT_LOCK:
        existing = graph.load_layout(setup.setup_id, root)
        # Presentation follows the rig: what the rig no longer has keeps no position and no tone.
        merged_positions = {
            unit_id: spot.model_dump()
            for unit_id, spot in (existing.positions.items() if existing is not None else ())
            if unit_id in known_units
        }
        merged_devices = {
            unit_id: tone
            for unit_id, tone in (existing.device_colors.items() if existing is not None else ())
            if unit_id in known_units
        }
        merged_cables = {
            cable_id: tone
            for cable_id, tone in (existing.cable_colors.items() if existing is not None else ())
            if cable_id in known_cables
        }

        if positions is not None:
            merged_positions.update(positions)
        for unit_id, tone in (device_colors or {}).items():
            if tone is None:
                merged_devices.pop(unit_id, None)
            else:
                merged_devices[unit_id] = tone
        for connection_id, tone in (cable_colors or {}).items():
            if tone is None:
                merged_cables.pop(connection_id, None)
            else:
                merged_cables[connection_id] = tone

        try:
            document = graph.layout_document(
                setup.setup_id, merged_positions, merged_devices, merged_cables
            )
        except graph.GraphError as problem:
            raise ViewerError(str(problem), 400) from problem

        path = graph.layout_path(setup.setup_id, root)
        setupfile.atomic_write(path, graph.render_layout_yaml(document))

    return {
        "saved": path.relative_to(root).as_posix(),
        "setup_id": setup.setup_id,
        "positions": document["positions"],
        "device_colors": document.get("device_colors", {}),
        "cable_colors": document.get("cable_colors", {}),
    }


class History:
    """Undo/redo for one server process: the file stays the truth, git is the durable record.

    In memory on purpose - it dies with the process, it never becomes a second source of truth,
    and it costs nothing when nobody edits. Depth is small because a canvas edit is cheap to redo
    by hand and a deep stack invites the illusion of a version control system.
    """

    DEPTH = 20

    def __init__(self) -> None:
        self._past: dict[str, list[SetupConfiguration]] = {}
        self._future: dict[str, list[SetupConfiguration]] = {}
        self._revision: dict[str, int] = {}

    def record(self, setup_id: str, before: SetupConfiguration) -> None:
        past = self._past.setdefault(setup_id, [])
        past.append(before)
        del past[: max(0, len(past) - self.DEPTH)]
        self._future[setup_id] = []
        self._revision[setup_id] = self._revision.get(setup_id, 0) + 1

    def undo(self, setup_id: str, current: SetupConfiguration) -> Optional[SetupConfiguration]:
        past = self._past.get(setup_id) or []
        if not past:
            return None
        previous = past.pop()
        self._future.setdefault(setup_id, []).append(current)
        self._revision[setup_id] = self._revision.get(setup_id, 0) + 1
        return previous

    def redo(self, setup_id: str, current: SetupConfiguration) -> Optional[SetupConfiguration]:
        future = self._future.get(setup_id) or []
        if not future:
            return None
        following = future.pop()
        self._past.setdefault(setup_id, []).append(current)
        self._revision[setup_id] = self._revision.get(setup_id, 0) + 1
        return following

    def state(self, setup_id: str) -> dict[str, Any]:
        return {
            "revision": self._revision.get(setup_id, 0),
            "can_undo": bool(self._past.get(setup_id)),
            "can_redo": bool(self._future.get(setup_id)),
        }

    def forget(self, setup_id: str) -> None:
        """Drop one rig's stacks: it was renamed or deleted, so its file is not there to undo.

        A stack holds whole rigs, and a whole rig carries its old id - replaying it after a rename
        would write the old path back and undo the move.
        """
        self._past.pop(setup_id, None)
        self._future.pop(setup_id, None)
        self._revision.pop(setup_id, None)


def _rig_path(setup_id: str, root: Path) -> Path:
    return root / "setups" / f"{setup_id}.yaml"


def load_for_edit(ref: str, root: Path = ROOT) -> tuple[SetupConfiguration, float, Path]:
    """The rig as it is on disk right now, and the timestamp a later write must still match."""
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        raise ViewerError(problem.message if problem else f"setup {ref!r} not found", 404)
    path = _rig_path(setup.setup_id, root)
    before, stamp = setupfile.load(path)
    return before, stamp, path


def edit_payload(
    root: Path, history: History, setup_id: str, before: SetupConfiguration, stamp: float, path: Path,
    after: SetupConfiguration, changed: dict[str, Any], *, layers: Optional[Layers] = None,
    guarded: bool = True,
) -> dict[str, Any]:
    """Write the edit, remember what it replaced, and hand the canvas the new truth.

    `guarded=False` is for removals: they may never be blocked, because fewer cables cannot make a
    rig physically impossible (see `setupfile.remove`). The guard already judged a guarded write, so
    its report answers the graph - validating the rig twice is what made one cable take seconds.
    """
    layers = layers if layers is not None else load_layers(root)
    if guarded:
        _written, report = setupfile.write(
            path, before, after, root=root, expected_mtime=stamp, layers=layers
        )
    else:
        _written, report = setupfile.remove(
            path, after, root=root, expected_mtime=stamp, layers=layers
        )
    history.record(setup_id, before)
    return {
        "setup_id": setup_id,
        "graph": graph.build_graph(setup_id, root=root, layers=layers, report=report),
        "changed": changed,
        **history.state(setup_id),
    }


def travel_payload(
    root: Path, history: History, setup_id: str, before: SetupConfiguration, stamp: float, path: Path,
    direction: str, *, layers: Optional[Layers] = None,
) -> dict[str, Any]:
    """Undo or redo. The restored document is written as-is: a revert must not be refused for
    reintroducing the error it was undoing - that state existed and the human may want it back."""
    layers = layers if layers is not None else load_layers(root)
    travel = history.undo if direction == "undo" else history.redo
    restored = travel(setup_id, before)
    if restored is None:
        raise ViewerError(f"nothing to {direction}", 409)
    setupfile.save(path, restored, expected_mtime=stamp)
    return {
        "setup_id": setup_id,
        "graph": graph.build_graph(setup_id, root=root, layers=layers),
        "changed": {direction: True},
        **history.state(setup_id),
    }


def canvas_built(root: Path = ROOT) -> bool:
    return (root / DIST / "index.html").is_file()


def _build_files(path: Path) -> list[Path]:
    if path.is_dir():
        return [item for item in path.rglob("*") if item.is_file()]
    return [path] if path.is_file() else []


def canvas_state(root: Path = ROOT) -> str:
    """`missing`, `stale` or `built`: a derived artefact has to say when it lags its source.

    Staleness is mtime only, because `web/dist` is a build of `web/`: if a source file is newer
    than `web/dist/index.html`, the page on disk no longer matches the code. It is a warning,
    never a refusal - the server still serves whatever was last built.
    """
    index = root / DIST / "index.html"
    if not index.is_file():
        return "missing"
    newest = max(
        (item.stat().st_mtime for name in BUILD_INPUTS for item in _build_files(root / "web" / name)),
        default=0.0,
    )
    return "stale" if newest > index.stat().st_mtime else "built"


def startup_note(root: Path = ROOT, api_only: bool = False) -> Optional[str]:
    """One line for the CLI: what is wrong with the canvas, or `None` when nothing is.

    `--api-only` serves no page (the Vite dev server does), so there is nothing to warn about.
    """
    if api_only:
        return None
    state = canvas_state(root)
    if state == "missing":
        return f"viewer: the canvas is not built - run: {BUILD_HINT} (or --api-only with the Vite dev server)"
    if state == "stale":
        return f"viewer: the canvas is older than web/src - run: {REBUILD_HINT}"
    return None


def create_app(root: Path = ROOT, api_only: bool = False):
    """The ASGI app: the JSON routes, plus the built canvas when there is one."""
    from starlette.applications import Starlette
    from starlette.responses import HTMLResponse, JSONResponse, Response
    from starlette.routing import Mount, Route
    from starlette.staticfiles import StaticFiles

    history = History()

    def failure(problem: Exception, status: int) -> JSONResponse:
        body: dict[str, Any] = {"error": str(problem)}
        hint = getattr(problem, "hint", None)
        if hint:
            body["hint"] = hint
        return JSONResponse(body, status_code=status)

    def write_failure(problem: Exception) -> JSONResponse:
        """A refused write: the writer's own status decides (404 for a thing that is not there)."""
        status = getattr(problem, "status", 400)
        return failure(ViewerError(str(problem), status, getattr(problem, "hint", None)), status)

    async def health(_request) -> JSONResponse:
        return JSONResponse(
            {
                "ok": True,
                "canvas_built": canvas_built(root),
                "setups": len(setup_catalogue(root)["setups"]),
            }
        )

    async def list_rigs(_request) -> JSONResponse:
        return JSONResponse(setup_catalogue(root))

    async def one_graph(request) -> JSONResponse:
        try:
            return JSONResponse(graph_payload(request.path_params["setup_id"], root))
        except graph.GraphError as problem:
            return failure(problem, 404)

    async def link_ok(request) -> JSONResponse:
        try:
            body = await request.json()
        except ValueError as problem:
            return failure(problem, 400)
        if not isinstance(body, dict):
            return failure(ViewerError("body must be a JSON object", 400), 400)
        setup_id = body.get("setup_id")
        if not isinstance(setup_id, str) or not setup_id:
            return failure(ViewerError("setup_id is required", 400), 400)
        try:
            payload = link_payload(
                setup_id,
                body.get("from"),
                body.get("to"),
                body.get("cable"),
                root,
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        return JSONResponse(payload)

    async def put_layout(request) -> JSONResponse:
        try:
            body = await request.json()
        except ValueError as problem:
            return failure(problem, 400)
        if not isinstance(body, dict):
            return failure(ViewerError("body must be a JSON object", 400), 400)
        try:
            payload = write_layout(request.path_params["setup_id"], body, root)
        except ViewerError as problem:
            return failure(problem, problem.status)
        return JSONResponse(payload)

    async def json_body(request) -> dict[str, Any]:
        try:
            body = await request.json()
        except ValueError as problem:
            raise ViewerError(str(problem), 400) from problem
        if not isinstance(body, dict):
            raise ViewerError("body must be a JSON object", 400)
        return body

    async def rig_edit(request, operation, *, guarded: bool = True):
        """One shape for every rig edit: load from disk, apply, write it back."""
        try:
            before, stamp, path = load_for_edit(request.path_params["setup_id"], root)
            after, changed = await operation(before, request)
            payload = edit_payload(
                root, history, before.setup_id, before, stamp, path, after, changed,
                layers=load_layers(root), guarded=guarded,
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        except setupfile.SetupFileError as problem:
            return write_failure(problem)
        return JSONResponse(payload)

    async def create_rig(request) -> JSONResponse:
        """Create an empty rig - the one operation that does not start from a saved rig."""
        try:
            body = await json_body(request)
            _path, setup = setupfile.new_rig(
                body.get("name"),
                setup_id=body.get("setup_id"),
                mode=body.get("mode"),
                root=root,
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        except setupfile.SetupFileError as problem:
            return write_failure(problem)
        return JSONResponse({"created": setup.setup_id})

    async def create_unit(request) -> JSONResponse:
        """Add one machine to the gear pool - layer 2 - which is what makes the palette offer it."""
        try:
            body = await json_body(request)
            device_id = body.get("device_id")
            if not isinstance(device_id, str) or not device_id:
                raise ViewerError("device_id is required", 400)
            owned = body.get("owned", True)
            created = inventoryfile.add_unit(
                device_id,
                unit_id=body.get("unit_id"),
                label=body.get("label"),
                owned=True if owned is None else bool(owned),
                notes=body.get("notes"),
                root=root,
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        except inventoryfile.InventoryFileError as problem:
            return write_failure(problem)
        return JSONResponse({"created": created})

    async def create_device(request) -> JSONResponse:
        """Create a device class from what the owner typed about one machine - layer 1, one file.

        A wizard's second step is `POST /api/units`, and the two are separate on purpose: a second
        machine of a class that already exists needs a unit, not another class.
        """
        try:
            body = await json_body(request)
            path, _device = devicefile.new_device(
                body.get("identity"),
                body.get("ports"),
                device_id=body.get("device_id"),
                power=body.get("power"),
                root=root,
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        except devicefile.DeviceFileError as problem:
            return write_failure(problem)
        return JSONResponse({"created": path.stem})

    async def one_device(request) -> JSONResponse:
        """One class's form: its editable sections and the fingerprint a save must still match."""
        try:
            payload = device_payload(request.path_params["device_id"], root)
        except ViewerError as problem:
            return failure(problem, problem.status)
        return JSONResponse(payload)

    async def update_device(request) -> JSONResponse:
        """Edit a class: identity, ports or notes -> one canonical rewrite through `devicefile`."""
        try:
            payload = patch_device_payload(
                request.path_params["device_id"], await json_body(request), root
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        return JSONResponse(payload)

    async def duplicate_rig(request) -> JSONResponse:
        """Copy a rig, layout included - the one operation that starts from a saved rig."""
        try:
            body = await json_body(request)
            _path, copy = setupfile.duplicate_rig(
                request.path_params["setup_id"],
                name=body.get("name"),
                setup_id=body.get("setup_id"),
                root=root,
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        except setupfile.SetupFileError as problem:
            return write_failure(problem)
        return JSONResponse({"created": copy.setup_id})

    async def rename_rig(request) -> JSONResponse:
        """Move a rig: its file, its layout and `inventory.active_setup`, under a new id."""
        try:
            body = await json_body(request)
            setup_id = request.path_params["setup_id"]
            _path, renamed = setupfile.rename_rig(
                setup_id,
                name=body.get("name"),
                setup_id=body.get("setup_id"),
                root=root,
            )
        except ViewerError as problem:
            return failure(problem, problem.status)
        except setupfile.SetupFileError as problem:
            return write_failure(problem)
        history.forget(setup_id)
        return JSONResponse({"setup_id": renamed.setup_id, "renamed_from": setup_id})

    async def delete_rig(request) -> JSONResponse:
        """Delete a rig and what exists only for it; `active_setup` is cleared, never left dangling."""
        setup_id = request.path_params["setup_id"]
        try:
            payload = setupfile.delete_rig(setup_id, root=root)
        except ViewerError as problem:
            return failure(problem, problem.status)
        except setupfile.SetupFileError as problem:
            return write_failure(problem)
        history.forget(setup_id)
        return JSONResponse(payload)

    async def list_vocabulary(_request) -> JSONResponse:
        return JSONResponse(vocabulary_payload())

    async def create_connection(request) -> JSONResponse:
        async def operation(before, request):
            body = await json_body(request)
            after, connection = setupfile.add_connection(
                before,
                from_endpoint=body.get("from"),
                to_endpoint=body.get("to"),
                cable=body.get("cable"),
                length_cm=body.get("length_cm"),
                root=root,
            )
            return after, {"created": connection.id, "signal": connection.signal}

        return await rig_edit(request, operation)

    async def delete_connection(request) -> JSONResponse:
        async def operation(before, request):
            connection_id = request.path_params["connection_id"]
            return setupfile.remove_connection(before, connection_id), {"deleted": connection_id}

        return await rig_edit(request, operation, guarded=False)

    async def create_participant(request) -> JSONResponse:
        async def operation(before, request):
            body = await json_body(request)
            unit_id = body.get("unit_id")
            if not isinstance(unit_id, str) or not unit_id:
                raise ViewerError("unit_id is required", 400)
            after = setupfile.add_participant(
                before, unit_id, role=body.get("role"), root=root
            )
            return after, {"created": unit_id}

        return await rig_edit(request, operation)

    async def update_connection(request) -> JSONResponse:
        async def operation(before, request):
            body = await json_body(request)
            connection_id = request.path_params["connection_id"]
            after = setupfile.update_connection(
                before,
                connection_id,
                cable=body.get("cable", ...),
                length_cm=body.get("length_cm", ...),
            )
            return after, {"updated": connection_id}

        return await rig_edit(request, operation)

    async def delete_participant(request) -> JSONResponse:
        async def operation(before, request):
            unit_id = request.path_params["unit_id"]
            cascade = request.query_params.get("cascade") == "true"
            after, removed = setupfile.remove_participant(before, unit_id, cascade=cascade)
            return after, {"deleted": unit_id, "connections": removed}

        return await rig_edit(request, operation, guarded=False)

    async def one_settings(request) -> JSONResponse:
        try:
            payload = settings_payload(
                request.path_params["setup_id"], request.path_params["unit_id"], root
            )
        except graph.GraphError as problem:
            return failure(problem, 404)
        return JSONResponse(payload)

    async def one_runbook(request) -> Response:
        """The build sheet, streamed from the generator: HTML to print, Markdown to download.

        `?sections=patch,set` narrows the sheet to those parts - the ids are `runbook.SECTIONS`,
        and an unknown one is refused rather than dropped.
        """
        setup_id = request.path_params["setup_id"]
        fmt = request.path_params["format"]
        wanted = request.query_params.get("sections") or None
        try:
            text = runbook_payload(setup_id, fmt, root, wanted)
        except ViewerError as problem:
            return failure(problem, problem.status)
        if fmt == "md":
            safe = "".join(char for char in setup_id if char.isalnum() or char in "-_")
            return Response(
                text,
                media_type="text/markdown",
                headers={"Content-Disposition": f'attachment; filename="{safe}-runbook.md"'},
            )
        return HTMLResponse(text)

    async def update_setting(request) -> JSONResponse:
        async def operation(before, request):
            body = await json_body(request)
            key = body.get("key")
            if not isinstance(key, str) or not key:
                raise ViewerError("key is required", 400)
            after = setupfile.set_setting(
                before, request.path_params["unit_id"], key, body.get("value"), root=root
            )
            return after, {"setting": key}

        return await rig_edit(request, operation)

    def travel(direction):
        async def handler(request) -> JSONResponse:
            try:
                before, stamp, path = load_for_edit(request.path_params["setup_id"], root)
                payload = travel_payload(
                    root, history, before.setup_id, before, stamp, path, direction,
                    layers=load_layers(root),
                )
            except (ViewerError, setupfile.SetupFileError) as problem:
                return failure(problem, getattr(problem, "status", 400))
            return JSONResponse(payload)

        return handler

    undo, redo = travel("undo"), travel("redo")

    async def unbuilt(_request) -> HTMLResponse:
        """The API is up but the page is not: a browser gets the command, not raw JSON."""
        return HTMLResponse(
            "<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<title>Studio-Brain canvas - not built</title></head><body>"
            "<h1>The canvas is not built</h1>"
            "<p>The API is running; only the page is missing. Build it once, from the repository root:</p>"
            f"<pre>{BUILD_HINT}</pre>"
            "<p>Then reload this page. While developing, run <code>python viewer.py --api-only</code>"
            " and <code>npm --prefix web run dev</code>.</p>"
            "</body></html>",
            status_code=503,
        )

    routes = [
        Route("/api/health", health),
        Route("/api/setups", list_rigs),
        Route("/api/setups", create_rig, methods=["POST"]),
        Route("/api/setups/{setup_id}", delete_rig, methods=["DELETE"]),
        Route("/api/setups/{setup_id}/duplicate", duplicate_rig, methods=["POST"]),
        Route("/api/setups/{setup_id}/rename", rename_rig, methods=["POST"]),
        Route("/api/setups/{setup_id}/graph", one_graph),
        Route("/api/setups/{setup_id}/layout", put_layout, methods=["PUT"]),
        Route("/api/setups/{setup_id}/connections", create_connection, methods=["POST"]),
        Route("/api/setups/{setup_id}/connections/{connection_id}", delete_connection, methods=["DELETE"]),
        Route("/api/setups/{setup_id}/connections/{connection_id}", update_connection, methods=["PATCH"]),
        Route("/api/setups/{setup_id}/participants", create_participant, methods=["POST"]),
        Route("/api/setups/{setup_id}/participants/{unit_id}", delete_participant, methods=["DELETE"]),
        Route("/api/setups/{setup_id}/participants/{unit_id}/settings", one_settings),
        Route("/api/setups/{setup_id}/participants/{unit_id}/settings", update_setting, methods=["PATCH"]),
        Route("/api/setups/{setup_id}/runbook.{format}", one_runbook),
        Route("/api/setups/{setup_id}/undo", undo, methods=["POST"]),
        Route("/api/setups/{setup_id}/redo", redo, methods=["POST"]),
        Route("/api/link-ok", link_ok, methods=["POST"]),
        Route("/api/devices", create_device, methods=["POST"]),
        Route("/api/devices/{device_id}", one_device),
        Route("/api/devices/{device_id}", update_device, methods=["PATCH"]),
        Route("/api/units", create_unit, methods=["POST"]),
        Route("/api/vocabulary", list_vocabulary),
    ]
    if not api_only:
        if canvas_built(root):
            routes.append(Mount("/", app=StaticFiles(directory=str(root / DIST), html=True), name="canvas"))
        else:
            routes.append(Route("/", unbuilt))
    return Starlette(routes=routes)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the read-only canvas over the view model.")
    parser.add_argument("--port", type=int, default=8765, help="port to listen on (default 8765)")
    parser.add_argument("--host", default="127.0.0.1", help="interface to bind (default 127.0.0.1)")
    parser.add_argument("--root", default=str(ROOT), help="repository root to read from")
    parser.add_argument("--api-only", action="store_true", help="serve /api only (for the Vite dev proxy)")
    parser.add_argument("--check", action="store_true", help="build every rig and report; start no server")
    args = parser.parse_args(argv)
    root = Path(args.root)

    if args.check:
        catalogue = setup_catalogue(root)
        details: list[str] = []
        failed = False
        for row in catalogue["setups"]:
            try:
                model = graph.build_graph(row["setup_id"], root=root)
            except graph.GraphError as problem:
                failed = True
                details.append(f"{row['setup_id']} FAILED: {problem}")
                continue
            counts = model["panels"]["counts"]
            details.append(
                f"{row['setup_id']} {len(model['nodes'])}n/{len(model['edges'])}e/{sum(counts.values())}f"
            )
        state = canvas_state(root)
        canvas = {
            "built": "built",
            "missing": f"not built ({BUILD_HINT})",
            "stale": f"built but stale ({REBUILD_HINT})",
        }[state]
        print(f"viewer: {len(catalogue['setups'])} rigs ({' / '.join(details)}), canvas {canvas}")
        return 1 if failed else 0

    note = startup_note(root, api_only=args.api_only)
    if note:
        print(note)

    import uvicorn

    uvicorn.run(create_app(root, api_only=args.api_only), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
