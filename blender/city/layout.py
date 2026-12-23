"""Stage: road raster, lots, street furniture, collision field, markings. -> work/layout.json, field.bin, surface.bin"""
import json, os, sys, math
import numpy as np, contourpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from net import *
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get('CITY_OUT') or os.path.join(HERE, 'work/next/assets'); WORK = os.path.join(HERE, 'work'); os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7); net = Net(); G = grid(); RD, LOT, RR = net.road(G, True); H2 = SIZE/2
GZ, GX = np.gradient(RD, CELL)
def samp(F, P):
    P = np.asarray(P, float); q = (P+H2)/CELL-.5; q = np.clip(q, 0, N-1.001); i = q.astype(int); f = q-i; x, z = i[..., 0], i[..., 1]; fx, fz = f[..., 0], f[..., 1]
    return (F[z, x]*(1-fx)+F[z, x+1]*fx)*(1-fz)+(F[z+1, x]*(1-fx)+F[z+1, x+1]*fx)*fz
def away(P):
    g = np.stack([samp(GX, P), samp(GZ, P)], -1); return g/(np.linalg.norm(g, axis=-1, keepdims=True)+1e-9)
AX = -H2+(np.arange(N)+.5)*CELL
CG = contourpy.contour_generator(AX, AX, RD)
def contour(level, minlen=20):
    out = []
    for c in CG.lines(level):
        closed = np.allclose(c[0], c[-1]); L = np.hypot(*np.diff(c, axis=0).T).sum()
        if L > minlen: out.append((resample(c[:-1] if closed else c, closed, .75), closed))
    return out
# ---- districts
SEEDS = [('core', 40, 0), ('core', -60, 40), ('core', 100, 60), ('core', 45, -75), ('core', 165, 5), ('core', -130, 25), ('market', -95, 130), ('market', -200, 110), ('market', -30, 150), ('harbour', -70, 290), ('harbour', 40, 250), ('harbour', -240, 260),
         ('biz', 120, -120), ('biz', 250, -230), ('biz', 60, -230), ('biz', 280, -60), ('danchi', -200, -200), ('danchi', -300, -60), ('danchi', -90, -230), ('danchi', -130, -60), ('soi', 180, 170), ('soi', 260, 60), ('soi', 260, 280)]
def district(x, z): return min(SEEDS, key=lambda s: math.hypot(x-s[1], z-s[2]))[0]
# ---- elevated railway
RAIL = fillet([(-420, 150), (-200, 30, 120), (-60, -40, 160), (60, -72, 160), (200, -40, 150), (420, -70)], False)
RAILY = 9.6
rd_rail = seg_dist(G, RAIL, False)-6.5
occ = (rd_rail < 0) | (LOT < 2)             # blocked for buildings
WATERZ = 328.
occ |= RR < R_IN+2
occ |= (G[..., 1] > WATERZ-8) & (G[..., 0] > -205) & (G[..., 0] < 74)
# ---- lots
lots = []
def corners(c, u, f, w, d): return np.array([c+u*a*w/2-f*(0 if b else d) for a, b in ((-1, 1), (1, 1), (1, 0), (-1, 0))])
def inside(c, u, f, w, d, m=0.):
    """grid cells inside footprint; c is the middle of the front edge"""
    P = corners(c, u, f, w+2*m, d+m); a = np.clip(((P.min(0)+H2)/CELL-1).astype(int), 0, N-1); b = np.clip(((P.max(0)+H2)/CELL+2).astype(int), 0, N)
    g = G[a[1]:b[1], a[0]:b[0]]-c; x = g@u; y = -(g@f)
    return (slice(a[1], b[1]), slice(a[0], b[0])), (np.abs(x) < w/2+m) & (y > -m) & (y < d+m)
def perim(c, u, f, w, d):
    t = np.linspace(-.5, .5, 9)[:, None]; return np.vstack([c+u*w*t, c+u*w*t-f*d, c+u*w/2-f*d*(t+.5), c-u*w/2-f*d*(t+.5), c-f*d/2])
def try_lot(c, u, f, w, d, front, m=.0):
    P = perim(c, u, f, w, d)
    if np.abs(P).max() > H2-3 or samp(RD, P).min() < front-.35: return False
    s, k = inside(c, u, f, w, d, m)
    return not (occ[s] & k).any()
