// Where a cable runs.
//
// Pure geometry: no React, no colour, no verdict. The renderer asks this module for a path and
// paints it, so there is one place a route is decided and one place it is drawn.
//
// Nothing here is stored. A lane is derived from the rig as it is currently drawn, so duplicating
// a rig or undoing an edit cannot leave a lane behind - where a cable sits is presentation, and
// `setups/<setup_id>.layout.yaml` is the only thing on disk that says how a rig is drawn.
//
// Every socket faces the way its card puts it (outputs on the right, inputs on the left), so a
// route is three segments: out of the socket, along its own lane, and into the socket opposite.

//: Two cables on the same corridor sit this far apart, so a bundle reads as separate cables.
export const LANE_GAP = 10;

//: The straight run out of a socket before the cable may turn, long enough to clear the chassis.
export const STUB = 22;

//: Corner radius. A right angle with no radius reads as a PCB trace, not as a cable.
export const CORNER = 14;

/** A corridor is a pair of machines, not a direction: A -> B and B -> A share one bundle. */
export function corridorKey(from, to) {
  return from <= to ? `${from}|${to}` : `${to}|${from}`;
}

/**
 * One offset per cable, so two cables between the same machines never share a line.
 *
 * Members of a corridor are ordered by cable id - a stable order, so the drawing cannot shuffle
 * between two renders of the same rig - and spread symmetrically around the centre of the
 * corridor: four cables sit at -15, -5, +5 and +15.
 */
export function laneOffsets(cables, gap = LANE_GAP) {
  const corridors = new Map();
  for (const cable of cables) {
    const key = corridorKey(cable.from, cable.to);
    if (!corridors.has(key)) corridors.set(key, []);
    corridors.get(key).push(cable.id);
  }
  const offsets = new Map();
  for (const ids of corridors.values()) {
    ids.sort();
    ids.forEach((id, index) => {
      offsets.set(id, (index - (ids.length - 1) / 2) * gap);
    });
  }
  return offsets;
}

/** A point `distance` along the line from `to` back towards `from`. */
function toward(from, to, distance) {
  const dx = from.x - to.x;
  const dy = from.y - to.y;
  const length = Math.hypot(dx, dy);
  if (length === 0) return { x: to.x, y: to.y };
  return { x: to.x + (dx / length) * distance, y: to.y + (dy / length) * distance };
}

/** An orthogonal point list as an SVG path, with every corner rounded. */
export function roundedPath(points, radius = CORNER) {
  if (points.length === 0) return '';
  const parts = [`M ${points[0].x} ${points[0].y}`];
  for (let index = 1; index < points.length - 1; index += 1) {
    const previous = points[index - 1];
    const corner = points[index];
    const next = points[index + 1];
    const before = Math.hypot(corner.x - previous.x, corner.y - previous.y);
    const after = Math.hypot(next.x - corner.x, next.y - corner.y);
    const r = Math.min(radius, before / 2, after / 2);
    const enter = toward(previous, corner, r);
    const leave = toward(next, corner, r);
    parts.push(`L ${enter.x} ${enter.y}`, `Q ${corner.x} ${corner.y} ${leave.x} ${leave.y}`);
  }
  const last = points[points.length - 1];
  parts.push(`L ${last.x} ${last.y}`);
  return parts.join(' ');
}

/**
 * The path for one cable: out of the source socket, down (or up) in its own lane, into the target.
 *
 * `lane` is the offset `laneOffsets` gave this cable. The vertical run sits midway between the two
 * cards, which is the middle of the corridor the two machines share - and a cable that would run
 * backwards keeps its turn outside the card it left, so nothing is ever drawn through a chassis.
 */
export function routeCable({ source, target, lane = 0 }) {
  const span = target.x - source.x;
  const midX =
    span >= 2 * STUB ? source.x + span / 2 + lane : Math.max(source.x, target.x) + STUB + lane;
  const points = [
    { x: source.x, y: source.y },
    { x: midX, y: source.y },
    { x: midX, y: target.y },
    { x: target.x, y: target.y },
  ];
  return { points, path: roundedPath(points) };
}
