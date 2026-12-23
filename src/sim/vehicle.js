// Drift-tuned vehicle dynamics: slip-based tyres, load transfer, driveline and terrain do the driving.
// The assist is a pair of virtual hands on the wheel: in a slide the player's steering asks for a RATE of rotation and the hands find
// the front wheel angle that gives it. So angle is something you build, hold and spend; nothing pulls the car to a preset one.
//
// Conventions (beyond CONTRACT.md):
//  x,z      = centre of the wheelbase on the ground (the mesh origin). vx,vz = velocity of the centre of gravity.
//  yawRate  = dh/dt, + = turning LEFT.   slip = angle from nose to velocity, + = travelling to the right of the nose (a left-hand drift).
//             So wheels pointing along the travel direction have steerAngle ~= slip.
//  pitch    = rotation.z of a +x-forward body (+ = nose up); roll = rotation.x (+ = leans to the right); heave = metres, + up.
//  comp     = upward wheel travel in the body frame: place the wheel at local y = R + comp inside the pitched/rolled/heaved body.
const G = 9.81, D2R = Math.PI / 180, HP = 745.7;
const clamp = (x, a, b) => x < a ? a : x > b ? b : x;
const lerp = (a, b, t) => a + (b - a) * t;
const sstep = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const mag = (a, m) => a < -m ? -m : a > m ? m : a;
const wrap = a => { a %= 2 * Math.PI; return a > Math.PI ? a - 2 * Math.PI : a < -Math.PI ? a + 2 * Math.PI : a; };

/** Global feel knobs. Per-car character lives in CAR_SPECS. */
export const TUNE = {
  assist: .85,                                    // default for vehicle.assist: 0 raw .. 1 arcade
  key: { rise: 7.5, riseFast: 3.2, cross: 20, back: 17 }, // 1/s, keyboard steering ramp (riseFast at 250 km/h); cross = changing sides
  pad: { rise: 16, riseFast: 9, cross: 26, back: 22 },   // same for input.analog
  wheelRate: 16,                                  // rad/s, how fast the front wheels can be turned
  rateIn: 1.5, rateOut: 3.4,                     // rad/s of drift angle asked for at full steer into / out of the slide
  decayOff: 1.9, decayOn: .16,                    // 1/s, how fast the angle closes with neutral steering, off / on throttle
  handsD: 10, handsFeel: .85,                    // yaw-rate gain; share of the rear axle's own moment the hands cancel (rest = weight and throttle felt)
  handsExtra: 1.5,                                // torque beyond what the front tyres can give, at full assist
  keepLoose: .15,                                 // rear grip given up while steering into an existing slide, so it can be held on any throttle
  hbFade: .18,                                    // rear grip still missing right after a handbrake pull, fades over ~0.6 s
  lineAssist: 2.4,                                // m/s2 of extra path curvature from steering in a drift
  throttleLine: .34,                              // how much throttle opens (and lifting tightens) the line in a slide
  scrubKeep: .60,                                 // share of drift speed loss removed at full throttle
  transferOn: 1.25, transferOff: 2.0,                                 // exaggeration of fore-aft weight transfer: lift-off and brake rotation
  gripDamp: 3.0,                                  // 1/s, yaw stability while gripping
  plant: 1.09, plantFast: 1.24,                   // rear grip margin at town speed / 200 km/h
  kickTime: .34, kickTorque: 1.9,                 // throttle stab ("clutch kick")
  exitBoost: 2.6,                                 // m/s2, launch when the tyres hook up after a drift
  restitution: .24, wallFriction: .12, wallCalm: .6,             // wallCalm: share of the twist from walls removed at full assist
  nitroBurn: 1 / 4.5, nitroRegen: 1 / 45, nitroDrift: 1 / 9, nitroAccel: 3.6,
};
export const ASSIST = { arcade: 1, sport: .52, pro: .1 };

// torque curve shapes over rpm/redline
const CURVES = {
  na: [.45, .62, .74, .82, .89, .95, .99, 1, .98, .93, .84],
  turbo: [.30, .42, .60, .82, .96, 1, 1, .98, .93, .85, .74],
  rotary: [.30, .42, .56, .70, .82, .91, .97, 1, 1, .97, .91],
  v8: [.62, .78, .90, .97, 1, 1, .98, .94, .88, .80, .69],
  bigblock: [.74, .90, .99, 1, .99, .96, .91, .85, .77, .68, .57],
};
function curve(c, x) { x = clamp(x, 0, 1) * 10; const i = Math.min(9, x | 0); return c[i] + (c[i + 1] - c[i]) * (x - i); }