def put(c, u, f, w, d, h, st, dist, kind):
    s, k = inside(c, u, f, w, d, .12); occ[s] |= k
    vis = []                                     # which sides see a street: front, right, back, left
    for q, n in ((c, f), (c+u*w/2-f*d/2, u), (c-f*d, -f), (c-u*w/2-f*d/2, -u)): vis.append(float(samp(RD, q+n*1.5)))
    lots.append(dict(x=float(c[0]), z=float(c[1]), ux=float(u[0]), uz=float(u[1]), fx=float(f[0]), fz=float(f[1]), w=float(w), d=float(d), h=float(h), style=st, dist=dist, kind=kind, vis=vis, seed=len(lots)))
STY = dict(core=[('zakkyo', 5), ('arcade', 2.5), ('depato', 2), ('band', 1.5), ('glass', 1.5), ('grid', 1.5), ('brick', 1)],
    market=[('shophouse', 5), ('zakkyo', 3), ('brick', 2), ('kowloon', 3), ('arcade', 1)], harbour=[('warehouse', 5), ('brick', 1.5), ('parking', 1), ('grid', 1)],
    biz=[('glass', 4), ('band', 3), ('grid', 3), ('depato', 1.5), ('zakkyo', 1.5)], danchi=[('kowloon', 5), ('danchi', 4), ('capsule', 1.6), ('zakkyo', 2), ('shophouse', 1.5)],
    soi=[('kowloon', 3), ('shophouse', 3), ('zakkyo', 3), ('parking', 1.2), ('capsule', 1.4), ('brick', 2), ('danchi', 1.5)])
DIM = dict(zakkyo=(9, 15, 11, 17), arcade=(16, 26, 14, 20), depato=(24, 36, 18, 26), band=(18, 28, 14, 20), glass=(20, 32, 18, 26), grid=(16, 28, 14, 20), brick=(11, 18, 11, 16), shophouse=(7, 12, 10, 15),
    kowloon=(13, 24, 12, 18), danchi=(24, 38, 11, 14), capsule=(13, 19, 12, 17), parking=(24, 34, 16, 24), warehouse=(22, 38, 16, 26))
HT = dict(zakkyo=(22, 42), arcade=(14, 22), depato=(30, 48), band=(30, 62), glass=(55, 120), grid=(28, 58), brick=(16, 30), shophouse=(9, 16), kowloon=(26, 52), danchi=(28, 44), capsule=(28, 48), parking=(16, 24), warehouse=(10, 14))
def pick(dist):
    s = STY[dist]; p = np.array([q[1] for q in s]); return s[rng.choice(len(s), p=p/p.sum())][0]
for C, closed in contour(FRONT):
    n = len(C); i = 0; last = None
    while i < n-6:
        p = C[i]; ok = False
        dist = district(*p); st = pick(dist)
        if st == last and st not in ('zakkyo', 'shophouse', 'warehouse', 'kowloon'): st = pick(dist)
        w0 = rng.uniform(*DIM[st][:2])
        for w in (w0, w0*.75, 11, 8.5, 6.5):
            j = i+int(w/.75)
            if j >= n: continue
            q = C[j]; ch = q-p; L = np.linalg.norm(ch)
            if L < w*.8: continue
            u = ch/L; m = (p+q)/2; a = away(m); f = np.array([-u[1], u[0]]); f = f if f@a < 0 else -f
            # (u, up, f) must be right handed : u = (fz, -fx)
            u = np.array([f[1], -f[0]])
            for back in (0, .5, 1.1, 2.0):
                c = m-f*back
                P = c+u*np.linspace(-L/2, L/2, 9)[:, None]
                if samp(RD, P).min() >= FRONT-.3: break
            else: continue
            for d in (rng.uniform(*DIM[st][2:]), 12, 9, 6.5):
                if try_lot(c, u, f, L-.05, d, FRONT-.1 if back == 0 else FRONT-.35): ok = True; break
            if ok: break
        if not ok: i += 2; last = None; continue
        if w < DIM[st][0]*.8: st = 'zakkyo' if dist in ('core', 'biz', 'danchi') else 'shophouse'
        lo, hi = HT[st]; h = rng.uniform(lo, hi)*(1.15 if dist == 'biz' else 1)
        put(c, u, f, L-.05, d, h, st, dist, 'street'); last = st
        i = j+(1 if rng.random() < .8 else int(rng.uniform(2, 5)))
