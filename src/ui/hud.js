import { h, svg, Digits, fmtTime, fmtInt } from './dom.js';
const TAU = Math.PI * 2, WHITE = '#f4f1ea', RED = '#ff4b36', DIM = 'rgba(244,241,234,.34)';
const clamp = (x, a, b) => x < a ? a : x > b ? b : x, title = s => s ? s[0].toUpperCase() + s.slice(1).toLowerCase() : '';
const F = (w, px, wd = 50) => `${w} ${wd < 60 ? 'ultra-condensed' : wd < 80 ? 'condensed' : 'normal'} ${px}px "ND Saira"`;
export const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
export const star = () => svg('<svg viewBox="-12 -12 24 24" aria-hidden="true"><path d="M0-10L2.7-3.6 9.5-3.1 4.3 1.4 5.9 8.1 0 4.5-5.9 8.1-4.3 1.4-9.5-3.1-2.7-3.6Z"/></svg>');

export class Hud {
  constructor(ui) {
    this.ui = ui; this.v = { rpm: -1, spd: -1, gear: -9, nitro: -1, boost: -1 }; this.redline = 0; this.d = { a: 0, pts: -1, on: 0, mult: 0, k: 1 }; this.zoom = 1; this.t = {}; this.shown = 0; this.q = []; this.hot = '#ffb03a';
    this.dash = h('canvas', { class: 'hud-dash', 'aria-hidden': 'true' }); this.drift = h('canvas', { class: 'hud-drift', 'aria-hidden': 'true' }); this.map = h('canvas', { 'aria-hidden': 'true' });
    this.posN = h('b'); this.posT = h('span'); this.lapE = h('span', { class: 'hud-lap' }); this.timeE = h('b'); this.bestE = h('span'); this.time2 = h('b', { class: 'hud-clock' }); this.bankN = h('b'); this.bank = h('div', { class: 'hud-bank' }, h('span', null, 'Total'), this.bankN);
    this.race = h('div', { class: 'hud-pos' }, this.posN, this.posT); this.times = h('div', { class: 'hud-times' }, this.bestE, this.timeE);
    this.call = h('div', { class: 'hud-call', 'aria-live': 'polite' }); this.fly = h('b', { class: 'hud-fly', 'aria-hidden': 'true' }); this.word = h('div', { class: 'hud-word' });
    this.wrong = h('div', { class: 'hud-wrong' }, h('b', null, 'Wrong way'), h('small', null, 'Turn around')); this.dmg = h('div', { class: 'hud-dmg' }, h('span', null, 'Damage'), h('i')); this.dmgI = this.dmg.lastChild;
    this.tags = h('div', { class: 'hud-tags' }); this.tagPool = []; this.unit = h('span', { class: 'hud-unit' }, 'km/h');
    this.el = h('section', { class: 'screen hud', 'data-screen': 'hud', 'aria-label': 'Race display' }, this.tags, h('div', { class: 'hud-top' }, h('div', { class: 'hud-l' }, this.race, this.lapE, this.bank), this.time2, this.times), h('div', { class: 'hud-mid' }, this.drift, this.word), this.call, this.fly, this.wrong, h('div', { class: 'hud-map' }, this.map), this.dash, this.unit, this.dmg);
    for (const k of ['posN', 'posT', 'lapE', 'timeE', 'bestE', 'time2', 'bankN']) { const n = document.createTextNode(''); this[k].append(n); this.t[k] = n; } // reused, so a frame only touches character data
  }
  text(k, v) { const n = this.t[k]; if (n.nodeValue !== v) n.nodeValue = v; }
  tint(k) { this.hot = k; if (this.s) this.resize(this.u, true); if (this.mapData) this.setCity(this.mapData); }
  resize(u, force) {
    this.u = u; const d = Math.min(devicePixelRatio || 1, 2) * u; if (d === this.s && this.face && !force) return; this.s = d; this.dash.width = Math.round(440 * d); this.dash.height = Math.round(230 * d); this.drift.width = Math.round(760 * d); this.drift.height = Math.round(240 * d); this.map.width = this.map.height = Math.round(280 * d);
    this.dSpd = new Digits(F(500, 168 * d), 168 * d, WHITE, { ls: 2 * d }); this.dGear = new Digits(F(400, 60 * d, 75), 60 * d, WHITE, { chars: 'NR123456789' }); this.dGearR = new Digits(F(500, 60 * d, 75), 60 * d, RED, { chars: 'NR123456789' });
    this.dPts = new Digits(F(500, 124 * d), 124 * d, WHITE, { ls: 2 * d, chars: '0123456789,' }); this.dMul = new Digits(F(500, 58 * d), 58 * d, this.hot, { chars: '0123456789×.' }); this.face = 1; this.v.rpm = -1; this.d.pts = -1; if (this.redline) this.buildFace();
  }
  /* One hairline carries the engine: marks every thousand, red from the redline on */
  buildFace() {
    const d = this.s, c = this.face = document.createElement('canvas'), x = c.getContext('2d'); c.width = this.dash.width; c.height = this.dash.height; x.scale(d, d); const max = this.max = this.redline * 1.04, X = r => 20 + r / max * 400; this.X = X; x.shadowColor = 'rgba(0,0,0,.7)'; x.shadowBlur = 6 * d;
    x.fillStyle = 'rgba(244,241,234,.42)'; x.fillRect(20, 186, X(this.redline) - 20, 1.5); x.fillStyle = RED; x.fillRect(X(this.redline), 185, 420 - X(this.redline), 3.5); for (let r = 0; r <= this.redline; r += 1000) { x.fillStyle = 'rgba(244,241,234,.62)'; x.fillRect(X(r) - .7, 177, 1.4, 9); }
  }
  drawDash(rpm, spd, gear, nitro, boost) {
    const c = this.cx ||= this.dash.getContext('2d'), d = this.s, X = this.X, hot = rpm > this.redline * .94; c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, this.dash.width, this.dash.height); c.drawImage(this.face, 0, 0);
    this.dSpd.right(c, spd, 422 * d, 156 * d); const g = hot ? this.dGearR : this.dGear; g.one(c, gear < 0 ? 1 : gear + (gear > 0 ? 1 : 0), 20 * d, 156 * d);
    c.scale(d, d); c.fillStyle = hot ? RED : WHITE; c.fillRect(20, 184, X(rpm) - 20, 5); c.fillRect(X(rpm) - 1.25, 172, 2.5, 17);
    if (nitro > .002) { c.fillStyle = this.hot; c.fillRect(20, 199, 400 * nitro, 3); } c.fillStyle = 'rgba(244,241,234,.22)'; c.fillRect(20, 199, 400, 1); if (boost > .02) { c.fillStyle = 'rgba(244,241,234,.8)'; c.fillRect(20, 208, 400 * boost, 1.5); }
  }
  drawDrift(st, dt) {
    const D = this.d, on = !this.held && (st.active || st.points > 0) ? 1 : 0; D.on += (on - D.on) * Math.min(1, dt * (on ? 9 : 16)); const c = this.dx ||= this.drift.getContext('2d'), d = this.s, W = this.drift.width, H = this.drift.height; c.setTransform(1, 0, 0, 1, 0, 0);
    if (D.on < .01) { if (D.pts !== -1) { c.clearRect(0, 0, W, H); D.pts = -1; } return; } if (st.points > 0) D.last = st.points;
    D.a += ((st.angle || 0) - D.a) * Math.min(1, dt * 12); D.pts = st.points; D.k += ((1 + Math.min(.22, ((st.mult || 1) - 1) * .05)) - D.k) * Math.min(1, dt * 5); c.clearRect(0, 0, W, H); c.globalAlpha = D.on; const cx = 380 * d;
    // angle: a hairline arc and one mark that leans with the car
    const cy = 700 * d, R = 672 * d, A = clamp(Math.abs(D.a) / 60, 0, 1.05) * .36; c.lineWidth = 1.4 * d; c.strokeStyle = DIM; c.beginPath(); c.arc(cx, cy, R, -Math.PI / 2 - .37, -Math.PI / 2 + .37); c.stroke(); c.strokeStyle = this.hot; c.lineWidth = 3 * d; c.beginPath(); c.arc(cx, cy, R, -Math.PI / 2 - A, -Math.PI / 2 + A + .0001); c.stroke(); for (const q of [-A, A]) { const a = -Math.PI / 2 + q; c.beginPath(); c.moveTo(cx + Math.cos(a) * (R - 8 * d), cy + Math.sin(a) * (R - 8 * d)); c.lineTo(cx + Math.cos(a) * (R + 8 * d), cy + Math.sin(a) * (R + 8 * d)); c.stroke(); }
    // the score, growing with the combo; the multiplier rides beside it
    const g = 24 * d, w = this.dPts.width(D.last || 0, g), k = D.k * .82, b = 166 * d; c.translate(cx, b); c.scale(k, k); this.dPts.right(c, D.last || 0, w / 2, 0, g); c.setTransform(1, 0, 0, 1, 0, 0); const m = Math.round((st.mult || 1) * 10); if (m > 10) { let x = cx + w / 2 * k + 16 * d; const M = this.dMul, put = i => { const k = i === 11 ? .5 : .94; M.one(c, i, x - (i === 11 ? M.w * .25 : 0), b); x += M.w * k; }; put(10); put(Math.floor(m / 10)); if (m % 10) { put(11); put(m % 10); } }
    // time left to link the next slide
    const gr = st.grace; if (gr > 1) this.gMax = Math.max(this.gMax || 1, gr); const q = gr == null ? 1 : clamp(gr / (this.gMax || 1), 0, 1), full = 150 * d; c.fillStyle = 'rgba(244,241,234,.25)'; c.fillRect(cx - full, 190 * d, full * 2, 1.4 * d); c.fillStyle = q < .4 && !st.active ? RED : WHITE; c.fillRect(cx - full * q, 189 * d, full * 2 * q, 3 * d); c.globalAlpha = 1;
  }
  update(s, now) {
    const dt = Math.min(.1, (now - (this.last || now)) / 1000) || .016; this.last = now; const v = this.v, mph = this.ui.settings.units === 'mph'; this.speed = s.speed || 0;
    if (s.redline && s.redline !== this.redline) { this.redline = s.redline; if (this.s) this.buildFace(); v.rpm = -1; }
    if (this.X) { const spd = Math.round(Math.abs(s.speed || 0) * (mph ? .621371 : 1)), rpm = clamp(Math.round((s.rpm || 0) / 20) * 20, 0, this.max), n = Math.round((s.nitro || 0) * 200), b = Math.round((s.boost || 0) * 100), g = s.gear | 0; if (rpm !== v.rpm || spd !== v.spd || g !== v.gear || n !== v.nitro || b !== v.boost) { v.rpm = rpm; v.spd = spd; v.gear = g; v.nitro = n; v.boost = b; this.drawDash(rpm, spd, g, n / 200, b / 100); } }
    if (mph !== this.mph) { this.mph = mph; this.unit.textContent = mph ? 'mph' : 'km/h'; }
    const st = s.drift; if (st && this.s) { this.drawDrift(st, dt); const g = st.points > 0 ? title(String(st.grade || '')) : ''; if (g !== this.grade) { this.grade = g; this.word.textContent = g; if (g) this.pulse(this.word, 'on'); else this.word.classList.remove('on'); } }
    // the total only moves once the flying score has landed, then runs up
    const tot = st ? Math.round(st.total || 0) : 0; if (tot < this.shown) this.shown = tot; if (tot > this.shown && !(now < this.landAt)) this.shown = Math.min(tot, this.shown + Math.max(1, (tot - this.shown) * Math.min(1, dt * 7))); const sh = Math.round(this.shown); if (sh !== v.bank) { v.bank = sh; this.bank.hidden = !sh; if (sh) this.text('bankN', sh.toLocaleString('en-US')); }
    const race = s.pos != null && s.total > 0; if (race !== this.raceOn) { this.raceOn = race; this.race.hidden = !race; } if (race && (s.pos !== v.pos || s.total !== v.tot)) { v.pos = s.pos; v.tot = s.total; this.text('posN', String(s.pos)); this.text('posT', ' of ' + s.total); this.pulse(this.race, 'bump'); }
    const laps = s.laps > 0; if (laps !== this.lapsOn) { this.lapsOn = laps; this.lapE.hidden = !laps; } if (laps && (s.lap !== v.lap || s.laps !== v.laps)) { v.lap = s.lap; v.laps = s.laps; this.text('lapE', `Lap ${Math.min(s.lap, s.laps)} of ${s.laps}`); }
    const lt = s.lapTime == null ? -1 : Math.floor(s.lapTime / 100); if (lt !== v.lt) { v.lt = lt; this.times.hidden = lt < 0; if (lt >= 0) this.text('timeE', fmtTime(lt * 100, 1)); } if (s.bestLap !== v.best) { v.best = s.bestLap; this.text('bestE', s.bestLap ? 'Best ' + fmtTime(s.bestLap) : ''); }
    const tl = s.timeLeft == null ? -1 : s.timeLeft < 1e4 ? Math.ceil(s.timeLeft / 100) + 1e5 : Math.ceil(s.timeLeft / 1000); if (tl !== v.tl) { v.tl = tl; this.time2.hidden = tl < 0; this.time2.classList.toggle('low', tl >= 1e5); if (tl >= 0) this.text('time2', tl >= 1e5 ? ((tl - 1e5) / 10).toFixed(1) : fmtTime(tl * 1000, 0)); }
    if (!!s.wrongWay !== this.ww) { this.ww = !!s.wrongWay; this.wrong.classList.toggle('on', this.ww); } const dm = Math.round((s.damage || 0) * 20); if (dm !== v.dm) { v.dm = dm; this.dmg.classList.toggle('on', dm > 1); this.dmgI.style.transform = `scaleX(${dm / 20})`; }
  }
  pulse(el, c) { el.classList.remove(c); requestAnimationFrame(() => requestAnimationFrame(() => el.classList.add(c))); }
  /* Moments are shown one at a time, the important ones in full */
  moment(m) { if (m.big) this.q = this.q.filter(x => x.big); else if (this.busy && (this.q.length || this.busy.big)) return; this.q.push(m); if (!this.busy || !this.busy.big && m.big) this.nextMoment(); }
  nextMoment() {
    clearTimeout(this.cT); const e = this.call, m = this.busy = this.q.shift(); if (!m) { e.className = 'hud-call'; return; } e.className = 'hud-call';
    e.replaceChildren(m.stars != null ? h('div', { class: 'stars', role: 'img', 'aria-label': `${m.stars} of 3 stars` }, [0, 1, 2].map(i => { const s = star(); s.setAttribute('class', i < m.stars ? 'lit' : ''); s.style.setProperty('--i', i); return s; })) : '', m.over ? h('span', { class: 'over' }, m.over) : '', h('b', null, m.text), m.sub ? h('span', { class: 'sub' }, m.sub) : '', m.best ? h('i', { class: 'newbest' }, m.best) : ''); void e.offsetWidth; e.className = `hud-call on ${m.kind}`; this.cT = setTimeout(() => { e.className = 'hud-call out ' + m.kind; this.cT = setTimeout(() => this.nextMoment(), 260); }, m.ms || 1500);
  }
  /* A banked score leaves the centre, travels to the total and is counted in */
  flyBank(p) {
    const f = this.fly; f.textContent = fmtInt(p); this.landAt = performance.now() + 760; this.held = true; clearTimeout(this.hT); this.hT = setTimeout(() => { this.held = false; }, 420); this.bank.hidden = false; const a = this.drift.getBoundingClientRect(), b = this.bankN.getBoundingClientRect(); if (!a.width) return; const x0 = a.left + a.width / 2, y0 = a.top + a.height * .52, x1 = b.left + b.width / 2, y1 = b.top + b.height / 2; f.getAnimations().forEach(q => q.cancel());
    f.animate(calm() ? [{ transform: `translate(${x0}px,${y0}px) translate(-50%,-50%)`, opacity: 1 }, { transform: `translate(${x0}px,${y0}px) translate(-50%,-50%)`, opacity: 0 }] : [{ transform: `translate(${x0}px,${y0}px) translate(-50%,-50%) scale(1)`, opacity: 1, easing: 'cubic-bezier(.2,.9,.3,1)' }, { transform: `translate(${x0}px,${y0}px) translate(-50%,-50%) scale(1.16)`, opacity: 1, offset: .28, easing: 'cubic-bezier(.6,0,.25,1)' }, { transform: `translate(${x1}px,${y1}px) translate(-50%,-50%) scale(.36)`, opacity: .9, offset: .96 }, { transform: `translate(${x1}px,${y1}px) translate(-50%,-50%) scale(.36)`, opacity: 0 }], { duration: 780, fill: 'forwards' }); setTimeout(() => this.pulse(this.bank, 'land'), 740);
  }
  /** Scorer events. bank/fail/nearwall as in sim/drift.js; also {type:'zone', name, points, stars 0..3, best?, isBest?} and {type:'best', points, name?} */
  driftEvent(ev) {
    const p = ev.points ?? ev.score ?? ev.value ?? 0, N = n => fmtInt(n);
    if (ev.type === 'bank') { this.flyBank(p); const top = p >= (this.top || 0) && p > 3000; this.top = Math.max(this.top || 0, p); if (top && this.banks) this.moment({ kind: 'bank', text: 'Best drift of the run', ms: 1500 }); this.banks = (this.banks || 0) + 1; }
    else if (ev.type === 'fail') this.moment({ kind: 'fail', text: 'Lost it', sub: [{ spin: 'Spun out', hit: 'Hit the wall', crash: 'Hit the wall' }[ev.reason], p ? `${N(p)} points gone` : ''].filter(Boolean).join('. '), ms: 1500 });
    else if (ev.type === 'nearwall') this.moment({ kind: 'near', text: ev.tap === false ? 'Close to the wall' : 'Wall tap', sub: p ? '+' + N(p) : '', ms: 900 });
    else if (ev.type === 'zone') this.moment({ kind: 'zone', big: 1, stars: clamp(ev.stars ?? 1, 0, 3), over: ev.stars === 0 ? 'Zone' : 'Zone cleared', text: ev.name || 'Drift zone', sub: N(p), best: ev.isBest || (ev.best != null && p > ev.best) ? 'New best' : '', ms: 2600 });
    else if (ev.type === 'best') this.moment({ kind: 'zone', big: 1, over: ev.name || 'New best', text: N(p), sub: ev.name ? 'New best' : '', ms: 2400 });
  }
  setCity(data) {
    this.mapData = data; this.top = this.banks = 0; const size = data.size, px = Math.min(2048, Math.round(size * 1.6)), k = this.mk = px / size, c = this.mapSrc = document.createElement('canvas'), x = c.getContext('2d'); c.width = c.height = px; x.setTransform(k, 0, 0, k, px / 2, px / 2); x.lineJoin = x.lineCap = 'round';
    const path = (p, close) => { x.beginPath(); p.forEach((q, i) => i ? x.lineTo(q[0], q[1]) : x.moveTo(q[0], q[1])); if (close) x.closePath(); }; for (const [o, col] of [[4, 'rgba(0,0,0,.42)'], [-3, 'rgba(244,241,234,.38)']]) for (const r of data.roads || []) { path(r.points); x.lineWidth = Math.max(2.5, (r.width || 10) + o); x.strokeStyle = col; x.stroke(); }
    const cir = data.circuit; if (cir?.points) { path(cir.points, true); x.lineWidth = 8; x.strokeStyle = 'rgba(0,0,0,.5)'; x.stroke(); x.lineWidth = 4; x.strokeStyle = WHITE; x.stroke(); if (cir.start) { const s = cir.start; x.save(); x.translate(s.x, s.z); x.rotate(-s.h); x.fillStyle = WHITE; x.fillRect(-1.5, -11, 3, 22); x.restore(); } }
    for (const z of data.driftZones || []) { x.beginPath(); x.arc(z.x, z.z, z.r, 0, TAU); x.globalAlpha = .22; x.fillStyle = this.hot; x.fill(); x.globalAlpha = 1; x.lineWidth = 2; x.strokeStyle = this.hot; x.stroke(); }
  }
  minimap(me, others) {
    if (!this.mapSrc || !this.s || this.ui.settings.hud === 'minimal') return; const c = this.mc ||= this.map.getContext('2d'), W = this.map.width, d = this.s; this.zoom += (1 / (1 + Math.min(1, (this.speed || 0) / 260) * .6) - this.zoom) * .03; const s = .92 * this.zoom * d, cx = W / 2, cy = W * .58, rot = this.ui.settings.minimapRotate === false ? 0 : me.h - Math.PI / 2, co = Math.cos(rot), si = Math.sin(rot);
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, W, W); const q = s / this.mk, P = this.mapSrc.width / 2; c.setTransform(co * q, si * q, -si * q, co * q, cx, cy); c.drawImage(this.mapSrc, -P - me.x * this.mk, -P - me.z * this.mk); c.setTransform(1, 0, 0, 1, 0, 0);
    const lim = W * .5 - 34 * d; if (others) for (let i = 0; i < others.length; i++) { const o = others[i], dx = o.x - me.x, dz = o.z - me.z; let x = cx + (dx * co - dz * si) * s, y = cy + (dx * si + dz * co) * s; const ex = x - W / 2, ey = y - W / 2, r = Math.hypot(ex, ey); if (r > lim) { x = W / 2 + ex / r * lim; y = W / 2 + ey / r * lim; } c.beginPath(); c.arc(x, y, 5 * d, 0, TAU); c.fillStyle = o.color || this.hot; c.strokeStyle = 'rgba(0,0,0,.75)'; c.lineWidth = 2 * d; c.stroke(); c.fill(); }
    const a = rot - me.h, r = 8.5 * d, ca = Math.cos(a), sa = Math.sin(a); c.beginPath(); c.moveTo(cx + ca * r * 1.5, cy + sa * r * 1.5); c.lineTo(cx - ca * r - sa * r * .8, cy - sa * r + ca * r * .8); c.lineTo(cx - ca * r + sa * r * .8, cy - sa * r - ca * r * .8); c.closePath(); c.strokeStyle = 'rgba(0,0,0,.8)'; c.lineWidth = 3 * d; c.stroke(); c.fillStyle = this.hot; c.fill();
  }
  nameTags(list) {
    // bunched cars: the nearest keeps its place, the ones behind step up a line each, eased so that nothing jumps
    const near = (this._near ||= []); near.length = 0; for (const o of list) if (o.visible) near.push(o); near.sort((p, q) => p.dist - q.dist); if (this._tw !== innerWidth) { this._tw = innerWidth; const e = this.tags.firstElementChild; this._tf = parseFloat(getComputedStyle(e || this.tags).fontSize) || 18; if (!e) this._tw = 0; } const f = this._tf, lh = f * 1.5, lw = o => (o.name.length + 7) * f * .34;
    for (let i = 0; i < near.length; i++) { const o = near[i]; let y = o.sy; for (let n = 0; n < i; n++) for (let j = 0; j < i; j++) { const q = near[j]; if (Math.abs(q.sx - o.sx) < lw(q) + lw(o) && Math.abs(q.ty - y) < lh - .5) y = q.ty - lh; } o.ty = y; }
    const pool = this.tagPool; for (let i = 0; i < list.length; i++) {
      let t = pool[i]; if (!t) { const n = document.createTextNode(''), m = document.createTextNode(''), e = h('div', { class: 'tag' }, h('b', null, n), h('span', null, m)); this.tags.append(e); t = pool[i] = { e, n, m, on: null, d: -1, x: -1, y: -1 }; }
      const o = list[i]; if (!!o.visible !== t.on) { t.on = !!o.visible; t.e.style.visibility = t.on ? 'visible' : 'hidden'; } if (!t.on) continue; if (t.n.nodeValue !== o.name) t.n.nodeValue = o.name; const dd = Math.round(o.dist / 5) * 5; if (dd !== t.d) { t.d = dd; t.m.nodeValue = dd + ' m'; t.e.style.opacity = clamp(1.25 - o.dist / 160, .4, 1); }
      const up = o.ty - o.sy; t.up = t.id === o.id && t.up != null ? t.up + (up - t.up) * .14 : up; t.id = o.id; const x = Math.round(o.sx * 2) / 2, y = Math.round((o.sy + t.up) * 2) / 2; if (x !== t.x || y !== t.y) { t.x = x; t.y = y; t.e.style.transform = `translate3d(${x}px,${y}px,0) translate(-50%,-100%)`; }
    } for (let i = list.length; i < pool.length; i++) if (pool[i].on) { pool[i].on = false; pool[i].e.style.visibility = 'hidden'; }
  }
}
