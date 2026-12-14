# Studio-Brain Roadmap

_Intent and sequence. This file says **what we plan to build, in what order, and when a phase is done**._
_It does not track status (that is `PROJECT_STATE.md`) and it may not contradict the binding contract (`ARCHITECTURE.md`)._

## 1. North star

One dataset, two clients:

- **a human on a canvas** - drag gear, connect it, get told immediately when the rig cannot work;
- **an agent over MCP** - propose a rig, including gear that is not owned yet.

Both read the same three layers and are judged by the same validator, so a human and an agent can never disagree about whether a patch is legal. Everything else in this repo serves that.

## 2. Baseline (what already exists)

- 9 device classes (`devices/`), 9 normalized manuals (`manuals/`), 1 inventory with 10 owned units.
- `validation.py`: one read-only cross-layer validator (CLI + JSON), with a channel map and acquisitions.
- `server.py`: 7 read-only MCP tools on top of the same functions.
- `builder.py` + `app.py`: a device-class builder that is round-trip safe.
- `tests/`: 234 stdlib tests (part filters, port lanes, paired ranges, builder round-trip, controller maps, session handoff, live seam, every validator finding, the field-guide contract, price rules, class hygiene, schema freshness + schema links).
- Generated schemas in `schemas/`; every YAML points at one on line 1.
- A generated sample setup guide in `runbooks/example_desk.{md,html}` - the format reference, regenerated rather than hand-edited.

Green bar for every phase: `python validation.py --all --strict` OK **and** `python -m unittest discover -s tests` OK.

## 3. Phases

| Phase | Outcome | Size | Blocked by |
| :--- | :--- | :--- | :--- |
| 0 | Foundation: classes, inventory, validator, MCP, tests | **DONE** | - |
| 1 | Validator can judge an **in-memory** setup, plus one port-to-port check | **DONE** | - |
| 2 | **Build sheet**: a printable, ordered runbook generated from a setup | **DONE** | - |
| 3 | Canvas that **renders** an existing setup and paints live findings | M | 2 |
| 4 | Canvas that **edits** (drag, connect, set values) and saves the YAML | M | 3 |
| 5 | **Suggestions**: turn findings into concrete offers | M/L | 4 |
| 6 | Real data: capture the studio rig; onboard the Octatrack | S/M | owner availability |
| 7 | Backlog: further gear, manual pipeline, acquisition planning | - | - |

### Phase 1 - Live validation seam

**Goal:** a canvas can validate an unsaved graph, and can ask "may this cable go here?" without building a rig.

- Split `validate_setup()` into `load...` + `validate_configuration(setup, devices, units, ...)`, keeping the CLI/MCP signatures unchanged. One validator, two entry points.
- Expose `port_link_ok(device_a, port_a, device_b, port_b) -> verdict`, reusing `port_signal_ok`, `direction_ok` and `connector_issue` (which already returns severity + code + message).
- Keep findings machine-addressable: `unit_id`, `connection_id`, `setting` are set wherever they apply.

**Done when:** a test feeds a `SetupConfiguration` object (never written to disk) and gets the same report as the file-based path; a test proves `port_link_ok` agrees with the validator on a legal pair, a signal mismatch, an `out -> out` pair and a Type A/B mismatch.

### Phase 2 - Build sheet (the printable runbook)

**Goal:** a setup becomes a document you carry into the studio - cable by cable, menu by menu.

- `runbook.py`: a pure generator (no UI). Input: a setup plus the validator report. Output: a structured
  document (Markdown for the agent) and an A4 print stylesheet (HTML that the browser saves as PDF - no new
  dependency).
- Content, in build order: pre-flight safety, cable BOM grouped by type (including adapters and power), ordered
  steps (clock chain master-first, then audio, then menus), per-unit setting cards with provenance
  (RIG / FACTORY / UNSET), the channel plan, and troubleshooting drawn from the real findings and quirks.
- Expose the same generator as an MCP tool (`get_setup_runbook`) so the agent prints exactly what the GUI prints.
- Reference format: `runbooks/example_desk.{md,html}`, generated from the template rig.

