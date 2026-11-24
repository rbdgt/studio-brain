# The canvas

The drawing layer for `graph.py`'s view model. React 19 + React Flow 13, built by Vite. **It renders; it never
judges.** No finding code appears in `web/src`: a finding can only show up because the view model already put it on a
node or a connection, and `tests/test_canvas_contract.py` fails if that ever stops being true.

```powershell
npm --prefix web install            # once
npm --prefix web run build          # -> web/dist (gitignored)
python viewer.py                    # http://127.0.0.1:8765
```

- **Developing:** `python viewer.py --api-only` and, in another terminal, `npm --prefix web run dev`
  (Vite on 5173 proxies `/api` to 8765).
- **Node 20 or newer.** Vite is pinned to **5**: Vite 6 refuses Node 21 (`^18 || ^20 || >=22`), Vite 7/8 need
  20.19+/22.12+. Moving to Vite 7 is a one-line change once the machine runs Node 22 LTS.
- **`web/dist` is generated.** Never commit or hand-edit it; rebuild instead. It is gitignored for the same reason
  `runbooks/*` is.
- **Read-only by design.** Dragging a machine rearranges the view for that session; dragging a socket onto another
  socket asks `/api/link-ok` (the validator's `port_link_ok`) and paints a preview edge. Neither writes a file.
  Saving a rig - connections, settings, and a persisted `layout:` - is phase 4, through `schema.py`.
- **One place for colour:** `src/severity.js` maps `error`/`warning`/`info` to a CSS class and an icon; `styles.css`
  holds every colour. Channel sharing is `info`, so it is blue, and the app could not make it red if it wanted to.
