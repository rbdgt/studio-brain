# Studio-Brain — Project State & Handoff

_Last updated: 2026-11-17. Session scope: the 3-layer architecture is live (classes -> inventory -> setups), `validation.py` and 7 MCP tools verified, all five device classes migrated to `configurable_settings` + `parts`, and the Octatrack deliberately deferred. Later the same day: the `parts:` applicability filter landed, the L6max per-channel switches are modelled on `mixer_channel` lanes, `builder.py` fixed the `app.py` round-trip, the Nord Modular's `Global Sync` + velocity pair are modelled with a new `less_than` constraint, and `tests/` grew to 78 tests._

Read this file first, then `.clinerules`. Anything marked **DONE** should not be redone; anything marked **PENDING** is tomorrow's work.

## 1. What this repo is

| Path | Role |
| :--- | :--- |
| `server.py` | MCP server (`MCPServer`, mcp 2.x) exposing 8 read-only tools: overview, inventory, device class, list/get setup, effective settings, validation, build sheet |
| `schema.py` | Pydantic `DeviceDefinition` + the option lists that drive both validation and the Streamlit dropdowns |
| `schemas/*.schema.json` | **Generated** from `schema.py` — never hand-edit. `device`, `inventory` and `setup`; every YAML points at one on line 1 |
| `validation.py` | Cross-layer validator (`--setup`, `--all`, `--strict`, `--allow-new-gear`, `--json`) |
| `ARCHITECTURE.md` | The binding 3-layer contract (class -> inventory -> setups) |
| `ROADMAP.md` | Intent and sequence for phases 1-6 — live status stays in this file |
| `docs/mcp-cline-settings.json` | Template for the machine-local Cline MCP entry |
| `docs/runbook-sample.html` | Hand-built sample of the printable build sheet (format reference for roadmap phase 2) |
| `docs/GENERATION.md` | Every generator command (schemas, manuals, classes, rigs, build sheets, MCP) |
| `docs/runbook-sample.generated.md` / `.html` | Generator output for the sample rig; a test fails if it drifts |
| `app.py` | Streamlit "Hardware YAML Builder" that writes `devices/*.yaml` |
| `builder.py` | Pure merge/render layer behind `app.py`: overlays the form on the loaded file, preserves blocks the form cannot edit (`power`, `parts`, `part_settings`, `configurable_settings`, `channel_model`) |
| `runbook.py` | Build-sheet generator (roadmap phase 2): cable BOM, clock-first steps, setting cards with provenance, channel plan, troubleshooting - Markdown + A4 HTML |
| `tests/` | Stdlib `unittest` regression suite (97 tests): part filters, setting relations, builder round-trip, runbook, one test per validator finding, schema freshness + links |
| `manuals/raw/*.md` | Docling transcripts of the PDFs — **read-only, never edit** |
| `manuals/<device_id>.md` | Normalized 7-section manuals (see `manuals/_template.md`) |
| `devices/<device_id>.yaml` | **Layer 1** device classes: ports, power, CC map, `configurable_settings`, `parts` |
| `devices/_example.yaml` | Schema-valid class template (a test enforces it), **not** real gear |
| `inventory.yaml` | Layer 2: the units that exist (`owned`, availability, `active_setup`) |
| `setups/<setup_id>.yaml` | Layer 3: one rig — participants' settings + connections |
| `setups/_example_desk.yaml` | Sample rig behind the generated build-sheet example (template, never the studio) |

Data flows one way: `manuals/raw` -> normalized manual -> `devices/<id>.yaml` (class) -> `inventory.yaml` (unit) -> `setups/<id>.yaml` (rig). See `ARCHITECTURE.md`.

## 2. Golden rules (from `.clinerules`, plus decisions confirmed by the owner)

1. **Never invent** CC numbers, connector types, TRS MIDI Type A/B, or signal levels. If the manual/owner doesn't state it, omit the field and say "not stated in manual" in `notes`.
2. Manuals are normalized into **exactly 7 fixed headings**; every CC/NRPN row and implementation-matrix row must survive verbatim.
3. Device YAMLs: line 1 is `# yaml-language-server: $schema=../schemas/device.schema.json`; conform to `schema.py`; mirror `devices/_example.yaml` (rewritten 2026-11-17 as a valid template — it is schema-checked by `tests/test_device_classes.py`).
4. **Ask 3–5 device-specific questions** (immutable physical quirks or missing manual specs) before writing each YAML — never how a menu option is currently set.
5. Files starting with `_` are templates, never physical gear.
6. Ignore `manuals/raw/` for studio queries — except when normalizing.
7. **A profile describes the appliance, not the rig.** Device files declare option sets and documented defaults only; active menu values belong to `setups/<setup_id>.yaml`. Ownership and existence belong to `inventory.yaml`. See `ARCHITECTURE.md`.

