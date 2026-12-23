"""Cabins. blender -b -P blender/cabin.py -- <id> [--geo] [--views=eye,pass,...] [--bake] [--export]
geometry only runs on the CPU; bakes and renders take the shared GPU lock themselves."""
import bpy, sys, os, json, math, time, importlib, fcntl, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import cabin_kit as K, cabin_parts as CP, cabin_wells, panels, carspecs, inner
from mathutils import Vector
OUT = os.path.join(HERE, '..', 'public', 'assets', 'cars', 'cabin'); SCR = os.environ.get('CABIN_SCRATCH', '/private/tmp/claude-501/s/903620751922/scratchpad/cabin'); os.makedirs(OUT, exist_ok=True)
_lk = open(os.path.join(tempfile.gettempdir(), 'neon-drift-gpu.lock'), 'w')
def gpu(on): fcntl.flock(_lk, fcntl.LOCK_EX if on else fcntl.LOCK_UN)
def spec(cid):
    try: import carspecs2; carspecs.CARS.update(carspecs2.CARS)
    except ImportError: pass
    st = None
    if not os.path.exists(os.path.join(HERE, f'cage_{cid}.py')):   # body not built yet: preview the design inside another car's shell, never export it
        st = importlib.import_module('cabin_'+cid).STAND; assert not {'--bake', '--export'} & set(sys.argv), f'{cid} has no body yet, only a stand-in ({st})'; print('STAND-IN SHELL', st)
    c = dict(carspecs.CARS[st or cid]); CG = importlib.import_module('cage_'+(st or cid)); c['cage'] = CG.CAGE; c['panels'] = CG.PANELS; c.update(getattr(CG, 'SPEC', {})); return c
def screens(C, c):
    """long-nosed cars carry the windscreen behind the middle of the wheelbase, where the sign of x no longer tells it from the rear window: of two panes on top the front one is the screen"""
    P = [np.array([p for p in q[2] if not np.isscalar(p) and not isinstance(p, str)], float) for q in c['panels']['open'] if q[0] == 'glass' and q[1] == 'top']; P.sort(key=lambda q: -q[:, 0].mean())
    if C.ws is None and P: C.ws = C.B.drape('top', P[0][:, 0], P[0][:, 1]); C.rw = C.B.drape('top', P[1][:, 0], P[1][:, 1]) if len(P) > 1 else None
    b = C._b
    while len(b) > 4:   # a corner point of the side glass can sit above its lower edge and dent everything that follows the belt line
        up = b[1:-1, 2]-np.array([np.interp(b[i, 0], [b[i-1, 0], b[i+1, 0]], [b[i-1, 2], b[i+1, 2]]) for i in range(1, len(b)-1)]); i = int(up.argmax())
        if up[i] < .004: break
        b = np.delete(b, i+1, 0)
    if len(b) < len(C._b): print('belt line:', len(C._b)-len(b), 'spikes dropped'); C._b = b
def sill(C, x):
    """height of the painted sill's underside"""
    if not hasattr(C, '_sill'): P = C.B.coarse.P; xs = np.arange(-.5, .56, .1); C._sill = xs, np.array([P[(np.abs(P[:, 0]-q) < .08) & (np.abs(P[:, 1]) > .55), 2].min() for q in xs])
    return np.interp(x, *C._sill)
def lift(C, V, clear=.035):
    """the outer floor stays above the sill, or it hangs out under the doors; it slopes down to its own height towards the middle"""
    V = np.array(V, float); z = sill(C, V[:, 0])+clear-np.maximum(.55-np.abs(V[:, 1]), 0)*1.2; m = (V[:, 2] < z) & (np.abs(V[:, 1]) > .42); V[m, 2] = z[m]; return V, m
def outside(C, V, gap=0.):
    """how far each point stands outside the shell: (up through the skin, sideways through it)"""
    x, y, z = V.T; ya = np.abs(y); ok = (x < max(1.25, float(C.ws[:, 0].max())+.10)) & (x > -1.95); dz = np.where(ok, z-C.roof_out(x, ya)+gap, 0.); dy = np.where(ok & (z < C.belt(x)+.06), ya-C.y_out(x, z)+gap, 0.); return dz, dy
def tuck(C, V, gap=.005):
    """nothing may show through the paint: points outside move the shorter way back in, down under the skin or in towards the middle"""
    V = np.array(V, float); n, far = np.zeros(len(V), bool), 0.
    for _ in range(6):
        dz, dy = outside(C, V, gap); both = (dz > 1e-5) & (dy > 1e-5); down = (dz > 1e-5) & (~both | (dz <= dy)); inn = (dy > 1e-5) & (~both | (dy < dz))
        if not (down | inn).any(): break
        V[down, 2] -= dz[down]; V[inn, 1] -= np.sign(V[inn, 1])*np.minimum(dy[inn], .16); n |= down | inn; far = max(far, dz[down].max(initial=0), dy[inn].max(initial=0))
    return V, n, far
