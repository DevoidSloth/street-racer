// AI driver. Plans a racing line and speed profile once per circuit, then steers the same Vehicle inputs a player has.
import { resample } from './world.js';
const G = 9.81, clamp = (x, a, b) => x < a ? a : x > b ? b : x, wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const plans = new WeakMap();

/** Shared per circuit: relaxed line, curvature (+ = right), tangent heading. */
function plan(circuit) {
  let p = plans.get(circuit); if (p) return p;
  const src = circuit.points, C = resample(src, 4), n = C.length, m = src.length, nx = [], nz = [], off = new Float64Array(n), lim = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const a = C[(i + n - 1) % n], b = C[(i + 1) % n], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; nx.push(-(b[1] - a[1]) / l); nz.push((b[0] - a[0]) / l); // right-hand normal
    const w = circuit.width ? circuit.width[Math.round(i * m / n) % m] : 14; lim[i] = Math.max(0, w / 2 - 2.6);
  }
  const X = i => C[i][0] + nx[i] * off[i], Z = i => C[i][1] + nz[i] * off[i];
  for (let it = 0; it < 260; it++) for (let i = 0; i < n; i++) {                         // elastic band: cuts corners inside the road
    const a = (i + n - 3) % n, b = (i + 3) % n, mx = (X(a) + X(b)) / 2 - C[i][0], mz = (Z(a) + Z(b)) / 2 - C[i][1]; off[i] = clamp(off[i] + .5 * (mx * nx[i] + mz * nz[i] - off[i]), -lim[i], lim[i]);
  }
  const L = C.map((_, i) => [X(i), Z(i)]), k0 = new Float64Array(n), k = new Float64Array(n), h = new Float64Array(n), ds = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const a = L[(i + n - 2) % n], b = L[i], c = L[(i + 2) % n], x1 = b[0] - a[0], z1 = b[1] - a[1], x2 = c[0] - b[0], z2 = c[1] - b[1];
    k0[i] = 2 * (x1 * z2 - z1 * x2) / (Math.hypot(x1, z1) * Math.hypot(x2, z2) * Math.hypot(x1 + x2, z1 + z2) || 1); // + = towards +right
    const d = L[(i + 1) % n]; h[i] = Math.atan2(-(d[1] - b[1]), d[0] - b[0]); ds[i] = Math.hypot(d[0] - b[0], d[1] - b[1]);
  }
  for (let i = 0; i < n; i++) k[i] = (k0[(i + n - 1) % n] + 2 * k0[i] + k0[(i + 1) % n]) / 4;
  // corners worth drifting: tight, and turning through a real angle
  const corner = new Int8Array(n);
  for (let i = 0; i < n; i++) {
    if (Math.abs(k[i]) < 1 / 48) continue; const sg = Math.sign(k[i]); let turn = 0, a = i, b = i;
    for (let q = 0; q < 40 && k[(a + n) % n] * sg > 1 / 110; q++) { turn += Math.abs(k[(a + n) % n]) * ds[(a + n) % n]; a--; } for (let q = 0; q < 40 && k[(b + 1) % n] * sg > 1 / 110; q++) { b++; turn += Math.abs(k[b % n]) * ds[b % n]; }
    if (turn > .75) corner[i] = sg;
  }
  p = { L, n, k, h, ds, corner, lim, off, nx, nz }; plans.set(circuit, p); return p;
}

