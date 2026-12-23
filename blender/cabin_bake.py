"""Light transfer per vertex (six lobes of outside light, instrument glow, dome lamp, creases), light version, compact GLB."""
import bpy, os, json, math, struct, time, numpy as np
import cabin_kit as K, cabin as M
from mathutils import kdtree
nrm = K.nrm
LOBES = nrm(np.array([(.62, 0, .78), (.86, .46, .16), (.86, -.46, .16), (-.12, .95, .28), (-.12, -.95, .28), (-.95, 0, .30)], float)); SHARP = 5.
def merged(k):
    P = [p for p in k.parts if p['mat'] != 'glass']; o = np.cumsum([0]+[len(p['V']) for p in P]); V = np.concatenate([p['V'] for p in P]); N = np.concatenate([p['N'] for p in P]); T = np.concatenate([p['T']+a for p, a in zip(P, o)]); C = np.concatenate([np.tile(p['col'], (len(p['V']), 1)) for p in P]); E = np.zeros((len(V), 3))
    for p, a in zip(P, o):
        s = slice(a, a+len(p['V']))
        if p['mat'] in ('dial', 'screen'): E[s, 0] = .5 if p['mat'] == 'dial' else 1.6
        if p['mat'] == 'satin' and p['col'][0] > .6: E[s, 1] = 3.
        if p['mat'] in ('chrome', 'alu', 'mirror'): C[s] = np.minimum(C[s]*.7, .5)
        if p['mat'] in ('dial', 'screen', 'print', 'warn'): C[s] = .02
    return P, o, V, N, T, C, E