function spec(o) {
  const c = CURVES[o.engine]; let pk = 0;
  for (let i = 0; i <= 100; i++) pk = Math.max(pk, curve(c, i / 100) * i / 100);
  const wR = o.redline * Math.PI / 30;
  o.curve = c; o.peakTorque = o.power * HP / (pk * wR);                       // N m, so that the curve peaks at `power`
  const vt = o.top / 3.6; o.dragK = (o.power * HP * .97 - .012 * o.mass * G * vt) / vt ** 3; // drag balances power at `top`
  const n = o.nGears, v1 = o.v1 / 3.6, vn = vt * 1.05; o.gearSpeed = [];      // road speed at redline for each gear
  for (let i = 0; i < n; i++) { const t = i / (n - 1); o.gearSpeed.push(v1 * Math.pow(vn / v1, t * (1.12 - .12 * t))); }
  o.syR = o.syR || .14; o.gears = o.gearSpeed.map(v => +(wR * o.dim.R / v).toFixed(3));             // total ratio (gearbox * final drive)
  return Object.freeze(o);
}
const dim = (wb, fo, ro, R, trackF, trackR, halfW) => ({ wb, fo, ro, R, trackF, trackR, halfW, xF: wb / 2 + fo, xR: -wb / 2 - ro });
// power hp (street-drift tuned), top km/h, v1 = km/h at redline in 1st, wf = front weight share, cg = height m, iz = yaw inertia factor,
// gripF/gripR = peak friction, tail = rear friction kept when sliding, turbo = share of torque that waits for boost, spool 1/s,
// lock deg, angle = drift angle at full steer + throttle (deg), snap = rotation eagerness, stats = UI bars
export const CAR_SPECS = {
  seiryu: spec({ dim: dim(2.665, .86, 1.07, .328, .773, .794, .915), mass: 1540, power: 520, drive: 'awd', rearBias: .74, engine: 'turbo', nGears: 6, redline: 8200, idle: 950, top: 288, v1: 74, wf: .54, cg: .47, iz: 1.02, gripF: 1.24, gripR: 1.27, tail: .87, turbo: .45, spool: 2.0, lock: 46, angle: 39, snap: .97, stiff: 1.1, stats: { speed: 7.8, accel: 8.6, drift: 6.8, handling: 8.4 } }),
  hayate: spec({ dim: dim(2.55, .93, 1.03, .326, .76, .775, .93), mass: 1510, power: 580, drive: 'rwd', engine: 'turbo', nGears: 6, redline: 7600, idle: 850, top: 296, v1: 78, wf: .52, cg: .46, iz: 1.0, gripF: 1.21, gripR: 1.24, tail: .86, turbo: .6, spool: 1.35, lock: 48, angle: 44, snap: 1.0, stiff: 1.0, stats: { speed: 8.3, accel: 7.9, drift: 8.0, handling: 7.4 } }),
  rota: spec({ dim: dim(2.425, .92, .94, .318, .75, .765, .92), mass: 1240, power: 420, drive: 'rwd', engine: 'rotary', nGears: 5, redline: 9000, idle: 1100, top: 272, v1: 76, wf: .50, cg: .42, iz: .92, gripF: 1.24, gripR: 1.23, tail: .86, turbo: .42, spool: 2.2, lock: 50, angle: 46, snap: 1.1, stiff: 1.15, stats: { speed: 7.2, accel: 7.6, drift: 8.9, handling: 8.6 } }),
  kage: spec({ dim: dim(2.525, .90, 1.00, .318, .745, .765, .90), mass: 1240, power: 390, drive: 'rwd', engine: 'turbo', nGears: 6, redline: 7800, idle: 900, top: 256, v1: 70, wf: .53, cg: .45, iz: .95, gripF: 1.21, gripR: 1.18, tail: .87, turbo: .40, spool: 2.6, lock: 54, angle: 48, snap: 1.12, stiff: 1.1, stats: { speed: 6.6, accel: 7.1, drift: 9.6, handling: 8.2 } }),
  toge: spec({ dim: dim(2.40, .79, .99, .292, .70, .705, .83), mass: 940, power: 215, drive: 'rwd', engine: 'na', nGears: 5, redline: 8600, idle: 950, top: 222, v1: 62, wf: .53, cg: .46, iz: .90, gripF: 1.13, gripR: 1.13, tail: .88, turbo: 0, spool: 4, lock: 52, angle: 45, snap: 1.18, stiff: .85, stats: { speed: 5.0, accel: 5.4, drift: 9.3, handling: 8.8 } }),
  stutt: spec({ dim: dim(2.457, .98, 1.12, .345, .79, .79, .955), mass: 1435, power: 520, drive: 'rwd', engine: 'na', nGears: 7, redline: 9000, idle: 950, top: 318, v1: 78, wf: .42, cg: .42, iz: 1.02, gripF: 1.30, gripR: 1.255, tail: .86, turbo: 0, spool: 4, lock: 45, angle: 40, snap: 1.04, stiff: 1.35, stats: { speed: 8.8, accel: 8.8, drift: 6.9, handling: 9.5 } }),
  stallion: spec({ dim: dim(2.72, .86, 1.19, .350, .80, .82, .96), mass: 1700, power: 560, drive: 'rwd', engine: 'v8', nGears: 6, redline: 7400, idle: 800, top: 276, v1: 76, wf: .54, cg: .50, iz: 1.05, gripF: 1.17, gripR: 1.17, tail: .87, turbo: 0, spool: 4, lock: 48, angle: 45, snap: .93, stiff: .85, stats: { speed: 7.4, accel: 7.5, drift: 8.4, handling: 6.6 } }),
  brawler: spec({ dim: dim(2.794, .94, 1.10, .348, .79, .80, .97), mass: 1740, power: 540, drive: 'rwd', engine: 'bigblock', nGears: 4, redline: 6200, idle: 750, top: 262, v1: 88, wf: .56, cg: .53, iz: 1.08, gripF: 1.10, gripR: 1.08, tail: .88, turbo: 0, spool: 4, lock: 47, angle: 47, snap: .86, stiff: .65, stats: { speed: 7.0, accel: 7.0, drift: 8.6, handling: 5.4 } }),
  toro: spec({ dim: dim(2.70, 1.05, 1.02, .350, .86, .85, 1.02), mass: 1620, power: 780, drive: 'rwd', engine: 'na', nGears: 7, redline: 8600, idle: 1000, top: 350, v1: 88, wf: .43, cg: .38, iz: 1.04, gripF: 1.31, gripR: 1.28, tail: .85, turbo: 0, spool: 4, lock: 45, angle: 39, snap: .98, stiff: 1.45, stats: { speed: 10, accel: 9.6, drift: 6.4, handling: 9.0 } }),
  // --- second collection
  raijin: spec({ dim: dim(2.625, .93, .935, .322, .765, .765, .905), mass: 1390, power: 450, drive: 'awd', rearBias: .66, engine: 'turbo', nGears: 6, redline: 7900, idle: 950, top: 268, v1: 66, wf: .57, cg: .46, iz: .96, gripF: 1.27, gripR: 1.26, tail: .88, turbo: .5, spool: 2.4, lock: 47, angle: 41, snap: 1.10, stiff: 1.2, stats: { speed: 7.2, accel: 8.5, drift: 6.9, handling: 9.1 } }),
  boxa: spec({ dim: dim(2.52, .90, .945, .316, .745, .75, .905), mass: 1290, power: 400, drive: 'awd', rearBias: .70, engine: 'turbo', nGears: 5, redline: 7900, idle: 900, top: 252, v1: 68, wf: .56, cg: .43, iz: .97, gripF: 1.22, gripR: 1.20, tail: .89, turbo: .55, spool: 1.8, lock: 48, angle: 43, snap: 1.05, stiff: .95, stats: { speed: 6.7, accel: 8.0, drift: 7.6, handling: 8.5 } }),
  shiden: spec({ dim: dim(2.53, 1.03, .87, .318, .76, .77, .935), mass: 1270, power: 430, drive: 'rwd', engine: 'na', nGears: 6, redline: 9200, idle: 1000, top: 290, v1: 76, wf: .43, cg: .40, iz: .84, gripF: 1.29, gripR: 1.26, tail: .85, syR: .125, turbo: 0, spool: 4, lock: 47, angle: 41, snap: 1.14, stiff: 1.25, stats: { speed: 7.8, accel: 7.9, drift: 7.5, handling: 9.5 } }),
  hakone: spec({ dim: dim(2.305, .87, .94, .310, .70, .71, .85), mass: 1060, power: 310, drive: 'rwd', engine: 'na', nGears: 5, redline: 8000, idle: 850, top: 246, v1: 72, wf: .52, cg: .45, iz: 1.02, gripF: 1.12, gripR: 1.105, tail: .90, syR: .155, turbo: 0, spool: 4, lock: 50, angle: 46, snap: 1.02, stiff: .75, stats: { speed: 6.3, accel: 6.8, drift: 9.0, handling: 7.6 } }),
  tourer: spec({ dim: dim(2.73, .93, 1.10, .322, .755, .765, .90), mass: 1430, power: 520, drive: 'rwd', engine: 'turbo', nGears: 5, redline: 7600, idle: 800, top: 276, v1: 84, wf: .54, cg: .48, iz: 1.08, gripF: 1.19, gripR: 1.165, tail: .89, syR: .15, turbo: .55, spool: 1.7, lock: 58, angle: 50, snap: .98, stiff: .9, stats: { speed: 7.4, accel: 7.4, drift: 9.8, handling: 7.0 } }),
  isar: spec({ dim: dim(2.565, .80, .98, .308, .715, .72, .84), mass: 1120, power: 290, drive: 'rwd', engine: 'na', nGears: 5, redline: 8400, idle: 900, top: 240, v1: 68, wf: .52, cg: .45, iz: .95, gripF: 1.18, gripR: 1.15, tail: .89, turbo: 0, spool: 4, lock: 52, angle: 46, snap: 1.10, stiff: 1.0, stats: { speed: 6.2, accel: 6.5, drift: 9.1, handling: 8.7 } }),
  corsa: spec({ dim: dim(2.45, 1.03, .95, .334, .80, .80, .985), mass: 1200, power: 600, drive: 'rwd', engine: 'turbo', nGears: 5, redline: 7900, idle: 1000, top: 334, v1: 98, wf: .42, cg: .38, iz: .90, gripF: 1.27, gripR: 1.24, tail: .84, syR: .125, turbo: .68, spool: 1.2, lock: 44, angle: 38, snap: 1.06, stiff: 1.4, stats: { speed: 9.5, accel: 9.0, drift: 6.3, handling: 8.4 } }),
  hane: spec({ dim: dim(2.265, .82, .885, .288, .70, .71, .835), mass: 920, power: 210, drive: 'rwd', engine: 'na', nGears: 5, redline: 8000, idle: 900, top: 214, v1: 60, wf: .51, cg: .42, iz: .84, gripF: 1.16, gripR: 1.16, tail: .89, turbo: 0, spool: 4, lock: 52, angle: 46, snap: 1.24, stiff: .9, stats: { speed: 4.8, accel: 5.6, drift: 9.2, handling: 9.3 } }),
  bosozoku: spec({ dim: dim(2.272, .94, 1.04, .322, .78, .80, .96), mass: 1230, power: 440, drive: 'rwd', engine: 'turbo', nGears: 5, redline: 7400, idle: 900, top: 284, v1: 80, wf: .39, cg: .43, iz: 1.10, gripF: 1.21, gripR: 1.16, tail: .85, syR: .13, turbo: .5, spool: 1.8, lock: 50, angle: 44, snap: 1.0, stiff: 1.1, stats: { speed: 7.8, accel: 8.0, drift: 8.1, handling: 7.4 } }),
  keitora: spec({ dim: dim(1.90, .68, .82, .272, .65, .65, .74), mass: 740, power: 140, drive: 'rwd', engine: 'turbo', nGears: 5, redline: 8500, idle: 1000, top: 178, v1: 48, wf: .50, cg: .50, iz: 1.05, gripF: 1.05, gripR: 1.12, tail: .91, syR: .16, turbo: .35, spool: 3, lock: 54, angle: 48, snap: 1.22, stiff: .6, stats: { speed: 3.4, accel: 5.0, drift: 9.0, handling: 6.8 } }),
  bavar: spec({ dim: dim(2.731, .79, .96, .326, .765, .78, .90), mass: 1430, power: 430, drive: 'rwd', engine: 'na', nGears: 6, redline: 8200, idle: 850, top: 278, v1: 72, wf: .51, cg: .46, iz: 1.0, gripF: 1.22, gripR: 1.21, tail: .87, turbo: 0, spool: 4, lock: 50, angle: 45, snap: 1.03, stiff: 1.05, stats: { speed: 7.5, accel: 7.3, drift: 8.8, handling: 8.5 } }),
};

