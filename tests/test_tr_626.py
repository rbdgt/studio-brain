"""The TR-626 class pins what a noisy OCR of a 1987 photocopy can actually support.

The point of these tests is the *gaps*: the guide prints no jack types, no specification page, no CC table and no
MIDI implementation chart, so the class must claim none of them - and must keep saying which two multi-out names it
could not read instead of filling them in.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from schema import DeviceDefinition

ROOT = Path(__file__).resolve().parents[1]
CLASS_FILE = ROOT / "devices" / "roland_tr_626.yaml"
MANUAL_FILE = ROOT / "manuals" / "roland_tr_626.md"


def load_class() -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILE.read_text(encoding="utf-8")))


class PortTests(unittest.TestCase):
    def test_the_mix_output_is_a_pair_of_quarter_inch_jacks(self):
        ports = {port.id: port for port in load_class().ports}
        for port_id in ("mix_out_l", "mix_out_r"):
            self.assertEqual("out", ports[port_id].dir, port_id)
            self.assertEqual("audio", ports[port_id].signal, port_id)
            self.assertEqual("ts_1_4", ports[port_id].connector, "owner-confirmed 1/4-inch")

    def test_eight_multi_outs_each_name_their_voices(self):
        ports = {port.id: port for port in load_class().ports}
        ids = [pid for pid in ports if pid.startswith("multi_out_")]
        self.assertEqual(8, len(ids), "eight multi-out jacks")
        for port_id in ids:
            port = ports[port_id]
            self.assertEqual("out", port.dir, port_id)
            self.assertEqual("audio", port.signal, port_id)
            self.assertEqual("ts_1_4", port.connector, port_id)
            self.assertTrue(port.label, f"{port_id} needs a label")
            self.assertTrue(port.notes, f"{port_id} needs to say which voices it carries")

    def test_the_multi_out_names_come_from_the_specification_page(self):
        # The body table left two cells unreadable; the specification page's display list supplies LOW TOM and HI-HAT.
        labels = {port.label for port in load_class().ports if port.id.startswith("multi_out_")}
        self.assertEqual(
            {"BASS DRUM", "SNARE", "LOW TOM", "MID TOM", "HI TOM", "HI-HAT", "CRASH", "RIDE"}, labels
        )

    def test_port_ids_do_not_claim_a_left_to_right_position(self):
        # The body's table and the spec page order the tom/hi-hat jacks differently, so the id names the voice.
        for port in load_class().ports:
            if port.id.startswith("multi_out_"):
                self.assertFalse(port.id[-1].isdigit(), f"{port.id} encodes a jack position")

    def test_there_is_no_midi_thru_socket(self):
        ports = {port.id: port for port in load_class().ports}
        self.assertIn("midi_in", ports)
        self.assertIn("midi_out", ports)
        self.assertFalse([p for p in ports.values() if p.dir == "passive_thru"], "the guide lists IN/OUT only")
        self.assertEqual("none", load_class().midi_and_sync.midi_thru_mode)

    def test_the_trigger_pedal_and_tape_jacks_are_modelled(self):
        ports = {port.id: port for port in load_class().ports}
        self.assertEqual("gate", ports["trigger_out"].signal)
        self.assertIn("18 ms", ports["trigger_out"].notes)
        self.assertIn("+5 V", ports["trigger_out"].notes)
        self.assertEqual("gate", ports["pedal_in"].signal)
        self.assertEqual("bidir", ports["tape_inout"].dir, "data save/verify/load, both ways")
        self.assertEqual("clock", ports["tape_sync_out"].signal, "the pilot tone is the clock path")
        self.assertEqual("clock", ports["tape_sync_in"].signal)
        self.assertEqual("in", ports["tape_sync_in"].dir)

    def test_the_headphone_jack_is_a_quarter_inch_stereo_socket(self):
        phones = {port.id: port for port in load_class().ports}["phones"]
        self.assertEqual("trs_1_4", phones.connector, "owner-confirmed 2026-11-29")
        self.assertEqual("out", phones.dir)

    def test_nineteen_sockets_in_total(self):
        # 2 mix + phones + 8 multi-outs + tape in/out + tape sync out/in + trigger + pedal + MIDI in/out + DC.
        self.assertEqual(19, len(load_class().ports))


class PowerTests(unittest.TestCase):
    def test_the_adaptor_is_the_boss_family_and_the_owner_supplied_the_rating(self):
        power = load_class().power
        self.assertEqual("external_adapter", power.source)
        self.assertIn("PSA-120", power.included_psu)
        self.assertEqual(9, power.dc_voltage_v, "owner-confirmed 2026-11-29")
        self.assertEqual(50, power.dc_current_ma)
        self.assertEqual("center_negative", power.polarity)
        self.assertIn("UM-3", power.notes, "the backup cells are named on the specification page")

    def test_batteries_are_backup_only_and_are_um3_cells(self):
        power = load_class().power
        self.assertIn("UM-3", power.battery, "the accessories list prints 6 x UM-3 (AA) dry cells")
        self.assertIn("memory backup", power.battery)


class CapabilityTests(unittest.TestCase):
    def test_no_polyphony_figure_is_claimed(self):
        device = load_class()
        self.assertIsNone(device.capabilities.polyphony, "the guide prints no voice count")
        self.assertEqual(1, device.capabilities.multitimbral_parts)

    def test_no_channel_model_and_no_parts(self):
        device = load_class()
        self.assertIsNone(device.channel_model, "one reception channel, no independently addressable lanes")
        self.assertEqual([], device.parts)
        self.assertEqual([], device.part_settings)

    def test_it_can_be_clock_master_or_slave(self):
        sync = load_class().midi_and_sync
        self.assertTrue(sync.clock_rx)
        self.assertTrue(sync.clock_tx, "SYNC OFF makes it the master that dictates tempo")


class MidiTests(unittest.TestCase):
    def test_no_controller_map_is_claimed(self):
        # The guide prints no CC/NRPN table at all: pitch and level travel inside SysEx.
        self.assertEqual([], load_class().midi_and_sync.key_parameters)


class SettingTests(unittest.TestCase):
    def test_the_three_midi_functions_are_the_whole_global_set(self):
        settings = {s.id: s for s in load_class().configurable_settings}
        self.assertEqual(["basic_channel", "omni_mode", "sync_mode"], list(settings))
        self.assertEqual("channel", settings["basic_channel"].kind)
        self.assertEqual("in", settings["basic_channel"].direction)
        self.assertEqual("bool", settings["omni_mode"].kind)
        self.assertEqual(["SYNC OFF", "MIDI SYNC", "TAPE SYNC"], settings["sync_mode"].options)
        self.assertEqual(["midi_in", "tape_inout", "clock_reception"], settings["sync_mode"].affects)

    def test_no_factory_value_is_invented(self):
        for setting in load_class().configurable_settings:
            self.assertIsNone(setting.default, setting.id)


class ManualTests(unittest.TestCase):
    def test_the_manual_resolves_with_frontmatter_and_all_seven_headings(self):
        text = MANUAL_FILE.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\ndevice_id: roland_tr_626"))
        for number in range(1, 8):
            self.assertIn(f"## {number}.", text, f"section {number}")

    def test_the_manual_says_the_ocr_is_noisy_and_names_its_gaps(self):
        text = MANUAL_FILE.read_text(encoding="utf-8")
        self.assertIn("OCR is noisy", text)
        self.assertIn("Gaps this file cannot close", text)
        self.assertIn("no controller (CC) table", text)

    def test_the_manual_carries_the_specification_page_and_the_implementation_chart(self):
        # Both live only in the PDF's second copy of the manual - the reason the tail pages mattered.
        text = MANUAL_FILE.read_text(encoding="utf-8")
        self.assertIn("Specification page, verbatim where legible", text)
        self.assertIn("does print an implementation chart", text)
        self.assertIn("400 (W) x 194 (D) x 55 (H) mm", text)
        self.assertIn("| Basic Channel", text, "the chart is spliced in verbatim")


if __name__ == "__main__":
    unittest.main()