def bake(cid, c, B, k):
    import cabin_render as R
    t = time.time(); P, off, V, N, T, C, E = merged(k); me = bpy.data.meshes.new('bk'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(T)*3); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T)*3, 3, dtype=np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.normals_split_custom_set_from_vertices(N.tolist())
    for n, q in (('tint', C), ('emit', E)): a = me.color_attributes.new(n, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([q, np.ones((len(q), 1))], 1).ravel())
    m = bpy.data.materials.new('bk'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); e = nt.nodes.new('ShaderNodeEmission'); ad = nt.nodes.new('ShaderNodeAddShader'); o_ = nt.nodes.new('ShaderNodeOutputMaterial'); a1 = nt.nodes.new('ShaderNodeAttribute'); a1.attribute_name = 'tint'; a2 = nt.nodes.new('ShaderNodeAttribute'); a2.attribute_name = 'emit'; nt.links.new(a1.outputs[0], d.inputs[0]); nt.links.new(a2.outputs[0], e.inputs[0]); nt.links.new(d.outputs[0], ad.inputs[0]); nt.links.new(e.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], o_.inputs[0]); me.materials.append(m)
    ob = bpy.data.objects.new('bk', me); s = bpy.context.scene; s.collection.objects.link(ob); ca = me.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ca; sk = R.shellobj(B, c); hid = [o for o in s.objects if o not in (ob, sk)]
    for o in hid: o.hide_render = True
    s = R.cycles(160); s.cycles.max_bounces = 8; s.cycles.diffuse_bounces = 4; w = bpy.data.worlds.new('lobes'); s.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; geo = nt.nodes.new('ShaderNodeTexCoord'); L = nt.links.new
    def mth(op, x, y=None):
        q = nt.nodes.new('ShaderNodeMath'); q.operation = op
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L(v, q.inputs[i])
        return q.outputs[0]
    W = []
    for l in LOBES: d_ = nt.nodes.new('ShaderNodeVectorMath'); d_.operation = 'DOT_PRODUCT'; L(geo.outputs['Generated'], d_.inputs[0]); d_.inputs[1].default_value = l; W.append(mth('EXPONENT', mth('MULTIPLY', d_.outputs['Value'], SHARP)))
    tot = W[0]
    for q in W[1:]: tot = mth('ADD', tot, q)
    cc = nt.nodes.new('ShaderNodeCombineColor'); L(cc.outputs[0], bg.inputs[0]); s.render.bake.target = 'VERTEX_COLORS'; s.render.bake.use_pass_color = False; s.render.bake.use_pass_direct = True; s.render.bake.use_pass_indirect = True; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; res = []; em = e.inputs[1]; n = len(V)
    def go(kind): bpy.ops.object.bake(type=kind, target='VERTEX_COLORS'); q = np.empty(n*4, np.float32); ca.data.foreach_get('color', q); res.append(q.reshape(-1, 4)[:, :3].copy())
    M.gpu(True)
    try:
        em.default_value = 0
        for g in (0, 3):
            for i in range(3): L(mth('DIVIDE', W[g+i], tot), cc.inputs[i])
            go('DIFFUSE')
        for l in list(cc.inputs[0].links)+list(cc.inputs[1].links)+list(cc.inputs[2].links): nt.links.remove(l)
        for i in range(3): cc.inputs[i].default_value = 0
        em.default_value = 1; go('DIFFUSE'); w.light_settings.distance = .10; s.cycles.samples = 64; go('AO')
    finally: M.gpu(False)
    b = np.concatenate([res[0], res[1], res[2][:, :2], res[3][:, :1]], 1); b = np.nan_to_num(b); print('bake', round(time.time()-t, 1), 's  max', b.max(0).round(3), 'mean', b.mean(0).round(3))
    # noise: average coincident vertices that face the same way, then one pass over the edges
    key = np.round(V/2e-4).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); od = np.argsort(inv, kind='stable'); cut = np.nonzero(np.diff(inv[od]))[0]+1; out = b.copy()
    for g in np.split(od, cut):
        if 1 < len(g) < 40: w_ = np.clip(N[g]@N[g].T, 0, 1)**2; w_ += np.eye(len(g))*1e-3; out[g] = w_@b[g]/w_.sum(1)[:, None]
    ed = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    bad = out[:, 8] < .035   # points buried in a neighbouring part take the light of their visible neighbours
    for _ in range(4):
        acc = np.zeros_like(out); wt = np.zeros(len(V))
        for x, y in ((0, 1), (1, 0)): m_ = bad[ed[:, x]] & ~bad[ed[:, y]]; np.add.at(acc, ed[m_, x], out[ed[m_, y]]); np.add.at(wt, ed[m_, x], 1.)
        f_ = wt > 0; out[f_] = acc[f_]/wt[f_, None]*.8; bad = bad & ~f_
        if not f_.any(): break
    for _ in range(2):
        acc = out*2; wt = np.full(len(V), 2.); w_ = np.clip((N[ed[:, 0]]*N[ed[:, 1]]).sum(1), 0, 1)**4*np.exp(-np.linalg.norm(V[ed[:, 0]]-V[ed[:, 1]], axis=1)/.03)
        for x, y in ((0, 1), (1, 0)): np.add.at(acc, ed[:, x], out[ed[:, y]]*w_[:, None]); np.add.at(wt, ed[:, x], w_)
        out = acc/wt[:, None]
    for o in hid: o.hide_render = False
    bpy.data.objects.remove(ob); bpy.data.objects.remove(sk); np.savez_compressed(f'{M.SCR}/{cid}_bake.npz', b=out.astype(np.float32), n=len(V)); return P, off, out
