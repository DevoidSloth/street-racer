"""Cuts a surf.py shell into real panels: constant true-width gaps, rolled sheet edges, seals, glass and lenses as their own pieces."""
import numpy as np, math
import surf, inner as inner_
from carlib import shp, ab, bbox, AX, Body, pattern, raise_, strip2, disc2, LENS
from kernel import boundary, compact, poly, polyline
from mathutils.bvhtree import BVHTree
from mathutils import Vector

def dense(P):
    """smooth 2D open curve through points"""
    if len(P) == 2: return P
    Q = surf.cs([(a, b, 0) for a, b in P])[:, :2]; return Q[::6].tolist()+[Q[-1].tolist()]
def pdist(P):
    P = np.array(P, float); a, e = P[:-1], np.diff(P, axis=0); L = (e*e).sum(1)+1e-15
    def d(x, y, sgn=False):
        x, y = np.ravel(x), np.ravel(y); o = np.empty(len(x))
        for i in range(0, len(x), 20000):
            px, py = x[i:i+20000, None]-a[None, :, 0], y[i:i+20000, None]-a[None, :, 1]; t = np.clip((px*e[:, 0]+py*e[:, 1])/L, 0, 1); q = (px-t*e[:, 0])**2+(py-t*e[:, 1])**2; j = q.argmin(1); r = np.arange(len(j)); d = np.sqrt(q[r, j]); o[i:i+20000] = d*np.where(e[j, 0]*py[r, j]-e[j, 1]*px[r, j] < 0, -1, 1) if sgn else d
        return o
    return d
VW = dict(front=lambda x: x > 1.3, rear=lambda x: x < -1.4)
def field(view, shape, line, o, sgn=False):
    """2D field in a view -> f(P,N) in true surface distance: the in-plane distance is divided by its slope along the skin"""
    if view == 'z': g2 = None; zz = lambda p: p[:, 2]-(shape(p[:, 0]) if callable(shape) else shape); g3 = zz if sgn else lambda p: np.abs(zz(p))
    else:
        if line: D = pdist(dense(shape)); g2 = lambda a, b: D(a, b, sgn)
        else: g2 = shp(shape)
        if o.get('loop') and not sgn: h = g2; g2 = lambda a, b: np.abs(h(a, b))
        g3 = lambda p: g2(*ab(view, p))
    x0, x1, z0, z1, y0 = o.get('x0', -9), o.get('x1', 9), o.get('z0', -9), o.get('z1', 9), o.get('y0', -9)
    def f(V):
        p, n = V[:, :3], V[:, 3:6]; g = g3(p); q = np.full(len(p), 1.); far = np.abs(g) > .06; m = ~far
        if m.any():
            pp, e = p[m], 1e-4; G = np.stack([(g3(pp+np.eye(3)[k]*e)-g3(pp-np.eye(3)[k]*e))/(2*e) for k in range(3)], 1); s = np.abs(pp[:, 1]) < 1e-3; G[s, 1] = 0 if view != 'side' else G[s, 1]
            G -= (G*n[m]).sum(1, keepdims=True)*n[m]; q[m] = np.clip(np.linalg.norm(G, axis=1), .22, 1.2)
        r = g/q; bad = (p[:, 0] < x0) | (p[:, 0] > x1) | (p[:, 2] < z0) | (p[:, 2] > z1) | (p[:, 1] < y0)
        if view == 'front': bad |= p[:, 0] < o.get('x0', 1.3)
        elif view == 'rear': bad |= p[:, 0] > o.get('x1', -1.4)
        elif view == 'side': bad |= p[:, 1] < o.get('y0', .45)
        elif view == 'top': bad |= p[:, 2] < o.get('z0', .55)
        r[bad] = np.maximum(np.abs(r[bad]), .5); return r
    return f
def refine(V, T, L, f, lim, near=.004, n=3, pick=None):
    """conforming subdivision of the skin close to f=0; new points follow the curvature given by the normals"""
    for _ in range(n):
        u = np.unique(T[L == 0]); g = np.full(len(V), 9.); g[u] = np.abs(f(V[u])) if pick is None else 0; E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); live = np.tile(L == 0, 3); k = np.sort(E, 1); e, inv = np.unique(k, axis=0, return_inverse=True); inv = inv.ravel(); ok = np.zeros(len(e), bool); ok[inv[live]] = True; ln = np.linalg.norm(V[e[:, 0], :3]-V[e[:, 1], :3], axis=1)
        m = ok & (ln > lim) & (np.minimum(g[e[:, 0]], g[e[:, 1]]) < near+ln)
        if pick is not None: m &= pick(V[e[:, 0]], V[e[:, 1]])
        if not m.any(): break
        a, b = V[e[m, 0]], V[e[m, 1]]; M = (a+b)/2; d = b[:, :3]-a[:, :3]; nn = M[:, 3:6]/np.linalg.norm(M[:, 3:6], axis=1, keepdims=True); M[:, 3:6] = nn; M[:, :3] += nn*(((d*b[:, 3:6]).sum(1)-(d*a[:, 3:6]).sum(1))/8)[:, None]; M[(a[:, 1] == 0) & (b[:, 1] == 0), 1] = 0
        z = ((a[:, 6] > 0) & (b[:, 6] > 0)); M[~z, 6:] = 0
        id_ = np.full(len(e), -1); id_[m] = len(V)+np.arange(m.sum()); V = np.concatenate([V, M]); q = id_[inv].reshape(3, -1).T; c = (q >= 0).sum(1); keep = c == 0; O, OL = [T[keep]], [L[keep]]
        w = c == 3; t, x = T[w], q[w]; O += [np.stack([t[:, 0], x[:, 0], x[:, 2]], 1), np.stack([x[:, 0], t[:, 1], x[:, 1]], 1), np.stack([x[:, 2], x[:, 1], t[:, 2]], 1), x]; OL += [L[w]]*4
        for i in range(3):
            j, h = (i+1) % 3, (i+2) % 3
            w = (c == 1) & (q[:, i] >= 0); t, x = T[w], q[w, i]; O += [np.stack([t[:, i], x, t[:, h]], 1), np.stack([x, t[:, j], t[:, h]], 1)]; OL += [L[w]]*2
            w = (c == 2) & (q[:, i] < 0); t, x, y = T[w], q[w, j], q[w, h]; O += [np.stack([t[:, h], y, x], 1), np.stack([y, t[:, i], x], 1), np.stack([t[:, i], t[:, j], x], 1)]; OL += [L[w]]*3
        T, L = np.concatenate(O), np.concatenate(OL)
    return V, T, L
