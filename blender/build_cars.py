"""blender -b -P blender/build_cars.py -- [ids|all] [--preview] [--shots] [--views=f,r,s,...] [--clay] : builds car GLBs."""
import bpy, sys, os, json, math, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from kernel import *
import carlib, carspecs, cardetail, importlib, panels
from cardetail import *
from mathutils import Vector, Matrix, kdtree
try: import carspecs2; carspecs.CARS.update(carspecs2.CARS)
except ImportError: pass
argv = sys.argv[sys.argv.index('--')+1:]
PREV = '--preview' in argv; ids = [a for a in argv if not a.startswith('--')]; Q['prev'] = PREV
if ids == ['all'] or not ids: ids = list(carspecs.CARS)
OUT = os.path.join(HERE, '..', 'public', 'assets', 'cars'); os.makedirs(OUT, exist_ok=True)
SHOT = os.environ.get('SHOT', '/tmp'); VIEWS = next((a[8:].split(',') for a in argv if a.startswith('--views=')), ['f', 'r'])

def srgb(h):
    h = h.lstrip('#'); v = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return [((c+.055)/1.055)**2.4 if c > .04045 else c/12.92 for c in v]
def mat(name, col, rough=.5, metal=0, emit=0, alpha=1, coat=0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    I = m.node_tree.nodes['Principled BSDF'].inputs
    I['Base Color'].default_value = (*col, 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Alpha'].default_value = alpha; I['Coat Weight'].default_value = coat
    if emit: I['Emission Color'].default_value = (*col, 1); I['Emission Strength'].default_value = emit
    return m
MATS = dict(inner=((.01, .01, .012), .9), gap=((.003, .003, .004), .9), rubber=((.006, .006, .0065), .72), frit=((.004, .004, .005), .08), mask=((.008, .008, .009), .12, 0, 0, 1, .6), bowl=((.88, .89, .91), .05, 1), sidetext=((.030, .030, .031), .55), badge=((.75, .76, .78), .10, 1), redtrim=((.50, .010, .012), .3, 0, 0, 1, 1), satin=((.42, .43, .45), .22, 1), deck=((.26, .26, .275), .24, .9, 0, 1, .4), reflector=((.38, .006, .010), .10, 0, 0, 1, 1), redlens=((.42, .003, .006), .02, 0, 0, .20, 1), amblens=((.70, .20, .008), .02, 0, 0, .18, 1), bulblo=((.62, .42, .30), .06, .2, 0, 1, 1), tailrim=((.62, .10, .10), .10, 1), ambrim=((.85, .50, .16), .10, 1), glassball=((.75, .8, .85), .02, 0, 0, .30, 1), dotlens=((.85, .80, .70), .08, 0, 0, .45, .8), soot=((.012, .011, .010), .9), glass=((.012, .016, .018), .015, 0, 0, .30), trim=((.012, .012, .014), .35), under=((.008, .008, .008), .9), grille=((.016, .016, .018), .42, .6),
    lens=((.6, .65, .7), .015, 0, 0, .05), housing=((.05, .05, .058), .30, .7), drl=((.85, .93, 1), .3, 0, 5), bulb=((1, .97, .9), .1, 0, .6), bulbdim=((1, .97, .9), .1, 0, .3), tail=((.46, .012, .018), .16, .85, .02, 1, 1), brake=((.46, .010, .015), .16, .85, .02, 1, 1),
    amber=((.80, .26, .02), .16, .85, .02, 1, 1), rev=((.62, .62, .64), .14, .9, 0, 1, 1), chrome=((.78, .79, .81), .07, 1), mirror=((.85, .87, .9), .02, 1), plate=((.8, .8, .78), .4), carbon=((.016, .016, .018), .3, .2, 0, 1, 1), interior=((.020, .020, .023), .75), seat=((.03, .03, .034), .8), suede=((.014, .014, .015), .95),
    belt=((.45, .01, .015), .8), cage=((.30, .31, .33), .35, .4), gauge=((.12, .5, 1), .4, 0, 1.6), lip=((.72, .73, .75), .12, 1), lugnut=((.45, .46, .48), .25, 1), tyre=((.013, .013, .014), .82), disc=((.30, .295, .29), .30, 1), caliper=((.62, .015, .02), .35, 0, 0, 1, 1), lettering=((.60, .60, .58), .8),
    exhaust=((.50, .45, .42), .2, 1), cooler=((.32, .33, .34), .42, .9), spring=((.75, .30, .01), .4, 0, 0, 1, .5), paint2=((.012, .012, .014), .3, 0, 0, 1, 1))
def mats(c):
    M = {k: mat(k, *v) for k, v in MATS.items()}
    M['paint'] = mat('paint', srgb(c['paint']), c.get('prough', .30), c.get('pmetal', .45), coat=1); M['rim'] = mat('rim', srgb(c['rim']), .26, .85, coat=.5); M['spoke'] = mat('spoke', srgb(c['rim']), .26, .85, coat=.5)
    nt = M['paint'].node_tree; I = nt.nodes['Principled BSDF'].inputs; L_ = nt.links.new; N_ = nt.nodes.new; tc = N_('ShaderNodeTexCoord'); vo = N_('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 3200; nm = N_('ShaderNodeMixRGB'); nm.inputs[0].default_value = .14; ge = N_('ShaderNodeNewGeometry'); vm = N_('ShaderNodeVectorMath'); vm.operation = 'MULTIPLY_ADD'; vm.inputs[1].default_value = (.17, .17, .17); L_(tc.outputs['Object'], vo.inputs['Vector']); sb = N_('ShaderNodeVectorMath'); sb.operation = 'SUBTRACT'; sb.inputs[1].default_value = (.5, .5, .5); L_(vo.outputs['Color'], sb.inputs[0]); L_(sb.outputs[0], vm.inputs[0]); L_(ge.outputs['Normal'], vm.inputs[2]); nz = N_('ShaderNodeVectorMath'); nz.operation = 'NORMALIZE'; L_(vm.outputs[0], nz.inputs[0]); L_(nz.outputs[0], I['Normal'])
    ge2 = N_('ShaderNodeNewGeometry'); L_(ge2.outputs['Normal'], I['Coat Normal']); I['Coat Roughness'].default_value = .012; I['Roughness'].default_value = .38; I['Metallic'].default_value = .85; I['Base Color'].default_value = (*[v*.62 for v in srgb(c['paint'])], 1)
    for k in ('rev', 'reflector', 'redlens'):   # moulded prisms
        t_ = M[k].node_tree; n1, n2 = t_.nodes.new('ShaderNodeTexCoord'), t_.nodes.new('ShaderNodeTexVoronoi'); n2.feature = 'F1'; n2.distance = 'CHEBYCHEV'; n2.inputs['Scale'].default_value = 230; n2.inputs['Randomness'].default_value = 0; n3 = t_.nodes.new('ShaderNodeBump'); n3.inputs['Strength'].default_value = .5; n3.inputs['Distance'].default_value = .002; t_.links.new(n1.outputs['Object'], n2.inputs['Vector']); t_.links.new(n2.outputs['Distance'], n3.inputs['Height']); t_.links.new(n3.outputs[0], t_.nodes['Principled BSDF'].inputs['Normal'])
    for k in ('seat', 'caliper', 'cage', 'paint2', 'belt', 'spring', 'lip'):
        if k in c.get('col', {}): M[k].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*srgb(c['col'][k]), 1)
    return M
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = name; o.data.name = name; return o
def tri(o): return len(o.data.polygons)
class Fine:
    """the full mesh as a source of normals: nearest point of the same material, interpolated corner normals"""
    def __init__(f, objs, val=None):
        import surf; from mathutils.bvhtree import BVHTree
        G = {}
        for o in objs:
            m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles)
            if not n: continue
            v = np.empty(n*3, int); l = np.empty(n*3, int); mi = np.empty(n, int); m.loop_triangles.foreach_get('vertices', v); m.loop_triangles.foreach_get('loops', l); m.loop_triangles.foreach_get('material_index', mi); co = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co); N = np.empty(len(m.loops)*3); m.corner_normals.foreach_get('vector', N); co = co.reshape(-1, 3); N = N.reshape(-1, 3); v = v.reshape(-1, 3); l = l.reshape(-1, 3)
            for k in np.unique(mi): q = mi == k; G.setdefault(m.materials[k].name.split('.')[0], []).append((co[v[q]].reshape(-1, 3), N[l[q]] if val is None else np.repeat(val[v[q]].reshape(-1, 1), 3, 1).reshape(-1, 3, 3)))
        f.g = {}
        for k, L in G.items(): P = np.concatenate([a for a, _ in L]); C = np.concatenate([c for _, c in L]); f.g[k] = (BVHTree.FromPolygons(P.tolist(), np.arange(len(P)).reshape(-1, 3).tolist()), P.reshape(-1, 3, 3), C)
    def normals(f, mat, P, far, raw=False):
        t, T, C = f.g[mat]; idx = np.zeros(len(P), int); hit = np.zeros((len(P), 3)); ok = np.zeros(len(P), bool)
        for i, x in enumerate(P.tolist()):
            r = t.find_nearest(x, far)
            if r[0] is not None: hit[i] = r[0]; idx[i] = r[2]; ok[i] = True
        a, b, c = (T[idx][:, j] for j in range(3)); v0, v1, v2 = b-a, c-a, hit-a; dt = lambda p, q: (p*q).sum(1); d00, d01, d11, d20, d21 = dt(v0, v0), dt(v0, v1), dt(v1, v1), dt(v2, v0), dt(v2, v1); D = d00*d11-d01*d01+1e-20; v = np.clip((d11*d20-d01*d21)/D, 0, 1)[:, None]; w = np.clip((d00*d21-d01*d20)/D, 0, 1)[:, None]
        n = C[idx][:, 0]*np.clip(1-v-w, 0, 1)+C[idx][:, 1]*v+C[idx][:, 2]*w; return (n if raw else n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12)), ok
