"""Akagane Pass: road plan, height profile, terrain height field, signed distance field, map.json (system python: numpy, scipy)."""
import numpy as np, json, os, sys
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, distance_transform_edt, map_coordinates
D = os.path.dirname(os.path.abspath(__file__)); W = D+'/work/'; OUT = os.path.abspath(D+'/../../../public/assets/maps/akagane')+'/'
SIZE = 900.; FN = 1500; HN = 900
# x east, z south. Town along the river in the south, hairpins up the east flank, summit north-east, cedar esses down the west flank
CIRC = [(-215,284,55),(-70,264,110),(70,284,110),(205,262,48),(262,196,44),(336,150,26),
 (128,140,15.5),(118,107,15.5),(236,104,60),(336,72,15.5),(342,39,15.5),(240,58,60),(150,26,15.5),(158,-7,15.5),(262,-6,60),(352,-34,16),(350,-69,16),
 (232,-62,42),(196,-172,46),(286,-236,44),(238,-338,44),(120,-322,60),(30,-372,52),(-86,-330,60),(-200,-376,60),
 (-352,-352,19),(-344,-310,19),(-232,-290,34),(-226,-206,38),(-338,-168,30),(-318,-92,34),(-214,-62,32),(-222,18,34),(-340,46,32),(-334,122,34),(-226,142,32),(-228,214,30),(-318,240,26)]
def resample(C, step, closed=True):
    if closed: C = np.vstack([C, C[:1]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(C[:, :2], axis=0).T))]; k = np.r_[True, np.diff(d) > 1e-6]; C, d = C[k], d[k]
    n = max(2, int(round(d[-1]/step))); s = np.linspace(0, d[-1], n+1); s = s[:-1] if closed else s
    return np.stack([np.interp(s, d, C[:, i]) for i in range(C.shape[1])], 1)
