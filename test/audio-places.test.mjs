import test from 'node:test';
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { loadDsp, measure, fft } from '../tools/dsp-node.mjs';
import { renderDrive, renderAmbience } from '../tools/score.mjs';
import { profileFor, layoutOf, LAYOUTS, PROFILES } from '../src/audio/profiles.js';
import { placeOf } from '../src/audio/places.js';
const D = loadDsp(), SR = 48000, ok = (m, what) => { assert.equal(m.bad, 0, what + ' NaN'); assert.equal(m.clipped, 0, what + ' clips'); assert.ok(Math.abs(m.dc) < .003, `${what} DC ${m.dc}`); };
const opt = {};

test('ambiences', opt, () => { const lv = {}; for (const n in D.AMBIENCES) for (const w of ['day', 'night', 'rain']) { const m = measure(...renderAmbience(n, w, 20, D)); ok(m, n + w); lv[n + ' ' + w] = m.lufs; assert.ok(m.lufs > -52 && m.lufs < -17, `${n} ${w} ${m.lufs}`); } console.log(lv); });
test('spaces decay as written and never run away', opt, () => {
  for (const n in D.SPACES) { const v = new D.Space(n); v.p1(1); const e = []; for (let s = 0; s < 8; s++) { let a = 0; for (let i = 0; i < SR; i++) { v.p1(0); a += v.L ** 2 + v.R ** 2; } e.push(a); } assert.ok(e[7] < e[0] * 1e-3, `${n} ${e}`); assert.ok(e[0] > 1e-6 && e[0] < 4); }
});

test('places are recognised', () => {
  for (const [id, env, meta, place] of [['shinko', { rain: .75 }, { name: 'Shinko', place: 'Rain-soaked megacity, 2 a.m.' }, 'city'], ['costa', { sun: { intensity: 4 } }, { place: 'Cliff road above the sea' }, 'coast'], ['yukimi', { snow: .8 }, {}, 'snow'], ['x', { sun: { intensity: 3 } }, { place: 'Cedar forest at dawn' }, 'forest'], ['y', {}, {}, 'city'], ['z', { sound: { place: 'desert', theme: 'snow', key: 4 } }, {}, 'desert']]) assert.equal(placeOf(id, env, meta).place, place, id);
});

test('the soundtrack hook is written so that Vite sees it', () => {
  const src = readFileSync(new URL('../src/audio.js', import.meta.url), 'utf8'); assert.ok(/import\.meta\.glob\('\.\/audio\/score\.js'\)/.test(src), 'an optional call is left alone by Vite and the game stays without music');
});
