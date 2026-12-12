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
    python runbook.py --setup fsh_live --sections patch,set,power   # only those parts
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, NamedTuple, Optional, Sequence, Union

import cablebox
from schema import (
    ConfigurableSetting,
    DeviceDefinition,
    Inventory,
    InventoryUnit,
    SetupConfiguration,
    SetupConnection,
    channel_bounds,
)
from validation import (
    PRICE_BANDS,
    Report,
    graded_keys,
    load_device_classes,
    load_inventory,
    load_setup,
    owned_cable_rows,
    price_is_stale,
    relevance,
    resolved_settings,
    validate_setup,
)

ROOT = Path(__file__).resolve().parent

# Every generated build sheet lives here. `_example_desk.yaml` is the template rig,
# so its sheet is the committed format sample; real rigs' sheets are derived and
# therefore ignored by git - regenerate instead of committing them.
RUNBOOKS_DIR = ROOT / "runbooks"

MIDI_SIGNALS = {"midi", "clock"}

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
    "UNIT_UNOWNED": ("A machine is not in the room yet", "the rig is theoretical - acquire it or swap the machine"),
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


class UnknownSection(RunbookError):
    """A part of the sheet nobody has.

    Refused rather than skipped: a caller who asks for `apendix-c` must not receive a sheet with
    the controller maps silently missing.
    """


class Section(NamedTuple):
    """One part of the sheet: the id a caller sends, and the title a chooser shows."""

    id: str
    title: str
    group: str = "body"


#: Every part of the sheet, in the order it prints - the one vocabulary behind the CLI, the
#: viewer's `?sections=`, the MCP tool and the canvas checkboxes. Numbering and lettering are
#: fixed: a sheet that prints only "Appendix C" is still Appendix C a week later.
SECTIONS: tuple[Section, ...] = (
    Section("need", "1. What you need"),
    Section("patch", "2. Connect it in this order"),
    Section("set", "3. Set these machines"),
    Section("power", "A. Power & adapters", "appendix"),
    Section("channels", "B. Channel plan", "appendix"),
    Section("controls", "C. Controller maps", "appendix"),
    Section("trouble", "D. Troubleshooting", "appendix"),
    Section("notes", "E. Notes & provenance", "appendix"),
)

SECTION_IDS: tuple[str, ...] = tuple(section.id for section in SECTIONS)
BODY_IDS: tuple[str, ...] = tuple(section.id for section in SECTIONS if section.group == "body")


def resolve_sections(value: Optional[Union[str, Sequence[str]]] = None) -> tuple[str, ...]:
    """The parts to print, always in canonical order whatever order they arrived in.

    `None`, `""` and `"all"` mean the whole sheet, which is what every caller got before this
    existed. An unknown id is an error that names the valid ones - never a quietly shorter sheet.
    """
    if value is None:
        return SECTION_IDS
    if isinstance(value, str):
        wanted = [part.strip() for part in value.split(",") if part.strip()]
        if not wanted or wanted == ["all"]:
            return SECTION_IDS
    else:
        wanted = [str(part).strip() for part in value if str(part).strip()]
        if not wanted:
            return SECTION_IDS
    unknown = [part for part in wanted if part not in SECTION_IDS]
    if unknown:
        raise UnknownSection(
            f"unknown section(s) {', '.join(unknown)} - choose from {', '.join(SECTION_IDS)}"
        )
    return tuple(section for section in SECTION_IDS if section in set(wanted))


def chosen_sections(
    sections: Optional[Sequence[str]] = None, appendices: bool = True
) -> tuple[str, ...]:
    """`sections` when given, else the legacy all-or-nothing appendices switch."""
    if sections is not None:
        return resolve_sections(sections)
    return SECTION_IDS if appendices else BODY_IDS


@dataclass
class Machine:
    unit_id: str
    name: str
    role: str
    owned: bool
    price: str = "—"
    price_low: Optional[float] = None
    price_high: Optional[float] = None
    price_paid: bool = False
    price_source: str = ""
    price_checked: str = ""
    price_stale: bool = False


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
    unrecorded: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    summary: str = ""
    cautions: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)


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
    cable_rows: list[tuple[str, str, str, str, str, str]]
    cost_line: str
    header_total: str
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
    rig_notes: list[str] = field(default_factory=list)
    price_note: str = ""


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


def _label(setting: ConfigurableSetting) -> str:
    """What the sheet calls a setting: the panel's own text first."""
    return setting.label or _setting_label(setting)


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


def _normalise(text: str) -> str:
    return " ".join(text.lower().split())


def _money(value: float, currency: str) -> str:
    if float(value).is_integer():
        return f"{currency} {value:,.0f}"
    return f"{currency} {value:,.2f}"


def _money_range(low: float, high: float, currency: str) -> str:
    if round(low, 2) == round(high, 2):
        return _money(low, currency)
    return f"{currency} {low:,.0f}-{high:,.0f}"


def _cable_rows(
    setup: SetupConfiguration, inventory: Optional[Inventory] = None
) -> tuple[list[tuple[str, str, str, str, str, str]], dict[str, Any]]:
    """A pick list, formatted: need, owned, what to pull and what to buy.

    The arithmetic - type + length, whole packs, rig overrides, owned cables - lives in
    `cablebox.pick_list`; this function only decides how it reads on the sheet.
    """
    currency = setup.costs.currency if setup.costs is not None and setup.costs.currency else "EUR"
    box = cablebox.load()
    summary: dict[str, Any] = {
        "currency": currency,
        "low": 0.0,
        "high": 0.0,
        "priced": 0,
        "unpriced": 0,
        "lines": 0,
        "need": 0,
        "own": 0,
        "buy": 0,
    }
    rows: list[tuple[str, str, str, str, str, str]] = []
    for line in cablebox.pick_list(setup, owned_cable_rows(inventory), box):
        summary["lines"] += 1
        summary["need"] += line["need"]
        summary["own"] += line["pull"]
        summary["buy"] += line["buy"]
        label = f"{line['cable']} · {line['length_cm']} cm" if line["length_cm"] else line["cable"]
        own_text = str(line["owned"]) if line["owned"] else "—"
        pull_text = str(line["pull"]) if line["pull"] else "—"
        if not line["buy"]:
            rows.append((label, str(line["need"]), own_text, pull_text, "—", "—"))
            continue
        if line["cost_eur"] is None:
            summary["unpriced"] += 1
            rows.append((label, str(line["need"]), own_text, pull_text, str(line["buy"]), "—"))
            continue
        summary["priced"] += 1
        summary["low"] += float(line["cost_eur"])
        summary["high"] += float(line["cost_eur"])
        suffix = ""
        if line["price_source"] == "catalogue" and (line["pack_size"] or 1) > 1:
            suffix = f" ({line['packs']} × {line['pack_size']}-pack)"
        rows.append(
            (
                label,
                str(line["need"]),
                own_text,
                pull_text,
                str(line["buy"]),
                _money(float(line["cost_eur"]), currency) + suffix,
            )
        )
    return rows, summary


