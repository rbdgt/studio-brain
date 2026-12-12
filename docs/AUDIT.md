# Audit brief — how to have this repo checked

*Hand this to a **fresh context window running at higher reasoning**. It supersedes the generic
prompt in `docs/HANDOFF.md` §6, which is for ordinary task windows. An audit is read-only: findings,
never edits. Fixes happen afterwards, in their own window, one concern per commit.*

## The prompt

You are auditing the Studio-Brain repository for **correctness of reasoning**, not for style.

READ FIRST, IN THIS ORDER, BEFORE ANY JUDGEMENT:

    docs/START_HERE.md             how a task opens: the ritual, the layers, the green bar
    docs/HANDOFF.md                the generated checkpoint: HEAD, green bar, open items, next step
    ARCHITECTURE.md                the binding three-layer contract (§8 validation, §10 workflows)
    .clinerules                    how an agent must behave (rules 0-9)
    PROJECT_STATE.md §7 and §9     the threads, of which the open ones are the live work

Then run `python handoff.py` and treat its output as the truth about the tree. Do not trust any
number quoted in this prompt, including the ones below: where they disagree with the command, the
command wins and the disagreement is itself a finding.

WHAT YOU ARE AUDITING

Not the device classes and not the normalized manuals: the PDFs they came from are not on this
machine (`Y:\` is absent), so a finding there cannot be verified and would be a guess dressed as a
verdict. Audit the seams, where drift actually lives:

  S1  docs <-> commands.   Every command in docs/GENERATION.md, docs/START_HERE.md, .clinerules and
                           the READMEs: does it still run, and is it the command a person reads *at
                           the point of use* — the viewer's own 503 page and startup note, the VS
                           Code tasks, the canvas menu? (A right doc beside a wrong hint was a real
                           defect on 2026-12-12: `docs/GENERATION.md` and `viewer.py` disagreed for
                           a week, and two tests pinned the wrong one.)

  S2  contract <-> code.   ARCHITECTURE.md and .clinerules against what the code does: no active
                           value in a device class; no configuration on a unit; presentation only in
                           `setups/<id>.layout.yaml`; one writer per file; `validation.py` is the
                           arbiter; channel sharing is info, never an error; a generated artefact is
                           derived and never hand-edited.

  S3  claim <-> test.      For each claim the repository makes about itself, name the test that fails
                           if the claim is violated — then open that test. A test that cannot fail, or
                           one whose name promises more than it asserts, is a finding of the same
                           weight as a bug.

  S4  duplicated truth.    Two places holding one fact with nothing tying them together.

  S5  numbers.             Every count in prose (classes, manuals, units, rigs, tests, coverage,
                           price observations) against a command that prints it.

THE ONE QUESTION THAT FINDS MOST OF IT

For every invariant in ARCHITECTURE.md §8, ask: "which test fails if this is violated?" If the answer
is "none", that is a finding; if the answer is a test, read the test before believing it.

DO NOT RE-LITIGATE — these are decisions, not defects

  - The closed items in PROJECT_STATE §7. Read them before calling something new.
  - Documented limitations: cable pairs still sharing a line on `fsh_live_2`; `routeCable`'s last
    resort may draw a cable across a card when no channel is free; per-section page breaks are not
    implemented yet.
  - Owner-gated facts, which no reasoning can settle: the items §7 lists as open when you read it
    (2026-12-12: 4, 5, 25, 35, 37, 48, 55, 78, 82, 94, 114).
  - `fsh_live_2` is *theoretical* (its MPC is not owned). That is info, never an error.

PRE-AUDIT DOUBTS — verify or refute each; do not assume the previous agent was right

  D1  `web/src/routing.js` mirrors metrics that live in `web/src/styles.css` and `graph.py`
      (`CARD_HEADER` 44, `SOCKET_ROW` 22, `CARD_BORDER` 1, `HANDLE_OUTSET` 16). No test ties them, so
      the estimator can drift and the only symptom is a cable starting a few pixels off its socket.
      Question: guard the duplication with a test, or delete it by publishing the metrics in the
      graph payload so `routing.js` consumes them?

  D2  `runbook.resolve_sections("")` returns **all** sections, not none — `""`, `"all"` and `None`
      are the same value. The canvas refuses an empty selection; the API and the MCP tool do not.
      Question: is that a defensible contract, or a trap that should be an error?

  D3  `graph.py` imports `runbook` (for `Names` and now `SECTIONS`). Is the dependency direction
      still sound, or has the read-only view model quietly started depending on the generator's
      presentation vocabulary?

OUTPUT — findings only, in this shape, ordered by severity

  FINDING <n> | ERROR | RISK | DEBT | DOC-DRIFT | <file>:<line>
    claim      : what the repository says or implies
    evidence   : the command and its output, or the assertion that is missing
    fix        : the smallest change that would settle it
    owner-gated: yes | no

Rules for the findings:

  - No finding without a file, a line, and something that demonstrates it.
  - "This feels fragile" is not a finding. Name the failure or drop it.
  - A finding is not a fix: change no file in this pass, and commit nothing.
  - Rank ERROR (a claim is false, or a test that cannot fail) above DOC-DRIFT above DEBT above RISK.
  - If you disagree with a decision recorded in §7, say so explicitly and let the owner decide — do
    not assume the decision was wrong because it is undocumented.

END THE AUDIT WITH

  1. The findings, numbered.
  2. A verdict on each of D1–D3: confirmed / refuted / needs the owner.
  3. Three things you would look at next with another window.
  4. The one thing you believe the previous agent got wrong, stated plainly.

## After the audit

Findings become threads, not sentences: append each as an `OPEN <date> - audit: <finding>` item to
`PROJECT_STATE` §7 (or save the report as `docs/AUDIT-<date>.md` and cite it), then
`python handoff.py --format md --out docs/HANDOFF.md`. Fixes go in a **separate** window, one concern
per commit, each with the test that would have caught it.
