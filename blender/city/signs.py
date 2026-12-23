"""Sign designer: a shop + a free rectangle -> panel (procedural face in the shader), lettering (distance-field quads) and real neon tubes."""
import math, colorsys, random, numpy as np
import lexicon as LX
from glyphs import Atlas, SETS, WORD, ICONS
AT = Atlas()
PAN, GLY, TUB, LOG = [], [], [], []
FILL = set('sake lantern fish flame leaf cat moon star bottle pad ghost die coin drop cross pill tooth eye shirt book owl record bolt radio shoe apple clock24 pen globe hand gear tyre film mask koi umbrella heart sakura arrow fuji crown hen'.split())
SMALL = set('ゃゅょっァィゥェォャュョッ')
# glyph styles / panel patterns / modes understood by the shaders
INK, LIT, TUBE, TUBE2, STROKE, CHANNEL, LED, PAINT, SCRIPT = range(9)
FLAT, LINE, LINE2, BANDS, GRADV, GRADH, DIAG, RAYS, WAVES, CHECK, WOOD, METAL, BULBS, ASA, DOTS, SPLIT, TUBES, TIN, DISC, CLOTH, BLOCKL, GRID, SCALE, BRUSHED = range(24)
OK, DEAD, FLICKER, HALF, BLINK, PULSE, CHASE = range(7)
def hsv(h, s, v): return '#%02x%02x%02x' % tuple(int(255*x+.5) for x in colorsys.hsv_to_rgb(h % 1, min(1, s), min(1, v)))
def rgb(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
def lum(h): r, g, b = [(x/255)**2.2 for x in rgb(h)]; return .2126*r+.7152*g+.0722*b
HUES = dict(warm=[.0, .03, .06, .10, .98], hot=[.0, .02, .97, .05, .12], cool=[.52, .56, .60, .64, .47], pastel=[.92, .95, .08, .45, .55, .13], brown=[.06, .08, .10, .04], night=[.78, .83, .9, .62, .5, .95], candy=[.86, .92, .75, .52, .14, .33], clinic=[.36, .58, .45, .62, .5], fresh=[.33, .38, .0, .12, .28, .58], gold=[.12, .13, .10, .0, .78], steel=[.55, .58, .04, .12, .6], any=[i/12 for i in range(12)])
DH = dict(core=[.9, .83, .55, .52, .76], market=[.03, .06, .0, .11, .09], harbour=[.47, .5, .08, .55, .45], biz=[.6, .57, .63, .92, .55], danchi=[.09, .12, .0, .38, .05], soi=[.4, .36, .92, .12, .3, .45])
def scheme(look, D, rr, kind=None):
    """-> kind, bg, bg2, ink, ink2, panel emission, glyph emission, style, pattern"""
    h = rr.choice(HUES[look]+HUES[look]+DH[D])+rr.uniform(-.022, .022); h2 = rr.choice(DH[D]+HUES[look])+rr.uniform(-.02, .02); 
    kind = kind or rr.choices(['light', 'colour', 'neon', 'channel', 'paint', 'led', 'cloth'], dict(core=[14, 26, 34, 14, 3, 7, 2], market=[18, 30, 22, 6, 13, 2, 9], harbour=[18, 26, 12, 14, 28, 2, 0], biz=[24, 14, 12, 40, 3, 5, 2], danchi=[34, 28, 12, 6, 17, 1, 2], soi=[16, 34, 26, 4, 10, 8, 2])[D])[0]
    if kind == 'light': bg = hsv(h if rr.random() < .5 else .11, rr.uniform(.02, .2), rr.uniform(.9, 1)); ink = hsv(h, rr.uniform(.75, 1), rr.uniform(.25, .72)) if rr.random() < .8 else '#171310'; bg2 = hsv(h2, .85, .7); return kind, bg, bg2, ink, bg2, rr.uniform(.85, 1.35), 1.0, INK, rr.choice([TUBES, TUBES, FLAT, LINE, BANDS, BLOCKL, LINE2, SPLIT, DIAG, GRADH])
    if kind == 'colour':
        bg = hsv(h, rr.uniform(.75, 1), rr.uniform(.45, .95)); y = lum(bg) > .42; ink = '#14100c' if y else rr.choice(['#ffffff', '#fff4d0', hsv(h+.5, .15, 1), '#ffe14a']); bg2 = hsv(h+rr.choice([.06, -.07, .5, .12]), .9, rr.uniform(.35, .9)); return kind, bg, bg2, ink, bg2 if not y else '#ffffff', rr.uniform(1., 1.6), 1.5, rr.choice([INK, INK, STROKE]), rr.choice([FLAT, TUBES, LINE, LINE2, BANDS, GRADV, GRADH, DIAG, RAYS, WAVES, CHECK, DOTS, ASA, SPLIT, BULBS, SCALE])
    if kind == 'neon': bg = hsv(h+.5, rr.uniform(.2, .7), rr.uniform(.03, .12)); ink = hsv(h, rr.uniform(.72, 1), 1); return kind, bg, hsv(h2, .9, 1), ink, hsv(h2, rr.uniform(.6, 1), 1), .0, rr.uniform(5, 7.5), rr.choice([TUBE, TUBE, TUBE2, SCRIPT]), rr.choice([METAL, FLAT, GRID, BRUSHED, LINE, BULBS, WOOD, BRUSHED])
    if kind == 'channel': bg = hsv(h, rr.uniform(0, .4), rr.uniform(.05, .3)); ink = rr.choice(['#ffffff', '#fff1dc', '#e8f4ff', hsv(h, .55, 1), hsv(h, .9, 1)]); return kind, bg, hsv(h2, .7, .5), ink, hsv(h, .3, .4), 0., rr.uniform(2.2, 3.6), CHANNEL, rr.choice([BRUSHED, FLAT, METAL, WOOD, GRID, BRUSHED])
    if kind == 'led': return kind, '#050506', '#101010', hsv(rr.choice([0, .02, .1, .33, .5, .6, h]), .95, 1), hsv(h2, .9, 1), 0., rr.uniform(3, 4.5), LED, FLAT
    if kind == 'cloth': bg = rr.choice(['#7a1410', '#16305a', '#2a2622', '#e8dcc0', '#3a1c4a', '#1c4a36', '#b8860b']); return kind, bg, bg, '#f6ead0' if lum(bg) < .4 else '#231a14', '#000000', 0., 0., PAINT, CLOTH
    dk = rr.random() < .5; bg = hsv(h, rr.uniform(.35, .9), rr.uniform(.12, .4)) if dk else hsv(h, rr.uniform(.05, .35), rr.uniform(.6, .9)); return kind, bg, hsv(h2, .7, .5), '#f2e8d4' if dk else hsv(h2, .8, .3), '#000000', 0., .0, PAINT, rr.choice([TIN, WOOD, TIN, FLAT, LINE, BANDS, LINE2, SPLIT])
class Pl:
    """placement plane: centre, right, up, normal"""
    __slots__ = ('o', 'r', 'u', 'n', 'ck')
    def __init__(s, o, r, n, ck, u=(0, 1, 0)): s.o, s.r, s.n, s.u, s.ck = np.array(o, float), np.array(r, float), np.array(n, float), np.array(u, float), ck
    def p(s, a, b, c=0): return s.o+s.r*a+s.u*b+s.n*c
def panel(pl, x, y, w, h, bg, bg2, e, pat, rr, radius=0., mode=OK, wear=None, c=0.):
    PAN.append(([pl.p(x-w/2, y-h/2, c), pl.p(x+w/2, y-h/2, c), pl.p(x+w/2, y+h/2, c), pl.p(x-w/2, y+h/2, c)], pl.n, rgb(bg), min(255, int(e*40)), pat, int(255*(rr.random()**2*.9 if wear is None else wear)), rr.randrange(256), w, h, rgb(bg2), radius, mode, pl.ck))
def width(k, t, sp=0.):
    if k in WORD or k in ('icon', 'fill'): return AT.adv(k, t)
    return sum(AT.adv(k, ch) for ch in t)+sp*max(0, len(t)-1)
def quad(pl, k, t, x, y, size, ink, ink2, style, e, mode, seed, c, rot=0, sqx=1.):
    """glyph with its origin (baseline start) at x, y; rot=1: lying on its side for vertical setting"""
    if k not in WORD and t == ' ': return
    AT.need(k, t); GLY.append((pl, k, t, x, y, size, rgb(ink), rgb(ink2), style, e, mode, seed, c, rot, sqx))
def hero(pl, k, t, x, y, size, ink, mode, c, seed, r=1.):
    if t == ' ': return
    AT.need(k, t, True); TUB.append((pl, k, t, x, y, size, rgb(ink), mode, c, seed, r))
def run(pl, k, t, cx, cy, size, maxw, st, rr, sp=0., tube=False, align=0):
    """one horizontal line, optically centred on (cx, cy)"""
    ink, ink2, style, e, mode, c = st; L = [t] if k in WORD or k in ('icon', 'fill') else list(t); W = width(k, t, sp); sq = 1.
    if W*size > maxw: s2 = maxw/W; sq = max(.72, s2/size); size = s2/sq if sq > .72 else s2/.72; size = min(size, maxw/(W*sq))
    bx = [AT.box(k, q) for q in L if q != ' ']; y0, y1 = min(b[1] for b in bx), max(b[3] for b in bx); x = cx-W*size*sq/2 if align == 0 else cx if align < 0 else cx-W*size*sq; y = cy-(y0+y1)/2*size; seed = rr.randrange(256); bad = rr.randrange(len(L)) if mode == HALF and len(L) > 1 else -1
    for i, q in enumerate(L):
        m = (DEAD if rr.random() < .6 else FLICKER) if i == bad else OK if bad >= 0 else mode
        if k in ('icon', 'fill'): ox = x+.56*size*sq
        else: ox = x
        if tube: hero(pl, k, q, ox, y, size, ink if style != TUBE2 or i % 2 == 0 else ink2, m, c, seed); 
        else: quad(pl, k, q, ox, y, size, ink, ink2, style, e, m, seed, c, 0, sq)
        x += (AT.adv(k, q)+sp)*size*sq
    return W*size*sq, size
def column(pl, k, t, cx, y1, y0, size, maxw, st, rr, tube=False):
    """vertical setting between y1 (top) and y0"""
    ink, ink2, style, e, mode, c = st; t = [q for q in t if q != ' ']; n = len(t); H = y1-y0; seed = rr.randrange(256); size = min(size, maxw/1.0, H/(n*.98)); step = min(H/n, size*1.3); top = (y1+y0)/2+step*n/2; bad = rr.randrange(n) if mode == HALF else -1
    for i, q in enumerate(t):
        yc = top-(i+.5)*step; b = AT.box(k, q); rot = q in 'ー〜-…'; m = DEAD if i == bad else OK if bad >= 0 else mode; dx = dy = 0
        if q in SMALL: dx, dy = .1*size, .1*size
        if rot: x, y = cx-(b[1]+b[3])/2*size, yc+(b[0]+b[2])/2*size
        else: x, y = cx-(b[0]+b[2])/2*size+dx, yc-(.38*size if ord(q) > 0x2000 else (b[1]+b[3])/2*size)+dy
        if tube and not rot: hero(pl, k, q, x, y, size, ink if style != TUBE2 or i % 2 == 0 else ink2, m, c, seed)
        else: quad(pl, k, q, x, y, size, ink, ink2, TUBE if tube else style, 6. if tube else e, m, seed, c, 1 if rot else 0)
    return size
def fonts(lang, rr, heavy=True): 
    S = SETS[lang]; return rr.choice(S[rr.choices(['bold', 'serif', 'round', 'hand', 'thin'], [40, 24, 14, 14, 4 if heavy else 30])[0]])
SM = dict(jp=['g6'], cn=['cg'], kr=['k9'], en=['di', 'fm'], th=['th'])
def fault(rr, p=1.): return rr.choices([OK, HALF, FLICKER, DEAD, PULSE], [88+4*(1-p), 4*p, 3.5*p, 2.5*p, 2])[0]
def case(s, k, rr): return s.upper() if s.isascii() and k not in WORD and rr.random() < .55 else s
def log(pl, text, art, D, size, kind): LOG.append((round(float(pl.o[0]), 1), round(float(pl.o[1]), 1), round(float(pl.o[2]), 1), round(float(pl.n[0]), 2), round(float(pl.n[2]), 2), text, art, D, round(size, 2), kind))
def sub(S): return LX.sub(S['lang'], S['trade'])
def horizontal(pl, w, h, S, D, rr, kind=None, tube=False, c=.02, dim=1., body=True, off=False):
    """a fascia or box sign face; returns (mean colour, brightness, scheme)"""
    k0 = kind; kind, bg, bg2, ink, ink2, pe, ge, style, pat = scheme(S['look'], D, rr, kind); mode = DEAD if off else fault(rr); pe *= dim
    if off: pe, ge = pe*.0, 0.; style = PAINT if style in (INK, STROKE) else style
    if style == INK and pe > 0: ge = pe*1.02
    if style == STROKE and pe > 0: ge = pe*1.2
    if body: panel(pl, 0, 0, w, h, bg, bg2, pe, pat, rr, rr.choice([0, 0, 0, h*.18]) if not tube else h*.14, FLICKER if mode == FLICKER and pe > 0 else DEAD if off else OK)
    lang = S['lang']; f = fonts(lang, rr); T = S['text']; small = sub(S); f2 = rr.choice(SM[lang]); m = OK if pe > 0 and not off else mode; st = (ink, ink2, style, ge, m, c); s2 = (ink2 if style in (TUBE, TUBE2, SCRIPT) else ink, ink2, SCRIPT if style in (TUBE, TUBE2, SCRIPT) else style if style not in (STROKE,) else INK, ge*(.8 if style != INK else 1), OK if not off else DEAD, c)
    if style == TUBE and f in ('g3', 'g1', 'ml', 'k4', 'fm', 'savoye', 'party', 'snell', 'brush', 'tz', 'ky'): st = (ink, ink2, SCRIPT, ge, m, c)
    asp = w/h; a, b, n = S['pre'], S['post'], S['name']; t = case(T, f, rr); ic = rr.choice(S['icons']); ik = 'fill' if ic in FILL and style not in (TUBE, TUBE2, SCRIPT) else 'icon'; r = rr.random(); H = h*.62; dx = 0; mw = w*.92
    if pat == BLOCKL: 
        run(pl, ik, ic, -w/2+h*.5, 0, h*.72, h, ('#ffffff' if lum(bg2) < .5 else '#111111', ink2, INK, ge, OK, c), rr); dx, mw = h*.5, w-h*1.25
    elif r < .30 and asp > 3.2: run(pl, ik, ic, -w/2+h*.62, 0, h*.78, h, st if style != STROKE else s2, rr); dx, mw = h*.5, w-h*1.35
    elif r < .38 and asp > 4.6: [run(pl, ik, ic, s*(w/2-h*.6), 0, h*.7, h, s2, rr) for s in (-1, 1)]; mw = w-h*2.6
    q = rr.random()
    if q < .30 and (a or b) and mw > h*2.4 and lang != 'en':            # trade small and stacked, name large
        lab = a or b; lw = min(mw*.3, h*.34*max(1, math.ceil(len(lab)/2)))+h*.1; left = bool(a); half = -(-len(lab)//2); two = len(lab) > 2 and lang in ('jp', 'cn'); xs = dx+(-1 if left else 1)*(mw/2-lw/2)
        if two: [run(pl, f2, u, xs, yy, h*.31, lw, s2, rr) for u, yy in ((lab[:half], h*.19), (lab[half:], -h*.19))]
        else: run(pl, f2, lab, xs, 0, h*.4, lw, s2, rr)
        run(pl, f, case(n, f, rr), dx+(1 if left else -1)*lw/2, 0, H*1.08, mw-lw-h*.15, st, rr, 0, tube)
    elif q < .55 and h > .5:                                              # headline with a small line under it
        run(pl, f, t, dx, h*.12, H*.88, mw, st, rr, rr.choice([0, 0, .08]), tube); run(pl, f2, small, dx, -h*.32, h*.2, mw*.8, s2, rr, .06)
    elif q < .68 and mw > h*3.4:                                          # name, then two small lines at the end
        sw = h*1.1; run(pl, f, t, dx-sw/2, 0, H, mw-sw-h*.1, st, rr, 0, tube); [run(pl, f2, sub(S), dx+mw/2-sw/2, yy, h*.24, sw, s2, rr) for yy in (h*.17, -h*.17)]
    else: run(pl, f, t, dx, 0, H*1.05, mw, st, rr, rr.choice([0, 0, .05, .14]) if len(t) < 9 else 0, tube)
    log(pl, T, f'{kind}/{pat}/{f}', D, h, 'h'); col = bg if pe > 0 else ink; return col, min(1, (pe if pe > 0 else ge*.16)*(.35+lum(col)*.8)) if not off else 0, kind
def vertical(pl, w, h, S, D, rr, kind=None, tube=False, c=.02, twin=None, dim=1.):
    """blade / banner face. twin: second plane that gets the identical face (other side of the blade)"""
    kind, bg, bg2, ink, ink2, pe, ge, style, pat = scheme(S['look'], D, rr, kind); pat = {BLOCKL: SPLIT, GRADH: GRADV, RAYS: FLAT}.get(pat, pat); mode = fault(rr); pe *= dim; ge = pe*1.02 if style == INK and pe > 0 else pe*1.2 if style == STROKE and pe > 0 else ge; lang = S['lang']; state = rr.getstate(); col = bg if pe > 0 else ink; big = rr.random() < .35; rad = rr.choice([0, 0, w*.2, w*.5]) if kind != 'cloth' else 0
    for face in (pl, twin) if twin else (pl,):
        rr.setstate(state); n0 = len(TUB); panel(face, 0, 0, w, h, bg, bg2, pe, pat, rr, rad, FLICKER if mode == FLICKER and pe > 0 else OK); f = fonts(lang, rr); m = OK if pe > 0 else mode; st = (ink, ink2, style, ge, m, c); s2 = (ink2 if style in (TUBE, TUBE2, SCRIPT) else ink, ink2, SCRIPT if style in (TUBE, TUBE2, SCRIPT) else INK if style == STROKE else style, ge*.85 if style != INK else ge, OK, c); top, bot = h/2-w*.12-rad*.4, -h/2+w*.12+rad*.4; t = S['text'] if not big or len(S['name']) < 2 else S['name']; ic = rr.choice(S['icons']); ik = 'fill' if ic in FILL and style not in (TUBE, TUBE2, SCRIPT) else 'icon'
        if style == TUBE and f in ('g3', 'g1', 'ml', 'k4', 'fm', 'savoye', 'party', 'snell', 'brush', 'tz', 'ky'): st = (ink, ink2, SCRIPT, ge, m, c)
        if rr.random() < .5 or lang in ('en', 'th'): run(face, ik, ic, 0, top-w*.42, w*.78, w*.9, s2, rr); top -= w*.88
        if rr.random() < .35: run(face, rr.choice(SM[lang]), sub(S), 0, bot+w*.13, w*.24, w*.86, s2, rr); bot += w*.3
        if lang in ('jp', 'cn', 'kr'):
            a, b, nm = S['pre'], S['post'], S['name']
            if a and not big and rr.random() < .45 and len(a) <= 4 and lang != 'kr' and top-bot > w*2.2: run(face, rr.choice(SM[lang]), a, 0, top-w*.2, w*.36, w*.86, s2, rr); top -= w*.42; t = nm+b
            column(face, f, t, 0, top, bot, w*.86, w*.88, st, rr, tube and face is pl)
        else:                                                           # turned on its side, reading downwards
            tt = case(t, f, rr); q = Pl(face.p(0, (top+bot)/2), -face.u, face.n, face.ck, face.r); run(q, f, tt, 0, 0, w*.78, (top-bot)*.97, st, rr, .02 if f not in WORD else 0)
    log(pl, t if not big else S['name'], f'{kind}/{pat}/{f}', D, h, 'v'); return col, min(1, (pe if pe > 0 else ge*.16)*(.35+lum(col)*.8)), kind
def chip(pl, w, h, S, D, rr, twin=None, round_=False):
    """small projecting box: pictogram or one character, never the same drawing in the same colours"""
    kind, bg, bg2, ink, ink2, pe, ge, style, pat = scheme(S['look'], D, rr, rr.choice(['light', 'colour', 'colour', 'neon', 'channel'])); ge = pe*1.1 if pe > 0 else ge; style = INK if style == STROKE else style; ic = rr.choice(S['icons'] if rr.random() < .6 else ICONS); ik = 'fill' if ic in FILL and style not in (TUBE, TUBE2, SCRIPT) else 'icon'; state = rr.getstate(); pat = {BLOCKL: LINE, SPLIT: LINE2, BANDS: FLAT}.get(pat, pat)
    for face in (pl, twin) if twin else (pl,):
        rr.setstate(state); panel(face, 0, 0, w, h, bg, bg2, pe, pat, rr, w/2 if round_ else rr.choice([0, w*.16])); q = rr.random(); s2 = (ink, ink2, SCRIPT if style in (TUBE, TUBE2) else style, ge, OK, .015)
        if q < .7: run(face, ik, ic, 0, 0 if h < w*1.2 else h*.12, w*.8, w*.9, s2, rr)
        else: ch = S['name'][0] if S['lang'] in ('jp', 'cn', 'kr') else S['name'][0].upper(); run(face, fonts(S['lang'] if S['lang'] != 'th' else 'th', rr), ch, 0, 0, w*.68, w*.8, (ink, ink2, style, ge, OK, .015), rr)
        if h > w*1.2: run(face, rr.choice(SM[S['lang']]), sub(S), 0, -h*.36, w*.2, w*.86, s2, rr)
    log(pl, '', f'chip/{ic if q < .7 else ch}/{bg}', D, w, 'c'); return (bg if pe > 0 else ink), min(1, pe*.7+.2*(pe == 0))
def poster(pl, w, h, D, rr, e=0., c=.004, wear=None):
    """event bill, notice or advert: full-bleed pattern, oversized drawing, title set across or down"""
    r = rr.random(); h0 = rr.random(); dark = rr.random() < .45; bg = hsv(h0, rr.uniform(.3, .95), rr.uniform(.1, .4)) if dark else hsv(h0, rr.uniform(.05, .85), rr.uniform(.7, 1)); bg2 = hsv(h0+rr.choice([.08, .5, .33, -.12]), rr.uniform(.4, 1), rr.uniform(.4, 1)); ink = '#fff6e0' if lum(bg) < .3 else rr.choice(['#15110f', hsv(h0+.5, .9, .3), '#7a0f10', '#0a2a5a']); ink3 = bg2 if abs(lum(bg2)-lum(bg)) > .15 else ink
    panel(pl, 0, 0, w, h, bg, bg2, e, rr.choice([FLAT, RAYS, WAVES, DOTS, GRADV, DIAG, ASA, SPLIT, LINE, BANDS, SCALE, GRID, CHECK]), rr, 0, OK, rr.uniform(.2, .9) if wear is None else wear); st = lambda i: (i, bg2, INK if e else PAINT, e, OK, c)
    ic = rr.choice(ICONS); run(pl, 'fill' if ic in FILL and rr.random() < .7 else 'icon', ic, rr.uniform(-.12, .12)*w, h*rr.uniform(-.02, .16), w*rr.uniform(.85, 1.5), 9, st(ink3), rr); lang = rr.choices(['jp', 'en', 'kr', 'cn'], dict(soi=[3, 2, 5, 2], biz=[6, 4, 1, 1], harbour=[6, 3, 1, 1]).get(D, [8, 2, 1, 1]))[0]
    if lang == 'jp': t = rr.choice(LX.POSTER) if rr.random() < .7 else rr.choice(LX.P_MISC); t2 = rr.choice(LX.P_WHEN)
    elif lang == 'en': t = (LX.name('en', None)).upper(); t2 = rr.choice(['LIVE', 'tonight', 'one night only', 'TOUR', 'lost cat', 'open call', 'room to let', 'matinee'])
    else: s = LX.name(lang, None); t = s+dict(kr=' 콘서트', cn='音樂會')[lang] if rr.random() < .6 else s; t2 = dict(kr='이번 주말', cn='今晚八時')[lang]
    f = fonts(lang, rr)
    if lang in ('jp', 'cn') and rr.random() < .5: column(pl, f, t, w*rr.choice([-.3, .3]), h*.46, -h*.3, w*.34, w*.4, st(ink), rr)
    else: run(pl, f, t, 0, h*rr.choice([-.27, .36, -.27]), w*.34, w*.9, st(ink), rr)
    run(pl, rr.choice(SM[lang]), t2, 0, -h*.42, w*.12, w*.8, st(ink), rr); log(pl, t if w > .8 else '', f'poster/{ic}/{bg}', D, h, 'p')
def mural(pl, w, h, D, rr):
    """painted gable: layered giant drawings in a restricted palette, sun-bleached"""
    h0 = rr.choice(DH[D])+rr.uniform(-.04, .04); bg = hsv(h0, .55, .34); bg2 = hsv(h0+.09, .6, .62); panel(pl, 0, 0, w, h, bg, bg2, 0, rr.choice([WAVES, RAYS, SCALE, GRADV, DIAG, ASA]), rr, 0, OK, .75); pal = [hsv(h0+.5, .55, .8), '#f0e2c4', hsv(h0+.42, .75, .55), hsv(h0-.12, .7, .75), '#1a1416']; big = rr.choice(['koi', 'cat', 'dragon', 'crab', 'bird', 'octopus', 'owl', 'fuji', 'sakura', 'mask', 'lips', 'rocket', 'umbrella', 'moon', 'hand', 'fish']); s = min(w*1.25, h*.9)
    [run(pl, 'fill' if b in FILL else 'icon', b, x, y, z, 99, (cc, '#000000', PAINT, 0., OK, .006+.002*i), rr) for i, (b, x, y, z, cc) in enumerate([(rr.choice(['sun', 'moon', 'sakura', 'spiral']), w*rr.uniform(-.25, .25), h*.26, s*.55, pal[2]), (big, w*.03, -h*.03, s*1.04, pal[4]), (big, 0, 0, s, pal[0])]+[(rr.choice(['sakura', 'leaf', 'star', 'wave', 'heart', 'bubble']), rr.uniform(-.4, .4)*w, rr.uniform(-.42, .4)*h, s*rr.uniform(.12, .26), rr.choice(pal[1:4])) for _ in range(5)])]
    log(pl, '', f'mural/{big}/{bg}', D, h, 'm')
