"""Car bodies as implicit surfaces: curves give the volume, 'press' tools stamp panels into it, 'feat' tools cut lamps, glass and openings."""
import numpy as np, math
from kernel import *

def shp(S):
    """2D shape spec -> sdf(a, b).  ('c',a,b,r) ('e',a,b,ra,rb[,n]) ('r',a,b,halfa,halfb,rad) ('s',pts..) ('l',w,pts..) (radius,pts..) (pts..)"""
    k = S[0]
    if k == 'c': return lambda a, b: np.hypot(a-S[1], b-S[2])-S[3]
    if k == 'e':
        n = S[5] if len(S) > 5 else 2.0
        return lambda a, b: (((np.abs(a-S[1])/S[3])**n+(np.abs(b-S[2])/S[4])**n+1e-12)**(1/n)-1)*min(S[3], S[4])
    if k == 'r':
        def e(a, b):
            x, y = np.abs(a-S[1])-S[3]+S[5], np.abs(b-S[2])-S[4]+S[5]
            return np.hypot(np.maximum(x, 0), np.maximum(y, 0))+np.minimum(np.maximum(x, y), 0)-S[5]
        return e
    if k == 's': P = spline(S[1:]); return lambda a, b: poly(P, a, b)
    if k == 'l': return lambda a, b: polyline(S[2:], a, b)-S[1]
    if k == 'x':  # minus: ('x', A, B)
        A, C = shp(S[1]), shp(S[2]); return lambda a, b: np.maximum(A(a, b), -C(a, b))
    r, P = (.012, S) if isinstance(S[0], (tuple, list)) else (S[0], S[1:])
    return lambda a, b: poly(P, a, b, r)
def bbox(S):
    k = S[0]
    if k == 'c': return S[1]-S[3], S[1]+S[3], S[2]-S[3], S[2]+S[3]
    if k in ('e', 'r'): return S[1]-S[3], S[1]+S[3], S[2]-S[4], S[2]+S[4]
    if k == 'x': return bbox(S[1])
    P = np.array(S[1:] if k == 's' else S[2:] if k == 'l' else S if isinstance(S[0], (tuple, list)) else S[1:], float); m = S[1] if k == 'l' else .012
    return P[:, 0].min()-m, P[:, 0].max()+m, P[:, 1].min()-m, P[:, 1].max()+m
def ab(view, p):
    x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
    return (x, z) if view == 'side' else (x, y) if view == 'top' else (y, z)

