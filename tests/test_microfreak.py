"""The MicroFreak class against its own manual: the CC map cannot drift, and the facts the
manual does not print stay exactly as the owner confirmed them.

`manuals/arturia_microfreak.md` is the source and `devices/arturia_microfreak.yaml` is the
class. Appendix D is the load-bearing table, so it is compared row by row - the same guard
the Drehbank preset (`test_controls`) and the cablebox (`test_cablebox`) already have.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml

from schema import DeviceDefinition
from validation import port_link_ok

ROOT = Path(__file__).resolve().parents[1]
MANUAL = ROOT / "manuals" / "arturia_microfreak.md"
CLASS_FILE = ROOT / "devices" / "arturia_microfreak.yaml"
SIBLING = ROOT / "devices" / "elektron_model_samples.yaml"


def load_class() -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILE.read_text(encoding="utf-8")))


def manual_cc_table() -> list[tuple[str, int]]:
    """The Appendix D rows, as (parameter, cc), read out of the normalized manual."""
    text = MANUAL.read_text(encoding="utf-8")
    section = text.split("## 4. MIDI CC & NRPN Reference Table", 1)[1].split("## 5.", 1)[0]
    rows: list[tuple[str, int]] = []
    for line in section.splitlines():
        match = re.fullmatch(r"\|\s*(.+?)\s*\|\s*(\d{1,3})\s*\|", line.strip())
        if match:
            rows.append((match.group(1), int(match.group(2))))
    return rows


class CcMapDriftTests(unittest.TestCase):
    def test_appendix_d_parses_to_21_rows(self):
        # The manual prints 21 rows while §17.8 claims 20; the printed table wins.
        self.assertEqual(21, len(manual_cc_table()))

    def test_class_midi_map_equals_the_manual_table(self):
        device = load_class()
        class_rows = [(param.name, param.cc) for param in device.midi_and_sync.key_parameters]
        self.assertEqual(manual_cc_table(), class_rows)

    def test_no_cc_number_is_claimed_twice_or_invented(self):
        device = load_class()
        ccs = [param.cc for param in device.midi_and_sync.key_parameters]
        self.assertEqual(len(ccs), len(set(ccs)), "a CC number is used twice")
        self.assertEqual({cc for _, cc in manual_cc_table()}, set(ccs))

    def test_the_unit_transmits_clock_but_claims_no_program_change(self):
        sync = load_class().midi_and_sync
        self.assertTrue(sync.clock_rx)
        self.assertTrue(sync.clock_tx, "Play mode sends MIDI clock and start/stop (§13)")
        self.assertFalse(sync.program_change_rx, "the manual documents no program change at all")


class OwnerConfirmedFactTests(unittest.TestCase):
    def test_both_midi_jacks_are_3_5_mm_type_b(self):
        ports = {port.id: port for port in load_class().ports}
        self.assertEqual("trs_3_5_midi_b", ports["midi_in"].connector)
        self.assertEqual("trs_3_5_midi_b", ports["midi_out"].connector)
        self.assertEqual("usb_b", ports["usb"].connector)

    def test_a_type_a_transmitter_is_refused_at_the_type_b_input(self):
        microfreak = load_class()
        samples = DeviceDefinition.model_validate(yaml.safe_load(SIBLING.read_text(encoding="utf-8")))
        verdict = port_link_ok(
            samples, "midi_out_thru", microfreak, "midi_in", settings_a={"out_pol": "STD"}
        )
        self.assertFalse(verdict.ok, verdict.codes)
        self.assertIn("MIDI_POLARITY_MISMATCH", verdict.codes)

    def test_no_hardware_thru_and_the_soft_thru_is_visible_to_the_loop_check(self):
        device = load_class()
        self.assertEqual("configurable_soft_thru", device.midi_and_sync.midi_thru_mode)
        thru = [setting for setting in device.configurable_settings if "thru" in setting.id]
        self.assertEqual(1, len(thru), "validation.py finds a soft thru by a setting id containing 'thru'")
        self.assertEqual("bool", thru[0].kind)
        self.assertIn("midi_out", thru[0].affects)

    def test_paraphony_is_not_multitimbrality(self):
        device = load_class()
        self.assertEqual(1, device.capabilities.multitimbral_parts)
        self.assertEqual(4, device.capabilities.polyphony)
        self.assertEqual([], device.parts)
        self.assertIsNone(device.channel_model, "channel_model requires parts, and this unit has one part")


class DocumentedDefaultTests(unittest.TestCase):
    def test_only_the_four_documented_defaults_are_recorded(self):
        device = load_class()
        recorded = {s.id: s.default for s in device.configurable_settings if s.default not in (None, "")}
        self.assertEqual(
            {
                "local": "on",           # 'default is "on"'
                "pitch_format": "1V/Oct",  # 'By default ... compatible with the 1v per octave standard'
                "knob_catch": "Scaled",  # 'This is the default mode'
                "velocity_curve": "Lin",  # 'Linear (the default)'
            },
            recorded,
        )


class SupplyTests(unittest.TestCase):
    """The manual prints no supply figures; the owner measured them, so they must stay as given."""

    def test_the_supply_is_the_owner_confirmed_value(self):
        power = load_class().power
        self.assertIsNotNone(power)
        self.assertEqual(12, power.dc_voltage_v)
        self.assertEqual(1000, power.dc_current_ma)
        self.assertEqual("center_positive", power.polarity)
        self.assertEqual("5.5 x 2.1", power.barrel_size_mm)
        self.assertTrue(power.usb_bus_power, "a 5 V / 500 mA USB charger runs it")

    def test_no_consumption_figure_is_invented(self):
        self.assertIsNone(load_class().power.consumption_w)


if __name__ == "__main__":
    unittest.main()
