import json
from pathlib import Path
from typing import Any, Literal, Optional, Union, get_args
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# Shared option lists (used by both Pydantic validation and Streamlit dropdowns)
CATEGORIES = [
    "synthesizer", "analog", "digital", "hybrid", "polyphonic", "monophonic",
    "drum_machine", "sampler", "groovebox", "fx", "reverb", "delay",
    "dynamics", "patchbay", "mixer", "interface", "midi_router", "sequencer", "computer",
    "midi_controller", "monitor"
]
PORT_DIRS = ["in", "out", "bidir", "passive_thru"]
SIGNAL_TYPES = ["audio", "midi", "cv", "gate", "clock", "usb_data", "adat", "spdif", "network", "power"]
CONNECTOR_TYPES = [
    "ts_1_4", "trs_1_4", "xlr", "combo_xlr_trs", "din_5",
    "trs_3_5_midi_a", "trs_3_5_midi_b", "ts_3_5", "trs_3_5",
    "usb_b", "usb_c", "usb_a", "toslink", "rj45",
    "barrel_dc", "iec_c14", "rca"
]
SIGNAL_LEVELS = [
    "+4dBu", "-10dBV", "hi_z", "mic", "eurorack_10vpp", "midi_current_loop", "digital",
    "+6dBu", "+9.5dBu", "+10dBu", "+15dBu", "+17dBu", "cv_0_5v"
]
ROUTING_BEHAVIORS = ["normalled", "half_normalled", "thru", "switched"]
PARADIGMS = ["knob_per_function", "hybrid_knob_and_shift", "encoder_and_screen", "matrix", "passive"]
DISPLAY_TYPES = ["none", "led_segments", "small_monochrome_lcd", "oled", "color_screen"]
MIDI_THRU_MODES = ["hardware_thru_jack", "configurable_soft_thru", "switchable_out_thru", "merged_out", "none"]
PRICE_TIERS = ["utility_under_100", "budget_100_300", "mid_300_800", "flagship_800_plus"]
MARKET_STATUSES = ["in_production", "discontinued_used_only"]

#: The canvas's colour tokens. A token, never a hex: colour lives in CSS, and a theme can
#: remap the same name without touching a rig.
Tone = Literal["slate", "teal", "amber", "violet", "rose", "green"]
TONE_TOKENS = list(get_args(Tone))

class FlexModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Identity(FlexModel):
    manufacturer: str
    brand: Optional[str] = Field(
        default=None,
        description='Short display name for menus and cards (e.g. "Elektron"); falls back to `manufacturer`.',
    )
    model: str
    category: list[str] = Field(default_factory=list)
    manual_ref: Optional[str] = None

    @field_validator("brand")
    @classmethod
    def _brand_is_a_name(cls, value: Optional[str]) -> Optional[str]:
        """Omit the field instead of leaving it blank; a brand is a name, not whitespace."""
        if value is None:
            return None
        text = value.strip()
        if not text:
            raise ValueError("brand is a display name - omit the field when there is nothing to say")
        return text


class Port(FlexModel):
    id: str = Field(..., description="Unique snake_case ID, e.g., audio_out_l")
    label: str = Field(..., description="Exact text printed on hardware chassis")
    dir: Literal["in", "out", "bidir", "passive_thru"]
    signal: Literal["audio", "midi", "cv", "gate", "clock", "usb_data", "adat", "spdif", "network", "power"]
    connector: Literal[
        "ts_1_4", "trs_1_4", "xlr", "combo_xlr_trs", "din_5",
        "trs_3_5_midi_a", "trs_3_5_midi_b", "ts_3_5", "trs_3_5",
        "usb_b", "usb_c", "usb_a", "toslink", "rj45",
        "barrel_dc", "iec_c14", "rca"
    ]
    level: Optional[Literal[
        "+4dBu", "-10dBV", "hi_z", "mic", "eurorack_10vpp", "midi_current_loop", "digital",
        "+6dBu", "+9.5dBu", "+10dBu", "+15dBu", "+17dBu", "cv_0_5v"
    ]] = None
    pair_with: Optional[str] = Field(
        default=None, description="Id of the other jack that forms one stereo channel with this one (5L/5R, A/B)"
    )
    notes: Optional[str] = None


class InternalRoute(FlexModel):
    from_port: str = Field(..., alias="from")
    to_port: str = Field(..., alias="to")
    behavior: Literal["normalled", "half_normalled", "thru", "switched"]


class Capabilities(FlexModel):
    polyphony: Optional[int] = None
    multitimbral_parts: int = 1
    architecture_summary: Optional[str] = None
    tags: list[str] = Field(default_factory=list)


class TactileInputs(FlexModel):
    keys_or_pads: str = "none"
    aftertouch: bool = False
    performance_controls: list[str] = Field(default_factory=list)


class ControlSurface(FlexModel):
    paradigm: Literal["knob_per_function", "hybrid_knob_and_shift", "encoder_and_screen", "matrix", "passive"]
    display: Optional[Literal["none", "led_segments", "small_monochrome_lcd", "oled", "color_screen"]] = Field(
        default=None,
        description='Omit (null) when the panel has a display whose type is not stated in the manual - do not write "none".',
    )
    tactile_inputs: TactileInputs = Field(default_factory=TactileInputs)
    dedicated_hands_on: list[str] = Field(default_factory=list)
    shift_or_menu_buried: list[str] = Field(default_factory=list)
    ergonomic_notes: list[str] = Field(default_factory=list)


class MidiParameter(FlexModel):
    name: str
    cc: int = Field(..., ge=0, le=127)
    range: list[int] = Field(default_factory=lambda: [0, 127])

class MidiAndSync(FlexModel):
    midi_channels: str = "1-16"
    clock_rx: bool = True
    clock_tx: bool = False
    midi_thru_mode: Literal[
        "hardware_thru_jack", "configurable_soft_thru", "switchable_out_thru", "merged_out", "none"
    ] = "none"
    program_change_rx: bool = True
    key_parameters: list[MidiParameter] = Field(default_factory=list)

Scalar = Union[str, int, float, bool]