def fillet(P, closed=True, step=1., smooth=5.):
    n = len(P); out = []
    for i, (x, z, r) in enumerate(P):
        p = np.array([x, z], float)
        if not closed and i in (0, n-1): out.append(p[None]); continue
        a = np.array(P[i-1][:2], float); b = np.array(P[(i+1) % n][:2], float); la, lb = np.linalg.norm(a-p), np.linalg.norm(b-p); u, v = (a-p)/la, (b-p)/lb
        half = np.arccos(np.clip(u@v, -1, 1))/2; t = min(r/np.tan(half), .5*la, .5*lb); r = t*np.tan(half)
        c = p+(u+v)/np.linalg.norm(u+v)*r/np.sin(half); s, e = p+u*t-c, p+v*t-c
        a0, a1 = np.arctan2(s[1], s[0]), np.arctan2(e[1], e[0]); d = (a1-a0+np.pi) % (2*np.pi)-np.pi
        k = np.linspace(0, 1, max(3, int(abs(d)*r)+2)); out.append(c+r*np.stack([np.cos(a0+d*k), np.sin(a0+d*k)], 1))
    C = resample(np.concatenate(out), step, closed)
    if smooth:
        f = lambda v: gaussian_filter1d(v, smooth/step, mode='wrap' if closed else 'nearest'); C = np.stack([f(C[:, 0]), f(C[:, 1])], 1); C = resample(C, step, closed)
    return C
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
class Road:
    def __init__(s):
        C = s.C = fillet(CIRC); n = s.n = len(C); T = np.roll(C, -1, 0)-np.roll(C, 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; s.T = T; s.R = np.stack([-T[:, 1], T[:, 0]], 1)   # right-hand normal (x,z)
        a = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); s.k = gaussian_filter1d((np.roll(T, -1, 0)*s.R-np.roll(T, 1, 0)*s.R).sum(1)/2, 3, mode='wrap')      # + = turning right (towards +R)
        s.s = np.arange(n)*1.; near = lambda x, z: int(np.argmin(np.hypot(C[:, 0]-x, C[:, 1]-z)))
        s.i_town = near(205, 262); s.i_sum0 = near(286, -236); s.i_sum1 = near(110, -324); s.i_end = near(-300, 262)
        hair = gaussian_filter1d((np.abs(s.k) > 1/26.).astype(float), 10, mode='wrap'); s.hair = np.clip(hair*1.6, 0, 1)
        i = np.arange(n); g = np.where((i > s.i_town) & (i < s.i_sum0), 1., np.where((i > s.i_sum1) & (i < s.i_end), -1., 0.)); g *= 1-.42*s.hair
        g = gaussian_filter1d(g, 26, mode='wrap'); up = g > 0; H = 85.; g[up] *= H/g[up].sum(); g[~up] *= H/-g[~up].sum(); s.grade = g; h = np.cumsum(g)-g[:1]; h -= h[near(-70, 264)]; s.h = h+6.
        und = gaussian_filter1d(np.random.default_rng(5).normal(size=n), 45, mode='wrap'); s.h += und/und.std()*.40*(1-np.exp(-((i-near(-20, 270))/200.)**2)); s.h = gaussian_filter1d(s.h, 6, mode='wrap')
        s.bank = gaussian_filter1d(-.05*np.tanh(s.k*22), 9, mode='wrap')            # dh / d(right offset): inside of the turn is low
        w = 10.+0*s.h; w += 2.2*s.hair; f = ss(-140, -190, C[:, 0])*ss(60, 20, C[:, 1]-150); w -= .9*f*(1-s.hair); t = np.exp(-(np.maximum(np.abs(i-near(-20, 270))-150, 0)/40.)**2); w += 1.0*t*(1-s.hair); s.w = gaussian_filter1d(w, 10, mode='wrap')
        s.tree = cKDTree(C)
    def near(s, P):
        """P (m,2) -> distance, fractional station, signed right offset"""
        P = np.asarray(P, float); q = P.reshape(-1, 2); d, i = s.tree.query(q, workers=-1); n = s.n; best = np.full(len(q), 1e9); st = np.zeros(len(q)); off = np.zeros(len(q))
        for o in (-1, 0):
            j = (i+o) % n; a = s.C[j]; e = s.C[(j+1) % n]-a; k = np.clip(((q-a)*e).sum(1)/(e*e).sum(1), 0, 1); v = q-a-e*k[:, None]; dd = np.hypot(*v.T); m = dd < best; best[m] = dd[m]; st[m] = (j+k)[m] % n; sg = np.sign((v*s.R[j]).sum(1)); off[m] = (dd*sg)[m]
        return best, st, off
    def at(s, arr, st): i = np.floor(st).astype(int) % s.n; f = st-np.floor(st); return arr[i]*(1-f)+arr[(i+1) % s.n]*f
def grid(n): c = SIZE/n; a = -SIZE/2+(np.arange(n)+.5)*c; return np.stack(np.meshgrid(a, a), -1)
R = Road()

SUN = np.array([.865, .272, .422]); SUN /= np.linalg.norm(SUN)
def noise(shape, cell, scale, seed, octaves=5, ridged=False):
    """value-noise fbm on a grid with cubic upsampling"""
    rng = np.random.default_rng(seed); out = np.zeros(shape); amp = 1.; tot = 0
    for o in range(octaves):
        L = scale/2**o; ny, nx = shape; gy, gx = int(ny*cell/L)+5, int(nx*cell/L)+5; g = rng.uniform(-1, 1, (gy, gx)).astype(np.float32)
        yy = (np.arange(ny)*cell/L+1.5)[:, None]; xx = (np.arange(nx)*cell/L+1.5)[None]; v = map_coordinates(g, [np.broadcast_to(yy, shape), np.broadcast_to(xx, shape)], order=3, mode='nearest')
        out += amp*((1-2*np.abs(v)) if ridged else v); tot += amp; amp *= .5
        if L < cell*2: break
    return out/tot
