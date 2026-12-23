import { ROOT_URL } from '../base.js';
import './ui.css';
import { h, svg, fmtTime, fmtInt } from './dom.js';
import { loadSave, normalise, defaultLook } from './save.js';
import { Nav } from './nav.js';
import { Hud, star, calm } from './hud.js';
import { paintPlace, accent } from './art.js';

const JP = { seiryu: '青龍', hayate: '疾風', rota: '回転', kage: '影', toge: '峠', stutt: '水平', stallion: '野馬', brawler: '喧嘩', toro: '闘牛', bavar: '直六' };
const SPEC = { seiryu: 'Twin-turbo straight-six', hayate: 'Big-single straight-six', rota: 'Twin-rotor turbo', kage: 'Turbo four', toge: 'Twin-cam 1.6', stutt: 'Flat-six, rear engine', stallion: 'Cross-plane V8', brawler: 'Big-block V8', toro: 'V12, mid engine', bavar: 'High-revving straight-six' };
const CURVE = { turbo: 'Turbocharged', na: 'Naturally aspirated', rotary: 'Rotary', v8: 'V8', bigblock: 'Big-block V8' }, DRIVE = { rwd: 'rear-wheel drive', awd: 'all-wheel drive', fwd: 'front-wheel drive' };
const PAINTS = [['#e9ebe8', 'Pearl white'], ['#9aa1a6', 'Silver'], ['#34393d', 'Gunmetal'], ['#0b0c0e', 'Black'], ['#b3121d', 'Red'], ['#e8650e', 'Orange'], ['#e0b20c', 'Yellow'], ['#1f7a3d', 'Green'], ['#0e6f78', 'Teal'], ['#1b4fd6', 'Blue'], ['#0f1f4d', 'Midnight blue'], ['#5c0f1c', 'Burgundy'], ['#b9a682', 'Champagne'], ['#5a1fa8', 'Violet'], ['#e86aa6', 'Pink']];
const RIMS = [['#d9dbe0', 'Silver'], ['#6b7075', 'Gunmetal'], ['#17181a', 'Black'], ['#8a5f33', 'Bronze'], ['#c9a24a', 'Gold'], ['#e9e9e6', 'White'], ['#b3121d', 'Red']];
const GLOWS = [['', 'Off'], ['#18d8ff', 'Cyan'], ['#2b5bff', 'Blue'], ['#ff2f7e', 'Pink'], ['#ff3b1e', 'Red'], ['#ffa21a', 'Amber'], ['#39f08a', 'Green']];
const KEYS = [['Steer, throttle, brake', 'WASD or arrows', 'Stick, RT, LT'], ['Handbrake', 'Space', 'A'], ['Nitro', 'Shift', 'X'], ['Change camera', 'C', 'Y'], ['Look back', 'B', 'R3'], ['Replay', 'V', ''], ['Photo mode', 'P', ''], ['Reset to road', 'R', 'Back'], ['Horn', 'H', ''], ['Wash the car', 'G', ''], ['Chat', 'Enter', ''], ['Pause', 'Esc', 'Start']];
const MODES = { free: ['Free roam', 'Choose where to drive'], timeattack: ['Time attack', 'Choose where to run'], 'solo-race': ['Race', 'Choose where to race'] };
const MENU = ['title', 'maps', 'garage', 'lobby', 'pause', 'results', 'photo'], native = t => /[^\u0000-\u024f\u2000-\u206f]/.test(t || '');

let uid = 0;
const key = k => h('kbd', null, k), ja = (t, cls) => h('span', { class: 'nat' + (cls ? ' ' + cls : ''), lang: 'ja' }, t);
const attempt = (img, urls) => new Promise(ok => { const next = () => { const u = urls.shift(); if (!u) return ok(null); img.onload = () => ok(u); img.onerror = next; img.src = u; }; next(); });

export class UI extends EventTarget {
  constructor(root, { cars = [], maps = [], save } = {}) {
    super(); this.root = root; this.cars = cars; this.maps = []; this.map = null; this.save = save ? normalise(save) : loadSave(); this.settings = this.save.settings; this.screen = null; this.screens = {}; this.el = {}; this.room = null; this.sortBy = 'none'; this.finishes = ['Gloss', 'Metallic', 'Matte', 'Pearl']; this.liveries = [];
    root.classList.add('nd'); root.dataset.input = 'kb'; root.inert = false; this.nav = new Nav(this); this.hudv = new Hud(this); this.build(); this.layout(); this.applyLook(); addEventListener('resize', () => this.layout());
    addEventListener('keydown', e => this.onKey(e), true);
    root.addEventListener('keydown', e => { if (this.menu && !(this.screen === 'photo' && /^Key[PWASDQE]$/.test(e.code))) e.stopPropagation(); }); // menus never leak keys to the car
    root.addEventListener('focusin', e => { const b = e.target.closest?.('.row'); if (b) this.select(b); const f = e.target.closest?.('.frame'); if (f) this.preview(f.dataset.id); });
    root.addEventListener('pointerover', e => { const b = e.target.closest?.('.row'); if (b && this.menu && e.pointerType === 'mouse') b.focus({ preventScroll: true }); });
    root.addEventListener('click', e => { const b = e.target.closest('button'); if (b && !b.dataset.quiet) this.sound(b.dataset.back != null ? 'ui-back' : b.dataset.big != null ? 'ui-confirm' : 'ui'); });
    document.fonts?.load?.('500 ultra-condensed 40px "ND Saira"').then(() => Promise.all(['700 20px "ND Overpass"', '600 20px "ND Mincho"'].map(f => document.fonts.load(f)))).then(() => { this.hudv.face = null; this.layout(); }).catch(() => {});
    const loop = t => { this.nav.poll(t); requestAnimationFrame(loop); }; requestAnimationFrame(loop); if (maps.length) this.setMaps(maps); this.setGarageCar(this.save.car);
  }
  emit(type, detail = {}) { this.dispatchEvent(new CustomEvent(type, { detail })); }
  /** Interface sounds: names match GameAudio.event */
  sound(name) { this.emit('sound', { name }); }
  get active() { return this.modal || this.screens[this.screen]; }
  get menu() { return MENU.includes(this.screen) || !!this.modal; }
  /** The intro or a replay is on: no menu, one way out */
  get film() { return !this.modal && (this.screen === 'intro' || this.screen === 'replay' || !!this._skip); }
  get typing() { return document.activeElement === this.el.chatIn || document.activeElement?.matches?.('input[type=text]') || false; }
  layout() { const w = innerWidth, H = innerHeight, k = Math.min(w / 1920, H / 1080), s = k < 1 ? k * .72 + .28 : k; this.u = s; document.documentElement.style.fontSize = 10 * s + 'px'; this.root.style.setProperty('--scope', Math.max(0, (H - w / 2.39) / 2) + 'px'); if (document.fonts && !document.fonts.check('500 ultra-condensed 40px "ND Saira"')) this.hudv.s = 0; this.hudv.resize(s); }
  applyLook() { this.root.dataset.film = this.settings.film ? 'on' : 'off'; this.root.dataset.hud = this.settings.hud; }