PART_KINDS = ["midi_part", "audio_track", "midi_track", "fx_part", "mixer_channel"]
SETTING_KINDS = ["enum", "bool", "int", "channel"]
AVAILABILITIES = ["present", "loaned", "broken", "other_location"]
CHANNEL_MODELS = ["per_part", "auto_plus_per_part", "single_part", "key_split"]


def channel_bounds(minimum: Optional[int], maximum: Optional[int]) -> tuple[int, int]:
    lo = 1 if minimum is None else minimum
    hi = 16 if maximum is None else maximum
    if lo > hi:
        raise ValueError(f"channel minimum {lo} exceeds maximum {hi}")
    return lo, hi


def channel_value_ok(
    value: Scalar,
    *,
    minimum: Optional[int] = None,
    maximum: Optional[int] = None,
    off_allowed: bool = False,
    auto_allowed: bool = False,
) -> bool:
    """True when `value` is a legal channel for a kind=channel setting."""
    lo, hi = channel_bounds(minimum, maximum)
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return lo <= value <= hi
    if isinstance(value, str):
        token = value.strip().upper()
        if off_allowed and token == "OFF":
            return True
        if auto_allowed and token == "AUTO":
            return True
        if token.isdigit():
            return lo <= int(token) <= hi
    return False


SettingGrade = Literal["rig_critical", "safety", "setting"]

#: The ladder (ARCHITECTURE.md §5). `content` is deliberately absent: it is not a
#: grade a value can hold, it is the absence of a field. `note` is the grade of
#: rig-level facts (timebase.bpm, summary, notes, role, port_labels), not a setting.
GRADE_VALUES: tuple[str, ...] = ("rig_critical", "safety", "setting")


def check_setting_grade(*, sid: str, grade: str, kind: str, affects: list[str]) -> None:
    """A rig-critical setting must name how a rig uses it (ARCHITECTURE.md §5).

    Relevance is computed from `affects` (a cable arrives, a cable leaves, the unit
    sources the clock, a controller map addresses the unit) or, for kind=channel,
    from the cable that carries the lane. A rig-critical setting with neither could
    never be judged relevant, so it would be silently never reported - a quiet lie.
    """
    if grade == "rig_critical" and not affects and kind != "channel":
        raise ValueError(
            f"{sid}: grade=rig_critical needs affects (or kind=channel), "
            "because relevance is computed from it"
        )


def check_setting_shape(
    *,
    sid: str,
    kind: str,
    options: Optional[list[str]],
    minimum: Optional[int],
    maximum: Optional[int],
    step: Optional[int],
    off_allowed: bool,
    auto_allowed: bool,
    default: Optional[Scalar],
) -> None:
    """Shared validation for device-global settings and per-part setting schemas."""
    if kind == "enum":
        if not options:
            raise ValueError(f"{sid}: kind=enum needs a non-empty 'options' list")
        if default is not None and default not in options:
            raise ValueError(f"{sid}: default {default!r} is not in options {options}")
    elif kind == "bool":
        if options and set(options) - {"on", "off"}:
            raise ValueError(f"{sid}: kind=bool options must be 'on'/'off' only")
        if default is not None and default not in ("on", "off", True, False):
            raise ValueError(f"{sid}: kind=bool default must be 'on'/'off' or a boolean")
    elif kind == "int":
        if minimum is None or maximum is None:
            raise ValueError(f"{sid}: kind=int needs 'minimum' and 'maximum'")
        if minimum > maximum:
            raise ValueError(f"{sid}: minimum {minimum} exceeds maximum {maximum}")
        if step is not None and step <= 0:
            raise ValueError(f"{sid}: step must be a positive integer")
        if default is not None:
            try:
                value = int(default)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"{sid}: kind=int default must be an integer") from exc
            if not (minimum <= value <= maximum):
                raise ValueError(f"{sid}: default {value} outside {minimum}..{maximum}")
    elif kind == "channel":
        lo, hi = channel_bounds(minimum, maximum)
        if default is not None and not channel_value_ok(
            default, minimum=lo, maximum=hi, off_allowed=off_allowed, auto_allowed=auto_allowed
        ):
            raise ValueError(
                f"{sid}: default {default!r} is not a legal channel "
                f"(1..{hi}{', OFF' if off_allowed else ''}{', AUTO' if auto_allowed else ''})"
            )


class Part(FlexModel):
    """An independently addressable lane: track, slot, timbre or mixer channel."""

    id: str = Field(..., description='Short id used in setup keys, e.g. "t2"')
    label: Optional[str] = Field(default=None, description='Chassis/manual label, e.g. "Track 2"')
    kind: Literal["midi_part", "audio_track", "midi_track", "fx_part", "mixer_channel"] = "midi_part"
    notes: Optional[str] = None


