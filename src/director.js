import * as THREE from 'three';
// Records every car, plays it back, and films it. Because the take is already recorded, each camera knows where the car is going.
const HZ = 60, CAR = 17, WH = 6, N = CAR+WH*4, KEYS = ['x', 'y', 'z', 'h', 'roll', 'pitch', 'heave', 'steerAngle', 'brake', 'speed', 'drift', 'slope', 'vx', 'vz', 'rpm', 'throttle', 'boost'], WK = ['spin', 'comp', 'skid', 'x', 'z', 'surface'];
const lerp = (a, b, k) => a+(b-a)*k, wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (x, a, b) => Math.min(b, Math.max(a, x)), ease = k => k*k*(3-2*k);
export class Recorder {
  constructor(seconds = 75) { this.cap = seconds*HZ; this.clear(); }
  clear() { this.tr = []; this.n = 0; this.acc = 0; }
  /** call once per frame with the live vehicles; stores at 60 Hz. Track 0 is the player. */
  push(vs, dt) { this.acc += dt; if (this.acc < 1/HZ-1e-4) return; this.acc = Math.min(this.acc-1/HZ, 1/HZ); const k = (this.n % this.cap)*N;
    vs.forEach((v, i) => { const a = this.tr[i] ??= new Float32Array(this.cap*N); KEYS.forEach((q, j) => a[k+j] = v[q] ?? 0); for (let w = 0; w < 4; w++) WK.forEach((q, j) => a[k+CAR+w*WH+j] = v.wheels[w][q] ?? 0); }); this.n++; }
  get length() { return Math.max(0, Math.min(this.n, this.cap)-2)/HZ; }
  sample(i, t, out) { const a = this.tr[i], first = Math.max(0, this.n-this.cap), f = clamp(t, 0, this.length)*HZ, q = Math.floor(f), k = f-q, A = ((first+q) % this.cap)*N, B = ((first+q+1) % this.cap)*N; out.wheels ??= [0, 1, 2, 3].map(() => ({})); out.events ??= [];
    const jump = Math.hypot(a[B]-a[A], a[B+2]-a[A+2]) > 4; const kk = jump ? 0 : k;
    KEYS.forEach((n, j) => out[n] = n === 'h' ? a[A+j]+wrap(a[B+j]-a[A+j])*kk : lerp(a[A+j], a[B+j], kk)); for (let w = 0; w < 4; w++) { const o = CAR+w*WH; WK.forEach((n, j) => out.wheels[w][n] = n === 'surface' ? a[A+o+j] : lerp(a[A+o+j], a[B+o+j], kk)); } out.forward = out.speed; return out; }
}
export class Director {
  constructor(camera, rec) { this.c = camera; this.rec = rec; this.on = false; this.a = {}; this.b = {}; this.p = new THREE.Vector3(); this.l = new THREE.Vector3(); this.sm = new THREE.Vector3(); }
  start(world, from = 0, to = this.rec.length) { this.w = world; this.t = from; this.from = from; this.to = to; this.on = to-from > 1.5; this.shot = null; this.last = []; this.cars = this.rec.tr.map(() => ({})); return this.on; }
  stop() { this.on = false; this.fixedRate = 0; this.once = false; }
  at(t, o = this.a) { return this.rec.sample(this.sub ?? 0, t, o); }
  /** camera-crane smooth centre of the car's path */
  mean(t, out, w = .45) { out.set(0, 0, 0); let s = 0; for (let i = -4; i <= 4; i++) { const q = this.at(clamp(t+i*w/4, this.from, this.to)), k = 1-Math.abs(i)/5; out.x += q.x*k; out.y += q.y*k; out.z += q.z*k; s += k; } return out.multiplyScalar(1/s); }
  dir(t) { const p = this.mean(t-.25, this._d1 ??= new THREE.Vector3()), q = this.mean(t+.25, this._d2 ??= new THREE.Vector3()); return Math.hypot(q.x-p.x, q.z-p.z) < .15 ? this.at(t).h : Math.atan2(-(q.z-p.z), q.x-p.x); }
  gy(x, z) { return this.w.height(x, z); }
  /** where a shot puts the camera (P), what it looks at (L), and the lens, at take time t */
  eval(s, t, P, L) { this.sub = s.on; let k = clamp((t-s.t0)/(s.t1-s.t0), 0, 1); if (s.span) k = lerp(s.span[0], s.span[1], k); const q = this.at(t), cs = Math.cos(q.h), sn = Math.sin(q.h); let fov = s.fov, roll = 0; L.set(q.x, q.y+.62, q.z);
    if (s.type === 'side' || s.type === 'lead' || s.type === 'crane') { const m = this.mean(t, this.sm), a = this.dir(t)+s.ang+s.arc*(k-.5), r = lerp(s.r0, s.r1, ease(k)), y = lerp(s.y0, s.y1, ease(k)); P.set(m.x+Math.cos(a)*r, 0, m.z-Math.sin(a)*r); P.y = Math.max(m.y+y, this.gy(P.x, P.z)+.22); L.lerp(this._l2 ??= new THREE.Vector3(), 0); L.x = lerp(L.x, m.x, .35); L.z = lerp(L.z, m.z, .35); if (s.type === 'crane') L.y += 0; }
    else if (s.type === 'pan') { P.copy(s.p); const d = P.distanceTo(L); fov = clamp(2*Math.atan(s.size/d)*57.3, 9, 52); const lag = this.mean(t-.03, this.sm, .12); L.set(lag.x, lag.y+.6, lag.z); }
    else if (s.type === 'rush') { P.copy(s.p).lerp(s.q, k); }
    else if (s.type === 'wheel') { const f = s.f, z = s.z; P.set(q.x+cs*f+sn*z, q.y+.34, q.z-sn*f+cs*z); L.set(q.x+cs*(f+s.look*4)+sn*z*.55, q.y+.36, q.z-sn*(f+s.look*4)+cs*z*.55); roll = s.z*.02; }
    else if (s.type === 'still') { const g = (t-s.t0)/((s.secs ?? 3)*(this.fixedRate || 1))-.5; P.set(s.p.x+s.move[0]*g, s.p.y+s.move[1]*g, s.p.z+s.move[2]*g); L.fromArray(s.l); }
    else if (s.type === 'mount') { // bolted to the car: p and l are [forward, up, right] in metres
      const pi = Math.sin(q.pitch || 0), at = (v, o) => o.set(q.x+cs*v[0]+sn*v[2], q.y+v[1]+pi*v[0], q.z-sn*v[0]+cs*v[2]); at(s.a, P); at(s.b, L); if (s.a2) { at(s.a2, this._m ??= new THREE.Vector3()); P.lerp(this._m, ease(k)); } }
    else if (s.type === 'pass') { // stands low beside the line and lets the car tear past
      if (!s.pp) { const tm = lerp(s.t0, s.t1, s.at ?? .55), m = this.at(tm, {}), a = this.dir(tm); let bd = -9; for (const g of [1, -1]) { const x = m.x+Math.sin(a)*s.gap*g, z = m.z+Math.cos(a)*s.gap*g, d = this.w.dist(x, z)+(g === (s.sg ?? 1) ? s.sg ? 99 : .4 : 0); if (d > bd) { bd = d; s.pp = new THREE.Vector3(x, this.gy(x, z)+(s.y ?? .4), z); } } }
      P.copy(s.pp); L.y = q.y+.55; }
    else if (s.type === 'hood') { P.set(q.x+cs*2.6+sn*s.z, q.y+.62, q.z-sn*2.6+cs*s.z); L.set(q.x-cs*2, q.y+.85, q.z+sn*2); }
    if (s.hop) for (let i = 1; i < this.rec.tr.length; i++) { const o = this.rec.sample(i, t, this._h ??= {}) ?? this._h, u = clamp((3.8-Math.hypot(o.x-P.x, o.z-P.z))/1.9, 0, 1); P.y = Math.max(P.y, lerp(P.y, o.y+1.8, u*u*(3-2*u))); } // lifts over rivals instead of cutting through them
    if (s.mid != null) { const o = this.rec.sample(s.mid, t, this._md ??= {}), w = s.mw ?? .5; L.x = lerp(L.x, o.x, w); L.y = lerp(L.y, o.y+.62, w); L.z = lerp(L.z, o.z, w); } // frames two cars
    if (s.fov1 != null) fov = lerp(fov, s.fov1, s.snap ? 1-Math.pow(1-k, s.snap) : ease(k)); if (s.roll) roll += lerp(s.roll[0], s.roll[1], ease(k));
    if (s.whip) { const w = s.whip*Math.pow(1-clamp(k/.3, 0, 1), 3); const dx = L.x-P.x, dz = L.z-P.z, c = Math.cos(w), n = Math.sin(w); L.x = P.x+dx*c-dz*n; L.z = P.z+dx*n+dz*c; } // swings onto the car
    s.k = k; return { fov, roll }; }
  clear(P, L) { let m = 9; const d = P.distanceTo(L), n = Math.max(2, Math.ceil(d/1.5)); for (let i = 0; i <= n; i++) { const f = i/n, x = lerp(P.x, L.x, f), z = lerp(P.z, L.z, f), y = lerp(P.y, L.y, f)-this.gy(x, z); if (y < .05) return -1; if (y < 6) m = Math.min(m, this.w.dist(x, z)); } return m; }
  blocked(t, P, L) { const o = this._o ??= {}; let n = 0; const dx = L.x-P.x, dz = L.z-P.z, d2 = dx*dx+dz*dz; for (let i = 1; i < this.rec.tr.length; i++) { this.rec.sample(i, t, o); const k = ((o.x-P.x)*dx+(o.z-P.z)*dz)/d2; if (k > -.1 && k < .85 && Math.hypot(o.x-P.x-dx*k, o.z-P.z-dz*k) < 2.3) n++; } return n; }
  candidates(t0, t1) { const r = (a, b) => a+Math.random()*(b-a), sg = () => Math.random() < .5 ? -1 : 1, C = [], tm = lerp(t0, t1, .55), m = this.at(tm, this.b), mx = m.x, my = m.y, mz = m.z, a = this.dir(tm);
    for (let i = 0; i < 5; i++) { const s = sg(), d = r(5, 11), y = r(.3, 1.1), x = mx+Math.sin(a)*d*s+Math.cos(a)*r(0, 9), z = mz+Math.cos(a)*d*s-Math.sin(a)*r(0, 9); C.push({ type: 'pan', p: new THREE.Vector3(x, this.gy(x, z)+y, z), size: r(1.5, 2.3) }); }
    for (const s of [-1, 1]) { C.push({ type: 'side', ang: s*r(1.2, 1.9), arc: s*r(-.5, .5), r0: r(4.6, 6), r1: r(4, 5.4), y0: r(.35, .6), y1: r(.4, 1), fov: r(30, 40) }, { type: 'lead', ang: s*r(.1, .5), arc: -s*r(.1, .5), r0: r(6, 8), r1: r(4.4, 5.6), y0: r(.3, .5), y1: r(.35, .7), fov: r(28, 38) }, { type: 'wheel', f: -.35, z: s*1.35, look: -1, fov: 58 }, { type: 'wheel', f: -2.5, z: s*1.25, look: 1, fov: 62 }); }
    C.push({ type: 'crane', ang: Math.PI+r(-.5, .5), arc: r(-.7, .7), r0: r(9, 13), r1: r(7, 9), y0: r(6, 11), y1: r(2, 4), fov: 42 });
    const e = this.at(t1, this.b), b = this.dir(t1), s = sg(), P = new THREE.Vector3(e.x+Math.cos(b)*16+Math.sin(b)*2.4*s, 0, e.z-Math.sin(b)*16+Math.cos(b)*2.4*s), Q = new THREE.Vector3(e.x+Math.cos(b)*3+Math.sin(b)*2.5*s, 0, e.z-Math.sin(b)*3+Math.cos(b)*2.5*s); P.y = this.gy(P.x, P.z)+.35; Q.y = this.gy(Q.x, Q.z)+.45; C.push({ type: 'rush', p: P, q: Q, fov: 44 }); return C; }
  pick() { const t0 = this.t, left = this.to-t0; let drift = 0; for (let i = 0; i < 12; i++) drift = Math.max(drift, this.at(Math.min(this.to, t0+i*.25)).drift); const len = Math.min(left < 5 ? left : 9, 2.4+Math.random()*1.9), t1 = t0+len, P = new THREE.Vector3(), L = new THREE.Vector3(); let best = null, bs = -1e9;
    for (const s of this.candidates(t0, t1)) { s.t0 = t0; s.t1 = t1; let c = 9, far = 0, hide = 0; for (let i = 0; i <= 6; i++) { this.eval(s, lerp(t0, t1, i/6), P, L); c = Math.min(c, this.clear(P, L)); hide += this.blocked(lerp(t0, t1, i/6), P, L); far = Math.max(far, P.distanceTo(L)); }
      const lastI = this.last.indexOf(s.type); let sc = Math.random()*1.4+(c > .25 ? 4 : c > .05 ? 1 : -6)-(lastI >= 0 ? 2.6-lastI*.8 : 0)-Math.max(0, far-45)*.05-hide*.9; if (s.type === 'wheel') sc += drift > .4 ? .3 : -1.2; if (s.type === 'side' || s.type === 'lead') sc += .5; if (sc > bs) { bs = sc; best = s; } }
    best.slow = drift > .55 && ['pan', 'side', 'lead'].includes(best.type) && Math.random() < .4; this.last = [best.type, ...this.last].slice(0, 3); this.shot = best; return true; }
  /** film one planned shot: {type, ...params, t0, len, rate?}. p/q may be arrays. */
  force(s) { for (const k of ['p', 'q']) if (Array.isArray(s[k])) s[k] = new THREE.Vector3(...s[k]); this.t = s.t0; this.shot = { fov: 40, arc: 0, ...s, t1: s.t0+s.len }; this.fixedRate = s.rate ?? 1; this.on = true; this.once = true; }
  get rate() { if (this.fixedRate) return this.fixedRate; const s = this.shot; if (!s?.slow) return 1; const k = s.k ?? 0; return lerp(1, .35, ease(clamp((k-.18)/.14, 0, 1))*(1-ease(clamp((k-.75)/.15, 0, 1)))); }
  /** dt is already scaled by `rate`. Returns {cut, fov, focus}. */
  update(dt) { this.t += dt; let cut = false; if (this.t >= this.to) { if (this.once) { this.on = false; return { cut: true }; } this.t = this.from; this.shot = null; } if (!this.shot || this.t >= this.shot.t1) cut = this.pick();
    this.rec.tr.forEach((_, i) => this.rec.sample(i, this.t, this.cars[i])); const e = this.eval(this.shot, this.t, this.p, this.l); this.film(e.fov, e.roll); return { cut, focus: this.shot.type === 'wheel' ? 1.25 : this.p.distanceTo(this.l)-.9 }; }
  film(fov, roll = 0) { const c = this.c, T = (this.T = (this.T ?? 0)+1/60), K = this.shot?.shake ?? 0, n = K ? f => (Math.sin(T*f*9)*.5+Math.sin(T*f*15.7+2.1)*.3+Math.sin(T*f*27.1+.7)*.2)*(1+K) : f => Math.sin(T*f)*.6+Math.sin(T*f*1.71+2.1)*.4, h = .0011*(K ? 2.2*K : 1)*Math.min(1, fov/40); c.position.copy(this.p); c.up.set(0, 1, 0); c.lookAt(this.l); c.rotateX(n(1.9)*h); c.rotateY(n(1.5)*h); if (roll) c.rotateZ(roll); c.fov = fov; c.near = .08; c.updateProjectionMatrix(); }
  /** slow dolly over a list of establishing shots; returns false when finished */
  intro(shots, world, each = 2.5) { this.w = world; this.I = { shots, each, t: 0, i: -1 }; }
  introUpdate(dt) { const I = this.I; if (!I) return null; I.t += dt; const i = Math.floor(I.t/I.each); if (i >= I.shots.length) { this.I = null; return null; } const s = I.shots[i], k = (I.t-i*I.each)/I.each, cut = i !== I.i; I.i = i; this.p.fromArray(s.p); this.l.fromArray(s.t); const v = (this._v ??= new THREE.Vector3()).subVectors(this.l, this.p), d = v.length(); v.normalize(); const sx = -v.z, sz = v.x, m = Math.min(2.2, d*.05), sgn = i & 1 ? -1 : 1; this.p.x += v.x*m*(k-.5)*1.5+sx*m*(k-.5)*sgn; this.p.z += v.z*m*(k-.5)*1.5+sz*m*(k-.5)*sgn; this.p.y = Math.max(this.p.y+m*.2*(.5-k), world_h(this.w, this.p)+.25); this.film(s.fov ?? 35); return { cut, focus: d, i }; }
}
const world_h = (w, p) => w ? w.height(p.x, p.z) : 0;
