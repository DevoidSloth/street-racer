// Engines, tyres, impacts and the air of each place are real recordings (public/assets/audio, credits there), played by the DSP below. Music is a separate module, src/audio/score.js (see SCORE HOOK below). The DSP lives in src/audio/*.js as plain script text that runs in the AudioWorklet here
// and in Node (tools/score.mjs), so what the trailer hears is what the game plays.
import dsp from './audio/dsp.js?raw';
import cycles from './audio/cycles.js?raw';
import voices from './audio/worklet.js?raw';
import ambience from './audio/ambience.js?raw';
import { profileFor } from './audio/profiles.js';
import { makeShots, cutShots, impact } from './audio/shots.js';
import { placeOf } from './audio/places.js';

/* SCORE HOOK. src/audio/score.js (the soundtrack, an ES module) is optional; without it there is no music. It exports class Score:
     new Score(ctx, destNode, BASE + 'music/')   volume, ducking and the pause muffle happen behind destNode
     setMap(id)  play(state)  stop(seconds)  drift(state, speed, {pos, total})  intensity(0..1)  preload(id)  addEventListener('nowplaying', e => e.detail.title)
     now -> {title, key, bpm, chordPcs, beatPhase}; the reward chimes below take their notes from chordPcs */
const SCORE = import.meta.env ? import.meta.glob('./audio/score.js') : {}; // written plainly: with an optional call Vite does not see it
const BASE = (import.meta.env?.BASE_URL ?? '/') + 'assets/audio/';
const C = 343, clamp = (x, a, b) => x < a ? a : x > b ? b : x, MAX_REMOTE = 7;

