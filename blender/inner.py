"""Inner side of a cage body: sealed bulkheads and trim faces, plus the queries cabin.py builds against.
All coordinates are body space BEFORE the suspension drop (x forward, y left, z up, metres)."""
import numpy as np, math
from kernel import boundary, compact

class Cabin:
    """c = B.cabin
    xf, xb        : firewall and rear bulkhead planes ; zf : floor ; xs : foot of the rear screen
    y_in(x, z)    : inner face of door / side / pillar (positive y) ; y_out(x, z) : outer skin
    roof_in(x, y) : inner face of roof, screens' surrounding metal ; roof_out(x, y)
    belt(x)       : height of the bottom edge of the side glass ; cowl(y) : height just under the screen base
    ws, rw, dlo   : visible glass openings as closed 3D polylines on the outer skin (ws, rw full width, dlo left side)
    glass_in(name, inset) : same outline moved inside the glass by 6 mm and shrunk inwards by inset"""
    T = .012   # pressed inner panel; cabin.py lays its trim 14-30 mm inside the skin
    def __init__(s, B, c):
        s.B, s.c = B, c; q = c.get('cabin', {}); s.xf = q.get('xf', c['ws'][0]-.03); s.xb = q.get('xb', -.96); s.zf = q.get('zf', B.zb+.075); s.zp = q.get('shelf', .925); s.xs = c['rw'][1]
        o = {'ws': None, 'rw': None, 'dlo': None}
        for k in c['panels']['open']:
            if k[0] != 'glass': continue
            P = np.array([p for p in k[2] if not np.isscalar(p) and not isinstance(p, str)], float); n = 'dlo' if k[1] == 'side' else ('ws' if P[:, 0].mean() > (c['ws'][1]+c['rw'][0])*.5 else 'rw'); o[n] = B.drape(k[1], P[:, 0], P[:, 1])
        s.ws, s.rw, s.dlo = o['ws'], o['rw'], o['dlo']
        d = s.dlo; m = d[:, 2] < d[:, 2].min()+.045; lo = d[m][np.argsort(d[m][:, 0])]; s._b = lo
    def y_out(s, x, z): return s.B.Yside(x, z)
    def y_in(s, x, z): return s.B.Yside(x, z)-s.T
    def roof_out(s, x, y): return s.B.Ztop(x, y)
    def roof_in(s, x, y): return s.B.Ztop(x, y)-s.T
    def belt(s, x): return np.interp(x, s._b[:, 0], s._b[:, 2])
    def cowl(s, y): y = np.asarray(y, float); return s.B.Ztop(np.full_like(y, s.xf), y)-.016
    def glass_in(s, name, inset=.0):
        P = getattr(s, name); N = s.B.normals(P); c = P.mean(0); d = c-P; d -= (d*N).sum(1, keepdims=True)*N; return P-N*.006+d/np.linalg.norm(d, axis=1, keepdims=True)*inset

def two(V, T): return np.concatenate([V, V]), np.concatenate([T, T[:, ::-1]+len(V)])
def grid(n, m): i, j = [q.ravel() for q in np.meshgrid(np.arange(n-1), np.arange(m-1), indexing='ij')]; return np.concatenate([np.stack([i*m+j, (i+1)*m+j, (i+1)*m+j+1], 1), np.stack([i*m+j, (i+1)*m+j+1, i*m+j+1], 1)])
def seal(B, c, V, T, split, fields, out):
    """V,T: skin with pos+normal columns.  fields: glass openings (f<0 inside)"""
    C = B.cabin; fl = lambda k, lo, hi: (lambda A: np.maximum(lo-A[:, k], A[:, k]-hi))
    v, t = V.copy(), T; lx, lz = c.get('cab_in', {}).get('lamp', (0, 0))   # cab-over: lining and firewall stay behind the head lamps
    # inner faces of roof, pillars, doors and quarter panels, cut to the glass
    for f, lev, keep in [(fl(0, C.xb-.02, C.xf+.01), 0, 1), (lambda A: .60-A[:, 2], 0, 1)]+([(lambda A: np.minimum(A[:, 0]-lx, lz-A[:, 2]), 0, 1)] if lx else [])+[(f, -.013, 0) for f in fields]:
        v, t, _, ins, new = split(v, t, np.zeros(len(t), int), f, lev); t = t[ins] if keep else t[~ins]
    # pillars and headliner run on past the bulkhead above the parcel shelf
    v2, t2 = V.copy(), T
    for f, lev, keep in [(fl(0, C.xs-.03, C.xb-.02), 0, 1), (lambda A: C.zp-A[:, 2], 0, 1)]+[(f, -.013, 0) for f in fields]:
        v2, t2, _, ins, new = split(v2, t2, np.zeros(len(t2), int), f, lev); t2 = t2[ins] if keep else t2[~ins]
    for a, b, lab in ((v, t, 'inner'), (v2, t2, 'inner')):
        q, F, _ = compact(a, b)
        if not len(F): continue
        p, n = q[:, :3], q[:, 3:6]; P = p-n*C.T; P[p[:, 1] == 0, 1] = 0; E = boundary(F, p); E = E[~((p[E[:, 0], 1] < 1e-4) & (p[E[:, 1], 1] < 1e-4))]; k = len(p)
        out.append((P, F[:, ::-1], lab, -n)); R = np.concatenate([p-n*.0045, P]); W = np.concatenate([np.stack([E[:, 0], E[:, 1], E[:, 1]+k], 1), np.stack([E[:, 0], E[:, 1]+k, E[:, 0]+k], 1)]); R, W = two(R, W); out.append((R, W, 'trim', None))
    def sheet(pts, n, m, lab): v, t = two(np.array(pts), grid(n, m)); out.append((v, t, lab, None))
    # firewall with a toe board, closed against the skin and the floor
    ys = np.linspace(0, 1, 13); zs = np.linspace(0, 1, 12); pts = []
    for a in ys:
        for b in zs:
            y = a*.74; top = float(C.cowl(y)); z = C.zf+(top-C.zf)*b; x = C.xf-(C.xf-lx)*min(1, max(0, (lz+.06-z)/.06)) if lx else C.xf; w = float(B.Yside(x, max(z, .24)))-.012; y = a*w; pts.append((x, y, min(z, float(B.Ztop(x, min(y, w-.02)))-.012)))
    sheet(pts, 13, 12, 'inner')
    # engine bay floor and inner wings so that no opening shows daylight
    x_, z_ = c.get('bay', (B.xF-.16, .215)); sheet([(x, a*.52, .215+.10*(x > 2.0)+(z_-.215)*max(0, (x-x_+.45)/.45)) for x in np.linspace(C.xf, x_, 8) for a in np.linspace(0, 1, 4)], 8, 4, 'under'); _x = np.linspace(C.xf, B.xF-.42, 8); _h = np.minimum(B.drape('top', _x, np.full(8, .555))[:, 2]-.045, .70); sheet([(x, .555, .2+(h-.2)*t) for x, h in zip(_x, _h) for t in np.linspace(0, 1, 4)], 8, 4, 'under')
