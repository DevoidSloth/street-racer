// One-shot sounds, rendered once into plain arrays: used by the game (as AudioBuffers) and by tools/score.mjs.
// makeShots(sampleRate) -> {name: [variant: [channel Float32Array...]]}
export function makeShots(sr) {
  const R = Math.random, S = {}, W = 6.2832, buf = (sec, ch, fn) => Array.from({ length: ch }, (_, i) => { const d = new Float32Array(Math.ceil(sec * sr)); fn(d, i); const n = Math.min(d.length, Math.floor(sr * .01)); for (let j = 0; j < n; j++) d[d.length - 1 - j] *= j / n; return d; });
  // body panel impact: thud, inharmonic sheet metal, debris
  S.hit = [0, 1, 2].map(() => buf(.9, 2, d => {
    const modes = Array.from({ length: 11 }, () => [140 + R() * R() * 3400, 9 + R() * 26, R()]); let lp = 0;
    for (let i = 0; i < d.length; i++) { const t = i / sr, w = R() * 2 - 1; lp += (w - lp) * (.05 + .4 * Math.exp(-t * 40)); let m = 0; for (const [f, q, a] of modes) m += Math.sin(W * f * t) * Math.exp(-t * q) * a * 180 / (f + 180); d[i] = Math.tanh(1.5 * (Math.sin(W * (52 + 70 * Math.exp(-t * 34)) * t) * Math.exp(-t * 13) * .85 + lp * 1.1 * Math.exp(-t * 17) + m * .17)) * .8 * Math.min(1, i / 20); }
    for (let q = 0; q < 26; q++) { const o = Math.floor(sr * (.05 + R() * .55)), f = 2200 + R() * 5200, a = .10 * R() * R(); for (let j = 0; j < 500 && o + j < d.length; j++) d[o + j] += Math.sin(W * f * j / sr) * a * Math.exp(-j / 90); }
  }));
  S.backfire = [0, 1, 2].map(k => buf(.42, 1, d => { let l = 0; const reps = k ? [0, .055 + .03 * R(), .12 + .04 * R()] : [0]; for (const r of reps) { const o = Math.floor(r * sr), a = r ? .4 + R() * .3 : 1; for (let j = 0; o + j < d.length; j++) { const t = j / sr; l += ((R() * 2 - 1) - l) * (.10 + .75 * Math.exp(-t * 130)); d[o + j] += a * Math.tanh(2.6 * (l * Math.exp(-t * 38) + .75 * Math.sin(W * (85 + 150 * Math.exp(-t * 90)) * t) * Math.exp(-t * 30))) * .8 * Math.min(1, j / 8); } } }));
  // dog engagement: lever click, then the box takes the load
  S.shift = [0, 1].map(k => buf(.26, 1, d => { let l = 0, l2 = 0; for (let i = 0; i < d.length; i++) { const t = i / sr, w = R() * 2 - 1; l += (w - l) * .5; l2 += (w - l2) * .06; const u = Math.max(0, t - .038); d[i] = (Math.sin(W * 190 * t) * Math.exp(-t * 85) * .6 + l * .4 * Math.exp(-t * 130) + (t > .038 ? Math.sin(W * (58 + 40 * Math.exp(-u * 60)) * u) * 1.1 * Math.exp(-u * 21) + (Math.sin(W * (300 + 30 * k) * u) * .45 + l * .5) * Math.exp(-u * 95) + l2 * 1.6 * Math.exp(-u * 30) : 0)) * .55 * Math.min(1, i / 20); } }));
  S.curb = [buf(.24, 1, d => { let l = 0; for (let i = 0; i < d.length; i++) { const t = i / sr; l += ((R() * 2 - 1) - l) * .10; const u = t > .075 ? t - .075 : t; d[i] = Math.tanh((Math.sin(W * (62 + 46 * Math.exp(-u * 50)) * u) * Math.exp(-u * 32) + l * 1.4 * Math.exp(-u * 45)) * 1.3) * .75 * Math.min(1, i / 25); } })];
  // four wheels and the springs under them coming down: front axle, rear axle, then everything loose in the cabin
  S.land = [0, 1].map(() => buf(.8, 2, d => { let l = 0, m = 0; const gap = .045 + R() * .03; for (let i = 0; i < d.length; i++) { const t = i / sr, w = R() * 2 - 1; l += (w - l) * .05; m += (w - m) * .35; let y = 0; for (const [o, a] of [[0, 1], [gap, .8]]) if (t >= o) { const u = t - o; y += a * (Math.sin(W * (38 + 48 * Math.exp(-u * 26)) * u) * Math.exp(-u * 11) + l * 2 * Math.exp(-u * 20) + m * .30 * Math.exp(-u * 48)); } y += Math.sin(W * 7 * t) * l * .7 * Math.exp(-t * 5); d[i] = Math.tanh(y * 1.25) * .85 * Math.min(1, i / 30); } for (let q = 0; q < 14; q++) { const o = Math.floor(sr * (.03 + R() * .3)), f = 900 + R() * 2600, a = .07 * R(); for (let j = 0; j < 700 && o + j < d.length; j++) d[o + j] += Math.sin(W * f * j / sr) * a * Math.exp(-j / 120); } }));
  S.nitro = [buf(1.5, 2, d => { let a = 0, b = 0; for (let i = 0; i < d.length; i++) { const t = i / sr, w = R() * 2 - 1; a += (w - a) * (.12 + .5 * Math.min(1, t * 2)); b += (a - b) * .04; d[i] = ((a - b) * .6 * Math.min(1, t * 30) * Math.exp(-t * 2.2) + Math.sin(W * (38 + 26 * Math.exp(-t * 8)) * t) * .6 * Math.exp(-t * 5)) * .8; } })];
  return S;
}
/** The recorded one-shots, cut from the effects bank: x its samples, map {name: [[start, length] at 48 kHz...]}. */
export function cutShots(x, map, sr) { const o = {}, k = sr / 48000; for (const n of ['slam', 'crash', 'clank', 'thump', 'pop', 'scrape']) o[n] = (map[n] || []).map(([a, l]) => [x.slice(Math.round(a * k), Math.round((a + l) * k))]); return o; }
/** What one contact is made of, different every time: [[name, variant, gain, rate, delay s]...]. k 0..1 is how hard. */
export function impact(S, k, R = Math.random) {
  const v = n => Math.floor(R() * S[n].length) % S[n].length, l = [['slam', v('slam'), .35 + .55 * k, 1.12 - .4 * k + R() * .14, 0]]; if (S.hit) l.push(['hit', v('hit'), .15 + .35 * k, 1.05 - .2 * k + R() * .1, 0]);
  for (let i = 0, n = 1 + Math.floor(R() * (1 + 3 * k)); i < n; i++) l.push(['clank', v('clank'), (.10 + .22 * k) * (.5 + .5 * R()), .75 + R() * .5, .01 + i * .07 * (1 + R())]);
  if (k > .55) l.push(['crash', v('crash'), .8 * (k - .4), .85 + R() * .25, .015]); return l;
}
