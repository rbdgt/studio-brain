"""The cablebox: a catalogue of cable classes and lengths, never an inventory.

Three kinds of test live here:
  * data invariants - every offer has provenance, one price per length, a 30 cm floor;
  * evidence - each catalogue row matches the observation written by
    `tools/seed_cablebox.py`, so a hand-typed price cannot drift;
  * wiring - every cable a real rig names is a class, every connection has a length,
    the build sheet prices lines from the box, and the validator says so as info.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml

import cablebox
from runbook import build_runbook, render_markdown
from schema import DeviceDefinition, InventoryUnit, SetupConfiguration
from validation import validate_configuration

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "pricing" / "observations" / "cablebox.yaml"
REAL_RIGS = ("current_studio", "fsh_live", "fsh_live_2")


def port(port_id, direction, signal, connector):
    return {"id": port_id, "label": port_id.upper(), "dir": direction, "signal": signal, "connector": connector}


def device(model, ports):
    return DeviceDefinition.model_validate(
        {"identity": {"manufacturer": "test", "model": model}, "ports": list(ports)}
    )


def setup_document(connections):
    return {
        "schema_version": "1.0",
        "setup_id": "case",
        "name": "case",
        "participants": [{"unit_id": "src_1"}, {"unit_id": "dst_1"}],
        "connections": connections,
    }


class CatalogueTests(unittest.TestCase):
    """What the catalogue itself must be true of."""

    @classmethod
    def setUpClass(cls):
        cls.box = cablebox.load()

    def test_the_catalogue_validates(self):
        self.assertGreaterEqual(len(self.box.classes), 8, "a cablebox with fewer classes is not a repository")
        self.assertEqual(self.box.currency, "EUR")

    def test_ts_is_the_default_audio_cable(self):
        defaults = [item for item in self.box.classes if item.default]
        self.assertEqual([item.id for item in defaults], ["ts_1_4"], "owner policy: TS is the default")

    def test_every_offer_has_provenance_and_a_sane_price(self):
        for item in self.box.classes:
            for offer in item.offers:
                with self.subTest(cable=item.id, length=offer.length_cm):
                    self.assertGreaterEqual(offer.length_cm, 30, "the catalogue floor is 30 cm")
                    self.assertGreater(offer.price_eur, 0)
                    self.assertTrue(offer.product, "a price without a product name is not evidence")
                    self.assertTrue(offer.url and offer.url.startswith("https://"), "a price needs its page")
                    self.assertEqual(offer.source, "thomann")
                    self.assertRegex(offer.checked or "", r"^\d{4}-\d{2}-\d{2}$")

    def test_one_offer_per_length(self):
        for item in self.box.classes:
            lengths = [offer.length_cm for offer in item.offers]
            self.assertEqual(len(lengths), len(set(lengths)), f"{item.id}: duplicate lengths")

    def test_the_insert_class_splits_into_two_ts_ends(self):
        insert = next(item for item in self.box.classes if item.id == "insert_trs_ts2")
        self.assertEqual((insert.connector_a, insert.connector_b), ("trs_1_4", "ts_1_4"))
        self.assertEqual(insert.connector_b_count, 2)

    def test_midi_adapter_classes_name_their_wiring(self):
        for item in self.box.classes:
            if "adapter" in item.name.lower():
                with self.subTest(cable=item.id):
                    self.assertIn(item.midi_trs_type, ("A", "B"))
                    self.assertIn(item.midi_trs_type, item.name, "the class name states the wiring it implements")

    def test_multi_packs_are_declared_with_a_note(self):
        for item in self.box.classes:
            for offer in item.offers:
                if offer.pack_size > 1:
                    with self.subTest(cable=item.id, length=offer.length_cm):
                        self.assertTrue(offer.notes, "a pack price must say how many cables it buys")

    def test_every_catalogue_row_matches_its_observation(self):
        ledger = yaml.safe_load(LEDGER.read_text(encoding="utf-8"))
        observed = {(row["class_id"], int(row["length_cm"])): row for row in ledger["offers"]}
        for item in self.box.classes:
            for offer in item.offers:
                key = (item.id, offer.length_cm)
                with self.subTest(cable=item.id, length=offer.length_cm):
                    self.assertIn(key, observed, "cablebox.yaml lists a length the seed never observed")
                    self.assertAlmostEqual(offer.price_eur, float(observed[key]["price_eur"]), places=2)
                    self.assertEqual(offer.url, observed[key]["url"])


class LookupTests(unittest.TestCase):
    """How a rig's cable string becomes a price."""

    def test_a_class_is_found_by_name_or_id_ignoring_case_and_spacing(self):
        for key in ("TS 1/4", "ts 1/4", "  ts   1/4  ", "ts_1_4"):
            with self.subTest(key=key):
                self.assertIsNotNone(cablebox.find(key), "names and ids both resolve")
        self.assertEqual(cablebox.find("ts_1_4").name, "TS 1/4")

    def test_an_unknown_cable_is_none_never_a_guess(self):
        self.assertIsNone(cablebox.find("no such cable"))
        self.assertIsNone(cablebox.find(""))
        self.assertIsNone(cablebox.find(None))

    def test_only_an_exact_length_is_priced(self):
        self.assertEqual(cablebox.price("TS 1/4", 60), 5.90)
        self.assertIsNone(cablebox.price("TS 1/4", 65), "a near length is never substituted")
        self.assertIsNone(cablebox.price("TS 1/4", None), "a price needs a length")

    def test_a_pack_is_divided_before_it_prices_a_line(self):
        self.assertEqual(cablebox.price("TRS 1/4", 60), 1.63, "6-piece set at 9.80")
        self.assertEqual(cablebox.price("MIDI Type A adapter", 150), 3.63, "pack of 3 at 10.90")
        item, offer = cablebox.lookup("TRS 1/4", 30)
        self.assertEqual((offer.pack_size, cablebox.unit_price_eur(offer)), (6, 1.48))

    def test_every_cable_a_real_rig_names_is_a_class(self):
        for rig in REAL_RIGS:
            document = yaml.safe_load((ROOT / "setups" / f"{rig}.yaml").read_text(encoding="utf-8"))
            for connection in document.get("connections") or []:
                with self.subTest(rig=rig, connection=connection["id"]):
                    self.assertIsNotNone(
                        cablebox.find(connection.get("cable")),
                        f"{rig}/{connection['id']} names a cable that is not in the cablebox",
                    )

    def test_every_real_rig_connection_records_a_length(self):
        for rig in REAL_RIGS:
            document = yaml.safe_load((ROOT / "setups" / f"{rig}.yaml").read_text(encoding="utf-8"))
            for connection in document.get("connections") or []:
                with self.subTest(rig=rig, connection=connection["id"]):
                    self.assertIsNotNone(connection.get("length_cm"), "a connection without length_cm cannot be priced")


