import test from 'node:test';
import assert from 'node:assert/strict';
import { rig, until, next, sleep, car } from './net-helpers.mjs';
import { CODE_RE, isId, SNAP_HEAD, SNAP_ENTRY, STATE_SIZE, T_STATE, newState, writeBody, readBody, cleanName, cleanLook, BODY } from '../server/protocol.js';

test('codec round trip and hostile numbers', () => {
  const dv = new DataView(new ArrayBuffer(BODY));
  const s = { ...newState(), x: -612.344, y: 0.14, z: 501.7, h: -3.1, vx: 61.2, vz: -44.5, slip: -0.8, steerAngle: 0.6, pitch: 0.05, roll: -0.04, rpm: 7450, throttle: 1, brake: 0.2, skid: [0, 0.2, 1, 0.6], omegaF: 180.5, omegaR: -220.1, nitro: 0.7, gear: -1, nitroActive: true, tp: 1, score: 1234567 };
  writeBody(dv, 0, s);
  const r = readBody(dv, 0, newState());
  for (const [k, e] of Object.entries({ x: .0011, y: .0011, z: .0011, h: 1e-4, vx: .003, vz: .003, slip: .013, steerAngle: .005, pitch: .003, roll: .003, rpm: 25, brake: .04, omegaF: .02, omegaR: .02, nitro: .003 })) assert.ok(Math.abs(r[k] - s[k]) <= e, `${k}: ${r[k]} vs ${s[k]}`);
  assert.deepEqual([r.gear, r.nitroActive, r.handbrake, r.tp, r.score], [-1, true, false, 1, 1234567]);
  writeBody(dv, 0, { ...s, x: NaN, vx: Infinity, h: -Infinity, rpm: undefined, score: -5 });
  readBody(dv, 0, r);
  assert.ok(Object.values(r).flat().every(v => typeof v === 'boolean' || Number.isFinite(v)));
});

test('sanitising', () => {
  assert.equal(cleanName('  <b>Ne\u202eon\u0000  Kid</b>  '), 'bNeon Kid/b');
  assert.equal(cleanName({}), ''); assert.equal([...cleanName('🏎'.repeat(40))].length, 16);
  assert.deepEqual(cleanLook({ paint: 'red', finish: 99, livery: 'x', dirt: 7, glow: null }), { paint: '#1a6bff', finish: 1, rim: '#c0c4cc', glow: null, livery: 0, dirt: 1 });
});

test('two clients: join, slots, look, car, ready, chat, leave', async t => {
  const r = await rig(t);
  const [a, b] = await r.room(2);
  assert.match(a.room.code, CODE_RE);
  assert.ok(a.isHost && !b.isHost);
  assert.deepEqual(a.players.map(p => p.slot), [0, 1]);
  assert.deepEqual([a.slot, b.slot], [0, 1]);
  b.setLook({ paint: '#FF00aa', dirt: 0.5 }); b.setCar('toro'); b.ready(true);
  await until(() => a.players[1].ready && a.players[1].look.paint === '#ff00aa' && a.players[1].car === 'toro');
  const line = next(a, 'chat');
  b.chat('  hello\u0007 <3 ');
  assert.deepEqual(await line, { id: b.id, name: 'P2', text: 'hello <3', me: false });
  b.leave();
  await until(() => a.players.length === 1);
  assert.equal(b.room, null);
});

test('chat order, length and rate limit', async t => {
  const r = await rig(t);
  const [a, b] = await r.room(2);
  const got = []; let limited = 0;
  a.addEventListener('chat', e => got.push(e.detail.text));
  b.addEventListener('error', e => { if (e.detail.code === 'chat-rate') limited++; });
  b.chat('x'.repeat(1000));
  for (let i = 0; i < 9; i++) b.chat(`m${i}`);
  await until(() => limited === 6);
  assert.equal(got[0].length, 140);
  assert.deepEqual(got.slice(1), ['m0', 'm1', 'm2']);
});

test('room cap, bad code, duplicate names, lower-case codes', async t => {
  const r = await rig(t);
  const all = await r.room(8, { name: 'Ace' });
  const late = r.net();
  await assert.rejects(late.joinRoom(all[0].room.code, { name: 'late' }), { code: 'full' });
  await assert.rejects(late.joinRoom('zz', {}), { code: 'no-room' });
  assert.equal(new Set(all[0].players.map(p => p.slot)).size, 8);
  all[3].leave();
  await until(() => all[0].players.length === 7);
  await late.joinRoom(all[0].room.code.toLowerCase(), { name: 'ace', car: '../nope' });
  assert.equal(late.slot, 3, 'freed grid slot is reused');
  assert.equal(late.me.name, 'ace 2'); assert.equal(late.me.car, 'seiryu');
});

