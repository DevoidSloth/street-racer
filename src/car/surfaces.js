import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
// Blender material names -> one of a few draw groups.  Colour, roughness, metal and coat travel per vertex, so a whole car is about ten meshes.
// name: [group, linear rgb, roughness, metal, coat, dirt (alpha group: opacity), flag]
const T = {
  trim: ['multi', [.014, .014, .016], .38, 0, 0, .85, 0], under: ['multi', [.010, .010, .011], .9, 0, 0, .85, 0], grille: ['multi', [.016, .016, .018], .42, .5, 0, .5, 0], carbon: ['multi', [.020, .020, .023], .32, 0, 1, .8, 1], paint2: ['multi', [.012, .012, .014], .3, 0, 1, .85, 0],
  chrome: ['multi', [.82, .83, .85], .06, 1, 0, .6, 0], mirror: ['multi', [.9, .92, .95], .02, 1, 0, .3, 0], exhaust: ['multi', [.60, .56, .53], .20, 1, 0, .4, 6], cooler: ['multi', [.40, .41, .43], .42, .9, 0, .6, 0], spring: ['multi', [.75, .28, .01], .4, 0, .5, .6, 0],
  rubber: ['multi', [.007, .007, .0075], .78, 0, 0, .35, 7], frit: ['multi', [.002, .002, .0025], .05, 0, 0, .3, 0], soot: ['multi', [.006, .005, .005], 1, 0, 0, 0, 0], satin: ['multi', [.46, .47, .49], .24, 1, 0, 0, 0], deck: ['multi', [.24, .24, .26], .24, .9, 0, 0, 0], mask: ['multi', [.008, .008, .009], .14, 0, 1, 0, 0], housing: ['multi', [.06, .06, .07], .28, .8, 0, 0, 0],
  gap: ['multi', [.003, .003, .004], 1, 0, 0, 0, 7], inner: ['multi', [.012, .012, .014], 1, 0, 0, 0, 7], interior: ['multi', [.030, .030, .034], .75, 0, 0, 0, 0], suede: ['multi', [.022, .022, .024], .95, 0, 0, 0, 7], seat: ['multi', [.045, .045, .050], .75, 0, 0, 0, 0], belt: ['multi', [.55, .012, .018], .7, 0, 0, 0, 0], cage: ['multi', [.40, .41, .43], .3, .4, .6, 0, 0], badge: ['multi', [.75, .76, .78], .10, 1, 0, .4, 0], redtrim: ['multi', [.50, .010, .012], .3, 0, 1, .5, 0],
  tail: ['lamp', [.46, .012, .018], .16, .8, 1, 0, 8], brake: ['lamp', [.46, .010, .015], .16, .8, 1, 0, 9], amber: ['lamp', [.82, .26, .02], .16, .8, 1, 0, 10], rev: ['lamp', [.62, .62, .64], .14, .85, 1, 0, 11], reflector: ['lamp', [.42, .006, .01], .08, 0, 1, 0, 12],
  bowl: ['glow', [.88, .89, .91], .05, 1, 0, 0, 13], bulb: ['glow', [1, .97, .9], .3, 0, 0, 0, 14], bulbdim: ['glow', [1, .97, .9], .3, 0, 0, 0, 15], drl: ['glow', [.8, .9, 1], .3, 0, 0, 0, 16], gauge: ['glow', [.02, .06, .10], .4, 0, 0, 0, 17],
  glass: ['alpha', [.010, .014, .016], .02, 0, 0, .34, 18], lens: ['alpha', [.7, .75, .8], .015, 0, 0, .05, 19], glassball: ['alpha', [.6, .7, .8], .02, 0, 0, .16, 20], dotlens: ['alpha', [.8, .74, .62], .1, 0, 0, .42, 21], redlens: ['alpha', [.42, .003, .006], .02, 0, 0, .20, 22], amblens: ['alpha', [.62, .16, .006], .02, 0, 0, .18, 23],
  bulblo: ['lamp', [.62, .42, .30], .06, .2, 1, 0, 12], tailrim: ['multi', [.62, .10, .10], .10, 1, 0, 0, 0], ambrim: ['multi', [.85, .50, .16], .10, 1, 0, 0, 0],
};
const WH = { tyre: ['tyre'], blur: ['blur'], rim: ['whl', [1, 1, 1], .24, .9, .7, 1, 2], spoke: ['whl', [1, 1, 1], .24, .9, .7, 1, 3], lettering: ['whl', [.62, .62, .60], .8, 0, 0, 1, 0], sidetext: ['whl', [.034, .034, .035], .6, 0, 0, .7, 0], lip: ['whl', [.80, .81, .83], .10, 1, 0, 1, 0], lugnut: ['whl', [.50, .51, .53], .22, 1, 0, 1, 0], disc: ['whl', [.5, .49, .48], .28, 1, 0, .6, 4], caliper: ['whl', [.75, .02, .025], .3, 0, 1, 1, 0], trim: ['whl', [.014, .014, .016], .38, 0, 0, 1, 0], gap: ['whl', [.003, .003, .004], 1, 0, 0, 0, 0] };
export const ORDER = { alpha: 4, blur: 2 };
export function mergeParts(parts, meta) {
  const out = {}; for (const [set, list] of Object.entries(parts)) {
    const G = {}, wheel = set[0] === 'w' || set.startsWith('brake'), low = /_l/.test(set); for (const [mn, geo] of list) {
      const t = low && wheel && mn === 'tyre' ? ['whl', [.016, .016, .017], .88, 0, 0, 1, 0] : low && set !== 'body_l1' && mn === 'glass' ? [...T.glass.slice(0, 5), .78, 18] : (wheel ? WH[mn] ?? (T[mn] ? ['whl', ...T[mn].slice(1, 6), 0] : null) : T[mn]) ?? (['paint', 'plate'].includes(mn) ? [mn] : T.trim);
      const g = new THREE.BufferGeometry(), n = geo.attributes.position.count, A = geo.attributes, f3 = a => { if (a.array instanceof Float32Array && !a.isInterleavedBufferAttribute && a.itemSize === 3) return a; const q = new Float32Array(n*3); for (let i = 0; i < n; i++) { q[i*3] = a.getX(i); q[i*3+1] = a.getY(i); q[i*3+2] = a.getZ(i); } return new THREE.BufferAttribute(q, 3); };
      g.setAttribute('position', f3(A.position)); { const a = A.normal, q = new Int16Array(n*4); for (let i = 0; i < n; i++) { const x = a.getX(i), y = a.getY(i), z = a.getZ(i), l = 32767/(Math.hypot(x, y, z) || 1); q[i*4] = x*l; q[i*4+1] = y*l; q[i*4+2] = z*l; } g.setAttribute('normal', new THREE.BufferAttribute(q, 4, true)); }
      if (t[0] === 'blur') { g.setAttribute('cov', A.cov); } else { const ao = A.aAO, q = new Uint8Array(n*4); const pop = meta.pop && !wheel; for (let i = 0; i < n; i++) { q[i*4] = q[i*4+1] = q[i*4+2] = Math.round(Math.min(1, ao.getX(i))*255); if (pop && ao.getY(i) < .01 && ao.getZ(i) > .98) q[i*4+3] = 255; } g.setAttribute('aAO', new THREE.BufferAttribute(q, 4, true)); }
      if (t[0] === 'plate') g.setAttribute('uv', A.uv);
      if (t[1]) { const c = meta.col?.[mn] ? new THREE.Color(meta.col[mn]).toArray() : t[1], a = [...c.map(v => Math.sqrt(v)*255), t[4]*255].map(Math.round), b = [t[2]*255, t[3]*255, t[5]*255, t[6]*8].map(Math.round), C = new Uint8Array(n*4), M = new Uint8Array(n*4); for (let i = 0; i < n; i++) { C.set(a, i*4); M.set(b, i*4); } g.setAttribute('aCol', new THREE.BufferAttribute(C, 4, true)); g.setAttribute('aMat', new THREE.BufferAttribute(M, 4, true)); }
      let I = geo.index; if (!I) { I = new Uint32Array(n); for (let i = 0; i < n; i++) I[i] = i; I = new THREE.BufferAttribute(I, 1); } g.setIndex(I); (G[t[0]] ??= []).push(g);
    }
    out[set] = Object.entries(G).map(([k, L]) => { const g = L.length > 1 ? mergeGeometries(L) : L[0]; g.computeBoundingSphere(); return [k, g]; });
  } return out;
}