class SheetTests(unittest.TestCase):
    """The build sheet prices cable lines from the catalogue, by type + length."""

    @classmethod
    def setUpClass(cls):
        cls.markdown = render_markdown(build_runbook("fsh_live", root=ROOT))

    def test_the_cable_table_uses_type_and_length(self):
        self.assertIn("| Cable | Qty × price | Total |", self.markdown)
        self.assertIn("| TS 1/4 · 60 cm | 6 × EUR 5.90 | EUR 35.40 |", self.markdown)
        self.assertIn("| TRS 1/4 · 60 cm | 6 × EUR 1.63 | EUR 9.78 |", self.markdown)
        self.assertIn("| 5-pin DIN · 100 cm | 3 × EUR 3.44 | EUR 10.32 |", self.markdown)
        self.assertIn("| MIDI Type A adapter · 150 cm | 2 × EUR 3.63 | EUR 7.26 |", self.markdown)

    def test_the_note_names_the_cablebox_source_and_date(self):
        self.assertIn("thomann 2026-11-23", self.markdown)

    def test_a_rig_override_still_beats_the_catalogue(self):
        # `_example_desk` overrides the MIDI adapter at 12 and leaves the rest to the box.
        sample = render_markdown(build_runbook("setups/_example_desk.yaml", root=ROOT))
        self.assertIn("| MIDI Type A adapter · 150 cm | 1 × EUR 12 | EUR 12 |", sample)
        self.assertIn("| TRS 1/4 · 60 cm | 4 × EUR 1.63 | EUR 6.52 |", sample)


class ValidatorTests(unittest.TestCase):
    """An unknown cable or a missing length is a data gap: info, never an error."""

    DEVICES = {
        "source_box": device("Source", [port("midi_out", "out", "midi", "din_5")]),
        "target_box": device("Target", [port("midi_in", "in", "midi", "din_5")]),
    }
    UNITS = {"src_1": InventoryUnit(unit_id="src_1", device_id="source_box", owned=True),
             "dst_1": InventoryUnit(unit_id="dst_1", device_id="target_box", owned=True)}

    def _report(self, cable, length_cm=100):
        connection = {
            "id": "c1", "signal": "midi", "from": "src_1.midi_out", "to": "dst_1.midi_in", "cable": cable,
        }
        if length_cm is not None:
            connection["length_cm"] = length_cm
        setup = SetupConfiguration.model_validate(setup_document([connection]))
        return validate_configuration(setup, self.DEVICES, self.UNITS)

    def test_a_known_cable_at_a_listed_length_is_silent(self):
        report = self._report("5-pin DIN", 100)
        self.assertEqual([f.code for f in report.info if f.code.startswith("CABLE_")], [])

    def test_an_unknown_cable_is_info(self):
        codes = [f.code for f in self._report("purple string").info]
        self.assertIn("CABLE_NOT_IN_CABLEBOX", codes)

    def test_a_missing_length_is_info(self):
        report = self._report("5-pin DIN", None)
        self.assertIn("CABLE_LENGTH_MISSING", [f.code for f in report.info])
        self.assertTrue(report.ok, "a pricing gap never blocks a rig")


if __name__ == "__main__":
    unittest.main()

