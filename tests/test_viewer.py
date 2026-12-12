"""The canvas's API: one passthrough to the view model, one verdict from the validator.

Phase 3, slice 2 (ROADMAP.md). `graph.py` is the view model and `validation.py` is the
arbiter, so the server between them must add nothing: the graph endpoint returns exactly
`graph.build_graph()`, and the link endpoint returns exactly `port_link_ok()` asked with
the rig's resolved settings. Both are proven here without a browser and without `httpx` -
the ASGI app is called directly.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import shutil
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import yaml

import devicefile
import graph
import runbook
import setupfile
import viewer
from schema import SetupConnection, SetupParticipant
from validation import (
    load_device_classes,
    load_inventory,
    load_setup,
    port_link_ok,
    resolved_settings,
    validate_setup,
)

ROOT = Path(__file__).resolve().parents[1]


def call_full(app, method: str, path: str, payload: dict | None = None) -> tuple[int, dict, object]:
    """Drive the ASGI app once and return status, headers and the parsed body.

    JSON responses come back parsed; the built canvas and a generated sheet come back as text,
    because a page fetched from `/` is HTML, not JSON.
    """
    body = b"" if payload is None else json.dumps(payload).encode("utf-8")
    route, _, query = path.partition("?")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": route,
        "raw_path": route.encode("utf-8"),
        "query_string": query.encode("utf-8"),
        "root_path": "",
        "headers": [
            (b"host", b"testserver"),
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode("ascii")),
        ],
        "client": ("127.0.0.1", 1234),
        "server": ("testserver", 80),
    }
    messages: list[dict] = []

    async def receive() -> dict:
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message: dict) -> None:
        messages.append(message)

    asyncio.run(app(scope, receive, send))
    start = next(m for m in messages if m["type"] == "http.response.start")
    headers = {key.decode("utf-8", "replace"): value.decode("utf-8", "replace") for key, value in start.get("headers", [])}
    raw = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    text = raw.decode("utf-8", "replace")
    try:
        parsed = json.loads(text) if text else None
    except json.JSONDecodeError:
        parsed = text
    return start["status"], headers, parsed


def call(app, method: str, path: str, payload: dict | None = None) -> tuple[int, object]:
    """Status and body only - what most endpoints need; `call_full` adds the headers."""
    status, _headers, body = call_full(app, method, path, payload)
    return status, body


class CatalogueTests(unittest.TestCase):
    def test_the_catalogue_lists_runnable_rigs_and_marks_the_active_one(self):
        catalogue = viewer.setup_catalogue(ROOT)
        ids = [row["setup_id"] for row in catalogue["setups"]]
        self.assertEqual(ids, sorted(ids), "the list is stable, so the UI's select does not jump")
        self.assertNotIn("example_desk", ids, "underscore templates are formatting references, never rigs")
        self.assertIn("fsh_live", ids)
        self.assertEqual(catalogue["active_setup"], "current_studio")
        self.assertEqual(
            [row["setup_id"] for row in catalogue["setups"] if row["active"]],
            ["current_studio"],
            "exactly one rig is active; the flag comes from inventory.yaml",
        )


class GraphEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = viewer.create_app(ROOT)

    def test_the_graph_endpoint_is_a_pure_passthrough(self):
        status, payload = call(self.app, "GET", "/api/setups/fsh_live/graph")
        self.assertEqual(status, 200)
        self.assertEqual(payload, graph.build_graph("fsh_live", root=ROOT), "the server adds nothing")

    def test_an_unknown_rig_is_404_not_an_empty_graph(self):
        status, payload = call(self.app, "GET", "/api/setups/no_such_rig/graph")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)

    def test_health_says_whether_the_canvas_was_built(self):
        status, payload = call(self.app, "GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(set(payload), {"ok", "canvas_built", "setups"})
        self.assertEqual(payload["setups"], len(viewer.setup_catalogue(ROOT)["setups"]))



class LinkEndpointTests(unittest.TestCase):
    """Slice 2b: drag a cable, get the validator's verdict, write nothing."""

    @classmethod
    def setUpClass(cls):
        cls.app = viewer.create_app(ROOT)
        cls.before = sorted(path.name for path in ROOT.iterdir())

    def test_a_legal_pair_is_legal(self):
        status, payload = call(
            self.app,
            "POST",
            "/api/link-ok",
            {
                "setup_id": "fsh_live",
                "from": "drehbank_1.midi_out_thru_merge",
                "to": "h4midi_1.din_in_2",
                "cable": "5-pin DIN",
            },
        )
        self.assertEqual(status, 200)
        self.assertTrue(payload["ok"])
        self.assertIn("MIDI_POLARITY_AGNOSTIC", [finding["code"] for finding in payload["findings"]])

    def test_an_out_to_out_pair_is_a_verdict_not_a_crash(self):
        status, payload = call(
            self.app,
            "POST",
            "/api/link-ok",
            {"setup_id": "fsh_live", "from": "samples_1.main_out_l", "to": "l6max_1.aux_send_1"},
        )
        self.assertEqual(status, 200, "a bad cable is data, not an HTTP error")
        self.assertFalse(payload["ok"])
        self.assertEqual(payload["severity"], "error")
        self.assertIn("DIRECTION_INVALID", [finding["code"] for finding in payload["findings"]])

    def test_the_verdict_is_the_validators_own_asked_with_the_rigs_settings(self):
        setup, _ = load_setup("fsh_live", ROOT)
        devices, _ = load_device_classes(ROOT)
        inventory, _ = load_inventory(ROOT)
        units = {unit.unit_id: unit for unit in inventory.units}
        participants = {participant.unit_id: participant for participant in setup.participants}
        cable = "MIDI Type A adapter"
        sender = devices[units["samples_1"].device_id]
        receiver = devices[units["nord_modular_rack_1"].device_id]
        expected = port_link_ok(
            sender,
            "midi_out_thru",
            receiver,
            "midi_in",
            cable=cable,
            settings_a=resolved_settings(sender, participants["samples_1"]),
            settings_b=resolved_settings(receiver, participants["nord_modular_rack_1"]),
        )
        status, payload = call(
            self.app,
            "POST",
            "/api/link-ok",
            {
                "setup_id": "fsh_live",
                "from": "samples_1.midi_out_thru",
                "to": "nord_modular_rack_1.midi_in",
                "cable": cable,
            },
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["ok"], expected.ok)
        self.assertEqual([finding["code"] for finding in payload["findings"]], expected.codes)
        self.assertEqual(payload["severity"], expected.severity)

    def test_a_unit_that_is_not_a_participant_is_404(self):
        status, payload = call(
            self.app,
            "POST",
            "/api/link-ok",
            {"setup_id": "fsh_live", "from": "ur824_1.input_1", "to": "l6max_1.input_1"},
        )
        self.assertEqual(status, 404)
        self.assertIn("ur824_1", payload["error"])

    def test_a_malformed_endpoint_and_a_missing_body_are_400(self):
        status, payload = call(
            self.app, "POST", "/api/link-ok", {"setup_id": "fsh_live", "from": "no_dot", "to": "l6max_1.input_1"}
        )
        self.assertEqual(status, 400)
        self.assertIn("error", payload)
        status, _payload = call(self.app, "POST", "/api/link-ok", {"setup_id": "fsh_live"})
        self.assertEqual(status, 400)

    def test_asking_about_a_cable_never_writes(self):
        call(
            self.app,
            "POST",
            "/api/link-ok",
            {"setup_id": "fsh_live", "from": "samples_1.main_out_l", "to": "octatrack_1.input_c"},
        )
        self.assertEqual(sorted(path.name for path in ROOT.iterdir()), self.before)


