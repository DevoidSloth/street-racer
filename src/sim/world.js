// Static world queries for the sim: signed distance to solids + surface type.
import { ROOT_URL } from '../base.js';
export class World {
  constructor(json, field, surface, height = null) {
    this.hgt = height; this.hn = height ? json.height.n : 0; this.hc = height ? json.height.cell : 1;
    this.json = json; this.size = json.size; this.half = json.size / 2;
    this.field = field; this.fn = json.field.n; this.fc = json.field.cell || json.size / json.field.n;
    this.surf = surface; this.sn = json.surface ? json.surface.n : 0; this.sc = json.surface ? (json.surface.cell || json.size / this.sn) : 1;
    this.circuit = json.circuit; this.driftZones = json.driftZones || []; this.spawns = json.spawns || [];
    // friction multiplier per surface id. json.grip = 0.55 or {all, road, sidewalk, lot}
    const g = json.grip, k = typeof g === 'number' ? g : g?.all ?? 1; this.mu = [k * (g?.road ?? 1), k * (g?.sidewalk ?? .94), k * (g?.lot ?? 1)];
  }
  /** Signed distance (m) to the nearest solid, >0 is free. Beyond the map edge it goes negative, so the map is always closed. */
  dist(x, z) {
    const n = this.fn, f = this.field, h = this.half;
    let u = (x + h) / this.fc - .5, v = (z + h) / this.fc - .5, out = 0;
    if (!(u >= 0)) u = 0; else if (u > n - 1.001) u = n - 1.001;
    if (!(v >= 0)) v = 0; else if (v > n - 1.001) v = n - 1.001;
    const i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * n + i;
    const d = (f[k] * (1 - a) + f[k + 1] * a) * (1 - b) + (f[k + n] * (1 - a) + f[k + n + 1] * a) * b;
    out = h - Math.max(Math.abs(x), Math.abs(z));           // distance to the map edge
    return out < d ? out : d;
  }
  /** Unit vector pointing away from the nearest solid. `out` avoids the allocation in hot paths. */
  normal(x, z, out = [0, 0]) {
    let e = this.fc * .5, gx = 0, gz = 0, l = 0;
    for (let k = 0; k < 4; k++) {                            // widen the stencil on flat spots (deep inside, medial axis)
      gx = this.dist(x + e, z) - this.dist(x - e, z); gz = this.dist(x, z + e) - this.dist(x, z - e);
      l = Math.hypot(gx, gz); if (l > e * .3) break; e *= 2.2;
    }
    if (l < 1e-6) { gx = -x; gz = -z; l = Math.hypot(gx, gz) || 1; if (l === 1 && gx === 0) gx = 1; }
    out[0] = gx / l; out[1] = gz / l; return out;
  }
  /** Terrain/road height (m) under a point; 0 on flat maps. Kerbs (surface 1) are NOT included. */
  height(x, z) {
    const f = this.hgt; if (!f) return 0; const n = this.hn, h = this.half;
    let u = (x + h) / this.hc - .5, v = (z + h) / this.hc - .5; u = u >= 0 ? Math.min(u, n - 1.001) : 0; v = v >= 0 ? Math.min(v, n - 1.001) : 0;
    const i = u | 0, j = v | 0, a = u - i, b = v - j, k = j * n + i; return (f[k] * (1 - a) + f[k + 1] * a) * (1 - b) + (f[k + n] * (1 - a) + f[k + n + 1] * a) * b;
  }
  /** 0 road, 1 sidewalk (0.14 m), 2 plaza */
  surface(x, z) {
    const n = this.sn; if (!n) return 0;
    const i = Math.floor((x + this.half) / this.sc), j = Math.floor((z + this.half) / this.sc);
    return i < 0 || j < 0 || i >= n || j >= n ? 0 : this.surf[j * n + i];
  }
}

/** Load the real city in the browser (or anywhere with fetch). */
export async function loadWorld(base = `${ROOT_URL}assets/city/`, name = 'city.json') {
  const json = await (await fetch(base + name)).json();
  const [f, s, h] = await Promise.all([json.field.file, json.surface.file, json.height?.file].map(async p => p && (await fetch(base + p)).arrayBuffer()));
  return new World(json, new Float32Array(f), new Uint8Array(s), h ? new Float32Array(h) : null);
}

