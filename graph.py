"""The read-only view model: one rig as nodes, sockets, edges and findings.

Phase 3 of the roadmap (`ROADMAP.md`). This module is **pure**: it reads the three layers
plus the cablebox, asks `validation.py` for the findings, and returns a JSON-able graph.
It writes nothing and knows nothing about a browser, so a canvas is a renderer rather
than a second brain - the view the CLI prints is exactly the view a UI draws.

    python graph.py --setup fsh_live --json     # the whole view model
    python graph.py --setup fsh_live --check    # one summary line; exit 1 only when it cannot build

Layout is derived unless the rig has a stored layout beside it: columns come from the
connection graph (sources -> middle -> sinks) and rows from `unit_id` order, so the same
rig always draws the same way. `setups/<setup_id>.layout.yaml` holds the positions a human
dragged, and it is read here and nowhere else - `validation.py` and `runbook.py` never see
it, because where a card sits is presentation, not spec. A missing or unreadable layout
file is not a fault: the derived layout is always available.

The arbiter is still `validation.py`; `--check` reports what the rig looks like, not whether
it is legal - a rig with errors still renders, with the errors painted on it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional

import cablebox
import yaml
from runbook import SECTIONS, Names
from schema import DeviceDefinition, SetupConfiguration, SetupLayout, TONE_TOKENS
from validation import (
    Finding,
    LAYOUT_SUFFIX,
    Layers,
    Report,
    channel_rows,
    channel_sharing,
    load_layers,
    load_setup,
    owned_cable_rows,
    relevance,
    resolved_settings,
    setting_default,
    validate_setup,
)

ROOT = Path(__file__).resolve().parent
COLUMN_X = 460  # column pitch: a card plus the space a cable needs between two columns
COLUMN_GAP = 40  # vertical gap between two cards in the same column
CARD_WIDTH = 300
CARD_HEIGHT_MIN = 96  # a unit whose class is missing still gets a card
CARD_HEADER = 44  # unit label, role and badges
CARD_PADDING = 12  # top and bottom padding, in total
SOCKET_ROW = 22  # one port label row, matching the stylesheet

#: The stored layout: a sibling file, never a block inside the setup.
LAYOUT_SCHEMA_COMMENT = "# yaml-language-server: $schema=../schemas/setup_layout.schema.json"


class GraphError(Exception):
    """The rig cannot be rendered: missing setup, or a layer that will not load."""


def finding_dict(finding: Finding) -> dict[str, Any]:
    """Findings stay machine-addressable: a canvas paints by unit / connection id."""
    return {
        "severity": finding.severity,
        "code": finding.code,
        "message": finding.message,
        "unit_id": finding.unit_id,
        "connection_id": finding.connection_id,
        "setting": finding.setting,
    }


def drawable_ports(device: Optional[DeviceDefinition]) -> list[Any]:
    """The ports a canvas draws: a power inlet has nothing to connect to there.

    Power stays in the class and in the build sheet's appendix - only the canvas has no use for it,
    because nobody patches a DC barrel into another machine.
    """
    if device is None:
        return []
    return [port for port in device.ports if port.signal != "power"]


def socket_rows(device: Optional[DeviceDefinition]) -> int:
    """How many label rows a card needs: one per drawn port.

    A `bidir` or `passive_thru` jack used to occupy a row in each column, which made one USB socket
    look like a USB in *and* a USB out. It is one jack, so it is one row and one label, with a
    handle on each side it can carry a cable.
    """
    return len(drawable_ports(device))


def card_height(device: Optional[DeviceDefinition]) -> int:
    """The height a renderer must reserve, so the auto-layout can never stack two cards."""
    if device is None:
        return CARD_HEIGHT_MIN
    return max(CARD_HEIGHT_MIN, CARD_PADDING + CARD_HEADER + socket_rows(device) * SOCKET_ROW)


def port_label(device: Optional[DeviceDefinition], port_id: str) -> str:
    """The text on the chassis, falling back to the id when the class is missing or the id unknown."""
    for port in device.ports if device is not None else []:
        if port.id == port_id:
            return port.label
    return port_id


def display_names(units: dict[str, Any], devices: dict[str, DeviceDefinition]) -> dict[str, str]:
    """`Drehbank 2`, not `Drehbank (2nd)` and not `drehbank_2`: a number only when a model repeats.

    Ordinals follow `unit_id` order within one device class, so a machine keeps the same number in
    the palette and on the canvas.
    """
    per_class: dict[str, list[str]] = {}
    for unit_id in sorted(units):
        per_class.setdefault(units[unit_id].device_id, []).append(unit_id)
    names: dict[str, str] = {}
    for device_id, unit_ids in per_class.items():
        device = devices.get(device_id)
        model = device.identity.model if device is not None else device_id
        for index, unit_id in enumerate(unit_ids, start=1):
            names[unit_id] = f"{model} {index}" if len(unit_ids) > 1 else model
    return names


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
            entry = finding_dict(finding)
            if finding.connection_id:
                on_edges.setdefault(finding.connection_id, []).append(entry)
            elif finding.unit_id:
                on_nodes.setdefault(finding.unit_id, []).append(entry)
            else:
                rig.append(entry)
    return on_edges, on_nodes, rig


def _positions(
    setup: SetupConfiguration, devices: dict[str, DeviceDefinition], units: dict[str, Any]
) -> dict[str, dict[str, int]]:
    """Deterministic auto-layout: sources left, sinks right, everything else in between.

    Nothing is stored. The rule is deliberately dull: a unit that only sends is a source,
    a unit that only receives is a sink, and a unit that does both (or neither) sits in the
    middle column; rows follow `unit_id` order.

    A column is stacked, not gridded: each card claims its estimated height plus
    `COLUMN_GAP`, so a machine with many sockets (the L6max has 21) can never collide
    with the one below it.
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
        cursor = 0
        for unit_id in unit_ids:
            unit = units.get(unit_id)
            device = devices.get(unit.device_id) if unit is not None else None
            positions[unit_id] = {"x": column * COLUMN_X, "y": cursor}
            cursor += card_height(device) + COLUMN_GAP
    return positions


