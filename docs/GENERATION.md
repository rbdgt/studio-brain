# Generating things in Studio-Brain

Every artefact in this repo is produced the same way: **a source, a command, a check**. Nothing here is
hand-waved, and nothing here is a service - the only long-running process is the MCP server, and Cline starts it.

All commands run from the repository root. `python` means your interpreter; with the bundled environment use
`.\.venv\Scripts\python` instead.

## 0. Environment and the green bar

```powershell
python -m venv .venv
.\.venv\Scripts\pip install mcp pyyaml pydantic streamlit
.\.venv\Scripts\pip install docling        # PDF ingestion only
# or: uv sync                                 (uv.lock is committed)
```

Run this before and after generating anything:

```powershell
python validation.py --all --strict              # every rig; warnings fail, channel sharing stays info
python -m unittest discover -s tests -v          # the full suite
```

## 1. Quick reference

| I want to generate | Command | Writes |
| :--- | :--- | :--- |
| The five JSON schemas | `python schema.py` | `schemas/device.schema.json`, `inventory`, `setup`, `setup_layout`, `cablebox` |
| Raw text from a PDF manual | `python tools/ingest_manual.py path\to\manual.pdf` | `manuals/raw/<stem>.md` |
| A normalized manual | agent/human editing, see §4 | `manuals/<device_id>.md` |
| A device class (GUI) | `streamlit run app.py` | `devices/<device_id>.yaml` |
| A device class (by hand) | follow `devices/_example.yaml` | `devices/<device_id>.yaml` |
| A rig | copy `setups/_example.yaml`, edit | `setups/<setup_id>.yaml` |
| A printable build sheet | `python runbook.py --setup <id>` | `runbooks/<setup_id>.{md,html}` (`--stdout` to print) |
| The committed example sheet | see §7 | `runbooks/example_desk.{md,html}` |
| A validation report | `python validation.py --setup <id>` | stdout / `--json` |
| Cable prices (the cablebox) | `python tools/seed_cablebox.py discover` then `fetch` | `pricing/observations/cablebox.yaml` |
| A cablebox report | `python cablebox.py` (`--check`, `--json`) | stdout |
| A rig's view model (read-only) | `python graph.py --setup <id>` (`--json`, `--check`) | stdout |
| The canvas, built | `cd web; npm install` (once), `cd web; npm run build`, then `python viewer.py` | `web/dist` (gitignored), served on `http://127.0.0.1:8765` |
| The canvas, developing | `python viewer.py --api-only` **and** `npm --prefix web run dev` | browser on `http://127.0.0.1:5173` (Vite proxies `/api`) |
| A canvas check | `python viewer.py --check` | stdout: every rig builds, and the canvas is `built`, `not built` or `stale` (older than `web/src`) |
| A session handoff | `python handoff.py` (brief) / `--format md` (checkpoint) | stdout, or `--out docs/HANDOFF.md` |

## 2. JSON schemas (from `schema.py`)

The schemas are **generated**. Never hand-edit `schemas/*.json`; edit `schema.py` instead (the shared list **and**
the mirrored `Literal`, then regenerate), because the editor autocomplete and the validator must agree.

```powershell
python schema.py
```

Writes `schemas/device.schema.json`, `schemas/inventory.schema.json`, `schemas/setup.schema.json`,
`schemas/setup_layout.schema.json` and `schemas/cablebox.schema.json`.

Check: `tests/test_schema_generation.py` compares the checked-in files with a fresh export, so a stale schema fails
the suite. Every YAML points at one of them on line 1; `tests/test_device_classes.py` verifies those paths resolve.

## 3. Raw manual transcripts (PDF -> `manuals/raw/`)

```powershell
pip install "docling[easyocr]"          # once, for image-only PDFs (GPU OCR)
python tools/ingest_manual.py "pdfs_to_process/Some Manual.pdf"
python tools/ingest_manual.py "pdfs_to_process/Scanned Manual.pdf" --ocr
python tools/ingest_manual.py "pdfs_to_process/Scanned.pdf" --ocr --pages 1-3 --out manuals/raw/_probe.md
python tools/ingest_manual.py "pdfs_to_process/Big.pdf" --ocr --pages 1-40 --out manuals/raw/Big.md
python tools/ingest_manual.py "pdfs_to_process/Big.pdf" --ocr --pages 41-80 --out manuals/raw/Big.md --append
```

- One positional argument per PDF; the output name is the PDF stem: `manuals/raw/<stem>.md`
  (`--out` overrides it; a single PDF only).
- `--ocr` runs EasyOCR on CUDA by default (`--device auto|cuda|cpu`). `--pages 1-3` is a
  probe; `--append` lets a 270-page scan be ingested in chunks. Probes write a `_` file,
  which git ignores.
- Batches default to 8 / 2 / 4 (layout / table / OCR) for an 8 GB GPU; lower them if VRAM
  runs out, or `--scale 2.0` to render OCR pages smaller.
- `docling` and `easyocr` are **not** in `pyproject.toml` (they are heavy and GPU-bound).
  Install them when you need ingestion.
- `manuals/raw/` is **read-only source of truth**: never edit it during a studio query, only when normalizing.