ROUNDS, FRAC = 4, .45
L1P = 62000   # share of the visible skin in the middle level
KEEP = float(os.environ.get('KEEP', '.70'))
def shade_err(o, fine, tag):
    """share of the painted area whose shading is more than 10 degrees off the full mesh"""
    m = o.data; m.calc_loop_triangles(); n = len(m.loop_triangles); v = np.empty(n*3, int); l = np.empty(n*3, int); mi = np.empty(n, int); m.loop_triangles.foreach_get('vertices', v); m.loop_triangles.foreach_get('loops', l); m.loop_triangles.foreach_get('material_index', mi); k = np.isin(mi, [i for i, q in enumerate(m.materials) if q.name.split('.')[0] == 'paint']); v, l = v.reshape(-1, 3)[k], l.reshape(-1, 3)[k]
    co = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co); T = co.reshape(-1, 3)[v]; N = np.empty(len(m.loops)*3); m.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)[l]; a = np.linalg.norm(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]), axis=1); r = np.random.default_rng(1); i = r.choice(len(a), 60000, p=a/a.sum()); b = r.dirichlet((1, 1, 1), 60000); P = (T[i]*b[:, :, None]).sum(1); Q = (N[i]*b[:, :, None]).sum(1); Q /= np.linalg.norm(Q, axis=1, keepdims=True)+1e-9; R, ok = fine.normals('paint', P, .02); d = np.degrees(np.arccos(np.clip((Q*R).sum(1), -1, 1)))[ok]; print('SHADE', tag, len(v), 'off>4deg %.2f%%' % (100*(d > 4).mean()), '>10deg %.2f%%' % (100*(d > 10).mean()), '>20deg %.2f%%' % (100*(d > 20).mean()), 'median %.2f' % np.median(d))
def settle(m, N0, look_, lim):
    """a corner lying in the narrow radius of a fold must not bend the light across the whole flat face beside it: where the inside of a triangle is flat and a corner disagrees, the corner takes the normal from inside"""
    L = len(m.loops); F = len(m.polygons); lt = np.empty(F, int); m.polygons.foreach_get('loop_total', lt)
    if (lt != 3).any(): return N0
    vi = np.empty(L, int); m.loops.foreach_get('vertex_index', vi); co = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co); T = co.reshape(-1, 3)[vi].reshape(-1, 3, 3); mi = np.empty(F, int); m.polygons.foreach_get('material_index', mi); N = N0.reshape(-1, 3, 3).copy()
    e_ = np.linalg.norm(T-T[:, [1, 2, 0]], axis=2).max(1); k = np.arange(F)
    if not F: return N0
    c = T.mean(1, keepdims=True); P = T+(c-T)*.42; q, ok = look_(np.repeat(mi, 3), P.reshape(-1, 3)); q = q.reshape(-1, 3, 3); ok = ok.reshape(-1, 3).all(1)
    flat = np.minimum((q[:, 0]*q[:, 1]).sum(1), np.minimum((q[:, 1]*q[:, 2]).sum(1), (q[:, 0]*q[:, 2]).sum(1))) > .994
    bad = ((N*q).sum(2) < lim) & (ok & flat & (e_ > .010))[:, None]; N[bad] = q[bad]
    # all faces meeting at that corner on the same side of the fold must agree, or the fold turns into saw teeth
    _, wv = np.unique(np.round(T.reshape(-1, 3), 5), axis=0, return_inverse=True); wv = wv.ravel(); bd = bad.ravel(); hot = np.zeros(wv.max()+1, bool); hot[wv[bd]] = True
    M_ = N.reshape(-1, 3); qi = q.mean(1); qi /= np.linalg.norm(qi, axis=1, keepdims=True)+1e-9; ln = np.repeat(e_, 3); okf = np.repeat(ok, 3); G = {}
    for i in np.nonzero(hot[wv])[0]: G.setdefault(wv[i], []).append(i)
    for v, I in G.items():
        S = sorted((i for i in I if bd[i]), key=lambda i: -ln[i]); O = [i for i in I if okf[i]]; done = set()
        for s_ in S:
            if s_ in done: continue
            r = M_[s_].copy(); g = [i for i in O if i not in done and (M_[i] if bd[i] else qi[i//3])@r > .93]; w = [i for i in g if bd[i]]; n = (M_[w]*ln[w][:, None]).sum(0); n /= np.linalg.norm(n)+1e-9
            for i in g: M_[i] = n
            done.update(g)
    return M_
def mend(o, look_, snap, room, lim=.9994):
    """after a collapse: edges whose middle is lit differently from the full surface there are split and the new points laid onto that surface, worst first; returns the triangles added"""
    import bmesh
    m = o.data; F = len(m.polygons); L = len(m.loops)
    if L != F*3 or room < 60: return 0
    vi = np.empty(L, int); m.loops.foreach_get('vertex_index', vi); ei = np.empty(L, int); m.loops.foreach_get('edge_index', ei); co = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3); mi = np.empty(F, int); m.polygons.foreach_get('material_index', mi); N = np.empty(L*3); m.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3, 3); X = co[vi.reshape(-1, 3)]; nx = [1, 2, 0]
    P = (X+X[:, nx])/2; H = N+N[:, nx]; H /= np.linalg.norm(H, axis=2, keepdims=True)+1e-9; ln = np.linalg.norm(X-X[:, nx], axis=2).ravel(); Q = P+(X.mean(1, keepdims=True)-P)*.10; fn = np.empty(F*3); m.polygons.foreach_get('normal', fn); fn = np.repeat(fn.reshape(-1, 3), 3, 0); c_ = np.nonzero(ln > .007)[0]
    q, ok = look_(np.repeat(mi, 3)[c_], Q.reshape(-1, 3)[c_]); d = (q*H.reshape(-1, 3)[c_]).sum(1); ok &= ((q*fn[c_]).sum(1) > .3) & (d < lim); er = np.zeros(len(m.edges)); np.maximum.at(er, ei[c_][ok], (1-d[ok])*ln[c_][ok]); k = np.argsort(-er)[:int(room/2)]; k = k[er[k] > 0]
    if not len(k): return 0
    b = bmesh.new(); b.from_mesh(m); b.edges.ensure_lookup_table(); r = bmesh.ops.subdivide_edges(b, edges=[b.edges[i] for i in k], cuts=1); nv = [v for v in r['geom_inner'] if isinstance(v, bmesh.types.BMVert) and not v.is_boundary]
    if nv:
        S, g = snap(np.array([v.co[:] for v in nv]))
        for v, x, y in zip(nv, S, g):
            if y: v.co = x
    f = [f for f in b.faces if len(f.verts) > 3]; bmesh.ops.triangulate(b, faces=f); b.to_mesh(m); b.free(); m.update(); return len(m.polygons)-F
def relight(o, src, far):
    """every corner takes the normal of the full surface beside it; returns the lookups used"""
    m = o.data; L = len(m.loops); vi = np.empty(L, int); m.loops.foreach_get('vertex_index', vi); co = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3); N0 = np.empty(L*3); m.corner_normals.foreach_get('vector', N0); N0 = N0.reshape(-1, 3).copy()
    if not isinstance(src, Fine):   # paint of the full car: exact normals of the smooth skin
        P, N = src.nq(co); near = np.linalg.norm(P-co, axis=1) < .004; k = near[vi] & ((N0*N[vi]).sum(1) > .35); N0[k] = N[vi][k]
        def look_(mi, x): p, q = src.nq(x); return q, np.linalg.norm(p-x, axis=1) < .006
        def snap(x): p, q = src.nq(x); return p, np.linalg.norm(p-x, axis=1) < .003
        m.normals_split_custom_set(settle(m, N0, look_, .975).tolist()); return look_, snap
    F = len(m.polygons); lt = np.empty(F, int); m.polygons.foreach_get('loop_total', lt); fn = np.empty(F*3); m.polygons.foreach_get('normal', fn); ce = np.empty(F*3); m.polygons.foreach_get('center', ce); mi = np.empty(F, int); m.polygons.foreach_get('material_index', mi); fl = np.repeat(np.arange(F), lt); fn = fn.reshape(-1, 3)[fl]; ce = ce.reshape(-1, 3)[fl]; ml = mi[fl]; P = co[vi]; P = P+(ce-P)*.08   # a little inside the face, so each side of a crease finds its own surface
    for k in np.unique(ml):
        nm = m.materials[k].name.split('.')[0]; q = np.nonzero(ml == k)[0]
        if nm not in src.g: continue
        key = np.round(np.c_[P[q], fn[q]*2], 4); u, i0, iv = np.unique(key, axis=0, return_index=True, return_inverse=True); N, ok = src.normals(nm, P[q][i0], far); N, ok = N[iv.ravel()], ok[iv.ravel()]; ok &= (N*fn[q]).sum(1) > .25; N0[q[ok]] = N[ok]
    names = [q.name.split('.')[0] for q in m.materials]
    def look_(mi, x):
        R = np.zeros((len(x), 3)); g = np.zeros(len(x), bool)
        for k in np.unique(mi):
            q = np.nonzero(mi == k)[0]
            if names[k] in src.g: R[q], g[q] = src.normals(names[k], x[q], far)
        return R, g
    def snap(x):
        o_ = x.copy(); g = np.zeros(len(x), bool); D = np.full(len(x), .006)
        for nm in ('paint', 'mask', 'glass', 'carbon'):
            if nm in src.g and nm in names:
                for i, p in enumerate(x.tolist()):
                    r = src.g[nm][0].find_nearest(p, D[i])
                    if r[0] is not None: o_[i] = r[0]; D[i] = r[3]; g[i] = True
        return o_, g
    N0 = settle(m, N0, look_, .992)
    mid = (np.abs(co[vi][:, 1]) < 2e-4) & (np.abs(N0[:, 1]) < .35); N0[mid, 1] = 0; N0 /= np.linalg.norm(N0, axis=1, keepdims=True)+1e-12   # the two halves meet without a seam
    m.normals_split_custom_set(N0.tolist()); return look_, snap
