// Acoustic character per car. Angles are crank degrees within the 720-degree cycle; bank picks the exhaust side.
const even = (n, banks = 1) => Array.from({ length: n }, (_, i) => [i * 720 / n, banks === 2 ? i & 1 : 0]);
// Cross-plane V8, order 1-8-4-3-6-5-7-2: evenly spaced overall, uneven within each bank. That is the burble.
const crossplane = [[0, 0], [90, 1], [180, 1], [270, 0], [360, 1], [450, 0], [540, 0], [630, 1]];
const mk = (fires, o) => ({
  fires: fires.flatMap(([a, b]) => [a / 720, b]), banks: fires.some(f => f[1]) ? 2 : 1,
  pipe: [2.4, 2.4], tail: 6.5, refl: -.58, damp: .45, width: .030, attack: .22, breath: .5, rough: .10, uneven: .07, lope: .3, crackle: .10,
  dry: .85, formants: [[140, 1.6, 1], [420, 2, .8], [1100, 2.4, .5]], lp: [1100, 8200], drive: 1.5, intake: [420, .5], whine: [11.3, .004], turbo: 0, flutter: true, gain: .5, ...o });

export const PROFILES = {
  // straight-6 twin turbo: smooth, metallic, howling top end
  seiryu: mk(even(6), { pipe: [2.7, 2.7], tail: 7.2, formants: [[165, 1.7, 1.1], [470, 2.4, 1.05], [1250, 3, .65], [2600, 3, .25]], turbo: 1, intake: [480, .42], crackle: .12, drive: 1.6 }),
  // straight-6 big single: deeper, long spool, loud whistle
  hayate: mk(even(6), { pipe: [3.3, 3.3], tail: 8.6, formants: [[118, 1.5, 1.3], [350, 2.1, 1], [930, 2.6, .55]], lp: [900, 7000], turbo: 1.5, intake: [380, .5], crackle: .14, drive: 1.75 }),
  // twin-rotor: short sharp port pulses, brap at idle, hard buzz above
  rota: mk(even(4, 2), { width: .017, attack: .12, pipe: [1.7, 1.95], tail: 5.2, refl: -.7, damp: .62, rough: .22, uneven: .03, lope: 1.2, formants: [[230, 1.8, .9], [820, 2.6, 1.1], [1900, 2.6, .8], [3400, 3, .4]], lp: [1700, 11000], drive: 2.2, breath: .35, turbo: 1.1, intake: [620, .4], crackle: .22 }),
  // turbo four: hollow, boomy, chattering wastegate
  kage: mk(even(4), { pipe: [2.9, 2.9], tail: 6.6, formants: [[130, 1.6, 1.2], [390, 2.6, 1], [980, 2.8, .5]], uneven: .09, turbo: 1.2, intake: [450, .45], drive: 1.7, crackle: .15, lp: [1000, 7400] }),
  // twin-cam 1.6 on throttle bodies: induction bark dominates
  toge: mk(even(4), { width: .026, pipe: [2.1, 2.1], tail: 5.4, formants: [[185, 1.6, .9], [560, 2.6, 1], [1500, 3, .7]], intake: [560, 1.15], drive: 1.45, uneven: .08, lp: [1300, 8600], crackle: .07 }),
  // flat-six: two manifolds beating against each other, hard-edged wail
  stutt: mk(even(6, 2), { width: .022, attack: .15, pipe: [1.9, 2.15], tail: 5.0, refl: -.66, damp: .6, formants: [[210, 1.7, .9], [690, 2.6, 1.05], [1750, 3.2, .85], [3300, 3.2, .4]], intake: [640, .8], drive: 1.7, lp: [1400, 11500], whine: [13.7, .009], crackle: .16 }),
  // modern cross-plane V8
  stallion: mk(crossplane, { pipe: [3.0, 3.35], tail: 8.0, refl: -.6, formants: [[98, 1.4, 1.35], [285, 2, 1.05], [760, 2.4, .55], [1900, 2.6, .22]], uneven: .10, lope: .6, intake: [340, .5], drive: 1.8, lp: [900, 7000], crackle: .16 }),
  // big-block, big cam, open side pipes: slow and lumpy
  brawler: mk(crossplane, { width: .036, pipe: [3.9, 4.5], tail: 9.4, refl: -.66, formants: [[76, 1.3, 1.6], [215, 1.9, 1.1], [560, 2.2, .6]], uneven: .20, rough: .18, lope: 1.5, intake: [270, .7], drive: 2.1, lp: [800, 5600], breath: .7, crackle: .2 }),
  // V12: dense, continuous, tearing silk
  toro: mk(even(12, 2), { width: .019, attack: .13, pipe: [1.6, 1.8], tail: 4.6, refl: -.68, damp: .66, formants: [[260, 1.7, .8], [880, 2.4, 1.05], [2150, 2.8, 1], [3900, 3, .55]], intake: [700, .75], drive: 1.75, lp: [1600, 13000], crackle: .2 }),
  // high-revving NA straight-6: rasp
  bavar: mk(even(6), { width: .021, attack: .14, pipe: [2.05, 2.05], tail: 5.8, refl: -.66, damp: .6, formants: [[190, 1.7, .9], [610, 2.8, 1], [1650, 3.2, .95], [2900, 3.4, .5]], intake: [600, .85], drive: 1.75, lp: [1400, 10500], crackle: .10 }),
};
export const DEFAULT_PROFILE = PROFILES.seiryu;

