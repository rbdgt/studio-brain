# Studio-Brain — Project State & Handoff

_Last updated: 2026-11-16. Session scope: manual normalization (all 6 devices) + schema extension + Drehbank device profile._

Read this file first, then `.clinerules`. Anything marked **DONE** should not be redone; anything marked **PENDING** is tomorrow's work.

## 1. What this repo is

| Path | Role |
| :--- | :--- |
| `server.py` | FastMCP server `studio-brain` exposing `get_studio_overview` and `get_device_profile(device_id)` |
| `schema.py` | Pydantic `DeviceDefinition` + the option lists that drive both validation and the Streamlit dropdowns |
| `device.schema.json` | **Generated** from `schema.py` (`python schema.py`) — never hand-edit |
| `app.py` | Streamlit "Hardware YAML Builder" that writes `devices/*.yaml` |
| `manuals/raw/*.md` | Docling transcripts of the PDFs — **read-only, never edit** |
| `manuals/<device_id>.md` | Normalized 7-section manuals (see `manuals/_template.md`) |
| `devices/<device_id>.yaml` | Hardware profiles validated against `DeviceDefinition` |
| `devices/_example.yaml` | Formatting reference, **not** real gear |
| `studio-state.yaml` | Intentionally empty placeholder (see issue 3 in §7) |

The two workflows are: **manuals/raw → manuals/\<id\>.md** (normalize), then **manuals/\<id\>.md → devices/\<id\>.yaml** (onboard).

## 2. Golden rules (from `.clinerules`, plus decisions confirmed by the owner)

1. **Never invent** CC numbers, connector types, TRS MIDI Type A/B, or signal levels. If the manual/owner doesn't state it, omit the field and say "not stated in manual" in `notes`.
2. Manuals are normalized into **exactly 7 fixed headings**; every CC/NRPN row and implementation-matrix row must survive verbatim.
3. Device YAMLs: line 1 is `# yaml-language-server: $schema=../device.schema.json`; conform to `schema.py`; mirror `devices/_example.yaml`.
4. **Ask 3–5 device-specific questions** (physical quirks, connectors, global settings) before writing each YAML.
5. Files starting with `_` are templates, never physical gear.
6. Ignore `manuals/raw/` for studio queries — except when normalizing.

## 3. Schema state — CHANGED THIS SESSION, do not revert

`schema.py` option lists and their mirrored `Literal`s were extended so real-world specs stop being misrepresented:

| List | Added |
| :--- | :--- |
| `CATEGORIES` | `midi_controller` |
| `SIGNAL_TYPES` | `power` |
| `CONNECTOR_TYPES` | `barrel_dc`, `iec_c14` |
| `SIGNAL_LEVELS` | `+6dBu`, `+9.5dBu`, `+10dBu`, `+15dBu`, `+17dBu`, `cv_0_5v` |
| `MIDI_THRU_MODES` | `switchable_out_thru` (now `hardware_thru_jack`, `configurable_soft_thru`, `switchable_out_thru`, `merged_out`, `none`) |

New model **`PowerSpec`** + optional **`DeviceDefinition.power`**, positioned after `internal_routing`:

```yaml
power:
  source: external_adapter | internal_psu | usb_bus | batteries | multiple   # required inside the block
  dc_voltage_v: 9            # float
  dc_current_ma: 250         # int
  polarity: center_positive | center_negative
  barrel_size_mm: "5.5 x 2.5"
  mains_voltage: "230 V AC"
  included_psu: "Elektron PSU-3c (12 V DC / 2 A)"
  battery: "4 x AA (alkaline / lithium / NiMH)"
  usb_bus_power: true
  consumption_w: "7 W typical"
  notes: "..."
```

Rules of use:
- **A barrel or IEC connector present ⇒ a matching port present** (`signal: power`), plus the `power` block for the electrical spec.
- **Power that arrives over USB-C carries no extra port** — the USB port already covers it; describe it in `power` (`source: multiple`, `usb_bus_power: true`).
- Removable media (microSD, CompactFlash) has **no connector enum** and is therefore described in `quirks_and_gotchas`, not faked as a port.

