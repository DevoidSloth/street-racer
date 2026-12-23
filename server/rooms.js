import { randomBytes, randomInt } from 'node:crypto';
import {
  PROTOCOL, MAX_PLAYERS, MAX_SCORE, CODE_ALPHABET, CODE_RE, DEFAULT_CAR, DEFAULT_MAP, isId, EXT, T_STATE, T_SNAP, T_STATE2, T_SNAP2, BODY, BODY2, STATE_SIZE, STATE_SIZE2, SNAP_HEAD, SNAP_ENTRY, SNAP_ENTRY2,
  newState, readBody, writeBody, cleanName, cleanChat, cleanLook,
} from './protocol.js';

export const DEFAULTS = {
  tickMs: 1000 / 30,
  resumeMs: 10_000,       // how long a dropped player's seat is held
  heartbeatMs: 4_000,     // ws ping period; two missed periods = dead
  helloMs: 10_000,
  countdownMs: 4_500,
  finishGraceMs: 45_000,  // after the first finisher
  maxLoadMs: 60_000,      // a client stuck loading blocks the start no longer than this
  maxRaceMs: 12 * 60_000,
  minRaceMs: 5_000,       // a finish earlier than this is refused
  resultsMs: 15_000,
  maxRooms: 500,
  maxConnections: 2_000,
  maxPerIp: 64,
};
const QUEUE = 3;            // states kept per player between ticks (30 Hz clients beat against the 30 Hz tick)
const MAX_POS = 8000, MAX_SPEED = 150;
const MAX_STRIKES = 60;     // bad or over-rate messages, decaying at 5/s, before the socket is closed

class Bucket {
  constructor(rate, burst) { this.rate = rate / 1000; this.burst = burst; this.n = burst; this.t = 0; }
  take(now) {
    this.n = Math.min(this.burst, this.n + (now - this.t) * this.rate); this.t = now;
    if (this.n < 1) return false;
    this.n--; return true;
  }
}
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
const num = v => typeof v === 'number' && Number.isFinite(v);

class Player {
  constructor(id, slot, order, profile) {
    this.id = id; this.slot = slot; this.order = order; this.token = randomBytes(16).toString('base64url');
    this.name = profile.name; this.car = profile.car; this.look = profile.look;
    this.ready = false; this.loading = false; this.score = 0; this.conn = null; this.droppedAt = 0; this.racer = false; this.time = null;
    this.last = newState(); this.hasState = false; this.jumps = 0; this.outage = 0; this.outageUntil = 0;
    this.queue = Buffer.alloc(QUEUE * BODY2); this.qdv = new DataView(this.queue.buffer, this.queue.byteOffset, this.queue.length);
    this.qt = new Float64Array(QUEUE); this.qn = 0;
  }
}

class Room {
  constructor(hub, code, isPublic, map) {
    this.map = map;
    this.hub = hub; this.code = code; this.public = isPublic; this.players = new Map(); this.hostId = 0;
    this.state = 'lobby'; this.race = null; this.nextId = 1; this.order = 0; this.dirty = false; this.timer = 0; this.scoresAt = 0; this.scoresDirty = false;
  }

  add(profile) {
    while (this.players.has(this.nextId)) this.nextId = this.nextId % 255 + 1;
    const id = this.nextId; this.nextId = this.nextId % 255 + 1;
    let slot = 0;
    const list = [...this.players.values()];
    while (list.some(p => p.slot === slot)) slot++;
    const base = profile.name || `Racer ${slot + 1}`;
    let name = base;
    for (let i = 2; list.some(p => p.name.toLowerCase() === name.toLowerCase()); i++) name = `${[...base].slice(0, 13).join('')} ${i}`;
    const p = new Player(id, slot, this.order++, { ...profile, name });
    this.players.set(id, p);
    this.dirty = true;
    return p;
  }

  remove(p) {
    this.players.delete(p.id); this.dirty = true;
    if (p.conn) { p.conn.player = p.conn.room = null; p.conn = null; }
    this.hub.tokens.delete(p.token);
    if (!this.players.size) { this.hub.rooms.delete(this.code); return; }
    this.migrate();
  }

  /** The host must be a connected player whenever there is one; the longest-present player takes over. */
  migrate() {
    if (this.players.get(this.hostId)?.conn) return;
    let best = null;
    for (const p of this.players.values()) if (p.conn && (!best || p.order < best.order)) best = p;
    if (best && best.id !== this.hostId) { this.hostId = best.id; this.dirty = true; }
  }

  raceInfo() {
    const r = this.race;
    return { state: this.state, ...(r && { at: r.at, laps: r.laps, mode: r.mode, duration: r.duration, deadline: r.deadline || null }) };
  }

