"""UV-space rasteriser: per-vertex data -> texel map, with gutters filled."""
import numpy as np
def raster(uv, f, val, N, pad=6, M=None):
    M = M or N; val = np.asarray(val, float); out = np.zeros((M, N, val.shape[1])); cov = np.zeros((M, N), bool); P = uv*np.array([N, M]); T = P[f]; lo = np.floor(T.min(1)-.5).astype(int); hi = np.ceil(T.max(1)+.5).astype(int); sz = (hi-lo).max(1); order = np.argsort(sz)
    e1 = T[:, 1]-T[:, 0]; e2 = T[:, 2]-T[:, 0]; det = e1[:, 0]*e2[:, 1]-e1[:, 1]*e2[:, 0]; good = np.abs(det) > 1e-9
    for a, b in ((0, 4), (4, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 4096)):
        ids = np.where((sz >= a) & (sz < b) & good)[0]
        if not len(ids): continue
        k = b if b < 4096 else int(sz[ids].max())+1; ch = max(1, 4000000//(k*k)); gy, gx = np.mgrid[0:k, 0:k]; g = np.stack([gx.ravel(), gy.ravel()], 1)
        for c in range(0, len(ids), ch):
            i = ids[c:c+ch]; q = lo[i][:, None]+g[None]; p = q+.5-T[i, 0][:, None]; u = (p[..., 0]*e2[i, 1][:, None]-p[..., 1]*e2[i, 0][:, None])/det[i][:, None]; v = (e1[i, 0][:, None]*p[..., 1]-e1[i, 1][:, None]*p[..., 0])/det[i][:, None]; ins = (u >= -.02) & (v >= -.02) & (u+v <= 1.02) & (q[..., 0] >= 0) & (q[..., 1] >= 0) & (q[..., 0] < N) & (q[..., 1] < M); t, s = np.where(ins)
            uu, vv = u[t, s][:, None], v[t, s][:, None]; F = f[i[t]]; x, y = q[t, s].T; out[y, x] = val[F[:, 0]]*(1-uu-vv)+val[F[:, 1]]*uu+val[F[:, 2]]*vv; cov[y, x] = True
    c2 = cov.copy()
    for _ in range(pad):
        a = np.zeros_like(out); w = np.zeros((M, N))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)): r = np.roll(c2, (dy, dx), (0, 1)); a += np.roll(out, (dy, dx), (0, 1))*r[..., None]; w += r
        n = ~c2 & (w > 0); out[n] = a[n]/w[n][:, None]; c2 |= n
    return out, cov
