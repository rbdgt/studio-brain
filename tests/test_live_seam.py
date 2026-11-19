"""The live validation seam: an unsaved rig is judged by the same validator.

Roadmap phase 1. `validate_configuration()` accepts objects (no files, no
writes) and `port_link_ok()` answers "may this cable go here?" without building
a rig. The contract these tests pin is that both agree with the file-based path:
one validator, two entry points.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

from schema import DeviceDefinition, InventoryUnit, SetupConfiguration
from validation import (
    load_device_classes,
    load_inventory,
    port_link_ok,
    validate_configuration,
    validate_setup,
)


def port(port_id, direction, signal, connector, level=None):
    entry = {"id": port_id, "label": port_id.upper(), "dir": direction, "signal": signal, "connector": connector}
    if level:
        entry["level"] = level
    return entry


def device(model="Test Box", ports=(), **extra):
    document = {"identity": {"manufacturer": "test", "model": model}, "ports": list(ports)}
    document.update(extra)
    return DeviceDefinition.model_validate(document)


def setup_document(participants, connections=None, setup_id="live"):
    document = {
        "schema_version": "1.0",
        "setup_id": setup_id,
        "name": setup_id,
        "participants": participants,
    }
    if connections is not None:
        document["connections"] = connections
    return document


def unit(unit_id, device_id, owned=True):
    return InventoryUnit(unit_id=unit_id, device_id=device_id, owned=owned)


def codes(findings):
    return sorted(finding.code for finding in findings)


class InMemoryTests(unittest.TestCase):
    """A rig that only exists as objects must be judged exactly like a saved one."""

    PARTICIPANTS = [{"unit_id": "src_1"}, {"unit_id": "dst_1"}]
    CONNECTIONS = [
        {"id": "c1", "signal": "midi", "from": "src_1.midi_out", "to": "dst_1.midi_in", "cable": "5-pin DIN"}
    ]

    def setUp(self):
        self.devices = {
            "source_box": device("Source", [port("midi_out", "out", "midi", "din_5")]),
            "target_box": device("Target", [port("midi_in", "in", "midi", "din_5")]),
        }
        self.units = {"src_1": unit("src_1", "source_box"), "dst_1": unit("dst_1", "target_box")}

    def _setup(self, participants=None, connections=None):
        return SetupConfiguration.model_validate(
            setup_document(participants or self.PARTICIPANTS, connections or self.CONNECTIONS)
        )

    def test_an_unsaved_rig_is_judged_without_touching_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = sorted(p.name for p in root.iterdir())
            report = validate_configuration(self._setup(), self.devices, self.units)
            self.assertEqual(sorted(p.name for p in root.iterdir()), before, "the in-memory path writes nothing")
        self.assertEqual(report.setup_id, "live")
        self.assertTrue(report.ok)
        self.assertEqual(codes(report.errors), [])

    def test_findings_stay_machine_addressable(self):
        setup = self._setup(
            participants=[
                {"unit_id": "src_1", "settings": {"not_a_setting": 3}},
                {"unit_id": "ghost_1"},
                {"unit_id": "dst_1"},
            ],
            connections=[{"id": "c9", "signal": "midi", "from": "src_1.nope", "to": "dst_1.midi_in"}],
        )
        report = validate_configuration(setup, self.devices, self.units)

        unknown_setting = next(f for f in report.errors if f.code == "SETTING_UNKNOWN")
        self.assertEqual((unknown_setting.unit_id, unknown_setting.setting), ("src_1", "not_a_setting"))

        missing_unit = next(f for f in report.errors if f.code == "UNIT_NOT_IN_POOL")
        self.assertEqual(missing_unit.unit_id, "ghost_1")

        unknown_port = next(f for f in report.errors if f.code == "ENDPOINT_UNKNOWN_PORT")
        self.assertEqual((unknown_port.connection_id, unknown_port.unit_id), ("c9", "src_1"))

    def test_the_two_entry_points_produce_the_same_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "devices").mkdir()
            (root / "setups").mkdir()
            for device_id, document in self.devices.items():
                (root / "devices" / f"{device_id}.yaml").write_text(
                    yaml.safe_dump(document.model_dump(by_alias=True), sort_keys=False), encoding="utf-8"
                )
            (root / "inventory.yaml").write_text(
                yaml.safe_dump(
                    {"schema_version": "1.0", "units": [u.model_dump() for u in self.units.values()]},
                    sort_keys=False,
                ),
                encoding="utf-8",
            )
            (root / "setups" / "live.yaml").write_text(
                yaml.safe_dump(setup_document(self.PARTICIPANTS, self.CONNECTIONS), sort_keys=False),
                encoding="utf-8",
            )

            from_file = validate_setup("live", root=root)
            devices, _ = load_device_classes(root)
            inventory, _ = load_inventory(root)
            from_objects = validate_configuration(
                self._setup(), devices, {loaded.unit_id: loaded for loaded in inventory.units}
            )

        self.assertEqual(from_objects.to_dict(), from_file.to_dict())
        self.assertTrue(from_file.ok and from_objects.ok)


class PortLinkTests(unittest.TestCase):
    """`port_link_ok` must answer like the validator, for one candidate cable."""

    def setUp(self):
        self.out = device("Source", [port("midi_out", "out", "midi", "din_5")])
        self.inp = device("Target", [port("midi_in", "in", "midi", "din_5")])

    def test_a_legal_pair_is_ok(self):
        verdict = port_link_ok(self.out, "midi_out", self.inp, "midi_in")
        self.assertTrue(verdict.ok)
        self.assertEqual(verdict.error_codes, [])
        self.assertIn(
            "MIDI_POLARITY_AGNOSTIC",
            verdict.codes,
            "DIN-DIN says nothing about TRS polarity - the validator reports that as info too",
        )

    def test_a_signal_mismatch_is_an_error(self):
        audio = device("Mixer", [port("main_out", "out", "audio", "trs_1_4", "+4dBu")])
        verdict = port_link_ok(audio, "main_out", self.inp, "midi_in")
        self.assertFalse(verdict.ok)
        self.assertIn("SIGNAL_MISMATCH", verdict.codes)

    def test_out_to_out_is_an_error(self):
        other_out = device("Other", [port("midi_out", "out", "midi", "din_5")])
        verdict = port_link_ok(self.out, "midi_out", other_out, "midi_out")
        self.assertFalse(verdict.ok)
        self.assertIn("DIRECTION_INVALID", verdict.codes)

    def test_type_a_to_type_b_is_an_error(self):
        type_a = device("TypeA", [port("midi_out", "out", "midi", "trs_3_5_midi_a")])
        type_b = device("TypeB", [port("midi_in", "in", "midi", "trs_3_5_midi_b")])
        verdict = port_link_ok(type_a, "midi_out", type_b, "midi_in")
        self.assertFalse(verdict.ok)
        self.assertIn("MIDI_POLARITY_MISMATCH", verdict.codes)

    def test_an_unknown_port_is_an_error(self):
        verdict = port_link_ok(self.out, "no_such_port", self.inp, "midi_in")
        self.assertFalse(verdict.ok)
        self.assertIn("PORT_UNKNOWN", verdict.codes)

    def test_a_declared_adapter_downgrades_the_connector_finding(self):
        trs = device("Controller", [port("midi_out", "out", "midi", "trs_3_5_midi_a")])
        verdict = port_link_ok(trs, "midi_out", self.inp, "midi_in")
        self.assertIn("ADAPTER_REQUIRED", verdict.codes)
        declared = port_link_ok(trs, "midi_out", self.inp, "midi_in", cable="TRS to DIN adapter")
        self.assertNotIn("ADAPTER_REQUIRED", declared.codes)
        self.assertIn("ADAPTER_DECLARED", declared.codes)
        self.assertTrue(declared.ok, "a declared adapter is legal")

    def _rig(self, device_a, port_a, device_b, port_b):
        devices = {"a_box": device_a, "b_box": device_b}
        units = {"a_1": unit("a_1", "a_box"), "b_1": unit("b_1", "b_box")}
        setup = SetupConfiguration.model_validate(
            setup_document(
                [{"unit_id": "a_1"}, {"unit_id": "b_1"}],
                [{"id": "c1", "signal": port_a.signal, "from": f"a_1.{port_a.id}", "to": f"b_1.{port_b.id}"}],
            )
        )
        return validate_configuration(setup, devices, units)

    def test_the_verdict_agrees_with_the_validator_on_every_pair(self):
        cases = [
            ("legal", self.out, self.inp),
            ("signal", device("Mixer", [port("main_out", "out", "audio", "trs_1_4")]), self.inp),
            ("direction", self.out, device("Other", [port("midi_out", "out", "midi", "din_5")])),
            (
                "polarity",
                device("TypeA", [port("midi_out", "out", "midi", "trs_3_5_midi_a")]),
                device("TypeB", [port("midi_in", "in", "midi", "trs_3_5_midi_b")]),
            ),
        ]
        for label, device_a, device_b in cases:
            with self.subTest(case=label):
                port_a = device_a.ports[0]
                port_b = device_b.ports[0]
                report = self._rig(device_a, port_a, device_b, port_b)
                verdict = port_link_ok(device_a, port_a.id, device_b, port_b.id)
                self.assertEqual(verdict.error_codes, codes(report.errors))
                self.assertEqual(verdict.ok, report.ok)


if __name__ == "__main__":
    unittest.main()
