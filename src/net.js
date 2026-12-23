// Multiplayer client. Runs in browsers and in Node 22+ (global WebSocket).
// Every time given to the game (countdown `at`, sample(now), race.at...) is in local performance.now() milliseconds.
import {
  PROTOCOL, EXT, DEFAULT_CAR, DEFAULT_MAP, STATE_HZ, STATE_SIZE, STATE_SIZE2, T_STATE, T_STATE2, T_SNAP, T_SNAP2, SNAP_HEAD, SNAP_ENTRY, SNAP_ENTRY2, newState, writeBody, readBody,
} from '../server/protocol.js';

const TAU = Math.PI * 2, STEP = 1000 / STATE_HZ;
const RING = 32;                       // about one second of history
const MIN_DELAY = 70, MAX_DELAY = 450;
const EXTRA_LINEAR = 150, EXTRA_CAP = 300; // ms of extrapolation: linear up to the first, easing to a stop at the second
const BLEND = 0.12;                    // s, time constant for folding a prediction error back in
const SNAP_DIST = 8;                   // m, larger errors jump instead of sliding
const wrap = a => a - TAU * Math.round(a / TAU);
const lerp = (a, b, u) => a + (b - a) * u;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;

/** Jitter buffer and interpolator for one remote car. Times are server-clock ms. No allocation after construction. */
export class RemoteTrack {
  constructor() {
    this.ring = Array.from({ length: RING }, newState); // sorted by t, the newest `n` are at the end
    this.n = 0; this.delay = 100; this.target = 100;
    this.ages = new Float64Array(48); this.sorted = new Float64Array(48); this.ageN = 0; this.ageI = 0;
    this.lastRt = NaN; this.lastNow = NaN; this.extrapolating = false; this.lastNewest = 0;
    this.pose = { x: 0, y: 0, z: 0, h: 0 };
    this.ex = this.ey = this.ez = this.eh = 0;
  }

  get newest() { return this.ring[RING - 1]; }

  /** Returns a state object to fill, already sorted into place for time t, or null for a duplicate or too-old one. */
  slot(t) {
    const r = this.ring;
    let i = RING - 1;
    while (i >= RING - this.n && r[i].t > t) i--;
    if (i >= RING - this.n && r[i].t === t) return null;
    if (i < 0) return null;
    const s = r[0]; // recycle the oldest
    for (let k = 0; k < i; k++) r[k] = r[k + 1];
    r[i] = s; s.t = t;
    if (this.n < RING) this.n++;
    return s;
  }

  /** Record how old a state was on arrival (sender uplink + batching + our downlink) and retune the delay. */
  arrived(age) {
    this.ages[this.ageI] = age; this.ageI = (this.ageI + 1) % this.ages.length;
    if (this.ageN < this.ages.length) this.ageN++;
    if (this.ageN < 6 || this.ageI % 8 === 0) {
      const n = this.ageN;
      for (let i = 0; i < this.sorted.length; i++) this.sorted[i] = i < n ? this.ages[i] : Infinity;
      this.sorted.sort();
      this.target = clamp(this.sorted[Math.floor((n - 1) * 0.95)] + STEP + 4, MIN_DELAY, MAX_DELAY);
      if (n < 4) this.delay = Math.max(this.target, 100);
    }
  }

  /** Write the pose at server time `now` into out. Returns false when there is nothing to show yet. */
  sample(now, out) {
    if (!this.n) return false;
    const dt = this.lastNow === this.lastNow ? clamp(now - this.lastNow, 0, 250) : 0;
    this.lastNow = now;
    // Playback runs at most 10% slow or 4% fast while the delay adapts: invisible, unlike a jump.
    this.delay += clamp(this.target - this.delay, -0.04 * dt, 0.1 * dt);
    const rt = now - this.delay, pose = this.pose;

    if (this.extrapolating && this.newest.t !== this.lastNewest) {
      const px = pose.x, py = pose.y, pz = pose.z, ph = pose.h;
      this.eval(this.lastRt, out);
      this.ex = px - out.x; this.ey = py - out.y; this.ez = pz - out.z; this.eh = wrap(ph - out.h);
      if (Math.hypot(this.ex, this.ez) > SNAP_DIST) this.ex = this.ey = this.ez = this.eh = 0;
    }
    this.eval(rt, out);
    const k = Math.exp(-dt / 1000 / BLEND);
    this.ex *= k; this.ey *= k; this.ez *= k; this.eh *= k;
    out.x += this.ex; out.y += this.ey; out.z += this.ez; out.h = wrap(out.h + this.eh);
    pose.x = out.x; pose.y = out.y; pose.z = out.z; pose.h = out.h;
    this.lastRt = rt; this.lastNewest = this.newest.t; this.extrapolating = rt > this.newest.t;
    out.speed = Math.hypot(out.vx, out.vz);
    out.delay = this.delay;
    out.stale = now - this.newest.t > 1500;
    return true;
  }