## 4. Normalized manuals (`manuals/<device_id>.md`)

There is no script for this step - it is judgement work, guided by `manuals/_template.md`. Use **exactly these
seven headings**, in this order:

1. `## 1. Architecture & Signal Flow`
2. `## 2. Physical I/O & Electrical Specs`
3. `## 3. Sync, Clock & MIDI Routing Rules`
4. `## 4. MIDI CC & NRPN Reference Table`
5. `## 5. MIDI Implementation Matrix`
6. `## 6. Global Settings & Key Button Combos`
7. `## 7. Complete Manual Reference`

Rules: every CC/NRPN row and implementation-matrix row survives **verbatim**; merge Docling table fragments, strip
`<!-- image -->` artefacts and mojibake; drop TOC/legal/index boilerplate; frontmatter carries `device_id`,
`manufacturer`, `model`, `manual_version`.

Check the section skeleton:

```powershell
python -c "from pathlib import Path; t=Path('manuals/my_device.md').read_text(encoding='utf-8'); missing=[f'## {n}.' for n in range(1,8) if f'## {n}.' not in t]; print(missing or 'all 7 sections present')"
```

`tests/test_device_classes.py` also checks that every class's `manual_ref` resolves and keeps all seven headings.

## 5. Device classes (`devices/<device_id>.yaml`)

### Through the GUI

```powershell
streamlit run app.py
```

Create or edit a class in the form. Blocks the form cannot edit (`power`, `parts`, `part_settings`,
`configurable_settings`, `channel_model`) are **preserved verbatim** and shown read-only, and the output is
validated with `DeviceDefinition` before it is written. `tests/test_builder.py` proves the round-trip is lossless.

### Through the API (a machine arrives without an agent)

```text
POST   /api/devices                    {"identity": {...}, "ports": [...], "power": {...}?}  -> {"created": "<device_id>"}
GET    /api/devices/{device_id}        -> {"device_id", "identity", "ports", "notes", "preserved", "fingerprint"}
PATCH  /api/devices/{device_id}        {"fingerprint": "...", "notes": {...}}  -> {"changed": [...], "fingerprint": "..."}
```

`devicefile.new_device()` assembles the document through `builder` (so no block a form cannot edit is
invented or dropped), validates it with `DeviceDefinition` and writes `devices/<id>.yaml` on the shared
atomic path. It refuses: no manufacturer/model, **zero ports**, an id that cannot be a file name, an id
that already exists (never a `_2`), and any spec the schema rejects - and it writes only what it was
told, so CC maps, parts and per-port settings stay absent.

`devicefile.patch_device()` edits one in canonical form, which is what `PATCH /api/devices/{id}` serves:
it accepts **identity, ports and `notes`** only, re-reads every other block from the file (a CC map, a
part layout, a price band), refuses a class left with no ports or an id rename, and refuses the write
if a section it does not edit would come out different. It expects the `fingerprint` `GET` answered with:
a class changed meanwhile is a **409** with `{"reload": true}` rather than an undo of somebody's edit.
`rewrite()` / `--canonicalise` remain the way to re-render a class touched by hand.

### By hand or by agent

1. Copy `devices/_example.yaml` to `devices/<device_id>.yaml`; keep line 1 as
   `# yaml-language-server: $schema=../schemas/device.schema.json`.
2. Fill in only documented facts from `manuals/<device_id>.md`: ports, power, capabilities, control surface,
   MIDI, `configurable_settings` (options + documented default), `parts` + `part_settings`.
   A class never holds an active menu value. When the facts are in, canonicalise:
   `python devicefile.py --canonicalise devices` - a real class is exactly what `builder.render_device_yaml`
   produces, so line 1 stays its only comment (`tests/test_builder.py` fails otherwise).
3. Validate one file:

```powershell
python -c "import yaml; from schema import DeviceDefinition; DeviceDefinition.model_validate(yaml.safe_load(open('devices/<device_id>.yaml', encoding='utf-8'))); print('VALID')"
```

Validate every real class (underscore templates are skipped):

```powershell
python -c "import glob,os,yaml; from schema import DeviceDefinition; [DeviceDefinition.model_validate(yaml.safe_load(open(p,encoding='utf-8'))) for p in glob.glob('devices/*.yaml') if not os.path.basename(p).startswith('_')]; print('all VALID')"
```

**When the manual hides its option lists in screenshots** (a vendor app), capture the app pages and/or an exported
preset into `docs/<vendor>/`, then record the facts with `source: software` and link the evidence from that folder's
README. Never decode a vendor binary/blob into the class: the class says what is programmable, a setup says what is
programmed (see `docs/h4midi/` for a worked example).

Checklist: unique port ids; `manual_ref` resolves; lane ids unique; `parts:` filters reference declared lanes;
no invented CC numbers, connectors, TRS A/B or signal levels; ask the owner 3-5 questions about **physical**
quirks (jack types, revisions, polarity) - never about how a menu is currently set. Each answer goes in
`notes.cautions` when it bites ("a Type A adapter is silent here") or `notes.limitations` when it is a fact the
manual never states; the old `quirks_and_gotchas` list is refused, so a class cannot half-migrate.

## 6. Units and rigs (`inventory.yaml`, `setups/*.yaml`)

