"""blender -b -P ao.py : bakes ambient occlusion of every kit model into its vertex alpha (Cycles, one bake)"""
import bpy, numpy as np, os, sys
D = os.path.dirname(os.path.abspath(__file__)); Z = dict(np.load(D+'/work/kit.npz')); names = sorted({k.split('/')[0] for k in Z}); bpy.ops.wm.read_factory_settings(use_empty=True)
P = []; I = []; k = 0; off = {}; x = z = row = 0.
for n in names:
    p = Z[n+'/P']; lo, hi = p.min(0), p.max(0); w = hi[0]-lo[0]+16; d = hi[2]-lo[2]+16
    if x+w > 420: x = 0; z += row; row = 0
    o = np.array([x-lo[0]+8, 0, z-lo[2]+8]); row = max(row, d); x += w; off[n] = (k, len(p)); P.append((p+o)[:, [0, 2, 1]]*[1, -1, 1]); I.append(Z[n+'/I']+k); k += len(p)
P = np.concatenate(P).astype(np.float32); I = np.concatenate(I); me = bpy.data.meshes.new('kit'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel()); me.loops.add(I.size); me.loops.foreach_set('vertex_index', I.ravel().astype(np.int32)); me.polygons.add(len(I)); me.polygons.foreach_set('loop_start', np.arange(0, I.size, 3, dtype=np.int32)); me.update(); me.validate()
ob = bpy.data.objects.new('kit', me); bpy.context.scene.collection.objects.link(ob); ca = me.color_attributes.new('ao', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = ca; mt = bpy.data.materials.new('m'); me.materials.append(mt); mt.use_nodes = True
bpy.ops.mesh.primitive_plane_add(size=2400, location=(0, 0, -.02)); g = bpy.context.object
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = 48; s.cycles.device = 'GPU'
try: c = bpy.context.preferences.addons['cycles'].preferences; c.compute_device_type = 'METAL'; c.get_devices(); [setattr(d, 'use', True) for d in c.devices]
except Exception as e: print(e); s.cycles.device = 'CPU'
w = bpy.data.worlds.new('w'); s.world = w; w.light_settings.distance = 3.2; s.render.bake.target = 'VERTEX_COLORS'; bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.bake(type='AO')
a = np.empty(len(me.vertices)*4, np.float32); me.color_attributes['ao'].data.foreach_get('color', a); a = a.reshape(-1, 4)[:, 0]; print('ao mean', a.mean(), a.min(), a.max(), len(a), k)
np.savez(D+'/work/kit_ao.npz', **{n: (np.clip(a[o:o+c]**.8, .12, 1)*255).astype(np.uint8) for n, (o, c) in off.items()})
