"""Deterministic build sheet for one setup (ROADMAP phase 2).

The runbook is *derived* and never invents anything: cables come from
`connections`, values from `resolved_settings` (a setup value, else the
documented class default, else floating), warnings from `validation.py`, and
acquisitions from the inventory.

    render_markdown(book)  -> what the agent prints
    render_html(book)      -> A4 print sheet; the browser saves it as PDF

CLI:
    python runbook.py --setup current_studio            # -> runbooks/current_studio.md
    python runbook.py --setup current_studio --format html
    python runbook.py --setup current_studio --stdout   # print instead of writing
    python runbook.py --setup fsh_live --out some/dir   # another directory, same file name
"""

from __future__ import annotations

import argparse
import html
import re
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


def output_path(setup_id: str, fmt: str, directory: Optional[Path] = None) -> Path:
    """Where a build sheet belongs: `<directory>/<setup_id>.<md|html>`."""
    return (RUNBOOKS_DIR if directory is None else directory) / f"{setup_id}.{fmt}"

MIDI_SIGNALS = {"midi", "clock"}
SIGNAL_ORDER = {"power": 0, "midi": 1, "clock": 1, "audio": 2}
UNSPECIFIED_CABLE = "unspecified cable"

SYMPTOMS = {
    "MIDI_POLARITY_AGNOSTIC": ("A MIDI link is silent", "the model cannot promise this polarity - try INV on the transmitter"),
    "MIDI_POLARITY_MISMATCH": ("A MIDI link cannot work", "Type A and Type B are crossed"),
    "ADAPTER_REQUIRED": ("A cable does not fit", "an adapter is required"),
    "ADAPTER_DECLARED": ("Adapter in use", "keep the declared adapter on this link"),
    "XLR_ADAPTER_REQUIRED": ("A cable does not fit", "XLR and jack need an adapter"),
    "CONNECTOR_ADAPTER_REQUIRED": ("A cable does not fit", "the connectors differ - check the adapter"),
    "USB_CONNECTOR_MISMATCH": ("A USB link cannot work", "USB-B and USB-C need a hub or adapter"),
    "USB_HOST_CABLE": ("USB link roles", "USB-A host to USB-C device is a normal cable - check which end is the host"),
    "BALANCE_MISMATCH": ("Level may differ", "balanced into unbalanced - correct cabling, level may differ"),
    "CHANNEL_SHARED": ("Two units answer the same channel", "layering by design - disable one to separate them"),
    "MULTIPLE_CLOCK_MASTERS": ("Clock runs at double or half speed", "turn off clock transmission on all but one unit"),
    "CLOCK_SOURCE_UNDECLARED": ("Nothing is in charge of the clock", "declare a master, or set one unit to transmit"),
    "TIMEBASE_MASTER_NOT_TRANSMITTING": ("The declared master sends no clock", "pick a unit that transmits"),
    "MIDI_FEEDBACK_LOOP": ("MIDI data loops", "break the cycle or turn the thru off"),
    "MIDI_CYCLE_INERT": ("A MIDI cycle exists but carries nothing", "nothing to do; re-check if a thru or the routing preset changes"),
    "SETTING_NOT_APPLICABLE": ("A setting does not exist on that lane", "use a lane the setting applies to"),
    "SETTING_RELATION_INVALID": ("A paired range is inverted", "the low value must stay below the high one"),
    "NOT_OWNED": ("A participant is not owned", "acquire it or drop require_owned"),
}


class RunbookError(RuntimeError):
    """The layers cannot be turned into a sheet."""


@dataclass
class CableLine:
    cable: str
    route: str
    signal: str
    notes: list[str] = field(default_factory=list)


@dataclass
class Step:
    group: str
    text: str
    look_for: str = ""


@dataclass
class SettingLine:
    where: str
    value: str
    provenance: str


@dataclass
class Card:
    title: str
    subtitle: str
    settings: list[SettingLine] = field(default_factory=list)
    floating: list[str] = field(default_factory=list)
    note: str = ""


@dataclass
class ControlLine:
    unit_id: str
    bank: int
    knob: int
    channel: int
    cc: int
    label: str


