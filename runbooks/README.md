# Runbooks

Every generated build sheet lands here, named after its setup: `runbooks/<setup_id>.md` (for the agent and
for reading) and `runbooks/<setup_id>.html` (the A4 print sheet - open it and use **Ctrl+P -> A4 -> Save as PDF**).

```powershell
python runbook.py --setup fsh_live                  # -> runbooks/fsh_live.md
python runbook.py --setup fsh_live --format html    # -> runbooks/fsh_live.html
python runbook.py --setup fsh_live --stdout         # print it, write nothing
python runbook.py --setup fsh_live --no-appendices  # sections 1-3 only (one-page field guide)
python runbook.py --setup fsh_live --out D:\print   # another directory, same file name
```

- **It is a field guide, not a state dump.** Sections 1-3 are the work: machines with roles and prices, the cable
  list with unit and line totals, the patch order in human names (one checkbox per cable), then one configuration
  card per device (the router is a card too). Appendices A-E carry the reference: power and adapters, channel plan,
  controller maps (two columns per bank), troubleshooting, rig notes.
- **Prices are two-tier.** What a machine cost is `price_paid_eur` (+ `price_extra_eur` for repairs, both shown on the
  row and added to the total) on its inventory unit; a model you do not own shows `economics.msrp_eur` (in production)
  or `typical_used_range_eur` (discontinued); cable prices live in the rig's `costs:` block. Unknown lines print `—`
  and are counted as unpriced - never guessed.

- **Derived, never stored.** A sheet is one command away from `setups/<setup_id>.yaml`, so git ignores the real
  rigs' sheets. Regenerate instead of committing them; if you need something durable, print the HTML to PDF.
- **`example_desk.md` / `example_desk.html` are committed.** They are the output for the template rig
  (`setups/_example_desk.yaml`) and `tests/test_runbook.py` fails the moment they drift from the generator.
- **Never hand-edit a sheet.** Change the setup, then regenerate. A finding you disagree with belongs in
  `validation.py` (with a test), never patched into the document.
- The folder holds one file per rig and format: no dated copies, no per-user names. `--stdout` exists for
  pipes and for agents that want the text without a file.
