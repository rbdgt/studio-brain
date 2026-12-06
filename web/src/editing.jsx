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
 * The palette, grouped the way the owner browses: type, then brand, then the **class**, then the
 * units that exist for it (item 103b).
 *
 * Class-first on purpose: `devices/` is the library of what a model can do and `inventory.yaml` is
 * which machines exist. The grouping arrives already made in `model.panels.classes`, so this file
 * joins nothing - a renderer that regrouped unit rows would be a second source of truth.
 *
 * A unit already in this rig is shown but disabled: "both Drehbanks are here" is information, not an
 * absence. A class with no unit offers *add a unit*, and *another unit* is always offered too, because
 * a second Drehbank is the common way a rig grows. `edit` opens the class form - a class is a thing
 * you can change from here now (item 109).
 */
export function DevicePalette({ classes, onPickUnit, onAddUnit, onEditClass, onAddNew }) {
  const [query, setQuery] = useState('');
  const groups = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const rows = needle
      ? classes.filter((row) =>
          [row.device_id, row.model, row.brand, ...row.category, ...row.units.map((unit) => unit.label)]
            .join(' ')
            .toLowerCase()
            .includes(needle),
        )
      : classes;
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
  }, [classes, query]);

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
      {classes.length === 0 ? (
        <p className="muted">No device class exists yet — add a machine that isn’t listed.</p>
      ) : null}
      {classes.length > 0 && groups.length === 0 ? <p className="muted">Nothing matches that.</p> : null}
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
                      <li key={row.device_id} className="palette-class">
                        <div className="palette-class-head">
                          <span className="palette-class-name">{row.model}</span>
                          {row.units.length > 0 && row.addable === 0 ? (
                            <span className="badge">in this rig</span>
                          ) : null}
                          {onEditClass ? (
                            <button
                              type="button"
                              className="link"
                              title="what this model can do — identity, ports and notes"
                              onClick={() => onEditClass(row.device_id)}
                            >
                              edit
                            </button>
                          ) : null}
                        </div>
                        {row.units.map((unit) => (
                          <button
                            key={unit.unit_id}
                            type="button"
                            className="palette-unit"
                            disabled={unit.in_rig}
                            title={unit.in_rig ? 'already in this rig' : `add ${unit.label}`}
                            onClick={() => onPickUnit(unit.unit_id)}
                          >
                            {unit.label}
                            {unit.owned ? null : <span className="badge">unowned</span>}
                            {unit.in_rig ? <span className="muted"> · in this rig</span> : null}
                          </button>
                        ))}
                        <button type="button" className="link palette-add-unit" onClick={() => onAddUnit(row.device_id)}>
                          {row.units.length ? '+ another unit' : '+ add a unit'}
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
