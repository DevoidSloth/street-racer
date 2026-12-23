"""Tiny CAD kernel: implicit surfaces -> surface nets -> analytic trimming."""
import numpy as np

# ---------- curves ----------
def curve(pts, smooth=0.045, lo=-4.0, hi=4.0, n=4001):
    """C2-ish curve through points (PCHIP then gaussian smoothed). Returns f(x), and f(x,d=1) for slope."""
    p = np.array(sorted(pts), float)
    x, y = p[:, 0], p[:, 1]
    h = np.diff(x); d = np.diff(y) / h
    m = np.zeros(len(x))
    if len(x) > 2:
        for i in range(1, len(x) - 1):
            if d[i-1] * d[i] > 0:
                w1, w2 = 2*h[i] + h[i-1], h[i] + 2*h[i-1]
                m[i] = (w1 + w2) / (w1/d[i-1] + w2/d[i])
    m[0], m[-1] = d[0], d[-1]
    t = np.linspace(lo, hi, n)
    i = np.clip(np.searchsorted(x, t) - 1, 0, len(h) - 1)
    s = (t - x[i]) / h[i]
    v = ((1+2*s)*(1-s)**2*y[i] + s*(1-s)**2*h[i]*m[i] + s*s*(3-2*s)*y[i+1] + s*s*(s-1)*h[i]*m[i+1])
    v = np.where(t < x[0], y[0] + m[0]*(t-x[0]), np.where(t > x[-1], y[-1] + m[-1]*(t-x[-1]), v))
    if smooth > 0:
        dt = t[1]-t[0]; k = int(4*smooth/dt)
        g = np.exp(-0.5*(np.arange(-k, k+1)*dt/smooth)**2); g /= g.sum()
        pad = np.concatenate([v[0]+(v[1]-v[0])*np.arange(-k, 0), v, v[-1]+(v[-1]-v[-2])*np.arange(1, k+1)])
        v = np.convolve(pad, g, 'valid')
    dv = np.gradient(v, t)
    def f(q, d=0):
        return np.interp(q, t, dv if d else v)
    return f

def smax(a, b, r):
    h = np.maximum(r - np.abs(a-b), 0) / r
    return np.maximum(a, b) + h*h*h*r/6
def smin(a, b, r): return -smax(-a, -b, r)
def sstep(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1); return t*t*t*(t*(t*6-15)+10)

# ---------- 2D/3D sdf ----------
def poly(P, x, y, r=0.0):
    """Signed distance to polygon with corner rounding r (polygon is shrunk approx, then grown)."""
    P = np.array(P, float)
    if r > 0: P = shrink(P, r)
    d = np.full(np.shape(x), 1e9); s = np.ones(np.shape(x))
    n = len(P)
    for i in range(n):
        a, b = P[i], P[i-1]
        ex, ey = b-a
        wx, wy = x-a[0], y-a[1]
        t = np.clip((wx*ex+wy*ey)/(ex*ex+ey*ey+1e-12), 0, 1)
        d = np.minimum(d, (wx-ex*t)**2+(wy-ey*t)**2)
        c1, c2, c3 = y >= a[1], y < b[1], ex*wy > ey*wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = np.where(flip, -s, s)
    return s*np.sqrt(d) - r

def shrink(P, r):
    A = 0.5*np.sum(P[:, 0]*np.roll(P[:, 1], -1)-np.roll(P[:, 0], -1)*P[:, 1])
    if A < 0: P = P[::-1]
    out = []
    for i in range(len(P)):
        a, b, c = P[i-1], P[i], P[(i+1) % len(P)]
        u = (b-a)/np.linalg.norm(b-a); v = (c-b)/np.linalg.norm(c-b)
        n1, n2 = np.array([-u[1], u[0]]), np.array([-v[1], v[0]])
        k = n1+n2; k /= max(1+np.dot(n1, n2), 0.35)
        out.append(b+k*r)
    return np.array(out)

def rbox(p, c, h, r):
    q = np.abs(p-np.array(c))-(np.array(h)-r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1)+np.minimum(q.max(-1), 0)-r
def ellip(p, c, s):
    q = p-np.array(c); s = np.array(s)
    k0 = np.linalg.norm(q/s, axis=-1); k1 = np.linalg.norm(q/(s*s), axis=-1)+1e-9
    return k0*(k0-1)/k1
def caps(p, a, b, r):
    a, b = np.array(a, float), np.array(b, float)
    t = np.clip(((p-a)@(b-a))/((b-a)@(b-a)), 0, 1)
    return np.linalg.norm(p-a-t[..., None]*(b-a), axis=-1)-r

# ---------- meshing ----------
def grad(f, p, e=2e-3):
    g = np.stack([f(p+np.eye(3)[i]*e)-f(p-np.eye(3)[i]*e) for i in range(3)], -1)/(2*e)
    return g
def normals(f, p, e=2e-3):
    g = grad(f, p, e); return g/(np.linalg.norm(g, axis=1, keepdims=True)+1e-12)
