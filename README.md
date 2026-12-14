# Studio-Brain

A schema-driven knowledge base for a hardware studio: **normalized manuals**, **machine-readable device profiles**, and an **MCP server** that answers routing, patching and MIDI questions from real documented facts instead of guesses.

The point is deterministic signal tracing. Every jack is a typed port with a unique ID, every MIDI capability is validated against a schema, and every claim traces back to a manual page.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\pip install mcp pyyaml pydantic streamlit
# PDF ingestion only:
.\.venv\Scripts\pip install docling
# (or: uv sync - uv.lock is committed)

streamlit run app.py                    # optional: Streamlit GUI for building devices/*.yaml
```

The MCP server is **not** run manually: the client starts it over stdio. See [Connect the MCP server (Cline)](#connect-the-mcp-server-cline).

Ingest new PDFs into raw markdown:

```powershell
.\.venv\Scripts\python tools\ingest_manual.py path\to\manual.pdf [--ocr]
```

## Connect the MCP server (Cline)

The server speaks **stdio**: the MCP client launches it, so it is not a service and has no port. It exists only while Cline has it attached, which is why "is it running?" cannot be answered from a terminal.

1. Create the environment and install dependencies — the server needs **`mcp>=2.3.0`** (the old `fastmcp` import no longer exists):

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip install mcp pyyaml pydantic streamlit
   # or: uv sync
   ```

2. In Cline: **MCP Servers** → **Configure** → **Configure MCP Servers**. This opens the machine-local settings JSON.
3. Paste the `studio-brain` entry from [`docs/mcp-cline-settings.json`](docs/mcp-cline-settings.json) under `mcpServers`, adjusting the two absolute paths for that machine.
4. Save, reload the MCP panel, then call `get_studio_overview`. Expect `active_setup: current_studio` and the units listed in `inventory.yaml`.

Expected tools: `get_studio_overview`, `get_device_profile`, `get_inventory`, `list_setups`, `get_setup`, `get_effective_settings`, `validate_setup`, `get_setup_runbook`.

**The setting is machine-local.** Only the template is committed; the applied entry lives in the Cline user profile, so a fresh clone starts with no server attached. A stale entry fails silently — the process exits and no tools appear — so check the interpreter path first.

| Cline surface | Settings file |
| :--- | :--- |
| VS Code extension | `%APPDATA%\Code\User\globalStorage\saoudrizwan.claude-dev\settings\cline_mcp_settings.json` |
| Cline CLI | `~/.cline/data/settings/cline_mcp_settings.json` (override with `CLINE_MCP_SETTINGS_PATH`) |

## Layout

| Path | Role |
| :--- | :--- |
| `server.py` | MCP server (`MCPServer`, mcp 2.x) exposing `get_studio_overview`, `get_device_profile`, `get_inventory`, `list_setups`, `get_setup`, `get_effective_settings`, `validate_setup`, `get_setup_runbook` |
| `schema.py` | Pydantic `DeviceDefinition` + the option lists that drive validation and the GUI; also the Layer 2/3 models (`Inventory`, `SetupConfiguration`) |
| `schemas/*.schema.json` | **Generated** from `schema.py` — never hand-edit (`python schema.py`). `device`, `inventory`, `setup`, `setup_layout`, `cablebox`; every YAML's line 1 points at one |
| `validation.py` | Cross-layer validator (read-only): `--setup`, `--all`, `--strict`, `--allow-new-gear`, `--json`, plus the in-memory seam `validate_configuration()` / `port_link_ok()` |
| `tests/` | Stdlib `unittest` suites: class hygiene + option lists, every validator finding, builder round-trip, schema freshness + links, part filters |
| `app.py` | Streamlit hardware-YAML builder |
| `builder.py` | Pure merge/render layer behind `app.py` (round-trip safe; unit-tested) |
| `runbook.py` | Build-sheet generator: Markdown for the agent, A4 HTML for print; writes `runbooks/<setup_id>.{md,html}` (`--stdout` to print) |
| `cablebox.py` | The cable catalogue: `python cablebox.py` reports classes × lengths × per-cable price; `--check` validates `cablebox.yaml` |
| `cablebox.yaml` | **The cablebox itself**: cable classes, the lengths each is sold in, and a sourced pack price. Not an inventory — it never says which cables exist |
| `graph.py` | Phase 3 view model: one rig as nodes, every class port as a socket, an edge per connection, and each finding painted on what it names (`--check`, `--json`); pure and read-only |
| `tools/ingest_manual.py` | Docling PDF → `manuals/raw/*.md` (GPU by default, `--ocr` to force OCR); run from the root, not imported |
| `tools/getstuff.py` | One-time cablebox seed: Thomann/BAX product page → price (JSON-LD, then Schema.org microdata) |
| `manuals/raw/*.md` | Raw Docling transcripts — **read-only source of truth** |
| `manuals/<device_id>.md` | Normalized manuals in the fixed 7-section format |
| `manuals/_template.md` | The 7-section format contract |
| `devices/<device_id>.yaml` | Validated device **classes** (Layer 1) |
| `devices/_example.yaml` | Schema-valid class template — **not** physical gear (a test keeps it valid) |
| `inventory.yaml`, `setups/` | Layer 2 (units + owned cables, ownership) and Layer 3 (rigs) — see `ARCHITECTURE.md` |
| `setups/_rig_description.md` | Fill-in template for describing a rig: units, cables, channel plan, clock, H4MIDI preset |
| `ARCHITECTURE.md` | The binding 3-layer contract |
| `ROADMAP.md` | Intent and sequence: phases, done-criteria, open decisions |
| `docs/mcp-cline-settings.json` | Template for the machine-local Cline MCP config |
| `docs/GENERATION.md` | **Every generator command**: schemas, raw manuals, normalized manuals, device classes, rigs, build sheets, MCP |
| `docs/START_HERE.md` | One page for opening a task: the 60-second ritual, the brief to paste, which file a task starts in |
| `docs/LAYOUT.md` | The tree: core CLIs, data layers, tools, generated and ignored paths |
| `docs/h4midi/` | H4MIDI WC evidence + decoded format: preset exports, HxMIDI Tools screenshots, `ROUTER-BITS.md`, `FILTER-BITS.md`, `PROBES.md` |
| `runbooks/` | **Every generated build sheet**, `runbooks/<setup_id>.{md,html}`; `example_desk.*` is the committed sample, real rigs are gitignored |
| `setups/_example_desk.yaml` | The sample rig behind that example (template, never the studio) |
| `PROJECT_STATE.md` | Session handoff: what's done, what's next, open questions |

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
2. Follow `devices/_example.yaml`; line 1 must be `# yaml-language-server: $schema=../schemas/device.schema.json`.
3. **Ask 3–5 targeted questions** about physical quirks, connector specifics and global settings before writing.
4. Validate:

```powershell
.\.venv\Scripts\python -c "import yaml; from schema import DeviceDefinition; DeviceDefinition.model_validate(yaml.safe_load(open('devices/<device_id>.yaml', encoding='utf-8'))); print('VALID')"
```

## Workflow 3 — hand a session over

The context window is finite, so a session often ends mid-task. The handoff is generated from the repository,
not written from memory:

```powershell
python handoff.py                                     # 15 lines: HEAD, tree, green bar, checkpoint/coverage/prices, next step, open items
python handoff.py --format md --out docs/HANDOFF.md   # full checkpoint for the next session
python handoff.py --check                             # exit 1 when that checkpoint is missing or stale
python handoff.py --install-hook                      # optional: refresh it after every commit (per clone)
```

Nothing fires automatically, so `--check` is the guard: it compares the checkpoint's timestamp with every file it
summarises and warns when the tree is dirty while §7 records no open item. The brief and the checkpoint are also
VS Code tasks (`.vscode/tasks.json`: "Handoff: brief / checkpoint / check").

Ladder, in percent of the window: **50%** check whether the task still fits, **70%** write the checkpoint,
**85%** stop coding and hand over. `docs/HANDOFF.md` is derived and gitignored - edit `PROJECT_STATE.md`, then
regenerate. Details in `.clinerules` rule 8 and `docs/GENERATION.md` §8.

## Verification (run before trusting a change)

```powershell
python schema.py                          # regenerate the JSON schemas after any model edit
python validation.py --all                # every rig; channel sharing stays info. Add --strict for CI
python cablebox.py --check                # validate the cable catalogue
python graph.py --setup fsh_live --check  # the read-only view model (nodes, edges, findings)
python -m unittest discover -s tests -v   # the full suite (its count is derived - handoff.py prints it): parts/relations, port lanes, routing, controls, builder, runbook field guide, cablebox, graph view model, handoff, live seam, validator rules, clock tokens, USB host cable, panel labels, class hygiene + notes, layout, coverage ledger, schema freshness + links
python runbook.py --setup current_studio --format html   # writes runbooks/current_studio.html
python handoff.py --format md --out docs/HANDOFF.md   # checkpoint before a break or a handover
```

## Schema highlights