  eval(rt, out) {
    const r = this.ring, first = RING - this.n;
    let i = RING - 1;
    while (i > first && r[i].t > rt) i--;
    const a = r[i];
    if (i === RING - 1) return this.extrapolate(a, rt - a.t, out);
    const b = r[i + 1], span = b.t - a.t;
    if (rt <= a.t) return this.mix(a, a, 0, out);
    let u = (rt - a.t) / span;
    const dx = b.x - a.x, dz = b.z - a.z, T = span / 1000;
    const reach = (Math.hypot(a.vx, a.vz) + Math.hypot(b.vx, b.vz)) * T + 5;
    if (a.tp !== b.tp || dx * dx + dz * dz > reach * reach) return this.mix(a, a, 0, out); // teleport: hold, then cut
    this.mix(a, b, u, out);
    // Cubic Hermite with the real velocities as tangents
    const u2 = u * u, u3 = u2 * u, h1 = 3 * u2 - 2 * u3, m0 = (u3 - 2 * u2 + u) * T, m1 = (u3 - u2) * T;
    out.x = a.x + dx * h1 + a.vx * m0 + b.vx * m1;
    out.z = a.z + dz * h1 + a.vz * m0 + b.vz * m1;
    // Height has no velocity on the wire: tangents come from the neighbouring samples, so crests stay round
    const dy = b.y - a.y, p = i > first ? r[i - 1] : null, n = i + 2 < RING ? r[i + 2] : null;
    const s0 = p && p.tp === a.tp && b.t - p.t < 400 ? (b.y - p.y) / (b.t - p.t) * span : dy, s1 = n && n.tp === b.tp && n.t - a.t < 400 ? (n.y - a.y) / (n.t - a.t) * span : dy;
    out.y = a.y + dy * h1 + s0 * (u3 - 2 * u2 + u) + s1 * (u3 - u2);
  }

  extrapolate(a, d, out) {
    this.mix(a, a, 0, out);
    if (d <= 0) return;
    const soft = EXTRA_CAP - EXTRA_LINEAR;
    const over = d > EXTRA_LINEAR ? Math.exp(-(d - EXTRA_LINEAR) / soft) : 1;
    const e = (d > EXTRA_LINEAR ? EXTRA_LINEAR + soft * (1 - over) : d) / 1000;
    let w = 0, ax = 0, az = 0, vy = 0;
    if (this.n > 1) {
      const p = this.ring[RING - 2], T = (a.t - p.t) / 1000;
      if (T > 0.01 && T < 0.25 && p.tp === a.tp) {
        w = clamp(wrap(a.h - p.h) / T, -5, 5);
        vy = clamp((a.y - p.y) / T, -20, 20);
        ax = clamp((a.vx - p.vx) / T, -15, 15); az = clamp((a.vz - p.vz) / T, -15, 15);
      }
    }
    const e2 = Math.min(e, EXTRA_LINEAR / 1000); // acceleration is only trustworthy briefly
    out.x += a.vx * e + ax * e2 * (e - e2 / 2); out.z += a.vz * e + az * e2 * (e - e2 / 2);
    out.h = wrap(a.h + w * e); out.y = a.y + vy * e;
    out.vx = (a.vx + ax * e2) * over; out.vz = (a.vz + az * e2) * over;
    out.omegaF *= over; out.omegaR *= over;
    for (let k = 0; k < 4; k++) out.skid[k] *= over;
  }