def thin(items, err=.00022, nw=.006, bw=.010, lock=True, keep=0):
    """items: [(V, T, N, B)] -> new triangle lists. err metres; normals and baked light count as error too, so nothing visible moves"""
    import subprocess, tempfile; big = [i for i, q in enumerate(items) if len(q[1]) > 40]; o = [np.int32(len(big)).tobytes()]
    for i in big:
        V, T, N, B = items[i]; w = np.array([nw]*3+[bw]*B.shape[1], np.float32); A_ = np.concatenate([N, np.sqrt(np.clip(B, 0, 1))], 1).astype(np.float32); V = V-V.mean(0); o += [np.array([len(V), len(T), len(w), int(lock), int(keep*1000)], np.int32).tobytes(), np.float32(err).tobytes(), w.tobytes(), V.astype(np.float32).tobytes(), A_.tobytes(), T.astype(np.uint32).tobytes()]
    a, b = [os.path.join(tempfile.gettempdir(), f'cabin_thin_{os.getpid()}.{e}') for e in ('in', 'out')]; open(a, 'wb').write(b''.join(o)); subprocess.run(['node', os.path.join(M.HERE, 'cabin_thin.mjs'), a, b], check=True); r = np.fromfile(b, np.uint32); os.remove(a); os.remove(b); out = [q[1] for q in items]; k = 0
    for i in big: n = int(r[k]); out[i] = r[k+1:k+1+n*3].reshape(-1, 3).astype(int); k += 1+n*3
    return out
def light(P, off, bk, target=8000):
    """coarse stand-in: big surfaces only, collapsed, attributes looked up on the full model"""
    keep = [i for i, p in enumerate(P) if p['mat'] not in ('thread', 'print', 'warn', 'needle') and not p['lo'] and np.linalg.norm(p['V'].max(0)-p['V'].min(0)) > .10 and len(p['T']) > 1]; V = []; N = []; T = []; C = []; U = []; I = []; BK = []; n = 0
    for i in keep: p = P[i]; V.append(p['V']); N.append(p['N']); T.append(p['T']+n); C.append(np.tile(p['col'], (len(p['V']), 1))); U.append(p['UV']); I.append(np.full(len(p['V']), K.MATS.index(p['mat']))); BK.append(bk[off[i]:off[i+1]]); n += len(p['V'])
    V, N, T, C, U, I, BK = [np.concatenate(q) for q in (V, N, T, C, U, I, BK)]; _, ix, inv = np.unique(np.round(V/5e-4).astype(int), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); t = inv[T]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; me = bpy.data.meshes.new('lo'); me.from_pydata(V[ix].tolist(), [], t.tolist()); me.validate(); ob = bpy.data.objects.new('lo', me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, target/len(t)); md.use_collapse_triangulate = True; dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg).to_mesh(); lv = np.array([v.co for v in e.vertices]); lt = np.array([list(p.vertices) for p in e.polygons if len(p.vertices) == 3]); bpy.data.objects.remove(ob)
    kd = kdtree.KDTree(len(V)); [kd.insert(v, i) for i, v in enumerate(V)]; kd.balance(); fn = nrm(np.cross(lv[lt[:, 1]]-lv[lt[:, 0]], lv[lt[:, 2]]-lv[lt[:, 0]])); near = [[(i, d) for _, i, d in kd.find_n(v, 10)] for v in lv]; vm = {}; out = []; F = []
    for f, t_ in zip(fn, lt):
        r = []
        for v in t_: i = max(near[v], key=lambda q: abs(N[q[0]]@f)-q[1]*12)[0]; kk = (int(v), int(i)); r.append(vm.setdefault(kk, len(vm)))
        F.append(r)
    vi = np.array(list(vm)); return dict(V=lv[vi[:, 0]], N=N[vi[:, 1]], T=np.array(F), UV=U[vi[:, 1]], C=C[vi[:, 1]], I=I[vi[:, 1]], B=BK[vi[:, 1]])
