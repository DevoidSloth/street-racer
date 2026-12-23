/* The air of a place: beds of shaped noise and things that happen now and then. Plain script text, appended to dsp.js.
   beds: level of each; ev: [what, mean seconds between, level]; night/day variants are chosen from the map's sun. */
const AMBIENCES = {
  city: { space: 'city', beds: { hum: .9, far: .7 }, day: [['horn', 19, .5], ['train', 47, .8]], night: [['horn', 26, .5], ['train', 55, .8], ['drip', 1.6, .35], ['neon', 6, .3]] },
  coast: { space: 'coast', beds: { sea: 1, wind: .35, far: .15 }, day: [['gull', 7, .6], ['church', 48, .6], ['halyard', 3.2, .3], ['cicada', 13, .35]], night: [['church', 60, .5], ['halyard', 3.5, .3], ['cricket', 4, .5], ['fog', 50, .7]] },
  forest: { space: 'forest', beds: { river: .75, leaves: .7 }, day: [['bird', 1.7, .6], ['cuckoo', 23, .5], ['pecker', 29, .5], ['temple', 58, .8]], night: [['cricket', 2.2, .5], ['owl', 15, .6], ['temple', 60, .8]] },
  mountain: { space: 'mountain', beds: { wind: .9, river: .25, leaves: .3 }, day: [['bird', 5, .4], ['hawk', 21, .5], ['cowbell', 4, .3]], night: [['owl', 20, .5], ['cricket', 6, .3]] },
  snow: { space: 'snow', beds: { hush: 1, wind: .4 }, day: [['church', 40, .7], ['settle', 9, .5]], night: [['church', 46, .7], ['settle', 11, .5], ['chime', 14, .35]] },
  desert: { space: 'desert', beds: { wind: .8, hush: .4 }, day: [['cicada', 5, .5], ['hawk', 18, .6]], night: [['cricket', 2, .5], ['owl', 24, .4]] },
};

/* Struck things: bells, glass, wood */
class Voice { constructor(d) { this.d = Math.max(0, Math.floor(d)); } run(L, R, n) { let i = 0; if (this.d > 0) { if (this.d >= n) { this.d -= n; return true; } i = this.d; this.d = 0; } return this.go(L, R, i, n); } }
const TIMBRES = {
  church: { p: [[.5, .5, 9], [1, 1, 7], [1.19, .75, 5], [1.5, .45, 4], [2, .9, 4.5], [2.53, .35, 2.4], [3.01, .3, 2], [4.17, .22, 1.2], [5.43, .14, .8]], a: .002, hit: .05 },
  glass: { p: [[1, 1, 3.4], [2.01, .35, 2.2], [3.03, .12, 1.2], [5.2, .16, .7], [8.9, .06, .3]], a: .002, hit: .02 },
  celesta: { p: [[1, 1, 1.7], [3.0, .22, .7], [4.05, .3, .5], [9.2, .06, .15]], a: .001, hit: .05 },
  piano: { p: [[1, 1, 5], [2.001, .62, 3.6], [3.004, .36, 2.6], [4.009, .22, 2], [5.017, .14, 1.5], [6.03, .09, 1.1], [7.05, .05, .8], [1.0012, .5, 2.6]], a: .004, hit: .16, dark: 1 },
  rhodes: { p: [[1, 1, 3.2], [2, .16, 1.4], [3, .10, .9], [14.1, .10, .10], [1.0018, .35, 3]], a: .002, hit: .03 },
  vibes: { p: [[1, 1, 3.6], [3.98, .24, 1.0], [9.9, .06, .3]], a: .003, hit: .04 },
};
class Struck extends Voice {
  constructor(d, r, o) {
    super(d); this.o = o = { f: 440, v: .2, pan: 0, k: 'glass', len: 1, dur: 99, vel: .7, ...o }; const T = TIMBRES[o.k], P = T.p.filter(p => p[0] * o.f < SR * .42); this.n = P.length; this.c = new Float64Array(this.n); this.y1 = new Float64Array(this.n); this.y2 = new Float64Array(this.n); let q2 = 0; for (const p of P) q2 += p[1] * p[1]; const nm = 1.1 / Math.sqrt(q2), reg = (300 / Math.max(120, o.f)) ** .45;
    P.forEach((p, i) => { const w = TAU * p[0] * o.f / SR, dec = 10 ** (-3 / (p[2] * o.len * reg * SR)), bright = T.dark ? (.35 + .65 * o.vel) ** (i * .7) : 1; this.c[i] = 2 * Math.cos(w) * dec; this.y2[i] = 0; this.y1[i] = Math.sin(w) * p[1] * bright * nm; this[i] = -dec * dec; });
    this.t = 0; this.a = T.a * SR; this.hit = T.hit * o.v; this.r = r; this.hp = new BP(Math.min(4200, o.f * 5), .8); const a = (o.pan + 1) * .785; this.l = Math.cos(a) * 1.414 * o.v; this.q = Math.sin(a) * 1.414 * o.v; this.end = o.dur * SR; this.g = 1; this.lev = 1;
  }
  go(L, R, i, n) { let pk = 0; const c = this.c, y1 = this.y1, y2 = this.y2; for (; i < n; i++) { let y = 0; for (let j = 0; j < this.n; j++) { const v = c[j] * y1[j] + this[j] * y2[j]; y2[j] = y1[j]; y1[j] = v; y += v; } this.t++; if (this.t < this.a) y *= this.t / this.a; if (this.t < 1400) y += this.hp.p(this.r.n()) * this.hit * 6 * Math.exp(-this.t / 260); if (this.t > this.end) { this.g *= .9994; y *= this.g; } L[i] += y * this.l; R[i] += y * this.q; const a = Math.abs(y); if (a > pk) pk = a; } this.lev = Math.max(pk, this.lev * .93); return this.lev > .0007 && this.g > .001; }
}

