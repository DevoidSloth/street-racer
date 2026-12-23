import test from 'node:test';
import assert from 'node:assert/strict';
import { rig, until, sleep, car, circle } from './net-helpers.mjs';
import { RemoteTrack, ClockSync, defaultUrl } from '../src/net.js';
import { BODY, newState, writeBody, readBody } from '../server/protocol.js';

const rng = seed => () => (seed = seed * 16807 % 2147483647) / 2147483647;
const angle = (a, b) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b)));

/** Plays a circle drift through a simulated network in virtual time. */
function simulate({ latency = 30, jitter = 0, loss = 0, reorder = false, gap = null, seconds = 20, seed = 7, motion = circle }) {
  const rand = rng(seed), track = new RemoteTrack(), out = newState(), dv = new DataView(new ArrayBuffer(BODY));
  const packets = [];
  let lastArrive = 0;
  for (let t = 0; t < seconds * 1000; t += 1000 / 30) {
    if (rand() < loss || (gap && t > gap[0] && t < gap[1])) continue;
    let at = t + latency + rand() * jitter;
    if (!reorder) at = lastArrive = Math.max(at, lastArrive);
    packets.push({ t, at });
  }
  packets.sort((a, b) => a.at - b.at);
  const res = { max: 0, sum: 0, n: 0, hMax: 0, step: 0, track, delay: 0 };
  let i = 0, px = null, pz = 0;
  for (let now = 0; now < seconds * 1000; now += 1000 / 60) {
    for (; i < packets.length && packets[i].at <= now; i++) {
      const s = track.slot(packets[i].t);
      if (!s) continue;
      writeBody(dv, 0, { ...newState(), ...motion(packets[i].t), skid: [0, 0, 0, 0] }); readBody(dv, 0, s);
      track.arrived(now - packets[i].t);
    }
    if (!track.sample(now, out) || now < 2000) continue;
    const truth = motion(now - track.delay), e = Math.hypot(out.x - truth.x, out.z - truth.z);
    res.max = Math.max(res.max, e); res.sum += e * e; res.n++; res.hMax = Math.max(res.hMax, angle(out.h, truth.h));
    if (px !== null) res.step = Math.max(res.step, Math.hypot(out.x - px, out.z - pz));
    px = out.x; pz = out.z; res.delay = Math.max(res.delay, track.delay);
  }
  res.rms = Math.sqrt(res.sum / res.n);
  return res;
}

test('interpolation accuracy: clean, jittery, lossy, reordered', () => {
  const report = {};
  for (const [name, cfg, max, delay] of [
    ['clean', {}, 0.01, 110],
    ['jitter 60 ms', { jitter: 60 }, 0.15, 160],
    ['jitter 60 ms + 10% loss', { jitter: 60, loss: 0.1 }, 0.5, 180],
    ['jitter 80 ms, reordered, 5% loss', { jitter: 80, loss: 0.05, reorder: true }, 0.5, 200],
  ]) {
    const r = simulate(cfg);
    report[name] = { rmsCm: +(r.rms * 100).toFixed(2), maxCm: +(r.max * 100).toFixed(2), delayMs: Math.round(r.delay), stepM: +r.step.toFixed(2) };
    assert.ok(r.max < max, `${name}: max error ${r.max} m`); assert.ok(r.hMax < 0.12, `${name}: heading ${r.hMax}`);
    assert.ok(r.delay < delay, `${name}: delay ${r.delay}`); assert.ok(r.step < 0.75, `${name}: 26 m/s is 0.43 m a frame, saw ${r.step}`);
  }
  console.log(report);
});

test('a 400 ms outage is extrapolated, capped and blended back without a jump', () => {
  const r = simulate({ gap: [8000, 8400] });
  assert.ok(r.max < 5, `max error ${r.max}`); assert.ok(r.step < 1.2, `largest frame step ${r.step}`);
  const long = new RemoteTrack(), out = newState();
  for (let t = 0; t <= 300; t += 30) { Object.assign(long.slot(t), car({ x: t * 0.05, vx: 50 }), { skid: [0, 0, 0, 0] }); long.arrived(20); }
  for (let now = 320; now < 5000; now += 16) long.sample(now, out);
  assert.ok(out.x > 15 && out.x <= 15 + 50 * 0.3 + 0.01, `stops at the cap: ${out.x}`); assert.ok(out.speed < 0.01 && out.stale);
});

test('heading takes the short way round; teleports cut; duplicates and old packets are harmless', () => {
  const tr = new RemoteTrack(), out = newState(), put = (t, o) => { const s = tr.slot(t); if (s) Object.assign(s, car(o), { skid: [0, 0, 0, 0], tp: o.tp || 0 }); return s; };
  put(0, { h: 3.1 }); put(100, { h: -3.1 });
  tr.eval(50, out); assert.ok(angle(out.h, Math.PI) < 1e-6);
  assert.equal(put(100, {}), null);
  put(200, { x: 3, tp: 1 });
  tr.eval(190, out); assert.equal(out.x, 0); tr.eval(200, out); assert.equal(out.x, 3);
  put(300, { x: 400, tp: 1 }); tr.eval(299, out); assert.equal(out.x, 3);
  for (let t = 400; t < 3000; t += 10) put(t, { tp: 1 });
  assert.equal(put(5, {}), null);
  for (let i = 1; i < tr.ring.length; i++) assert.ok(tr.ring[i].t > tr.ring[i - 1].t);
});

