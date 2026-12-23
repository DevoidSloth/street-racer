/* The soundtrack player. Every piece was recorded offline (tools/music) and is streamed in chunks of about ten seconds, cut on bar lines.
   Race pieces come as four stems that share one master curve: bed (always), rhythm, lead, high. Driving decides how much of them is heard, and changes happen on bar lines.
   Interface: setMap, play, stop, drift, intensity, now, preload; event 'nowplaying' {title, map, id}. */
const STEMS = ['bed', 'rhythm', 'lead', 'high', 'mix'], AHEAD = 7, X = .012, MARGIN = .08, LOOKUP = { title: 'home', menu: 'home' };
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, sm = (x, a, b) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const last = a => a[a.length - 1];
function under(a, t) { let lo = 0, hi = a.length - 1; if (t < a[0]) return 0; while (lo < hi) { const m = (lo + hi + 1) >> 1; a[m] <= t ? lo = m : hi = m - 1; } return lo; }

/* Browsers disagree about how much codec delay they strip. Each stem carries 512 samples of the original wave: find where they ended up. */
function locate(buf, s) {
  const raw = atob(s.fp), n = raw.length >> 1, f = new Float32Array(n); let ff = 0; for (let i = 0; i < n; i++) { let v = raw.charCodeAt(2 * i) | raw.charCodeAt(2 * i + 1) << 8; if (v > 32767) v -= 65536; f[i] = v; ff += v * v; }
  const L = buf.getChannelData(0), R = buf.numberOfChannels > 1 ? buf.getChannelData(1) : L, k = buf.sampleRate / 48000, at = o => { const p = (s.at + o) * k, i = p | 0, u = p - i; return i < 0 || i + 1 >= L.length ? 0 : (L[i] + R[i]) * (1 - u) + (L[i + 1] + R[i + 1]) * u; };
  let best = -2, off = 0; const score = (o, st) => { let a = 0, b = 1e-9; for (let i = 0; i < n; i += st) { const v = at(o + i); a += v * f[i]; b += v * v; } return a / Math.sqrt(b * ff / st); };
  for (const o of [0, 1024, 2048, 2112]) { const c = score(o, 1); if (c > best) best = c, off = o; }
  if (best < .97) for (let o = -2400; o <= 4400; o++) { const c = score(o, 4); if (c > best + .002) best = c, off = o; }
  return { off: off / 48000, fit: best };
}

class Library {
  constructor(ctx, base) { this.ctx = ctx; this.base = base; this.meta = new Map(); this.buf = new Map(); this.index = fetch(base + 'index.json').then(r => { if (!r.ok) throw Error('no music index'); return r.json(); }).then(j => this.list = j.tracks); this.index.catch(() => {}); }
  track(id) { if (!this.meta.has(id)) { const p = fetch(`${this.base}${id}/track.json`).then(r => { if (!r.ok) throw Error('no track ' + id); return r.json(); }); p.catch(() => this.meta.delete(id)); this.meta.set(id, p); } return this.meta.get(id); }
  chunk(id, i) {
    const k = id + ':' + i; let p = this.buf.get(k); if (p) { this.buf.delete(k); this.buf.set(k, p); return p; }
    p = (async () => {
      const r = await fetch(`${this.base}${id}/${String(i).padStart(2, '0')}.bin`); if (!r.ok) throw Error('no chunk ' + k); const b = await r.arrayBuffer(), v = new DataView(b); if (v.getUint32(0) !== 0x4e444d31) throw Error('bad chunk ' + k);
      const hl = v.getUint32(4, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, hl))), o0 = 8 + hl;
      return Promise.all(h.s.map(async s => { const a = await this.ctx.decodeAudioData(b.slice(o0 + s.o, o0 + s.o + s.l)); return { n: s.n, a, ...locate(a, s) }; }));
    })();
    p.catch(() => this.buf.delete(k)); this.buf.set(k, p); while (this.buf.size > 7) this.buf.delete(this.buf.keys().next().value); return p;
  }
}

