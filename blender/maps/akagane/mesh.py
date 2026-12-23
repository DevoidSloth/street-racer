"""Triangle soup builder for solid world geometry. Attributes: P N UV C(rgb tint, ao) M(layer, rough, moss, glow)"""
import numpy as np
L = dict(litter=0, moss=1, rock=2, wall=3, concrete=4, timber=5, cedar=6, bark=7, plaster=8, tile=9, gravel=10, paving=11, metal=12, red=13, thatch=14, paper=15, field=16, panel=17, cobble=18, namako=19, bark2=20, floor=21, sign=30, mirror=31)
def nrm(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
class B:
    def __init__(s): s.p = []; s.n = []; s.u = []; s.c = []; s.m = []; s.i = []; s.k = 0
    def add(s, P, N, UV, I, tint=(255, 255, 255), ao=255, layer=4, rough=200, moss=0, glow=0):
        P = np.asarray(P, np.float32).reshape(-1, 3); n = len(P); C = np.empty((n, 4), np.uint8); C[:, :3] = np.clip(tint, 0, 255); C[:, 3] = np.clip(ao, 0, 255); M = np.empty((n, 4), np.uint8); M[:, 0] = layer; M[:, 1] = np.clip(rough, 0, 255); M[:, 2] = np.clip(moss, 0, 255); M[:, 3] = np.clip(glow, 0, 255)
        s.p.append(P); s.n.append(np.asarray(N, np.float32).reshape(-1, 3)); s.u.append(np.asarray(UV, np.float32).reshape(-1, 2)); s.c.append(C); s.m.append(M); s.i.append(np.asarray(I, np.int64).reshape(-1, 3)+s.k); s.k += n
    def grid(s, G, UV, flip=False, **k):
        """G (a,b,3) lattice, smooth normals"""
        a, b = G.shape[:2]; du = np.gradient(G, axis=0) if a > 1 else np.zeros_like(G); dv = np.gradient(G, axis=1); N = nrm(np.cross(dv, du)); i = np.arange(a*b).reshape(a, b); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        if flip: N = -N; q = q[:, ::-1]
        for n_ in ('ao', 'moss', 'rough', 'glow', 'layer'):
            if n_ in k and np.ndim(k[n_]) == 2: k[n_] = np.asarray(k[n_]).ravel()
        s.add(G.reshape(-1, 3), N.reshape(-1, 3), UV.reshape(-1, 2), np.vstack([q[:, :3], q[:, [0, 2, 3]]]), **k)
    def strips(s, G, UV, flip=False, **k):
        """hard edges across the profile: every profile segment is its own strip"""
        for j in range(G.shape[1]-1): kk = {n: (v[:, j:j+2] if np.ndim(v) == 2 else v) for n, v in k.items()}; s.grid(G[:, j:j+2], UV[:, j:j+2], flip, **kk)
    def box(s, c, ax, h, uvs=1., faces=63, **k):
        """oriented box: centre c, axes ax(3x3 rows), half sizes h"""
        c = np.asarray(c, float); ax = np.asarray(ax, float); P = []; N = []; U = []; I = []; o = 0
        for a in range(3):
            for sg in (1, -1):
                bit = a*2+(sg < 0)
                if not faces >> bit & 1: continue
                b, d = (a+1) % 3, (a+2) % 3; q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; q = q if sg > 0 else q[::-1]
                for x, y in q: P.append(c+ax[a]*h[a]*sg+ax[b]*h[b]*x+ax[d]*h[d]*y); N.append(ax[a]*sg); U.append((h[b]*x*uvs, h[d]*y*uvs) if a != 0 else (h[d]*y*uvs, h[b]*x*uvs))
                I += [(o, o+1, o+2), (o, o+2, o+3)]; o += 4
        s.add(P, N, np.array(U)+[(c[0]*7.31+c[1]*3.17) % 9, (c[2]*5.77+c[1]*4.13) % 9], I, **k)
    def cyl(s, a, b, r0, r1=None, n=10, cap=True, uvs=1., **k):
        a = np.asarray(a, float); b = np.asarray(b, float); r1 = r0 if r1 is None else r1; d = nrm(b-a); t = nrm(np.cross(d, [0.31, .2, .93] if abs(d[1]) > .5 else [0, 1, 0])); w = np.cross(t, d); th = np.linspace(0, 2*np.pi, n+1); R = np.cos(th)[:, None]*t+np.sin(th)[:, None]*w; L_ = np.linalg.norm(b-a)
        P = np.concatenate([a+R*r0, b+R*r1]); U = np.concatenate([np.stack([th*r0*uvs, 0*th], 1), np.stack([th*r0*uvs, 0*th+L_*uvs], 1)]); i = np.arange(n); I = np.concatenate([np.stack([i, i+1, i+n+2], 1), np.stack([i, i+n+2, i+n+1], 1)]); s.add(P, np.concatenate([R, R]), U, I, **k)
        if cap:
            for q, r, dd in ((b, r1, d), (a, r0, -d)):
                if r < .004: continue
                I = np.stack([0*i, i, i+1], 1)[1:-1]; I = I if dd is not d else I; Pq = q+R[:-1]*r; f = np.cross(Pq[1]-Pq[0], Pq[2]-Pq[0])@dd; s.add(Pq, np.repeat(dd[None], n, 0), R[:-1, [0, 2]]*r, I if f > 0 else I[:, ::-1], **k)
    def merge(s, o, M=np.eye(3), t=(0, 0, 0), sc=1., tint=None):
        """append another builder transformed (rows of M = images of the local x,y,z axes)"""
        P, N, U, C, Mm, I = o.arrays(); C = C.copy()
        if tint is not None: C[:, :3] = np.clip(C[:, :3]*np.asarray(tint), 0, 255)
        s.p.append((P*sc@M+np.asarray(t)).astype(np.float32)); s.n.append((N@M).astype(np.float32)); s.u.append(U); s.c.append(C); s.m.append(Mm); s.i.append(I+s.k); s.k += len(P)
    def arrays(s):
        if len(s.p) > 1: s.p, s.n, s.u, s.c, s.m, s.i = ([np.concatenate(a)] for a in (s.p, s.n, s.u, s.c, s.m, s.i))
        return s.p[0], s.n[0], s.u[0], s.c[0], s.m[0], s.i[0]
def basis(fwd):
    """rows x=right, y=up, z=fwd for a horizontal forward vector (x,z)"""
    f = np.array([fwd[0], 0, fwd[1]], float); f /= np.linalg.norm(f); return np.stack([np.cross([0, 1, 0], f), [0, 1, 0], f])
def q8(n): a = np.zeros((len(n), 4), np.int8); a[:, :3] = np.round(np.clip(n, -1, 1)*127); return a
def chunks(P, I, cell, half=450.):
    c = P[I].mean(1); ix = np.clip(np.floor((c[:, 0]+half)/cell), -1, 2*half//cell).astype(int); iz = np.clip(np.floor((c[:, 2]+half)/cell), -1, 2*half//cell).astype(int); k = (iz+1)*64+ix+1
    o = np.argsort(k, kind='stable'); u, a = np.unique(k[o], return_index=True); a = np.r_[a, len(o)]
    for j in range(len(u)):
        T = I[o[a[j]:a[j+1]]]; v, inv = np.unique(T, return_inverse=True); yield u[j], v, inv.reshape(-1, 3)
def export(pk, name, b, cell):
    P, N, U, C, M, I = b.arrays(); n = 0; fn = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]); bad = (fn*(N[I[:, 0]]+N[I[:, 1]]+N[I[:, 2]])).sum(1) < 0; I[bad] = I[bad][:, ::-1]
    for k, v, T in chunks(P, I, cell): pk.add(f'{name}_{k}', p=(np.round(P[v]*512)/512).astype(np.float32), n=q8(N[v]), uv=(np.round(U[v]*512)/512 if np.abs(U[v]).max() > 1.5 else U[v]).astype(np.float32), c=C[v], m=M[v], i=T.astype(np.uint16 if len(v) < 65536 else np.uint32).ravel()); n += 1
    print(name, 'tris', len(I), 'chunks', n)
