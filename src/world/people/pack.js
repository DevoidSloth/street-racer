import * as THREE from 'three';
// Packs written by blender/people/pack.py: gzip( u32 json length, u32 0, json, vertices 24 B each, u16 indices )
export async function unzip(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`); let b = await r.arrayBuffer(); const h = new Uint8Array(b, 0, 2);
  if (h[0] === 31 && h[1] === 139) b = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const n = new DataView(b).getUint32(0, true); if (n > b.byteLength) throw new Error('not a pack: '+url); return { json: JSON.parse(new TextDecoder().decode(new Uint8Array(b, 8, n))), buf: b, at: 8+n };
}
/** Join packs into one geometry; every item gets { first, count } per level of detail. */
export function join(packs) {
  let nv = 0, ni = 0; for (const p of packs) { nv += p.json.nv; ni += p.json.ni; }
  const P = new Int16Array(nv*4), N = new Int8Array(nv*4), UV = new Uint16Array(nv*2), B = new Uint8Array(nv*4), W = new Uint8Array(nv*4), I = new Uint32Array(ni), items = {}; let v = 0, i = 0;
  for (const p of packs) {
    const k = p.json.nv, s16 = new Int16Array(p.buf, p.at, k*12), u16 = new Uint16Array(p.buf, p.at, k*12), s8 = new Int8Array(p.buf, p.at, k*24), u8 = new Uint8Array(p.buf, p.at, k*24);
    for (let a = 0; a < k; a++) { const o = (v+a)*4, h = a*12, b = a*24; for (let c = 0; c < 4; c++) { P[o+c] = s16[h+c]; B[o+c] = u8[b+16+c]; W[o+c] = u8[b+20+c]; } N[o] = s8[b+8]; N[o+1] = s8[b+9]; N[o+2] = s8[b+10]; N[o+3] = u8[b+11] >> 1; UV[(v+a)*2] = u16[h+6]; UV[(v+a)*2+1] = u16[h+7]; }
    const ix = new Uint16Array(p.buf, p.at+k*24, p.json.ni);
    for (const [name, it] of Object.entries(p.json.items)) { it.name = name; it.lod = it.lods.map(([v0, , i0, n]) => { for (let q = 0; q < n; q++) I[i+i0+q] = ix[i0+q]+v+v0; return { first: i+i0, count: n }; }); items[name] = it; }
    v += k; i += p.json.ni;
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('aP', new THREE.BufferAttribute(P, 4)); g.setAttribute('aN', new THREE.BufferAttribute(N, 4, true)); g.setAttribute('aUv', new THREE.BufferAttribute(UV, 2, true)); g.setAttribute('aB', new THREE.BufferAttribute(B, 4)); g.setAttribute('aW', new THREE.BufferAttribute(W, 4, true)); g.setIndex(new THREE.BufferAttribute(I, 1)); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5); return { geometry: g, items, verts: nv };
}
/** One webp contact sheet -> texture array, tile by tile, without a copy on the JS side. */
export async function sheet(renderer, url, n, cols, count, srgb, out = n) {
  const blob = await fetch(url).then(r => { if (!r.ok) throw new Error(url); return r.blob(); }), o = { premultiplyAlpha: 'none', colorSpaceConversion: 'none', resizeWidth: out, resizeHeight: out, resizeQuality: 'high' }, im = []; for (let i = 0; i < count; i++) im.push(await createImageBitmap(blob, i%cols*n, (i/cols|0)*n, n, n, o));
  const gl = renderer.getContext(), t = new THREE.DataArrayTexture(null, out, out, count); t.format = THREE.RGBAFormat; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.source.dataReady = false; t.needsUpdate = true; renderer.initTexture(t);
  gl.activeTexture(gl.TEXTURE0); renderer.state.bindTexture(gl.TEXTURE_2D_ARRAY, renderer.properties.get(t).__webglTexture); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); im.forEach((b, i) => gl.texSubImage3D(gl.TEXTURE_2D_ARRAY, 0, 0, 0, i, out, out, 1, gl.RGBA, gl.UNSIGNED_BYTE, b)); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); renderer.resetState(); im.forEach(b => b.close()); return t;
}
/** Hair strands: 4 tiles across, root at v = 0. r = brightness of the strand, a = coverage. */
export function strands() {
  const W = 512, H = 256, c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d', { willReadFrequently: true }); let s = 7; const r = () => (s = s*16807%2147483647)/2147483647; x.lineCap = 'round';
  for (let t = 0; t < 4; t++) { x.save(); x.beginPath(); x.rect(t*128+1, 0, 126, H); x.clip(); const n = 60+t*10; for (let i = 0; i < n; i++) { const u = (r()+r())*.5, a = t*128+4+u*120, len = H*(.62+.45*r()), b = 95+r()*160|0, sw = (r()-.5)*26, ph = r()*6; x.strokeStyle = `rgb(${b},${b},${b})`; x.lineWidth = 1.6+r()*3.2; x.beginPath(); for (let k = 0; k <= 10; k++) { const v = k/10, y = v*len, X = a+(t*128+64-a)*v*v*.35+sw*v*v+Math.sin(v*3+ph)*2.5*v; k ? x.lineTo(X, y) : x.moveTo(X, y); } x.stroke(); } x.restore(); }
  const d = x.getImageData(0, 0, W, H), q = d.data; for (let i = 0; i < q.length; i += 4) if (!q[i+3]) q[i] = q[i+1] = q[i+2] = 150; const t = new THREE.DataTexture(new Uint8Array(q.buffer), W, H, THREE.RGBAFormat); t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = 4; t.needsUpdate = true; return t;
}
