"""Surfacing kit for car cabins: lofted sheets with cut-outs and rolled edges, sweeps, lathes, cushions, stitching.
Units metres, x forward, y left, z up. Every generator returns nothing and appends a part to a Kit; uv0 is always in metres along the surface."""
import numpy as np, math
from mathutils.geometry import delaunay_2d_cdt
from mathutils import Vector
A = lambda *p: np.array(p, float)
def nrm(v): v = np.asarray(v, float); return v/(np.linalg.norm(v, axis=-1, keepdims=True)+1e-12)
def ss(a, b, x): t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1); return t*t*(3-2*t)
MATS = ['soft', 'hard', 'leather', 'suede', 'fabric', 'weave', 'rubber', 'alu', 'satin', 'carpet', 'liner', 'gloss', 'chrome', 'carbon', 'thread', 'webbing', 'print', 'dial', 'needle', 'screen', 'warn', 'void', 'grille', 'wood', 'paint', 'vinyl', 'glass', 'mirror', 'skin', 'visor']

# ---------- curves
def pchip(X, Y):
    """monotone cubic through (X, Y[k]) ; X ascending ; returns f(x) -> (n,k)"""
    X = np.asarray(X, float); Y = np.asarray(Y, float); Y = Y[:, None] if Y.ndim == 1 else Y; h = np.diff(X)[:, None]; d = np.diff(Y, axis=0)/h; m = np.zeros_like(Y)
    if len(X) > 2:
        a, b = d[:-1], d[1:]; w1, w2 = 2*h[1:]+h[:-1], h[1:]+2*h[:-1]; ok = a*b > 0
        with np.errstate(divide='ignore', invalid='ignore'): g = (w1+w2)/(w1/a+w2/b)
        m[1:-1] = np.where(ok, g, 0)
    m[0], m[-1] = d[0], d[-1]
    def f(x):
        x = np.clip(np.atleast_1d(np.asarray(x, float)), X[0], X[-1]); i = np.clip(np.searchsorted(X, x)-1, 0, len(X)-2); H = h[i]; t = (x[:, None]-X[i][:, None])/H; t2, t3 = t*t, t*t*t
        return (2*t3-3*t2+1)*Y[i]+(t3-2*t2+t)*H*m[i]+(-2*t3+3*t2)*Y[i+1]+(t3-t2)*H*m[i+1]
    return f
def curve(P, n, closed=False):
    """centripetal Catmull-Rom through points, n samples evenly by length"""
    P = np.asarray(P, float)
    if len(P) == 2: return P[0]+(P[1]-P[0])*np.linspace(0, 1, n)[:, None]
    Q = np.concatenate([P[-1:], P, P[:2]]) if closed else np.concatenate([2*P[:1]-P[1:2], P, 2*P[-1:]-P[-2:-1]]); o = []
    for i in range(1, len(Q)-2):
        p = Q[i-1:i+3]; t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)**.5+1e-9)]); x = np.linspace(t[1], t[2], 24, endpoint=False)[:, None]
        L = lambda a, b, ta, tb: a*(tb-x)/(tb-ta)+b*(x-ta)/(tb-ta); a1, a2, a3 = L(p[0], p[1], t[0], t[1]), L(p[1], p[2], t[1], t[2]), L(p[2], p[3], t[2], t[3]); o.append(L(L(a1, a2, t[0], t[2]), L(a2, a3, t[1], t[3]), t[1], t[2]))
    return even(np.concatenate(o+[P[:1] if closed else P[-1:]]), n+1 if closed else n)[:n]
def even(P, n):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); return np.stack([np.interp(np.linspace(0, s[-1], n), s, P[:, k]) for k in range(P.shape[1])], 1)
def fillet(P, R, n=6, closed=True):
    """round polygon corners; P (k,2|3), R scalar or list ; soft blend close to curvature continuous"""
    P = np.asarray(P, float); k = len(P); R = np.full(k, R, float) if np.isscalar(R) else np.asarray(R, float); o = []
    for i in range(k):
        if not closed and i in (0, k-1): o.append(P[i][None]); continue
        a, b, c = P[i-1], P[i], P[(i+1) % k]; la, lc = np.linalg.norm(a-b), np.linalg.norm(c-b); r = min(R[i], la*.48, lc*.48)
        if r < 1e-5: o.append(b[None]); continue
        s, e = b+(a-b)/la*r, b+(c-b)/lc*r; t = np.linspace(0, 1, n+1)[:, None]; h = .62; o.append((1-t)**3*s+3*(1-t)**2*t*(s+(b-s)*h*1.0)+3*(1-t)*t*t*(e+(b-e)*h)+t**3*e)
    return np.concatenate(o)
