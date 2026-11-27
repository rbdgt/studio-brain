"""Session handoff brief for Studio-Brain.

A context window ends mid-task far more often than at a clean boundary, so the
handoff must not depend on the ending session remembering what it did. This
module reads the repository itself - the three layers, `PROJECT_STATE.md` and
git - and prints two things:

    brief  ~15 lines: where the tree stands, the green bar, the next step
    md     a full checkpoint document for the next session

Nothing is inferred and nothing is invented: every line is a fact parsed out of
a file or a command. The only file written is the one you name with `--out`, and
the one line that describes that write is still a fact - a checkpoint written by
this run states that it was written (`fresh - written <time>`), while the file
already on disk is what `--check` judges.

Usage:
    python handoff.py                                  # brief on stdout
    python handoff.py --format md                     # checkpoint document
    python handoff.py --format md --out docs/HANDOFF.md
    python handoff.py --no-tests                      # skip the ~15 s suite

Read-only with respect to studio data: `devices/`, `setups/`, `inventory.yaml`
and `PROJECT_STATE.md` are never modified. See ARCHITECTURE.md section 10,
workflow G.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional

import cablebox
import coverage
from validation import (
    has_price,
    is_setup_file,
    load_device_classes,
    load_inventory,
    price_is_stale,
    validate_setup,
)

ROOT = Path(__file__).resolve().parent

# The handoff ladder, in percent of the context budget. Kept here so the brief,
# the tests and `.clinerules` rule 8 cannot drift apart.
PROTOCOL = (
    ("50", "check fit", "will this task finish inside the remaining budget? If not, checkpoint now."),
    ("70", "write the checkpoint", "append a PROJECT_STATE section 7 item, then `python handoff.py --format md --out docs/HANDOFF.md`"),
    ("85", "stop coding", "commit what works, regenerate the handoff, hand over."),
)

CLOSED_MARKERS = ("DONE", "RESOLVED", "FIXED", "CLOSED", "NOTE", "MOVED")
OPEN_MARKERS = ("OPEN", "PENDING", "TODO", "BLOCKED")

#: The generated checkpoint. Gitignored on purpose: it is derived, so the sources
#: (`PROJECT_STATE.md` plus git) are what travel and one command rebuilds the rest.
CHECKPOINT = Path("docs") / "HANDOFF.md"

#: Everything the checkpoint summarises. A change here makes the checkpoint stale.
CHECKPOINT_SOURCES = ("PROJECT_STATE.md", "inventory.yaml", "cablebox.yaml")

#: Installed by `python handoff.py --install-hook`; git hooks are machine-local, so this
#: is a convenience, never a guarantee. The hook never blocks a commit and never fails it.
POST_COMMIT_HOOK = """#!/bin/sh
# Regenerate the derived session checkpoint after each commit.
# Installed by `python handoff.py --install-hook`; delete this file to remove it.
PY="python"
if [ -x ".venv/Scripts/python.exe" ]; then PY=".venv/Scripts/python.exe"; fi
"$PY" handoff.py --format md --out docs/HANDOFF.md --no-tests >/dev/null 2>&1 || true
exit 0
"""


@dataclass
class RigStatus:
    """One setup and what validation says about it right now."""

    setup_id: str
    ok: bool
    errors: int
    warnings: int
    info: int
    codes: list[str] = field(default_factory=list)
    absent: list[str] = field(default_factory=list)


@dataclass
class Handoff:
    """Every fact a fresh session needs, already resolved."""

    generated: str
    branch: str
    commit: str
    subject: str
    dirty: list[str]
    test_line: str
    rigs: list[RigStatus]
    active_setup: str
    device_classes: int
    manuals: int
    units_owned: int
    units_total: int
    open_items: list[tuple[int, str]]
    closed_items: int
    next_step: str
    owner_pending: str
    resume_prompt: str
    checkpoint: str = ""
    coverage: str = ""
    prices: str = ""


# ------------------------------------------------------------------ extraction


def _git(root: Path, *args: str) -> str:
    """Run one git command; an empty string when git is unavailable.

    Only trailing newlines are stripped: `git status --porcelain` encodes the
    index and work-tree state in the first two columns, so a leading space is
    data and must survive.
    """
    try:
        result = subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, timeout=60, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.rstrip("\r\n") if result.returncode == 0 else ""


def section(text: str, number: str) -> str:
    """Return the body of `## <number>. ...` up to the next level-2 heading."""
    lines = text.splitlines()
    start: Optional[int] = None
    for index, line in enumerate(lines):
        if re.match(rf"^## {re.escape(number)}\.", line):
            start = index
            break
    if start is None:
        return ""
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if lines[index].startswith("## "):
            end = index
            break
    return "\n".join(lines[start:end])


def numbered_items(body: str) -> list[tuple[int, str]]:
    """Every `N. headline` entry in a section, headline only, continuation dropped."""
    items: list[tuple[int, str]] = []
    for line in body.splitlines():
        match = re.match(r"^(\d+)\.\s+(\S.*)$", line)
        if match:
            items.append((int(match.group(1)), match.group(2).strip()))
    return items


def is_open_item(headline: str) -> bool:
    """An explicit OPEN/PENDING/TODO marker wins; DONE/RESOLVED/FIXED is closed.

    Section 7 is a TODO list, so an unlabelled item counts as open - the safe
    direction when the alternative is losing work.
    """
    marker = headline.lstrip("*_ ").upper()
    if marker.startswith(OPEN_MARKERS):
        return True
    if marker.startswith(CLOSED_MARKERS):
        return False
    return True


def paragraph(body: str, prefix: str) -> str:
    """A `**Lead:** ...` paragraph including its lead, joined onto one line."""
    lines = body.splitlines()
    for index, line in enumerate(lines):
        if line.strip().startswith(prefix):
            parts = [line.strip()]
            for following in lines[index + 1 :]:
                if not following.strip():
                    break
                parts.append(following.strip())
            return " ".join(parts)
    return ""


def _flush(text: str) -> str:
    """Collapse Markdown emphasis that reads badly in a terminal brief."""
    return re.sub(r"\s+", " ", text.replace("**", "").replace("`", "")).strip()


def _without_lead(text: str) -> str:
    """Drop a leading `**Lead:**` so a labelled line does not repeat itself."""
    return re.sub(r"^\*\*[^*]+:\*\*\s*", "", text.strip())



def _checkpoint_brief(root: Path) -> str:
    """Is the generated checkpoint fresh? Same rule and wording as `--check`."""
    fresh, reason = checkpoint_state(root)
    head = _git(root, "rev-parse", "--short", "HEAD") or "(unknown)"
    if fresh:
        return f"fresh (HEAD {head})"
    return f"STALE - {reason}"


def written_checkpoint_line(book: "Handoff") -> str:
    """The freshness line for the checkpoint *this run writes*.

    `collect()` asks `checkpoint_state()` about the file on disk, which is the
    right answer for a brief printed to a terminal and the wrong one inside a
    document that is about to be written: a regeneration that was actually
    needed would describe itself as STALE and contradict `--check` a second
    later. Writing the file is what makes this line true; `--check` stays the
    arbiter of what is on disk.
    """
    return f"fresh - written {book.generated} (HEAD {book.commit or '(unknown)'})"


def _coverage_brief(root: Path) -> str:
    """What onboarding still owes. The collection sheet is owner data and gitignored,
    so a clean clone honestly reports 'unavailable' instead of failing."""
    try:
        ledger = coverage.build_ledger(root)
    except Exception:  # noqa: BLE001 - a missing sheet/catalog/inventory is a state, not a crash
        return "unavailable (collection sheet or catalog missing)"
    rows = ledger.rows
    done = [row for row in rows if row.next_action == "done"]
    parts = [f"{len(done)}/{len(rows)} onboarded"]
    upcoming = coverage.next_row(ledger)
    if upcoming is not None:
        parts.append(f"next {upcoming.device_id}: {upcoming.next_action}")
    if ledger.unmapped:
        parts.append(f"{len(ledger.unmapped)} owned row(s) unmapped")
    if ledger.errors:
        parts.append(f"{len(ledger.errors)} inconsistency(ies)")
    return "; ".join(parts)


def _prices_brief(root: Path, devices: dict[str, object]) -> str:
    """Catalogue age and class-estimate provenance, in one line."""
    parts: list[str] = []
    box_path = root / "cablebox.yaml"
    if box_path.exists():
        box = cablebox.load(box_path)
        offers = [offer for item in box.classes for offer in item.offers]
        checks = sorted(offer.checked for offer in offers if offer.checked)
        oldest = checks[0] if checks else "unknown"
        parts.append(f"catalogue {len(box.classes)} classes / {len(offers)} offers (oldest check {oldest})")
    else:
        parts.append("catalogue: none")

    def economics(name: str):
        return getattr(devices[name], "economics", None)

    stale = [name for name in devices if has_price(economics(name)) and price_is_stale(economics(name))]
    unsourced = [
        name
        for name in devices
        if has_price(economics(name)) and not getattr(economics(name), "price_checked", None)
    ]
    if stale or unsourced:
        bits = []
        if stale:
            bits.append(f"{len(stale)} stale estimate(s)")
        if unsourced:
            bits.append(f"{len(unsourced)} unsourced")
        parts.append("classes: " + ", ".join(bits))
    else:
        parts.append("class estimates: sourced")
    return "; ".join(parts)


def _test_line(root: Path, run: bool) -> str:
    """The suite result, or an honest 'not run'."""
    if not run:
        return "not run (drop --no-tests to include it)"
    try:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=900,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as problem:
        return f"could not run ({problem})"
    blob = result.stdout + result.stderr
    ran = re.search(r"Ran (\d+) tests?", blob)
    count = f" ({ran.group(1)} tests)" if ran else ""
    return ("OK" if result.returncode == 0 else "FAILED") + count


def _rigs(root: Path) -> list[RigStatus]:
    """Validate every real setup: not a template (`_…`), not a layout beside a rig."""
    rigs: list[RigStatus] = []
    for path in sorted((root / "setups").glob("*.yaml")):
        if not is_setup_file(path):
            continue
        report = validate_setup(path.stem, root=root)
        rigs.append(
            RigStatus(
                setup_id=report.setup_id or path.stem,
                ok=report.ok,
                errors=len(report.errors),
                warnings=len(report.warnings),
                info=len(report.info),
                codes=[finding.code for finding in report.errors + report.warnings],
                absent=[
                    finding.unit_id
                    for finding in report.info
                    if finding.code in ("UNIT_UNOWNED", "UNIT_UNAVAILABLE") and finding.unit_id
                ],
            )
        )
    return rigs


def _count(directory: Path, suffix: str) -> int:
    return len([path for path in directory.glob(f"*{suffix}") if not path.name.startswith("_")])


def collect(root: Path = ROOT, run_tests: bool = True) -> Handoff:
    """Resolve the whole handoff from the repository. Read-only."""
    state_text = (root / "PROJECT_STATE.md").read_text(encoding="utf-8")
    issues = section(state_text, "7")
    cont = section(state_text, "9")

    items = numbered_items(issues)
    open_items = [(number, headline) for number, headline in items if is_open_item(headline)]

    inventory, _ = load_inventory(root)
    units = inventory.units if inventory else []
    active_setup = (inventory.active_setup if inventory else "") or ""

    dirty = [line[3:] for line in _git(root, "status", "--porcelain").splitlines() if len(line) > 3]

    next_step = paragraph(cont, "**Next step:**")
    owner_pending = paragraph(cont, "**Owner-supplied facts still pending:**")

    commit = _git(root, "rev-parse", "--short", "HEAD")
    subject = _git(root, "log", "-1", "--pretty=%s")
    tree = "clean" if not dirty else f"dirty: {len(dirty)} path(s), e.g. {', '.join(dirty[:3])}"
    devices, _device_problems = load_device_classes(root)
    checkpoint_line = _checkpoint_brief(root)
    coverage_line = _coverage_brief(root)
    prices_line = _prices_brief(root, devices)
    prompt_lines = [
        "Read docs/START_HERE.md (how to open a task), PROJECT_STATE.md, ARCHITECTURE.md and .clinerules, "
        "then run `python handoff.py` for live state.",
        f"HEAD is {commit or '(unknown)'} {subject}; the working tree is {tree}.",
        f"Next step: {_flush(_without_lead(next_step)) or '(PROJECT_STATE section 9 states none)'}",
        f"Open items (PROJECT_STATE section 7): {', '.join(str(number) for number, _ in open_items) or 'none'}.",
        f"Owner-gated facts: {_flush(owner_pending) or 'none recorded'}",
        "Test first for any behaviour change, keep the green bar (tests + validation --all),",
        "then append a DONE/OPEN item to PROJECT_STATE section 7 and regenerate this handoff.",
    ]

    return Handoff(
        generated=datetime.now().strftime("%Y-%m-%d %H:%M"),
        branch=_git(root, "rev-parse", "--abbrev-ref", "HEAD") or "(unknown)",
        commit=commit,
        subject=subject,
        dirty=dirty,
        test_line=_test_line(root, run_tests),
        rigs=_rigs(root),
        active_setup=active_setup,
        device_classes=_count(root / "devices", ".yaml"),
        manuals=_count(root / "manuals", ".md"),
        units_owned=len([unit for unit in units if unit.owned]),
        units_total=len(units),
        open_items=open_items,
        closed_items=len(items) - len(open_items),
        next_step=next_step,
        owner_pending=owner_pending,
        resume_prompt="\n".join(prompt_lines),
        checkpoint=checkpoint_line,
        coverage=coverage_line,
        prices=prices_line,
    )


# -------------------------------------------------------------------- render


def _short(text: str, limit: int = 240) -> str:
    """Trim a paragraph at a word boundary so the brief stays brief."""
    flat = _flush(text)
    if len(flat) <= limit:
        return flat
    return flat[: limit - 1].rsplit(" ", 1)[0] + "..."


def _strict(book: Handoff) -> str:
    """Warnings are what `--strict` promotes, so they are what the brief reports."""
    blocking = [rig for rig in book.rigs if rig.errors or rig.warnings]
    if not blocking:
        return "GREEN - `validation.py --all --strict` passes"
    parts = [f"{rig.setup_id}: {', '.join(rig.codes) or 'error'}" for rig in blocking]
    return "RED - " + "; ".join(parts)


def _theoretical(book: Handoff) -> str:
    """Rigs whose participants are not all in the room: a fact about the studio, not a fault."""
    parts = [f"{rig.setup_id} ({', '.join(rig.absent)})" for rig in book.rigs if rig.absent]
    return "; ".join(parts)


def render_brief(book: Handoff) -> str:
    """Fifteen lines for a terminal: facts only, no prose."""
    tree = "clean" if not book.dirty else f"{len(book.dirty)} uncommitted: {', '.join(book.dirty[:4])}"
    if len(book.dirty) > 4:
        tree += f" (+{len(book.dirty) - 4} more)"
    green = "; ".join(
        f"{rig.setup_id} {'OK' if rig.ok else 'FAILED'}"
        + (f" (theoretical: {', '.join(rig.absent)})" if rig.absent else "")
        for rig in book.rigs
    ) or "no rigs"
    open_numbers = ", ".join(str(number) for number, _ in book.open_items) or "none"
    protocol = " | ".join(f"{share}% {label}" for share, label, _ in PROTOCOL)
    return "\n".join(
        [
            "# Resume: Studio-Brain",
            f"generated {book.generated} | branch {book.branch} | HEAD {book.commit or '(unknown)'}",
            f"HEAD: {book.subject or '(unknown)'}",
            f"Working tree: {tree}",
            f"Green bar: tests {book.test_line} | {green}",
            f"Strict bar: {_strict(book)}",
            f"Layers: {book.device_classes} classes | {book.manuals} manuals | "
            f"{book.units_total} units ({book.units_owned} owned) | "
            f"{len(book.rigs)} rigs, active {book.active_setup or '(none)'}",
            f"Checkpoint: {book.checkpoint or 'unknown'} | regenerate: python handoff.py --format md --out docs/HANDOFF.md",
            f"Coverage: {book.coverage or 'unknown'}",
            f"Prices: {book.prices or 'unknown'}",
            f"Next step: {_short(_without_lead(book.next_step)) or '(PROJECT_STATE section 9 states none)'}",
            f"Owner-gated: {_short(_without_lead(book.owner_pending)) or 'none recorded'}",
            f"Open items: {len(book.open_items)} of {len(book.open_items) + book.closed_items} "
            f"(PROJECT_STATE 7: {open_numbers})",
            "Read first: docs/START_HERE.md (how to open a task), PROJECT_STATE.md, ARCHITECTURE.md, .clinerules",
            f"Protocol: {protocol}",
        ]
    )

def render_markdown(book: Handoff) -> str:
    """The full checkpoint: everything a fresh session needs, already resolved."""
    theoretical = _theoretical(book)
    lines = [
        "# Studio-Brain checkpoint",
        "",
        f"_{book.generated} - generated by `python handoff.py --format md`. Derived, never hand-edited:_",
        "_the sources are `PROJECT_STATE.md`, the three layers and git._",
        "",
        "## 1. Where the tree stands",
        "",
        f"- Branch `{book.branch}`, HEAD `{book.commit}` - {book.subject}",
    ]
    if book.dirty:
        lines.append(f"- **{len(book.dirty)} uncommitted path(s)** - a task was in flight:")
        lines.extend(f"  - `{path}`" for path in book.dirty)
    else:
        lines.append("- Working tree clean - nothing was left half-written.")
    lines += [
        "",
        "## 2. Green bar",
        "",
        f"- Tests: {book.test_line}",
        "",
        "| rig | result | errors | warnings | info | codes |",
        "| :--- | :--- | ---: | ---: | ---: | :--- |",
    ]
    for rig in book.rigs:
        lines.append(
            f"| `{rig.setup_id}` | {'OK' if rig.ok else 'FAILED'} | {rig.errors} | "
            f"{rig.warnings} | {rig.info} | {', '.join(rig.codes) or '-'} |"
        )
    lines += [
        "",
        f"Strict bar: {_strict(book)}",
        *([f"- Theoretical: {theoretical}"] if theoretical else []),
        f"- Checkpoint file: {book.checkpoint or 'unknown'}",
        f"- Coverage: {book.coverage or 'unknown'}",
        f"- Prices: {book.prices or 'unknown'}",
        "",
        "## 3. The layers",
        "",
        f"- **{book.device_classes}** device classes, **{book.manuals}** normalized manuals",
        f"- **{book.units_total}** units, {book.units_owned} owned; active setup `{book.active_setup or '(none)'}`",
        f"- **{len(book.rigs)}** rigs: {', '.join(f'`{rig.setup_id}`' for rig in book.rigs) or 'none'}",
        "",
        "## 4. Still open (PROJECT_STATE section 7)",
        "",
    ]
    if book.open_items:
        lines.extend(f"- **{number}.** {headline}" for number, headline in book.open_items)
        lines += ["", f"_{book.closed_items} closed item(s) in the same section - no need to redo them._"]
    else:
        lines.append("Nothing open. Pick the next step from `ROADMAP.md`.")
    lines += [
        "",
        "## 5. Next step (PROJECT_STATE section 9)",
        "",
        book.next_step or "_None recorded._",
        "",
        book.owner_pending or "_No owner-gated facts recorded._",
        "",
        "## 6. Prompt for the next session",
        "",
        "```text",
        book.resume_prompt,
        "```",
        "",
        "## 7. Handoff protocol",
        "",
    ]
    lines.extend(f"- **{share}%** - **{label}**: {advice}" for share, label, advice in PROTOCOL)
    lines += [
        "- The brief is cheap: regenerate it at every task boundary, not only when the window is nearly full.",
        "",
    ]
    return "\n".join(lines)


def _newest_source(root: Path) -> tuple[Optional[Path], float]:
    """The most recently modified file the checkpoint summarises, and its timestamp."""
    candidates = [root / name for name in CHECKPOINT_SOURCES]
    candidates += sorted((root / "devices").glob("*.yaml"))
    candidates += sorted(path for path in (root / "setups").glob("*.yaml") if is_setup_file(path))
    newest: Optional[Path] = None
    newest_stamp = 0.0
    for path in candidates:
        try:
            stamp = path.stat().st_mtime
        except OSError:
            continue
        if stamp > newest_stamp:
            newest, newest_stamp = path, stamp
    return newest, newest_stamp


def checkpoint_state(root: Path = ROOT) -> tuple[bool, str]:
    """`(fresh, reason)`: is `docs/HANDOFF.md` newer than everything it summarises?

    Filesystem-only on purpose: it needs no git and no clock of its own. A checkout that
    touched the sources makes the checkpoint stale, which is exactly when it must be
    regenerated - the one failure mode a derived file has is being quietly out of date.
    """
    checkpoint = root / CHECKPOINT
    if not checkpoint.exists():
        return False, "no checkpoint yet"
    newest, stamp = _newest_source(root)
    try:
        written = checkpoint.stat().st_mtime
    except OSError:
        return False, "no checkpoint yet"
    if newest is not None and written < stamp:
        return False, f"older than {newest.relative_to(root).as_posix()}"
    return True, "fresh"


def in_flight_without_thread(root: Path = ROOT) -> str:
    """A warning when the tree holds uncommitted work and section 7 records no open item."""
    try:
        state = (root / "PROJECT_STATE.md").read_text(encoding="utf-8")
    except OSError:
        return ""
    dirty = [line for line in _git(root, "status", "--porcelain").splitlines() if len(line) > 3]
    if not dirty:
        return ""
    items = numbered_items(section(state, "7"))
    if any(is_open_item(headline) for _, headline in items):
        return ""
    return f"{len(dirty)} uncommitted path(s) but no open item in PROJECT_STATE section 7"


def check(root: Path = ROOT) -> tuple[int, str]:
    """One line and an exit code: 0 = the checkpoint is fresh, 1 = missing or stale."""
    fresh, reason = checkpoint_state(root)
    head = _git(root, "rev-parse", "--short", "HEAD") or "(unknown)"
    if fresh:
        line = f"checkpoint: fresh (HEAD {head})"
    else:
        line = f"checkpoint: STALE - {reason}; run: python handoff.py --format md --out docs/HANDOFF.md"
    warning = in_flight_without_thread(root)
    if warning:
        line += f" | warning: {warning}"
    return (0 if fresh else 1), line


def install_hook(root: Path = ROOT) -> Path:
    """Write `.git/hooks/post-commit`. Hooks are machine-local, so this is opt-in and disposable."""
    hooks = root / ".git" / "hooks"
    if not hooks.parent.is_dir():
        raise SystemExit(f"not a git repository (no {hooks.parent})")
    hooks.mkdir(parents=True, exist_ok=True)
    hook = hooks / "post-commit"
    hook.write_text(POST_COMMIT_HOOK, encoding="utf-8", newline="\n")
    try:
        hook.chmod(0o755)
    except OSError:
        pass
    return hook


def _emit(text: str) -> None:
    """Print without depending on the console codepage.

    A redirected stdout on Windows encodes with the console codepage (cp1252), and the
    brief quotes the repository verbatim, arrows and all - `python handoff.py > brief.txt`
    used to die with UnicodeEncodeError inside `print`. Reconfigure the stream to UTF-8
    when it can be (a real pipe can); otherwise write the characters that codepage knows
    and replace the rest, because a handoff that loses one glyph is still a handoff.
    """
    stream = sys.stdout
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (LookupError, OSError, ValueError):
            pass
    try:
        print(text, file=stream)
    except UnicodeEncodeError:
        encoding = getattr(stream, "encoding", None) or "ascii"
        print(text.encode(encoding, "replace").decode(encoding, "replace"), file=stream)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Hand the session over without losing the thread.")
    parser.add_argument("--format", choices=("brief", "md"), default="brief")
    parser.add_argument("--out", type=Path, default=None, help="write here instead of stdout")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--no-tests", action="store_true", help="skip the unittest suite")
    parser.add_argument(
        "--check", action="store_true", help="exit 1 when docs/HANDOFF.md is missing or older than its sources"
    )
    parser.add_argument(
        "--install-hook", action="store_true", help="install .git/hooks/post-commit to refresh the checkpoint"
    )
    args = parser.parse_args(argv)

    if args.install_hook:
        _emit(f"installed {install_hook(args.root)}")
        return 0
    if args.check:
        code, line = check(args.root)
        _emit(line)
        return code

    book = collect(root=args.root, run_tests=not args.no_tests)
    if args.out is not None:
        # The line belongs to the document this run writes, not to the one on disk:
        # otherwise a regeneration that was actually needed stamps itself STALE.
        book.checkpoint = written_checkpoint_line(book)
    text = render_brief(book) if args.format == "brief" else render_markdown(book)
    if args.out is None:
        _emit(text)
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text + "\n", encoding="utf-8")
    _emit(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