## 3. Schema state — CHANGED THIS SESSION, do not revert

`schema.py` option lists and their mirrored `Literal`s were extended so real-world specs stop being misrepresented:

| List | Added |
| :--- | :--- |
| `CATEGORIES` | `midi_controller` |
| `SIGNAL_TYPES` | `power` |
| `CONNECTOR_TYPES` | `barrel_dc`, `iec_c14` |
| `SIGNAL_LEVELS` | `+6dBu`, `+9.5dBu`, `+10dBu`, `+15dBu`, `+17dBu`, `cv_0_5v` |
| `MIDI_THRU_MODES` | `switchable_out_thru` (now `hardware_thru_jack`, `configurable_soft_thru`, `switchable_out_thru`, `merged_out`, `none`) |

**Also changed 2026-11-17 (do not revert):** `ControlSurface.display` is now `Optional[Literal[...]] = None`. `null` means *the panel has a display but the manual never states its type* (first needed by the ZOOM L6max, which documents brightness/power-saving settings but no panel type). Never write `"none"` for that case — `"none"` now strictly means "no display". `schemas/device.schema.json` was regenerated and all five device classes re-validated.

**Also changed 2026-11-17 (3) — paired ranges:** `ConfigurableSetting.less_than` points at another `kind: int` setting that this value must stay **strictly below**. It exists because the Nord Modular's `MIDI VEL SCALE` is a min/max *pair* whose order the device enforces. The schema rejects an unknown target, a non-`int` pair, ranges that admit no legal combination and documented defaults that violate the order; the validator reports a rig whose two resolved values cross as **`SETTING_RELATION_INVALID`** and stays silent while only one half is set (the other is floating).

**Also changed 2026-11-17 — class vs instance (owner decision):** `devices/<device_id>.yaml` is the **class** ("what can this model do, and what are the factory defaults"); `setups/<setup_id>.yaml` holds the **per-rig configuration** ("this unit, with the values chosen for this rig") and `inventory.yaml` holds the **units** (existence + ownership). Never record an active studio menu state in a device YAML. The mechanism is the new `ConfigurableSetting` model and the `DeviceDefinition.configurable_settings` list:

```yaml
configurable_settings:
  - id: "out_thru"                  # unique within the device
    menu_path: "CONFIG > MIDI > PORTS"
    kind: enum | bool | int | channel   # default enum
    options: ["OUT", "THRU"]        # required for enum
    minimum: 1                      # required for int
    maximum: 16
    step: 1
    unit: "channel"
    less_than: "other_id"           # optional: kind=int pairs, this value < that setting
    default: "OUT"                  # must be inside options / range
    affects: ["midi_out_thru"]      # what it changes in a setup
    source: manual | owner | unverified
    notes: "..."
```

Enforced by validators (all verified with positive + negative cases): `enum` needs `options` and `default ∈ options`; `int` needs `minimum`/`maximum` and `default` inside that range; `bool` default is `on`/`off`; and **ids must be unique** within one device. `source` keeps rule 2 honest — "owner" and "unverified" are visibly different from "manual".

**Boundary contract — capability vs. configuration (decided 2026-11-17, do not blur):**

| Layer | Question it answers | Cycles example |
| :--- | :--- | :--- |
| `midi_and_sync` | What does the unit implement **at all**? | `clock_rx: true`, `clock_tx: true`, `midi_thru_mode: switchable_out_thru`, `program_change_rx: true` |
| `configurable_settings` | Which **switches** exist inside that envelope? | `out_thru` OUT/THRU · `out_pol` STD/INV · `inp_from` OFF/MID/USB/M+U |
| instance `overrides` | What is **this unit** set to? | `out_thru: OUT` |

