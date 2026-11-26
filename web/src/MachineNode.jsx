import { Handle, Position } from '@xyflow/react';
import { severityClass, severityIcon, worstSeverity } from './severity.js';

// One machine. Inputs sit on the left as target handles, outputs on the right as source
// handles; a `bidir` or `passive_thru` jack appears on both sides, which is what the class
// says it is. Rows are fixed height so graph.py's card estimate matches the drawing.
export function MachineNode({ data, selected }) {
  const ports = data.ports;
  const worst = worstSeverity(data.findings);
  const detail = (data.findings || []).map((finding) => finding.message).join('\n');
  const tone = data.tone ? ` has-tone tone-${data.tone}` : '';

  return (
    <div className={`machine ${severityClass(worst)}${tone}${selected ? ' is-selected' : ''}`}>
      <header className="machine-head">
        <div className="machine-title">
          <span className="machine-name" title={data.device_id || data.unit_id}>
            {data.label}
          </span>
          {data.role ? (
            <span className="machine-role" title={data.role}>
              {data.role}
            </span>
          ) : null}
        </div>
        <div className="machine-badges">
          {data.owned ? null : <span className="badge badge-warn">not owned</span>}
          {data.availability && data.availability !== 'present' ? (
            <span className="badge">{data.availability}</span>
          ) : null}
          {data.findings.length ? (
            <span className={`badge ${severityClass(worst)}`} title={detail}>
              {severityIcon(worst)} {data.findings.length}
            </span>
          ) : null}
        </div>
      </header>

      <div className="machine-body">
        {ports.map((port) => {
          const canReceive = port.dir !== 'out';
          const canSend = port.dir !== 'in';
          const labelOnRight = port.dir !== 'in';
          return (
            <div className="socket-row" key={port.id}>
              <div className="socket-cell is-in">
                {canReceive ? (
                  <Handle
                    type="target"
                    position={Position.Left}
                    id={port.id}
                    className={`socket${port.connected ? ' is-patched' : ''}`}
                    title={`${port.label} (${port.signal})`}
                  />
                ) : null}
                {labelOnRight ? null : <span className="socket-name">{port.label}</span>}
              </div>
              <div className="socket-cell is-out">
                {labelOnRight ? <span className="socket-name">{port.label}</span> : null}
                {canSend ? (
                  <Handle
                    type="source"
                    position={Position.Right}
                    id={port.id}
                    className={`socket${port.connected ? ' is-patched' : ''}`}
                    title={`${port.label} (${port.signal})`}
                  />
                ) : null}
              </div>
            </div>
          );
        })}
        {ports.length === 0 ? <div className="machine-note">no port list — class missing</div> : null}
      </div>
    </div>
  );
}
