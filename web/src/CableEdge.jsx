import { BaseEdge } from '@xyflow/react';
import { roundedPath, routeCable } from './routing.js';
import { severityClass, worstSeverity } from './severity.js';

/**
 * One cable. The route is `routing.js`'s - this file paints what that module returns, so a cable
 * and the geometry it follows can never disagree.
 *
 * The shell routes the whole rig and hands each edge its points, because a cable can only be kept
 * off its neighbours by something that sees them all. The exact socket coordinates arrive from
 * ReactFlow, and they win over the route's own estimate of where the socket is - that is what
 * keeps a cable visibly attached while the first frame is still unmeasured.
 *
 * A cable with no route (a socket the model cannot place, or the ghost drawn while dragging) falls
 * back to `routeCable`, so nothing is ever left undrawn.
 *
 * There is deliberately no label: the pill sat exactly where a click lands and swallowed it, so a
 * cable with a warning could not be selected and removed. The cable's own facts live in the Cable
 * tab, and severity is the edge's colour - painted from the findings the view model attached.
 */
export function CableEdge({ id, sourceX, sourceY, targetX, targetY, data, selected, style }) {
  const points = data.points
    ? [{ x: sourceX, y: sourceY }, ...data.points.slice(1, -1), { x: targetX, y: targetY }]
    : routeCable({
        source: { x: sourceX, y: sourceY },
        target: { x: targetX, y: targetY },
        lane: data.lane ?? 0,
      }).points;
  const path = roundedPath(points);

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