  /* ---------- building blocks ---------- */
  screenEl(name, label, ...kids) { const e = h('section', { class: 'screen ' + name, 'data-screen': name, 'aria-label': label }, kids.flat()); this.screens[name] = e; return e; }
  mark(cls = '') { // the wordmark, lettered the way a poster's billing block is: tall, narrow, worn by the road
    const id = 'w' + ++uid; return svg(`<svg class="mark ${cls}" viewBox="0 0 660 236" role="img" aria-label="Neon Drift"><defs><filter id="${id}n" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".09 .16" numOctaves="5" seed="21"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  -6 -4 0 0 7.55"/></filter><mask id="${id}"><rect width="660" height="236" filter="url(#${id}n)"/></mask></defs><g mask="url(#${id})"><text transform="translate(2 226) scale(1 2.36)" textLength="652" lengthAdjust="spacingAndGlyphs">NEON DRIFT</text></g></svg>`);
  }
  list(rows, label) { const plate = h('p', { class: 'note' }), nav = h('nav', { class: 'menu', 'aria-label': label }, rows.map((r, i) => h('button', { class: 'row', 'data-i': i, 'data-id': r.id || '', 'data-note': r.note || '', 'data-auto': i === 0 ? '' : null, 'data-big': '', onclick: r.go }, h('b', null, r.en)))); const e = h('div', { class: 'menu-wrap' }, nav, plate); return e; }
  select(b) { const s = b.closest('.menu'); for (const r of s.children) r.classList.toggle('sel', r === b); s.parentNode.querySelector('.note').textContent = typeof b.note === 'function' ? b.note() : b.dataset.note; }
  hints(...l) { return h('footer', { class: 'hints' }, l.map(([kb, pad, t]) => h('span', null, h('i', { class: 'kb' }, kb.map(key)), h('i', { class: 'pad' }, pad.map(k => h('kbd', { class: 'round' }, k))), t))); }
  range(label, o) { const id = 'r' + ++uid, out = h('output', { for: id }), i = h('input', { type: 'range', id, min: o.min ?? 0, max: o.max ?? 1, step: 'any', 'data-step': String(o.step ?? .05) }); const show = () => { out.textContent = (o.fmt || (v => Math.round(v * 100) + '%'))(+i.value); i.style.setProperty('--v', (i.value - i.min) / (i.max - i.min)); }; i.addEventListener('input', () => { show(); o.set(+i.value); }); const e = h('div', { class: 'range ' + (o.cls || '') }, h('label', { for: id }, label), out, i); e.set = v => { i.value = v; show(); }; e.set(o.value ?? 0); return e; }
  seg(label, opts, get, set) { const b = opts.map(([v, t]) => h('button', { 'aria-pressed': 'false', onclick: () => { set(v); r(); } }, t)), r = () => { const g = get(); b.forEach((x, i) => x.setAttribute('aria-pressed', String(opts[i][0] === g))); }; const e = h('div', { class: 'seg', role: 'group', 'aria-label': label }, h('span', { class: 'lbl' }, label), h('div', { class: 'seg-b' }, b)); e.refresh = r; r(); return e; }

  build() {
    const E = this.el, play = mode => () => { this.mode = mode; if (this.maps.length > 1) this.openMaps({ mode }); else this.emit('play', { mode }); };
    E.bars = [h('div', { class: 'bar t', 'aria-hidden': 'true' }), h('div', { class: 'bar b', 'aria-hidden': 'true' })];
    // loading: the title card of the place
    E.loadImg = h('div', { class: 'load-img' }); E.loadJp = ja('', 'load-jp'); E.loadName = h('h1'); E.loadPlace = h('p', { class: 'load-place' }); E.loadL = h('p', { class: 'load-label' }); E.loadBar = h('i'); E.loadMark = h('div', { class: 'load-mark' }, this.mark());
    this.screenEl('loading', 'Loading', E.loadImg, h('div', { class: 'grain' }), E.loadMark, h('div', { class: 'card' }, E.loadJp, E.loadName, E.loadPlace), h('div', { class: 'load-line', role: 'progressbar', 'aria-label': 'Loading' }, E.loadBar), E.loadL);
    // title
    E.carCard = h('div', { class: 'title-car' }); E.here = h('div', { class: 'here' });
    const menu = this.list([{ en: 'Free roam', note: 'No clock and no rivals. Every slide still scores.', go: play('free') }, { en: 'Time attack', note: 'Bank as many points as you can before the clock runs out.', go: play('timeattack') }, { en: 'Race', note: 'Laps of the circuit against AI drivers.', go: play('solo-race') }, { en: 'Multiplayer', id: 'lobby', note: 'Up to eight drivers. Create a room or join a friend.', go: () => this.show('lobby') },
      { en: 'Destinations', id: 'maps', note: '', go: () => this.openMaps({}) }, { en: 'Garage', id: 'garage', note: '', go: () => this.show('garage') }, { en: 'Settings', note: 'Handling, picture, sound and controls.', go: () => this.openSettings() }, { en: 'Credits', note: 'The people whose recordings and type are in this game.', go: () => this.openSettings('credits') }], 'Main menu');
    menu.querySelector('[data-id=maps]').note = () => this.map ? `Parked in ${this.map.name}. ${this.maps.length > 1 ? 'Go somewhere else.' : ''}` : 'Go somewhere else.'; menu.querySelector('[data-id=garage]').note = () => 'Choose a car, then make it yours: paint, wheels, light and dirt.';
    this.screenEl('title', 'Main menu', h('div', { class: 'shade' }), h('div', { class: 'title-l' }, this.mark(), menu), E.here, E.carCard, this.hints([['↑', '↓'], ['↕'], 'Choose'], [['Enter'], ['A'], 'Go']));
    this.buildMaps(); this.buildGarage(); this.buildLobby();
    // hud
    E.chatFeed = h('div', { class: 'feed', role: 'log' }); E.chatIn = h('input', { type: 'text', maxlength: 120, placeholder: 'Message everyone', 'aria-label': 'Chat message', enterkeyhint: 'send' }); E.chatBox = h('div', { class: 'chatbox' }, E.chatIn); this.screens.hud = this.hudv.el; this.hudv.el.append(h('div', { class: 'hud-chat' }, E.chatFeed, E.chatBox));
    // film: the flyover before a run, and replays
    const skip = t => h('button', { class: 'skip', 'data-quiet': '', onclick: () => this.skip() }, h('i', { class: 'kb' }, key('Space')), h('i', { class: 'pad' }, h('kbd', { class: 'round' }, 'A')), t); this.screenEl('intro', 'Introduction', skip('Skip')); this.screenEl('replay', 'Replay', h('p', { class: 'rec' }, 'Replay'), skip('Back to driving'));
    // pause
    this.screenEl('pause', 'Paused', h('div', { class: 'shade deep' }), h('div', { class: 'title-l' }, h('h1', { class: 'head' }, 'Paused'), this.list([{ en: 'Resume', note: 'Back to the road.', go: () => this.emit('resume') }, { en: 'Restart', note: 'Start this run again from the line.', go: () => this.emit('restart') }, { en: 'Photo mode', note: 'Freeze the moment and move the camera.', go: () => this.emit('photo', { action: 'open' }) }, { en: 'Settings', note: 'Handling, picture, sound and controls.', go: () => this.openSettings() }, { en: 'Quit to menu', note: 'Leave this run. Banked bests are kept.', go: () => this.emit('quit') }], 'Paused')), h('aside', { class: 'pause-keys' }, h('h2', null, 'Controls'), this.controls()), this.hints([['Esc'], ['B'], 'Resume']));
    // results: rolled up the left like end credits, the replay runs on behind
    E.resHead = h('h1', { class: 'head' }); E.resBody = h('div', { class: 'res-body' }); this.screenEl('results', 'Results', h('div', { class: 'shade deep' }), h('div', { class: 'res' }, E.resHead, E.resBody, h('div', { class: 'res-act' }, E.again = h('button', { class: 'btn main', 'data-auto': '', 'data-big': '', onclick: () => this.emit('restart') }, 'Run it again'), h('button', { class: 'btn', onclick: () => this.emit('quit') }, 'Main menu'))), this.hints([['Enter'], ['A'], 'Select']));
    // photo
    const ph = (k, l, o) => { const r = this.range(l, { ...o, set: v => this.emit('photo', { key: k, value: v }) }); r.dataset.k = k; return r; };
    E.photo = [ph('fov', 'Zoom', { min: 12, max: 90, step: 2, value: 45, fmt: v => Math.round(v) + '°' }), ph('focus', 'Focus', { min: .5, max: 60, step: .5, value: 6, fmt: v => v.toFixed(1) + ' m' }), ph('blur', 'Background blur', { value: .4 }), ph('exposure', 'Exposure', { min: -2, max: 2, step: .1, value: 0, fmt: v => (v > 0 ? '+' : '') + v.toFixed(1) }), ph('roll', 'Tilt', { min: -30, max: 30, step: 1, value: 0, fmt: v => Math.round(v) + '°' })];
    this.screenEl('photo', 'Photo mode', h('div', { class: 'photo-bar' }, h('div', { class: 'photo-s' }, E.photo), h('button', { class: 'btn main', 'data-auto': '', 'data-quiet': '', onclick: () => this.emit('photo', { action: 'capture' }) }, 'Take photo'), h('button', { class: 'btn', 'data-back': '', onclick: () => this.back() }, 'Done')));
    this.buildSettings(); this.buildCredits();
    E.count = h('div', { class: 'count', 'aria-live': 'assertive' }, h('b')); E.toasts = h('div', { class: 'toasts', role: 'status' }); E.tc = h('div', { class: 'tcard', 'aria-live': 'polite' });
    this.root.append(...E.bars); for (const k in this.screens) { this.screens[k].inert = true; this.root.append(this.screens[k]); } this.root.append(E.tc, E.count, E.toasts);
  }
  controls() { return h('table', { class: 'keys' }, h('thead', null, h('tr', null, ['Action', 'Keyboard', 'Gamepad'].map(t => h('th', { scope: 'col' }, t)))), h('tbody', null, KEYS.map(([a, k, p]) => h('tr', null, h('th', { scope: 'row' }, a), h('td', null, k), h('td', null, p))))); }

