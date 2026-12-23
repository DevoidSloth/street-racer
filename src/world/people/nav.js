// Walkable ground of a map, written by blender/people/nav.mjs: scattered points joined by straight walks, plus half-metre grids of free room and ground height.
import { unzip } from './pack.js';
export async function loadNav(base, id, world) { const p = await unzip(`${base}nav_${id}.bin.z`), n = new Nav(p.json, p.buf, p.at, world); if (world.surf && n.sig !== signature(world.surf)) { n.stale = true; console.warn(`people: ${id} has changed since its walk map was made. Run: python3 tools/gpu.py node blender/people/nav.mjs ${id}`); } return n; }
export const signature = s => { let h = 0; for (let i = 0; i < s.length; i += 97) h = (h*31+s[i]+1)>>>0; return h; };
export class Nav {
  constructor(j, buf, at, world) {
    const [a, b, c, d, e, f] = j.len, P = n => (n+3)&~3; let o = at; const take = (T, n) => { const r = new T(buf, o, n/T.BYTES_PER_ELEMENT); o += P(n); return r; };
    this.sig = j.sig; this.size = j.size; this.n = j.nodes; this.pos = take(Int16Array, a); this.at = take(Uint8Array, b); this.cnt = take(Uint8Array, c); this.adj = take(Uint16Array, d); this.room = take(Uint8Array, e); this.dy = take(Int8Array, f); this.gn = j.n; this.gc = j.cell; this.world = world;
    this.first = new Uint32Array(this.n+1); for (let i = 0; i < this.n; i++) this.first[i+1] = this.first[i]+this.cnt[i];
    const B = this.bs = 16, g = this.bn = Math.ceil(this.size/B), cnt = new Uint32Array(g*g+1); for (let i = 0; i < this.n; i++) cnt[this.bucket(this.x(i), this.z(i))+1]++; for (let i = 0; i < g*g; i++) cnt[i+1] += cnt[i]; this.bf = cnt.slice(); this.bi = new Uint32Array(this.n); for (let i = 0; i < this.n; i++) this.bi[cnt[this.bucket(this.x(i), this.z(i))]++] = i;
  }
  x(i) { return this.pos[i*3]/50; } y(i) { return this.pos[i*3+1]/50; } z(i) { return this.pos[i*3+2]/50; }
  clear(i) { return this.at[i*8]/20; } wall(i) { return this.at[i*8+1]/20; } wallDir(i) { return this.at[i*8+2]/255*6.28318; } road(i) { return this.at[i*8+3]/3; } roadDir(i) { return this.at[i*8+4]/255*6.28318; } flags(i) { return this.at[i*8+5]; } town(i) { return this.at[i*8+6]/255; } seen(i) { return this.at[i*8+7]/255; }
  bucket(x, z) { const g = this.bn, h = this.size/2; return Math.max(0, Math.min(g-1, (z+h)/this.bs|0))*g+Math.max(0, Math.min(g-1, (x+h)/this.bs|0)); }
  around(x, z, r, out) { const g = this.bn, h = this.size/2, B = this.bs; let n = 0; const a0 = Math.max(0, (x-r+h)/B|0), a1 = Math.min(g-1, (x+r+h)/B|0), b0 = Math.max(0, (z-r+h)/B|0), b1 = Math.min(g-1, (z+r+h)/B|0); for (let b = b0; b <= b1; b++) for (let a = a0; a <= a1; a++) for (let k = this.bf[b*g+a]; k < this.bf[b*g+a+1]; k++) { const i = this.bi[k]; if ((this.x(i)-x)**2+(this.z(i)-z)**2 < r*r) out[n++] = i; } return n; }
  /** metres of free room round a point, 0 = not a place to stand */
  free(x, z) { const n = this.gn, u = (x+this.size/2)/this.gc-.5, v = (z+this.size/2)/this.gc-.5, i = Math.floor(u), j = Math.floor(v); if (i < 0 || j < 0 || i >= n-1 || j >= n-1) return 0; const a = u-i, b = v-j, r = this.room, k = j*n+i; return ((r[k]*(1-a)+r[k+1]*a)*(1-b)+(r[k+n]*(1-a)+r[k+n+1]*a)*b)/20; }
  ground(x, z) { const n = this.gn, u = (x+this.size/2)/this.gc-.5, v = (z+this.size/2)/this.gc-.5, i = Math.max(0, Math.min(n-2, Math.floor(u))), j = Math.max(0, Math.min(n-2, Math.floor(v))), a = u-i, b = v-j, d = this.dy, r = this.room, k = j*n+i; let s = 0, w = 0, q; if (r[k]) { q = (1-a)*(1-b); s += d[k]*q; w += q; } if (r[k+1]) { q = a*(1-b); s += d[k+1]*q; w += q; } if (r[k+n]) { q = (1-a)*b; s += d[k+n]*q; w += q; } if (r[k+n+1]) { q = a*b; s += d[k+n+1]*q; w += q; } return this.world.height(x, z)+(w > .01 ? s/w/100 : this.world.surface(x, z) === 1 ? .14 : 0); }
}