class AppShapeTests(unittest.TestCase):
    def test_the_api_layer_declares_the_routes_the_canvas_calls(self):
        paths = {getattr(route, "path", None) for route in viewer.create_app(ROOT, api_only=True).routes}
        for expected in ("/api/health", "/api/setups", "/api/setups/{setup_id}/graph", "/api/link-ok"):
            with self.subTest(path=expected):
                self.assertIn(expected, paths)
        self.assertNotIn("/", paths, "--api-only serves no canvas, which is what the Vite dev proxy wants")

    def test_the_built_canvas_is_served_as_the_app(self):
        if not viewer.canvas_built(ROOT):
            self.skipTest("web/dist is not built in this checkout; run npm --prefix web run build")
        status, body = call(viewer.create_app(ROOT), "GET", "/")
        self.assertEqual(status, 200, "the built canvas is served from web/dist")
        self.assertIn('id="root"', body, "the page is the SPA, not a JSON error")

    def test_a_missing_build_is_explained_in_the_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "web" / "src").mkdir(parents=True)
            status, body = call(viewer.create_app(root), "GET", "/")
        self.assertEqual(status, 503)
        self.assertIn("canvas is not built", body, "a browser gets a page, not raw JSON")
        self.assertIn("cd web; npm install", body, "the page names the command that fixes it")

    def test_the_cli_check_names_every_rig_without_starting_a_server(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(viewer.main(["--check"]), 0)
        text = out.getvalue()
        self.assertIn("fsh_live", text)
        self.assertIn("viewer:", text)


class CanvasBuildTests(unittest.TestCase):
    """`web/dist` is derived, so the server must be honest about a missing or stale build.

    A fresh clone has no `web/dist` (it is gitignored) and the API stays up either way - only
    the page is lost, which is exactly the failure that looks like "viewer.py is broken".
    These tests pin the three states and the words the CLI uses for them.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def write(self, relative: str, text: str = "// source\n") -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_a_checkout_without_a_build_names_the_command_that_builds_it(self):
        self.write("web/src/App.jsx")
        self.assertEqual(viewer.canvas_state(self.root), "missing")
        note = viewer.startup_note(self.root)
        self.assertIsNotNone(note)
        self.assertIn("the canvas is not built", note)
        self.assertIn(
            "cd web; npm install",
            note,
            "the fix is install + build, not a rebuild alone",
        )

    def test_every_instruction_names_the_install_command_that_works(self):
        """Item 132: the install command in the docs, the page and the editor task must be the one
        that works.

        `npm --prefix web install` dies from the repository root with ENOENT, because npm resolves
        the install root from the working directory and the root has no `package.json` (item 130a
        corrected the docs). The viewer's own hint, `web/README.md` and the `Canvas: build` task
        kept printing it - the worst places for it, since that is what a first-run user reads. This
        asserts the *instruction*, not the prose: a file may still quote the broken form while
        explaining why it fails, which `docs/GENERATION.md` does on purpose.
        """
        self.assertIn("cd web; npm install", viewer.BUILD_HINT, "the hint names the install that works")
        self.assertNotIn("npm --prefix web install", viewer.BUILD_HINT, "and not the prefixed form")

        tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))
        build = next(task for task in tasks["tasks"] if task["label"] == "Canvas: build")
        self.assertIn("cd web; npm install", build["command"], "the task runs the install that works")

        readme = (ROOT / "web" / "README.md").read_text(encoding="utf-8")
        self.assertIn("cd web; npm install", readme, "the first-run block names it")

    def test_a_build_older_than_its_source_is_stale(self):
        built = self.write("web/dist/index.html", '<div id="root"></div>')
        old = time.time() - 3600
        os.utime(built, (old, old))
        self.write("web/src/App.jsx")
        self.assertEqual(viewer.canvas_state(self.root), "stale")
        self.assertIn("npm --prefix web run build", viewer.startup_note(self.root))

    def test_a_fresh_build_needs_no_line(self):
        self.write("web/src/App.jsx")
        self.write("web/dist/index.html", '<div id="root"></div>')
        self.assertEqual(viewer.canvas_state(self.root), "built")
        self.assertIsNone(viewer.startup_note(self.root))

    def test_api_only_never_warns_because_it_serves_no_page(self):
        self.write("web/src/App.jsx")
        self.assertIsNone(viewer.startup_note(self.root, api_only=True))

    def test_the_cli_check_calls_a_build_older_than_its_source_stale(self):
        self.write("web/src/App.jsx")
        built = self.write("web/dist/index.html", '<div id="root"></div>')
        old = time.time() - 3600
        os.utime(built, (old, old))
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(viewer.main(["--check", "--root", str(self.root)]), 0)
        self.assertIn("stale", out.getvalue(), "--check has to say the page no longer matches the code")


class LayoutEndpointTests(unittest.TestCase):
    """Phase 4, slice 1: the canvas may save positions, and it may not save a rig.

    Every test runs in a throwaway root, so a real checkout cannot be written to and the
    write path is proven rather than assumed.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "setups").mkdir()
        (self.root / "devices").mkdir()
        shutil.copy(ROOT / "inventory.yaml", self.root / "inventory.yaml")
        shutil.copy(ROOT / "setups" / "fsh_live.yaml", self.root / "setups" / "fsh_live.yaml")
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        self.app = viewer.create_app(self.root, api_only=True)
        self.rig = self.root / "setups" / "fsh_live.yaml"
        self.saved = self.root / "setups" / "fsh_live.layout.yaml"

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_put_saves_positions_beside_the_rig_and_never_touches_the_rig(self):
        before = self.rig.read_bytes()
        status, payload = call(
            self.app,
            "PUT",
            "/api/setups/fsh_live/layout",
            {"positions": {"octatrack_1": {"x": 10, "y": 20}}},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["saved"], "setups/fsh_live.layout.yaml")
        self.assertEqual(self.rig.read_bytes(), before, "the hand-curated rig file is not opened")

        text = self.saved.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(graph.LAYOUT_SCHEMA_COMMENT + "\n"))
        document = yaml.safe_load(text)
        self.assertEqual(document["setup_id"], "fsh_live")
        self.assertEqual(document["positions"], {"octatrack_1": {"x": 10.0, "y": 20.0}})

        model = graph.build_graph("fsh_live", root=self.root)
        node = next(node for node in model["nodes"] if node["unit_id"] == "octatrack_1")
        self.assertEqual(node["layout"], {"x": 10.0, "y": 20.0}, "a reload puts the machine back")

    def test_a_layout_save_goes_through_the_atomic_writer(self):
        """One write path: a position is saved the way a rig is, so neither can be half-written."""
        original = setupfile.atomic_write
        calls: list[Path] = []

        def spy(path: Path, text: str) -> Path:
            calls.append(Path(path))
            return original(path, text)

        with mock.patch.object(setupfile, "atomic_write", spy):
            status, _payload = call(
                self.app,
                "PUT",
                "/api/setups/fsh_live/layout",
                {"positions": {"octatrack_1": {"x": 3, "y": 4}}},
            )
        self.assertEqual(status, 200)
        self.assertEqual(calls, [self.root / "setups" / "fsh_live.layout.yaml"])

    def test_the_validator_report_is_unchanged_by_a_saved_layout(self):
        before = validate_setup("fsh_live", root=self.root).to_dict()
        call(self.app, "PUT", "/api/setups/fsh_live/layout", {"positions": {"l6max_1": {"x": 5, "y": 6}}})
        self.assertEqual(validate_setup("fsh_live", root=self.root).to_dict(), before)

    def test_an_unknown_rig_is_404_and_writes_nothing(self):
        status, payload = call(self.app, "PUT", "/api/setups/no_such_rig/layout", {"positions": {"a": {"x": 1, "y": 2}}})
        self.assertEqual(status, 404)
        self.assertIn("error", payload)
        self.assertFalse(self.saved.exists())

    def test_a_unit_the_rig_does_not_have_is_refused(self):
        status, payload = call(
            self.app, "PUT", "/api/setups/fsh_live/layout", {"positions": {"ghost_1": {"x": 1, "y": 2}}}
        )
        self.assertEqual(status, 400)
        self.assertIn("ghost_1", payload["error"])
        self.assertFalse(self.saved.exists(), "a refused write writes nothing")

    def test_a_malformed_body_is_400_and_writes_nothing(self):
        for body in ({}, {"positions": {}}, {"positions": "nope"}, ["not", "an", "object"]):
            with self.subTest(body=body):
                status, _payload = call(self.app, "PUT", "/api/setups/fsh_live/layout", body)
                self.assertEqual(status, 400)
        self.assertFalse(self.saved.exists())

    def test_a_position_off_the_canvas_is_400(self):
        status, _payload = call(
            self.app,
            "PUT",
            "/api/setups/fsh_live/layout",
            {"positions": {"octatrack_1": {"x": 1e9, "y": 0}}},
        )
        self.assertEqual(status, 400)
        self.assertFalse(self.saved.exists())

    def test_the_route_accepts_put_only(self):
        status, _payload = call(self.app, "GET", "/api/setups/fsh_live/layout")
        self.assertEqual(status, 405)


