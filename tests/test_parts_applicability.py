"""Regression tests for the `part_settings[].parts` applicability filter.

Layer-1 schema rules (unknown part ids, defaults outside the filter), the
validator (`SETTING_NOT_APPLICABLE`, `PART_UNKNOWN`, default expansion) and the
channel map (only `kind: channel` part settings may appear there).

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml
from pydantic import ValidationError

from schema import DeviceDefinition, SetupParticipant
from validation import Report, build_channel_map, resolved_settings, validate_setup

ROOT = Path(__file__).resolve().parents[1]


def _device(part_settings, parts=None, **extra):
    """A minimal valid class document, so tests do not depend on real gear."""
    doc = {
        "identity": {"manufacturer": "test", "model": "lane box"},
        "parts": parts
        if parts is not None
        else [
            {"id": "ch1", "kind": "mixer_channel"},
            {"id": "ch2", "kind": "mixer_channel"},
            {"id": "ch3", "kind": "mixer_channel"},
        ],
        "part_settings": part_settings,
    }
    doc.update(extra)
    return doc


class FilterSchemaTests(unittest.TestCase):
    """The class file only declares the filter; it never stores a rig value."""

    def test_empty_filter_means_every_part(self):
        device = DeviceDefinition.model_validate(_device([{"id": "mute", "kind": "bool"}]))
        self.assertEqual(device.part_settings[0].parts, [])

    def test_filter_accepts_declared_parts(self):
        device = DeviceDefinition.model_validate(
            _device([{"id": "phantom", "kind": "bool", "parts": ["ch1", "ch2"]}])
        )
        self.assertEqual(device.part_settings[0].parts, ["ch1", "ch2"])

    def test_unknown_filter_part_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(
                _device([{"id": "phantom", "kind": "bool", "parts": ["ch1", "ch9"]}])
            )
        self.assertIn("reference unknown part ids", str(ctx.exception))

    def test_defaults_outside_the_filter_are_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(
                _device(
                    [
                        {
                            "id": "phantom",
                            "kind": "bool",
                            "parts": ["ch1"],
                            "defaults": {"ch2": "on"},
                        }
                    ]
                )
            )
        self.assertIn("outside its parts filter", str(ctx.exception))

    def test_defaults_inside_the_filter_are_accepted(self):
        device = DeviceDefinition.model_validate(
            _device(
                [
                    {
                        "id": "phantom",
                        "kind": "bool",
                        "parts": ["ch1", "ch2"],
                        "defaults": {"ch1": "on", "ch2": "off"},
                    }
                ]
            )
        )
        self.assertEqual(device.part_settings[0].defaults, {"ch1": "on", "ch2": "off"})


class ResolvedSettingsTests(unittest.TestCase):
    def test_shared_default_only_expands_over_filtered_parts(self):
        device = DeviceDefinition.model_validate(
            _device([{"id": "phantom", "kind": "bool", "parts": ["ch1", "ch2"], "default": "on"}])
        )
        resolved = resolved_settings(device, SetupParticipant(unit_id="box_1"))
        self.assertEqual(resolved["ch1.phantom"], "on")
        self.assertEqual(resolved["ch2.phantom"], "on")
        self.assertNotIn("ch3.phantom", resolved)

    def test_unfiltered_default_still_expands_over_every_part(self):
        device = DeviceDefinition.model_validate(
            _device([{"id": "mute", "kind": "bool", "default": "off"}])
        )
        resolved = resolved_settings(device, SetupParticipant(unit_id="box_1"))
        self.assertEqual([k for k in resolved if k.endswith(".mute")], ["ch1.mute", "ch2.mute", "ch3.mute"])

    def test_participant_value_wins_over_filtered_default(self):
        device = DeviceDefinition.model_validate(
            _device([{"id": "phantom", "kind": "bool", "parts": ["ch1"], "default": "on"}])
        )
        participant = SetupParticipant(unit_id="box_1", settings={"ch1.phantom": "off"})
        self.assertEqual(resolved_settings(device, participant)["ch1.phantom"], "off")


class RealClassTests(unittest.TestCase):
    """The migrated classes must keep documenting option sets, never defaults."""

    @classmethod
    def setUpClass(cls):
        with (ROOT / "devices" / "zoom_l6max.yaml").open(encoding="utf-8") as fh:
            cls.l6max = DeviceDefinition.model_validate(yaml.safe_load(fh))
        with (ROOT / "devices" / "elektron_model_cycles.yaml").open(encoding="utf-8") as fh:
            cls.cycles = DeviceDefinition.model_validate(yaml.safe_load(fh))

    def test_l6max_lanes_are_mixer_channels_without_a_channel_model(self):
        self.assertEqual(
            [p.id for p in self.l6max.parts],
            ["ch1", "ch2", "ch3", "ch4", "ch5", "ch6", "ch7", "ch8"],
        )
        self.assertEqual({p.kind for p in self.l6max.parts}, {"mixer_channel"})
        self.assertIsNone(self.l6max.channel_model)

    def test_l6max_channel_switches_are_lane_filtered(self):
        filters = {s.id: s.parts for s in self.l6max.part_settings}
        self.assertEqual(filters["phantom"], ["ch1", "ch2", "ch3", "ch4"])
        self.assertEqual(filters["hi_z"], ["ch1", "ch2", "ch3", "ch4"])
        self.assertEqual(filters["mono"], ["ch5", "ch6"])
        self.assertEqual(filters["usb_1_2_source"], ["ch7"])
        self.assertEqual(filters["usb_3_4_source"], ["ch8"])
        self.assertEqual(len(filters["pad_minus_20"]), 8)

    def test_l6max_lane_switches_have_no_invented_factory_defaults(self):
        for setting in self.l6max.part_settings:
            self.assertIsNone(setting.default, setting.id)
            self.assertEqual(setting.defaults, {}, setting.id)

    def test_cycles_receive_channel_applies_to_every_lane(self):
        # FX IN is documented for DELAY/REVERB parameters, so the fx lane is included.
        in_channel = next(s for s in self.cycles.part_settings if s.id == "in_channel")
        self.assertEqual(in_channel.parts, [])

    def test_cycles_send_channel_stays_unfiltered(self):
        out_channel = next(s for s in self.cycles.part_settings if s.id == "out_channel")
        self.assertEqual(out_channel.parts, [])


class ValidatorTests(unittest.TestCase):
    """End-to-end: a real class file + a fake inventory, one throwaway rig."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls._tmp.name)
        (cls.root / "devices").mkdir()
        (cls.root / "setups").mkdir()
        for name in ("zoom_l6max.yaml", "elektron_model_cycles.yaml"):
            shutil.copy(ROOT / "devices" / name, cls.root / "devices" / name)
        (cls.root / "inventory.yaml").write_text(
            yaml.safe_dump(
                {
                    "schema_version": "1.0",
                    "active_setup": "case",
                    "units": [
                        {"unit_id": "l6max_1", "device_id": "zoom_l6max", "owned": True},
                        {"unit_id": "cycles_1", "device_id": "elektron_model_cycles", "owned": True},
                    ],
                },
                sort_keys=False,
            ),
            encoding="utf-8",
        )

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def _validate(self, unit_id: str, settings: dict):
        document = {
            "schema_version": "1.0",
            "setup_id": "case",
            "name": "applicability case",
            "require_owned": True,
            "participants": [{"unit_id": unit_id, "settings": settings}],
        }
        (self.root / "setups" / "case.yaml").write_text(
            yaml.safe_dump(document, sort_keys=False), encoding="utf-8"
        )
        return validate_setup("case", root=self.root)

    def _codes(self, report):
        return [finding.code for finding in report.errors]

    def test_setting_on_an_applicable_lane_passes(self):
        report = self._validate("l6max_1", {"ch3.phantom": "on", "ch7.usb_1_2_source": "on"})
        self.assertEqual(self._codes(report), [])

    def test_setting_on_a_non_applicable_lane_is_an_error(self):
        report = self._validate("l6max_1", {"ch5.phantom": "on"})
        self.assertEqual(self._codes(report), ["SETTING_NOT_APPLICABLE"])
        self.assertIn("ch1, ch2, ch3, ch4", report.errors[0].message)

    def test_usb_pair_is_lane_specific(self):
        report = self._validate("l6max_1", {"ch8.usb_1_2_source": "on"})
        self.assertEqual(self._codes(report), ["SETTING_NOT_APPLICABLE"])

    def test_undeclared_lane_still_reports_part_unknown(self):
        report = self._validate("l6max_1", {"ch9.phantom": "on"})
        self.assertEqual(self._codes(report), ["PART_UNKNOWN"])

    def test_fx_lane_accepts_a_receive_channel(self):
        report = self._validate("cycles_1", {"fx.in_channel": 3})
        self.assertEqual(self._codes(report), [])

    def test_track_receive_channel_still_validates(self):
        report = self._validate("cycles_1", {"t2.in_channel": 3})
        self.assertEqual(self._codes(report), [])


