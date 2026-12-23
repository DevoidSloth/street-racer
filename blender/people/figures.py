"""Still figures for rendered interiors (blender/city/rooms.py): the walkers' own bodies, heads and clothes, posed to fit furniture.
python3 blender/people/figures.py <work>   packs the built npz files of <work>/out into data/figures.npz (once, after build.sh)
in Blender: import figures; figures.place(name, x, y, z, ...)"""
import os, sys, io, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = HERE+'/data/figures.npz'
WEAR = 'blazer suit hoodie longcoat bomber cook cardigan trench blouse sweater polo linen waiter shirtdress fleece happi shorts nonno okami grandma traveller maxi skijacket yukata_e'.split()
BONES = 'pelvis spine1 spine2 chest neck head clavL upperL foreL handL fingL clavR upperR foreR handR fingR thighL shinL footL toeL thighR shinR footR toeR'.split(); PAR = [-1, 0, 1, 2, 3, 4, 3, 6, 7, 8, 9, 3, 11, 12, 13, 14, 0, 16, 17, 18, 0, 20, 21, 22]; I = {b: i for i, b in enumerate(BONES)}
TIP = {'upperL': 'foreL', 'foreL': 'handL', 'handL': 'fingL', 'fingL': 'fingtipL', 'upperR': 'foreR', 'foreR': 'handR', 'handR': 'fingR', 'fingR': 'fingtipR', 'thighL': 'shinL', 'shinL': 'footL', 'thighR': 'shinR', 'shinR': 'footR'}
G = lambda q: np.stack([q[..., 0], q[..., 2], -q[..., 1]], -1).astype('f8') # model space: x left, y up, z forward

# ---------------------------------------------------------------- packing (plain python)
def strands(k=3): # the same picture src/world/people/pack.js draws
    from PIL import Image, ImageDraw
    W, H = 512, 256; im = Image.new('RGBA', (W*k, H*k), (150, 150, 150, 0)); s = [7]
    def r(): s[0] = s[0]*16807 % 2147483647; return s[0]/2147483647
    for t in range(4):
        ti = Image.new('RGBA', (126*k, H*k), (150, 150, 150, 0)); d = ImageDraw.Draw(ti)
        for i in range(60+t*10):
            u = (r()+r())*.5; a = t*128+4+u*120; ln = H*(.62+.45*r()); b = int(95+r()*160); sw = (r()-.5)*26; ph = r()*6; w = 1.6+r()*3.2; q = [((a+(t*128+64-a)*v*v*.35+sw*v*v+math.sin(v*3+ph)*2.5*v-t*128-1)*k, v*ln*k) for v in [j/20 for j in range(21)]]; d.line(q, (b, b, b, 255), round(w*k), 'curve')
        im.paste(ti, ((t*128+1)*k, 0))
    return im.resize((W, H), Image.LANCZOS)
def build(work):
    from PIL import Image
    src = open(HERE+'/pack.py').read(); ns = dict(np=np); exec(src[src.index('def hits'):src.index('def write')], ns); exec(src[src.index('def bib'):src.index('for n in H:')], ns) # the same tidying the game's pack gets
    out = {}; jpg = lambda a, q: np.frombuffer((lambda b: (Image.fromarray(a).save(b, 'JPEG', quality=q, subsampling=0), b.getvalue())[1])(io.BytesIO()), 'u1')
    def geo(k, d):
        w = np.asarray(d['w0'], 'f8'); out[k+'.v'] = G(d['v0']).astype('f4'); out[k+'.n'] = G(d['n0']).astype('f4'); out[k+'.uv'] = d['uv0'].astype('f4'); out[k+'.w'] = np.round(w*255).astype('u1'); out[k+'.p'] = d['part0'].astype('u1'); out[k+'.ao'] = d['ao0'].astype('f4'); out[k+'.f'] = d['f0'].astype('u2')
    for n in WEAR:
        d = np.load(f'{work}/out/{n}.npz'); d = {k: d[k] for k in d.files}; J = dict(zip(map(str, d['jn']), d['jp'])); d.update(ns['clean'](d, 0, float(d['tall']))); geo('w_'+n, d); out[f'w_{n}.a'] = jpg(d['albedo'], 88); out[f'w_{n}.nm'] = jpg(d['nrm'][..., :3], 90); out[f'w_{n}.J'] = np.array([G(np.array(J[b])) for b in BONES+['fingtipL', 'fingtipR']]); out[f'w_{n}.sole'] = d['sole']; out[f'w_{n}.sex'] = d['sex']
    for f in sorted(os.listdir(work+'/out')):
        if f.startswith('head_'): n = f[5:-4]; d = np.load(f'{work}/out/{f}'); m = {k: d[k] for k in ('tone', 'hair', 'headj', 'sex')}; d = ns['bib'](d); geo('h_'+n, d); out[f'h_{n}.a'] = jpg(d['albedo'], 90); out.update({f'h_{n}.{k}': v for k, v in m.items()})
    b = io.BytesIO(); strands().save(b, 'PNG'); out['strands'] = np.frombuffer(b.getvalue(), 'u1'); a = np.load(HERE+'/data/anims.npz')
    for n in map(str, a['names']):
        if n[:2] == 'i_' or n in ('r_neutral', 'w_07_01'): out['c_'+n] = a[n+'.q'][::6]; out['s_'+n] = a[n+'.h'][::6]
    np.savez_compressed(LIB, **out); print(len(WEAR), 'outfits', round(os.path.getsize(LIB)/1e6, 1), 'MB')

