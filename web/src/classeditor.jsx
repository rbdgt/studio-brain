import { useMemo, useState } from 'react';

const PORT_FIELDS = [
  ['id', 'Port id'],
  ['label', 'Chassis label'],
  ['dir', 'Direction'],
  ['signal', 'Signal'],
  ['connector', 'Connector'],
  ['level', 'Level'],
];

const BLANK_ROW = {
  raw: {},
  values: { id: '', label: '', dir: 'in', signal: 'audio', connector: 'ts_1_4', level: '' },
};

/** One notes entry per line: the schema stores a list, and a list diffs one line at a time. */
const lines = (text) => text.split('\n').map((line) => line.trim()).filter(Boolean);
const joined = (list) => (list || []).join('\n');

/** The form's own state, taken once from the server: what is dirty is what differs from this. */
function draftOf(form) {
  const identity = form.identity || {};
  const notes = form.notes || {};
  return {
    identity: {
      manufacturer: identity.manufacturer || '',
      model: identity.model || '',
      brand: identity.brand || '',
      manual_ref: identity.manual_ref || '',
      category: identity.category || [],
    },
    ports: (form.ports || []).map((port) => ({
      raw: port,
      values: {
        id: port.id || '',
        label: port.label || '',
        dir: port.dir || 'in',
        signal: port.signal || 'audio',
        connector: port.connector || 'ts_1_4',
        level: port.level || '',
      },
    })),
    notes: {
      summary: notes.summary || '',
      cautions: joined(notes.cautions),
      limitations: joined(notes.limitations),
    },
  };
}

/**
 * The identity a save sends: the loaded block with the typed fields overlaid, so a key this form does
 * not show survives. `brand` and `manual_ref` are removed rather than blanked - the schema says a
 * brand is a name, and an empty string is not one.
 */
function identityChange(loaded, draft) {
  const next = {
    ...(loaded || {}),
    manufacturer: draft.manufacturer.trim(),
    model: draft.model.trim(),
    category: draft.category,
  };
  const brand = draft.brand.trim();
  const manual = draft.manual_ref.trim();
  if (brand) next.brand = brand;
  else delete next.brand;
  if (manual) next.manual_ref = manual;
  else delete next.manual_ref;
  return next;
}

/**
 * One port row as the file should hold it: every key the class had, with only the columns that
 * actually changed written over it. A `pair_with` link or a port's own note is never lost because the
 * table does not show it, and an untouched row is byte-identical.
 */
function portChange(row) {
  const next = { ...row.raw };
  for (const [key] of PORT_FIELDS) {
    const value = row.values[key].trim() === '' ? null : row.values[key].trim();
    const was = row.raw[key] == null || row.raw[key] === '' ? null : String(row.raw[key]);
    if (value === was) continue;
    if (value === null) delete next[key];
    else next[key] = value;
  }
  return next;
}

function notesChange(draft) {
  return {
    summary: draft.summary.trim() || null,
    cautions: lines(draft.cautions),
    limitations: lines(draft.limitations),
  };
}

/**
 * Edit one device class - layer 1 - from the canvas (item 103a / 106c).
 *
 * A pure form: it sends nothing. `App` owns the single operation (`PATCH /api/devices/{id}`), so the
 * canvas keeps one HTTP seam and a refusal comes back here as text. What it edits is exactly what the
 * server lets it edit - **identity, ports and the class's notes** - and every other block is named as
 * kept verbatim, because a CC map, a part layout or a price band is not something a browser has any
 * business rewriting. Every option list is `GET /api/vocabulary`, read from `schema.py`.
 *
 * The fingerprint the form was loaded with goes back with the save: if the class changed on disk in
 * the meantime the write is refused instead of undoing somebody else's edit.
 */
