"""The canvas's server: read the view model, ask the validator, write nothing.

Phase 3, slice 2 (ROADMAP.md). `graph.py` builds the model and `validation.py` is the
arbiter, so this module is only the seam a browser talks to and it adds no judgement of
its own:

    GET  /api/setups                        which rigs exist, and which is active
    GET  /api/setups/{setup_id}/graph       exactly graph.build_graph()
    POST /api/link-ok                       "may this cable go here?" -> port_link_ok()
    GET  /api/health                        is the SPA built?

Every route is a passthrough, and nothing here writes a file: a canvas cannot become a
second source of truth. Saving a rig is phase 4, through `schema.py`.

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


def canvas_built(root: Path = ROOT) -> bool:
    return (root / DIST / "index.html").is_file()


def create_app(root: Path = ROOT, api_only: bool = False):
    """The ASGI app: four JSON routes, plus the built canvas when there is one."""
    from starlette.applications import Starlette
    from starlette.responses import JSONResponse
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

    async def unbuilt(_request) -> JSONResponse:
        return JSONResponse(
            {
                "error": "the canvas is not built",
                "hint": "npm --prefix web install && npm --prefix web run build",
            },
            status_code=503,
        )

    routes = [
        Route("/api/health", health),
        Route("/api/setups", list_rigs),
        Route("/api/setups/{setup_id}/graph", one_graph),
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
        state = "built" if canvas_built(root) else "not built (npm --prefix web run build)"
        print(f"viewer: {len(catalogue['setups'])} rigs ({' / '.join(details)}), canvas {state}")
        return 1 if failed else 0

    import uvicorn

    uvicorn.run(create_app(root, api_only=args.api_only), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