class PartSetting(FlexModel):
    """A setting schema instantiated once per part (see ARCHITECTURE.md §7)."""

    id: str = Field(..., description='e.g. "in_channel", "out_channel", "output"')
    label: Optional[str] = Field(
        default=None,
        description='Text printed on the panel for this setting, e.g. "AB", "48V". Used instead of the id in a sheet.',
    )
    parts: list[str] = Field(
        default_factory=list,
        description="Applicability filter: the Part ids this setting exists on. Empty = every declared part.",
    )
    kind: Literal["enum", "bool", "int", "channel"] = "enum"
    options: Optional[list[str]] = None
    minimum: Optional[int] = None
    maximum: Optional[int] = None
    step: Optional[int] = None
    off_allowed: bool = Field(default=False, description="Allow the literal OFF (Elektron-style)")
    auto_allowed: bool = Field(default=False, description="Allow the literal AUTO (follow active part)")
    unit: Optional[str] = None
    direction: Optional[Literal["in", "out"]] = Field(
        default=None,
        description=(
            'For kind=channel: "in" = this lane answers the channel, "out" = it sends on it. '
            "None is treated as in. The build sheet keeps the two apart (answers vs sends)."
        ),
    )
    default: Optional[Scalar] = Field(default=None, description="Default when it does not vary per part")
    defaults: dict[str, Scalar] = Field(
        default_factory=dict, description="Per-part factory defaults, keyed by Part.id"
    )
    grade: SettingGrade = Field(
        default="setting",
        description=(
            "How a rig depends on this lane setting (ARCHITECTURE.md §5): rig_critical = the rig only "
            "works if this is this value; safety = a wrong value damages gear or the signal; setting = "
            "dialled for the show. Omitted means setting, so a class that says nothing never nags."
        ),
    )
    affects: list[str] = Field(default_factory=list)
    source: Literal["manual", "owner", "unverified"] = "manual"
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _validate_shape(self) -> "PartSetting":
        check_setting_shape(
            sid=self.id,
            kind=self.kind,
            options=self.options,
            minimum=self.minimum,
            maximum=self.maximum,
            step=self.step,
            off_allowed=self.off_allowed,
            auto_allowed=self.auto_allowed,
            default=self.default,
        )
        check_setting_grade(sid=self.id, grade=self.grade, kind=self.kind, affects=self.affects)
        lo, hi = channel_bounds(self.minimum, self.maximum) if self.kind == "channel" else (None, None)
        for part_id, value in self.defaults.items():
            if self.kind == "channel":
                ok = channel_value_ok(
                    value,
                    minimum=lo,
                    maximum=hi,
                    off_allowed=self.off_allowed,
                    auto_allowed=self.auto_allowed,
                )
            elif self.kind == "enum":
                ok = value in (self.options or [])
            elif self.kind == "bool":
                ok = value in ("on", "off", True, False)
            else:
                ok = isinstance(value, int) and not isinstance(value, bool)
            if not ok:
                raise ValueError(f"{self.id}: defaults[{part_id!r}] = {value!r} is not legal for kind={self.kind}")
        if self.parts:
            outside = sorted(set(self.defaults) - set(self.parts))
            if outside:
                raise ValueError(f"{self.id}: defaults reference parts outside its parts filter: {outside}")
        return self


class ConfigurableSetting(FlexModel):
    """A hardware/menu option on the device class; the active value belongs in a setup."""

    id: str = Field(..., description="Unique snake_case key, e.g., output_polarity")
    label: Optional[str] = Field(
        default=None,
        description='Text printed on the panel for this setting, e.g. "48V", "USB 1/2". Used instead of the id in a sheet.',
    )
    menu_path: Optional[str] = Field(default=None, description='e.g., "CONFIG > AUDIO > POLARITY"')
    kind: Literal["enum", "bool", "int", "channel"] = "enum"
    options: Optional[list[str]] = Field(default=None, description='Discrete states for kind=enum, e.g., ["STD", "INV"]')
    off_allowed: bool = Field(default=False, description="Allow the literal OFF (kind=channel)")
    auto_allowed: bool = Field(default=False, description="Allow the literal AUTO (kind=channel)")
    minimum: Optional[int] = Field(default=None, description="Lowest allowed value for kind=int")
    maximum: Optional[int] = Field(default=None, description="Highest allowed value for kind=int")
    step: Optional[int] = Field(default=None, description="Increment for kind=int, if the device steps")
    less_than: Optional[str] = Field(
        default=None,
        description="Id of another kind=int setting on the same device that this value must stay strictly below (paired ranges, e.g. velocity min < velocity max).",
    )
    unit: Optional[str] = Field(default=None, description='e.g., "channel", "cents", "quarter notes"')
    direction: Optional[Literal["in", "out"]] = Field(
        default=None,
        description=(
            'For kind=channel: "in" = the device answers the channel, "out" = it sends on it. '
            "None is treated as in. The build sheet keeps the two apart (answers vs sends)."
        ),
    )
    default: Optional[str] = Field(default=None, description="Factory default from the manual")
    grade: SettingGrade = Field(
        default="setting",
        description=(
            "How a rig depends on it (ARCHITECTURE.md §5): rig_critical = the rig only works if this is "
            "this value; safety = a wrong value damages gear or the signal; setting = dialled for the show. "
            "Omitted means setting, so a class that says nothing never nags."
        ),
    )
    affects: list[str] = Field(default_factory=list, description="What this setting changes in a setup")
    source: Literal["manual", "owner", "software", "unverified"] = Field(
        default="manual",
        description='Where the options/default came from - "manual" keeps guesses out of the class file.',
    )
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _validate_shape(self) -> "ConfigurableSetting":
        check_setting_shape(
            sid=self.id,
            kind=self.kind,
            options=self.options,
            minimum=self.minimum,
            maximum=self.maximum,
            step=self.step,
            off_allowed=self.off_allowed,
            auto_allowed=self.auto_allowed,
            default=self.default,
        )
        check_setting_grade(sid=self.id, grade=self.grade, kind=self.kind, affects=self.affects)
        if self.less_than is not None and self.kind != "int":
            raise ValueError(f"{self.id}: less_than is only meaningful for kind=int")
        if self.less_than == self.id:
            raise ValueError(f"{self.id}: less_than must reference another setting")
        return self


class PortSetting(FlexModel):
    """A setting schema instantiated once per port (see ARCHITECTURE.md §3).

    The case that forced it: TRS MIDI Type A/B is chosen per output jack, so the
    lane is the port and the option is declared once behind a `ports` filter.
    """

    id: str = Field(..., description='e.g. "trs_type"')
    label: Optional[str] = Field(
        default=None,
        description="Text printed on the panel for this per-port setting; used instead of the id in a sheet.",
    )
    ports: list[str] = Field(
        default_factory=list,
        description="Applicability filter: the Port ids this setting exists on. Empty = every declared port.",
    )
    kind: Literal["enum", "bool", "int", "channel"] = "enum"
    options: Optional[list[str]] = None
    minimum: Optional[int] = None
    maximum: Optional[int] = None
    step: Optional[int] = None
    off_allowed: bool = Field(default=False, description="Allow the literal OFF (kind=channel)")
    auto_allowed: bool = Field(default=False, description="Allow the literal AUTO (kind=channel)")
    unit: Optional[str] = None
    default: Optional[Scalar] = Field(default=None, description="Factory default, uniform across the filtered ports")
    grade: SettingGrade = Field(
        default="setting",
        description=(
            "How a rig depends on this per-port setting (ARCHITECTURE.md §5): rig_critical = the rig only "
            "works if this is this value; safety = a wrong value damages gear or the signal; setting = "
            "dialled for the show. Omitted means setting."
        ),
    )
    affects: list[str] = Field(default_factory=list)
    source: Literal["manual", "owner", "software", "unverified"] = "manual"
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _validate_shape(self) -> "PortSetting":
        check_setting_shape(
            sid=self.id,
            kind=self.kind,
            options=self.options,
            minimum=self.minimum,
            maximum=self.maximum,
            step=self.step,
            off_allowed=self.off_allowed,
            auto_allowed=self.auto_allowed,
            default=self.default,
        )
        check_setting_grade(sid=self.id, grade=self.grade, kind=self.kind, affects=self.affects)
        return self


