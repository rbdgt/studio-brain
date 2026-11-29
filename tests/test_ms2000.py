"""The Korg MS2000 class against its own manual, plus the owner facts the manual never prints.

The implementation chart page of this manual is an image, so the CC set is deliberately small: these tests
pin the six numbers the body text names and refuse any claim the manual does not make.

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
MANUAL = ROOT / "manuals" / "korg_ms2000.md"
CLASS_FILE = ROOT / "devices" / "korg_ms2000.yaml"


def load_class() -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILE.read_text(encoding="utf-8")))


def manual_cc_table() -> list[tuple[str, int]]:
    """The six fixed CCs printed in section 4, as (function, cc)."""
    text = MANUAL.read_text(encoding="utf-8")
    section = text.split("## 4. MIDI CC & NRPN Reference Table", 1)[1].split("## 5.", 1)[0]
    rows: list[tuple[str, int]] = []
    for line in section.splitlines():
        match = re.fullmatch(r"\|\s*(.+?)\s*\|\s*(\d{1,3})\s*\|\s*(.+?)\s*\|", line.strip())
        if match:
            rows.append((match.group(1), int(match.group(2))))
    return rows


class CcMapDriftTests(unittest.TestCase):
    def test_class_midi_map_equals_the_manual_table(self):
        device = load_class()
        class_rows = [(param.name, param.cc) for param in device.midi_and_sync.key_parameters]
        self.assertEqual(manual_cc_table(), class_rows)

    def test_the_six_documented_numbers_are_exactly_these(self):
        ccs = {param.cc for param in load_class().midi_and_sync.key_parameters}
        self.assertEqual({1, 2, 4, 7, 10, 11}, ccs)

    def test_no_cc_is_invented_beyond_the_printed_ones(self):
        # The factory per-knob map lives on an image-only chart page; claiming it would be a guess.
        self.assertEqual(len(manual_cc_table()), len(load_class().midi_and_sync.key_parameters))


class TwoTimbreTests(unittest.TestCase):
    def test_two_timbres_and_a_four_voice_engine(self):
        device = load_class()
        self.assertEqual(2, device.capabilities.multitimbral_parts)
        self.assertEqual(4, device.capabilities.polyphony)
        self.assertEqual("per_part", device.channel_model)
        self.assertEqual(["t1", "t2"], [part.id for part in device.parts])

    def test_a_timbre_channel_can_follow_the_global_channel(self):
        channel = next(s for s in load_class().part_settings if s.id == "in_channel")
        self.assertEqual("channel", channel.kind)
        self.assertTrue(channel.auto_allowed, "GLB is modelled as AUTO")


class OwnerFactTests(unittest.TestCase):
    def test_the_keyboard_supply_is_centre_negative_nine_volts(self):
        power = load_class().power
        self.assertEqual(9, power.dc_voltage_v)
        self.assertEqual("center_negative", power.polarity)
        self.assertEqual("8 W", power.consumption_w)
        self.assertIsNone(power.dc_current_ma, "the adapter's current rating was never read")

    def test_every_audio_and_pedal_jack_is_a_quarter_inch(self):
        ports = {port.id: port for port in load_class().ports}
        for key in ("out_l", "out_r", "audio_in_1", "audio_in_2", "pedal", "switch"):
            self.assertEqual("ts_1_4", ports[key].connector, key)
        self.assertEqual("trs_1_4", ports["phones"].connector)


class ManualFactTests(unittest.TestCase):
    def test_the_thru_jack_is_hardware(self):
        self.assertEqual("hardware_thru_jack", load_class().midi_and_sync.midi_thru_mode)

    def test_it_both_follows_and_sends_clock(self):
        sync = load_class().midi_and_sync
        self.assertTrue(sync.clock_rx, "External/Auto follow MIDI clock")
        self.assertTrue(sync.clock_tx, "Internal makes it the master")

    def test_the_audio_in_2_switch_is_a_port_setting(self):
        device = load_class()
        self.assertEqual(1, len(device.port_settings))
        switch = device.port_settings[0]
        self.assertEqual(["audio_in_2"], switch.ports)
        self.assertEqual(["MIC", "LINE"], switch.options)


if __name__ == "__main__":
    unittest.main()
