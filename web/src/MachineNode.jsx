import { Handle, Position } from '@xyflow/react';
import { severityClass, severityIcon, worstSeverity } from './severity.js';

// One machine. Inputs sit on the left as target handles, outputs on the right as source
// handles; a `bidir` or `passive_thru` jack appears on both sides, which is what the class
// says it is. Rows are fixed height so graph.py's card estimate matches the drawing.
export function MachineNode({ data, selected }) {
  const inputs = data.ports.filter((port) => port.dir !== 'out');
  const outputs = data.ports.filter((port) => port.dir !== 'in');
  const rows = Math.max(inputs.length, outputs.length);
  const worst = worstSeverity(data.findings);
  const detail = (data.findings || []).map((finding) => finding.message).join('\n');

  return (
    <div className={`machine ${severityClass(worst)}${selected ? ' is-selected' : ''}`}>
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
        {Array.from({ length: rows }, (_, index) => (
          <div className="socket-row" key={index}>
            <div className="socket-cell is-in">
              {inputs[index] ? (
                <>
                  <Handle
                    type="target"
                    position={Position.Left}
                    id={inputs[index].id}
                    className={`socket${inputs[index].connected ? ' is-patched' : ''}`}
                    title={`${inputs[index].label} (${inputs[index].signal})`}
                  />
                  <span className="socket-name">{inputs[index].label}</span>
                </>
              ) : null}
            </div>
            <div className="socket-cell is-out">
              {outputs[index] ? (
                <>
                  <span className="socket-name">{outputs[index].label}</span>
                  <Handle
                    type="source"
                    position={Position.Right}
                    id={outputs[index].id}
                    className={`socket${outputs[index].connected ? ' is-patched' : ''}`}
                    title={`${outputs[index].label} (${outputs[index].signal})`}
                  />
                </>
              ) : null}
            </div>
          </div>
        ))}
        {data.ports.length === 0 ? <div className="machine-note">no port list — class missing</div> : null}
      </div>
    </div>
  );
}
