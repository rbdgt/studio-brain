"""The SY77 and TG77 share one manual and one voice/multi model, so their classes must agree on the
one setting that decides whether a rig can address them - and must not dress up a gap as a fact.

The implementation chart prints a basic channel of 1-16 marked *Memorized* (no factory value), and
section 6 says Utility sets it without naming the exact label. Item 94's rule is that neither a
default nor a menu path may be invented to fill that in, so these tests pin the honest shape.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from schema import DeviceDefinition

ROOT = Path(__file__).resolve().parents[1]
CLASS_FILES = {stem: ROOT / "devices" / f"{stem}.yaml" for stem in ("yamaha_sy77", "yamaha_tg77")}


def load_class(stem: str) -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILES[stem].read_text(encoding="utf-8")))


def channel_setting(stem: str):
    settings = [setting for setting in load_class(stem).configurable_settings if setting.id == "midi_channel"]
    assert len(settings) == 1, f"{stem} declares midi_channel exactly once"
    return settings[0]


class BasicChannelTests(unittest.TestCase):
    def test_both_machines_declare_the_documented_basic_channel(self):
        for stem in CLASS_FILES:
            with self.subTest(device=stem):
                setting = channel_setting(stem)
                self.assertEqual("int", setting.kind)
                self.assertEqual(1, setting.minimum)
                self.assertEqual(16, setting.maximum, "the chart prints 1-16")

    def test_the_receive_channel_is_rig_critical(self):
        for stem in CLASS_FILES:
            with self.subTest(device=stem):
                self.assertEqual("rig_critical", channel_setting(stem).grade)

    def test_memorized_is_not_a_factory_default(self):
        for stem in CLASS_FILES:
            with self.subTest(device=stem):
                self.assertIsNone(
                    channel_setting(stem).default,
                    "the chart says Memorized - a stored value, so no default may be claimed",
                )

    def test_no_menu_path_is_invented(self):
        for stem in CLASS_FILES:
            with self.subTest(device=stem):
                setting = channel_setting(stem)
                self.assertIsNone(
                    setting.menu_path,
                    "the normalized manual names no label - leaving it out is the honest answer",
                )
                self.assertIn("Memorized", setting.notes or "")
                self.assertIn("menu label", setting.notes or "")


if __name__ == "__main__":
    unittest.main()
