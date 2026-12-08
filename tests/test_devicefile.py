"""Creating a device class: the seam a stranger's gear comes in through.

ROADMAP phase 7 (owner decision 2026-11-24): gear must be addable without editing YAML.
`devicefile` is only the *writer* - `builder` assembles the payload and `schema` judges it - so
these tests pin the rules a class cannot be created without: a file-name id, at least one port,
a clash that is refused rather than suffixed, and a document the schema would accept.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Optional

import yaml
from pydantic import ValidationError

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


class PatchDeviceTests(unittest.TestCase):
    """Editing a class: the write `PATCH /api/devices/{id}` sits on (item 106c).

    The subject is a real class with parts, per-part settings and a CC map - exactly the blocks a form
    must keep - copied into a temporary root, so the repository is never touched. Every assertion is
    about one of two things: the facts a form edits reach the file, and nothing else does.
    """

    CLASS = "elektron_octatrack_mk2"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "devices").mkdir()
        self.copy("elektron_octatrack_mk2")
        self.addCleanup(self._tmp.cleanup)

    def copy(self, device_id: str) -> Path:
        target = self.root / "devices" / f"{device_id}.yaml"
        shutil.copy(ROOT / "devices" / f"{device_id}.yaml", target)
        return target

    def path(self, device_id: str = CLASS) -> Path:
        return self.root / "devices" / f"{device_id}.yaml"

    def text(self, device_id: str = CLASS) -> str:
        return self.path(device_id).read_text(encoding="utf-8")

    def parsed(self, device_id: str = CLASS) -> dict:
        return yaml.safe_load(self.text(device_id))

    def form(self, device_id: str = CLASS):
        return devicefile.load_class(device_id, root=self.root)

    def patch(self, changes: dict, *, expected: Optional[str] = None, device_id: str = CLASS):
        return devicefile.patch_device(device_id, changes, expected=expected, root=self.root)

    def test_the_form_is_three_sections_and_the_rest_is_named_not_handed_out(self):
        editable, stamp, preserved = self.form()
        self.assertEqual({"identity", "ports", "notes"}, set(editable))
        for block in ("parts", "part_settings", "configurable_settings", "channel_model", "power"):
            with self.subTest(block=block):
                self.assertIn(block, preserved, "a form must be told what it keeps verbatim")
        self.assertNotIn("schema_version", preserved, "a pointer is not a block a person keeps")
        self.assertEqual(devicefile.fingerprint(self.text()), stamp)

    def test_a_patch_that_changes_nothing_changes_nothing(self):
        """The writer is a fixpoint: a no-op edit is a no-op diff (item 108's guarantee, kept)."""
        before = self.text()
        _path, _device, report = self.patch({}, expected=self.form()[1])
        self.assertEqual(before, self.text(), "a save with nothing to say rewrote the file")
        self.assertEqual(devicefile.fingerprint(before), report["fingerprint"])
        self.assertEqual([], report["changed"])

    def test_a_notes_edit_keeps_every_block_it_did_not_open(self):
        editable, stamp, _preserved = self.form()
        notes = dict(editable["notes"])
        notes["summary"] = "Rewritten by the canvas class editor."
        before = self.parsed()
        _path, device, report = self.patch({"notes": notes}, expected=stamp)

        after = self.parsed()
        self.assertEqual(["notes"], report["changed"])
        self.assertEqual("Rewritten by the canvas class editor.", after["notes"]["summary"])
        for key in before:
            if key == "notes":
                continue
            with self.subTest(key=key):
                self.assertEqual(before[key], after[key], f"{key} changed although the form did not open it")
        self.assertEqual(len(before["configurable_settings"]), len(after["configurable_settings"]))
        self.assertEqual("Octatrack MKII", device.identity.model)
        self.assertNotEqual(stamp, report["fingerprint"], "the fingerprint must follow the content")
        self.assertEqual(builder.render_device_yaml(after), self.text(), "the file stays canonical")


    def test_a_port_edit_rewrites_only_that_row(self):
        """A row carries every key the class had; the form overlays the columns it shows."""
        editable, stamp, _preserved = self.form()
        ports = [dict(port) for port in editable["ports"]]
        target = next(port for port in ports if port.get("pair_with"))
        original = dict(target)
        target["label"] = f"{original['label']} (renamed)"
        _path, _device, _report = self.patch({"ports": ports}, expected=stamp)

        after = self.parsed()["ports"]
        edited = next(port for port in after if port["id"] == original["id"])
        self.assertEqual(f"{original['label']} (renamed)", edited["label"])
        for key, value in original.items():
            if key == "label":
                continue
            with self.subTest(key=key):
                self.assertEqual(value, edited.get(key), f"a column the form does not show ({key}) was lost")

    def test_an_identity_edit_renames_nothing(self):
        """A model can be corrected; the id is what every unit and every caution points at."""
        editable, stamp, _preserved = self.form()
        identity = {**editable["identity"], "model": "Octatrack MKII (corrected)"}
        path, device, _report = self.patch({"identity": identity}, expected=stamp)
        self.assertEqual(self.path(), path, "an edit never moves the file")
        self.assertEqual("Octatrack MKII (corrected)", device.identity.model)
        self.assertIn("model: Octatrack MKII (corrected)", self.text())

    def test_a_stale_fingerprint_is_refused_and_the_file_kept(self):
        before = self.text()
        with self.assertRaises(devicefile.DeviceFileChanged) as raised:
            self.patch({"notes": {"summary": "late"}}, expected="not-the-fingerprint")
        self.assertEqual(409, raised.exception.status)
        self.assertEqual({"reload": True}, raised.exception.hint)
        self.assertEqual(before, self.text(), "a stale write must not touch the file")

    def test_a_block_the_form_does_not_edit_is_refused_by_name(self):
        """The refusal names what it edits, and says why an id is not among them."""
        before = self.text()
        for section in ("parts", "part_settings", "configurable_settings", "power", "device_id"):
            with self.subTest(section=section):
                with self.assertRaises(devicefile.DeviceFileError) as raised:
                    self.patch({section: []})
                self.assertIn(section, str(raised.exception))
                self.assertEqual(400, raised.exception.status)
        self.assertIn("YAML job", str(raised.exception))
        self.assertEqual(before, self.text())

    def test_a_class_may_not_be_left_with_no_ports(self):
        with self.assertRaises(devicefile.DeviceFileError) as raised:
            self.patch({"ports": []})
        self.assertIn("port", str(raised.exception))

    def test_a_spec_the_schema_refuses_is_a_refusal_not_a_crash(self):
        editable, stamp, _preserved = self.form()
        broken = [{**editable["ports"][0], "connector": "not_a_connector"}]
        before = self.text()
        with self.assertRaises(devicefile.DeviceFileError) as raised:
            self.patch({"ports": broken}, expected=stamp)
        self.assertIn("connector", str(raised.exception).lower())
        self.assertEqual(before, self.text(), "a refused spec writes nothing")

    def test_a_class_that_is_not_there_is_404(self):
        with self.assertRaises(devicefile.DeviceFileNotFound) as raised:
            self.patch({}, device_id="no_such_class")
        self.assertEqual(404, raised.exception.status)
        with self.assertRaises(devicefile.DeviceFileNotFound):
            self.form("no_such_class")

    def test_an_id_that_cannot_name_a_file_never_reaches_the_disk(self):
        for device_id in ("../../etc/passwd", "with space", "_example", ""):
            with self.subTest(device_id=device_id):
                with self.assertRaises(devicefile.DeviceFileError):
                    self.patch({}, device_id=device_id)

    def test_a_null_in_a_section_the_form_did_not_open_is_not_rewritten(self):
        """`korg_wavestation_ad` carries explicit `null`s; opening notes must not tidy them away."""
        self.copy("korg_wavestation_ad")
        editable, stamp, _preserved = self.form("korg_wavestation_ad")
        notes = dict(editable["notes"])
        notes["summary"] = "A/D, notes only."
        before = self.parsed("korg_wavestation_ad")
        self.patch({"notes": notes}, expected=stamp, device_id="korg_wavestation_ad")
        after = self.parsed("korg_wavestation_ad")
        self.assertEqual(before["ports"], after["ports"], "an unopened block lost its nulls")
        self.assertEqual(before["capabilities"], after["capabilities"])


class SaveDocumentTests(unittest.TestCase):
    """The builder form's save path: one writer, one atomic write, one name rule (item 129).

    `app.py` used to render text itself and call `Path.write_text`, so the Streamlit save was
    neither atomic nor name-checked. It now saves through `devicefile`, and these tests pin what
    that guarantees: the bytes are the canonical rendering, the temporary sibling never survives,
    a document the schema refuses is never written, and a typed filename cannot become a path.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "devices").mkdir()
        self.addCleanup(self._tmp.cleanup)
        path, _ = devicefile.new_device(identity=IDENTITY, ports=PORTS, root=self.root)
        self.document = yaml.safe_load(path.read_text(encoding="utf-8"))

    def test_save_document_writes_exactly_the_canonical_rendering(self):
        target = self.root / "devices" / "acme_thing_copy.yaml"
        saved = devicefile.save_document(target, self.document)
        self.assertEqual(target, saved)
        self.assertEqual(devicefile.render(self.document), target.read_text(encoding="utf-8"))

    def test_save_document_leaves_no_temporary_file_behind(self):
        target = self.root / "devices" / "acme_thing.yaml"
        devicefile.save_document(target, self.document)
        self.assertEqual(["acme_thing.yaml"], sorted(path.name for path in (self.root / "devices").iterdir()))

    def test_save_document_refuses_a_document_the_schema_would_reject(self):
        broken = {**self.document, "identity": {"model": "Nameless"}}
        target = self.root / "devices" / "broken.yaml"
        with self.assertRaises(ValidationError):
            devicefile.save_document(target, broken)
        self.assertFalse(target.exists(), "a refused document must not reach the disk")

    def test_path_from_filename_accepts_an_optional_yaml_suffix(self):
        expected = self.root / "devices" / "acme_thing.yaml"
        self.assertEqual(expected, devicefile.path_from_filename("acme_thing", root=self.root))
        self.assertEqual(expected, devicefile.path_from_filename(" acme_thing.yaml ", root=self.root))

    def test_path_from_filename_refuses_a_path_rather_than_a_file_name(self):
        for bad in ("../evil", "sub/evil", "C:evil", "_example", "1acme", ""):
            with self.subTest(candidate=bad):
                with self.assertRaises(devicefile.DeviceFileError):
                    devicefile.path_from_filename(bad, root=self.root)

    def test_the_streamlit_form_saves_through_the_writer(self):
        """One way onto disk: the form may not grow its own `write_text` back."""
        source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn(".write_text(", source)
        self.assertIn("save_document", source)
        self.assertIn("path_from_filename", source)


if __name__ == "__main__":
    unittest.main()