def layout_path(setup_id: str, root: Path = ROOT) -> Path:
    """`setups/<setup_id>.layout.yaml`: beside the rig, never inside it."""
    return root / "setups" / f"{setup_id}{LAYOUT_SUFFIX}"


def load_layout(setup_id: str, root: Path = ROOT) -> Optional[SetupLayout]:
    """The stored positions, or `None` when there are none to use.

    A layout is presentation, so nothing here may stop a rig from being drawn: a missing
    file, unreadable YAML, a schema violation or a file that belongs to another rig all
    mean the same thing - fall back to the derived layout.
    """
    path = layout_path(setup_id, root)
    if not path.is_file():
        return None
    try:
        layout = SetupLayout.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    except (OSError, yaml.YAMLError, ValueError):
        return None
    return layout if layout.setup_id == setup_id else None


def _apply_layout(
    positions: dict[str, dict[str, Any]], layout: Optional[SetupLayout]
) -> dict[str, dict[str, Any]]:
    """Stored positions win; ids the rig does not have are ignored, not errors.

    A machine the layout has never seen keeps its derived position, so adding a unit to a
    rig cannot push the others around and cannot make the canvas fail.
    """
    if layout is None:
        return positions
    merged = dict(positions)
    for unit_id, spot in layout.positions.items():
        if unit_id in merged:
            merged[unit_id] = {"x": spot.x, "y": spot.y}
    return merged