class EditEndpointTests(unittest.TestCase):
    """Phase 4, slice 1b: the canvas edits a rig through operations, and the server judges."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "setups").mkdir()
        (self.root / "devices").mkdir()
        shutil.copy(ROOT / "inventory.yaml", self.root / "inventory.yaml")
        shutil.copy(ROOT / "setups" / "fsh_live.yaml", self.root / "setups" / "fsh_live.yaml")
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        self.app = viewer.create_app(self.root, api_only=True)
        self.rig = self.root / "setups" / "fsh_live.yaml"

    def tearDown(self):
        self._tmp.cleanup()

    def cable(self):
        return {"from": "octatrack_1.cue_out_l", "to": "l6max_1.input_6_l", "cable": "TS 1/4", "length_cm": 60}

    def test_drawing_a_legal_cable_writes_it_and_returns_the_graph(self):
        status, payload = call(self.app, "POST", "/api/setups/fsh_live/connections", self.cable())
        self.assertEqual(status, 200)
        self.assertEqual(payload["changed"]["created"], "audio_13")
        self.assertEqual(payload["revision"], 1)
        self.assertTrue(payload["can_undo"])
        self.assertFalse(payload["can_redo"])
        self.assertIn("audio_13", {edge["id"] for edge in payload["graph"]["edges"]})
        self.assertIn("id: audio_13", self.rig.read_text(encoding="utf-8"))

    def test_an_illegal_cable_is_refused_and_the_file_is_untouched(self):
        before = self.rig.read_bytes()
        status, payload = call(
            self.app,
            "POST",
            "/api/setups/fsh_live/connections",
            {"from": "octatrack_1.cue_out_l", "to": "samples_1.midi_in"},
        )
        self.assertEqual(status, 400)
        self.assertIn("SIGNAL_MISMATCH", payload["error"])
        self.assertEqual(self.rig.read_bytes(), before)

    def test_deleting_a_cable_removes_exactly_one_edge(self):
        status, payload = call(self.app, "DELETE", "/api/setups/fsh_live/connections/midi_5")
        self.assertEqual(status, 200)
        self.assertNotIn("midi_5", {edge["id"] for edge in payload["graph"]["edges"]})
        self.assertEqual(payload["changed"]["deleted"], "midi_5")

    def test_an_unowned_unit_is_added_without_a_flag(self):
        """Absence is reported as info, so adding absent gear needs no confirmation dance."""
        status, payload = call(self.app, "POST", "/api/setups/fsh_live/participants", {"unit_id": "mpc_1"})
        self.assertEqual(status, 200)
        self.assertIn("mpc_1", {node["unit_id"] for node in payload["graph"]["nodes"]})

    def test_removing_a_cabled_machine_says_which_cables_it_would_take(self):
        status, payload = call(self.app, "DELETE", "/api/setups/fsh_live/participants/samples_1")
        self.assertEqual(status, 400)
        self.assertIn("still has cables", payload["error"])
        self.assertEqual(payload["hint"], {"cascade": True}, "the client is given a retry, not a code")

        status, payload = call(
            self.app, "DELETE", "/api/setups/fsh_live/participants/samples_1?cascade=true"
        )
        self.assertEqual(status, 200)
        self.assertTrue(payload["changed"]["connections"])
        self.assertNotIn("samples_1", {node["unit_id"] for node in payload["graph"]["nodes"]})

    def test_undo_restores_the_previous_rig_and_redo_reapplies_it(self):
        original = self.rig.read_text(encoding="utf-8")
        call(self.app, "POST", "/api/setups/fsh_live/connections", self.cable())

        status, payload = call(self.app, "POST", "/api/setups/fsh_live/undo")
        self.assertEqual(status, 200)
        self.assertNotIn("audio_13", {edge["id"] for edge in payload["graph"]["edges"]})
        self.assertEqual(self.rig.read_text(encoding="utf-8"), original)
        self.assertTrue(payload["can_redo"])

        status, payload = call(self.app, "POST", "/api/setups/fsh_live/redo")
        self.assertEqual(status, 200)
        self.assertIn("audio_13", {edge["id"] for edge in payload["graph"]["edges"]})

    def test_a_cable_can_be_removed_from_a_rig_that_is_already_red(self):
        """Someone else may have broken the rig; unplugging must still work."""
        before, _stamp = setupfile.load(self.rig)
        # Two outputs joined: an error the guard would refuse to add, staged with `save`.
        broken = before.model_copy(
            update={
                "connections": [
                    *before.connections,
                    SetupConnection(
                        id="audio_999",
                        signal="audio",
                        **{"from": "samples_1.main_out_l", "to": "octatrack_1.main_out_l"},
                    ),
                ]
            }
        )
        setupfile.save(self.rig, broken)  # a hand-edited red state, exactly what a refusal must not block
        self.assertTrue(validate_setup("fsh_live", root=self.root).errors)

        status, payload = call(self.app, "DELETE", "/api/setups/fsh_live/connections/midi_5")
        self.assertEqual(status, 200)
        self.assertNotIn("midi_5", {edge["id"] for edge in payload["graph"]["edges"]})

    def test_a_cable_can_be_retyped_and_measured_from_the_panel(self):
        status, payload = call(
            self.app,
            "PATCH",
            "/api/setups/fsh_live/connections/audio_1",
            {"cable": "TS 1/4", "length_cm": 100},
        )
        self.assertEqual(status, 200)
        edge = next(edge for edge in payload["graph"]["edges"] if edge["id"] == "audio_1")
        self.assertEqual((edge["cable"], edge["length_cm"]), ("TS 1/4", 100))

    def test_removing_a_cable_that_is_gone_asks_for_a_reload(self):
        status, payload = call(self.app, "DELETE", "/api/setups/fsh_live/connections/audio_999")
        self.assertEqual(status, 400)
        self.assertEqual(payload["hint"], {"reload": True}, "a stale canvas is told to reload, not argued with")

    def test_nothing_to_undo_is_a_conflict(self):
        status, payload = call(self.app, "POST", "/api/setups/fsh_live/undo")
        self.assertEqual(status, 409)
        self.assertIn("nothing to undo", payload["error"])


class SettingsEndpointTests(unittest.TestCase):
    """The Device tab's form and its one-setting write, driven through the ASGI app."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "setups").mkdir()
        (self.root / "devices").mkdir()
        shutil.copy(ROOT / "inventory.yaml", self.root / "inventory.yaml")
        shutil.copy(ROOT / "setups" / "fsh_live.yaml", self.root / "setups" / "fsh_live.yaml")
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        self.app = viewer.create_app(self.root, api_only=True)
        self.rig = self.root / "setups" / "fsh_live.yaml"

    def tearDown(self):
        self._tmp.cleanup()

    def test_the_form_endpoint_is_a_pure_passthrough(self):
        status, payload = call(self.app, "GET", "/api/setups/fsh_live/participants/octatrack_1/settings")
        self.assertEqual(status, 200)
        self.assertEqual(payload, graph.setting_form("fsh_live", "octatrack_1", root=self.root))

    def test_an_unknown_unit_or_rig_is_404(self):
        status, payload = call(self.app, "GET", "/api/setups/fsh_live/participants/ur824_1/settings")
        self.assertEqual(status, 404)
        self.assertIn("ur824_1", payload["error"])
        status, _payload = call(self.app, "GET", "/api/setups/no_such_rig/participants/x/settings")
        self.assertEqual(status, 404)

    def test_a_setting_is_written_and_the_new_graph_comes_back(self):
        status, payload = call(
            self.app,
            "PATCH",
            "/api/setups/fsh_live/participants/octatrack_1/settings",
            {"key": "t1.trig_channel", "value": 9},
        )
        self.assertEqual(status, 200)
        self.assertEqual(payload["changed"], {"setting": "t1.trig_channel"})
        node = next(node for node in payload["graph"]["nodes"] if node["unit_id"] == "octatrack_1")
        self.assertEqual(node["settings"]["t1.trig_channel"], 9)
        self.assertIn("t1.trig_channel: 9", self.rig.read_text(encoding="utf-8"))
        self.assertTrue(payload["can_undo"])

    def test_null_removes_the_override_and_the_file_no_longer_states_it(self):
        status, payload = call(
            self.app,
            "PATCH",
            "/api/setups/fsh_live/participants/samples_1/settings",
            {"key": "out_pol", "value": None},
        )
        self.assertEqual(status, 200)
        node = next(node for node in payload["graph"]["nodes"] if node["unit_id"] == "samples_1")
        self.assertNotIn("out_pol", node["settings"], "the class states no default, so it is floating")
        self.assertNotIn("out_pol:", self.rig.read_text(encoding="utf-8"))

    def test_an_illegal_setting_is_refused_and_the_file_is_untouched(self):
        before = self.rig.read_bytes()
        status, payload = call(
            self.app,
            "PATCH",
            "/api/setups/fsh_live/participants/l6max_1/settings",
            {"key": "midi_out_mode", "value": "Nope"},
        )
        self.assertEqual(status, 400)
        self.assertIn("midi_out_mode", payload["error"])
        self.assertEqual(self.rig.read_bytes(), before)

    def test_a_missing_key_or_unknown_unit_is_refused(self):
        status, payload = call(
            self.app, "PATCH", "/api/setups/fsh_live/participants/l6max_1/settings", {"value": "Out"}
        )
        self.assertEqual(status, 400)
        self.assertIn("key", payload["error"])
        status, _payload = call(
            self.app,
            "PATCH",
            "/api/setups/fsh_live/participants/ur824_1/settings",
            {"key": "midi_channel", "value": 1},
        )
        self.assertEqual(status, 400)

    def test_the_settings_route_answers_get_and_patch_only(self):
        status, _payload = call(self.app, "PUT", "/api/setups/fsh_live/participants/octatrack_1/settings", {})
        self.assertEqual(status, 405)