/** Synthetic map: a closed curvy circuit with walls on both sides, kerbs, plus one thin barrier. `open:true` = empty tarmac.
 *  `hills`: true or a function (x,z)->metres; `grip`: same as map.json grip. */
export function makeTestWorld({ open = false, size = open ? 4000 : 640, halfRoad = 8, hills = null, grip } = {}) {
  const cell = open ? 8 : 1, n = Math.round(size / cell);
  const ctrl = [[-230, 180], [-60, 215], [90, 190], [225, 215], [255, 90], [140, 40], [150, -40], [250, -110], [215, -225], [60, -215], [20, -110], [-60, -90], [-110, -200], [-235, -190], [-225, -40], [-120, 10], [-130, 80], [-245, 100]];
  const raw = [], m = ctrl.length;
  for (let i = 0; i < m; i++) {
    const p = [0, 1, 2, 3].map(k => ctrl[(i + k - 1 + m) % m]);
    for (let s = 0; s < 40; s++) {
      const t = s / 40, t2 = t * t, t3 = t2 * t;
      raw.push([0, 1].map(c => .5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * t + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * t2 + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * t3)));
    }
  }
  const points = resample(raw, 4), N = points.length;
  const hd = i => { const a = points[i % N], b = points[(i + 1) % N]; return Math.atan2(-(b[1] - a[1]), b[0] - a[0]); };
  const field = new Float32Array(n * n), surface = new Uint8Array(n * n);
  if (open) field.fill(1000);
  else for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const x = -size / 2 + (i + .5) * cell, z = -size / 2 + (j + .5) * cell; let d = 1e9;
    for (let k = 0; k < N; k++) {
      const a = points[k], b = points[(k + 1) % N], dx = b[0] - a[0], dz = b[1] - a[1];
      const t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)));
      const q = (x - a[0] - dx * t) ** 2 + (z - a[1] - dz * t) ** 2; if (q < d) d = q;
    }
    d = Math.sqrt(d); field[j * n + i] = halfRoad + 3 - d; surface[j * n + i] = d > halfRoad ? 1 : 0;
  }
  const grid = [];
  for (let k = 0; k < 8; k++) { const i = N - 3 - k * 2, h = hd(i), s = k & 1 ? 2.6 : -2.6; grid.push({ x: points[i][0] + Math.sin(h) * s, z: points[i][1] + Math.cos(h) * s, h }); }
  const checkpoints = []; for (let k = 0; k < 16; k++) { const i = Math.round(k * N / 16); checkpoints.push({ x: points[i][0], z: points[i][1], h: hd(i), halfWidth: halfRoad + 3 }); }
  const hf = hills === true ? (x, z) => 9 * Math.sin(x * .021 + 1) * Math.cos(z * .017) + 4 * Math.sin((x + z) * .034) : hills, hn = hf ? Math.round(size / 1) : 0, height = hf ? new Float32Array(hn * hn) : null;
  if (hf) for (let j = 0; j < hn; j++) for (let i = 0; i < hn; i++) height[j * hn + i] = hf(-size / 2 + (i + .5) * size / hn, -size / 2 + (j + .5) * size / hn);
  return new World({
    size, grip, ...(hf && { height: { n: hn, cell: size / hn } }), field: { n, cell }, surface: { n, cell }, circuit: { points, width: points.map(() => halfRoad * 2), start: { x: points[0][0], z: points[0][1], h: hd(0) }, grid, checkpoints },
    spawns: grid, roads: [{ points, width: halfRoad * 2 }], driftZones: [{ name: 'Test Hairpin', x: 250, z: -110, r: 60 }], lights: [],
  }, field, surface, height);
}

export function resample(pts, step) {
  const n = pts.length, cum = [0];
  for (let i = 0; i < n; i++) { const a = pts[i], b = pts[(i + 1) % n]; cum.push(cum[i] + Math.hypot(b[0] - a[0], b[1] - a[1])); }
  const L = cum[n], N = Math.max(8, Math.round(L / step)), out = []; let j = 0;
  for (let k = 0; k < N; k++) {
    const s = k * L / N; while (cum[j + 1] < s) j++;
    const t = (s - cum[j]) / (cum[j + 1] - cum[j] || 1), a = pts[j], b = pts[(j + 1) % n]; out.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
  }
  return out;
}