# ---------------------------------------------------------------- posing
nrm = lambda v: np.asarray(v, 'f8')/max(np.linalg.norm(v), 1e-9)
def rot(ax, a): x, y, z = nrm(ax); c, s = math.cos(a), math.sin(a); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3)+s*K+(1-c)*K@K
def swing(a, b): a, b = nrm(a), nrm(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-7 else rot(c, math.atan2(s, a@b))
def mat(q): x, y, z, w = (np.asarray(q, 'f8')/np.linalg.norm(q)); return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
def frame(d, up): d = nrm(d); u = nrm(np.asarray(up)-d*(np.asarray(up)@d)); return np.stack([d, u, np.cross(d, u)], 1)
D2 = math.radians; L = None
class Body:
    """a: clip frame (standing) or a seat; hands and feet go to points given in metres: (side out from the middle, height above z, forward)."""
    def __init__(s, wear, head):
        s.J = L[f'w_{wear}.J'].copy(); s.J[I['head']] = s.J[I['neck']]+G(L[f'h_{head}.headj']); J = s.J; s.sole = float(L[f'w_{wear}.sole']); T = {**I, 'fingtipL': 24, 'fingtipR': 25}; s.al = [np.eye(3)]*24
        for b, i in I.items():
            sd = 1 if b[-1] == 'L' else -1
            if b in TIP: s.al[i] = swing(J[T[TIP[b]]]-J[i], [0, -1, 0] if b[:-1] in ('thigh', 'shin') else [sd, 0, 0])
            elif b[:-1] in ('foot', 'toe'): e = J[I['toe'+b[-1]]]-J[I['foot'+b[-1]]]; s.al[i] = rot([0, 1, 0], -math.atan2(e[0], e[2]))
        s.off = [s.al[PAR[i]]@(J[i]-J[PAR[i]]) if i else J[0]*0 for i in range(24)]; s.Q = [np.eye(3)]*24; s.P = J[:24].copy()
    def fk(s, frm=1):
        for i in range(frm, 24): s.P[i] = s.P[PAR[i]]+s.Q[PAR[i]]@s.off[i]
    def limb(s, a, b, e, tgt, pole): # two bones reach a point; returns nothing, moves the joints
        A, l1, l2 = s.P[a], np.linalg.norm(s.off[b]), np.linalg.norm(s.off[e]); d = np.asarray(tgt)-A; D = np.linalg.norm(d); d = d/D; D = min(max(D, abs(l1-l2)+.02), (l1+l2)*.995); p = np.asarray(pole, 'f8'); p = nrm(p-d*(p@d)); c = (l1*l1+D*D-l2*l2)/(2*l1*D); m = d*c+p*math.sqrt(max(0, 1-c*c)); k = A+m*l1; return m, nrm(A+d*D-k)
    def arm(s, S, tgt, hand=None, pole=None, curl=.2, roll=0.):
        sg = 1 if S == 'L' else -1; u, f, h, g = (I[b+S] for b in ('upper', 'fore', 'hand', 'fing')); C = s.Q[I['chest']]; T = np.array([sg, 0, 0.])
        m, n = s.limb(u, f, h, tgt, C@np.array(pole or [sg*.45, -.8, -.45])); s.Q[u] = swing(C@T, m)@C; s.fk(f); base = swing(s.Q[u]@T, n)@s.Q[u]
        hd = nrm(hand if hand is not None else n); up = frame(hd, [0, 1, 0] if abs(hd[1]) < .9 else [sg*1., 0, 0])[:, 1]; up = rot(hd, roll*sg)@up; H0 = np.stack([T, [0, 1, 0], np.cross(T, [0, 1, 0])], 1); H = frame(hd, up)@H0.T; b_up = base@np.array([0, 1., 0]); s.Q[f] = frame(n, b_up*.5+up*.5)@H0.T; s.Q[h] = H; s.Q[g] = rot(np.cross(hd, up), -curl)@H; s.fk(f)
    def leg(s, S, tgt, pole=(0, .25, 1), foot=0., tilt=0.):
        t, k, a, o = (I[b+S] for b in ('thigh', 'shin', 'foot', 'toe')); m, n = s.limb(t, k, a, tgt, pole); R = rot([1, 0, 0], -math.pi/2) # the thigh's own front turns up when the leg comes forward
        for b, d in ((t, m), (k, n)): s.Q[b] = swing([0, -1, 0], d) if d[2] < .9 else swing(R@np.array([0, -1., 0]), d)@R
        s.Q[a] = rot([0, 1, 0], foot)@rot([1, 0, 0], tilt); s.Q[o] = rot([0, 1, 0], foot)@rot([1, 0, 0], tilt*.3); s.fk(t)
def look(B, yaw, pitch, roll=0): C = B.Q[I['chest']]; B.Q[I['neck']] = rot([0, 1, 0], yaw*.45)@rot([1, 0, 0], pitch*.4)@C; B.Q[I['head']] = rot([0, 1, 0], yaw)@rot([1, 0, 0], pitch)@rot([0, 0, 1], roll)@rot([0, 1, 0], math.atan2(C[0, 2], C[2, 2])); B.fk(I['neck'])
def pose(B, clip='i_neutral', t=0, seat=None, lean=0., bend=0., twist=0., look_=(0, 0), head=None, hands=(), feet=None, knees=.12, cross=False, hipz=0., drop=0.):
    """seat: height of the hip joints. lean: whole trunk forward; bend: rounding of the back. hands: {'L': (side, height, forward, {options})}"""
    q = L['c_'+clip]; q = q[int(t*len(q)) % len(q)]/32767.; B.Q = [mat(k) for k in q]; J = B.J; leg = (J[I['thighL'], 1]+J[I['thighR'], 1]-J[I['footL'], 1]-J[I['footR'], 1])/2
    Yw = rot([0, 1, 0], -math.atan2(B.Q[0][0, 2], B.Q[0][2, 2])); B.Q = [Yw@k for k in B.Q] # clips face where they like; figures face forward
    if seat is not None: 
        for b, k in (('pelvis', -.12+lean*.6), ('spine1', lean*.8+bend*.2), ('spine2', lean+bend*.6), ('chest', lean+bend), ('clavL', lean+bend), ('clavR', lean+bend)): B.Q[I[b]] = rot([0, 1, 0], twist*(0 if b == 'pelvis' else .5 if b[:5] == 'spine' else 1))@rot([1, 0, 0], k)
    elif lean or twist or bend:
        for i in range(1, 16): b = BONES[i]; k = .35 if b == 'spine1' else .7 if b == 'spine2' else 1; B.Q[i] = rot([0, 1, 0], twist*k)@rot([1, 0, 0], lean*k+bend*k)@B.Q[i]
    B.P[0] = J[0]; B.fk()
    if seat is not None: d = (B.P[I['thighL']]+B.P[I['thighR']])/2; B.P += np.array([-d[0], seat-d[1], hipz-d[2]])
    else: low = min(B.P[I[b], 1]-J[I[b], 1] for b in ('footL', 'footR', 'toeL', 'toeR')); d = (B.P[I['footL']]+B.P[I['footR']])/2; B.P -= np.array([d[0], low+drop, d[2]])
    if seat is not None:
        f0 = J[I['footL'], 1]
        for S, sg in (('L', 1), ('R', -1)):
            if cross: B.leg(S, (-sg*.13, f0+(.03 if sg > 0 else .0), hipz+(.33 if sg > 0 else .40)), (sg*1.1, .35, .45), -sg*1.25, .5)
            else: o = (feet or {}).get(S, (.13, 0, .40)); B.leg(S, (sg*o[0], o[1]+f0, o[2]), (sg*knees, .5, 1), sg*(o[3] if len(o) > 3 else .15), o[4] if len(o) > 4 else 0.)
    elif feet:
        for S, o in feet.items(): sg = 1 if S == 'L' else -1; B.leg(S, (sg*o[0], o[1]+J[I['footL'], 1], o[2]), (sg*knees, 0, 1), sg*(o[3] if len(o) > 3 else .15), o[4] if len(o) > 4 else 0.)
    if head is not None or seat is not None or hands: h = head or look_; look(B, *(list(h)+[0, 0])[:3]) if (seat is not None or head) else None
    for S, o in dict(hands).items(): sg = 1 if S == 'L' else -1; op = dict(o[3]) if len(o) > 3 else {}; B.arm(S, np.array([sg*o[0], o[1], o[2]]), **op)
    return B
def skin(B, wear, head):
    out = []; J = B.J; M = [B.Q[i]@B.al[i] for i in range(24)]
    for k in ('w_'+wear, 'h_'+head):
        v, n, w = L[k+'.v'].astype('f8'), L[k+'.n'].astype('f8'), L[k+'.w'].astype('f8'); p = L[k+'.p']
        if k[0] == 'h': st = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); v = v-n*(.016*(p == 0)*st(-.015, -.055, v[:, 1])*st(.034, .058, np.abs(v[:, 0])))[:, None]; v = v+J[I['neck']]
        W = w[:, :24].copy(); side = np.clip(v[:, 0]/.16+.5, 0, 1); side = side*side*(3-2*side); bent = max(0, 1-abs(B.Q[I['thighL']][1, 1]))
        for q in range(6): # skirt panels follow the thighs in front and hang from the hips behind
            f = .5+.5*math.cos(q*math.pi/3); th = (.45+.55*f) if bent > .3 else .5; u, l = w[:, 24+q], w[:, 30+q]
            W[:, 0] += u*(1-th)+l*(1-th)*.5; W[:, 16] += u*th*side; W[:, 20] += u*th*(1-side); low = l*(1-(1-th)*.5); W[:, 17] += low*side; W[:, 21] += low*(1-side)
        W /= np.maximum(W.sum(1, keepdims=True), 1e-6); o = np.zeros_like(v); m = np.zeros_like(n)
        for i in range(24):
            r = W[:, i] > .002
            if r.any(): o[r] += W[r, i:i+1]*((v[r]-J[i])@M[i].T+B.P[i]); m[r] += W[r, i:i+1]*(n[r]@M[i].T)
        out.append((o, m/np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-6)))
    return out

