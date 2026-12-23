"""Stage: assembles buildings, streets and lights -> city.glb, placements in city.json, light volume."""
import json, os, sys, math, random
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from glb import GLB; from net import *
OUT = os.environ.get('CITY_OUT') or os.path.join(HERE, 'work/next/assets'); WORK = os.path.join(HERE, 'work')
L = json.load(open(WORK+'/layout.json')); base = json.load(open(WORK+'/city_base.json')); Z = np.load(WORK+'/raster.npz'); RD = Z['RD']; INFO = json.load(open(WORK+'/lib.json')); H2 = SIZE/2
CONC, PLAST, TILE, BRICK, CORR, SHUT, PANEL, STONE, ROOF, PAVE, KERB, RUST, GRAT, WOOD, TACT, LEAF, PLAIN = range(17)
R = random.Random(11); CH = 8; CS = SIZE/CH
def chunk(x, z): return int(min(CH-1, max(0, (x+H2)//CS)))+CH*int(min(CH-1, max(0, (z+H2)//CS)))
LOW = False                                      # infill towers: upper floors only, no hand-made clutter
# ---------------- material registry
MATS = []; MID = {}
def hexc(h): return tuple(int(h[i:i+2], 16) for i in (1, 3, 5))
def M(layer, col='#ffffff', e=0, rough=128, flag=0):
    k = (layer, col, e, rough, flag)
    if k not in MID: MID[k] = len(MATS); MATS.append((*hexc(col), min(255, int(e*16)), layer, rough, flag))
    return MID[k]
boxes, wins, quads, sgn, place, lights, WM = [], [], [], [], [], [], []
MU = {}                                          # tyre-kicking statistics for the repetition check
F_, R_, L_, T_, B_, K_ = 1, 2, 4, 8, 16, 32; SIDES = F_|R_|L_; ALL = 63
class Fr:                                        # facade frame: origin (x, z), u to the viewer's right, f out of the wall
    def __init__(s, o, f, W, ck=None): s.o = np.array(o, float); s.f = np.array(f, float); s.u = np.array([f[1], -f[0]], float); s.W = W; s.t = (*s.o, *s.u, *s.f); s.ck = chunk(*s.o) if ck is None else ck; s.used = []
    def free(s, u0, u1, y0, y1, take=True):
        if any(u0 < b and u1 > a and y0 < d and y1 > c for a, b, c, d in s.used): return False
        if take: s.used.append((u0, u1, y0, y1))
        return True
    def p(s, u, v): return s.o+s.u*u+s.f*v
    def yaw(s): return math.atan2(s.f[0], s.f[1])
    def box(s, u0, u1, y0, y1, v0, v1, m, fc=SIDES|T_|B_): 
        if y1 > 13 and v1-v0 < 1.6: fc &= ~T_            # never seen from the street
        if y0 < 1.2: fc &= ~B_
        if LOW and (y1 < 9 or not fc): return
        if u1 > u0 and y1 > y0: boxes.append((*s.t, u0, u1, y0, y1, v0, v1, m, fc, s.ck))
    def win(s, u0, u1, y0, y1, v, nu, ny, style, seed, lit=.6, tint=0):
        q = random.Random(int(seed)//6); m = tint if isinstance(tint, tuple) else (q.randrange(256), q.randrange(256), q.randrange(256), q.randrange(256)); wins.append((*s.t, u0, u1, y0, y1, v, nu, ny, style, int(seed)*7 % 4093, lit, len(WM), s.ck)); WM.append(m)
    def quad(s, P, m, two=False):
        Q = [(*(s.o+s.u*u+s.f*v), y) for u, y, v in P]; quads.append((Q, m, s.ck)); 
        if two: quads.append((Q[::-1], m, s.ck))
    def put(s, n, u, y, v, sc=1., col=None, col2=None, turn=0, fl=0):
        if LOW and n in ('ac', 'laundry', 'dish'): return
        q = s.p(u, v); place.append((n, q[0], y, q[1], s.yaw()+turn, sc, col, col2, fl))
    def light(s, u, y, v, col, i, r, kind): q = s.p(u, v); lights.append(dict(x=round(q[0], 2), y=round(y, 2), z=round(q[1], 2), color=col, intensity=round(i, 2), range=round(r, 1), kind=kind))
def mean_(a):
    c = ((a/255)**2.2).reshape(-1, 3).mean(0); lum = c.max()+1e-6; q = np.clip((c/lum)**1.25, 0, 1); return '#%02x%02x%02x' % tuple(int(255*x**(1/2.2)) for x in q)
CUR = None
# ---------------- occupancy heights: find blocked walls
HN = 640; HC = SIZE/HN; HM = np.zeros((HN, HN), np.float32); gg = grid(HN)
for l in L['lots']:
    c = np.array([l['x'], l['z']]); u = np.array([l['ux'], l['uz']]); f = np.array([l['fx'], l['fz']]); m = c-f*l['d']/2; r = math.hypot(l['w'], l['d'])/2+1; a = np.clip(((m-r+H2)/HC).astype(int), 0, HN); b = np.clip(((m+r+H2)/HC+1).astype(int), 0, HN); g = gg[a[1]:b[1], a[0]:b[0]]-m
    k = (np.abs(g@u) < l['w']/2+.3) & (np.abs(g@f) < l['d']/2+.3); HM[a[1]:b[1], a[0]:b[0]][k] = np.maximum(HM[a[1]:b[1], a[0]:b[0]][k], l['h'])
def at(A, p, n, c): i = np.clip(((np.asarray(p)+H2)/c).astype(int), 0, n-1); return A[i[..., 1], i[..., 0]]
def blocked(F):
    t = np.linspace(-.44, .44, 7); return float(min(max(at(HM, F.p(x*F.W, v), HN, HC) for v in (1.3, 2.1)) for x in t))
def street(F, m=8.): return float(at(RD, F.p(0, 1.5), N, CELL)) < m
# ---------------- building parts
FCACHE = {}
def frames(c, u, f, w, d):
    k = (*np.round(c, 3), *np.round(u, 4), round(w, 3), round(d, 3))
    if k not in FCACHE: FCACHE[k] = frames_(c, u, f, w, d)
    return FCACHE[k]
def frames_(c, u, f, w, d):
    ck = chunk(*(c-f*d/2)); return [Fr(c, f, w, ck), Fr(c+u*w/2-f*d/2, u, d, ck), Fr(c-f*d, -f, w, ck), Fr(c-u*w/2-f*d/2, -u, d, ck)]
def inset(c, u, f, w, d, a, b=None): b = a if b is None else b; return c-f*a, u, f, w-2*b, d-2*a
def facade(F, y0, y1, cw, fh, ow, oh, sill, dep, mp, ms, style, seed, lit, po=0., lo=0., tint=0, edge=None):
    W = F.W; nu = max(1, round(W/cw)); ny = max(1, round((y1-y0)/fh)); cw = W/nu; fh = (y1-y0)/ny; pw = max(.12, cw-ow*cw); top = fh*(1-oh)-sill*fh; sl = sill*fh
    F.win(-W/2+.02, W/2-.02, y0, y1, -dep, nu, ny, style, seed, lit, tint)
    for i in range(nu+1):
        x = -W/2+i*cw; e = edge or pw; a, b = (x, x+e/2+.05) if i == 0 else (x-e/2-.05, x) if i == nu else (x-pw/2, x+pw/2); F.box(a, b, y0, y1, -dep, po, mp, SIDES)
    for j in range(ny+1): a = max(y0, y0+j*fh-top); b = min(y1, y0+j*fh+sl); F.box(-W/2, W/2, a, b, -dep, lo, ms, F_|T_|B_)
    if not LOW and y0 < 26 and street(F): oddbays(F, y0, nu, ny, cw, fh, ow, dep, random.Random(int(seed)*13+5))
    return nu, ny, cw, fh
def oddbays(F, y0, nu, ny, cw, fh, ow, dep, rr):
    W = F.W; D = CUR['dist']
    for j in range(min(ny, 9)):
        y = y0+j*fh
        if rr.random() < .13 and W > 6 and nu > 2:      # a tenant's name, one letter to a window
            S = LX.shop(D, short=True); L_ = [q for q in S['text'] if q != ' '][:nu]; k0 = rr.randint(0, nu-len(L_)); f = SG.fonts(S['lang'] if S['lang'] != 'th' else 'th', rr); ink = rr.choice(['#ffffff', '#ffe14a', '#ff4a3a', '#7ae0ff', '#9affc0', '#ffb0d8'])
            for i, q in enumerate(L_): SG.run(plane(F, -W/2+(k0+i+.5)*cw, y+fh*.5, -dep+.02), f, q, 0, 0, min(cw*ow, fh)*.62, cw*ow*.8, (ink, '#111111', SG.LIT, 1.1, SG.OK, 0.), rr)
            SG.log(plane(F, 0, y+fh*.5, 0), S['text'], 'winletters/'+ink, D, fh*.5, 'w'); continue
        for i in range(nu):
            t = rr.random(); a, b = -W/2+(i+.5-ow*.5)*cw, -W/2+(i+.5+ow*.5)*cw
            if t < .022: F.box(a, b, y+fh*.15, y+fh*.85, -dep, -dep+.05, M(rr.choice([PANEL, WOOD, CORR]), rr.choice(WALLC[D])), F_)
            elif t < .045: F.box(a+.05, b-.05, y+fh*.2, y+fh*.28, -dep, .45, M(WOOD, '#8a6a4a'), SIDES|T_|B_); F.box(a+.1, b-.1, y+fh*.28, y+fh*rr.uniform(.36, .5), .02, .42, M(LEAF, rr.choice(['#ffffff', '#d0ffb0', '#ffd0c0'])), SIDES|T_)
            elif t < .065: F.quad([(a-.1, y+fh*.68, .7), (b+.1, y+fh*.68, .7), (b+.1, y+fh*.95, .02), (a-.1, y+fh*.95, .02)], M(PLAIN, rr.choice(['#1a4a3a', '#7a2a1a', '#c8b890', '#20304a']), 0, 190), True)
def wall(F, y0, y1, m): F.box(-F.W/2, F.W/2, y0, y1, -.3, 0, m, F_)
# ---------------- signs, posters, billboards
import lexicon as LX, signs as SG
from scipy.spatial import cKDTree
CIRC = np.array(base['circuit']['points'], float)[:, :2]; KC = cKDTree(CIRC); ALLR = np.vstack([CIRC]+[np.array(r['points'], float)[:, :2] for r in base['roads']]); KR = cKDTree(ALLR)
ROOMC = [mean_(np.asarray(Image.open(WORK+f'/room_{i:02d}.png').convert('RGB').resize((64, 64))).astype(float)) for i in range(32)]
PAL = dict(core=['#ff1f8f', '#12c8ff', '#9a4bff'], market=['#ff7a14', '#ff2010', '#ffc46a'], harbour=['#14e0c4', '#d8f4ff', '#ff9a3c'], biz=['#4f9dff', '#dfeeff', '#ff2f8a'], danchi=['#ff9a3a', '#ff2a2a', '#7dffb0'], soi=['#24ff8a', '#ff3f98', '#ffb03a'])
# stone, plaster and metal colours each district is built from
WALLC = dict(core=['#4a4e5c', '#5a5f68', '#8d9298', '#b9b4b8', '#3c4050', '#6a5a70', '#c9c4cc'], market=['#c8b090', '#a8785a', '#b8968a', '#8a5a48', '#d8c8a8', '#7a6a5a', '#c49a70'], harbour=['#9ab0b4', '#7a98a0', '#b8b0a0', '#8a9aa0', '#c0c4c4', '#a07a60'], biz=['#d8dce0', '#b0b8c0', '#8a949e', '#e8e4da', '#5c646c', '#c8c0b4'], danchi=['#d8d0bc', '#c4ccc8', '#ccb8a8', '#b8c4b0', '#d8c0a0', '#a8b0b8', '#c8a898'], soi=['#8ab0a0', '#c8a878', '#a8c0b0', '#d0a090', '#90a890', '#b8a0b0', '#d8c088'])
SCREENS = []                                     # (lights index list, plane, w, h, e, district)
def plane(F, u, y, v, side=0): p = F.p(u, v); n = F.f if not side else F.u*side; return SG.Pl((p[0], y, p[1]), (n[1], 0, -n[0]), (n[0], 0, n[1]), F.ck)
def rdist(F): return float(KR.query(F.o)[0])
def cdist(F): return float(KC.query(F.o)[0])
def shape(P, F): return P
def spots(F, a, b, y, v, rr, col='#ffe6c0'):     # gooseneck lamps over a painted board
    for x in np.arange(a+.5, b-.2, rr.uniform(1.1, 1.7)): F.box(x-.02, x+.02, y+.1, y+.14, v-.1, v+.45, M(PLAIN, '#2a2c2e'), SIDES|T_|B_); F.box(x-.1, x+.1, y+.02, y+.12, v+.36, v+.56, M(PLAIN, '#2a2c2e'), SIDES|T_|K_); F.box(x-.07, x+.07, y+.01, y+.02, v+.39, v+.53, M(PLAIN, col, 9), B_|F_)
def shutter_art(F, m, w, h, S, D, rr):
    """roller shutter painted by the owner or by night visitors: the drawing lies on the slats"""
    pl = plane(F, m, .1+h/2, -.235); h0 = rr.random(); pal = [SG.hsv(h0+q, rr.uniform(.4, .9), rr.uniform(.35, .85)) for q in (0, .12, .5, .4)]+['#e8dcc4', '#15161a']; st = lambda c, k: (c, '#000000', SG.PAINT, 0., SG.OK, .002+.002*k); t = rr.random(); ic = rr.choice(S['icons'])
    if t < .55:
        for k in range(rr.randint(1, 3)): q = rr.choice(SG.ICONS); SG.run(pl, 'fill' if q in SG.FILL else 'icon', q, rr.uniform(-.3, .3)*w, rr.uniform(-.25, .25)*h, rr.uniform(.5, 1.2)*h, 9, st(rr.choice(pal), k), rr)
        SG.run(pl, 'fill' if ic in SG.FILL else 'icon', ic, rr.uniform(-.1, .1)*w, .05*h, h*.72, w, st(rr.choice(pal), 4), rr)
    SG.run(pl, SG.fonts(S['lang'], rr), S['name'], 0, -h*.28 if t < .55 else h*.05, rr.uniform(.4, .7), w*.86, st('#1d1f24' if rr.random() < .5 else rr.choice(pal), 5), rr); SG.log(pl, '', f'shutter/{ic}/{pal[0]}', D, w, 's')
def shops(F, gh, dist, rr, rich=1.):
    W = F.W; pal = PAL[dist]; al = M(PLAIN, rr.choice(['#24272b', '#4a3a2c', '#8a8e92', '#1a2a26', '#3a1a18']), 0, 60); fy0 = min(3.0, gh-1.25); fh0 = min(.82, gh-fy0-.25)
    # units of uneven width, each fitted out by its own tenant
    cuts = [0.]; 
    while W-cuts[-1] > 6.6: cuts.append(cuts[-1]+rr.uniform(2.7, 5.9))
    cuts.append(W); cuts = [c-W/2 for c in cuts]; n = len(cuts)-1; dks = [M(rr.choice([TILE, STONE, PANEL, WOOD, BRICK, PLAST, TILE]), rr.choice(WALLC[dist]+['#ffffff', '#6a5a50'])) for _ in range(n+1)]
    F.box(-W/2, W/2, .1, gh, -1., -.98, M(PLAIN, '#101113'), F_)
    for i in range(n+1): x = cuts[i]; q = rr.uniform(.13, .24); F.box(max(-W/2, x-q), min(W/2, x+q), .1, fy0+fh0, -.95, .10, dks[i], SIDES)
    for i in range(n):
        a, b = cuts[i]+.22, cuts[i+1]-.22; m = (a+b)/2; w = b-a; t = rr.random(); dk = dks[i]; fy = fy0+rr.uniform(-.12, .06); fh = gh-.25-fy; F.box(cuts[i], cuts[i+1], fy+fh, gh+.1, -.9, .06, dk, F_|B_); S = LX.shop(dist)
        if t < .15:              # closed: shutter
            F.box(a, b, .1, fy, -.35, -.25, M(SHUT, rr.choice(['#ffffff', '#b8c4c0', '#c0a890', '#8fa4b8', '#a08478', '#7a8a70'])), F_); F.box(a, b, fy, fy+fh, -.3, .12, M(PANEL, '#5a5f66'), F_|B_)
            if rr.random() < .8: shutter_art(F, m, w, fy-.1, S, dist, rr)
            else: SG.poster(plane(F, m+rr.uniform(-.4, .4), 1.6, -.24), .6, .85, dist, rr)
            if rr.random() < .7: SG.horizontal(plane(F, m, fy+fh/2, .13), w-.1, fh-.08, LX.shop(dist), dist, rr, rr.choice(['paint', 'light', 'colour']), off=True)
            if rr.random() < .4: F.put(rr.choice(['cat', 'bags', 'boxes']), m+rr.uniform(-1, 1), .14, .25, 1, turn=rr.uniform(-.8, .8))
            continue
        if t < .24:              # stair to the upper floors, with the tenants' boards
            for k in range(6): F.box(a+.5, b-.5, .1+k*.2, .3+k*.2, -.95, -.5-k*.07, M(STONE, '#c0c0c0'), F_|T_)
            F.box(a, a+.5, .1, fy, -.95, -.05, dk, F_|R_); F.box(b-.5, b, .1, fy, -.95, -.05, dk, F_|L_); F.box(a+.5, b-.5, fy-.12, fy-.04, -.9, -.1, M(PLAIN, rr.choice(['#f2ffe8', '#ffe2b0', '#ffb0d8', '#b8e8ff']), 7), B_|F_); F.box(a, b, fy-.04, fy+fh, -.9, .02, dk, F_|B_)
            for k in range(rr.randint(3, 5)): SG.horizontal(plane(F, b-.25, 1.1+k*.33, -.035), .46, .29, LX.shop(dist, short=True), dist, rr, rr.choice(['light', 'colour', 'light']), dim=.8)
            SG.horizontal(plane(F, m, fy+fh/2-.05, .03), w-.2, fh*.7, S, dist, rr); F.box(a+.44, a+.5, .3, fy-.2, -.04, 0, M(PLAIN, rr.choice(pal), 6), SIDES); F.light(m, 2.3, .4, rr.choice(pal), 2.5, 7, 'shop'); continue
        room = rr.choice(S['rooms']); rec = rr.choice([.25, .45, .7, .12]); F.win(a, b, .12, fy, -rec, max(1, round(w/5.2)), 1, 3+.01*room, rr.randrange(4000), 1.); mul = rr.choice([1, 2, 3, 4, 5])
        F.box(a, b, .1, .1+rr.choice([.12, .3, .5, .75]), -rec, -rec+.12, dk, F_|T_); xs = sorted(rr.uniform(.2, .8) if mul == 2 else k/mul for k in range(1, mul)); [F.box(a+w*k-.03, a+w*k+.03, .1, fy, -rec, -rec+.07, al, SIDES) for k in xs]; tr = rr.choice([2.25, 2.4, 2.05, 0])
        if tr: F.box(a, b, tr, tr+.07, -rec, -rec+.08, al, F_|T_|B_)
        F.box(a, a+.05, .1, fy, -rec, -.02, al, F_|R_); F.box(b-.05, b, .1, fy, -rec, -.02, al, F_|L_); F.box(a, b, fy-.02, fy, -rec, .3, M(PLAIN, '#d8d8d8'), B_); F.box(a+.2, b-.2, fy-.06, fy-.02, .05, .13, M(PLAIN, rr.choice(['#fff0d8', '#ffffff', '#ffd8a0', '#d8f4ff']), 7), B_|F_)
        # headline sign: eight ways of saying who lives here
        q = rr.random(); D = dist; kind = None; near = rdist(F) < 22
        if q < .46: pr = rr.choice([.16, .24, .34, .45]); F.box(a-.05, b+.05, fy, fy+fh, .06, pr, M(PLAIN, rr.choice(['#1a1c1f', '#c8c8c4', '#6a6e72', '#3a2a20'])), SIDES|T_|B_); col, lum, kind = SG.horizontal(plane(F, m, fy+fh/2, pr+.012), w, fh-.09, S, D, rr)
        elif q < .60: pr = .12; F.box(a-.1, b+.1, fy, fy+fh, .06, pr, dk, SIDES|T_|B_); col, lum, kind = SG.horizontal(plane(F, m, fy+fh/2, pr+.012), w, fh-.09, S, D, rr, 'channel', body=rr.random() < .5, c=.07)
        elif q < .74 and near: pr = .14; F.box(a-.1, b+.1, fy, fy+fh, .06, pr, M(PANEL, '#1c1e22'), SIDES|T_|B_); col, lum, kind = SG.horizontal(plane(F, m, fy+fh/2, pr+.012), w, fh-.06, S, D, rr, 'neon', tube=True, c=.05)
        elif q < .84: pr = .16; F.box(a, b, fy, fy+fh, .06, pr, M(WOOD, '#8a6a50'), SIDES|T_|B_); col, lum, kind = SG.horizontal(plane(F, m, fy+fh/2, pr+.012), w-.05, fh-.05, S, D, rr, 'paint'); spots(F, a, b, fy+fh, pr, rr); col, lum = '#ffe0b0', .5
        else:                    # small mark hung off-centre, the rest of the band stays bare
            pr = .1; sw = min(w, rr.uniform(1.6, 2.6)); F.box(a-.1, b+.1, fy, fy+fh, .0, pr, dk, SIDES|T_|B_); x = m+rr.choice([-1, 1, 0])*(w-sw)/2; col, lum, kind = SG.horizontal(plane(F, x, fy+fh/2, pr+.05), sw, fh*.86, S, D, rr)
        F.light(m, fy+fh/2, pr+.6, col, 1.8+3*lum, 9, 'shop'); F.light(m, 2., .5, ROOMC[room], 3.6, 8, 'shop')
        # shade: awning, noren, roller blind, corrugated canopy or nothing
        t = rr.random()
        if t < .30:
            c1 = rr.choice(['#7a1410', '#123d2a', '#14264d', '#c9b88a', '#3a3a3e', '#8a4a12', '#4a1a3a', '#1a5a62']); c2 = rr.choice([c1, c1, '#e0d8c4', '#1c1c1e']); o = rr.uniform(.8, 1.7); yy = fy-.05; ns = 1 if c1 == c2 else max(3, int(w/.38)); dr = rr.uniform(.35, .8)
            for k in range(ns): x0, x1 = a-.05+(w+.1)*k/ns, a-.05+(w+.1)*(k+1)/ns; mm = M(PLAIN, c1 if k % 2 == 0 else c2, 0, 170); F.quad([(x0, yy-dr, .3+o), (x1, yy-dr, .3+o), (x1, yy, .1), (x0, yy, .1)], mm, True); F.quad([(x0, yy-dr-.22, .31+o), (x1, yy-dr-.22, .31+o), (x1, yy-dr, .3+o), (x0, yy-dr, .3+o)], mm, True)
        elif t < .50 and S['lang'] in ('jp', 'cn') and S['trade'] in ('ramen', 'izakaya', 'sushi', 'grill', 'sento', 'sweets', 'curry', 'kissa'):
            c1 = rr.choice(['#8a1410', '#16305a', '#2a2622', '#d8ccb0', '#3c1c40', '#1c4634']); k = rr.randint(3, 5); g = min(w-.6, 2.6)/k; x0 = m-g*k/2; ln = rr.uniform(.55, 1.1); nm = [ch for ch in S['name']][:k]
            for q in range(k):
                F.quad([(x0+q*g, 2.55-ln, -.0), (x0+q*g+g-.05, 2.55-ln, .04), (x0+q*g+g-.05, 2.55, .01), (x0+q*g, 2.55, .01)], M(PLAIN, c1, 0, 200), True)
                if q < len(nm): SG.run(plane(F, x0+q*g+g/2, 2.55-ln*.5, .035), SG.fonts(S['lang'], rr), nm[q], 0, 0, min(g, ln)*.6, g, ('#f4ead2' if SG.lum(c1) < .4 else '#201a16', '#000000', SG.PAINT, 0., SG.OK, .012), rr)
        elif t < .60: F.quad([(a-.1, fy-.25, 1.3), (b+.1, fy-.25, 1.3), (b+.1, fy+.02, .1), (a-.1, fy+.02, .1)], M(CORR, rr.choice(['#8a9a96', '#a87858', '#6a8a9a'])), True)
        if t > .55 and D in ('market', 'soi', 'danchi', 'core') and S['trade'] in ('ramen', 'izakaya', 'grill', 'sushi', 'bar', 'curry', 'karaoke'): lc = rr.choice(['#ff3a14', '#ff3a14', '#ffb03a', '#fff0d0', '#ff5a7a', '#e02818']); nl = rr.randint(1, 5); [F.put('lantern', a+.4+k*(w-.8)/max(1, nl-1) if nl > 1 else rr.choice([a+.35, b-.35]), fy-.05, .55, rr.uniform(.7, 1.05), lc) for k in range(nl)]
        # bills and menus stuck to the pier, open signs in the glass
        for k in range(rr.choice([0, 1, 1, 2])): SG.poster(plane(F, b+.22+rr.uniform(-.05, .05), 1.0+k*.62+rr.uniform(0, .2), .115), rr.uniform(.22, .32), rr.uniform(.32, .5), D, rr, rr.choice([0, 0, .7]))
        if rr.random() < .35 and near: ic = rr.choice(S['icons']); SG.run(plane(F, rr.uniform(a+.5, b-.5), 1.75, -rec+.09), 'icon', ic, 0, 0, rr.uniform(.45, .8), 2, (rr.choice(pal+['#ff3a2a', '#5affc0', '#ffd24a']), '#ffffff', SG.TUBE, 5., rr.choice([SG.OK, SG.OK, SG.BLINK, SG.FLICKER]), 0.), rr, tube=True)
        if rr.random() < .42: rd = rr.random() < .35; s = rr.uniform(.55, .95); chipbox(F, rr.choice([a, b]), fy+fh+.15, s, s*(1 if rd else rr.choice([1, 1, 1.4, 1.8])), S, D, rr, rd)
        front(F, m, w, S, D, rr)
STREET_USED = []
def front(F, m, w, S, D, rr):
    """what stands on the pavement tells what is going on inside"""
    if LOW or rr.random() < .45: return
    q = F.p(m, 1.2)
    if float(at(RD, q, N, CELL)) < 1.6: return
    T = S['trade']; put = lambda n, u, v, t=0., s=1., c=None: F.put(n, m+u, .14, v, s, c, turn=t); r = rr.uniform; pick = {}
    if T in ('ramen', 'izakaya', 'grill', 'sushi', 'curry', 'bar'): 
        k = rr.random(); 
        if k < .3: [put('person', -w*.3+i*.62, 1.0+r(-.1, .1), 1.57+r(-.4, .4), r(.93, 1.05)) for i in range(rr.randint(2, 4))]
        elif k < .6: put('stools', r(-.6, .6), 1.1, r(-.3, .3)); put('crates', w*.35, .5, r(-.3, .3))
        else: put('gas', -w*.38, .35); put('boxes', w*.3, .5, r(-.4, .4))
    elif T == 'flower': [put('pot', -w*.4+i*.5, r(.5, 1.0), r(0, 6), r(.7, 1.3)) for i in range(int(w/.5))]
    elif T == 'garage': put('tyres', -w*.3, .6); put('scooter', w*.2, 1.3, 1.57+r(-.4, .4), 1, rr.choice(['#c01818', '#d8c020', '#1a4a9a'])); put('bike', -w*.1, 1.2, 1.4)
    elif T in ('market', 'pharmacy', 'electro', 'pawn', 'clothes'): put(rr.choice(['rack', 'bargain', 'boxes']), r(-.5, .5), .8, r(-.2, .2)); put('umbrellas', w*.38, .4) if rr.random() < .5 else None
    elif T == 'arcade': put('gacha', 0, .45); put('person', w*.3, 1.0, r(0, 6))
    elif T == 'books': put('bargain', 0, .8); put('cat', w*.3, .5, r(-1, 1))
    elif rr.random() < .6: put(rr.choice(['pot', 'bench', 'umbrellas', 'cat', 'bags', 'person', 'statue']), r(-w*.3, w*.3), r(.5, .9), r(-.5, .5))
def chipbox(F, u, y, w, h, S, D, rr, rd=False):
    th = .2; v = .2; mb = M(PLAIN, rr.choice(['#1c1e21', '#b8b8b2', '#5a2a1a', '#20342e']))
    if not F.free(u-.15, u+.15, y, y+h): return
    if rd:
        for k in range(10): a0, a1 = k/10*2*math.pi, (k+1)/10*2*math.pi; c = lambda a: (y+h/2+math.sin(a)*w/2, v+w/2+math.cos(a)*w/2); (y0, v0), (y1, v1) = c(a0), c(a1); F.quad([(u-th/2, y0, v0), (u+th/2, y0, v0), (u+th/2, y1, v1), (u-th/2, y1, v1)], mb, False)
    else: F.box(u-th/2, u+th/2, y, y+h, v, v+w, mb, F_|T_|B_|K_)
    F.box(u-.025, u+.025, y+h*.5-.03, y+h*.5+.03, 0, v, M(PLAIN, '#3a3d40'), SIDES|T_|B_); col, lum = SG.chip(plane(F, u+th/2+.01, y+h/2, v+w/2, 1), w-.03, h-.03, S, D, rr, plane(F, u-th/2-.01, y+h/2, v+w/2, -1), rd); F.light(u, y+h/2, v+w/2, col, 1.5+2.5*lum, 7, 'neon')
def blade(F, u, y, w, h, D, rr, kind=None, th=None, v=.25, tube=None):
    th = th or rr.uniform(.14, .34); S = LX.shop(D); near = rdist(F) < 24 and y < 14; cloth = rr.random() < .07; k = 'cloth' if cloth else kind
    if cloth: th = .012
    else: F.box(u-th/2, u+th/2, y, y+h, v, v+w, M(PLAIN, rr.choice(['#1c1e21', '#1c1e21', '#c4c4be', '#6a3a22', '#2c4a42', '#4a4e54'])), F_|T_|B_|K_)
    [F.box(u-.03, u+.03, q, q+.06, 0, v+(w if cloth else 0), M(PLAIN, '#3a3d40'), SIDES|T_|B_) for q in ((y+h*.15, y+h*.82) if not cloth else (y-.03, y+h))]
    col, lum, kd = SG.vertical(plane(F, u+th/2+.012, y+h/2, v+w/2, 1), w-.04, h-.04, S, D, rr, k, tube=near and rr.random() < .8, twin=plane(F, u-th/2-.012, y+h/2, v+w/2, -1)); F.light(u, y+h/2, v+w/2, tube or col, (1.5+3*lum)*min(1.4, h/4), 6+h*1.3, 'neon')
    if tube: m = M(PLAIN, tube, 8); F.box(u-.03, u+.03, y-.09, y-.03, v, v+w+.09, m, ALL); F.box(u-.03, u+.03, y+h+.03, y+h+.09, v, v+w+.09, m, ALL); F.box(u-.03, u+.03, y-.09, y+h+.09, v+w+.03, v+w+.09, m, ALL)
def blades(F, y0, y1, dist, rr, dens=1.):
    x = -F.W/2+.35
    while x < F.W/2-.2:
        if rr.random() < .8*dens:
            y = y0+rr.uniform(.2, 1.2)
            while y < y1-2:
                if rr.random() < .2: w = h = rr.uniform(.9, 1.7); chip_ = True
                else: w = rr.uniform(.7, 1.7); h = w*rr.choice([2.6, 3.4, 4.2, 5., 5.8, 7.]); chip_ = False
                h = min(h, 11.)
                if y+h > y1: break
                if chip_: chipbox(F, x, y, w, h, LX.shop(dist), dist, rr, rr.random() < .5); y += h+rr.uniform(.3, 2); continue
                if not F.free(x-.45, x+.45, y-.2, y+h+.2): y += 1.5; continue
                blade(F, x, y, w, h, dist, rr, None, None, .3, rr.choice([None, None, None, PAL[dist][0], PAL[dist][1]])); y += h+rr.uniform(.4, 5)
                if rr.random() < .45: break
        x += rr.uniform(3.2, 7) if rr.random() < .7 else F.W-.7
def neon(F, u, y, v, size, D, rr, back=None):
    """real tubes: a giant pictogram, a name, or both, on brackets or on a dark board"""
    t = rr.random(); w, h = (size*rr.uniform(1.7, 2.3), size*rr.uniform(1.6, 2.1)) if t < .5 else (min(F.W*.9, size*rr.uniform(3.4, 5.2)), size*rr.uniform(1.1, 1.5))
    for k in range(14):
        if F.free(u-w/2, u+w/2, y-h/2, y+h/2): break
        u = rr.uniform(-1, 1)*max(0, F.W-w)/2; y += .5*(k > 5)
    else: return 0, 0
    S = LX.shop(D); pl = plane(F, u, y, v); p = rr.sample(PAL[D]+[SG.hsv(rr.random(), .9, 1), SG.hsv(rr.random(), .75, 1)], 2); mode = rr.choices([SG.OK, SG.FLICKER, SG.PULSE, SG.HALF, SG.BLINK], [70, 9, 9, 8, 4])[0]; back = rr.random() < .5 if back is None else back; far = rdist(F) > 40 or LOW
    if back: F.box(u-w/2, u+w/2, y-h/2, y+h/2, v-.16, v-.05, M(PANEL, rr.choice(['#101216', '#1c1418', '#141c1c', '#20201c'])), SIDES|T_|B_)
    else: [F.box(u+s*w*.3-.03, u+s*w*.3+.03, y-h*.45, y+h*.45, v-.12, v-.07, M(RUST, '#5a5e62'), SIDES|T_) for s in (-1, 1)]; [F.box(u+s*w*.3-.03, u+s*w*.3+.03, y-.03, y+.03, 0, v-.1, M(RUST, '#5a5e62'), SIDES|T_|B_) for s in (-1, 1)] if v > .2 else None
    st = lambda c, c2=p[1], sty=SG.TUBE: (c, c2, sty, 6.5, mode, .0)
    if t < .5:
        ic = rr.choice(S['icons'] if rr.random() < .5 else SG.ICONS); nm = rr.random() < .5; SG.run(pl, 'icon', ic, 0, h*.13 if nm else 0, min(w, h)*(.78 if nm else .98), w, st(p[0]), rr, tube=not far)
        if nm: SG.run(pl, SG.fonts(S['lang'], rr), S['name'], 0, -h*.38, h*.2, w*.9, (p[1], p[0], SG.SCRIPT, 5., SG.OK, 0.), rr)
        SG.log(pl, S['name'] if nm else '', f'neon/{ic}/{p[0]}', D, h, 'n')
    else: SG.horizontal(pl, w*.98, h*.9, S, D, rr, 'neon', tube=not far, c=.0, body=False)
    G_ = F.p(u, v+.8); lights.append(dict(x=round(G_[0], 2), y=round(y, 2), z=round(G_[1], 2), color=p[0], intensity=round(min(8, 2.2+w*h*.35), 2), range=round(8+max(w, h)*1.6, 1), kind='neon')); return w, h
def over(F, y, D, rr, u, sc=1.):
    """sign cantilevered out over the street, both faces lit"""
    vert = rr.random() < .55; w, h = (rr.uniform(1.1, 1.7)*sc, rr.uniform(3.6, 6.)*sc) if vert else (rr.uniform(2.6, 4.2)*sc, rr.uniform(1.1, 2.2)*sc); v = .7+w/2; y = y+h*.2
    for _ in range(8):
        if F.free(u-.7, u+.7, y-h/2-.3, y+h/2+.5): break
        y += .8
    else: return
    S = LX.shop(D); th = .12; P1, P2 = plane(F, u+th, y, v, 1), plane(F, u-th, y, v, -1); near = rdist(F) < 26; k = rr.choice(['neon', 'neon', 'neon', 'channel', 'colour', None]); F.box(u-th+.01, u+th-.01, y-h/2-.04, y+h/2+.04, v-w/2-.04, v+w/2+.04, M(PLAIN, '#17191c'), F_|T_|B_|K_)
    if vert: col, lum, _ = SG.vertical(P1, w, h, S, D, rr, k, tube=near, twin=P2)
    else: s = rr.getstate(); n_ = len(LX.USED); col, lum, _ = SG.horizontal(P1, w, h, S, D, rr, k, tube=near, c=.04); rr.setstate(s); SG.horizontal(P2, w, h, S, D, rr, k, tube=False, c=.04); SG.LOG.pop()
    r = M(RUST, '#6a6e70'); F.box(u-.06, u+.06, y+h/2+.12, y+h/2+.26, 0, .9+w, r, ALL); F.box(u-.05, u+.05, y-h/2-.2, y-h/2-.1, 0, .9+w, r, ALL); F.quad([(u-.02, y+h/2+.2, w*.8), (u+.02, y+h/2+.2, w*.8), (u+.02, y+h/2+1.8, 0), (u-.02, y+h/2+1.8, 0)], M(PLAIN, '#333333'), True); F.light(u, y, v, col, min(9, 3.5+w*h*.3), 10+max(w, h)*1.8, 'neon')
def screen(F, u, y, w, h, v=.35, e=3.2, D='core', led=True, frame=True):
    """a lit wall; what it shows is dealt out at the end so the same film never runs twice in sight of itself"""
    F.free(u-w/2-.4, u+w/2+.4, y-.4, y+h+.4)
    if frame: F.box(u-w/2-.2, u+w/2+.2, y-.2, y+h+.2, 0, v, M(PANEL, R.choice(['#3a3d42', '#1c1e22', '#8a8e92'])), SIDES|T_|B_)
    ids = []; n = max(1, round(w/7))
    for k in range(n): F.light(u-w/2+(k+.5)*w/n, y+h*.4, v+1.5, PAL[D][0], 6, 16+h, 'screen'); ids.append(len(lights)-1)
    SCREENS.append(dict(ids=ids, P=[(*F.p(u+a*w/2, v+.02), y+b*h) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], w=w, h=h, e=e, D=D, ck=F.ck, led=led, c=F.p(u, v), n=F.f, y=y+h/2))
def banners(F, y, dist, rr):
    x = -F.W/2+2.2
    while x < F.W/2-2:
        w = rr.uniform(1.5, 2.6); h = w*rr.uniform(1.8, 2.8)
        if rr.random() < .45 and F.free(x-w/2-.3, x+w/2+.3, y, y+h+.2):
            t = rr.random()
            if t < .3: screen(F, x, y, w, h, .24, 1.9, dist)
            elif t < .7: F.box(x-w/2-.08, x+w/2+.08, y-.08, y+h+.08, 0, .2, M(PLAIN, '#1a1c20'), SIDES|T_|B_); col, lum, _ = SG.vertical(plane(F, x, y+h/2, .21), w, h, LX.shop(dist), dist, rr, rr.choice(['light', 'colour'])); F.light(x, y+1.5, 1.2, col, 1.5+2.5*lum, 11, 'screen')
            else: SG.poster(plane(F, x, y+h/2, .06), w, h, dist, rr, 1.1, .006, .1); F.light(x, y+1.5, 1.2, '#fff0d8', 2., 10, 'screen')
        x += rr.uniform(3.4, 7)
def strips(F, y0, y1, col, e=6, fl=0): F.box(-F.W/2-.05, -F.W/2+.05, y0, y1, -.05, .08, M(PLAIN, col, e, 128, fl), SIDES|T_)
WC = ['#d8d2c4', '#b9b4a8', '#c9c4bc', '#9ea3a6', '#a89a88', '#c4b4a0', '#8d9298', '#b4a8a0']
# ---------------- what sits on top: penthouses, shacks, gardens, masts, lit crowns. Every roof is composed from its own dice
def truss(F, x0, x1, y0, y1, v0, v1, m, step=2.4):
    for v in (v0, v1):
        for x in (x0, x1): F.box(x-.06, x+.06, y0, y1, v-.06, v+.06, m, SIDES|K_)
        for y in np.arange(y0, y1, step): F.quad([(x0, y, v), (x0+.1, y, v), (x1, min(y1, y+step), v), (x1-.1, min(y1, y+step), v)], m, True); F.box(x0, x1, y-.04, y+.04, v-.04, v+.04, m, F_|T_|B_|K_)
def crown(l, S, H, mw, rr, D):
    c, u, f, w, d = S; fr = frames(*S); F = fr[0]; seen = street(F) or street(fr[1]) or street(fr[3]); small = w*d < 90; P = PAL[D]
    kinds = ['pent', 'shack', 'garden', 'mast', 'tanks', 'louvre', 'litbox', 'vault', 'slab', 'nothing', 'greenhouse', 'shrine', 'court', 'steps', 'cage', 'fins']; W_ = dict(core=[3, 1, 1, 2, 2, 3, 3, 1, 2, 1, 1, 1, 1, 2, 2, 3], market=[2, 5, 3, 1, 4, 1, 1, 1, 1, 1, 2, 2, 1, 1, 2, 0], harbour=[1, 3, 1, 2, 3, 1, 1, 2, 1, 3, 1, 0, 1, 1, 1, 0], biz=[3, 0, 2, 2, 1, 3, 3, 2, 3, 0, 1, 1, 1, 4, 1, 4], danchi=[2, 4, 4, 2, 4, 0, 1, 1, 1, 1, 3, 1, 2, 1, 3, 0], soi=[2, 5, 4, 2, 3, 1, 2, 1, 1, 1, 3, 3, 1, 1, 2, 0])[D]
    k = rr.choices(kinds, W_)[0]; s = l['seed']; cd = d*rr.uniform(.35, .6); cw = w*rr.uniform(.4, .75); off = rr.uniform(-1, 1)*(w-cw)*.4; bk = -rr.uniform(.8, max(.9, (d-cd)*.7)); G = Fr(F.p(off, bk), F.f, cw, F.ck); Q = (np.array(G.o), u, f, cw, cd); th = rr.uniform(2.6, 5.5)
    ms = M(rr.choice([PANEL, CORR, PLAST, TILE]), rr.choice(WALLC[D])); r_ = M(RUST, rr.choice(['#6a6e70', '#8a5a40', '#9aa0a2']))
    if k in ('pent', 'steps', 'litbox'):
        n = 1 if k == 'pent' else rr.randint(2, 3) if k == 'steps' else 1; y = H
        for j in range(n):
            for q in frames(*Q): facade(q, y, y+th, rr.choice([1.8, 2.6, 3.4]), th, .9, .8, .08, .15, ms, ms, 0 if D in ('core', 'biz') else 1, s+j*31, .85 if k == 'litbox' else .5, .05, .1)
            roof(*Q, y+th, ms, .4, False); y += th
            if k == 'litbox' or rr.random() < .3: [q.box(-q.W/2-.1, q.W/2+.1, y+.25, y+.4, 0, .12, M(PLAIN, rr.choice(P+['#ffffff']), 6), F_|T_|B_) for q in frames(*Q)]
            Q = inset(*Q, min(Q[3], Q[4])*.13); 
            if min(Q[3], Q[4]) < 2.5: break
    elif k == 'shack':
        for _ in range(rr.randint(2, 4)):
            a = rr.uniform(-w/2+1.8, w/2-1.8); sw, sd, sh = rr.uniform(2.2, 4.5), rr.uniform(2.2, 4), rr.uniform(2.1, 3.2); b_ = -rr.uniform(.4, max(.5, d-sd-.5)); a = max(-w/2+sw/2, min(w/2-sw/2, a)); q = Fr(F.p(a, b_), F.f, sw, F.ck); mm = M(rr.choice([CORR, WOOD, PLAST, CORR]), rr.choice(['#6a8a90', '#a8785a', '#c8b090', '#7a8a70', '#8a4a3a', '#b0b4b0'])); q.box(-sw/2, sw/2, H, H+sh, -sd, 0, mm, ALL); q.box(-sw/2-.25, sw/2+.25, H+sh, H+sh+.07, -sd-.2, .45, M(CORR, rr.choice(['#5a6a70', '#8a5a48', '#4a7a70'])), ALL); q.win(-sw*.3, sw*.3, H+.9, H+sh-.4, .02, rr.randint(1, 2), 1, 1, s+int(a*9), .8); F.light(a, H+sh+.4, b_+.5, '#ffb870', 1.4, 7, 'neon') if H < 40 else None
        F.put('laundry', rr.uniform(-w/3, w/3), H+.1, -rr.uniform(.5, 1.5), 1.2)
    elif k == 'garden':
        for _ in range(int(min(9, w*d/22))): F.put(rr.choice(['tree', 'pot', 'planter', 'pot', 'tree']), rr.uniform(-w/2+1, w/2-1), H, -rr.uniform(.8, max(.9, d*.6)), rr.uniform(.55, .95), '#ffd9a0', turn=rr.uniform(0, 6))
        x = np.linspace(-w*.35, w*.35, 4); [F.box(a-.05, a+.05, H, H+2.5, v-.05, v+.05, M(WOOD, '#8a6a4a'), ALL) for a in x for v in (-1, -3.2)]; [F.box(x[0]-.3, x[-1]+.3, H+2.5, H+2.6, v-.04, v+.04, M(WOOD, '#8a6a4a'), ALL) for v in np.linspace(-3.4, -.8, 6)]; [F.box(a-.05, a+.05, H+2.2, H+2.3, -1.05, -.95, M(PLAIN, '#ffc070', 9), ALL) for a in np.linspace(x[0], x[-1], 9)]; F.light(0, H+2, .3, '#ffb060', 2.4, 10, 'neon')
    elif k == 'mast': h = rr.uniform(7, 20)*(1.6 if H > 60 else 1); truss(G, -.7, .7, H, H+h, -1.4, 0, M(PLAIN, rr.choice(['#b8301a', '#c8ccd0', '#3a4046']))); G.box(-.12, .12, H+h, H+h*1.35, -.8, -.6, M(PLAIN, '#d8dce0'), SIDES|K_); G.box(-.15, .15, H+h*1.35, H+h*1.35+.3, -.85, -.55, M(PLAIN, '#ff1a08', 12, 128, 3), ALL); [G.box(-1.3, 1.3, y, y+.8, 0, .25, M(PLAIN, '#d8dcdc'), SIDES|T_|B_) for y in (H+h*.6, H+h*.8)]
    elif k == 'tanks': [F.put('tank', a, H, -rr.uniform(1.6, max(1.7, d*.5)), rr.uniform(.75, 1.25), turn=rr.uniform(0, 6)) for a in np.linspace(-w*.32, w*.32, rr.randint(2, 3))]
    elif k == 'louvre': n = int(w/.45); h = rr.uniform(2., 4.5); [q.box(-q.W/2, q.W/2, y, y+.16, -.5, -.05, ms, F_|T_|B_|K_) for q in (fr[0], fr[1], fr[3]) for y in np.arange(H+.5, H+h, .42)]; fr[0].box(-w/2, w/2, H, H+h, -d*.7, -.8, M(PLAIN, '#17191c'), ALL)
    elif k == 'vault':
        rad = min(w, 14)*.5; n = 9; m = M(rr.choice([CORR, PANEL]), rr.choice(['#7a9aa0', '#a8b0b4', '#8a6a58'])); pts = [(rad*math.cos(math.pi*i/n), H+rad*.55*math.sin(math.pi*i/n)) for i in range(n+1)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]): F.quad([(x0, y0, -.3), (x0, y0, -d+.3), (x1, y1, -d+.3), (x1, y1, -.3)], m, True)
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]): F.quad([(x0, y0, -.35), (x1, y1, -.35), (0, H, -.35), (0, H, -.35)], M(PLAIN, rr.choice(['#ffd9a0', '#a8e8ff', '#ffb0d0']), .7), True)
    elif k == 'slab': h = rr.uniform(4, 11); G.box(-cw/2, cw/2, H, H+h, -1.1, 0, ms, ALL); G.box(cw/2-.4, cw/2-.2, H+.5, H+h-.5, 0, .1, M(PLAIN, rr.choice(P), 7), SIDES|T_); [G.box(-cw/2+.4, cw/2-1.2, y, y+.12, 0, .06, M(PLAIN, '#ffffff', 2.5), F_|T_|B_) for y in np.arange(H+h*.5, H+h-.6, .8)] if rr.random() < .5 else None
    elif k == 'greenhouse':
        for q in frames(*Q): q.win(-q.W/2, q.W/2, H, H+2.6, 0, max(2, round(q.W/1.2)), 1, 4, s, .95)
        G.quad([(-cw/2, H+2.6, 0), (cw/2, H+2.6, 0), (cw/2, H+3.9, -cd/2), (-cw/2, H+3.9, -cd/2)], M(PLAIN, '#c8ffd8', 1.1), True); G.quad([(cw/2, H+2.6, -cd), (-cw/2, H+2.6, -cd), (-cw/2, H+3.9, -cd/2), (cw/2, H+3.9, -cd/2)], M(PLAIN, '#c8ffd8', 1.1), True); F.light(off, H+3, .5, '#a0ffc0', 2.4, 11, 'neon')
    elif k == 'shrine':
        rd = M(PLAIN, '#c0200c', .12); [G.box(s_*1.5-.13, s_*1.5+.13, H, H+3.1, -.13, .13, rd, ALL) for s_ in (-1, 1)]; G.box(-2.2, 2.2, H+3.1, H+3.4, -.2, .2, rd, ALL); G.box(-2.4, 2.4, H+3.4, H+3.52, -.28, .28, M(PLAIN, '#17181a'), ALL); G.box(-1.7, 1.7, H+2.4, H+2.6, -.1, .1, rd, ALL); G.box(-.9, .9, H+.4, H+2., -3.4, -2, M(WOOD, '#8a5a3a'), ALL); G.box(-1.4, 1.4, H+2., H+2.2, -3.8, -1.6, M(CORR, '#3a5a50'), ALL); [G.put('lantern', a, H+3.0, .3, .7, '#ff5a1a') for a in (-1.1, 1.1)]; F.light(off, H+2, 1, '#ff6a2a', 3, 10, 'neon')
    elif k == 'court': g = M(GRAT, '#6a8a78'); [q.box(-q.W/2+.2, q.W/2-.2, H+1, H+5.5, -.25, -.22, g, F_|K_) for q in fr]; [F.box(a-.05, a+.05, H, H+6.6, -.3, -.2, r_, ALL) for a in np.linspace(-w/2+.3, w/2-.3, 4)]; [F.box(a-.4, a+.4, H+6.5, H+6.75, -.5, -.2, M(PLAIN, '#eafff4', 11), ALL) for a in (-w*.3, w*.3)]; F.light(0, H+5, 1, '#dcffec', 4, 20, 'lamp')
    elif k == 'cage': h = rr.uniform(2.5, 5); [F.box(a-.06, a+.06, H, H+h, v-.06, v+.06, r_, ALL) for a in np.linspace(-w/2+.4, w/2-.4, max(3, int(w/3))) for v in (-.4, -min(d-.5, 4))]; [F.box(-w/2+.3, w/2-.3, y-.05, y+.05, v-.05, v+.05, r_, ALL) for y in (H+h*.5, H+h) for v in (-.4, -min(d-.5, 4))]; F.box(-w*.3, w*.2, H+.2, H+h*.8, -min(d-1, 3.6), -1, M(PANEL, '#8a9094'), ALL)
    elif k == 'fins': h = rr.uniform(3, 9); n = max(4, int(w/rr.uniform(.9, 2.2))); hh = rr.random() < .5; [fr[0].box(-w/2+(i+.5)*w/n-.08, -w/2+(i+.5)*w/n+.08, H, H+h*(1 if hh else .4+.6*abs(math.sin(i*.6+s))), -.9, 0, ms, ALL) for i in range(n)]; [fr[0].box(-w/2+(i+.5)*w/n-.03, -w/2+(i+.5)*w/n+.03, H, H+h*(.95 if hh else .36+.6*abs(math.sin(i*.6+s))), .0, .05, M(PLAIN, rr.choice(P[:2]), 5), F_) for i in range(0, n, 2)]
def roof(c, u, f, w, d, h, m, par=1.0, props=True, seed=0):
    fr = frames(c, u, f, w, d); F = fr[0]; F.quad([(-w/2, h, 0), (w/2, h, 0), (w/2, h, -d), (-w/2, h, -d)], M(ROOF))
    for q in fr: q.box(-q.W/2, q.W/2, h, h+par, -.28, .0, m, F_|K_|T_)
    if not props: return
    rr = random.Random(seed); n = int(w*d/70)+1
    for _ in range(min(n, 4) if h < 36 else 1):
        x, y = rr.uniform(-w/2+1.8, w/2-1.8), -rr.uniform(1.8, max(1.9, d-1.8)); t = rr.random(); F.put('hvac' if t < .6 else 'tank' if t < .8 and h < 60 else 'antenna', x, h, y, rr.uniform(.8, 1.2), turn=rr.choice([0, 1.57, 3.14, -1.57]))
    a, b = rr.uniform(-w/4, w/4), -rr.uniform(d*.4, d*.7); G = Fr(F.p(a, b+1.6), F.f, 3.4, F.ck); s = min(w, d)*rr.uniform(.12, .2); hh = rr.uniform(2.6, 4.2)
    G.box(-s, s, h, h+hh, -2*s, 0, m, ALL); G.box(-.45, .45, h+.1, h+2.2, 0, .04, M(PLAIN, rr.choice(['#3a4046', '#7a3a2a', '#2a5a5a'])), F_); G.box(-.2, .2, h+2.35, h+2.45, 0, .12, M(PLAIN, '#ffe2b0', 6), F_|B_)
    crown(CUR, (c, u, f, w, d), h, m, rr, CUR['dist'])
def pipes(F, y0, y1, n, rr):
    for _ in range(rr.randint(max(0, n-1), n+2)): x = rr.uniform(-F.W/2+.3, F.W/2-.3); r = rr.choice([.04, .06, .09, .14]); t = y1 if rr.random() < .6 else rr.uniform(y0+4, max(y0+5, y1)); F.box(x-r, x+r, y0, t, 0, 2*r+.03, M(RUST, rr.choice(['#a0a09a', '#7a7f80', '#8a6a55', '#5a6a60', '#b0a890'])), SIDES|T_); [F.box(x-r*1.7, x+r*1.7, y, y+.08, 0, 2*r+.06, M(PLAIN, '#6a6e70'), SIDES|T_) for y in np.arange(y0+rr.uniform(.5, 3), t, rr.uniform(3, 5))]; q = rr.uniform(-3, 3); F.box(min(x, x+q), max(x, x+q), t-.1, t-.1+2*r, .0, 2*r+.03, M(RUST, '#8a8a84'), F_|T_|B_) if t < y1 and abs(x+q) < F.W/2 else None
def retro(F, y0, H, D, rr, blank=False):
    """later additions: scaffolds, steel stairs, green walls, mural, sun screens, ducts, a tarpaulin"""
    if LOW or H-y0 < 5: return
    t = rr.random(); W = F.W; r_ = M(RUST, rr.choice(['#8a8f92', '#7a5040', '#4a6a64']))
    if blank and W > 6 and t < .42 and H-y0 > 9 and street(F, 40): h = min(H-y0-2, W*rr.uniform(.9, 1.6), 24); SG.mural(plane(F, 0, y0+1+h/2, .035), W*.94, h, D, rr); [F.light(x, y0+1, 1.8, '#ffe0b0', 3.2, 14, 'lamp') for x in np.arange(-W/2+2, W/2, 5.)]; [F.box(x-.1, x+.1, y0+.7, y0+.85, .2, 1.1, M(PLAIN, '#ffe8c0', 7), ALL) for x in np.arange(-W/2+2, W/2, 5.)]; return True
    if t < .07 and W > 6:           # wrapped in scaffolding
        y1 = min(H, y0+rr.uniform(9, 24)); xs = np.linspace(-W/2+.2, W/2-.2, max(3, int(W/2))); [F.box(x-.03, x+.03, y0-1 if y0 > 2 else 0, y1, v-.03, v+.03, r_, SIDES|K_) for x in xs for v in (.35, 1.35)]; [F.box(-W/2, W/2, y, y+.05, .3, 1.4, M(WOOD, '#a08a68'), F_|T_|B_) for y in np.arange(y0+1.6, y1, 1.9)]; mm = M(PLAIN, rr.choice(['#2a5a48', '#3a4a6a', '#8a8a86', '#a85a1a']), 0, 220)
        for i in range(len(xs)-1):
            for y in np.arange(y0+1.6, y1-1.8, 3.8):
                if rr.random() < .7: b = rr.uniform(-.1, .15); F.quad([(xs[i], y, 1.42), (xs[i+1], y+rr.uniform(-.2, .2), 1.42), (xs[i+1], y+3.7, 1.42), (xs[i], y+3.7, 1.42+b)], mm, True)
        F.used.append((-W/2, W/2, y0, y1)); [F.box(x-.12, x+.12, y0+1.4, y0+1.55, 1.4, 1.5, M(PLAIN, '#ffb030', 7, 128, 5), F_|B_) for x in xs[::2]]; return True
    if t < .15 and W > 8 and H-y0 > 9: ny = max(2, int((min(H, y0+26)-y0)/3.2)); u = rr.choice([-1, 1])*(W/2-2.4); F.used.append((u-1.9, u+1.9, y0, y0+ny*3.2)); fire_escape(F, y0+.2, ny, 3.2, u, rr)
    elif t < .24: m = M(LEAF, rr.choice(['#ffffff', '#d8ffc8', '#ffe8c0'])); [F.box(x, x+rr.uniform(.5, 1.7), y, y+rr.uniform(.6, 2.6), .0, rr.uniform(.12, .34), m, SIDES|T_|B_) for x, y in ((rr.uniform(-W/2, W/2-1.7), y0+rr.random()**1.7*(min(H-3, y0+16)-y0)) for _ in range(int(W*2.2)))]
    elif t < .31: n = int(W/rr.uniform(.5, 1.1)); m = M(PLAIN, rr.choice(WALLC[D]+['#b8402a', '#2a6a6a'])); dp = rr.uniform(.25, .7); y1 = H-.5; [F.box(x-.05, x+.05, y0+3, y1, .05, dp, m, SIDES|B_) for x in np.linspace(-W/2+.2, W/2-.2, n)]
    elif t < .38: x = rr.uniform(-W/2+.8, W/2-.8); F.box(x-.4, x+.4, y0+.5, H+1.5, 0, .7, M(PANEL, '#a8acae'), SIDES|T_|B_); F.used.append((x-.5, x+.5, y0, H)); [F.box(x-.44, x+.44, y, y+.1, 0, .74, M(PANEL, '#8a8e90'), SIDES|T_|B_) for y in np.arange(y0+1, H, 2.5)]
    elif t < .43 and W > 6: a = rr.uniform(-W/2+1, W/2-5); b = a+rr.uniform(3, 5); y = y0+rr.uniform(2, max(2.1, min(12, H-y0-5))); F.quad([(a, y, .4), (b, y-.3, .5), (b-.1, y+4.2, .1), (a+.1, y+4.3, .1)], M(PLAIN, rr.choice(['#1a5aa8', '#2a7a4a', '#c8c8c0']), 0, 90), True)
def roofsign(l, S, H, rr):
    F = frames(*S)[0]; D = l['dist']
    if not street(F) or H > 60: return
    t = rr.random(); w = F.W; r_ = M(RUST, rr.choice(['#5a5e62', '#7a5a48', '#8a9094'])); S_ = LX.shop(D) if t < .75 else None
    def legs(bw, y1, v): [F.box(x-.09, x+.09, H, y1, v-.09, v+.09, r_, ALL) for x in np.linspace(-bw/2+.3, bw/2-.3, max(2, int(bw/3)))]; [F.quad([(x-.05, H, v-1.8), (x+.05, H, v-1.8), (x+.05, y1-.4, v-.1), (x-.05, y1-.4, v-.1)], r_, True) for x in np.linspace(-bw/2+.3, bw/2-.3, max(2, int(bw/3)))]
    if t < .22 and w > 8:
        bw = w*rr.uniform(.7, .92); bh = bw/rr.choice([2, 2, 2.4, 1.8]); legs(bw, H+1.6+bh, -1.4); G = Fr(F.p(0, -1.3), F.f, w, F.ck); G.box(-bw/2, bw/2, H+1.5, H+1.6+bh, -.3, 0, M(PANEL, '#2a2c30'), ALL); screen(G, 0, H+1.6, bw, bh, .2, 2.6, D, led=rr.random() < .7)
    elif t < .40: bw = w*rr.uniform(.7, .95); bh = rr.uniform(1.6, 3.); legs(bw, H+1.2+bh, -1.0); G = Fr(F.p(0, -.8), F.f, w, F.ck); col, lum, _ = SG.horizontal(plane(G, 0, H+1.2+bh/2, .1), bw, bh, S_, D, rr, rr.choice(['channel', 'neon', 'channel']), tube=rdist(F) < 40, body=False, c=0.); F.light(0, H+1+bh/2, 1, col, 5, 18, 'neon')
    elif t < .55: s = min(w*.42, rr.uniform(2.6, 5)); legs(s*1.6, H+1.4+s*1.6, -1.1); G = Fr(F.p(rr.uniform(-.1, .1)*w, -.9), F.f, w, F.ck); neon(G, 0, H+1.6+s*.9, 0, s, D, rr, rr.random() < .3)
    elif t < .68 and w > 6: bw = min(w*.8, 12); bh = bw*rr.uniform(.35, .55); legs(bw, H+1.2+bh, -1.0); G = Fr(F.p(0, -.8), F.f, w, F.ck); G.box(-bw/2-.1, bw/2+.1, H+1.1, H+1.3+bh, -.15, 0, M(PANEL, '#5a5e62'), ALL); SG.horizontal(plane(G, 0, H+1.2+bh/2, .02), bw, bh, S_, D, rr, rr.choice(['paint', 'colour', 'light'])); [G.box(x-.1, x+.1, H+.8, H+.95, .3, 1.1, M(PLAIN, '#fff0d0', 8), ALL) for x in np.linspace(-bw/2+.6, bw/2-.6, 4)]; F.light(0, H+1, 1, '#fff0d8', 3.5, 14, 'lamp')
def acs(F, y0, y1, fh, cw, rr, p=.4, v=.02):
    for y in np.arange(y0, y1-1, fh):
        for x in np.arange(-F.W/2+cw/2, F.W/2-.4, cw):
            if rr.random() < p: F.put('ac', x+rr.uniform(-.3, .3), y+rr.uniform(-.1, .1), v)
def balconies(F, y0, ny, fh, dep, ma, rr, kind=0, seg=None):
    kind = 0 if LOW else kind; W = F.W; seg = seg or W; n = max(1, round(W/seg)); s = W/n
    for j in range(ny):
        y = y0+j*fh; F.box(-W/2+.05, W/2-.05, y-.16, y, 0, dep, M(CONC, '#c8c4bc'), F_|R_|L_|T_|B_)
        for i in range(n):
            a, b = -W/2+i*s+.05, -W/2+(i+1)*s-.05
            if kind == 0: F.box(a, b, y+.06, y+1.08, dep-.08, dep, ma, F_|K_|T_)
            else:
                F.box(a, b, y+1.0, y+1.06, dep-.05, dep, M(RUST, '#8a8f92'), F_|K_|T_|B_); F.box(a, b, y+.08, y+.13, dep-.05, dep, M(RUST, '#8a8f92'), F_|K_|T_)
                if y < 15: [F.box(x-.012, x+.012, y+.1, y+1.0, dep-.035, dep-.012, M(RUST, '#8a8f92'), SIDES|K_) for x in np.arange(a+.15, b, .3)]
                else: F.box(a, b, y+.15, y+.98, dep-.04, dep-.02, M(GRAT, '#9a9a9a'), F_|K_)
            F.box(b, b+.1, y, y+fh-.2, 0, dep-.02, M(PLAST, '#d0ccc4'), F_|R_|L_) if i < n-1 else None
            t = rr.random()
            if t < .38: F.put('laundry', (a+b)/2, y+.25, dep*.55, min(1, s/2.6))
            elif t < .62: F.put('ac', a+.7, y+.05, .55)
            if rr.random() < .2: F.box(a+.3, b-.3, y+fh-.42, y+fh-.36, .2, .28, M(PLAIN, rr.choice(['#fff0d0', '#c8ffe0', '#ffb070', '#ff6a90']), 4), F_|B_)
def fire_escape(F, y0, ny, fh, u, rr):
    m = M(RUST, '#5a4038'); g = M(GRAT, '#7a7068'); w = 1.7
    for j in range(ny):
        y = y0+j*fh; F.box(u-w, u+w, y-.07, y, .1, 1.35, g, ALL); s = 1 if j % 2 else -1
        for a, b in ((u-w, u+w),): F.box(a, b, y+.95, y+1.0, 1.3, 1.35, m, ALL); F.box(a, b, y+.5, y+.54, 1.31, 1.34, m, ALL)
        for x in np.linspace(u-w, u+w, 5): F.box(x-.02, x+.02, y, y+1., 1.3, 1.34, m, SIDES|K_)
        if j < ny-1:
            for q in range(9): x = u+s*(-1.25+q*.29); yy = y+(q+1)*fh/10; F.box(x-.16, x+.16, yy, yy+.03, .62, 1.18, g, ALL)
            for v in (.6, 1.18): F.quad([(u-s*1.35, y, v), (u-s*1.15, y, v), (u+s*1.4, y+fh, v), (u+s*1.2, y+fh, v)], m, True)
# ---------------- archetypes
def b_zakkyo(l, S, H, rr):
    c, u, f, w, d = S; D = l['dist']; gh = 4.3; mw = M(rr.choice([TILE, PLAST, PANEL, CONC, TILE]), rr.choice(WALLC[D]+WC[:3])); fh = rr.choice([3.2, 3.5]); ms = M(PANEL, rr.choice(['#4a4e54', '#8a8e92', '#c8c8c4'])); st = rr.choice([2, 2, 1, 0])
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        s = street(F) and b < 2
        if s and i in (0, 1, 3):
            shops(F, gh, D, rr); t = rr.random()
            if t < .5: facade(F, gh, H, rr.choice([2.4, 3.4, 5.]), fh, .92, .66, .22, .3, mw, ms if rr.random() < .5 else mw, st, l['seed']+i, .72, 0, .05)
            elif t < .8: facade(F, gh, H, 1.7, fh, .82, .72, .16, .35, mw, mw, st, l['seed']+i, .7, .0, .12)
            else: facade(F, gh, H, 3., fh, .97, .86, .08, .12, ms, ms, st, l['seed']+i, .75, .1, .02)
            y1 = H-1; retro(F, gh+.4, H, D, rr)
            if D in ('core', 'market', 'soi', 'danchi') or rr.random() < .6: blades(F, gh+.6, y1, D, rr, dict(core=1., market=1., soi=.8, danchi=.6, biz=.5, harbour=.4)[D])
            if rr.random() < .55 and F.W > 7: neon(F, rr.uniform(-F.W/5, F.W/5), gh+rr.uniform(2, min(14, H-gh-3)), .3, min(rr.uniform(1.1, 2.6), F.W/4), D, rr)
            if D in ('core', 'market', 'soi') and rr.random() < .5: over(F, rr.uniform(7.6, 13), D, rr, rr.choice([-1, 1])*(F.W/2-1.2))
            if rr.random() < .3: strips(F, gh, H, PAL[D][rr.randrange(2)])
        else:
            y = max(0, b); wall(F, 0, H, mw); G = F
            if retro(F, max(gh, y), H, D, rr, True): pass
            elif H-y > 6: n = max(1, int(F.W/6)); [G.win(-F.W/2+(k+.5)*F.W/n-.6, -F.W/2+(k+.5)*F.W/n+.6, gh+.9, H-.8, .02, 1, max(1, round((H-gh-1.7)/fh)), 1, l['seed']+k, .5) for k in range(n)]; acs(F, max(gh, y), H, fh, 3.2, rr, .28); pipes(F, 0, H, 2, rr)
    roof(*S, H, mw, 1.1, True, l['seed']); roofsign(l, S, H, rr)
def b_shophouse(l, S, H, rr):
    c, u, f, w, d = S; D = l['dist']; gh = 3.9; mw = M(rr.choice([PLAST, TILE, WOOD, CORR, PLAST]), rr.choice(WALLC[D]+['#d8cbb0', '#b89078'])); fh = 3.0
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        if street(F) and b < 2:
            shops(F, gh, D, rr); ny = max(1, round((H-gh)/fh)); facade(F, gh, H, 2.2, fh, .74, .55, .26, .22, mw, mw, 1 if rr.random() < .6 else 2, l['seed']+i, .7, 0, .0)
            if rr.random() < .5: balconies(F, gh+.15, ny, (H-gh)/ny, .8, M(PANEL, '#a0a8a4'), rr, 1, F.W)
            F.box(-F.W/2-.2, F.W/2+.2, gh-.02, gh+.14, 0, 1.1, M(CORR, '#7a8a86'), SIDES|T_|B_); acs(F, gh+.3, H, fh, 2.2, rr, .2)
            if rr.random() < .5: neon(F, rr.uniform(-1, 1), gh+1.6, .95, min(rr.uniform(.9, 1.5), F.W/5), D, rr)
            blades(F, gh+.5, H+3, D, rr, .7)
            if rr.random() < .45: over(F, rr.uniform(6.8, 9.5), D, rr, rr.choice([-1, 1])*(F.W/2-1.), .85)
        else: wall(F, 0, H, mw); (acs(F, max(3, b), H, fh, 2.6, rr, .3), pipes(F, 0, H, 2, rr)) if not retro(F, max(3, b), H, D, rr, True) else None
    F = frames(*S)[0]
    if rr.random() < .5:             # sheet-metal gable
        t = H+rr.uniform(1.6, 2.6); m = M(CORR, rr.choice(['#5a7a80', '#8a5a48', '#7a8288'])); F.quad([(-w/2-.3, H-.1, .5), (w/2+.3, H-.1, .5), (w/2+.3, t, -d/2), (-w/2-.3, t, -d/2)], m, True); F.quad([(w/2+.3, H-.1, -d-.3), (-w/2-.3, H-.1, -d-.3), (-w/2-.3, t, -d/2), (w/2+.3, t, -d/2)], m, True); [F.quad([(s*w/2, H-.1, 0), (s*w/2, t, -d/2), (s*w/2, H-.1, -d), (s*w/2, H-.1, -d)], mw, True) for s in (-1, 1)]
    else: roof(*S, H, mw, .8, True, l['seed']); roofsign(l, S, H, rr)
def b_brick(l, S, H, rr):
    D = l['dist']; gh = 4.4; mw = M(BRICK, rr.choice(['#ffffff', '#c8b0a8', '#e8d8c8', '#9a8888'])); tr = M(CONC, '#d0c8b8'); fh = 3.5
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        ny = max(1, round((H-gh)/fh))
        if street(F) and b < 2: 
            shops(F, gh, D, rr); nu, ny, cw, f2 = facade(F, gh, H, 2.6, fh, .52, .62, .24, .28, mw, mw, 2 if rr.random() < .5 else 1, l['seed']+i, .66)
            for j in range(ny):
                for k in range(nu): x = -F.W/2+(k+.5)*cw; F.box(x-cw*.32, x+cw*.32, gh+j*f2+f2*.17, gh+j*f2+f2*.24, 0, .1, tr, SIDES|T_|B_)
            F.box(-F.W/2-.15, F.W/2+.15, H-.3, H+.1, 0, .4, tr, SIDES|T_|B_); F.box(-F.W/2, F.W/2, gh-.05, gh+.25, 0, .22, tr, SIDES|T_|B_)
            if F.W > 9: fire_escape(F, gh+f2, ny-1, f2, rr.choice([-1, 1])*F.W*.2, rr)
            blades(F, gh+.6, H-1, D, rr, .5); neon(F, -F.W*.25, gh+2, .5, rr.uniform(.9, 1.6), D, rr) if rr.random() < .5 else None
        else: facade(F, max(b, 0), H, 3.4, fh, .4, .5, .3, .2, mw, mw, 1, l['seed']+i, .5); acs(F, max(b, 4), H, fh, 3.4, rr, .3); pipes(F, 0, H, 1, rr)
    roof(*S, H, mw, 1.0, True, l['seed']); roofsign(l, S, H, rr)
def b_kowloon(l, S, H, rr):
    D = l['dist']; gh = 4.1; mw = M(rr.choice([PLAST, CONC, PLAST, TILE]), rr.choice(WALLC[D])); fh = 2.95; mb = M(rr.choice([PANEL, PLAST, CORR]), rr.choice(['#8ab0a8', '#b8a080', '#a87868', '#90a0b8', '#c0c0b8']))
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        s = street(F) and b < 2; y0 = gh if s else max(0, b); ny = max(1, round((H-y0)/fh))
        if s: shops(F, gh, D, rr)
        nu, ny, cw, f2 = facade(F, y0, H, 2.7, fh, .72, .60, .28, .25, mw, mw, 1, l['seed']+i, .62)
        if F.W > 8:                 # alternate projecting bays: balconies / enclosed cages
            nb = max(2, round(F.W/5.2)); s_ = F.W/nb
            for k in range(nb):
                G = Fr(F.p(-F.W/2+(k+.5)*s_, 0), F.f, s_*.82, F.ck)
                if (k+l['seed']) % 2: 
                    top = ny if (s or b < H-12) else ny; balconies(G, y0+.12, top, f2, 1.05, mb, rr, rr.randrange(2), G.W)
                else:
                    for j in range(ny):
                        if rr.random() < .55 and y0+j*f2 < 24 and not LOW: y = y0+j*f2+.7; G.box(-G.W*.42, G.W*.42, y, y+.05, 0, .65, M(RUST, '#7a7a76'), ALL); [G.box(x-.012, x+.012, y, y+1.5, .62, .65, M(RUST, '#7a7a76'), SIDES) for x in np.linspace(-G.W*.42, G.W*.42, 9)]; G.box(-G.W*.44, G.W*.44, y+1.5, y+1.56, 0, .75, M(CORR, '#6a8a80'), SIDES|T_|B_)
        acs(F, y0+1.7, H, f2, 2.7, rr, .24); pipes(F, 0, H, 3, rr); retro(F, y0+.5, H, D, rr) if s else None
        if s: 
            blades(F, gh+.4, min(H-1, 26), D, rr, .7)
            if rr.random() < .6: over(F, rr.uniform(7, 12), D, rr, rr.choice([-1, 1])*(F.W/2-1.6))
            if rr.random() < .5: neon(F, rr.uniform(-2, 2), gh+rr.uniform(1.6, 6), 1.25, rr.uniform(1, 1.9), D, rr)
    roof(*S, H, mw, 1.0, True, l['seed']); F = frames(*S)[0]; [F.put('dish', rr.uniform(-F.W/2+.6, F.W/2-.6), H+1.0, -.15) for _ in range(3)]; roofsign(l, S, H, rr)
def b_danchi(l, S, H, rr):
    D = l['dist']; mw = M(PLAST, rr.choice(WALLC[D])); mb = M(PANEL, rr.choice(['#b8c0bc', '#c8b498', '#98a8b4'])); fh = 2.9; gh = 4.0
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        s = street(F) and b < 2; y0 = gh if s else max(0, b); shops(F, gh, D, rr) if s else None
        if i in (0, 2): nu, ny, cw, f2 = facade(F, y0, H, 3.0, fh, .86, .74, .06, .3, mw, mw, 1, l['seed']+i, .62); balconies(F, y0+.1, ny, f2, 1.2, mb, rr, 0, 6)
        else: 
            wall(F, 0, H, mw); y1 = max(b, y0); e = rr.choice([-1, 0, 1])*(F.W/2-1.6)*.6
            if not retro(F, y1, H, D, rr, True):
                F.win(e-.9, e+.9, y1+.8, H-1, .02, 1, max(1, round((H-1.8-y1)/fh)), 4, l['seed'], .95)
                if H > 22 and b < H-12 and not LOW and F.W > 6: BLK[0] += 1; SG.run(plane(F, -e*.8 if e else F.W*.25, H-6, .03), rr.choice(['di', 'fm']), str(BLK[0]), 0, 0, rr.uniform(3.5, 5.5), F.W*.5, (rr.choice(['#1a4a6a', '#a83a20', '#2a5a3a', '#f0e8d8']), '#000000', SG.PAINT, 0., SG.OK, 0.), rr); SG.log(plane(F, 0, H-6, 0), '', f'blockno/{BLK[0]}', D, 5, 'm')
            pipes(F, 0, H, 2, rr)
        if s and rr.random() < .6: blades(F, gh+.4, 18, D, rr, .45); 
        if s and i == 0 and rr.random() < .7: neon(F, rr.uniform(-F.W/3, F.W/3), gh+1.6, 1.5, rr.uniform(1, 1.7), D, rr); retro(F, gh+3, H, D, rr)
    roof(*S, H, mw, 1.1, True, l['seed'])
def b_grid(l, S, H, rr):
    D = l['dist']; gh = 5.0; mw = M(rr.choice([CONC, STONE, CONC, TILE]), rr.choice(WALLC[D]+['#e8e4da'])); fh = 3.7; cw = rr.choice([1.9, 2.8, 3.6]); dep = rr.choice([.4, .6, .8])
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        s = street(F) and b < 2; y0 = gh if s else max(0, b); shops(F, gh, D, rr) if s else None
        facade(F, y0, H, cw, fh, .72, .64, .2, dep, mw, mw, 0, l['seed']+i, .5, .12, 0)
        F.box(-F.W/2-.2, F.W/2+.2, H-.7, H+.2, 0, .5, mw, SIDES|T_|B_)
        if s: F.box(-F.W/2, F.W/2, gh-.15, gh+.3, 0, .7, mw, SIDES|T_|B_); F.box(-F.W/2, F.W/2, gh-.19, gh-.15, .5, .6, M(PLAIN, PAL[D][1], 5), F_|B_)
        if s: blades(F, gh+.8, min(H, 28), D, rr, .8); banners(F, gh+1.2, D, rr)
        if s and H > 26 and rr.random() < .4: h = min(12, H-gh-6); screen(F, rr.choice([-1, 1])*(F.W/2-h*.25-1), gh+rr.uniform(3, 6), h/2, h, .5, 2.8, D)
    roof(*S, H, mw, 1.2, True, l['seed']); roofsign(l, S, H, rr)
def b_band(l, S, H, rr):
    D = l['dist']; gh = 5.0; mw = M(rr.choice([PANEL, TILE, STONE]), rr.choice(WALLC[D]+['#d8dcde'])); fh = 3.8
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        s = street(F) and b < 2; y0 = gh if s else max(0, b); shops(F, gh, D, rr) if s else None
        nu, ny, cw, f2 = facade(F, y0, H, 1.6, fh, .95, .56, .24, .35, M(PLAIN, '#2a2e33'), mw, 0, l['seed']+i, .58, -.2, .15, 0, .9)
        if rr.random() < .35 and s: [F.box(-F.W/2, F.W/2, y0+j*f2-.02, y0+j*f2+.04, .15, .2, M(PLAIN, PAL[D][0], 3.5), F_|T_|B_) for j in range(1, ny, 2)]
        if s and rr.random() < .5: neon(F, 0, H-2.6, .4, rr.uniform(1.4, 2.2), D, rr)
        if s: blades(F, gh+.8, min(H, 26), D, rr, .8); banners(F, gh+1.2, D, rr)
    roof(*S, H, mw, 1.2, True, l['seed']); roofsign(l, S, H, rr)
def b_glass(l, S, H, rr):
    c, u, f, w, d = S; D = l['dist']; ph = rr.uniform(8, 12); mw = M(STONE, rr.choice(['#ffffff', '#b8c0c8', '#d8ccc0'])); mm = M(PANEL, rr.choice(['#3a4046', '#5a6068', '#8a9298'])); fh = 3.9; T = inset(*S, rr.uniform(.6, 2.2)); setb = rr.random() < .5 and H > 70; h1 = H*rr.uniform(.6, .8) if setb else H
    acc = PAL[D][rr.randrange(2)]
    for i, F in enumerate(frames(*S)):          # podium
        b = blocked(F)
        if b >= ph: wall(F, 0, ph, mw); continue
        s = street(F) and b < 2
        if s: shops(F, 5., D, rr); facade(F, 5., ph, 3.2, ph-5, .9, .86, .05, .3, mw, mw, 0, l['seed'], .9, .05, .1); F.box(-F.W/2, F.W/2, ph-.12, ph-.02, .1, .17, M(PLAIN, acc, 6), F_|T_|B_); F.light(0, ph, 1., acc, 4, 14, 'neon')
        else: wall(F, 0, ph, mw)
    roof(*S, ph, mw, .9, False)
    for (Q, a, b_) in ([(T, ph, h1), (inset(*T, 2.5), h1, H)] if setb else [(T, ph, H)]):
        st = rr.randrange(3)
        for i, F in enumerate(frames(*Q)):
            b = blocked(F)
            if b >= b_-2: wall(F, a, b_, mm); continue
            y0 = max(a, b-1); fr = .2 if st == 0 else .06
            nu, ny, cw, f2 = facade(F, y0, b_, [1.5, 2.6, 1.8][st], fh, .94, .93, .03, .12, mm, mm, 0, l['seed']+i*7, rr.uniform(.35, .6), fr+.1, .0 if st == 0 else .12, 1)
            if st == 2: [F.box(-F.W/2, F.W/2, y0+j*f2-.5, y0+j*f2+.5, -.1, .02, mm, F_) for j in range(8, ny, 9)]
            if i != 2 and D in ('biz', 'core') and rr.random() < .5: strips(F, y0, b_, acc, 5)
        roof(*Q, b_, mm, 1.6, True, l['seed'])
        for F in frames(*Q): F.box(-F.W/2, F.W/2, b_+1.35, b_+1.5, 0, .1, M(PLAIN, acc if rr.random() < .6 else '#ffffff', 5), F_|T_|B_)
    F = frames(*T)[0]
    if H > 60: F.put('antenna', 0, H+1, -T[4]/2, 1.8); G = frames(*(inset(*T, 2.5) if setb else T))[0]; neon(G, 0, H-4.5, .5, min(3.6, G.W*.2), D, rr, False)
    if street(frames(*S)[0]) and rr.random() < .5: q = min(16, H-ph-6); screen(F, rr.uniform(-.2, .2)*F.W, ph+3, q/2, q, .6, 2.8, D)
def b_depato(l, S, H, rr):
    D = l['dist']; gh = 5.2; mw = M(rr.choice([PANEL, TILE]), rr.choice(['#d8dadc', '#6a6e78', '#b0a0a8', '#3c4048'])); acc = PAL[D]
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        W = F.W; wall(F, gh if street(F) and b < 2 else 0, H, mw)
        if street(F) and b < 2:
            shops(F, gh, D, rr); F.box(-W/2-.1, W/2+.1, gh-.1, gh+.5, 0, 1.6, M(PANEL, '#4a4e54'), SIDES|T_|B_); F.box(-W/2, W/2, gh-.14, gh-.1, 1.3, 1.45, M(PLAIN, '#ffffff', 6), B_|F_); F.box(-W/2, W/2, gh+.12, gh+.22, 1.6, 1.66, M(PLAIN, acc[0], 7), F_|T_|B_)
            bw = min(W*.72, (H-gh-7)*1.7); x = rr.choice([-1, 1])*(W-bw)/2*.8; yy = gh+3.2; screen(F, x, yy, bw, bw/2, .7, 3.4, D)
            sw = min(W*.6, 14); y = H-sw/4-1; bd = rr.random() < .5; (F.box(-sw/2-.1, sw/2+.1, y-.1, y+sw/4+.1, 0, .5, M(PLAIN, '#17181b'), SIDES|T_|B_) if bd else None); col, lum, _ = SG.horizontal(plane(F, 0, y+sw/8, .53 if bd else .1), sw, sw/4, LX.shop(D), D, rr, rr.choice(['channel', 'neon', 'channel', 'colour']) if bd else 'channel', body=bd, tube=rdist(F) < 40); F.light(0, y, 1.5, col, 5, 18, 'neon')
            rem = -np.sign(x)*(W/2-(W-bw)*.42)
            for k in range(9): xx = rem+(k-4)*.42; F.box(xx-.04, xx+.04, yy-.4, yy+bw/2+.4, .05, .15, M(PLAIN, acc[k % 2], 6, 128, 5), SIDES|T_|B_) if abs(xx) < W/2-.2 else None
            F.light(rem, yy+bw/4, 1.2, acc[0], 5, 16, 'neon'); n = round(W/3); 
            [F.win(-W/2+(k+.5)*W/n-1.1, -W/2+(k+.5)*W/n+1.1, yy+bw/2+1.2, y-.8, .02, 1, max(1, round((y-2-yy-bw/2)/3.4)), 2, l['seed']+k, .85) for k in range(n)] if y-2-yy-bw/2 > 2.5 else None
            blades(F, gh+1, H-6, D, rr, .3)
    roof(*S, H, mw, 1.4, True, l['seed'])
def b_arcade(l, S, H, rr):
    D = l['dist']; gh = 5.0; mw = M(PANEL, rr.choice(['#2a2630', '#3a2028', '#20283a'])); acc = PAL[D]
    for i, F in enumerate(frames(*S)):
        b = blocked(F); wall(F, gh if street(F) and b <= 2 else 0, H, mw)
        if b >= H-1 or not street(F) or b > 2: continue
        W = F.W; shops(F, gh, D, rr); sw = min(W*.9, 16); y = gh+.7; S_ = LX.shop(D, tr=rr.choice(['arcade', 'karaoke', 'cinema'])); F.free(-W/2, W/2, y-.7, y+sw/4+.3); F.box(-sw/2-.15, sw/2+.15, y-.15, y+sw/4+.15, 0, .8, M(PLAIN, '#17181b'), SIDES|T_|B_); col, lum, _ = SG.horizontal(plane(F, 0, y+sw/8, .82), sw, sw/4, S_, D, rr, rr.choice(['neon', 'neon', 'colour', 'channel']), tube=True); F.light(-sw/4, y, 2, col, 6, 16, 'neon'); F.light(sw/4, y, 2, col, 6, 16, 'neon')
        yy = y+sw/4+.5; n = int(W/.9)
        pt = rr.randrange(4)
        for k in range(n+1): x = -W/2+k*W/n; yt = H-.3 if pt == 0 else yy+(H-.3-yy)*(.35+.65*abs(math.sin(k*.45+pt))) if pt == 1 else H-.3 if k % 3 else yy+1 if pt == 2 else yy+(H-.3-yy)*k/n; F.box(x-.035, x+.035, yy, max(yy+.3, yt), .05, .13, M(PLAIN, acc[k % 2] if pt != 3 else SG.hsv(k/n*.4+l['seed']*.17, .9, 1), 6, 128, 5), SIDES|T_)
        for y2 in (yy, H-.3): F.box(-W/2, W/2, y2-.05, y2+.05, .05, .17, M(PLAIN, acc[2], 7), F_|T_|B_)
        for y2 in (gh+.2, gh+.35, gh+.5): F.box(-W/2, W/2, y2-.03, y2+.03, .1, .2, M(PLAIN, acc[int(y2*10) % 2], 7, 128, 5), F_|T_|B_)
        if H-yy > 5: neon(F, 0, (yy+H)/2, .6, min(3., W/5), D, rr)
        over(F, gh+4.5, D, rr, W/2-1.5, 1.15)
    roof(*S, H, mw, 1.2, True, l['seed']); roofsign(l, S, H, rr)
def b_capsule(l, S, H, rr):
    D = l['dist']; gh = 5.; mw = M(CONC, '#c8c4bc'); mc = [M(PANEL, h, 0, 100) for h in ('#d8d8d2', '#c0c4c4', '#b8a898', '#d0c8b8')]
    for i, F in enumerate(frames(*S)):
        b = blocked(F)
        if b >= H-1: wall(F, 0, H, mw); continue
        s = street(F) and b < 2; wall(F, gh if s else 0, H, mw); y0 = gh if s else max(0, b); shops(F, gh, D, rr) if s else None
        n = max(2, round(F.W/3.1)); cw = F.W/n; ny = int((H-y0-1)/2.7)
        for a in range(n):
            for j in range(ny):
                if rr.random() < .1: continue
                o = rr.choice([.7, 1.1, 1.5]); x = -F.W/2+(a+.5)*cw; y = y0+.6+j*2.7; h = cw*.45; m = mc[rr.randrange(4)]; F.box(x-h, x+h, y, y+2.4, 0, o, m, SIDES|T_|B_); F.box(x-h+.12, x+h-.12, y+.12, y+2.28, o, o+.07, m, SIDES|T_|B_); F.win(x-.85, x+.85, y+.35, y+2.05, o+.08, 1, 1, 6, rr.randrange(250), .7)
                if rr.random() < .25: F.put('ac', x+.2, y+2.4, .35, .9)
        if s: blades(F, gh+.7, 20, D, rr, .4); neon(F, 0, gh+1.4, 1.8, 1.4, D, rr)
        if s: strips(F, gh, H, PAL[D][0])
    roof(*S, H, mw, 1.2, True, l['seed'])
def b_parking(l, S, H, rr):
    D = l['dist']; n = max(3, round(H/3.1)); fh = H/n; m = M(CONC, '#d0ccc4')
    for i, F in enumerate(frames(*S)):
        b = blocked(F); W = F.W
        if b >= H-1: wall(F, 0, H, m); continue
        F.box(-W/2, W/2, 0, H, -6.2, -6, M(CONC, '#8a8882'), F_)
        for j in range(n+1): y = j*fh; F.box(-W/2, W/2, y-.3 if j else 0, y+.05, -6, 0, m, F_|T_|B_); F.box(-W/2, W/2, y, y+.95, -.18, .02, m, F_|T_|K_) if j < n and j else None
        for j in range(n):
            y = (j+1)*fh-.36
            for x in np.arange(-W/2+2.5, W/2-1, 5.): F.box(x-.9, x+.9, y-.05, y, -3.2, -3.05, M(PLAIN, '#e4fff0', 7), ALL)
            if j < 3: F.light(0, y, .5, '#dfffee', 2.2, 11, 'lamp')
        for x in np.linspace(-W/2+.3, W/2-.3, max(3, round(W/6))): F.box(x-.3, x+.3, 0, H, -.65, -.05, m, SIDES|K_)
        if street(F):
            bl = rr.choice(['#0a57c8', '#0a7a4a', '#c01818', '#e0a800']); F.box(W/2-1.15, W/2-.85, 5, 8.4, .3, 2.3, M(PLAIN, '#1c1e21'), F_|T_|B_|K_); nm = LX.name('jp', LX.TR['garage']) if 'garage' in LX.TR else '運河'
            for sd in (1, -1): pl = plane(F, W/2-1+sd*.165, 6.7, 1.3, sd); SG.panel(pl, 0, 0, 1.94, 3.34, bl, '#ffffff', 1.6, SG.LINE, rr); SG.run(pl, 'di', 'P', 0, .55, 1.9, 1.7, ('#ffffff', '#ffffff', SG.INK, 1.8, SG.OK, .01), rr); SG.run(pl, 'g6', f'{rr.randint(1, 12)*100}円', 0, -.95, .5, 1.7, ('#ffffff', '#ffffff', SG.INK, 1.8, SG.OK, .01), rr)
            SG.horizontal(plane(F, -1, 3.05, .06), 4.4, .62, dict(lang='jp', name=nm, text=nm+'駐車場', pre='', post='駐車場', icons=['arrow'], look='clinic', trade='garage', rooms=[23]), D, rr, 'light'); F.light(W/2-1, 6, 1.3, bl, 4, 14, 'neon')
            for j in range(1, min(n, 5)):
                for x in np.arange(-W/2+2.2, W/2-1.6, 2.7):
                    if rr.random() < .55: F.put('car', x, j*fh+.05, -2.6, 1, turn=rr.choice([0, math.pi])+rr.uniform(-.04, .04))
    roof(*S, H, m, 1.0, False)
SHED = [0]
def b_warehouse(l, S, H, rr):
    """harbour sheds: no two share roof, skin, doors or lettering"""
    c, u, f, w, d = S; D = 'harbour'; col = rr.choice(WALLC[D]+['#a8b8bc', '#b85a3a', '#3a6a7a', '#c8b060', '#5a7a60', '#d8d4c8']); skin = rr.choice([CORR, CORR, CORR, BRICK, PANEL, CONC]); m = M(skin, col if skin != BRICK else '#e8d8d0'); t = H+rr.uniform(1.5, 3.5); kind = rr.choice(['gable', 'saw', 'vault', 'monitor', 'gable', 'mono']); two = M(skin if skin != BRICK else CORR, rr.choice(WALLC[D])) if rr.random() < .45 else m; ws = rr.uniform(3, H-2)
    for i, F in enumerate(frames(*S)):
        b = blocked(F); wall(F, 1., ws, two); wall(F, ws, H, m); F.box(-F.W/2, F.W/2, 0, rr.uniform(.8, 1.6), -.2, .12, M(CONC, '#c8c4bc'), F_|T_)
        if b > 5: continue
        if street(F, 12):
            n = max(1, round(F.W/rr.uniform(6.5, 11))); dc = rr.choice(['#d8b010', '#c83a1a', '#d8d8d4', '#2a6aa8']); hd = rr.uniform(3.6, min(5.6, H-3)); hw = rr.uniform(1.8, 2.9); lamp = rr.choice(['#ffb060', '#d8fff4', '#fff0d0', '#ffa040'])
            for k in range(n):
                x = -F.W/2+(k+.5)*F.W/n+rr.uniform(-.6, .6); op = rr.random() < .4; hx = min(hw, F.W/n/2-.4)
                if op: F.win(x-hx, x+hx, .1, hd, .06, 1, 1, 3+.01*rr.choice([6, 7, 14, 18, 23, 29, 31]), rr.randrange(4000), 1.); F.light(x, 2.4, 1.2, '#dff4ff', 4, 13, 'shop')
                else:
                    F.box(x-hx, x+hx, .1, hd, .02, .08, M(rr.choice([SHUT, SHUT, WOOD, CORR]), rr.choice(['#9ab4b8', '#c8a878', '#d0d4d4', '#b85040', '#3a7a8a', '#6a7a58'])), F_)
                    if rr.random() < .5: q = plane(F, x, hd/2, .10); ic = rr.choice(SG.ICONS); [SG.run(q, 'fill' if g in SG.FILL else 'icon', g, a, b_, z, 9, (cc, '#000000', SG.PAINT, 0., SG.OK, .002*(e+1)), rr) for e, (g, a, b_, z, cc) in enumerate(((rr.choice(SG.ICONS), -hx*.4, .3, 1.6, SG.hsv(rr.random(), .7, .7)), (ic, rr.uniform(-.3, .3), -.1, 2.4, SG.hsv(rr.random(), .6, .85))))]; SG.log(q, '', f'graffiti/{ic}/{k}{l["seed"]}', D, 3, 's')
                    else: SG.run(plane(F, x, hd*.62, .10), rr.choice(['di', 'fm']), f'{chr(65+l["seed"] % 26)}{rr.randint(1, 99)}', 0, 0, rr.uniform(.8, 1.6), hx*1.6, (rr.choice(['#f0ece0', '#15181a', '#d8b010']), '#000000', SG.PAINT, 0., SG.OK, 0.), rr)
                [F.box(x+q*(hx+.12)-.12, x+q*(hx+.12)+.12, .1, hd+.2, 0, .25, M(PLAIN, dc), SIDES|T_) for q in (-1, 1)]; F.box(x-hx-.24, x+hx+.24, hd, hd+.3, 0, .3, M(PLAIN, '#3a4044'), SIDES|T_|B_)
                if rr.random() < .5: F.quad([(x-hx-.6, hd+.35, 2.2), (x+hx+.6, hd+.35, 2.2), (x+hx+.6, hd+.9, .0), (x-hx-.6, hd+.9, .0)], M(CORR, rr.choice(['#8a9a96', '#a85a3a', '#5a7a8a'])), True)
                F.box(x-.25, x+.25, hd+1.2, hd+1.4, 0, .9, M(PLAIN, '#2a2e30'), SIDES|T_); F.box(x-.2, x+.2, hd+1.17, hd+1.2, .4, .85, M(PLAIN, lamp, 11), B_|F_); F.light(x, hd+.9, 1.6, lamp, 5, 16, 'lamp')
            wc = rr.choice(['#14e0c4', '#ff7a2a', '#3f8cff', '#ffd060', '#ff3a6a', None, None])
            if wc: F.box(-F.W/2, F.W/2, H-.25, H-.13, 0, .16, M(PLAIN, wc, 7), F_|T_|B_); [F.light(x, H-1.2, 1.3, wc, 4.2, 14, 'neon') for x in np.arange(-F.W/2+2, F.W/2, 6.)]
            SHED[0] += 1; S_ = LX.shop(D, tr='port'); q = rr.random(); bw = min(F.W*.8, rr.uniform(8, 15)); bh = min(H-hd-1.6, bw*.24, 3); y = H-bh/2-.6
            if q < .4: SG.horizontal(plane(F, 0, y, .05), bw, bh, S_, D, rr, 'paint', body=False); F.light(0, y, 2, lamp, 3, 14, 'lamp')
            elif q < .7: F.box(-bw/2, bw/2, y-bh/2, y+bh/2, 0, .2, M(PANEL, '#1c2226'), SIDES|T_|B_); col_, lum, _ = SG.horizontal(plane(F, 0, y, .22), bw, bh, S_, D, rr, rr.choice(['neon', 'channel', 'colour', 'light']), tube=True); F.light(0, y, 1.5, col_, 5, 16, 'neon')
            else: SG.horizontal(plane(F, 0, y, .1), bw, bh, S_, D, rr, 'channel', body=False); F.light(0, y, 1.5, '#e8f4ff', 4, 14, 'neon')
            r_ = min(2.6, (H-3)/2); side = rr.choice([-1, 1]); SG.run(plane(F, side*(F.W/2-r_-.8), H*.45, .04), rr.choice(['di', 'fm', 'g8' if 'g8' in SG.SETS['jp']['bold'] else 'di']), str(SHED[0]), 0, 0, r_*1.7, r_*2, (rr.choice(['#f0ece0', '#d8b010', '#15181a', '#c83a1a']), '#000000', SG.PAINT, 0., SG.OK, 0.), rr); SG.log(plane(F, 0, H*.45, 0), '', f'shedno/{SHED[0]}', D, r_, 'm')
            blades(F, 4.8, H+3, D, rr, .35); neon(F, -F.W/4, H+1.8, .1, rr.uniform(1.4, 2.4), D, rr, False) if rr.random() < .45 else None; retro(F, 5, H, D, rr)
        F.win(-F.W/2+1, F.W/2-1, H-1.9 if F.W <= 14 else 6.2, H-.7 if F.W <= 14 else 7.2, .03, max(1, round(F.W/rr.uniform(1.4, 3))), 1, 4, l['seed'], .35) if H > 9 and i in (1, 2, 3) else None; pipes(F, 0, H, 1, rr)
    F = frames(*S)[0]; rm = M(CORR, rr.choice(['#8a9a9e', '#a86a4a', '#5a7a86', '#c0c4c4', '#6a7a68'])); lit = M(PLAIN, rr.choice(['#ffdca0', '#c8f0ff']), 1.1)
    if kind in ('gable', 'monitor'):
        F.quad([(-w/2-.3, H-.1, .5), (w/2+.3, H-.1, .5), (w/2+.3, t, -d/2), (-w/2-.3, t, -d/2)], rm, True); F.quad([(w/2+.3, H-.1, -d-.5), (-w/2-.3, H-.1, -d-.5), (-w/2-.3, t, -d/2), (w/2+.3, t, -d/2)], rm, True); [F.quad([(q*w/2, H-.1, 0), (q*w/2, t, -d/2), (q*w/2, H-.1, -d), (q*w/2, H-.1, -d)], m, True) for q in (-1, 1)]
        if kind == 'monitor': F.box(-w*.36, w*.36, t-.7, t+1.3, -d/2-1.6, -d/2+1.6, m, SIDES|K_); F.box(-w*.35, w*.35, t+.2, t+1., -d/2-1.65, -d/2+1.65, lit, F_|K_); F.box(-w*.38, w*.38, t+1.3, t+1.42, -d/2-1.9, -d/2+1.9, rm, ALL)
        else: [F.box(x-.4, x+.4, t-.4, t+.7, -d/2-.4, -d/2+.4, M(PANEL, '#8a9296'), ALL) for x in np.linspace(-w*.35, w*.35, rr.randint(1, 4))]
    elif kind == 'saw':
        n = max(2, round(w/6)); sw = w/n; h = min(3., sw*.5)
        for k in range(n): a = -w/2+k*sw; F.quad([(a, H, .2), (a+sw, H, .2), (a, H+h, .2), (a, H+h, .2)], m, True); F.quad([(a+sw, H, .2), (a+sw, H, -d), (a, H+h, -d), (a, H+h, .2)], rm, True); F.quad([(a+.02, H, -d), (a+.02, H, .2), (a+.02, H+h*.96, .2), (a+.02, H+h*.96, -d)], lit, True)
    elif kind == 'vault':
        n = 9; pts = [(-w/2*math.cos(math.pi*i/n), H+min(4., w*.2)*math.sin(math.pi*i/n)) for i in range(n+1)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]): F.quad([(x0, y0, .3), (x1, y1, .3), (x1, y1, -d-.3), (x0, y0, -d-.3)], rm, True); F.quad([(x0, y0, .02), (0, H, .02), (0, H, .02), (x1, y1, .02)], m, True)
    else: F.quad([(-w/2-.3, H-.1, .5), (w/2+.3, H-.1, .5), (w/2+.3, t, -d-.3), (-w/2-.3, t, -d-.3)], rm, True); [F.quad([(q*w/2, H-.1, 0), (q*w/2, t, -d), (q*w/2, H-.1, -d), (q*w/2, H-.1, -d)], m, True) for q in (-1, 1)]