  /* ---------- places ---------- */
  buildMaps() {
    const E = this.el; E.mBg = [h('div', { class: 'm-bg' }), h('div', { class: 'm-bg' })]; E.mJp = ja('', 'm-jp'); E.mName = h('h1'); E.mPlace = h('p', { class: 'm-place' }); E.mBest = h('p', { class: 'm-best' }); E.mHead = h('p', { class: 'm-head' }); E.mGo = h('button', { class: 'btn main', 'data-big': '', onclick: () => this.chooseMap(this.pv) }, 'Drive here'); E.mStrip = h('div', { class: 'reel', role: 'group', 'aria-label': 'Destinations' }); E.mCount = h('p', { class: 'm-count' });
    this.screenEl('maps', 'Destinations', E.mBg, h('div', { class: 'grain' }), h('div', { class: 'shade' }), h('div', { class: 'm-foot' }), E.mHead, h('div', { class: 'm-id' }, E.mJp, h('div', null, E.mName, E.mPlace, E.mBest), h('div', { class: 'm-act' }, E.mGo)), E.mStrip, E.mCount, this.hints([['←', '→'], ['↔'], 'Browse'], [['Enter'], ['A'], 'Drive here'], [['Esc'], ['B'], 'Back']));
  }
  /** [{id, name, jp?, place?, color?, img?, env?, best?}] in the order to show. Without img a picture is painted from color and env. */
  setMaps(list = []) {
    this.maps = list.map(m => ({ ...m, pic: null })); const E = this.el; for (const m of this.maps) m.ready = null;
    E.mStrip.replaceChildren(...this.maps.map(m => { const p = h('i', { class: 'pic' }), b = h('button', { class: 'frame', 'data-id': m.id, 'data-big': '', 'aria-label': m.name, onpointerdown: () => { this._was = this.pv; }, onclick: e => { if (e.detail && this._was !== m.id) return this.preview(m.id); this.chooseMap(m.id); } }, p, h('b', null, m.name)); m.tile = p; return b; })); (async list => { for (const m of list) { await new Promise(ok => (window.requestIdleCallback || setTimeout)(ok, { timeout: 900 })); if (this.maps !== list) return; const u = await this.picture(m); m.tile.style.backgroundImage = `url("${u}")`; } })(this.maps);
    E.mStrip.classList.toggle('few', this.maps.length < 6); if (this.map) this.map = this.mapOf(this.map.id); this.drawRoomMap(); return this;
  }
  mapOf(id) { return this.maps.find(m => m.id === id) || (this.map?.id === id ? this.map : { id, name: id ? id[0].toUpperCase() + id.slice(1) : '' }); }
  /** URL of the picture of a place: its own if that loads, a painted one if not. */
  picture(m) { return m.ready ||= (m.img ? attempt(new Image(), [m.img]) : Promise.resolve(null)).then(u => m.pic = u || paintPlace(m)); }
  /** The place that is loaded, or about to be: sets the accent colour, the title card and the "you are here". Emits nothing. */
  setMap(id) {
    const m = this.map = this.mapOf(id), E = this.el, a = accent(m.color); for (const [k, v] of [['--k', a.k], ['--k-ink', a.ink], ['--k-soft', a.soft]]) this.root.style.setProperty(k, v); this.hudv.tint(a.k);
    E.here.replaceChildren(m.jp && m.jp !== m.name ? ja(m.jp) : '', h('b', null, m.name), h('span', { class: 'place' }, m.place || '')); E.loadJp.textContent = m.jp && m.jp !== m.name ? m.jp : ''; E.loadName.textContent = m.name; E.loadPlace.textContent = m.place || ''; E.loadMark.hidden = true; this.screens.loading.classList.add('placed'); E.loadImg.style.backgroundImage = m.pic ? `url("${m.pic}")` : ''; if (this.maps.includes(m)) this.picture(m).then(u => { if (this.map === m) E.loadImg.style.backgroundImage = `url("${u}")`; }); this.drawRoomMap(); const t = document.activeElement; if (t?.classList.contains('row')) this.select(t);
  }
  /** ctx {mode}: before a solo run; {room:true}: the host is choosing; {}: just moving house */
  openMaps(ctx = {}) { this.ctx = ctx; const E = this.el, m = MODES[ctx.mode]; E.mHead.replaceChildren(h('b', null, ctx.room ? 'Room ' + (this.room?.code || '') : m ? m[0] : 'Destinations'), ctx.room ? 'Choose where the room drives' : m ? m[1] : 'Choose a place'); E.mGo.textContent = ctx.room ? 'Take everyone here' : m ? 'Drive here' : 'Go here'; this.show('maps'); }
  preview(id) {
    const m = this.maps.find(x => x.id === id) || this.maps[0], E = this.el; if (!m || this.pv === m.id && this.screens.maps.classList.contains('drawn')) return; this.pv = m.id; this.screens.maps.classList.add('drawn'); const a = accent(m.color); this.screens.maps.style.setProperty('--k', a.k); this.screens.maps.style.setProperty('--k-ink', a.ink);
    E.mJp.textContent = m.jp && m.jp !== m.name ? m.jp : ''; E.mJp.classList.toggle('lat', !native(m.jp)); E.mName.textContent = m.name; E.mPlace.textContent = m.place || ''; const best = m.best ?? this.save.bests?.[m.id]; E.mBest.textContent = typeof best === 'number' && best > 0 ? 'Best run ' + fmtInt(best) : ''; E.mCount.textContent = `${this.maps.indexOf(m) + 1} of ${this.maps.length}`; const id_ = E.mName.closest('.m-id'); id_.classList.remove('in'); void id_.offsetWidth; id_.classList.add('in');
    for (const b of E.mStrip.children) { const on = b.dataset.id === m.id; b.setAttribute('aria-pressed', String(on)); if (on) this.centre(E.mStrip, b); }
    this.picture(m).then(u => { if (this.pv !== m.id) return; const [n, o] = E.mBg; n.style.backgroundImage = `url("${u}")`; n.classList.remove('on'); void n.offsetWidth; n.classList.add('on'); o.classList.remove('on'); this.root.querySelector('.maps').insertBefore(o, n); E.mBg.reverse(); });
  }
  centre(strip, b) { strip.scrollTo({ left: b.offsetLeft - (strip.clientWidth - b.offsetWidth) / 2, behavior: calm() ? 'auto' : 'smooth' }); }
  chooseMap(id) {
    const c = this.ctx || {}, same = this.map?.id === id; if (c.room) { this.show('lobby'); if (!same) this.emit('map', { id, room: true }); return; }
    if (same) { if (c.mode) this.emit('play', { mode: c.mode, map: id }); else this.show('title'); return; } this.setMap(id); this.emit('map', { id, mode: c.mode || null });
  }