def plug(o, most=9, size=.035):
    """the collapse sometimes loses single triangles of the paint: small closed rings of open edges are filled again"""
    import bmesh
    m = o.data; ids = {i for i, q in enumerate(m.materials) if q and q.name.split('.')[0] == 'paint'}; b = bmesh.new(); b.from_mesh(m); D = {}; key = {}; cn = 0
    def kf(v): return tuple(round(c*2e4) for c in v.co)
    for f in b.faces:
        if f.material_index not in ids: continue
        q = [kf(v) for v in f.verts]
        for i, v in enumerate(f.verts): key.setdefault(q[i], v)
        for i in range(len(q)):
            e = (q[i], q[(i+1) % len(q)])
            if e[0] != e[1]: D[e] = f.material_index
    nx = {}
    for (a, c), mi in D.items():
        if (c, a) not in D: nx.setdefault(c, []).append((a, mi))   # the missing neighbour runs the other way
    done = set()
    for s0 in list(nx):
        if s0 in done: continue
        r = [s0]; mi = 0
        while len(r) <= most:
            c = [x for x in nx.get(r[-1], ())]
            if not c: r = []; break
            a, mi = c[0]
            if a == s0: break
            if a in r: r = []; break
            r.append(a)
        else: r = []
        if len(r) < 3: continue
        P = [key[x].co for x in r]; z = max((p-q).length for p in P for q in P)
        if z > size: continue
        done.update(r)
        for i in range(1, len(r)-1):
            try: f = b.faces.new((key[r[0]], key[r[i]], key[r[i+1]])); f.material_index = mi; f.smooth = True; cn += 1
            except ValueError: pass
    if cn: b.to_mesh(m); m.update()
    b.free(); print('PLUG', o.name, cn)
def reduce_(o, n, src=None, far=.012, skin=False):
    """lighter copy that shades like the fine mesh; `skin`: part of the budget goes back in where the light would break"""
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; cut = tri(o) > n
    if cut: md = o.modifiers.new('d', 'DECIMATE'); md.ratio = n*(KEEP if skin else 1)/tri(o); bpy.ops.object.modifier_apply(modifier='d'); plug(o)
    if src is None or not (isinstance(src, Fine) or hasattr(src, 'V2')): return
    fn = relight(o, src, far)
    for i in range(ROUNDS):
        if not (cut and skin): break
        room = n-tri(o)
        if mend(o, *fn, room if i > ROUNDS-3 else room*FRAC) < 30: break
        fn = relight(o, src, far)
NW = float(os.environ.get('NW', '.01'))
def nosliver(P, T, Q, h=6e-5):
    """faces without width carry nothing, but spoil the normals Blender stores around them: turn the long edge, so the seam stays closed; T corner ids, Q welded ids"""
    T, Q = T.copy(), Q.copy(); n0 = -1
    def flat():
        a, b, c = P[Q[:, 0]], P[Q[:, 1]], P[Q[:, 2]]; E = np.stack([np.linalg.norm(b-a, axis=1), np.linalg.norm(c-b, axis=1), np.linalg.norm(a-c, axis=1)], 1); return np.linalg.norm(np.cross(b-a, c-a), axis=1) <= h*E.max(1), E.argmax(1)
    for it in range(12):
        f, m = flat(); n = int(f.sum())
        if n == 0 or n == n0: break
        n0 = n; own = {}
        for k in range(3):
            for i, (a, b) in enumerate(zip(Q[:, k].tolist(), Q[:, (k+1) % 3].tolist())): own[(a, b)] = (i, k)
        used = set()
        for i in np.nonzero(f)[0].tolist():
            k = int(m[i]); r = own.get((int(Q[i, (k+1) % 3]), int(Q[i, k])))
            if r is None or r[0] in used or i in used or f[r[0]] and it < 6 and r[0] < i: continue
            j, l = r; A, B, C = [(k+x) % 3 for x in range(3)]; D = (l+2) % 3      # i: A-B long edge, C on it; j: B-A with D opposite
            if Q[i, C] == Q[j, D]: continue
            used |= {i, j}; ti, tj, qi, qj = T[i].copy(), T[j].copy(), Q[i].copy(), Q[j].copy(); T[i] = [tj[(l+1) % 3], tj[D], ti[C]]; Q[i] = [qj[(l+1) % 3], qj[D], qi[C]]; T[j] = [tj[D], tj[l], ti[C]]; Q[j] = [qj[D], qj[l], qi[C]]
    f, _ = flat(); g = own = None
    c = np.concatenate([np.sort(Q[:, [0, 1]], 1), np.sort(Q[:, [1, 2]], 1), np.sort(Q[:, [2, 0]], 1)]); _, iv, ct = np.unique(c, axis=0, return_inverse=True, return_counts=True); ct = ct[iv.ravel()].reshape(3, -1); keep = ~f | (ct.min(0) > 1); print('SLIVER', n0, 'left', int(f.sum()), 'dropped', int((~keep).sum())); return T[keep], Q[keep]
