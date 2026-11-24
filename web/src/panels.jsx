import { severityClass, severityIcon } from './severity.js';

// Everything here reads `model.panels` verbatim: counts, findings, the channel map string,
// acquisitions and the cable pick list. Nothing is recomputed, nothing is re-judged.

const LEVELS = [
  ['error', 'errors'],
  ['warning', 'warnings'],
  ['info', 'info'],
];

export function Counts({ counts }) {
  return (
    <div className="chips">
      {LEVELS.map(([level, key]) => (
        <span key={level} className={`chip ${severityClass(level)}`}>
          {severityIcon(level)} {counts[key] ?? 0} {level}
          {(counts[key] ?? 0) === 1 ? '' : 's'}
        </span>
      ))}
    </div>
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

export function SettingsTable({ settings }) {
  const entries = Object.entries(settings || {});
  if (entries.length === 0) {
    return <p className="muted">No resolved settings.</p>;
  }
  return (
    <table className="mini">
      <thead>
        <tr>
          <th>Setting</th>
          <th>Value</th>
        </tr>
      </thead>
      <tbody>
        {entries.map(([key, value]) => (
          <tr key={key}>
            <td>{key}</td>
            <td>{String(value)}</td>
          </tr>
        ))}
      </tbody>
    </table>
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

export function Acquisitions({ rows }) {
  if (!rows || rows.length === 0) {
    return <p className="muted">Nothing to acquire — every unit this rig names is owned.</p>;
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

export function Cables({ rows }) {
  if (!rows || rows.length === 0) {
    return <p className="muted">No cables to price.</p>;
  }
  return (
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
  );
}

export function Detail({ picked, model, onClear }) {
  if (!picked) {
    return <p className="muted">Click a machine or a cable to see its detail.</p>;
  }
  if (picked.kind === 'edge') {
    const edge = model.edges.find((item) => item.id === picked.id);
    if (!edge) {
      return <p className="muted">That cable is no longer in the rig.</p>;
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
        <Findings findings={edge.findings} />
      </div>
    );
  }

  const node = model.nodes.find((item) => item.unit_id === picked.id);
  if (!node) {
    return <p className="muted">That machine is no longer in the rig.</p>;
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
        <dd>{node.device_id || '—'}</dd>
        <dt>role</dt>
        <dd>{node.role || '—'}</dd>
        <dt>owned</dt>
        <dd>{node.owned ? 'yes' : 'no'}</dd>
        <dt>sockets</dt>
        <dd>
          {node.ports.filter((port) => port.connected).length} patched of {node.ports.length}
        </dd>
      </dl>
      <Findings findings={node.findings} />
      <h4>Effective settings</h4>
      <SettingsTable settings={node.settings} />
    </div>
  );
}