/** One piece being played: keeps a few seconds of chunks scheduled, loops or ends, answers questions about bars and harmony */
class Deck {
  constructor(lib, ctx, out, m, stems) { this.lib = lib; this.ctx = ctx; this.m = m; this.out = ctx.createGain(); this.out.gain.value = 0; this.out.connect(out); this.g = {}; for (const s of STEMS) { const g = this.g[s] = ctx.createGain(); g.gain.value = stems?.[s] ?? 1; g.connect(this.out); } this.nodes = new Set(); this.q = []; this.dead = false; }
  start(at, from = 0, fade = .03) { const c = this.m.cuts; this.t0 = at - from; this.i = Math.min(under(c, from + .001), c.length - 2); this.from = from; const g = this.out.gain; g.setValueAtTime(0, at); g.linearRampToValueAtTime(1, at + fade); this.begun = at; this.pump(); return this; }
  /* where the piece is, in its own seconds */
  time(t = this.ctx.currentTime) { let p = this.t0; for (const s of this.q) if (t >= s.at) p = s.t0; return t - p; }
  get ends() { return this.m.loop ? Infinity : this.t0 + this.m.secs; }
  pump() {
    if (this.dead || this.busy) return; const c = this.m.cuts, now = this.ctx.currentTime; if (this.i >= c.length - 1 || this.t0p() + c[this.i] > now + AHEAD) return;
    const i = this.i++, t0 = this.t0p(), from = this.from; this.from = null; this.busy = true;
    this.lib.chunk(this.m.id, i).then(b => { this.busy = false; if (!this.dead) this.place(b, i, t0, from); this.pump(); }).catch(e => { this.busy = false; if (this.dead) return; if ((this.fails = (this.fails || 0) + 1) < 4) { this.i = i; this.from = from; setTimeout(() => this.pump(), 700 * this.fails); } else { console.warn('music', e.message); this.pump(); } });
    // at the loop end the last chunk (only the ring of the final bar) plays on while the piece begins again underneath
    if (this.m.loop && Math.abs(c[i] - this.m.loop[1]) < .002) { const nt = t0 + this.m.loop[1] - this.m.loop[0]; this.q.push({ at: nt + this.m.loop[0], t0: nt }); if (this.q.length > 3) this.q.shift(); this.i = c.findIndex(x => Math.abs(x - this.m.loop[0]) < .002); }
  }
  t0p() { return this.q.length ? last(this.q).t0 : this.t0; }
  place(b, i, t0, from) {
    const c = this.m.cuts, now = this.ctx.currentTime + .01, a = Math.max(c[i], from ?? 0), end = c[i + 1]; let t = t0 + a - X, off = a - X; if (t < now) { off += now - t; t = now; } if (off > end) return; const stop = t0 + end + X, tail = i === c.length - 2;
    for (const s of b) { const n = this.ctx.createBufferSource(), g = this.ctx.createGain(), k = g.gain; n.buffer = s.a; k.value = 0; n.connect(g); g.connect(this.g[s.n]); k.setValueAtTime(0, t); k.linearRampToValueAtTime(1, t + 2 * X); if (!tail) { k.setValueAtTime(1, Math.max(t + 2 * X, stop - 2 * X)); k.linearRampToValueAtTime(0, Math.max(t + 2 * X, stop)); } n.start(t, Math.max(0, off - c[i] + MARGIN + s.off)); if (!tail) n.stop(stop + .01); const e = { n, g }; this.nodes.add(e); n.onended = () => { g.disconnect(); this.nodes.delete(e); }; }
  }
  next(kind, min = .06) { const t = this.ctx.currentTime + min, a = this.m[kind], x = this.time(t), i = under(a, x) + 1; return i < a.length ? t + a[i] - x : t; }
  mix(v, at, tau) { for (const s in v) this.g[s].gain.setTargetAtTime(v[s], at, tau); }
  end(at, dur) { if (this.dead) return; this.dead = true; const g = this.out.gain, n = Math.max(at, this.ctx.currentTime); g.cancelScheduledValues(n); g.setTargetAtTime(0, n, dur / 4); setTimeout(() => { for (const e of this.nodes) { try { e.n.stop(); } catch {} } this.out.disconnect(); }, Math.max(0, (n - this.ctx.currentTime + dur * 1.6) * 1000)); }
}

export class Score extends EventTarget {
  constructor(ctx, dest, base) {
    super(); this.ctx = ctx; this.lib = new Library(ctx, base); this.lp = ctx.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 20000; this.lp.Q.value = .3; this.out = ctx.createGain(); this.lp.connect(this.out); this.out.connect(dest);
    this.map = 'shinko'; this.state = null; this.deck = null; this.x = .35; this.heard = {}; this.lvl = -1; this.token = 0; try { this.heard = JSON.parse(localStorage.getItem('nd.music') || '{}'); } catch {}
    this.timer = setInterval(() => this._tick(), 220);
  }
  setMap(id) { this.map = id; if (this.state === 'play' || this.state === 'countdown') this.preload(id); }
  /** the piece the next race on this map will use, and its first seconds */
  async preload(id = this.map) { await this.lib.index; const t = this._pick(id), m = await this.lib.track(t), i = under(m.cuts, m.entry + .001); await this.lib.chunk(t, i); return t; }
  _ids(role, map) { return (this.lib.list || []).filter(t => t.role === role && (role !== 'race' || t.maps.includes(map))).map(t => t.id); }
  /* rotation: the pieces of a map take turns, also between sessions */
  _pick(map) { let l = this._ids('race', map); if (!l.length) l = this._ids('race', 'shinko'); return l[(l.indexOf(this.heard[map]) + 1) % l.length]; }
  _mark(key, id) { this.heard[key] = id; try { localStorage.setItem('nd.music', JSON.stringify(this.heard)); } catch {} }