  /* ---------- garage ---------- */
  look(id = this.save.car) { return this.save.looks[id] || defaultLook(this.cars.find(c => c.id === id)); }
  /** What the paint shop offers. finishes: names by index; liveries: names by index (0 is none). A car may carry its own `liveries` list or count. */
  setLookOptions({ finishes, liveries } = {}) { if (finishes) this.finishes = finishes; if (liveries) this.liveries = liveries; this.drawOptions(); }
  liveriesOf(c) { const l = c?.liveries ?? this.liveries; return typeof l === 'number' ? Array.from({ length: l + 1 }, (_, i) => i ? 'Livery ' + i : 'None') : (l || []).map((x, i) => x?.name ?? x ?? (i ? 'Livery ' + i : 'None')); }
  drawOptions() { const E = this.el, L = this.liveriesOf(this.cars.find(c => c.id === this.save.car)), pick = (el, names, k) => { const sig = names.join('|'); if (el._sig !== sig) { el._sig = sig; el.lastChild.replaceChildren(...names.map((n, i) => h('button', { 'aria-pressed': 'false', 'data-i': i, onclick: () => this.setLook(k, i) }, n))); } const v = this.look()[k] ?? 0; for (const b of el.lastChild.children) b.setAttribute('aria-pressed', String(+b.dataset.i === v)); }; pick(E.fin, this.finishes, 'finish'); E.liv.hidden = L.length < 2; if (L.length > 1) pick(E.liv, L, 'livery'); }
  buildGarage() {
    const E = this.el; E.gName = h('h1'); E.gJp = ja('', 'g-jp'); E.gRef = h('p', { class: 'g-ref' }); E.gFig = h('dl', { class: 'g-fig' }); E.gStats = {}; E.gCount = h('span', { class: 'g-count' });
    const stat = (k, t) => { const n = h('output'), i = h('i'); E.gStats[k] = v => { n.textContent = v.toFixed(1); i.style.transform = `scaleX(${Math.min(1, v / 10)})`; }; return h('div', { class: 'stat' }, h('span', null, t), n, h('div', { class: 'gauge' }, i)); };
    const sw = (list, k) => { const wrap = h('div', { class: 'sw' }, list.map(([c, n]) => h('button', { class: 'chip' + (c ? '' : ' off'), 'data-c': c, style: c ? `--c:${c}` : null, 'aria-label': n, title: n, onclick: () => this.setLook(k, c || null) }))), inp = h('input', { type: 'color', 'aria-label': 'Custom colour', title: 'Custom colour' }); inp.addEventListener('input', () => this.setLook(k, inp.value)); wrap.append(h('label', { class: 'chip custom' }, inp)); wrap.inp = inp; return wrap; };
    E.sw = { paint: sw(PAINTS, 'paint'), rim: sw(RIMS, 'rim'), glow: sw(GLOWS, 'glow') }; const pills = t => h('div', { class: 'pills', role: 'group', 'aria-label': t }, h('h3', null, t), h('div')); E.fin = pills('Finish'); E.liv = pills('Livery');
    E.dirt = this.range('Dirt', { cls: 'dirt', set: v => this.setLook('dirt', v), fmt: v => v < .04 ? 'Just washed' : v < .3 ? 'Road film' : v < .6 ? 'Salt and brake dust' : v < .85 ? 'Winter commute' : 'Never washed' }); const row = (t, ...k) => h('div', { class: 'shop-row' }, h('h3', null, t), ...k);
    E.strip = h('div', { class: 'strip', role: 'group', 'aria-label': 'Cars' }); E.sort = this.seg('Order by', [['none', 'Line-up'], ['drift', 'Drift'], ['speed', 'Speed'], ['accel', 'Acceleration'], ['handling', 'Handling']], () => this.sortBy, v => { this.sortBy = v; this.drawCars(); });
    this.screenEl('garage', 'Garage', h('div', { class: 'shade' }), h('div', { class: 'shade right' }), h('div', { class: 'm-foot' }), h('div', { class: 'g-id' }, E.gJp, E.gName, E.gRef, E.gFig, h('div', { class: 'g-stats' }, stat('speed', 'Speed'), stat('accel', 'Acceleration'), stat('drift', 'Drift'), stat('handling', 'Handling'))),
      h('aside', { class: 'shop', 'aria-label': 'Paint shop' }, row('Paint', E.sw.paint), E.fin, E.liv, row('Wheels', E.sw.rim), row('Underglow', E.sw.glow), h('div', { class: 'dirtbox' }, E.dirt, h('button', { class: 'btn small', onclick: () => { E.dirt.set(0); this.setLook('dirt', 0); this.sound('wash'); }, 'data-quiet': '' }, 'Wash'))),
      h('div', { class: 'g-bar' }, E.sort, E.gCount), E.strip, h('button', { class: 'btn main g-done', 'data-back': '', onclick: () => this.back() }, 'Done'), this.hints([['Q', 'E'], ['LB', 'RB'], 'Change car'], [['Esc'], ['B'], 'Back'])); this.drawCars();
  }
  get lineup() { const k = this.sortBy, v = c => +(c.stats || c)[k] || 0; return k === 'none' ? this.cars : [...this.cars].sort((a, b) => v(b) - v(a)); }
  /** Replace the list of cars (they may arrive after start-up). */
  setCars(cars) { this.cars = cars; this.drawCars(); this.setGarageCar(this.save.car); }
  drawCars() { const E = this.el, k = this.sortBy, tiles = this._tiles ||= new Map(); E.strip.replaceChildren(...this.lineup.map(c => { let b = tiles.get(c.id); if (!b) { const img = h('img', { src: c.img || `${ROOT_URL}assets/cars/${c.id}.webp`, alt: '', loading: 'lazy', decoding: 'async' }); b = h('button', { class: 'car', 'data-id': c.id, onclick: () => this.pick(c.id) }, ja(c.jp || JP[c.id] || '', 'car-jp'), img, h('b', null, c.name), h('em')); img.addEventListener('error', () => b.classList.add('noimg')); img.addEventListener('load', () => b.classList.remove('noimg')); tiles.set(c.id, b); } b.lastChild.textContent = k === 'none' ? '' : (+(c.stats || c)[k] || 0).toFixed(1); return b; })); const on = E.strip.querySelector('[aria-pressed=true]'); if (on) this.centre(E.strip, on); }
  setLook(k, v) { const l = this.save.looks[this.save.car] ||= this.look(); l[k] = v; this.save.persist(); this.syncLook(); this.emit('look', { ...l }); }
  syncLook() { const l = this.look(), E = this.el; for (const k of ['paint', 'rim', 'glow']) { let hit = false; const cur = (l[k] || '').toLowerCase(); for (const b of E.sw[k].querySelectorAll('button')) { const on = b.dataset.c === cur; hit ||= on; b.setAttribute('aria-pressed', String(on)); } const cu = E.sw[k].querySelector('.custom'); cu.classList.toggle('on', !hit); cu.style.setProperty('--c', hit ? 'transparent' : cur); if (cur) E.sw[k].inp.value = cur; } this.drawOptions(); E.dirt.set(l.dirt ?? 0); }
  /** The player picked a car: update the panel, then tell the game. */
  pick(id) { if (id === this.save.car) return; this.setGarageCar(id); this.emit('car', { id, look: { ...this.look() } }); }
  /** Shows a car's details in the garage. Emits nothing. */
  setGarageCar(id) {
    const c = this.cars.find(x => x.id === id) || this.cars[0]; if (!c) return; const E = this.el, p = c.spec || {}, jp = c.jp || JP[c.id] || '', words = v => typeof v === 'string' && / |\d/.test(v) ? v : ''; this.save.car = c.id; this.save.persist(); E.gName.textContent = c.name; E.gJp.textContent = jp;
    E.gRef.replaceChildren(h('span', null, [words(c.engine) || SPEC[c.id] || CURVE[p.engine] || '', DRIVE[c.drive || p.drive] || ''].filter(Boolean).join(', ')), c.ref ? h('span', null, 'Inspired by the ' + c.ref) : ''); E.gFig.replaceChildren(...[[p.power, 'hp'], [p.mass, 'kg'], [p.redline, 'rpm'], [p.nGears, 'gears']].filter(x => x[0]).map(([v, u]) => h('div', null, h('dd', null, fmtInt(v)), h('dt', null, u)))); const s = c.stats || c; for (const k in E.gStats) E.gStats[k](+s[k] || 0);
    for (const b of E.strip.children) { const on = b.dataset.id === c.id; b.setAttribute('aria-pressed', String(on)); if (on && this.screen === 'garage') this.centre(E.strip, b); } E.gCount.textContent = `${this.lineup.indexOf(c) + 1} of ${this.cars.length}`; this.syncLook(); E.carCard.replaceChildren(jp ? ja(jp) : '', h('b', null, c.name));
  }

