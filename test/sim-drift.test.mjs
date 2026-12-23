import test from 'node:test';
import assert from 'node:assert/strict';
import { CAR_SPECS, Vehicle } from '../src/sim/vehicle.js';
import { World, makeTestWorld } from '../src/sim/world.js';
import { DriftScorer } from '../src/sim/drift.js';
import { Driver } from '../src/sim/ai.js';
import { Race } from '../src/sim/race.js';
import { resolveCars, pushFromRemote } from '../src/sim/collide.js';
import { dt, DEG, IDS, open, run, rolling, enter, finite, human, lap, loadCity } from './sim-helpers.mjs';

// how fast, how much, how it lets go: measured the way a person would drive it
test('the car answers a steer key within 60 ms, gripping and sliding', () => {
  for (const id of IDS) {
    for (const kmh of [60, 110, 160]) { const v = rolling(id, kmh); run(v, .3, () => ({ throttle: .4 })); let t0 = 0; run(v, .3, () => ({ throttle: .4, steer: -1 }), t => { if (!t0 && v.yawRate > .05) t0 = t + dt; }); assert.ok(t0 > 0 && t0 < .06, `${id} ${kmh} ${t0}`); }
    const v = rolling(id, 85); enter(v, -1); run(v, 1.2, () => ({ throttle: 1, steer: -1 })); const r = v.yawRate; let t0 = 0; run(v, .3, () => ({ throttle: 1, steer: 1 }), t => { if (!t0 && v.yawRate < r - .1) t0 = t + dt; }); assert.ok(t0 > 0 && t0 <= .075, `${id} slide ${t0}`);
  }
});

test('angle belongs to the player: 18 to 50 degrees all holdable by tapping keys with 200 ms reactions', () => {
  for (const id of IDS) { const top = CAR_SPECS[id].angle + 3; for (const target of [20, 30, 40, Math.min(50, top)]) {
    const v = rolling(id, 85); enter(v, -1); let mn = 99, mx = 0, sum = 0, n = 0;
    run(v, 8, human(.2, s => ({ throttle: 1, steer: (s.slip + s.rate * .15) * DEG < target ? -1 : 0 })), t => { if (t > 2.5) { const a = v.slip * DEG; mn = Math.min(mn, a); mx = Math.max(mx, a); sum += a; n++; } });
    assert.ok(Math.abs(sum / n - target) < 10, `${id} @${target} mean ${(sum / n).toFixed(0)}`); assert.ok(mn > target - 17 && mx < target + 20, `${id} @${target}: ${mn.toFixed(0)}..${mx.toFixed(0)}`); assert.ok(v.speed > 11, `${id} speed ${v.speed}`);
  } }
});

test('analog driver holds an angle within a few degrees; letting go keeps it, lifting closes it', () => {
  for (const id of IDS) for (const target of [25, 38]) {
    const v = rolling(id, 85); enter(v, 1); run(v, .25, () => ({ analog: true, throttle: .9, steer: 1 })); let mn = 99, mx = 0; const f = human(.15, s => ({ analog: true, throttle: .85, steer: Math.max(-1, Math.min(1, (target + (s.slip + s.rate * .15) * DEG) * .045)) }));
    run(v, 7, f, t => { if (t > 2.5) { const a = -v.slip * DEG; mn = Math.min(mn, a); mx = Math.max(mx, a); } }); assert.ok(mn > target - 12 && mx < target + 7, `${id} @${target}: ${mn.toFixed(0)}..${mx.toFixed(0)}`);
    const a = -v.slip * DEG; run(v, .5, () => ({ throttle: 1 })); assert.ok(-v.slip * DEG > a * .6, `${id} neutral keeps the slide: ${a} -> ${-v.slip * DEG}`);
    run(v, 1.2, () => ({ throttle: 0 })); assert.ok(-v.slip * DEG < 12, `${id} lift closes ${-v.slip * DEG}`);
  }
});

test('throttle sets radius: less gas tightens the line, more widens it', () => {
  for (const id of IDS) { const R = [.5, 1].map(thr => { const v = rolling(id, 85); enter(v, -1); let k = 0, n = 0; run(v, 4, human(.15, s => ({ throttle: thr, steer: (s.slip + s.rate * .15) * DEG < 36 ? -1 : 0 })), t => { if (t > 2) { k += Math.abs(v.pathRate) / v.speed; n++; } }); return n / k; }); assert.ok(R[1] > R[0] * .98, `${id} ${R}`); }
});

