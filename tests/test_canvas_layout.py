"""The stored canvas layout: positions beside the rig, and nowhere else.

Phase 4, slice 1 (ROADMAP.md). A position is presentation, so the rules are narrow and
mechanical: the document is built through `schema.py` (never a hand-assembled dict), a
stored position wins over the derived one, an id the rig does not have is ignored, and
neither `validation.py` nor `runbook.py` may be able to tell that a layout file exists.

Not to be confused with `tests/test_layout.py`, which is the repository's file-geography
contract; this module is about the canvas.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import yaml

import graph
import handoff
import runbook
import validation
import viewer
from schema import SetupLayout, TONE_TOKENS, export_schemas
from validation import validate_setup

ROOT = Path(__file__).resolve().parents[1]


def rig_root(directory: str) -> Path:
    """A throwaway repository root holding one real rig, so a write cannot touch the checkout."""
    root = Path(directory)
    (root / "setups").mkdir()
    (root / "devices").mkdir()
    shutil.copy(ROOT / "inventory.yaml", root / "inventory.yaml")
    shutil.copy(ROOT / "setups" / "fsh_live.yaml", root / "setups" / "fsh_live.yaml")
    for path in (ROOT / "devices").glob("*.yaml"):
        shutil.copy(path, root / "devices" / path.name)
    return root


def write_layout(root: Path, positions: dict) -> Path:
    document = graph.layout_document("fsh_live", positions)
    path = graph.layout_path("fsh_live", root)
    path.write_text(graph.render_layout_yaml(document), encoding="utf-8")
    return path


class LayoutDocumentTests(unittest.TestCase):
    def test_the_document_round_trips_through_the_schema(self):
        document = graph.layout_document("fsh_live", {"octatrack_1": {"x": 10, "y": -20}})
        text = graph.render_layout_yaml(document)
        self.assertTrue(text.startswith(graph.LAYOUT_SCHEMA_COMMENT + "\n"), "line 1 points at the schema")
        self.assertEqual(yaml.safe_load(text), document)
        self.assertEqual(SetupLayout.model_validate(yaml.safe_load(text)).positions["octatrack_1"].x, 10.0)

    def test_the_schema_comment_names_a_schema_that_is_generated(self):
        self.assertEqual(
            graph.LAYOUT_SCHEMA_COMMENT,
            "# yaml-language-server: $schema=../schemas/setup_layout.schema.json",
        )
        with tempfile.TemporaryDirectory() as tmp:
            names = sorted(path.name for path in export_schemas(Path(tmp)))
        self.assertIn("setup_layout.schema.json", names)

    def test_a_dotted_key_is_refused_because_a_port_has_no_position(self):
        with self.assertRaises(graph.GraphError):
            graph.layout_document("fsh_live", {"octatrack_1.midi_out": {"x": 1, "y": 2}})

    def test_a_position_off_the_canvas_is_refused(self):
        with self.assertRaises(graph.GraphError):
            graph.layout_document("fsh_live", {"octatrack_1": {"x": 10**9, "y": 0}})

    def test_the_renderer_refuses_what_the_schema_rejects(self):
        with self.assertRaises(ValueError):
            graph.render_layout_yaml({"setup_id": "fsh_live", "positions": {"a.b": {"x": 1, "y": 2}}})


class StoredLayoutTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _positions(self) -> dict:
        model = graph.build_graph("fsh_live", root=self.root)
        return {node["unit_id"]: node["layout"] for node in model["nodes"]}

    def test_without_a_layout_file_the_derived_layout_is_used(self):
        self.assertIsNone(graph.load_layout("fsh_live", self.root))
        self.assertTrue(self._positions(), "the rig still draws")

    def test_a_stored_position_wins_and_the_rest_stay_derived(self):
        auto = self._positions()
        write_layout(self.root, {"octatrack_1": {"x": 1234, "y": 567}})
        moved = self._positions()
        self.assertEqual(moved["octatrack_1"], {"x": 1234.0, "y": 567.0})
        for unit_id, spot in auto.items():
            if unit_id != "octatrack_1":
                with self.subTest(unit=unit_id):
                    self.assertEqual(moved[unit_id], spot, "an unmoved machine keeps its derived position")

    def test_an_unknown_unit_id_is_ignored_not_an_error(self):
        document = graph.layout_document("fsh_live", {"octatrack_1": {"x": 1, "y": 2}})
        document["positions"]["ghost_1"] = {"x": 9, "y": 9}
        graph.layout_path("fsh_live", self.root).write_text(
            graph.render_layout_yaml(document), encoding="utf-8"
        )
        model = graph.build_graph("fsh_live", root=self.root)
        self.assertNotIn("ghost_1", [node["unit_id"] for node in model["nodes"]])
        self.assertEqual(
            next(node for node in model["nodes"] if node["unit_id"] == "octatrack_1")["layout"],
            {"x": 1.0, "y": 2.0},
        )

    def test_an_unreadable_layout_file_falls_back_to_the_derived_layout(self):
        auto = self._positions()
        graph.layout_path("fsh_live", self.root).write_text("positions: [oops\n", encoding="utf-8")
        self.assertEqual(self._positions(), auto)

    def test_a_layout_belonging_to_another_rig_is_ignored(self):
        auto = self._positions()
        document = graph.layout_document("fsh_live_2", {"octatrack_1": {"x": 1, "y": 2}})
        graph.layout_path("fsh_live", self.root).write_text(
            graph.render_layout_yaml(document), encoding="utf-8"
        )
        self.assertEqual(self._positions(), auto)

    def test_the_validator_and_the_sheet_cannot_tell_a_layout_exists(self):
        before_report = validate_setup("fsh_live", root=self.root).to_dict()
        before_sheet = runbook.render_markdown(runbook.build_runbook("fsh_live", root=self.root))
        write_layout(self.root, {"octatrack_1": {"x": 40, "y": 40}, "l6max_1": {"x": 900, "y": 10}})
        self.assertEqual(validate_setup("fsh_live", root=self.root).to_dict(), before_report)
        self.assertEqual(
            runbook.render_markdown(runbook.build_runbook("fsh_live", root=self.root)), before_sheet
        )


class ToneTests(unittest.TestCase):
    """A colour is presentation too: stored beside the rig, ignored by every arbiter."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        self.path = graph.layout_path("fsh_live", self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_tone_is_saved_and_painted_on_node_and_cable(self):
        payload = viewer.write_layout(
            "fsh_live",
            {"device_colors": {"octatrack_1": "teal"}, "cable_colors": {"midi_3": "rose"}},
            self.root,
        )
        self.assertEqual(payload["device_colors"], {"octatrack_1": "teal"})
        model = graph.build_graph("fsh_live", root=self.root)
        node = next(item for item in model["nodes"] if item["unit_id"] == "octatrack_1")
        edge = next(item for item in model["edges"] if item["id"] == "midi_3")
        self.assertEqual((node["tone"], edge["tone"]), ("teal", "rose"))

    def test_a_colour_write_keeps_the_positions_it_does_not_touch(self):
        viewer.write_layout("fsh_live", {"positions": {"octatrack_1": {"x": 12, "y": 34}}}, self.root)
        viewer.write_layout("fsh_live", {"device_colors": {"octatrack_1": "teal"}}, self.root)
        document = yaml.safe_load(self.path.read_text(encoding="utf-8"))
        self.assertEqual(document["positions"]["octatrack_1"], {"x": 12.0, "y": 34.0})
        self.assertEqual(document["device_colors"], {"octatrack_1": "teal"})

    def test_none_clears_a_colour(self):
        viewer.write_layout("fsh_live", {"device_colors": {"octatrack_1": "teal"}}, self.root)
        payload = viewer.write_layout(
            "fsh_live", {"device_colors": {"octatrack_1": None}}, self.root
        )
        self.assertEqual(payload["device_colors"], {})
        document = yaml.safe_load(self.path.read_text(encoding="utf-8"))
        self.assertNotIn("device_colors", document, "an empty map is not written")

    def test_an_unknown_tone_unit_or_cable_is_refused_and_writes_nothing(self):
        for body in (
            {"device_colors": {"octatrack_1": "chartreuse"}},
            {"device_colors": {"ghost_1": "teal"}},
            {"cable_colors": {"cable_999": "teal"}},
        ):
            with self.subTest(body=body):
                with self.assertRaises(viewer.ViewerError):
                    viewer.write_layout("fsh_live", body, self.root)
                self.assertFalse(self.path.exists(), "a refused write writes nothing")

    def test_the_tones_are_the_schemas_own_list(self):
        model = graph.build_graph("fsh_live", root=self.root)
        self.assertEqual(model["panels"]["tones"], list(TONE_TOKENS))
        self.assertIn("teal", TONE_TOKENS)

    def test_a_tone_does_not_change_the_verdict_or_the_sheet(self):
        before_report = validate_setup("fsh_live", root=self.root).to_dict()
        before_sheet = runbook.render_markdown(runbook.build_runbook("fsh_live", root=self.root))
        viewer.write_layout(
            "fsh_live",
            {"device_colors": {"octatrack_1": "teal"}, "cable_colors": {"midi_3": "rose"}},
            self.root,
        )
        self.assertEqual(validate_setup("fsh_live", root=self.root).to_dict(), before_report)
        self.assertEqual(
            runbook.render_markdown(runbook.build_runbook("fsh_live", root=self.root)), before_sheet
        )