  info() {
    return {
      code: this.code, map: this.map, public: this.public, hostId: this.hostId, max: MAX_PLAYERS, race: this.raceInfo(),
      players: [...this.players.values()].sort((a, b) => a.slot - b.slot).map(p => ({
        id: p.id, slot: p.slot, name: p.name, car: p.car, look: p.look, ready: p.ready, loading: p.loading, score: p.score,
        connected: !!p.conn, racer: p.racer, time: p.time })),
    };
  }

  send(msg) {
    const s = JSON.stringify(msg);
    for (const p of this.players.values()) p.conn?.raw(s);
  }
  flush() { if (this.dirty) { this.dirty = false; this.send({ t: 'room', room: this.info() }); } }

  setState(state) {
    this.state = state; this.dirty = true;
    this.flush();
    this.send({ t: 'race', code: this.code, ...this.raceInfo() });
  }

  start(opts, now) {
    const mode = opts.mode === 'drift' ? 'drift' : 'race';
    this.race = {
      at: now + this.hub.cfg.countdownMs, mode,
      laps: Number.isInteger(opts.laps) ? clamp(opts.laps, 1, 20) : 3,
      duration: mode === 'drift' ? (num(opts.duration) ? clamp(Math.round(opts.duration), 10_000, 600_000) : 120_000) : null,
      deadline: 0, entries: new Map(),
    };
    for (const p of this.players.values()) {
      p.score = 0; p.time = null; p.racer = !!p.conn;
      if (p.racer) this.race.entries.set(p.id, p); // keeps leavers in the results as DNF
    }
    this.setState('countdown');
  }

  finish(p, time, now) {
    const r = this.race, elapsed = now - (r?.at ?? 0);
    if (this.state !== 'racing' || r.mode !== 'race' || !p.racer || p.time !== null || elapsed < this.hub.cfg.minRaceMs) return false;
    // Trust the client's own (sub-frame) time only when it agrees with the server clock.
    p.time = Math.round(num(time) && time <= elapsed + 250 && time >= elapsed - 1000 - (now < p.outageUntil ? p.outage : 0) ? time : elapsed);
    if (!r.deadline) r.deadline = now + this.hub.cfg.finishGraceMs;
    this.dirty = true;
    this.send({ t: 'finish', code: this.code, id: p.id, name: p.name, time: p.time, pos: [...r.entries.values()].filter(e => e.time !== null).length });
    return true;
  }

  endRace(now) {
    const r = this.race, drift = r.mode === 'drift';
    const gone = p => this.players.get(p.id) !== p;
    const rows = [...r.entries.values()].map(p => ({ id: p.id, slot: p.slot, name: p.name, car: p.car, time: p.time, score: p.score, dnf: drift ? gone(p) : p.time === null }));
    rows.sort((a, b) => a.dnf - b.dnf || (drift ? 0 : (a.time ?? Infinity) - (b.time ?? Infinity) || 0) || b.score - a.score);
    rows.forEach((row, i) => { row.pos = i + 1; });
    this.timer = now + this.hub.cfg.resultsMs;
    this.setState('results');
    this.send({ t: 'results', code: this.code, mode: r.mode, rows, until: this.timer });
  }

  toLobby() {
    this.race = null;
    for (const p of this.players.values()) { p.ready = false; p.racer = false; p.time = null; }
    this.setState('lobby');
  }

  tick(now) {
    for (const p of [...this.players.values()]) if (!p.conn && now - p.droppedAt > this.hub.cfg.resumeMs) this.remove(p);
    if (!this.players.size) return;
    const r = this.race;
    if (this.state === 'countdown' && now >= r.at) this.setState('racing');
    else if (this.state === 'racing') {
      const pending = [...r.entries.values()].some(p => p.time === null && this.players.get(p.id) === p);
      if (!pending || (r.deadline && now > r.deadline) || now > r.at + (r.duration ? r.duration + 400 : this.hub.cfg.maxRaceMs)) this.endRace(now);
    } else if (this.state === 'results' && now >= this.timer) this.toLobby();
    this.flush();
    if (this.scoresDirty && now >= this.scoresAt) {
      this.scoresDirty = false; this.scoresAt = now + 500;
      this.send({ t: 'scores', code: this.code, s: [...this.players.values()].map(p => [p.id, p.score]) });
    }
    this.snapshot(now);
  }

