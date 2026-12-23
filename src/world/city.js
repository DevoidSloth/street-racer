import { ROOT_URL } from '../base.js';
import * as THREE from 'three';
import { makeMaterials, COMMON, SKY_FS } from './shaders.js';
import { InstanceField } from './instances.js';
import { makeExtras } from './extras.js';
const DIR = `${ROOT_URL}assets/city/`;
const json = n => fetch(DIR + n).then(r => r.json()), bin = n => fetch(DIR + n).then(r => r.arrayBuffer());
const bitmap = async n => createImageBitmap(n instanceof Blob ? n : await fetch(DIR + n).then(r => r.blob()), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
function pixels(b) { const c = new OffscreenCanvas(b.width, b.height), g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(b, 0, 0); return g.getImageData(0, 0, b.width, b.height).data; }
async function atlas(n, aniso = 8, srgb = true) { const t = new THREE.Texture(await bitmap(n)); t.flipY = false; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = aniso; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.needsUpdate = true; return t; }
async function surfaces(n, srgb) { // 2 x 8 sheet of 1024 px tiles -> texture array
  const b = await bitmap(n), S = b.width/2, out = new Uint8Array(S*S*4*16), src = pixels(b), W = b.width*4;
  for (let i = 0; i < 16; i++) for (let y = 0; y < S; y++) { const o = ((i>>1)*S + y)*W + (i&1)*S*4; out.set(src.subarray(o, o + S*4), (i*S + y)*S*4); }
  const t = new THREE.DataArrayTexture(out, S, S, 16); t.format = THREE.RGBAFormat; t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.needsUpdate = true; return t;
}
async function volume(n, V, hdr) {
  const src = pixels(await bitmap(n)), N = V.n, W = N*V.cols, half = THREE.DataUtils.toHalfFloat, lut = new Uint16Array(256); for (let i = 0; i < 256; i++) lut[i] = half((i/255)**2*V.max);
  const out = hdr ? new Uint16Array(N*N*V.ny*4) : new Uint8Array(N*N*V.ny*4);
  // file is [y][z][x]; the 3D texture wants x, y, z
  for (let y = 0; y < V.ny; y++) for (let z = 0; z < N; z++) { let s = ((Math.floor(y/V.cols)*N + z)*W + (y % V.cols)*N)*4, o = (z*V.ny + y)*N*4; for (let x = 0; x < N; x++, s += 4, o += 4) for (let c = 0; c < 3; c++) out[o + c] = hdr ? lut[src[s + c]] : src[s + c]; }
  const t = new THREE.Data3DTexture(out, N, V.ny, N); t.type = hdr ? THREE.HalfFloatType : THREE.UnsignedByteType; t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 4; t.needsUpdate = true; return t;
}
const F32 = Float32Array;
class Builder { // world-space solid geometry of one chunk
  constructor(v, i) { this.p = new F32(v*3); this.n = new Int8Array(v*4); this.c = new Uint8Array(v*4); this.m = new Uint8Array(v*4); this.i = new Uint32Array(i); this.v = 0; this.k = 0; }
  geo() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(this.p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(this.n, 4, true)); g.setAttribute('color', new THREE.BufferAttribute(this.c, 4, true)); g.setAttribute('_m', new THREE.BufferAttribute(this.m, 4)); g.setIndex(new THREE.BufferAttribute(this.i, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g; }
}
const BITS = i => { let n = 0; while (i) { n += i&1; i >>= 1; } return n; };
const GRID = 8, thin = (ex, q, M) => { const a = ex[q+1]-ex[q], b = ex[q+3]-ex[q+2], c = ex[q+5]-ex[q+4]; return M[3] === 0 && (a < 16) + (b < 16) + (c < 16) > 1; };
// pass 0: everything that reads at a distance; pass 1: rods, brackets and slats, dropped far away
function expandBoxes(b, B, fr, fi, ex, mt, fc, mats, a, e, pass) {
  const { p, n, c, m, i: I } = b;
  for (let k = a; k < e; k++) {
    const f = fi[k]*6, ox = fr[f], oz = fr[f+1], ux = fr[f+2], uz = fr[f+3], fx = fr[f+4], fz = fr[f+5], q = k*6, u0 = ex[q]/100, u1 = ex[q+1]/100, y0 = ex[q+2]/100, y1 = ex[q+3]/100, v0 = ex[q+4]/100, v1 = ex[q+5]/100, M = mats[mt[k]], bits = fc[k], dk = v1-v0 > .1 ? 128 : 204; if (thin(ex, q, M) !== !!pass) continue;
    const put = (u, y, v, nx, ny, nz, ao) => { const o = b.v++, o4 = o*4; p[o*3] = ox+ux*u+fx*v; p[o*3+1] = y; p[o*3+2] = oz+uz*u+fz*v; n[o4] = nx*127; n[o4+1] = ny*127; n[o4+2] = nz*127; c[o4] = M[0]; c[o4+1] = M[1]; c[o4+2] = M[2]; c[o4+3] = M[3]; m[o4] = M[4]; m[o4+1] = M[5]; m[o4+2] = M[6]; m[o4+3] = ao; };
    const quad = () => { const o = b.v; I[b.k++] = o; I[b.k++] = o+1; I[b.k++] = o+2; I[b.k++] = o; I[b.k++] = o+2; I[b.k++] = o+3; };
    if (bits&1) { quad(); put(u0, y0, v1, fx, 0, fz, 255); put(u1, y0, v1, fx, 0, fz, 255); put(u1, y1, v1, fx, 0, fz, 255); put(u0, y1, v1, fx, 0, fz, 255); }
    if (bits&2) { quad(); put(u1, y0, v1, ux, 0, uz, 255); put(u1, y0, v0, ux, 0, uz, dk); put(u1, y1, v0, ux, 0, uz, dk); put(u1, y1, v1, ux, 0, uz, 255); }
    if (bits&4) { quad(); put(u0, y0, v0, -ux, 0, -uz, dk); put(u0, y0, v1, -ux, 0, -uz, 255); put(u0, y1, v1, -ux, 0, -uz, 255); put(u0, y1, v0, -ux, 0, -uz, dk); }
    if (bits&8) { quad(); put(u0, y1, v1, 0, 1, 0, 255); put(u1, y1, v1, 0, 1, 0, 255); put(u1, y1, v0, 0, 1, 0, dk); put(u0, y1, v0, 0, 1, 0, dk); }
    if (bits&16) { const a2 = dk*.8, d2 = 204; quad(); put(u0, y0, v0, 0, -1, 0, a2); put(u1, y0, v0, 0, -1, 0, a2); put(u1, y0, v1, 0, -1, 0, d2); put(u0, y0, v1, 0, -1, 0, d2); }
    if (bits&32) { quad(); put(u1, y0, v0, -fx, 0, -fz, 255); put(u0, y0, v0, -fx, 0, -fz, 255); put(u0, y1, v0, -fx, 0, -fz, 255); put(u1, y1, v0, -fx, 0, -fz, 255); }
  }
}
function plain(g, mw) { // node transform + quantised attributes -> plain arrays
  const P = g.attributes.position, N = g.attributes.normal, C = g.attributes.color, M = g.attributes._m, n = P.count, o = { n, p: new F32(n*3), nr: new F32(n*3), c: new Uint8Array(n*4), m: new Uint8Array(n*4), i: g.index.array }, v = new THREE.Vector3();
  for (let i = 0; i < n; i++) { v.fromBufferAttribute(P, i).applyMatrix4(mw); o.p[i*3] = v.x; o.p[i*3+1] = v.y; o.p[i*3+2] = v.z; v.fromBufferAttribute(N, i).normalize(); o.nr[i*3] = v.x; o.nr[i*3+1] = v.y; o.nr[i*3+2] = v.z; for (let k = 0; k < 4; k++) { o.c[i*4+k] = Math.round(C.getComponent(i, k)*255); o.m[i*4+k] = M.getComponent(i, k); } }
  return o;
}
// faces of neighbouring chunks share one draw
function joinQ(L) {
  const g = new THREE.BufferGeometry(), nv = L.reduce((a, o) => a + o.geometry.attributes.position.count, 0), ni = L.reduce((a, o) => a + o.geometry.index.count, 0), P = new F32(nv*3), I = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni), v3 = new THREE.Vector3(), out = {}; let o = 0, k = 0;
  for (const m of L) { const G = m.geometry, p = G.attributes.position, n = p.count; for (let i = 0; i < n; i++) { v3.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); P[(o+i)*3] = v3.x; P[(o+i)*3+1] = v3.y; P[(o+i)*3+2] = v3.z; }
    for (const [nm_, a] of Object.entries(G.attributes)) { if (nm_ === 'position') continue; const t = out[nm_] ??= new THREE.BufferAttribute(new (a.isInterleavedBufferAttribute ? a.data.array : a.array).constructor(nv*a.itemSize), a.itemSize, a.normalized); if (a.isInterleavedBufferAttribute) { for (let i = 0; i < n; i++) for (let j = 0; j < a.itemSize; j++) t.array[(o+i)*a.itemSize+j] = a.data.array[i*a.data.stride + a.offset + j]; } else t.array.set(a.array.subarray(0, n*a.itemSize), o*a.itemSize); }
    const ix = G.index.array; for (let i = 0; i < ix.length; i++) I[k++] = ix[i] + o; o += n; }
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); for (const [n, a] of Object.entries(out)) g.setAttribute(n, a); g.setIndex(new THREE.BufferAttribute(I, 1)); return g;
}
function append(b, s) { const o = b.v, n = s.n; for (let i = 0; i < n*3; i++) b.p[o*3+i] = s.p[i]; for (let i = 0; i < n; i++) { const v = (o+i)*4; b.n[v] = s.nr[i*3]*127; b.n[v+1] = s.nr[i*3+1]*127; b.n[v+2] = s.nr[i*3+2]*127; } b.c.set(s.c, o*4); b.m.set(s.m, o*4); b.v += n; for (let i = 0; i < s.i.length; i++) b.i[b.k++] = s.i[i] + o; }
// neon: outlines in the plane of their sign, swept into three-edged glass with mitred corners
function sweep(b, T, a, e, q0) {
  let q = q0; const { p, n, c, m, i: I } = b;
  for (let k = a; k < e; k++) {
    const L = T.num[k], cl = T.att[k*6], fl = T.att[k*6+1], dead = fl === 255, r = T.att[k*6+5]/1000, o = T.pl[k]*9, ox = T.fr[o], oy = T.fr[o+1], oz = T.fr[o+2], rx = T.fr[o+3], ry = T.fr[o+4], rz = T.fr[o+5], ux = T.fr[o+6], uy = T.fr[o+7], uz = T.fr[o+8], nx = ry*uz-rz*uy, ny = rz*ux-rx*uz, nz = rx*uy-ry*ux, v0 = b.v;
    for (let i = 0; i < L; i++) {
      const h = cl ? (i+L-1) % L : Math.max(0, i-1), j = cl ? (i+1) % L : Math.min(L-1, i+1), x = T.pts[(q+i)*2]/1000, y = T.pts[(q+i)*2+1]/1000; let ax = x-T.pts[(q+h)*2]/1000, ay = y-T.pts[(q+h)*2+1]/1000, bx = T.pts[(q+j)*2]/1000-x, by = T.pts[(q+j)*2+1]/1000-y; const la = Math.hypot(ax, ay) || 1, lb = Math.hypot(bx, by) || 1; ax /= la; ay /= la; bx /= lb; by /= lb; let tx = ax+bx, ty = ay+by; const lt = Math.hypot(tx, ty) || 1; tx /= lt; ty /= lt; const qx = lb > 1e-6 && (bx || by) ? bx : ax, qy = lb > 1e-6 && (bx || by) ? by : ay, w = r/Math.min(1, Math.max(.5, tx*qx+ty*qy)), mx = -ty, my = tx;
      for (let s = 0; s < 3; s++) { const g = 1-s, z = s === 1 ? r : 0, X = x+mx*w*g, Y = y+my*w*g, v = b.v++, v4 = v*4, na = mx*g*.9, nb = my*g*.9, nn = s === 1 ? 1 : .43; p[v*3] = ox+rx*X+ux*Y+nx*z; p[v*3+1] = oy+ry*X+uy*Y+ny*z; p[v*3+2] = oz+rz*X+uz*Y+nz*z; n[v4] = (rx*na+ux*nb+nx*nn)*126; n[v4+1] = (ry*na+uy*nb+ny*nn)*126; n[v4+2] = (rz*na+uz*nb+nz*nn)*126; c[v4] = T.att[k*6+2]; c[v4+1] = T.att[k*6+3]; c[v4+2] = T.att[k*6+4]; c[v4+3] = dead ? 0 : 118; m[v4] = 16; m[v4+1] = 60; m[v4+2] = dead ? 0 : fl; m[v4+3] = 255; }
    }
    for (let i = 0; i < L-1+cl; i++) { const A = v0+i*3, B = v0+((i+1) % L)*3; for (let s = 0; s < 2; s++) { I[b.k++] = A+s; I[b.k++] = A+s+1; I[b.k++] = B+s+1; I[b.k++] = A+s; I[b.k++] = B+s+1; I[b.k++] = B+s; } }
    q += L;
  }
}

