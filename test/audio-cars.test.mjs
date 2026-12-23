import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { loadDsp, loadBanks, measure, fft } from '../tools/dsp-node.mjs';
import { renderDrive, renderAmbience } from '../tools/score.mjs';
import { profileFor, layoutOf, LAYOUTS, PROFILES } from '../src/audio/profiles.js';
import { placeOf } from '../src/audio/places.js';
const D = loadDsp(), SR = 48000, ok = (m, what) => { assert.equal(m.bad, 0, what + ' NaN'); assert.equal(m.clipped, 0, what + ' clips'); assert.ok(Math.abs(m.dc) < .003, `${what} DC ${m.dc}`); };
const opt = {};

test('engines: every layout sounds, stays clean, and has its own spectrum; words are understood', opt, () => {
  const sig = {}; for (const k in LAYOUTS) { const samples = []; for (let t = 0; t <= 5; t += .05) samples.push({ time: t, rpm: 1200 + 1300 * t, throttle: t < 4.4 ? 1 : 0, slip: 0, speed: 10 }); const { measure: m } = renderDrive({ sound: k, redline: 8000, map: 'desert', samples, loudness: null }, D); ok(m, k); assert.ok(m.lufs > -26 && m.lufs < -8, `${k} ${m.lufs}`); sig[k] = Object.values(m.bands).slice(1, 9); }
  const ks = Object.keys(sig); let near = [99]; for (let i = 0; i < ks.length; i++) for (let j = i + 1; j < ks.length; j++) { const d = Math.sqrt(sig[ks[i]].reduce((a, v, q) => a + (v - sig[ks[j]][q]) ** 2, 0) / 8); if (d < near[0]) near = [d, ks[i], ks[j]]; } console.log('closest pair of engines', near[1], near[2], near[0].toFixed(1) + ' dB'); assert.ok(near[0] > .5);
  for (const [t, l] of [['Twin-turbo straight-six', 'i6t'], ['High-revving straight-six', 'i6'], ['Twin-rotor turbo', 'rotary'], ['Turbo four', 'i4t'], ['Twin-cam 1.6', 'i4'], ['Flat-six, rear engine', 'f6'], ['Cross-plane V8', 'v8'], ['Flat-plane V8', 'v8f'], ['Supercharged V8', 'v8s'], ['Big-block V8', 'bigblock'], ['V12, mid engine', 'v12'], ['5.2 V10', 'v10'], ['Turbo boxer four', 'f4'], ['Turbo five', 'i5'], ['Twin-turbo V6', 'v6t'], ['Kei screamer', 'screamer'], ['turbo', 'i6t'], ['v8', 'v8'], ['rotary', 'rotary']]) assert.equal(layoutOf(t), l, t);
  assert.equal(profileFor('rota', { engine: 'v8' }), PROFILES.rota); assert.equal(profileFor('new', { engine: 'V10' }), LAYOUTS.v10); assert.ok(profileFor('new'));
});
test('tyres: screech when dry, hiss when wet, crunch in snow', opt, () => {
  const run = o => { const s = []; for (let t = 0; t <= 4; t += .1) s.push({ time: t, rpm: 900, throttle: 0, skid: .8, speed: 22, gain: 1 }); const d = renderDrive({ samples: s, rain: 0, map: 'desert', loudness: null, sound: 'i6', ...o }, D); ok(d.measure, 'tyres'); return d.measure.bands; }, dry = run({ wet: 0 }), wet = run({ wet: 1 }), snow = run({ snow: 1 });
  console.log({ dry, wet, snow }); const peak = b => b[1000] - Math.max(b[500], b[2000]); assert.ok(peak(dry) > 3, 'a squeal is a peak at 1 kHz'); assert.ok(peak(snow) < 1, 'no squeal on snow'); assert.ok(dry[1000] > wet[1000] + 3); assert.ok(wet[8000] > dry[8000] + 4, 'wet hiss');
});
test('recordings: every voice has its bank, the revs heard are the revs asked for, and nothing repeats', opt, () => {
  for (const [k, p] of Object.entries({ ...PROFILES, ...LAYOUTS })) assert.ok(p.bank && existsSync(new URL(`../public/assets/audio/${p.bank}.flac`, import.meta.url)), k + ' has no recording');
  const credits = readFileSync(new URL('../public/assets/audio/CREDITS.md', import.meta.url), 'utf8'); for (const f of readdirSync(new URL('../public/assets/audio', import.meta.url))) if (/\.(flac|mp3)$/.test(f)) assert.ok(credits.includes(f), f + ' is not credited');
  for (const [k, cyl] of [['i4t', 4], ['i6t', 6], ['v8', 8], ['rotary', 4]]) for (const rpm of [3200, 5200]) {
    loadBanks(D, [LAYOUTS[k].bank]); const b = D.ND_BANKS[LAYOUTS[k].bank], C = new D.CycleReader(b.x, b.on, new D.Rng(3)), n = 65536, re = new Float64Array(n), im = new Float64Array(n), y = new Float32Array(n); for (let i = 0; i < n; i++) { y[i] = C.next(rpm / 120 / SR, rpm); re[i] = y[i] * (.5 - .5 * Math.cos(2 * Math.PI * i / n)); } fft(re, im);
    const mag = f => { let m = 0, c = Math.round(f * n / SR); for (let j = c - 2; j <= c + 2; j++) m += re[j] ** 2 + im[j] ** 2; return m; }, half = rpm / 120; let on = 0, off = 0; for (let j = 1; j <= cyl * 2; j++) { on += mag(j * half); off += mag((j + .5) * half); } assert.ok(on > off * 8, `${k} at ${rpm}: harmonics ${(10 * Math.log10(on / off)).toFixed(1)} dB over the gaps`);
    let best = 0; const w = 9600; for (let lag = SR / 2; lag < n - w; lag += 97) { let a = 0, e = 0, q = 0; for (let i = 0; i < w; i += 3) { a += y[i] * y[i + lag]; e += y[i] ** 2; q += y[i + lag] ** 2; } best = Math.max(best, a / Math.sqrt(e * q)); } assert.ok(best < .995, `${k} repeats itself (${best.toFixed(3)})`);
  }
});
