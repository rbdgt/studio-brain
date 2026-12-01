"""One test per validator finding: every error, warning and info class.

`validation.py` was originally exercised with 15 ad-hoc fixture cases that were
thrown away after the session. This file keeps them: synthetic classes are
written into a throwaway repo root, so nothing here touches studio data.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from validation import validate_setup

SEVERITY_BUCKETS = {"error": "errors", "warning": "warnings", "info": "info"}


class Fixture:
    """A throwaway repository root: devices/, setups/ and inventory.yaml."""

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "devices").mkdir()
        (self.root / "setups").mkdir()

    def close(self):
        self._tmp.cleanup()

    def device(self, device_id, document):
        self._write(self.root / "devices" / f"{device_id}.yaml", document)

    def device_text(self, device_id, text):
        (self.root / "devices" / f"{device_id}.yaml").write_text(text, encoding="utf-8")

    def inventory(self, units, active_setup="case"):
        self._write(
            self.root / "inventory.yaml",
            {"schema_version": "1.0", "active_setup": active_setup, "units": units},
        )

    def setup(
        self,
        participants,
        connections=None,
        timebase=None,
        setup_id="case",
        name="case",
    ):
        document = {
            "schema_version": "1.0",
            "setup_id": setup_id,
            "name": name,
            "participants": participants,
        }
        if connections is not None:
            document["connections"] = connections
        if timebase is not None:
            document["timebase"] = timebase
        self._write(self.root / "setups" / f"{setup_id}.yaml", document)

    def validate(self, setup_id="case", **kwargs):
        return validate_setup(setup_id, root=self.root, **kwargs)

    _write = staticmethod(
        lambda path, document: path.write_text(
            yaml.safe_dump(document, sort_keys=False), encoding="utf-8"
        )
    )


def port(port_id, direction, signal, connector, level=None, notes=None):
    entry = {"id": port_id, "label": port_id.upper(), "dir": direction, "signal": signal, "connector": connector}
    if level:
        entry["level"] = level
    if notes:
        entry["notes"] = notes
    return entry


def device(model="Test Box", ports=(), **extra):
    document = {"identity": {"manufacturer": "test", "model": model}, "ports": list(ports)}
    document.update(extra)
    return document


def unit(unit_id, device_id, owned=True):
    return {"unit_id": unit_id, "device_id": device_id, "owned": owned}


def codes(report, severity="error"):
    return [finding.code for finding in getattr(report, SEVERITY_BUCKETS[severity])]


class FixtureCase(unittest.TestCase):
    def setUp(self):
        self.fx = Fixture()
        self.addCleanup(self.fx.close)


class ConnectionTests(FixtureCase):
    def _pair(self, out_port, in_port, signal, cable=None):
        self.fx.device("source_box", device("Source", [out_port]))
        self.fx.device("target_box", device("Target", [in_port]))
        self.fx.inventory([unit("src_1", "source_box"), unit("dst_1", "target_box")])
        connection = {"id": "c1", "from": f"src_1.{out_port['id']}", "to": f"dst_1.{in_port['id']}", "signal": signal}
        if cable:
            connection["cable"] = cable
        self.fx.setup([{"unit_id": "src_1"}, {"unit_id": "dst_1"}], connections=[connection])
        return self.fx.validate()

    def test_signal_mismatch_is_an_error(self):
        report = self._pair(
            port("main_out", "out", "audio", "trs_1_4", "+4dBu"),
            port("midi_in", "in", "midi", "din_5"),
            "audio",
        )
        self.assertIn("SIGNAL_MISMATCH", codes(report, "error"))
        self.assertFalse(report.ok)

    def test_out_to_out_is_an_error(self):
        report = self._pair(
            port("out_a", "out", "audio", "trs_1_4"),
            port("out_b", "out", "audio", "trs_1_4"),
            "audio",
        )
        self.assertIn("DIRECTION_INVALID", codes(report, "error"))

    def test_trs_polarity_mismatch_is_an_error(self):
        report = self._pair(
            port("midi_out", "out", "midi", "trs_3_5_midi_a"),
            port("midi_in", "in", "midi", "trs_3_5_midi_b"),
            "midi",
        )
        self.assertIn("MIDI_POLARITY_MISMATCH", codes(report, "error"))

    def test_agnostic_polarity_and_declared_adapter_are_info(self):
        report = self._pair(
            port("midi_out", "out", "midi", "din_5"),
            port("midi_in", "in", "midi", "trs_3_5_midi_a"),
            "midi",
            cable="3.5 mm TRS (Type A) -> 5-pin DIN adapter",
        )
        self.assertIn("MIDI_POLARITY_AGNOSTIC", codes(report, "info"))
        self.assertIn("ADAPTER_DECLARED", codes(report, "info"))
        self.assertNotIn("ADAPTER_REQUIRED", codes(report, "warning"))

    def test_din_without_a_declared_adapter_warns(self):
        report = self._pair(
            port("midi_out", "out", "midi", "din_5"),
            port("midi_in", "in", "midi", "trs_3_5_midi_a"),
            "midi",
        )
        self.assertIn("ADAPTER_REQUIRED", codes(report, "warning"))
        self.assertTrue(report.ok, "a missing adapter is a warning, not an error")

    def test_usb_b_to_usb_c_is_an_error(self):
        report = self._pair(
            port("usb", "bidir", "usb_data", "usb_b"),
            port("usb", "bidir", "usb_data", "usb_c"),
            "usb_data",
        )
        self.assertIn("USB_CONNECTOR_MISMATCH", codes(report, "error"))

    def test_usb_a_host_to_usb_c_device_is_info(self):
        # A host port cabled to a device port is an ordinary USB cable, not an adapter problem.
        report = self._pair(
            port("usb", "bidir", "usb_data", "usb_a"),
            port("usb", "bidir", "usb_data", "usb_c"),
            "usb_data",
            cable="USB-C to USB-A cable",
        )
        self.assertIn("USB_HOST_CABLE", codes(report, "info"))
        self.assertEqual(codes(report, "error"), [])
        self.assertNotIn("CONNECTOR_ADAPTER_REQUIRED", codes(report, "warning"))

    def test_balanced_unbalanced_pair_is_info(self):
        report = self._pair(
            port("out", "out", "audio", "ts_1_4"),
            port("in", "in", "audio", "trs_1_4"),
            "audio",
        )
        self.assertIn("BALANCE_MISMATCH", codes(report, "info"))
        self.assertEqual(codes(report, "error"), [])


    def test_a_combo_input_takes_a_quarter_inch_jack(self):
        report = self._pair(
            port("out", "out", "audio", "ts_1_4"),
            port("in", "in", "audio", "combo_xlr_trs"),
            "audio",
        )
        self.assertEqual(codes(report, "error"), [])
        self.assertNotIn("CONNECTOR_ADAPTER_REQUIRED", codes(report, "warning"))
        self.assertNotIn("XLR_ADAPTER_REQUIRED", codes(report, "warning"))

    def test_a_combo_input_takes_an_xlr(self):
        report = self._pair(
            port("out", "out", "audio", "xlr"),
            port("in", "in", "audio", "combo_xlr_trs"),
            "audio",
        )
        self.assertEqual(codes(report, "error"), [])
        self.assertNotIn("XLR_ADAPTER_REQUIRED", codes(report, "warning"))

class ClockTests(FixtureCase):
    def test_two_clock_masters_warn(self):
        ports = [port("midi_in", "in", "midi", "din_5"), port("midi_out", "out", "midi", "din_5")]
        self.fx.device("clock_box", device("Clock", ports, midi_and_sync={"clock_tx": True}))
        self.fx.inventory([unit("a_1", "clock_box"), unit("b_1", "clock_box")])
        self.fx.setup(
            [{"unit_id": "a_1"}, {"unit_id": "b_1"}],
            connections=[
                {"id": "c1", "from": "a_1.midi_out", "to": "b_1.midi_in", "signal": "midi"},
                {"id": "c2", "from": "b_1.midi_out", "to": "a_1.midi_in", "signal": "midi"},
            ],
        )
        report = self.fx.validate()
        self.assertIn("MULTIPLE_CLOCK_MASTERS", codes(report, "warning"))
        self.assertTrue(report.ok)

    def test_a_clock_capable_unit_without_a_cable_is_not_a_master(self):
        # Ability to transmit is a class fact; a master must also be wired in this rig.
        self.fx.device("clock_box", device(midi_and_sync={"clock_tx": True}))
        self.fx.inventory([unit("a_1", "clock_box"), unit("b_1", "clock_box")])
        self.fx.setup([{"unit_id": "a_1"}, {"unit_id": "b_1"}])
        report = self.fx.validate()
        self.assertNotIn("MULTIPLE_CLOCK_MASTERS", codes(report, "warning"))

    def test_declared_master_must_actually_transmit(self):
        ports = [port("midi_in", "in", "midi", "din_5"), port("midi_out", "out", "midi", "din_5")]
        self.fx.device("clock_box", device("Clock", ports, midi_and_sync={"clock_tx": True}))
        self.fx.device("follower_box", device("Follower", ports, midi_and_sync={"clock_tx": False}))
        self.fx.inventory([unit("a_1", "clock_box"), unit("b_1", "follower_box")])
        self.fx.setup(
            [{"unit_id": "a_1"}, {"unit_id": "b_1"}],
            timebase={"master": "b_1", "bpm": 120},
            connections=[{"id": "c1", "from": "a_1.midi_out", "to": "b_1.midi_in", "signal": "midi"}],
        )
        report = self.fx.validate()
        self.assertIn("TIMEBASE_MASTER_NOT_TRANSMITTING", codes(report, "warning"))

    def test_receivers_without_a_master_warn(self):
        self.fx.device("follower_box", device("Follower", midi_and_sync={"clock_rx": True, "clock_tx": False}))
        self.fx.inventory([unit("a_1", "follower_box")])
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        self.assertIn("CLOCK_SOURCE_UNDECLARED", codes(report, "warning"))

    def _loop(self, *, hardware_thru: bool):
        """A two-unit cycle; with a hardware THRU jack the return path leaves on the THRU port."""
        midi_ports = [
            port("midi_in", "in", "midi", "din_5"),
            port("midi_out", "out", "midi", "din_5"),
        ]
        if hardware_thru:
            midi_ports.append(port("midi_thru", "passive_thru", "midi", "din_5"))
        self.fx.device(
            "loop_box",
            device(
                "Loop",
                midi_ports,
                midi_and_sync={
                    "midi_thru_mode": "hardware_thru_jack" if hardware_thru else "none",
                    "clock_tx": False,
                },
            ),
        )
        self.fx.inventory([unit("a_1", "loop_box"), unit("b_1", "loop_box")])
        if hardware_thru:
            connections = [
                {"id": "c1", "from": "b_1.midi_out", "to": "a_1.midi_in", "signal": "midi"},
                {"id": "c2", "from": "a_1.midi_thru", "to": "b_1.midi_in", "signal": "midi"},
            ]
        else:
            connections = [
                {"id": "c1", "from": "a_1.midi_out", "to": "b_1.midi_in", "signal": "midi"},
                {"id": "c2", "from": "b_1.midi_out", "to": "a_1.midi_in", "signal": "midi"},
            ]
        self.fx.setup([{"unit_id": "a_1"}, {"unit_id": "b_1"}], connections=connections)
        return self.fx.validate()

    def test_loop_through_a_hardware_thru_is_an_error(self):
        report = self._loop(hardware_thru=True)
        self.assertIn("MIDI_FEEDBACK_LOOP", codes(report, "error"))
        self.assertFalse(report.ok)

    def test_loop_returning_via_out_is_inert_but_warned(self):
        # OUT carries the unit's own data, so a cycle returning through OUT forwards nothing.
        report = self._loop(hardware_thru=False)
        self.assertIn("MIDI_CYCLE_INERT", codes(report, "warning"))
        self.assertNotIn("MIDI_FEEDBACK_LOOP", codes(report, "error"))
        self.assertTrue(report.ok)


class ClockSettingTokenTests(FixtureCase):
    """A documented clock-menu value counts as on; an unrecognised token stays unknown."""

    SETTINGS = [
        {
            "id": "receive",
            "menu_path": "Preferences > MIDI / Sync > Receive",
            "kind": "enum",
            "options": ["Off", "MIDI Clock", "MIDI Time Code (MTC)", "Ableton Link"],
            "affects": ["clock_reception"],
        },
        {
            "id": "send",
            "menu_path": "Preferences > MIDI / Sync > Send",
            "kind": "enum",
            "options": ["Off", "MIDI Clock", "MIDI Time Code (MTC)"],
            "affects": ["clock_transmission"],
        },
    ]

    def _rig(self, settings, master=None):
        ports = [port("midi_in", "in", "midi", "din_5"), port("midi_out", "out", "midi", "din_5")]
        self.fx.device("clock_menu_box", device("Menu Clock", ports, configurable_settings=self.SETTINGS))
        self.fx.inventory([unit("menu_1", "clock_menu_box"), unit("other_1", "clock_menu_box")])
        self.fx.setup(
            [{"unit_id": "menu_1", "settings": settings}, {"unit_id": "other_1"}],
            connections=[{"id": "c1", "from": "menu_1.midi_out", "to": "other_1.midi_in", "signal": "midi"}],
            timebase={"master": master, "bpm": 120} if master else None,
        )
        return self.fx.validate()

    def test_midi_clock_counts_as_a_receiver(self):
        report = self._rig({"receive": "MIDI Clock"})
        self.assertIn("CLOCK_SOURCE_UNDECLARED", codes(report, "warning"))

    def test_midi_time_code_counts_as_a_receiver(self):
        report = self._rig({"receive": "MIDI Time Code (MTC)"})
        self.assertIn("CLOCK_SOURCE_UNDECLARED", codes(report, "warning"))

    def test_off_is_not_a_receiver(self):
        report = self._rig({"receive": "Off"})
        self.assertNotIn("CLOCK_SOURCE_UNDECLARED", codes(report, "warning"))

    def test_an_unrecognised_token_stays_unknown(self):
        # The Nord's EXT is deliberately not read as a clock receiver.
        report = self._rig({"receive": "External"})
        self.assertNotIn("CLOCK_SOURCE_UNDECLARED", codes(report, "warning"))

    def test_midi_clock_counts_as_a_transmitter(self):
        report = self._rig({"send": "MIDI Clock"}, master="menu_1")
        self.assertNotIn("TIMEBASE_MASTER_NOT_TRANSMITTING", codes(report, "warning"))

    def test_off_sends_no_clock(self):
        report = self._rig({"send": "Off"}, master="menu_1")
        self.assertIn("TIMEBASE_MASTER_NOT_TRANSMITTING", codes(report, "warning"))


class ReferenceAndOwnershipTests(FixtureCase):
    def test_participant_missing_from_inventory(self):
        self.fx.device("box", device())
        self.fx.inventory([unit("a_1", "box")])
        self.fx.setup([{"unit_id": "ghost_1"}])
        report = self.fx.validate()
        self.assertIn("UNIT_NOT_IN_POOL", codes(report, "error"))

    def test_missing_device_class(self):
        self.fx.inventory([unit("a_1", "ghost_class")])
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        self.assertIn("DEVICE_CLASS_MISSING", codes(report, "error"))

    def test_invalid_device_class_is_reported_once(self):
        self.fx.device_text(
            "broken_box",
            "\n".join(
                [
                    "identity:",
                    "  manufacturer: test",
                    "  model: Broken",
                    "ports:",
                    "  - id: p1",
                    "    label: P1",
                    "    dir: out",
                    "    signal: audio",
                    "    connector: not_a_connector",
                ]
            ),
        )
        self.fx.inventory([unit("a_1", "broken_box")])
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        self.assertEqual(codes(report, "error").count("DEVICE_CLASS_INVALID"), 1)

    def test_allow_new_gear_proposes_an_inventory_entry(self):
        self.fx.device("box", device())
        self.fx.inventory([])
        self.fx.setup([{"unit_id": "new_1", "device_id": "box"}])
        report = self.fx.validate(allow_new_gear=True)
        self.assertIn("UNIT_PROPOSED", codes(report, "warning"))
        self.assertEqual(report.suggested_inventory_entries[0]["device_id"], "box")
        self.assertFalse(report.suggested_inventory_entries[0]["owned"])

    def test_an_unowned_unit_is_info_and_never_blocks(self):
        """Absence is a fact about the room: reported, priced, and it never reddens a run."""
        self.fx.device("box", device())
        self.fx.inventory([unit("a_1", "box", owned=False)])
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        self.assertIn("UNIT_UNOWNED", codes(report, "info"))
        self.assertTrue(report.ok, "the rig is theoretical, not broken")
        self.assertEqual(report.warnings, [], "nothing about ownership is a warning to clear")

    def test_a_theoretical_rig_lists_a_priced_acquisition(self):
        self.fx.device("box", device("Wanted", economics={"price_tier": "budget_100_300"}))
        self.fx.inventory([unit("a_1", "box", owned=False)])
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        message = next(finding.message for finding in report.info if finding.code == "UNIT_UNOWNED")
        self.assertIn("theoretical", message)
        self.assertTrue(report.ok, "an acquisition candidate never blocks a theoretical rig")
        self.assertIn("EUR 100-300", report.acquisitions[0]["price_estimate"])

    def test_an_in_production_acquisition_quotes_msrp_not_used(self):
        self.fx.device(
            "box",
            device(
                "Wanted",
                economics={
                    "market_status": "in_production",
                    "msrp_eur": 899,
                    "typical_used_range_eur": [400, 600],
                },
            ),
        )
        self.fx.inventory([unit("a_1", "box", owned=False)])
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        self.assertIn("EUR 899 (new", report.acquisitions[0]["price_estimate"])

    def test_a_discontinued_acquisition_falls_back_to_the_used_range(self):
        self.fx.device(
            "box",
            device(
                "Wanted",
                economics={
                    "market_status": "discontinued_used_only",
                    "msrp_eur": 899,
                    "typical_used_range_eur": [400, 600],
                },
            ),
        )
        self.fx.inventory([unit("a_1", "box", owned=False)])
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        self.assertIn("EUR 400-600 (used", report.acquisitions[0]["price_estimate"])

    def test_missing_inventory_is_an_error(self):
        self.fx.device("box", device())
        self.fx.setup([{"unit_id": "a_1"}])
        report = self.fx.validate()
        self.assertIn("INVENTORY_MISSING", codes(report, "error"))

    def test_missing_setup_is_an_error(self):
        self.fx.device("box", device())
        self.fx.inventory([unit("a_1", "box")])
        report = self.fx.validate("does_not_exist")
        self.assertIn("SETUP_MISSING", codes(report, "error"))


class SettingTests(FixtureCase):
    def _rig(self, settings):
        document = device(
            "Settings box",
            configurable_settings=[{"id": "mode", "kind": "enum", "options": ["A", "B"], "default": "A"}],
        )
        self.fx.device("box", document)
        self.fx.inventory([unit("a_1", "box")])
        self.fx.setup([{"unit_id": "a_1", "settings": settings}])
        return self.fx.validate()

    def test_unknown_setting_is_an_error(self):
        report = self._rig({"nope": "A"})
        self.assertIn("SETTING_UNKNOWN", codes(report, "error"))

    def test_illegal_value_is_an_error(self):
        report = self._rig({"mode": "C"})
        self.assertIn("SETTING_VALUE_INVALID", codes(report, "error"))
        self.assertIn("options", report.errors[0].message)

    def test_channel_sharing_is_info_and_the_rig_passes(self):
        self.fx.device(
            "share_box",
            device(
                "Sharer",
                parts=[{"id": "t1", "label": "Track 1", "kind": "midi_part"}],
                part_settings=[{"id": "in_channel", "kind": "channel", "defaults": {"t1": "5"}}],
            ),
        )
        self.fx.inventory([unit("a_1", "share_box"), unit("b_1", "share_box")])
        self.fx.setup([{"unit_id": "a_1"}, {"unit_id": "b_1"}])
        report = self.fx.validate()
        self.assertTrue(report.ok)
        self.assertIn("CHANNEL_SHARED", codes(report, "info"))
        self.assertIn("shared ch 5", report.channel_map)


class RelationTests(FixtureCase):
    """A paired range (`less_than`) is a rig-level fact, so the validator owns it."""

    def _rig(self, settings):
        self.fx.device(
            "paired_box",
            device(
                "Paired",
                configurable_settings=[
                    {"id": "low", "kind": "int", "minimum": 0, "maximum": 127, "less_than": "high"},
                    {"id": "high", "kind": "int", "minimum": 0, "maximum": 127},
                ],
            ),
        )
        self.fx.inventory([unit("a_1", "paired_box")])
        self.fx.setup([{"unit_id": "a_1", "settings": settings}])
        return self.fx.validate()

    def test_an_ordered_pair_passes(self):
        report = self._rig({"low": 40, "high": 100})
        self.assertEqual(codes(report, "error"), [])

    def test_equal_values_are_rejected(self):
        report = self._rig({"low": 100, "high": 100})
        self.assertEqual(codes(report, "error"), ["SETTING_RELATION_INVALID"])
        self.assertIn("must stay below", report.errors[0].message)

    def test_inverted_values_are_rejected(self):
        report = self._rig({"low": 120, "high": 20})
        self.assertIn("SETTING_RELATION_INVALID", codes(report, "error"))

    def test_half_a_pair_is_not_judged(self):
        report = self._rig({"low": 120})
        self.assertEqual(codes(report, "error"), [], "the other half is floating, not wrong")


class GradedSettingTests(FixtureCase):
    """`SETTING_UNDECLARED` is grade × relevance (ARCHITECTURE §5/§8).

    A rig is asked for a value only when the setting decides whether something the
    rig uses reaches where it should - so a membership-only rig is never nagged, and
    a half-captured cabled rig is told exactly what it is missing, as info only.
    """

    def _rig(self, settings, *, connections=True, controls=False, grade="rig_critical", default=None):
        receiver_setting = {"id": "in_channel", "kind": "channel", "grade": grade}
        if default is not None:
            receiver_setting["default"] = default
        self.fx.device("source_box", device("Source", [port("midi_out", "out", "midi", "din_5")]))
        self.fx.device(
            "target_box",
            device("Target", [port("midi_in", "in", "midi", "din_5")], configurable_settings=[receiver_setting]),
        )
        self.fx.inventory([unit("src_1", "source_box"), unit("dst_1", "target_box")])
        participants = [{"unit_id": "src_1"}, {"unit_id": "dst_1", "settings": settings}]
        if controls:
            participants[0]["controls"] = [{"bank": 1, "knob": 1, "channel": 1, "cc": 74}]
        links = (
            [{"id": "c1", "from": "src_1.midi_out", "to": "dst_1.midi_in", "signal": "midi"}] if connections else []
        )
        self.fx.setup(participants, connections=links)
        return self.fx.validate()

    def test_a_relevant_gap_is_reported_as_info(self):
        report = self._rig({})
        self.assertIn("SETTING_UNDECLARED", codes(report, "info"))
        self.assertEqual(codes(report, "error"), [])
        self.assertEqual(codes(report, "warning"), [], "a missing value is a question, not a fault")
        self.assertTrue(report.ok)

    def test_an_uncabled_participant_is_never_nagged(self):
        report = self._rig({}, connections=False)
        self.assertNotIn("SETTING_UNDECLARED", codes(report, "info"))

    def test_a_setting_grade_never_nags(self):
        report = self._rig({}, grade="setting")
        self.assertNotIn("SETTING_UNDECLARED", codes(report, "info"))

    def test_a_documented_default_is_not_a_gap(self):
        report = self._rig({}, default="1")
        self.assertNotIn("SETTING_UNDECLARED", codes(report, "info"))

    def test_capturing_the_value_clears_it(self):
        report = self._rig({"in_channel": 1})
        self.assertNotIn("SETTING_UNDECLARED", codes(report, "info"))

    def test_the_gap_names_the_unit_and_the_setting(self):
        report = self._rig({})
        gap = next(finding for finding in report.info if finding.code == "SETTING_UNDECLARED")
        self.assertEqual(gap.unit_id, "dst_1")
        self.assertEqual(gap.setting, "in_channel")


class CcReceptionTests(FixtureCase):
    """CC reception is relevant only when the rig actually carries a controller map."""

    def _rig(self, *, controls):
        self.fx.device(
            "box_a",
            device(
                "A",
                [port("midi_out", "out", "midi", "din_5")],
                configurable_settings=[{"id": "rcv_cc", "kind": "bool", "grade": "rig_critical", "affects": ["cc_reception"]}],
            ),
        )
        self.fx.device("box_b", device("B", [port("midi_in", "in", "midi", "din_5")]))
        self.fx.inventory([unit("a_1", "box_a"), unit("b_1", "box_b")])
        sender = {"unit_id": "a_1"}
        if controls:
            sender["controls"] = [{"bank": 1, "knob": 1, "channel": 1, "cc": 74}]
        self.fx.setup(
            [sender, {"unit_id": "b_1"}],
            connections=[{"id": "c1", "from": "b_1.midi_in", "to": "a_1.midi_out", "signal": "midi"}],
        )
        return self.fx.validate()

    def test_a_controller_map_makes_cc_reception_relevant(self):
        self.assertIn("SETTING_UNDECLARED", codes(self._rig(controls=True), "info"))

    def test_no_controller_map_means_no_question(self):
        self.assertNotIn("SETTING_UNDECLARED", codes(self._rig(controls=False), "info"))


class GradeSchemaTests(unittest.TestCase):
    """A graded setting must say where it bites, or it could never be judged relevant."""

    def test_rig_critical_needs_affects_or_a_channel(self):
        from schema import ConfigurableSetting

        with self.assertRaises(ValueError):
            ConfigurableSetting(id="mystery", kind="bool", grade="rig_critical")
        ConfigurableSetting(id="chan", kind="channel", grade="rig_critical")
        ConfigurableSetting(id="cc_in", kind="bool", grade="rig_critical", affects=["cc_reception"])

    def test_the_default_grade_is_setting(self):
        from schema import ConfigurableSetting

        self.assertEqual(ConfigurableSetting(id="x", kind="bool").grade, "setting")


if __name__ == "__main__":
    unittest.main()
