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

//: Clearance a vertical run keeps from the cards it passes - used to place a channel, not to judge.
export const MARGIN = 12;

//: A gap between two cards narrower than this is not worth turning a cable into.
export const MIN_GUTTER = 16;

//: What a card reserves when its class has no size yet; `graph.py` publishes the real one.
export const CARD_FALLBACK = { width: 300, height: 96 };

// ---- the card's own metrics, mirrored from `styles.css` / `graph.py` -------------------------
// These are the numbers `MachineNode.jsx` draws with and `graph.py` estimates with (`CARD_HEADER`,
// `CARD_PADDING`, `SOCKET_ROW`), repeated here because a route has to know where a socket sits
// before the browser has measured anything. They are used to *anchor* a route, never to draw a
// card: ReactFlow hands the edge its exact socket coordinates, which win over these estimates.

//: The machine's header row.
export const CARD_HEADER = 44;
//: Top padding inside the machine body.
export const CARD_BODY_TOP = 6;
//: One socket row, one port per row.
export const SOCKET_ROW = 22;
//: The card's own border.
export const CARD_BORDER = 1;
//: How far a socket sits outside the card: a handle is 9px wide at `right: -16px`.
export const HANDLE_OUTSET = 16;

//: Two cables closer than this along the same line read as one cable.
export const INK_GAP = 6;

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
 * One machine as the rectangle a route must not cross, in flow coordinates.
 *
 * A drawn card is measured by the browser, and a card drawn for the first frame is not measured
 * yet, so the model's own estimate is the fallback - it is published by `graph.py` for exactly
 * this reason (`nodes[].size`), and being 2px out for one frame is invisible.
 */
export function obstacleOf(node) {
  return {
    id: node.id,
    x: node.position.x,
    y: node.position.y,
    width: node.measured?.width ?? node.width ?? node.data?.size?.width ?? CARD_FALLBACK.width,
    height: node.measured?.height ?? node.height ?? node.data?.size?.height ?? CARD_FALLBACK.height,
  };
}

/** Every drawn machine as a rectangle. Unknown shapes are ignored rather than guessed at. */
export function obstaclesOf(nodes) {
  return (nodes || []).filter((node) => node && node.position).map(obstacleOf);
}

/**
 * The vertical channels between the cards, left to right: the free gaps in x, plus one either
 * side of the whole picture.
 *
 * These are *candidates*, placed with clearance (`MARGIN`) so a cable that takes one reads as
 * passing beside a machine rather than grazing it. Whether a channel is actually usable is decided
 * against the cards themselves - see `crosses` - because a cable starts at a socket that sits
 * outside its own chassis, so an inflated rectangle would refuse every route it could ever take.
 */
export function gutters(obstacles, margin = MARGIN) {
  return freeChannels(
    (obstacles || []).map((rect) => ({ start: rect.x, end: rect.x + rect.width })),
    margin,
  );
}

/** The horizontal channels between the cards, top to bottom: where a cable can run *across*. */
export function bands(obstacles, margin = MARGIN) {
  return freeChannels(
    (obstacles || []).map((rect) => ({ start: rect.y, end: rect.y + rect.height })),
    margin,
  );
}

/** One axis of free space: a channel outside either end, and the middle of every wide gap. */
function freeChannels(spans, margin) {
  if (!spans || spans.length === 0) return [];
  const widened = spans
    .map((span) => ({ start: span.start - margin, end: span.end + margin }))
    .sort((one, other) => one.start - other.start);
  const merged = [];
  for (const span of widened) {
    const last = merged[merged.length - 1];
    if (last && span.start <= last.end) last.end = Math.max(last.end, span.end);
    else merged.push({ ...span });
  }
  const channels = [merged[0].start - margin];
  for (let index = 1; index < merged.length; index += 1) {
    const start = merged[index - 1].end;
    const end = merged[index].start;
    if (end - start >= MIN_GUTTER) channels.push((start + end) / 2);
  }
  channels.push(merged[merged.length - 1].end + margin);
  return channels;
}

/**
 * How far an orthogonal segment runs through a rectangle; 0 when it misses it entirely.
 *
 * The length is measured along the segment, because the other axis is degenerate: a vertical run
 * has no width, so a box-overlap formula would call a cable drawn straight through a card a miss.
 * A run that only touches an edge (a channel placed at exactly `rect.x + width`) is not a crossing.
 */
