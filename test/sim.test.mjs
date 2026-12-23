import test from 'node:test';
import assert from 'node:assert/strict';
import { CAR_SPECS, Vehicle } from '../src/sim/vehicle.js';
import { World, makeTestWorld } from '../src/sim/world.js';
import { DriftScorer } from '../src/sim/drift.js';
import { Driver } from '../src/sim/ai.js';
import { Race } from '../src/sim/race.js';
import { resolveCars, pushFromRemote } from '../src/sim/collide.js';
import { dt, DEG, IDS, open, run, rolling, enter, finite, human, lap, loadCity } from './sim-helpers.mjs';

const track = makeTestWorld();

test('specs: twenty cars with distinct performance', () => {
  assert.equal(IDS.length, 20); for (const id of 'seiryu hayate rota kage toge stutt stallion brawler toro bavar raijin boxa shiden hakone tourer isar corsa hane bosozoku keitora'.split(' ')) assert.ok(CAR_SPECS[id], id);
  for (const id of IDS) {
    const v = new Vehicle(CAR_SPECS[id], null, open); v.reset({ x: -7500, z: 0, h: 0 }); let t100 = 0;
    run(v, 60, () => ({ throttle: 1 }), t => { if (!t100 && v.speed > 27.78) t100 = t; });
    assert.ok(t100 > 2.6 && t100 < 6.6, `${id} 0-100 ${t100}`);
    assert.ok(Math.abs(v.speed * 3.6 - v.spec.top) < 14, `${id} top ${v.speed * 3.6}`);
    assert.ok(Math.abs(v.z) < .05 && Math.abs(v.slip) < .01, id + ' tracks straight');
  }
});

test('grip driving is stable at speed for every car', () => {
  for (const id of IDS) for (const kmh of [110, 150, 200]) {
    if (kmh > CAR_SPECS[id].top * .92) continue;
    let v = rolling(id, kmh), mx = 0; run(v, 4, t => ({ throttle: .8, steer: Math.sin(t * 5) * .6 }), () => mx = Math.max(mx, Math.abs(v.slip) * DEG)); assert.ok(mx < 10, `${id} ${kmh} slalom ${mx}`);
    v = rolling(id, kmh); mx = 0; run(v, 2, () => ({ throttle: .6, steer: 1 }), () => mx = Math.max(mx, Math.abs(v.slip) * DEG)); assert.ok(mx < 10, `${id} ${kmh} full lock ${mx}`);
    v = rolling(id, kmh); v.yawRate = .8; run(v, 1.5, () => ({ throttle: .6 })); assert.ok(Math.abs(v.slip) * DEG < 2 && Math.abs(v.yawRate) < .05, `${id} ${kmh} disturbance`);
  }
});

test('auto reverse, manual gears, nitro, boost, events', () => {
  const v = new Vehicle(CAR_SPECS.hayate, null, open); run(v, 2.5, () => ({ brake: 1 })); assert.equal(v.gear, -1); assert.ok(v.forward < -3);
  run(v, 3, () => ({ throttle: 1 })); assert.ok(v.gear >= 1 && v.forward > 5); assert.ok(v.boost > .5);
  run(v, 3, () => ({ throttle: 1 })); run(v, .4, () => ({})); const types = new Set(v.events.map(e => e.type)); assert.ok(types.has('shift') && types.has('backfire'));
  const a = rolling('toge', 80), b = rolling('toge', 80); run(a, 3, () => ({ throttle: 1 })); run(b, 3, () => ({ throttle: 1, nitro: true })); assert.ok(b.speed > a.speed + 4 && b.nitro < .5);
  const m = new Vehicle(CAR_SPECS.kage, null, open); run(m, 4, () => ({ throttle: 1, auto: false })); assert.equal(m.gear, 1); m.step(dt, { throttle: 1, auto: false, shiftUp: true }); m.step(dt, { throttle: 1, auto: false, shiftUp: true }); assert.equal(m.gear, 2);
});

test('kerbs lift the wheels and emit events', () => {
  const P = track.circuit.points[20], v = new Vehicle(CAR_SPECS.bavar, null, track), h = track.circuit.checkpoints[0].h; v.reset({ x: P[0], z: P[1], h: h - .25 });
  let curb = 0, comp = 0, y = 0; run(v, 4, () => ({ throttle: .6 }), () => { curb += v.events.filter(e => e.type === 'curb').length; v.events.length = 0; comp = Math.max(comp, ...v.wheels.map(w => Math.abs(w.comp))); y = Math.max(y, v.y); });
  assert.ok(curb >= 1 && comp > .02 && y > .06, `${curb} ${comp} ${y}`);
});

