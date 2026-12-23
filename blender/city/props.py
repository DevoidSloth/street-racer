"""Stage (Blender): street furniture, building modules and the neon tube sign library -> public/assets/city/lib.glb + work/lib.json
Models face -Y in Blender (= +Z in game). Materials: (surface layer, colour, emission x16, tint flag)."""
import bpy, math, os, random, sys, json
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from glb import GLB
OUT = os.environ.get('CITY_OUT') or os.path.join(HERE, 'work/next/assets'); WORK = os.path.join(HERE, 'work')
bpy.ops.wm.read_factory_settings(use_empty=True)
CONC, PLAST, TILE, BRICK, CORR, SHUT, PANEL, STONE, ROOF, PAVE, KERB, RUST, GRAT, WOOD, TACT, LEAF = range(16); PLAIN = 16
parts = []; signs = []; leaf_ = []
lin = lambda h: tuple((((int(h[i:i+2], 16)/255)+.055)/1.055)**2.4 for i in (1, 3, 5)) if isinstance(h, str) else h
def grab(o, layer, col, emit=0, tint=0, rough=128, ang=35):
    dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); 
    if ang and len(me.polygons): me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.set_sharp_from_angle(angle=math.radians(ang))
    me.calc_loop_triangles(); n = len(me.loop_triangles); 
    if n == 0: e.to_mesh_clear(); bpy.data.objects.remove(o); return
    v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); L = np.empty(n*3, np.int32); me.loop_triangles.foreach_get('loops', L)
    li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); cn = np.empty(len(me.loops)*3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
    M = np.array(e.matrix_world); R = M[:3, :3]; P = v[li[L]]@R.T+M[:3, 3]; N = cn[L]@np.linalg.inv(R); N /= np.linalg.norm(N, axis=1)[:, None]+1e-9
    if np.linalg.det(R) < 0: P = P.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3); N = N.reshape(-1, 3, 3)[:, ::-1].reshape(-1, 3)
    e.to_mesh_clear(); bpy.data.objects.remove(o); raw(P, N, layer, col, emit, tint, rough)
def raw(P, N, layer, col, emit=0, tint=0, rough=128):
    c = np.clip(np.array(lin(col))**(1/2.2)*255, 0, 255); C = np.tile(np.array([*c, min(255, emit*16)]), (len(P), 1)); m = np.tile(np.array([layer, rough, tint, 255]), (len(P), 1)); parts.append((P, N, C, m))
def box(x0, y0, z0, x1, y1, z1, layer=PLAIN, col='#888888', b=.012, seg=1, rot=None, **k):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; s = Matrix.Diagonal((abs(x1-x0), abs(y1-y0), abs(z1-z0), 1)); o.data.transform(s)
    if b: m = o.modifiers.new('b', 'BEVEL'); m.width = b; m.segments = seg; m.limit_method = 'NONE'
    o.matrix_world = Matrix.Translation(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2))@(rot.to_4x4() if rot else Matrix()); bpy.context.view_layer.update(); grab(o, layer, col, **k)
def rod(a, b, r, layer=PLAIN, col='#888888', v=8, r2=None, **k):
    a, b = Vector(a), Vector(b); d = b-a; bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r2 is None else r2, depth=d.length, vertices=v); o = bpy.context.object; o.matrix_world = Matrix.Translation((a+b)/2)@d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); bpy.context.view_layer.update(); grab(o, layer, col, **k)
