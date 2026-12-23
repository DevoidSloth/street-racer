"""work/out/*.npz -> public/assets/people: one geometry+texture pack of outfits per map, one pack of heads, one of motion.   python3 pack.py <work> <out> [maps]"""
import sys, os, json, struct, gzip, subprocess, numpy as np
from PIL import Image
work, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); O = work+'/out/'; Q = 4096. # quarter millimetre
def geo(d, i, base=0): # 24 bytes a vertex: pos3+part i16, normal3 i8 + ao, uv u16, 4 bones, 4 weights
    v, n, uv, w, p, ao, f = (d[f'{k}{i}'] for k in ('v', 'n', 'uv', 'w', 'part', 'ao', 'f')); N = len(v); w = np.asarray(w, float); ix = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, ix, 1); ww /= np.maximum(ww.sum(1, keepdims=True), 1e-6); wi = np.floor(ww*255+.5).astype(int); wi[:, 0] += 255-wi.sum(1); a = np.zeros(N, np.dtype([('p', '<i2', 3), ('t', '<i2'), ('n', 'i1', 3), ('a', 'u1'), ('u', '<u2', 2), ('b', 'u1', 4), ('w', 'u1', 4)])); G = lambda q: np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)
    a['p'] = np.round(np.clip(G(v)*Q, -32767, 32767)); a['t'] = p; a['n'] = np.round(np.clip(G(n), -1, 1)*127); a['a'] = np.round(np.clip(ao, 0, 1)*255); a['u'] = np.round(np.clip(uv/4, 0, 1)*65535); a['b'] = ix; a['w'] = np.clip(wi, 0, 255)
    # vertex order that keeps the GPU cache warm: by first use
    f = np.asarray(f); o = np.full(N, -1); k = 0; seq = f.ravel(); u, first = np.unique(seq, return_index=True); order = u[np.argsort(first)]; o[order] = np.arange(len(order)); return a[order].tobytes(), o[f].astype('<u2').tobytes(), len(order), f.size
def hits(o, d, A, B, C, far): # does a ray from o along d meet any of these triangles within far
    r = np.zeros(len(o), bool); e1, e2 = B-A, C-A
    for k in range(0, len(o), 200):
        q, w = o[k:k+200, None], d[k:k+200, None]; h = np.cross(w, e2[None]); a = (e1[None]*h).sum(2); g = np.where(np.abs(a) < 1e-12, np.inf, a); t = q-A[None]; u = (t*h).sum(2)/g; c = np.cross(t, e1[None]); v = (w*c).sum(2)/g; l = (e2[None]*c).sum(2)/g; r[k:k+200] = ((u >= 0) & (v >= 0) & (u+v <= 1) & (l > 0) & (l < far)).any(1)
    return r
def clean(d, i, tall): # what lies under another layer of the upper body goes (it can only poke through), and the baked shade is evened out
    v, n, p, f, ao = (np.asarray(d[f'{k}{i}']) for k in ('v', 'n', 'part', 'f', 'ao')); p = p.astype(int); keep = np.ones(len(f), bool)
    for own, by in ((0, (2, 4)), (2, (4,))):
        c = f[np.isin(p[f[:, 0]], by)]; I = np.where((p[f[:, 0]] == own) & (v[f].min(1)[:, 2] > tall*.55))[0]
        if not len(c) or not len(I): continue
        u = np.unique(f[I]); m = n[u]/np.maximum(np.linalg.norm(n[u], axis=1, keepdims=True), 1e-6); cov = np.zeros(len(v), bool); cov[u] = hits(v[u]-m*.014, m, *(v[c[:, k]] for k in range(3)), .055); keep[I[cov[f[I]].all(1)]] = False
    f = f[keep]; _, w = np.unique(np.round(v*2000).astype(int), axis=0, return_inverse=True); w = w.ravel(); N = w.max()+1; a = np.bincount(w, ao, N)/np.maximum(np.bincount(w, minlength=N), 1); e = w[np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])]; e = np.concatenate([e, e[:, ::-1]])
    for _ in range(3 if i == 0 else 1): q = np.bincount(e[:, 0], a[e[:, 1]], N); c = np.bincount(e[:, 0], minlength=N); a = np.where(c > 0, a*.4+q/np.maximum(c, 1)*.6, a)
    return {**{f'{k}{i}': d[f'{k}{i}'] for k in ('uv', 'w')}, f'v{i}': v, f'n{i}': n, f'part{i}': d[f'part{i}'], f'ao{i}': np.where(p == 3, .62+.38*a[w], a[w]), f'f{i}': f}
