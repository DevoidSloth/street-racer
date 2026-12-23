import * as THREE from 'three';
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), damp = (k, dt) => 1-Math.exp(-k*dt);
export class Rig {
  constructor(camera) { this.c = camera; this.mode = 0; this.h = 0; this.fov = 58; this.shake = 0; this.orb = { a: .7, e: .16, r: 6.2, ta: .7, te: .16, tr: 6.2, y: .62 }; this.look = new THREE.Vector3(); this.t = 0; this.snap = true; this.dist = 5.3; }
  chase(v, world, dt, back, sh = 1) {
    this.t += dt; const c = this.c, sp = Math.abs(v.speed), va = sp > 3 ? Math.atan2(-v.vz, v.vx) : v.h, fwd = (v.forward ?? 1) >= -1; const slip = fwd ? wrap(va-v.h) : 0;
    let th = v.h+THREE.MathUtils.clamp(slip, -1.1, 1.1)*.62; if (this.snap) this.h = th; this.h += wrap(th-this.h)*damp(5.2, dt);
    const h = back ? v.h+Math.PI : this.h, cs = Math.cos(h), sn = Math.sin(h), k = Math.min(1, sp/75), nit = v.nitroOn ? 1 : 0;
    this.shake = Math.max(0, this.shake-dt*2.6); const s = (this.shake*this.shake*.10+k*k*.006+nit*.006+(v.shake ?? 0)*.0035)*sh, n = f => Math.sin(this.t*f)*.6+Math.sin(this.t*f*1.73+1.3)*.4;
    const lg = THREE.MathUtils.clamp(v.latG ?? 0, -1.5, 1.5); this.lg = (this.lg ?? 0)+(lg-(this.lg ?? 0))*damp(4, dt); let fov = 60+k*19+nit*7+(v.drift ?? 0)*4;
    if (this.mode < 2) {
      const D = (this.mode ? 6.9 : 5.1)+k*.55-(v.longG ?? 0)*.10, H = this.mode ? 2.15 : 1.48; this.dist += (D-this.dist)*damp(this.snap ? 999 : 6, dt); let r = this.dist;
      for (let q = 1.5; q < r; q += .4) if (world && world.dist(v.x-cs*q, v.z+sn*q) < .35) { r = Math.max(1.8, q-.4); break; }
      const gy = world?.height(v.x-cs*r, v.z+sn*r) ?? 0, by = (v.y ?? 0)+H-Math.sin(v.slope ?? 0)*r*.55; this.cy = this.snap ? by : this.cy+(by-this.cy)*damp(9, dt); c.position.set(v.x-cs*r, Math.max(this.cy, gy+.55), v.z+sn*r); const L = 3.4; this.look.set(v.x+cs*L, (v.y ?? 0)+(this.mode ? .85 : .80)+Math.sin(v.slope ?? 0)*L*.6, v.z-sn*L); c.up.set(0, 1, 0); c.lookAt(this.look);
      c.rotateZ((v.roll ?? 0)*.35-THREE.MathUtils.clamp(slip, -1, 1)*.035-this.lg*.012);
    } else {
      const cx = Math.cos(v.h), sx = Math.sin(v.h), f = this.mode === 2 ? .45 : 2.05, y = this.mode === 2 ? 1.12 : .58, b = back ? -1 : 1; c.position.set(v.x+cx*f, (v.y ?? 0)+y+(v.heave ?? 0), v.z-sx*f); this.look.set(c.position.x+cx*8*b, c.position.y-.35, c.position.z-sx*8*b); c.up.set(0, 1, 0); c.lookAt(this.look); c.rotateZ((v.roll ?? 0)*.7); fov += 8;
    }
    c.rotateX(n(31)*s); c.rotateY(n(27)*s); c.rotateZ(n(23)*s*.7); this.fov += (fov-this.fov)*damp(this.snap ? 999 : 4, dt); c.fov = this.fov; c.near = .12; c.updateProjectionMatrix(); this.snap = false;
  }
  orbit(p, dt, fov = 36, shiftX = 0, world = null) { const o = this.orb, k = damp(5, dt); o.a += (o.ta-o.a)*k; o.e += (o.te-o.e)*k; o.r += (o.tr-o.r)*k; const ce = Math.cos(o.e); let r = o.r; this.c.position.set(p.x+Math.cos(o.a)*ce*r, p.y+Math.max(.16, o.y+Math.sin(o.e)*r), p.z-Math.sin(o.a)*ce*r); this.c.up.set(0, 1, 0); this.c.lookAt(p.x, p.y+o.y, p.z); if (shiftX) { this.c.translateX(shiftX); } this.c.fov = fov; this.c.near = .05; this.c.updateProjectionMatrix(); this.fov = fov; this.snap = true; }
}
