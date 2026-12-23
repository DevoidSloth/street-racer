"""Assembler: pieces -> one skinned outfit with three LODs, fold normals, occlusion and paint in one atlas tile."""
import bpy, numpy as np, json, os
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from tri import Mesh, merge, grid, sstep
from raster import raster
from head import fbm, noise3
import body as B_
TAU = np.pi*2
# parts: how the game tints a surface
PART = dict(skin=0, hair=1, top=2, bottom=3, outer=4, shoes=5, accent=6, fixed=7, eye=8, clear=9, glow=10)
def orient(m):
    """each separate shell faces away from its own axis"""
    l = m.comps()[m.f[:, 0]]; fn = m.fn(); c = m.v[m.f].mean(1)
    for k in np.unique(l): q = l == k; o = c[q].mean(0); d = c[q]-o; m.f[q] = m.f[q] if (fn[q]*d).sum() > 0 else m.f[q][:, ::-1]
    return m
class Piece:
    def __init__(s, m, part, paint, chart='auto', prio=1., rough=.85): s.m, s.part, s.paint, s.chart, s.prio, s.rough = m, PART[part], paint, chart, prio, rough
def charts(p, w):
    """per-corner chart coordinates in metres + chart id per triangle"""
    m = p.m; J = w.J; f = m.f; C = m.v[f]; n = len(f); uv = np.zeros((n, 3, 2)); cid = np.zeros(n, int)
    if p.chart == 'band' or 'bu' in m.at and p.chart == 'auto':
        uv = np.stack([m.at['bu'], m.at['bv']], 1)[f]; bu = uv[..., 0]; wrap = np.ptp(bu, axis=1) > .5*max(1e-6, np.ptp(m.at['bu'])); uv[..., 0] = np.where(wrap[:, None] & (bu < np.median(m.at['bu'])), bu+np.ptp(m.at['bu'])*1.02, bu)
        if 'g' in m.at: cid = (m.at['g'][f[:, 0]] > 0).astype(int)*2+(m.at['sole'][f].mean(1) > .5)
        return uv, cid
    aw = m.at['aw'][f].mean(1) > .42; lg = m.at['leg'][f].mean(1) > .28; lg &= ~aw & (C[..., 2].mean(1) < w.crotch+.01) & (m.at.get('skirt', np.zeros(len(m.v)))[f].mean(1) < .3); sg = C[..., 0].mean(1) > 0
    def cyl(M, O, d, r, i):
        d = d/np.linalg.norm(d); e = np.cross(d, [0, 1, 0]); e /= np.linalg.norm(e); g = np.cross(d, e); q = C[M]-O; a = np.arctan2(q@e, q@g); ac = np.arctan2(np.sin(a).mean(1), np.cos(a).mean(1)); a = ac[:, None]+np.angle(np.exp(1j*(a-ac[:, None]))); uv[M] = np.stack([a*r, q@d], 2); cid[M] = i
    for i, S in enumerate('LR'): cyl(aw & (sg == (S == 'L')), J['upper'+S], J['hand'+S]-J['upper'+S], .055, 1+i); cyl(lg & (sg == (S == 'L')), J['thigh'+S], J['foot'+S]-J['thigh'+S], .075, 3+i)
    if p.chart == 'hand':
        for i, S in enumerate('LR'): cyl(sg == (S == 'L'), J['hand'+S], J['fingtip'+S]-J['hand'+S], .030, i)
        return uv, cid
    r = ~aw & ~lg
    if r.any(): cyl(r, np.array([0, 0, 0.]), np.array([0, 0, 1.]), .155, 0)
    return uv, cid
def pack(boxes, N):
    """shelf packing; boxes (w,h) metres*prio -> scale and offsets in pixels"""
    lo, hi = 50, 6000; best = None
    for _ in range(26):
        s = (lo+hi)/2; pos = []; x = y = 6; sh = 0; ok = True
        order = sorted(range(len(boxes)), key=lambda i: -boxes[i][1]); P = [None]*len(boxes)
        for i in order:
            w, h = boxes[i][0]*s+8, boxes[i][1]*s+8
            if w > N-8: ok = False; break
            if x+w > N-4: x = 6; y += sh; sh = 0
            if y+h > N-4: ok = False; break
            P[i] = (x+4, y+4); x += w; sh = max(sh, h)
        if ok: lo = s; best = (s, P)
        else: hi = s
    return best