export class GameAudio {
  constructor() {
    this.ready = false; this.engines = new Map(); this.L = { x: 0, y: 1, z: 0, h: 0, vx: 0, vz: 0, t: 0 }; this._vol = { master: 1, music: .7, sfx: .9 }; this._rain = 1; this._wet = 1; this._snow = 0; this._musicOn = false; this._mood = undefined; this._last = {}; this._I = 0; this._It = 0; this._cars = {}; this._place = placeOf('shinko', { rain: .75, wet: .85 }); this._room = null;
    const self = this; this._volObj = {}; for (const k of ['master', 'music', 'sfx']) Object.defineProperty(this._volObj, k, { enumerable: true, get: () => self._vol[k], set: v => { self._vol[k] = clamp(+v || 0, 0, 1); self._applyVol(); } });
  }
  /** Call from a user gesture. Safe to call repeatedly. `ctx` is for offline rendering in tests. */
  init(ctx) { return this._init ??= this._build(ctx); }
  async _build(ext) {
    const ctx = this.ctx = ext || new (window.AudioContext || window.webkitAudioContext)({ latencyHint: 'interactive' });
    if (!ext) { const wake = () => { if (ctx.state !== 'running' && !this._paused) ctx.resume(); }; for (const e of ['pointerdown', 'keydown', 'touchend']) window.addEventListener(e, wake, { capture: true, passive: true }); ctx.resume?.().catch(() => {}); }
    const url = URL.createObjectURL(new Blob([dsp, cycles, voices, ambience].map(s => s + '\n'), { type: 'text/javascript' })); await ctx.audioWorklet.addModule(url); URL.revokeObjectURL(url);
    const g = (v, to) => { const n = ctx.createGain(); n.gain.value = v; if (to) n.connect(to); return n; }, node = (name, o) => new AudioWorkletNode(ctx, name, { numberOfInputs: 0, outputChannelCount: [2], ...o });
    // master: slow safety compressor, then a soft clipper that cannot exceed -0.3 dBFS
    const clip = ctx.createWaveShaper(), cv = new Float32Array(4097); for (let i = 0; i < 4097; i++) { const x = i / 2048 - 1, a = Math.abs(x); cv[i] = Math.sign(x) * (a < .66 ? a : .66 + .22 * Math.tanh((a - .66) / .22)); } clip.curve = cv; clip.connect(ctx.destination);
    const lim = this.lim = ctx.createDynamicsCompressor(); lim.threshold.value = -9; lim.ratio.value = 10; lim.attack.value = .003; lim.release.value = .14; lim.knee.value = 6; lim.connect(g(.80, clip));
    this.master = g(0, lim); this.master.gain.setTargetAtTime(1, ctx.currentTime, .12); this.sfx = g(1, this.master); this.mus = g(1, this.master);
    // the place: one shared echo that engines, one-shots and the ambience all go through
    this.space = node('nd-space', { numberOfInputs: 1, processorOptions: { space: this._place.place } }); this.space.connect(g(.85, this.sfx)); this.verbIn = g(1, this.space);
    this.amb = node('nd-ambience', { numberOfOutputs: 2, outputChannelCount: [2, 1] }); this.ambG = g(1.5, this.sfx); this.amb.connect(this.ambG, 0); this.amb.connect(g(1.5, this.verbIn), 1);
    this.duckG = g(1, this.mus); this.score = null; this._loadScore();
    this.noise = this._buf([0, 1].map(() => { const d = new Float32Array(2 * ctx.sampleRate); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1; return d; }));
    const loop = (to, rate = 1) => { const s = ctx.createBufferSource(); s.buffer = this.noise; s.loop = true; s.playbackRate.value = rate; s.connect(to); s.start(); }, bp = (f, q, to) => { const n = ctx.createBiquadFilter(); n.type = 'bandpass'; n.frequency.value = f; n.Q.value = q; n.connect(to); return n; };
    this.bank = new AudioWorkletNode(ctx, 'nd-bank', { numberOfInputs: 0, outputChannelCount: [1] }); this.bank.connect(ctx.destination); this._got = {};
    this.windG = g(0, this.sfx); this.windF = bp(300, .5, this.windG); loop(this.windF, .8); this.windH = g(0, this.sfx); loop(bp(2600, .6, this.windH), 1.1);
    this.scrG = g(0, this.sfx); const sv = g(.4, this.verbIn); this.scrG.connect(sv); this.scrF = null;
    this.shots = {}; const raw = makeShots(ctx.sampleRate); for (const k in raw) this.shots[k] = raw[k].map(c => this._buf(c));
    this._fx = this._loadFx();
    // own car hears everything dry; remotes go through panners
    // the cabin sits between the ears and the car: glass and trim take the top off, the shell adds a boom
    this.near = g(.62); this.cab = ctx.createBiquadFilter(); this.cab.type = 'lowpass'; this.cab.frequency.value = 20000; this.cab.Q.value = .5; this.boom = ctx.createBiquadFilter(); this.boom.type = 'peaking'; this.boom.frequency.value = 92; this.boom.Q.value = 1.1; this.boom.gain.value = 0; this.near.connect(this.cab); this.cab.connect(this.boom); this.boom.connect(this.sfx); this.nearSend = g(.16, this.verbIn); this.near.connect(this.nearSend);
    this.ready = true; this._applyVol(); this._applyPlace(); const on = this._musicOn; this._musicOn = false; if (on) this.music(true, this._mood); return this;
  }
  /** Fetch and decode one asset; never throws, a missing file just leaves the synthesised stand-in. */
  async _get(f) { try { const r = await fetch(BASE + f); if (!r.ok) throw 0; return f.endsWith('.json') ? await r.json() : await this.ctx.decodeAudioData(await r.arrayBuffer()); } catch { return null; } }
  async _loadFx() { const [b, m] = await Promise.all([this._get('fx.flac'), this._get('fx.json')]); if (!b || !m) return; const x = b.getChannelData(0), raw = cutShots(x, m, this.ctx.sampleRate); for (const k in raw) this.shots[k] = raw[k].map(c => this._buf(c)); this.rec = true; this.scr0 = this.shots.scrape[0]; const n = raw.scrape.reduce((a, c) => a + c[0].length, 0), all = new Float32Array(n); let o = 0; for (const c of raw.scrape) { all.set(c[0], o); o += c[0].length; } this.scrS = this.ctx.createBufferSource(); this.scrS.buffer = this._buf([all]); this.scrS.loop = true; this.scrS.connect(this.scrG); this.scrS.start(0, Math.random() * n / this.ctx.sampleRate); this.bank.port.postMessage({ name: 'fx', x: x.slice(), fx: m }); }
  /** Engine recordings arrive when a car first needs them, usually while the loading card is up. */
  _bank(n) { if (n && !this._got[n]) this._got[n] = Promise.all([this._get(n + '.flac'), this._get(n + '.json')]).then(([b, m]) => { if (b && m) { const x = b.getChannelData(0).slice(); this.bank.port.postMessage({ name: n, x, meta: m }, [x.buffer]); } }); return this._got[n]; }
  _bed(n) { if (n && !this._got['bed_' + n]) this._got['bed_' + n] = this._get(`bed_${n}.mp3`).then(b => { if (b) { const l = b.getChannelData(0).slice(), r = b.getChannelData(b.numberOfChannels > 1 ? 1 : 0).slice(); this.amb.port.postMessage({ name: n, bed: [l, r] }, [l.buffer, r.buffer]); } }); return this._got['bed_' + n]; }
  /** Fetch what a race will need. Resolves when it is in; safe to skip or to call before init (then it does nothing). */
  preload(cars = []) { return this.ready ? Promise.all([...cars.map(c => this._bank(profileFor(c, this._cars[c]).bank)), this._bed(this._place.place), this._fx, this.score?.preload?.(this._mapId)?.catch?.(() => {})]) : Promise.resolve(); }
  /** Where the ears are: 'cockpit' | 'hood' | 'chase' | 'far' (replay and trackside). Call on change. */
  setView(v = 'chase') { this._view = v; if (!this.ready) return; const t = this.ctx.currentTime, [f, b, g] = { cockpit: [2600, 5, .72], hood: [9000, 1.5, .68], chase: [20000, 0, .62], far: [12000, -2, .5] }[v] || [20000, 0, .62]; this.cab.frequency.setTargetAtTime(f, t, .06); this.boom.gain.setTargetAtTime(b, t, .06); this.near.gain.setTargetAtTime(g, t, .06); }
  _buf(ch) { const b = this.ctx.createBuffer(ch.length, ch[0].length, this.ctx.sampleRate); ch.forEach((d, i) => b.copyToChannel(d, i)); return b; }
  _applyVol() { if (!this.ready) return; const t = this.ctx.currentTime; this.sfx.gain.setTargetAtTime(this._vol.sfx ** 1.6 * this._vol.master, t, .03); this.mus.gain.setTargetAtTime(this._vol.music ** 1.2 * 1.25 * this._vol.master, t, .03); }
  get volumes() { return this._volObj; }
  set volumes(v) { for (const k of ['master', 'music', 'sfx']) if (v[k] != null) this._vol[k] = clamp(+v[k], 0, 1); this._applyVol(); }