**Done when:** `python runbook.py --setup <setup_id>` writes a sheet whose cable list, setting cards and channel
plan match the validator report, and a test proves the document mentions every connection and every setting that
has a resolved value exactly once.

**DONE 2026-11-17:** shipped as `runbook.py` plus the MCP tool `get_setup_runbook`;
15 tests in `tests/test_runbook.py`. Output checked in at `runbooks/example_desk.{md,html}` (since 2026-11-19;
every sheet goes to `runbooks/`).

**REDESIGNED 2026-11-20:** the sheet is a **field guide**, not a state dump - 1. What you need (machines with
roles and prices, then cable quantities with unit and line totals), 2. Connect it in this order (the only place a
route is written, in human names, one checkbox per cable), 3. Set these machines (one card per device, the router
included, panel-text labels, grouped rows + per-lane matrices, factory values folded), then appendices A-E (power,
channels, controller maps in two columns per bank, troubleshooting, notes). Prices are two-tier: paid on the unit,
MSRP/used on the class, cables on the rig. `--no-appendices` prints the one-page body; 46 tests pin the contract
(`tests/test_runbook.py`).

### Phase 3 - Canvas, read-only

**Goal:** see a rig, not edit it yet.

- Palette from `inventory.yaml`, nodes from `devices/<device_id>.yaml`, ports as sockets, connections as edges.
- Every graph change posts to `validate_configuration` and paints findings by `connection_id` / `unit_id` (red error, amber warning, blue info - channel sharing stays blue, never red).
- Side panels reuse what the validator already computes: channel map, effective settings, acquisitions.
- Load an existing `setups/<setup_id>.yaml`; no writing yet.

**Done when:** `current_studio.yaml` renders, and every finding the CLI prints appears on the matching node/edge.

**Slice 1 DONE 2026-11-23:** the **view model** is `graph.py` (pure, no UI): nodes from `inventory.yaml` + `devices/`, every class port as a socket, an edge per connection with its cable facts, every finding painted on the connection/unit it names, plus side panels (channel map, effective settings, acquisitions, cable pick list). Deterministic auto-layout, nothing stored. 12 tests in `tests/test_graph.py`. **Still open:** the renderer, the stack choice, and the acceptance rig (the criterion above says `current_studio`, which is a membership-only skeleton - `fsh_live` is the rig with real findings, so either use it or populate `current_studio` first).

**Slice 2 DONE 2026-11-24:** the **canvas** exists. The stack is React Flow + a Starlette server, with one cost saved: `fastapi` was not needed because `starlette` and `uvicorn` were already in the environment, so the Python side adds no install; Vite is pinned to **5** because 6/7/8 refuse the development machine's Node 21. `viewer.py` serves the model unchanged (`/api/setups/<id>/graph`) and one verdict from the phase-1 seam (`/api/link-ok` -> `port_link_ok()` at the rig's resolved settings); `web/` draws machines at `node.layout`, sockets, cables labelled with the model's own cable facts, findings painted from the model, and the five side panels. Machines can be **dragged** (session only) and a cable can be **dragged between sockets** to ask the validator - neither writes anything. 13 tests in `tests/test_viewer.py`, 6 in `tests/test_canvas_contract.py` (the frontend may not name a finding code, branch on severity outside `severity.js`, or hard-code a colour), and `graph.py` gained a per-column pitch because the L6max's 21 sockets overflowed the old fixed row.

**Acceptance rig amended:** phase 3 is accepted on **`fsh_live`** (8 nodes, 17 edges, 25 findings, including an edge-scoped `BALANCE_MISMATCH` and rig-level `CHANNEL_SHARED`), because `current_studio` is still a membership-only skeleton with nothing to draw. Re-accepting on `current_studio` belongs to phase 6, once the owner captures the room.

### Phase 4 - Canvas, editable

**Goal:** build a rig in the GUI and save it as the same file the validator and MCP consume.

