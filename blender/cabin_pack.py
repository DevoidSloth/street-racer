"""Compress a GLB with EXT_meshopt_compression (vertex codec v0, triangle codec v1), lossless.  python3 blender/cabin_pack.py in.glb out.glb
Vertices are reordered by first use and triangles for coherence; needs a loader with setMeshoptDecoder."""
import numpy as np, struct, json, sys, os
def vertices(a):
    """a: (n, stride) uint8, stride a multiple of 4"""
    n, st = a.shape; bs = min((8192//st) & ~15, 256); out = [b'\xa0']; last = a[0].copy()
    for o in range(0, n, bs):
        b = a[o:o+bs]; m = len(b); mm = (m+15) & ~15; d = np.diff(np.concatenate([last[None], b]).astype(np.int16), axis=0).astype(np.int8); z = ((d.astype(np.int16) << 1) ^ (d.astype(np.int16) >> 7)).astype(np.uint8); z = np.concatenate([z, np.zeros((mm-m, st), np.uint8)]) if mm > m else z; last = b[-1]
        for k in range(st):
            G = z[:, k].reshape(-1, 16); mx = G.max(1); s2 = 4+(G >= 3).sum(1); s4 = 8+(G >= 15).sum(1); best = np.minimum(np.minimum(s2, s4), 16); mode = np.where(mx == 0, 0, np.where(s2 == best, 1, np.where(s4 == best, 2, 3))); mp = np.concatenate([mode, np.zeros(-len(mode) % 4, int)]).reshape(-1, 4); out.append((mp[:, 0] | mp[:, 1] << 2 | mp[:, 2] << 4 | mp[:, 3] << 6).astype(np.uint8).tobytes())
            for g, q in zip(G, mode):
                if q == 1: v = np.minimum(g, 3).reshape(4, 4); out.append((v[:, 0] << 6 | v[:, 1] << 4 | v[:, 2] << 2 | v[:, 3]).astype(np.uint8).tobytes()); out.append(g[g >= 3].tobytes())
                elif q == 2: v = np.minimum(g, 15).reshape(8, 2); out.append((v[:, 0] << 4 | v[:, 1]).astype(np.uint8).tobytes()); out.append(g[g >= 15].tobytes())
                elif q == 3: out.append(g.tobytes())
    out.append(b'\0'*max(0, 32-st)+a[0].tobytes()); return b''.join(out)
AUX = bytes([0x00, 0x76, 0x87, 0x56, 0x67, 0x78, 0xa9, 0x86, 0x65, 0x89, 0x68, 0x98, 0x01, 0x69, 0, 0]); AUXI = {b: i for i, b in list(enumerate(AUX[:14]))[::-1]}
def triangles(T):
    code, data = bytearray(), bytearray(); ef = [(-1, -1)]*16; vf = [-1]*16; eo = vo = 0; nx = last = 0
    def idx(v):
        nonlocal last; d = v-last; z = (d << 1) ^ (d >> 63); z &= 0xffffffff
        while z > 127: data.append(z & 127 | 128); z >>= 7
        data.append(z); last = v
    for a, b, c in T.tolist():
        fe = -1
        for i in range(15):
            e = ef[(eo-1-i) & 15]
            if e == (a, b): fe = i; break
            if e == (b, c): fe = i; a, b, c = b, c, a; break
            if e == (c, a): fe = i; a, b, c = c, a, b; break
        if fe >= 0:
            fc = next((i for i in range(16) if vf[(vo-1-i) & 15] == c), -1)
            if 1 <= fc < 13: q = fc
            elif c == nx: q = 0; nx += 1
            elif c+1 == last: q = 13; last = c
            elif c == last+1: q = 14; last = c
            else: q = 15
            code.append(fe << 4 | q)
            if q == 15: idx(c)
            if q == 0 or q >= 13: vf[vo] = c; vo = (vo+1) & 15
            ef[eo] = (c, b); eo = (eo+1) & 15; ef[eo] = (a, c); eo = (eo+1) & 15
        else:
            if b == nx: a, b, c = b, c, a
            elif c == nx: a, b, c = c, a, b
            fb = next((i for i in range(14) if vf[(vo-1-i) & 15] == b), -1); fc = next((i for i in range(14) if vf[(vo-1-i) & 15] == c), -1); fa = 15
            if a == nx: fa = 0; nx += 1
            if fb >= 0: B = fb+1
            elif b == nx: B = 0; nx += 1
            else: B = 15
            if fc >= 0: C = fc+1
            elif c == nx: C = 0; nx += 1
            else: C = 15
            x = B << 4 | C; k = AUXI.get(x, -1)
            if fa == 0 and k >= 0: code.append(0xf0 | k)
            else: code.append(0xf0 | 14 | (fa == 15)); data.append(x)
            if fa == 15: idx(a)
            if B == 15: idx(b)
            if C == 15: idx(c)
            vf[vo] = a; vo = (vo+1) & 15
            if B in (0, 15): vf[vo] = b; vo = (vo+1) & 15
            if C in (0, 15): vf[vo] = c; vo = (vo+1) & 15
            for e in ((b, a), (c, b), (a, c)): ef[eo] = e; eo = (eo+1) & 15
    return b'\xe1'+bytes(code)+bytes(data)+AUX
def order(T):
    """walk over shared edges so that consecutive triangles are neighbours"""
    n = len(T); E = {}; L = T.tolist()
    for i, (a, b, c) in enumerate(L):
        for e in ((a, b), (b, c), (c, a)): E.setdefault(e, []).append(i)
    done = bytearray(n); out = []; stack = []
    for s in range(n):
        if done[s]: continue
        stack = [s]
        while stack:
            i = stack.pop()
            if done[i]: continue
            while i >= 0:
                done[i] = 1; out.append(i); a, b, c = L[i]; nb = [j for e in ((b, a), (c, b), (a, c)) for j in E.get(e, ()) if not done[j]]; i = nb[-1] if nb else -1; stack += nb[:-1]
    return T[out]
SZ = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16); DT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
def pack(src, dst, reorder=True):
    d = open(src, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20+n]); bl = d[28+n:]; A = j['accessors']; BV = j['bufferViews']
    def read(i):
        a = A[i]; v = BV[a['bufferView']]; c = NC[a['type']]; e = SZ[a['componentType']]*c; st = v.get('byteStride') or e; o = v.get('byteOffset', 0)+a.get('byteOffset', 0); r = np.frombuffer(bl, np.uint8, (a['count']-1)*st+e, o); return np.lib.stride_tricks.as_strided(r, (a['count'], e), (st, 1)).copy()
    prims = [p for m in j['meshes'] for p in m['primitives']]; use = {}
    for p in prims:
        assert 'sparse' not in A[p['indices']] and p.get('mode', 4) == 4; key = tuple(sorted(p['attributes'].items()))+tuple(tuple(sorted(t.items())) for t in p.get('targets', [])); use.setdefault(key, []).append(p)
    own = {}
    for key, ps in use.items():
        for q in [i for p in ps for i in list(p['attributes'].values())+[x for t in p.get('targets', []) for x in t.values()]]: own.setdefault(q, set()).add(key)
    out = bytearray(); fb = 0; views = []; seen = {}
    def view(blob, count, stride, mode, target):
        nonlocal fb; off = len(out); out.extend(blob); out.extend(b'\0'*(-len(out) % 4)); views.append(dict(buffer=1, byteOffset=fb, byteLength=count*stride, **({'byteStride': stride} if mode == 'ATTRIBUTES' else {}), target=target, extensions={'EXT_meshopt_compression': dict(buffer=0, byteOffset=off, byteLength=len(blob), byteStride=stride, count=count, mode=mode)})); fb += count*stride; fb += -fb % 4; return len(views)-1
    for key, ps in use.items():
        Ts = [read(p['indices']).view(DT[A[p['indices']]['componentType']]).reshape(-1, 3).astype(np.int64) for p in ps]; at = list(dict.fromkeys(i for p in ps for i in list(p['attributes'].values())+[x for t in p.get('targets', []) for x in t.values()])); nv = A[at[0]]['count']; free = reorder and all(len(own[i]) == 1 for i in at) and all(A[i]['count'] == nv for i in at)
        if free:
            Ts = [order(T) for T in Ts]; f = np.concatenate([T.ravel() for T in Ts]); u, ix = np.unique(f, return_index=True); od = u[np.argsort(ix)]; rm = np.zeros(nv, np.int64); rm[od] = np.arange(len(od)); Ts = [rm[T] for T in Ts]
        else: od = np.arange(nv)
        for i in at:
            if i in seen: continue
            a = A[i]; r = read(i)[od]; w = r.shape[1]; pad = -w % 4; r = np.concatenate([r, np.zeros((len(r), pad), np.uint8)], 1) if pad else r; a['bufferView'] = view(vertices(r), len(r), r.shape[1], 'ATTRIBUTES', 34962); a.pop('byteOffset', None); a['count'] = len(r); seen[i] = 1
        for p, T in zip(ps, Ts): i = p['indices']; a = A[i]; s = 2 if len(od) < 65536 else 4; a['componentType'] = 5123 if s == 2 else 5125; a['bufferView'] = view(triangles(T), T.size, s, 'TRIANGLES', 34963); a.pop('byteOffset', None); a.pop('min', None); a.pop('max', None); seen[i] = 1
    for i, a in enumerate(A):   # anything else is copied as it is
        if i in seen or 'bufferView' not in a: continue
        r = read(i).tobytes(); off = len(out); out.extend(r); out.extend(b'\0'*(-len(out) % 4)); views.append(dict(buffer=0, byteOffset=off, byteLength=len(r))); a['bufferView'] = len(views)-1; a.pop('byteOffset', None)
    for im in j.get('images', []):
        if 'bufferView' in im: v = BV[im['bufferView']]; off = len(out); out.extend(bl[v.get('byteOffset', 0):v.get('byteOffset', 0)+v['byteLength']]); out.extend(b'\0'*(-len(out) % 4)); views.append(dict(buffer=0, byteOffset=off, byteLength=v['byteLength'])); im['bufferView'] = len(views)-1
    j['bufferViews'] = views; j['buffers'] = [dict(byteLength=len(out)), dict(byteLength=fb, extensions={'EXT_meshopt_compression': dict(fallback=True)})]
    for q in ('extensionsUsed', 'extensionsRequired'): j[q] = sorted(set(j.get(q, [])) | {'EXT_meshopt_compression'})
    s = json.dumps(j, separators=(',', ':')).encode(); s += b' '*(-len(s) % 4); t = dst+'.tmp'
    with open(t, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28+len(s)+len(out))+struct.pack('<II', len(s), 0x4E4F534A)+s+struct.pack('<II', len(out), 0x004E4942)+bytes(out))
    os.replace(t, dst); print('packed', os.path.basename(dst), round(len(d)/1e6, 2), '->', round(os.path.getsize(dst)/1e6, 2), 'MB')
if __name__ == '__main__': pack(*sys.argv[1:3])
