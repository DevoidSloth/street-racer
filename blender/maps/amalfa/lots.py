"""Stage 2 (CPU): building plots, sim fields, map.json. -> work/lots.json, public map.json/field/height/surface"""
import numpy as np, json, os, sys
import layout as L
from layout import C, R, T, S, N, STEP, ML, MR, SIZE, HALF, near, poly_sd, drive_sd, drive_h, PLAZAS, SQ, PORTO, TOWN
from scipy.ndimage import map_coordinates
rng = np.random.default_rng(11); T0 = np.load(L.WORK+'/t0.npz')['T0']
def ground(x, z): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return map_coordinates(T0, [np.atleast_1d(z)+479.5, np.atleast_1d(x)+479.5], order=1, mode='nearest').reshape(x.shape)
LAND = np.r_[L.COAST, [(700,-760)]]
class Lot(dict): __getattr__ = dict.get
def rect(l, e=0.):
    n = np.array([np.cos(l['a']), np.sin(l['a'])]); t = np.array([-n[1], n[0]]); f = np.array([l['x'], l['z']]); w = l['w']/2+e; return np.array([f+t*w+n*e, f-t*w+n*e, f-t*w-n*(l['d']+e), f+t*w-n*(l['d']+e)])
def sat(P, Q):
    for A in (P, Q):
        for i in range(2):
            e = A[i+1]-A[i]; k = np.array([-e[1], e[0]]); p, q = P@k, Q@k
            if p.max() <= q.min() or q.max() <= p.min(): return False
    return True
lots, RC = [], []
def free(l, tol=-.12, clear=.0):
    P = rect(l, tol)
    for Q in RC:
        if np.abs(P.mean(0)-Q.mean(0)).max() < 45 and sat(P, Q): return False
    n = np.array([np.cos(l['a']), np.sin(l['a'])]); t = np.array([-n[1], n[0]]); u, v = np.meshgrid(np.linspace(-.5, .5, 7)*l['w'], np.linspace(0, -1, 7)*l['d']); q = np.array([l['x'], l['z']])+u.ravel()[:, None]*t+v.ravel()[:, None]*n
    if (drive_sd(q[:, 0], q[:, 1]) > .3+clear).any(): return False
    return bool((poly_sd(LAND, q[:, 0], q[:, 1]) > 1.5).all())
