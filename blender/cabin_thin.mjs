// node cabin_thin.mjs in.bin out.bin   error-bounded simplification of many parts; keeps original vertices, borders and baked light
import fs from 'fs'; import path from 'path'; import { fileURLToPath, pathToFileURL } from 'url';
const H = path.dirname(fileURLToPath(import.meta.url)), { MeshoptSimplifier: S } = await import(pathToFileURL(path.join(H, '../node_modules/three/examples/jsm/libs/meshopt_simplifier.module.js'))); await S.ready;
const b = fs.readFileSync(process.argv[2]), ab = b.buffer.slice(b.byteOffset, b.byteOffset+b.length), I = new Int32Array(ab, 0, 1), n = I[0]; let o = 4; const out = [];
for (let i = 0; i < n; i++) {
  const [nv, nt, na, lock, keep] = new Int32Array(ab, o, 5), err = new Float32Array(ab, o+20, 1)[0]; o += 24; const W = Array.from(new Float32Array(ab, o, na)); o += na*4; const P = new Float32Array(ab, o, nv*3); o += nv*12; const A = new Float32Array(ab, o, nv*na); o += nv*na*4; const T = new Uint32Array(ab, o, nt*3); o += nt*12;
  const [r] = S.simplifyWithAttributes(T, P, 3, A, na, W, null, Math.floor(nt*keep/1000)*3, err, lock ? ['LockBorder', 'ErrorAbsolute'] : ['ErrorAbsolute']); out.push(new Uint32Array([r.length/3]), r);
}
fs.writeFileSync(process.argv[3], Buffer.concat(out.map(a => Buffer.from(a.buffer, a.byteOffset, a.byteLength))));