Rules:
- A `midi_and_sync` flag is a **capability**, never a state. `program_change_rx: true` means "implements program-change reception", **not** "PC reception is switched on".
- Every menu that changes routing, clock, channel or send behaviour gets a `configurable_settings` entry carrying its **options**. `default` stays `null` when the manual does not state it — never invent a factory default (the Elektron manuals state the option sets but not the defaults).
- `source` describes where the **option set** came from; put "factory default not stated in the manual" in `notes`.
- If a capability does not exist at all (e.g. no thru jack), do **not** add a setting for it.
- `key_parameters` stays the **fixed** CC map only; a unit whose CCs are user-assignable (Drehbank, L6max, Nord Modular) keeps `[]` and records the assignability rule in `midi_and_sync`/quirks.

**Models added 2026-11-17 for the 3 layers:** `Part` (`id`, `label`, `kind`), `PartSetting` (per-part schema incl. `kind: channel`, `off_allowed`, `auto_allowed`, per-part `defaults`), `InventoryUnit`/`Inventory` (`unit_id`, `device_id`, `owned`, `availability`, `active_setup`), `GlobalClock`, `SetupParticipant` (dotted `settings`), `SetupConnection` (`from`/`to` aliases, `signal`, `cable`, `channel_map`), `SetupConfiguration` (`setup_id`, `mode`, `require_owned`, `timebase`). `DeviceDefinition` gained `channel_model`, `parts`, `part_settings`. `python schema.py` now writes **all three** schemas into `schemas/`: `device.schema.json`, `inventory.schema.json`, `setup.schema.json`.

Status 2026-11-17: the migration is **done** (§7.9) — no class file contains instance wording, and the capability/configuration boundary is settled (table above). What remains is tooling: `app.py` still drops `power`, a null `display` and `configurable_settings` on save (§7.1, §7.10).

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

After any `schema.py` edit: `python schema.py`, then confirm the new tokens appear in `schemas/device.schema.json`.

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

Shape: 11 ports (`midi_in`, `midi_out_thru_merge`, `ext_input_1..8`, `dc_in`), `power` block, `capabilities` (no polyphony, 1 part), `control_surface` (knob_per_function / led_segments), `midi_and_sync` (`merged_out`, no clock, no PC), **`configurable_settings`: 3** editor-side thrus (`event_thru`, `realtime_thru`, `sysex_thru`), 13 quirks, `economics` (`discontinued_used_only`).

### `devices/elektron_model_cycles.yaml` — **VALID** (2026-11-17)

Shape: 7 ports (`usb`, `midi_in`, `midi_out_thru`, `main_out_l/r`, `headphones`, `dc_in`), `power` (external_adapter, 5 V / 1 A, 3.5 × 1.35 mm centre positive, PSU-4/b), `capabilities` (polyphony 6, 6 parts), `control_surface` (encoder_and_screen / small_monochrome_lcd), `midi_and_sync` (`switchable_out_thru`, clock rx+tx, PC rx, all 30 CCs), **`configurable_settings`: 14** (SYNC x4, PORTS x4, FILTER x3, plus `auto_channel`, `pch_in_channel`, `pch_out_channel`), **7 parts** (`t1..t6` + `fx`) with per-part `in_channel` / `out_channel` (track defaults 1-6), `channel_model: auto_plus_per_part`, 18 quirks.

Notable facts encoded: no internal MIDI merger; the OUT/THRU jack is a mode; MIDI IN is polarity-agnostic while OUT POL is a setting; `Depth` is the only CC with an LSB (109 / 110); per-machine macro mappings for Kick/Snare/Metal/Perc/Tone exist only as graphics and are therefore not recorded.

### `devices/elektron_model_samples.yaml` — **VALID** (2026-11-17)

Same port/power/`midi_and_sync` shape as the Cycles (PSU-4 rather than PSU-4/b), `capabilities` polyphony 6 / 6 parts, `control_surface` adds `control_all` and the WAVE/LOOP/REVERSE buttons, **`configurable_settings`: the same 14**, the same **7 parts** and `channel_model` (menu labels `RCV NOTE ON` / `RCV CC ON`), 21 quirks.

Notable facts encoded: sample identity is a content hash (rename/move safe, delete is global); 1 GB +Drive, 64 MB project RAM cap, 576 sample slots; power-off **must** use MAIN VOLUME or unsaved edits are lost; SDS/Extended SDS receive with handshake, playback stopping during transfer; when several tracks share a channel the lowest-numbered track wins.

### `devices/zoom_l6max.yaml` — **VALID** (2026-11-17)

