"""The rig writer: canonical text, a guard against making a rig worse, and no partial files.

Phase 4, slice 1b (ROADMAP.md). `setupfile.py` is the only module that writes a rig, so it
carries three promises worth pinning: the file is the schema model, adding one cable changes
one line, and a write can never introduce an error or overwrite a newer file.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import difflib
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

import setupfile
from schema import SetupConfiguration, SetupConnection, SetupParticipant
from validation import validate_setup

ROOT = Path(__file__).resolve().parents[1]
RIGS = ("fsh_live", "fsh_live_2", "current_studio")


def rig_root(directory: str) -> Path:
    """A throwaway repository root with every class and the three rigs, so writes stay in temp."""
    root = Path(directory)
    (root / "setups").mkdir()
    (root / "devices").mkdir()
    shutil.copy(ROOT / "inventory.yaml", root / "inventory.yaml")
    for path in (ROOT / "devices").glob("*.yaml"):
        shutil.copy(path, root / "devices" / path.name)
    for setup_id in RIGS:
        shutil.copy(ROOT / "setups" / f"{setup_id}.yaml", root / "setups" / f"{setup_id}.yaml")
    return root


def _next_id(prefix: str, taken: set[str]) -> str:
    numbers = [
        int(item.split("_")[-1])
        for item in taken
        if item.startswith(f"{prefix}_") and item.split("_")[-1].isdigit()
    ]
    candidate = max(numbers, default=0) + 1
    while f"{prefix}_{candidate}" in taken:
        candidate += 1
    return f"{prefix}_{candidate}"


def with_connection(setup: SetupConfiguration) -> SetupConfiguration:
    """A candidate rig with one extra legal cable: the Octatrack's free cue out into a free TS input."""
    taken = {connection.id for connection in setup.connections}
    extra = SetupConnection(
        id=_next_id("audio", taken),
        signal="audio",
        **{"from": "octatrack_1.cue_out_l", "to": "l6max_1.input_6_l"},
    )
    return setup.model_copy(update={"connections": [*setup.connections, extra]})


class CanonicalFormTests(unittest.TestCase):
    """What the file looks like - the part a human has to read in a diff."""

    def test_the_three_real_rigs_are_exactly_what_the_writer_produces(self):
        for setup_id in RIGS:
            with self.subTest(setup=setup_id):
                path = ROOT / "setups" / f"{setup_id}.yaml"
                setup, _stamp = setupfile.load(path)
                self.assertEqual(
                    path.read_text(encoding="utf-8"),
                    setupfile.render(setup),
                    f"setups/{setup_id}.yaml is not canonical - run `python setupfile.py --setup {setup_id} --write`",
                )

    def test_render_reloads_to_the_same_rig(self):
        for setup_id in RIGS:
            with self.subTest(setup=setup_id):
                setup, _stamp = setupfile.load(ROOT / "setups" / f"{setup_id}.yaml")
                reloaded = SetupConfiguration.model_validate(yaml.safe_load(setupfile.render(setup)))
                self.assertEqual(
                    setupfile.document(reloaded), setupfile.document(setup), "the text lost a fact"
                )

    def test_line_1_is_the_schema_comment(self):
        setup, _stamp = setupfile.load(ROOT / "setups" / "fsh_live.yaml")
        self.assertEqual(setupfile.render(setup).splitlines()[0], setupfile.SCHEMA_COMMENT)

    def test_a_compact_rig_stays_compact(self):
        setup, _stamp = setupfile.load(ROOT / "setups" / "fsh_live.yaml")
        lines = setupfile.render(setup).splitlines()
        self.assertLess(len(lines), 400, "a writer that expands every control is not usable")
        self.assertEqual(
            sum(1 for line in lines if "- {bank:" in line), 122, "one line per Drehbank knob"
        )

    def test_settings_stay_a_block_while_a_connection_stays_one_line(self):
        setup, _stamp = setupfile.load(ROOT / "setups" / "fsh_live.yaml")
        lines = setupfile.render(setup).splitlines()
        index = next(i for i, line in enumerate(lines) if line.strip() == "settings:")
        self.assertTrue(lines[index + 1].startswith("    "), "settings are one delta per line")
        self.assertTrue(any(line.startswith("  - {id: midi_1,") for line in lines))

    def test_each_signal_group_gets_a_heading(self):
        setup, _stamp = setupfile.load(ROOT / "setups" / "fsh_live.yaml")
        lines = setupfile.render(setup).splitlines()
        headings = [line.strip() for line in lines if line.strip().startswith("# --- ")]
        self.assertEqual(headings, ["# --- midi", "# --- audio"])

    def test_adding_one_connection_changes_exactly_one_line(self):
        """The promise that makes GUI editing reviewable: no reformat, no reshuffle."""
        setup, _stamp = setupfile.load(ROOT / "setups" / "fsh_live.yaml")
        before = setupfile.render(setup).splitlines()
        after = setupfile.render(with_connection(setup)).splitlines()
        diff = [line for line in difflib.unified_diff(before, after, lineterm="", n=0)]
        changed = [line for line in diff if line.startswith(("+", "-")) and not line.startswith(("+++", "---"))]
        self.assertEqual(len(changed), 1, f"one cable should be one line, got {changed}")
        self.assertIn("audio_13", changed[0])