def rays(k):
    i = np.arange(k)+.5; z = i/k; r = np.sqrt(1-z*z*0.98-.0); a = i*2.39996; return np.stack([r*np.cos(a), r*np.sin(a), z*.98+.02], 1)
def occlude(v, n, bv, k=26, far=.5, near=None):
    """mean visibility and whether anything can see the point"""
    D = rays(k); D /= np.linalg.norm(D, axis=1, keepdims=True); t = np.cross(n, np.where(np.abs(n[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]])); t /= np.linalg.norm(t, axis=1, keepdims=True); b = np.cross(n, t); ao = np.zeros(len(v)); vis = np.zeros(len(v), bool); W = D[:, 2]; Ws = W.sum()
    for i in range(len(v)):
        o = Vector(v[i]+n[i]*.0025); s = 0
        for j in range(k):
            d = t[i]*D[j, 0]+b[i]*D[j, 1]+n[i]*D[j, 2]; h = bv.ray_cast(o, Vector(d), far)
            if h[0] is None: s += W[j]; vis[i] = True
            else: s += W[j]*min(1, h[3]/far)**.7*.75
        ao[i] = s/Ws
    return ao, vis
def to_bl(m, uvc=None):
    me = bpy.data.meshes.new('x'); me.from_pydata(m.v.tolist(), [], m.f.tolist())
    if uvc is not None: l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', uvc.reshape(-1).astype('f4'))
    o = bpy.data.objects.new('x', me); bpy.context.collection.objects.link(o); return o
def decimate(o, tris):
    n = len(o.data.polygons); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, tris/n); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = ev.to_mesh(); q.calc_loop_triangles(); nv = len(q.vertices); v = np.empty(nv*3, 'f4'); q.vertices.foreach_get('co', v); t = np.empty(len(q.loop_triangles)*3, 'i4'); q.loop_triangles.foreach_get('vertices', t); tl = np.empty(len(q.loop_triangles)*3, 'i4'); q.loop_triangles.foreach_get('loops', tl); uv = np.empty(len(q.loops)*2, 'f4'); q.uv_layers[0].data.foreach_get('uv', uv); ev.to_mesh_clear(); o.modifiers.remove(md); return v.reshape(-1, 3).astype(float), t.reshape(-1, 3), uv.reshape(-1, 2)[tl].reshape(-1, 3, 2)
def weld(v, f, uvc, key=None):
    """corners -> unique (vertex, uv)"""
    k = np.concatenate([f.reshape(-1, 1).astype(np.int64), np.round(uvc.reshape(-1, 2)*8192).astype(np.int64)], 1); u, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); return f.reshape(-1)[i], uvc.reshape(-1, 2)[i], inv.reshape(-1, 3)
def skirt_weights(m, w, z0=None):
    """anything hanging below the hips follows 12 cloth bones instead of the legs: 6 round x (upper, lower)"""
    W = np.concatenate([m.at['w'], np.zeros((len(m.v), 12))], 1); sk = m.at.get('skirt')
    if m.at.get('hang') is not None: g = m.at['hang']*(m.at.get('aw', np.zeros(len(m.v))) < .1)*(m.v[:, 2] < w.hip+.08); sk = g if sk is None else np.maximum(sk, g)
    if sk is None: return W
    zt = w.hip+.02; zk = w.J['shinL'][2]; z = m.v[:, 2]; a = np.arctan2(m.v[:, 0], -m.v[:, 1]) % TAU; k = np.clip(sk, 0, 1)*sstep(zt+.05, zt-.10, z); lo = sstep(zk+.14, zk-.10, z); s = a/TAU*6; i = np.floor(s).astype(int); t = s-i; t = t*t*(3-2*t); r = np.arange(len(z)); base = W[:, :24]*(1-k)[:, None]; B = B_.D['bones']
    H = np.zeros((len(z), 36)); H[:, B.index('pelvis')] = 1; W = np.where((sk > .01)[:, None], np.concatenate([base, np.zeros((len(z), 12))], 1), W)
    leg = [B.index(b+S) for S in 'LR' for b in ('thigh', 'shin', 'foot', 'toe')]; q = W[:, leg].sum(1)*(sk > .01); W[:, leg] *= (sk <= .01)[:, None]; W[:, B.index('pelvis')] += q
    for j, c in ((i % 6, 1-t), ((i+1) % 6, t)): W[r, 24+j] += k*c*(1-lo); W[r, 30+j] += k*c*lo
    return W