  snapshot(now) {
    let n = 0;
    for (const p of this.players.values()) n += p.qn;
    if (!n) return;
    let old = false, ext = false;
    for (const p of this.players.values()) if (p.conn) p.conn.ext ? ext = true : old = true;
    const a = ext && this.pack(now, n, true), b = old && this.pack(now, n, false);
    for (const p of this.players.values()) { p.qn = 0; p.conn?.binary(p.conn.ext ? a : b); }
  }

  pack(now, n, ext) {
    const size = ext ? BODY2 : BODY, buf = Buffer.allocUnsafe(SNAP_HEAD + n * (3 + size)); // fresh: ws may still hold the previous one
    const dv = new DataView(buf.buffer, buf.byteOffset, buf.length), s = this.hub.scratch;
    buf[0] = ext ? T_SNAP2 : T_SNAP; buf[1] = n; buf.writeDoubleLE(now, 2);
    let o = SNAP_HEAD;
    for (const p of this.players.values()) {
      for (let i = 0; i < p.qn; i++, o += 3 + size) {
        buf[o] = p.id; buf.writeInt16LE(clamp(Math.round((now - p.qt[i]) * 10), -32768, 32767), o + 1);
        if (ext) p.queue.copy(buf, o + 3, i * BODY2, (i + 1) * BODY2);
        else writeBody(dv, o + 3, readBody(p.qdv, i * BODY2, s, true));
      }
    }
    return buf;
  }
}

class Conn {
  constructor(hub, ws, ip) {
    this.hub = hub; this.ws = ws; this.ip = ip; this.room = null; this.player = null; this.hello = false; this.ext = false;
    this.openedAt = this.alive = hub.now(); this.strikes = 0; this.strikeT = this.openedAt;
    this.bState = new Bucket(40, 60); this.bJson = new Bucket(25, 50); this.bChat = new Bucket(1, 4); this.bJoin = new Bucket(1, 8); this.bLook = new Bucket(8, 16);
  }
  raw(s) {
    if (this.ws.readyState !== 1) return;
    if (this.ws.bufferedAmount > 1 << 20) return this.ws.terminate(); // hopelessly behind; it can resume
    this.ws.send(s);
  }
  send(msg) { this.raw(JSON.stringify(msg)); }
  binary(buf) { if (this.ws.readyState === 1 && this.ws.bufferedAmount < 32768) this.ws.send(buf); }
  error(code, msg, re, n) { this.send({ t: 'error', code, msg, re, n }); }
  strike(n = 1) {
    const now = this.hub.now();
    this.strikes = Math.max(0, this.strikes - (now - this.strikeT) * 0.005) + n; this.strikeT = now;
    if (this.strikes > MAX_STRIKES) this.ws.close(1008, 'too many bad messages');
  }
}

export class Hub {
  constructor(cfg = {}) {
    this.cfg = { ...DEFAULTS, ...cfg };
    this.rooms = new Map(); this.conns = new Set(); this.tokens = new Map(); this.ips = new Map();
    this.epoch = randomBytes(6).toString('hex'); // identifies this server's clock
    this.scratch = newState();
    let due = this.now(); // self-correcting: setInterval would round the period and drift below 30 Hz
    const loop = () => {
      this.tick();
      due = Math.max(due + this.cfg.tickMs, this.now() - this.cfg.tickMs);
      this.timer = setTimeout(loop, Math.max(1, Math.round(due - this.now())));
    };
    this.timer = setTimeout(loop, this.cfg.tickMs);
    this.beat = setInterval(() => this.heartbeat(), this.cfg.heartbeatMs);
  }
  now() { return performance.now(); }

  close() {
    clearTimeout(this.timer); clearInterval(this.beat);
    for (const c of this.conns) c.ws.terminate();
    this.rooms.clear(); this.tokens.clear();
  }

  tick() {
    const now = this.now();
    for (const room of this.rooms.values()) {
      try { room.tick(now); } catch (err) { console.error(`room ${room.code}`, err); }
    }
  }

  heartbeat() {
    const now = this.now();
    for (const c of this.conns) {
      if (now - c.alive > this.cfg.heartbeatMs * 2.5 || (!c.hello && now - c.openedAt > this.cfg.helloMs)) c.ws.terminate();
      else if (c.ws.readyState === 1) c.ws.ping();
    }
  }

