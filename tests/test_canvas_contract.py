"""The drawing layer must stay dumb: it renders the view model and judges nothing.

`graph.py` already decides what exists and `validation.py` already decides what is legal,
so a renderer that knew a finding code could invent a verdict the arbiter never gave.
These tests are the mechanical version of that rule: the frontend contains no finding
code, branches on severity in exactly one file, keeps colour in CSS, and only ever calls
the endpoints `viewer.py` serves.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
SRC = WEB / "src"

#: A finding code as validation.py spells it: upper case, at least one underscore.
CODE = re.compile(r'"([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+)"')


def missing() -> list[str]:
    """Everything the canvas is built from, so a half-deleted frontend fails loudly."""
    required = ["package.json", "index.html", "vite.config.js"]
    required += [f"src/{name}" for name in ("main.jsx", "App.jsx", "MachineNode.jsx", "CableEdge.jsx", "routing.js", "sheet.jsx", "menu.jsx", "editing.jsx", "onboarding.jsx", "classeditor.jsx", "panels.jsx", "severity.js")]
    return [path for path in required if not (WEB / path).is_file()]


def sources() -> dict[str, str]:
    return {
        path.relative_to(SRC).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(SRC.rglob("*"))
        if path.suffix in (".js", ".jsx")
    }


class CanvasContractTests(unittest.TestCase):
    def test_the_canvas_exists(self):
        self.assertEqual(missing(), [], "the frontend is missing files the contract names")

    def test_the_canvas_knows_no_finding_code(self):
        """If the UI cannot name a code, it cannot paint one the validator did not report."""
        validation = (ROOT / "validation.py").read_text(encoding="utf-8")
        codes = {match.group(1) for match in CODE.finditer(validation)}
        self.assertIn("CHANNEL_SHARED", codes, "the extractor must find the codes it is meant to forbid")
        self.assertIn("UNIT_UNOWNED", codes)
        for name, text in sources().items():
            for code in sorted(codes):
                with self.subTest(file=name, code=code):
                    self.assertNotIn(code, text, f"{name} names finding {code}; the renderer may not judge")

    def test_severity_is_branched_on_in_one_place_only(self):
        severity_file = sources().get("severity.js", "")
        self.assertIn("error", severity_file)
        self.assertIn("warning", severity_file)
        self.assertIn("info", severity_file)
        for name, text in sources().items():
            if name == "severity.js":
                continue
            for comparison in ("severity ===", "severity ==", "severity==="):
                with self.subTest(file=name):
                    self.assertNotIn(comparison, text, f"{name} branches on severity; only severity.js may map it")

    def test_colour_lives_in_css_not_in_code(self):
        for name, text in sources().items():
            with self.subTest(file=name):
                self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b", text), f"{name} hard-codes a colour")

    def test_the_canvas_calls_only_the_endpoints_the_viewer_serves(self):
        viewer = (ROOT / "viewer.py").read_text(encoding="utf-8")
        everything = "\n".join(sources().values())
        for endpoint in (
            "/api/setups",
            "/graph",
            "/api/link-ok",
            "/layout",
            "/connections",
            "/participants",
            "/settings",
            "/runbook",
            "/rename",
            "/duplicate",
            "/api/devices",
            "/api/devices/",
            "/api/units",
            "/api/vocabulary",
        ):
            with self.subTest(endpoint=endpoint):
                self.assertIn(endpoint, everything, f"the canvas never calls {endpoint}")
                self.assertIn(endpoint, viewer, f"the canvas calls {endpoint}, which the viewer does not serve")
        for route in ("/undo", "/redo"):
            self.assertIn(route, viewer, "undo and redo are served, even though the path is built")

    def test_the_canvas_writes_edit_operations_and_nothing_else(self):
        """Phase 4: layout, connections, participants and settings - each an operation, never a rig."""
        everything = "\n".join(sources().values())
        self.assertIn("method: 'PUT'", everything, "dragging a machine saves the layout")
        for verb in ("POST", "DELETE"):
            with self.subTest(verb=verb):
                self.assertIn(f"send('{verb}'", everything)
        self.assertIn("send('PATCH'", everything, "the panel retypes a cable and edits a setting")
        self.assertIn("/settings", everything, "the Device tab edits settings through the server")
        self.assertIn(
            "send('POST', '/api/setups'",
            everything,
            "the Rig menu starts a new rig, which is how a canvas reaches a rig that does not exist yet",
        )
        for label in ("Duplicate rig…", "Rename rig…", "Delete rig…"):
            with self.subTest(entry=label):
                self.assertIn(label, everything, f"the Rig menu offers {label}")
        for endpoint in ("/api/devices", "/api/units"):
            with self.subTest(endpoint=endpoint):
                self.assertIn(
                    f"send('POST', '{endpoint}'",
                    everything,
                    f"onboarding a machine writes through {endpoint}, never by hand",
                )
        self.assertIn(
            "Add a machine that isn’t listed…",
            everything,
            "the palette offers the way in for gear the inventory does not know yet",
        )
        self.assertIn(
            "send('DELETE', rigUrl())",
            everything,
            "deleting a rig is an operation on the open rig, never a hand-built path",
        )

    def test_the_palette_browses_classes_not_a_join_of_its_own(self):
        """Item 103b: the grouping arrives from `graph.py`, and the palette only draws it.

        A renderer that regrouped unit rows would be a second source of truth - and, before this,
        a class with no unit could not appear at all. The two writes it triggers are the two layer
        operations: a unit (`POST /api/units`) and a participant.
        """
        palette = sources()["editing.jsx"]
        everything = "\n".join(sources().values())
        self.assertIn("classes", palette, "the palette reads the model's class structure")
        self.assertNotIn("pool", palette, "the palette no longer joins unit rows of its own")
        self.assertIn("_classes(", (ROOT / "graph.py").read_text(encoding="utf-8"), "the model groups")
        self.assertIn("send('POST', '/api/units'", everything, "a class with no unit becomes one")
        self.assertIn("send('POST', rigUrl('/participants')", everything, "adding a machine is a participant")

    def test_a_class_is_edited_by_one_verb_only(self):
        """Item 106c: `PATCH /api/devices/{id}` is the one new write, and it is the only one.

        The class editor sends a *section*, never a document: identity, ports or notes, with the
        fingerprint it was loaded with. A second verb on a device path would be a second way to
        rewrite a class, which is exactly what the writer is there to prevent.
        """
        everything = "\n".join(sources().values())
        self.assertIn(
            "send('PATCH', `/api/devices/",
            everything,
            "the class editor saves through one PATCH on that class",
        )
        self.assertIn("fingerprint", everything, "a save carries the fingerprint it was loaded with")
        for verb in ("PUT", "DELETE", "POST"):
            with self.subTest(verb=verb):
                self.assertNotIn(
                    f"send('{verb}', `/api/devices/",
                    everything,
                    f"{verb} on a device path would be a second way to rewrite a class",
                )

    def test_the_route_is_decided_in_one_pure_module(self):
        """Item 64d: geometry has one home, so a cable and the path it follows cannot disagree.

        Two cables between the same machines used to draw on top of each other, because each edge
        asked the library for a smoothstep of its own. The lane arithmetic now lives in
        `routing.js`, which is pure - no React, no severity, no colour - so the route can be tested
        without a browser. `node --test` is the runner Node ships with (no dependency), and
        `routing.test.mjs` is where the geometry is pinned; this test only pins *where* it lives.
        """
        everything = sources()
        self.assertIn("routing.js", everything, "the route module the edge draws from")
        edge = everything["CableEdge.jsx"]
        self.assertIn("from './routing.js'", edge, "the edge draws the route routing.js computed")
        self.assertNotIn("getSmoothStepPath", edge, "geometry has one home, and it is not the edge")
        self.assertIn("roundedPath", edge, "the edge paints the points it is handed")
        self.assertIn("data.points", edge, "the shell routes the rig and hands each cable its points")
        shell = everything["App.jsx"]
        self.assertIn("routeAll", shell, "the rig is routed in one pass, so no cable is routed blind")
        self.assertIn("obstaclesOf", shell, "the shell measures the cards the cables must avoid")
        routing = everything["routing.js"]
        for library in ("@xyflow", "from 'react'", "./severity"):
            self.assertNotIn(library, routing, f"routing.js must stay pure, but it imports {library}")
        package = json.loads((WEB / "package.json").read_text(encoding="utf-8"))
        self.assertIn("node --test", package["scripts"].get("test", ""), "the route has a test bar")
        self.assertTrue((SRC / "routing.test.mjs").is_file(), "the route module's tests exist")

    def test_the_sheet_is_chosen_from_the_models_own_sections(self):
        """Item 133: the canvas offers the generator's parts as checkboxes, and sends the choice.

        The list arrives in `panels.runbook_sections`, built from `runbook.SECTIONS`, so a part
        that exists in `runbook.py` cannot be missing from the dialog and no title is typed in JS.
        The query string is asserted because a tick that was never sent would quietly print the
        whole sheet - the opposite of what the person asked for.
        """
        everything = sources()
        self.assertIn("sheet.jsx", everything, "the chooser exists")
        dialog = everything["sheet.jsx"]
        self.assertIn('type="checkbox"', dialog, "one box per part")
        self.assertIn("sections", dialog)
        self.assertIn("runbook_sections", everything["App.jsx"], "the tick list is the model's")
        self.assertIn("?sections=", everything["App.jsx"], "the selection rides in the query")
        joined = "\n".join(everything.values())
        for title in ("What you need", "Appendix C", "Connect it in this order"):
            self.assertNotIn(title, joined, f"the canvas hard-codes the section title {title!r}")

    def test_the_toolchain_is_pinned_for_this_machine(self):
        """The pin dates from a Node 21 box, where Vite 6 refused to start; a bump is deliberate."""
        package = json.loads((WEB / "package.json").read_text(encoding="utf-8"))
        self.assertTrue(package["private"], "the canvas is an app, never a published package")
        self.assertIn("@xyflow/react", package["dependencies"])
        self.assertRegex(package["devDependencies"]["vite"], r"^\^?5\.")
        self.assertEqual(
            package["engines"]["node"],
            ">=20",
            "Node 20+ is what ships `node --test`, so the engine floor is the pin that matters",
        )


if __name__ == "__main__":
    unittest.main()
