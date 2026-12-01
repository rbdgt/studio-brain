"""Cross-layer validation for Studio-Brain (see ARCHITECTURE.md §8).

Read-only: this module never writes `inventory.yaml`, `setups/` or `devices/`.
It answers one question: "would this setup work, and what does it need?"

Usage:
    python validation.py --setup current_studio
    python validation.py --all --strict
    python validation.py --setup portable --allow-new-gear --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Optional

import yaml
from pydantic import ValidationError

import cablebox
from schema import (
    DeviceDefinition,
    Inventory,
    InventoryUnit,
    Scalar,
    SetupConfiguration,
    SetupParticipant,
    channel_value_ok,
)

ROOT = Path(__file__).resolve().parent

AFFECT_CLOCK_TX = "clock_transmission"
AFFECT_CLOCK_RX = "clock_reception"
AFFECT_MIDI_OUT = "midi_out_thru"

CLOCK_TX_FALLBACK = ("clk_out",)
CLOCK_RX_FALLBACK = ("clk_in",)

PRICE_BANDS = {
    "utility_under_100": "under EUR 100",
    "budget_100_300": "EUR 100-300",
    "mid_300_800": "EUR 300-800",
    "flagship_800_plus": "EUR 800+",
}

#: An estimate older than this is reported as PRICE_STALE (info, never an error).
PRICE_STALE_AFTER_DAYS = 180


def price_checked_date(economics: Any) -> Optional[date]:
    """The day an estimate was fetched, or None when it records no usable date."""
    raw = getattr(economics, "price_checked", None) if economics is not None else None
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def price_age_days(economics: Any, today: Optional[date] = None) -> Optional[int]:
    checked = price_checked_date(economics)
    if checked is None:
        return None
    return ((today or date.today()) - checked).days


def price_is_stale(economics: Any, today: Optional[date] = None) -> bool:
    age = price_age_days(economics, today)
    return age is not None and age > PRICE_STALE_AFTER_DAYS


def has_price(economics: Any) -> bool:
    """True when the class states a number that a sheet would print."""
    if economics is None:
        return False
    return getattr(economics, "msrp_eur", None) is not None or bool(
        getattr(economics, "typical_used_range_eur", None)
    )


@dataclass
class Finding:
    """One report line. severity: error | warning | info."""

    severity: str
    code: str
    message: str
    unit_id: Optional[str] = None
    connection_id: Optional[str] = None
    setting: Optional[str] = None


@dataclass
class Report:
    setup_id: str = ""
    errors: list[Finding] = field(default_factory=list)
    warnings: list[Finding] = field(default_factory=list)
    info: list[Finding] = field(default_factory=list)
    channel_map: str = ""
    acquisitions: list[dict] = field(default_factory=list)
    suggested_inventory_entries: list[dict] = field(default_factory=list)

    def add(self, severity: str, code: str, message: str, **kw: Any) -> None:
        bucket = {"error": self.errors, "warning": self.warnings, "info": self.info}[severity]
        bucket.append(Finding(severity=severity, code=code, message=message, **kw))

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict:
        return {
            "setup_id": self.setup_id,
            "ok": self.ok,
            "errors": [asdict(f) for f in self.errors],
            "warnings": [asdict(f) for f in self.warnings],
            "info": [asdict(f) for f in self.info],
            "channel_map": self.channel_map,
            "acquisitions": self.acquisitions,
            "suggested_inventory_entries": self.suggested_inventory_entries,
        }


@dataclass
class LinkVerdict:
    """Answer to "may this cable go here?" - legal, or every reason it is not."""

    ok: bool
    findings: list[Finding] = field(default_factory=list)

    @property
    def codes(self) -> list[str]:
        return [finding.code for finding in self.findings]

    @property
    def error_codes(self) -> list[str]:
        """Only what blocks the cable - warnings and info are advisory."""
        return [finding.code for finding in self.findings if finding.severity == "error"]

    @property
    def severity(self) -> Optional[str]:
        """The worst severity present, so a caller can colour an edge."""
        for level in ("error", "warning", "info"):
            if any(finding.severity == level for finding in self.findings):
                return level
        return None


# --------------------------------------------------------------------------- io


#: The canvas keeps node positions in `setups/<setup_id>.layout.yaml`: same folder, same suffix,
#: never a rig. Everything that lists rigs has to agree about that, so it is decided here.
LAYOUT_SUFFIX = ".layout.yaml"


def is_setup_file(path: Path) -> bool:
    """True for a rig file: not a template (`_example.yaml`), not a layout beside a rig."""
    return (
        path.suffix == ".yaml"
        and not path.stem.startswith("_")
        and not path.name.endswith(LAYOUT_SUFFIX)
    )


def _read_yaml(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def load_device_classes(root: Path = ROOT) -> tuple[dict[str, DeviceDefinition], list[Finding]]:
    devices: dict[str, DeviceDefinition] = {}
    problems: list[Finding] = []
    for path in sorted((root / "devices").glob("*.yaml")):
        if path.stem.startswith("_"):
            continue
        try:
            devices[path.stem] = DeviceDefinition.model_validate(_read_yaml(path))
        except ValidationError as exc:
            problems.append(
                Finding("error", "DEVICE_CLASS_INVALID", f"{path.name}: {exc.error_count()} validation error(s)")
            )
    return devices, problems


def load_inventory(root: Path = ROOT) -> tuple[Optional[Inventory], Optional[Finding]]:
    path = root / "inventory.yaml"
    if not path.exists():
        return None, Finding("error", "INVENTORY_MISSING", f"{path.name} not found")
    try:
        return Inventory.model_validate(_read_yaml(path)), None
    except ValidationError as exc:
        return None, Finding("error", "INVENTORY_INVALID", f"{path.name}: {exc.error_count()} validation error(s)")


def owned_cable_rows(inventory: Optional[Inventory]) -> dict[tuple[str, int], int]:
    """(cable_id, length_cm) -> how many the studio owns. Duplicate rows and `qty` sum."""
    totals: dict[tuple[str, int], int] = {}
    if inventory is not None:
        for row in inventory.cables:
            key = (row.cable_id, int(row.length_cm))
            totals[key] = totals.get(key, 0) + int(row.qty)
    return totals


def owned_cable_qty(inventory: Optional[Inventory], cable_id: str, length_cm: Optional[int]) -> int:
    """How many of exactly this cable at exactly this length are owned (never a near length)."""
    if length_cm is None:
        return 0
    return owned_cable_rows(inventory).get((cable_id, int(length_cm)), 0)


@dataclass(frozen=True)
class Layers:
    """The class layer plus the inventory, loaded once and shared by a whole request.

    One canvas edit used to load the twenty device classes twice and parse `cablebox.yaml` once
    per connection - four seconds for one cable. Nothing here is mutable state: the cache is keyed
    by the files' own timestamps, so editing a class or the inventory is picked up on the next call.
    """

    devices: dict[str, DeviceDefinition]
    units: dict[str, InventoryUnit]
    inventory: Optional[Inventory]
    device_problems: tuple[Finding, ...] = ()
    inventory_problem: Optional[Finding] = None

    @property
    def cables(self) -> dict[tuple[str, int], int]:
        """(cable_id, length_cm) -> owned quantity, the shape `validate_configuration` wants."""
        return owned_cable_rows(self.inventory)


def _layers_stamp(root: Path) -> int:
    paths = [root / "inventory.yaml", *sorted((root / "devices").glob("*.yaml"))]
    return max((path.stat().st_mtime_ns for path in paths if path.is_file()), default=0)


_LAYERS_CACHE: dict[Path, tuple[int, Layers]] = {}


def load_layers(root: Path = ROOT, *, refresh: bool = False) -> Layers:
    """The class layer and the inventory for one root, cached until one of those files changes."""
    key = root.resolve()
    stamp = _layers_stamp(root)
    cached = _LAYERS_CACHE.get(key)
    if not refresh and cached is not None and cached[0] == stamp:
        return cached[1]
    devices, device_problems = load_device_classes(root)
    inventory, inventory_problem = load_inventory(root)
    units = {unit.unit_id: unit for unit in inventory.units} if inventory is not None else {}
    layers = Layers(
        devices=devices,
        units=units,
        inventory=inventory,
        device_problems=tuple(device_problems),
        inventory_problem=inventory_problem,
    )
    _LAYERS_CACHE[key] = (stamp, layers)
    return layers


def load_setup(ref: str, root: Path = ROOT) -> tuple[Optional[SetupConfiguration], Optional[Finding]]:
    candidate = Path(ref)
    if candidate.suffix in (".yaml", ".yml") or candidate.exists():
        path = candidate if candidate.is_absolute() else root / candidate
    else:
        path = root / "setups" / f"{ref}.yaml"
    if not path.exists():
        return None, Finding("error", "SETUP_MISSING", f"setup '{ref}' not found at {path}")
    try:
        return SetupConfiguration.model_validate(_read_yaml(path)), None
    except ValidationError as exc:
        return None, Finding("error", "SETUP_INVALID", f"{path.name}: {exc.error_count()} validation error(s)")


# ----------------------------------------------------------------- resolution


def declared_setting(device: DeviceDefinition, key: str) -> tuple[Optional[str], Any, Any]:
    """Resolve 'out_pol' (device-wide), 't2.in_channel' (per part) or 'trs_out_3.trs_type' (per port).

    Returns (scope, lane, setting): scope is None, "part" or "port"; lane is the
    Part/Port for a scoped key and None when the class does not declare that lane.
    A declared lane decides the kind, so `trs_out_1.no_such` is a *setting* error;
    when neither lane exists the setting id says which kind was intended, so the
    unknown lane is reported precisely (`SETTING_PORT_UNKNOWN` vs `PART_UNKNOWN`).
    """
    if "." not in key:
        setting = next((s for s in device.configurable_settings if s.id == key), None)
        return None, None, setting

    lane_id, _, setting_id = key.partition(".")
    port = next((p for p in device.ports if p.id == lane_id), None)
    if port is not None:
        return "port", port, next((s for s in device.port_settings if s.id == setting_id), None)
    part = next((p for p in device.parts if p.id == lane_id), None)
    if part is not None:
        return "part", part, next((s for s in device.part_settings if s.id == setting_id), None)
    port_setting = next((s for s in device.port_settings if s.id == setting_id), None)
    if port_setting is not None:
        return "port", None, port_setting
    return "part", None, next((s for s in device.part_settings if s.id == setting_id), None)


def as_bool(value: Any) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    if isinstance(value, str):
        token = value.strip().lower()
        if token in ("on", "true", "yes", "1"):
            return True
        if token in ("off", "false", "no", "0"):
            return False
    return None


CLOCK_ACTIVE_TOKENS = {"midi clock", "clock", "mtc", "midi time code", "ableton link"}


def as_clock(value: Any) -> Optional[bool]:
    """Clock linkage for a setting whose documented values name a sync source.

    `as_bool` only understands on/off, while a menu such as the MPC's
    Preferences > MIDI / Sync offers "MIDI Clock", "MIDI Time Code (MTC)" and
    "Ableton Link". Those name an active clock, so they count as on; anything
    unrecognised (e.g. the Nord Modular's EXT) stays unknown rather than guessed.
    """
    direct = as_bool(value)
    if direct is not None:
        return direct
    if isinstance(value, str):
        token = " ".join(re.sub(r"\(.*?\)", " ", value).split()).lower()
        if token in CLOCK_ACTIVE_TOKENS:
            return True
    return None


def as_int(value: Any) -> Optional[int]:
    """Coerce a stored scalar to int, or None when it is not an integer."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str):
        token = value.strip()
        if token.lstrip("-").isdigit():
            return int(token)
    return None


def value_is_legal(setting: Any, value: Scalar) -> bool:
    kind = setting.kind
    if kind == "enum":
        return value in (setting.options or [])
    if kind == "bool":
        return as_bool(value) is not None
    if kind == "int":
        try:
            number = int(value)
        except (TypeError, ValueError):
            return False
        lo = setting.minimum if setting.minimum is not None else 0
        hi = setting.maximum if setting.maximum is not None else 127
        return lo <= number <= hi
    if kind == "channel":
        return channel_value_ok(
            value,
            minimum=setting.minimum,
            maximum=setting.maximum,
            off_allowed=getattr(setting, "off_allowed", False),
            auto_allowed=getattr(setting, "auto_allowed", False),
        )
    return False


def setting_default(setting: Any, lane: Any = None) -> Any:
    """The documented factory value for one setting key, or `None` when none is documented.

    `lane` is the Part/Port the key names (or its id): a per-part schema may carry a value per
    lane (`defaults`), otherwise the uniform `default` applies. Used by the canvas form and by the
    writer, which drops a value that merely repeats the factory state instead of storing it.
    """
    lane_id = lane if isinstance(lane, str) else getattr(lane, "id", None)
    if lane_id is not None:
        defaults = getattr(setting, "defaults", None) or {}
        if lane_id in defaults:
            return defaults[lane_id]
    return getattr(setting, "default", None)


# ------------------------------------------------- graded settings (ARCHITECTURE §5)

#: `affects` tags that make a setting a clock/transport gate.
CLOCK_TX_AFFECTS = frozenset({"clock_transmission", "transport_transmission", "clock_out"})
CLOCK_RX_AFFECTS = frozenset({"clock_reception", "transport_reception", "clock_in"})
#: `affects` tags that decide how MIDI leaves a unit (thru, soft-thru, TRS polarity).
THRU_AFFECTS = frozenset({"midi_out_thru", "midi_out_thru_merge"})
#: `affects` tags about program changes: nothing in a rig proves PC traffic in v1.
PROGRAM_CHANGE_AFFECTS = frozenset(
    {"program_change", "program_change_reception", "program_change_transmission"}
)
#: The only grades a rig may be required to state. `setting` never nags.
GRADED = frozenset({"rig_critical", "safety"})


def midi_cables(setup: SetupConfiguration, unit_id: str) -> tuple[bool, bool]:
    """`(a MIDI/clock cable arrives at this unit, one leaves from it)` in this rig."""
    arrives = any(
        endpoint_parts(connection.to_endpoint)[0] == unit_id and connection.signal in ("midi", "clock")
        for connection in setup.connections
    )
    leaves = any(
        endpoint_parts(connection.from_endpoint)[0] == unit_id and connection.signal in ("midi", "clock")
        for connection in setup.connections
    )
    return arrives, leaves


def graded_keys(device: DeviceDefinition, participant: SetupParticipant) -> list[tuple[str, Any]]:
    """Every `(key, setting)` on this participant whose grade a rig may be required to state."""
    keys: list[tuple[str, Any]] = []
    for setting in device.configurable_settings:
        if setting.grade in GRADED:
            keys.append((setting.id, setting))
    for setting in device.part_settings:
        if setting.grade not in GRADED:
            continue
        for part in device.parts:
            if setting.parts and part.id not in setting.parts:
                continue
            keys.append((f"{part.id}.{setting.id}", setting))
    for setting in device.port_settings:
        if setting.grade not in GRADED:
            continue
        for port in device.ports:
            if setting.ports and port.id not in setting.ports:
                continue
            keys.append((f"{port.id}.{setting.id}", setting))
    return keys


def relevance(
    setup: SetupConfiguration,
    device: DeviceDefinition,
    participant: SetupParticipant,
    setting: Any,
) -> Optional[str]:
    """Why *this* rig uses this setting, or `None` when it does not (ARCHITECTURE §5).

    Computed, never declared - and deliberately narrow: only what the rig can prove
    is used is answered. A clock gate needs a cable on the side it governs, a thru
    needs a path through the unit, a channel needs a cable arriving, a CC reception
    needs a cable arriving *and* a controller map somewhere in the rig, a safety
    switch needs an audio cable arriving, a CV format needs a patched CV/gate jack.
    Note reception, program changes, audio-flow and USB tags answer `None` in v1:
    nothing in a setup proves that traffic exists, so a rig is never nagged about
    what this cannot judge.
    """
    unit_id = participant.unit_id
    arrives, leaves = midi_cables(setup, unit_id)
    affects = set(setting.affects or [])

    if affects & PROGRAM_CHANGE_AFFECTS or "prog" in setting.id or "pch" in setting.id:
        return None
    if affects & CLOCK_TX_AFFECTS and leaves:
        return "this rig takes clock from it"
    if affects & CLOCK_RX_AFFECTS and arrives:
        return "this rig sends it MIDI"
    if affects & THRU_AFFECTS and arrives and leaves and "cc" not in setting.id:
        return "this rig can pass MIDI through it"
    if (setting.kind == "channel" or "chan" in setting.id) and arrives:
        return f"a MIDI cable arrives at {unit_id}"
    if ("cc_reception" in affects or "cc" in setting.id) and arrives:
        if any(other.controls for other in setup.participants):
            return "this rig carries a controller map and a MIDI cable arrives at it"
    if affects & THRU_AFFECTS and arrives and leaves:
        return "this rig can pass MIDI through it"
    if setting.grade == "safety" and any(
        endpoint_parts(connection.to_endpoint)[0] == unit_id and connection.signal == "audio"
        for connection in setup.connections
    ):
        return "an audio cable arrives at it"
    if affects & {"cv_out", "gate_out"}:
        ports = {port.id: port for port in device.ports}
        for connection in setup.connections:
            for endpoint in (connection.from_endpoint, connection.to_endpoint):
                owner, _, port_id = endpoint.partition(".")
                port = ports.get(port_id)
                if owner == unit_id and port is not None and port.signal in ("cv", "gate"):
                    return "a CV/gate jack is patched"
    return None


def resolved_settings(device: DeviceDefinition, participant: SetupParticipant) -> dict[str, Any]:
    """Participant settings win; anything omitted falls back to the class default."""
    resolved: dict[str, Any] = dict(participant.settings)
    for setting in device.configurable_settings:
        if setting.id not in resolved and setting.default is not None:
            resolved[setting.id] = setting.default
    for part_setting in device.part_settings:
        for part_id, value in (part_setting.defaults or {}).items():
            resolved.setdefault(f"{part_id}.{part_setting.id}", value)
        if part_setting.default is not None:
            for part in device.parts:
                if part_setting.parts and part.id not in part_setting.parts:
                    continue
                resolved.setdefault(f"{part.id}.{part_setting.id}", part_setting.default)
    for port_setting in device.port_settings:
        if port_setting.default is None:
            continue
        for port in device.ports:
            if port_setting.ports and port.id not in port_setting.ports:
                continue
            resolved.setdefault(f"{port.id}.{port_setting.id}", port_setting.default)
    return resolved


# ------------------------------------------------------------- port semantics


def port_signal_ok(connection_signal: str, from_port: Any, to_port: Any) -> bool:
    if from_port.signal == connection_signal and to_port.signal == connection_signal:
        return True
    # MIDI clock travels over a MIDI cable; allow it explicitly rather than forcing a fake 'clock' port.
    if connection_signal == "clock" and {from_port.signal, to_port.signal} == {"midi"}:
        return True
    return False


def direction_ok(from_port: Any, to_port: Any) -> bool:
    from_ok = from_port.dir in ("out", "bidir", "passive_thru")
    to_ok = to_port.dir in ("in", "bidir", "passive_thru")
    return from_ok and to_ok


def effective_polarity(device: DeviceDefinition, port: Any, resolved: dict[str, Any]) -> Optional[str]:
    """'A' / 'B' / None (unknown or polarity-agnostic)."""
    if port.connector == "trs_3_5_midi_a":
        return "A"
    if port.connector == "trs_3_5_midi_b":
        return "B"
    if port.connector != "trs_3_5":
        return None
    # A switchable polarity only exists on the transmitting side; an input's wiring is fixed.
    if port.dir not in ("out", "bidir", "passive_thru"):
        return None
    for setting in device.configurable_settings:
        if AFFECT_MIDI_OUT not in (setting.affects or []):
            continue
        if not (setting.options and {"STD", "INV"} <= set(setting.options)):
            continue
        value = resolved.get(setting.id)
        if isinstance(value, str):
            token = value.strip().upper()
            if token == "STD":
                return "A"
            if token == "INV":
                return "B"
    for setting in device.port_settings:
        if setting.ports and port.id not in setting.ports:
            continue
        if not (setting.options and {"A", "B"} <= set(setting.options)):
            continue
        value = resolved.get(f"{port.id}.{setting.id}")
        if isinstance(value, str):
            token = value.strip().upper()
            if token in ("A", "B"):
                return token
    return None


def connector_issue(from_conn: str, to_conn: str, cable: Optional[str]) -> Optional[tuple[str, str, str]]:
    """Return (severity, code, message) for a connector pair, or None when they match."""
    if from_conn == to_conn:
        return None
    pair = {from_conn, to_conn}
    cable_text = (cable or "").lower()
    if pair == {"trs_3_5_midi_a", "trs_3_5_midi_b"}:
        return None  # reported precisely by the polarity check
    if pair <= {"trs_3_5", "trs_3_5_midi_a", "trs_3_5_midi_b"}:
        return None  # same 3.5 mm jack; only the documented polarity differs
    if "combo_xlr_trs" in pair and pair <= {"combo_xlr_trs", "ts_1_4", "trs_1_4", "xlr"}:
        return None  # a combo jack accepts TS/TRS 1/4-inch and XLR plugs directly
    if pair & {"din_5"}:
        if "adap" in cable_text or "din" in cable_text:
            return ("info", "ADAPTER_DECLARED", "TRS-to-DIN adapter declared on the connection")
        return ("warning", "ADAPTER_REQUIRED", "MIDI DIN and 3.5 mm TRS need an adapter cable")
    if pair == {"usb_a", "usb_c"}:
        return ("info", "USB_HOST_CABLE", "USB-A host to USB-C device is a standard cable - only the roles matter")
    if pair == {"usb_b", "usb_c"}:
        return ("error", "USB_CONNECTOR_MISMATCH", "USB-B and USB-C cannot be joined without a hub/adapter and a role change")
    if pair <= {"ts_1_4", "trs_1_4"}:
        return ("info", "BALANCE_MISMATCH", "balanced/unbalanced 1/4\" pair - correct cabling, level may differ")
    if "xlr" in pair:
        return ("warning", "XLR_ADAPTER_REQUIRED", "XLR and jack need an adapter cable")
    return ("warning", "CONNECTOR_ADAPTER_REQUIRED", f"{from_conn} and {to_conn} differ; check the adapter")


def endpoint_parts(endpoint: str) -> tuple[str, str]:
    unit_id, _, port_id = endpoint.partition(".")
    return unit_id, port_id


def class_defaults(device: DeviceDefinition) -> dict[str, Any]:
    """The documented factory values, used when no rig supplies a participant.

    Device-global settings keep their bare id; a per-port option is keyed
    `<port_id>.<setting_id>`, exactly as `resolved_settings` produces it.
    """
    values: dict[str, Any] = {setting.id: setting.default for setting in device.configurable_settings}
    for setting in device.port_settings:
        if setting.default is None:
            continue
        for port in device.ports:
            if setting.ports and port.id not in setting.ports:
                continue
            values[f"{port.id}.{setting.id}"] = setting.default
    return values


def _resolve_port(device: DeviceDefinition, ref: Any) -> Any:
    """A port of this device by id or by object; None when it is not one of its ports."""
    wanted = ref if isinstance(ref, str) else getattr(ref, "id", None)
    return next((port for port in device.ports if port.id == wanted), None)


def _port_name(ref: Any) -> str:
    return ref if isinstance(ref, str) else str(getattr(ref, "id", ref))


def port_link_ok(
    device_a: DeviceDefinition,
    port_a: Any,
    device_b: DeviceDefinition,
    port_b: Any,
    *,
    cable: Optional[str] = None,
    settings_a: Optional[dict[str, Any]] = None,
    settings_b: Optional[dict[str, Any]] = None,
) -> LinkVerdict:
    """May a cable join these two ports? The validator's own checks, without a rig.

    `port_a` / `port_b` accept a port id or a `Port`. Settings fall back to the
    documented factory values, because a canvas asks before a rig exists; pass
    `settings_a` / `settings_b` to ask about a rig's resolved values instead.
    """
    left = _resolve_port(device_a, port_a)
    right = _resolve_port(device_b, port_b)
    if left is None or right is None:
        findings: list[Finding] = []
        if left is None:
            findings.append(
                Finding("error", "PORT_UNKNOWN", f"'{_port_name(port_a)}' is not a port of {device_a.identity.model}")
            )
        if right is None:
            findings.append(
                Finding("error", "PORT_UNKNOWN", f"'{_port_name(port_b)}' is not a port of {device_b.identity.model}")
            )
        return LinkVerdict(False, findings)

    findings = []
    if not direction_ok(left, right):
        findings.append(
            Finding(
                "error",
                "DIRECTION_INVALID",
                f"{device_a.identity.model}.{left.id} is '{left.dir}' and {device_b.identity.model}.{right.id} is '{right.dir}'",
            )
        )
    if not port_signal_ok(left.signal, left, right):
        findings.append(
            Finding(
                "error",
                "SIGNAL_MISMATCH",
                f"{device_a.identity.model}.{left.id} carries '{left.signal}', "
                f"but {device_b.identity.model}.{right.id} is '{right.signal}'",
            )
        )
    issue = connector_issue(left.connector, right.connector, cable)
    if issue is not None:
        severity, code, message = issue
        findings.append(Finding(severity, code, message))

    if left.signal == "midi" and right.signal == "midi":
        polarity_a = effective_polarity(
            device_a, left, class_defaults(device_a) if settings_a is None else settings_a
        )
        polarity_b = effective_polarity(
            device_b, right, class_defaults(device_b) if settings_b is None else settings_b
        )
        if polarity_a and polarity_b and polarity_a != polarity_b:
            findings.append(
                Finding(
                    "error",
                    "MIDI_POLARITY_MISMATCH",
                    f"{device_a.identity.model}.{left.id} transmits Type {polarity_a} "
                    f"but {device_b.identity.model}.{right.id} expects Type {polarity_b}",
                )
            )
        elif polarity_a is None or polarity_b is None:
            findings.append(
                Finding(
                    "info",
                    "MIDI_POLARITY_AGNOSTIC",
                    "at least one end is polarity-agnostic or unset - no polarity requirement enforced",
                )
            )

    return LinkVerdict(not any(finding.severity == "error" for finding in findings), findings)


# ------------------------------------------------------------------- clock/sync


def _affect_setting_ids(device: DeviceDefinition, affect: str, fallback: tuple[str, ...]) -> list[str]:
    ids = [s.id for s in device.configurable_settings if affect in (s.affects or [])]
    if ids:
        return ids
    known = {s.id for s in device.configurable_settings}
    return [sid for sid in fallback if sid in known]


def clock_transmits(device: DeviceDefinition, resolved: dict[str, Any]) -> bool:
    ids = _affect_setting_ids(device, AFFECT_CLOCK_TX, CLOCK_TX_FALLBACK)
    if ids:
        return any(as_clock(resolved.get(sid)) is True for sid in ids)
    # No switch governs clock transmission: the capability itself is the state (e.g. Nord Modular).
    return bool(device.midi_and_sync and device.midi_and_sync.clock_tx)


def clock_receives(device: DeviceDefinition, resolved: dict[str, Any]) -> bool:
    ids = _affect_setting_ids(device, AFFECT_CLOCK_RX, CLOCK_RX_FALLBACK)
    if ids:
        return any(as_clock(resolved.get(sid)) is True for sid in ids)
    return bool(device.midi_and_sync and device.midi_and_sync.clock_rx)


def _connection_port(setup: SetupConfiguration, source_unit: str, target_unit: str, *, take: str) -> Optional[str]:
    """Port on one side of a cabled link between two units, or None."""
    for connection in setup.connections:
        source, _, from_port = connection.from_endpoint.partition(".")
        target, _, to_port = connection.to_endpoint.partition(".")
        if source == source_unit and target == target_unit:
            return from_port if take == "from" else to_port
    return None


def _forwards(
    setup: SetupConfiguration,
    unit_id: str,
    device: DeviceDefinition,
    resolved: dict[str, Any],
    upstream_unit: str,
    downstream_unit: str,
) -> bool:
    """Can this unit pass MIDI from its upstream neighbour on to its downstream one?"""
    if device.routing is not None and device.routing.model == "programmable":
        participant = next((p for p in setup.participants if p.unit_id == unit_id), None)
        if participant is None or not participant.routing:
            return False
        in_port = _connection_port(setup, upstream_unit, unit_id, take="to")
        out_port = _connection_port(setup, unit_id, downstream_unit, take="from")
        if in_port is None or out_port is None:
            return False
        return any(link.from_port == in_port and link.to_port == out_port for link in participant.routing)

    in_port_id = _connection_port(setup, upstream_unit, unit_id, take="to")
    out_port_id = _connection_port(setup, unit_id, downstream_unit, take="from")
    in_port = next((p for p in device.ports if p.id == in_port_id), None)
    out_port = next((p for p in device.ports if p.id == out_port_id), None)
    if in_port is None or out_port is None or in_port.signal != "midi" or out_port.signal != "midi":
        return False
    mode = device.midi_and_sync.midi_thru_mode if device.midi_and_sync else "none"
    if mode == "hardware_thru_jack":
        return out_port.dir == "passive_thru"
    if mode in ("configurable_soft_thru", "switchable_out_thru", "merged_out"):
        return out_port.dir in ("out", "bidir") and thru_active(device, resolved)
    return False


def thru_active(device: DeviceDefinition, resolved: dict[str, Any]) -> bool:
    """Can data arriving at this unit leave again down a MIDI cable?"""
    mode = device.midi_and_sync.midi_thru_mode if device.midi_and_sync else "none"
    if mode in ("hardware_thru_jack", "merged_out"):
        return True
    for setting in device.configurable_settings:
        if AFFECT_MIDI_OUT not in (setting.affects or []) and "thru" not in setting.id:
            continue
        value = resolved.get(setting.id)
        if isinstance(value, str) and value.strip().upper() == "THRU":
            return True
        if "thru" in setting.id and as_bool(value) is True:
            return True
    return False


def _declared_router_block(
    setup: SetupConfiguration,
    unit_id: str,
    device: DeviceDefinition,
    upstream_unit: str,
    downstream_unit: str,
) -> Optional[tuple[str, str]]:
    """The (in, out) pair the rig's own routing leaves out, or None.

    A programmable router is the one device where "nothing forwards" can be a
    recorded decision: `participants[].routing` lists every link the preset
    contains, so a cycle that no listed link closes is closed by the rig itself
    - documented, not lucky.
    """
    routing = device.routing
    if routing is None or routing.model != "programmable":
        return None
    participant = next((p for p in setup.participants if p.unit_id == unit_id), None)
    if participant is None or not participant.routing:
        return None
    in_port = _connection_port(setup, upstream_unit, unit_id, take="to")
    out_port = _connection_port(setup, unit_id, downstream_unit, take="from")
    if in_port is None or out_port is None:
        return None
    if any(link.from_port == in_port and link.to_port == out_port for link in participant.routing):
        return None
    return in_port, out_port


def midi_cycles(connections: list[Any]) -> list[list[str]]:
    """Unit-level cycles over MIDI/clock cables (a subset of the physical graph)."""
    adjacency: dict[str, set[str]] = {}
    for connection in connections:
        if connection.signal not in ("midi", "clock"):
            continue
        src, _ = endpoint_parts(connection.from_endpoint)
        dst, _ = endpoint_parts(connection.to_endpoint)
        adjacency.setdefault(src, set()).add(dst)
        adjacency.setdefault(dst, set())

    cycles: list[list[str]] = []
    colour: dict[str, int] = {node: 0 for node in adjacency}
    stack: list[str] = []

    def visit(node: str) -> None:
        colour[node] = 1
        stack.append(node)
        for nxt in adjacency.get(node, ()):  # deterministic enough for reporting
            if colour.get(nxt, 0) == 0:
                visit(nxt)
            elif colour.get(nxt) == 1:
                start = stack.index(nxt)
                cycle = stack[start:] + [nxt]
                if cycle not in cycles:
                    cycles.append(cycle)
        stack.pop()
        colour[node] = 2

    for node in sorted(adjacency):
        if colour[node] == 0:
            visit(node)
    return cycles


# ---------------------------------------------------------------- channel map


def channel_rows(
    participants: list[Any],
    resolved_by_unit: dict[str, dict[str, Any]],
    devices_by_unit: Optional[dict[str, DeviceDefinition]] = None,
) -> list[dict[str, Any]]:
    """One row per lane that owns a MIDI channel: unit, lane, setting, channel and direction.

    The map string is rendered from these rows and the canvas draws them, so neither can invent a
    channel the class did not declare as `kind: channel`. `direction` is the setting's own
    answer/send meaning (`None` is treated as in).
    """
    rows: list[dict[str, Any]] = []
    for participant in participants:
        device = (devices_by_unit or {}).get(participant.unit_id)
        channel_settings: set[str] = set()
        directions: dict[str, Optional[str]] = {}
        if device is not None:
            for setting in [*device.part_settings, *device.port_settings]:
                if setting.kind != "channel":
                    continue
                channel_settings.add(setting.id)
                directions[setting.id] = getattr(setting, "direction", None)
        for key, value in sorted(resolved_by_unit[participant.unit_id].items()):
            if "." not in key:
                continue
            lane_id, _, setting_id = key.partition(".")
            if device is not None and setting_id not in channel_settings:
                continue
            token = str(value).strip().upper()
            rows.append(
                {
                    "unit_id": participant.unit_id,
                    "lane": lane_id,
                    "setting": setting_id,
                    "key": key,
                    "token": token,
                    "channel": int(token) if token.isdigit() else None,
                    "direction": directions.get(setting_id),
                    "owner": f"{participant.unit_id}.{lane_id}",
                }
            )
    return rows


def channel_sharing(rows: list[dict[str, Any]]) -> dict[str, list[str]]:
    """channel -> the lanes that answer or send on it, only where more than one does."""
    owners: dict[str, list[str]] = {}
    for row in rows:
        if row["channel"] is not None:
            owners.setdefault(str(row["channel"]), []).append(row["owner"])
    return {channel: who for channel, who in owners.items() if len(who) > 1}


def build_channel_map(
    participants: list[Any],
    resolved_by_unit: dict[str, dict[str, Any]],
    report: Report,
    devices_by_unit: Optional[dict[str, DeviceDefinition]] = None,
) -> str:
    rows = channel_rows(participants, resolved_by_unit, devices_by_unit)
    per_unit: dict[str, list[str]] = {}
    for row in rows:
        per_unit.setdefault(row["unit_id"], []).append(f"{row['key']}={row['token']}")

    shared = channel_sharing(rows)
    for channel, who in sorted(shared.items()):
        report.add(
            "info",
            "CHANNEL_SHARED",
            f"channel {channel} is shared by {', '.join(who)} - layering, allowed",
        )

    if not per_unit and not shared:
        return "channel map: (no channel settings in this setup)"

    chunks = [f"{unit} " + " ".join(entries) for unit, entries in per_unit.items()]
    line = "channel map: " + " | ".join(chunks)
    if shared:
        detail = ", ".join(f"ch {channel}: {', '.join(who)}" for channel, who in sorted(shared.items()))
        line += f" | shared {detail} (layering)"
    return line


# ---------------------------------------------------------------- acquisitions


def acquisition_entry(unit: InventoryUnit, device: DeviceDefinition) -> dict:
    estimate = "unknown"
    economics = device.economics
    if economics is not None:
        if economics.market_status == "in_production" and economics.msrp_eur is not None:
            estimate = f"EUR {economics.msrp_eur} (new, estimate)"
        elif economics.typical_used_range_eur:
            low, high = economics.typical_used_range_eur
            estimate = f"EUR {low}-{high} (used, estimate)"
        elif economics.price_tier:
            band = PRICE_BANDS.get(economics.price_tier, economics.price_tier)
            estimate = f"{band} (tier estimate)"
    return {
        "unit_id": unit.unit_id,
        "device_id": unit.device_id,
        "model": device.identity.model,
        "price_estimate": estimate,
    }


def _price_findings(
    report: Report, unit: InventoryUnit, device: DeviceDefinition, today: Optional[date] = None
) -> None:
    """Make an unsourced or old estimate visible without ever blocking a rig.

    Both findings are info: a price never decides whether a patch works. They are
    addressed by `unit_id`, so a canvas can paint them on the machine card.
    """
    economics = device.economics
    if not has_price(economics):
        return
    model = device.identity.model
    if not economics.price_source or not economics.price_checked:
        missing = " and ".join(
            name for name, value in (("price_source", economics.price_source), ("price_checked", economics.price_checked))
            if not value
        )
        report.add(
            "info",
            "PRICE_UNSOURCED",
            f"the price estimate for '{unit.unit_id}' ({model}) has no {missing} - "
            "run `python pricing.py quote --device ...`, then apply it after review",
            unit_id=unit.unit_id,
        )
    elif price_is_stale(economics, today):
        age = price_age_days(economics, today)
        report.add(
            "info",
            "PRICE_STALE",
            f"the price estimate for '{unit.unit_id}' ({model}) was checked on "
            f"{economics.price_checked} ({age} days ago); refresh it with pricing.py",
            unit_id=unit.unit_id,
        )


# ------------------------------------------------------------------ orchestration


def validate_configuration(
    setup: SetupConfiguration,
    devices: dict[str, DeviceDefinition],
    units: dict[str, InventoryUnit],
    *,
    allow_new_gear: bool = False,
    report: Optional[Report] = None,
    today: Optional[date] = None,
    cables: Optional[dict[tuple[str, int], int]] = None,
) -> Report:
    """Judge one rig from objects: no files, no writes, no assumptions.

    This is the live seam a canvas uses: hand in the graph being edited and get
    the same findings the file-based `validate_setup` produces, each addressed by
    `unit_id`, `connection_id` and `setting`.
    """
    if report is None:
        report = Report()
    report.setup_id = setup.setup_id

    resolved_by_unit: dict[str, dict[str, Any]] = {}
    participant_devices: dict[str, tuple[InventoryUnit, DeviceDefinition]] = {}

    # --- participants: references, settings, ownership -----------------------
    for participant in setup.participants:
        unit = units.get(participant.unit_id)
        if unit is None:
            hinted = (participant.model_extra or {}).get("device_id")
            if allow_new_gear and hinted:
                report.suggested_inventory_entries.append(
                    {"unit_id": participant.unit_id, "device_id": hinted, "owned": False}
                )
                report.add(
                    "warning",
                    "UNIT_PROPOSED",
                    f"unit '{participant.unit_id}' is not in inventory.yaml; proposed as {hinted} (owned: false)",
                    unit_id=participant.unit_id,
                )
            else:
                message = f"participant '{participant.unit_id}' is not in inventory.yaml"
                if hinted:
                    message += " (class hint present; re-run with --allow-new-gear to propose it)"
                report.add("error", "UNIT_NOT_IN_POOL", message, unit_id=participant.unit_id)
            continue

        device = devices.get(unit.device_id)
        if device is None:
            report.add(
                "error",
                "DEVICE_CLASS_MISSING",
                f"unit '{unit.unit_id}' references device_id '{unit.device_id}', but devices/{unit.device_id}.yaml is missing or invalid",
                unit_id=unit.unit_id,
            )
            continue

        participant_devices[unit.unit_id] = (unit, device)
        resolved_by_unit[unit.unit_id] = resolved_settings(device, participant)

        for key, value in participant.settings.items():
            scope, lane, setting = declared_setting(device, key)
            if scope == "part" and lane is None:
                report.add(
                    "error",
                    "PART_UNKNOWN",
                    f"setting '{key}' references part '{key.split('.')[0]}', which {unit.device_id} does not declare",
                    unit_id=unit.unit_id,
                    setting=key,
                )
            elif scope == "port" and lane is None:
                report.add(
                    "error",
                    "SETTING_PORT_UNKNOWN",
                    f"setting '{key}' references port '{key.split('.')[0]}', which {unit.device_id} does not have",
                    unit_id=unit.unit_id,
                    setting=key,
                )
            elif setting is None:
                report.add(
                    "error",
                    "SETTING_UNKNOWN",
                    f"setting '{key}' is not declared by {unit.device_id}",
                    unit_id=unit.unit_id,
                    setting=key,
                )
            elif scope == "part" and setting.parts and lane.id not in setting.parts:
                report.add(
                    "error",
                    "SETTING_NOT_APPLICABLE",
                    f"setting '{key}' exists on {unit.device_id}, but only for parts {', '.join(setting.parts)}",
                    unit_id=unit.unit_id,
                    setting=key,
                )
            elif scope == "port" and setting.ports and lane.id not in setting.ports:
                report.add(
                    "error",
                    "SETTING_NOT_APPLICABLE",
                    f"setting '{key}' exists on {unit.device_id}, but only for ports {', '.join(setting.ports)}",
                    unit_id=unit.unit_id,
                    setting=key,
                )
            elif not value_is_legal(setting, value):
                report.add(
                    "error",
                    "SETTING_VALUE_INVALID",
                    f"setting '{key}' = {value!r} is not legal (kind={setting.kind}"
                    + (f", options={setting.options}" if setting.options else "")
                    + (f", range={setting.minimum}..{setting.maximum}" if setting.kind in ("int", "channel") else "")
                    + ")",
                    unit_id=unit.unit_id,
                    setting=key,
                )

        for setting in device.configurable_settings:
            if setting.less_than is None:
                continue
            left = as_int(resolved_by_unit[unit.unit_id].get(setting.id))
            right = as_int(resolved_by_unit[unit.unit_id].get(setting.less_than))
            if left is None or right is None:
                continue
            if left >= right:
                report.add(
                    "error",
                    "SETTING_RELATION_INVALID",
                    f"'{setting.id}' ({left}) must stay below '{setting.less_than}' ({right}) on {unit.device_id}",
                    unit_id=unit.unit_id,
                    setting=setting.id,
                )

        for key, setting in graded_keys(device, participant):
            if resolved_by_unit[unit.unit_id].get(key) is not None:
                continue
            why = relevance(setup, device, participant, setting)
            if why is None:
                continue
            label = getattr(setting, "label", None)
            name = f"'{key}' ({label})" if label else f"'{key}'"
            report.add(
                "info",
                "SETTING_UNDECLARED",
                f"{name} is not recorded and the manual documents no factory value: {why}",
                unit_id=unit.unit_id,
                setting=key,
            )

        if participant.routing or participant.filters or participant.port_labels or participant.routing_preset is not None:
            capability = device.routing
            if capability is None or capability.model != "programmable":
                report.add(
                    "error",
                    "ROUTING_NOT_DECLARED",
                    f"'{participant.unit_id}' declares internal routing, but {unit.device_id} does not model "
                    "programmable routing",
                    unit_id=unit.unit_id,
                )
            else:
                ports = {port.id: port for port in device.ports}
                for port_id in sorted(participant.port_labels):
                    if port_id not in ports:
                        report.add(
                            "error",
                            "ROUTING_PORT_UNKNOWN",
                            f"port label '{port_id}' on '{participant.unit_id}' is not a port of {unit.device_id}",
                            unit_id=unit.unit_id,
                            setting=port_id,
                        )
                for link in participant.routing:
                    for side, port_id in (("from", link.from_port), ("to", link.to_port)):
                        port = ports.get(port_id)
                        if port is None:
                            report.add(
                                "error",
                                "ROUTING_PORT_UNKNOWN",
                                f"routing link {link.from_port} -> {link.to_port} references unknown port '{port_id}'",
                                unit_id=unit.unit_id,
                                setting=port_id,
                            )
                            continue
                        allowed = ("in", "bidir", "passive_thru") if side == "from" else ("out", "bidir", "passive_thru")
                        if port.dir not in allowed:
                            report.add(
                                "error",
                                "ROUTING_DIRECTION_INVALID",
                                f"routing link {link.from_port} -> {link.to_port}: '{port_id}' is '{port.dir}' "
                                f"and cannot be the {side} end",
                                unit_id=unit.unit_id,
                                setting=port_id,
                            )
                for port_filter in participant.filters:
                    if port_filter.port not in ports:
                        report.add(
                            "error",
                            "ROUTING_PORT_UNKNOWN",
                            f"filter on '{participant.unit_id}' references unknown port '{port_filter.port}'",
                            unit_id=unit.unit_id,
                            setting=port_filter.port,
                        )

        # Absence is a fact about the room, not a fault in the rig: a machine that is not
        # owned (or not present) makes the rig *theoretical* - info, never blocking, and the
        # sheet still prints. Whether to close that gap is the owner's decision, not the file's.
        if not unit.owned:
            report.acquisitions.append(acquisition_entry(unit, device))
            report.add(
                "info",
                "UNIT_UNOWNED",
                f"unit '{unit.unit_id}' is not owned - the rig is theoretical until it is",
                unit_id=unit.unit_id,
            )

        if unit.availability not in (None, "present"):
            report.add(
                "info",
                "UNIT_UNAVAILABLE",
                f"unit '{unit.unit_id}' is marked availability={unit.availability} - "
                "the rig is theoretical until it is present",
                unit_id=unit.unit_id,
            )

        _price_findings(report, unit, device, today)

    # --- connections ---------------------------------------------------------
    for connection in setup.connections:
        ends: list[tuple[str, DeviceDefinition, Any]] = []
        resolved_connection = True
        for side, endpoint in (("from", connection.from_endpoint), ("to", connection.to_endpoint)):
            unit_id, port_id = endpoint_parts(endpoint)
            if unit_id not in participant_devices:
                if unit_id not in resolved_by_unit:
                    report.add(
                        "error",
                        "ENDPOINT_UNKNOWN_UNIT",
                        f"connection {connection.id} {side} uses unit '{unit_id}', which is not a usable participant",
                        connection_id=connection.id,
                    )
                resolved_connection = False
                continue
            _, device = participant_devices[unit_id]
            port = next((p for p in device.ports if p.id == port_id), None)
            if port is None:
                report.add(
                    "error",
                    "ENDPOINT_UNKNOWN_PORT",
                    f"connection {connection.id} {side} uses port '{port_id}', which {unit_id} does not have",
                    connection_id=connection.id,
                    unit_id=unit_id,
                )
                resolved_connection = False
                continue
            ends.append((unit_id, device, port))
        if not resolved_connection or len(ends) != 2:
            continue

        (unit_a, device_a, port_a), (unit_b, device_b, port_b) = ends

        if not port_signal_ok(connection.signal, port_a, port_b):
            report.add(
                "error",
                "SIGNAL_MISMATCH",
                f"connection {connection.id} declares '{connection.signal}' but joins {port_a.signal} -> {port_b.signal}",
                connection_id=connection.id,
            )

        if not direction_ok(port_a, port_b):
            report.add(
                "error",
                "DIRECTION_INVALID",
                f"connection {connection.id}: {unit_a}.{port_a.id} is '{port_a.dir}' and {unit_b}.{port_b.id} is '{port_b.dir}'",
                connection_id=connection.id,
            )

        issue = connector_issue(port_a.connector, port_b.connector, connection.cable)
        if issue is not None:
            severity, code, message = issue
            report.add(severity, code, f"connection {connection.id}: {message}", connection_id=connection.id)

        if connection.cable:
            # The cablebox prices a line by class + length; an unknown class or a missing
            # length is a gap in the rig data, never a physical fault - so it is info.
            item = cablebox.find(connection.cable)
            if item is None:
                report.add(
                    "info",
                    "CABLE_NOT_IN_CABLEBOX",
                    f"connection {connection.id}: cable '{connection.cable}' is not a cablebox class - the sheet cannot price it",
                    connection_id=connection.id,
                )
            elif connection.length_cm is None:
                report.add(
                    "info",
                    "CABLE_LENGTH_MISSING",
                    f"connection {connection.id}: cable '{connection.cable}' has no length_cm - the sheet cannot price it",
                    connection_id=connection.id,
                )

        if port_a.signal == "midi" and port_b.signal == "midi":
            polarity_a = effective_polarity(device_a, port_a, resolved_by_unit[unit_a])
            polarity_b = effective_polarity(device_b, port_b, resolved_by_unit[unit_b])
            if polarity_a and polarity_b and polarity_a != polarity_b:
                report.add(
                    "error",
                    "MIDI_POLARITY_MISMATCH",
                    f"connection {connection.id}: {unit_a}.{port_a.id} transmits Type {polarity_a} but {unit_b}.{port_b.id} expects Type {polarity_b}",
                    connection_id=connection.id,
                )
            elif polarity_a is None or polarity_b is None:
                report.add(
                    "info",
                    "MIDI_POLARITY_AGNOSTIC",
                    f"connection {connection.id}: at least one end is polarity-agnostic or unset - no polarity requirement enforced",
                    connection_id=connection.id,
                )

    # --- cable ownership ------------------------------------------------------
    # Info only: a theoretical rig is allowed to be short. The sheet turns this into a
    # pull/buy split; the catalogue prices only what actually has to be bought.
    if cables is not None:
        needed: dict[tuple[str, int], int] = {}
        for connection in setup.connections:
            if not connection.cable or connection.length_cm is None:
                continue
            item = cablebox.find(connection.cable)
            if item is None:
                continue
            key = (item.id, int(connection.length_cm))
            needed[key] = needed.get(key, 0) + 1
        for (cable_id, length_cm), count in sorted(needed.items()):
            owned = int(cables.get((cable_id, length_cm), 0))
            if owned < count:
                report.add(
                    "info",
                    "CABLE_SHORTAGE",
                    f"{cable_id} at {length_cm} cm: {count} needed, {owned} owned - {count - owned} to buy",
                )

    # --- programmable routing -------------------------------------------------
    for participant in setup.participants:
        entry = participant_devices.get(participant.unit_id)
        if entry is None:
            continue
        device = entry[1]
        if device.routing is None or device.routing.model != "programmable":
            continue
        prefix = participant.unit_id + "."
        cabled = [
            connection
            for connection in setup.connections
            if connection.from_endpoint.startswith(prefix) or connection.to_endpoint.startswith(prefix)
        ]
        if cabled and not participant.routing:
            report.add(
                "warning",
                "ROUTING_UNPROGRAMMED",
                f"'{participant.unit_id}' is programmable and cabled here, but no internal route is declared - "
                "nothing passes until a preset is programmed",
                unit_id=participant.unit_id,
            )

    # --- clock / timebase ----------------------------------------------------
    midi_sources = {
        endpoint_parts(connection.from_endpoint)[0]
        for connection in setup.connections
        if connection.signal in ("midi", "clock")
    }
    transmitters = [
        uid
        for uid, (_, dev) in participant_devices.items()
        if uid in midi_sources and clock_transmits(dev, resolved_by_unit[uid])
    ]
    receivers = [
        uid for uid, (_, dev) in participant_devices.items() if clock_receives(dev, resolved_by_unit[uid])
    ]
    declared_master = setup.timebase.master if setup.timebase else None

    if len(transmitters) > 1:
        report.add(
            "warning",
            "MULTIPLE_CLOCK_MASTERS",
            f"{len(transmitters)} units transmit clock ({', '.join(sorted(transmitters))}) - enable exactly one",
        )
    elif declared_master and declared_master != "external" and declared_master not in transmitters:
        report.add(
            "warning",
            "TIMEBASE_MASTER_NOT_TRANSMITTING",
            f"timebase.master '{declared_master}' does not transmit clock in this setup",
        )
    if receivers and not transmitters and not declared_master:
        report.add(
            "warning",
            "CLOCK_SOURCE_UNDECLARED",
            f"{len(receivers)} unit(s) receive clock but no master is declared: {', '.join(sorted(receivers))}",
        )

    # --- MIDI loops ----------------------------------------------------------
    for cycle in midi_cycles(setup.connections):
        path = " -> ".join(cycle)
        edges = list(zip(cycle, cycle[1:]))
        forwarded: list[str] = []
        declared: list[str] = []
        for position, (source, forwarder) in enumerate(edges):
            entry = participant_devices.get(forwarder)
            if entry is None:
                continue
            downstream = edges[(position + 1) % len(edges)][1]
            if _forwards(setup, forwarder, entry[1], resolved_by_unit[forwarder], source, downstream):
                forwarded.append(forwarder)
                continue
            block = _declared_router_block(setup, forwarder, entry[1], source, downstream)
            if block is not None:
                declared.append(f"{forwarder} does not route {block[0]} -> {block[1]}")
        if forwarded:
            report.add(
                "error",
                "MIDI_FEEDBACK_LOOP",
                f"MIDI cycle {path} with thru active on {', '.join(forwarded)} - data would loop",
            )
        elif declared:
            report.add(
                "info",
                "MIDI_CYCLE_INERT",
                f"MIDI cycle {path} carries nothing: {', '.join(declared)} - closed by the declared preset, legal",
            )
        else:
            report.add(
                "warning",
                "MIDI_CYCLE_INERT",
                f"MIDI cycle {path} exists but no thru is enabled on it - inert, but re-check after menu changes",
            )

    # --- channel map + report ------------------------------------------------
    participants_with_class = [p for p in setup.participants if p.unit_id in resolved_by_unit]
    devices_by_unit = {uid: dev for uid, (_, dev) in participant_devices.items()}
    report.channel_map = build_channel_map(participants_with_class, resolved_by_unit, report, devices_by_unit)
    return report


# --------------------------------------------------------------------------- cli


def validate_setup(
    ref: str,
    *,
    root: Path = ROOT,
    allow_new_gear: bool = False,
) -> Report:
    """Validate one saved setup against the inventory and device classes. Read-only.

    The loader half of the seam: it reads the three layers, then hands the objects
    to `validate_configuration`, so a canvas and the CLI are judged by one rule set.
    """
    report = Report()
    setup, problem = load_setup(ref, root)
    if problem is not None or setup is None:
        report.errors.append(problem or Finding("error", "SETUP_INVALID", "unreadable setup"))
        return report
    report.setup_id = setup.setup_id

    layers = load_layers(root)
    report.errors.extend(layers.device_problems)

    inventory = layers.inventory
    if layers.inventory_problem is not None or inventory is None:
        report.errors.append(
            layers.inventory_problem or Finding("error", "INVENTORY_INVALID", "unreadable inventory")
        )
        return report

    known_cable_ids = {item.id for item in cablebox.load().classes}
    for row in inventory.cables:
        if row.cable_id not in known_cable_ids:
            report.add(
                "error",
                "CABLE_INVENTORY_UNKNOWN_CLASS",
                f"cable '{row.unit_id}' names cable_id '{row.cable_id}', which is not a cablebox class",
            )

    return validate_configuration(
        setup,
        layers.devices,
        layers.units,
        allow_new_gear=allow_new_gear,
        report=report,
        cables=layers.cables,
    )


def _print_report(report: Report, as_json: bool, strict: bool = False) -> None:
    if as_json:
        print(json.dumps(report.to_dict(), indent=2))
        return
    print(f"setup: {report.setup_id}")
    for finding in report.errors:
        print(f"ERROR   {finding.code:<26} {finding.message}")
    for finding in report.warnings:
        print(f"WARNING {finding.code:<26} {finding.message}")
    for finding in report.info:
        print(f"INFO    {finding.code:<26} {finding.message}")
    if report.acquisitions:
        print("required acquisitions:")
        for item in report.acquisitions:
            print(f"  - {item['unit_id']} ({item['model']}): {item['price_estimate']}")
    if report.suggested_inventory_entries:
        print("suggested inventory entries (not written):")
        for item in report.suggested_inventory_entries:
            print(f"  - {item['unit_id']} -> {item['device_id']} (owned: false)")
    print(report.channel_map)
    strict_failure = strict and bool(report.warnings)
    if report.ok and not strict_failure:
        print("result: OK")
    elif report.ok:
        print("result: FAILED (strict: warnings treated as failure)")
    else:
        print("result: FAILED")
    if report.warnings or report.info:
        print(f"({len(report.warnings)} warning(s), {len(report.info)} info) - warnings never block a normal run")


def _exit_code(report: Report, strict: bool) -> int:
    if report.errors:
        return 1
    if strict and report.warnings:
        return 1
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate Studio-Brain setups against inventory + device classes (read-only)."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--setup", help="setup_id or path to a setups/*.yaml")
    group.add_argument("--all", action="store_true", help="validate every setups/*.yaml")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="treat warnings as failures (CI only; channel sharing stays info)",
    )
    parser.add_argument(
        "--allow-new-gear",
        action="store_true",
        help="propose inventory entries for unknown units that carry a device_id hint",
    )
    parser.add_argument("--json", action="store_true", help="machine-readable report")
    parser.add_argument("--root", default=str(ROOT), help="repository root")
    args = parser.parse_args(argv)

    root = Path(args.root)
    if args.all:
        refs = sorted(p.stem for p in (root / "setups").glob("*.yaml") if is_setup_file(p))
        if not refs:
            print("no setups found")
            return 0
    else:
        refs = [args.setup]

    worst = 0
    for ref in refs:
        report = validate_setup(ref, root=root, allow_new_gear=args.allow_new_gear)
        _print_report(report, args.json, args.strict)
        worst = max(worst, _exit_code(report, args.strict))
        if not args.json and len(refs) > 1:
            print()
    return worst


if __name__ == "__main__":
    sys.exit(main())