  /* ---------- lobby ---------- */
  buildLobby() {
    const E = this.el; E.name = h('input', { type: 'text', maxlength: 16, id: 'nd-name', placeholder: 'Driver', value: this.save.name, autocomplete: 'off', spellcheck: 'false' }); E.name.addEventListener('input', () => { this.save.name = E.name.value.trim(); this.save.persist(); this.emit('name', { name: this.save.name }); }); E.code = h('input', { type: 'text', maxlength: 4, id: 'nd-code', placeholder: 'ABCD', autocomplete: 'off', spellcheck: 'false', class: 'codein' }); E.code.addEventListener('input', () => { E.code.value = E.code.value.toUpperCase().replace(/[^A-Z0-9]/g, ''); E.joinB.disabled = E.code.value.length < 4; });
    const who = () => ({ name: this.save.name || 'Driver', car: this.save.car, look: { ...this.look() }, map: this.map?.id }), join = () => { if (E.code.value.length === 4) { this.busy('Joining ' + E.code.value); this.emit('mp-join', { code: E.code.value, ...who() }); } }; E.code.addEventListener('keydown', e => { if (e.key === 'Enter') join(); }); E.joinB = h('button', { class: 'btn', onclick: join, disabled: true }, 'Join room');
    E.busy = h('p', { class: 'busy', role: 'status' });
    E.entry = h('div', { class: 'mp-entry' }, h('h1', { class: 'head' }, 'Multiplayer'), h('div', { class: 'field' }, h('label', { for: 'nd-name' }, 'Your name'), E.name), h('button', { class: 'btn main wide', 'data-auto': '', 'data-big': '', onclick: () => { this.busy('Looking for a room'); this.emit('mp-quick', who()); } }, 'Quick match'), h('button', { class: 'btn wide', onclick: () => { this.busy('Opening a room'); this.emit('mp-create', who()); } }, 'Create a room'), h('div', { class: 'field join' }, h('label', { for: 'nd-code' }, 'Room code'), E.code, E.joinB), E.busy);
    E.rCode = h('b'); E.copy = h('button', { class: 'btn small', onclick: () => this.copyCode() }, 'Copy code'); E.rows = h('ol', { class: 'grid8' }); E.ping = h('span', { class: 'ping' }); E.ready = h('button', { class: 'btn', 'aria-pressed': 'false', onclick: () => { const me = this.me(), r = !(me?.ready); this.emit('mp-ready', { ready: r }); } }, 'Ready'); E.start = h('button', { class: 'btn main', 'data-big': '', onclick: () => this.emit('mp-start') }, 'Start race'); E.wait = h('p', { class: 'wait' });
    E.lobFeed = h('div', { class: 'lobfeed', role: 'log' }); E.lobIn = h('input', { type: 'text', maxlength: 120, placeholder: 'Message the room', 'aria-label': 'Message the room' }); E.lobIn.addEventListener('keydown', e => { if (e.key === 'Enter') this.sendChat(E.lobIn); });
    E.roomEl = h('div', { class: 'mp-room', hidden: true }, h('div', { class: 'room-l' }, h('header', { class: 'room-h' }, h('div', null, h('span', { class: 'lbl' }, 'Room code'), E.rCode), E.copy, E.ping), E.rows, h('footer', { class: 'room-f' }, E.start, E.ready, h('button', { class: 'btn', 'data-back': '', onclick: () => this.back() }, 'Leave'), E.wait)), h('div', { class: 'room-chat' }, h('h2', null, 'Chat'), E.lobFeed, E.lobIn));
    E.rMap = h('div', { class: 'room-map' }); E.roomEl.lastChild.before(E.rMap); this.screenEl('lobby', 'Multiplayer', h('div', { class: 'shade deep' }), E.entry, E.roomEl, this.hints([['Enter'], ['A'], 'Select'], [['Esc'], ['B'], 'Back']));
  }
  me() { return this.room?.players?.find(p => p.id === this.room.me || p === this.room.me || p.id === this.room.me?.id); }
  busy(t, err) { this.el.busy.textContent = t || ''; this.el.busy.classList.toggle('err', !!err); }
  async copyCode() { const c = this.room?.code; if (!c) return; try { await navigator.clipboard.writeText(c); this.el.copy.textContent = 'Copied'; } catch { this.el.copy.textContent = 'Press Ctrl+C'; const r = document.createRange(); r.selectNodeContents(this.el.rCode); getSelection().removeAllRanges(); getSelection().addRange(r); } clearTimeout(this._cp); this._cp = setTimeout(() => { this.el.copy.textContent = 'Copy code'; }, 1800); }
  /** Pass {code, players, me, isHost, ping, map}; pass null when the room is gone; pass {error:'text'} to show why joining failed. */
  lobby(r) {
    const E = this.el, was = this.room; if (r?.error) { this.busy(r.error, true); return; } this.room = r?.code ? r : null; const on = !!this.room; E.entry.hidden = on; E.roomEl.hidden = !on; if (!on) { this.busy(''); if (was) { E.lobFeed.replaceChildren(); if (this.screen === 'lobby') this.nav.first(); } return; } this.busy('');
    E.rCode.textContent = r.code; E.ping.textContent = r.ping != null ? Math.round(r.ping) + ' ms' : ''; const ps = r.players || [], me = this.me();
    const sig = JSON.stringify([ps.map(p => [p.id, p.name, p.car, p.look?.paint, p.ready, p.loading, p.host ?? p.isHost]), r.isHost, me?.id, r.map]); if (sig !== this._ls) { this._ls = sig; if (r.map) this.roomMap = r.map; this.drawRoomMap();
      E.rows.replaceChildren(...Array.from({ length: 8 }, (_, i) => { const p = ps[i]; if (!p) return h('li', { class: 'empty' }, 'Open'); const c = this.cars.find(x => x.id === p.car); return h('li', { class: p === me ? 'me' : '' }, h('i', { class: 'dot', style: `--c:${p.look?.paint || c?.paint || '#888'}` }), h('b', null, p.name || 'Driver'), h('span', null, c?.name || p.car || ''), h('em', { class: p.ready ? 'ok' : '' }, p.loading ? 'Loading' : (p.host ?? p.isHost) ? 'Host' : p.ready ? 'Ready' : 'Not ready')); }));
      const all = ps.every(p => p.ready || (p.host ?? p.isHost) || (r.isHost && p === me)); const busy = ps.some(p => p.loading); E.start.hidden = !r.isHost; E.start.disabled = busy; E.ready.hidden = !!r.isHost; E.ready.classList.toggle('main', !me?.ready); E.ready.textContent = me?.ready ? 'Not ready' : 'Ready'; E.wait.textContent = busy ? 'Waiting for everyone to arrive.' : r.isHost ? (ps.length < 2 ? 'Share the code to bring friends in.' : all ? 'Everyone is ready.' : 'Some drivers are not ready yet.') : me?.ready ? 'Waiting for the host to start.' : '';
    }
    if (!was && this.screen === 'lobby') this.nav.focus(r.isHost ? E.start : E.ready);
  }
  /** Where the room drives: a still and a name, and for the host a way to change it */
  drawRoomMap() { const E = this.el, r = this.room; if (!E.rMap) return; const m = this.mapOf(this.roomMap || this.map?.id); E.rMap.hidden = !r || !this.maps.length; if (E.rMap.hidden) return; const pic = h('i', { class: 'pic' }); if (this.maps.includes(m)) this.picture(m).then(u => { pic.style.backgroundImage = `url("${u}")`; }); const had = E.rMap.contains(document.activeElement); E.rMap.replaceChildren(pic, h('div', null, m.jp && m.jp !== m.name ? ja(m.jp) : '', h('b', null, m.name), h('p', null, m.place || ''), r.isHost ? h('button', { class: 'btn small', onclick: () => this.openMaps({ room: true }) }, 'Change destination') : '')); if (had) this.nav.focus(E.rMap.querySelector('button') || E.ready); }
  sendChat(inp) { const t = inp.value.trim(); inp.value = ''; if (t) this.emit('chat', { text: t }); }
  /** line: string (system message) or {name, text, color} */
  chat(line) { const sys = typeof line === 'string' || !line.name, mk = () => h('p', { class: sys ? 'sys' : '' }, sys ? '' : h('b', { style: line.color ? `--c:${line.color}` : null }, line.name), sys ? (line.text ?? line) : line.text), E = this.el; for (const f of [E.lobFeed, E.chatFeed]) { const p = mk(); f.append(p); while (f.childElementCount > (f === E.chatFeed ? 5 : 80)) f.firstChild.remove(); f.scrollTop = 1e6; if (f === E.chatFeed) setTimeout(() => p.classList.add('old'), 9000); } }
  openChat() { this.el.chatBox.classList.add('on'); this.hudv.el.inert = false; this.el.chatIn.focus(); } closeChat() { this.el.chatBox.classList.remove('on'); this.el.chatIn.value = ''; this.el.chatIn.blur(); }