Adding a unit is one block in `units:`, and you no longer have to type it yourself:

```text
POST /api/units   {"device_id": "...", "unit_id": "...?", "label": "...?", "owned": true?}   -> {"created": "<unit_id>"}
```

`inventoryfile.add_unit()` requires the class to exist (a missing one is a **404**), derives
`<device_id>_<n>` unless you name the id, refuses a duplicate rather than suffixing, and inserts the block
**inside `units:`** - above the comment header that introduces `cables:` - then proves that only that
block changed before it rewrites the owner's file. The shape it writes:

```yaml
units:
  - unit_id: "cycles_2"
    device_id: "elektron_model_cycles"
    owned: false          # planning candidate until it physically arrives
```

The hand edit is still the fallback, and it is the only way to set `firmware`, `availability`, `notes` or a
paid price (which is owner data and comes from `collection.py`).

A rig starts from the template:

```powershell
Copy-Item setups/_example.yaml setups/my_rig.yaml
```

Then edit `setup_id`, `participants` (only the settings this rig changes), `connections`
(`from`/`to` are `<unit_id>.<port_id>`, plus `cable` and optional `gain_staging`), `timebase`,
`mode`. A controller's deployed assignments are rig data too: `participants[].controls` takes `bank`, `knob`,
`channel`, `cc` and optional `range` (with `label`), one entry per assigned knob. Keep the vendor's own config text
in `docs/` (the Drehbank's is `docs/FSH_LiveSetup.txt`) and let a test compare the two, so the setup cannot drift
from the hardware. Validate:

```powershell
python validation.py --setup my_rig
python validation.py --setup my_rig --json
python validation.py --all --strict
python validation.py --setup my_rig --allow-new-gear     # proposes unowned/unlisted gear, never writes
```

Underscore files (`setups/_example.yaml`, `setups/_example_desk.yaml`) are templates: `--all` and `list_setups`
skip them.

## 7. Build sheets (`runbook.py`)

Every sheet is written to **`runbooks/`**, named after its setup - one file per rig and format:

```powershell
python runbook.py --setup current_studio                 # -> runbooks/current_studio.md
python runbook.py --setup current_studio --format html    # -> runbooks/current_studio.html
python runbook.py --setup fsh_live --stdout               # print it, write nothing
python runbook.py --setup fsh_live --no-appendices        # body only - a one-page field guide
python runbook.py --setup fsh_live --sections patch,set   # only those parts, in the sheet's own order
python runbook.py --setup fsh_live --out D:\print         # another directory, same file name
python runbook.py --device elektron_octatrack_mk2        # a machine card: every option, default and grade
```

`--device` is the other half of the sheet: a **class** document, not a rig document. It lists every menu option with
its documented factory value (`—` when the manual prints none), its grade (`rig_critical`/`safety`/`setting`), its
provenance, all ports and power — the exhaustive list a rig sheet deliberately does not repeat (`ARCHITECTURE.md`
§10 F). It prints to stdout and **writes nothing**, so the one-file rule below still holds.

`--out` names a **directory**, never a file: the name always comes from `setup_id`, so nobody invents
`build-sheet-final-2.html` and a rig's sheet is always in the same place. The folder is gitignored except for
the template rig's sample (below); a real sheet is one command away, so it is never committed.

A sheet can print **some parts only**. `--sections` takes any of `need`, `patch`, `set`, `power`, `channels`,
`controls`, `trouble`, `notes` - comma-separated, in any order, because the parts always print in the sheet's own
order - and `all` (or no flag) means the whole sheet. An id that does not exist is **refused by name**, listing the
valid ones; a sheet that is quietly missing a section nobody mentioned is the failure that wastes a trip to the room.
Numbering and lettering never move: a sheet printing only the controller maps still says **Appendix C**.
`--no-appendices` is the older all-or-nothing switch and equals `--sections need,patch,set`. Both renderers take the
same list (`render_markdown(book, sections=...)`, `render_html(book, sections=...)`), and the ids live in one place,
`runbook.SECTIONS`, which the viewer query and the canvas checkboxes send too - so the CLI, the page and the app can
never disagree about what a section is.

The sheet is a **field guide**, not a state dump: assume the person knows the gear.

1. **What you need** - the machines with their roles and price, then the cable table (`Cable | Qty × price |
   Total`), then one total line and the "To acquire" note. Both tables use the same fixed column grid, so `Total`
   sits under `Price`; columns stay even when a price is unknown, so a printed sheet has room to write. An unowned
   unit is marked `not owned yet`.
2. **Connect it in this order** - the one place a route is written, in human names (`Octatrack MIDI OUT → H4MIDI
   MIDI IN 1`), clock chain master-first, cable type inline, one checkbox per cable. Only faults earn an
   `attention:` line.
3. **Set these machines** - one full-width card per device, last. Device-global values are grouped by menu path;
   per-track/per-channel values become a matrix, **one table per lane kind** (audio tracks and MIDI tracks are
   separate), so both channel columns are simply `CHANNEL` and the lane names carry the direction. An empty cell
   means "left at its default". Only what the rig sets is printed; documented defaults fold into "leave as is" and
   undocumented ones into "not set and no documented default". A programmable router is just another card (preset,
   routes, port names, inactive filters in the leave-as-is line) and sorts first, because nothing passes until its
   preset is right. Names come from the setting's optional `label:` (panel text: `48V`, `-20 dB`, `USB 1/2`, `AB`,
   `CD`), then the last menu segment, then the id.