- Drag from the palette, draw cables, delete, and set participant values (class-level editing already exists in `builder.py`).
- **Layout persistence:** node positions are presentation, not spec. **Decided 2026-11-24:** a sibling `setups/<setup_id>.layout.yaml` (`schemas/setup_layout.schema.json`), read only by `graph.py` - a schema rewrite of the rig to move a box would churn a hand-curated file (295 lines became ~1,200 in the measurement), and layout must never be able to touch a fact. ARCHITECTURE §5 and §10H state the rule.
- Saving writes `setups/<setup_id>.yaml` through the schema model, never through hand-built dictionaries.
- The legality check already exists: `web/` asks `/api/link-ok` (phase-1 `port_link_ok`) for every dropped cable, so phase 4 only has to keep the verdict and write the connection.

**Slice 1 DONE 2026-11-24:** dragging a machine saves its positions. `schema.SetupLayout` + `schemas/setup_layout.schema.json`, `graph.py` overlays a stored position on the derived layout (unknown ids, unreadable files and another rig's file are all ignored), `viewer.py` gained the project's first write route (`PUT /api/setups/<id>/layout`, which builds the document through the schema and refuses a unit the rig does not have), and `web/` saves on drag-end. Proven by `tests/test_canvas_layout.py` (11 tests: round-trip, schema guards, overlay/fallback, validator **and** runbook byte-identical with a layout present) and `LayoutEndpointTests` in `tests/test_viewer.py` (7 tests: the rig file is byte-identical after a save, 404/400 paths write nothing, PUT-only), plus one new `test_canvas_contract.py` rule - the canvas may write positions and nothing else. **Still open:** the palette, drawing and deleting connections, and editing settings (slice 1b).

**Done when:** a rig built only in the GUI passes `validation.py --strict`, and re-opening it restores the same canvas; the validator never reads layout data.

### Phase 5 - Suggestions

**Goal:** stop at "what is wrong" and start offering "what to do".

- Cables: propose the adapter BOM (Type A/B, TRS/DIN, XLR/jack) from `connector_issue`.
- Clock: propose a master when none is declared or two compete.
- Channels: propose a non-conflicting plan from the channel map, keeping deliberate layering.
- Ownership: turn acquisitions into a priced shortlist (already estimated from `economics`).
- Suggestions stay **advisory**: they never mutate a setup, and each cites the rule it satisfies.

**Done when:** each suggestion has a test that it appears for the failing case and does not appear for the legal one.

### Phase 6 - Real data (owner-gated)

Independent of the UI, and deliberately after the model is stable:

- **Capture `setups/current_studio.yaml`** from the room: roles, per-unit settings, cabling, clock master. Never assumed - the owner supplies the facts.
- **Onboard `elektron_octatrack_mk2`** once its five open questions are answered (PROJECT_STATE 6d).

### Phase 7 - Backlog (unordered, not committed)

- More device classes (including the Nord keyboard version as its own class).
- **Gear onboarding wizard (owner decision 2026-11-24).** A stranger's gear must be addable without editing YAML, or the tool is only for its author: identity + category + a ports table + power -> `devices/<id>.yaml` through `builder.build_device_document`/`render_device_yaml`, then create the inventory unit so the palette offers it. Rules: at least one port (a class with none is schema-legal but useless), and CC maps, parts and per-port settings stay *absent* until enriched by hand or by an agent - never invented. Scheduled after slice 1b/1c, because the rig editing path comes first. **The seam is DONE 2026-12-03 (item 101):** `devicefile.new_device` behind `POST /api/devices` and `inventoryfile.add_unit` behind `POST /api/units` create the class and then the unit - refusing a class with no ports, a taken id (never a `_2`) and a unit of a class that does not exist (404); a unit created this way shows up in a rig's palette, which is the tested definition of "addable". **The form is DONE 2026-12-03 (item 102):** `Add device → Not in the list? Add a machine…` (also `Rig → Add a machine that isn't listed…`) opens a canvas wizard - manufacturer + model, categories, a ports table, the inventory name - that posts the class and then the unit and re-renders, so the machine is in the palette at once; every option list is `GET /api/vocabulary`, read from `schema.py`. **Editing an existing class is DONE 2026-12-06 (item 109):** `GET`/`PATCH /api/devices/{id}` behind `web/src/classeditor.jsx` edits **identity, ports and `notes`** in canonical form and keeps every other block verbatim, guarded by the fingerprint the form was loaded with - so those three no longer need `app.py` or an agent. **Also closed 2026-12-08 (item 129):** `app.py` no longer writes a class with a raw `write_text` - it saves through `devicefile.save_document`. **Still open:** the builder's `power`/`configurable_settings`/`parts` expanders are still read-only (which is the same boundary the canvas form now has).
- **Rig file management.** New / duplicate / rename / delete a rig. **`new` DONE 2026-12-02 (item 97):** `Rig → New rig…` creates an empty `setups/<id>.yaml` through `setupfile.new_rig` + `POST /api/setups`, so nobody has to copy `setups/_example.yaml`; the id is derived from the name and a clash is refused rather than suffixed, and an empty rig became legal (the old schema guard moved to the write path, which refuses to empty a rig that had machines). **DONE 2026-12-03 (item 99):** duplicate, `rename` and delete - `setupfile.duplicate_rig/rename_rig/delete_rig` behind `POST …/duplicate`, `POST …/rename` and `DELETE /api/setups/{id}`; a duplicate carries the rig and its layout, a rename cascades `setup_id` -> `setups/<id>.layout.yaml` -> `inventory.active_setup` (one rewritable line in the owner's file, re-parsed through `Inventory`), and a delete clears `active_setup` rather than leaving it dangling. Prose references are deliberately not rewritten: ids are quoted by hand.
- **Agent-assisted onboarding.** PDF -> class draft, and a "paste a manual, the agent enriches the skeleton" step. Inside an app this needs an API key and a cost/data-sharing decision, which is why the wizard above must stand on its own.
- **Portable studio folder, and packaging it as an app (deferred 2026-11-24).** The data folder must be separate from the program folder - today `cablebox.load()` binds its path at import and ignores the workspace root, so `build_graph(root=…)` reads the repository's catalogue. Packages (Electron / Tauri / a Python webview shell) change nothing in the code while the seam stays HTTP + `create_app(root)`. Two smaller deferrals that used to travel with it are **closed, and this paragraph is the correction**: the canvas **empty state** now offers `New rig…` instead of showing "loading the rig…" forever (item 97), and **the layout file was already on the safe path** - `viewer.write_layout()` has written `setups/<id>.layout.yaml` through `setupfile.atomic_write` under a lock since item 61, pinned by `tests/test_viewer.py::test_a_layout_save_goes_through_the_atomic_writer`, so "`PUT …/layout` still writes in place" was wrong every time it was repeated (item 100).
- Manual ingestion (`tools/ingest_manual.py`) without `docling` on the critical path.
- Acquisition planning: compare two proposed rigs and price the delta.
- Setup diffing / history (ARCHITECTURE 11 lists this as desirable, not designed).

## 4. Rules that apply to every phase

1. **Contract first:** if a phase needs a new fact, extend `ARCHITECTURE.md`, then `schema.py`, then the data.
2. **One fact, one place:** no duplicated specs, no active menu values in class files, no layout data in the model.
3. **Never invent specs:** a missing manual detail stays absent; a suggestion never becomes a silent edit.
4. **Green bar:** tests plus `--all --strict` before a phase is called done; a new behaviour gets a test.
5. **Handoff:** each phase ends by updating `PROJECT_STATE.md` (section 7 issues, section 9 next steps).

## 5. Decisions still open

| Decision | Options | Recommendation |
| :--- | :--- | :--- |
| Frontend stack | Streamlit flow component / React or Svelte Flow + FastAPI | React Flow + FastAPI; Streamlit stays for class editing |
| Where layout lives | `layout:` inside the setup / sibling `*.layout.yaml` | **DECIDED 2026-11-24: sibling `setups/<id>.layout.yaml`** - a schema-shaped rewrite of a hand-curated rig turns 295 lines into ~1,200 and drops its section comments, so moving a box must not touch the rig (ARCHITECTURE §5) |
| GUI write path | write setups directly / export for a human to commit | Write directly, validated through `schema.py` |
| PDF output | browser print-to-PDF / a PDF library | Browser print: no dependency, identical HTML |
| Phase 6 timing | now / when the room is ready | When the owner says so - do not assume wiring |

## 6. Out of scope

Patches, projects, samples and plugin state; room geometry beyond node positions; exact pricing (estimates only); multi-user/auth; cloud sync; auto-generated gear.
