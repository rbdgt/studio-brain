"""A class says what it cannot say: `notes.summary` / `cautions` / `limitations` (item 104).

`quirks_and_gotchas` held **291 entries across all 27 classes** and reached no reader: `runbook.py`,
`graph.py` and `validation.py` never touched it. Item 104(c) recorded "5 entries exist in one file",
which was a mismeasurement; these tests count what is actually there, so a migration that drops an
entry fails here rather than going quiet.

The field is retired, not deprecated: the model *refuses* the old key by name, because a tolerated
extra would leave a class that looks documented and prints nothing.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import yaml
from pydantic import ValidationError

import runbook
from schema import ClassNotes, DeviceDefinition

ROOT = Path(__file__).resolve().parents[1]
DEVICES = ROOT / "devices"
#: What the migration moved on 2026-12-04: 291 entries minus the 3 template lines in `_example.yaml`.
MIGRATED_CAUTIONS = 288
#: What the comment audit added on 2026-12-04 (item 107): 71 prose lines -> 8 cautions + 18 limitations.
#: `MIGRATED_CAUTIONS` stays the floor ("nothing from the old block was lost"); these two are today's
#: ledger. Onboarding a class adds its own notes, so its author bumps them in the same commit
#: (item 111: `sherman_filterbank_2` added 9 cautions and 8 limitations; item 112: `steinberg_cc121`
#: added 9 cautions and 5 limitations; item 113: `native_instruments_traktor_kontrol_x1` added 8 and 5;
#: item 115: `kawai_k1m` added 9 and 5; item 116: `roland_xp_50` added 13 and 6; item 117: `casio_cz_1`
#: added 11 and 8; item 118: `access_virus_a` added 10 and 8; item 119: `behringer_model_d` added 11 and 8;
#: item 120: `behringer_wasp` added 12 and 8; item 121 corrected that class without changing the counts;
#: item 122: `behringer_cat` added 10 and 8; item 123: `behringer_neutron` added 10 and 8; item 125:
#: `behringer_arp_2600_gray_meanie` added 11 and 10).
#: Dropping an entry from an existing class makes the total fall,
#: which is exactly the failure these numbers exist to catch.
ADJUDICATED_CAUTIONS = 419
ADJUDICATED_LIMITATIONS = 105

MINIMAL = {
    "identity": {"manufacturer": "ACME", "model": "Thing"},
    "ports": [{"id": "midi_in", "label": "MIDI IN", "dir": "in", "signal": "midi", "connector": "din_5"}],
}


def classes():
    return sorted(path for path in DEVICES.glob("*.yaml") if not path.name.startswith("_"))


def notes_of(path):
    document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return document.get("notes")


class MigrationTests(unittest.TestCase):
    def test_every_retired_entry_survived_as_a_caution(self):
        total = sum(len((notes_of(path) or {}).get("cautions") or []) for path in classes())
        self.assertGreaterEqual(total, MIGRATED_CAUTIONS, "an entry was lost moving quirks_and_gotchas")
        self.assertEqual(ADJUDICATED_CAUTIONS, total, "the comment audit changed the caution count")
        for path in classes():
            with self.subTest(device=path.stem):
                self.assertTrue(
                    (notes_of(path) or {}).get("cautions"),
                    f"{path.name} declares no cautions - did its quirks block get dropped?",
                )

    def test_the_audit_left_limitations_populated(self):
        """`limitations` was 0 before item 107; the audit is what fills it."""
        total = sum(len((notes_of(path) or {}).get("limitations") or []) for path in classes())
        self.assertEqual(ADJUDICATED_LIMITATIONS, total)

    def test_no_prose_comment_survives(self):
        """The precondition of item 106(b): canonicalising must not destroy unaudited prose."""
        for path in classes():
            with self.subTest(device=path.stem):
                comments = [
                    line
                    for line in path.read_text(encoding="utf-8").splitlines()
                    if line.lstrip().startswith("#")
                ]
                self.assertEqual(1, len(comments), "line 1 is the only comment a real class may carry")
                self.assertTrue(comments[0].startswith("# yaml-language-server"))

    def test_no_class_declares_the_retired_field(self):
        # The key, not the word: `_example.yaml` names it in a comment to explain the retirement.
        for path in sorted(DEVICES.glob("*.yaml")):
            with self.subTest(device=path.stem):
                document = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
                self.assertNotIn("quirks_and_gotchas", document)

    def test_the_template_documents_all_three_slots(self):
        notes = notes_of(DEVICES / "_example.yaml")
        self.assertEqual(["summary", "cautions", "limitations"], list(notes))
        self.assertTrue(notes["summary"] and notes["cautions"] and notes["limitations"])

    def test_a_scope_header_became_a_summary(self):
        notes = notes_of(DEVICES / "roland_tr_626.yaml")
        self.assertIn("manuals/roland_tr_626.md", notes["summary"])
        # The comment block that carried this is gone: the field is the home now.
        text = (DEVICES / "roland_tr_626.yaml").read_text(encoding="utf-8")
        self.assertNotIn("# Class file: what a Roland TR-626", text)


class NoActiveValueTests(unittest.TestCase):
    """A class describes options, never the state a machine is in right now (`.clinerules` rule 4).

    The 2026-12-12 audit found `zoom_l6max.yaml` reporting "(currently OFF)" and "(current
    setting)" in a port note, while the same class said "Factory default not stated" about that
    very option - so a reader could not tell a documented default from an owner-observed state,
    and a rig could inherit a value nobody had recorded.

    Only the parenthetical shapes are refused. `whichever track is currently active` is a manual
    fact about behaviour (the AUTO channel addresses whatever lane is active), not a claim about
    what this unit is set to, and four classes say it for exactly that reason.
    """

    #: A parenthetical that reports the state as it is *now*: a current value belongs to a setup.
    STATE_CLAIMS = (
        re.compile(r"\(currently\b"),
        re.compile(r"\((?:the )?current (?:setting|value|state)\)"),
        re.compile(r"\bcurrently set to\b"),
        re.compile(r"\bis now set\b"),
    )

    def test_no_class_reports_the_state_a_machine_is_in(self):
        for path in classes():
            text = path.read_text(encoding="utf-8")
            for pattern in self.STATE_CLAIMS:
                found = pattern.search(text)
                with self.subTest(device=path.stem, shape=pattern.pattern):
                    self.assertIsNone(
                        found,
                        f"{path.name} records an active value ({found.group(0) if found else ''}); "
                        "what a rig needs belongs to setups/<setup_id>.yaml - describe the option, "
                        "not the state it is in",
                    )


class ShapeTests(unittest.TestCase):
    def test_the_retired_field_is_refused_by_name(self):
        with self.assertRaises(ValidationError) as caught:
            DeviceDefinition.model_validate({**MINIMAL, "quirks_and_gotchas": ["one"]})
        self.assertIn("notes.cautions", str(caught.exception))
        self.assertIn("notes.limitations", str(caught.exception))

    def test_a_misspelled_slot_is_refused(self):
        with self.assertRaises(ValidationError):
            ClassNotes.model_validate({"caution": ["a typo that would swallow a warning"]})

    def test_an_empty_block_is_legal_and_omittable(self):
        self.assertIsNone(DeviceDefinition.model_validate(MINIMAL).notes)
        empty = DeviceDefinition.model_validate({**MINIMAL, "notes": {}})
        self.assertEqual((empty.notes.summary, empty.notes.cautions), (None, []))

    def test_every_class_validates(self):
        for path in sorted(DEVICES.glob("*.yaml")):
            with self.subTest(device=path.stem):
                DeviceDefinition.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


class RenderingTests(unittest.TestCase):
    """The whole point of the change: the prose reaches a reader."""

    def setUp(self):
        self.book = runbook.build_runbook("setups/_example_desk.yaml", root=ROOT)

    def test_a_caution_is_printed_on_the_machine_card(self):
        markdown = runbook.render_markdown(self.book)
        self.assertIn("**Cautions**", markdown)
        self.assertIn("PSU-3c", markdown, "a supply warning must reach the sheet")
        self.assertIn("<h4>Cautions</h4>", runbook.render_html(self.book))

    def test_a_summary_heads_the_class_card(self):
        card = runbook.render_device_card("roland_tr_626", root=ROOT)
        self.assertIn("manuals/roland_tr_626.md", card)
        self.assertIn("## Cautions", card)

    def test_no_class_prose_leaks_into_the_finding_appendix(self):
        """Appendix D stays the validator's: a class caution is not a finding about this rig."""
        appendix = runbook.render_markdown(self.book).split("## Appendix D", 1)[1]
        self.assertNotIn("PSU-3c", appendix)


if __name__ == "__main__":
    unittest.main()