test('quick match pools players and skips private rooms; a double click ends in one room', async t => {
  const r = await rig(t);
  const [p, a, b] = [r.net(), r.net(), r.net()];
  await p.createRoom({ name: 'private' });
  await a.quickMatch({ name: 'a' }); await b.quickMatch({ name: 'b' });
  assert.equal(a.room.code, b.room.code); assert.notEqual(a.room.code, p.room.code);
  const first = p.createRoom({ name: 'x' }), second = p.createRoom({ name: 'y' });
  await assert.rejects(first);
  assert.equal((await second).code, p.room.code);
  await sleep(100);
  assert.equal(p.me.name, 'y'); assert.equal(r.app.hub.rooms.size, 2);
});

test('race flow: synced countdown, finish, results, lobby', async t => {
  const r = await rig(t);
  const [a, b] = await r.room(2);
  const err = next(b, 'error'); b.startRace(); assert.equal((await err).code, 'not-host');
  a.score(500); await until(() => b.players[0].score === 500);
  const states = []; b.addEventListener('race', e => states.push(e.detail.state));
  const ca = next(a, 'countdown'), cb = next(b, 'countdown');
  a.startRace({ laps: 5 });
  const [da, db] = await Promise.all([ca, cb]);
  assert.equal(da.laps, 5);
  assert.ok(Math.abs(da.at - db.at) < 5, `clients agree on GO: ${da.at - db.at}`); // same process, same performance.now()
  assert.ok(da.at > performance.now() + 50 && da.at < performance.now() + 200);
  assert.ok(a.players.every(p => p.racer && p.score === 0));
  await until(() => b.room.race.state === 'racing');
  assert.ok(performance.now() >= db.at - 5);
  await sleep(120);
  b.score(900); await sleep(20);
  const fin = next(a, 'finish'), res = next(a, 'results');
  b.finish(performance.now() - db.at);
  assert.equal((await fin).id, b.id);
  await sleep(30); a.finish(performance.now() + 1e6); // implausible: the server's own clock is used
  const { rows } = await res;
  assert.deepEqual(rows.map(x => x.id), [b.id, a.id]);
  assert.ok(rows[1].time > rows[0].time && rows.every(x => !x.dnf)); assert.equal(rows[1].me, true);
  await until(() => b.room.race.state === 'lobby');
  assert.deepEqual(states, ['countdown', 'racing', 'results', 'lobby']);
  a.startRace(); await until(() => b.room.race.state === 'countdown');
});

test('race cannot be blocked by idle, dropped or leaving players', async t => {
  const r = await rig(t);
  const [a, b, c] = await r.room(3);
  a.startRace(); await until(() => a.room.race.state === 'racing');
  const res = next(a, 'results');
  c.leave(); b.ws.close(); b.status = 'x'; // b vanishes without coming back
  await sleep(80); a.finish();
  const { rows } = await res;
  assert.deepEqual(rows.map(x => [x.id, x.dnf]), [[a.id, false], [rows[1].id, true], [rows[2].id, true]]);
  b.status = 'offline';
});

test('drift mode ends on time and ranks by score', async t => {
  const r = await rig(t);
  const hub = r.app.hub;
  const [a, b] = await r.room(2);
  const cd = next(a, 'countdown'); a.startRace({ mode: 'drift', duration: 1 });
  assert.equal((await cd).duration, 10_000);
  await until(() => a.room.race.state === 'racing');
  hub.rooms.get(a.room.code).race.duration = 600;
  a.score(100); b.score(5000);
  const { rows } = await next(a, 'results');
  assert.deepEqual(rows.map(x => [x.id, x.score, x.dnf]), [[b.id, 5000, false], [a.id, 100, false]]);
});

test('host migration on leave and on drop', async t => {
  const r = await rig(t);
  const [a, b, c] = await r.room(3);
  const h = next(b, 'host'); a.leave();
  assert.deepEqual(await h, { id: b.id, me: true });
  b.ws.close();
  await until(() => c.isHost);
  c.startRace(); await until(() => c.room.race.state === 'countdown');
});

