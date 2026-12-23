/* Shared building blocks for the AudioWorklet and for Node (tools/score.mjs). Plain script text: the files in this folder that
   say so are concatenated, so no import or export here. `sampleRate` is a global in the worklet and a parameter in Node. */
const SR = sampleRate, TAU = Math.PI * 2;
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { x = x <= a ? 0 : x >= b ? 1 : (x - a) / (b - a); return x * x * (3 - 2 * x); };
const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const mtof = m => 440 * 2 ** ((m - 69) / 12);
const onePole = f => 1 - Math.exp(-TAU * f / SR);
const smooth = s => 1 - Math.exp(-1 / (s * SR));

/* xorshift: seedable, and never Math.random, so that offline renders repeat exactly */
class Rng { constructor(s) { this.s = s | 0 || 1; } n() { let s = this.s; s ^= s << 13; s ^= s >>> 17; s ^= s << 5; this.s = s; return s / 2147483648; } u() { return this.n() * .5 + .5; } pick(a) { return a[Math.min(a.length - 1, Math.floor(this.u() * a.length))]; } }

/* RBJ band-pass (0 dB peak) with cheap retuning */
class BP {
  constructor(f, q) { this.x1 = this.x2 = this.y1 = this.y2 = 0; this.set(f, q); }
  set(f, q) { const w = TAU * clamp(f, 20, SR * .45) / SR, a = Math.sin(w) / (2 * q), n = 1 / (1 + a); this.b = a * n; this.a1 = -2 * Math.cos(w) * n; this.a2 = (1 - a) * n; }
  p(x) { const y = this.b * (x - this.x2) - this.a1 * this.y1 - this.a2 * this.y2; this.x2 = this.x1; this.x1 = x; this.y2 = this.y1; this.y1 = y + 1e-20; return y; }
}

/* State-variable filter (Simper). lp/bp/hp are left in the fields after p() */
class SVF {
  constructor(f = 1000, q = .7) { this.a = this.b = 0; this.lp = this.bp = this.hp = 0; this.set(f, q); }
  set(f, q) { const g = Math.tan(Math.PI * clamp(f, 15, SR * .46) / SR), k = 1 / q; this.k = k; this.g1 = 1 / (1 + g * (g + k)); this.g2 = g * this.g1; this.g3 = g * this.g2; }
  p(x) { const v3 = x - this.b, v1 = this.g1 * this.a + this.g2 * v3, v2 = this.b + this.g2 * this.a + this.g3 * v3; this.a = 2 * v1 - this.a + 1e-20; this.b = 2 * v2 - this.b; this.lp = v2; this.bp = v1; this.hp = x - this.k * v1 - v2; return v2; }
}

/* Exhaust primary/secondary as a delay line with an inverting, low-passed open-end reflection */
class Pipe {
  constructor(ms, refl, damp) { this.b = new Float32Array(4096); this.i = 0; this.d = clamp(ms * SR / 1000, 4, 4000); this.r = refl; this.k = damp; this.l = 0; }
  p(x) {
    const rp = this.i - this.d + 4096, i0 = Math.floor(rp), f = rp - i0;
    const y0 = this.b[i0 & 4095] * (1 - f) + this.b[(i0 + 1) & 4095] * f;
    this.l += (y0 - this.l) * this.k;
    const y = x + this.l * this.r + 1e-20; this.b[this.i] = y; this.i = (this.i + 1) & 4095; return y;
  }
}

