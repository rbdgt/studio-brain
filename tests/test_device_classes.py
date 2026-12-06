"""Layer-1 hygiene: every real class plus the option lists that drive validation.

`schema.py` keeps a shared list **and** a mirrored `Literal` for each enum; a
list edited without its Literal (or vice versa) silently desynchronises the
validator from the GUI dropdowns. These tests make that impossible to miss.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import Literal, get_args, get_origin

import yaml
from pydantic import ValidationError

from schema import (
    AVAILABILITIES,
    CATEGORIES,
    CHANNEL_MODELS,
    CONNECTOR_TYPES,
    DISPLAY_TYPES,
    MARKET_STATUSES,
    MIDI_THRU_MODES,
    PARADIGMS,
    PART_KINDS,
    PORT_DIRS,
    PRICE_TIERS,
    ROUTING_BEHAVIORS,
    SETTING_KINDS,
    SIGNAL_LEVELS,
    SIGNAL_TYPES,
    ConfigurableSetting,
    ControlSurface,
    DeviceDefinition,
    Economics,
    InternalRoute,
    Inventory,
    InventoryUnit,
    MidiAndSync,
    Part,
    PartSetting,
    Port,
    SetupConfiguration,
)
from validation import is_setup_file

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_COMMENT = "# yaml-language-server: $schema=../schemas/device.schema.json"
MANUAL_HEADINGS = [f"## {n}." for n in range(1, 8)]

# (exported list name, model, field, values) - the pairs that must stay identical.
MIRRORS = [
    ("PORT_DIRS", Port, "dir", PORT_DIRS),
    ("SIGNAL_TYPES", Port, "signal", SIGNAL_TYPES),
    ("CONNECTOR_TYPES", Port, "connector", CONNECTOR_TYPES),
    ("SIGNAL_LEVELS", Port, "level", SIGNAL_LEVELS),
    ("ROUTING_BEHAVIORS", InternalRoute, "behavior", ROUTING_BEHAVIORS),
    ("PARADIGMS", ControlSurface, "paradigm", PARADIGMS),
    ("DISPLAY_TYPES", ControlSurface, "display", DISPLAY_TYPES),
    ("MIDI_THRU_MODES", MidiAndSync, "midi_thru_mode", MIDI_THRU_MODES),
    ("PRICE_TIERS", Economics, "price_tier", PRICE_TIERS),
    ("MARKET_STATUSES", Economics, "market_status", MARKET_STATUSES),
    ("PART_KINDS", Part, "kind", PART_KINDS),
    ("SETTING_KINDS", PartSetting, "kind", SETTING_KINDS),
    ("SETTING_KINDS", ConfigurableSetting, "kind", SETTING_KINDS),
    ("AVAILABILITIES", InventoryUnit, "availability", AVAILABILITIES),
    ("CHANNEL_MODELS", DeviceDefinition, "channel_model", CHANNEL_MODELS),
]

ALL_LISTS = {
    "CATEGORIES": CATEGORIES,
    "PORT_DIRS": PORT_DIRS,
    "SIGNAL_TYPES": SIGNAL_TYPES,
    "CONNECTOR_TYPES": CONNECTOR_TYPES,
    "SIGNAL_LEVELS": SIGNAL_LEVELS,
    "ROUTING_BEHAVIORS": ROUTING_BEHAVIORS,
    "PARADIGMS": PARADIGMS,
    "DISPLAY_TYPES": DISPLAY_TYPES,
    "MIDI_THRU_MODES": MIDI_THRU_MODES,
    "PRICE_TIERS": PRICE_TIERS,
    "MARKET_STATUSES": MARKET_STATUSES,
    "PART_KINDS": PART_KINDS,
    "SETTING_KINDS": SETTING_KINDS,
    "AVAILABILITIES": AVAILABILITIES,
    "CHANNEL_MODELS": CHANNEL_MODELS,
}


def _literal_values(annotation) -> set:
    """Every value of a (possibly Optional) Literal annotation."""
    values: list = []
    stack = [annotation]
    while stack:
        candidate = stack.pop()
        if get_origin(candidate) is Literal:
            values.extend(get_args(candidate))
        else:
            stack.extend(get_args(candidate))
    return set(values)


def device_files() -> list[Path]:
    return sorted(
        path for path in (ROOT / "devices").glob("*.yaml") if not path.stem.startswith("_")
    )


def load_raw(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


class OptionListTests(unittest.TestCase):
    def test_every_list_is_non_empty_and_free_of_duplicates(self):
        for name, values in ALL_LISTS.items():
            with self.subTest(list=name):
                self.assertTrue(values, f"{name} is empty")
                self.assertEqual(len(values), len(set(values)), f"{name} has duplicates")

    def test_every_list_matches_its_mirrored_literal(self):
        for name, model, field, values in MIRRORS:
            with self.subTest(list=name, model=model.__name__, field=field):
                annotation = model.model_fields[field].annotation
                self.assertEqual(
                    _literal_values(annotation),
                    set(values),
                    f"{name} and {model.__name__}.{field} disagree - edit both",
                )


class RealClassTests(unittest.TestCase):
    def test_every_class_validates(self):
        files = device_files()
        self.assertTrue(files, "no device classes found")
        for path in files:
            with self.subTest(device=path.stem):
                DeviceDefinition.model_validate(load_raw(path))

    def test_line_1_is_the_schema_comment(self):
        for path in device_files():
            with self.subTest(device=path.stem):
                first = path.read_text(encoding="utf-8").splitlines()[0].strip()
                self.assertEqual(first, SCHEMA_COMMENT)

    def test_port_ids_are_unique(self):
        for path in device_files():
            with self.subTest(device=path.stem):
                ids = [port["id"] for port in load_raw(path).get("ports") or []]
                self.assertEqual(len(ids), len(set(ids)), f"duplicate port ids in {path.name}")

    def test_manual_ref_resolves_to_a_normalized_manual(self):
        for path in device_files():
            with self.subTest(device=path.stem):
                ref = (load_raw(path).get("identity") or {}).get("manual_ref")
                self.assertTrue(ref, f"{path.name} has no manual_ref")
                manual = ROOT / ref
                self.assertTrue(manual.exists(), f"{path.name} -> {ref} does not exist")
                text = manual.read_text(encoding="utf-8")
                missing = [heading for heading in MANUAL_HEADINGS if heading not in text]
                self.assertFalse(missing, f"{ref} is missing sections {missing}")

    def test_lane_ids_and_filters_are_internally_consistent(self):
        for path in device_files():
            with self.subTest(device=path.stem):
                raw = load_raw(path)
                parts = [part["id"] for part in raw.get("parts") or []]
                self.assertEqual(len(parts), len(set(parts)), "duplicate part ids")
                ids = [setting["id"] for setting in raw.get("part_settings") or []]
                self.assertEqual(len(ids), len(set(ids)), "duplicate part_settings ids")
                for setting in raw.get("part_settings") or []:
                    unknown = sorted(set(setting.get("parts") or []) - set(parts))
                    self.assertFalse(unknown, f"{setting['id']} filters undeclared lanes {unknown}")
                    outside = sorted(set(setting.get("defaults") or {}) - set(parts))
                    self.assertFalse(outside, f"{setting['id']} defaults target undeclared lanes {outside}")


class GradingReviewTests(unittest.TestCase):
    """Every class that declares settings says which of them a rig's life depends on.

    A grade is what turns a setting from a note into a requirement (ARCHITECTURE §5), so a class
    that declares settings and grades none of them has never been through §10 A's review - which
    is how nine classes sat unreviewed until item 92. A class whose settings genuinely do not
    decide whether a rig works names its reason in the list below: an exception is a reviewed
    decision, never a way to keep a gap quiet.
    """

    #: Reviewed 2026-12-02: settings exist, but none of them decides whether a rig works.
    UNGRADED_BY_REVIEW = {
        "cme_h4midi_wc": "both settings choose how a preset is recalled remotely; a rig states its own preset and routes",
        #: Reviewed 2026-12-06 (item 112): the single setting is the fader's touch sensitivity, a
        #: preference the surface works at any value of. It also governs nothing a rig connects, so a
        #: `rig_critical` grade would make every rig report a false `SETTING_UNDECLARED`.
        "steinberg_cc121": "the only setting is the fader's touch sensitivity; the surface works at any value and no cable makes it relevant",
    }

    def _settings(self, stem: str):
        path = ROOT / "devices" / f"{stem}.yaml"
        self.assertTrue(path.is_file(), f"{stem} has no class file")
        device = DeviceDefinition.model_validate(load_raw(path))
        return [*device.configurable_settings, *device.part_settings, *device.port_settings]

    def _graded(self, settings) -> list:
        return [setting.id for setting in settings if setting.grade in ("rig_critical", "safety")]

    def test_a_class_with_settings_grades_at_least_one(self):
        for path in device_files():
            if path.stem in self.UNGRADED_BY_REVIEW:
                continue
            settings = self._settings(path.stem)
            if not settings:
                continue
            with self.subTest(device=path.stem):
                self.assertTrue(
                    self._graded(settings),
                    f"{path.stem} declares {len(settings)} setting(s) and grades none of them - "
                    "grade what decides whether a rig works, then say why the rest is a `setting`",
                )

    def test_every_reviewed_exception_is_still_real(self):
        for stem, reason in self.UNGRADED_BY_REVIEW.items():
            with self.subTest(device=stem):
                self.assertTrue(reason, f"{stem} is listed as reviewed without a reason")
                settings = self._settings(stem)
                self.assertTrue(settings, f"{stem} no longer declares settings - drop it from the review list")
                self.assertEqual(
                    self._graded(settings), [], f"{stem} now grades a setting - drop it from the review list"
                )

    def test_the_kurzweil_basic_channel_is_rig_critical(self):
        for stem in ("kurzweil_pc361", "kurzweil_pc3k8"):
            with self.subTest(device=stem):
                channel = next(s for s in self._settings(stem) if s.id == "midi_channel")
                self.assertEqual(channel.grade, "rig_critical")
                self.assertEqual(
                    channel.default, "1", "a documented power-up channel is why grading it never nags a rig"
                )


class LocalControlGradeTests(unittest.TestCase):
    """`local` is a setting, never a rig requirement (owner ruling, 2026-12-02).

    Local on/off decides what a machine's own keys do - with local off and no return path the
    keyboard is silent, but whether a rig wants that is a per-show choice, and nothing in a setup
    can prove it. Three classes graded it `rig_critical` before the ruling and five left it a
    `setting`, so the codebase disagreed with itself; this test holds the answer in one place.
    """

    LOCAL_IDS = ("local", "local_control", "lo")

    def test_no_class_requires_a_local_setting(self):
        offenders = []
        for path in device_files():
            device = DeviceDefinition.model_validate(load_raw(path))
            settings = [*device.configurable_settings, *device.part_settings, *device.port_settings]
            offenders += [
                f"{path.stem}.{setting.id}={setting.grade}"
                for setting in settings
                if setting.id in self.LOCAL_IDS and setting.grade != "setting"
            ]
        self.assertEqual([], offenders, "local on/off is a setting, not a rig requirement")


class BrandTests(unittest.TestCase):
    """The palette's brand level reads the *display* name, so a legal entity has to be shortened.

    `identity.brand` is optional and falls back to `manufacturer`: a class whose manufacturer
    already reads as a brand ("Korg", "Yamaha") says nothing extra, and one that does not
    ("Elektron Music Machines MAV AB") must supply the short form rather than be truncated at
    render time by a rule nobody can see.
    """

    def effective(self):
        for path in device_files():
            identity = load_raw(path).get("identity") or {}
            yield path.stem, identity.get("manufacturer", ""), identity.get("brand")

    def test_every_effective_brand_fits_a_menu(self):
        for device_id, manufacturer, brand in self.effective():
            effective = brand or manufacturer
            with self.subTest(device=device_id):
                self.assertTrue(effective, "a class needs a manufacturer")
                self.assertLessEqual(len(effective), 20, f"'{effective}' is too long for a brand level")

    def test_a_long_legal_name_must_supply_a_short_brand(self):
        for device_id, manufacturer, brand in self.effective():
            if len(manufacturer) > 20:
                with self.subTest(device=device_id):
                    self.assertTrue(brand, f"{manufacturer!r} is a legal entity - add identity.brand")

    def test_a_brand_is_never_the_manufacturer_repeated(self):
        for device_id, manufacturer, brand in self.effective():
            if brand is not None:
                with self.subTest(device=device_id):
                    self.assertNotEqual(brand, manufacturer, "the fallback already says that")

    def test_a_blank_brand_is_rejected_by_the_schema(self):
        raw = load_raw(device_files()[0])
        raw.setdefault("identity", {})["brand"] = "   "
        with self.assertRaises(ValidationError):
            DeviceDefinition.model_validate(raw)


class NordModularClassTests(unittest.TestCase):
    """Two owner-confirmed globals that the manual left under-specified."""

    @classmethod
    def setUpClass(cls):
        with (ROOT / "devices" / "clavia_nord_modular.yaml").open(encoding="utf-8") as fh:
            cls.nord = DeviceDefinition.model_validate(yaml.safe_load(fh))
        cls.by_id = {setting.id: setting for setting in cls.nord.configurable_settings}

    def test_global_sync_is_a_bounded_owner_range(self):
        setting = self.by_id["global_sync"]
        self.assertEqual(setting.menu_path, "SYSTEM > SYNTH > GLOBAL SYNC")
        self.assertEqual(setting.kind, "int")
        self.assertEqual((setting.minimum, setting.maximum), (1, 32))
        self.assertEqual(setting.unit, "quarter notes")
        self.assertEqual(setting.source, "owner")
        self.assertIsNone(setting.default, "no documented factory default may be invented")

    def test_velocity_scale_is_an_ordered_pair(self):
        low, high = self.by_id["vel_scale_min"], self.by_id["vel_scale_max"]
        for setting in (low, high):
            self.assertEqual(setting.menu_path, "SYSTEM > SYNTH > MIDI VEL SCALE")
            self.assertEqual(setting.kind, "int")
            self.assertEqual((setting.minimum, setting.maximum), (0, 127))
            self.assertEqual(setting.source, "owner")
            self.assertIsNone(setting.default)
        self.assertEqual(low.less_than, "vel_scale_max")
        self.assertIsNone(high.less_than)


class SettingRelationSchemaTests(unittest.TestCase):
    """`less_than` is a class-level declaration, so the schema must police it."""

    @staticmethod
    def _document(low_extra=None, high_extra=None, low=None, high=None):
        return {
            "identity": {"manufacturer": "test", "model": "paired"},
            "configurable_settings": [
                low or {"id": "low", "kind": "int", "minimum": 0, "maximum": 127, **(low_extra or {})},
                high or {"id": "high", "kind": "int", "minimum": 0, "maximum": 127, **(high_extra or {})},
            ],
        }

    def test_a_legal_pair_validates(self):
        device = DeviceDefinition.model_validate(self._document(low_extra={"less_than": "high"}))
        self.assertEqual(device.configurable_settings[0].less_than, "high")

    def test_unknown_target_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(self._document(low_extra={"less_than": "nope"}))
        self.assertIn("references unknown setting", str(ctx.exception))

    def test_self_reference_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(self._document(low_extra={"less_than": "low"}))
        self.assertIn("must reference another setting", str(ctx.exception))

    def test_non_int_pair_is_rejected(self):
        other = {"id": "high", "kind": "bool"}
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(self._document(low_extra={"less_than": "high"}, high=other))
        self.assertIn("needs two kind=int", str(ctx.exception))

    def test_impossible_ranges_are_rejected(self):
        low = {"id": "low", "kind": "int", "minimum": 100, "maximum": 127, "less_than": "high"}
        high = {"id": "high", "kind": "int", "minimum": 0, "maximum": 50}
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(self._document(low=low, high=high))
        self.assertIn("no value can stay below", str(ctx.exception))

    def test_documented_defaults_must_obey_the_relation(self):
        low = {"id": "low", "kind": "int", "minimum": 0, "maximum": 127, "less_than": "high", "default": "90"}
        high = {"id": "high", "kind": "int", "minimum": 0, "maximum": 127, "default": "20"}
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(self._document(low=low, high=high))
        self.assertIn("violate less_than", str(ctx.exception))


class SchemaLinkTests(unittest.TestCase):
    """Every YAML points its editor at a real file under `schemas/`."""

    def test_every_schema_header_resolves(self):
        files = (
            sorted((ROOT / "devices").glob("*.yaml"))
            + sorted((ROOT / "setups").glob("*.yaml"))
            + [ROOT / "inventory.yaml"]
        )
        self.assertTrue(files)
        for path in files:
            with self.subTest(file=str(path.relative_to(ROOT))):
                first = path.read_text(encoding="utf-8").splitlines()[0].strip()
                marker = "# yaml-language-server: $schema="
                self.assertTrue(first.startswith(marker), f"{path.name} has no schema header")
                target = first[len(marker):]
                self.assertTrue(
                    (path.parent / target).exists(),
                    f"{path.name}: {target} does not resolve relative to {path.parent.name}/",
                )


class PortPairingTests(unittest.TestCase):
    @staticmethod
    def _device(ports):
        return {"identity": {"manufacturer": "t", "model": "pair"}, "ports": ports}

    @staticmethod
    def _port(pid, pair_with=None):
        port = {"id": pid, "label": pid.upper(), "dir": "in", "signal": "audio", "connector": "ts_1_4"}
        if pair_with:
            port["pair_with"] = pair_with
        return port

    def test_symmetric_pair_is_valid(self):
        device = DeviceDefinition.model_validate(
            self._device([self._port("l", "r"), self._port("r", "l")])
        )
        self.assertEqual(device.ports[0].pair_with, "r")

    def test_asymmetric_pair_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(self._device([self._port("l", "r"), self._port("r")]))
        self.assertIn("must be symmetric", str(ctx.exception))

    def test_unknown_pair_target_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(self._device([self._port("l", "nope")]))
        self.assertIn("unknown port", str(ctx.exception))


class OctatrackClassTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.device = DeviceDefinition.model_validate(load_raw(ROOT / "devices" / "elektron_octatrack_mk2.yaml"))
        cls.by_id = {setting.id: setting for setting in cls.device.part_settings}

    def test_input_source_options_match_the_src_screen(self):
        self.assertEqual(self.by_id["in_ab_source"].options, ["-", "AB", "A", "B", "A+B"])
        self.assertEqual(self.by_id["in_cd_source"].options, ["-", "CD", "C", "D", "C+D"])

    def test_machine_options(self):
        self.assertEqual(
            self.by_id["machine"].options,
            ["FLEX", "STATIC", "THRU", "NEIGHBOR", "PICKUP", "MASTER"],
        )

    def test_track_settings_cover_every_audio_track(self):
        audio_tracks = [part.id for part in self.device.parts if part.kind == "audio_track"]
        self.assertEqual(len(audio_tracks), 8)
        for setting_id in ("machine", "in_ab_source", "in_cd_source", "trig_channel"):
            self.assertEqual(self.by_id[setting_id].parts, audio_tracks, setting_id)

    def test_inputs_are_four_separate_jacks(self):
        ids = [port.id for port in self.device.ports if port.id.startswith("input_")]
        self.assertEqual(ids, ["input_a", "input_b", "input_c", "input_d"])

    def test_channel_settings_declare_their_direction(self):
        # Audio tracks answer their CHANNEL (notes and CC, which also drives their FX);
        # MIDI tracks send on theirs and never answer it.
        self.assertEqual(self.by_id["trig_channel"].label, "CHANNEL")
        self.assertEqual(self.by_id["trig_channel"].direction, "in")
        self.assertEqual(self.by_id["midi_channel"].direction, "out")


class AkaiMpcOneG2ClassTests(unittest.TestCase):
    """The One G2: no MIDI THRU, no lanes, and no invented defaults or CC map."""

    @classmethod
    def setUpClass(cls):
        cls.device = DeviceDefinition.model_validate(load_raw(ROOT / "devices" / "akai_mpc_one_g2.yaml"))
        cls.by_id = {port.id: port for port in cls.device.ports}
        cls.settings = {setting.id: setting for setting in cls.device.configurable_settings}

    def test_there_is_no_midi_thru(self):
        self.assertEqual(self.device.midi_and_sync.midi_thru_mode, "none")
        self.assertNotIn("midi_thru", self.by_id)
        self.assertEqual(self.by_id["midi_in"].connector, "din_5")
        self.assertEqual(self.by_id["midi_out"].connector, "din_5")

    def test_four_cv_gate_jacks(self):
        jacks = [port for port in self.device.ports if port.id.startswith("cv_gate_")]
        self.assertEqual([port.id for port in jacks], ["cv_gate_1", "cv_gate_2", "cv_gate_3", "cv_gate_4"])
        for port in jacks:
            with self.subTest(port=port.id):
                self.assertEqual((port.signal, port.connector, port.level), ("cv", "ts_3_5", None))

    def test_usb_roles_are_explicit(self):
        self.assertEqual((self.by_id["usb_a"].connector, self.by_id["usb_a"].dir), ("usb_a", "bidir"))
        self.assertEqual((self.by_id["usb_c"].connector, self.by_id["usb_c"].dir), ("usb_c", "bidir"))
        self.assertIn("host", self.by_id["usb_a"].notes.lower())

    def test_tracks_are_project_content_so_no_lanes_are_declared(self):
        self.assertEqual(self.device.parts, [])
        self.assertEqual(self.device.part_settings, [])
        self.assertEqual(self.device.capabilities.multitimbral_parts, 0)

    def test_clock_menus_keep_their_documented_options(self):
        receive = self.settings["sync_receive"]
        self.assertEqual(receive.options, ["Off", "MIDI Clock", "MIDI Time Code (MTC)", "Ableton Link"])
        self.assertEqual(receive.affects, ["clock_reception"])
        send = self.settings["sync_send"]
        self.assertEqual(send.options, ["Off", "MIDI Clock", "MIDI Time Code (MTC)"])
        self.assertEqual(send.affects, ["clock_transmission"])

    def test_no_factory_default_is_invented(self):
        for setting in self.device.configurable_settings:
            with self.subTest(setting=setting.id):
                self.assertIsNone(setting.default)

    def test_no_cc_map_is_claimed(self):
        self.assertEqual(self.device.midi_and_sync.key_parameters, [])
        cautions = " ".join(self.device.notes.cautions)
        self.assertIn("no factory CC parameter map", cautions)
        self.assertIn("NO MIDI THRU", cautions)

    def test_power_is_the_documented_adapter(self):
        self.assertEqual(self.device.power.dc_voltage_v, 12)
        self.assertEqual(self.device.power.dc_current_ma, 3000)
        self.assertEqual(self.device.power.polarity, "center_positive")


class PanelLabelTests(unittest.TestCase):
    """A setting's label is the text printed on the panel, never a guessed id."""

    def test_the_mixer_matrix_uses_panel_text(self):
        device = DeviceDefinition.model_validate(load_raw(ROOT / "devices" / "zoom_l6max.yaml"))
        labels = {setting.id: setting.label for setting in device.part_settings}
        self.assertEqual(labels["phantom"], "48V")
        self.assertEqual(labels["pad_minus_20"], "-20 dB")
        self.assertEqual(labels["hi_z"], "HI-Z")
        self.assertEqual(labels["mono"], "MONO")
        self.assertEqual(labels["usb_1_2_source"], "USB 1/2")
        self.assertEqual(labels["usb_3_4_source"], "USB 3/4")

    def test_the_octatrack_source_selectors_use_panel_text(self):
        device = DeviceDefinition.model_validate(load_raw(ROOT / "devices" / "elektron_octatrack_mk2.yaml"))
        labels = {setting.id: setting.label for setting in device.part_settings}
        self.assertEqual(labels["in_ab_source"], "AB")
        self.assertEqual(labels["in_cd_source"], "CD")

    def test_the_model_series_out_polarity_is_a_panel_switch(self):
        for name in ("elektron_model_samples.yaml", "elektron_model_cycles.yaml"):
            with self.subTest(device=name):
                device = DeviceDefinition.model_validate(load_raw(ROOT / "devices" / name))
                setting = {s.id: s for s in device.configurable_settings}["out_pol"]
                self.assertEqual(setting.label, "OUT POL")
                self.assertEqual(setting.options, ["STD", "INV"])
                self.assertEqual(setting.affects, ["midi_out_thru"])
                self.assertIn("Type A", setting.notes)
                self.assertIn("Type B", setting.notes)


