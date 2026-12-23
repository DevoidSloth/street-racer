// No two people in view alike, and feet that stay where they are put.
import { test } from 'node:test'; import assert from 'node:assert';
import { apart } from '../src/world/people/crowd.js'; import { OUTFITS, WALKS } from '../src/world/people/cast.js'; import { pose, makeBody, plant, Motion } from '../src/world/people/rig.js'; import { unzip } from '../src/world/people/pack.js'; import { readFileSync } from 'node:fs';
import { crowdFor } from './people-kit.mjs';
for (const id of ['shinko', 'amalfa', 'akagane', 'nordhavn']) test(`no copies: ${id}`, async () => {
  const { crowd: C, js } = await crowdFor(id), pts = js.circuit.points, fits = new Set(), faces = new Set(); let worst = 0, twins = 0, most = 0;
  for (let w = 0; w < 24; w++) { const [X, Z] = pts[Math.floor((w+.3)*pts.length/24)]; C.cx = 1e9; C.whole = true; for (let k = 0; k < 20; k++) C.update(1/60, w+k/60, X, Z, [], null, (x, y, z) => Math.hypot(x-X, z-Z) < 90); const P = C.people.filter(p => p.seen); most = Math.max(most, P.length); let n = 0;
    P.forEach((a, i) => { fits.add(a.fit.name); faces.add(a.head.name); for (let j = 0; j < i; j++) { const b = P[j]; if (a.fit === b.fit && apart(a.main, b.main) < .13) { if (a.head === b.head) twins++; if (Math.hypot(a.x-b.x, a.z-b.z) < 8) n++; } } }); worst = Math.max(worst, n); }
  console.log(`${id}: up to ${most} people round the camera, ${fits.size} outfits, ${faces.size} faces, twins ${twins}, nearly the same coat within 8 m: at most ${worst} pairs`); assert.equal(twins, 0); assert.ok(worst <= 1); assert.ok(fits.size >= 8 && faces.size >= 20);
});
test('at least 24 outfits in all', () => assert.ok(Object.keys(OUTFITS).length >= 24));
