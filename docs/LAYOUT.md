# Repository layout

Where a file lives, and why. The *why of the model* is in `ARCHITECTURE.md`; the *how of producing an
artefact* is in `docs/GENERATION.md`. This page only fixes the geography, so a command quoted in a doc
either points at a file that exists or fails `tests/test_layout.py`.

## The rule

- **Core CLIs stay at the repository root.** Every documented command runs from the root and names a root
  script - except the two one-off helpers below.
- **One-off helpers live in `tools/`.** Nothing imports them: no test, validator, rig or MCP tool depends
  on them, and deleting them changes no setup. They may need heavy or optional dependencies (`docling`,
  `torch`, `curl_cffi`) that the project deliberately does not require.
- **Generated or private files are gitignored, never hand-edited.** Regenerate them instead.

## Core CLIs (root)

| Path | Role |
| :--- | :--- |
| `server.py` | MCP server over stdio: `get_studio_overview`, `get_device_profile`, `get_inventory`, `list_setups`, `get_setup`, `get_effective_settings`, `validate_setup`, `get_setup_runbook` |
| `schema.py` | Pydantic models and option lists; `python schema.py` writes the three JSON schemas |
| `validation.py` | Cross-layer validator (`--setup`, `--all`, `--strict`, `--allow-new-gear`, `--json`) plus the in-memory seam `validate_configuration()` / `port_link_ok()` |
| `runbook.py` | Build-sheet generator → `runbooks/<setup_id>.{md,html}` (`--stdout` prints, `--no-appendices` trims) |
| `handoff.py` | Session brief and checkpoint derived from `PROJECT_STATE.md`, git and the three layers |
| `app.py` | Streamlit device-class builder (`streamlit run app.py`) |
| `builder.py` | Pure merge/render layer behind `app.py` (round-trip safe, unit-tested) |
| `pricing.py` | Polite price fetcher and observation ledger (`pricing/`); only `apply` edits a class |
| `cablebox.py` | Cable catalogue: load, validate, report and price a cable by class + length; `pick_list()` is the shared need/owned/pull/buy arithmetic |
| `graph.py` | Phase 3 view model: one rig as nodes, sockets, edges and painted findings (pure, read-only, deterministic auto-layout, overridden by the optional stored layout), plus the class-first `panels.classes` the palette browses |
| `viewer.py` | Canvas server (Starlette): the graph, `link-ok`, `PUT …/layout` (positions and colour tokens), `POST/DELETE …/connections` and `…/participants`, `GET/PATCH …/settings`, `POST …/rename|duplicate` and `DELETE /api/setups/{id}`, `GET …/runbook.{html,md}`, `POST …/undo|redo`, `POST /api/devices`, `GET/PATCH /api/devices/{id}` and `POST /api/units`, health, and the built `web/dist`. Its writes go through the layer writers: operations only, never a document |
| `atomicfile.py` | The one way text reaches the disk: write a sibling, then `os.replace` |
| `ids.py` | The shape of an id (`slug`, `is_token`): a rig id, a class id and a unit id are one token |
| `setupfile.py` | The writer for a rig (layer 3): canonical text (compact style, `# --- <signal>` headings), a guard that refuses a write introducing an error, atomic save, stale-file refusal, and the lifecycle (`new_rig`/`duplicate_rig`/`rename_rig`/`delete_rig`); `--check` / `--write` |
| `devicefile.py` | The writer for a device class (layer 1): `new_device()` builds through `builder`, refuses no ports / an unusable id / a clash, writes `devices/<id>.yaml`. Never rewrites an existing class |
| `inventoryfile.py` | The writer for the gear pool (layer 2): `add_unit()` appends one block inside `units:`, `set_active_setup()` rewrites one line; both prove the edit changed nothing else |
| `collection.py` | Owner's collection sheet → paid-price proposal for `inventory.yaml` |
| `coverage.py` | Read-only onboarding coverage report, driven by `catalog.yaml` |

## Tools (`tools/`)


