"""The read-only view model: a rig as nodes, sockets, edges and findings.

Phase 3, slice 1 (ROADMAP.md). `graph.py` is **pure**: it must not write, must not judge
(`validation.py` stays the arbiter), and must place every finding on the object it names -
a canvas renders this model instead of re-deriving anything.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import yaml

import graph
import validation
from builder import render_device_yaml

ROOT = Path(__file__).resolve().parents[1]


class GraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = graph.build_graph("fsh_live", root=ROOT)

    def test_one_node_per_participant_and_one_edge_per_connection(self):
        setup = yaml.safe_load((ROOT / "setups" / "fsh_live.yaml").read_text(encoding="utf-8"))
        self.assertEqual(
            [node["unit_id"] for node in self.model["nodes"]],
            [participant["unit_id"] for participant in setup["participants"]],
        )
        self.assertEqual(
            [edge["id"] for edge in self.model["edges"]],
            [connection["id"] for connection in setup["connections"]],
        )

    def test_every_port_is_a_socket_with_its_panel_text(self):
        node = next(node for node in self.model["nodes"] if node["unit_id"] == "l6max_1")
        self.assertEqual(len(node["ports"]), 21, "every jack of the class is a socket")
        for port in node["ports"]:
            with self.subTest(port=port["id"]):
                self.assertTrue({"id", "label", "dir", "signal", "connector", "connected"} <= set(port))

    def test_a_patched_jack_is_flagged_and_an_idle_one_is_not(self):
        node = next(node for node in self.model["nodes"] if node["unit_id"] == "l6max_1")
        ports = {port["id"]: port for port in node["ports"]}
        self.assertTrue(ports["input_8_l"]["connected"], "audio_5 lands here")
        self.assertFalse(ports["usb"]["connected"], "nothing is patched to the mixer's USB port")

    def test_a_power_inlet_is_not_a_socket(self):
        node = next(node for node in self.model["nodes"] if node["unit_id"] == "octatrack_1")
        self.assertEqual(len(node["ports"]), 13, "fourteen jacks minus the DC inlet")
        self.assertNotIn("power", {port["signal"] for port in node["ports"]})

    def test_a_bidirectional_jack_is_one_row(self):
        device = validation.load_layers(ROOT).devices["cme_h4midi_wc"]
        self.assertEqual(graph.socket_rows(device), 6, "seven jacks, one DC inlet, one row each")

    def test_edge_labels_read_like_the_panel_not_like_an_id(self):
        edge = next(edge for edge in self.model["edges"] if edge["id"] == "midi_3")
        self.assertEqual(edge["from"]["label"], "H4MIDI WC MIDI OUT 1")
        self.assertEqual(edge["to"]["label"], "Model:Samples MIDI IN")

    def test_a_display_name_adds_a_number_only_when_a_model_repeats(self):
        by_id = {node["unit_id"]: node for node in self.model["nodes"]}
        self.assertEqual(by_id["drehbank_1"]["label"], "Drehbank 1")
        self.assertEqual(by_id["l6max_1"]["label"], "L6max")
        units = {
            unit["unit_id"]: unit
            for row in self.model["panels"]["classes"]
            for unit in row["units"]
        }
        self.assertEqual(units["drehbank_2"]["label"], "Drehbank 2")
        self.assertEqual(units["mpc_1"]["label"], "MPC One G2")

    def test_every_finding_lands_on_the_object_it_names(self):
        edges = {edge["id"]: edge for edge in self.model["edges"]}
        for edge in edges.values():
            for finding in edge["findings"]:
                with self.subTest(edge=edge["id"], code=finding["code"]):
                    self.assertEqual(finding["connection_id"], edge["id"])
        self.assertIn("BALANCE_MISMATCH", [finding["code"] for finding in edges["audio_5"]["findings"]])
        self.assertIn("ADAPTER_DECLARED", [finding["code"] for finding in edges["midi_3"]["findings"]])
        painted = (
            sum(len(edge["findings"]) for edge in edges.values())
            + sum(len(node["findings"]) for node in self.model["nodes"])
            + len(self.model["panels"]["rig_findings"])
        )
        self.assertEqual(painted, sum(self.model["panels"]["counts"].values()), "nothing is double-painted or lost")

    def test_channel_sharing_paints_as_info_never_as_an_error(self):
        shared = [f for f in self.model["panels"]["rig_findings"] if f["code"] == "CHANNEL_SHARED"]
        self.assertTrue(shared, "the fsh_live rig layers several channels")
        self.assertTrue(all(finding["severity"] == "info" for finding in shared))

    def test_a_unit_scoped_finding_paints_on_its_node(self):
        planning = graph.build_graph("fsh_live_2", root=ROOT)
        node = next(node for node in planning["nodes"] if node["unit_id"] == "mpc_1")
        self.assertIn("UNIT_UNOWNED", [finding["code"] for finding in node["findings"]])

    def test_cable_facts_come_from_the_catalogue(self):
        edge = next(edge for edge in self.model["edges"] if edge["id"] == "audio_1")
        self.assertEqual((edge["cable"], edge["length_cm"], edge["cable_class"]), ("TRS 1/4", 60, "trs_1_4"))
        self.assertTrue(edge["cable_known"])
        self.assertTrue(edge["cable_priced"])

    def test_cable_totals_are_summed_once_for_the_panel(self):
        rows = self.model["panels"]["cables"]
        totals = self.model["panels"]["cable_totals"]
        self.assertEqual(totals["lines"], len(rows))
        self.assertEqual(totals["packs"], sum(row["packs"] for row in rows))
        self.assertEqual(totals["buy"], sum(row["buy"] for row in rows))
        self.assertEqual(totals["eur"], round(sum(row["cost_eur"] for row in rows), 2))
        self.assertEqual(totals["unpriced"], 0, "the catalogue prices every line of this rig")

    def test_a_rig_with_no_cable_shelf_buys_every_run(self):
        """inventory.yaml carries no cables yet, so every run is a purchase, never a pull."""
        totals = self.model["panels"]["cable_totals"]
        self.assertEqual(totals["pull"], 0)
        self.assertEqual(totals["buy"], totals["need"])

    def test_acquisitions_stay_machine_rows(self):
        """A cable is a BOM line, not an acquisition: the list may never grow a cable row."""
        for rig in ("current_studio", "fsh_live", "fsh_live_2"):
            with self.subTest(rig=rig):
                rows = graph.build_graph(rig, root=ROOT)["panels"]["acquisitions"]
                for row in rows:
                    self.assertIn("unit_id", row)
                    self.assertNotIn("class_id", row)

    def test_layout_is_deterministic_and_sources_sit_left_of_sinks(self):
        again = graph.build_graph("fsh_live", root=ROOT)
        self.assertEqual(
            [node["layout"] for node in self.model["nodes"]],
            [node["layout"] for node in again["nodes"]],
            "the same rig always draws the same way",
        )
        by_id = {node["unit_id"]: node["layout"] for node in self.model["nodes"]}
        self.assertLess(by_id["drehbank_1"]["x"], by_id["h4midi_1"]["x"], "a source is left of the middle")
        self.assertLess(by_id["h4midi_1"]["x"], by_id["samson_r6a_l_1"]["x"], "the middle is left of a sink")

    def test_every_rig_builds(self):
        for rig in ("current_studio", "fsh_live", "fsh_live_2"):
            with self.subTest(rig=rig):
                self.assertEqual(graph.build_graph(rig, root=ROOT)["setup_id"], rig)

    def test_a_card_reserves_room_for_its_sockets(self):
        """The L6max has 21 sockets, so a card is taller than any fixed row pitch.

        Checked on the **derived** layout: a stored layout is a human's drag and is allowed to put
        two cards wherever they like, so it says nothing about the auto-layout's pitch.
        """
        layers = validation.load_layers(ROOT)
        setup, _problem = validation.load_setup("fsh_live", ROOT)
        positions = graph._positions(setup, layers.devices, layers.units)
        columns: dict[float, list[str]] = {}
        for unit_id, spot in positions.items():
            columns.setdefault(spot["x"], []).append(unit_id)
        for column, unit_ids in columns.items():
            ordered = sorted(unit_ids, key=lambda unit_id: positions[unit_id]["y"])
            for above, below in zip(ordered, ordered[1:]):
                device = layers.devices.get(layers.units[above].device_id)
                with self.subTest(column=column, above=above, below=below):
                    self.assertGreaterEqual(
                        positions[below]["y"] - positions[above]["y"],
                        graph.card_height(device) + graph.COLUMN_GAP,
                        "the next card starts only after the previous card's sockets end",
                    )
        self.assertGreater(graph.card_height(layers.devices["zoom_l6max"]), 220)
        for node in self.model["nodes"]:
            self.assertGreaterEqual(node["size"]["height"], graph.CARD_HEADER)
            self.assertGreaterEqual(node["size"]["width"], 240)

    def test_the_view_model_writes_nothing(self):
        before = sorted(path.name for path in ROOT.iterdir())
        graph.build_graph("fsh_live", root=ROOT)
        self.assertEqual(sorted(path.name for path in ROOT.iterdir()), before)

    def test_the_cli_answers_check_and_json(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(graph.main(["--setup", "fsh_live", "--check"]), 0)
        self.assertIn("8 nodes, 17 edges", out.getvalue())
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(graph.main(["--setup", "fsh_live", "--json"]), 0)
        self.assertEqual(json.loads(out.getvalue())["setup_id"], "fsh_live")

    def test_a_missing_setup_is_an_error_not_an_empty_graph(self):
        with self.assertRaises(graph.GraphError):
            graph.build_graph("no_such_rig", root=ROOT)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(graph.main(["--setup", "no_such_rig"]), 1)
        self.assertIn("error:", out.getvalue())


class SettingFormTests(unittest.TestCase):
    """The Device tab's form is derived from the class: the canvas never invents an option."""

    def test_the_form_lists_globals_and_only_the_lanes_a_setting_applies_to(self):
        form = graph.setting_form("fsh_live", "octatrack_1", root=ROOT)
        keys = {entry["key"] for entry in form["settings"]}
        self.assertIn("auto_channel", keys)
        self.assertIn("t1.trig_channel", keys, "audio tracks answer a channel")
        self.assertNotIn("m1.trig_channel", keys, "trig_channel is filtered to the audio tracks")
        self.assertIn("m1.midi_channel", keys, "MIDI tracks send on a channel")
        self.assertNotIn("t1.midi_channel", keys)

    def test_a_rig_value_and_an_inherited_one_are_told_apart(self):
        form = graph.setting_form("fsh_live", "octatrack_1", root=ROOT)
        entry = next(item for item in form["settings"] if item["key"] == "t1.trig_channel")
        self.assertTrue(entry["set"])
        self.assertEqual(entry["value"], 1)
        self.assertEqual(entry["scope"], "part")
        self.assertEqual(entry["lane"], "t1")
        self.assertEqual(entry["lane_label"], "Audio Track 1")
        self.assertEqual(entry["direction"], "in")
        self.assertIsNone(entry["default"], "the manual states no factory default, so none is invented")

    def test_a_part_filter_is_honoured_for_every_lane(self):
        form = graph.setting_form("fsh_live", "l6max_1", root=ROOT)
        keys = {entry["key"] for entry in form["settings"]}
        self.assertIn("ch1.phantom", keys)
        self.assertNotIn("ch5.phantom", keys, "phantom exists on INPUT 1-4 only")
        self.assertIn("ch5.mono", keys)
        self.assertNotIn("ch7.mono", keys)

    def test_the_form_carries_the_enum_options_and_its_scope(self):
        form = graph.setting_form("fsh_live", "l6max_1", root=ROOT)
        entry = next(item for item in form["settings"] if item["key"] == "midi_out_mode")
        self.assertEqual(entry["kind"], "enum")
        self.assertEqual(entry["options"], ["Out", "Thru"])
        self.assertEqual(entry["scope"], "device")
        self.assertEqual(entry["menu_path"], "MENU > MIDI > MIDI Out Mode")

    def test_an_unknown_rig_or_unit_is_a_graph_error(self):
        with self.assertRaises(graph.GraphError):
            graph.setting_form("no_such_rig", "octatrack_1", root=ROOT)
        with self.assertRaises(graph.GraphError):
            graph.setting_form("fsh_live", "ur824_1", root=ROOT)