Every HTML table gets a column grid keyed by its column count, so two tables with the same number of columns share
their column boundaries across the document (`Total` under `Price`, Appendix A aligned with Appendix B). Matrices use
their own family - the lane column is pinned to 28% and the remaining columns split the rest - so a two-column MIDI
matrix lines up with a five-column audio matrix. Roles in the setups are kept short on purpose so a row stays on one
line, and a cable or adapter is named once as an object (`MIDI Type A adapter`), never once per direction.

Prices are **two-tier** and never invented:

```yaml
# devices/<class>.yaml - an estimate, only for gear you do not own
economics: {market_status: in_production, msrp_eur: 899, typical_used_range_eur: [400, 600]}

# inventory.yaml - what this machine actually cost
- {unit_id: octatrack_1, device_id: elektron_octatrack_mk2, owned: true, price_paid_eur: 1100}

# setups/<setup_id>.yaml - cables have no device, so their prices live with the rig
costs: {currency: EUR, cables: {"TRS 1/4": 6, "5-pin DIN": 4}}
```

A paid price wins; otherwise an in-production model shows its MSRP, a discontinued one its used range (a coarse
`price_tier` is named but never summed). The total splits `paid` from `to acquire`, adds the cables, and says how
many lines are still unpriced; with no prices at all it prints "No prices recorded yet."

Appendices carry the reference load: **A** power and adapters in one notation - volts/amps first, the supply model in
brackets (`12 V DC / 2 A (Elektron PSU-3c)`), polarity and the `unit_id` for YAML cross-reference; **B** channel plan,
a *receive* map - who answers each channel (send-only lanes stay on their machine card, controller sends in appendix
C, because a send cannot collide); **C** controller maps, two columns per bank; **D** troubleshooting (a two-minute
check, then faults, then a separate "legal, deliberate" block for info findings); **E** setup notes and provenance.
`--no-appendices` prints sections 1-3 only; `--sections` prints exactly the parts it names.

Print with the browser: open the HTML, **Ctrl+P -> A4 -> Save as PDF**; no PDF library is involved.

Over HTTP the same selection is a query parameter - `GET /api/setups/<id>/runbook.html?sections=patch,power`
on both formats, an unknown id answered with **400** - and the canvas does not hard-code the tick list: **Rig › Build
sheet…** opens a dialog whose checkboxes come from `panels.runbook_sections` in the graph payload, so the page offers
exactly what `runbook.SECTIONS` defines (all ticked by default; *Open the page* prints it, *Download .md* saves it).
Nothing is remembered: the choice belongs to that click, and an empty selection is refused in the dialog because the
server reads "no sections" as "all of them".

Over MCP: `get_setup_runbook(setup_id, format="markdown", sections="patch,power")` returns the same text without
writing anything, and reports the `sections` it printed. A code change needs a server restart before the tool list
changes.

Regenerate the committed sample (the template rig):

```powershell
python runbook.py --setup setups/_example_desk.yaml
python runbook.py --setup setups/_example_desk.yaml --format html
```

`tests/test_runbook.py` compares `runbooks/example_desk.{md,html}` with a fresh render, so the format cannot
drift silently - the committed generated pair *is* the format reference.

## 8. Session handoff (`handoff.py`)

A context window ends mid-task more often than at a clean boundary, so the handoff is generated from the
repository instead of written from memory:

```powershell
python handoff.py                                     # ~15-line resume brief
python handoff.py --format md --out docs/HANDOFF.md   # full checkpoint (gitignored)
python handoff.py --no-tests                          # skip the suite to answer in a second
python handoff.py --check                             # exit 1 when the checkpoint is missing/stale
python handoff.py --install-hook                      # post-commit refresh (machine-local, optional)
```

It reads `PROJECT_STATE.md` (section 7 status items, section 9 next step), validates every real setup, runs the
suite by default and lists uncommitted paths, so a fresh session starts from facts rather than recollection. Three
more lines answer "where are we" without opening a file: **Checkpoint** (is `docs/HANDOFF.md` fresh?), **Coverage**
(`coverage.build_ledger` + `next_row`: done/total, next item, owned rows with no class - "unavailable" on a clone
without the gitignored collection sheet) and **Prices** (catalogue classes/offers and oldest check, plus stale or
unsourced class estimates).
A checkpoint written with `--out` states in its own header that this run wrote it (`Checkpoint file: fresh - written
<time> (HEAD ...)`), because repeating the pre-write verdict would stamp a regeneration that was actually needed as
STALE and contradict `--check` a second later. A brief printed to a terminal still reports the file on disk, and
`--check` remains the arbiter of what is on disk.
`docs/HANDOFF.md` is derived - edit `PROJECT_STATE.md`, then regenerate. The ladder (50% = check fit, 70% = write
the checkpoint, 85% = stop coding) lives in `.clinerules` rule 8 and in `handoff.PROTOCOL`, and a test keeps the
two in step.

