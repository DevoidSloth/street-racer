"""Stage 9 (CPU): merge meshes + baked light, chunk, quantise -> public geo.bin/geo.json, lib.bin, inst.json, ambient map"""
import gzip, numpy as np, json, os, glob, cv2
import layout as L
from geo import LAY
W = L.WORK; OUT = L.HERE+'/../../../public/assets/maps/amalfa/'; CH = 96.
def GZ(f, b):
    open(OUT+f+'.z', 'wb').write(gzip.compress(b, 9)); os.path.exists(OUT+f) and os.remove(OUT+f)  # my own output, gzip read with DecompressionStream
def gi_enc(g): return np.clip(np.sqrt(np.clip(g, 0, 4)/4)*255+.5, 0, 255).astype('u1')
def load_gi(name, n):
    f = f'{W}/g_{name}.npz'
    if os.path.exists(f):
        z = np.load(f)
        if len(z['sky']) == n: return z['sky']*SKYK+z['bounce']*BOUNCEK+z['lamp']*LAMPK
    print('no GI for', name); return np.full((n, 3), .55, 'f4')
SKYK, BOUNCEK, LAMPK = np.array([1.2, 1.28, 1.42]), np.array([.80, .92, 1.0]), 1.
def packmesh(v, t, gi, hg=None):
    """-> bytes, meta; verts reindexed, 24 bytes each"""
    u, inv = np.unique(t, return_inverse=True); v = v[u]; gi = gi[u]; hg = hg[u] if hg is not None else None; t = inv.reshape(-1, 3)
    # merge identical verts
    lo, hi = v[:, :3].min(0), v[:, :3].max(0); c = (lo+hi)/2; sc = max(float((hi-lo).max()/2), 1e-3); n = len(v); q = np.zeros((n, 24), 'u1')
    q[:, 0:6] = np.round((v[:, :3]-c)/sc*32767).astype('<i2').view('u1').reshape(n, 6); q[:, 6:8] = (np.clip(np.round(hg/4*32767), -32767, 32767) if hg is not None else np.zeros(n)).astype('<i2').view('u1').reshape(n, 2); nr = v[:, 3:6]/(np.linalg.norm(v[:, 3:6], axis=1)[:, None]+1e-9); q[:, 8:11] = np.round(nr*127).astype('i1').view('u1').reshape(n, 3)
    uv = v[:, 6:8].copy(); 
    # keep uv in int16 range (4 mm steps): shift whole triangles is not possible, so wrap by the common tile period
    q[:, 12:16] = np.clip(np.round(uv*200), -32767, 32767).astype('<i2').view('u1').reshape(n, 4); q[:, 16:19] = np.clip(v[:, 8:11], 0, 255).astype('u1'); q[:, 19] = v[:, 11].astype('u1'); q[:, 20:23] = gi_enc(gi); q[:, 23] = np.clip(v[:, 12]*255, 0, 255).astype('u1')
    q, inv = np.unique(q.view([('', 'u1', 24)]).ravel(), return_inverse=True); q = q.view('u1').reshape(-1, 24); t = inv.reshape(-1)[t]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    # vertex order by first use: cache friendly
    f = t.ravel(); _, first = np.unique(f, return_index=True); order = np.full(len(q), -1); seq = f[np.sort(first)]; order[seq] = np.arange(len(seq)); t = order[t]; q = q[seq]
    ix = t.astype('<u2' if len(q) < 65535 else '<u4'); b = b''.join(q[:, a:e].tobytes() for a, e in ((0, 8), (8, 12), (12, 16), (16, 20), (20, 24)))+ix.tobytes(); b += b'\0'*(-len(b) % 4); return b, dict(nv=len(q), ni=int(t.size), i32=int(len(q) >= 65535), c=[round(float(x), 4) for x in c], s=sc)