class ChannelPlanTests(unittest.TestCase):
    """The readable channel plan and the validator's string come from one set of rows."""

    @classmethod
    def setUpClass(cls):
        cls.model = graph.build_graph("fsh_live", root=ROOT)
        cls.plan = cls.model["panels"]["channel_plan"]

    def test_every_row_matches_the_string_it_summarises(self):
        line = self.model["panels"]["channel_map"]
        self.assertTrue(self.plan["rows"])
        for row in self.plan["rows"]:
            with self.subTest(key=row["key"]):
                self.assertEqual(row["key"], f"{row['lane']}.{row['setting']}")
                self.assertIn(f"{row['key']}={row['token']}", line)

    def test_a_send_and_an_answer_keep_their_direction(self):
        by_key = {row["key"]: row for row in self.plan["rows"]}
        self.assertEqual(by_key["m1.midi_channel"]["direction"], "out")
        self.assertEqual(by_key["t1.trig_channel"]["direction"], "in")

    def test_sharing_is_the_same_set_the_validator_reports(self):
        shared = self.plan["shared"]
        self.assertIn("9", shared)
        self.assertEqual(
            shared["9"], ["octatrack_1.m1", "octatrack_1.m5", "nord_modular_rack_1.slot_a"]
        )
        row = next(item for item in self.plan["rows"] if item["key"] == "m1.midi_channel")
        self.assertTrue(row["shared"])
        reporting = [
            finding
            for finding in self.model["panels"]["rig_findings"]
            if finding["code"] == "CHANNEL_SHARED"
        ]
        self.assertEqual(len(reporting), len(shared), "one shared channel, one finding")

    def test_lanes_and_units_are_named_for_people(self):
        row = next(item for item in self.plan["rows"] if item["key"] == "m1.midi_channel")
        self.assertEqual(row["lane_label"], "MIDI Track 1")
        self.assertEqual(row["setting_label"], "CHANNEL")
        node_label = next(
            node["label"] for node in self.model["nodes"] if node["unit_id"] == "octatrack_1"
        )
        self.assertEqual(row["unit_label"], node_label)


