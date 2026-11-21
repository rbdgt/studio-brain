# Studio-Brain — Project State & Handoff

_Last updated: 2026-11-20. Session scope: the 3-layer architecture is live (classes -> inventory -> setups), `validation.py` and 7 MCP tools verified, all five device classes migrated to `configurable_settings` + `parts`, and the Octatrack deliberately deferred. Later the same day: the `parts:` applicability filter landed, the L6max per-channel switches are modelled on `mixer_channel` lanes, `builder.py` fixed the `app.py` round-trip, the Nord Modular's `Global Sync` + velocity pair are modelled with a new `less_than` constraint, and `tests/` grew to 78 tests, then to **128** once routing, controller maps and the `fsh_live` rig landed. Latest (2026-11-19): the Drehbank's deployed preset is rig data - `participants[].controls`, a **Controller maps** section in the build sheet, and `tests/test_controls.py` keeping `setups/fsh_live.yaml` in step with `docs/FSH_LiveSetup.txt`. Latest (2026-11-20): the **MPC One G2** became a class (`devices/akai_mpc_one_g2.yaml` - no lanes, no invented defaults, no CC map), its guide is normalized to the One G2 with the 3.10.1 notes folded in, the provisional `fsh_live_2` rig is written, and the validator learned two things - documented clock-menu values count as clock (`as_clock`) and a USB-A host to USB-C device cable is **info** - bringing the suite to **199**. Later the same day: the build sheet became a **field guide** - three sections (what you need, the patch order, one card per machine) plus appendices A-E, human device/port names, the router as a card, per-lane matrices instead of row-per-setting dumps, `--no-appendices`, and an optional `summary:` on the setup - taking the suite to **208**. Latest (2026-11-20): settings can carry a panel-text `label:` (`48V`, `-20 dB`, `USB 1/2`, `AB`, `CD`), pricing is **two-tier** (what a machine cost on its unit, MSRP/used estimates on its class, cable prices on the rig) with a total that says how many lines are still unpriced, the patch list uses **checkboxes** again, controller banks print in **two columns**, headers align left with numeric cells centred. Then the owner corrected the Octatrack card: the per-track setting is **`CHANNEL`** (all eight tracks), t2-t4 are **FLEX** and t8 **MASTER**, MIDI-track channels are **sends, not answers** (a new `direction` on channel settings splits the channel plan into Answers and Sends), the power appendix uses one volts/amps notation, and Section 1 aligns **Total** under **Price**. Next up: automatic price collection (§7 item 30). Then the Octatrack card was split into **Audio tracks** and **MIDI tracks** matrices so both channel columns read `CHANNEL`, empty cells became truly empty, every HTML table shares one column grid per column count, and roles were shortened to keep rows on one line. Then the lane label lost its manual trivia (`Audio Track 8`), matrix lanes were pinned to a 28% first column so a two-column MIDI matrix lines up with a five-column audio matrix, and the TRS adapter became one object with one name (`5-pin DIN ↔ 3.5 mm TRS Type A adapter`). Then the Model OUT POL switch was recorded (`STD` = Type A) and the adapter shortened to `MIDI Type A adapter`. Then the channel plan dropped its `Sends` column: it is a receive map (who answers), sends stay on their machine cards. Suite at **234** tests._

Read this file first, then `.clinerules`. Anything marked **DONE** should not be redone; anything marked **PENDING** is tomorrow's work.

## 1. What this repo is

| Path | Role |
| :--- | :--- |
| `server.py` | MCP server (`MCPServer`, mcp 2.x) exposing 8 read-only tools: overview, inventory, device class, list/get setup, effective settings, validation, build sheet |
| `schema.py` | Pydantic `DeviceDefinition` + the option lists that drive both validation and the Streamlit dropdowns |
| `schemas/*.schema.json` | **Generated** from `schema.py` — never hand-edit. `device`, `inventory` and `setup`; every YAML points at one on line 1 |
| `validation.py` | Cross-layer validator (`--setup`, `--all`, `--strict`, `--allow-new-gear`, `--json`); `validate_configuration()` + `port_link_ok()` judge an unsaved graph |
| `ARCHITECTURE.md` | The binding 3-layer contract (class -> inventory -> setups) |
| `ROADMAP.md` | Intent and sequence for phases 1-6 — live status stays in this file |
| `docs/mcp-cline-settings.json` | Template for the machine-local Cline MCP entry |
| `docs/GENERATION.md` | Every generator command (schemas, manuals, classes, rigs, build sheets, MCP) |
| `docs/FSH_LiveSetup.txt` | The Drehbank controller config as pasted into its editor - authoritative for `setups/fsh_live.yaml` → `participants[].controls`; a test fails if the two drift |
| `docs/h4midi/` | H4MIDI WC evidence: vendor preset export + HxMIDI Tools screenshots (source of every app-derived fact) |
| `runbooks/` | The one home for generated build sheets: `runbooks/<setup_id>.{md,html}`, plus a README; real rigs' sheets are gitignored, the template pair (`example_desk.*`) is committed |
| `app.py` | Streamlit "Hardware YAML Builder" that writes `devices/*.yaml` |
| `builder.py` | Pure merge/render layer behind `app.py`: overlays the form on the loaded file, preserves blocks the form cannot edit (`power`, `parts`, `part_settings`, `configurable_settings`, `channel_model`) |
| `runbook.py` | Setup-guide generator (roadmap phase 2): a field guide in three sections - machines with roles and prices + cable quantities with unit/line totals, the patch order in human names as checkboxes (clock first), one configuration card per device (panel-text labels, grouped menu rows, per-lane matrix, factory values folded into "leave as is") - plus appendices A-E for power, channel plan, controller maps (two columns per bank), troubleshooting and provenance. Markdown + A4 HTML, always into `runbooks/<setup_id>.<md\|html>`, `--no-appendices` for the one-page body |
| `handoff.py` | Session handoff generator: a ~15-line resume brief and a full checkpoint, derived from `PROJECT_STATE.md`, git and the three layers - never from memory (`.clinerules` rule 8) |
| `tests/` | Stdlib `unittest` regression suite (234 tests): part filters, port lanes, setting relations, routing, builder round-trip, runbook (field-guide contract, price rules, answers vs sends, lane matrices), controller maps, session handoff, live validation seam, clock-menu tokens, USB host cable, panel labels, acquisitions, one test per validator finding, schema freshness + links |
| `manuals/raw/*.md` | Docling transcripts of the PDFs — **read-only, never edit** |
| `manuals/<device_id>.md` | Normalized 7-section manuals (see `manuals/_template.md`) |
| `devices/<device_id>.yaml` | **Layer 1** device classes: ports, power, CC map, `configurable_settings`, `parts`/`part_settings`, `port_settings` |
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

