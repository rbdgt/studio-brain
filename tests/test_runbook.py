"""The setup guide must describe the rig exactly, and never invent anything.

Fixture: a four-unit sample rig written into a throwaway root (real device
classes, fake inventory). Every assertion compares the rendered sheet with the
layers, not with a golden file; the one golden comparison is the committed
`runbooks/example_desk.*` pair, which is regenerated, never edited.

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

from runbook import (
    BODY_IDS,
    RUNBOOKS_DIR,
    SECTION_IDS,
    Machine,
    RunbookError,
    UnknownSection,
    _costs,
    _unit_price,
    build_runbook,
    main,
    output_path,
    render_html,
    render_markdown,
    resolve_sections,
)
from schema import DeviceDefinition, InventoryUnit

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
    {"id": "audio_1", "signal": "audio", "from": "cycles_1.main_out_l", "to": "l6max_1.input_5_l", "cable": "TRS 1/4", "length_cm": 60},
    {"id": "audio_2", "signal": "audio", "from": "cycles_1.main_out_r", "to": "l6max_1.input_5_r", "cable": "TRS 1/4", "length_cm": 60},
    {"id": "audio_3", "signal": "audio", "from": "samples_1.main_out_l", "to": "l6max_1.input_7_l", "cable": "TRS 1/4", "length_cm": 60},
    {"id": "audio_4", "signal": "audio", "from": "samples_1.main_out_r", "to": "l6max_1.input_7_r", "cable": "TRS 1/4", "length_cm": 60},
    {"id": "audio_5", "signal": "audio", "from": "nord_modular_rack_1.out_1", "to": "l6max_1.input_1", "cable": "TS 1/4", "length_cm": 60},
    {"id": "audio_6", "signal": "audio", "from": "nord_modular_rack_1.out_2", "to": "l6max_1.input_2", "cable": "TS 1/4", "length_cm": 60},
    {"id": "midi_1", "signal": "midi", "from": "nord_modular_rack_1.midi_out", "to": "cycles_1.midi_in", "cable": "MIDI Type A adapter", "length_cm": 150},
    {"id": "midi_2", "signal": "midi", "from": "cycles_1.midi_out_thru", "to": "samples_1.midi_in", "cable": "3.5 mm TRS cable", "length_cm": 60},
    {"id": "midi_3", "signal": "midi", "from": "samples_1.midi_out_thru", "to": "l6max_1.midi_in", "cable": "3.5 mm TRS cable", "length_cm": 60},
]

CONTROLS = [{"bank": 1, "knob": 1, "channel": 5, "cc": 74, "label": "Track 1 cutoff"}]


def _participants(unit_ids):
    participants = []
    for unit_id in unit_ids:
        participant = {"unit_id": unit_id, "settings": SETTINGS.get(unit_id, {})}
        if unit_id == "cycles_1":
            participant["controls"] = CONTROLS
        participants.append(participant)
    return participants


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
                {"unit_id": "cycles_1", "device_id": "elektron_model_cycles", "owned": True, "label": "Model:Cycles", "price_paid_eur": 300},
                {"unit_id": "samples_1", "device_id": "elektron_model_samples", "owned": True, "label": "Model:Samples"},
                {"unit_id": "l6max_1", "device_id": "zoom_l6max", "owned": True, "label": "ZOOM L6max"},
                {"unit_id": "spare_l6max_1", "device_id": "zoom_l6max", "owned": False, "label": "Spare L6max"},
            ],
        }
        sample = {
            "schema_version": "1.0",
            "setup_id": "sample_desk",
            "name": "Sample desk",
            "summary": "Four units, one clock master, audio into a mixer.",
            "mode": "hybrid",
            "timebase": {"master": "nord_modular_rack_1", "bpm": 118},
            "costs": {"currency": "EUR", "cables": {"TRS 1/4": 8}},
            "participants": _participants(["nord_modular_rack_1", "cycles_1", "samples_1", "l6max_1"]),
            "connections": CONNECTIONS,
        }
        planning = {
            "schema_version": "1.0",
            "setup_id": "planning",
            "name": "Theoretical rig",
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


def body_of(markdown: str) -> str:
    """Everything before the first appendix - the printed field-guide part."""
    return markdown.split("## Appendix", 1)[0]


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

    def test_header_is_name_summary_and_status(self):
        lines = self.markdown.splitlines()
        self.assertEqual(lines[0], "# Sample desk — setup guide")
        self.assertEqual(lines[2], "Four units, one clock master, audio into a mixer.")
        self.assertIn("0 errors · 0 warnings · 29 notes", self.markdown)
        header = self.markdown.split("## 1.", 1)[0]
        self.assertNotIn("mode:", header)
        self.assertNotIn("BPM", header)

    def test_machine_list_matches_the_participants(self):
        self.assertEqual(
            [machine.name for machine in self.book.machines],
            ["Nord Modular (rack)", "Model:Cycles", "Model:Samples", "ZOOM L6max"],
        )
        for name in ("Nord Modular (rack)", "Model:Cycles", "Model:Samples", "ZOOM L6max"):
            self.assertIn(f"| {name} |", self.markdown)

    def test_cable_list_has_quantities_and_no_routes(self):
        self.assertIn("| Cable | Need | Own | Pull | Buy | Cost |", self.markdown)
        self.assertIn("| TRS 1/4 · 60 cm | 4 | — | — | 4 | EUR 32 |", self.markdown)
        self.assertIn("| TS 1/4 · 60 cm | 2 | — | — | 2 | EUR 11.80 |", self.markdown)
        body = body_of(self.markdown)
        self.assertNotIn("cycles_1.main_out_l", body)
        self.assertNotIn(" -> ", body)

    def test_prices_come_from_the_unit_and_the_rig(self):
        self.assertIn("| Model:Cycles | — | EUR 300 paid |", self.markdown)
        self.assertIn("| Model:Samples | — | — |", self.markdown)
        self.assertIn("**Rig total ≈ EUR 354.70**", self.markdown)
        self.assertIn("EUR 300 paid · cables EUR 54.70 · 4 of 8 lines unpriced", self.markdown)
        self.assertIn("· ≈ EUR 354.70", self.markdown)

    def test_an_adapter_is_one_object_with_one_name(self):
        self.assertIn("| MIDI Type A adapter · 150 cm | 1 | — | — | 1 | EUR 10.90 (1 × 3-pack) |", self.markdown)
        self.assertNotIn(" to 5-pin DIN", self.markdown)
        self.assertNotIn("5-pin DIN", self.markdown)

    def test_patch_steps_are_checkboxes_not_numbers(self):
        section = self.markdown.split("## 2. Connect it in this order", 1)[1].split("## 3.", 1)[0]
        self.assertIn("- [ ] Nord Modular (rack) MIDI OUT → Model:Cycles MIDI IN", section)
        self.assertNotIn("1. [ ]", section)
        self.assertNotIn("\n1. ", section)

    def test_each_route_is_written_once_in_human_form(self):
        route = "Nord Modular (rack) MIDI OUT → Model:Cycles MIDI IN"
        self.assertEqual(body_of(self.markdown).count(route), 1, route)
        body = body_of(self.markdown)
        for raw in ("nord_modular_rack_1.midi_out", "cycles_1.midi_in", "l6max_1.input_5_l"):
            self.assertNotIn(raw, body)

    def test_patch_order_starts_at_the_clock_master(self):
        section = self.markdown.split("## 2. Connect it in this order", 1)[1].split("## 3.", 1)[0]
        first = section.index("Nord Modular (rack) MIDI OUT → Model:Cycles MIDI IN")
        second = section.index("Model:Cycles MIDI OUT / THRU → Model:Samples MIDI IN")
        third = section.index("Model:Samples MIDI OUT / THRU → ZOOM L6max MIDI IN")
        self.assertLess(first, second)
        self.assertLess(second, third)

    def test_machine_cards_are_last_and_named(self):
        sections = [line for line in self.markdown.splitlines() if line.startswith("## ")]
        self.assertEqual(
            sections[:3],
            ["## 1. What you need", "## 2. Connect it in this order", "## 3. Set these machines"],
        )
        self.assertEqual(
            [card.name for card in self.book.cards],
            ["Nord Modular (rack)", "Model:Cycles", "Model:Samples", "ZOOM L6max"],
        )
        for card in self.book.cards:
            self.assertIn(f"### {card.name}", self.markdown)

    def test_cards_show_only_rig_values_and_fold_the_rest(self):
        section = self.markdown.split("## 3. Set these machines", 1)[1]
        self.assertIn("| GLOBAL SYNC | `4` |", section)
        # The exhaustive "no documented default" list is a class fact, so the card folds it
        # into a count and names only the graded settings this rig depends on (§10 F).
        self.assertIn("further setting(s) are not set", section)
        self.assertNotIn("Not set and no documented default:", section)
        self.assertNotIn("| factory |", section)
        self.assertNotIn("| rig |", section)
        self.assertEqual(self.markdown.count("| Setting | Value |"), len([g for c in self.book.cards for g in c.groups if g.rows]))

    def test_a_card_names_only_the_graded_gaps_this_rig_depends_on(self):
        section = self.markdown.split("### Model:Cycles", 1)[1].split("### Model:Samples", 1)[0]
        self.assertIn("**Not recorded — this rig depends on it:**", section)
        # A CC reception gate is relevant because the fixture carries a controller map.
        self.assertIn("rcv_cc", section)
        # A documented factory default is never reported as a gap, only as "leave as is".
        self.assertNotIn("CLK IN", section.split("Not recorded", 1)[1].split("further", 1)[0])

    def test_a_rig_note_prints_in_the_appendix_not_on_the_cards(self):
        appendix = self.markdown.split("## Appendix E", 1)[1]
        self.assertIn("Tempo: 118 BPM", appendix)
        self.assertNotIn("BPM", body_of(self.markdown))

    def test_matrix_turns_lanes_into_rows(self):
        section = self.markdown.split("### Model:Samples", 1)[1]
        self.assertIn("| Track | In Channel |", section)
        self.assertIn("| Track 1 | `7` |", section)
        self.assertIn("| Track 6 | `12` |", section)

    def test_power_lives_only_in_the_appendix(self):
        # A machine's *power table row* belongs to appendix A. A class caution that names a supply
        # ("this barrel is not interchangeable with the 12 V PSU-3c") is a different thing: it is
        # what you must know before you plug anything in, so it stays on the card.
        self.assertNotIn("| Nord Modular (rack) | mains lead (230 V AC) |", body_of(self.markdown))
        appendix = self.markdown.split("## Appendix A — Power & adapters", 1)[1].split("## Appendix B", 1)[0]
        self.assertIn("| Nord Modular (rack) | mains lead (230 V AC) |", appendix)
        self.assertIn("`nord_modular_rack_1`", appendix)

    def test_channel_plan_is_human_and_in_the_appendix(self):
        self.assertNotIn("## Channel plan", body_of(self.markdown))
        appendix = self.markdown.split("## Appendix B — Channel plan", 1)[1].split("## Appendix C", 1)[0]
        self.assertIn("Model:Cycles Track 1", appendix)
        self.assertIn("layering", appendix)

    def test_controller_maps_are_an_appendix(self):
        appendix = self.markdown.split("## Appendix C — Controller maps", 1)[1].split("## Appendix D", 1)[0]
        self.assertIn("### Model:Cycles — bank 1", appendix)
        self.assertIn("| 1 | 5 | 74 | Track 1 cutoff |", appendix)
        self.assertNotIn("Controller maps", body_of(self.markdown))

    def test_troubleshooting_splits_notes_from_faults(self):
        appendix = self.markdown.split("## Appendix D — Troubleshooting", 1)[1].split("## Appendix E", 1)[0]
        self.assertIn("**Two-minute check**", appendix)
        self.assertIn("**Fix first** — nothing", appendix)
        self.assertIn("[CHANNEL_SHARED]", appendix)
        self.assertIn("[BALANCE_MISMATCH]", appendix)
        self.assertNotIn("[CHANNEL_SHARED]", body_of(self.markdown))

    def test_each_deliberate_place_gets_its_own_line(self):
        """A note that names eight channels reads as eight lines, not one comma-run."""
        appendix = self.markdown.split("## Appendix D — Troubleshooting", 1)[1].split("## Appendix E", 1)[0]
        legal = appendix.split("**Legal, deliberate (nothing to do)**", 1)[1]
        self.assertIn("<br>", legal)
        self.assertNotIn("channel 1, channel 2", legal)
        faults = appendix.split("**Fix first**", 1)[1].split("**Legal, deliberate", 1)[0]
        self.assertNotIn("<br>", faults, "a fault line stays one line")

        html = render_html(self.book)
        section = html.split("Appendix D — Troubleshooting", 1)[1].split("Appendix E", 1)[0]
        legal_html = section.split("Legal, deliberate (nothing to do)", 1)[1]
        self.assertIn("<br>", legal_html)
        self.assertNotIn("channel 1, channel 2", legal_html)

    def test_rig_notes_and_provenance_close_the_sheet(self):
        appendix = self.markdown.split("## Appendix E — Notes & provenance", 1)[1]
        self.assertIn("Derived from `setups/sample_desk.yaml`", appendix)
        self.assertIn("documented factory default", appendix)

    def test_planning_rig_flags_the_acquisition_in_section_one(self):
        book = build_runbook("planning", root=self.root)
        markdown = render_markdown(book)
        section = markdown.split("## 1. What you need", 1)[1].split("## 2.", 1)[0]
        self.assertIn("Spare L6max", section)
        self.assertIn("not owned yet", section)
        self.assertIn("To acquire:", section)
        self.assertIn("[UNIT_UNOWNED]", markdown)

    def test_no_appendices_gives_the_body_only(self):
        compact = render_markdown(self.book, appendices=False)
        self.assertNotIn("Appendix", compact)
        self.assertIn("## 3. Set these machines", compact)
        self.assertIn("## 2. Connect it in this order", compact)

    def test_cli_no_appendices_writes_a_body_only_file(self):
        code = main(["--setup", "sample_desk", "--no-appendices", "--root", str(self.root)])
        self.assertEqual(code, 0)
        written = (self.root / "runbooks" / "sample_desk.md").read_text(encoding="utf-8")
        self.assertNotIn("Appendix A", written)
        self.assertIn("## 3. Set these machines", written)

    def test_html_is_well_formed_printable_and_has_no_placeholders(self):
        self.assertTrue(self.html.startswith("<!DOCTYPE html>"))
        self.assertIn("@page", self.html)
        self.assertEqual(unclosed_tags(self.html), [])
        for leftover in ("{esc(", "{book.", "{line.", "{card."):
            self.assertNotIn(leftover, self.html)
        self.assertIn("3. Set these machines", self.html)
        self.assertIn("Appendix A — Power &amp; adapters", self.html)

    def test_rendering_is_deterministic(self):
        again = build_runbook("sample_desk", root=self.root)
        self.assertEqual(render_markdown(again), self.markdown)
        self.assertEqual(render_html(again), self.html)

    def test_building_never_writes(self):
        paths = [self.root / "setups" / "sample_desk.yaml", self.root / "inventory.yaml"]
        before = [path.read_text(encoding="utf-8") for path in paths]
        build_runbook("sample_desk", root=self.root)
        after = [path.read_text(encoding="utf-8") for path in paths]
        self.assertEqual(before, after)

    def test_cli_writes_a_printable_file_into_the_runbooks_folder(self):
        code = main(["--setup", "sample_desk", "--format", "html", "--root", str(self.root)])
        self.assertEqual(code, 0)
        target = self.root / "runbooks" / "sample_desk.html"
        self.assertTrue(target.exists(), "the default destination is <root>/runbooks/<setup_id>.html")
        self.assertIn("@page", target.read_text(encoding="utf-8"))

    def test_out_names_a_directory_and_keeps_the_setup_name(self):
        elsewhere = self.root / "print"
        code = main(["--setup", "sample_desk", "--format", "md", "--out", str(elsewhere), "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertTrue((elsewhere / "sample_desk.md").exists())

    def test_stdout_prints_and_writes_nothing(self):
        folder = self.root / "runbooks"
        before = sorted(path.name for path in folder.glob("*")) if folder.exists() else []
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(["--setup", "sample_desk", "--stdout", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("# Sample desk — setup guide", buffer.getvalue())
        after = sorted(path.name for path in folder.glob("*")) if folder.exists() else []
        self.assertEqual(before, after, "--stdout leaves no file behind")

    def test_a_sheet_is_named_after_its_setup_in_the_standard_folder(self):
        self.assertEqual(output_path("fsh_live", "md"), RUNBOOKS_DIR / "fsh_live.md")
        self.assertEqual(output_path("fsh_live", "html"), RUNBOOKS_DIR / "fsh_live.html")

    def test_unknown_setup_raises(self):
        with self.assertRaises(RunbookError):
            build_runbook("does_not_exist", root=self.root)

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


    def test_a_stale_price_is_marked_and_attributed(self):
        path = self.root / "devices" / "elektron_model_samples.yaml"
        original = path.read_text(encoding="utf-8")
        document = yaml.safe_load(original)
        document["economics"] = {
            **(document.get("economics") or {}),
            "msrp_eur": 349,
            "price_source": "thomann",
            "price_checked": "2025-01-01",
        }
        path.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
        try:
            markdown = render_markdown(build_runbook("sample_desk", root=self.root))
            self.assertIn("MSRP EUR 349 · stale", markdown)
            self.assertIn("_Estimates: thomann 2025-01-01; cables: thomann 2026-11-23._", markdown)
        finally:
            path.write_text(original, encoding="utf-8")


class PriceRuleTests(unittest.TestCase):
    """Two tiers: what the machine cost (unit) and what the model costs (class)."""

    @staticmethod
    def device(economics=None):
        document = {"identity": {"manufacturer": "t", "model": "m"}}
        if economics is not None:
            document["economics"] = economics
        return DeviceDefinition.model_validate(document)

    @staticmethod
    def unit(owned=True, paid=None, extra=None):
        return InventoryUnit.model_validate(
            {"unit_id": "u", "device_id": "d", "owned": owned, "price_paid_eur": paid, "price_extra_eur": extra}
        )

    def test_a_paid_price_wins(self):
        display, low, high, paid = _unit_price(self.unit(paid=1100), self.device({"msrp_eur": 999}), "EUR")
        self.assertEqual((display, low, high, paid), ("EUR 1,100 paid", 1100.0, 1100.0, True))

    def test_repair_costs_are_visible_and_added_to_the_total(self):
        display, low, high, paid = _unit_price(self.unit(paid=800, extra=20), self.device(), "EUR")
        self.assertEqual(display, "EUR 800 paid + EUR 20 extra")
        self.assertEqual((low, high, paid), (820.0, 820.0, True))

    def test_msrp_applies_only_while_in_production(self):
        live = self.device({"market_status": "in_production", "msrp_eur": 899, "typical_used_range_eur": [400, 600]})
        self.assertEqual(_unit_price(None, live, "EUR")[0], "MSRP EUR 899")
        gone = self.device(
            {"market_status": "discontinued_used_only", "msrp_eur": 899, "typical_used_range_eur": [400, 600]}
        )
        self.assertEqual(_unit_price(None, gone, "EUR")[0], "used EUR 400-600")

    def test_a_tier_is_named_but_never_summed(self):
        display, low, high, _ = _unit_price(None, self.device({"price_tier": "mid_300_800"}), "EUR")
        self.assertEqual(display, "EUR 300-800 (tier)")
        self.assertIsNone(low)

    def test_an_unpriced_line_is_named_not_guessed(self):
        self.assertEqual(_unit_price(None, self.device(), "EUR")[0], "—")

    def test_totals_split_paid_from_acquire_and_count_unpriced(self):
        machines = [
            Machine("a", "A", "", True, "EUR 100 paid", 100.0, 100.0, True),
            Machine("b", "B", "", False, "used EUR 40-60", 40.0, 60.0, False),
            Machine("c", "C", "", True, "—"),
        ]
        line, chip = _costs(machines, {"currency": "EUR", "low": 10.0, "high": 10.0, "priced": 1, "lines": 2})
        self.assertEqual(chip, "≈ EUR 150-170")
        self.assertIn("EUR 100 paid + EUR 40-60 to acquire", line)
        self.assertIn("2 of 5 lines unpriced", line)

    def test_no_prices_is_stated_not_faked(self):
        line, chip = _costs(
            [Machine("c", "C", "", True, "—")],
            {"currency": "EUR", "low": 0.0, "high": 0.0, "priced": 0, "lines": 1},
        )
        self.assertEqual((line, chip), ("No prices recorded yet.", ""))


class RouterCardTests(unittest.TestCase):
    """The H4MIDI is a machine like any other: its preset is a card, not a chapter."""

    @classmethod
    def setUpClass(cls):
        cls.book = build_runbook("fsh_live", root=ROOT)
        cls.markdown = render_markdown(cls.book)
        cls.section = cls.markdown.split("### CME H4MIDI WC", 1)[1].split("\n### ", 1)[0]

    def test_the_router_comes_first_and_is_a_card(self):
        self.assertEqual(self.book.cards[0].name, "CME H4MIDI WC")
        self.assertIn("### CME H4MIDI WC — MIDI router", self.markdown)
        self.assertNotIn("## Router", self.markdown)

    def test_preset_routes_and_port_names_are_the_card(self):
        self.assertIn("| Preset | `1 of 4 stored in the unit` |", self.section)
        self.assertIn('| Route 1 | `MIDI IN 1 "Octatrack" → MIDI OUT 1 "Model:Samples"` |', self.section)
        self.assertIn('| MIDI OUT 2 | `"Octatrack"` |', self.section)
        self.assertIn("Match these routes exactly", self.section)

    def test_inactive_filters_are_not_work(self):
        self.assertIn("Leave as is: filter on MIDI OUT 1", self.section)
        self.assertNotIn("#### Filters", self.section)

    def test_the_octatrack_lane_label_drops_manual_trivia(self):
        self.assertNotIn("(can be Master)", self.markdown)
        self.assertNotIn("(can be Master)", render_html(self.book))

    def test_one_adapter_object_written_once(self):
        self.assertIn(
            "| MIDI Type A adapter · 150 cm | 2 | — | — | 2 | EUR 10.90 (1 × 3-pack) |", self.markdown
        )
        self.assertEqual(
            self.markdown.count("MIDI Type A adapter · 150 cm"), 1, "one line, not one line per direction"
        )
        self.assertNotIn(" to 5-pin DIN", self.markdown)

    def test_the_samples_out_polarity_is_recorded_as_std(self):
        card = self.markdown.split("### Model:Samples", 1)[1].split("\n### ", 1)[0]
        self.assertIn("| OUT POL | `STD` |", card)

    def test_the_midi_matrix_channel_lines_up_with_the_audio_matrix(self):
        card = render_html(self.book).split("<h3>Octatrack MKII", 1)[1].split("<h3>Model:Samples", 1)[0]
        self.assertGreaterEqual(card.count('<col style="width:28%">'), 2, "both matrices start their lane column at 28%")

    def test_the_channel_plan_lists_listeners_only(self):
        plan = self.markdown.split("## Appendix B — Channel plan", 1)[1].split("## Appendix C", 1)[0]
        self.assertIn("| Channel | Answers | Note |", plan)
        row = next(line for line in plan.splitlines() if line.startswith("| 9 |"))
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        self.assertEqual(cells[0], "9")
        self.assertEqual(cells[1], "Nord Modular (rack) Slot A")
        self.assertNotIn("MIDI Track", plan, "a send belongs on the machine card, not in a receive map")
        self.assertIn("Only channels something listens on are listed", plan)

    def test_the_octatrack_card_names_the_channel_and_covers_all_tracks(self):
        section = self.markdown.split("### Octatrack MKII", 1)[1].split("\n### ", 1)[0]
        self.assertIn("#### Audio tracks", section)
        self.assertIn("#### MIDI tracks", section)
        self.assertIn("| Audio track | CHANNEL | Machine | AB | CD |", section)
        self.assertIn("| MIDI track | CHANNEL |", section)
        audio_rows = [line for line in section.splitlines() if line.startswith("| Audio Track ")]
        self.assertEqual(len(audio_rows), 8)
        self.assertEqual(
            [row.strip("|").split("|")[1].strip() for row in audio_rows],
            [f"`{number}`" for number in range(1, 9)],
        )
        self.assertIn("`FLEX`", section)
        self.assertIn("`MASTER`", section)
        self.assertIn("MIDI tracks send on their channel; they do not answer it.", section)

    def test_an_empty_cell_is_empty_not_a_dot(self):
        # The status line uses a middle dot as a separator; table cells must stay empty.
        self.assertNotIn("| · |", self.markdown)
        self.assertNotIn("<td>·</td>", render_html(self.book))

    def test_tables_with_the_same_column_count_share_a_grid(self):
        html = render_html(self.book)
        grid3 = '<colgroup><col style="width:44%"><col style="width:38%"><col style="width:18%">'
        self.assertGreaterEqual(html.count(grid3), 1, "three-column tables share their widths")
        grid6 = (
            '<colgroup><col style="width:34%"><col style="width:11%"><col style="width:11%">'
            '<col style="width:11%"><col style="width:11%"><col style="width:22%">'
        )
        self.assertIn(grid6, html, "the six-column cable pick list has its own grid")

    def test_roles_are_short_enough_to_stay_on_one_line(self):
        for setup_id in ("fsh_live", "fsh_live_2"):
            book = build_runbook(setup_id, root=ROOT)
            for machine in book.machines:
                self.assertLessEqual(len(machine.role), 32, f"{setup_id}/{machine.name}: {machine.role!r}")

    def test_the_power_appendix_uses_one_notation(self):
        power = self.markdown.split("## Appendix A — Power & adapters", 1)[1].split("## Appendix B", 1)[0]
        self.assertIn("| Octatrack MKII | 12 V DC / 2 A (Elektron PSU-3c) |", power)
        self.assertIn("| Drehbank | 9 V DC / 0.25 A (230 V Euro-plug supply) |", power)
        self.assertIn("| Nord Modular (rack) | mains lead (230 V AC) |", power)
        self.assertIn("| Model:Samples | 5 V DC / 1 A (Elektron PSU-4) |", power)


class SectionSelectionTests(unittest.TestCase):
    """Item 133: the caller chooses which parts of the sheet print.

    The ids are one vocabulary (`runbook.SECTIONS`) that the CLI, the viewer's `?sections=` and the
    canvas all send, so a typo fails loudly instead of producing a quietly shorter sheet - and the
    numbers and letters never move, because a sheet printing only "Appendix C" must still be
    recognisable as Appendix C.
    """

    @classmethod
    def setUpClass(cls):
        cls.fixture = SampleRoot()
        cls.book = build_runbook("sample_desk", root=cls.fixture.root)

    @classmethod
    def tearDownClass(cls):
        cls.fixture.close()

    def test_the_default_prints_every_part(self):
        self.assertEqual(resolve_sections(None), SECTION_IDS)
        self.assertEqual(resolve_sections(""), SECTION_IDS)
        self.assertEqual(resolve_sections("all"), SECTION_IDS)
        self.assertEqual(render_markdown(self.book, sections=None), render_markdown(self.book))

    def test_one_part_can_be_printed_alone(self):
        markdown = render_markdown(self.book, sections=["power"])
        self.assertIn("## Appendix A — Power & adapters", markdown)
        self.assertNotIn("## 1. What you need", markdown)
        self.assertNotIn("## 3. Set these machines", markdown)
        self.assertNotIn("## Appendix B", markdown)

    def test_parts_print_in_canonical_order_whatever_order_was_asked(self):
        self.assertEqual(resolve_sections("notes,need"), ("need", "notes"))
        markdown = render_markdown(self.book, sections=["notes", "patch"])
        self.assertLess(markdown.index("## 2. Connect"), markdown.index("## Appendix E"))

    def test_an_unknown_part_is_refused_and_the_valid_ones_named(self):
        with self.assertRaises(UnknownSection) as caught:
            resolve_sections("apendix-c")
        self.assertIn("apendix-c", str(caught.exception))
        self.assertIn("controls", str(caught.exception), "the message says what would have worked")

    def test_the_old_appendices_flag_is_the_body_selection(self):
        self.assertEqual(
            render_markdown(self.book, appendices=False),
            render_markdown(self.book, sections=BODY_IDS),
        )
        self.assertEqual(
            render_html(self.book, appendices=False),
            render_html(self.book, sections=BODY_IDS),
        )

    def test_numbering_and_lettering_are_fixed_whatever_is_chosen(self):
        markdown = render_markdown(self.book, sections=["trouble", "controls"])
        self.assertIn("## Appendix C — Controller maps", markdown)
        self.assertIn("## Appendix D — Troubleshooting", markdown)
        self.assertNotIn("## Appendix A", markdown, "nothing is renumbered around a missing part")

    def test_html_prints_only_the_chosen_parts_and_stays_well_formed(self):
        markup = render_html(self.book, sections=["set", "power"])
        self.assertIn("<h2>3. Set these machines</h2>", markup)
        self.assertIn("<h2>Appendix A", markup)
        self.assertNotIn("<h2>1. What you need</h2>", markup)
        self.assertEqual(unclosed_tags(markup), [], "a selection must not unbalance the document")

    def test_every_section_has_a_chunk_in_both_formats(self):
        """An id cannot exist in `SECTIONS` without a markdown *and* an html renderer.

        Without this, adding a part fails at render time with a bare `KeyError` - and only for the
        format nobody happened to print. Comparing the two tables with the vocabulary catches a
        missing chunk and a typo in a dict key in the same assertion.
        """
        import runbook

        self.assertEqual(set(runbook.SECTION_IDS), set(runbook._MARKDOWN_CHUNKS))
        self.assertEqual(set(runbook.SECTION_IDS), set(runbook._HTML_CHUNKS))

    def test_the_cli_writes_only_the_parts_asked_for(self):
        code = main(
            ["--setup", "sample_desk", "--sections", "patch,power", "--root", str(self.fixture.root)]
        )
        self.assertEqual(code, 0)
        written = (self.fixture.root / "runbooks" / "sample_desk.md").read_text(encoding="utf-8")
        self.assertIn("## 2. Connect it in this order", written)
        self.assertIn("## Appendix A", written)
        self.assertNotIn("## 1. What you need", written)
        self.assertNotIn("## Appendix B", written)

    def test_the_cli_refuses_an_unknown_part(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(
                ["--setup", "sample_desk", "--sections", "nope", "--root", str(self.fixture.root)]
            )
        self.assertEqual(code, 2, "a usage error, not a crash")
        self.assertIn("nope", out.getvalue())


if __name__ == "__main__":
    unittest.main()