  /* ---------- place ---------- */
  /** Music, ambience, echo and tyre surface for a map. env is the map's env; meta (optional) its {name, jp, place}. */
  setMap(id, env = {}, meta = {}) { this._place = placeOf(id, env, meta); this._mapped = true; this._rain = this._place.rain; this._wet = this._place.wet; this._snow = this._place.snow; this._mapId = id; this._applyPlace(); this.score?.setMap?.(id); }
  _applyPlace() { if (!this.ready) return; const p = this._place; this._bed(p.place); if (this._rain > .05) this._bed('rain'); this.amb.port.postMessage({ place: p.place, night: p.night, rain: this._rain }); this.space.port.postMessage(this._room || p.place); for (const e of this.engines.values()) { e.P.wet.value = this._wet; e.P.snow.value = this._snow; } }
  /** Override the echo while inside something: 'tunnel' | 'garage' | null for the map's own. Call it on change, not per frame. */
  setSpace(name = null) { if (name === this._room) return; this._room = name; if (this.ready) this.space.port.postMessage(name || this._place.place); }
  /** 0 open country .. 1 walls close by: how much of the own car comes back. Cheap enough per frame. */
  setEnclosure(k) { if (this.ready) this.nearSend.gain.setTargetAtTime(.08 + .34 * clamp(k, 0, 1), this.ctx.currentTime, .15); }
  /** 0..1. Only needed when the rain changes; setMap reads it from env. */
  setRain(v) { this._rain = clamp(v, 0, 1); if (this.ready && this._rain > .05) this._bed('rain'); if (!this._mapped) this._wet = this._rain; if (!this.ready) return; this.amb.port.postMessage({ rain: this._rain }); for (const e of this.engines.values()) e.P.wet.value = this._wet; }
  /** [{id, engine?, sound?, redline?}]: lets cars without a voice of their own get one from their description. */
  setCars(list) { for (const c of list) this._cars[c.id] = { engine: c.engine ?? c.spec?.engine, sound: c.sound, redline: c.redline ?? c.spec?.redline }; }

