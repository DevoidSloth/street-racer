import http from 'node:http';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { WebSocketServer } from 'ws';
import { createStatic } from './static.js';
import { Hub } from './rooms.js';
import { MAX_MSG } from './protocol.js';

const here = dirname(fileURLToPath(import.meta.url));

/** createServer({dist, ...rooms.js DEFAULTS}) -> {listen(port, host) -> Promise<port>, close() -> Promise, hub, http} */
export function createServer({ dist = join(here, '../dist'), ...cfg } = {}) {
  const server = http.createServer(createStatic(dist));
  const hub = new Hub(cfg);
  const wss = new WebSocketServer({ noServer: true, maxPayload: MAX_MSG, perMessageDeflate: false });
  server.on('upgrade', (req, socket, head) => {
    socket.on('error', () => {});
    if (req.url.split('?')[0] !== '/ws') return socket.end('HTTP/1.1 404 Not Found\r\nConnection: close\r\nContent-Length: 0\r\n\r\n');
    wss.handleUpgrade(req, socket, head, ws => hub.connect(ws, req.socket.remoteAddress));
  });
  return {
    http: server, hub,
    listen: (port = 0, host) => new Promise((ok, fail) => {
      server.once('error', fail);
      server.listen(port, host, () => { server.off('error', fail); ok(server.address().port); });
    }),
    close: () => new Promise(ok => { hub.close(); wss.close(); server.close(() => ok()); server.closeAllConnections(); }),
  };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const app = createServer();
  app.listen(Number(process.env.PORT) || 8787, process.env.HOST).then(
    port => console.log(`Neon Drift server: http://localhost:${port}  (WebSocket at /ws)`),
    err => { console.error(err.code === 'EADDRINUSE' ? `Port ${err.port} is in use; set PORT to another one.` : err); process.exit(1); });
  for (const sig of ['SIGINT', 'SIGTERM']) process.once(sig, () => app.close().then(() => process.exit(0)));
}
