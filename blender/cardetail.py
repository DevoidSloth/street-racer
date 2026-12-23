"""Everything bolted to a body: wheels, tyres, brakes, lamp internals, wings, mirrors, plates, badges, cabin."""
import bpy, math
import numpy as np
from mathutils import Vector
from kernel import *
from carlib import *
Q = dict(prev=False)   # preview quality switch
pq = lambda a, b: b if Q['prev'] else a

def mesh_obj(name, V, T, N=None, m=None, angle=None, hi=False):
    me = bpy.data.meshes.new(name); V = np.asarray(V, float); T = np.asarray(T, int)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel())
    me.loops.add(len(T)*3); me.loops.foreach_set('vertex_index', T.ravel().astype(np.int32))
    me.polygons.add(len(T)); me.polygons.foreach_set('loop_start', np.arange(0, len(T)*3, 3, dtype=np.int32))
    me.update(calc_edges=True); me.validate(clean_customdata=False)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if N is not None and len(me.vertices) == len(N): me.normals_split_custom_set_from_vertices(np.asarray(N, float).tolist())
    elif angle: me.set_sharp_from_angle(angle=math.radians(angle))
    if m: me.materials.append(m)
    if hi: o['hi'] = 1
    return o
def getmesh(o):
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles()
    v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles)*3, np.int32); me.loop_triangles.foreach_get('vertices', t)
    bpy.data.objects.remove(o); return v.reshape(-1, 3), t.reshape(-1, 3).astype(int)
def decim(V, T, ratio):
    o = mesh_obj('t', V, T); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio; return getmesh(o)
def decimate_near(lo):
    def go(V, T, d):
        o = mesh_obj('dec', V, T); g = o.vertex_groups.new(name='k'); w = np.round(np.clip(1-(d-.012)/.035, 0, 1), 1); ratio = min(1, float((w[T].mean(1)**1.5).mean())*.9+lo)
        for lv in np.unique(w):
            if lv > 0: g.add(np.nonzero(w == lv)[0].tolist(), float(lv), 'REPLACE')
        md = o.modifiers.new('d', 'DECIMATE'); md.ratio = ratio; md.vertex_group = 'k'; md.invert_vertex_group = True; md.vertex_group_factor = 6; return getmesh(o)
    return go
def mirror(V, T, N=None):
    n = len(V); M = np.array([1, -1, 1.])
    return np.concatenate([V, V*M]), np.concatenate([T, T[:, ::-1]+n]), (None if N is None else np.concatenate([N, N*M]))
def sdf_part(name, f, lo, hi, h, m, mir=False, ratio=None, hi_=False):
    V, T = nets(f, lo, hi, h, 3, band=2.4)
    if len(T) == 0: return None
    if ratio and ratio < 1: V, T = decim(V, T, ratio); V = project(f, V, 2)
    N = normals(f, V, 1e-3)
    if mir: V, T, N = mirror(V, T, N)
    return mesh_obj(name, V, T, N, m, hi=hi_)
def lathe_vt(prof, n=64, axis='y', at=(0, 0, 0), sg=1, closed=False):
    P = np.array(prof, float); k = len(P); a = np.arange(n)/n*2*np.pi
    V = np.stack([np.outer(np.cos(a), P[:, 0]), np.broadcast_to(P[:, 1], (n, k)), np.outer(np.sin(a), P[:, 0])], -1).reshape(-1, 3)
    if axis == 'x': V = V[:, [1, 0, 2]]
    i, j = [q.ravel() for q in np.meshgrid(np.arange(n), np.arange(k if closed else k-1), indexing='ij')]
    a0, a1, b0, b1 = i*k+j, i*k+(j+1) % k, ((i+1) % n)*k+j, ((i+1) % n)*k+(j+1) % k
    return V+np.array(at), np.concatenate([np.stack([a0, b0, b1], 1), np.stack([a0, b1, a1], 1)])
def lathe(name, prof, m, n=64, axis='y', at=(0, 0, 0), angle=35, closed=False, hi=False): V, T = lathe_vt(prof, n, axis, at, closed=closed); return mesh_obj(name, V, T, None, m, angle, hi)
def box_vt(c, h, R=None):
    v = np.array([(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)*np.array(h)
    if R is not None: v = v@np.array(R).T
    t = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return v+np.array(c), np.array(t)
def merge(L):
    Vs, Ts, n = [], [], 0
    for v, t in L: Vs.append(v); Ts.append(np.asarray(t)+n); n += len(v)
    return np.concatenate(Vs), np.concatenate(Ts)
def tube_vt(P, r, n=10, cap=True):
    """swept round tube through points"""
    P = np.array(P, float); D = np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True)+1e-12; u = np.cross(D[0], [0.31, .2, .93]); V = []; a = np.arange(n)/n*2*np.pi
    for p, d in zip(P, D):
        u = u-d*(u@d); u /= np.linalg.norm(u)+1e-12; w = np.cross(d, u); V.append(p+r*(np.cos(a)[:, None]*u+np.sin(a)[:, None]*w))
    k = len(P); i, j = [q.ravel() for q in np.meshgrid(np.arange(k-1), np.arange(n), indexing='ij')]; a0, a1, b0, b1 = i*n+j, i*n+(j+1) % n, (i+1)*n+j, (i+1)*n+(j+1) % n
    T = [np.stack([a0, a1, b1], 1), np.stack([a0, b1, b0], 1)]; V = np.concatenate(V)
    if cap:
        for e, s in ((0, -1), (k-1, 1)): V = np.concatenate([V, [P[e]]]); q = np.arange(n); T.append(np.stack([e*n+q, e*n+(q+1) % n, np.full(n, len(V)-1)], 1)[:, ::s])
    return V, np.concatenate(T)
def text2(s, size, res=6, bold=0.0, space=1.0, shear=0.0):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = res; cu.fill_mode = 'FRONT'; cu.offset = bold*size; cu.space_character = space; cu.shear = shear; cu.dimensions = '2D'
    o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); V, T = getmesh(o); return V[:, :2], T

# ---------- wheels ----------
WH = dict(  # n spokes, w0 w1 half widths hub/rim, th half thickness, split(angle, start t), tw cross-lace, pocket, lip depth, bolts, lugs
    six=dict(n=6, w0=.021, w1=.030, th=.017, pocket=.007, foot=.012), ralph=dict(n=6, w0=.014, w1=.0105, th=.015, split=(.17, .0), foot=.008, lip=.018),
    mesh=dict(n=16, w0=.0075, w1=.0065, th=.011, tw=.62, foot=.003, lip=.045, bolts=32, hub=.075), mono=dict(n=20, w0=.0065, w1=.0055, th=.010, tw=.5, foot=.003, lip=.03, bolts=0, hub=.07),
    wata=dict(n=8, w0=.017, w1=.022, th=.018, foot=.014, lip=.030, crown=.006), ten=dict(n=10, w0=.0125, w1=.0125, th=.015, foot=.006, lip=.014), 
    five=dict(n=5, w0=.040, w1=.030, th=.021, crown=.004, lip=.012), star=dict(n=5, w0=.052, w1=.036, th=.022, crown=.008, lip=.02, pocket=.004), muscle=dict(n=5, w0=.030, w1=.050, th=.016, crown=.004, lip=.034, foot=.01),
    ygt=dict(n=5, w0=.024, w1=.011, th=.016, split=(.20, .28), foot=.005, lock=1), ytoro=dict(n=5, w0=.030, w1=.009, th=.017, split=(.26, .15), foot=.004, lock=1, pocket=.004), 
    turbo=dict(n=5, w0=.056, w1=.044, th=.020, crown=.010, lip=.022, lock=1), seven=dict(n=7, w0=.024, w1=.022, th=.016, crown=.005, lip=.010), daisy=dict(n=7, w0=.027, w1=.030, th=.014, crown=.007, lip=.012, hub=.055),
    fuchs=dict(n=5, w0=.030, w1=.062, th=.013, crown=-.007, lip=.055, foot=-.024, hub=.064), meister=dict(n=5, w0=.030, w1=.024, th=.018, lip=.060, bolts=30, crown=.004, foot=.012), five2=dict(n=5, w0=.016, w1=.012, th=.017, split=(.16, 0.), foot=.008, lip=.012),
    evo=dict(n=10, w0=.0125, w1=.0145, th=.018, foot=.008, lip=.008, crown=.003), cross=dict(n=12, w0=.0085, w1=.0075, th=.012, tw=.55, foot=.004, lip=.012, hub=.07), stile=dict(n=8, w0=.020, w1=.026, th=.013, lip=.022, crown=.004, foot=.012, hub=.05))
