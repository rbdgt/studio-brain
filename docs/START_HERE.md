# Start here — how to open a task in this repo

One page for opening a task: the ritual, the brief to paste, and where a task starts. Everything else has an owner
(§5) — this page duplicates none of them.

## 1. The 60-second ritual

```powershell
python handoff.py --no-tests        # 15 lines: HEAD, tree, green bar, checkpoint/coverage/prices, next step, open items
python handoff.py --check           # is docs/HANDOFF.md fresh? (exit 1 = stale)
```

1. Read the brief: HEAD, dirty paths, green bar per rig, strict verdict, checkpoint freshness, onboarding gaps,
   price state, next step, open items, owner-gated facts.
2. If the checkpoint is **STALE**, regenerate: `python handoff.py --format md --out docs/HANDOFF.md` (the
   post-commit hook does this too; `.vscode/tasks.json` has brief / checkpoint / check as tasks).
3. Didn't write the last handoff? Read `docs/HANDOFF.md` §4 (open items) and §6 (the ready-made prompt).
4. Routing, MIDI or "is this patch legal?" question? Ask the MCP tools first
   (`get_studio_overview`, `validate_setup`, `get_effective_settings`) before opening any file.

## 2. The brief to paste

```text
Goal:        <one sentence, user-visible outcome>
Layer:       class | unit (inventory) | setup (rig) | cablebox (catalogue) | tooling | docs
Ids:         <rig / unit / device / cable ids the task touches>
Done when:   <a command output or an assertion, e.g. "validation --all OK and a test fails without the change">
Owner-gated: <none | what you will confirm on the hardware>
Out of scope:<e.g. other rigs, schema changes, new dependencies>
```

Why it works: the agent's first move is always to inspect the layers, so naming the **layer** (using the contract's
own scope names — a cablebox is a catalogue, not a layer) and the **ids** replaces exploration with verification.
**Done when** is what stops a task ending without a test; "make X better" or "continue" leaves scope to guesswork.

## 3. Which file does a task start in

| Task | First file | Green bar |
| :--- | :--- | :--- |
| Onboard a device | `manuals/<id>.md`, then `devices/<id>.yaml` | class validates + suite |
| Change a rig | `setups/<id>.yaml` | `validation.py --all` (`--strict` if owned) |
| Cables and prices | `cablebox.yaml` (rows come from the seed, not by hand) | `cablebox.py --check` + drift test |
| Owned cables | `inventory.yaml` → `cables[]` | `validation.py --all` + pick-list test |
| A validator rule | `validation.py` + one case in `tests/test_validation_rules.py` | full suite |
| The canvas (phase 3) | `graph.py` (view model), then `viewer.py` + `web/` | `tests/test_graph.py`, `tests/test_viewer.py`, `tests/test_canvas_contract.py`, `npm --prefix web test` (geometry) |
| Process / docs | `PROJECT_STATE.md` §7 | `handoff.py --check` |
| An audit pass | `docs/AUDIT.md` (paste its prompt into a fresh window) | `handoff.py --check` + the full suite |

The procedure behind each row (what to read, what to ask the owner) is `ARCHITECTURE.md` §10 A–H; the exact commands
are `docs/GENERATION.md`.

## 4. Three habits this page adds

- **Anchor "continue".** Name the §7 item number or the rig; otherwise the agent reconstructs intent from the
  transcript instead of from the repo.
- **One concern per task = one commit.** The post-commit hook refreshes the checkpoint, so a short task hands over
  cleanly for free.
- **Say which green bar you expect.** `validation.py --all` OK is the normal bar; `--strict` adds warnings-as-failures
  and is green today: an absent machine is not a warning to clear but a fact (`info`), so a **theoretical** rig stays legal.

## 5. Where every rule actually lives

| Question | Owner |
| :--- | :--- |
| May this fact live here? How do I judge a rig? | `ARCHITECTURE.md` (binding contract, §8 validation model, §10 workflows) |
| How must the agent behave? Prices? The handoff protocol? | `.clinerules` (rules 0–9; rule 8 is the handoff ladder and the "done" definition) |
| What is true now — open threads, next step? | `PROJECT_STATE.md` §7/§9, generated into `docs/HANDOFF.md` |
| Which command produces what? | `docs/GENERATION.md` |
| Where does a file live? | `docs/LAYOUT.md` |
| How do I open a task? | this page |
| How do I have the repo audited? | `docs/AUDIT.md` (findings only, in a fresh window) |

**Done** is defined once, in `.clinerules` rule 8: the green bar reported honestly, a `DONE`/`OPEN` item in
`PROJECT_STATE` §7, the checkpoint regenerated, and a commit whose message says *why*.
