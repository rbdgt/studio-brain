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

## Cable prices and the virtual cablebox (planned)

Owner policy: a one-time fetched **cablebox** catalogue, not a live lookup. Entries
carry `type`, `connector_a/b`, **`length_cm` as a separate field**, `price_eur`,
`source`, `checked`, and an optional `bax_price_eur` note. **Minimum length 30 cm**;
**TS is the default audio cable, TRS only when specifically named**; **insert cables
are TRS on the single end and 2x TS on the split ends**; **ADAT optical includes long
lengths** as well as short ones; **store brand acceptable**; **Thomann primary**, with
a note when **BAX** is cheaper; no curated product URLs. Setups carry a separate
`length_cm` per connection and use **60 cm for now** rather than baking length into
the cable string. `tools/getstuff.py` is the one-time seed helper: it uses `curl_cffi` plus
a Schema.org microdata fallback because Thomann pages emit **no JSON-LD**. Actual
cable inventory will be indexed later. No live Google Sheets connection is involved.



## What a sheet shows

A priced machine row gains `· stale` once its `price_checked` is older than 180
days, and section 1 ends with `_Estimates: thomann 2026-11-21._` naming the sources.
A price never changes a finding's severity: `PRICE_UNSOURCED` and `PRICE_STALE` are
info, so `validation.py --all --strict` stays green for physical reasons only.
