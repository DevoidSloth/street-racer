// Wire format shared by the server and the browser client (src/net.js imports it, so no Node APIs here).
export const PROTOCOL = 1;
export const MAX_PLAYERS = 8;
export const STATE_HZ = 30;
export const MAX_MSG = 4096;
export const CODE_ALPHABET = 'BCDFGHJKMNPQRTVWXZ'; // no vowels, no I/L/O, no S
export const CODE_RE = new RegExp(`^[${CODE_ALPHABET}]{4}$`);
// Cars and maps are checked by shape, not against a list, so new ones need no server change. Clients fall back for ids they lack.
export const ID_RE = /^[a-z][a-z0-9_-]{1,23}$/;
export const isId = v => typeof v === 'string' && ID_RE.test(v);
export const DEFAULT_CAR = 'seiryu', DEFAULT_MAP = 'shinko';
export const DEFAULT_LOOK = { paint: '#1a6bff', finish: 1, rim: '#c0c4cc', glow: null, dirt: 0.2, livery: 0 };
export const MAX_SCORE = 1e9;

// Binary packet types
export const T_STATE = 1; // client: u8 type, f64 time, BODY
export const T_SNAP = 2;  // server: u8 type, u8 count, f64 serverTime, count * (u8 id, i16 age in 0.1 ms, BODY)
export const BODY = 32;
export const STATE_SIZE = 9 + BODY;
export const SNAP_HEAD = 10;
export const SNAP_ENTRY = 3 + BODY;
// Extension 1 (hello/welcome carry x:1 when both ends have it): one more byte per body, the high byte of a 24-bit height,
// so mountains work (+-16 km instead of +-65 m). Peers without it keep getting the 32-byte body with the height clamped.
export const EXT = 1;
export const T_STATE2 = 3, T_SNAP2 = 4;
export const BODY2 = BODY + 1;
export const STATE_SIZE2 = 9 + BODY2;
export const SNAP_ENTRY2 = 3 + BODY2;

const TAU = Math.PI * 2;
const q = (v, scale, lo, hi) => {
  v = Math.round(v * scale);
  return v > lo ? (v < hi ? v : hi) : v <= lo ? lo : 0; // NaN -> 0
};
const i24 = (dv, o, v) => { dv.setInt16(o, v >> 8, true); dv.setUint8(o + 2, v & 255); };
const r24 = (dv, o) => dv.getInt16(o, true) * 256 + dv.getUint8(o + 2);

export function newState() {
  return { t: 0, x: 0, y: 0, z: 0, h: 0, vx: 0, vz: 0, slip: 0, steerAngle: 0, pitch: 0, roll: 0, rpm: 0, throttle: 0, brake: 0,
    skid: [0, 0, 0, 0], omegaF: 0, omegaR: 0, nitro: 0, gear: 0, nitroActive: false, handbrake: false, drifting: false, tp: 0, score: 0 };
}

export function writeBody(dv, o, s, ext) {
  i24(dv, o, q(s.x, 500, -8388607, 8388607));      // 2 mm, +-16 km
  i24(dv, o + 3, q(s.z, 500, -8388607, 8388607));
  if (ext) { const y = q(s.y, 500, -8388607, 8388607); dv.setUint16(o + 6, y & 65535, true); dv.setInt8(o + 32, y >> 16); }
  else dv.setInt16(o + 6, q(s.y, 500, -32767, 32767), true);
  const h = Number.isFinite(s.h) ? s.h : 0;
  dv.setUint16(o + 8, Math.round((h / TAU - Math.floor(h / TAU)) * 65536) & 65535, true);
  dv.setInt16(o + 10, q(s.vx, 200, -32767, 32767), true); // 5 mm/s
  dv.setInt16(o + 12, q(s.vz, 200, -32767, 32767), true);
  dv.setInt8(o + 14, q(s.slip, 127 / Math.PI, -127, 127));
  dv.setInt8(o + 15, q(s.steerAngle, 127, -127, 127));
  dv.setInt8(o + 16, q(s.pitch, 254, -127, 127));
  dv.setInt8(o + 17, q(s.roll, 254, -127, 127));
  dv.setUint8(o + 18, q(s.rpm, 1 / 50, 0, 255));
  dv.setUint8(o + 19, q(s.throttle, 15, 0, 15) << 4 | q(s.brake, 15, 0, 15));
  const k = s.skid;
  dv.setUint8(o + 20, q(k[0], 15, 0, 15) << 4 | q(k[1], 15, 0, 15));
  dv.setUint8(o + 21, q(k[2], 15, 0, 15) << 4 | q(k[3], 15, 0, 15));
  dv.setInt16(o + 22, q(s.omegaF, 50, -32767, 32767), true);
  dv.setInt16(o + 24, q(s.omegaR, 50, -32767, 32767), true);
  dv.setUint8(o + 26, q(s.nitro, 255, 0, 255));
  dv.setUint8(o + 27, q(s.gear + 1, 1, 0, 15) << 4 | (s.nitroActive ? 1 : 0) | (s.handbrake ? 2 : 0) | (s.drifting ? 4 : 0) | (s.tp & 1 ? 8 : 0));
  dv.setUint32(o + 28, q(s.score, 1, 0, MAX_SCORE), true);
}