print('street lots', len(lots))
# infill towers behind
for size in ((30, 26), (22, 20), (15, 14)):
    cand = np.stack(np.meshgrid(np.arange(-H2+12, H2-8, 6.), np.arange(-H2+12, H2-8, 6.)), -1).reshape(-1, 2); rng.shuffle(cand)
    for p in cand:
        a = away(p); f = -a; u = np.array([f[1], -f[0]]); r = samp(RD, p)
        if r < 12: continue
        w, d = size[0]*rng.uniform(.8, 1.1), size[1]*rng.uniform(.8, 1.1)
        if try_lot(p, u, f, w, d, FRONT+3, .8):
            dist = district(*p)
            if dist == 'harbour': st = 'warehouse' if rng.random() < .6 else 'grid'
            else: st = rng.choice(dict(core=['glass', 'band', 'grid'], biz=['glass', 'glass', 'band'], market=['kowloon', 'danchi', 'grid'], danchi=['danchi', 'kowloon'], soi=['danchi', 'kowloon', 'grid'])[dist])
            lo, hi = dict(core=(55, 135), biz=(70, 150), market=(28, 60), harbour=(12, 30), danchi=(35, 62), soi=(30, 70))[dist]
            put(p, u, f, w, d, rng.uniform(lo, hi) if st != 'warehouse' else rng.uniform(10, 14), str(st), dist, 'infill')
print('all lots', len(lots))
# ---- furniture (type, x, y, z, yaw, scale, flag)
inst = []; solids = []; cables = []
def add(t, p, yaw, y=0., s=1., v=0): inst.append([t, float(p[0]), float(y), float(p[1]), float(yaw), float(s), int(v)])
def yaw_f(f): return math.atan2(f[0], f[1])          # model front (+z) -> direction f
def solid_box(c, u, hw, hd): solids.append(('b', float(c[0]), float(c[1]), float(u[0]), float(u[1]), float(hw), float(hd)))
def solid_c(p, r): solids.append(('c', float(p[0]), float(p[1]), float(r)))
for l in lots: 
    c = np.array([l['x'], l['z']]); f = np.array([l['fx'], l['fz']]); u = np.array([l['ux'], l['uz']]); solid_box(c-f*l['d']/2, u, l['w']/2, l['d']/2)
# junction-ness: kerb far from every single road edge -> fillet area
P0 = G; dc = seg_dist(G, net.circ, True)-W_CIRC/2; ds = np.min([seg_dist(G, c, False)-w/2 for _, w, c in net.side], 0)
JN = np.maximum(dc, ds)                      # small only where both a side road and the circuit are near
rails = []; barriers = []; K_ = contour(0.0); 
inb = lambda p, m=6: np.abs(p).max() < H2-m
for C, closed in contour(.5):
    n = len(C); T = tangents(C, closed); A = away(C); jn = samp(JN, C); isc = samp(dc, C) < 1.2; lot = samp(LOT, C) < 3; island = np.hypot(*(C-RCC).T) < R_IN+3
    cur = np.abs((T*np.roll(A, -10, 0)).sum(1))
    if island.all(): 
        barriers.append((C.tolist(), True)); continue
    south = C[:, 1] > WATERZ-8
    # barrier along the quay
    run = []; mode = None
    phase = rng.uniform(0, 100)
    kap = np.abs(np.gradient(np.unwrap(np.arctan2(T[:, 1], T[:, 0]))))/.75; kap = np.convolve(np.pad(kap, 15, mode='wrap' if closed else 'edge'), np.ones(31)/31, 'valid')
    for i in range(n+1):
        if i == n: m = None
        elif lot[i]: m = 'bar'
        elif jn[i] < 4.5: m = None
        elif isc[i]:
            s = (i*.75+phase) % 74
            m = 'bar' if kap[i] > 1/75 and s < 60 else 'rail' if s < 47 else None
        else: m = 'rail' if (i*.75+phase) % 60 < 18 else None
        if m != mode:
            if mode and len(run) > 7: (barriers if mode == 'bar' else rails).append((run, False))
            run = []; mode = m
        if m: run.append(C[i].tolist())
for C, cl in rails+barriers:
    r = .12 if [C, cl] in [] else .2
    for a, b in zip(C[::2], C[2::2]+([C[0]] if cl else [])): solids.append(('s', *map(float, a), *map(float, b), r))