const SX = .11, SYF = .125;            // slip ratio / tan(slip angle) at peak grip
const IW = 2.6;                                    // rotating inertia of an axle (kg m2)
const KERB = .14;

export class Vehicle {
  constructor(spec, carMeta, world) {
    this.spec = spec; this.world = world; const d = spec.dim, m = carMeta || {};
    const wb = m.wb || d.wb; this.wb = wb; this.R = m.R || d.R;
    this.trackF = m.trackF || d.trackF; this.trackR = m.trackR || d.trackR; this.halfW = m.halfW || d.halfW;
    this.xF = m.xF || d.xF; this.xR = m.xR || d.xR;                               // bumper positions along +x
    this.cg = wb * (spec.wf - .5); this.a = wb / 2 - this.cg; this.b = wb / 2 + this.cg;
    this.mass = spec.mass; this.Iz = spec.mass * this.a * this.b * 1.12 * spec.iz; this.invI = 1 / this.Iz;
    this.halfL = (this.xF - this.xR) / 2; this.midX = (this.xF + this.xR) / 2; this.bound = Math.hypot(Math.max(this.xF, -this.xR), this.halfW);
    const r = this.cr = .32, hw = this.halfW - r, f = this.xF - r, b = this.xR + r, c = this.midX;   // footprint circles
    this.pts = [f, hw, f, -hw, b, hw, b, -hw, f, 0, b, 0, c, hw, c, -hw, (f + c) / 2, hw, (f + c) / 2, -hw, (b + c) / 2, hw, (b + c) / 2, -hw];
    this.wheels = [0, 1, 2, 3].map(() => ({ x: 0, z: 0, spin: 0, omega: 0, slipRatio: 0, slipAngle: 0, skid: 0, load: 0, comp: 0, surface: 0 }));
    this.wx = [wb / 2, wb / 2, -wb / 2, -wb / 2]; this.wz = [-this.trackF, this.trackF, -this.trackR, this.trackR]; // left is -z
    this.events = []; this.contact = { x: 0, z: 0, nx: 0, nz: 0, k: 0 }; this.loadK = 1; this.smu = world?.mu || [1, .94, 1]; this._n = [0, 0]; this._cap = [0, 0]; this.gh = [0, 0, 0, 0]; this.th = [0, 0, 0, 0]; this.vg = 0;
    this.reset({ x: 0, z: 0, h: 0 });
  }