  mix(a, b, u, o) {
    o.x = lerp(a.x, b.x, u); o.y = lerp(a.y, b.y, u); o.z = lerp(a.z, b.z, u);
    o.h = wrap(a.h + wrap(b.h - a.h) * u);
    o.vx = lerp(a.vx, b.vx, u); o.vz = lerp(a.vz, b.vz, u);
    o.slip = a.slip + wrap(b.slip - a.slip) * u;
    o.steerAngle = lerp(a.steerAngle, b.steerAngle, u);
    o.pitch = lerp(a.pitch, b.pitch, u); o.roll = lerp(a.roll, b.roll, u);
    o.rpm = lerp(a.rpm, b.rpm, u); o.throttle = lerp(a.throttle, b.throttle, u); o.brake = lerp(a.brake, b.brake, u);
    o.omegaF = lerp(a.omegaF, b.omegaF, u); o.omegaR = lerp(a.omegaR, b.omegaR, u); o.nitro = lerp(a.nitro, b.nitro, u);
    for (let k = 0; k < 4; k++) o.skid[k] = lerp(a.skid[k], b.skid[k], u);
    o.gear = a.gear; o.nitroActive = a.nitroActive; o.handbrake = a.handbrake; o.drifting = a.drifting; o.score = b.score;
  }
}

/** NTP-style clock: offset = server - local, taken from the lowest-latency recent exchanges and slewed, not stepped. */
export class ClockSync {
  constructor() { this.reset(); }
  reset() { this.offset = 0; this.rtt = 0; this.count = 0; this.samples = []; }
  seed(local, server) { if (!this.count) this.offset = server - local; }
  add(sent, received, server) {
    const rtt = received - sent;
    if (!(rtt >= 0)) return;
    this.samples.push({ rtt, offset: server - (sent + received) / 2 });
    if (this.samples.length > 16) this.samples.shift();
    this.rtt = this.count ? this.rtt + (rtt - this.rtt) * 0.2 : rtt;
    let best = this.samples[0];
    for (const s of this.samples) if (s.rtt <= best.rtt) best = s;
    const err = best.offset - this.offset;
    this.offset += this.count < 6 || Math.abs(err) > 250 ? err : err * 0.2;
    this.count++;
  }
}

export function defaultUrl(loc = globalThis.location) {
  return loc?.host ? `${loc.protocol === 'https:' ? 'wss' : 'ws'}://${loc.host}/ws` : 'ws://localhost:8787/ws';
}

/**
 * Events (all CustomEvent, payload in e.detail):
 *  'room' room|null          joined/left, or code, host or race state changed
 *  'players' player[]        anything about any player changed
 *  'chat' {id,name,text,me}
 *  'countdown' {at,laps,mode,duration}   'race' {state:'lobby'|'countdown'|'racing'|'results',at,laps,mode,duration,deadline}
 *  'finish' {id,name,time,pos}   'results' {mode,rows:[{pos,id,slot,name,car,time,score,dnf,me}],until}
 *  'map' {id, me}   the room's map: on joining, and whenever the host changes it (me = you are the host)
 *  'scores' [{id,name,score,me}] sorted   'host' {id,me}
 *  'reconnecting' {}   'reconnected' {}   'error' {code,msg,re}   'closed' {reason}
 */
export class Net extends EventTarget {
  /** opts.WebSocket replaces the socket class (used by tests to simulate bad networks). */
  constructor(opts = {}) {
    super();
    this.WS = opts.WebSocket || globalThis.WebSocket;
    this.cars = opts.cars ? new Set(opts.cars) : null; // ids this build has; others are shown as the default car
    this._ext = false; this._loading = false;
    this.url = opts.url || null;
    this.ws = null; this.status = 'offline'; // offline | connecting | online | reconnecting
    this.id = 0; this.room = null; this.players = [];
    this.clock = new ClockSync();
    this._token = null; this._epoch = null; this._resumeMs = 10_000; this._connecting = null; this._pending = null; this._reqN = 0; this._finish = null;
    this._timers = new Set(); this._tracks = new Map(); this._out = new Map(); this._byId = new Map();
    this._buf = new ArrayBuffer(STATE_SIZE2); this._dv = new DataView(this._buf); this._bytes = new Uint8Array(this._buf, 0, STATE_SIZE); this._bytes2 = new Uint8Array(this._buf);
    this._tx = newState(); this._nextSend = 0; this._lastT = 0; this._score = 0; this._tp = 0; this._scoreTimer = 0;
    this._pingTimer = 0; this._unanswered = 0;
  }

