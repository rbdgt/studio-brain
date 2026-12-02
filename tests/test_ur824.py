"""The UR824's panel switches, modelled the way the hardware is built.

The +48 V switch is shared by a pair of inputs, so it is declared once per switch (1-2, 3-4, 5-6,
7-8) and never per jack - a per-jack key would let a rig record "phantom on input 1, off input 2",
which the unit cannot do. PAD and HI-Z ride on ports with a filter because they are per-channel
switches, and PAD exists on all eight inputs while HI-Z exists on 1-2 only (owner-confirmed
2026-12-02; the manual prints PAD and HI-Z for 1-2 and nothing about 3-8).

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from schema import DeviceDefinition

ROOT = Path(__file__).resolve().parents[1]
CLASS_FILE = ROOT / "devices" / "steinberg_ur824.yaml"

INPUTS = [
    "mic_line_hiz_1",
    "mic_line_hiz_2",
    "mic_line_in_3",
    "mic_line_in_4",
    "mic_line_in_5",
    "mic_line_in_6",
    "mic_line_in_7",
    "mic_line_in_8",
]
OPTICAL = ["optical_a_in", "optical_a_out", "optical_b_in", "optical_b_out"]


def load_class() -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILE.read_text(encoding="utf-8")))


def port_setting(setting_id: str):
    matched = [setting for setting in load_class().port_settings if setting.id == setting_id]
    assert len(matched) == 1, f"{setting_id} is declared exactly once"
    return matched[0]


class PhantomTests(unittest.TestCase):
    def test_one_setting_per_switch_and_none_per_jack(self):
        ids = [setting.id for setting in load_class().configurable_settings]
        self.assertEqual(
            ["phantom_1_2", "phantom_3_4", "phantom_5_6", "phantom_7_8"],
            ids,
            "four switches, four settings - adding a per-input key would allow an impossible state",
        )

    def test_phantom_is_a_safety_grade_with_no_invented_default(self):
        for setting in load_class().configurable_settings:
            with self.subTest(setting=setting.id):
                self.assertEqual("safety", setting.grade, "wrong phantom damages a ribbon mic")
                self.assertIsNone(setting.default, "the manual prints no factory switch state")
                self.assertEqual("bool", setting.kind)


class PadAndHiZTests(unittest.TestCase):
    def test_pad_exists_on_every_input_channel(self):
        setting = port_setting("pad")
        self.assertEqual(INPUTS, setting.ports, "owner-confirmed: PAD is per channel on 1-8")
        self.assertEqual("safety", setting.grade)
        self.assertIsNone(setting.default)

    def test_hi_z_exists_only_on_the_two_hiz_inputs(self):
        setting = port_setting("hi_z")
        self.assertEqual(["mic_line_hiz_1", "mic_line_hiz_2"], setting.ports)
        self.assertEqual("safety", setting.grade)
        self.assertIsNone(setting.default)


class OpticalFormatTests(unittest.TestCase):
    def test_the_format_is_a_rig_critical_choice_per_optical_port(self):
        setting = port_setting("format")
        self.assertEqual(OPTICAL, setting.ports)
        self.assertEqual(["ADAT", "S/PDIF"], setting.options)
        self.assertEqual("rig_critical", setting.grade, "the format decides whether that input carries audio")
        self.assertIsNone(setting.default)

    def test_no_setting_claims_a_factory_state(self):
        device = load_class()
        for setting in [*device.configurable_settings, *device.part_settings, *device.port_settings]:
            with self.subTest(setting=setting.id):
                self.assertIsNone(setting.default, "the manual prints no factory state for any of these")


if __name__ == "__main__":
    unittest.main()
