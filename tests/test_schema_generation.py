"""The generated JSON schemas must always match `schema.py`.

`device.schema.json`, `inventory.schema.json` and `setup.schema.json` are
generated artefacts (PROJECT_STATE §3). Hand-editing one, or forgetting
`python schema.py` after a model change, silently desynchronises editors from
the validator.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from schema import export_schemas

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = [
    "device.schema.json",
    "inventory.schema.json",
    "setup.schema.json",
    "setup_layout.schema.json",
    "cablebox.schema.json",
]


class SchemaFreshnessTests(unittest.TestCase):
    def test_checked_in_schemas_match_a_fresh_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            export_schemas(Path(tmp))
            for name in SCHEMAS:
                with self.subTest(schema=name):
                    fresh = json.loads((Path(tmp) / name).read_text(encoding="utf-8"))
                    checked_in = json.loads((ROOT / "schemas" / name).read_text(encoding="utf-8"))
                    self.assertEqual(
                        checked_in,
                        fresh,
                        f"schemas/{name} is stale or hand-edited - run `python schema.py`",
                    )

    def test_the_contract_names_every_generated_schema(self):
        architecture = (ROOT / "ARCHITECTURE.md").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            names = sorted(path.name for path in export_schemas(Path(tmp)))
        for name in names:
            with self.subTest(schema=name):
                self.assertIn(name, architecture, "ARCHITECTURE §9 must list every generated schema")

    def test_the_part_filter_is_documented_in_the_device_schema(self):
        schema = json.loads((ROOT / "schemas" / "device.schema.json").read_text(encoding="utf-8"))
        parts = schema["$defs"]["PartSetting"]["properties"]["parts"]
        self.assertIn("Applicability filter", parts["description"])


if __name__ == "__main__":
    unittest.main()
