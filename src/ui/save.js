// Persistent player state. The same object is mutated by the UI and read by the game.
const KEY = 'neon-drift';
export const DEFAULT_SETTINGS = { quality: 'ultra', music: .7, sfx: .9, shake: .6, motionBlur: true, units: 'kmh', minimapRotate: true, assist: 'sport', film: true, hud: 'full' };
export function loadSave() {
  let s = {}; try { s = JSON.parse(localStorage.getItem(KEY)) || {}; } catch { /* private mode or corrupt: start fresh */ }
  return normalise(s, true);
}
export function normalise(s, own) {
  s.car ??= 'seiryu'; s.name ??= ''; s.looks ??= {}; s.bests ??= {}; s.settings ??= {}; for (const k in DEFAULT_SETTINGS) s.settings[k] ??= DEFAULT_SETTINGS[k];
  if (typeof s.persist !== 'function') Object.defineProperty(s, 'persist', { enumerable: false, configurable: true, writable: true, value() {} }); // caller-supplied saves are stored by the game
  if (own) { let t = 0; Object.defineProperty(s, 'persist', { enumerable: false, value() { clearTimeout(t); t = setTimeout(() => { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* storage unavailable */ } }, 150); } }); }
  return s;
}
const GLOW = { seiryu: '#00e5ff', hayate: '#ff2d87', kage: '#a64dff', stutt: '#19ffb0', stallion: '#ff2020', brawler: '#8a2be2', toro: '#ff6a00' }; // same factory looks as src/main.js
export const defaultLook = c => ({ paint: c?.paint || '#1b4fd6', rim: c?.rim || '#b9bcc2', finish: 1, glow: GLOW[c?.id] ?? null, dirt: .5, livery: 0 });