if __name__ == '__main__':
    meta = []; blob = []; off = 0; tot = 0
    for grp, names in (('solid', ['walls', 'houses', 'landmarks', 'signs']), ('terrain', ['terrain']), ('plaza', ['plaza']), ('far', ['far'])):
        vs, ts, gs, n = [], [], [], 0; tr_of = {}; nt = 0
        for nm in names:
            f = f'{W}/m_{nm}.npz'
            if not os.path.exists(f): print('missing', nm); continue
            z = np.load(f); v, t = z['v'], z['t']; tr_of[nm] = (nt, nt+len(t)); nt += len(t); vs.append(v); ts.append(t+n); gs.append(load_gi(nm, len(v))); n += len(v)
        if not vs: continue
        v, t, g = np.concatenate(vs), np.concatenate(ts), np.concatenate(gs); cen = v[t][:, :, [0, 2]].mean(1); ck = np.floor(cen/CH).astype(int); key = (ck[:, 0]+50)*1000+ck[:, 1]+50
        if grp == 'far': key[:] = 0
        det = np.zeros(len(t), bool)
        if grp == 'solid': # mouldings, reveals and quoins of the houses go into chunks of their own, left out far away
            hr = tr_of['houses']; la = v[t[:, 0], 11].astype(int); e = v[t][:, :, :3]; ar = np.linalg.norm(np.cross(e[:, 1]-e[:, 0], e[:, 2]-e[:, 0]), axis=1)/2; det = (np.arange(len(t)) >= hr[0]) & (np.arange(len(t)) < hr[1]) & np.isin(la, [LAY['plain'], LAY['ashlar']]) & ~((np.abs(v[t[:, 0], 4]) > .7) & (ar > .9))
        for dd in (0, 1):
            for k in np.unique(key[det == dd]): b, m = packmesh(v, t[(key == k) & (det == dd)], g); m.update(g=grp, o=off); dd and m.update(d=1); meta.append(m); blob.append(b); off += len(b); tot += m['ni']//3
    GZ('geo.bin', b''.join(blob)); print('static', len(meta), 'chunks', tot, 'tris', off/1e6, 'MB')
    # module library
    lm = {}; lb = []; off = 0
    for f in sorted(glob.glob(W+'/lib_*.npz')):
        z = np.load(f)
        for k in sorted({q.split('|')[0] for q in z.files}): v, t = z[k+'|v'], z[k+'|t']; ao = z[k+'|g'] if k+'|g' in z.files else np.ones((len(v), 3)); b, m = packmesh(v, t, ao*2., z[k+'|h'] if k+'|h' in z.files else None); m['o'] = off; lm[k] = m; lb.append(b); off += len(b)
    GZ('lib.bin', b''.join(lb)); print('library', len(lm), off/1e6, 'MB')
    json.dump(dict(chunks=meta, lib=lm), open(OUT+'geo.json', 'w'), separators=(',', ':'))
    # instances with the light they sit in
    inst = {}
    for f in sorted(glob.glob(W+'/i_*.json')):
        for k, a in json.load(open(f)).items(): inst.setdefault(k, []).extend(a)
    ids = json.load(open(W+'/shop_ids.json')); ks = [('shop', i) for i in range(len(inst['shop']))]+[('shopglow', i) for i in range(len(inst['shopglow']))]
    for (k, i), c in zip(ks, ids): t = int(inst[k][i][5]); R_, G_, B_ = (t >> 16) & 252, (t >> 8) & 248, t & 252; inst[k][i][5] = (R_ | (c & 3)) << 16 | (G_ | (c >> 2 & 7)) << 8 | (B_ | (c >> 5 & 3))  # the interior rides in the low bits of the paint colour
    P, G, NN = [], [], []
    for nm in ('walls', 'houses', 'landmarks', 'signs', 'plaza', 'terrain'):
        f = f'{W}/m_{nm}.npz'
        if os.path.exists(f): v = np.load(f)['v']; P.append(v[:, :3]); G.append(load_gi(nm, len(v))); NN.append(v[:, 3:6])
    P, G, NN = np.concatenate(P), np.concatenate(G), np.concatenate(NN); from scipy.spatial import cKDTree; tr = cKDTree(P); out = {}; cnt = 0
    for k, a in inst.items():
        A = np.array(a, float); q = A[:, :3]; d, i = tr.query(q, k=8, distance_upper_bound=4.); w = np.where(np.isfinite(d), 1/(d+.15)**2, 0); i = np.minimum(i, len(P)-1); lum = G[i].sum(2); w = w*(lum > .02*lum.max(1)[:, None]+1e-4); g = (G[i]*w[..., None]).sum(1)/(w.sum(1)[:, None]+1e-9); g[w.sum(1) == 0] = .55; e = gi_enc(g).astype(int); gc = e[:, 0]*65536+e[:, 1]*256+e[:, 2]; out[k] = [[round(float(r[0]), 2), round(float(r[1]), 3), round(float(r[2]), 2), round(float(r[3]), 3), round(float(r[4]), 3), int(r[5]), int(c)] for r, c in zip(A, gc)]; cnt += len(a)
    GZ('inst.json', json.dumps(out, separators=(',', ':')).encode()); print('instances', cnt)
    # sea bed depth and distance to anything solid at the waterline
    import terrain as TR; a = (np.arange(512)+.5)/512*960-480; X, Z = np.meshgrid(a, a); h = TR.H(X, Z); q = L.poly_sd(TR.LT.LAND, X, Z); sh = np.clip(-q/40, 0, 1); cv2.imwrite(OUT+'sea.png', np.stack([np.zeros_like(h), sh*255, np.clip(-h/16, 0, 1)*255], -1).astype('u1'))
    # colours and heights of the houses on the water front, for their reflection
    fr = np.zeros((1, 330, 4)); lz = np.full(330, -1e9)
    for l in json.load(open(W+'/lots2.json')):
        if l['kind'] != 'house' or 'y1' not in l or not 120 < l['z'] < 216: continue
        for x in range(int(l['x']-l['w']/2), int(l['x']+l['w']/2)+1):
            if -100 <= x < 230 and l['z'] > lz[x+100]: lz[x+100] = l['z']; fr[0, x+100] = [*l['col'][::-1], min(255, (l['top']-0)/40*255)]
    cv2.imwrite(OUT+'front.png', fr.repeat(2, 0).astype('u1'))
    # ambient light on the road, seen from above
    n = 1024; f = [(W+'/m_road.npz', 'road'), (W+'/m_plaza.npz', 'plaza')]; im = np.zeros((n, n, 3), 'f4'); wt = np.zeros((n, n), 'f4')
    for p, nm in f:
        if not os.path.exists(p): continue
        v = np.load(p)['v']; g = load_gi(nm, len(v)); u = (v[:, [0, 2]]/L.SIZE+.5)*n-.5; i0 = np.floor(u).astype(int); fr = u-i0
        for dx in (0, 1):
            for dz in (0, 1): w = np.abs(1-dx-fr[:, 0])*np.abs(1-dz-fr[:, 1]); ii = np.clip(i0[:, 1]+dz, 0, n-1), np.clip(i0[:, 0]+dx, 0, n-1); np.add.at(im, ii, (g*w[:, None]).astype('f4')); np.add.at(wt, ii, w.astype('f4'))
    ok = wt > 1e-3; im[ok] /= wt[ok][:, None]
    from scipy.ndimage import distance_transform_edt as edt; idx = edt(~ok, return_distances=False, return_indices=True) if ok.any() else None; im = im[idx[0], idx[1]] if ok.any() else im+.55; im = cv2.GaussianBlur(im, (0, 0), 1.); cv2.imwrite(OUT+'amb.webp', gi_enc(im)[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 92])
    for f in sorted(os.listdir(OUT)): print(f, '%.2f MB' % (os.path.getsize(OUT+f)/1e6))