railpts = np.array([p for C, _ in rails+barriers for p in C])
from scipy.spatial import cKDTree
RT = cKDTree(railpts)
frontP = np.array([[l['x'], l['z']] for l in lots])
# lamps, poles, trees, machines ...
lampN = 0
for C, closed in contour(1.15):
    n = len(C); jn = samp(JN, C); isc = samp(dc, C) < 2.2; A = away(C); lot = samp(LOT, C) < 4; k0 = int(rng.uniform(0, 20))
    if np.hypot(*(C-RCC).T).max() < R_IN+4: continue
    lastpole = None
    for i in range(k0, n-3):
        p, f = C[i], -A[i]; d = i-k0
        if not inb(p, 8) or (p[1] > WATERZ-10 and lot[i]): continue
        if isc[i] or lot[i]:
            if d % 36 == 0 and jn[i] > 3: add('lamp', p, yaw_f(f), 0, 1, rng.integers(0, 3)); solid_c(p, .16)
            elif d % 36 == 18 and jn[i] > 4 and not lot[i]:
                t = rng.choice(['tree', 'none', 'none', 'planter', 'signpost', 'pole'], p=[.24, .16, .12, .2, .16, .12])
                if t == 'tree': add('tree', C[i]+A[i]*.2, rng.uniform(0, 6), .14, rng.uniform(.85, 1.2)); solid_c(C[i]+A[i]*.2, .2)
                elif t == 'planter': add('planter', C[i]+A[i]*.2, yaw_f(f), .14)
                elif t == 'signpost': add('signpost', p, yaw_f(f)+math.pi/2*0, .14, 1, rng.integers(0, 4)); solid_c(p, .1)
                elif t == 'pole': add('pole', p, yaw_f(f), 0); solid_c(p, .2)
            if d % 5 == 2 and jn[i] < 5 and jn[i] > .8 and not lot[i]: add('bollard', p-A[i]*.55, 0, .14); solid_c(p-A[i]*.55, .1)
        else:
            if d % 34 == 0 and jn[i] > 5:
                add('pole', p, yaw_f(f), 0); solid_c(p, .2)
                if lastpole is not None and np.hypot(*(p-lastpole)) < 34:
                    for h, o in ((9.6, -.7), (9.6, 0), (9.6, .7), (8.2, .25), (7.4, .25), (6.9, .3), (6.6, .2)): cables.append([*map(float, lastpole+T0*0), *map(float, p), h, o, float(rng.uniform(.35, 1.0))])
                lastpole = p
                T0 = 0
            elif d % 34 == 17 and jn[i] > 4:
                add('lamp2', p, yaw_f(f), 0); solid_c(p, .14)
    # cables across street between facing poles