| Path | Role | Why it is not the root |
| :--- | :--- | :--- |
| `tools/ingest_manual.py` | Docling PDF → `manuals/raw/<stem>.md`; `--ocr` for image-only scans, `--pages`, `--out`, `--append`, `--device auto\|cuda\|cpu` | Needs `docling` and `torch`, which are not project dependencies (`pip install "docling[easyocr]"` when you ingest) |
| `tools/getstuff.py` | Thomann/BAX product page → price, availability and identifiers: JSON-LD first, then a Schema.org **microdata** fallback because Thomann emits no JSON-LD | One-time cablebox seed (`PROJECT_STATE` §7 item 46), not part of the runtime model |
| `tools/seed_cablebox.py` | Cablebox seed: discovery search pages → product pages → `pricing/observations/cablebox.yaml`, reusing `pricing.py`'s polite client | A one-time/occasional fetch, never imported by the model |

Both are run from the repository root:

```powershell
python tools/ingest_manual.py "pdfs_to_process/Manual.pdf" --ocr
# the price seed is a library helper, not a CLI (it needs bs4 + curl_cffi):
python -c "from tools.getstuff import fetch_gear_price; print(fetch_gear_price('<thomann product url>'))"
```

`tools/ingest_manual.py` resolves `manuals/raw/` from its own location (`Path(__file__).parent.parent`),
so it writes into the repository no matter which directory it is started from.

## Data layers and sources

| Path | Layer / role |
| :--- | :--- |
| `devices/<device_id>.yaml` | **Layer 1 - the class**: ports, power, CC map, `configurable_settings`, `parts`/`part_settings`, `port_settings`, `routing` |
| `inventory.yaml` | **Layer 2 - the units and owned cables**: `unit_id` → `device_id`, `owned`, availability, paid price, `active_setup`; `cables[]` says which cable classes exist at which length and how many |
| `setups/<setup_id>.yaml` | **Layer 3 - one rig**: participants' settings, connections, controls, timebase |
| `setups/<setup_id>.layout.yaml` | **Presentation, not a layer**: where the canvas draws each machine (`unit_id` → x/y) and the optional colour tokens for machines and cables. Read only by `graph.py`; optional, and ignored by the validator, the runbook and the MCP tools |
| `catalog.yaml` | Reviewed brand-and-model → `device_id` index, read by `coverage.py` |
| `cablebox.yaml` | The cable catalogue: classes × lengths × sourced pack price. **Not** a layer and **not** an inventory - it says what a cable costs, never which cables exist |
| `manuals/raw/<stem>.md` | Docling transcripts - read-only, never edited |
| `manuals/<device_id>.md` | Normalized manuals in the fixed 7-heading format |
| `manuals/_template.md` | The 7-heading contract |
| `docs/FSH_LiveSetup.txt` | The Drehbank preset as pasted into its editor; authoritative for `setups/fsh_live.yaml` |
| `docs/h4midi/` | H4MIDI WC evidence: `ROUTER-BITS.md`, `FILTER-BITS.md`, `PROBES.md`, `README.md` (the raw exports were removed 2026-12-01) |
| `pricing/observations/`, `pricing/fx.yaml`, `pricing/queries.yaml`, `pricing/cablebox_queries.yaml`, `pricing/collection_map.yaml` | Committed price evidence, FX rates, query plans and mappings |
| `runbooks/example_desk.{md,html}` | The committed sample sheet; real rigs' sheets are gitignored |
| `tests/` | Stdlib `unittest` suites, one file per concern |

## The canvas (`web/`)

`web/` is the drawing layer, and the only part of the repository with a JavaScript toolchain. It is an
**app**, not a core CLI: nothing imports it, and the Python suite never needs it built.

