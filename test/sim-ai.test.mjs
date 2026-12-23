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

test('AI laps the test circuit in every car and drifts when skilled', () => {
  for (const id of IDS) for (const sk of [.3, .9]) { const q = lap(track, id, sk); assert.ok(q.done && !q.wrong && q.hits < 4 && !q.spin, `${id} ${sk} ${JSON.stringify(q)}`); if (sk > .5) assert.ok(q.drift > .2, `${id} drifts ${q.drift}`); }
});

test('a crude keyboard player can lap the circuit', () => {
  // steer only -1/0/1, throttle and brake only on/off, 150 ms late, plus a handbrake tap for tight corners
  for (const id of IDS.filter((_, i) => i % 2 === 0)) {
    const c = track.circuit, P = c.points, n = P.length, v = new Vehicle(CAR_SPECS[id], null, track); v.reset(c.grid[0]); const r = new Race(c, 1), q = []; let t = 0, hits = 0, hb = 0, spin = 0;
    for (; t < 260; t += dt) {
      let i = 0, b = 1e9; for (let k = 0; k < n; k++) { const d = (P[k][0] - v.x) ** 2 + (P[k][1] - v.z) ** 2; if (d < b) { b = d; i = k; } }
      const at = m => P[(i + Math.round(m / 4)) % n], e = p => { const a = Math.atan2(-(p[1] - v.z), p[0] - v.x), h = v.speed > 3 ? Math.atan2(-v.vz, v.vx) : v.h; return Math.atan2(Math.sin(h - a), Math.cos(h - a)); };
      const e1 = e(at(8 + v.speed * .5)), e2 = e(at(15 + v.speed * 1.3)); if (hb <= -1.5 && Math.abs(e2) > .7 && v.speed > 14 && v.drift < .3) hb = .25; hb -= dt;
      q.push({ steer: Math.abs(e1) > .09 ? Math.sign(e1) : 0, throttle: v.speed < (Math.abs(e2) > .45 ? 17 : 32) ? 1 : 0, brake: Math.abs(e2) > .45 && v.speed > 23 ? 1 : 0, handbrake: hb > 0 });
      v.step(dt, q.length > 18 ? q.shift() : {}); hits += v.events.filter(x => x.type === 'hit' && x.impulse > 3).length; v.events.length = 0; if (v.speed > 8 && Math.abs(v.slip) > 1.5) spin++; if (r.update(1, v.x, v.z, t * 1000).finished) break;
    }
    assert.ok(r.get(1).finished && t < 180, `${id} ${t}`); assert.ok(hits < 6 && spin < 30, `${id} hits ${hits} spin ${spin}`);
  }
});

test('eight-car race: everybody finishes, standings are ordered', () => {
  const c = track.circuit, vs = IDS.slice(0, 8).map((id, i) => { const v = new Vehicle(CAR_SPECS[id], null, track); v.reset(c.grid[i]); return v; }), ds = vs.map((v, i) => new Driver(v, c, .4 + i * .08, i + 1)), r = new Race(c, 2); let t = 0;
  for (; t < 400 && r.state.phase !== 'done'; t += dt) { vs.forEach((v, i) => v.step(dt, ds[i].think(dt, vs))); resolveCars(vs); vs.forEach((v, i) => { v.events.length = 0; r.update(i, v.x, v.z, t * 1000); }); }
  assert.equal(r.state.phase, 'done', 't=' + t); const s = r.standings(); assert.ok(s.every((x, i) => x.pos === i + 1 && x.lapTimes.length === 2 && (!i || x.time >= s[i - 1].time)));
});

test('race: wrong way, no gained lap by reversing over the line, AI un-sticks', () => {
  const c = track.circuit, P = c.points, n = P.length, r = new Race(c, 2); let t = 0;
  for (let i = -3; i <= 4; i++) r.update('p', ...P[(i + n) % n], t += 100); assert.equal(r.get('p').lap, 1); assert.equal(r.get('p').wrongWay, false);
  for (let i = 4; i >= -8; i--) r.update('p', ...P[(i + n) % n], t += 100); assert.equal(r.get('p').wrongWay, true);
  for (let i = -8; i <= 6; i++) r.update('p', ...P[(i + n) % n], t += 100); assert.equal(r.get('p').lap, 1); assert.equal(r.get('p').wrongWay, false); assert.ok(r.get('p').progress < 100);
  const g = P[60], q = P[61], v = new Vehicle(CAR_SPECS.stallion, null, track); v.reset({ x: g[0], z: g[1], h: Math.atan2(-(q[1] - g[1]), q[0] - g[0]) + 1.6 }); run(v, 2, () => ({ throttle: 1 }));
  const d = new Driver(v, c, .7, 2), a = r.project(v.x, v.z).s; for (let k = 0; k < 120 * 20; k++) v.step(dt, d.think(dt, [])); assert.ok(r.project(v.x, v.z).s - a > 150);
});

const city = loadCity();
test('AI laps the real city circuit', { skip: city ? false : 'city assets not built' }, () => {
  for (const id of IDS) for (const sk of [.4, .9]) { const q = lap(city, id, sk, 1, 400); assert.ok(q.done && q.hits < 3 && !q.spin, `${id} ${sk} ${JSON.stringify(q)}`); }
});