  /* ---------- settings ---------- */
  buildSettings() {
    const S = this.settings, set = (k, v) => { S[k] = v; this.save.persist(); this.applyLook(); this.emit('setting', { key: k, value: v }); }, sg = (l, k, o, n) => { const e = this.seg(l, o, () => S[k], v => { set(k, v); if (n) e.lastChild.textContent = n[v]; }); if (n) e.append(h('p', { class: 'help' }, n[S[k]] || '')); return e; }, onoff = [[true, 'On'], [false, 'Off']], r = (l, k) => this.range(l, { value: S[k], set: v => set(k, v) });
    this.screenEl('settings', 'Settings', h('div', { class: 'scrim' }), h('div', { class: 'set' }, h('h1', { class: 'head' }, 'Settings'), h('div', { class: 'set-g' },
      h('div', { class: 'set-c' }, h('h2', null, 'Driving'), sg('Handling', 'assist', [['arcade', 'Arcade'], ['sport', 'Sport'], ['pro', 'Pro']], { arcade: 'The car catches itself. Hold the throttle and steer.', sport: 'Some help holding the angle. Mistakes still cost you.', pro: 'No help. Countersteer and throttle are yours.' }), sg('Speed in', 'units', [['kmh', 'km/h'], ['mph', 'mph']]), sg('Display', 'hud', [['full', 'Full'], ['minimal', 'Minimal']], { full: 'Map, revs, times and score.', minimal: 'Speed and score only.' }), sg('Map', 'minimapRotate', [[true, 'Turns with car'], [false, 'North up']])),
      h('div', { class: 'set-c' }, h('h2', null, 'Picture'), sg('Graphics', 'quality', [['ultra', 'Ultra'], ['high', 'High'], ['medium', 'Medium']]), sg('Film look', 'film', onoff, { true: 'Widescreen bars and grain.', false: 'The full screen, clean.' }), sg('Motion blur', 'motionBlur', onoff), r('Camera shake', 'shake'), h('h2', null, 'Sound'), r('Music', 'music'), r('Engine and effects', 'sfx')),
      h('div', { class: 'set-k' }, h('h2', null, 'Controls'), this.controls())), h('button', { class: 'btn main', 'data-back': '', onclick: () => this.back() }, 'Done'))); this.screens.settings.querySelector('.seg-b button').dataset.auto = '';
  }
  /* ---------- credits ---------- */
  buildCredits() { this.creditFiles = [`${ROOT_URL}assets/audio/CREDITS.md`, `${ROOT_URL}assets/audio/music/CREDITS.md`]; this.screenEl('thanks', 'Credits', h('div', { class: 'scrim' }), h('div', { class: 'set cred' }, h('h1', { class: 'head' }, 'Credits'), this.el.cred = h('div', { class: 'cred-l', tabindex: '0', role: 'region', 'aria-label': 'Credits' }), h('button', { class: 'btn main', 'data-back': '', onclick: () => this.back() }, 'Done'))); }
  /** Credits come from the CREDITS.md files that ship with the assets ("## file" headings over tables of recording | author | licence | source). Shown by role and author; the files carry the full titles. */
  async loadCredits() {
    if (this._cred) return; this._cred = 1; const ROLE = { i4: 'High-revving four', i4b: 'Classic four', i4t: 'Turbo four', i5: 'Turbo five', i6: 'Straight six', i6t: 'Turbo straight six', v6: 'V6', v8: 'V8', v8f: 'Flat-plane V8', v10: 'V10', v12: 'V12', f4: 'Flat four', f6: 'Flat six', rotary: 'Rotary', city: 'City', rain: 'Rain', coast: 'Coast', forest: 'Forest', mountain: 'Mountain', snow: 'Snow', desert: 'Desert' }, G = { Engines: {}, 'Tyres and metal': {}, Places: {}, Music: {} };
    const base = import.meta.env?.BASE_URL ?? '/', files = [];
    for (const f of this.creditFiles) { try {
      const t = await (await fetch(base + f)).text(); if (!t.startsWith('#')) continue; files.push(base + f); let role = '', g = '', col = {};
      for (const l of t.split('\n')) {
        const m = l.match(/^## (.+)/); if (m) { const n = m[1].trim(), b = n.match(/^bed_(\w+)/), fx = /^fx\./.test(n), e = n.match(/^(\w+)\.flac/); g = /music/.test(f) ? 'Music' : b ? 'Places' : fx ? 'Tyres and metal' : 'Engines'; role = b ? ROLE[b[1]] || b[1] : fx ? 'Recordings' : e ? ROLE[e[1]] || e[1] : n; continue; }
        if (!g || !/^\| *[^-| ]/.test(l)) continue; const c = l.split('|').map(x => x.trim()), at = c.indexOf('Author'); if (at > 0) { col = { who: at, lic: c.indexOf('Licence'), src: c.indexOf('Source'), row: c.indexOf('Instrument') }; continue; } // the header row says which column is which
        const who = c[col.who], lic = (c[col.lic] || '').replace(/,? *https?:\S+/, '').replace(/;.*/, '').replace(/^samples /, ''), u = c[col.src]?.match(/https?:[^\s,)]+/)?.[0]; if (!who) continue; if (col.row > 0) role = c[col.row].replace(/ \(.*\)$/, '').replace(/^(.{44}[^,]*),.*$/, '$1 and more');
        const R = G[g][role] ??= new Map(), k = who + lic; if (!R.has(k)) R.set(k, { who, lic, urls: new Set() }); if (u) R.get(k).urls.add(u);
      } } catch { /* a missing file has nobody to thank */ } }
    const link = (u, t) => h('a', { href: u, target: '_blank', rel: 'noopener noreferrer' }, t), one = ([role, who, lic, u]) => [role, [h('p', null, h('b', null, who), h('small', null, lic, link(u, 'source')))]], ofl = n => [n, [h('p', null, h('b', null, 'The ' + n + ' project authors'), h('small', null, 'SIL Open Font License 1.1'))]], sec = (t, rows) => h('section', null, h('h2', null, t), ...rows.map(([a, b]) => h('div', { class: 'cred-r' }, h('span', null, a), h('div', null, ...b))));
    this.el.cred.replaceChildren(...Object.entries(G).filter(([, r]) => Object.keys(r).length).map(([t, r]) => sec(t, Object.entries(r).map(([role, R]) => [role, [...R.values()].map(q => h('p', null, h('b', null, q.who.replace(' (YouTube)', '')), h('small', null, q.lic, ...[...q.urls].slice(0, 8).map((u, i, a) => link(u, a.length > 1 ? `${i ? '' : 'sources '}${i + 1}` : 'source')))))]))),
      sec('People', [['Walks and gestures', '100STYLE: Ian Mason, Sebastian Starke, Taku Komura', 'CC BY 4.0, cut, looped and retargeted', 'https://zenodo.org/records/8127870'], ['Walks', 'CMU Graphics Lab Motion Capture Database, mocap.cs.cmu.edu', 'Free to use, created with funding from NSF EIA-0196217', 'http://mocap.cs.cmu.edu/'], ['Bodies', 'MakeHuman and MPFB2 projects', 'CC0 1.0', 'https://github.com/makehumancommunity/makehuman']].map(one)),
      sec('Scanned surfaces', [['Stone, bark, plaster and leaves', 'Poly Haven', 'CC0 1.0', 'https://polyhaven.com/license'], ['Leaves, moss and gravel', 'ambientCG', 'CC0 1.0', 'https://docs.ambientcg.com/license/']].map(one)),
      sec('Type', ['Saira', 'Overpass', 'Shippori Mincho'].map(ofl)), h('p', { class: 'cred-n' }, 'All recordings were cut, filtered and re-timed for the game. Full titles and licences: ', ...files.map((f, i) => link(f, i ? 'music' : 'sound'))));
  }
  openSettings(which = 'settings') { if (which === 'credits') { which = 'thanks'; this.loadCredits(); } this._ret = document.activeElement; this.modal = this.screens[which]; if (this.screens[this.screen]) this.screens[this.screen].inert = true; this.modal.classList.add('on'); this.root.classList.add('modal'); this.modal.inert = false; this.nav.focus(this.modal.querySelector('.seg-b [aria-pressed=true], [data-back]')); if (which === 'thanks') this.el.cred.scrollTop = 0; }
  closeSettings() { const m = this.modal; if (!m) return; m.classList.remove('on'); this.root.classList.remove('modal'); m.inert = true; this.modal = null; if (this.screens[this.screen] && this.screen !== 'hud') this.screens[this.screen].inert = false; this.nav.focus(this._ret); }

