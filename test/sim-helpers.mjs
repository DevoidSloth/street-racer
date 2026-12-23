import fs from 'node:fs';
import { CAR_SPECS, Vehicle } from '../src/sim/vehicle.js';
import { World, makeTestWorld } from '../src/sim/world.js';
import { Driver } from '../src/sim/ai.js';
import { Race } from '../src/sim/race.js';

export const dt = 1 / 120, DEG = 180 / Math.PI, IDS = Object.keys(CAR_SPECS);
export const open = makeTestWorld({ open: true, size: 16000 });
export const run = (v, T, f, cb) => { for (let i = 0, n = Math.round(T / dt); i < n; i++) { v.step(dt, f(i * dt, v)); cb && cb(i * dt, v); } };
export function rolling(id, kmh, world = open, at = { x: 0, z: 0, h: 0 }, assist) {
  const v = new Vehicle(CAR_SPECS[id], null, world); if (assist !== undefined) v.assist = assist; v.reset(at); const u = kmh / 3.6; v.vx = Math.cos(at.h) * u; v.vz = -Math.sin(at.h) * u; v.wF = v.wR = u / v.R; v.speed = u;
  while (v.gear < v.spec.nGears && u > v.spec.gearSpeed[v.gear - 1] * .85) v.gear++;
  return v;
}
export const enter = (v, dir) => run(v, .3, () => ({ handbrake: true, steer: dir, throttle: .4 }));
export const finite = v => Object.values(v).every(x => typeof x !== 'number' || Number.isFinite(x)) && v.wheels.every(w => Object.values(w).every(Number.isFinite));
/** A person: sees the car `delay` seconds late (slip, its rate, speed). f(seen) -> input */
export function human(delay, f) { const q = [], n = Math.round(delay / dt); let last = null; return (t, v) => { const rate = last === null ? 0 : (v.slip - last) / dt; last = v.slip; q.push({ rate, slip: v.slip, yawRate: v.yawRate, speed: v.speed, t }); return f(q.length > n ? q.shift() : q[0]); }; }
export function lap(world, id, skill, laps = 1, limit = 300) {
  const c = world.circuit, v = new Vehicle(CAR_SPECS[id], null, world); v.reset(c.grid[0]); const d = new Driver(v, c, skill, 3), r = new Race(c, laps); let t = 0, drift = 0, hits = 0, spin = 0, air = 0;
  for (; t < limit; t += dt) { v.step(dt, d.think(dt, [])); for (const e of v.events) { if (e.type === 'hit') hits++; if (e.type === 'land') air++; } v.events.length = 0; if (v.speed > 6 && Math.abs(v.slip) > .26) drift += dt; if (v.speed > 8 && Math.abs(v.slip) > 1.5) spin++; if (r.update('a', v.x, v.z, t * 1000).finished) break; }
  return { done: r.get('a').finished, t, drift: drift / t, hits, spin, air, wrong: r.get('a').wrongWay };
}
export function loadCity(dir = '../public/assets/city/', name = 'city.json') {
  try { const u = new URL(dir, import.meta.url), j = JSON.parse(fs.readFileSync(new URL(name, u))), rd = f => { const b = fs.readFileSync(new URL(f, u)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); }; return new World(j, new Float32Array(rd(j.field.file)), new Uint8Array(rd(j.surface.file)), j.height ? new Float32Array(rd(j.height.file)) : null); } catch { return null; }
}