  /* ---------- cars ---------- */
  setListener({ x, y = 1, z, h = 0 }) {
    const L = this.L, now = performance.now() / 1000, dt = now - L.t; if (dt > .005) { if (dt < .25) { L.vx += ((x - L.x) / dt - L.vx) * .25; L.vz += ((z - L.z) / dt - L.vz) * .25; } else L.vx = L.vz = 0; L.x = x; L.z = z; L.t = now; } L.y = y; L.h = h;
    if (!this.ready) return; const l = this.ctx.listener, fx = Math.cos(h), fz = -Math.sin(h);
    if (l.positionX) { l.positionX.value = x; l.positionY.value = y; l.positionZ.value = z; l.forwardX.value = fx; l.forwardZ.value = fz; l.forwardY.value = 0; l.upX.value = 0; l.upY.value = 1; l.upZ.value = 0; } else { l.setPosition(x, y, z); l.setOrientation(fx, 0, fz, 0, 1, 0); }
  }
  _mk(id, car) {
    const c = this.ctx, me = id === 'me', prof = profileFor(car, this._cars[car]), _ = this._bank(prof.bank), seed = 1 + Math.floor(Math.random() * 1e6);
    const n = new AudioWorkletNode(c, 'nd-engine', { numberOfInputs: 0, outputChannelCount: [2], processorOptions: { profile: prof, seed } }), ty = new AudioWorkletNode(c, 'nd-tyre', { numberOfInputs: 0, outputChannelCount: [2], processorOptions: { seed: seed + 5 } });
    const e = { id, car, n, ty, ex: 0, ez: 0, vx: 0, vz: 0, t: 0, seen: performance.now(), P: {}, out: c.createGain(), tg: c.createGain() };
    for (const k of ['rpm', 'redline', 'throttle', 'load', 'boost', 'doppler']) e.P[k] = n.parameters.get(k); for (const k of ['skid', 'speed', 'wet', 'surface', 'snow', 'slip', 'load']) e.P[k] = ty.parameters.get(k);
    n.connect(e.out); e.tg.gain.value = me ? .46 : .38; ty.connect(e.tg); e.P.wet.value = this._wet; e.P.snow.value = this._snow;
    if (me) { e.out.connect(this.near); e.tg.connect(this.near); }
    else { const p = e.pan = c.createPanner(); p.panningModel = 'equalpower'; p.distanceModel = 'inverse'; p.refDistance = 7; p.rolloffFactor = 1.25; p.maxDistance = 400; e.air = c.createBiquadFilter(); e.air.type = 'lowpass'; e.air.frequency.value = 9000; e.out.connect(p); e.tg.connect(p); p.connect(e.air); e.air.connect(this.sfx); e.vs = c.createGain(); e.vs.gain.value = .3; e.air.connect(e.vs); e.vs.connect(this.verbIn); }
    this.engines.set(id, e); return e;
  }
  engine(id, s) {
    if (!this.ready) return; let e = this.engines.get(id);
    if (e && s.car && e.car !== s.car) { this.removeEngine(id); e = null; }
    if (!e) { if (id !== 'me' && this.engines.size - (this.engines.has('me') ? 1 : 0) >= MAX_REMOTE) return; e = this._mk(id, s.car); }
    const P = e.P, thr = s.throttle || 0; e.seen = performance.now(); P.rpm.value = s.rpm || 800; P.redline.value = s.redline || 7500; P.throttle.value = thr; P.load.value = s.load ?? thr; P.boost.value = s.boost || 0;
    if (e.pan && s.x != null) {
      const L = this.L, now = e.seen / 1000, dt = now - e.t; if (dt > .005) { if (dt < .25) { e.vx += ((s.x - e.ex) / dt - e.vx) * .25; e.vz += ((s.z - e.ez) / dt - e.vz) * .25; } e.ex = s.x; e.ez = s.z; e.t = now; }
      const pp = e.pan; if (pp.positionX) { pp.positionX.value = s.x; pp.positionY.value = s.y || .5; pp.positionZ.value = s.z; } else pp.setPosition(s.x, s.y || .5, s.z);
      const dx = L.x - s.x, dz = L.z - s.z, d = Math.hypot(dx, dz) || 1, rel = clamp(((e.vx - L.vx) * dx + (e.vz - L.vz) * dz) / d, -90, 90); P.doppler.value = C / (C - rel); const hid = clamp(s.hidden || 0, 0, 1); e.air.frequency.value = clamp(14000 / (1 + d / 38), 900, 14000) * (1 - .8 * hid); e.occ = hid; e.out.gain.value = 1 - .45 * hid;
    }
  }
  /** hidden 0..1 in engine(id, state) muffles a car behind a building. */
  removeEngine(id) { const e = this.engines.get(id); if (!e) return; this.engines.delete(id); e.n.port.postMessage({ stop: 1 }); e.tg.gain.setTargetAtTime(0, this.ctx.currentTime, .03); setTimeout(() => { e.ty.port.postMessage(0); for (const n of [e.n, e.ty, e.out, e.tg, e.pan, e.air, e.vs]) n?.disconnect(); }, 350); }
  /** speed in m/s; surface 0 road, 1 kerb, 2 lot, 3 gravel or grass. slip: body or tyre slip angle in rad; load: 1 = static. Wet and snow come from the map. Creates nothing until engine(id) has run once. */
  tyres(id, skid, speed, surface = 0, slip = 0, load = 1) {
    const e = this.engines.get(id); if (!e) return; const P = e.P, v = Math.abs(speed || 0); P.skid.value = clamp(skid || 0, 0, 1); P.speed.value = v; P.surface.value = surface === 1 ? 1 : surface >= 3 ? 3 : 0; P.slip.value = Math.abs(slip); P.load.value = load;
    if (id === 'me') { const t = this.ctx.currentTime, k = clamp(v / 60, 0, 1.2); this.windG.gain.setTargetAtTime(.34 * k * k, t, .1); this.windH.gain.setTargetAtTime(.045 * k ** 3, t, .1); this.windF.frequency.setTargetAtTime(240 + 900 * k, t, .1); if (t - (this._lvT ?? -1) > .2) { this._lvT = t; this.amb.port.postMessage({ level: 1 / (1 + v / 25) }); } }
  }
  /** Metal along a barrier: k 0..1, every frame while touching, 0 when free. */
  scrape(k, speed = 20) { if (!this.ready || (!k && !this._scr)) return; this._scr = k; const t = this.ctx.currentTime, v = clamp(speed / 40, .2, 1.3); this.scrG.gain.setTargetAtTime(1.0 * clamp(k, 0, 1) * Math.min(1, v * 2), t, k ? .02 : .07); if (this.scrS) this.scrS.playbackRate.setTargetAtTime(.62 + .3 * v + Math.random() * .08, t, .05); }

