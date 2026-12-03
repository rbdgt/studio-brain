"""Adding a unit to `inventory.yaml` - layer 2, written by one module.

A unit is existence, not configuration: `unit_id` + `device_id` + what the owner says. The file is
the owner's, so the writer appends one block and proves it changed nothing else - the same
discipline `collection.py` uses for the fields it owns, and the one `set_active_setup` follows for
the single `active_setup` line.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

import inventoryfile
from schema import Inventory

ROOT = Path(__file__).resolve().parents[1]


class InventoryRoot(unittest.TestCase):
    """A throwaway root with the real inventory and a class file to point a unit at."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "devices").mkdir()
        shutil.copy(ROOT / "inventory.yaml", self.root / "inventory.yaml")
        shutil.copy(ROOT / "devices" / "zoom_l6max.yaml", self.root / "devices" / "acme_thing.yaml")
        self.addCleanup(self._tmp.cleanup)

    def text(self) -> str:
        return (self.root / "inventory.yaml").read_text(encoding="utf-8")

    def document(self) -> dict:
        return yaml.safe_load(self.text())

    def original(self) -> dict:
        return yaml.safe_load((ROOT / "inventory.yaml").read_text(encoding="utf-8"))


class AddUnitTests(InventoryRoot):
    def test_a_unit_lands_inside_the_units_block(self):
        unit_id = inventoryfile.add_unit("acme_thing", label="Acme Thing", root=self.root)
        self.assertEqual("acme_thing_1", unit_id)

        document = self.document()
        self.assertEqual("acme_thing_1", document["units"][-1]["unit_id"])
        self.assertTrue(document["units"][-1]["owned"], "the owner just said this machine exists")
        self.assertEqual("Acme Thing", document["units"][-1]["label"])
        self.assertEqual([], document["cables"], "the cable block is not touched")

        text = self.text()
        self.assertLess(
            text.index("acme_thing_1"),
            text.index("cables:"),
            "a unit appended below `cables:` would not be a unit at all",
        )

    def test_the_id_is_derived_and_the_next_free_number_is_used(self):
        first = inventoryfile.add_unit("acme_thing", root=self.root)
        second = inventoryfile.add_unit("acme_thing", root=self.root)
        self.assertEqual(("acme_thing_1", "acme_thing_2"), (first, second))
        self.assertEqual(
            2, sum(1 for unit in self.document()["units"] if unit["device_id"] == "acme_thing")
        )

    def test_an_explicit_id_is_honoured_and_a_duplicate_is_refused(self):
        self.assertEqual(
            "acme_a", inventoryfile.add_unit("acme_thing", unit_id="acme_a", root=self.root)
        )
        before = self.text()
        with self.assertRaises(inventoryfile.InventoryFileError) as raised:
            inventoryfile.add_unit("acme_thing", unit_id="acme_a", root=self.root)
        self.assertIn("already", str(raised.exception))
        self.assertEqual(before, self.text(), "a refusal writes nothing")

    def test_a_unit_cannot_point_at_a_class_that_does_not_exist(self):
        with self.assertRaises(inventoryfile.UnknownClass) as raised:
            inventoryfile.add_unit("no_such_class", root=self.root)
        self.assertIn("no_such_class", str(raised.exception))
        self.assertEqual(404, raised.exception.status, "a missing class is a 404, not a bad request")

    def test_an_unusable_unit_id_is_refused(self):
        for unit_id in ("", "with space", "404_x", "_hidden"):
            with self.subTest(unit_id=unit_id):
                with self.assertRaises(inventoryfile.InventoryFileError):
                    inventoryfile.add_unit("acme_thing", unit_id=unit_id, root=self.root)

    def test_the_empty_list_form_is_handled(self):
        (self.root / "inventory.yaml").write_text(
            'schema_version: "1.0"\nunits: []\ncables: []\n', encoding="utf-8"
        )
        inventoryfile.add_unit("acme_thing", root=self.root)
        document = self.document()
        self.assertEqual(["acme_thing_1"], [unit["unit_id"] for unit in document["units"]])
        self.assertEqual([], document["cables"])
        Inventory.model_validate(document)


    def test_everything_else_in_the_file_survives(self):
        before = self.original()
        original_text = self.text()
        inventoryfile.add_unit("acme_thing", root=self.root)
        after = self.document()

        expected = dict(before)
        expected["units"] = [*before["units"], after["units"][-1]]
        self.assertEqual(expected, after, "only `units` gained an entry")

        for needle in ("# Layer 2", "# Cables the studio owns", "active_setup:"):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.text(), "a comment or pointer the writer does not own")
        for line in original_text.splitlines():
            if line.strip() and not line.rstrip().endswith(("units:", "cables: []")):
                with self.subTest(kept=line.strip()[:40]):
                    self.assertIn(line, self.text(), "a line the writer does not own was rewritten")


class ActiveSetupTests(InventoryRoot):
    def active_setup(self) -> object:
        return self.document().get("active_setup")

    def test_the_inventory_edit_touches_only_the_active_line(self):
        """The inventory is the owner's file: one line changes, the comments and prices survive."""
        original = self.text()
        self.assertTrue(inventoryfile.set_active_setup("fsh_live", root=self.root))
        updated = self.text()
        self.assertEqual(
            [line for line in original.splitlines() if not line.startswith("active_setup:")],
            [line for line in updated.splitlines() if not line.startswith("active_setup:")],
        )
        self.assertIn("active_setup: fsh_live", updated)
        self.assertEqual("fsh_live", self.active_setup())

    def test_clearing_spells_null_rather_than_dropping_the_key(self):
        self.assertTrue(inventoryfile.set_active_setup(None, root=self.root))
        self.assertIsNone(self.active_setup())
        self.assertIn("active_setup: null", self.text())

    def test_an_unusable_id_is_refused_and_writes_nothing(self):
        before = self.text()
        with self.assertRaises(inventoryfile.InventoryFileError):
            inventoryfile.set_active_setup("../escape", root=self.root)
        self.assertEqual(before, self.text())


if __name__ == "__main__":
    unittest.main()