def layout_document(
    setup_id: str,
    positions: dict[str, Any],
    device_colors: Optional[dict[str, str]] = None,
    cable_colors: Optional[dict[str, str]] = None,
) -> dict[str, Any]:
    """The document to write, built through the schema model - never a hand-assembled dict."""
    try:
        model = SetupLayout(
            setup_id=setup_id,
            positions=positions,
            device_colors=device_colors or {},
            cable_colors=cable_colors or {},
        )
    except ValueError as problem:  # pydantic's ValidationError is a ValueError
        raise GraphError(f"{setup_id}: the layout was rejected by the schema - {problem}") from problem
    document = model.model_dump(exclude_none=True)
    for key in ("device_colors", "cable_colors"):
        if not document.get(key):
            document.pop(key, None)
    return document


def render_layout_yaml(document: dict[str, Any]) -> str:
    """Same shape as `builder.render_device_yaml`: the schema pointer, then a stable dump."""
    SetupLayout.model_validate(document)  # never write what the schema would not accept
    return LAYOUT_SCHEMA_COMMENT + "\n" + yaml.safe_dump(document, sort_keys=False, allow_unicode=True)


def setting_form(ref: str, unit_id: str, root: Path = ROOT) -> dict[str, Any]:
    """One machine's declared settings, resolved for this rig: what the Device tab's form shows.

    Pure and derived: the class owns every option and the lane a setting applies to, the rig owns
    the value, and `set` says which of the two answered. Nothing is written and nothing is judged.
    """
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        raise GraphError(problem.message if problem else f"setup {ref!r} not found")
    layers = load_layers(root)
    participant = next((item for item in setup.participants if item.unit_id == unit_id), None)
    if participant is None:
        raise GraphError(f"{unit_id} is not a participant of {setup.setup_id}")
    unit = layers.units.get(unit_id)
    if unit is None:
        raise GraphError(f"{unit_id!r} is not a unit in inventory.yaml")
    device = layers.devices.get(unit.device_id)
    if device is None:
        raise GraphError(f"{unit_id} names device class {unit.device_id!r}, which does not load")

    resolved = resolved_settings(device, participant)

    def entry(scope: str, lane: Any, setting: Any) -> dict[str, Any]:
        key = setting.id if lane is None else f"{lane.id}.{setting.id}"
        return {
            "key": key,
            "label": setting.label or setting.id,
            "menu_path": getattr(setting, "menu_path", None),
            "kind": setting.kind,
            "options": list(setting.options) if setting.options else None,
            "minimum": getattr(setting, "minimum", None),
            "maximum": getattr(setting, "maximum", None),
            "step": getattr(setting, "step", None),
            "unit": getattr(setting, "unit", None),
            "off_allowed": bool(getattr(setting, "off_allowed", False)),
            "auto_allowed": bool(getattr(setting, "auto_allowed", False)),
            "direction": getattr(setting, "direction", None),
            "scope": scope,
            "lane": lane.id if lane is not None else None,
            "lane_label": lane.label if lane is not None else None,
            "default": setting_default(setting, lane),
            "value": resolved.get(key),
            "set": key in participant.settings,
            "grade": getattr(setting, "grade", "setting"),
            "relevance": relevance(setup, device, participant, setting),
            "notes": getattr(setting, "notes", None),
        }

    entries = [entry("device", None, setting) for setting in device.configurable_settings]
    for part in device.parts:
        for setting in device.part_settings:
            if setting.parts and part.id not in setting.parts:
                continue
            entries.append(entry("part", part, setting))
    for port in device.ports:
        for setting in device.port_settings:
            if setting.ports and port.id not in setting.ports:
                continue
            entries.append(entry("port", port, setting))

    return {
        "setup_id": setup.setup_id,
        "unit_id": unit_id,
        "device_id": unit.device_id,
        "model": device.identity.model,
        "settings": entries,
    }


