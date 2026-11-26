import { BaseEdge, getSmoothStepPath } from '@xyflow/react';
import { severityClass, worstSeverity } from './severity.js';

/**
 * One cable. Orthogonal with rounded corners, so a run reads as cable rather than as a bezier.
 *
 * There is deliberately no label: the pill sat exactly where a click lands and swallowed it, so a
 * cable with a warning could not be selected and removed. The cable's own facts live in the Cable
 * tab, and severity is the edge's colour - painted from the findings the view model attached.
 */
export function CableEdge({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data, selected, style }) {
  const [path] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
    borderRadius: 16,
  });

  const tone = data.tone ? ` has-tone tone-${data.tone}` : '';

  return (
    <BaseEdge
      id={id}
      path={path}
      style={style}
      className={`cable ${severityClass(worstSeverity(data.findings))}${tone}${selected ? ' is-selected' : ''}`}
    />
  );
}

