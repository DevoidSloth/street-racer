import test from 'node:test';
import assert from 'node:assert/strict';
import http from 'node:http';
import net from 'node:net';
import zlib from 'node:zlib';
import { mkdtemp, mkdir, writeFile, symlink, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { createServer } from '../server/index.js';

const get = (port, path, headers = {}, method = 'GET') => new Promise((ok, fail) => {
  http.request({ port, host: '127.0.0.1', path, headers, method }, res => {
    const parts = []; res.on('data', d => parts.push(d)); res.on('end', () => ok({ code: res.statusCode, h: res.headers, body: Buffer.concat(parts) }));
  }).on('error', fail).end();
});

test('static files', async t => {
  const base = await mkdtemp(join(tmpdir(), 'neon-')), dist = join(base, 'dist');
  await mkdir(join(dist, 'assets/cars'), { recursive: true });
  const glb = Buffer.alloc(200_000, 'neon drift '), bin = Buffer.from(Array.from({ length: 3000 }, (_, i) => i % 251));
  await writeFile(join(dist, 'index.html'), '<h1>hi</h1>'); await writeFile(join(dist, 'assets/cars/kage.glb'), glb);
  await writeFile(join(dist, 'assets/field.bin'), bin); await writeFile(join(dist, 'assets/index-AbCd1234.js'), 'let a=1;'.repeat(400));
  await writeFile(join(dist, '.env'), 'secret'); await writeFile(join(base, 'secret.txt'), 'secret'); await symlink(join(base, 'secret.txt'), join(dist, 'link.txt'));
  await mkdir(join(base, 'dist-other')); await writeFile(join(base, 'dist-other/a.txt'), 'secret');
  const app = createServer({ dist }), port = await app.listen(0, '127.0.0.1');
  t.after(async () => { await app.close(); await rm(base, { recursive: true }); });

  let r = await get(port, '/'); assert.equal(r.code, 200); assert.match(r.h['content-type'], /text\/html/); assert.equal(r.h['cache-control'], 'no-cache');
  assert.equal((await get(port, '/garage', { accept: 'text/html' })).code, 200);
  assert.equal((await get(port, '/assets/nope.glb', { accept: 'text/html' })).code, 404);
  r = await get(port, '/assets/index-AbCd1234.js'); assert.match(r.h['cache-control'], /immutable/); assert.match(r.h['content-type'], /javascript/);

  r = await get(port, '/assets/cars/kage.glb', { 'accept-encoding': 'gzip, br' });
  assert.equal(r.h['content-encoding'], 'br'); assert.equal(r.h['content-type'], 'model/gltf-binary'); assert.equal(r.h.vary, 'Accept-Encoding');
  assert.ok(r.body.length < 5000 && zlib.brotliDecompressSync(r.body).equals(glb));
  assert.equal((await get(port, '/assets/cars/kage.glb', { 'accept-encoding': 'gzip, br', 'if-none-match': r.h.etag })).code, 304);
  r = await get(port, '/assets/cars/kage.glb', { 'accept-encoding': 'gzip, br;q=0' }); assert.ok(zlib.gunzipSync(r.body).equals(glb));
  r = await get(port, '/assets/cars/kage.glb'); assert.ok(!r.h['content-encoding'] && r.body.equals(glb));
  r = await get(port, '/assets/cars/kage.glb', {}, 'HEAD'); assert.equal(+r.h['content-length'], glb.length); assert.equal(r.body.length, 0);

  const range = (v, more) => get(port, '/assets/field.bin', { range: v, 'accept-encoding': 'br', ...more });
  r = await range('bytes=10-19'); assert.equal(r.code, 206); assert.equal(r.h['content-range'], 'bytes 10-19/3000'); assert.ok(r.body.equals(bin.subarray(10, 20)));
  assert.ok((await range('bytes=-5')).body.equals(bin.subarray(-5))); assert.ok((await range('bytes=2990-9999')).body.equals(bin.subarray(2990)));
  assert.equal((await range('bytes=3000-')).code, 416); assert.equal((await range('bytes=0-1', { 'if-range': '"old"' })).code, 200);

  for (const p of ['/../secret.txt', '/%2e%2e/secret.txt', '/..%2fsecret.txt', '/assets/..%2f..%2fsecret.txt', '/..%5csecret.txt', '/../dist-other/a.txt', '/link.txt', '/.env', '/%00', '/%zz', '//etc/passwd']) {
    r = await get(port, p); assert.ok(r.code === 404 || r.code === 400, `${p} -> ${r.code}`); assert.ok(!r.body.includes('secret'));
  }
  assert.equal((await get(port, '/', {}, 'POST')).code, 405);
  // Upgrades anywhere but /ws are refused
  const reply = await new Promise(ok => { const s = net.connect(port, '127.0.0.1', () => s.write('GET /x HTTP/1.1\r\nHost: a\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n')); s.on('data', d => { ok(d.toString()); s.destroy(); }); });
  assert.match(reply, /^HTTP\/1.1 404/);
});

test('missing build gives a helpful message', async t => {
  const app = createServer({ dist: '/nonexistent-dist' }), port = await app.listen(0, '127.0.0.1'); t.after(() => app.close());
  const r = await get(port, '/'); assert.equal(r.code, 503); assert.match(r.body.toString(), /npm run build/);
  assert.equal((await get(port, '/healthz')).code, 200);
});
