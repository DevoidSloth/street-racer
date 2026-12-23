const typing = () => /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName ?? '');
export class Input {
  constructor() { this.k = new Set(); this.hit = new Set(); this.out = { throttle: 0, brake: 0, steer: 0, handbrake: false, nitro: false, shiftUp: false, shiftDown: false, auto: true }; this.pad = null; this.prev = [];
    addEventListener('keydown', e => { if (typing()) return; if (!e.repeat) { this.k.add(e.code); this.hit.add(e.code); } if (/^(Space|Arrow|Tab)/.test(e.code)) e.preventDefault(); }); addEventListener('keyup', e => this.k.delete(e.code)); addEventListener('blur', () => this.k.clear()); }
  tapped(c) { return this.hit.has(c); }
  poll() { const k = this.k, o = this.out, d = (...c) => c.some(x => k.has(x)); const ax = v => Math.abs(v) < .12 ? 0 : (v-Math.sign(v)*.12)/.88;
    o.throttle = +d('KeyW', 'ArrowUp'); o.brake = +d('KeyS', 'ArrowDown'); o.steer = +d('KeyD', 'ArrowRight')-+d('KeyA', 'ArrowLeft'); o.handbrake = d('Space'); o.nitro = d('ShiftLeft', 'ShiftRight'); o.shiftUp = d('KeyE'); o.shiftDown = d('KeyQ'); o.analog = false; this.look = d('KeyB');
    const p = navigator.getGamepads?.().find(q => q?.connected && q.mapping === 'standard'); this.pad = p; if (p) { const b = i => p.buttons[i]?.value ?? 0; o.throttle = Math.max(o.throttle, b(7)); o.brake = Math.max(o.brake, b(6)); const s = ax(p.axes[0]); if (s) { o.analog = true; } if (s) o.steer = Math.sign(s)*Math.pow(Math.abs(s), 1.35); o.handbrake ||= b(0) > .5; o.nitro ||= b(2) > .5; o.shiftUp ||= b(5) > .5; o.shiftDown ||= b(4) > .5; this.look ||= b(11) > .5;
      [[3, 'KeyC'], [8, 'KeyR'], [9, 'Escape']].forEach(([i, c]) => { const on = b(i) > .5; if (on && !this.prev[i]) this.hit.add(c); this.prev[i] = on; }); this.rx = ax(p.axes[2]); this.ry = ax(p.axes[3]); } else this.rx = this.ry = 0;
    return o; }
  end() { this.hit.clear(); }
  rumble(a, ms = 90) { this.pad?.vibrationActuator?.playEffect?.('dual-rumble', { duration: ms, strongMagnitude: Math.min(1, a), weakMagnitude: Math.min(1, a*.7) }).catch(() => {}); }
}