  reset({ x, z, h = 0 }) {
    this.x = this.safeX = x; this.z = this.safeZ = z; this.h = this.safeH = h; this.y = 0;
    this.vx = this.vz = this.speed = this.yawRate = this.slip = 0; this.steer = this.steerAngle = 0;
    this.gear = 1; this.rpm = this.spec.idle; this.throttle = this.brake = 0; this.nitro = 1; this.nitroOn = false; this.boost = 0;
    this.pitch = this.roll = this.heave = 0; this.vp = this.vr = this.vh = 0;
    this.wF = this.wR = 0; this.ax = this.ay = 0; this.drift = 0; this.pathRate = 0;
    this.kickT = 0; this.dir = 1; this.mR = 0; this.capF = this.mass * G * .5; this.driftT = 0; this.exitT = 0; this._as = TUNE.assist; this.mu = 1; this.shiftT = 0; this.shiftHold = 0; this.revT = 0; this.thrSlow = 0; this.thrPrev = 0; this.hitT = 0; this.bfT = 0; this.hbT = 0; this.hbF = 0; this.sl = 0; this.upPrev = this.dnPrev = false;
    this.contact.k = 0; this.hits = 0; this.hitImpulse = 0; this.events.length = 0;
    for (let i = 0; i < 4; i++) { const w = this.wheels[i]; w.spin = w.omega = w.slipRatio = w.slipAngle = w.skid = w.comp = 0; w.load = this.mass * G / 4; const s = this.world ? this.world.surface(x + Math.cos(h) * this.wx[i] + Math.sin(h) * this.wz[i], z - Math.sin(h) * this.wx[i] + Math.cos(h) * this.wz[i]) : 0; w.surface = s; this.gh[i] = s === 1 ? KERB : 0; }
    this.kerbY = (this.gh[0] + this.gh[1] + this.gh[2] + this.gh[3]) / 4; this.sp = this.sr = 0; this.shake = this.jolt = 0; this.loadK = 1; this.airT = 0; this.vy = 0; this.slope = this.bank = 0; this.sF = this.sR = 0; this._place();
    this.yT = this.yg = this.world?.hgt ? this._sample() : 0; this.slope = Math.atan(this.sF); this.bank = Math.atan(this.sR); this.y = this.yT + this.kerbY; this.pitch = this.slope; this.roll = -this.bank;
    return this;
  }

  /** Terrain under the four wheels: mean height, plus gradients along (sF, + = uphill) and across the car (sR, + = rising to the right). */
  _sample() {
    const w = this.world, W = this.wheels, t = this.th; for (let i = 0; i < 4; i++) t[i] = w.height(W[i].x, W[i].z);
    this.sF = (t[0] + t[1] - t[2] - t[3]) / (2 * this.wb); this.sR = (t[1] + t[3] - t[0] - t[2]) / (2 * (this.trackF + this.trackR)); return (t[0] + t[1] + t[2] + t[3]) / 4;
  }
  /** Vertical motion of the car over the terrain: spring to the ground, never pulled down by it. Sets the load factor for the tyres. */
  _terrain(dt) {
    const yg = this._sample(), vg = (yg - this.yg) / dt; this.yg = yg; this.vg += (clamp(vg, -25, 25) - this.vg) * Math.min(1, dt * 28);
    const f = clamp(1 + (150 * (yg - this.yT) + 13 * (this.vg - this.vy)) / G, 0, 2.6), air = f <= .02;
    if (air) this.airT += dt;
    else { if (this.airT > .1) { const imp = Math.max(0, this.vg - this.vy); this._emit({ type: 'land', impulse: imp, air: this.airT }); this.vh -= Math.min(.9, imp * .22); this.jolt = Math.min(1, .25 + imp * .22); } this.airT = 0; }
    this.vy += (f - 1) * G * dt; this.yT += this.vy * dt; if (this.yT < yg - .075) { this.yT = yg - .075; this.vy = Math.max(this.vy, this.vg); }
    this.loadK += (f - this.loadK) * (air ? 1 : Math.min(1, dt * 45));
    const k = Math.min(1, dt * (air ? 1.2 : 20)); this.slope += (Math.atan(this.sF) - this.slope) * k; this.bank += (Math.atan(this.sR) - this.bank) * k;
  }
  get airborne() { return this.airT > .05; }

  _emit(e) { if (this.events.length < 64) this.events.push(e); }
  /** Forward speed in m/s (negative in reverse). */
  get forward() { return this.vx * Math.cos(this.h) - this.vz * Math.sin(this.h); }

  /** Apply an impulse (N s) at a world point: used by wall and car contacts. */
  applyImpulse(jx, jz, px, pz, spin = 1) {
    const c = Math.cos(this.h), s = Math.sin(this.h), rx = px - (this.x + c * this.cg), rz = pz - (this.z - s * this.cg);
    this.vx += jx / this.mass; this.vz += jz / this.mass;
    this.yawRate += (rz * jx - rx * jz) * this.invI * spin;                               // + about +Y
    this.yawRate = clamp(this.yawRate, -7, 7);
  }

  step(dt, input) {
    if (!(dt > 0)) return this;
    const n = Math.max(1, Math.round(dt * 240)), h = dt / n;
    this.mu = (this.smu[this.wheels[0].surface] + this.smu[this.wheels[2].surface] + this.smu[this.wheels[1].surface] + this.smu[this.wheels[3].surface]) / 4;
    this._controls(dt, input || {});
    if (this.world?.hgt) this._terrain(dt);
    for (let i = 0; i < n; i++) this._dyn(h);
    this._body(dt); this._place();
    if (!Number.isFinite(this.x + this.z + this.h + this.vx + this.vz + this.yawRate + this.wF + this.wR + this.pitch + this.roll + this.heave)) this.reset({ x: this.safeX, z: this.safeZ, h: this.safeH });
    return this;
  }

