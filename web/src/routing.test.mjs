// The route arithmetic, tested on its own: `node --test` (Node 20+ built in, no dependency).
//
// Geometry lives in one pure module so it can be tested without a browser, which is what the
// Python suite cannot do - `tests/test_canvas_contract.py` pins that this module is the only
// place a route is decided, and these cases pin what it decides.

import assert from 'node:assert/strict';
import test from 'node:test';

import {
  LANE_GAP,
  centreLane,
  corridorKey,
  crosses,
  gutters,
  handlePoints,
  inkBetween,
  laneOffsets,
  obstaclesOf,
  routeAll,
  routeCable,
  segmentsOf,
  sharesInk,
} from './routing.js';

test('a cable to a machine shares a corridor with the cable that runs back', () => {
  assert.equal(corridorKey('octatrack_1', 'h4midi_1'), corridorKey('h4midi_1', 'octatrack_1'));
});

test('one cable in a corridor sits on the centre line', () => {
  assert.equal(laneOffsets([{ id: 'c1', from: 'a', to: 'b' }]).get('c1'), 0);
});

test('four cables between the same machines get four distinct lanes', () => {
  const cables = ['c4', 'c1', 'c3', 'c2'].map((id) => ({ id, from: 'a', to: 'b' }));
  const offsets = laneOffsets(cables);
  const values = [...offsets.values()].sort((one, other) => one - other);
  assert.deepEqual(
    values,
    [-1.5, -0.5, 0.5, 1.5].map((step) => step * LANE_GAP),
  );
  assert.equal(new Set(values).size, 4, 'no two cables may share a line');
});

test('a lane does not depend on the order the cables arrive in', () => {
  const cables = [
    { id: 'c3', from: 'a', to: 'b' },
    { id: 'c1', from: 'a', to: 'b' },
    { id: 'c2', from: 'b', to: 'c' },
  ];
  const forward = laneOffsets(cables);
  const backward = laneOffsets([...cables].reverse());
  for (const [id, offset] of forward) {
    assert.equal(backward.get(id), offset, `${id} moved`);
  }
});

test('a forward route turns once, in the middle of the corridor', () => {
  const { points } = routeCable({ source: { x: 0, y: 10 }, target: { x: 400, y: 90 } });
  assert.equal(points.length, 4);
  assert.equal(points[1].x, 200);
  assert.equal(points[2].x, 200);
});

test('two lanes draw two different vertical runs', () => {
  const middle = routeCable({ source: { x: 0, y: 10 }, target: { x: 400, y: 90 } }).points[1].x;
  const beside = routeCable({
    source: { x: 0, y: 10 },
    target: { x: 400, y: 90 },
    lane: LANE_GAP,
  }).points[1].x;
  assert.notEqual(middle, beside);
});

test('a cable that runs backwards turns outside the card it left', () => {
  const { points } = routeCable({ source: { x: 400, y: 0 }, target: { x: 0, y: 100 } });
  assert.ok(points[1].x > 400, 'the turn clears the source card instead of cutting through it');
});

test('the path is one move, straight runs and rounded corners', () => {
  const { path } = routeCable({ source: { x: 0, y: 0 }, target: { x: 100, y: 60 } });
  assert.match(path, /^M 0 0 /);
  assert.ok(path.includes(' Q '), 'corners are quadratic curves');
  assert.ok(!path.includes('NaN') && !path.includes('undefined'));
});

test('sockets at the same height still produce a drawable path', () => {
  const { path, points } = routeCable({ source: { x: 0, y: 40 }, target: { x: 200, y: 40 } });
  assert.equal(points.length, 4);
  assert.ok(path.startsWith('M 0 40'));
  assert.ok(!path.includes('NaN'));
});

// ---------------------------------------------------------------- around the cards

//: Two machines 460 apart (graph.py's COLUMN_X) with a third card parked between them.
const SOURCE = { x: 316, y: 60 };
const TARGET = { x: 744, y: 400 };
const BLOCKER = { id: 'blocker', x: 400, y: 150, width: 300, height: 200 };

test('a drawn card becomes the rectangle a route must avoid', () => {
  const [rect] = obstaclesOf([
    { id: 'a', position: { x: 10, y: 20 }, measured: { width: 300, height: 200 } },
  ]);
  assert.deepEqual(rect, { id: 'a', x: 10, y: 20, width: 300, height: 200 });
});