PRICE_BASIS_VALUES = (
    "retail_current",      # what a shop charges for it new today
    "msrp_historical",     # the original store price, from a review or an archived page
    "used_sold",           # completed sales, the most reliable second-hand signal
    "used_asking",         # active used listings, global marketplaces
    "local_asking",        # active used listings on NL/BE classifieds or forums
    "open_box",            # B-stock / returned retail, never mixed into the used range
    "mixed",               # several bases combined; the ledger says which
)


class Economics(FlexModel):
    """Estimates for gear you do *not* own. A price actually paid belongs to the inventory unit.

    Every estimate carries its own provenance: `price_source` names the providers,
    `price_checked` the day they were fetched, `price_basis` what the number means
    (asking vs sold vs original list) and `price_sample` how many observations
    stand behind it. A number without provenance is reported as PRICE_UNSOURCED,
    an old one as PRICE_STALE - never silently trusted.
    """

    solves_problems: list[str] = Field(default_factory=list)
    price_tier: Optional[Literal["utility_under_100", "budget_100_300", "mid_300_800", "flagship_800_plus"]] = None
    market_status: Literal["in_production", "discontinued_used_only"] = "in_production"
    msrp_eur: Optional[int] = Field(
        default=None, ge=0, description="New price, only meaningful while the model is in production"
    )
    typical_used_range_eur: Optional[list[int]] = Field(
        default=None, description="Second-hand range [low, high]; the figure to use once a model is discontinued"
    )
    price_source: Optional[str] = Field(
        default=None,
        description='Where the estimate came from, e.g. "thomann+marktplaats" or "soundonsound:1996-03"',
    )
    price_checked: Optional[str] = Field(
        default=None,
        pattern=r"^\d{4}-\d{2}-\d{2}$",
        description="Day the estimate was fetched (YYYY-MM-DD), so a stale number is visible as stale",
    )
    price_basis: Optional[Literal[
        "retail_current",
        "msrp_historical",
        "used_sold",
        "used_asking",
        "local_asking",
        "open_box",
        "mixed",
    ]] = Field(default=None, description="What the number means: asking vs sold vs original list price")
    price_sample: Optional[int] = Field(
        default=None, ge=0, description="Observations behind the estimate; a thin sample is not a price"
    )


class PowerSpec(FlexModel):
    """Electrical power requirements and the supply philosophy of the unit.

    Use `source` to describe how the device is powered. Fill `dc_voltage_v`,
    `polarity` and `barrel_size_mm` when an external DC adapter with a barrel
    connector is involved; use `mains_voltage` for internal-PSU devices; use
    `battery` / `usb_bus_power` for portable or bus-powered units.
    """

    source: Literal["external_adapter", "internal_psu", "usb_bus", "batteries", "multiple"]
    dc_voltage_v: Optional[float] = None
    dc_current_ma: Optional[int] = None
    polarity: Optional[Literal["center_positive", "center_negative"]] = None
    barrel_size_mm: Optional[str] = Field(default=None, description='e.g. "5.5 x 2.5"')
    mains_voltage: Optional[str] = Field(default=None, description='e.g. "230 V AC" or "100-240 V AC"')
    included_psu: Optional[str] = Field(default=None, description='e.g. "Elektron PSU-3c (12 V DC / 2 A)"')
    battery: Optional[str] = Field(default=None, description='e.g. "4 x AA (alkaline / lithium / NiMH)"')
    usb_bus_power: Optional[bool] = None
    consumption_w: Optional[str] = Field(default=None, description='e.g. "7 W typical" or "2-4 W"')
    notes: Optional[str] = None


class RoutingCapability(FlexModel):
    """How a device's internal signal paths are configured. A capability, never a preset."""

    model: Literal["fixed", "normalled", "programmable"]
    endpoints: list[str] = Field(
        default_factory=list,
        description="Port ids that can be a source or destination of an internal route",
    )
    layers: list[str] = Field(
        default_factory=list,
        description='Programmable layers exposed by the vendor app, e.g. ["router", "mapper", "filter"]',
    )
    presets: Optional[int] = Field(default=None, description="Number of stored presets, when the hardware has them")
    mapper_slots: Optional[int] = None
    source: Literal["manual", "owner", "software", "unverified"] = "manual"
    notes: Optional[str] = None


