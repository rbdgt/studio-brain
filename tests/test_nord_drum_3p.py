"""The Nord Drum 3P class against its own manual: the CC table cannot drift, the six channels stay
addressable, and nothing is claimed that Clavia does not print.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

from schema import DeviceDefinition

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "manuals" / "clavia_nord_drum_3p.md"
CLASS_FILE = ROOT / "devices" / "clavia_nord_drum_3p.yaml"


def load_class() -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILE.read_text(encoding="utf-8")))


def manual_cc_table() -> list[tuple[int, str]]:
    """The `MIDI CC LIST` rows as (cc, parameter), read out of the normalized manual."""
    text = MANUAL.read_text(encoding="utf-8")
    section = text.split("## 4. MIDI CC & NRPN Reference Table", 1)[1].split("## 5.", 1)[0]
    rows: list[tuple[int, str]] = []
    for line in section.splitlines():
        match = re.fullmatch(r"\|\s*(\d{1,3})\s*\|\s*(.+?)\s*\|", line.strip())
        if match:
            rows.append((int(match.group(1)), match.group(2)))
    return rows


class CcMapDriftTests(unittest.TestCase):
    def test_the_cc_list_parses_to_36_rows(self):
        self.assertEqual(36, len(manual_cc_table()))

    def test_class_midi_map_equals_the_manual_table(self):
        device = load_class()
        class_rows = [(param.cc, param.name) for param in device.midi_and_sync.key_parameters]
        self.assertEqual(manual_cc_table(), class_rows)

    def test_channel_select_is_in_the_map(self):
        # CC 70 is the focus that makes the other CCs mean anything; losing it would silently
        # break every parameter change a sequencer records.
        ccs = {param.cc: param.name for param in load_class().midi_and_sync.key_parameters}
        self.assertEqual("Channel Select", ccs[70])


class SixChannelTests(unittest.TestCase):
    def test_six_parts_with_their_documented_notes(self):
        device = load_class()
        self.assertEqual(6, len(device.parts))
        self.assertEqual(6, device.capabilities.multitimbral_parts)
        self.assertEqual("per_part", device.channel_model)
        note = next(s for s in device.part_settings if s.id == "note")
        self.assertEqual({"p1": 60, "p2": 62, "p3": 64, "p4": 65, "p5": 67, "p6": 69}, note.defaults)

    def test_every_part_answers_a_channel(self):
        channel = next(s for s in load_class().part_settings if s.id == "in_channel")
        self.assertEqual("channel", channel.kind)
        self.assertTrue(channel.off_allowed, "Ch.Of is a documented value")

    def test_polyphony_is_not_invented(self):
        self.assertIsNone(load_class().capabilities.polyphony)


class ManualFactTests(unittest.TestCase):
    def test_the_supply_is_the_printed_one(self):
        power = load_class().power
        self.assertEqual(12, power.dc_voltage_v)
        self.assertEqual(500, power.dc_current_ma)
        self.assertEqual("center_positive", power.polarity)
        self.assertEqual("5.5 x 2.1", power.barrel_size_mm)

    def test_no_clock_and_no_thru_are_claimed(self):
        sync = load_class().midi_and_sync
        self.assertFalse(sync.clock_rx, "the manual documents no clock handling at all")
        self.assertFalse(sync.clock_tx)
        self.assertEqual("none", sync.midi_thru_mode, "there is no THRU connector and no soft thru")

    def test_program_change_is_received_because_the_manual_says_so(self):
        self.assertTrue(load_class().midi_and_sync.program_change_rx)


if __name__ == "__main__":
    unittest.main()
