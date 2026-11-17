# Studio-Brain

A schema-driven knowledge base for a hardware studio: **normalized manuals**, **machine-readable device profiles**, and an **MCP server** that answers routing, patching and MIDI questions from real documented facts instead of guesses.

The point is deterministic signal tracing. Every jack is a typed port with a unique ID, every MIDI capability is validated against a schema, and every claim traces back to a manual page.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\pip install fastmcp pyyaml pydantic streamlit docling

.\.venv\Scripts\python server.py        # MCP server: get_studio_overview, get_device_profile
.\.venv\Scripts\python app.py           # optional: Streamlit GUI for building devices/*.yaml
streamlit run app.py                    #   (or launch it this way)
```

Ingest new PDFs into raw markdown:

```powershell
.\.venv\Scripts\python ingest_manual.py path\to\manual.pdf [--ocr]
```

## Layout

| Path | Role |
| :--- | :--- |
| `server.py` | FastMCP server exposing `get_studio_overview` and `get_device_profile(device_id)` |
| `schema.py` | Pydantic `DeviceDefinition` + the option lists that drive validation and the GUI |
| `device.schema.json` | **Generated** from `schema.py` — never hand-edit (`python schema.py`) |
| `app.py` | Streamlit hardware-YAML builder |
| `ingest_manual.py` | Docling PDF → markdown pipeline (GPU by default, `--ocr` to force OCR) |
| `manuals/raw/*.md` | Raw Docling transcripts — **read-only source of truth** |
| `manuals/<device_id>.md` | Normalized manuals in the fixed 7-section format |
| `manuals/_template.md` | The 7-section format contract |
| `devices/<device_id>.yaml` | Validated hardware profiles |
| `devices/_example.yaml` | Formatting reference — **not** physical gear |
| `PROJECT_STATE.md` | Session handoff: what's done, what's next, open questions |
| `studio-state.yaml` | Current physical wiring of the studio |

## Workflow 1 — normalize a manual

`manuals/raw/<file>.md` → `manuals/<device_id>.md`, always into these seven headings:

1. Architecture & Signal Flow
2. Physical I/O & Electrical Specs
3. Sync, Clock & MIDI Routing Rules
4. MIDI CC & NRPN Reference Table
5. MIDI Implementation Matrix
6. Global Settings & Key Button Combos
7. Complete Manual Reference

**Every CC/NRPN row and implementation-matrix row must survive verbatim.** Docling splits big tables into fragments and injects artefacts (`<!-- image -->`, mojibake, broken separators) — merge the fragments, strip the artefacts, drop TOC/legal/index boilerplate.

## Workflow 2 — onboard a device

`manuals/<device_id>.md` → `devices/<device_id>.yaml`:

1. Read the normalized manual's §1–§6.
2. Follow `devices/_example.yaml`; line 1 must be `# yaml-language-server: $schema=../device.schema.json`.
3. **Ask 3–5 targeted questions** about physical quirks, connector specifics and global settings before writing.
4. Validate:

```powershell
.\.venv\Scripts\python -c "import yaml; from schema import DeviceDefinition; DeviceDefinition.model_validate(yaml.safe_load(open('devices/<device_id>.yaml', encoding='utf-8'))); print('VALID')"
```

## Schema highlights

- **Ports** carry `id`, `label`, `dir`, `signal`, `connector`, optional `level` and `notes` — the unique `id` is what makes graph tracing deterministic.
- **`power`** (`PowerSpec`) captures the supply: source, DC voltage/current, polarity, barrel size, mains voltage, included PSU, battery, USB bus power, consumption. A barrel or IEC **connector present ⇒ a matching `signal: power` port present**.
- **Signal levels** include `+6dBu`, `+9.5dBu`, `+10dBu`, `+15dBu`, `+17dBu`, `cv_0_5v` alongside the usual `+4dBu` / `-10dBV` / `hi_z` / `mic` / `eurorack_10vpp` / `midi_current_loop` / `digital`.
- **TRS MIDI type is explicit**: `trs_3_5_midi_a` vs `trs_3_5_midi_b`, plus plain `trs_3_5` for switchable/auto-detecting jacks (noted in the port).
- **`midi_thru_mode`**: `hardware_thru_jack`, `configurable_soft_thru`, `switchable_out_thru`, `merged_out`, `none` — "a menu setting masquerading as a thru jack" is a real loop hazard, so it gets its own value.
- **`control_surface`** records the ergonomics: paradigm, display, tactile inputs, what is hands-on vs menu-buried. `display` may be `null` when the panel has a screen whose type the manual never states — `null` means "undocumented", `none` means "no display".
- **Class vs. instance:** `devices/<device_id>.yaml` is the **class** — fixed I/O, capabilities, and `configurable_settings` (each with `kind: enum|bool|int`, `options` or `minimum`/`maximum`, and the factory `default`). The **instance** values for a specific unit belong in `studio_state.yaml` as `overrides`. Never write an active menu state ("currently set to…") into a device file; validators enforce that a `default` lies inside its `options`/range and that setting `id`s are unique.

If a spec can't be expressed by the schema, **extend the schema** (lists *and* mirrored `Literal`s, then regenerate) rather than writing something untrue.

## Ground rules

- **Never guess.** No invented CC numbers, connector types, TRS A/B or signal levels. Missing detail → omit the field and say "not stated in manual".
- Files starting with `_` are templates, never physical gear.
- `manuals/raw/` is read-only; ignore it for studio queries.
- Loop safety matters: every profile flags feedback loops, double-clocking, sample-rate mismatches and TRS-MIDI polarity traps.
- Power/level/connector facts are recorded per jack, because "which cable goes where" is the question this repo exists to answer.

## Status

- **Normalized manuals: 6** — Doepfer Drehbank, Elektron Model:Cycles, Elektron Model:Samples, ZOOM L6max, Clavia Nord Modular, Elektron Octatrack MKII.
- **Device profiles: 5** — `devices/doepfer_drehbank.yaml`, `devices/elektron_model_cycles.yaml`, `devices/elektron_model_samples.yaml`, `devices/zoom_l6max.yaml`, `devices/clavia_nord_modular.yaml` (rack version).
- **Next:** none by default. The **Elektron Octatrack MKII** profile is deferred by owner decision — the profile approach and schema get reviewed first, so §6d stays untouched until then. Analysis for it is already prepared in `PROJECT_STATE.md` §6d.