  /* ---------- film ---------- */
  /** Letterbox closes to 2.39:1 and the display steps back; false opens it again. */
  cinema(on) { this.root.classList.toggle('cine', !!on); }
  /** {title, sub?, jp?, place?, time? seconds}; null takes it away. Resolves when it has gone. If the title is a known place its line is added. */
  titleCard(o) {
    const e = this.el.tc; clearTimeout(this._tc); this._tcDone?.(); this._tcDone = null; if (!o) { e.classList.remove('on'); return Promise.resolve(); } const m = this.maps.find(x => x.name === o.title), jp = o.jp ?? (native(o.sub) ? o.sub : m?.jp !== m?.name ? m?.jp : ''), sub = o.place ?? (native(o.sub) || o.sub === o.title || o.sub === m?.jp ? m?.place : o.sub);
    e.replaceChildren(jp ? ja(jp, native(jp) ? '' : 'lat') : '', h('b', null, o.title || ''), sub ? h('span', { class: 'sub' }, sub) : ''); e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); this.sound('title'); return new Promise(ok => { this._tcDone = ok; this._tc = setTimeout(() => { e.classList.remove('on'); this._tcDone = null; ok(); }, (o.time ?? 3.2) * 1000); });
  }
  /** Shows the replay overlay; onSkip is called once when the player has seen enough. replay(null) hides it. The screen 'replay' may also be shown with show(). */
  replay(o) { this._skip = o?.onSkip || null; if (o && this.screen !== 'replay') this.show('replay'); }
  /** Leave the intro or the replay: calls the replay's onSkip, else emits 'skip' {screen}. */
  skip() { const f = this._skip; this._skip = null; this.sound('ui-back'); if (f) f(); else this.emit('skip', { screen: this.screen }); }

  /** The title of the piece that has just begun, small and brief. Takes the score's detail {title} or a string. */
  nowPlaying(d) { const title = d?.title ?? d; if (!title) return; const e = this.el.np ??= this.root.appendChild(h('div', { class: 'np', 'aria-hidden': 'true' })); clearTimeout(this._np); e.replaceChildren(h('i'), h('span', null, title)); e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); this._np = setTimeout(() => e.classList.remove('on'), 5200); }

  /* ---------- flow ---------- */
  show(name, opts) {
    if (name === 'settings' || name === 'credits') return this.openSettings(name); if (!this.screens[name]) name = 'hud'; if (this.modal) this.closeSettings(); if (name === this.screen) return; const from = this.screen, E = this.el; this.screen = name; this._evt = window.event; if (from) this.closeChat(); if (name !== 'replay') this._skip = null;
    for (const k in this.screens) { const on = k === name; this.screens[k].classList.toggle('on', on); this.screens[k].inert = !on; } this.root.dataset.screen = name; if (this.el.toasts.childElementCount && name === 'loading') E.toasts.replaceChildren();
    if (name === 'hud' || name === 'intro' || name === 'replay') { this.hudv.last = 0; if (document.activeElement !== document.body) document.activeElement?.blur?.(); }
    else if (name === 'maps') { this.screens.maps.classList.remove('drawn'); const id = this.ctx?.room ? this.roomMap : this.map?.id; this.preview(id); this.nav.focus(E.mStrip.querySelector('[aria-pressed=true]')); }
    else if (name !== 'loading') { const T = i => this.screens.title.querySelector(`[data-id="${i}"]`), back = name === 'title' && { garage: 'garage', lobby: 'lobby', maps: 'maps' }[from]; if (name === 'garage') { const b = E.strip.querySelector('[aria-pressed=true]'); this.nav.focus(b); if (b) this.centre(E.strip, b); } else if (back && !(from === 'maps' && this.ctx?.mode)) this.nav.focus(T(back)); else if (name === 'title' && from === 'maps') this.nav.focus(this.screens.title.querySelectorAll('.row')[['free', 'timeattack', 'solo-race'].indexOf(this.ctx.mode)]); else if (name === 'lobby' && this.room) this.nav.focus(this.room.isHost ? E.start.disabled ? E.rMap.querySelector('button') : E.start : E.ready); else this.nav.first(); }
    if (name === 'garage') for (const i of E.strip.querySelectorAll('.noimg img')) i.src = i.src.split('?')[0] + '?r=' + Date.now(); // thumbnails may have been rendered since
    this.emit('screen', { name, from });
  }
  back() { if (this.modal) { this.sound('ui-back'); return this.closeSettings(); } const s = this.screen; if (s === 'garage' || s === 'maps') { this.sound('ui-back'); this.show(this.room && (s === 'garage' || this.ctx?.room) ? 'lobby' : 'title'); } else if (s === 'lobby') { this.sound('ui-back'); this.emit('mp-leave'); if (this.room) this.lobby(null); else this.show('title'); } else if (s === 'pause') this.emit('resume'); else if (s === 'photo') { this.emit('photo', { action: 'close' }); this.emit('resume'); } else if (s === 'results') this.emit('quit'); }
  shoulder(d) { if (this.modal) return; if (this.screen === 'maps') { const n = this.maps.length, i = this.maps.findIndex(m => m.id === this.pv); this.nav.focus(this.el.mStrip.children[(i + d + n) % n]); return this.sound('ui'); } if (this.screen !== 'garage') return; const l = this.lineup, i = l.findIndex(c => c.id === this.save.car), n = l.length; if (n) { this.pick(l[(i + d + n) % n].id); this.sound('ui'); const b = this.el.strip.querySelector('[aria-pressed=true]'); if (document.activeElement?.closest?.('.strip')) this.nav.focus(b); } }
  onKey(e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (this.film) { if (this._skip && !e.repeat && ['Space', 'Enter'].includes(e.code)) { e.preventDefault(); e.stopImmediatePropagation(); this.skip(); } return; } // Esc, V and the intro's own keys belong to the game
    if (this.screen === 'hud' && !this.modal) { // the game owns every other key while driving
      const open = document.activeElement === this.el.chatIn; if (open) { e.stopPropagation(); if (e.code === 'Enter') { this.sendChat(this.el.chatIn); this.closeChat(); e.preventDefault(); } else if (e.code === 'Escape') { this.closeChat(); e.preventDefault(); e.stopImmediatePropagation(); } } else if (e.code === 'Enter' && !e.repeat) { this.openChat(); e.preventDefault(); e.stopPropagation(); } return;
    }
    if (!this.menu || (this._evt && e === this._evt)) return; if (this.screen === 'photo' && /^(Key[WASDQE])$/.test(e.code)) return; // free camera
    if (this.nav.key(e)) { e.preventDefault(); e.stopImmediatePropagation(); } else if (!this.root.contains(e.target) && !(this.screen === 'photo' && e.code === 'KeyP')) e.stopPropagation();
  }
  setLoading(p, label) { const v = Math.max(0, Math.min(1, p > 1 ? p / 100 : p || 0)), E = this.el; E.loadBar.style.transform = `scaleX(${v})`; E.loadBar.parentNode.setAttribute('aria-valuenow', Math.round(v * 100)); if (label != null && !(this.map && (label === this.map.place || label === this.map.name))) E.loadL.textContent = label; }

  hud(s) { this.hudv.update(s, performance.now()); }
  driftEvent(ev) { this.hudv.driftEvent(ev); }
  setMinimap(d) { this.hudv.setCity(d); }
  minimap(me, others) { this.hudv.minimap(me, others); }
  nameTags(l) { this.hudv.nameTags(l); }
  countdown(n) {
    const c = this.el.count, b = c.firstChild, go = n === 'GO' || n === 0; clearTimeout(this._ct); if (n == null) { c.className = 'count'; return; } b.textContent = go ? 'Go' : n; c.className = 'count'; void c.offsetWidth; c.className = 'count on' + (go ? ' go' : ''); this._ct = setTimeout(() => { c.className = 'count'; }, go ? 900 : 1100);
  }
  toast(t) { if (this.screen === 'lobby' && !this.room && this.el.busy.textContent) return this.busy(String(t), true); const e = h('p', null, String(t)); this.el.toasts.append(e); while (this.el.toasts.childElementCount > 3) this.el.toasts.firstChild.remove(); setTimeout(() => { e.classList.add('out'); setTimeout(() => e.remove(), 300); }, 3600); }
  /** rows: [{pos,name,car,time,best,score,you}] in finishing order; opts {title, again: label or false}. Columns with no data are left out. */
  results(rows = [], o = {}) {
    const E = this.el, you = rows.find(r => r.you || r.me), carN = r => this.cars.find(c => c.id === r.car)?.name ?? r.car ?? ''; E.again.hidden = o.again === false; E.again.textContent = o.again || 'Run it again'; const title = o.title || (rows.length < 2 ? 'Run complete' : you ? (p => p === 1 ? 'You won' : `You finished ${p}${['th', 'st', 'nd', 'rd'][p % 10 > 3 || (p > 10 && p < 14) ? 0 : p % 10]}`)(you.pos ?? rows.indexOf(you) + 1) : 'Results'); E.resHead.replaceChildren(title, this.map ? h('span', null, this.map.name) : '');
    if (rows.length === 1) { const r = rows[0], pts = r.score != null, nb = r.best != null && (pts ? r.score > r.best : r.time < r.best), l = [['Best single drift', r.bestDrift != null ? fmtInt(r.bestDrift) : null], [nb ? 'Previous best' : 'Your best', r.best != null ? (pts ? fmtInt(r.best) : fmtTime(r.best)) : null], ['Longest combo', r.combo != null ? '×' + r.combo : null], ['Car', carN(r) || null], ...(o.lines || [])]; E.resBody.replaceChildren(r.stars != null ? h('div', { class: 'stars', role: 'img', 'aria-label': `${r.stars} of 3 stars` }, [0, 1, 2].map(i => { const s = star(); s.setAttribute('class', i < r.stars ? 'lit' : ''); s.style.setProperty('--i', i + 2); return s; })) : '', h('p', { class: 'res-big' }, pts ? fmtInt(r.score) : fmtTime(r.time), pts ? h('small', null, 'points') : ''), nb ? h('p', { class: 'newbest' }, 'New personal best') : '', h('dl', { class: 'credits' }, l.filter(x => x[1] != null).map(([a, b], i) => h('div', { style: `--i:${i + 3}` }, h('dt', null, a), h('dd', null, b))))); return; }
    const lead = rows[0]?.time; E.resBody.replaceChildren(h('ol', { class: 'cast' }, rows.map((r, i) => h('li', { class: r === you ? 'you' : '', style: `--i:${i}` }, h('i', null, r.dnf ? 'Out' : r.pos ?? i + 1), h('div', null, h('b', null, r.name), h('span', null, [carN(r), r.score != null ? fmtInt(r.score) + ' drift points' : null, r.best ?? r.bestLap ? 'best lap ' + fmtTime(r.best ?? r.bestLap) : null].filter(Boolean).join(', '))), h('em', null, r.time == null ? '' : i && lead != null ? '+' + ((r.time - lead) / 1000).toFixed(3) : fmtTime(r.time))))));
  }
}