def bend(V, T, L, deg):
    """one refinement pass on edges whose ends face more than deg apart"""
    ed = lambda A, B: np.degrees(np.arccos(np.clip((A[:, 3:6]*B[:, 3:6]).sum(1), -1, 1))) > deg
    return refine(V, T, L, None, .0014, 0, 2, ed)   # the short edges across a fold as well: one skipped row makes the highlight pulse
def split(V, T, L, f, lev, mask=None):
    """cut triangles on f=lev, every column of V is interpolated. returns V,T,L,inside"""
    idx = np.arange(len(T)) if mask is None else np.nonzero(mask)[0]; use = np.zeros(len(V), bool); use[T[idx]] = True; v = np.full(len(V), 9.); v[use] = f(V[use])-lev; v[np.abs(v) < 1e-7] = 1e-7
    ng = v < 0; k = ng[T].sum(1); c = np.zeros(len(T), bool); c[idx] = True; c &= (k > 0) & (k < 3)
    ins = np.zeros(len(T), bool); ins[idx] = k[idx] == 3
    if not c.any(): return V, T, L, ins, np.zeros(0, int)
    Tc, Lc, kc = T[c], L[c], k[c]; lone = np.where(kc[:, None] == 1, ng[Tc], ~ng[Tc]).argmax(1); r = np.arange(len(Tc)); a, b, d = Tc[r, lone], Tc[r, (lone+1) % 3], Tc[r, (lone+2) % 3]
    E = np.concatenate([np.stack([a, b], 1), np.stack([a, d], 1)]); u, inv = np.unique(np.sort(E, 1), axis=0, return_inverse=True); inv = inv.ravel(); p, q = V[u[:, 0]], V[u[:, 1]]; fa, fb = v[u[:, 0]], v[u[:, 1]]; lo, hi = np.zeros(len(u)), np.ones(len(u)); fl, fh = fa.copy(), fb.copy(); t = fa/(fa-fb)
    for _ in range(9):
        w = f(p+(q-p)*t[:, None])-lev; s = (w < 0) == (fl < 0); lo = np.where(s, t, lo); fl = np.where(s, w, fl); hi = np.where(s, hi, t); fh = np.where(s, fh, w); t = lo+(hi-lo)*np.clip(fl/(fl-fh+1e-30), .1, .9)
    M = p+(q-p)*t[:, None]; M[:, 3:6] /= np.linalg.norm(M[:, 3:6], axis=1, keepdims=True); n = len(V); x, y = n+inv[:len(Tc)], n+inv[len(Tc):]; li = kc == 1
    return np.concatenate([V, M]), np.concatenate([T[~c], np.stack([a, x, y], 1), np.stack([x, b, d], 1), np.stack([x, d, y], 1)]), np.concatenate([L[~c], Lc, Lc, Lc]), np.concatenate([ins[~c], li, ~li, ~li]), n+np.arange(len(u))

def zipped(T, P, most=7, size=.05):
    """points that lie on a neighbour's edge leave slits, which would be rolled like panel edges: small rings of open edges are closed"""
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); D = set(map(tuple, E.tolist())); nx = {}
    for a, c in D:
        if (c, a) not in D: nx.setdefault(c, []).append(a)
    add = []; done = set()
    for s0 in list(nx):
        if s0 in done: continue
        st = [[s0]]; best = None
        while st and best is None:
            r = st.pop(0)
            for a in nx.get(r[-1], ()):
                if a == s0 and len(r) > 2: best = r; break
                if a not in r and len(r) < most: st.append(r+[a])
            if len(st) > 60: break
        if best is None or max(np.linalg.norm(P[x]-P[y]) for x in best for y in best) > size: continue
        done.update(best); add += [(best[0], best[i], best[i+1]) for i in range(1, len(best)-1)]
    print('ZIP', len(add)); return np.concatenate([T, np.array(add, T.dtype)]) if add else T
