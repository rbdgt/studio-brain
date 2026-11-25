"""The cablebox: what a cable class costs at a given length. Read-only.

`cablebox.yaml` is a **catalogue of cable classes and lengths**, not an inventory of
cables the studio owns. A rig names a class in `connections[].cable` and a length in
`connections[].length_cm`; this module turns that pair into a per-cable price.

    python cablebox.py                 # every class, its lengths and per-cable price
    python cablebox.py --check         # validate cablebox.yaml (exit 1 when invalid)
    python cablebox.py --json          # the validated catalogue, machine-readable

Match rules: a setup's cable string matches a class by `id` or `name`, ignoring case
and spacing. A price exists only for a length the catalogue actually lists - a near
length is never substituted, because that would be inventing a price.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any, Optional

import yaml

from schema import Cablebox, CableClass, CableOffer, SetupConfiguration

ROOT = Path(__file__).resolve().parent
CABLEBOX_FILE = ROOT / "cablebox.yaml"
UNSPECIFIED_CABLE = "unspecified cable"


def _key(text: str) -> str:
    """Cable strings match ignoring case and spacing, exactly like the runbook's BOM."""
    return " ".join(text.lower().split())


_CACHE: dict[Path, tuple[int, "Cablebox"]] = {}


def load(path: Path = CABLEBOX_FILE) -> Cablebox:
    """Load the catalogue, cached until the file changes.

    The validator asks for it once per connection, so parsing twelve classes per call was a
    large slice of a canvas edit. The cache is keyed by the file's own timestamp, so an edited
    catalogue is picked up on the next call without a restart.
    """
    resolved = Path(path)
    try:
        stamp = resolved.stat().st_mtime_ns
    except OSError:
        return Cablebox.model_validate(yaml.safe_load(resolved.read_text(encoding="utf-8")))
    cached = _CACHE.get(resolved)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    box = Cablebox.model_validate(yaml.safe_load(resolved.read_text(encoding="utf-8")))
    _CACHE[resolved] = (stamp, box)
    return box


def infer(from_connector: str, to_connector: str, *, signal: Optional[str] = None, trs_type: Optional[str] = None):
    """Which cable *class* the catalogue says joins these two jacks - or None when it says nothing.

    Derived, not authored: every class already names its two connectors, its signal and (for the
    MIDI adapters) its TRS wiring, so "DIN to DIN is a 5-pin DIN" is the catalogue's own answer.
    A pair it does not model (a TS jack into a TRS jack, USB-B into USB-C) returns None, and the
    connection is saved with no cable declared rather than with a guess. Only one-to-one classes
    count: an insert (Y) cable or a stereo RCA pair also 'matches' a connector pair on paper, and
    neither is what a single link between two jacks is.
    """
    def normalise(connector: str) -> str:
        # A 3.5 mm MIDI jack is a plain TRS jack as far as the cable is concerned.
        return "trs_3_5" if connector in ("trs_3_5_midi_a", "trs_3_5_midi_b") else connector

    wanted = {normalise(from_connector), normalise(to_connector)}
    matches = [
        item
        for item in load().classes
        if {item.connector_a, item.connector_b} == wanted
        and item.connector_b_count == 1
        and (signal is None or item.signal == signal)
    ]
    if not matches:
        return None
    if len(matches) > 1:
        wiring = trs_type or (
            "A" if "trs_3_5_midi_a" in (from_connector, to_connector)
            else "B" if "trs_3_5_midi_b" in (from_connector, to_connector)
            else None
        )
        matches = [item for item in matches if getattr(item, "midi_trs_type", None) == wiring] or matches
    return sorted(matches, key=lambda item: (not item.default, item.id))[0]


def find(cable: Optional[str], box: Optional[Cablebox] = None) -> Optional[CableClass]:
    """The class a setup's `cable` string names, or None when it names no class."""
    if not cable:
        return None
    box = box if box is not None else load()
    key = _key(cable)
    for item in box.classes:
        if key in (_key(item.id), _key(item.name)):
            return item
    return None


def offer_at(item: Optional[CableClass], length_cm: Optional[int]) -> Optional[CableOffer]:
    """The offer at exactly this length - never the nearest one."""
    if item is None or length_cm is None:
        return None
    for offer in item.offers:
        if offer.length_cm == length_cm:
            return offer
    return None


def unit_price_eur(offer: CableOffer) -> float:
    """One cable, not the pack: a 6-piece set at 9.80 is 1.63 per cable."""
    return round(float(offer.price_eur) / max(1, int(offer.pack_size)), 2)