export function ClassEditor({ form, vocabulary, busy, onCancel, onSubmit }) {
  const [initial] = useState(() => draftOf(form));
  const [identity, setIdentity] = useState(initial.identity);
  const [ports, setPorts] = useState(initial.ports);
  const [notes, setNotes] = useState(initial.notes);
  const [problem, setProblem] = useState(null);

  const categories = useMemo(() => {
    const known = vocabulary.categories;
    const extra = (form.identity?.category || []).filter((item) => !known.includes(item));
    return [...known, ...extra];
  }, [vocabulary, form]);

  const dirty = useMemo(
    () => ({
      identity: JSON.stringify(identity) !== JSON.stringify(initial.identity),
      ports:
        JSON.stringify(ports.map((row) => row.values)) !==
        JSON.stringify(initial.ports.map((row) => row.values)),
      notes: JSON.stringify(notes) !== JSON.stringify(initial.notes),
    }),
    [identity, ports, notes, initial],
  );
  const anyDirty = dirty.identity || dirty.ports || dirty.notes;

  const setField = (name, value) => setIdentity((current) => ({ ...current, [name]: value }));
  const setPort = (index, name, value) =>
    setPorts((current) =>
      current.map((row, at) =>
        at === index ? { ...row, values: { ...row.values, [name]: value } } : row,
      ),
    );
  const toggleCategory = (category) =>
    setIdentity((current) => ({
      ...current,
      category: current.category.includes(category)
        ? current.category.filter((item) => item !== category)
        : [...current.category, category],
    }));

  const options = (list) =>
    list.map((value) => (
      <option key={value} value={value}>
        {value}
      </option>
    ));

  const submit = async (event) => {
    event.preventDefault();
    setProblem(null);
    const changes = {};
    if (dirty.identity) changes.identity = identityChange(form.identity, identity);
    if (dirty.ports) {
      const filled = ports.filter((row) => row.values.id.trim() || row.values.label.trim());
      const half = filled.filter((row) => !row.values.id.trim() || !row.values.label.trim());
      if (half.length) {
        setProblem('every port needs an id and a chassis label');
        return;
      }
      changes.ports = filled.map(portChange);
    }
    if (dirty.notes) changes.notes = notesChange(notes);
    if (Object.keys(changes).length === 0) {
      setProblem('nothing changed');
      return;
    }
    try {
      await onSubmit({ changes });
    } catch (error) {
      setProblem(String(error.message || error));
    }
  };

  return (
    <div
      className="modal"
      role="presentation"
      onMouseDown={(event) => event.target === event.currentTarget && onCancel()}
    >
      <form className="modal-card wide" onSubmit={submit} aria-label="Edit this device class">
        <h2>Edit the class · {form.device_id}</h2>
        <p className="muted">
          Layer 1 — what this model can do, not where anything is set. A current menu value belongs to
          the rig; a spec belongs here. Nothing is guessed: an empty field stays “not stated”.
        </p>
        <div className="wizard">
          <div className="wizard-pair">
            <label>
              Manufacturer
              <input
                autoFocus
                value={identity.manufacturer}
                onChange={(event) => setField('manufacturer', event.target.value)}
              />
            </label>
            <label>
              Model
              <input
                value={identity.model}
                onChange={(event) => setField('model', event.target.value)}
              />
            </label>
          </div>
          <div className="wizard-pair">
            <label>
              Brand (menus and cards)
              <input value={identity.brand} onChange={(event) => setField('brand', event.target.value)} />
            </label>
            <label>
              Normalized manual
              <input
                value={identity.manual_ref}
                placeholder="manuals/…"
                onChange={(event) => setField('manual_ref', event.target.value)}
              />
            </label>
          </div>

          <fieldset className="wizard-categories">
            <legend>Category</legend>
            {categories.map((category) => (
              <label key={category}>
                <input
                  type="checkbox"
                  checked={identity.category.includes(category)}
                  onChange={() => toggleCategory(category)}
                />
                {category}
              </label>
            ))}
          </fieldset>

          <table className="wizard-ports">
            <thead>
              <tr>
                {PORT_FIELDS.map(([key, label]) => (
                  <th key={key}>{label}</th>
                ))}
                <th />
              </tr>
            </thead>
            <tbody>
              {ports.map((row, index) => (
                <tr key={`${row.raw.id || 'new'}:${index}`}>
                  {PORT_FIELDS.map(([key]) => (
                    <td key={key}>
                      {key === 'dir' || key === 'signal' || key === 'connector' || key === 'level' ? (
                        <select
                          value={row.values[key]}
                          onChange={(event) => setPort(index, key, event.target.value)}
                        >
                          {key === 'level' ? <option value="">—</option> : null}
                          {options(
                            key === 'dir'
                              ? vocabulary.port_dirs
                              : key === 'signal'
                                ? vocabulary.signals
                                : key === 'connector'
                                  ? vocabulary.connectors
                                  : vocabulary.levels,
                          )}
                        </select>
                      ) : (
                        <input
                          value={row.values[key]}
                          placeholder={key === 'id' ? 'midi_in' : 'MIDI IN'}
                          onChange={(event) => setPort(index, key, event.target.value)}
                        />
                      )}
                    </td>
                  ))}
                  <td>
                    <button
                      type="button"
                      className="link"
                      disabled={ports.length === 1}
                      title={
                        ports.length === 1 ? 'a class needs at least one port' : 'remove this port'
                      }
                      onClick={() =>
                        setPorts((current) => current.filter((_row, at) => at !== index))
                      }
                    >
                      remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <button
            type="button"
            className="link"
            onClick={() => setPorts((current) => [...current, { ...BLANK_ROW }])}
          >
            + another port
          </button>

          <label>
            Summary — what this class covers and where it came from
            <textarea
              rows={3}
              value={notes.summary}
              onChange={(event) =>
                setNotes((current) => ({ ...current, summary: event.target.value }))
              }
            />
          </label>
          <label>
            Cautions — what bites, one per line
            <textarea
              rows={5}
              value={notes.cautions}
              onChange={(event) =>
                setNotes((current) => ({ ...current, cautions: event.target.value }))
              }
            />
          </label>
          <label>
            Limitations — what this class does not claim, one per line
            <textarea
              rows={4}
              value={notes.limitations}
              onChange={(event) =>
                setNotes((current) => ({ ...current, limitations: event.target.value }))
              }
            />
          </label>

          <p className="muted">
            Kept verbatim — this form does not edit{' '}
            {form.preserved.length ? form.preserved.join(', ') : 'any other block'}.
          </p>
        </div>

        {problem ? <p className="wizard-error">{problem}</p> : null}
        <div className="wizard-actions">
          <button type="button" className="modal-close" onClick={onCancel}>
            Cancel
          </button>
          <button
            type="submit"
            className="primary"
            disabled={busy || !anyDirty}
            title={anyDirty ? '' : 'nothing changed yet'}
          >
            {busy ? 'Saving…' : 'Save class'}
          </button>
        </div>
      </form>
    </div>
  );
}