  get ping() { return Math.round(this.clock.rtt); }
  get connected() { return this.status === 'online'; }
  get isHost() { return !!this.room && this.room.hostId === this.id; }
  get me() { return this._byId.get(this.id) || null; }
  /** Grid slot 0..7, unique in the room; -1 outside a room. */
  get slot() { return this.me ? this.me.slot : -1; }
  serverNow(now = performance.now()) { return now + this.clock.offset; }
  toLocal(server) { return server - this.clock.offset; }

  // ---- connection -------------------------------------------------------
  connect(url) {
    if (url) this.url = url;
    if (this.status === 'online') return Promise.resolve(this);
    if (this._connecting) return this._connecting;
    this.status = 'connecting';
    const p = this._open(null).catch(err => { this._drop('unreachable', false); throw err; }).finally(() => { if (this._connecting === p) this._connecting = null; });
    p.catch(() => {}); // callers that ignore the promise get the 'closed' event instead
    return this._connecting = p;
  }

  /** Leave the room and close the socket. */
  disconnect() { this.leave(); this._drop('disconnected', false); }

  _open(resume) {
    return new Promise((ok, fail) => {
      let ws;
      try { ws = new this.WS(this.url || import.meta.env?.VITE_NET_URL || defaultUrl()); } catch (err) { return fail(err); }
      this.ws?.close(); this.ws = ws;
      ws.binaryType = 'arraybuffer';
      const timer = this._after(6000, () => { ws.close(); fail(new Error('Connection timed out')); });
      ws.onopen = () => { if (this.ws === ws) this._send({ t: 'hello', v: PROTOCOL, x: EXT, ...(resume && { resume }) }); };
      ws.onmessage = e => {
        if (this.ws !== ws) return;
        this._unanswered = 0;
        if (typeof e.data !== 'string') return this._snapshot(e.data);
        let m;
        try { m = JSON.parse(e.data); } catch { return; }
        if (m.t === 'welcome') {
          this._cancel(timer); this._ext = m.x >= EXT;
          if (this._epoch !== m.epoch) { this.clock.reset(); this._epoch = m.epoch; this._lastT = 0; }
          this.clock.seed(performance.now(), m.now);
          this._resumeMs = m.resumeMs;
          this.status = 'online';
          this._startPings();
          ok(this);
          if (resume && !m.resumed) this._lost('expired'); // the seat is gone, but the connection is fine
          return;
        }
        this._message(m);
      };
      ws.onerror = () => { this._cancel(timer); fail(new Error('Could not connect to the game server')); }; // Node 22 fires no 'close' for a refused connection; a no-op once open
      ws.onclose = e => {
        this._cancel(timer);
        fail(new Error('Could not connect to the game server'));
        if (this.ws !== ws) return;
        this.ws = null;
        if (this.status !== 'online') return; // connect() / _retry() handle it
        const fatal = e.code === 1008 || e.code === 1002;
        if (this.room && this._token && !fatal) this._retry(); else this._drop(e.reason || 'connection lost', true);
      };
    });
  }

  async _retry() {
    this.status = 'reconnecting';
    this._stopPings();
    this._fail('connection lost');
    this._emit('reconnecting', {});
    const until = performance.now() + this._resumeMs + 2000;
    for (let wait = 150; this.status === 'reconnecting'; wait = Math.min(2000, wait * 1.8)) {
      await new Promise(ok => this._after(wait * (0.75 + Math.random() * 0.5), ok));
      if (this.status !== 'reconnecting') return;
      try { await this._open(this._token); return; } catch { /* next attempt */ }
      if (performance.now() > until) return this._drop('connection lost', true);
    }
  }

  /** The room is gone from our point of view. */
  _lost(reason) { this._clearRoom(); this._emit('room', null); this._emit('players', this.players); this._emit('closed', { reason }); }

  _drop(reason, wasOpen) {
    const had = this.status !== 'offline', inRoom = !!this.room, ws = this.ws;
    this.status = 'offline'; this.ws = null;
    this._stopPings();
    for (const t of this._timers) clearTimeout(t);
    this._timers.clear();
    try { ws?.close(); } catch { /* already closed */ }
    this._fail(reason);
    this._clearRoom();
    if (inRoom) { this._emit('room', null); this._emit('players', this.players); }
    if (had || wasOpen) this._emit('closed', { reason });
  }

