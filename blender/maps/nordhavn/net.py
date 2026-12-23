"""Nordhavn street network: splines, signed distances, public space. (system python or Blender python, numpy only)"""
import numpy as np, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = HERE+'/work/'; OUT = os.path.abspath(HERE+'/../../../public/assets/maps/nordhavn')+'/'
SIZE = 720.; N = 1440; CELL = SIZE/N; H2 = SIZE/2
FRONT = 3.7                      # facade line behind the kerb
def resample(C, closed, step):
    if closed: C = np.vstack([C, C[:1]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; k = np.r_[True, np.diff(d) > 1e-6]; C, d = C[k], d[k]
    n = max(2, int(round(d[-1]/step))); s = np.linspace(0, d[-1], n+1); s = s[:-1] if closed else s
    return np.stack([np.interp(s, d, C[:, 0]), np.interp(s, d, C[:, 1])], 1)
def fillet(P, closed, step=1.0, smooth=6.0):
    P = [tuple(map(float, p)) if len(p) == 3 else (*map(float, p), 0.) for p in P]; n = len(P); out = []
    for i, (x, z, r) in enumerate(P):
        p = np.array([x, z])
        if not closed and i in (0, n-1): out.append(p[None]); continue
        a = np.array(P[i-1][:2]); b = np.array(P[(i+1) % n][:2]); u = (a-p)/np.linalg.norm(a-p); v = (b-p)/np.linalg.norm(b-p)
        half = np.arccos(np.clip(u@v, -1, 1))/2; t = min(r/np.tan(half), .49*np.linalg.norm(a-p), .49*np.linalg.norm(b-p)) if r else 0
        if t < .5: out.append(p[None]); continue
        r = t*np.tan(half); c = p+(u+v)/np.linalg.norm(u+v)*r/np.sin(half); s, e = p+u*t-c, p+v*t-c
        a0, a1 = np.arctan2(s[1], s[0]), np.arctan2(e[1], e[0]); d = (a1-a0+np.pi) % (2*np.pi)-np.pi
        k = np.linspace(0, 1, max(3, int(abs(d)*r)+2)); out.append(c+r*np.stack([np.cos(a0+d*k), np.sin(a0+d*k)], 1))
    C = resample(np.concatenate(out), closed, step)
    if smooth:
        k = np.exp(-.5*(np.arange(-24, 25)/(smooth/step))**2); k /= k.sum()
        E = np.pad(C, ((24, 24), (0, 0)), mode='wrap' if closed else 'reflect', **({} if closed else {'reflect_type': 'odd'}))
        C = np.stack([np.convolve(E[:, i], k, 'valid') for i in (0, 1)], 1); C = resample(C, closed, step)
    return C
def tangents(C, closed=True):
    T = (np.roll(C, -1, 0)-np.roll(C, 1, 0)) if closed else np.gradient(C, axis=0)
    return T/np.linalg.norm(T, axis=1)[:, None]
CIRC = [(-318, 141, 40), (300, 141, 44), (300, 34, 38), (208, 14, 36), (222, -92, 40), (312, -150, 44), (252, -272, 46), (128, -238, 48), (136, -128, 40), (97, -74, 34), (97, 50, 30), (-37, 50, 30),
        (-37, -96, 45), (-8, -190, 40), (-22, -296, 40), (-138, -308, 40), (-186, -214, 40), (-290, -196, 42), (-296, -24, 40), (-196, -8, 34), (-192, 66, 32), (-318, 66, 34)]
# side streets: name, width, points
SIDES = [('strandgade', 10, [(38, 50), (44, 141)]), ('tollbod', 10, [(208, 14), (196, 80, 40), (200, 141)]), ('kongens', 11, [(97, -18), (150, -26, 30), (212, -34)]),
         ('bispe', 10, [(-196, -6), (-120, -20, 40), (-37, -18)]), ('skipper', 9, [(-192, 60), (-170, 100, 30), (-172, 141)]), ('klokker', 9, [(136, -190), (60, -178, 40), (-8, -186)]), ('fjell', 9, [(222, -92), (170, -160, 40), (131, -190)]),
         ('nordre', 9, [(-290, -120), (-200, -120, 40), (-130, -110, 40), (-37, -84)])]
SQUARE = (-37., -72., 97., 50.)                       # main square (x0 z0 x1 z1), circuit runs round three sides
ICE = (-262., 170., 188., 322.)                       # frozen harbour, open for donuts
CANAL = [(-103, 150), (-103, 40, 40), (-116, -60, 30), (-180, -72, 30), (-235, -70, 30), (-360, -78)]; CANW = 13.
CHURCH = (-92., -238.)                                # stave church hill
def seg_dist(P, C, closed):
    from scipy.spatial import cKDTree
    B = np.roll(C, -1, 0) if closed else C[1:]; A = C if closed else C[:-1]
    t = cKDTree(C); d, i = t.query(P.reshape(-1, 2), workers=3); best = np.full(len(d), 1e9); n = len(A); Q = P.reshape(-1, 2)
    for o in (-1, 0):
        j = (i+o) % n if closed else np.clip(i+o, 0, n-1); a = A[j]; e = B[j]-a
        k = np.clip(((Q-a)*e).sum(1)/((e*e).sum(1)+1e-12), 0, 1); best = np.minimum(best, np.hypot(*(Q-a-e*k[:, None]).T))
    return best.reshape(P.shape[:-1])
def smin(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25
def rect(P, r, rad=0):
    c = np.array([(r[0]+r[2])/2, (r[1]+r[3])/2]); h = np.array([(r[2]-r[0])/2, (r[3]-r[1])/2])-rad; q = np.abs(P-c)-h
    return np.hypot(np.maximum(q[..., 0], 0), np.maximum(q[..., 1], 0))+np.minimum(q.max(-1), 0)-rad
def grid(n=N, size=SIZE):
    c = size/n; a = -size/2+(np.arange(n)+.5)*c; return np.stack(np.meshgrid(a, a), -1)
class Net:
    def __init__(s):
        s.circ = fillet(CIRC, True); L = len(s.circ); k = np.argmin(np.hypot(*(s.circ-np.array([-230, 141])).T)); s.circ = np.roll(s.circ, -k, 0)   # start on the quay
        T = tangents(s.circ); s.width = np.where((np.abs(s.circ[:, 1]-141) < 4) & (np.abs(s.circ[:, 0]) < 290), 16., 13.5); ker = np.ones(31)/31; s.width = np.convolve(np.pad(s.width, 15, mode='wrap'), ker, 'valid')
        s.side = [(n, w, fillet(p, False)) for n, w, p in SIDES]; s.canal = fillet(CANAL, False)
    def fields(s, P):
        """dict of signed distances: road (circuit + sides + square rim), square, ice, canal"""
        from scipy.spatial import cKDTree
        i = cKDTree(s.circ).query(P.reshape(-1, 2), workers=3)[1].reshape(P.shape[:-1]); c = seg_dist(P, s.circ, True)-s.width[i]/2; r = c
        for _, w, C in s.side: r = smin(r, seg_dist(P, C, False)-w/2, 9.)
        return dict(circ=c, road=r, square=rect(P, SQUARE, 6), ice=rect(P, ICE, 10), canal=seg_dist(P, s.canal, False)-CANW/2)