| Path | Role |
| :--- | :--- |
| `web/package.json` | React 19 + `@xyflow/react` 13, built by Vite **5.4** from the committed lockfile (Node >= 20; the pin dates from a Node 21 machine, where Vite 6 refused to start) |
| `web/vite.config.js` | Dev server on 5173 proxying `/api` to `python viewer.py --api-only` on 8765; `build.outDir` is `web/dist` |
| `web/src/App.jsx` | The shell: the menu bar, the graph (machines at `node.layout`, cables from the model), the four-tab panel, the keyboard shortcuts, and the placement of a machine added from the palette |
| `web/src/menu.jsx` | The window's command bar and the shortcuts dialog - each entry runs an operation the app already has |
| `web/src/MachineNode.jsx` | One machine card: every class port as a socket, inputs left / outputs right, findings badge |
| `web/src/CableEdge.jsx` | One cable: it paints the path `routing.js` returns, plus severity or its colour token - it computes no geometry itself |
| `web/src/panels.jsx` | The four tabs: rig summary, device facts + settings form + colour, cable editor, findings + channel plan |
| `web/src/editing.jsx` | The **class-first** palette (type → brand → class → its units) and the right-click canvas menu; it groups nothing - `panels.classes` arrives ready from the model |
| `web/src/onboarding.jsx` | The device wizard: identity, categories, a ports table and the inventory name - it posts a class, then its unit |
| `web/src/classeditor.jsx` | The class form: identity, ports and `notes`, sent as one `PATCH /api/devices/{id}` with the fingerprint it was loaded with |
| `web/src/severity.js` | The one place a severity becomes a colour class or an icon |
| `web/src/routing.js` | Where a cable runs: pure geometry, no React and no colour. `laneOffsets` spreads the cables that share a corridor, `handlePoints`/`obstaclesOf` place the sockets and the cards, and `routeAll` routes the whole rig in one pass so no cable lands on another or is drawn through a machine. Derived per render, stored nowhere |
| `web/src/routing.test.mjs` | The route arithmetic, tested by `npm --prefix web test` (`node --test`, no dependency) - the bar a `.jsx` file could not have |
| `web/src/theme.css` | The palette: ink/line/paper, severity tokens, and the colour tokens a rig may choose |
| `web/src/styles.css` | Layout only; a `.js`/`.jsx` file hard-codes no colour |

`tests/test_canvas_contract.py` is the rule made mechanical: the frontend may not name a finding code, may not
branch on severity outside `severity.js`, and may not hard-code a colour.

## Generated, private or ignored

| Path | Why |
| :--- | :--- |
| `schemas/*.schema.json` | Generated by `schema.py`; a test fails on a hand edit |
| `docs/HANDOFF.md` | Generated by `handoff.py` from `PROJECT_STATE.md` |
| `runbooks/<setup_id>.{md,html}` | Generated by `runbook.py`; only the `example_desk` pair is committed |
| `web/node_modules/`, `web/dist/` | Installed and built by npm/Vite; `python viewer.py` serves `web/dist`, so build it, never edit it |
| `pricing/proposals/*`, `pricing/state.json`, `pricing/secrets.env`, `pricing/collection.proposal.yaml` | Derived or secret |
| `pricing/collection_map.local.yaml` | Private serial-to-unit overrides |
| `docs/*Synthcollection*.csv` | The owner's export: serial numbers and paid prices |
| `manuals/raw/_*` | Scratch OCR probes (real transcripts never start with `_`) |
| `pdfs_to_process/`, `.venv/`, `__pycache__/` | Local only |

## Documents

| Path | Role |
| :--- | :--- |
| `ARCHITECTURE.md` | The binding three-layer contract |
| `.clinerules` | Operating rules for an agent session |
| `ROADMAP.md` | Phases and their done-criteria |
| `PROJECT_STATE.md` | Session state: what is done, what is open, what is next |
| `docs/GENERATION.md` | Every generator command |
| `docs/PRICING.md` | Pricing policy, providers and politeness rules |
| `docs/COVERAGE.md`, `docs/COLLECTION.md` | Onboarding coverage and the collection-sheet workflow |
| `docs/mcp-cline-settings.json` | Template for the machine-local MCP entry |
| `.vscode/tasks.json` | The handoff commands as tasks: brief (session start), checkpoint (task end), check (staleness) |
| `docs/LAYOUT.md` | This page |
| `docs/START_HERE.md` | How to open a task: the ritual, the brief to paste, which file a task starts in |
| `docs/AUDIT.md` | The audit brief: paste it into a fresh, higher-reasoning window for a read-only check of seams and claims (findings, never edits) |