/* Breath through bamboo: sine stack, chiff, moving air, a scoop into the note and late vibrato */

/* One animal or object: a pitch path with a few harmonics, through distance */
class Call extends Voice {
  constructor(d, r, o) { super(d); this.o = o = { seg: [], h: [1], g: .2, pan: 0, breath: 0, lp: 9000, am: 0, amd: 0, ...o }; this.i = 0; this.t = 0; this.p = 0; this.r = r; this.k = onePole(o.lp); this.z = 0; this.e = 0; this.b = new BP(o.seg[0][0], 3); const a = (o.pan + 1) * .785; this.l = Math.cos(a) * 1.414 * o.g; this.q = Math.sin(a) * 1.414 * o.g; this.send = o.send ?? .5; }
  go(L, R, i, n, Z) { const o = this.o; for (; i < n; i++) { const s = o.seg[this.i]; if (!s) { this.e -= this.e * .002; if (this.e < .001) return false; L[i] += 0; continue; } const N = s[2] * SR, u = this.t / N; if (++this.t >= N) { this.t = 0; this.i++; } const f = s[0] * (s[1] / s[0]) ** u, a = s[3] * Math.min(1, u * 9, (1 - u) * 7), am = o.am ? 1 - o.amd * (.5 + .5 * Math.sin(TAU * o.am * (this.i * 7 + this.t / SR))) : 1; this.p += f / SR; if (this.p > 1) this.p -= 1; let y = 0; if (a > 0) for (let h = 0; h < o.h.length; h++) y += o.h[h] * Math.sin(TAU * this.p * (h + 1)); if (o.breath) { if ((i & 31) === 0) this.b.set(f, 3); y += this.b.p(this.r.n()) * o.breath; } y *= a * am; this.z += (y - this.z) * this.k; L[i] += this.z * this.l; R[i] += this.z * this.q; Z[i] += this.z * o.g * this.send; } return true; }
  run(L, R, n, Z) { let i = 0; if (this.d > 0) { if (this.d >= n) { this.d -= n; return true; } i = this.d; this.d = 0; } return this.go(L, R, i, n, Z); }
}
/* Wraps a score voice so that it is heard from far off */
class Far { constructor(v, cut, g, pan, send) { this.v = v; this.a = new Float32Array(256); this.b = new Float32Array(256); this.k = onePole(cut); this.z = this.y = 0; this.g = g; this.pan = pan; this.s = send; } run(L, R, n, Z) { this.a.fill(0); this.b.fill(0); const on = this.v.run(this.a, this.b, n), l = this.g * (1 - this.pan * .7), r = this.g * (1 + this.pan * .7); for (let i = 0; i < n; i++) { this.z += (this.a[i] - this.z) * this.k; this.y += (this.z - this.y) * this.k; L[i] += this.y * l; R[i] += this.y * r; Z[i] += this.y * this.g * this.s; } return on; } }

