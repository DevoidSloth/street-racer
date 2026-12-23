// Lap logic: gates in order, progress along the circuit for the standings, wrong-way detection.
export class Race {
  constructor(circuit, laps = 3) {
    this.c = circuit; this.laps = laps; this.cars = new Map(); this.startTime = null; this.events = [];
    this.state = { phase: 'grid', laps, finished: 0 };
    const P = circuit.points, n = P.length; this.cum = [0]; for (let i = 0; i < n; i++) { const a = P[i], b = P[(i + 1) % n]; this.cum.push(this.cum[i] + Math.hypot(b[0] - a[0], b[1] - a[1])); }
    this.length = this.cum[n];
    // rotate the gates so gate 0 is the start/finish line
    let cp = circuit.checkpoints; const st = circuit.start || cp[0]; let k = 0, bd = 1e9; cp.forEach((c, i) => { const d = (c.x - st.x) ** 2 + (c.z - st.z) ** 2; if (d < bd) { bd = d; k = i; } });
    this.gates = cp.map((_, i) => cp[(i + k) % cp.length]); this.gateS = this.gates.map(g => this.project(g.x, g.z).s);
  }
  /** Nearest point on the circuit: {s: metres along, i: segment, d: distance off the line}. */
  project(x, z, hint = -1) {
    const P = this.c.points, n = P.length; let bd = 1e18, bi = 0, bt = 0; const from = hint < 0 ? 0 : hint - 12, to = hint < 0 ? n : hint + 13;
    for (let q = from; q < to; q++) { const i = (q + n) % n, a = P[i], b = P[(i + 1) % n], dx = b[0] - a[0], dz = b[1] - a[1], t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz || 1))), d = (x - a[0] - dx * t) ** 2 + (z - a[1] - dz * t) ** 2; if (d < bd) { bd = d; bi = i; bt = t; } }
    if (hint >= 0 && bd > 900) return this.project(x, z);
    return { s: this.cum[bi] + bt * (this.cum[bi + 1] - this.cum[bi]), i: bi, d: Math.sqrt(bd) };
  }
  start(now) { this.startTime = now; this.state.phase = 'racing'; for (const c of this.cars.values()) c.lapStart = now; }
  remove(id) { this.cars.delete(id); }
  /** `now` in ms (any monotonic clock; lap times come out in the same unit). */
  update(id, x, z, now) {
    if (this.startTime === null) this.start(now);
    let c = this.cars.get(id); const L = this.length, wrapS = d => ((d % L) + L * 1.5) % L - L / 2;
    if (!c) {
      const p = this.project(x, z), rel = wrapS(p.s - this.gateS[0]);
      c = { id, lap: rel < 0 ? 0 : 1, next: rel < 0 ? 0 : 1 % this.gates.length, x, z, i: p.i, s: p.s, back: 0, wrongWay: false, lapStart: this.startTime, lapTimes: [], bestLap: null, finished: false, time: null, progress: rel, place: 0 };
      if (c.next > 0) while (c.next < this.gates.length - 1 && wrapS(this.gateS[c.next] - p.s) < 0) c.next++;
      this.cars.set(id, c); return c;
    }
    const p = this.project(x, z, c.i), ds = wrapS(p.s - c.s), step = Math.hypot(x - c.x, z - c.z);
    // a teleport (respawn) is not a gate crossing
    if (!c.finished && step < 40) {
      const g = this.gates[c.next], fx = Math.cos(g.h), fz = -Math.sin(g.h), d0 = (c.x - g.x) * fx + (c.z - g.z) * fz, d1 = (x - g.x) * fx + (z - g.z) * fz;
      if (d0 < 0 && d1 >= 0) {
        const t = d0 / (d0 - d1), px = c.x + (x - c.x) * t - g.x, pz = c.z + (z - c.z) * t - g.z;
        if (Math.hypot(px, pz) < (g.halfWidth || 12) + 3) this._gate(c, now);
      }
    }
    // wrong way: 9 m of travel against the direction, cleared by 4 m of proper travel
    if (step < 40 && Math.abs(ds) < 40) { c.back = Math.max(-4, Math.min(16, c.back - ds)); if (c.back > 9) c.wrongWay = true; else if (c.back <= (c.wrongWay ? 5 : 0)) { if (c.wrongWay) c.back = 0; c.wrongWay = false; } }
    c.x = x; c.z = z; c.i = p.i; c.s = p.s;
    if (!c.finished) {
      // progress is anchored to the last gate passed, so cutting or reversing over the line cannot gain laps
      const n = this.gates.length, last = (c.next - 1 + n) % n, base = c.lap === 0 ? 0 : (c.lap - 1) * L + ((this.gateS[last] - this.gateS[0]) % L + L) % L;
      const seg = c.lap === 0 ? 0 : ((this.gateS[c.next] - this.gateS[last]) % L + L) % L || L;
      c.progress = c.lap === 0 ? Math.min(0, wrapS(p.s - this.gateS[0])) : base + Math.max(-30, Math.min(seg, wrapS(p.s - this.gateS[last])));
    }
    return c;
  }
  _gate(c, now) {
    if (c.next === 0) {
      if (c.lap > 0) { const t = now - c.lapStart; c.lapTimes.push(t); c.bestLap = c.bestLap === null ? t : Math.min(c.bestLap, t); this.events.push({ type: 'lap', id: c.id, lap: c.lap, time: t }); c.lapStart = now; }
      c.lap++;
      if (c.lap > this.laps) { c.lap = this.laps; c.finished = true; c.time = now - this.startTime; c.place = ++this.state.finished; c.progress = this.laps * this.length; this.events.push({ type: 'finish', id: c.id, time: c.time, place: c.place }); if (this.state.finished === this.cars.size) this.state.phase = 'done'; return; }
    } else this.events.push({ type: 'checkpoint', id: c.id, index: c.next });
    c.next = (c.next + 1) % this.gates.length;
  }
  get(id) { return this.cars.get(id); }
  /** Best first: [{pos, id, lap, progress, finished, time, bestLap, lapTimes, wrongWay, gap(m)}] */
  standings() {
    const a = [...this.cars.values()].sort((p, q) => p.finished && q.finished ? p.place - q.place : p.finished ? -1 : q.finished ? 1 : q.progress - p.progress), top = a.length ? a[0].progress : 0;
    return a.map((c, i) => ({ pos: i + 1, id: c.id, lap: Math.max(1, c.lap), progress: c.progress, finished: c.finished, time: c.time, bestLap: c.bestLap, lapTimes: c.lapTimes, wrongWay: c.wrongWay, gap: top - c.progress }));
  }
}