BLK = [100]
# ================= landmarks: one per district, seen from far off, each in its own light
def lm_core(l, S, H, rr):
    """Hikari Stack: a tower assembled from screens, split by a slot of light, with a ring of tubes on top"""
    H = 96; D = 'core'; ms = M(PANEL, '#23252c'); fr = frames(*S)
    for i, F in enumerate(fr):
        b = blocked(F); wall(F, 0 if b > 1 or not street(F) else 5.2, H, ms)
        if street(F) and b < 2: shops(F, 5.2, D, rr)
        y = 6.6; W = F.W; F.used.append((-W/2, W/2, 5.4, H))
        while y < H-9:
            h = rr.uniform(5, 13); 
            if rr.random() < .35 and W > 14: q = rr.uniform(.35, .65)*W; screen(F, -W/2+q/2+.2, y, q-.9, h, .9, 2.7, D, led=rr.random() < .4); screen(F, W/2-(W-q)/2-.2, y, W-q-.9, h, .5, 2.7, D, led=False)
            elif i != 2: screen(F, 0, y, W-1.0, h, rr.choice([.4, .9, 1.4]), 2.7, D, led=rr.random() < .5)
            y += h+rr.uniform(.6, 1.5); F.box(-W/2-.5, W/2+.5, y-.45, y-.35, 0, 1.5, M(PLAIN, rr.choice(['#ff1f8f', '#12c8ff', '#ffffff']), 7), SIDES|T_|B_)
    roof(*S, H, ms, 1.2, False); Q = inset(*S, 3)
    for k in range(5): z = H+1+k*3.; Q = inset(*Q, .7); [q.box(-q.W/2, q.W/2, z, z+.3, -.3, 0, M(PLAIN, ['#ff1f8f', '#c040ff', '#6a6aff', '#12c8ff', '#8ff4ff'][k], 8), F_|T_|B_|K_) for q in frames(*Q)]; [q.box(-.1, .1, z-3, z, -.3, -.1, ms, ALL) for q in frames(*Q)]
    fr[0].box(-.25, .25, H, H+34, -S[4]/2-.25, -S[4]/2+.25, M(PLAIN, '#c8ccd4'), SIDES|K_); fr[0].box(-.5, .5, H+34, H+35, -S[4]/2-.5, -S[4]/2+.5, M(PLAIN, '#ff1a08', 14, 128, 3), ALL)