# ---------------------------------------------------------------- Blender
lin = lambda h: [((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 if int(h[i:i+2], 16) > 10 else int(h[i:i+2], 16)/3294.6 for i in (0, 2, 4)]
TMP = None; IMG = {}; MATS = {}
def load():
    global L, TMP
    if L is None: z = np.load(LIB); L = {k: z[k] for k in z.files}
    if TMP is None: import tempfile; TMP = tempfile.mkdtemp(prefix='figures_')
def image(k, data=False):
    import bpy
    f = f'{TMP}/{k}.'+('png' if k == 'strands' else 'jpg')
    if not os.path.exists(f): open(f, 'wb').write(L[k].tobytes())
    im = bpy.data.images.load(f, check_existing=True); im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return im
def material(kind, key='', matte=None):
    import bpy
    m = bpy.data.materials.new('fig_'+kind); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; B = N['Principled BSDF']; S = B.inputs
    def tex(k, data=False): t = N.new('ShaderNodeTexImage'); t.image = image(k, data); return t
    def mul(a, b): x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = 'MULTIPLY'; x.inputs[0].default_value = 1; K.new(a, x.inputs[6]); K.new(b, x.inputs[7]); return x.outputs[2]
    at = N.new('ShaderNodeVertexColor'); at.layer_name = 'tint'; S['Roughness'].default_value = {'cloth': .86, 'shoe': .45, 'skin': .55, 'face': .5, 'hair': .42, 'eye': .1, 'matte': .5, 'solid': .6}[kind]; S['Specular IOR Level'].default_value = {'cloth': .2, 'skin': .3, 'face': .35, 'hair': .4}.get(kind, .5)
    if kind == 'matte': S['Base Color'].default_value = (*matte, 1); S['Emission Color'].default_value = (*matte, 1); S['Emission Strength'].default_value = .10 if matte[0] > .5 else 0; return m # a shop spot on the white one
    if kind in ('cloth', 'shoe', 'skin'):
        K.new(mul(tex(f'w_{key}.a').outputs[0], at.outputs[0]), S['Base Color']); n = tex(f'w_{key}.nm', True); sp = N.new('ShaderNodeSeparateColor'); cb = N.new('ShaderNodeCombineColor'); K.new(n.outputs[0], sp.inputs[0]); K.new(sp.outputs[0], cb.inputs[0]); K.new(sp.outputs[1], cb.inputs[1]); cb.inputs[2].default_value = 1; nm = N.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = 1.2 if kind == 'cloth' else .7; K.new(cb.outputs[0], nm.inputs[1]); K.new(nm.outputs[0], S['Normal'])
        if kind == 'cloth': S['Sheen Weight'].default_value = .12
    if kind == 'face': K.new(mul(tex(f'h_{key}.a').outputs[0], at.outputs[0]), S['Base Color'])
    if kind in ('face', 'skin'): S['Subsurface Weight'].default_value = .12; S['Subsurface Radius'].default_value = (1, .36, .22); S['Subsurface Scale'].default_value = .012
    if kind == 'hair':
        t = tex('strands'); t.extension = 'CLIP'; K.new(t.outputs[1], S['Alpha']); r = N.new('ShaderNodeMapRange'); K.new(t.outputs[0], r.inputs[0]); r.inputs[3].default_value = .2; r.inputs[4].default_value = 1.25; c = N.new('ShaderNodeCombineColor'); [K.new(r.outputs[0], c.inputs[i]) for i in range(3)]; K.new(mul(c.outputs[0], at.outputs[0]), S['Base Color'])
    if kind in ('solid',): K.new(at.outputs[0], S['Base Color'])
    if kind == 'eye':
        u = N.new('ShaderNodeUVMap'); v = N.new('ShaderNodeVectorMath'); v.operation = 'DISTANCE'; v.inputs[1].default_value = (.5, .5, 0); K.new(u.outputs[0], v.inputs[0]); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp; e.interpolation = 'CONSTANT'; e.elements[0].color = (.004, .004, .004, 1); e.elements[1].position = .10; e.elements[1].color = (*L[f'h_{key}.eyec'], 1) if f'h_{key}.eyec' in L else (.05, .022, .01, 1); x = e.elements.new(.25); x.color = (.55, .50, .47, 1); K.new(v.outputs['Value'], r.inputs[0]); K.new(r.outputs[0], S['Base Color'])
    return m
def mesh(name, v, n, uv, f, p, tint, mats, face):
    import bpy
    me = bpy.data.meshes.new(name); me.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], f.tolist()); f = np.asarray(f, int); li = f.ravel()
    ul = me.uv_layers.new(name='uv'); U = uv[li].astype('f4').copy(); U[:, 1] = 1-U[:, 1]; ul.data.foreach_set('uv', U.ravel()); c = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.concatenate([tint, np.ones((len(v), 1))], 1).astype('f4').ravel())
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', face.astype('i4')); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.normals_split_custom_set_from_vertices(np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1).tolist()); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def cylinder(a, b, r, m):
    import bpy
    from mathutils import Vector
    a, b = (Vector((q[0], -q[2], q[1])) for q in (a, b)); bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=(b-a).length, vertices=32, location=(a+b)/2); o = bpy.context.object; o.rotation_euler = (b-a).to_track_quat('Z', 'Y').to_euler(); o.data.materials.append(m); bpy.ops.object.shade_smooth()