Shape: **17 ports** — `input_1..4` (`combo_xlr_trs`), `input_5..8` (`ts_1_4`), `aux_send_1/2` (+9.5 dBu), `master_out_l/r` (+15 dBu), `monitor_out`, `sub_out`, `midi_in`/`midi_out` (**`trs_3_5_midi_a`** — manual explicitly names Type-A adapters), `usb` (`usb_c`). `power`: **multiple** — 5 V / 1 A AD-17, 4 × AA, USB bus power, 5 W max, **no barrel port** (the DC inlet is the USB/DC connector). `capabilities`: `multitimbral_parts: 0` (not a sound generator). `control_surface`: `encoder_and_screen` with **`display` omitted/null** (type never stated in the manual). `midi_and_sync`: clock **rx only**, `switchable_out_thru`, PC rx true, `key_parameters: []` (no factory CC map), **`configurable_settings`: 5** (mixer control via MIDI, out mode, channel 1–16, clock source, clock sync), plus **8 `mixer_channel` parts** (`ch1..ch8`) and **6 lane switches** (`phantom`, `pad_minus_20`, `hi_z`, `mono`, `usb_1_2_source`, `usb_3_4_source`) in `part_settings`, each carrying a `parts:` applicability filter and **no factory default**. 21 quirks.

Owner answers recorded for later setup overrides (deliberately **not** embedded in the class; the per-channel switches are now modelled as lane settings, so a rig records them as e.g. `ch1.phantom: "on"`, `ch5.mono: "on"`): nothing mapped to CC · Mixer Control via MIDI = Off · MIDI Clock Source = Auto · phantom off, inputs 5–8 mono, 7/8 analog · MIDI Out Mode = Out.

Deliberate omissions (do not "fix"): no `level` on inputs 1–8 or MONITOR/SUB OUT — the manual quotes **max input** (+4/+24 dBu, connector-dependent) and **output power** (50 mW + 50 mW @ 63 Ω), not a nominal level. microSD is described in quirks, not as a port (no connector enum).

### `devices/clavia_nord_modular.yaml` — **VALID** (2026-11-17)

Scope: the **rack version only** (owner has a keyboard version too — separate device, not covered).

Shape: 13 ports — `pc_in`/`pc_out` + `midi_in`/`midi_out` (`din_5`, `midi_current_loop`), `sustain_pedal` (gate) + `control_pedal` (cv) (`ts_1_4`), `out_1..4` + `input_l/r` (`ts_1_4`), `headphones` (`trs_1_4`). `power`: **internal_psu**, `mains_voltage: "230 V AC"` (**owner-confirmed supply, not a manual figure** — the manual states no voltage), and **no power port at all** — the mains lead is hardwired with a two-prong plug, so there is no IEC/barrel inlet to record. `capabilities`: polyphony 32, 4 parts (slots A–D). `control_surface`: `hybrid_knob_and_shift`, **`display` null**, no keys (rack). `midi_and_sync`: clock **rx + tx**, thru `none`, PC rx true, `key_parameters: []`, **`configurable_settings`: 12** (adds `global_sync` 1-32 quarter notes and the owner-confirmed `vel_scale_min`/`vel_scale_max` pair, 0-127, `less_than` ordered) and **4 parts** (`slot_a..slot_d`) with a per-part `channel`. 22 quirks.

Owner-supplied facts that the manual does not contain: all audio/pedal jacks are **1/4" TS** (headphones 1/4" stereo TRS), **line level** with no dBu/dBV figure, mains cable **hardwired** (not IEC). No pedals and no MIDI/PC cabling connected — the profile describes the machine, not the wiring.

Deliberate omissions: no `level` on any audio port (the manual gives no dBu figure), no `iec_c14` port (no inlet exists), and no keyboard/OCT SHIFT in the control surface (rack unit).

## 6. PENDING — Octatrack only, and it is DEFERRED

**Owner decision 2026-11-17:** the Octatrack profile is on hold. The Octatrack is the most complex unit in the studio, and the owner wants the **profile approach and schema revisited first**, so that a large YAML does not have to be rewritten after the model changes. Do not start §6d without an explicit go-ahead.

Analysis below is already done — do **not** redo it. Ask the owner the listed questions, then write and validate.

### 6a. DONE — `elektron_model_cycles.yaml` + `elektron_model_samples.yaml` (2026-11-17)