def ball(p, r, layer=PLAIN, col='#888888', s=(1, 1, 1), n=12, **k):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=n, ring_count=max(6, n*2//3)); o = bpy.context.object; o.matrix_world = Matrix.Translation(p)@Matrix.Diagonal((*s, 1)); bpy.context.view_layer.update(); grab(o, layer, col, ang=80, **k)
def torus(p, R, r, axis='y', layer=PLAIN, col='#888888', n=24, m=6, **k):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=n, minor_segments=m); o = bpy.context.object; o.matrix_world = Matrix.Translation(p)@Matrix.Rotation(math.pi/2, 4, {'y': 'X', 'x': 'Y', 'z': 'Z'}[axis]); bpy.context.view_layer.update(); grab(o, layer, col, ang=80, **k)
def pipe(P, r, layer=PLAIN, col='#888888', res=1, cyc=False, **k):
    cu = bpy.data.curves.new('p', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = res; cu.use_fill_caps = True; s = cu.splines.new('POLY'); s.points.add(len(P)-1)
    for q, p in zip(s.points, P): q.co = (*p, 1)
    s.use_cyclic_u = cyc; o = bpy.data.objects.new('p', cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); grab(o, layer, col, ang=70, **k)
def sgn(x0, z0, x1, z1, y, rect, e=1., mode=0, back=False, tint=0):
    """textured quad facing -Y; rect px in the 4096 x 8192 boards atlas"""
    u0, v0, w, h = rect[0]/4096, rect[1]/8192, rect[2]/4096, rect[3]/8192; P = np.array([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], np.float32); U = np.array([(u0, v0+h), (u0+w, v0+h), (u0+w, v0), (u0, v0)])
    if back: P = P[[1, 0, 3, 2]]
    signs.append((P, np.tile([0, 1. if back else -1., 0], (4, 1)), U, np.tile([255, 255, 255, min(255, e*32)], (4, 1)), np.tile([mode, 0, tint, 0], (4, 1))))
G = GLB(); INFO = {}
def done(name, weld=True):
    global parts, signs; pr = []; F = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); tris = 0; bb = []
    if parts:
        P, N, C, M = [np.concatenate(q) for q in zip(*parts)]; key = np.concatenate([np.round(P*5000), np.round(N*60), C//2, M], 1).astype(np.int32); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        pr.append(dict(P=F(P[i]), N=F(N[i]), C=C[i], M=M[i], I=inv.reshape(-1), mat=0)); tris += len(inv)//3; bb.append(F(P))
    for L_, mt in ((signs, 2), (leaf_, 5)):
        if not L_: continue
        P, N, U, C, M = [np.concatenate(q) for q in zip(*L_)]; k = np.arange(len(P)//4)[:, None]*4; W_ = None
        if mt == 2: u4 = U.reshape(-1, 4, 2); lo, hi = u4.min(1), u4.max(1); W_ = np.repeat(np.concatenate([lo, hi-lo], 1), 4, 0)
        pr.append(dict(P=F(P), N=F(N), C=C, M=M, UV=U, W=W_, I=(k+np.array([[0, 1, 2, 0, 2, 3]])).ravel(), mat=mt)); tris += len(P)//2; bb.append(F(P))
    G.mesh(name, pr); b = np.concatenate(bb); INFO[name] = dict(tris=tris, min=b.min(0).round(3).tolist(), max=b.max(0).round(3).tolist()); parts, signs = [], []; leaf_.clear()
WHT, DK, GRY, STL = '#d8dadc', '#15171a', '#6d7276', '#9aa0a5'
R = lambda a, ax='X': Matrix.Rotation(a, 3, ax)
# ---- lamps
def lamp():
    box(-.2, -.2, 0, .2, .2, .55, PANEL, '#23262a', .03); rod((0, 0, .5), (0, 0, 8.6), .10, PLAIN, '#2a2e33', 10, .065); torus((0, 0, 3.2), .11, .02, 'z', col='#111111', n=12)
    pipe([(0, 0, 8.3), (0, -.5, 8.85), (0, -1.3, 9.1), (0, -2.9, 9.15)], .05, PLAIN, '#2a2e33', 2); box(-.16, -3.6, 9.06, .16, -2.6, 9.18, PLAIN, '#2a2e33', .03); box(-.12, -3.5, 9.045, .12, -2.7, 9.06, PLAIN, '#fff1d8', 0, emit=11)
    pipe([(0, 0, 5.2), (0, .5, 5.6), (0, 1.2, 5.65)], .035, PLAIN, '#2a2e33'); box(-.1, .8, 5.55, .1, 1.35, 5.64, PLAIN, '#2a2e33', .02); box(-.07, .85, 5.54, .07, 1.3, 5.55, PLAIN, '#ffd9a0', 0, emit=9)
    box(-.012, -.115, 2.2, .012, -.10, 6.8, PLAIN, '#ffffff', 0, emit=5, tint=1); box(-.35, .1, 3.7, .35, .13, 5.0, PLAIN, DK, .01); 0
    rod((-.4, .115, 5.05), (.4, .115, 5.05), .015); rod((-.4, .115, 3.65), (.4, .115, 3.65), .015)
lamp(); done('lamp')
rod((0, 0, 0), (0, 0, 5.2), .06, PLAIN, '#3b4a44', 8, .045); box(-.1, -.1, 0, .1, .1, .5, PLAIN, '#33403b', .02); pipe([(0, 0, 5.1), (0, -.35, 5.4), (0, -.9, 5.42)], .03, PLAIN, '#3b4a44', 2); rod((0, -.95, 5.2), (0, -.95, 5.42), .24, PLAIN, '#3b4a44', 14, .1); rod((0, -.95, 5.12), (0, -.95, 5.2), .19, PLAIN, '#d9ffe9', 14, emit=9); box(-.3, -.03, 3.2, .3, 0, 3.5, PLAIN, '#0a57a8', .01); sgn(-.3, 3.2, .3, 3.5, -.035, (0, 7808, 320, 160), .4); done('lamp2')
# ---- utility pole
def pole():
    rod((0, 0, 0), (0, 0, 10.6), .17, KERB, '#a5a39c', 12, .115, rough=160); box(-.171, -.171, 0, .171, .171, 0.02, KERB, '#777777', 0); rod((0, 0, .3), (0, 0, 2.0), .176, PLAIN, '#e0b400', 12); [rod((0, 0, .3+i*.4), (0, 0, .5+i*.4), .1785, PLAIN, '#111111', 12) for i in range(4)]
    for z in (9.55, 8.15): box(-1.0, -.05, z-.05, 1.0, .05, z+.05, RUST, '#8f9696', .01)
    for x in (-.7, 0, .7): rod((x, 0, 9.6), (x, 0, 9.78), .05, PLAIN, '#d9d6cb', 8, .03); ball((x, 0, 9.82), .05, PLAIN, '#d9d6cb', n=8)
    rod((.45, .1, 7.2), (.45, .1, 8.3), .27, PLAIN, '#7e868a', 14); [box(.45+.27*math.cos(a)-.012, .1+.27*math.sin(a)-.03, 7.3, .45+.27*math.cos(a)+.03, .1+.27*math.sin(a)+.03, 8.2, PLAIN, '#6e767a', 0) for a in np.arange(0, 6.2, .52)]; [rod((.35+i*.1, .1, 8.3), (.35+i*.1, .1, 8.48), .03, PLAIN, '#4a2c22', 6) for i in range(3)]; box(-.1, -.1, 7.5, .5, .1, 7.6, RUST, '#888888', .01)
    box(-.24, -.36, 5.6, .24, -.14, 6.3, PANEL, '#a9adaf', .02); box(-.17, -.30, 4.5, .17, -.14, 4.95, PANEL, '#c9cbca', .02); rod((.13, -.13, .2), (.13, -.13, 7.4), .028, PLAIN, '#55585a', 6); rod((-.12, -.14, .2), (-.12, -.14, 5.6), .022, PLAIN, '#2a2a2a', 6)
    for i in range(11): s = 1 if i % 2 else -1; rod((s*.1, 0, 2.6+i*.42), (s*.34, 0, 2.6+i*.42), .012, PLAIN, '#888888', 5)
    pipe([(.12, -.1, 7.2), (.5, -.5, 6.6), (.3, -.3, 6.1), (.1, -.2, 6.3)], .02, PLAIN, '#111111'); torus((-.25, -.2, 6.75), .2, .022, 'y', col='#0d0d0d', n=16); torus((-.25, -.23, 6.75), .17, .022, 'y', col='#0d0d0d', n=16)
    box(-.22, -.19, 2.2, .22, -.175, 3.3, PLAIN, DK, .005); 0
pole(); done('pole')
# ---- traffic signals (arm reaches over the road toward -y)
def traffic():
    rod((0, 0, 0), (0, 0, 6.3), .09, PLAIN, '#8d9396', 10, .07); box(-.16, -.16, 0, .16, .16, .35, PLAIN, '#6d7276', .03); rod((0, 0, 5.7), (0, -4.6, 6.0), .05, PLAIN, '#8d9396', 8); rod((0, 0, 6.2), (0, -2.6, 5.9), .025, PLAIN, '#8d9396', 6)
    for y, s in ((-3.9, 1),):
        box(-.09, y-.62, 5.48, .09, y+.62, 5.88, PLAIN, '#c9ccce', .04, 2)
        for i, c in enumerate(('#00ffb0', '#ffb000', '#ff1a10')):
            yy = y-.4+i*.4; e = 7 if i == 0 else 0
            rod((.09, yy, 5.68), (.115, yy, 5.68), .15, PLAIN, '#101010', 16); rod((.115, yy, 5.68), (.122, yy, 5.68), .13, PLAIN, c if e else '#1c1512', 16, emit=e); pipe([(.12+.16*0, yy+.15*math.cos(a), 5.68+.15*math.sin(a)) for a in np.linspace(.2, 2.94, 7)], .012, PLAIN, '#101010')
            c2 = ('#00ffb0', '#ffb000', '#ff1a10')[i]; e2 = 7 if i == 2 else 0
            rod((-.09, yy, 5.68), (-.115, yy, 5.68), .15, PLAIN, '#101010', 16); rod((-.115, yy, 5.68), (-.122, yy, 5.68), .13, PLAIN, c2 if e2 else '#1c1512', 16, emit=e2)
    box(-.45, .02, 2.5, -.12, .28, 3.2, PLAIN, '#23262a', .03); box(-.42, .015, 2.88, -.15, .022, 3.15, PLAIN, '#ff2010', 0, emit=5); box(-.42, .015, 2.54, -.15, .022, 2.81, PLAIN, '#081410', 0); box(-.1, -.14, 1.0, .1, -.08, 1.3, PLAIN, '#e0b400', .02); ball((0, -.15, 1.12), .035, PLAIN, '#ff2010', emit=4, n=8)
    box(-.02, -2.6, 4.75, .02, -1.0, 5.45, PLAIN, '#0a57a8', .01); signs.append((np.array([(.03, -2.55, 4.8), (.03, -1.05, 4.8), (.03, -1.05, 5.4), (.03, -2.55, 5.4)], np.float32), np.tile([1., 0, 0], (4, 1)), np.array([(640, 7968), (960, 7968), (960, 7808), (640, 7808)])/[4096, 8192], np.tile([255, 255, 255, 14], (4, 1)), np.zeros((4, 4))))
traffic(); done('traffic')
# ---- scooter & bike
def wheel(x, r, t, c=DK, spokes=0, w=.028):
    torus((x, 0, r), r-t, t, 'y', col='#0c0c0d', n=20, m=6, rough=200); torus((x, 0, r), r-t*2.1, .012, 'y', col=STL, n=20, m=4); rod((x, -.05, r), (x, .05, r), .03, col=STL)
    for a in np.arange(0, math.pi, math.pi/max(1, spokes)) if spokes else []: rod((x-math.cos(a)*(r-t*2), 0, r-math.sin(a)*(r-t*2)), (x+math.cos(a)*(r-t*2), 0, r+math.sin(a)*(r-t*2)), .0035 if spokes > 5 else .012, col=STL, v=4)
def scooter():
    T = dict(tint=1, rough=60)
    wheel(-.62, .235, .055, spokes=3); wheel(.60, .235, .055, spokes=3); box(-.72, -.13, .32, .02, .13, .72, PLAIN, '#ffffff', .09, 3, rot=R(.12, 'Y'), **T); box(-.78, -.15, .70, -.02, .15, .82, PLAIN, '#141416', .05, 3); box(-.1, -.15, .22, .40, .15, .30, PLAIN, '#141416', .03, 2); box(.34, -.19, .25, .44, .19, .95, PLAIN, '#ffffff', .05, 3, rot=R(-.28, 'Y'), **T); box(.50, -.08, .42, .72, .08, .52, PLAIN, '#ffffff', .05, 2, **T)
    rod((.58, -.08, .235), (.36, -.08, .95), .022, col=STL); rod((.58, .08, .235), (.36, .08, .95), .022, col=STL); box(.24, -.14, .92, .44, .14, 1.08, PLAIN, '#ffffff', .05, 3, **T); rod((.27, -.34, 1.08), (.27, .34, 1.08), .018, col='#111111'); ball((.45, 0, .98), .075, col='#fff4d8', emit=0); [pipe([(.27, s*.25, 1.08), (.25, s*.32, 1.32)], .008, col='#111111') for s in (-1, 1)]; [ball((.24, s*.33, 1.36), .055, col='#222428', s=(.4, 1, .7), rough=20) for s in (-1, 1)]
    rod((-.3, .15, .25), (-.82, .17, .33), .045, col=STL, v=10); box(-.84, -.08, .62, -.79, .08, .69, PLAIN, '#ff1505', .01, emit=1.2); box(-.98, -.17, .84, -.62, .17, 1.14, PLAIN, '#17181a', .03, 2)
def bike():
    wheel(-.52, .33, .018, spokes=9); wheel(.52, .33, .018, spokes=9); T = dict(tint=1, rough=60); f = lambda a, b, r=.016: rod(a, b, r, PLAIN, '#ffffff', 7, **T)
    bb, st, hd, hb = (-.08, 0, .29), (-.22, 0, .78), (.36, 0, .72), (.33, 0, .84); f(bb, st); f(st, hb); f(bb, hd, .019); f(bb, (-.52, .05, .33), .01); f(bb, (-.52, -.05, .33), .01); f(st, (-.52, .05, .33), .008); f(st, (-.52, -.05, .33), .008); f(hb, hd, .02); [rod(hd, (.52, s*.05, .33), .012, col=STL) for s in (-1, 1)]
    rod(st, (-.25, 0, .88), .012, col=STL); box(-.38, -.07, .87, -.12, .07, .92, PLAIN, '#111111', .025, 2); pipe([(.24, -.29, .98), (.34, -.1, 1.0), (.33, 0, .97), (.34, .1, 1.0), (.24, .29, .98)], .012, col=STL); rod((.33, 0, .84), (.33, 0, .98), .013, col=STL); torus((-.08, .04, .29), .085, .006, 'y', col=STL, n=16, m=4); [rod((-.08, s*.05, .29), (-.08+.12*s, s*.08, .29-.12*s), .009, col='#222222') for s in (-1, 1)]
    for z in (.62, .72, .84): pipe([(.44, -.16, z), (.72, -.14, z), (.72, .14, z), (.44, .16, z)], .005, col=STL, cyc=True)
    for y in np.linspace(-.13, .13, 5): rod((.72, y, .6), (.72, y, .84), .004, col=STL, v=4)
    pipe([(-.52+.35*math.cos(a), 0, .33+.36*math.sin(a)) for a in np.linspace(.3, 2.7, 9)], .018, PLAIN, '#ffffff', **T); rod((-.2, .06, .3), (-.3, .2, .0), .008, col=STL)
rod((0, 0, 0), (0, 0, .82), .055, PLAIN, '#26292c', 12); rod((0, 0, .82), (0, 0, .87), .055, PLAIN, '#26292c', 12, .02); rod((0, 0, .66), (0, 0, .72), .0565, PLAIN, '#ffffff', 12, emit=3.5, tint=1); done('bollard')
rod((0, 0, .03), (0, 0, .7), .15, PLAIN, '#e2380a', 14, .03, rough=100); box(-.2, -.2, 0, .2, .2, .035, PLAIN, '#e2380a', .01); rod((0, 0, .28), (0, 0, .4), .1145, PLAIN, '#e8e8e8', 14, .092); rod((0, 0, .5), (0, 0, .58), .076, PLAIN, '#e8e8e8', 14, .062); done('cone')
# ---- guard rail 2 m, jersey barrier 3 m, chevron board
for x in (-1, 0): rod((x, 0, 0), (x, 0, .86), .045, PLAIN, '#d9dcda', 10, rough=80)
for z in (.80, .52, .26): rod((-1.02, 0, z), (1.02, 0, z), .027 if z < .7 else .035, PLAIN, '#d9dcda', 8, rough=80)
box(-1.045, -.05, .68, -.955, -.044, .74, PLAIN, '#ff8a10', 0, emit=1.6); done('rail')
P = [(-.30, 0), (.30, 0), (.30, .08), (.15, .30), (.10, .82), (-.10, .82), (-.15, .30), (-.30, .08)]; import bmesh
me = bpy.data.meshes.new('b'); bm = bmesh.new(); f = bm.faces.new([bm.verts.new((-1.49, y, z)) for y, z in P]); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(2.98, 0, 0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.015, segments=1); bm.to_mesh(me); o = bpy.data.objects.new('b', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); grab(o, CONC, '#e6e3dc', ang=30)
for x in (-1.2, -.4, .4, 1.2): box(x-.2, -.128, .60, x+.2, -.118, .74, PLAIN, '#c3170f' if x in (-1.2, .4) else '#e8e8e8', 0, rot=R(.095, 'X'), rough=70)
box(-1.49, -.012, .82, 1.49, .012, .845, PLAIN, '#ffffff', 0, emit=5, tint=1); done('barrier')
box(-.55, -.04, .95, .55, .04, 1.75, PLAIN, '#0c0c0e', .02); [rod((x, 0, .8), (x, 0, .98), .025, col=STL) for x in (-.4, .4)]
for k in range(3): x = -.34+k*.34; [box(x-.045, -.05, z0, x+.045, -.042, z0+.36, PLAIN, '#ffb300', 0, emit=6, rot=R(s*.6, 'Y')) for z0, s in ((1.30, -1), (1.03, 1))]
done('chevron')
# ---- building modules
def ac():
    box(-.42, -.30, .05, .42, .02, .72, PLAIN, '#c9c8c0', .02, rough=110); rod((-.1, -.30, .385), (-.1, -.312, .385), .27, PLAIN, '#17181a', 20); [torus((-.1, -.316, .385), r, .006, 'y', col='#aaa9a2', n=18, m=3) for r in (.09, .17, .25)]; [rod((-.1-.27*math.cos(a), -.32, .385-.27*math.sin(a)), (-.1+.27*math.cos(a), -.32, .385+.27*math.sin(a)), .006, col='#aaa9a2', v=4) for a in np.arange(0, math.pi, .52)]
    [box(.24, -.305, .15+i*.08, .38, -.297, .18+i*.08, PLAIN, '#8b8a84', 0) for i in range(6)]; [box(x-.02, -.3, -.02, x+.02, .06, .05, RUST, '#8a8d8e', 0) for x in (-.3, .3)]; [rod((x, .04, -.02), (x, -.26, -.28), .012, RUST, '#8a8d8e', v=4) for x in ()]; pipe([(.42, -.1, .2), (.5, -.05, .1), (.5, .02, -.5), (.48, .03, -1.3)], .025, PLAIN, '#bab7aa')
def tank():
    [rod((x, y, 0), (x, y, 1.6), .06, RUST, '#7a7d7e', 6) for x in (-.9, .9) for y in (-.9, .9)]; [rod((-.9, y, .2), (.9, y, 1.5), .025, RUST, '#7a7d7e', 5) for y in (-.9, .9)]; box(-1.2, -1.2, 1.55, 1.2, 1.2, 1.7, RUST, '#7a7d7e', .02); rod((0, 0, 1.7), (0, 0, 3.7), 1.12, PANEL, '#c9d0d0', 24); [torus((0, 0, z), 1.13, .03, 'z', col='#8e9698', n=24) for z in (1.75, 2.35, 3.0, 3.65)]; rod((0, 0, 3.7), (0, 0, 4.1), 1.12, PANEL, '#c9d0d0', 24, .25); [rod((1.16, y, .2), (1.16, y, 3.9), .015, col='#8e9698', v=5) for y in (-.18, .18)]; [rod((1.16, -.18, z), (1.16, .18, z), .012, col='#8e9698', v=4) for z in np.arange(.5, 3.9, .32)]; pipe([(-.6, -.6, 1.7), (-.6, -1.3, 1.5), (-.6, -1.3, 0)], .05, RUST, '#7a7d7e')
def antenna():
    rod((0, 0, 0), (0, 0, 9), .06, col='#b03020', v=6, r2=.03); [rod((0, 0, 5.5), (math.cos(a)*2.2, math.sin(a)*2.2, 0), .008, col='#777777', v=3) for a in (0, 2.09, 4.19)]
    for z, l in ((8.4, .7), (7.9, .9), (7.4, .6), (6.6, .8)): rod((-l, 0, z), (l, 0, z), .012, col='#aaaaaa', v=4); [rod((x, -.18, z), (x, .18, z), .007, col='#aaaaaa', v=3) for x in np.linspace(-l, l, 5)]
    ball((0, 0, 9.05), .09, col='#ff1808', emit=10, n=8); [rod((.12*s, 0, 4.4), (.12*s, 0, 5.6), .07, PLAIN, '#d0d3d4', 8) for s in (-1, 1)]
def dish():
    me = bpy.data.meshes.new('d'); bm = bmesh.new(); vs = [bm.verts.new((r, 0, r*r*.45)) for r in (0, .12, .24, .36, .42)]; es = [bm.edges.new(q) for q in zip(vs, vs[1:])]; bmesh.ops.spin(bm, geom=vs+es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2*math.pi, steps=16); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=.012); bm.to_mesh(me); o = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(o); o.matrix_world = Matrix.Translation((0, -.25, .55))@Matrix.Rotation(1.0, 4, 'X'); bpy.context.view_layer.update(); grab(o, PLAIN, '#c5c8c8'); rod((0, 0, 0), (0, 0, .55), .025, col='#777777', v=6); rod((0, 0, .55), (0, -.25, .56), .02, col='#777777', v=5); rod((0, -.1, .3), (0, -.55, .8), .01, col='#777777', v=4); ball((0, -.56, .82), .045, col='#777777', n=6)
_ds = dish
def busstop():
    [rod((x, .6, 0), (x, .6, 2.5), .04, col='#2c3034') for x in (-1.9, 0, 1.9)]; box(-2.1, -.7, 2.5, 2.1, .8, 2.58, PLAIN, '#2c3034', .02); box(-2., -.6, 2.48, 2., .7, 2.5, PLAIN, '#e8f4ff', 0, emit=2.2); box(-1.5, .25, .42, 1.2, .58, .48, WOOD, '#b08050', .01); [rod((x, .42, 0), (x, .42, .42), .03, col='#2c3034') for x in (-1.2, 0, .9)]
    box(1.55, -.45, .25, 1.72, .55, 2.35, PLAIN, '#15171a', .02); 
    rod((-2.3, -.3, 0), (-2.3, -.3, 2.7), .04, col='#2c3034'); box(-2.55, -.34, 2.1, -2.05, -.28, 2.7, PLAIN, '#0a57a8', .01); sgn(-2.54, 2.3, -2.06, 2.6, -.345, (1600, 7808, 320, 160), 1.2)
busstop(); done('busstop')
# ---- harbour
def container():
    k = 40; L, W, H = 6.05, 2.43, 2.59; T = dict(tint=1, rough=110); box(-L, -W/2+.03, .12, L, W/2-.03, H-.04, CORR, '#ffffff', 0, **T)
    for x in (-L, L): [rod((x, y, 0), (x, y, H), .07, PLAIN, '#ffffff', 4, **T) for y in (-W/2+.06, W/2-.06)]
    for z in (.08, H-.06): [box(-L, y-.05, z-.08, L, y+.05, z+.06, PLAIN, '#ffffff', 0, **T) for y in (-W/2+.05, W/2-.05)]
    [rod((L+.03, y, .2), (L+.03, y, H-.2), .022, col='#bbbbbb', v=5) for y in (-.7, -.3, .3, .7)]; 0
def crane():
    C = '#c23a12'; leg = lambda x, y: box(x-.6, y-.6, 0, x+.6, y+.6, 30, PANEL, C, .05); [leg(x, y) for x in (-9, 9) for y in (-6, 8)]
    for y in (-6, 8): box(-9, y-.5, 14, 9, y+.5, 15.4, PANEL, C, .05); box(-9, y-.5, 29, 9, y+.5, 30.6, PANEL, C, .05); rod((-9, y, 15), (9, y, 29), .28, PANEL, C, 8)
    for x in (-3, 3): box(x-.5, -34, 30.6, x+.5, 22, 32.4, PANEL, C, .05); rod((x, 6, 46), (x, -30, 32.4), .14, col='#999999', v=6); rod((x, 6, 46), (x, 20, 32.4), .14, col='#999999', v=6); rod((x, -2, 32), (x, 6, 46), .4, PANEL, C, 8); rod((x, 10, 32), (x, 6, 46), .4, PANEL, C, 8)
    for y in np.arange(-32, 20, 5.): rod((-3, y, 32), (3, y+2.5, 32), .12, PANEL, C, 5)
    box(-2.4, 10, 32.5, 2.4, 18, 36.5, CORR, '#d8dadc', .05); box(-1.3, -14, 27.6, 1.3, -11, 30.4, PANEL, '#d8dadc', .05); box(-1.2, -14.05, 28.2, 1.2, -13.98, 29.8, PLAIN, '#bfe9ff', 0, emit=2); [rod((x, -18, 16), (x, -18, 31), .04, col='#333333', v=4) for x in (-2, 2)]; box(-3, -19.3, 14.6, 3, -16.8, 16, PANEL, '#e0b400', .05)
    for y in np.arange(-33, 21, 6.): box(-3.7, y-.2, 30.4, -3.5, y+.2, 30.6, PLAIN, '#ffd9a0', 0, emit=14); box(3.5, y-.2, 30.4, 3.7, y+.2, 30.6, PLAIN, '#ffd9a0', 0, emit=14)
    ball((0, 6, 46.6), .3, col='#ff1808', emit=14, n=8); ball((0, -34, 33), .3, col='#ff1808', emit=14, n=8)
crane(); done('crane')
# ---- train car (18 m along x)
def train():
    L, W = 8.9, 1.42; box(-L, -W, .9, L, W, 3.6, PLAIN, '#c4cad0', .16, 3, rough=50); box(-L+.1, -W+.25, 3.5, L-.1, W-.25, 3.85, PLAIN, '#8a9094', .12, 2)
    for s in (-1, 1):
        box(-L+.05, s*(W+.002)-.004, 1.0, L-.05, s*(W+.002)+.004, 1.25, PLAIN, '#ffffff', 0, tint=1, emit=.9); box(-L+.05, s*(W+.002)-.004, 3.22, L-.05, s*(W+.002)+.004, 3.32, PLAIN, '#ffffff', 0, tint=1, emit=.9)
        for i in range(12):
            x = -7.9+i*1.43; box(x-.5, s*(W+.004)-.005, 1.9, x+.5, s*(W+.004)+.005, 3.0, PLAIN, '#fff3d6', .0, emit=2.6)
            if random.random() < .6: h = random.uniform(.5, .9); w = .17; box(x+random.uniform(-.2, .2)-w, s*(W+.012)-.004, 1.9, x+w, s*(W+.012)+.004, 1.9+h, PLAIN, '#141210', .0)
        for x in (-5, 0, 5): box(x-.02, s*(W+.012)-.006, 1.05, x+.02, s*(W+.012)+.006, 3.2, PLAIN, '#40464a', 0)
    for x in (-6.2, 6.2): [torus((x+d, s*.75, .45), .34, .09, 'y', col='#26282a', n=14, m=5) for d in (-1, 1) for s in (-1, 1)]; box(x-1.6, -.9, .4, x+1.6, .9, .75, PLAIN, '#1a1c1e', .03)
    box(-4, -1.1, .4, 4, 1.1, .9, PANEL, '#33373a', .03)
train(); done('train')
box(8.7, -1.2, 1.9, 8.96, 1.2, 3.2, PLAIN, '#0a0c0f', .03, rough=20); [box(8.95, s*1.05-.22, 1.25, 8.98, s*1.05+.22, 1.45, PLAIN, '#fff4e0', 0, emit=14) for s in (-1, 1)]; box(8.95, -.5, 3.3, 8.98, .5, 3.52, PLAIN, '#ffb020', 0, emit=5); done('trainhead')
VAR = {}
def many(name, n, fn):
    for i in range(n): random.seed(i*97+len(name)*7+3); fn(i); done(f'{name}{i}')
    VAR[name] = n
def card(p, n, up, s, cell, col=(255, 255, 255), ao=255, sway=128, asp=1.):
    """leaf spray hanging from p: a quad in the plane (up, n x up), root at its lower edge"""
    n = np.array(n, float); n /= np.linalg.norm(n)+1e-9; up = np.array(up, float); up /= np.linalg.norm(up)+1e-9; r = np.cross(up, n); r /= np.linalg.norm(r)+1e-9; p = np.array(p, float); P = np.array([p-r*s*asp/2, p+r*s*asp/2, p+r*s*asp/2+up*s, p-r*s*asp/2+up*s], np.float32); u, v = cell % 4/4, cell//4/4; e = .004
    leaf_.append((P, np.tile(np.cross(r, up), (4, 1)), np.array([(u+e, v+.25-e), (u+.25-e, v+.25-e), (u+.25-e, v+e), (u+e, v+e)]), np.tile([*col, 255], (4, 1)), np.tile([sway, 0, 0, ao], (4, 1))))
def crown_leaves(tips, cells, n, s, col, c0, droop=0., flat=0., out=.7):
    cc = np.array(c0, float)
    for t, d in tips:
        for _ in range(n):
            p = np.array(t)+np.array([random.gauss(0, .13) for _ in range(3)]); o = p-cc; o /= np.linalg.norm(o)+1e-9; up = o*out+np.array(d)*.5+np.array([random.gauss(0, .45), random.gauss(0, .45), random.gauss(0, .3)-droop]); nn = o*.8+np.array([random.gauss(0, .55), random.gauss(0, .55), random.gauss(0, .3)+flat]); k = random.uniform(.72, 1.12); hgt = min(1, max(.45, .62+.38*(p[2]-cc[2]))); card(p, nn, up, s*random.uniform(.7, 1.25), random.choice(cells), tuple(int(min(255, 215*k*c)) for c in col), int(255*hgt*random.uniform(.75, 1)))
def limbs(p, d, l, r, depth, tips, bark, spread=.6, rise=.25, split=(2, 3), k=.72, wob=.14):
    P = [Vector(p)]; dd = Vector(d).normalized(); st = 4 if depth > 1 else 3
    for i in range(st): dd = (dd+Vector((random.gauss(0, wob), random.gauss(0, wob), rise*.3+random.gauss(0, wob*.5)))).normalized(); P.append(P[-1]+dd*l/st)
    for i in range(st): rod(P[i], P[i+1], r*(1-.32*i/st), WOOD, bark, 7 if r > .06 else 5 if r > .025 else 4, r*(1-.32*(i+1)/st), rough=190)
    if depth == 0: tips.append((tuple(P[-1]), tuple(dd))); tips.append((tuple((P[-1]+P[-2])/2), tuple(dd))); return
    if depth == 1: tips.append((tuple(P[-1]), tuple(dd)))
    n = random.randint(*split); a0 = random.uniform(0, 6.28); side = dd.orthogonal().normalized()
    for i in range(n): a = a0+i*6.283/n+random.uniform(-.4, .4); v = (dd+(Matrix.Rotation(a, 3, dd)@side)*spread*random.uniform(.7, 1.25)+Vector((0, 0, rise))).normalized(); limbs(P[-1], v, l*k*random.uniform(.8, 1.15), r*.62, depth-1, tips, bark, spread, rise, split, k, wob)
def tree(i):
    tips = []; pit = i % 4
    if i < 2: limbs((0, 0, 0), (random.gauss(0, .06), 0, 1), 2.4, .12, 3, tips, '#6a5a4a', .62, .22, (3, 3)); crown_leaves(tips, [0, 1], 3, .72, (1, 1.05, .9), (0, 0, 3.6))
    elif i < 4: limbs((0, 0, 0), (0, random.gauss(0, .04), 1), 2.8, .13, 3, tips, '#7a6e60', .42, .42, (3, 3), .66); crown_leaves(tips, [2, 3], 3, .62, (1, 1, 1) if i == 2 else (.72, .95, .6), (0, 0, 4))
    elif i == 4: limbs((0, 0, 0), (.25, .05, 1), 1.5, .11, 3, tips, '#5a4c44', .95, .08, (3, 3), .8, .22); crown_leaves(tips, [4, 5], 3, .60, (1, 1, 1), (0, 0, 2.4), 0, .6)
    elif i == 5:                                      # pine, trained in clouds
        limbs((0, 0, 0), (.45, 0, 1), 1.5, .14, 0, tips, '#6a4a3a', .5); P = Vector((0, 0, 0)); d = Vector((.35, .1, 1)); pts = [Vector((0, 0, 0)), Vector((.42, .05, 1.1)), Vector((.25, -.1, 2.1)), Vector((-.15, 0, 3.0)), Vector((.05, .08, 3.9))]; [rod(a, b, .13-.022*q, WOOD, '#6a4a3a', 7, .11-.022*q) for q, (a, b) in enumerate(zip(pts, pts[1:]))]; tips = []
        for q, (a, h, l) in enumerate(((0., 1.6, 1.3), (2.4, 2.1, 1.5), (4.3, 2.7, 1.2), (1.2, 3.1, 1.0), (3.4, 3.5, .8), (0, 4.0, .2))):
            b = Vector((.2+math.cos(a)*l, math.sin(a)*l, h+.12)); rod((.1, 0, h-.25), b, .05, WOOD, '#6a4a3a', 5, .025)
            for _ in range(20): z = random.uniform(0, .22); rr_ = random.uniform(0, .62); t = random.uniform(0, 6.28); card((b[0]+rr_*math.cos(t), b[1]+rr_*math.sin(t), b[2]+z), (random.gauss(0, .5), random.gauss(0, .5), 1.2), (math.cos(t), math.sin(t), .9), random.uniform(.4, .62), random.choice([6, 7]), (205, 215, 200), int(255*random.uniform(.6, 1)))
    elif i == 6: limbs((0, 0, 0), (.1, 0, 1), 2.3, .15, 2, tips, '#6e6252', .7, .3, (4, 5), .75); [[card((t[0][0]+random.gauss(0, .3), t[0][1]+random.gauss(0, .3), t[0][2]+random.uniform(-.1, .35)), (random.gauss(0, 1), random.gauss(0, 1), 0), (random.gauss(0, .1), random.gauss(0, .1), -1), random.uniform(1.4, 2.3), random.choice([8, 9]), (205, 215, 190), int(255*random.uniform(.6, 1)), 255, .55) for _ in range(4)] for t in tips]
    elif i == 7: limbs((0, 0, 0), (-.1, .05, 1), 1.7, .13, 3, tips, '#4e3e3a', .78, .16, (3, 3), .78, .2); crown_leaves(tips, [10, 11], 3, .66, (1.05, 1, 1.02), (0, 0, 3))
    elif i == 8:
        for q in range(11):
            a = random.uniform(0, 6.28); r = random.uniform(.05, .5); h = random.uniform(3.4, 5.6); x, y = r*math.cos(a), r*math.sin(a); lx, ly = x*2.1, y*2.1; P = [(x+(lx-x)*t*t, y+(ly-y)*t*t, h*t) for t in np.linspace(0, 1, 5)]; [rod(a_, b_, .032-.004*k, PLAIN, '#6a8a3a', 6, .028-.004*k) for k, (a_, b_) in enumerate(zip(P, P[1:]))]
            for k in range(9): t = random.uniform(.38, 1); p = [np.interp(t, np.linspace(0, 1, 5), [q_[c] for q_ in P]) for c in range(3)]; b = random.uniform(0, 6.28); card(p, (random.gauss(0, 1), random.gauss(0, 1), .4), (math.cos(b), math.sin(b), random.uniform(-.2, .5)), random.uniform(.6, .95), random.choice([12, 13]), (210, 225, 190), int(255*random.uniform(.55, 1)), 200)
    if pit == 0: box(-.6, -.6, -.02, .6, .6, .03, GRAT, '#6a5a50', .01)
    elif pit == 1: rod((0, 0, 0), (0, 0, .42), .62, STONE, '#c8c4bc', 20, .62); rod((0, 0, .42), (0, 0, .43), .54, PLAIN, '#2a1c12', 20)
    elif pit == 2: [box(a*.55-.05, -.6, 0, a*.55+.05, .6, .3, STONE, '#b8b0a4', .01) for a in (-1, 1)]; [box(-.6, a*.55-.05, 0, .6, a*.55+.05, .3, STONE, '#b8b0a4', .01) for a in (-1, 1)]; box(-.5, -.5, 0, .5, .5, .22, PLAIN, '#2a1c12', 0)
    else: [rod((.55*math.cos(a), .55*math.sin(a), 0), (.16*math.cos(a), .16*math.sin(a), 1.35), .035, WOOD, '#a08a68', 6) for a in (.4, 2.5, 4.6)]
many('tree', 9, tree)
def vending(i):
    c = ['#dfe6ea', '#a3120c', '#0b3486', '#1b1e22', '#0c6a3a', '#7a4a2a', '#e0b41a', '#9fd4f0', '#241510', '#e06a9a', '#4a128a', '#e4dcc8', '#26262a', '#c8ccd0', '#0a6a72', '#3a3a42'][i]; h = [1.92, 1.83, 1.98][i % 3]; w = [.52, .50, .58, .46][i % 4]; dp = [.38, .34, .42][i % 3]
    box(-w, -dp, .05, w, dp, h, PLAIN, c, .035, 2, rough=70); box(-w+.02, -dp+.02, 0, w-.02, dp-.04, .06, PLAIN, '#111111', 0); sgn(-w+.035, .10, w-.035, h-.035, -dp-.007, (i*256, 7168, 256, 512), 1.35+.1*(i % 4)); box(-w, -dp-.02, h-.06, w, -dp+.02, h+.01, PLAIN, c, .008)
    if i % 4 == 1: box(-w, -dp-.12, h, w, dp, h+.16, PLAIN, c, .02); box(-w+.05, -dp-.125, h+.03, w-.05, -dp-.12, h+.13, PLAIN, '#ffffff', 0, emit=2)
    if i % 5 == 2: box(w+.03, -.2, 0, w+.36, .2, .75, PLAIN, '#3a6a4a', .03); [rod((w+.195, -.205, .55), (w+.195, -.21, .55), .07, col='#0a0a0a', v=12)]
    if i % 3 == 0: [ball((random.uniform(-w, w)*.8, 0, h+.05+random.uniform(0, .02)), .035, col=random.choice(['#c02020', '#d8d8d8', '#1a5aa0']), s=(1, 1, 1.7), n=6) for _ in range(3)]
many('vending', 16, vending)
_sc = scooter
def scooter_(i):
    _sc()
    if i == 1: box(-1.02, -.24, .82, -.55, .24, 1.28, PLAIN, '#e8e4d8', .03, 2); box(-1.03, -.18, 1.0, -1.015, .18, 1.16, PLAIN, '#c02818', 0)
    if i == 2: box(.42, -.2, .98, .70, .2, 1.18, GRAT, '#9a9a9a', .02); box(.20, -.20, 1.05, .24, .20, 1.62, PLAIN, '#a8c8d0', .02, rough=20)
    if i == 3: box(-.95, -.3, .5, .55, .3, 1.02, PLAIN, '#6a7a88', .16, 3, rough=200); box(-.2, -.36, .2, .75, .36, 1.32, PLAIN, '#6a7a88', .2, 3, rot=R(.2, 'Y'), rough=200)
many('scooter', 4, scooter_)
_bk = bike
def bike_(i):
    _bk()
    if i == 1: box(-.72, -.17, .72, -.36, .17, .78, PLAIN, '#22252a', .02); box(-.74, -.17, .78, -.68, .17, 1.12, PLAIN, '#c04a3a', .03); box(-.70, -.17, .78, -.4, -.14, .98, PLAIN, '#c04a3a', .02); box(-.70, .14, .78, -.4, .17, .98, PLAIN, '#c04a3a', .02)
    if i == 2: box(-.86, -.26, .68, -.34, .26, 1.12, PLAIN, '#e0b020', .03, 2)
    if i == 3: 
        for k in range(len(parts)): P, N, C, M = parts[k]; a = 1.42; ca, sa = math.cos(a), math.sin(a); f = lambda V, o=0: np.stack([V[:, 0], V[:, 1]*ca-V[:, 2]*sa, V[:, 1]*sa+V[:, 2]*ca+o], 1); parts[k] = (f(P, .08), f(N), C, M)
many('bike', 4, bike_)
def lantern(i):
    def ribs(LP, n=12, dark='#701005', e=2.4):
        for (r0, z0), (r1, z1) in zip(LP, LP[1:]): rod((0, 0, z0), (0, 0, z1), r0, PLAIN, '#ff3010', n, r1, emit=e, tint=1)
        for r, z in LP[1:-1]: rod((0, 0, z-.006), (0, 0, z+.006), r+.004, PLAIN, dark, n)
        rod((0, 0, LP[-1][1]-.02), (0, 0, LP[-1][1]+.03), LP[-1][0]+.02, col='#111111', v=8); rod((0, 0, LP[0][1]-.03), (0, 0, LP[0][1]+.02), LP[0][0], col='#111111', v=8)
    if i == 0: ribs([(.11, -.76), (.20, -.68), (.262, -.55), (.275, -.42), (.262, -.29), (.20, -.16), (.11, -.08)])
    if i == 1: ribs([(.10, -1.02), (.17, -.95), (.19, -.8), (.19, -.62), (.19, -.44), (.19, -.26), (.17, -.12), (.10, -.06)])
    if i == 2: ribs([(.10, -.58), (.24, -.52), (.33, -.42), (.36, -.32), (.33, -.22), (.24, -.12), (.10, -.06)], 14)
    if i == 3: box(-.17, -.17, -.62, .17, .17, -.1, PLAIN, '#ff3010', 0, emit=2.0, tint=1); [box(x-.012, y-.012, -.64, x+.012, y+.012, -.08, WOOD, '#3a2818', 0) for x in (-.17, .17) for y in (-.17, .17)]; [box(-.19, -.19, z-.012, .19, .19, z+.012, WOOD, '#3a2818', 0) for z in (-.63, -.09)]
    if i == 4: ribs([(.05, -.52), (.15, -.48), (.21, -.40), (.235, -.30), (.21, -.20), (.15, -.12), (.05, -.08)], 14, '#c8a890', 2.8)
    if i == 5: ribs([(.13, -.66), (.17, -.55), (.24, -.42), (.30, -.28), (.27, -.16), (.13, -.08)], 14, '#b8a088')
    if i == 6: ribs([(.08, -1.3), (.13, -1.24), (.145, -1.0), (.145, -.75), (.145, -.5), (.145, -.25), (.13, -.12), (.08, -.06)], 10, '#401008')
    if i == 7: rod((0, 0, -.6), (0, 0, -.12), .26, PLAIN, '#ff3010', 6, .20, emit=2.2, tint=1); [torus((0, 0, z), r, .014, 'z', col='#1a1410', n=6, m=4) for z, r in ((-.6, .262), (-.12, .205))]; [rod((.262*math.cos(a), .262*math.sin(a), -.6), (.205*math.cos(a), .205*math.sin(a), -.12), .012, col='#1a1410', v=4) for a in np.arange(0, 6.2, 1.047)]
    if i in (0, 2): rod((0, 0, -1.05), (0, 0, LP_(i)), .02, col='#d0a020', v=4)
    rod((0, 0, -.06), (0, 0, .02), .008, col='#111111', v=4)
LP_ = lambda i: -.76 if i == 0 else -.58
many('lantern', 8, lantern)
_ac = ac
def ac_(i):
    if i == 0: _ac(); return
    if i == 1: _ac(); box(-.5, -.36, .74, .5, .04, .78, CORR, '#8a9a90', 0); [rod((-.1+.27*math.cos(a), -.33, .385+.27*math.sin(a)), (-.1, -.33, .385), .006, col='#777770', v=4) for a in np.arange(0, 6, .8)]; return
    if i == 2:
        box(-.36, -.28, .02, .36, .02, .95, PLAIN, '#d4d4cc', .02, rough=110); [(rod((0, -.28, z), (0, -.292, z), .2, PLAIN, '#17181a', 18), torus((0, -.296, z), .13, .006, 'y', col='#aaa9a2', n=14, m=3), rod((-.2, -.3, z), (.2, -.3, z), .006, col='#aaa9a2', v=4), rod((0, -.3, z-.2), (0, -.3, z+.2), .006, col='#aaa9a2', v=4)) for z in (.27, .70)]; [box(x-.02, -.28, -.05, x+.02, .06, .02, RUST, '#8a5a40', 0) for x in (-.28, .28)]; pipe([(.36, -.1, .2), (.44, 0, .1), (.44, .02, -.9)], .022, PLAIN, '#d8d8cc'); return
    if i == 3:
        box(-.34, -.42, .0, .34, .1, .42, PLAIN, '#b8b4a4', .015, rough=130); [box(-.31, -.425, .05+k*.045, .02, -.42, .075+k*.045, PLAIN, '#6a685e', 0) for k in range(7)]; box(.06, -.425, .05, .3, -.42, .36, PLAIN, '#8a887c', 0); rod((-.3, -.05, 0), (-.3, .0, -.35), .012, RUST, '#7a6a5a', 4); rod((.3, -.05, 0), (.3, .0, -.35), .012, RUST, '#7a6a5a', 4); return
    if i == 4: _ac(); box(-.52, -.40, -.06, .52, .03, -.02, RUST, '#7a5a48', 0); [rod((x, -.4, -.04), (x, -.4, .82), .012, RUST, '#7a5a48', 4) for x in np.linspace(-.5, .5, 7)]; [rod((-.5, -.4, z), (.5, -.4, z), .012, RUST, '#7a5a48', 4) for z in (.4, .82)]
many('ac', 5, ac_)
def dish_(i):
    _ds(); k = [1., 1.5, .8, 1.9][i]
    for q in range(len(parts)): P, N, C, M = parts[q]; C = C.copy(); C[:, :3] = 255; M = M.copy(); parts[q] = (P*k, N, C, M)
    if i == 1: rod((0, 0, -.1), (0, 0, -1.3), .03, RUST, '#7a7d7e', 6)
    if i == 2: box(-.05, -.5, -.05, .05, -.38, .05, PLAIN, '#3a3c40', .01)
    if i == 3: [rod((a*.5, -.05, -.5), (0, .3, .1), .02, RUST, '#7a7d7e', 5) for a in (-1, 0, 1)]
many('dish', 4, dish_)
def laundry_(i):
    zt = 1.9; rod((-1.2, 0, zt), (1.2, 0, zt), .012, col='#c8d0d4', v=5); x = -1.1; pal = random.sample(['#c9cdd0', '#7d97b0', '#a8443c', '#d8c9a8', '#44566a', '#b98aa0', '#e0b040', '#4a7a5a', '#2a2c34', '#e8e4dc', '#c86a30', '#6a4a7a'], 5)
    def cloth(P, c): Q = np.array(P, np.float32); t = Q[[0, 1, 2, 0, 2, 3]]; nn = np.cross(Q[1]-Q[0], Q[3]-Q[0]); nn /= np.linalg.norm(nn)+1e-9; T = int(c == pal[0]); c = '#ffffff' if T else c; raw(t, np.tile(nn, (6, 1)), PLAIN, c, 0, T, 220); raw(t[::-1], np.tile(-nn, (6, 1)), PLAIN, c, 0, T, 220)
    while x < .85:
        c = random.choice(pal); k = random.choice(['shirt', 'towel', 'trousers', 'sheet', 'socks', 'futon', 'shirt'])
        w = dict(shirt=.5, towel=.34, trousers=.34, sheet=.95, socks=.3, futon=1.1)[k]; w = min(w, 1.15-x)
        if k == 'shirt': y = random.uniform(-.05, .05); cloth([(x+.1, y, zt-.68), (x+w-.1, -y, zt-.68), (x+w-.1, 0, zt-.03), (x+.1, 0, zt-.03)], c); cloth([(x-.02, y, zt-.33), (x+.12, 0, zt-.40), (x+.12, 0, zt-.04), (x+.09, 0, zt-.03)], c); cloth([(x+w-.12, 0, zt-.40), (x+w+.02, y, zt-.33), (x+w-.09, 0, zt-.03), (x+w-.12, 0, zt-.04)], c)
        elif k == 'trousers': [cloth([(x+a, .03, zt-.92), (x+a+w*.42, -.02, zt-.92), (x+a+w*.5, 0, zt), (x+a, 0, zt)], c) for a in (0, w*.5)]
        elif k == 'socks': [cloth([(x+a, .02, zt-.24), (x+a+.09, 0, zt-.24), (x+a+.07, 0, zt), (x+a, 0, zt)], random.choice(pal)) for a in (0, .11, .22)]
        else:
            h = dict(towel=.6, sheet=1.25, futon=.95)[k]*random.uniform(.85, 1.1); n = max(2, int(w/.16)); X = np.linspace(x, x+w, n+1); ph = random.uniform(0, 6)
            for a, b in zip(X, X[1:]): ya, yb = [.045*math.sin(q*13+ph) for q in (a, b)]; cloth([(a, ya*1.8, zt-h), (b, yb*1.8, zt-h), (b, yb*.3, zt), (a, ya*.3, zt)], c)
            if k == 'futon': box(x, -.06, zt-.5, x+w, .06, zt+.05, PLAIN, c, .04, 2, rough=220)
        x += w+random.uniform(.03, .22)
many('laundry', 16, laundry_)
def bins_(i):
    if i == 0: [(rod((x, 0, 0), (x, 0, .72), .16, PLAIN, '#ffffff' if k == 0 else c, 14, .19, tint=int(k == 0)), rod((x, 0, .72), (x, 0, .80), .2, PLAIN, c, 14, .15)) for k, (x, c) in enumerate(((-.42, '#2b5a86'), (0, '#3f7a4a'), (.42, '#8a8f92')))]
    if i == 1: box(-.55, -.3, .08, .55, .3, .95, PLAIN, '#ffffff', .03, tint=1, rough=110); box(-.58, -.34, .95, .58, .32, 1.02, PLAIN, '#2a2c30', .02, rot=R(-.06, 'X')); [rod((x, -.25, .08), (x-.05, -.25, .08), .08, col='#101010', v=10) for x in (-.45, .5)]
    if i == 2: [rod((x, y, 0), (x, y, 1.0), .015, RUST, '#8a8f92', 4) for x in (-.7, .7) for y in (-.3, .3)]; [box(-.7, y-.01, 0, .7, y+.01, 1.0, GRAT, '#8a9a90', 0) for y in (-.3, .3)]; [ball((random.uniform(-.5, .5), random.uniform(-.15, .15), .2+k*.09), .22, PLAIN, random.choice(['#c8d0d6', '#e0dcc0', '#a8c0d0']), (1, .9, .8), 9, rough=50) for k in range(7)]
    if i == 3: rod((0, 0, 0), (0, 0, .85), .29, PLAIN, '#ffffff', 16, .29, tint=1, rough=150); [torus((0, 0, z), .295, .014, 'z', col='#3a3c40', n=18, m=4) for z in (.05, .3, .56, .83)]; rod((0, 0, .85), (.0, .05, .92), .31, col='#6a6e72', v=16, r2=.1)
many('bins', 4, bins_)
def crates_(i):
    for a in range(random.randint(2, 4)):
        for k in range(random.randint(1, 4)): z = k*.32; x = -.6+a*.46; j = random.uniform(-.03, .03); T = dict(tint=1) if (a+k) % 2 == 0 else {}; c = '#ffffff' if T else random.choice(['#c9a400', '#a51f14', '#1c4e9e', '#d8d8d0']); box(x-.21+j, -.17, z, x+.21+j, .17, z+.30, PLAIN, c, .015, **T); box(x-.18+j, -.18, z+.1, x+.18+j, -.165, z+.2, PLAIN, '#111111', 0); box(x-.18+j, -.14, z+.29, x+.18+j, .14, z+.303, PLAIN, '#0b0b0b', 0); [rod((x-.14+q*.095+j, 0, z+.1), (x-.14+q*.095+j, 0, z+.36), .03, col=['#3a2010', '#123a1c'][i % 2], v=6, r2=.014) for q in range(4)] if k == 0 and random.random() < .5 else None
many('crates', 5, crates_)
def pot_(i):
    if i % 3 == 0: rod((0, 0, 0), (0, 0, .42), .19, PLAIN, '#ffffff', 14, .25, tint=1); torus((0, 0, .42), .25, .02, 'z', col='#ffffff', n=14, m=4, tint=1); z = .42
    elif i % 3 == 1: box(-.22, -.22, 0, .22, .22, .46, PLAIN, '#ffffff', .02, tint=1); z = .46
    else: ball((0, 0, .24), .28, PLAIN, '#ffffff', (1, 1, .85), 14, tint=1); rod((0, 0, .4), (0, 0, .5), .16, PLAIN, '#ffffff', 14, .2, tint=1); z = .48
    rod((0, 0, z-.03), (0, 0, z-.02), .18, col='#20140c', v=12); cells = [[0, 1], [14, 15], [12, 13], [4, 5], [14, 15], [6, 7], [10, 11]][i]; n = [26, 34, 22, 26, 40, 24, 26][i]; h = [.35, .3, .7, .45, .25, .4, .4][i]
    if i in (2, 3, 6): [rod((0, 0, z), (random.uniform(-.1, .1), random.uniform(-.1, .1), z+h), .012, WOOD, '#5a4a3a', 4) for _ in range(3)]
    for _ in range(n): a = random.uniform(0, 6.28); t = random.uniform(0, 1); r = .04+.13*t; card((r*math.cos(a), r*math.sin(a), z+h*random.uniform(0, 1)*(i in (2, 3, 6))), (math.cos(a)+random.gauss(0, .5), math.sin(a)+random.gauss(0, .5), .5), (math.cos(a)*random.uniform(.3, 1.2), math.sin(a)*random.uniform(.3, 1.2), 1), random.uniform(.28, .5), random.choice(cells), (215, 220, 210), int(255*random.uniform(.6, 1)))
many('pot', 7, pot_)
def planter_(i):
    if i % 2: rod((0, 0, 0), (0, 0, .6), .62, STONE, '#ffffff', 22, .72); rod((0, 0, .58), (0, 0, .6), .62, col='#2a1a10', v=20); X = lambda: (lambda a, r: (r*math.cos(a), r*math.sin(a)))(random.uniform(0, 6.28), .5*random.random()**.5); torus((0, 0, .1), .645, .02, 'z', col='#ffffff', n=28, m=4, emit=4, tint=1)
    else: box(-1.1, -.35, 0, 1.1, .35, .55, STONE if i == 0 else WOOD, '#ffffff', .02, 2); box(-1.02, -.28, .5, 1.02, .28, .56, PLAIN, '#2a1a10', 0); X = lambda: (random.uniform(-.98, .98), random.uniform(-.24, .24)); box(-1.1, -.36, .06, 1.1, -.352, .09, PLAIN, '#ffffff', 0, emit=4, tint=1)
    cells = [[14, 15], [0, 1], [10, 11], [4, 5]][i]
    for _ in range(64): x, y = X(); card((x, y, .56), (random.gauss(0, 1), random.gauss(0, 1), .5), (random.gauss(0, .5), random.gauss(0, .5), 1), random.uniform(.35, .62), random.choice(cells+[14, 15]), (215, 220, 210), int(255*random.uniform(.55, 1)))
many('planter', 4, planter_)
SKIN = ['#c89878', '#8a5a40', '#e0b090', '#a87050']
def person(i):
    um = i in (0, 1, 3, 5, 7); sk = SKIN[i % 4]; tr = ['#15171c', '#2a2e3a', '#4a4038', '#1c2430'][i % 4]; walk = [.0, .16, .05, .22, 0, .1, .18, .0][i]; hh = [1.0, .97, 1.04, .95, 1.02, .92, 1, .98][i]
    for s in (-1, 1): rod((s*.085, s*walk, .06), (s*.09, 0, .86), .058, PLAIN, tr, 8, .085, rough=200); box(s*.085-.045, s*walk-.17, 0, s*.085+.045, s*walk+.08, .09, PLAIN, '#0c0c0e', .02)
    coat = i in (1, 3, 6); rod((0, 0, .55 if coat else .80), (0, 0, 1.18), .2 if coat else .15, PLAIN, '#ffffff', 10, .165, tint=1, rough=200); ball((0, 0, 1.27), .185, PLAIN, '#ffffff', (1.12, .72, .95), 12, tint=1, rough=200); rod((0, 0, 1.38), (0, -.01, 1.5), .05, col=sk, v=8); ball((0, -.015, 1.60), .105, col=sk, s=(.86, .98, 1.12), n=12); hair = ['#0e0c0c', '#2a1a12', '#6a6a6e', '#3a1a1a'][i % 4]; ball((0, .012, 1.635), .114, col=hair, s=(.9, 1, 1.0), n=12); ball((0, -.055, 1.585), .083, col=sk, s=(.85, .9, 1.1), n=10)
    if i in (1, 5): ball((0, .09, 1.50), .10, col=hair, s=(.9, .6, 1.4), n=10)
    if um:
        a = (-.17, -.24, 1.12); rod((-.2, 0, 1.33), (-.26, -.06, 1.08), .05, PLAIN, '#ffffff', 7, .042, tint=1); rod((-.26, -.06, 1.08), a, .042, PLAIN, '#ffffff', 7, .032, tint=1); ball(a, .042, col=sk, n=7); rod((a[0], a[1], .95), (a[0]+.06, a[1]+.05, 2.02), .009, col='#aaaaaa', v=5); c = [('#e8f4f8', 40), ('#15171c', 90), None, ('#c8283a', 90), None, ('#e0c040', 90), None, ('#3a6aa8', 90)][i]; n = 8; A = np.array([(a[0]+.06, a[1]+.05, 2.03)]); ring = [np.array([(a[0]+.06+r*math.cos(q*6.2832/n), a[1]+.05+r*math.sin(q*6.2832/n), z) for q in range(n)]) for r, z in ((.32, 1.96), (.52, 1.80))]
        for q in range(n): 
            e = (q+1) % n; T = np.array([A[0], ring[0][q], ring[0][e], ring[0][q], ring[1][q], ring[1][e], ring[0][q], ring[1][e], ring[0][e]], np.float32); nn = np.cross(T[1::3]-T[0::3], T[2::3]-T[0::3]); nn /= np.linalg.norm(nn, axis=1)[:, None]; nn = np.repeat(nn, 3, 0); raw(T, nn, PLAIN, c[0], .12 if i == 0 else 0, 0, c[1]); raw(T[::-1], -nn[::-1], PLAIN, c[0], .12 if i == 0 else 0, 0, c[1])
        rod((.2, 0, 1.33), (.235, .02+walk*.6, .84), .05, PLAIN, '#ffffff', 7, .036, tint=1); ball((.237, .02+walk*.6, .80), .042, col=sk, n=7)
    else:
        for s in (-1, 1): e = (s*.25, -.02+s*walk*.5, 1.06); h = (s*.12, -.2, 1.16) if i == 2 and s > 0 else (s*.235, -.06-s*walk*.7, .83); rod((s*.2, 0, 1.33), e, .05, PLAIN, '#ffffff', 7, .042, tint=1); rod(e, h, .042, PLAIN, '#ffffff', 7, .032, tint=1); ball(h, .042, col=sk, n=7)
        if i == 2: box(.06, -.27, 1.14, .13, -.25, 1.27, col='#101010', b=.006); box(.065, -.249, 1.15, .125, -.247, 1.26, col='#bfe4ff', b=0, emit=2.5)
        if i == 4: box(.18, -.1, .5, .34, .1, .82, PLAIN, '#d8d0b8', .02)
        if i == 6: box(-.14, .1, .95, .14, .24, 1.36, PLAIN, '#3a5a4a', .05, 2)
    for k in range(len(parts)): P, N, C, M = parts[k]; parts[k] = (P*[1, 1, hh], N, C, M)
many('person', 8, person)
def cat(i):
    c = ['#15131a', '#c87a3a', '#d8d4cc', '#6a6a70', '#3a2a20'][i]; c2 = ['#15131a', '#f0e0c8', '#3a3230', '#c8c8cc', '#c89a5a'][i]
    if i in (0, 1, 3):      # sitting
        ball((0, .05, .12), .125, col=c, s=(.85, 1.15, 1), n=12); ball((0, -.03, .23), .085, col=c, s=(.85, .8, 1.35), n=10); ball((0, -.075, .375), .07, col=c, s=(1.05, .95, .92), n=12); ball((0, -.125, .36), .03, col=c2, n=8); [rod((s*.035, -.07, .42), (s*.05, -.07, .485), .026, col=c, v=5, r2=.002) for s in (-1, 1)]; [rod((s*.035, -.1, .0), (s*.035, -.06, .2), .022, col=c2, v=6) for s in (-1, 1)]; [ball((s*.026, -.135, .385), .009, col='#e8e060', emit=.9, n=6) for s in (-1, 1)]; pipe([(.03, .17, .05), (.13, .17, .04), (.17, .06, .035), (.12, -.05, .03)], .02, col=c)
    elif i == 2:            # walking
        ball((0, .02, .22), .095, col=c, s=(.8, 1.9, .9), n=12); ball((0, -.21, .30), .065, col=c, n=12); ball((0, -.26, .285), .026, col=c2, n=8); [rod((s*.033, -.2, .345), (s*.046, -.2, .405), .024, col=c2, v=5, r2=.002) for s in (-1, 1)]; [rod((s*.045, y+dy, 0), (s*.04, y, .2), .018, col=c, v=6, r2=.03) for s, y, dy in ((-1, -.13, -.06), (1, -.13, .05), (-1, .14, .06), (1, .14, -.05))]; pipe([(0, .19, .25), (0, .27, .34), (0, .27, .46), (0, .22, .52)], .017, col=c2)
    else: torus((0, 0, .07), .095, .075, 'z', col=c, n=18, m=8); ball((.05, -.12, .10), .06, col=c, n=10); [rod((.05+s*.03, -.12, .14), (.05+s*.042, -.12, .195), .022, col=c, v=5, r2=.002) for s in (-1, 1)]
many('cat', 5, cat)
def bags(i): [ball((random.uniform(-.5, .5), random.uniform(-.16, .16), .18+.1*(k % 3)), random.uniform(.17, .27), PLAIN, '#ffffff' if k % 2 else random.choice(['#d8dcd8', '#e8e0b0', '#2a2c32']), (1, .9, random.uniform(.75, 1.05)), 9, tint=k % 2, rough=50) for k in range(3+i*2)]
many('bags', 3, bags)
def boxes(i):
    for k in range(4+i*2): w, d_, h = random.uniform(.3, .6), random.uniform(.28, .45), random.uniform(.2, .42); x, z = random.uniform(-.5, .5), [0, 0, .36, .7][k % 4]; c = random.choice(['#a87a48', '#b88a58', '#c8a070', '#d8d4c8', '#8ab0c0' if i == 2 else '#a07040']); box(x-w/2, -d_/2, z, x+w/2, d_/2, z+h, PLAIN, c, .006, rot=R(random.uniform(-.15, .15), 'Z'), rough=210); box(x-w/2+.01, -.03, z+h-.002, x+w/2-.01, .03, z+h+.004, PLAIN, '#d8c090', 0)
many('boxes', 4, boxes)
def stools(i):
    c = ['#c81a14', '#2a7ac0', '#e8b020'][i]; [(box(x-.16, y-.16, .40, x+.16, y+.16, .45, PLAIN, c, .03, 2, rough=80), [rod((x+a*.12, y+b*.12, .42), (x+a*.17, y+b*.17, 0), .018, PLAIN, c, 5) for a in (-1, 1) for b in (-1, 1)]) for x, y in ((-.62, 0), (.6, .1), (0, .5), (.05, -.45))[:3+i % 2]]; box(-.34, -.26, .62, .34, .3, .66, PLAIN, '#d8d8d0', .02, rough=60); [rod((a*.28, b*.2, 0), (a*.28, b*.2, .62), .018, col=STL, v=5) for a in (-1, 1) for b in (-1, 1)]; [rod((x, y, .66), (x, y, .66+h), .035, col=k, v=10, r2=r) for x, y, h, k, r in ((-.15, 0, .13, '#e8c060', .04), (.1, .1, .22, '#1a3a1c', .014), (.18, -.1, .05, '#f0ece0', .06))]
many('stools', 3, stools)
def gas(i): [(rod((x, 0, .04), (x, 0, 1.12), .16, PLAIN, c, 16, rough=90), ball((x, 0, 1.12), .16, PLAIN, c, (1, 1, .7), 14), rod((x, 0, 1.2), (x, 0, 1.34), .06, col='#6a6e70', v=8), torus((x, 0, 1.33), .085, .012, 'z', col='#6a6e70', n=12, m=4)) for x, c in ((-.2, ['#8a9096', '#c8ccc8'][i]), (.2, ['#8a9096', '#b83a2a'][i]))]; pipe([(-.2, .1, 1.28), (0, .16, 1.5), (.2, .1, 1.28)], .012, col='#c86a20'); box(-.42, .12, .5, .42, .16, .56, RUST, '#7a7d7e', 0)
many('gas', 2, gas)
def tyres(i): [torus((random.uniform(-.03, .03)+x, random.uniform(-.03, .03), .1+k*.2), .24, .1, 'z', col='#101012', n=20, m=8, rough=210) for x, n in ((0, 4-i), (.68, 2+i)) for k in range(n)]; [torus((-.62, .1, .33), .23, .1, 'y', col='#101012', n=20, m=8, rough=210)] if i else None
many('tyres', 2, tyres)
def rack(i): [rod((x, 0, 0), (x, 0, 1.55), .018, col=STL, v=6) for x in (-.7, .7)]; rod((-.7, 0, 1.52), (.7, 0, 1.52), .016, col=STL, v=6); [rod((x, -.25, .03), (x, .25, .03), .02, col=STL, v=5) for x in (-.7, .7)]; [box(x-.02, -.22, .55+random.uniform(0, .25), x+.03, .22, 1.46, PLAIN, random.choice([['#c84a3a', '#e0a83a', '#3a5a8a', '#d8d0c0'], ['#1a1c22', '#5a5e68', '#8a8f98', '#2a3a5a'], ['#e88ab0', '#8ac8d0', '#f0e080', '#b8a0d8']][i]), .02, rough=220) for x in np.linspace(-.6, .6, 13)]
many('rack', 3, rack)
def bargain(i):
    box(-.65, -.35, .35, .65, .35, .72, WOOD if i == 0 else PLAIN, ['#b08a58', '#c83a2a', '#3a7a5a'][i], .02); [rod((a*.58, b*.3, 0), (a*.58, b*.3, .4), .025, col='#4a3a2c', v=5) for a in (-1, 1) for b in (-1, 1)]
    if i == 0: [box(-.6+k*.075, -.26, .7, -.54+k*.075, random.uniform(-.06, .02), .82+random.uniform(0, .05), PLAIN, random.choice(['#a8443c', '#3a5a7a', '#d8c9a8', '#4a6a4a', '#c89a3a']), 0) for k in range(16)]
    else: [ball((random.uniform(-.56, .56), random.uniform(-.27, .27), .74+random.uniform(0, .06)), random.uniform(.05, .085), PLAIN, random.choice([['#e86a1a', '#d83a1a', '#f0b020', '#7ab03a'], ['#7a3a8a', '#b8d84a', '#d82a3a', '#f0e8c0']][i-1]), n=8, rough=90) for _ in range(46)]
    box(-.1, -.37, .74, .28, -.355, .96, PLAIN, '#f8f4e0', 0, emit=.3); box(-.04, -.375, .82, .2, -.37, .87, PLAIN, '#d81a1a', 0)
many('bargain', 3, bargain)
def umbrellas(i): rod((0, 0, 0), (0, 0, .5), .17, PLAIN, ['#3a4a5a', '#b8b4a8'][i], 12, .19); [rod((.09*math.cos(a), .09*math.sin(a), .1), (.17*math.cos(a), .17*math.sin(a), .86), .034, PLAIN, random.choice(['#e8f4f8', '#15171c', '#c8283a', '#2a5a9a', '#e0c040', '#3a7a4a']), 6, .014, rough=60) for a in np.arange(0, 6.2, .9)]
many('umbrellas', 2, umbrellas)
def bench(i): [box(-.8, -.2+k*.13, .42, .8, -.1+k*.13, .46, WOOD, ['#b08050', '#7a5a48'][i], .008) for k in range(3)]; [box(x-.04, -.2, 0, x+.04, .16, .42, PLAIN, '#2c3034', .01) for x in (-.6, .6)]; [box(-.8, .2, .55+k*.14, .8, .23, .64+k*.14, WOOD, ['#b08050', '#7a5a48'][i], .008) for k in range(2)] if i else None
many('bench', 2, bench)
def statue(i):
    if i == 0: rod((0, 0, 0), (0, 0, .1), .2, STONE, '#9a9890', 14); ball((0, 0, .32), .23, WOOD, '#8a6a4a', (1, .9, 1.1), 14); ball((0, -.04, .33), .2, PLAIN, '#d8c8a8', (.9, .9, 1), 12); ball((0, -.03, .66), .17, WOOD, '#8a6a4a', (1.1, .95, .9), 14); [ball((s*.13, 0, .80), .05, WOOD, '#6a4a34', n=8) for s in (-1, 1)]; [ball((s*.07, -.17, .69), .028, col='#101010', n=6) for s in (-1, 1)]; rod((0, .02, .80), (0, .02, .87), .27, WOOD, '#c8a860', 14, .02); rod((.22, -.1, .2), (.22, -.1, .42), .06, col='#e8e4d8', v=10, r2=.035)
    else: box(-.2, -.2, 0, .2, .2, .35, STONE, '#a8a49a', .02); box(-.15, -.15, .35, .15, .15, .85, STONE, '#a8a49a', .02); box(-.09, -.155, .5, .09, -.15, .75, PLAIN, '#ffc060', 0, emit=3); rod((0, 0, .85), (0, 0, 1.08), .3, STONE, '#a8a49a', 4, .05); ball((0, 0, 1.12), .06, STONE, '#a8a49a', n=8)
many('statue', 2, statue)
def gacha_(i):
    for a in range(3+i):
        for k in range(2): x, z = -.55+a*.37, k*.62+.06; box(x-.17, -.2, z, x+.17, .2, z+.6, PLAIN, random.choice(['#c3170f', '#e4b400', '#1460c8', '#e4007f', '#1a9a6a', '#7a3ac0', '#e8e8e8']), .02); box(x-.13, -.21, z+.25, x+.13, -.19, z+.55, PLAIN, '#bfe8ff', .004, emit=.55); [ball((x+random.uniform(-.09, .09), -.2, z+.3+random.uniform(0, .14)), .035, PLAIN, random.choice(['#ff4040', '#ffd040', '#40c0ff', '#60e070', '#ff80c0']), n=6, emit=.6) for _ in range(5)]; rod((x, -.2, z+.12), (x, -.235, z+.12), .05, col=STL)
many('gacha', 2, gacha_)
box(-.3, -.22, 0, .3, -.18, 1.0, WOOD, '#503018', .008, rot=R(-.16, 'X')); box(-.3, .1, 0, .3, .14, 1.0, WOOD, '#503018', .008, rot=R(.16, 'X')); done('aboard')
def signpost(i):
    rod((0, 0, 0), (0, 0, 3.1), .038, col='#b9bdbf'); u = (i*320, 7808, 320, 160); sgn(-.5, 1.95, .5, 2.45, -.05, u, .25); box(-.51, -.045, 1.94, .51, -.03, 2.46, col='#888888', b=0)
    if i % 3 == 0: c = ['#0a4fb8', '#c3170f', '#ffffff', '#0a7a4a'][i//3]; rod((0, -.045, 2.82), (0, -.06, 2.82), .31, PLAIN, '#ffffff', 24, rough=60); rod((0, -.06, 2.82), (0, -.068, 2.82), .285, PLAIN, c, 24, rough=60)
    if i % 3 == 1: P = [(0, 3.15), (.34, 2.58), (-.34, 2.58)]; [raw(np.array([(x, -.05-e, 2.82+(z-2.82)*q) for x, z in ((P[0][0]*q, P[0][1]), (P[2][0]*q, P[2][1]), (P[1][0]*q, P[1][1]))], np.float32), np.tile([0, -1., 0], (3, 1)), PLAIN, c) for q, e, c in ((1, 0, '#c81a14'), (.72, .006, '#f8f4e8'))]
many('signpost', 12, signpost)
_tk = tank
def tank_(i):
    if i == 0: _tk()
    elif i == 1: [rod((x, y, 0), (x, y, 1.1), .06, RUST, '#7a5a48', 6) for x in (-.8, .8) for y in (-.6, .6)]; box(-1.1, -.9, 1.1, 1.1, .9, 2.7, PANEL, '#d8d8cc', .04, 2); [box(-1.12, -.92, z, 1.12, .92, z+.05, PANEL, '#b8b8ac', 0) for z in (1.6, 2.15)]; rod((.6, 0, 2.7), (.6, 0, 2.82), .3, col='#8a9094', v=14)
    else: [rod((math.cos(a)*1., math.sin(a)*1., 0), (math.cos(a)*.95, math.sin(a)*.95, 2.6), .07, WOOD, '#6a4a34', 6) for a in np.arange(.4, 6.6, 1.571)]; rod((0, 0, 2.6), (0, 0, 4.4), 1.15, WOOD, '#a87a54', 20, 1.05, rough=200); [torus((0, 0, z), 1.13, .02, 'z', col='#3a3634', n=22, m=4) for z in (2.8, 3.3, 3.8, 4.25)]; rod((0, 0, 4.4), (0, 0, 5.1), 1.2, CORR, '#6a7a70', 16, .06)
many('tank', 3, tank_)
def hvac_(i):
    if i == 0: box(-.9, -.7, 0, .9, .7, 1.5, PANEL, '#a9adab', .03); box(-.7, -.715, .3, .7, -.7, 1.2, GRAT, '#888888', 0); [rod((x, 0, 1.5), (x, 0, 1.66), .38, PLAIN, '#6d7276', 16) for x in (-.42, .42)]; pipe([(.9, .3, .6), (1.6, .3, .6), (1.6, .3, 0)], .12, PANEL, '#a9adab', 2)
    elif i == 1: box(-.7, -.6, .2, .7, .6, 2.1, PANEL, '#c8ccc8', .03); rod((0, -.6, 1.4), (0, -.66, 1.4), .48, col='#24272a', v=20); [rod((0, -.67, 1.4), (.46*math.cos(a), -.67, 1.4+.46*math.sin(a)), .012, col='#8a8e90', v=4) for a in np.arange(0, 6.2, .785)]; [box(x-.05, -.55, 0, x+.05, .55, .2, RUST, '#7a7d7e', 0) for x in (-.6, .6)]
    else: pipe([(-1.2, 0, 0), (-1.2, 0, 1.1), (.6, 0, 1.1), (.6, 0, 1.9)], .3, PANEL, '#b0b4b0', 3); rod((.6, 0, 1.9), (.6, 0, 2.3), .3, PANEL, '#b0b4b0', 16, .5); [torus((x, 0, 1.1), .31, .02, 'x', col='#8a8e8a', n=16, m=4) for x in (-.7, -.1)]
many('hvac', 3, hvac_)
_an = antenna
def antenna_(i):
    if i == 0: _an()
    elif i == 1: rod((0, 0, 0), (0, 0, 4.2), .045, col='#9aa0a4', v=6); [(rod((-.7, 0, z), (.7, 0, z), .012, col='#aaaaaa', v=4), [rod((x, -l, z), (x, l, z), .007, col='#aaaaaa', v=3) for x, l in zip(np.linspace(-.65, .65, 9), np.linspace(.4, .16, 9))]) for z in (3.4, 4.1)]
    else: [rod((x, y, 0), (x*.25, y*.25, 6.5), .035, col='#c8ccd0', v=5) for x, y in ((.5, .3), (-.5, .3), (0, -.55))]; [rod((a[0]*(1-z/8.7), a[1]*(1-z/8.7), z), (b[0]*(1-(z+.6)/8.7), b[1]*(1-(z+.6)/8.7), z+.6), .014, col='#c8ccd0', v=3) for z in np.arange(.3, 6, .8) for a, b in (((.5, .3), (-.5, .3)), ((-.5, .3), (0, -.55)), ((0, -.55), (.5, .3)))]; rod((.0, -.35, 4.6), (.0, -.6, 4.6), .5, col='#e0e4e4', v=20, r2=.42); ball((0, 0, 6.7), .09, col='#ff1808', emit=10, n=8)
many('antenna', 3, antenna_)
_ct = container
def container_(i):
    global parts
    L, W, H = 6.05, 2.43, 2.59; T = dict(tint=1, rough=110)
    box(-L, -W/2+.03, .12, L, W/2-.03, H-.04, [CORR, CORR, PANEL][i], '#ffffff', 0, **T)
    for x in (-L, L): [rod((x, y, 0), (x, y, H), .07, PLAIN, '#ffffff', 4, **T) for y in (-W/2+.06, W/2-.06)]
    for z in (.08, H-.06): [box(-L, y-.05, z-.08, L, y+.05, z+.06, PLAIN, '#ffffff', 0, **T) for y in (-W/2+.05, W/2-.05)]
    [rod((L+.03, y, .2), (L+.03, y, H-.2), .022, col='#bbbbbb', v=5) for y in (-.7, -.3, .3, .7)]
    if i == 1: [box(random.uniform(-5, 4), -W/2+.012, random.uniform(.3, 1.2), random.uniform(4, 5.5), -W/2+.03, random.uniform(1.4, 2.2), RUST, '#a87050', 0)]; box(-5.6, -W/2-.0, .2, -5.1, -W/2+.03, .5, PLAIN, '#e8e4d8', 0)
    if i == 2: [box(-L+.4, -W/2+.0, .5+k*.25, -L+1.6, -W/2+.03, .6+k*.25, PLAIN, '#2a2e32', 0) for k in range(6)]; box(-L-.12, -.9, .4, -L, .9, 2.3, PANEL, '#c8ccd0', .02); rod((-L-.13, 0, 1.7), (-L-.16, 0, 1.7), .4, col='#1a1c1e', v=18)
many('container', 3, container_)
# ---- parked vehicles: lofted bodies of no known make
def loft(S, layer=PLAIN, col='#ffffff', tint=1, rough=45, emit=0):
    """S: stations (x, [(y, z) half profile bottom -> top]); mirrored"""
    ring = [[(x, y, z) for y, z in p]+[(x, -y, z) for y, z in p[::-1]] for x, p in S]; me = bpy.data.meshes.new('l'); bm = __import__('bmesh').new(); V = [[bm.verts.new(q) for q in r] for r in ring]; n = len(V[0])
    for a, b in zip(V, V[1:]): [bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i])) for i in range(n)]
    bm.faces.new(V[0]); bm.faces.new(V[-1][::-1]); import bmesh as B; B.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('b', 'BEVEL'); m.width = .035; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = .45; bpy.context.view_layer.update(); grab(o, layer, col, tint=tint, rough=rough, ang=40, emit=emit)