  // ---------------------------------------------------------------- inputs, gearbox, engine state
  _controls(dt, inp) {
    const S = this.spec, T = TUNE, num = v => Number.isFinite(+v) ? +v : 0;
    let thr = clamp(num(inp.throttle), 0, 1), brk = clamp(num(inp.brake), 0, 1); const st = clamp(num(inp.steer), -1, 1), auto = inp.auto !== false;
    const u = this.forward, spd = Math.hypot(this.vx, this.vz), hb = !!inp.handbrake;

    // steering smoothing: quick to centre and across, a little slower to build up at speed
    const cur = this.steer, away = st * cur >= 0 && Math.abs(st) > Math.abs(cur), Q = inp.analog ? T.pad : T.key, as = this.assist;
    this._as = clamp(typeof as === 'number' ? as : ASSIST[as] ?? T.assist, 0, 1);
    const rate = st * cur < 0 ? Q.cross : away ? lerp(Q.rise, Q.riseFast, sstep(20, 70, spd) * (1 - this.drift)) : Q.back;
    this.steer = cur + clamp(st - cur, -rate * dt, rate * dt);

    // reverse: hold the brake at a standstill (auto), or shift down from first (manual)
    const up = !!inp.shiftUp && !this.upPrev, dn = !!inp.shiftDown && !this.dnPrev; this.upPrev = !!inp.shiftUp; this.dnPrev = !!inp.shiftDown;
    if (auto) {
      if (this.gear > 0) { if (brk > .1 && thr < .1 && u < .6 && spd < 3) { this.revT += dt; if (this.revT > .12) this._shift(-1, 0); } else this.revT = 0; }
      else if (thr > .1 && brk < .1 && u > -1.5) this._shift(1, 0);
      if (this.gear < 0) { const t = thr; thr = brk; brk = t; }
    }
    if (up && this.gear < S.nGears) this._shift(this.gear < 0 ? 1 : this.gear + 1, .13);
    if (dn) {
      if (this.gear > 1) { if (Math.abs(u) < S.gearSpeed[this.gear - 2] * 1.05) this._shift(this.gear - 1, .13); }
      else if (this.gear === 1 && u < 2) this._shift(-1, .1);
    }
    this.hb = hb; this.hbT = hb ? this.hbT + dt : 0; this.hbF = hb ? Math.min(1, this.hbF + dt * 8) : this.hbF * Math.exp(-dt * 2.4);

    // throttle stab while the car is loaded in a corner = clutch kick: the engine's inertia is dumped into the rear wheels
    this.thrSlow += (thr - this.thrSlow) * Math.min(1, dt * 5);
    if (this.kickT > 0) this.kickT -= dt;
    else if (thr - this.thrSlow > .45 && this.gear > 0 && u > 6 && Math.abs(this.ay) > 2.5 * this.mu) { this.kickT = T.kickTime; this.thrSlow = thr; }
    if (thr < .1) this.kickT = 0;

    // automatic gearbox. In a slide it follows road speed so wheelspin does not make it hunt.
    this.shiftT = Math.max(0, this.shiftT - dt); this.shiftHold -= dt; this.bfT -= dt;
    if (auto && this.gear > 0 && this.shiftT <= 0 && this.shiftHold <= 0) {
      const g = this.gear, gs = S.gearSpeed, D = this.drift, wheel = Math.max(u, 0), road = D > .3 ? Math.max(spd * (.75 + .25 * Math.cos(this.slip)), 0) : wheel;
      const upAt = D > .3 ? .93 : lerp(.62, .965, sstep(.1, .9, this.thrSlow));
      if (g < S.nGears && road > gs[g - 1] * upAt) this._shift(g + 1, .13);
      else if (g > 1) { let to = g; const dnAt = D > .3 ? .74 : lerp(.5, .80, sstep(.2, .9, this.thrSlow)); while (to > 1 && road < gs[to - 2] * dnAt) to--; if (to !== g) this._shift(to, .10); }
    }
    if (this.thrPrev > .75 && thr < .3 && this.rpm > S.redline * .68 && this.bfT <= 0) { this._emit({ type: 'backfire' }); this.bfT = .35; }
    this.thrPrev += (thr - this.thrPrev) * Math.min(1, dt * 14);
    this.throttle = thr; this.brake = brk;

    // turbo spool, nitro tank
    const want = S.turbo ? thr * sstep(.22, .55, this.rpm / S.redline) : 0;
    this.boost += (want - this.boost) * Math.min(1, dt * (want > this.boost ? S.spool : 5));
    this.nitroOn = !!inp.nitro && this.nitro > 0 && this.gear > 0 && thr > .1 && (this.nitroOn || this.nitro > .04);
    if (this.nitroOn) this.nitro = Math.max(0, this.nitro - dt * T.nitroBurn);
    else this.nitro = Math.min(1, this.nitro + dt * (T.nitroRegen * (spd > 5 ? 1 : 0) + T.nitroDrift * (spd > 8 ? sstep(12 * D2R, 35 * D2R, Math.abs(this.slip)) : 0)));
    this.hitT -= dt;
  }
  _shift(g, t) {
    if (g === this.gear) return; const up = g > this.gear && this.gear > 0;
    this.gear = g; this.shiftT = t; this.shiftHold = .45; this.revT = 0; this._emit({ type: 'shift', gear: g });
    if (up && this.throttle > .6 && this.rpm > this.spec.redline * .8 && this.bfT <= 0) { this._emit({ type: 'backfire' }); this.bfT = .3; }
  }

