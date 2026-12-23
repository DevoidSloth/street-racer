// Skeleton maths: motion clips -> bone matrices, sized to each person. No three.js, no allocation per frame.
// Model space: Y up, facing +Z, left side +X. Clips hold global bone turns away from a T-pose, so one clip fits every body.
export const BONES = ['pelvis', 'spine1', 'spine2', 'chest', 'neck', 'head', 'clavL', 'upperL', 'foreL', 'handL', 'fingL', 'clavR', 'upperR', 'foreR', 'handR', 'fingR', 'thighL', 'shinL', 'footL', 'toeL', 'thighR', 'shinR', 'footR', 'toeR'];
export const PAR = [-1, 0, 1, 2, 3, 4, 3, 6, 7, 8, 9, 3, 11, 12, 13, 14, 0, 16, 17, 18, 0, 20, 21, 22];
export const NB = 37, PROP = 36, STRIDE = 480; // floats per person in the palette texture: 37 bones x 12, then 9 texels of tints and extras
const TIP = { upperL: 'foreL', foreL: 'handL', handL: 'fingL', fingL: 'fingtipL', upperR: 'foreR', foreR: 'handR', handR: 'fingR', fingR: 'fingtipR', thighL: 'shinL', shinL: 'footL', thighR: 'shinR', shinR: 'footR' };
const mul = (o, k, a, i, b, j) => { const ax = a[i], ay = a[i+1], az = a[i+2], aw = a[i+3], bx = b[j], by = b[j+1], bz = b[j+2], bw = b[j+3]; o[k] = aw*bx+ax*bw+ay*bz-az*by; o[k+1] = aw*by-ax*bz+ay*bw+az*bx; o[k+2] = aw*bz+ax*by-ay*bx+az*bw; o[k+3] = aw*bw-ax*bx-ay*by-az*bz; };
const norm = (o, k) => { const l = 1/(Math.hypot(o[k], o[k+1], o[k+2], o[k+3]) || 1); o[k] *= l; o[k+1] *= l; o[k+2] *= l; o[k+3] *= l; };
const between = (a, b) => { const c = [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], w = 1+a[0]*b[0]+a[1]*b[1]+a[2]*b[2], q = [...c, Math.max(w, 1e-5)]; norm(q, 0); return q; };
const unit = v => { const l = Math.hypot(...v) || 1; return v.map(x => x/l); };
/** Everything about one body that never changes: joints, bone offsets, bind -> T-pose turns. */
export function makeBody(outfit, head) {
  const J = { ...outfit.J }, neck = J.neck; if (head) { J.head = neck.map((v, i) => v+head.headj[i]); J.headtop = neck.map((v, i) => v+head.top[i]); }
  const j = new Float32Array(72), off = new Float32Array(72), al = new Float32Array(96); BONES.forEach((b, i) => { for (let k = 0; k < 3; k++) { j[i*3+k] = J[b][k]; off[i*3+k] = PAR[i] < 0 ? 0 : J[b][k]-J[BONES[PAR[i]]][k]; }
    let q = [0, 0, 0, 1]; const t = TIP[b]; if (t) { const d = unit(J[t].map((v, k) => v-J[b][k])); q = between(d, /^(thigh|shin)/.test(b) ? [0, -1, 0] : [b.at(-1) === 'L' ? 1 : -1, 0, 0]); } else if (/^(foot|toe)/.test(b)) { const s = b.at(-1), d = J['toe'+s].map((v, k) => v-J['foot'+s][k]), a = -Math.atan2(d[0], d[2]); q = [0, Math.sin(a/2), 0, Math.cos(a/2)]; } al.set(q, i*4); });
  const hip = (J.thighL[1]+J.thighR[1])/2, leg = hip-(J.footL[1]+J.footR[1])/2; return { J, j, off, al, leg, hip, knee: (J.shinL[1]+J.shinR[1])/2, foot: J.footL[1], toe: J.toeL[1], sole: outfit.sole ?? .02, tall: J.headtop[1], up: outfit.sex };
}
export class Motion {
  constructor(p) { const { stride, clips } = p.json; this.d = new Int16Array(p.buf, p.at); this.stride = stride; this.clips = {}; for (const [n, [o, f, s]] of Object.entries(clips)) { let y = 0, z = 0; for (let i = 0; i < f; i += 3) { const a = (o+i)*stride+20, d = this.d, qx = d[a]/32767, qy = d[a+1]/32767, qz = d[a+2]/32767, qw = d[a+3]/32767; y += 2*(qy*qz-qx*qw); z += Math.hypot(2*(qx*qz+qy*qw), 1-2*(qx*qx+qy*qy)); } this.clips[n] = { name: n, o, f, s, dur: f/30, nod: -Math.atan2(y, z) }; } }
  /** frame t (in frames, wraps) into q (24 quaternions) and h (hip offset); w < 1 blends over what is there */
  sample(c, t, q, h, w = 1, fast = false) {
    t = (t%c.f+c.f)%c.f; const i = t|0, f = fast ? 0 : t-i, a = (c.o+i)*this.stride, b = (c.o+(i+1)%c.f)*this.stride, d = this.d, K = 1/32767;
    for (let k = 0; k < 96; k += 4) { let x = d[a+k], y = d[a+k+1], z = d[a+k+2], u = d[a+k+3]; if (f) { const X = d[b+k], Y = d[b+k+1], Z = d[b+k+2], U = d[b+k+3], s = x*X+y*Y+z*Z+u*U < 0 ? -f : f, g = 1-f; x = x*g+X*s; y = y*g+Y*s; z = z*g+Z*s; u = u*g+U*s; } x *= K; y *= K; z *= K; u *= K;
      if (w < 1) { const s = q[k]*x+q[k+1]*y+q[k+2]*z+q[k+3]*u < 0 ? -w : w, g = 1-w; x = q[k]*g+x*s; y = q[k+1]*g+y*s; z = q[k+2]*g+z*s; u = q[k+3]*g+u*s; } q[k] = x; q[k+1] = y; q[k+2] = z; q[k+3] = u; }
    for (let k = 0; k < 3; k++) { const v = (d[a+96+k]*(1-f)+d[b+96+k]*f)/8000; h[k] = w < 1 ? h[k]*(1-w)+v*w : v; }
  }
}
const Q = new Float32Array(96), H = new Float32Array(3), Q2 = new Float32Array(96), H2 = new Float32Array(3), P = new Float32Array(72), R = new Float32Array(NB*4), t4 = new Float32Array(4), u4 = new Float32Array(4), th = new Float32Array(12);
const rotv = (q, i, x, y, z, o, k) => { const a = q[i], b = q[i+1], c = q[i+2], w = q[i+3], tx = 2*(b*z-c*y), ty = 2*(c*x-a*z), tz = 2*(a*y-b*x); o[k] = x+w*tx+b*tz-c*ty; o[k+1] = y+w*ty+c*tx-a*tz; o[k+2] = z+w*tz+a*ty-b*tx; };
const turnG = (i, x, y, z, w) => { t4[0] = x; t4[1] = y; t4[2] = z; t4[3] = w; mul(Q, i*4, t4, 0, Q, i*4); };
const swing = (o, ax, ay, az, bx, by, bz) => { o[0] = ay*bz-az*by; o[1] = az*bx-ax*bz; o[2] = ax*by-ay*bx; o[3] = 1+ax*bx+ay*by+az*bz; if (o[3] < 1e-4) { o[0] = 1; o[1] = o[2] = 0; o[3] = 1e-4; } norm(o, 0); };
/** two-bone reach: bones a (root), b (middle), end joint e; moves the end to (x,y,z), elbow kept towards its present side or a pole */
function reach(body, a, b, e, x, y, z, w, pole) {
  const A = a*3, B = b*3, E = e*3, ax = P[A], ay = P[A+1], az = P[A+2]; x = P[E]+(x-P[E])*w; y = P[E+1]+(y-P[E+1])*w; z = P[E+2]+(z-P[E+2])*w;
  const l1 = Math.hypot(body.off[B], body.off[B+1], body.off[B+2]), l2 = Math.hypot(body.off[E], body.off[E+1], body.off[E+2]); let dx = x-ax, dy = y-ay, dz = z-az, d = Math.hypot(dx, dy, dz) || 1e-4; const dm = Math.min(d, (l1+l2)*.998); dx /= d; dy /= d; dz /= d; d = Math.max(dm, Math.abs(l1-l2)+.01);
  let px = P[B]-ax, py = P[B+1]-ay, pz = P[B+2]-az; if (pole) { px += (pole[0]-px)*w; py += (pole[1]-py)*w; pz += (pole[2]-pz)*w; } let k = px*dx+py*dy+pz*dz; px -= dx*k; py -= dy*k; pz -= dz*k; k = Math.hypot(px, py, pz); if (k < 1e-4) { px = 0; py = 0; pz = 1; k = 1; } px /= k; py /= k; pz /= k;
  const c = (l1*l1+d*d-l2*l2)/(2*l1*d), s = Math.sqrt(Math.max(0, 1-c*c)), mx = (dx*c+px*s), my = (dy*c+py*s), mz = (dz*c+pz*s);
  let ox = P[B]-ax, oy = P[B+1]-ay, oz = P[B+2]-az, l = Math.hypot(ox, oy, oz) || 1; swing(t4, ox/l, oy/l, oz/l, mx, my, mz); mul(Q, a*4, t4, 0, Q, a*4);
  const nx = ax+mx*l1, ny = ay+my*l1, nz = az+mz*l1; let ex = P[E]-P[B], ey = P[E+1]-P[B+1], ez = P[E+2]-P[B+2]; l = Math.hypot(ex, ey, ez) || 1; const gx = ax+dx*d-nx, gy = ay+dy*d-ny, gz = az+dz*d-nz, g = Math.hypot(gx, gy, gz) || 1; swing(t4, ex/l, ey/l, ez/l, gx/g, gy/g, gz/g); mul(Q, b*4, t4, 0, Q, b*4);
  P[B] = nx; P[B+1] = ny; P[B+2] = nz; P[E] = ax+dx*d; P[E+1] = ay+dy*d; P[E+2] = az+dz*d;
}
const chain = (body, i) => { const p = PAR[i]*4; const o = body.off; u4[0] = Q[p]; mul(t4, 0, Q, p, body.al, p); rotv(t4, 0, o[i*3], o[i*3+1], o[i*3+2], P, i*3); const q = PAR[i]*3; P[i*3] += P[q]; P[i*3+1] += P[q+1]; P[i*3+2] += P[q+2]; };
const pole = [0, 0, 0];
const ARM = [[6, 7, 8, 9, 10], [11, 12, 13, 14, 15]];
/** Pose a person and write bone matrices at out[at...]. a: { body, clip, t, clip2, t2, mix, arm, armT, armW, armSide(1 L, 2 R, 3 both), lookY, lookP, lean, hold, holdW, dyL, dyR, x, y, z, yaw, k, skirt } ; lod 0..3 */
export function pose(M, a, out, at, lod, dt) {
  const nod = a.clip.nod+(a.mix > .001 ? (a.clip2.nod-a.clip.nod)*a.mix : 0), lookP = a.lookP-Math.max(-.6, Math.min(.6, nod-.06)), lookY = a.lookY; // stage actors look at the floor; people on a street mostly do not
  const B = a.body, S = lod > 2; M.sample(a.clip, a.t, Q, H, 1, lod > 1); if (a.fw > .002 && a.from) M.sample(a.from, a.ft, Q, H, a.fw, lod > 1); if (a.mix > .001) M.sample(a.clip2, a.t2, Q, H, a.mix, lod > 1); for (let i = 0; i < 96; i += 4) norm(Q, i);
  if (a.armW > .001 && a.arm) { M.sample(a.arm, a.armT, Q2, H2, 1, lod > 1); norm(Q2, 12); u4[0] = -Q2[12]; u4[1] = -Q2[13]; u4[2] = -Q2[14]; u4[3] = Q2[15]; mul(u4, 0, Q, 12, u4, 0); for (let s = 0; s < 2; s++) if (a.armSide & 1<<s) for (const b of ARM[s]) { norm(Q2, b*4); mul(t4, 0, u4, 0, Q2, b*4); const k = b*4, w = Q[k]*t4[0]+Q[k+1]*t4[1]+Q[k+2]*t4[2]+Q[k+3]*t4[3] < 0 ? -a.armW : a.armW, g = 1-a.armW; for (let i = 0; i < 4; i++) Q[k+i] = Q[k+i]*g+t4[i]*w; norm(Q, k); } }
  if (a.lean) { const s = Math.sin(a.lean/2), c = Math.cos(a.lean/2); for (let i = 1; i < 16; i++) turnG(i, s*(i < 2 ? .5 : 1), 0, 0, c); for (let i = 1; i < 16; i++) norm(Q, i*4); }
  if (a.tuck) for (const [b, k] of [[7, -1], [8, -1], [9, -1], [12, 1], [13, 1], [14, 1]]) { const f = 2*(Q[0]*Q[2]+Q[3]*Q[1]), c = 1-2*(Q[0]*Q[0]+Q[1]*Q[1]), s = Math.sin(a.tuck*k/2)*(1-a.armW); turnG(b, f*s, 0, c*s, Math.sqrt(1-s*s)); }
  for (const [i, k, kp] of [[3, .18, 0], [4, .5, .45], [5, 1, 1]]) { const y = lookY*k/2, p = lookP*kp/2, sy = Math.sin(y), cy = Math.cos(y), sp = Math.sin(p), cp = Math.cos(p); turnG(i, cy*sp, sy*cp, -sy*sp, cy*cp); if (i === 3) for (let b = 6; b < 16; b++) turnG(b, cy*sp, sy*cp, -sy*sp, cy*cp); }
  for (const f of [10, 15]) { Q[f*4] = Q[f*4-4]; Q[f*4+1] = Q[f*4-3]; Q[f*4+2] = Q[f*4-2]; Q[f*4+3] = Q[f*4-1]; }
  if (a.swing != null && a.mix > .1) for (const [u, sg] of [[7, 1], [12, -1]]) { rotv(Q, u*4, sg, 0, 0, th, 0); const g = -(a.swing-1)*a.mix*Math.atan2(th[2], Math.max(.2, -th[1]))/2, sn = Math.sin(g), cs = Math.cos(g); for (let b = u; b < u+4; b++) turnG(b, sn, 0, 0, cs); }
  P[0] = H[0]*B.leg*(1+((a.sway ?? 1)-1)*a.mix); P[1] = B.foot+(H[1]-1)*B.leg*0+B.j[1]+(H[1]-(a.clip.ref ??= restHip(M, a.clip)))*B.leg; P[2] = H[2]*B.leg; for (let i = 1; i < 24; i++) chain(B, i);
  // soles on the ground: the lower foot decides the height of the body, the other follows its clip
  const low = Math.min(P[18*3+1]-B.foot, P[19*3+1]-B.toe, P[22*3+1]-B.foot, P[23*3+1]-B.toe); { const d = -low*(a.air ? 1-a.air : 1)*(a.seat ? 0 : 1)+(a.lift ?? 0); for (let i = 1; i < 72; i += 3) P[i] += d; }
  const fx = a.clip2?.fix; if (fx && a.mix > .001 && lod < 3 && !a.raw) { const c = a.clip2, t = (a.t2%c.f+c.f)%c.f, i = t|0, f = t-i, j = (i+1)%c.f, m = a.mix*B.leg, up = (c.lift[i]*(1-f)+c.lift[j]*f)*m; for (let k = 1; k < 72; k += 3) P[k] += up; // feet planted, supporting leg straight
    for (let s = 0; s < 2; s++) { const T = 16+s*4, F = (T+2)*3, o = s*3, u = i*6+o, v = j*6+o; reach(B, T, T+1, T+2, P[F]+(fx[u]*(1-f)+fx[v]*f)*m, P[F+1]-up+(fx[u+1]*(1-f)+fx[v+1]*f)*m, P[F+2]+(fx[u+2]*(1-f)+fx[v+2]*f)*m, 1); chain(B, T+3); } }
  if (lod < 2 && a.gz != null && (Math.abs(a.gz)+Math.abs(a.gx) > .02)) { a.dyL = P[54]*a.gx+P[56]*a.gz; a.dyR = P[66]*a.gx+P[68]*a.gz; } else a.dyL = a.dyR = 0;
  if (lod < 2 && (a.dyL || a.dyR)) { const m = Math.min(a.dyL, a.dyR, 0); for (let i = 1; i < 72; i += 3) P[i] += m; for (const [T, sh, ft, d] of [[16, 17, 18, a.dyL-m], [20, 21, 22, a.dyR-m]]) if (d > .004) { const k = Math.max(0, 1-Math.max(0, P[ft*3+1]-B.foot-m)/.22); reach(B, T, sh, ft, P[ft*3], P[ft*3+1]+d*(.35+.65*k), P[ft*3+2], 1); chain(B, ft+1); } }
  R[PROP*4+3] = 1; R[PROP*4] = R[PROP*4+1] = R[PROP*4+2] = 0; let hx = 0, hy = 0, hz = 0;
  if (a.holdW > .001 && a.hold) for (const L of a.hold) { const s = L.side > 0 ? 0 : 1, [, up, fo, ha, fi] = ARM[s], sg = s ? -1 : 1, c = 9, W = a.holdW, ty = Math.atan2(2*(Q[12]*Q[14]+Q[15]*Q[13]), 1-2*(Q[12]*Q[12]+Q[13]*Q[13])), cy = Math.cos(ty), sy = Math.sin(ty), lx = L.p[0]*sg*B.leg, lz = L.p[2]*B.leg; // the hand goes to a point fixed to the chest
    pole[0] = (sg*.30*cy-.2*sy); pole[1] = -.8; pole[2] = (-sg*.30*sy-.2*cy); reach(B, up, fo, ha, P[c]+cy*lx+sy*lz, P[c+1]+L.p[1]*B.leg, P[c+2]-sy*lx+cy*lz, W, pole);
    if (L.grip) { t4[0] = t4[2] = 0; t4[1] = Math.sin(ty/2); t4[3] = Math.cos(ty/2); for (const [b, g] of [[ha, L.grip], [fi, L.fist]]) { th[0] = g[0]; th[1] = g[1]*sg; th[2] = g[2]*sg; th[3] = g[3]; mul(u4, 0, t4, 0, th, 0); const k = b*4, d = Q[k]*u4[0]+Q[k+1]*u4[1]+Q[k+2]*u4[2]+Q[k+3]*u4[3] < 0 ? -W : W; for (let i = 0; i < 4; i++) Q[k+i] = Q[k+i]*(1-W)+u4[i]*d; norm(Q, k); } } chain(B, fi); }
  const pr = a.propHand === 1 ? 14 : 9; { rotv(Q, pr*4, (pr === 9 ? 1 : -1)*.078, -.030, .004, th, 0); hx = P[pr*3]+th[0]; hy = P[pr*3+1]+th[1]; hz = P[pr*3+2]+th[2]; R[PROP*4] = Math.sin((a.tiltX ?? 0)/2); R[PROP*4+2] = Math.sin((a.tiltZ ?? 0)/2); R[PROP*4+3] = 1; norm(R, PROP*4); }
  // matrices
  const cy = Math.cos(a.yaw), sy = Math.sin(a.yaw), K = a.k, X = a.x, Y = a.y, Z = a.z; a.headX = X+(cy*P[15]+sy*P[17])*K; a.headY = Y+P[16]*K; a.headZ = Z+(-sy*P[15]+cy*P[17])*K;
  const wr = (b, q, i, px, py, pz, jx, jy, jz) => { const x = q[i], y = q[i+1], z = q[i+2], w = q[i+3], m0 = 1-2*(y*y+z*z), m1 = 2*(x*y-z*w), m2 = 2*(x*z+y*w), m3 = 2*(x*y+z*w), m4 = 1-2*(x*x+z*z), m5 = 2*(y*z-x*w), m6 = 2*(x*z-y*w), m7 = 2*(y*z+x*w), m8 = 1-2*(x*x+y*y), tx = px-(m0*jx+m1*jy+m2*jz), ty = py-(m3*jx+m4*jy+m5*jz), tz = pz-(m6*jx+m7*jy+m8*jz), o = at+b*12;
    out[o] = (cy*m0+sy*m6)*K; out[o+1] = (cy*m1+sy*m7)*K; out[o+2] = (cy*m2+sy*m8)*K; out[o+3] = X+(cy*tx+sy*tz)*K; out[o+4] = m3*K; out[o+5] = m4*K; out[o+6] = m5*K; out[o+7] = Y+ty*K; out[o+8] = (-sy*m0+cy*m6)*K; out[o+9] = (-sy*m1+cy*m7)*K; out[o+10] = (-sy*m2+cy*m8)*K; out[o+11] = Z+(-sy*tx+cy*tz)*K; };
  for (let i = 0; i < 24; i++) { mul(R, i*4, Q, i*4, B.al, i*4); wr(i, R, i*4, P[i*3], P[i*3+1], P[i*3+2], B.j[i*3], B.j[i*3+1], B.j[i*3+2]); }
  wr(PROP, R, PROP*4, hx, hy, hz, 0, 0, 0);
  if (a.skirt) { // cloth panels hang from the hips, are pushed out by thigh and shin, and lag behind a little
    const px = (P[48]+P[60])/2, py = (P[49]+P[61])/2, pz = (P[48+2]+P[60+2])/2, sk = a.skirt, L1 = B.hip-B.knee, L2 = B.knee-B.foot, qy = Math.atan2(2*(Q[0]*Q[2]+Q[3]*Q[1]), 1-2*(Q[0]*Q[0]+Q[1]*Q[1])), e = Math.min(1, dt*(lod > 1 ? 30 : 16)), bx = B.j[48], fwd = (a.v ?? 0)*.035;
    for (let k = 0; k < 6; k++) { const an = k*Math.PI/3+qy, dx = Math.sin(an), dz = Math.cos(an), an0 = k*Math.PI/3, x0 = Math.sin(an0), z0 = Math.cos(an0); let up = -.6, lo = -.6;
      for (let s = 0; s < 2; s++) { const T = 48+s*12, hx = P[T]-px, hz = P[T+2]-pz; let ex = P[T+3]-px-hx, ez = P[T+5]-pz-hz, h = Math.hypot(ex, ez) || 1e-4, c = (ex*dx+ez*dz)/h, r = h*Math.max(-.6, Math.min(1, c+.16)), near = (s ? -1 : 1)*x0 > -.3 ? 1 : .6;
        up = Math.max(up, Math.atan2(r*near+Math.max(0, Math.min(r, .06))*.25, Math.max(.12, P[T+1]-P[T+4]))); ex = P[T+6]-px-hx; ez = P[T+8]-pz-hz; h = Math.hypot(ex, ez) || 1e-4; c = (ex*dx+ez*dz)/h; r = h*Math.max(-.6, Math.min(1, c+.16)); lo = Math.max(lo, r*near+Math.max(0, Math.min(r, .05))*.3); }
      up = Math.max(up, -.10)-dz*fwd*.6; const r1 = Math.sin(up)*L1; lo = Math.max(Math.atan2(lo-r1, L2), Math.min(up*.35, .1)-.06)-dz*fwd; if (up < 0) up *= .5; sk[k] += (up-sk[k])*e; sk[6+k] += (lo-sk[6+k])*e*.8;
      // turn: yaw with the hips, then tilt the panel outwards
      const hy2 = qy/2, y1 = Math.sin(hy2), y3 = Math.cos(hy2); let c0 = -sk[k]/2, sn = Math.sin(c0), cs = Math.cos(c0); t4[0] = dz*sn; t4[1] = 0; t4[2] = -dx*sn; t4[3] = cs; u4[0] = u4[2] = 0; u4[1] = y1; u4[3] = y3; mul(t4, 0, t4, 0, u4, 0); wr(24+k, t4, 0, px, py, pz, (B.j[48]+B.j[60])/2, B.hip, (B.j[50]+B.j[62])/2);
      const jx = (B.j[48]+B.j[60])/2+x0*.13, jy = B.knee, jz = (B.j[50]+B.j[62])/2+z0*.13; rotv(t4, 0, x0*.13, B.knee-B.hip, z0*.13, th, 0); const ox = px+th[0], oy = py+th[1], oz = pz+th[2]; c0 = -sk[6+k]/2; sn = Math.sin(c0); cs = Math.cos(c0); t4[0] = dz*sn; t4[1] = 0; t4[2] = -dx*sn; t4[3] = cs; mul(t4, 0, t4, 0, u4, 0); wr(30+k, t4, 0, ox, oy, oz, jx, jy, jz); } }
  return P;
}
/** Walking clips, tidied once at load on a standard body: strides a little shorter, each foot held where it lands, knee nearly straight when it carries the weight. All in leg lengths. */
export function plant(M, B, names, K = .88) {
  const out = new Float32Array(NB*12), a = { body: B, clip: null, clip2: null, t: 0, t2: 0, mix: 1, raw: true, armW: 0, lookY: 0, lookP: 0, lean: 0, holdW: 0, tuck: 0, k: 1, x: 0, y: 0, z: 0, yaw: 0, skirt: null }, L = B.leg, KN = B.hip-B.knee, SH = B.knee-B.foot;
  for (const n of names) { const c = M.clips[n]; if (!c || c.fix) continue; const F = c.f, A = new Float32Array(F*12), H = new Float32Array(F*6), D = new Float32Array(F*6), s = c.s*K/30; a.clip = a.clip2 = c;
    for (let i = 0; i < F; i++) { a.t = a.t2 = i; pose(M, a, out, 0, 0, 1/30); for (let q = 0; q < 2; q++) { const T = (16+q*4)*3, f = T+6, t = T+9; for (let k = 0; k < 3; k++) { A[i*12+q*6+k] = P[f+k]/L; A[i*12+q*6+3+k] = P[t+k]/L; H[i*6+q*3+k] = P[T+k]/L; } } }
    for (let q = 0; q < 2; q++) { const P0 = i => (i%F+F)%F*12+q*6, hy = i => A[P0(i)+1]-B.foot/L, ty = i => A[P0(i)+4]-B.toe/L, down = new Uint8Array(F); for (let i = 0; i < F; i++) down[i] = Math.min(hy(i), ty(i)) < .026 && A[P0(i)+5]-A[P0(i-1)+5] < s*.25 ? 1 : 0;
      for (let r = 0; r < 2; r++) for (let i = 0; i < F; i++) if (!down[i] && down[(i+1)%F] && (down[(i+F-1)%F] || down[(i+F-2)%F])) down[i] = 1; for (let i = 0; i < F; i++) if (down[i]) { let k = 1; while (k < F && down[(i+k)%F]) k++; let b = 1; while (b < F && down[(i-b+F)%F]) b++; if (k+b-1 < 6) down[i] = 2; } for (let i = 0; i < F; i++) if (down[i] === 2) down[i] = 0;
      let start = -1; for (let i = 0; i < F; i++) if (down[i] && !down[(i+F-1)%F]) { start = i; break; } const set = new Uint8Array(F); if (start < 0) continue;
      for (let i = 0; i < F;) { const g = start+i; if (!down[g%F]) { i++; continue; } let n = 0; while (n < F && down[(g+n)%F]) n++; let zt = 0, xt = 0, w = 0, len = 0; for (let k = 0; k < n; k++) { const o = P0(g+k), flat = Math.abs(hy(g+k)-ty(g+k)) < .03 ? 1 : .05; zt += (A[o+5]*K+s*k)*flat; xt += A[o+3]*flat; len += (A[o+5]-A[o+2])*flat; w += flat; } zt /= w; xt /= w; len /= w;
        for (let k = 0; k < n; k++) { const o = P0(g+k), e = (g+k)%F*6+q*3, heel = Math.min(1, Math.max(0, (ty(g+k)-hy(g+k)-.01)/.03)); D[e+2] = (zt-s*k-A[o+5])*(1-heel)+(zt-s*k-len-A[o+2])*heel; D[e] = xt-A[o+3]; D[e+1] = -Math.min(hy(g+k), ty(g+k)); set[(g+k)%F] = 1; } i += n; }
      for (let i = 0; i < F; i++) if (!set[i]) { let b = 1, e = 1; while (!set[(i-b+F)%F]) b++; while (!set[(i+e)%F]) e++; let u = b/(b+e); u = u*u*(3-2*u); for (let k = 0; k < 3; k += 2) { const lo = D[(i-b+F)%F*6+q*3+k], hi = D[(i+e)%F*6+q*3+k]; D[i*6+q*3+k] = lo*(1-u)+hi*u; } const bell = Math.sin(Math.PI*b/(b+e)); D[i*6+q*3+1] = -Math.max(0, hy(i))*.20*bell; }
      for (let r = 0; r < 1; r++) { const t = D.slice(); for (let i = 0; i < F; i++) if (!set[i]) for (let k = 0; k < 3; k++) D[i*6+q*3+k] = (t[(i+F-1)%F*6+q*3+k]+2*t[i*6+q*3+k]+t[(i+1)%F*6+q*3+k])/4; } c.down ??= []; c.down[q] = set; }
    // hips rise over the straight supporting leg and dip while both feet are down
    const need = new Float32Array(F), R1 = (KN+SH)/L; for (let i = 0; i < F; i++) { let y = 9; for (let q = 0; q < 2; q++) if (c.down?.[q]?.[i]) { const o = i*12+q*6, e = i*6+q*3, x = A[o]+D[e]-H[e], z = A[o+2]+D[e+2]-H[e+2], r = R1*(Math.abs(z) < .16 ? .9935 : .9965); y = Math.min(y, Math.sqrt(Math.max(.01, r*r-x*x-z*z))-(H[e+1]-A[o+1]-D[e+1])); } need[i] = y; }
    for (let i = 0; i < F; i++) if (need[i] > 8) { let b = 1, e = 1; while (b < F && need[(i-b+F)%F] > 8) b++; while (e < F && need[(i+e)%F] > 8) e++; need[i] = Math.min(need[(i-b+F)%F], need[(i+e)%F]); } const l1 = need.map(v => Math.max(-.02, Math.min(.075, v))), lift = new Float32Array(F); for (let i = 0; i < F; i++) { let v = 0; for (let k = -2; k <= 2; k++) v += l1[(i+k+F)%F]; lift[i] = v/5; }
    c.lift = lift; c.fix = D; c.s *= K; }
}
function restHip(M, c) { let s = 0; const n = Math.min(c.f, 60); for (let i = 0; i < n; i++) s += M.d[(c.o+(i*c.f/n|0))*M.stride+97]/8000; return s/n; }

