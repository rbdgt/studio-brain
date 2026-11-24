import { BaseEdge, EdgeLabelRenderer, getBezierPath } from '@xyflow/react';
import { severityClass, severityIcon, worstSeverity } from './severity.js';

// One cable. The label is the cable's own facts (type + length) plus the findings the view
// model painted on this connection; the app never looks for problems of its own.
export function CableEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  selected,
  style,
}) {
  const [path, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });
  const worst = worstSeverity(data.findings);
  const tooltip =
    (data.findings || []).map((finding) => finding.message).join('\n') ||
    `${data.from.label} -> ${data.to.label}`;

  return (
    <>
      <BaseEdge
        id={id}
        path={path}
        style={style}
        className={`cable ${severityClass(worst)}${selected ? ' is-selected' : ''}`}
      />
      <EdgeLabelRenderer>
        <div
          className={`cable-label ${severityClass(worst)}${data.pending ? ' is-pending' : ''}`}
          style={{ transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)` }}
          title={tooltip}
        >
          <span className="cable-name">{data.cable || 'no cable declared'}</span>
          {data.length_cm ? <span className="cable-length">{data.length_cm} cm</span> : null}
          {data.findings.length ? (
            <span className="cable-badge">
              {severityIcon(worst)} {data.findings.length}
            </span>
          ) : null}
        </div>
      </EdgeLabelRenderer>
    </>
  );
}