def _channel_plan(
    setup: SetupConfiguration,
    devices: dict[str, DeviceDefinition],
    units: dict[str, Any],
    display: dict[str, str],
) -> dict[str, Any]:
    """The channel map as rows plus the sharing it implies, for a table instead of one long line.

    Derived from the same `channel_rows()` the validator renders its string from, so the two can
    never disagree; the labels here are presentation and nothing is stored.
    """
    devices_by_unit: dict[str, DeviceDefinition] = {}
    resolved_by_unit: dict[str, dict[str, Any]] = {}
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit is not None else None
        if device is None:
            continue
        devices_by_unit[participant.unit_id] = device
        resolved_by_unit[participant.unit_id] = resolved_settings(device, participant)

    rows = channel_rows(setup.participants, resolved_by_unit, devices_by_unit)
    sharing = channel_sharing(rows)
    for row in rows:
        device = devices_by_unit[row["unit_id"]]
        lane = next(
            (item for item in [*device.parts, *device.ports] if item.id == row["lane"]), None
        )
        setting = next(
            (
                item
                for item in [*device.part_settings, *device.port_settings]
                if item.id == row["setting"]
            ),
            None,
        )
        row["unit_label"] = display.get(row["unit_id"], row["unit_id"])
        row["lane_label"] = getattr(lane, "label", None) or row["lane"]
        row["setting_label"] = getattr(setting, "label", None) or row["setting"]
        row["shared"] = row["channel"] is not None and str(row["channel"]) in sharing
    return {"rows": rows, "shared": sharing}


def _classes(
    setup: SetupConfiguration,
    devices: dict[str, DeviceDefinition],
    units: dict[str, Any],
    display: dict[str, str],
) -> list[dict[str, Any]]:
    """Every class the studio knows, with the units that exist for it — the palette's one source.

    Class-first on purpose (item 103b): a **class** is what a model can do and a **unit** is which
    machine exists, and the owner browses by the first. Grouping here rather than in the browser is
    what keeps it one structure: a canvas cannot group by a field the model stopped sending, and a
    second join would be a second source of truth.

    A class with **no unit** is listed too, and that is the gap this closes - `devices/` is the
    library, `inventory.yaml` is the shelf, so a model nobody owns yet is exactly what "add a machine
    I already know" has to find. A unit already in this rig stays visible with `in_rig: true`:
    "both Drehbanks are in the rig" is information, not an absence.
    """
    taken = {participant.unit_id for participant in setup.participants}
    by_class: dict[str, list[dict[str, Any]]] = {device_id: [] for device_id in devices}
    for unit_id in sorted(units):
        unit = units[unit_id]
        if unit.device_id not in by_class:
            # A unit naming a class that does not load is a finding, not a palette row.
            continue
        by_class[unit.device_id].append(
            {
                "unit_id": unit_id,
                "label": display.get(unit_id, unit_id),
                "owned": bool(unit.owned),
                "availability": unit.availability,
                "in_rig": unit_id in taken,
            }
        )

    rows: list[dict[str, Any]] = []
    for device_id, device in devices.items():
        identity = device.identity
        rows.append(
            {
                "device_id": device_id,
                "brand": identity.brand or identity.manufacturer,
                "model": identity.model,
                "category": list(identity.category),
                "units": by_class[device_id],
                "addable": sum(1 for unit in by_class[device_id] if not unit["in_rig"]),
            }
        )
    rows.sort(
        key=lambda row: (
            row["category"][0] if row["category"] else "zzz",
            row["brand"].lower(),
            row["model"].lower(),
            row["device_id"],
        )
    )
    return rows


def _endpoint_label(
    unit_id: str,
    port_id: str,
    display: dict[str, str],
    units: dict[str, Any],
    devices: dict[str, DeviceDefinition],
    names: Names,
) -> str:
    """`Drehbank 2 MIDI OUT`, never `drehbank_2.midi_out_thru_merge`."""
    unit = units.get(unit_id)
    device = devices.get(unit.device_id) if unit is not None else None
    return f"{display.get(unit_id) or names.unit(unit_id)} {port_label(device, port_id)}"