  _after(ms, fn) { const t = setTimeout(() => { this._timers.delete(t); fn(); }, ms); this._timers.add(t); return t; }
  _cancel(t) { clearTimeout(t); this._timers.delete(t); }
  _emit(type, detail) { this.dispatchEvent(new CustomEvent(type, { detail })); }
  _send(m) { if (this.ws?.readyState !== 1) return false; this.ws.send(JSON.stringify(m)); return true; }

  _startPings() {
    this._stopPings();
    let n = 0;
    const beat = () => {
      // Counted in pings rather than time, so a throttled background tab does not disconnect itself.
      if (++this._unanswered > 8) { const ws = this.ws; this._unanswered = 0; ws?.close(); ws?.onclose?.({ code: 1006, reason: '' }); return; }
      this._send({ t: 'ping', c: performance.now() });
      this._pingTimer = setTimeout(beat, ++n < 8 ? 50 : 1000);
    };
    beat();
  }
  _stopPings() { clearTimeout(this._pingTimer); this._unanswered = 0; }

  // ---- rooms ------------------------------------------------------------
  /** The room's map id ('shinko' when the server predates maps); null outside a room. */
  get map() { return this.room ? this.room.map ?? DEFAULT_MAP : null; }
  /** profile {name, car, look, map?, public?}. `map` is used when a new room is opened. Resolves to the room. */
  createRoom(profile) { return this._enter({ ...profile, t: 'create' }); }
  joinRoom(code, profile) { return this._enter({ ...profile, t: 'join', code }); }
  quickMatch(profile) { return this._enter({ ...profile, t: 'quick' }); }

  _enter(msg) {
    this._fail('superseded');
    const req = { n: msg.n = ++this._reqN }; // echoed by the server, so a superseded reply is not mistaken for this one
    const p = new Promise((ok, fail) => { req.ok = ok; req.fail = fail; });
    p.catch(() => {}); // failures are also reported through 'error'
    this._pending = req;
    req.timer = setTimeout(() => { if (this._pending === req) { this._fail('timed out'); this._send({ t: 'leave' }); } }, 10_000);
    this.connect().then(() => { if (this._pending === req) this._send(msg); }, () => {}); // _drop already failed the request
    return p;
  }
  _fail(reason, code) {
    const r = this._pending;
    if (!r) return;
    this._pending = null; clearTimeout(r.timer);
    r.fail(Object.assign(new Error(reason), { code }));
  }

  leave() {
    const pending = !!this._pending;
    this._fail('left');
    if (!this.room && !pending) return;
    this._send({ t: 'leave' });
    if (!this.room) return;
    this._clearRoom();
    if (this.status === 'reconnecting') this._drop('left', false);
    this._emit('room', null); this._emit('players', this.players);
  }

  _clearRoom() {
    this.room = null; this.players = []; this.id = 0; this._token = null; this._score = 0; this._finish = null;
    this._cancel(this._scoreTimer); this._scoreTimer = 0;
    this._byId.clear(); this._tracks.clear(); this._out.clear();
  }

  setLook(look) { return this._send({ t: 'look', look }); }
  setCar(car) { return this._send({ t: 'car', car }); }
  /** Host only, in the lobby. Everyone, the host included, then gets a 'map' event. */
  setMap(map) { return this._send({ t: 'map', map }); }
  /** Tell the room this client is busy loading a map; the host cannot start until it is done. */
  loading(v) { this._loading = !!v; return this._send({ t: 'loading', v: !!v }); }
  chat(text) { return this._send({ t: 'chat', text: String(text).slice(0, 400) }); }
  ready(v = true) { return this._send({ t: 'ready', v: !!v }); }
  /** Host only. opts {laps, mode:'race'|'drift', duration ms (drift)} */
  startRace(opts = {}) { return this._send({ laps: opts.laps, mode: opts.mode, duration: opts.duration, t: 'start' }); }
  /** Host only: end the race or results screen now. */
  backToLobby() { return this._send({ t: 'lobby' }); }
  /** time: race time in ms since the countdown's `at`. Omit it to let the server clock decide. */
  finish(time) {
    this._finish = { t: 'finish', time }; // kept so that finishing during a connection drop still counts
    return this._send(this._finish);
  }
  /** Total drift score. It rides on sendState; the JSON copy covers players who are not sending states. */
  score(n) {
    n = Number.isFinite(n) ? Math.max(0, Math.round(n)) : 0;
    if (n === this._score) return;
    this._score = n;
    this._scoreTimer ||= this._after(400, () => { this._scoreTimer = 0; if (this.room) this._send({ t: 'score', n: this._score }); });
  }
  /** Players sorted by live score. Allocates: call it a few times a second, not per frame. */
  leaderboard() {
    return this.players.map(p => ({ id: p.id, name: p.name, score: p.me ? this._score : this._out.get(p.id)?.score ?? p.score, me: p.me })).sort((a, b) => b.score - a.score);
  }
  /** Call after resetting the car so that others see a cut and not a slide. */
  teleported() { this._tp ^= 1; }