def _unit_price(
    unit: Optional[InventoryUnit], device: Optional[DeviceDefinition], currency: str
) -> tuple[str, Optional[float], Optional[float], bool]:
    """(display, low, high, was_paid). Paid beats MSRP; repairs are added to the total."""
    if unit is not None and unit.owned and (
        unit.price_paid_eur is not None or unit.price_extra_eur is not None
    ):
        paid = float(unit.price_paid_eur or 0)
        extra = float(unit.price_extra_eur or 0)
        total = paid + extra
        display = f"{_money(paid, currency)} paid"
        if extra:
            display += f" + {_money(extra, currency)} extra"
        return (display, total, total, True)
    economics = device.economics if device is not None else None
    if economics is not None:
        if economics.market_status == "in_production" and economics.msrp_eur is not None:
            price = float(economics.msrp_eur)
            return (f"MSRP {_money(price, currency)}", price, price, False)
        used = economics.typical_used_range_eur
        if used and len(used) == 2:
            low, high = float(used[0]), float(used[1])
            return (f"used {_money_range(low, high, currency)}", low, high, False)
        if economics.price_tier:
            band = PRICE_BANDS.get(economics.price_tier, economics.price_tier)
            return (f"{band} (tier)", None, None, False)
    return ("—", None, None, False)


def _costs(machines: list[Machine], cable_summary: dict[str, Any]) -> tuple[str, str]:
    """The total line and the header chip; unpriced lines are counted, never guessed."""
    currency = cable_summary["currency"]
    paid_any = acquire_any = False
    paid_low = paid_high = acquire_low = acquire_high = 0.0
    unpriced = 0
    for machine in machines:
        if machine.price_low is None or machine.price_high is None:
            unpriced += 1
        elif machine.price_paid:
            paid_any = True
            paid_low += machine.price_low
            paid_high += machine.price_high
        else:
            acquire_any = True
            acquire_low += machine.price_low
            acquire_high += machine.price_high
    cables_any = bool(cable_summary["priced"])
    cable_unpriced = cable_summary.get("unpriced")
    if cable_unpriced is None:  # older callers only pass lines/priced
        cable_unpriced = cable_summary["lines"] - cable_summary["priced"]
    unpriced += int(cable_unpriced)
    lines = len(machines) + cable_summary["lines"]
    if not (paid_any or acquire_any or cables_any):
        return ("No prices recorded yet.", "")
    total_low = paid_low + acquire_low + cable_summary["low"]
    total_high = paid_high + acquire_high + cable_summary["high"]
    bits: list[str] = []
    if paid_any:
        bits.append(f"{_money_range(paid_low, paid_high, currency)} paid")
    if acquire_any:
        bits.append(f"{_money_range(acquire_low, acquire_high, currency)} to acquire")
    detail = " + ".join(bits)
    if cables_any:
        label = "cables to buy" if int(cable_summary.get("own", 0)) else "cables"
        cable_text = f"{label} {_money_range(cable_summary['low'], cable_summary['high'], currency)}"
        detail = f"{detail} · {cable_text}" if detail else cable_text
    if unpriced:
        detail += (" · " if detail else "") + f"{unpriced} of {lines} lines unpriced"
    total = _money_range(total_low, total_high, currency)
    line = f"**Rig total ≈ {total}**"
    if detail:
        line += f" — {detail}"
    return (line, f"≈ {total}")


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
    setup: SetupConfiguration,
    units: dict[str, InventoryUnit],
    devices: dict[str, DeviceDefinition],
    names: Names,
    currency: str,
) -> list[Machine]:
    machines: list[Machine] = []
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit is not None else None
        price, low, high, paid = _unit_price(unit, device, currency)
        economics = device.economics if device is not None else None
        machines.append(
            Machine(
                unit_id=participant.unit_id,
                name=names.unit(participant.unit_id),
                role=participant.role or "",
                owned=bool(unit.owned) if unit is not None else False,
                price=price,
                price_low=low,
                price_high=high,
                price_paid=paid,
                price_source=(economics.price_source or "") if economics is not None else "",
                price_checked=(economics.price_checked or "") if economics is not None else "",
                price_stale=price != "—" and price_is_stale(economics),
            )
        )
    return machines


def _price_note(setup: SetupConfiguration, machines: list[Machine]) -> str:
    """One line naming where the sheet's estimates came from and when they were checked.

    Derived, not authored: a machine price carries its class provenance, a cable
    price its `costs.cable_quotes` entry. Nothing is printed when nothing is priced.
    """
    devices: list[str] = []
    for machine in machines:
        if machine.price != "—" and (machine.price_source or machine.price_checked):
            entry = " ".join(bit for bit in (machine.price_source, machine.price_checked) if bit)
            if entry and entry not in devices:
                devices.append(entry)
    cables: list[str] = []
    if setup.costs is not None:
        for quote in setup.costs.cable_quotes.values():
            entry = " ".join(bit for bit in (quote.source or "", quote.checked or "") if bit)
            if entry and entry not in cables:
                cables.append(entry)
    box = cablebox.load()
    for _, cable, length in cablebox.bom(setup):
        _item, offer = cablebox.lookup(cable, length, box)
        if offer is None:
            continue
        entry = " ".join(bit for bit in (offer.source or "", offer.checked or "") if bit)
        if entry and entry not in cables:
            cables.append(entry)
    if not (devices or cables):
        return ""
    bits: list[str] = []
    if devices:
        bits.append(" · ".join(devices))
    if cables:
        bits.append("cables: " + " · ".join(cables))
    return "Estimates: " + "; ".join(bits) + "."


def _port_label(device: DeviceDefinition, port_id: str) -> str:
    for port in device.ports:
        if port.id == port_id:
            return port.label
    return port_id


LANE_TITLES = {
    "audio_track": "Audio tracks",
    "midi_track": "MIDI tracks",
    "midi_part": "Parts",
    "mixer_channel": "Channels",
    "fx_part": "Effects",
}