class Body:
    def __init__(s, c):
        s.c = c
        s.xF, s.xR = c['WB']/2+c['FO'], -(c['WB']/2+c['RO'])
        s.ax = (c['WB']/2, -c['WB']/2)
        s.R = c.get('R', .326); s.Rr = c.get('Rr', s.R)
        sm = c.get('sm', .05)
        s.top, s.sh, s.hw = curve(c['top'], sm), curve(c['sh'], c.get('ssm', sm)), curve(c['hw'], .08)
        s.roof, s.cab = curve(c['roof'], c.get('rsm', .07)), curve(c['cab'], .1)
        s.nose, s.tail = curve(c['nose'], c.get('nsm', .022), -1, 2.5), curve(c['tail'], c.get('tsm', c.get('nsm', .022)), -1, 2.5)
        s.zb = c.get('zb', .12)
        s.rock = curve(c['rock'], .06) if 'rock' in c else (lambda x: s.zb)
        s.char = [(curve(l['z'], l.get('sm', .06)), l) for l in c.get('char', [])]
        s.crest = [(curve(l['h'], .08), curve(l['y'], .08), l['w']) for l in c.get('crest', [])]
        s.press = []; s.lipk = 1.
        for t in c.get('press', []):
            view, amt, w, S = t[:4]; o = t[4] if len(t) > 4 else {}
            s.press.append((view, amt, w, shp(S), o, bbox(S)))
        s.rg = curve([(s.xR, c.get('r_g', .13)), (c['ws'][1]-.55, c.get('r_g', .13)), (c['ws'][1]-.02, c.get('r_gf', .065)), (s.xF, c.get('r_gf', .065))], .05)
    def Xfront(s, y, z):
        c = s.c; u = np.abs(y)/.9
        return s.xF-c['cf']*u**c.get('pf', 2.6)-s.nose(z)
    def Xrear(s, y, z):
        c = s.c; u = np.abs(y)/.9
        return s.xR+c['cr']*u**c.get('pr', 3.0)+s.tail(z)
    def Ztop(s, x, y):
        c = s.c; ay = np.abs(y); u = np.clip(ay/s.hw(x), 0, 1.2)
        t, h = s.top(x), s.sh(x)
        z = t+(h-t)*u**c.get('ptop', 2.4)
        for h_, yc, w in s.crest: z = z+h_(x)*np.exp(-((ay-yc(x))/w)**2)
        for b in c.get('bulge', []):   # x0,x1,y0,y1,height,soft
            x0, x1, y0, y1, a, w = b
            z = z+a*sstep(x0-w, x0+w, x)*(1-sstep(x1-w, x1+w, x))*(1-sstep(y1-w*.5, y1+w*.5, ay))*(sstep(y0-w*.5, y0+w*.5, ay) if y0 > 0 else 1)
        return z
    def Yside(s, x, z):
        c = s.c; zw = c.get('zw', .52)
        w = s.hw(x)
        w = w-c.get('tuh', .10)*np.maximum(0, (z-zw)/.4)**2-c.get('tul', .07)*np.maximum(0, (zw-z)/.4)**2.2
        for zc, l in s.char:           # crease along a z line, faded in x
            q = z-zc(x); q = np.where(q > 0, (np.sqrt(q*q+9e-6)-.003)/l.get('up', .05), (np.sqrt(q*q+9e-6)-.003)/l.get('dn', .16)); fx = l.get('fade', .15)
            w = w+l['a']*sstep(l['x'][0]-fx, l['x'][0]+fx, x)*(1-sstep(l['x'][1]-fx, l['x'][1]+fx, x))*np.exp(-q**l.get('p', 1.4))
        for i, axx in enumerate(s.ax):
            fl, fw = c.get('flare', [(.03, .16), (.04, .18)])[i][:2]
            R = s.R if i == 0 else s.Rr; d = np.hypot(x-axx, z-R-.01); r0 = R+.045
            w = w+fl*(1-sstep(r0, r0+fw, d))*sstep(.0, .30, z)
            lp = c.get('lipa', .007)*s.lipk; ra = R+c.get('arch', .038)
            w = w+lp*(1-sstep(ra+.012, ra+.030, d))
        return w
    def inview(s, view, q, p):
        return {'front': p[..., 0] > s.xF-q.get('dx', .7), 'rear': p[..., 0] < s.xR+q.get('dx', .6), 'side': np.abs(p[..., 1]) > .5, 'top': p[..., 2] > q.get('z0', .45)}[view]
    def disp(s, p):
        """stamped panels; + is outwards"""
        o = np.zeros(p.shape[:-1])
        for view, amt, w, g, q, bb in s.press:
            a, b = ab(view, p)
            m = (a > bb[0]) & (a < bb[1]) & (b > bb[2]) & (b < bb[3]) & s.inview(view, q, p)
            if not m.any(): continue
            t = np.clip(-g(a[m], b[m])/w, 0, 1); t = t*t*(3-2*t); x = p[..., 0][m]
            if view == 'front': t = t*sstep(s.xF-q.get('dx', .7), s.xF-q.get('dx', .7)+.12, x)
            elif view == 'rear': t = t*(1-sstep(s.xR+q.get('dx', .6)-.12, s.xR+q.get('dx', .6), x))
            if 'ramp' in q: x0, x1 = q['ramp']; t = t*np.clip((x-x0)/(x1-x0), 0, 1)
            o[m] += t*amt
        return o
    def body(s, p, press=True, parts=False):
        x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
        c = s.c
        e = .01
        zt = s.Ztop(x, y); zx = (s.Ztop(x+e, y)-zt)/e; zy = (s.Ztop(x, y+e)-zt)/e
        ft = (z-zt)/np.sqrt(1+zx**2+np.minimum(zy**2, 1))
        ys = s.Yside(x, z); yz_ = (s.Yside(x, z+e)-ys)/e; yx = (s.Yside(x+e, z)-ys)/e
        fs = (y-ys)/np.sqrt(1+yz_**2+yx**2)
        xf = s.Xfront(y, z); fz = (s.Xfront(y, z+e)-xf)/e; fy = (s.Xfront(y+e, z)-xf)/e
        ff = (x-xf)/np.sqrt(1+fz**2+fy**2)
        xr = s.Xrear(y, z); rz = (s.Xrear(y, z+e)-xr)/e; ry = (s.Xrear(y+e, z)-xr)/e
        fr = (xr-x)/np.sqrt(1+rz**2+ry**2)
        if parts: return ft, fs, ff, fr
        r = c.get('r_ts', .11); r = r if np.isscalar(r) else np.interp(x, [q[0] for q in r], [q[1] for q in r])
        f = smax(ft, fs, r)
        f = smax(f, ff, c.get('r_f', .11))
        f = smax(f, fr, c.get('r_r', .08))
        for (x0, y0, z0), (x1, y1, z1), r, k, bl in c.get('pods', []):   # lamp tubes on the wings: capsule with a raked flat face
            q = np.stack([x, y, z], -1); d = caps(q, (x0+.0, y0, z0), (x1, y1, z1), r); f = smin(f, smax(d, (x-x0-k*(z0-z))/math.sqrt(1+k*k), .035), bl)
        if press and s.press: f = f-s.disp(p)
        return smax(f, s.rock(x)-z, .05)
    def gh(s, p):
        x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
        c = s.c
        x1 = s.xp(x, y)
        g = s.roof(x1); gx = s.roof(x1, 1)
        f1 = (z-(g-c.get('crown', .09)*y*y))/np.sqrt(1+gx*gx)
        f2 = -s.margin(p)
        r = np.maximum(smax(f1, f2, s.rg(x)), np.maximum(s.sh(x)-.22-z, np.maximum(x-c['ws'][0]-.22, max(s.xR+.10, c['rw'][1]-.40)-x)))
        for x0, x1_, y1, a, w in c.get('rbulge', []): r = r-a*sstep(x0-w, x0, x)*(1-sstep(x1_, x1_+w, x))*(1-sstep(y1-w, y1, y))*sstep(1., 1.1, z)
        return r
    def xp(s, x, y):
        k = np.where(x > s.c.get('xmid', -.3), s.c.get('kw', .28), -s.c.get('kr', .18))
        w = np.clip(np.abs(x-s.c.get('xmid', -.3))/.4, 0, 1); w = w*w*(3-2*w)
        return x+k*w*y*y
    def margin(s, p):
        x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
        t = s.c.get('tum', .38); z = np.maximum(z, s.sh(x)-.01)
        return (s.cab(x)-t*(z-.9)-.10*np.maximum(z-.95, 0)**2*4-y)/math.sqrt(1+t*t)
    def f(s, p):
        if s.c.get('open'): return s.body(p)
        return smin(s.body(p), s.gh(p), s.c.get('r_bg', .05))
    def drape(s, view, a, b, f=None):
        """skin position under (a,b) seen from a view -> points (n,3)"""
        f = f or s.f; a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); a, b = a.ravel(), b.ravel()
        t = np.full(len(a), {'front': s.xF+.08, 'rear': -s.xR+.08, 'side': 1.15, 'top': s.c['H']+.08}[view])
        P = lambda t: {'front': (t, a, b), 'rear': (-t, a, b), 'side': (a, t, b), 'top': (a, b, t)}[view]
        for i in range(70):
            d = f(np.stack(P(t), -1)); t = t-np.clip(d*.75, -.03, .08)
            if np.abs(d).max() < 1e-4: break
        return np.stack(P(t), -1)
