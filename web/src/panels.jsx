import { severityClass, severityIcon } from './severity.js';

// Everything here reads `model.panels` verbatim: counts, findings, the channel map string,
// acquisitions and the cable pick list. Nothing is recomputed, nothing is re-judged.

const LEVELS = [
  ['error', 'errors', 'error', 'errors'],
  ['warning', 'warnings', 'warning', 'warnings'],
  ['info', 'info', 'info', 'info'],
];

/** The rig's own counts; in the header they double as the way into the Findings tab. */
export function Counts({ counts, onPick }) {
  const chips = LEVELS.map(([level, key, one, many]) => {
    const count = counts[key] ?? 0;
    return (
      <span key={level} className={`chip ${severityClass(level)}`}>
        {severityIcon(level)} {count} {count === 1 ? one : many}
      </span>
    );
  });
  if (!onPick) {
    return <div className="chips">{chips}</div>;
  }
  return (
    <button type="button" className="chips counts-link" onClick={onPick} title="Open the Findings tab">
      {chips}
    </button>
  );
}

export function Findings({ findings }) {
  if (!findings || findings.length === 0) {
    return <p className="muted">Nothing to report.</p>;
  }
  return (
    <ul className="findings">
      {findings.map((finding) => (
        <li key={`${finding.code}:${finding.message}`} className={severityClass(finding.severity)}>
          <span className="finding-icon">{severityIcon(finding.severity)}</span>
          <span className="finding-text">
            <strong>{finding.code}</strong> {finding.message}
          </span>
        </li>
      ))}
    </ul>
  );
}

export function Timebase({ timebase }) {
  if (!timebase) {
    return <p className="muted">No timebase declared.</p>;
  }
  return (
    <dl className="facts">
      <dt>master</dt>
      <dd>{timebase.master || '—'}</dd>
      <dt>bpm</dt>
      <dd>{timebase.bpm ?? '—'}</dd>
      <dt>transport</dt>
      <dd>{timebase.transport || '—'}</dd>
    </dl>
  );
}

export function ChannelMap({ map }) {
  if (!map) {
    return <p className="muted">The validator reported no channel map.</p>;
  }
  return <pre className="channel-map">{map}</pre>;
}

