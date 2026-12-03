import { useMemo, useState } from 'react';

/** Right-click on the canvas: one action today, and the place the next one goes. */
export function CanvasMenu({ at, onAddDevice, onClose }) {
  return (
    <div className="menu" style={{ left: at.x, top: at.y }} onMouseLeave={onClose} role="menu">
      <button type="button" className="menu-item" role="menuitem" onClick={onAddDevice}>
        Add device ▸
      </button>
    </div>
  );
}

/**
 * The palette, grouped the way gear is talked about: type, then brand, then the unit. A device
 * with several categories appears under each of them, so nothing hides behind an accident of tag
 * order. Units already in the rig are not in `pool` at all - the server removed them.
 */
export function DevicePalette({ pool, onPick, onAddNew }) {
  const [query, setQuery] = useState('');
  const groups = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const rows = needle
      ? pool.filter((row) =>
          [row.unit_id, row.label, row.model, row.brand, ...row.category]
            .join(' ')
            .toLowerCase()
            .includes(needle),
        )
      : pool;
    const byType = new Map();
    for (const row of rows) {
      for (const type of row.category.length ? row.category : ['(uncategorised)']) {
        if (!byType.has(type)) byType.set(type, new Map());
        const brands = byType.get(type);
        if (!brands.has(row.brand)) brands.set(row.brand, []);
        brands.get(row.brand).push(row);
      }
    }
    return [...byType.entries()].sort(([a], [b]) => a.localeCompare(b));
  }, [pool, query]);

  return (
    <div className="palette" role="dialog" aria-label="Add a device">
      <header className="palette-head">
        <input
          autoFocus
          aria-label="Search gear"
          placeholder="Search gear…"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
        />
      </header>
      {pool.length === 0 ? <p className="muted">Every machine in the inventory is already in this rig.</p> : null}
      {pool.length > 0 && groups.length === 0 ? <p className="muted">Nothing matches that.</p> : null}
      <div className="palette-body">
        {groups.map(([type, brands]) => (
          <section key={type}>
            <h3>{type}</h3>
            {[...brands.entries()]
              .sort(([a], [b]) => a.localeCompare(b))
              .map(([brand, rows]) => (
                <div key={brand} className="palette-brand">
                  <span className="palette-brand-name">{brand}</span>
                  <ul>
                    {rows.map((row) => (
                      <li key={row.unit_id}>
                        <button type="button" className="palette-unit" onClick={() => onPick(row)}>
                          {row.model}
                          <span className="muted"> · {row.label}</span>
                          {row.owned ? null : <span className="badge">unowned</span>}
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
          </section>
        ))}
      </div>
      {onAddNew ? (
        <footer className="palette-foot">
          <button type="button" className="link" onClick={onAddNew}>
            Not in the list? Add a machine…
          </button>
        </footer>
      ) : null}
    </div>
  );
}