def tiers(S, H, n, rr, col, edge, fh=4.2, shrink=1.6, eave=1.9, lit='#ff9a3a', lan=True):
    Q = S; y = H; wd = M(WOOD, col); tl = M(CORR, edge)
    for j in range(n):
        for q in frames(*Q):
            facade(q, y, y+fh*.72, 1.5, fh*.72, .8, .8, .1, .1, wd, wd, 1, rr.randrange(4000), .95, .04, .08); e = eave*(1-.08*j); q.quad([(-q.W/2-e, y+fh*.72-.35, e), (q.W/2+e, y+fh*.72-.35, e), (q.W/2-shrink*.7, y+fh, -shrink*.7), (-q.W/2+shrink*.7, y+fh, -shrink*.7)], tl, True)
            q.box(-q.W/2-e, q.W/2+e, y+fh*.72-.45, y+fh*.72-.33, e-.12, e, M(PLAIN, lit, 7), F_|T_|B_)
            if lan: [q.put('lantern', x, y+fh*.72-.4, e-.25, .8, '#ff5a1a') for x in np.linspace(-q.W/2-e+.4, q.W/2+e-.4, max(3, int(q.W/2.4)))]
        q = frames(*Q)[0]; q.light(0, y+fh*.5, eave+.8, lit, 5, 17, 'neon'); Q = inset(*Q, shrink); y += fh
        if min(Q[3], Q[4]) < 2.4: break
    return Q, y