Both validate against `DeviceDefinition` (7 ports each, 0 duplicate IDs, `manual_ref` resolves). CC coverage was checked by set-diff against each manual's §4: Cycles **30/30**, Samples **29/29**, zero missing, zero extra; the `Depth` row keeps `cc: 109` + `lsb_cc: 110`.

Owner answers that shaped both files: `OUT POL` = **STD / Type A** · `OUT/THRU` = **OUT** · `INP FROM`/`OUT TO` = **MID/USB** (never `M+U`) · `RCV NOTE`/`RCV CC` enabled with `ENCS` = **INT** · channels assigned **per track** rather than via the AUTO channel.

**Update 2026-11-17:** those answers are **instance values**, not class content — the class files now declare the option sets only (`configurable_settings`, §3 boundary contract), and the choices above must be written as `overrides` once the instance schema exists. Do not re-embed them in `devices/*.yaml`.

### 6b. DONE — `zoom_l6max.yaml` (2026-11-17)

Built from §6b's prepared port list. Owner answers: no CC mappings (so `key_parameters: []`), `Mixer Control via MIDI` = Off, `MIDI Clock Source` = Auto, phantom off / 5–8 split mono / 7–8 analog, `MIDI Out Mode` = Out.

Two schema-driven decisions worth remembering:
- `ControlSurface.display` was made **optional** (see §3) because the manual documents brightness settings but never the panel type.
- `capabilities.multitimbral_parts` is **0**, not 1 — a mixer/recorder has no internal sound-generating parts; the summary states this explicitly.

Open question carried forward: the chart's **PC 0–2 → SCENE A–D** versus four physical scenes (§7.4). Encoded as a quirk, not guessed.

### 6c. DONE — `clavia_nord_modular.yaml` (2026-11-17)

Built from §6c's prepared port list. Owner answers: **rack version** (keyboard version exists but is a separate device), all audio and pedal jacks are **1/4" TS** (headphones 1/4" stereo), **line level** with no dBu/dBV figure, mains lead **hardwired with a two-prong plug** at **230 V AC** (owner-confirmed; the manual states no voltage — so no `iec_c14` port), **no pedals connected**, **no PC/MIDI cabling yet** — the profile describes the appliance.

Consequences worth remembering:
- The two schema constraints that nearly forced a change (`connector` is required; `level` is optional) were resolved by owner inspection, so **no schema escape hatch was needed**.
- `display` is `null` again (the manual never states the panel type) — the second device to use the relaxation added for the L6max.
- `capabilities.polyphony` is **32** (requested per patch, limited by Sound engine load), not a fixed voice count.

**RESOLVED 2026-11-17 (owner checked the unit) — both globals are now modelled, and they are NOT per-patch:**

- `global_sync` is `kind: int`, **1–32 quarter notes**, `menu_path: SYSTEM > SYNTH > GLOBAL SYNC`, `source: "owner"`, no default. It divides the 24 ppqn MIDI clock and emits pulses at the **Sync output of the MIDI Global module** (4 quarter notes = one pulse per 96 clock pulses), which is what resets sequencer modules and keeps patches in different slots aligned.
- `vel_scale_min` / `vel_scale_max` are `kind: int` **0–127**, both on `SYSTEM > SYNTH > MIDI VEL SCALE`, `source: "owner"`. The owner confirmed the device's own rule — the low value can never reach the high one (low ≤ high − 1) — so it is declared as `less_than: "vel_scale_max"` on the low setting instead of being left implicit; the validator enforces it per rig (§3).
- Different reason, same outcome: **per-patch** settings (velocity range, keyboard range, bend range 0–24, portamento, octave shift, patch Sync routing) stay out of scope *by contract* (ARCHITECTURE §11 — a setup is a rig, not content).

