import * as THREE from 'three';
// Index-only level of detail: vertices that share a cell, facing, colour and material collapse onto one existing vertex, so both levels use the same buffers. Bulbs stay whole.
function coarse(geo, cell, sc) {
  const P = geo.attributes.position, N = geo.attributes.normal, C = geo.attributes.color, M = geo.attributes._m, ix = geo.index.array, map = new Map(), n = P.count, rep = new Uint32Array(n);
  for (let i = 0; i < n; i++) { if (C && C.itemSize > 3 && C.getW(i) > .004) { rep[i] = i; continue; } const nx = N.getX(i), ny = N.getY(i), nz = N.getZ(i), ax = Math.abs(nx), ay = Math.abs(ny), az = Math.abs(nz), o = ax > ay && ax > az ? (nx > 0 ? 0 : 1) : ay > az ? (ny > 0 ? 2 : 3) : nz > 0 ? 4 : 5;
    const k = Math.floor(P.getX(i)*sc/cell)+'_'+Math.floor(P.getY(i)*sc/cell)+'_'+Math.floor(P.getZ(i)*sc/cell)+'_'+o+'_'+(C ? (C.getX(i)*15|0)*256+(C.getY(i)*15|0)*16+(C.getZ(i)*15|0) : 0)+'_'+(M ? M.getX(i)+'_'+M.getZ(i) : 0); let r = map.get(k); if (r === undefined) map.set(k, r = i); rep[i] = r; }
  const out = []; for (let i = 0; i < ix.length; i += 3) { const a = rep[ix[i]], b = rep[ix[i+1]], c = rep[ix[i+2]]; if (a !== b && b !== c && a !== c) out.push(a, b, c); } return out;
}
const CELL = { great_tree: .5, fir_a: .3, fir_b: .3, potfir: .16, birch_a: .22, birch_b: .22, chimney: .34, w_case: .17, w_shut: .17, w_tall: .17, w_arch: .17, w_small: .17, d_panel: .16, lantern: .12 };
// One InstancedMesh per model part, culled by distance and view cone; rewritten only when the camera has moved.
export class Field {
  constructor(group) { this.group = group; this.sets = []; this.pos = new THREE.Vector3(1e9, 0, 0); this.dir = new THREE.Vector3(); }
  add(name, parts, list, dist, layer) { // parts: [{geo, mw, mat, layer?}], list rows: x y z yaw sx sy sz tintA tintB seed lit
    const n = list.length, q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), m = new THREE.Matrix4(), m2 = new THREE.Matrix4(), pos = new Float32Array(n*3), A = new Uint8Array(n*4), B = new Uint8Array(n*4), hex = (h, o, i) => { const v = parseInt(h.slice(1), 16); o[i] = v>>16; o[i+1] = v>>8 & 255; o[i+2] = v & 255; };
    list.forEach((e, i) => { pos.set(e.slice(0, 3), i*3); hex(e[7], A, i*4); hex(e[8], B, i*4); A[i*4+3] = e[10]*255; B[i*4+3] = e[9]*255; }); let r = 0; const out = [];
    for (const part of parts) { const all = new Float32Array(n*16); list.forEach((e, i) => { m.compose(p.set(e[0], e[1], e[2]), q.setFromAxisAngle(up, e[3]), s.set(e[4], e[5], e[6])); m2.multiplyMatrices(m, part.mw).toArray(all, i*16); });
      const L = part.layer ?? layer, sc = part.mw.getMaxScaleOnAxis(), tris = part.geo.index.count/3, low = part.mat.name !== 'nh-glass' && tris > 60 && tris*n > 6000 ? coarse(part.geo, CELL[name] ?? .1, sc) : null, lod = low && low.length < tris*2.4;
      const mk = () => { const a = new THREE.InstancedBufferAttribute(new Uint8Array(n*4), 4, true); a.setUsage(THREE.DynamicDrawUsage); return a; };
      const mesh = (index, share) => { const g = new THREE.BufferGeometry(); for (const k in part.geo.attributes) g.setAttribute(k, part.geo.attributes[k]); g.setIndex(index ?? part.geo.index); g.setAttribute('iA', share ? share.geometry.attributes.iA : mk()); g.setAttribute('iB', share ? share.geometry.attributes.iB : mk()); const o = new THREE.InstancedMesh(g, part.mat, share ? 1 : n); if (share) o.instanceMatrix = share.instanceMatrix; o.instanceMatrix.setUsage(THREE.DynamicDrawUsage); o.frustumCulled = false; o.matrixAutoUpdate = false; o.count = 0; o.name = 'nh-'+name; this.group.add(o); return o; };
      const near = mesh(); near.layers.set(lod ? 2 : L); let far = null, twin = null;
      if (lod) { far = mesh(low); far.layers.set(L); if (L === 0) { twin = mesh(low, near); twin.layers.set(1); twin.layers.enable(3); } } // the twin stands in for near models in the probe and the mirror
      part.geo.computeBoundingSphere(); r = Math.max(r, part.geo.boundingSphere.radius*sc); out.push({ near, far, twin, all }); }
    const set = { name, out, pos, A, B, n, d: dist, r: r+2 }; this.sets.push(set); return set;
  }
  update(camera, force) {
    const e = camera.matrixWorld.elements, x = e[12], y = e[13], z = e[14], dx = -e[8], dy = -e[9], dz = -e[10]; if (!force && (x-this.pos.x)**2+(y-this.pos.y)**2+(z-this.pos.z)**2 < 9 && dx*this.dir.x+dy*this.dir.y+dz*this.dir.z > .9962) return; this.pos.set(x, y, z); this.dir.set(dx, dy, dz);
    const l = Math.hypot(dx, dz) || 1, fx = dx/l, fz = dz/l, half = Math.atan(Math.tan((camera.fov ?? 60)*Math.PI/360)*(camera.aspect ?? 1.7))+.16, wide = Math.abs(dy) > .75, cs = Math.cos(half), sn = Math.sin(half), zoom = Math.min(3, Math.max(1, 55/(camera.fov ?? 55)));
    for (const s of this.sets) { let k = 0, kn = 0; const d2 = (s.d*zoom)**2, nd = ((s.name === 'great_tree' ? 70 : 34)*zoom+s.r)**2, pad = s.r+5, idx = this.idx ??= new Uint32Array(8192);
      for (let i = 0; i < s.n; i++) { const px = s.pos[i*3]-x, pz = s.pos[i*3+2]-z, r2 = px*px+pz*pz; if (r2 > d2) continue; if (r2 > 1600 && !wide) { const f = px*fx+pz*fz, r = Math.abs(-px*fz+pz*fx); if (r*cs-f*sn > pad) continue; } if (r2 < nd) { idx[k++] = idx[kn]; idx[kn++] = i; } else idx[k++] = i; }
      for (const o of s.out) { if (o.far) { this.fill(s, o.near, o.all, idx, 0, kn); this.fill(s, o.far, o.all, idx, kn, k); if (o.twin) { o.twin.count = kn; o.twin.visible = kn > 0; } } else this.fill(s, o.near, o.all, idx, 0, k); } }
  }
  fill(s, mesh, all, idx, from, to) {
    const k = to-from, M = mesh.instanceMatrix, a = mesh.geometry.attributes.iA, b = mesh.geometry.attributes.iB; mesh.count = k; mesh.visible = k > 0; if (!k) return;
    for (let j = 0; j < k; j++) { const i = idx[from+j]; M.array.set(all.subarray(i*16, i*16+16), j*16); for (let c = 0; c < 4; c++) { a.array[j*4+c] = s.A[i*4+c]; b.array[j*4+c] = s.B[i*4+c]; } }
    for (const [t, w] of [[M, 16], [a, 4], [b, 4]]) { t.clearUpdateRanges(); t.addUpdateRange(0, k*w); t.needsUpdate = true; }
  }
}
