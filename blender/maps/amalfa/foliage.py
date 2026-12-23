"""Leaf atlas, rendered in Blender from modelled leaves (blender -b -P foliage.py): 4 x 4 cells of 512 px -> work/leaf_a.png (albedo+alpha), work/leaf_n.png"""
import bpy, numpy as np, os, sys
W = os.path.dirname(os.path.abspath(__file__))+'/work/'; rng = np.random.default_rng(4)
bpy.ops.wm.read_factory_settings(use_empty=True); V, F, COL = [], [], []; nv = 0
def hx(h): h = h.lstrip('#'); return (np.array([int(h[i:i+2], 16) for i in (0, 2, 4)])/255)**2.2
def leaf(o, d, up, L, w, col, bend=.2, fold=.25, n=4, shape=None, tip=None):
    """leaf from o along d; width profile, bend towards -up, folded along the midrib"""
    global nv
    o, d, up = (np.asarray(v, float) for v in (o, d, up)); d = d/np.linalg.norm(d); s = np.cross(d, up); s /= np.linalg.norm(s)+1e-9; u = np.cross(s, d); t = np.linspace(0, 1, n+1); wd = (np.sin(np.pi*np.clip(t*.92+.05, 0, 1))**.8 if shape is None else shape(t))*w; c = o+d*(t*L)[:, None]-u*(bend*L*t*t)[:, None]
    P = np.stack([c-s*wd[:, None]+u*(fold*wd)[:, None], c, c+s*wd[:, None]+u*(fold*wd)[:, None]], 1).reshape(-1, 3); I = np.arange((n+1)*3).reshape(n+1, 3); q = np.concatenate([np.stack([I[:-1, k], I[:-1, k+1], I[1:, k+1], I[1:, k]], 1) for k in (0, 1)]); V.append(P); F.append(q+nv); nv += len(P)
    c0 = np.asarray(col); c1 = c0 if tip is None else np.asarray(tip); cc = c0*(1-t[:, None])+c1*t[:, None]; cc = np.repeat(cc[:, None], 3, 1); cc[:, 1] = np.minimum(cc[:, 1]*1.35+.01, 1); COL.append(cc.reshape(-1, 3))
def stem(p, r, col, k=5):
    global nv
    p = np.asarray(p, float); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]+1e-9; a = np.cross(t, [.1, .2, 1]); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(t, a); an = np.linspace(0, 2*np.pi, k, endpoint=False); r = np.broadcast_to(r, len(p)); P = p[:, None]+(a[:, None]*np.cos(an)[None, :, None]+b[:, None]*np.sin(an)[None, :, None])*r[:, None, None]; I = np.arange(len(p)*k).reshape(len(p), k); J = np.roll(I, -1, 1); q = np.stack([I[:-1], J[:-1], J[1:], I[1:]], -1).reshape(-1, 4); V.append(P.reshape(-1, 3)); F.append(q+nv); nv += P.shape[0]*k; COL.append(np.tile(np.asarray(col, float), (P.shape[0]*k, 1)))
def ball(c, r, col, el=1.15):
    global nv
    a = np.linspace(0, np.pi, 8); b = np.linspace(0, 2*np.pi, 12, endpoint=False); P = np.stack([np.sin(a)[:, None]*np.cos(b), np.sin(a)[:, None]*np.sin(b), np.broadcast_to(np.cos(a)[:, None], (8, 12))], -1)*r; d = rng.normal(size=3); d[2] *= .3; d /= np.linalg.norm(d); P += (P@d)[..., None]*d*(el-1)*1.; I = np.arange(96).reshape(8, 12); J = np.roll(I, -1, 1); q = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4); V.append(P.reshape(-1, 3)+c); F.append(q+nv); nv += 96; COL.append(np.tile(col, (96, 1)))