def project(f, p, it=4):
    for _ in range(it):
        g = grad(f, p); d = f(p)
        step = -d[:, None]*g/(np.sum(g*g, 1, keepdims=True)+1e-6)
        l = np.linalg.norm(step, axis=1, keepdims=True)
        p = p+step*np.minimum(1, 0.01/(l+1e-12))
    return p

def nets(f, lo, hi, h, proj=4, band=1.7):
    """Naive surface nets, returns V, Ftri with outward orientation (f>0 outside)."""
    ax = [np.arange(lo[i], hi[i]+h, h) for i in range(3)]
    n = [len(a) for a in ax]
    # narrow band: coarse blocks first, fine samples only where the surface can be
    B = 8; F = np.empty(n, np.float32); nb = [int(np.ceil(k/B)) for k in n]
    cc = [np.array([a_[i*B:(i+1)*B].mean() for i in range(m)]) for a_, m in zip(ax, nb)]
    C = np.stack(np.meshgrid(*cc, indexing='ij'), -1).reshape(-1, 3); fc = f(C)
    F = np.repeat(np.repeat(np.repeat(fc.reshape(nb).astype(np.float32), B, 0), B, 1), B, 2)[:n[0], :n[1], :n[2]].copy()
    near = np.abs(fc) < band*B*h*.5*1.74+.01
    I0 = np.argwhere(near.reshape(nb))*B
    o = np.stack(np.meshgrid(np.arange(B), np.arange(B), np.arange(B), indexing='ij'), -1).reshape(-1, 3)
    for k0 in range(0, len(I0), 400):
        q = (I0[k0:k0+400, None]+o[None]).reshape(-1, 3); q = q[(q < np.array(n)).all(1)]
        F[q[:, 0], q[:, 1], q[:, 2]] = f(np.stack([ax[i][q[:, i]] for i in range(3)], -1))
    S = F < 0
    c = np.zeros([k-1 for k in n], np.int8)
    for a in (0, 1):
        for b in (0, 1):
            for d in (0, 1):
                c += S[a:n[0]-1+a, b:n[1]-1+b, d:n[2]-1+d]
    act = (c > 0) & (c < 8)
    idx = np.full(act.shape, -1, np.int64)
    I = np.argwhere(act); idx[act] = np.arange(len(I))
    acc = np.zeros((len(I), 3)); cnt = np.zeros(len(I))
    cr = [(a, b, d) for a in (0, 1) for b in (0, 1) for d in (0, 1)]
    for p in cr:
        for k in range(3):
            if p[k]: continue
            q = list(p); q[k] = 1
            fa = F[I[:, 0]+p[0], I[:, 1]+p[1], I[:, 2]+p[2]].astype(float)
            fb = F[I[:, 0]+q[0], I[:, 1]+q[1], I[:, 2]+q[2]].astype(float)
            m = (fa < 0) != (fb < 0)
            t = np.where(m, fa/(fa-fb+1e-30), 0)
            v = np.tile(np.array(p, float), (len(I), 1)); v[:, k] = t
            acc[m] += v[m]; cnt[m] += 1
    V = (I+acc/cnt[:, None])*h+np.array([a[0] for a in ax])
    Q = []
    for k in range(3):
        sl0 = [slice(None)]*3; sl1 = [slice(None)]*3
        sl0[k] = slice(0, n[k]-1); sl1[k] = slice(1, n[k])
        A, B = S[tuple(sl0)], S[tuple(sl1)]
        E = np.argwhere(A != B)
        a, b = (k+1) % 3, (k+2) % 3
        ok = (E[:, a] > 0) & (E[:, b] > 0) & (E[:, a] < n[a]-1) & (E[:, b] < n[b]-1)
        E = E[ok]
        ins = A[E[:, 0], E[:, 1], E[:, 2]]
        def g(da, db):
            e = E.copy(); e[:, a] -= da; e[:, b] -= db
            return idx[e[:, 0], e[:, 1], e[:, 2]]
        q = np.stack([g(1, 1), g(0, 1), g(0, 0), g(1, 0)], 1)
        q[~ins] = q[~ins][:, ::-1]
        Q.append(q)
    Q = np.concatenate(Q)
    if proj: V = project(f, V, proj)
    d1 = np.linalg.norm(V[Q[:, 0]]-V[Q[:, 2]], axis=1); d2 = np.linalg.norm(V[Q[:, 1]]-V[Q[:, 3]], axis=1)
    s = d1 <= d2
    T = np.concatenate([Q[s][:, [0, 1, 2]], Q[s][:, [0, 2, 3]], Q[~s][:, [0, 1, 3]], Q[~s][:, [1, 2, 3]]])
    return V, T

