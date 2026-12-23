// End-to-end check of a running multiplayer server: node tools/net-check.mjs ws://localhost:8787/ws
import assert from 'node:assert/strict';
import { Net } from '../src/net.js';
import { until, next, circle, sleep } from '../test/net-helpers.mjs';
const url = process.argv[2], nets = [], net = () => { const n = new Net({ url }); nets.push(n); return n; }, step = s => console.log('ok', s);
try {
  const a = net(), b = net(), c = net(), room = await a.createRoom({ name: 'A', car: 'kage', map: 'amalfa' });
  await b.joinRoom(room.code.toLowerCase(), { name: 'B', car: 'toge' }); await until(() => a.players.length === 2); assert.equal(b.map, 'amalfa'); step('create and join by code');
  await assert.rejects(c.joinRoom('BBBB', { name: 'C' })); step('wrong code refused');
  const chat = next(b, 'chat'); a.chat('hello'); assert.equal((await chat).text, 'hello'); a.setLook({ paint: '#ff0000' }); await until(() => b.players.find(p => !p.me)?.look?.paint === '#ff0000'); step('chat and looks');
  let snaps = 0; const orig = b._snapshot.bind(b); b._snapshot = d => { snaps++; return orig(d); };
  const t0 = performance.now(); while (performance.now() - t0 < 5000) { const s = circle(performance.now() - t0); a.sendState(s); b.sendState(s); await sleep(8); }
  console.log(`   snapshots ${(snaps / 5).toFixed(1)}/s, ping ${a.ping} ms`); assert.ok(snaps > 100, 'about 30 snapshots a second'); step('car positions flow');
  const cd = next(b, 'countdown'); a.startRace({ laps: 1 }); const at = (await cd).at; await until(() => a.room.race.state === 'racing' && b.room.race.state === 'racing', 9000); step('synced start');
  b.ws.close(); await next(b, 'reconnected', 9000); assert.equal(b.room.code, room.code); step('drop and resume the same seat');
  await sleep(Math.max(0, at + 5600 - performance.now())); const res = next(b, 'results', 8000); a.finish(); await sleep(200); b.finish(); assert.equal((await res).rows.length, 2); step('finish and results');
  a.leave(); await until(() => b.isHost); step('host moves on');
  const [q, r] = [net(), net()]; const r1 = await q.quickMatch({ name: 'Q' }), r2 = await r.quickMatch({ name: 'R' }); assert.equal(r1.code, r2.code); step('quick match');
} finally { for (const n of nets) n.disconnect(); }
