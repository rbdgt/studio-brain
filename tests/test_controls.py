"""Controller maps: schema rules, runbook output, and agreement with the deployed file.

The rig stores the Drehbank's assignments as `participants[].controls`. The
authoritative source is `docs/FSH_LiveSetup.txt` - the text the owner pastes into
the Drehbank editor - so a test keeps the two from drifting apart.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

import pydantic
import yaml

from runbook import build_runbook, render_html, render_markdown
from schema import SetupConfiguration, SetupParticipant

ROOT = Path(__file__).resolve().parents[1]


def assigned_controls() -> set[tuple[int, int, int, int]]:
    """(bank, knob, channel, cc) for every assigned knob in the deployed config."""
    controls: set[tuple[int, int, int, int]] = set()
    text = (ROOT / "docs" / "FSH_LiveSetup.txt").read_text(encoding="utf-8")
    for line in text.splitlines():
        if not line.startswith("-bn"):
            continue
        match = re.match(r"-bn(\d+) -kn(\d+) (.*)$", line)
        if not match:
            continue
        rest = match.group(3)
        cc = re.search(r"-cc (\d+)", rest)
        if not cc:
            continue  # deliberately unassigned knob
        channel = re.search(r"-ch(\d+)", rest)
        controls.add((int(match.group(1)), int(match.group(2)), int(channel.group(1)), int(cc.group(1))))
    return controls


class ControlSchemaTests(unittest.TestCase):
    def test_a_valid_control_parses(self):
        participant = SetupParticipant(
            unit_id="knobs_1",
            controls=[{"bank": 1, "knob": 1, "channel": 16, "cc": 46, "range": [0, 127], "label": "x"}],
        )
        self.assertEqual(participant.controls[0].cc, 46)

    def test_duplicate_knob_in_one_bank_is_rejected(self):
        with self.assertRaises(pydantic.ValidationError) as ctx:
            SetupParticipant(
                unit_id="knobs_1",
                controls=[
                    {"bank": 1, "knob": 1, "channel": 1, "cc": 46},
                    {"bank": 1, "knob": 1, "channel": 2, "cc": 47},
                ],
            )
        self.assertIn("duplicate control assignments", str(ctx.exception))

    def test_same_knob_number_in_another_bank_is_fine(self):
        participant = SetupParticipant(
            unit_id="knobs_1",
            controls=[
                {"bank": 1, "knob": 1, "channel": 1, "cc": 46},
                {"bank": 2, "knob": 1, "channel": 9, "cc": 1},
            ],
        )
        self.assertEqual(len(participant.controls), 2)

    def test_channel_and_cc_stay_in_midi_range(self):
        for bad in ({"channel": 0}, {"channel": 17}, {"cc": 128}, {"cc": -1}):
            with self.subTest(**bad), self.assertRaises(pydantic.ValidationError):
                SetupParticipant(
                    unit_id="knobs_1",
                    controls=[{"bank": 1, "knob": 1, "channel": 1, "cc": 1, **bad}],
                )

    def test_an_inverted_range_is_rejected(self):
        with self.assertRaises(pydantic.ValidationError):
            SetupParticipant(
                unit_id="knobs_1",
                controls=[{"bank": 1, "knob": 1, "channel": 1, "cc": 1, "range": [127, 0]}],
            )


class DrehbankAgreementTests(unittest.TestCase):
    """`setups/fsh_live.yaml` must describe exactly the deployed Drehbank config."""

    @classmethod
    def setUpClass(cls):
        with (ROOT / "setups" / "fsh_live.yaml").open(encoding="utf-8") as fh:
            setup = SetupConfiguration.model_validate(yaml.safe_load(fh))
        cls.drehbank = next(p for p in setup.participants if p.unit_id == "drehbank_1")

    def test_setup_matches_the_deployed_file(self):
        from_setup = {(c.bank, c.knob, c.channel, c.cc) for c in self.drehbank.controls}
        self.assertEqual(from_setup, assigned_controls())

    def test_both_banks_are_present_and_unassigned_knobs_are_absent(self):
        banks = {c.bank for c in self.drehbank.controls}
        self.assertEqual(banks, {1, 2})
        knobs_bank1 = {c.knob for c in self.drehbank.controls if c.bank == 1}
        self.assertEqual(len(knobs_bank1), 58, "64 knobs minus the 6 deliberately unassigned")
        self.assertEqual(len([c for c in self.drehbank.controls if c.bank == 2]), 64)


class ControllerRunbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = build_runbook("fsh_live", root=ROOT)

    def test_markdown_has_a_controller_map_per_bank(self):
        markdown = render_markdown(self.book)
        self.assertIn("## Appendix C — Controller maps", markdown)
        self.assertIn("### Drehbank — bank 1", markdown)
        self.assertIn("### Drehbank — bank 2", markdown)
        self.assertIn("| 1 | 1 | 95 | M:Samples CH1 Level |", markdown)

    def test_each_bank_is_printed_in_two_columns(self):
        markdown = render_markdown(self.book)
        self.assertIn("| Knob | Channel | CC | Controls | Knob | Channel | CC | Controls |", markdown)
        bank_one = [control for control in self.book.controls if control.bank == 1]
        left, right = bank_one[0], bank_one[(len(bank_one) + 1) // 2]
        self.assertIn(
            f"| {left.knob} | {left.channel} | {left.cc} | {left.label} | "
            f"{right.knob} | {right.channel} | {right.cc} | {right.label} |",
            markdown,
        )

    def test_html_has_the_same_map(self):
        html = render_html(self.book)
        self.assertIn("Appendix C — Controller maps", html)
        self.assertIn("NordModular CH12 Param 16", html)


if __name__ == "__main__":
    unittest.main()
