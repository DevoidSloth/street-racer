"""Stage (Blender Cycles, GPU): global illumination of the whole town.
 vertices of town + landmarks -> warm irradiance rgb + sky visibility; ground plane -> lightmap; ambient-cube voxels -> light volume.
 usage: blender -b -P bake.py -- [samples]"""
import bpy, json, math, os, sys, numpy as np, time
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from net import WORK, OUT, SIZE
SPP = int(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else 64; t0 = time.time(); log = lambda *a: print('BAKE', round(time.time()-t0, 1), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
for d in p.devices: d.use = d.type == 'METAL'
s.cycles.device = 'GPU'; s.cycles.samples = SPP; s.cycles.use_denoising = False; s.cycles.max_bounces = 3; s.cycles.diffuse_bounces = 3; s.cycles.glossy_bounces = 0; s.cycles.sample_clamp_indirect = 6; s.cycles.use_light_tree = True; s.cycles.caustics_reflective = s.cycles.caustics_refractive = False; s.cycles.use_adaptive_sampling = False; s.render.use_persistent_data = True
W = s.world = bpy.data.worlds.new('w'); W.use_nodes = True; BG = W.node_tree.nodes['Background']; BG.inputs[0].default_value = (0, 0, 0, 1); BG.inputs[1].default_value = 0
lin = lambda h: np.array([((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (1, 3, 5)])
B3 = lambda a: np.stack([a[..., 0], -a[..., 2], a[..., 1]], -1)
def material(n, col=(.6, .6, .6), emit=None, vc=False):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial')
    if emit is not None: e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*emit[:3], 1); e.inputs[1].default_value = emit[3]; t.links.new(e.outputs[0], o.inputs[0]); return m
    b = t.nodes.new('ShaderNodeBsdfDiffuse'); b.inputs[0].default_value = (*col, 1); t.links.new(b.outputs[0], o.inputs[0])
    if vc: a = t.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'alb'; t.links.new(a.outputs[0], b.inputs[0])
    return m
def meshobj(name, V, I, mat, alb=None, N=None, tgt=True):
    me = bpy.data.meshes.new(name); n = len(I)//3; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(I)); me.loops.foreach_set('vertex_index', I.astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32)*3); me.update(calc_edges=True)
    if alb is not None: a = me.color_attributes.new('alb', 'BYTE_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([alb, np.ones((len(alb), 1))], 1).astype(np.float32).ravel())
    if tgt: a = me.color_attributes.new('bake', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = a
    if N is not None: me.polygons.foreach_set('use_smooth', np.ones(n, bool)); me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    me.materials.append(mat); o = bpy.data.objects.new(name, me); s.collection.objects.link(o); return o
# ---- static geometry
T = np.load(WORK+'town.npz'); P, N, C, M, I = (T[k] for k in 'PNCMI'); La = np.load(WORK+'land.npz'); Q = [(P, N, C, M, I)]; off = len(P)
for k in sorted(set(q.split('_')[0] for q in La.files)):
    p_, n_, c_, m_ = (La[f'{k}_{q}'] for q in 'PNCM'); T3 = [np.asarray(q).reshape(-1, 3, q.shape[-1]).astype(np.float32) for q in (p_, n_, c_, m_)]
    for _ in range(6):                               # split big faces so that light has vertices to live on
        e_ = np.linalg.norm(T3[0]-np.roll(T3[0], -1, 1), axis=2).max(1); big_ = e_ > 2.6
        if not big_.any(): break
        N3 = []
        for q in T3: a, b, c = q[big_, 0], q[big_, 1], q[big_, 2]; ab, bc, ca = (a+b)/2, (b+c)/2, (c+a)/2; N3.append(np.concatenate([q[~big_]]+[np.stack(v, 1) for v in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))]))
        T3 = N3
    p_, n_, c_, m_ = (q.reshape(-1, q.shape[-1]) for q in T3); c_, m_ = np.round(c_).astype(np.uint8), np.round(m_).astype(np.uint8); key = np.concatenate([np.round(p_*2000), np.round(n_*50), c_//2, m_[:, :3]], 1).astype(np.int64); _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); Q.append((p_[i], n_[i], c_[i], m_[i], inv.ravel()+off)); off += len(i)
P, N, C, M, I = [np.concatenate(q) for q in zip(*Q)]; I = I.astype(np.int64); log('static verts', len(P), 'tris', len(I)//3)
alb = np.clip((C[:, :3]/255.)**2.2*np.array([1., .8, .72, .55, .5, .4, .4, .3, .35, .5, .55, .5, .8, .45, .3, .8, 1.])[M[:, 0]][:, None], 0, .88)
glow = C[:, 3] > 0; solid_tri = ~glow[I[::3]]; Is = I.reshape(-1, 3)[solid_tri].ravel()
town = meshobj('town', B3(P), Is, material('town', vc=True), alb, B3(N)); log('town mesh')
# ---- instanced kit as occluders/bouncers (trees, stalls, ships, posts)
kj = json.load(open(WORK+'place.json')); bpy.ops.import_scene.gltf(filepath=OUT+'kit.glb'); kit = {o.name: o for o in s.objects if o.type == 'MESH' and o.name not in ('town',)}; occm = material('kit', (.55, .5, .45)); snowm = material('kits', (.75, .77, .8)); col = bpy.data.collections.new('kit'); s.collection.children.link(col)
for n, o in kit.items():
    me = o.data; me.materials.clear(); me.materials.append(snowm if n[:3] in ('fir', 'bir', 'pil') else occm); mw = o.matrix_world.copy(); me.transform(mw); o.hide_render = True
OCC = {'great_tree', *['stall_'+q for q in 'abcdefgh'], *['ship_'+q for q in 'abcdef'], 'fir_a', 'fir_b', 'birch_a', 'birch_b', 'pile_a', 'pile_b', 'pile_c', 'statue', 'hut', 'boat', 'barrels', 'crates', 'woodpile', 'bench', 'dormer', 'dormer2', 'dormer3', 'chimney', 'potfir'}; cnt = 0
for n, L_ in kj['props'].items():
    if n not in OCC: continue
    for q in L_: o = bpy.data.objects.new('i', kit[n].data); o.matrix_world = Matrix.Translation((q[0], -q[2], q[1]))@Matrix.Rotation(q[3], 4, 'Z')@Matrix.Diagonal((q[4], q[6], q[5], 1)); col.objects.link(o); cnt += 1
log('kit instances', cnt)
# ground plane (receives the lightmap)
g = 40; h = SIZE/2; V = np.array([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], float); ground = meshobj('ground', V, np.array([0, 1, 2, 0, 2, 3]), material('ground', (.42, .44, .47)), None, None, False); uv = ground.data.uv_layers.new(name='uv'); uv.data.foreach_set('uv', np.array([(0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)], np.float32).ravel())
# ---- lights
map_ = json.load(open(WORK+'map_base.json')); LT = [(l['x'], l['y'], l['z'], l['color'], l['intensity'], l['range']) for l in map_['lights']]+[tuple(q) for q in json.load(open(WORK+'land_lights.json'))]
warm = bpy.data.collections.new('lights'); s.collection.children.link(warm)
for x, y, z, c, i, r in LT: l = bpy.data.lights.new('l', 'POINT'); cc = lin(c); l.color = cc/cc.max(); l.energy = i*11.*(r/16)**.5; l.shadow_soft_size = .16 if y < 9 else 1.6; o = bpy.data.objects.new('l', l); o.location = (x, -z, y); warm.objects.link(o)
J_ = json.load(open(WORK+'layout.json')); CX, CZ = 30., -84.; FL = [((CX-15, .6, CZ+13), (CX-8, 14, CZ), 5200), ((CX+15, .6, CZ+13), (CX+8, 14, CZ), 5200), ((CX, .6, CZ+16), (CX, 12, CZ), 3200), ((CX-22, .6, CZ-18), (CX-12, 9, CZ-20), 2600), ((CX+22, .6, CZ-18), (CX+12, 9, CZ-20), 2600), ((CX-22, .6, CZ-42), (CX-12, 9, CZ-42), 2200), ((CX+22, .6, CZ-42), (CX+12, 9, CZ-42), 2200)]; H_ = J_['church']; FL += [((H_[0]+18*math.cos(a), .6, H_[1]+18*math.sin(a)), (H_[0], 8, H_[1]), 1900) for a in (.6, 2.2, 3.8, 5.3)]
for a, b, e in FL: l = bpy.data.lights.new('f', 'SPOT'); l.energy = e*4.5; l.color = (1, .62, .30); l.spot_size = 1.5; l.spot_blend = .8; l.shadow_soft_size = .3; o = bpy.data.objects.new('f', l); o.location = (a[0], -a[2], a[1]); o.rotation_euler = (Vector((b[0], -b[2], b[1]))-o.location).to_track_quat('-Z', 'Y').to_euler(); warm.objects.link(o)
w = np.load(WORK+'winl.npy'); q = w[:, :3]; f = w[:, 3:6]; u = np.stack([f[:, 2], 0*f[:, 0], -f[:, 0]], 1); o_ = q+f*.24; hw, hh = w[:, 6:7]/2*.9, w[:, 7:8]*.9; up = np.array([0, 1., 0]); V = np.stack([o_-u*hw, o_+u*hw, o_+u*hw+up*hh, o_-u*hw+up*hh], 1).reshape(-1, 3); k = np.arange(len(w))[:, None]*4; Iw = (k+np.array([[0, 1, 2, 0, 2, 3]])); big = w[:, 8] > 1.5
for sel, st in ((~big, 1.5), (big, 3.2)): wo = meshobj('win', B3(V), Iw[sel].ravel(), material('win', emit=(1., .50, .19, st)), tgt=False); wo.data.materials[0].cycles.emission_sampling = 'FRONT'; wo.visible_camera = False
log('lights', len(LT), len(w))
# ---- voxels: ambient cubes from disjoint micro triangles
VX = dict(n=240, ny=10, cell=3., cy=2.4, y0=1.1); R = np.load(WORK+'raster.npz'); ax = (np.arange(VX['n'])+.5)*3-SIZE/2; X, Zz = np.meshgrid(ax, ax); ii = lambda a: np.clip(((a+SIZE/2)/.5).astype(int), 0, 1439); lot = R['lot'][ii(Zz), ii(X)] >= 0; rd = np.minimum(np.minimum(R['road'], R['sq']), np.minimum(R['ice'], R['canal']))[ii(Zz), ii(X)]; LTx = np.array([(l[0], l[2]) for l in LT]); ok = rd < 26
vox = [(j, a, b) for j in range(VX['ny']) for a, b in zip(*np.nonzero(ok & ~(lot & (VX['y0']+VX['cy']*j < 7))))]; vox = np.array(vox); c = np.stack([ax[vox[:, 2]], VX['y0']+VX['cy']*vox[:, 0], ax[vox[:, 1]]], 1); D = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float); e = .02
tr = []
for d in D: a = np.cross(d, [0, 1, 0] if abs(d[1]) < .5 else [1, 0, 0]); b = np.cross(d, a); tr.append(np.stack([d*.03+a*e, d*.03-a*e*.5+b*e*.87, d*.03-a*e*.5-b*e*.87]))
tr = np.array(tr); nn = np.cross(tr[:, 1]-tr[:, 0], tr[:, 2]-tr[:, 0]); fl = (nn*D).sum(1) < 0; tr[fl] = tr[fl][:, ::-1]; Vv = (c[:, None, None]+tr[None]).reshape(-1, 3); voxo = meshobj('vox', B3(Vv), np.arange(len(Vv)), material('vox', (0, 0, 0))); voxo.visible_diffuse = voxo.visible_shadow = voxo.visible_glossy = voxo.visible_transmission = False; vm = voxo.data.materials[0]; vm.node_tree.nodes['Diffuse BSDF'].inputs[0].default_value = (.8, .8, .8, 1); log('voxels', len(vox))
def bake(o, sky):
    s.view_layers[0].update(); BG.inputs[0].default_value = (1, 1, 1, 1); BG.inputs[1].default_value = 1. if sky else 0.; warm.hide_render = sky; [setattr(q, 'hide_render', sky) for q in s.objects if q.name.startswith('win')]
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; s.render.bake.use_pass_direct = True; s.render.bake.use_pass_indirect = not False; s.render.bake.use_pass_color = False
    bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS'); a = np.empty(len(o.data.loops)*4, np.float32); o.data.color_attributes['bake'].data.foreach_get('color', a); return a.reshape(-1, 4)[:, :3]
def tovert(a, Ix, n): cnt = np.maximum(np.bincount(Ix, minlength=n), 1); return np.stack([np.bincount(Ix, a[:, k], n)/cnt for k in range(3)], 1).astype(np.float32)
E = tovert(bake(town, False), Is, len(P)); log('town warm', E.mean(), np.percentile(E.max(1), 99)); SK = tovert(bake(town, True), Is, len(P)).mean(1); log('town sky', SK.mean())
Ev = bake(voxo, False).reshape(-1, 6, 3, 3).mean(2); log('vox warm', Ev.mean()); Sv = bake(voxo, True).reshape(-1, 6, 3, 3).mean((2, 3)); log('vox sky')
# ground lightmap image
im = bpy.data.images.new('lm', 2048, 2048, alpha=False, float_buffer=True); nt = ground.data.materials[0].node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = im; nt.nodes.active = tn; LMs = []; s.cycles.samples = SPP*2
for sky in (False, True):
    BG.inputs[0].default_value = (1, 1, 1, 1); BG.inputs[1].default_value = 1. if sky else 0.; warm.hide_render = sky; [setattr(q, 'hide_render', sky) for q in s.objects if q.name.startswith('win')]; bpy.ops.object.select_all(action='DESELECT'); ground.select_set(True); bpy.context.view_layer.objects.active = ground
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='IMAGE_TEXTURES', margin=0); a = np.empty(2048*2048*4, np.float32); im.pixels.foreach_get(a); LMs.append(a.reshape(2048, 2048, 4)[::-1, :, :3].copy()); log('ground', sky, a.mean())
np.savez(WORK+'baked.npz', P=P.astype(np.float32), N=N.astype(np.float32), C=C, M=M, I=I.astype(np.uint32), E=E, S=SK.astype(np.float32), vox=vox.astype(np.int16), Ev=Ev.astype(np.float32), Sv=Sv.astype(np.float32), lm=LMs[0].astype(np.float16), lms=LMs[1][..., 0].astype(np.float16)); log('done')
