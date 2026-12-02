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


if __name__ == "__main__":
    unittest.main()
