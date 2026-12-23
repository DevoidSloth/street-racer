import { createReadStream } from 'node:fs';
import { stat, realpath, readFile } from 'node:fs/promises';
import { extname, join, resolve, sep } from 'node:path';
import { promisify } from 'node:util';
import zlib from 'node:zlib';

const brotli = promisify(zlib.brotliCompress), gzip = promisify(zlib.gzip);
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.map': 'application/json; charset=utf-8',
  '.txt': 'text/plain; charset=utf-8', '.svg': 'image/svg+xml', '.wasm': 'application/wasm', '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream', '.ktx2': 'image/ktx2', '.hdr': 'image/vnd.radiance', '.exr': 'image/x-exr',
  '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.avif': 'image/avif', '.gif': 'image/gif', '.ico': 'image/x-icon',
  '.woff': 'font/woff', '.woff2': 'font/woff2', '.ttf': 'font/ttf', '.otf': 'font/otf',
  '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav', '.mp4': 'video/mp4', '.webm': 'video/webm', '.webmanifest': 'application/manifest+json',
};
const COMPRESS = new Set(['.html', '.js', '.mjs', '.css', '.json', '.map', '.txt', '.svg', '.wasm', '.glb', '.gltf', '.bin', '.hdr', '.exr', '.ttf', '.otf', '.webmanifest']);
const HASHED = /^\/assets\/[^/]+-[\w-]{8}\.(js|css|wasm)$/; // vite output; public/assets files are not hashed
const CACHE_LIMIT = 256 * 1024 * 1024, MAX_COMPRESS = 96 * 1024 * 1024;

const accepts = (header, enc) => {
  let star = false;
  for (const part of String(header || '').toLowerCase().split(',')) {
    const [name, ...params] = part.trim().split(';');
    const off = params.some(p => /^\s*q=0(\.0*)?\s*$/.test(p));
    if (name.trim() === enc) return !off;
    if (name.trim() === '*') star = !off;
  }
  return star;
};

export function createStatic(root) {
  root = resolve(root);
  const cache = new Map(); // key -> {size, promise}, in LRU order
  let cached = 0;

  function compressed(file, st, enc) {
    const key = `${enc}:${file}:${st.size}:${st.mtimeMs}`;
    let e = cache.get(key);
    if (e) { cache.delete(key); cache.set(key, e); return e.promise; }
    e = { size: 0, promise: readFile(file).then(buf => enc === 'br'
      ? brotli(buf, { params: { [zlib.constants.BROTLI_PARAM_QUALITY]: buf.length > 4e6 ? 4 : 7, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: buf.length } })
      : gzip(buf, { level: 6 })) };
    cache.set(key, e);
    e.promise.then(out => {
      e.size = out.length; cached += out.length;
      for (const [k, v] of cache) {
        if (cached <= CACHE_LIMIT) break;
        if (v !== e && v.size) { cache.delete(k); cached -= v.size; }
      }
    }, () => cache.delete(key));
    return e.promise;
  }

  async function find(path) {
    try {
      const file = await realpath(join(root, path)), base = await realpath(root);
      if (file !== base && !file.startsWith(base + sep)) return null; // symlink out of dist
      const st = await stat(file);
      return st.isFile() ? { file, st } : null;
    } catch { return null; }
  }

  function fail(res, code, text, headers) {
    res.writeHead(code, { 'Content-Type': 'text/plain; charset=utf-8', 'X-Content-Type-Options': 'nosniff', ...headers });
    res.end(res.req.method === 'HEAD' ? undefined : text);
  }

  return async function handle(req, res) {
    try {
      if (req.method !== 'GET' && req.method !== 'HEAD') return fail(res, 405, 'Method not allowed', { Allow: 'GET, HEAD' });
      let path;
      try { path = decodeURIComponent(req.url.split(/[?#]/)[0]); } catch { return fail(res, 400, 'Bad request'); }
      if (!path.startsWith('/') || /[\0\\]/.test(path)) return fail(res, 400, 'Bad request');
      if (path === '/healthz') return fail(res, 200, 'ok', { 'Cache-Control': 'no-store' });
      if (path.split('/').some(s => s.startsWith('.'))) return fail(res, 404, 'Not found'); // '..' and dotfiles
      if (path.endsWith('/')) path += 'index.html';
      let hit = await find(path);
      if (!hit && !extname(path) && /text\/html/.test(req.headers.accept || '')) hit = await find(path = '/index.html');
      if (!hit) return path === '/index.html' ? fail(res, 503, 'No build found. Run "npm run build" first.') : fail(res, 404, 'Not found');

      const { file, st } = hit, ext = extname(file).toLowerCase();
      const headers = {
        'Content-Type': MIME[ext] || 'application/octet-stream',
        'X-Content-Type-Options': 'nosniff',
        'Cache-Control': HASHED.test(path) ? 'public, max-age=31536000, immutable' : 'no-cache', // no-cache = revalidate by ETag
        'Last-Modified': st.mtime.toUTCString(),
        'Accept-Ranges': 'bytes',
      };
      const tag = `${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}`;
      const canCompress = COMPRESS.has(ext) && st.size > 1024 && st.size <= MAX_COMPRESS;
      if (canCompress) headers.Vary = 'Accept-Encoding';
      const ae = req.headers['accept-encoding'];
      const enc = !canCompress || req.headers.range ? null : accepts(ae, 'br') ? 'br' : accepts(ae, 'gzip') ? 'gzip' : null;
      headers.ETag = enc ? `"${tag}-${enc}"` : `"${tag}"`;

      const inm = req.headers['if-none-match'];
      if (inm ? inm === '*' || inm.split(',').some(t => t.trim().replace(/^W\//, '') === headers.ETag)
        : Date.parse(req.headers['if-modified-since']) >= Math.floor(st.mtimeMs / 1000) * 1000) {
        delete headers['Content-Type'];
        res.writeHead(304, headers);
        return res.end();
      }
      if (enc) {
        const body = await compressed(file, st, enc);
        headers['Content-Encoding'] = enc; headers['Content-Length'] = body.length;
        res.writeHead(200, headers);
        return res.end(req.method === 'HEAD' ? undefined : body);
      }
      let start = 0, end = st.size - 1, code = 200;
      const range = /^bytes=(\d*)-(\d*)$/.exec((req.headers.range || '').trim()); // multi-range: ignored, full body is legal
      const ifRange = req.headers['if-range'];
      if (range && (range[1] || range[2]) && (!ifRange || ifRange === headers.ETag || ifRange === headers['Last-Modified'])) {
        if (range[1]) { start = +range[1]; if (range[2]) end = Math.min(end, +range[2]); }
        else start = Math.max(0, st.size - +range[2]);
        if (start > end || start >= st.size) return fail(res, 416, 'Range not satisfiable', { 'Content-Range': `bytes */${st.size}` });
        code = 206; headers['Content-Range'] = `bytes ${start}-${end}/${st.size}`;
      }
      headers['Content-Length'] = st.size ? end - start + 1 : 0;
      res.writeHead(code, headers);
      if (req.method === 'HEAD' || !st.size) return res.end();
      const stream = createReadStream(file, { start, end });
      stream.on('error', () => res.destroy());
      res.on('close', () => stream.destroy());
      stream.pipe(res);
    } catch (err) {
      console.error('static', err);
      if (res.headersSent) res.destroy(); else fail(res, 500, 'Server error');
    }
  };
}
