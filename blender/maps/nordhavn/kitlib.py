"""Modelling helpers: every part is a (layer, colour, emission) triangle soup, AO is ray-traced by Cycles into the vertices."""
import bpy, math, os, random, sys
import numpy as np
from mathutils import Vector, Matrix, noise as mn
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from glb import GLB
from net import OUT, WORK
SNOW, PLAST, PLANK, BRICK, STONE, TILE, COPPER, TAR, SHING, COBB, GRAN, IRON, CLOTH, BOARD, FIR, BIRCH, PLAIN = range(17)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = []; panes = []; RND = random.Random(4)
WHITE = '#f4f7fb'; IR = '#1c2024'; WARM = '#ffb060'
lin = lambda h: tuple((((int(h[i:i+2], 16)/255)+.055)/1.055)**2.4 for i in (1, 3, 5)) if isinstance(h, str) else tuple(h)
def raw(P, N, layer, col, emit=0, tint=0, rough=150):
    P = np.asarray(P, np.float32); C = np.asarray(col, float) if isinstance(col, np.ndarray) and col.ndim == 2 else np.tile(np.array(lin(col)), (len(P), 1))
    c = np.clip(C**(1/2.2)*255, 0, 255); C = np.concatenate([c, np.full((len(P), 1), min(255, emit*16))], 1); m = np.tile(np.array([0, rough, tint, 255]), (len(P), 1)); m[:, 0] = layer; parts.append((P, np.asarray(N, np.float32), C, m))
def flat(P):
    P = np.asarray(P, float).reshape(-1, 3, 3); n = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]+1e-12; return np.repeat(n, 3, 0)
def tri(P, layer, col, **k): raw(np.asarray(P).reshape(-1, 3), flat(P), layer, col, **k)
def quad(a, b, c, d, layer, col, **k): tri([a, b, c, a, c, d], layer, col, **k)
def grab(o, layer, col, emit=0, tint=0, rough=150, ang=35):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh()
    if ang and len(me.polygons): me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(ang))
    me.calc_loop_triangles(); n = len(me.loop_triangles)
    if n == 0: e.to_mesh_clear(); bpy.data.objects.remove(o); return
    v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); L = np.empty(n*3, np.int32); me.loop_triangles.foreach_get('loops', L)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); cn = np.empty(len(me.loops)*3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    M = np.array(e.matrix_world); R = M[:3, :3]; P = v[li[L]]@R.T+M[:3, 3]; N = cn[L]@np.linalg.inv(R); N /= np.linalg.norm(N, axis=1)[:, None]+1e-9
    if np.linalg.det(R) < 0: P = P.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); N = N.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
    e.to_mesh_clear(); d = o.data; bpy.data.objects.remove(o); (bpy.data.meshes if isinstance(d, bpy.types.Mesh) else bpy.data.curves).remove(d); raw(P, N, layer, col, emit, tint, rough)
def mesh(V, Fc, layer, col, ang=35, **k):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(f) for f in Fc]); me.validate(); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); grab(o, layer, col, ang=ang, **k)
def box(x0, y0, z0, x1, y1, z1, layer=PLAIN, col='#888888', b=.012, seg=1, rot=None, **k):
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    if b == 0 and rot is None:
        V = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; q = [(0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6), (4, 5, 7, 6), (2, 3, 1, 0)]; tri([V[i] for f in q for i in (f[0], f[1], f[2], f[0], f[2], f[3])], layer, col, **k); return
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.data.transform(Matrix.Diagonal((x1-x0, y1-y0, z1-z0, 1)))
    if b: m = o.modifiers.new('b', 'BEVEL'); m.width = min(b, (x1-x0)*.45, (y1-y0)*.45, (z1-z0)*.45); m.segments = seg; m.limit_method = 'NONE'
    o.matrix_world = Matrix.Translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))@(rot.to_4x4() if rot else Matrix()); bpy.context.view_layer.update(); grab(o, layer, col, **k)
def rod(a, b, r, layer=PLAIN, col='#888888', v=8, r2=None, **k):
    a, b = Vector(a), Vector(b); d = b-a
    if d.length < 1e-4: return
    q = d.normalized().to_track_quat('Z', 'Y').to_matrix(); r2 = r if r2 is None else r2; t = np.arange(v)/v*2*math.pi; c = np.stack([np.cos(t), np.sin(t), 0*t], 1)@np.array(q).T; A, B = np.array(a), np.array(b); i = np.arange(v); j = (i+1) % v
    P = np.stack([A+c[i]*r, A+c[j]*r, B+c[j]*r2, A+c[i]*r, B+c[j]*r2, B+c[i]*r2], 1).reshape(-1, 3); N = np.stack([c[i], c[j], c[j], c[i], c[j], c[i]], 1).reshape(-1, 3); raw(P, N, layer, col, **k)
    if v > 4 and r2 > .008: tri(np.stack([np.tile(B, (v, 1)), B+c[i]*r2, B+c[j]*r2], 1), layer, col, **k)