# drivable lots: centre, half size, unit u along, v across
def rotated(c, u, half): u = np.array(u, float); u /= np.linalg.norm(u); return dict(c=np.array(c, float), u=u, v=np.array([-u[1], u[0]]), h=np.array(half, float))
near = lambda x, z: int(np.argmin(np.hypot(R.C[:, 0]-x, R.C[:, 1]-z)))
def lot_from_road(st, side, along, depth, overlap=1.):
    i = int(st) % R.n; c = R.C[i]+R.R[i]*side*(R.w[i]/2-overlap+depth/2); return rotated(c, R.T[i], (along/2, depth/2))
LOTS = dict(summit=lot_from_road(near(262, -293), 1, 78, 48), plaza=lot_from_road(near(-122, 272), -1, 40, 27), lookout=lot_from_road(near(352, -52), 1, 34, 13), shrine=lot_from_road(near(-216, -20), -1, 26, 20))
def rect_d(P, L):
    q = P-L['c']; a = np.stack([np.abs(q@L['u'])-L['h'][0], np.abs(q@L['v'])-L['h'][1]], -1); return np.hypot(*np.moveaxis(np.maximum(a, 0), -1, 0))+np.minimum(a.max(-1), 0)
for L in LOTS.values():
    _, st, _ = R.near(L['c'][None]); i = (int(st[0])+np.arange(-int(L['h'][0]), int(L['h'][0]))) % R.n; L['y'] = float(R.h[i].mean()); q = R.C[i]-L['c']; L['g'] = float(np.polyfit(q@L['u'], R.h[i], 1)[0]); L['st'] = float(st[0])
i_ = np.arange(R.n); i0 = near(-206, 282); i1 = near(206, 258)
TOWN = gaussian_filter1d(((i_ >= i0) & (i_ < i1) if i0 < i1 else ((i_ >= i0) | (i_ < i1))).astype(float), 8, mode='wrap')
MARL = 1.05+.75*TOWN; MARR = 1.05+1.75*TOWN       # left / right free margin beyond the asphalt
# river centre line
_ri = [(-1500, 700), (-900, 520), (-620, 430), (-420, 362), (-300, 322)]; _m = [tuple(R.C[near(x, 270)]+R.R[near(x, 270)]*19.6) for x in range(-190, 190, 20)]; _ro = [(232, 276), (300, 292), (380, 306), (470, 330), (640, 380), (900, 440), (1500, 560)]
RIV = gaussian_filter1d(resample(np.array(_ri+_m+_ro, float), 2., False), 8, axis=0, mode='nearest'); _t = cKDTree(RIV)
_rs = [(-1500, 60), (-900, 34), (-620, 20), (-420, 10.5), (-300, 5.0), (-215, 2.6), (205, 1.2), (300, -3), (380, -12), (470, -30), (640, -52), (900, -66), (1500, -80)]
RIVY = gaussian_filter1d(np.interp(RIV[:, 0], *zip(*_rs)), 6, mode='nearest'); RIVW = np.interp(RIV[:, 0], [-1500, -300, -215, 205, 300, 1500], [5, 6, 7.2, 7.2, 7, 12.])
def river(P): d, i = _t.query(P.reshape(-1, 2), workers=-1); return d.reshape(P.shape[:-1]), RIVY[i].reshape(P.shape[:-1]), RIVW[i].reshape(P.shape[:-1])
def shrine_axis(): L = LOTS['shrine']; o = -R.R[int(L['st'])]; o = np.array([1., .05])/np.hypot(1, .05); a = L['c']+o*9.6; return a, o, L['y'], 42., 18.
def pads():
    L = LOTS['plaza']; o = -R.R[int(L['st'])]; a, d, y0, l, rs = shrine_axis(); S_ = LOTS['summit']; os_ = R.R[int(S_['st'])]
    return [(rotated(L['c']+o*(13.5+14), L['u'], (30, 15)), L['y']+.10, 9.), (rotated(a+d*(l+8.6), d, (9, 9.5)), y0+rs, 7.)]
