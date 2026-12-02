"""The handoff brief must be derived from the repository, never from memory.

Fixture-free by design: the assertions compare the generated brief with the
files it claims to summarise (`PROJECT_STATE.md`, `inventory.yaml`, `setups/`),
so a handoff that invents a next step or loses an open item fails here.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import tempfile
import textwrap
import unittest
from dataclasses import replace
from pathlib import Path

import handoff
from handoff import (
    PROTOCOL,
    _emit,
    check,
    checkpoint_state,
    collect,
    in_flight_without_thread,
    install_hook,
    is_open_item,
    main,
    numbered_items,
    paragraph,
    render_brief,
    render_markdown,
    section,
)
from validation import is_setup_file

ROOT = Path(__file__).resolve().parents[1]


@contextlib.contextmanager
def stale_root():
    """A throwaway root whose checkpoint is older than the state it summarises."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in ("devices", "setups", "docs"):
            (root / name).mkdir()
        state = root / "PROJECT_STATE.md"
        state.write_text(
            "## 7. Known issues\n\n1. **OPEN 2026-11-01 - a thread.** x\n\n"
            "## 9. How to continue\n\n**Next step:** do the thing.\n",
            encoding="utf-8",
        )
        checkpoint = root / "docs" / "HANDOFF.md"
        checkpoint.write_text("# old\n", encoding="utf-8")
        stamp = state.stat().st_mtime
        os.utime(checkpoint, (stamp - 60, stamp - 60))
        yield root, state, checkpoint

ISSUES = textwrap.dedent(
    """\
    1. **DONE 2026-11-01 - shipped.** details follow
       on a continuation line
    2. **OPEN 2026-11-02 - still pending.** details
    3. **RESOLVED 2026-11-03:** closed
    4. Unlabelled prose item, which section 7 treats as a TODO
    5. **NOTE 2026-11-04 - a recorded fact.** closed
    6. **FIXED 2026-11-05 - patched.** closed
    7. **TODO something**
    8. **MOVED 2026-11-06 - it lives with the unit now.** closed
    - a bullet that mentions 9. but is not an item
    """
)


class ItemParsingTests(unittest.TestCase):
    def test_labels_decide_what_is_open(self):
        items = numbered_items(ISSUES)
        self.assertEqual([number for number, _ in items], [1, 2, 3, 4, 5, 6, 7, 8])
        self.assertEqual([number for number, headline in items if is_open_item(headline)], [2, 4, 7])

    def test_a_continuation_line_is_not_a_second_item(self):
        self.assertEqual(numbered_items(ISSUES)[0][1], "**DONE 2026-11-01 - shipped.** details follow")

    def test_a_section_stops_at_the_next_level_two_heading(self):
        text = "## 6. earlier\nbody6\n## 7. issues\n1. an item\n## 8. later\nbody8\n"
        body = section(text, "7")
        self.assertIn("1. an item", body)
        self.assertNotIn("body8", body)

    def test_a_paragraph_keeps_its_lead_and_ends_at_a_blank_line(self):
        body = "**Next step:** one\n  two\n\nlater text\n"
        self.assertEqual(paragraph(body, "**Next step:**"), "**Next step:** one two")


class RealStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = collect(root=ROOT, run_tests=False)
        cls.state = (ROOT / "PROJECT_STATE.md").read_text(encoding="utf-8")

    def test_counts_match_the_tree(self):
        classes = [p for p in (ROOT / "devices").glob("*.yaml") if not p.stem.startswith("_")]
        manuals = [p for p in (ROOT / "manuals").glob("*.md") if not p.stem.startswith("_")]
        self.assertEqual(self.book.device_classes, len(classes))
        self.assertEqual(self.book.manuals, len(manuals))

    def test_every_real_rig_is_reported(self):
        expected = sorted(
            path.stem for path in (ROOT / "setups").glob("*.yaml") if is_setup_file(path)
        )
        self.assertEqual([rig.setup_id for rig in self.book.rigs], expected)

    def test_open_items_are_quoted_from_section_seven(self):
        recorded = dict(numbered_items(section(self.state, "7")))
        for number, headline in self.book.open_items:
            self.assertEqual(recorded[number], headline)
            self.assertTrue(is_open_item(headline))
        self.assertEqual(
            len(self.book.open_items) + self.book.closed_items,
            len(recorded),
            "every section 7 item is either open or closed - none may vanish",
        )

    def test_a_done_item_is_not_reported_as_open(self):
        done = [number for number, headline in numbered_items(section(self.state, "7")) if not is_open_item(headline)]
        self.assertTrue(done, "at least one item is labelled DONE/RESOLVED/FIXED/NOTE")
        self.assertFalse(set(done) & {number for number, _ in self.book.open_items})

    def test_the_next_step_comes_from_section_nine(self):
        self.assertTrue(self.book.next_step.startswith("**Next step:**"))
        self.assertIn("**Owner-supplied facts still pending:**", self.book.owner_pending)

    def test_the_test_line_is_honest_when_the_suite_is_skipped(self):
        self.assertIn("not run", self.book.test_line)


    def test_section_seven_item_numbers_are_unique(self):
        numbers = [number for number, _ in numbered_items(section(self.state, "7"))]
        self.assertTrue(numbers, "section 7 has items")
        self.assertEqual(len(numbers), len(set(numbers)), "a section 7 item number may not repeat")

    def test_section_seven_is_numbered_in_order(self):
        numbers = [number for number, _ in numbered_items(section(self.state, "7"))]
        self.assertEqual(
            numbers,
            sorted(numbers),
            "section 7 reads in item-number order - the number is how every other document "
            "points at a thread, so an entry filed out of order makes the pointer unreliable",
        )


