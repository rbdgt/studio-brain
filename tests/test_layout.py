"""The repository layout contract: core CLIs at the root, one-off helpers under `tools/`.

The 2026-11-23 cleanup moved `ingest_manual.py` and `getstuff.py` into `tools/`. These tests keep
the move from drifting back: a doc may only quote the `tools/` path, the root must stay free of the
old names, and `docs/LAYOUT.md` must name every entry point.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Scripts a documented command runs from the repository root.
CORE_CLIS = (
    "server.py",
    "schema.py",
    "validation.py",
    "runbook.py",
    "handoff.py",
    "app.py",
    "builder.py",
    "pricing.py",
    "cablebox.py",
    "graph.py",
    "viewer.py",
    "collection.py",
    "coverage.py",
)

# One-off helpers: nothing imports them and no rig depends on them.
TOOLS = ("ingest_manual.py", "getstuff.py")

# Files that quote commands a human or an agent is expected to run.
COMMAND_DOCS = (
    "README.md",
    "ROADMAP.md",
    "docs/GENERATION.md",
    "docs/PRICING.md",
    "docs/LAYOUT.md",
    "docs/START_HERE.md",
)


class LayoutTest(unittest.TestCase):
    def test_core_clis_live_at_the_root(self):
        for name in CORE_CLIS:
            with self.subTest(name=name):
                self.assertTrue(
                    (ROOT / name).is_file(),
                    f"{name} is a core CLI and belongs at the repository root",
                )

    def test_one_off_helpers_live_under_tools_only(self):
        for name in TOOLS:
            with self.subTest(name=name):
                self.assertTrue(
                    (ROOT / "tools" / name).is_file(),
                    f"tools/{name} is the helper's one home",
                )
                self.assertFalse(
                    (ROOT / name).exists(),
                    f"{name} moved into tools/; the root copy must not come back",
                )

    def test_layout_doc_names_every_entry_point(self):
        text = (ROOT / "docs" / "LAYOUT.md").read_text(encoding="utf-8")
        for name in CORE_CLIS:
            with self.subTest(name=name):
                self.assertIn(name, text, f"docs/LAYOUT.md does not mention the root CLI {name}")
        for name in TOOLS:
            with self.subTest(name=name):
                self.assertIn(f"tools/{name}", text, f"docs/LAYOUT.md does not mention tools/{name}")

    def test_documented_commands_use_the_tools_path(self):
        for rel in COMMAND_DOCS:
            text = (ROOT / rel).read_text(encoding="utf-8")
            for name in TOOLS:
                for match in re.finditer(re.escape(name), text):
                    line_no = text.count("\n", 0, match.start()) + 1
                    prefix = text[max(0, match.start() - len("tools/")) : match.start()]
                    with self.subTest(doc=rel, line=line_no, name=name):
                        # A PowerShell example may spell the separator either way.
                        self.assertIn(
                            prefix,
                            ("tools/", "tools\\"),
                            f"{rel}:{line_no} quotes {name} without the tools/ path",
                        )

    def test_the_start_page_points_at_files_that_exist(self):
        text = (ROOT / "docs" / "START_HERE.md").read_text(encoding="utf-8")
        for rel in (
            "manuals",
            "devices/_example.yaml",
            "inventory.yaml",
            "validation.py",
            "cablebox.yaml",
            "graph.py",
            "tests/test_graph.py",
            "tests/test_validation_rules.py",
            "PROJECT_STATE.md",
            "ARCHITECTURE.md",
            "docs/GENERATION.md",
            "docs/LAYOUT.md",
        ):
            with self.subTest(path=rel):
                self.assertTrue((ROOT / rel).exists(), f"docs/START_HERE.md names {rel}, which is missing")

    def test_the_start_page_only_quotes_commands_that_exist(self):
        """The ritual is the page's whole point, so no line may lose its command.

        A one-line edit once replaced `python handoff.py --check` with a bare `@` and the
        suite stayed green, because this page was not under any command check. Every line
        of every ```powershell fence must be `python <script>` and the script must exist.
        """
        text = (ROOT / "docs" / "START_HERE.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```powershell\r?\n(.*?)```", text, re.S)
        self.assertTrue(blocks, "docs/START_HERE.md has no ```powershell block to check")
        commands = [line.strip() for block in blocks for line in block.splitlines() if line.strip()]
        self.assertGreaterEqual(len(commands), 2, "the ritual quotes at least two commands")
        for command in commands:
            with self.subTest(command=command):
                match = re.match(r"python ([A-Za-z0-9_.\\/]+\.py)\b", command)
                self.assertIsNotNone(
                    match,
                    f"docs/START_HERE.md quotes {command!r}, which is not a 'python <script>' command",
                )
                script = match.group(1)
                self.assertTrue(
                    (ROOT / script).is_file(),
                    f"docs/START_HERE.md runs {script}, which does not exist at the repository root",
                )

    def test_ingest_writes_into_the_repository_raw_folder(self):
        source = (ROOT / "tools" / "ingest_manual.py").read_text(encoding="utf-8")
        self.assertIn(
            'Path(__file__).resolve().parent.parent / "manuals" / "raw"',
            source,
            "tools/ingest_manual.py must resolve manuals/raw from its own location, not the caller's cwd",
        )


class DocFactsTests(unittest.TestCase):
    """A derived fact is pointed at, never copied (item 136 findings 3 and 5, fixed in item 138).

    `README.md` advertised "731 tests" while the suite had 763, and the generated-schema list
    named three files while `schema.py` wrote five - `setup_layout` was the one that went
    missing from both docs when the layout file arrived. Both are things a command prints: the
    count belongs to `handoff.py`, the schema list to `schemas/`, so a doc says where to look
    instead of copying a number that rots at the next commit.
    """

    def test_every_generated_schema_is_named_in_the_docs(self):
        schemas = sorted(path.name for path in (ROOT / "schemas").glob("*.json"))
        self.assertEqual(
            len(schemas),
            5,
            "a sixth generated schema needs a doc row in README.md and docs/GENERATION.md, "
            "not just a file in schemas/",
        )
        generation = (ROOT / "docs" / "GENERATION.md").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for name in schemas:
            with self.subTest(schema=name):
                self.assertIn(
                    f"schemas/{name}",
                    generation,
                    f"docs/GENERATION.md does not name the generated file schemas/{name}",
                )
                self.assertIn(
                    name.split(".")[0],
                    readme,
                    f"README.md does not name the generated schema {name.split('.')[0]}",
                )

    def test_the_readme_does_not_copy_the_test_count(self):
        """The suite's size is derived: `handoff.py` prints it, so no commit can leave it stale."""
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIsNone(
            re.search(r"\b\d{3,4}\s+tests\b", text),
            "README.md quotes a test count - say 'the full suite' and let `handoff.py` print the number",
        )


if __name__ == "__main__":
    unittest.main()