class ClassNotes(FlexModel):
    """What a class has to say in words: its scope, what bites, and what it will not claim.

    Three slots because a reader meets them in three different places: `summary` heads the
    machine card, `cautions` is the build sheet's *fix first*, `limitations` its *legal,
    deliberate*. Lists, not folded paragraphs - a list diffs one entry per line while a
    paragraph rewrites wholesale.

    `extra="forbid"` on purpose. Every other block tolerates an unknown key so a forward
    addition cannot break a reader, but a misspelled slot here would swallow an owner's
    warning without a word, and silence is the one thing a caution may never be.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    summary: Optional[str] = Field(
        default=None,
        description=(
            "What this class covers and where it came from: one or two sentences plus the manual "
            "it was read from (`manuals/<device_id>.md`). Heads the machine card."
        ),
    )
    cautions: list[str] = Field(
        default_factory=list,
        description=(
            "Facts that bite: a TRS MIDI Type B adapter, a jack that is not what it looks like, a "
            "menu state that silences something. The sheet prints these under *fix first*."
        ),
    )
    limitations: list[str] = Field(
        default_factory=list,
        description=(
            "What the class deliberately does not claim - a count the manual never prints, a "
            "polarity nobody measured, content that belongs to a project rather than the machine. "
            "The sheet prints these under *legal, deliberate*."
        ),
    )


class DeviceDefinition(FlexModel):
    schema_version: str = "1.0"
    identity: Identity
    ports: list[Port] = Field(default_factory=list)
    internal_routing: Optional[list[InternalRoute]] = None
    routing: Optional[RoutingCapability] = None
    power: Optional[PowerSpec] = None
    capabilities: Optional[Capabilities] = None
    control_surface: Optional[ControlSurface] = None
    midi_and_sync: Optional[MidiAndSync] = None
    channel_model: Optional[Literal["per_part", "auto_plus_per_part", "single_part", "key_split"]] = None
    parts: list[Part] = Field(default_factory=list)
    part_settings: list[PartSetting] = Field(default_factory=list)
    port_settings: list[PortSetting] = Field(default_factory=list)
    configurable_settings: list[ConfigurableSetting] = Field(default_factory=list)
    notes: Optional[ClassNotes] = Field(
        default=None,
        description=(
            "The class in words, in three slots a sheet can print: summary, cautions, limitations. "
            "Omitted when there is nothing to say. Replaces `quirks_and_gotchas`, which nothing read."
        ),
    )
    economics: Optional[Economics] = None

    @model_validator(mode="before")
    @classmethod
    def _quirks_are_retired(cls, data: Any) -> Any:
        """Refuse the retired field by name, so a migration never happens silently.

        `quirks_and_gotchas` held 291 entries that reached no reader. Keeping it as an
        tolerated extra key would leave a class that *looks* documented and prints nothing,
        so the old name is an error that says where each entry belongs.
        """
        if isinstance(data, dict) and "quirks_and_gotchas" in data:
            raise ValueError(
                "quirks_and_gotchas is retired: an entry is either a caution (something that bites - "
                "notes.cautions) or a limitation (something deliberately not claimed - "
                "notes.limitations). Move the entries, then delete the key."
            )
        return data

    @model_validator(mode="after")
    def _unique_setting_ids(self) -> "DeviceDefinition":
        ids = [s.id for s in self.configurable_settings]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate configurable_settings ids: {dupes}")

        part_ids = [p.id for p in self.parts]
        part_dupes = sorted({i for i in part_ids if part_ids.count(i) > 1})
        if part_dupes:
            raise ValueError(f"duplicate part ids: {part_dupes}")

        setting_ids = [s.id for s in self.part_settings]
        setting_dupes = sorted({i for i in setting_ids if setting_ids.count(i) > 1})
        if setting_dupes:
            raise ValueError(f"duplicate part_settings ids: {setting_dupes}")

        unknown_parts = sorted({k for s in self.part_settings for k in s.defaults} - set(part_ids))
        if unknown_parts:
            raise ValueError(f"part_settings.defaults reference unknown part ids: {unknown_parts}")

        unknown_filter_parts = sorted({pid for s in self.part_settings for pid in s.parts} - set(part_ids))
        if unknown_filter_parts:
            raise ValueError(f"part_settings.parts reference unknown part ids: {unknown_filter_parts}")

        port_ids = [p.id for p in self.ports]
        port_dupes = sorted({i for i in port_ids if port_ids.count(i) > 1})
        if port_dupes:
            raise ValueError(f"duplicate port ids: {port_dupes}")

        port_setting_ids = [s.id for s in self.port_settings]
        port_setting_dupes = sorted({i for i in port_setting_ids if port_setting_ids.count(i) > 1})
        if port_setting_dupes:
            raise ValueError(f"duplicate port_settings ids: {port_setting_dupes}")

        unknown_filter_ports = sorted({pid for s in self.port_settings for pid in s.ports} - set(port_ids))
        if unknown_filter_ports:
            raise ValueError(f"port_settings.ports reference unknown port ids: {unknown_filter_ports}")

        shared_lanes = sorted(set(part_ids) & set(port_ids))
        if shared_lanes:
            raise ValueError(
                f"part and port ids overlap: {shared_lanes} - '<lane>.<setting>' in a setup would be ambiguous"
            )

        shared_settings = sorted(set(setting_ids) & set(port_setting_ids))
        if shared_settings:
            raise ValueError(
                f"part_settings and port_settings share ids: {shared_settings} - "
                "'<lane>.<setting>' in a setup would be ambiguous"
            )

        by_id = {s.id: s for s in self.configurable_settings}
        for setting in self.configurable_settings:
            if setting.less_than is None:
                continue
            target = by_id.get(setting.less_than)
            if target is None:
                raise ValueError(f"{setting.id}: less_than references unknown setting {setting.less_than!r}")
            if setting.kind != "int" or target.kind != "int":
                raise ValueError(f"{setting.id}: less_than needs two kind=int settings")
            if setting.minimum is None or target.maximum is None or setting.minimum >= target.maximum:
                raise ValueError(
                    f"{setting.id}: no value can stay below {target.id} "
                    f"(need {setting.id}.minimum < {target.id}.maximum)"
                )
            if setting.default is not None and target.default is not None:
                if int(setting.default) >= int(target.default):
                    raise ValueError(
                        f"{setting.id}: documented defaults {setting.default!r} / "
                        f"{setting.less_than}={target.default!r} violate less_than"
                    )

        port_ids = {port.id for port in self.ports}
        for port in self.ports:
            if port.pair_with is None:
                continue
            if port.pair_with == port.id:
                raise ValueError(f"port {port.id}: pair_with must reference another port")
            if port.pair_with not in port_ids:
                raise ValueError(f"port {port.id}: pair_with references unknown port {port.pair_with!r}")
            partner = next(other for other in self.ports if other.id == port.pair_with)
            if partner.pair_with != port.id:
                raise ValueError(f"ports {port.id}/{partner.id}: pair_with must be symmetric")

        if self.routing is not None:
            unknown_routing = sorted(set(self.routing.endpoints) - {port.id for port in self.ports})
            if unknown_routing:
                raise ValueError(f"routing.endpoints reference unknown port ids: {unknown_routing}")

        if self.channel_model is not None and not self.parts:
            raise ValueError("channel_model is set but no parts are declared")
        return self


class InventoryUnit(FlexModel):
    """A machine that exists for this studio (owned or planned). Holds no configuration."""

    unit_id: str = Field(..., description='Unique, stable, human-readable: e.g. "cycles_1"')
    device_id: str = Field(..., description="References devices/<device_id>.yaml")
    owned: bool = Field(default=False, description="False = acquisition candidate; still usable in setups")
    label: Optional[str] = None
    firmware: Optional[str] = None
    availability: Optional[Literal["present", "loaned", "broken", "other_location"]] = None
    price_paid_eur: Optional[int] = Field(
        default=None, ge=0, description="What this machine cost, once it is owned. Estimates belong to the class."
    )
    price_extra_eur: Optional[int] = Field(
        default=None,
        ge=0,
        description="Repairs, upgrades or other money spent on this unit after purchase (the sheet's Extra column).",
    )
    price_paid_date: Optional[str] = Field(
        default=None,
        pattern=r"^\d{4}(-\d{2}-\d{2})?$",
        description="Purchase date as YYYY-MM-DD, or YYYY when the owner only recorded a year.",
    )
    notes: Optional[str] = None


class OwnedCable(FlexModel):
    """A cable the studio actually owns. Prices are the cablebox's job; this is existence."""

    unit_id: str = Field(..., description='Unique, stable: e.g. "ts_60_01" or "ts_60_sssnake_set"')
    cable_id: str = Field(
        ...,
        description="A class id in cablebox.yaml (e.g. 'ts_1_4'), never the display name - ids are the stable key.",
    )
    length_cm: int = Field(..., ge=30, le=3000, description="How long this physical cable is; exact match when pricing.")
    qty: int = Field(
        default=1, ge=1, description="How many identical cables; rows with the same cable_id + length_cm sum."
    )
    condition: Optional[Literal["new", "good", "worn", "broken"]] = Field(
        default=None, description="Own vocabulary, not a gear spec: what to grab first, and what to skip."
    )
    price_paid_eur: Optional[float] = Field(
        default=None, ge=0, description="What the bundle cost. Informational - the sheet never sums it."
    )
    price_paid_date: Optional[str] = Field(
        default=None, pattern=r"^\d{4}(-\d{2}-\d{2})?$", description="YYYY-MM-DD, or YYYY when only the year is known."
    )
    notes: Optional[str] = None