def glb(path, meshes, extra):
    """meshes: name -> dict(V,N,T,UV,C,I,B); y-up, quantised"""
    buf = bytearray(); views, acc, ms, nodes = [], [], [], []
    def put(a, comp, typ, norm=False, target=34962, mm=False):
        a = np.ascontiguousarray(a); st = a.shape[1]*a.itemsize if a.ndim == 2 else None; views.append(dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes, target=target, **({'byteStride': st} if target == 34962 else {}))); buf.extend(a.tobytes()); buf.extend(b'\0'*(-len(buf) % 4)); d = dict(bufferView=len(views)-1, componentType=comp, count=len(a) if a.ndim == 2 else a.size, type=typ); 
        if norm: d['normalized'] = True
        if mm: d['min'] = [int(x) for x in a[:, :3].min(0)]; d['max'] = [int(x) for x in a[:, :3].max(0)]
        acc.append(d); return len(acc)-1
    u8 = lambda x: (np.clip(x, 0, 1)*255+.5).astype(np.uint8); yup = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)
    for name, m in meshes.items():
        used = np.unique(m['T']); rm = np.zeros(len(m['V']), int); rm[used] = np.arange(len(used)); T = rm[m['T']]; V, N, UV, C, I, B = [m[q][used] for q in ('V', 'N', 'UV', 'C', 'I', 'B')]; V = yup(V); N = yup(N); c = (V.min(0)+V.max(0))/2; h = float(np.abs(V-c).max())+1e-6; q = np.zeros((len(V), 4), np.int16); q[:, :3] = np.round((V-c)/h*32767); nn = np.zeros((len(V), 4), np.int8); nn[:, :3] = np.round(nrm(N)*127); at = {}
        at['POSITION'] = put(q, 5122, 'VEC3', True, mm=True); at['NORMAL'] = put(nn, 5120, 'VEC3', True); at['TEXCOORD_0'] = put(np.round(np.clip(UV/4, -1, 1)*32767).astype(np.int16), 5122, 'VEC2', True); at['_TINT'] = put(np.concatenate([u8(np.sqrt(C)), I[:, None].astype(np.uint8)], 1), 5121, 'VEC4', False); sB = u8(np.sqrt(np.clip(B, 0, 1)))
        at['_BAKEA'] = put(np.concatenate([sB[:, :3], u8(np.sqrt(np.clip(B[:, 6:7]*2, 0, 1)))], 1), 5121, 'VEC4', True); at['_BAKEB'] = put(np.concatenate([sB[:, 3:6], u8(B[:, 8:9])], 1), 5121, 'VEC4', True); at['_BAKEC'] = put(np.concatenate([u8(np.sqrt(np.clip(B[:, 7:8]*2, 0, 1))), 0*sB[:, :3]], 1), 5121, 'VEC4', True)
        ix = T.astype(np.uint32 if len(V) > 65535 else np.uint16).ravel(); ia = put(ix, 5125 if len(V) > 65535 else 5123, 'SCALAR', target=34963); ms.append(dict(name=name, primitives=[dict(attributes=at, indices=ia, material=0)])); nodes.append(dict(name=name, mesh=len(ms)-1, translation=[float(x) for x in c], scale=[h]*3))
    js = dict(asset=dict(version='2.0', generator='neon-drift cabin'), extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=ms, materials=[dict(name='cabin')], accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf))]); j = json.dumps(js, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 12+8+len(j)+8+len(buf))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(buf), 0x004E4942)+bytes(buf))
    json.dump(extra, open(path.replace('.glb', '.json'), 'w')); import cabin_pack; cabin_pack.pack(path, path); print('GLB', path, round(os.path.getsize(path)/1e6, 2), 'MB', {n: len(m['T']) for n, m in meshes.items()})
def windows(c, B):
    """glass areas as convex polygons on planes (three.js axes), used to decide what light and reflections can get in"""
    cb = B.cabin; dz = c.get('drop', 0); o = []; y3 = lambda P: [[round(float(p[0]), 4), round(float(p[2]-dz), 4), round(float(-p[1]), 4)] for p in P]
    for nm in ('ws', 'rw', 'dlo'):
        if getattr(cb, nm) is None: continue   # no rear window: engine cover
        P = np.asarray(getattr(cb, nm), float)
        if nm == 'dlo': o += [(nm, P), (nm, P*[1, -1, 1])]
        else: o.append((nm, P))
    out = []
    for nm, P in o:
        ce = P.mean(0); u, s, vt = np.linalg.svd(P-ce); q = (P-ce)@vt[:2].T; h = hull(q); n = 8 if nm != 'dlo' else 10
        while len(h) > n: a = [abs(np.cross(np.append(h[(i+1) % len(h)]-h[i-1], 0), np.append(h[i]-h[i-1], 0))[2]) for i in range(len(h))]; h = np.delete(h, int(np.argmin(a)), 0)
        out.append(dict(k=nm, p=y3(ce+h@vt[:2])))
    return out
