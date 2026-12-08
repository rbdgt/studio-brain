"""Coverage ledger: status derivation from files, and the catalog joins."""

from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from coverage import build_ledger, main, manual_status, render, suggest_id

ROOT = Path(__file__).resolve().parents[1]

HEADERS = "Type,Brand,Model,Serial,Price,Extra,Total,Bought,In collection,STATUS\n"


def manual_text(device_id: str, headings=(1, 2, 3, 4, 5, 6, 7)) -> str:
    body = "---\ndevice_id: \"%s\"\nmanufacturer: \"X\"\nmodel: \"Y\"\nmanual_version: \"1\"\n---\n\n" % device_id
    body += "\n\n".join(f"## {number}. Section {number}" for number in headings)
    return body + "\n"


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for folder in ("devices", "manuals", "manuals/raw", "pdfs_to_process"):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        (self.root / "devices" / "done_device.yaml").write_text(
            "schema_version: \"1.0\"\nidentity:\n  manufacturer: Done\n  model: Done\n", encoding="utf-8"
        )
        (self.root / "manuals" / "done_device.md").write_text(manual_text("done_device"), encoding="utf-8")
        (self.root / "manuals" / "incomplete_device.md").write_text(
            manual_text("incomplete_device", headings=(1, 2, 3, 4, 5, 6)), encoding="utf-8"
        )
        (self.root / "manuals" / "raw" / "done_raw.md").write_text("raw", encoding="utf-8")
        (self.root / "manuals" / "raw" / "other_raw.md").write_text("raw", encoding="utf-8")
        for name in ("done.pdf", "queued.pdf", "supplement.pdf", "other.pdf"):
            (self.root / "pdfs_to_process" / name).write_text("", encoding="utf-8")
        (self.root / "inventory.yaml").write_text(
            "schema_version: \"1.0\"\nunits:\n"
            "  - unit_id: \"done_1\"\n    device_id: \"done_device\"\n    owned: true\n"
            "  - unit_id: \"orphan_1\"\n    device_id: \"orphan_device\"\n    owned: true\n",
            encoding="utf-8",
        )
        (self.root / "docs").mkdir()
        (self.root / "docs" / "sheet.csv").write_text(
            HEADERS
            + "S,Done,Done,,100,,,,TRUE,\n"
            + "S,Brand,Incomplete,,100,,,,TRUE,\n"
            + "S,Brand,Queued,,100,,,,TRUE,\n"
            + "S,Brand,Supplement,,100,,,,TRUE,\n"
            + "S,Brand,Unmapped,,100,,,,TRUE,\n"
            + "S,Brand,Sold,,100,,,,FALSE,SOLD\n",
            encoding="utf-8",
        )
        (self.root / "catalog.yaml").write_text(
            "devices:\n"
            "  done_device:\n    sheet: \"done|done\"\n    family: done\n    raw: \"done_raw\"\n    pdf: \"done.pdf\"\n"
            "  incomplete_device:\n    sheet: \"brand|incomplete\"\n    family: b\n"
            "  queued_device:\n    sheet: \"brand|queued\"\n    family: b\n    pdf: \"queued.pdf\"\n"
            "  supplement_device:\n    sheet: \"brand|supplement\"\n    family: b\n    pdf: \"supplement.pdf\"\n    needs_manual: true\n",
            encoding="utf-8",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def ledger(self):
        return build_ledger(self.root, csv_path=self.root / "docs" / "sheet.csv")

    def test_status_is_derived_from_the_files(self):
        ledger = self.ledger()
        rows = {row.device_id: row for row in ledger.rows}
        self.assertEqual(rows["done_device"].next_action, "done")
        self.assertEqual(rows["done_device"].units, ["done_1"])
        self.assertEqual(rows["incomplete_device"].next_action, "fix manual headings")
        self.assertEqual(rows["queued_device"].next_action, "ingest PDF, then normalize")
        self.assertTrue(rows["queued_device"].pdf)
        self.assertEqual(rows["supplement_device"].next_action, "full manual needed (shared guide only)")

    def test_an_incomplete_manual_is_an_error(self):
        ledger = self.ledger()
        self.assertTrue(any("seven headings" in error for error in ledger.errors))

    def test_unmapped_rows_get_a_suggestion_and_sold_is_excluded(self):
        ledger = self.ledger()
        self.assertEqual([item["suggested_id"] for item in ledger.unmapped], ["brand_unmapped"])
        self.assertNotIn("sold", " ".join(item["suggested_id"] for item in ledger.unmapped))

    def test_unclaimed_files_and_inventory_only_units_are_named(self):
        ledger = self.ledger()
        self.assertIn("other_raw", ledger.unclaimed_raw)
        self.assertIn("other.pdf", ledger.unclaimed_pdf)
        self.assertEqual(ledger.inventory_only, [{"device_id": "orphan_device", "units": ["orphan_1"]}])

    def test_duplicate_sheet_keys_are_refused(self):
        (self.root / "catalog.yaml").write_text(
            "devices:\n"
            "  a:\n    sheet: \"done|done\"\n"
            "  b:\n    sheet: \"done|done\"\n",
            encoding="utf-8",
        )
        self.assertTrue(any("claimed by" in error for error in self.ledger().errors))

    def test_manual_status_and_suggestions(self):
        self.assertEqual(manual_status(self.root / "manuals" / "done_device.md"), "ok")
        self.assertEqual(manual_status(self.root / "manuals" / "incomplete_device.md"), "incomplete")
        self.assertEqual(manual_status(self.root / "manuals" / "nope.md"), "missing")
        self.assertEqual(suggest_id("Critter & Guitari", "Organelle S"), "critter_guitari_organelle_s")


class PortabilityTests(unittest.TestCase):
    """The owner's PDFs live on one machine only (item 127b).

    `check` must therefore distinguish "this machine does not hold the originals"
    (a state: note, never a failure) from "the catalog names a PDF that is not
    here although others are" (a real inconsistency).
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for folder in ("devices", "manuals", "manuals/raw", "pdfs_to_process", "docs"):
            (self.root / folder).mkdir(parents=True, exist_ok=True)
        (self.root / "devices" / "box.yaml").write_text(
            'schema_version: "1.0"\nidentity:\n  manufacturer: Box\n  model: One\n', encoding="utf-8"
        )
        (self.root / "manuals" / "box.md").write_text(manual_text("box"), encoding="utf-8")
        for name in ("box.pdf", "second.pdf"):
            (self.root / "pdfs_to_process" / name).write_text("", encoding="utf-8")
        (self.root / "inventory.yaml").write_text(
            'schema_version: "1.0"\nunits:\n  - unit_id: "box_1"\n    device_id: "box"\n    owned: true\n',
            encoding="utf-8",
        )
        (self.root / "docs" / "sheet.csv").write_text(HEADERS + "S,Box,One,,100,,,,TRUE,\n", encoding="utf-8")
        (self.root / "catalog.yaml").write_text(
            "devices:\n"
            '  box:\n    sheet: "box|one"\n    family: box\n    raw: "box"\n    pdf: "box.pdf"\n'
            '  gone:\n    family: box\n    pdf: "second.pdf"\n',
            encoding="utf-8",
        )

    def tearDown(self):
        self._tmp.cleanup()

    def sheet(self) -> Path:
        return self.root / "docs" / "sheet.csv"

    def ledger(self):
        return build_ledger(self.root, csv_path=self.sheet())

    def test_absent_originals_are_a_note_not_an_inconsistency(self):
        shutil.rmtree(self.root / "pdfs_to_process")
        ledger = self.ledger()
        self.assertEqual([error for error in ledger.errors if "PDF" in error], [])
        self.assertEqual(len(ledger.infos), 1)
        self.assertIn("2 catalogued PDF", ledger.infos[0])
        self.assertIn("notes:", "\n".join(render(ledger)))

    def test_a_named_pdf_missing_where_the_originals_live_is_still_an_error(self):
        (self.root / "pdfs_to_process" / "box.pdf").unlink()
        ledger = self.ledger()
        self.assertTrue(any("box: none of the catalog PDFs exist" in error for error in ledger.errors))
        self.assertEqual(ledger.infos, [])

    def test_check_is_green_on_a_machine_without_the_originals(self):
        shutil.rmtree(self.root / "pdfs_to_process")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main(["check", "--root", str(self.root), "--csv", str(self.sheet())])
        self.assertEqual(code, 0)
        self.assertIn("coverage OK", out.getvalue())

    def test_report_without_the_sheet_is_a_clean_refusal(self):
        self.sheet().unlink()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = main(["report", "--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("error:", err.getvalue())
        self.assertIn("collection CSV not found", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())


if __name__ == "__main__":
    unittest.main()