class Inventory(FlexModel):
    """Layer 2: the gear pool. Units exist here; setups decide how they are configured."""

    schema_version: str = "1.0"
    active_setup: Optional[str] = Field(
        default=None, description="setup_id the hardware currently carries (the only 'current state')"
    )
    units: list[InventoryUnit] = Field(default_factory=list)
    cables: list[OwnedCable] = Field(
        default_factory=list,
        description="Cables the studio owns. The cablebox prices a type + length; this says how many exist.",
    )

    @model_validator(mode="after")
    def _unique_units(self) -> "Inventory":
        ids = [u.unit_id for u in self.units] + [c.unit_id for c in self.cables]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate unit_ids: {dupes}")
        return self


class GlobalClock(FlexModel):
    master: Optional[str] = Field(default=None, description='unit_id, or "external" for a free-running master')
    bpm: Optional[float] = Field(default=None, gt=0)
    transport: Literal["start_stop", "continuous", "none"] = "start_stop"
    notes: Optional[str] = None


class SetupRoutingLink(FlexModel):
    """One internal route this rig requires on a programmable router. Ports only - channels belong to filters."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_port: str = Field(..., alias="from", description="Port id on the same unit")
    to_port: str = Field(..., alias="to", description="Port id on the same unit")
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _validate_link(self) -> "SetupRoutingLink":
        if self.from_port == self.to_port:
            raise ValueError("a routing link needs two different ports")
        return self


class SetupPortFilter(FlexModel):
    """Channel / message filtering this rig requires on one port of a programmable device."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    port: str = Field(..., description="Port id on the same unit")
    channels: list[int] = Field(
        default_factory=list, description="MIDI channels this filter applies to; empty = every channel"
    )
    messages: list[str] = Field(
        default_factory=list, description='Message classes, as the vendor app names them; empty = every message'
    )
    enabled: bool = Field(default=True, description="False = configured but switched off")
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _validate_filter(self) -> "SetupPortFilter":
        for channel in self.channels:
            if not 1 <= channel <= 16:
                raise ValueError(f"filter channel {channel} is outside 1..16")
        return self


