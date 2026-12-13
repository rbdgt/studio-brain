"""Import the owner's collection sheet into inventory units (layer 2).

The sheet is the owner's record of **units**: what exists, what was paid, what
was spent on it, and when it was bought. That is exactly what `inventory.yaml`
holds, so the sheet feeds it - never a device class, never a setup.

    python collection.py import             # reads the CSV, writes a proposal
    python collection.py report             # matched / gaps / sold, no writes
    python collection.py apply [--dry-run]  # writes the reviewed changes

Only `price_paid_eur`, `price_extra_eur` and `price_paid_date` are written.
A row is never guessed into a unit: it must be mapped in
`pricing/collection_map.yaml`, or be the only plausible unit for that model.
Rows with no device class are reported as a gap - a class is never invented.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Optional

import yaml

from atomicfile import atomic_write
from schema import DeviceDefinition, Inventory, InventoryUnit
from validation import load_device_classes, load_inventory

ROOT = Path(__file__).resolve().parent
DEFAULT_CSV = ROOT / "docs" / "Synthcollection - Synths.csv"
MAP_FILE = ROOT / "pricing" / "collection_map.yaml"
PROPOSAL_FILE = ROOT / "pricing" / "collection.proposal.yaml"

UNIT_FIELDS = ("price_paid_eur", "price_extra_eur", "price_paid_date")


class CollectionError(Exception):
    """The sheet or the mapping cannot be turned into inventory facts."""


# ----------------------------------------------------------------------- parsing


def normalise(text: Any) -> str:
    return " ".join(str(text or "").lower().split())


def parse_money(value: Any) -> Optional[float]:
    """`€ 1.100` -> 1100.0, `€ 500,00` -> 500.0, empty -> None."""
    raw = str(value or "").strip().replace("€", "").replace("EUR", "").replace(" ", "")
    if not raw:
        return None
    negative = raw.startswith("-")
    raw = raw.lstrip("-")
    if "," in raw and "." in raw:
        if raw.rfind(",") > raw.rfind("."):
            raw = raw.replace(".", "").replace(",", ".")
        else:
            raw = raw.replace(",", "")
    elif "," in raw:
        raw = raw.replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", raw):
        raw = raw.replace(".", "")
    try:
        amount = float(raw)
    except ValueError:
        return None
    return -amount if negative else amount


def parse_bought(value: Any) -> Optional[str]:
    """`2010` -> "2010"; `02/04/21` (Dutch, day first) -> "2021-04-02"."""
    raw = str(value or "").strip()
    if not raw:
        return None
    if re.fullmatch(r"\d{4}", raw):
        return raw
    match = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", raw)
    if not match:
        return None
    day, month, year = (int(part) for part in match.groups())
    if year < 100:
        year += 2000
    try:
        return date(year, month, day).isoformat()
    except ValueError:
        return None  # never guess MM/DD: the sheet is Dutch and day-first


def _header(name: str) -> str:
    return " ".join(str(name or "").replace("\n", " ").split()).lower()


@dataclass(frozen=True)
class SheetRow:
    kind: str
    brand: str
    model: str
    serial: str
    price: Optional[float]
    extra: Optional[float]
    total: Optional[float]
    bought: Optional[str]
    in_collection: bool
    status: str
    line: int

    @property
    def key(self) -> str:
        return normalise(f"{self.brand}|{self.model}")

    @property
    def owned(self) -> bool:
        return self.in_collection and self.status.upper() != "SOLD"

    @property
    def serial_ok(self) -> bool:
        return bool(self.serial) and not re.fullmatch(r"[?\-]+", self.serial)


def read_sheet(path: Path = DEFAULT_CSV) -> list[SheetRow]:
    if not path.exists():
        raise CollectionError(f"collection CSV not found: {path}")
    rows: list[SheetRow] = []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for index, raw in enumerate(reader, start=2):
            data = {_header(key): value for key, value in raw.items() if key}
            rows.append(
                SheetRow(
                    kind=str(data.get("type") or "").strip(),
                    brand=str(data.get("brand") or "").strip(),
                    model=str(data.get("model") or "").strip(),
                    serial=str(data.get("serial") or "").strip(),
                    price=parse_money(data.get("price")),
                    extra=parse_money(data.get("extra")),
                    total=parse_money(data.get("total")),
                    bought=parse_bought(data.get("bought")),
                    in_collection=str(data.get("in collection") or "").strip().upper() == "TRUE",
                    status=str(data.get("status") or "").strip().upper(),
                    line=index,
                )
            )
    return rows


def load_mapping(path: Path = MAP_FILE) -> dict[str, Any]:
    """Committed map plus an optional private one (serials stay out of git)."""
    data: dict[str, Any] = {}
    if path.exists():
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    local = path.with_name(path.stem + ".local" + path.suffix)
    if local.exists():
        overlay = yaml.safe_load(local.read_text(encoding="utf-8")) or {}
        data = {
            "units": {**(data.get("units") or {}), **(overlay.get("units") or {})},
            "by_serial": {**(data.get("by_serial") or {}), **(overlay.get("by_serial") or {})},
        }
    return {
        "units": {normalise(key): value for key, value in (data.get("units") or {}).items()},
        "by_serial": {str(key): value for key, value in (data.get("by_serial") or {}).items()},
    }


# ----------------------------------------------------------------------- matching


@dataclass
class Match:
    row: SheetRow
    unit_id: str


@dataclass
class Plan:
    matches: list[Match] = field(default_factory=list)
    excluded: list[tuple[SheetRow, str]] = field(default_factory=list)
    no_class: list[SheetRow] = field(default_factory=list)
    class_without_unit: list[tuple[SheetRow, str]] = field(default_factory=list)
    ambiguous: list[tuple[SheetRow, str]] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def _auto_candidates(
    row: SheetRow, units: dict[str, InventoryUnit], devices: dict[str, DeviceDefinition]
) -> list[str]:
    """Units whose class model or label clearly names this row - exact, not fuzzy."""
    row_model = normalise(row.model)
    row_full = normalise(f"{row.brand} {row.model}")
    candidates: list[str] = []
    for unit in units.values():
        device = devices.get(unit.device_id)
        if device is None:
            continue
        model = normalise(device.identity.model)
        maker = normalise(device.identity.manufacturer)
        label = normalise(unit.label or "")
        if row_model in (model, label) or row_full in (model, f"{maker} {model}", label):
            candidates.append(unit.unit_id)
    return sorted(set(candidates))


def _class_for(row: SheetRow, devices: dict[str, DeviceDefinition]) -> Optional[str]:
    row_model = normalise(row.model)
    row_full = normalise(f"{row.brand} {row.model}")
    for device_id, device in devices.items():
        model = normalise(device.identity.model)
        maker = normalise(device.identity.manufacturer)
        if row_model == model or row_full in (model, f"{maker} {model}"):
            return device_id
    return None


def plan_collection(
    rows: list[SheetRow],
    inventory: Inventory,
    devices: dict[str, DeviceDefinition],
    mapping: Optional[dict[str, Any]] = None,
) -> Plan:
    """Decide which sheet row is which unit; everything else is reported, never written."""
    mapping = mapping or {"units": {}, "by_serial": {}}
    units = {unit.unit_id: unit for unit in inventory.units}
    plan = Plan()
    used: set[str] = set()
    queues: dict[str, list[str]] = {}

    for row in rows:
        if not row.owned:
            reason = "SOLD" if row.status == "SOLD" else "not in collection"
            plan.excluded.append((row, reason))
            continue

        target: Optional[str] = None
        if row.serial_ok:
            target = mapping.get("by_serial", {}).get(row.serial)
        mapped = mapping.get("units", {}).get(row.key)
        if target is None and mapped is not None:
            if isinstance(mapped, list):
                queue = queues.setdefault(row.key, [str(item) for item in mapped])
                target = queue.pop(0) if queue else None
                if target is None:
                    plan.ambiguous.append((row, f"no unused unit left in {mapped}"))
                    continue
            else:
                target = str(mapped)

        if target is not None and target not in units:
            plan.errors.append(f"line {row.line}: mapping points at unknown unit {target!r}")
            target = None
        if target is not None and target in used:
            plan.ambiguous.append((row, f"unit {target} is already used by another row"))
            target = None

        if target is None:
            candidates = _auto_candidates(row, units, devices)
            if len(candidates) == 1:
                target = candidates[0]
            elif len(candidates) > 1:
                plan.ambiguous.append((row, "several plausible units: " + ", ".join(candidates)))
                continue

        if target is None:
            device_id = _class_for(row, devices)
            if device_id is not None:
                plan.class_without_unit.append((row, device_id))
            else:
                plan.no_class.append(row)
            continue

        used.add(target)
        plan.matches.append(Match(row=row, unit_id=target))

    return plan


# ---------------------------------------------------------------------- proposal


def build_proposal(
    plan: Plan, inventory: Inventory, *, today: date, source: str
) -> dict[str, Any]:
    units = {unit.unit_id: unit for unit in inventory.units}
    changes: dict[str, Any] = {}
    for match in plan.matches:
        unit = units[match.unit_id]
        row = match.row
        new = {
            "price_paid_eur": int(round(row.price)) if row.price is not None else None,
            "price_extra_eur": int(round(row.extra)) if row.extra else None,
            "price_paid_date": row.bought,
        }
        delta: dict[str, Any] = {}
        for field_name in UNIT_FIELDS:
            old = getattr(unit, field_name, None)
            value = new[field_name]
            if value is not None and value != old:
                delta[field_name] = {"old": old, "new": value}
        if delta:
            changes[match.unit_id] = delta

    matched = {match.unit_id for match in plan.matches}
    return {
        "generated_at": today.isoformat(),
        "source": source,
        "summary": {
            "owned_rows": len(plan.matches)
            + len(plan.no_class)
            + len(plan.class_without_unit)
            + len(plan.ambiguous),
            "matched_units": len(matched),
            "units_with_changes": len(changes),
            "no_device_class": len(plan.no_class),
            "class_without_unit": len(plan.class_without_unit),
            "ambiguous": len(plan.ambiguous),
            "excluded": len(plan.excluded),
        },
        "changes": dict(sorted(changes.items())),
        "units_not_in_sheet": sorted(set(units) - matched),
        "class_without_unit": [
            {"brand": row.brand, "model": row.model, "device_id": device_id, "price": row.price}
            for row, device_id in plan.class_without_unit
        ],
        "no_class": [
            {"brand": row.brand, "model": row.model, "price": row.price, "bought": row.bought}
            for row in plan.no_class
        ],
        "ambiguous": [
            {"brand": row.brand, "model": row.model, "reason": reason}
            for row, reason in plan.ambiguous
        ],
        "excluded": [
            {"brand": row.brand, "model": row.model, "reason": reason}
            for row, reason in plan.excluded
        ],
        "errors": plan.errors,
    }


def write_proposal(proposal: dict[str, Any], path: Path = PROPOSAL_FILE) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "# Derived by collection.py - review, then `python collection.py apply`.\n"
        "# Gitignored: it names units and money, not specs.\n"
        + yaml.safe_dump(proposal, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    return path


# ------------------------------------------------------------------------- apply


def _unit_pattern(unit_id: str) -> re.Pattern[str]:
    return re.compile(r'^\s*-\s+unit_id:\s*"?' + re.escape(unit_id) + r'"?\s*$')


def _render_field(field_name: str, value: Any) -> list[str]:
    rendered = yaml.safe_dump({field_name: value}, sort_keys=False, allow_unicode=True)
    return ["    " + line for line in rendered.rstrip("\n").splitlines()]


def set_unit_fields(text: str, unit_id: str, values: dict[str, Any]) -> str:
    """Rewrite only the whitelisted keys inside one unit's block, keeping comments.

    A field the unit already has is replaced **in place**, so a price correction is a one-line diff
    and re-applying identical values changes nothing; only genuinely new fields are appended.
    """
    lines = text.splitlines()
    pattern = _unit_pattern(unit_id)
    start = next((index for index, line in enumerate(lines) if pattern.match(line)), None)
    if start is None:
        raise CollectionError(f"unit {unit_id!r} is not in inventory.yaml")
    end = start + 1
    while end < len(lines):
        line = lines[end]
        # The block ends at the next unit, or at the first line that returns to column 0
        # (another top-level key, or a section comment). Without the second test a unit that
        # happens to be last in the file swallows `cables:` and indents its fields under it,
        # which leaves a file that no longer parses.
        if re.match(r"^\s*-\s+unit_id:", line) or (line.strip() and not line[:1].isspace()):
            break
        end += 1

    block = lines[start:end]
    # Blank lines at the end are the separator before whatever follows, not part of the block.
    trailing: list[str] = []
    while block and not block[-1].strip():
        trailing.append(block.pop())

    kept: list[str] = []
    written: set[str] = set()
    for line in block:
        match = re.match(r"^    ([a-z_]+):", line)
        if match and match.group(1) in values:
            name = match.group(1)
            if name not in written:  # replace here; a duplicate key later in the block is dropped
                kept.extend(_render_field(name, values[name]))
                written.add(name)
            continue
        kept.append(line)

    added: list[str] = []
    for field_name in UNIT_FIELDS:
        if field_name in values and field_name not in written:
            added.extend(_render_field(field_name, values[field_name]))

    lines[start:end] = kept + added + trailing
    return "\n".join(lines) + ("\n" if text.endswith("\n") else "")


def apply_proposal(
    root: Path = ROOT, path: Optional[Path] = None, *, dry_run: bool = False
) -> dict[str, Any]:
    proposal_path = path or (root / "pricing" / "collection.proposal.yaml")
    if not proposal_path.exists():
        raise CollectionError("no collection proposal; run `python collection.py import` first")
    proposal = yaml.safe_load(proposal_path.read_text(encoding="utf-8")) or {}
    if proposal.get("errors"):
        raise CollectionError("the proposal has mapping errors: " + "; ".join(proposal["errors"]))
    changes: dict[str, Any] = proposal.get("changes") or {}
    if not changes:
        return {}

    target = root / "inventory.yaml"
    text = target.read_text(encoding="utf-8")
    for unit_id, delta in changes.items():
        values = {field_name: entry["new"] for field_name, entry in delta.items() if entry.get("new") is not None}
        text = set_unit_fields(text, unit_id, values)
    Inventory.model_validate(yaml.safe_load(text))
    if not dry_run:
        # Replaced, not rewritten: the owner's file holds serials and paid prices, so a crash
        # between truncate and write must not be able to leave a studio that no longer loads.
        atomic_write(target, text)
    return changes


# --------------------------------------------------------------------------- cli


def _context(root: Path = ROOT) -> tuple[Inventory, dict[str, DeviceDefinition]]:
    inventory, problem = load_inventory(root)
    if inventory is None:
        raise CollectionError(problem.message if problem else "inventory.yaml could not be loaded")
    devices, _ = load_device_classes(root)
    return inventory, devices


def _print_summary(proposal: dict[str, Any]) -> None:
    summary = proposal["summary"]
    print(
        f"owned rows {summary['owned_rows']} · matched units {summary['matched_units']} · "
        f"changes {summary['units_with_changes']} · no class {summary['no_device_class']} · "
        f"class without unit {summary['class_without_unit']} · ambiguous {summary['ambiguous']} · "
        f"excluded {summary['excluded']}"
    )
    for unit_id, delta in proposal["changes"].items():
        bits = ", ".join(f"{name}: {entry['old']!r} -> {entry['new']!r}" for name, entry in delta.items())
        print(f"  {unit_id}: {bits}")
    if proposal.get("class_without_unit"):
        print("class exists, no unit (propose a unit after review):")
        for item in proposal["class_without_unit"]:
            print(f"  - {item['brand']} {item['model']} -> {item['device_id']}")
    if proposal.get("ambiguous"):
        print("ambiguous (not imported):")
        for item in proposal["ambiguous"]:
            print(f"  - {item['brand']} {item['model']}: {item['reason']}")
    if proposal.get("errors"):
        print("mapping errors:")
        for error in proposal["errors"]:
            print(f"  - {error}")


def cmd_import(args: argparse.Namespace) -> int:
    csv_path = Path(args.csv) if args.csv else DEFAULT_CSV
    inventory, devices = _context()
    rows = read_sheet(csv_path)
    plan = plan_collection(rows, inventory, devices, load_mapping(Path(args.map) if args.map else MAP_FILE))
    proposal = build_proposal(plan, inventory, today=date.today(), source=str(csv_path.name))
    write_proposal(proposal, Path(args.out) if args.out else PROPOSAL_FILE)
    _print_summary(proposal)
    print(f"proposal written to {args.out or PROPOSAL_FILE}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    csv_path = Path(args.csv) if args.csv else DEFAULT_CSV
    inventory, devices = _context()
    plan = plan_collection(read_sheet(csv_path), inventory, devices, load_mapping())
    proposal = build_proposal(plan, inventory, today=date.today(), source=str(csv_path.name))
    _print_summary(proposal)
    print(
        f"{len(proposal['no_class'])} owned row(s) have no device class; "
        "they are an onboarding backlog, not units."
    )
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    changes = apply_proposal(dry_run=args.dry_run)
    if not changes:
        print("inventory is already up to date")
        return 0
    prefix = "would change" if args.dry_run else "changed"
    print(f"{prefix} {len(changes)} unit(s)")
    for unit_id, delta in changes.items():
        bits = ", ".join(f"{name}: {entry['old']!r} -> {entry['new']!r}" for name, entry in delta.items())
        print(f"  {unit_id}: {bits}")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Import the owner's collection sheet into inventory units.")
    sub = parser.add_subparsers(dest="command", required=True)

    imp = sub.add_parser("import", help="read the sheet and write a proposal")
    imp.add_argument("--csv", default="", help=f"default: {DEFAULT_CSV.name}")
    imp.add_argument("--map", default="", help="mapping file (default pricing/collection_map.yaml)")
    imp.add_argument("--out", default="", help="proposal path (default pricing/collection.proposal.yaml)")
    imp.set_defaults(func=cmd_import)

    report = sub.add_parser("report", help="print matched/gaps without writing")
    report.add_argument("--csv", default="")
    report.set_defaults(func=cmd_report)

    apply_cmd = sub.add_parser("apply", help="write the reviewed proposal into inventory.yaml")
    apply_cmd.add_argument("--dry-run", action="store_true")
    apply_cmd.set_defaults(func=cmd_apply)

    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except CollectionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())