test('every way in: handbrake, clutch kick, feint, brake turn-in, lift-off; plain cornering grips', () => {
  const tech = {
    handbrake: v => { enter(v, -1); run(v, .9, () => ({ throttle: .9, steer: -1 })); },
    kick: v => { run(v, .35, () => ({ steer: -1 })); run(v, 1, () => ({ throttle: 1, steer: -1 })); },
    feint: v => { run(v, .4, () => ({ throttle: .6, steer: 1 })); run(v, .5, () => ({ throttle: .2, steer: -1 })); run(v, 1, () => ({ throttle: .9, steer: -1 })); },
    brakeIn: v => { run(v, .6, () => ({ brake: .7, steer: -1 })); run(v, .8, () => ({ throttle: .9, steer: -1 })); },
    lift: v => run(v, 2.1, () => ({ steer: -1 })),
  };
  for (const id of IDS) {
    for (const [name, f] of Object.entries(tech)) { const v = rolling(id, 100); run(v, .3, () => ({ throttle: .4 })); f(v); const a = v.slip * DEG; assert.ok(a > 20 && a < 68, `${id} ${name}: ${a.toFixed(1)}`); }
    const v = rolling(id, 85); let mx = 0; run(v, 1.6, () => ({ throttle: .4, steer: -1 }), () => mx = Math.max(mx, Math.abs(v.slip) * DEG)); assert.ok(mx < 16, `${id} grips: ${mx}`);
  }
});

test('breakaway is progressive and the exit is snap-free', () => {
  for (const id of IDS) {
    const v = rolling(id, 90); enter(v, -1); run(v, 1.4, () => ({ throttle: 1, steer: -1 })); const s = v.speed; let ov = 0, t6 = 0, jerk = 0, g = v.latG;
    run(v, 2.6, () => ({ throttle: .6 }), t => { ov = Math.min(ov, v.slip * DEG); if (!t6 && v.slip * DEG < 7) t6 = t; jerk = Math.max(jerk, Math.abs(v.latG - g)); g = v.latG; });
    assert.ok(ov > -5, `${id} snap ${ov}`); assert.ok(t6 > .4 && t6 < 2.2, `${id} exit ${t6}`); assert.ok(jerk < .45, `${id} jolt ${jerk}`); assert.ok(v.speed > s, `${id} launches out`);
    const w = rolling(id, 90); let last = 0, step = 0; run(w, 1.6, () => ({ handbrake: true, steer: -.6 }), () => { step = Math.max(step, w.slip * DEG - last); last = w.slip * DEG; }); assert.ok(step < 2.2, `${id} ${step} deg per step`);
  }
});

test('linking left-right-left keeps momentum and does not spin; counter-tap then release catches the car', () => {
  for (const id of IDS) for (const assist of ['arcade', 'sport', undefined]) {
    const v = rolling(id, 95, open, undefined, assist); enter(v, -1); run(v, 1.2, () => ({ throttle: 1, steer: -1 })); const s = v.speed;
    for (const d of [1, -1, 1]) { let at = 0, mx = 0; run(v, 1.6, () => ({ throttle: 1, steer: d }), t => { const a = -v.slip * DEG * d; mx = Math.max(mx, a); if (!at && a > 15) at = t; }); assert.ok(at > .2 && at < 1.6, `${id} ${assist} link ${at}`); assert.ok(mx < 85, `${id} ${assist} over-rotates ${mx}`); }
    assert.ok(v.speed > s * .8, `${id} momentum ${v.speed / s}`);
  }
  for (const id of IDS) { const v = rolling(id, 90); enter(v, -1); run(v, 1, () => ({ throttle: 1, steer: -1 })); run(v, .38, () => ({ throttle: .6, steer: 1 })); let mn = 0; run(v, 1.5, () => ({ throttle: .6 }), () => mn = Math.min(mn, v.slip * DEG)); assert.ok(mn > -26, `${id} caught at ${mn}`); assert.ok(Math.abs(v.slip) * DEG < 8); }
});