def wheels(xs, w, r=.31, rim=0):
    for x in xs:
        for s in (-1, 1): rod((x, s*(w-.2), r), (x, s*(w+.0), r), r, PLAIN, '#0e0e10', 20, rough=210); rod((x, s*w, r), (x, s*(w+.012), r), r*.64, PLAIN, ['#b8bcc0', '#3a3c40', '#d8dadc'][rim], 14, r*.5, rough=60); [rod((x, s*(w+.012), r), (x+r*.5*math.cos(a), s*(w+.014), r+r*.5*math.sin(a)), .025, PLAIN, '#6a6e72', 4) for a in np.arange(0, 6.2, 1.257)]; torus((x, s*(w-.02), r+.0), r+.05, .025, 'y', col='#0a0a0c', n=20, m=4)
def lights_(xf, xb, w, zf, zb, on=False):
    for s in (-1, 1): box(xf-.03, s*w*.72-.14, zf-.06, xf+.02, s*w*.72+.14, zf+.06, PLAIN, '#e8f0f4', .02, rough=20, emit=.35 if not on else 6); box(xb-.02, s*w*.76-.11, zb-.07, xb+.03, s*w*.76+.11, zb+.07, PLAIN, '#a01010', .02, rough=30, emit=.5)
    box(xf-.02, -.23, .36, xf+.025, .23, .48, PLAIN, '#e8e8dc', .005); box(xb-.025, -.23, .46, xb+.02, .23, .58, PLAIN, '#e8e8dc', .005)