class PruneOnWriteTests(unittest.TestCase):
    """A save writes what the rig still has - a machine it lost keeps no position.

    An add-then-undo used to leave the position (and any colour) in the file forever:
    the merge copied every stored id forward and nothing ever removed one. The rig is
    the truth, so the write path drops what the rig no longer has.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        self.path = graph.layout_path("fsh_live", self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def _stale_document(self) -> None:
        """A stored layout naming a machine and a cable this rig does not have."""
        document = graph.layout_document(
            "fsh_live",
            {"octatrack_1": {"x": 1, "y": 2}, "ghost_1": {"x": 9, "y": 9}},
            device_colors={"octatrack_1": "rose", "ghost_1": "teal"},
            cable_colors={"cable_999": "teal"},
        )
        self.path.write_text(graph.render_layout_yaml(document), encoding="utf-8")

    def test_a_stored_entry_for_a_unit_the_rig_lost_is_dropped_on_the_next_save(self):
        self._stale_document()
        viewer.write_layout("fsh_live", {"positions": {"l6max_1": {"x": 10, "y": 20}}}, self.root)
        document = yaml.safe_load(self.path.read_text(encoding="utf-8"))
        self.assertEqual(sorted(document["positions"]), ["l6max_1", "octatrack_1"])
        self.assertEqual(document["device_colors"], {"octatrack_1": "rose"})
        self.assertNotIn("cable_colors", document, "the stale colour went with the stale cable")

    def test_a_colour_write_prunes_too(self):
        """Pruning is not bolted onto the positions branch: any save reconciles the file."""
        self._stale_document()
        viewer.write_layout("fsh_live", {"device_colors": {"octatrack_1": "amber"}}, self.root)
        document = yaml.safe_load(self.path.read_text(encoding="utf-8"))
        self.assertNotIn("ghost_1", document["positions"])
        self.assertEqual(document["device_colors"], {"octatrack_1": "amber"})

    def test_a_refused_write_still_writes_nothing(self):
        self._stale_document()
        before = self.path.read_bytes()
        with self.assertRaises(viewer.ViewerError):
            viewer.write_layout("fsh_live", {"positions": {"ghost_1": {"x": 1, "y": 2}}}, self.root)
        self.assertEqual(self.path.read_bytes(), before, "a refused write leaves the file alone")


class LayoutIsNotARigTests(unittest.TestCase):
    """`setups/<id>.layout.yaml` shares the folder and the suffix, so listing rigs must be explicit."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = rig_root(self._tmp.name)
        document = graph.layout_document("fsh_live", {"octatrack_1": {"x": 5, "y": 6}})
        self.positions = graph.layout_path("fsh_live", self.root)
        self.positions.write_text(graph.render_layout_yaml(document), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def test_the_catalogue_lists_only_rigs(self):
        self.assertTrue(self.positions.is_file(), "the fixture does hold a layout file")
        ids = {row["setup_id"] for row in viewer.setup_catalogue(self.root)["setups"]}
        self.assertEqual(ids, {"fsh_live"})

    def test_the_validator_all_skips_a_layout_file(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = validation.main(["--all", "--root", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("setup: fsh_live", out.getvalue())
        self.assertNotIn("fsh_live.layout", out.getvalue())

    def test_the_handoff_does_not_treat_a_layout_as_a_rig(self):
        self.assertEqual({status.setup_id for status in handoff._rigs(self.root)}, {"fsh_live"})


if __name__ == "__main__":
    unittest.main()

