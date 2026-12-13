"""Collection-sheet import: parsing, matching, and the inventory review gate."""

from __future__ import annotations

import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import atomicfile
import yaml

from collection import (
    DEFAULT_CSV,
    CollectionError,
    SheetRow,
    _context,
    apply_proposal,
    build_proposal,
    load_mapping,
    parse_bought,
    parse_money,
    plan_collection,
    read_sheet,
    set_unit_fields,
    write_proposal,
)
from schema import DeviceDefinition, Inventory

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 11, 21)


def row(brand, model, *, serial="", price=100.0, extra=None, bought=None, owned=True, status="", line=2):
    return SheetRow(
        kind="S",
        brand=brand,
        model=model,
        serial=serial,
        price=price,
        extra=extra,
        total=None,
        bought=bought,
        in_collection=owned,
        status=status,
        line=line,
    )


def device(manufacturer, model):
    return DeviceDefinition.model_validate({"identity": {"manufacturer": manufacturer, "model": model}})


def inventory(*units):
    return Inventory.model_validate({"units": list(units)})


class ParsingTests(unittest.TestCase):
    def test_money_formats(self):
        self.assertEqual(parse_money("€ 1.100"), 1100.0)
        self.assertEqual(parse_money("€ 500,00"), 500.0)
        self.assertEqual(parse_money("€ 400"), 400.0)
        self.assertEqual(parse_money("-€ 50,00"), -50.0)
        self.assertIsNone(parse_money(""))

    def test_bought_is_day_first_and_keeps_a_bare_year(self):
        self.assertEqual(parse_bought("2010"), "2010")
        self.assertEqual(parse_bought("02/04/21"), "2021-04-02")
        self.assertEqual(parse_bought("9/10/26"), "2026-10-09")
        self.assertEqual(parse_bought("15-06-2021"), "2021-06-15")
        self.assertIsNone(parse_bought("??"))

    def test_a_bom_and_wrapped_headers_are_handled(self):
        text = (
            "Type,Brand,Model,Serial,Price,Extra,Total,\"Production\nStart\",Bought,In collection,STATUS\n"
            "S,Elektron,Octatrack MK2,A1,€ 800,,€ 800,2017,15/09/23,TRUE,\n"
            "S,Casio,CZ5000,X,€ 250,,€ 250,1985,2010,FALSE,SOLD\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sheet.csv"
            path.write_text(text, encoding="utf-8-sig")
            rows = read_sheet(path)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].price, 800.0)
        self.assertEqual(rows[0].bought, "2023-09-15")
        self.assertTrue(rows[0].owned)
        self.assertFalse(rows[1].owned)