  connect(ws, ip = '') {
    const used = this.ips.get(ip) || 0;
    if (this.conns.size >= this.cfg.maxConnections || used >= this.cfg.maxPerIp) { ws.on('error', () => {}); return ws.close(1013, 'server full'); }
    this.ips.set(ip, used + 1);
    const c = new Conn(this, ws, ip);
    this.conns.add(c);
    ws.on('pong', () => { c.alive = this.now(); });
    ws.on('error', () => {}); // 'close' follows
    ws.on('message', (data, isBinary) => {
      c.alive = this.now();
      if (ws.readyState !== 1) return;
      try { isBinary ? this.onState(c, data) : this.onJson(c, data); } catch (err) { console.error('message', err); c.strike(5); }
    });
    ws.on('close', () => {
      this.conns.delete(c);
      const n = this.ips.get(ip) - 1;
      if (n > 0) this.ips.set(ip, n); else this.ips.delete(ip);
      const { player, room } = c;
      if (!player) return;
      player.conn = null; player.droppedAt = this.now(); room.dirty = true; c.player = c.room = null;
      room.migrate();
    });
  }

  onState(c, data) {
    const now = this.now();
    if (!c.bState.take(now)) return c.strike(0.25);
    const ext = data[0] === T_STATE2;
    if (data.length !== (ext ? STATE_SIZE2 : STATE_SIZE) || (!ext && data[0] !== T_STATE)) return c.strike();
    const p = c.player, room = c.room;
    if (!p) return; // normal for packets in flight around leave()
    const dv = new DataView(data.buffer, data.byteOffset, data.length), t = dv.getFloat64(1, true);
    if (!Number.isFinite(t)) return c.strike();
    if (t > now + 250 || t < now - 2000 || t <= p.last.t) return;
    const s = readBody(dv, 9, this.scratch, ext), last = p.last;
    if (Math.abs(s.x) > MAX_POS || Math.abs(s.z) > MAX_POS) return c.strike();
    const sp = Math.hypot(s.vx, s.vz);
    if (sp > MAX_SPEED) { s.vx *= MAX_SPEED / sp; s.vz *= MAX_SPEED / sp; }
    if (p.hasState && s.tp === last.tp && Math.hypot(s.x - last.x, s.z - last.z) > MAX_SPEED * (t - last.t) / 1000 + 5) {
      // Impossible move without a declared teleport: ignore a glitch, but never freeze a player whose position really is there.
      if (++p.jumps < 8) return c.strike(0.5);
    }
    p.jumps = 0; p.hasState = true;
    this.setScore(room, p, s.score);
    s.score = p.score;
    last.t = t; last.x = s.x; last.z = s.z; last.tp = s.tp;
    if (p.qn === QUEUE) { p.queue.copyWithin(0, BODY2); p.qt.copyWithin(0, 1); p.qn--; }
    writeBody(p.qdv, p.qn * BODY2, s, true); p.qt[p.qn++] = t;
  }

  setScore(room, p, n) {
    if (room.state === 'countdown' || room.state === 'results') return; // stale scores from before the start / after the end
    n = Math.round(clamp(n, 0, MAX_SCORE));
    if (n !== p.score) { p.score = n; room.scoresDirty = true; }
  }

  onJson(c, data) {
    const now = this.now();
    if (!c.bJson.take(now)) return c.strike();
    let m;
    try { m = JSON.parse(data.toString()); } catch { return c.strike(5); }
    if (!m || typeof m !== 'object' || typeof m.t !== 'string') return c.strike(5);
    if (m.t === 'ping') return num(m.c) ? c.send({ t: 'pong', c: m.c, s: this.now() }) : c.strike();
    if (m.t === 'hello') return this.hello(c, m);
    if (!c.hello) return c.strike(5);
    const { room, player: p } = c;
    switch (m.t) {
      case 'create': case 'join': case 'quick': return this.enter(c, m, now);
      case 'leave': if (p) room.remove(p); return;
    }
    if (!['look', 'car', 'chat', 'ready', 'loading', 'map', 'start', 'lobby', 'finish', 'score'].includes(m.t)) return c.strike(5);
    if (!p) return; // raced with leave()
    switch (m.t) {
      case 'look':
        if (!m.look || typeof m.look !== 'object') return c.strike();
        if (!c.bLook.take(now)) return c.strike(0.25);
        p.look = cleanLook(m.look, p.look); room.dirty = true; return;
      case 'car':
        if (!isId(m.car)) return c.strike();
        if (!c.bLook.take(now)) return c.strike(0.25);
        if (p.racer && room.state !== 'results') return c.error('racing', 'Cannot change car during a race', 'car');
        p.car = m.car; room.dirty = true; return;
      case 'chat': {
        const text = cleanChat(m.text);
        if (!text) return c.strike(0.5);
        if (!c.bChat.take(now)) return c.error('chat-rate', 'You are chatting too fast', 'chat');
        return room.send({ t: 'chat', code: room.code, id: p.id, name: p.name, text });
      }
      case 'ready':
        if (typeof m.v !== 'boolean') return c.strike();
        if (p.ready !== m.v) { p.ready = m.v; room.dirty = true; }
        return;
      case 'loading': // a client is fetching the room's map; the host sees it and a start waits for nobody longer than maxLoadMs
        if (typeof m.v !== 'boolean') return c.strike();
        if (p.loading !== m.v) { p.loading = m.v; p.loadingAt = now; room.dirty = true; }
        return;
      case 'map':
        if (!isId(m.map)) return c.strike();
        if (p.id !== room.hostId) return c.error('not-host', 'Only the host can change the map', 'map');
        if (room.state !== 'lobby') return c.error('racing', 'Cannot change the map during a race', 'map');
        if (!c.bLook.take(now)) return c.strike(0.25);
        if (room.map !== m.map) { room.map = m.map; for (const q of room.players.values()) q.ready = false; room.dirty = true; }
        return;
      case 'start':
        if (p.id !== room.hostId) return c.error('not-host', 'Only the host can start', 'start');
        if (room.state !== 'lobby' && room.state !== 'results') return c.error('racing', 'A race is already running', 'start');
        if ([...room.players.values()].some(q => q.loading && q.conn && now - q.loadingAt < this.cfg.maxLoadMs)) return c.error('loading', 'Someone is still loading the map', 'start');
        return room.start(m, now);
      case 'lobby':
        if (p.id !== room.hostId) return c.error('not-host', 'Only the host can do that', 'lobby');
        if (room.state !== 'lobby') room.toLobby();
        return;
      case 'finish': room.finish(p, m.time, now); return;
      case 'score': num(m.n) ? this.setScore(room, p, m.n) : c.strike(); return;
    }
  }