**Nothing fires automatically.** `--check` is the guard: it compares the checkpoint's timestamp with every file it
summarises (`PROJECT_STATE.md`, `inventory.yaml`, `cablebox.yaml`, `devices/*.yaml`, `setups/*.yaml`) and warns when
the tree is dirty while section 7 records no open item. The `--install-hook` post-commit hook is per-clone (git does
not version hooks) and never blocks a commit; `.vscode/tasks.json` gives the same three commands one keystroke each.
A checkpoint is only as good as `PROJECT_STATE.md`, so a thread that never becomes a §7 item cannot be recovered by
any generator - record it as the work starts.

## 9. MCP server

- The server speaks **stdio**; Cline launches it. The template lives in `docs/mcp-cline-settings.json` and is
  copied into Cline's machine-local MCP settings.
- Update `command` and `args` to your checkout: the committed template still shows `C:\Programming\studio-brain`.
- Restart the server after any code change - tools are registered at startup, so a new tool is invisible until the
  process is relaunched.
- Verify with `get_studio_overview` (expect `active_setup: current_studio` and the units listed in `inventory.yaml`).
- Tools: overview, inventory, device profile, list/get setup, effective settings, validation, build sheet.

## 9.1 The canvas (`viewer.py` + `web/`)

```powershell
python viewer.py --check                 # every rig builds; does web/dist exist?
cd web; npm install                      # once (Node >= 20; Vite is pinned to 5)
cd web; npm run build                    # -> web/dist
python viewer.py                         # http://127.0.0.1:8765 ("/" serves web/dist)
```

`npm --prefix web install` looks like the same thing and is not: npm resolves the **install root from
the working directory**, so from the repository root it fails with `ENOENT … path <repo>/package.json`
(measured 2026-12-08). `npm --prefix web run build` is unaffected, because a script runs in its own
project - the install is the one command that must be run inside `web/`.

- **The first run needs a build.** `web/dist` is gitignored, so a clone has no page until it is built: the CLI prints
  `viewer: the canvas is not built - run: ...`, `/` serves a short page carrying the same command (503, while
  `/api/*` keeps answering), and `--check` reports `built`, `not built` or `built but stale` (a build older than
  `web/src`). A missing or stale build is a warning, never a refusal - the API never depends on it.
- **Two processes while developing:** `python viewer.py --api-only` (API on 8765) and
  `npm --prefix web run dev` (Vite on 5173, proxying `/api`). No CORS, one origin in production.
- **`viewer.py` is a passthrough for reads.** `/api/setups/<id>/graph` returns exactly `graph.build_graph()`;
  `/api/link-ok` returns exactly `port_link_ok()` asked with the rig's resolved settings. Every **write** is an
  *operation* the server applies to the rig it has just loaded (`setupfile.add_connection`, `remove_participant`, ...),
  never a document the browser composed - so the canvas can never become a second source of truth, and a stale tab cannot
  overwrite an edit made elsewhere. `tests/test_viewer.py` proves the reads by comparing the payload with the function it
  wraps, and the writes by comparing the file on disk.
- **The drawing layer judges nothing.** `tests/test_canvas_contract.py` fails if `web/src` names a finding code, branches
  on severity outside `severity.js`, or hard-codes a colour - so a finding can only appear because the view model already
  put it there. It also fails if the canvas calls an endpoint the viewer does not serve, or writes anything but layout,
  connections, participants and settings.
- **The panel is the left column, in four tabs**: **Rig** (summary, clock, a **To buy** line, machines to acquire, the
  cable pick list with its own total), **Device** (the selected machine, its findings and the editable settings form),
  **Cable** (the selected cable, its findings, type/length editor and colour) and **Findings** (the rig's findings and
  the readable channel plan). The counts sit in the header, always visible, and open the Findings tab; a click on the
  bare canvas clears selection, verdict and context menu. The pre-tab panel held the same content as one long scroll,
  which hid exactly the things a rig needs at a glance. **To buy counts machines and sums cable euros only** - a
  machine's price is an estimate or a range and is never totalled - and while `inventory.yaml` has no cable rows the
  cable line reads `nothing on the cable shelf yet, so every run is a buy` (item 48f).
- **The window's commands live in a menu bar**, not as buttons in the panel: **Rig** (New rig, Add device, Runbook,
  Download `.md`), **Edit** (Undo, Redo, Remove selected, Clear selection), **View** (the four tabs, Fit the rig) and
  **Help** (keyboard shortcuts). Every entry calls an operation the app already performs; moving a command here removed the
  duplicate control from the panel, which is what keeps the panel state-only. The same operations have shortcuts -
  `Ctrl+Z` / `Ctrl+Shift+Z`, `Ctrl+Shift+A`, `1-4`, `F`, `Delete`, `Esc`, `?` - documented in the Help dialog and
  ignored while a form field has focus.