def egg(c, a, s, m): # the plain head of a shop dummy
    import bpy
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(c[0], -c[2], c[1]), rotation=(-.12, 0, a), segments=40, ring_count=24); o = bpy.context.object; o.scale = (.078*s, .096*s, .122*s)
    for v in o.data.vertices: k = 1-.24*max(0, -v.co.z)**1.5; v.co.x *= k; v.co.y = v.co.y*k-.10*max(0, -v.co.z)
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
def place(wear, who, x, y, z=0, yaw=0, colours=None, matte=None, scale=1., seat=None, hairc=None, **p):
    """A figure at (x, y, z) in Blender units, turned yaw degrees (0 = towards -y, 90 = towards +x). seat = height of the seat above z."""
    load(); B = Body(wear, who); s = scale
    if seat is not None: # sit down until the cloth touches the seat
        h = seat/s+.10
        for _ in range(3):
            pose(B, seat=h, **p); (v, n), (hv, hn) = skin(B, wear, who); hp = B.P[I['thighL']]; q = np.isin(L[f'w_{wear}.p'], (2, 3, 4)) & (np.abs(v[:, 2]-hp[2]) < .10) & (v[:, 1] > h-.25) & (L[f'w_{wear}.w'][:, [0, 16, 20]].sum(1) > 200); low = np.percentile(v[q, 1], 4) if q.any() else h-.1; h += seat/s-.012-low
    else: pose(B, **p); (v, n), (hv, hn) = skin(B, wear, who)
    a = D2(yaw); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]); T = lambda q: q@R.T*s+np.array([x, z, -y])
    P = L[f'w_{wear}.p'].astype(int); C = {**dict(top='d8d8dc', bottom='24262c', outer='3a3d45', shoes='1a1614', accent='3a3d45'), **(colours or {})}; C = {k: np.array(lin(c) if isinstance(c, str) else c) for k, c in C.items()}; tone = np.array([((t+.055)/1.055)**2.4 for t in L[f'h_{who}.tone']]); hc = L[f'h_{who}.hair'] if hairc is None else np.array(hairc); ao = L[f'w_{wear}.ao']
    tab = np.array([tone, hc, C['top'], C['bottom'], C['outer'], C['shoes'], C['accent'], [1, 1, 1], [1, 1, 1], [1, 1, 1], [1, 1, 1]]); t = tab[P]*(.75+.25*ao)[:, None]; uv = L[f'w_{wear}.uv']
    f = L[f'w_{wear}.f'].astype(int); fp = P[f[:, 0]]; hf = L[f'h_{who}.f'].astype(int); hp = L[f'h_{who}.p'].astype(int); huv = L[f'h_{who}.uv'].copy(); hq = hp[hf[:, 0]]
    if matte: m = [material('matte', matte=matte)]; mesh('fig', T(v), n@R.T, uv, f, P, t, m, fp*0); nk = B.P[I['neck']]; cylinder(T(nk[None]-[0, .03, 0])[0], T(B.P[I['head']][None]+[0, .03, .01])[0], .052*s, m[0]); egg(T((B.P[I['head']]+B.Q[I['head']]@np.array([0, .075, .012]))[None])[0], a, s, m[0]); return B
    fm = np.select([fp == 0, (fp == 5) | (fp == 7)], [1, 2], 0); mats = [material(q, wear) for q in ('cloth', 'skin', 'shoe')]; mesh('fig', T(v), n@R.T, uv, f, P, t, mats, fm)
    ht = np.where((hp == 1)[:, None], hc*(.62+.38*L[f'h_{who}.ao'])[:, None], (.8+.2*L[f'h_{who}.ao'])[:, None]*np.ones(3)); hu = huv[hf][..., 0]-2; strand = ((hu > -.01) & (hu < 1.001) & (np.abs(hu-.02) > .0001)).all(1); huv[hp == 1, 0] -= 2; mesh('fig_h', T(hv), hn@R.T, huv, hf, hp, ht, [material('face', who), material('hair'), material('eye', who), material('solid')], np.select([hq == 0, (hq == 1) & strand, hq == 8], [0, 1, 2], 3)); return B