class WriteGuardTests(unittest.TestCase):
    """A write may never make a rig worse - and never has to fix one that already is."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        self.path = self.root / "setups" / "fsh_live.yaml"

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_write_that_would_add_an_error_is_refused_and_writes_nothing(self):
        before, stamp = setupfile.load(self.path)
        original = self.path.read_bytes()
        after = before.model_copy(
            update={
                "connections": [
                    *before.connections,
                    SetupConnection(
                        id="audio_999",
                        signal="audio",
                        **{"from": "samples_1.main_out_l", "to": "octatrack_1.main_out_l"},
                    ),
                ]
            }
        )
        with self.assertRaises(setupfile.SetupFileError) as caught:
            setupfile.write(self.path, before, after, root=self.root, expected_mtime=stamp)
        self.assertIn("DIRECTION_INVALID", str(caught.exception))
        self.assertEqual(self.path.read_bytes(), original, "a refused write touches nothing")

    def test_adding_an_unowned_unit_is_allowed_and_the_rig_is_theoretical(self):
        """No flag to flip: a machine in the inventory may be added, and the rig says it is theoretical."""
        before, stamp = setupfile.load(self.path)
        after = before.model_copy(
            update={"participants": [*before.participants, SetupParticipant(unit_id="mpc_1")]}
        )
        setupfile.write(self.path, before, after, root=self.root, expected_mtime=stamp)
        reloaded, _stamp = setupfile.load(self.path)
        self.assertIn("mpc_1", [participant.unit_id for participant in reloaded.participants])
        report = validate_setup("fsh_live", root=self.root)
        self.assertFalse(report.errors, "absence is not an error")
        self.assertIn("UNIT_UNOWNED", {finding.code for finding in report.info})

    def test_a_rig_that_is_already_red_can_still_be_edited(self):
        """The guard refuses *new* errors only: a rig somebody broke by hand stays editable."""
        path = self.root / "setups" / "fsh_live_2.yaml"
        before, _stamp = setupfile.load(path)
        # Break it by hand: two outputs joined. The guard would refuse to add this now,
        # which is exactly why `save` (unguarded) is the tool for staging a red fixture.
        broken = before.model_copy(
            update={
                "connections": [
                    *before.connections,
                    SetupConnection(
                        id="audio_999",
                        signal="audio",
                        **{"from": "samples_1.main_out_l", "to": "octatrack_1.main_out_l"},
                    ),
                ]
            }
        )
        setupfile.save(path, broken)
        self.assertEqual(
            {finding.code for finding in validate_setup("fsh_live_2", root=self.root).errors},
            {"DIRECTION_INVALID"},
            "the fixture is red",
        )

        staged, stamp = setupfile.load(path)
        setupfile.write(path, staged, with_connection(staged), root=self.root, expected_mtime=stamp)
        after = validate_setup("fsh_live_2", root=self.root)
        self.assertEqual(
            {finding.code for finding in after.errors},
            {"DIRECTION_INVALID"},
            "the edit neither fixed the rig nor added an error",
        )

    def test_an_unrelated_legal_edit_is_allowed_on_a_green_rig(self):
        before, stamp = setupfile.load(self.path)
        setupfile.write(self.path, before, with_connection(before), root=self.root, expected_mtime=stamp)
        reloaded, _stamp = setupfile.load(self.path)
        self.assertEqual(len(reloaded.connections), len(before.connections) + 1)
        self.assertFalse(validate_setup("fsh_live", root=self.root).errors)


class SaveTests(unittest.TestCase):
    """Atomic, and honest about a file that moved underneath the session."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        self.path = self.root / "setups" / "fsh_live.yaml"

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_save_is_canonical_keeps_the_facts_and_leaves_no_temporary_file(self):
        before, stamp = setupfile.load(self.path)
        setupfile.save(self.path, before, expected_mtime=stamp)
        self.assertTrue(self.path.read_text(encoding="utf-8").startswith(setupfile.SCHEMA_COMMENT))
        self.assertEqual([path.name for path in self.path.parent.glob("*.tmp")], [])
        again, _stamp = setupfile.load(self.path)
        self.assertEqual(setupfile.document(again), setupfile.document(before))

    def test_a_file_that_moved_since_it_was_read_is_not_overwritten(self):
        before, stamp = setupfile.load(self.path)
        os.utime(self.path, (stamp + 10, stamp + 10))
        edited = self.path.read_bytes()
        with self.assertRaises(setupfile.SetupFileChanged):
            setupfile.save(self.path, before, expected_mtime=stamp)
        self.assertEqual(self.path.read_bytes(), edited, "the other edit survived")

    def test_the_cli_reports_and_rewrites_a_non_canonical_rig(self):
        self.path.write_text(self.path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        self.assertEqual(setupfile.main(["--setup", "fsh_live", "--root", str(self.root), "--check"]), 1)
        self.assertEqual(setupfile.main(["--setup", "fsh_live", "--root", str(self.root), "--write"]), 0)
        self.assertEqual(setupfile.main(["--setup", "fsh_live", "--root", str(self.root), "--check"]), 0)


class EditOperationTests(unittest.TestCase):
    """The three edits a canvas makes, without HTTP: a cable, a machine, a removal."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        self.path = self.root / "setups" / "fsh_live.yaml"
        self.setup, self.stamp = setupfile.load(self.path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_legal_cable_gets_a_generated_id_and_the_sources_signal(self):
        candidate, connection = setupfile.add_connection(
            self.setup,
            from_endpoint="octatrack_1.cue_out_l",
            to_endpoint="l6max_1.input_6_l",
            cable="TS 1/4",
            length_cm=60,
            root=self.root,
        )
        self.assertEqual(connection.id, "audio_13", "ids continue the rig's own numbering")
        self.assertEqual(connection.signal, "audio", "the signal comes from the source port")
        setupfile.write(self.path, self.setup, candidate, root=self.root, expected_mtime=self.stamp)
        self.assertFalse(validate_setup("fsh_live", root=self.root).errors)

    def test_an_illegal_cable_is_refused_with_its_code(self):
        with self.assertRaises(setupfile.SetupFileError) as caught:
            setupfile.add_connection(
                self.setup,
                from_endpoint="octatrack_1.cue_out_l",
                to_endpoint="samples_1.midi_in",
                root=self.root,
            )
        self.assertIn("SIGNAL_MISMATCH", str(caught.exception))

    def test_a_new_cable_takes_the_type_the_catalogue_implies(self):
        candidate, connection = setupfile.add_connection(
            self.setup,
            from_endpoint="octatrack_1.midi_thru",
            to_endpoint="drehbank_1.midi_in",
            root=self.root,
        )
        self.assertEqual(connection.cable, "5-pin DIN", "DIN to DIN is the catalogue's own answer")
        self.assertIsNone(connection.length_cm, "a length nobody measured is not written")
        # Not written here: this particular pair closes a MIDI loop in fsh_live, and the guard is
        # right to refuse it - the guard has its own tests, this one is about the cable.

    def test_a_pair_the_catalogue_does_not_model_saves_with_no_cable(self):
        _candidate, connection = setupfile.add_connection(
            self.setup,
            from_endpoint="octatrack_1.cue_out_l",
            to_endpoint="l6max_1.input_6_l",
            root=self.root,
        )
        self.assertIsNone(connection.cable, "no TS-to-TRS class exists, so nothing is guessed")

    def test_a_cable_can_be_retyped_and_measured(self):
        after = setupfile.update_connection(self.setup, "audio_1", cable="TRS 1/4", length_cm=100)
        connection = next(item for item in after.connections if item.id == "audio_1")
        self.assertEqual((connection.cable, connection.length_cm), ("TRS 1/4", 100))
        untouched = next(item for item in after.connections if item.id == "audio_2")
        self.assertEqual(untouched.cable, "TRS 1/4", "only the named cable changes")

    def test_a_length_the_schema_rejects_is_refused(self):
        with self.assertRaises(setupfile.SetupFileError):
            setupfile.update_connection(self.setup, "audio_1", length_cm=5)

    def test_a_cable_that_is_not_there_cannot_be_retyped(self):
        with self.assertRaises(setupfile.SetupFileError) as caught:
            setupfile.update_connection(self.setup, "audio_999", cable="TS 1/4")
        self.assertEqual(caught.exception.hint, {"reload": True})

    def test_a_cable_that_is_not_there_cannot_be_deleted(self):
        with self.assertRaises(setupfile.SetupFileError):
            setupfile.remove_connection(self.setup, "audio_999")

    def test_a_cabled_machine_needs_the_cascade(self):
        with self.assertRaises(setupfile.SetupFileError) as caught:
            setupfile.remove_participant(self.setup, "samples_1")
        self.assertIn("midi_3", str(caught.exception))

        candidate, removed = setupfile.remove_participant(self.setup, "samples_1", cascade=True)
        expected = sorted(
            connection.id
            for connection in self.setup.connections
            if connection.from_endpoint.startswith("samples_1.")
            or connection.to_endpoint.startswith("samples_1.")
        )
        self.assertEqual(sorted(removed), expected, "every cable touching the machine, and no other")
        self.assertNotIn("samples_1", [participant.unit_id for participant in candidate.participants])
        setupfile.write(self.path, self.setup, candidate, root=self.root, expected_mtime=self.stamp)
        self.assertFalse(validate_setup("fsh_live", root=self.root).errors)

    def test_removing_the_clock_master_clears_the_master(self):
        candidate, removed = setupfile.remove_participant(self.setup, "octatrack_1", cascade=True)
        self.assertTrue(removed)
        self.assertIsNotNone(candidate.timebase)
        self.assertIsNone(candidate.timebase.master, "a master that is not a participant is invalid")
        setupfile.write(self.path, self.setup, candidate, root=self.root, expected_mtime=self.stamp)
        self.assertFalse(
            [finding for finding in validate_setup("fsh_live", root=self.root).errors if "master" in finding.code.lower()]
        )

    def test_an_unowned_unit_can_be_added_and_the_rig_becomes_theoretical(self):
        self.assertNotIn(
            "UNIT_UNOWNED",
            {finding.code for finding in validate_setup("fsh_live", root=self.root).info},
            "the fixture starts with every machine in the room",
        )
        candidate = setupfile.add_participant(self.setup, "mpc_1", root=self.root)
        setupfile.write(self.path, self.setup, candidate, root=self.root, expected_mtime=self.stamp)
        report = validate_setup("fsh_live", root=self.root)
        self.assertFalse(report.errors, "adding absent gear is never refused")
        self.assertIn("UNIT_UNOWNED", {finding.code for finding in report.info})

    def test_a_class_without_a_unit_cannot_be_added(self):
        with self.assertRaises(setupfile.SetupFileError) as caught:
            setupfile.add_participant(self.setup, "cme_h12midi_pro", root=self.root)
        self.assertIn("not a unit in inventory.yaml", str(caught.exception))

    def test_the_same_machine_cannot_be_added_twice(self):
        with self.assertRaises(setupfile.SetupFileError) as caught:
            setupfile.add_participant(self.setup, "l6max_1", root=self.root)
        self.assertIn("already part of", str(caught.exception))


class SettingEditTests(unittest.TestCase):
    """A settings edit is a delta: only the rig's own values are stored, never a class default."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        self.path = self.root / "setups" / "fsh_live.yaml"
        self.setup, self.stamp = setupfile.load(self.path)

    def tearDown(self):
        self._tmp.cleanup()

    def participant(self, setup: SetupConfiguration, unit_id: str) -> SetupParticipant:
        return next(item for item in setup.participants if item.unit_id == unit_id)

    def test_a_legal_channel_moves_only_the_named_lane(self):
        after = setupfile.set_setting(self.setup, "samples_1", "t1.in_channel", 9, root=self.root)
        settings = self.participant(after, "samples_1").settings
        self.assertEqual(settings["t1.in_channel"], 9)
        self.assertEqual(settings["t2.in_channel"], 2, "only the named setting moves")
        setupfile.write(self.path, self.setup, after, root=self.root, expected_mtime=self.stamp)
        self.assertFalse(validate_setup("fsh_live", root=self.root).errors)

    def test_null_removes_an_override_and_leaves_the_default_to_the_class(self):
        after = setupfile.set_setting(self.setup, "samples_1", "out_pol", None, root=self.root)
        self.assertNotIn("out_pol", self.participant(after, "samples_1").settings)

    def test_a_value_equal_to_the_factory_default_is_not_stored(self):
        """The Wavestation's documented MIDI channel default is 16; a rig that says 16 stores nothing."""
        probe = SetupConfiguration(
            setup_id="probe",
            name="Probe",
            participants=[SetupParticipant(unit_id="wavestation_ex_1")],
        )
        after = setupfile.set_setting(probe, "wavestation_ex_1", "midi_channel", 16, root=self.root)
        self.assertNotIn("midi_channel", self.participant(after, "wavestation_ex_1").settings)
        changed = setupfile.set_setting(probe, "wavestation_ex_1", "midi_channel", 3, root=self.root)
        self.assertEqual(self.participant(changed, "wavestation_ex_1").settings["midi_channel"], 3)

    def test_a_bool_is_stored_in_the_panels_own_vocabulary(self):
        after = setupfile.set_setting(self.setup, "l6max_1", "ch1.phantom", True, root=self.root)
        self.assertEqual(self.participant(after, "l6max_1").settings["ch1.phantom"], "on")

    def test_an_unknown_setting_lane_or_value_is_refused(self):
        for key, value in (
            ("no_such_setting", "x"),
            ("t9.in_channel", 1),
            ("ch5.phantom", "on"),
            ("midi_out_mode", "Nope"),
        ):
            with self.subTest(key=key):
                with self.assertRaises(setupfile.SetupFileError):
                    setupfile.set_setting(self.setup, "l6max_1", key, value, root=self.root)

    def test_a_unit_that_is_not_a_participant_cannot_be_configured(self):
        with self.assertRaises(setupfile.SetupFileError):
            setupfile.set_setting(self.setup, "ur824_1", "midi_channel", 1, root=self.root)

    def test_a_value_that_crosses_a_paired_range_is_refused_by_the_write_guard(self):
        probe = SetupConfiguration(
            setup_id="probe",
            name="Probe",
            participants=[
                SetupParticipant(unit_id="nord_modular_rack_1", settings={"vel_scale_max": 100})
            ],
        )
        after = setupfile.set_setting(
            probe, "nord_modular_rack_1", "vel_scale_min", 110, root=self.root
        )
        path = self.root / "setups" / "probe.yaml"
        with self.assertRaises(setupfile.SetupFileError):
            setupfile.write(path, probe, after, root=self.root)
        self.assertFalse(path.exists(), "a refused write writes nothing")


class RemovalTests(unittest.TestCase):
    """A removal is never blocked: unplugging something is how you fix a rig."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        self.path = self.root / "setups" / "fsh_live.yaml"
        self.setup, self.stamp = setupfile.load(self.path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_removal_does_not_go_through_the_guard(self):
        after = setupfile.remove_connection(self.setup, "midi_1")
        with mock.patch.object(setupfile, "write", side_effect=AssertionError("guarded write")):
            written, report = setupfile.remove(self.path, after, root=self.root, expected_mtime=self.stamp)
        self.assertTrue(written.is_file())
        self.assertEqual(report.errors, [], "the report describes the smaller rig, it does not block it")


if __name__ == "__main__":
    unittest.main()

