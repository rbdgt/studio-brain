import re
from pathlib import Path
import streamlit as st
import yaml
from pydantic import ValidationError
from schema import (
    CATEGORIES, CONNECTOR_TYPES, DISPLAY_TYPES, MARKET_STATUSES,
    MIDI_THRU_MODES, PARADIGMS, PORT_DIRS, PRICE_TIERS,
    ROUTING_BEHAVIORS, SIGNAL_LEVELS, SIGNAL_TYPES,
    export_schemas,
)
from builder import (
    UNKNOWN_DISPLAY,
    build_device_document,
    display_value,
    preserved_blocks,
)
import devicefile

ROOT = Path(__file__).parent
DEVICES_DIR = ROOT / "devices"
MANUALS_DIR = ROOT / "manuals"
DEVICES_DIR.mkdir(exist_ok=True)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def lines_to_list(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def csv_to_list(text: str) -> list[str]:
    return [item.strip() for item in text.split(",") if item.strip()]


st.set_page_config(page_title="Studio-Brain Device Builder", layout="wide")
st.title("Studio-Brain Hardware YAML Builder")

# --- SIDEBAR: Load Existing File & Section Toggles ---
with st.sidebar:
    st.header("1. Source")
    existing_files = sorted(p.name for p in DEVICES_DIR.glob("*.yaml") if not p.name.startswith("_"))
    mode = st.radio("Mode", ["Create New Device", "Edit Existing YAML"])

    loaded: dict = {}
    selected_file = None
    if mode == "Edit Existing YAML" and existing_files:
        selected_file = st.selectbox("Select device file", existing_files)
        loaded = yaml.safe_load((DEVICES_DIR / selected_file).read_text(encoding="utf-8")) or {}
    elif mode == "Edit Existing YAML":
        st.info("No device YAML files found in `devices/` yet.")

    st.header("2. Active Sections")
    st.caption("Disable sections that don't apply (e.g. MIDI on a passive patchbay).")
    editing = bool(loaded)
    use_routing = st.checkbox("Internal Routing (Patchbays/Routers)", value=bool(loaded.get("internal_routing")))
    use_caps = st.checkbox(
        "Sonic Capabilities", value=bool(loaded.get("capabilities")) if editing else True
    )
    use_surface = st.checkbox(
        "Control Surface & Ergonomics", value=bool(loaded.get("control_surface")) if editing else True
    )
    use_midi = st.checkbox(
        "MIDI & Sync", value=bool(loaded.get("midi_and_sync")) if editing else True
    )
    use_econ = st.checkbox("Economics & Gap-Finder Tags", value=bool(loaded.get("economics")))

    st.divider()
    if st.button("Regenerate JSON schemas"):
        for written in export_schemas(ROOT / "schemas"):
            st.success(f"Updated {written.relative_to(ROOT)}")

# --- MAIN TABS ---
tab_id, tab_sonic, tab_midi, tab_quirks = st.tabs([
    "1. Identity & Ports",
    "2. Capabilities & Control Surface",
    "3. MIDI, Sync & Routing",
    "4. Notes & Economics",
])

# TAB 1: IDENTITY & PORTS
with tab_id:
    id_data = loaded.get("identity", {})
    c1, c2 = st.columns(2)
    manufacturer = c1.text_input("Manufacturer *", value=id_data.get("manufacturer", ""))
    model = c2.text_input("Model *", value=id_data.get("model", ""))

    c3, c4 = st.columns(2)
    default_cats = [c for c in id_data.get("category", []) if c in CATEGORIES]
    category = c3.multiselect("Category", options=CATEGORIES, default=default_cats)

    manual_files = [""] + sorted(f"manuals/{p.name}" for p in MANUALS_DIR.glob("*.md"))
    current_manual = id_data.get("manual_ref") or ""
    if current_manual and current_manual not in manual_files:
        manual_files.append(current_manual)
    manual_ref = c4.selectbox(
        "Normalized Manual Reference",
        options=manual_files,
        index=manual_files.index(current_manual),
    )

    st.subheader("Physical Ports")
    st.caption("Add every physical jack. Use snake_case IDs (e.g. `audio_out_l`, `din_in`).")
    default_ports = loaded.get("ports") or [
        {"id": "audio_out_l", "label": "Main Out L", "dir": "out", "signal": "audio", "connector": "trs_1_4", "level": "+4dBu", "notes": ""}
    ]
    edited_ports = st.data_editor(
        default_ports,
        num_rows="dynamic",
        use_container_width=True,
        column_config={
            "id": st.column_config.TextColumn("Port ID *", required=True),
            "label": st.column_config.TextColumn("Chassis Label *", required=True),
            "dir": st.column_config.SelectboxColumn("Direction *", options=PORT_DIRS, required=True),
            "signal": st.column_config.SelectboxColumn("Signal *", options=SIGNAL_TYPES, required=True),
            "connector": st.column_config.SelectboxColumn("Connector *", options=CONNECTOR_TYPES, required=True),
            "level": st.column_config.SelectboxColumn("Level", options=SIGNAL_LEVELS),
            "notes": st.column_config.TextColumn("Notes"),
        },
    )

# TAB 2: CAPABILITIES & CONTROL SURFACE
with tab_sonic:
    if use_caps:
        st.subheader("Sonic Architecture & Capabilities")
        cap_data = loaded.get("capabilities") or {}
        c1, c2 = st.columns(2)
        poly_val = cap_data.get("polyphony")
        polyphony = c1.number_input("Polyphony (0 = N/A or monophonic)", min_value=0, value=int(poly_val or 0))
        multitimbral = c2.number_input(
            "Multitimbral Parts",
            min_value=0,
            value=int(cap_data.get("multitimbral_parts", 1)),
            help="0 = the unit is not a sound generator (e.g. a mixer).",
        )
        arch_summary = st.text_area("Architecture Summary", value=cap_data.get("architecture_summary", ""), height=90)
        tags_str = st.text_input("Sonic Tags (comma-separated)", value=", ".join(cap_data.get("tags", [])))

    if use_surface:
        st.subheader("Control Surface & Ergonomics")
        surf = loaded.get("control_surface") or {}
        tactile = surf.get("tactile_inputs") or {}
        c1, c2, c3, c4 = st.columns(4)
        paradigm = c1.selectbox(
            "Paradigm", PARADIGMS,
            index=PARADIGMS.index(surf["paradigm"]) if surf.get("paradigm") in PARADIGMS else 0
        )
        display_options = [UNKNOWN_DISPLAY, *DISPLAY_TYPES]
        display = c2.selectbox(
            "Display",
            display_options,
            index=display_options.index(surf["display"]) if surf.get("display") in DISPLAY_TYPES else 0,
            help="Keep '(not stated)' when the panel has a display whose type the manual never documents.",
        )
        keys_or_pads = c3.text_input("Keys / Pads", value=tactile.get("keys_or_pads", "none"))
        aftertouch = c4.checkbox("Aftertouch", value=bool(tactile.get("aftertouch", False)))

        perf_controls = st.text_input(
            "Performance Controls (comma-separated)",
            value=", ".join(tactile.get("performance_controls", [])),
        )
        col_a, col_b = st.columns(2)
        hands_on = col_a.text_area(
            "Dedicated Hands-On Controls (one per line)",
            value="\n".join(surf.get("dedicated_hands_on", [])),
            height=100,
        )
        menu_buried = col_b.text_area(
            "Shift / Menu-Buried Parameters (one per line)",
            value="\n".join(surf.get("shift_or_menu_buried", [])),
            height=100,
        )
        ergo_notes = st.text_area(
            "Ergonomic Notes (one per line)",
            value="\n".join(surf.get("ergonomic_notes", [])),
            height=70,
        )

# TAB 3: MIDI, SYNC & ROUTING
with tab_midi:
    if use_midi:
        st.subheader("MIDI & Clock Sync")
        midi = loaded.get("midi_and_sync") or {}
        c1, c2, c3, c4, c5 = st.columns(5)
        midi_channels = c1.text_input(
            "MIDI Channels", value=str(midi.get("midi_channels", "")), placeholder="1-16"
        )
        thru_mode = c2.selectbox(
            "MIDI Thru Mode", MIDI_THRU_MODES,
            index=MIDI_THRU_MODES.index(midi["midi_thru_mode"]) if midi.get("midi_thru_mode") in MIDI_THRU_MODES else 3
        )
        clock_rx = c3.checkbox("Clock Rx", value=bool(midi.get("clock_rx", True)))
        clock_tx = c4.checkbox("Clock Tx", value=bool(midi.get("clock_tx", False)))
        pc_rx = c5.checkbox("Program Change Rx", value=bool(midi.get("program_change_rx", True)))

        st.caption("Key MIDI CC Parameters")
        raw_params = midi.get("key_parameters") or []
        table_params = [
            {
                "name": p.get("name", ""),
                "cc": p.get("cc", 0),
                "min": p.get("range", [0, 127])[0],
                "max": p.get("range", [0, 127])[1],
            }
            for p in raw_params
        ]
        edited_params = st.data_editor(
            table_params,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "name": st.column_config.TextColumn("Parameter Name", required=True),
                "cc": st.column_config.NumberColumn("CC#", min_value=0, max_value=127, step=1, required=True),
                "min": st.column_config.NumberColumn("Min", min_value=0, max_value=127, default=0),
                "max": st.column_config.NumberColumn("Max", min_value=0, max_value=127, default=127),
            },
        )

    if use_routing:
        st.subheader("Internal Default Routing (Patchbays / Matrix Mixers)")
        raw_routes = loaded.get("internal_routing") or [
            {"from": "ch01_top_rear", "to": "ch01_bottom_rear", "behavior": "half_normalled"}
        ]
        edited_routes = st.data_editor(
            raw_routes,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "from": st.column_config.TextColumn("From Port ID", required=True),
                "to": st.column_config.TextColumn("To Port ID", required=True),
                "behavior": st.column_config.SelectboxColumn("Behavior", options=ROUTING_BEHAVIORS, required=True),
            },
        )