class RunbookEndpointTests(unittest.TestCase):
    """The build sheet is runbook.py's own output, streamed - the browser prints it to PDF."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "setups").mkdir()
        (self.root / "devices").mkdir()
        shutil.copy(ROOT / "inventory.yaml", self.root / "inventory.yaml")
        shutil.copy(ROOT / "setups" / "fsh_live.yaml", self.root / "setups" / "fsh_live.yaml")
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        self.app = viewer.create_app(self.root, api_only=True)

    def tearDown(self):
        self._tmp.cleanup()

    def test_the_html_sheet_is_the_generators_own_output(self):
        status, headers, body = call_full(self.app, "GET", "/api/setups/fsh_live/runbook.html")
        self.assertEqual(status, 200)
        self.assertIn("text/html", headers["content-type"])
        expected = runbook.render_html(runbook.build_runbook("fsh_live", root=self.root))
        self.assertEqual(body, expected, "the endpoint adds nothing to the sheet")
        self.assertTrue(body.startswith("<!DOCTYPE html>"))

    def test_the_markdown_sheet_downloads_with_its_name(self):
        status, headers, body = call_full(self.app, "GET", "/api/setups/fsh_live/runbook.md")
        self.assertEqual(status, 200)
        self.assertIn("text/markdown", headers["content-type"])
        self.assertIn("attachment", headers["content-disposition"])
        self.assertIn("fsh_live", headers["content-disposition"])
        self.assertTrue(body.startswith("# "))

    def test_generating_a_sheet_writes_nothing(self):
        def tree() -> list[str]:
            return sorted(path.relative_to(self.root).as_posix() for path in self.root.rglob("*") if path.is_file())

        before = tree()
        call(self.app, "GET", "/api/setups/fsh_live/runbook.html")
        call(self.app, "GET", "/api/setups/fsh_live/runbook.md")
        self.assertEqual(tree(), before)
        self.assertFalse((self.root / "runbooks").exists(), "the endpoint streams; it does not create the file")

    def test_an_unknown_rig_or_format_is_404(self):
        status, payload = call(self.app, "GET", "/api/setups/no_such_rig/runbook.html")
        self.assertEqual(status, 404)
        self.assertIn("no_such_rig", payload["error"])
        status, payload = call(self.app, "GET", "/api/setups/fsh_live/runbook.pdf")
        self.assertEqual(status, 404)
        self.assertIn("html", payload["error"])

    def test_a_page_can_be_printed_from_a_selection_of_parts(self):
        status, _headers, body = call_full(
            self.app, "GET", "/api/setups/fsh_live/runbook.html?sections=patch,power"
        )
        self.assertEqual(status, 200)
        self.assertIn("<h2>2. Connect it in this order</h2>", body)
        self.assertIn("<h2>Appendix A", body)
        self.assertNotIn("<h2>1. What you need</h2>", body)
        self.assertNotIn("<h2>Appendix B", body)
        expected = runbook.render_html(
            runbook.build_runbook("fsh_live", root=self.root), sections=["patch", "power"]
        )
        self.assertEqual(body, expected, "the endpoint passes the selection through untouched")

    def test_the_markdown_download_honours_the_same_selection(self):
        status, _headers, body = call_full(
            self.app, "GET", "/api/setups/fsh_live/runbook.md?sections=set"
        )
        self.assertEqual(status, 200)
        self.assertIn("## 3. Set these machines", body)
        self.assertNotIn("## 1. What you need", body)
        self.assertNotIn("## Appendix A", body)

    def test_an_unknown_part_is_a_400_that_names_the_valid_ones(self):
        status, payload = call(self.app, "GET", "/api/setups/fsh_live/runbook.html?sections=nope")
        self.assertEqual(status, 400, "a usage error, not a missing rig")
        self.assertIn("nope", payload["error"])
        self.assertIn("controls", payload["error"], "the message says what would have worked")


class CreateRigEndpointTests(unittest.TestCase):
    """`POST /api/setups` - the one operation that does not start from a saved rig.

    Every test runs in a throwaway root, so the write path is proven rather than assumed: a
    created rig is listed, draws an empty canvas, and a refusal leaves the directory untouched.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "setups").mkdir()
        (self.root / "devices").mkdir()
        for name in ("inventory.yaml", "cablebox.yaml"):
            shutil.copy(ROOT / name, self.root / name)
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        self.app = viewer.create_app(self.root, api_only=True)
        self.addCleanup(self._tmp.cleanup)

    def rigs(self) -> list[Path]:
        return sorted((self.root / "setups").iterdir())

    def test_a_created_rig_is_listed_and_draws_an_empty_canvas(self):
        status, payload = call(self.app, "POST", "/api/setups", {"name": "Studio B"})
        self.assertEqual(200, status)
        self.assertEqual({"created": "studio_b"}, payload)
        status, catalogue = call(self.app, "GET", "/api/setups")
        self.assertEqual(200, status)
        self.assertIn("studio_b", [row["setup_id"] for row in catalogue["setups"]])
        status, drawn = call(self.app, "GET", "/api/setups/studio_b/graph")
        self.assertEqual(200, status, "the new rig builds, so it can be opened at once")
        self.assertEqual([], drawn["nodes"])
        self.assertEqual([], drawn["edges"])

    def test_a_created_rig_is_a_rig_the_validator_accepts(self):
        call(self.app, "POST", "/api/setups", {"name": "Studio B"})
        report = validate_setup("studio_b", root=self.root)
        self.assertEqual([], report.errors, "an empty rig is legal, not a fault")
        self.assertEqual([], report.warnings, "and it has nothing to warn about yet")

    def test_a_name_clash_is_refused_and_the_file_is_untouched(self):
        call(self.app, "POST", "/api/setups", {"name": "Studio B"})
        before = (self.root / "setups" / "studio_b.yaml").read_bytes()
        status, payload = call(self.app, "POST", "/api/setups", {"name": "Studio B"})
        self.assertEqual(400, status)
        self.assertIn("already exists", payload["error"])
        self.assertEqual(before, (self.root / "setups" / "studio_b.yaml").read_bytes())

    def test_a_missing_or_unusable_name_is_refused_and_writes_nothing(self):
        for body in ({}, {"name": ""}, {"name": "Studio B", "setup_id": "studio-b"}, []):
            with self.subTest(body=body):
                status, _payload = call(self.app, "POST", "/api/setups", body)
                self.assertEqual(400, status)
        self.assertEqual([], self.rigs(), "no refusal leaves a file behind")

    def test_the_sheet_of_an_empty_rig_prints(self):
        call(self.app, "POST", "/api/setups", {"name": "Studio B"})
        status, _headers, body = call_full(self.app, "GET", "/api/setups/studio_b/runbook.md")
        self.assertEqual(200, status, "a rig created in the canvas must be printable at once")
        self.assertIn("Studio B", body)

    def test_creating_a_rig_never_touches_the_inventory(self):
        before = (self.root / "inventory.yaml").read_bytes()
        call(self.app, "POST", "/api/setups", {"name": "Studio B"})
        self.assertEqual(before, (self.root / "inventory.yaml").read_bytes(), "creating is not activating")