def lm_market(l, S, H, rr):
    """Dragon Gate pagoda: five lit storeys above the stalls"""
    fr = frames(*S); H = 6.; ms = M(STONE, '#c8a888')
    for F in fr:
        b = blocked(F); wall(F, 4.6 if street(F) and b < 2 else 0, H, ms)
        if street(F) and b < 2: shops(F, 4.6, 'market', rr)
    roof(*S, H, ms, .8, False); s = min(S[3], S[4]); Q = (S[0]-S[2]*(S[4]-s)/2, S[1], S[2], s-1.5, s-1.5); Q, y = tiers(Q, H, 5, rr, '#a03a20', '#2a4a48', 4.6, 1.25, 1.9, '#ffb050'); F = frames(*Q)[0]; c = -Q[4]/2
    [F.box(-r, r, y+a, y+b, c-r, c+r, M(PLAIN, '#ffc860', 3.5), ALL) for r, a, b in ((.5, -1, .6), (.22, .6, 5), (.7, 1.4, 1.6), (.6, 2.3, 2.5), (.5, 3.2, 3.4), (.4, 4.1, 4.3), (.35, 5, 5.7))]
def lm_biz(l, S, H, rr):
    """Halcyon Torch: a tapering glass shaft that burns white-gold at the tip"""
    H = 205; mm = M(PANEL, '#aeb6c0'); gl = '#ffdca0'; n = 7; Q = S; y = 0; hs = [46, 40, 34, 28, 22, 18, 17]
    for j in range(n):
        for i, F in enumerate(frames(*Q)):
            b = blocked(F); y0 = y
            if j == 0 and street(F) and b < 2: shops(F, 5., 'biz', rr); y0 = 5.
            elif b > y+hs[j]-3: wall(F, y, y+hs[j], mm); continue
            facade(F, max(y0, b-1), y+hs[j], 1.5, 3.9, .95, .94, .03, .12, mm, mm, 0, 900+j*17+i, .3+.08*j, .14, 0., 1); t = [0, 0, 1.2, 2, 3, 4.5, 6][j]
            F.box(-.16, .16, y0+2, y+hs[j], .05, .3, M(PLAIN, gl, 5+j*.8), SIDES|T_); F.box(-F.W/2, F.W/2, y+hs[j]-.5, y+hs[j]-.1, 0, .25, M(PLAIN, gl, 6), F_|T_|B_)
            if t: [F.box(x-.05, x+.05, y+1, y+hs[j]-1, .02, .12, M(PLAIN, gl, t), F_) for x in np.linspace(-F.W/2+.6, F.W/2-.6, 5)]
        y += hs[j]; roof(*Q, y, mm, .5, False); Q = inset(*Q, min(Q[3], Q[4])*.075)
    F = frames(*Q)[0]; c = -Q[4]/2; [F.box(-r, r, y+a, y+b, c-r, c+r, M(PLAIN, '#fff0c8', e), ALL) for r, a, b, e in ((2.4, 0, 5, 9), (1.6, 5, 11, 8), (.8, 11, 20, 7), (.25, 20, 40, 3))]; F.box(-.6, .6, y+40, y+41, c-.6, c+.6, M(PLAIN, '#ff1a08', 14, 128, 3), ALL); F.light(0, 55, 3, gl, 6, 40, 'neon')
