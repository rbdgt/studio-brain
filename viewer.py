"""The canvas's server: read the view model, ask the validator, save node positions.

Phase 3, slice 2 and phase 4, slice 1 (ROADMAP.md). `graph.py` builds the model and
`validation.py` is the arbiter, so this module is only the seam a browser talks to and it
adds no judgement of its own:

    GET  /api/setups                        which rigs exist, and which is active
    GET  /api/setups/{setup_id}/graph       exactly graph.build_graph()
    POST /api/link-ok                       "may this cable go here?" -> port_link_ok()
    PUT  /api/setups/{setup_id}/layout      node positions -> setups/<id>.layout.yaml
    GET  /api/health                        is the SPA built?
    GET  /                                  the built canvas, or the command that builds it

Every read is a passthrough. There is exactly one write - the layout - and it is the
narrowest one available: positions are presentation, the rig file is never opened, and the
validator cannot see the result. Saving a rig itself is slice 1b, through `schema.py`.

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
from pathlib import Path
from typing import Any, Optional

import yaml

import graph
from validation import (
    endpoint_parts,
    load_device_classes,
    load_inventory,
    load_setup,
    port_link_ok,
    resolved_settings,
)

ROOT = Path(__file__).resolve().parent
DIST = Path("web") / "dist"
BUILD_HINT = "npm --prefix web install && npm --prefix web run build"
REBUILD_HINT = "npm --prefix web run build"
#: What a build is made of. `web/dist` is derived, so it lags whenever one of these changes.
BUILD_INPUTS = ("src", "index.html", "vite.config.js", "package.json")


class ViewerError(Exception):
    """A request the canvas got wrong; it becomes a JSON error with this status."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


def setup_catalogue(root: Path = ROOT) -> dict[str, Any]:
    """Every runnable rig, plus the one `inventory.yaml` calls active.

    Underscore files are formatting references (`setups/_example.yaml`), never rigs - the
    same rule `validation.py --all` and the MCP `list_setups` follow.
    """
    inventory, _problem = load_inventory(root)
    rows: list[dict[str, Any]] = []
    for path in sorted((root / "setups").glob("*.yaml")):
        if path.stem.startswith("_"):
            continue
        document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        rows.append(
            {
                "setup_id": document.get("setup_id") or path.stem,
                "name": document.get("name") or path.stem,
                "mode": document.get("mode"),
                "require_owned": bool(document.get("require_owned", False)),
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
    devices, _device_problems = load_device_classes(root)
    inventory, _inventory_problem = load_inventory(root)
    units = {unit.unit_id: unit for unit in inventory.units} if inventory is not None else {}
    return link_verdict(setup, devices, units, from_endpoint, to_endpoint, cable)


def write_layout(ref: str, positions: Any, root: Path = ROOT) -> dict[str, Any]:
    """Save node positions to `setups/<setup_id>.layout.yaml`, and touch nothing else.

    The only write in the canvas, and deliberately the narrowest one: the rig file is not
    opened, the schema model builds the document, and `validation.py` cannot see it. A
    position for a unit the rig does not have is refused rather than dropped, because the
    client only ever sends what it drew - an unknown id means a bug, not a preference.
    """
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        raise ViewerError(problem.message if problem else f"setup {ref!r} not found", 404)
    if not isinstance(positions, dict) or not positions:
        raise ViewerError("positions must be a non-empty object keyed by unit_id", 400)
    known = {participant.unit_id for participant in setup.participants}
    unknown = sorted(str(key) for key in positions if key not in known)
    if unknown:
        raise ViewerError(f"not participants of {setup.setup_id}: {', '.join(unknown)}", 400)
    try:
        document = graph.layout_document(setup.setup_id, positions)
    except graph.GraphError as problem:
        raise ViewerError(str(problem), 400) from problem

    path = graph.layout_path(setup.setup_id, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(graph.render_layout_yaml(document), encoding="utf-8")
    return {
        "saved": path.relative_to(root).as_posix(),
        "setup_id": setup.setup_id,
        "positions": document["positions"],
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
    """The ASGI app: five JSON routes, plus the built canvas when there is one."""
    from starlette.applications import Starlette
    from starlette.responses import HTMLResponse, JSONResponse
    from starlette.routing import Mount, Route
    from starlette.staticfiles import StaticFiles

    def failure(problem: Exception, status: int) -> JSONResponse:
        return JSONResponse({"error": str(problem)}, status_code=status)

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
            payload = write_layout(request.path_params["setup_id"], body.get("positions"), root)
        except ViewerError as problem:
            return failure(problem, problem.status)
        return JSONResponse(payload)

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
        Route("/api/setups/{setup_id}/graph", one_graph),
        Route("/api/setups/{setup_id}/layout", put_layout, methods=["PUT"]),
        Route("/api/link-ok", link_ok, methods=["POST"]),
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