class MatchingTests(unittest.TestCase):
    def setUp(self):
        self.devices = {
            "oct": device("Elektron Music Machines MAV AB", "Octatrack MKII"),
            "dreh": device("Doepfer Musikelektronik", "Drehbank"),
            "mpc": device("Akai Professional", "MPC One G2"),
        }

    def test_the_reviewed_map_and_serial_win(self):
        units = inventory(
            {"unit_id": "oct_1", "device_id": "oct", "owned": True, "label": "Octatrack MKII"},
            {"unit_id": "dreh_1", "device_id": "dreh", "owned": True, "label": "Drehbank"},
            {"unit_id": "dreh_2", "device_id": "dreh", "owned": True, "label": "Drehbank (2nd)"},
        )
        mapping = {
            "units": {"elektron|octatrack mk2": "oct_1", "doepfer|drehbank": ["dreh_1", "dreh_2"]},
            "by_serial": {"250570": "dreh_2", "270018": "dreh_1"},
        }
        rows = [
            row("Elektron", "Octatrack MK2", serial="A1", price=800.0),
            row("Doepfer", "Drehbank", serial="270018", price=300.0, line=3),
            row("Doepfer", "Drehbank", serial="250570", price=294.0, line=4),
        ]
        plan = plan_collection(rows, units, self.devices, mapping)
        self.assertEqual([match.unit_id for match in plan.matches], ["oct_1", "dreh_1", "dreh_2"])
        self.assertFalse(plan.ambiguous)

    def test_a_sold_row_is_excluded_not_imported(self):
        units = inventory({"unit_id": "oct_1", "device_id": "oct", "owned": True})
        plan = plan_collection([row("Elektron", "Octatrack MK2", owned=False, status="SOLD")], units, self.devices)
        self.assertFalse(plan.matches)
        self.assertEqual(plan.excluded[0][1], "SOLD")

    def test_a_row_without_a_class_is_a_gap_not_a_unit(self):
        units = inventory({"unit_id": "oct_1", "device_id": "oct", "owned": True})
        plan = plan_collection([row("Korg", "Delta", price=200.0)], units, self.devices)
        self.assertEqual([r.model for r in plan.no_class], ["Delta"])

    def test_a_class_without_a_unit_is_reported_for_review(self):
        units = inventory({"unit_id": "oct_1", "device_id": "oct", "owned": True})
        plan = plan_collection([row("Akai", "MPC One G2", price=900.0)], units, self.devices)
        self.assertEqual(plan.class_without_unit[0][1], "mpc")

    def test_two_candidates_without_a_map_are_ambiguous(self):
        units = inventory(
            {"unit_id": "dreh_1", "device_id": "dreh", "owned": True, "label": "Drehbank"},
            {"unit_id": "dreh_2", "device_id": "dreh", "owned": True, "label": "Drehbank"},
        )
        plan = plan_collection([row("Doepfer", "Drehbank")], units, self.devices)
        self.assertFalse(plan.matches)
        self.assertIn("several plausible units", plan.ambiguous[0][1])

    def test_a_private_local_map_can_add_serials_without_committing_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "collection_map.yaml"
            base.write_text("units:\n  \"doepfer|drehbank\": [dreh_1, dreh_2]\n", encoding="utf-8")
            (Path(tmp) / "collection_map.local.yaml").write_text(
                "by_serial:\n  \"270018\": dreh_2\n", encoding="utf-8"
            )
            mapping = load_mapping(base)
        self.assertEqual(mapping["by_serial"]["270018"], "dreh_2")
        self.assertIn("doepfer|drehbank", mapping["units"])


