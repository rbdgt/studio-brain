# Coverage ledger (`coverage.py`)

The ledger answers one question per owned item: **has it got a manual, a class,
and a unit — and what is the next action?** It is derived and read-only; it never
writes a device class, a manual or the inventory.

```
python coverage.py report          # table for every catalogued device + gaps
python coverage.py report --next   # what is closest to done
python coverage.py report --json   # for an agent
python coverage.py check           # exit 1 on a catalog/manual inconsistency
```

### One machine, one set of originals

The owner's PDFs live on **one** machine (`pdfs_to_process/` and `Y:\` are gitignored), so the
`pdf` column is only audited where the originals are. If the folder holds no PDF at all, the
absence is reported as a **note** and `check` stays green — it is a state of this checkout, not a
broken catalog. A PDF the catalog names but the folder lacks **while other PDFs are present** is
still an error, because that is a rename or a bad row. The note prints under `notes:` in
`report` and as `note: …` from `check`.

## Where status comes from

| Column | Evidence |
| :--- | :--- |
| `unit` | `inventory.yaml` units whose `device_id` matches (a device may have several) |
| `class` | `devices/<device_id>.yaml` exists |
| `manual` | `manuals/<device_id>.md` has frontmatter **and all seven `## n.` headings** |
| `raw` | `manuals/raw/<catalog raw stem>.md` exists |
| `pdf` | `pdfs_to_process/<catalog pdf>.pdf` exists |
| `next` | `done` / `ingest PDF` / `normalize` / `write class` / `add unit` / `needs manual` |

The `next` vocabulary is deliberately literal:

- `ingest PDF, then normalize` — a full manual is waiting in `pdfs_to_process/`.
- `normalize manual` — raw text exists, no normalized manual yet.
- `supplement only - full manual needed` — the PDF is an addendum/performance
  notes, not an owner's manual; do not write a class from it.
- `full manual needed (shared guide only)` — a shared family guide exists, but a
  model-specific section (e.g. the A/D analog inputs) is still missing.
- `class ready (not in inventory)` — a manual-only class, e.g. the H12MIDI PRO.
- `sheet row missing` — the catalog key no longer matches an owned row (sold/renamed).

## `catalog.yaml`

A reviewed **identity map**, not a layer and not a spec:

```yaml
devices:
  korg_wavestation_ex:
    sheet: "korg|wavestation ex"     # join key into the collection CSV
    family: wavestation
    manual: "manuals/korg_wavestation.md"   # shared family guide
    raw: "WSPlayersGuide_E"
    pdf: ["WSPlayersGuide_E.pdf", "WSEX_Owners_Manual.pdf"]
    notes: "Player's Guide covers the keyboard/EX hardware; the Version 3 Addendum covers EX software."
```

- `sheet` is normalised (`brand|model`, lower-case, whitespace collapsed).
- `manual` overrides the default `manuals/<device_id>.md` when models share a guide.
- `pdf` may be one name or a list; `raw` is a file stem.
- `needs_manual: true` keeps a supplement or an incomplete shared guide from being
  mistaken for a full owner's manual.
- A sheet row with no catalog entry appears under **unmapped owned rows** with a
  suggested snake-case id; it is never imported or given a class by guesswork.
- Unclaimed raw/PDF files are listed, so a forgotten ingest or a stray download is
  visible.

## What it does not do

- No writes to `devices/`, `manuals/`, `inventory.yaml` or the sheet.
- No spec is inferred from a file name; a class still needs a manual and the
  onboarding workflow in `ARCHITECTURE.md` §10 A.
- It does not replace `tests/test_device_classes.py`: that test still enforces
  schema line, `manual_ref`, seven headings and unique ids for every class.
