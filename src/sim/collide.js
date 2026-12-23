// Car-to-car contact: oriented boxes (SAT), one contact point, impulse with friction.
const A = new Float64Array(8), B = new Float64Array(8), HIT = { nx: 0, nz: 0, pen: 0, px: 0, pz: 0 };
// box = centre x,z, unit forward (c,-s), half length/width
function corners(o, x, z, h, hl, hw) {
  const c = Math.cos(h), s = Math.sin(h);
  for (let i = 0; i < 4; i++) { const f = i < 2 ? hl : -hl, r = i & 1 ? hw : -hw; o[i * 2] = x + c * f + s * r; o[i * 2 + 1] = z - s * f + c * r; }
}
/** Overlap of two boxes. HIT normal points from b to a. */
function overlap(ax, az, ah, al, aw, bx, bz, bh, bl, bw) {
  const dx = ax - bx, dz = az - bz, R = Math.hypot(al, aw) + Math.hypot(bl, bw); if (dx * dx + dz * dz > R * R) return false;
  corners(A, ax, az, ah, al, aw); corners(B, bx, bz, bh, bl, bw); let best = 1e9;
  for (let k = 0; k < 4; k++) {
    const h = k < 2 ? ah : bh; let nx = k & 1 ? Math.sin(h) : Math.cos(h), nz = k & 1 ? Math.cos(h) : -Math.sin(h);
    if (nx * dx + nz * dz < 0) { nx = -nx; nz = -nz; }
    let mn = 1e9, mx = -1e9; for (let i = 0; i < 8; i += 2) { mn = Math.min(mn, A[i] * nx + A[i + 1] * nz); mx = Math.max(mx, B[i] * nx + B[i + 1] * nz); }
    const p = mx - mn; if (p <= 0) return false; if (p < best) { best = p; HIT.nx = nx; HIT.nz = nz; }
  }
  // contact = mean of the corners lying inside the other box
  let sx = 0, sz = 0, n = 0;
  const add = (P, x, z, h, l, w) => { const c = Math.cos(h), s = Math.sin(h); for (let i = 0; i < 8; i += 2) { const ex = P[i] - x, ez = P[i + 1] - z; if (Math.abs(ex * c - ez * s) <= l + .02 && Math.abs(ex * s + ez * c) <= w + .02) { sx += P[i]; sz += P[i + 1]; n++; } } };
  add(A, bx, bz, bh, bl, bw); add(B, ax, az, ah, al, aw);
  HIT.pen = best; HIT.px = n ? sx / n : (ax + bx) / 2; HIT.pz = n ? sz / n : (az + bz) / 2; return true;
}
const REST = .22, FRIC = .18;
const cen = v => { const c = Math.cos(v.h), s = Math.sin(v.h); return [v.x + c * v.midX, v.z - s * v.midX]; };

/** Push overlapping cars apart and exchange momentum. Call once per fixed step, after every vehicle.step(). */
export function resolveCars(vehicles) {
  for (let i = 0; i < vehicles.length; i++) for (let j = i + 1; j < vehicles.length; j++) {
    const a = vehicles[i], b = vehicles[j]; if (Math.abs(a.x - b.x) > 7 || Math.abs(a.z - b.z) > 7) continue;
    const ca = cen(a), cb = cen(b); if (!overlap(ca[0], ca[1], a.h, a.halfL, a.halfW, cb[0], cb[1], b.h, b.halfL, b.halfW)) continue;
    const { nx, nz, pen, px, pz } = HIT, ia = 1 / a.mass, ib = 1 / b.mass, w = ia / (ia + ib), p = Math.max(0, pen - .01) * .6;
    a.x += nx * p * w; a.z += nz * p * w; b.x -= nx * p * (1 - w); b.z -= nz * p * (1 - w);
    const arm = v => [px - (v.x + Math.cos(v.h) * v.cg), pz - (v.z - Math.sin(v.h) * v.cg)], [ax, az] = arm(a), [bx, bz] = arm(b);
    const vx = a.vx + a.yawRate * az - b.vx - b.yawRate * bz, vz = a.vz - a.yawRate * ax - b.vz + b.yawRate * bx, vn = vx * nx + vz * nz; if (vn >= 0) continue;
    const tx = -nz, tz = nx, vt = vx * tx + vz * tz, k = (x, z, X, Z, I) => (z * X - x * Z) ** 2 * I;
    const J = -(1 + (vn < -1 ? REST : 0)) * vn / (ia + ib + k(ax, az, nx, nz, a.invI) + k(bx, bz, nx, nz, b.invI));
    let T = -vt / (ia + ib + k(ax, az, tx, tz, a.invI) + k(bx, bz, tx, tz, b.invI)); T = Math.max(-FRIC * J, Math.min(FRIC * J, T));
    const jx = nx * J + tx * T, jz = nz * J + tz * T; a.applyImpulse(jx, jz, px, pz); b.applyImpulse(-jx, -jz, px, pz);
    a._bump(J * ia, px, pz); b._bump(J * ib, px, pz);
  }
}

/** Network cars: only our car reacts, taking its own half of the exchange (the other client does the same for itself). (x,z) = mesh origin. */
export function pushFromRemote(v, remotes) {
  for (const r of remotes) {
    if (Math.abs(v.x - r.x) > 7 || Math.abs(v.z - r.z) > 7) continue; const c = cen(v);
    if (!overlap(c[0], c[1], v.h, v.halfL, v.halfW, r.x, r.z, r.h, r.halfL || 2.25, r.halfW || .92)) continue;
    const { nx, nz, pen, px, pz } = HIT, p = Math.max(0, pen - .02) * .35; v.x += nx * p; v.z += nz * p;
    v._contact(px, pz, nx, nz, r.vx || 0, r.vz || 0, 1 / (r.mass || 1400), REST, FRIC);
  }
}