def cable_totals(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Sum the pick list here, once, so the panel prints numbers instead of adding them.

    Cable costs are real catalogue prices and may be summed. A machine's price is an
    estimate or a range, which is why acquisitions are counted and never totalled.
    """
    priced = [row["cost_eur"] for row in rows if row.get("cost_eur") is not None]
    return {
        "lines": len(rows),
        "packs": sum(row.get("packs") or 0 for row in rows),
        "need": sum(row.get("need") or 0 for row in rows),
        "buy": sum(row.get("buy") or 0 for row in rows),
        "pull": sum(row.get("pull") or 0 for row in rows),
        "eur": round(sum(priced), 2) if priced else None,
        "unpriced": sum(1 for row in rows if row.get("cost_eur") is None),
    }


def build_graph(
    ref: str,
    root: Path = ROOT,
    *,
    layers: Optional[Layers] = None,
    report: Optional[Report] = None,
) -> dict[str, Any]:
    """One rig as a renderable graph. Read-only: nothing is written, nothing is judged here.

    `layers` and `report` let a caller that already loaded and judged the rig hand its work over:
    a canvas edit used to load the device classes twice and validate the whole rig again just to
    answer with the graph it had already computed.
    """
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        raise GraphError(problem.message if problem else f"setup {ref!r} not found")
    layers = layers if layers is not None else load_layers(root)
    devices, units = layers.devices, layers.units
    report = report if report is not None else validate_setup(ref, root=root)
    inventory = layers.inventory

    names = Names(setup, units, devices)
    display = display_names(units, devices)
    layout = load_layout(setup.setup_id, root)
    positions = _apply_layout(_positions(setup, devices, units), layout)
    device_colors = layout.device_colors if layout is not None else {}
    cable_colors = layout.cable_colors if layout is not None else {}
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
        for port in drawable_ports(device):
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
                "label": display.get(participant.unit_id) or names.unit(participant.unit_id),
                "device_id": unit.device_id if unit is not None else None,
                "role": participant.role or "",
                "owned": bool(unit.owned) if unit is not None else False,
                "availability": unit.availability if unit is not None else None,
                "settings": resolved_settings(device, participant) if device is not None else {},
                "ports": ports,
                "findings": node_findings.get(participant.unit_id, []),
                "tone": device_colors.get(participant.unit_id),
                "layout": positions.get(participant.unit_id, {"x": 0, "y": 0}),
                "size": {"width": CARD_WIDTH, "height": card_height(device)},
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
                    "label": _endpoint_label(sender_unit, sender_port, display, units, devices, names),
                },
                "to": {
                    "unit_id": receiver_unit,
                    "port_id": receiver_port,
                    "label": _endpoint_label(receiver_unit, receiver_port, display, units, devices, names),
                },
                "cable": connection.cable,
                "length_cm": connection.length_cm,
                "cable_class": item.id if item is not None else None,
                "cable_known": item is not None,
                "cable_priced": offer is not None,
                "notes": connection.notes,
                "gain_staging": connection.gain_staging,
                "tone": cable_colors.get(connection.id),
                "findings": edge_findings.get(connection.id, []),
            }
        )

    cable_rows = cablebox.pick_list(setup, owned_cable_rows(inventory), box)

    return {
        "setup_id": setup.setup_id,
        "name": setup.name,
        "summary": (setup.summary or "").strip(),
        "mode": setup.mode,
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
            "channel_plan": _channel_plan(setup, devices, units, display),
            "acquisitions": report.acquisitions,
            "cables": cable_rows,
            "cable_totals": cable_totals(cable_rows),
            "classes": _classes(setup, devices, units, display),
            "cablebox": [
                {
                    "id": item.id,
                    "name": item.name,
                    "lengths": [offer.length_cm for offer in item.offers],
                }
                for item in box.classes
            ],
            #: The parts of the build sheet, so a canvas offers the generator's own vocabulary
            #: instead of hard-coding section names that could drift from `runbook.SECTIONS`.
            "runbook_sections": [
                {"id": section.id, "title": section.title, "group": section.group}
                for section in SECTIONS
            ],
            "timebase": setup.timebase.model_dump(exclude_none=True) if setup.timebase is not None else None,
            "tones": list(TONE_TOKENS),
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

