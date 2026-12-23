"""Stage 3 (CPU): road strip, kerbs, parapets, retaining walls, plazas, terrain -> work/m_terrain.npz, public road.bin"""
import numpy as np, json
from scipy.spatial import Delaunay
from scipy.ndimage import gaussian_filter1d, maximum_filter1d, gaussian_filter
import layout as L, contourpy
from layout import C, R, T, S, N, STEP, ML, MR, near, poly_sd, drive_h, drive_sd, PLAZAS, SQ, PORTO, sstep
from geo import Mesh, LAY
import lots as LT
rng = np.random.default_rng(5); T0 = LT.T0; ax = np.arange(960)-479.5
GAL = (690., 802.)
# ---------- final terrain function: terraces where people live or farm, crags where it is steep
TER = [(LT.ZONES[0][0], 2.4), (LT.ZONES[1][0], 1.6), (LT.ZONES[2][0], 3.2), (np.array([(150,-88),(232,-128),(300,-84),(210,-52),(150,-20)]), 1.9), (np.array([(170,60),(210,30),(290,25),(292,80),(232,100),(200,96)]), 1.3), (np.array([(-285,150),(-285,20),(-130,-60),(-112,40),(-120,150)]), 2.0), (np.array([(-280,-60),(-280,-200),(-225,-225),(-225,-100)]), 2.)]
X1, Z1 = np.meshgrid(ax, ax); STEPF = np.zeros((960, 960)); 
for P, st in TER: k = poly_sd(P, X1, Z1) > 0; STEPF[k] = st
gy, gx = np.gradient(gaussian_filter(T0, 2)); SL = np.hypot(gx, gy); STEPF[(SL < .06) | (SL > .95)] = 0
dr = np.abs(near(X1, Z1)[0]); NO = L.fbm(960, 4.3, 3, 6); NF = L.fbm(960, 3.4, 8, 40)
RI = 1-np.abs(L.fbm(960, 4.6, 13, 6)); RI2 = 1-np.abs(L.fbm(960, 4.0, 14, 22)); HZ = np.max([poly_sd(P, X1, Z1) for P in [LT.ZONES[i][0] for i in (0, 1, 2)]], 0)
crag = sstep(.42, .95, SL)*sstep(5, 16, dr); wild = sstep(4, 45, -HZ)*sstep(20, 60, dr)*sstep(18, 50, T0)
bh = 21.; q = T0/bh+NO*.42+RI*.25; f = q-np.floor(q); band = (sstep(.30, .92, f)-f)*bh*.62  # cliff bands with ledges
T1 = T0+crag*(1-wild)*(NO*2.2+NF*1.0+(RI2-.4)*2.6)+wild*(band+(RI-.35)*17+(RI2-.4)*5.5+NF*.7)+(1-crag)*(1-wild)*sstep(10, 40, dr)*(STEPF == 0)*(NO*1.2)*(T0 > 1)
LANDSD = poly_sd(LT.LAND, X1, Z1)
def _bl(A, u, v): i, j = int(u), int(v); a, b = u-i, v-j; return (A[j, i]*(1-a)+A[j, i+1]*a)*(1-b)+(A[j+1, i]*(1-a)+A[j+1, i+1]*a)*b
def H1(x, z):
    u, v = min(max(x+479.5, 0), 957.9), min(max(z+479.5, 0), 957.9); s = STEPF[int(v+.5), int(u+.5)]
    if s <= 0: return float(_bl(T1, u, v))
    f = _bl(T0, u, v)/s; k = np.floor(f); f -= k; q = min(max((f-.86)/.13, 0), 1); return float(s*(k+.10*f+.90*q*q*(3-2*q)))
def H(x, z):
    if np.ndim(x) == 0: return H1(float(x), float(z))
    from scipy.ndimage import map_coordinates as mc
    q = [np.asarray(z, float)+479.5, np.asarray(x, float)+479.5]; t = mc(T1, q, order=1, mode='nearest'); t0 = mc(T0, q, order=1, mode='nearest'); st = STEPF[np.clip(np.round(q[0]).astype(int), 0, 959), np.clip(np.round(q[1]).astype(int), 0, 959)]
    s1 = np.where(st > 0, st, 1); f = t0/s1; k = np.floor(f); f = f-k; tt = s1*(k+.10*f+.90*sstep(.86, .99, f)); return np.where(st > 0, tt, t)
