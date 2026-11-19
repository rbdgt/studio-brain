"""The build sheet must describe the rig exactly, and never invent anything.

Fixture: a four-unit sample rig written into a throwaway root (real device
classes, fake inventory). Every assertion compares the rendered sheet with the
layers, not with a golden file.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml
from html import escape

from runbook import RUNBOOKS_DIR, RunbookError, build_runbook, main, output_path, render_html, render_markdown

ROOT = Path(__file__).resolve().parents[1]

SETTINGS = {
    "nord_modular_rack_1": {
        "clk_source": "INT",
        "global_sync": 4,
        "vel_scale_min": 1,
        "vel_scale_max": 112,
        "slot_a.channel": 1,
        "slot_b.channel": 2,
        "slot_c.channel": 3,
        "slot_d.channel": 4,
    },
    "cycles_1": {"clk_in": "on", "clk_out": "off", "inp_from": "MID", "out_to": "MID", "out_thru": "THRU"},
    "samples_1": {
        "clk_in": "on",
        "clk_out": "off",
        "inp_from": "MID",
        "out_to": "MID",
        "out_thru": "THRU",
        "out_pol": "STD",
        "t1.in_channel": 7,
        "t2.in_channel": 8,
        "t3.in_channel": 9,
        "t4.in_channel": 10,
        "t5.in_channel": 11,
        "t6.in_channel": 12,
    },
    "l6max_1": {
        "midi_channel": 16,
        "midi_clock_source": "MIDI IN",
        "midi_out_mode": "Out",
        "mixer_control_via_midi": "off",
        "ch1.pad_minus_20": "on",
        "ch2.pad_minus_20": "on",
        "ch1.phantom": "off",
        "ch2.phantom": "off",
        "ch5.pad_minus_20": "on",
        "ch6.pad_minus_20": "on",
        "ch7.pad_minus_20": "on",
        "ch8.pad_minus_20": "on",
        "ch5.mono": "off",
        "ch6.mono": "off",
        "ch7.usb_1_2_source": "off",
        "ch8.usb_3_4_source": "off",
    },
}

CONNECTIONS = [
    {"id": "audio_1", "signal": "audio", "from": "cycles_1.main_out_l", "to": "l6max_1.input_5_l", "cable": "TRS 1/4 (balanced) 3 m"},
    {"id": "audio_2", "signal": "audio", "from": "cycles_1.main_out_r", "to": "l6max_1.input_5_r", "cable": "TRS 1/4 (balanced) 3 m"},
    {"id": "audio_3", "signal": "audio", "from": "samples_1.main_out_l", "to": "l6max_1.input_7_l", "cable": "TRS 1/4 (balanced) 3 m"},
    {"id": "audio_4", "signal": "audio", "from": "samples_1.main_out_r", "to": "l6max_1.input_7_r", "cable": "TRS 1/4 (balanced) 3 m"},
    {"id": "audio_5", "signal": "audio", "from": "nord_modular_rack_1.out_1", "to": "l6max_1.input_1", "cable": "TS 1/4 5 m"},
    {"id": "audio_6", "signal": "audio", "from": "nord_modular_rack_1.out_2", "to": "l6max_1.input_2", "cable": "TS 1/4 5 m"},
    {"id": "midi_1", "signal": "midi", "from": "nord_modular_rack_1.midi_out", "to": "cycles_1.midi_in", "cable": "DIN-5 to 3.5 mm TRS Type A adapter"},
    {"id": "midi_2", "signal": "midi", "from": "cycles_1.midi_out_thru", "to": "samples_1.midi_in", "cable": "3.5 mm TRS stereo 1 m"},
    {"id": "midi_3", "signal": "midi", "from": "samples_1.midi_out_thru", "to": "l6max_1.midi_in", "cable": "3.5 mm TRS stereo 2 m"},
]


def _participants(unit_ids):
    return [{"unit_id": unit_id, "settings": SETTINGS.get(unit_id, {})} for unit_id in unit_ids]


class SampleRoot:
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
            "active_setup": "sample_desk",
            "units": [
                {"unit_id": "nord_modular_rack_1", "device_id": "clavia_nord_modular", "owned": True, "label": "Nord Modular (rack)"},
                {"unit_id": "cycles_1", "device_id": "elektron_model_cycles", "owned": True, "label": "Model:Cycles"},
                {"unit_id": "samples_1", "device_id": "elektron_model_samples", "owned": True, "label": "Model:Samples"},
                {"unit_id": "l6max_1", "device_id": "zoom_l6max", "owned": True, "label": "ZOOM L6max"},
                {"unit_id": "spare_l6max_1", "device_id": "zoom_l6max", "owned": False, "label": "Spare L6max"},
            ],
        }
        sample = {
            "schema_version": "1.0",
            "setup_id": "sample_desk",
            "name": "Sample desk",
            "mode": "hybrid",
            "require_owned": True,
            "timebase": {"master": "nord_modular_rack_1", "bpm": 118},
            "participants": _participants(
                ["nord_modular_rack_1", "cycles_1", "samples_1", "l6max_1"]
            ),
            "connections": CONNECTIONS,
        }
        planning = {
            "schema_version": "1.0",
            "setup_id": "planning",
            "name": "Planning rig",
            "require_owned": False,
            "participants": [{"unit_id": "spare_l6max_1"}],
        }
        self._write(self.root / "inventory.yaml", inventory)
        self._write(self.root / "setups" / "sample_desk.yaml", sample)
        self._write(self.root / "setups" / "planning.yaml", planning)

    @staticmethod
    def _write(path, document):
        path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")

    def close(self):
        self._tmp.cleanup()


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def unclosed_tags(markup):
    from html.parser import HTMLParser

    class Balance(HTMLParser):
        def __init__(self):
            super().__init__()
            self.stack = []

        def handle_starttag(self, tag, attrs):
            if tag not in VOID_TAGS:
                self.stack.append(tag)

        def handle_endtag(self, tag):
            if self.stack and self.stack[-1] == tag:
                self.stack.pop()

    parser = Balance()
    parser.feed(markup)
    return parser.stack


class RunbookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = SampleRoot()

    @classmethod
    def tearDownClass(cls):
        cls.fixture.close()

    def setUp(self):
        self.root = self.fixture.root
        self.book = build_runbook("sample_desk", root=self.root)
        self.markdown = render_markdown(self.book)
        self.html = render_html(self.book)

    def test_status_matches_the_validator(self):
        self.assertEqual((self.book.errors, self.book.warnings, self.book.notes), (0, 0, 11))
        self.assertIn("0 errors | 0 warnings | 11 notes", self.markdown)

    def test_every_connection_appears_exactly_twice(self):
        for connection in CONNECTIONS:
            route = connection["from"] + " -> " + connection["to"]
            with self.subTest(connection=connection["id"]):
                self.assertEqual(self.markdown.count(route), 2, route)
                self.assertEqual(self.html.count(escape(route)), 2, route)

    def test_setting_rows_carry_the_right_provenance(self):
        self.assertEqual(self.markdown.count("| SYSTEM > SYNTH > GLOBAL SYNC | `4` | rig |"), 1)
        self.assertEqual(self.markdown.count("| Track 1 - in_channel | `1` | factory |"), 1)
        self.assertEqual(self.markdown.count("| Track 1 - in_channel | `7` | rig |"), 1)
        self.assertEqual(self.markdown.count("| MENU > MIDI > MIDI Channel | `16` | rig |"), 1)

    def test_floating_settings_are_named_not_invented(self):
        self.assertIn("No documented default (set by ear):", self.markdown)
        self.assertIn("SYSTEM > SYNTH > MEMORY PROTECT", self.markdown)

    def test_clock_chain_is_ordered_master_first(self):
        section = self.markdown.split("### Clock and MIDI (master first)", 1)[1].split("###", 1)[0]
        first = section.index("nord_modular_rack_1.midi_out -> cycles_1.midi_in")
        second = section.index("cycles_1.midi_out_thru -> samples_1.midi_in")
        third = section.index("samples_1.midi_out_thru -> l6max_1.midi_in")
        self.assertLess(first, second)
        self.assertLess(second, third)

    def test_channel_plan_marks_deliberate_layering(self):
        section = self.markdown.split("## Channel plan", 1)[1].split("##", 1)[0]
        rows = [line for line in section.splitlines() if line.startswith("| 1 |")]
        self.assertTrue(rows)
        self.assertIn("nord_modular_rack_1.slot_a", rows[0])
        self.assertIn("cycles_1.t1", rows[0])
        self.assertIn("layering", rows[0])

    def test_cable_bom_aggregates_by_cable(self):
        self.assertIn("| 4 | TRS 1/4 (balanced) 3 m |", self.markdown)
        self.assertIn("| 2 | TS 1/4 5 m |", self.markdown)

    def test_every_participant_gets_a_card(self):
        self.assertEqual(
            [card.title for card in self.book.cards],
            ["nord_modular_rack_1", "cycles_1", "samples_1", "l6max_1"],
        )

    def test_troubleshooting_is_derived_from_the_findings(self):
        for code in ("BALANCE_MISMATCH", "CHANNEL_SHARED", "MIDI_POLARITY_AGNOSTIC", "ADAPTER_DECLARED"):
            with self.subTest(code=code):
                self.assertIn("[" + code + "]", self.markdown)

    def test_html_is_well_formed_printable_and_has_no_placeholders(self):
        self.assertTrue(self.html.startswith("<!DOCTYPE html>"))
        self.assertIn("@page", self.html)
        self.assertEqual(unclosed_tags(self.html), [])
        for leftover in ("{esc(", "{book.", "{line.", "{card."):
            self.assertNotIn(leftover, self.html)

    def test_rendering_is_deterministic(self):
        again = build_runbook("sample_desk", root=self.root)
        self.assertEqual(render_markdown(again), self.markdown)
        self.assertEqual(render_html(again), self.html)

    def test_a_planning_rig_lists_acquisitions(self):
        book = build_runbook("planning", root=self.root)
        self.assertTrue(book.acquisitions)
        self.assertIn("spare_l6max_1", " ".join(book.acquisitions))
        self.assertIn("Required acquisitions", render_markdown(book))

    def test_cli_writes_a_printable_file_into_the_runbooks_folder(self):
        code = main(["--setup", "sample_desk", "--format", "html", "--root", str(self.root)])
        self.assertEqual(code, 0)
        target = self.root / "runbooks" / "sample_desk.html"
        self.assertTrue(target.exists(), "the default destination is <root>/runbooks/<setup_id>.html")
        self.assertIn("@page", target.read_text(encoding="utf-8"))

    def test_out_names_a_directory_and_keeps_the_setup_name(self):
        elsewhere = self.root / "print"
        code = main(
            ["--setup", "sample_desk", "--format", "md", "--out", str(elsewhere), "--root", str(self.root)]
        )
        self.assertEqual(code, 0)
        self.assertTrue((elsewhere / "sample_desk.md").exists())

    def test_stdout_prints_and_writes_nothing(self):
        folder = self.root / "runbooks"
        before = sorted(path.name for path in folder.glob("*")) if folder.exists() else []
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["--setup", "sample_desk", "--stdout", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("# Build sheet", buffer.getvalue())
        after = sorted(path.name for path in folder.glob("*")) if folder.exists() else []
        self.assertEqual(before, after, "--stdout leaves no file behind")

    def test_a_sheet_is_named_after_its_setup_in_the_standard_folder(self):
        self.assertEqual(output_path("fsh_live", "md"), RUNBOOKS_DIR / "fsh_live.md")
        self.assertEqual(output_path("fsh_live", "html"), RUNBOOKS_DIR / "fsh_live.html")

    def test_unknown_setup_raises(self):
        with self.assertRaises(RunbookError):
            build_runbook("does_not_exist", root=self.root)

    def test_building_never_writes(self):
        paths = [self.root / "setups" / "sample_desk.yaml", self.root / "inventory.yaml"]
        before = [path.read_text(encoding="utf-8") for path in paths]
        build_runbook("sample_desk", root=self.root)
        after = [path.read_text(encoding="utf-8") for path in paths]
        self.assertEqual(before, after)


    def test_committed_example_matches_the_generator(self):
        book = build_runbook("setups/_example_desk.yaml", root=ROOT)
        runbooks_dir = ROOT / "runbooks"
        self.assertEqual(
            (runbooks_dir / "example_desk.md").read_text(encoding="utf-8"),
            render_markdown(book),
            "runbooks/example_desk.md is stale - regenerate with: "
            "python runbook.py --setup setups/_example_desk.yaml",
        )
        self.assertEqual(
            (runbooks_dir / "example_desk.html").read_text(encoding="utf-8"),
            render_html(book),
            "runbooks/example_desk.html is stale - regenerate with: "
            "python runbook.py --setup setups/_example_desk.yaml --format html",
        )


if __name__ == "__main__":
    unittest.main()