# TAB 4: NOTES & ECONOMICS
with tab_quirks:
    st.subheader("Class notes")
    existing_notes = loaded.get("notes") or {}
    notes_summary = st.text_area(
        "Summary - what this class covers and where it came from (one or two sentences plus the manual)",
        value=existing_notes.get("summary") or "",
        height=80,
    )
    notes_cautions = st.text_area(
        "Cautions - what bites: adapters, polarity, a menu state that silences something (one per line)",
        value="\n".join(existing_notes.get("cautions") or []),
        height=130,
    )
    notes_limitations = st.text_area(
        "Limitations - what this class deliberately does not claim (one per line)",
        value="\n".join(existing_notes.get("limitations") or []),
        height=110,
    )

    if use_econ:
        st.subheader("Economics & Gap-Finder Metadata")
        econ = loaded.get("economics") or {}
        c1, c2, c3, c4 = st.columns(4)
        tier_opts = [""] + PRICE_TIERS
        price_tier = c1.selectbox(
            "Price Tier", tier_opts,
            index=tier_opts.index(econ["price_tier"]) if econ.get("price_tier") in tier_opts else 0
        )
        market_status = c2.selectbox(
            "Market Status", MARKET_STATUSES,
            index=MARKET_STATUSES.index(econ["market_status"]) if econ.get("market_status") in MARKET_STATUSES else 0
        )
        used_range = econ.get("typical_used_range_eur") or [0, 0]
        used_min = c3.number_input("Used Min (EUR)", min_value=0, value=int(used_range[0]))
        used_max = c4.number_input("Used Max (EUR)", min_value=0, value=int(used_range[1]))
        solves = st.text_input(
            "Solves Problems Tags (comma-separated, e.g. midi_clock_distribution, adat_8ch_io_expansion)",
            value=", ".join(econ.get("solves_problems", [])),
        )

