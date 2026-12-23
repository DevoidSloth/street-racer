import * as THREE from 'three';
import { loadPack, geo } from './pack.js';
import { Mats, ATMO } from './common.js';
import { atlas, sheet } from './textures.js';
import { PLAIN_VS, TERRAIN_FS, SOLID_VS, SOLID_FS } from './surfaces.js';
import { makeSky } from './sky.js';
import { Flora } from './flora.js';
import { makeWater, makeCloudSea, makeShafts, makeLeaves, makeSteam, makeScatter } from './fx.js';
export async function build({ renderer, uniforms: U, base, data, env }) {
  const group = new THREE.Group(), mats = new Mats(U, env), trash = [], ground = [], own = t => (trash.push(t), t); group.name = 'akagane';
  const [W, F, P, Tn, sky, leafC, leafN, litC, litN, signs, sc, sn] = await Promise.all([...['world', 'flora', 'plants', 'town'].map(n => loadPack(base+n+'.bin')), atlas(base+'sky.webp'), atlas(base+'leaf_c.webp'), atlas(base+'leaf_n.webp'), atlas(base+'litter_c.webp', false, true), atlas(base+'litter_n.webp', false, true), atlas(base+'signs.webp'), sheet(renderer, base+'surf_c.webp', true), sheet(renderer, base+'surf_n.webp', false)]);
  [sky, leafC, leafN, litC, litN, signs, sc, sn].forEach(own); sky.wrapS = THREE.RepeatWrapping;
  const s = P.sun, sun = own(new THREE.DataTexture(s.d, s.n, s.n, THREE.RGBAFormat, THREE.HalfFloatType)); sun.minFilter = sun.magFilter = THREE.LinearFilter; sun.needsUpdate = true; mats.shared.uSunMap.value = sun;
  const surf = { uSurfC: { value: sc }, uSurfN: { value: sn }, uLitC: { value: litC }, uLitN: { value: litN } }, terrain = mats.make(PLAIN_VS, TERRAIN_FS, surf), solid = mats.make(SOLID_VS, SOLID_FS, { ...surf, uSigns: { value: signs }, uGlow: { value: new THREE.Vector3(...env.look.glow) } });
  const add = (k, e, mat, layer) => { const m = new THREE.Mesh(own(geo(e)), mat); m.castShadow = m.receiveShadow = true; m.matrixAutoUpdate = false; m.name = k; m.layers.set(layer); group.add(m); return m; };
  for (const [k, e] of Object.entries(W)) if (k.startsWith('road')) ground.push(own(geo(e))); else add(k, e, k.startsWith('terrain') ? terrain : solid, k.startsWith('terrain') ? 0 : 2);
  const town = []; for (const [k, e] of Object.entries(Tn)) if (k.startsWith('town')) town.push(add(k, e, solid, e.i.length > 90000 ? 0 : 2));
  group.add(makeSky(mats, sky)); const flora = new Flora({ renderer, mats, F, P, leafC, leafN, surf, group }); const d = U.uSunDir.value, l = Math.hypot(d.x, d.z); flora.sx = d.x/l; flora.sz = d.z/l; const me = { x: 0, z: 0 };
  const leaves = makeLeaves(mats, leafC, leafN), fx = [makeWater(mats, Tn.water), makeCloudSea(mats), makeShafts(mats), leaves, makeSteam(mats, Tn.steam.a), makeScatter(mats, P.scat, leafC, leafN)]; group.add(...fx);
  const q = mats.shared, groundHook = { uniforms: { uSunMap: q.uSunMap, uSkyA: q.uSkyA, uSkyB: q.uSkyB, uInsc: q.uInsc, uEye: q.uEye }, glsl: ATMO.replace(/uniform vec3 uFogColor.*?uCitySize;/s, '') + `
    vec3 mapAmb(vec3 p){vec4 s=sunMap(p.xz);return uAmb*mix(1.,.42,s.y);}float mapSun(vec3 p){return sunFar(p,uCarA[0].xy,1.4);}vec3 mapFog(vec3 v){float s=max(dot(v,uSunDir),0.);return uFogColor+uInsc*(pow(s,6.)*.42+pow(s,40.)*1.0);}` };
  let px = 0, pz = 0, sp = 0; const h = data.height, wy = (x, z) => 0;
  return { group, groundGeometries: ground, groundHook, flora, mats, fx, update(dt, camera) { const e = camera.position; q.uEye.value.copy(e); const a = U.uCarA.value[0]; me.x = a.x; me.z = a.y; const v = Math.hypot(a.x-px, a.y-pz)/Math.max(dt, .004); sp += (Math.min(v, 60)-sp)*.15; px = a.x; pz = a.y; leaves.material.uniforms.uCar.value.set(a.x, a.y, e.y-1.6, sp); for (const m of town) { const c = m.geometry.boundingSphere; m.visible = Math.hypot(c.center.x-e.x, c.center.z-e.z) < 520+c.radius; } flora.update(camera, me); }, dispose() { flora.dispose(); mats.dispose(); trash.forEach(t => t.dispose()); group.traverse(o => o.geometry?.dispose()); } };
}
