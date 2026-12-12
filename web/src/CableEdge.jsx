import { BaseEdge } from '@xyflow/react';
import { routeCable } from './routing.js';
import { severityClass, worstSeverity } from './severity.js';

/**
 * One cable. The route is `routing.js`'s - this file paints what that module returns, so a cable
 * and the geometry it follows can never disagree.
 *
 * Two cables between the same machines used to draw on top of each other, because the edge asked
 * the library for a smoothstep of its own; each now runs in its own lane.
 *
 * There is deliberately no label: the pill sat exactly where a click lands and swallowed it, so a
 * cable with a warning could not be selected and removed. The cable's own facts live in the Cable
 * tab, and severity is the edge's colour - painted from the findings the view model attached.
 */
export function CableEdge({ id, sourceX, sourceY, targetX, targetY, data, selected, style }) {
  const { path } = routeCable({
    source: { x: sourceX, y: sourceY },
    target: { x: targetX, y: targetY },
    lane: data.lane ?? 0,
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