C = lambda i: np.array([(i % 4)-1.5, 1.5-(i//4), 0.])
pick = lambda p: hx(p[rng.integers(len(p))])*rng.uniform(.75, 1.2)
def disc(R): a, r = rng.uniform(0, 2*np.pi), R*np.sqrt(rng.random()); return np.array([np.cos(a)*r, np.sin(a)*r])
def tuft(c, num, L, w, pal, cone=1., z=0., **k):
    for _ in range(num): a = rng.uniform(0, 2*np.pi); e = np.arccos(rng.uniform(1-cone, 1)); d = np.array([np.cos(a)*np.sin(e), np.sin(a)*np.sin(e), np.cos(e)*.8+.1]); leaf(np.array([c[0], c[1], z]), d, [d[1]*.3, -d[0]*.3, 1.], L*rng.uniform(.7, 1.15), w, pick(pal), **k)
PINE = ['#5d7a34', '#6f8a3c', '#4c6a2e', '#7f9646', '#567236']; CYP = ['#3a5530', '#2f4a2a', '#466338', '#54703d']; LEM = ['#4d7a2c', '#5f8f33', '#3f6a28', '#78a03e', '#8cae4a']; MAC = ['#6b7a44', '#56693a', '#7e8a50', '#46592f', '#8c9058']; OLI = ['#8c9a78', '#a3ad8c', '#76866a', '#b3b89a']; MAG = ['#d8246e', '#c81f7a', '#e63c84', '#b0186a', '#ec5a94']; GER = ['#d8302a', '#e4485a', '#e86a86', '#c62440']
for i in (0, 1): # stone pine: dense rosettes of needles
    for _ in range(52): p = disc(.36); tuft(C(i)[:2]+p, 46, .13, .0032, PINE, 1.0, rng.uniform(0, .1)+.12*(1-np.hypot(*p)/.4), bend=.05, fold=0., n=2, shape=lambda t: 1-t*.6)
for i in (2, 3): # cypress: feathery sprays pointing up
    for _ in range(150):
        p = disc(.33)*[.75, 1.]+[0, -.06]; d0 = np.array([p[0]*1.6, 1., rng.uniform(-.2, .5)]); d0 /= np.linalg.norm(d0); o = np.array([*(C(i)[:2]+p), rng.uniform(0, .12)]); L = rng.uniform(.08, .16); c0 = pick(CYP); stem(np.array([o, o+d0*L*.5, o+d0*L]), .0035, c0*.8, 4)
        for q in range(22): t = q/22; sd = 1 if q % 2 else -1; s = np.array([d0[1], -d0[0], 0])*sd; leaf(o+d0*L*t, d0*.9+s*.75+[0, 0, rng.uniform(-.3, .5)], [0, 0, 1], .030*(1.25-t), .0048, c0*rng.uniform(.8, 1.3), n=2, bend=0.)
def branch(i, pal, Ls, ws, n, fruit=0, fcol='#f2c81e', fr=.034, spread=.38, tips=None, **k):
    for b in range(n):
        a = rng.uniform(0, 2*np.pi); R = rng.uniform(.5, 1.)*spread; o = np.array([*(C(i)[:2]+disc(.10)), rng.uniform(0, .05)]); e = np.array([np.cos(a), np.sin(a), rng.uniform(.0, .45)]); m = 9; t = np.linspace(0, 1, m); pts = o+e*(t*R)[:, None]+np.array([-e[1], e[0], 0])*(np.sin(t*2)*.06*rng.normal())[:, None]; stem(pts, .005*(1.2-t), hx('#6b5a38'))
        for q in range(1, m):
            for _ in range(3): aa = rng.uniform(0, 6.28); d = e*.5+np.array([np.cos(aa), np.sin(aa), rng.uniform(-.1, .6)]); c0 = pick(pal); leaf(pts[q], d, [0, 0, 1], rng.uniform(*Ls), ws*rng.uniform(.8, 1.2), c0, tip=c0*1.15 if tips is None else pick(tips), **k)
    for _ in range(fruit): p = disc(.32); ball(np.array([*(C(i)[:2]+p), rng.uniform(.03, .12)]), fr*rng.uniform(.85, 1.15), hx(fcol)*rng.uniform(.85, 1.08), 1.35)
branch(4, LEM, (.09, .14), .020, 30, 13); branch(5, LEM, (.09, .15), .021, 34)
def boug(i, dens, leaves):
    for _ in range(leaves): p = disc(.38); a = rng.uniform(0, 6.28); leaf([*(C(i)[:2]+p), rng.uniform(0, .05)], [np.cos(a), np.sin(a), .4], [0, 0, 1], .07, .02, pick(LEM))
    for _ in range(dens):
        p = disc(.40); z = rng.uniform(.04, .14); a = rng.uniform(0, 2.1); c0 = pick(MAG)
        for q in range(3): aa = a+q*2.094; leaf([*(C(i)[:2]+p), z], [np.cos(aa), np.sin(aa), .55], [0, 0, 1], .042, .017, c0, bend=-.15, fold=.5, tip=c0*1.2)
        ball(np.array([*(C(i)[:2]+p), z+.012]), .0045, hx('#fff2c8'))
boug(6, 340, 120); boug(7, 150, 330)
branch(8, MAC, (.035, .06), .013, 90, spread=.42); branch(9, MAC, (.03, .05), .008, 80, spread=.42, tips=['#e8c62c', '#8c9058', '#7e8a50']); branch(10, OLI, (.07, .12), .0085, 40, spread=.42)
for _ in range(420): p = disc(.43); a = rng.uniform(0, 6.28); c0 = pick(LEM)*.8; leaf([*(C(11)[:2]+p), rng.uniform(0, .08)], [np.cos(a), np.sin(a), .3], [0, 0, 1], .075, .035, c0, shape=lambda t: np.array([.25, 1., .75, .35, .02])[:len(t)], fold=.15)
GR = ['#8a8a4a', '#a89a58', '#c4b070', '#6d7a3a', '#b8a464']
for _ in range(230): # grass tuft, side view
    x = rng.normal(0, .10); a = np.pi/2-x*2.+rng.normal(0, .22); leaf([C(12)[0]+x, C(12)[1]-.48, rng.uniform(0, .1)], [np.cos(a), np.sin(a), rng.uniform(-.1, .2)], [-np.sign(x+.001), .1, .5], rng.uniform(.4, .9), .006, pick(GR), bend=rng.uniform(.05, .35), fold=.2, n=6, shape=lambda t: 1-t*.9)
for _ in range(240): p = disc(.36); a = rng.uniform(0, 6.28); leaf([*(C(13)[:2]+p), rng.uniform(0, .05)], [np.cos(a), np.sin(a), .3], [0, 0, 1], .07, .036, pick(LEM)*.8, shape=lambda t: np.array([.4, 1., 1., .7, .15])[:len(t)])
for _ in range(34):
    p = disc(.36); z = rng.uniform(.08, .16); g = pick(GER)
    for q in range(22): o = rng.normal(0, .024, 3); a = rng.uniform(0, 6.28); leaf(np.array([*(C(13)[:2]+p), z])+o, [np.cos(a), np.sin(a), .5], [0, 0, 1], .026, .012, g*rng.uniform(.8, 1.2), n=3)
# palm frond, base at the bottom of the cell
c = C(14); t = np.linspace(0, 1, 20); rib = np.stack([c[0]+.02*np.sin(t*3), c[1]-.49+t*.97, .02+t*0], 1); stem(rib, .010*(1.15-t), hx('#93904e'))
for q in range(96): t = .06+.93*q/96; o = np.array([np.interp(t, np.linspace(0, 1, 20), rib[:, 0]), c[1]-.49+t*.97, .02]); s = 1 if q % 2 else -1; L = .40*np.sin(np.pi*min(t*.86+.12, 1))**.7; leaf(o, [s*.95, .55+.7*t, rng.uniform(-.1, .35)], [0, 0, 1], L*rng.uniform(.88, 1.05), .0088, pick(['#5f7a34', '#74893e', '#4e6a30', '#8a9448']), n=5, bend=.12, fold=.5, shape=lambda t: (1-t)**.6)
for _ in range(120): p = disc(.38); L = rng.uniform(.1, .2); o = np.array([*(C(15)[:2]+p*[1, .8]-[0, .08]), rng.uniform(0, .1)]); d = np.array([p[0]*.7, 1, .2]); stem(np.array([o, o+d*L]), .003, hx('#6d7a4a')); [leaf(o+d*L*k/14+rng.normal(0, .003, 3), [rng.normal(), rng.normal()+.6, .6], [0, 0, 1], .02, .008, pick(['#8a6bb8', '#a486cc', '#7456a6'])) for k in range(6, 15)]
P = np.concatenate(V); Q = np.concatenate(F); K = np.concatenate(COL); me = bpy.data.meshes.new('l'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype('f4').ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.astype('i4').ravel()); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype='i4')); me.update(); me.validate(); at = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[np.clip(K, 0, 1), np.ones(len(K))].astype('f4').ravel()); me.shade_smooth(); ob = bpy.data.objects.new('l', me); bpy.context.collection.objects.link(ob); print('leaf faces', len(Q))
mt = bpy.data.materials.new('m'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); nt.links.new(em.outputs[0], out.inputs[0]); at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; ao = nt.nodes.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value = .10; ao.samples = 8; mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['To Min'].default_value = .30; nt.links.new(ao.outputs['AO'], mp.inputs['Value']); mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; nt.links.new(at.outputs[0], mx.inputs[0]); nt.links.new(mp.outputs[0], mx.inputs['Scale']); nt.links.new(mx.outputs[0], em.inputs[0]); me.materials.append(mt)
geo = nt.nodes.new('ShaderNodeNewGeometry'); a1 = nt.nodes.new('ShaderNodeVectorMath'); a1.operation = 'MULTIPLY_ADD'; a1.inputs[1].default_value = (.5, .5, .5); a1.inputs[2].default_value = (.5, .5, .5); nt.links.new(geo.outputs['Normal'], a1.inputs[0])
S = bpy.context.scene; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = 4; co = bpy.data.objects.new('c', cam); co.location = (0, 0, 5); S.collection.objects.link(co); S.camera = co; S.render.engine = 'CYCLES'; S.render.resolution_x = S.render.resolution_y = 2048; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'; S.render.image_settings.file_format = 'PNG'; S.render.image_settings.color_mode = 'RGBA'; S.cycles.use_denoising = False
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices(); [setattr(d, 'use', d.type == 'METAL') for d in pr.devices]; S.cycles.device = 'GPU'; S.world = bpy.data.worlds.new('w')
S.cycles.samples = 48; S.render.filepath = W+'leaf_a.png'; bpy.ops.render.render(write_still=True)
nt.links.new(a1.outputs[0], em.inputs[0]); S.view_settings.view_transform = 'Raw'; S.cycles.samples = 16; S.render.filepath = W+'leaf_n.png'; bpy.ops.render.render(write_still=True)