class PaletteDataTests(unittest.TestCase):
    """The palette is served by the model, so the canvas never joins tables of its own."""

    @classmethod
    def setUpClass(cls):
        cls.model = graph.build_graph("fsh_live", root=ROOT)

    def test_the_palette_is_classes_with_their_units(self):
        """Class-first: one entry per class the studio knows, with its units under it (item 103b)."""
        rows = self.model["panels"]["classes"]
        self.assertEqual(len({row["device_id"] for row in rows}), len(rows), "one entry per class")
        units = {unit["unit_id"]: unit for row in rows for unit in row["units"]}
        self.assertIn("mpc_1", units, "an unowned unit is offered")
        self.assertFalse(units["mpc_1"]["owned"])
        participants = {node["unit_id"] for node in self.model["nodes"]}
        for unit_id in participants:
            with self.subTest(unit=unit_id):
                self.assertTrue(units[unit_id]["in_rig"], "a unit in the rig is marked, not hidden")
        mpc = next(row for row in rows if row["device_id"] == "akai_mpc_one_g2")
        self.assertEqual(mpc["brand"], "Akai", "the palette groups by the short brand")
        self.assertEqual(1, mpc["addable"])

    def test_a_class_with_no_unit_is_still_offered(self):
        """The gap item 103b names: `devices/` is the library, `inventory.yaml` is the shelf.

        `cme_h12midi_pro` is a class nobody owns - before this structure it was invisible in the
        palette, so the only way to reach it was to type a class that already existed.
        """
        rows = {row["device_id"]: row for row in self.model["panels"]["classes"]}
        self.assertEqual(set(validation.load_layers(ROOT).devices), set(rows), "every class is browsable")
        self.assertEqual([], rows["cme_h12midi_pro"]["units"])
        self.assertEqual(0, rows["cme_h12midi_pro"]["addable"])

    def test_the_palette_is_ordered_by_type_then_brand(self):
        rows = self.model["panels"]["classes"]
        keys = [(row["category"][0] if row["category"] else "zzz", row["brand"].lower()) for row in rows]
        self.assertEqual(keys, sorted(keys))

    def test_the_cablebox_lists_classes_with_their_sold_lengths(self):
        box = self.model["panels"]["cablebox"]
        self.assertGreaterEqual(len(box), 10, "the picker needs the catalogue, not this rig's BOM")
        for item in box:
            with self.subTest(cable=item["id"]):
                self.assertTrue({"id", "name", "lengths"} <= set(item))
                self.assertTrue(item["lengths"])


    def test_the_sheet_sections_are_the_generators_own_vocabulary(self):
        """The canvas offers checkboxes from the model, never from a hard-coded list (item 133).

        `runbook.SECTIONS` is the one place a section id is defined; if the page drew its own
        list, a renamed or added part would silently stop being printable.
        """
        import runbook

        rows = self.model["panels"]["runbook_sections"]
        self.assertEqual(
            [(section.id, section.title, section.group) for section in runbook.SECTIONS],
            [(row["id"], row["title"], row["group"]) for row in rows],
        )
        self.assertEqual(
            ["need", "patch", "set"], [row["id"] for row in rows if row["group"] == "body"]
        )