def add(l): lots.append(Lot(l)); RC.append(rect(l)); return l
# ---- landmarks first
add(dict(kind='duomo', x=-48., z=-169., a=np.pi/2, w=30., d=40., y=50.)); add(dict(kind='campanile', x=-22., z=-171., a=np.pi/2, w=10., d=10., y=50.))
add(dict(kind='baptistery', x=-79., z=-170., a=np.pi/2, w=13., d=13., y=50.))
ZONES = [  # polygon, level step, density, floors
     (np.array([(-150,-140),(-150,-40),(-90,30),(200,30),(200,-100),(150,-96),(20,-90)]), 5.2, .93, (2, 4)),
     (np.array([(-110,60),(-110,150),(-60,190),(200,190),(210,60)]), 2.6, .90, (3, 4)),
     (np.array([(-190,-140),(-150,-262),(60,-290),(190,-250),(190,-130),(0,-130)]), 6.5, .80, (2, 3)),
     (np.array([(-285,140),(-285,-190),(-215,-225),(-215,-60),(-120,40),(-120,150)]), 6., .16, (1, 3)),
     (np.array([(150,-90),(300,-160),(420,-140),(420,120),(330,130),(150,60)]), 9., .10, (1, 2)),
     (np.array([(-190,-262),(-150,-340),(260,-330),(330,-190),(190,-250),(60,-290)]), 14., .30, (1, 3)),
]
CACHE = L.WORK+'/lots_cache.json'; _st = os.stat
if os.path.exists(CACHE) and _st(CACHE).st_mtime > max(_st(L.HERE+'/lots.py').st_mtime, _st(L.HERE+'/layout.py').st_mtime): lots[:] = [Lot(l) for l in json.load(open(CACHE))]; RC[:] = [rect(l) for l in lots]
else:
    def street(a, b, side, wr=(7, 11.5), dr=(9, 13), fl=(2, 4), gap=.06, kind='house'):
        s = a
        while s < b:
            w = rng.uniform(*wr); i = int((s+w/2)/STEP) % N; hw = C[i, 3]/2+(MR if side > 0 else ML)[i]; n0 = -R[i]*side; ang = np.arctan2(n0[1], n0[0]); f = C[i, :2]+R[i]*side*hw; t = np.array([-n0[1], n0[0]])
            q = f+np.linspace(-.5, .5, 9)[:, None]*w*t; dd, _, _, ww = near(q[:, 0], q[:, 1]); push = max(0, (hw-np.abs(dd)).max())-.02; f = f-n0*push; dep = rng.uniform(*dr)
            l = dict(kind=kind, x=f[0], z=f[1], a=ang, w=w, d=dep, y=float(C[i, 2])+.14, fl=int(rng.integers(fl[0], fl[1]+1)), street=1, s=s, side=side)
            ok = False
            for k in range(4):
                if free(l, -.35): ok = True; break
                l['d'] *= .8
            if ok and l['d'] > 5: add(l); s += w if rng.random() > gap else w+rng.uniform(1.6, 3.2)
            else: s += 2.
    def line(p, q, y, **k):
        """row of fronts along a straight plaza edge, facing left of p->q"""
        p, q = np.array(p, float), np.array(q, float); t = (q-p)/np.linalg.norm(q-p); n = np.array([-t[1], t[0]]); u = 0; M = np.linalg.norm(q-p)
        while u < M-5:
            w = min(rng.uniform(*k.get('wr', (8, 12))), M-u); f = p+t*(u+w/2)
            if M-u-w < 6: w = M-u; f = p+t*(u+w/2)
            l = dict(kind='house', x=f[0], z=f[1], a=np.arctan2(n[1], n[0]), w=w, d=rng.uniform(10, 13), y=y+.02, fl=int(rng.integers(*k.get('fl', (3, 5)))), street=1, arcade=int(rng.random() < k.get('arc', .5)), plaza=1)
            for _ in range(4):
                if free(l, -.35): add(l); break
                l['d'] *= .8
            u += w
    line((-92, -96), (-92, -160), 50., arc=.7); line((-4, -160), (-4, -112), 50., arc=.7)
    line((82, 197), (82, 150), 3., arc=.8, fl=(4, 6)); line((82, 150), (174, 150), 3., arc=.8, fl=(4, 6)); line((177, 151), (195, 169), 3., fl=(3, 5))
    street(2690, L.LEN-1, 1, fl=(3, 4)); street(118, 196, 1, fl=(3, 5), wr=(7, 10)); street(200, 262, 1, fl=(3, 4))
    # old town: both sides; belvedere gaps on the seaward side of the upper street
    street(1300, 1500, 1, fl=(2, 4)); street(1322, 1350, -1, fl=(1, 2)); street(1392, 1424, -1, fl=(1, 2)); street(1470, 1496, -1, fl=(1, 2))
    street(1862, 2086, 1, fl=(3, 4), gap=.12); street(1880, 1960, -1, fl=(1, 2), gap=.3); street(2000, 2060, -1, fl=(1, 2), gap=.3)
    street(2150, 2420, 1, fl=(2, 4), gap=.12); street(2170, 2250, -1, fl=(1, 3), gap=.2); street(2290, 2400, -1, fl=(1, 3), gap=.2)
    street(1010, 1130, 1, fl=(2, 3), gap=.5); street(1040, 1100, -1, fl=(2, 3), gap=.5)
    # hillside rows along the contours, facing down to the sea
    import contourpy
    ax = np.arange(960)-479.5; cg = contourpy.contour_generator(ax, ax, T0); gy, gx = np.gradient(L.gaussian_filter(T0, 5))
    for zi, (P, st, den, fl) in enumerate(ZONES):
        for lv in np.arange(3.2+rng.uniform(0, 1), 190, st):
            for ln in cg.lines(lv):
                m = np.linalg.norm(np.diff(ln, axis=0), axis=1); cum = np.r_[0, np.cumsum(m)]
                if cum[-1] < 8: continue
                u = rng.uniform(0, 5)
                while u < cum[-1]:
                    w = rng.uniform(6.5, 10.5); x, z = np.interp(u+w/2, cum, ln[:, 0]), np.interp(u+w/2, cum, ln[:, 1])
                    if poly_sd(P, x, z) < 0 or rng.random() > den: u += w*.6; continue
                    g = np.array([map_coordinates(gx, [[z+479.5], [x+479.5]], order=1)[0], map_coordinates(gy, [[z+479.5], [x+479.5]], order=1)[0]]); sl = np.hypot(*g)
                    if sl > 1.1 or sl < .02: u += w; continue
                    n = -g/sl; l = dict(kind='house', x=float(x), z=float(z), a=float(np.arctan2(n[1], n[0])+rng.normal(0, .05)), w=w, d=rng.uniform(7.5, 11), fl=int(rng.integers(fl[0], fl[1]+1)), street=0, zone=zi); l['y'] = float(ground(x, z))+.1
                    if free(l, .05 if rng.random() < .7 else -.3, -2.2): add(l); u += w+(0 if rng.random() < .75 else rng.uniform(1, 3))
                    else: u += 2.5
    # ---- second pass: small houses squeezed into every bare plot of the town (own random stream, so the first pass stays as it was)
    r3 = np.random.default_rng(77); base_ = len(lots)
    def bare(P, step, tries, wr, dr, fl, slm=1.0, tol=-.1, zi=0, keep=1.):
        lo, hi = P.min(0), P.max(0); q = np.stack(np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step)), -1).reshape(-1, 2); q = q[(poly_sd(P, q[:, 0], q[:, 1]) > 0)]; cen = np.array([rect(l).mean(0) for l in lots]); r3.shuffle(q)
        for x, z in q:
            if r3.random() > keep: continue
            g = np.array([map_coordinates(gx, [[z+479.5], [x+479.5]], order=1)[0], map_coordinates(gy, [[z+479.5], [x+479.5]], order=1)[0]]); sl = np.hypot(*g)
            if sl > slm: continue
            j = np.argmin(np.hypot(cen[:, 0]-x, cen[:, 1]-z)); a0 = np.arctan2(-g[1], -g[0]) if sl > .08 else lots[j]['a']
            for _ in range(tries):
                w, d = r3.uniform(*wr), r3.uniform(*dr); l = dict(kind='house', x=float(x+r3.normal(0, .6)), z=float(z+r3.normal(0, .6)), a=float(a0+r3.normal(0, .07)), w=w, d=d, fl=int(r3.integers(fl[0], fl[1]+1)), street=0, zone=zi, fill=1); l['y'] = float(ground(l['x'], l['z']))+.1
                if free(l, tol, -2.4): add(l); break
    bare(ZONES[1][0], 2.6, 4, (6.5, 9.5), (7, 10), (2, 4), zi=1); bare(ZONES[1][0], 2.0, 4, (4.4, 6.4), (4.6, 7), (1, 3), zi=1); bare(np.array([(-66,135),(-66,192),(80,196),(80,135)], float), 1.8, 5, (4.5, 8), (4.5, 8), (2, 4), zi=1)
    bare(ZONES[0][0], 3.0, 3, (5.5, 8.5), (5.5, 8.5), (1, 3), zi=0); bare(ZONES[0][0], 2.4, 3, (4., 5.6), (4., 6), (1, 2), zi=0, keep=.7); bare(ZONES[2][0], 4.2, 3, (5., 8.), (5, 8), (1, 3), zi=2, keep=.55)
    print('filled', len(lots)-base_)
    json.dump(lots, open(CACHE, 'w'), default=float)