def rim_r(c, front=True): return (c.get('R', .326) if front else c.get('Rr', c.get('R', .326)))-c.get('side', .085)
def make_wheel(c, M, width, front=True):
    R = c.get('R', .326) if front else c.get('Rr', c.get('R', .326)); rr = rim_r(c, front); w = width; objs = []; hw = w/2+.004; y1 = w/2-.002
    s = dict(WH[c['wheel']]); s.update(c.get('wo', {})); lip = s.get('lip', .01)*(1.0 if front else s.get('rlip', 1.35)); dish = s.get('dish', .028 if front else .05)
    # tyre: circumferential ribs, slanted lateral grooves on the shoulders, rim protector and bead
    sH = R-rr; q_ = lambda u, d: (rr+sH*u, hw+d)
    sw = [(rr-.006, hw-.024), (rr+.003, hw-.009), (rr+.007, hw-.0005), (rr+.011, hw+.0035), (rr+.0145, hw+.0040), (rr+.0170, hw+.0015), (rr+.0185, hw+.0005), q_(.30, .0022), q_(.40, .0034), q_(.52, .0036), q_(.62, .0026), q_(.70, .0008), q_(.735, .0002), q_(.745, .0014), q_(.775, .0012), q_(.785, -.0008), (R-.0125, hw-.0040), (R-.0070, hw-.0075), (R-.0032, hw-.0125), (R-.0012, hw-.0190)]
    tread = [(R-.0006, hw-.024)]; gw = np.linspace(hw-.050, -hw+.050, 4)
    for g in gw: tread += [(R, g+.0048), (R-.0065, g+.0034), (R-.0065, g-.0034), (R, g-.0048)]
    tread += [(R-.0006, -hw+.024)]; prof = np.array(sw+tread+[(p[0], -p[1]) for p in sw[::-1]]); k = len(prof); nb = pq(38, 24); y = prof[:, 1]
    cols = [(0, 1), (.012, 1), (.013, 0), (.060, 0), (.061, 1)] if not Q['prev'] else [(0, 0)]; A = np.array([(b*2*math.pi/nb+t*2.05, d) for b in range(nb) for t, d in cols])
    sh = (np.abs(y) > gw[0]+.010) & (np.abs(y) < hw-.0195) & (prof[:, 0] > R-.021); mid = (np.abs(np.abs(y)-(gw[1]+gw[0])/2) < abs(gw[1]-gw[0])/2) & ~sh
    rad = prof[None, :, 0]-np.where(sh[None] & (A[:, 1:2] > .5), .0034, 0); ang = A[:, 0:1]+np.where(prof[None, :, 0] > R-.03, (np.abs(y)-hw)[None]*2.6, -.024*2.6)*(0 if Q['prev'] else 1)
    # light cut in the intermediate ribs, half pitch
    V = np.stack([np.cos(ang)*rad, np.broadcast_to(y, rad.shape), np.sin(ang)*rad], -1).reshape(-1, 3); n = len(A)
    i, j = [q.ravel() for q in np.meshgrid(np.arange(n), np.arange(k-1), indexing='ij')]; a0, a1, b0, b1 = i*k+j, i*k+j+1, ((i+1) % n)*k+j, ((i+1) % n)*k+j+1
    objs.append(mesh_obj('tyre', V, np.concatenate([np.stack([a0, b0, b1], 1), np.stack([a0, b1, a1], 1)]), None, M['tyre'], 32))
    rm = (rr+R)/2+.002
    def around(txt, size, a_c, rad, label, h=.0011):
        v, t = text2(txt, size, 4, .01); an = a_c+v[:, 0]/rad; r_ = rad+v[:, 1]; yy = hw+np.interp((r_-rr)/(R-rr), [.18, .30, .40, .52, .62, .70, .78], [.0005, .0022, .0034, .0036, .0026, .0008, -.0004])+h*1.5
        V = np.stack([np.cos(an)*r_, yy, np.sin(an)*r_], 1); nr = np.cross(V[t[:, 1]]-V[t[:, 0]], V[t[:, 2]]-V[t[:, 0]])[:, 1].sum()
        objs.append(mesh_obj('letter', V, t if nr > 0 else t[:, ::-1], None, M[label], 30, True))
    if not Q['prev']:
        lb = 'lettering' if c.get('wletters', True) else 'tyre'; sz = min(.032, (R-rr)*.36)
        for a_ in (math.pi/2, -math.pi/2): around(c.get('tyretxt', 'KUROGANE'), sz, a_, rm, lb if c.get('wletters', True) else 'sidetext')
        for a_ in (0, math.pi): around(f"R-RYU  {int(w*1000/5)*5}/{int((R-rr)/w*20)*5} R{round(rr*2/.0254)}", sz*.45, a_, rm, 'tyre')
    # barrel : flange, polished lip, step, inner drum
    y2 = y1-lip; lm = M['lip'] if (s.get('lip', .01) > .02) else M['rim']
    objs.append(lathe('lip', [(rr-.004, y1-.012), (rr+.004, y1-.003), (rr+.0045, y1), (rr+.001, y1+.001), (rr-.006, y1-.004), (rr-.0075, y1-.010), (rr-.012, y2), (rr-.030, y2-.004)], lm, pq(96, 48), angle=40))
    objs.append(lathe('barrel', [(rr-.030, y2-.004), (rr-.031, y2-.022), (rr-.022, y2-.034), (rr-.034, -w/2+.05), (rr-.034, -w/2+.03), (rr-.004, -w/2+.012), (rr+.004, -w/2+.004)], M['rim'], pq(72, 36), angle=40))
    n = s['n']; seg = 2*np.pi/n; yf = y2+.002 if lip > .02 else y1-.010; hubr = s.get('hub', .062); lock = s.get('lock'); fade0 = hubr*.7; rs = rr-(.014 if lip > .02 else .008); cr = s.get('crown', .002); pk = s.get('pocket', 0); th = s['th']
    ln = c.get('lugs', 5); pcd = .0535 if ln == 5 else .050
    def face_at(r): t = np.clip((r-.05)/(rr-.05), 0, 1.1); return yf-dish*(1-t**1.7)
    yh = float(face_at(np.array(hubr*.6)))+.004
    # spokes: a flat sheet cut to the exact outline, lifted to the face profile, edges rolled, sides extruded
    def outline(p):
        x, z = p[..., 0], p[..., 1]; r = np.hypot(x, z)+1e-9; a = np.arctan2(z, x); a0 = (a+seg/2) % seg-seg/2; t = np.clip((r-.05)/(rr-.05), 0, 1.1)
        if 'tw' in s: tw = (t-.30)*s['tw']*seg*1.5; us = [r*np.sin(a0+q*tw+j*seg) for q in (1, -1) for j in (-1, 0, 1)]
        elif 'split' in s: q = s['split']; tw = q[0]*np.clip((t-q[1])/(1-q[1]), 0, 1)**.8 if q[1] else np.full_like(t, q[0]*.9); us = [r*np.sin(a0-tw), r*np.sin(a0+tw)]
        else: us = [r*np.sin(a0-s.get('curve', 0)*(t-.35)**2*np.sign(t-.35))]
        hwid = s['w0']+(s['w1']-s['w0'])*np.clip(t, 0, 1)+s.get('foot', 0)*sstep(.78, 1.0, t); ds = [np.abs(u)-hwid for u in us]; near = np.min(np.stack(ds), 0); d = ds[0]
        fil = .012 if 'tw' in s else .022
        for q in ds[1:]: d = smin(d, q, fil*.6)
        return smin(smin(d, r-hubr, fil), rs-(.004 if lip > .02 else .013)-r, fil), r, a, t, near, hwid
    m_ = pq(.0062, .012); q_ = np.arange(-rr-m_, rr+m_, m_); gx, gz_ = np.meshgrid(q_, q_, indexing='ij'); gx = gx+(np.arange(len(q_)) % 2)*m_*.5; V2 = np.stack([gx.ravel(), gz_.ravel()], 1); n_ = len(q_); i, j = [q.ravel() for q in np.meshgrid(np.arange(n_-1), np.arange(n_-1), indexing='ij')]; e = (j % 2 == 0)
    k0, k1, k2, k3 = i*n_+j, (i+1)*n_+j, (i+1)*n_+j+1, i*n_+j+1; T2 = np.concatenate([np.where(e[:, None], np.stack([k0, k1, k3], 1), np.stack([k0, k1, k2], 1)), np.where(e[:, None], np.stack([k1, k2, k3], 1), np.stack([k0, k2, k3], 1))])
    dd = np.hypot(*V2.T); T2 = T2[(dd[T2].min(1) < rs+.002)]
    ring = lambda p: np.hypot(p[..., 0], p[..., 1])-rs; g0 = lambda p: np.maximum(outline(p)[0], ring(p)); sg = 2*np.pi/ln
    def lug(p): r = np.hypot(p[..., 0], p[..., 1]); a = np.arctan2(p[..., 1], p[..., 0]); a5 = (a+sg/2) % sg-sg/2; return np.hypot(r*np.cos(a5)-pcd, r*np.sin(a5))-.0112
    pw = .0055
    def pocketd(p): o, r, a, t, near, hw_ = outline(p); return np.maximum(near+hw_*.46, np.maximum(.24-t, t-.86)*(rr-.05))
    cuts = [lambda p: g0(p)+.0026]+([] if lock else [lug, lambda p: lug(p)-.0022])+([pocketd, lambda p: pocketd(p)+pw] if pk else [])
    fr_ = np.ones(len(V2), bool); snap(V2, fr_, g0, (0, -.0026), .0018)
    if not lock: snap(V2, fr_, lug, (0, .0022), .0015)
    if pk: snap(V2, fr_, pocketd, (0, -pw), .0015)
    V2, T2, _, ins = clip(V2, T2, np.zeros(len(T2), int), g0); T2 = T2[ins]
    for g in cuts: V2, T2, _, ins = clip(V2, T2, np.zeros(len(T2), int), g)
    if not lock: T2 = T2[lug(V2[T2].mean(1)) > 0]
    def hgt(p):
        o, r, a, t, near, hw_ = outline(p); y = face_at(r); y = np.where(r < hubr*1.15, np.maximum(y, yh-(yh-face_at(np.array(hubr*1.15)))*sstep(hubr*.8, hubr*1.15, r)), y); y = y-cr*np.clip(1+near/hw_, 0, 1)**2*sstep(hubr*.8, hubr*1.6, r)
        if pk: y = y-pk*np.clip(-pocketd(p)/pw, 0, 1)
        return y
    V2, T2, _ = compact(V2, T2); e_ = 8e-4; H_ = hgt(V2); N = np.stack([-(hgt(V2+[e_, 0])-hgt(V2-[e_, 0]))/(2*e_), np.ones(len(V2)), -(hgt(V2+[0, e_])-hgt(V2-[0, e_]))/(2*e_)], 1); N /= np.linalg.norm(N, axis=1, keepdims=True)
    o0 = outline(V2)[0]; H_ = H_-.0014*np.clip(1+np.maximum(o0, ring(V2))/.0026, 0, 1)
    P = np.stack([V2[:, 0], H_, V2[:, 1]], 1); T2 = T2[:, ::-1]; E = boundary(T2, None, False); nn = len(P); bk = P.copy(); rb = np.hypot(*V2.T); bk[:, 1] = np.minimum(H_-.006, face_at(rb)-2*th*(1-.25*np.clip(rb/rr, 0, 1))); bk[:, 1] = np.where(rb < hubr*.98, yh-.055, bk[:, 1])
    objs.append(mesh_obj('spokes', P, T2, bevel(P, T2, N, .9), M['spoke'])); a_, b_ = E[:, 0], E[:, 1]; objs.append(mesh_obj('sides', np.concatenate([P, bk]), np.concatenate([np.stack([a_, a_+nn, b_+nn], 1), np.stack([a_, b_+nn, b_], 1)]), None, M['spoke'], 40))
    objs.append(lathe('hubback', [(0, yh-.030), (hubr*.9, yh-.030)], M['gap'], 24)); objs.append(lathe('hubdrum', [(hubr*.94, yh-.02), (hubr*.94, -w/2+.06)], M['trim'], 32))
    bits = []
    if lock:
        objs.append(lathe('lockring', [(.033, yh-.012), (.031, yh+.012), (.026, yh+.016), (.018, yh+.016), (.016, yh+.004), (0, yh+.004)], M['caliper'], 24, angle=30)); bits += [lathe_vt([(.0045, yh+.0165), (0, yh+.0165)], 8, at=(.022*math.cos(a), .001, .022*math.sin(a))) for a in np.arange(6)*math.pi/3]
    else:
        objs.append(lathe('cap', [(.027, yh-.002), (.0268, yh+.004), (.0245, yh+.0065), (.021, yh+.0062), (.0205, yh+.0052), (0, yh+.0060)], M['lip'], 36, angle=30))
        v, t = text2(c['name'][0], .024, 2, .02); nr = np.stack([-v[:, 0], np.full(len(v), yh+.0072), v[:, 1]], 1); objs.append(mesh_obj('capmark', nr, t, None, M['trim'], 30, True))
        nut = [lathe_vt([(0, yh+.010), (.0060, yh+.010), (.0078, yh+.008), (.0082, yh-.018)], 6, at=(pcd*math.cos(i*2*math.pi/ln), 0, pcd*math.sin(i*2*math.pi/ln))) for i in range(ln)]; v, t = merge(nut); objs.append(mesh_obj('nut', v, t, None, M['lugnut'], 25))
    if s.get('bolts'):
        bits += [lathe_vt([(0, y2+.0035), (.0030, y2+.0035), (.0042, y2+.0015), (.0042, y2-.004)], 6, at=((rr-.021)*math.cos(a), 0, (rr-.021)*math.sin(a))) for a in np.arange(s['bolts'])/s['bolts']*2*math.pi]
    if bits: v, t = merge(bits); objs.append(mesh_obj('bolts', v, t, None, M['lip'] if not lock else M['trim'], 25, True))
    a = math.radians(200); r_ = rr-.024; v, t = tube_vt([(r_*math.cos(a), y2-.03, r_*math.sin(a)), (r_*math.cos(a)*.99, y2-.006, r_*math.sin(a)*.99), ((r_-.006)*math.cos(a), y2+.014, (r_-.006)*math.sin(a))], .0028, 8); objs.append(mesh_obj('valve', v, t, None, M['trim'], 40, True))
    # balance weights
    a = math.radians(75); L = [box_vt(((rr-.033)*math.cos(a+i*.045), y2-.055, (rr-.033)*math.sin(a+i*.045)), (.003, .008, .006), [[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]) for i in range(5)]; v, t = merge(L); objs.append(mesh_obj('weights', v, t, None, M['lip'], 20, True))
    return [o for o in objs if o]

def make_brake(c, M, width, front=True):
    rr = rim_r(c, front); rd = (rr-.034)*(.86 if front else .80); s_ = dict(WH[c['wheel']]); s_.update(c.get('wo', {})); lip = s_.get('lip', .01)*(1. if front else s_.get('rlip', 1.35)); objs = []
    y = width/2-max(.105, .002+lip+s_.get('dish', .028 if front else .05)+2*s_['th']+.046)
    for a, b in ((y+.013, y+.005), (y-.005, y-.013)): objs.append(lathe('disc', [(rd*.58, a), (rd-.0015, a), (rd, a-.0015), (rd, b+.0015), (rd-.0015, b), (rd*.58, b)], M['disc'], pq(96, 48), angle=30))
    L = [box_vt((rd*.82*math.cos(a), y, rd*.82*math.sin(a)), (rd*.17, .006, .0022), [[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]) for a in np.arange(40)/40*2*math.pi]; v, t = merge(L); objs.append(mesh_obj('vanes', v, t, None, M['disc'], 20, True))
    if not Q['prev']:   # drillings and slots
        L = []
        for i in range(12):
            for j in range(4):
                a = i*math.pi/6+j*.115; r = rd*(.66+.085*j)
                L.append(lathe_vt([(.0036, y+.0133), (.0026, y+.0131), (0, y+.0131)], 8, at=(r*math.cos(a), 0, r*math.sin(a))))
        v, t = merge(L); objs.append(mesh_obj('drill', v, t, None, M['gap'], 20, True)); L = []
        for i in range(12):
            a = i*math.pi/6+.42; P = np.array([(rd*(.62+.34*u), a-u*.20) for u in np.linspace(0, 1, 5)]); q = np.stack([P[:, 0]*np.cos(P[:, 1]), P[:, 0]*np.sin(P[:, 1])], 1); v2, t2 = strip2(q, .0026, .05); v = np.stack([v2[:, 0], np.full(len(v2), y+.0134), v2[:, 1]], 1); L.append((v, t2 if np.cross(v[t2[0, 1]]-v[t2[0, 0]], v[t2[0, 2]]-v[t2[0, 0]])[1] > 0 else t2[:, ::-1]))
        v, t = merge(L); objs.append(mesh_obj('slots', v, t, None, M['gap'], 20, True))
    objs.append(lathe('bell', [(0, y+.034), (.060, y+.034), (.066, y+.030), (rd*.52, y+.014), (rd*.585, y+.012)], M['trim'], 48, angle=30))
    L = [lathe_vt([(0, y+.019), (.0042, y+.019), (.005, y+.017), (.005, y+.008)], 6, at=(rd*.56*math.cos(a), 0, rd*.56*math.sin(a))) for a in np.arange(10)/10*2*math.pi]; v, t = merge(L); objs.append(mesh_obj('floaters', v, t, None, M['lugnut'], 25, True))
    span = .52 if front else .38; rc = rd-.024
    def f(p):
        x, yy, z = p[..., 0], p[..., 1]-y, p[..., 2]; r = np.hypot(x, z); a = np.arctan2(z, x)
        d = smax(np.abs(r-rc)-.034-.004*np.cos(a*3/span*1.5), np.abs(yy)-.040, .014); d = smax(d, (np.abs(a)-span)*r, .014)
        for k in ((-.5, 0, .5) if front else (-.32, .32)): d = smin(d, smax(np.hypot(r*np.cos(a-k*span*1.15)-rc+.006, r*np.sin(a-k*span*1.15))-.021, np.abs(yy-.018)-.027, .006), .006)      # piston bores
        d = np.maximum(d, -np.maximum(np.abs(a)-.16*span/.5, np.maximum(rc+.004-r, np.abs(yy)-.022)))   # bridge window
        return np.maximum(d, -np.maximum(np.abs(yy)-.0165, r-rd-.004))
    objs.append(sdf_part('caliper', f, (0, y-.06, -.2), (rd+.04, y+.06, .2), pq(.0038, .008), M['caliper'], ratio=pq(.35, .5)))
    v, t = text2('KUROGANE' if front else 'KRGN', .019, 2, .03); an = v[:, 0]*-1/rc; r_ = rc-.004+v[:, 1]; V = np.stack([np.cos(-an-0)*r_, np.full(len(v), y+.0465), np.sin(-an)*r_], 1); nr = np.cross(V[t[:, 1]]-V[t[:, 0]], V[t[:, 2]]-V[t[:, 0]])[:, 1].sum(); objs.append(mesh_obj('calmark', V, t if nr > 0 else t[:, ::-1], None, M['lettering'], 30, True))
    v, t = tube_vt([((rc)*math.cos(s_), y-.02, rc*math.sin(s_)) for s_ in np.linspace(span+.02, span+.5, 8)]+[(.05, y-.05, .16)], .0035, 8); objs.append(mesh_obj('line', v, t, None, M['trim'], 40, True))
    return [o for o in objs if o]

# ---------- lamp internals ----------
def lamp_guts(B, M, L):
    out = []; o = L['o']; fr = L['fr']; view = L['view']; sx = -fr
    if view not in ('front', 'rear'): return out
    items = o.get('in')
    if items is None:
        sz = L['hi']-L['lo']; r = min(.045, sz[2]*.40, sz[1]*.42); items = [('proj' if L['kind'] == 'head' else 'refl', (L['lo'][1]+L['hi'][1])/2, L['mean'][2], r)]
    def xat(y, z, r):
        a = np.arange(10)/10*2*np.pi; P = B.drape(view, np.concatenate([[y], y+r*np.cos(a)]), np.concatenate([[z], z+r*np.sin(a)])); return (P[:, 0].min() if sx > 0 else P[:, 0].max())
    for it in items:
        k = it[0]
        if k in ('proj', 'refl', 'sealed', 'ind'):
            _, y, z, r = it[:4]; x = xat(y, z, r)-sx*.006
            def lt(prof, lab, n=pq(40, 24), ang=40, hi=False):
                V, T = lathe_vt([(a, 0+b) for a, b in prof], n, 'x', (0, 0, 0)); V = V*np.array([sx, 1, 1])+np.array([x, y, z]); nr = 1
                T = T if sx > 0 else T[:, ::-1]; V, T, _ = mirror(V, T); out.append(mesh_obj(lab, V, T[:, ::-1], None, M[lab], ang, hi))
            if k == 'proj':
                lt([(r, -.012), (r*1.02, -.002), (r*.96, 0), (r*.90, -.004), (r*.84, -.020), (r*.80, -.022)], 'chrome'); lt([(r*.80, -.022), (r*.79, -.034)], 'trim')
                lt([(r*.80*math.sin(a), -.030+.022*math.cos(a)) for a in np.linspace(math.pi/2, 0, 9)], 'bulb')
            elif k in ('refl', 'sealed'):
                dp = min(.050, r*.8); lt([(r*1.0, 0), (r*.985, -.003)]+[(r*q, -.004-dp*(1-q*q)) for q in (.95, .8, .65, .5, .35, .2, .12)], 'chrome'); lt([(0, -.012), (r*.20, -.013), (r*.24, -.018), (r*.22, -dp*.9)], 'chrome', 20)
                lt([(r*q, -.0055-dp*(1-q*q)+.004) for q in (.52, .40, .25)], 'bulb', 24)
            else: lt([(r, 0)]+[(r*q, -.004-.02*(1-q*q)) for q in (.9, .6, .3, .1)], 'chrome', 24); lt([(r*.4*math.sin(a), -.018+.014*math.cos(a)) for a in np.linspace(math.pi/2, 0, 6)], 'amber', 16)
        elif k == 'led':
            V2, T2 = strip2(it[2:], it[1], .012); P = B.drape(view, V2[:, 0], V2[:, 1]); d = L.get('ledd', .014); P[:, 0] -= sx*d
            e = P[T2]; nr = np.cross(e[:, 1]-e[:, 0], e[:, 2]-e[:, 0])[:, 0].sum(); T2 = T2 if nr*sx > 0 else T2[:, ::-1]; Q2 = P.copy(); Q2[:, 0] -= sx*.012; E = boundary(T2, None, False); n = len(P)
            V, T, _ = mirror(P, T2); out.append(mesh_obj('drl', V, T, None, M['drl'], 40)); W = np.concatenate([P, Q2]); a, b = E[:, 0], E[:, 1]; V, T, _ = mirror(W, np.concatenate([np.stack([a, a+n, b+n], 1), np.stack([a, b+n, b], 1)])); out.append(mesh_obj('ledb', V, T, None, M['trim'], 40, True))
        elif k == 'bar':   # chrome or black divider standing in the lamp : ('bar', label, w, pts...)
            tmp = []; g = lambda p, d=.03: B.f(p)+.010; raise_(B, view, *strip2(it[3:], it[2], .02), -.03, 0, it[1], tmp, f=lambda p: B.f(p)+.012)
            for v, t, l, nn, h_ in tmp: v, t, nn = mirror(v, t, nn); out.append(mesh_obj(l, v, t, nn, M[l], 40, True))
    return out

# ---------- extras ----------
def make_extras(c, B, M, lamps):
    objs = []; h = pq(.006, .012)
    def add(o, hi=False):
        if o is None: return
        if hi: o['hi'] = 1
        objs.append(o)
    def flush(tmp, mir=True):
        for v, t, l, n, h_ in tmp:
            if mir: v, t, n = mirror(v, t, n)
            objs.append(mesh_obj(l, v, t, n, M[l], 40, h_))
    # ---- wing ----
    w = c.get('wing')
    if w: wing(c, B, M, w, add, h)
    # ---- aero slab : splitter / skirts / rear valance follow the plan outline
    kit = c.get('kit', {})
    if kit is not None:
        zz = B.zb+kit.get('dz', .012); ref = B.zb+.16; kf, ks, kr = kit.get('front', .045), kit.get('side', .018), kit.get('rear', .015); th = kit.get('th', .010)
        # plan outline cut from a flat sheet, so the blade edge is one clean curve
        m_ = pq(.026, .03); gx, gy = np.meshgrid(np.arange(B.xR-.12, B.xF+.16, m_), np.arange(0, 1.16, m_), indexing='ij'); nx, ny = gx.shape; V2 = np.stack([gx.ravel(), gy.ravel()], 1)
        i, j = [q.ravel() for q in np.meshgrid(np.arange(nx-1), np.arange(ny-1), indexing='ij')]; k0, k1, k2, k3 = i*ny+j, (i+1)*ny+j, (i+1)*ny+j+1, i*ny+j+1; T2 = np.concatenate([np.stack([k0, k1, k2], 1), np.stack([k0, k2, k3], 1)])
        def off(x): return np.interp(x, [B.ax[1]-.42, B.ax[1]-.36, B.ax[1]+.36, B.ax[1]+.42, B.ax[0]-.42, B.ax[0]-.36, B.ax[0]+.36, B.ax[0]+.42], [kr, kr, ks, ks, ks, ks, kf*.8, kf])
        bd = lambda p: B.body(np.stack([p[..., 0], p[..., 1], np.full(p.shape[:-1], ref)], -1), False)
        def ol(p):
            q = bd(p); d = np.maximum(q-off(p[..., 0]), -(q+.15))
            for a, R in zip(B.ax, (B.R, B.Rr)): d = np.maximum(d, R+.045-np.abs(p[..., 0]-a))
            return d
        fr_ = np.ones(len(V2), bool); snap(V2, fr_, ol, (0, -.003), .004); V2, T2, _, ins = clip(V2, T2, np.zeros(len(T2), int), ol); T2 = T2[ins]; V2, T2, _, _ = clip(V2, T2, np.zeros(len(T2), int), lambda p: ol(p)+.003); V2, T2, _ = compact(V2, T2)
        if len(T2):
            e = np.clip(1+ol(V2)/.003, 0, 1)*th*.35; n_ = len(V2); up_ = np.column_stack([V2, zz+th-e]); dn = np.column_stack([V2, zz-th+e]); E = boundary(T2, None, False); a_, b_ = E[:, 0], E[:, 1]
            V = np.concatenate([up_, dn]); T = np.concatenate([T2, T2[:, ::-1]+n_, np.stack([a_, a_+n_, b_+n_], 1), np.stack([a_, b_+n_, b_], 1)]); T = T if np.cross(up_[T2[0, 1]]-up_[T2[0, 0]], up_[T2[0, 2]]-up_[T2[0, 0]])[2] > 0 else T[:, ::-1]; V, T, _ = mirror(V, T); add(mesh_obj('aero', V, T, None, M[kit.get('mat', 'carbon')], 40))
        if kit.get('rods') and not Q['prev']:
            for yy in (.22, .52):
                xf = float(B.Xfront(np.array(yy), np.array(ref))); a = (xf+kf*.6, yy, zz+.008); b = (float(B.Xfront(np.array(yy), np.array(zz+.15)))-.004, yy, zz+.15); v, t = tube_vt([a, b], .0035, 8); v, t, _ = mirror(v, t); add(mesh_obj('rod', v, t, None, M['lugnut'], 40), True)
    for y in c.get('fins', (.16, .34)):
        def fin(p, y=y):
            x, yy, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]
            return smax(smax(np.abs(yy-y)-.0045, np.abs(x-(B.Xrear(y, .2)+.10))-.13, .004), np.maximum(z-.24-(B.xR+.1-x)*.2, B.zb-.015-z), .004)
        add(sdf_part('fin', fin, (B.xR-.1, y-.015, .06), (B.xR+.4, y+.015, .36), pq(.005, .008), M['carbon'], True, .2))
    # ---- bolt-on arches ----
    for i, ov in enumerate(c.get('over', [])):
        if not ov: continue
        amt, band = ov[:2]; mt = ov[2] if len(ov) > 2 else 'paint'; ax = B.ax[i]; R = (B.R, B.Rr)[i]; ra = R+c.get('arch', .038)-.004; zc = R+.011
        def base(p):
            B.lipk = 0.; r = B.body(p, False); B.lipk = 1.; return r
        tk = lambda d: .005+amt*(1-np.clip((d-ra)/band, 0, 1)**2.2); dd = lambda p: np.hypot(p[..., 0]-ax, p[..., 2]-zc)
        of = lambda p: (base(p)-tk(dd(p)))
        V, T = nets(of, (ax-ra-band-.05, .5, B.zb-.02), (ax+ra+band+.05, 1.25, zc+ra+band+.05), pq(.0145, .017), 3, 2.4); keep = lambda p: np.maximum(np.maximum(dd(p)-ra-band, ra-dd(p)), np.maximum(B.zb+.02-p[..., 2], .58-np.abs(p[..., 1])))
        fr_ = np.ones(len(V), bool); snap(V, fr_, dd, (ra, ra+.004), .004, of); snap(V, fr_, dd, (ra+band-.004, ra+band), .004, of)
        for g_ in (keep, lambda p: keep(p)+.004): V, T, _, ins = clip(V, T, np.zeros(len(T), int), g_, of); T = T[ins] if g_ is keep else T
        V, T, _ = compact(V, T); N = bevel(V, T, normals(of, V)); E = boundary(T, V, False); n_ = len(V); d_ = dd(V); bk = V.copy(); inn_ = d_ < ra+.002; bk[:, 1] -= np.where(inn_, amt+.03, .0); bk[~inn_] -= normals(base, V[~inn_])*.007; a_, b_ = E[:, 0], E[:, 1]
        W, Tw = np.concatenate([V, bk]), np.concatenate([np.stack([a_, a_+n_, b_+n_], 1), np.stack([a_, b_+n_, b_], 1)]); v, t, n = mirror(V, T, N); add(mesh_obj('over', v, t, n, M[mt])); v, t, _ = mirror(W, Tw); add(mesh_obj('overw', v, t, None, M[mt], 40))
        # rubber welt between arch and body
        aw = np.linspace(math.radians(4), math.radians(176), pq(60, 30)); r_ = ra+band+.001; P = B.drape('side', ax+r_*np.cos(aw), zc+r_*np.sin(aw), base); P = P[(np.abs(base(P)) < 3e-3) & (P[:, 1] > .5)]; v, t = tube_vt(P, .0036, 6); v, t, _ = mirror(v, t); add(mesh_obj('welt', v, t, None, M['trim'], 50), True)
        L = []
        for a in np.linspace(math.radians(8), math.radians(172), 11):
            r_ = ra+band-.016; q = np.array([[ax+r_*math.cos(a), 0, zc+r_*math.sin(a)]]); P = B.drape('side', q[:, 0], q[:, 2], lambda p: B.body(p, False)); N = normals(B.f, P, 4e-3)[0]; t_ = .005+amt*(1-(1-.016/band)**2.2); v, t = lathe_vt([(0, .0045), (.0042, .0045), (.0065, .002), (.008, 0)], 8); u = np.cross(N, [0, 0, 1.]); u /= np.linalg.norm(u)+1e-9; e = np.cross(u, N); L.append((P[0]+N*(t_-.001)+v[:, :1]*u+v[:, 1:2]*N+v[:, 2:]*e, t))
        v, t = merge(L); v, t, _ = mirror(v, t); add(mesh_obj('rivets', v, t[:, ::-1], None, M['lugnut'], 25), True)
    # ---- mirrors ----
    m = c.get('mir', {})
    if m is not None:
        mx = m.get('x', c['ws'][0]-.20); sx, sy, sz = m.get('s', (.05, .092, .058)); fen = m.get('fender'); mz0 = float(B.sh(mx)); my = m.get('y', float(B.margin(np.array([mx, 0, mz0]))*math.sqrt(1+c.get('tum', .38)**2))); mz = mz0+m.get('z', .078); oy = m.get('oy', .115); mm = M[m.get('mat', 'paint')]
        cx, cy, cz = mx, my+oy, mz+.012
        def shell(p):
            q = p.copy(); q[..., 0] += (q[..., 1]-my)*m.get('yaw', .35); e = q-np.array([cx, cy, cz]); taper = 1-.10*np.clip(-e[..., 1]/sy, -1, 1)
            e = e/np.stack([np.ones_like(taper), np.ones_like(taper), taper], -1); d = rbox(e, (0, 0, 0), (sx, sy, sz), min(sx, sz)*.82); return np.maximum(d, -sx*.92-e[..., 0]), e
        def mir_(p):
            d, e = shell(p); inner = np.maximum(d+.005, e[..., 0]+sx*.55); d = np.maximum(d, -inner)
            arm = caps(p, (mx+.05, my-(.0 if fen else .05), mz-.095), (mx-.01, my+(.0 if fen else .07)+(oy*.5 if fen else 0), mz-.020), .013 if not fen else .007); return smin(d, np.maximum(arm, -(d+.004)), .02)
        add(sdf_part('mirror', mir_, (mx-.16, my-.1, mz-.14), (mx+.14, my+.28, mz+.13), pq(.0045, .010), mm, True, .25))
        g = lambda p: np.maximum(shell(p)[0]+.006, np.abs(shell(p)[1][..., 0]+sx*.70)-.002)
        add(sdf_part('mirrorglass', g, (mx-.18, my-.05, mz-.10), (mx+.12, my+.26, mz+.12), pq(.0045, .008), M['mirror'], True, .06))
    # ---- door handles ----
    for hx in c.get('handles', [c['bpil'][0][0]+.17] if c.get('bpil') else [-.45]):
        hz = float(B.sh(hx))-c.get('hdz', .085); tmp = []; st = c.get('hstyle', 'flap')
        if st == 'flap':
            V2, T2 = strip2([(hx-.075, hz), (hx+.075, hz)], .036); raise_(B, 'side', V2, T2, -.002, .0008, 'gap', tmp); V2, T2 = strip2([(hx-.072, hz+.003), (hx+.055, hz+.003)], .024); raise_(B, 'side', V2, T2, -.002, .0062, c.get('hmat', 'paint'), tmp)
        else:
            V2, T2 = strip2([(hx-.085, hz), (hx+.085, hz)], .018); raise_(B, 'side', V2, T2, .010, .018, c.get('hmat', 'chrome'), tmp)
            for e in (-.075, .075): V2, T2 = disc2(hx+e, hz, .013, 12); raise_(B, 'side', V2, T2, -.002, .014, c.get('hmat', 'chrome'), tmp)
        V2, T2 = disc2(hx-.10, hz, .007, 12); raise_(B, 'side', V2, T2, -.001, .0015, 'lugnut', tmp); flush(tmp)
    # ---- free-form trim, badges ----
    tmp = []
    for d in c.get('det', []):
        k = d[0]
        if k == 'strip': _, view, lab, wd, h1 = d[:5]; raise_(B, view, *strip2(d[5:], wd), -.003, h1, lab, tmp)
        elif k == 'disc': _, view, lab, a, b, r, h1 = d[:7]; raise_(B, view, *disc2(a, b, r, 28), -.003, h1, lab, tmp)
        elif k == 'ring': _, view, lab, a, b, r, r0, h1 = d[:8]; raise_(B, view, *disc2(a, b, r, 40, r0), -.004, h1, lab, tmp)
        elif k == 'pin':
            _, a, b = d; raise_(B, 'top', *disc2(a, b, .021, 24, .009), -.001, .0022, 'lugnut', tmp); raise_(B, 'top', *disc2(a, b, .0055, 12), -.001, .012, 'lugnut', tmp); raise_(B, 'top', *strip2([(a+.012, b), (a-.012, b)], .0035), .004, .0075, 'lugnut', tmp)
    flush(tmp)
    if not Q['prev'] or True:
        for d in c.get('txt', []):   # view, text, a, b, size, label[, h, shear]
            view, s, a, b, size, lab = d[:6]; hh = d[6] if len(d) > 6 else .0030; V2, T2 = text2(s, size, 2, .012, 1.08, d[7] if len(d) > 7 else 0)
            sides = (1, -1) if view == 'side' else (1,)
            for sd in sides:
                aa = a+(-V2[:, 0]*sd if view == 'side' else -V2[:, 0] if view == 'rear' else V2[:, 0]); tmp = []; raise_(B, view, np.column_stack([aa, b+V2[:, 1]]), T2, -.001, hh, lab, tmp)
                for v, t, l, n, h_ in tmp:
                    if sd < 0: v = v*np.array([1, -1, 1]); t = t[:, ::-1]; n = None if n is None else n*np.array([1, -1, 1])
                    objs.append(mesh_obj('txt', v, t, n, M[l], 40, True))
    # emblem : ring with a rising bar, each marque gets its own rotation
    nb_ = len(objs)
    for e in c.get('emb', []):
        view, a, b, r = e[:4]; tmp = []; raise_(B, view, *disc2(a, b, r, 40, r*.80, r*.72), -.002, .0045, 'chrome', tmp); raise_(B, view, *disc2(a, b, r*.80, 40, 0, r*.80*.72), -.002, .0012, e[4] if len(e) > 4 else 'trim', tmp)
        raise_(B, view, *strip2([(a-r*.5, b-r*.36), (a, b+r*.42), (a+r*.5, b-r*.36)], r*.20, .01), -.002, .0055, 'chrome', tmp); flush(tmp, False)
    for o_ in objs[nb_:]: o_['badge'] = 1
    # ---- exhausts ----
    for q in c['ex']:
        x, y, z, r = q[:4]; o = q[4] if len(q) > 4 else {}
        for s in (1, -1) if not o.get('one') else (o['one'],):
            if y == 0 and s < 0: continue
            xo = (float(B.Xrear(np.array(y), np.array(z))) if not o.get('abs') else x)-o.get('out', .035); k = np.array([1, o.get('wide', 1.), 1.]); at = np.array([0, s*y, z])
            for prof, lab, n in (([(r-.004, xo+.26), (r-.0015, xo+.10), (r-.001, xo+.012), (r+.001, xo+.004), (r+.0005, xo), (r-.0025, xo-.001), (r-.005, xo+.003), (r-.006, xo+.012), (r-.007, xo+.10)], o.get('mat', 'exhaust'), pq(48, 24)), ([(r-.007, xo+.05), (r-.012, xo+.14), (r*.6, xo+.16), (0, xo+.20)], 'gap', 24)):
                V, T = lathe_vt(prof, n, 'x'); objs.append(mesh_obj(lab, V*k+at, T[:, ::-1], None, M[lab], 40))
            if o.get('can', r > .055): V, T = lathe_vt([(r-.01, xo+.22), (r*1.5, xo+.26), (r*1.6, xo+.28), (r*1.6, xo+.62), (r*1.4, xo+.66), (.02, xo+.68)], 32, 'x'); objs.append(mesh_obj('can', V+at, T[:, ::-1], None, M['exhaust'], 30))
    for l in lamps if 'hero' not in c else []:
        for o in lamp_guts(B, M, l): add(o)
    if 'hero' in c: import hero; objs += hero.extras(c, B, M, c['hero'], lamps)
    n0_ = len(objs); popups(c, B, M, objs)
    for o in objs[n0_:]: o['pop'] = 1
    plates(c, B, M, objs)
    if not c.get('has_cabin'): interior(c, B, M, objs, add)
    # ---- coilovers, hoses ----
    for ax, R, sd in ((B.ax[0], B.R, 1), (B.ax[1], B.Rr, 1)):
        t_ = np.linspace(0, 1, pq(90, 30)); P = np.stack([ax-.02+.047*np.cos(t_*2*np.pi*6), np.full(len(t_), .50)+.047*np.sin(t_*2*np.pi*6)-.06*t_, R+.02+.24*t_], 1); v, t = tube_vt(P, .0065, 8); v, t, _ = mirror(v, t); add(mesh_obj('spring', v, t, None, M['spring'], 50), True)
        v, t = tube_vt([(ax-.02, .515, R-.04), (ax-.02, .44, R+.30)], .024, 14); v, t, _ = mirror(v, t); add(mesh_obj('damper', v, t, None, M['lugnut'], 40), True)
        v, t = tube_vt([(ax+.0, .60, R-.09), (ax+.02, .24, R-.10)], .018, 8); v2, t2 = tube_vt([(ax+.0, .60, R-.09), (ax-.24, .26, R-.10)], .016, 8); v, t = merge([(v, t), (v2, t2)]); v, t, _ = mirror(v, t); add(mesh_obj('arm', v, t, None, M['trim'], 40), True)
    if c.get('hook', True):
        hk = c.get('hook', True); hy, hz_ = hk if isinstance(hk, tuple) else (.36, B.zb+.10); xf = float(B.drape('front', [hy], [hz_])[0, 0]); a = np.linspace(0, 2*np.pi, 24); v, t = tube_vt([(xf+.035+.026*math.cos(u), hy, hz_+.026*math.sin(u)) for u in a], .0055, 8, False); v2, t2 = tube_vt([(xf-.05, hy, hz_), (xf+.010, hy, hz_)], .008, 8); v, t = merge([(v, t), (v2, t2)]); add(mesh_obj('hook', v, t, None, M['caliper'], 50), True)
    return [o for o in objs if o]

def foil_z(ch, xx, th=.12, cam=.04):
    t = np.clip((ch/2-xx)/ch, 0, 1); th_ = 5*th*ch*(.2969*np.sqrt(t+1e-6)-.126*t-.3516*t**2+.2843*t**3-.1036*t**4)+.0018; return th_, -cam*ch*4*t*(1-t)
def wing(c, B, M, w, add, h):
    k = w['t']; x0, z0, hw, ch = w['x'], w['z'], w['w'], w['ch']; base = w['base']; mt = M[w.get('mat', 'carbon' if k in ('gt', 'swan') else 'paint')]
    if k in ('lip', 'duck'):
        rise = z0-base
        def lip(p):
            x, y, z = p[..., 0], np.abs(p[..., 1]), p[..., 2]; xr = B.Xrear(y, base-.02)-.006; t = np.clip((xr+ch-x)/ch, 0, 1); zs = B.Ztop(x, y)
            up = rise*t**w.get('pw', 1.8)*(1-.5*sstep(hw*.6, hw, y)); dt = z-(zs+up+.003); d = smax(dt, -(z-(zs-.02)), .004); d = smax(d, np.maximum(xr+(z-base)*w.get('rake', .25)-x, x-xr-ch), .008); return smax(d*.85, y-hw, .02)
        add(sdf_part('lip', lip, (B.xR-.05, -.012, base-.12), (B.xR+ch+c['cr']+.12, hw+.03, z0+.05), h*.8, mt, True, .35)); return
    an = w.get('ang', .16); sw = w.get('sweep', .05); curl = w.get('curl', 0)
    def foil(p):
        x, y, z = p[..., 0]-x0, np.abs(p[..., 1]), p[..., 2]-z0; s = sw*(y/hw)**2; u = x-s; zz0 = z+curl*sstep(w.get('c0', .72)*hw, hw, y)-w.get('arch', 0)*(1-(y/hw)**2); chy = ch*(1+w.get('grow', 0)*sstep(w.get('c0', .72)*hw, hw, y))
        xx = u*np.cos(an)-zz0*np.sin(an); zz = zz0*np.cos(an)+u*np.sin(an); th, cam = foil_z(chy, xx, w.get('th', .12)); d = np.maximum(np.abs(zz-cam)-th, np.abs(xx)-chy/2); return smax(d*.7, y-hw, .008)
    add(sdf_part('wing', foil, (x0-ch, -.012, z0-.20-curl), (x0+ch, hw+.03, z0+.10+w.get('arch', 0)), h*pq(.75, .8), mt, True, .09))
    if w.get('flap'):   # second element
        fl = dict(w, t='x', x=x0-ch*.62, z=z0+ch*.20, ch=ch*.34, ang=.55, base=base, flap=0, post=[], end=None); wing(c, B, M, fl, add, h*.8)
    ps = w.get('post', [.36] if k in ('gt', 'swan') else [hw-.06]); pt = w.get('pt', .0045 if k in ('gt', 'swan') else .022); pl = w.get('pl', .05 if k in ('gt', 'swan') else .09)
    pm = M[w.get('pmat', 'trim' if k in ('gt', 'swan') else w.get('mat', 'paint'))]
    for yp in ps:
        def st(p):
            x, y, z = p[..., 0]-x0, np.abs(p[..., 1]), p[..., 2]; q = np.clip((z0-z)/(z0-base), -.6, 1.3); xc = w.get('px', .02)+w.get('lean', .06)*q+(.10*np.sin(np.clip(q+.25, 0, 1)*3.14) if k == 'swan' else 0); top = z-(z0+(.035 if k == 'swan' else -.006))
            yc = yp+w.get('splay', 0)*q; return smax(smax(np.abs(y-yc)-pt-w.get('pflare', 0)*q, np.abs(x-xc)-pl*.8-w.get('pgrow', .03)*q, min(pt, .012)), np.maximum(top, base-.06-z), .012 if k != 'swan' else .02)
        add(sdf_part('stand', st, (x0-.30, yp-.08-abs(w.get('splay', 0)), base-.08), (x0+.36, yp+.08+abs(w.get('splay', 0)), z0+.06), pq(.0045, .008), pm, True, .3))
    e = w.get('end', (.075, .035) if k in ('gt', 'swan') else None)
    if e:
        def ep(p):
            x, y, z = p[..., 0]-x0-sw-.0, np.abs(p[..., 1]), p[..., 2]-z0; q = np.stack([x, y-hw-.003, z+e[0]*.28], -1); d = rbox(q, (0, 0, 0), (ch/2+e[1], .0045, e[0]), .004); return np.maximum(d, (x*.35-z-e[0]*1.0)*.94)
        add(sdf_part('endplate', ep, (x0-ch, hw-.012, z0-.20), (x0+ch, hw+.018, z0+.14), pq(.004, .008), mt, True, .3))

def popups(c, B, M, objs):
    q = c.get('popup')
    if not q: return
    # raised lids with lamps : y centre, half width, height, back x, front x, kind
    y, wy, hh, x0, x1, kind = q; P = B.drape('top', [x1, x0], [y, y]); zf, zb = P[0, 2], P[1, 2]; L = x1-x0; objs_ = []
    def ring(w, z0, z1, r, n=7):   # rounded rectangle, bottom corners sharp-ish, counter-clockwise seen from the front
        r0 = min(r*.35, .004); P = []
        for cy, cz, rr, a0 in ((w, z0, r0, -90), (w, z1, r, 0), (-w, z1, r, 90), (-w, z0, r0, 180)):
            sy, sz = np.sign(cy), (1 if cz == z1 else -1); a_ = np.radians(np.linspace(a0, a0+90, n)); P.append(np.stack([cy-sy*rr+rr*np.cos(a_), cz-sz*rr+rr*np.sin(a_)], 1))
        return np.concatenate(P)
    R_ = []; lo_ = zf-.10
    for t in np.linspace(0, 1, 12):
        top = zb+.001+(zf+hh-zb-.001)*t+.012*math.sin(t*math.pi); o_ = ring(wy, lo_, top, .014); R_.append(np.column_stack([x0+(L-.016)*t-(o_[:, 1]-zf)*.12*t, o_+[y, 0]]))
    zt = zf+hh; zm, hz_ = zf+hh*.5-.004, hh*.5-.014
    for ins, dx in ((.0012, .0045), (.0042, .0075), (.0085, .0080)): o_ = ring(wy-ins, lo_+ins, zt-ins, .014-ins*.6); R_.append(np.column_stack([x0+L-.016+dx-(o_[:, 1]-zf)*.12, o_+[y, 0]]))
    for g_, dx in ((0., .0080), (.0016, .0062), (.0020, -.0800)): o_ = ring(wy-.012-g_, zm-hz_+g_, zm+hz_-g_, .008); R_.append(np.column_stack([x0+L-.016+dx-(o_[:, 1]-zf)*.12, o_+[y, 0]]))
    n_ = len(R_[0]); q_ = np.arange(n_); T_ = np.concatenate([np.concatenate([np.stack([i*n_+q_, i*n_+(q_+1) % n_, (i+1)*n_+(q_+1) % n_], 1), np.stack([i*n_+q_, (i+1)*n_+(q_+1) % n_, (i+1)*n_+q_], 1)]) for i in range(len(R_)-1)]); V_ = np.concatenate(R_)
    m_ = T_[n_*2*5+n_+n_//2]; f_n = np.cross(V_[m_[1]]-V_[m_[0]], V_[m_[2]]-V_[m_[0]]); T_ = T_ if np.dot(f_n, V_[m_].mean(0)-[V_[m_].mean(0)[0], y, lo_+.03]) > 0 else T_[:, ::-1]
    v, t, _ = mirror(V_, T_); objs.append(mesh_obj('popup', v, t, None, M['paint'], 38))
    xf = x1-.020; zc = zf+hh*.5-.004; hz = hh*.5-.014; v, t = box_vt((x1-.092, y, zc), (.003, wy-.012, hz)); v, t, _ = mirror(v, t); objs.append(mesh_obj('pbk', v, t, None, M['housing'], 30))
    v = np.array([(xf-(z-zc)*.12, yy, z) for yy in (y-wy+.012, y+wy-.012) for z in (zc-hz, zc+hz)]); t = np.array([(0, 2, 3), (0, 3, 1)]); v, t, _ = mirror(v, t); objs.append(mesh_obj('plens', v, t, None, M['lens'], 30))
    f2 = lambda p: np.maximum(p[..., 0]-xf+.004, -9.)
    class F: pass
    fb = F(); fb.drape = lambda view, a, b, f=None: np.stack([np.full(np.size(a), xf-.004), np.ravel(a), np.ravel(b)], 1)
    n = 2 if kind == 'twin' else 1
    for i in range(n):
        yy = y+(wy*.48*(2*i-1) if n == 2 else 0); r = min(hz*.96, wy/n*.82); objs.extend(lamp_guts(fb, M, dict(kind='head', o={'in': [('refl' if kind != 'proj' else 'proj', yy, zc, r)]}, fr=-1., view='front')))

def plates(c, B, M, objs):
    for q in c.get('plate', []):
        view, y, z = q[:3]; w, h_ = (.165, .0825) if len(q) < 4 else q[3]; s = 1 if view == 'front' else -1
        P = B.drape(view, np.array([y-w, y, y+w]*2), np.array([z-h_*.8]*3+[z+h_*.8]*3)); lo, up = (P[:3, 0].max(), P[3:, 0].max()) if s > 0 else (P[:3, 0].min(), P[3:, 0].min()); k = float(np.clip((up-lo)/(1.6*h_), -.45, .45)) if s > 0 else float(np.clip((up-lo)/(1.6*h_), -.10, .10)); x = (lo+up)/2+s*.006; x = max(x, lo+.004, up+.004) if s > 0 else min(x, lo-.004, up-.004); x -= s*c.get('platein', {}).get(view, 0)
        if s > 0:   # front plates stand upright on a small bracket, square to the car, however far the nose leans back
            zz_ = np.linspace(-h_-.012, h_+.008, 9); yy_ = np.linspace(-w-.008, w+.008, 7); G_ = np.array([(a, b) for a in yy_ for b in zz_]); X_ = B.drape(view, y+G_[:, 0], z+G_[:, 1])[:, 0]; X_ = X_[np.isfinite(X_)]; G_ = G_[:len(X_)]; k = float(np.clip(k, -.07, .07)); x = float((X_-k*G_[:, 1]).max())+.012
            xb = float(np.nanmin(B.drape(view, np.array([y, y-.06, y+.06]), np.array([z+h_*.6]*3))[:, 0]))
            for yy in (-w*.62, w*.62): v, t = box_vt(((x+xb)/2-.004, y+yy, z+h_*.45), (max(.004, (x-xb)/2+.004), .013, h_*.30)); objs.append(mesh_obj('pbr', v, t, None, M['trim'], 30))
        def pt(yy, zz, d): return (x+s*d+k*zz*1.0, y+yy, z+zz)
        def quad(y0, y1, z0, z1, d, lab, name):
            v = np.array([pt(y0, z0, d), pt(y1, z0, d), pt(y1, z1, d), pt(y0, z1, d)]); t = np.array([(0, 1, 2), (0, 2, 3)]); objs.append(mesh_obj(name, v, t if s > 0 else t[:, ::-1], None, M[lab], 30))
        quad(-w, w, -h_, h_, .0045, 'plate', 'plate')
        fr = [box_vt((0, yy, zz), (.006, a, b)) for yy, zz, a, b in ((0, h_+.004, w+.009, .005), (0, -h_-.007, w+.009, .008), (w+.004, 0, .005, h_+.004), (-w-.004, 0, .005, h_+.004))]+[box_vt((-s*.006, 0, 0), (.004, w+.006, h_+.006))]; v, t = merge(fr); v = np.array([pt(b, d, s*0+a*s) for a, b, d in v]); objs.append(mesh_obj('pframe', v, t if s > 0 else t, None, M['trim'], 30))
        for yy in (-w*.62, w*.62):
            v, t = lathe_vt([(0, .009), (.005, .009), (.007, .006), (.007, .003)], 10); objs.append(mesh_obj('pb', np.array([pt(a+yy, b_, d) for a, d, b_ in v]), t if s < 0 else t[:, ::-1], None, M['lugnut'], 30, True))
        if view == 'rear':  # plate lamps
            for yy in (-.09, .09): v, t = box_vt(pt(yy, h_+.022, -.002), (.011, .030, .006)); objs.append(mesh_obj('pl', v, t, None, M['trim'], 30, True)); v, t = box_vt(pt(yy, h_+.0150, .000), (.007, .020, .0018)); objs.append(mesh_obj('pl', v, t, None, M['rev'], 30, True))
        c.setdefault('_txt', []).append((np.array([pt(0, 0, .0052)]), np.array(pt(0, 1, 0))-np.array(pt(0, 0, 0)), s, w, h_))

def interior(c, B, M, objs, add):
    zf = B.zb+.07; it = c.get('cab_in', {}); sx = it.get('seat', c['ws'][1]-.42); openc = c.get('open'); zr = float(B.roof(sx)) if not openc else 9; yw = float(B.cab(sx))-.09; sy = it.get('sy', min(.37, yw*.52)); H = min(.80, zr-.10-zf); inn = M['interior']
    seats = it.get('seats', (1, -1))
    def seat(p):
        X, Y, Z = p[..., 0]-sx, np.abs(p[..., 1])-sy, p[..., 2]-zf; k = H/.80
        base = rbox(np.stack([X, Y, Z-X*.12], -1), (.10, 0, .13), (.25, .205, .06), .05); base = smin(base, rbox(np.stack([X, np.abs(Y)-.19, Z-X*.12], -1), (.10, 0, .17), (.22, .035, .07), .032), .02); base = np.maximum(base, -ellip(np.stack([X, Y, Z], -1), (.12, 0, .25), (.26, .14, .07)))
        lean = (Z-.2)*.34; q = np.stack([X+lean+.17, Y, Z], -1); wd = .20-.075*sstep(.50, .64, Z/k)+.02*np.exp(-((Z/k-.44)/.10)**2); back = smax(smax(np.abs(q[..., 0])-.045, np.abs(Y)-wd, .05), np.abs(Z-.46*k)-.36*k, .05)
        wings = smax(smax(np.abs(q[..., 0]-.06)-.075, np.abs(np.abs(Y)-.205)-.022, .03), np.abs(Z-.40*k)-.15*k, .06); d = smin(smin(base, back, .03), wings, .03)
        for hz in (.62*k,): d = np.maximum(d, -np.maximum(rbox(np.stack([q[..., 0], np.abs(Y)-.052, Z], -1), (0, 0, hz), (.2, .028, .016), .014), -1))
        return d
    add(sdf_part('seat', seat, (sx-.62, max(0, sy-.30), zf+.02), (sx+.42, sy+.27, zf+H+.03), pq(.0095, .016), M['seat'], True, .16))
    if not Q['prev']:   # four point harness
        L = []
        for s in (-1, 1):
            for dy in (-.075, .075):
                P = [(sx-.20-(z-.2)*.34+.062+.004*(z < .5), dy*(1 if z > .3 else 1.4), zf+z) for z in np.linspace(.64*H/.8, .22, 9)]+[(sx-.02, dy*.4, zf+.20)]
                P = np.array(P)+[0, s*sy, 0]; w = np.array([0, .023, 0]); V = np.concatenate([P-w, P+w]); n = len(P); i = np.arange(n-1); T = np.concatenate([np.stack([i, i+1, i+n], 1), np.stack([i+1, i+1+n, i+n], 1)]); L.append((V, T)); L.append((V-[.002, 0, 0], T[:, ::-1]))
        v, t = merge(L); add(mesh_obj('belt', v, t, None, M['belt'], 40), True)
    xd = c['ws'][0]-.12+it.get('dx', 0); zd = float(B.sh(xd))-.03+it.get('dz', 0); ds = it.get('drv', -1)*sy   # right-hand drive: driver at -y
    def dash(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]; d = rbox(p, (xd-.24, 0, zd-.11), (.25, .74, .12), .055); d = np.maximum(d, -rbox(p, (xd-.47, -ds, zd-.10), (.05, .24, .035), .02)); bin_ = rbox(np.stack([x+(z-zd)*.25, y, z], -1), (xd-.40, ds, zd+.012), (.12, .175, .055), .045); bin_ = np.maximum(bin_, -rbox(p, (xd-.53, ds, zd+.010), (.055, .155, .042), .035)); d = smin(d, bin_, .02)
        con = smax(rbox(np.stack([x, y, z-(x-xd)*.28], -1), (xd-.56, 0, zd-.30), (.34, .085, .16), .03), zf-z, .01); d = smin(d, con, .03)
        for k in (-1, 0, 1): d = np.maximum(d, -rbox(p, (xd-.49, k*.0-(0 if k == 0 else 0)+(.62*k if k else 0), zd-.03), (.03, .055 if k else .12, .025), .012))
        return smax(d, np.abs(y)-(B.cab(x)-.035), .02)
    add(sdf_part('dash', dash, (xd-.95, -.80, zf-.02), (xd+.04, .80, zd+.08), pq(.011, .018), inn, False, .2))
    # dials
    L, Lr = [], []; xg = xd-.478
    for dy, r in ((-.055, .040), (.045, .046), (.115, .022), (-.120, .022)):
        for prof, tgt in (([(0, 0), (r, 0)], L), ([(r*.92, .001), (r*1.0, .006), (r*1.12, .003), (r*1.12, -.004)], Lr)): v, t = lathe_vt(prof, 24, 'x'); tgt.append((v*np.array([-1, 1, 1])+[xg, ds+dy, zd+.008], t))
    v, t = merge(L); add(mesh_obj('gauge', v, t, None, M['gauge'], 30)); v, t = merge(Lr); add(mesh_obj('bezel', v, t, None, M['lugnut'], 30), True)
    v, t = box_vt((xd-.505, 0, zd-.055), (.004, .085, .045)); add(mesh_obj('screen', v, t, None, M['gauge'], 30))
    # wheel
    sc = np.array([xd-.60, ds, zd-.045]); ax = np.array([-.93, 0, .36]); u = np.array([0, 1., 0]); w_ = np.cross(ax, u); a = np.linspace(0, 2*np.pi, pq(49, 25)); r = .168
    v, t = tube_vt([sc+r*(np.cos(q)*u+np.sin(q)*w_*(1 if np.sin(q)*w_[2] > -.75 else .93)) for q in a], .0145, 10, False); add(mesh_obj('swheel', v, t, None, M['suede'], 60))
    L = [tube_vt([sc-ax*.02, sc+r*.96*(math.cos(q)*u+math.sin(q)*w_)], .010, 6) for q in (0, math.pi, -math.pi/2 if w_[2] > 0 else math.pi/2)]+[tube_vt([sc-ax*.05, sc+ax*.012], .042, 20), tube_vt([sc-ax*.35, sc-ax*.02], .022, 10)]; v, t = merge(L); add(mesh_obj('swhub', v, t, None, M['trim'], 40))
    # shifter, handbrake
    gx = sx+.24; gz = zf+.24; L = [tube_vt([(gx, ds*-.0, gz-.10), (gx-.015, 0, gz+.09)], .006, 8)]; v, t = merge(L); add(mesh_obj('stick', v, t, None, M['lugnut'], 40), True); v, t = lathe_vt([(.022*math.sin(q), .022*math.cos(q)) for q in np.linspace(0, math.pi, 9)], 16); add(mesh_obj('knob', v[:, [0, 2, 1]]+[gx-.017, 0, gz+.105], t[:, ::-1], None, M['chrome'], 60), True)
    v, t = tube_vt([(gx-.24, .055, gz-.05), (gx-.10, .055, gz+.05), (gx-.02, .055, gz+.075)], .012, 8); add(mesh_obj('hbrake', v, t, None, M['suede'], 40), True)
    # floor tub, door cards, bulkhead, shelf (cage bodies bring their own sealed shell)
    xb = it.get('back', max(c['rw'][0]-.35, B.xR+.5)); L = [box_vt(((xb+xd)/2, 0, zf-.01), ((xd-xb)/2, min(.70, yw+.05), .012)), box_vt((xb, 0, zf+.25), (.012, min(.66, yw), .28))]
    v, t = merge(L); add(mesh_obj('floor', v, t, None, M['interior'], 30)); xs = np.linspace(xb, xd, 14); zs = np.linspace(zf, 1, 6); V = np.array([(x, float(B.cab(x))-.045+(.02 if j in (2, 3) else 0)-.03*(j == 0), zf+(float(B.sh(x))+.03-zf)*j/5) for x in xs for j in range(6)]); i, j = [q.ravel() for q in np.meshgrid(np.arange(13), np.arange(5), indexing='ij')]; T = np.concatenate([np.stack([i*6+j, i*6+6+j, i*6+7+j], 1), np.stack([i*6+j, i*6+7+j, i*6+1+j], 1)]); V, T, _ = mirror(V, T); add(mesh_obj('cards', np.concatenate([V, V]), np.concatenate([T, T[:, ::-1]+len(V)]), None, M['interior'], 30))
    # cage
    if it.get('cage', 1) and not openc:
        zt = zr-.10; xh = sx-.36; zt = min(zt, float(B.roof(xh))-.085); mar = lambda x, z: float(B.margin(np.array([x, 0, z])))*math.sqrt(1+c.get('tum', .38)**2)-.065; yb, yt = mar(xh, .85), mar(xh, zt)-.03
        L = [tube_vt([(xh, yb, zf), (xh, yb, .85), (xh, yt+.02, zt-.06), (xh, yt-.05, zt), (xh, -yt+.05, zt), (xh, -yt-.02, zt-.06), (xh, -yb, .85), (xh, -yb, zf)], .019, 12)]
        xr_ = max(xh-.75, B.xR+.45); zt2 = min(float(B.sh(xr_))-.05, .8); L += [tube_vt([(xh, s*(yt-.05), zt-.01), (xr_, s*(yb-.14), zt2)], .017, 10) for s in (1, -1)]+[tube_vt([(xh, yb-.02, .45), (xh, -yt+.06, zt-.02)], .017, 10), tube_vt([(xh, yb, .72), (xh, -yb, .72)], .016, 10)]
        v, t = merge(L); add(mesh_obj('cage', v, t, None, M['cage'], 50))
    # mirror inside
    if not openc or True: xm = c['ws'][1]+.10; zm = (float(B.roof(xm)) if not openc else float(B.sh(xm))+.30)-.075; v, t = box_vt((xm, 0, zm), (.010, .105, .026)); add(mesh_obj('rvm', v, t, None, M['trim'], 30), True); v, t = box_vt((xm-.0105, 0, zm), (.001, .098, .021)); add(mesh_obj('rvmg', v, t, None, M['mirror'], 30), True)
    # wipers
    if c.get('wipers', True) and 'hero' not in c:
        for y0, ln in ((c.get('wy', (.06, -.50))[0], .54), (c.get('wy', (.06, -.50))[1], .50)):
            pts = []
            for t in np.linspace(0, 1, 10): y = y0+ln*t; xq = c['ws'][0]-.035-.035*t; z = float(B.roof(xq))-c.get('crown', .09)*y*y; pts.append((xq-c.get('kw', .28)*y*y, y, z+.014))
            v, t = tube_vt(pts, .0045, 6); a = [(pts[0][0]+.05, pts[0][1]+.02, pts[0][2]-.035), (pts[1][0]+.03, pts[1][1], pts[1][2]+.012), (pts[5][0]+.006, pts[5][1], pts[5][2]+.012)]; v2, t2 = tube_vt(a, .0065, 6); v, t = merge([(v, t), (v2, t2)]); add(mesh_obj('wiper', v, t, None, M['trim'], 50), True)
