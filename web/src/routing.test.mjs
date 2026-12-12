// The route arithmetic, tested on its own: `node --test` (Node 20+ built in, no dependency).
//
// Geometry lives in one pure module so it can be tested without a browser, which is what the
// Python suite cannot do - `tests/test_canvas_contract.py` pins that this module is the only
// place a route is decided, and these cases pin what it decides.

import assert from 'node:assert/strict';
import test from 'node:test';

import { LANE_GAP, corridorKey, laneOffsets, routeCable } from './routing.js';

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