AX = {'front': np.array([1., 0, 0]), 'rear': np.array([-1., 0, 0]), 'side': np.array([0, 1., 0]), 'top': np.array([0, 0, 1.])}

def feature_fn(B, view, shape, o={}):
    c = B.c; g2 = shp(shape)
    def g(p):
        x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
        a, b = ab(view, p); d = g2(a, b)
        if 'x0' in o: d = np.maximum(d, o['x0']+o.get('xk', 0)*(z-.6)-x)
        if 'x1' in o: d = np.maximum(d, x-o['x1']-o.get('xk', 0)*(z-.6))
        if 'belt' in o: d = np.maximum(d, np.maximum(B.gh(p)-B.body(p)+o['belt']*.2, B.sh(x)+o['belt']-z))
        if 'z0' in o: d = np.maximum(d, o['z0']-z)
        if 'z1' in o: d = np.maximum(d, z-o['z1'])
        if view == 'front': q = (B.xF-c.get('fguard', .62))-x if 'x0' not in o else np.full_like(x, -1.)
        elif view == 'rear': q = x-(B.xR+c.get('rguard', .45)) if 'x1' not in o else np.full_like(x, -1.)
        elif view == 'side': q = o.get('y0', .5)-y
        else: q = o.get('zg', .52)-z
        return np.maximum(d, q)
    return g

