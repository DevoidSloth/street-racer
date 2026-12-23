"""Mesh accumulator shared by every generator. Three.js space (x right, y up, z south), metres.
Vertex: P, N, UV (metres), C (srgb tint 0-255), L (surface layer), G (group: 0 solid 1 terrain 2 plaza)"""
import numpy as np
LAY = dict(stucco=0, stucco2=1, tiles=2, rubble=3, ashlar=4, basolato=5, pebble=6, rock=7, soil=8, grass=9, wood=10, slats=11, majolica=12, quay=13, fabric=14, metal=15, glass=16, emit=17, plain=18, dark=19, leaf=20, striped=21, sign=22, bark=23, bark2=24)
def hexc(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)
class Mesh:
    def __init__(s): s.v = []; s.t = []; s.n = 0
    def add(s, P, N, UV, C, L, T, E=0):
        P = np.asarray(P, 'f4').reshape(-1, 3); m = len(P); N = np.broadcast_to(np.asarray(N, 'f4'), (m, 3)); UV = np.asarray(UV, 'f4').reshape(-1, 2); C = np.broadcast_to(np.asarray(hexc(C) if isinstance(C, str) else C, 'f4'), (m, 3)); L = np.broadcast_to(np.asarray(LAY[L] if isinstance(L, str) else L, 'f4'), (m,)); E = np.broadcast_to(np.asarray(E, 'f4'), (m,))
        s.v.append(np.concatenate([P, N, UV, C, L[:, None], E[:, None]], 1)); s.t.append(np.asarray(T, 'i4').reshape(-1, 3)+s.n); s.n += m
    def arrays(s):
        if not s.v: return np.zeros((0, 13), 'f4'), np.zeros((0, 3), 'i4')
        v, t = np.concatenate(s.v), np.concatenate(s.t); a = v[t][:, :, :6]; g = np.cross(a[:, 1, :3]-a[:, 0, :3], a[:, 2, :3]-a[:, 0, :3]); f = (g*a[:, :, 3:].sum(1)).sum(1) < 0; t[f] = t[f][:, ::-1]; return v, t  # winding follows the normals
    def grid(s, P, UV, C, L, N=None, flip=False, closed=False, E=0):
        """P (a,b,3) lattice; triangles face +(da x db) unless flip"""
        P = np.asarray(P, float); a, b = P.shape[:2]
        if N is None:
            du = np.gradient(P, axis=0) if a > 1 else np.zeros_like(P); dv = np.gradient(P, axis=1); N = np.cross(du, dv); N /= np.linalg.norm(N, axis=2, keepdims=True)+1e-12; N = -N if flip else N
        N = np.broadcast_to(N, P.shape); I = np.arange(a*b).reshape(a, b); q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; T = T[:, ::-1] if flip else T
        s.add(P.reshape(-1, 3), N.reshape(-1, 3), np.asarray(UV, float).reshape(-1, 2), np.asarray(C).reshape(-1, 3) if np.ndim(C) == 3 else C, np.ravel(L) if np.ndim(L) == 2 else L, T, np.ravel(E) if np.ndim(E) == 2 else E)
    def quad(s, o, u, v, C, L, seg=0., uv0=(0, 0), E=0, N=None):
        """rectangle from corner o spanned by u, v (normal u x v), subdivided to seg metres"""
        o, u, v = (np.asarray(k, float) for k in (o, u, v)); lu, lv = np.linalg.norm(u), np.linalg.norm(v); a = max(1, int(np.ceil(lu/seg-.2))) if seg else 1; b = max(1, int(np.ceil(lv/seg-.2))) if seg else 1; A = np.linspace(0, 1, a+1); B = np.linspace(0, 1, b+1)
        P = o+A[:, None, None]*u+B[None, :, None]*v; UV = np.stack(np.broadcast_arrays(A[:, None]*lu+uv0[0], B[None]*lv+uv0[1]), -1); n = np.cross(u, v) if N is None else np.asarray(N, float); s.grid(P, UV, C, L, N=n/(np.linalg.norm(n)+1e-12), E=E)
    def box(s, c, ax, h, C, L, seg=0., faces='xXyYzZ', bevel=0., E=0):
        """oriented box: centre c, axes rows ax (3x3 orthonormal, right handed), half sizes h"""
        c = np.asarray(c, float); ax = np.asarray(ax, float); X, Y, Z = ax[0]*h[0], ax[1]*h[1], ax[2]*h[2]
        for f, (o, u, v) in dict(X=(c+X-Y+Z, -2*Z, 2*Y), x=(c-X-Y-Z, 2*Z, 2*Y), Y=(c+Y-X+Z, 2*X, -2*Z), y=(c-Y-X-Z, 2*X, 2*Z), Z=(c+Z-X-Y, 2*X, 2*Y), z=(c-Z+X-Y, -2*X, 2*Y)).items():
            if f in faces: s.quad(o, u, v, C, L, seg, E=E)
    def tube(s, pts, r, C, L, k=6, caps=False, uvs=1., E=0, up=(0, 1, 0)):
        pts = np.asarray(pts, float); n = len(pts); r = np.broadcast_to(r, (n,)); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-12; up = np.asarray(up, float)
        if abs(t[0]@up) > .9: up = np.array([1., .1, .05])
        a = np.cross(up, t); a /= np.linalg.norm(a, axis=1)[:, None]+1e-9; b = np.cross(t, a); an = np.linspace(0, 2*np.pi, k+1); N = a[:, None]*np.cos(an)[None, :, None]+b[:, None]*np.sin(an)[None, :, None]; P = pts[:, None]+N*r[:, None, None]
        L0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]; UV = np.stack(np.broadcast_arrays(an[None]*r.mean(), L0[:, None]), -1)*uvs; s.grid(P, UV, C, L, N=N, flip=True, E=E)
        if caps:
            for e, sg in ((0, -1), (n-1, 1)): m = k+1; T = [[m, i, i+1] if sg > 0 else [m, i+1, i] for i in range(k)]; s.add(np.r_[P[e], pts[e][None]], t[e]*sg, np.zeros((m+1, 2)), C, L, T, E)
    def lathe(s, c, prof, C, L, k=24, ang=(0, 2*np.pi), uvs=None, E=0):
        """profile [(r,y)...] bottom to top around vertical axis at c"""
        p = np.asarray(prof, float); an = np.linspace(ang[0], ang[1], k+1); d = np.gradient(p, axis=0); nr, ny = d[:, 1], -d[:, 0]; l = np.hypot(nr, ny)+1e-9; nr, ny = nr/l, ny/l
        P = np.stack([c[0]+p[:, 0][:, None]*np.cos(an), c[1]+np.repeat(p[:, 1][:, None], k+1, 1), c[2]+p[:, 0][:, None]*np.sin(an)], -1); N = np.stack([nr[:, None]*np.cos(an), np.repeat(ny[:, None], k+1, 1), nr[:, None]*np.sin(an)], -1)
        ln = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; R = p[:, 0].max(); UV = np.stack(np.broadcast_arrays(an[None]*R, ln[:, None]), -1) if uvs is None else np.stack(np.broadcast_arrays(an[None]/(2*np.pi)*uvs[0], ln[:, None]/ln[-1]*uvs[1]), -1); s.grid(P, UV, C, L, N=N, flip=False, E=E)
def frame(a):
    """axes for a plan angle: n (front normal), t (to the right when looking at the front from outside is -t), y"""
    n = np.array([np.cos(a), 0, np.sin(a)]); t = np.array([-n[2], 0, n[0]]); return n, t