def _shared_title(members: list[Any]) -> str:
    """`Slot A`/`Slot B` -> "Slots"; falls back to the lane kind's name."""
    word_sets = [set((part.label or part.id).replace("(", " ").split()) for part in members]
    shared = set.intersection(*word_sets) if word_sets else set()
    words = sorted(word for word in shared if word[:1].isalpha() or word[:1].isdigit())
    if len(words) == 1:
        word = words[0]
        return word if word.endswith("s") else word + "s"
    return LANE_TITLES.get(members[0].kind, "Lanes") if members else "Lanes"


def _lane_groups(device: DeviceDefinition) -> list[tuple[str, list[Any]]]:
    """Lanes grouped by kind, in declaration order - audio and MIDI tracks are different tables."""
    kinds: list[str] = []
    for part in device.parts:
        if part.kind != "fx_part" and part.kind not in kinds:
            kinds.append(part.kind)
    groups: list[tuple[str, list[Any]]] = []
    for kind in kinds:
        members = [part for part in device.parts if part.kind == kind]
        title = LANE_TITLES.get(kind, "Lanes") if len(kinds) > 1 else _shared_title(members)
        groups.append((title, members))
    return groups


def _part_matrix(
    device: DeviceDefinition, members: list[Any], resolved: dict[str, Any], set_ids: set[str]
) -> Optional[Matrix]:
    """Only lanes this rig sets; a cell left at its default stays empty."""
    if not device.part_settings or not members:
        return None
    cells: dict[str, dict[str, str]] = {}
    columns: list[tuple[str, str]] = []
    for part_setting in device.part_settings:
        for part in members:
            if part_setting.parts and part.id not in part_setting.parts:
                continue
            key = f"{part.id}.{part_setting.id}"
            if key not in set_ids:
                continue
            cells.setdefault(part.id, {})[part_setting.id] = str(resolved.get(key, ""))
            if part_setting.id not in [column[0] for column in columns]:
                columns.append((part_setting.id, part_setting.label or humanize(part_setting.id)))
    if not columns:
        return None
    rows = [
        (part.label or part.id, [cells[part.id].get(setting_id, "") for setting_id, _ in columns])
        for part in members
        if part.id in cells
    ]
    if not rows:
        return None
    return Matrix([label for _, label in columns], rows)


GROUP_ORDER = ("Preset", "Routes", "Port names", "Filters")


def _ordered_groups(groups: dict[str, CardGroup]) -> list[CardGroup]:
    head = [groups.pop(title) for title in GROUP_ORDER if title in groups]
    return head + list(groups.values())


def _unique_labels(
    settings: list[ConfigurableSetting], reserved: Optional[set[str]] = None
) -> dict[str, str]:
    """Disambiguate settings that share a label, or collide with a per-lane label."""
    reserved = reserved or set()
    base = {setting.id: _label(setting) for setting in settings}
    counts = Counter(base.values())
    parents: dict[str, Counter] = {}
    for setting in settings:
        label = base[setting.id]
        if counts[label] > 1 or label in reserved:
            parts = (setting.menu_path or "").split(" > ")
            parent = parts[-2].strip() if len(parts) > 1 else ""
            parents.setdefault(label, Counter())[parent or humanize(setting.id)] += 1
    labels: dict[str, str] = {}
    for setting in settings:
        label = base[setting.id]
        if counts[label] > 1 or label in reserved:
            parts = (setting.menu_path or "").split(" > ")
            parent = parts[-2].strip() if len(parts) > 1 else ""
            if not parent or parent == label or parents[label][parent] > 1:
                parent = humanize(setting.id)
            label = f"{label} ({parent})"
        labels[setting.id] = label
    return labels