def simp(o, n, nw=None, lock=0):
    """collapse that counts a turned normal as an error and keeps original vertices with their own normals, so folds keep their rows and highlights keep their line"""
    import subprocess, tempfile, shutil
    m = o.data; m.calc_loop_triangles(); F = len(m.loop_triangles)
    if F <= n: return
    v = np.empty(F*3, int); l = np.empty(F*3, int); mi = np.empty(F, int); m.loop_triangles.foreach_get('vertices', v); m.loop_triangles.foreach_get('loops', l); m.loop_triangles.foreach_get('material_index', mi)
    co = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[v]; N = np.empty(len(m.loops)*3); m.corner_normals.foreach_get('vector', N); N = N.reshape(-1, 3)[l]
    _, pi = np.unique(np.c_[np.round(co*5e4), np.repeat(mi, 3)].astype(np.int32), axis=0, return_inverse=True); pi = pi.ravel(); lab = np.full(len(pi), -1); left = np.arange(len(pi)); c0 = 0; NN = []
    while len(left):   # corners of one point whose normals nearly agree become one vertex; the others stay a hard edge
        u, f0, g = np.unique(pi[left], return_index=True, return_inverse=True); g = g.ravel(); ok = (N[left]*N[left][f0][g]).sum(1) > .90; ok[f0] = True; S_ = np.zeros((len(u), 3)); np.add.at(S_, g[ok], N[left][ok]); NN.append(S_/(np.linalg.norm(S_, axis=1, keepdims=True)+1e-12)); lab[left[ok]] = c0+g[ok]; c0 += len(u); left = left[~ok]
    _, i0 = np.unique(lab, return_index=True); iv = lab; X = np.c_[co[i0], np.concatenate(NN)].astype(np.float32); vm = np.repeat(mi, 3)[i0]
    _, pf = np.unique(np.round(co*5e4).astype(np.int32), axis=0, return_index=True); X[:, :3] = (np.round(X[:, :3]*5e4)/5e4).astype(np.float32); print('WEDGES', len(X), 'points', len(pf), 'tris', F)
    d = tempfile.mkdtemp(prefix='simp'); open(d+'/i', 'wb').write(np.array([len(X), F*3], np.uint32).tobytes()+X.tobytes()+iv.astype(np.uint32).tobytes())
    if lock:   # points in a tight fold stay: rows along a crease must not lose every other point, or the highlight pulses. `lock` = largest share of all points
        t_ = iv.reshape(-1, 3); e_ = np.unique(np.sort(np.concatenate([t_[:, [0, 1]], t_[:, [1, 2]], t_[:, [2, 0]]]), 1), axis=0); ln_ = np.linalg.norm(X[e_[:, 0], :3]-X[e_[:, 1], :3], axis=1)+1e-6; an_ = np.arccos(np.clip((X[e_[:, 0], 3:]*X[e_[:, 1], 3:]).sum(1), -1, 1))
        k_ = (an_ > .06) & (an_/ln_ > 1/.016) & (ln_ > .0008); L_ = np.zeros(len(X), np.uint8); L_[e_[k_].ravel()] = 1
        if L_.mean() > lock: c_ = np.zeros(len(X)); np.maximum.at(c_, e_[k_].ravel(), np.repeat((an_*ln_)[k_], 2)); L_ = (c_ > np.quantile(c_, 1-lock)).astype(np.uint8)
        print('LOCK', o.name, int(L_.sum()), 'of', len(X)); open(d+'/l', 'wb').write(L_.tobytes())
    r = subprocess.run([shutil.which('node') or '/opt/homebrew/bin/node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'simp.mjs'), d+'/i', d+'/o', str(int(n)), str(nw or NW)], capture_output=True, text=True); print(o.name, r.stdout.strip(), r.stderr[-400:])
    T = np.fromfile(d+'/o', np.uint32).reshape(-1, 3).astype(int); shutil.rmtree(d); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    _, w0, w = np.unique(np.round(X[:, :3]*5e4).astype(np.int32), axis=0, return_index=True, return_inverse=True); w = w.ravel(); Q = w[T]; k = (Q[:, 0] != Q[:, 1]) & (Q[:, 1] != Q[:, 2]) & (Q[:, 0] != Q[:, 2]); T, Q = T[k], Q[k]; T, Q = nosliver(X[w0, :3], T, Q); u, q = np.unique(Q, return_inverse=True)
    x = bpy.data.meshes.new(m.name); x.from_pydata(X[w0[u], :3].tolist(), [], q.reshape(-1, 3).tolist())
    for z in m.materials: x.materials.append(z)
    x.polygons.foreach_set('material_index', vm[T[:, 0]].astype(np.int32)); x.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); x.update(); assert len(x.polygons) == len(T); x.normals_split_custom_set(X[T.ravel(), 3:].tolist()); o.data = x
def weldmid(o):
    """joins the mirrored halves along the centre line"""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); vs = [v for v in b.verts if abs(v.co.y) < 1.5e-4]
    for v in vs: v.co.y = 0
    bmesh.ops.remove_doubles(b, verts=vs, dist=1.5e-4); b.to_mesh(o.data); b.free()
def thin(o, small, weld):
    """far levels: drop every loose piece smaller than `small`, then weld, so that the collapse has connected surfaces to work on"""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data); b.verts.ensure_lookup_table(); seen = bytearray(len(b.verts)); kill = []
    for v0 in b.verts:
        if seen[v0.index]: continue
        st = [v0]; seen[v0.index] = 1; isl = []
        while st:
            v = st.pop(); isl.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if not seen[w.index]: seen[w.index] = 1; st.append(w)
        X = np.array([v.co[:] for v in isl])
        if np.linalg.norm(X.max(0)-X.min(0)) < small: kill += isl
    bmesh.ops.delete(b, geom=kill, context='VERTS'); bmesh.ops.remove_doubles(b, verts=b.verts, dist=weld); b.to_mesh(o.data); b.free()
SKIN = ('paint', 'glass', 'frit', 'lens', 'tail', 'brake', 'amber', 'rev', 'trim', 'carbon', 'bowl', 'mask', 'grille', 'housing', 'gap', 'under', 'chrome', 'plate', 'deck', 'paint2', 'redlens', 'amblens')
POPB = [None]
def aoclean(co, nv, a, r=.075, cell=.020):
    """sliver faces along mesh cuts bake too dark: lift a vertex to the median of its surroundings on the same smooth surface.
    Surroundings are thinned to one sample per cell, else the many vertices of the cut itself outvote the clean ones"""
    from mathutils.kdtree import KDTree
    key = np.round(np.c_[co/cell, nv*3]).astype(int); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); n = inv.max()+1; w = np.bincount(inv, minlength=n)
    c_ = np.stack([np.bincount(inv, co[:, i], n)/w for i in range(3)], 1); v_ = np.stack([np.bincount(inv, nv[:, i], n)/w for i in range(3)], 1); v_ /= np.linalg.norm(v_, axis=1)[:, None]+1e-9; s_ = np.bincount(inv, a, n)/w
    t = KDTree(n)
    for i in range(n): t.insert(c_[i], i)
    t.balance(); out = a.copy(); cnt = 0
    for i in np.nonzero((a < .93) & (a > .02))[0]:
        q = np.array([h[1] for h in t.find_range(co[i], r)])
        if len(q) < 6: continue
        d = c_[q]-co[i]; q = q[(v_[q] @ nv[i] > .94) & (np.abs(d @ nv[i]) < .002+.06*np.linalg.norm(d, axis=1))]
        if len(q) >= 6:
            m = np.median(s_[q])
            if m > a[i]+.04: out[i] = m; cnt += 1
    print('AOCLEAN', len(co), 'lifted', cnt); return out
def popflag(c, B, o, col, tol=.0012):
    """vertices of raised pop-up lamps carry (ao, 0, 1); the game folds them away around the hinge"""
    q = c.get('popup')
    if not q or POPB[0] is None: return
    y, wy, hh, x0, x1 = q[:5]; n = len(o.data.vertices); co = np.empty(n*3); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3)+[0, 0, c.get('drop', 0)]; b = (np.abs(np.abs(co[:, 1])-y) < wy+.02) & (co[:, 0] > x0-.02) & (co[:, 0] < x1+.03)
    k = [i for i in np.nonzero(b)[0] if POPB[0].find_nearest(co[i].tolist(), tol)[0] is not None]
    if 'cage' in c:   # skin just under the raised lid must stay: keep only what is closer to the lamp than to the body skin
        far = lambda t, i: (lambda h: h[3] if h[0] is not None else 9)(t.find_nearest(co[i].tolist(), .05)); k = [i for i in k if far(POPB[0], i) < far(B.bvh, i)]
    print('POPFLAG', o.name, len(k), int(b.sum())); col[k, 1] = 0; col[k, 2] = 1