def hull(P):
    P = P[np.lexsort((P[:, 1], P[:, 0]))]; cr = lambda o, a, b: (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]); r = []
    for Q in (P, P[::-1]):
        h = []
        for p in Q:
            while len(h) > 1 and cr(h[-2], h[-1], p) <= 0: h.pop()
            h.append(p)
        r += h[:-1]
    return np.array(r)
def run(cid, c, B, k, m, obs, mt, argv):
    dz = c.get('drop', 0)
    if '--bake' in argv: P, off, bk = bake(cid, c, B, k)
    else: z = np.load(f'{M.SCR}/{cid}_bake.npz'); P, off, V, *_ = merged(k); bk = z['b']; assert z['n'] == len(V), 'geometry changed: bake again'
    lo = light(P, off, bk); lo['V'] = np.clip(lo['V'], np.min([p['V'][np.unique(p['T'])].min(0) for p in P if len(p['T'])], 0), np.max([p['V'][np.unique(p['T'])].max(0) for p in P if len(p['T'])], 0))-[0, 0, dz]; n0 = sum(len(p['T']) for p in P); TT = thin([(p['V'], p['T'], p['N'], bk[off[i]:off[i+1]]) for i, p in enumerate(P)]); P = [dict(p, T=t) for p, t in zip(P, TT)]; print('thinned', n0, '->', sum(len(t) for t in TT))
    G = {}
    for i, p in enumerate(P): n = len(p['V']); G.setdefault(p['node'], []).append((p, bk[off[i]:off[i+1]]))
    for p in k.parts:
        if p['mat'] == 'glass': b = np.zeros((len(p['V']), 9)); b[:, :6] = .4; b[:, 8] = 1; G.setdefault('glass', []).append((p, b))
    for n_ in list(G):   # the mirror plate is its own node
        a = [q for q in G[n_] if q[0]['mat'] == 'mirror']
        if a: G[n_] = [q for q in G[n_] if q[0]['mat'] != 'mirror']; G.setdefault('mirror', []).extend(a)
    ms = {}
    def pack(L):
        o = np.cumsum([0]+[len(p['V']) for p, _ in L]); return dict(V=np.concatenate([p['V'] for p, _ in L])-[0, 0, dz], N=np.concatenate([p['N'] for p, _ in L]), T=np.concatenate([p['T']+a for (p, _), a in zip(L, o)]), UV=np.concatenate([p['UV'] for p, _ in L]), C=np.concatenate([np.tile(p['col'], (len(p['V']), 1)) for p, _ in L]), I=np.concatenate([np.full(len(p['V']), K.MATS.index(p['mat'])) for p, _ in L]), B=np.concatenate([b for _, b in L]))
    for n_, L in G.items(): ms[n_] = pack(L)
    ms['light'] = lo; import cabin_wells; cabin_wells.finish(cid, c, ms, K.MATS.index('void'), dz, B.cabin); y3 = lambda v, d=0.: [float(v[0]), float(v[2]-d), float(-v[1])]
    pv = {n_: {q: (y3(v, dz) if q == 'o' else y3(v) if q in ('axis', 'up') else v) for q, v in p.items()} for n_, p in k.pivots.items()}
    ex = dict(id=cid, eye=y3(m.EYE, dz), rhd=bool(m.EYE[1] < 0), pivots=pv, windows=windows(c, B), lobes=[y3(l) for l in LOBES], mats=K.MATS, layers=K.LAYERS, phys={q: list(v) for q, v in K.PHYS.items()}, meta=getattr(m, 'META', {})); M.OUT and glb(os.path.join(M.OUT, cid+'.glb'), ms, ex)