EPS = 4.5e-4
def clip(V, T, L, g, proj=None):
    """Split triangles along g(p)=0. L = labels array. Returns V,T,L and per-triangle inside flag."""
    v = g(V); v = np.where(np.abs(v) < 2e-5, 2e-5, v)
    neg = v < 0
    k = neg[T].sum(1)
    full = (k == 0) | (k == 3)
    T0, L0, in0 = T[full], L[full], k[full] == 3
    Tc, Lc, kc = T[~full], L[~full], k[~full]
    if len(Tc) == 0: return V, T0, L0, in0
    lone = np.where(kc[:, None] == 1, neg[Tc], ~neg[Tc]).argmax(1)
    r = np.arange(len(Tc))
    a, b, c = Tc[r, lone], Tc[r, (lone+1) % 3], Tc[r, (lone+2) % 3]
    E = np.concatenate([np.stack([a, b], 1), np.stack([a, c], 1)])
    key = np.sort(E, 1); u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    p, q = V[u[:, 0]], V[u[:, 1]]; vp, vq = v[u[:, 0]], v[u[:, 1]]
    lo, hi = np.zeros(len(u)), np.ones(len(u)); flo = vp.copy(); fhi = vq.copy()
    t = vp/(vp-vq)
    for _ in range(5):
        x = p+(q-p)*t[:, None]; w = g(x)
        s = (w < 0) == (flo < 0)
        lo = np.where(s, t, lo); flo = np.where(s, w, flo); hi = np.where(s, hi, t); fhi = np.where(s, fhi, w)
        t = np.clip(lo+(hi-lo)*np.clip(flo/(flo-fhi+1e-30), .05, .95), 0, 1)
    N = p+(q-p)*t[:, None]
    if proj is not None: N = project(proj, N, 2)
    ids = len(V)+np.arange(len(u)); ids = np.where(np.abs(vp) < EPS, u[:, 0], np.where(np.abs(vq) < EPS, u[:, 1], ids))   # reuse vertices already on the line
    ab = ids[inv[:len(Tc)]]; ac = ids[inv[len(Tc):]]
    V2 = np.concatenate([V, N])
    t1 = np.stack([a, ab, ac], 1); t2 = np.stack([ab, b, c], 1); t3 = np.stack([ab, c, ac], 1)
    li = kc == 1
    To, Lo, io = np.concatenate([t1, t2, t3]), np.concatenate([Lc, Lc, Lc]), np.concatenate([li, ~li, ~li])
    ok = (To[:, 0] != To[:, 1]) & (To[:, 1] != To[:, 2]) & (To[:, 0] != To[:, 2])
    return V2, np.concatenate([T0, To[ok]]), np.concatenate([L0, Lo[ok]]), np.concatenate([in0, io[ok]])

def snap(V, free, g, levels, reach, proj=None):
    """pull free vertices onto the iso-lines g=level so cuts leave clean rows, not slivers. V, free edited in place"""
    lv = np.sort(np.array(levels, float)); i = np.nonzero(free)[0]
    if len(i) == 0: return
    v = g(V[i]); m = (v > lv[0]-reach) & (v < lv[-1]+reach); i, v = i[m], v[m]
    if len(i) == 0: return
    P = V[i]; k = P.shape[1]; y0 = np.abs(P[:, 1]) < 1e-5 if k == 3 else None; tgt = lv[np.abs(v[:, None]-lv[None]).argmin(1)]
    for _ in range(3):
        G = np.stack([g(P+np.eye(k)[j]*5e-4)-g(P-np.eye(k)[j]*5e-4) for j in range(k)], 1)/1e-3; st = -(g(P)-tgt)[:, None]*G/(np.sum(G*G, 1, keepdims=True)+1e-3); l = np.linalg.norm(st, axis=1, keepdims=True); P = P+st*np.minimum(1, .004/(l+1e-9))
        if proj is not None: P = project(proj, P, 1)
        if k == 3: P[y0, 1] = 0
    ok = (np.abs(g(P)-tgt) < 4e-4) & (np.linalg.norm(P-V[i], axis=1) < reach+(lv[-1]-lv[0])*.6+.002); V[i[ok]] = P[ok]; free[i[ok]] = False

def compact(V, T):
    u, i = np.unique(T, return_inverse=True)
    return V[u], i.reshape(-1, 3), u

def boundary(T, V=None, skip_y0=True):
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    k = np.sort(E, 1); u, inv, c = np.unique(k, axis=0, return_inverse=True, return_counts=True)
    B = E[c[inv.ravel()] == 1]
    if skip_y0: B = B[~((np.abs(V[B[:, 0], 1]) < 1e-4) & (np.abs(V[B[:, 1], 1]) < 1e-4))]
    return B

def spline(P, n=6):
    """closed Catmull-Rom through points -> polygon"""
    P = np.array(P, float); out = []; k = len(P)
    for i in range(k):
        a, b, c, d = P[i-1], P[i], P[(i+1) % k], P[(i+2) % k]
        for t in np.arange(n)/n: out.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(out)
def polyline(P, x, y):
    """distance to open polyline"""
    P = np.array(P, float); d = np.full(np.shape(x), 1e9)
    for a, b in zip(P[:-1], P[1:]):
        e = b-a; t = np.clip(((x-a[0])*e[0]+(y-a[1])*e[1])/(e@e+1e-12), 0, 1); d = np.minimum(d, (x-a[0]-e[0]*t)**2+(y-a[1]-e[1]*t)**2)
    return np.sqrt(d)