@dataclass
class Runbook:
    setup_id: str
    name: str
    mode: str
    clock_master: str
    bpm: Optional[int]
    errors: int
    warnings: int
    notes: int
    cables: list[CableLine]
    cable_totals: list[tuple[int, str]]
    steps: list[Step]
    cards: list[Card]
    channel_plan: list[tuple[str, str, str]]
    troubleshooting: list[tuple[str, str]]
    controls: list[ControlLine]
    acquisitions: list[str]
    units: list[str]


def _units_by_id(inventory: Inventory) -> dict[str, InventoryUnit]:
    return {unit.unit_id: unit for unit in inventory.units}


def _load_layers(root: Path) -> tuple[dict[str, DeviceDefinition], Inventory]:
    devices, problems = load_device_classes(root)
    if problems:
        raise RunbookError("; ".join(problem.message for problem in problems))
    inventory, problem = load_inventory(root)
    if problem is not None or inventory is None:
        raise RunbookError(problem.message if problem else "inventory unreadable")
    return devices, inventory


def _setting_label(setting: ConfigurableSetting) -> str:
    return setting.menu_path or setting.id


def _findings_by_connection(report: Report) -> dict[str, list[Any]]:
    grouped: dict[str, list[Any]] = {}
    for finding in report.errors + report.warnings + report.info:
        if finding.connection_id:
            grouped.setdefault(finding.connection_id, []).append(finding)
    return grouped


def _cables(setup: SetupConfiguration, report: Report) -> tuple[list[CableLine], list[tuple[int, str]]]:
    findings = _findings_by_connection(report)
    rows: list[CableLine] = []
    for connection in setup.connections:
        notes: list[str] = []
        if connection.gain_staging:
            notes.append("gain: " + connection.gain_staging)
        for finding in findings.get(connection.id, []):
            message = finding.message.replace(f"connection {connection.id}: ", "")
            notes.append(f"{finding.severity}: {message}")
        rows.append(
            CableLine(
                cable=connection.cable or UNSPECIFIED_CABLE,
                route=f"{connection.from_endpoint} -> {connection.to_endpoint}",
                signal=connection.signal,
                notes=notes,
            )
        )
    rows.sort(key=lambda row: (SIGNAL_ORDER.get(row.signal, 9), row.route))
    totals: dict[str, int] = {}
    for row in rows:
        totals[row.cable] = totals.get(row.cable, 0) + 1
    ordered = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    return rows, [(qty, cable) for cable, qty in ordered]


def _power_hint(device: Optional[DeviceDefinition]) -> str:
    if device is None or device.power is None:
        return ""
    power = device.power
    if power.source == "internal_psu":
        return "mains lead" + (f" ({power.mains_voltage})" if power.mains_voltage else "")
    if power.source == "multiple":
        options: list[str] = []
        if power.included_psu:
            options.append(power.included_psu)
        elif power.dc_voltage_v:
            options.append(f"{power.dc_voltage_v:g} V DC")
        if power.battery:
            options.append("batteries (" + power.battery + ")")
        if power.usb_bus_power:
            options.append("USB bus power")
        return "any of: " + ", ".join(options) if options else "see the power block"
    if power.source == "external_adapter":
        if power.included_psu:
            bits = [power.included_psu]
        elif power.dc_voltage_v:
            bits = [f"{power.dc_voltage_v:g} V DC"]
        else:
            bits = ["external adapter"]
        if power.polarity:
            bits.append(power.polarity.replace("_", " "))
        return "PSU: " + ", ".join(bits)
    if power.source == "usb_bus":
        return "USB bus power"
    if power.source == "batteries":
        return "batteries" + (f" ({power.battery})" if power.battery else "")
    return "see the power block"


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