  hello(c, m) {
    if (c.hello) return c.strike(5);
    if (m.v !== PROTOCOL) { c.error('version', 'Please reload the page to update the game', 'hello'); return c.ws.close(1002, 'version'); }
    c.hello = true; c.ext = m.x >= EXT;
    const seat = typeof m.resume === 'string' ? this.tokens.get(m.resume) : null;
    c.send({ t: 'welcome', x: EXT, epoch: this.epoch, now: this.now(), resumeMs: this.cfg.resumeMs, resumed: !!seat });
    if (!seat) return;
    const { room, player: p } = seat, old = p.conn, now = this.now();
    p.outage = old ? now - old.alive : now - p.droppedAt; p.outageUntil = now + 5000;
    if (old) { old.player = old.room = null; old.ws.terminate(); }
    this.seat(c, room, p, true);
  }

  seat(c, room, p, resumed, n) {
    p.conn = c; c.player = p; c.room = room; room.dirty = true;
    room.migrate();
    c.send({ t: 'joined', id: p.id, token: p.token, resumed, n, room: room.info() });
  }

  enter(c, m, now) {
    const n = num(m.n) ? m.n : undefined;
    if (!c.bJoin.take(now)) return c.error('rate', 'Too many attempts, wait a moment', m.t, n);
    let room = null;
    if (m.t === 'join') {
      const code = typeof m.code === 'string' ? m.code.trim().toUpperCase().slice(0, 8) : '';
      room = CODE_RE.test(code) ? this.rooms.get(code) : null;
      if (!room) return c.error('no-room', 'No room with that code', m.t, n);
      if (room !== c.room && room.players.size >= MAX_PLAYERS) return c.error('full', 'That room is full', m.t, n);
    } else if (m.t === 'quick') {
      const rank = r => (r.state === 'lobby' ? 100 : 0) + r.players.size;
      for (const r of this.rooms.values()) {
        if (r === c.room || !r.public || r.players.size >= MAX_PLAYERS || (r.state !== 'lobby' && r.state !== 'results')) continue;
        if (!room || rank(r) > rank(room)) room = r;
      }
    }
    if (c.room) {
      if (c.room === room) return this.seat(c, room, c.player, false, n);
      c.room.remove(c.player);
    }
    if (!room) {
      if (this.rooms.size >= this.cfg.maxRooms) return c.error('busy', 'The server is full', m.t, n);
      let code;
      do code = Array.from({ length: 4 }, () => CODE_ALPHABET[randomInt(CODE_ALPHABET.length)]).join(''); while (this.rooms.has(code));
      room = new Room(this, code, m.t === 'quick' || m.public === true, isId(m.map) ? m.map : DEFAULT_MAP);
      this.rooms.set(code, room);
    }
    const p = room.add({ name: cleanName(m.name), car: isId(m.car) ? m.car : DEFAULT_CAR, look: cleanLook(m.look) });
    this.tokens.set(p.token, { room, player: p });
    this.seat(c, room, p, false, n);
  }
}