def lm_danchi(l, S, H, rr):
    """Block 7: a housing slab turned into one painting, with the old water tower lit on its roof"""
    D = 'danchi'; b_danchi(l, S, H, rr); fr = frames(*S)
    for F in (fr[1], fr[3]):
        if blocked(F) < H-12 and F.W > 7: b = max(0, blocked(F)); F.used.clear(); h = H-b-2; pl = plane(F, 0, b+1+h/2, .1); SG.mural(pl, F.W*.98, h, D, rr); [F.light(x, b+2, 3, '#ffe0b0', 6, 26, 'lamp') for x in (-F.W/3, F.W/3)]
    F = fr[0]; r = 3.6; cy = H+13; q = -S[4]/2; m = M(PANEL, '#c8d4d0'); n = 14; st = M(RUST, '#8a5a48')
    for a in range(6): t = a*math.pi/3; F.box(math.cos(t)*2.6-.12, math.cos(t)*2.6+.12, H, cy-1.6, q+math.sin(t)*2.6-.12, q+math.sin(t)*2.6+.12, st, SIDES|K_)
    for j in range(8):
        p0, p1 = -math.pi/2+j*math.pi/8, -math.pi/2+(j+1)*math.pi/8
        for k in range(n):
            t0, t1 = k*2*math.pi/n, (k+1)*2*math.pi/n; P = lambda p, t: (r*math.cos(p)*math.cos(t), cy+r*.86*math.sin(p), q+r*math.cos(p)*math.sin(t)); F.quad([P(p0, t1), P(p0, t0), P(p1, t0), P(p1, t1)], M(PANEL, '#e8a030') if j == 3 or j == 4 and k % 2 else m)
    F.box(-r-.5, r+.5, cy-2.2, cy-2.05, q-r-.5, q+r+.5, st, ALL); [F.box(math.cos(t)*4-.1, math.cos(t)*4+.1, cy-2, cy-1.8, q+math.sin(t)*4-.1, q+math.sin(t)*4+.1, M(PLAIN, '#ffb050', 10), ALL) for t in np.arange(0, 6.28, .52)]; F.box(-.3, .3, cy+r, cy+r+.6, q-.3, q+.3, M(PLAIN, '#ff1a08', 14, 128, 3), ALL); F.light(0, H+4, 2, '#ffb050', 4, 22, 'neon')
