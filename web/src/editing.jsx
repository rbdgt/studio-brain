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
export function DevicePalette({ pool, onPick, onClose }) {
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
        <button type="button" className="link" onClick={onClose}>
          close
        </button>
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
    </div>
  );
}

/**
 * The cable, after the validator said the drop is legal. A type is optional on purpose: an
 * unnamed cable still saves and the build sheet marks it unpriced, which is more honest than
 * inventing a product.
 */
export function CablePrompt({ draft, cablebox, busy, onSave, onCancel }) {
  const [cableId, setCableId] = useState('');
  const [length, setLength] = useState('');
  const chosen = cablebox.find((item) => item.id === cableId);

  return (
    <div className="prompt" role="dialog" aria-label="Name the cable">
      <div className="verdict-head">
        <strong>legal cable</strong>
        <span className="verdict-route">
          {draft.from} &rarr; {draft.to}
        </span>
        <button type="button" className="link" onClick={onCancel}>
          cancel
        </button>
      </div>
      <label>
        Cable
        <select
          value={cableId}
          onChange={(event) => {
            setCableId(event.target.value);
            setLength('');
          }}
        >
          <option value="">no cable yet</option>
          {cablebox.map((item) => (
            <option key={item.id} value={item.id}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Length
        <select value={length} onChange={(event) => setLength(event.target.value)} disabled={!chosen}>
          <option value="">not stated</option>
          {(chosen?.lengths || []).map((cm) => (
            <option key={cm} value={cm}>
              {cm} cm
            </option>
          ))}
        </select>
      </label>
      <button
        type="button"
        className="primary"
        disabled={busy}
        onClick={() => onSave({ cable: chosen?.name ?? null, length_cm: length ? Number(length) : null })}
      >
        {busy ? 'saving…' : 'save cable'}
      </button>
    </div>
  );
}
