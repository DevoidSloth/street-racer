/* Engine and tyre voices. Plain script text, appended to dsp.js (see there). */
class EngineProc extends AudioWorkletProcessor {
  static get parameterDescriptors() {
    return ['rpm', 'redline', 'throttle', 'load', 'boost', 'doppler'].map(name => ({
      name, automationRate: 'k-rate', defaultValue: { rpm: 900, redline: 8000, doppler: 1 }[name] ?? 0, minValue: 0, maxValue: 20000 }));
  }
  constructor(o) {
    super();
    const p = this.p = o.processorOptions.profile; this.r = new Rng(o.processorOptions.seed || 77);
    this.fires = p.fires.map((v, i) => i & 1 || i === 0 ? v : v + this.r.n() * .0045 * (1 + p.uneven * 4)); // manifold runners are never equal length
    this.nf = p.fires.length / 2; this.k = 0; this.ph = 0; this.bk = null; this.cutS = 1; this.live = 0; this.subL = this.subL2 = 0; this.bLo = new BP(p.formants[0][0], .8); this.bHi = new BP(3000, .7); this.shp = 0; this.shH = 0; this.muf = [0, 0]; this.view = 0; this.dkd = 0; this.wp = 0; this.f2 = p.formants.map(a => new BP(a[0], a[1])); this.cracks = []; this.crk = 0;
    this.s1 = [0, 0]; this.s2 = [0, 0];
    this.pipe = [new Pipe(p.pipe[0], p.refl, p.damp), new Pipe(p.pipe[1], p.refl, p.damp)];
    this.tail = new Pipe(p.tail, -.42, .35);
    this.f = p.formants.map(a => new BP(a[0], a[1])); this.fg = p.formants.map(a => a[2]);
    this.inBP = new BP(p.intake[0], 1.6); this.inBP2 = new BP(p.intake[0] * 2.3, 2.5); this.inEnv = 0;
    this.tBP = new BP(6000, 5); this.bBP = new BP(1900, 1.3);
    this.rpm = 900; this.thr = 0; this.load = 0; this.boost = 0;
    this.lp = this.lp2 = this.hp = this.hpx = 0; this.dcx = this.dcy = 0; this.pop = 0; this.popN = 0; this.popL = 0;
    this.wph = 0; this.gph = 0; this.bov = 0; this.bovPh = 0; this.bovAmt = 0; this.cut = 0; this.cylVar = Array.from({ length: this.nf }, () => 1 + this.r.n() * p.uneven * 2.2);
    this.lop = 0; this.fade = 0; this.th = 0; this.thPh = 0; this.thA = 0; this.sc = 0; this.scPh = 0; this.dead = false; this.prevThr = 0; this.peakBoost = 0; this.dl = new Float32Array(1024); this.di = 0;
    this.port.onmessage = e => { const m = e.data; if (m.cut) { this.cut = m.cut * SR; this.th = 1; this.thPh = 0; this.thA = m.thump ?? (.5 + .5 * this.load); } if (m.pop) this.firePop(m.pop); if (m.stop) this.dead = true; };
  }
  firePop(a) { const F = ND_FX.s?.pop; if (F && this.cracks && this.cracks.length < 5) { const s = F[Math.floor(this.r.u() * F.length) % F.length]; this.cracks.push({ p: s[0], e: s[0] + s[1] - 2, a: a * 1.1, r: .7 + .5 * this.r.u() }); } this.pop += a; this.popN = Math.max(this.popN, a); }
  process(_, outs, P) {
    const L = outs[0][0], R = outs[0][1] || L, n = L.length, p = this.p, r = this.r;
    const tRpm = Math.max(300, P.rpm[0] * P.doppler[0]), red = P.redline[0], tThr = P.throttle[0], tLoad = P.load[0], tB = P.boost[0];
    const rn = clamp(this.rpm / red, 0, 1.1), idle = clamp(1 - (this.rpm - 700) / 1600, 0, 1);
    // block-rate retuning
    this.inBP.set(p.intake[0] * (.55 + .9 * rn), 1.8); this.inBP2.set(p.intake[0] * (1.4 + 2.2 * rn), 2.2);
    this.tBP.set(2600 + 8200 * this.boost, 7);
    const cps0 = this.rpm / 120, perMs = 1000 / cps0;
    const tau = clamp(perMs * p.width * (1 - .35 * rn), .16, 5.5) * SR / 1000, d1 = Math.exp(-1 / tau), atk = 1 - Math.exp(-1 / (tau * p.attack));
    const rateNorm = Math.sqrt(26 / Math.max(6, cps0 * this.nf)) * .8 + .22;
    const pressure = .34 + .66 * this.load, open = clamp(.25 + .75 * this.thr, 0, 1);
    const cutHz = lerp(p.lp[0], p.lp[1], clamp(open * .62 + rn * .45, 0, 1)), kl = 1 - Math.exp(-TAU * cutHz / SR);
    const drive = p.drive * (.9 + 1.5 * this.load + 1.5 * rn), inv = 1 / Math.tanh(Math.min(3, .6 + drive * .55));
    const smth = 1 - Math.exp(-1 / (SR * .018)), smthF = 1 - Math.exp(-1 / (SR * .008));
    const popDec = Math.exp(-1 / (SR * .0032)), popNDec = Math.exp(-1 / (SR * .030));
    const nfm = this.f.length;
    // a real recording for this engine, once it has arrived; until then (or without one) the pipe model above plays alone
    if (p.bank && !this.bk && ND_BANKS[p.bank]) { const b = ND_BANKS[p.bank], bk = { on: new CycleReader(b.x, b.on, r), off: new CycleReader(b.x, b.off, r), lo: b.lo }; if (p.twin) { bk.on2 = new CycleReader(b.x, b.on, r); bk.off2 = new CycleReader(b.x, b.off, r); } this.bk = bk; }
    const bk = this.bk, fill = bk ? sstep(bk.lo * .5, bk.lo * .82, this.rpm * (p.tune || 1)) : 0, tune = p.tune || 1, ld0 = clamp(this.load * 1.15, 0, 1), onG = Math.sqrt(ld0), offG = Math.sqrt(1 - ld0) * lerp(.62, .5, rn), lvl = (.42 + .5 * rn + .16 * rn * rn) * (1 - .25 * idle), warm = p.warm ?? .5;
    const kSub = 1 - Math.exp(-TAU * 150 / SR), kTone = 1 - Math.exp(-TAU * lerp(p.tone?.[0] ?? 2600, p.tone?.[1] ?? 13000, clamp(.35 * this.thr + .3 * this.load + .5 * rn, 0, 1)) / SR), dr = (p.sat ?? .7) * (.7 + .9 * this.load);
    for (let i = 0; i < n; i++) {
      this.rpm += (tRpm - this.rpm) * smth; const cut = this.cut > 0 ? (this.cut--, 0) : 1; const cut1 = this.cutS += (cut * .86 + .14 - this.cutS) * .012;
      this.thr += (tThr * cut - this.thr) * smthF; this.load += (Math.max(tLoad, .0) * cut - this.load) * smthF; this.boost += (tB - this.boost) * smthF * .35;
      // idle hunting / cam lope
      this.lop += (r.n() - this.lop) * .0004;
      const dph = this.rpm / 120 / SR * (1 + this.lop * p.lope * idle * 6);
      this.ph += dph;
      let bank = 0;
      while (this.k < this.nf && this.ph >= this.fires[this.k * 2]) {
        bank = this.fires[this.k * 2 + 1];
        const frac = clamp((this.ph - this.fires[this.k * 2]) / dph, 0, 1);
        let a = pressure * this.cylVar[this.k] * (1 + r.n() * (p.rough + .30 * idle * p.lope)) * rateNorm;
        // limiter: spark cut on alternating cylinders
        if (this.rpm > red * .985 && (this.k & 1)) { a *= .1; if (r.n() > .55) this.firePop(.55); }
        // overrun: unburnt charge lights in the pipe
        if (this.thr < .1 && rn > .38) { this.sc += (r.u() - this.sc) * .12; if (r.u() < p.crackle * 1.1 * (rn - .28) * (this.sc > .52 ? 1 : .15)) this.firePop(.35 + .65 * r.u() ** 2); } else this.sc *= .98; // in bursts, not a steady tick
        this.s1[bank] += a * Math.pow(d1, frac); this.inEnv = 1; this.k++;
      }
      if (this.ph >= 1) { this.ph -= 1; this.k = 0; }
      const w = r.n();
      let x = 0, diff = 0;
      for (let b = 0; b < p.banks; b++) {
        this.s1[b] *= d1; this.s2[b] += (this.s1[b] - this.s2[b]) * atk;
        const y = this.pipe[b].p(this.s2[b] * (1 + w * p.breath) - this.s1[b] * .18);
        x += y; diff += b ? -y : y;
      }
      if (this.pop > 1e-4) { this.pop *= popDec; this.popN *= popNDec; this.popL += (w * this.popN - this.popL) * .28; x += this.pop * 1.5 + this.popL * 2.0; }
      x = this.tail.p(x);
      // remove DC before shaping so the saturation stays musical
      const h = x - this.dcx + .9965 * this.dcy; this.dcx = x; this.dcy = h + 1e-20;
      let y = h * p.dry; for (let j = 0; j < nfm; j++) y += this.f[j].p(h) * this.fg[j];
      y = Math.tanh(y * drive + .12) - .1194; y *= inv;
      this.lp += (y - this.lp) * kl; this.lp2 += (this.lp - this.lp2) * kl; let e = lerp(this.lp2, this.lp, .35);
      e *= .66 + .34 * this.load + .10 * rn - .12 * idle;
      if (bk) {
        if (this.live < 1) this.live = Math.min(1, this.live + 1 / (SR * .12));
        const rr = Math.max(300, this.rpm * tune * (1 + this.lop * .5)), dc = rr / 120 / SR; let q = 0;
        let d1 = dc;
        // unequal headers: two of the pulses arrive late each turn, heard as the off-beat burble
        if (p.warp) { this.wp = (this.wp + dc) % 1; d1 = dc * (1 + p.warp * Math.cos(2 * TAU * this.wp) + p.warp * .35 * Math.cos(TAU * this.wp)); }
        if (onG > .02) q += bk.on.next(d1, rr) * onG; if (offG > .02) q += bk.off.next(d1, rr) * offG;
        if (p.twin) { // the other bank of cylinders: the same engine again, a fraction of a turn later
          if (!this.tw) { this.tw = 1; this.twd = p.twin; } let q2 = 0; const d2 = this.twd > 0 ? 0 : dc; if (this.twd > 0) this.twd -= dc; if (d2) { if (onG > .02) q2 += bk.on2.next(d2, rr) * onG; if (offG > .02) q2 += bk.off2.next(d2, rr) * offG; } this.q2 = q2; q = (q + q2) * .74; }
        if (p.color) { let c = 0; for (let j = 0; j < nfm; j++) c += this.f2[j].p(q) * this.fg[j]; q = q * (1 - p.color * .45) + c * p.color; }
        this.subL += (this.lp2 - this.subL) * kSub; this.subL2 += (this.subL - this.subL2) * kSub;
        if (this.cracks.length) for (let j = this.cracks.length - 1; j >= 0; j--) { const c = this.cracks[j], x0 = c.p | 0; if (x0 >= c.e) { this.cracks.splice(j, 1); continue; } this.crk += ND_FX.x[x0] * c.a; c.p += c.r; }
        q = q * 4.6 * lvl * cut1 + this.pop * .35 + this.popL * .35 + this.crk; this.crk = 0; this.shp += (q - this.shp) * kTone; q = Math.tanh(this.shp * dr) / dr;
        const real = q * .62 + this.subL2 * warm * (.5 + .5 * this.load); const lv = this.live * fill; e = e * (1 - lv) * lerp(1, .42, this.live) + real * lv;
      }
      // intake: pulsed turbulence through the airbox/trumpets, opens with throttle
      this.inEnv *= 1 - dph * this.nf * 2.2;
      const wi = w * (.35 + .65 * this.inEnv) * this.thr * (.25 + rn);
      e += (this.inBP.p(wi + h * .10 * this.thr) * 1.5 + this.inBP2.p(wi) * .9 * (bk ? .5 : 1)) * p.intake[1] * (bk ? .34 : 1);
      // valvetrain and straight-cut whine, barely there
      this.gph += this.rpm / 60 * p.whine[0] / SR; if (this.gph > 1) this.gph -= Math.floor(this.gph);
      e += Math.sin(TAU * this.gph) * p.whine[1] * (.2 + this.load) * rn;
      if (p.turbo > 0) {
        const bo = this.boost; this.wph += (2300 + 7600 * bo + 60 * this.lop) / SR; if (this.wph > 1) this.wph -= 1;
        e += (Math.sin(TAU * this.wph) * .005 + this.tBP.p(w) * .10) * bo * bo * p.turbo;
        this.peakBoost = Math.max(bo, this.peakBoost * .99997);
        if (tThr < .25 && this.prevThr > .5 && this.peakBoost > .3) { this.bov = 1; this.bovAmt = this.peakBoost; this.bovPh = 0; this.peakBoost = 0; }
        if (tThr > .6 || tThr < .25) this.prevThr = tThr;
        if (this.bov > .003) {
          // compressor surge: each reversal is a short chuff, slowing as the wheel spins down
          this.bov *= 1 - 1 / (SR * .20); this.bovPh += lerp(13, 34, this.bov) / SR; const f = this.bovPh % 1;
          const chuff = p.flutter ? Math.min(1, f * 14) * Math.exp(-f * 4.2) : 1;
          e += this.bBP.p(w) * chuff * this.bov * this.bovAmt * p.turbo * 1.7; if ((i & 63) === 0) this.bBP.set(1100 + 1900 * this.bov, 1.6);
        }
      }
      if (this.th > .001) { // driveline takes up the slack: a low knock through the seat
        this.th *= 1 - 1 / (SR * .055); this.thPh += (46 + 60 * this.th * this.th) / SR; e += Math.sin(TAU * this.thPh) * this.th * this.thA * .75 + this.bBP.p(w) * this.th * this.th * this.thA * .22; }
      if (p.blower > 0) { this.scPh += this.rpm / 60 * p.blower / SR; if (this.scPh > 1) this.scPh -= Math.floor(this.scPh); const bl = this.thr * rn; e += (Math.sin(TAU * this.scPh) + .4 * Math.sin(2 * TAU * this.scPh)) * .035 * bl; }
      // stereo from bank separation plus a short tail-pipe offset
      const z = e - this.hpx + .9975 * this.hp; this.hpx = e; this.hp = z + 1e-20;
      const o = z * p.gain, dd = diff * .055 * p.gain * (p.banks > 1 ? 1 : 0); this.dl[this.di] = o; const od = this.dl[(this.di - 31) & 1023]; this.di = (this.di + 1) & 1023;
      this.fade += ((this.dead ? 0 : 1) - this.fade) * .0008;
      L[i] = (o * .86 + od * .14 + dd) * this.fade; R[i] = (o * .72 + od * .28 - dd) * this.fade;
    }
    return !(this.dead && this.fade < .001);
  }
}
registerProcessor('nd-engine', EngineProc);