def ball(p, r, layer=PLAIN, col='#888888', s=(1, 1, 1), n=12, **k):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=n, ring_count=max(4, n*2//3)); o = bpy.context.object; o.matrix_world = Matrix.Translation(p)@Matrix.Diagonal((*s, 1)); bpy.context.view_layer.update(); grab(o, layer, col, ang=80, **k)
def octa(p, r, col, emit, layer=PLAIN):
    p = np.array(p, float); D = np.array([(r, 0, 0), (0, r, 0), (-r, 0, 0), (0, -r, 0)]); T = p+[0, 0, r*1.25]; B = p-[0, 0, r*1.25]; P = []
    for i in range(4): a, b = p+D[i], p+D[(i+1) % 4]; P += [a, b, T, b, a, B]
    raw(P, (np.array(P)-p)/r, layer, col, emit)
def lathe(prof, layer, col, v=16, at=(0, 0, 0), ang=40, a0=0., sx=1., sy=1., **k):
    """revolve [(r, z)...] round z"""
    t = np.arange(v)/v*2*math.pi+a0; V = [(at[0]+r*math.cos(q)*sx, at[1]+r*math.sin(q)*sy, at[2]+z) for r, z in prof for q in t]; Fc = [(i*v+j, i*v+(j+1) % v, (i+1)*v+(j+1) % v, (i+1)*v+j) for i in range(len(prof)-1) for j in range(v)]
    mesh(V, Fc, layer, col, ang, **k)
def pipe(P, r, layer=PLAIN, col='#888888', res=1, cyc=False, taper=None, **k):
    cu = bpy.data.curves.new('p', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True; s = cu.splines.new('POLY'); s.points.add(len(P)-1)
    for i, (q, p) in enumerate(zip(s.points, P)): q.co = (*p, 1); q.radius = taper[i] if taper is not None else 1
    s.use_cyclic_u = cyc; o = bpy.data.objects.new('p', cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); grab(o, layer, col, ang=70, **k)
def scroll(c, r, a0, a1, w=.012, plane='xz', layer=IRON, col=IR, r1=None, n=12):
    r1 = r if r1 is None else r1; P = []
    for i in range(n+1): t = i/n; a = a0+(a1-a0)*t; q = r+(r1-r)*t; x, z = c[0]+q*math.cos(a), c[-1]+q*math.sin(a); P.append((x, c[1], z) if plane == 'xz' else (c[0], c[1]+q*math.cos(a), z))
    pipe(P, w, layer, col, 0)
def pillow(x0, y0, x1, y1, z, h, nx=6, ny=4, seed=0, lump=.25, over=.03, col=WHITE):
    """cushion of fresh snow lying on a flat ledge"""
    x0, x1, y0, y1 = x0-over, x1+over, y0-over, y1+over; V = []; Fc = []
    for j in range(ny+1):
        for i in range(nx+1):
            u, v = i/nx*2-1, j/ny*2-1; u = math.copysign(abs(u)**.7, u); v = math.copysign(abs(v)**.7, v); e = max(0, (1-abs(u)**5)*(1-abs(v)**5))**.45; n = mn.noise(Vector((x0+u*2.1+seed, y0+v*1.9, z+seed*1.7)))
            V.append(((x0+x1)/2+u*(x1-x0)/2, (y0+y1)/2+v*(y1-y0)/2, z-.012+h*e*(1+lump*n)))
    for j in range(ny):
        for i in range(nx): a = j*(nx+1)+i; Fc.append((a, a+1, a+nx+2, a+nx+1))
    mesh(V, Fc, SNOW, col, 80)
def blob(p, r, h, seed=0, n=14, m=7, layer=SNOW, col=WHITE, rough=.35, sq=1.6):
    """mound of ploughed snow"""
    V = [(p[0], p[1], p[2]+h*(1+.1*mn.noise(Vector((seed, 1, 2)))))]; Fc = []
    for i in range(1, m+1):
        t = i/m
        for j in range(n): a = j/n*math.tau; q = Vector((math.cos(a)*t*2.2+seed*3.1, math.sin(a)*t*2.2, seed)); k = 1+rough*mn.noise(q*1.2); zz = h*(1-t**sq)*(1+rough*1.5*mn.noise(q*1.9+Vector((5, 0, 0))))+(.10*mn.noise(q*4.5) if i < m else 0); V.append((p[0]+math.cos(a)*r*t*k, p[1]+math.sin(a)*r*t*k, p[2]+(max(zz, 0) if i < m else -.04)))
    for j in range(n): Fc.append((0, 1+j, 1+(j+1) % n))
    for i in range(m-1):
        for j in range(n): a, b = 1+i*n+j, 1+i*n+(j+1) % n; Fc.append((a, a+n, b+n, b))
    mesh(V, Fc, layer, col, 60)
def pane(x0, z0, x1, z1, y, style=0, seed=0, arch=0, M=None):
    """glass quad facing -Y; uv in metres from the lower left corner, _w = (width, height, style, seed)"""
    P = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)] ; U = [(0, 0), (x1-x0, 0), (x1-x0, z1-z0), (0, z1-z0)]; I = [0, 1, 2, 0, 2, 3]
    if arch: n = 9; cx, r = (x0+x1)/2, (x1-x0)/2; zz = z1-r*arch; P = [(cx, y, z0)]+[(x0, y, z0)]; P = [(x0, y, z0), (x1, y, z0)]+[(cx+r*math.cos(a), y, zz+r*arch*math.sin(a)) for a in np.linspace(0, math.pi, n)]; U = [(p[0]-x0, p[2]-z0) for p in P]; I = [q for i in range(1, len(P)-1) for q in (0, i, i+1)]
    P = np.array(P, float); N = np.tile([0., -1, 0], (len(P), 1))
    if M is not None: M = np.array(M); P = P@M[:3, :3].T+M[:3, 3]; N = N@M[:3, :3].T
    panes.append((P, N, np.array(U, float), np.tile([x1-x0, z1-z0, style, seed], (len(P), 1)), np.array(I)))