  // ---------------------------------------------------------------- tyres + rigid body, one substep
  _dyn(dt) {
    const S = this.spec, T = TUNE, m = this.mass, R = this.R, a = this.a, b = this.b, L = this.wb, ch = Math.cos(this.h), sh = Math.sin(this.h);
    let u = this.vx * ch - this.vz * sh, v = this.vx * sh + this.vz * ch; const r = -this.yawRate;   // local: u forward, v right, r + = turning right
    const hbk = this.hb ? 1 : 0, spd = Math.hypot(u, v), au = Math.abs(u), W = this.wheels, s = this.steer, thr = this.throttle, rev = this.gear < 0;
    const beta = spd > .5 ? Math.atan2(v, u) : 0, q = -beta;                                         // q + = right-hand drift
    const muG = S.gripF * G;

    // --- how much of a slide this is, 0..1. Only blends the hands in; the tyres never change character on it.
    const as = this._as, ar = Math.atan2(v - b * r, Math.max(au, 1)), moving = sstep(2.5, 6, spd), fwd = u > -1 ? 1 : 0;
    const dT = fwd * moving * sstep(6 * D2R, 13 * D2R, Math.max(Math.abs(ar), Math.abs(q) * .9));
    this.drift += (dT - this.drift) * Math.min(1, dt * (dT > this.drift ? 14 : 4)); const D = this.drift, aq = Math.abs(q);
    if (aq > 5 * D2R) this.dir = Math.sign(q); else if (Math.abs(r) > .35) this.dir = Math.sign(r);

    // --- front wheel angle
    const lock = S.lock * D2R, mu = this.mu, gripLock = Math.min(lock * .68, Math.atan(L * muG * mu / Math.max(u * u, 1)) + SYF * 1.02);
    const bf = u > 1 ? Math.atan2(v + a * r, u) : 0, small = u > 3 && !rev ? bf * .35 * (1 - Math.abs(s)) * moving : 0;
    // sl: past the angle of any normal cornering. It lingers about a second, so a slide that nearly closed can still be caught and re-opened
    const sl0 = sstep(8 * D2R, 13 * D2R, Math.max(Math.abs(ar), aq)) * fwd; this.sl += (sl0 - this.sl) * Math.min(1, dt * (sl0 > this.sl ? 14 : 1.1)); const sl = this.sl, dGrip = s * gripLock + small; let dDrift = dGrip, extra = 0;
    if (D > .001 && !rev) {
      const rel = s * this.dir, qm = (S.angle + 10) * D2R * (.74 + .26 * thr) * (1 - .2 * sstep(38, 65, spd)) + (hbk ? .25 + clamp(this.hbT - .8, 0, 1) * 2 : 0);
      const rate = lerp(T.rateOut, T.rateIn, sstep(-.6, .6, aq * Math.sign(rel))) * S.snap;          // no kink as the car swings through straight
      let qd = rel * rate * (rel > 0 ? Math.max(-1, 1 - (aq / qm) ** 3) : .35 + .65 * Math.abs(rel));                 // small corrections stay small
      if (hbk && rel > 0) qd = Math.max(qd, rel * (1.4 + 1.6 * clamp(this.hbT - .7, 0, 1)));          // the handbrake always turns it further, all the way round if held
      qd -= (aq + .14 * sstep(0, .12, aq)) * (1 - Math.abs(rel)) * lerp(T.decayOff, T.decayOn, Math.pow(thr, .75)) + Math.max(0, aq - qm) * 2.5;
      const push = clamp(s * Math.sign(r) * 1.5, 0, 1), dr = this.pathRate + this.dir * qd - r, kd = T.handsD * (push && dr * r < 0 ? lerp(1, lerp(.3, 1, sstep(.12, .6, aq)), push) : 1);     // steering with the swing lets momentum carry it through centre, letting go catches it
      const need = (this.Iz * kd * dr - this.mR * lerp(.5, T.handsFeel, as)) / (a * this.capF), lim = dr * r < 0 ? lerp(1, .45, as * push) : 1, n = clamp(need, -lim, lim);
      const save = as > .3 ? sstep(.62, .95, aq / qm) : 0, hands = bf + Math.atan(SYF * (1 - Math.sqrt(1 - Math.abs(n))) * Math.sign(n)), raw = bf * .72 + s * lock * .5;
      { const lk = lock + 5 * D2R * as; dDrift = clamp(lerp(raw, hands, Math.max(sstep(0, .8, as), save)), -lk, lk); }
      extra = clamp(need - Math.sin(clamp(dDrift - bf, -SYF, SYF) / SYF * 1.57), -1.4, 1.4) * a * this.capF * T.handsExtra * Math.max(as, save) * sl * Math.max(D, .3) * (1 - sstep(1.25, 1.7, aq)) * (hbk ? lerp(.5, 1, clamp(this.hbT - .7, 0, 1)) : 1);
    }
    const want = lerp(dGrip, dDrift, Math.min(1, D * 1.2));
    this.steerAngle += mag(want - this.steerAngle, T.wheelRate * dt);
    const del = this.steerAngle, cd = Math.cos(del), sd = Math.sin(del);

    // --- loads
    const df = .5 * u * u * m * .00042 * (S.stiff > 1.2 ? 1.6 : 1), FzT = (m * G + df) * this.loadK, hx = S.cg / L, lt = clamp(this.ax * hx / G * (this.ax > 0 ? T.transferOn : T.transferOff), -.32, .32), side = this.ay / G * S.cg;
    const wfS = S.wf - lt, lf = clamp(side / (2 * this.trackF) * 1.05, -.42, .42), lr = clamp(side / (2 * this.trackR) * .9, -.42, .42);
    // turning right (ay>0) loads the left wheels
    const NF = FzT * wfS, NR = FzT * (1 - wfS); W[0].load = NF * (.5 + lf); W[1].load = NF * (.5 - lf); W[2].load = NR * (.5 + lr); W[3].load = NR * (.5 - lr);

    // --- engine
    const g = this.gear, rl = S.redline, ratio = rev ? S.gears[0] * .95 : S.gears[g - 1];
    const wd = S.drive === 'awd' ? S.rearBias * this.wR + (1 - S.rearBias) * this.wF : this.wR;
    let gearRpm = Math.abs(wd) * ratio * 30 / Math.PI; const clutch = S.idle + thr * (rl * .52 - S.idle);
    const tgt = this.shiftT > 0 ? Math.min(gearRpm, rl) : Math.max(gearRpm, clutch * (g <= 1 || this.kickT > 0 ? 1 : .7), S.idle);
    this.rpm += (Math.min(tgt, rl) - this.rpm) * Math.min(1, dt * (this.shiftT > 0 ? 16 : 28));
    let Te = 0;
    if (this.shiftT <= 0) {
      const lim = gearRpm > rl ? Math.max(0, 1 - (gearRpm - rl) / (rl * .025)) : 1;
      Te = S.peakTorque * curve(S.curve, this.rpm / rl) * (1 - S.turbo * .55 * (1 - this.boost)) * thr * lim;
      if (this.kickT > 0) Te *= 1 + (T.kickTorque - 1) * sstep(0, .2, this.kickT);
      if (this.nitroOn) Te *= 1.25;
      if (thr < .05 && gearRpm > S.idle * 1.3) Te = -S.peakTorque * .15 * gearRpm / rl;               // engine braking
    }
    // launch control: without steering or a slide, keep wheelspin near the useful range
    const srR = (Math.abs(this.wR) * R - au) / Math.max(au, 4);
    const tc = 1 - .8 * clamp((srR - .17) / .22, 0, 1) * (1 - sstep(.1, .5, D)) * (1 - sstep(.25, .75, Math.abs(s))) * (this.brake > .3 ? 0 : 1);
    let Td = Te * ratio * .93 * (rev ? -1 : 1) * tc; const TR = S.drive === 'awd' ? Td * lerp(S.rearBias, .94, D) : Td, TF = Td - TR;
    const refl = .055 * ratio * ratio;                                                               // engine inertia seen at the axle

    // --- tyres
    const muF = S.gripF, muR = S.gripR * lerp(T.plant, T.plantFast, sstep(18, 55, spd)) * (1 + .03 * as) * (1 - T.hbFade * this.hbF) * (1 - T.keepLoose * as * sl * Math.max(0, s * this.dir));   // steering into the slide keeps the rear working
    let Fx = 0, Fy = 0, Mz = 0;
    for (let ax = 0; ax < 2; ax++) {
      const front = ax === 0, i0 = ax * 2, lx = front ? a : -b, tr = front ? this.trackF : this.trackR, cs = front ? cd : 1, sn = front ? sd : 0, sy0 = front ? SYF : S.syR;
      const wL = (v + r * lx) * sn + u * cs, vv = (v + r * lx) * cs - u * sn;                         // axle centre velocity in wheel frame
      const den = Math.max(Math.abs(wL), 3), sy = -vv / den, w0 = front ? this.wF : this.wR, sx = (w0 * R - wL) / den;
      const rho = Math.hypot(sx / SX, sy / sy0), tail = front ? .93 : S.tail - .05;
      const k = rho < 1 ? 2 - rho : (tail + (1 - tail) / (1 + (rho - 1) * .7)) / rho;                // force / (normalised slip * load)
      let N0 = 0; const mu = front ? muF : muR, Fz0 = m * G * (front ? S.wf : 1 - S.wf) / 2; const cap = this._cap;
      for (let j = 0; j < 2; j++) { const w = W[i0 + j], ls = 1 - .10 * (w.load / Fz0 - 1), c = Math.max(1, mu * w.load * ls * this.smu[w.surface]); cap[j] = c; N0 += c; }
      // implicit wheel speed
      const K = k * N0 / SX, drv = front ? TF : TR, I = IW + ((front ? TF : TR) !== 0 || !front ? refl * (front ? .3 : 1) : 0);
      const kd = dt * R * K / den; let w1 = (w0 * I + dt * drv + kd * wL) / (I + kd * R);
      const slipDir = Math.sign(wL) || 1;
      if (this.brake > 0) {
        const share = front ? 1 : 1 - .9 * thr * (rev ? 0 : 1), Tb = this.brake * share * N0 * R * 1.15, w2 = w1 - clamp(w1, -dt * Tb / (I + kd * R), dt * Tb / (I + kd * R));
        const fl = au > 3 ? wL / R * (front ? .885 : .915) : 0; w1 = slipDir > 0 ? Math.max(w2, Math.min(w1, fl)) : Math.min(w2, Math.max(w1, fl)); // ABS
      }
      if (hbk && !front) w1 *= Math.max(0, 1 - dt * 45);
      if (thr < .02 && this.brake < .02 && spd < .5) w1 *= 1 - dt * 5;
      if (front) this.wF = w1; else this.wR = w1;
      const sx1 = (w1 * R - wL) / den; let fx = K * sx1, fy = k * N0 * sy / sy0; const fm = Math.hypot(fx, fy); if (fm > N0) { fx *= N0 / fm; fy *= N0 / fm; }
      // left/right split only matters for yaw and visuals
      const dl = (cap[0] - cap[1]) / (N0 || 1); Fx += fx * cs - fy * sn; Fy += fx * sn + fy * cs; { const M = lx * (fx * sn + fy * cs) + fx * cs * dl * tr * .35; Mz += M; if (front) this.capF = N0; else this.mR = M; }
      const slide = Math.hypot(w1 * R - wL, vv), over = clamp((Math.hypot(sx1 / SX, sy / sy0) - 1.15) / 1.6, 0, 1) * clamp((slide - .6) / 3.5, 0, 1);
      for (let j = 0; j < 2; j++) {
        const w = W[i0 + j], off = (j ? 1 : -1) * tr * r; w.omega = w1 - (this.hb && !front ? 0 : off / R); w.slipRatio = sx1; w.slipAngle = Math.atan2(vv, den);
        w.skid += (over * clamp(w.load / Fz0 * .6 + .4, 0, 1) - w.skid) * Math.min(1, dt * 22); w.spin += w.omega * dt;
      }
    }

    // --- resistances
    Fx -= (S.dragK * spd) * u; Fy -= (S.dragK * spd) * v; const rr = .012 * m * G * (W[2].surface === 1 ? 2 : 1); if (spd > .05) { const k = rr * Math.min(1, spd) / spd; Fx -= u * k; Fy -= v * k; }
    if (this.nitroOn) { Fx += m * T.nitroAccel * (1 - sstep(.8, 1.12, spd / (S.top / 3.6))); }

    // --- aids. Everything below is what makes it a drift game.
    let rDot = (Mz + extra) * this.invI; const air = this.loadK < .05;
    if (spd > 2 && !rev && u > -2 && !air) {
      const tx = u / spd, ty = v / spd, D1 = D * moving; let ft = Fx * tx + Fy * ty, fn = -Fx * ty + Fy * tx;   // along / right of travel
      if (ft < 0 && thr > 0 && this.brake < .1 && !hbk) ft *= 1 - (T.scrubKeep + .2 * sstep(28, 45, spd)) * as * D1 * thr * (1 - .7 * sstep(.6, 1.0, aq));   // big angles cost speed
      fn *= 1 - T.throttleLine * as * D1 * (thr - .6) * (this.brake > .1 ? 0 : 1);
      fn += D1 * m * T.lineAssist * as * mu * s * sstep(5, 14, spd) * (1 - .4 * sstep(45, 75, spd));
      if (this.exitT > 0 && thr > .5) ft += m * T.exitBoost * as * mu * sstep(0, .3, this.exitT);
      Fx = ft * tx - fn * ty; Fy = ft * ty + fn * tx;
      this.pathRate += (fn / m / spd - this.pathRate) * Math.min(1, dt * 14);
      // gripping: lean on the bicycle-model yaw rate, less so while the driver unsettles the car
      const lim = muG * mu / Math.max(spd, 4), rGrip = clamp(u * Math.tan(clamp(del, -gripLock, gripLock)) / (L * (1 + u * u * .0012)), -lim, lim);
      rDot += (1 - D1) * lerp(.4, 1, as) * (1 - .8 * Math.max(hbk, this.kickT > 0 ? 1 : 0, this.brake * .8 * Math.abs(s))) * T.gripDamp * sstep(5, 20, spd) * (1 + sstep(25, 55, spd)) * (rGrip - r);
      // exit launch: earned by a real drift, paid out as the slip closes under power
      if (D > .6 && aq > .22) this.driftT = Math.min(1.5, this.driftT + dt);
      else if (this.driftT > 0 && aq < .14) { if (this.driftT > .7) this.exitT = .25 + .4 * this.driftT; this.driftT = 0; }
      this.exitT -= dt;
    } else this.pathRate *= .95;
    // a car that spins calms down by itself
    if (spd < 6) rDot -= r * 1.2;

    let AX = Fx / m, AY = Fy / m; const lag = Math.min(1, dt * 13); this.latG = AY / G; this.longG = AX / G;
    this.ax += (AX - this.ax) * lag; this.ay += (AY - this.ay) * lag;
    if (this.sF || this.sR) { const k = this.airT > 0 || (spd < .25 && thr < .02) ? 0 : G; AX -= k * this.sF; AY -= k * this.sR; }
    this.vx += (AX * ch + AY * sh) * dt; this.vz += (-AX * sh + AY * ch) * dt; this.yawRate = clamp(this.yawRate - rDot * dt, -7, 7);
    if (spd < .25 && thr < .02) { this.vx *= .9; this.vz *= .9; this.yawRate *= .9; }
    this._move(dt);
    this.speed = Math.hypot(this.vx, this.vz);
    const c2 = Math.cos(this.h), s2 = Math.sin(this.h); this.slip = this.speed > .8 ? Math.atan2(this.vx * s2 + this.vz * c2, this.vx * c2 - this.vz * s2) : 0;
  }