### 6d. `elektron_octatrack_mk2.yaml`
Ports: `midi_in`/`midi_out`/`midi_thru` (`din_5`, `midi_current_loop`) · `input_ab` + `input_cd` (`trs_1_4`, `+17dBu`) · `main_out_l/r` (`trs_1_4`, `+17dBu`) · `cue_out_l/r` (`trs_1_4`) · `headphones` (`trs_1_4`, `+17dBu`) · `usb` (`usb_b`, `digital`) · `dc_in` (`barrel_dc`, 5.5 × 2.5 mm, 12 V/2 A, centre positive).
`power`: external_adapter, 12 V, 2000 mA, center_positive, PSU-3c, "7 W typical".
`capabilities`: multitimbral_parts 8 (plus 8 MIDI tracks — state that in `architecture_summary`), polyphony omitted. `midi_and_sync`: `hardware_thru_jack`, clock rx + tx, **`program_change_rx: false` + quirk** (manual documents `PROG CH SEND` only), `key_parameters` = C.7 fixed rows (7, 8, 48, 49–56, 57–61, 112–127).
Questions: **(1)** Which channels are assigned to audio tracks vs MIDI tracks (the blocking rule makes overlap a real fault)? **(2)** `CC DIRECT CONNECT` on or off? **(3)** Turbo with other Elektron gear? **(4)** Any track with `TRIG CHANNEL` = `OFF`? **(5)** Is CUE OUT used for separate monitoring?

## 7. Known issues / TODOs

1. **FIXED 2026-11-17 — `app.py` now round-trips a device class.** Old failure mode: it rebuilt `payload` key by key from its widgets and `model_dump`ed that, so `power`, `parts`, `part_settings`, `configurable_settings`, `channel_model`, `schema_version` and extras were dropped on save; `multitimbral_parts` had `min_value=1`, which crashes on the L6max's documented `0`; and a null `display` was rewritten as `"none"`.
   The fix lives in **`builder.py`** (`build_device_document` + `render_device_yaml`, no Streamlit import): the form now *overlays* the loaded document, `None` means "not stated" (the key is removed rather than inherited), an empty list never adds noise, `midi_channels` is not invented, `multitimbral_parts` accepts 0, `display` has an explicit "(not stated)" option, and the preserved blocks are named and shown read-only in the UI. `tests/test_builder.py` proves the identity round-trip over every YAML in `devices/` plus display/section-removal behaviour.
   Remaining limitation: the form still cannot *edit* those blocks — it preserves and displays them. Editing them stays a YAML job.
2. **RESOLVED (2026-11-17):** the `studio_state.yaml` / `studio-state.yaml` mismatch is gone. The empty `studio-state.yaml` was deleted; state now lives in `inventory.yaml` (`active_setup` + `owned`) and `setups/<setup_id>.yaml`, and `server.py` / `.clinerules` were updated to match (Rule 0/1/6).
3. **RESOLVED (2026-11-17):** `.gitignore` already lists `/pdfs_to_process`, so the source PDFs are not tracked. Nothing left to decide.