GL = dict(col='#0b0f14', tint=0, rough=12)
def bodycar(L, W, zb, zh, zd, xs, cab, rim=0, boot=None):
    """zb belt line, zh bonnet, zd deck; cab: (rear foot, rear roof, front roof, front foot, roof z)"""
    h = W/2; prof = lambda z, k=1: [(h*.90*k, .20), (h*k, .42), (h*k*.995, z*.82), (h*.93*k, z)]; a, b, c, d, zr = cab
    loft([(-L/2, prof(zd*.94, .90)), (-L/2+.12, prof(zd, .97)), (a, prof(zb)), (d, prof(zb)), (L/2-.45, prof(zh, .98)), (L/2-.08, prof(zh*.86, .90)), (L/2, prof(zh*.76, .84))]); g = lambda z, k: [(h*.90*k, zb-.03), (h*.80*k, z)]
    loft([(a, [(h*.89, zb-.05), (h*.88, zb)]), (b, [(h*.90, zb-.05), (h*.76, zr-.035)]), (c, [(h*.90, zb-.05), (h*.76, zr-.035)]), (d, [(h*.89, zb-.05), (h*.86, zb)])], **GL); loft([(b-.1, [(h*.70, zr-.06), (h*.70, zr)]), (c+.06, [(h*.70, zr-.06), (h*.70, zr)])]); [[rod((x0, s*h*.90, zb-.02), (x1, s*h*.755, zr-.01), .03, PLAIN, '#ffffff', 5, tint=1) for x0, x1 in ((a+.08, b), (d-.05, c), ((a+d)/2-.05, (b+c)/2-.08))] for s in (-1, 1)]
    [box(d-.25, s*(h+.02)-.05, zb+.02, d-.12, s*(h+.02)+.09*s if s > 0 else s*(h+.02)+.05, zb+.15, PLAIN, '#ffffff', .02, tint=1) for s in (-1, 1)]; [box((a+d)/2-.35, s*h*1.0-.006, zb-.16, (a+d)/2-.2, s*h*1.0+.006, zb-.13, PLAIN, '#9aa0a4', 0) for s in (-1, 1)]; wheels(xs, h*.97, .31, rim); lights_(L/2-.03, -L/2+.0, h*.9, zh*.70, zd*.78); box(L/2-.04, -h*.5, .26, L/2+.01, h*.5, .40, PLAIN, '#101214', .01)