def popbvh(objs):
    from mathutils.bvhtree import BVHTree
    V, T, n = [], [], 0
    for o in objs:
        if not o.get('pop'): continue
        m = o.data; m.calc_loop_triangles(); V += [tuple(v.co) for v in m.vertices]; T += [tuple(i+n for i in t.vertices) for t in m.loop_triangles]; n = len(V)
    POPB[0] = BVHTree.FromPolygons(V, T) if T else None
POPDZ = [0]
def far_body(c, M, B, src):
    """silhouette car: the coarse subdivision surface itself, every triangle painted with what the detailed car shows there; no holes, exact normals"""
    import surf
    from mathutils.bvhtree import BVHTree
    P, N, T, _ = surf.shell(c['cage'], 1); m = src.data; L = len(m.loops); vi = np.empty(L, int); m.loops.foreach_get('vertex_index', vi); co = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co); co = co.reshape(-1, 3); mi = np.empty(len(m.polygons), int); m.polygons.foreach_get('material_index', mi)
    nm = [q.name.split('.')[0] for q in m.materials]; ok = np.isin(mi, [i for i, q in enumerate(nm) if q in SKIN]); F = vi.reshape(-1, 3)[ok]; fm = mi[ok]; bv = BVHTree.FromPolygons(co.tolist(), F.tolist()); o = []; lab = []
    for t in T:
        x = P[t].mean(0); q = N[t].mean(0); r = B.R+.030
        if x[2] < .75 and any(math.hypot(x[0]-ax, x[2]-B.R-c.get('drop', 0)) < R+.034 for ax, R in zip(B.ax, (B.R, B.Rr))) and x[1] > .45: lab.append('well'); continue
        h = bv.ray_cast((x+q*.012).tolist(), (-q).tolist(), .10); k = nm[fm[h[2]]] if h[0] is not None else 'under'; lab.append({'frit': 'glass', 'gap': 'paint', 'housing': 'lens', 'deck': 'lens', 'mask': 'trim', 'bowl': 'tail', 'grille': 'under', 'redlens': 'tail', 'amblens': 'amber', 'bulblo': 'tail'}.get(k, k))
    lab = np.array(lab); keep = lab != 'well'; P = P.copy()   # wheel openings stay open, with a dark well behind them; their edge is pulled onto the true arch circle
    for v in np.intersect1d(T[keep].ravel(), T[~keep].ravel()):
        for ax, R in zip(B.ax, (B.R, B.Rr)):
            e = np.array([P[v, 0]-ax, P[v, 2]-B.R-c.get('drop', 0)]); r = np.linalg.norm(e)
            if abs(r-R-.034) < .09 and P[v, 2] > .16: P[v, 0], P[v, 2] = ax+e[0]*(R+.034)/r, B.R+c.get('drop', 0)+e[1]*(R+.034)/r
    for l in np.unique(lab[keep]):
        t = T[keep & (lab == l)]; u, iv = np.unique(t, return_inverse=True); iv = iv.reshape(-1, 3); v, f, n = np.concatenate([P[u], P[u]*[1, -1, 1]]), np.concatenate([iv, iv[:, ::-1]+len(u)]), np.concatenate([N[u], N[u]*[1, -1, 1]]); o.append(mesh_obj('far', v, f, n, M[l]))
    t = T[~keep]
    if len(t): u, iv = np.unique(t, return_inverse=True); iv = iv.reshape(-1, 3); p = P[u]*[1, .72, 1]; o.append(mesh_obj('far', np.concatenate([p, p*[1, -1, 1]]), np.concatenate([iv, iv[:, ::-1]+len(u)]), None, M['under'], 60))
    sk = join(o, 'sk'); thin(sk, .05, .0005); [reduce_(sk, 4300, B) for _ in range(2) if tri(sk) > 4500]; o = [sk]
    x = src.copy(); x.data = m.copy(); bpy.context.scene.collection.objects.link(x)   # wing, mirrors, splitter: what stands clear of the skin
    import bmesh
    b = bmesh.new(); b.from_mesh(x.data); fc = list(b.faces); C = np.array([f.calc_center_median()[:] for f in fc]); Q, NQ = B.nq(C); d = ((C-Q)*NQ).sum(1); good = np.isin([nm[f.material_index] for f in fc], ('paint', 'carbon', 'trim', 'satin', 'plate')) & (d > .018) & ((np.abs(C[:, 1]) > .55) | (C[:, 2] > .8) | (np.abs(C[:, 0]) > B.xF-.35)); bmesh.ops.delete(b, geom=[f for f, g in zip(fc, good) if not g], context='FACES'); b.to_mesh(x.data); b.free()
    if len(x.data.polygons): thin(x, .09, .004); [reduce_(x, 900) for _ in range(2)]
    if len(x.data.polygons): o.append(x)
    else: bpy.data.objects.remove(x)
    return join(o, 'body_l3')
def far_wheel(c, M, wf):
    """tyre and a five-spoke disc in a few triangles"""
    V = np.empty(len(wf.data.vertices)*3); wf.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); R = float(np.hypot(V[:, 0], V[:, 2]).max()); y0, y1 = float(V[:, 1].min()), float(V[:, 1].max()); nm = {q.name.split('.')[0]: q for q in wf.data.materials}; n = 20; A = np.arange(n)/n*2*math.pi; ring = lambda r, y: np.stack([r*np.cos(A), np.full(n, y), r*np.sin(A)], 1); out = []; q = np.arange(n)
    def band(rs, m, sel=None):
        v = np.concatenate([ring(r, y) for r, y in rs]); t = np.concatenate([np.concatenate([np.stack([i*n+q, (i+1)*n+(q+1) % n, i*n+(q+1) % n], 1), np.stack([i*n+q, (i+1)*n+q, (i+1)*n+(q+1) % n], 1)])[np.ones(2*n, bool) if sel is None else np.tile(sel, 2)] for i in range(len(rs)-1)]); c_ = v[t].mean(1); g = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); f = (g*(c_-[0, (y0+y1)/2, 0])).sum(1) < 0; t[f] = t[f][:, ::-1]; out.append(mesh_obj('fw', v, t, None, m, 40))
    band([(R*.70, y0+.012), (R*.97, y0+.010), (R, y0+.03), (R, y1-.03), (R*.97, y1-.010), (R*.70, y1-.012)], nm.get('tyre') or wf.data.materials[0]); rim = nm.get('rim') or nm.get('rimface') or wf.data.materials[-1]
    band([(R*.71, y1-.010), (R*.62, y1-.022)], rim); sp = (np.arange(n) % 4) < 2; band([(R*.63, y1-.030), (R*.12, y1-.030)], rim, sp); band([(R*.63, y1-.075), (R*.10, y1-.075)], M['under']); band([(R*.13, y1-.022), (.004, y1-.018)], rim)
    o = join(out, 'wheel_l3'); return o
def look(cam, t, p, lens=62): cam.data.lens = lens; cam.location = p; cam.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
def cycles(samples):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = samples; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = True
    s.cycles.device = 'GPU'; return s
def studio():
    s = cycles(24 if PREV and '--hq' not in argv else 160); s.cycles.use_denoising = True; s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.cycles.max_bounces = 10; s.cycles.transparent_max_bounces = 16
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.018, .019, .022, 1)
    def area(p, t, sx, sy, e, col=(1, 1, 1)):
        l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = col; o = bpy.data.objects.new('a', l); s.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
    area((0, .3, 4.6), (0, 0, 0), 6.2, 2.2, 520); area((1.0, 6.2, 1.5), (0, 0, .7), 7.0, .55, 170, (.93, .96, 1)); area((6.8, -2.0, 2.0), (0, 0, .5), .6, 2.4, 120); area((-6.8, 1.5, 2.2), (0, 0, .6), 3.4, .6, 120, (1, .97, .94))
    X = np.concatenate([np.linspace(-14, 9, 24), 9+5*np.sin(np.linspace(0, math.pi/2, 14))[1:], [14, 14]]); Z = np.concatenate([np.zeros(24), 5*(1-np.cos(np.linspace(0, math.pi/2, 14)))[1:], [9, 14]]); a_ = np.linspace(0, 2*math.pi, 96); R = np.concatenate([[0], np.linspace(1, 9, 9), 9+5*np.sin(np.linspace(0, math.pi/2, 14))[1:], [14.01, 14.02]]); H = np.concatenate([np.zeros(10), 5*(1-np.cos(np.linspace(0, math.pi/2, 14)))[1:], [8, 12]])
    v, t = [], []; V = np.array([(r*math.cos(q), r*math.sin(q), h) for r, h in zip(R, H) for q in a_[:-1]]); n = 95; i, j = [q.ravel() for q in np.meshgrid(np.arange(len(R)-1), np.arange(n), indexing='ij')]; T = np.concatenate([np.stack([i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n], 1), np.stack([i*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n], 1)]); g = mesh_obj('sweep', V, T, None, mat('floor', (.17, .175, .185), .38), 60)
    c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); s.collection.objects.link(co); s.camera = co; return co, g
