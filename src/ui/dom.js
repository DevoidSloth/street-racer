export function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  if (attrs) for (const k in attrs) { const v = attrs[k]; if (v == null || v === false) continue; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k === 'class') e.className = v; else if (k === 'style') e.style.cssText = v; else if (k in e && typeof v !== 'string' && k !== 'list') e[k] = v; else e.setAttribute(k, v === true ? '' : v); }
  for (const c of kids.flat()) if (c != null && c !== false) e.append(c); return e;
}
export function svg(markup) { const t = document.createElement('template'); t.innerHTML = markup.trim(); return t.content.firstChild; }
/** milliseconds -> m:ss.sss */
export const fmtTime = (ms, d = 3) => { if (ms == null || !isFinite(ms)) return '–:––'; const t = d ? ms / 1000 : Math.ceil(ms / 1000), m = Math.floor(t / 60), s = t - m * 60; return m + ':' + (s < 10 ? '0' : '') + s.toFixed(d); };
export const fmtInt = n => Math.round(n || 0).toLocaleString('en-US');
/** Digits pre-rasterised once per size, then blitted: no text shaping or string building per frame. */
export class Digits {
  constructor(font, px, fill, { ls = 0, chars = '0123456789' } = {}) {
    this.font = font; this.comma = chars.indexOf(','); const c = this.c = document.createElement('canvas'), x = c.getContext('2d'); x.font = font; this.px = px; const w = this.w = Math.ceil(Math.max(...[...chars].map(d => x.measureText(d).width))) + ls; const pad = this.pad = Math.ceil(px * .25); this.H = Math.ceil(px * 1.2);
    c.width = (w + pad * 2) * chars.length; c.height = this.H; x.font = font; x.textAlign = 'center'; x.textBaseline = 'alphabetic'; x.fillStyle = fill; x.shadowColor = 'rgba(0,0,0,.75)'; x.shadowBlur = px * .1;
    for (let i = 0; i < chars.length; i++) x.fillText(chars[i], i * (w + pad * 2) + pad + w / 2, px * .95);
  }
  one(ctx, i, x, base) { const s = this.w + this.pad * 2; ctx.drawImage(this.c, i * s, 0, s, this.H, x - this.pad, base - this.px * .95, s, this.H); }
  /** draws a non-negative integer right-aligned at x; returns the left edge */
  right(ctx, n, x, base, group = 0) { n = Math.max(0, Math.round(n)); let k = 0; do { x -= this.w; if (group && k && k % 3 === 0) { if (this.comma > 0) this.one(ctx, this.comma, x + (this.w - group) / 2, base); x -= group; } this.one(ctx, n % 10, x, base); n = Math.floor(n / 10); k++; } while (n > 0); return x; }
  width(n, group = 0) { n = Math.max(0, Math.round(n)); let k = 1; while (n >= 10) { n = Math.floor(n / 10); k++; } return k * this.w + Math.floor((k - 1) / 3) * group; }
}
