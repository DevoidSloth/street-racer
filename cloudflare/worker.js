// The multiplayer server on Cloudflare: server/rooms.js, unchanged, inside one Durable Object, so that room codes and quick match see every player.
import { DurableObject } from 'cloudflare:workers';
import { Hub } from '../server/rooms.js';
import { MAX_MSG } from '../server/protocol.js';

const ORIGINS = /^https:\/\/((www\.)?vrep\.org|street-racer-olive\.vercel\.app)$|^http:\/\/localhost(:\d+)?$/;

/** The part of the `ws` package's socket that rooms.js uses, over a Workers WebSocket. */
class Socket {
  constructor(ws) {
    this.ws = ws; this.on_ = {}; this.readyState = 1; this.bufferedAmount = 0; // Workers does not report a backlog
    ws.binaryType = 'arraybuffer'; ws.accept();
    ws.addEventListener('message', e => {
      const bin = typeof e.data !== 'string', data = bin ? new Uint8Array(e.data) : e.data;
      if (data.length > MAX_MSG) return this.close(1009, 'message too big');
      this.on_.message?.(data, bin);
    });
    ws.addEventListener('close', () => this.end()); ws.addEventListener('error', () => this.end());
  }
  on(type, fn) { this.on_[type] = fn; }
  send(data) { try { this.ws.send(data); } catch { this.end(); } }
  ping() {} // not available here; clients send a JSON ping every second, which counts as a sign of life
  close(code = 1000, reason = '') { try { this.ws.close(code, reason); } catch { /* already closed */ } this.end(); }
  terminate() { this.close(1011, 'connection lost'); }
  end() { if (this.readyState === 3) return; this.readyState = 3; this.on_.close?.(); }
}

export class GameHub extends DurableObject {
  hub = null;
  async fetch(request) {
    if (!this.hub) {
      // Browsers slow a hidden tab's pings to one a minute, so silence is allowed for 75 s (2.5 periods). Real drops arrive as 'close'.
      const hub = this.hub = new Hub({ heartbeatMs: 30_000, maxRooms: 50, maxConnections: 200, maxPerIp: 32 });
      // With nobody left, stop the 30 Hz timer so the object can go to sleep and cost nothing.
      const idle = setInterval(() => { if (!hub.conns.size && !hub.rooms.size) { clearInterval(idle); hub.close(); this.hub = null; } }, 5000);
    }
    const [client, server] = Object.values(new WebSocketPair());
    this.hub.connect(new Socket(server), request.headers.get('CF-Connecting-IP') || '');
    return new Response(null, { status: 101, webSocket: client });
  }
}

export default {
  fetch(request, env) {
    const { pathname } = new URL(request.url);
    if (pathname === '/healthz') return new Response('ok', { headers: { 'Cache-Control': 'no-store' } });
    if (pathname !== '/ws') return new Response('Not found', { status: 404 });
    if (request.headers.get('Upgrade')?.toLowerCase() !== 'websocket') return new Response('Expected a WebSocket', { status: 426 });
    const origin = request.headers.get('Origin');
    if (origin && !ORIGINS.test(origin)) return new Response('Forbidden', { status: 403 });
    return env.HUB.getByName('main').fetch(request);
  },
};
