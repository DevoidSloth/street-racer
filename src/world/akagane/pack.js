import * as THREE from 'three';
const T = { f4: Float32Array, u4: Uint32Array, u2: Uint16Array, i2: Int16Array, u1: Uint8Array, i1: Int8Array, f2: Uint16Array };
export async function loadPack(url) {
  let b = await fetch(url).then(r => r.arrayBuffer()); const h = new Uint8Array(b, 0, 2); if (h[0] === 0x1f && h[1] === 0x8b) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); const n = new Uint32Array(b, 0, 1)[0], j = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), o = 4+n, out = {};
  for (const [k, e] of Object.entries(j)) { const q = out[k] = {}; for (const [a, v] of Object.entries(e)) q[a] = Array.isArray(v) && typeof v[0] === 'string' ? Object.assign(new T[v[0]](b, o+v[1], v[2]), { itemSize: v[3] }) : v; }
  return out;
}
const NAMES = { p: ['position'], n: ['normal', 1], uv: ['uv'], c: ['color', 1], m: ['aM'], t: ['aT', 1], w: ['aW'] };
export function geo(e) { const g = new THREE.BufferGeometry(); for (const [k, v] of Object.entries(e)) if (NAMES[k] && v.itemSize) g.setAttribute(NAMES[k][0], new THREE.BufferAttribute(v, v.itemSize, !!NAMES[k][1] && !(v instanceof Float32Array))); g.setIndex(new THREE.BufferAttribute(e.i, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g; }