export function penetration(from, to, rect) {
  const left = rect.x;
  const right = rect.x + rect.width;
  const top = rect.y;
  const bottom = rect.y + rect.height;
  const vertical = Math.abs(to.x - from.x) < 1e-6;
  if (vertical) {
    if (from.x <= left || from.x >= right) return 0;
    return Math.max(0, Math.min(Math.max(from.y, to.y), bottom) - Math.max(Math.min(from.y, to.y), top));
  }
  if (from.y <= top || from.y >= bottom) return 0;
  return Math.max(0, Math.min(Math.max(from.x, to.x), right) - Math.max(Math.min(from.x, to.x), left));
}

/**
 * Whether a route would be drawn through a chassis.
 *
 * The cards are used as they are, not inflated: a socket sits a few pixels outside its own card,
 * so a stub leaving it must not count as a crossing. Anything a cable would visibly cross is.
 */
export function crosses(points, obstacles) {
  for (const rect of obstacles || []) {
    for (let index = 1; index < points.length; index += 1) {
      if (penetration(points[index - 1], points[index], rect) > 0.5) return true;
    }
  }
  return false;
}

/** Every segment of a route, as `{from, to}` pairs. */
export function segmentsOf(points) {
  return points.slice(1).map((point, index) => ({ from: points[index], to: point }));
}

/**
 * How much two orthogonal segments sit on top of each other: the overlap along their length when
 * they are collinear, 0 otherwise. A shared length below `INK_GAP` still reads as two cables.
 */
export function inkBetween(one, other) {
  const oneVertical = Math.abs(one.from.x - one.to.x) < 0.01;
  const otherVertical = Math.abs(other.from.x - other.to.x) < 0.01;
  if (oneVertical && otherVertical) {
    if (Math.abs(one.from.x - other.from.x) >= INK_GAP) return 0;
    const low = Math.max(Math.min(one.from.y, one.to.y), Math.min(other.from.y, other.to.y));
    const high = Math.min(Math.max(one.from.y, one.to.y), Math.max(other.from.y, other.to.y));
    return Math.max(0, high - low);
  }
  const oneAcross = Math.abs(one.from.y - one.to.y) < 0.01;
  const otherAcross = Math.abs(other.from.y - other.to.y) < 0.01;
  if (!(oneAcross && otherAcross)) return 0;
  if (Math.abs(one.from.y - other.from.y) >= INK_GAP) return 0;
  const low = Math.max(Math.min(one.from.x, one.to.x), Math.min(other.from.x, other.to.x));
  const high = Math.min(Math.max(one.from.x, one.to.x), Math.max(other.from.x, other.to.x));
  return Math.max(0, high - low);
}

/** Whether a route would be drawn on top of a cable that is already laid down. */
export function sharesInk(points, taken) {
  const mine = segmentsOf(points);
  for (const segment of taken || []) {
    for (const one of mine) {
      if (inkBetween(one, segment) > 1) return true;
    }
  }
  return false;
}

/**
 * Where every socket sits, estimated from the model, keyed `unit_id.port_id`.
 *
 * A port is one row, so a socket's height is its index in the class's port list - the same rule
 * `graph.py` uses to size a card (`socket_rows`), which is why the drawing and the estimate agree.
 * A port faces the way it may be used: an input sits on the card's left, an output on its right,
 * and a `bidir` / `passive_thru` jack has **both**, because `MachineNode` draws a handle on each
 * side it can carry a cable. Which one a cable uses is decided by the cable, not the socket.
 */
export function handlePoints(nodes) {
  const points = new Map();
  for (const node of (nodes || []).filter((item) => item && item.position)) {
    const rect = obstacleOf(node);
    const ports = node.data?.ports || node.ports || [];
    ports.forEach((port, index) => {
      const y =
        rect.y + CARD_BORDER + CARD_HEADER + CARD_BODY_TOP + index * SOCKET_ROW + SOCKET_ROW / 2;
      points.set(`${rect.id}.${port.id}`, {
        source: port.dir === 'in' ? null : { x: rect.x + rect.width + HANDLE_OUTSET, y },
        target: port.dir === 'out' ? null : { x: rect.x - HANDLE_OUTSET, y },
      });
    });
  }
  return points;
}

/** The path for one cable through a vertical channel at `midX`. */
function viaChannel(midX, source, target) {
  const points = [
    { x: source.x, y: source.y },
    { x: midX, y: source.y },
    { x: midX, y: target.y },
    { x: target.x, y: target.y },
  ];
  return { points, path: roundedPath(points) };
}

/**
 * The lane a cable would take if nothing were in the way: midway between the two cards, offset by
 * `lane`, except that a cable running backwards keeps its turn outside the card it left.
 */
export function centreLane(source, target, lane = 0) {
  const span = target.x - source.x;
  const base = span >= 2 * STUB ? source.x + span / 2 : Math.max(source.x, target.x) + STUB;
  return base + lane;
}