test('reconnect resumes the same seat, and expires', async t => {
  const r = await rig(t);
  const [a, b] = await r.room(2);
  const { id, slot } = b; b.score(777);
  await until(() => a.players[1].score === 777);
  const back = next(b, 'reconnected'), gone = next(b, 'reconnecting');
  for (const c of r.app.hub.conns) if (c.player?.id === id) c.ws.terminate();
  await gone;
  await until(() => a.players[1]?.connected === false);
  await back;
  await until(() => a.players[1].connected);
  assert.deepEqual([b.id, b.slot, a.players.length, a.players[1].score], [id, slot, 2, 777]);
  const heard = next(a, 'chat'); b.chat('back'); assert.equal((await heard).text, 'back');
  // Now stay away for too long
  const seat = [...r.app.hub.tokens.values()].find(s => s.player.id === id);
  const closed = next(b, 'closed', 6000);
  b._token = 'forged'; seat.player.conn.ws.terminate();
  assert.equal((await closed).reason, 'expired');
  await until(() => a.players.length === 1);
  assert.equal(b.room, null);
  await b.joinRoom(a.room.code, { name: 'again' }); assert.equal(a.room.code, b.room.code);
});

test('finishing while disconnected still counts, with the real time', async t => {
  const r = await rig(t, { finishGraceMs: 3000, resumeMs: 3000 });
  const [a, b] = await r.room(2);
  const cd = next(b, 'countdown'), res = next(a, 'results'); a.startRace(); const { at } = await cd;
  await until(() => a.room.race.state === 'racing' && b.room.race.state === 'racing'); await sleep(80);
  const gone = next(b, 'reconnecting');
  for (const c of r.app.hub.conns) if (c.player?.id === b.id) c.ws.terminate();
  await gone;
  const time = Math.round(performance.now() - at); b.finish(time);
  a.finish();
  const row = (await res).rows.find(x => x.id === b.id);
  assert.equal(row.time, time);
});

test('dead connections are removed by the heartbeat; server loss is reported', async t => {
  const r = await rig(t, { heartbeatMs: 60, helloMs: 100, resumeMs: 100 });
  const silent = await r.raw(); // never says hello
  await until(() => silent.closed !== null);
  const [a, b] = await r.room(2);
  const conn = [...r.app.hub.conns].find(c => c.player?.id === b.id);
  conn.ws.removeAllListeners('pong'); conn.ws.removeAllListeners('message'); b._retry = () => {}; // as if the network died
  await until(() => a.players.length === 1);
  await sleep(200); assert.ok(a.connected);
  const closed = next(a, 'closed', 6000);
  await r.app.close(); await closed;
  assert.equal(a.room, null);
  await assert.rejects(r.net().createRoom({}));
});

test('malformed input fuzz never hurts the server or the room', async t => {
  const r = await rig(t);
  const [a, b] = await r.room(2);
  const code = a.room.code;
  const values = [null, undefined, 0, -1, 1e308, '', 'x', 'x'.repeat(500), [], {}, [[]], true, { length: 1e9 }, '__proto__', { toString: 1 }];
  const types = ['hello', 'create', 'join', 'quick', 'leave', 'look', 'car', 'chat', 'ready', 'start', 'lobby', 'finish', 'score', 'ping', 'constructor', '__proto__'];
  const pick = l => l[Math.floor(Math.random() * l.length)];
  let kicked = 0;
  for (let round = 0; round < 25; round++) {
    const ws = await r.raw();
    if (round % 5) { ws.j({ t: 'hello', v: 1 }); ws.j({ t: 'join', code, name: 'fuzz' }); }
    for (let i = 0; i < 80 && ws.readyState === 1; i++) {
      const k = Math.random();
      if (k < 0.5) ws.j({ t: pick(types), code: pick(values), name: pick(values), look: pick([...values, { paint: pick(values), dirt: pick(values), glow: pick(values), finish: pick(values) }]), car: pick(values), text: pick(values), v: pick(values), time: pick(values), n: pick(values), c: pick(values), laps: pick(values), mode: pick(values), duration: pick(values), resume: pick(values) });
      else if (k < 0.7) ws.send(crypto.getRandomValues(new Uint8Array(Math.floor(Math.random() * 90))));
      else if (k < 0.9) { const u = crypto.getRandomValues(new Uint8Array(STATE_SIZE)); u[0] = T_STATE; new DataView(u.buffer).setFloat64(1, pick([r.app.hub.now(), NaN, Infinity, -1, 1e300]), true); ws.send(u); }
      else ws.send(pick(['', '{', 'null', '[]', '1', '"t"', '{"t":1}', '{"t":"look","look":{"__proto__":{"a":1}}}', '['.repeat(3000)]));
    }
    await sleep(10);
    if (ws.closed !== null) kicked++;
    ws.close();
  }
  assert.ok(kicked > 15, `abusers are disconnected (${kicked}/25)`);
  const big = await r.raw(); big.send('x'.repeat(5000)); await until(() => big.closed === 1009);
  await until(() => a.players.length === 2, 5000);
  assert.equal({}.a, undefined);
  for (const o of a.sample().values()) assert.ok([o.x, o.z, o.h, o.vx].every(Number.isFinite));
  const heard = next(a, 'chat'); b.chat('still here'); assert.equal((await heard).text, 'still here');
});

