"""Porto Amalfa, stage 1 (conda python, CPU): circuit, height profile, terrain, sim fields. -> work/layout.npz + work/layout.json"""
import numpy as np, json, os
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d, zoom
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = HERE+'/work'; SIZE = 720.; HALF = 360.
# control points: x, z, height, width.  Sea lies south (+z) and west (-x); the sun sets over it.
CP = [
 (150,200,3.0,14),(90,203,3.0,14),(30,204,3.0,14),(-30,201,3.0,13.5),(-82,187,3.4,12.5),
 (-122,162,5.2,12.5),(-158,168,7.6,12.5),(-196,196,10.4,12.5),(-242,196,13.6,12.5),(-280,164,17.0,13),(-302,114,20.4,13),(-313,58,24.0,13),
 (-302,4,27.6,12.5),(-292,-50,31.4,12),(-298,-106,35.2,12),(-308,-160,38.8,12.5),(-296,-212,42.0,12.5),(-262,-252,44.6,13),(-218,-250,46.6,13),(-196,-214,48.2,13),
 (-212,-172,49.2,12.5),(-204,-128,49.8,12),(-166,-104,50.0,12),(-130,-122,50.0,12),(-92,-134,50.0,12.5),(-56,-112,50.0,13),(-18,-98,50.0,13),(22,-108,49.6,11.5),(60,-128,48.8,11),
 (98,-130,47.6,11),(130,-108,46.0,11.5),(164,-98,44.2,12),(204,-116,42.0,12.5),(244,-144,39.6,13),(284,-146,37.4,13.5),(306,-120,35.4,14),(292,-90,33.6,14),
 (252,-74,31.8,12.5),(206,-62,29.8,12),(160,-34,27.6,12),(112,-26,25.6,11),(62,-40,23.6,11),(12,-30,21.8,11),(-34,-4,19.8,11.5),(-74,10,18.0,12.5),(-98,34,16.4,14),(-78,60,15.0,14),(-36,64,13.8,12),
 (12,52,12.8,11.5),(62,46,11.8,11.5),(110,58,10.8,11.5),(156,54,9.6,12),(200,22,8.4,12.5),(246,6,7.2,13),(288,18,6.2,13.5),(306,52,5.2,14),(288,86,4.3,13.5),
 (248,104,3.6,13),(218,128,3.2,13),(208,164,3.0,13.5),(186,192,3.0,14)]
STEP = .5
def spline(P, n=60):
    P = np.array(P, float); m = len(P); xy = P[:, :2]; d = np.linalg.norm(np.roll(xy, -1, 0)-xy, axis=1)**.5; out = []
    for i in range(m):  # centripetal catmull-rom
        p = [P[(i+k-1) % m] for k in range(4)]; t = np.cumsum([0, d[(i-1) % m], d[i], d[(i+1) % m]]); u = np.linspace(t[1], t[2], n, endpoint=False)[:, None]
        a1 = (t[1]-u)/(t[1]-t[0])*p[0]+(u-t[0])/(t[1]-t[0])*p[1]; a2 = (t[2]-u)/(t[2]-t[1])*p[1]+(u-t[1])/(t[2]-t[1])*p[2]; a3 = (t[3]-u)/(t[3]-t[2])*p[2]+(u-t[2])/(t[3]-t[2])*p[3]
        b1 = (t[2]-u)/(t[2]-t[0])*a1+(u-t[0])/(t[2]-t[0])*a2; b2 = (t[3]-u)/(t[3]-t[1])*a2+(u-t[1])/(t[3]-t[1])*a3; out.append((t[2]-u)/(t[2]-t[1])*b1+(u-t[1])/(t[2]-t[1])*b2)
    return np.concatenate(out)
def circuit():
    c = spline(CP); 
    for it in range(3):
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[c, c[:1]], axis=0)[:, :2], axis=1))]; N = int(round(L[-1]/STEP)); s = np.arange(N)*L[-1]/N; cc = np.r_[c, c[:1]]; c = np.stack([np.interp(s, L, cc[:, k]) for k in range(4)], 1)
        c[:, :2] = gaussian_filter1d(c[:, :2], 5/STEP if it == 0 else 1/STEP, axis=0, mode='wrap'); c[:, 2] = gaussian_filter1d(c[:, 2], 16/STEP if it == 0 else 2/STEP, mode='wrap'); c[:, 3] = gaussian_filter1d(c[:, 3], 8/STEP, mode='wrap')
    return c, L[-1]
