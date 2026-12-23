"""Cycles materials, preview renders, bakes and export for cabins."""
import bpy, os, math, json, time, numpy as np
import cabin_kit as K
from mathutils import Vector, Matrix
import cabin as M
def img(path, cs='sRGB'): i = bpy.data.images.load(path, check_existing=True); i.colorspace_settings.name = cs; return i
def screen_art(path):
    """still used only by the Cycles previews: the game draws the same layout live"""
    import subprocess
    if not os.path.exists(path): subprocess.run(['python3', os.path.join(M.HERE, 'cabin_art.py'), 'screen'], check=True)
def mats(cid):
    d = {}; det = img(M.SCR+'/detail.png', 'Non-Color'); nl = len(K.LAYERS)
    for n in K.MATS:
        m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; I = N['Principled BSDF'].inputs; ly, tile, ns, rough, metal, sheen, cav, spec = K.PHYS[n]; L = nt.links.new; a = N.new('ShaderNodeAttribute'); a.attribute_name = 'tint'
        def mth(op, x, y=None, z=None):
            q = N.new('ShaderNodeMath'); q.operation = op
            for i, v in enumerate((x, y, z)):
                if v is None: continue
                if isinstance(v, (int, float)): q.inputs[i].default_value = v
                else: L(v, q.inputs[i])
            return q.outputs[0]
        I['Roughness'].default_value = rough; I['Metallic'].default_value = metal; uv = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ'); L(uv.outputs[0], sp.inputs[0])
        if n in ('dial', 'warn', 'print', 'screen'):
            t = N.new('ShaderNodeTexImage'); t.image = {'dial': img(M.OUT+f'/{cid}_dials.webp'), 'warn': img(M.OUT+f'/{cid}_dials.webp'), 'print': img(M.OUT+'/labels.png'), 'screen': img(M.SCR+'/screen.png')}[n]; L(uv.outputs[0], t.inputs[0]); E = I['Emission Strength']; L(t.outputs[0], I['Base Color']); L(t.outputs[0], I['Emission Color'])
            if n == 'dial': L(mth('MULTIPLY', t.outputs[1], 2.2), E)
            if n == 'warn': L(mth('MULTIPLY', t.outputs[1], .25), E)
            if n == 'print': L(t.outputs[1], I['Alpha']); E.default_value = .35; I['Base Color'].default_value = (.6, .6, .6, 1)
            if n == 'screen': E.default_value = 2.0
            d[n] = m; continue
        t = N.new('ShaderNodeTexImage'); t.image = det; cb = N.new('ShaderNodeCombineXYZ'); L(mth('FRACT', mth('DIVIDE', sp.outputs[0], tile)), cb.inputs[0]); fy = mth('MULTIPLY_ADD', mth('FRACT', mth('DIVIDE', sp.outputs[1], tile)), .996, .002); L(mth('DIVIDE', mth('ADD', fy, nl-1-K.LAYERS.index(ly)), nl), cb.inputs[1]); L(cb.outputs[0], t.inputs[0]); sc = N.new('ShaderNodeSeparateColor'); L(t.outputs[0], sc.inputs[0])
        cv = mth('MULTIPLY_ADD', mth('SUBTRACT', mth('MULTIPLY', sc.outputs[2], 1.3), 1.), cav, 1.); mx = N.new('ShaderNodeVectorMath'); mx.operation = 'SCALE'; L(a.outputs[0], mx.inputs[0]); L(cv, mx.inputs[3]); L(mx.outputs[0], I['Base Color'])
        if ns: cc = N.new('ShaderNodeCombineColor'); L(sc.outputs[0], cc.inputs[0]); L(sc.outputs[1], cc.inputs[1]); cc.inputs[2].default_value = .93; nm = N.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = ns*.8; L(cc.outputs[0], nm.inputs[1]); L(nm.outputs[0], I['Normal'])
        ns_ = N.new('ShaderNodeTexNoise'); ns_.inputs['Scale'].default_value = 9; ns_.inputs['Detail'].default_value = 6; tc = N.new('ShaderNodeTexCoord'); L(tc.outputs['Object'], ns_.inputs[0]); L(mth('MULTIPLY_ADD', mth('SUBTRACT', ns_.outputs[0], .5), .28 if rough > .15 else .06, mth('MULTIPLY_ADD', sc.outputs[2], .25, rough) if ly == 'smudge' else rough), I['Roughness'])
        if sheen: I['Sheen Weight'].default_value = sheen*.35; I['Sheen Roughness'].default_value = .4
        if n == 'glass': I['Alpha'].default_value = .05
        if n == 'carbon': I['Coat Weight'].default_value = 1; I['Coat Roughness'].default_value = .05
        if n == 'needle': L(a.outputs['Color'], I['Emission Color']); I['Emission Strength'].default_value = 1.6
        if n == 'grille': pass
        d[n] = m
    return d
