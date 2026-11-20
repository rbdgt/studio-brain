"""Programmable routing: links belong to the rig, filters belong to a port."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml
from pydantic import ValidationError

from runbook import build_runbook, render_markdown
from schema import DeviceDefinition, SetupConfiguration
from validation import validate_setup

ROOT = Path(__file__).resolve().parents[1]

LINKS = [
    {
        "id": "c1",
        "signal": "midi",
        "from": "cycles_1.midi_out_thru",
        "to": "h4midi_1.din_in_1",
        "cable": "DIN-5 to 3.5 mm TRS adapter",
    },
    {
        "id": "c2",
        "signal": "midi",
        "from": "h4midi_1.din_out_1",
        "to": "samples_1.midi_in",
        "cable": "DIN-5 to 3.5 mm TRS adapter",
    },
]

ROUTING = {
    "routing_preset": 1,
    "port_labels": {"din_in_1": "Octatrack", "din_out_1": "Samples"},
    "routing": [
        {"from": "din_in_1", "to": "din_out_1"},
        {"from": "din_in_1", "to": "din_out_2"},
    ],
    "filters": [
        {"port": "din_out_1", "channels": [14, 15], "messages": ["Clock", "Start"], "enabled": False}
    ],
}


def codes(report, severity="error"):
    bucket = {"error": report.errors, "warning": report.warnings, "info": report.info}[severity]
    return [finding.code for finding in bucket]


class RoutingFixture:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "devices").mkdir()
        (self.root / "setups").mkdir()
        for path in (ROOT / "devices").glob("*.yaml"):
            if not path.name.startswith("_"):
                shutil.copy(path, self.root / "devices" / path.name)
        inventory = {
            "schema_version": "1.0",
            "active_setup": "rig",
            "units": [
                {"unit_id": "h4midi_1", "device_id": "cme_h4midi_wc", "owned": True},
                {"unit_id": "cycles_1", "device_id": "elektron_model_cycles", "owned": True},
                {"unit_id": "samples_1", "device_id": "elektron_model_samples", "owned": True},
            ],
        }
        (self.root / "inventory.yaml").write_text(yaml.safe_dump(inventory, sort_keys=False), encoding="utf-8")

    def write(self, participants, connections):
        document = {
            "schema_version": "1.0",
            "setup_id": "rig",
            "name": "routing rig",
            "require_owned": True,
            "participants": participants,
            "connections": connections,
        }
        (self.root / "setups" / "rig.yaml").write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")

    def validate(self, participants, connections=()):
        self.write(participants, list(connections))
        return validate_setup("rig", root=self.root)

    def close(self):
        self._tmp.cleanup()


class RoutingRigTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fx = RoutingFixture()

    @classmethod
    def tearDownClass(cls):
        cls.fx.close()

    def participants(self, extra=None):
        h4 = {"unit_id": "h4midi_1"}
        h4.update(ROUTING if extra is None else extra)
        return [h4, {"unit_id": "cycles_1"}, {"unit_id": "samples_1"}]

    def test_a_programmable_rig_validates(self):
        report = self.fx.validate(self.participants(), LINKS)
        self.assertEqual(codes(report), [])
        self.assertTrue(report.ok)

    def test_routing_on_a_fixed_device_is_an_error(self):
        participants = [{"unit_id": "cycles_1", "routing": [{"from": "midi_in", "to": "midi_out_thru"}]}]
        report = self.fx.validate(participants, [])
        self.assertIn("ROUTING_NOT_DECLARED", codes(report))

    def test_filters_on_a_fixed_device_are_an_error(self):
        participants = [{"unit_id": "cycles_1", "filters": [{"port": "midi_in", "channels": [1]}]}]
        report = self.fx.validate(participants, [])
        self.assertIn("ROUTING_NOT_DECLARED", codes(report))

    def test_unknown_port_label_is_an_error(self):
        report = self.fx.validate(self.participants({"port_labels": {"nope": "x"}}), [])
        self.assertIn("ROUTING_PORT_UNKNOWN", codes(report))

    def test_an_unknown_filter_port_is_an_error(self):
        report = self.fx.validate(self.participants({"filters": [{"port": "nope"}]}), [])
        self.assertIn("ROUTING_PORT_UNKNOWN", codes(report))

    def test_a_route_must_start_at_an_input(self):
        extra = {"routing": [{"from": "din_out_1", "to": "din_out_2"}]}
        report = self.fx.validate(self.participants(extra), [])
        self.assertIn("ROUTING_DIRECTION_INVALID", codes(report))

    def test_cabled_but_unprogrammed_router_warns(self):
        report = self.fx.validate(self.participants({}), LINKS)
        self.assertIn("ROUTING_UNPROGRAMMED", codes(report, "warning"))
        self.assertTrue(report.ok, "a missing preset is a warning, not an error")

    def test_a_router_loop_is_a_feedback_error(self):
        # OUT 1 is cabled back into IN 2, and IN 2 is routed to OUT 1: a real loop.
        extra = {"routing": [{"from": "din_in_2", "to": "din_out_1"}]}
        loop = [{"id": "loop", "signal": "midi", "from": "h4midi_1.din_out_1", "to": "h4midi_1.din_in_2"}]
        report = self.fx.validate(self.participants(extra), loop)
        self.assertIn("MIDI_FEEDBACK_LOOP", codes(report))

    def test_a_cycle_the_declared_route_closes_is_info(self):
        # Same cable, but IN 1 -> OUT 1: nothing that arrives on IN 2 leaves again.
        # The rig's own routing list is what closes the cycle, so this is documented, not risky.
        extra = {"routing": [{"from": "din_in_1", "to": "din_out_1"}]}
        loop = [{"id": "loop", "signal": "midi", "from": "h4midi_1.din_out_1", "to": "h4midi_1.din_in_2"}]
        report = self.fx.validate(self.participants(extra), loop)
        self.assertNotIn("MIDI_FEEDBACK_LOOP", codes(report))
        self.assertIn("MIDI_CYCLE_INERT", codes(report, "info"))
        self.assertNotIn("MIDI_CYCLE_INERT", codes(report, "warning"))

    def test_a_cycle_with_an_undeclared_router_stays_a_warning(self):
        # No preset recorded: nothing proves the closure, so it is still worth re-checking.
        loop = [
            {"id": "a", "signal": "midi", "from": "h4midi_1.din_out_1", "to": "cycles_1.midi_in"},
            {"id": "b", "signal": "midi", "from": "cycles_1.midi_out_thru", "to": "h4midi_1.din_in_1"},
        ]
        report = self.fx.validate(self.participants({}), loop)
        self.assertIn("MIDI_CYCLE_INERT", codes(report, "warning"))
        self.assertNotIn("MIDI_FEEDBACK_LOOP", codes(report))

    def test_the_runbook_prints_the_router_as_a_machine_card(self):
        self.fx.write(self.participants(), LINKS)
        markdown = render_markdown(build_runbook("rig", root=self.fx.root))
        section = markdown.split("### H4MIDI WC", 1)[1].split("\n### ", 1)[0]
        self.assertIn("| Preset | `1 of 4 stored in the unit` |", section)
        self.assertIn('| Route 1 | `MIDI IN 1 "Octatrack" → MIDI OUT 1 "Samples"` |', section)
        self.assertIn('| Route 2 | `MIDI IN 1 "Octatrack" → MIDI OUT 2` |', section)
        self.assertIn('| MIDI IN 1 | `"Octatrack"` |', section)
        self.assertIn('| MIDI OUT 1 | `"Samples"` |', section)
        self.assertIn('Leave as is: filter on MIDI OUT 1 "Samples" inactive (channels 14, 15)', section)
        self.assertNotIn("Program the router", markdown)
        self.assertNotIn("Set the filters", markdown)


class RoutingSchemaTests(unittest.TestCase):
    def test_class_routing_endpoints_must_be_ports(self):
        document = {
            "identity": {"manufacturer": "t", "model": "router"},
            "ports": [{"id": "a", "label": "A", "dir": "in", "signal": "midi", "connector": "din_5"}],
            "routing": {"model": "programmable", "endpoints": ["nope"]},
        }
        with self.assertRaises(ValidationError) as ctx:
            DeviceDefinition.model_validate(document)
        self.assertIn("unknown port ids", str(ctx.exception))

    @staticmethod
    def _setup(link):
        return {"setup_id": "x", "name": "x", "participants": [{"unit_id": "u1", "routing": [link]}]}

    @staticmethod
    def _setup_filter(port_filter):
        return {"setup_id": "x", "name": "x", "participants": [{"unit_id": "u1", "filters": [port_filter]}]}

    def test_a_link_needs_two_different_ports(self):
        with self.assertRaises(ValidationError):
            SetupConfiguration.model_validate(self._setup({"from": "din_in_1", "to": "din_in_1"}))

    def test_a_link_no_longer_accepts_channels(self):
        with self.assertRaises(ValidationError) as ctx:
            SetupConfiguration.model_validate(
                self._setup({"from": "din_in_1", "to": "din_out_1", "channels": [1]})
            )
        self.assertIn("channels", str(ctx.exception))

    def test_filter_channels_stay_inside_one_to_sixteen(self):
        with self.assertRaises(ValidationError):
            SetupConfiguration.model_validate(
                self._setup_filter({"port": "din_out_1", "channels": [0, 17]})
            )


if __name__ == "__main__":
    unittest.main()
