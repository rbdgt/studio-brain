"""The mioXL class is deliberately connectors-only: these tests pin that shape, so a later change to
model routing has to be a conscious one rather than a quiet drift.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

from schema import DeviceDefinition

ROOT = Path(__file__).resolve().parents[1]
CLASS_FILE = ROOT / "devices" / "iconnectivity_mioxl.yaml"


def load_class() -> DeviceDefinition:
    return DeviceDefinition.model_validate(yaml.safe_load(CLASS_FILE.read_text(encoding="utf-8")))


class PortCountTests(unittest.TestCase):
    def test_the_documented_totals_are_all_present(self):
        ports = load_class().ports
        ids = [port.id for port in ports]
        self.assertEqual(8, sum(1 for i in ids if i.startswith("din_in")), "8 DIN inputs")
        self.assertEqual(12, sum(1 for i in ids if i.startswith("din_out")), "12 DIN outputs")
        self.assertEqual(10, sum(1 for i in ids if i.startswith("usb_host")), "10 USB host ports")
        self.assertIn("usb_daw", ids)
        self.assertIn("rtp", ids)
        self.assertIn("dc_in", ids)
        self.assertEqual(33, len(ports))

    def test_every_din_port_is_five_pin_and_midi(self):
        for port in load_class().ports:
            if port.id.startswith("din_"):
                self.assertEqual("din_5", port.connector, port.id)
                self.assertEqual("midi", port.signal, port.id)

    def test_the_computer_port_and_the_network_port_are_explicit(self):
        ports = {port.id: port for port in load_class().ports}
        self.assertEqual("usb_b", ports["usb_daw"].connector)
        self.assertEqual("rj45", ports["rtp"].connector)
        self.assertEqual("network", ports["rtp"].signal)


class PowerTests(unittest.TestCase):
    def test_the_icp4_supply_is_recorded(self):
        power = load_class().power
        self.assertEqual(12, power.dc_voltage_v)
        self.assertEqual(3000, power.dc_current_ma)
        self.assertEqual("center_positive", power.polarity)
        self.assertEqual("5.5 x 2.5", power.barrel_size_mm)
        self.assertEqual("iConnectivity iCP4", power.included_psu)


class RoutingIsDeclaredNotModelledTests(unittest.TestCase):
    def test_it_is_a_programmable_router_with_presets(self):
        routing = load_class().routing
        self.assertIsNotNone(routing)
        self.assertEqual("programmable", routing.model)
        self.assertEqual(32, routing.presets, "32 presets on the mioXL (4 on the mioXM)")
        self.assertEqual(["router", "filter", "channel_remap"], routing.layers)

    def test_every_signal_port_can_be_an_endpoint(self):
        device = load_class()
        routable = {port.id for port in device.ports if port.signal != "power"}
        self.assertEqual(routable, set(device.routing.endpoints))
        self.assertNotIn("dc_in", device.routing.endpoints, "the power inlet is not routable")

    def test_no_routing_or_filter_content_is_modelled(self):
        # Owner decision 2026-11-29: routing, filters and channel remapping stay out of the class.
        device = load_class()
        self.assertEqual([], device.configurable_settings, "no filter/mapping settings are claimed")
        self.assertEqual([], device.midi_and_sync.key_parameters, "a router has no CC map")

    def test_no_clock_behaviour_is_claimed(self):
        sync = load_class().midi_and_sync
        self.assertFalse(sync.clock_rx)
        self.assertFalse(sync.clock_tx)
        self.assertEqual("none", sync.midi_thru_mode, "there is no THRU jack and no default routing")


if __name__ == "__main__":
    unittest.main()
