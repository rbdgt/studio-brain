# The canvas

The drawing layer for `graph.py`'s view model. React 19 + React Flow 13, built by Vite. **It renders; it never
judges.** No finding code appears in `web/src`: a finding can only show up because the view model already put it on a
node or a connection, and `tests/test_canvas_contract.py` fails if that ever stops being true.

```powershell
cd web; npm install                 # once - not `npm --prefix web install`, which fails from the root
cd ..; npm --prefix web run build    # -> web/dist (gitignored)
python viewer.py                     # http://127.0.0.1:8765
```

- **Developing:** `python viewer.py --api-only` and, in another terminal, `npm --prefix web run dev`
  (Vite on 5173 proxies `/api` to 8765).
- **Node 20 or newer** (this machine runs Node 21.6.1). Vite is pinned to **5.4** with a committed lockfile; the pin
  dates from a Node 21 box, where Vite 6 refused to start (`^18 || ^20 || >=22`). Vite 7 needs 20.19+/22.12+, so the
  bump is a one-line change when it is worth re-testing.
- **`web/dist` is generated and gitignored**, exactly like `runbooks/*`: never commit or hand-edit it, rebuild it.
  **The first run needs that build** - `python viewer.py` prints the command, `/` serves a page that repeats it, and
  `python viewer.py --check` reports `not built` or `stale` (a build older than `web/src`).
- **Read-only by design.** Dragging a machine rearranges the view for that session; dragging a socket onto another
  socket asks `/api/link-ok` (the validator's `port_link_ok`) and paints a preview edge. Neither writes a file.
  Saving a rig - connections, settings, and a persisted `layout:` - is phase 4, through `schema.py`.
- **One place for colour:** `src/severity.js` maps `error`/`warning`/`info` to a CSS class and an icon; `styles.css`
  holds every colour. Channel sharing is `info`, so it is blue, and the app could not make it red if it wanted to.
