#!/usr/bin/env node
/* Offline sound effects, no browser and no music: the same code and recordings the game plays. Needs ffmpeg. All output is 48 kHz 24-bit stereo WAV.
   node tools/score.mjs engine telemetry.json out.wav  engine, tyres, wind and place from a drive
   node tools/score.mjs ambience coast day 40 out.wav  the air of a place: day | night | rain

   telemetry.json  an array, or {"car": "seiryu", "map": "city|coast|forest|mountain|snow|desert|garage", "redline": 8200, "wet": 0..1, "snow": 0..1, "samples": [...]}
     sample {time s, rpm, throttle 0..1, slip (rad, or skid 0..1), speed m/s, load?, boost?, gear?, gain?, pan? -1..1, dist? m, doppler?, scrape? 0..1, events? ["shift","backfire","hit","land","nitro"]}
     Any rate; values in between are interpolated. A change of gear makes a shift by itself. */
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { loadDsp, loadBanks, wav, measure } from './dsp-node.mjs';
import { profileFor } from '../src/audio/profiles.js';
import { makeShots, cutShots, impact } from '../src/audio/shots.js';
const SR = 48000, N = 128;

/** Bring a render to a loudness, then under a true-ish peak ceiling. Changes L and R in place. */
export function master(D, L, R, lufs = -14, ceil = .84) { const m = measure(L, R), g = 10 ** ((lufs - m.lufs) / 20); for (let i = 0; i < L.length; i++) { L[i] *= g; R[i] *= g; } new D.Limiter(ceil).run(L, R); return measure(L, R); }
const blocks = (len, fn) => { const n = Math.ceil(len * SR / N) * N, L = new Float32Array(n), R = new Float32Array(n); for (let i = 0; i < n; i += N) fn(L.subarray(i, i + N), R.subarray(i, i + N), i / SR); return [L, R]; };