export async function createCity({ renderer, loadGLB, uniforms }) {
  const [data, pl, bx, cityG, libG, alb, nrm, rooms, boards, glyphs] = await Promise.all([json('city.json'), json('placements.json'), bin('boxes.bin'), loadGLB(DIR + 'city.glb'), loadGLB(DIR + 'lib.glb'), surfaces('surf_albedo.webp', true), surfaces('surf_nrm.webp', false), atlas('rooms.webp', 4), atlas('boards.webp', 16), atlas('signs.webp', 16, false)]);
  const part = k => bx.slice(pl.pack[k][0], pl.pack[k][0] + pl.pack[k][1]), tx = part('tubes'), gx = part('glyphs'), leaf = await atlas(new Blob([part('leaf')], { type: 'image/webp' }), 8);
  const V = data.lightVolume, [lv, ld] = await Promise.all([volume(V.file, V, true), volume(V.dir, V, false)]);
  const mats = makeMaterials(uniforms, { alb, nrm, rooms, boards, glyphs, leaf, lv, ld, lvh: V.height }), group = new THREE.Group(); group.name = 'city';
  const meshes = g => { const r = []; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (o.isMesh) r.push(o); }); return r; }, owner = o => /^(chunk|skyline|[a-z])/.test(o.parent.name) && !o.parent.isScene && o.parent !== o ? (o.parent.name && o.parent.type !== 'Scene' && o.parent.parent ? o.parent.name : o.name) : o.name;
  const nm = o => { let q = o; while (q.parent && q.parent.parent) q = q.parent; return q.name; };
  // library
  const lib = {}; for (const o of meshes(libG)) (lib[nm(o)] ??= []).push({ mat: o.material.name, geo: o.geometry, mw: o.matrixWorld.clone() });
  // boxes
  const B = pl.boxes, nF = B.frames, nB = B.count; let off = 0; const take = (T, n) => { const a = new T(bx, off, n); off += Math.ceil(a.byteLength/4)*4; return a; };
  const fr = take(F32, nF*6), fi = take(Uint32Array, nB), ex = take(Int16Array, nB*6), mt = take(Uint16Array, nB), fc = take(Uint8Array, nB);
  const TB = pl.tubes; let o2 = 0; const tk = (T, n) => { const a = new T(tx, o2, n); o2 += Math.ceil(a.byteLength/4)*4; return a; }, tubes = { fr: tk(F32, TB.planes*9), pl: tk(Uint32Array, TB.polys), num: tk(Uint16Array, TB.polys), att: tk(Uint8Array, TB.polys*6), pts: tk(Int16Array, TB.pts*2) }, tch = {}; for (const [c, ...r] of TB.chunks) tch[c] = r;
  const chunks = {}; for (const [c, a, e, q] of B.chunks) chunks[c] = { a, e, q }; const quads = {}, soft = {}, cell = k => k === 1000 ? 1000 : (Math.floor(k/GRID)>>1)*50 + ((k % GRID)>>1);
  for (const o of meshes(cityG)) { const n = nm(o), k = n === 'skyline' ? 1000 : +n.split('_')[1]; const c = chunks[k] ??= { a: 0, e: 0, q: 0 };
    if (o.material.name === 'solid') quads[k] = plain(o.geometry, o.matrixWorld);
    else if (k === 1000) { const m = new THREE.Mesh(o.geometry, mats[o.material.name]); m.applyMatrix4(o.matrixWorld); m.matrixAutoUpdate = false; m.updateMatrixWorld(); m.name = n + '-' + o.material.name; m.frustumCulled = false; m.renderOrder = 1.5; group.add(m); }
    else (soft[cell(k) + '-' + o.material.name] ??= []).push(o); }
  for (const [n, L] of Object.entries(soft)) { const mt_ = n.split('-')[1], g = joinQ(L), m = new THREE.Mesh(g, mats[mt_]); m.name = 'face-' + n; m.matrixAutoUpdate = false; m.renderOrder = 1; group.add(m); }
  // lettering: one packed record per glyph quad
  { const G = pl.glyphs.map(g => [cell(g[0]), g[1]]), N = G.reduce((a, g) => a + g[1], 0); let o = 0; const t = (T, n) => { const a = new T(gx, o, n); o += a.byteLength; return a; }, gp = t(F32, N*12), gu = t(Uint16Array, N*4), gn = t(Int8Array, N*4), gc = t(Uint8Array, N*4), gm = t(Uint8Array, N*4), gw = t(F32, N*2); let b0 = 0; const by = {}; for (const [k, n] of G) { (by[k] ??= []).push([b0, n]); b0 += n; }
    for (const [k_, R] of Object.entries(by)) { const k = +k_, src = []; for (const [a, n] of R) for (let i = 0; i < n; i++) src.push(a+i); const n = src.length;
      const pos = new F32(n*12); for (let i = 0; i < n; i++) pos.set(gp.subarray(src[i]*12, src[i]*12+12), i*12);
      const g = new THREE.BufferGeometry(), nr = new Int8Array(n*16), uv = new Uint16Array(n*8), c = new Uint8Array(n*16), m = new Uint8Array(n*16), w = new F32(n*8), ix = n*4 > 65535 ? new Uint32Array(n*6) : new Uint16Array(n*6);
      for (let i = 0; i < n; i++) { const B_ = src[i], q = B_*4; for (let v = 0; v < 4; v++) { const a = (i*4+v)*4; for (let j = 0; j < 4; j++) { nr[a+j] = gn[q+j]; c[a+j] = gc[q+j]; m[a+j] = gm[q+j]; } const u = (i*4+v)*2; uv[u] = gu[q + (v === 1 || v === 2 ? 2 : 0)]; uv[u+1] = gu[q + (v < 2 ? 1 : 3)]; w[u] = gw[B_*2]; w[u+1] = gw[B_*2+1]; } const a = i*4, x = i*6; ix[x] = a; ix[x+1] = a+1; ix[x+2] = a+2; ix[x+3] = a; ix[x+4] = a+2; ix[x+5] = a+3; }
      g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nr, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2, true)); g.setAttribute('color', new THREE.BufferAttribute(c, 4, true)); g.setAttribute('_m', new THREE.BufferAttribute(m, 4)); g.setAttribute('_w', new THREE.BufferAttribute(w, 2)); g.setIndex(new THREE.BufferAttribute(ix, 1));
      const o_ = new THREE.Mesh(g, mats.glyph); o_.matrixAutoUpdate = false; o_.name = 'glyph-' + k; o_.renderOrder = 2; if (k === 1000) o_.frustumCulled = false; group.add(o_);
    } }
  let tris = 0; const order = [];
  for (const [k, c] of Object.entries(chunks)) {
    const Q = quads[k], t = tch[k], v = c.q*4 + (Q?.n ?? 0) + (t ? t[3]*3 : 0), i = c.q*6 + (Q?.i.length ?? 0) + (t ? t[4]*12 : 0);
    const b = new Builder(v, i); expandBoxes(b, B, fr, fi, ex, mt, fc, B.mats, c.a, c.e, 0); if (Q) append(b, Q); const near = b.k; expandBoxes(b, B, fr, fi, ex, mt, fc, B.mats, c.a, c.e, 1); if (t) sweep(b, tubes, t[0], t[1], t[2]);
    const m = new THREE.Mesh(b.geo(), mats.solid); m.name = 'chunk-' + k; m.matrixAutoUpdate = false; const full = b.k; m.geometry.computeBoundingSphere(); const sc = m.geometry.boundingSphere.center; if (+k !== 1000) order.push([m, sc]); m.onBeforeRender = (r, s, cam) => { const w = cam.matrixWorld.elements, d = Math.hypot(w[12]-sc.x, w[14]-sc.z), lim = cam.layers.mask & 4 ? 185*(cam.projectionMatrix.elements[5]/1.8) : 105; m.geometry.setDrawRange(0, d > lim ? near : full); }; if (+k === 1000) { m.frustumCulled = false; m.renderOrder = 1.4; } group.add(m); tris += i/3; await 0;
  }
  // instanced street furniture and facade modules: [draw distance, layer]
  const RANGE = { ac: [54, 2], laundry: [70, 2], dish: [90, 2], hvac: [170, 2], tank: [200, 2], antenna: [250, 2], lantern: [165, 0], rail: [230, 0], barrier: [260, 0], chevron: [260, 0], lamp: [340, 0], lamp2: [260, 0], pole: [180, 2], tree: [200, 0], planter: [110, 2], bike: [65, 2], scooter: [75, 2], crates: [70, 2], bins: [75, 2], pot: [75, 2], gacha: [55, 2], busstop: [220, 0], bollard: [110, 2], cone: [150, 0], container: [520, 0], crane: [1200, 0], traffic: [220, 0], vending: [125, 0], person: [80, 2], cat: [38, 2], bags: [60, 2], boxes: [60, 2], stools: [60, 2], gas: [55, 2], tyres: [60, 2], rack: [60, 2], bargain: [60, 2], umbrellas: [45, 2], bench: [70, 2], statue: [50, 2], aboard: [80, 2], signpost: [140, 2], worklamp: [130, 2], rubble: [60, 2], kvan: [150, 2], ktruck: [150, 2], hatch: [150, 2], sedan: [150, 2], taxi: [150, 0], coupe: [150, 2], box: [220, 0], tarp: [170, 2] };
  const field = new InstanceField(group);
  for (const [t, list] of Object.entries(pl.types)) if (lib[t]) { const [d, layer] = RANGE[t] ?? RANGE[t.replace(/\d+$/, '')] ?? [90, 2]; for (const L of lib[t]) field.add(t, L.geo, L.mw, L.mat === 'sign' ? mats.sign : L.mat === 'leaf' ? mats.leaf : mats.solidInst, list, d, /^vending/.test(t) && L.mat !== 'sign' ? 2 : layer); } else console.warn('city: no model', t);
  const ex2 = makeExtras({ data, lib, mats, group, uniforms, COMMON, SKY_FS });
  group.traverse(o => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = false; } });
  return { group, data, mats, tris, lightVolume: { map: lv, dir: ld, height: V.height, glsl: COMMON }, update(dt, camera, time) { if (uniforms.uTime && time !== undefined) uniforms.uTime.value = time; for (const [m, c] of order) m.renderOrder = .1 + Math.hypot(c.x-camera.position.x, c.z-camera.position.z)*.001; field.update(camera); ex2.update(dt, camera, time ?? 0); }, dispose() {
    // everything this map made; textures handed in through the shared uniforms (light map, probe...) stay
    const keep = new Set(Object.values(uniforms).map(u => u?.value).filter(v => v?.isTexture)), M = new Set(Object.values(mats).filter(m => m?.isMaterial)), T = new Set([alb, nrm, rooms, boards, glyphs, leaf, lv, ld]);
    group.traverse(o => { o.geometry?.dispose(); if (o.isInstancedMesh) o.dispose(); for (const m of [o.material].flat()) if (m) M.add(m); });
    for (const m of M) { for (const u of Object.values(m.uniforms ?? {})) for (const v of [u?.value].flat()) if (v?.isTexture) T.add(v); if (m.map) T.add(m.map); m.dispose(); }
    for (const t of T) if (t && !keep.has(t)) { t.dispose(); t.image?.close?.(); }
  } };
}