/* Places. taps: [seconds, gain, pan]; decay: RT60; damp: 0 bright .. 1 dark; pre: seconds before the tail; echo: [seconds, gain] a far wall that answers */
const SPACES = {
  city:   { taps: [[.031, .50, -.6], [.047, .42, .7], [.083, .34, -.3], [.121, .25, .5], [.19, .20, -.8], [.27, .13, .8]], decay: 2.1, damp: .45, pre: .02, size: 1, wet: 1 },
  tunnel: { taps: [[.009, .7, -.8], [.014, .65, .8], [.023, .55, -.4], [.037, .5, .4], [.055, .42, 0]], decay: 3.6, damp: .28, pre: .004, size: .8, wet: 2.2 },
  coast:  { taps: [[.055, .30, .9], [.13, .12, .8]], decay: .7, damp: .6, pre: .03, size: .8, wet: .5, echo: [.62, .10] },
  forest: { taps: [[.022, .20, -.8], [.036, .22, .5], [.051, .20, -.2], [.068, .19, .9], [.092, .16, -.6], [.118, .13, .3], [.15, .10, -.9]], decay: 1.25, damp: .72, pre: .03, size: 1.2, wet: .75 },
  mountain: { taps: [[.04, .2, -.7], [.09, .16, .6]], decay: 1.5, damp: .6, pre: .06, size: 1.4, wet: .7, echo: [.84, .20] },
  snow:   { taps: [[.05, .10, .6]], decay: .55, damp: .88, pre: .02, size: .9, wet: .35, echo: [1.1, .05] },
  desert: { taps: [[.07, .10, -.6]], decay: .6, damp: .5, pre: .05, size: 1.2, wet: .4, echo: [.95, .17] },
  hall:   { taps: [], decay: 2.9, damp: .42, pre: .025, size: 1.15, wet: 1 },
  garage: { taps: [[.007, .5, -.6], [.011, .5, .6], [.019, .38, .2]], decay: .9, damp: .4, pre: .005, size: .55, wet: 1.2 },
};
/* Eight-line feedback delay network, slowly modulated so the tail never rings on a note */
class Space {
  constructor(name = 'hall') {
    this.L = 0; this.R = 0; this.pb = new Float32Array(131072); this.pi = 0; this.base = [1129, 1367, 1601, 1889, 2137, 2381, 2689, 3001];
    this.b = this.base.map(() => new Float32Array(8192)); this.i = 0; this.s = new Float64Array(8); this.o = new Float64Array(8); this.d = new Float64Array(8); this.g = new Float64Array(8); this.ph = 0; this.hx = this.hy = 0; this.lx = 0; this.on = 1; this.next = null; this.apply(SPACES[name] || SPACES.hall);
  }
  /* crossfades through silence, so that retuned delay lines are never heard jumping */
  set(v) { this.next = typeof v === 'string' ? SPACES[v] || SPACES.city : v; }
  apply(p) { this.p = p; this.k = clamp(1 - p.damp * .92, .05, 1); this.pre = Math.floor(p.pre * SR); this.t = p.taps.map(([t, a, n]) => [Math.floor(t * SR), a * Math.cos((n + 1) * .785), a * Math.sin((n + 1) * .785)]); this.e = p.echo ? [Math.floor(p.echo[0] * SR), p.echo[1]] : null; this.base.forEach((n, i) => { this.d[i] = n * p.size * SR / 48000; this.g[i] = 10 ** (-3 * this.d[i] / SR / p.decay); }); this.wet = p.wet * .30 * Math.min(1.4, Math.sqrt(1.6 / p.decay)); }
  p1(x) { // mono in, this.L/this.R out
    if (this.next) { this.on -= .0004; if (this.on <= 0) { this.on = 0; this.apply(this.next); this.next = null; for (const b of this.b) b.fill(0); } } else if (this.on < 1) this.on = Math.min(1, this.on + .0006);
    const h = x - this.hx + .985 * this.hy; this.hx = x; this.hy = h; const pb = this.pb, pi = this.pi; pb[pi] = h; let L = 0, R = 0;
    for (let k = 0; k < this.t.length; k++) { const t = this.t[k], y = pb[(pi - t[0]) & 131071]; L += y * t[1]; R += y * t[2]; }
    let inp = pb[(pi - this.pre) & 131071] + (L + R) * .25; if (this.e) { this.lx += (pb[(pi - this.e[0]) & 131071] - this.lx) * .22; inp += this.lx * this.e[1] * 2.5; L += this.lx * this.e[1]; R += this.lx * this.e[1] * .8; }
    this.pi = (pi + 1) & 131071; const o = this.o, s = this.s, i = this.i; this.ph += .7 / SR; if (this.ph > 1) this.ph -= 1; const m = 6 * (Math.abs(this.ph - .5) * 4 - 1);
    let sum = 0; for (let k = 0; k < 8; k++) { const rp = i - this.d[k] - (k & 1 ? m : -m) + 16384, a = Math.floor(rp), f = rp - a, b = this.b[k], y = b[a & 8191] * (1 - f) + b[(a + 1) & 8191] * f; s[k] += (y - s[k]) * this.k; o[k] = s[k] * this.g[k]; sum += o[k]; }
    sum *= .25; for (let k = 0; k < 8; k++) this.b[k][i & 8191] = o[k] - sum + (k & 1 ? -inp : inp) * .5 + 1e-20; // Householder
    this.i = (i + 1) & 8191; const w = this.wet * this.on * 1.6; this.L = (o[0] - o[2] + o[4] - o[6]) * w + L * this.on * .55 * Math.min(1.3, this.p.wet); this.R = (o[1] - o[3] + o[5] - o[7]) * w + R * this.on * .55 * Math.min(1.3, this.p.wet);
  }
}

/* Look-ahead peak limiter for finished files and the trailer (the game uses a compressor node instead) */
class Limiter {
  constructor(ceil = .89, look = .004) { this.c = ceil; this.n = Math.max(1, Math.floor(look * SR)); this.b = [new Float32Array(this.n), new Float32Array(this.n)]; this.q = new Float32Array(this.n).fill(1); this.i = 0; this.g = 1; this.rel = smooth(.12); }
  run(L, R) { for (let i = 0; i < L.length; i++) { const pk = Math.max(Math.abs(L[i]), Math.abs(R[i])), want = pk > this.c ? this.c / pk : 1; this.q[this.i] = want; let m = 1; for (let k = 0; k < this.n; k++) if (this.q[k] < m) m = this.q[k]; this.g = m < this.g ? Math.max(m, this.g - (1 - m + .02) / this.n * 1.6) : this.g + (m - this.g) * this.rel; const l = this.b[0][this.i], r = this.b[1][this.i]; this.b[0][this.i] = L[i]; this.b[1][this.i] = R[i]; const g = Math.min(this.g, this.c / Math.max(this.c, Math.abs(l), Math.abs(r))); L[i] = l * g; R[i] = r * g; this.i = (this.i + 1) % this.n; } }
}