# ---------------------------------------------------------------- who is in which room of blender/city/rooms.py, in the order the room calls person()
COL = dict(blazer='outer 262a35 7d766a 55434a 2f3d4a a39684|top eef1f5 f3ece4|bottom 1e2129 2b2d33 50463f', suit='outer 1f2430 3a3632 252b3a 4a4d55|top eef1f5 cfd9e6|bottom 1f2430 2b2927 252b3a|accent 6d2230 2a4a78 3f5a48 7a6234', hoodie='outer 6b6f78 7c3436 3c5a4c c4bba8 45506e a8743a|bottom 2c3c57 23262e 3b4f70|shoes e8e6e1 2a2c31 b9443c', longcoat='outer b09a80 7a4a44 5a6a74 c9beac|top e6dccb 3a3a42|bottom 23262e', bomber='outer 3c4a3a 8a5a6a 6a4a8a b8b2a8 a34a34|top f0ece4 c8a0a8|bottom 5a6a86 8a8478 2b2f3a', cook='top e9e6de 5a6a7c|bottom 23262e|accent 28344e 6a2a2a 2c2c30 3f5444', cardigan='outer 7a5a44 4a5a52 5a4a5e 3f4a62|top dfe3e6 e8dfd0|bottom 4a4640 33363e|shoes 4a3020', blouse='top fbf7ee d8604a 5a8fb0 f0c858 e8d0d8 6a8a6a|bottom 3f5068 2b2f3a b8765a d8c8a8', sweater='top 7a2c2c 2c3c56 4a5a4c 6a6e76 a8743a|bottom 2c3c57 5e5a4a 23262e', polo='top 2f4a6e a8443c 5a7a5e d8b04a e6b8a4|bottom 3a4456 8a7a60 5c6470|shoes d8d2c4 2f3a4c', linen='top f0ebe0 c9d6df e9d3c4|bottom 5a6a7c 3e4654 7d7463|shoes 5b3d28', waiter='top fbfaf6|bottom 1c1d21|accent 1f2024 5a1f28 2f4438|shoes 141416', shirtdress='top dce8f2 e8c8b8 8fae98 e0b89a|accent 7a4a30 2f4a6a|shoes e8e6e1 b9443c', fleece='outer c2542f 2f6f8c 4e6b45 d0a02e 7d3340|bottom 23252c 3a3f4a|shoes 6a5a48', happi='outer 2a3c66 7a2a2c 2f5a4c|top f0ece2|bottom 23262e|accent e8e2d2 c79a3a', shorts='top c23a34 2f6f94 e8e2d2 3f7d5a|bottom 3a3d45 4a5c78|shoes e8e6e1 b9443c', nonno='outer 4a4038 3a4048|top f4f0e6|bottom 4a4a48', grandma='outer 8a7a5a 8a4a44 5a5a6a|top f0eae0|bottom 6a7a7a a89a90', traveller='outer 6a5a40 3a4252 7a4f34|top d8d0c0 8c3b34|bottom 5e5a4a 2e3036')
def colours(wear, k): return {(q := g.split())[0]: q[1+k % (len(q)-1)] for g in COL.get(wear, '').split('|') if g}
F = lambda i, o=0, **k: dict(hand=(i, o, 1), **k)
DESK = lambda f=.33, h=.77, s=.13: {'L': (s, h, f, F(-.25)), 'R': (s+.02, h, f+.02, F(.2))} # palms on a desk or a counter
KNEES = {'L': (.15, .63, .33, F(-.15, -.3)), 'R': (.15, .62, .31, F(.15, -.3))}
def HOLD(h=1.1, f=.28, s=.06): return {'L': (s, h, f, F(-.6, .3, roll=-.9)), 'R': (s, h-.02, f, F(.6, .3, roll=-.9))}
STOOL = {'L': (.12, .20, .27), 'R': (.12, .20, .31)}
def sit(w, h, yaw, k=0, seat=.5, on='', **p): return dict(wear=w, who=h, yaw=yaw, k=k, seat=seat, on=on, **p)
def stand(w, h, yaw, k=0, clip='i_neutral', **p): return dict(wear=w, who=h, yaw=yaw, k=k, clip=clip, **p)
desk = lambda w, h, k, yaw=180, **p: sit(w, h, yaw, k, **{**dict(hands=DESK(), lean=.08, bend=.08, head=(0, .10), dy=0), **p})
stool = lambda w, h, k, yaw=180, e=.40, top=1.08, **p: sit(w, h, yaw, k, **{**dict(seat=.62, feet=STOOL, hands=DESK(e, top+.02), lean=.16, bend=.14, head=(0, .30)), **p})
chair = lambda w, h, yaw, k, f=.34, top=.76, **p: sit(w, h, yaw, k, **{**dict(seat=.46, on='chair', hands=DESK(f, top+.02), lean=.06, bend=.08, head=(0, .10)), **p})
slot = lambda w, h, yaw, k, **p: sit(w, h, yaw, k, **{**dict(seat=.5, hands={'L': KNEES['L'], 'R': (.10, .86, .36, F(-.1))}, feet={'L': (.10, 0, .30), 'R': (.12, 0, .22)}, lean=.05, bend=.06, head=(0, .02)), **p})
PACH = [('suit', 'takeshi', 1), ('blouse', 'aoi', 2), ('cardigan', 'aldo', 0), ('hoodie', 'ren', 3), ('blazer', 'naomi', 4), ('polo', 'kenji', 3), ('fleece', 'fumiko', 4), ('sweater', 'haru', 0), ('grandma', 'nonna', 1), ('linen', 'omar', 1), ('bomber', 'yuki', 2), ('traveller', 'lars', 2), ('shirtdress', 'mei', 1), ('nonno', 'shoji', 0), ('cook', 'olav', 1), ('longcoat', 'priya', 3)]
MAHJ = [('cardigan', 'takeshi', 1), ('blouse', 'fumiko', 3), ('polo', 'kenji', 0), ('nonno', 'aldo', 1), ('hoodie', 'haru', 5), ('blazer', 'naomi', 1), ('suit', 'marco', 2), ('grandma', 'nonna', 2), ('sweater', 'ren', 4), ('bomber', 'aoi', 3), ('linen', 'lars', 0), ('fleece', 'mei', 1)]
def cast(room, n, x, y):
    if room == 15: w, h, k = PACH[n]; s = -1 if x < 0 else 1; return slot(w, h, 90*s, k, bend=.04+.05*(n % 3), head=((n*37 % 5-2)*.08, .02+.05*(n % 3)))
    if room == 17: w, h, k = MAHJ[n]; a, b = min(((-1., 1.1), (1., 1.4), (-.9, 2.8), (1.05, 3.0)), key=lambda t: abs(t[0]-x)+abs(t[1]-y)); yaw = 0 if abs(x-a) < .1 else 90 if x < a else -90; return chair(w, h, yaw, k, .33, .76, head=((n*37 % 5-2)*.12, .22+.06*(n % 3)), hands=[DESK(.33, .78), {'L': (.14, .78, .34, F(-.3)), 'R': (.05, .80, .46, F(.0))}, {'L': (.16, .80, .24, F(-1.2)), 'R': (.14, .78, .36, F(-.2))}][n % 3])
    return CAST[room][n]