def _channel_plan(
    setup: SetupConfiguration,
    units: dict[str, InventoryUnit],
    devices: dict[str, DeviceDefinition],
) -> list[tuple[str, str, str]]:
    part_owners: dict[str, list[str]] = {}
    device_owners: dict[str, list[str]] = {}
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit else None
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
                    part_owners.setdefault(token, []).append(f"{participant.unit_id}.{part.id}")
        for setting in device.configurable_settings:
            if setting.kind != "channel" and setting.unit != "channel":
                continue
            token = str(resolved.get(setting.id, "")).strip()
            if token.isdigit():
                device_owners.setdefault(token, []).append(f"{participant.unit_id} ({setting.id})")
    rows: list[tuple[str, str, str]] = []
    for channel in sorted(set(part_owners) | set(device_owners), key=int):
        who = part_owners.get(channel, []) + device_owners.get(channel, [])
        rows.append((channel, ", ".join(who), "layering" if len(who) > 1 else ""))
    return rows


def _cards(
    setup: SetupConfiguration,
    units: dict[str, InventoryUnit],
    devices: dict[str, DeviceDefinition],
) -> list[Card]:
    cards: list[Card] = []
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit else None
        if device is None:
            continue
        resolved = resolved_settings(device, participant)
        label_counts: dict[str, int] = {}
        for setting in device.configurable_settings:
            label = _setting_label(setting)
            label_counts[label] = label_counts.get(label, 0) + 1
        lines: list[SettingLine] = []
        floating: list[str] = []
        for setting in device.configurable_settings:
            label = _setting_label(setting)
            if label_counts.get(label, 0) > 1:
                label = f"{label} ({setting.id})"
            value = resolved.get(setting.id)
            if value is None:
                floating.append(label)
                continue
            provenance = "rig" if setting.id in participant.settings else "factory"
            lines.append(SettingLine(label, str(value), provenance))
        for part_setting in device.part_settings:
            for part in device.parts:
                if part_setting.parts and part.id not in part_setting.parts:
                    continue
                key = f"{part.id}.{part_setting.id}"
                value = resolved.get(key)
                if value is None:
                    continue
                provenance = "rig" if key in participant.settings else "factory"
                lines.append(SettingLine(f"{part.label or part.id} - {part_setting.id}", str(value), provenance))
        for port_id, label in sorted(participant.port_labels.items()):
            lines.append(SettingLine(f"port label {port_id}", label, "rig"))
        if participant.routing_preset is not None:
            lines.append(SettingLine("routing preset", str(participant.routing_preset), "rig"))
        subtitle = f"{device.identity.manufacturer} {device.identity.model}"
        if participant.role:
            subtitle += f" - {participant.role}"
        note = ""
        if lines and any(setting.id == "machine" for setting in device.part_settings):
            note = "machine and input values are stored per part - they apply to the part used live"
        cards.append(Card(participant.unit_id, subtitle, lines, floating, note))
    return cards