def recess(V, T, d, depth, label_wall, label_floor, out, zmin=-9):
    """Push patch along d (vector or per-vertex array) by depth, add side walls. appends (V,T,label)."""
    Vp, Tp, _ = compact(V, T)
    F = Vp+np.array(d, float)*depth
    if label_floor: out.append((F, Tp, label_floor))
    E = boundary(Tp, Vp); E = E[Vp[E].mean(1)[:, 2] > zmin]; n = len(Vp); a, b = E[:, 0], E[:, 1]
    out.append((np.concatenate([Vp, F]), np.concatenate([np.stack([a, b, b+n], 1), np.stack([a, b+n, a+n], 1)]), label_wall))
    return F, Tp

def bevel(V, T, n, k=.9):
    """turn boundary normals outwards: every panel edge reads as a rolled edge"""
    E = boundary(T, V)
    if len(E) == 0: return n
    d = V[E[:, 1]]-V[E[:, 0]]; 
    o = np.cross(d, n[E[:, 0]]); acc = np.zeros_like(n)
    np.add.at(acc, E[:, 0], o); np.add.at(acc, E[:, 1], o)
    l = np.linalg.norm(acc, axis=1, keepdims=True); m = n+k*np.where(l > 1e-6, acc/(l+1e-12), 0)
    return m/np.linalg.norm(m, axis=1, keepdims=True)

def segs(pat, bb, cell):
    """2D struts of a grille pattern"""
    a0, a1, b0, b1 = bb; S = []
    if pat == 'hex':
        r = cell/1.732; dx, dy = cell, r*1.5
        for j in range(int((b1-b0)/dy)+3):
            for i in range(int((a1-a0)/dx)+3):
                x, y = a0+(i-1+.5*(j % 2))*dx, b0+(j-1)*dy
                v = [(x+r*math.sin(k*math.pi/3), y+r*math.cos(k*math.pi/3)) for k in range(4)]
                S += [(v[0], v[1]), (v[1], v[2]), (v[2], v[3])]
    elif pat == 'dia':
        k = .55
        for i in range(-int((b1-b0)/cell/k)-2, int((a1-a0)/cell)+int((b1-b0)/cell/k)+3):
            for s in (1, -1):
                p = [(a0+i*cell+s*(b-b0)/k, b) for b in np.arange(b0, b1+cell*k, cell*k)]
                S += [(u, v) for u, v in zip(p, p[1:]) if max(u[0], v[0]) > a0-.01 and min(u[0], v[0]) < a1+.01]
    if pat in ('h', 'egg'):
        for b in np.arange(b0+cell*.5, b1, cell):
            p = np.linspace(a0, a1, max(2, int((a1-a0)/.03))); S += [((u, b), (v, b)) for u, v in zip(p, p[1:])]
    if pat in ('v', 'egg'):
        for a in np.arange(a0+cell*.5, a1, cell):
            p = np.linspace(b0, b1, max(2, int((b1-b0)/.03))); S += [((a, u), (a, v)) for u, v in zip(p, p[1:])]
    return np.array(S)

class Sheet:
    """bilinear map of the skin under a view-space window, for cheap draping"""
    def __init__(s, B, view, bb, f=None, st=.012):
        s.view = view; m = .03; s.a = np.arange(bb[0]-m, bb[1]+m+st, st); s.b = np.arange(bb[2]-m, bb[3]+m+st, st); s.st = st
        A, Bq = np.meshgrid(s.a, s.b, indexing='ij'); P = B.drape(view, A, Bq, f); s.k = {'front': 0, 'rear': 0, 'side': 1, 'top': 2}[view]
        s.g = P[:, s.k].reshape(A.shape)
    def __call__(s, a, b, d=0):
        i = np.clip((a-s.a[0])/s.st, 0, len(s.a)-1.001); j = np.clip((b-s.b[0])/s.st, 0, len(s.b)-1.001); i0, j0 = i.astype(int), j.astype(int); u, v = i-i0, j-j0
        q = s.g[i0, j0]*(1-u)*(1-v)+s.g[i0+1, j0]*u*(1-v)+s.g[i0, j0+1]*(1-u)*v+s.g[i0+1, j0+1]*u*v
        q = q-np.sign(AX[s.view].sum())*d
        return np.stack({0: (q, a, b), 1: (a, q, b), 2: (a, b, q)}[s.k], -1)