class LayerReuseTests(unittest.TestCase):
    """The edit path hands its work over instead of redoing it - that is what made a cable slow."""

    def test_handed_layers_and_a_report_are_not_recomputed(self):
        layers = validation.load_layers(ROOT)
        report = validation.validate_setup("fsh_live", root=ROOT)
        with mock.patch.object(graph, "validate_setup", side_effect=AssertionError("validated again")):
            with mock.patch.object(validation, "load_device_classes", side_effect=AssertionError("reloaded")):
                model = graph.build_graph("fsh_live", root=ROOT, layers=layers, report=report)
        self.assertEqual(len(model["nodes"]), 8)
        self.assertEqual(len(model["edges"]), 17)

    def test_the_layer_cache_notices_an_edited_class(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "devices").mkdir()
            shutil.copy(ROOT / "inventory.yaml", root / "inventory.yaml")
            target = root / "devices" / "zoom_l6max.yaml"
            shutil.copy(ROOT / "devices" / "zoom_l6max.yaml", target)
            self.assertEqual(validation.load_layers(root).devices["zoom_l6max"].identity.model, "L6max")

            # Edit through the writer rather than by string surgery: canonical YAML does not quote
            # `L6max`, so a test that assumes hand-formatting breaks the moment a class is canonical.
            document = yaml.safe_load(target.read_text(encoding="utf-8"))
            document["identity"]["model"] = "L6max XL"
            target.write_text(render_device_yaml(document), encoding="utf-8")
            stamp = target.stat().st_mtime + 5
            os.utime(target, (stamp, stamp))
            self.assertEqual(validation.load_layers(root).devices["zoom_l6max"].identity.model, "L6max XL")


if __name__ == "__main__":
    unittest.main()