def rolled(V, T, r=.0025, wall=.010, seg=2, dr=None):
    """panel -> panel + rolled edge + return flange.  V has columns pos, normal, radius, wall depth (0 = default)"""
    V, T, _ = compact(V, T); E = boundary(T, V[:, :3]); 
    if len(E) == 0: return V[:, :3], V[:, 3:6], T
    p, n = V[:, :3], V[:, 3:6]; d = p[E[:, 1]]-p[E[:, 0]]; acc = np.zeros_like(p)
    for i in (0, 1): np.add.at(acc, E[:, i], np.cross(d, n[E[:, i]]))
    b = np.unique(E); m = np.full(len(V), -1); m[b] = np.arange(len(b)); e = m[E]; t = acc[b]; n_ = n[b]; t -= (t*n_).sum(1, keepdims=True)*n_
    for _ in range(2):   # calm the direction on slivers
        q = t.copy(); np.add.at(q, e[:, 0], t[e[:, 1]]*.5); np.add.at(q, e[:, 1], t[e[:, 0]]*.5); t = q
    t[np.abs(p[b][:, 1]) < 1e-5, 1] = 0; t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-12
    R = np.where(V[b, 6] > 0, V[b, 6], r)[:, None]; W = np.where(V[b, 7] > 0, V[b, 7], wall)[:, None]; P, N, F = [p], [n], [T]; prev = b; c = len(p); q = p[b]
    for k in range(1, seg+2):
        th = min(k/seg, 1)*math.pi/2; o = R*(math.sin(th)*t-(1-math.cos(th))*n_); nn = math.cos(th)*n_+math.sin(th)*t
        if k == seg+1: o = o-n_*W; nn = t
        P.append(q+o); N.append(nn); cur = c+np.arange(len(b)); c += len(b); A, B = prev, cur
        i0, i1 = (E[:, 0], E[:, 1]) if k == 1 else (e[:, 0], e[:, 1]); a0, a1 = (i0, i1) if k == 1 else (prev[i0], prev[i1]); b0, b1 = cur[e[:, 0]], cur[e[:, 1]]; F += [np.stack([a0, b0, b1], 1), np.stack([a0, b1, a1], 1)]; prev = cur
    return np.concatenate(P), np.concatenate(N), np.concatenate(F)