export function readBody(dv, o, s, ext) {
  s.x = r24(dv, o) / 500; s.z = r24(dv, o + 3) / 500; s.y = (ext ? dv.getInt8(o + 32) * 65536 + dv.getUint16(o + 6, true) : dv.getInt16(o + 6, true)) / 500;
  s.h = dv.getUint16(o + 8, true) / 65536 * TAU;
  if (s.h > Math.PI) s.h -= TAU;
  s.vx = dv.getInt16(o + 10, true) / 200; s.vz = dv.getInt16(o + 12, true) / 200;
  s.slip = dv.getInt8(o + 14) / 127 * Math.PI;
  s.steerAngle = dv.getInt8(o + 15) / 127;
  s.pitch = dv.getInt8(o + 16) / 254; s.roll = dv.getInt8(o + 17) / 254;
  s.rpm = dv.getUint8(o + 18) * 50;
  let b = dv.getUint8(o + 19); s.throttle = (b >> 4) / 15; s.brake = (b & 15) / 15;
  b = dv.getUint8(o + 20); s.skid[0] = (b >> 4) / 15; s.skid[1] = (b & 15) / 15;
  b = dv.getUint8(o + 21); s.skid[2] = (b >> 4) / 15; s.skid[3] = (b & 15) / 15;
  s.omegaF = dv.getInt16(o + 22, true) / 50; s.omegaR = dv.getInt16(o + 24, true) / 50;
  s.nitro = dv.getUint8(o + 26) / 255;
  b = dv.getUint8(o + 27);
  s.gear = (b >> 4) - 1; s.nitroActive = !!(b & 1); s.handbrake = !!(b & 2); s.drifting = !!(b & 4); s.tp = b >> 3 & 1;
  s.score = dv.getUint32(o + 28, true);
  return s;
}

const clean = (v, max) => typeof v !== 'string' ? '' :
  [...v.slice(0, max * 8).normalize('NFKC').replace(/[\p{Z}\s]+/gu, ' ').replace(/\p{C}/gu, '').replace(/(\p{M}{2})\p{M}+/gu, '$1').trim()].slice(0, max).join('').trim();
export const cleanName = v => clean(typeof v === 'string' ? v.replace(/[<>&"'`]/g, '') : v, 16);
export const cleanChat = v => clean(v, 140);

const hex = (v, d) => typeof v === 'string' && /^#[0-9a-f]{6}$/i.test(v) ? v.toLowerCase() : d;
/** Merge an untrusted partial look over a known-good base. */
export function cleanLook(v, base = DEFAULT_LOOK) {
  if (!v || typeof v !== 'object') return { ...base };
  return {
    paint: hex(v.paint, base.paint),
    finish: Number.isInteger(v.finish) && v.finish >= 0 && v.finish <= 31 ? v.finish : base.finish,
    rim: hex(v.rim, base.rim),
    glow: v.glow === null ? null : hex(v.glow, base.glow),
    livery: Number.isInteger(v.livery) && v.livery >= 0 && v.livery <= 255 ? v.livery : base.livery ?? 0,
    dirt: typeof v.dirt === 'number' && Number.isFinite(v.dirt) ? Math.round(Math.min(1, Math.max(0, v.dirt)) * 100) / 100 : base.dirt,
  };
}