for l in lots:
    P = rect(l); g = ground(np.r_[P[:, 0], P[:, 0].mean()], np.r_[P[:, 1], P[:, 1].mean()]); l['yb'] = float(min(g.min(), l['y'])-1.2); l['yh'] = float(g.max())
print(len(lots), 'lots;', sum(1 for l in lots if l.street), 'on streets')
json.dump(lots, open(L.WORK+'/lots.json', 'w'), default=float)
# furniture standing on drivable paving: name, x, z, yaw, solid radius
_r = np.random.default_rng(8); FURN = []
def furn(n, x, z, yaw=0., r=.6, need=1.4):
    d, _, _, w = near(np.array([x]), np.array([z]))
    if abs(d[0])-w[0]/2 > need+r: FURN.append((n, float(x), float(z), float(yaw), r))
for x in np.arange(94, 176, 12.5): furn('palm', x, 158.5, _r.uniform(0, 6), .55)
for x in np.arange(100, 172, 12.5): furn('cafe', x, 154.3, _r.uniform(0, 6), 1.35)
for z in (158, 164, 176): furn('cafe', 86.2, z, _r.uniform(0, 6), 1.35)
furn('stall', 88.5, 184, np.pi/2, 1.75); furn('stall', 88.5, 170, np.pi/2, 1.75); furn('ape', 94.6, 186.6, 1.35, 1.2); furn('car60', 181, 176, -.8, 1.35); furn('car60', 184.4, 180.6, -.75, 1.35); furn('car60', 163, 154.2, 0, 1.35)
for n_, x_, z_, a_, r_ in (('sedan60', 177.2, 170.9, -.8, 1.6), ('van60', 191., 190.4, -1.62, 1.7), ('sedan60', 97.5, 191.8, 3.05, 1.6), ('bike', 84.0, 181., 1.5, .5), ('handcart', 85.4, 189.6, .7, .9), ('fishbox', 86., 194.4, 1.2, .7), ('barrel', 91.6, 152.2, 0, .4), ('car60', -84.8, -96.4, 1.45, 1.35), ('sedan60', -62., -92.2, 3.05, 1.6), ('car60', -20.4, -97.8, .06, 1.35), ('sedan60', 150., 154.6, .04, 1.6), ('van60', 142.4, 154.8, 3.1, 1.7), ('van60', -73.5, -91.6, 3.2, 1.7), ('bike', -89.6, -112., 1.6, .5), ('planter', -24., -164.4, 0, .7), ('planter', -72., -164.4, 0, .7), ('barrel', -6.4, -126.4, 0, .4), ('board', -10.6, -133.6, 1.7, .4), ('board', -85.6, -139.4, 1.4, .4), ('board', 106., 157.8, .3, .4), ('scooter', 119.5, 152.4, 1.4, .6), ('scooter', 121., 152.2, 1.55, .6)): furn(n_, x_, z_, a_, r_, 1.1)
for z in np.arange(-158, -98, 5.4): furn('cafe', -87.9, z, _r.uniform(0, 6), 1.35)
for z in np.arange(-157, -112, 5.4): furn('cafe', -8.2, z, _r.uniform(0, 6), 1.35)
for x in (-88.5, -8): furn('lemonpot', x, -164.5, 0, .5)
for x, z in ((-66, -160), (-30, -160), (-86.5, -90.5+1.5), (-9.5, -96)): furn('lamp', x, z, 0, .4)
for x in (-60, -36): furn('bench', x, -87.6+.4, np.pi, .8, .6)
for x in np.arange(100, 180, 26): furn('lamp', x, 163.5, 0, .4)
OBST = [(-50., -128., 3.6)]+[(f[1], f[2], f[4]) for f in FURN]
if __name__ == '__main__':
    out = L.HERE+'/../../../public/assets/maps/amalfa/'; c = .5; n = int(SIZE/c); a = -HALF+(np.arange(n)+.5)*c; X, Z = np.meshgrid(a, a)
    c2 = .75; n2 = int(SIZE/c2); a2 = -HALF+(np.arange(n2)+.5)*c2; X2, Z2 = np.meshgrid(a2, a2); sd = drive_sd(X2, Z2, OBST).astype('f4'); h = drive_h(X2, Z2).astype('f4'); sd.tofile(out+'field.bin'); h.tofile(out+'height.bin')
    d, fi, _, w = near(X, Z); srf = np.zeros((n, n), 'u1'); i = fi.astype(int) % N; inpl = np.zeros((n, n), bool)
    for _, P, _ in PLAZAS: inpl |= poly_sd(P, X, Z) > 0
    edge = np.abs(d)-w/2; srf[inpl & (edge > 0)] = 2; m = np.where(d > 0, MR[i], ML[i]); srf[(~inpl) & (edge > .35) & (m > 1.35)] = 1; srf.tofile(out+'surface.bin')
    k4 = np.arange(0, N, int(round(4/STEP))); hd = lambda i: float(np.arctan2(-T[i % N, 1], T[i % N, 0])); P = lambda i, o=0: dict(x=float(C[i % N, 0]+R[i % N, 0]*o), z=float(C[i % N, 1]+R[i % N, 1]*o), h=hd(i)); at = lambda s: int(s/STEP) % N
    grid = [P(at(-9-7.*q), 2.7*(1 if q % 2 else -1)) for q in range(8)]
    zones = [('Curva del Porto', 2710, 38), ('Tornante dei Limoni', 1660, 44), ('Tornante della Fontana', 2115, 40), ('Curva del Faro', 420, 48), ('Tornante della Torre', 960, 60), ('Piazza del Duomo', 1230, 52), ('Esse del Borgo', 1410, 44), ('Ansa della Marina', 2560, 50), ('Galleria degli Archi', 745, 50)]
    sp = [P(at(s), o) for s, o in ((30, 0), (1200, 9), (560, 0), (1590, 0), (1900, 0), (2200, 0), (2480, 0), (330, 0), (1010, 0), (2745, 0))]
    j = dict(size=SIZE, field=dict(file='field.bin', n=n2, cell=c2), height=dict(file='height.bin', n=n2, cell=c2), surface=dict(file='surface.bin', n=n, cell=c), marks='marks.webp',
      circuit=dict(points=np.round(C[k4, :2], 2).tolist(), width=np.round(C[k4, 3]+.6, 2).tolist(), start=P(0), grid=grid, checkpoints=[dict(P(at(q*L.LEN/18)), halfWidth=9.) for q in range(18)]), spawns=sp,
      roads=[dict(points=np.round(C[np.r_[k4, 0], :2], 1).tolist(), width=12)], driftZones=[dict(name=a, x=float(C[at(s), 0]), z=float(C[at(s), 1]), r=r) for a, s, r in zones], lights=[], garage=dict(x=-46., z=-96., h=.35), shots=[])
    json.dump(j, open(L.WORK+'/map_base.json', 'w')); json.dump(j, open(out+'map.json', 'w'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(15, 15)); ax.imshow(np.clip(sd, -6, 6), extent=(-360, 360, 360, -360), cmap='RdYlGn', alpha=.5); ax.contour(np.arange(960)-479.5, np.arange(960)-479.5, T0, levels=np.arange(0, 200, 5), linewidths=.4, colors='k')
    for l in lots: q = rect(l); ax.fill(q[:, 0], q[:, 1], fc={'house': 'orange'}.get(l['kind'], 'purple'), ec='k', lw=.6); ax.plot(q[:2, 0], q[:2, 1], 'b', lw=1.5)
    ax.plot(L.COAST[:, 0], L.COAST[:, 1], 'c'); ax.set_xlim(-360, 380); ax.set_ylim(300, -340); plt.tight_layout(); plt.savefig('/private/tmp/claude-501/s/903620751922/scratchpad/amalfa/lots.png', dpi=75)