CLEAR = dict(tail='redlens', brake='redlens', amber='amblens', rev='lens')
def lampcell(tri, f, shape, view, kind, o, out):
    """what sits behind a coloured lens: moulded ribs, parabolic bowls with bulbs, side walls.  The skin of the opening is cut along every rib, so all edges stay sharp"""
    V = tri.reshape(-1, 8).copy(); V, iv = np.unique(np.round(V, 7), axis=0, return_inverse=True); T = iv.reshape(-1, 3); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; g = shp(shape); L0 = lambda t: np.zeros(len(t), int)
    v, t, l, ins, new = split(V, T, L0(T), f, -.0016); t = t[ins]
    if len(t) == 0: return False
    y0, y1, z0, z1 = v[t][:, :, 1].min(), v[t][:, :, 1].max(), v[t][:, :, 2].min(), v[t][:, :, 2].max()
    Y, Z = np.meshgrid(np.arange(y0, y1, .002), np.arange(z0, z1, .002)); D = -g(Y, Z)-.002; bowls = []; big = D.max()
    if big < .004: return False
    sx = -1. if view == 'rear' else 1.; dep = min(o.get('ld', .030), big*1.6+.004); base = min(.012, dep*.55); pick = lambda y, z: np.linalg.norm(v[t].mean(1)[:, 1:3]-[y, z], axis=1).argmin()
    if big > .013:   # the largest circles that fit, side by side
        q = D.copy(); n = o.get('bulbs', 3)
        while len(bowls) < n:
            i = np.unravel_index((q-.0004*np.abs(np.arange(q.shape[1])-q.shape[1]/2)[None]*(len(bowls) == 0)*.02).argmax(), q.shape); r = min(q[i]*.94, .036)
            if r < max(.012, big*.62 if bowls else 0): break
            bowls.append((Y[i], Z[i], r)); q = np.minimum(q, np.hypot(Y-Y[i], Z-Z[i])-r-.004)
    parts = []; rest = t
    for y, z, r in bowls:
        c = lambda x, y=y, z=z: np.hypot(x[:, 1]-y, x[:, 2]-z); v, rest, l, ins, new = split(v, rest, L0(rest), c, r); b = rest[ins]; rest = rest[~ins]
        for a in np.arange(12)*math.pi/12: v, b, l, _, _ = split(v, b, L0(b), lambda x, a=a, y=y, z=z: (x[:, 1]-y)*math.cos(a)+(x[:, 2]-z)*math.sin(a), 0.)
        for k in (.92, .80, .66, .50, .32): v, b, l, _, _ = split(v, b, L0(b), c, r*k)
        parts.append((b, (y, z, r)))
    pit = o.get('rib', .0056); ax = 1 if o.get('ribs', 'v') == 'v' else 2; lo, hi = (y0, y1) if ax == 1 else (z0, z1); k0 = math.floor(lo/pit*2); 
    for k in range(k0, math.ceil(hi/pit*2)+1):
        if lo < k*pit/2 < hi: v, rest, l, _, _ = split(v, rest, L0(rest), lambda x: x[:, ax], k*pit/2)
    def lay(t, h, mat):
        u, iv = np.unique(t, return_inverse=True); w = v[u]; n = w[:, 3:6].copy(); n[:, 2] = 0; n = -n*.55; n[:, 0] -= sx*.45; n /= np.linalg.norm(n, axis=1, keepdims=True); out.append((w[:, :3]+n*h(w)[:, None], iv.reshape(-1, 3), mat, None)); return n
    if len(rest): lay(rest, lambda w: base+.0022*(np.round(w[:, ax]/pit*2) % 2), kind)
    for b, (y, z, r) in parts:
        if len(b) == 0: continue
        k = lambda w: np.clip(np.hypot(w[:, 1]-y, w[:, 2]-z)/r, 0, 1); lay(b, lambda w: base+.0011+(dep-base)*(1-k(w)**2), kind)
        ed = boundary(b, v[:, :3]); m_ = v[ed].mean(1); ed = ed[np.hypot(m_[:, 1]-y, m_[:, 2]-z) > r*.97]; u, iv = np.unique(ed, return_inverse=True); iv = iv.reshape(-1, 2); w = v[u]; n = w[:, 3:6].copy(); n[:, 2] = 0; n = -n*.55; n[:, 0] -= sx*.45; n /= np.linalg.norm(n, axis=1, keepdims=True); c0 = np.array([0, y, z]); rd = w[:, :3]-c0; rd[:, 0] = 0; rd /= np.linalg.norm(rd, axis=1, keepdims=True)+1e-9; m = len(u); ring = [w[:, :3]+n*(base+.002)+rd*.0006, w[:, :3]+n*(base-.0032), w[:, :3]+n*(base-.0032)-rd*.0014, w[:, :3]+n*(base+.004)-rd*.0022]
        out.append((np.concatenate(ring), np.concatenate([np.concatenate([np.stack([iv[:, 0]+j*m, iv[:, 1]+j*m, iv[:, 1]+j*m+m], 1), np.stack([iv[:, 0]+j*m, iv[:, 1]+j*m+m, iv[:, 0]+j*m+m], 1)]) for j in range(3)]), dict(tail='tailrim', brake='tailrim', amber='ambrim', rev='chrome')[kind], None))
        i = pick(y, z); w = v[t[i]].mean(0); n = w[3:6]*[1, 1, 0]*-.55; n[0] -= sx*.45; n /= np.linalg.norm(n); at = w[:3]; at = at+[0, y-at[1], z-at[2]]; rb = min(.0095, r*.36); m = 14; a = np.arange(m)/m*2*math.pi; e1 = np.array([-n[1], n[0], 0.]); e2 = np.array([0, 0, 1.]); R = []
        for rr, h in ((rb*.62, dep*.98), (rb*.72, dep*.98-rb*.9), (rb, dep*.98-rb*1.6), (rb*.88, dep*.98-rb*2.2), (rb*.5, dep*.98-rb*2.55), (rb*.01, dep*.98-rb*2.65)): R.append(at+n*max(h, .0025)+rr*(np.cos(a)[:, None]*e1+np.sin(a)[:, None]*e2))
        q = np.arange(m); tt = np.concatenate([np.concatenate([np.stack([j*m+q, j*m+(q+1) % m, (j+1)*m+(q+1) % m], 1), np.stack([j*m+q, (j+1)*m+(q+1) % m, (j+1)*m+q], 1)]) for j in range(len(R)-1)]); P = np.concatenate(R); e = P[tt]; cr = np.cross(e[:, 1]-e[:, 0], e[:, 2]-e[:, 0]); s_ = (cr*(e.mean(1)-at-n*dep*.6)).sum(); out.append((P, tt if s_ > 0 else tt[:, ::-1], 'bulblo', None))
    v2, t2, l, ins, new = split(V, T, L0(T), f, -.0016); q, F, _ = compact(v2, t2[ins]); p = q[:, :3]; E = boundary(F, p); n = q[:, 3:6]*[1, 1, 0]*-.55; n[:, 0] -= sx*.45; n /= np.linalg.norm(n, axis=1, keepdims=True); m = len(p); a, e = E[:, 0], E[:, 1]
    out.append((np.concatenate([p-q[:, 3:6]*.001, p+n*(base+.003)]), np.concatenate([np.stack([a, e, e+m], 1), np.stack([a, e+m, a+m], 1)]), 'housing' if kind == 'rev' else kind, None)); return True