/** The channel plan as a table per machine: who answers which channel, and who sends on one. */
export function ChannelPlan({ plan }) {
  if (!plan || !plan.rows || plan.rows.length === 0) {
    return <p className="muted">No channel settings in this rig.</p>;
  }
  const groups = new Map();
  for (const row of plan.rows) {
    if (!groups.has(row.unit_label)) groups.set(row.unit_label, []);
    groups.get(row.unit_label).push(row);
  }
  return (
    <div className="channel-plan">
      {[...groups.entries()].map(([unit, rows]) => (
        <div className="channel-unit" key={unit}>
          <h4>{unit}</h4>
          <table className="mini">
            <thead>
              <tr>
                <th>Lane</th>
                <th>Channel</th>
                <th>Role</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.key}>
                  <td>{row.lane_label}</td>
                  <td>{row.token}</td>
                  <td>
                    {row.direction === 'out' ? 'sends' : 'answers'}
                    {row.shared ? <span className="badge shared">shared</span> : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </div>
  );
}

export function Acquisitions({ rows }) {
  if (!rows || rows.length === 0) {
    return <p className="muted">Every machine this rig names is owned.</p>;
  }
  return (
    <table className="mini">
      <thead>
        <tr>
          <th>Unit</th>
          <th>Model</th>
          <th>Estimate</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.unit_id}>
            <td>{row.unit_id}</td>
            <td>{row.model}</td>
            <td>{row.price_estimate}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Cables({ rows, totals }) {
  if (!rows || rows.length === 0) {
    return <p className="muted">No cables to price.</p>;
  }
  const sum = totals || {};
  const count = (value, word) => `${value} ${value === 1 ? word : `${word}s`}`;
  const money = sum.eur == null ? 'no price yet' : `≈ EUR ${sum.eur.toFixed(2)}`;
  const shelf =
    sum.pull === 0
      ? 'nothing on the cable shelf yet, so every run is a buy'
      : `${sum.pull} to pull, ${sum.buy} to buy`;
  return (
    <>
      <table className="mini">
        <thead>
          <tr>
            <th>Cable</th>
            <th>cm</th>
            <th>Need</th>
            <th>Own</th>
            <th>Pull</th>
            <th>Buy</th>
            <th>EUR</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={`${row.class_id || row.cable}:${row.length_cm}`}>
              <td title={row.price_source || ''}>{row.cable}</td>
              <td>{row.length_cm}</td>
              <td>{row.need}</td>
              <td>{row.owned}</td>
              <td>{row.pull}</td>
              <td>{row.buy}</td>
              <td>{row.cost_eur == null ? '—' : row.cost_eur}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted">
        {count(sum.lines, 'line')} · {count(sum.packs, 'pack')} · {money} — {shelf}
        {sum.unpriced ? ` · ${count(sum.unpriced, 'line')} unpriced` : ''}
      </p>
    </>
  );
}

/** One line for what is missing: machines are counted, cable euros are summed. */
function toBuy(rows, totals) {
  const machines = rows ? rows.length : 0;
  const cables = totals.lines || 0;
  if (machines === 0 && cables === 0) {
    return 'To buy: nothing — every machine and cable is in the room.';
  }
  const parts = [machines === 0 ? 'no machines' : `${machines} machine${machines === 1 ? '' : 's'}`];
  if (cables > 0) {
    const money = totals.eur == null ? 'no price yet' : `≈ EUR ${totals.eur.toFixed(2)}`;
    parts.push(`${cables} cable line${cables === 1 ? '' : 's'} (${money})`);
  }
  return `To buy: ${parts.join(' · ')}`;
}

/** The tab bar: the panel's one piece of navigation, and the only state it keeps. */
export function Tabs({ tabs, active, onPick }) {
  return (
    <nav className="tabs" role="tablist">
      {tabs.map(([id, label]) => (
        <button
          key={id}
          type="button"
          role="tab"
          aria-selected={active === id}
          className={`tab${active === id ? ' is-active' : ''}`}
          onClick={() => onPick(id)}
        >
          {label}
        </button>
      ))}
    </nav>
  );
}

export function RigTab({ model }) {
  const totals = model.panels.cable_totals || {};
  return (
    <>
      {model.summary ? <p className="lede">{model.summary}</p> : null}
      <p className="meta">
        {model.mode || 'no mode'}
      </p>
      <p className="meta">{toBuy(model.panels.acquisitions, totals)}</p>
      <h4>Clock</h4>
      <Timebase timebase={model.panels.timebase} />
      <h4>Machines to acquire</h4>
      <Acquisitions rows={model.panels.acquisitions} />
      <h4>Cable pick list</h4>
      <Cables rows={model.panels.cables} totals={totals} />
    </>
  );
}

export function FindingsTab({ panels }) {
  return (
    <>
      <div className="scroll">
        <Findings findings={panels.rig_findings} />
      </div>
      <h4>Channel plan</h4>
      <ChannelPlan plan={panels.channel_plan} />
      <details className="raw-map">
        <summary>Raw map, as the validator prints it</summary>
        <ChannelMap map={panels.channel_map} />
      </details>
    </>
  );
}

/** One row per declared setting; `inherit` is the absence of a rig value, never a copy. */
function SettingControl({ entry, busy, onPick }) {
  const inherit = entry.default == null ? 'inherit — no documented default' : `inherit — ${entry.default}`;
  const choose = (raw) => onPick(entry.key, raw === '' ? null : raw);

  if (entry.kind === 'int') {
    return (
      <input
        type="number"
        key={`${entry.key}:${entry.value}`}
        defaultValue={entry.set ? entry.value : ''}
        min={entry.minimum ?? undefined}
        max={entry.maximum ?? undefined}
        step={entry.step ?? undefined}
        disabled={busy}
        onBlur={(event) => {
          const raw = event.target.value;
          if (raw === '') {
            if (entry.set) onPick(entry.key, null);
            return;
          }
          const next = Number(raw);
          if (entry.set && Number(entry.value) === next) return;
          onPick(entry.key, next);
        }}
      />
    );
  }

  let options = entry.options || [];
  if (entry.kind === 'bool') {
    options = ['on', 'off'];
  } else if (entry.kind === 'channel') {
    const lo = entry.minimum ?? 1;
    const hi = entry.maximum ?? 16;
    options = Array.from({ length: hi - lo + 1 }, (_value, index) => String(lo + index));
    if (entry.off_allowed) options.push('OFF');
    if (entry.auto_allowed) options.push('AUTO');
  }

  return (
    <select
      key={`${entry.key}:${entry.set}:${entry.value}`}
      value={entry.set ? String(entry.value) : ''}
      disabled={busy}
      onChange={(event) => choose(event.target.value)}
    >
      <option value="">{inherit}</option>
      {options.map((option) => (
        <option key={option} value={option}>
          {option}
        </option>
      ))}
    </select>
  );
}

const GRADE_ORDER = { rig_critical: 0, safety: 1, setting: 2 };

function settingsByLane(settings) {
  const groups = new Map();
  for (const entry of settings) {
    const lane = entry.scope === 'device' ? 'Globals' : entry.lane_label || entry.lane;
    if (!groups.has(lane)) groups.set(lane, []);
    groups.get(lane).push(entry);
  }
  // A graded setting this rig depends on comes first: it is the one that may need a value.
  for (const entries of groups.values()) {
    entries.sort((a, b) => (GRADE_ORDER[a.grade] ?? 2) - (GRADE_ORDER[b.grade] ?? 2));
  }
  return [...groups.entries()];
}

export function SettingsForm({ form, busy, onPick, onClear }) {
  if (!form) {
    return <p className="muted">Loading the settings form…</p>;
  }
  if (form.settings.length === 0) {
    return <p className="muted">This class declares no configurable settings.</p>;
  }
  return (
    <div className="settings-form">
      {settingsByLane(form.settings).map(([lane, entries]) => (
        <details className="setting-group" key={lane}>
          <summary>
            {lane}
            <span className="muted"> · {entries.filter((entry) => entry.set).length} set</span>
          </summary>
          {entries.map((entry) => (
            <label className="setting" key={entry.key}>
              <span className="setting-name" title={entry.menu_path || entry.key}>
                {entry.label}
                {entry.grade === 'rig_critical' ? (
                  <span className="grade grade-rig" title="the rig only works if this is this value">
                    rig-critical
                  </span>
                ) : entry.grade === 'safety' ? (
                  <span className="grade grade-safety" title="a wrong value damages gear or the signal">
                    safety
                  </span>
                ) : null}
                {entry.direction === 'out' ? <span className="muted"> · sends</span> : null}
              </span>
              <SettingControl entry={entry} busy={busy} onPick={onPick} />
              <span className="setting-meta">
                {entry.set
                  ? 'set here'
                  : entry.value == null && entry.relevance
                    ? `not set — this rig depends on it (${entry.relevance})`
                    : entry.default != null
                      ? `factory ${entry.default}`
                      : 'not set — no documented default'}
                {entry.menu_path ? ` · ${entry.menu_path}` : ''}
              </span>
              {entry.notes ? <span className="setting-note">{entry.notes}</span> : null}
            </label>
          ))}
        </details>
      ))}
    </div>
  );
}

/** The colour tokens a rig may set; a finding's severity still wins on an error cable. */
export function TonePicker({ value, tones, busy, onPick }) {
  return (
    <div className="tones" role="group" aria-label="Colour">
      <button
        type="button"
        className={`tone-swatch tone-none${value ? '' : ' is-active'}`}
        disabled={busy}
        onClick={() => onPick(null)}
      >
        none
      </button>
      {tones.map((tone) => (
        <button
          key={tone}
          type="button"
          title={tone}
          aria-label={tone}
          disabled={busy}
          className={`tone-swatch tone-${tone}${value === tone ? ' is-active' : ''}`}
          onClick={() => onPick(tone)}
        />
      ))}
    </div>
  );
}

export function DeviceTab({ node, form, tones, busy, onPickSetting, onPickTone, onEditClass, onRemove, onClear }) {
  if (!node) {
    return <p className="muted">Click a machine on the canvas to see and change its settings.</p>;
  }
  return (
    <div className="detail">
      <div className="detail-head">
        <strong>{node.label}</strong>
        <button type="button" className="link" onClick={onClear}>
          clear
        </button>
      </div>
      <dl className="facts">
        <dt>class</dt>
        <dd>
          {node.device_id || '—'}
          {node.device_id && onEditClass ? (
            <button
              type="button"
              className="link"
              disabled={busy}
              title="what this model can do - its identity, ports and notes"
              onClick={() => onEditClass(node.device_id)}
            >
              edit class
            </button>
          ) : null}
        </dd>
        <dt>role</dt>
        <dd>{node.role || '—'}</dd>
        <dt>owned</dt>
        <dd>{node.owned ? 'yes' : 'no'}</dd>
        <dt>sockets</dt>
        <dd>
          {node.ports.filter((port) => port.connected).length} patched of {node.ports.length}
        </dd>
      </dl>
      <h4>Colour</h4>
      <TonePicker
        value={node.tone}
        tones={tones}
        busy={busy}
        onPick={(tone) => onPickTone(node.unit_id, tone)}
      />
      <h4>Findings</h4>
      <Findings findings={node.findings} />
      <h4>Settings</h4>
      <SettingsForm form={form} busy={busy} onPick={onPickSetting} onClear={onClear} />
      <button type="button" className="danger" disabled={busy} onClick={onRemove}>
        remove machine
      </button>
    </div>
  );
}


export function CableTab({ edge, cablebox, tones, draft, busy, onDraft, onSave, onPickTone, onRemove, onClear }) {
  if (!edge) {
    return <p className="muted">Click a cable on the canvas to see and change it.</p>;
  }
  return (
    <div className="detail">
      <div className="detail-head">
        <strong>{edge.id}</strong>
        <button type="button" className="link" onClick={onClear}>
          clear
        </button>
      </div>
      <dl className="facts">
        <dt>from</dt>
        <dd>{edge.from.label}</dd>
        <dt>to</dt>
        <dd>{edge.to.label}</dd>
        <dt>cable</dt>
        <dd>
          {edge.cable || '—'}
          {edge.length_cm ? ` · ${edge.length_cm} cm` : ''}
        </dd>
        <dt>signal</dt>
        <dd>{edge.signal}</dd>
      </dl>
      <h4>Colour</h4>
      <TonePicker
        value={edge.tone}
        tones={tones}
        busy={busy}
        onPick={(tone) => onPickTone(edge.id, tone)}
      />
      <h4>Findings</h4>
      <Findings findings={edge.findings} />
      {draft ? (
        <div className="cable-edit">
          <label>
            Cable
            <select value={draft.cable} onChange={(event) => onDraft({ ...draft, cable: event.target.value })}>
              <option value="">no cable declared</option>
              {cablebox.map((item) => (
                <option key={item.id} value={item.name}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label>
            Length
            <select
              value={draft.length}
              onChange={(event) => onDraft({ ...draft, length: event.target.value })}
            >
              <option value="">not stated</option>
              {[60, ...(cablebox.find((item) => item.name === draft.cable)?.lengths || [])]
                .filter((cm, index, all) => all.indexOf(cm) === index)
                .map((cm) => (
                  <option key={cm} value={cm}>
                    {cm} cm
                  </option>
                ))}
            </select>
          </label>
          <button type="button" className="primary" disabled={busy} onClick={onSave}>
            save cable
          </button>
        </div>
      ) : null}
      <button type="button" className="danger" disabled={busy} onClick={onRemove}>
        remove cable
      </button>
    </div>
  );
}

