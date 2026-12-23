"""blender -b -P blender/preview_shell.py -- <id> <outdir> [zebra|black|clay|cage] [views]  : judge a cage before anything is cut into it"""
import bpy, sys, os, importlib, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import surf, fcntl, tempfile
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]; cid, out, mode = a[0], a[1], a[2]; views = (a[3] if len(a) > 3 else 'f,r,s,t').split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.preferences.addon_enable(module='cycles') if not bpy.context.preferences.addons.get('cycles') else 0
C = importlib.import_module('cage_'+cid).CAGE; P, N, T, inf = surf.shell(C, 3); e = inf['err']; print('verts', len(P), 'tris', len(T), 'fit err mm median %.1f max %.1f' % (np.median(e)*1e3, e.max()*1e3))
S = bpy.context.scene
if mode in ('zebra','black','clay'):
    me = bpy.data.meshes.new('b'); V2 = np.concatenate([P, P*[1, -1, 1]]); T2 = np.concatenate([T, T[:, ::-1]+len(P)]); me.from_pydata(V2.tolist(), [], T2.tolist()); me.polygons.foreach_set('use_smooth', [True]*len(T2)); me.normals_split_custom_set_from_vertices(np.concatenate([N, N*[1, -1, 1]]).tolist()); o = bpy.data.objects.new('b', me); S.collection.objects.link(o)
m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; B = nt.nodes['Principled BSDF'].inputs
if mode == 'zebra':
    nt.nodes.clear(); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY'; ma.inputs[1].default_value = 34; s2 = nt.nodes.new('ShaderNodeMath'); s2.operation = 'SINE'; gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0; em = nt.nodes.new('ShaderNodeEmission'); ou = nt.nodes.new('ShaderNodeOutputMaterial')
    L = nt.links.new; L(tc.outputs['Reflection'], sx.inputs[0]); L(sx.outputs[2], ma.inputs[0]); L(ma.outputs[0], s2.inputs[0]); L(s2.outputs[0], gt.inputs[0]); L(gt.outputs[0], em.inputs[0]); L(em.outputs[0], ou.inputs[0])
else: B['Base Color'].default_value = (.004, .004, .005, 1) if mode == 'black' else (.35, .35, .36, 1); B['Roughness'].default_value = .03 if mode == 'black' else .5; B['Coat Weight'].default_value = 1. if mode == 'black' else 0; B['Coat Roughness'].default_value = .01
if mode in ('zebra', 'black', 'clay'): me.materials.append(m)
S.render.engine = 'CYCLES'; S.cycles.samples = 48 if mode != 'zebra' else 8; S.cycles.use_denoising = mode != 'zebra'; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices: d.use = True
S.cycles.device = 'GPU'; S.view_settings.view_transform = 'AgX'; w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.02, .02, .022, 1)
def area(p, t, sx, sy, e):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; q = bpy.data.objects.new('a', l); S.collection.objects.link(q); q.location = p; q.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler()
area((0, 0, 4), (0, 0, 0), 7, 2.4, 420); area((0, 6, 1.6), (0, 0, .7), 9, 1.0, 260); area((7, 0, 1.8), (0, 0, .6), 5, .9, 160); area((-7, 0, 1.8), (0, 0, .6), 5, .9, 160)
bpy.ops.mesh.primitive_plane_add(size=60); g = bpy.context.object; gm = bpy.data.materials.new('g'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.12, .12, .125, 1); g.data.materials.append(gm)
c = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', c); S.collection.objects.link(co); S.camera = co; S.render.resolution_x, S.render.resolution_y = 1100, 560
VW = dict(f=((.1, 0, .55), (5.9, 3.9, 1.35), 60), r=((-.1, 0, .6), (-5.9, 3.9, 1.7), 60), s=((0, 0, .65), (0, 11.5, .9), 82), t=((0, 0, .5), (2.6, 2.6, 5.4), 50), ff=((0, 0, .6), (9.5, .01, .9), 110), rr=((0, 0, .6), (-9.5, .01, 1.0), 110), hi=((0, 0, .7), (1.2, 5.2, 3.6), 45))
f = open(os.path.join(tempfile.gettempdir(), 'neon-drift-gpu.lock'), 'w'); fcntl.flock(f, fcntl.LOCK_EX)
for v in views: t, p, ln = VW[v]; c.lens = ln; co.location = p; co.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); S.render.filepath = f'{out}/{cid}_{mode}_{v}.png'; bpy.ops.render.render(write_still=True)
np.savez(f'{out}/{cid}_shell.npz', P=P, N=N, T=T, ring=inf.get('ring', 0), top=inf.get('T', 0))
