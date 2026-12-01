"""The Nova class pins what the Owner's Manual v4.1 actually prints - and the two owner-confirmed facts.

The interesting shape here is *restraint*: no polyphony figure exists in the guide, the supply is a triple-rail
brick on a 5-pin DIN lead that no schema field can express as one number, and exactly one factory value is printed
anywhere. These tests fail if a later change starts guessing.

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
CLASS_FILE = ROOT / "devices" / "novation_nova.yaml"
MANUAL_FILE = ROOT / "manuals" / "novation_nova.md"


def load_class() -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILE.read_text(encoding="utf-8")))


def manual_cc_numbers() -> set[int]:
    """The guide's controller list, spliced into the manual as a two-column table."""
    text = MANUAL_FILE.read_text(encoding="utf-8")
    return {int(cc) for cc in re.findall(r"^\| (\d{1,3}) \| ", text, flags=re.MULTILINE)}


class PortTests(unittest.TestCase):
    def test_the_six_outputs_are_three_stereo_pairs(self):
        ports = {port.id: port for port in load_class().ports}
        for port_id in ("main_out_l", "main_out_r", "aux_out_3", "aux_out_4"):
            self.assertEqual("audio", ports[port_id].signal, port_id)
            self.assertEqual("out", ports[port_id].dir, port_id)
            self.assertEqual("ts_1_4", ports[port_id].connector, port_id)

    def test_outputs_five_and_six_are_the_headphone_socket(self):
        phones = {port.id: port for port in load_class().ports}["phones"]
        self.assertEqual("trs_3_5", phones.connector, "the guide prints a 3.5 mm stereo headphone socket")
        self.assertEqual("audio", phones.signal)
        self.assertIn("breakout", phones.notes.lower())

    def test_the_two_audio_inputs_are_ts_and_input_2_is_also_the_pedal_jack(self):
        ports = {port.id: port for port in load_class().ports}
        for port_id in ("audio_in_1", "audio_in_2"):
            self.assertEqual("ts_1_4", ports[port_id].connector, "owner-confirmed TS")
            self.assertEqual("audio", ports[port_id].signal)
        self.assertIn("pedal", ports["audio_in_2"].notes.lower())
        self.assertNotIn("pedal", ports["audio_in_1"].notes.lower())

    def test_midi_is_a_three_socket_din_set_with_a_hardware_thru(self):
        ports = {port.id: port for port in load_class().ports}
        self.assertEqual("in", ports["midi_in"].dir)
        self.assertEqual("out", ports["midi_out"].dir)
        self.assertEqual("passive_thru", ports["midi_thru"].dir)
        for port_id in ("midi_in", "midi_out", "midi_thru"):
            self.assertEqual("din_5", ports[port_id].connector, port_id)

    def test_the_power_inlet_is_the_five_pin_din_socket(self):
        ports = {port.id: port for port in load_class().ports}
        self.assertEqual(11, len(ports))
        self.assertEqual("power", ports["dc_in"].signal)
        self.assertEqual("din_5", ports["dc_in"].connector, "the KA60A's lead is a 5-pin DIN")

class PowerTests(unittest.TestCase):
    def test_the_supply_is_the_ka60a_with_three_rails(self):
        power = load_class().power
        self.assertEqual("external_adapter", power.source)
        self.assertIn("KA60A", power.included_psu)
        for rail in ("+5 V", "+12 V", "-12 V"):
            self.assertIn(rail, power.included_psu)
        self.assertIn("2.0 A", power.included_psu)

    def test_one_number_is_not_invented_for_three_rails(self):
        # Owner decision 2026-11-29: three rails on one DIN plug cannot be one voltage, so both fields stay null.
        power = load_class().power
        self.assertIsNone(power.dc_voltage_v)
        self.assertIsNone(power.dc_current_ma)
        self.assertIsNone(power.polarity, "there is no barrel, so no centre pin to call positive")
        self.assertIn("triple-rail", power.notes)