  /* ---------- music ---------- */
  async _loadScore() { const load = SCORE['./audio/score.js']; if (!load) return; try { const { Score } = await load(); const m = this.score = new Score(this.ctx, this.duckG, BASE + 'music/'); m.addEventListener?.('nowplaying', e => this.onNowPlaying?.(e.detail)); m.setMap?.(this._mapId || 'shinko'); if (this._musicOn) m.play?.(this._mood || 'play'); } catch (e) { console.warn('no score', e); this.score = null; } }
  /** music(on, state): 'opening' (first launch, credits, big wins; hands over to home by itself) | 'home' (also 'title', 'menu': all menu screens) | 'garage' | 'countdown' | 'play' (or nothing) | 'pause' | 'replay' | 'results' | 'victory' | 'defeat'. music(false) fades out. */
  music(on, state) { if (state === true) state = 'menu'; state ??= 'play'; const ch = this._mood !== state || this._musicOn !== !!on; this._mood = state; this._musicOn = !!on; if (!this.ready || !ch) return; if (on) this.score?.play?.(state); else this.score?.stop?.(1.2); }
  /** Every frame while driving: the drift scorer's state, the speed (m/s), and in a race {pos, total}. */
  drift(st, speed = 0, race) { if (this.ready) this.score?.drift?.(st, speed, race); }
  /** Set the intensity by hand, 0..1 (intro, replay, race finish). */
  intensity(x) { this.score?.intensity?.(clamp(x, 0, 1)); }
  /** Frequencies for a chime of n notes, rising from about lo Hz, taken from the chord that is sounding now. */
  _notes(n, lo = 660) { const pcs = this._musicOn && this.score?.now?.chordPcs, m0 = Math.round(69 + 12 * Math.log2(lo / 440)), out = []; for (let m = m0; out.length < n && m < m0 + 48; m++) if (pcs?.length ? pcs.includes(m % 12) : [5, 8, 0].includes(m % 12)) out.push(440 * 2 ** ((m - 69) / 12)); return out; }
  /** Freeze all sound (tab hidden, single-player pause) */
  pause(v) { this._paused = !!v; if (this.ready) v ? this.ctx.suspend() : this.ctx.resume(); }