class RigManagementEndpointTests(unittest.TestCase):
    """`POST …/rename`, `POST …/duplicate` and `DELETE /api/setups/{id}`.

    Each test runs in a throwaway root holding two real rigs and their layouts, so the cascade is
    proven on the filesystem: a rig is `setups/<id>.yaml` + `setups/<id>.layout.yaml` +
    `inventory.yaml -> active_setup`.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "setups").mkdir()
        (self.root / "devices").mkdir()
        for name in ("inventory.yaml", "cablebox.yaml"):
            shutil.copy(ROOT / name, self.root / name)
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        for name in ("fsh_live.yaml", "fsh_live.layout.yaml", "current_studio.yaml"):
            shutil.copy(ROOT / "setups" / name, self.root / "setups" / name)
        self.app = viewer.create_app(self.root, api_only=True)
        self.addCleanup(self._tmp.cleanup)

    def rig(self, setup_id: str) -> Path:
        return self.root / "setups" / f"{setup_id}.yaml"

    def active_setup(self) -> object:
        document = yaml.safe_load((self.root / "inventory.yaml").read_text(encoding="utf-8")) or {}
        return document.get("active_setup")

    def catalogue(self) -> dict:
        status, payload = call(self.app, "GET", "/api/setups")
        self.assertEqual(200, status)
        return payload

    def test_renaming_moves_the_rig_and_the_canvas_opens_it(self):
        status, payload = call(self.app, "POST", "/api/setups/fsh_live/rename", {"name": "FSH Main"})
        self.assertEqual(200, status)
        self.assertEqual({"setup_id": "fsh_main", "renamed_from": "fsh_live"}, payload)
        ids = [row["setup_id"] for row in self.catalogue()["setups"]]
        self.assertIn("fsh_main", ids)
        self.assertNotIn("fsh_live", ids)
        self.assertTrue((self.root / "setups" / "fsh_main.yaml").is_file())
        self.assertTrue((self.root / "setups" / "fsh_main.layout.yaml").is_file())
        self.assertFalse(self.rig("fsh_live").exists())
        status, drawn = call(self.app, "GET", "/api/setups/fsh_main/graph")
        self.assertEqual(200, status, "the renamed rig draws at once")
        self.assertTrue(drawn["nodes"])
        status, _payload = call(self.app, "GET", "/api/setups/fsh_live/graph")
        self.assertEqual(404, status, "the old id is gone, not a second rig")

    def test_renaming_the_active_rig_carries_the_pointer(self):
        self.assertEqual("current_studio", self.active_setup())
        status, _payload = call(
            self.app, "POST", "/api/setups/current_studio/rename", {"name": "Studio floor"}
        )
        self.assertEqual(200, status)
        self.assertEqual("studio_floor", self.active_setup())
        self.assertEqual("studio_floor", self.catalogue()["active_setup"])

    def test_a_rename_onto_an_existing_rig_is_refused_and_moves_nothing(self):
        status, payload = call(
            self.app, "POST", "/api/setups/fsh_live/rename", {"name": "Current Studio"}
        )
        self.assertEqual(400, status)
        self.assertIn("already exists", payload["error"])
        self.assertTrue(self.rig("fsh_live").is_file())
        self.assertTrue((self.root / "setups" / "current_studio.yaml").is_file())


    def test_an_undo_stack_does_not_survive_a_rename(self):
        """The stacks belong to a file that moved; undoing onto the old path would resurrect it."""
        status, _payload = call(
            self.app, "POST", "/api/setups/fsh_live/participants", {"unit_id": "drehbank_2"}
        )
        self.assertEqual(200, status, "one edit, so there is something to undo")
        call(self.app, "POST", "/api/setups/fsh_live/rename", {"name": "FSH Main"})
        status, payload = call(self.app, "POST", "/api/setups/fsh_main/undo")
        self.assertEqual(409, status)
        self.assertIn("nothing to undo", payload["error"])
        self.assertFalse(self.rig("fsh_live").exists(), "undo must not write the old file back")

    def test_duplicating_creates_a_second_rig_without_touching_the_first(self):
        before = self.rig("fsh_live").read_bytes()
        status, payload = call(
            self.app, "POST", "/api/setups/fsh_live/duplicate", {"name": "FSH Live 3"}
        )
        self.assertEqual(200, status)
        self.assertEqual({"created": "fsh_live_3"}, payload)
        self.assertEqual(before, self.rig("fsh_live").read_bytes())
        status, original = call(self.app, "GET", "/api/setups/fsh_live/graph")
        status_copy, copy = call(self.app, "GET", "/api/setups/fsh_live_3/graph")
        self.assertEqual(200, status)
        self.assertEqual(200, status_copy)
        self.assertEqual(len(original["nodes"]), len(copy["nodes"]))
        self.assertEqual(len(original["edges"]), len(copy["edges"]))
        self.assertTrue((self.root / "setups" / "fsh_live_3.layout.yaml").is_file())

    def test_duplicating_onto_an_existing_rig_is_refused(self):
        status, payload = call(
            self.app, "POST", "/api/setups/fsh_live/duplicate", {"name": "Current Studio"}
        )
        self.assertEqual(400, status)
        self.assertIn("already exists", payload["error"])

    def test_deleting_removes_the_rig_from_the_catalogue_and_the_disk(self):
        status, payload = call(self.app, "DELETE", "/api/setups/fsh_live")
        self.assertEqual(200, status)
        self.assertEqual("fsh_live", payload["deleted"])
        self.assertNotIn("fsh_live", [row["setup_id"] for row in self.catalogue()["setups"]])
        self.assertFalse(self.rig("fsh_live").exists())
        self.assertFalse((self.root / "setups" / "fsh_live.layout.yaml").exists())

    def test_deleting_the_active_rig_clears_the_inventory_pointer(self):
        status, payload = call(self.app, "DELETE", "/api/setups/current_studio")
        self.assertEqual(200, status)
        self.assertIsNone(payload["active_setup"])
        self.assertIsNone(self.active_setup())
        self.assertIsNone(self.catalogue()["active_setup"])

    def test_a_missing_rig_is_404_for_every_operation(self):
        for method, path, body in (
            ("POST", "/api/setups/no_such_rig/rename", {"name": "Elsewhere"}),
            ("POST", "/api/setups/no_such_rig/duplicate", {"name": "Elsewhere"}),
            ("DELETE", "/api/setups/no_such_rig", None),
        ):
            with self.subTest(path=path):
                status, payload = call(self.app, method, path, body)
                self.assertEqual(404, status)
                self.assertIn("does not exist", payload["error"])

    def test_the_three_operations_answer_only_their_own_verb(self):
        for method, path in (
            ("GET", "/api/setups/fsh_live/rename"),
            ("GET", "/api/setups/fsh_live/duplicate"),
            ("POST", "/api/setups/fsh_live"),
        ):
            with self.subTest(path=path):
                status, _payload = call(self.app, method, path)
                self.assertEqual(405, status)


class OnboardingEndpointTests(unittest.TestCase):
    """`POST /api/devices` and `POST /api/units`: a class, then the unit that makes it addable.

    Two operations on purpose - "a second Drehbank" is a unit of an existing class, and that must
    not require inventing a class. The end-to-end assertion is the one that matters: a machine
    created this way has to show up in a rig's palette, because that is what "addable" means.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "setups").mkdir()
        (self.root / "devices").mkdir()
        for name in ("inventory.yaml", "cablebox.yaml"):
            shutil.copy(ROOT / name, self.root / name)
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        shutil.copy(ROOT / "setups" / "fsh_live.yaml", self.root / "setups" / "fsh_live.yaml")
        self.app = viewer.create_app(self.root, api_only=True)
        self.addCleanup(self._tmp.cleanup)

    DEVICE = {
        "identity": {"manufacturer": "ACME", "model": "Thing", "category": ["synthesizer"]},
        "ports": [
            {"id": "midi_in", "label": "MIDI IN", "dir": "in", "signal": "midi", "connector": "din_5"}
        ],
    }

    def create_device(self, **overrides):
        return call(self.app, "POST", "/api/devices", {**self.DEVICE, **overrides})

    def test_a_new_machine_reaches_the_palette_of_a_rig(self):
        status, payload = self.create_device()
        self.assertEqual(200, status)
        self.assertEqual({"created": "acme_thing"}, payload)

        status, created = call(self.app, "POST", "/api/units", {"device_id": "acme_thing"})
        self.assertEqual(200, status, "the class exists, so its unit may exist")
        self.assertEqual({"created": "acme_thing_1"}, created)

        status, drawn = call(self.app, "GET", "/api/setups/fsh_live/graph")
        self.assertEqual(200, status)
        palette = {row["device_id"]: row for row in drawn["panels"]["classes"]}
        self.assertIn("acme_thing", palette, "a machine the palette cannot offer is not addable")
        self.assertEqual("Thing", palette["acme_thing"]["model"])
        self.assertIn(
            "acme_thing_1",
            {unit["unit_id"] for unit in palette["acme_thing"]["units"]},
            "the new unit is under its class, which is where the palette adds from",
        )

    def test_a_second_unit_of_an_existing_class_needs_no_new_class(self):
        self.create_device()
        call(self.app, "POST", "/api/units", {"device_id": "acme_thing"})
        status, payload = call(self.app, "POST", "/api/units", {"device_id": "acme_thing"})
        self.assertEqual(200, status)
        self.assertEqual({"created": "acme_thing_2"}, payload)
        self.assertEqual(
            1, len(list((self.root / "devices").glob("acme_thing*.yaml"))), "no second class file"
        )

    def test_a_unit_for_a_class_that_is_not_there_is_404(self):
        status, payload = call(self.app, "POST", "/api/units", {"device_id": "no_such_class"})
        self.assertEqual(404, status)
        self.assertIn("no_such_class", payload["error"])

    def test_a_class_with_no_ports_is_refused_and_writes_nothing(self):
        status, payload = self.create_device(ports=[])
        self.assertEqual(400, status)
        self.assertIn("port", payload["error"])
        self.assertFalse((self.root / "devices" / "acme_thing.yaml").exists())

    def test_a_class_clash_is_refused_and_the_file_is_untouched(self):
        self.create_device()
        before = (self.root / "devices" / "acme_thing.yaml").read_bytes()
        status, payload = self.create_device()
        self.assertEqual(400, status)
        self.assertIn("already exists", payload["error"])
        self.assertEqual(before, (self.root / "devices" / "acme_thing.yaml").read_bytes())

    def test_a_body_the_schema_refuses_is_a_400_with_its_reason(self):
        for body in ({}, {"identity": {"manufacturer": "ACME"}}, {"identity": {}, "ports": []}):
            with self.subTest(body=body):
                status, _payload = call(self.app, "POST", "/api/devices", body)
                self.assertEqual(400, status)
        self.assertEqual([], list((self.root / "devices").glob("acme*.yaml")))

    def test_the_two_routes_answer_only_their_verbs(self):
        for method, path in (("GET", "/api/devices"), ("GET", "/api/units")):
            with self.subTest(path=path):
                status, _payload = call(self.app, method, path)
                self.assertEqual(405, status)