class ReadOnlyTests(unittest.TestCase):
    def test_collect_never_writes_to_the_studio(self):
        watched = [ROOT / "inventory.yaml", ROOT / "PROJECT_STATE.md"]
        watched += sorted((ROOT / "devices").glob("*.yaml"))
        watched += sorted((ROOT / "setups").glob("*.yaml"))
        before = {path: path.read_bytes() for path in watched}
        collect(root=ROOT, run_tests=False)
        after = {path: path.read_bytes() for path in watched}
        self.assertEqual(before, after)


class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = collect(root=ROOT, run_tests=False)

    def test_the_brief_stays_short_and_names_the_facts(self):
        brief = render_brief(self.book)
        self.assertLessEqual(len(brief.splitlines()), 15)
        self.assertIn(f"branch {self.book.branch}", brief)
        self.assertIn(self.book.subject, brief)
        self.assertIn(f"{self.book.units_total} units", brief)
        if self.book.active_setup:
            self.assertIn(self.book.active_setup, brief)

    def test_the_brief_reports_the_strict_bar_from_the_findings(self):
        line = next(row for row in render_brief(self.book).splitlines() if row.startswith("Strict bar:"))
        blocking = any(rig.errors or rig.warnings for rig in self.book.rigs)
        self.assertEqual(line.startswith("Strict bar: RED"), blocking)
        for rig in self.book.rigs:
            for code in rig.codes:
                self.assertIn(code, line)

    def test_the_brief_carries_the_next_step_without_repeating_its_label(self):
        line = next(row for row in render_brief(self.book).splitlines() if row.startswith("Next step:"))
        self.assertNotIn("Next step: **Next step:**", line)
        self.assertNotIn("**", line)

    def test_the_brief_reports_checkpoint_coverage_and_prices(self):
        brief = render_brief(self.book)
        self.assertIn("Checkpoint: ", brief)
        self.assertIn("Coverage: ", brief)
        self.assertIn("Prices: ", brief)
        self.assertTrue("onboarded" in brief or "unavailable" in brief)
        self.assertIn("catalogue", brief)

    def test_the_checkpoint_reports_the_same_three_facts(self):
        markdown = render_markdown(self.book)
        for label in ("- Checkpoint file:", "- Coverage:", "- Prices:"):
            self.assertIn(label, markdown)

    def test_the_checkpoint_has_every_section(self):
        markdown = render_markdown(self.book)
        for heading in (
            "## 1. Where the tree stands",
            "## 2. Green bar",
            "## 3. The layers",
            "## 4. Still open (PROJECT_STATE section 7)",
            "## 5. Next step (PROJECT_STATE section 9)",
            "## 6. Prompt for the next session",
            "## 7. Handoff protocol",
        ):
            self.assertIn(heading, markdown)

    def test_the_checkpoint_names_each_open_item_and_each_rig(self):
        markdown = render_markdown(self.book)
        for number, headline in self.book.open_items:
            self.assertIn(f"**{number}.** {headline}", markdown)
        for rig in self.book.rigs:
            self.assertIn(f"| `{rig.setup_id}` |", markdown)

    def test_an_uncommitted_task_is_visible_in_both_formats(self):
        dirty = replace(self.book, dirty=["handoff.py", "tests/test_handoff.py"])
        self.assertIn("handoff.py", render_brief(dirty))
        self.assertIn("`handoff.py`", render_markdown(dirty))
        if self.book.dirty:
            self.assertIn("uncommitted", render_brief(self.book))