def _steps(
    setup: SetupConfiguration,
    units: dict[str, InventoryUnit],
    devices: dict[str, DeviceDefinition],
    report: Report,
    cards: list[Card],
    channel_rows: list[tuple[str, str, str]],
) -> list[Step]:
    findings = _findings_by_connection(report)
    steps: list[Step] = []
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit else None
        label = (unit.label or unit.unit_id) if unit else participant.unit_id
        model = f"{device.identity.manufacturer} {device.identity.model}" if device else "unknown model"
        steps.append(Step("Place and power", f"Place {label} - {model}", _power_hint(device)))
    master = setup.timebase.master if setup.timebase else None
    start = None if master in (None, "external") else master
    midi = [connection for connection in setup.connections if connection.signal in MIDI_SIGNALS]
    for connection in _order_midi(midi, start):
        text = f"Connect {connection.from_endpoint} -> {connection.to_endpoint}"
        if connection.cable:
            text += f" with {connection.cable}"
        details = [
            item.message.replace(f"connection {connection.id}: ", "")
            for item in findings.get(connection.id, [])
        ]
        steps.append(Step("Clock and MIDI (master first)", text, "; ".join(details)))
    audio = sorted(
        (connection for connection in setup.connections if connection.signal == "audio"),
        key=lambda item: (item.to_endpoint, item.from_endpoint),
    )
    for connection in audio:
        text = f"Connect {connection.from_endpoint} -> {connection.to_endpoint}"
        if connection.cable:
            text += f" with {connection.cable}"
        details = [
            item.message.replace(f"connection {connection.id}: ", "")
            for item in findings.get(connection.id, [])
        ]
        if connection.gain_staging:
            details.append("gain: " + connection.gain_staging)
        steps.append(Step("Audio", text, "; ".join(details)))
    for connection in setup.connections:
        if connection.signal in MIDI_SIGNALS or connection.signal == "audio":
            continue
        steps.append(Step("Other links", f"Connect {connection.from_endpoint} -> {connection.to_endpoint} ({connection.signal})", connection.cable or ""))
    for participant in setup.participants:
        if not participant.routing:
            continue
        labels = participant.port_labels
        prefix = ""
        if participant.routing_preset is not None:
            prefix = f"preset {participant.routing_preset}: "
        for link in participant.routing:
            source = link.from_port + (f' ("{labels[link.from_port]}")' if link.from_port in labels else "")
            target = link.to_port + (f' ("{labels[link.to_port]}")' if link.to_port in labels else "")
            steps.append(
                Step(
                    "Program the router",
                    f"{participant.unit_id} {prefix}{source} -> {target}",
                    "route exactly this - any other link stays silent",
                )
            )

    if any(participant.routing for participant in setup.participants):
        steps.append(
            Step("Program the router", "Save the preset on the unit", "unsaved routes are lost at power-off")
        )
        steps.append(
            Step(
                "Program the router",
                "Power-cycle once, recall that preset and confirm the LED blinks its number",
                "one blink = preset 1",
            )
        )

    for participant in setup.participants:
        if not participant.filters:
            continue
        labels = participant.port_labels
        for port_filter in participant.filters:
            port = port_filter.port + (f' ("{labels[port_filter.port]}")' if port_filter.port in labels else "")
            channels = (
                "channels " + ", ".join(str(channel) for channel in port_filter.channels)
                if port_filter.channels
                else "all channels"
            )
            messages = ", ".join(port_filter.messages) if port_filter.messages else "no message class"
            if port_filter.messages:
                state = "enabled" if port_filter.enabled else "disabled"
            else:
                state = "inactive - nothing is filtered"
            steps.append(
                Step(
                    "Set the filters",
                    f"{participant.unit_id} {port}: {messages} on {channels} ({state})",
                    "a filter belongs to a port, not to a link - match the preset exactly",
                )
            )
    steps.append(Step("Menus", f"Work through the {len(cards)} setting cards", "tick every row, including the ones you leave alone"))
    if start and midi:
        steps.append(Step("Verify", f"Change the tempo on {start} and confirm the slaves follow", "no follow: check OUT/THRU = THRU along the chain"))
    for connection in audio:
        steps.append(Step("Verify", f"Play {connection.from_endpoint} and expect {connection.to_endpoint}", "meter moves, nothing else does"))
    for participant in setup.participants:
        labels = participant.port_labels
        for link in participant.routing:
            source = link.from_port + (f' ("{labels[link.from_port]}")' if link.from_port in labels else "")
            target = link.to_port + (f' ("{labels[link.to_port]}")' if link.to_port in labels else "")
            steps.append(
                Step(
                    "Verify",
                    f"Feed {participant.unit_id} {source} and confirm it reaches {target} and nothing else",
                    "internal route check - this is what the router preset is for",
                )
            )

    shared = [row for row in channel_rows if row[2]]
    if shared:
        steps.append(
            Step(
                "Verify",
                "Channels " + ", ".join(row[0] for row in shared) + " answer two units",
                "layering on purpose - not a mistake",
            )
        )
    return steps