def rr(c, w, h, r, n=5): c = A(*c); return fillet([c+A(-w/2, -h/2), c+A(w/2, -h/2), c+A(w/2, h/2), c+A(-w/2, h/2)], r, n)
def circ(c, r, n=32, r2=None): a = np.linspace(0, 2*math.pi, n, endpoint=False); return np.stack([c[0]+r*np.cos(a), c[1]+(r2 or r)*np.sin(a)], 1)
def dens(P, d):
    """closed loop with no edge longer than d"""
    o = []
    for a, b in zip(P, np.roll(P, -1, 0)): k = max(1, int(math.ceil(np.linalg.norm(b-a)/d))); o.append(a+(b-a)*np.linspace(0, 1, k, endpoint=False)[:, None])
    return np.concatenate(o)
def grow(P, d):
    """offset a closed ccw loop outwards by d"""
    e = np.roll(P, -1, 0)-P; n = nrm(np.stack([e[:, 1], -e[:, 0]], 1)); m = nrm(n+np.roll(n, 1, 0)); c = np.clip((m*n).sum(1), .4, 1); return P+m*(d/c)[:, None]
def ccw(P): return P if (P[:, 0]*np.roll(P[:, 1], -1)-np.roll(P[:, 0], -1)*P[:, 1]).sum() > 0 else P[::-1]
def inpoly(P, q):
    x, y = q[:, 0], q[:, 1]; c = np.zeros(len(q), bool); a, b = P, np.roll(P, 1, 0)
    for (x0, y0), (x1, y1) in zip(a, b): m = (y0 > y) != (y1 > y); c ^= m & (x < (x1-x0)*(y-y0)/(y1-y0+1e-30)+x0)
    return c
# physical look per material, shared by Cycles and the game: detail layer, tile (m), relief, roughness, metal, sheen, cavity strength, reflectance
LAYERS = ['leather', 'plastic', 'knit', 'dots', 'suede', 'carpet', 'webbing', 'brushed', 'twill', 'perf', 'felt', 'smudge', 'wood']
PHYS = dict(soft=('leather', .070, .75, .60, 0, 0, .5, .035), hard=('plastic', .055, .50, .50, 0, 0, .35, .04), leather=('leather', .034, .60, .44, 0, 0, .6, .045), suede=('suede', .085, .55, .95, 0, .6, .9, .03), fabric=('knit', .060, .85, .92, 0, .35, .9, .03), weave=('dots', .072, 1., .88, 0, .30, 1., .03), rubber=('plastic', .030, .55, .72, 0, 0, .5, .035),
    alu=('brushed', .110, .30, .33, 1, 0, .8, .5), satin=('plastic', .030, .16, .40, 0, 0, .2, .05), carpet=('carpet', .110, 1.2, 1., 0, .30, 1., .02), liner=('felt', .110, .60, .98, 0, .30, .9, .02), gloss=('smudge', .240, .05, .09, 0, 0, 0, .045), chrome=('brushed', .110, .02, .13, 1, 0, 0, .6), carbon=('twill', .064, .05, .10, 0, 0, 1., .05), thread=('webbing', .012, .6, .75, 0, .2, .4, .03), webbing=('webbing', .048, .8, .58, 0, .15, .9, .04),
    print=('plastic', .05, 0, .5, 0, 0, 0, .03), dial=('plastic', .030, .10, .55, 0, 0, 0, .03), needle=('plastic', .05, 0, .4, 0, 0, 0, .04), screen=('smudge', .240, 0, .20, 0, 0, 0, .04), warn=('plastic', .05, 0, .4, 0, 0, 0, .03), void=('plastic', .05, 0, 1., 0, 0, 0, .0), grille=('perf', .046, .9, .55, 0, 0, 1., .04), wood=('wood', .180, .25, .10, 0, 0, 1., .05), paint=('plastic', .05, .0, .22, 0, 0, 0, .05), vinyl=('leather', .058, .50, .54, 0, 0, .45, .04),
    glass=('smudge', .20, 0, .04, 0, 0, 0, .04), mirror=('smudge', .20, 0, .02, 1, 0, 0, .9), skin=('leather', .03, .3, .5, 0, 0, .3, .03), visor=('smudge', .2, 0, .05, 0, 0, 0, .05))
