import { ROOT_URL } from '../../base.js';
import * as THREE from 'three';
import { unzip, join, sheet, strands } from './pack.js';
import { Motion, makeBody, pose, plant, STRIDE } from './rig.js';
import { WALKS } from './cast.js';
import { makeMaterials } from './material.js';
import { MultiMesh, shadowList } from './crowdmesh.js';
import { Crowd } from './crowd.js';
import { loadNav } from './nav.js';
const BASE = `${ROOT_URL}assets/people/`, PEOPLE = 176, DRAWS = 640; // rows in the bone texture; draws per list (main, reflection, clear, shadow)
const lin = c => c < .04045 ? c/12.92 : ((c+.055)/1.055)**2.4;
/**
 * People for one map. `uniforms` are the shared uniforms, `city` is what the map's createMap returned.
 * Returns { group, update(dt, time, camera, cars, driftState), dispose(), stats }.
 * cars: [{ x, z, h, vx, vz, drift?, speed? }], any number, positions may jump.
 */
export async function createPeople({ renderer, scene, uniforms, world, data, env, mapId, city, quality = 'high', density = 1, base = BASE }) {
  const half = quality === 'medium', [heads, wear, props, motion, nav] = await Promise.all([unzip(base+'heads.bin.z'), unzip(`${base}wear_${mapId}.bin.z`), unzip(base+'props.bin.z').catch(() => null), unzip(base+'motion.bin.z'), loadNav(base, mapId, world, data)]);
  const nW = Object.keys(wear.json.items).length, nH = Object.keys(heads.json.items).length; Object.values(heads.json.items).forEach((h, i) => h.layer = i); Object.values(wear.json.items).forEach((h, i) => h.layer = i);
  const [wa, wn, ha] = [await sheet(renderer, `${base}wear_${mapId}_a.webp`, 1024, 2, nW, true, half ? 512 : 1024), await sheet(renderer, `${base}wear_${mapId}_n.webp`, 1024, 2, nW, false, half ? 512 : 1024), await sheet(renderer, base+'heads.webp', 512, 4, nH, true)];
  const G = join([heads, wear, ...(props ? [props] : [])]), M = new Motion(motion), hair = strands(); { const I = Object.values(G.items), f = I.find(i => i.J); plant(M, makeBody(f, I.find(h => h.headj && h.sex === f.sex)), [...new Set(Object.values(WALKS).flat())]); }
  const pd = new Float32Array(STRIDE*PEOPLE), dd = new Float32Array(DRAWS*4*12), ft = (d, w, h) => { const t = new THREE.DataTexture(d, w, h, THREE.RGBAFormat, THREE.FloatType); t.needsUpdate = true; return t; }, pal = ft(pd, STRIDE/4, PEOPLE), draw = ft(dd, 3, DRAWS*4);
  const mat = makeMaterials(mapId, city, uniforms, { pal, draw, wa, wn, ha, hair, cap: DRAWS }), group = new THREE.Group(); group.name = 'people';
  const main = new MultiMesh(G.geometry, mat.main, DRAWS), refl = new MultiMesh(G.geometry, mat.refl, DRAWS), clear = new MultiMesh(G.geometry, mat.clear, DRAWS), sh = shadowList(main, DRAWS); main.layers.set(2); refl.layers.set(1); clear.layers.set(2); clear.renderOrder = 4; main.name = 'people'; refl.name = 'people-reflection'; clear.name = 'people-clear';
  refl.visible = !!env.flat; main.castShadow = main.receiveShadow = mat.shadow; if (mat.shadow) main.customDepthMaterial = mat.depth;
  const bg = new THREE.InstancedBufferGeometry(), q = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI/2); bg.index = q.index; bg.setAttribute('position', q.attributes.position); const at = (n, k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(PEOPLE*3*k), k); a.setUsage(THREE.DynamicDrawUsage); bg.setAttribute(n, a); return a; }, iA = at('iA', 4), iB = at('iB', 4), iC = at('iC', 2); const blobs = new THREE.Mesh(bg, mat.blob); blobs.frustumCulled = false; blobs.layers.set(2); blobs.renderOrder = .2; blobs.name = 'people-contact'; group.add(main, clear, blobs); if (env.flat) group.add(refl);
  const crowd = new Crowd({ world, data, env, mapId, nav, items: G.items, motion: M, makeBody, density }), fr = new THREE.Frustum(), pm = new THREE.Matrix4(), ball = new THREE.Sphere(), stats = { people: 0, shown: 0, tris: 0, ms: 0 };
  const add = (mesh, sect, it, lod, slot, layer, kind, bone, x, y, z, k, c) => { const L = it.lod[Math.min(lod, it.lod.length-1)]; let i; if (sect === 3) { if ((i = sh.n) >= DRAWS) return; sh.s[i] = L.first*4; sh.c[i] = L.count; sh.n++; } else if ((i = mesh.push(L.first, L.count)) < 0) return; const o = (sect*DRAWS+i)*12; dd[o] = slot; dd[o+1] = layer; dd[o+2] = kind; dd[o+3] = bone; dd[o+4] = x; dd[o+5] = y; dd[o+6] = z; dd[o+7] = k; if (c) { dd[o+8] = c[0]; dd[o+9] = c[1]; dd[o+10] = c[2]; } if (!sect) stats.tris += L.count/3; };
  const inView = (x, y, z) => { ball.center.set(x, y+.95, z); ball.radius = 1.4; return fr.intersectsSphere(ball); };
  const still = []; city?.group?.traverse(o => { if (/^i-person/.test(o.name)) { still.push([o, o.layers.mask]); o.layers.mask = 0; } }); // the map's own standing figures make way for these
  const trams = []; city?.group?.traverse(o => { if (o.name === 'tram' && o.isInstancedMesh && !trams.length) { o.geometry.computeBoundingBox(); for (let i = 0; i < o.count; i++) trams.push({ o, i, x: 0, z: 0, h: 0, halfL: 9, halfW: 1.5 }); } }); const movers = [];
  const order = []; let n0 = 0, dead = false;
  function update(dt, time, camera, cars = [], drift = null) {
    if (dead) return; const t0 = performance.now(); pm.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse); fr.setFromProjectionMatrix(pm); const e = camera.matrixWorld.elements, cx = e[12], cy = e[13], cz = e[14], zoom = Math.tan(camera.fov*Math.PI/360)/.55;
    movers.length = 0; for (const c of cars) movers.push(c); for (const t of trams) { const m = t.o.instanceMatrix.array, i = t.i*16; t.x = m[i+12]; t.z = m[i+14]; movers.push(t); }
    crowd.update(dt, time, cx, cz, movers, drift, inView);
    main.begin(); refl.begin(); clear.begin(); sh.n = 0; stats.tris = 0; order.length = 0; for (const p of crowd.near) { p.cd = Math.hypot(p.x-cx, p.y+1-cy, p.z-cz)*zoom; order.push(p); } order.sort((a, b) => a.cd-b.cd); let slot = 0, nb = 0, shown = 0; const F = ++n0;
    for (const p of order) { if (slot >= PEOPLE) break; const d = p.cd; if (d > 170) break; const seen = p.seen, caster = mat.shadow && d < 60 && (seen || d < 16), mir = env.flat && d < 60 && !half && inView(p.x, p.y-1.9, p.z); if (!seen && !caster && !mir) continue;
      const lod = d < 5.5 ? 0 : d < 15 ? 1 : d < 42 ? 2 : 3, a = p.a, s = slot++, o = s*STRIDE; a.lod = lod;
      const every = lod < 2 ? 1 : lod < 3 ? (d < 26 ? 2 : 3) : 5; if (p.posed == null || (F+p.id)%every === 0) { pose(M, a, p.pal, 0, lod, p.dtp+dt); p.dtp = 0; p.posed = 1; p.px = a.x; p.py = a.y; p.pz = a.z; pd.set(p.pal, o); } else { p.dtp += dt; const X = a.x-p.px, Y = a.y-p.py, Z = a.z-p.pz; if (X || Y || Z) { const m = p.pal; for (let i = 3; i < 444; i += 12) { m[i] += X; m[i+4] += Y; m[i+8] += Z; } p.px = a.x; p.py = a.y; p.pz = a.z; } pd.set(p.pal, o); } p.slot = s;
      pd.set(p.tint, o+444); const N = a.body.J.neck, fit = p.fit;
      const put = (mesh, sect, l) => { add(mesh, sect, fit, l, s, fit.layer, 0, -1, 0, 0, 0, 1); add(mesh, sect, p.head, l, s, p.head.layer, 1, -1, N[0], N[1], N[2], 1); for (const g of p.gear) if (g.on !== false && !(l > 2 && g.small)) { const w = g.clear && mesh === main ? clear : mesh; add(w, w === clear ? 2 : sect, g.item, l, s, 0, 2, g.bone, g.x, g.y, g.z, g.k, g.c); } };
      if (seen) { put(main, 0, lod); shown++; } if (mir) put(refl, 1, Math.max(lod+1, 2)); if (caster) put(null, 3, d < 12 ? 1 : d < 30 ? 2 : 3);
      if (d < 60) { const g = p.grad, c = 1-Math.max(0, d-35)/25, w = (sx, sz, k, x, z) => { iA.array.set([x, a.y+.012, z, k*c], nb*4); iB.array.set([a.yaw, sx, sz, 0], nb*4); iC.array.set([g[0], g[1]], nb*2); nb++; }; if (!a.seat) { w(1.15, .95, .62, a.x, a.z); if (d < 26 && nb < PEOPLE*3-2) for (const b of [18, 22]) { const m = p.pal, J = a.body.j, i = b*12, jx = J[b*3], jy = 0, jz = J[b*3+2]+.06, y = m[i+4]*jx+m[i+5]*jy+m[i+6]*jz+m[i+7]-a.y; const k = Math.max(0, 1-y*7); if (k > .03) w(.24, .40, k*.95, m[i]*jx+m[i+1]*jy+m[i+2]*jz+m[i+3], m[i+8]*jx+m[i+9]*jy+m[i+10]*jz+m[i+11]); } } else w(1., 1., .5, a.x, a.z); } }
    bg.instanceCount = nb; blobs.visible = nb > 0; iA.needsUpdate = iB.needsUpdate = iC.needsUpdate = true; main.visible = main._multiDrawCount > 0; clear.visible = clear._multiDrawCount > 0; if (env.flat) refl.visible = refl._multiDrawCount > 0; pal.needsUpdate = draw.needsUpdate = true; stats.people = crowd.people.length; stats.near = crowd.near.length; stats.shown = shown; stats.posed = slot; stats.ms += (performance.now()-t0-stats.ms)*.05;
  }
  // first use of the shaders, textures and geometry happens here, behind the loading screen, not on the first frame of the drive
  if (scene) {
    const c = data.circuit.points, i = c.reduce((b, p, k) => { let w = 0; if (k%6 === 0) { const n = nav.around(p[0], p[1], 40, crowd.nodes); for (let j = 0; j < n; j++) w += nav.town(crowd.nodes[j]); } return w > b[1] ? [k, w] : b; }, [0, -1])[0], a = c[i], b = c[(i+4)%c.length], cam = new THREE.PerspectiveCamera(60, 1.6, .1, 200), rt = new THREE.WebGLRenderTarget(8, 8, { type: THREE.HalfFloatType }), y = world.height(a[0], a[1]), old = renderer.getRenderTarget(), par = group.parent;
    cam.position.set(a[0], y+2, a[1]); cam.lookAt(b[0], y+1.5, b[1]); cam.updateMatrixWorld(); cam.layers.enable(1); cam.layers.enable(2); if (!par) scene.add(group); crowd.whole = true; for (let k = 0; k < 2; k++) { update(1/60, 0, cam, []); renderer.setRenderTarget(rt); renderer.render(scene, cam); } crowd.whole = false; renderer.setRenderTarget(old); rt.dispose(); if (!par) group.removeFromParent();
  }
  return { group, update, stats, crowd, items: G.items, materials: mat, dispose() { dead = true; for (const [o, m] of still) o.layers.mask = m; group.removeFromParent(); G.geometry.dispose(); bg.dispose(); q.dispose(); mat.all.forEach(m => m.dispose()); [wa, wn, ha, hair, pal, draw].forEach(t => t.dispose()); crowd.dispose(); } };
}
export { lin };
