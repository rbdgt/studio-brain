"""MCP server for Studio-Brain.

Three layers (see ARCHITECTURE.md):
    devices/<device_id>.yaml  -> Layer 1, the device class
    inventory.yaml            -> Layer 2, the units and cables that exist (owned or planned)
    setups/<setup_id>.yaml    -> Layer 3, one rig: per-unit settings + connections

Every tool is read-only. Validation never writes inventory.yaml or setups/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from mcp.server.mcpserver import MCPServer

from schema import DeviceDefinition, Inventory, SetupConfiguration
from validation import is_setup_file, resolved_settings, validate_setup as _validate_setup
from runbook import UnknownSection, RunbookError, build_runbook, render_html, render_markdown, resolve_sections

ROOT = Path(__file__).resolve().parent
mcp = MCPServer("studio-brain")


def _read(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def _device_ids() -> list[str]:
    return sorted(p.stem for p in (ROOT / "devices").glob("*.yaml") if not p.stem.startswith("_"))


def _setup_ids() -> list[str]:
    """Every rig, chosen by `validation.is_setup_file()` - a layout file is presentation, not a rig."""
    return sorted(path.stem for path in (ROOT / "setups").glob("*.yaml") if is_setup_file(path))


def _inventory() -> Inventory | None:
    path = ROOT / "inventory.yaml"
    if not path.exists():
        return None
    return Inventory.model_validate(_read(path))


def _setup_path(setup_id: str) -> Path:
    direct = ROOT / "setups" / f"{setup_id}.yaml"
    if direct.exists():
        return direct
    candidate = Path(setup_id)
    return candidate if candidate.is_absolute() else ROOT / candidate


@mcp.tool()
def get_studio_overview() -> dict:
    """Layer 2 + 3 summary: inventory, active setup, device classes, setups and manuals."""
    inventory = _inventory()
    return {
        "active_setup": inventory.active_setup if inventory else None,
        "units": [u.model_dump(exclude_none=True) for u in inventory.units] if inventory else [],
        "cables": [c.model_dump(exclude_none=True) for c in inventory.cables] if inventory else [],
        "device_classes": _device_ids(),
        "setups": _setup_ids(),
        "manuals": sorted(p.name for p in (ROOT / "manuals").glob("*.md")),
        "layers": "devices/ = class, inventory.yaml = units + owned cables, setups/ = rig",
    }


@mcp.tool()
def get_device_profile(device_id: str) -> dict:
    """Layer 1: the device class (ports, power, settings options, MIDI map)."""
    path = ROOT / "devices" / f"{device_id}.yaml"
    if not path.exists():
        return {"error": f"Device class '{device_id}' not found.", "available": _device_ids()}
    return _read(path)


@mcp.tool()
def get_inventory() -> dict:
    """Layer 2: the gear pool (units, owned cables, ownership, availability, active_setup)."""
    inventory = _inventory()
    if inventory is None:
        return {"error": "inventory.yaml not found"}
    return inventory.model_dump(exclude_none=True)


@mcp.tool()
def list_setups() -> dict:
    """Layer 3: ids and names of every setup, plus which one is active."""
    inventory = _inventory()
    entries = []
    for setup_id in _setup_ids():
        try:
            setup = SetupConfiguration.model_validate(_read(ROOT / "setups" / f"{setup_id}.yaml"))
            entries.append(
                {
                    "setup_id": setup.setup_id,
                    "name": setup.name,
                    "mode": setup.mode,
                    "participants": [p.unit_id for p in setup.participants],
                }
            )
        except Exception as exc:  # noqa: BLE001 - report, never crash the tool
            entries.append({"setup_id": setup_id, "error": str(exc).splitlines()[0]})
    return {"active_setup": inventory.active_setup if inventory else None, "setups": entries}


@mcp.tool()
def get_setup(setup_id: str) -> dict:
    """Layer 3: one setup, as written (participant settings + connections)."""
    path = _setup_path(setup_id)
    if not path.exists():
        return {"error": f"Setup '{setup_id}' not found.", "available": _setup_ids()}
    return _read(path)


@mcp.tool()
def get_effective_settings(setup_id: str, unit_id: str) -> dict:
    """Resolve one participant's settings: setup values over class defaults."""
    inventory = _inventory()
    if inventory is None:
        return {"error": "inventory.yaml not found"}
    setup_path = _setup_path(setup_id)
    if not setup_path.exists():
        return {"error": f"Setup '{setup_id}' not found."}
    setup = SetupConfiguration.model_validate(_read(setup_path))
    participant = next((p for p in setup.participants if p.unit_id == unit_id), None)
    if participant is None:
        return {"error": f"'{unit_id}' is not a participant of '{setup_id}'."}
    unit = next((u for u in inventory.units if u.unit_id == unit_id), None)
    if unit is None:
        return {"error": f"'{unit_id}' is not in inventory.yaml."}
    device_path = ROOT / "devices" / f"{unit.device_id}.yaml"
    if not device_path.exists():
        return {"error": f"Device class '{unit.device_id}' not found."}
    device = DeviceDefinition.model_validate(_read(device_path))
    resolved = resolved_settings(device, participant)
    declared = {s.id for s in device.configurable_settings}
    declared |= {f"{p.id}.{s.id}" for p in device.parts for s in device.part_settings}
    return {
        "unit_id": unit_id,
        "device_id": unit.device_id,
        "setup_values": participant.settings,
        "effective": resolved,
        "from_class_default": sorted(k for k in resolved if k not in participant.settings),
        "floating_undeclared": sorted(k for k in resolved if k not in declared),
    }


@mcp.tool()
def validate_setup(setup_id: str, strict: bool = False, allow_new_gear: bool = False) -> dict:
    """Cross-layer validation (read-only): errors, warnings, info, channel map, acquisitions.

    Channel sharing is reported as info only - it is layering, never an error.
    """
    report = _validate_setup(setup_id, root=ROOT, allow_new_gear=allow_new_gear)
    payload = report.to_dict()
    payload["strict"] = strict
    if strict and report.warnings:
        payload["ok"] = False
        payload["strict_failure"] = True
    return payload


@mcp.tool()
def get_setup_runbook(setup_id: str, format: str = "markdown", sections: str = "") -> dict:
    """Printable setup guide for one rig (read-only).

    format="markdown" returns the field guide an agent can quote; format="html"
    returns an A4 page that a browser prints to PDF. Sections 1-3 are the work
    (machines, patch order, machine cards); appendices A-E carry power, channels,
    controller maps, troubleshooting and the rig notes.

    sections="patch,power" prints only those parts (comma-separated, any order);
    "" prints the whole sheet. The ids are need, patch, set, power, channels,
    controls, trouble, notes - an unknown one is an error, never a shorter sheet.
    """
    try:
        chosen = resolve_sections(sections)
    except UnknownSection as exc:
        return {"error": str(exc), "setup_id": setup_id}
    try:
        book = build_runbook(setup_id, root=ROOT)
    except RunbookError as exc:
        return {"error": str(exc), "setup_id": setup_id}
    text = (
        render_html(book, sections=chosen)
        if format == "html"
        else render_markdown(book, sections=chosen)
    )
    return {"setup_id": book.setup_id, "format": format, "sections": list(chosen), "text": text}


if __name__ == "__main__":
    mcp.run()