"""NO VISIBLE REPETITION check (CONTRACT.md): a camera every 25 m along the circuit, both directions; within 120 m, in an 84 degree view and not behind
a building, which items share (type, variant, text or artwork, colour)?   repcheck.py <assets dir> [items_new.json]"""
import sys, json, math, struct, numpy as np
from collections import Counter, defaultdict
A, IT = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
D = json.load(open(A+'/city.json')); P = json.load(open(A+'/placements.json')); F = np.fromfile(A+'/field.bin', '<f4'); N = int(round(len(F)**.5)); F = F.reshape(N, N); SZ = D['size']
ROW = ('rail', 'chevron', 'barrier', 'lamp', 'lamp2', 'pole', 'traffic', 'cone', 'crane', 'bollard', 'signpost', 'worklamp')     # rows that repeat in a real street, and road signs: exempt in the brief
sig, prop = [], []                                    # (x, y, z, nx, nz, key, size)
if IT:
    I = json.load(open(IT)); sig = [(*q[:5], q[5] or ('art', str(q[6]), i), q[8]) for i, q in enumerate(I['signs']) if q[7] != 'x']; prop = [(q[1], q[2], q[3], (q[0], q[4])) for q in I['props'] if q[0].rstrip('0123456789') not in ROW]
else:
    for t, L in P['types'].items():
        b = t.rstrip('0123456789')
        if t.startswith('n_') and t != 'n_chev': sig += [(q[0], q[1], q[2], math.sin(q[3]), math.cos(q[3]), t, 1.5*q[4]) for q in L]
        elif b not in ROW and t != 'n_chev': prop += [(q[0], q[1], q[2], (t, q[5])) for q in L]
    b = open(A+'/city.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); B = b[28+n:]; T = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}; K = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)
    def acc(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); d = np.dtype(T[a['componentType']]); k = K[a['type']]; s = v.get('byteStride', d.itemsize*k); return np.lib.stride_tricks.as_strided(np.frombuffer(B, d, offset=o, count=(s*(a['count']-1))//d.itemsize+k), (a['count'], k), (s, d.itemsize)).astype(float)/({5122: 32767., 5120: 127.}.get(a['componentType'], 1.) if a.get('normalized') else 1.)
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        for p in J['meshes'][nd['mesh']]['primitives']:
            if J['materials'][p['material']]['name'] != 'sign': continue
            V = acc(p['attributes']['POSITION'])*np.array(nd.get('scale', [1]*3))+np.array(nd.get('translation', [0]*3)); U = acc(p['attributes']['TEXCOORD_0']); NR = acc(p['attributes']['NORMAL'])
            for q in range(0, len(V), 4):
                v = V[q:q+4]; u = U[q:q+4]; m = NR[q][:3].copy(); m /= np.linalg.norm(m)+1e-9; sig.append((*v.mean(0), m[0], m[2], ('rect', *np.round(u.min(0), 3), *np.round(u.max(0), 3)), np.linalg.norm(v[3]-v[0])))
def sdf(x, z): i = ((x/SZ+.5)*N).astype(int).clip(0, N-1); j = ((z/SZ+.5)*N).astype(int).clip(0, N-1); return F[j, i]
def seen(c, a, X, Z):
    dx, dz = X-c[0], Z-c[1]; r = np.hypot(dx, dz); f = dx*math.cos(a)+dz*math.sin(a); ok = (r < 120) & (r > 2) & (f > r*math.cos(math.radians(42))); i = np.nonzero(ok)[0]; t = np.linspace(.02, 1, 60)[:, None]; rr = r[i]; s = sdf(c[0]+dx[i]*t, c[1]+dz[i]*t); vis = ~((s < -1.) & (t*rr < rr-4)).any(0); return i[vis], r
SX = np.array([[s[0], s[1], s[2], s[3], s[4], s[6]] for s in sig], float); PX = np.array([p[:3] for p in prop], float); pts = np.array(D['circuit']['points'])[:, :2]; L = np.hypot(*(np.roll(pts, -1, 0)-pts).T); s_ = np.concatenate([[0], np.cumsum(L)]); st = np.arange(0, s_[-1], 25.); cam = []
for q in st: i = int(np.searchsorted(s_, q, 'right')-1) % len(pts); d = pts[(i+2) % len(pts)]-pts[i]; a = math.atan2(d[1], d[0]); cam += [(pts[i], a), (pts[i], a+math.pi)]
def groups(ix, key, X, same):
    g = defaultdict(list); [g[key(i)].append(i) for i in ix]; o = {}
    for k, v in g.items():
        c = []                                        # signs of one shop front (within 14 m) count once
        for i in v:
            if not any(math.dist(X[i][[0, 2]], X[j][[0, 2]]) < same for j in c): c.append(i)
        if len(c) > 1: o[k] = len(c)
    return o
R = dict(signs=[], props=[]); W = dict(signs=Counter(), props=Counter()); tot = Counter()
for c, a in cam:
    i, r = seen(c, a, SX[:, 0], SX[:, 2]); toC = np.stack([c[0]-SX[i, 0], c[1]-SX[i, 2]], 1); i = i[((toC*SX[i][:, 3:5]).sum(1) > 0) & (SX[i, 5]/np.maximum(r[i], 1) > .012)]      # faces us and is taller than about 10 px at 900 lines
    for n, ix, key, X, same in (('signs', i, lambda i: sig[i][5], SX, 14), ('props', seen(c, a, PX[:, 0], PX[:, 2])[0], lambda i: prop[i][3], PX, .01)):
        g = groups(ix, key, X, same); R[n].append((len(ix), sum(v-1 for v in g.values()), max(g.values(), default=1))); [W[n].__setitem__(k, max(W[n][k], v)) for k, v in g.items()]
print('cameras', len(cam), 'signs', len(sig), 'props', len(prop))
for n, v in R.items(): v = np.array(v); print(f'{n:6s} in view {v[:, 0].mean():6.1f}   repeats per view {v[:, 1].mean():6.1f} (max {v[:, 1].max()})   most copies of one item in a view {v[:, 2].max()} (mean {v[:, 2].mean():.1f})   views without a repeat {(v[:, 1] == 0).mean()*100:.0f}%   worst: {[(k if isinstance(k, str) else k[0] if n == "props" else "atlas "+str(k[1:3]), c) for k, c in W[n].most_common(8)]}')