class CapabilityTests(unittest.TestCase):
    def test_six_parts_and_no_polyphony_claim(self):
        device = load_class()
        self.assertEqual(6, device.capabilities.multitimbral_parts)
        self.assertIsNone(device.capabilities.polyphony, "the guide prints no polyphony figure")

    def test_the_channel_model_and_lanes(self):
        device = load_class()
        self.assertEqual("auto_plus_per_part", device.channel_model)
        self.assertEqual(["p1", "p2", "p3", "p4", "p5", "p6"], [part.id for part in device.parts])

    def test_clock_is_received_and_never_transmitted(self):
        sync = load_class().midi_and_sync
        self.assertTrue(sync.clock_rx)
        self.assertFalse(sync.clock_tx, "the implementation chart marks System Real Time as not transmitted")
        self.assertEqual("hardware_thru_jack", sync.midi_thru_mode)


class CcMapTests(unittest.TestCase):
    def test_every_class_cc_exists_in_the_guides_own_list(self):
        device = load_class()
        documented = manual_cc_numbers()
        self.assertEqual(128, len(documented), "the guide prints CC 0-127")
        for parameter in device.midi_and_sync.key_parameters:
            self.assertIn(parameter.cc, documented, parameter.name)

    def test_the_key_parameter_ccs_are_unique_and_ordered(self):
        ccs = [parameter.cc for parameter in load_class().midi_and_sync.key_parameters]
        self.assertEqual(len(ccs), len(set(ccs)))
        self.assertEqual(ccs, sorted(ccs))

    def test_bank_select_is_the_msb_lsb_pair(self):
        names = {parameter.cc: parameter.name for parameter in load_class().midi_and_sync.key_parameters}
        self.assertIn("Bank Select MSB", names[0])
        self.assertIn("Bank Select LSB", names[32])


class SettingTests(unittest.TestCase):
    def test_exactly_one_factory_default_is_printed_anywhere(self):
        device = load_class()
        with_default = [s.id for s in device.configurable_settings if s.default is not None]
        self.assertEqual(["global_channel"], with_default)
        channel = next(s for s in device.configurable_settings if s.id == "global_channel")
        self.assertEqual("1", channel.default, '"receive on MIDI Channel 1 at the factory"')

    def test_the_clock_source_has_exactly_two_options(self):
        clock = next(s for s in load_class().configurable_settings if s.id == "midi_clock")
        self.assertEqual(["Int", "Ext"], clock.options)

    def test_breath_control_enumerates_every_cc_from_3_to_119(self):
        breath = next(s for s in load_class().configurable_settings if s.id == "breath_control")
        expected = [f"CC{n}" for n in range(3, 120)]
        self.assertEqual(expected, breath.options[: len(expected)])
        for tail in ("Off", "MW", "A/T", "Bend", "Bend+", "Bend-", "NRPN95", "NRPN96"):
            self.assertIn(tail, breath.options)

    def test_each_part_has_a_channel_an_output_and_a_polyphony_rule(self):
        settings = {s.id: s for s in load_class().part_settings}
        channel = settings["in_channel"]
        self.assertEqual("channel", channel.kind)
        self.assertEqual("in", channel.direction)
        self.assertEqual([], channel.parts, "every Part has a channel")
        self.assertEqual(["1&2", "3&4", "5&6", "7&8"], settings["output"].options)
        self.assertEqual(["Off", "Poly", "Mono", "Prog"], settings["polyphony"].options)

    def test_the_output_setting_reaches_all_three_pairs(self):
        output = next(s for s in load_class().part_settings if s.id == "output")
        for port_id in ("main_out_l", "aux_out_3", "phones"):
            self.assertIn(port_id, output.affects)

    def test_no_part_setting_invents_a_default(self):
        for setting in load_class().part_settings:
            self.assertIsNone(setting.default, setting.id)
            self.assertEqual({}, setting.defaults, setting.id)


class ManualTests(unittest.TestCase):
    def test_the_manual_resolves_with_frontmatter_and_all_seven_headings(self):
        text = MANUAL_FILE.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\ndevice_id: novation_nova"))
        for number in range(1, 8):
            self.assertIn(f"## {number}.", text, f"section {number}")

    def test_the_manual_records_what_it_cannot_print(self):
        text = MANUAL_FILE.read_text(encoding="utf-8")
        self.assertIn("no polyphony figure", text)
        self.assertIn("KA60A", text)


if __name__ == "__main__":
    unittest.main()