T0 = 0
# things against the building fronts
for l in lots:
    if l['kind'] != 'street' or l['dist'] == 'harbour': continue
    c = np.array([l['x'], l['z']]); f = np.array([l['fx'], l['fz']]); u = np.array([l['ux'], l['uz']]); y = yaw_f(f)
    k = np.arange(-l['w']/2+1, l['w']/2-1, 1.25); rng.shuffle(k); used = 0
    for x in k[:max(2, len(k)//2)]:
        r = rng.random(); p = c+u*x
        if r < .20: add('vending', p+f*.45, y, .14, 1, rng.integers(0, 4)); 
        elif r < .30: add('crates', p+f*.6, y+rng.uniform(-.2, .2), .14)
        elif r < .42: add('scooter', p+f*1.1, y+math.pi/2+rng.uniform(-.25, .25), .14, 1, rng.integers(0, 4))
        elif r < .52: add('bike', p+f*1.0, y+math.pi/2+rng.uniform(-.3, .3), .14, 1, rng.integers(0, 4))
        elif r < .60: add('aboard', p+f*1.3, y+rng.uniform(-.3, .3), .14, 1, rng.integers(0, 6))
        elif r < .68: add('bins', p+f*.55, y, .14)
        elif r < .74: add('pot', p+f*.45, rng.uniform(0, 6), .14, rng.uniform(.8, 1.3))
        elif r < .77: add('gacha', p+f*.4, y, .14)
# traffic lights + zebra crossings at the side road mouths
marks = []; Ppoly = lambda *a: marks.append(list(a))
def ribbon(c, t, n, a, b): return [(c+t*x+n*y).tolist() for x, y in a+b[::-1]]
mouths = []
for name, w, c in net.side:
    T = tangents(c, False)
    for e in (0, 1):
        k = c if e == 0 else c[::-1]; t = T if e == 0 else -T[::-1]
        d1 = samp(dc, k); d2 = np.hypot(*(k-RCC).T)-R_OUT; m = (d1 > 5.5) & (d2 > 5) & (samp(LOT, k) > 5)
        if name in ('ura', 'tera'): 
            o = [q for nm, ww, q in net.side if nm == 'chuo'][0]; m &= seg_dist(k, o, False) > 12
        i = np.nonzero(m)[0]
        if len(i) == 0 or i[0] > 60: continue
        i = i[0]; mouths.append((name, w, k[i], t[i]))
def zebra(p, t, w, ln=3.4):
    n = np.array([-t[1], t[0]]); x = -w/2+.6
    while x < w/2-.6: marks.append(['fill', 'R', [(p+n*a+t*b).tolist() for a, b in ((x, 0), (x+.45, 0), (x+.45, ln), (x, ln))]]); x += .95
for name, w, p, t in mouths:
    n = np.array([-t[1], t[0]]); zebra(p, t, w)
    marks.append(['fill', 'R', [(p+n*a+t*b).tolist() for a, b in ((w/2-.4, 5), (.2, 5), (.2, 5.45), (w/2-.4, 5.45))]])
    marks.append(['text', 'R', '止まれ', *(p+t*10+n*w/4).tolist(), *(-t).tolist(), 2.1, 2.2])
    for s in (-1, 1):
        q = p+n*s*(w/2+1.1)-t*.5
        a = away(q[None])[0]; q = q+a*max(0, 1.0-samp(RD, q)); add('traffic', q, math.atan2(-n[0]*s, -n[1]*s), .14, 1, 0 if s > 0 else 1); solid_c(q, .14)
# circuit crossings
Lc = len(net.circ); Tc = tangents(net.circ, True); S0 = None
start_i = int(np.argmin(np.hypot(*(net.circ-np.array([-75., net.circ[np.argmin(np.hypot(*(net.circ-np.array([-75, 55])).T)), 1]])).T)))
net.circ = np.roll(net.circ, -start_i, 0); Tc = np.roll(Tc, -start_i, 0); net.width = np.roll(net.width, -start_i)
crossS = []
for s in range(120, Lc-60, 1):
    if crossS and s-crossS[-1] < 210: continue
    p = net.circ[s]
    if samp(ds, p) < 14 and samp(ds, p) > 9 and samp(LOT, p) > 10 and np.hypot(*(p-RCC)) > 70: crossS.append(s)
for s in crossS:
    zebra(net.circ[s], Tc[s], W_CIRC, 3.8); n = np.array([-Tc[s][1], Tc[s][0]])
    for b, sg in ((-2.2, -1), (6.0, 1)): marks.append(['fill', 'R', [(net.circ[s]+n*a+Tc[s]*c).tolist() for a, c in ((sg*.2, b), (sg*(W_CIRC/2-.5), b), (sg*(W_CIRC/2-.5), b+.45), (sg*.2, b+.45))]])
# line painting
def runs(C, mask, closed=False):
    out = []; r = []
    for i, m in enumerate(mask):
        if m: r.append(C[i].tolist())
        elif r: out.append(r) if len(r) > 3 else None; r = []
    if len(r) > 3: out.append(r)
    return out
Nc = np.stack([-Tc[:, 1], Tc[:, 0]], 1); cz = np.zeros(Lc, bool)
for s in crossS: cz[s-3:s+8] = True
dR = np.hypot(*(net.circ-RCC).T); free = ~cz & (dR > 60)
for o, ch, wd, dash in ((-7.35, 'R', .16, 0), (7.35, 'R', .16, 0), (-.16, 'G', .13, 0), (.16, 'G', .13, 0), (-3.8, 'R', .15, 1), (3.8, 'R', .15, 1)):
    P = net.circ+Nc*o; m = free & (samp(ds, P) > (.6 if abs(o) > 7 else -1)) & (samp(LOT, P) > (1 if abs(o) > 7 else -99))
    for r in runs(P, m): marks.append(['dash' if dash else 'line', ch, wd, r]+([5, 6] if dash else []))
for name, w, c in net.side:
    T = tangents(c, False); nn = np.stack([-T[:, 1], T[:, 0]], 1); d1 = np.minimum(samp(dc, c), np.hypot(*(c-RCC).T)-R_OUT)
    oth = np.min([seg_dist(c, q, False)-ww/2 for nm, ww, q in net.side if nm != name], 0)
    for o in (-w/2+.45, w/2-.45, 0):
        P = c+nn*o; m = (d1 > 10) & (oth > (9 if o == 0 else 7)); 
        for r in runs(P, m): marks.append(['line', 'R', .14, r] if o else ['dash', 'G' if w > 11 else 'R', .13, r, 3, 4])
    i = len(c)//2; add_txt = '30' if w < 12 else '40'
    marks.append(['text', 'G', add_txt, *(c[i]-nn[i]*w/4).tolist(), *T[i].tolist(), 1.9, 2.2])
# roundabout rings
an = np.linspace(0, 2*np.pi, 260)
ring = lambda r: (RCC+r*np.stack([np.cos(an), np.sin(an)], 1)).tolist()
marks += [['line', 'G', .2, ring(R_IN+.9)], ['line', 'G', .2, ring(R_IN+1.4)], ['dash', 'R', .15, ring(31), 3, 3.5], ['dash', 'R', .15, ring(39), 3, 3.5]]
for a in np.arange(0, 2*np.pi, np.pi/3):
    r = 35; p = RCC+r*np.array([np.cos(a), np.sin(a)]); marks.append(['arrow', 'R', *p.tolist(), math.sin(a), -math.cos(a), 5.])
# arrows & texts on circuit
for s in range(60, Lc, 130):
    if free[s] and samp(ds, net.circ[s]) > 12:
        for o in (2, 6) : marks.append(['arrow', 'R', *(net.circ[s]-Nc[s]*o).tolist(), *Tc[s].tolist(), 4.6])
        for o in (2, 6): marks.append(['arrow', 'R', *(net.circ[s]+Nc[s]*o).tolist(), *(-Tc[s]).tolist(), 4.6])
for s in range(125, Lc, 260):
    if free[s] and samp(ds, net.circ[s]) > 12: marks.append(['text', 'R', ['徐行', 'SLOW', '60'][s//260 % 3], *(net.circ[s]+Nc[s]*-3.9).tolist(), *Tc[s].tolist(), 2.3, 2.3])
for s in range(95, Lc-40, 290):
    for q in range(s, s+60):
        p = net.circ[q]+Nc[q]*(-(W_CIRC/2+2.95))
        if samp(ds, p) > 13 and samp(LOT, p) > 8 and dR[q] > 65 and not any(math.hypot(i[1]-p[0], i[3]-p[1]) < 3.4 for i in inst): add('busstop', p, yaw_f(Nc[q]), .14); solid_box(p, Tc[q], 2.1, .75); break
# start line, grid
c0, t0, n0 = net.circ[0], Tc[0], Nc[0]
for a in range(16):
    for b in range(3):
        if (a+b) % 2: marks.append(['fill', 'R', [(c0+n0*(-8+a+x)*.96+t0*(b*.9+y)).tolist() for x, y in ((0, 0), (1, 0), (1, .9), (0, .9))]])
gridp = []
for k in range(8):
    s = -(6+k*7); o = -3.6 if k % 2 == 0 else 3.6; p = net.circ[s]+Nc[s]*o; t = Tc[s]; gridp.append(dict(x=p[0], z=p[1], h=math.atan2(-t[1], t[0])))
    n = Nc[s]; marks.append(['line', 'R', .16, [(p+t*a+n*b).tolist() for a, b in ((-1, -1.35), (2.7, -1.35), (2.7, 1.35), (-1, 1.35))]])
# harbour: parking stalls, big hatched drift circles
x0, z0, x1, z1 = HARBOUR
for x in np.arange(x0+8, x1-8, 2.8):
    marks.append(['line', 'R', .12, [[x, z1-1.2], [x, z1-6.4]]])
    if x < x0+70 or x > x1-60: marks.append(['line', 'R', .12, [[x, z0+38], [x, z0+48.]]]) if False else None
for cx in (-122, -12):
    a = np.linspace(0, 2*np.pi, 160); o = np.array([cx, 278.])
    for r, ch in ((9, 'G'), (17, 'R')): marks.append(['dash', ch, .3, (o+r*np.stack([np.cos(a), np.sin(a)], 1)).tolist(), 2, 1.6])
    marks.append(['text', 'R', 'DRIFT', cx, 278., 0, -1, 3.2, 1.]); add('cone', (cx, 282.5), 0)
marks.append(['text', 'R', '港 第三埠頭', -66, 300., 0, -1, 5, 1.])
for k in range(26):
    a = rng.uniform(0, 6.28); cx = rng.choice([-122, -12]); add('cone', (cx+20.5*math.cos(a), 278+20.5*math.sin(a)), 0)
for a in (0, math.pi): add('mast', (-67., 284.), a, 0, 1.9)
solid_c((-67., 284.), .8)
# manholes
manh = []
for C in [net.circ]+[c for _, _, c in net.side]:
    for i in range(20, len(C)-10, 47):
        p = C[i]+rng.uniform(-3.5, 3.5, 2); manh.append([float(p[0]), float(p[1])]); marks.append(['ring', *p.tolist(), .42])
steam = [m for m in manh if rng.random() < .28]
# quay side: containers, cranes
ct = []
for x in np.arange(-196, 66, 13.2):
    for z in (WATERZ+6, WATERZ+9.4, WATERZ+20, WATERZ+23.4, WATERZ+38):
        if abs(x+66) < 16 and z < WATERZ+30: continue
        for lv in range(rng.integers(0, 5)): ct.append([x, z, lv]); add('container', (x, z), 0, lv*2.6, 1, rng.integers(0, 6))
for x in (-150, 20): add('crane', (x, WATERZ+30), 0)
solids.append(('s', -205., WATERZ+4.6, 75., WATERZ+4.6, .8))
# railway pillars
s = 6; pil = []; Tr = tangents(RAIL, False)
rr = samp(RD, np.clip(RAIL, -H2+2, H2-2))
while s < len(RAIL):
    if rr[s] > 1.6:
        p = RAIL[s]; pil.append([*map(float, p), *map(float, Tr[s])]); 
        if inb(p, 2): solid_c(p, 1.05)
        nxt = s+24; 
        if nxt < len(RAIL) and rr[nxt] <= 1.6:
            back = nxt
            while back > s+8 and rr[back] <= 1.6: back -= 1
            fwd = nxt
            while fwd < len(RAIL) and rr[fwd] <= 1.6: fwd += 1
            nxt = back if back > s+9 else fwd
        s = nxt
    else: s += 1
# footbridges
foot = []
for s in (3, 520, 1210, 1800, 2440):
    best = None
    for q in range(s-30 if s > 30 else s, s+30):
        p = net.circ[q % Lc]
        sc = min(samp(ds, p), 40)+min(samp(rd_rail, p), 40)*.5+min(samp(LOT, p), 25)*3
        if best is None or sc > best[0]: best = (sc, q % Lc)
    q = 3 if s == 3 else best[1]; foot.append(dict(x=float(net.circ[q][0]), z=float(net.circ[q][1]), nx=float(Nc[q][0]), nz=float(Nc[q][1]), half=W_CIRC/2+1.6, start=s == 3))
    for sg in (-1, 1):
        pp = net.circ[q]+Nc[q]*sg*(W_CIRC/2+1.6)
        solid_c(pp, .45)
# ---- collision field: analytic primitives on a coarse far field
F = np.full((N, N), 40., np.float32); PX = G.astype(np.float32)
def win(x0, z0, x1, z1, m):
    a = np.clip(((np.array([x0-m, z0-m])+H2)/CELL).astype(int), 0, N); b = np.clip(((np.array([x1+m, z1+m])+H2)/CELL+1).astype(int), 0, N); return slice(a[1], b[1]), slice(a[0], b[0])
for q in solids:
    if q[0] == 'b':
        _, x, z, ux, uz, hw, hd = q; R = math.hypot(hw, hd); w = win(x-R, z-R, x+R, z+R, 38); g = PX[w]-np.array([x, z], np.float32)
        a = np.abs(g[..., 0]*ux+g[..., 1]*uz)-hw; b = np.abs(-g[..., 0]*uz+g[..., 1]*ux)-hd; d = np.hypot(np.maximum(a, 0), np.maximum(b, 0))+np.minimum(np.maximum(a, b), 0)
    elif q[0] == 'c': _, x, z, r = q; w = win(x, z, x, z, 14); g = PX[w]-np.array([x, z], np.float32); d = np.hypot(g[..., 0], g[..., 1])-r
    else:
        _, ax, az, bx, bz, r = q; w = win(min(ax, bx), min(az, bz), max(ax, bx), max(az, bz), 30); g = PX[w]-np.array([ax, az], np.float32); e = np.array([bx-ax, bz-az]); k = np.clip((g@e)/(e@e+1e-9), 0, 1)
        d = np.hypot(g[..., 0]-k*e[0], g[..., 1]-k*e[1])-r
    F[w] = np.minimum(F[w], d)
edge = H2-1.5-np.abs(PX).max(-1); F = np.minimum(F, edge)
F.astype('<f4').tofile(os.path.join(OUT, 'field.bin'))
surf = np.where(RD > 0, 1, np.where((LOT < 1) | (RR < R_OUT), 2, 0)).astype(np.uint8); surf[(LOT < 1) & (RD <= 0)] = 2
surf.tofile(os.path.join(OUT, 'surface.bin'))
fc = samp(F, net.circ); print('field on centreline min', fc.min(), 'at', net.circ[fc.argmin()], 'clear width min', 2*fc.min()); assert fc.min() > 6.5
# widths, checkpoints, spawns
ci = np.arange(0, Lc, 4); H = lambda t: float(math.atan2(-t[1], t[0]))
cps = [dict(x=float(net.circ[s][0]), z=float(net.circ[s][1]), h=H(Tc[s]), halfWidth=9.5) for s in np.linspace(0, Lc, 25)[:-1].astype(int)]
spawns = []
for x in np.linspace(-150, 20, 6): spawns.append(dict(x=float(x), z=258., h=math.pi/2 if False else 0.))
for s in range(150, Lc, 300): spawns.append(dict(x=float(net.circ[s][0]+Nc[s][0]*3.8), z=float(net.circ[s][1]+Nc[s][1]*3.8), h=H(Tc[s])))
for nm, w, c in net.side[:8]: T = tangents(c, False); i = len(c)//2; spawns.append(dict(x=float(c[i][0]), z=float(c[i][1]), h=H(T[i])))
for q in spawns+gridp: assert samp(F, [q['x'], q['z']]) > 2.2, (q, samp(F, [q['x'], q['z']]))
zones = [dict(name='Hikari Circle', x=float(RCC[0]), z=float(RCC[1]), r=48), dict(name='Pier Three', x=-65, z=275, r=95)]
for nm, x, z in (('Danchi Hairpin', -205, -310), ('Northgate Sweep', 215, -295), ('Dragon Elbow', -250, 117), ('Canal Bend', -240, 280), ('East Esses', 245, -108), ('Lantern Hairpin', 255, 300)): zones.append(dict(name=nm, x=x, z=z, r=48))
r1 = lambda a: np.round(a, 2).tolist()
city = dict(size=SIZE, field=dict(file='field.bin', n=N, cell=CELL), surface=dict(file='surface.bin', n=N, cell=CELL),
    circuit=dict(points=r1(net.circ[ci]), width=r1(net.width[ci]), length=Lc, start=dict(x=float(c0[0]), z=float(c0[1]), h=H(t0)), grid=gridp, checkpoints=cps), spawns=spawns,
    roads=[dict(name=nm, points=r1(c[::4].tolist()+[c[-1].tolist()]), width=w) for nm, w, c in net.side], driftZones=zones, roundabout=dict(x=float(RCC[0]), z=float(RCC[1]), rIn=R_IN, rOut=R_OUT), harbour=list(HARBOUR), waterZ=WATERZ, lights=[], steam=steam, rail=dict(points=r1(RAIL[::4]), y=RAILY))
json.dump(city, open(os.path.join(WORK, 'city_base.json'), 'w')); json.dump(city, open(os.path.join(OUT, 'city.json'), 'w'))
json.dump(dict(lots=lots, inst=inst, cables=[c for c in cables], rails=rails, barriers=barriers, pillars=pil, foot=foot, rail=RAIL.tolist(), steam=steam, mouths=[[a, b, *map(float, c), *map(float, d)] for a, b, c, d in mouths]), open(os.path.join(WORK, 'layout.json'), 'w'))
json.dump(marks, open(os.path.join(WORK, 'marks.json'), 'w'))
np.savez_compressed(os.path.join(WORK, 'raster.npz'), RD=RD.astype(np.float32), F=F, LOT=LOT.astype(np.float32), DS=ds.astype(np.float32), DC=dc.astype(np.float32))
if '--plot' in sys.argv:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as p; from matplotlib.patches import Polygon
    p.figure(figsize=(14, 14)); p.imshow(np.clip(F, -3, 12), extent=(-H2, H2, H2, -H2), cmap='gray'); cm = dict(core='#f0f', market='#f80', harbour='#0cc', biz='#48f', danchi='#fc4', soi='#4d4')
    for l in lots: p.gca().add_patch(Polygon(corners(np.array([l['x'], l['z']]), np.array([l['ux'], l['uz']]), np.array([l['fx'], l['fz']]), l['w'], l['d']), color=cm[l['dist']], alpha=.35+.5*min(1, l['h']/120)))
    p.plot(*RAIL.T, 'r', lw=2); p.scatter(*np.array(pil)[:, :2].T, s=8, c='r'); p.plot(*net.circ.T, 'w', lw=.5)
    for t, c in (('lamp', 'y'), ('pole', 'c'), ('tree', 'lime'), ('traffic', 'r')): q = np.array([[i[1], i[3]] for i in inst if i[0] == t]); p.scatter(*q.T, s=3, c=c)
    for q in spawns: p.arrow(q['x'], q['z'], 8*math.cos(q['h']), -8*math.sin(q['h']), color='w', head_width=3)
    for q in foot: p.scatter(q['x'], q['z'], s=50, c='m')
    p.xlim(-H2, H2); p.ylim(H2, -H2); p.tight_layout(); p.savefig(sys.argv[-1], dpi=75)
from collections import Counter; print(Counter(i[0] for i in inst), 'cables', len(cables), 'pillars', len(pil), 'lots', Counter(l['style'] for l in lots), 'solids', len(solids))
