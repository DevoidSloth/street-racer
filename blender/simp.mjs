// node simp.mjs in.bin out.bin triangles normalWeight : attribute-aware collapse (position + normal); in: u32 verts, u32 indices, verts*(pos3 nrm3), indices
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { MeshoptSimplifier as S } from '../node_modules/three/examples/jsm/libs/meshopt_simplifier.module.js';
const [, , a, b, n, w] = process.argv; await S.ready;
const f = readFileSync(a), B = f.buffer.slice(f.byteOffset, f.byteOffset + f.length), [nv, ni] = new Uint32Array(B, 0, 2);
const V = new Float32Array(B, 8, nv * 6), I = new Uint32Array(B, 8 + nv * 24, ni), P = new Float32Array(nv * 3), N = new Float32Array(nv * 3);
for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) { P[i * 3 + k] = V[i * 6 + k]; N[i * 3 + k] = V[i * 6 + 3 + k]; }
const lp = a.slice(0, -1) + 'l', lk = existsSync(lp) ? new Uint8Array(readFileSync(lp)) : null;
const [r, e] = S.simplifyWithAttributes(I, P, 3, N, 3, [+w, +w, +w], lk, n * 3, 1, []);
writeFileSync(b, new Uint8Array(r.buffer, r.byteOffset, r.byteLength)); console.log('SIMP', ni / 3, '->', r.length / 3, 'err', e.toExponential(2));