def assemble(w, pieces, N=1024, tris=(5200, 1900, 620, 190), hands=True):
    J = w.J
    # visibility first, on everything together
    for p in pieces: p.m.at.setdefault('aw', np.zeros(len(p.m.v))); p.m.at.setdefault('leg', np.zeros(len(p.m.v)))
    allm = Mesh(np.concatenate([p.m.v for p in pieces]), np.concatenate([p.m.f+o for p, o in zip(pieces, np.cumsum([0]+[len(p.m.v) for p in pieces[:-1]]))])); bv = BVHTree.FromPolygons(allm.v.tolist(), allm.f.tolist())
    for p in pieces:
        n = p.m.normals(3); 
        if p.paint.get('puff'): pass
        ao, vis = occlude(p.m.v, n, bv, 26 if len(p.m.v) < 14000 else 18); 
        if p.paint.get('under'): k = vis[p.m.f].any(1); nb = np.zeros(len(p.m.v), bool); nb[p.m.f[k].ravel()] = True; k = nb[p.m.f].any(1); p.m.at['ao'] = ao; p.m.keep(k)
        elif p.part == 0:
            # gone wherever something lies close over it; what is left ducks under the edge
            cov = np.array([bv.ray_cast(Vector(a+b*.0012), Vector(b), .06)[0] is not None or bv.ray_cast(Vector(a-b*.0012), Vector(-b), .016)[0] is not None for a, b in zip(p.m.v, n)]); k = vis[p.m.f].any(1) & ~cov[p.m.f].all(1); lone = cov[p.m.f].sum(1) >= 2; fc = p.m.v[p.m.f].mean(1); fn = p.m.fn(); fn = fn/np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9); mid = np.array([bv.ray_cast(Vector(a+b*.0012), Vector(b), .06)[0] is not None or bv.ray_cast(Vector(a-b*.0012), Vector(-b), .016)[0] is not None for a, b in zip(fc, fn)]); k &= ~((lone | (np.abs(fc[:, 2]-J['upperL'][2]+.06) < .16) & (cov[p.m.f].any(1)) & (np.abs(fc[:, 0]) > .09)) & mid); p.m.v = p.m.v-n*(cov*.011)[:, None]; p.m.at['ao'] = ao; p.m.keep(k)
        else:
            p.m.at['ao'] = ao
            if p.part == 3: # trousers and skirts slip in under whatever hangs over them
                cv = np.array([bv.ray_cast(Vector(a+b*.0015), Vector(b), .05)[0] is not None for a, b in zip(p.m.v, n)])*sstep(w.crotch-.12, w.crotch-.02, p.m.v[:, 2]); p.m.v = p.m.v-n*(cv*.012)[:, None]
    pieces = [p for p in pieces if len(p.m.f)]
    boxes, refs, UV = [], [], []
    for p in pieces:
        uv, cid = charts(p, w); UV.append(uv); 
        for c in np.unique(cid): M = cid == c; lo, hi = uv[M].reshape(-1, 2).min(0), uv[M].reshape(-1, 2).max(0); boxes.append((hi-lo)*p.prio); refs.append((p, uv, M, lo))
    sc, pos = pack(boxes, N)
    for (p, uv, M, lo), (x, y) in zip(refs, pos): uv[M] = ((uv[M]-lo)*p.prio*sc+np.array([x, y]))/N
    # hi mesh with everything on it
    H = {k: [] for k in ('v', 'n', 'w', 'ao', 'part', 'rough')}; F = []; o = 0; tex = np.zeros((N, N, 3)); rough = np.full((N, N), .85); cov = np.zeros((N, N), bool); hn = np.zeros((N, N, 3)); aot = np.ones((N, N)); pmap = np.full((N, N), -1)
    for p, uvc in zip(pieces, UV):
        m = p.m
        if p.part in (2, 4, 6) or p.paint.get('hang'): m.at['hang'] = np.ones(len(m.v))
        vi, uu, ff = weld(m.v, m.f, uvc); n = m.normals(); n = n*.35+m.normals(4)*.65 if p.part == 3 and 'skirt' not in m.at else n; n = n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); W = skirt_weights(m, w); at = {k: a[vi] for k, a in m.at.items() if a.ndim == 1}; ps, c = raster(uu, ff, np.concatenate([m.v[vi], n[vi], m.at['ao'][vi][:, None], *[a[:, None] for a in at.values()]], 1), N); ctx = {k: ps[..., 7+i] for i, k in enumerate(at)}; ctx['pos'] = ps[..., :3]; nn = ps[..., 3:6]; nn = nn/np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-6); P2 = ctx['pos'][c]; sub = {k: (a[c]) for k, a in ctx.items()}; sub['n'] = nn[c]; col, dn, rg = paint(p.paint, sub, w); pad = (np.abs(ps[..., 3:6]).sum(2) > 0) & ~cov
        pmap[c] = p.part; full = np.zeros((N, N, 7)); dn = -1e3*0+dn; full[c] = np.concatenate([col, dn, np.broadcast_to(rg, (len(P2),))[:, None]], 1); a, cc = full, c.copy()
        for _ in range(5):
            A = np.zeros_like(a); q = np.zeros((N, N))
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)): r = np.roll(cc, (dy, dx), (0, 1)); A += np.roll(a, (dy, dx), (0, 1))*r[..., None]; q += r
            z = ~cc & (q > 0); a[z] = A[z]/q[z][:, None]; cc |= z
        z = cc & ~cov; tex[z] = a[z][:, :3]; hn[z] = (nn*(0 if p.part == 0 else 1)+a[..., 3:6])[z]; rough[z] = a[z][:, 6]; aot[z] = np.where(pad, ps[..., 6], 1)[z]; cov |= z
        H['v'].append(m.v); H['n'].append(n); H['w'].append(W); H['ao'].append(m.at['ao']); H['part'].append(np.full(len(m.v), p.part)); H['rough'].append(np.zeros(len(m.v))); F.append(m.f+o); o += len(m.v)
    H = {k: np.concatenate(a) for k, a in H.items()}; F = np.concatenate(F); uvc = np.concatenate(UV); parts = np.concatenate([np.full(len(p.m.f), p.part) for p in pieces]); hm = Mesh(H['v'], F); bvh = BVHTree.FromPolygons(hm.v.tolist(), hm.f.tolist()); out = []
    ob = to_bl(hm, uvc); me = ob.data
    # seams stay put when the mesh is thinned
    lu = np.round(uvc.reshape(-1, 2)*8192).astype(np.int64); ek = {}; se = np.zeros(len(me.edges), bool); ev = np.empty(len(me.edges)*2, 'i4'); me.edges.foreach_get('vertices', ev); ev = np.sort(ev.reshape(-1, 2), 1); emap = {tuple(e): i for i, e in enumerate(ev.tolist())}; fl = F.tolist(); L3 = lu.reshape(-1, 3, 2).tolist()
    for t, (tri, q) in enumerate(zip(fl, L3)):
        for a in range(3):
            i, j = tri[a], tri[(a+1) % 3]; k = (i, j) if i < j else (j, i); u = (q[a], q[(a+1) % 3]) if i < j else (q[(a+1) % 3], q[a])
            if k in ek:
                if ek[k] != u: se[emap[k]] = True
            else: ek[k] = u
    me.edges.foreach_set('use_seam', se)
    for lod, T in enumerate(tris):
        v, f, uu = decimate(ob, T); fc = v[f].mean(1); hit = np.array([bvh.find_nearest(Vector(c))[2] for c in fc]); fp = parts[hit]; q = np.stack([pmap[np.clip((((uu*b[None, :, None]).sum(1))[:, 1]*N).astype(int), 0, N-1), np.clip((((uu*b[None, :, None]).sum(1))[:, 0]*N).astype(int), 0, N-1)] for b in np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]])/np.array([[3.], [6.], [6.], [6.]])], 1); fp = np.where(q[:, 0] >= 0, q[:, 0], np.where(q.max(1) >= 0, q.max(1), fp)); vi, uvv, ff = weld(v, f, uu); vv = v[vi]; pt = np.zeros(len(vi)); pt[ff.ravel()] = np.repeat(fp, 3); wt = np.zeros((len(vi), 36)); nr = np.zeros((len(vi), 3)); geo = Mesh(v, f).normals()[vi]
        per = {k: BVHTree.FromPolygons(H['v'].tolist(), F[parts == k].tolist()) for k in np.unique(parts)}; ids = {k: np.where(parts == k)[0] for k in per}; aov = np.zeros(len(vi))
        for i in range(len(vi)):
            q = per[int(pt[i])].find_nearest(Vector(vv[i])); t = F[ids[int(pt[i])][q[2]]]; d = np.linalg.norm(H['v'][t]-vv[i], axis=1); b = 1/(d+1e-4)**2; b /= b.sum(); wt[i] = b@H['w'][t]; nr[i] = b@H['n'][t]; aov[i] = b@H['ao'][t]
        gn = geo*.35+nr if lod == 0 else nr; gn /= np.maximum(np.linalg.norm(gn, axis=1, keepdims=True), 1e-6); out.append(dict(v=vv, n=gn, uv=uvv, w=wt, part=pt, ao=aov, f=ff))
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    # tangent space of LOD0
    L = out[0]; e1 = L['v'][L['f'][:, 1]]-L['v'][L['f'][:, 0]]; e2 = L['v'][L['f'][:, 2]]-L['v'][L['f'][:, 0]]; d1 = L['uv'][L['f'][:, 1]]-L['uv'][L['f'][:, 0]]; d2 = L['uv'][L['f'][:, 2]]-L['uv'][L['f'][:, 0]]; r = d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0]; r = np.where(np.abs(r) < 1e-12, 1e-12, r); tg = (e1*d2[:, 1:]-e2*d1[:, 1:])/r[:, None]; bt = (e2*d1[:, :1]-e1*d2[:, :1])/r[:, None]; TT = np.zeros_like(L['v']); BB = TT.copy()
    ln = lambda x: x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)
    [np.add.at(TT, L['f'][:, k], ln(tg)) for k in range(3)]; [np.add.at(BB, L['f'][:, k], ln(bt)) for k in range(3)]
    q, c = raster(L['uv'], L['f'], np.concatenate([L['n'], ln(TT), ln(BB)], 1), N); nb, tb, bb = ln(q[..., :3]), q[..., 3:6], q[..., 6:9]; tb = ln(tb-nb*(tb*nb).sum(2, keepdims=True)); bb = ln(bb-nb*(bb*nb).sum(2, keepdims=True)); hh = ln(hn); tn = np.stack([(hh*tb).sum(2), (hh*bb).sum(2)], 2); tn = np.where((c & cov & (np.abs(hn).sum(2) > 0))[..., None], tn, 0); tn = np.clip(tn, -.85, .85)
    return dict(lods=out, albedo=np.clip(tex, 0, 1), nrm=np.concatenate([tn*.5+.5, aot[..., None], rough[..., None]], 2), J=J)