class ChannelMapTests(unittest.TestCase):
    def test_non_channel_part_settings_stay_out_of_the_channel_map(self):
        device = DeviceDefinition.model_validate(
            _device(
                [
                    {"id": "in_channel", "kind": "channel", "defaults": {"ch1": "1", "ch2": "2"}},
                    {"id": "mute", "kind": "bool", "default": "on"},
                ]
            )
        )
        participant = SetupParticipant(unit_id="box_1")
        resolved = resolved_settings(device, participant)
        line = build_channel_map([participant], {"box_1": resolved}, Report(), {"box_1": device})
        self.assertIn("ch1.in_channel=1", line)
        self.assertNotIn("mute", line)

    def test_channel_kind_still_reports_sharing_as_info(self):
        device = DeviceDefinition.model_validate(
            _device([{"id": "in_channel", "kind": "channel", "defaults": {"ch1": "1", "ch2": "1"}}])
        )
        participant = SetupParticipant(unit_id="box_1")
        report = Report()
        line = build_channel_map(
            [participant], {"box_1": resolved_settings(device, participant)}, report, {"box_1": device}
        )
        self.assertIn("ch1.in_channel=1", line)
        self.assertIn("shared ch 1: box_1.ch1, box_1.ch2", line)
        self.assertTrue(report.info)
        self.assertTrue(all(f.code == "CHANNEL_SHARED" and f.severity == "info" for f in report.info))


if __name__ == "__main__":
    unittest.main()
