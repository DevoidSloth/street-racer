"""Smooth free-form correction of a body cage, solved from measurements (scratch tool fit.py).  Displacements live on a small lattice over x, |y|, z and are blended with cubic B-splines."""
import json, os
import numpy as np
def basis(v, lo, hi, n):
    """uniform cubic B-spline weights of v over n controls"""
    t = np.clip((np.asarray(v, float)-lo)/(hi-lo), 0, 1)*(n-3); i = np.minimum(t.astype(int), n-4); u = t-i; W = np.zeros((len(t), n)); r = np.arange(len(t))
    for k, w in enumerate(((1-u)**3/6, (3*u**3-6*u*u+4)/6, (-3*u**3+3*u*u+3*u+1)/6, u**3/6)): W[r, i+k] = w
    return W
G = dict(x=(-2.6, 2.6, 13), y=(0., 1.0, 5), z=(.05, 1.45, 8))
def weights(P):
    A, B, C = basis(P[:, 0], *G['x']), basis(np.abs(P[:, 1]), *G['y']), basis(P[:, 2], *G['z']); return np.einsum('ni,nj,nk->nijk', A, B, C).reshape(len(P), -1)
def apply(P, D):
    P = np.atleast_2d(np.array(P, float)); d = weights(P)@D; s = np.where(P[:, 1] < 0, -1, 1); d[:, 1] *= s; Q = P+d; Q[np.abs(P[:, 1]) < 1e-9, 1] = 0; return Q
def warp(C, cid):
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'warp', cid+'.json')
    if not os.path.exists(f): return C
    for D in json.load(open(f)):
        D = np.array(D); C = dict(C); q = lambda L: [tuple(map(float, p)) for p in apply(L, D)]
        R = []
        for r in C['rows']: p = q(r['p']); i, j = [int(np.argmin([abs(a[0]-e[0])+abs(a[1]-e[1]) for a in r['p']])) for e in (r['cf'], r['cr'])]; R.append(dict(p=p, cf=p[i][:2], cr=p[j][:2]))
        C['rows'] = R; X = np.array(C['stations'], float); s = q(np.stack([X, X*0+.78, X*0+.6], 1)); C['stations'] = [a[0] for a in s]
        C['rail'] = q(C['rail']); C['cross'] = {k: q(v) for k, v in C['cross'].items()}; C['centre'] = {k: q(v) for k, v in C['centre'].items()}
    return C