CAST = {
    0: [desk('blazer', 'yuki', 3), desk('suit', 'takeshi', 1), stand('blouse', 'naomi', 52, 2, 'i_folded')],
    1: [desk('hoodie', 'haru', 0, lean=.2, bend=.22, head=(.05, .12))],
    2: [sit('sweater', 'kenji', 80, 4, .42, dx=-.12, lean=-.16, bend=.12, head=(0, .30), hands=HOLD(.82, .30), feet={'L': (.10, 0, .52), 'R': (.13, 0, .40)}, prop='phone')],
    3: [stand('blouse', 'aoi', 180, 1, lean=.10, head=(.15, .40), hands={'L': (.16, .97, .40, F(-.4)), 'R': (.12, .99, .38, F(.1))})],
    5: [chair('suit', 'lars', 90, 0, .36, dx=-.06, head=(-.2, 0)), chair('blazer', 'giulia', 90, 2, .36, dx=-.06, head=(-.5, .1)), chair('blouse', 'mei', -90, 0, .36, dx=.06, hands=HOLD(.90, .30, .03), head=(.1, .05)), chair('polo', 'omar', -90, 2, .34, dx=.06, lean=-.08, head=(.5, 0))],
    7: [stand('shorts', 'jonas', 180, 1, 'r_neutral', t=.35), stand('fleece', 'astrid', 180, 0, 'w_07_01', t=.1)],
    8: [stool('suit', 'takeshi', 2), stool('hoodie', 'olav', 1, head=(-.5, .05)), stool('bomber', 'mei', 1, head=(.4, .10), lean=.10), stand('cook', 'kenji', 0, 0, lean=.12, head=(0, .4), hands=HOLD(1.02, .32, .09), prop='bowl'), stand('happi', 'ren', -20, 0, 'i_talk2')],
    9: [stand('hoodie', 'haru', -90, 4, 'i_pocket', hands={'R': (.12, 1.18, .48, F(.1, .1))}, head=(0, .15)), stand('longcoat', 'freja', 80, 1, 'i_bus2', hands={'L': (.10, .98, .42, F(-.1))}, head=(.1, .35))],
    10: [stand('bomber', 'aoi', -90, 1, lean=.12, hands=DESK(.36, 1.04, .14), head=(0, .16)), stand('hoodie', 'ren', 90, 2, lean=.16, hands=DESK(.38, 1.04, .16), head=(0, .16)), stand('polo', 'jonas', 180, 3, 'i_bus1', lean=.06, hands=DESK(.44, 1.06, .16), head=(0, .15))],
    11: [stool('suit', 'marco', 0, 172, .36, 1.11, seat=.75, on='stool', feet={'L': (.12, .30, .27), 'R': (.12, .30, .3)}, head=(.5, .08)), stool('shirtdress', 'sofia', 1, 195, .36, 1.11, seat=.75, on='stool', feet={'L': (.10, .30, .27), 'R': (.10, .30, .3)}, lean=.06, head=(-.4, .05)), stool('cardigan', 'aldo', 0, 180, .36, 1.11, seat=.75, on='stool', feet={'L': (.13, .30, .27), 'R': (.13, .30, .3)}, bend=.24), stand('waiter', 'luca', 8, 0, hands=HOLD(1.18, .26, .05), head=(0, .3), prop='glass')],
    12: [stand('shirtdress', 'yuki', 18, 0, 'i_akimbo', matte=(.96, .95, .93)), stand('suit', 'lars', -14, 0, 'i_pocket', matte=(.012, .012, .014)), stand('blazer', 'ingrid', 8, 1, 'i_behind')],
    13: [sit('traveller', 'olav', 6, 1, .46, dy=.02, lean=.16, bend=.16, head=(0, .42), hands=HOLD(.80, .34), feet={'L': (.16, 0, .40), 'R': (.14, 0, .34)}, prop='phone')],
    14: [stand('longcoat', 'fumiko', 55, 0, 'i_bus1', hands=HOLD(1.08, .30, .09), head=(0, .42), prop='book')],
    16: [stool('hoodie', 'kwame', 3, 185, .42, on='stool'), stool('blouse', 'yuki', 0, 172, .42, on='stool', lean=.08, head=(.45, .05)), stool('suit', 'kenji', 1, 180, .42, on='stool'), stool('blazer', 'naomi', 4, 190, .42, on='stool', lean=.10, head=(-.45, .1)), stand('happi', 'takeshi', 0, 0, lean=.12, head=(.1, .38), hands={'L': (.16, 1.08, .40, F(-.2)), 'R': (.14, 1.12, .42, F(.1))})],
    18: [stand('cook', 'takeshi', 6, 0, 'i_akimbo', own=dict(accent='17324f'))],
    19: [stand('cook', 'haru', -6, 0, head=(.1, .3), hands={'L': (.14, 1.02, .38, F(-.4)), 'R': (.14, 1.05, .36, F(.2))}, lean=.06, own=dict(accent='6a4a30')), stand('longcoat', 'amara', 165, 0, 'i_bus2', lean=.10, head=(-.2, .35))],
    20: [sit('polo', 'jonas', 90, 0, .56, dx=.0, z=0, hands=dict(L=(.17, .72, .32, F(0, -.1)), R=(.17, .72, .32, F(0, -.1))), feet={'L': (.10, .10, .42), 'R': (.10, .10, .36)}, lean=-.05, head=(0, .06)), stand('waiter', 'ren', 72, 2, lean=.10, head=(0, .22), hands={'L': (.10, 1.36, .40, F(-.4)), 'R': (.10, 1.40, .42, F(.3))}), sit('blouse', 'sofia', 84, 3, .45, dx=-.08, lean=.04, bend=.1, head=(0, .36), hands=HOLD(.82, .30), feet={'L': (.07, 0, .40), 'R': (.08, 0, .46)}, prop='phone')],
    21: [sit('sweater', 'erik', 14, 2, .5, 'stool', lean=.08, bend=.12, head=(.28, .34), hands={'L': (.40, .99, .25, dict(hand=(.1, .7, .7), curl=1.1)), 'R': (.08, .84, .33, dict(hand=(.5, -.5, .1), curl=.5))}, feet={'L': (.16, .0, .40), 'R': (.15, .0, .22)}, prop='guitar')],
    22: [stand('blouse', 'fumiko', -8, 0, hands=HOLD(1.02, .24, .05), head=(.1, .28), prop='flowers', own=dict(bottom='2b2f3a'))],
    23: [stand('sweater', 'marco', 62, 0, 'i_akimbo', head=(0, .32), lean=.05, own=dict(bottom='1c2e58', shoes='1a1614'))],
    24: [chair('cardigan', 'aldo', 180, 1, .40, bend=.2, head=(.2, .32)), chair('blazer', 'priya', 180, 4, .40, head=(.25, .12)), chair('hoodie', 'haru', 0, 2, .40, lean=.14, head=(0, .22))],
    25: [desk('polo', 'takeshi', 1, lean=.16, bend=.16, head=(0, .2)), stand('blouse', 'zola', 158, 3, 'i_folded')],
    26: [sit('linen', 'takeshi', -90, 1, .08, cross=True, dx=.05, lean=.10, bend=.16, head=(.15, .16), hands={'L': (.17, .41, .40, F(-.4)), 'R': (.10, .43, .42, F(-.3))}, prop='cup')],
    27: [desk('sweater', 'ren', 1, lean=.12, bend=.18, head=(.05, .05))],
    28: [chair('polo', 'erik', 90, 2, .38, dx=0, head=(-.1, .2)), chair('blouse', 'aoi', 90, 0, .38, dx=0, head=(-.35, .02)), chair('cardigan', 'kenji', -90, 0, .38, dx=0, head=(.2, .10)), stand('grandma', 'nonna', -8, 0, hands=HOLD(1.0, .30, .10), head=(0, .3), prop='dish')],
    29: [stand('traveller', 'omar', 35, 0, 'i_bus1', lean=-.05, head=(0, .12), hands={'L': (.20, .98, .36, dict(hand=(-.5, .0, 1), roll=1.4)), 'R': (.20, .98, .36, dict(hand=(.5, .0, 1), roll=1.4))}, prop='box')],
    30: [stand('bomber', 'yuki', -8, 0, drop=.06, feet={'L': (.24, 0, .06, .5), 'R': (.16, 0, -.05, .4)}, hands={'L': (.42, 1.72, .12, dict(hand=(.4, 1, 0))), 'R': (.34, 1.02, .08, dict(hand=(-.6, -.2, .4)))}, lean=.04, twist=.25, head=(.25, -.1)),
         stand('hoodie', 'ren', 6, 0, drop=.10, feet={'L': (.16, 0, -.02, .4), 'R': (.34, 0, .10, .6)}, hands={'L': (.55, 1.42, .18, dict(hand=(1, .15, .2))), 'R': (.10, 1.28, .32, dict(hand=(-1, .1, .3)))}, twist=-.2, lean=.05, head=(-.2, 0)),
         stand('blouse', 'aoi', -14, 2, drop=.05, feet={'L': (.13, 0, .10, .3), 'R': (.18, 0, -.08, .5)}, hands={'L': (.12, 1.36, .30, dict(hand=(-.6, .9, .2))), 'R': (.46, 1.62, .10, dict(hand=(.5, 1, .1)))}, twist=-.3, head=(-.1, -.12), own=dict(top='f0c858')),
         stand('shorts', 'kwame', 10, 0, drop=.12, feet={'L': (.32, 0, .02, .6), 'R': (.24, 0, .02, .6)}, hands={'L': (.40, 1.08, .28, dict(hand=(.4, .8, .5))), 'R': (.40, 1.12, .28, dict(hand=(.4, .8, .5)))}, lean=.14, head=(.1, 0)),
         stand('sweater', 'haru', -4, 0, 'i_elated', t=.4)],
    31: [stand('linen', 'omar', 205, 2, lean=.24, bend=.1, head=(0, .32), hands={'L': (.18, .80, .42, F(-.3)), 'R': (.10, .84, .44, F(.0))})]}
