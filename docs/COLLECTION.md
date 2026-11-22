# The collection sheet and `inventory.yaml`

The owner's sheet (`docs/Synthcollection - Synths.csv`, exported from Google Sheets) is
the record of **units**: what exists, what was paid, what was spent on it, and when it
was bought. `inventory.yaml` is the model's copy of those facts. Nothing else reads the
sheet.

## What is imported

| Sheet column | Inventory field | Meaning |
| :--- | :--- | :--- |
| `Price` | `price_paid_eur` | what was actually paid for the machine |
| `Extra` | `price_extra_eur` | repairs, upgrades, other money spent on it |
| `Bought` | `price_paid_date` | `YYYY-MM-DD`, or `YYYY` when only a year is known |
| `In collection` + `STATUS` | filter only | only `TRUE` and not `SOLD` rows are imported |

The rig total uses **paid + extra**; the machine row shows both (`EUR 800 paid + EUR 20
extra`). Everything else in the sheet is ignored here: `MSRP`, `infl MSRP`, `REVERB`,
`2dehands`, `Marktplaats`, `Synthforum` and the suggested/starting offers are
**estimates**, and estimates belong to the device class through `pricing.py` — never to
a unit, never overwriting what you paid.

## The review gate

```
python collection.py report          # matched / no-class / sold: no writes
python collection.py import          # reads the CSV, writes pricing/collection.proposal.yaml
python collection.py apply --dry-run # shows every unit's old -> new
python collection.py apply           # writes inventory.yaml
```

- Only `price_paid_eur`, `price_extra_eur` and `price_paid_date` are written; comments,
  order and every other key survive.
- A row becomes a unit only through `pricing/collection_map.yaml` (`<brand>|<model>` →
  `unit_id`; a list for identical machines, assigned in the sheet's order) or an
  unambiguous exact match. A private `pricing/collection_map.local.yaml` (gitignored)
  may add `by_serial` and takes precedence; serials never enter the committed map.
  Anything else is reported as **ambiguous** and not imported.
- A row whose model has no `devices/<id>.yaml` is reported as a **gap**. A class is a
  manual-derived fact; the sheet cannot create one. `collection.py report` lists them.
- `SOLD` and `In collection = FALSE` rows are excluded; the model has no history of gear
  that has left the studio.

## Privacy

The raw CSV contains serial numbers and paid prices, so every `docs/*Synthcollection*.csv`
export is **gitignored** (a renamed download stays private too). The derived facts in
`inventory.yaml` are committed; serials are not. The proposal is also gitignored. Never
paste the CSV into a manual or a class.

## Google Sheets access — CSV only (owner decision)

There is **no live Google Sheets connection and none will be built**. The only
source is the local export `docs/Synthcollection - Synths.csv`: export/download the
sheet, save it there (any `docs/*Synthcollection*.csv` name stays gitignored), then
run:

```powershell
python collection.py report
python collection.py import
python collection.py apply --dry-run
python collection.py apply
```

No API key, service account, OAuth flow or network call is used by `collection.py`.
The raw CSV is gitignored; the derived facts in `inventory.yaml` are committed, and
the sheet is never written by any command.

## Which items still need a manual or a class?

`python coverage.py report` is the derived answer: every catalogued device with its
unit, class, normalized manual, raw transcript and PDF status, plus the unmapped owned
rows. `docs/COVERAGE.md` explains the vocabulary; `catalog.yaml` is the reviewed
sheet-key -> `device_id` map.