# --- BUILD, VALIDATE & SAVE ---
st.divider()
st.subheader("Validate & Export YAML")

clean_ports = [
    {k: v for k, v in row.items() if v not in (None, "")}
    for row in edited_ports
    if row.get("id") and row.get("label")
]

identity_block = {
    "manufacturer": manufacturer.strip(),
    "model": model.strip(),
    "category": category,
    "manual_ref": manual_ref or None,
}

routing_block = None
if use_routing:
    routing_block = [
        {"from": r["from"], "to": r["to"], "behavior": r["behavior"]}
        for r in edited_routes
        if r.get("from") and r.get("to")
    ]

capabilities_block = None
if use_caps:
    capabilities_block = {
        "polyphony": int(polyphony) or None,
        "multitimbral_parts": int(multitimbral),
        "architecture_summary": arch_summary.strip() or None,
        "tags": csv_to_list(tags_str),
    }

control_surface_block = None
if use_surface:
    control_surface_block = {
        "paradigm": paradigm,
        "display": display_value(display),
        "tactile_inputs": {
            "keys_or_pads": keys_or_pads.strip() or "none",
            "aftertouch": aftertouch,
            "performance_controls": csv_to_list(perf_controls),
        },
        "dedicated_hands_on": lines_to_list(hands_on),
        "shift_or_menu_buried": lines_to_list(menu_buried),
        "ergonomic_notes": lines_to_list(ergo_notes),
    }

