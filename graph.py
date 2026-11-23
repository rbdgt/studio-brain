"""The read-only view model: one rig as nodes, sockets, edges and findings.

Phase 3 of the roadmap (`ROADMAP.md`). This module is **pure**: it reads the three layers
plus the cablebox, asks `validation.py` for the findings, and returns a JSON-able graph.
It writes nothing and knows nothing about a browser, so a canvas is a renderer rather
than a second brain - the view the CLI prints is exactly the view a UI draws.

    python graph.py --setup fsh_live --json     # the whole view model
    python graph.py --setup fsh_live --check    # one summary line; exit 1 only when it cannot build

Layout is derived, never stored: columns come from the connection graph (sources ->
middle -> sinks) and rows from `unit_id` order, so the same rig always draws the same way.
Persisted positions stay a phase-4 decision (`layout:` on a setup).

The arbiter is still `validation.py`; `--check` reports what the rig looks like, not whether
it is legal - a rig with errors still renders, with the errors painted on it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional

import cablebox
from runbook import Names
from schema import SetupConfiguration
from validation import (
    Finding,
    Report,
    load_device_classes,
    load_inventory,
    load_setup,
    owned_cable_rows,
    resolved_settings,
    validate_setup,
)

ROOT = Path(__file__).resolve().parent
COLUMN_X = 420
ROW_Y = 220


class GraphError(Exception):
    """The rig cannot be rendered: missing setup, or a layer that will not load."""


def _finding(finding: Finding) -> dict[str, Any]:
    """Findings stay machine-addressable: a canvas paints by unit / connection id."""
    return {
        "severity": finding.severity,
        "code": finding.code,
        "message": finding.message,
        "unit_id": finding.unit_id,
        "connection_id": finding.connection_id,
        "setting": finding.setting,
    }


def _bucket(report: Report) -> tuple[dict[str, list[dict]], dict[str, list[dict]], list[dict]]:
    """Split findings by what they attach to: an edge, a node, or the rig itself.

    A finding that names a connection paints on that edge even when it also names a unit;
    otherwise a unit-scoped finding paints on the node; the rest are rig-level.
    """
    on_edges: dict[str, list[dict]] = {}
    on_nodes: dict[str, list[dict]] = {}
    rig: list[dict] = []
    for group in (report.errors, report.warnings, report.info):
        for finding in group:
            entry = _finding(finding)
            if finding.connection_id:
                on_edges.setdefault(finding.connection_id, []).append(entry)
            elif finding.unit_id:
                on_nodes.setdefault(finding.unit_id, []).append(entry)
            else:
                rig.append(entry)
    return on_edges, on_nodes, rig


def _positions(setup: SetupConfiguration) -> dict[str, dict[str, int]]:
    """Deterministic auto-layout: sources left, sinks right, everything else in between.

    Nothing is stored. The rule is deliberately dull: a unit that only sends is a source,
    a unit that only receives is a sink, and a unit that does both (or neither) sits in the
    middle column; rows follow `unit_id` order.
    """
    outgoing = {participant.unit_id: 0 for participant in setup.participants}
    incoming = {participant.unit_id: 0 for participant in setup.participants}
    for connection in setup.connections:
        sender = connection.from_endpoint.partition(".")[0]
        receiver = connection.to_endpoint.partition(".")[0]
        if sender in outgoing:
            outgoing[sender] += 1
        if receiver in incoming:
            incoming[receiver] += 1

    columns: dict[int, list[str]] = {0: [], 1: [], 2: []}
    for unit_id in sorted(outgoing):
        if outgoing[unit_id] and not incoming[unit_id]:
            columns[0].append(unit_id)
        elif incoming[unit_id] and not outgoing[unit_id]:
            columns[2].append(unit_id)
        else:
            columns[1].append(unit_id)

    positions: dict[str, dict[str, int]] = {}
    for column, unit_ids in columns.items():
        for row, unit_id in enumerate(unit_ids):
            positions[unit_id] = {"x": column * COLUMN_X, "y": row * ROW_Y}
    return positions


def build_graph(ref: str, root: Path = ROOT) -> dict[str, Any]:
    """One rig as a renderable graph. Read-only: nothing is written, nothing is judged here."""
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        raise GraphError(problem.message if problem else f"setup {ref!r} not found")
    devices, _device_problems = load_device_classes(root)  # problems surface through the report
    inventory, _inventory_problem = load_inventory(root)
    report = validate_setup(ref, root=root)

    units = {unit.unit_id: unit for unit in inventory.units} if inventory is not None else {}
    names = Names(setup, units, devices)
    positions = _positions(setup)
    edge_findings, node_findings, rig_findings = _bucket(report)
    box = cablebox.load()

    used_ports: set[str] = set()
    for connection in setup.connections:
        used_ports.add(connection.from_endpoint)
        used_ports.add(connection.to_endpoint)

    nodes: list[dict[str, Any]] = []
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit is not None else None
        ports = []
        for port in device.ports if device is not None else []:
            key = f"{participant.unit_id}.{port.id}"
            ports.append(
                {
                    "id": port.id,
                    "label": port.label,
                    "dir": port.dir,
                    "signal": port.signal,
                    "connector": port.connector,
                    "level": port.level,
                    "pair_with": port.pair_with,
                    "connected": key in used_ports,
                }
            )
        nodes.append(
            {
                "unit_id": participant.unit_id,
                "label": names.unit(participant.unit_id),
                "device_id": unit.device_id if unit is not None else None,
                "role": participant.role or "",
                "owned": bool(unit.owned) if unit is not None else False,
                "availability": unit.availability if unit is not None else None,
                "settings": resolved_settings(device, participant) if device is not None else {},
                "ports": ports,
                "findings": node_findings.get(participant.unit_id, []),
                "layout": positions.get(participant.unit_id, {"x": 0, "y": 0}),
            }
        )

    edges: list[dict[str, Any]] = []
    for connection in setup.connections:
        sender_unit, _, sender_port = connection.from_endpoint.partition(".")
        receiver_unit, _, receiver_port = connection.to_endpoint.partition(".")
        item, offer = cablebox.lookup(connection.cable, connection.length_cm, box)
        edges.append(
            {
                "id": connection.id,
                "signal": connection.signal,
                "from": {
                    "unit_id": sender_unit,
                    "port_id": sender_port,
                    "label": f"{names.unit(sender_unit)} {sender_port}",
                },
                "to": {
                    "unit_id": receiver_unit,
                    "port_id": receiver_port,
                    "label": f"{names.unit(receiver_unit)} {receiver_port}",
                },
                "cable": connection.cable,
                "length_cm": connection.length_cm,
                "cable_class": item.id if item is not None else None,
                "cable_known": item is not None,
                "cable_priced": offer is not None,
                "notes": connection.notes,
                "gain_staging": connection.gain_staging,
                "findings": edge_findings.get(connection.id, []),
            }
        )

    return {
        "setup_id": setup.setup_id,
        "name": setup.name,
        "summary": (setup.summary or "").strip(),
        "mode": setup.mode,
        "require_owned": setup.require_owned,
        "nodes": nodes,
        "edges": edges,
        "panels": {
            "counts": {
                "errors": len(report.errors),
                "warnings": len(report.warnings),
                "info": len(report.info),
            },
            "rig_findings": rig_findings,
            "channel_map": report.channel_map,
            "acquisitions": report.acquisitions,
            "cables": cablebox.pick_list(setup, owned_cable_rows(inventory), box),
            "timebase": setup.timebase.model_dump(exclude_none=True) if setup.timebase is not None else None,
        },
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Render one rig as a read-only view model (JSON).")
    parser.add_argument("--setup", required=True, help="setup_id or path to a setup YAML")
    parser.add_argument("--root", default=str(ROOT), help="repository root to read from")
    parser.add_argument("--json", action="store_true", help="print the graph as JSON (the default)")
    parser.add_argument(
        "--check", action="store_true", help="print one summary line; exit 1 only when the graph cannot be built"
    )
    args = parser.parse_args(argv)

    try:
        graph = build_graph(args.setup, root=Path(args.root))
    except GraphError as exc:
        print(f"error: {exc}")
        return 1

    if args.check:
        counts = graph["panels"]["counts"]
        print(
            f"{graph['setup_id']}: {len(graph['nodes'])} nodes, {len(graph['edges'])} edges, "
            f"{counts['errors']} errors, {counts['warnings']} warnings, {counts['info']} info "
            "(view model only - validation.py is the verdict)"
        )
        return 0

    print(json.dumps(graph, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