def place(fn, M, *a, **k):
    """run a modelling function and move everything it made by matrix M"""
    global parts, panes; n, m = len(parts), len(panes); fn(*a, **k); M = np.array(M); R = M[:3, :3]; Ri = np.linalg.inv(R)
    for i in range(n, len(parts)): P, N, C, m_ = parts[i]; N = N@Ri; N /= np.linalg.norm(N, axis=1)[:, None]+1e-9; parts[i] = (P@R.T+M[:3, 3], N, C, m_)
    for i in range(m, len(panes)): P, N, U, W_, I = panes[i]; N = N@Ri; panes[i] = (P@R.T+M[:3, 3], N/(np.linalg.norm(N, axis=1)[:, None]+1e-9), U, W_, I)
def rotz(a, x=0, y=0, z=0, s=1): return Matrix.Translation((x, y, z))@Matrix.Rotation(a, 4, 'Z')@Matrix.Scale(s, 4)
# ---- cycles
def cycles(samples=32):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    s.cycles.device = 'GPU'; s.cycles.samples = samples; s.cycles.use_denoising = False; s.world = s.world or bpy.data.worlds.new('w'); return s
def bake_ao(P, tris_dist, samples=32):
    """P: (n*3, 3) soup -> AO per corner"""
    s = cycles(samples); me = bpy.data.meshes.new('ao'); n = len(P)//3; me.vertices.add(n*3); me.vertices.foreach_set('co', P.astype(np.float32).ravel()); me.loops.add(n*3); me.loops.foreach_set('vertex_index', np.arange(n*3)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n)*3); me.update(calc_edges=True); a = me.color_attributes.new('ao', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = a
    o = bpy.data.objects.new('ao', me); s.collection.objects.link(o); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    if not me.materials: mt = bpy.data.materials.new('m'); me.materials.append(mt)
    s.world.light_settings.distance = tris_dist; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); r = np.empty(n*3*4, np.float32); a.data.foreach_get('color', r); bpy.data.objects.remove(o); bpy.data.meshes.remove(me); return r.reshape(-1, 4)[:, 0]
G = GLB(); INFO = {}; AO = os.environ.get('AO', '1') == '1'
F3 = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
def take():
    global parts, panes; r = parts, panes; parts, panes = [], []; return r
def done(name, dist=1.2, samples=24, ground=True, g=None):
    global parts, panes; pr = []; tris = 0
    if parts:
        P, N, C, M = [np.concatenate(q) for q in zip(*parts)]
        if AO:
            Q = P
            if ground: s_ = max(np.abs(P[:, :2]).max()*2, 2); z = P[:, 2].min()-.02; Q = np.concatenate([P, np.array([(-s_, -s_, z), (s_, -s_, z), (s_, s_, z), (-s_, -s_, z), (s_, s_, z), (-s_, s_, z)])])
            a = bake_ao(Q+N.mean()*0, dist, samples)[:len(P)]; key = np.round(np.concatenate([P*500, N*8], 1)).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); a = np.bincount(inv, a)/np.bincount(inv); M = M.copy(); M[:, 3] = np.clip(.18+.82*a[inv], 0, 1)*255
        key = np.concatenate([np.round(P*4000), np.round(N*60), C//2, M//[1, 1, 1, 6]], 1).astype(np.int32); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        pr.append(dict(P=F3(P[i]), N=F3(N[i]), C=C[i], M=M[i], I=inv.reshape(-1), mat=0)); tris += len(inv)//3
    if panes:
        P, N, U, W_, I = zip(*panes); o = np.cumsum([0]+[len(p) for p in P[:-1]]); P, N, U, W_ = map(np.concatenate, (P, N, U, W_)); I = np.concatenate([a+b for a, b in zip(I, o)]); pr.append(dict(P=F3(P), N=F3(N), C=np.full((len(P), 4), 255), M=np.zeros((len(P), 4)), UV=U, W=W_, I=I, mat=1)); tris += len(I)//3
    (g or G).mesh(name, pr); INFO[name] = tris; parts, panes = [], []