- **A rig can be started from the canvas.** `Rig → New rig…` asks for a name and sends `POST /api/setups`;
  `setupfile.new_rig()` derives the `setup_id` from the name (`Studio B` -> `studio_b`), refuses a clash instead of
  inventing a `_2` (ids are quoted in prose, so a silent suffix would make those references wrong), writes an **empty**
  `setups/<setup_id>.yaml` through the schema and the atomic path, and never opens `inventory.yaml` - creating a rig is
  not the same act as making it the active rig in the room. An empty rig is legal (ARCHITECTURE §5); a *write* that
  would empty a rig which had machines is refused, so a bug cannot wipe one. The canvas's empty state offers the same
  command, which is how a fresh install reaches its first rig.
- **A machine the inventory does not know yet can be onboarded from the canvas.** `Add device → Not in the list? Add a
  machine…` (or `Rig → Add a machine that isn't listed…`) opens a wizard: manufacturer + model, categories, a ports
  table and the inventory name. It sends `POST /api/devices` and then `POST /api/units`, re-renders, and says which
  `unit_id` was added - so the machine is in the palette immediately. Every option list comes from
  `GET /api/vocabulary`, which reads `schema.py`: the form cannot offer a connector the writer would refuse. A refusal
  (no ports, a taken id, an id that cannot be a file name, an unknown class) comes back **into the dialog** as text, and
  a class that was created while its unit failed is remembered, so pressing *Add machine* again adds only the unit. It
  writes no `power`, no CC map, no parts and no settings: absence means "not stated", and enrichment stays the builder's
  job.
- **A class can be edited from the canvas** (item 106c). Device tab → `class <device_id>` → **edit class**
  opens `GET /api/devices/<id>`: the identity, a ports table and the class's `notes`, with every other
  block — `parts`, `part_settings`, `configurable_settings`, a price band — **named as kept verbatim**,
  never handed to the browser. Saving is one `PATCH` carrying the **fingerprint the form was loaded
  with**, so a class edited meanwhile answers **409** (`hint.reload`) instead of undoing that edit; the
  canvas then re-reads the rig, because a renamed port or a corrected model is drawn from the class.
  Only the sections that actually changed are sent, a port row keeps every key the class had
  (`pair_with`, its own note), and a save with nothing changed is disabled rather than sent.
- **A rig can be copied, renamed and deleted.** `Rig → Duplicate rig…` / `Rename rig…` / `Delete rig…` send
  `POST /api/setups/<id>/duplicate`, `POST /api/setups/<id>/rename` and `DELETE /api/setups/<id>`, all through
  `setupfile.duplicate_rig` / `rename_rig` / `delete_rig`. A **duplicate** copies the rig *and* its layout, labels it
  `<name> copy` by default and opens it; it is never made active. A **rename** moves three files and one pointer: the rig
  file, `setups/<id>.layout.yaml` (its `setup_id` line rewritten, not re-rendered) and `inventory.active_setup` when it
  named this rig (one rewritable line, re-parsed through `Inventory`); the derived sheets carrying the old id are
  removed, and a name whose slug is the current id is a relabel that moves nothing. A **delete** removes the rig, its
  layout and its sheets and **clears** `active_setup` (`null`), so an active id never names a file that is gone. A target
  id that already exists is refused, never suffixed; a rig that is not on disk is a **404**
  (`setupfile.RigNotFound`). Prose is **not** rewritten - setup ids are quoted by hand in `PROJECT_STATE`, the handoff
  and past sheets, so correcting those references stays the owner's edit.
- **Positions and colours are saved beside the rig.** Dragging a machine sends `PUT /api/setups/<id>/layout` with every
  node's position; choosing a swatch sends one `device_colors`/`cable_colors` token; and adding a machine places it at
  the centre of the visible canvas and saves that one position at once. `viewer.write_layout()` reads the
  stored layout, merges the change under a lock, builds `schema.SetupLayout` and writes `setups/<setup_id>.layout.yaml`
  through `setupfile.atomic_write`, so the hand-curated rig file is never opened and a colour click cannot erase a
  position. A stored entry for a machine or cable the rig no longer has is dropped on that save - presentation follows
  the rig, so an add-then-undo cannot leave a position behind forever. `graph.py` overlays a stored position on the
  derived layout, carries the tokens as `node.tone`/`edge.tone`, and ignores an unknown id, an unreadable file or
  another rig's file; `validation.py`, `runbook.py` and the MCP tools never read it (`tests/test_canvas_layout.py`
  asserts the report and the sheet are byte-identical with a layout present). A colour is a **token** from
  `schema.TONE_TOKENS`, never a hex in the app: `web/src/theme.css` maps it, and a finding's severity still wins on an
  error cable. A layout file is **not a rig**: `validation.is_setup_file()` is the one place that decides, and the CLI,
  the handoff and the catalogue use it.
- **A legal drop saves itself.** The dragged socket is judged by `/api/link-ok`; a legal pair is written through
  `POST /api/setups/<id>/connections` with the cable **type inferred from the catalogue** (`cablebox.infer` reads each
  class's own connectors, signal and MIDI wiring, and only considers one-to-one classes - an insert Y-cable matches a
  TS/TRS pair on paper and is a different cable) and **no length**, because a length nobody measured must not be priced.
  An illegal pair is refused and never written. Click the cable for the editor: type and length (one-click 60 cm) through
  `PATCH .../connections/{id}`. Clicking a machine offers removal, with the cable cascade confirmed first, and undo/redo
  sits beside the rig select.