def write(name, entries, meta, tiles=None):
    """entries: [(key, npz, info)]"""
    B, I, items, nv, ni = [], [], {}, 0, 0
    for key, d, info in entries:
        L = []
        for i in range(4): b, x, n, m = geo(d, i); L.append([nv, n, ni, m]); B.append(b); I.append(x); nv += n; ni += m
        items[key] = {**info, 'lods': L}
    j = json.dumps({**meta, 'nv': nv, 'ni': ni, 'items': items}, separators=(',', ':')).encode(); j += b' '*(-len(j) % 8); raw = struct.pack('<I', len(j))+b'\0'*4+j+b''.join(B)+b''.join(I); open(f'{out}/{name}.bin.z', 'wb').write(gzip.compress(raw, 9, mtime=0)); print(name, len(items), 'items', nv, 'verts', ni//3, 'tris', round(os.path.getsize(f'{out}/{name}.bin.z')/1e6, 2), 'MB')
G3 = lambda q: [round(float(q[0]), 4), round(float(q[2]), 4), round(float(-q[1]), 4)]
def sheet(ims, cols, path, q, near=False): n = ims[0].shape[0]; r = -(-len(ims)//cols); W = np.zeros((r*n, cols*n, 3), 'u1'); [W.__setitem__((slice((i//cols)*n, (i//cols+1)*n), slice((i % cols)*n, (i % cols+1)*n)), m) for i, m in enumerate(ims)]; Image.fromarray(W).save(path, quality=q, method=6); print(path.split('/')[-1], W.shape, round(os.path.getsize(path)/1e6, 2), 'MB')
files = sorted(os.listdir(O)); H = [f[5:-4] for f in files if f.startswith('head_')]; W = [f[:-4] for f in files if not f.startswith(('head_', 'prop_'))]; P = [f[5:-4] for f in files if f.startswith('prop_')]
E = []; T = []
import re; AGE = {n: float(re.search(r'age=([\d.]+)', a).group(1)) for a, n in re.findall(r'@outfit\((.*?)\)\ndef (\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'outfits.py')).read())}
def bib(d): # the sides of the chest that comes with a head sink away from the shirt over it
    d = {k: d[k] for k in d.files}; st = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
    for i in range(4): v = d[f'v{i}'] = d[f'v{i}'].copy(); z = v[:, 2]-d['headj'][2]; m = (np.asarray(d[f'part{i}']).astype(int) == 0) & (v[:, 1] < .0); v[:, 1] += .045*m*st(.056, .078, np.abs(v[:, 0]))*st(-.115, -.15, z)
    return d
for n in H: d = bib(np.load(f'{O}head_{n}.npz')); E.append((n, d, dict(light=int(d['light']) if 'light' in d else 0, sex=int(d['sex']), tone=[round(float(x), 3) for x in d['tone']], hair=[round(float(x), 3) for x in d['hair']], age=float(d['age']), headj=G3(d['headj']), top=G3(d['top']), eye=G3(d['eye'])))); T.append(d['albedo'])
write('heads', E, {}); sheet(T, 4, out+'/heads.webp', 88)
SEEN = {}; D = {n: np.load(f'{O}{n}.npz') for n in W}
for m in sorted({str(x) for d in D.values() for x in d['maps']}):
    E, A, N = [], [], []
    for n in W:
        d = D[n]
        if m not in [str(x) for x in d['maps']]: continue
        d = {**{k: d[k] for k in d.files}, **{k: a for i in range(4) for k, a in clean(d, i, float(d['tall'])).items()}} if n not in SEEN else SEEN[n]; SEEN[n] = d; J = dict(zip(map(str, d['jn']), d['jp'])); E.append((n, d, dict(light=int(d['light']) if 'light' in d else 0, sex=int(d['sex']), age=AGE.get(n, .3), tall=float(d['tall']), sole=float(d['sole']), J={k: G3(v) for k, v in J.items() if k in J and v is not None and np.size(v) == 3}))); A.append(d['albedo']); N.append(d['nrm'])
    write('wear_'+m, E, {}); sheet(A, 2, f'{out}/wear_{m}_a.webp', 82); sheet([a[..., :3] for a in N], 2, f'{out}/wear_{m}_n.webp', 84)
if P: d0 = [np.load(f'{O}prop_{n}.npz', allow_pickle=True) for n in P]; write('props', [(n, d, json.loads(str(d['info']))) for n, d in zip(P, d0)], {})
a = np.load(work+'/anims.npz'); M, blob, o = {}, [], 0
for n in map(str, a['names']): q, h = a[n+'.q'], np.round(a[n+'.h']*8000).astype('<i2'); c = a[n+'.c']; F = len(q); r = np.concatenate([q.reshape(F, -1).astype('<i2'), h, c.astype('<i2')], 1); M[n] = [o, F, round(float(a[n+'.s']), 4)]; blob.append(r.tobytes()); o += F
j = json.dumps(dict(stride=24*4+3+c.shape[1], clips=M)).encode(); j += b' '*(-len(j) % 8); open(out+'/motion.bin.z', 'wb').write(gzip.compress(struct.pack('<II', len(j), 0)+j+b''.join(blob), 9, mtime=0)); print('motion', len(M), 'clips', o, 'frames', round(os.path.getsize(out+'/motion.bin.z')/1e6, 2), 'MB')