ANCH = [(0, 120, 44), (-40, 0, 66), (30, -120, 84), (-60, -210, 96), (90, -230, 103), (-150, 60, 40), (60, 205, 24), (-90, 215, 22), (-20, 205, 24),
 (470, 200, -30), (440, 100, -22), (450, 0, -10), (460, -100, 0), (440, -220, 24), (400, -330, 24), (320, -440, 34), (180, -440, 62), (60, -470, 66), (560, 0, -52), (560, -250, -48), (560, 180, -56), (520, -470, -46), (250, -600, -40), (0, -640, 0), (700, 100, -90), (700, -400, -90), (400, -700, -85), (900, 0, -110), (900, 700, -40),
 (-420, -200, 88), (-430, -60, 82), (-430, 90, 66), (-400, 200, 44), (-430, -380, 112), (-300, -440, 96), (-560, -150, 150), (-560, 60, 130), (-560, 230, 90), (-700, -100, 205), (-700, 200, 150), (-620, -420, 160), (-420, -620, 120), (-900, -300, 290), (-900, 150, 230), (-1100, 0, 300), (-1000, -800, 240), (-600, -1000, 120), (0, -1100, -60), (600, -1100, -110), (1500, -900, -120), (1500, 0, -120), (1500, 900, -60), (-1500, -200, 340), (-1500, -1500, 260), (0, -1500, -110), (-1500, 1500, 330),
 (-200, 345, 14), (-60, 335, 13), (80, 345, 13), (190, 330, 12), (-150, 420, 62), (0, 410, 58), (140, 420, 52), (280, 390, 22), (300, 480, 52), (420, 460, 10), (0, 520, 112), (-250, 560, 120), (250, 620, 105), (500, 640, 40), (-500, 480, 60), (-500, 700, 150), (0, 800, 190), (500, 900, 130), (-700, 1100, 260), (300, 1300, 200), (1000, 1200, 20)]