def back(C, V, gap=0.):
    """room for the head lamps where the cabin reaches the nose: nothing inside C.keep = (|y| from, to, z from, to, x) stands further forward than x"""
    q = getattr(C, 'keep', None); V = np.array(V, float)
    if q is None: return V
    ya = np.abs(V[:, 1]); lim = np.where((ya > q[0]) & (ya < q[1]) & (V[:, 2] > q[2]) & (V[:, 2] < q[3]), q[4]-gap, 9.); V[:, 0] = np.minimum(V[:, 0], lim); return V
def inside(k, C):
    n, far = 0, 0.
    for p in k.parts:
        if p.get('node', 'cabin') != 'cabin': continue
        if p['mat'] == 'void' and len(p['T']) < 40: cabin_wells.refine(p, lambda a, b: np.ones(len(a), bool), .09)   # a flat light trap has only its corners to follow the shell with
        if p['mat'] == 'void' and len(p['T']): t = np.asarray(p['V'], float)[p['T']]; p['T'] = np.asarray(p['T'])[~((t[:, :, 0].min(1) < -.95) & (t[:, :, 2].max(1) < .34))]   # no floor behind the rear seats: the load deck closes it, and the tail curves up out of its way
        V, u = lift(C, p['V'], .022 if p['mat'] == 'void' else .035); V, m, f = tuck(C, V, .024 if p['mat'] == 'void' else .005); m |= u   # light traps keep well behind the skin: their triangles are large and cut across the hollows of a door
        if getattr(C, 'keep', None) and (V[:, 0] > C.keep[4]-.02).any(): p['V'] = V; cabin_wells.refine(p, lambda a, b: (np.maximum(a[:, 0], b[:, 0]) > C.keep[4]-.02) & (np.minimum(a[:, 2], b[:, 2]) < C.keep[3]+.03), .025); V = np.array(p['V'], float); t = np.asarray(p['T']); p['T'] = t[~(V-back(C, V) > 1e-6).any(1)[t].any(1)]; m = np.ones(len(V), bool)   # cut away, a panel nearer the seats closes the view
        if m.any(): p['V'] = V; n += int(m.sum()); far = max(far, f)
    print(f'inside: {n} vertices moved, furthest {far*1000:.0f} mm'); proud(C, k.parts)