test('impossible positions are rejected, declared teleports are not', async t => {
  const r = await rig(t);
  const [a, b] = await r.room(2);
  const p = [...r.app.hub.tokens.values()].find(s => s.player.id === a.id).player;
  await until(() => a.clock.count > 3);
  a.sendState(car({ x: 10 })); await until(() => p.last.x === 10); await sleep(40);
  a.sendState(car({ x: 900 })); await sleep(60); assert.equal(p.last.x, 10);
  a.sendState(car({ x: 900 }), { teleport: true }); await until(() => p.last.x === 900);
  await sleep(40); a.sendState(car({ x: 900, vx: 163 })); await until(() => b.sample().get(a.id)?.vx > 0);
  await until(() => b.sample().get(a.id).x > 899);
  assert.ok(b.sample().get(a.id).vx <= 150.01);
});

test('maps: default, host change, validation by shape, joiners and quick match', async t => {
  const r = await rig(t), [a, b] = [r.net(), r.net()], seen = [];
  assert.ok(isId('fjord_2') && !isId('Fjord') && !isId('../x') && !isId('') && !isId('x'.repeat(40)));
  await a.createRoom({ name: 'a', car: 'newcar20', map: 'amalfi' });
  assert.equal(a.map, 'amalfi'); assert.equal(a.me.car, 'newcar20');
  b.addEventListener('map', e => seen.push(e.detail));
  b.cars = new Set(['seiryu', 'toge']); // an older build that lacks that car
  await b.joinRoom(a.room.code, { name: 'b', car: 'toge' });
  assert.deepEqual(seen, [{ id: 'amalfi', me: false }]); assert.equal(b.players[0].car, 'seiryu');
  b.ready(true); await until(() => a.players[1]?.ready);
  const err = next(b, 'error'); b.setMap('yuki'); assert.equal((await err).code, 'not-host');
  a.setMap('../../etc'); a.setMap('yuki');
  await until(() => b.map === 'yuki'); assert.deepEqual(seen.at(-1), { id: 'yuki', me: false }); assert.equal(a.players[1].ready, false);
  b.loading(true); await until(() => a.players[1].loading);
  const e2 = next(a, 'error'); a.startRace(); assert.equal((await e2).code, 'loading');
  b.loading(false); await until(() => !a.players[1].loading); a.startRace(); await until(() => b.room.race.state === 'racing');
  const e3 = next(a, 'error'); a.setMap('shinko'); assert.equal((await e3).code, 'racing');
  const c = r.net(); await c.quickMatch({ name: 'c' }); assert.equal(c.map, 'shinko');
});

test('mountain heights, and a client without the extension in the same room', async t => {
  const r = await rig(t), [a, b] = await r.room(2), old = await r.raw();
  old.j({ t: 'hello', v: 1 }); old.j({ t: 'join', code: a.room.code, n: 1, name: 'old', car: 'toge' });
  await until(() => a.players.length === 3 && a.clock.count > 4 && b.clock.count > 4);
  const t0 = performance.now();
  while (performance.now() - t0 < 500) { a.sendState(car({ x: 5, y: 731.25, pitch: .2, roll: -.1 })); await sleep(8); }
  const o = b.sample().get(a.id); assert.ok(Math.abs(o.y - 731.25) < .003, `y ${o.y}`); assert.ok(Math.abs(o.pitch - .2) < .003 && Math.abs(o.roll + .1) < .003);
  const snap = old.log.filter(m => m instanceof ArrayBuffer).at(-1), dv = new DataView(snap); assert.equal(dv.getUint8(0), 2); assert.equal(snap.byteLength, SNAP_HEAD + dv.getUint8(1) * SNAP_ENTRY);
  assert.ok(Math.abs(readBody(dv, SNAP_HEAD + 3, newState()).y - 65.534) < .01, 'clamped for old clients');
  const buf = new ArrayBuffer(STATE_SIZE), w = new DataView(buf), me = old.log.find(m => m.t === 'joined').id; w.setUint8(0, T_STATE);
  const t1 = performance.now(); while (performance.now() - t1 < 300) { w.setFloat64(1, a.serverNow(), true); writeBody(w, 9, { ...newState(), y: -12.5 }); old.send(buf.slice(0)); await sleep(30); }
  assert.ok(Math.abs(a.sample().get(me).y + 12.5) < .003);
});
