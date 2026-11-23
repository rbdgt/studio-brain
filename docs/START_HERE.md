# Start here — how to open a task in this repo

One page: the ritual, the brief to paste, and which file a task starts in. The authority stays elsewhere —
[`ARCHITECTURE.md`](../ARCHITECTURE.md) (the three layers), [`.clinerules`](../.clinerules) (operating rules),
[`PROJECT_STATE.md`](../PROJECT_STATE.md) (open items and the next step), [`docs/GENERATION.md`](GENERATION.md)
(every command).

## 1. The 60-second ritual

```powershell
python handoff.py --no-tests        # 13 lines: HEAD, tree, green bar, next step, open items
python handoff.py --check           # is docs/HANDOFF.md fresh? (exit 1 = stale)
```

1. Read the brief: HEAD, dirty paths, green bar per rig, strict verdict, next step, open items, owner-gated facts.
2. If `--check` says **STALE**, regenerate: `python handoff.py --format md --out docs/HANDOFF.md` (the
   post-commit hook does this too; `.vscode/tasks.json` has both as tasks).
3. Didn't write the last handoff? Read `docs/HANDOFF.md` §4 (open items) and §6 (the ready-made prompt) —
   that is what the checkpoint is for.
4. Routing, MIDI or "is this patch legal?" question? Ask the MCP tools first
   (`get_studio_overview`, `validate_setup`, `get_effective_settings`) before opening any file.

## 2. The brief to paste

```text
Goal:        <one sentence, user-visible outcome>
Layer:       class | inventory | setup | cablebox | tooling | docs
Ids:         <rig / unit / device / cable ids the task touches>
Done when:   <a command output or an assertion, e.g. "validation --all OK and a test fails without the change">
Owner-gated: <none | what you will confirm on the hardware>
Out of scope:<e.g. other rigs, schema changes, new dependencies>
```

Why it works: the agent's first move is always to inspect the layers, so naming the **layer** and the **ids**
replaces exploration with verification; naming **Done when** is what stops a task ending without a test.
"Make X better" or "continue" leaves the scope to guesswork.

## 3. Which file does a task start in

| Task | Start in | Green bar |
| :--- | :--- | :--- |
| Onboard a device | `manuals/<id>.md` → `devices/<id>.yaml` (follow `devices/_example.yaml`) → one unit in `inventory.yaml` | class validates + suite |
| Change a rig | `setups/<id>.yaml` → `validation.py --setup <id>` → `runbook.py --setup <id>` | validation OK (`--strict` if owned) |
| Cables and prices | `pricing/cablebox_queries.yaml` → seed → observation → a row in `cablebox.yaml` | `cablebox.py --check` + drift test |
| Owned cables | `inventory.yaml` → `cables[]` | `validation.py --all` + pick-list test |
| A validator rule | the finding code in `validation.py` + one case in `tests/test_validation_rules.py` | full suite |
| The canvas (phase 3) | extend `graph.py` (view model), then the renderer | `tests/test_graph.py` |
| Process / docs | a `PROJECT_STATE` §7 item, then regenerate the checkpoint | `handoff.py --check` |

## 4. Habits that save the most time

- **One concern per task = one commit.** The post-commit hook refreshes the checkpoint, so a short task hands
  over cleanly for free.
- **Behaviour change → test first; data change → validation stays green.** They are different tasks; mixing
  them produces a commit nobody can review.
- **Never hand-edit generated files**: `schemas/*.json`, `runbooks/*`, `docs/HANDOFF.md`. Edit the source,
  regenerate.
- **Say whether `--strict` must be green.** `fsh_live_2` is red by design (unowned MPC); "strict green" means
  fixing the inventory, not the rig.
- **"Continue" needs an anchor** — name the §7 item number or the rig, otherwise the agent reconstructs intent
  from the transcript.
- **Plan mode first, Act second**: you get the layer/file plan and the tradeoffs before anything is written.

## 5. What "done" looks like

Green bar reported honestly (tests + `validation.py --all`, plus `--strict` when required) → a `DONE` or
`OPEN` item appended to `PROJECT_STATE` §7 → checkpoint regenerated (`handoff.py --check` green) → a commit whose
message says **why**, not just what.