test('no tunnelling at 80 m/s, any angle; walls never trap the car', () => {
  // a 0.3 m thin barrier across an open field, plus the solid track walls
  const n = 400, cell = .5, f = new Float32Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) f[j * n + i] = Math.abs(-100 + (i + .5) * cell - 40) - .15;
  const thin = new World({ size: 200, field: { n, cell }, surface: { n, cell } }, f, new Uint8Array(n * n));
  for (const id of ['toge', 'toro', 'brawler']) for (let k = 0; k < 24; k++) {
    const h = (k / 24 - .5) * 2.8, v = rolling(id, 288, thin, { x: -10, z: 0, h }); v.vx = 80 * Math.cos(h * .9); v.vz = -80 * Math.sin(h * .9); v.yawRate = (k % 5 - 2) * 2; let hit = 0;
    run(v, 3, () => ({ throttle: 1, steer: k % 3 - 1 }), () => { assert.ok(v.x < 40.1 && Math.abs(v.z) < 100.1, `${id} ${k} escaped to ${v.x},${v.z}`); hit += v.events.filter(e => e.type === 'hit').length; v.events.length = 0; }); assert.ok(finite(v));
    if (Math.abs(h) < .8) assert.ok(hit > 0);
  }
  for (const id of IDS) for (const a of [0, .5, 1.2, 1.57]) {
    const g = track.circuit.points[100], q = track.circuit.points[101], h = Math.atan2(-(q[1] - g[1]), q[0] - g[0]) + a, v = rolling(id, 60, track, { x: g[0], z: g[1], h });
    run(v, 3, () => ({ throttle: 1 })); const x = v.x, z = v.z; run(v, 3, () => ({ brake: 1 })); if (a > 1) assert.ok(Math.hypot(v.x - x, v.z - z) > 2.5, `${id} reverses out (${a}): ${Math.hypot(v.x - x, v.z - z)}`);
    assert.ok(track.dist(v.x, v.z) > .3);
  }
  // a glancing hit slides along and keeps most of its speed
  const v = rolling('kage', 120, thin, { x: 30, z: 80, h: 1.42 }), s = v.speed; run(v, 1.2, () => ({ throttle: .5 })); assert.ok(v.speed > s * .75, `glance ${v.speed / s}`);
});

test('NaN-free and inside the map under minutes of random input', () => {
  let r = 7; const rnd = () => (r = r * 16807 % 2147483647) / 2147483647;
  for (const id of IDS) {
    const v = new Vehicle(CAR_SPECS[id], null, track); v.reset(track.circuit.grid[0]); let inp = {};
    for (let i = 0; i < 120 * 120; i++) {
      if (i % 25 === 0) inp = { throttle: rnd() < .7 ? 1 : 0, brake: rnd() < .15 ? 1 : 0, steer: Math.round(rnd() * 2 - 1), handbrake: rnd() < .12, nitro: rnd() < .2, shiftUp: rnd() < .1, shiftDown: rnd() < .1, auto: rnd() < .8 };
      v.step(dt, inp); if (i % 7 === 0) { assert.ok(finite(v), id + ' finite'); assert.ok(track.dist(v.x, v.z) > 0, id + ' inside'); assert.ok(Math.abs(v.pitch) < .2 && Math.abs(v.roll) < .2 && Math.abs(v.heave) < .12, 'body'); assert.ok(v.rpm >= 0 && v.rpm <= v.spec.redline + 1); }
    }
  }
  const v = new Vehicle(CAR_SPECS.kage, null, track); v.step(dt, { throttle: NaN, steer: undefined, brake: 'x' }); v.step(dt); assert.ok(finite(v));
});

test('car contacts: momentum, separation, remote push', () => {
  const a = rolling('toge', 70, open), b = rolling('brawler', 0, open, { x: 12, z: .4, h: 0 }); const p0 = a.mass * a.vx; let mx = 0, first = 0;
  run(a, 3, () => ({}), () => { b.step(dt, {}); const pb = a.mass * a.vx + b.mass * b.vx; resolveCars([a, b]); assert.ok(Math.abs(a.mass * a.vx + b.mass * b.vx - pb) < 1e-6 * p0); mx = Math.max(mx, b.speed); if (a.events.some(e => e.type === 'hit')) first = 1; });
  assert.ok(first && mx > 4 && b.x - a.x > 4, `${mx} ${b.x - a.x}`);
  const c = rolling('kage', 60, open); run(c, 2, () => ({ throttle: .5 }), () => pushFromRemote(c, [{ x: 20, z: 0, h: 1.57, vx: 0, vz: 0, halfL: 2.2, halfW: .9 }])); assert.ok(finite(c) && c.hits > 0);
});

test('step cost', () => {
  const v = new Vehicle(CAR_SPECS.kage, null, track); v.reset(track.circuit.grid[0]); const d = new Driver(v, track.circuit, .8, 1); for (let i = 0; i < 2e4; i++) v.step(dt, d.think(dt, []));
  const t0 = performance.now(); for (let i = 0; i < 6e4; i++) v.step(dt, d.think(dt, [])); const us = (performance.now() - t0) / 60; console.log(`step + AI: ${us.toFixed(2)} us`); assert.ok(us < 20, us + ' us');
});

