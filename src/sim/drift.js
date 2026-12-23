// Drift scoring. Call update(dt, vehicle) once per frame or per step; it reads the vehicle, never drains its events.
export const GRADES = [[0, ''], [600, 'NICE'], [1800, 'GREAT'], [4000, 'SUPERB'], [8000, 'INSANE'], [15000, 'UNREAL'], [30000, 'NEON GOD']];
export const DRIFT = { minAngle: 13, minSpeed: 8, maxAngle: 105, grace: 1.25, rate: 9, multMax: 8, failImpulse: 4.5, zoneMult: 1.5, wallNear: 1.1, flow: .35, stars: [.3, .55, .8] };
export class DriftScorer {
  constructor({ zones = [] } = {}) { this.zones = zones; this.events = []; this.best = 0; this.reset(); }
  setZones(z) { this.zones = z || []; }
  /** New run: clears the total, keeps the session best. */
  reset() {
    this.events.length = 0; this.hits = undefined; this.score = 0; this._clear();
    this.state = { active: false, angle: 0, points: 0, mult: 1, total: 0, best: this.best, combo: 0, grade: '', grace: 0, zone: null, wallTap: 0, duration: 0, nearWall: false, flow: 0, zoneScore: 0, zoneStars: 0 }; this.z = null;
  }
  _clear() { this.t = 0; this.links = 0; this.sign = 0; this.signT = 0; this.nearT = 0; this.nearCd = 0; this.flow = 0; this.slip0 = 0; this.linkT = 9; }
  /** Zone clear: how much of the way through was driven sideways, at what angle and speed. 1-3 stars. */
  _zone(dt, v, on, ang, spd) {
    const s = this.state; let z = null; for (const q of this.zones) if ((v.x - q.x) ** 2 + (v.z - q.z) ** 2 < q.r * q.r) { z = q; break; }
    const c = this.z;
    if (c && c.zone !== z) {
      const q = c.dist > c.zone.r * .7 ? c.q / c.dist : 0, stars = DRIFT.stars.filter(x => q >= x).length;
      if (stars && !c.hit) { const points = Math.round((400 + 600 * stars) * (stars === 3 ? 1.5 : 1) * Math.sqrt(s.mult) / 50) * 50; if (s.points > 0) s.points += points; else s.total += points; this.events.push({ type: 'zone', name: c.zone.name, points, stars }); }
      this.z = null; s.zoneScore = s.zoneStars = 0;
    }
    if (z) {
      const k = this.z || (this.z = { zone: z, dist: 0, q: 0, hit: false }), d = spd * dt; k.dist += d;
      if (on) k.q += d * (.35 + .4 * Math.min(1, ang / 38) + .25 * Math.min(1, spd / 24)); s.zoneScore = k.dist > 5 ? k.q / k.dist : 0; s.zoneStars = DRIFT.stars.filter(x => s.zoneScore >= x).length;
    }
    s.zone = z ? z.name : null;
  }
  _end(type, extra) {
    const s = this.state, pts = Math.round(s.points);
    if (type === 'bank') { s.total += pts; this.best = s.best = Math.max(s.best, pts); }
    if (pts > 0) this.events.push({ type, points: pts, mult: s.mult, grade: s.grade, total: Math.round(s.total), combo: s.combo, ...extra });
    s.active = false; s.points = 0; s.mult = 1; s.combo = 0; s.grade = ''; s.grace = 0; s.duration = 0; s.nearWall = false; this._clear();
  }
  update(dt, v) {
    if (!(dt > 0)) return this.state;
    const s = this.state, C = DRIFT, ang = Math.abs(v.slip) * 57.29578, spd = v.speed; if (this.events.length > 32) this.events.splice(0, 16);
    s.angle = spd > 3 ? ang : 0; s.wallTap = Math.max(0, s.wallTap - dt);
    if (this.hits === undefined || v.hits < this.hits) this.hits = v.hits;            // first call, or the car was reset
    const hit = v.hits > this.hits ? v.hitImpulse : 0; this.hits = v.hits;
    if (hit > C.failImpulse) { if (this.z) this.z.hit = true; if (s.points > 0) this._end('fail', { reason: 'hit' }); return s; }
    const on = ang > C.minAngle && ang < C.maxAngle && spd > C.minSpeed && v.forward > -2;
    this._zone(dt, v, on, ang, spd);
    if (on) {
      if (!s.active && s.points === 0) this._clear();
      s.active = true; s.grace = C.grace; this.t += dt; s.duration = this.t;
      const sg = Math.sign(v.slip); if (sg === this.sign) this.signT += dt; else { if (this.sign && this.signT > .35) { this.links++; s.combo = this.links; this.linkT = 0; } this.sign = sg; this.signT = 0; }
      // flow: a steady, committed slide pays more; sawing at the wheel or tapping walls resets it
      const rate = Math.abs(v.slip - this.slip0) / dt; this.slip0 = v.slip; this.linkT += dt; const smooth = rate < .55 || this.linkT < .9; this.flow = Math.max(0, Math.min(1, this.flow + dt * (smooth ? .45 : -.8))); if (hit > 0) this.flow = 0; s.flow = this.flow;
      const m = Math.min(C.multMax, 1 + Math.floor(this.t / 2) * .5 + this.links * .5); if (m > s.mult) { s.mult = m; this.events.push({ type: 'mult', mult: m }); }
      // near wall: gap between the outer rear corner and a solid
      let near = 0; const w = v.world;
      if (w) { const c = Math.cos(v.h), n = Math.sin(v.h), r = sg * v.halfW, x = v.x + c * v.xR + n * r, z = v.z - n * v.xR + c * r, d = w.dist(x, z); if (d < C.wallNear) near = 1 - Math.max(0, d) / C.wallNear * .6; }
      this.nearCd -= dt; s.nearWall = near > 0; this.nearT = near ? this.nearT + dt : 0;
      let add = Math.pow(Math.min(ang, 60) / 30, 1.15) * spd * (.8 + .4 * Math.min(1, spd / 40)) * C.rate * (1 + C.flow * this.flow) * (1 + near) * (s.zone ? C.zoneMult : 1) * s.mult * dt;
      if (this.nearT > .2 && this.nearCd <= 0) { const b = Math.round(150 * s.mult); add += b; this.nearCd = 2; this.events.push({ type: 'nearwall', points: b, tap: false }); }
      if (hit > 0 && s.wallTap <= 0) { const b = Math.round(250 * s.mult); add += b; s.wallTap = 1.2; this.events.push({ type: 'nearwall', points: b, tap: true }); }
      s.points += add; for (const g of GRADES) if (s.points >= g[0]) s.grade = g[1];
    } else if (s.points > 0) {
      s.active = false; s.nearWall = false; s.flow = this.flow = Math.max(0, this.flow - dt); s.grace -= dt * (spd < 3 ? 3 : 1);
      if (ang >= C.maxAngle && spd > C.minSpeed) this._end('fail', { reason: 'spin' });
      else if (s.grace <= 0) this._end('bank');
    }
    return s;
  }
}