_f = None
def natural(P):
    """smooth hillside through the road and the hand-placed anchors"""
    global _f
    from scipy.interpolate import RBFInterpolator
    if _f is None:
        k = np.arange(0, R.n, 9); A = np.array(ANCH, float); _f = RBFInterpolator(np.vstack([R.C[k], A[:, :2]])/100, np.r_[R.h[k], A[:, 2]], kernel='thin_plate_spline', smoothing=.002)
    Q = P.reshape(-1, 2)/100; return np.concatenate([_f(q) for q in np.array_split(Q, max(1, len(Q)//40000))]).reshape(P.shape[:-1])
def build_height(P, cell, seed=3):
    """terrain height on a regular grid P: (h, distance beyond the free edge, station, offset, road plane, wall step)"""
    shp = P.shape[:-1]; Nn = natural(P); d, st, off = (a.reshape(shp) for a in R.near(P)); hw = R.at(R.w, st)/2; side = off >= 0; mar = np.where(side, R.at(MARR, st), R.at(MARL, st)); hr = R.at(R.h, st)
    e = d-hw-mar; lot = np.full(shp, 1e9); ly = np.zeros(shp)
    for L in LOTS.values(): r = rect_d(P, L); m = r < lot; lot[m] = r[m]; ly[m] = (L['y']+L['g']*np.clip((P-L['c'])@L['u'], -L['h'][0]-6, L['h'][0]+6))[m]
    road = hr+R.at(R.bank, st)*np.clip(off, -hw-.4, hw+.4); flat = np.where(lot < 40, road+(ly-road)*ss(0, 7, d-hw)*ss(12, 2, lot), road); edge = np.minimum(e, lot)
    big = noise(shp, cell, 150, seed, 5, True)*16+noise(shp, cell, 40, seed+1, 4)*2.0; Nn = Nn+big*ss(8, 80, np.minimum(edge, 200))
    # step at the edge of the bench: retaining wall above, wall or bank below
    hedge = []
    for sg, mr in ((-1, MARL), (1, MARR)):
        q = R.C+R.R*(sg*(R.w/2+mr+.5))[:, None]; dn = natural(q)-R.h; dn = np.clip(dn*1.15, -6.5, 5.2); dn = np.sign(dn)*np.maximum(np.abs(dn)-.55, 0)*1.1; hedge.append(gaussian_filter1d(dn*(1-TOWN), 7, mode='wrap'))
    he = np.where(side, R.at(hedge[1], st), R.at(hedge[0], st)); he = np.where(lot < e, np.clip(Nn-flat, -4.5, 4), he); near_h = flat+he
    h = np.where(edge <= .45, flat, near_h+(Nn-near_h)*(1-np.exp(-np.maximum(edge-.45, 0)/7.5)))
    # river bed and gorge
    rd, ry, rw = river(P); inT = ss(-235, -205, P[..., 0])*ss(215, 185, P[..., 0]); bed = ry-1.1; bank = np.maximum(rd-rw-.4, 0); c = np.where(rd < rw+.4, bed, bed+bank*1.05+.9*ss(0, 2, bank))
    hh = np.where((inT > .5) | (edge <= .45), h, np.minimum(h, c))
    # town: level quay on both banks, bed between the walls
    ty = R.at(R.h, st); S = (off > 0) & (d < 70); hh = np.where((inT > .01) & S & (edge > .45), hh+(ty+(h-ty)*ss(47, 66, d)-hh)*inT, hh); N_ = (off < 0) & (d < 60); hh = np.where((inT > .01) & N_ & (edge > .45), hh+(ty+.12+(h-ty)*ss(20, 40, d)-hh)*inT, hh)
    hh = np.where((rd < rw) & (inT > .01) & (edge > .45), bed, hh)
    for L, y, bl in pads(): r = rect_d(P, L); k = ss(bl, 0, r)*(edge > .45); hh = hh*(1-k)+y*k
    a, dd, y0, l, rs = shrine_axis(); q = P-a; u = q@dd; v = np.abs(q@np.array([-dd[1], dd[0]])); k = ss(6., 2.6, v)*(edge > .45)*(u > -1)*(u < l+1); hh = hh*(1-k)+(y0+rs*np.clip(u/l, 0, 1)-.28)*k
    return hh, edge, st, off, flat, he
def free_field(P):
    shp = P.shape[:-1]; d, st, off = (a.reshape(shp) for a in R.near(P)); hw = R.at(R.w, st)/2; f = hw+np.where(off >= 0, R.at(MARR, st), R.at(MARL, st))-d
    for L in LOTS.values():
        g = -rect_d(P, L); k = 6.; h = np.maximum(k-np.abs(f-g), 0)/k; f = np.maximum(f, g)+h*h*k*.25*(np.minimum(f, g) > -4)
    return f, d, st, off, hw
if __name__ == '__main__':
    print('length', R.n, 'grade max', np.abs(np.diff(R.h)).max(), 'h', R.h.min(), R.h.max(), 'min radius', 1/np.abs(R.k).max(), 'w', R.w.min(), R.w.max())
    P = grid(HN); H, edge, st, off, flat, he = build_height(P, 1.); near_ = np.where(edge < 2.0, flat, H); np.asarray(near_, '<f4').tofile(OUT+'height.bin')
    PF = grid(FN); f, d, st, off, hw = free_field(PF)
    obs = json.load(open(W+'obstacles.json')) if os.path.exists(W+'obstacles.json') else []
    for o in obs:
        if len(o) == 3: f = np.minimum(f, np.hypot(PF[..., 0]-o[0], PF[..., 1]-o[1])-o[2])
        else: f = np.minimum(f, rect_d(PF, dict(c=np.array(o[:2]), u=np.array(o[2:4]), v=np.array([-o[3], o[2]]), h=np.array(o[4:6]))))
    f.astype('<f4').tofile(OUT+'field.bin'); surf = np.where(d <= hw, 0, np.where(f > -.5, 2, 0)).astype(np.uint8); surf.tofile(OUT+'surface.bin')
    np.savez(W+'terrain.npz', H=H, edge=edge, he=he, near=near_)
    n = R.n; k = np.arange(0, n, 4); hd = np.arctan2(-R.T[:, 1], R.T[:, 0]); st0 = near(-20, 270); pose = lambda i, o=0: dict(x=round(float(R.C[i % n, 0]+R.R[i % n, 0]*o), 2), z=round(float(R.C[i % n, 1]+R.R[i % n, 1]*o), 2), h=round(float(hd[i % n]), 4))
    k = (k+st0) % n; grid_ = [pose(st0-9-8*j, 2.4 if j & 1 else -2.4) for j in range(8)]; cps = [dict(**pose(st0+int(j*n/24)), halfWidth=9.) for j in range(24)]
    L = LOTS['summit']; sp = []
    for j in range(6): q = L['c']+L['u']*(-24+9*j)+L['v']*(4 if j & 1 else -6); sp.append(dict(x=float(q[0]), z=float(q[1]), h=float(np.arctan2(-L['u'][1], L['u'][0]))))
    sp += [pose(st0), pose(near(230, 100)), pose(near(352, -52)), pose(near(-216, -20)), pose(near(-122, 272), -14)]
    Z = [('Yunomachi Quay', 40, 268, 60), ('Lantern Corner', 238, 235, 45), ('First Hairpin', 122, 124, 34), ('Sunrise Hairpin', 340, 56, 34), ('Maple Hairpin', 152, 10, 34), ('Lookout Hairpin', 350, -52, 36), ('Red Leaf Sweep', 205, -130, 60), ('Summit Donuts', float(L['c'][0]), float(L['c'][1]), 42), ('Cloudline Esses', 0, -350, 80), ('Cedar Hairpin', -346, -331, 36), ('Cedar Esses', -285, -185, 75), ('Torii Run', -225, -25, 48), ('Lower Snake', -285, 120, 75), ('Copper Bend', -300, 232, 40)]
    J = dict(size=SIZE, field=dict(file='field.bin', n=FN, cell=SIZE/FN), surface=dict(file='surface.bin', n=FN, cell=SIZE/FN), height=dict(file='height.bin', n=HN, cell=SIZE/HN), marks='marks.webp',
      circuit=dict(points=[[round(float(a), 2) for a in R.C[i]] for i in k], width=[round(float(R.w[i]), 2) for i in k], start=pose(st0), grid=grid_, checkpoints=cps), spawns=sp,
      roads=[dict(points=[[round(float(a), 1) for a in R.C[i]] for i in np.r_[k, k[:1]]], width=10.5)], driftZones=[dict(name=a, x=b, z=c, r=r) for a, b, c, r in Z], lights=json.load(open(W+'lights.json')) if os.path.exists(W+'lights.json') else [])
    J['garage'] = dict(x=float((L['c']+L['v']*12)[0]), z=float((L['c']+L['v']*12)[1]), h=.6); J['shots'] = []
    if os.path.exists(W+'shots.json'): J.update(json.load(open(W+'shots.json')))
    json.dump(J, open(OUT+'map.json', 'w'), separators=(',', ':'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(26, 13)); gy, gx = np.gradient(H); sh = np.clip((SUN[1]-gx*SUN[0]-gy*SUN[2])/np.sqrt(1+gx**2+gy**2), 0, 1); e = (-450, 450, 450, -450)
    ax[0].imshow(sh, extent=e, cmap='gray'); c = ax[0].contour(P[0, :, 0], P[:, 0, 1], H, levels=np.arange(-60, 200, 10), cmap='turbo', linewidths=.8); ax[0].clabel(c)
    ax[1].imshow(np.clip(f, -3, 8), extent=e, cmap='coolwarm'); ax[1].contour(P[0, :, 0], P[:, 0, 1], he, levels=[-5, -3, -1, 1, 3, 5], cmap='PiYG')
    for j in range(0, n, 100): ax[1].text(*R.C[j], str(j), fontsize=8)
    for z in J['driftZones']: ax[1].add_patch(plt.Circle((z['x'], z['z']), z['r'], fill=False))
    plt.tight_layout(); plt.savefig(W+'plan.png', dpi=60)
