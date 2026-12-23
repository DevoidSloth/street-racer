/* Real engines, one combustion cycle at a time. Plain script text, appended to dsp.js (see there).
   A bank is a few seconds of a real car pulling and lifting, with the sample position of every engine cycle marked. The player
   follows the marks at the speed the simulated crank turns, keeps running forward through the recording while the revs agree,
   and otherwise jumps to another cycle at the same revs, blended over whole cycles so that every cylinder lands on itself. */
const ND_BANKS = {};
function addBank(name, x, meta) {
  const groups = { on: [], off: [] }; meta.segs.forEach((s, q) => { const m = Float64Array.from(s.m, v => v * SR / 48000), n = m.length - 1, r = new Float32Array(n); for (let i = 0; i < n; i++) r[i] = 120 * SR / (m[i + 1] - m[i]); for (const g of s.k === 'idle' ? ['on', 'off'] : [s.k]) groups[g].push({ m, r, n, q, idle: s.k === 'idle' }); });
  if (!groups.off.length) groups.off = groups.on;
  const mk = segs => { const a = []; segs.forEach((s, j) => { for (let i = 0; i < s.n - 2; i++) a.push([Math.log(s.r[i]), j, i]); }); a.sort((p, q) => p[0] - q[0]); return { segs, key: Float32Array.from(a, v => v[0]), seg: Uint8Array.from(a, v => v[1]), cyc: Uint16Array.from(a, v => v[2]) }; };
  let lo = 1e9; for (const g of groups.on) lo = Math.min(lo, ...g.r); ND_BANKS[name] = { x, lo, on: mk(groups.on), off: mk(groups.off) };
}
class CycleReader {
  constructor(x, idx, rng) { this.x = x; this.I = idx; this.r = rng; this.a = null; this.b = null; this.t = 0; this.h = 1; this.last = 0; }
  _lo(v) { const k = this.I.key; let a = 0, b = k.length; while (a < b) { const m = (a + b) >> 1; if (k[m] < v) a = m + 1; else b = m; } return a; }
  _pick(lr, h, cur) {
    const I = this.I, need = 2 * h + 1; let best = null, bs = 1e9; const lo = this._lo(lr - .028), hi = this._lo(lr + .028), n = hi - lo;
    for (let q = 0; q < 14; q++) {
      const i = n > 0 ? lo + Math.floor(this.r.u() * n) % n : Math.min(I.key.length - 1, Math.max(0, lo + Math.round((this.r.u() - .5) * 24))), s = I.segs[I.seg[i]]; let c = I.cyc[i]; if (c + need >= s.n) c = Math.max(0, s.n - need - 1);
      // stay with the same take when it can; avoid the spot just played
      const mid = Math.min(s.n - 1, c + h), sc = Math.abs(Math.log(s.r[mid]) - lr) * 14 + (cur && cur.s !== s ? .5 : 0) + (cur && cur.s === s && Math.abs(cur.c - c) < 2 * h + 2 ? .8 : 0) + this.r.u() * .35; if (sc < bs) { bs = sc; best = { s, c }; }
    }
    return best;
  }
  read(g, u) { // u: cycles since the grain began
    const s = g.s, k = Math.floor(u), c = Math.min(s.n - 1, g.c + k), m = s.m, p = m[c] + (u - k) * (m[c + 1] - m[c]), x = this.x, i = p | 0, f = p - i, y0 = x[i - 1] || 0, y1 = x[i] || 0, y2 = x[i + 1] || 0, y3 = x[i + 2] || 0;
    return y1 + .5 * f * (y2 - y0 + f * (2 * y0 - 5 * y1 + 4 * y2 - y3 + f * (3 * (y1 - y2) + y3 - y0)));
  }
  next(dph, rpm) { if (!(rpm > 60)) rpm = 900; if (!(dph >= 0)) dph = 0;
    if (!this.b) { this.h = 1; this.b = this._pick(Math.log(rpm), 1, null); this.b.u = 0; this.t = 1; }
    if (this.t >= this.h) {
      const over = this.t - this.h, lr = Math.log(rpm), h = Math.max(1, Math.round(rpm / 120 * .034)), old = this.b, s = old.s, c = old.c + Math.round(old.u - over); this.a = old; this.h = h;
      const go = c + 2 * h + 1 < s.n && Math.abs(Math.log(s.r[c + h]) - lr) < .05 && this.r.u() > .02; const nb = go ? { s, c } : this._pick(lr, h, { s, c }); nb.u = over; nb.same = go; this.b = nb; this.t = over;
    }
    const f = this.t / this.h, w = f * f * (3 - 2 * f); let y;
    if (this.b.same || !this.a) y = this.read(this.b, this.b.u); else y = this.read(this.b, this.b.u) * w + this.read(this.a, this.a.u) * (1 - w);
    this.b.u += dph; if (this.a) this.a.u += dph; this.t += dph; return y;
  }
}
/* Recorded noises (tyres, scrapes, exhaust cracks) as clouds of short overlapping pieces from random places, so nothing ever loops. */
const ND_FX = { x: null, s: null }; function addFx(x, s) { ND_FX.x = x; ND_FX.s = {}; for (const k in s) ND_FX.s[k] = s[k].map(([o, n]) => [Math.round(o * SR / 48000), Math.floor(n * SR / 48000)]); }
class Cloud {
  constructor(name, rng, ms = 220, n = 2) { this.name = name; this.r = rng; this.len = Math.round(ms * SR / 1000 / n) * n; this.g = Array.from({ length: n }, (_, i) => ({ p: 0, i: -i * this.len / n, l: 0, rate: 1, a: 0, end: 0 })); this.n = n; this.k = 1.23 * Math.sqrt(2 / n); }
  p(rate = 1, spread = .06) {
    const X = ND_FX.x; if (!X) return 0; let y = 0;
    for (const g of this.g) {
      if (g.i < 0) { g.i++; continue; }
      if (g.i === 0 || g.i >= g.l) { const L = ND_FX.s[this.name]; let t = 0; for (const s of L) t += s[1]; t *= this.r.u(); let s = L[0]; for (const q of L) { if (t < q[1]) { s = q; break; } t -= q[1]; } g.l = this.len; g.rate = 1 + this.r.n() * spread; const room = s[1] - g.l * g.rate * 1.5 - 4; g.p = s[0] + 2 + Math.max(0, room) * this.r.u(); g.e = s[0] + s[1] - 2; g.i = 1; g.w = Math.PI / g.l; }
      const i = g.p | 0, f = g.p - i, w = Math.sin(g.w * g.i); if (g.p < g.e) y += (X[i] + (X[i + 1] - X[i]) * f) * w; g.p += rate * g.rate; g.i++;
    }
    return y * this.k;
  }
}
/* Recorded air: long pieces from random places in a take, each blended into the next over three seconds. */
const ND_BEDS = {};
class Bed {
  constructor(r) { this.r = r; this.n = null; this.g = 0; this.t = 0; this.p = []; this.L = this.R = 0; }
  set(n) { this.want = n; }
  step(lv) {
    if (this.want !== this.n) { this.g -= 1 / SR; if (this.g <= 0 || !this.p.length) { this.g = 0; this.n = this.want; this.p = []; } } else if (this.g < 1) this.g = Math.min(1, this.g + .7 / SR);
    const B = ND_BEDS[this.n]; this.L = this.R = 0; if (!B || lv < .001) return; const N = B[0].length, X = 3 * SR, P = this.p;
    if (!P.length || P[P.length - 1].i > P[P.length - 1].n - X) { const n = Math.min(N - 8, Math.floor(SR * (15 + 9 * this.r.u()))); P.push({ o: Math.floor((N - n - 4) * this.r.u()), i: 0, n, a: P.length ? 0 : 1 }); }
    let l = 0, q = 0; for (let j = 0; j < P.length; j++) { const c = P[j], u = c.a ? 1 : c.i < X ? c.i / X : 1, v = c.i > c.n - X ? (c.n - c.i) / X : 1, w = Math.sqrt(Math.max(0, u * v)); l += B[0][c.o + c.i] * w; q += B[1][c.o + c.i] * w; c.i++; } if (P[0].i >= P[0].n) P.shift();
    const g = this.g * lv; this.L = l * g; this.R = q * g;
  }
}
class BankProc extends AudioWorkletProcessor { constructor() { super(); this.port.onmessage = e => { const m = e.data; m.bed ? (ND_BEDS[m.name] = m.bed) : m.fx ? addFx(m.x, m.fx) : addBank(m.name, m.x, m.meta); this.port.postMessage(m.name); }; } process() { return true; } }
registerProcessor('nd-bank', BankProc);