def lm_soi(l, S, H, rr):
    """the gilded spire over the night market"""
    fr = frames(*S); ms = M(PLAST, '#e8dcc0'); D = 'soi'; H = 5.
    for F in fr:
        b = blocked(F); wall(F, 4.4 if street(F) and b < 2 else 0, H, ms)
        if street(F) and b < 2: shops(F, 4.4, D, rr)
    roof(*S, H, ms, .9, False); c = S[0]-S[2]*S[4]/2; s = min(S[3], S[4])-1; gd, gl = M(PLAIN, '#e8b040', .9), M(PLAIN, '#ffd890', 6); F = fr[0]; q = -S[4]/2
    prof = [(1., 0), (1., 1.2), (.9, 1.2), (.9, 2.6), (.8, 2.6), (.8, 4.), (.7, 4.2), (.66, 6), (.56, 8.2), (.42, 10), (.34, 11), (.38, 11.2), (.38, 12), (.24, 12.4), (.2, 15), (.14, 19), (.08, 24), (.03, 31)]; n = 16; ck = F.ck
    for (r0, y0), (r1, y1) in zip(prof, prof[1:]):
        for k in range(n):
            a, b = k*2*math.pi/n, (k+1)*2*math.pi/n; e = lambda r, a: (c[0]+r*s/2*math.cos(a), c[1]+r*s/2*math.sin(a)); quads.append(([(*e(r0, b), H+y0), (*e(r0, a), H+y0), (*e(r1, a), H+y1), (*e(r1, b), H+y1)], gd, ck))
    [F.box(-.15+math.cos(a)*r*s/2, .15+math.cos(a)*r*s/2, H+y, H+y+.25, q+math.sin(a)*r*s/2-.15, q+math.sin(a)*r*s/2+.15, gl, ALL) for r, y, k in ((1., 1.2, 20), (.9, 2.6, 18), (.8, 4., 16), (.4, 12, 8)) for a in np.arange(k)*2*math.pi/k]; [F.light(x, H+5, 2, '#ffc860', 6, 26, 'neon') for x in (-S[3]/3, S[3]/3)]
    for x in (-1, 1): tiers((F.p(x*(S[3]/2-2.2), -.6), S[1], S[2], 3.6, 3.6), H, 2, rr, '#c84a20', '#2a7a50', 3.2, .9, .9, '#ffd060', False)
LM = {}
for D_, fn, (tx, tz) in (('core', lm_core, (-20, 20)), ('market', lm_market, (-200, 100)), ('biz', lm_biz, (290, -215)), ('danchi', lm_danchi, (-275, -270)), ('soi', lm_soi, (290, 160))):
    best = None
    for l in L['lots']:
        if l['dist'] != D_ or l['kind'] != 'street' or l['w'] < 14 or l['d'] < (10 if D_ == 'danchi' else 14) or (D_ == 'danchi' and l['style'] != 'danchi'): continue
        e = KC.query([l['x'], l['z']])[0]; sc = e*2+math.hypot(l['x']-tx, l['z']-tz)*.35-min(l['w'], 30)*.6+abs(l['w']-l['d'])*(.8 if D_ in ('market', 'soi') else 0)
        if best is None or sc < best[0]: best = (sc, l)
    LM[id(best[1])] = fn; best[1]['h'] = max(best[1]['h'], dict(core=96, biz=205).get(D_, 0)) or best[1]['h']; print('landmark', D_, round(best[1]['x']), round(best[1]['z']), round(best[1]['w']), round(best[1]['d']))
CNT = {}
FN = dict(zakkyo=b_zakkyo, shophouse=b_shophouse, brick=b_brick, kowloon=b_kowloon, danchi=b_danchi, grid=b_grid, band=b_band, glass=b_glass, depato=b_depato, arcade=b_arcade, capsule=b_capsule, parking=b_parking, warehouse=b_warehouse)
for l in L['lots']:
    LOW = l['kind'] == 'infill'; n0 = len(boxes)
    S = (np.array([l['x'], l['z']]), np.array([l['ux'], l['uz']]), np.array([l['fx'], l['fz']]), l['w'], l['d']); CUR = l; (LM.get(id(l)) or FN[l['style']])(l, S, l['h'], random.Random(l['seed']*7+3)); CNT[l['style']+('*' if LOW else '')] = CNT.get(l['style']+('*' if LOW else ''), 0)+len(boxes)-n0
LOW = False; print(CNT)
print('buildings', len(boxes), 'boxes', len(wins), 'windows', len(SG.PAN), 'panels', len(SG.GLY), 'glyphs', len(SCREENS), 'screens', len(LX.USED), 'names', len(place), 'props')
# ---------------- streets: kerb, pavement, viaduct, bridges, cables
import contourpy
AX = -H2+(np.arange(N)+.5)*CELL; GZ, GX = np.gradient(RD, CELL)
def samp(F, P):
    P = np.asarray(P, float); q = np.clip((P+H2)/CELL-.5, 0, N-1.001); i = q.astype(int); f = q-i; x, z = i[..., 0], i[..., 1]; fx, fz = f[..., 0], f[..., 1]; return (F[z, x]*(1-fx)+F[z, x+1]*fx)*(1-fz)+(F[z+1, x]*(1-fx)+F[z+1, x+1]*fx)*fz
mk, mkt, mp, mt = M(KERB, '#b8b4ac'), M(KERB, '#d8d4cc'), M(PAVE), M(TACT)
for c in contourpy.contour_generator(AX, AX, RD).lines(0.0):
    cl = np.allclose(c[0], c[-1]); c = resample(c[:-1] if cl else c, cl, 1.25); n = len(c); g = np.stack([samp(GX, c), samp(GZ, c)], 1); g /= np.linalg.norm(g, axis=1)[:, None]+1e-9
    if n < 12: continue
    if cl: c = np.vstack([c, c[:1]]); g = np.vstack([g, g[:1]])
    rings = [c, c+g*.03, c+g*.30, c+g*2.0, c+g*2.3, c+g*5.2]; Y = [0, .14, .145, .14, .14, .14]; sg = np.cross(np.append(c[1]-c[0], 0), np.append(g[0], 0))[2]
    for i in range(len(c)-1):
        ck = chunk(*c[i])
        for a, b, m in ((0, 1, mk), (1, 2, mkt), (2, 3, mp), (3, 4, mt), (4, 5, mp)):
            Q = [(*rings[a][i], Y[a]), (*rings[a][i+1], Y[a]), (*rings[b][i+1], Y[b]), (*rings[b][i], Y[b])]; quads.append((Q if sg < 0 else Q[::-1], m, ck))
g = 2.4; n = int(SIZE/g); A = np.stack(np.meshgrid(*[-H2+(np.arange(n)+.5)*g]*2), -1); far = samp(RD, A) > 4.2; solid = at(HM, A, HN, HC) > 0
for j in range(n):
    i = 0
    while i < n:
        if not far[j, i]: i += 1; continue
        k = i
        while k < n and far[j, k] and (k-i)*g < 40: k += 1
        x0, x1, z0 = -H2+i*g, -H2+k*g, -H2+j*g
        if not solid[j, i:k].all(): quads.append(([(x0, z0+g, .13), (x1, z0+g, .13), (x1, z0, .13), (x0, z0, .13)], M(PAVE, '#a0a0a0'), chunk((x0+x1)/2, z0)))
        i = k
def tube(P, r, m):
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; s = np.cross(T, [0, 0, 1.]); s /= np.linalg.norm(s, axis=1)[:, None]+1e-9; b = np.cross(s, T); ck = chunk(*P[len(P)//2][:2])
    R3 = [P+r*(s*math.cos(a)+b*math.sin(a)) for a in (1.57, 3.67, 5.76)]
    for i in range(len(P)-1):
        for a in range(3): e = (a+1) % 3; quads.append(([tuple(R3[a][i+1]), tuple(R3[a][i]), tuple(R3[e][i]), tuple(R3[e][i+1])], m, ck))
mc = M(PLAIN, '#0c0c0d', 0, 90)
for x0, z0, x1, z1, h, o, sag in L['cables']:
    d = np.array([x1-x0, z1-z0]); n_ = np.array([-d[1], d[0]])/np.hypot(*d); t = np.linspace(0, 1, 9); P = np.stack([x0+d[0]*t+n_[0]*o, z0+d[1]*t+n_[1]*o, h-4*sag*t*(1-t)], 1); tube(P, .022 if h > 9 else .035, mc)
fro = [l for l in L['lots'] if l['kind'] == 'street' and l['dist'] in ('market', 'core', 'danchi', 'soi')]
net = Net(); allp = np.vstack([net.circ]+[c for _, _, c in net.side])
from scipy.spatial import cKDTree
KS = {nm: cKDTree(c) for nm, _, c in net.side}
# lantern garlands and cables strung across the narrow streets
for nm, w, c in net.side:
    T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; pal = dict(ichiba='#ff3a14', kawa='#ff7a1a', oku='#ff3a14', tera='#ffb03a', danchi='#ff9a3a', kouen='#ff5a2a').get(nm)
    for i in range(18, len(c)-14, 13 if pal else 26):
        n_ = np.array([-T[i][1], T[i][0]]); hw = w/2+4.6
        if samp(RD, c[i]+n_*(w/2+3)) < 1 or samp(RD, c[i]-n_*(w/2+3)) < 1: continue
        sag = R.uniform(.6, 1.2); h = R.uniform(7.0, 8.6); sk = R.uniform(-3, 3); t = np.linspace(0, 1, 13); P = np.stack([c[i][0]+n_[0]*hw*(2*t-1)+T[i][0]*sk*(2*t-1), c[i][1]+n_[1]*hw*(2*t-1)+T[i][1]*sk*(2*t-1), h-4*sag*t*(1-t)], 1); tube(P, .02, mc)
        if pal:
            for q in P[1:-1:1] if nm in ('ichiba', 'oku') else P[2:-2:2]: place.append(('lantern', q[0], q[2], q[1], R.uniform(0, 6), 1.0, pal, None, 0))
            for s in (-.5, 0, .5): lights.append(dict(x=round(c[i][0]+n_[0]*hw*s, 2), y=round(h-1.4, 2), z=round(c[i][1]+n_[1]*hw*s, 2), color=pal, intensity=2.6, range=10, kind='neon'))
        for k in range(3): h2 = h+R.uniform(1, 6); Q = P.copy(); Q[:, 2] = h2-4*R.uniform(.5, 1.5)*t*(1-t); Q[:, :2] += T[i]*R.uniform(-4, 4); tube(Q, .022, mc)
# elevated railway
RL = np.array(L['rail']); RT_ = np.gradient(RL, axis=0); RT_ /= np.linalg.norm(RT_, axis=1)[:, None]; ry = base['rail']['y']; md, mg = M(CONC, '#c4c0b8'), M(PANEL, '#4a5a58')
for i in range(0, len(RL)-4, 4):
    p, q = RL[i], RL[i+4]; m_ = (p+q)/2
    if np.abs(m_).max() > H2+34: continue
    t = (q-p)/np.linalg.norm(q-p); F = Fr(m_, np.array([-t[1], t[0]]), 4.1, chunk(*np.clip(m_, -H2+1, H2-1))); l_ = np.linalg.norm(q-p)/2+.05
    F.box(-l_, l_, ry-.35, ry, -4.6, 4.6, md, F_|K_|T_|B_); [F.box(-l_, l_, ry-1.7, ry-.35, v-.25, v+.25, mg, F_|K_|B_) for v in (-3, 0, 3)]; F.box(-.1, .1, ry-1.5, ry-.35, -3, 3, mg, R_|L_)
    for v0, v1 in ((4.35, 4.6), (-4.6, -4.35)): F.box(-l_, l_, ry-.7, ry+1.15, v0, v1, md, F_|K_|T_|B_)
    F.box(-l_, l_, ry-.62, ry-.54, 4.6, 4.66, M(PLAIN, '#ff2f8a' if m_[0] > -120 else '#ff8a1a', 6), F_|T_|B_); F.box(-l_, l_, ry-.62, ry-.54, -4.66, -4.6, M(PLAIN, '#ff2f8a' if m_[0] > -120 else '#ff8a1a', 6), K_|T_|B_)
    for v in (-2.4, -1.0, 1.0, 2.4): F.box(-l_, l_, ry, ry+.16, v-.04, v+.04, M(PLAIN, '#8a8e92', 0, 40), F_|K_|T_)
    if i % 16 == 0: lights.append(dict(x=round(m_[0], 2), y=ry-1.8, z=round(m_[1], 2), color='#ff5a9a' if m_[0] > -120 else '#ff9a4a', intensity=3.2, range=15, kind='neon'))
    if i % 32 == 0:
        for v in (-4.2, 4.2): F.box(-.1, .1, ry, ry+6.4, v-.1, v+.1, mg, ALL)
        F.box(-.08, .08, ry+5.9, ry+6.1, -4.3, 4.3, mg, ALL)
for v in (-1.7, 1.7): 
    for i in range(0, len(RL)-32, 32): t = np.linspace(0, 1, 7); a, b = RL[i]+np.array([-RT_[i][1], RT_[i][0]])*v, RL[i+32]+np.array([-RT_[i+32][1], RT_[i+32][0]])*v; tube(np.stack([a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t, ry+5.8-1.2*t*(1-t)*4*.4], 1), .025, mc) if max(np.abs(a).max(), np.abs(b).max()) < H2 else None
for x, z, tx, tz in L['pillars']:
    if max(abs(x), abs(z)) > H2+30: continue
    F = Fr((x, z), (-tz, tx), 2, chunk(*np.clip([x, z], -H2+1, H2-1))); F.box(-.85, .85, 0, ry-2.6, -.85, .85, md, F_|K_|R_|L_); F.box(-1., 1., ry-2.7, ry-1.7, -3.9, 3.9, md, ALL); F.box(-1.05, 1.05, 0, .5, -1.05, 1.05, M(PLAIN, '#d8a800'), F_|K_|R_|L_|T_)
    for s in (1, -1):
        G_ = Fr((x, z), (-tz*s, tx*s), 2, F.ck); [SG.poster(plane(G_, a, b, .86), w_, w_*1.42, 'danchi' if x < -120 else 'core', R, 0, .004) for a, b, w_ in ((R.uniform(-.2, .2), 1.9, .95), (R.uniform(-.4, .4), .85, .5))]
    F.box(-.86, .86, 3.4, 3.5, -.88, .88, M(PLAIN, '#ffffff', 5), F_|K_|R_|L_); F.light(0, 3.4, 1.5, '#cfe8ff', 2.4, 10, 'lamp'); F.light(0, 3.4, -1.5, '#cfe8ff', 2.4, 10, 'lamp')
# footbridges / start gantry
def gantry(F, y, v, s):
    pl = plane(F, 0, y, v); SG.panel(pl, 0, 0, 14.4, 2.8, '#050507', '#101010', 0, SG.FLAT, R, 0, SG.OK, 0.); c1, c2 = ('#ff4a8a', '#5cf6ff') if s > 0 else ('#ffd24a', '#8dff3a'); st = lambda c, e=4.2: (c, '#ffffff', SG.LED, e, SG.OK, .012)
    SG.run(pl, 'g8' if 'g8' in SG.SETS['jp']['bold'] else SG.SETS['jp']['bold'][0], '新港環状' if s > 0 else 'お疲れさまでした', 0 if s < 0 else -3.2, .45, 1.45, 7.6 if s > 0 else 13, st(c1), R); SG.run(pl, 'fm', 'SHINKO LOOP' if s > 0 else 'ONE MORE LAP?', 3.6 if s > 0 else 0, .45 if s > 0 else -.95, .95, 6, st(c2), R); s > 0 and SG.run(pl, 'g6', '路面凍結なし　雨　横滑り推奨', 0, -.95, .62, 13, st('#ffb030', 3), R); SG.log(pl, '新港環状' if s > 0 else 'お疲れさまでした', 'gantry', 'core', 3, 'h')
GUIDE = [('灯町', 'Akarimachi', '運河通り', 'Canal St'), ('港南', 'Konan', '第三埠頭', 'Pier Three'), ('北門', 'Kitamon', '首都高入口', 'Expressway'), ('龍の角', 'Dragon Corner', '市場裏', 'Market Back'), ('団地前', 'Danchi', '給水塔', 'Water Tower'), ('東運河', 'East Canal', '黄金寺', 'Golden Temple'), ('光町', 'Hikarimachi', '駅前広場', 'Station Sq'), ('南埠頭', 'South Quay', '観覧車', 'Ferris Wheel'), ('高架下', 'Under the Line', '湯の坂', 'Yunosaka'), ('夜光橋', 'Yako Bridge', '倉庫街', 'Warehouses')]
def guide_sign(F, u, y, v):
    a, a2, b, b2 = GUIDE.pop(0); pl = plane(F, u, y, v); SG.panel(pl, 0, 0, 4.7, 2.3, R.choice(['#0a57a8', '#0a57a8', '#0c7a4a']), '#ffffff', .22, SG.LINE, R, .12, SG.OK, .3); st = ('#ffffff', '#ffffff', SG.INK, .55, SG.OK, .01)
    for q, (j, e, ar) in enumerate(((a, a2, R.choice([90, 0])), (b, b2, R.choice([-90, 180])))): yy = .52-q*1.04; SG.run(pl, 'g6', j, -.35, yy+.1, .52, 2.6, st, R); SG.run(pl, 'fm', e, -.35, yy-.34, .24, 2.8, st, R); SG.run(pl, 'fm', f'{R.uniform(.3, 4.8):.1f} km', 1.72, yy, .3, .95, st, R)
    SG.run(pl, 'icon', 'arrow', -1.95, 0, .8, 1, st, R); SG.log(pl, a+b, 'guide', 'x', 2.3, 'h')
for b in L['foot']:
    n_ = np.array([b['nx'], b['nz']]); t = np.array([n_[1], -n_[0]]); F = Fr((b['x'], b['z']), t, 0); h = b['half']+2.4; F2 = F; y = 6.0; ms = M(PANEL, '#8a9698' if not b['start'] else '#2a2d33'); acc = '#ff1f8f' if b['start'] else R.choice(['#12c8ff', '#ffb03a', '#24ffb0'])
    F.box(-h, h, y, y+.5, -1.5, 1.5, ms, ALL)
    for v in (-1.5, 1.42): F.box(-h, h, y+1.55, y+1.63, v, v+.08, ms, ALL); [F.box(x-.03, x+.03, y+.5, y+1.6, v, v+.06, ms, SIDES|K_) for x in np.arange(-h, h+.1, .55)]; F.box(-h, h, y+.18, y+.27, v+(.09 if v > 0 else -.03), v+(.12 if v > 0 else 0), M(PLAIN, acc, 8), ALL)
    for s in (-1, 1): F.box(s*b['half']-.35, s*b['half']+.35, 0, y, -.35, .35, ms, F_|K_|R_|L_); F.box(s*b['half']-.36, s*b['half']+.36, 2.6, 2.7, -.36, .36, M(PLAIN, acc, 8), F_|K_|R_|L_)
    for s in (-1, 1):                 # stairs down along the pavement
        for k in range(20): yy = y-(k+1)*.29; F.box(s*(h-1.1)-.9, s*(h-1.1)+.9, yy, yy+.10, 1.5+k*.30, 1.84+k*.30, ms, ALL)
        for x in (s*(h-1.1)-.92, s*(h-1.1)+.92): F.quad([(x, y+.4, 1.5), (x, y-.1, 1.5), (x, .15, 7.6), (x, .6, 7.6)], ms, True); F.quad([(x, y+1.6, 1.5), (x, y+1.5, 1.5), (x, 1.5, 7.6), (x, 1.6, 7.6)], ms, True)
    for x in np.arange(-h+2, h-1, 4.): F.light(x, y-.8, 0, acc, 3, 11, 'neon')
    if b['start']:
        for s in (1, -1): v = 1.6*s; F.box(-7.4, 7.4, y+.6, y+3.6, min(v, v-.25*s), max(v, v-.25*s), M(PANEL, '#1a1c20'), ALL); gantry(F if s > 0 else Fr(F.o, -F.f, 0, F.ck), y+2.1, 1.63, s); F.light(0, y+1.5, 3*s, '#8dff3a' if s < 0 else '#ff6a3a', 7, 22, 'screen')
    else:
        for s in (1, -1): v = 1.62*s; F.box(-5.4 if s > 0 else .6, -.6 if s > 0 else 5.4, y-.1, y+2.3, min(v, v-.1*s), max(v, v-.1*s), M(PANEL, '#6a7076'), ALL); guide_sign(F if s > 0 else Fr(F.o, -F.f, 0, F.ck), -3, y+1.1, 1.64)
# roundabout island : ringed plinth for the hologram
cx, cz = base['roundabout']['x'], base['roundabout']['z']
for r, y0, y1, m in ((11, .14, .6, M(STONE)), (8, .6, 1.1, M(STONE)), (4.2, 1.1, 2.0, M(PANEL, '#3a3e44'))):
    for k in range(48): a, b = k/48*2*math.pi, (k+1)/48*2*math.pi; p, q = (cx+r*math.cos(a), cz+r*math.sin(a)), (cx+r*math.cos(b), cz+r*math.sin(b)); ck = chunk(cx, cz); quads.append(([(*q, y0), (*p, y0), (*p, y1), (*q, y1)], m, ck)); quads.append(([(*q, y1), (*p, y1), (cx, cz, y1), (cx, cz, y1)], m, ck)); quads.append(([(*q, y1-.12), (*p, y1-.12), (*p, y1-.05), (*q, y1-.05)], M(PLAIN, '#12c8ff', 8), ck)); o = 1.004; quads[-1] = ([(cx+(X-cx)*o, cz+(Z_-cz)*o, Y_) for X, Z_, Y_ in quads[-1][0]], *quads[-1][1:])
for k in range(10): a = k/10*6.283; place.append(('tree', cx+16*math.cos(a), .14, cz+16*math.sin(a), k, 1.1, None, None, 0)); place.append(('planter', cx+19.5*math.cos(a+.3), .14, cz+19.5*math.sin(a+.3), -(a+.3)+math.pi/2, 1, '#12c8ff', None, 0)); lights.append(dict(x=round(cx+12*math.cos(a), 2), y=3., z=round(cz+12*math.sin(a), 2), color='#2ad0ff', intensity=5, range=17, kind='neon'))
# ---------------- layout props -> placements
rails = []
for t, x, y, z, yaw, s, v in L['inst']:
    if t == 'signpost': t = 'signpost'
    mast = t == 'mast'
    if mast: t = 'lamp'; lights.append(dict(x=x+6*math.sin(yaw), y=16.5, z=z+6*math.cos(yaw), color='#e6fff6', intensity=9.5, range=46, kind='lamp'))
    col = None
    if t in ('scooter', 'bike'): col = ['#c01818', '#e8e4da', '#1a4a9a', '#2a2c30'][v]
    if t == 'container': col = ['#a83018', '#1a4a78', '#1f6a50', '#c88a18', '#8a8f92', '#6a2030'][v]
    if t == 'lamp': col = PAL[min(((math.hypot(l['x']-x, l['z']-z), l['dist']) for l in L['lots']))[1]][v % 2]
    if t == 'bollard': col = '#ffd9a0'
    if t == 'planter': col = '#ffd9a0'
    place.append((t, x, y, z, yaw, s, col, None, 0)); fx, fz = math.sin(yaw), math.cos(yaw); a = lambda o, y_, c, i, r, k: lights.append(dict(x=round(x+fx*o, 2), y=y_, z=round(z+fz*o, 2), color=c, intensity=i, range=r, kind=k))
    if t == 'lamp' and not mast: dd = min(((math.hypot(l['x']-x, l['z']-z), l['dist']) for l in L['lots']))[1]; a(3.1, 8.9, dict(core='#d4dcff', biz='#c8dcff', market='#ffd2a0', danchi='#ffe6c8', harbour='#c8fff0', soi='#dcffe8')[dd], 5.2, 22, 'lamp'); a(.3, 4.5, col, 1.6, 7, 'neon')
    if t == 'lamp2': a(.95, 5.1, '#d6ffe6', 5, 14, 'lamp')
    if t.startswith('vending'): a(.9, 1.1, '#e8f4ff', 2.6, 6, 'shop')
    if t == 'traffic': a(3.9, 5.5, '#30ffb0', 1.8, 9, 'neon')
    if t == 'crane': a(0, 27, '#ffd9a0', 6, 40, 'lamp')
def along(P, cl, name, step, off=0, col=None, dn=None):
    P = np.array(P); P = np.vstack([P, P[:1]]) if cl else P; d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(1, int(round(d[-1]/step))); st = d[-1]/n; q = lambda s: np.array([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])])
    for k in range(n):
        a, b = q(k*st), q((k+1)*st); m = (a+b)/2; t = (b-a)/(np.linalg.norm(b-a)+1e-9); g_ = -np.array([samp(GX, m), samp(GZ, m)]); f = np.array([-t[1], t[0]]); f = f if f@g_ > 0 else -f; place.append((name, m[0], 0. if name != 'rail' else .02, m[1], math.atan2(f[0], f[1]), 1., col, None, 0))
        if name == 'barrier':
            if k % 2 == 0: place.append(('chevron', m[0], .0, m[1], math.atan2(f[0], f[1]), 1., None, None, 0))
            if k % 3 == 0: lights.append(dict(x=round(m[0]+f[0]*.8, 2), y=1.0, z=round(m[1]+f[1]*.8, 2), color='#ffa030', intensity=1.8, range=6, kind='neon'))
