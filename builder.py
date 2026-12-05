"""Pure payload assembly for the Streamlit builder (`app.py`).

The builder renders only part of a device class, so it must **merge** its form
values over the loaded YAML instead of replacing the document. Otherwise every
block it cannot edit (`power`, `parts`, `part_settings`, `configurable_settings`,
`channel_model`, unknown extras) vanishes on save — the defect recorded in
PROJECT_STATE §7 item 1.

`None` inside a section means "not stated": the key is removed rather than
inherited from the loaded file, which is how an undocumented `display` stays
undocumented. Passing `None` for a whole section drops that block.
"""

from __future__ import annotations

from typing import Any, Optional

import yaml

from schema import DeviceDefinition

UNKNOWN_DISPLAY = "(not stated)"
SCHEMA_COMMENT = "# yaml-language-server: $schema=../schemas/device.schema.json"
#: Wide enough that a setting, a port or a prose entry is never wrapped onto a second line.
#: `setupfile.py` carries the same constant for rigs, for the same reason - a folded value rewrites
#: wholesale in a diff, a single line does not.
WIDTH = 1000

#: Blocks the form owns. Everything else is preserved verbatim on save.
FORM_KEYS = (
    "schema_version",
    "identity",
    "ports",
    "internal_routing",
    "capabilities",
    "control_surface",
    "midi_and_sync",
    "notes",
    "economics",
)


def display_value(selection: str) -> Optional[str]:
    """Translate the UI's "(not stated)" choice into a null display."""
    return None if selection == UNKNOWN_DISPLAY else selection


def preserved_blocks(document: dict[str, Any]) -> dict[str, Any]:
    """The blocks the form cannot edit, so the UI can show what is kept."""
    return {key: value for key, value in document.items() if key not in FORM_KEYS}


def _merge_section(loaded: dict[str, Any], key: str, values: dict[str, Any]) -> dict[str, Any]:
    """Overlay `values` on the loaded section; None deletes a field.

    An empty list the loaded section never had is dropped too, so editing a
    class does not grow `tags: []` / `key_parameters: []` noise.
    """
    existing = loaded.get(key) or {}
    merged = {**existing, **{field: value for field, value in values.items() if value is not None}}
    for field, value in values.items():
        if value is None:
            merged.pop(field, None)
        elif isinstance(value, list) and not value and field not in existing:
            merged.pop(field, None)
    return merged


def build_device_document(
    loaded: dict[str, Any],
    *,
    identity: dict[str, Any],
    ports: list[dict[str, Any]],
    internal_routing: Optional[list[dict[str, Any]]] = None,
    capabilities: Optional[dict[str, Any]] = None,
    control_surface: Optional[dict[str, Any]] = None,
    midi_and_sync: Optional[dict[str, Any]] = None,
    notes: Optional[dict[str, Any]] = None,
    economics: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Merge the form onto `loaded`, keeping every block the form does not own."""
    document: dict[str, Any] = dict(loaded)
    document.setdefault("schema_version", "1.0")
    document["identity"] = _merge_section(loaded, "identity", identity)
    document["ports"] = list(ports)

    sections: dict[str, Any] = {
        "internal_routing": internal_routing,
        "capabilities": capabilities,
        "control_surface": control_surface,
        "midi_and_sync": midi_and_sync,
        "notes": notes,
        "economics": economics,
    }
    for key, values in sections.items():
        if values is None:
            document.pop(key, None)
        elif isinstance(values, list):
            if values:
                document[key] = list(values)
            else:
                document.pop(key, None)
        else:
            merged = _merge_section(loaded, key, values)
            if merged:
                document[key] = merged
            else:
                document.pop(key, None)

    return document


def render_device_yaml(document: dict[str, Any], *, validate: bool = True) -> str:
    """Validate the merged document and render it in canonical form, schema comment first.

    `width=WIDTH` is not cosmetic: without it a long value folds, and a folded value rewrites
    wholesale the moment one word changes. That is what made re-saving a class cost 15,445 lines.
    """
    if validate:
        DeviceDefinition.model_validate(document)
    body = yaml.safe_dump(document, sort_keys=False, allow_unicode=True, width=WIDTH)
    return SCHEMA_COMMENT + "\n" + body
