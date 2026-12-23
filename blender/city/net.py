"""Road network of the map: splines, analytic signed distance (system python, numpy)."""
import numpy as np
SIZE = 768.0; N = 1280; CELL = SIZE/N
FRONT = 4.7            # building line behind the kerb
def fillet(P, closed, step=1.0, smooth=7.0):
    """Polyline with corner radii (x, z, r) -> evenly sampled, eased curve."""
    P = [tuple(map(float, p)) if len(p) == 3 else (*map(float, p), 0.) for p in P]; n = len(P); out = []
    for i, (x, z, r) in enumerate(P):
        p = np.array([x, z])
        if not closed and i in (0, n-1): out.append(p[None]); continue
        a = np.array(P[i-1][:2]); b = np.array(P[(i+1) % n][:2]); u = (a-p)/np.linalg.norm(a-p); v = (b-p)/np.linalg.norm(b-p)
        half = np.arccos(np.clip(u@v, -1, 1))/2
        t = min(r/np.tan(half), .49*np.linalg.norm(a-p), .49*np.linalg.norm(b-p)) if r else 0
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
def resample(C, closed, step):
    if closed: C = np.vstack([C, C[:1]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; k = np.r_[True, np.diff(d) > 1e-6]; C, d = C[k], d[k]
    n = max(2, int(round(d[-1]/step))); s = np.linspace(0, d[-1], n+1); s = s[:-1] if closed else s
    return np.stack([np.interp(s, d, C[:, 0]), np.interp(s, d, C[:, 1])], 1)
def tangents(C, closed):
    T = (np.roll(C, -1, 0)-np.roll(C, 1, 0)) if closed else np.gradient(C, axis=0)
    return T/np.linalg.norm(T, axis=1)[:, None]

K = .83                 # plan drawn on a 900 m sheet, built at this scale
RC = np.array([60., 30.]); R_OUT, R_IN = 47., 23.; RM = 35.
CIRCUIT = [(RC[0]+RM, RC[1]+RM, RM), (RC[0]+RM, RC[1]-RM, RM), (10, RC[1]-RM, 30), (6, -130, 60), (112, -186, 55), (140, -318, 48), (285, -372, 60), (385, -240, 62),
  (252, -128, 52), (382, -30, 58), (318, 108, 66), (392, 215, 60), (338, 372, 62), (180, 338, 62), (96, 232, 60), (-60, 262, 75), (-190, 262, 70), (-300, 372, 60),
  (-392, 232, 62), (-275, 142, 48), (-392, 40, 56), (-352, -140, 70), (-385, -290, 50), (-250, -392, 60), (-128, -318, 58), (-128, -196, 55), (-248, -108, 55), (-232, RC[1]+RM, 50)]
W_CIRC = 16.
RCC = RC-10            # roundabout centre in the built map
# side roads : name, width, points (ends 'c' snap to the circuit, i.e. are trimmed)
SIDE = [('chuo', 14, [(60, 30), (180, 22, 80), (260, 40, 60), (350, 28)], (0, 1)),
        ('minami', 13, [(60, 30), (52, 130, 50), (20, 246)], (0, 1)),
        ('ichiba', 11, [(-150, 65), (-140, 150, 60), (-175, 262)], (1, 1)),
        ('kita', 12, [(6, -120), (-70, -150, 40), (-142, -200)], (1, 1)),
        ('nishi', 12, [(-242, 0), (-310, -30, 50), (-372, -20)], (1, 1)),
        ('higashi', 12, [(108, -186), (190, -160, 50), (268, -128)], (1, 1)),
        ('ura', 9, [(150, 24), (160, -60, 40), (150, -170)], (1, 1)),
        ('kawa', 11, [(-60, 262), (-55, 170, 40), (-40, 65)], (1, 1)),
        ('tera', 10, [(210, 30), (205, 130, 40), (180, 200, 40), (130, 285)], (1, 1)),
        ('danchi', 11, [(-240, -98), (-300, -200, 60), (-372, -200)], (1, 1)),
        ('kouen', 10, [(-60, -150), (-40, -260, 60), (50, -300, 50), (135, -300)], (1, 1)),
        ('oku', 9, [(-308, 142), (-215, 170, 40), (-152, 165)], (1, 1))]
HARBOUR = (-182., 229., 52., 322.)    # x0 z0 x1 z1
def seg_dist(P, C, closed):
    """min distance from points P (…,2) to a 1 m sampled curve, windowed."""
    from scipy.spatial import cKDTree
    A = C; B = np.roll(C, -1, 0) if closed else C[1:]; A = A if closed else C[:-1]
    t = cKDTree(C); d, i = t.query(P.reshape(-1, 2), workers=-1); best = np.full(len(d), 1e9); n = len(A); Q = P.reshape(-1, 2)
    for o in (-1, 0):
        j = (i+o) % n if closed else np.clip(i+o, 0, n-1); a = A[j]; e = B[j]-a
        k = np.clip(((Q-a)*e).sum(1)/((e*e).sum(1)+1e-12), 0, 1); best = np.minimum(best, np.hypot(*(Q-a-e*k[:, None]).T))
    return best.reshape(P.shape[:-1])
def smin(a, b, k): h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*k*.25
def rect_sdf(P, r):
    c = np.array([(r[0]+r[2])/2, (r[1]+r[3])/2]); h = np.array([(r[2]-r[0])/2, (r[3]-r[1])/2]); q = np.abs(P-c)-h
    return np.hypot(np.maximum(q[..., 0], 0), np.maximum(q[..., 1], 0))+np.minimum(q.max(-1), 0)
class Net:
    def __init__(s):
        sc = lambda P: [((p[0]-RC[0])*K+RC[0]-10, (p[1]-RC[1]-RM)*K+RC[1]+RM-10, *(q*.9 for q in p[2:])) for p in P]
        rb = [(x-10, z-10, r) for x, z, r in CIRCUIT[:3]]; s.circ = fillet(rb+sc(CIRCUIT[3:]), True); s.side = []; pts0 = sc
        L = len(s.circ)
        s.width = np.full(L, W_CIRC); d = np.hypot(*(s.circ-RCC).T)
        s.width += 2.5*np.exp(-((np.arange(L)-L*.97)/90.)**2)
        for name, w, pts, trim in SIDE:
            c = fillet([(RC[0]-10, RC[1]-10)]+pts0(pts[1:]) if pts[0] == (60, 30) else pts0(pts), False)
            for e in (0, 1):
                if trim[e]:
                    dd = seg_dist(c, s.circ, True); keep = dd > W_CIRC/2-.5; i = np.nonzero(keep)[0]
                    if len(i) == 0: continue
                    c = c[i[0]:] if e == 0 and dd[0] < 9 else c[:i[-1]+1] if e == 1 and dd[-1] < 9 else c
            s.side.append((name, w, c))
    def road(s, P, detail=False):
        d = seg_dist(P, s.circ, True)-W_CIRC/2
        r = np.hypot(*np.moveaxis(P-RCC, -1, 0)); d = smin(d, r-R_OUT, 10.)
        for _, w, c in s.side: d = smin(d, seg_dist(P, c, False)-w/2, 12.)
        lot = rect_sdf(P, HARBOUR)-4; d2 = smin(d, lot, 14.)
        isl = R_IN-r; out = np.maximum(d2, isl)
        return (out, lot, r) if detail else out
def grid(n=N):
    c = SIZE/n; a = -SIZE/2+(np.arange(n)+.5)*c; return np.stack(np.meshgrid(a, a), -1)      # [iz, ix] -> (x, z)