- **Ports** carry `id`, `label`, `dir`, `signal`, `connector`, optional `level` and `notes` — the unique `id` is what makes graph tracing deterministic.
- **`power`** (`PowerSpec`) captures the supply: source, DC voltage/current, polarity, barrel size, mains voltage, included PSU, battery, USB bus power, consumption. A barrel or IEC **connector present ⇒ a matching `signal: power` port present**.
- **Signal levels** include `+6dBu`, `+9.5dBu`, `+10dBu`, `+15dBu`, `+17dBu`, `cv_0_5v` alongside the usual `+4dBu` / `-10dBV` / `hi_z` / `mic` / `eurorack_10vpp` / `midi_current_loop` / `digital`.
- **TRS MIDI type is explicit**: `trs_3_5_midi_a` vs `trs_3_5_midi_b`, plus plain `trs_3_5` for switchable/auto-detecting jacks (noted in the port).
- **`midi_thru_mode`**: `hardware_thru_jack`, `configurable_soft_thru`, `switchable_out_thru`, `merged_out`, `none` — "a menu setting masquerading as a thru jack" is a real loop hazard, so it gets its own value.
- **`control_surface`** records the ergonomics: paradigm, display, tactile inputs, what is hands-on vs menu-buried. `display` may be `null` when the panel has a screen whose type the manual never states — `null` means "undocumented", `none` means "no display".
- **Class vs. instance:** `devices/<device_id>.yaml` is the **class** — fixed I/O, capabilities, and `configurable_settings` (each with `kind: enum|bool|int`, `options` or `minimum`/`maximum`, and the factory `default`). The **per-rig** values for a specific unit belong in `setups/<setup_id>.yaml` under `participants[].settings`. Never write an active menu state ("currently set to…") into a device file; validators enforce that a `default` lies inside its `options`/range and that setting `id`s are unique.
- **`parts` + `part_settings`** model lanes once (`t1`, `slot_a`, L6max `ch1`) instead of per-track keys like `t1_in`. The same rule applies to jacks: **`port_settings`** declares an option that exists per port (the H12MIDI PRO's TRS Type A/B on each MIDI OUT) once, with a `ports:` filter, never as `trs_out_1_type` … `trs_out_6_type`. A `parts:` list on a part setting is an **applicability filter** — empty means every declared lane, otherwise only those lanes may be set in a setup; anything else is a `SETTING_NOT_APPLICABLE` error, and factory `defaults` may not target a lane outside the filter.
- **Controller maps**: `participants[].controls` stores a knob box's assignments for one rig (`bank`, `knob`, `channel`, `cc`, range, label). The class keeps only what the hardware offers; the deployed config stays in `docs/` and a test keeps the setup in step with it.
- **Programmable routing**: a class declares `routing.model: fixed | normalled | programmable` with its endpoints; a rig declares the links (`from`/`to`) and the per-port `filters` (channels + messages). Channels are a filter, never a link, and a cabled but unprogrammed router is a **warning**, not a silent pass-through.
- **Paired ranges** put `less_than: <setting id>` on the lower bound (e.g. `vel_scale_min` < `vel_scale_max`). The schema rejects an unknown or non-`int` target, ranges with no legal combination, and defaults that break the order; the validator rejects a rig whose resolved values cross (`SETTING_RELATION_INVALID`), and stays silent while only half the pair is set.

If a spec can't be expressed by the schema, **extend the schema** (lists *and* mirrored `Literal`s, then regenerate) rather than writing something untrue.

## Ground rules

- **Never guess.** No invented CC numbers, connector types, TRS A/B or signal levels. Missing detail → omit the field and say "not stated in manual".
- Files starting with `_` are templates, never physical gear.
- `manuals/raw/` is read-only; ignore it for studio queries.
- Loop safety matters: every profile flags feedback loops, double-clocking, sample-rate mismatches and TRS-MIDI polarity traps.
- Power/level/connector facts are recorded per jack, because "which cable goes where" is the question this repo exists to answer.

## Status

- **Coverage is derived, never asserted:** `python coverage.py report` reads the files and prints the live
  numbers. Today: **36 normalized manuals**, **39 device classes**, **42 units** (41 owned) and three rigs;
  `python coverage.py report --next` names what is closest to done.
- **H4MIDI WC export format: decoded** - router source cells/destination bits and filter port/channel/message
  masks, derived from 15 probe exports (`docs/h4midi/`). The studio rig is written as `setups/fsh_live.yaml`,
  with the H4MIDI preset recorded as routes plus filters.
- **The cablebox:** `cablebox.yaml` holds **12 cable classes** and **33 priced lengths**
  (Thomann product pages, checked 2026-11-23) with pack sizes, so a 6-piece patch set is
  divided before it prices a line. `python cablebox.py` prints it, and the build sheet
  prices each cable line by type **and** length. `inventory.yaml` → `cables[]` records what
  the studio actually owns, so each line splits into **pull** (off the shelf) and **buy**
  (whole packs); a shortage is an info finding, never an error.
- **Rigs:** `current_studio` (membership-only skeleton, no wiring captured yet), `fsh_live` (validated; its one
  MIDI cycle is inert and the rig's own preset explains it) and `fsh_live_2` (provisional: `mpc_1` is not
  owned, so the rig is reported as **theoretical** — an info finding and a Required Acquisitions line, never a
  blocker, which is why `--strict` is green).
- **The canvas is built (roadmap phase 3).** `graph.py` turns a rig into the view model — nodes with every
  port as a socket, edges with their cable facts, every validator finding painted on the connection or unit it
  names — and `viewer.py` serves it to a React Flow canvas in `web/` with Rig / Device / Cable / Findings
  tabs: machines drag, cables are drawn through `/api/link-ok` before they are saved, settings are edited one
  `PATCH` at a time, rigs are created / duplicated / renamed / deleted, a class can be edited in place, and the
  palette is class-first, so a machine the inventory does not own can still be browsed and turned into a unit.
- **Onboarding is how the gear gets in:** each machine is one normalized manual plus one class
  (`manuals/<id>.md`, `devices/<id>.yaml`) plus one unit in `inventory.yaml`. `PROJECT_STATE.md` §7 carries the
  open items and §9 the next step; **17 owned rows still have no class** and `python collection.py report`
  names them.

