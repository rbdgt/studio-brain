"""Regression tests for the `port_settings[].ports` applicability filter.

The lane kind added for the CME H12MIDI PRO, whose TRS MIDI Type A/B is chosen
per output jack. Same rules as `part_settings[].parts`: the class declares the
lane and the option once, a rig stores only its delta, and `<port>.<setting>`
must resolve to exactly one kind of lane.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest

from pydantic import ValidationError

from schema import DeviceDefinition, InventoryUnit, SetupConfiguration, SetupParticipant
from validation import (
    Report,
    build_channel_map,
    declared_setting,
    port_link_ok,
    resolved_settings,
    validate_configuration,
)

PORTS = [
    {"id": "trs_out_1", "label": "MIDI OUT 1", "dir": "out", "signal": "midi", "connector": "trs_3_5"},
    {"id": "trs_out_2", "label": "MIDI OUT 2", "dir": "out", "signal": "midi", "connector": "trs_3_5"},
    {"id": "trs_out_3", "label": "MIDI OUT 3", "dir": "out", "signal": "midi", "connector": "trs_3_5"},
]

TRS = {"id": "trs_type", "kind": "enum", "options": ["A", "B"], "default": "A"}


def _device(port_settings, ports=PORTS, **extra):
    """A minimal valid class document, so tests do not depend on real gear."""
    document = {
        "identity": {"manufacturer": "test", "model": "port box"},
        "ports": list(ports),
        "port_settings": port_settings,
    }
    document.update(extra)
    return document


def _validated(port_settings, **extra) -> DeviceDefinition:
    return DeviceDefinition.model_validate(_device(port_settings, **extra))


def _report(device, settings):
    units = {"box_1": InventoryUnit(unit_id="box_1", device_id="port_box", owned=True)}
    setup = SetupConfiguration.model_validate(
        {
            "schema_version": "1.0",
            "setup_id": "port_case",
            "name": "port case",
            "require_owned": False,
            "participants": [{"unit_id": "box_1", "settings": settings}],
        }
    )
    return validate_configuration(setup, {"port_box": device}, units)


def codes(report, severity="error"):
    bucket = {"error": report.errors, "warning": report.warnings, "info": report.info}[severity]
    return [finding.code for finding in bucket]


class FilterSchemaTests(unittest.TestCase):
    def test_empty_filter_means_every_port(self):
        device = _validated([TRS])
        self.assertEqual(device.port_settings[0].ports, [])

    def test_filter_accepts_declared_ports(self):
        device = _validated([{**TRS, "ports": ["trs_out_1", "trs_out_2"]}])
        self.assertEqual(device.port_settings[0].ports, ["trs_out_1", "trs_out_2"])

    def test_unknown_filter_port_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            _validated([{**TRS, "ports": ["trs_out_1", "trs_out_9"]}])
        self.assertIn("reference unknown port ids", str(ctx.exception))

    def test_duplicate_port_ids_are_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            _validated([TRS], ports=[PORTS[0], PORTS[1], PORTS[0]])
        self.assertIn("duplicate port ids", str(ctx.exception))

    def test_a_port_may_not_share_an_id_with_a_part(self):
        with self.assertRaises(ValidationError) as ctx:
            _validated(
                [TRS],
                parts=[{"id": "trs_out_1", "kind": "midi_part"}],
                part_settings=[{"id": "in_channel", "kind": "channel"}],
            )
        self.assertIn("part and port ids overlap", str(ctx.exception))

    def test_a_part_setting_may_not_share_an_id_with_a_port_setting(self):
        with self.assertRaises(ValidationError) as ctx:
            _validated([TRS], parts=[{"id": "t1"}], part_settings=[{"id": "trs_type", "kind": "bool"}])
        self.assertIn("share ids", str(ctx.exception))

    def test_a_default_outside_the_options_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            _validated([{**TRS, "default": "C"}])
        self.assertIn("is not in options", str(ctx.exception))


class ResolutionTests(unittest.TestCase):
    def test_the_default_expands_only_over_filtered_ports(self):
        device = _validated([{**TRS, "ports": ["trs_out_1", "trs_out_2"]}])
        resolved = resolved_settings(device, SetupParticipant(unit_id="box_1"))
        self.assertEqual(resolved, {"trs_out_1.trs_type": "A", "trs_out_2.trs_type": "A"})

    def test_a_rig_value_wins_over_the_documented_default(self):
        device = _validated([TRS])
        participant = SetupParticipant(unit_id="box_1", settings={"trs_out_3.trs_type": "B"})
        resolved = resolved_settings(device, participant)
        self.assertEqual(resolved["trs_out_3.trs_type"], "B")
        self.assertEqual(resolved["trs_out_1.trs_type"], "A")

    def test_declared_setting_names_the_lane_kind(self):
        device = _validated([TRS])
        scope, lane, setting = declared_setting(device, "trs_out_2.trs_type")
        self.assertEqual((scope, lane.id, setting.id), ("port", "trs_out_2", "trs_type"))
        self.assertEqual(declared_setting(device, "trs_type"), (None, None, None), "a port setting needs its lane")


class ValidatorGrammarTests(unittest.TestCase):
    def test_a_legal_port_key_is_accepted(self):
        report = _report(_validated([TRS]), {"trs_out_2.trs_type": "B"})
        self.assertEqual(codes(report), [])
        self.assertTrue(report.ok)

    def test_a_port_outside_the_filter_is_not_applicable(self):
        device = _validated([{**TRS, "ports": ["trs_out_1", "trs_out_2"]}])
        report = _report(device, {"trs_out_3.trs_type": "A"})
        self.assertIn("SETTING_NOT_APPLICABLE", codes(report))
        message = next(finding.message for finding in report.errors if finding.code == "SETTING_NOT_APPLICABLE")
        self.assertIn("only for ports trs_out_1, trs_out_2", message)

    def test_an_unknown_port_is_reported_as_a_port(self):
        report = _report(_validated([TRS]), {"trs_out_9.trs_type": "A"})
        self.assertIn("SETTING_PORT_UNKNOWN", codes(report))
        self.assertNotIn("PART_UNKNOWN", codes(report))

    def test_an_unknown_setting_under_a_known_port_is_a_setting_error(self):
        report = _report(_validated([TRS]), {"trs_out_1.no_such": "A"})
        self.assertIn("SETTING_UNKNOWN", codes(report))

    def test_an_illegal_value_is_rejected(self):
        report = _report(_validated([TRS]), {"trs_out_1.trs_type": "C"})
        self.assertIn("SETTING_VALUE_INVALID", codes(report))

    def test_part_keys_still_resolve_to_parts(self):
        device = _validated([TRS], parts=[{"id": "t1"}], part_settings=[{"id": "in_channel", "kind": "channel"}])
        self.assertEqual(codes(_report(device, {"t1.in_channel": 5})), [])
        self.assertIn("PART_UNKNOWN", codes(_report(device, {"t9.in_channel": 5})))

    def test_findings_are_addressed_to_the_setting_key(self):
        report = _report(_validated([TRS]), {"trs_out_9.trs_type": "A"})
        self.assertEqual(report.errors[0].setting, "trs_out_9.trs_type")
        self.assertEqual(report.errors[0].unit_id, "box_1")


class ChannelMapTests(unittest.TestCase):
    def test_a_channel_kind_port_setting_reaches_the_channel_map(self):
        device = _validated([{"id": "in_channel", "kind": "channel", "ports": ["trs_out_1"]}])
        participant = SetupParticipant(unit_id="box_1")
        resolved = resolved_settings(device, participant)
        resolved["trs_out_1.in_channel"] = 5
        channel_map = build_channel_map([participant], {"box_1": resolved}, Report(), {"box_1": device})
        self.assertIn("trs_out_1.in_channel=5", channel_map)


class PolarityTests(unittest.TestCase):
    """A per-port A/B option must reach the cable check, not just the setting list."""

    def setUp(self):
        self.box = _validated([{**TRS, "ports": ["trs_out_1", "trs_out_2"]}])
        self.type_b = DeviceDefinition.model_validate(
            {
                "identity": {"manufacturer": "test", "model": "type b box"},
                "ports": [
                    {"id": "midi_in", "label": "IN", "dir": "in", "signal": "midi", "connector": "trs_3_5_midi_b"}
                ],
            }
        )

    def test_the_documented_default_type_a_warns_against_a_type_b_input(self):
        verdict = port_link_ok(self.box, "trs_out_1", self.type_b, "midi_in")
        self.assertFalse(verdict.ok)
        self.assertIn("MIDI_POLARITY_MISMATCH", verdict.error_codes)

    def test_a_resolved_per_port_value_can_match_the_type_b_input(self):
        verdict = port_link_ok(
            self.box, "trs_out_1", self.type_b, "midi_in", settings_a={"trs_out_1.trs_type": "B"}
        )
        self.assertTrue(verdict.ok, "the rig switched that output to Type B")
        self.assertNotIn("MIDI_POLARITY_MISMATCH", verdict.error_codes)

    def test_a_port_outside_the_filter_falls_back_to_no_claim(self):
        verdict = port_link_ok(self.box, "trs_out_3_unfiltered", self.type_b, "midi_in")
        self.assertFalse(verdict.ok, "an unknown port is still an error")
        self.assertIn("PORT_UNKNOWN", verdict.codes)



if __name__ == "__main__":
    unittest.main()