# ---- paint: colour (relative to the tint), extra normal, roughness, all from the 3D point on the cloth
def lines(x, p, w): d = np.abs((x/p+.5) % 1-.5)*p; return np.clip(1.5-d/w, 0, 1)
def paint(P, c, w):
    p = c['pos']; X, Y, Z = p.T; n = len(p); k = P.get('kind', 'plain'); J = w.J; ang = np.arctan2(X, -Y); front = Y < J['neck'][1]-.0; dn = np.zeros((n, 3)); rg = np.full(n, P.get('rough', .85)); big = fbm(p*7, 3, 2); fine = noise3(p*420, 3); col = np.ones((n, 3))*(P.get('col') or (1, 1, 1)); arm = c.get('aw', np.zeros(n)) > .42
    if k == 'skin':
        t = fbm(p*55, 3, 4); col *= (1+(t-.5)*.12+(fine-.5)*.06)[:, None]; kn = np.exp(-((Z-J['shinL'][2])/.04)**2)*(~arm)+np.exp(-((c.get('arm', 0*X)-1)/.16)**2)*arm*.8; hn = sstep(2.1, 2.5, c.get('arm', 0*X)); col *= 1-(kn*.10+hn*.05)[:, None]*np.array([.4, 1, 1]); col = np.where((c.get('nail', 0*X) > .5)[:, None], col*np.array([1.06, 1.0, .98])+.03, col); return np.clip(col, 0, 1), dn, np.full(n, .52)
    col *= (.90+.16*big+.06*(fine-.5))[:, None]
    s = np.where(arm, c.get('arm', 0*X)*.27, 0); u = np.where(arm, np.arctan2(p[:, 1]-J['upperL'][1], np.abs(X)-J['foreL'][0])*.05, ang*.155); v = np.where(arm, s, Z)
    if k == 'denim': tw = np.sin((u*.8+v)*2*np.pi/.0022); wear_ = np.exp(-((np.abs(X)-.115)/.045)**2)*sstep(J['shinL'][2]-.12, J['hipz'] if 'hipz' in J else J['thighL'][2]-.12, Z)*(Y < 0); col *= (.90+.10*tw*.6+.34*wear_*(.6+.8*big))[:, None]
    elif k == 'knit': r = np.abs(np.sin(u*np.pi/.0075)); q = np.sin(v*2*np.pi/.008+r*2.2); col *= (.80+.16*r+.06*q)[:, None]; dn += c['n']*0; a = np.cos(u*2*np.pi/.0075); dn[:, 0] += np.cos(ang)*a*.22; dn[:, 1] += np.sin(ang)*a*.22; dn[:, 2] += q*.12
    elif k == 'rib': a = np.sin(u*2*np.pi/.008); col *= (.88+.10*a)[:, None]; dn[:, 0] += np.cos(ang)*a*.3; dn[:, 1] += np.sin(ang)*a*.3
    elif k == 'stripe': a = lines(v, P.get('p', .034), P.get('lw', P.get('w', .008))); c2 = np.array(P.get('c2', (.12, .16, .30))); col = col*(1-a[:, None])+c2*a[:, None]*(.9+.2*big)[:, None]
    elif k == 'vstripe': a = lines(u, P.get('p', .016), P.get('lw', P.get('w', .0016))); c2 = np.array(P.get('c2', (.35, .45, .65))); col = col*(1-a[:, None])+c2*a[:, None]
    elif k == 'check': q = P.get('p', .05); a = lines(u, q, q*.26)*.5+lines(v, q, q*.26)*.5; b = lines(u+q*.5, q, q*.04)+lines(v+q*.5, q, q*.04); c2 = np.array(P.get('c2', (.3, .3, .35))); c3 = np.array(P.get('c3', (.8, .7, .5))); col = col*(1-a[:, None]*.85)+c2*a[:, None]*.85; b = np.clip(b, 0, 1)[:, None]*.6; col = col*(1-b)+c3*b
    elif k in ('floral', 'yukata'):
        q = P.get('p', .085); g = np.stack([u, v], 1)/q; best = np.full(n, 9.); an = np.zeros(n); idn = np.zeros(n)
        for i in range(-1, 2):
            for j in range(-1, 2): ce = np.floor(g)+[i, j]; h = np.stack([noise3(np.concatenate([ce*3.7+17*m, ce[:, :1]*0+.5], 1)*1.31, 5+m) for m in range(3)], 1); d = g-(ce+.5+(h[:, :2]-.5)*.9); r = np.hypot(*d.T)/(.24+.34*h[:, 2]); m = r < best; best = np.where(m, r, best); an = np.where(m, np.arctan2(d[:, 1], d[:, 0])+h[:, 0]*6, an); idn = np.where(m, h[:, 2], idn)
        pet = .62+.38*np.abs(np.cos(an*2.5)); fl = sstep(1.0, .86, best/pet); ce = sstep(.24, .18, best); vein = np.abs(np.sin(an*2.5))*.25; c2 = np.array(P.get('c2', (.9, .3, .3))); c3 = np.array(P.get('c3', (.95, .8, .35))); cc = c2*(1-idn[:, None]*.5)+np.array(P.get('c4', c2))*idn[:, None]*.5; col = col*(1-fl[:, None])+cc*(1-vein)[:, None]*fl[:, None]; col = col*(1-ce[:, None])+c3*ce[:, None]
        lf = sstep(.52, .60, fbm(np.stack([u, v, 0*u], 1)*55, 2, 8))*sstep(1.1, 1.3, best)*(k == 'floral'); col = col*(1-lf[:, None]*.6)+np.array(P.get('leaf', (.25, .42, .25)))*lf[:, None]*.6
    elif k == 'waves': q = P.get('p', .06); row = np.floor(v/(q*.5)); x = (u/q+.5*(row % 2)) % 1-.5; y = (v/(q*.5)) % 1; r = np.hypot(x*2, y*1.); a = np.clip(1.4-np.abs((r*3) % 1-.5)*6, 0, 1)*(r < 1); c2 = np.array(P.get('c2', (.85, .88, .92))); col = col*(1-a[:, None]*.8)+c2*a[:, None]*.8
    elif k == 'nordic': # knitted yoke bands
        q = .009; iu = np.floor(u/q); iv = np.floor(v/q); r = J['neck'][2]-Z; yo = ((np.where(arm, s, r) > .055) & (np.where(arm, s, r) < (.20 if True else 0))); f = (np.abs((iu % 12)-6)+np.abs((iv % 12)-6)); a = ((f == 5) | (f == 2) | (f == 0) | ((iv % 12 == 0) & (iu % 2 == 0)))*yo; a = np.maximum(a*1., ((iu+iv) % 6 == 0)*(~yo)*(iv % 3 == 0)*.8); c2 = np.array(P.get('c2', (.9, .88, .84))); a = np.clip(a, 0, 1)[:, None]*1.; col = col*(1-a)+c2*a; e = np.abs(np.sin(u*np.pi/.0045)); col *= (.86+.14*e)[:, None]
    elif k == 'puffer': # down channels
        q = P.get('p', .07); y = (np.where(arm, s, Z)/q) % 1; a = np.cos(y*TAU); seam = np.exp(-((np.minimum(y, 1-y))/.045)**2); d = np.sin(y*TAU)*.55; dn[:, 2] += np.where(arm, 0, d); dn[:, 2] += np.where(arm, -d*.8, 0); cr = noise3(np.stack([u*110, v*24, 0*u], 1), 12)-.5; dn += c['n'][:, [1, 0, 2]]*cr[:, None]*seam[:, None]*1.4; col *= (1-.34*seam)[:, None]; rg[:] = P.get('rough', .42)
    elif k == 'quilt': q = .06; a = np.maximum(lines(u+v, q, .003), lines(u-v, q, .003)); col *= (1-.35*a)[:, None]; dn[:, 2] += np.cos((v)/q*TAU)*.12
    elif k == 'straw': a = np.sin(c.get('bv', Z)*TAU/.006)*np.sin(c.get('bu', X)*TAU/.012); col *= (.86+.18*a)[:, None]
    elif k == 'tartan': q = .09; 
    if P.get('fold_ao'): pass
    # the small folds a coarse cloth simulation misses: bunched at ankle and wrist, fanning from knee, elbow and hip
    if P.get('wr', 1.) and k not in ('puffer', 'quilt', 'straw') and P.get('part_ok', True) and not P.get('solecol') is not None:
        L = np.where(arm, c.get('arm', 0*X), c.get('leg', 0*X)*(Z < w.crotch+.06)); lim = L > .02; mk = np.where(lim, .30+.95*np.exp(-((L-1)/.17)**2)+1.0*sstep(1.45, 1.88, L)+.6*np.exp(-(L/.2)**2), .34)*np.where(c.get('skirt', 0*X) > .3, .15, 1)*P.get('wr', 1.); ax = np.array([26., 26., 26.])*np.where(arm, 1, 1)[:, None]
        al = np.where(arm, np.abs(X)*.25-Z, Z); qv = np.stack([X*11+al*7*np.sign(X), Y*11, al*np.where(lim, 38, 20)], 1); f0 = lambda q: 1-np.abs(2*(.72*noise3(q, 31)+.28*noise3(q*2.3, 32))-1); h0 = f0(qv); e = .06; g = np.stack([(f0(qv+np.eye(3)[i]*e)-h0)/e*(11, 11, 34)[i] for i in range(3)], 1); dn -= g*(mk*.0125)[:, None]*(k != 'knit'); col *= (1-(1-h0)*mk*.10)[:, None]
    # seams, plackets, pockets, buttons
    line = np.zeros(n); F = front & ~arm
    if P.get('placket') is not None: z0, z1 = P['placket']; x0 = P.get('px', .0); e = np.exp(-((X-x0-.016)/.0016)**2)*(Z > z0)*(Z < z1)*F; line = np.maximum(line, e); dn[:, 0] += (np.exp(-((X-x0-.018)/.003)**2)*.5)*(Z > z0)*(Z < z1)*F
    if P.get('buttons') is not None:
        z0, z1, nb, xs, r = P['buttons']; zz = np.linspace(z0, z1, nb)
        for xb in np.atleast_1d(xs):
            for zb in zz: d = np.hypot(X-xb, Z-zb)*1.; m = (d < r) & F; col[m] = np.array(P.get('bcol', (.12, .10, .09))); rg[m] = .35; line = np.maximum(line, np.exp(-((d-r*1.12)/.0012)**2)*F*.8); dn[m, 0] += (X[m]-xb)/r*.5; dn[m, 2] += (Z[m]-zb)/r*.5
    if P.get('zip') is not None: z0, z1 = P['zip']; m = (np.abs(X) < .0045) & (Z > z0) & (Z < z1) & F; col[m] = np.array([.55, .55, .56])*(.7+.3*np.sin(Z[m]*TAU/.004))[:, None] if not P.get('zipdark') else .08; rg[m] = .3; line = np.maximum(line, np.exp(-((np.abs(X)-.010)/.0018)**2)*(Z > z0)*(Z < z1)*F*.6)
    for (x0, z0, wd, ht) in P.get('pockets', []): # outlined patch or slanted welt
        for sg in (1, -1):
            dx, dz = np.abs(X*sg-x0)-wd/2, np.abs(Z-z0)-ht/2; d = np.maximum(dx, dz); line = np.maximum(line, np.exp(-(d/.0016)**2)*F); line = np.maximum(line, np.exp(-((d+.007)/.0009)**2)*F*.35)
    for z0 in P.get('hem', []): line = np.maximum(line, np.exp(-((Z-z0)/.0012)**2)*(~arm)*.5)
    if P.get('cuff'): line = np.maximum(line, np.exp(-((c['arm']-P['cuff'])/.006)**2)*arm*.8)
    if P.get('sideseam', True) and 'aw' in c: a = np.exp(-((np.abs(ang)-np.pi/2)/.010)**2)*(~arm)*.30; line = np.maximum(line, a)
    if P.get('fly'): line = np.maximum(line, np.exp(-((X-.022)/.0015)**2)*(Z > w.crotch+.02)*F*.7); line = np.maximum(line, np.exp(-((np.abs(X)-.115+(Z-w.waist+.05)*.45)/.0015)**2)*(Z > w.waist-.19)*(Z < w.waist-.06)*F*.7); bk = ~front; dx, dz = np.abs(np.abs(X)-.075)-.055, np.abs(Z-(w.waist-.165))-.065; line = np.maximum(line, np.exp(-(np.maximum(dx, dz)/.0016)**2)*bk*.6)
    if P.get('wrap'): # left front over right
        e = X-P['wrap'](Z); line = np.maximum(line, np.exp(-(e/.0016)**2)*F); col *= (1-.28*np.exp(-np.maximum(-e, 0)/.012)*(e < 0)*F)[:, None]
    if P.get('dirt'): col *= (1-P['dirt']*sstep(.30, .02, Z)*(.4+.9*big))[:, None]
    if P.get('bandcol'): 
        for z0, z1, bc in P['bandcol']: m = (Z > z0) & (Z < z1) & (~arm if not P.get('bandarm') else True); col[m] = np.array(bc)*(.9+.2*big[m])[:, None]
    if 'sole' in c and P.get('solecol') is not None: m = c['sole'] > .5; col[m] = np.array(P['solecol'])*(.85+.2*big[m])[:, None]*(1-.35*sstep(-.0, -.02, Z[m]))[:, None]; rg[m] = .8
    if 'u' in c and P.get('laces'): uu = c['u']; m = (c['sole'] < .5) & (uu > .40) & (uu < .68) & (np.abs(c['bv']-.06) < .017) & ((uu*30) % 1 < .5); col[m] = np.array(P['laces'])
    col *= (1-.42*np.clip(line, 0, 1))[:, None]; return np.clip(col, 0, 1), dn, rg