test('clock sync converges under asymmetric jitter', () => {
  const c = new ClockSync(), rand = rng(3);
  for (let i = 0, t = 1000; i < 40; i++, t += 1000) { const up = 20 + rand() * 60, down = 20 + rand() * 60; c.add(t, t + up + down, t + up + 5000); }
  assert.ok(Math.abs(c.offset - 5000) < 15, `offset ${c.offset}`);
});

test('default url', () => {
  assert.equal(defaultUrl({ protocol: 'https:', host: 'x.io' }), 'wss://x.io/ws');
  assert.equal(defaultUrl({ protocol: 'http:', host: 'a:5173' }), 'ws://a:5173/ws');
});

/** WebSocket whose incoming traffic is late and uneven but in order, like TCP. */
class LaggySocket extends WebSocket {
  #cb = null; #due = 0;
  set onmessage(fn) {
    this.#cb = fn;
    super.onmessage = e => { const now = performance.now(); this.#due = Math.max(this.#due, now + 20 + Math.random() * 50); setTimeout(() => this.#cb(e), this.#due - now); };
  }
  get onmessage() { return this.#cb; }
}

test('end to end: two drifting clients see each other in the right place, without garbage', async t => {
  const r = await rig(t);
  const a = r.net(), b = r.net({ WebSocket: LaggySocket });
  await a.createRoom({ name: 'a', car: 'kage' }); await b.joinRoom(a.room.code, { name: 'b', car: 'toro' });
  await until(() => a.clock.count > 6 && b.clock.count > 6);
  const errs = [], t0 = performance.now(), v = car();
  let map, obj, sent = 0;
  while (performance.now() - t0 < 2500) {
    const now = performance.now();
    if (a.sendState(circle(now, v), { score: Math.floor(now - t0), drifting: true })) sent++;
    b.sendState(circle(now + 3000));
    const m = b.sample(now), o = m.get(a.id);
    assert.equal(m.has(b.id), false);
    if (o && now - t0 > 1200) {
      if (obj) assert.ok(obj === o && map === m);
      map = m; obj = o;
      const truth = circle(now - o.delay); // both clocks are this process's clock
      errs.push(Math.hypot(o.x - truth.x, o.z - truth.z));
      assert.ok(o.drifting && o.name === 'a' && o.car === 'kage' && o.score > 0);
    }
    await sleep(6);
  }
  assert.ok(sent > 65 && sent < 80, `sent ${sent} in 2.5 s`);
  errs.sort((x, y) => x - y);
  const p95 = errs[Math.floor(errs.length * 0.95)];
  console.log({ samples: errs.length, medianM: +errs[errs.length >> 1].toFixed(3), p95M: +p95.toFixed(3), delay: Math.round(obj.delay) });
  assert.ok(p95 < 0.8, `p95 error ${p95} m`); // includes ~20 ms of clock error at 26 m/s
  assert.ok(a.sample().has(b.id));
  b.leave(); await until(() => !a.sample().has(b.id));
});

test('bandwidth with a full room', async t => {
  const r = await rig(t), all = await r.room(8);
  await until(() => all.every(n => n.clock.count > 4));
  let down = 0, frames = 0; const orig = all[0]._snapshot.bind(all[0]);
  all[0]._snapshot = d => { down += d.byteLength + (d.byteLength > 125 ? 4 : 2); frames++; orig(d); };
  const t0 = performance.now();
  while (performance.now() - t0 < 2000) { for (const n of all) n.sendState(circle(performance.now())); await sleep(5); }
  const s = (performance.now() - t0) / 1000;
  console.log({ downKBps: +(down / s / 1000).toFixed(2), snapshotsPerSec: +(frames / s).toFixed(1), upKBps: +((41 + 6) * 30 / 1000).toFixed(2) });
  assert.ok(down / s < 10_000 && frames / s > 25);
  assert.equal(all[0].sample().size, 7);
});

test('height over a crest is smooth and accurate', () => {
  const tr = new RemoteTrack(), out = newState(), y = t => 6 * Math.sin(t / 900); let worst = 0, kink = 0, py = null, pv = null;
  for (let t = 0; t < 900; t += 1000 / 30) Object.assign(tr.slot(t), car({ y: y(t) }), { skid: [0, 0, 0, 0] });
  for (let t = 100; t < 800; t += 4) { tr.eval(t, out); worst = Math.max(worst, Math.abs(out.y - y(t))); if (py !== null) { const v = (out.y - py) / .004; if (pv !== null) kink = Math.max(kink, Math.abs(v - pv)); pv = v; } py = out.y; }
  assert.ok(worst < .002, `error ${worst}`); assert.ok(kink < .08, `vertical speed jumps by ${kink} m/s`);
});