**Also changed 2026-11-19 — the port lane:** a class may declare **`port_settings[]`** (`id`, `ports` applicability filter, the same `kind`/`options`/`default` shape as `part_settings`). It exists because the H12MIDI PRO selects TRS Type A/B **per output jack**; `ports` is a filter exactly like `parts` (empty = every port) and the lane is declared once. The schema rejects duplicate port ids, a filter naming an undeclared port, and any overlap between a part id and a port id or between a `part_settings` id and a `port_settings` id (both would make `<lane>.<setting>` ambiguous). The validator resolves the key by lane first (`validation.py::declared_setting`), reports `SETTING_PORT_UNKNOWN` for an unknown port, reuses `SETTING_NOT_APPLICABLE` for a port outside the filter, expands per-port defaults in `resolved_settings`, includes `kind: channel` port settings in the channel map, and `effective_polarity` now reads an A/B port setting (so `port_link_ok` and the cable check see it).

**Also changed 2026-11-18 — programmable routing:** a class may declare **`routing`** (`model: fixed|normalled|programmable`, `endpoints`, `layers`, `presets`, `mapper_slots`); a setup participant may declare **`port_labels`**, **`routing_preset`**, **`routing`** links (`from`, `to` - **ports only**) and **`filters`** (`port`, `channels`, `messages`, `enabled`). Channels are never part of a link: the H4MIDI probes (`docs/h4midi/PROBES.md`) proved that routing and filtering are separate layers in the vendor app, so a link says *where* and a filter says *which channels/messages*. `source` gained **`software`** for facts read off a vendor app instead of the manual. A programmable device never implies pass-through: cabled but unprogrammed is a warning.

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

## 4. DONE — manual normalization (all seven)

| Normalized file | Lines | Source (raw) | MIDI payload preserved |
| :--- | ---: | :--- | :--- |
| `manuals/doepfer_drehbank.md` | 337 | `drehbank_man.md` | 42-row CC key, 64+64 ROM-preset slot maps, init defaults, 128-message SysEx rule |
| `manuals/elektron_model_cycles.md` | 418 | `Model-Cycles-User-Manual_ENG_OS1.13_241030.md` | 30 CC rows (Depth MSB 109 / LSB 110) |
| `manuals/elektron_model_samples.md` | 404 | `Model-Samples-User-Manual_ENG_OS1.13_241030.md` | 29 CC rows (same LSB detail) |
| `manuals/zoom_l6max.md` | 279 | `E_L6max.md` | Full implementation chart, 3 USB MIDI port roles, Type-A TRS, CC#-mapping parameter list |
| `manuals/clavia_nord_modular.md` | 411 | `Nord Modular English User Manual v3.0 Edition 3.0.md` | Printed chart verbatim, CC assignment rules (0–120; #32/#64 excluded), module index |
| `manuals/elektron_octatrack_mk2.md` | 521 | `Octatrack-MKII-User-Manual_ENG_OS1.40A_210414.md` | C.7 = 64 rows, C.8 = 51 rows, C.1–C.6 note maps |
| `manuals/cme_h4midi_wc.md` | 314 | `H4MIDI-WC-user-manual_English_v05b.md` | **No CC/NRPN map exists in the manual** (router, not a parameterised instrument); both virtual-port tables (macOS/iOS + Windows) and the full specification table transcribed verbatim |

H4MIDI WC checked differently: the raw text has **no** CC/NRPN table to diff, so the check was that every connector, power figure and preset/button rule from the raw file appears in the normalized file.

Already validated: CC set-diffs against the raw tables (Octatrack 64/64 and 51/51, zero missing; Elektron LSBs confirmed), 7 headings each, front matter parses, zero Docling artefacts, `manuals/raw/` untouched.

## 5. DONE — device profiles

### `devices/doepfer_drehbank.yaml` — **VALID**

Owner answers that shaped it: 2nd series (113-byte strings) · all 8 external jacks fitted in the factory 4 CV + 4 foot-controller split · merge enabled, feeds hardware only · custom preset in use (hence `key_parameters: []`) · 9 V DC **centre positive**. The deployed controller config is `docs/FSH_LiveSetup.txt`; its assignments are recorded per rig in `setups/fsh_live.yaml`, not in this class.

Shape: 11 ports (`midi_in`, `midi_out_thru_merge`, `ext_input_1..8`, `dc_in`), `power` block, `capabilities` (no polyphony, 1 part), `control_surface` (knob_per_function / led_segments), `midi_and_sync` (`merged_out`, no clock, no PC), **`configurable_settings`: 3** editor-side thrus (`event_thru`, `realtime_thru`, `sysex_thru`), 13 quirks, `economics` (`discontinued_used_only`).

### `devices/elektron_model_cycles.yaml` — **VALID** (2026-11-17)

Shape: 7 ports (`usb`, `midi_in`, `midi_out_thru`, `main_out_l/r`, `headphones`, `dc_in`), `power` (external_adapter, 5 V / 1 A, 3.5 × 1.35 mm centre positive, PSU-4/b), `capabilities` (polyphony 6, 6 parts), `control_surface` (encoder_and_screen / small_monochrome_lcd), `midi_and_sync` (`switchable_out_thru`, clock rx+tx, PC rx, all 30 CCs), **`configurable_settings`: 14** (SYNC x4, PORTS x4, FILTER x3, plus `auto_channel`, `pch_in_channel`, `pch_out_channel`), **7 parts** (`t1..t6` + `fx`) with per-part `in_channel` / `out_channel` (track defaults 1-6), `channel_model: auto_plus_per_part`, 18 quirks.

Notable facts encoded: no internal MIDI merger; the OUT/THRU jack is a mode; MIDI IN is polarity-agnostic while OUT POL is a setting; `Depth` is the only CC with an LSB (109 / 110); per-machine macro mappings for Kick/Snare/Metal/Perc/Tone exist only as graphics and are therefore not recorded.

### `devices/elektron_model_samples.yaml` — **VALID** (2026-11-17)

Same port/power/`midi_and_sync` shape as the Cycles (PSU-4 rather than PSU-4/b), `capabilities` polyphony 6 / 6 parts, `control_surface` adds `control_all` and the WAVE/LOOP/REVERSE buttons, **`configurable_settings`: the same 14**, the same **7 parts** and `channel_model` (menu labels `RCV NOTE ON` / `RCV CC ON`), 21 quirks.

Notable facts encoded: sample identity is a content hash (rename/move safe, delete is global); 1 GB +Drive, 64 MB project RAM cap, 576 sample slots; power-off **must** use MAIN VOLUME or unsaved edits are lost; SDS/Extended SDS receive with handshake, playback stopping during transfer; when several tracks share a channel the lowest-numbered track wins.

### `devices/zoom_l6max.yaml` — **VALID** (2026-11-17)

Shape: **21 ports** — `input_1..4` (`combo_xlr_trs`), `input_5..8` (`ts_1_4`), `aux_send_1/2` (+9.5 dBu), `master_out_l/r` (+15 dBu), `monitor_out`, `sub_out`, `midi_in`/`midi_out` (**`trs_3_5_midi_a`** — manual explicitly names Type-A adapters), `usb` (`usb_c`). `power`: **multiple** — 5 V / 1 A AD-17, 4 × AA, USB bus power, 5 W max, **no barrel port** (the DC inlet is the USB/DC connector). `capabilities`: `multitimbral_parts: 0` (not a sound generator). `control_surface`: `encoder_and_screen` with **`display` omitted/null** (type never stated in the manual). `midi_and_sync`: clock **rx only**, `switchable_out_thru`, PC rx true, `key_parameters: []` (no factory CC map), **`configurable_settings`: 5** (mixer control via MIDI, out mode, channel 1–16, clock source, clock sync), plus **8 `mixer_channel` parts** (`ch1..ch8`) and **6 lane switches** (`phantom`, `pad_minus_20`, `hi_z`, `mono`, `usb_1_2_source`, `usb_3_4_source`) in `part_settings`, each carrying a `parts:` applicability filter and **no factory default**. 21 quirks.

Owner answers recorded for later setup overrides (deliberately **not** embedded in the class; the per-channel switches are now modelled as lane settings, so a rig records them as e.g. `ch1.phantom: "on"`, `ch5.mono: "on"`): nothing mapped to CC · Mixer Control via MIDI = Off · MIDI Clock Source = Auto · phantom off, inputs 5–8 mono, 7/8 analog · MIDI Out Mode = Out.

Deliberate omissions (do not "fix"): no `level` on inputs 1–8 or MONITOR/SUB OUT — the manual quotes **max input** (+4/+24 dBu, connector-dependent) and **output power** (50 mW + 50 mW @ 63 Ω), not a nominal level. microSD is described in quirks, not as a port (no connector enum).

### `devices/clavia_nord_modular.yaml` — **VALID** (2026-11-17)

Scope: the **rack version only** (owner has a keyboard version too — separate device, not covered).

Shape: 13 ports — `pc_in`/`pc_out` + `midi_in`/`midi_out` (`din_5`, `midi_current_loop`), `sustain_pedal` (gate) + `control_pedal` (cv) (`ts_1_4`), `out_1..4` + `input_l/r` (`ts_1_4`), `headphones` (`trs_1_4`). `power`: **internal_psu**, `mains_voltage: "230 V AC"` (**owner-confirmed supply, not a manual figure** — the manual states no voltage), and **no power port at all** — the mains lead is hardwired with a two-prong plug, so there is no IEC/barrel inlet to record. `capabilities`: polyphony 32, 4 parts (slots A–D). `control_surface`: `hybrid_knob_and_shift`, **`display` null**, no keys (rack). `midi_and_sync`: clock **rx + tx**, thru `none`, PC rx true, `key_parameters: []`, **`configurable_settings`: 12** (adds `global_sync` 1-32 quarter notes and the owner-confirmed `vel_scale_min`/`vel_scale_max` pair, 0-127, `less_than` ordered) and **4 parts** (`slot_a..slot_d`) with a per-part `channel`. 22 quirks.

Owner-supplied facts that the manual does not contain: all audio/pedal jacks are **1/4" TS** (headphones 1/4" stereo TRS), **line level** with no dBu/dBV figure, mains cable **hardwired** (not IEC). No pedals and no MIDI/PC cabling connected — the profile describes the machine, not the wiring.

