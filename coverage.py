"""Coverage ledger: which owned gear has a manual, a class and a unit.

Derived, read-only. It joins the owner's collection sheet (`collection.py`),
`catalog.yaml`, `devices/`, `manuals/`, `manuals/raw/`, `pdfs_to_process/` and
`inventory.yaml`, and answers one question per row: what is the next action?

    python coverage.py report          # table + gaps
    python coverage.py report --next   # what is closest to done
    python coverage.py check           # exit 1 on a catalog/manual inconsistency
    python coverage.py report --json   # for an agent
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import yaml

from collection import CollectionError, SheetRow, normalise, read_sheet
from schema import Inventory
from validation import load_device_classes, load_inventory

ROOT = Path(__file__).resolve().parent
CATALOG_FILE = ROOT / "catalog.yaml"
HEADINGS = tuple(f"## {number}." for number in range(1, 8))


class CoverageError(Exception):
    """The catalog or the layers cannot be compared."""


@dataclass
class CatalogEntry:
    device_id: str
    sheet: Optional[str] = None
    family: str = ""
    pdfs: list[str] = field(default_factory=list)
    raw: Optional[str] = None
    manual: Optional[str] = None
    needs_manual: bool = False
    notes: str = ""


@dataclass
class LedgerRow:
    device_id: str
    sheet: Optional[str]
    family: str
    units: list[str] = field(default_factory=list)
    class_exists: bool = False
    manual: str = "missing"  # missing | incomplete | ok
    raw: bool = False
    pdf: bool = False
    next_action: str = ""
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "device_id": self.device_id,
            "sheet": self.sheet,
            "family": self.family,
            "units": self.units,
            "class": self.class_exists,
            "manual": self.manual,
            "raw": self.raw,
            "pdf": self.pdf,
            "next": self.next_action,
            "notes": self.notes,
        }


@dataclass
class Ledger:
    rows: list[LedgerRow] = field(default_factory=list)
    unmapped: list[dict[str, Any]] = field(default_factory=list)
    unclaimed_raw: list[str] = field(default_factory=list)
    unclaimed_pdf: list[str] = field(default_factory=list)
    inventory_only: list[dict[str, Any]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    infos: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rows": [row.to_dict() for row in self.rows],
            "unmapped": self.unmapped,
            "unclaimed_raw": self.unclaimed_raw,
            "unclaimed_pdf": self.unclaimed_pdf,
            "inventory_only": self.inventory_only,
            "errors": self.errors,
            "infos": self.infos,
        }


def load_catalog(path: Path = CATALOG_FILE) -> dict[str, CatalogEntry]:
    if not path.exists():
        raise CoverageError(f"catalog not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    entries: dict[str, CatalogEntry] = {}
    for device_id, raw in (data.get("devices") or {}).items():
        raw = raw or {}
        pdfs = raw.get("pdf") or []
        if isinstance(pdfs, str):
            pdfs = [pdfs]
        entries[str(device_id)] = CatalogEntry(
            device_id=str(device_id),
            sheet=normalise(raw["sheet"]) if raw.get("sheet") else None,
            family=str(raw.get("family") or ""),
            pdfs=[str(name) for name in pdfs],
            raw=raw.get("raw"),
            manual=raw.get("manual"),
            needs_manual=bool(raw.get("needs_manual")),
            notes=str(raw.get("notes") or ""),
        )
    return entries


def manual_status(path: Path) -> str:
    """`ok` only when the file has frontmatter and all seven section headings."""
    if not path.exists():
        return "missing"
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---") or any(heading not in text for heading in HEADINGS):
        return "incomplete"
    return "ok"


def suggest_id(brand: str, model: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", f"{brand}_{model}".lower()).strip("_")


def build_ledger(
    root: Path = ROOT,
    *,
    csv_path: Optional[Path] = None,
    catalog_path: Optional[Path] = None,
) -> Ledger:
    """Join the sheet, the catalog and the files. No writes, no guesses."""
    csv_path = csv_path or (root / "docs" / "Synthcollection - Synths.csv")
    catalog_path = catalog_path or (root / "catalog.yaml")
    entries = load_catalog(catalog_path)
    rows = read_sheet(csv_path)
    inventory, problem = load_inventory(root)
    if inventory is None:
        raise CoverageError(problem.message if problem else "inventory.yaml could not be loaded")
    devices, _ = load_device_classes(root)

    # The owner's PDFs live on one machine only (item 127b), so their absence is a state of
    # this checkout rather than a broken catalog: `check` says it once instead of failing per row.
    pdf_dir = root / "pdfs_to_process"
    originals_here = pdf_dir.is_dir() and any(path.suffix.lower() == ".pdf" for path in pdf_dir.iterdir())
    pdfs_absent: list[str] = []

    owned_rows = [row for row in rows if row.owned]
    by_key: dict[str, list[SheetRow]] = {}
    for row in owned_rows:
        by_key.setdefault(row.key, []).append(row)

    sheet_keys: dict[str, list[str]] = {}
    for entry in entries.values():
        if entry.sheet:
            sheet_keys.setdefault(entry.sheet, []).append(entry.device_id)

    ledger = Ledger()
    for sheet, device_ids in sheet_keys.items():
        if len(device_ids) > 1:
            ledger.errors.append(f"catalog sheet key {sheet!r} is claimed by {device_ids}")

    units_by_device: dict[str, list[str]] = {}
    for unit in inventory.units:
        units_by_device.setdefault(unit.device_id, []).append(unit.unit_id)

    for entry in sorted(entries.values(), key=lambda item: (item.family, item.device_id)):
        class_path = root / "devices" / f"{entry.device_id}.yaml"
        manual_path = (root / entry.manual) if entry.manual else (root / "manuals" / f"{entry.device_id}.md")
        raw_name = entry.raw or entry.device_id
        raw_path = root / "manuals" / "raw" / f"{raw_name}.md"
        pdf_paths = [(root / "pdfs_to_process" / name) for name in entry.pdfs]

        manual = manual_status(manual_path)
        if manual == "incomplete":
            ledger.errors.append(f"{entry.device_id}: manual exists but is missing one of the seven headings")
        has_class = class_path.exists()
        has_raw = raw_path.exists()
        has_pdf = any(path.exists() for path in pdf_paths)
        unit_ids = units_by_device.get(entry.device_id, [])
        sheet_rows = by_key.get(entry.sheet or "", [])

        if entry.sheet and not sheet_rows:
            next_action = "sheet row missing (sold or renamed)"
        elif entry.needs_manual:
            next_action = "full manual needed (shared guide only)"
        elif manual == "incomplete":
            next_action = "fix manual headings"
        elif manual == "missing" and has_raw:
            next_action = "normalize manual"
        elif manual == "missing" and has_pdf:
            next_action = "ingest PDF, then normalize"
        elif manual == "missing" and not has_pdf and not has_raw:
            next_action = "needs manual" + (" (catalog PDF missing)" if entry.pdfs else "")
        elif manual == "ok" and not has_class:
            next_action = "write class"
        elif has_class and not unit_ids and not entry.sheet:
            next_action = "class ready (not in inventory)"
        elif has_class and not unit_ids:
            next_action = "add unit"
        elif has_class and unit_ids and manual == "ok":
            next_action = "done"
        else:
            next_action = "review"

        if entry.pdfs and not has_pdf:
            if originals_here:
                ledger.errors.append(f"{entry.device_id}: none of the catalog PDFs exist: {entry.pdfs}")
            else:
                pdfs_absent.append(entry.device_id)
        if entry.sheet and not sheet_rows and not unit_ids:
            ledger.errors.append(f"{entry.device_id}: sheet key {entry.sheet!r} has no owned row")

        ledger.rows.append(
            LedgerRow(
                device_id=entry.device_id,
                sheet=entry.sheet,
                family=entry.family,
                units=unit_ids,
                class_exists=has_class,
                manual=manual,
                raw=has_raw,
                pdf=has_pdf,
                next_action=next_action,
                notes=entry.notes,
            )
        )

    if pdfs_absent:
        ledger.infos.append(
            f"{len(pdfs_absent)} catalogued PDF(s) are not on this machine - the PDF column is "
            "unchecked here, and the originals stay where their manuals were ingested"
        )

    catalogued_keys = {entry.sheet for entry in entries.values() if entry.sheet}
    for row in sorted(owned_rows, key=lambda item: (item.brand.lower(), item.model.lower())):
        if row.key in catalogued_keys:
            continue
        ledger.unmapped.append(
            {
                "brand": row.brand,
                "model": row.model,
                "suggested_id": suggest_id(row.brand, row.model),
                "price": row.price,
            }
        )

    claimed_raw = {entry.raw or entry.device_id for entry in entries.values()}
    raw_dir = root / "manuals" / "raw"
    if raw_dir.exists():
        for path in sorted(raw_dir.glob("*.md")):
            if path.stem.startswith("_"):
                continue
            if path.stem not in claimed_raw:
                ledger.unclaimed_raw.append(path.stem)

    claimed_pdf: set[str] = set()
    for entry in entries.values():
        claimed_pdf.update(entry.pdfs)
    if pdf_dir.exists():
        for path in sorted(pdf_dir.iterdir()):
            if path.suffix.lower() == ".pdf" and path.name not in claimed_pdf:
                ledger.unclaimed_pdf.append(path.name)

    for device_id, unit_ids in sorted(units_by_device.items()):
        if device_id in entries:
            continue
        ledger.inventory_only.append({"device_id": device_id, "units": unit_ids})

    if not devices:
        ledger.errors.append("no device classes found")
    return ledger


# ------------------------------------------------------------------------ output


def next_row(ledger: Ledger) -> Optional[LedgerRow]:
    """The item closest to done among those not done yet, or None when everything is."""
    todo = [row for row in ledger.rows if row.next_action != "done"]
    return min(todo, key=_next_key) if todo else None


def _next_key(row: LedgerRow) -> tuple:
    """Closest to done first: a PDF (or raw) present, then family, then id."""
    return (
        0 if row.pdf else 1,
        0 if row.raw else 1,
        0 if row.manual == "ok" else 1,
        row.family,
        row.device_id,
    )


def render(ledger: Ledger, *, next_only: bool = False) -> list[str]:
    lines: list[str] = []
    rows = [row for row in ledger.rows if not next_only or row.next_action != "done"]
    rows.sort(key=_next_key if next_only else lambda row: (row.family, row.device_id))
    lines.append(
        f"{'device_id':30} {'unit(s)':24} {'class':5} {'manual':10} {'raw':3} {'pdf':3} next"
    )
    for row in rows:
        units = ", ".join(row.units) or "-"
        lines.append(
            f"{row.device_id:30} {units:24} "
            f"{'yes' if row.class_exists else 'no':5} {row.manual:10} "
            f"{'yes' if row.raw else 'no':3} {'yes' if row.pdf else 'no':3} {row.next_action}"
        )
        if row.notes:
            lines.append(f"{'':30} note: {row.notes}")
    lines.append("")
    lines.append(f"unmapped owned rows ({len(ledger.unmapped)}):")
    for item in ledger.unmapped:
        lines.append(f"  {item['suggested_id']:34} {item['brand']} {item['model']}")
    if ledger.unclaimed_raw:
        lines.append(f"unclaimed raw manuals ({len(ledger.unclaimed_raw)}): " + ", ".join(ledger.unclaimed_raw))
    if ledger.unclaimed_pdf:
        lines.append(f"unclaimed PDFs ({len(ledger.unclaimed_pdf)}): " + ", ".join(ledger.unclaimed_pdf))
    if ledger.inventory_only:
        lines.append(
            "inventory-only units (no sheet row): "
            + ", ".join(f"{item['device_id']} ({', '.join(item['units'])})" for item in ledger.inventory_only)
        )
    if ledger.infos:
        lines.append("notes:")
        for info in ledger.infos:
            lines.append(f"  - {info}")
    if ledger.errors:
        lines.append("errors:")
        for error in ledger.errors:
            lines.append(f"  - {error}")
    return lines


def cmd_report(args: argparse.Namespace) -> int:
    ledger = build_ledger(
        Path(args.root),
        csv_path=Path(args.csv) if args.csv else None,
        catalog_path=Path(args.catalog) if args.catalog else None,
    )
    if args.json:
        print(json.dumps(ledger.to_dict(), indent=2))
    else:
        print("\n".join(render(ledger, next_only=args.next)))
    if args.check and ledger.errors:
        print(f"{len(ledger.errors)} inconsistency/inconsistencies found", file=sys.stderr)
        return 1
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    ledger = build_ledger(
        Path(args.root),
        csv_path=Path(args.csv) if args.csv else None,
        catalog_path=Path(args.catalog) if args.catalog else None,
    )
    for info in ledger.infos:
        print(f"note: {info}")
    if ledger.errors:
        print("\n".join(f"- {error}" for error in ledger.errors), file=sys.stderr)
        return 1
    print("coverage OK: no catalog/manual inconsistencies")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Which owned gear has a manual, a class and a unit?")
    sub = parser.add_subparsers(dest="command", required=True)

    report = sub.add_parser("report", help="derived coverage table (read-only)")
    report.add_argument("--root", default=str(ROOT))
    report.add_argument("--csv", default="", help="collection CSV (default docs/Synthcollection - Synths.csv)")
    report.add_argument("--catalog", default="", help="catalog YAML (default catalog.yaml)")
    report.add_argument("--json", action="store_true")
    report.add_argument("--next", action="store_true", help="only what is not done, closest first")
    report.add_argument("--check", action="store_true", help="exit 1 on catalog/manual inconsistencies")
    report.set_defaults(func=cmd_report)

    check = sub.add_parser("check", help="exit 1 on catalog/manual inconsistencies")
    check.add_argument("--root", default=str(ROOT))
    check.add_argument("--csv", default="")
    check.add_argument("--catalog", default="")
    check.set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (CoverageError, CollectionError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