test('a card the browser has not measured yet uses the model size', () => {
  const [rect] = obstaclesOf([
    { id: 'a', position: { x: 0, y: 0 }, data: { size: { width: 300, height: 120 } } },
  ]);
  assert.equal(rect.height, 120, 'graph.py publishes the estimate for this frame');
});

test('a node with no position is ignored rather than guessed at', () => {
  assert.deepEqual(obstaclesOf([null, { id: 'no-position' }]), []);
});

test('a channel never lands on a card', () => {
  const cards = [
    { id: 'a', x: 0, y: 0, width: 300, height: 400 },
    { id: 'b', x: 460, y: 0, width: 300, height: 400 },
  ];
  const channels = gutters(cards);
  assert.ok(channels.length >= 3, 'the gap between the cards and one channel either side');
  for (const channel of channels) {
    for (const card of cards) {
      assert.ok(
        channel <= card.x || channel >= card.x + card.width,
        `channel ${channel} sits on ${card.id}`,
      );
    }
  }
});

test('a card in the corridor pushes the cable into a free channel', () => {
  const middle = centreLane(SOURCE, TARGET);
  const direct = routeCable({ source: SOURCE, target: TARGET });
  assert.equal(direct.points[1].x, middle, 'the ideal lane is the middle of the corridor');
  assert.ok(crosses(direct.points, [BLOCKER]), 'and that lane runs through the parked machine');

  const { points } = routeCable({ source: SOURCE, target: TARGET, obstacles: [BLOCKER] });
  assert.notEqual(points[1].x, middle, 'the cable took another channel');
  assert.equal(crosses(points, [BLOCKER]), false, 'and it crosses no card');
});

test('dodging a card keeps the lane, so two cables still do not share a line', () => {
  const one = routeCable({ source: SOURCE, target: TARGET, lane: -LANE_GAP / 2, obstacles: [BLOCKER] });
  const other = routeCable({ source: SOURCE, target: TARGET, lane: LANE_GAP / 2, obstacles: [BLOCKER] });
  assert.notEqual(one.points[1].x, other.points[1].x);
});

test('the same rig always draws the same route', () => {
  const once = routeCable({ source: SOURCE, target: TARGET, obstacles: [BLOCKER] });
  const twice = routeCable({ source: SOURCE, target: TARGET, obstacles: [{ ...BLOCKER }] });
  assert.equal(once.path, twice.path);
});

test('a wall across the corridor is dodged over the top', () => {
  // A wall from above the source to below the target: no vertical channel between them works.
  const wall = [{ id: 'wall', x: 400, y: -200, width: 300, height: 900 }];
  const { points } = routeCable({ source: SOURCE, target: TARGET, obstacles: wall });
  assert.equal(crosses(points, wall), false, 'the cable crosses no card');
  assert.equal(points.length, 6, 'out, up, across, down and in');
});

test('a cable running right to left goes around the cards, not through them', () => {
  // The shape fsh_live_2 is full of: the H4MIDI sits to the right of the machine it feeds, so the
  // cable has to cross a column of cards to get home.
  const cards = [
    { id: 'left', x: -521, y: -200, width: 300, height: 300 },
    { id: 'right', x: 560, y: 400, width: 300, height: 300 },
  ];
  const source = { x: 876, y: 490 };
  const target = { x: -537, y: -156 };
  const { points } = routeCable({ source, target, obstacles: cards });
  assert.equal(crosses(points, cards), false, 'the cable crosses no card');
  assert.equal(points.length, 6, 'a detour, not a line through the rig');
});

test('a route with no way through is still drawn, and never as NaN', () => {
  // A card covering the target socket itself: every route ends inside it.
  const trap = [{ id: 'trap', x: TARGET.x - 20, y: TARGET.y - 20, width: 60, height: 60 }];
  const { path, points } = routeCable({ source: SOURCE, target: TARGET, obstacles: trap });
  assert.ok(points.length === 4 || points.length === 6, 'the lane route is the fallback');
  assert.ok(!path.includes('NaN') && !path.includes('undefined'));
});

test('nothing in the way leaves the lane route exactly as it was', () => {
  const free = routeCable({ source: SOURCE, target: TARGET, lane: LANE_GAP });
  const empty = routeCable({ source: SOURCE, target: TARGET, lane: LANE_GAP, obstacles: [] });
  assert.equal(free.path, empty.path);
});

// ---------------------------------------------------------------- the whole rig at once