bodycar(3.7, 1.65, .92, .84, .92, (-1.12, 1.15), (-1.7, -1.35, .15, .95, 1.46), 0); done('hatch')
bodycar(4.6, 1.75, .90, .80, .88, (-1.35, 1.38), (-1.5, -.85, .25, 1.0, 1.42), 0); done('sedan')
bodycar(4.6, 1.75, .92, .84, .90, (-1.35, 1.38), (-1.55, -1.0, .2, .95, 1.50), 1); box(-.5, -.18, 1.50, -.2, .18, 1.68, PLAIN, '#ffd060', .05, 2, emit=3.4); [box(-1.4, s*.876-.004, .55, 1.0, s*.876+.004, .66, PLAIN, '#f0b010', 0) for s in (-1, 1)]; box(.72, -.62, .98, .76, -.3, 1.08, PLAIN, '#ff2a1a', 0, emit=4); done('taxi')
bodycar(4.4, 1.76, .84, .74, .86, (-1.32, 1.36), (-1.75, -.75, -.1, .75, 1.24), 2); box(-2.12, -.72, 1.02, -1.9, .72, 1.05, PLAIN, '#ffffff', .01, tint=1); [box(-2.02, s*.55-.02, .84, -1.95, s*.55+.02, 1.03, PLAIN, '#16181a', 0) for s in (-1, 1)]; done('coupe')
def kei(truck):
    h = .74; loft([(.35 if truck else -1.68, [(h*.94, .3), (h, .5), (h, 1.02), (h*.98, 1.05)]), (1.35, [(h*.94, .3), (h, .5), (h, 1.02), (h*.98, 1.05)]), (1.66, [(h*.9, .3), (h*.95, .5), (h*.94, .88), (h*.9, .95)])]); b = .35 if truck else -1.66
    loft([(b+.02, [(h*.97, 1.0), (h*.90, 1.78)]), (1.02, [(h*.97, 1.0), (h*.90, 1.78)]), (1.55, [(h*.95, 1.0), (h*.93, 1.04)])], **GL); loft([(b, [(h*.92, 1.74), (h*.88, 1.86)]), (1.04, [(h*.92, 1.74), (h*.88, 1.84)])]); [[rod((x0, s*h*.97, 1.02), (x1, s*h*.905, 1.8), .035, PLAIN, '#ffffff', 5, tint=1) for x0, x1 in ((b+.05, b+.05), (1.56, 1.04), (.55, .55))] for s in (-1, 1)]; wheels((-1.15, 1.05), h*.98, .26, 0); lights_(1.65, -1.70, h*.9, .72, .75)
    if truck:
        box(-1.7, -h, .58, .28, h, .66, PLAIN, '#ffffff', .01, tint=1); [box(-1.7, s*h-.02, .66, .28, s*h+.02, .94, PLAIN, '#ffffff', .008, tint=1) for s in (-1, 1)]; box(-1.72, -h, .66, -1.68, h, .94, PLAIN, '#ffffff', .008, tint=1); [box(x-.2, y-.17, .66, x+.2, y+.17, .98+.3*(k % 2), PLAIN, c, .015) for k, (x, y, c) in enumerate(((-1.3, -.4, '#c9a400'), (-.85, -.4, '#1c4e9e'), (-1.3, .2, '#a51f14'), (-.4, .1, '#a87a48'), (-.85, .3, '#2f6d3a')))]
    else: box(-1.69, -.5, 1.1, -1.675, .5, 1.62, PLAIN, '#0b0f14', .01, rough=12)
