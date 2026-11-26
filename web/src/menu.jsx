import { useEffect, useRef, useState } from 'react';

/**
 * The window's command bar. Every entry is an operation the app already performs - a menu is a
 * second way to reach a command, never a place to invent one. Duplicated panel controls were
 * removed when the command moved here, so the panel is left with state, not buttons.
 */
export function MenuBar({ menus }) {
  const [open, setOpen] = useState(null);
  const barRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const onPointerDown = (event) => {
      if (!barRef.current?.contains(event.target)) setOpen(null);
    };
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setOpen(null);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [open]);

  return (
    <nav className="menubar" ref={barRef} aria-label="Main menu">
      <span className="menubar-title">Studio-Brain</span>
      {menus.map(([name, items]) => (
        <div className="menu-root" key={name}>
          <button
            type="button"
            className={`menu-trigger${open === name ? ' is-open' : ''}`}
            aria-haspopup="menu"
            aria-expanded={open === name}
            onClick={() => setOpen(open === name ? null : name)}
            onMouseEnter={() => {
              if (open) setOpen(name);
            }}
          >
            {name}
          </button>
          {open === name ? (
            <div className="menu-pop" role="menu" aria-label={name}>
              {items.map((item, index) =>
                item === null ? (
                  <div className="menu-sep" key={`separator-${index}`} role="separator" />
                ) : (
                  <button
                    key={item.label}
                    type="button"
                    role="menuitem"
                    className="menu-entry"
                    disabled={item.disabled}
                    onClick={() => {
                      setOpen(null);
                      item.run();
                    }}
                  >
                    <span>{item.label}</span>
                    {item.hint ? <span className="menu-hint">{item.hint}</span> : null}
                  </button>
                ),
              )}
            </div>
          ) : null}
        </div>
      ))}
    </nav>
  );
}

const SHORTCUTS = [
  ['Ctrl + Z', 'Undo'],
  ['Ctrl + Shift + Z  /  Ctrl + Y', 'Redo'],
  ['Ctrl + Shift + A', 'Add a device'],
  ['1 – 4', 'Rig / Device / Cable / Findings'],
  ['F', 'Fit the rig to the window'],
  ['Delete', 'Remove the selected cable or machine'],
  ['Esc', 'Dismiss a verdict, menu or this dialog'],
  ['?', 'This list'],
];

/** Help > Keyboard shortcuts: the same commands the menus offer, on the keyboard. */
export function ShortcutsDialog({ onClose }) {
  return (
    <div className="modal" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <div className="modal-card" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts">
        <h2>Keyboard shortcuts</h2>
        <dl className="shortcuts">
          {SHORTCUTS.map(([keys, action]) => (
            <div className="shortcut" key={keys}>
              <dt>{keys}</dt>
              <dd>{action}</dd>
            </div>
          ))}
        </dl>
        <button type="button" className="modal-close" onClick={onClose}>
          Close
        </button>
      </div>
    </div>
  );
}