class ClassEditorEndpointTests(unittest.TestCase):
    """`GET`/`PATCH /api/devices/{id}`: the class form the canvas talks to (item 106c).

    The endpoint is a passthrough to `devicefile`, so these tests are about the two things only an
    HTTP layer can get wrong: the status a refusal carries, and whether the browser can send back
    something the writer would never have accepted from a file.
    """

    CLASS = "elektron_octatrack_mk2"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        for name in ("devices", "setups"):
            (self.root / name).mkdir()
        for name in ("inventory.yaml", "cablebox.yaml"):
            shutil.copy(ROOT / name, self.root / name)
        for path in (ROOT / "devices").glob("*.yaml"):
            shutil.copy(path, self.root / "devices" / path.name)
        shutil.copy(ROOT / "setups" / "fsh_live.yaml", self.root / "setups" / "fsh_live.yaml")
        self.app = viewer.create_app(self.root, api_only=True)
        self.addCleanup(self._tmp.cleanup)

    def path(self, device_id: str = CLASS) -> Path:
        return self.root / "devices" / f"{device_id}.yaml"

    def get(self, device_id: str = CLASS):
        return call(self.app, "GET", f"/api/devices/{device_id}")

    def patch(self, body: dict, device_id: str = CLASS):
        return call(self.app, "PATCH", f"/api/devices/{device_id}", body)

    def test_the_form_hands_out_three_sections_and_names_what_it_keeps(self):
        status, payload = self.get()
        self.assertEqual(200, status)
        self.assertEqual(self.CLASS, payload["device_id"])
        self.assertEqual({"identity", "ports", "notes"}, {key for key in payload if key in ("identity", "ports", "notes")})
        self.assertIn("parts", payload["preserved"], "the form must say what it keeps verbatim")
        self.assertNotIn("document", payload, "a block the form cannot edit is never handed to the browser")
        self.assertEqual(devicefile.fingerprint(self.path().read_text(encoding="utf-8")), payload["fingerprint"])

    def test_a_notes_edit_rewrites_the_class_and_nothing_else(self):
        _status, form = self.get()
        before = yaml.safe_load(self.path().read_text(encoding="utf-8"))
        notes = {**form["notes"], "summary": "Edited from the canvas."}
        status, payload = self.patch({"fingerprint": form["fingerprint"], "notes": notes})

        self.assertEqual(200, status)
        self.assertEqual(["notes"], payload["changed"])
        self.assertNotEqual(form["fingerprint"], payload["fingerprint"])
        after = yaml.safe_load(self.path().read_text(encoding="utf-8"))
        self.assertEqual("Edited from the canvas.", after["notes"]["summary"])
        self.assertEqual(before["parts"], after["parts"])
        self.assertEqual(before["configurable_settings"], after["configurable_settings"])

    def test_the_edit_reaches_the_rig_the_class_is_in(self):
        """A class is what a rig draws from: a renamed port must show on the canvas, not only on disk."""
        _status, form = self.get()
        drawn = next(port for port in form["ports"] if port["signal"] != "power")
        ports = [{**port, "label": f"{port['label']} RENAMED"} for port in form["ports"]]
        status, _payload = self.patch({"fingerprint": form["fingerprint"], "ports": ports})
        self.assertEqual(200, status)

        status, graph = call(self.app, "GET", "/api/setups/fsh_live/graph")
        self.assertEqual(200, status)
        node = next(node for node in graph["nodes"] if node.get("device_id") == self.CLASS)
        labels = {port["id"]: port["label"] for port in node["ports"]}
        self.assertEqual(f"{drawn['label']} RENAMED", labels[drawn["id"]])

    def test_a_stale_fingerprint_is_409_with_the_reload_permission(self):
        _status, form = self.get()
        before = self.path().read_bytes()
        status, payload = self.patch({"fingerprint": "stale", "notes": {"summary": "late"}})
        self.assertEqual(409, status)
        self.assertEqual({"reload": True}, payload.get("hint"))
        self.assertEqual(before, self.path().read_bytes())

    def test_a_section_the_form_does_not_edit_is_400_and_writes_nothing(self):
        _status, form = self.get()
        before = self.path().read_bytes()
        for section in ("parts", "configurable_settings", "power", "device_id"):
            with self.subTest(section=section):
                status, payload = self.patch({"fingerprint": form["fingerprint"], section: []})
                self.assertEqual(400, status)
                self.assertIn(section, payload["error"])
        self.assertEqual(before, self.path().read_bytes())

    def test_a_body_with_no_section_is_a_400(self):
        _status, form = self.get()
        status, payload = self.patch({"fingerprint": form["fingerprint"]})
        self.assertEqual(400, status)
        self.assertIn("nothing to change", payload["error"])

    def test_an_unknown_class_is_404_and_a_template_is_not_editable(self):
        status, payload = self.get("no_such_class")
        self.assertEqual(404, status)
        self.assertIn("no_such_class", payload["error"])
        status, _payload = self.patch({"notes": {"summary": "x"}}, device_id="no_such_class")
        self.assertEqual(404, status)
        status, payload = self.get("_example")
        self.assertEqual(400, status, "a template is a shape reference, never gear")
        self.assertIn("_example", payload["error"])

    def test_the_two_routes_answer_only_get_and_patch(self):
        for method in ("PUT", "DELETE", "POST"):
            with self.subTest(method=method):
                status, _payload = call(self.app, method, f"/api/devices/{self.CLASS}", {})
                self.assertEqual(405, status)