random.seed(1); kei(True); done('ktruck'); kei(False); done('kvan')
def boxtruck():
    h = 1.; loft([(1.35, [(h*.95, .4), (h, .6), (h, 1.3)]), (2.55, [(h*.95, .4), (h, .6), (h, 1.3)]), (2.8, [(h*.9, .42), (h*.95, .6), (h*.93, 1.2)])]); loft([(1.38, [(h*.97, 1.25), (h*.9, 2.08)]), (2.2, [(h*.97, 1.25), (h*.9, 2.08)]), (2.7, [(h*.93, 1.25), (h*.9, 1.3)])], **GL); loft([(1.35, [(h*.92, 2.05), (h*.86, 2.2)]), (2.22, [(h*.92, 2.05), (h*.86, 2.16)])]); box(-2.8, -1.0, .75, 1.25, 1.0, 2.85, PANEL, '#e8e8e4', .03, rough=110); box(-2.78, -1.004, 1.05, 1.2, 1.004, 1.22, PLAIN, '#ffffff', 0, tint=1); box(-2.7, -.8, .45, 1.3, .8, .75, PLAIN, '#1a1c1e', .01); wheels((-1.75, 1.95), .98, .37, 0); lights_(2.78, -2.82, .9, .72, .66)
boxtruck(); done('box')
random.seed(8); loft([(x, [(.86*k, .06), (.92*k, .5), (.8*k*q, z*.86), (.45*k*q, z)]) for x, k, q, z in ((-2.2, .85, .9, .86), (-1.9, 1, 1, .98), (-1.0, 1.02, .96, 1.24), (-.2, 1.0, .9, 1.40), (.5, 1.01, .95, 1.24), (1.2, 1.03, 1, .95), (2.0, .98, 1, .82), (2.2, .82, .9, .7))], rough=210); [pipe([(x, -.95, .3), (x, -.86, .9), (x, 0, z), (x, .86, .9), (x, .95, .3)], .012, col='#d8b060') for x, z in ((-1.2, 1.24), (.7, 1.2))]; done('tarp')
rod((0, 0, 0), (0, 0, .85), .02, col='#d8a010', v=6); box(-.7, -.02, .55, .7, .02, .75, PLAIN, '#f0b010', .01); [box(-.62+k*.36, -.026, .55, -.46+k*.36, -.02, .75, PLAIN, '#15171a', 0) for k in range(4)]; [rod((s*.6, 0, 0), (s*.6, 0, .8), .02, col='#d8a010', v=6) for s in (-1, 1)]; rod((0, 0, .85), (0, 0, 1.0), .07, PLAIN, '#ff9a10', 10, .05, emit=5); done('worklamp')
def rubble(i): [ball((random.gauss(0, .35), random.gauss(0, .25), random.uniform(0, .12)), random.uniform(.05, .16), CONC, random.choice(['#8a8680', '#5a564f', '#3a3632']), (1, .8, .7), 6) for _ in range(26)]; rod((-.5, .1, .02), (.4, -.2, .7), .02, WOOD, '#a08050', 6); box(.34, -.26, .62, .5, -.14, .86, PLAIN, '#8a8e92', .01)
many('rubble', 2, rubble)
G.save(os.path.join(OUT, 'lib.glb')); json.dump(INFO, open(os.path.join(WORK, 'lib.json'), 'w')); json.dump(VAR, open(os.path.join(WORK, 'variants.json'), 'w')); print('LIB', sum(i['tris'] for i in INFO.values()), {k: v['tris'] for k, v in INFO.items()}, os.path.getsize(os.path.join(OUT, 'lib.glb'))//1024, 'KB')