Deliberate omissions: no `level` on any audio port (the manual gives no dBu figure), no `iec_c14` port (no inlet exists), and no keyboard/OCT SHIFT in the control surface (rack unit).

### `devices/cme_h4midi_wc.yaml` — **VALID** (2026-11-18)

Scope: the studio unit (serial in `docs/h4midi/FSHLiveConfig.hxp`), **no WIDI Core module fitted**. All app-derived facts carry `source: software`.

Shape: **7 ports** — `usb_a_host` (`usb_a`), `usb_c` (`usb_c`), `din_in_1/2`, `din_out_1/2` (`din_5`, `midi_current_loop`), `dc_in` (`barrel_dc`). `power`: **multiple** — USB-C 5 V or DC **9 V 1 A**, **positive outside / negative inside**, **no power switch**, 318 mW. `capabilities`: `multitimbral_parts: 0`, up to 8 in/8 out over the host port, 128 channels. `midi_and_sync`: clock **rx only** (it never generates clock), `configurable_soft_thru`, PC rx true, `key_parameters: []`. **`routing`: programmable** — endpoints `usb_c`/`din_in_1/2`/`din_out_1/2`, layers router/mapper/filter, **4 presets**, **16 mapper slots**. 2 `configurable_settings` (`preset_recall`, `preset_recall_message`), both `source: software`. 10 quirks.

Open (needs two controlled exports, `docs/h4midi/README.md`): router matrix index order, bit-to-channel mapping, zero semantics, mapper byte layout.

### `devices/elektron_octatrack_mk2.yaml` - **VALID** (2026-11-18)

Owner answers: **MKII**, **OS 1.40C**, Turbo negotiated at **X10**, CUE OUT has **no stated level**, **16 GB Compact Flash** (device reports 14.91 GB).

Shape: **14 ports** - `dc_in` (12 V / 2 A, centre positive, PSU-3c), `usb` (`usb_b`, **disk mode / OS upgrade only: no USB MIDI, no USB audio**), `midi_in`/`midi_out`, `midi_thru` (`passive_thru`), `input_ab`/`input_cd` (+17 dBu, 21 kOhm), `main_out_l/r` (+17 dBu, 440 Ohm), `cue_out_l/r` (**level not stated - omitted**), `headphones` (+17 dBu, 55 Ohm). `capabilities`: **16 lanes**, 44.1 kHz / 24-bit, CF storage. `channel_model: auto_plus_per_part`; **16 parts** (`t1..t8` audio_track, `m1..m8` midi_track); `part_settings` (5): `trig_channel` (audio, OFF allowed), `midi_channel` (MIDI tracks, OFF allowed), **`machine`** (FLEX/STATIC/THRU/NEIGHBOR/PICKUP/MASTER), **`in_ab_source`** (-/AB/A/B/A+B) and **`in_cd_source`** (-/CD/C/D/C+D); **14 global settings** (auto channel, AUDIO CC/NOTE IN/OUT, transport + clock send/receive, PROG CH send/receive/channel, `cc_direct_connect`, `turbo_speed` X1.0/X2/X3.3/X10); **`key_parameters`: the complete C.7 map, 64 rows**. 10 quirks. **No `economics`** - no documented market status and the unit is owned.

### `devices/samson_r6a.yaml` - **VALID** (2026-11-18)

Owner: a **pair of Rubicon R6a** (left/right). Normalized from `manuals/raw/SamsonR6a_manual.md` -> `manuals/samson_r6a.md`.

Shape: **4 ports** - `input_xlr` (xlr, +4 dBu), `input_trs` (trs_1_4, +4 dBu), `input_rca` (**rca**, -10 dBV), `ac_in` (iec_c14). `power`: internal PSU, **no documented voltage/fuse/consumption**. `capabilities`: `multitimbral_parts: 0`, active two-way (6.5-inch woofer + 2-inch ribbon, 75 W LF / 25 W HF, 3 kHz 24 dB/oct). `control_surface`: `knob_per_function`, no display, Volume + four-position Ribbon Level. **No `midi_and_sync`** (no MIDI at all). 6 quirks.

### `devices/cme_h12midi_pro.yaml` - **VALID** (2026-11-19)