def area(p, t, sx, sy, e, col=(1, 1, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.energy = e; l.color = col; o = bpy.data.objects.new('a', l); bpy.context.scene.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); return o
def cycles(n):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.samples = n; pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
    for d in pr.devices: d.use = d.type == 'METAL'
    s.cycles.device = 'GPU'; s.cycles.use_denoising = True; return s
def shellobj(B, c):
    """body skin with open windows: keeps light out where metal is"""
    import panels; V = np.concatenate([B.P, B.N, np.zeros((len(B.P), 2))], 1); T = B.T; L = np.zeros(len(T), int)
    for q in c['panels']['open']:
        if q[0] == 'glass': f = panels.field(q[1], q[2], False, q[3]); V, T, L = panels.refine(V, T, L, f, .02); V, T, L, ins, _ = panels.split(V, T, L, f, 0.); T, L = T[~ins], L[~ins]
    P = V[:, :3]; me = bpy.data.meshes.new('skin'); me.from_pydata(np.concatenate([P, P*[1, -1, 1]]).tolist(), [], np.concatenate([T, T[:, ::-1]+len(P)]).tolist()); o = bpy.data.objects.new('skin', me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new('sk'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.01, .01, .012, 1); me.materials.append(m); return o
def views(m, k):
    e = m.EYE; H = math.copysign(1, e[1]); y = e[1]
    dz = e[2]-1.115; dx = getattr(m, 'MOVE', (0,))[0]; f = lambda d: {q: ((v if q[:3] == 'eye' else ((v[0][0]+dx, v[0][1], v[0][2]+dz), (v[1][0]+dx, v[1][1], v[1][2]+dz*.85), v[2]))) for q, v in d.items()}
    return f(dict(eye=(e, (e[0]+1, y+.10, e[2]-.19), 17), eyec=(e, (e[0]+.8, y+.30, e[2]-.36), 20), pas=((-.45, -y*.9, 1.10), (.45, y*.55, .74), 20), over=((-.72, y*.25, 1.17), (.5, y*.72, .80), 20), side=((-.25, y*3.6, 1.30), (.10, y*.4, .80), 40), side2=((.25, -y*3.4, 1.35), (.0, y*.6, .72), 38), door=((-.25, y*.1, 1.02), (.12, -y*2.2, .72), 20), rear=((.30, 0, 1.12), (-1.0, .05, .68), 20), roof=((-.75, .0, .86), (.35, .0, 1.20), 20), seat=((.62, -y*.55, 1.08), (-.30, y*.9, .72), 26), back=((-1.12, -y*.2, 1.12), (-.35, y*.95, .75), 20), low=((-.32, y*.05, .84), (.6, y*.75, .46), 20),
        m1=((.10, y+.03, .965), (.50, y, .865), 40), m2=((.02, .16, .93), (.40, -.01, .80), 40), m3=((-.10, .12, .76), (.12, -.01, .54), 42), m4=((-.02, y*.55, .90), (.20, y, .745), 45), m5=((.12, .30, 1.0), (.41, .02, .925), 45), m6=((-.30, y*.2, .98), (-.35, y, .62), 32)))
def run(cid, c, B, k, m, argv, vs):
    screen_art(M.SCR+'/screen.png'); mt = mats(cid); by = {}
    for p in k.parts: by.setdefault(p['node'], []).append(p)
    obs = {n: M.mesh(n, ps, mt) for n, ps in by.items()}
    for n, p in k.pivots.items():   # needles at rest
        if n in obs and 'a0' in p: o = Vector(p['o']); obs[n].matrix_world = Matrix.Translation(o) @ Matrix.Rotation(p['a0'], 4, Vector(p['axis'])) @ Matrix.Translation(-o)
    if '--bake' in argv or '--export' in argv: import cabin_bake as CB; CB.run(cid, c, B, k, m, obs, mt, argv)
    if vs:
        sk = shellobj(B, c); s = cycles(int(next((a[6:] for a in argv if a.startswith('--spp=')), 48))); s.view_settings.view_transform = 'AgX'; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .36, .42, 1); w.node_tree.nodes['Background'].inputs[1].default_value = float(next((a[6:] for a in argv if a.startswith('--sky=')), 1.6)); s.view_settings.exposure = float(next((a[5:] for a in argv if a.startswith('--ev=')), 1.6)); s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 16; area((3, 2.5, 3.2), (0, 0, .7), 2, 2, 260, (1, .95, .88)); area((-.5, -4, 1.9), (0, 0, .8), 2.4, 1, 90, (.8, .9, 1)); bpy.ops.mesh.primitive_plane_add(size=30)
        cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); s.collection.objects.link(co); s.camera = co; cd.clip_start = .02; s.render.resolution_x, s.render.resolution_y = (1600, 900) if '--hq' in argv else (1120, 630); VW = views(m, k); M.gpu(True)
        for v in vs: p, t, ln = VW[v]; cd.lens = ln; co.location = p; co.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = f'{M.SCR}/{cid}_{v}.png'; bpy.ops.render.render(write_still=True)
        M.gpu(False)
