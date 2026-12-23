import * as THREE from 'three';
// All plants of all species share one vertex buffer and one instance table; a pass is a single WEBGL_multi_draw call.
export const FETCH = /* glsl */`vec4 iA;vec3 iB;int lod;
#ifndef FIXED
uniform highp usampler2D uIdx;uniform highp sampler2D uInst;uniform int uHead;
#ifdef GL_ANGLE_multi_draw
#define DRAWID gl_DrawID
#else
uniform int uDraw;
#define DRAWID uDraw
#endif
void fetchInst(){uint h=texelFetch(uIdx,ivec2(uHead+DRAWID,0),0).r;uint k=(h&0xffffffu)+uint(gl_InstanceID);int i=int(texelFetch(uIdx,ivec2(int(k&4095u),int(k>>12)),0).r)*2;iA=texelFetch(uInst,ivec2(i&4095,i>>12),0);iB=texelFetch(uInst,ivec2((i+1)&4095,i>>12),0).xyz;lod=int(h>>24);}
#else
void fetchInst(){iA=vec4(0.,0.,0.,1.);iB=vec3(0.,.5,0.);lod=0;}
#endif
`;
const HEAD = 256, CAP = 4096*16; let full = false;
class Ids { constructor() { this.a = new Uint32Array(256); this.n = 0; } push(v) { if (this.n === this.a.length) { const b = new Uint32Array(this.n*2); b.set(this.a); this.a = b; } this.a[this.n++] = v; } }
export class Batch {
  constructor(renderer, srcs) {
    this.r = renderer; this.gl = renderer.getContext(); this.ext = this.gl.getExtension('WEBGL_multi_draw'); this.base = []; let n = 0; for (const s of srcs) { this.base.push(n); n += s.length/6; }
    const W = 4096, H = Math.ceil(n*2/W), d = new Float32Array(W*H*4); srcs.forEach((s, k) => { for (let i = 0, o = this.base[k]*8; i < s.length; i += 6, o += 8) { d[o] = s[i]; d[o+1] = s[i+1]; d[o+2] = s[i+2]; d[o+3] = s[i+3]; d[o+4] = s[i+4]; d[o+5] = s[i+5]; d[o+6] = k; } });
    this.inst = new THREE.DataTexture(d, W, H, THREE.RGBAFormat, THREE.FloatType); this.inst.needsUpdate = true; this.a = new Uint32Array(CAP); this.idx = new THREE.DataTexture(this.a, 4096, CAP/4096, THREE.RedIntegerFormat, THREE.UnsignedIntType); this.idx.internalFormat = 'R32UI'; this.idx.needsUpdate = true; this.lists = []; this.sets = [[], [], [], []]; this.loc = new WeakMap();
  }
  list() { const l = new Ids(); this.lists.push(l); return l; }
  uniforms(h) { return { uIdx: { value: this.idx }, uInst: { value: this.inst }, uHead: { value: h*HEAD } }; }
  part(set, e, list, lod) { this.sets[set].push({ e, list, lod }); }
  mesh(set, mat, name, depth) {
    const m = new THREE.Mesh(new THREE.InstancedBufferGeometry(), mat); m.name = name; m.frustumCulled = false; m.matrixAutoUpdate = false; m.layers.set(2); m.userData.set = set; const go = () => this.draw(set, m.geometry);
    // three.js binds program, buffers and uniforms, draws nothing (instanceCount 0), then this hook submits the batch
    if (depth) { m.castShadow = true; m.customDepthMaterial = depth; m.onAfterShadow = go; } else { m.receiveShadow = true; m.onAfterRender = go; } return m;
  }
  build(meshes) {
    const seen = new Map(), join = es => { // one buffer per attribute layout; geometry shared by main and shadow passes
      let v = 0, i = 0; for (const e of es) { seen.set(e, [i, v]); v += e.p.length/3; i += e.i.length; } const g = new THREE.InstancedBufferGeometry(), ix = new Uint32Array(i), put = (k, a, size, norm) => { const T = es[0][k].constructor, out = new T(v*size); for (const e of es) out.set(e[k], seen.get(e)[1]*size); g.setAttribute(a, new THREE.BufferAttribute(out, size, norm)); };
      for (const e of es) { const [o, b] = seen.get(e); for (let k = 0; k < e.i.length; k++) ix[o+k] = e.i[k]+b; } put('p', 'position', 3, false); put('n', 'normal', es[0].n.length/es[0].p.length*3, true); put('uv', 'uv', 2, false); put('c', 'color', 4, true); if (es[0].m) put('m', 'aM', 4, false); g.setIndex(new THREE.BufferAttribute(ix, 1)); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); return g; };
    const uniq = k => [...new Set([...this.sets[k], ...this.sets[k+2]].map(p => p.e))]; this.geos = [join(uniq(0)), join(uniq(1))];
    this.sets.forEach((ps, k) => { meshes[k].geometry = this.geos[k & 1]; ps.cnt = new Int32Array(ps.map(p => p.e.i.length)); ps.off = new Int32Array(ps.map(p => seen.get(p.e)[0]*4)); ps.num = new Int32Array(ps.length); });
  }
  flush() {
    const a = this.a; let o = HEAD*4; for (const l of this.lists) { if (o+l.n > CAP) { if (!full) console.warn('akagane: plant list full'); full = true; l.n = CAP-o; } l.o = o; a.set(l.a.subarray(0, l.n), o); o += l.n; }
    this.sets.forEach((ps, k) => { ps.forEach((p, i) => { a[k*HEAD+i] = p.list.o | p.lod << 24; ps.num[i] = p.list.n; }); }); this.idx.needsUpdate = true;
  }
  draw(set, g) {
    const gl = this.gl, s = this.sets[set]; let t = 0; for (let i = 0; i < s.length; i++) t += s.cnt[i]*s.num[i]; if (!t) return;
    if (this.ext) { this.ext.multiDrawElementsInstancedWEBGL(gl.TRIANGLES, s.cnt, 0, gl.UNSIGNED_INT, s.off, 0, s.num, 0, s.length); this.r.info.update(t, gl.TRIANGLES, 1); return; }
    const p = gl.getParameter(gl.CURRENT_PROGRAM); let u = this.loc.get(p); if (u === undefined) this.loc.set(p, u = gl.getUniformLocation(p, 'uDraw')); for (let i = 0; i < s.length; i++) if (s.num[i]) { gl.uniform1i(u, i); gl.drawElementsInstanced(gl.TRIANGLES, s.cnt[i], gl.UNSIGNED_INT, s.off[i], s.num[i]); this.r.info.update(s.cnt[i], gl.TRIANGLES, s.num[i]); }
  }
  dispose() { this.inst.dispose(); this.idx.dispose(); this.geos.forEach(g => g.dispose()); }
}