class Ambience {
  constructor(seed = 3) {
    this.r = new Rng(seed); this.v = []; this.ev = []; this.rain = 0; this.rainT = 0; this.g = {}; this.t = {}; for (const k of ['hum', 'far', 'sea', 'wind', 'river', 'leaves', 'hush']) this.g[k] = this.t[k] = 0;
    this.lv = 1; this.lvT = 1; this.bed = new Bed(this.r); this.wet = new Bed(this.r); this.wet.set('rain'); this.real = 0; this.f = Array.from({ length: 16 }, () => new SVF(500, .7)); this.sw = [0, .37, .71].map((p, i) => ({ p, w: 1 / (8.3 + i * 2.1), pan: [-.5, .55, .05][i] })); this.w = [0, 0, 0, 0]; this.a = [0, 0, 0, 0, 0, 0]; this.ph = [0, 0]; this.bub = Array.from({ length: 5 }, () => ({ e: 0, p: 0, f: 600, d: .999 })); this.place = null;
  }
  set(name, o = {}) { const A = this.place = AMBIENCES[name] || AMBIENCES.city; this.bed.set(AMBIENCES[name] ? name : 'city'); this.nm = this.bed.want; for (const k in this.t) this.t[k] = A.beds[k] || 0; this.rainT = o.rain || 0; const l = o.night ? A.night : A.day; this.ev = l.map(([k, m, g]) => ({ k, m, g, at: SR * m * (.2 + .8 * this.r.u()) })); if (o.rain > .3) this.ev = this.ev.filter(e => !['bird', 'cicada', 'cricket', 'gull', 'cuckoo', 'hawk'].includes(e.k)); }
  /* inside a car at speed the world is quieter than the wind */
  level(v) { this.lvT = v; }
  spawn(k, g) {
    const r = this.r, pan = r.n() * .9, u = () => r.u(), C = o => this.v.push(new Call(0, r, { g, pan, ...o })), far = (v, cut, a, s) => this.v.push(new Far(v, cut, g * a, pan * .8, s));
    switch (k) {
      case 'gull': { const n = 2 + Math.floor(u() * 5), f = 900 + u() * 260, seg = []; for (let i = 0; i < n; i++) { const a = (1 - i / n * .5); seg.push([f * .9, f * 1.42, .07, a], [f * 1.42, f * 1.3, .10, a], [f * 1.3, f * .78, .20 + .1 * u(), a * .8], [f, f, .06 + .07 * u(), 0]); } C({ seg, h: [.5, .6, .35, .25, .12], breath: .5, lp: 3600, g: g * .13, send: 1 }); break; }
      case 'bird': { const kind = Math.floor(u() * 4), b = 2600 + u() * 2200, seg = []; if (kind === 0) for (let i = 0, n = 4 + u() * 8; i < n; i++) seg.push([b * (1.25 - .02 * i), b * .92, .045, .8], [b, b, .035, 0]); else if (kind === 1) { const m = [1, 1.26, .94, 1.5, 1.12]; for (let i = 0; i < 4 + u() * 3; i++) { const x = b * .8 * m[Math.floor(u() * 5)]; seg.push([x, x * (.9 + .25 * u()), .09 + .09 * u(), .8], [x, x, .03 + .05 * u(), 0]); } } else if (kind === 2) seg.push([b * .7, b * 1.3, .22, .5], [b, b, .05, 0], [b * 1.3, b * .8, .16, .8], [b, b, .22, 0], [b * .7, b * 1.3, .22, .4], [b * 1.3, b * .8, .16, .7]); else for (let i = 0; i < 2 + u() * 3; i++) seg.push([b * 1.5, b * 1.42, .03, .7], [b, b, .11 + .06 * u(), 0]); C({ seg, h: [1, .12], lp: 7000, g: g * .085 * (.35 + .65 * u()), am: kind === 2 ? 34 : 0, amd: .5, send: .9 }); break; }
      case 'cuckoo': C({ seg: [[660, 640, .17, .9], [600, 600, .13, 0], [520, 508, .26, .9], [500, 500, .9, 0], [660, 640, .17, .8], [600, 600, .13, 0], [520, 508, .26, .8]], h: [1, .08], breath: .2, lp: 1800, g: g * .10, send: 1.2 }); break;
      case 'pecker': { const seg = []; for (let i = 0; i < 16; i++) seg.push([900, 500, .010, (1 - i / 22)], [500, 500, .046 - i * .0006, 0]); C({ seg, h: [1, .5, .3], lp: 2600, g: g * .16, send: 1.3 }); break; }
      case 'owl': C({ seg: [[390, 400, .32, .8], [390, 390, .55, 0], [385, 395, .13, .6], [390, 390, .10, 0], [395, 405, .16, .7], [390, 390, .06, 0], [410, 360, .62, .9]], h: [1, .10], breath: .25, lp: 1100, g: g * .13, send: 1.2 }); break;
      case 'hawk': C({ seg: [[2350, 2900, .12, .7], [2900, 1900, .95 + .3 * u(), .8]], h: [.7, .4, .2], breath: .7, lp: 3800, g: g * .06, am: 27, amd: .3, send: 1.4 }); break;
      case 'cricket': { const f = 4100 + u() * 700, seg = []; for (let i = 0; i < 3 + u() * 6; i++) { for (let j = 0; j < 3; j++) seg.push([f, f * .99, .016, 1], [f, f, .010, 0]); seg.push([f, f, .34, 0]); } C({ seg, h: [1, .1], lp: 9000, g: g * .030, send: .2 }); break; }
      case 'cicada': { const f = 3900 + u() * 900, T = 2.5 + u() * 4; C({ seg: [[f, f, T * .3, .25], [f, f * 1.01, T * .5, .6], [f, f * .97, T * .2, .3]], h: [.5, .15], breath: 2.2, lp: 8000, am: 46, amd: .85, g: g * .045, send: .3 }); break; }
      case 'halyard': { const n = 1 + Math.floor(u() * 3); for (let i = 0; i < n; i++) { const v = new Struck(i * (.16 + .2 * u()) * SR, r, { f: 1500 + u() * 900, v: .10, k: 'glass', len: .22 }); far(v, 5000, .5, .6); } break; }
      case 'church': { const n = 3 + Math.floor(u() * 4), f = [262, 294, 349][Math.floor(u() * 3)]; for (let i = 0; i < n; i++) { far(new Struck(i * 1.55 * SR, r, { f, v: .30, k: 'church' }), 1300, .20, 1.3); if (n > 4) far(new Struck((i * 1.55 + .74) * SR, r, { f: f * .749, v: .24, k: 'church' }), 1300, .20, 1.3); } break; }
      case 'temple': far(new Struck(0, r, { f: 118, v: .55, k: 'church', len: 1.5 }), 600, .42, 1.3); break;
      case 'chime': for (let i = 0; i < 3 + u() * 3; i++) far(new Struck(i * (.18 + .3 * u()) * SR, r, { f: mtof(85 + [0, 3, 5, 7, 10][Math.floor(u() * 5)]), v: .12, k: 'glass' }), 5000, .6, 1.2); break;
      case 'cowbell': for (let i = 0; i < 2 + u() * 3; i++) far(new Struck(i * (.25 + .3 * u()) * SR, r, { f: 520 + u() * 160, v: .16, k: 'celesta', len: .3 }), 2200, .8, .8); break;
      case 'horn': { const f = 330 + u() * 90, T = .16 + u() * .5; C({ seg: u() > .5 ? [[f, f, T, 1]] : [[f, f, .13, 1], [f, f, .1, 0], [f, f, T, 1]], h: [.4, .5, .5, .3, .3, .2], lp: 800, g: g * .10, send: 1.6 }); break; }
      case 'fog': C({ seg: [[92, 88, 2.4, 1]], h: [1, .7, .4, .2], lp: 260, g: g * .22, send: 1.5 }); break;
      case 'drip': { const f = 900 + u() * 1500; C({ seg: [[f, f * 1.8, .018, 1], [f * 1.8, f * 1.9, .03, .3]], h: [1], lp: 6000, g: g * .09, send: 1.2 }); break; }
      case 'neon': C({ seg: [[120, 120, .05, .7], [120, 120, .04, 0], [120, 120, .3 + u() * .4, .5]], h: [.3, .5, .2, .5, .2, .4], breath: .4, lp: 3500, g: g * .05, send: .3 }); break;
      case 'train': this.tr = { t: 0, n: (7 + u() * 4) * SR, g: g * .5, c: 0, s: 0, pan }; break;
      case 'settle': C({ seg: [[240, 90, .5 + .3 * u(), .9]], h: [.05], breath: 2.4, lp: 900, g: g * .11, send: .3 }); break;
    }
  }
  render(L, R, Z) {
    const n = L.length, r = this.r, g = this.g, f = this.f, w = this.w, a = this.a; L.fill(0); R.fill(0); Z.fill(0); if (!this.place) return;
    for (const k in g) g[k] += (this.t[k] - g[k]) * n / SR / 1.2; this.rain += (this.rainT - this.rain) * n / SR / .8; this.lv += (this.lvT - this.lv) * n / SR / .4;
    for (const e of this.ev) if ((e.at -= n) <= 0) { if (ND_BEDS[this.nm] && ['bird', 'gull', 'cuckoo', 'hawk', 'cicada', 'pecker', 'cowbell', 'settle'].includes(e.k)) { e.at = 1e9; continue; } e.at = SR * e.m * (.35 + 1.3 * r.u()); if (this.v.length < 14) this.spawn(e.k, e.g); }
    let j = 0; for (let i = 0; i < this.v.length; i++) if (this.v[i].run(L, R, n, Z)) this.v[j++] = this.v[i]; this.v.length = j;
    for (let i = 0; i < 4; i++) w[i] += (r.n() - w[i]) * [.004, .007, .010, .014][i]; const W = i => clamp(.5 + w[i] * 6, 0, 1);
    const S = this.sw, gu = W(0), gv = W(1); if (g.wind > .001) { f[0].set(260 + 420 * gu, 1.4); f[1].set(330 + 520 * gv, 1.4); } if (g.sea > .001) S.forEach((s, i) => { s.p += s.w * n / SR; if (s.p > 1) { s.p -= 1; s.w = 1 / (7.5 + 4 * r.u()); } const x = s.p, rise = clamp(x / .42, 0, 1) ** 3, fall = x > .42 ? Math.exp(-(x - .42) * 7) : 1; s.e = rise * fall; s.h = x > .42 ? Math.exp(-(x - .42) * 3.4) * .5 : rise * .25; f[2 + i].set(180 + 2100 * s.e, .6); f[5 + i].set(3600, .6); });
    if (g.river > .001) { f[8].set(620, .8); f[9].set(1500, .9); } if (g.leaves > .001) f[10].set(2600 + 1500 * gu, .7); f[11].set(1100, .5); f[12].set(5200, .6);
    const hb = ND_BEDS[this.nm] ? 1 : 0, hr = ND_BEDS.rain ? 1 : 0, sy = 1 - .9 * hb, rs = this.rain; this.rain *= 1 - .75 * hr;
    const T = this.tr; for (let i = 0; i < n; i++) {
      const x = r.n(), y = r.n(); let l = 0, q = 0; a[0] += (x - a[0]) * .018; a[1] += (y - a[1]) * .018; a[2] += (a[0] - a[2]) * .06; a[3] += (a[1] - a[3]) * .06;
      if (g.hum > .001) { this.ph[0] = (this.ph[0] + 100 / SR) % 1; this.ph[1] = (this.ph[1] + 200.3 / SR) % 1; const h = (Math.sin(TAU * this.ph[0]) * .0045 + Math.sin(TAU * this.ph[1]) * .003) * (.6 + .4 * gu); l += h * g.hum; q += h * g.hum; } if (g.far > .001) { const k = (.16 + .10 * gv) * g.far * 2; l += a[2] * k; q += a[3] * k; } if (g.hush > .001) { l += a[0] * .035 * g.hush; q += a[1] * .035 * g.hush; }
      if (g.wind > .001) { f[0].p(x); f[1].p(y); l += f[0].bp * .10 * g.wind * (.2 + gu * gu); q += f[1].bp * .10 * g.wind * (.2 + gv * gv); }
      if (g.sea > .001) { for (let k = 0; k < 3; k++) { const s = S[k], m = f[2 + k].p(k & 1 ? x : y) * s.e * .22; f[5 + k].p(k & 1 ? y : x); const v = (m + f[5 + k].hp * s.h * .020) * g.sea; l += v * (1 - s.pan * .6); q += v * (1 + s.pan * .6); } l += a[2] * .25 * g.sea; q += a[3] * .25 * g.sea; }
      if (g.river > .001) { f[8].p(x); f[9].p(y); l += (f[8].bp * .030 + f[9].bp * .012) * g.river; q += (f[8].bp * .012 + f[9].bp * .024) * g.river; if (r.u() < 60 * g.river / SR) { const b = this.bub[Math.floor(r.u() * 5) % 5]; b.e = .02 + .05 * r.u() ** 2; b.f = 380 + 900 * r.u(); b.d = 1 - 1 / (SR * (.012 + .03 * r.u())); } for (let k = 0; k < 5; k++) { const b = this.bub[k]; if (b.e > 1e-4) { b.e *= b.d; b.f *= 1.00003; b.p = (b.p + b.f / SR) % 1; const v = Math.sin(TAU * b.p) * b.e * g.river; l += v * (k / 5 + .3); q += v * (1.1 - k / 5); } } }
      if (g.leaves > .001) { f[10].p(x); const v = f[10].bp * .030 * g.leaves * (.15 + gu * gu); l += v; q += f[10].hp * .010 * g.leaves * (.15 + gv * gv) + v * .5; }
      l *= sy; q *= sy; if (hb) { this.bed.step(1); l += this.bed.L * .62; q += this.bed.R * .62; } if (hr && rs > .01) { this.wet.step(rs); l += this.wet.L * .8; q += this.wet.R * .8; }
      if (this.rain > .002) { f[11].p(x); f[12].p(y); const s = this.rain; l += (f[11].bp * .060 + f[12].bp * .040) * s; q += (f[11].bp * .040 + f[12].bp * .055) * s; if (r.u() < 420 * s / SR) this.dr = { e: .02 + .22 * r.u() ** 5, p: 0, f: 1100 + 5600 * r.u() ** 2, d: 1 - 1 / (SR * (.0012 + .004 * r.u())), pan: r.u() }; const d = this.dr; if (d && d.e > 1e-4) { d.e *= d.d; d.p = (d.p + d.f / SR) % 1; const v = Math.sin(TAU * d.p) * d.e * s; l += v * d.pan; q += v * (1 - d.pan); } }
      if (T) { const u = T.t++ / T.n, e = Math.sin(Math.PI * u) ** 2 * T.g; T.c += 1.9 / SR; if (T.c > 1) T.c -= 1; const c = T.c, k = Math.exp(-c * 26) + Math.exp(-Math.max(0, c - .17) * 26) * (c > .17 ? 1 : 0); const v = (a[2] * .9 + a[0] * k * .55) * e, p = T.pan * (1 - 2 * u); l += v * (1 - p); q += v * (1 + p); Z[i] += v; if (u >= 1) this.tr = null; }
      L[i] = (L[i] + l) * this.lv; R[i] = (R[i] + q) * this.lv; Z[i] *= this.lv;
    }
    this.rain = rs;
  }
}
class AmbProc extends AudioWorkletProcessor {
  constructor() { super(); this.a = new Ambience(1 + Math.floor(currentTime * 1000) % 9999); this.port.onmessage = e => { const m = e.data; if (m.bed) { ND_BEDS[m.name] = m.bed; return; } if (m.place) this.a.set(m.place, m); if (m.rain !== undefined && !m.place) this.a.rainT = m.rain; if (m.level !== undefined) this.a.level(m.level); }; }
  process(_, outs) { this.a.render(outs[0][0], outs[0][1], outs[1][0]); return true; }
}
registerProcessor('nd-ambience', AmbProc);