export class Driver {
  constructor(vehicle, circuit, skill = .7, seed = 1) {
    this.v = vehicle; this.c = circuit; this.skill = clamp(skill, 0, 1); let s = (seed * 2654435761) >>> 0 || 1;
    this.rnd = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
    this.p = plan(circuit); this.lane = (this.rnd() * 2 - 1) * (1.6 - this.skill); this.bold = .96 + this.rnd() * .08; this.input = { throttle: 0, brake: 0, steer: 0, handbrake: false, nitro: false, auto: true, analog: true };
    this._speeds(); this.reset();
  }
  _speeds() {
    const { n, k, ds, corner } = this.p, S = this.v.spec, V = this.vmax = new Float64Array(n), g = Math.min(S.gripF, 1.27) * G, top = S.top / 3.6 * 1.05, w = this.v.world, L = this.p.L;
    const mu = this.mu = new Float64Array(n), H = new Float64Array(n), C = new Float64Array(n); for (let i = 0; i < n; i++) { mu[i] = w ? w.mu[w.surface(L[i][0], L[i][1])] : 1; H[i] = w ? w.height(L[i][0], L[i][1]) : 0; }
    this.willDrift = this.skill >= .4;
    for (let i = 0; i < n; i++) {
      // crests take load off the tyres, a road tilted away from the corner takes grip: both lower the limit
      const a = (i + n - 3) % n, b = (i + 3) % n, l = ds[i] * 3, crest = C[i] = Math.max(0, (2 * H[i] - H[a] - H[b]) / (l * l)), sg = Math.sign(k[i]), P = this.p;
      const camber = w && w.hgt ? sg * (w.height(L[i][0] + P.nx[i] * 2, L[i][1] + P.nz[i] * 2) - w.height(L[i][0] - P.nx[i] * 2, L[i][1] - P.nz[i] * 2)) / 4 : 0;   // + = falls away to the outside
      const f = Math.max(.12, mu[i] * (g / G) * (corner[i] && this.willDrift ? .78 + .06 * this.skill : .62 + .22 * this.skill) - camber);
      V[i] = Math.min(top, Math.sqrt(f * G / Math.max(Math.abs(k[i]) + f * crest * 1.25, 1e-4)) * this.bold);
    }
    const dec = 5 + 3 * this.skill; for (let q = 2 * n - 1; q >= 0; q--) { const i = q % n, j = (i + 1) % n; V[i] = Math.min(V[i], Math.sqrt(V[j] * V[j] + 2 * Math.max(.6, dec * mu[i] * Math.max(.1, 1 - V[j] * V[j] * C[i] / G) + G * (H[j] - H[i]) / ds[i]) * ds[i])); }
  }
  reset() { this.i = -1; this.hb = 0; this.hbCd = 0; this.stuck = 0; this.rev = 0; this.revS = 0; this.fails = 0; this.t = 0; this.side = 0; this.clean = 0; }
  _near() {
    const { L, n } = this.p, v = this.v, full = this.i < 0; let b = 1e18, bi = 0;
    for (let q = full ? 0 : this.i - 6; q < (full ? n : this.i + 14); q++) { const i = (q + n) % n, d = (L[i][0] - v.x) ** 2 + (L[i][1] - v.z) ** 2; if (d < b) { b = d; bi = i; } }
    if (!full && b > 900) { this.i = -1; return this._near(); }
    this.off = Math.sqrt(b); return this.i = bi;
  }
  think(dt, others = []) {
    const v = this.v, P = this.p, { L, n, k, corner } = P, o = this.input, i = this._near(), spd = v.speed, S = v.spec; this.t += dt;
    o.handbrake = false; o.nitro = false; o.brake = 0; o.shiftUp = o.shiftDown = false;
    // --- aim point
    const Ld = clamp((5 + spd * (.42 - .06 * this.skill)) * (1 + .3 * v.drift), 7, 36), at = m => (i + Math.round(m / 4)) % n, j = at(Ld), jn = (j + 1) % n;
    let lat = this.lane * clamp(1 - Math.abs(k[j]) * 30, 0, 1), slow = 1, block = 0; const fx = Math.cos(v.h), fz = -Math.sin(v.h), dx = spd > 3 ? v.vx / spd : fx, dz = spd > 3 ? v.vz / spd : fz;
    // --- traffic: pass on the roomier side, lift if closing in fast right behind
    for (const e of others) {
      if (e === v) continue; const ex = e.x - v.x, ez = e.z - v.z, al = ex * dx + ez * dz, sd = -ex * dz + ez * dx, close = spd - ((e.vx || 0) * dx + (e.vz || 0) * dz);
      if (al < -3.5 || al > 6 + Math.max(close, 0) * 1.4 + spd * .15 || Math.abs(sd) > 2.8) continue;
      if (al > 2 && Math.abs(al) > block) { const room = P.off[j] > 0 ? -1 : 1; if (!this.side || Math.abs(sd) > .9) this.side = Math.abs(sd) > .5 ? -Math.sign(sd) : room; block = al; }
      if (al > 2) { lat += this.side * (2.9 - Math.abs(sd)); if (close > 1.5 && al < 5.2 + close * .55 && Math.abs(sd) < 1.8) slow = Math.min(slow, .7); }
      else lat -= Math.sign(sd || 1) * (2.8 - Math.abs(sd)) * .5;
    }
    if (!block) this.side = 0;
    lat = clamp(P.off[j] + lat, -P.lim[j] - .6, P.lim[j] + .6) - P.off[j];
    const tx = L[j][0] + P.nx[j] * lat - v.x, tz = L[j][1] + P.nz[j] * lat - v.z, dist = Math.hypot(tx, tz) || 1;
    const err = Math.atan2(-tx * dz + tz * dx, tx * dx + tz * dz), herr = Math.atan2(-tx * fz + tz * fx, tx * fx + tz * fz);  // + = target to the right of travel / nose
    // --- unstick
    if (this.rev > 0) {
      this.rev -= dt; o.throttle = 0; o.brake = 1; o.steer = this.revS; if (this.rev <= 0 || (Math.abs(herr) < .5 && this.rev < .5)) { this.rev = 0; this.stuck = 0; } return o;
    }
    this.stuck = this.t > 1.5 && spd < 1.6 ? this.stuck + dt : Math.max(0, this.stuck - dt * 2); if (spd > 9) { this.clean += dt; if (this.clean > 3) this.fails = 0; } else this.clean = 0;
    if (this.stuck > .9) {
      this.stuck = 0; if (++this.fails > 4) { this.reset(); v.reset({ x: L[i][0], z: L[i][1], h: P.h[i] }); return o; }
      this.rev = 1.1 + this.rnd() * .5; this.revS = -Math.sign(herr || 1); return this.think(0, others);
    }
    // --- steering
    const kd = 2 * Math.sin(clamp(err, -1.5, 1.5)) / dist, need = kd * spd * spd / G, D = v.drift, mu = this.mu[i], rad = S.lock * .0175 * .68;
    const gripLock = Math.min(rad, Math.atan(v.wb * S.gripF * mu * G / Math.max(spd * spd, 1)) + .125), grip = clamp((Math.atan(kd * v.wb) + kd * spd * spd * .0095) / gripLock * 1.02, -1, 1);
    // while sliding: aim for the angle the corner deserves, and trade steering against the path error
    const q = -v.slip, swing = -v.yawRate - v.pathRate, have = v.pathRate * spd / G, an = Math.abs(need) / mu;
    const qT = an < .15 ? 0 : Math.sign(need) * clamp((.1 + .46 * an) * (.75 + .3 * this.skill) * clamp((an - .1) * 4, 0, 1), 0, .72), slide = clamp((qT - q - swing * .22) * 2.8 + (need - have) * .9 / mu, -1, 1);
    let st = grip + (slide - grip) * clamp(D * 1.4 - .2, 0, 1); if (spd < 4 && Math.abs(herr) > 1.2) st = Math.sign(herr);
    // --- speed
    const jj = at(spd * .12), vt = this.vmax[jj] * slow, dv = vt - spd; let thr, brk = 0;
    if (D > .4) { const short = Math.max(0, (need - have) * Math.sign(need)) / mu; thr = clamp(.55 + dv * .13, .2, 1) * (1 - clamp((short - .1) * 1.4, 0, .7)); if (dv < -3) { thr = .05; brk = clamp(-dv * .07, 0, .7); } }
    else { thr = dv > 0 ? clamp(.35 + dv * .4, 0, 1) : dv > -1 ? .25 : 0; if (dv < -1.2) brk = clamp((-dv - .8) * .28, 0, 1) * (1 - .65 * Math.min(1, Math.abs(st))); if (thr < .15 && Math.abs(st) > .4 && dv > -3) thr = .15; } // no trail-braking spins
    // --- throw it in: handbrake flick just before a tight corner
    this.hbCd -= dt;
    if (this.willDrift && this.hb <= 0 && this.hbCd <= 0 && D < .35 && spd > 10.5 && spd < 45) {
      const a = at(3 + spd * .38), c = corner[a]; if (c && dv > -5 && need * c > .12 * mu && this.off < 6) { this.hb = .24 + .1 * this.skill; this.hbDir = c; this.hbCd = 2.2; }
    }
    if (this.hb > 0) { this.hb -= dt; o.handbrake = true; st = this.hbDir; thr = .4; brk = 0; if (Math.abs(v.slip) > .5) this.hb = 0; }
    // straight ahead and room to run: nitro
    if (this.skill > .5 && dv > 12 && D < .2 && Math.abs(st) < .2 && v.nitro > .35) this.nos = true; if (dv < 6 || v.nitro < .05 || D > .3) this.nos = false; o.nitro = !!this.nos;
    if (this.t < .1) st = 0;
    o.steer = st; o.throttle = thr; o.brake = brk; return o;
  }
}