import fcntl, tempfile
_lk = open(os.path.join(tempfile.gettempdir(), 'neon-drift-gpu.lock'), 'w')
def gpu(on): fcntl.flock(_lk, fcntl.LOCK_EX if on else fcntl.LOCK_UN)   # one GPU job at a time across processes

for cid in ids:
    t0 = time.time(); c = carspecs.CARS[cid]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.addons.get('cycles') or bpy.ops.preferences.addon_enable(module='cycles')
    if os.path.exists(os.path.join(HERE, f'cage_{cid}.py')): CG = importlib.import_module('cage_'+cid); c['cage'] = CG.CAGE; c['panels'] = CG.PANELS; c.update(getattr(CG, 'SPEC', {})); c['hero'] = CG.HERO; c.update(dict(drop=0, camber=(0, 0)) if os.environ.get('NODROP') else {}); c.update(paint=os.environ['PAINT']) if PREV and os.environ.get('PAINT') else None; c['has_cabin'] = os.path.exists(os.path.join(OUT, 'cabin', cid+'.glb')); M = mats(c); B, parts, lamps = panels.build(c, 2, not PREV or '--fine' in argv); print('PANELS', *B.info, sep='\n  ')
    else: M = mats(c); B, parts, lamps = build_body(c, h=.019 if PREV else c.get('gridh', .0122), decimate=None if PREV else decimate_near(c.get('dec', .05)), fine=not PREV)
    tb = time.time()-t0
    objs = []
    for q in parts:
        V, T, l, N = q[:4]; v, t, n = mirror(V, T, N)
        if l in ('inner', 'under') and len(t) > 3000: v, t = decim(v, t, (.22 if 'cage' in c else .06) if l == 'inner' else .12); n = None
        if l == 'inner' and 'cage' in c:   # the coarse lining is pushed back until every face clears the skin, creases included
            v = np.array(v, float); t = np.array(t)
            BC = np.array([(a, e, 8-a-e) for a in range(9) for e in range(9-a)])/8.
            def out_(v, t): w = np.einsum('kc,tcd->tkd', BC, v[t]); q = w.reshape(-1, 3); P, N = B.nq(q); d = ((q-P)*N).sum(1); d = np.where(np.linalg.norm(q-P, axis=1) < .12, d, -1).reshape(len(t), -1); k = d.argmax(1); r = np.arange(len(t)); return d[r, k], N.reshape(len(t), -1, 3)[r, k]
            for _ in range(24):
                d, N = out_(v, t); q = np.nonzero(d > -.006)[0]
                if not len(q): break
                mv = np.zeros_like(v); ct = np.zeros(len(v))
                for j in range(3): np.add.at(mv, t[q, j], -N[q]*(d[q]+.009)[:, None]); np.add.at(ct, t[q, j], 1)
                v += mv/np.maximum(ct, 1)[:, None]
            d, _n = out_(v, t); print('LINING', cid, len(t), 'dropped', int((d > -.001).sum())); t = t[d <= -.001]
        if 'cage' in c and l in ('gap', 'glass') and len(t) > 6000: v, t = decim(v, t, .28 if l == 'gap' else .5); n = None
        if 'cage' in c and not PREV and l in ('grille', 'rubber', 'cooler', 'trim') and len(t) > 9000: v, t = decim(v, t, .62); n = None
        if 'cage' in c and not PREV and l in ('tail', 'brake', 'amber', 'rev', 'redlens', 'amblens', 'lens') and len(t) > (9000 if l == 'lens' else 2500): v, t = decim(v, t, .45 if len(t) < 12000 else .28); n = None
        objs.append(mesh_obj(l, v, t, n, M[l], 32, len(q) > 4 and q[4]))
    objs += make_extras(c, B, M, lamps)
    if 'cage' in c and (not PREV or os.environ.get('SLIM')):   # flat panels need few triangles: collapse the paint, keep the exact skin normals
        for nm, cap in (('paint', 245000), ('mask', 20000), ('trim', 42000)):
            ob = [o for o in objs if o.name.split('.')[0] == nm]; tt = sum(tri(o) for o in ob)
            if tt > cap:
                for o in ob:
                    if tri(o) > 1500: relight(o, B, .012); simp(o, tri(o)*cap/tt, .5, .35)
        for ms, cap in ((('paint2',), 24000), (('chrome',), 34000), (('rubber',), 26000), (('amber', 'ambrim'), 16000), (('brake', 'tail'), 24000)):   # the same for trim that is cut out of the skin or lofted along it
            ob = [o for o in objs if o.data.materials and o.data.materials[0].name.split('.')[0] in ms]; tt = sum(tri(o) for o in ob)
            if tt > cap:
                for o in ob:
                    if tri(o) > 900: simp(o, max(500, tri(o)*cap/tt), .5, .35)
    if '--stats' in argv:
        bd = {}
        for o in objs: k = o.name.split('.')[0]; bd[k] = bd.get(k, 0)+tri(o)
        print('STATS', cid, sorted(bd.items(), key=lambda k: -k[1])[:30])
    if os.environ.get('BOX'):
        b_ = np.array(os.environ['BOX'].split(','), float).reshape(2, 3)
        for o in objs:
            V = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3); k = ((V > b_[0]) & (V < b_[1])).all(1)
            if k.any(): print('STATS BOX', o.name, [m.name for m in o.data.materials], int(k.sum()), V[k].min(0).round(3), V[k].max(0).round(3))
    if '--poke' in argv:   # parts that stick out through the skin where nothing should
        for o in objs:
            V = np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
            if o.name.split('.')[0] not in ('inner', 'under', 'housing', 'gap', 'cooler', 'grille', 'trim', 'deck', 'dash', 'seat', 'spring', 'floor', 'bowl', 'cards'): continue
            q = V[::max(1, len(V)//600)]; P, N = B.nq(q) if hasattr(B, 'nq') else (q, q); d = ((q-P)*N).sum(1); k = d > .012
            if k.any(): i = np.argmax(d); print('POKE', o.name, int(k.sum()), 'max', round(float(d[i]), 3), 'at', q[i].round(3).tolist())
    lod = None; popbvh(objs)
    if not PREV:   # the light body leaves out everything too small to read at distance
        cp = []
        for o in objs:
            if o.get('hi') and o.name.split('.')[0] != 'grille': continue
            q = o.copy(); q.data = o.data.copy(); bpy.context.scene.collection.objects.link(q); cp.append(q)
        fine = Fine(objs); PT = [q for q in cp if q.name.split('.')[0] in ('paint', 'mask', 'glass', 'carbon', 'strip')]; GR = [q for q in cp if q.name.split('.')[0] == 'grille']; OT = [q for q in cp if q not in PT and q not in GR]; lg = join(GR, 'body_l1g') if GR else None; lp = join(PT, 'body_l1p'); lo = join(OT, 'body_l1o'); weldmid(lp); weldmid(lo)
        if '--shade' in argv:
            print('SHADE parts', tri(lp), tri(lo))
            relight(lp, fine, .012)
            for nw_, n_ in ((.5, 72000),):
                q = lp.copy(); q.data = lp.data.copy(); bpy.context.scene.collection.objects.link(q); simp(q, n_, nw_); shade_err(q, fine, f'{cid} nw {nw_} tri {tri(q)}'); bpy.data.objects.remove(q)
            print('SHADE fit', [(m_.name, sum(p.material_index == i for p in lo.data.polygons)) for i, m_ in enumerate(lo.data.materials)], [(o.name, tri(o)) for o in objs if any(k in o.name for k in ('grille', 'mesh', 'slat', 'cooler'))]); sys.stdout.flush(); os._exit(0)
        relight(lp, fine, .012); simp(lp, L1P, .5); ng = min(tri(lg), 5000) if lg else 0; lg and simp(lg, ng, .02); relight(lo, fine, .012); simp(lo, 101000-L1P-ng, .04); lq = [q.copy() for q in (lp, lo)]; [(setattr(q, 'data', q.data.copy()), bpy.context.scene.collection.objects.link(q)) for q in lq]; l1 = join([lp, lo]+([lg] if lg else []), 'body_l1')
        def level(name, n, small, weld):
            out = []
            for q, m_ in zip(lq, (n*.72, n*.28)):   # the skin keeps most of the budget, the fittings the rest
                o = q.copy(); o.data = q.data.copy(); bpy.context.scene.collection.objects.link(o); thin(o, small, weld)
                for k in range(5):
                    if tri(o) <= m_*1.05: break
                    if k: thin(o, small*(1+k*.5), weld*2**k)
                    if q is lq[0]: relight(o, fine, .03); simp(o, m_, .3)
                    else: reduce_(o, m_, fine, .03)
                out.append(o)
            o = join(out, name)
            return o
        lod = level('body_lod', 20000, .035, .0006); l3 = far_body(c, M, B, l1) if 'cage' in c else level('body_l3', 4800, .16, .003)
        for q in lq: bpy.data.objects.remove(q)
        bd = []   # lettering and emblems stay on as flat decals
        for o in objs:
            if o.name.split('.')[0] == 'txt' or o.get('badge') and o.get('hi'): q = o.copy(); q.data = o.data.copy(); bpy.context.scene.collection.objects.link(q); reduce_(q, max(60, tri(q)//4)); bd.append(q)
        if bd: l1 = join([l1]+bd, 'body_l1')
    body = join(objs, 'body')
    if c.get('drop'):   # suspension drop: the body comes down over the wheels
        for o in [body]+([l1, lod, l3] if lod else []): o.data.transform(Matrix.Translation((0, 0, -c['drop'])))
    wf = join(make_wheel(c, M, c['width'][0], True), 'wheel_f'); wr = join(make_wheel(c, M, c['width'][1], False), 'wheel_r')
    bf = join(make_brake(c, M, c['width'][0], True), 'brake_f'); br = join(make_brake(c, M, c['width'][1], False), 'brake_r')
    def track(i, w):   # tyre tucked just inside the arch, all the way round it
        R = (B.R, B.Rr)[i]; a = np.radians(np.linspace(35, 145, 23)); y = B.Yside(B.ax[i]+(R+.03)*np.cos(a), R+(R+.03)*np.sin(a)); ov = (c.get('over') or [0, 0])[i]; return float(y.min())-w/2-.010+(ov[0]*.75 if ov else 0)+c.get('poke', (0, 0))[i]
    tf, tr = track(0, c['width'][0]), track(1, c['width'][1])
    if not PREV: reduce_(wf, 24000); reduce_(wr, 24000); reduce_(bf, 6500); reduce_(br, 5500)
    dz_ = c.get('drop', 0); tris = {o.name: tri(o) for o in (body, wf, wr, bf, br)+((lod,) if lod else ())}
    lampz = [dict(y=float(l['mean'][1]), z=float(l['mean'][2])-dz_, x=float(l['mean'][0])) for l in lamps if l['kind'] == 'head']
    if c.get('popup'): P = B.drape('top', [c['popup'][4]], [c['popup'][0]]); lampz = [dict(y=c['popup'][0], z=float(P[0, 2])+c['popup'][2]*.5, x=c['popup'][4])]
    hw_ = max(float(B.Yside(np.array(a), np.array(.55))) for a in np.linspace(B.xR+.2, B.xF-.2, 60))+max([o[0] for o in c.get('over', []) if o] or [0])
    pop_ = None
    if c.get('popup'): q_ = c['popup']; zp = B.drape('top', [q_[3], q_[4]], [q_[0]]*2)[:, 2]; pop_ = [float(q_[3]), float(zp[0]-dz_), float((q_[2]+.016)/(q_[4]-q_[3]))]
    META = (dict(pop=pop_, tw=list(c['width']), id=cid, plate=list(c.get('plateno', ('NEO 330', '86-27'))), hero=int('cage' in c), name=c['name'], ref=c['ref'], wb=c['WB'], fo=c['FO'], ro=c['RO'], h=c['H']-dz_, R=B.R, Rr=B.Rr, trackF=tf, trackR=tr, camber=c.get('camber', (0, 0)), halfW=hw_, xF=B.xF, xR=B.xR, paint=c['paint'], rim=c['rim'], lamps=lampz, panda=bool(c.get('panda')), stripe=bool(c.get('stripe')), ex=[[float(v) for v in e[:4]] for e in c['ex']],
        belt=float(B.sh(0))-dz_, hood=[c['ws'][0], float(B.top(c['ws'][0]))-dz_], roofx=[c['rw'][0], c['ws'][1]], col=c.get('col', {}), livery=c.get('livery', 0), finish=c.get('finish'), year=c.get('year')))
    def place():
        out = []
        for ax, tk, w, b, R in ((B.ax[0], tf, wf, bf, B.R), (B.ax[1], tr, wr, br, B.Rr)):
            for s in (1, -1):
                for o in (w, b):
                    d = bpy.data.objects.new('i', o.data); bpy.context.scene.collection.objects.link(d); d.location = (ax, s*tk, R)
                    cm = math.radians(c.get('camber', (0, 0))[0 if ax > 0 else 1]); d.rotation_euler = (cm*(1 if s > 0 else 1), 0, 0 if s > 0 else math.pi)
                    out.append(d)
        return out
    if not PREV:
        gpu(True); inst = place(); bpy.ops.mesh.primitive_plane_add(size=30); g = bpy.context.object; s = cycles(48)
        w = bpy.data.worlds.new('w'); s.world = w; w.light_settings.distance = .7
        for o in (wf, wr, bf, br, l1, lod, l3): o.hide_render = True
        ca = body.data.color_attributes.new('Color', 'BYTE_COLOR', 'POINT'); body.data.color_attributes.active_color = ca
        bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body; s.render.bake.target = 'VERTEX_COLORS'
        fold = None
        if POPB[0] is not None:   # shading is baked with the pop-up lamps out of the way
            import bmesh
            cf_ = np.zeros((len(body.data.vertices), 4)); popflag(c, B, body, cf_); fold = cf_[:, 2] > .5; full_ = body.data; body.data = full_.copy(); bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(fold)[0]], context='VERTS'); bm.to_mesh(body.data); bm.free(); body.data.color_attributes.active_color = body.data.color_attributes['Color']
        try: bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
        except Exception as e: print('BAKE FAIL', e)
        gpu(False)
        for o in inst+[g]: bpy.data.objects.remove(o)
        if fold is not None:
            q_ = np.empty(len(body.data.vertices)*4); body.data.color_attributes['Color'].data.foreach_get('color', q_); cl_ = np.full((len(fold), 4), .92); cl_[:, 3] = 1; print('BAKED', len(body.data.vertices), int((~fold).sum())); cl_[~fold] = q_.reshape(-1, 4); body.data = full_; ca = full_.color_attributes['Color']; ca.data.foreach_set('color', cl_.ravel())
        n = len(body.data.vertices); co = np.empty(n*3); body.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); col = np.empty(n*4); ca.data.foreach_get('color', col); col = col.reshape(-1, 4)
        # the bake is noisy (48 rays): average it along the surface, among neighbours that face the same way
        nv = np.empty(n*3); body.data.vertices.foreach_get('normal', nv); nv = nv.reshape(-1, 3); e_ = np.empty(len(body.data.edges)*2, int); body.data.edges.foreach_get('vertices', e_); e_ = e_.reshape(-1, 2); e_ = e_[(nv[e_[:, 0]]*nv[e_[:, 1]]).sum(1) > .8]; a_ = col[:, 0].copy()
        for _ in range(5): w_ = np.bincount(e_.ravel(), minlength=n); a_ = (2*a_+np.bincount(e_[:, 0], a_[e_[:, 1]], n)+np.bincount(e_[:, 1], a_[e_[:, 0]], n))/(2+w_)
        if fold is not None: a_[fold] = .92
        a_ = aoclean(co, nv, a_)
        col[:, :3] = a_[:, None]; popflag(c, B, body, col); ca.data.foreach_set('color', col.ravel())
        fa = Fine([body], a_)
        def shades(o):   # baked light from the same material of the full car (never from what lies hidden below the panel)
            m = o.data; m.calc_loop_triangles(); n_ = len(m.loop_triangles); v = np.empty(n_*3, int); mi = np.empty(n_, int); m.loop_triangles.foreach_get('vertices', v); m.loop_triangles.foreach_get('material_index', mi); mi = np.repeat(mi, 3); co_ = np.empty(len(m.vertices)*3); m.vertices.foreach_get('co', co_); co_ = co_.reshape(-1, 3); S = np.full(len(co_), -1.)
            for k in np.unique(mi):
                nm = m.materials[k].name.split('.')[0]; u = np.unique(v[mi == k])
                if nm in fa.g: q, ok = fa.normals(nm, co_[u], .08, True); S[u[ok]] = np.maximum(S[u[ok]], q[ok, 0])
            S[S < 0] = .6; return np.stack([S, S, S, S*0+1], 1)
        for o in (l1, lod, l3): cl = o.data.color_attributes.new('Color', 'BYTE_COLOR', 'POINT'); o.data.color_attributes.active_color = cl; cq = shades(o); popflag(c, B, o, cq, .004 if o is not l1 else .0025); cl.data.foreach_set('color', cq.ravel())
        for o in (wf, wr, bf, br): o.hide_render = False
        wls = []
        for src, name, n in ((wf, 'wheel_l1', 4200), (wf, 'wheel_lod', 1000)): wl = src.copy(); wl.data = src.data.copy(); wl.name = wl.data.name = name; s.collection.objects.link(wl); reduce_(wl, n); wls.append(wl)
        wls.append(far_wheel(c, M, wf)); s.collection.objects.link(wls[-1]) if wls[-1].name not in s.collection.objects else None
        bpy.ops.object.select_all(action='DESELECT'); [setattr(o, 'hide_render', False) for o in (l1, lod, l3)]
        for o in (body, wf, wr, bf, br, l1, lod, l3, *wls): o.select_set(True)
        fp = os.path.join(OUT, cid+'.tmp.glb')
        bpy.ops.export_scene.gltf(filepath=fp, export_format='GLB', use_selection=True, export_yup=True, export_apply=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False,
            export_draco_mesh_compression_enable=False, export_texcoords=False, export_animations=False)
        import quant, subprocess; quant.run(fp); subprocess.run([sys.executable if 'python' in os.path.basename(sys.executable) else 'python3', os.path.join(HERE, 'cabin_pack.py'), fp, fp], check=True); os.replace(fp, os.path.join(OUT, cid+'.glb')); tris['MB'] = round(os.path.getsize(os.path.join(OUT, cid+'.glb'))/1e6, 1); tris.update({o.name: tri(o) for o in (l1, lod, l3, *wls)})
        jp = os.path.join(OUT, cid+'.json'); json.dump(META, open(jp+'.tmp', 'w')); os.replace(jp+'.tmp', jp)   # last: the game takes a car once its json is there
        for o in (l1, lod, l3, *wls): bpy.data.objects.remove(o)
    if PREV or '--shots' in argv or '--nohero' not in argv:
        gpu(True); place()
        for o in (wf, wr, bf, br): o.hide_render = True
        for P0, up, sg_, w_, h_ in c.get('_txt', []):   # the game draws the plate text into a texture, the still needs letters
            for tx, sz, yy, zz in ((c.get('plateno', ('NEO 330', '86-27'))[1], .085, .008, -.034), (c.get('plateno', ('NEO 330', '86-27'))[0], .034, 0, .046)):
                v, t = text2(tx, sz, 8, .02); Pq = P0[0]+np.stack([np.full(len(v), sg_*.0006), sg_*(v[:, 0]+yy), 0*v[:, 0]], 1)+up*(v[:, 1:2]+zz)-[0, 0, dz_]; mesh_obj('ptxt', Pq, t, None, mat('ink', (.004, .05, .03), .4), 30)
        PMC = json.load(open(os.environ['PMJ'])) if os.environ.get('PMJ') else {}
        cam, g = studio(); s = bpy.context.scene; r = s.render; X = B.ax[0]; L = B.xF-B.xR; mid = (B.xF+B.xR)/2
        VW = dict(f=((mid+.15, 0, .50), (mid+5.9, 3.9, 1.25), 60), r=((mid-.1, 0, .55), (mid-5.8, 4.0, 1.6), 60), s=((mid, 0, .62), (mid, 11.5, .85), 76), ff=((mid, 0, .58), (mid+9.5, .01, .8), 110), rr=((mid, 0, .62), (mid-9.5, .01, .95), 110), t=((mid, 0, .4), (mid+3.0, 2.6, 5.2), 50),
            nose=((B.xF-.25, .45, .52), (B.xF+1.7, 1.35, .85), 50), tail=((B.xR+.2, .45, .62), (B.xR-1.7, 1.35, 1.0), 50), wf=((X, .8, B.R+.05), (X+.55, 2.3, .55), 50), wr=((-X, .8, B.Rr+.05), (-X-.6, 2.3, .60), 50), door=((.0, .7, .75), (.9, 2.6, 1.15), 42), cab=((.1, 0, .85), (1.6, 1.9, 1.75), 50), lamp=((B.xF-.22, .62, .62), (B.xF+.55, 1.05, .80), 50), tl=((B.xR+.12, .55, .80), (B.xR-.75, 1.0, .98), 50), mir=((c['ws'][0]-.5, .88, .97), (1.35, 1.75, 1.25), 60), int=((2.2, .1, .40), (3.05, .45, .62), 45), gap_=((-.62, .85, .72), (-.35, 1.75, .95), 60), qtr=((-.70, .85, .80), (.55, 2.9, 1.15), 60), hc=((1.75, .55, .85), (3.2, 1.7, 1.5), 60), ex_=((B.xR+.1, .30, .32), (B.xR-1.5, 1.15, .55), 55), dlo=((-.75, .7, 1.10), (-1.5, 2.6, 1.55), 60), bad=((B.xR, -.12, .80), (B.xR-1.1, -.35, 1.0), 60), low=((mid+.3, 0, .42), (mid+4.6, 2.9, .42), 45))
        if PREV or '--shots' in argv:
            for k in VIEWS:
                macro = k in ('nose', 'tail', 'wf', 'wr', 'door', 'cab'); r.resolution_x, r.resolution_y = (1600, 900) if '--hq' in argv else (960, 540)
                if k[0] == 'p' and k[1:].isalnum() and os.environ.get('PMJ') and k[1:] in PMC:   # camera solved from a photograph
                    from mathutils import Matrix as MX
                    q = PMC[k[1:]]; W_, H_ = q['size']; a_, b_, g_ = q['cam'][3:6]; F_ = np.array([math.cos(a_)*math.cos(b_), math.sin(a_)*math.cos(b_), math.sin(b_)]); R_ = np.array([math.sin(a_), -math.cos(a_), 0]); D_ = np.cross(F_, R_); R_, D_ = math.cos(g_)*R_+math.sin(g_)*D_, -math.sin(g_)*R_+math.cos(g_)*D_
                    r.resolution_x, r.resolution_y = 1280, int(1280*H_/W_); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36; cam.data.lens = math.exp(q['cam'][6])*1000/W_*36; cam.data.shift_x = -(q['cam'][7]-W_/2)/W_; cam.data.shift_y = (q['cam'][8]-H_/2)/W_
                    m_ = np.eye(4); m_[:3, :4] = np.stack([R_, -D_, -F_, np.array(q['cam'][:3])-[0, 0, dz_]], 1); cam.matrix_world = MX(m_.tolist()); cam.data.clip_start = max(.05, math.hypot(*q['cam'][:2])-4)
                else: cam.data.clip_start = .05; t, p, ln = VW[k]; cam.data.shift_x = cam.data.shift_y = 0; look(cam, t, p, ln)
                r.filepath = f'{SHOT}/{cid}_{k}.png'; bpy.ops.render.render(write_still=True)
        if not PREV and '--nohero' not in argv:
            r.resolution_x, r.resolution_y = 960, 480; r.film_transparent = True; g.is_shadow_catcher = True; s.cycles.samples = 128
            look(cam, (mid+.02, 0, .56), (mid+6.1, 4.3, 1.30), 62*4.5/max(4.3, L)); r.image_settings.file_format = 'WEBP'; r.filepath = os.path.join(OUT, cid+'.webp'); bpy.ops.render.render(write_still=True); r.image_settings.file_format = 'PNG'
        gpu(False)
    print('CAR', cid, tris, f'body {tb:.1f}s total {time.time()-t0:.1f}s', flush=True)