def furniture(kind, R, seat):
    """drawn round the figure's own origin, facing -y; returns the objects"""
    m = R.M((.10, .055, .03), .45); st = R.M((.03, .03, .035), .3); o = []
    if kind == 'chair': o += [R.box(-.21, -.20, seat-.04, .21, .20, seat, m, .012), R.box(-.20, .19, seat+.10, .20, .215, seat+.42, m, .01)]+[R.box(a-.016, b-.016, 0, a+.016, b+.016, seat-.03 if b < 0 else seat+.42, m) for a in (-.18, .18) for b in (-.17, .20)]
    if kind == 'stool': o += [R.cyl(0, 0, seat-.06, .17, .06, R.M((.16, .03, .02), .45)), R.cyl(0, 0, .02, .028, seat-.08, st), R.cyl(0, 0, 0, .19, .02, st)]
    return o
def prop(kind, R, h, f): # held things, between the hands at height h and distance f
    y = -f-.06; c = math.cos; m = R.M
    if kind == 'phone': o = R.box(-.036, y-.004, h, .036, y+.004, h+.145, m((.01, .01, .012), .2)); o.rotation_euler = (-.7, 0, 0); q = R.box(-.032, y+.004, h+.005, .032, y+.006, h+.14, m((.55, .7, 1), .4, 1.2)); q.rotation_euler = (-.7, 0, 0); return [o, q]
    if kind == 'bowl': return [R.cyl(0, y-.03, h-.01, .055, .075, m((.45, .04, .03), .25), r2=.10)]
    if kind == 'dish': return [R.cyl(0, y-.05, h, .08, .025, m((.88, .86, .80), .2), r2=.14), R.sph(0, y-.05, h+.03, .09, m((.55, .25, .08), .5), (1, 1, .45))]
    if kind == 'glass': return [R.cyl(0, y-.01, h, .032, .10, m((.9, .95, 1), .02, 0, 0, .9)), R.box(-.05, y-.03, h-.05, .03, y+.0, h+.03, m((.85, .85, .82), .9), .015)]
    if kind == 'cup': return [R.cyl(-.08, -.50, .37, .035, .075, m((.25, .32, .28), .3))]
    if kind == 'book': q = [R.box(-.13, y-.08, h+.02, 0, y-.065, h+.22, m((.86, .83, .75), .8)), R.box(0, y-.08, h+.02, .13, y-.065, h+.22, m((.86, .83, .75), .8)), R.box(-.135, y-.095, h+.015, .135, y-.08, h+.225, m((.35, .06, .05), .5))]; [setattr(o, 'rotation_euler', (-.6, 0, 0)) for o in q]; return q
    if kind == 'box': return [R.box(-.21, y-.24, h-.05, .21, y+.06, h+.25, m((.50, .34, .18), .9)), R.box(-.212, y-.242, h+.09, .212, y+.062, h+.14, m((.75, .65, .45), .4))]
    if kind == 'flowers': import random as rd; g = rd.Random(3); return [R.cyl(0, y-.02, h-.10, .03, .26, m((.9, .88, .8), .7), r2=.13)]+[R.sph(g.uniform(-.13, .13), y-.02+g.uniform(-.1, .1), h+.18+g.uniform(0, .08), .042, m(g.choice([(.9, .08, .2), (1, .55, .7), (.95, .95, .9), (1, .75, .1)]), .6)) for _ in range(20)]+[R.sph(g.uniform(-.14, .14), y-.02+g.uniform(-.1, .1), h+.14, .04, m((.06, .26, .06), .6), (1, .5, 1.5)) for _ in range(9)]
    if kind == 'guitar': b = m((.62, .28, .05), .12); d = m((.05, .025, .015), .4); q = math.pi/2; return [R.cyl(-.17, -.265, .69, .165, .075, b, (q, 0, 0)), R.cyl(.02, -.265, .735, .125, .075, b, (q, 0, 0)), R.cyl(-.03, -.305, .73, .045, .004, d, (q, 0, 0)), R.box(.02, -.325, .80, .62, -.305, .845, d), R.box(.60, -.325, .79, .74, -.305, .855, d)]
    return []