/**
 * The path for one cable: out of the source socket, along its own lane, into the target socket.
 *
 * `lane` is the offset `laneOffsets` gave this cable, and it is kept whatever channel is used, so
 * two cables sharing a corridor stay apart even when they both have to dodge a machine. Each
 * candidate channel is tried from the ideal one outwards, in a fixed order, so the same rig and the
 * same drag always draw the same picture. When no channel is clear the lane route is drawn anyway:
 * a cable that clips a card is still a cable, and nothing here may ever leave a rig undrawable.
 */
/** The path for one cable that steps out, runs across in a free band, and steps back in. */
function viaDetour(midY, source, target, lane = 0) {
  const points = [
    { x: source.x, y: source.y },
    { x: source.x + STUB + lane, y: source.y },
    { x: source.x + STUB + lane, y: midY },
    { x: target.x - STUB + lane, y: midY },
    { x: target.x - STUB + lane, y: target.y },
    { x: target.x, y: target.y },
  ];
  return { points, path: roundedPath(points) };
}

/** Nearest candidate first, with the position itself as the tie-break, so the order is fixed. */
function byDistance(candidates, from) {
  return [...candidates].sort(
    (one, other) => Math.abs(one - from) - Math.abs(other - from) || one - other,
  );
}

/**
 * One cable's route, chosen among the four shapes above.
 *
 * Two things are wrong with a route, and they are not equally wrong: crossing a chassis is a
 * drawing that lies about the rig, while lying on another cable is merely ugly. So the search
 * prefers a channel that is both card-free *and* ink-free, then settles for card-free (and says
 * nothing), and only when every candidate would cross a card does it return the lane route - a
 * cable that clips a card is still a cable, and nothing here may leave a rig undrawable.
 */
function chooseRoute({ source, target, lane, obstacles, taken }) {
  const middle = centreLane(source, target, lane);
  const candidates = [viaChannel(middle, source, target)];

  for (const channel of byDistance(gutters(obstacles).map((candidate) => candidate + lane), middle)) {
    // A channel plus a lane either side of it: the extra width is what lets a cable pass a
    // neighbour that already took this channel, without wandering to the next column.
    candidates.push(viaChannel(channel, source, target));
    candidates.push(viaChannel(channel + LANE_GAP, source, target));
    candidates.push(viaChannel(channel - LANE_GAP, source, target));
  }

  const between = (source.y + target.y) / 2;
  for (const band of byDistance(bands(obstacles).map((candidate) => candidate + lane), between)) {
    candidates.push(viaDetour(band, source, target, lane));
    candidates.push(viaDetour(band + LANE_GAP, source, target, lane));
    candidates.push(viaDetour(band - LANE_GAP, source, target, lane));
  }

  const clear = candidates.find(
    (route) => !crosses(route.points, obstacles) && !sharesInk(route.points, taken),
  );
  if (clear) return clear;

  const cardFree = candidates.find((route) => !crosses(route.points, obstacles));
  if (cardFree) return cardFree;

  return candidates[0];
}

export function routeCable({ source, target, lane = 0, obstacles = [] }) {
  return chooseRoute({ source, target, lane, obstacles, taken: [] });
}

/**
 * The routes for a whole rig, laid down in one pass.
 *
 * A cable cannot be routed alone. Two cables that each dodge a machine are perfectly happy to end
 * up on the same line, and a bundle of twenty detours along one band is a worse drawing than the
 * crossings it avoided. So the rig is routed in a fixed order - cable id - and each cable avoids
 * the cards *and* the ink already laid down. The fixed order is what makes the result stable: the
 * same rig always draws the same picture, and an undo comes back exactly as it was.
 *
 * A cable whose socket is unknown (a class without a port list) is skipped, and its edge falls
 * back to the per-cable route, so nothing is ever left undrawn.
 */
export function routeAll({ cables, obstacles, anchors, lanes }) {
  const taken = [];
  const routes = new Map();
  const ordered = [...(cables || [])].sort((one, other) =>
    one.id < other.id ? -1 : one.id > other.id ? 1 : 0,
  );
  for (const cable of ordered) {
    const source = anchors.get(`${cable.from.unit}.${cable.from.port}`)?.source;
    const target = anchors.get(`${cable.to.unit}.${cable.to.port}`)?.target;
    if (!source || !target) continue;
    const route = chooseRoute({
      source,
      target,
      lane: lanes?.get(cable.id) ?? 0,
      obstacles,
      taken,
    });
    routes.set(cable.id, route.points);
    taken.push(...segmentsOf(route.points));
  }
  return routes;
}