def pattern(B, view, shape, pat, cell, wire, dep, thick, label, out, f=None, tilt=0.0):
    """real grille: struts with depth, cut to the opening and draped at depth behind the skin"""
    bb = bbox(shape); bb = (max(bb[0], 0) if view in ('front', 'rear') else bb[0], bb[1], max(bb[2], 0) if view == 'top' else bb[2], bb[3])
    S = segs(pat, bb, cell)
    if len(S) == 0: return
    a, b = S[:, 0], S[:, 1]; d = b-a; d = d/np.linalg.norm(d, axis=1, keepdims=True); n = np.stack([-d[:, 1], d[:, 0]], 1)*wire/2; m = len(a)
    q = [np.column_stack([e, np.full(m, dd)]) for dd in (0, thick) for e in (a+n, b+n, b-n, a-n)]
    if tilt:   # louvre: back edge drops
        for i in (4, 5, 6, 7): q[i][:, 1 if pat == 'h' else 0] += tilt*thick
    V = np.concatenate(q); i = np.arange(m); T = []
    for f4 in ((0, 1, 2, 3), (1, 0, 4, 5), (3, 2, 6, 7)):
        k = [i+j*m for j in f4]; T += [np.stack([k[0], k[2], k[1]], 1), np.stack([k[0], k[3], k[2]], 1)]
    T = np.concatenate(T); g2 = shp(shape)
    V, T, _, ins = clip(V, T, np.zeros(len(T), int), lambda p: g2(p[:, 0], p[:, 1])-.001); T = T[ins]
    if len(T) == 0: return
    if view != 'side':
        ax = 1 if view == 'top' else 0
        V, T, _, ins = clip(V, T, np.zeros(len(T), int), lambda p: -p[:, ax]); T = T[ins]
    if len(T) == 0: return
    V, T, _ = compact(V, T); P = Sheet(B, view, bb, f)(V[:, 0], V[:, 1], dep+V[:, 2])
    nr = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]])
    if (nr@AX[view]).sum() < 0: T = T[:, ::-1]
    out.append((P, T, label, None, True))

def raise_(B, view, V2, T2, h0, h1, label, out, f=None, hi=True):
    """extrude a flat 2D mesh on the skin (badges, mouldings, lettering)"""
    V2 = np.asarray(V2, float); T2 = np.asarray(T2, int)
    e1, e2 = V2[T2[:, 1]]-V2[T2[:, 0]], V2[T2[:, 2]]-V2[T2[:, 0]]; A = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]
    want = {'front': 1, 'rear': -1, 'side': -1, 'top': 1}[view]; T2 = np.where((A*want < 0)[:, None], T2[:, ::-1], T2)
    P = B.drape(view, V2[:, 0], V2[:, 1], f); N = normals(f or B.f, P, 4e-3)
    n = len(P); top, bot = P+N*h1, P+N*h0; E = boundary(T2, None, False); a, b = E[:, 0], E[:, 1]
    out.append((top, T2, label, bevel(top, T2, N, .5), hi)); out.append((np.concatenate([top, bot]), np.concatenate([np.stack([a, a+n, b+n], 1), np.stack([a, b+n, b], 1)]), label, None, hi))

def strip2(P, w, step=.025):
    """2D ribbon mesh along a polyline"""
    P = np.array(P, float); d = np.hypot(*np.diff(P, axis=0).T); L = np.concatenate([[0], np.cumsum(d)]); t = np.unique(np.round(np.concatenate([np.linspace(0, L[-1], max(2, int(L[-1]/step))), L]), 5))
    Q = np.stack([np.interp(t, L, P[:, i]) for i in (0, 1)], 1); D = np.gradient(Q, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True)+1e-12; n = np.stack([-D[:, 1], D[:, 0]], 1)*w/2
    k = len(Q); i = np.arange(k-1)
    return np.concatenate([Q+n, Q-n]), np.concatenate([np.stack([i, i+k, i+1], 1), np.stack([i+1, i+k, i+1+k], 1)])
def disc2(a, b, r, n=32, r0=0., ry=None):
    t = np.arange(n)/n*2*np.pi; ry = ry or r; o = np.stack([a+r*np.cos(t), b+ry*np.sin(t)], 1); i = np.arange(n); j = (i+1) % n
    if r0 <= 0: return np.concatenate([o, [[a, b]]]), np.stack([i, j, np.full(n, n)], 1)
    q = np.stack([a+r0*np.cos(t), b+r0*ry/r*np.sin(t)], 1); return np.concatenate([o, q]), np.concatenate([np.stack([i, j, j+n], 1), np.stack([i, j+n, i+n], 1)])