4. Zoom's MIDI chart claims program-change range 0–2 while four scenes exist. Recorded as `program_change_rx: true` with the inconsistency flagged in `devices/zoom_l6max.yaml` (quirk #3). **Confirm on hardware** by sending PC 3 and watching the scene buttons; only then record the fourth scene's number.
5. Octatrack `program_change_rx` is set `false` because the manual only documents `PROG CH SEND`. If real-world PC-receive is confirmed, flip it and add a quirk.
6. **RESOLVED (2026-11-17):** Nord Modular jack types/levels are no longer unverified. The manual carries only rear-panel illustration references, but the owner inspected the unit: all audio and pedal jacks are **1/4" TS**, headphones 1/4" stereo TRS, **line level** with no dBu/dBV figure printed. The mains lead is **hardwired with a two-prong plug** (no IEC inlet). Recorded in the profile; nothing left to guess.
7. **Environment status (2026-11-17, updated).** `.venv` has been restored: Python 3.10.11 with PyYAML 6.0.3, pydantic 2.14.3, streamlit 1.65.0 and mcp 2.3.0. `app.py` should therefore run, and validation works from either interpreter. `server.py` runs on `mcp` 2.x (`mcp.server.mcpserver.MCPServer`) — `fastmcp` is no longer needed and is not installed. Still missing: **`docling`**, so `ingest_manual.py` cannot run. Install it when PDF ingestion is next needed.
8. **RESOLVED (2026-11-17):** §2 rule 7 was rewritten to match `.clinerules` Rule 0/4 — a device file declares options and documented defaults only, and active values belong to `setups/<setup_id>.yaml`.
9. **Migrate the five device YAMLs to `configurable_settings` — DONE (5 of 5).** Every class now carries its option sets (with `default: null` where the manual states none) and no instance wording.
   - Cycles / Samples: 14 settings each (SYNC / PORTS / FILTER + `auto_channel`, `pch_in_channel`, `pch_out_channel`) and **7 parts** (`t1..t6` + `fx`) with per-part `in_channel` / `out_channel`; the prose `midi_channels` field was retired in favour of `channel_model` + parts.
   - Zoom L6max: 5 globals — `mixer_control_via_midi`, `midi_out_mode`, `midi_channel` (int 1-16), `midi_clock_source`, `midi_clock_sync`.
   - Nord Modular: 9 globals plus `parts` slot_a..slot_d with a per-part `channel` (OFF represents the panel's `--`).
   - Drehbank: 3 editor-side thrus (`event_thru`, `realtime_thru`, `sysex_thru`), `menu_path: PC editor > Options`.

   **Closed 2026-11-17 (2): the applicability filter landed.** `PartSetting.parts` restricts a setting to declared lanes (empty = every part), the schema rejects filter ids that are not declared parts and `defaults` that point outside the filter, the validator raises **`SETTING_NOT_APPLICABLE`** for a value on a non-applicable lane, and the channel map now lists only `kind: channel` settings so boolean lane switches never masquerade as MIDI channels. Consequently the L6max models `ch1..ch8` as `mixer_channel` parts with `phantom`/`hi_z` (ch1-4), `pad_minus_20` (ch1-8), `mono` (ch5/6) and one USB source per USB lane (ch7 = USB 1/2, ch8 = USB 3/4); `channel_model` stays unset because the mixer has one global MIDI channel and no per-channel address. Cycles/Samples `in_channel` is filtered to `t1..t6`, so the `fx` lane can no longer be given a receive channel.

   No class-level gaps remain: the Nord `Global Sync` range (1-32 quarter notes) and the `MIDI VEL SCALE` pair were owner-confirmed and are now modelled, with the ordering rule expressed as `less_than` (see 6c and section 3).
10. **RESOLVED 2026-11-17:** `app.py` no longer drops `configurable_settings` / `parts` / `part_settings` — see §7 item 1 (the `builder.py` merge layer plus `tests/test_builder.py`).

11. **MCP config is machine-local (2026-11-17).** `docs/mcp-cline-settings.json` is only a **template**: the applied entry lives in Cline's user-profile `cline_mcp_settings.json` (paths in the README). A fresh clone starts with **no server attached**, and a stale entry fails silently — the process exits and no tools appear. The previous machine's entry also pointed at `i:\Programming\studio-brain` and at the removed `fastmcp` import, so it could not have worked even if copied. Verify by calling `get_studio_overview`; expected `active_setup: current_studio` with five owned units. **Verified 2026-11-17:** the owner attached the config and all seven tools answered live — `get_studio_overview`, `get_inventory`, `list_setups`, `get_setup`, `get_effective_settings`, `get_device_profile` (including the not-found path) and `validate_setup` (`ok: true`, zero errors/warnings). Since `parts` landed, the same rig now reports six `CHANNEL_SHARED` **info** lines (both Elektron units default to channels 1–6) and a populated channel map — sharing is never an error.

12. **FIXED 2026-11-17 - combo jacks demanded an adapter.** `connector_issue()` treated `combo_xlr_trs` like a plain XLR input, so a 1/4-inch TS/TRS cable into L6max INPUT 1-4 produced `CONNECTOR_ADAPTER_REQUIRED` / `XLR_ADAPTER_REQUIRED` warnings. A combo jack accepts XLR and 1/4-inch plugs directly, so that pair now yields no finding; two tests pin it. Found while hand-building `docs/runbook-sample.html`.

13. **DONE 2026-11-17 - build sheet (roadmap phase 2).** `runbook.py` derives the printable sheet from a setup: cable BOM grouped by type, clock-first build order, per-unit setting cards with provenance (rig / factory / floating), channel plan, troubleshooting from the real findings, and acquisitions. Rendered as Markdown (agent) and A4 HTML (browser print to PDF), and exposed as the MCP tool `get_setup_runbook`. `docs/runbook-sample.html` stays the visual reference, and `docs/runbook-sample.generated.{md,html}` holds real generator output (kept in sync by a test). 15 tests cover connection coverage, provenance, clock order, channel plan, print CSS, determinism and read-only behaviour.

## 8. Validation (run after every device YAML)

```powershell
cd <repo-root>
python -c "import yaml; from schema import DeviceDefinition; DeviceDefinition.model_validate(yaml.safe_load(open('devices/<device_id>.yaml', encoding='utf-8'))); print('VALID')"
```

**Environment note (2026-11-17):** the repo lives at `c:\Programming\studio-brain`. A `.venv` is present (Python 3.10.11 with PyYAML 6.0.3, pydantic 2.14.3, streamlit 1.65.0, mcp 2.3.0), so both `python` and `.venv\Scripts\python` validate fine. `docling` is **not** installed, so `ingest_manual.py` cannot run; `server.py` needs only `mcp>=2.3.0` and is verified working through Cline.

Extra checks worth running (they caught real defects in this project):

```powershell
# unique port ids, manual_ref resolves, section order
python -c "import yaml,os; d=yaml.safe_load(open('devices/<id>.yaml',encoding='utf-8')); ids=[p['id'] for p in d['ports']]; print(len(ids), len(set(ids)), os.path.exists(d['identity']['manual_ref']), list(d))"
```

Schema change discipline: edit `schema.py` lists **and** the mirrored `Literal`s, then run `python schema.py` (writes `schemas/device.schema.json`, `schemas/inventory.schema.json` and `schemas/setup.schema.json`), then re-validate every existing device YAML (a narrowed enum or a new required field can invalidate old files).

### Cross-layer validation (`validation.py`, added 2026-11-17)

```powershell
python validation.py --setup current_studio        # human-readable report
python validation.py --all --strict                # CI: warnings fail; channel sharing stays info
python validation.py --setup portable --json       # machine-readable (MCP-ready)
python validation.py --setup plan --allow-new-gear # propose unowned units (never writes)
```

**Part applicability (added 2026-11-17):** a setup may only set a per-part key on a lane listed in that `part_settings[].parts` filter. `l6max_1.ch5.phantom` is an error (`SETTING_NOT_APPLICABLE`, legal lanes ch1-ch4), `l6max_1.ch9.phantom` is `PART_UNKNOWN`, and `cycles_1.fx.in_channel` no longer silently validates. Regression suite (stdlib `unittest`, no extra dependencies):

```powershell
python -m unittest discover -s tests -v     # 97 tests: part filters (21), class hygiene + relations + Nord + schema links (19), validator findings (29), builder round-trip (10), runbook (16), schema freshness (2)
```

Read-only. **Errors** = impossible (unknown unit/port/setting, illegal value, out→out, signal mismatch, Type A↔B, `require_owned` violation, a value on a non-applicable lane, a paired range that crosses its `less_than` bound). **Warnings** = risky (multiple clock masters, inert MIDI cycle, unowned or unavailable unit). **Info** = legal and often deliberate (channel sharing, polarity-agnostic ends, declared adapter). Every report ends with the channel-map line; channel sharing is never an error. The original 15 ad-hoc fixture cases now live permanently in `tests/test_validation_rules.py` (one test per finding, plus the acquisitions and `--allow-new-gear` paths).

## 9. How to continue tomorrow (ready-made prompt)

> Read `PROJECT_STATE.md`, `ARCHITECTURE.md` and `.clinerules`. The three layers, validator and MCP tools are live (verified through the client). Done: `parts`/`part_settings` on Cycles/Samples, the `parts:` applicability filter, the L6max per-channel switches, a schema-valid `devices/_example.yaml`, `builder.py` (the `app.py` round-trip, with tests), the Nord `global_sync` (1-32 quarter notes) + `vel_scale_min`/`vel_scale_max` pair with the `less_than` constraint, and a **96-test regression base**.

**Phase order lives in `ROADMAP.md`** - phase 2 (the printable build sheet) is DONE in `runbook.py`; next is phase 1, the in-memory validator seam that unblocks the canvas. The owner-gated items below are the only exceptions.

**Owner holds two items (2026-11-17) — do NOT do these until explicitly asked:** capturing `setups/current_studio.yaml` (the room is not physically set up yet, and every role/cable must come from the owner) and starting `elektron_octatrack_mk2` (§6d still needs five owner answers). Immediately actionable without the room: (1) decide whether the builder gets *editable* expanders for `power`/`configurable_settings`/`parts`/`part_settings` — today it preserves and displays them, but editing them is still a YAML job; (2) any behaviour change gets a test first.

Also open: `setups/current_studio.yaml` is a membership-only skeleton — roles, settings and wiring still need to be captured from the room. §2 rule 7 is superseded by `.clinerules` Rule 0/4 and should be deleted on the next §3 edit.