class ControlAssignment(FlexModel):
    """One physical control mapped to a MIDI message for this rig (knob box, controller)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    bank: int = Field(..., ge=1, description="Bank/layer number on the controller")
    knob: int = Field(..., ge=1, description="Control number within the bank")
    channel: int = Field(..., ge=1, le=16, description="MIDI channel the control sends on")
    cc: int = Field(..., ge=0, le=127, description="Control change number")
    range: Optional[list[int]] = Field(default=None, description="[min, max] value range, when the controller states it")
    label: Optional[str] = Field(default=None, description="Human name written in the controller config")

    @model_validator(mode="after")
    def _validate_range(self) -> "ControlAssignment":
        if self.range is None:
            return self
        if len(self.range) != 2 or not (0 <= self.range[0] <= self.range[1] <= 127):
            raise ValueError(f"bank {self.bank} knob {self.knob}: range must be [min, max] inside 0..127")
        return self


class SetupParticipant(FlexModel):
    """One unit inside a setup, with only the settings this rig constrains."""

    unit_id: str
    role: Optional[str] = Field(default=None, description='e.g. "drums", "clock_master", "monitor"')
    settings: dict[str, Scalar] = Field(
        default_factory=dict, description='Dotted keys (out_pol, t2.in_channel) resolved before class defaults'
    )
    port_labels: dict[str, str] = Field(
        default_factory=dict,
        description='Port id -> the label configured on the unit for this rig (e.g. din_in_1: "Octatrack")',
    )
    routing_preset: Optional[int] = Field(
        default=None, description="Preset number this rig uses, when the device stores presets"
    )
    routing: list[SetupRoutingLink] = Field(
        default_factory=list, description="Internal routes this rig requires; only for programmable routing"
    )
    controls: list[ControlAssignment] = Field(
        default_factory=list, description="Physical controls mapped for this rig (knob boxes, controllers)"
    )
    filters: list[SetupPortFilter] = Field(
        default_factory=list, description="Port filters this rig requires; only for programmable routing"
    )
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _validate_controls(self) -> "SetupParticipant":
        _unique_controls(self)
        return self


class SetupConnection(FlexModel):
    id: str
    signal: Literal["audio", "midi", "cv", "gate", "clock", "usb_data", "adat", "spdif", "network", "power"]
    from_endpoint: str = Field(..., alias="from", description='"<unit_id>.<port_id>"')
    to_endpoint: str = Field(..., alias="to", description='"<unit_id>.<port_id>"')
    cable: Optional[str] = Field(default=None, description='e.g. "3.5 mm TRS Type A -> 5-pin DIN adapter"')
    length_cm: Optional[int] = Field(
        default=None,
        ge=10,
        le=3000,
        description="Cable length in cm, separate from the type. The cablebox prices a line by type + length.",
    )
    gain_staging: Optional[str] = None
    channel_map: Optional[dict[str, int]] = Field(default=None, description="Source channel -> destination channel")
    notes: Optional[str] = None


def _unique_controls(participant: "SetupParticipant") -> None:
    seen = [(control.bank, control.knob) for control in participant.controls]
    dupes = sorted({key for key in seen if seen.count(key) > 1})
    if dupes:
        raise ValueError(f"{participant.unit_id}: duplicate control assignments {dupes}")


class CableQuote(FlexModel):
    """Provenance for one cable price. The price itself stays in `SetupCosts.cables`."""

    source: Optional[str] = Field(default=None, description='e.g. "thomann" or "marktplaats"')
    checked: Optional[str] = Field(
        default=None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="Day the price was fetched (YYYY-MM-DD)"
    )
    basis: Optional[Literal["retail_current", "local_asking", "used_asking", "open_box"]] = None
    sample: Optional[int] = Field(default=None, ge=0)


class SetupCosts(FlexModel):
    """What the rig's cables and accessories cost. Devices are priced on their unit or class."""

    currency: str = Field(default="EUR", description="ISO code or symbol; printed as-is")
    cables: dict[str, float] = Field(
        default_factory=dict,
        description='Unit price per cable string used in `connections`, e.g. {"TRS 1/4": 6}. Matching ignores case and spaces.',
    )
    cable_quotes: dict[str, CableQuote] = Field(
        default_factory=dict,
        description="Provenance per cable string, keyed exactly like `cables`; a price without an entry is unsourced.",
    )


class SetupConfiguration(FlexModel):
    """Layer 3: one concrete rig. Configuration lives on the participants, per setup."""

    schema_version: str = "1.0"
    setup_id: str
    name: str
    summary: Optional[str] = Field(
        default=None,
        description="Free-text header line for the build sheet (what the rig is for); derived data is never duplicated here.",
    )
    mode: Optional[Literal["dawless", "hybrid", "daw_centric"]] = Field(
        default=None, description="null when the rig's relationship to a computer is not stated"
    )
    timebase: Optional[GlobalClock] = None
    costs: Optional[SetupCosts] = Field(
        default=None, description="Cable and accessory prices for this rig; device prices live on the unit or class."
    )
    participants: list[SetupParticipant] = Field(default_factory=list)
    connections: list[SetupConnection] = Field(default_factory=list)
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _integrity(self) -> "SetupConfiguration":
        # A rig may be empty: a new rig is a canvas to build in (ROADMAP phase 4). That a *write*
        # may never empty a rig which had machines is `setupfile.write`'s guard, because the risk
        # lives in the edit, not in the file.

        unit_ids = [p.unit_id for p in self.participants]
        dupes = sorted({i for i in unit_ids if unit_ids.count(i) > 1})
        if dupes:
            raise ValueError(f"{self.setup_id}: duplicate participants: {dupes}")

        conn_ids = [c.id for c in self.connections]
        conn_dupes = sorted({i for i in conn_ids if conn_ids.count(i) > 1})
        if conn_dupes:
            raise ValueError(f"{self.setup_id}: duplicate connection ids: {conn_dupes}")

        known = set(unit_ids)
        for conn in self.connections:
            for side, endpoint in (("from", conn.from_endpoint), ("to", conn.to_endpoint)):
                unit, _, port = endpoint.partition(".")
                if not unit or not port or "." in port:
                    raise ValueError(f"{self.setup_id}: connection {conn.id} {side} endpoint {endpoint!r} must be '<unit_id>.<port_id>'")
                if unit not in known:
                    raise ValueError(f"{self.setup_id}: connection {conn.id} {side} references unit {unit!r}, which is not a participant")

        if self.timebase and self.timebase.master:
            master = self.timebase.master
            if master != "external" and master not in known:
                raise ValueError(f"{self.setup_id}: timebase.master {master!r} is not a participant (or 'external')")
        return self

class NodePosition(FlexModel):
    """Where the canvas draws one machine. Presentation, never rig data."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    x: float = Field(..., ge=-100000, le=100000, description="Canvas x in pixels")
    y: float = Field(..., ge=-100000, le=100000, description="Canvas y in pixels")


class SetupLayout(FlexModel):
    """`setups/<setup_id>.layout.yaml` - where one rig's machines sit on the canvas.

    Beside the setup, never inside it: a position is presentation, and rewriting a
    hand-curated rig file to move a box would churn it. `graph.py` is the only reader;
    `validation.py`, `runbook.py` and the MCP tools never see this file.
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    schema_version: str = "1.0"
    setup_id: str = Field(..., description="The rig these positions belong to")
    positions: dict[str, NodePosition] = Field(
        default_factory=dict,
        description="unit_id -> position. An id the rig does not have is ignored by the canvas.",
    )
    device_colors: dict[str, Tone] = Field(
        default_factory=dict,
        description="unit_id -> colour token. Presentation only; a finding's severity still wins.",
    )
    cable_colors: dict[str, Tone] = Field(
        default_factory=dict,
        description="connection id -> colour token. Presentation only; an error cable keeps its severity.",
    )

    @field_validator("positions", "device_colors")
    @classmethod
    def _unit_keys(cls, value: dict[str, object]) -> dict[str, object]:
        """Keys are unit ids: a dotted key is a port, which has no position or colour of its own."""
        for key in value:
            if not key.strip() or "." in key:
                raise ValueError(f"positions and device colours are keyed by unit_id, not {key!r}")
        return value

    @field_validator("cable_colors")
    @classmethod
    def _cable_keys(cls, value: dict[str, Tone]) -> dict[str, Tone]:
        for key in value:
            if not key.strip():
                raise ValueError("cable colours are keyed by connection id")
        return value