C, LEN = circuit(); N = len(C); STEP = LEN/N
T = np.roll(C[:, :2], -1, 0)-np.roll(C[:, :2], 1, 0); T /= np.linalg.norm(T, axis=1)[:, None]; R = np.stack([-T[:, 1], T[:, 0]], 1)  # right-hand side of travel in (x,z)
S = np.arange(N)*STEP; ang = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); K = gaussian_filter1d(np.gradient(ang, STEP), 2/STEP, mode='wrap')
TREE = cKDTree(C[:, :2])
def near(x, z):
    """nearest centreline: signed lateral offset (+ right), fractional index, height"""
    sh = np.shape(x); q = np.stack([np.ravel(x), np.ravel(z)], 1); _, i = TREE.query(q); dx = q-C[i, :2]; al = np.clip((dx*T[i]).sum(1), -STEP, STEP); fi = i+al/STEP; j = np.floor(fi).astype(int); f = fi-j; j0 = j % N; j1 = (j+1) % N
    p = C[j0]*(1-f)[:, None]+C[j1]*f[:, None]; r = R[j0]*(1-f)[:, None]+R[j1]*f[:, None]; d = q-p[:, :2]; dist = np.linalg.norm(d, axis=1); sg = np.where((d*r).sum(1) >= 0, 1., -1.); return (dist*sg).reshape(sh), (fi % N).reshape(sh), p[:, 2].reshape(sh), p[:, 3].reshape(sh)

# ---------------- plazas: polygon (x,z), height
SQ = np.array([(-92,-92),(-92,-168),(-4,-168),(-4,-92),(-20,-86),(-76,-86)], float)        # Piazza del Duomo
PORTO = np.array([(82,196),(82,150),(176,150),(196,170),(196,214),(-66,214),(-66,196)], float)  # harbour piazza + quay
PLAZAS = [('duomo', SQ, 50.0), ('porto', PORTO, 3.0)]
def poly_sd(P, x, z):
    """signed distance to polygon, + inside"""
    d = np.full(np.shape(x), 1e18); ins = np.zeros(np.shape(x), bool)
    for i in range(len(P)):
        a, b = P[i-1], P[i]; e = b-a; wx, wz = x-a[0], z-a[1]; t = np.clip((wx*e[0]+wz*e[1])/(e@e), 0, 1); d = np.minimum(d, (wx-e[0]*t)**2+(wz-e[1]*t)**2)
        c = (a[1] > z) != (b[1] > z); ins ^= c & (x < (b[0]-a[0])*(z-a[1])/(b[1]-a[1]+1e-30)+a[0])
    return np.where(ins, 1., -1.)*np.sqrt(d)
# ---------------- shoulders (left, right) along the lap
def ramp(rs, base):
    v = np.full(N, base, float)
    for a, b, k in rs: v[(S >= a) & (S < b)] = k
    return gaussian_filter1d(v, 3/STEP, mode='wrap')
# driving direction: quay westbound, so left = sea on the quay and the corniche
TOWN = [(1330,1500), (1870,2090), (2150,2420)]
ML = ramp([(a, b, 1.7) for a, b in TOWN], 1.0); MR = ramp([(a, b, 1.7) for a, b in TOWN]+[(0,190,2.6),(2700,2900,2.6)], 1.0)
def sstep(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def drive_sd(x, z, obst=()):
    d, fi, h, w = near(x, z); i = fi.astype(int) % N; m = np.where(d > 0, MR[i], ML[i]); sd = w/2+m-np.abs(d)
    for _, P, _ in PLAZAS: sd = np.maximum(sd, poly_sd(P, x, z))
    for o in obst: sd = np.minimum(sd, np.hypot(x-o[0], z-o[1])-o[2])
    return sd
def drive_h(x, z):
    d, fi, h, w = near(x, z)
    for _, P, ph in PLAZAS: k = sstep(0, 6, np.abs(d)-w/2-.2)*(poly_sd(P, x, z) > -3); h = h*(1-k)+ph*k
    return h
# ---------------- terrain
TN = 960; TC = 1.0; TH = 480.  # 1 m grid over +-480
def fbm(n, beta, seed, lo=4):
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n)[:, None]; g = np.fft.rfftfreq(n)[None]; k = np.sqrt(f*f+g*g); k[0, 0] = 1; a = k**(-beta/2); a[k < lo/n] = 0
    v = np.fft.irfft2(a*np.exp(2j*np.pi*r.random(a.shape)), (n, n)); return v/v.std()