class VocabularyTests(unittest.TestCase):
    """`GET /api/vocabulary`: the wizard's option lists are the schema's, never a copy."""

    def test_the_lists_are_the_schemas_own(self):
        from schema import CATEGORIES, CONNECTOR_TYPES, PORT_DIRS, SIGNAL_LEVELS, SIGNAL_TYPES

        app = viewer.create_app(ROOT, api_only=True)
        status, payload = call(app, "GET", "/api/vocabulary")
        self.assertEqual(200, status)
        self.assertEqual(list(CATEGORIES), payload["categories"])
        self.assertEqual(list(PORT_DIRS), payload["port_dirs"])
        self.assertEqual(list(SIGNAL_TYPES), payload["signals"])
        self.assertEqual(list(CONNECTOR_TYPES), payload["connectors"])
        self.assertEqual(list(SIGNAL_LEVELS), payload["levels"])

    def test_every_offered_connector_is_one_the_schema_accepts(self):
        """A wizard may not offer a value its own writer would refuse."""
        from schema import Port

        app = viewer.create_app(ROOT, api_only=True)
        _status, payload = call(app, "GET", "/api/vocabulary")
        for connector in payload["connectors"]:
            with self.subTest(connector=connector):
                Port(id="p", label="P", dir="in", signal="audio", connector=connector)


if __name__ == "__main__":
    unittest.main()