  // ---------------------------------------------------------------- motion with continuous wall contact
  _advance(dt) {
    const c = this.cg, cx = this.x + Math.cos(this.h) * c + this.vx * dt, cz = this.z - Math.sin(this.h) * c + this.vz * dt;
    this.h = wrap(this.h + this.yawRate * dt); this.x = cx - Math.cos(this.h) * c; this.z = cz + Math.sin(this.h) * c;
  }
  _move(dt) {
    const w = this.world; this.contact.k *= .9;
    if (!w) return this._advance(dt);
    const travel = Math.hypot(this.vx, this.vz) * dt;
    if (w.dist(this.x, this.z) > this.bound + travel + .1) { this._advance(dt); this.safeX = this.x; this.safeZ = this.z; this.safeH = this.h; return; }
    const n = Math.min(12, Math.max(1, Math.ceil((travel + Math.abs(this.yawRate) * this.bound * dt) / .16)));
    for (let i = 0; i < n; i++) { this._advance(dt / n); this._walls(); }
    const d = w.dist(this.x, this.z);
    if (d > this.halfW + .05) { this.safeX = this.x; this.safeZ = this.z; this.safeH = this.h; }
    else if (d < -.3) { this.x = this.safeX; this.z = this.safeZ; this.h = this.safeH; this.vx *= .2; this.vz *= .2; this.yawRate = 0; } // cannot happen unless placed in a wall
  }
  _walls() {
    const w = this.world, P = this.pts, cr = this.cr, nv = this._n;
    for (let it = 0; it < 2; it++) {
      let best = 0, bx = 0, bz = 0; const c = Math.cos(this.h), s = Math.sin(this.h);
      for (let i = 0; i < P.length; i += 2) {
        const px = this.x + c * P[i] + s * P[i + 1], pz = this.z - s * P[i] + c * P[i + 1], pen = cr - w.dist(px, pz);
        if (pen > best) { best = pen; bx = px; bz = pz; }
      }
      if (best <= 0) return;
      w.normal(bx, bz, nv); const nx = nv[0], nz = nv[1], px = bx - nx * cr, pz = bz - nz * cr;
      this.x += nx * best; this.z += nz * best;
      this._contact(px, pz, nx, nz, 0, 0, 0, TUNE.restitution, TUNE.wallFriction);
    }
  }
  /** Resolve velocity against something immovable, or moving at (ovx,ovz) with inverse mass oim. (nx,nz) points at this car. */
  _contact(px, pz, nx, nz, ovx, ovz, oim, e, mu) {
    const c = Math.cos(this.h), s = Math.sin(this.h), rx = px - (this.x + c * this.cg), rz = pz - (this.z - s * this.cg), w = this.yawRate;
    const pvx = this.vx + w * rz - ovx, pvz = this.vz - w * rx - ovz, vn = pvx * nx + pvz * nz, im = 1 / this.mass;
    const C = this.contact; C.x = px; C.z = pz; C.nx = nx; C.nz = nz;
    const tx = -nz, tz = nx, vt = pvx * tx + pvz * tz; if (vn < .3) C.k = Math.max(C.k, clamp(Math.abs(vt) / 15, 0, 1));
    if (vn >= 0) return 0;
    const sp = 1 - TUNE.wallCalm * this._as, iI = this.invI * sp;                                  // a tap should not end the drift: damp the twist
    const rn = rz * nx - rx * nz, rt = rz * tx - rx * tz, j = -(1 + (vn < -1 ? e : 0)) * vn / (im + oim + rn * rn * iI);
    const jt = clamp(-vt / (im + oim + rt * rt * iI), -mu * j, mu * j);
    this.applyImpulse(nx * j + tx * jt, nz * j + tz * jt, px, pz, sp);
    this._bump(j * im, px, pz, rx * c - rz * s); return j;
  }
  /** Report a velocity change of dv m/s at a point: 'hit' event plus a jolt in the suspension. */
  _bump(dv, px, pz, lx = 0) { if (dv > .9) { this.hits++; this.hitImpulse = dv; }
    if (dv > .9 && this.hitT <= 0) { this._emit({ type: 'hit', impulse: dv, x: px, z: pz }); this.hitT = .14; this.vp += clamp(dv * .02, 0, .3) * -Math.sign(lx); this.vh += clamp(dv * .02, 0, .25); this.jolt = Math.max(this.jolt, Math.min(1, dv * .1)); }
  }

