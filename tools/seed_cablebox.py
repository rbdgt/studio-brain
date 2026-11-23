"""One-time cablebox seed: discover cable products, then fetch their prices.

The cablebox (`cablebox.yaml`) is a **catalogue of cable classes and lengths**, not an
inventory of cables the studio owns. Its prices are sourced evidence, so this tool never
writes `cablebox.yaml` itself - it writes observation records into
`pricing/observations/cablebox.yaml`, and a human folds the reviewed numbers into the
catalogue. That is the same proposal-then-apply gate `pricing.py` uses for devices.

Two steps, both polite by construction (`pricing.HttpClient`: robots.txt with wildcard
support, Thomann's 10 s interval, a per-run request budget, a 24 h breaker):

    python tools/seed_cablebox.py discover                       # search pages -> candidates
    python tools/seed_cablebox.py fetch                          # product pages -> prices

`discover` reads `pricing/cablebox_queries.yaml`, fetches page 1 of each search **once**,
and picks one product per (class, length) by length token + required/rejected words +
brand preference. `fetch` reads the discovery file, skips any (class, length) already in
the ledger inside its TTL, and fetches only the product pages. A second run inside the
TTL makes zero requests.

Nothing here is imported by the validator, the runbook or the MCP server: it is a seed,
run deliberately.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Optional
from urllib.parse import quote_plus, urljoin

import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # run as `python tools/seed_cablebox.py` from the repo root
    sys.path.insert(0, str(ROOT))

from pricing import (  # noqa: E402 - after the path fix
    BudgetExhausted,
    FetchError,
    HostBlocked,
    HttpClient,
    RobotsDenied,
    extract_html_price,
    parse_amount,
)

QUERIES_FILE = ROOT / "pricing" / "cablebox_queries.yaml"
LEDGER_FILE = ROOT / "pricing" / "observations" / "cablebox.yaml"
DEFAULT_STORE = "https://www.thomann.de"
SEARCH_PATH = "/be/search_dir.html"

TILE = re.compile(r'<a[^>]+href="([^"]+?\.htm[^"]*)"[^>]*>(.*?)</a>', re.S)
TAG = re.compile(r"<[^>]+>")
LENGTH = re.compile(r"(?:Length|Länge|Lengte)\s*:?\s*([0-9]+(?:[.,][0-9]+)?)\s*(cm|mm|m)\b", re.I)
HEADING = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
META = re.compile(r'<meta[^>]+(?:name|property)="(?:description|og:description)"[^>]+content="([^"]*)"', re.I)


def _text(fragment: str) -> str:
    return " ".join(TAG.sub(" ", fragment).split())


def length_cm(text: str) -> Optional[int]:
    """`Length: 0,6 m` -> 60. The longest token wins when a tile lists several."""
    values = []
    for amount, unit in LENGTH.findall(text):
        try:
            number = parse_amount(amount)
        except ValueError:
            continue
        factor = {"mm": 0.1, "cm": 1.0, "m": 100.0}[unit.lower()]
        values.append(int(round(number * factor)))
    return max(values) if values else None


def load_queries(path: Path = QUERIES_FILE) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def search_url(term: str, store: str = DEFAULT_STORE, path: str = SEARCH_PATH) -> str:
    return f"{store}{path}?sw={quote_plus(term)}"


def candidate_tiles(html: str, base_url: str) -> list[dict[str, Any]]:
    """Every product tile on the page, with its length parsed from the tile text."""
    tiles: list[dict[str, Any]] = []
    seen: set[str] = set()
    for href, inner in TILE.findall(html):
        if "type=quickSearch" not in href and "searchpos" not in href and not href.endswith(".htm"):
            continue
        url = urljoin(base_url, href.split("?type=")[0])
        text = _text(inner)
        if not text or url in seen:
            continue
        seen.add(url)
        tiles.append({"url": url, "text": text, "length_cm": length_cm(text)})
    return tiles


def _accepts(tile: dict[str, Any], spec: dict[str, Any]) -> bool:
    text = tile["text"].lower()
    required = [str(word).lower() for word in spec.get("require") or []]
    any_of = [str(word).lower() for word in spec.get("any_of") or []]
    rejected = [str(word).lower() for word in spec.get("reject") or []]
    if required and not all(word in text for word in required):
        return False
    if any_of and not any(word in text for word in any_of):
        return False
    return not any(word in text for word in rejected)



def discover(client: HttpClient, queries: dict[str, Any]) -> dict[str, Any]:
    """One search page per distinct term; several cable classes may share a page."""
    store = queries.get("store", DEFAULT_STORE)
    path = queries.get("search_path", SEARCH_PATH)
    found: dict[str, Any] = {"source": "thomann", "searched": date.today().isoformat(), "offers": []}
    pages: dict[str, str] = {}
    for spec in queries.get("searches", []):
        url = search_url(spec["search"], store, path)
        if url not in pages:
            response = client.get(url)
            pages[url] = response.text if response.status == 200 else ""
            if not pages[url]:
                print(f"  {spec['search']}: search HTTP {response.status} - skipped")
        html = pages[url]
        if not html:
            continue
        tiles = candidate_tiles(html, store + "/be/")
        picks: dict[int, dict[str, Any]] = {}
        brand = str(spec.get("brand") or "").lower()
        for tile in tiles:
            if tile["length_cm"] is None or not _accepts(tile, spec):
                continue
            # The preferred (store) brand wins; otherwise the first acceptable tile does.
            if not brand or brand in tile["text"].lower():
                picks.setdefault(tile["length_cm"], tile)
        for tile in tiles:
            if tile["length_cm"] is None or not _accepts(tile, spec):
                continue
            picks.setdefault(tile["length_cm"], tile)
        for wanted in spec.get("lengths_cm", []):
            tile = picks.get(int(wanted))
            if tile is None:
                print(f"  {spec['class_id']}: no product at {wanted} cm")
                continue
            found["offers"].append(
                {
                    "class_id": spec["class_id"],
                    "length_cm": int(wanted),
                    "url": tile["url"],
                    "tile": tile["text"][:200],
                }
            )
            print(f"  {spec['class_id']:22} {wanted:>4} cm  {tile['url'].rsplit('/', 1)[-1]}")
    return found


def _fresh(entry: dict[str, Any], today: date, ttl_days: int) -> bool:
    try:
        fetched = datetime.strptime(str(entry.get("fetched_at")), "%Y-%m-%d").date()
    except ValueError:
        return False
    return today - fetched < timedelta(days=ttl_days)


def load_ledger(path: Path = LEDGER_FILE) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        return {"offers": []}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data.setdefault("offers", [])
    return data


def fetch_prices(
    client: HttpClient,
    discovery: dict[str, Any],
    *,
    ledger: dict[str, Any],
    today: date,
    ttl_days: int = 7,
    only: Optional[set[str]] = None,
) -> list[dict[str, Any]]:
    known = {(entry.get("class_id"), entry.get("length_cm")): entry for entry in ledger.get("offers", [])}
    observations: list[dict[str, Any]] = []
    pending = [
        offer
        for offer in discovery.get("offers", [])
        if (only is None or offer["class_id"] in only)
        and not _fresh(known.get((offer["class_id"], offer["length_cm"]), {}), today, ttl_days)
    ]
    for offer in pending:
        try:
            response = client.get(offer["url"])
        except (BudgetExhausted, HostBlocked) as exc:
            print(f"stopped: {exc}")
            break
        except (FetchError, RobotsDenied) as exc:
            print(f"  {offer['class_id']} {offer['length_cm']}: {exc}")
            continue
        if response.status != 200:
            print(f"  {offer['class_id']} {offer['length_cm']}: HTTP {response.status}")
            continue
        price = extract_html_price(response.text)
        if price is None:
            print(f"  {offer['class_id']} {offer['length_cm']}: no price on the page")
            continue
        heading = HEADING.search(response.text)
        meta = META.search(response.text)
        observations.append(
            {
                "class_id": offer["class_id"],
                "length_cm": offer["length_cm"],
                "product": _text(heading.group(1)) if heading else offer.get("tile", "")[:120],
                "description": _text(meta.group(1))[:240] if meta else "",
                "url": offer["url"],
                "price_eur": round(float(price), 2),
                "currency": "EUR",
                "source": "thomann",
                "basis": "retail_current",
                "condition": "new",
                "fetched_at": today.isoformat(),
                "tile": offer.get("tile", ""),
            }
        )
        print(f"  {offer['class_id']:22} {offer['length_cm']:>4} cm  EUR {price:,.2f}")
    return observations



def merge(ledger: dict[str, Any], observations: list[dict[str, Any]]) -> dict[str, Any]:
    """New observations win per (class, length); everything else is kept."""
    merged = {(entry["class_id"], entry["length_cm"]): entry for entry in ledger.get("offers", [])}
    for entry in observations:
        merged[(entry["class_id"], entry["length_cm"])] = entry
    ledger["offers"] = [merged[key] for key in sorted(merged)]
    ledger["updated"] = date.today().isoformat()
    return ledger


def write_yaml(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# Cable prices observed from product pages - evidence for `cablebox.yaml`.\n"
        "# Written by `tools/seed_cablebox.py`; never hand-edited. One row per product page.\n"
    )
    path.write_text(header + yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def cmd_discover(args: argparse.Namespace) -> int:
    queries = load_queries(args.queries)
    only = set(args.classes.split(",")) if args.classes else None
    if only:
        queries["searches"] = [spec for spec in queries.get("searches", []) if spec["class_id"] in only]
    client = HttpClient(max_requests=args.max_requests, budget_seconds=args.budget_seconds)
    found = discover(client, queries)
    out = Path(args.out) if args.out else None
    if out is not None and out.exists() and only:
        existing = yaml.safe_load(out.read_text(encoding="utf-8")) or {"offers": []}
        merged = {(offer["class_id"], offer["length_cm"]): offer for offer in existing.get("offers", [])}
        for offer in found["offers"]:
            merged[(offer["class_id"], offer["length_cm"])] = offer
        found["offers"] = [merged[key] for key in sorted(merged)]
    if out is not None:
        write_yaml(found, out)
        print(f"wrote {out} ({len(found['offers'])} offers)")
    else:
        print(yaml.safe_dump(found, sort_keys=False, allow_unicode=True))
    return 0


def cmd_fetch(args: argparse.Namespace) -> int:
    discovery = load_queries(args.discovery)
    ledger = load_ledger(args.ledger)
    only = set(args.classes.split(",")) if args.classes else None
    client = HttpClient(max_requests=args.max_requests, budget_seconds=args.budget_seconds)
    observations = fetch_prices(
        client, discovery, ledger=ledger, today=date.today(), ttl_days=args.ttl_days, only=only
    )
    ledger = merge(ledger, observations)
    write_yaml(ledger, Path(args.ledger))
    print(f"wrote {args.ledger} ({len(observations)} new, {len(ledger['offers'])} total)")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Seed the cablebox catalogue from Thomann product pages.")
    sub = parser.add_subparsers(dest="command", required=True)

    disc = sub.add_parser("discover", help="search pages -> candidate products")
    disc.add_argument("--queries", default=str(QUERIES_FILE))
    disc.add_argument("--out", default="", help="discovery YAML to write (default: stdout)")
    disc.add_argument("--classes", default="", help="comma-separated class ids; merges into an existing --out")
    disc.add_argument("--max-requests", type=int, default=16)
    disc.add_argument("--budget-seconds", type=float, default=300.0)
    disc.set_defaults(func=cmd_discover)

    fet = sub.add_parser("fetch", help="product pages -> price observations")
    fet.add_argument("--discovery", required=True)
    fet.add_argument("--ledger", default=str(LEDGER_FILE))
    fet.add_argument("--classes", default="", help="comma-separated class ids to refresh")
    fet.add_argument("--ttl-days", type=int, default=7)
    fet.add_argument("--max-requests", type=int, default=5)
    fet.add_argument("--budget-seconds", type=float, default=240.0)
    fet.set_defaults(func=cmd_fetch)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