def _card(participant: Any, device: DeviceDefinition, names: Names, setup: SetupConfiguration) -> Card:
    resolved = resolved_settings(device, participant)
    set_ids = set(participant.settings)
    groups: dict[str, CardGroup] = {}
    leave: list[str] = []
    floating: list[str] = []
    unrecorded: list[str] = []
    notes: list[str] = []
    labels = _unique_labels(
        device.configurable_settings,
        reserved={setting.label for setting in device.part_settings if setting.label},
    )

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

    has_matrix = False
    midi_matrix = False
    for title, members in _lane_groups(device):
        matrix = _part_matrix(device, members, resolved, set_ids)
        if matrix is None:
            continue
        has_matrix = True
        groups.setdefault(title, CardGroup(title, matrix=matrix))
        if members and members[0].kind == "midi_track":
            midi_matrix = True
    if has_matrix and any(setting.id == "machine" for setting in device.part_settings):
        notes.append("Machine and input values are stored per lane - they apply to the part used live.")
    if midi_matrix:
        notes.append("MIDI tracks send on their channel; they do not answer it.")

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

    # A graded setting this rig depends on but does not state: the one list that
    # replaces the exhaustive "no documented default" wall (§10 F).
    part_labels = {part.id: (part.label or part.id) for part in device.parts}
    for key, setting in graded_keys(device, participant):
        if resolved.get(key) is not None:
            continue
        if relevance(setup, device, participant, setting) is None:
            continue
        label = getattr(setting, "label", None) or setting.id
        lane = key.split(".", 1)[0] if "." in key else None
        unrecorded.append(f"{part_labels.get(lane, lane)}: {label}" if lane else label)

    return Card(
        name=names.unit(participant.unit_id),
        role=participant.role or "",
        groups=_ordered_groups(groups),
        leave=leave,
        floating=floating,
        unrecorded=unrecorded,
        notes=notes,
        summary=(device.notes.summary or "") if device.notes is not None else "",
        cautions=list(device.notes.cautions) if device.notes is not None else [],
        limitations=list(device.notes.limitations) if device.notes is not None else [],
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
    return [_card(participant, device, names, setup) for participant, device in entries]


def _battery(text: str) -> str:
    """`4 x AA (alkaline / lithium / NiMH)` -> "4 x AA": the chemistry stays in the class."""
    return text.split("(")[0].strip() or text


def _power_text(device: Optional[DeviceDefinition]) -> tuple[str, str]:
    """One notation for every supply: volts/amps first, the model name in brackets."""
    if device is None or device.power is None:
        return ("unknown", "")
    power = device.power
    polarity = power.polarity.replace("_", " ") if power.polarity else ""
    spec = ""
    if power.dc_voltage_v:
        spec = f"{power.dc_voltage_v:g} V DC"
        if power.dc_current_ma:
            spec += f" / {power.dc_current_ma / 1000:g} A"
    psu = (power.included_psu or "").strip()
    if power.source == "external_adapter":
        text = spec or "external adapter"
        return (f"{text} ({psu})" if psu else text, polarity)
    if power.source == "internal_psu":
        return (f"mains lead ({power.mains_voltage or 'internal supply'})", polarity)
    if power.source == "usb_bus":
        return ("USB bus power", polarity)
    if power.source == "batteries":
        text = "batteries" + (f" ({_battery(power.battery)})" if power.battery else "")
        return (text + (" or USB bus power" if power.usb_bus_power else ""), polarity)
    parts: list[str] = []
    if spec:
        parts.append(spec)
    if power.battery:
        parts.append(f"batteries ({_battery(power.battery)})")
    if power.usb_bus_power:
        parts.append("USB bus power")
    text = " or ".join(parts) if parts else "see the device class"
    if psu:
        text += f" ({psu})"
    return (text, polarity)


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
    """Who answers each channel. Send-only settings stay on their machine card (and in appendix C
    for controllers): a send cannot collide with anything, so it does not belong in a receive map."""
    answers: dict[str, list[str]] = {}
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        device = devices.get(unit.device_id) if unit is not None else None
        if device is None:
            continue
        resolved = resolved_settings(device, participant)
        for part_setting in device.part_settings:
            if part_setting.kind != "channel" or part_setting.direction == "out":
                continue
            for part in device.parts:
                if part_setting.parts and part.id not in part_setting.parts:
                    continue
                token = str(resolved.get(f"{part.id}.{part_setting.id}", "")).strip()
                if token.isdigit():
                    answers.setdefault(token, []).append(names.part(participant.unit_id, part))
        for setting in device.configurable_settings:
            if setting.kind != "channel" and setting.unit != "channel":
                continue
            if setting.direction == "out":
                continue
            token = str(resolved.get(setting.id, "")).strip()
            if token.isdigit():
                answers.setdefault(token, []).append(f"{names.unit(participant.unit_id)} ({_label(setting)})")
    rows: list[tuple[str, str, str]] = []
    for channel in sorted(answers, key=int):
        answering = answers[channel]
        rows.append((channel, ", ".join(answering), "layering" if len(answering) > 1 else ""))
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
    """One row per finding class: faults as symptom -> check, notes as label -> where.

    A deliberate note keeps one place per line (the renderers turn the newline into a break);
    a fault's places stay inline because its check is the sentence that matters.
    """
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
        shown = places[:6] + (["…"] if len(places) > 6 else [])
        if deliberate:
            label = NOTE_LABELS.get(code, code.replace("_", " ").capitalize())
            body = "\n".join(shown) if shown else "whole rig"
            rows.append((label, f"[{code}] {body}"))
        else:
            symptom, action = SYMPTOMS.get(code, (code.replace("_", " ").capitalize(), findings[0].message))
            inline = ", ".join(shown)
            rows.append((symptom, f"[{code}] {action}" + (f" - {inline}" if inline else "")))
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
    cable_rows, cable_summary = _cable_rows(setup, inventory)
    machines = _machine_rows(setup, units, devices, names, cable_summary["currency"])
    cost_line, header_total = _costs(machines, cable_summary)
    return Runbook(
        setup_id=setup.setup_id,
        name=setup.name,
        summary=(setup.summary or "").strip(),
        errors=len(report.errors),
        warnings=len(report.warnings),
        notes=len(report.info),
        machines=machines,
        cable_rows=cable_rows,
        cost_line=cost_line,
        header_total=header_total,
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
        rig_notes=_rig_notes(setup),
        price_note=_price_note(setup, machines),
    )


def _rig_notes(setup: SetupConfiguration) -> list[str]:
    """`note`-grade rig facts: stored, printed as context, never a step (ARCHITECTURE §5)."""
    facts: list[str] = []
    tempo = getattr(setup.timebase, "bpm", None) if setup.timebase else None
    if tempo is not None:
        facts.append(f"Tempo: {tempo:g} BPM")
    return facts


def _status_line(book: Runbook) -> str:
    plural = lambda count, word: f"{count} {word}" + ("" if count == 1 else "s")
    line = (
        f"**Status:** {plural(book.errors, 'error')} · {plural(book.warnings, 'warning')} · "
        f"{plural(book.notes, 'note')}"
    )
    if book.header_total:
        line += f" · {book.header_total}"
    if book.errors:
        line += " - fix the faults before playing."
    return line


def _markdown_power(book: Runbook) -> list[str]:
    out: list[str] = []
    add = out.append
    add("## Appendix A — Power & adapters")
    add("")
    add("| Machine | Power | Polarity | As in YAML |")
    add("| :--- | :--- | :--- | :--- |")
    for name, power, polarity, unit_id in book.power:
        add(f"| {name} | {power} | {polarity or '—'} | `{unit_id}` |")
    add("")
    return out


def _markdown_channels(book: Runbook) -> list[str]:
    out: list[str] = []
    add = out.append
    add("## Appendix B — Channel plan")
    add("")
    if book.channel_plan:
        add("| Channel | Answers | Note |")
        add("| :---: | :--- | :--- |")
        for channel, answering, note in book.channel_plan:
            add(f"| {channel} | {answering} | {note} |")
        add("")
        add("_Only channels something listens on are listed - a send cannot collide. Send-only channels sit on the machine cards; controller sends are in appendix C._")
    else:
        add("No channel-carrying lane is set in this rig.")
    add("")
    return out


def _markdown_controls(book: Runbook) -> list[str]:
    out: list[str] = []
    add = out.append
    if book.controls:
        add("## Appendix C — Controller maps")
        add("")
        for (unit, bank), rows in _banks(book.controls):
            add(f"### {unit} — bank {bank}")
            add("")
            half = (len(rows) + 1) // 2
            left, right = rows[:half], rows[half:]
            add("| Knob | Channel | CC | Controls | Knob | Channel | CC | Controls |")
            add("| :---: | :---: | :---: | :--- | :---: | :---: | :---: | :--- |")
            for index in range(half):
                cells: list[str] = []
                for column in (left, right):
                    if index < len(column):
                        item = column[index]
                        cells.extend([str(item.knob), str(item.channel), str(item.cc), item.label])
                    else:
                        cells.extend(["", "", "", ""])
                add("| " + " | ".join(cells) + " |")
            add("")
    return out


def _markdown_trouble(book: Runbook) -> list[str]:
    out: list[str] = []
    add = out.append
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
            add(f"| {label} | {_cell_lines(where)} |")
        add("")
    return out


def _markdown_notes(book: Runbook) -> list[str]:
    out: list[str] = []
    add = out.append
    add("## Appendix E — Notes & provenance")
    add("")
    for fact in book.rig_notes:
        add(f"- {fact}")
    if book.rig_notes:
        add("")
    if book.notes_text:
        add(book.notes_text)
        add("")
    add(
        f"Derived from `setups/{book.setup_id}.yaml` plus the device classes, then checked by "
        f"`validation.py`: {book.errors} errors, {book.warnings} warnings, {book.notes} notes."
    )
    add(
        "The cards print the values this rig sets, the switches a documented factory default leaves alone, "
        "and the graded settings this rig depends on but does not state. Every option and every "
        "undocumented factory value belongs to the class: `python runbook.py --device <device_id>`."
    )
    return out


def _lane_header(title: str) -> str:
    return title[:-1] if title.endswith("s") else title


def _inline_html(text: str) -> str:
    """Escape, then honour **bold** - the only inline markup the sheet emits."""
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", html.escape(text))


def _cell_lines(text: str) -> str:
    """A table cell may hold several places; the sheet puts each on its own line."""
    return text.replace("\n", "<br>")


# One grid per column count: two tables with four columns share their column boundaries.
COLUMN_WIDTHS = {
    2: (40, 60),
    3: (44, 38, 18),
    4: (24, 36, 18, 22),
    5: (28, 16, 24, 16, 16),
    6: (34, 11, 11, 11, 11, 22),
    7: (22, 13, 13, 13, 13, 13, 13),
    8: (12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5, 12.5),
}


def _colgroup(count: int, widths: Optional[tuple[float, ...]] = None) -> str:
    chosen = widths or COLUMN_WIDTHS.get(count) or tuple(round(100 / count, 2) for _ in range(count))
    return "<colgroup>" + "".join(f'<col style="width:{width:g}%">' for width in chosen) + "</colgroup>"


def _matrix_widths(count: int) -> tuple[float, ...]:
    """Lane column first (28%), the rest split evenly, so a narrow matrix lines up with a wide one."""
    if count <= 1:
        return (100.0,)
    share = round(72 / (count - 1), 2)
    return (28.0,) + (share,) * (count - 1)


def _html_table(
    headers: list[str],
    rows: list[list[str]],
    numeric: tuple[int, ...] = (),
    css: str = "",
    widths: Optional[tuple[float, ...]] = None,
) -> list[str]:
    """Headers and cells arrive as escaped HTML; the helper adds the shared grid."""
    numeric_indices = set(numeric)
    head = "".join(
        f'<th class="n">{header}</th>' if index in numeric_indices else f"<th>{header}</th>"
        for index, header in enumerate(headers)
    )
    classes = "grid" + (f" {css}" if css else "")
    out = [f'<table class="{classes}">{_colgroup(len(headers), widths)}<tr>{head}</tr>']
    for row in rows:
        cells = "".join(
            f'<td class="n">{cell}</td>' if index in numeric_indices else f"<td>{cell}</td>"
            for index, cell in enumerate(row)
        )
        out.append(f"<tr>{cells}</tr>")
    out.append("</table>")
    return out


def _banks(lines: list[ControlLine]) -> list[tuple[tuple[str, int], list[ControlLine]]]:
    """Control lines grouped per (unit, bank), in the order the rig lists them."""
    banks: list[tuple[tuple[str, int], list[ControlLine]]] = []
    for line in lines:
        key = (line.unit, line.bank)
        if not banks or banks[-1][0] != key:
            banks.append((key, []))
        banks[-1][1].append(line)
    return banks


_MARKDOWN_CHUNKS: dict[str, Callable[[Runbook], list[str]]] = {}


def render_markdown(
    book: Runbook,
    sections: Optional[Sequence[str]] = None,
    appendices: bool = True,
) -> str:
    """The sheet an agent prints: the chosen parts, in the order `SECTIONS` lists them.

    `appendices` is the older all-or-nothing switch; it is consulted only when no selection is
    given, so existing callers keep working.
    """
    out: list[str] = []
    add = out.append
    add(f"# {book.name} — setup guide")
    add("")
    if book.summary:
        add(book.summary)
        add("")
    add(_status_line(book))
    add("")
    for section in chosen_sections(sections, appendices):
        out.extend(_MARKDOWN_CHUNKS[section](book))
    return "\n".join(out) + "\n"


def _markdown_need(book: Runbook) -> list[str]:
    """Section 1: the machines, the cables, and what still has to be acquired."""
    out: list[str] = []
    add = out.append
    add("## 1. What you need")
    add("")
    add("| Machine | Role | Price |")
    add("| :--- | :--- | :--- |")
    for machine in book.machines:
        role = machine.role or "—"
        if not machine.owned:
            role += " · not owned yet"
        price = machine.price + (" · stale" if machine.price_stale else "")
        add(f"| {machine.name} | {role} | {price} |")
    add("")
    add("| Cable | Need | Own | Pull | Buy | Cost |")
    add("| :--- | :---: | :---: | :---: | :---: | :--- |")
    for cable, need, own, pull, buy, cost in book.cable_rows:
        add(f"| {cable} | {need} | {own} | {pull} | {buy} | {cost} |")
    add("")
    if book.cost_line:
        add(book.cost_line)
        add("")
    if book.acquisitions:
        add("To acquire: " + "; ".join(book.acquisitions))
        add("")
    if book.price_note:
        add(f"_{book.price_note}_")
        add("")
    return out


def _markdown_patch(book: Runbook) -> list[str]:
    """Section 2: the patch order - the one place a route is written."""
    out: list[str] = []
    add = out.append
    add("## 2. Connect it in this order")
    add("")
    if book.patch:
        for step in book.patch:
            cable = f" — {step.cable}" if step.cable else ""
            add(f"- [ ] {step.text}{cable}")
            if step.attention:
                add(f"   - **attention:** {step.attention}")
    else:
        add("No cables in this rig.")
    add("")
    return out


def _markdown_set(book: Runbook) -> list[str]:
    """Section 3: one card per machine, last - a router is a card too."""
    out: list[str] = []
    add = out.append
    add("## 3. Set these machines")
    add("")
    for card in book.cards:
        add(f"### {card.name}" + (f" — {card.role}" if card.role else ""))
        add("")
        if card.summary:
            add(f"_{card.summary}_")
            add("")
        if not (
            card.groups
            or card.leave
            or card.floating
            or card.unrecorded
            or card.cautions
            or card.limitations
        ):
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
                    values = [f"`{cell}`" if cell else "" for cell in cells]
                    add(f"| {lane} | " + " | ".join(values) + " |")
                add("")
        if card.unrecorded:
            add("**Not recorded — this rig depends on it:** " + ", ".join(card.unrecorded) + ".")
            add("")
        if card.leave:
            add("_Leave as is: " + ", ".join(card.leave) + "._")
            add("")
        if card.floating:
            add(
                f"_{len(card.floating)} further setting(s) are not set; this manual documents no "
                "factory value for them._"
            )
            add("")
        for note in card.notes:
            add(f"_{note}_")
        if card.notes:
            add("")
        if card.cautions:
            add("**Cautions**")
            add("")
            for caution in card.cautions:
                add(f"- {caution}")
            add("")
        if card.limitations:
            add("**Not claimed**")
            add("")
            for limitation in card.limitations:
                add(f"- {limitation}")
            add("")
    return out


#: Which function prints which section, per format. A renderer is a loop over the chosen ids, so
#: a section can be printed alone - which is what `--sections` and the canvas checkboxes need.
_MARKDOWN_CHUNKS.update(
    {
        "need": _markdown_need,
        "patch": _markdown_patch,
        "set": _markdown_set,
        "power": _markdown_power,
        "channels": _markdown_channels,
        "controls": _markdown_controls,
        "trouble": _markdown_trouble,
        "notes": _markdown_notes,
    }
)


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
  td.n, th.n { text-align:center; white-space:nowrap; }
  td.v { white-space:nowrap; }
  table.grid { table-layout:fixed; }
  .costs td, .costs th { white-space:nowrap; }
  .keys td:first-child { color:var(--muted); }
  code { font-family:Consolas, monospace; font-size:9pt; background:#f4f6f8; padding:0 1mm; border-radius:1mm; }
  .status { display:flex; flex-wrap:wrap; gap:2mm; margin:2mm 0 3mm; }
  .chip { border:1px solid var(--line); border-radius:99px; padding:.6mm 3mm; font-size:8.6pt; }
  .chip.ok { color:#1f7a44; border-color:#bfe0cb; background:#f0f7f2; }
  .chip.bad { color:var(--warn); border-color:#e6c3c3; background:#faf1f1; font-weight:600; }
  .steps { list-style:none; margin:0 0 3mm; padding-left:0; }
  .steps li { display:grid; grid-template-columns:6mm 1fr; gap:1mm 2mm; padding:1.4mm 0; border-bottom:1px dotted var(--line); break-inside:avoid; }
  .box { width:4.5mm; height:4.5mm; border:1.2px solid #444; border-radius:1mm; margin-top:.6mm; }
  .cable { color:var(--muted); }
  .attention { grid-column:2; color:var(--warn); font-size:8.8pt; }
  .card { border:1px solid var(--line); border-radius:2mm; padding:2.5mm 3mm 1mm; margin:0 0 4mm; break-inside:avoid; }
  .card h3 { margin:0 0 1mm; color:var(--ink); }
  .card h3 .sub { color:var(--muted); font-weight:400; font-size:9pt; }
  .bank { display:grid; grid-template-columns:1fr 1fr; gap:5mm; align-items:start; }
  .bank table { font-size:8.8pt; margin-top:0; }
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


def _html_power(book: Runbook) -> list[str]:
    """Appendix A: where the power comes from, and which way round it is."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    add('<div class="page-break"></div>')
    add("<h2>Appendix A — Power &amp; adapters</h2>")
    power_rows = [[esc(name), esc(power), esc(polarity or "—"), f"<code>{esc(unit_id)}</code>"] for name, power, polarity, unit_id in book.power]
    out.extend(_html_table(["Machine", "Power", "Polarity", "As in YAML"], power_rows))
    return out


def _html_channels(book: Runbook) -> list[str]:
    """Appendix B: what each MIDI channel answers, in human names."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    add("<h2>Appendix B — Channel plan</h2>")
    if book.channel_plan:
        plan_rows = [
            [esc(channel), esc(answering), esc(note)]
            for channel, answering, note in book.channel_plan
        ]
        out.extend(_html_table(["Channel", "Answers", "Note"], plan_rows, numeric=(0,), widths=(13, 63, 24)))
        add(
            '<p class="small">Only channels something listens on are listed - a send cannot collide. '
            "Send-only channels sit on the machine cards; controller sends are in appendix C.</p>"
        )
    else:
        add('<p class="small">No channel-carrying lane is set in this rig.</p>')
    return out


def _html_controls(book: Runbook) -> list[str]:
    """Appendix C: the controller maps, two columns per bank."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    if book.controls:
        add('<div class="page-break"></div>')
        add("<h2>Appendix C — Controller maps</h2>")
        for (unit, bank), rows in _banks(book.controls):
            add(f"<h3>{esc(unit)} — bank {bank}</h3>")
            half = (len(rows) + 1) // 2
            add('<div class="bank">')
            for column in (rows[:half], rows[half:]):
                if not column:
                    continue
                table = [[str(line.knob), str(line.channel), str(line.cc), esc(line.label)] for line in column]
                out.extend(
                    _html_table(
                        ["Knob", "Channel", "CC", "Controls"],
                        table,
                        numeric=(0, 1, 2),
                        widths=(14, 14, 12, 60),
                    )
                )
            add("</div>")
    return out


def _html_trouble(book: Runbook) -> list[str]:
    """Appendix D: the two-minute check, then what to fix and what to leave alone."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    add('<div class="page-break"></div>')
    add("<h2>Appendix D — Troubleshooting</h2>")
    if book.quick_check:
        add("<h4>Two-minute check</h4><ul>")
        for line in book.quick_check:
            add(f"<li>{esc(line)}</li>")
        add("</ul>")
    add("<h4>Fix first</h4>")
    if book.faults:
        out.extend(
            _html_table(
                ["Symptom", "Check"],
                [[esc(symptom), esc(check)] for symptom, check in book.faults],
            )
        )
    else:
        add('<p class="small">Nothing: the validator reports no fault for this rig.</p>')
    if book.deliberate:
        add("<h4>Legal, deliberate (nothing to do)</h4>")
        out.extend(
            _html_table(
                ["Finding", "Where"],
                [[esc(label), _cell_lines(esc(where))] for label, where in book.deliberate],
            )
        )
    return out


def _html_notes(book: Runbook) -> list[str]:
    """Appendix E: the rig's own notes, then how this sheet was made."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    add('<div class="page-break"></div>')
    add("<h2>Appendix E — Notes &amp; provenance</h2>")
    if book.rig_notes:
        add('<ul class="small">')
        for fact in book.rig_notes:
            add(f"<li>{esc(fact)}</li>")
        add("</ul>")
    if book.notes_text:
        add(f'<p class="small">{esc(book.notes_text)}</p>')
    add(
        f'<p class="small">Derived from <code>setups/{esc(book.setup_id)}.yaml</code> plus the device classes, '
        f"then checked by <code>validation.py</code>: {book.errors} errors, {book.warnings} warnings, "
        f"{book.notes} notes. The cards print the values this rig sets, the switches a documented factory "
        "default leaves alone, and the graded settings this rig depends on but does not state. Every option "
        "and every undocumented factory value belongs to the class: "
        "<code>python runbook.py --device &lt;device_id&gt;</code>.</p>"
    )
    return out


#: Which function prints which section, per format.
_HTML_CHUNKS: dict[str, Callable[[Runbook], list[str]]] = {}


def render_html(
    book: Runbook,
    sections: Optional[Sequence[str]] = None,
    appendices: bool = True,
) -> str:
    """The A4 sheet a browser saves as PDF: the chosen parts, in `SECTIONS` order."""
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
    if book.header_total:
        add(f'<span class="chip">{esc(book.header_total)}</span>')
    if book.errors:
        add('<span class="chip bad">fix the faults before playing</span>')
    add("</div>")

    for section in chosen_sections(sections, appendices):
        out.extend(_HTML_CHUNKS[section](book))
    add("</div>")
    add("</body>")
    add("</html>")
    return "\n".join(out) + "\n"


def _html_need(book: Runbook) -> list[str]:
    """Section 1: machines, the cable bill, and what still has to be acquired."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    add("<h2>1. What you need</h2>")
    machine_rows: list[list[str]] = []
    for machine in book.machines:
        role = esc(machine.role or "—")
        if not machine.owned:
            role += " · not owned yet"
        price = machine.price + (" · stale" if machine.price_stale else "")
        machine_rows.append([esc(machine.name), role, esc(price)])
    out.extend(_html_table(["Machine", "Role", "Price"], machine_rows, css="costs"))
    cable_rows = [[esc(cell) for cell in row] for row in book.cable_rows]
    out.extend(
        _html_table(["Cable", "Need", "Own", "Pull", "Buy", "Cost"], cable_rows, numeric=(1, 2, 3, 4, 5), css="costs")
    )
    if book.cost_line:
        add(f'<p>{_inline_html(book.cost_line)}</p>')
    if book.acquisitions:
        add(f'<p class="small">To acquire: {esc("; ".join(book.acquisitions))}</p>')
    if book.price_note:
        add(f'<p class="small"><em>{esc(book.price_note)}</em></p>')

    return out


def _html_patch(book: Runbook) -> list[str]:
    """Section 2: the patch order, one tick box per step."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    add("<h2>2. Connect it in this order</h2>")
    if book.patch:
        add('<ul class="steps">')
        for step in book.patch:
            cable = f' <span class="cable">— {esc(step.cable)}</span>' if step.cable else ""
            add(f'<li><span class="box"></span><span>{esc(step.text)}{cable}</span>')
            if step.attention:
                add(f'<span class="attention">attention: {esc(step.attention)}</span>')
            add("</li>")
        add("</ul>")
    else:
        add('<p class="small">No cables in this rig.</p>')

    return out


def _html_set(book: Runbook) -> list[str]:
    """Section 3: one card per machine, last - a router is a card too."""
    esc = html.escape
    out: list[str] = []
    add = out.append
    add("<h2>3. Set these machines</h2>")
    for card in book.cards:
        add('<div class="card">')
        subtitle = f' <span class="sub">{esc(card.role)}</span>' if card.role else ""
        add(f"<h3>{esc(card.name)}{subtitle}</h3>")
        if card.summary:
            add(f'<p class="muted">{esc(card.summary)}</p>')
        if not (
            card.groups
            or card.leave
            or card.floating
            or card.unrecorded
            or card.cautions
            or card.limitations
        ):
            add('<p class="muted">Nothing to set on this machine.</p>')
        for group in card.groups:
            add(f"<h4>{esc(group.title)}</h4>")
            if group.rows:
                rows = [[esc(row.label), f"<code>{esc(row.value)}</code>"] for row in group.rows]
                out.extend(_html_table(["Setting", "Value"], rows, css="keys"))
            if group.matrix is not None:
                columns = group.matrix.columns
                rows = []
                for lane, cells in group.matrix.rows:
                    rows.append([esc(lane)] + [f"<code>{esc(cell)}</code>" if cell else "" for cell in cells])
                headers = [esc(_lane_header(group.title))] + [esc(column) for column in columns]
                out.extend(_html_table(headers, rows, css="matrix", widths=_matrix_widths(len(headers))))
        if card.unrecorded:
            add(
                '<p class="muted"><b>Not recorded &mdash; this rig depends on it:</b> '
                + esc(", ".join(card.unrecorded))
                + ".</p>"
            )
        if card.leave:
            add(f'<p class="muted">Leave as is: {esc(", ".join(card.leave))}</p>')
        if card.floating:
            add(
                f'<p class="muted">{len(card.floating)} further setting(s) are not set; '
                "this manual documents no factory value for them.</p>"
            )
        for note in card.notes:
            add(f'<p class="muted"><i>{esc(note)}</i></p>')
        if card.cautions:
            add('<h4>Cautions</h4>')
            add('<ul class="small">' + "".join(f"<li>{esc(item)}</li>" for item in card.cautions) + "</ul>")
        if card.limitations:
            add('<h4>Not claimed</h4>')
            add('<ul class="small">' + "".join(f"<li>{esc(item)}</li>" for item in card.limitations) + "</ul>")
        add("</div>")

    return out


#: Which function prints which section. A renderer is a loop over the chosen ids, so a section can
#: be printed alone - which is what `--sections`, `?sections=` and the canvas checkboxes need.
_HTML_CHUNKS.update(
    {
        "need": _html_need,
        "patch": _html_patch,
        "set": _html_set,
        "power": _html_power,
        "channels": _html_channels,
        "controls": _html_controls,
        "trouble": _html_trouble,
        "notes": _html_notes,
    }
)


def render_device_card(device_id: str, root: Path = ROOT) -> str:
    """One device class as a machine card: every option, its default, its grade.

    This is the home of the exhaustive "no documented default" list (§10 F). It is a
    class document, not a rig document: nothing here depends on a setup, so it prints
    the same words for every rig — and `--device` never writes a file.
    """
    devices, problems = load_device_classes(root)
    device = devices.get(device_id)
    if device is None:
        detail = "; ".join(problem.message for problem in problems if device_id in problem.message)
        raise RunbookError(f"device class {device_id!r} does not load" + (f": {detail}" if detail else ""))

    def options_text(setting: Any) -> str:
        if setting.kind == "enum":
            return ", ".join(setting.options or []) or "—"
        if setting.kind == "channel":
            minimum, maximum = channel_bounds(getattr(setting, "minimum", None), getattr(setting, "maximum", None))
            bits = [f"{minimum}–{maximum}"]
            if getattr(setting, "off_allowed", False):
                bits.append("OFF")
            if getattr(setting, "auto_allowed", False):
                bits.append("AUTO")
            return ", ".join(bits)
        if setting.kind == "int":
            if setting.minimum is None and setting.maximum is None:
                return "any"
            return f"{setting.minimum}–{setting.maximum}"
        return "on / off"

    def default_text(value: Any) -> str:
        return "—" if value is None else f"`{value}`"

    out: list[str] = []
    add = out.append
    identity = device.identity
    add(f"# {identity.manufacturer} {identity.model} — machine card")
    add("")
    if identity.category:
        add(f"_{', '.join(identity.category)}_")
        add("")
    add(f"Class card for `devices/{device_id}.yaml`. Every option the manual documents, its documented")
    add("factory value (`—` means the manual prints none) and its grade. No rig values appear here.")
    add("")
    if device.notes is not None and device.notes.summary:
        add(f"_{device.notes.summary}_")
        add("")

    if device.configurable_settings:
        add("## Global settings")
        add("")
        add("| Setting | Menu path | Options | Default | Grade | Source |")
        add("| :--- | :--- | :--- | :--- | :--- | :--- |")
        for setting in device.configurable_settings:
            label = setting.label or humanize(setting.id)
            add(
                f"| {label} (`{setting.id}`) | {setting.menu_path or '—'} | {options_text(setting)} "
                f"| {default_text(setting.default)} | {setting.grade} | {setting.source} |"
            )
        add("")

    if device.part_settings:
        add("## Per-lane settings")
        add("")
        add("| Setting | Applies to | Kind | Defaults | Grade |")
        add("| :--- | :--- | :--- | :--- | :--- |")
        for setting in device.part_settings:
            lane = ", ".join(setting.parts) if setting.parts else "every lane"
            defaults = ", ".join(f"{k}: `{v}`" for k, v in (setting.defaults or {}).items())
            if setting.default is not None:
                defaults = (defaults + ", " if defaults else "") + f"all: `{setting.default}`"
            add(
                f"| {setting.label or humanize(setting.id)} (`{setting.id}`) | {lane} | {setting.kind} "
                f"| {defaults or '—'} | {setting.grade} |"
            )
        add("")
        if device.parts:
            add("Lanes: " + ", ".join(f"{part.label or part.id} (`{part.id}`)" for part in device.parts) + ".")
            add("")

    if device.port_settings:
        add("## Per-port settings")
        add("")
        add("| Setting | Applies to | Options | Default | Grade |")
        add("| :--- | :--- | :--- | :--- | :--- |")
        for setting in device.port_settings:
            ports = ", ".join(setting.ports) if setting.ports else "every port"
            add(
                f"| {setting.label or humanize(setting.id)} (`{setting.id}`) | {ports} | {options_text(setting)} "
                f"| {default_text(setting.default)} | {setting.grade} |"
            )
        add("")

    add("## Ports")
    add("")
    add("| Port | Label | Direction | Signal | Connector |")
    add("| :--- | :--- | :--- | :--- | :--- |")
    for port in device.ports:
        add(f"| `{port.id}` | {port.label or '—'} | {port.dir} | {port.signal} | {port.connector} |")
    add("")

    if device.power is not None:
        add("## Power")
        add("")
        power = device.power
        bits = [f"source: {power.source}"]
        if power.dc_voltage_v:
            bits.append(f"{power.dc_voltage_v:g} V")
        if power.dc_current_ma:
            bits.append(f"{power.dc_current_ma:g} mA")
        if power.polarity:
            bits.append(power.polarity)
        if power.included_psu:
            bits.append(power.included_psu)
        add("- " + " · ".join(bits))
        add("")

    if device.notes is not None and device.notes.cautions:
        add("## Cautions")
        add("")
        for caution in device.notes.cautions:
            add(f"- {caution}")
        add("")
    if device.notes is not None and device.notes.limitations:
        add("## Not claimed")
        add("")
        for limitation in device.notes.limitations:
            add(f"- {limitation}")
        add("")

    return "\n".join(out).rstrip() + "\n"


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Printable setup guide for one rig (read-only).")
    parser.add_argument("--setup", default=None, help="setup_id or path to setups/*.yaml")
    parser.add_argument(
        "--device",
        default=None,
        help="print one device class as a machine card (every option, default and grade; no rig, writes nothing)",
    )
    parser.add_argument("--format", choices=("md", "html"), default="md")
    parser.add_argument("--out", type=Path, default=None, help="output directory (default: runbooks/)")
    parser.add_argument("--stdout", action="store_true", help="print the sheet instead of writing a file")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--sections",
        default=None,
        help=(
            "comma-separated parts to print, in any order (default: all) - "
            + ", ".join(SECTION_IDS)
        ),
    )
    selection.add_argument(
        "--no-appendices",
        action="store_true",
        help="body only (cables, patch order, machine cards) - a one-page field guide",
    )
    parser.add_argument("--root", default=str(ROOT), help="repository root")
    args = parser.parse_args(argv)
    if args.device:
        try:
            card = render_device_card(args.device, root=Path(args.root))
        except RunbookError as exc:
            print(f"error: {exc}")
            return 1
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        print(card, end="")
        return 0
    if not args.setup:
        parser.error("give --setup <setup_id> (a rig) or --device <device_id> (a machine card)")
    try:
        book = build_runbook(args.setup, root=Path(args.root))
    except RunbookError as exc:
        print(f"error: {exc}")
        return 1
    try:
        sections = BODY_IDS if args.no_appendices else resolve_sections(args.sections)
    except UnknownSection as exc:
        # A usage error, not a bad rig: the caller named a part of the sheet that does not exist.
        print(f"error: {exc}")
        return 2
    text = (
        render_html(book, sections=sections)
        if args.format == "html"
        else render_markdown(book, sections=sections)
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