COAST = np.array([(-455,-760),(-440,-560),(-428,-470),(-402,-400),(-372,-330),(-352,-255),(-344,-190),(-338,-130),(-332,-70),(-342,-10),(-352,50),(-346,110),(-336,165),(-312,212),(-272,238),(-232,236),(-196,222),(-160,214),(-120,212),(-84,214),(-66,215),(196,215),(214,206),(246,176),(300,158),(352,170),(396,206),(450,232),(520,220),(700,260)], float)
def solve_terrain():
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    c = 5.; n = int(2*TH/c); ax = -TH+(np.arange(n)+.5)*c; X, Z = np.meshgrid(ax, ax); land = np.r_[COAST, [(700,-760)]]; sd = poly_sd(land, X, Z)  # + on land
    d, fi, h, w = near(X, Z); W = np.zeros_like(X); H = np.zeros_like(X)
    def put(m, v, k): H[m] = np.broadcast_to(v, X.shape)[m]; W[m] = k
    put(sd < -2, -1.5-np.minimum(-sd*.35, 16), 1.)
    r = np.abs(d) < 8; put(r, h, 6.)
    for _, P, ph in PLAZAS: put((poly_sd(P, X, Z) > -1) & (sd > 0), ph, 6.)
    sg = fi*STEP; gg = (sg > 676) & (sg < 812); put(gg & (d > 9) & (d < 34), h+7.4+(np.abs(d)-9)*.42, 2.)
    # mountain wall behind the town
    crest = -300-40*np.sin(X/130)-30*np.sin(X/61+1); up = (Z < crest) & (sd > 6); peak = np.minimum(118+(crest-Z)*.85, 214)-np.maximum(-Z-425, 0)*.55+34*np.sin(X/90+.6)+16*np.sin(X/37+2); put(up, np.minimum(peak, 14+sd*1.02), .3)
    put((X > 380) & (Z < 120), 60+(X-380)*.55-(Z)*.32, .15); put((X > 332) & (X < 350) & (Z < 120) & (Z > -260), 24-.16*Z, .05)
    # low cliffs directly above the sea on the west, beach in the bay
    put((sd > 1) & (sd < 6) & (X < -300) & (Z < 170), 7., .02)
    b = (X > -190) & (X < -76) & (Z > 199); put(b & (sd > -2), np.clip(sd*.09+.35, 0, 2), 6.)
    lap = sp.diags([np.ones(n-1), -np.r_[1, 2*np.ones(n-2), 1], np.ones(n-1)], [-1, 0, 1]); Lp = sp.kron(sp.eye(n), lap)+sp.kron(lap, sp.eye(n))
    A = Lp.T@Lp*1.+(-Lp)*.03+sp.diags(W.ravel()); v = sl.spsolve(A.tocsc(), (W*H).ravel()).reshape(n, n)
    return ax, v, sd
def terrain():
    ax, v, _ = solve_terrain(); from scipy.interpolate import RectBivariateSpline as RB; a1 = -TH+(np.arange(TN)+.5)*TC; T0 = RB(ax, ax, v)(a1, a1); X, Z = np.meshgrid(a1, a1); q = poly_sd(np.r_[COAST, [(700,-760)]], X, Z); lo = np.clip(.3+q*.10, .3, 3.2); T0 = np.where(q > 1, lo+.5*((T0-lo)+np.sqrt((T0-lo)**2+1.5)), T0); return X, Z, T0
if __name__ == '__main__':
    g = np.gradient(C[:, 2], STEP); print('length %.0f' % LEN, 'grade max %.3f' % np.abs(g).max(), 'min radius %.1f' % (1/np.abs(K).max()))
    X, Z, T0 = terrain(); np.savez_compressed(WORK+'/t0.npz', T0=T0.astype('f4'))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(24, 12)); a = ax[0]; gy, gx = np.gradient(T0); sl = np.hypot(gx, gy); a.imshow(np.clip(sl, 0, 1.5), extent=(-480,480,480,-480), cmap='gray'); cs = a.contour(X[::4, ::4], Z[::4, ::4], T0[::4, ::4], levels=np.arange(-10, 260, 5), cmap='terrain', linewidths=.8); a.clabel(cs, fontsize=7); a.plot(C[:, 0], C[:, 1], 'r', lw=2)
    for _, P, _ in PLAZAS: a.fill(P[:, 0], P[:, 1], alpha=.5)
    for k in range(0, N, int(100/STEP)): a.text(C[k, 0], C[k, 1], '%d' % (k*STEP), fontsize=9, color='y')
    for x in (-200,-50,50,240): ax[1].plot(X[0], T0[:, int(x+480)], label=str(x))
    ax[1].plot(X[0], T0[480], label='EW z=0'); ax[1].legend(); ax[1].grid(); ax[1].set_aspect(1.5); plt.tight_layout(); plt.savefig('/private/tmp/claude-501/s/903620751922/scratchpad/amalfa/circ.png', dpi=60)