/** hand attitude from where the fingers point (F) and where the thumb points (T), for the left hand; curl closes the fingers. Used with HOLDS. */
export function grip(F, T, curl) { F = unit(F); const k = F[0]*T[0]+F[1]*T[1]+F[2]*T[2]; T = unit(T.map((v, i) => v-F[i]*k)); const Y = [T[1]*F[2]-T[2]*F[1], T[2]*F[0]-T[0]*F[2], T[0]*F[1]-T[1]*F[0]], m = [F[0], Y[0], T[0], F[1], Y[1], T[1], F[2], Y[2], T[2]], w = Math.sqrt(Math.max(0, 1+m[0]+m[4]+m[8]))/2, x = Math.sqrt(Math.max(0, 1+m[0]-m[4]-m[8]))/2, y = Math.sqrt(Math.max(0, 1-m[0]+m[4]-m[8]))/2, z = Math.sqrt(Math.max(0, 1-m[0]-m[4]+m[8]))/2, q = [Math.sign(m[7]-m[5] || 1)*x, Math.sign(m[2]-m[6] || 1)*y, Math.sign(m[3]-m[1] || 1)*z, w]; const f = [0, 0, 0, 0]; mul(f, 0, q, 0, [0, 0, -Math.sin(curl/2), Math.cos(curl/2)], 0); return { grip: q, fist: f }; }
