"""Contact sheet of a kit glb: blender -b -P sheet.py -- file.glb out.png name,name  cols size [az]"""
import bpy, sys, math, numpy as np
a = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); s = bpy.context.scene; names = a[2].split(','); cols = int(a[3]); az = float(a[5]) if len(a) > 5 else .6
for m in bpy.data.materials:
    m.use_nodes = True; n = m.node_tree; n.nodes.clear(); o = n.nodes.new('ShaderNodeOutputMaterial'); b = n.nodes.new('ShaderNodeBsdfPrincipled'); n.links.new(b.outputs[0], o.inputs[0]); b.inputs['Roughness'].default_value = .6
    if m.name.startswith('glass'): b.inputs['Base Color'].default_value = (.02, .02, .03, 1); b.inputs['Emission Color'].default_value = (1, .55, .2, 1); b.inputs['Emission Strength'].default_value = .9
    else:
        c = n.nodes.new('ShaderNodeVertexColor'); c.layer_name = 'Color'; n.links.new(c.outputs[0], b.inputs['Base Color']); n.links.new(c.outputs[0], b.inputs['Emission Color']); q = n.nodes.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; q.inputs[1].default_value = 6; n.links.new(c.outputs[1], q.inputs[0]); n.links.new(q.outputs[0], b.inputs['Emission Strength'])
obs = {o.name: o for o in s.objects if o.type == 'MESH'}
for i, k in enumerate(o for o in list(obs)):
    o = obs[k]
    if k not in names: o.hide_render = True
C = 3.0
for i, k in enumerate(names):
    o = obs[k]; bb = np.array([o.matrix_world@__import__('mathutils').Vector(c) for c in o.bound_box]); lo, hi = bb.min(0), bb.max(0); sc = 2.5/max(hi[2]-lo[2], (hi[0]-lo[0])*.9, (hi[1]-lo[1])*.7); from mathutils import Matrix
    o.matrix_world = Matrix.Translation(((i % cols)*C, 0, -(i//cols)*C))@Matrix.Scale(sc, 4)@Matrix.Rotation(az, 4, 'Z')@Matrix.Translation(-(lo+hi).tolist().__class__((lo+hi)/2) if 0 else [-q for q in (lo+hi)/2])@o.matrix_world
rows = (len(names)+cols-1)//cols; cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = max(cols, 1)*C; co = bpy.data.objects.new('c', cam); s.collection.objects.link(co); co.location = ((cols-1)*C/2, -40, -(rows-1)*C/2+9); co.rotation_euler = (math.pi/2-.225, 0, 0); s.camera = co
l = bpy.data.lights.new('s', 'SUN'); l.energy = 2.4; l.angle = .2; lo = bpy.data.objects.new('s', l); lo.rotation_euler = (.9, .3, -.6); s.collection.objects.link(lo); w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.16, .22, .34, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1
s.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices()
for d in p.devices: d.use = d.type == 'METAL'
s.cycles.device = 'GPU'; s.cycles.samples = 40; s.view_settings.view_transform = 'AgX'; px = int(a[4]); s.render.resolution_x = cols*px; s.render.resolution_y = rows*px; s.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
