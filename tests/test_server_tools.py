"""The MCP tools are the read-only face of the three layers, so they owe one thing the canvas and the
CLI already do: agree on what a rig *is*. Item 63 made `validation.is_setup_file()` the single
answer; the server was the one reader still globbing `setups/*.yaml`, which listed
`<rig>.layout.yaml` as a rig - and then reported it as a rig that fails to validate, because a
layout document has no `name` and no participants.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest

import server
import validation


class SetupListingTests(unittest.TestCase):
    def test_layout_files_are_not_listed_as_rigs(self):
        ids = server._setup_ids()
        self.assertTrue(ids, "the repository has rigs")
        for setup_id in ids:
            with self.subTest(setup_id=setup_id):
                self.assertFalse(
                    setup_id.endswith(".layout"),
                    "a layout file is presentation beside a rig, never a rig",
                )

    def test_the_server_uses_the_one_predicate(self):
        on_disk = sorted(
            path.stem for path in (validation.ROOT / "setups").glob("*.yaml") if validation.is_setup_file(path)
        )
        self.assertEqual(on_disk, server._setup_ids(), "the server and the validator agree on what a rig is")

    def test_every_listed_rig_loads(self):
        for setup_id in server._setup_ids():
            with self.subTest(setup_id=setup_id):
                entry = server.get_setup(setup_id)
                self.assertNotIn("error", entry, f"{setup_id} is listed, so it must be readable")


class RunbookToolTests(unittest.TestCase):
    """The sheet an agent quotes is the same sheet a person prints, selection included."""

    def test_a_selection_narrows_the_sheet(self):
        answer = server.get_setup_runbook("fsh_live", sections="power")
        self.assertNotIn("error", answer)
        self.assertEqual(["power"], answer["sections"])
        self.assertIn("Appendix A", answer["text"])
        self.assertNotIn("## 1. What you need", answer["text"])

    def test_no_selection_is_the_whole_sheet(self):
        answer = server.get_setup_runbook("fsh_live")
        import runbook

        self.assertEqual(list(runbook.SECTION_IDS), answer["sections"])
        self.assertIn("## 1. What you need", answer["text"])
        self.assertIn("## Appendix E", answer["text"])

    def test_an_unknown_part_is_an_error_not_a_shorter_sheet(self):
        answer = server.get_setup_runbook("fsh_live", sections="nope")
        self.assertIn("nope", answer["error"])
        self.assertNotIn("text", answer, "nothing is rendered when the request is wrong")


if __name__ == "__main__":
    unittest.main()
