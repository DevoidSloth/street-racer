"""Small triangle-mesh toolkit (numpy). Mesh: v (n,3), f (m,3), at: dict of per-vertex arrays carried through every operation."""
import numpy as np
class Mesh:
    def __init__(s, v, f, at=None): s.v = np.asarray(v, float); s.f = np.asarray(f, int).reshape(-1, 3); s.at = {k: np.asarray(a, float) for k, a in (at or {}).items()}
    def copy(s): return Mesh(s.v.copy(), s.f.copy(), {k: a.copy() for k, a in s.at.items()})
    def compact(s):
        u, i = np.unique(s.f, return_inverse=True); s.v = s.v[u]; s.f = i.reshape(-1, 3); s.at = {k: a[u] for k, a in s.at.items()}; return s
    def keep(s, m): s.f = s.f[m]; return s.compact()
    def fn(s): a, b, c = s.v[s.f.T]; return np.cross(b-a, c-a)
    def normals(s, it=0):
        n = np.zeros_like(s.v); q = s.fn(); [np.add.at(n, s.f[:, k], q) for k in range(3)]; return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    def edges(s): e = np.sort(np.concatenate([s.f[:, [0, 1]], s.f[:, [1, 2]], s.f[:, [2, 0]]]), 1); return np.unique(e, axis=0, return_counts=True)
    def smooth(s, it=1, k=.5, mask=None, taubin=False, hold=None):
        e, c = s.edges(); n = len(s.v); bd = np.unique(e[c == 1]) ; deg = np.bincount(e.ravel(), minlength=n)[:, None]; kk = np.full((n, 1), k); 
        if hold is not None: kk[hold] = 0
        if mask is not None: kk = kk*mask[:, None]
        be = e[c == 1]; bdeg = np.bincount(be.ravel(), minlength=n)[:, None]; isb = bdeg[:, 0] > 0
        def lap(v): a = np.zeros_like(v); np.add.at(a, e[:, 0], v[e[:, 1]]); np.add.at(a, e[:, 1], v[e[:, 0]]); a = a/np.maximum(deg, 1); b = np.zeros_like(v); np.add.at(b, be[:, 0], v[be[:, 1]]); np.add.at(b, be[:, 1], v[be[:, 0]]); a[isb] = (b/np.maximum(bdeg, 1))[isb]; return a-v
        for _ in range(it):
            s.v = s.v+lap(s.v)*kk
            if taubin: s.v = s.v-lap(s.v)*kk*1.04
        return s
    def sub(s, times=1):
        for _ in range(times):
            e = np.sort(np.stack([s.f[:, [0, 1]], s.f[:, [1, 2]], s.f[:, [2, 0]]], 1).reshape(-1, 2), 1); u, i = np.unique(e, axis=0, return_inverse=True); i = i.reshape(-1, 3)+len(s.v)
            a, b, c = s.f.T; x, y, z = i.T; s.v = np.concatenate([s.v, s.v[u].mean(1)]); s.at = {k: np.concatenate([t, t[u].mean(1)]) for k, t in s.at.items()}; s.f = np.concatenate([np.stack(q, 1) for q in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))])
        return s
    def clip(s, d):
        """keep where d <= 0, cutting triangles along d = 0 so edges come out clean"""
        d = np.asarray(d, float).copy(); d[np.abs(d) < 1e-6] = -1e-6; pos = d > 0; k = pos[s.f].sum(1); keep = [s.f[k == 0]]; mixed = s.f[(k == 1) | (k == 2)]
        if len(mixed):
            e = np.sort(np.stack([mixed[:, [0, 1]], mixed[:, [1, 2]], mixed[:, [2, 0]]], 1).reshape(-1, 2), 1); u, i = np.unique(e, axis=0, return_inverse=True); i = i.reshape(-1, 3); cr = pos[u[:, 0]] != pos[u[:, 1]]; id = np.full(len(u), -1); id[cr] = np.arange(cr.sum())+len(s.v); uu = u[cr]; t = (d[uu[:, 0]]/(d[uu[:, 0]]-d[uu[:, 1]]))[:, None]
            L = lambda a: a[uu[:, 0]]*(1-t)+a[uu[:, 1]]*t; nv = L(s.v); s.at = {k2: np.concatenate([a, L(a) if a.ndim > 1 else L(a[:, None])[:, 0]]) for k2, a in s.at.items()}; s.v = np.concatenate([s.v, nv]); m = id[i]; P = pos[mixed]
            for r in range(3):
                a, b, c = mixed[:, r], mixed[:, (r+1) % 3], mixed[:, (r+2) % 3]; ab, ca = m[:, r], m[:, (r+2) % 3]; o1 = P[:, r] & ~P[:, (r+1) % 3] & ~P[:, (r+2) % 3]; o2 = ~P[:, r] & P[:, (r+1) % 3] & P[:, (r+2) % 3]
                keep += [np.stack([ab, b, c], 1)[o1], np.stack([ab, c, ca], 1)[o1], np.stack([a, ab, ca], 1)[o2]]
        s.f = np.concatenate(keep); return s.compact()
    def comps(s):
        n = len(s.v); lab = np.arange(n); e = s.edges()[0]
        while True:
            m = lab.copy(); np.minimum.at(m, e[:, 0], lab[e[:, 1]]); np.minimum.at(m, e[:, 1], lab[e[:, 0]]); m = m[m]
            if (m == lab).all(): return lab
            lab = m
    def largest(s): l = s.comps(); u, c = np.unique(l, return_counts=True); return s.keep(l[s.f[:, 0]] == u[c.argmax()])
    def loops(s):
        """ordered boundary loops"""
        d = np.concatenate([s.f[:, [0, 1]], s.f[:, [1, 2]], s.f[:, [2, 0]]]); key = d[:, 0]*10**7+d[:, 1]; rk = d[:, 1]*10**7+d[:, 0]; b = d[~np.isin(key, rk)]; nx = {}; [nx.setdefault(a, []).append(c) for a, c in b.tolist()]; out = []
        while nx:
            a = next(iter(nx)); L = [a]
            while True:
                q = nx.get(L[-1])
                if not q: nx.pop(L[-1], None); break
                c = q.pop(); nx.pop(L[-1]) if not q else None
                if c == a: break
                L.append(c)
            if len(L) > 2: out.append(np.array(L))
        return sorted(out, key=lambda l: -len(l))
    def add(s, o):
        n = len(s.v); s.v = np.concatenate([s.v, o.v]); s.f = np.concatenate([s.f, o.f+n]); ks = set(s.at) | set(o.at)
        for k in ks:
            a, b = s.at.get(k), o.at.get(k); sh = (a if a is not None else b).shape[1:]; a = np.zeros((n, *sh)) if a is None else a; b = np.zeros((len(o.v), *sh)) if b is None else b; s.at[k] = np.concatenate([a, b])
        return s
def grid(P, closed=False, at=None, flip=False):
    """P (rows, cols, 3) -> mesh, optionally closed round the columns"""
    P = np.asarray(P, float); r, c = P.shape[:2]; i = np.arange(r*c).reshape(r, c); j = np.roll(i, -1, 1) if closed else i[:, 1:]; i2 = i if closed else i[:, :-1]; a, b, d, e = i2[:-1].ravel(), j[:-1].ravel(), j[1:].ravel(), i2[1:].ravel(); f = np.concatenate([np.stack([a, b, d], 1), np.stack([a, d, e], 1)]); return Mesh(P.reshape(-1, 3), f[:, ::-1] if flip else f, {k: np.asarray(x, float).reshape(r*c, *np.shape(x)[2:]) for k, x in (at or {}).items()})
def merge(ms): o = ms[0].copy(); [o.add(m) for m in ms[1:]]; return o
def sstep(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
