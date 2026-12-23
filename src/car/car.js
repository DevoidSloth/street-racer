import { ROOT_URL } from '../base.js';
import * as THREE from 'three';
import { carMaterials } from './materials.js';
import { mergeParts, ORDER } from './surfaces.js';
import { Cabin, CABINS } from './cabin.js';
export { FINISHES } from './materials.js'; export { LIVERIES } from './livery.js';

// quantised files keep their scale on the node: bake it, the shaders work in metres
function plain(o) { const g = o.geometry; const P = g.attributes.position; if (P.array instanceof Float32Array && P.itemSize === 3) return g; const q = new Float32Array(P.count*3), v = new THREE.Vector3(); for (let i = 0; i < P.count; i++) v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld).toArray(q, i*3); g.setAttribute('position', new THREE.BufferAttribute(q, 3)); g.computeBoundingSphere(); g.boundingBox = null; return g; }
// rotating spokes smear into a disc whose opacity is the share of metal at that radius
function blurDisc(geo) { const P = geo.attributes.position, I = geo.index, n = 28; let rm = 0; for (let i = 0; i < P.count; i++) rm = Math.max(rm, Math.hypot(P.getX(i), P.getY(i))); const A = new Float32Array(n), Z = new Float32Array(n).fill(-9); let zs = 0; for (let i = 0; i < P.count; i++) zs += P.getZ(i); const sg = Math.sign(zs) || 1, x = i => P.getX(i), y = i => P.getY(i);
  for (let t = 0; t < I.count; t += 3) { const a = I.getX(t), b = I.getX(t+1), c = I.getX(t+2), ar = Math.abs((x(b)-x(a))*(y(c)-y(a))-(x(c)-x(a))*(y(b)-y(a)))/2, k = Math.min(n-1, Math.hypot(x(a)+x(b)+x(c), y(a)+y(b)+y(c))/3/rm*n | 0); A[k] += ar; Z[k] = Math.max(Z[k], sg*P.getZ(a)); }
  { const B = A.map((v, i) => { let s = 0, w = 0; for (let j = -2; j <= 2; j++) { const q = A[Math.min(n-1, Math.max(0, i+j))]/(Math.min(n-1, Math.max(0, i+j))+.5), g = 3-Math.abs(j); s += q*g; w += g; } return s/w*(i+.5); }); A.set(B); }   // no rings from single triangles
  const S = 64, pos = [], cov = [], idx = []; for (let k = 0; k < n; k++) { const r = (k+.5)/n*rm, c = Math.min(1, A[k]/(Math.PI*2*r*rm/n)); for (let j = 0; j <= S; j++) { const a = j/S*Math.PI*2; pos.push(Math.cos(a)*r, Math.sin(a)*r, sg*((Z[k] > -8 ? Z[k] : 0)-.004)); cov.push(c); if (k && j) { const q = k*(S+1)+j; idx.push(q-1, q, q-S-1, q-1, q-S-1, q-S-2); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('cov', new THREE.Float32BufferAttribute(cov, 1)); g.setAttribute('normal', new THREE.Float32BufferAttribute(pos.map((v, i) => i % 3 === 2 ? sg : 0), 3)); g.setIndex(idx); return g; }
// the shadow pass draws a lighter copy of the car: its triangles hang at the end of the first casting mesh, outside the normal draw range
function shadowTail(list, low) { if (!list || !low || list === low) return; const e = list.find(q => ['paint', 'tyre'].includes(q[0])), L = low.filter(q => ['paint', 'multi', 'lamp', 'whl', 'tyre'].includes(q[0])).map(q => q[1]); if (!e || !L.length) return;
  const g = e[1], n = g.attributes.position.count, add = L.reduce((a, q) => a+q.attributes.position.count, 0), base = g.index.count, idx = L.reduce((a, q) => a+(q.userData.main ?? q.index.count), 0), o = new THREE.BufferGeometry();
  for (const [k, a] of Object.entries(g.attributes)) { const q = new a.array.constructor((n+add)*a.itemSize); q.set(a.array); if (k === 'position') { let at = n*3; for (const l of L) { q.set(l.attributes.position.array, at); at += l.attributes.position.array.length; } } o.setAttribute(k, new THREE.BufferAttribute(q, a.itemSize, a.normalized)); }
  const I = new Uint32Array(base+idx); I.set(g.index.array); let at = base, off = n; for (const l of L) { const m = l.userData.main ?? l.index.count; for (let i = 0; i < m; i++) I[at++] = l.index.array[i]+off; off += l.attributes.position.count; }
  o.setIndex(new THREE.BufferAttribute(I, 1)); o.userData.main = base; o.userData.tail = idx; o.setDrawRange(0, base); o.boundingSphere = g.boundingSphere; e[1] = o; }
const _m = [0, 1, 2, 3].map(() => new THREE.Matrix4()), _s = new THREE.Matrix4(), _p = new THREE.Vector3(), LIM = [8, 25, 70];
// level of detail follows the size on screen: distance times lens, tested for the very camera that is about to draw (chase, replay, photo or trailer)
const live = new Set();
function hook(scene) { if (scene.userData.carLod) return; scene.userData.carLod = true; const old = scene.onBeforeRender; scene.onBeforeRender = function (r, s, cam, rt) { old?.call(this, r, s, cam, rt); if (!cam.isPerspectiveCamera || !(cam.layers.mask & 4)) return;
  const k = Math.tan(cam.fov*Math.PI/360)/.577/(cam.zoom || 1), L = []; for (const c of live) if (c.root.visible && c.scene === scene) { _p.setFromMatrixPosition(c.body.matrixWorld); const w = cam.matrixWorld.elements; L.push([Math.max(.1, Math.hypot(_p.x-w[12], _p.y-w[13], _p.z-w[14])-1.2)*k, c]); }
  L.sort((a, b) => a[0]-b[0]); L.forEach(([e, c], i) => { let l = 3; for (let j = 0; j < 3; j++) if (e < (j || !i || c.me ? LIM[j] : 4.5)*(c.level <= j ? 1.08 : 1)) { l = j; break; } c.setLevel(l); }); }; }
const cache = new Map();
export function loadCar(loader, id) {
  if (!cache.has(id)) cache.set(id, Promise.all([loader.loadAsync(`${ROOT_URL}assets/cars/${id}.glb`), fetch(`${ROOT_URL}assets/cars/${id}.json`).then(r => r.json())]).then(([g, meta]) => {
    const parts = {}; g.scene.updateMatrixWorld(true); g.scene.traverse(o => { if (!o.isMesh) return; let n = o.name, p = o; while (p && !/^(body|wheel|brake)/.test(p.name)) p = p.parent; if (p?.parent && /^(body|wheel|brake)/.test(p.parent.name)) p = p.parent; n = (p?.name ?? o.name).replace(/\.\d+$/, '').replace(/^(body_l1|body_l3|wheel_l1|wheel_l3|brake_l1|body_lod|wheel_lod|body|wheel_f|wheel_r|brake_f|brake_r).*$/, '$1');
      const geo = plain(o), c = geo.attributes.color ?? geo.attributes.color_1; if (c) { geo.setAttribute('aAO', c); geo.deleteAttribute('color'); } else { geo.setAttribute('aAO', new THREE.BufferAttribute(new Uint8Array(geo.attributes.position.count*3).fill(255), 3, true)); }
      const mn = o.material.name.replace(/\.\d+$/, '');
      if (mn === 'plate') { const P = geo.attributes.position, uv = new Float32Array(P.count*2); for (const s of [1, -1]) { let a = [9, 9], b = [-9, -9]; const E = f => { for (let i = 0; i < P.count; i++) if (P.getX(i)*s > 0) f(i, P.getZ(i), P.getY(i)); }; E((i, z, y) => { a = [Math.min(a[0], z), Math.min(a[1], y)]; b = [Math.max(b[0], z), Math.max(b[1], y)]; }); E((i, z, y) => { const t = (z-a[0])/(b[0]-a[0]); uv[i*2] = s > 0 ? 1-t : t; uv[i*2+1] = (y-a[1])/(b[1]-a[1]); }); } geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); }
      (parts[n] ??= []).push([mn, geo]); });
    for (const k of ['wheel_f', 'wheel_r']) { const q = parts[k]?.find(e => e[0] === 'spoke'); if (q) parts[k].push(['blur', blurDisc(q[1])]); }
    for (const [k, f] of [['body_l1', 'body_lod'], ['body_l3', 'body_lod'], ['wheel_l1', 'wheel_lod'], ['wheel_l3', 'wheel_lod']]) parts[k] ??= parts[f];
    { const q = parts.wheel_l1?.find(e => e[0] === 'spoke') ?? parts.wheel_f?.find(e => e[0] === 'spoke'); if (q && parts.wheel_l1 !== parts.wheel_lod) parts.wheel_l1.push(['blur', blurDisc(q[1])]); }
    const P = mergeParts(parts, meta); shadowTail(P.body, P.body_l1); shadowTail(P.body_l1, P.body_lod); for (const k of ['wheel_f', 'wheel_r']) shadowTail(P[k], P.wheel_l1);
    return { parts: P, meta };
  }));
  return cache.get(id);
}
export const DEFAULT_LOOK = { finish: 1, glow: null, dirt: .45 };

// folded pop-up lamps must fold in the shadow pass too, or the raised lid shades the closed one
const popDepth = uPop => { const m = new THREE.MeshDepthMaterial(); m.onBeforeCompile = s => { s.uniforms.uPop = uPop; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aAO;uniform vec4 uPop;').replace('#include <begin_vertex>', '#include <begin_vertex>\nif(aAO.w>.5&&uPop.w>.0){float a_=-uPop.z*uPop.w,c_=cos(a_),s_=sin(a_);vec2 q_=position.xy-uPop.xy;transformed.xy=uPop.xy+vec2(c_*q_.x-s_*q_.y,s_*q_.x+c_*q_.y)-vec2(.0,.11*uPop.w*uPop.w);}'); }; return m; };
export class Car {
  static async create(renderer, loader, U, id, look, { hero = true, plate } = {}) { const a = await loadCar(loader, id); return new Car(renderer, loader, U, id, a, { ...DEFAULT_LOOK, paint: a.meta.paint, rim: a.meta.rim, ...look }, hero, plate); }
  constructor(renderer, loader, U, id, { parts, meta }, look, hero, plate) {
    this.id = id; this.meta = meta; this.look = look; this.mat = carMaterials(renderer, U, meta, look, plate);
    this.root = new THREE.Group(); this.body = new THREE.Group(); this.root.add(this.body); this.wheels = []; this.blurs = []; this.brake = 0; this.sig = [0, 0, 0]; this.heat = [0, 0, 0, 0];
    const add = (list, parent, layer, cast, set) => { for (const [mn, geo] of list ?? []) { const m = new THREE.Mesh(geo, (set === 'r' && this.mat.R[mn]) || this.mat.M[mn]); m.layers.set(layer); m.castShadow = cast && ['paint', 'multi', 'tyre', 'whl'].includes(mn); m.receiveShadow = mn !== 'blur'; if (m.castShadow && meta.pop && geo.attributes.aAO) m.customDepthMaterial = this.popDepth ??= popDepth(this.mat.u.uPop); m.renderOrder = ORDER[mn] ?? 0; if (mn === 'blur') this.blurs.push([m, set === 'r' ? 1 : 0]); if (geo.userData.tail) { m.onBeforeShadow = () => geo.setDrawRange(geo.userData.main, geo.userData.tail); m.onAfterShadow = () => geo.setDrawRange(0, geo.userData.main); } parent.add(m); } };
    this.lods = [0, 1, 2, 3].map(() => new THREE.Group()); this.hiW = []; this.level = -1; const mir = new THREE.Group(); this.body.add(...this.lods, mir);
    add(parts.body, this.lods[0], 2, true); add(parts.body_l1, this.lods[1], 2, true); add(parts.body_lod, this.lods[2], 2, true); add(parts.body_l3, this.lods[3], 2, true); add(parts.body_l3, mir, 1, false);
    // light wheels: one instanced draw for all four
    const IM = this.im = new THREE.InstancedBufferAttribute(new Float32Array(64), 16), ball = new THREE.Sphere(new THREE.Vector3(0, .4, 0), 2.4), inst = (list, parent, layer) => { for (const [mn, geo] of list ?? []) { const m = new THREE.InstancedMesh(geo, this.mat.M[mn], 0); m.instanceMatrix = IM; m.count = 4; m.boundingSphere = ball; m.layers.set(layer); m.castShadow = layer === 2 && mn === 'whl'; m.receiveShadow = mn !== 'blur'; m.renderOrder = ORDER[mn] ?? 0; if (mn === 'blur') this.blurs.push([m, 0]); parent.add(m); } };
    inst(parts.wheel_l1, this.lods[1], 2); inst(parts.wheel_lod, this.lods[2], 2); inst(parts.wheel_l3, this.lods[3], 2); inst(parts.wheel_l3, mir, 1);
    [[1, -1, 'f'], [1, 1, 'f'], [-1, -1, 'r'], [-1, 1, 'r']].forEach(([fx, s, k]) => {
      const tr = k === 'f' ? meta.trackF : meta.trackR, hub = new THREE.Group(), steer = new THREE.Group(), spin = new THREE.Group(), flip = new THREE.Group(), br = new THREE.Group();
      const Rw = k === 'f' ? meta.R : meta.Rr ?? meta.R; hub.position.set(fx*meta.wb/2, Rw, s*tr); hub.rotation.x = -s*(meta.camber?.[k === 'f' ? 0 : 1] ?? 0)*Math.PI/180; hub.add(steer); steer.add(spin, br); spin.add(flip); if (s > 0) { flip.rotation.y = Math.PI; br.scale.z = -1; }
      add(parts['wheel_'+k], flip, 2, true, k); add(parts['brake_'+k], br, 2, false, 'brake'); this.hiW.push(flip, br); this.body.add(hub); this.wheels.push({ hub, steer, spin, flip, R: Rw, base: tr*s, sc: k === 'f' ? [1, 1] : [Rw/meta.R, (meta.tw?.[1] ?? 1)/(meta.tw?.[0] ?? 1)] });
    });
    this.setLevel(0); live.add(this);
    this.halfL = (meta.xF-meta.xR)/2; this.midX = (meta.xF+meta.xR)/2; this.halfW = meta.halfW;
    this.cabin = CABINS.has(id) ? new Cabin(this, { renderer, loader, U, hero }) : null;
  }
  setLevel(l) { if (l === this.level) return; this.level = l; this.lods.forEach((g, i) => { g.visible = i === l; }); for (const g of this.hiW) g.visible = l === 0; }
  // pop-up lamps stay folded in daylight
  sunny() { if (!this.scene) return false; if (!this.sunL?.parent) this.sunL = this.scene.children.find(o => o.isDirectionalLight); return (this.sunL?.intensity ?? 0) > 1.2; }
  // triangles and draw calls of every level, cabin not counted
  stats() { const c = o => { let t = 0, d = 0; o.traverse(m => { if (m.isMesh) { d++; t += (m.geometry.userData.main ?? m.geometry.index.count)/3*(m.isInstancedMesh ? 4 : 1); } }); return [t, d]; }, r = this.lods.map(c); for (const g of this.hiW) { const [t, d] = c(g); r[0][0] += t; r[0][1] += d; } return r; }
  setLook(l) { Object.assign(this.look, l); this.mat.setLook(this.look); }
  // s: vehicle or network sample
  pose(s, dt, dist = 0) {
    this.root.position.set(s.x, s.y ?? 0, s.z); this.root.rotation.y = s.h;
    this.body.rotation.set(s.roll ?? 0, 0, s.pitch ?? 0, 'YXZ'); this.body.position.y = s.heave ?? 0;
    for (let i = 0; i < 4; i++) { const w = this.wheels[i], q = s.wheels?.[i];
      const sp = q ? q.spin : (w.a = (w.a ?? 0)+((i < 2 ? s.omegaF : s.omegaR) ?? s.speed/this.meta.R)*dt); w.spin.rotation.z = -(sp % (Math.PI*2)); if (i < 2) w.steer.rotation.y = -(s.steerAngle ?? 0);
      // the wheel swings on its arms: going up it tucks in and leans, which keeps the tyre under the wing (measured on the bodies, clear up to 12 cm)
      const up = q?.comp ?? -(s.heave ?? 0), c = Math.max(0, up), sd = Math.sign(w.base); w.hub.position.y = w.R-.007+up; w.hub.position.z = w.base-sd*c*.5; w.hub.rotation.x = -sd*((this.meta.camber?.[i < 2 ? 0 : 1] ?? 0)*Math.PI/180+c*1.4); }
    this.brake += ((s.brake > .05 ? 1 : 0)-this.brake)*Math.min(1, dt*18);
    const k = Math.min(1, dt*14), S = this.sig, on = v => (v && (performance.now()/360 & 1)) ? 1 : 0; S[0] += (((s.gear < 0 || (s.reverse ?? false) || (s.speed ?? 0) < -.6) ? 1 : 0)-S[0])*k; S[1] += (on(s.left || s.hazard)-S[1])*k; S[2] += (on(s.right || s.hazard)-S[2])*k; this.mat.u.uSig.value.set(this.brake, S[0], S[1], S[2]); this.mat.u.uLamps.value = s.lights ?? 1;
    if (this.meta.pop) { const up = this.look.popups ?? s.popups ?? ((s.lights ?? 1) > .5 && !this.sunny()); const w = this.mat.u.uPop.value; w.w = this.popInit ? w.w+Math.max(-dt*2.2, Math.min(dt*2.2, (up ? 0 : 1)-w.w)) : (this.popInit = !!this.scene, up ? 0 : 1); }
    for (const i of [0, 1]) { const om = Math.abs((i ? s.omegaR : s.omegaF) ?? (s.speed ?? 0)/this.meta.R), q = Math.min(1, Math.max(0, (om-20)/46)); this.mat.spin[i].value = q*q*(3-2*q); } for (const [m, i] of this.blurs) m.visible = this.mat.spin[i].value > .02;
    this.mat.u.uSpeed.value = Math.min(1, Math.abs(s.speed ?? 0)/50);
    this.discHeat = Math.max(0, Math.min(1, (this.discHeat ?? 0)+(this.brake*Math.min(1, Math.abs(s.speed ?? 0)/40)*.6-.22)*dt)); this.mat.u.uHeat.value = this.discHeat**2*2.6;
    this.wheels.forEach((w, i) => { for (const o of [w.hub, w.steer, w.spin, w.flip]) o.updateMatrix(); _m[i].copy(w.hub.matrix).multiply(w.steer.matrix).multiply(w.spin.matrix).multiply(w.flip.matrix).multiply(_s.makeScale(w.sc[0], w.sc[0], w.sc[1])).toArray(this.im.array, i*16); }); this.im.needsUpdate = true;
    if (!this.scene) { let o = this.root; while (o.parent) o = o.parent; if (o.isScene) { this.scene = o; hook(o); } }
    this.mat.u.uDetail.value = dist < 9 ? 1 : dist < 25 ? .6 : .2;
    this.cabin?.update(s, dt);
  }
  // packed data for the ground shader
  pack(U, i, lights = 1) { const h = this.root.rotation.y, c = Math.cos(h), s = Math.sin(h), p = this.root.position; U.uCarA.value[i].set(p.x+c*this.midX, p.z-s*this.midX, c, s); U.uCarB.value[i].set(this.halfL, this.halfW, this.brake, lights); const g = this.mat.u.uGlow.value; U.uCarG.value[i].set(g.x*g.w*1.5, g.y*g.w*1.5, g.z*g.w*1.5, p.y); }
  dispose() { live.delete(this); this.cabin?.dispose(); this.popDepth?.dispose(); this.root.removeFromParent(); this.mat.dispose(); }
}