class RepositoryDataTests(unittest.TestCase):
    def test_inventory_validates_and_points_at_a_real_setup(self):
        inventory = Inventory.model_validate(load_raw(ROOT / "inventory.yaml"))
        self.assertTrue(inventory.units, "inventory has no units")
        if inventory.active_setup:
            self.assertTrue((ROOT / "setups" / f"{inventory.active_setup}.yaml").exists())
        for unit in inventory.units:
            with self.subTest(unit=unit.unit_id):
                self.assertTrue((ROOT / "devices" / f"{unit.device_id}.yaml").exists())

    def test_every_setup_validates(self):
        files = sorted(p for p in (ROOT / "setups").glob("*.yaml") if is_setup_file(p))
        self.assertTrue(files, "no setups found")
        for path in files:
            with self.subTest(setup=path.stem):
                SetupConfiguration.model_validate(load_raw(path))

    def test_example_template_is_valid_and_keeps_its_purpose(self):
        path = ROOT / "devices" / "_example.yaml"
        first = path.read_text(encoding="utf-8").splitlines()[0].strip()
        self.assertEqual(first, SCHEMA_COMMENT)
        example = DeviceDefinition.model_validate(load_raw(path))
        self.assertTrue(example.configurable_settings, "template must show configurable_settings")
        self.assertTrue(example.parts, "template must show parts")
        self.assertTrue(
            [setting for setting in example.part_settings if setting.parts],
            "template must show a parts: applicability filter",
        )


if __name__ == "__main__":
    unittest.main()