LENS = ('head', 'fog', 'corner')
def build_body(c, h=.013, decimate=None, fine=True):
    B = Body(c)
    f = B.f
    lo = (B.xR-.10, -2.0*h, B.zb-.03); hi = (B.xF+.10, max(p[1] for p in c['hw'])+.20, c['H']+.07)
    V, T = nets(f, lo, hi, h)
    # ---- regions ----
    ws0, ws1 = c['ws']          # windscreen base / top x (centreline)
    rw0, rw1 = c['rw']          # rear glass top / base x
    pil = c.get('pil', .032)
    def r_ws(p):
        x1 = B.xp(p[..., 0], p[..., 1])
        return np.maximum(smax(smax(x1-ws0, ws1-x1, .03), pil-B.margin(p), .05), B.sh(p[..., 0])-.03-p[..., 2])
    def r_rw(p):
        x1 = B.xp(p[..., 0], p[..., 1])
        return np.maximum(smax(smax(x1-rw0, rw1-x1, .05), c.get('pilr', .07)-B.margin(p), .09), B.sh(p[..., 0])-.03-p[..., 2])
    rail = c.get('rail', .07)
    def r_side(p):
        x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
        x1 = B.xp(x, y); belt = B.sh(x)+c.get('belt', .035)
        lid = (B.roof(x1)-c.get('crown', .09)*y*y-z)/np.sqrt(1+B.roof(x1, 1)**2)     # distance under the roof / screen surface
        g = smax(belt-z, rail-lid, .025)
        xb, kb = c['sg']
        g = smax(g, (xb+kb*(z-.95)-x)/math.sqrt(1+kb*kb), c.get('sgr', .05))
        if 'sg1' in c: xc, kc = c['sg1']; g = smax(g, (x-xc-kc*(z-.95))/math.sqrt(1+kc*kc), .02)
        return np.maximum(g, .45-y)
    feats = []
    def add(name, g, ring=0, ringl='gap', o={}, src=None): feats.append((name, g, ring, ringl, o, src))
    for i, axx in enumerate(B.ax):
        R = B.R if i == 0 else B.Rr; ra = R+c.get('arch', .038)
        def w(p, axx=axx, R=R, ra=ra, i=i):
            d = np.hypot(p[..., 0]-axx, p[..., 2]-R-.012)-ra
            if 'skirtz' in c and i == 1: d = np.maximum(d, p[..., 2]-c['skirtz'])
            return np.maximum(d, np.maximum(.52-np.abs(p[..., 1]), p[..., 2]-B.sh(p[..., 0])+.03))
        add('well', w)
    if not c.get('open'):
        add('glass', r_ws, c.get('wring', .018), 'trim')
        if not c.get('norw'): add('glass', r_rw, c.get('rring', .018), 'trim')
        for i in c.get('bpil', []):  # b pillar as gloss strips across the side glass
            add('trim', lambda p, i=i: np.maximum(np.abs(p[..., 0]-i[0]-i[1]*(p[..., 2]-.95))-i[2], r_side(p)))
        add('glass', r_side, c.get('sring', .014), c.get('sringl', 'trim'))
    rank = {'head': 0, 'corner': 0, 'amber': 0, 'rev': 0, 'tail': .1, 'brake': 0, 'plate': 0, 'fog': 0, 'pocket': .5, 'chrome': 1, 'grille': 2, 'vent': 2}
    ringw = {'head': .005, 'corner': .004, 'tail': .005, 'amber': .003, 'rev': .003, 'brake': .003, 'fog': .004}
    F = [(q[0], q[1], q[2], q[3] if len(q) > 3 else {}) for q in c['feat']]
    for kind, view, shape, o in sorted(F, key=lambda q: q[3].get('pr', rank.get(q[0], 3))):
        add(kind, feature_fn(B, view, shape, o), o.get('ring', ringw.get(kind, 0)), o.get('ringl', 'gap'), o, (view, shape))
    for q in c.get('lines', []): add('line', feature_fn(B, q[0], q[1], q[2] if len(q) > 2 else {}))
    for a, b, z0, z1 in c.get('xlines', []):   # full-section shut lines  x = a + b*z, valid z-range
        feats.append(('line', lambda p, a=a, b=b: p[..., 0]-a-b*(p[..., 2]-.5), 0, '', {}, (float(z0), float(z1))))
    add('under', lambda p: p[..., 2]-(B.rock(p[..., 0])+.012))
    # crease lines: edges of the stamps and character lines become mesh edges
    creases = []
    for view, amt, w, g, q, bb in B.press:
        if w > .035 or abs(amt) < .002: continue
        gg = lambda p, g=g, view=view, q=q: np.where(B.inview(view, q, p), g(*ab(view, p)), 1.)
        k = max(1, int(round(w/.007))); creases.append((gg, [-w*j/k for j in range(k+1)]))
    for zc, l in B.char:
        creases.append((lambda p, zc=zc, l=l: np.where((np.abs(p[..., 1]) > .5) & (p[..., 0] > l['x'][0]-.1) & (p[..., 0] < l['x'][1]+.1), p[..., 2]-zc(p[..., 0]), 1.), [-.0045, 0., .0045]))
    for i, axx in enumerate(B.ax):
        R = B.R if i == 0 else B.Rr; creases.append((lambda p, axx=axx, R=R: np.where(np.abs(p[..., 1]) > .5, np.hypot(p[..., 0]-axx, p[..., 2]-R-.01)-R-c.get('arch', .038), 1.), [.012, .018, .024, .030]))
    # rows of vertices along the tight body radii keep their highlights straight
    rt = c.get('r_ts', .11); rt = rt if np.isscalar(rt) else min(q[1] for q in rt)
    def fil(p, k):
        ft, fs, ff, fr = B.body(p, False, True); a = np.maximum(ft, fs); return {'t': ft-fs, 'f': a-ff, 'r': np.maximum(a, ff)-fr}[k]
    if fine:
        for k, r in (('t', rt), ('f', c.get('r_f', .11)), ('r', c.get('r_r', .08))):
            if r < .07: creases.append((lambda p, k=k: fil(p, k), [-.55*r, 0., .55*r]))
    if decimate:
        d = np.full(len(V), 9.)
        for g in [q[1] for q in feats]+[q[0] for q in creases]: d = np.minimum(d, np.abs(g(V)))
        d = np.minimum(d, np.abs(V[:, 1])*2)
        # keep triangles where the surface turns quickly: reflections live or die by the normals
        n = normals(f, V); E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); k = np.linalg.norm(n[E[:, 0]]-n[E[:, 1]], axis=1)/(np.linalg.norm(V[E[:, 0]]-V[E[:, 1]], axis=1)+1e-4); K = np.zeros(len(V)); np.maximum.at(K, E[:, 0], k); np.maximum.at(K, E[:, 1], k)
        d = np.minimum(d, np.interp(K, [.8, 5.], [.064, .014])); d = np.where((V[:, 2] < B.zb+.02) | (V[:, 1] < -.004), 9., d)
        V, T = decimate(V, T, d)
        V = project(f, V, 3)
    L = np.zeros(len(T), int); names_l = ['paint']
    def lab(n):
        if n not in names_l: names_l.append(n)
        return names_l.index(n)
    # mirror plane
    V, T, L, ins = clip(V, T, L, lambda p: -p[..., 1]); T, L = T[ins], L[ins]
    V[np.abs(V[:, 1]) < 1e-3, 1] = 0
    regions = []; free = np.ones(len(V), bool)
    def pull(g, levels, reach=.0022):
        nonlocal free
        free = np.concatenate([free, np.zeros(len(V)-len(free), bool)]); u = np.zeros(len(V), bool); u[np.unique(T[L == 0])] = True; fr = free & u; b4 = fr.copy(); snap(V, fr, g, levels, reach, f); free &= ~(b4 & ~fr)
    def cut(g, label=None):
        nonlocal V, T, L
        m = L == 0
        if not m.any(): return
        V2, Ts, Ls, ins = clip(V, T[m], L[m], g, f)
        if label is not None: Ls = np.where(ins, lab(label), Ls)
        V, T, L = V2, np.concatenate([T[~m], Ts]), np.concatenate([L[~m], Ls])
    for g, lv in creases:
        pull(g, lv)
        for o in lv: cut(lambda p, o=o: g(p)-o)
    k = 0; BV = .0028
    for name, g, ring, ringl, o, src in feats:
        if name == 'line':
            w = c.get('gapw', .0021)
            if fine:
                pull(g, (w+BV, w, -w, -w-BV))
                for s in (w+BV, -w-BV): cut(lambda p, s=s: g(p)-s)
            for s in (w, -w): cut(lambda p, s=s: g(p)-s)
            m = L == 0; ce = V[T[m]].mean(1); near = np.abs(g(ce)) < w*1.02
            if src: near &= (ce[:, 2] > src[0]) & (ce[:, 2] < src[1])
            q = L[m]; q[near] = lab('gap'); L[m] = q
            continue
        nm = f'{name}#{k}'; k += 1
        regions.append((nm, g, o, src))
        if fine and name != 'under': pull(g, (0, ring, ring+BV) if ring else (0, BV)); cut(lambda p: g(p)-ring-BV)
        cut(g, nm)
        if ring: cut(lambda p: g(p)-ring, ringl)
    # ---- parts ----
    out = []     # (V,T,label,normals or None[,hi only])
    def patch(l): return T[L == names_l.index(l)] if l in names_l else np.zeros((0, 3), int)
    def surf(t, label, off=0.0, flip=False, bev=0):
        if len(t) == 0: return
        v, tt, _ = compact(V, t); n = normals(f, v); vv = v+n*off
        if bev: n = bevel(v, tt, n, bev)
        out.append((vv, tt[:, ::-1] if flip else tt, label, -n if flip else n))
    surf(patch('paint'), 'paint', bev=.9 if fine else 0); surf(patch('trim'), 'trim', -.001); surf(patch('chrome'), 'chrome', .001, bev=.6)
    tmp = []
    surf(patch('gap'), 'gap', -.0035)
    t = patch('paint'); ce = V[t].mean(1); far = np.minimum(np.hypot(ce[:, 0]-B.ax[0], ce[:, 2]-B.R), np.hypot(ce[:, 0]-B.ax[1], ce[:, 2]-B.Rr)) > B.R+.13; surf(t[far & (ce[:, 2] > .42)], 'inner', -.024, True)
    lamps = []
    for nm, g, o, src in regions:
        t = patch(nm); kind = nm.split('#')[0]
        if len(t) == 0: continue
        fr = -1. if V[t][..., 0].mean() > 0 else 1.
        if kind == 'glass': surf(t, 'glass', -.004)
        elif kind == 'under': surf(t, 'under')
        elif kind == 'well':   # rolled painted lip, then the liner
            F_, T_ = recess(V, t, (0, -1, 0), .016, 'paint', None, tmp, B.zb+.016); recess(F_, T_, (0, -1, 0), .29, 'under', 'under', tmp, B.zb+.016)
        elif kind in ('trim', 'chrome', 'black', 'carbon', 'paint2'): surf(t, 'trim' if kind == 'black' else kind, o.get('off', .001), bev=.5)
        elif kind == 'plate': pass
        elif kind == 'pocket': recess(V, t, -AX[o.get('dir', src[0])], o.get('d', .3), o.get('wall', 'trim'), o.get('floor', 'trim'), tmp)
        elif kind in ('grille', 'vent'):
            n = normals(f, V[t].mean(1)).mean(0); n /= np.linalg.norm(n)
            view, shape = src; dep = o.get('d', .075 if kind == 'grille' else .035)
            d = np.array([fr, 0, 0.]) if kind == 'grille' and view in ('front', 'rear') else -n if view != 'top' else np.array([0, 0, -1.])
            recess(V, t, d, dep, o.get('wall', 'under'), 'under', tmp)
            pat = o.get('pat', 'hex' if kind == 'grille' else 'h' if view == 'side' else 'v'); fine_ = pat in ('hex', 'dia')
            if pat: pattern(B, view, shape, pat, o.get('cell', .021 if fine_ else .032), o.get('wire', .0042 if fine_ else .007), o.get('pd', .016 if kind == 'grille' else .004), o.get('th', .010 if fine_ else .024), o.get('mat', 'grille'), out, f=f, tilt=o.get('tilt', 0 if kind == 'grille' else .6))
            if o.get('ic'): pattern(B, view, shape, 'h', .019, .011, dep*.72, .012, 'cooler', out, f=f); pattern(B, view, shape, 'v', .012, .0022, dep*.72+.004, .004, 'cooler', out, f=f)
        elif kind in ('tail', 'amber', 'rev', 'brake'):
            surf(t, kind, o.get('off', -.003), bev=.6)
            recess(V, t, (fr, 0, 0) if src[0] != 'side' else (0, -1, 0), .012, 'trim', None, tmp)
        elif kind in LENS:
            surf(t, 'lens', -.002, bev=.7)
            dep = o.get('d', .06)
            recess(V, t, (fr, 0, -.10), dep, o.get('wall', 'housing'), o.get('floor', 'housing'), tmp)
            pts = V[t].reshape(-1, 3); lamps.append(dict(kind=kind, lo=pts.min(0), hi=pts.max(0), mean=pts.mean(0), o=o, shape=src[1], view=src[0], d=dep, fr=fr))
    for v, t, l in tmp: out.append((v, t, l, None))
    return B, out, lamps
