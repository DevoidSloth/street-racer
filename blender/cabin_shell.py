"""Pieces every closed cabin shares, fitted to the body: headliner, pillar trims, door uppers, carpet tub, firewall, parcel shelf."""
import numpy as np, math
from cabin_kit import *
import panels
from kernel import compact
def liner(k, B, c, zsplit=1.215, zlow=.925, off=.022, xf=.90, xb=-1.72, col=(.16, .155, .148), pcol=(.022, .022, .024), roofmat='liner', pmat='vinyl', marg=.012, zf=None):
    """body skin moved inwards, cut round the glass, rolled at the openings; roof cloth above zsplit, moulded trims below"""
    if c.get('move'):   # a cabin drawn elsewhere: the skin is cut where the body is, then carried back
        dx, dz = c['move']; zlow += dz; xf += dx; xb += dx; z0_ = zsplit; zsplit = (lambda A_: z0_(A_-np.array([dx, 0, dz]+[0]*(A_.shape[1]-3)))+dz) if callable(z0_) else z0_+dz
    else: dx = dz = 0.
    V = np.concatenate([B.P, B.N, np.zeros((len(B.P), 2))], 1); T = B.T; m = (B.P[T][:, :, 2].max(1) > zlow-.1) & (B.P[T][:, :, 0].max(1) > xb-.1) & (B.P[T][:, :, 0].min(1) < xf+.1); T = T[m]; L = np.zeros(len(T), int); F = []
    for q in c['panels']['open']:
        if q[0] == 'glass': F.append((panels.field(q[1], q[2], False, q[3]), q))
    for f, q in F: V, T, L = panels.refine(V, T, L, f, .024, .004)
    def keep(f, lev, inside, r=0, w=0):
        nonlocal V, T, L
        V, T, L, ins, new = panels.split(V, T, L, f, lev); s = ins if inside else ~ins; T, L = T[s], L[s]
        if r: V[new, 6] = r; V[new, 7] = w
    lo = lambda A: zlow-A[:, 2]; keep(lambda A: np.maximum(np.maximum(zlow-A[:, 2], xb-A[:, 0]), A[:, 0]-xf), 0, True)
    for f, q in F: keep(f, marg, False, .006, .014)
    zs = zsplit if callable(zsplit) else (lambda A: np.full(len(A), zsplit))
    for up in (1, 0):
        V0, T0, L0 = V, T, L; g = lambda A: zs(A)-A[:, 2]; v, t, l, ins, new = panels.split(V, T, L, g, 0.); s = ins if up else ~ins; t = t[s]
        v = v.copy(); v[new, 6] = .0022; v[new, 7] = .006; q, t, _ = compact(v, t)
        if len(t) == 0: continue
        n = q[:, 3:6]; o = off*(1.25 if up else 1.)*np.ones(len(q)); q = q.copy(); q[:, :3] -= n*o[:, None]; q[q[:, 1] < 1e-5, 1] = 0; q[:, 3:6] = -n; P, N, F2 = panels.rolled(q, t[:, ::-1])
        a = np.abs(N); uv = np.where((a[:, 2:3] > .5), P[:, [0, 1]], P[:, [0, 2]]); P = P-np.array([dx, 0, dz]); i0 = k.mark(); k.add(P, F2, N, uv, roofmat if up else pmat, col=col if up else pcol); k.mirror(i0); V, T, L = V0, T0, L0
def tub(k, B, zf, zt=.42, tw=.125, xe=-.52, sill=.335, ys=.665, xfw=.845, col=(.020, .020, .023), ztoe=.62, zback=None):
    """moulded carpet: firewall slope, footwells, tunnel, inner sills in one skin"""
    path = curve([(xfw, 0, ztoe+.05), (xfw-.015, 0, zf+.24), (xfw-.07, 0, zf+.10), (xfw-.19, 0, zf+.012), (xfw-.33, 0, zf), (.1, 0, zf), (xe+.10, 0, zf), (xe, 0, zf)]+([(xe-.05, 0, zf+.03), (xe-.07, 0, zback or zf+.12)]), 64); Y = np.unique(np.concatenate([np.linspace(0, 1, 26), [.13, .15, .165, .175, .19, .205, .22, .87, .89, .91, .93, .95]])); P = np.empty((64, len(Y), 3))
    for i, (x, _, z) in enumerate(path): w = ys+.05; y = Y*w; tn = 1-ss(tw-.012, tw+.030, y); up = ss(ys-.045, ys+.012, y); h = np.maximum(z, zt+(.10*ss(.40, .75, x))); zz = z+(h-z)*tn; zz = np.maximum(zz, zz+(sill-zz)*up*(z < sill)); P[i] = np.stack([np.full(len(y), x)-0*tn, y, zz], 1)
    P[:, 1:, 2] += (.0022*np.sin(P[:, 1:, 0]*31+P[:, 1:, 1]*17)*np.sin(P[:, 1:, 1]*41-P[:, 1:, 0]*9))
    i0 = k.mark(); k.grid(P, 'carpet', out=(0, .3, 1.5), col=col); k.mirror(i0)
def mat_(k, F, w, l, col=(.012, .012, .013), edge=(.10, .10, .11), logo=None, cut=None, r=.05):
    o = dens(rr((0, 0), w, l, r, 6) if cut is None else fillet(cut, r, 6), .02); S = lambda u, v: F(u, v, .006+.0015*np.sin(u*23)*np.sin(v*19)); k.sheet(S, o, [], 'carpet', .0012, .005, step=.05, dirn=-F.z, col=col); P, N = k.on(S, grow(ccw(o), -.004)); k.tube(P, .0032, 'webbing', 6, True, up=F.z, col=edge)
    if logo: 
        pass