/* Characters by engine layout, for every car without a voice of its own */
const five = [[0, 0], [144, 0], [288, 0], [432, 0], [576, 0]];
export const LAYOUTS = {
  i4t: PROFILES.kage, i4: PROFILES.toge, i6: PROFILES.bavar, i6t: PROFILES.seiryu, rotary: PROFILES.rota, f6: PROFILES.stutt, v8: PROFILES.stallion, bigblock: PROFILES.brawler, v12: PROFILES.toro,
  // boxer four, unequal headers: two pulses arrive late, the famous off-beat thud
  f4: mk([[0, 0], [180, 1], [360, 0], [540, 1]], { pipe: [2.6, 3.9], tail: 7.4, refl: -.62, width: .032, uneven: .16, lope: .9, formants: [[104, 1.5, 1.4], [310, 2.1, 1], [860, 2.6, .5]], turbo: 1.1, intake: [410, .45], drive: 1.7, lp: [900, 6600], crackle: .17 }),
  i5: mk(five, { pipe: [2.5, 2.5], tail: 6.4, width: .026, refl: -.62, uneven: .13, formants: [[150, 1.7, 1.1], [520, 2.6, 1.1], [1380, 3, .8], [2700, 3, .3]], turbo: 1.2, intake: [520, .5], drive: 1.8, lp: [1200, 9000], crackle: .20 }),
  v6t: mk([[0, 0], [120, 1], [240, 0], [360, 1], [480, 0], [600, 1]], { pipe: [2.35, 2.65], tail: 6.3, refl: -.6, formants: [[142, 1.6, 1.1], [450, 2.3, 1], [1180, 2.8, .7], [2400, 3, .3]], turbo: 1.1, intake: [470, .5], drive: 1.7, lp: [1100, 8400], crackle: .17 }),
  // flat-plane V8: twin fours an octave up, a hard even shriek
  v8f: mk(even(8, 2), { width: .021, attack: .13, pipe: [1.85, 2.05], tail: 5.2, refl: -.66, damp: .62, formants: [[205, 1.7, .9], [700, 2.5, 1.05], [1800, 3, .9], [3300, 3, .4]], intake: [620, .7], drive: 1.8, lp: [1400, 11500], crackle: .2 }),
  // V10: two fives, never quite even, a howl with a tear in it
  v10: mk([[0, 0], [54, 1], [144, 0], [198, 1], [288, 0], [342, 1], [432, 0], [486, 1], [576, 0], [630, 1]], { width: .019, attack: .12, pipe: [1.65, 1.8], tail: 4.8, refl: -.68, damp: .65, formants: [[235, 1.7, .85], [790, 2.5, 1.1], [1980, 2.9, 1], [3650, 3, .5]], uneven: .06, intake: [680, .8], drive: 1.85, lp: [1500, 12500], crackle: .22 }),
  // tiny four on motorcycle carburettors, happiest above 9000
  screamer: mk(even(4), { width: .019, attack: .13, pipe: [1.45, 1.45], tail: 3.9, refl: -.66, damp: .62, formants: [[270, 1.7, .8], [840, 2.6, 1.05], [2150, 3, .95], [3900, 3, .4]], intake: [820, 1.25], drive: 1.7, uneven: .05, lp: [1700, 12500], crackle: .08, gain: .46 }),
  v8s: mk(crossplane, { pipe: [2.7, 3.0], tail: 7.2, refl: -.62, blower: 9.4, formants: [[104, 1.4, 1.35], [300, 2, 1.1], [820, 2.4, .7], [2000, 2.6, .3]], uneven: .10, lope: .7, intake: [360, .8], drive: 2, lp: [1000, 7600], crackle: .24 }),
};
/** Any way a car may describe its engine: a layout key, a sentence ("Twin-turbo straight-six"), or the sim's curve name. */
export function layoutOf(t, redline = 0) {
  t = String(t || '').toLowerCase(); if (LAYOUTS[t]) return t; const turbo = /turbo/.test(t), n = w => new RegExp(w).test(t);
  if (n('rotary|rotor|wankel')) return 'rotary'; if (n('v[- ]?12|twelve')) return 'v12'; if (n('v[- ]?10|\\bten\\b')) return 'v10'; if (n('big[- ]?block')) return 'bigblock';
  if (n('v[- ]?8|eight')) return n('flat[- ]?plane') ? 'v8f' : n('super|blown|blower') ? 'v8s' : 'v8'; if (n('v[- ]?6')) return 'v6t'; if (n('(flat|boxer)[- ]?(six|6)|\\bf6')) return 'f6'; if (n('(flat|boxer)[- ]?(four|4)|boxer|\\bf4')) return 'f4';
  if (n('(straight|inline)[- ]?(six|6)|\\bsix\\b')) return turbo ? 'i6t' : 'i6'; if (n('five|\\b5[- ]?cyl')) return 'i5'; if (n('screamer|kei|motorcycle|bike') || redline >= 9600 && n('four|4|na|1\\.')) return 'screamer'; if (n('four|\\b4\\b|twin[- ]cam|1\\.\\d|2\\.0')) return turbo ? 'i4t' : 'i4';
  return turbo ? 'i6t' : n('\\bna\\b') ? redline > 8700 ? 'screamer' : 'i4' : null;
}
/** meta may hold {sound, engine, redline}. A car with its own voice keeps it unless `sound` says otherwise. */
export function profileFor(id, meta = {}) { const L = layoutOf(meta.sound); return L ? LAYOUTS[L] : PROFILES[id] || LAYOUTS[layoutOf(meta.engine, meta.redline)] || DEFAULT_PROFILE; }

