"""Snow cover, ice and tyre tracks of the ground plane -> marks.webp (R paint, B snow, A 1-ice), 8192 px"""
import json, math
from net import *
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None; W = 8192; K = W/SIZE; rng = np.random.default_rng(3); net = Net(); z = np.load(WORK+'raster.npz'); L = json.load(open(WORK+'layout.json'))
def noise(n, lo, p):
    f = np.fft.fftfreq(n)*n; r = np.hypot(*np.meshgrid(f, f)); a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n)))*np.where(r > lo, 1/np.maximum(r, 1)**p, 0)).real; return ((a-a.mean())/a.std()).astype(np.float32)
up = lambda a, s=W: np.asarray(Image.fromarray(np.asarray(a, np.float32)).resize((s, s), Image.BICUBIC))
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
R, C, sq, ice = z['road'], z['circ'], z['sq'], z['ice']; big, med = noise(N, 6, 1.5), noise(N, 40, 1.1)
# cover: thin on the driven crown, deep towards the kerbs; trodden on the square, wind-blown on the harbour ice
half = np.where(C < 0, 7.2, 5.); edge = ss(-half*.55, -.6, R); cov = .62+.32*edge+.17*big+.08*med
cov = np.where((sq < 0) & (R > 0), .66+.10*big+.08*med, cov); P = grid(); x, y = P[..., 0], P[..., 1]
hi = ss(3, -3, ice); harb = .20+.30*big+.10*med+.55*ss(-9, 0, ice); cov = cov*(1-hi)+harb*hi; cov = np.where((z['canal'] < .6) & (R > .3), .55+.3*big, cov); cov = np.where((R > 3.0) & (sq > 0) & (ice > 4) & (z['canal'] > .6), 1., cov)
for o in L['open']: q = ss(1.5, -2., rect(P, (o[0], 146, o[2], 176))); cov = cov*(1-q)+(.52+.14*big+.08*med)*q
# clear ice: harbour, canal, frozen melt-water along the gutters and on the quay
icy = np.maximum(hi*.97*ss(.75, .35, cov), 0); g2 = noise(N, 9, 1.35); quay = ss(20, 0, np.abs(y-141)-6)*(np.abs(x) < 318)
patch = ss(.72, 1.15, g2+.16*quay+.30*np.exp(-((R+1.5)/1.6)**2))*(R < .2); patch = np.maximum(patch, ss(.8, 1.15, g2)*((sq < 0) & (R > 0))); icy = np.maximum(icy, patch*.95); icy = np.where((z['canal'] < .6) & (R > .3), ss(.8, .5, cov)*.95, icy)
cov = np.clip(cov, 0, 1)
# tyre tracks: strokes painted at full size
tr = Image.new('L', (W, W), 0); d = ImageDraw.Draw(tr)
def px(P): return [tuple(((q+H2)*K).tolist()) for q in P]
def track(P, wd=.24, gap=1.5, v=150):
    t = tangents(P, False); n = np.stack([-t[:, 1], t[:, 0]], 1)
    for s in (-1, 1): d.line(px(P+n*s*gap/2), fill=int(v), width=max(1, round(wd*K)), joint='curve')
def lanes(Q, closed, half, m, reps):
    t = tangents(Q, closed); n = np.stack([-t[:, 1], t[:, 0]], 1); Lq = len(Q)
    for k in range(m):
        a = int(rng.integers(0, Lq)); ln = int(rng.uniform(80, 420)) if closed else Lq; idx = (a+np.arange(0, ln, 2)) % Lq if closed else np.arange(0, Lq, 2); s = idx*1.
        base = rng.choice([-1, 1])*rng.uniform(.18, .62)*half; w = base+1.0*np.sin(np.arange(len(idx))*2/rng.uniform(18, 60)+rng.uniform(0, 6))+.4*np.sin(np.arange(len(idx))*2/9.+rng.uniform(0, 6)); w = np.clip(w, -half+1.4, half-1.4); track(Q[idx]+n[idx]*w[:, None], rng.uniform(.20, .27), rng.uniform(1.45, 1.6), rng.uniform(90, 210))
lanes(net.circ, True, 6.8, 95, 1)
for _, w, C_ in net.side: lanes(C_, False, w/2, 7, 1)
def donut(cx, cz, r0, r1, m):
    for k in range(m):
        r = rng.uniform(r0, r1); a = rng.uniform(0, 6.28)+np.linspace(0, rng.uniform(3, 12), 200); q = r+np.linspace(0, rng.uniform(-3, 3), 200)+.5*np.sin(a*2.3); c = np.array([cx, cz])+rng.normal(0, 1.2, 2); track(c+np.stack([q*np.cos(a), q*np.sin(a)], 1), .26, rng.uniform(1.2, 3.), rng.uniform(100, 210))
