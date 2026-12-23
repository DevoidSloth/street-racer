"""Road paint, 8192 px over the map (8.8 cm a pixel): R white, G yellow, B wetness bias"""
import numpy as np, cv2
import layout as L
from layout import C, R, T, S, N, STEP, PLAZAS, near, poly_sd
def ramp(a):
    """4x (or 2x) mask -> 1x through a bell half a texel wide, so that thin lines carry no ripple; ground.js cuts it at .45, which is the paint edge"""
    a = np.asarray(a); f = a.shape[0]//16384; o = np.zeros((8192, 8192), np.float32); g = np.exp(-np.array([-1.25, -.75, -.25, .25, .75, 1.25])**2/.5); g /= g.sum()
    for y in range(0, 8192, 512):                                    # in bands, to stay small
        lo, hi = max(0, y*2-2), min(16384, (y+512)*2+2); b = a[lo*f:hi*f].astype(np.float32); b = b.reshape(hi-lo, f, 16384, f).mean((1, 3)) if f > 1 else b
        b = np.pad(b, ((2-(y*2-lo), 2-(hi-(y+512)*2)), (2, 2))); c = sum(g[k]*b[k:k+1023:2] for k in range(6)); o[y:y+512] = sum(g[k]*c[:, k:k+16383:2] for k in range(6))
    return np.minimum(o*255/max(1, a.max()), 255)
n = 32768; K = n/L.SIZE; im = np.zeros((n, n, 1), 'u1'); at = lambda s, o: (C[int(s/STEP) % N, :2]+R[int(s/STEP) % N]*np.asarray(o)); SH = 4
def px(p): return np.round((np.asarray(p)+L.HALF)*K*16-8).astype('i4')
def strip(s0, s1, o, w, ch=0, v=235):
    k = np.arange(int(s0/STEP), int(s1/STEP)+1) % N; oo = o(k) if callable(o) else np.full(len(k), o); a = C[k, :2]+R[k]*(oo-w/2)[:, None]; b = C[k, :2]+R[k]*(oo+w/2)[:, None]
    for i in range(0, len(k)-1, 40): j = min(len(k), i+41); P = np.r_[a[i:j], b[i:j][::-1]]; t = im[..., ch].copy() if False else None; quad(P, ch, v)
def quad(P, ch=0, v=235):
    q = px(P).reshape(-1, 1, 2); lo = (q.min(0)[0]//16-2).clip(0); hi = (q.max(0)[0]//16+3).clip(0, n); s = np.ascontiguousarray(im[lo[1]:hi[1], lo[0]:hi[0], ch]); cv2.fillPoly(s, [q-(lo*16).astype('i4')], int(v), cv2.LINE_AA, SH); im[lo[1]:hi[1], lo[0]:hi[0], ch] = s
W = C[:, 3]; inP = np.max([poly_sd(P, C[:, 0], C[:, 1]) for _, P, _ in PLAZAS], 0)
for sg in (-1, 1): strip(0, L.LEN, lambda k: sg*(W[k]/2-.34), .15)
curv = np.abs(L.K); s = 0
while s < L.LEN-4:
    tight = curv[int(s/STEP) % N] > 1/60
    if tight: strip(s, s+4.2, 0, .15); s += 4
    else: strip(s, s+3., 0, .15); s += 7.5
# double line through the hairpins
for a, b in ((930, 1010), (1630, 1690), (2085, 2140)): strip(a, b, .32, .13)
def zebra(s):
    k = int(s/STEP) % N; w = W[k]; m = int((w-1.2)/1.0)
    for i in range(m): o = -w/2+.6+(i+.25)*(w-1.2)/m; quad([at(s-1.7, o), at(s+1.7, o), at(s+1.7, o+.52), at(s-1.7, o+.52)])
for s in (150, 1345, 1880, 2070, 2175, 2380, 2712): zebra(s)
def text(s, o, t, h=3.2, w=.62, flip=1):
    F = cv2.FONT_HERSHEY_DUPLEX; img = np.zeros((90, 60*len(t)+20), 'u1'); cv2.putText(img, t, (10, 70), F, 2.2, 255, 6, cv2.LINE_AA); ys, xs = np.mgrid[0:90, 0:img.shape[1]]
    res = .015; gu, gv = np.meshgrid(np.arange(-w*len(t)/2, w*len(t)/2, res), np.arange(0, h, res)); c = np.array([at(s, o)]); k = int(s/STEP) % N; P = c+T[k]*(gv.ravel()[:, None])*flip+R[k]*gu.ravel()[:, None]*flip; u = (gu/(w*len(t))+.5)*(img.shape[1]-1); v = (1-gv/h)*70+8; val = cv2.remap(img, u.astype('f4'), v.astype('f4'), cv2.INTER_LINEAR).ravel(); q = np.floor((P+L.HALF)*K).astype(int); np.maximum.at(im[..., 0], (q[:, 1], q[:, 0]), (val*.92).astype('u1'))
for s, t in ((205, 'LENTO'), (905, 'LENTO'), (1600, 'LENTO'), (2050, 'LENTO')): text(s, 2.9, t); text(s+100, -2.9, t, flip=-1)
# start line: chequer at the harbour
for a in range(4):
    for i in range(24):
        if (a+i) % 2: o = -W[0]/2+.5+i*(W[0]-1)/24; quad([at(.5*a, o), at(.5*a+.5, o), at(.5*a+.5, o+(W[0]-1)/24), at(.5*a, o+(W[0]-1)/24)])
for q in range(8):
    s = -9-7.*q+2.4; o = 2.7*(1 if q % 2 else -1); quad([at(s, o-1.1), at(s+.16, o-1.1), at(s+.16, o+1.1), at(s, o+1.1)]); [quad([at(s-1.2, o+e), at(s, o+e), at(s, o+e+.14), at(s-1.2, o+e+.14)]) for e in (-1.1, .96)]
# ground.js cuts along .5 and adds the wear itself
out = np.zeros((8192, 8192, 3), 'u1'); out[..., 0] = ramp(im[..., 0])
cv2.imwrite(L.HERE+'/../../../public/assets/maps/amalfa/marks.webp', out[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 101])
