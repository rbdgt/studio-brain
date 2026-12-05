"""The Streamlit builder must never drop a block it cannot edit.

`builder.build_device_document` is the merge layer behind `app.py`. These tests
prove the property the old form-to-payload pipeline violated (PROJECT_STATE §7
item 1): opening a class and saving it unchanged keeps every block, including
`power`, `parts`, `part_settings`, `configurable_settings` and `channel_model`.

Run from the repository root:

    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

import yaml
from pydantic import ValidationError

from builder import (
    SCHEMA_COMMENT,
    UNKNOWN_DISPLAY,
    build_device_document,
    display_value,
    preserved_blocks,
    render_device_yaml,
)

ROOT = Path(__file__).resolve().parents[1]
PRESERVED_ON_L6MAX = ("power", "parts", "part_settings", "configurable_settings")


def load(name: str) -> dict:
    with (ROOT / "devices" / name).open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def normalise(value):
    """Ignore formatting-only differences (folded scalars keep a trailing newline)."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return [normalise(item) for item in value]
    if isinstance(value, dict):
        return {key: normalise(item) for key, item in value.items()}
    return value


def form_from(document: dict) -> dict:
    """The widget values `app.py` would hold after opening `document`."""
    identity = document.get("identity") or {}
    caps = document.get("capabilities")
    surf = document.get("control_surface")
    midi = document.get("midi_and_sync")
    econ = document.get("economics")
    tactile = (surf or {}).get("tactile_inputs") or {}
    used = (econ or {}).get("typical_used_range_eur") or [0, 0]
    return dict(
        identity={
            "manufacturer": identity.get("manufacturer", ""),
            "model": identity.get("model", ""),
            "category": identity.get("category") or [],
            "manual_ref": identity.get("manual_ref") or None,
        },
        ports=[dict(port) for port in document.get("ports") or []],
        internal_routing=[dict(route) for route in document["internal_routing"]]
        if document.get("internal_routing")
        else None,
        capabilities={
            "polyphony": (caps or {}).get("polyphony") or None,
            "multitimbral_parts": (caps or {}).get("multitimbral_parts", 1),
            "architecture_summary": (caps or {}).get("architecture_summary") or None,
            "tags": (caps or {}).get("tags") or [],
        }
        if caps is not None
        else None,
        control_surface={
            "paradigm": surf["paradigm"],
            "display": display_value(surf.get("display") or UNKNOWN_DISPLAY),
            "tactile_inputs": {
                "keys_or_pads": tactile.get("keys_or_pads", "none"),
                "aftertouch": bool(tactile.get("aftertouch", False)),
                "performance_controls": tactile.get("performance_controls") or [],
            },
            "dedicated_hands_on": surf.get("dedicated_hands_on") or [],
            "shift_or_menu_buried": surf.get("shift_or_menu_buried") or [],
            "ergonomic_notes": surf.get("ergonomic_notes") or [],
        }
        if surf is not None
        else None,
        midi_and_sync={
            "midi_channels": midi.get("midi_channels") or None,
            "clock_rx": midi.get("clock_rx", True),
            "clock_tx": midi.get("clock_tx", False),
            "midi_thru_mode": midi.get("midi_thru_mode", "none"),
            "program_change_rx": midi.get("program_change_rx", True),
            "key_parameters": [dict(param) for param in midi.get("key_parameters") or []],
        }
        if midi is not None
        else None,
        notes=dict(document["notes"]) if document.get("notes") else None,
        economics={
            "solves_problems": econ.get("solves_problems") or [],
            "market_status": econ.get("market_status", "in_production"),
            "price_tier": econ.get("price_tier") or None,
            "msrp_eur": econ.get("msrp_eur"),
            "typical_used_range_eur": list(used) if used[1] else None,
            "price_source": econ.get("price_source") or None,
            "price_checked": econ.get("price_checked") or None,
            "price_basis": econ.get("price_basis") or None,
            "price_sample": econ.get("price_sample"),
        }
        if econ is not None
        else None,
    )


class RoundTripTests(unittest.TestCase):
    def test_open_and_save_unchanged_is_lossless(self):
        files = sorted((ROOT / "devices").glob("*.yaml"))
        self.assertTrue(files)
        for path in files:
            with self.subTest(device=path.stem):
                loaded = load(path.name)
                document = build_device_document(loaded, **form_from(loaded))
                self.assertEqual(normalise(document), normalise(loaded))

    def test_rendered_output_keeps_the_schema_comment_and_validates(self):
        loaded = load("zoom_l6max.yaml")
        text = render_device_yaml(build_device_document(loaded, **form_from(loaded)))
        self.assertTrue(text.startswith(SCHEMA_COMMENT + "\n"))
        self.assertIn("parts:", text)