def pack_cost(
    cable: Optional[str], length_cm: Optional[int], need: int, box: Optional[Cablebox] = None
) -> Optional[tuple[int, float]]:
    """Packs to buy so that `need` cables are covered, and what they cost.

    Shop packs cannot be split, so a shortfall of 2 against a 6-pack buys one pack.
    Returns None when the catalogue does not list that class at that length.
    """
    if need <= 0:
        return (0, 0.0)
    _item, offer = lookup(cable, length_cm, box)
    if offer is None:
        return None
    size = max(1, int(offer.pack_size))
    packs = -(-need // size)
    return packs, round(packs * float(offer.price_eur), 2)


def lookup(
    cable: Optional[str], length_cm: Optional[int], box: Optional[Cablebox] = None
) -> tuple[Optional[CableClass], Optional[CableOffer]]:
    item = find(cable, box)
    return item, offer_at(item, length_cm)


def price(cable: Optional[str], length_cm: Optional[int], box: Optional[Cablebox] = None) -> Optional[float]:
    """Per-cable price for a class + length, or None when the box does not list it."""
    item, offer = lookup(cable, length_cm, box)
    return unit_price_eur(offer) if offer is not None else None


def bom(setup: SetupConfiguration) -> list[tuple[int, str, Optional[int]]]:
    """Cable quantities by type **and** length - routes live in the patch list, once."""
    totals = Counter(
        (connection.cable or UNSPECIFIED_CABLE, connection.length_cm) for connection in setup.connections
    )
    return [
        (qty, cable, length)
        for (cable, length), qty in sorted(
            totals.items(), key=lambda item: (-item[1], item[0][0].lower(), item[0][1] or 0)
        )
    ]


def pick_list(
    setup: SetupConfiguration,
    owned: Optional[dict[tuple[str, int], int]] = None,
    box: Optional[Cablebox] = None,
) -> list[dict[str, Any]]:
    """One line per cable type+length: need, owned, pull, buy and what the shortfall costs.

    `owned` maps (class_id, length_cm) -> quantity (`validation.owned_cable_rows`). It is
    passed in rather than imported: the catalogue must not depend on the validator. A line
    that is fully owned has no cost - there is nothing to buy, so no price is needed.
    """
    owned = owned or {}
    box = box if box is not None else load()
    rig_prices = (
        {_key(name): float(value) for name, value in setup.costs.cables.items()}
        if setup.costs is not None
        else {}
    )
    lines: list[dict[str, Any]] = []
    for need, cable, length in bom(setup):
        item, offer = lookup(cable, length, box)
        owned_here = int(owned.get((item.id, length), 0)) if item is not None and length is not None else 0
        pull = min(owned_here, need)
        buy = need - pull
        line: dict[str, Any] = {
            "cable": cable,
            "length_cm": length,
            "class_id": item.id if item is not None else None,
            "need": need,
            "owned": owned_here,
            "pull": pull,
            "buy": buy,
            "packs": None,
            "pack_size": offer.pack_size if offer is not None else None,
            "cost_eur": None,
            "price_source": None,
        }
        if buy:
            unit = rig_prices.get(_key(cable))
            if unit is not None:
                line["cost_eur"] = round(unit * buy, 2)
                line["price_source"] = "rig"
            else:
                packed = pack_cost(cable, length, buy, box)
                if packed is not None:
                    line["packs"], line["cost_eur"] = packed
                    line["price_source"] = "catalogue"
        lines.append(line)
    return lines


def report(box: Optional[Cablebox] = None) -> str:
    """One line per class: signal, the lengths it is sold in, and the per-cable price."""
    box = box if box is not None else load()
    lines = [f"cablebox: {len(box.classes)} classes, {sum(len(c.offers) for c in box.classes)} priced lengths, {box.currency}"]
    for item in box.classes:
        priced = "  ".join(
            f"{offer.length_cm}:{unit_price_eur(offer):.2f}"
            + (f"/{offer.pack_size}pk" if offer.pack_size > 1 else "")
            for offer in sorted(item.offers, key=lambda offer: offer.length_cm)
        )
        flag = " *default" if item.default else ""
        lines.append(f"  {item.name:34} {item.signal:9} {priced}{flag}")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Report or validate the cablebox catalogue.")
    parser.add_argument("--file", default=str(CABLEBOX_FILE))
    parser.add_argument("--check", action="store_true", help="validate and exit non-zero when invalid")
    parser.add_argument("--json", action="store_true", help="print the validated catalogue as JSON")
    args = parser.parse_args(argv)

    try:
        box = load(Path(args.file))
    except Exception as exc:  # pydantic + yaml both raise; the message is the point
        print(f"INVALID {args.file}: {exc}")
        return 1
    if args.check:
        print(f"VALID {args.file}: {len(box.classes)} classes")
        return 0
    if args.json:
        print(json.dumps(box.model_dump(by_alias=True), indent=2, ensure_ascii=False))
        return 0
    print(report(box))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