  play(state) {
    state = LOOKUP[state] || state; if (state === this.state) return; const was = this.state; this.state = state;
    const t = this.ctx.currentTime, muf = state === 'pause'; this.lp.frequency.cancelScheduledValues(t); this.lp.frequency.setTargetAtTime(muf ? 420 : 20000, t, muf ? .08 : .12); this.out.gain.setTargetAtTime(muf ? .55 : 1, t, .1);
    if (muf) { this.held = was; return; } if (was === 'pause' && state === this.held) return;
    if (was === 'opening' && state === 'home') { this.state = 'opening'; return; } // the theme finishes, then hands over by itself
    this._go(state).catch(e => { if (!this.warned) console.warn('music', e.message); this.warned = true; });
  }
  async _go(state, seamless) {
    const tk = ++this.token; await this.lib.index; let id, from = 0;
    if (state === 'play') { id = this._pick(this.map); } else { const l = this._ids(state === 'photo' ? 'home' : state, null); if (!l.length) return; id = l[(l.indexOf(this.heard[state]) + 1) % l.length]; }
    if (state === 'countdown') this.preload().catch(() => {});
    const m = await this.lib.track(id); if (state === 'play' && !seamless) from = m.entry; await this.lib.chunk(id, under(m.cuts, from + .001)); if (tk !== this.token) return;
    const c = this.ctx, d = this.deck, now = c.currentTime + .05; let at = now, out = .5, fade = .02;
    if (seamless) { at = Math.max(now, seamless); out = 2; }
    else if (d && state !== 'play' && state !== 'victory' && state !== 'defeat') { const b = d.next('bars', .12); at = b - now < 2.6 ? b : d.next('beats', .12); out = state === 'countdown' ? .8 : 1.8; fade = state === 'countdown' ? .05 : .5; }
    else if (d) { out = state === 'play' ? .35 : .9; fade = .015; }
    const n = new Deck(this.lib, c, this.lp, m, state === 'play' ? this._levels(this.x) : null).start(at, from, fade); if (d) d.end(at, out); this.deck = n; this.lvl = -1; this._mark(state === 'play' ? this.map : state, id);
    if (state !== 'countdown') this._emit(m, at);
  }
  _emit(m, at) { setTimeout(() => this.dispatchEvent(new CustomEvent('nowplaying', { detail: { title: m.title, map: this.map, id: m.id } })), Math.max(0, (at - this.ctx.currentTime) * 1000)); }
  stop(s = 1.2) { this.token++; this.state = null; this.deck?.end(this.ctx.currentTime, s); this.deck = null; }

  /** drift scorer state, speed in m/s, {pos, total} in a race */
  drift(st, speed = 0, race) {
    const v = sm(speed, 6, 48), a = st?.active ? 1 : 0, combo = sm((st?.mult || 1) - 1, 0, 4), flow = clamp(st?.flow || 0, 0, 1), place = race?.total > 1 ? 1 - (race.pos - 1) / (race.total - 1) : .5;
    this.want = clamp(.12 + .34 * v + .16 * a + .34 * Math.max(combo, flow * .8) + .1 * (place - .5) + (race?.pos === 1 && race.total > 1 ? .06 : 0), 0, 1);
  }
  intensity(x) { this.want = clamp(x, 0, 1); }
  /* the tune is never taken away, only stepped back; the top layer is earned */
  _levels(x) { return { bed: 1, rhythm: .5 + .5 * sm(x, .1, .4), lead: .62 + .38 * sm(x, .2, .5), high: sm(x, .42, .72), mix: 1 }; }
  _tick() {
    const d = this.deck; if (!d) return; d.pump(); const c = this.ctx, now = c.currentTime;
    if (this.state === 'play' && this.want != null) {
      this.x += (this.want - this.x) * (this.want > this.x ? .12 : .025); const step = Math.round(this.x * 8) / 8, bar = under(d.m.bars, d.time(now + .23));
      // decide once per bar, just before the line; rise at once, step down only every second bar
      if (bar !== this.bar && bar !== under(d.m.bars, d.time(now))) { this.bar = bar; if (step > this.lvl || (step < this.lvl && bar % 2 === 0)) { const up = step > this.lvl; this.lvl = step; d.mix(this._levels(step), d.next('bars', 0), up ? .04 : .35); } }
    }
    if (d.ends < now + 3.2 && !d.handing) {
      d.handing = true; const st = this.state, at = Math.max(now + .3, d.ends - .6), next = st === 'opening' ? 'home' : st === 'victory' || st === 'defeat' ? 'results' : st;
      if (next && next !== 'pause') { this.state = next; this._go(next, at).catch(() => {}); } else d.handing = false;
    }
  }
  /** what is sounding: for chimes in key and lights on the beat */
  get now() {
    const d = this.deck; if (!d) return null; const t = d.time(), h = d.m.harmony, b = d.m.beats, i = under(b, t), k = h.length ? h[under(this._ht?.m === d.m ? this._ht.t : (this._ht = { m: d.m, t: h.map(q => q[0]) }).t, t)] : null, len = (b[i + 1] ?? b[i] + .5) - b[i];
    return { title: d.m.title, id: d.m.id, key: k?.[1] || '', bpm: Math.round(60 / Math.max(.2, len)), chordPcs: k?.[2] || [], beatPhase: clamp((t - b[i]) / len, 0, 1), beat: i, bar: under(d.m.bars, t) };
  }
  dispose() { clearInterval(this.timer); this.stop(.05); }
}