- **A removal is never refused.** Deleting a cable or a machine writes through `setupfile.remove`: still atomic, still
  stale-checked, but without the no-new-error guard, because fewer cables cannot make a rig impossible - and being unable
  to unplug the cable that caused a warning is the worst possible behaviour.
- Every write answers with the whole graph plus `revision`/`can_undo`/`can_redo`, so the canvas never composes rig state;
  a refusal carries a `hint` (`{"cascade": true}`, `{"as_planning": true}`, `{"reload": true}`) instead of a finding code,
  and the UI acts on it. Still out: editing a participant's role.
- **A cable's route is computed once, in `web/src/routing.js`** (item 64d). Two cables between the same machines used to
  draw on top of each other, because every edge asked the library for a smoothstep of its own. `laneOffsets` now groups
  the cables of a **corridor** - a pair of machines, in either direction - orders the members by cable id and spreads
  them `LANE_GAP` apart, and `routeCable` turns one into an orthogonal path: out of the socket, along its own lane, into
  the socket opposite. Lanes are **derived per render and never stored**, because where a cable sits is presentation and
  `setups/<id>.layout.yaml` stays the only file on disk that says how a rig is drawn. Corner rounding moved with the
  geometry, so `CableEdge.jsx` holds no path of its own and the contract test can assert that one home exists.
  **The rig is routed in one pass, never cable by cable** (`routeAll`): two cables that each dodge a machine are
  perfectly happy to end up on the same line, so the shell measures the drawn cards (`obstaclesOf`: the browser's
  `measured`, the model's `nodes[].size` while the first frame is unmeasured), places the sockets (`handlePoints`, from
  the port's row - which is why `CARD_HEADER`/`SOCKET_ROW` are mirrored in JS), and routes in cable-id order, each cable
  avoiding the cards *and* the ink already laid down. A channel is *chosen* with clearance (`MARGIN`) but a route is
  *judged* against the cards themselves, because a socket sits a few pixels outside its own chassis and an inflated
  rectangle would refuse every route it could ever take. Candidate shapes are, in order: the cable's own lane, another
  vertical channel (plus a lane either side), and a detour - out, up to a free band, across, back in - which is the only
  shape that can carry a cable right-to-left across a column of machines. Crossing a chassis beats sharing ink only as a
  last resort, and a route with nothing free is drawn anyway: nothing may leave a rig undrawable. A `bidir` socket has a
  handle on **each** side, so which one a cable uses is the cable's decision, not the socket's.
  **Measured on the real rigs** (a throwaway pass over `graph.py`'s model, 2026-12-12): `fsh_live` went from 4 cables
  drawn through a card to 0, and `fsh_live_2` from 14 to 0; shared ink fell from 11 to 7 pairs on `fsh_live_2` (that rig
  is hand-dragged into two dense columns, and its remaining pairs are cables that must enter the same column).
- **The palette is class-first** (item 110). `graph._classes()` hands the canvas every class in `devices/` with the
  units that exist for it, so the list reads type → brand → **model** → its units. A class nobody owns yet is
  browsable and gets a first unit from the palette (`POST /api/units`, then the participant); a unit already in this
  rig stays listed and disabled (`in_rig`) instead of vanishing, because "both Drehbanks are here" is information.
  The grouping is made in the model - the palette draws it and joins nothing, which is what stops the two layers
  being conflated again - and each class header carries the same **edit** affordance the Device tab has (item 109).
- **The frontend has its own bar, and it is still not the Python one.** `web/dist` is gitignored and generated; a change
  to `web/src` is verified by `npm --prefix web run build` and the contract test, never by hand-editing the build output.
  Anything with arithmetic in it also gets `npm --prefix web test`, which runs `node --test` - Node 20+ ships the runner,
  so this adds no dependency. `web/src/routing.test.mjs` is the first such file, and it exists for a reason: geometry in
  a `.jsx` file cannot be tested at all, so the route moved into a pure module to have a bar.

## 10. Order of operations

```
PDF            --tools/ingest_manual.py--> manuals/raw/<stem>.md
raw            --normalize (7 sections)-> manuals/<device_id>.md
normalized     --write the class-------> devices/<device_id>.yaml
class          --add the unit----------> inventory.yaml
inventory+class--write the rig---------> setups/<setup_id>.yaml
setup          --validation.py---------> errors / warnings / info + channel map
setup          --runbook.py------------> printable build sheet
schemas        --schema.py-------------> schemas/*.json (checked by tests)
```

Each arrow is one-way. A spec belongs to the class, a value to the setup, existence and ownership to the
inventory - never the other way round.

## 10.1 Prices (pricing.py)

```
class + queries.yaml --pricing.py quote----> pricing/observations/<id>.yaml (committed evidence)
observations         --aggregate------------> pricing/proposals/<id>.yaml (gitignored, review)
proposal             --pricing.py apply------> devices/<id>.yaml economics (+ source/date/basis/sample)
```

```powershell
python pricing.py quote  --device elektron_octatrack_mk2            # fetch politely, write a proposal
python pricing.py quote  --device elektron_octatrack_mk2 --offline  # ledger only, no network
python pricing.py report                                            # ages, sources, stale rows
python pricing.py apply  --device elektron_octatrack_mk2 --dry-run  # show the diff
python pricing.py apply  --device elektron_octatrack_mk2            # the explicit review gate
```

Rules that are not optional (see `docs/PRICING.md`): robots.txt is checked before every
request, hosts have a minimum interval and a 25-request default budget, three 403/429s
block a host for a day, and the ledger is committed so a second run inside the TTL makes
no request. A number without `price_source`/`price_checked` is reported as
`PRICE_UNSOURCED`, one older than 180 days as `PRICE_STALE` - both **info**.

`pricing/secrets.env` is gitignored; start from `pricing/secrets.env.example`. A missing
token disables that provider only, and `apply` never touches `price_paid_eur`.

## 10.2 Collection (collection.py)

The owner's collection sheet is the record of **units**: what exists, what was paid,
what was spent on repairs, and when it was bought. It feeds `inventory.yaml`, never a
device class or a setup.

```
owner's sheet --collection.py import--> pricing/collection.proposal.yaml (gitignored)
proposal     --collection.py apply----> inventory.yaml (price_paid_eur / price_extra_eur / price_paid_date)
```

```powershell
python collection.py report                 # matched / no-class / sold, no writes
python collection.py import                 # re-read the CSV, write the proposal
python collection.py apply --dry-run        # show the exact unit diff
python collection.py apply                  # the explicit review gate
```

- **Source:** `docs/Synthcollection - Synths.csv` (Sheets export, utf-8-sig). The raw
  file carries serial numbers and paid prices, so it is **gitignored**; only the derived
  inventory facts are committed.
- **Columns read:** `Brand`, `Model`, `Serial`, `Price` (paid), `Extra` (repairs),
  `Bought`, `In collection`, `STATUS`. Sold / not-in-collection rows are excluded.
- **Matching:** `pricing/collection_map.yaml` maps `<brand>|<model>` to a `unit_id`, or a
  list for identical machines, assigned in the sheet's order. A private
  `pricing/collection_map.local.yaml` (gitignored) may add `by_serial` and wins; serials
  never enter the committed map. No map + more than one plausible unit = ambiguous,
  never imported. A row with no device class is reported as a **gap**.
- **Writes only** `price_paid_eur`, `price_extra_eur`, `price_paid_date`, preserving
  comments and order. The rig total uses paid **+ extra**; the machine row shows both.
- **Read-only access to Google Sheets** is not wired yet. Options: export a CSV (current
  route), publish a read-only CSV, use a Sheets API key with link-viewer, or share the
  sheet with a service account as Viewer (true least privilege; needs `google-auth`).
  Credentials belong in `pricing/secrets.env`; no link or token is ever committed.

## 10.3 Coverage (coverage.py)

```
owner's sheet + catalog.yaml + devices/ + manuals/ + pdfs_to_process/ + inventory.yaml
        └── coverage.py report ──> one status line per owned item (read-only)
```

```powershell
python coverage.py report          # everything, with gaps
python coverage.py report --next   # closest to done first
python coverage.py report --json
python coverage.py check           # exit 1 on a catalog/manual inconsistency
```

`check` audits the `pdf` column only where the originals live: a checkout with no
`pdfs_to_process/` prints one note and stays green, while a PDF the catalog names but the
folder lacks - when other PDFs are present - is still an error (`docs/COVERAGE.md`).

Status is file evidence, not memory: `devices/<id>.yaml`, `manuals/<id>.md` with
frontmatter + all seven headings, `manuals/raw/<raw>.md`, `pdfs_to_process/<pdf>.pdf`,
and the units in `inventory.yaml`. `catalog.yaml` is the reviewed sheet-key -> `device_id`
index; `needs_manual: true` marks a file as a supplement (addendum/performance notes)
rather than a full owner's manual. See `docs/COVERAGE.md`.

## 11. If something goes wrong

| Symptom | Fix |
| :--- | :--- |
| `ModuleNotFoundError: docling` | `pip install docling` - it is deliberately not in `pyproject.toml` |
| CUDA out of memory during ingestion | lower `layout_batch_size` / `table_batch_size` at the top of `tools/ingest_manual.py`, or install a CPU build of docling |
| `schemas/... is stale or hand-edited` | `python schema.py` |
| `runbooks/example_desk.md is stale` | run the regeneration command quoted in the failure message (`python runbook.py --setup setups/_example_desk.yaml`, then the same with `--format html`) |
| MCP tools missing or stale | fix the paths in Cline's MCP settings, then restart the server |
| `no proposal for <id>` | run `python pricing.py quote --device <id>` first |
| `proposal is 'insufficient'` | below 5 observations / 2 sources - add a provider or a query, never hand-write a number |
| `robots.txt forbids ...` | that path is off-limits; use the provider's allowed page, do not add a bypass |
| `REVERB_TOKEN is not set` | fill `pricing/secrets.env` (gitignored) or `setx REVERB_TOKEN` |
| `setup 'x' not found` | pass `--setup setups/x.yaml`, or the setup id, and check `--root` |
| A `_` file seems ignored | by design: underscore means template, skipped by `--all` and `list_setups` |
| `python` is not the venv | use `.\.venv\Scripts\python`, and quote paths that contain spaces |