def turn(k, eye):
    """sheets built on mirrored frames can face away from the room, which bakes them black: look round from several points inside and turn every part that only ever shows its back"""
    from mathutils.bvhtree import BVHTree
    P = [p for p in k.parts if len(p['T']) and p['mat'] not in ('glass', 'void')]; o = np.cumsum([0]+[len(p['V']) for p in P]); V = np.concatenate([p['V'] for p in P]); T = np.concatenate([np.asarray(p['T'])+a for p, a in zip(P, o)]); N = np.concatenate([p['N'] for p in P])[T].sum(1); pi = np.repeat(np.arange(len(P)), [len(p['T']) for p in P]); b = BVHTree.FromPolygons(V.tolist(), T.tolist()); r = np.random.default_rng(1); n = np.zeros((len(P), 2), int)
    for q in (eye, (eye[0], -eye[1], eye[2]), (.1, 0, 1.0), (-.55, 0, 1.05), (0, 0, .8), (.32, eye[1], .42), (.32, -eye[1], .42)):
        D = r.normal(size=(24000, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
        for d in D:
            h = b.ray_cast(q, d)
            if h[0] is not None: i = pi[h[2]]; n[i, 0] += 1; n[i, 1] += float(N[h[2]]@d) > .02
    w = [i for i in range(len(P)) if n[i, 0] >= 12 and n[i, 1] > .9*n[i, 0]]
    for i in w: P[i]['N'] = -np.asarray(P[i]['N']); P[i]['T'] = np.asarray(P[i]['T'])[:, ::-1]
    print('turned to face the room:', len(w), sorted({P[i]['mat'] for i in w}))
def proud(C, parts, tol=.002):
    bad = [(p.get('node'), p.get('mat'), V[i].round(3).tolist(), round(float(q[i])*1000)) for p in parts if len(p['V']) for V in [np.asarray(p['V'], float)] for q in [np.maximum(*outside(C, V))] for i in [int(q.argmax())] if q[i] > tol]
    assert not bad, f'cabin parts outside the body skin {bad[:8]}'
    low = [(p.get('node'), p.get('mat'), round(float(q.max())*1000)) for p in parts if len(p['V']) for V in [np.asarray(p['V'], float)] for q in [np.where(np.abs(V[:, 1]) > .56, sill(C, V[:, 0])+.015-V[:, 2], -1)] if q.max() > 0]; assert not low, f'cabin parts hang below the sill {low[:8]}'
class Moved:
    """body queries for a cabin drawn in its own coordinates: a module's MOVE = (dx, dz[, floor]) carries it to its place in the body, e.g. over the front axle of a truck"""
    def __init__(s, C, dx, dz, zf=None):
        s.C, s.d = C, (dx, dz); s.zf = (C.zf if zf is None else zf)-dz; s.xf, s.xb, s.xs = C.xf-dx, C.xb-dx, C.xs-dx
        for n in ('ws', 'rw', 'dlo'): v = getattr(C, n); setattr(s, n, None if v is None else v-np.array([dx, 0, dz]))
    def y_in(s, x, z): return s.C.y_in(np.asarray(x)+s.d[0], np.asarray(z)+s.d[1])
    def y_out(s, x, z): return s.C.y_out(np.asarray(x)+s.d[0], np.asarray(z)+s.d[1])
    def roof_out(s, x, y): return s.C.roof_out(np.asarray(x)+s.d[0], y)-s.d[1]
    def roof_in(s, x, y): return s.C.roof_in(np.asarray(x)+s.d[0], y)-s.d[1]
    def belt(s, x): return s.C.belt(np.asarray(x)+s.d[0])-s.d[1]
def drawn(m, k, B, c):
    if hasattr(m, 'KEEP'): B.cabin.keep = m.KEEP
    mv = getattr(m, 'MOVE', None)
    if mv is None: return m.build(k, B, c)
    dx, dz = mv[:2]; d = np.array([dx, 0, dz]); C = B.cabin; B.cabin = Moved(C, *mv); m.build(k, B, dict(c, ws=(c['ws'][0]-dx, c['ws'][1]-dx), move=(dx, dz))); B.cabin = C
    for p in k.parts: p['V'] = np.asarray(p['V'], float)+d
    for p in k.pivots.values(): p['o'] = (np.asarray(p['o'], float)+d).tolist()
    m.EYE = tuple((np.asarray(m.EYE)+d).tolist())
def geometry(cid):
    t = time.time(); c = spec(cid); B = panels.Shell(c, 2); B.cabin = inner.Cabin(B, c); screens(B.cabin, c); B.coarse = panels.Shell(c, 1); lp = os.path.join(OUT, 'labels.json')
    if os.path.exists(lp): CP.UVS.update({k: tuple(v) for k, v in json.load(open(lp)).items()})
    k = K.Kit(); m = importlib.import_module('cabin_'+cid); drawn(m, k, B, c); inside(k, B.cabin); cabin_wells.clean(k, cid, c); turn(k, m.EYE); print(f'geometry {time.time()-t:.1f}s tris', sum(len(p["T"]) for p in k.parts)); print(k.tris()); return c, B, k, m
def mesh(name, parts, mats):
    V = np.concatenate([p['V'] for p in parts]); N = np.concatenate([p['N'] for p in parts]); UV = np.concatenate([p['UV'] for p in parts]); o = np.cumsum([0]+[len(p['V']) for p in parts]); T = np.concatenate([p['T']+a for p, a in zip(parts, o)]); mi = np.concatenate([np.full(len(p['T']), K.MATS.index(p['mat'])) for p in parts]); C = np.concatenate([np.tile(np.append(p['col'], 1.), (len(p['V']), 1)) for p in parts])
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(len(T)*3); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32)); me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T)*3, 3, dtype=np.int32)); used = np.unique(mi); rm = np.zeros(len(K.MATS), int); rm[used] = np.arange(len(used))
    for u in used: me.materials.append(mats[K.MATS[u]])
    me.polygons.foreach_set('material_index', rm[mi].astype(np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.normals_split_custom_set_from_vertices(N.tolist()); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', UV[T.ravel()].ravel()); a = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', C.ravel()); b = me.attributes.new('mid', 'INT', 'FACE'); b.data.foreach_set('value', mi.astype(np.int32)); ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--')+1:]; cid = argv[0]; views = next((a[8:].split(',') for a in argv if a.startswith('--views=')), []); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.addons.get('cycles') or bpy.ops.preferences.addon_enable(module='cycles')
    c, B, k, m = geometry(cid)
    import cabin_render as R
    R.run(cid, c, B, k, m, argv, views)