def _troubleshooting(report: Report) -> list[tuple[str, str]]:
    """One row per finding class, not per occurrence."""
    rows: list[tuple[str, str]] = []
    seen: set[str] = set()
    for bucket in (report.errors, report.warnings, report.info):
        grouped: dict[str, list[Any]] = {}
        for finding in bucket:
            grouped.setdefault(finding.code, []).append(finding)
        for code, findings in grouped.items():
            if code in seen:
                continue
            seen.add(code)
            symptom, action = SYMPTOMS.get(
                code,
                (code.replace("_", " ").title(), findings[0].message),
            )
            contexts: list[str] = []
            for finding in findings:
                if finding.connection_id:
                    context = finding.connection_id
                elif finding.setting:
                    context = f"{finding.unit_id}.{finding.setting}"
                else:
                    context = ""
                if context and context not in contexts:
                    contexts.append(context)
            if not contexts:
                channels: list[str] = []
                for finding in findings:
                    match = re.search(r"channel (\d+)", finding.message)
                    if match and match.group(1) not in channels:
                        channels.append(match.group(1))
                if channels:
                    contexts = ["channel " + number for number in channels]
            if contexts:
                shown = ", ".join(contexts[:8]) + (" ..." if len(contexts) > 8 else "")
                row = (symptom, f"[{code}] {action} ({shown})")
            else:
                row = (symptom, f"[{code}] {action}")
            rows.append(row)
    return rows


def build_runbook(setup_id: str, root: Path = ROOT) -> Runbook:
    setup, problem = load_setup(setup_id, root)
    if problem is not None or setup is None:
        raise RunbookError(problem.message if problem else f"setup {setup_id!r} not found")
    devices, inventory = _load_layers(root)
    units = _units_by_id(inventory)
    report = validate_setup(setup_id, root=root)
    cables, totals = _cables(setup, report)
    channel_rows = _channel_plan(setup, units, devices)
    cards = _cards(setup, units, devices)
    steps = _steps(setup, units, devices, report, cards, channel_rows)
    master = (setup.timebase.master if setup.timebase else None) or "not declared"
    return Runbook(
        setup_id=setup.setup_id,
        name=setup.name,
        mode=setup.mode or "not stated",
        clock_master=master,
        bpm=(int(setup.timebase.bpm) if setup.timebase and setup.timebase.bpm is not None else None),
        errors=len(report.errors),
        warnings=len(report.warnings),
        notes=len(report.info),
        cables=cables,
        cable_totals=totals,
        steps=steps,
        cards=cards,
        controls=[
            ControlLine(participant.unit_id, control.bank, control.knob, control.channel, control.cc, control.label or "")
            for participant in setup.participants
            for control in participant.controls
        ],
        channel_plan=channel_rows,
        troubleshooting=_troubleshooting(report),
        acquisitions=[
            f"{item['unit_id']} ({item['model']}): {item['price_estimate']}"
            for item in report.acquisitions
        ],
        units=[participant.unit_id for participant in setup.participants],
    )


