"""Deterministic field guide for one setup (roadmap phase 2).

The guide is *derived* and never invents anything: machines and roles come from
the setup and the inventory, cables from `connections`, values from
`resolved_settings` (a setup value, else the documented class default, else
floating), and findings from `validation.py`.

Shape (see ARCHITECTURE.md §10 F):
    1. What you need          machines, then cable quantities
    2. Connect it in this order    the one place a route is written
    3. Set these machines     one card per device, last; the router is a card too
    Appendices A-E            power, channels, controllers, troubleshooting, notes

    render_markdown(book)  -> what the agent prints
    render_html(book)      -> A4 print sheet; the browser saves it as PDF

CLI:
    python runbook.py --setup current_studio            # -> runbooks/current_studio.md
    python runbook.py --setup current_studio --format html
    python runbook.py --setup current_studio --stdout   # print instead of writing
    python runbook.py --setup fsh_live --no-appendices  # body only (one-page field guide)
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from schema import (
    ConfigurableSetting,
    DeviceDefinition,
    Inventory,
    InventoryUnit,
    SetupConfiguration,
    SetupConnection,
)
from validation import (
    Report,
    load_device_classes,
    load_inventory,
    load_setup,
    resolved_settings,
    validate_setup,
)

ROOT = Path(__file__).resolve().parent

# Every generated build sheet lives here. `_example_desk.yaml` is the template rig,
# so its sheet is the committed format sample; real rigs' sheets are derived and
# therefore ignored by git - regenerate instead of committing them.
RUNBOOKS_DIR = ROOT / "runbooks"

MIDI_SIGNALS = {"midi", "clock"}
UNSPECIFIED_CABLE = "unspecified cable"

# Faults: symptom -> what to check. Notes: a label for "legal and deliberate".
SYMPTOMS = {
    "MIDI_POLARITY_MISMATCH": ("A MIDI link cannot work", "Type A and Type B are crossed"),
    "ADAPTER_REQUIRED": ("A cable does not fit", "an adapter is required"),
    "XLR_ADAPTER_REQUIRED": ("A cable does not fit", "XLR and jack need an adapter"),
    "CONNECTOR_ADAPTER_REQUIRED": ("A cable does not fit", "the connectors differ - check the adapter"),
    "USB_CONNECTOR_MISMATCH": ("A USB link cannot work", "USB-B and USB-C need a hub or adapter"),
    "SIGNAL_MISMATCH": ("A cable joins two different signals", "rewire it; a signal cannot change in a cable"),
    "DIRECTION_INVALID": ("A cable has no receiver", "one end must be an output and the other an input"),
    "MIDI_FEEDBACK_LOOP": ("MIDI data loops", "break the cycle or turn the thru off"),
    "MULTIPLE_CLOCK_MASTERS": ("Clock runs at double or half speed", "turn off clock transmission on all but one unit"),
    "TIMEBASE_MASTER_NOT_TRANSMITTING": ("The declared master sends no clock", "pick a unit that transmits"),
    "CLOCK_SOURCE_UNDECLARED": ("Nothing is in charge of the clock", "declare a master, or set one unit to transmit"),
    "SETTING_NOT_APPLICABLE": ("A setting does not exist on that lane", "use a lane the setting applies to"),
    "SETTING_RELATION_INVALID": ("A paired range is inverted", "the low value must stay below the high one"),
    "NOT_OWNED": ("A participant is not owned", "acquire it or drop require_owned"),
    "UNIT_UNOWNED": ("A participant is not owned yet", "the rig is provisional - acquire it"),
    "UNIT_PROPOSED": ("A participant is missing from the inventory", "add the unit to inventory.yaml"),
    "ROUTING_UNPROGRAMMED": ("A router is cabled but unprogrammed", "nothing passes until a preset is written"),
}

NOTE_LABELS = {
    "CHANNEL_SHARED": "Channel shared",
    "BALANCE_MISMATCH": "Balanced into unbalanced",
    "MIDI_POLARITY_AGNOSTIC": "MIDI polarity not promised",
    "ADAPTER_DECLARED": "Adapter in use",
    "USB_HOST_CABLE": "USB host cable",
    "MIDI_CYCLE_INERT": "MIDI cycle carries nothing",
}


def output_path(setup_id: str, fmt: str, directory: Optional[Path] = None) -> Path:
    """Where a build sheet belongs: `<directory>/<setup_id>.<md|html>`."""
    return (RUNBOOKS_DIR if directory is None else directory) / f"{setup_id}.{fmt}"


class RunbookError(RuntimeError):
    """The layers cannot be turned into a sheet."""


@dataclass
class Machine:
    unit_id: str
    name: str
    role: str
    owned: bool


@dataclass
class PatchStep:
    text: str
    cable: str = ""
    attention: str = ""


@dataclass
class CardRow:
    label: str
    value: str


@dataclass
class Matrix:
    columns: list[str]
    rows: list[tuple[str, list[str]]]


@dataclass
class CardGroup:
    title: str
    rows: list[CardRow] = field(default_factory=list)
    matrix: Optional[Matrix] = None


@dataclass
class Card:
    name: str
    role: str
    groups: list[CardGroup] = field(default_factory=list)
    leave: list[str] = field(default_factory=list)
    floating: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass
class ControlLine:
    unit: str
    bank: int
    knob: int
    channel: int
    cc: int
    label: str


@dataclass
class Runbook:
    setup_id: str
    name: str
    summary: str
    errors: int
    warnings: int
    notes: int
    machines: list[Machine]
    cable_totals: list[tuple[int, str]]
    patch: list[PatchStep]
    cards: list[Card]
    channel_plan: list[tuple[str, str, str]]
    controls: list[ControlLine]
    power: list[tuple[str, str, str, str]]
    quick_check: list[str]
    faults: list[tuple[str, str]]
    deliberate: list[tuple[str, str]]
    acquisitions: list[str]
    notes_text: str


def _units_by_id(inventory: Inventory) -> dict[str, InventoryUnit]:
    return {unit.unit_id: unit for unit in inventory.units}


def _load_layers(root: Path) -> tuple[dict[str, DeviceDefinition], Inventory]:
    devices, _ = load_device_classes(root)
    inventory, problem = load_inventory(root)
    if inventory is None:
        raise RunbookError(problem.message if problem else "inventory.yaml could not be loaded")
    return devices, inventory


ACRONYMS = {"midi", "usb", "cv", "cc", "fx", "ab", "cd", "ch", "io", "trs", "din", "pc", "ac", "dc", "v"}


def humanize(token: str) -> str:
    """`in_ab_source` -> "In AB Source"; documented acronyms stay uppercase."""
    words = [word for word in token.replace("_", " ").split() if word]
    text = " ".join(word.upper() if word.lower() in ACRONYMS else word.capitalize() for word in words)
    return (text[:1].upper() + text[1:]) if text else token


def _setting_label(setting: ConfigurableSetting) -> str:
    path = setting.menu_path or ""
    if " > " in path:
        return path.rsplit(" > ", 1)[1].strip()
    return humanize(setting.id)


def _group_title(setting: ConfigurableSetting) -> str:
    path = setting.menu_path or ""
    if " > " in path:
        return path.rsplit(" > ", 1)[0].replace(" > ", " › ")
    return "Settings"


class Names:
    """Human names for units, ports and parts. `unit_id` stays in the YAML."""

    def __init__(self, setup: SetupConfiguration, units: dict[str, InventoryUnit], devices: dict[str, DeviceDefinition]):
        self._units = units
        self._devices = devices
        raw = {participant.unit_id: self._raw(participant.unit_id) for participant in setup.participants}
        counts = Counter(raw.values())
        seen: dict[str, int] = {}
        self._names: dict[str, str] = {}
        for unit_id in sorted(raw):
            name = raw[unit_id]
            if counts[name] > 1:
                seen[name] = seen.get(name, 0) + 1
                name = f"{name} {seen[name]}"
            self._names[unit_id] = name

    def _raw(self, unit_id: str) -> str:
        unit = self._units.get(unit_id)
        if unit is None:
            return unit_id
        if unit.label:
            return unit.label
        device = self._devices.get(unit.device_id)
        return device.identity.model if device is not None else unit.device_id

    def unit(self, unit_id: Optional[str]) -> str:
        if not unit_id:
            return ""
        return self._names.get(unit_id, unit_id)

    def device(self, unit_id: str) -> Optional[DeviceDefinition]:
        unit = self._units.get(unit_id)
        return self._devices.get(unit.device_id) if unit is not None else None

    def port_label(self, unit_id: str, port_id: str) -> str:
        device = self.device(unit_id)
        if device is not None:
            for port in device.ports:
                if port.id == port_id:
                    return port.label
        return port_id

    def endpoint(self, endpoint: str) -> str:
        unit_id, _, port_id = endpoint.partition(".")
        return f"{self.unit(unit_id)} {self.port_label(unit_id, port_id)}"

    def part(self, unit_id: str, part: Any) -> str:
        return f"{self.unit(unit_id)} {part.label or part.id}"


def _findings_by_connection(report: Report) -> dict[str, list[Any]]:
    findings: dict[str, list[Any]] = {}
    for bucket in (report.errors, report.warnings, report.info):
        for finding in bucket:
            if finding.connection_id:
                findings.setdefault(finding.connection_id, []).append(finding)
    return findings


def _bom(setup: SetupConfiguration) -> list[tuple[int, str]]:
    """Cable quantities only - routes live in the patch list, once."""
    totals = Counter(connection.cable or UNSPECIFIED_CABLE for connection in setup.connections)
    return [(qty, cable) for cable, qty in sorted(totals.items(), key=lambda item: (-item[1], item[0].lower()))]


def _order_midi(connections: list[SetupConnection], start: Optional[str]) -> list[SetupConnection]:
    """Breadth-first from the clock master, so the chain is built master-first."""
    outgoing: dict[str, list[SetupConnection]] = {}
    for connection in connections:
        source, _, _ = connection.from_endpoint.partition(".")
        outgoing.setdefault(source, []).append(connection)
    ordered: list[SetupConnection] = []
    queue: list[str] = [start] if start else sorted(outgoing)
    visited: set[str] = set()
    while queue:
        unit = queue.pop(0)
        if unit in visited:
            continue
        visited.add(unit)
        for connection in sorted(outgoing.get(unit, []), key=lambda item: item.id):
            if connection in ordered:
                continue
            ordered.append(connection)
            target, _, _ = connection.to_endpoint.partition(".")
            queue.append(target)
    for connection in sorted(connections, key=lambda item: (item.from_endpoint, item.id)):
        if connection not in ordered:
            ordered.append(connection)
    return ordered


def _attention(findings: list[Any], connection: SetupConnection) -> str:
    """Only faults earn a line on a step; notes stay in the troubleshooting appendix."""
    messages: list[str] = []
    if connection.gain_staging:
        messages.append("gain: " + connection.gain_staging)
    for finding in findings:
        if finding.severity == "info":
            continue
        message = finding.message.replace(f"connection {finding.connection_id}: ", "")
        if message not in messages:
            messages.append(message)
    return "; ".join(messages)


def _patch(setup: SetupConfiguration, report: Report, names: Names) -> list[PatchStep]:
    findings = _findings_by_connection(report)
    master = setup.timebase.master if setup.timebase else None
    start = None if master in (None, "external") else master
    midi = [connection for connection in setup.connections if connection.signal in MIDI_SIGNALS]
    audio = sorted(
        (connection for connection in setup.connections if connection.signal == "audio"),
        key=lambda item: (item.to_endpoint, item.from_endpoint),
    )
    other = [
        connection
        for connection in setup.connections
        if connection.signal not in MIDI_SIGNALS and connection.signal != "audio"
    ]
    steps: list[PatchStep] = []
    for connection in _order_midi(midi, start) + audio + other:
        steps.append(
            PatchStep(
                text=f"{names.endpoint(connection.from_endpoint)} → {names.endpoint(connection.to_endpoint)}",
                cable=connection.cable or "",
                attention=_attention(findings.get(connection.id, []), connection),
            )
        )
    return steps


def _machine_rows(
    setup: SetupConfiguration, units: dict[str, InventoryUnit], names: Names
) -> list[Machine]:
    machines: list[Machine] = []
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        machines.append(
            Machine(
                unit_id=participant.unit_id,
                name=names.unit(participant.unit_id),
                role=participant.role or "",
                owned=bool(unit.owned) if unit is not None else False,
            )
        )
    return machines


def _port_label(device: DeviceDefinition, port_id: str) -> str:
    for port in device.ports:
        if port.id == port_id:
            return port.label
    return port_id


def _matrix_title(device: DeviceDefinition) -> str:
    """Name the matrix after its lanes; effect lanes never name a track list."""
    lanes = [part for part in device.parts if part.kind != "fx_part"]
    words = {(part.label or part.id).split(" ")[0].lower() for part in lanes}
    if len(words) == 1:
        word = words.pop()
        if word in ("track", "channel", "slot", "part"):
            return {"track": "Tracks", "channel": "Channels", "slot": "Slots", "part": "Parts"}[word]
    kinds = {part.kind for part in lanes}
    if kinds and kinds <= {"audio_track", "midi_track"}:
        return "Tracks"
    if kinds == {"mixer_channel"}:
        return "Channels"
    if kinds == {"midi_part"}:
        return "Parts"
    return "Per-lane settings"


def _part_matrix(
    device: DeviceDefinition, resolved: dict[str, Any], set_ids: set[str]
) -> Optional[Matrix]:
    """Only lanes this rig sets; a cell left at its default is a dot."""
    if not device.part_settings or not device.parts:
        return None
    cells: dict[str, dict[str, str]] = {}
    columns: list[str] = []
    for part_setting in device.part_settings:
        for part in device.parts:
            if part_setting.parts and part.id not in part_setting.parts:
                continue
            key = f"{part.id}.{part_setting.id}"
            if key not in set_ids:
                continue
            cells.setdefault(part.id, {})[part_setting.id] = str(resolved.get(key, ""))
            if part_setting.id not in columns:
                columns.append(part_setting.id)
    if not columns:
        return None
    rows = [
        (part.label or part.id, [cells[part.id].get(setting_id, "·") for setting_id in columns])
        for part in device.parts
        if part.id in cells
    ]
    return Matrix([humanize(setting_id) for setting_id in columns], rows)


GROUP_ORDER = ("Preset", "Routes", "Port names", "Filters")


def _ordered_groups(groups: dict[str, CardGroup]) -> list[CardGroup]:
    head = [groups.pop(title) for title in GROUP_ORDER if title in groups]
    return head + list(groups.values())


def _unique_labels(settings: list[ConfigurableSetting]) -> dict[str, str]:
    """Disambiguate settings that share a last menu segment (two "PCH IN" rows)."""
    base = {setting.id: _setting_label(setting) for setting in settings}
    counts = Counter(base.values())
    parents: dict[str, Counter] = {}
    for setting in settings:
        label = base[setting.id]
        if counts[label] > 1:
            parts = (setting.menu_path or "").split(" > ")
            parent = parts[-2].strip() if len(parts) > 1 else ""
            parents.setdefault(label, Counter())[parent or humanize(setting.id)] += 1
    labels: dict[str, str] = {}
    for setting in settings:
        label = base[setting.id]
        if counts[label] > 1:
            parts = (setting.menu_path or "").split(" > ")
            parent = parts[-2].strip() if len(parts) > 1 else ""
            if not parent or parent == label or parents[label][parent] > 1:
                parent = humanize(setting.id)
            label = f"{label} ({parent})"
        labels[setting.id] = label
    return labels


def _card(participant: Any, device: DeviceDefinition, names: Names) -> Card:
    resolved = resolved_settings(device, participant)
    set_ids = set(participant.settings)
    groups: dict[str, CardGroup] = {}
    leave: list[str] = []
    floating: list[str] = []
    notes: list[str] = []
    labels = _unique_labels(device.configurable_settings)

    for setting in device.configurable_settings:
        label = labels[setting.id]
        value = resolved.get(setting.id)
        if value is None:
            floating.append(label)
        elif setting.id in set_ids:
            title = _group_title(setting)
            groups.setdefault(title, CardGroup(title)).rows.append(CardRow(label, str(value)))
        else:
            leave.append(label)

    matrix = _part_matrix(device, resolved, set_ids)
    if matrix is not None:
        title = _matrix_title(device)
        groups.setdefault(title, CardGroup(title, matrix=matrix))
        if any(setting.id == "machine" for setting in device.part_settings):
            notes.append("Machine and input values are stored per lane - they apply to the part used live.")

    if participant.routing_preset is not None:
        presets = device.routing.presets if device.routing is not None else None
        value = str(participant.routing_preset)
        if presets:
            value += f" of {presets} stored in the unit"
        groups.setdefault("Preset", CardGroup("Preset")).rows.append(CardRow("Preset", value))
    if participant.routing:
        labels = participant.port_labels
        group = groups.setdefault("Routes", CardGroup("Routes"))
        for number, link in enumerate(participant.routing, start=1):
            source = _port_label(device, link.from_port)
            target = _port_label(device, link.to_port)
            if link.from_port in labels:
                source += f' "{labels[link.from_port]}"'
            if link.to_port in labels:
                target += f' "{labels[link.to_port]}"'
            group.rows.append(CardRow(f"Route {number}", f"{source} → {target}"))
        notes.append("Match these routes exactly - any other link stays silent.")
    if participant.port_labels:
        group = groups.setdefault("Port names", CardGroup("Port names"))
        for port_id, label in sorted(participant.port_labels.items()):
            group.rows.append(CardRow(_port_label(device, port_id), f'"{label}"'))
    for port_filter in participant.filters:
        port = _port_label(device, port_filter.port)
        if port_filter.port in participant.port_labels:
            port += f' "{participant.port_labels[port_filter.port]}"'
        channels = ", ".join(str(channel) for channel in port_filter.channels) or "all"
        if port_filter.enabled:
            messages = ", ".join(port_filter.messages) or "all messages"
            groups.setdefault("Filters", CardGroup("Filters")).rows.append(
                CardRow(f"Filter on {port}", f"{messages} on channels {channels}")
            )
        else:
            leave.append(f"filter on {port} inactive (channels {channels})")

    return Card(
        name=names.unit(participant.unit_id),
        role=participant.role or "",
        groups=_ordered_groups(groups),
        leave=leave,
        floating=floating,
        notes=notes,
    )


def _cards(
    setup: SetupConfiguration, units: dict[str, InventoryUnit], devices: dict[str, DeviceDefinition], names: Names
) -> list[Card]:
    entries: list[tuple[Any, DeviceDefinition]] = []
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit is not None else None
        if device is not None:
            entries.append((participant, device))
    # A router's preset decides whether anything passes at all, so it comes first.
    entries.sort(key=lambda pair: 0 if (pair[0].routing or pair[0].filters) else 1)
    return [_card(participant, device, names) for participant, device in entries]


def _power_text(device: Optional[DeviceDefinition]) -> tuple[str, str]:
    if device is None or device.power is None:
        return ("unknown", "")
    power = device.power
    polarity = power.polarity.replace("_", " ") if power.polarity else ""
    adapter = ""
    if power.included_psu:
        adapter = power.included_psu
    elif power.dc_voltage_v:
        adapter = f"{power.dc_voltage_v:g} V DC"
        if power.dc_current_ma:
            adapter += f" / {power.dc_current_ma / 1000:g} A"
    if power.source == "external_adapter":
        return (adapter or "external adapter", polarity)
    if power.source == "internal_psu":
        return ("mains lead (internal supply)", polarity)
    if power.source == "usb_bus":
        return ("USB bus power", polarity)
    if power.source == "batteries":
        return ("batteries" + (f" ({power.battery})" if power.battery else ""), polarity)
    if power.source == "multiple":
        bits = [bit for bit in (adapter, "USB bus power" if power.usb_bus_power else "") if bit]
        return (", ".join(bits) or "see the device class", polarity)
    return ("see the device class", polarity)


def _power_rows(
    setup: SetupConfiguration, units: dict[str, InventoryUnit], devices: dict[str, DeviceDefinition], names: Names
) -> list[tuple[str, str, str, str]]:
    rows: list[tuple[str, str, str, str]] = []
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit is not None else None
        power, polarity = _power_text(device)
        rows.append((names.unit(participant.unit_id), power, polarity, participant.unit_id))
    return rows


def _channel_rows(
    setup: SetupConfiguration, units: dict[str, InventoryUnit], devices: dict[str, DeviceDefinition], names: Names
) -> list[tuple[str, str, str]]:
    part_owners: dict[str, list[str]] = {}
    device_owners: dict[str, list[str]] = {}
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit is not None else None
        if device is None:
            continue
        resolved = resolved_settings(device, participant)
        for part_setting in device.part_settings:
            if part_setting.kind != "channel":
                continue
            for part in device.parts:
                if part_setting.parts and part.id not in part_setting.parts:
                    continue
                token = str(resolved.get(f"{part.id}.{part_setting.id}", "")).strip()
                if token.isdigit():
                    part_owners.setdefault(token, []).append(names.part(participant.unit_id, part))
        for setting in device.configurable_settings:
            if setting.kind != "channel" and setting.unit != "channel":
                continue
            token = str(resolved.get(setting.id, "")).strip()
            if token.isdigit():
                device_owners.setdefault(token, []).append(
                    f"{names.unit(participant.unit_id)} ({_setting_label(setting)})"
                )
    rows: list[tuple[str, str, str]] = []
    for channel in sorted(set(part_owners) | set(device_owners), key=int):
        who = part_owners.get(channel, []) + device_owners.get(channel, [])
        rows.append((channel, ", ".join(who), "layering" if len(who) > 1 else ""))
    return rows


def _quick_check(setup: SetupConfiguration, names: Names) -> list[str]:
    lines: list[str] = []
    master = setup.timebase.master if setup.timebase else None
    if master and master != "external":
        lines.append(f"Change the tempo on {names.unit(master)} - every slaved unit should follow.")
    if any(connection.signal == "audio" for connection in setup.connections):
        lines.append("Play each source and watch its mixer channel move.")
    if any(participant.controls for participant in setup.participants):
        lines.append("Turn one controller knob and confirm its parameter moves.")
    if any(participant.routing for participant in setup.participants):
        lines.append("Confirm each router route passes only what it should.")
    return lines


def _finding_rows(
    setup: SetupConfiguration, report: Report, names: Names, *, deliberate: bool
) -> list[tuple[str, str]]:
    """One row per finding class: faults as symptom -> check, notes as label -> where."""
    connections = {
        connection.id: f"{names.endpoint(connection.from_endpoint)} → {names.endpoint(connection.to_endpoint)}"
        for connection in setup.connections
    }
    buckets = (report.info,) if deliberate else (report.errors, report.warnings)
    grouped: dict[str, list[Any]] = {}
    for bucket in buckets:
        for finding in bucket:
            grouped.setdefault(finding.code, []).append(finding)

    rows: list[tuple[str, str]] = []
    for code, findings in grouped.items():
        places: list[str] = []
        for finding in findings:
            place = ""
            if finding.connection_id in connections:
                place = connections[finding.connection_id]
            elif finding.setting:
                place = f"{names.unit(finding.unit_id)} · {finding.setting}"
            elif finding.unit_id:
                place = names.unit(finding.unit_id)
            if not place:
                channels = re.findall(r"channel (\d+)", finding.message)
                unique = sorted(dict.fromkeys(channels), key=int)
                place = ", ".join(f"channel {number}" for number in unique)
            if place and place not in places:
                places.append(place)
        where = ", ".join(places[:6]) + (" …" if len(places) > 6 else "")
        if deliberate:
            label = NOTE_LABELS.get(code, code.replace("_", " ").capitalize())
            rows.append((label, f"[{code}] {where or 'whole rig'}"))
        else:
            symptom, action = SYMPTOMS.get(code, (code.replace("_", " ").capitalize(), findings[0].message))
            rows.append((symptom, f"[{code}] {action}" + (f" - {where}" if where else "")))
    return rows


def _acquisition_line(names: Names, item: dict[str, Any]) -> str:
    label = names.unit(item.get("unit_id"))
    model = item.get("model") or ""
    if model and model not in label:
        label += f" ({model})"
    estimate = item.get("price_estimate") or "unknown"
    return f"{label} — {'price unknown' if estimate == 'unknown' else estimate}"


def build_runbook(setup_id: str, root: Path = ROOT) -> Runbook:
    setup, problem = load_setup(setup_id, root)
    if problem is not None or setup is None:
        raise RunbookError(problem.message if problem else f"setup {setup_id!r} not found")
    devices, inventory = _load_layers(root)
    units = _units_by_id(inventory)
    report = validate_setup(setup_id, root=root)
    names = Names(setup, units, devices)
    return Runbook(
        setup_id=setup.setup_id,
        name=setup.name,
        summary=(setup.summary or "").strip(),
        errors=len(report.errors),
        warnings=len(report.warnings),
        notes=len(report.info),
        machines=_machine_rows(setup, units, names),
        cable_totals=_bom(setup),
        patch=_patch(setup, report, names),
        cards=_cards(setup, units, devices, names),
        channel_plan=_channel_rows(setup, units, devices, names),
        controls=[
            ControlLine(
                names.unit(participant.unit_id),
                control.bank,
                control.knob,
                control.channel,
                control.cc,
                control.label or "",
            )
            for participant in setup.participants
            for control in participant.controls
        ],
        power=_power_rows(setup, units, devices, names),
        quick_check=_quick_check(setup, names),
        faults=_finding_rows(setup, report, names, deliberate=False),
        deliberate=_finding_rows(setup, report, names, deliberate=True),
        acquisitions=[_acquisition_line(names, item) for item in report.acquisitions],
        notes_text=(setup.notes or "").strip(),
    )


def _status_line(book: Runbook) -> str:
    plural = lambda count, word: f"{count} {word}" + ("" if count == 1 else "s")
    line = (
        f"**Status:** {plural(book.errors, 'error')} · {plural(book.warnings, 'warning')} · "
        f"{plural(book.notes, 'note')}"
    )
    if book.errors:
        line += " - fix the faults before playing."
    return line


def _markdown_appendices(book: Runbook) -> list[str]:
    out: list[str] = []
    add = out.append
    add("## Appendix A — Power & adapters")
    add("")
    add("| Machine | Power | Polarity | As in YAML |")
    add("| :--- | :--- | :--- | :--- |")
    for name, power, polarity, unit_id in book.power:
        add(f"| {name} | {power} | {polarity or '—'} | `{unit_id}` |")
    add("")
    add("## Appendix B — Channel plan")
    add("")
    if book.channel_plan:
        add("| Channel | Who answers | Note |")
        add("| ---: | :--- | :--- |")
        for channel, who, note in book.channel_plan:
            add(f"| {channel} | {who} | {note} |")
    else:
        add("No channel-carrying lane is set in this rig.")
    add("")
    if book.controls:
        add("## Appendix C — Controller maps")
        add("")
        current: Optional[tuple[str, int]] = None
        for line in book.controls:
            if (line.unit, line.bank) != current:
                current = (line.unit, line.bank)
                add(f"### {line.unit} — bank {line.bank}")
                add("")
                add("| Knob | Channel | CC | Controls |")
                add("| ---: | ---: | ---: | :--- |")
            add(f"| {line.knob} | {line.channel} | {line.cc} | {line.label} |")
        add("")
    add("## Appendix D — Troubleshooting")
    add("")
    if book.quick_check:
        add("**Two-minute check**")
        add("")
        for line in book.quick_check:
            add(f"- {line}")
        add("")
    if book.faults:
        add("**Fix first**")
        add("")
        add("| Symptom | Check |")
        add("| :--- | :--- |")
        for symptom, check in book.faults:
            add(f"| {symptom} | {check} |")
    else:
        add("**Fix first** — nothing: the validator reports no fault for this rig.")
    add("")
    if book.deliberate:
        add("**Legal, deliberate (nothing to do)**")
        add("")
        add("| Finding | Where |")
        add("| :--- | :--- |")
        for label, where in book.deliberate:
            add(f"| {label} | {where} |")
        add("")
    add("## Appendix E — Notes & provenance")
    add("")
    if book.notes_text:
        add(book.notes_text)
        add("")
    add(
        f"Derived from `setups/{book.setup_id}.yaml` plus the device classes, then checked by "
        f"`validation.py`: {book.errors} errors, {book.warnings} warnings, {book.notes} notes."
    )
    add(
        'Only the values this rig sets are printed on the cards; everything else is a documented '
        'factory default ("leave as is") or is not set and has no documented default.'
    )
    return out


def _lane_header(title: str) -> str:
    return title[:-1] if title.endswith("s") else title


def render_markdown(book: Runbook, appendices: bool = True) -> str:
    out: list[str] = []
    add = out.append
    add(f"# {book.name} — setup guide")
    add("")
    if book.summary:
        add(book.summary)
        add("")
    add(_status_line(book))
    add("")
    add("## 1. What you need")
    add("")
    add("| Machine | Role |")
    add("| :--- | :--- |")
    for machine in book.machines:
        role = machine.role or "—"
        if not machine.owned:
            role += " · not owned yet"
        add(f"| {machine.name} | {role} |")
    add("")
    add("| Qty | Cable |")
    add("| ---: | :--- |")
    for qty, cable in book.cable_totals:
        add(f"| {qty} | {cable} |")
    add("")
    if book.acquisitions:
        add("To acquire: " + "; ".join(book.acquisitions))
        add("")
    add("## 2. Connect it in this order")
    add("")
    if book.patch:
        for number, step in enumerate(book.patch, start=1):
            cable = f" — {step.cable}" if step.cable else ""
            add(f"{number}. [ ] {step.text}{cable}")
            if step.attention:
                add(f"   - **attention:** {step.attention}")
    else:
        add("No cables in this rig.")
    add("")
    add("## 3. Set these machines")
    add("")
    for card in book.cards:
        add(f"### {card.name}" + (f" — {card.role}" if card.role else ""))
        add("")
        if not (card.groups or card.leave or card.floating):
            add("Nothing to set on this machine.")
            add("")
            continue
        for group in card.groups:
            add(f"#### {group.title}")
            add("")
            if group.rows:
                add("| Setting | Value |")
                add("| :--- | :--- |")
                for row in group.rows:
                    add(f"| {row.label} | `{row.value}` |")
                add("")
            if group.matrix is not None:
                columns = group.matrix.columns
                add(f"| {_lane_header(group.title)} | " + " | ".join(columns) + " |")
                add("| :--- |" + " :--- |" * len(columns))
                for lane, cells in group.matrix.rows:
                    values = [f"`{cell}`" if cell != "·" else "·" for cell in cells]
                    add(f"| {lane} | " + " | ".join(values) + " |")
                add("")
        if card.leave:
            add("_Leave as is: " + ", ".join(card.leave) + "._")
            add("")
        if card.floating:
            add("_Not set and no documented default: " + ", ".join(card.floating) + "._")
            add("")
        for note in card.notes:
            add(f"_{note}_")
        if card.notes:
            add("")
    if appendices:
        out.extend(_markdown_appendices(book))
    return "\n".join(out) + "\n"


_CSS = """
  :root { --ink:#1d1d1f; --muted:#5a5f66; --line:#d6d9dd; --accent:#1f5f8b; --warn:#8a1f1f; }
  * { box-sizing: border-box; }
  body { margin:0; background:#eceef0; color:var(--ink); font:10.5pt/1.4 "Segoe UI", system-ui, sans-serif; }
  .sheet { width:210mm; min-height:297mm; margin:0 auto 10mm; padding:14mm 13mm; background:#fff; box-shadow:0 2px 12px rgba(0,0,0,.15); }
  h1 { font-size:18pt; margin:0 0 1mm; }
  .lede { margin:0 0 2mm; color:var(--muted); font-size:10.5pt; }
  h2 { font-size:12.5pt; margin:7mm 0 2mm; padding-bottom:1mm; border-bottom:2px solid var(--ink); break-after:avoid; }
  h3 { font-size:10.5pt; margin:5mm 0 1.5mm; color:var(--accent); }
  h4 { font-size:8.6pt; margin:3mm 0 1mm; color:var(--muted); text-transform:uppercase; letter-spacing:.05em; break-after:avoid; }
  table { width:100%; border-collapse:collapse; font-size:9.4pt; margin:0 0 3mm; }
  th, td { text-align:left; padding:1.1mm 2mm; border-bottom:1px solid var(--line); vertical-align:top; }
  th { background:#f4f6f8; font-size:8.4pt; text-transform:uppercase; letter-spacing:.04em; color:var(--muted); }
  td.num, th.num { text-align:right; white-space:nowrap; }
  td.v { white-space:nowrap; }
  td.k { width:42%; color:var(--muted); }
  code { font-family:Consolas, monospace; font-size:9pt; background:#f4f6f8; padding:0 1mm; border-radius:1mm; }
  .status { display:flex; flex-wrap:wrap; gap:2mm; margin:2mm 0 3mm; }
  .chip { border:1px solid var(--line); border-radius:99px; padding:.6mm 3mm; font-size:8.6pt; }
  .chip.ok { color:#1f7a44; border-color:#bfe0cb; background:#f0f7f2; }
  .chip.bad { color:var(--warn); border-color:#e6c3c3; background:#faf1f1; font-weight:600; }
  ol.steps { margin:0 0 3mm; padding-left:7mm; }
  ol.steps li { margin:0 0 1.6mm; break-inside:avoid; }
  .cable { color:var(--muted); }
  .attention { display:block; color:var(--warn); font-size:8.8pt; }
  .card { border:1px solid var(--line); border-radius:2mm; padding:2.5mm 3mm 1mm; margin:0 0 4mm; break-inside:avoid; }
  .card h3 { margin:0 0 1mm; color:var(--ink); }
  .card h3 .sub { color:var(--muted); font-weight:400; font-size:9pt; }
  .muted { font-size:8.8pt; color:var(--muted); margin:0 0 1.5mm; }
  .small { font-size:9pt; color:var(--muted); }
  ul { margin:0 0 3mm; padding-left:5mm; }
  @page { size:A4; margin:13mm 12mm; }
  @media print {
    body { background:#fff; }
    .sheet { width:auto; min-height:0; margin:0; padding:0; box-shadow:none; }
    .page-break { page-break-before:always; }
  }
"""


def _html_appendices(book: Runbook) -> list[str]:
    esc = html.escape
    out: list[str] = []
    add = out.append
    add('<div class="page-break"></div>')
    add("<h2>Appendix A — Power &amp; adapters</h2>")
    add("<table><tr><th>Machine</th><th>Power</th><th>Polarity</th><th>As in YAML</th></tr>")
    for name, power, polarity, unit_id in book.power:
        add(f"<tr><td>{esc(name)}</td><td>{esc(power)}</td><td>{esc(polarity or '—')}</td><td><code>{esc(unit_id)}</code></td></tr>")
    add("</table>")
    add("<h2>Appendix B — Channel plan</h2>")
    if book.channel_plan:
        add('<table><tr><th class="num">Channel</th><th>Who answers</th><th>Note</th></tr>')
        for channel, who, note in book.channel_plan:
            add(f'<tr><td class="num">{esc(channel)}</td><td>{esc(who)}</td><td>{esc(note)}</td></tr>')
        add("</table>")
    else:
        add('<p class="small">No channel-carrying lane is set in this rig.</p>')
    if book.controls:
        add('<div class="page-break"></div>')
        add("<h2>Appendix C — Controller maps</h2>")
        current: Optional[tuple[str, int]] = None
        for line in book.controls:
            if (line.unit, line.bank) != current:
                if current is not None:
                    add("</table>")
                current = (line.unit, line.bank)
                add(f"<h3>{esc(line.unit)} — bank {line.bank}</h3>")
                add('<table><tr><th class="num">Knob</th><th class="num">Channel</th><th class="num">CC</th><th>Controls</th></tr>')
            add(
                f'<tr><td class="num">{line.knob}</td><td class="num">{line.channel}</td>'
                f'<td class="num">{line.cc}</td><td>{esc(line.label)}</td></tr>'
            )
        add("</table>")
    add('<div class="page-break"></div>')
    add("<h2>Appendix D — Troubleshooting</h2>")
    if book.quick_check:
        add("<h4>Two-minute check</h4><ul>")
        for line in book.quick_check:
            add(f"<li>{esc(line)}</li>")
        add("</ul>")
    add("<h4>Fix first</h4>")
    if book.faults:
        add("<table><tr><th>Symptom</th><th>Check</th></tr>")
        for symptom, check in book.faults:
            add(f"<tr><td>{esc(symptom)}</td><td>{esc(check)}</td></tr>")
        add("</table>")
    else:
        add('<p class="small">Nothing: the validator reports no fault for this rig.</p>')
    if book.deliberate:
        add("<h4>Legal, deliberate (nothing to do)</h4>")
        add("<table><tr><th>Finding</th><th>Where</th></tr>")
        for label, where in book.deliberate:
            add(f"<tr><td>{esc(label)}</td><td>{esc(where)}</td></tr>")
        add("</table>")
    add('<div class="page-break"></div>')
    add("<h2>Appendix E — Notes &amp; provenance</h2>")
    if book.notes_text:
        add(f'<p class="small">{esc(book.notes_text)}</p>')
    add(
        f'<p class="small">Derived from <code>setups/{esc(book.setup_id)}.yaml</code> plus the device classes, '
        f"then checked by <code>validation.py</code>: {book.errors} errors, {book.warnings} warnings, "
        f"{book.notes} notes. Only the values this rig sets are printed on the cards; everything else is a "
        "documented factory default (&quot;leave as is&quot;) or is not set and has no documented default.</p>"
    )
    return out


def render_html(book: Runbook, appendices: bool = True) -> str:
    esc = html.escape
    out: list[str] = []
    add = out.append
    add("<!DOCTYPE html>")
    add('<html lang="en">')
    add("<head>")
    add('<meta charset="utf-8">')
    add(f"<title>{esc(book.name)} - setup guide</title>")
    add(f"<style>{_CSS}</style>")
    add("</head>")
    add("<body>")
    add('<div class="sheet">')
    add(f"<h1>{esc(book.name)}</h1>")
    if book.summary:
        add(f'<p class="lede">{esc(book.summary)}</p>')
    error = "bad" if book.errors else "ok"
    warning = "bad" if book.warnings else "ok"
    add('<div class="status">')
    add(f'<span class="chip {error}">{book.errors} errors</span>')
    add(f'<span class="chip {warning}">{book.warnings} warnings</span>')
    add(f'<span class="chip">{book.notes} notes</span>')
    if book.errors:
        add('<span class="chip bad">fix the faults before playing</span>')
    add("</div>")

    add("<h2>1. What you need</h2>")
    add("<table><tr><th>Machine</th><th>Role</th></tr>")
    for machine in book.machines:
        role = esc(machine.role or "—")
        if not machine.owned:
            role += " · not owned yet"
        add(f"<tr><td>{esc(machine.name)}</td><td>{role}</td></tr>")
    add("</table>")
    add('<table><tr><th class="num" style="width:16mm">Qty</th><th>Cable</th></tr>')
    for qty, cable in book.cable_totals:
        add(f'<tr><td class="num">{qty}</td><td>{esc(cable)}</td></tr>')
    add("</table>")
    if book.acquisitions:
        add(f'<p class="small">To acquire: {esc("; ".join(book.acquisitions))}</p>')

    add("<h2>2. Connect it in this order</h2>")
    if book.patch:
        add('<ol class="steps">')
        for step in book.patch:
            cable = f' <span class="cable">— {esc(step.cable)}</span>' if step.cable else ""
            add(f"<li>{esc(step.text)}{cable}")
            if step.attention:
                add(f'<span class="attention">attention: {esc(step.attention)}</span>')
            add("</li>")
        add("</ol>")
    else:
        add('<p class="small">No cables in this rig.</p>')

    add("<h2>3. Set these machines</h2>")
    for card in book.cards:
        add('<div class="card">')
        subtitle = f' <span class="sub">{esc(card.role)}</span>' if card.role else ""
        add(f"<h3>{esc(card.name)}{subtitle}</h3>")
        if not (card.groups or card.leave or card.floating):
            add('<p class="muted">Nothing to set on this machine.</p>')
        for group in card.groups:
            add(f"<h4>{esc(group.title)}</h4>")
            if group.rows:
                add("<table>")
                for row in group.rows:
                    add(f'<tr><td class="k">{esc(row.label)}</td><td><code>{esc(row.value)}</code></td></tr>')
                add("</table>")
            if group.matrix is not None:
                columns = group.matrix.columns
                head = "".join(f"<th>{esc(column)}</th>" for column in columns)
                add(f'<table><tr><th>{esc(_lane_header(group.title))}</th>{head}</tr>')
                for lane, cells in group.matrix.rows:
                    rendered = []
                    for cell in cells:
                        rendered.append("·" if cell == "·" else f"<code>{esc(cell)}</code>")
                    add(f'<tr><td>{esc(lane)}</td>' + "".join(f'<td class="v">{cell}</td>' for cell in rendered) + "</tr>")
                add("</table>")
        if card.leave:
            add(f'<p class="muted">Leave as is: {esc(", ".join(card.leave))}</p>')
        if card.floating:
            add(f'<p class="muted">Not set and no documented default: {esc(", ".join(card.floating))}</p>')
        for note in card.notes:
            add(f'<p class="muted"><i>{esc(note)}</i></p>')
        add("</div>")

    if appendices:
        out.extend(_html_appendices(book))
    add("</div>")
    add("</body>")
    add("</html>")
    return "\n".join(out) + "\n"


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Printable setup guide for one rig (read-only).")
    parser.add_argument("--setup", required=True, help="setup_id or path to setups/*.yaml")
    parser.add_argument("--format", choices=("md", "html"), default="md")
    parser.add_argument("--out", type=Path, default=None, help="output directory (default: runbooks/)")
    parser.add_argument("--stdout", action="store_true", help="print the sheet instead of writing a file")
    parser.add_argument(
        "--no-appendices",
        action="store_true",
        help="body only (cables, patch order, machine cards) - a one-page field guide",
    )
    parser.add_argument("--root", default=str(ROOT), help="repository root")
    args = parser.parse_args(argv)
    try:
        book = build_runbook(args.setup, root=Path(args.root))
    except RunbookError as exc:
        print(f"error: {exc}")
        return 1
    with_appendices = not args.no_appendices
    text = (
        render_html(book, appendices=with_appendices)
        if args.format == "html"
        else render_markdown(book, appendices=with_appendices)
    )
    if args.stdout:
        # The sheet uses arrows and middle dots; a Windows console defaults to cp1252.
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        print(text)
        return 0
    directory = args.out if args.out is not None else Path(args.root) / "runbooks"
    target = output_path(book.setup_id, args.format, directory)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())