if __name__ == '__main__':
    M = Mesh(); W = Mesh(); PL = Mesh()
    # ---------- asphalt strip in ~96 m pieces
    ks = np.arange(0, N, 4); nk = len(ks); V, NN, I = [], [], []; cr = np.linspace(-1, 1, 9); P = C[ks, None, :2]+R[ks, None]*(cr[None, :, None]*(C[ks, 3]/2)[:, None, None]); g = np.gradient(C[:, 2], STEP)[ks]
    pos = np.zeros((nk, 9, 3)); pos[..., 0] = P[..., 0]; pos[..., 2] = P[..., 1]; pos[..., 1] = drive_h(P[..., 0], P[..., 1]); nr = np.stack([-g*T[ks, 0], np.ones(nk), -g*T[ks, 1]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]; pcs = []
    for a in range(0, nk, 48):
        idx = np.arange(a, min(a+49, nk+1)) % nk; v = pos[idx].reshape(-1, 3); m = len(idx); q = np.arange(m*9).reshape(m, 9); f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4); tr = np.r_[f[:, [0, 1, 2]], f[:, [0, 2, 3]]]
        n = np.cross(v[tr[0, 1]]-v[tr[0, 0]], v[tr[0, 2]]-v[tr[0, 0]]); tr = tr if n[1] > 0 else tr[:, ::-1]; pcs.append((v.astype('f4'), np.repeat(nr[idx], 9, 0).astype('f4'), tr.astype('u4')))
    head = [(len(v), len(t)*3) for v, _, t in pcs]; open(LT.L.HERE+'/../../../public/assets/maps/amalfa/road.bin', 'wb').write(np.array([len(pcs)]+[k for h in head for k in h], 'u4').tobytes()+b''.join(v.tobytes()+n.tobytes()+t.tobytes() for v, n, t in pcs))
    RD = Mesh()
    for v, n, t in pcs: RD.add(v, n, v[:, [0, 2]], '#30302f', 'plain', t.astype('i4'))
    v, t = RD.arrays(); np.savez(L.WORK+'/m_road.npz', v=v, t=t)
    # ---------- lofted edges
    k2 = np.arange(0, N, 3); s2 = S[k2]; bounds = []
    WALLTOP = {}; CRAG = []; SL_ = [l for l in LT.lots if l.get('street')]
    def infront(q):
        o = np.zeros(len(q), bool)
        for l in SL_: n = np.array([np.cos(l['a']), np.sin(l['a'])]); d = q-[l['x'], l['z']]; a, b = d@n, d@np.array([-n[1], n[0]]); o |= (a > -l['d']) & (a < 1.3) & (np.abs(b) < l['w']/2+.3)
        return o
    for side, MM in ((1, MR), (-1, ML)):
        m = MM[k2]; hw = C[k2, 3]/2; c = C[k2, :2]; r = R[k2]*side; y = C[k2, 2]; at = lambda o: c+r*(hw+o)[:, None]; ob = at(m); y = drive_h(ob[:, 0], ob[:, 1]); inpl = np.max([poly_sd(P, ob[:, 0], ob[:, 1]) for _, P, _ in PLAZAS], 0) > -.6
        tout = at(m+.5); th = H(tout[:, 0], tout[:, 1]); rise = th-y; gal = (s2 > GAL[0]) & (s2 < GAL[1])
        cap = 4.6+1.0*np.sin(s2/23.)+.55*np.sin(s2/8.3+1)+.3*np.sin(s2/3.7); top = np.minimum(np.maximum(.82, rise+.4), cap); top = gaussian_filter1d(maximum_filter1d(top, 5, mode='wrap'), 2.5, mode='wrap'); top = np.where(gal & (side < 0), .5, top); WALLTOP[side] = top
        shop = infront(at(m+1.0)) & (rise < .6) & ~gal; top = np.where(shop, np.where(m > 1.35, .15, .04), top); CRAG.append((c, r, hw+m, y, top, rise, ~inpl & (rise > top+.03) & ~(gal & (side < 0))))
        town = m > 1.35
        # profile (offset, height, layer, colour)
        def lo(o0, y0, o1, y1, lay, col, seg=1, uvw=None, smooth=False):
            """one strip of the loft from (o0,y0) to (o1,y1)"""
            q = np.linspace(0, 1, seg+1); A = np.stack([np.r_[k2, k2[0]]*STEP]*1, 0)[0]; A[-1] = L.LEN; o0, y0, o1, y1 = (np.broadcast_to(v, m.shape) for v in (o0, y0, o1, y1)); o = o0[:, None]*(1-q)+o1[:, None]*q; yy = y0[:, None]*(1-q)+y1[:, None]*q
            PP = np.zeros((len(k2), seg+1, 3)); xz = c[:, None]+r[:, None]*(hw[:, None]+o)[..., None]; PP[..., 0] = xz[..., 0]; PP[..., 2] = xz[..., 1]; PP[..., 1] = y[:, None]+yy; ln = np.r_[0, np.cumsum(np.hypot(np.diff(o.mean(0)), np.diff(yy.mean(0))))]; 
            wid = np.hypot(o1-o0, y1-y0)[:, None]*q; PP = np.r_[PP, PP[:1]]; wid = np.r_[wid, wid[:1]]; UV = np.stack(np.broadcast_arrays((A % 120.)[:, None] if False else A[:, None], wid), -1)
            keep = ~inpl; keep = np.r_[keep, keep[:1]]; runs = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0])).reshape(-1, 2)
            for a, b in runs:
                for a2 in range(a, b-1, 30):
                    e = min(b, a2+31); u = UV[a2:e].copy(); u[..., 0] -= u[0, 0, 0]//8*8; W.grid(PP[a2:e], u, col, lay, flip=side > 0)
        curb = np.where(town, .14, .03)
        lo(0, 0, .32, -.0, 'basolato', '#b9b2a4'); lo(.32, 0, .32, curb, 'ashlar', '#cfc6b4'); lo(.32, curb, .50, curb+.005, 'ashlar', '#d8cfbe'); lo(.50, curb+.005, m+.02, curb+.01, 'basolato', '#c9bda6')
        lo(m, curb, m, top-.12, 'rubble', '#ffffff', 2 if True else 1); lo(m-.05, top-.12, m-.05, top, 'ashlar', '#e6dcc8'); lo(m, top-.12, m-.05, top-.12, 'ashlar', '#e6dcc8'); lo(m-.05, top, m+.5, top, 'ashlar', '#e9e0cd'); lo(m+.5, top, m+.5, np.minimum(top-.3, rise-.7), 'rubble', '#ffffff', 2)
        # pilasters give the parapet a rhythm
        for i in range(0, len(k2), 4):
            if inpl[i] or inpl[(i+2) % len(k2)] or town[i] or top[i] < .5 or top[i] > 1.6 or gal[i]: continue
            n3 = np.array([-r[i, 0], 0, -r[i, 1]]); t3 = np.cross([0, 1, 0], n3); p = np.array([ob[i, 0], y[i], ob[i, 1]])-n3*.22; W.box(p+[0, (top[i]+.12)/2, 0], [t3, [0, 1, 0], n3], (.30, (top[i]+.12)/2, .34), '#efe6d4', 'ashlar', faces='xXYzZ')
        bounds.append((at(m+.46), inpl, y, top))
    # ---------- conforming triangulation: terrain outside, paving inside the plazas
    pts, fixed = [], []
    for side, (b, inpl, y, top) in zip((1, -1), bounds): pts.append(b[~inpl]); 
    for sd in (1, -1): e = C[ks, :2]+R[ks]*sd*(C[ks, 3]/2)[:, None]; k = np.max([poly_sd(P, e[:, 0], e[:, 1]) for _, P, _ in PLAZAS], 0) > -6; pts.append(e[k])
    for _, P, _ in PLAZAS:
        q = np.r_[P, P[:1]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; u = np.linspace(0, l[-1], int(l[-1]/1.5), endpoint=False); pts.append(np.stack([np.interp(u, l, q[:, 0]), np.interp(u, l, q[:, 1])], 1))
    base = np.concatenate(pts); nb = len(base); extra = []
    from scipy.spatial import cKDTree
    # terrace lips
    for st in np.unique([s for _, s in TER]):
        for fr in (.86, .99):
            cg = contourpy.contour_generator(ax, ax, T0)
            for lv in np.arange(0, 130, st)+fr*st:
                for ln in cg.lines(lv):
                    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ln, axis=0), axis=1))]
                    if l[-1] < 6: continue
                    u = np.arange(0, l[-1], 1.8); q = np.stack([np.interp(u, l, ln[:, 0]), np.interp(u, l, ln[:, 1])], 1); i = np.clip(np.round(q+479.5).astype(int), 0, 959); k = np.abs(STEPF[i[:, 1], i[:, 0]]-st) < .01; extra.append(q[k])
    ex = np.concatenate(extra); ex = ex[cKDTree(base).query(ex)[0] > .8]; print('lip points', len(ex))
    fill = []
    for cell, dmin, dmax in ((2.0, 0, 26), (3.0, 26, 80), (4.6, 80, 230), (13., 230, 900)):
        a = np.arange(-479, 479.5, cell); x, z = np.meshgrid(a, a); x = (x+rng.uniform(-.28, .28, x.shape)*cell).ravel(); z = (z+rng.uniform(-.28, .28, z.shape)*cell).ravel(); d = np.abs(near(x, z)[0]); ls = poly_sd(LT.LAND, x, z); d = np.where((ls < 26) & (ls > -14) & (x < 330), np.minimum(d, 25), d); d = np.where(ls < -40, np.maximum(d, 231), d); k = (d >= dmin) & (d < dmax); fill.append(np.stack([x[k], z[k]], 1))
    fill = np.concatenate(fill); fill = fill[(cKDTree(base).query(fill)[0] > 1.1) & (cKDTree(ex).query(fill)[0] > 1.0)]; e = np.arange(-479.5, 480, 13); fill = np.r_[fill, np.stack([e, e*0-479.5], 1), np.stack([e, e*0+479.5], 1), np.stack([e*0-479.5, e], 1), np.stack([e*0+479.5, e], 1)]
    Q = np.concatenate([base, ex, fill]); Q = np.unique(np.round(Q, 3), axis=0); D = Delaunay(Q); tr = D.simplices; cen = Q[tr].mean(1); print('points', len(Q), 'tris', len(tr))
    d, fi, _, w = near(cen[:, 0], cen[:, 1]); i = fi.astype(int) % N; from scipy.ndimage import minimum_filter1d as mf1; wn = 2*int(3.2/STEP)+1; mm = np.where(d > 0, mf1(MR, wn, mode='wrap')[i], mf1(ML, wn, mode='wrap')[i]); ad = np.abs(d)-w/2; pin = np.max([poly_sd(P, cen[:, 0], cen[:, 1]) for _, P, _ in PLAZAS], 0) > 0; plaza = pin & (ad > 0); terr = ~pin & (ad > mm+.40)
    def orient(tri, V): n = np.cross(V[tri[:, 1]]-V[tri[:, 0]], V[tri[:, 2]]-V[tri[:, 0]]); f = n[:, 1] < 0; tri[f] = tri[f][:, ::-1]; return tri
    def sub(mask): t = tr[mask]; u, inv = np.unique(t, return_inverse=True); return Q[u], inv.reshape(-1, 3)
    q, t = sub(plaza); y = drive_h(q[:, 0], q[:, 1]); V = np.stack([q[:, 0], y, q[:, 1]], 1); PL.add(V, (0, 1, 0), q, '#ffffff', 'basolato', orient(t, V))
    q, t = sub(terr); y = H(q[:, 0], q[:, 1]); 
    # stay below nearby road level just outside plaza edges
    for _, P, ph in PLAZAS: k = poly_sd(P, q[:, 0], q[:, 1]) > -1.2; y[k] = np.minimum(y[k], ph-.15)
    V = np.stack([q[:, 0], y, q[:, 1]], 1); t = orient(t, V); n = np.zeros_like(V); fn = np.cross(V[t[:, 1]]-V[t[:, 0]], V[t[:, 2]]-V[t[:, 0]]); [np.add.at(n, t[:, k], fn) for k in range(3)]; n /= np.linalg.norm(n, axis=1)[:, None]
    dn = np.abs(near(q[:, 0], q[:, 1])[0]); zt = lambda z: poly_sd(LT.ZONES[z][0], q[:, 0], q[:, 1]) > 0; pave = (zt(0) | zt(1) | (zt(2) & (y < 86)))*1.; farm = np.max([poly_sd(TER[k][0], q[:, 0], q[:, 1]) for k in (3, 4, 5, 6)], 0) > 0
    col = np.stack([pave*255, np.where(farm, 200, 90)+rng.uniform(-30, 30, len(q)), np.clip((1.1-n[:, 1])*400, 0, 255)], 1); M.add(V, n, q, np.clip(col, 0, 255), 'soil', t)
    # living rock above the masonry: beds of limestone with overhanging lips, clefts and ledges where plants take hold
    from scipy.ndimage import gaussian_filter as gf2, map_coordinates as mc2
    LEDGE = []
    for c, r, o0, y0, top, rise, ok in CRAG:
        nn_ = len(c); rn = np.random.default_rng(5); sg_ = 23; nz = lambda a, b: (lambda q: q/q.std())(gf2(rn.normal(size=(nn_, sg_)), (a, b), mode=('wrap', 'nearest'))); nz1, nz2, nz3 = nz(5., 3.), nz(1.6, 1.3), nz(.6, .6); q_ = np.linspace(0, 1, sg_); hgt = np.clip(rise-top, 0, None); yy_ = (y0+top-.25)[:, None]*(1-q_)+(y0+rise+.05)[:, None]*q_; bed = yy_/2.7+nz1*.38+.35*np.sin(np.arange(nn_)/19.)[:, None]; fb = bed-np.floor(bed); lip = np.where(fb < .74, .25+fb*.95, (1-fb)/.26*.95); cleft = np.exp(-((nz2+1.5)/.45)**2)
        env = np.sin(np.pi*np.clip(q_*.94+.03, 0, 1))**.45*np.clip(hgt/5, 0, 1)[:, None]; amp = np.clip(hgt*.17, .1, 2.2)[:, None]*np.sin(np.pi*q_)**.7; off = o0[:, None]+.44-amp*(.55+.40*nz1)-env*(lip*.95+.26*nz2+.12*nz3-.75*cleft); off = np.minimum(off, (o0+.5)[:, None]); off = np.maximum(off, (o0-.55+0*o0)[:, None]-np.clip(yy_-(y0+4.4)[:, None], 0, 3)*.8); PP = np.zeros((nn_, sg_, 3)); xz = c[:, None]+r[:, None]*off[..., None]; PP[..., 0] = xz[..., 0]; PP[..., 2] = xz[..., 1]; PP[..., 1] = yy_+env*(nz3*.10+nz2*.10)
        for a, b in np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])).reshape(-1, 2):
            a, b = max(a-1, 0), min(b+1, nn_)
            G = PP[a:b]; out = -np.r_[[np.array([r[i, 0], 0, r[i, 1]]) for i in range(a, b)]]; fl = float((np.cross(G[1:, :-1]-G[:-1, :-1], G[:-1, 1:]-G[:-1, :-1])*out[:-1, None]).sum()) < 0; cav = np.clip(140+110*(gf2(G@np.array([0., 0, 0]), 1)*0+env[a:b]*(lip[a:b]-.55))-120*cleft[a:b], 20, 255); M.grid(G, G[..., [0, 1]], np.stack([cav*0, cav*0+80, cav*0+90], -1), 'soil', flip=bool(fl))
            for i in range(a, b):
                for h in range(2, sg_-1):
                    if fb[i, h] > .74 and fb[i, h-1] <= .74 and hgt[i] > 2.5 and rn.random() < .30: LEDGE.append([*(PP[i, h]+[0, -.05, 0]), float(np.arctan2(-r[i, 0], -r[i, 1]))])
    json.dump(LEDGE, open(L.WORK+'/ledge.json', 'w')); print('ledges', len(LEDGE)); np.savez(L.WORK+'/dbg_crag.npz', **{f'{n}{i}': v for i, cr in enumerate(CRAG) for n, v in zip(('c', 'r', 'o', 'y', 'top', 'rise', 'ok'), cr)})
    # ---------- quay wall down into the water, coping stones
    qe = [(-66, 214), (196, 214)]; Wq = W; o = np.array([-66., 3.0, 214.]); 
    for x in np.arange(-66, 196, 8.): Wq.quad((x, -3.5, 214.02), (8, 0, 0), (0, 6.38, 0), '#cfc4ae', 'quay', 2.); Wq.box((x+4, 2.98, 213.6), np.eye(3), (3.985, .10, .46), '#e2d8c4', 'ashlar', faces='xXYzZ')
    for x0, zz in ((-66, (196, 214)), (196, (170, 214))): sg = 1 if x0 > 0 else -1; Wq.quad((x0, -3.5, zz[1] if sg > 0 else zz[0]), (0, 0, (zz[0]-zz[1])*sg), (0, 6.5, 0), '#cfc4ae', 'quay', 2.)
    for nme, me in (('terrain', M), ('walls', W), ('plaza', PL)): v, t = me.arrays(); print(nme, len(v), len(t)); np.savez(L.WORK+f'/m_{nme}.npz', v=v, t=t)
