// Runs the game's synthesis code in Node, without a browser: the same source text the AudioWorklet gets.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const read = f => readFileSync(new URL('../src/audio/' + f, import.meta.url), 'utf8');
export const FILES = ['dsp.js', 'cycles.js', 'worklet.js', 'ambience.js'];
export function loadDsp(sr = 48000) {
  const reg = {}; class Base { constructor() { this.port = { onmessage: null, postMessage() {} }; } }
  const src = "const currentTime = 0;\n" + FILES.map(read).join('\n') + '\nreturn { SR, addBank, addFx, ND_FX, Cloud, ND_BEDS, ND_BANKS, CycleReader, Rng, BP, SVF, Space, SPACES, Limiter, Ambience, AMBIENCES };';
  return { ...new Function('sampleRate', 'AudioWorkletProcessor', 'registerProcessor', src)(sr, Base, (n, c) => { reg[n] = c; }), reg };
}
const cache = {}, asset = f => fileURLToPath(new URL('../public/assets/audio/' + f, import.meta.url));
/** Decode an asset with ffmpeg: one Float32Array per channel. */
export function decode(f, ch = 1, sr = 48000) { return cache[f + ch] ??= (() => { const b = execFileSync('ffmpeg', ['-v', 'error', '-i', asset(f), '-f', 'f32le', '-ac', String(ch), '-ar', String(sr), '-'], { maxBuffer: 1 << 30 }), x = new Float32Array(b.buffer, b.byteOffset, b.length >> 2); return Array.from({ length: ch }, (_, c) => { const y = new Float32Array(x.length / ch); for (let i = 0; i < y.length; i++) y[i] = x[i * ch + c]; return y; }); })(); }
/** Give a loadDsp() result the recordings the game would fetch: the effects and the named engine banks. */
export function loadBanks(D, names = [], beds = []) { for (const b of beds) if (!D.ND_BEDS[b] && existsSync(asset(`bed_${b}.mp3`))) D.ND_BEDS[b] = decode(`bed_${b}.mp3`, 2); const J = f => JSON.parse(readFileSync(asset(f))); for (const n of names) if (n && !D.ND_BANKS[n] && existsSync(asset(n + '.flac'))) D.addBank(n, decode(n + '.flac')[0], J(n + '.json')); if (!D.ND_FX.x && existsSync(asset('fx.flac'))) D.addFx(decode('fx.flac')[0], J('fx.json')); return D; }
/** 16-bit (dithered) or 24-bit stereo WAV */
export function wav(path, L, R, sr = 48000, bits = 24) {
  const B = bits / 8, n = L.length, b = Buffer.alloc(44 + n * 2 * B); b.write('RIFF', 0); b.writeUInt32LE(36 + n * 2 * B, 4); b.write('WAVEfmt ', 8); b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(2, 22); b.writeUInt32LE(sr, 24); b.writeUInt32LE(sr * 2 * B, 28); b.writeUInt16LE(2 * B, 32); b.writeUInt16LE(bits, 34); b.write('data', 36); b.writeUInt32LE(n * 2 * B, 40);
  const m = 2 ** (bits - 1) - 1; for (let i = 0, o = 44; i < n; i++) for (const c of [L, R]) { const v = Math.round(Math.max(-1, Math.min(1, c[i])) * m + (bits === 16 ? Math.random() - Math.random() : 0)); b.writeIntLE(Math.max(-m, Math.min(m, v)), o, B); o += B; } writeFileSync(path, b);
}
/** Integrated loudness (BS.1770, gated), interpolated peak, DC, clipped samples, spectrum in octave bands (dB) */
export function measure(L, R, sr = 48000) {
  const kw = x => { const f = (b, a) => { let x1 = 0, x2 = 0, y1 = 0, y2 = 0; return v => { const y = b[0] * v + b[1] * x1 + b[2] * x2 - a[0] * y1 - a[1] * y2; x2 = x1; x1 = v; y2 = y1; y1 = y; return y; }; };
    const A = 10 ** (3.99984 / 40), w = 2 * Math.PI * 1681.97 / sr, al = Math.sin(w) / (2 * .70718), c = Math.cos(w), sA = 2 * Math.sqrt(A) * al, a0 = (A + 1) - (A - 1) * c + sA, s1 = f([A * ((A + 1) + (A - 1) * c + sA) / a0, -2 * A * ((A - 1) + (A + 1) * c) / a0, A * ((A + 1) + (A - 1) * c - sA) / a0], [2 * ((A - 1) - (A + 1) * c) / a0, ((A + 1) - (A - 1) * c - sA) / a0]);
    const w2 = 2 * Math.PI * 38.135 / sr, a2 = Math.sin(w2) / (2 * .50033), c2 = Math.cos(w2), b0 = 1 + a2, s2 = f([1, -2, 1], [-2 * c2 / b0, (1 - a2) / b0]); const y = new Float64Array(x.length); for (let i = 0; i < x.length; i++) y[i] = s2(s1(x[i])); return y; };
  const a = kw(L), b = kw(R), hop = Math.floor(sr * .1), E = []; for (let i = 0; i + hop <= a.length; i += hop) { let e = 0; for (let j = i; j < i + hop; j++) e += a[j] * a[j] + b[j] * b[j]; E.push(e / hop); }
  const mom = []; for (let i = 0; i + 4 <= E.length; i++) mom.push((E[i] + E[i + 1] + E[i + 2] + E[i + 3]) / 4); const db = e => -.691 + 10 * Math.log10(e + 1e-12), mean = l => l.reduce((p, q) => p + q, 0) / (l.length || 1); let g = mom.filter(e => db(e) > -70); const th = db(mean(g)) - 10; g = g.filter(e => db(e) > th);
  let peak = 0, clip = 0, dc = 0, bad = 0, tp = 0; for (const x of [L, R]) for (let i = 0; i < x.length; i++) { const v = Math.abs(x[i]); if (!(v < 1e9)) bad++; if (v > peak) peak = v; if (v >= .999) clip++; dc += x[i]; if (i > 2 && v > .5 && i < x.length - 2) for (const t of [.25, .5, .75]) { const p = x[i - 1], q = x[i], r = x[i + 1], s = x[i + 2], y = q + .5 * t * (r - p + t * (2 * p - 5 * q + 4 * r - s + t * (3 * (q - r) + s - p))); if (Math.abs(y) > tp) tp = Math.abs(y); } }
  const N = 8192, bands = [31, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000], P = new Float64Array(bands.length); let cnt = 0, cN = 0, cD = 0;
  const re = new Float64Array(N), im = new Float64Array(N); for (let o = 0; o + N <= L.length; o += Math.max(N, Math.floor(L.length / 60))) { for (let i = 0; i < N; i++) { re[i] = (L[o + i] + R[o + i]) * .5 * (.5 - .5 * Math.cos(2 * Math.PI * i / N)); im[i] = 0; } fft(re, im); cnt++; for (let k = 1; k < N / 2; k++) { const f = k * sr / N, e = re[k] * re[k] + im[k] * im[k]; cN += f * e; cD += e; const z = Math.round(Math.log2(f / 31.25)); if (z >= 0 && z < P.length) P[z] += e; } }
  let ll = 0, rr = 0, lr = 0; for (let i = 0; i < L.length; i++) { ll += L[i] * L[i]; rr += R[i] * R[i]; lr += L[i] * R[i]; }
  return { lufs: +db(mean(g)).toFixed(1), maxMom: +db(Math.max(...mom)).toFixed(1), peakDb: +(20 * Math.log10(Math.max(peak, tp) + 1e-9)).toFixed(1), clipped: clip, bad, dc: +(dc / L.length / 2).toFixed(5), rmsDb: +(10 * Math.log10((ll + rr) / L.length / 2 + 1e-12)).toFixed(1), centroid: Math.round(cN / (cD || 1)), corr: +(lr / Math.sqrt(ll * rr + 1e-12)).toFixed(2), bands: Object.fromEntries(bands.map((f, i) => [f, +(10 * Math.log10(P[i] / cnt / N / N * 8 + 1e-12)).toFixed(0)])), short: mom.map(e => +db(e).toFixed(1)) };
}
export function fft(re, im) { const n = re.length; for (let i = 1, j = 0; i < n; i++) { let b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) { [re[i], re[j]] = [re[j], re[i]]; [im[i], im[j]] = [im[j], im[i]]; } } for (let len = 2; len <= n; len <<= 1) { const a = -2 * Math.PI / len; for (let k = 0; k < len / 2; k++) { const wr = Math.cos(a * k), wi = Math.sin(a * k); for (let i = k; i < n; i += len) { const j = i + len / 2, xr = re[j] * wr - im[j] * wi, xi = re[j] * wi + im[j] * wr; re[j] = re[i] - xr; im[j] = im[i] - xi; re[i] += xr; im[i] += xi; } } } }