class ProposalTests(unittest.TestCase):
    def setUp(self):
        self.devices = {"oct": device("Elektron Music Machines MAV AB", "Octatrack MKII")}
        self.units = inventory({"unit_id": "oct_1", "device_id": "oct", "owned": True, "label": "Octatrack MKII"})
        self.mapping = {"units": {"elektron|octatrack mk2": "oct_1"}, "by_serial": {}}

    def test_paid_extra_and_date_become_one_reviewable_change(self):
        rows = [row("Elektron", "Octatrack MK2", price=800.0, extra=20.0, bought="2023-09-15")]
        plan = plan_collection(rows, self.units, self.devices, self.mapping)
        proposal = build_proposal(plan, self.units, today=TODAY, source="sheet.csv")
        change = proposal["changes"]["oct_1"]
        self.assertEqual(change["price_paid_eur"], {"old": None, "new": 800})
        self.assertEqual(change["price_extra_eur"], {"old": None, "new": 20})
        self.assertEqual(change["price_paid_date"], {"old": None, "new": "2023-09-15"})
        self.assertEqual(proposal["summary"]["units_with_changes"], 1)

    def test_a_second_import_with_the_same_values_is_a_no_op(self):
        units = inventory(
            {
                "unit_id": "oct_1",
                "device_id": "oct",
                "owned": True,
                "price_paid_eur": 800,
                "price_extra_eur": 20,
                "price_paid_date": "2023-09-15",
            }
        )
        plan = plan_collection(
            [row("Elektron", "Octatrack MK2", price=800.0, extra=20.0, bought="2023-09-15")],
            units,
            self.devices,
            self.mapping,
        )
        proposal = build_proposal(plan, units, today=TODAY, source="sheet.csv")
        self.assertEqual(proposal["changes"], {})


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "pricing").mkdir()
        (self.root / "inventory.yaml").write_text(
            "schema_version: \"1.0\"\n"
            "active_setup: \"current\"\n"
            "units:\n"
            "  - unit_id: \"oct_1\"\n"
            "    device_id: \"oct\"\n"
            "    owned: true\n"
            "    label: \"Octatrack\"\n"
            "    # keep this comment\n"
            "  - unit_id: \"other_1\"\n"
            "    device_id: \"other\"\n"
            "    owned: true\n",
            encoding="utf-8",
        )
        self.proposal = {
            "generated_at": TODAY.isoformat(),
            "source": "sheet.csv",
            "errors": [],
            "changes": {
                "oct_1": {
                    "price_paid_eur": {"old": None, "new": 800},
                    "price_extra_eur": {"old": None, "new": 20},
                    "price_paid_date": {"old": None, "new": "2023-09-15"},
                }
            },
        }

    def tearDown(self):
        self._tmp.cleanup()

    def test_apply_writes_only_the_paid_fields_and_keeps_comments(self):
        write_proposal(self.proposal, self.root / "pricing" / "collection.proposal.yaml")
        apply_proposal(root=self.root)
        text = (self.root / "inventory.yaml").read_text(encoding="utf-8")
        document = yaml.safe_load(text)
        self.assertIn("# keep this comment", text)
        self.assertEqual(document["units"][0]["price_paid_eur"], 800)
        self.assertEqual(document["units"][0]["price_extra_eur"], 20)
        self.assertEqual(document["units"][0]["price_paid_date"], "2023-09-15")
        self.assertEqual(document["units"][1], {"unit_id": "other_1", "device_id": "other", "owned": True})

    def test_dry_run_leaves_the_file_alone(self):
        write_proposal(self.proposal, self.root / "pricing" / "collection.proposal.yaml")
        before = (self.root / "inventory.yaml").read_text(encoding="utf-8")
        apply_proposal(root=self.root, dry_run=True)
        self.assertEqual((self.root / "inventory.yaml").read_text(encoding="utf-8"), before)

    def test_a_failed_replace_never_touches_the_owner_file(self):
        """The inventory holds serials and paid prices, so it is replaced, never rewritten in place.

        The 2026-12-12 audit (item 136, finding 15) found this path writing with a plain
        `write_text` while `inventoryfile` used `atomic_write` for the same owner's file: a disk
        that filled between truncate and write could have left a studio that no longer loads.
        """
        write_proposal(self.proposal, self.root / "pricing" / "collection.proposal.yaml")
        before = (self.root / "inventory.yaml").read_bytes()
        with mock.patch("atomicfile.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                apply_proposal(root=self.root)
        self.assertEqual(
            (self.root / "inventory.yaml").read_bytes(),
            before,
            "a failed apply must leave the owner's file byte-identical",
        )

    def test_a_proposal_with_mapping_errors_is_refused(self):
        self.proposal["errors"] = ["line 2: mapping points at unknown unit 'nope'"]
        write_proposal(self.proposal, self.root / "pricing" / "collection.proposal.yaml")
        with self.assertRaises(CollectionError):
            apply_proposal(root=self.root)

    def test_an_unknown_unit_is_refused(self):
        with self.assertRaises(CollectionError):
            set_unit_fields((self.root / "inventory.yaml").read_text(encoding="utf-8"), "nope", {"price_paid_eur": 1})


class LastUnitAndSeparatorTests(unittest.TestCase):
    """The real inventory ends `units:` with blank lines, a comment block and `cables: []`.

    The first version walked from a unit to the next `- unit_id:` or to end-of-file, so a unit
    that happened to be LAST swallowed the `cables:` section and indented its own fields under
    it - the file stopped parsing. It also consumed the blank line that separates two units.
    """

    INVENTORY = (
        'schema_version: "1.0"\n'
        'active_setup: "current"\n'
        "units:\n"
        '  - unit_id: "first_1"\n'
        '    device_id: "first"\n'
        "    owned: true\n"
        "\n"
        '  - unit_id: "last_1"\n'
        '    device_id: "last"\n'
        "    owned: true\n"
        '    label: "Last"\n'
        "\n"
        "\n"
        "# Cables the studio owns.\n"
        "cables: []\n"
    )

    def test_a_field_added_to_the_last_unit_keeps_the_file_loadable(self):
        text = set_unit_fields(self.INVENTORY, "last_1", {"price_paid_eur": 200, "price_paid_date": "2021"})
        document = yaml.safe_load(text)  # raised a ParserError before the fix
        self.assertEqual(200, document["units"][1]["price_paid_eur"])
        self.assertEqual("2021", document["units"][1]["price_paid_date"])
        self.assertEqual([], document["cables"])
        self.assertIn("# Cables the studio owns.", text)

    def test_the_blank_line_between_two_units_survives(self):
        text = set_unit_fields(self.INVENTORY, "first_1", {"price_paid_eur": 5})
        self.assertIn('    price_paid_eur: 5\n\n  - unit_id: "last_1"', text)

    def test_the_blank_lines_before_the_cables_section_survive(self):
        text = set_unit_fields(self.INVENTORY, "last_1", {"price_paid_eur": 200})
        self.assertIn('    price_paid_eur: 200\n\n\n# Cables the studio owns.', text)


class FieldOrderTests(unittest.TestCase):
    """Item 87: a price correction must be a one-line diff, not a reshuffle of the unit block."""

    INVENTORY = (
        'schema_version: "1.0"\n'
        "units:\n"
        '  - unit_id: "u1"\n'
        '    device_id: "d"\n'
        "    owned: true\n"
        "    price_paid_eur: 300\n"
        "    price_paid_date: '2020'\n"
        '    notes: "keep me"\n'
        "\n"
        "cables: []\n"
    )

    def test_a_changed_price_stays_where_it_was(self):
        text = set_unit_fields(self.INVENTORY, "u1", {"price_paid_eur": 350})
        self.assertIn(
            "    price_paid_eur: 350\n    price_paid_date: '2020'\n    notes: \"keep me\"\n",
            text,
            "the corrected price must stay above the date and the notes it belongs with",
        )

    def test_reapplying_the_same_values_changes_nothing(self):
        once = set_unit_fields(self.INVENTORY, "u1", {"price_paid_eur": 300, "price_paid_date": "2020"})
        self.assertEqual(self.INVENTORY, once, "an unchanged value must not rewrite the block")


class InventoryMatchesSheetTests(unittest.TestCase):
    """The committed inventory must already agree with the owner's sheet.

    A paid price written onto the wrong unit appears as TWO proposal changes (one unit losing a value,
    another gaining one), so this is the guard for the class of mistake that briefly put the MS2000's
    price on the MioXL. It also catches ordinary drift after the sheet is edited.

    A clone without the gitignored sheet still passes: the check simply cannot run there.
    """

    def setUp(self):
        if not DEFAULT_CSV.exists():
            self.skipTest("the owner's collection sheet is not in this clone (it is gitignored)")

    def test_the_committed_inventory_has_no_pending_price_changes(self):
        # `_context` is the same inventory+devices loader the CLI uses, so the test judges the real files.
        inventory, devices = _context(ROOT)
        plan = plan_collection(read_sheet(DEFAULT_CSV), inventory, devices, load_mapping())
        proposal = build_proposal(plan, inventory, today=date.today(), source=DEFAULT_CSV.name)
        self.assertEqual([], proposal["errors"], "the mapping has errors")
        self.assertEqual([], proposal["ambiguous"], "a row is ambiguous - it cannot be imported")
        self.assertEqual(
            {},
            proposal["changes"],
            "inventory.yaml disagrees with the collection sheet - run `collection.py import` and review",
        )


if __name__ == "__main__":
    unittest.main()

