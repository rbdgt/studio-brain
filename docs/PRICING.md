# Pricing: sources, rates and the review gate

`pricing.py` collects **estimates** for device classes, never facts. It writes a
proposal; only an explicit `apply` changes `devices/<id>.yaml`, and no pricing
command ever writes `inventory.yaml` or `price_paid_eur`.

## Sources and what each one is allowed to supply

| Source | Basis | TTL | Requests |
| :--- | :--- | :--- | :--- |
| Thomann product page (`itemprop="price"`) | `retail_current` | 7 d | 1 page per model |
| Thomann B-stock page | `open_box` | 7 d | 1 page per model |
| Wayback CDX + one snapshot of the same URL | `msrp_historical` | 30 d | 2 requests per model |
| Sound On Sound review page (curated URL) | `msrp_historical` | 90 d | **not wired yet** - Wayback of the same URL works today (P6) |
| Reverb API (personal token) | `used_asking` | 1 d | 1 search per model |
| eBay Browse API (client credentials) | `used_asking` | 1 d | 1 search per model |
| Marktplaats `/q/<term>/` | `local_asking` | 1 d | page 1 only |
| 2dehands `/q/<term>/` | `local_asking` | 1 d | page 1 only |
| Synthforum `MP Aanbod` (`/forums/33/`) | `local_asking` | 1 d | page 1 only |
| VintageSynth | **none** - alias/reference only (it links out to Reverb) | 90 d | 0 price requests |
| Frankfurter (`api.frankfurter.dev`) | FX at `observed_at` | 1 d | 1 request per run |

**Never fetched:** Marktplaats/2dehands `/lrp/api/*` and `/search?q=*` (robots), any
eBay HTML (robots point to the API), search-result pages beyond page 1, or a
`Crawl-delay` more often than it allows.

## Rate discipline (the access-preservation rules)

- `robots.txt` is read once per host per run, cached 24 h, and every URL is checked
  with `urllib.robotparser` **before** the request. A denial is an error, not a retry.
- Per-host minimum interval, serial only: SOS 30 s, Thomann 10 s, classifieds/forum
  10 s, archive.org 5 s, APIs 1 s.
- Global `--max-requests` (default 25) and `--budget-seconds`; `--deep` is opt-in.
- Three consecutive 403/429 on a host stops that host for 24 h
  (`pricing/state.json`, gitignored).
- Every observation is written to the committed ledger, so a second run inside the
  TTL makes **zero** requests (`--refresh` overrides it). The ledger, not a cache
  directory, is the shield.

## The review gate

```
python pricing.py quote --device elektron_octatrack_mk2     # network, writes a proposal
python pricing.py report                                     # ages, sources, unpriced lines
python pricing.py apply --device elektron_octatrack_mk2      # prints a diff, asks --yes
```

`quote` prints one line per field and writes `pricing/proposals/<id>.yaml`
(gitignored). `apply` refuses `insufficient` or `conflict` proposals, refuses a
proposal older than its TTL, touches only these keys, and preserves every other
line and comment:

`msrp_eur`, `typical_used_range_eur`, `market_status`, `price_source`,
`price_checked`, `price_basis`, `price_sample`.

## Accuracy rules

- New / open-box / used are separate buckets; B-stock never enters a used median.
- The model token must appear in a listing title; `stand`, `decksaver`, `case`,
  `cover`, `kabel`, `kapot`, `defect`, `onderdelen`, `ruil`, `gezocht` are rejected.
- Median + p25-p75, at least 5 observations across at least 2 sources; otherwise
  `insufficient` - never a number.
- Source medians more than 60 % apart → `conflict` → no apply.
- Currency converted at the observation date, not today.
- `market_status` is proposed with evidence; one 404 never flips it.

## Credentials

Copy `pricing/secrets.env.example` to `pricing/secrets.env` (gitignored) and fill
it in, or set the variables in the environment (`setx REVERB_TOKEN "..."`); the
environment wins. A missing credential disables only that provider. Tokens are
never written to the ledger, a proposal, a sheet or a log.

## Cable prices: the cablebox (implemented 2026-11-23)

`cablebox.yaml` is a **catalogue**, not an inventory: cable classes, the lengths each is
sold in, and a sourced price per length. `price_eur` is the price of one **pack** and
`pack_size` says how many cables that buys, so the sheet divides before it prices a line.

Owner policy: **minimum 30 cm**; **TS is the default audio cable, TRS only where a link
is named balanced/stereo**; **insert cables are TRS on the single end and always 2x TS on
the split ends**; **ADAT optical includes long runs**; **store brand acceptable**;
**Thomann primary**, with a `bax_price_eur` note only when a BAX price is known to be
lower (none yet - BAX still returns a block page); no curated product URLs.

How a price gets in:

```powershell
python tools/seed_cablebox.py discover     # page 1 per product family -> candidates
python tools/seed_cablebox.py fetch        # product pages -> pricing/observations/cablebox.yaml
python cablebox.py --check                 # validate the reviewed catalogue
python cablebox.py                         # classes, lengths and per-cable prices
```

`tools/seed_cablebox.py` reads `pricing/cablebox_queries.yaml` (search terms and filters,
never prices and never curated URLs), reuses **`pricing.py`'s polite client** (robots.txt
with wildcard support, Thomann's 10 s interval, a request budget, a 24 h breaker), skips
anything already observed inside its 7-day TTL, and writes one observation per product
page. Folding observations into `cablebox.yaml` is a **reviewed edit** - the catalogue is
the reviewed artefact, exactly like an applied price proposal, and
`tests/test_cablebox.py` fails when a catalogue row drifts from its observation. Writes
are per product, not per model: a pack price is never silently divided.

How a rig uses it: `connections[].cable` names a class (`TS 1/4`) and
`connections[].length_cm` carries the length. The sheet prices `type + length` - **exact
length only**, because substituting a near length would invent a price - and a rig's own
`costs.cables` entry still wins. An unknown class or a missing length is **info**
(`CABLE_NOT_IN_CABLEBOX`, `CABLE_LENGTH_MISSING`), never an error.

Length policy until the room is measured: audio patch runs **60 cm**, 5-pin DIN **100 cm**,
TRS-MIDI adapters **150 cm**, USB A-C **50 cm** - the shortest length the class is
actually sold in, never a length that does not exist. Real lengths replace these when the
owner measures the runs.

**Ownership is not a price.** What the studio actually owns is `inventory.yaml` → `cables[]`
(`cable_id`, `length_cm`, `qty`, `condition`). The sheet compares need against owned and
prints **pull** (take it off the shelf) and **buy** (purchase it, in whole packs: a shortfall
of 2 against a 6-pack buys one pack). A shortage is `CABLE_SHORTAGE` info; an owned cable
whose `cable_id` names no class is an **error**, because that is a broken reference. Owning a
length the catalogue no longer lists is fine - it simply needs no purchase, so it is never
counted as "unpriced".

## What a sheet shows

A priced machine row gains `· stale` once its `price_checked` is older than 180
days, and section 1 ends with `_Estimates: thomann 2026-11-21._` naming the sources; a
catalogue-priced cable adds `cables: thomann <date>` to the same line. A price never
changes a finding's severity: `PRICE_UNSOURCED`, `PRICE_STALE`,
`CABLE_NOT_IN_CABLEBOX` and `CABLE_LENGTH_MISSING` are info, so
`validation.py --all --strict` stays green for physical reasons only.