for P, cl in L['rails']: along(P, cl, 'rail', 2.)
for P, cl in L['barriers']: along(P, cl, 'barrier', 3., 0, '#ff9a20')
for nm, x, z, yaw in (): pass
B0 = [(q, i) for q, i in enumerate(range(200, len(net.circ), 520))]
# ---------------- pier: flood-light masts, lit container stacks, the big pier sign
wz = base['waterZ']
for x in np.arange(-190, 62, 36.): place.append(('lamp', x, 0, wz+3.6, math.pi, 1.9, '#14e0c4', None, 0)); lights.append(dict(x=float(x), y=16.5, z=wz-3.5, color='#e6fff6', intensity=9.5, range=46, kind='lamp'))
for x in np.arange(-196, 66, 9.): lights.append(dict(x=float(x), y=1.6, z=wz+2.2, color=['#14e0c4', '#ff8a3a', '#14e0c4', '#3f8cff'][int((x+196)//27) % 4], intensity=4.2, range=15, kind='neon'))
F = Fr((-66, wz+7.5), (0, -1), 30); F.box(-14, 14, 4.2, 12.4, -.8, 0, M(PANEL, '#15181c'), ALL); [F.box(x-.25, x+.25, 0, 13, -1.4, -.9, M(RUST, '#7a8286'), ALL) for x in (-12, -4, 4, 12)]; pl = plane(F, 0, 8.3, .06); SG.run(pl, SG.SETS['jp']['serif'][0], '第三埠頭', 0, 1.0, 4.6, 24, ('#40ffe0', '#ffffff', SG.TUBE, 7, SG.OK, 0.), R, .12, tube=True); SG.run(pl, 'fm', 'PIER THREE', 0, -2.4, 1.7, 22, ('#ff8a3a', '#ffffff', SG.TUBE, 7, SG.HALF, 0.), R, .3, tube=True); SG.log(pl, '第三埠頭', 'pier', 'harbour', 7, 'n')
for y in (4.35, 12.2): F.box(-14, 14, y-.06, y+.06, 0, .12, M(PLAIN, '#14e0c4', 8), ALL)
[F.light(x, 8, 3, '#40ffe0', 7, 30, 'neon') for x in (-9, 0, 9)]
# ---------------- skyline ring + bay bridge: tapering, stepped, twinned, pierced, round and spired towers, each with its own light
rs = random.Random(5); SK = 1000
def fw_(F, y0, y1, lit, kd, cr, ac, cw=3.2, fh=4., last=True): F.ck = SK; F.win(-F.W/2, F.W/2, y0, y1, 0, max(3, round(F.W/cw)), max(3, round((y1-y0)/fh)), 5, rs.randrange(4000), lit, (kd, int(255*(cr if last else 0)), int(255*ac), rs.randrange(256)))
def spire(F, y, h, d, col='#2a2e34', r=.5): F.box(-r, r, y, y+h, -d/2-r, -d/2+r, M(PLAIN, col), F_|R_|L_|K_); F.box(-r*1.6, r*1.6, y+h, y+h+1.4, -d/2-r*1.6, -d/2+r*1.6, M(PLAIN, '#ff1a08', 14, 128, 3), F_|R_|L_|K_) if y+h > 95 else None
def cap(F, w, d, y, c=None, e=0): F.box(-w/2, w/2, y-.1, y, -d, 0, M(PLAIN, '#15181c'), T_); [F.box(-w/2-.1, w/2+.1, y-1., y+.3, -d-.1, .3, M(PLAIN, c, e), F_|R_|L_)] if e else None
def far_tower(x, z, w, d, h, a, lit=.5):
    f = np.array([math.sin(a), math.cos(a)]); u = np.array([f[1], -f[0]]); S = (np.array([x, z])+f*d/2, u, f, w, d); kd = rs.choices(range(8), [30, 10, 10, 9, 14, 12, 5 if h > 90 else 0, 3 if h > 90 else 0])[0]; cr, ac = rs.random(), rs.random(); c = SG.hsv(rs.choice([.02, .07, .1, .12, .5, .55, .6, .62, .85, .92, rs.random()]), rs.uniform(.1, .8), 1); e = rs.choice([0, 0, 3, 5, 6]); k = rs.choices(['box', 'step', 'taper', 'twin', 'gate', 'round', 'wedge', 'stack', 'crownbox', 'fin'], [18, 16, 11, 7, 4, 12, 9, 8, 9, 6])[0] if h > 50 else rs.choices(['box', 'step', 'wedge', 'stack', 'crownbox'], [5, 3, 1, 1, 1])[0]; cw, fh = rs.uniform(1.5, 2.7), rs.uniform(3.1, 4.1)
    def body(S, y0, y1, last=True):
        for F in frames(*S): fw_(F, y0, y1, lit, kd, cr, ac, cw, fh, last)
        F = frames(*S)[0]; F.ck = SK; cap(F, S[3], S[4], y1, c, e if last else 0); return F
    if k == 'box': F = body(S, 0, h); rs.random() < .6 and spire(F, h, rs.uniform(4, 26), d)
    elif k == 'step':
        n = rs.randint(2, 4); y = 0; Q = S
        for j in range(n): y1 = h*(1-(1-(j+1)/n)**1.5); F = body(Q, y, y1, j == n-1); y = y1; Q = inset(*Q, min(Q[3], Q[4])*rs.uniform(.08, .16)) if j < n-1 else Q
        spire(F, h, rs.uniform(6, 30), Q[4])
    elif k == 'taper':
        n = 7; Q = S; y = 0
        for j in range(n): y1 = h*(j+1)/n; F = body(Q, y, y1, j == n-1); y = y1; Q = inset(*Q, min(Q[3], Q[4])*.05) if j < n-1 else Q
        spire(F, h, h*rs.uniform(.12, .3), Q[4], '#c8d0d8', .35)
    elif k == 'twin':
        g = w*.12; hb = h*rs.uniform(.3, .75); 
        for s in (-1, 1): F = body((S[0]+u*s*(w/4+g/2), u, f, w/2-g, d), 0, h if s > 0 else h*rs.uniform(.75, 1)); spire(F, h, 9, d) if s > 0 else None
        F = Fr(S[0], f, w, SK); F.box(-g*1.5, g*1.5, hb, hb+6, -d*.7, -d*.3, M(PLAIN, c, 2.5), F_|K_|T_|B_)
    elif k == 'gate':
        for s in (-1, 1): body((S[0]+u*s*w*.36, u, f, w*.28, d), 0, h*.72, False)
        body(S, h*.72, h); F = Fr(S[0], f, w, SK); F.box(-w*.22, w*.22, h*.72-.6, h*.72, -d, 0, M(PLAIN, c, 4), B_)
    elif k in ('round', 'crownbox'):
        r = min(w, d)*.5; n = 8 if k == 'round' else 4; cc = S[0]-f*d/2
        if k == 'round':
            for i in range(n): t = a+i*2*math.pi/n; ff = np.array([math.sin(t), math.cos(t)]); F = Fr(cc+ff*r*math.cos(math.pi/n), ff, 2*r*math.sin(math.pi/n), SK); fw_(F, 0, h, lit, kd, cr, ac, cw, fh); F.box(-F.W/2, F.W/2, h-.8, h+rs.choice([.3, 2, 5]), -.1, .2, M(PLAIN, c, max(2, e)), F_|K_)
            spire(Fr(cc, f, 2, SK), h, rs.uniform(5, 24), 0)
        else:
            F = body(S, 0, h, False); t = rs.uniform(5, 14)
            for q in frames(*inset(*S, .6)): q.ck = SK; nn = rs.randint(4, 9); [q.box(-q.W/2+(i+.5)*q.W/nn-.25, -q.W/2+(i+.5)*q.W/nn+.25, h, h+t, -.4, 0, M(PLAIN, c, rs.choice([1.5, 3, 5])), SIDES) for i in range(nn)]; q.box(-q.W/2, q.W/2, h+t, h+t+.8, -.6, .1, M(PLAIN, c, 4), F_|T_)
    elif k == 'wedge':
        F = body(S, 0, h, False); t = min(h*.35, w*rs.uniform(.5, 1.1)); m = M(PLAIN, '#3a424c'); gl = M(PLAIN, c, rs.choice([.5, 1.5, 3])); F.quad([(-w/2, h, 0), (w/2, h, 0), (w/2, h+t, 0), (w/2, h+t, 0)], m, True); F.quad([(-w/2, h, 0), (w/2, h+t, 0), (w/2, h+t, -d), (-w/2, h, -d)], gl, True); F.quad([(w/2, h, 0), (w/2, h, -d), (w/2, h+t, -d), (w/2, h+t, 0)], m, True)
    elif k == 'stack':
        y = 0; n = rs.randint(3, 5)
        for j in range(n): y1 = h*(j+1)/n; o = rs.uniform(-.12, .12)*w; F = body((S[0]+u*o+f*rs.uniform(-.1, .1)*d, u, f, w*rs.uniform(.72, 1.), d*rs.uniform(.75, 1)), y, y1, j == n-1); y = y1
        spire(F, h, rs.uniform(3, 14), d)
    else: F = body(S, 0, h, False); F.box(-.5, .5, h*.15, h*1.16, -d, .9, M(PLAIN, '#c8d0dc', .3), F_|R_|L_|T_|K_); F.box(-.12, .12, h*.15, h*1.15, .9, 1., M(PLAIN, c, 7), F_|R_|L_)
for k in range(560):
    a = rs.uniform(0, 2*math.pi); r = 450+900*rs.random()**1.3; x, z = r*math.cos(a), r*math.sin(a)
    if max(abs(x), abs(z)) < 418 or (z > 380 and abs(x+60) < 330 and z < 900): continue
    far_tower(x, z, rs.uniform(16, 48), rs.uniform(16, 40), rs.uniform(35, 120)+(rs.random() < .14)*rs.uniform(60, 210), a+math.pi+rs.uniform(-.5, .5), rs.uniform(.14, .5))
F = Fr((-60, 620), (0, -1), 900, SK); mb = M(PLAIN, '#9aa8b0', .25)
F.box(-318, 318, 38, 42, -6, 6, M(PLAIN, '#39424a', .2), F_|B_|T_)
for s in (-1, 1):
    F.box(s*170-5, s*170+5, 0, 128, -6, 6, mb, F_|R_|L_); F.box(s*170-1.2, s*170+1.2, 128, 131, -1, 1, M(PLAIN, '#ff1a08', 14, 128, 3), F_)
    for k in range(60): t = (k+.5)/60; x = s*170*(1-t); y = 44+82*(1-t)**2; F.box(x-1.5, x+1.5, y-.5, y+.5, 6, 6.5, M(PLAIN, '#bfe8ff', 6), F_); x = s*(170+145*t); y = 126-84*t; F.box(x-1.5, x+1.5, y-.5, y+.5, 6, 6.5, M(PLAIN, '#bfe8ff', 6), F_)
for k in range(76): x = -314+k*8.3; F.box(x-.5, x+.5, 42, 43, 6, 6.4, M(PLAIN, '#ffc680', 9), F_)
def rdp(P, e):
    if len(P) < 3: return P
    keep = np.zeros(len(P), bool); keep[[0, -1]] = True; st = [(0, len(P)-1)]
    while st:
        a, b = st.pop()
        if b-a < 2: continue
        d = P[b]-P[a]; l = np.hypot(*d); q = P[a+1:b]-P[a]; h = np.abs(q[:, 0]*d[1]-q[:, 1]*d[0])/l if l > 1e-6 else np.hypot(q[:, 0], q[:, 1]); i = int(h.argmax())
        if h[i] > e: keep[a+1+i] = True; st += [(a, a+1+i), (a+1+i, b)]
    return P[keep]
# ---------------- bills on lamps and poles, menus on A-boards, liveries on containers: composed per piece
def local(p, lx, ly, lz, nx=0., nz=1., tilt=0.):
    n_, x, y, z, yaw = p[:5]; c, s_ = math.cos(yaw), math.sin(yaw); sc = p[5]; o = (x+(c*lx+s_*lz)*sc, y+ly*sc, z+(-s_*lx+c*lz)*sc); n = np.array([c*nx+s_*nz, tilt, -s_*nx+c*nz]); n /= np.linalg.norm(n); r = (n[2], 0, -n[0]) if not tilt else tuple(np.array([n[2], 0, -n[0]])/math.hypot(n[0], n[2])); u = np.cross(n, r); return SG.Pl(o, r, n, chunk(x, z), u)
LD = cKDTree([[l['x'], l['z']] for l in L['lots']])
def dist_at(x, z): return L['lots'][LD.query([x, z])[1]]['dist']
for p in list(place):
    n, x, y, z = p[:4]; D_ = dist_at(x, z) if n in ('lamp', 'pole', 'aboard', 'busstop', 'container') else None
    if n == 'lamp' and p[5] < 1.5:
        s0 = len(SG.PAN); st0 = R.random()
        for lz, nz in ((-.092, 1.), (-.138, -1.)): SG.poster(local(p, 0, 4.35, lz, 0, nz), .66, 1.26, D_, R, .32, .004, .15)
    elif n == 'pole': SG.poster(local(p, 0, 2.75, .197), .42, 1.08, D_, R, 0, .003, .8)
    elif n == 'aboard': SG.poster(local(p, 0, .52, .236, 0, 1., .16), .54, .92, D_, R, R.choice([0, 0, .8]), .004, .3)
    elif n == 'busstop': [SG.poster(local(p, lx, 1.3, -.05, nx, 0), .9, 2.0, D_, R, 1.1, .004, .1) for lx, nx in ((1.535, -1.), (1.735, 1.))]
    elif n == 'container':
        S_ = LX.shop('harbour', tr='port'); pl = local(p, R.uniform(-1.5, 1.), 1.5, 1.232); ink = R.choice(['#f2eee2', '#f2eee2', '#16181a', '#ffd24a', '#c8e8ff']); st = (ink, '#000000', SG.PAINT, 0., SG.OK, .0); f = SG.fonts(S_['lang'], R); sz = R.uniform(.7, 1.5)
        SG.run(pl, f, S_['name'], 0, 0, sz, 6.2, st, R, R.choice([0, 0, .15])); ic = R.choice(SG.ICONS); R.random() < .55 and SG.run(pl, 'fill' if ic in SG.FILL else 'icon', ic, -3.4 if R.random() < .5 else 3.6, .05, 1.5, 2, st, R); SG.run(local(p, 4.6, 2.2, 1.232), 'di', ''.join(R.choice('ABCDEFGHKLMNPRSTVXYZ') for _ in range(4))+f' {R.randint(100000, 999999)}', 0, 0, .3, 2, st, R); SG.log(pl, S_['name'], 'container/'+ink, 'harbour', sz, 'k')
# ---------------- parked cars: half on the pavement behind the rails, in yards, under tarpaulins; solid for the game
BODY = ['#d8dadc', '#15171a', '#8a9096', '#7a1a14', '#1a3a6a', '#e0c060', '#2a5a4a', '#b86a2a', '#6a7a8a', '#c8b89a', '#4a2a4a', '#9ac0c8', '#e8e4d8', '#3a4a3a', '#c84a5a', '#5a8a9a']
CARS = []; KIND = dict(kvan=(3.4, 1.5), ktruck=(3.4, 1.5), hatch=(3.7, 1.65), sedan=(4.6, 1.75), taxi=(4.6, 1.75), coupe=(4.4, 1.76), box=(5.6, 2.0), tarp=(4.4, 1.8)); rp = random.Random(77)
for l in L['lots']:
    if l['kind'] != 'street' or rp.random() > dict(core=.16, market=.3, harbour=.4, biz=.14, danchi=.42, soi=.36)[l['dist']]: continue
    k = rp.choices(list(KIND), dict(harbour=[4, 6, 1, 1, 0, 1, 7, 2], danchi=[6, 4, 5, 3, 1, 2, 1, 4], soi=[5, 5, 3, 1, 3, 2, 2, 2], market=[6, 7, 2, 0, 1, 1, 2, 1], biz=[1, 0, 2, 4, 6, 3, 1, 0], core=[2, 1, 2, 2, 7, 4, 1, 0])[l['dist']])[0]; ln, wd = KIND[k]
    if l['w'] < ln+2: continue
    f = np.array([l['fx'], l['fz']]); u = np.array([l['ux'], l['uz']]); t = rp.uniform(-1, 1)*(l['w']-ln-1.5)/2; q = np.array([l['x'], l['z']])+u*t+f*(wd/2+rp.uniform(.55, .85)); cor = [q+u*a*(ln/2+.15)+f*b*(wd/2+.1) for a in (-1, 0, 1) for b in (-1, 1)]
    if min(float(at(RD, c_, N, CELL)) for c_ in cor) < 1.5 or any(at(HM, c_, HN, HC) > 0 for c_ in cor) or any(np.hypot(*(q-c_[0])) < 8 for c_ in CARS) or any(np.hypot(q[0]-i[1], q[1]-i[3]) < ln/2+.9 for i in L['inst'] if i[0] in ('lamp', 'pole', 'tree', 'lamp2', 'traffic', 'busstop')): continue
    CARS.append((q, u, ln, wd)); place.append((k, q[0], .14, q[1], math.atan2(u[0], u[1])+(math.pi if rp.random() < .5 else 0), 1., rp.choice(BODY), None, 0))
gone = [i for i, p in enumerate(place) if p[0] in ('vending', 'crates', 'scooter', 'bike', 'aboard', 'bins', 'pot', 'gacha', 'person', 'stools', 'boxes', 'rack', 'bargain', 'gas', 'tyres', 'bench', 'umbrellas', 'statue', 'bags', 'cat') and p[2] < .5 and any(abs((p[1]-c_[0][0])*c_[1][0]+(p[3]-c_[0][1])*c_[1][1]) < c_[2]/2+.6 and np.hypot(p[1]-c_[0][0], p[3]-c_[0][1]) < 3.6 for c_ in CARS)]; place = [p for i, p in enumerate(place) if i not in set(gone)]
place = [((rp.choices(['hatch', 'sedan', 'kvan', 'coupe', 'tarp'], [4, 4, 4, 2, 1])[0], *p[1:6], rp.choice(BODY), *p[7:]) if p[0] == 'car' else p) for p in place]
FF = np.fromfile(os.path.join(HERE, 'work/field_base.bin'), '<f4').reshape(N, N) if os.path.exists(os.path.join(HERE, 'work/field_base.bin')) else np.fromfile(os.path.join(HERE, '../../public/assets/city/field.bin'), '<f4').reshape(N, N)
if not os.path.exists(os.path.join(HERE, 'work/field_base.bin')): FF.astype('<f4').tofile(os.path.join(HERE, 'work/field_base.bin'))
PX = grid(); FF = FF.copy()
for q, u, ln, wd in CARS:
    a = np.clip(((q-12+H2)/CELL).astype(int), 0, N); b = np.clip(((q+12+H2)/CELL).astype(int), 0, N); w_ = (slice(a[1], b[1]), slice(a[0], b[0])); g_ = PX[w_]-q; e = np.abs(g_@u)-ln/2; h_ = np.abs(g_@np.array([-u[1], u[0]]))-wd/2; FF[w_] = np.minimum(FF[w_], np.hypot(np.maximum(e, 0), np.maximum(h_, 0))+np.minimum(np.maximum(e, h_), 0))
FF.astype('<f4').tofile(OUT+'/field.bin'); F0_ = np.fromfile(os.path.join(HERE, 'work/field_base.bin'), '<f4').reshape(N, N); tight = (RD < .3) & (FF < 1.1) & (F0_ >= 1.1); print('parked cars', len(CARS), 'road cells newly within 1.1 m of an obstacle:', int(tight.sum())); assert not tight.any()
# ---------------- roadworks: a trench with lamps on a wide pavement, no closer than the rails
for l in [q for q in L['lots'] if q['kind'] == 'street' and q['w'] > 12]:
    if rp.random() > .06: continue
    f = np.array([l['fx'], l['fz']]); u = np.array([l['ux'], l['uz']]); q = np.array([l['x'], l['z']])+f*1.5+u*rp.uniform(-.2, .2)*l['w']
    if any(np.hypot(*(q-c_[0])) < 7 for c_ in CARS) or float(at(RD, q+f*.9, N, CELL)) < 1.5: continue
    y = math.atan2(f[0], f[1]); F = Fr(q, f, 5); [F.put('worklamp', a, .14, b, 1) for a, b in ((-2.4, .8), (-.8, .9), (.8, .9), (2.4, .8))]; F.box(-1.8, 1.8, .13, .15, -.5, .5, M(PLAIN, '#0c0b0a'), T_); F.put('rubble', 1.2, .14, -.7, 1); F.put('person', -.6, .14, -.8, 1, turn=.6); [F.put('cone', a, .14, b, 1) for a, b in ((-2.9, .2), (2.9, .3), (2.6, -.6))]; pl = plane(F, 0, .95, 1.02); SG.panel(pl, 0, 0, 1.5, .5, '#f2c010', '#15171a', .35, SG.BANDS, R, 0, SG.OK, .4); SG.run(pl, 'g8' if 'g8' in SG.SETS['jp']['bold'] else 'g9', rp.choice(['工事中', '通行止', '徐行', '足元注意', '水道工事', 'ご迷惑をおかけします']), 0, 0, .3, 1.4, ('#15171a', '#000000', SG.PAINT, 0., SG.OK, .004), R); F.light(0, 1, .8, '#ffa020', 3, 10, 'neon')
# ---------------- deal out variants and colours: always the ones whose nearest twin is farthest away
VAR = json.load(open(WORK+'/variants.json')); TINT = dict(scooter=['#c01818', '#e8e4da', '#1a4a9a', '#2a2c30', '#e0b020', '#2a7a5a', '#d87a9a', '#7ab0c0', '#8a5a3a', '#5a3a7a'], bike=['#c01818', '#e8e4da', '#1a4a9a', '#2a2c30', '#3aa08a', '#e0a020', '#b86aa0', '#8a9aa8'], container=['#a83018', '#1a4a78', '#1f6a50', '#c88a18', '#8a8f92', '#6a2030', '#d8d4c8', '#3a7a9a', '#5a4a8a', '#b86a3a', '#2a2e34', '#7a8a3a'], ac=['#ffffff', '#e8e0c8', '#d0d8d8', '#c8b8a0', '#a8b0a8', '#f0ece0', '#b89a7a', '#8a9088', '#c0c8d0'], person=['#1a1c22', '#6a2a2a', '#2a3a5a', '#c8b090', '#3a4a3a', '#8a8f96', '#b84a2a', '#e8e0d0'], pot=['#7a3d25', '#c8c4bc', '#2a5a7a', '#d8a040', '#3a3c40', '#8a9a8a'], bins=['#2b5a86', '#3f7a4a', '#8a8f92', '#c8a020', '#a83a2a'], tarp=['#6a7a88', '#3a5a8a', '#4a6a4a', '#8a8a84', '#7a5a4a'], bags=['#c8d0d6', '#e8e0a0', '#a8c8e0', '#30343a'], crates=['#c9a400', '#a51f14', '#1c4e9e', '#2f6d3a', '#d8d8d4', '#e07a1a'], umbrellas=['#ffffff'], dish=['#ffffff', '#c8b8a0', '#8a9098', '#d8d0d0'], laundry=['#c9cdd0', '#a8443c', '#e0b040', '#4a7a5a', '#44566a', '#b98aa0', '#d8c9a8', '#2a5a8a'])
from collections import defaultdict
grp = defaultdict(list)
for i, p in enumerate(place): grp[p[0]].append(i)
for t, ix in grp.items():
    nv = VAR.get(t, 1); tc = TINT.get(t)
    if nv == 1 and not tc: continue
    P = np.array([place[i][1:4:2] for i in ix]); K = [(v, c) for v in range(nv) for c in (tc or [None])]; last = np.full((len(K), len(ix)), 1e9, np.float32); Xp = [[] for _ in K]; rv = np.random.default_rng(len(ix))
    Vp = [[] for _ in range(nv)]
    for j, i in enumerate(ix):
        sc = np.empty(len(K), np.float32); nvd = np.array([min(400., np.sqrt(((np.asarray(q[-600:])-P[j])**2).sum(1)).min()) if q else 400. for q in Vp])
        for k, (v, c) in enumerate(K): sc[k] = nvd[v]*1.4+(min(400., np.sqrt(((np.asarray(Xp[k][-600:])-P[j])**2).sum(1)).min()) if Xp[k] else 400.)
        k = int((sc*rv.uniform(.8, 1, len(K))).argmax()); v, c = K[k]; Xp[k].append(P[j]); Vp[v].append(P[j]); p = place[i]; sj = rv.uniform(.94, 1.07) if t in ('ac', 'person', 'scooter', 'pot', 'tree', 'bike', 'cat') else 1.
        place[i] = (f'{t}{v}' if nv > 1 else t, *p[1:5], p[5]*sj, c or p[6], *p[7:])
print('total', len(boxes), 'boxes', len(quads), 'quads', len(wins), 'windows', len(sgn), 'signs', len(place), 'placements', len(lights), 'lights')
# ================= mesh assembly
MA = np.array(MATS, np.int32); B = np.array(boxes, np.float64); W = np.array(wins, np.float64); WMA = np.array(WM, np.int32)
def world(T, u, y, v): return np.stack([T[:, 0]+T[:, 2]*u+T[:, 4]*v, y, T[:, 1]+T[:, 3]*u+T[:, 5]*v], -1)
def pack_boxes(B):
    """boxes.bin: frames f32x6, then per box: frame u32, 6 x int16 (cm), material u16, faces u8, dark u8 (expanded to quads at load time)"""
    B = B[np.argsort(B[:, 14], kind='stable')]; fr, fi = np.unique(B[:, :6].astype(np.float32), axis=0, return_inverse=True); ext = np.round(B[:, 6:12]*(100 if True else 1)); big = np.abs(ext).max(1) > 32000; assert not big.any() or (B[big, 14] == SK).all()
    ext[big] = np.clip(ext[big], -32000, 32000); ck, st = np.unique(B[:, 14].astype(int), return_index=True); bits = np.array([bin(i).count('1') for i in range(64)])[B[:, 13].astype(int)]
    bufs = [fr.astype('<f4'), fi.astype('<u4').reshape(-1), ext.astype('<i2'), B[:, 12].astype('<u2'), B[:, 13].astype(np.uint8)]; open(OUT+'/boxes.bin', 'wb').write(b''.join(b.tobytes()+b'\0'*(-b.nbytes % 4) for b in bufs))
    e = [*st[1:], len(B)]; return dict(frames=len(fr), count=len(B), mats=MA.tolist(), chunks=[[int(c), int(a), int(b), int(bits[a:b].sum())] for c, a, b in zip(ck, st, e)]), int(bits.sum())*2
def emit_quads(Q):
    P = np.array([q[0] for q in Q], float)[:, :, [0, 2, 1]]; n = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]+1e-12; m = MA[[q[1] for q in Q]]; return P, np.repeat(n[:, None], 4, 1), np.repeat(m[:, None, :4], 4, 1), np.repeat(np.stack([m[:, 4], m[:, 5], m[:, 6], m[:, 6]*0+255], 1)[:, None], 4, 1)
IQ = np.array([[0, 1, 2, 0, 2, 3]]); idx = lambda n: (np.arange(n)[:, None]*4+IQ).ravel()
meta, tri = pack_boxes(B); print('box tris', tri); G = GLB(); qck = np.array([q[2] for q in quads]); # ---- who shows which film: every artwork runs on exactly one wall; the others play generated pictures from their own seed
BO = Image.open(WORK+'/boards.png').convert('RGB'); WIDE = [((i % 4)*1024, i//4*512, 1024, 512) for i in range(40)]; TALL = [((i % 8)*512, 5120+i//8*1024, 512, 1024) for i in range(16)]; rb = random.Random(3); rb.shuffle(WIDE); rb.shuffle(TALL)
SCREENS.sort(key=lambda s: -(s['w']*s['h'])**.5/(12+float(KC.query(s['c'])[0]))); sgn = []
for i, s in enumerate(SCREENS):
    q = s['w']/s['h']; pool = WIDE if 1.35 < q < 3 else TALL if q < .8 else None; r = pool.pop() if pool else None; ph = (rb.randrange(256), rb.randrange(256)); led = s['led'] or r is None; col = mean_(np.asarray(BO.crop((r[0], r[1], r[0]+r[2], r[1]+r[3])).resize((64, 64))).astype(float)) if r else rb.choice(PAL[s['D']])
    for k in s['ids']: lights[k]['color'] = col; lights[k]['intensity'] = round(min(10, 3.5+s['e']*1.4), 2)
    sgn.append((s['P'], r, s['e'] if led else 1.5, led, ph, q, s['ck'], max(s['w'], s['h']))); SG.LOG.append((round(float(s['c'][0]), 1), round(s['y'], 1), round(float(s['c'][1]), 1), round(float(s['n'][0]), 2), round(float(s['n'][1]), 2), f'art{r[0]}_{r[1]}' if r else '', f'screen/{r or ph}', s['D'], round(s['h'], 1), 'b'))
print('screens', len(sgn), 'art left', len(WIDE), len(TALL)); SG.AT.bake(OUT+'/glyphs.webp'); GI = SG.AT.g
# ---- tubes: outlines in the plane of their sign, swept into glass at load time
tp, tb, tq, tck = [], [], [], []; pid = {}
for pl, k, t, x, y, size, ink, mode, c, seed, r in sorted(SG.TUB, key=lambda q: q[0].ck):
    key = id(pl), c
    if key not in pid: pid[key] = len(tp); tp.append([*pl.p(0, 0, c+.012), *pl.r, *pl.u])
    fl = {SG.OK: 0, SG.DEAD: 0, SG.FLICKER: 4, SG.PULSE: 3, SG.BLINK: 5, SG.CHASE: 5}.get(mode, 0); co = (58, 54, 52) if mode == SG.DEAD else ink
    for P, cl in GI[k, t]['tubes']: P = rdp(np.asarray(P, float), max(.003, size*.0045)/size); Q = np.round((P*size+[x, y])*1000).clip(-32760, 32760).astype('<i2'); tq.append(Q); tb.append((pid[key], len(Q), int(cl), fl if mode != SG.DEAD else 255, *co, int(np.clip(size*15, 9, 46))*1)); tck.append(pl.ck)
tb = np.array(tb, np.int64); cks, st_ = np.unique(tck, return_index=True); npt = tb[:, 1]; po = np.r_[0, np.cumsum(npt)]; en = [*st_[1:], len(tb)]; seg = npt-1+tb[:, 2]
bufs = [np.array(tp, '<f4'), tb[:, 0].astype('<u4'), npt.astype('<u2'), tb[:, 2:8].astype(np.uint8), np.concatenate(tq)]; open(OUT+'/tubes.bin', 'wb').write(b''.join(b.tobytes()+b'\0'*(-b.nbytes % 4) for b in bufs)); TUBES = dict(planes=len(tp), polys=len(tb), pts=int(po[-1]), chunks=[[int(c), int(a), int(b), int(po[a]), int(npt[a:b].sum()), int(seg[a:b].sum())] for c, a, b in zip(cks, st_, en)]); print('tubes', len(tb), 'tris', int(seg.sum())*4, os.path.getsize(OUT+'/tubes.bin')//1024, 'KB')
bypan, bygly, byscr, GBIN = {}, {}, {}, []
[bypan.setdefault(q[12], []).append(q) for q in SG.PAN]; [bygly.setdefault(q[0].ck, []).append(q) for q in SG.GLY]; [byscr.setdefault(q[6], []).append(q) for q in sgn]
p24 = lambda c: float((c[0] << 16)+(c[1] << 8)+c[2]); R4 = lambda a: np.repeat(np.array(a)[:, None], 4, 1).reshape(-1, len(a[0]))
def sign_prims(ck):
    out = []; Q = byscr.get(ck)
    if Q: P = np.array([q[0] for q in Q], float)[:, :, [0, 2, 1]]; n = np.cross(P[:, 1]-P[:, 0], P[:, 3]-P[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; rc = np.array([(q[1][0]/4096, q[1][1]/8192, q[1][2]/4096, q[1][3]/8192) if q[1] else (0, 0, 1e-6, 1e-6) for q in Q]); r2 = np.where(rc[:, 2:3] < 1e-4, np.array([[0, 0, 1e-5, 1e-5]]), rc); UV = np.stack([r2[:, :2]+r2[:, 2:]*np.array(k) for k in ((0, 1), (1, 1), (1, 0), (0, 0))], 1); out.append(dict(P=P.reshape(-1, 3), N=np.repeat(n[:, None], 4, 1).reshape(-1, 3), UV=UV.reshape(-1, 2), W=np.repeat(r2[:, None], 4, 1).reshape(-1, 4), C=R4([(min(255, q[5]*32), min(255, np.clip(q[7]/.055, 72, 620)/640*255), 0, min(255, q[2]*32)) for q in Q]), M=R4([(0, 1 if q[3] else 0, *q[4]) for q in Q]), I=idx(len(Q)), mat=2))
    Q = bypan.get(ck)
    if Q: P = np.array([q[0] for q in Q], float).reshape(-1, 3); hw = np.array([(q[7]/2, q[8]/2) for q in Q]); UV = (hw[:, None]*np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])[None]).reshape(-1, 2); out.append(dict(P=P, N=R4([tuple(q[1]) for q in Q]), UV=UV, C=R4([(*q[2], q[3]) for q in Q]), M=R4([(q[4], q[5], q[6], 0) for q in Q]), W=R4([(q[7], q[8], p24(q[9]), round(q[10]*100)*10+q[11]) for q in Q]), I=idx(len(Q)), mat=3))
    Q = bygly.get(ck)
    if Q:
        P, UV, C, X, W_ = [], [], [], [], []
        for pl, k, t, x, y, size, ink, ink2, style, e, mode, seed, c, rot, sq in Q:
            g_ = GI[k, t]; x0, y0, w, h = g_['rect']; u, v, uw, vh = g_['uv']; cs = ((x0, y0), (x0+w, y0), (x0+w, y0+h), (x0, y0+h)); P += [pl.p(x+(b if rot else a*sq)*size, y+(-a if rot else b)*size, c) for a, b in cs]; UV += [(u, v+vh), (u+uw, v+vh), (u+uw, v), (u, v)]; C.append((*ink, min(255, e*16))); X.append((style, g_['page'], mode, seed)); W_.append((p24(ink2), size, 0, 0))
        GBIN.append((ck, len(Q), np.array(P, '<f4').tobytes(), np.array(UV).reshape(-1, 4, 2)[:, [0, 2]].reshape(-1, 4).__mul__(65535).round().astype('<u2').tobytes(), np.array([(*[int(round(v*127)) for v in q[0].n], 0) for q in Q], np.int8).tobytes(), np.array(C, np.uint8).tobytes(), np.array(X, np.uint8).tobytes(), np.array(W_, '<f4')[:, :2].tobytes()))
    return out
for ck in list(range(CH*CH))+[SK]:
    pr = []; a = []
    k = np.nonzero(qck == ck)[0]
    if len(k): a.append(emit_quads([quads[i] for i in k]))
    if a: P, N_, C, X = [np.concatenate(q).reshape(-1, q[0].shape[-1]) for q in zip(*a)]; pr.append(dict(P=P, N=N_, C=C, M=X, I=idx(len(P)//4), mat=0)); tri += len(P)//2
    w = W[W[:, 17] == ck]
    if len(w):
        T = w[:, :6]; u0, u1, y0, y1, v = w[:, 6:11].T; P = np.stack([world(T, u, y, v) for u, y in ((u0, y0), (u1, y0), (u1, y1), (u0, y1))], 1); n = np.repeat(np.stack([T[:, 4], T[:, 4]*0, T[:, 5]], 1)[:, None], 4, 1); nu, ny = w[:, 11], w[:, 12]; o = nu*0
        UV = np.stack([np.stack(q, 1) for q in ((o, o), (nu, o), (nu, ny), (o, ny))], 1); cw, ch = (u1-u0)/nu, (y1-y0)/ny; sk_ = w[:, 13] == 5; cw = np.where(sk_, nu, cw); ch = np.where(sk_, ny, ch); WW = np.repeat(np.stack([cw, ch, w[:, 13], w[:, 14]+w[:, 15]*.99], 1)[:, None], 4, 1); C = np.repeat(np.stack([w[:, 16]*0+255]*4, 1)[:, None], 4, 1); X = np.repeat(WMA[w[:, 16].astype(int)][:, None], 4, 1)
        pr.append(dict(P=P.reshape(-1, 3), N=n.reshape(-1, 3), C=C.reshape(-1, 4), M=X.reshape(-1, 4), UV=UV.reshape(-1, 2), W=WW.reshape(-1, 4), I=idx(len(w)), mat=1)); tri += 2*len(w)
    for q in sign_prims(ck): pr.append(q); tri += len(q['I'])//3
    if pr: G.mesh('skyline' if ck == SK else f'chunk_{ck}', pr)
G.save(OUT+'/city.glb'); print('city.glb', os.path.getsize(OUT+'/city.glb')//1024, 'KB', tri, 'tris')
# ---------------- placements: compact columns per type
by = {}
for n, x, y, z, yaw, s, c, c2, fl in place: by.setdefault(n, []).append([round(float(x), 2), round(float(y), 2), round(float(z), 2), round(float(yaw) % 6.2832, 3), round(float(s), 3), int((c or '#ffffff')[1:], 16), int((c2 or c or '#ffffff')[1:], 16), fl])
base['lights'] = [l for l in lights if abs(l['x']) < H2+5 and abs(l['z']) < H2+5]; json.dump(base, open(OUT+'/city.json', 'w'), separators=(',', ':')); open(OUT+'/glyphs.bin', 'wb').write(b''.join(b''.join(g[j] for g in GBIN) for j in range(2, 8))); by = dict(types=by, boxes=meta, tubes=TUBES, glyphs=[[int(g[0]), g[1]] for g in GBIN]); json.dump(by, open(OUT+'/placements.json', 'w'), separators=(',', ':'))
import builtins
by = by['types']; MI = [k for k in by if k not in INFO]; print('MISSING from the library', MI) if MI else None; print('placements', {k: len(v) for k, v in by.items()}); print('lib tris placed', sum(INFO[k]['tris']*len(v) for k, v in by.items() if k in INFO)); from collections import Counter; print(Counter(l['kind'] for l in base['lights']))
json.dump(dict(signs=SG.LOG, props=[[k, *p[:3], p[5]] for k, v in by.items() for p in v], wins=[[round(float(w[0]), 1), round(float(w[1]), 1), int(w[13]), int(w[14]), int(w[16]), int(w[17])] for w in W]), open(WORK+'/items_new.json', 'w'), separators=(',', ':'))
T = Counter(q[5] for q in SG.LOG if q[5]); print('signs logged', len(SG.LOG), 'texts', len(T), 'repeated', [(k, v) for k, v in T.most_common(12) if v > 1])
