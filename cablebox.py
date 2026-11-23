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
from pathlib import Path
from typing import Optional

import yaml

from schema import Cablebox, CableClass, CableOffer

ROOT = Path(__file__).resolve().parent
CABLEBOX_FILE = ROOT / "cablebox.yaml"


def _key(text: str) -> str:
    """Cable strings match ignoring case and spacing, exactly like the runbook's BOM."""
    return " ".join(text.lower().split())


def load(path: Path = CABLEBOX_FILE) -> Cablebox:
    return Cablebox.model_validate(yaml.safe_load(Path(path).read_text(encoding="utf-8")))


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