# ------------------------------------------------------------------ the cablebox


def _cable_key(text: str) -> str:
    """Cable names match ignoring case and spacing, exactly like the runbook's BOM."""
    return " ".join(text.lower().split())


class CableOffer(FlexModel):
    """One product at one length: what the source charges, and where that was read."""

    length_cm: int = Field(..., ge=30, le=3000, description="Catalogue floor is 30 cm (owner policy).")
    price_eur: float = Field(..., gt=0, description="Price of ONE pack as listed by the source.")
    pack_size: int = Field(
        default=1, ge=1, description="Cables per pack; the sheet prices a line at price_eur / pack_size."
    )
    product: Optional[str] = Field(default=None, description="Product name exactly as the source prints it.")
    url: Optional[str] = Field(default=None, description="The page the price was read from.")
    source: str = Field(default="thomann", description='Where the price came from, e.g. "thomann".')
    checked: Optional[str] = Field(
        default=None, pattern=r"^\d{4}-\d{2}-\d{2}$", description="Day the price was fetched (YYYY-MM-DD)."
    )
    bax_price_eur: Optional[float] = Field(
        default=None, gt=0, description="A cheaper BAX price for the same length, when one is known."
    )
    notes: Optional[str] = None


class CableClass(FlexModel):
    """A cable *type*: ends, a name a setup may use, and one offer per length sold."""

    id: str
    name: str = Field(..., description="Text used in a setup's `cable` field and printed on the sheet.")
    description: Optional[str] = None
    signal: Literal["audio", "midi", "cv", "gate", "clock", "usb_data", "adat", "spdif", "network", "power"]
    connector_a: Literal[
        "ts_1_4", "trs_1_4", "xlr", "combo_xlr_trs", "din_5",
        "trs_3_5_midi_a", "trs_3_5_midi_b", "ts_3_5", "trs_3_5",
        "usb_b", "usb_c", "usb_a", "toslink", "rj45",
        "barrel_dc", "iec_c14", "rca"
    ]
    connector_b: Literal[
        "ts_1_4", "trs_1_4", "xlr", "combo_xlr_trs", "din_5",
        "trs_3_5_midi_a", "trs_3_5_midi_b", "ts_3_5", "trs_3_5",
        "usb_b", "usb_c", "usb_a", "toslink", "rj45",
        "barrel_dc", "iec_c14", "rca"
    ]
    connector_b_count: int = Field(
        default=1, ge=1, description="2 for an insert cable: TRS on one end, 2x TS on the split ends."
    )
    midi_trs_type: Optional[Literal["A", "B"]] = Field(
        default=None, description="The TRS MIDI wiring class, where the cable implements one."
    )
    balanced: Optional[bool] = Field(default=None, description="A spec when the source states it, otherwise null.")
    default: bool = Field(
        default=False, description="True for the cable a rig uses when it names no type (TS 1/4)."
    )
    notes: Optional[str] = None
    offers: list[CableOffer] = Field(default_factory=list)

    @model_validator(mode="after")
    def _offers_are_addressable(self) -> "CableClass":
        if not self.offers:
            raise ValueError(f"{self.id}: a cable class needs at least one priced length")
        lengths = [offer.length_cm for offer in self.offers]
        dupes = sorted({length for length in lengths if lengths.count(length) > 1})
        if dupes:
            raise ValueError(f"{self.id}: more than one offer at {dupes} cm")
        return self


class Cablebox(FlexModel):
    """The catalogue of cable classes: a repository of what a cable costs, never an inventory."""

    schema_version: str = "1.0"
    currency: str = "EUR"
    classes: list[CableClass] = Field(default_factory=list)

    @model_validator(mode="after")
    def _integrity(self) -> "Cablebox":
        ids = [item.id for item in self.classes]
        names = [_cable_key(item.name) for item in self.classes]
        for label, values in (("id", ids), ("name", names)):
            dupes = sorted({value for value in values if values.count(value) > 1})
            if dupes:
                raise ValueError(f"cablebox: duplicate class {label} {dupes}")
        defaults = [item.id for item in self.classes if item.default]
        if len(defaults) > 1:
            raise ValueError(f"cablebox: only one class may be the default, not {defaults}")
        return self




def _write_schema(model: type[BaseModel], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(model.model_json_schema(by_alias=True), indent=2),
        encoding="utf-8",
    )
    return output_path


SCHEMA_DIR = Path("schemas")


def export_json_schema(output_path: Path = SCHEMA_DIR / "device.schema.json") -> None:
    """Back-compat helper: writes the device-class schema only."""
    _write_schema(DeviceDefinition, output_path)


def export_schemas(directory: Path = SCHEMA_DIR) -> list[Path]:
    """Writes every schema so editors can validate each YAML.

    Three layers, the cablebox, and the canvas layout (presentation, not a layer).
    """
    return [
        _write_schema(DeviceDefinition, directory / "device.schema.json"),
        _write_schema(Inventory, directory / "inventory.schema.json"),
        _write_schema(SetupConfiguration, directory / "setup.schema.json"),
        _write_schema(SetupLayout, directory / "setup_layout.schema.json"),
        _write_schema(Cablebox, directory / "cablebox.schema.json"),
    ]


if __name__ == "__main__":
    for written in export_schemas():
        print(f"Generated {written}")