  /* ---------- one-shots ---------- */
  _play(name, gain, rate, send, pos, idx = -1, delay = 0) { const c = this.ctx, l = this.shots[name], s = c.createBufferSource(), g = c.createGain(); s.buffer = l[idx >= 0 ? idx : Math.floor(Math.random() * l.length)]; s.playbackRate.value = rate; g.gain.value = gain; s.connect(g); let o = g; if (pos) { const p = c.createPanner(); p.panningModel = 'equalpower'; p.refDistance = 8; p.rolloffFactor = 1.3; p.positionX.value = pos.x; p.positionY.value = pos.y || .5; p.positionZ.value = pos.z; g.connect(p); o = p; } o.connect(this.sfx); if (send) { const v = c.createGain(); v.gain.value = send; o.connect(v); v.connect(this.verbIn); } s.start(c.currentTime + delay); s.onended = () => { g.disconnect(); if (o !== g) o.disconnect(); }; }
  /** Pull the music and the air down for a moment so that a blow has room. */
  _duck(k) { const t = this.ctx.currentTime, d = this.duckG.gain; d.cancelScheduledValues(t); d.setTargetAtTime(1 - k, t, .012); d.setTargetAtTime(1, t + .18, .35); }
  _tone(type, f0, f1, at, a, d, v, send = 0, lp = 0) { const c = this.ctx, t = c.currentTime + at, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); if (f1 !== f0) o.frequency.exponentialRampToValueAtTime(f1, t + a + d); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + a); g.gain.exponentialRampToValueAtTime(.0005, t + a + d); if (lp) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = lp; o.connect(f); f.connect(g); } else o.connect(g); g.connect(this.sfx); if (send) { const s = c.createGain(); s.gain.value = send; g.connect(s); s.connect(this.verbIn); } o.start(t); o.stop(t + a + d + .02); }
  _whoosh(at, d, f0, f1, v, q = .8, send = .2) { const c = this.ctx, t = c.currentTime + at, s = c.createBufferSource(), f = c.createBiquadFilter(), g = c.createGain(); s.buffer = this.noise; s.loop = true; f.type = 'bandpass'; f.Q.value = q; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + d); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + d * .12); g.gain.exponentialRampToValueAtTime(.0005, t + d); s.connect(f); f.connect(g); g.connect(this.sfx); if (send) { const w = c.createGain(); w.gain.value = send; g.connect(w); w.connect(this.verbIn); } s.start(t, Math.random()); s.stop(t + d + .02); }
  _bell(f, at, d, v, send = .5) { this._tone('sine', f, f, at, .003, d, v, send); this._tone('sine', f * 2.01, f * 2.01, at, .002, d * .5, v * .3, send); }
  /** 'shift' 'backfire' 'hit' 'land' 'curb' 'nitro' 'bank' 'fail' 'mult' 'nearwall' 'zone' 'best' 'count' 'go' 'lap' 'horn' 'wash' 'title' 'ui' 'ui-back' 'ui-confirm'; opts {gain, x, y, z} */
  event(name, o = {}) {
    if (!this.ready) return; const g = clamp(o.gain ?? 1, 0, 2), now = this.ctx.currentTime, gap = { hit: .06, curb: .07, backfire: .045, nearwall: .2, land: .15 }[name]; if (gap && now - (this._last[name] ?? -9) < gap) return; this._last[name] = now;
    const pos = o.x != null ? o : null, r = .92 + Math.random() * .16, me = this.engines.get('me');
    switch (name) {
      case 'shift': this._play('shift', .46 * g, r, .06, pos); if (!pos) me?.n.port.postMessage({ cut: .07 }); break;
      case 'backfire': this._play('backfire', .55 * g, r * 1.05, .5, pos); if (!pos) me?.n.port.postMessage({ pop: .8 }); break;
      case 'hit': if (this.rec) { const k = clamp(g, 0, 1); for (const [n, i, v, q, d] of impact(this.shots, k)) this._play(n, v, q, .12 + .25 * k, pos, i, d); this._duck(.35 * k); break; } this._play('hit', clamp(.2 + .8 * g, 0, 1.1), r * (1.12 - .22 * Math.min(1, g)), .4 * g, pos); break;
      case 'land': this._play('land', clamp(.25 + .75 * g, 0, 1.1), r * (1.1 - .15 * Math.min(1, g)), .15, pos); break;
      case 'curb': this._play('curb', .55 * g, r, .05, pos); break;
      case 'nitro': this._play('nitro', .6 * g, r, .25, pos); this._whoosh(0, .35, 5000, 1400, .3 * g, 1.2); break;
      // rewards are played by the score, in its key, when there is one
      case 'bank': this._notes(4).forEach((f, i) => this._bell(f, i * .06, .6, .10 * g)); this._whoosh(0, .7, 2200, 8000, .05 * g, .9, .4); break;
      case 'zone': case 'best': this._notes(6).forEach((f, i) => this._bell(f, i * .08, 1, .09 * g)); this._play('land', .22 * g, .8, .3); break;
      case 'mult': this._bell(this._notes(1, 1300)[0], 0, .22, .035 * g, .4); break;
      case 'nearwall': this._whoosh(0, .28, 3200, 600, .26 * g, 1.3, .3); break;
      case 'fail': this._tone('sine', 150, 46, 0, .004, .5, .34 * g, .3); this._whoosh(0, .5, 1800, 200, .10 * g, .8, .4); break;
      case 'count': this._tone('sine', 440, 440, 0, .002, .30, .20 * g, .5); this._tone('sine', 82, 55, 0, .002, .28, .5 * g, .3); this._tone('triangle', 1760, 1760, 0, .001, .05, .05 * g, .4); break;
      case 'go': for (const f of [440, 659.3, 880, 1318.5]) this._tone('triangle', f, f, 0, .003, .9, .09 * g, .6); this._tone('sine', 98, 41, 0, .002, .7, .7 * g, .4); this._whoosh(0, .8, 700, 6500, .10 * g, .7, .4); break;
      case 'lap': this._notes(2, 1100).forEach((f, i) => this._bell(f, i * .11, .6, .10 * g)); break;
      case 'horn': for (const f of [415, 523]) this._tone('sawtooth', f, f, 0, .015, .45, .13 * g, .5, 2600); break;
      case 'wash': this._whoosh(0, 1.3, 5200, 2400, .45 * g, .5); this._whoosh(.25, 1.1, 2400, 6500, .22 * g, .6); break;
      case 'title': this._tone('sine', 62, 36, 0, .01, 2.2, .55 * g, .6); this._whoosh(0, 2.4, 300, 1400, .05 * g, .6, .9); break;
      case 'ui-back': this._tone('sine', 520, 390, 0, .002, .09, .07 * g, .12); break;
      case 'ui-confirm': case 'select': this._bell(659.3, 0, .3, .06 * g, .3); this._bell(987.8, .05, .5, .06 * g, .4); this._tone('sine', 110, 70, 0, .002, .12, .22 * g); break;
      case 'ui': default: this._tone('sine', 1180, 1020, 0, .001, .03, .045 * g, .08); this._tone('sine', 210, 140, 0, .001, .03, .08 * g);
    }
  }
}