class Shell(Body):
    """Body interface of carlib on top of a cage surface"""
    def __init__(s, c, level=3):
        super().__init__(c); s.P, s.N, s.T, s.inf = surf.shell(c['cage'], level); V = np.concatenate([s.P, s.P*[1, -1, 1]]); s.F2 = np.concatenate([s.T, s.T[:, ::-1]+len(s.P)]); s.N2 = np.concatenate([s.N, s.N*[1, -1, 1]]); s.V2 = V
        s.bvh = BVHTree.FromPolygons(V.tolist(), s.F2.tolist()); s.xF, s.xR = float(s.P[:, 0].max()), float(s.P[:, 0].min())
    def nq(s, p):
        """nearest surface point and interpolated normal"""
        P, N = np.empty((len(p), 3)), np.empty((len(p), 3))
        for i, x in enumerate(p.tolist()):
            co, _, k, _ = s.bvh.find_nearest(x); f = s.F2[k]; a, b, c = s.V2[f]; v0, v1, v2 = b-a, c-a, np.array(co)-a; d00, d01, d11, d20, d21 = v0@v0, v0@v1, v1@v1, v2@v0, v2@v1; D = d00*d11-d01*d01+1e-20; v = (d11*d20-d01*d21)/D; w = (d00*d21-d01*d20)/D; v = min(max(v, 0.), 1.); w = min(max(w, 0.), 1.-v); n = (1-v-w)*s.N2[f[0]]+v*s.N2[f[1]]+w*s.N2[f[2]]; P[i] = co; N[i] = n/(np.linalg.norm(n)+1e-12)
        return P, N
    def f(s, p):
        q = np.asarray(p, float); sh = q.shape[:-1]; q = q.reshape(-1, 3); P, N = s.nq(q); return ((q-P)*N).sum(1).reshape(sh)
    def body(s, p, press=True, parts=False): return s.f(p)
    def drape(s, view, a, b, f=None):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); a, b = a.ravel(), b.ravel(); o = []
        d = {'front': (-1, 0, 0), 'rear': (1, 0, 0), 'side': (0, -1, 0), 'top': (0, 0, -1)}[view]
        for u, v in zip(a.tolist(), b.tolist()):
            O = {'front': (4, u, v), 'rear': (-4, u, v), 'side': (u, 3, v), 'top': (u, v, 3)}[view]; h = s.bvh.ray_cast(O, d)[0]
            if h is None or (view == 'rear' and h[0] > -.8) or (view == 'front' and h[0] < .8): h = s.bvh.find_nearest({'front': (s.xF-.1, u, v), 'rear': (s.xR+.1, u, v), 'side': (u, .8, v), 'top': (u, v, .8)}[view])[0]
            o.append(tuple(h))
        return np.array(o)
    def normals(s, P): return s.nq(np.asarray(P, float).reshape(-1, 3))[1]
    def Yside(s, x, z): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return s.drape('side', x.ravel(), z.ravel())[:, 1].reshape(x.shape)

def _ov(name, view, k):
    def g(s, a, b):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); return s.drape(view, np.abs(a).ravel() if view != 'top' else a.ravel(), b.ravel() if view != 'top' else np.abs(b).ravel())[:, k].reshape(a.shape)
    setattr(Shell, name, g)
_ov('Xfront', 'front', 0); _ov('Xrear', 'rear', 0); _ov('Ztop', 'top', 2)