Normalized from `manuals/raw/H12MIDI-Pro-user-manual_English_v07b.md` -> `manuals/cme_h12midi_pro.md`. **Not owned**: a planning class, derived from the manual alone, so every fact is `source: manual` and nothing comes from HxMIDI Tools.

Shape: **35 ports** - 6 x `usb_host_n` (bidir USB-C jacks), 8 x `usb_client_in_n` + 8 x `usb_client_out_n` (the virtual client ports the router actually addresses), 6 x `trs_in_n` + 6 x `trs_out_n` (`trs_3_5`: inputs auto-detect A/B, outputs selectable), `dc_in` (9 V, 5.5 x 2.1 mm, centre negative, 500 mA-3 A). `power`: multiple sources (USB-C bus or DC), 1.6 W, 500 mA per host jack / 3 A total. `capabilities`: `multitimbral_parts: 0`, "up to 480 MIDI channels" explained as 30 port directions x 16. `midi_and_sync`: clock rx only, **no clock generation**, `configurable_soft_thru`. `routing`: programmable, layers router/mapper/filter, **6 presets**, 28 declared endpoints (the 16 host ports are dynamic and deliberately undeclared), factory matrix recorded as printed. **`port_settings`: 1** (`trs_type`, A/B, default A, filtered to the six outputs) - the first class to use the port lane. `configurable_settings`: 2 (`preset_recall` with no default printed, `auto_sleep` unverified). 14 quirks.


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

**ANSWERED 2026-11-18** (owner, at the unit): MKII | OS 1.40C (release notes kept as `manuals/raw/OCTATRACK_OS1.40C_readme.md`) | Turbo negotiated at 10x | CUE OUT level not stated anywhere, so it is omitted | 16 GB CF card (reports 14.91 GB). Class written and validated, unit `octatrack_1` in the inventory; the five questions below were the gate and are closed.
Ports: `midi_in`/`midi_out`/`midi_thru` (`din_5`, `midi_current_loop`) · `input_ab` + `input_cd` (`trs_1_4`, `+17dBu`) · `main_out_l/r` (`trs_1_4`, `+17dBu`) · `cue_out_l/r` (`trs_1_4`) · `headphones` (`trs_1_4`, `+17dBu`) · `usb` (`usb_b`, `digital`) · `dc_in` (`barrel_dc`, 5.5 × 2.5 mm, 12 V/2 A, centre positive).
`power`: external_adapter, 12 V, 2000 mA, center_positive, PSU-3c, "7 W typical".
`capabilities`: multitimbral_parts 8 (plus 8 MIDI tracks — state that in `architecture_summary`), polyphony omitted. `midi_and_sync`: `hardware_thru_jack`, clock rx + tx, **`program_change_rx: false` + quirk** (manual documents `PROG CH SEND` only), `key_parameters` = C.7 fixed rows (7, 8, 48, 49–56, 57–61, 112–127).
Questions: **(1)** Which channels are assigned to audio tracks vs MIDI tracks (the blocking rule makes overlap a real fault)? **(2)** `CC DIRECT CONNECT` on or off? **(3)** Turbo with other Elektron gear? **(4)** Any track with `TRIG CHANNEL` = `OFF`? **(5)** Is CUE OUT used for separate monitoring?

## 7. Known issues / TODOs