def person(R, room, n, x, y, z, c):
    import bpy
    from mathutils import Matrix, Vector
    p = dict(cast(room, n, x, y)); w, who, yaw, k = (p.pop(q) for q in ('wear', 'who', 'yaw', 'k')); on, pr, own = p.pop('on', ''), p.pop('prop', ''), p.pop('own', {}); x += p.pop('dx', 0); y += p.pop('dy', 0); col = {**colours(w, k), **own}; load()
    main = 'outer' if 4 in L[f'w_{w}.p'] else 'top'
    if c and main not in own: col[main] = c
    if 'seat' in p: z = p.pop('z', 0)
    place(w, who, x, y, z, yaw, col, hairc=(.10, .09, .085) if who == 'shoji' else None, **p); obs = furniture(on, R, p.get('seat')) if on else []; hs = p.get('hands') or {}
    if pr: l, r = hs['L'], hs['R']; obs += prop(pr, R, (l[1]+r[1])/2, (l[2]+r[2])/2)
    if pr == 'guitar': T = Matrix.Translation((-.03, 0, .80))@Matrix.Rotation(-.26, 4, 'Y')@Matrix.Translation((.03, 0, -.80)) # neck up
    else: T = Matrix.Identity(4)
    bpy.context.view_layer.update(); W = Matrix.Translation((x, y, z))@Matrix.Rotation(D2(yaw), 4, 'Z')
    for o in obs: o.matrix_world = W@(T if not on or o.location.z > .55 else Matrix.Identity(4))@o.matrix_world
if __name__ == '__main__': build(sys.argv[1])