  // ---- incoming ---------------------------------------------------------
  _message(m) {
    if (m.t === 'pong') return this.clock.add(m.c, performance.now(), m.s);
    if (m.t === 'error') {
      if (m.re === 'create' || m.re === 'join' || m.re === 'quick') {
        if (this._pending?.n !== m.n) return;
        this._fail(m.msg, m.code);
      }
      return this._emit('error', { code: m.code, msg: m.msg, re: m.re });
    }
    if (m.t === 'joined') {
      if (!m.resumed && this._pending?.n !== m.n) return; // abandoned or superseded
      if (!m.resumed) this._clearRoom();
      this.id = m.id; this._token = m.token;
      const before = this.room?.race.state;
      this._setRoom(m.room);
      const req = this._pending;
      if (req && !m.resumed) { this._pending = null; clearTimeout(req.timer); req.ok(this.room); }
      if (this.room && this._loading !== !!this.me?.loading) this.loading(this._loading); // said before joining, or lost while away
      if (m.resumed) {
        if (this._finish && this.room.race.state === 'racing' && this.me?.time === null) this._send(this._finish);
        this._emit('reconnected', {});
      }
      if (this.room && this.room.race.state !== (before ?? 'lobby')) this._race(this.room.race); // changed while away, or joined mid-race
      return;
    }
    if (!this.room || (m.code ?? m.room?.code) !== this.room.code) return; // in flight from a room we have left
    switch (m.t) {
      case 'room': return this._setRoom(m.room);
      case 'chat': return this._emit('chat', { id: m.id, name: m.name, text: m.text, me: m.id === this.id });
      case 'race': { const { t, code, ...race } = m; return this._race(this.room.race = this._localRace(race)); }
      case 'finish': return this._emit('finish', { id: m.id, name: m.name, time: m.time, pos: m.pos, me: m.id === this.id });
      case 'results':
        for (const r of m.rows) r.me = r.id === this.id;
        return this._emit('results', { mode: m.mode, rows: m.rows, until: this.toLocal(m.until) });
      case 'scores':
        for (const [id, n] of m.s) { const p = this._byId.get(id); if (p) p.score = n; }
        return this._emit('scores', this.leaderboard());
    }
  }

  _localRace(r) {
    if (r.at) { r.atServer = r.at; r.at = this.toLocal(r.at); }
    if (r.deadline) r.deadline = this.toLocal(r.deadline);
    return r;
  }

  _race(race) {
    if (race.state === 'countdown') { this._score = 0; this._finish = null; this._emit('countdown', race); }
    this._emit('race', race);
  }

  _setRoom(room) {
    const old = this.room;
    room.race = this._localRace(room.race);
    this._byId.clear();
    for (const p of room.players) { p.me = p.id === this.id; p.isHost = p.id === room.hostId; if (this.cars && !this.cars.has(p.car)) p.car = this.cars.has(DEFAULT_CAR) ? DEFAULT_CAR : [...this.cars][0]; this._byId.set(p.id, p); }
    for (const id of this._tracks.keys()) if (!this._byId.has(id)) { this._tracks.delete(id); this._out.delete(id); }
    for (const [id, o] of this._out) this._describe(o, this._byId.get(id));
    this.room = room; this.players = room.players;
    if (!old || old.hostId !== room.hostId || old.race.state !== room.race.state) this._emit('room', room);
    if (this.room !== room) return; // a listener left
    if (old && old.hostId !== room.hostId) this._emit('host', { id: room.hostId, me: room.hostId === this.id });
    if (!old || (old.map ?? DEFAULT_MAP) !== (room.map ?? DEFAULT_MAP)) { this._emit('map', { id: room.map ?? DEFAULT_MAP, me: room.hostId === this.id }); if (this.room !== room) return; }
    this._emit('players', this.players);
  }