def render_markdown(book: Runbook) -> str:
    out: list[str] = []
    add = out.append
    add(f"# Build sheet - {book.name}")
    add("")
    meta = [f"`{book.setup_id}`", f"mode: {book.mode}", f"clock master: {book.clock_master}"]
    if book.bpm:
        meta.append(f"{book.bpm} BPM")
    add(" | ".join(meta))
    add("")
    plural = lambda count, word: f"{count} {word}" + ("" if count == 1 else "s")
    add(f"**Status:** {plural(book.errors, 'error')} | {plural(book.warnings, 'warning')} | {plural(book.notes, 'note')}")
    add("")
    add("## Before you touch a cable")
    add("")
    add("- [ ] Power everything off, monitors down.")
    add("- [ ] Phantom off on every input you will patch (unless a mic needs it).")
    add("- [ ] Build the clock chain master-first; audio order is free.")
    add("- [ ] Label both ends of every cable.")
    add("")
    add("## What you need")
    add("")
    add("| Qty | Cable |")
    add("| ---: | :--- |")
    for qty, cable in book.cable_totals:
        add(f"| {qty} | {cable} |")
    add("")
    if book.cables:
        add("| Signal | Route | Notes |")
        add("| :--- | :--- | :--- |")
        for line in book.cables:
            note = "; ".join(line.notes).replace("|", " / ")
            add(f"| {line.signal} | `{line.route}` | {note} |")
        add("")
    add("## Build order")
    add("")
    group = None
    for number, step in enumerate(book.steps, start=1):
        if step.group != group:
            group = step.group
            if number > 1:
                add("")
            add(f"### {group}")
            add("")
        add(f"{number}. [ ] {step.text}")
        if step.look_for:
            add(f"   - look for: {step.look_for}")
    add("")
    add("## Setting cards")
    add("")
    for card in book.cards:
        add(f"### {card.title} - {card.subtitle}")
        add("")
        if card.settings:
            add("| Menu / lane | Value | Source |")
            add("| :--- | :--- | :--- |")
            for line in card.settings:
                add(f"| {line.where} | `{line.value}` | {line.provenance} |")
            add("")
        if card.floating:
            add("No documented default (set by ear): " + ", ".join(card.floating))
            add("")
        if card.note:
            add("_" + card.note + "_")
            add("")
        if not card.settings and not card.floating and not card.note:
            add("No settings to change on this unit.")
            add("")
    add("## Channel plan")
    add("")
    add("| Ch | Who | Note |")
    add("| :--- | :--- | :--- |")
    for channel, who, note in book.channel_plan:
        add(f"| {channel} | {who} | {note} |")
    add("")
    if book.controls:
        add("## Controller maps")
        add("")
        current: tuple[str, int] | None = None
        for line in book.controls:
            if (line.unit_id, line.bank) != current:
                current = (line.unit_id, line.bank)
                add(f"### {line.unit_id} - bank {line.bank}")
                add("")
                add("| Knob | Channel | CC | Controls |")
                add("| ---: | ---: | ---: | :--- |")
            add(f"| {line.knob} | {line.channel} | {line.cc} | {line.label} |")
        add("")
    add("## If something is wrong")
    add("")
    if book.troubleshooting:
        add("| Symptom | Check |")
        add("| :--- | :--- |")
        for symptom, action in book.troubleshooting:
            add(f"| {symptom} | {action} |")
    else:
        add("No findings: the validator reports nothing for this rig.")
    add("")
    if book.acquisitions:
        add("## Required acquisitions")
        add("")
        for item in book.acquisitions:
            add(f"- {item}")
        add("")
    add("## Where this sheet comes from")
    add("")
    add(f"Derived from `setups/{book.setup_id}.yaml` plus the device classes, then checked by `validation.py`: "
        f"{book.errors} errors, {book.warnings} warnings, {book.notes} notes.")
    add("`rig` = set by this setup, `factory` = documented class default, "
        "items under no documented default are floating and must be set by ear.")
    return chr(10).join(out) + chr(10)


_CSS = """
  :root { --ink:#1d1d1f; --muted:#5a5f66; --line:#d6d9dd; --accent:#1f5f8b; }
  * { box-sizing: border-box; }
  body { margin:0; background:#eceef0; color:var(--ink); font:11pt/1.45 "Segoe UI", system-ui, sans-serif; }
  .sheet { width:210mm; min-height:297mm; margin:0 auto 10mm; padding:15mm 14mm; background:#fff; box-shadow:0 2px 12px rgba(0,0,0,.15); }
  h1 { font-size:19pt; margin:0 0 2mm; }
  h2 { font-size:13pt; margin:8mm 0 2mm; padding-bottom:1mm; border-bottom:2px solid var(--ink); }
  h3 { font-size:10pt; margin:5mm 0 1mm; color:var(--accent); text-transform:uppercase; letter-spacing:.06em; }
  table { width:100%; border-collapse:collapse; font-size:9.5pt; margin:2mm 0 3mm; }
  th, td { text-align:left; padding:1.3mm 2mm; border-bottom:1px solid var(--line); vertical-align:top; }
  th { background:#f4f6f8; font-size:8.5pt; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); }
  code { font-family:Consolas, monospace; font-size:9pt; background:#f4f6f8; padding:0 1mm; border-radius:1mm; }
  .meta { color:var(--muted); font-size:9.5pt; margin-bottom:2mm; }
  .status { display:flex; flex-wrap:wrap; gap:2mm; margin:3mm 0; }
  .chip { border:1px solid var(--line); border-radius:99px; padding:.8mm 3mm; font-size:9pt; }
  .chip.ok { color:#1f7a44; border-color:#bfe0cb; background:#f0f7f2; font-weight:600; }
  .chip.bad { color:#8a1f1f; border-color:#e6c3c3; background:#faf1f1; font-weight:600; }
  .step { display:grid; grid-template-columns:7mm 1fr; gap:1mm 3mm; padding:1.6mm 0; border-bottom:1px dotted var(--line); break-inside:avoid; }
  .box { width:5mm; height:5mm; border:1.2px solid #444; border-radius:1mm; margin-top:.5mm; }
  .look { display:block; color:var(--muted); font-size:9pt; }
  .cards { display:grid; grid-template-columns:1fr 1fr; gap:4mm; }
  .card { border:1px solid var(--line); border-radius:2mm; padding:2.5mm 3mm; break-inside:avoid; }
  .card h4 { margin:0 0 .5mm; font-size:10pt; }
  .card .sub { color:var(--muted); font-size:8.5pt; margin-bottom:2mm; }
  .card table { margin:0; font-size:8.4pt; }
  .rig { background:#e6f0f7; color:#1f5f8b; }
  .fact { background:#eef1f4; color:#4a5057; }
  .badge { display:inline-block; padding:0 1.6mm; border-radius:2mm; font-size:8pt; font-weight:600; }
  .floating { font-size:8.6pt; color:var(--muted); margin-top:1.5mm; }
  .small { font-size:8.8pt; color:var(--muted); }
  ul { margin:0 0 2mm; padding-left:5mm; }
  @page { size:A4; margin:13mm 12mm; }
  @media print {
    body { background:#fff; }
    .sheet { width:auto; min-height:0; margin:0; padding:0; box-shadow:none; }
    .page-break { page-break-before:always; }
    h2 { break-after:avoid; }
  }
"""