class Cp1252Pipe:
    """A redirected Windows stdout: the console codepage, and no `reconfigure()`.

    `python handoff.py > brief.txt` gave the brief exactly this stream, so `write`
    raises on a character cp1252 lacks instead of quietly dropping it.
    """

    encoding = "cp1252"

    def __init__(self):
        self.parts: list[str] = []

    def write(self, text: str) -> int:
        text.encode(self.encoding)  # UnicodeEncodeError for the arrow, like the real pipe
        self.parts.append(text)
        return len(text)

    def flush(self) -> None:
        pass


class CliTests(unittest.TestCase):
    def test_main_writes_the_checkpoint_where_asked(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "nested" / "HANDOFF.md"
            self.assertEqual(main(["--format", "md", "--no-tests", "--out", str(out)]), 0)
            self.assertIn("# Studio-Brain checkpoint", out.read_text(encoding="utf-8"))

    def test_the_brief_is_the_default_format(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            self.assertEqual(main(["--no-tests"]), 0)
        self.assertTrue(buffer.getvalue().startswith("# Resume: Studio-Brain"))

    def test_a_regenerated_checkpoint_does_not_call_itself_stale(self):
        """A write the tree needed must not describe itself with the pre-write verdict."""
        with stale_root() as (root, state, checkpoint):
            for fmt in ("md", "brief"):
                stamp = state.stat().st_mtime
                os.utime(checkpoint, (stamp - 60, stamp - 60))
                code = main(
                    ["--format", fmt, "--no-tests", "--root", str(root), "--out", str(checkpoint)]
                )
                self.assertEqual(code, 0)
                text = checkpoint.read_text(encoding="utf-8")
                self.assertNotIn("STALE", text, f"{fmt}: a file it just wrote calls itself stale")
                self.assertIn("fresh - written", text)
                self.assertEqual(check(root)[0], 0, f"{fmt}: the document and --check disagree")

    def test_a_stdout_brief_still_reports_a_stale_checkpoint(self):
        """The override is for the document being written, not for the terminal."""
        with stale_root() as (root, _state, _checkpoint):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                self.assertEqual(main(["--no-tests", "--root", str(root)]), 0)
            self.assertIn("STALE", buffer.getvalue())

    def test_the_brief_survives_a_cp1252_pipe(self):
        """`python handoff.py > brief.txt` used to die on the arrow (item 70).

        The arrow is written here rather than borrowed from the brief: the brief quotes
        `PROJECT_STATE.md`, so a reworded item would otherwise turn this test vacuous.
        """
        pipe = Cp1252Pipe()
        with contextlib.redirect_stdout(pipe):
            self.assertEqual(main(["--no-tests", "--root", str(ROOT)]), 0)
            _emit("Rig \u2192 Runbook")
        text = "".join(pipe.parts)
        self.assertIn("# Resume: Studio-Brain", text)
        self.assertIn("Rig ? Runbook", text, "what cp1252 cannot encode is replaced, never dropped")
        self.assertNotIn("\u2192", text, "an unencodable character is degraded, never written blindly")

    def test_a_real_pipe_is_reconfigured_to_utf8(self):
        """A redirected stream that CAN reconfigure keeps the arrow - as UTF-8 bytes."""
        buffer = io.BytesIO()
        pipe = io.TextIOWrapper(buffer, encoding="cp1252")
        with contextlib.redirect_stdout(pipe):
            self.assertEqual(main(["--no-tests", "--root", str(ROOT)]), 0)
            _emit("Rig \u2192 Runbook")
            pipe.flush()
        written = buffer.getvalue().decode("utf-8")  # mojibake or a raise if still cp1252
        self.assertIn("# Resume: Studio-Brain", written)
        self.assertIn("Rig \u2192 Runbook", written)


class ProtocolTests(unittest.TestCase):
    def test_the_brief_and_the_rules_state_the_same_ladder(self):
        brief = render_brief(collect(root=ROOT, run_tests=False))
        rules = (ROOT / ".clinerules").read_text(encoding="utf-8")
        for share, label, _ in PROTOCOL:
            self.assertIn(f"{share}%", brief)
            self.assertIn(label, brief)
            self.assertIn(f"{share}%", rules)
        self.assertIn("handoff.py", rules)

    def test_the_brief_and_the_checkpoint_point_at_the_start_page(self):
        brief = render_brief(collect(root=ROOT, run_tests=False))
        checkpoint = render_markdown(collect(root=ROOT, run_tests=False))
        self.assertIn("docs/START_HERE.md", brief)
        self.assertIn("docs/START_HERE.md", checkpoint, "the md prompt is built separately - it must point there too")
        self.assertTrue((ROOT / "docs" / "START_HERE.md").is_file(), "the page the brief names must exist")

    def test_the_thresholds_are_ordered_and_below_the_window(self):
        shares = [int(share) for share, _, _ in PROTOCOL]
        self.assertEqual(shares, sorted(shares))
        self.assertLess(shares[-1], 100)


class CheckpointTests(unittest.TestCase):
    """`--check` turns "did I forget the handoff?" into a machine answer."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for name in ("devices", "setups", "docs"):
            (self.root / name).mkdir()
        self.state = self.root / "PROJECT_STATE.md"
        self.state.write_text("## 7. Known issues\n\n1. **OPEN 2026-11-01 - a thread.** x\n", encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def _checkpoint(self, when):
        path = self.root / "docs" / "HANDOFF.md"
        path.write_text("# checkpoint\n", encoding="utf-8")
        os.utime(path, (when, when))
        return path

    def test_a_missing_checkpoint_is_stale(self):
        self.assertEqual(checkpoint_state(self.root), (False, "no checkpoint yet"))
        self.assertEqual(check(self.root)[0], 1)

    def test_a_checkpoint_older_than_its_sources_is_stale_and_names_one(self):
        stamp = self.state.stat().st_mtime
        self._checkpoint(stamp - 60)
        fresh, reason = checkpoint_state(self.root)
        self.assertFalse(fresh)
        self.assertIn("PROJECT_STATE.md", reason)
        code, line = check(self.root)
        self.assertEqual(code, 1)
        self.assertIn("STALE", line)

    def test_a_checkpoint_newer_than_its_sources_is_fresh(self):
        self._checkpoint(self.state.stat().st_mtime + 60)
        fresh, reason = checkpoint_state(self.root)
        self.assertTrue(fresh, reason)
        self.assertEqual(check(self.root)[0], 0)

    def test_an_edited_setup_makes_it_stale_again(self):
        stamp = self.state.stat().st_mtime
        self._checkpoint(stamp + 60)
        setup = self.root / "setups" / "rig.yaml"
        setup.write_text("schema_version: '1.0'\n", encoding="utf-8")
        os.utime(setup, (stamp + 120, stamp + 120))
        fresh, reason = checkpoint_state(self.root)
        self.assertFalse(fresh)
        self.assertIn("setups/rig.yaml", reason.replace("\\", "/"))

    def test_dirty_work_without_an_open_item_warns(self):
        self.state.write_text("## 7. Known issues\n\n1. **DONE 2026-11-01 - closed.**\n", encoding="utf-8")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=False)
        (self.root / "scratch.txt").write_text("x", encoding="utf-8")
        self.assertIn("no open item", in_flight_without_thread(self.root))
        self.state.write_text("## 7. Known issues\n\n2. **OPEN 2026-11-01 - a thread.**\n", encoding="utf-8")
        self.assertEqual(in_flight_without_thread(self.root), "")

    def test_the_hook_installer_writes_a_disposable_post_commit_hook(self):
        (self.root / ".git" / "hooks").mkdir(parents=True)
        hook = install_hook(self.root)
        self.assertEqual(hook.name, "post-commit")
        text = hook.read_text(encoding="utf-8")
        self.assertIn("handoff.py --format md --out docs/HANDOFF.md --no-tests", text)
        self.assertIn("exit 0", text, "a hook must never fail a commit")
        self.assertEqual(install_hook(self.root), hook, "installing twice is harmless")

    def test_the_hook_installer_refuses_outside_a_repository(self):
        with self.assertRaises(SystemExit):
            install_hook(self.root)

    def test_main_check_prints_one_line_and_returns_the_code(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["--check", "--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("checkpoint:", out.getvalue())

    def test_the_brief_reports_a_stale_checkpoint(self):
        stamp = self.state.stat().st_mtime
        self._checkpoint(stamp - 60)
        self.assertIn("STALE", handoff._checkpoint_brief(self.root))

    def test_the_brief_reports_a_fresh_checkpoint(self):
        self._checkpoint(self.state.stat().st_mtime + 60)
        self.assertIn("fresh", handoff._checkpoint_brief(self.root))

    def test_coverage_and_prices_degrade_honestly_in_an_empty_root(self):
        self.assertIn("unavailable", handoff._coverage_brief(self.root))
        self.assertIn("catalogue: none", handoff._prices_brief(self.root, {}))


if __name__ == "__main__":
    unittest.main()