export function renderDrive(o, D = loadDsp(SR)) {
  if (Array.isArray(o)) o = { samples: o }; const S = o.samples, prof = profileFor(o.car, o), red = o.redline || 8000, place = D.AMBIENCES[o.map] ? o.map : 'city', wet = o.wet ?? (place === 'city' ? .8 : 0), snow = o.snow ?? (place === 'snow' ? 1 : 0), t0 = S[0].time, end = S.at(-1).time - t0 + (o.tail ?? .6);
  loadBanks(D, [prof.bank], [place, ...(o.rain ?? wet * .8) > .05 ? ['rain'] : []]); const E = new D.reg['nd-engine']({ processorOptions: { profile: prof, seed: 11 } }), Y = new D.reg['nd-tyre']({ processorOptions: { seed: 5 } }), V = new D.Space(place === 'garage' ? 'garage' : D.AMBIENCES[place]?.space || 'city'), A = new D.Ambience(4), wind = new D.BP(400, .5), wr = new D.Rng(9), shots = { ...makeShots(SR), ...cutShots(D.ND_FX.x, D.ND_FX.s, SR) }, live = [], scC = new D.Cloud('scrape', new D.Rng(4), 240); A.set(place, { rain: o.rain ?? wet * .8, night: o.night ?? place === 'city' });
  const eo = [[new Float32Array(N), new Float32Array(N)]], to = [[new Float32Array(N), new Float32Array(N)]], al = new Float32Array(N), ar = new Float32Array(N), az = new Float32Array(N), P = {}; for (const k of ['rpm', 'redline', 'throttle', 'load', 'boost', 'doppler', 'skid', 'speed', 'wet', 'surface', 'snow', 'slip']) P[k] = new Float32Array(1); P.redline[0] = red; P.wet[0] = wet; P.snow[0] = snow; P.surface[0] = 0;
  let i = 0, gear = S[0].gear, boost = 0, lp = [0, 0], g0 = 1, scr = 0; const sb = [new D.BP(1700, 3), new D.BP(3300, 5), new D.BP(720, 2)]; const fire = (n, v) => { if (n === 'hit') { for (const [m, i, g, r, d] of impact(shots, v, () => wr.u())) live.push({ b: shots[m][i], p: -d * SR, v: g, r }); return; } const l = shots[n]; if (l) live.push({ b: l[Math.floor(wr.u() * l.length) % l.length], p: 0, v }); };
  const eg = .8, tg = .42;
  const at = t => { while (i < S.length - 2 && S[i + 1].time - t0 <= t) { i++; const s = S[i]; if (s.gear != null && gear != null && s.gear !== gear && s.gear > 0) { E.port.onmessage({ data: { cut: .07 } }); fire('shift', .34); } if (s.gear != null) gear = s.gear; for (const e of s.events || []) { if (e === 'shift') { E.port.onmessage({ data: { cut: .07 } }); fire('shift', .34); } else if (e === 'backfire') { E.port.onmessage({ data: { pop: .8 } }); fire('backfire', .5); } else fire(e, .8); } } const a = S[i], b = S[Math.min(i + 1, S.length - 1)], d = b.time - a.time, u = d > 0 ? Math.min(1, Math.max(0, (t - (a.time - t0)) / d)) : 0; return k => a[k] == null ? undefined : a[k] + ((b[k] ?? a[k]) - a[k]) * u; };
  const [L, R] = blocks(end, (l, r, t) => {
    const q = at(t), thr = q('throttle') || 0, sp = Math.abs(q('speed') || 0), rpm = q('rpm') || 900; P.rpm[0] = rpm; P.throttle[0] = thr; P.load[0] = q('load') ?? thr; const wantB = thr * Math.min(1, Math.max(0, rpm / red * 1.7 - .35)); boost += (wantB - boost) * (wantB > boost ? .005 : .03); P.boost[0] = q('boost') ?? boost; P.doppler[0] = q('doppler') ?? 1; const slip = Math.abs(q('slip') ?? 0); P.skid[0] = Math.min(1, q('skid') ?? Math.max(0, slip - .10) * 1.9) * Math.min(1, sp / 5); P.speed[0] = sp; P.slip[0] = slip; P.surface[0] = q('surface') ?? 0;
    E.process([], eo, P); Y.process([], to, P); A.level(1 / (1 + sp / 25)); A.render(al, ar, az); const dist = q('dist') ?? 0, g1 = (q('gain') ?? 1) / (1 + dist / 9), pan = q('pan') ?? 0, k = 1 - Math.exp(-2 * Math.PI * Math.max(900, 15000 / (1 + dist / 40)) / SR), wk = Math.min(1.2, sp / 60), near = 1 / (1 + dist / 4), sc = q('scrape') || 0; wind.set(240 + 900 * wk, .5);
    for (let j = 0; j < l.length; j++) { g0 += (g1 - g0) * .002; scr += (sc - scr) * .002; let a = eo[0][0][j] * eg + to[0][0][j] * tg, b = eo[0][1][j] * eg + to[0][1][j] * tg; if (scr > .001) { const y = scC.p(.7 + .25 * Math.min(1.4, sp / 40), .1) * scr * .95; a += y; b += y * .9; } for (let z = live.length - 1; z >= 0; z--) { const s = live[z], c0 = s.b[0], c1 = s.b[1] || c0; if (s.p >= c0.length) { live.splice(z, 1); continue; } const h = s.p | 0; if (h >= 0) { a += c0[h] * s.v; b += c1[h] * s.v; } s.p += s.r || 1; } lp[0] += (a - lp[0]) * k; lp[1] += (b - lp[1]) * k; a = lp[0] * g0; b = lp[1] * g0; V.p1((a + b) * .5 * (.22 + .5 * (1 - near)) + az[j]); const w = wind.p(wr.n()) * .34 * wk * wk * near; l[j] = (a * (1 - pan * .7) + V.L) * .8 + al[j] + w; r[j] = (b * (1 + pan * .7) + V.R) * .8 + ar[j] + w * .9; }
  });
  return { L, R, measure: o.loudness === null ? measure(L, R) : master(D, L, R, o.loudness ?? -16) };
}

export function renderAmbience(name, when = 'day', sec = 40, D = loadDsp(SR)) { loadBanks(D, [], [name, 'rain']); const A = new D.Ambience(), V = new D.Space(D.AMBIENCES[name].space), z = new Float32Array(N); A.set(name, { night: when !== 'day', rain: when === 'rain' ? .75 : 0 }); return blocks(sec, (a, b) => { A.render(a, b, z); for (let i = 0; i < a.length; i++) { V.p1(z[i]); a[i] += V.L; b[i] += V.R; } }); }

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [mode, a, b, c, d] = process.argv.slice(2), show = m => { const { short, ...x } = m; console.log(JSON.stringify(x)); };
  if (mode === 'engine') { const r = renderDrive(JSON.parse(readFileSync(a, 'utf8'))); wav(b, r.L, r.R); show(r.measure); }
  else if (mode === 'ambience') { const [L, R] = renderAmbience(a, b, +c); wav(d, L, R); show(measure(L, R)); }
  else { console.log(readFileSync(new URL(import.meta.url), 'utf8').split('*/')[0].slice(22)); process.exit(1); }
}
