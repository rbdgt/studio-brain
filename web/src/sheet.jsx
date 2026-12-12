import { useState } from 'react';

/**
 * Choose which parts of the build sheet to generate.
 *
 * The list is the model's (`panels.runbook_sections`), so the page cannot offer a part the generator
 * does not have - and a renamed or added section shows up here without a code change. Every box
 * starts ticked, because someone asking for a runbook usually wants the whole sheet.
 *
 * Nothing is stored: a selection belongs to the click that opens the sheet, not to the rig. An empty
 * selection is refused here rather than sent, because the server treats "no sections" as "all of
 * them" - which would print the opposite of what was asked.
 */
export function SheetDialog({ sections, busy, onClose, onOpen, onDownload }) {
  const [chosen, setChosen] = useState(() => new Set(sections.map((part) => part.id)));

  const toggle = (id) =>
    setChosen((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });

  const picked = sections.filter((part) => chosen.has(part.id)).map((part) => part.id);
  const empty = picked.length === 0;
  const blocked = empty || busy;

  return (
    <div className="modal" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <div className="modal-card" role="dialog" aria-modal="true" aria-label="Build sheet">
        <h2>Build sheet</h2>
        <p className="hint">Tick the parts to generate. The choice is not saved - it belongs to this click.</p>
        {sections.length === 0 ? (
          <p className="problem">
            This page has no parts to offer: the running <code>viewer.py</code> predates them. Restart it and reload.
          </p>
        ) : null}
        <ul className="sheet-parts">
          {sections.map((part) => (
            <li key={part.id}>
              <label>
                <input
                  type="checkbox"
                  checked={chosen.has(part.id)}
                  onChange={() => toggle(part.id)}
                  disabled={busy}
                />
                <span>{part.title}</span>
              </label>
            </li>
          ))}
        </ul>
        {empty ? <p className="problem">Tick at least one part - an empty sheet is not a sheet.</p> : null}
        <div className="sheet-actions">
          <button type="button" className="link" onClick={() => setChosen(new Set(sections.map((part) => part.id)))}>
            All
          </button>
          <button type="button" className="link" onClick={() => setChosen(new Set())}>
            None
          </button>
          <span className="spacer" />
          <button type="button" onClick={onClose}>
            Cancel
          </button>
          <button type="button" disabled={blocked} onClick={() => onDownload(picked)}>
            Download .md
          </button>
          <button type="button" className="primary" disabled={blocked} onClick={() => onOpen(picked)}>
            Open the page
          </button>
        </div>
      </div>
    </div>
  );
}
