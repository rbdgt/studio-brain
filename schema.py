import json
from pathlib import Path
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

# Shared option lists (used by both Pydantic validation and Streamlit dropdowns)
CATEGORIES = [
    "synthesizer", "analog", "digital", "hybrid", "polyphonic", "monophonic",
    "drum_machine", "sampler", "groovebox", "fx", "reverb", "delay",
    "dynamics", "patchbay", "mixer", "interface", "midi_router", "sequencer", "computer",
    "midi_controller"
]
PORT_DIRS = ["in", "out", "bidir", "passive_thru"]
SIGNAL_TYPES = ["audio", "midi", "cv", "gate", "clock", "usb_data", "adat", "spdif", "network", "power"]
CONNECTOR_TYPES = [
    "ts_1_4", "trs_1_4", "xlr", "combo_xlr_trs", "din_5",
    "trs_3_5_midi_a", "trs_3_5_midi_b", "ts_3_5", "trs_3_5",
    "usb_b", "usb_c", "usb_a", "toslink", "rj45",
    "barrel_dc", "iec_c14"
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

class FlexModel(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Identity(FlexModel):
    manufacturer: str
    model: str
    category: list[str] = Field(default_factory=list)
    manual_ref: Optional[str] = None


class Port(FlexModel):
    id: str = Field(..., description="Unique snake_case ID, e.g., audio_out_l")
    label: str = Field(..., description="Exact text printed on hardware chassis")
    dir: Literal["in", "out", "bidir", "passive_thru"]
    signal: Literal["audio", "midi", "cv", "gate", "clock", "usb_data", "adat", "spdif", "network", "power"]
    connector: Literal[
        "ts_1_4", "trs_1_4", "xlr", "combo_xlr_trs", "din_5",
        "trs_3_5_midi_a", "trs_3_5_midi_b", "ts_3_5", "trs_3_5",
        "usb_b", "usb_c", "usb_a", "toslink", "rj45",
        "barrel_dc", "iec_c14"
    ]
    level: Optional[Literal[
        "+4dBu", "-10dBV", "hi_z", "mic", "eurorack_10vpp", "midi_current_loop", "digital",
        "+6dBu", "+9.5dBu", "+10dBu", "+15dBu", "+17dBu", "cv_0_5v"
    ]] = None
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

class ConfigurableSetting(FlexModel):
    """A hardware/menu option on the device class whose active value belongs in studio_state.yaml."""

    id: str = Field(..., description="Unique snake_case key, e.g., output_polarity")
    menu_path: Optional[str] = Field(default=None, description='e.g., "CONFIG > AUDIO > POLARITY"')
    kind: Literal["enum", "bool", "int"] = "enum"
    options: Optional[list[str]] = Field(default=None, description='Discrete states for kind=enum, e.g., ["STD", "INV"]')
    minimum: Optional[int] = Field(default=None, description="Lowest allowed value for kind=int")
    maximum: Optional[int] = Field(default=None, description="Highest allowed value for kind=int")
    step: Optional[int] = Field(default=None, description="Increment for kind=int, if the device steps")
    unit: Optional[str] = Field(default=None, description='e.g., "channel", "cents", "quarter notes"')
    default: Optional[str] = Field(default=None, description="Factory default from the manual")
    affects: list[str] = Field(default_factory=list, description="What this setting changes in a setup")
    source: Literal["manual", "owner", "unverified"] = Field(
        default="manual",
        description='Where the options/default came from - "manual" keeps guesses out of the class file.',
    )
    notes: Optional[str] = None

    @model_validator(mode="after")
    def _validate_shape(self) -> "ConfigurableSetting":
        if self.kind == "enum":
            if not self.options:
                raise ValueError(f"{self.id}: kind=enum needs a non-empty 'options' list")
            if self.default is not None and self.default not in self.options:
                raise ValueError(f"{self.id}: default {self.default!r} is not in options {self.options}")
        elif self.kind == "bool":
            if self.options and set(self.options) - {"on", "off"}:
                raise ValueError(f"{self.id}: kind=bool options must be 'on'/'off' only")
            if self.default is not None and self.default not in ("on", "off"):
                raise ValueError(f"{self.id}: kind=bool default must be 'on' or 'off'")
        elif self.kind == "int":
            if self.minimum is None or self.maximum is None:
                raise ValueError(f"{self.id}: kind=int needs 'minimum' and 'maximum'")
            if self.minimum > self.maximum:
                raise ValueError(f"{self.id}: minimum {self.minimum} exceeds maximum {self.maximum}")
            if self.step is not None and self.step <= 0:
                raise ValueError(f"{self.id}: step must be a positive integer")
            if self.default is not None:
                try:
                    value = int(self.default)
                except ValueError as exc:
                    raise ValueError(f"{self.id}: kind=int default must be an integer string") from exc
                if not (self.minimum <= value <= self.maximum):
                    raise ValueError(f"{self.id}: default {value} outside {self.minimum}..{self.maximum}")
        return self


class Economics(FlexModel):
    solves_problems: list[str] = Field(default_factory=list)
    price_tier: Optional[Literal["utility_under_100", "budget_100_300", "mid_300_800", "flagship_800_plus"]] = None
    market_status: Literal["in_production", "discontinued_used_only"] = "in_production"
    typical_used_range_eur: Optional[list[int]] = None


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


class DeviceDefinition(FlexModel):
    schema_version: str = "1.0"
    identity: Identity
    ports: list[Port] = Field(default_factory=list)
    internal_routing: Optional[list[InternalRoute]] = None
    power: Optional[PowerSpec] = None
    capabilities: Optional[Capabilities] = None
    control_surface: Optional[ControlSurface] = None
    midi_and_sync: Optional[MidiAndSync] = None
    configurable_settings: list[ConfigurableSetting] = Field(default_factory=list)
    quirks_and_gotchas: list[str] = Field(default_factory=list)
    economics: Optional[Economics] = None

    @model_validator(mode="after")
    def _unique_setting_ids(self) -> "DeviceDefinition":
        ids = [s.id for s in self.configurable_settings]
        dupes = sorted({i for i in ids if ids.count(i) > 1})
        if dupes:
            raise ValueError(f"duplicate configurable_settings ids: {dupes}")
        return self


def export_json_schema(output_path: Path = Path("device.schema.json")) -> None:
    output_path.write_text(
        json.dumps(DeviceDefinition.model_json_schema(), indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    export_json_schema()
    print("Generated device.schema.json")