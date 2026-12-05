"""Creating a device class: the seam a stranger's gear comes in through.

ROADMAP phase 7 (owner decision 2026-11-24): gear must be addable without editing YAML.
`devicefile` is only the *writer* - `builder` assembles the payload and `schema` judges it - so
these tests pin the rules a class cannot be created without: a file-name id, at least one port,
a clash that is refused rather than suffixed, and a document the schema would accept.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml

import builder
import devicefile
from validation import load_device_classes

ROOT = Path(__file__).resolve().parents[1]

IDENTITY = {
    "manufacturer": "ACME",
    "model": "Thing",
    "category": ["synthesizer"],
    "manual_ref": None,
}
PORTS = [
    {"id": "midi_in", "label": "MIDI IN", "dir": "in", "signal": "midi", "connector": "din_5"},
    {
        "id": "audio_out_l",
        "label": "MAIN OUT L",
        "dir": "out",
        "signal": "audio",
        "connector": "trs_1_4",
        "level": "+4dBu",
    },
]


class IdTests(unittest.TestCase):
    def test_the_id_is_derived_from_make_and_model(self):
        self.assertEqual("zoom_l6max", devicefile.device_id_from("ZOOM", "L6max"))
        self.assertEqual("acme_thing", devicefile.device_id_from("Acme ", " Thing "))
        self.assertEqual("acme_404_thing", devicefile.device_id_from("Acme", "404 Thing"))

    def test_an_id_may_never_start_with_a_digit_or_an_underscore(self):
        """`_example.yaml` is a template and a class that starts with `_` is invisible to every reader."""
        self.assertEqual("dev_404_thing", devicefile.device_id_from("404", "Thing"))
        self.assertEqual("acme_thing", devicefile.device_id_from("_Acme", "Thing"))
        for bad in ("_example", "404", "with space", "with-dash", "", "Ünicode"):
            with self.subTest(candidate=bad):
                self.assertFalse(devicefile.is_device_id(bad))


class NewDeviceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "devices").mkdir()
        self.addCleanup(self._tmp.cleanup)

    def path(self, device_id: str) -> Path:
        return self.root / "devices" / f"{device_id}.yaml"

    def create(self, **overrides):
        arguments = {"identity": IDENTITY, "ports": PORTS, "root": self.root, **overrides}
        return devicefile.new_device(**arguments)

    def test_a_created_class_is_a_class_every_reader_can_load(self):
        path, device = self.create()
        self.assertEqual(path, self.path("acme_thing"))
        self.assertEqual("Thing", device.identity.model)
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(builder.SCHEMA_COMMENT + "\n"), "line 1 points at the schema")
        classes, problems = load_device_classes(self.root)
        self.assertEqual([], problems)
        self.assertIn("acme_thing", classes)
        self.assertEqual(2, len(classes["acme_thing"].ports))

    def test_a_class_with_no_ports_is_refused_and_nothing_is_written(self):
        with self.assertRaises(devicefile.DeviceFileError) as raised:
            self.create(ports=[])
        self.assertIn("port", str(raised.exception))
        self.assertEqual([], list((self.root / "devices").iterdir()))

    def test_a_clash_is_refused_and_the_existing_file_is_untouched(self):
        self.create()
        before = self.path("acme_thing").read_bytes()
        with self.assertRaises(devicefile.DeviceFileError) as raised:
            self.create()
        self.assertIn("already exists", str(raised.exception))
        self.assertEqual(before, self.path("acme_thing").read_bytes(), "a clash is never overwritten")

    def test_an_unusable_id_or_a_missing_name_is_refused(self):
        for overrides in ({"device_id": "_example"}, {"device_id": "with space"}, {"device_id": ""}):
            with self.subTest(overrides=overrides):
                with self.assertRaises(devicefile.DeviceFileError):
                    self.create(**overrides)
        for identity in (
            {**IDENTITY, "manufacturer": ""},
            {**IDENTITY, "model": "   "},
            {"manufacturer": "ACME"},
        ):
            with self.subTest(identity=identity):
                with self.assertRaises(devicefile.DeviceFileError):
                    self.create(identity=identity)
        self.assertEqual([], list((self.root / "devices").iterdir()))

    def test_a_spec_the_schema_refuses_is_a_refusal_not_a_crash(self):
        broken = [{**PORTS[0], "connector": "not_a_connector"}]
        with self.assertRaises(devicefile.DeviceFileError) as raised:
            self.create(ports=broken)
        self.assertIn("connector", str(raised.exception).lower())
        self.assertEqual([], list((self.root / "devices").iterdir()))

    def test_power_is_written_only_when_it_is_stated(self):
        self.create()
        without = yaml.safe_load(self.path("acme_thing").read_text(encoding="utf-8"))
        self.assertNotIn("power", without, "not stated is the honest state - never a guess")

        self.create(device_id="acme_powered", power={"source": "external_adapter", "dc_voltage_v": 12})
        powered = yaml.safe_load(self.path("acme_powered").read_text(encoding="utf-8"))
        self.assertEqual(12.0, powered["power"]["dc_voltage_v"])

    def test_no_temp_file_survives_the_write(self):
        self.create()
        self.assertEqual(["acme_thing.yaml"], sorted(path.name for path in (self.root / "devices").iterdir()))


class CanonicaliseCommandTests(unittest.TestCase):
    """The remedy the canonical-form guard names has to actually work."""

    def test_it_rewrites_a_hand_edited_class_and_skips_the_template(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            template = directory / "_example.yaml"
            template.write_text("keep: me  # a comment\n", encoding="utf-8")

            source = (ROOT / "devices" / "samson_r6a.yaml").read_text(encoding="utf-8")
            hand_edited = source.replace("schema_version: '1.0'", 'schema_version: "1.0"')
            self.assertNotEqual(source, hand_edited, "fixture assumption: the dumper single-quotes 1.0")
            target = directory / "samson_r6a.yaml"
            target.write_text(hand_edited, encoding="utf-8")

            self.assertEqual(0, devicefile.main(["--canonicalise", str(directory)]))
            self.assertEqual(source, target.read_text(encoding="utf-8"))
            self.assertIn("# a comment", template.read_text(encoding="utf-8"), "the template is left alone")


if __name__ == "__main__":
    unittest.main()