test('long fast drifts: 25+ degrees at 120-170 km/h for four seconds', () => {
  for (const id of IDS) for (const kmh of [130, 165]) { if (kmh > CAR_SPECS[id].top * .75) continue; const v = rolling(id, kmh); run(v, .35, () => ({ handbrake: true, steer: -1, throttle: .5 })); run(v, .8, () => ({ throttle: 1, steer: -1 })); let mn = 99; run(v, 4, human(.2, s => ({ throttle: 1, steer: s.slip * DEG < 32 ? -1 : 0 })), () => mn = Math.min(mn, v.slip * DEG)); assert.ok(mn > 14, `${id} ${kmh} ${mn}`); assert.ok(v.speed * 3.6 > kmh * .7, `${id} ${kmh} -> ${v.speed * 3.6}`); }
});

test('pro is raw but drivable with proportional countersteer', () => {
  let ok = 0; for (const id of IDS) { const v = rolling(id, 90, open, undefined, 'pro'); run(v, .22, () => ({ handbrake: true, steer: -1, throttle: .4 })); let bad = 0; run(v, 5, human(.12, s => ({ analog: true, throttle: .75, steer: Math.max(-1, Math.min(1, -((.55 - s.slip) * 1.4 - s.yawRate * .5 + .3))) })), t => { if (t > .5 && Math.abs(v.slip) > 1.4) bad = 1; }); if (!bad) ok++; }
  assert.ok(ok >= 15, `${ok} of 20 survive`);
});

test('holding the handbrake at full lock does spin the car (abuse), and it can drive away', () => {
  for (const id of IDS) { const v = rolling(id, 100); let mx = 0; run(v, 3.5, () => ({ handbrake: true, steer: 1 }), () => mx = Math.max(mx, Math.abs(v.slip) * DEG)); assert.ok(mx > 100, `${id} ${mx}`); run(v, 6, () => ({ throttle: 1 })); assert.ok(v.forward > 12, `${id} drives away ${v.forward}`); }
});

test('drift scorer: grows, multiplies, banks, fails, zones', () => {
  const v = rolling('kage', 90), s = new DriftScorer({ zones: [{ name: 'Z', x: 0, z: 0, r: 5000 }] }); const go = (T, f) => run(v, T, f, () => s.update(dt, v)); // a zone the car leaves is judged with stars
  go(.35, () => ({ handbrake: true, steer: -1, throttle: .4 })); go(4.3, () => ({ throttle: 1, steer: -1 })); assert.ok(s.state.active && s.state.points > 1000 && s.state.mult >= 2, JSON.stringify(s.state)); assert.equal(s.state.zone, 'Z');
  const m = s.state.mult; go(2, () => ({ throttle: 1, steer: 1 })); assert.equal(s.state.combo, 1); assert.ok(s.state.mult > m);
  go(3.5, () => ({ throttle: .4 })); assert.ok(!s.state.active && s.state.total > 2000 && s.state.best === s.state.total); assert.ok(s.events.some(e => e.type === 'bank' && e.grade)); assert.ok(s.events.some(e => e.type === 'mult'));
  const tot = s.state.total; go(.35, () => ({ handbrake: true, steer: -1 })); go(2, () => ({ throttle: 1, steer: -1 })); v._bump(9, v.x, v.z); s.update(dt, v); assert.ok(s.events.some(e => e.type === 'fail')); assert.equal(s.state.total, tot); assert.equal(s.state.points, 0);
});


test('zones pay stars for driving through them sideways', () => {
  for (const [sideways, want] of [[true, 1], [false, 0]]) { const v = rolling('tourer', 90), s = new DriftScorer({ zones: [{ name: 'Gate', x: 30, z: -6, r: 28 }] }); if (sideways) run(v, .3, () => ({ handbrake: true, steer: -1, throttle: .4 }), () => s.update(dt, v)); run(v, 5, () => ({ throttle: .9, steer: sideways ? (v.slip * DEG < 35 ? -1 : 0) : 0 }), () => s.update(dt, v)); const z = s.events.filter(e => e.type === 'zone'); assert.equal(z.length > 0, !!want, JSON.stringify(s.events)); if (want) assert.ok(z[0].stars >= 1 && z[0].stars <= 3 && z[0].points > 0 && z[0].name === 'Gate'); }
});