class Fr:
    """local frame: maps (u, v, h) -> o + u ex + v ey + h ez"""
    def __init__(s, o, ex, ey, flip=False): s.o = A(*o); s.x = nrm(ex); s.y = nrm(np.asarray(ey, float)-s.x*np.dot(ey, s.x)); s.z = np.cross(s.x, s.y)*(-1 if flip else 1)
    def __call__(s, u, v=0, h=0): u, v, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float), np.asarray(h, float)); return s.o+u[..., None]*s.x+v[..., None]*s.y+h[..., None]*s.z
    def at(s, u, v, h=0): f = Fr.__new__(Fr); f.o = s(u, v, h); f.x, f.y, f.z = s.x, s.y, s.z; return f
    def rot(s, a): f = Fr.__new__(Fr); c, k = math.cos(a), math.sin(a); f.o = s.o; f.x = s.x*c+s.y*k; f.y = s.y*c-s.x*k; f.z = s.z; return f
    def tilt(s, a, ax='x'):
        f = Fr.__new__(Fr); c, k = math.cos(a), math.sin(a); f.o = s.o
        if ax == 'x': f.x = s.x; f.y = s.y*c+s.z*k; f.z = s.z*c-s.y*k
        else: f.y = s.y; f.x = s.x*c+s.z*k; f.z = s.z*c-s.x*k
        return f
    M = property(lambda s: np.stack([s.x, s.y, s.z, s.o], 1))

class Loft:
    """sections along one axis: S[pos] = [(a, b, r) ...] control polygon with corner radii; blended by monotone cubics, corners filleted.
    call (u, t): u along the axis, t in 0..1 of the section length at u. put(a,b)->3d built by `axes`: 'y' section in (x,z), 'x' section in (y,z), 'z' section in (x,y)"""
    def __init__(s, S, ax='y', m=120, lin=False):
        s.X = np.array(sorted(S)); s.C = np.array([S[k] for k in sorted(S)], float); s.k = s.C.shape[1]; s.f = pchip(s.X, s.C.reshape(len(s.X), -1)) if len(s.X) > 1 else (lambda x: np.repeat(s.C.reshape(1, -1), len(np.atleast_1d(x)), 0)); s.ax = ax; s.m = m; s.cache = {}
    def sec(s, u):
        u = round(float(u), 5)
        if u not in s.cache: c = s.f(u)[0].reshape(s.k, 3); P = fillet(c[:, :2], c[:, 2], 10, False); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s.cache[u] = (P, L)
        return s.cache[u]
    def ab(s, u, t):
        u, t = np.broadcast_arrays(np.asarray(u, float), np.asarray(t, float)); sh = u.shape; u, t = u.ravel(), t.ravel(); o = np.empty((len(u), 2)); q = np.round(u, 5)
        for k in np.unique(q): i = q == k; P, L = s.sec(k); x = t[i]*L[-1]; o[i, 0] = np.interp(x, L, P[:, 0]); o[i, 1] = np.interp(x, L, P[:, 1])
        return o.reshape(sh+(2,))
    def __call__(s, u, t):
        o = s.ab(u, t); u = np.broadcast_to(np.asarray(u, float), o.shape[:-1]); a, b = o[..., 0], o[..., 1]
        return np.stack({'y': (a, u, b), 'x': (u, a, b), 'z': (a, b, u)}[s.ax], -1)
    def len(s, u): return s.sec(u)[1][-1]
    def find(s, u, b, k=1, lo=0., hi=1., inc=None):
        """section parameter where coordinate k (0 a, 1 b) equals b ; monotone inside lo..hi"""
        u, b = np.broadcast_arrays(np.asarray(u, float), np.asarray(b, float)); o = np.empty(u.size)
        for i, (x, y) in enumerate(zip(u.ravel(), b.ravel())): t = np.linspace(lo, hi, 90); q = s.ab(np.full(90, x), t)[:, k]; w = np.argsort(q, kind='stable'); o[i] = np.interp(y, q[w], t[w])
        return o.reshape(u.shape)

