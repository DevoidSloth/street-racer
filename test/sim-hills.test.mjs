import test from 'node:test';
import assert from 'node:assert/strict';
import { CAR_SPECS, Vehicle } from '../src/sim/vehicle.js';
import { World, makeTestWorld } from '../src/sim/world.js';
import { DriftScorer } from '../src/sim/drift.js';
import { Driver } from '../src/sim/ai.js';
import { Race } from '../src/sim/race.js';
import { resolveCars, pushFromRemote } from '../src/sim/collide.js';
import { dt, DEG, IDS, open, run, rolling, enter, finite, human, lap, loadCity } from './sim-helpers.mjs';

test('flat maps stay flat, slopes tilt the car and gravity pulls along them', () => {
  const f = rolling('kage', 90); run(f, 2, t => ({ throttle: 1, steer: Math.sin(t * 3) })); assert.equal(f.y, 0); assert.equal(f.slope, 0); assert.equal(f.loadK, 1);
  const hill = makeTestWorld({ open: true, size: 3000, hills: (x) => x * .1 }), up = new Vehicle(CAR_SPECS.kage, null, hill), dn = new Vehicle(CAR_SPECS.kage, null, hill); up.reset({ x: 0, z: 0, h: 0 }); dn.reset({ x: 0, z: 0, h: Math.PI });
  assert.ok(Math.abs(up.slope - Math.atan(.1)) < .003 && Math.abs(dn.slope + Math.atan(.1)) < .003); assert.ok(Math.abs(up.y) < .01);
  run(up, 1, () => ({})); assert.ok(Math.abs(up.x) < .1, 'holds still on the hill'); run(up, 5, () => ({ throttle: 1 })); run(dn, 5, () => ({ throttle: 1 })); assert.ok(dn.speed > up.speed + 2.5, `${up.speed} ${dn.speed}`); assert.ok(Math.abs(up.y - up.x * .1) < .03, `${up.y} ${up.x * .1}`); assert.ok(up.pitch > .08 && dn.pitch < -.05);
  for (const w of up.wheels) assert.ok(Math.abs(w.comp) < .09);
  const side = new Vehicle(CAR_SPECS.kage, null, hill); side.reset({ x: 0, z: 0, h: Math.PI / 2 }); assert.ok(side.roll < -.08, `right side is uphill: ${side.roll}`);
});

test('dips press, crests lighten, sharp crests fly and land', () => {
  const w = makeTestWorld({ open: true, size: 2000, hills: x => 5 * Math.sin(x * .04) }), v = rolling('hayate', 80, w, { x: 0, z: 0, h: 0 }); let mn = 9, mx = 0; run(v, 8, () => ({ throttle: v.speed < 22 ? 1 : .1 }), () => { mn = Math.min(mn, v.loadK); mx = Math.max(mx, v.loadK); }); assert.ok(mn < .75 && mx > 1.25, `${mn} ${mx}`); assert.ok(!v.events.some(e => e.type === 'land'));
  const ramp = makeTestWorld({ open: true, size: 2000, hills: x => x < 60 ? Math.max(0, x) * .12 : Math.max(0, 7.2 - (x - 60) * .12) }), j = rolling('hayate', 120, ramp, { x: -40, z: 0, h: 0 }); let air = 0, low = 0; run(j, 6, () => ({ throttle: .5 }), () => { if (j.airborne) air += dt; low = Math.min(low, j.y - ramp.height(j.x, j.z)); });
  const land = j.events.find(e => e.type === 'land'); assert.ok(land && land.impulse > 1 && air > .25, `air ${air}`); assert.ok(low > -.12, `sinks ${low}`); assert.ok(finite(j) && Math.abs(j.slip) < .1);
});

test('grip per surface and per map; snow drifts are long, lazy and controllable', () => {
  assert.deepEqual(makeTestWorld({ open: true, size: 400, grip: { all: .5, road: .9 } }).mu, [.45, .47, .5]); assert.equal(open.mu[0], 1);
  const snow = makeTestWorld({ open: true, size: 16000, grip: .55 });
  for (const id of IDS) {
    const stop = w => { const v = rolling(id, 100, w); let t = 0; while (v.speed > 1 && t < 20) { v.step(dt, { brake: 1 }); t += dt; } return v.x; }; assert.ok(stop(snow) > stop(open) * 1.5, `${id} ${stop(snow)} ${stop(open)}`);
    const v = rolling(id, 80, snow); enter(v, -1); let mn = 99, mx = 0; run(v, 9, human(.2, s => ({ throttle: .8, steer: s.slip * DEG < 34 ? -1 : 0 })), t => { if (t > 3) { mn = Math.min(mn, v.slip * DEG); mx = Math.max(mx, v.slip * DEG); } }); assert.ok(mn > 14 && mx < 58, `${id} ${mn.toFixed(0)}..${mx.toFixed(0)}`);
    run(v, 3, () => ({ throttle: .3 })); assert.ok(Math.abs(v.slip) * DEG < 8, `${id} recovers on snow`);
  }
});

test('AI laps hills, snow, and snowy hills', () => {
  for (const [name, o, lim] of [['hills', { hills: true }, 3], ['snow', { grip: .55 }, 3], ['snowhills', { hills: true, grip: .55 }, 9]]) { const w = makeTestWorld(o); for (const id of IDS.filter((_, i) => i % 3 === 0)) for (const sk of [.3, .9]) { const q = lap(w, id, sk, 1, 400); assert.ok(q.done && q.hits < lim, `${name} ${id} ${sk} ${JSON.stringify(q)}`); } }
});

// every map that has been built so far
import { readdirSync } from 'node:fs';
let maps = []; try { maps = readdirSync(new URL('../public/assets/maps/', import.meta.url)); } catch { /* none yet */ }
for (const id of maps) { const w = loadCity(`../public/assets/maps/${id}/`, 'map.json'); if (w) test(`AI laps map ${id}`, () => { for (const c of ['kage', 'toro', 'keitora', 'raijin']) { const q = lap(w, c, .8, 1, 600); assert.ok(q.done && q.hits < 15, `${c} ${JSON.stringify(q)}`); } }); }
