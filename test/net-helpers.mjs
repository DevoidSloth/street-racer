import { createServer } from '../server/index.js';
import { Net } from '../src/net.js';

export const sleep = ms => new Promise(ok => setTimeout(ok, ms));
export async function until(fn, ms = 4000, what = fn.toString()) {
  const end = performance.now() + ms;
  for (;;) {
    const v = fn();
    if (v) return v;
    if (performance.now() > end) throw new Error(`timed out waiting for ${what}`);
    await sleep(5);
  }
}
export const next = (net, type, ms = 4000) => new Promise((ok, fail) => {
  const t = setTimeout(() => fail(new Error(`no '${type}' event`)), ms);
  net.addEventListener(type, e => { clearTimeout(t); ok(e.detail); }, { once: true });
});

/** Starts a server on a free port, gives clients to the test, and cleans everything up. */
export async function rig(t, cfg = {}) {
  const app = createServer({ countdownMs: 150, minRaceMs: 50, resultsMs: 400, resumeMs: 800, finishGraceMs: 300, ...cfg });
  const port = await app.listen(0, '127.0.0.1');
  const nets = [], sockets = [];
  t.after(async () => { for (const n of nets) n.disconnect(); for (const s of sockets) s.close(); await app.close(); });
  const url = `ws://127.0.0.1:${port}/ws`;
  return {
    app, port, url,
    net(opts) { const n = new Net({ url, ...opts }); nets.push(n); return n; },
    async raw() {
      const ws = new WebSocket(url); ws.binaryType = 'arraybuffer'; ws.log = []; ws.closed = null;
      ws.onmessage = e => ws.log.push(typeof e.data === 'string' ? JSON.parse(e.data) : e.data);
      ws.onclose = e => { ws.closed = e.code; };
      await new Promise((ok, fail) => { ws.onopen = ok; ws.onerror = fail; });
      sockets.push(ws);
      ws.j = m => ws.send(JSON.stringify(m));
      return ws;
    },
    async room(n, profile = {}) {
      const all = Array.from({ length: n }, () => this.net());
      const room = await all[0].createRoom({ name: 'P1', car: 'kage', ...profile });
      for (let i = 1; i < n; i++) await all[i].joinRoom(room.code, { name: `P${i + 1}`, car: 'toge' });
      await until(() => all.every(a => a.players.length === n));
      return all;
    },
  };
}

export const car = (o = {}) => ({ x: 0, y: 0, z: 0, h: 0, vx: 0, vz: 0, speed: 0, slip: 0, steerAngle: 0, pitch: 0, roll: 0, rpm: 3000, throttle: 1, brake: 0, nitro: 0.5, gear: 3,
  wheels: [0, 1, 2, 3].map(() => ({ omega: 40, skid: 0.4 })), ...o });
/** A car drifting around a circle: a = v^2/r is about 1.1 g. */
export function circle(tms, out = car()) {
  const r = 60, v = 26, a = v / r * tms / 1000;
  out.x = 100 + r * Math.cos(a); out.z = -50 + r * Math.sin(a);
  out.vx = -v * Math.sin(a); out.vz = v * Math.cos(a);
  out.h = Math.atan2(-out.vz, out.vx) + 0.5; out.slip = 0.5;
  return out;
}