After any `schema.py` edit: `& '.venv\Scripts\python.exe' schema.py` (or the app's "Regenerate device.schema.json" button), then confirm the new tokens appear in `device.schema.json`.

## 4. DONE — manual normalization (all six)

| Normalized file | Lines | Source (raw) | MIDI payload preserved |
| :--- | ---: | :--- | :--- |
| `manuals/doepfer_drehbank.md` | 337 | `drehbank_man.md` | 42-row CC key, 64+64 ROM-preset slot maps, init defaults, 128-message SysEx rule |
| `manuals/elektron_model_cycles.md` | 418 | `Model-Cycles-User-Manual_ENG_OS1.13_241030.md` | 30 CC rows (Depth MSB 109 / LSB 110) |
| `manuals/elektron_model_samples.md` | 404 | `Model-Samples-User-Manual_ENG_OS1.13_241030.md` | 29 CC rows (same LSB detail) |
| `manuals/zoom_l6max.md` | 279 | `E_L6max.md` | Full implementation chart, 3 USB MIDI port roles, Type-A TRS, CC#-mapping parameter list |
| `manuals/clavia_nord_modular.md` | 411 | `Nord Modular English User Manual v3.0 Edition 3.0.md` | Printed chart verbatim, CC assignment rules (0–120; #32/#64 excluded), module index |
| `manuals/elektron_octatrack_mk2.md` | 521 | `Octatrack-MKII-User-Manual_ENG_OS1.40A_210414.md` | C.7 = 64 rows, C.8 = 51 rows, C.1–C.6 note maps |

Already validated: CC set-diffs against the raw tables (Octatrack 64/64 and 51/51, zero missing; Elektron LSBs confirmed), 7 headings each, front matter parses, zero Docling artefacts, `manuals/raw/` untouched.

## 5. DONE — device profiles

### `devices/doepfer_drehbank.yaml` — **VALID**

Owner answers that shaped it: 2nd series (113-byte strings) · all 8 external jacks fitted in the factory 4 CV + 4 foot-controller split · merge enabled, feeds hardware only · custom preset in use (hence `key_parameters: []`) · 9 V DC **centre positive**.

Shape: 11 ports (`midi_in`, `midi_out_thru_merge`, `ext_input_1..8`, `dc_in`), `power` block, `capabilities` (no polyphony, 1 part), `control_surface` (knob_per_function / led_segments), `midi_and_sync` (`merged_out`, no clock, no PC), 13 quirks, `economics` (`discontinued_used_only`).

## 6. PENDING — five device profiles, with the questions to ask

Analysis below is already done — do **not** redo it. Ask the owner the listed questions, then write and validate.

### 6a. `elektron_model_cycles.yaml` / `elektron_model_samples.yaml`
Ports: `usb` (bidir/usb_data/`usb_b`, `digital`) · `midi_in` (`trs_3_5`; note: auto-detects Type A **and** B) · `midi_out_thru` (`trs_3_5`, `midi_current_loop`; note: OUT POL STD=Type A / INV=Type B, and OUT/THRU is a mode) · `main_out_l/r` (`trs_1_4`, `+10dBu`) · `headphones` (`trs_1_4`, `+6dBu`) · `dc_in` (`barrel_dc`, 3.5 × 1.35 mm, centre positive).
`power`: external_adapter, 5 V, 1000 mA, center_positive, barrel "3.5 x 1.35", included PSU-4/b, "2-4 W".
`capabilities`: polyphony 6, multitimbral_parts 6. `midi_and_sync`: channels 1-16, clock rx+tx, `switchable_out_thru`, PC rx true, `key_parameters` = **all 30 (Cycles) / 29 (Samples)** CCs.
Questions: **(1)** `OUT POL` = STD or INV, and which adapter cable? **(2)** `OUT/THRU` wired as OUT or THRU? **(3)** `INP FROM`/`OUT TO` = MID/USB or `M+U`? **(4)** `RCV NOTE`/`RCV CC`/`ENCS` (INT or I+E) settings you rely on? **(5)** Driven from the AUTO channel or per-track channels?

### 6b. `zoom_l6max.yaml`
Ports: `input_1..4` (`combo_xlr_trs`, `mic`; note +48 V phantom / Hi-Z / max XLR +4 dBu, TRS +24 dBu) · `input_5..8` (`ts_1_4`; max +4 dBu at PAD 0 dB, +24 dBu at −20 dB) · `aux_send_1/2` (`trs_1_4`, `+9.5dBu`) · `master_out_l/r` (`trs_1_4`, `+15dBu`) · `monitor_out` + `sub_out` (`trs_1_4`, **level omitted** — spec is 50 mW + 50 mW @ 63 Ω) · `midi_in`/`midi_out` (**`trs_3_5_midi_a`**, stated explicitly) · `usb` (`usb_c`, `digital`).
`power`: multiple, 5 V, 1000 mA, AD-17, battery 4 × AA, usb_bus_power true, "5 W maximum" — **no barrel port**.
`midi_and_sync`: clock rx only, `switchable_out_thru`, PC rx true (chart says 0–2 → SCENE A–D; flagged inconsistent), `key_parameters: []` (all CCs user-assigned).
Questions: **(1)** Which CC numbers have you mapped? **(2)** `Mixer Control via MIDI` on or off? **(3)** `MIDI Clock Source` = Auto / MIDI IN / USB MIDI? **(4)** Phantom power in use, and are inputs 5–8 stereo pairs or split mono? **(5)** `MIDI Out Mode` = Out or Thru as wired?

### 6c. `clavia_nord_modular.yaml`
Ports: `midi_in`/`midi_out` (`din_5`, `midi_current_loop`) · `pc_in`/`pc_out` (`din_5`, editor link; both must be connected) · `out_1..4` (**connector + level unknown → ask**) · `input_l/r` (same) · `headphones` (same) · `sustain_pedal` (`gate`) · `control_pedal` (`cv`).
`power`: internal_psu, mains voltage **not stated in manual**, plus an `iec_c14` port if the owner agrees.
`capabilities`: polyphony up to 32 per patch (load dependent), multitimbral_parts 4 (slots A–D). `midi_and_sync`: clock rx + tx, `none` thru, PC rx true, `key_parameters: []` (any parameter assignable to CC 0–120).
Questions: **(1)** Keyboard version or rack version? **(2)** Jack size/type and nominal level for OUT 1–4 and INPUT L/R (absent from the transcribed manual)? **(3)** Which pedals are connected? **(4)** Editor via PC IN/OUT only, or also MIDI IN/OUT? **(5)** Global Sync / master tune values you rely on?

### 6d. `elektron_octatrack_mk2.yaml`
Ports: `midi_in`/`midi_out`/`midi_thru` (`din_5`, `midi_current_loop`) · `input_ab` + `input_cd` (`trs_1_4`, `+17dBu`) · `main_out_l/r` (`trs_1_4`, `+17dBu`) · `cue_out_l/r` (`trs_1_4`) · `headphones` (`trs_1_4`, `+17dBu`) · `usb` (`usb_b`, `digital`) · `dc_in` (`barrel_dc`, 5.5 × 2.5 mm, 12 V/2 A, centre positive).
`power`: external_adapter, 12 V, 2000 mA, center_positive, PSU-3c, "7 W typical".
`capabilities`: multitimbral_parts 8 (plus 8 MIDI tracks — state that in `architecture_summary`), polyphony omitted. `midi_and_sync`: `hardware_thru_jack`, clock rx + tx, **`program_change_rx: false` + quirk** (manual documents `PROG CH SEND` only), `key_parameters` = C.7 fixed rows (7, 8, 48, 49–56, 57–61, 112–127).
Questions: **(1)** Which channels are assigned to audio tracks vs MIDI tracks (the blocking rule makes overlap a real fault)? **(2)** `CC DIRECT CONNECT` on or off? **(3)** Turbo with other Elektron gear? **(4)** Any track with `TRIG CHANNEL` = `OFF`? **(5)** Is CUE OUT used for separate monitoring?

## 7. Known issues / TODOs

1. **`app.py` cannot round-trip `power`.** It rebuilds the payload from its own form fields, so opening a device in the Streamlit builder and saving would silently drop the `power` block (and any extra field). Until a "Power" expander is added, treat the YAML files as the source of truth and edit them directly. **TODO.**
2. **Filename mismatch:** `server.py` and `.clinerules` read/write `studio_state.yaml`, but the repo contains `studio-state.yaml` (hyphen, 0 bytes). Rename the file (or fix the constant) or the state sync in rule 6 will never persist. **TODO.**
3. **`pdfs_to_process/` (≈18 MB of PDFs) is not git-ignored** — only `/.venv` and `/manuals_to_process` are. Decide whether the source PDFs belong in git before pushing. **TODO (owner decision).**
4. Zoom's MIDI chart claims program-change range 0–2 while four scenes exist; recorded as "PC rx true" with the inconsistency flagged in the YAML quirks. Revisit if the unit is ever driven by PC.
5. Octatrack `program_change_rx` is set `false` because the manual only documents `PROG CH SEND`. If real-world PC-receive is confirmed, flip it and add a quirk.
6. Nord Modular jack types/levels are unverified (manual text carries only rear-panel image references). Do not guess them.

## 8. Validation (run after every device YAML)

```powershell
cd i:\Programming\studio-brain
& '.venv\Scripts\python' -c "import yaml; from schema import DeviceDefinition; DeviceDefinition.model_validate(yaml.safe_load(open('devices/<device_id>.yaml', encoding='utf-8'))); print('VALID')"
```

Extra checks worth running (they caught real defects in this project):

```powershell
# unique port ids, manual_ref resolves, section order
& '.venv\Scripts\python' -c "import yaml,os; d=yaml.safe_load(open('devices/<id>.yaml',encoding='utf-8')); ids=[p['id'] for p in d['ports']]; print(len(ids), len(set(ids)), os.path.exists(d['identity']['manual_ref']), list(d))"
```

Schema change discipline: edit `schema.py` lists **and** the mirrored `Literal`s, then regenerate `device.schema.json`, then re-validate every existing device YAML (a narrowed enum can invalidate old files).

## 9. How to continue tomorrow (ready-made prompt)

> Read `PROJECT_STATE.md` and `.clinerules`. Continue step 2: onboard the next device (`elektron_model_cycles` then `elektron_model_samples`) from its normalized manual in `manuals/`, following the conventions in `PROJECT_STATE.md` §3 and the analysis in §6a. Ask me the five listed questions first, then write `devices/<device_id>.yaml` and validate it with the command in §8.

Swap `<device_id>` for `zoom_l6max`, `clavia_nord_modular` or `elektron_octatrack_mk2` (and the matching section 6b/6c/6d) to work on those instead.