/* Which recording carries each voice, and how it is bent. twin: a second bank of cylinders that fraction of a cycle later (two sixes
   make a twelve, two fours a flat-plane eight). warp: unequal headers. color: how much of the voice's own pipe resonance is laid over.
   tone: low-pass range from closed to open throttle at the limiter. sat: exhaust drive. tune: small change of size. */
const VOICE = {
  seiryu: { bank: 'i6t', color: .35 }, hayate: { bank: 'i6t', color: .6, tone: [1900, 9000], sat: .95, warm: .8 }, rota: { bank: 'rotary', color: .55, sat: 1.5, warm: .35, tone: [3400, 14000] }, kage: { bank: 'i4t', color: .35, sat: .9 }, toge: { bank: 'i4b', color: .4, warm: .35 },
  stutt: { bank: 'f6', color: .2, sat: .9, tone: [3400, 16000], warm: .25 }, stallion: { bank: 'v8', color: .35, warm: .75, sat: .95 }, brawler: { bank: 'v8', color: .65, tone: [1700, 7600], sat: 1.4, warm: 1, tune: .97 }, toro: { bank: 'v12', color: .15, tone: [3600, 16000], sat: .9, warm: .25 }, bavar: { bank: 'i6t', color: .5, tone: [2900, 14000], sat: .9 },
};
for (const k in VOICE) Object.assign(PROFILES[k], VOICE[k]);
Object.assign(LAYOUTS.f4, { bank: 'f4', color: .3, warm: .7, sat: 1 }); Object.assign(LAYOUTS.i5, { bank: 'i5', color: .25 }); Object.assign(LAYOUTS.v6t, { bank: 'i6t', color: .55, warp: .10, tune: 1.03 });
Object.assign(LAYOUTS.v8f, { bank: 'v8f', color: .15, tone: [3300, 15000], warm: .3, sat: .9 }); Object.assign(LAYOUTS.v10, { bank: 'v10', color: .25, warm: .3, tone: [3600, 16000] }); Object.assign(LAYOUTS.screamer, { bank: 'i4', color: .55, tone: [3000, 14000], warm: .2, sat: 1 }); Object.assign(LAYOUTS.v8s, { bank: 'v8m', color: .25, sat: 1.1, warm: .7 });
const v = (base, o) => ({ ...base, ...o });
Object.assign(PROFILES, {
  raijin: v(LAYOUTS.i4t, { color: .5, sat: 1.15, crackle: .24, formants: [[120, 1.5, 1.1], [430, 2.2, 1], [1200, 2.6, .7]] }), boxa: LAYOUTS.f4, shiden: v(LAYOUTS.v6t, { turbo: 0, tone: [3400, 15000], warm: .25, intake: [680, .8], formants: [[220, 1.7, .9], [740, 2.6, 1.05], [1900, 3, .85]] }),
  hakone: v(PROFILES.bavar, { bank: 'i6', color: .5, tone: [2200, 9500], intake: [520, 1.2], warm: .6, formants: [[150, 1.5, 1.1], [480, 2.3, 1], [1250, 2.8, .6]] }), tourer: v(PROFILES.hayate, { color: .45, crackle: .18, formants: [[135, 1.6, 1.1], [400, 2.2, 1.05], [1050, 2.8, .6]] }), isar: v(LAYOUTS.i4, { bank: 'i4', color: .3, intake: [600, 1.1] }),
  corsa: v(LAYOUTS.v8f, { turbo: 1.4, flutter: false, crackle: .3, tone: [2600, 11000], warm: .5 }), hane: v(LAYOUTS.i4, { bank: 'i4b', color: .25, tune: 1.02, gain: .46 }), bosozoku: v(PROFILES.stutt, { color: .45, turbo: 1.3, crackle: .28, tone: [2300, 11000], warm: .7 }), keitora: v(LAYOUTS.screamer, { turbo: .6, tune: 1.05, tone: [2200, 9000], gain: .42 }),
});
// Only these recordings ship. Every other voice is synthesised from its own profile by the worklet.
const RECORDED = new Set(['v8', 'v8f', 'f6', 'i4b']);
for (const p of [...Object.values(PROFILES), ...Object.values(LAYOUTS)]) if (!RECORDED.has(p.bank)) delete p.bank;
export const bankOf = p => p?.bank || null;