  _describe(o, p) { o.name = p.name; o.car = p.car; o.look = p.look; o.slot = p.slot; o.connected = p.connected; }

  _snapshot(data) {
    if (!this.room || data.byteLength < SNAP_HEAD) return;
    const dv = new DataView(data);
    const n = dv.getUint8(1), t = dv.getFloat64(2, true);
    const ext = dv.getUint8(0) === T_SNAP2, size = ext ? SNAP_ENTRY2 : SNAP_ENTRY;
    if ((!ext && dv.getUint8(0) !== T_SNAP) || data.byteLength !== SNAP_HEAD + n * size) return;
    const now = this.serverNow();
    for (let i = 0, o = SNAP_HEAD; i < n; i++, o += size) {
      const id = dv.getUint8(o);
      if (id === this.id || !this._byId.has(id)) continue;
      let track = this._tracks.get(id);
      if (!track) this._tracks.set(id, track = new RemoteTrack());
      const st = t - dv.getInt16(o + 1, true) / 10;
      const s = track.slot(st);
      if (!s) continue;
      readBody(dv, o + 3, s, ext);
      track.arrived(now - st);
    }
  }

  // ---- per frame --------------------------------------------------------
  /**
   * Call every frame; it sends at 30 Hz. `v` is a sim Vehicle (or any object with the same fields).
   * extras {score, nitroActive, handbrake, drifting, teleport, time}
   */
  sendState(v, extras) {
    const now = extras?.time ?? performance.now();
    if (extras?.teleport) this._tp ^= 1;
    if (extras?.score !== undefined) this.score(extras.score);
    if (!this.room || this.status !== 'online' || !this.clock.count || now < this._nextSend - 2) return false;
    this._nextSend = Math.max(this._nextSend + STEP, now);
    if (this.ws.bufferedAmount > 4096) return false; // congested: a newer state beats a longer queue
    const t = this.serverNow(now);
    if (t <= this._lastT) return false;
    this._lastT = t;
    const s = this._tx, w = v.wheels;
    s.x = v.x; s.y = v.y; s.z = v.z; s.h = v.h; s.vx = v.vx; s.vz = v.vz; s.slip = v.slip; s.steerAngle = v.steerAngle;
    s.pitch = v.pitch; s.roll = v.roll; s.rpm = v.rpm; s.throttle = v.throttle; s.brake = v.brake; s.nitro = v.nitro; s.gear = v.gear;
    if (w) {
      s.omegaF = (w[0].omega + w[1].omega) / 2; s.omegaR = (w[2].omega + w[3].omega) / 2;
      for (let i = 0; i < 4; i++) s.skid[i] = w[i].skid;
    } else {
      s.omegaF = v.omegaF; s.omegaR = v.omegaR;
      for (let i = 0; i < 4; i++) s.skid[i] = v.skid ? v.skid[i] : 0;
    }
    s.nitroActive = extras?.nitroActive ?? v.nitroActive; s.handbrake = extras?.handbrake ?? v.handbrake; s.drifting = extras?.drifting ?? v.drifting;
    s.tp = this._tp; s.score = this._score;
    this._dv.setUint8(0, this._ext ? T_STATE2 : T_STATE); this._dv.setFloat64(1, t, true); writeBody(this._dv, 9, s, this._ext);
    this.ws.send(this._ext ? this._bytes2 : this._bytes);
    return true;
  }

  /** Remote cars at local time `now`. The Map and the objects in it are reused: read them, do not keep or change them. */
  sample(now = performance.now()) {
    const t = this.serverNow(now);
    for (const [id, track] of this._tracks) {
      let o = this._out.get(id);
      if (!o) {
        o = newState(); o.id = id; o.speed = 0; o.delay = 0; o.stale = false;
        this._describe(o, this._byId.get(id));
        if (track.sample(t, o)) this._out.set(id, o);
      } else track.sample(t, o);
    }
    return this._out;
  }
}
