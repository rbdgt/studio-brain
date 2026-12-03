import { useState } from 'react';

const BLANK_PORT = { id: '', label: '', dir: 'in', signal: 'audio', connector: 'ts_1_4', level: '' };

/**
 * Onboard a machine the inventory does not know yet: a device class from what you can read off the
 * hardware, then the unit that makes it addable.
 *
 * A pure form - it sends nothing. `App` owns the two operations (`POST /api/devices`, then
 * `POST /api/units`), so the canvas keeps one HTTP seam and a refusal comes back here as text.
 * Every list it offers comes from `GET /api/vocabulary`, which is the schema's own: a copy in
 * JavaScript would be wrong the first time a connector or a category is added. Only what is typed
 * is written - no CC map, no parts, no settings, because a spec nobody stated is not a spec.
 */
export function DeviceWizard({ vocabulary, busy, onCancel, onSubmit }) {
  const [identity, setIdentity] = useState({ manufacturer: '', model: '', category: [] });
  const [ports, setPorts] = useState([{ ...BLANK_PORT }]);
  const [unit, setUnit] = useState({ label: '', owned: true });
  const [problem, setProblem] = useState(null);

  const setField = (name, value) => setIdentity((current) => ({ ...current, [name]: value }));
  const setPort = (index, name, value) =>
    setPorts((current) =>
      current.map((port, at) => (at === index ? { ...port, [name]: value } : port)),
    );
  const toggleCategory = (category) =>
    setIdentity((current) => ({
      ...current,
      category: current.category.includes(category)
        ? current.category.filter((item) => item !== category)
        : [...current.category, category],
    }));

  const submit = async (event) => {
    event.preventDefault();
    setProblem(null);
    const clean = ports.filter((port) => port.id.trim() && port.label.trim());
    try {
      await onSubmit({
        identity: {
          manufacturer: identity.manufacturer.trim(),
          model: identity.model.trim(),
          category: identity.category,
        },
        ports: clean.map((port) => ({
          id: port.id.trim(),
          label: port.label.trim(),
          dir: port.dir,
          signal: port.signal,
          connector: port.connector,
          ...(port.level ? { level: port.level } : {}),
        })),
        unit: { label: unit.label.trim() || identity.model.trim(), owned: unit.owned },
      });
    } catch (error) {
      setProblem(String(error.message || error));
    }
  };

  const options = (list) =>
    list.map((value) => (
      <option key={value} value={value}>
        {value}
      </option>
    ));

  return (
    <div
      className="modal"
      role="presentation"
      onMouseDown={(event) => event.target === event.currentTarget && onCancel()}
    >
      <form className="modal-card wide" onSubmit={submit} aria-label="Add a machine that is not listed">
        <h2>Add a machine that is not listed</h2>
        <p className="muted">
          What you can read off the hardware. Nothing is guessed — an empty block stays “not
          stated”, and its settings come later from the class or the builder.
        </p>
        <div className="wizard">
          <div className="wizard-pair">
            <label>
              Manufacturer
              <input
                autoFocus
                required
                value={identity.manufacturer}
                onChange={(event) => setField('manufacturer', event.target.value)}
              />
            </label>
            <label>
              Model
              <input
                required
                value={identity.model}
                onChange={(event) => setField('model', event.target.value)}
              />
            </label>
          </div>

          <fieldset className="wizard-categories">
            <legend>Category</legend>
            {vocabulary.categories.map((category) => (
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
                <th>Port id</th>
                <th>Chassis label</th>
                <th>Dir</th>
                <th>Signal</th>
                <th>Connector</th>
                <th>Level</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {ports.map((port, index) => (
                <tr key={index}>
                  <td>
                    <input
                      value={port.id}
                      placeholder="midi_in"
                      onChange={(event) => setPort(index, 'id', event.target.value)}
                    />
                  </td>
                  <td>
                    <input
                      value={port.label}
                      placeholder="MIDI IN"
                      onChange={(event) => setPort(index, 'label', event.target.value)}
                    />
                  </td>
                  <td>
                    <select value={port.dir} onChange={(event) => setPort(index, 'dir', event.target.value)}>
                      {options(vocabulary.port_dirs)}
                    </select>
                  </td>
                  <td>
                    <select
                      value={port.signal}
                      onChange={(event) => setPort(index, 'signal', event.target.value)}
                    >
                      {options(vocabulary.signals)}
                    </select>
                  </td>
                  <td>
                    <select
                      value={port.connector}
                      onChange={(event) => setPort(index, 'connector', event.target.value)}
                    >
                      {options(vocabulary.connectors)}
                    </select>
                  </td>
                  <td>
                    <select value={port.level} onChange={(event) => setPort(index, 'level', event.target.value)}>
                      <option value="">—</option>
                      {options(vocabulary.levels)}
                    </select>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="link"
                      disabled={ports.length === 1}
                      title={ports.length === 1 ? 'a class needs at least one port' : 'remove this port'}
                      onClick={() => setPorts((current) => current.filter((_, at) => at !== index))}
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
            onClick={() => setPorts((current) => [...current, { ...BLANK_PORT }])}
          >
            + another port
          </button>

          <div className="wizard-pair">
            <label>
              Name in the inventory
              <input
                value={unit.label}
                placeholder={identity.model || 'what you call it'}
                onChange={(event) => setUnit((current) => ({ ...current, label: event.target.value }))}
              />
            </label>
            <label className="wizard-owned">
              <input
                type="checkbox"
                checked={unit.owned}
                onChange={(event) => setUnit((current) => ({ ...current, owned: event.target.checked }))}
              />
              I own this machine
            </label>
          </div>
        </div>

        {problem ? <p className="wizard-error">{problem}</p> : null}
        <div className="wizard-actions">
          <button type="button" className="modal-close" onClick={onCancel}>
            Cancel
          </button>
          <button type="submit" className="primary" disabled={busy}>
            {busy ? 'Adding…' : 'Add machine'}
          </button>
        </div>
      </form>
    </div>
  );
}