  // ---------------------------------------------------------------- suspension visuals
  _place() {
    const c = Math.cos(this.h), s = Math.sin(this.h), W = this.wheels;
    for (let i = 0; i < 4; i++) { const w = W[i]; w.x = this.x + c * this.wx[i] + s * this.wz[i]; w.z = this.z - s * this.wx[i] + c * this.wz[i]; }
  }
  _body(dt) {
    const S = this.spec, W = this.wheels, gh = this.gh, w = this.world; let mean = 0, pg = 0, rg = 0;
    this._place();
    for (let i = 0; i < 4; i++) {
      const sf = w ? w.surface(W[i].x, W[i].z) : 0, was = W[i].surface;
      if (sf !== was && (sf === 1) !== (was === 1)) {
        const k = Math.min(1, this.speed / 25); if (this.speed > 1.5) { this._emit({ type: 'curb' }); this.vh += (sf === 1 ? .5 : -.25) * k; this.jolt = Math.max(this.jolt, .55 * k); this.vp += (i < 2 ? 1 : -1) * (sf === 1 ? .42 : -.2) * k; this.vr += (i & 1 ? -1 : 1) * (sf === 1 ? .5 : -.25) * k; }
      }
      W[i].surface = sf; gh[i] += ((sf === 1 ? KERB : 0) - gh[i]) * Math.min(1, dt * (12 + this.speed * 3));
      mean += gh[i] / 4; pg += (i < 2 ? .5 : -.5) * gh[i] / this.wb; rg += (i & 1 ? -.5 : .5) * gh[i] / (this.trackF + this.trackR);
    }
    this.kerbY += (mean - this.kerbY) * Math.min(1, dt * 14); this.y = this.yT + this.kerbY;
    // damped springs: squat/dive, roll, bounce. Low-frequency road texture keeps it alive at speed.
    const kp = 95 * S.stiff, kr = 85 * S.stiff, z = .42, soft = 1 / Math.sqrt(S.stiff), t = this.wheels[0].spin, buzz = Math.min(1, this.speed / 50);
    const pT = clamp(this.ax * .0052 * soft, -.075, .075) + pg, rT = clamp(-this.ay * .0074 * soft, -.10, .10) + rg;
    this.vp += (kp * (pT - this.sp) - 2 * z * Math.sqrt(kp) * this.vp) * dt; this.sp = clamp(this.sp + this.vp * dt, -.14, .14);
    this.vr += (kr * (rT - this.sr) - 2 * z * Math.sqrt(kr) * this.vr) * dt; this.sr = clamp(this.sr + this.vr * dt, -.17, .17);
    this.pitch = this.sp + this.slope; this.roll = this.sr - this.bank;
    const kh = 130 * S.stiff, hT = -.012 * Math.min(1, this.speed / 70) + Math.sin(t * .13) * Math.sin(t * .071 + 1) * .004 * buzz;
    this.vh += (kh * (hT - this.heave) - 2 * .36 * Math.sqrt(kh) * this.vh) * dt; this.heave = clamp(this.heave + this.vh * dt, -.07, .10);
    for (let i = 0; i < 4; i++) W[i].comp = clamp(gh[i] + (this.world?.hgt ? this.th[i] : 0) - (this.y + this.heave + this.wx[i] * this.pitch - this.wz[i] * this.roll), -.12, .12);
    // camera texture: tyre scrub, kerbs, speed, landings
    let sk = 0, rough = 0; for (let i = 0; i < 4; i++) { sk = Math.max(sk, W[i].skid); if (W[i].surface === 1) rough += .1; } const k = Math.min(1, this.speed / 70); this.jolt *= Math.exp(-dt * 5);
    const sh = this.airT > .05 ? .02 : clamp(.10 * k + .22 * k * k + .30 * sk * Math.min(1, this.speed / 18) + rough * Math.min(1, this.speed / 12), 0, 1); this.shake += (Math.max(sh, this.jolt) - this.shake) * Math.min(1, dt * 14);
  }
}