midi_block = None
if use_midi:
    midi_block = {
        "midi_channels": midi_channels.strip() or None,
        "clock_rx": clock_rx,
        "clock_tx": clock_tx,
        "midi_thru_mode": thru_mode,
        "program_change_rx": pc_rx,
        "key_parameters": [
            {"name": p["name"], "cc": int(p["cc"]), "range": [int(p.get("min", 0)), int(p.get("max", 127))]}
            for p in edited_params
            if p.get("name")
        ],
    }

economics_block = None
if use_econ:
    economics_block = {
        "solves_problems": csv_to_list(solves),
        "market_status": market_status,
        "price_tier": price_tier or None,
        "typical_used_range_eur": [int(used_min), int(used_max)] if used_max > 0 else None,
    }

notes_block = {
    "summary": notes_summary.strip() or None,
    "cautions": lines_to_list(notes_cautions),
    "limitations": lines_to_list(notes_limitations),
}

document = build_device_document(
    loaded,
    identity=identity_block,
    ports=clean_ports,
    internal_routing=routing_block,
    capabilities=capabilities_block,
    control_surface=control_surface_block,
    midi_and_sync=midi_block,
    notes=notes_block,
    economics=economics_block,
)

kept = preserved_blocks(document)
if kept:
    st.info(
        "Kept verbatim - this form cannot edit: "
        + ", ".join(f"`{key}`" for key in kept)
        + ". They are written back unchanged."
    )
    for key, value in kept.items():
        with st.expander(f"{key} (read-only, preserved)"):
            st.code(yaml.safe_dump({key: value}, sort_keys=False, allow_unicode=True), language="yaml")

default_filename = selected_file or (
    f"{slugify(manufacturer)}_{slugify(model)}.yaml" if manufacturer and model else "new_device.yaml"
)
target_filename = st.text_input("Output filename inside `devices/`", value=default_filename)

try:
    yaml_output = devicefile.render(document)
    st.code(yaml_output, language="yaml")

    if st.button("Save Validated YAML to Disk", type="primary"):
        out_path = devicefile.path_from_filename(target_filename)
        devicefile.save_document(out_path, document)
        st.success(f"Saved valid device profile to `{out_path.relative_to(ROOT)}`")
except ValidationError as exc:
    st.error("Fix validation errors before saving:")
    st.code(str(exc))
except devicefile.DeviceFileError as problem:
    st.error(str(problem))