class BuilderBehaviourTests(unittest.TestCase):
    def setUp(self):
        self.loaded = load("zoom_l6max.yaml")
        self.form = form_from(self.loaded)

    def test_editing_leaves_preserved_blocks_untouched(self):
        form = {**self.form, "identity": {**self.form["identity"], "manufacturer": "ZOOM CORPORATION"}}
        form["ports"] = [dict(port) for port in self.form["ports"]]
        form["ports"][0]["label"] = "INPUT 1 (edited)"
        document = build_device_document(self.loaded, **form)

        self.assertEqual(document["identity"]["manufacturer"], "ZOOM CORPORATION")
        self.assertEqual(document["ports"][0]["label"], "INPUT 1 (edited)")
        for key in PRESERVED_ON_L6MAX:
            with self.subTest(block=key):
                self.assertEqual(normalise(document[key]), normalise(self.loaded[key]))

    def test_undocumented_display_stays_undocumented(self):
        document = build_device_document(self.loaded, **self.form)
        self.assertNotIn("display", document["control_surface"])

    def test_an_explicit_display_is_written(self):
        form = {**self.form, "control_surface": {**self.form["control_surface"], "display": "oled"}}
        document = build_device_document(self.loaded, **form)
        self.assertEqual(document["control_surface"]["display"], "oled")

    def test_picking_the_unknown_option_maps_to_none(self):
        form = {
            **self.form,
            "control_surface": {**self.form["control_surface"], "display": display_value(UNKNOWN_DISPLAY)},
        }
        document = build_device_document(self.loaded, **form)
        self.assertNotIn("display", document["control_surface"])

    def test_switching_a_section_off_removes_it(self):
        document = build_device_document(self.loaded, **{**self.form, "capabilities": None})
        self.assertNotIn("capabilities", document)
        self.assertIn("power", document, "removing one block must not touch the others")

    def test_preserved_blocks_lists_only_uneditable_blocks(self):
        document = build_device_document(self.loaded, **self.form)
        kept = preserved_blocks(document)
        self.assertEqual(set(kept), set(PRESERVED_ON_L6MAX))

    def test_a_new_device_builds_a_valid_document(self):
        document = build_device_document(
            {},
            identity={"manufacturer": "ACME", "model": "Thing", "category": ["synthesizer"], "manual_ref": None},
            ports=[{"id": "midi_in", "label": "MIDI IN", "dir": "in", "signal": "midi", "connector": "din_5"}],
            capabilities={"polyphony": None, "multitimbral_parts": 1, "architecture_summary": None, "tags": []},
            notes=None,
        )
        self.assertEqual(document["schema_version"], "1.0")
        self.assertNotIn("manual_ref", document["identity"])
        self.assertEqual(document["capabilities"], {"multitimbral_parts": 1})
        self.assertTrue(render_device_yaml(document).startswith(SCHEMA_COMMENT))

    def test_render_refuses_an_invalid_document(self):
        document = build_device_document(
            {},
            identity={"manufacturer": "ACME", "model": "Broken", "category": [], "manual_ref": None},
            ports=[{"id": "p", "label": "P", "dir": "out", "signal": "audio", "connector": "not_a_connector"}],
        )
        with self.assertRaises(ValidationError):
            render_device_yaml(document)


class CanonicalFormTests(unittest.TestCase):
    """A real class is *exactly* what the writer produces (item 106(b)).

    Without this, "canonicalise" is a one-off script and the files drift back to hand-typography the
    first time somebody edits one by hand - which is what made `PATCH /api/devices/{id}` impossible:
    a form that rewrites a class cannot be shipped while every class is typography.

    `devices/_example.yaml` is exempt on purpose: it is the hand-authored formatting reference and
    the template, not a class a rig can use.
    """

    def classes(self):
        return sorted(
            path for path in (ROOT / "devices").glob("*.yaml") if not path.name.startswith("_")
        )

    def test_every_real_class_is_exactly_what_the_writer_produces(self):
        self.assertTrue(self.classes())
        for path in self.classes():
            with self.subTest(device=path.stem):
                text = path.read_text(encoding="utf-8")
                self.assertEqual(
                    render_device_yaml(yaml.safe_load(text)),
                    text,
                    f"devices/{path.name} is not in canonical form - run: "
                    "python devicefile.py --canonicalise devices",
                )

    def test_the_writer_is_a_fixpoint(self):
        """Rendering what the writer wrote changes nothing, so a no-op edit is a no-op diff."""
        for path in self.classes():
            with self.subTest(device=path.stem):
                once = render_device_yaml(yaml.safe_load(path.read_text(encoding="utf-8")))
                self.assertEqual(render_device_yaml(yaml.safe_load(once)), once)

    def test_a_rewrite_keeps_every_fact(self):
        """The canonicalisation commit says *no spec changed* - this is the assertion behind it."""
        for path in self.classes():
            with self.subTest(device=path.stem):
                before = yaml.safe_load(path.read_text(encoding="utf-8"))
                self.assertEqual(yaml.safe_load(render_device_yaml(before)), before)


if __name__ == "__main__":
    unittest.main()
