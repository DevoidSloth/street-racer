// Spatial focus navigation shared by keyboard and gamepad.
const SEL = 'button:not([disabled]),input:not([disabled]),select:not([disabled])';
const vis = e => e.offsetParent !== null && !e.closest('[inert]');
export class Nav {
  constructor(ui) { this.ui = ui; this.rep = 0; this.dir = null; this.prev = []; this.device = 'kb'; }
  items() { const s = this.ui.active; return s ? [...s.querySelectorAll(SEL)].filter(vis) : []; }
  focus(el) { if (!el) return; el.focus({ preventScroll: true }); el.scrollIntoView?.({ block: 'nearest', inline: 'nearest' }); }
  first() { const it = this.items(); this.focus(it.find(e => e.dataset.auto != null) || it[0]); }
  move(dx, dy) {
    const roll = dy && this.ui.modal?.querySelector('.cred-l'); if (roll) { roll.scrollBy({ top: dy * roll.clientHeight * .3, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); return true; }
    const it = this.items(), cur = document.activeElement; if (!it.includes(cur)) { this.first(); return true; }
    if (cur.type === 'range' && dx) { this.nudge(cur, dx); return true; }
    const a = cur.getBoundingClientRect(), ax = a.left + a.width / 2, ay = a.top + a.height / 2; let best = null, bs = Infinity;
    for (const e of it) {
      if (e === cur) continue; const b = e.getBoundingClientRect();
      // distance along the direction of travel between edges, plus a penalty for sideways misalignment
      const along = dx ? (dx > 0 ? b.left - a.right : a.left - b.right) : (dy > 0 ? b.top - a.bottom : a.top - b.bottom);
      const ctr = dx ? (b.left + b.width / 2 - ax) * dx : (b.top + b.height / 2 - ay) * dy; if (ctr <= 1 || along < -Math.min(dx ? a.width : a.height, dx ? b.width : b.height) * .5) continue;
      const lo = dx ? Math.max(a.top, b.top) - Math.min(a.bottom, b.bottom) : Math.max(a.left, b.left) - Math.min(a.right, b.right), side = Math.max(0, lo), off = Math.abs(dx ? b.top + b.height / 2 - ay : b.left + b.width / 2 - ax);
      const score = Math.max(0, along) + side * 3.2 + off * .18; if (score < bs) { bs = score; best = e; }
    }
    if (!best && dy && it.length > 1 && cur.closest('.menu')) { const g = [...cur.closest('.menu').querySelectorAll(SEL)].filter(vis); best = dy > 0 ? g[0] : g[g.length - 1]; }
    if (best) { this.focus(best); this.ui.sound('ui'); } return true;
  }
  nudge(el, d) { const st = +el.dataset.step || (el.max - el.min) / 20; el.value = +el.value + d * st; el.dispatchEvent(new Event('input', { bubbles: true })); this.ui.sound('ui'); }
  setDevice(d) { if (d !== this.device) { this.device = d; this.ui.root.dataset.input = d; } }
  key(e) {
    const t = document.activeElement, text = t && t.tagName === 'INPUT' && t.type !== 'range' && t.type !== 'color'; this.setDevice('kb');
    const m = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0], KeyW: [0, -1], KeyS: [0, 1], KeyA: [-1, 0], KeyD: [1, 0] }[e.code];
    if (m && !(text && (e.code.startsWith('Key') || m[0]))) { this.move(m[0], m[1]); return true; }
    if (e.code === 'Escape' || (e.code === 'Backspace' && !text)) { if (!e.repeat) this.ui.back(); return true; }
    if (!text && (e.code === 'KeyQ' || e.code === 'KeyE')) { this.ui.shoulder(e.code === 'KeyQ' ? -1 : 1); return true; }
    if ((e.code === 'Enter' || e.code === 'Space') && !text && !this.items().includes(t)) { this.first(); return true; }
    return false; // Enter, Space and Tab keep native behaviour
  }
  poll(now) {
    const g = navigator.getGamepads?.(); let p = null; if (g) for (const q of g) if (q && q.connected && q.mapping === 'standard') { p = q; break; }
    if (!p) return; const b = p.buttons, was = this.prev, hit = i => b[i]?.pressed && !was[i];
    const ax = p.axes[0], ay = p.axes[1]; let dx = 0, dy = 0; if (b[12]?.pressed || ay < -.55) dy = -1; else if (b[13]?.pressed || ay > .55) dy = 1; else if (b[14]?.pressed || ax < -.55) dx = -1; else if (b[15]?.pressed || ax > .55) dx = 1;
    if (dx || dy || b.some(q => q.pressed)) this.setDevice('pad');
    if (this.ui.menu) {
      const id = dx * 3 + dy; if (!id) this.dir = 0; else if (id !== this.dir) { this.dir = id; this.rep = now + 380; this.move(dx, dy); } else if (now > this.rep) { this.rep = now + (document.activeElement?.type === 'range' ? 45 : 110); this.move(dx, dy); }
      if (hit(0)) { const t = document.activeElement; if (this.items().includes(t)) t.click(); else this.first(); } else if (hit(1)) this.ui.back(); else if (hit(4)) this.ui.shoulder(-1); else if (hit(5)) this.ui.shoulder(1);
    }
    else if (this.ui.film && (hit(0) || hit(1) || hit(9))) this.ui.skip();
    for (let i = 0; i < b.length; i++) was[i] = b[i].pressed;
  }
}