_Status is the first word of every item, so `handoff.py` can tell open from closed without guessing: **DONE** / **RESOLVED** / **FIXED** / **NOTE** are closed, **OPEN** / **PENDING** / **TODO** / **BLOCKED** are open, and an unlabelled item counts as **open** (the safe direction). New items start with the label - see `.clinerules` rule 8._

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
9. **DONE 2026-11-17 - migrate the five device YAMLs to `configurable_settings` (5 of 5).** Every class now carries its option sets (with `default: null` where the manual states none) and no instance wording.
   - Cycles / Samples: 14 settings each (SYNC / PORTS / FILTER + `auto_channel`, `pch_in_channel`, `pch_out_channel`) and **7 parts** (`t1..t6` + `fx`) with per-part `in_channel` / `out_channel`; the prose `midi_channels` field was retired in favour of `channel_model` + parts.
   - Zoom L6max: 5 globals — `mixer_control_via_midi`, `midi_out_mode`, `midi_channel` (int 1-16), `midi_clock_source`, `midi_clock_sync`.
   - Nord Modular: 9 globals plus `parts` slot_a..slot_d with a per-part `channel` (OFF represents the panel's `--`).
   - Drehbank: 3 editor-side thrus (`event_thru`, `realtime_thru`, `sysex_thru`), `menu_path: PC editor > Options`.

   **Closed 2026-11-17 (2): the applicability filter landed.** `PartSetting.parts` restricts a setting to declared lanes (empty = every part), the schema rejects filter ids that are not declared parts and `defaults` that point outside the filter, the validator raises **`SETTING_NOT_APPLICABLE`** for a value on a non-applicable lane, and the channel map now lists only `kind: channel` settings so boolean lane switches never masquerade as MIDI channels. Consequently the L6max models `ch1..ch8` as `mixer_channel` parts with `phantom`/`hi_z` (ch1-4), `pad_minus_20` (ch1-8), `mono` (ch5/6) and one USB source per USB lane (ch7 = USB 1/2, ch8 = USB 3/4); `channel_model` stays unset because the mixer has one global MIDI channel and no per-channel address. Cycles/Samples `in_channel` is filtered to `t1..t6`, so the `fx` lane can no longer be given a receive channel.

   No class-level gaps remain: the Nord `Global Sync` range (1-32 quarter notes) and the `MIDI VEL SCALE` pair were owner-confirmed and are now modelled, with the ordering rule expressed as `less_than` (see 6c and section 3).
10. **RESOLVED 2026-11-17:** `app.py` no longer drops `configurable_settings` / `parts` / `part_settings` — see §7 item 1 (the `builder.py` merge layer plus `tests/test_builder.py`).

11. **NOTE 2026-11-17 - MCP config is machine-local.** `docs/mcp-cline-settings.json` is only a **template**: the applied entry lives in Cline's user-profile `cline_mcp_settings.json` (paths in the README). A fresh clone starts with **no server attached**, and a stale entry fails silently — the process exits and no tools appear. The previous machine's entry also pointed at `i:\Programming\studio-brain` and at the removed `fastmcp` import, so it could not have worked even if copied. Verify by calling `get_studio_overview`; expected `active_setup: current_studio` with five owned units. **Verified 2026-11-17:** the owner attached the config and all seven tools answered live — `get_studio_overview`, `get_inventory`, `list_setups`, `get_setup`, `get_effective_settings`, `get_device_profile` (including the not-found path) and `validate_setup` (`ok: true`, zero errors/warnings). Since `parts` landed, the same rig now reports six `CHANNEL_SHARED` **info** lines (both Elektron units default to channels 1–6) and a populated channel map — sharing is never an error.

12. **FIXED 2026-11-17 - combo jacks demanded an adapter.** `connector_issue()` treated `combo_xlr_trs` like a plain XLR input, so a 1/4-inch TS/TRS cable into L6max INPUT 1-4 produced `CONNECTOR_ADAPTER_REQUIRED` / `XLR_ADAPTER_REQUIRED` warnings. A combo jack accepts XLR and 1/4-inch plugs directly, so that pair now yields no finding; two tests pin it. Found while hand-building `docs/runbook-sample.html`.

13. **DONE 2026-11-17 - build sheet (roadmap phase 2).** `runbook.py` derives the printable sheet from a setup: cable BOM grouped by type, clock-first build order, per-unit setting cards with provenance (rig / factory / floating), channel plan, troubleshooting from the real findings, and acquisitions. Rendered as Markdown (agent) and A4 HTML (browser print to PDF), and exposed as the MCP tool `get_setup_runbook`. `docs/runbook-sample.html` stays the visual reference, and `docs/runbook-sample.generated.{md,html}` holds real generator output (kept in sync by a test). 15 tests cover connection coverage, provenance, clock order, channel plan, print CSS, determinism and read-only behaviour.

14. **DONE 2026-11-18 - programmable routing in the model.** `DeviceDefinition.routing` declares `model: fixed | normalled | programmable`, the endpoint ports, the layers the vendor app exposes, the preset count and mapper slots (`source: software` is now a valid provenance). A setup participant may carry `port_labels`, `routing_preset`, `routing` links (`from`, `to` - ports only) and `filters` (`port`, `channels`, `messages`, `enabled`), the filter split following the app's own pages. Validator: `ROUTING_NOT_DECLARED`, `ROUTING_PORT_UNKNOWN`, `ROUTING_DIRECTION_INVALID`, warning `ROUTING_UNPROGRAMMED`; a router that declares routes now counts as a forwarding node, so `MIDI_FEEDBACK_LOOP` catches router loops. The runbook prints a **Program the router** step group, a **Set the filters** group and the port labels as card rows. 13 tests in `tests/test_routing.py`. The H4MIDI's export format is **fully decoded** from 15 probe exports: `docs/h4midi/ROUTER-BITS.md` (cell = source, bit = destination) and `docs/h4midi/FILTER-BITS.md` (index = port, channel mask bit *n* = channel *n+1*, message-class mask in page order, both required). Two caveats are recorded there: identity fields (`Serial`/`Product`/`Firmware`/`Activated`) are unreliable, and router bits 15/16 exist only in the pristine factory state. **No rig has been written** from the FSHLive preset - it needs the Octatrack class and the real wiring.

15. **DONE 2026-11-18 - Octatrack MKII class.** The last missing class: 16 lanes, the complete 64-row C.7 CC map, 14 global settings including `cc_direct_connect` and `turbo_speed`, and the 15.2 shared-channel rule recorded as a quirk. Five owner answers closed 6d. `octatrack_1` is in the inventory with OS 1.40C and the 16 GB card.

16. **DONE 2026-11-18 - port model corrected and the monitors added.** `Port.pair_with` (symmetric target check) lets a class say two jacks form one stereo channel; `rca` joined `CONNECTOR_TYPES` and `monitor` joined `CATEGORIES`. L6max now has **21 ports**: 4 combo + **8 TS jacks** (`input_5_l/r` ... `input_8_l/r`, each pair linked) - the manual's four stereo line channels 5-8, with per-channel MONO buttons on 5 and 6 and automatic mono on 7/8 when only L is patched. Octatrack inputs split into `input_a/b/c/d` (pairs linked). Cycles/Samples `in_channel` applies to every lane again, because **FX IN** is documented. New `devices/samson_r6a.yaml`, units `samson_r6a_l_1` / `samson_r6a_r_1`.

17. **DONE 2026-11-18 - what the Octatrack model captures, and what it refuses to.** Three per-track settings joined the class so a rig can state signal flow truthfully: `machine`, `in_ab_source` and `in_cd_source` (options read off the SRC screen by the owner, in screen order). The boundary is deliberate: machine type and input source decide **whether audio flows**, so they belong to a rig; FX types, sample slots, parameter values, scenes, patterns and arrangements are **content** and stay out (ARCHITECTURE 11). Quirks record that machine/input live in the PART (4 per bank), that a rig may contain zero THRU tracks, and the MASTER/NEIGHBOR constraints.

18. **DONE 2026-11-18 - the first real rig exposed two validator blind spots, both fixed.** Writing `setups/fsh_live.yaml` produced a false `MIDI_FEEDBACK_LOOP` and a false `MULTIPLE_CLOCK_MASTERS`, both caused by unit-level reasoning. (a) Clock masters are now only units that **source a MIDI connection in this rig**, so a clock-capable device whose OUT is unpatched (the Nord) no longer counts. (b) Loop detection is **port- and route-aware**: a unit forwards only if the cycle actually enters a forwarding input and leaves on a port that carries it - hardware THRU only forwards to the `passive_thru` jack, OUT/soft-thru only when the thru setting is on, and a programmable router only along a declared route. Four tests were rewritten/added (119 total). `fsh_live` now validates with **no errors** and a single `MIDI_CYCLE_INERT` - the Octatrack/H4MIDI pair forms a cable cycle that no enabled thru closes (since 2026-11-19 an inert cycle closed by the rig's declared route is **info**, see item 20).

19. **DONE 2026-11-18 - controller maps are rig data.** `participants[].controls` stores `bank`, `knob`, `channel`, `cc`, optional `range` and `label`; the schema enforces one knob per bank and MIDI-legal channel, CC and range. `setups/fsh_live.yaml` carries the Drehbank's deployed preset - **122 assigned knobs**: bank 1 = 58 (Model:Samples tracks 1-6 plus FX, Octatrack track levels 1-8 and two FX1 parameters), bank 2 = 64 (Modular CC 1-16 on channels 9-12) - and a test compares it against `docs/FSH_LiveSetup.txt` so setup and hardware cannot drift. The runbook gained a **Controller maps** section per bank. Owner-confirmed facts recorded: FX CCs sent on **channel 16** do reach the Samples FX (an undocumented path; the manual only documents the FX IN channel), and bank 2 is an idle generic layout because the Modular is played from its panel.

20. **RESOLVED 2026-11-19 - the "inert" loop was the router, and the rule was the defect.** The owner was right: Octatrack OUT -> H4MIDI IN 1 and H4MIDI OUT 2 -> Octatrack IN form a *cable* cycle, but preset 1 routes `din_in_1 -> din_out_1` only (`din_in_2 -> din_out_1/2` carries the Drehbank), so nothing returns to the Octatrack. The validator was already right that no data loops - it never errored - but it filed the finding as a **warning**, contradicting its own contract: a warning means "legal but almost certainly unintended here", while `participants[].routing` **documents** why the cycle is closed. New rule (ARCHITECTURE §8): a hop that would forward data is still a `MIDI_FEEDBACK_LOOP` **error**; nothing forwarding *and* the rig's own `routing` list is what closes the cycle is `MIDI_CYCLE_INERT` **info**; nothing forwarding and nothing explains it stays a **warning** (an unrecorded preset is exactly what deserves a re-check). `validation.py::_declared_router_block` implements it, `tests/test_routing.py` pins all three outcomes (declared route -> info, undeclared router -> warning, routed loop -> error), and the build sheet still prints the row as a non-blocking check. Result: `python validation.py --all --strict` is **green** on both rigs for the first time.

21. **DONE 2026-11-19 - the live validation seam (roadmap phase 1).** `validate_setup()` is now a loader: it reads the three layers and delegates to **`validate_configuration(setup, devices, units, *, require_owned, allow_new_gear)`**, which judges a plain `SetupConfiguration` and writes nothing - a canvas can validate a graph that has never been saved and gets the identical report (a test compares `to_dict()` of both entry points). **`port_link_ok(device_a, port_a, device_b, port_b, *, cable, settings_a, settings_b)`** answers one candidate cable without building a rig: it reuses `port_signal_ok`, `direction_ok`, `connector_issue` and `effective_polarity` (falling back to the documented factory values via `class_defaults()`), accepts port ids or `Port` objects, and returns a `LinkVerdict` with `ok`, `codes` and `error_codes`. Ten tests in `tests/test_live_seam.py` prove the entry points agree field for field, that findings stay machine-addressable (`unit_id`/`connection_id`/`setting`), that the in-memory path writes nothing, and that the verdict matches the validator on a legal pair, a signal mismatch, `out -> out`, a Type A/B mismatch and an undeclared adapter. CLI/MCP signatures unchanged.

22. **DONE 2026-11-19 - generated build sheets have one home.** Every sheet now goes to **`runbooks/<setup_id>.{md,html}`**: `--out` names a *directory* (never a file) and the file name always comes from `setup_id`, so a rig's sheet cannot be scattered or renamed. `--stdout` keeps the print-instead-of-write behaviour for pipes and agents, and the MCP tool still returns text and writes nothing. The sample rig's output moved from `docs/runbook-sample.generated.*` to `runbooks/example_desk.{md,html}` and stays committed as the format sample (the drift test names it); real rigs' sheets are **gitignored** because they are derived - one command from `setups/<setup_id>.yaml` - and `runbooks/README.md` states the rule. Three new tests: the default destination, `--out` as a directory, and `--stdout` leaving no file.

23. **DONE 2026-11-19 - the port lane, and the H12MIDI PRO modelled from its manual alone.** `port_settings[]` gives a setting that exists **per port** the same treatment `part_settings[]` gives per part: one declaration, a `ports:` applicability filter (empty = every port), and a documented default. The device that forced it is the CME **H12MIDI PRO**, whose TRS MIDI Type A/B is chosen per output jack - so the class declares `trs_type` once with `options: [A, B]`, `default: A`, filtered to `trs_out_1..6`, instead of six near-identical per-jack settings. Schema guards: duplicate port ids, a filter naming an undeclared port, and any part/port id or setting-id overlap that would make `<lane>.<setting>` ambiguous. Validator: `declared_setting()` resolves the lane first (so `trs_out_1.no_such` is a *setting* error, not a phantom part), `SETTING_PORT_UNKNOWN` names an unknown port, `SETTING_NOT_APPLICABLE` covers port filters, per-port defaults expand in `resolved_settings`, `kind: channel` port settings reach the channel map, and `effective_polarity` reads the A/B value - so `port_link_ok()` catches an A output against a Type-B input. The class is **manual-only and unowned** (no owner facts were needed): 35 ports, 6 presets, the printed factory matrix in `routing.notes`, 14 quirks including the merge-everything factory state and the 16-host-port ceiling. 21 tests in `tests/test_port_settings.py`.

24. **DONE 2026-11-20 - the MPC One G2 thread and `fsh_live_2`.** The guide is normalized to the One G2 (`manuals/akai_mpc_one_g2.md`, the 7 sections, CC filter list verbatim, 3.10.1 notes folded in from `manuals/raw/MPC_fw_notes.txt`), `devices/akai_mpc_one_g2.yaml` is written (14 ports; 5-pin MIDI in/out with **no THRU**; 4 CV/Gate 3.5 mm jacks = 8 outputs with a TRS breakout; USB-A host + USB-C device; 12 V / 3 A centre-positive), `mpc_1` is in the inventory (`owned: false`, firmware 3.10.1) and `setups/fsh_live_2.yaml` is written as a **provisional** rig (`require_owned: false`). Two modelling decisions were taken with the owner: (a) **tracks are project content** - the class states "up to 128 tracks of six types" and declares **no parts**, so per-track channels stay in the project; (b) the MIDI/Sync menus are **faithful enums** (`sync_receive`, `sync_send`) with **no invented default**. Two validator rules landed with tests: `clock_transmits` / `clock_receives` now read documented clock menus through `as_clock` ("MIDI Clock", "MTC", "MIDI Time Code (MTC)", "Ableton Link" = on, "Off" = off, anything else unknown - the Nord's EXT is unchanged), and `connector_issue` files **USB-A host to USB-C device** as `USB_HOST_CABLE` **info** instead of a generic adapter warning (which would otherwise have made the strict bar red). Suite 184 -> **199**. The rig: Octatrack stays master at 145 BPM, the MPC receives clock over USB (`mpc_1.usb_a <-> h4midi_1.usb_c`, router route `din_in_1 -> usb_c`, so no DIN port is consumed), its MIDI OUT stays free, and its audio joins the L6max on **stereo channel 5** (owner clarified: 5 and 6 are each switchable stereo / 2x mono; channel 5 in stereo, MONO off). The MPC cannot record audio while receiving MIDI clock, so recording stays on the Octatrack (t7 PICKUP, internal mix REC3). Old design notes that still hold: no MIDI THRU means it can never forward the Octatrack's notes to the Nord; the Drehbank is fully committed (bank 1 Samples/Octatrack, bank 2 Nord) so the MPC is not merged into it; `drehbank_2` stays unassigned, and the optional direct cable would be `drehbank_2.midi_out_thru_merge -> mpc_1.midi_in`.

25. **OPEN 2026-11-20 - the MPC's CV span and its USB enumeration are unverified.** (a) **CV/Gate voltage span/scale:** neither the guide nor the 3.10.1 notes state one. The owner expects standard Eurorack-level CV (~10 Vpp) but could not confirm it, so `cv_gate_1..4` carry `level: null` and the expectation is recorded as UNCONFIRMED in a quirk - never as a spec. When it can be measured (or a quickstart turns up), it becomes one `port_settings` entry instead of prose. (b) **Virtual ports:** whether the MPC enumerates the H4MIDI WC's four virtual ports over USB-A, and *which* pair the Octatrack clock lands on, is untestable until the unit is in the room; the rig declares the coarse `usb_c` endpoint (`din_in_1 -> usb_c`) because the H4MIDI class models the USB-C link as one port. (c) Still open from the old item: whether a second Octatrack really exists (the inventory holds one).

26. **OPEN 2026-11-20 - `fsh_live_2` is provisional by design, and the strict bar says so.** Because `mpc_1` is not owned, the rig carries exactly one `UNIT_UNOWNED` **warning** and a Required Acquisitions entry with price **unknown** (no invented economics for in-production gear). `validation.py --all --strict` therefore reports `fsh_live_2` as FAILED while `current_studio` and `fsh_live` stay green; a normal run is OK. When the MPC arrives: flip `inventory.yaml` -> `mpc_1.owned`, confirm the USB clock path with the runbook, then set `require_owned: true`.

27. **DONE 2026-11-20 - the runbook is a field guide, not a state dump.** Shape: **1. What you need** (machines with roles, then cable quantities), **2. Connect it in this order** (the only place a route is written, in human names, clock chain master-first), **3. Set these machines** (one full-width card per device, last), then appendices **A** power and adapters, **B** channel plan, **C** controller maps, **D** troubleshooting, **E** notes and provenance; `--no-appendices` prints sections 1-3 only. Deletions that mattered: the duplicate route table in the BOM, the "place and power" checklist (PSU data now lives only in appendix A, with `unit_id` for YAML cross-reference), the "verify" steps, and every info finding from the body (they live once in appendix D, split into "fix first" and "legal, deliberate"). Naming is `inventory label -> device model -> unit_id`, indexed only when two units share a label; endpoints are `name + chassis port label` (`Octatrack MKII MIDI OUT -> CME H4MIDI WC MIDI IN 1`), and the raw `unit_id` appears only in appendix A. The **router is a card like any other** (preset, routes, port names; inactive filters fold into "leave as is"; it sorts first because nothing passes until its preset is right) - which also removed two pieces of generator prose, including "unsaved routes are lost at power-off", which **contradicts the manual** ("Settings persist internally"). Cards group device-global values by menu path and turn per-lane settings into a **matrix** (lanes as rows, settings as columns, `·` = left at its default); they print only what the rig sets, fold documented defaults into "leave as is" and undocumented ones into "not set and no documented default", and disambiguate repeated menu labels (`PCH IN (SYNC)` vs `PCH IN (IN CHAN)`, falling back to the setting id when even the parent repeats). Header is now name + an optional new `summary:` field on the setup (schema regenerated) + the validator status; `mode`, `bpm` and the clock master left the header because tempo is not rig state. Suite 199 -> **208**, `runbooks/example_desk.*` regenerated, and `docs/runbook-sample.html` (the hand-built pre-generator target) retired in favour of the committed generated pair.

28. **DONE 2026-11-20 - panel labels, two-tier prices, checkboxes, two-column banks.** (a) **`label:`** is now an optional field on `configurable_settings`, `part_settings` and `port_settings`: the text on the panel, used instead of the id in a sheet (fallback: last menu segment, then id). Backfilled where the ids were cryptic - L6max `48V`, `-20 dB`, `HI-Z`, `MONO`, `USB 1/2`, `USB 3/4`; Octatrack `AB` and `CD`; Drehbank `Event Thru` / `Realtime Thru` / `SysEx Thru` - so the mixer matrix reads `| Channel | 48V | -20 dB | HI-Z | MONO | USB 1/2 | USB 3/4 |`. (b) **Pricing is two-tier, and each tier lives in its own layer:** the class carries estimates for gear you do not own (`economics.msrp_eur`, used only while `in_production`; `typical_used_range_eur` once discontinued; `price_tier` is named but never summed), the inventory unit carries what the machine actually cost (`price_paid_eur`, two Drehbanks may differ), and the setup carries cable/accessory prices (`costs: {currency, cables}`) because no device owns a cable. Precedence: paid -> MSRP -> used -> tier -> `—`. Section 1 gained `Machine | Role | Price` and `Cable | Qty | Unit | Total`, a total line that splits **paid** from **to acquire**, adds cables and states how many lines are still unpriced, plus a `≈ EUR …` chip in the header; with no prices it prints "No prices recorded yet." rather than a fake number, and `validation.py::acquisition_entry` now prefers MSRP for in-production gear instead of under-reporting it as used. (c) Section 2 uses **checkboxes** again instead of numbers (the order still carries master-first). (d) Appendix C prints **two columns per controller bank**: a CSS grid of two tables in HTML, one table with the column group duplicated in Markdown - the Drehbank's two banks dropped from ~130 to ~66 lines. (e) Alignment: every header left, numeric contents (`Qty`, `Channel`, `Knob`, `CC`) centred, money left. Suite 208 -> **221**, schemas regenerated, `runbooks/example_desk.*` regenerated with roles and demo cable costs.

29. **DONE 2026-11-20 - five owner corrections to the Octatrack, power and layout.** (a) The Octatrack's per-track setting is labelled **`CHANNEL`**, not "Trig Channel", and **all eight audio tracks now record one** in `fsh_live` and `fsh_live_2`, because that channel is also how the track's FX are controlled. (b) That same rig now records **t2/t3/t4 as `FLEX`** and **t8 as `MASTER`**, so every track's `machine` is stated rather than left at a default. (c) Channel settings gained **`direction`** (`in` = answers, `out` = sends; `None` means in). The Octatrack's MIDI tracks are `out`, and the channel plan appendix now has **Answers** and **Sends** columns - channel 9 reads "Nord Modular Slot A" under Answers and "Octatrack MIDI Track 1, MIDI Track 5" under Sends, so a send is no longer reported as an answer. (d) **Power has one notation**: `<volts> V DC / <amps> A (<supply model>)`, internal PSUs as `mains lead (230 V AC)`, multi-source units as `5 V DC / 1 A or batteries (4 x AA …) or USB bus power`. The class `included_psu` strings were trimmed to model names (`Elektron PSU-3c`, `PSU-4/b`, `PSU-4`, `230 V Euro-plug supply`, `Included adapter`) so volts and amps come from `dc_voltage_v`/`dc_current_ma` exactly once instead of hiding inside prose. (e) Section 1 now uses `Cable | Qty × price | Total` with both cost tables sharing one fixed 44/38/18 column grid (HTML colgroups), so **Total sits under Price**; Markdown uses two matching three-column tables. Suite 221 -> **225**.

30. **OPEN 2026-11-20 - automatic price collection (next up, owner's request).** The sheet can already show prices, but they are typed by hand. The next task is a **repeatable way to collect estimates**: look up a current price per device model (MSRP while `in_production`, a used range once discontinued) and a typical price per cable type, then write them into `economics.msrp_eur` / `typical_used_range_eur` and `costs.cables` with a **date and source** recorded. Open decisions before building it: which source(s) are acceptable (vendor/shop pages vs used-market listings), whether results are cached in the repo or fetched per run, and - the hard rule - that nothing reaches a sheet without a **review gate**, and that `price_paid_eur` (what a machine actually cost) is never overwritten by an estimate. Also needs a `price_source`/`price_checked` field pair so a stale number is visible as stale.

31. **DONE 2026-11-20 - one CHANNEL name, no placeholder dots, one grid, one-line rows.** (a) Audio and MIDI lanes now print as **separate matrices** (`Audio tracks` / `MIDI tracks`, then `Slots` / `Channels` / `Parts` for other lane kinds), so both channel columns are labelled **`CHANNEL`** and the lane name carries the direction - the Octatrack card no longer mixes an `IN` meaning with an `OUT` one, and a note under the card says MIDI tracks send on their channel instead of answering it. The Octatrack's global prog-change channel, which also reads `CHANNEL`, is disambiguated as `CHANNEL (SYNC)` by the existing collision rule, now extended to collide against per-lane labels too. (b) Empty matrix cells are **empty**, not a middle dot (the status line keeps its `·` separators). (c) Every HTML table now gets a `colgroup` keyed by its **column count**, so tables of the same width share their column boundaries document-wide (`Total` under `Price`, Appendix A aligned with Appendix B); controller maps keep their own narrow grid inside the two-column bank. (d) Setup roles were shortened (32 characters is the ceiling enforced by a test) and the battery line is rendered as `4 x AA`, so rows stay on one line. Suite 225 -> **228**.

32. **DONE 2026-11-20 - lane labels, matrix alignment, one adapter name.** (a) The Octatrack part label is now plain **`Audio Track 8`**: "can be Master" is a manual fact, already recorded twice in the class (the `machine` note and quirk #409), and a runbook is not a manual. (b) Matrix tables now use their own width family - **lane column fixed at 28%, the rest split evenly** - so the MIDI matrix's `CHANNEL` sits exactly under the audio matrix's `CHANNEL` even though one table has two columns and the other five; the per-column-count grid still governs every other table. (c) The TRS adapter is documented as **one object with one name**, `5-pin DIN ↔ 3.5 mm TRS Type A adapter`, in every rig: direction is implied by the port it is plugged into, not by the adapter, so the two directional spellings became one string and the cable BOM now aggregates both uses into a single line (qty 2). Suite 228 -> **232**.

33. **DONE 2026-11-20 - the Model out-polarity switch is rig state, and the adapter gets its final name.** The Model:Samples/Cycles manual documents **OUT POL** as `STD` (Type A) / `INV` (Type B) on the OUT jack, while the IN jack accepts either polarity; both classes already carried the setting, but neither rig recorded a value. `fsh_live` and `fsh_live_2` now set **`out_pol: STD`**, so `effective_polarity` reads Type A on the Samples OUT instead of falling back to unknown, and the class label is the panel's **`OUT POL`**. Both classes' port notes stopped pointing at a stale `studio_state.yaml` and now say the active choice belongs in the setup. With that fact recorded, the adapter is named **`MIDI Type A adapter`** everywhere: the 3.5 mm TRS jack and the 5-pin DIN end are given, direction belongs to the port, and the one variable that can differ (Type A/B) is the one the name carries - the BOM still folds both uses into one line. Suite 232 -> **234**.

34. **DONE 2026-11-20 - the channel plan is a receive map again.** The `Sends` column was inconsistent: the Octatrack's send-only MIDI-track channels appeared there while the Drehbank's send channels never did (they live in the controller map), and a send cannot collide with anything, so it does not belong in a map whose job is spotting layering. The plan now lists **only who answers each channel** (`Channel | Answers | Note`), the Octatrack's send channels stay on its card (the `MIDI tracks` matrix plus the note "MIDI tracks send on their channel; they do not answer it"), and one muted line under the table says where send-only channels are found. `direction: "out"` is still what keeps a send out of the plan, so the class fact stays and only the rendering changed. Suite stays at **234**.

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
python -m unittest discover -s tests -v     # 234 tests: part filters (21), port lanes (21), class hygiene + relations + Nord + pairing + Octatrack + MPC + panel labels + schema links (38), validator 39, controls (10), builder round-trip (10), runbook (46), routing (15), handoff (21), live seam (10), schema freshness (2)
```

Read-only. **Errors** = impossible (unknown unit/port/setting, illegal value, out→out, signal mismatch, Type A↔B, `require_owned` violation, a value on a non-applicable lane, a paired range that crosses its `less_than` bound, a MIDI cycle with a hop that forwards). **Warnings** = risky (multiple clock masters, an inert MIDI cycle that nothing in the setup explains, unowned or unavailable unit). **Info** = legal and often deliberate (channel sharing, polarity-agnostic ends, a USB-A host to USB-C device cable, a declared adapter, an inert cycle the rig's own `routing` list closes). Every report ends with the channel-map line; channel sharing is never an error. The original 15 ad-hoc fixture cases now live permanently in `tests/test_validation_rules.py` (one test per finding, plus the acquisitions and `--allow-new-gear` paths).

## 9. How to continue tomorrow (ready-made prompt)

_Start here: read `docs/HANDOFF.md`, or run `python handoff.py` for a fresh brief. It is generated from this file, git and the three layers, so it cannot drift the way a hand-written summary does (`.clinerules` rule 8)._

> Read `PROJECT_STATE.md`, `ARCHITECTURE.md` and `.clinerules`. The three layers, validator and MCP tools are live (verified through the client). Done: `parts`/`part_settings` on Cycles/Samples, the `parts:` applicability filter, the L6max per-channel switches, a schema-valid `devices/_example.yaml`, `builder.py` (the `app.py` round-trip, with tests), the Nord `global_sync` (1-32 quarter notes) + `vel_scale_min`/`vel_scale_max` pair with the `less_than` constraint, programmable routing (`routing` on the class, `port_labels`/`routing` on a rig), controller maps (`participants[].controls` + the build sheet's **Controller maps** section), the generated session handoff (`handoff.py` + `.clinerules` rule 8), the live validation seam (`validate_configuration` / `port_link_ok`), the port lane (`port_settings[]`, first used by the H12MIDI PRO), the MPC One G2 class (`devices/akai_mpc_one_g2.yaml`) with the clock-menu token rule and the USB host-cable pair, the provisional `fsh_live_2` rig, and a **199-test regression base**.

**Phase order lives in `ROADMAP.md`** - phase 1 (the in-memory validation seam: `validate_configuration` / `port_link_ok`) and phase 2 (the printable build sheet) are DONE; next is phase 3, the canvas that renders an existing setup and paints live findings. The owner-gated items below are the only exceptions.

**Next step:** roadmap **phase 3 - the read-only canvas** (`ROADMAP.md`): render an existing `setups/<setup_id>.yaml`, ports as sockets and connections as edges, and paint every finding the CLI prints on the matching node/edge through `validate_configuration` (no writing yet). The MPC thread (§7 item 24) is captured; items 25 and 26 are hardware-verification threads that reopen only when the unit is in the room.

**Owner-supplied facts still pending:** the L6max channel switches (PAD / phantom / MONO) - deliberately left floating in the setup rather than guessed; the MPC's CV output span and its H4MIDI virtual-port enumeration (§7 item 25) - untestable until the unit arrives. The Drehbank preset is **no longer** an open fact: `docs/FSH_LiveSetup.txt` is authoritative and `tests/test_controls.py` fails if the setup drifts from it; re-export that file and re-run the test whenever the preset changes.

Immediately actionable without the room: (1) decide whether the builder gets *editable* expanders for `power`/`configurable_settings`/`parts`/`part_settings` — today it preserves and displays them, but editing them is still a YAML job; (2) any behaviour change gets a test first.

Also open: `setups/current_studio.yaml` is a membership-only skeleton — roles, settings and wiring still need to be captured from the room. §2 rule 7 is superseded by `.clinerules` Rule 0/4 and should be deleted on the next §3 edit.