donut(40, 232, 10, 27, 26); donut(-170, 235, 7, 18, 12); donut(30, -14, 7.5, 14, 12); donut(60, 205, 6, 14, 7); donut(-40, 240, 8, 22, 9); donut(290, 112-3, 1, 3, 0)
for _ in range(26):                                       # sweeping slides from the slipways out over the ice
    o = L['open'][int(rng.integers(3))]; p0 = np.array([(o[0]+o[2])/2+rng.uniform(-9, 9), 152.]); p1 = p0+[rng.uniform(-60, 60), 50]; p2 = np.array([rng.uniform(-240, 170), rng.uniform(190, 305)]); t = np.linspace(0, 1, 120)[:, None]; track(p0*(1-t)**2+2*p1*t*(1-t)+p2*t*t, .26, rng.uniform(1.4, 2.4), rng.uniform(90, 190))
tr = np.asarray(tr, np.float32)/255; m1 = np.tile(noise(2048, 90, .6), (4, 4)); m2 = up(noise(N, 20, 1.))
cut = tr*np.clip(.75+.25*m2+.12*m1, 0, 1); B = up(cov); B = B+.05*m1*(B > .05)-cut*.55*(1-ss(.9, 1., B)); 
# berm squeezed out beside each track
from scipy.ndimage import uniform_filter; bm = np.clip(uniform_filter(tr, 9)-tr, 0, 1); B += bm*.35
# footprints wander over the square and the pavements
fp = Image.new('L', (W, W), 0); fd = ImageDraw.Draw(fp)
for _ in range(420):
    p = np.array([rng.uniform(-30, 90), rng.uniform(-68, 44)]); a = rng.uniform(0, 6.28)
    for k in range(int(rng.uniform(20, 90))):
        a += rng.normal(0, .07); p = p+.62*np.array([math.cos(a), math.sin(a)]); s = .13*(1 if k % 2 else -1); q = (p+s*np.array([-math.sin(a), math.cos(a)])+H2)*K; e = np.array([math.cos(a), math.sin(a)])*1.1
        if -36 < p[0] < 96 and -72 < p[1] < 49: fd.line([tuple(q-e), tuple(q+e)], fill=200, width=2)
B -= np.asarray(fp, np.float32)/255*.38
I = np.clip(up(icy), 0, 1); I = I*np.clip(1-.35*tr, 0, 1); I = ss(.25, .75, I+.10*m1+.06*m2); del m1, m2, bm
Rr = np.zeros((W, W), np.uint8); pim = Image.fromarray(Rr); pd = ImageDraw.Draw(pim)
T = tangents(net.circ); n0 = np.array([-T[0][1], T[0][0]]); c0, t0 = net.circ[0], T[0]
for a in range(20):
    for b in range(3):
        if (a+b) % 2: pd.polygon(px([c0+n0*(-8+(a+u)*.8)+t0*(b*.8+v) for u, v in ((0, 0), (1, 0), (1, .8), (0, .8))]), fill=255)
for (cx, cz, dx, dz) in ((-37, -24, 0, 1), (97, -4, 0, 1), (44, 56, 1, 0), (-196+3, 20, 1, 0)):
    for k in range(-6, 7): p = np.array([cx, cz])+np.array([dz, dx])*k*.95; e = np.array([dx, dz])*1.6; nn = np.array([dz, dx])*.24; pd.polygon(px([p-e-nn, p+e-nn, p+e+nn, p-e+nn]), fill=235)
Rr = np.asarray(pim)
M = np.stack([Rr, np.zeros_like(Rr), (np.clip(B, 0, 1)*255).astype(np.uint8), 255-(I*250).astype(np.uint8)], -1); Image.fromarray(M, 'RGBA').save(OUT+'marks.webp', quality=80, alpha_quality=80, method=2, exact=True)
import os; pv = M[::8, ::8].astype(float); Image.fromarray(np.stack([pv[..., 2], pv[..., 2], 255-pv[..., 3]*.7], -1).clip(0, 255).astype(np.uint8)).save(WORK+'marks_preview.png'); Image.fromarray(M[5200:6000, 4300:5500, 2]).save(WORK+'marks_crop.png'); print('marks', os.path.getsize(OUT+'marks.webp')>>10)