def build(c, level=3, fine=True):
    B = Shell(c, level); K = c['panels']; V = np.concatenate([B.P, B.N, np.zeros((len(B.P), 2))], 1); T = B.T; L = np.zeros(len(T), int); rng = np.random.default_rng(7)
    inserts = []; gap = K.get('gap', .0040); r0 = K.get('r', .0025); band = []
    wells = []
    for i, axx in enumerate(B.ax):
        R = (B.R, B.Rr)[i]; ra = K['arch'][i]
        def well(V, axx=axx, R=R, ra=ra):
            x, z = V[:, 0]-axx, V[:, 2]-R; d = np.where(z > 0, np.hypot(x, z)-ra, np.maximum(np.abs(x)-ra-.012*np.clip(-z/.1, 0, 1), -1)); d = np.where(V[:, 1] < .5, .5, d); return d
        wells.append(well)
    def cut(f, lev, lab, r=None, w=None):
        nonlocal V, T, L
        V, T, L, ins, new = split(V, T, L, f, lev, L == 0)
        if r: V[new, 6] = r; V[new, 7] = w or 0
        L[ins & (L == 0)] = lab; return ins
    FL = lambda bb: float(np.clip(min(bb[1]-bb[0], bb[3]-bb[2])/8, .0045, .019))*(1 if fine else 1.4)
    for _ in range(1):
        kf = lambda A: np.zeros(len(A)); E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); a_ = np.degrees(np.arccos(np.clip((V[E[:, 0], 3:6]*V[E[:, 1], 3:6]).sum(1), -1, 1))); hot = np.zeros(len(V), bool); hot[E[a_ > (7 if fine else 12)].ravel()] = True
        V, T, L = refine(V, T, L, lambda A, H=hot: np.where(H[:len(A)] if len(A) == len(H) else False, 0., 9.), .008, -1., 1) if False else bend(V, T, L, K.get('bend', 8) if fine else 13)
    prs = []
    for q in K.get('press', []):   # stamped steps: (view, shape, amount, width[, opts]); + is outwards.  Only the cuts are made here, the step itself is applied to the finished mesh
        view, shape, amt, w = q[:4]; o = q[4] if len(q) > 4 else {}; g2 = None if view == 'z' else shp(shape); g3 = (lambda p, z=shape: p[:, 2]-z) if view == 'z' else (lambda p, g2=g2, view=view: g2(*ab(view, p)))
        def ok(p, o=o, view=view): r = (p[:, 0] > o.get('x0', -9)) & (p[:, 0] < o.get('x1', 9)) & (p[:, 2] > o.get('z0', -9)) & (p[:, 2] < o.get('z1', 9)); return r & {'front': p[:, 0] > 1.3, 'rear': p[:, 0] < -1.4, 'side': p[:, 1] > .45, 'top': p[:, 2] > .55, 'z': np.ones(len(p), bool)}[view]
        def hh(p, g3=g3, w=w, amt=amt, o=o, ok=ok):
            t = surf.ramp5(-g3(p)/w, 0, 1)*amt
            for a, b, ax in o.get('ramp', []): t = t*surf.ramp5(p[:, ax], min(a, b), max(a, b)) if b > a else t*(1-surf.ramp5(p[:, ax], b, a))
            return np.where(ok(p), t, 0)
        prs.append(hh); V, T, L = refine(V, T, L, lambda A: np.where(ok(A), g3(A)+w/2, 9.), max(w*.8, .009), w/2, 3)
        for lv in (0, -w*.25, -w*.5, -w*.75, -w): V, T, L, *_ = split(V, T, L, lambda A: np.where(ok(A), g3(A), .5), lv)
    HB = Shell(c, level+2 if fine else level+1) if level < 4 else B
    def settle(V):
        """every vertex goes onto the finest uncut surface and takes its normal, then the stamped steps are added"""
        V = V.copy(); P, N = HB.nq(V[:, :3]); far = np.linalg.norm(P-V[:, :3], axis=1) > .004; P[far] = V[far, :3]; N[far] = V[far, 3:6]; z = V[:, 1] == 0; N[z, 1] = 0; P[z, 1] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True); e = 2e-4
        for hh in prs: H = hh(P); G = np.stack([(hh(P+np.eye(3)[k]*e)-hh(P-np.eye(3)[k]*e))/(2*e) for k in range(3)], 1); G[z, 1] = 0; G -= (G*N).sum(1, keepdims=True)*N; P = P+N*H[:, None]; N = N-G; N /= np.linalg.norm(N, axis=1, keepdims=True)
        V[:, :3] = P; V[:, 3:6] = N; return V
    def sane(V, T):
        """a normal that disagrees with all the faces around it (ends of creases) would show as a chip"""
        t = V[T, :3]; f_ = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); G = np.zeros((len(V), 3)); [np.add.at(G, T[:, k], f_) for k in range(3)]; G[V[:, 1] == 0, 1] = 0; l_ = np.linalg.norm(G, axis=1); G /= l_[:, None]+1e-20
        a_ = np.linalg.norm(f_, axis=1); w_ = np.ones(len(V)); big = a_ > 2e-6; [np.minimum.at(w_, T[big, k], ((f_[big]/a_[big, None])*G[T[big, k]]).sum(1)) for k in range(3)]; d_ = (G*V[:, 3:6]).sum(1); k = (l_ > 1e-12) & ((d_ < .62) | (w_ > .985) & (d_ < .94)); V[k, 3:6] = G[k]; print('SANE', int(k.sum())); return V
    skin0 = (sane(settle(V), T), T.copy())
    q, t, _ = compact(*skin0); B.P, B.N, B.T = q[:, :3], q[:, 3:6], t; B.V2 = np.concatenate([B.P, B.P*[1, -1, 1]]); B.N2 = np.concatenate([B.N, B.N*[1, -1, 1]]); B.F2 = np.concatenate([t, t[:, ::-1]+len(q)]); B.bvh = BVHTree.FromPolygons(B.V2.tolist(), B.F2.tolist())
    B.cabin = inner_.Cabin(B, c); gf = []
    # openings first: number them 1..n ; the skin keeps everything outside by r
    ops = []; lab = 1
    for i, w in enumerate(wells): cut(w, .006, lab, .006, .016); ops.append((lab, 'well', w, None, None, {})); lab += 1
    for q in K['open']:
        kind, view, shape, o = q[0], q[1], q[2], (q[3] if len(q) > 3 else {}); f = field(view, shape, False, o); r = o.get('r', .0025); V, T, L = refine(V, T, L, f, FL(bbox(shape)), r+.001); cut(f, r, lab, r, o.get('w', .012)); gf += [f] if kind == 'glass' else []; ops.append((lab, kind, f, view, shape, o)); lab += 1
    for q in K['lines']:
        view, shape, o = q[0], q[1], (q[2] if len(q) > 2 else {}); f = field(view, shape, not o.get('loop'), o); V, T, L = refine(V, T, L, f, FL((0, .12, 0, .12)) if not o.get('loop') else .009, .002); V, T, L, *_ = split(V, T, L, field(view, shape, not o.get('loop'), o, True), 0., (L == 0) & (np.abs(f(V))[T].min(1) < .012)); g = o.get('gap', gap); r = o.get('r', r0); cut(f, g/2+r, 1000, r, o.get('w', .012))
    V = sane(settle(V), T)
    # panels = connected parts of what is left
    paint = T[L == 0]; import bpy, bmesh
    paint = zipped(paint, V[:, :3])
    lab_ = np.arange(len(V)); u = np.unique(paint)
    while True:
        m = np.minimum(np.minimum(lab_[paint[:, 0]], lab_[paint[:, 1]]), lab_[paint[:, 2]]); q = lab_.copy(); [np.minimum.at(q, paint[:, k], m) for k in range(3)]; q = q[q]
        if (q == lab_).all(): break
        lab_ = q
    comp = lab_[paint[:, 0]]; out = []; ids, cnt = np.unique(comp, return_counts=True); info = []
    A2 = np.linalg.norm(np.cross(V[paint[:, 1], :3]-V[paint[:, 0], :3], V[paint[:, 2], :3]-V[paint[:, 0], :3]), axis=1)/2
    for k in ids:
        m = comp == k; t = paint[m]
        if A2[m].sum() < 2e-4: continue
        v = V.copy() if False else V; ce = v[t][:, :, :3].mean((0, 1)); mt = 'paint'
        for nm, fn in K.get('mat', []):
            if fn(ce): mt = nm
        P, N, F = rolled(v, t); d = rng.normal(0, 1, 3)*K.get('mis', .00035); P = P+d*[1, .5 if P[:, 1].min() > .05 else 0, 1]
        if fine or True: out.append((P, F, mt, N))
        info.append((round(float(A2[m].sum()), 3), np.round(ce, 2).tolist(), mt, len(F)))
    B.info = info
    # dark floor of the gaps, a little below the flanges
    g = T[L == 1000]
    if len(g): v, t, _ = compact(V, g); out.append((v[:, :3]-v[:, 3:6]*.0095, t, 'gap', v[:, 3:6]))
    lamps = []
    for lb, kind, f, view, shape, o in ops:
        t0 = T[L == lb]
        if len(t0) == 0: print('empty opening', kind, view, shape[:2] if shape else ''); continue
        fr = 1. if V[t0][:, :, 0].mean() > 0 else -1.
        def inner(lev, lev2=None, off=0, mat=None, roll=None, hi=False, seg=3):
            """piece of the opening's own skin with f<lev (and f>lev2), sunk by off"""
            v, t, l, ins, new = split(V, t0, np.zeros(len(t0), int), f, lev); t = t[ins]
            if lev2 is not None: v, t, l, ins, new = split(v, t, np.zeros(len(t), int), f, lev2); t = t[~ins]
            if len(t) == 0: return None
            v = v.copy(); v[:, 6:] = 0; v[:, :3] -= v[:, 3:6]*off
            if roll: P, N, F = rolled(v, t, roll, o.get('rim', .006), seg)
            else: q, F, _ = compact(v, t); P, N = q[:, :3], q[:, 3:6]
            out.append((P, F, mat, N, hi)); return P, N, F
        def sink(vec, depth, wall, floor, lev=0., z0=-9):
            v, t, l, ins, new = split(V, t0, np.zeros(len(t0), int), f, lev); q, F, _ = compact(v, t[ins]); 
            if len(F) == 0: return
            p = q[:, :3]; d = (np.array(vec, float) if len(np.shape(vec)) == 1 else vec)*depth; E = boundary(F, p); E = E[p[E].mean(1)[:, 2] > z0]; b = p+d; n = len(p); a, e = E[:, 0], E[:, 1]
            if floor: out.append((b, F, floor, None))
            out.append((np.concatenate([p-q[:, 3:6]*.002, b]), np.concatenate([np.stack([a, e, e+n], 1), np.stack([a, e+n, a+n], 1)]), wall, None))
        if kind == 'bowl': sink((-fr, 0, 0), .05, 'trim', 'gap', 0.); continue
        if kind == 'well':
            v, t, l, ins, new = split(V, t0, np.zeros(len(t0), int), f, 0.); q, F, _ = compact(v, t[ins]); p = q[:, :3]; E = boundary(F, p); E = E[p[E].mean(1)[:, 2] > B.zb+.05]; ax_ = B.ax[0] if fr > 0 else B.ax[1]; r_ = B.R if fr > 0 else B.Rr; g_ = np.abs(p[E[:, 0]]-p[E[:, 1]]); E = E[~((p[E].mean(1)[:, 2] < r_-.02) & (g_[:, 2] < .6*np.maximum(g_[:, 0], g_[:, 1])))]; d = p-[ax_, 0, r_]; d[:, 1] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True)+1e-9; k = np.clip((p[:, 2]-.22)/.12, 0, 1)[:, None]; n = len(p); ring = [p-q[:, 3:6]*.002, p-[0, .014, 0], p+d*k*K.get('wellup', .075)-[0, .034, 0], p+d*k*(K.get('wellup', .075)+.004)-[0, .30, 0]]; a_, e_ = E[:, 0], E[:, 1]
            out.append((np.concatenate(ring), np.concatenate([np.concatenate([np.stack([a_+i*n, e_+i*n, e_+i*n+n], 1), np.stack([a_+i*n, e_+i*n+n, a_+i*n+n], 1)]) for i in range(3)]), 'under', None)); out.append((ring[3], F, 'under', None))
        elif kind == 'glass':
            s = o.get('seal', .011); inner(-.0012, -s-.002, -.0012, 'rubber', .0022, seg=1) if not o.get('trimw') else (inner(-.0012, -o['trimw'], .0012, 'chrome', .0016), inner(-o['trimw'], -s-.002, -.0012, 'rubber', .0014, seg=1)); fw = o.get('frit', 0)
            inner(-s, None, .0035, 'glass'); 
            if fw: inner(-s, -s-fw, .0043, 'frit')
            for a, b, w in o.get('bar', []):
                h = lambda v, a=a, b=b: np.abs(v[:, 0]-a-b*(v[:, 2]-.95))
                v, t, l, ins, new = split(V, t0, np.zeros(len(t0), int), f, -.002); t = t[ins]; v, t, l = refine(v, t, np.zeros(len(t), int), lambda v: h(v)-w, .012, .002); v, t, l, ins, new = split(v, t, np.zeros(len(t), int), h, w); t = t[ins]; v = v.copy(); v[:, 6:] = 0; v[:, :3] += v[:, 3:6]*.0005; P, N, F = rolled(v, t, .002, .008); out.append((P, F, 'trim', N))
        elif kind in LENS:
            inner(-.0022, None, .0006, 'lens', .0018); dep = o.get('d', .06); sink(o.get('vec', (-fr, 0, -.08)), dep, o.get('wall', 'housing'), o.get('floor', 'housing'), -.003); inner(-.0024, -.011, .013 if 'plate' in o else .004, 'gap')
            if 'plate' in o:   # gloss black mask with rolled holes around every reflector
                v, t, l, ins, new = split(V, t0, np.zeros(len(t0), int), f, -.004); t = t[ins]
                for y, z, r in o['plate']:
                    h = field(view, ('c', y, z, r), False, dict(x0=1.2)); v, t, l = refine(v, t, np.zeros(len(t), int), h, .009, .003); v, t, l, ins, new = split(v, t, np.zeros(len(t), int), h, .003); v[new, 6] = .003; v[new, 7] = .02; t = t[~ins]
                v, t, l = refine(v, t, np.zeros(len(t), int), lambda v: f(v)+.011, .012, .0035)   # even ramp down from the rim
                v = v.copy(); dd = o.get('pd', .024); g_ = np.clip(-f(v)/.02, 0, 1); v[:, 0] += fr*-1*(-dd*(.35+.65*g_)) if False else -(dd*(.30+.70*g_*g_*(3-2*g_))); nm = v[:, 3:6]; m_ = np.cross(v[t[:, 1], :3]-v[t[:, 0], :3], v[t[:, 2], :3]-v[t[:, 0], :3]).sum(0); m_ *= np.sign(m_@nm[np.unique(t)].sum(0)) or 1; nm[:] = .3*nm+.7*m_/np.linalg.norm(m_); nm /= np.linalg.norm(nm, axis=1, keepdims=True); P, N, F = rolled(v, t, .001, .002); out.append((P, F, o.get('mask', 'mask'), N))   # calm shading: the plate is flat, not bent like the fender around it
                if o.get('fritw'): inner(-.0035, -o['fritw'], .0028, 'frit')
            pts = V[t0][:, :, :3].reshape(-1, 3); lamps.append(dict(kind=kind, lo=pts.min(0), hi=pts.max(0), mean=pts.mean(0), o=o, shape=shape, view=view, d=dep, fr=-fr))
        elif kind in ('tail', 'amber', 'rev', 'brake') and view in ('front', 'rear') and lampcell(V[t0], f, shape, view, kind, o, out): inner(-.0012, None, o.get('off', .0005), CLEAR[kind], .0025)
        elif kind in ('tail', 'amber', 'rev', 'brake'): inner(-.0014, None, o.get('off', .0005), kind, .0025); sink((-fr, 0, 0) if view != 'side' else (0, -1, 0), .02, 'trim', 'gap', -.001)
        elif kind in ('trim', 'chrome', 'carbon', 'black', 'paint2'): inner(-.0012, None, o.get('off', .0005), 'trim' if kind == 'black' else kind, .002)
        elif kind in ('grille', 'vent', 'pocket'):
            q = V[t0].reshape(-1, 8)[:, 3:6].mean(0); q /= np.linalg.norm(q); dep = o.get('d', .09 if kind == 'grille' else .03); vec = np.array([-fr, 0, 0.]) if view in ('front', 'rear') else (-q if view == 'side' else np.array([0, 0, -1.])); vec = np.array(o.get('vec', vec), float)
            sink(vec, o.get('dw', dep), o.get('wall', 'paint'), None if kind != 'pocket' else o.get('floor', 'trim')); sink(vec, dep+.03, 'under', 'under', .002)
            pat = o.get('pat', 'hex' if kind == 'grille' else (None if view == 'rear' and o.get('floor') == 'gap' else 'h'))
            if pat: pattern(B, view, shape, pat, o.get('cell', .021), o.get('wire', .0036), o.get('pd', .05), o.get('th', .006), o.get('mat', 'grille'), out, tilt=o.get('tilt', 0 if kind == 'grille' else .6))
            if o.get('ic'): pattern(B, view, shape, 'h', .017, .0085, dep+.012, .012, 'cooler', out); pattern(B, view, shape, 'v', .010, .0016, dep+.015, .004, 'cooler', out)
    inner_.seal(B, c, *skin0, split, gf, out)
    # underside
    e = boundary(B.T, B.P); e = e[(B.P[e][:, :, 2].max(1) < .45) & (np.abs(np.abs(B.P[e][:, :, 0].mean(1))-B.ax[0]) > .42)]
    if len(e): p = B.P; n = len(p); q = p.copy(); q[:, 1] *= 0; q[:, 2] = np.minimum(q[:, 2], .30); out.append((np.concatenate([p, q]), np.concatenate([np.stack([e[:, 0], e[:, 1]+n, e[:, 1]], 1), np.stack([e[:, 0], e[:, 0]+n, e[:, 1]+n], 1)]), 'under', None))
    return B, out, lamps