def render_html(book: Runbook) -> str:
    esc = html.escape
    out: list[str] = []
    add = out.append
    add("<!DOCTYPE html>")
    add('<html lang="en">')
    add("<head>")
    add('<meta charset="utf-8">')
    add(f"<title>Build sheet - {esc(book.name)}</title>")
    add(f"<style>{_CSS}</style>")
    add("</head>")
    add("<body>")
    add('<div class="sheet">')
    add(f"<h1>{esc(book.name)}</h1>")
    meta = [f"<code>{esc(book.setup_id)}</code>", f"mode: {esc(book.mode)}", f"clock master: {esc(book.clock_master)}"]
    if book.bpm:
        meta.append(f"{book.bpm} BPM")
    add('<div class="meta">' + " &middot; ".join(meta) + "</div>")
    error_class = "ok" if not book.errors else "bad"
    warning_class = "ok" if not book.warnings else "bad"
    add('<div class="status">')
    add(f'<span class="chip {error_class}">{book.errors} errors</span>')
    add(f'<span class="chip {warning_class}">{book.warnings} warnings</span>')
    add(f'<span class="chip">{book.notes} notes</span>')
    add("</div>")
    add("<h2>Before you touch a cable</h2>")
    add("<ul>")
    add("<li>Power everything off, monitors down.</li>")
    add("<li>Phantom off on every input you will patch (unless a mic needs it).</li>")
    add("<li>Build the clock chain master-first; audio order is free.</li>")
    add("<li>Label both ends of every cable.</li>")
    add("</ul>")
    add("<h2>What you need</h2>")
    add('<table><tr><th style="width:14mm">Qty</th><th>Cable</th></tr>')
    for qty, cable in book.cable_totals:
        add(f"<tr><td>{qty}</td><td>{esc(cable)}</td></tr>")
    add("</table>")
    if book.cables:
        add('<table><tr><th style="width:20mm">Signal</th><th>Route</th><th>Notes</th></tr>')
        for line in book.cables:
            notes = esc("; ".join(line.notes))
            add(f"<tr><td>{esc(line.signal)}</td><td><code>{esc(line.route)}</code></td><td>{notes}</td></tr>")
        add("</table>")
    add("<h2>Build order</h2>")
    group = None
    for number, step in enumerate(book.steps, start=1):
        if step.group != group:
            group = step.group
            add(f"<h3>{esc(group)}</h3>")
        add('<div class="step"><div class="box"></div><div>')
        add(f"<b>{number}. {esc(step.text)}</b>")
        if step.look_for:
            add(f'<span class="look">look for: {esc(step.look_for)}</span>')
        add("</div></div>")
    add('<div class="page-break"></div>')
    add("<h2>Setting cards</h2>")
    add('<p class="small"><span class="badge rig">rig</span> set by this setup &nbsp; <span class="badge fact">factory</span> documented class default</p>')
    add('<div class="cards">')
    for card in book.cards:
        add('<div class="card">')
        add(f"<h4>{esc(card.title)}</h4>")
        add(f'<div class="sub">{esc(card.subtitle)}</div>')
        if card.settings:
            add("<table>")
            for line in card.settings:
                badge = "rig" if line.provenance == "rig" else "fact"
                add(f'<tr><td>{esc(line.where)}</td><td><code>{esc(line.value)}</code></td><td><span class="badge {badge}">{line.provenance}</span></td></tr>')
            add("</table>")
        if card.floating:
            add(f'<div class="floating">No documented default: {esc(", ".join(card.floating))}</div>')
        if card.note:
            add(f'<div class="floating"><i>{esc(card.note)}</i></div>')
        add("</div>")
    add("</div>")
    add("<h2>Channel plan</h2>")
    add('<table><tr><th style="width:16mm">Ch</th><th>Who answers</th><th>Note</th></tr>')
    for channel, who, note in book.channel_plan:
        add(f"<tr><td>{esc(channel)}</td><td>{esc(who)}</td><td>{esc(note)}</td></tr>")
    add("</table>")
    if book.controls:
        add('<div class="page-break"></div>')
        add("<h2>Controller maps</h2>")
        current: tuple[str, int] | None = None
        for line in book.controls:
            if (line.unit_id, line.bank) != current:
                current = (line.unit_id, line.bank)
                add(f"<h3>{esc(line.unit_id)} - bank {line.bank}</h3>")
                add("<table><tr><th>Knob</th><th>Channel</th><th>CC</th><th>Controls</th></tr>")
            add(
                f"<tr><td>{line.knob}</td><td>{line.channel}</td><td>{line.cc}</td>"
                f"<td>{esc(line.label)}</td></tr>"
            )
        add("</table>")
    add("<h2>If something is wrong</h2>")
    if book.troubleshooting:
        add('<table><tr><th style="width:60mm">Symptom</th><th>Check</th></tr>')
        for symptom, action in book.troubleshooting:
            add(f"<tr><td>{esc(symptom)}</td><td>{esc(action)}</td></tr>")
        add("</table>")
    else:
        add('<p class="small">No findings: the validator reports nothing for this rig.</p>')
    if book.acquisitions:
        add("<h2>Required acquisitions</h2><ul>")
        for item in book.acquisitions:
            add(f"<li>{esc(item)}</li>")
        add("</ul>")
    add("<h2>Where this sheet comes from</h2>")
    add(f'<p class="small">Derived from <code>setups/{esc(book.setup_id)}.yaml</code> plus the device classes, then checked by <code>validation.py</code>: {book.errors} errors, {book.warnings} warnings, {book.notes} notes. Values marked rig are set by the setup; factory values are documented class defaults; anything listed as floating has no documented default and must be set by ear.</p>')
    add("</div>")
    add("</body>")
    add("</html>")
    return chr(10).join(out) + chr(10)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Printable build sheet for one setup (read-only).")
    parser.add_argument("--setup", required=True, help="setup_id or path to setups/*.yaml")
    parser.add_argument("--format", choices=("md", "html"), default="md")
    parser.add_argument("--out", type=Path, default=None, help="output directory (default: runbooks/)")
    parser.add_argument("--stdout", action="store_true", help="print the sheet instead of writing a file")
    parser.add_argument("--root", default=str(ROOT), help="repository root")
    args = parser.parse_args(argv)
    try:
        book = build_runbook(args.setup, root=Path(args.root))
    except RunbookError as exc:
        print(f"error: {exc}")
        return 1
    text = render_html(book) if args.format == "html" else render_markdown(book)
    if args.stdout:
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