class TyreProc extends AudioWorkletProcessor {
  static get parameterDescriptors() { return ['skid', 'speed', 'wet', 'surface', 'snow', 'slip', 'load'].map(name => ({ name, automationRate: 'k-rate', defaultValue: 0 })); }
  constructor(o) {
    super(); const r = this.r = new Rng(o.processorOptions.seed || 991); this.sk = this.sp = this.srf = this.sl = 0; this.ld = 1; this.kph = 0; this.wob = 0; this.gust = 0; this.dead = false; this.port.onmessage = () => { this.dead = true; };
    // two tyres squeal at once, each its own voice; scrub, spray, gravel and snow are broader and shared
    this.q1 = new Cloud('squeal', r, 260); this.q2 = new Cloud('squeal', r, 330); this.sc = new Cloud('scrub', r, 210); this.wt = new Cloud('wet', r, 260); this.wt2 = new Cloud('wet', r, 170); this.ro = new Cloud('roll', r, 420); this.gr = new Cloud('gravel', r, 180, 6); this.sn = new Cloud('snow', r, 260, 6); this.sn2 = new Cloud('snow', r, 120, 6);
    this.lpR = 0; this.lpS = 0; this.lpW = 0; this.lpN = 0; this.tame = new BP(3300, .9); this.body = new BP(260, .8); this.kerb = new BP(95, 1.2); this.hush = new BP(420, .6); this.spray = new BP(7600, .7);
  }
  process(_, outs, P) {
    const L = outs[0][0], R = outs[0][1] || L, r = this.r, snow = clamp(P.snow[0], 0, 1), wet = clamp(P.wet[0], 0, 1) * (1 - snow), tS = clamp(P.skid[0], 0, 1), tV = P.speed[0], srf = P.surface[0], tA = P.slip[0] || tS * .7, tL = P.load[0] || 1;
    if (this.dead) return false; if (tS < .001 && this.sk < .001 && tV < .3 && this.sp < .3) { L.fill(0); R.fill(0); this.sk = 0; this.sp *= .9; return true; }
    const s = this.sk, v = this.sp, vn = clamp(v / 45, 0, 1.3), dry = (1 - wet) * (1 - snow), loose = srf >= 2.5 ? 1 : 0, hard = 1 - loose;
    // a tyre sings loudest just past the limit and tears into noise as the angle and speed grow
    const slide = s * clamp(v / 5, 0, 1), sing = Math.pow(clamp((s - .14) / .5, 0, 1), 1.2) * clamp(v / 5, 0, 1) * (1 - .45 * clamp((this.sl - .55) / .6, 0, 1)) * hard * (dry + .22 * wet), tear = slide * slide * (.35 + .65 * vn) * hard;
    const rq = (.80 + .16 * vn + .20 * s) * (1.06 - .10 * this.ld) * (1 + .5 * this.wob), rw = .8 + .35 * vn, kR = 1 - Math.exp(-TAU * (350 + 1500 * vn) / SR), kS = 1 - Math.exp(-TAU * (900 + 2300 * vn + 1400 * s) / SR), kN = 1 - Math.exp(-TAU * (1400 + 3200 * slide) / SR);
    const gq = .92 * sing * lerp(.8, 1.15, clamp(this.ld - .6, 0, 1)), gt = tear * lerp(.72, .42, wet) * (1 - .85 * snow), gw = wet * (.10 * vn + .30 * vn * vn + .55 * slide) * hard, gr = vn * lerp(.55, .36, wet) * (1 - .75 * snow), gg = loose * (.22 * vn + .6 * slide), gs = snow * clamp(v / 3, 0, 1) * (.42 + .3 * vn), gs2 = snow * slide * .8;
    for (let i = 0; i < L.length; i++) {
      this.sk += (tS - this.sk) * .0014; this.sp += (tV - this.sp) * .0011; this.srf += (srf - this.srf) * .002; this.sl += (tA - this.sl) * .001; this.ld += (tL - this.ld) * .001;
      const w = r.n(); this.wob += (w - this.wob) * .0006; this.gust += (w - this.gust) * .0002; const br = 1 + this.gust * 9;
      let a = 0, b = 0;
      if (gq > .003) { const x = this.q1.p(rq), y = this.q2.p(rq * .94, .1) * .8; const t = this.tame.p(x + y) * .35; a = (x + y * .55 - t) * gq; b = (x * .55 + y - t) * gq; }
      let c = 0; if (gt > .003) { this.lpS += (this.sc.p(rw) - this.lpS) * kS; c += this.lpS * gt * 1.5 + this.body.p(this.lpS) * gt * .9; }
      if (gr > .003) { this.lpR += (this.ro.p(.55 + .55 * vn) - this.lpR) * kR; c += this.lpR * gr * 1.5 * br; }
      if (gw > .003) { const x = this.wt.p(.75 + .4 * vn), y = this.wt2.p(1.05 + .3 * vn); const h = this.spray.p(w) * gw * .16; c += h; a += (x + .5 * y) * gw * br; b += (y + .5 * x) * gw * br; }
      if (gg > .003) c += this.gr.p(1.1 + .5 * vn, .2) * gg * 1.6 + this.body.p(w) * gg * .3;
      if (snow > .01) { const x = this.sn.p(.8 + .35 * vn, .15); this.lpN += (this.sn2.p(.62 + .3 * vn, .2) - this.lpN) * kN; c += x * gs + this.lpN * gs2 * 1.6 + this.hush.p(w) * snow * (.05 * vn + .20 * slide); }
      if (this.srf > .5 && this.srf < 2.4) { this.kph += v / 1.15 / SR; if (this.kph > 1) this.kph -= 1; c += this.kerb.p(w * Math.exp(-this.kph * 14) * 5) * clamp(v / 8, 0, 1) * .55 * Math.min(1, this.srf); }
      L[i] = Math.tanh(c + a); R[i] = Math.tanh(c + b);
    }
    return true;
  }
}
registerProcessor('nd-tyre', TyreProc);

/* Everything that is dry enters here once and comes out as the place it is in */
class SpaceProc extends AudioWorkletProcessor {
  constructor(o) { super(); this.v = new Space(o.processorOptions?.space || 'city'); this.idle = 0; this.port.onmessage = e => this.v.set(e.data); }
  process(ins, outs) {
    const I = ins[0], a = I && I[0], b = (I && I[1]) || a, L = outs[0][0], R = outs[0][1] || L, v = this.v;
    if (a) this.idle = 0; else if (this.idle > SR * 5) { L.fill(0); R.fill(0); return true; } else this.idle += L.length;
    for (let i = 0; i < L.length; i++) { v.p1(a ? (a[i] + b[i]) * .5 : 0); L[i] = v.L; R[i] = v.R; } return true;
  }
}
registerProcessor('nd-space', SpaceProc);