test('two cables a lane apart do not count as ink', () => {
  const one = { from: { x: 0, y: 0 }, to: { x: 0, y: 100 } };
  const other = { from: { x: LANE_GAP, y: 0 }, to: { x: LANE_GAP, y: 100 } };
  assert.equal(inkBetween(one, other), 0);
  const same = { from: { x: 0, y: 20 }, to: { x: 0, y: 80 } };
  assert.equal(inkBetween(one, same), 60);
});

test('a socket is placed on the row its port occupies, on the side it may be used', () => {
  const anchors = handlePoints([
    {
      id: 'a',
      position: { x: 0, y: 0 },
      measured: { width: 300, height: 300 },
      data: {
        ports: [
          { id: 'in_1', dir: 'in' },
          { id: 'out_1', dir: 'out' },
          { id: 'usb', dir: 'bidir' },
        ],
      },
    },
  ]);
  assert.equal(anchors.get('a.in_1').target.x, -16, 'an input sits on the card\'s left');
  assert.equal(anchors.get('a.in_1').source, null, 'an input cannot send');
  assert.equal(anchors.get('a.out_1').source.x, 316, 'an output sits on its right');
  assert.equal(anchors.get('a.out_1').target, null, 'an output cannot receive');
  assert.equal(anchors.get('a.usb').source.x, 316, 'a bidir jack sends from the right');
  assert.equal(anchors.get('a.usb').target.x, -16, 'and receives on the left');
  assert.equal(anchors.get('a.out_1').source.y - anchors.get('a.in_1').target.y, 22, 'one row apart');
});

test('a whole rig is routed with no cable through a card and none on another cable', () => {
  const cards = [
    { id: 'left', x: 0, y: 0, width: 300, height: 300 },
    { id: 'middle', x: 450, y: 40, width: 300, height: 100 },
    { id: 'right', x: 900, y: 0, width: 300, height: 300 },
  ];
  const anchors = new Map([
    ['left.out_a', { source: { x: 316, y: 60 }, target: null }],
    ['left.out_b', { source: { x: 316, y: 82 }, target: null }],
    ['right.in_a', { source: null, target: { x: 884, y: 60 } }],
    ['right.in_b', { source: null, target: { x: 884, y: 82 } }],
  ]);
  const cables = [
    { id: 'c1', from: { unit: 'left', port: 'out_a' }, to: { unit: 'right', port: 'in_a' } },
    { id: 'c2', from: { unit: 'left', port: 'out_b' }, to: { unit: 'right', port: 'in_b' } },
  ];
  const lanes = laneOffsets(
    cables.map((cable) => ({ id: cable.id, from: cable.from.unit, to: cable.to.unit })),
  );
  const routes = routeAll({ cables, obstacles: cards, anchors, lanes });

  assert.equal(routes.size, 2);
  const laid = [];
  for (const [, points] of routes) {
    assert.equal(crosses(points, cards), false, 'no cable runs through a card');
    assert.equal(sharesInk(points, laid), false, 'no cable lies on one already laid down');
    laid.push(...segmentsOf(points));
  }
});

test('the same rig is routed the same way whatever order the cables arrive in', () => {
  const cards = [{ id: 'middle', x: 450, y: 40, width: 300, height: 100 }];
  const anchors = new Map([
    ['left.out', { source: { x: 316, y: 60 }, target: null }],
    ['right.in', { source: null, target: { x: 884, y: 60 } }],
  ]);
  const cables = [
    { id: 'c1', from: { unit: 'left', port: 'out' }, to: { unit: 'right', port: 'in' } },
    { id: 'c2', from: { unit: 'left', port: 'out' }, to: { unit: 'right', port: 'in' } },
  ];
  const lanes = new Map([
    ['c1', -LANE_GAP / 2],
    ['c2', LANE_GAP / 2],
  ]);
  const forward = routeAll({ cables, obstacles: cards, anchors, lanes });
  const backward = routeAll({ cables: [...cables].reverse(), obstacles: cards, anchors, lanes });
  assert.deepEqual([...forward.entries()], [...backward.entries()]);
});

test('a cable whose socket is unknown is skipped, never guessed at', () => {
  const routes = routeAll({
    cables: [{ id: 'c', from: { unit: 'ghost', port: 'x' }, to: { unit: 'ghost', port: 'y' } }],
    obstacles: [],
    anchors: new Map(),
    lanes: new Map(),
  });
  assert.equal(routes.size, 0);
});