class Kit:
    def __init__(s, q=1.): s.parts = []; s.node = 'cabin'; s.q = q; s.lo_ = 0; s.col = {}; s.tag = ''; s.pivots = {}
    def add(s, V, T, N, UV, mat, col=None, lo=None, two=False):
        V, T, N, UV = np.asarray(V, float), np.asarray(T, int), np.asarray(N, float), np.asarray(UV, float)
        if not len(T): return
        a = V[T]; g = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); L = np.linalg.norm(g, axis=1); T = T[L > 1e-12]; g = g[L > 1e-12]; w = (g*N[T].sum(1)).sum(1) < 0; T = T.copy(); T[w] = T[w][:, ::-1]
        if two: V, N, UV, T = np.concatenate([V, V-N*.0006]), np.concatenate([N, -N]), np.concatenate([UV, UV]), np.concatenate([T, T[:, ::-1]+len(V)])
        s.parts.append(dict(V=V, T=T, N=nrm(N), UV=UV, mat=mat, col=tuple(col if col is not None else s.col.get(mat, (.02, .02, .022))), node=s.node, lo=s.lo_ if lo is None else lo, tag=s.tag))
    # ---- grid of points (n,m,3)
    def grid(s, P, mat, cu=False, cv=False, uv=None, out=None, N=None, **k):
        P = np.asarray(P, float); n, m = P.shape[:2]; Q = P
        du = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1); dv = np.linalg.norm(np.diff(P, axis=1), axis=2).mean(0)
        if cu: du = np.append(du, np.linalg.norm(P[0]-P[-1], axis=1).mean())
        if cv: dv = np.append(dv, np.linalg.norm(P[:, 0]-P[:, -1], axis=1).mean())
        U, W = np.concatenate([[0], np.cumsum(du)]), np.concatenate([[0], np.cumsum(dv)])
        if N is None:
            gu = (np.roll(P, -1, 0)-np.roll(P, 1, 0)) if cu else np.gradient(P, axis=0); gv = (np.roll(P, -1, 1)-np.roll(P, 1, 1)) if cv else np.gradient(P, axis=1); N = np.cross(gu, gv); L = np.linalg.norm(N, axis=2)
            bad = L < 1e-14
            if bad.any():   # poles take the mean of their neighbours
                for i, j in zip(*np.nonzero(bad)): i2 = 1 if i == 0 else n-2 if i == n-1 else i; j2 = j if i2 != i else (1 if j == 0 else m-2 if j == m-1 else j); N[i, j] = N[i2, :].sum(0) if i2 != i else N[:, j2].sum(0)
            N = nrm(N)
        if cu: P, N = np.concatenate([P, P[:1]]), np.concatenate([N, N[:1]])
        if cv: P, N = np.concatenate([P, P[:, :1]], 1), np.concatenate([N, N[:, :1]], 1)
        a, b = P.shape[:2]
        if out is not None:
            c = np.asarray(out, float); d = ((P-c)*N).sum(2).mean() if c.ndim == 1 and len(c) == 3 else c
            if d < 0: N = -N
        if uv is None: uv = np.stack(np.meshgrid(U[:a], W[:b], indexing='ij'), -1)
        i, j = [q.ravel() for q in np.meshgrid(np.arange(a-1), np.arange(b-1), indexing='ij')]; I = lambda x, y: x*b+y
        T = np.concatenate([np.stack([I(i, j), I(i+1, j), I(i+1, j+1)], 1), np.stack([I(i, j), I(i+1, j+1), I(i, j+1)], 1)]); s.add(P.reshape(-1, 3), T, N.reshape(-1, 3), uv.reshape(-1, 2), mat, **k)
    # ---- sheet: surface S(u,v) with outline, holes and rolled edges
    def sheet(s, S, outer, holes=(), mat='hard', r=.0015, depth=.004, seg=2, step=None, us=None, vs=None, dirn=None, edges='all', off=0., hd=None, hr=None, hdir=None, scale=(1, 1), hmat=None, flipn=False, back=False, **k):
        """outer/holes in (u,v); interior points on lines us/vs or a step grid; dirn = direction of the return flange (default -normal); hd/hr/hdir per hole overrides; scale = metres per uv unit"""
        eps = 1e-4; sc = A(*scale)
        def ev(q):
            u, v = q[:, 0], q[:, 1]; e = eps/sc; P = S(u, v); du = S(u+e[0], v)-S(u-e[0], v); dv = S(u, v+e[1])-S(u, v-e[1]); n = nrm(np.cross(du, dv)); n = -n if flipn else n; return P+n*off, n
        loops = [ccw(np.asarray(outer, float))]+[ccw(np.asarray(h, float))[::-1] for h in holes]; pts = np.concatenate(loops); E = []; o = 0
        for l in loops: n = len(l); E += [(o+i, o+(i+1) % n) for i in range(n)]; o += n
        lo, hi = loops[0].min(0), loops[0].max(0); g = np.zeros((0, 2))
        if step is not None: st = np.broadcast_to(np.asarray(step, float), (2,)); us = np.arange(lo[0]+st[0]/2, hi[0], st[0]) if us is None else us; vs = np.arange(lo[1]+st[1]/2, hi[1], st[1]) if vs is None else vs
        if us is not None:
            g = np.stack(np.meshgrid(us, vs, indexing='ij'), -1).reshape(-1, 2); m = inpoly(loops[0], g)
            for h in loops[1:]: m &= ~inpoly(h, g)
            g = g[m]; B = (pts*sc); d = np.full(len(g), 9.); gs = g*sc
            for i in range(0, len(g), 4000): d[i:i+4000] = np.sqrt(((gs[i:i+4000, None]-B[None])**2).sum(2).min(1))
            mn = min(np.diff(np.unique(np.round(np.asarray(us)*sc[0], 6))).min() if len(us) > 1 else 1, np.diff(np.unique(np.round(np.asarray(vs)*sc[1], 6))).min() if len(vs) > 1 else 1); g = g[d > mn*.45]
        V2 = [Vector(p) for p in np.concatenate([pts, g])*sc]; r_ = delaunay_2d_cdt(V2, E, [], 0, 1e-7); C = np.array([tuple(v) for v in r_[0]])/sc; T = np.array([f for f in r_[2] if len(f) == 3], int)
        ce = C[T].mean(1); m = inpoly(loops[0], ce)
        for h in loops[1:]: m &= ~inpoly(h, ce)
        P, N = ev(C); s.add(P, T[m], N, C*sc, mat, **k); ek = {a: b for a, b in k.items() if a != 'two'}
        for li, l in enumerate(loops):
            if li == 0 and edges in ('holes', 'none') or li and edges in ('outer', 'none'): continue
            P, N = ev(l); t = nrm(np.roll(P, -1, 0)-np.roll(P, 1, 0)); w = nrm(np.cross(t, N))*(-1 if flipn else 1); rr_ = (hr[li-1] if li and hr is not None and hr[li-1] is not None else r); dp = (hd[li-1] if li and hd is not None and hd[li-1] is not None else depth); dd = dirn if not li else (hdir if hdir is not None else dirn); dd = -N if dd is None else nrm(np.broadcast_to(np.asarray(dd, float), N.shape)); G, GN = [], []
            for a in np.linspace(0, math.pi/2, seg+1): G.append(P+rr_*(math.sin(a)*w-(1-math.cos(a))*N)); GN.append(math.cos(a)*N+math.sin(a)*w)
            if dp: G += [G[-1]+dd*dp*.5, G[-1]+dd*dp]; GN += [w, w]
            G, GN = np.array(G), np.array(GN); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[list(range(len(P)))+[0]], axis=0), axis=1))]); H = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, 0], axis=0), axis=1))]); uv = np.stack(np.meshgrid(H, L, indexing='ij'), -1)
            s.grid(np.concatenate([G, G[:, :1]], 1), (hmat if li and hmat else mat), uv=uv, N=np.concatenate([GN, GN[:, :1]], 1), **ek)
            if back and li == 0: q = G[-1]; c = q.mean(0); s.add(np.concatenate([q, c[None]]), [(i, (i+1) % len(q), len(q)) for i in range(len(q))], np.repeat(dd[:1] if dd.ndim == 2 else dd[None], len(q)+1, 0), np.concatenate([l, l.mean(0)[None]])*sc, mat, **ek)
    # ---- flat pieces: outline in a frame, raised by h, with bevel r and side walls down to -d
    def slab(s, F, loop, h=.003, mat='hard', r=.0008, holes=(), crown=0., seg=2, **k):
        loop = ccw(np.asarray(loop, float)); c = (loop.min(0)+loop.max(0))/2; R = np.abs(loop-c).max(0)+1e-9; loop2 = grow(loop, -r)
        S = (lambda u, v: F(u, v, h)) if not crown else (lambda u, v: F(u, v, h-crown*(((u-c[0])/R[0])**2+((v-c[1])/R[1])**2)))
        if crown and 'step' not in k: k['step'] = max(R)/3.
        if np.cross(F.x, F.y)@F.z < 0: k.setdefault('flipn', True)   # mirrored frames: keep the normal on the visible side
        s.sheet(S, loop2, [grow(ccw(np.asarray(q, float)), r) for q in holes], mat, r, max(h-r, 0), seg=seg, dirn=-F.z, **k)
    def box(s, F, w, h, d, mat='hard', r=.001, rc=None, **k): s.slab(F, rr((0, 0), w, h, rc or r*2.5, 4), d, mat, r, **k)
    # ---- turned parts: profile [(radius, height)] about frame z
    def lathe(s, F, prof, mat='hard', n=32, flute=0, fd=.0006, fr=(0, 1), ang=35, a0=0., a1=2*math.pi, **k):
        """profile is split at sharp corners so edges stay crisp"""
        p = np.asarray(prof, float); full = a1-a0 > 6.28; a = np.linspace(a0, a1, n+1); seg = [[0]]
        for i in range(1, len(p)):
            seg[-1].append(i)
            if i < len(p)-1:
                d0, d1 = p[i]-p[i-1], p[i+1]-p[i]; c = np.dot(d0, d1)/(np.linalg.norm(d0)*np.linalg.norm(d1)+1e-15)
                if c < math.cos(math.radians(ang)): seg.append([i])
        for sg in seg:
            q = p[sg]; d = np.gradient(q, axis=0) if len(q) > 2 else np.repeat(q[1:]-q[:1], 2, 0); nn = nrm(np.stack([d[:, 1], -d[:, 0]], 1)); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
            R = np.repeat(q[:, :1], n+1, 1)
            if flute: w = ((q[:, 1] >= fr[0]) & (q[:, 1] <= fr[1]))[:, None]; R = R-fd*w*(.5+.5*np.cos(a[None]*flute))
            P = F(R*np.cos(a), R*np.sin(a), np.repeat(q[:, 1:], n+1, 1)); N = nn[:, :1, None]*(np.cos(a)[None, :, None]*F.x+np.sin(a)[None, :, None]*F.y)+nn[:, 1:, None]*F.z
            s.grid(P, mat, uv=np.stack(np.meshgrid(L, a*max(q[:, 0].max(), .004), indexing='ij'), -1), N=N, **k)
    def disc(s, F, r, mat, n=32, r0=0., h=0., uv=None, **k):
        a = np.linspace(0, 2*math.pi, n+1); q = np.array([r0, r])[:, None]; u, v = q*np.cos(a), q*np.sin(a); P = F(u, v, h); s.grid(P, mat, uv=np.stack([u, v], -1) if uv is None else uv(u, v), N=np.broadcast_to(F.z, P.shape), **k)
    def quad(s, F, w, h, mat, d=0., uv=None, **k):
        u = np.array([[-w/2, -w/2], [w/2, w/2]]); v = np.array([[-h/2, h/2], [-h/2, h/2]]); P = F(u, v, d); s.grid(P, mat, uv=np.stack([u, v], -1) if uv is None else np.array([[(uv[0], uv[1]), (uv[0], uv[3])], [(uv[2], uv[1]), (uv[2], uv[3])]]), N=np.broadcast_to(F.z, P.shape), **k)
    # ---- sweeps
    def sweep(s, P, prof, mat='hard', up=(0, 0, 1), closed=False, caps=True, size=None, twist=None, open_=False, uv=None, **k):
        """profile (m,2) [side, up] along path; up vector or array; size = per-point scale (n,) or (n,2)"""
        P = np.asarray(P, float); n = len(P); t = nrm(np.roll(P, -1, 0)-np.roll(P, 1, 0)) if closed else nrm(np.gradient(P, axis=0)); up = np.broadcast_to(np.asarray(up, float), P.shape); b = nrm(np.cross(t, up)); c = np.cross(b, t)
        if twist is not None: a = np.asarray(twist)[:, None]; b, c = b*np.cos(a)+c*np.sin(a), c*np.cos(a)-b*np.sin(a)
        q = np.asarray(prof, float); z = np.ones((n, 2)) if size is None else (np.asarray(size, float)[:, None]*A(1, 1) if np.ndim(size) == 1 else np.asarray(size, float))
        G = P[:, None]+(q[None, :, :1]*z[:, None, :1])*b[:, None]+(q[None, :, 1:]*z[:, None, 1:])*c[:, None]; s._sweep(G, P, mat, closed, open_, caps and not closed, k)
    def _sweep(s, G, P, mat, closed, open_, caps, k):
        gu = (np.roll(G, -1, 0)-np.roll(G, 1, 0)) if closed else np.gradient(G, axis=0); gv = np.gradient(G, axis=1) if open_ else np.roll(G, -1, 1)-np.roll(G, 1, 1); N = nrm(np.cross(gu, gv))
        if not open_ and ((G-G.mean(1, keepdims=True))*N).sum() < 0: N = -N
        s.grid(G, mat, cu=closed, cv=not open_, N=N, **k)
        if caps and not open_:
            for i, sg in ((0, -1), (-1, 1)):
                q = G[i]; c = q.mean(0); n = nrm(P[i]-P[i-sg])
                if np.abs(q-c).max() > 1e-6: s.add(np.concatenate([q, c[None]]), [(j, (j+1) % len(q), len(q)) for j in range(len(q))], np.repeat(n[None], len(q)+1, 0), np.zeros((len(q)+1, 2)), mat, **k)
    def tube(s, P, r, mat='hard', n=10, closed=False, up=(0.013, .021, 1), r2=None, **k):
        a = np.linspace(0, 2*math.pi, n, endpoint=False); q = np.stack([np.cos(a), np.sin(a)*(1 if r2 is None else r2)], 1); s.sweep(P, q, mat, up, closed, size=np.broadcast_to(np.asarray(r, float), (len(P),)), **k)
    # ---- needlework: single threads lying on a surface
    def stitch(s, P, N, pitch=.0055, ln=.0038, r=.00045, mat='thread', closed=False, lift=.0002, slant=0., **k):
        P = np.asarray(P, float); N = np.broadcast_to(np.asarray(N, float), P.shape); P = np.concatenate([P, P[:1]]) if closed else P; N = np.concatenate([N, N[:1]]) if closed else N
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = int(L[-1]/pitch)
        if n < 1: return
        c = (np.arange(n)+.5)*L[-1]/n; q = lambda x, Q: np.stack([np.interp(x, L, Q[:, i]) for i in range(3)], 1); tt = np.array([-1, 1.]); hh = np.array([.1, .1]); O, T, NN = [], [], []; m = nrm(q(c, N))
        for j, (a, h) in enumerate(zip(tt, hh)):
            p = q(c+a*ln/2, P); t = nrm(q(c+1e-4, P)-q(c-1e-4, P)); b = np.cross(m, t); p = p+b*(slant*a*ln/2)
            for sd, up in ((-1, 0.), (0, 1.), (1, 0.)): O.append(p+b*sd*r+m*(h*r+up*r+lift)); NN.append(nrm(b*sd*.9+m*(.45+up)))
        O, NN = np.array(O), np.array(NN); i = np.arange(n); I = lambda j, w: (j*3+w)*n+i
        for j in range(len(tt)-1):
            for w in range(2): T += [np.stack([I(j, w), I(j+1, w), I(j+1, w+1)], 1), np.stack([I(j, w), I(j+1, w+1), I(j, w+1)], 1)]
        s.add(O.reshape(-1, 3), np.concatenate(T), NN.reshape(-1, 3), np.zeros((len(O)*n, 2)), mat, **k)
    def on(s, S, q, off=0., scale=(1, 1), flipn=False):
        """points and normals of a surface along a (u,v) polyline"""
        q = np.asarray(q, float); e = 1e-4/A(*scale); u, v = q[:, 0], q[:, 1]; P = S(u, v); n = nrm(np.cross(S(u+e[0], v)-S(u-e[0], v), S(u, v+e[1])-S(u, v-e[1]))); n = -n if flipn else n; return P+n*off, n
    def mark(s): return len(s.parts)
    def mirror(s, i0=0, y=0.):
        """copy parts i0.. to the other side"""
        for p in s.parts[i0:]: q = dict(p); q['V'] = p['V']*[1, -1, 1]+[0, 2*y, 0]; q['N'] = p['N']*[1, -1, 1]; q['T'] = p['T'][:, ::-1]; q['UV'] = p['UV']+[.37, .21]; s.parts.append(q)
    def move(s, i0, f):
        for p in s.parts[i0:]: p['V'], p['N'] = f(p['V'], p['N'])
    def tris(s, by='mat'):
        d = {}
        for p in s.parts: d[p[by]] = d.get(p[by], 0)+len(p['T'])
        return dict(sorted(d.items(), key=lambda q: -q[1]))
