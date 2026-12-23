"""High fidelity bolt-on parts for cage bodies: lamp assemblies, mirrors, handles, wings, lips, exhaust.  Driven by HERO dicts in cage_*.py."""
import bpy, math, numpy as np
import surf
from cardetail import mesh_obj, lathe_vt, tube_vt, merge, mirror, sdf_part, text2, box_vt, pq, Q
from carlib import raise_, disc2, strip2, bevel
from kernel import *

def frame(n, up=(0, 0, 1)):
    n = np.array(n, float); n /= np.linalg.norm(n); u = np.cross(up, n); u /= np.linalg.norm(u); return np.stack([u, n, np.cross(n, u)*1.])   # rows: side, outward, up
def turned(prof, n, at, F, lab, M, sgn=(1, -1), ang=35, hi=False, flute=0, fk=0):
    """lathe around the outward axis: prof (radius, height).  flute: number of facets that ripple the normals"""
    V, T = lathe_vt(prof, n); 
    if flute: a = np.arctan2(V[:, 2], V[:, 0]); r = np.hypot(V[:, 0], V[:, 2]); V[:, 1] += fk*np.abs(np.sin(a*flute/2))*np.clip(r/r.max()*1.6-.3, 0, 1)
    P = V@F+at; o = []
    for s in sgn: W = P*[1, s, 1]; o.append((W, T if s > 0 else T[:, ::-1]))
    e = P[T]; c = np.cross(e[:, 1]-e[:, 0], e[:, 2]-e[:, 0]); k = (c*F[1]).sum()
    if k < 0: o = [(v, t[:, ::-1]) for v, t in o]
    v, t = merge(o); return mesh_obj(lab, v, t, None, M[lab], ang, hi)
def arc(r, h, n=8, r0=0.): return [(r*math.sin(a), h*math.cos(a)) if r0 == 0 else (max(r0, r*math.sin(a)), h*math.cos(a)) for a in np.linspace(math.pi/2, 0, n)]

def taillamp(B, M, y, z, r, kind, tilt=None):
    """round lamp: clear outer lens over a stepped reflector ring, raised centre lens"""
    a = np.arange(16)/16*2*math.pi; P = B.drape('rear', y+r*np.cos(a), z+r*np.sin(a)); c = P.mean(0); n = np.linalg.svd(P-c)[2][2]; n = n if n[0] < 0 else -n; n = n*[1, .85, .85]; n /= np.linalg.norm(n); o = []; N = pq(72, 36); q = r*.43
    F = np.array([[-n[1]/n[0], 1, 0], n, [-n[2]/n[0], 0, 1]])      # sheared frame: a true circle in rear view, so it fills its opening evenly
    at = c-n*(.004+max(0., float((-(P-c)@n).max())-.007))      # let into the corner: the rim never stands proud of the wing
    o.append(turned([(r+.0015, -.060), (r+.0015, -.012), (r-.0005, -.002), (r-.0025, .0005), (r-.004, -.0005), (r-.0045, -.012)], N, at, F, 'trim', M, ang=30))                                 # rubber seat
    o.append(turned([(r-.0045, -.010), (r-.0045, .001), (r-.0065, .0032)]+[(k*(r-.0065)/1., .0032+.0075*(1-k*k)) for k in (.93, .85, .75, .64, .54, .455)]+[(q+.0010, .0085)], N, at, F, 'redlens', M, ang=28))
    ring = [(r-.007, -.004)]; rs = np.linspace(r-.012, q+.006, 6)
    for i in range(5): ring += [(rs[i], -.012-.002*i), (rs[i+1]+.0012, -.017-.002*i)]
    ring += [(q+.004, -.026), (q+.002, .002)]
    o.append(turned(ring, N*2, at, F, 'tail', M, ang=25, flute=36, fk=.0022))
    lab = {'brake': 'brake', 'amber': 'amber', 'rev': 'rev'}[kind]
    o.append(turned([(q+.001, .0000), (q+.001, .0095), (q-.001, .0112)]+[(k*(q-.001), .0112+.0045*(1-k*k)) for k in (.85, .65, .4, .2, 0)], pq(56, 28), at, F, lab, M, ang=28))
    return o
def bowl(M, at, n, r, kind, o):
    F = n if np.ndim(n) == 2 else frame(n); N = pq(48, 24); d = r*.9
    if kind == 'low':      # fluted reflector with a shielded bulb
        o.append(turned([(r*1.24, -.012), (r*1.24, .0005), (r*1.20, .0040), (r*1.10, .0050), (r*1.02, .0045), (r*.985, .0025), (r*.98, -.004)], N, at, F, 'satin', M, ang=35)); o.append(turned([(r*.98, -.002)]+[(r*k, -.002-d*(1-k*k)) for k in (.95, .88, .78, .66, .52, .38, .26, .16)], N, at, F, 'bowl', M, ang=60)); o.append(turned([(0, -.010), (r*.20, -.011), (r*.26, -.016), (r*.27, -d*.62), (r*.2, -d*.8)], 20, at, F, 'chrome', M, ang=25)); o.append(turned([(r*.30, -d*.5), (r*.44, -d*.58), (r*.47, -d*.72), (r*.30, -d*.78)], 24, at, F, 'bulb', M, ang=40))
    elif kind == 'proj':   # projector: ring, dark throat, condenser lens
        o.append(turned([(r*1.02, 0), (r, .004), (r*.93, .003), (r*.88, -.004), (r*.80, -.014)], N, at, F, 'chrome', M, ang=30)); o.append(turned([(r*.80, -.013), (r*.77, -.034)], N, at, F, 'trim', M)); o.append(turned([(a, b-.030) for a, b in arc(r*.77, r*.42, 9)], N, at, F, 'glassball', M, ang=60)); o.append(turned([(r*.6, -.034), (0, -.034)], 24, at, F, 'bulb', M))
    elif kind == 'high':   # multi-facet reflector
        o.append(turned([(r*1.02, .001), (r, .004), (r*.97, .002)]+[(r*k, -.002-d*.75*(1-k*k)) for k in (.93, .80, .66, .52, .40, .28, .16)], N, at, F, 'bowl', M, ang=12, flute=12, fk=.005)); o.append(turned([(.0055, -d*.7), (.0055, -d*.2), (.003, -d*.12), (0, -d*.11)], 14, at, F, 'bulbdim', M)); 
    elif kind == 'ind':
        o.append(turned([(r*1.24, -.008), (r*1.24, .001), (r*1.18, .0034), (r*1.04, .0030), (r, .003), (r*.95, .001), (r*.9, -.010)], N, at, F, 'chrome', M, ang=30)); o.append(turned([(a, b*1.-.010) for a, b in arc(r*.92, r*.35, 8)], N, at, F, 'dotlens', M, ang=60)); o.append(turned([(r*.88, -.014), (r*.5, -.022), (0, -.024)], N, at, F, 'amber', M))

def rrect(a, w, h, p=5.): c, s_ = np.cos(a), np.sin(a); k = (np.abs(c/w)**p+np.abs(s_/h)**p)**(-1/p); return k
def facet(M, at, F, w, h, dep, o, nx=9, nz=4):
    """high beam: parabolic trough broken into flat facets, each with its own tilt"""
    rng = np.random.default_rng(3); V, T = [], []; gx, gz = np.linspace(-1, 1, nx+1), np.linspace(-1, 1, nz+1); D = lambda u, v: -dep*(1-np.clip(.72*u*u+.55*v*v, 0, 1)**.9)
    for i in range(nx):
        for j in range(nz):
            q = np.array([(gx[a], gz[b]) for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]); c = q.mean(0); d = D(*q.T); bow = 0.; tl = rng.normal(0, .0014, 2); k = len(V)
            d = d+(q-c)@tl*4; P = [(a*w, e, b_*h) for (a, b_), e in zip(q, d)]; P.append((c[0]*w, d.mean()+bow, c[1]*h)); V += P; T += [(k+4, k+a, k+(a+1) % 4) for a in range(4)]
    V = np.array(V)@F+at; T = np.array(T); n = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); T = T if (n@F[1]).sum() > 0 else T[:, ::-1]; v, t, _ = mirror(V, T); o.append(mesh_obj('facet', v, t, None, M['bowl'], 4))
    a = np.arange(pq(80, 40))/pq(80, 40)*2*math.pi; R = []
    for g, e in ((1.0, -.012), (1.0, .0025), (1.03, .0042), (1.10, .0044), (1.20, .0036), (1.24, .0008), (1.24, -.010)): k = rrect(a, w*g, h*g); R.append(np.stack([k*np.cos(a), np.full(len(a), e), k*np.sin(a)], 1)@F+at)
    v, t = skin(np.array(R), caps=False); v, t, _ = mirror(v, t); o.append(mesh_obj('bez', v, t, None, M['satin'], 35))
    o.append(turned([(.0065, -dep*.95), (.0068, -dep*.40), (.0060, -dep*.30), (.0035, -dep*.22), (0, -dep*.20)], 20, at, F, 'bulbdim', M, ang=40)); o.append(turned([(.0078, -dep*.42), (.0078, -dep*.18), (.0060, -dep*.10), (0, -dep*.09)], 20, at, F, 'chrome', M, ang=30))
def headlamp(B, M, items, view='front', deep=.030):
    o = []
    for kind, y, z, r in items:
        P = B.drape(view, [y], [z])[0]; n = B.normals([P])[0]; n = np.array([1., n[1]*.35, 0.12*n[2]]); n /= np.linalg.norm(n)
        nn = B.normals([P])[0]; F = np.array([[-nn[1]/nn[0], 1, 0], [1., 0, 0], [-nn[2]/nn[0], 0, 1]]) if deep > .02 else frame(n)   # rims lie in the plane of the lens, axes point ahead
        if kind == 'facet': facet(M, P-np.array([1., 0, 0])*deep, F, r[0], r[1], .040, o); continue
        bowl(M, P-np.array([1., .0, 0])*deep, F, r, kind, o)
    return o

def strips(B, M, items, objs):
    """light guides and trim blades: (view, [(a,b)..], width, material[, height above the skin, thickness])"""
    for it in items:
        view, pts, w, mat = it[:4]; h, th = (tuple(it[4:])+(.001, .004))[:2] if len(it) > 5 else ((it[4], .004) if len(it) > 4 else (.001, .004)); P = np.array(pts, float); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); t = np.unique(np.concatenate([np.linspace(0, d[-1], max(2, int(d[-1]/.008))), d])); Q = np.stack([np.interp(t, d, P[:, 0]), np.interp(t, d, P[:, 1])], 1); g = np.gradient(Q, t, axis=0); n = np.stack([-g[:, 1], g[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True)
        V2 = np.concatenate([Q-n*w/2, Q+n*w/2]); m = len(Q); i = np.arange(m-1); T2 = np.concatenate([np.stack([i, i+1, i+1+m], 1), np.stack([i, i+1+m, i+m], 1)]); u, v = V2[T2[0, 1]]-V2[T2[0, 0]], V2[T2[0, 2]]-V2[T2[0, 0]]; T2 = T2[:, ::-1] if u[0]*v[1]-u[1]*v[0] < 0 else T2; tmp = []; raise_(B, view, V2, T2, h, th, mat, tmp)
        for v, t, l, n, h_ in tmp: v, t, n = mirror(v, t, n); objs.append(mesh_obj('strip', v, t, n, M[l], 40))
def slats(B, M, s, objs):
    """engine-cover louvres: blades across the car, each front edge tucked under the one ahead"""
    for k_, x in enumerate(s['x']):
        hw_ = s['hw'][k_] if isinstance(s['hw'], (list, tuple)) else s['hw']; ys = np.linspace(-hw_, hw_, 25); f = lambda x_, dz: np.stack([np.full(25, x_), ys, np.array([B.drape('top', [x_], [abs(y)])[0, 2] for y in ys])+dz], 1); a, b_ = f(x, s.get('h0', .004)), f(x-s['ch'], s.get('h1', .034)); t = np.array([0, 0, s.get('th', .007)]); V = np.concatenate([a, b_, b_+t, a+t]); i = np.arange(24); T = np.concatenate([np.concatenate([np.stack([i+q*25, i+1+q*25, i+1+r*25], 1), np.stack([i+q*25, i+1+r*25, i+r*25], 1)]) for q, r in ((0, 1), (1, 2), (2, 3), (3, 0))]+[np.array([[0, 50, 25], [0, 75, 50], [24, 49, 74], [24, 74, 99]])]); objs.append(mesh_obj('slat', V, T, None, M[s.get('mat', 'paint2')], 30))
def mirrors(B, M, m, objs):
    cx, cy, cz = m['c']; sx, sy, sz = m['s']; ax, ay, az = m['foot']
    def e_(p): q = p-np.array([cx, cy, cz]); q = q.copy(); q[..., 0] += q[..., 1]*m.get('yaw', .30); return q
    def shell(p):
        e = e_(p); y = e[..., 1]/sy; top = sz*(1-.20*np.clip(y, 0, 1.2)**2-.10*np.clip(-y, 0, 1.2)**2); front = np.clip((e[..., 0]+sx)/(2*sx), 0, 1); k = 1-.38*front**2.2
        d = np.stack([e[..., 0], e[..., 1]/(1-.10*front**2), (e[..., 2]+sz*.10*front)/k], -1); q = np.abs(d)-np.stack([np.full_like(top, sx), np.full_like(top, sy), top], -1)+.034; return (np.linalg.norm(np.maximum(q, 0), axis=-1)+np.minimum(q.max(-1), 0)-.034)*.8
    face = lambda p: -(e_(p)[..., 0]+sx*.86)
    def f(p):
        d = np.maximum(shell(p), face(p)); d = np.maximum(d, -np.maximum(shell(p)+.0055, -face(p)-.014)); x, y, z = p[..., 0], p[..., 1], p[..., 2]
        arm = smax(smax(np.abs(z-(az+.022+(y-ay)*m.get('rise', .10)))-m.get('arm', .0085)-.012*np.clip((ay+.07-y)/.07, 0, 1)**2, np.abs(x-ax-(cy-y)*.05)-.026-.020*np.clip((ay+.07-y)/.07, 0, 1)**2, .016), np.maximum(ay-.02-y, y-cy+.02), .008); d = smin(d, np.maximum(arm, -np.maximum(shell(p)+.004, -face(p)-.014)), .026)
        return d
    objs.append(sdf_part('mirror', f, (cx-sx-.12, ay-.05, az-.03), (cx+sx+.12, cy+sy+.03, cz+sz+.02), pq(.0036, .007), M[m.get('mat', 'paint')], True, pq(.22, .6)))
    # satin bezel lofted along the housing outline: it covers the raw rim of the shell and holds the glass 7 mm deep
    yw = m.get('yaw', .30); na = pq(120, 48); A = np.arange(na)/na*2*math.pi; W = lambda y, z, d=0.: np.stack([cx-sx*.86+d-y*yw, cy+y, cz+z], -1); q = np.arange(na)
    def outline(inset, d=.002):
        lo, hi = np.zeros(na), np.full(na, .2)
        for _ in range(26): r = (lo+hi)/2; k = shell(W(r*np.cos(A), r*np.sin(A), d)) < -.8*inset; lo, hi = np.where(k, r, lo), np.where(k, hi, r)
        return np.stack([lo*np.cos(A), lo*np.sin(A)], 1)
    pr = [(-.0008, .012), (-.0008, .0015), (.0004, -.0014), (.0030, -.0026), (.0072, -.0022), (.0098, .0002), (.0106, .0040), (.0110, .0180)]; R = [W(o[:, 0], o[:, 1], d) for i_, d in pr for o in [outline(i_)]]; V = np.concatenate(R)
    band = lambda n_: np.concatenate([np.concatenate([np.stack([i*na+q, (i+1)*na+q, (i+1)*na+(q+1) % na], 1), np.stack([i*na+q, (i+1)*na+(q+1) % na, i*na+(q+1) % na], 1)]) for i in range(n_)])
    T = band(len(pr)-1); a_, b_, c_ = V[T[na*6]]; T = T if np.cross(b_-a_, c_-a_)[0] < 0 else T[:, ::-1]; v, t, _ = mirror(V, T); objs.append(mesh_obj('mirrim', v, t, None, M['trim'], 50))
    # glass: flat grid with the exact normals of a 1.4 m sphere, aimed so that the driver sees the road behind with the horizon a third from the top
    O = outline(.0100); nr = 5; P2 = np.concatenate([O*u for u in np.linspace(0, 1, nr+1)[1:]]+[np.zeros((1, 2))]); T = np.concatenate([band(nr-1), np.stack([np.full(na, na*nr), q, (q+1) % na], 1)]); V = W(P2[:, 0], P2[:, 1], .0070); T = T if np.cross(V[T[0, 1]]-V[T[0, 0]], V[T[0, 2]]-V[T[0, 0]])[0] < 0 else T[:, ::-1]
    for sd in (1, -1):
        e = np.array(m.get('eye', (0, -.365, 1.1)), float)*[1, sd, 1]; u = e-[cx, cy, cz]; u /= np.linalg.norm(u); r = np.array([-1., .12, -.034]); r /= np.linalg.norm(r); n = u+r; n /= np.linalg.norm(n); N = np.stack([np.full(len(P2), n[0]), n[1]+P2[:, 0]/1.4, n[2]+P2[:, 1]/1.4], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); f_ = [1, sd, 1]
        objs.append(mesh_obj('mirrorglass', V*f_, T if sd > 0 else T[:, ::-1], N*f_, M['mirror']))
    v, t, _ = mirror(V+[.003, 0, 0], T); objs.append(mesh_obj('mirback', v, t, None, M['gap'], 60))
    # sail plate in the window corner
    if 'sail' in m:
        tmp = []; V2, T2 = fan(m['sail']); raise_(B, 'side', V2, T2, -.004, .0035, m.get('sailmat', 'paint'), tmp)
        for v, t, l, n, h_ in tmp: v, t, n = mirror(v, t, n); objs.append(mesh_obj('sail', v, t, n, M[l], 40))
def fan(P):
    """triangulated, slightly rounded polygon"""
    P = np.array(P, float); Q_ = []
    for i in range(len(P)):
        a, b, c = P[i-1], P[i], P[(i+1) % len(P)]; u, v = (a-b)/np.linalg.norm(a-b), (c-b)/np.linalg.norm(c-b); r = min(.010, .3*np.linalg.norm(a-b), .3*np.linalg.norm(c-b)); p, q = b+u*r, b+v*r; Q_ += [(1-t)**2*p+2*t*(1-t)*b+t*t*q for t in (0, .33, .67, 1)]
    Q_ = np.array(Q_); n = len(Q_); 
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    T = np.array(tessellate_polygon([[Vector((x, y, 0)) for x, y in Q_]])); return Q_, T

def handle(B, M, h, objs):
    """pull handle: tapered pad standing on two feet over a scooped cup (the cup is an opening in PANELS)"""
    x0, x1, z, w = h['x0'], h['x1'], h['z'], h['w']; L = x1-x0; n = pq(40, 20); m = pq(14, 8); R = []; key = h.get('key', .16)
    for t in np.linspace(0, 1, n):
        x = x0+L*t; wd = w*(1-.45*t**1.5)*math.sqrt(max(1-(abs(2*t-1))**9, .0))+1e-4; P = B.drape('side', [x], [z+.006*t])[0]; N = B.normals([P])[0]; u = np.array([1., 0, 0]); u -= N*(u@N); u /= np.linalg.norm(u); v = np.cross(u, N); v *= 1 if v[2] > 0 else -1; th = .0135*(1-.25*t)*(math.sqrt(max(1-(abs(2*t-1))**12, 0)))
        for a in np.arange(m)/m*2*math.pi: ca, sa = math.cos(a), math.sin(a); R.append(P+v*wd*np.sign(ca)*abs(ca)**.75+N*(.0065+th*.5+th*.62*np.sign(sa)*abs(sa)**.8))
    V = np.array(R); i, j = [q.ravel() for q in np.meshgrid(np.arange(n-1), np.arange(m), indexing='ij')]; a0, a1, b0, b1 = i*m+j, i*m+(j+1) % m, (i+1)*m+j, (i+1)*m+(j+1) % m; T = np.concatenate([np.stack([a0, a1, b1], 1), np.stack([a0, b1, b0], 1)])
    c = V.reshape(n, m, 3).mean(1); fc = np.cross(V[T[:, 1]]-V[T[:, 0]], V[T[:, 2]]-V[T[:, 0]]); k = (fc*(V[T].mean(1)-c[np.minimum(i, n-1)].repeat(2, 0).reshape(-1, 3)[:len(T)])).sum()
    if k < 0: T = T[:, ::-1]
    v, t, _ = mirror(V, T); objs.append(mesh_obj('handle', v, t, None, M[h.get('mat', 'paint')], 60))
    P = B.drape('side', [x0+L*key], [z])[0]; Nn = B.normals([P])[0]; F = frame(Nn); objs.append(turned([(.0085, .010), (.0085, .0212), (.0075, .0222), (.0030, .0222), (.0028, .0205), (0, .0205)], 20, P, F, 'lugnut', M, ang=25, hi=True))
    # shadow gap that outlines the handle foot
    for xx, wx in ((x0+L*.12, .020), (x0+L*.90, .012)):
        v, t = box_vt((0, 0, 0), (wx, .006, w*.55)); P = B.drape('side', [xx], [z+.004])[0]; v = v@frame(B.normals([P])[0])+P+B.normals([P])[0]*.004; v, t, _ = mirror(v, t); objs.append(mesh_obj('hfoot', v, t, None, M['paint'], 30, True))

def foil(n=26, th=.105, cam=.045):
    t = (1-np.cos(np.linspace(0, math.pi, n)))/2; y = 5*th*(.2969*np.sqrt(t)-.126*t-.3516*t**2+.2843*t**3-.1036*t**4)+.004*t*(1); c = -4*cam*t*(1-t); return np.concatenate([np.stack([t, c+y], 1), np.stack([t, c-y], 1)[::-1]])
def skin(R, close=True, caps=True):
    """rings (n,m,3) -> mesh, outward by construction of the first ring order"""
    n, m = R.shape[:2]; V = R.reshape(-1, 3); i, j = [q.ravel() for q in np.meshgrid(np.arange(n-1), np.arange(m if close else m-1), indexing='ij')]; a0, a1, b0, b1 = i*m+j, i*m+(j+1) % m, (i+1)*m+j, (i+1)*m+(j+1) % m; T = [np.stack([a0, a1, b1], 1), np.stack([a0, b1, b0], 1)]
    if caps:
        for e, s in ((0, -1), (n-1, 1)): V = np.concatenate([V, [R[e].mean(0)]]); q = np.arange(m); T.append(np.stack([e*m+q, e*m+(q+1) % m, np.full(m, len(V)-1)], 1)[:, ::s])
    T = np.concatenate(T); e = V[T]; vol = (np.cross(e[:, 0], e[:, 1])*e[:, 2]).sum(); return V, (T if vol > 0 else T[:, ::-1])
def hermite(d, P, t):
    """monotone (Fritsch-Carlson style) cubic through P at parameters d"""
    h = np.diff(d)[:, None]; k = np.diff(P, axis=0)/h; m = np.zeros_like(P); m[0], m[-1] = k[0], k[-1]; a, b = k[:-1], k[1:]; m[1:-1] = np.where(a*b > 0, 2*a*b/np.where(a+b == 0, 1, a+b), 0)
    i = np.clip(np.searchsorted(d, t, 'right')-1, 0, len(d)-2); hh = h[i]; s = ((t-d[i])[:, None])/hh
    return (1+2*s)*(1-s)**2*P[i]+s*(1-s)**2*hh*m[i]+s*s*(3-2*s)*P[i+1]+s*s*(s-1)*hh*m[i+1]
def hoop(B, M, w, objs):
    """one-piece hoop wing: an airfoil swept along a curve that bends down into its feet.  path rows: y, z, leading edge x, chord, thickness; centre first"""
    F = foil(); P = np.array(w['path'], float); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]);
    n = pq(44, 24); t = np.linspace(0, d[-1], n); yz = hermite(d, P[:, :2], t); yz[0] = P[0, :2]; q = hermite(d, P[:, 2:], t); T = np.gradient(yz, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); T[0] = [1, 0]; fz = F[:, 1]/np.ptp(F[:, 1]); R = []
    for (y, z), (x0, ch, th), (ty, tz) in zip(yz, q, T): R.append(np.stack([x0-F[:, 0]*ch, y-tz*fz*th, z+ty*(fz*th+F[:, 0]*ch*w.get('ang', .1)*ty)], 1))
    R = R[:0:-1]; R = [r*[1, -1, 1] for r in R]+[np.stack([q[0, 0]-F[:, 0]*q[0, 1], 0*fz, yz[0, 1]+fz*q[0, 2]+F[:, 0]*q[0, 1]*w.get('ang', .1)], 1)]+[r for r in R[::-1]]
    v, t = skin(np.array(R)); objs.append(mesh_obj('wing', v, t, None, M[w.get('mat', 'paint')], 30))
def wing(B, M, w, objs):
    if 'path' in w: return hoop(B, M, w, objs)
    F = foil(); hw = w['hw']; x0, z0, ch, an = w['le'][0], w['le'][1], w['ch'], w['ang']; ys = np.concatenate([np.linspace(-hw, hw, pq(40, 24))]); R = []
    for y in ys: s = abs(y)/hw; X = F*[ch, ch]; x = -X[:, 0]*math.cos(an)+X[:, 1]*math.sin(an)*0; z = X[:, 1]*math.cos(an)+X[:, 0]*math.sin(an); R.append(np.stack([x0-w.get('sweep', 0)*s*s+x, np.full(len(F), y), z0+z+w.get('arch', 0)*(1-s*s)], 1))
    v, t = skin(np.array(R)); objs.append(mesh_obj('wing', v, t, None, M[w.get('mat', 'paint')], 30))
    if 'gurney' in w:   # carbon blade riding above the trailing half
        g = w['gurney']; R = []; G = foil(16, .08, .05)
        for y in np.linspace(-hw*.985, hw*.985, pq(36, 20)): X = G*g['ch']; a = g['ang']; R.append(np.stack([x0-g['x']-X[:, 0]*math.cos(a), np.full(len(G), y), z0+g['z']+X[:, 1]*math.cos(a)+X[:, 0]*math.sin(a)], 1))
        v, t = skin(np.array(R)); objs.append(mesh_obj('gurney', v, t, None, M['carbon'], 30))
        for y in np.linspace(-hw*.72, hw*.72, 5): v, t = box_vt((x0-g['x']-g['ch']*.5, y, z0+g['z']-.004), (.018, .005, .010)); objs.append(mesh_obj('gb', v, t, None, M['trim'], 30, True))
    # end plates: flat, a few mm thick, crisp edges, outline in (x,z)
    E = np.array(w['end']); plate(M, E, w['endy'], w['endt'], objs, w.get('endmat', 'paint'), 'endplate', w.get('endr', 0))
    if not Q['prev']:
        for (ex_, ez_) in w.get('bolts', []): objs.append(turned([(.0068, -.002), (.0068, .0012), (.0050, .0026), (.0030, .0026), (.0028, .0012), (0, .0012)], 18, np.array([ex_, w['endy']+w['endt']*.5, ez_]), frame([0, 1, 0]), 'lugnut', M, ang=25, hi=True))
    # posts: airfoil columns with flared feet
    for y, xt0, xt1, xb0, xb1 in w['posts']:
        R = []; H = pq(18, 10); zt = z0+ch*.5*math.sin(an)+w.get('ptop', 0)
        for s in np.linspace(0, 1, H):   # 0 = foot
            fl = (1-s)**3; a, b = xb0*fl+xt0*(1-fl)+0, xb1*fl+xt1*(1-fl); tkn = w.get('pt', .034)*(1+1.6*(1-s)**5); xm = np.linspace(0, 2*math.pi, 29)[:-1]; X = (a+b)/2+(a-b)/2*np.cos(xm); Y = y+tkn/2*np.sin(xm)*(1-.45*np.maximum(-np.cos(xm), 0)); zb = B.Ztop(np.clip(X, B.xR+.1, 9), np.full_like(X, y)); Z = zb*(1-s)+zt*s-.004*(s == 0); R.append(np.stack([X, Y, Z], 1))
        v, t = skin(np.array(R)); v, t, _ = mirror(v, t); objs.append(mesh_obj('stand', v, t, None, M[w.get('postmat', 'paint')], 50))

def corners(o, r, n=7):
    """polygon with small round corners: sheet cut with straight edges"""
    o = np.array(o, float); R = []
    for a, b, c in zip(np.roll(o, 1, 0), o, np.roll(o, -1, 0)):
        u, v = a-b, c-b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u /= lu; v /= lv; d = min(r, lu*.45, lv*.45)
        for t in np.linspace(0, 1, n): R.append(b+u*d*(1-t)**2+v*d*t*t)
    return np.array(R)
def plate(M, o, y, t, objs, mat='carbon', name='stand', cr=0):
    """plate cut from an outline in (x,z), softly rounded edges, at +-y"""
    from mathutils.geometry import tessellate_polygon
    earcut2 = lambda q: np.array(tessellate_polygon([[(a, b, 0.) for a, b in q]]))
    O = np.array(o, float); O = surf.cs(np.concatenate([O, O[:1]])[:, [0, 1, 1]]*[1, 1, 0])[:, :2][::pq(3, 6)][:-1] if not cr else corners(o, cr, pq(7, 4)); a = np.sum(O[:, 0]*np.roll(O[:, 1], -1)-np.roll(O[:, 0], -1)*O[:, 1]); O = O if a > 0 else O[::-1]
    T_ = np.roll(O, -1, 0)-np.roll(O, 1, 0); T_ /= np.linalg.norm(T_, axis=1, keepdims=True)+1e-9; N = np.stack([-T_[:, 1], T_[:, 0]], 1); r = min(.0025, t*.45); R = []   # N points inwards
    for d, h in ((r+.002, -.5*t), (r, -.5*t), (r*.3, -.5*t+r*.3), (0, -.5*t+r), (0, .5*t-r), (r*.3, .5*t-r*.3), (r, .5*t), (r+.002, .5*t)):   # the extra inner rings keep the shading of the flat faces flat
        q = O+N*d; R.append(np.stack([q[:, 0], np.full(len(q), y+h), q[:, 1]], 1))
    n = len(O); V = np.concatenate(R); i, j = [q.ravel() for q in np.meshgrid(np.arange(7), np.arange(n), indexing='ij')]; T = np.concatenate([np.stack([i*n+j, (i+1)*n+j, (i+1)*n+(j+1) % n], 1), np.stack([i*n+j, (i+1)*n+(j+1) % n, i*n+(j+1) % n], 1)])
    c = earcut2(O+N*(r+.002)); T = np.concatenate([T, c, c[:, ::-1]+7*n]); e1 = V[T[:, 1]]-V[T[:, 0]]; e2 = V[T[:, 2]]-V[T[:, 0]]; f = np.cross(e1, e2); vol = (f*V[T[:, 0]]).sum()
    if vol < 0: T = T[:, ::-1]
    V, T, _ = mirror(V, T); objs.append(mesh_obj(name, V, T, None, M[mat], 40))
def ducktail(B, M, k, objs):
    """raised tail lip on the deck: rows (y, x root, x edge, rise of the edge above the skin, drop of the underside)"""
    P = np.array(k['rows'], float); ys = np.linspace(0, P[-1, 0], pq(80, 36)); q = hermite(P[:, 0], P[:, 1:], ys); R = []; r = k.get('r', .006)
    for y, (x0, x1, up, dn) in zip(ys, q):
        z = lambda x: B.Ztop(np.atleast_1d(np.asarray(x, float)), np.full(np.size(x), y)); s = np.linspace(0, 1, 14); xa = x0+(x1-x0)*s; za = z(xa)+up*(s*s*(3-2*s))*(.45+.55*s)-.004*(1-s)**3; ze = za[-1]
        a = np.linspace(0, math.pi, 7)[1:-1]; tip = np.stack([x1-r*np.sin(a), ze-r+r*np.cos(a)], 1); sb = np.linspace(0, 1, 8); xb = x1+sb*k.get('under', .06); zb = ze-2*r-dn*sb**.7
        R.append(np.stack([np.r_[xa, tip[:, 0], xb], np.full(14+5+8, y), np.r_[za, tip[:, 1], zb]], 1))
    v, t = skin(np.array(R)); v, t, _ = mirror(v, t); objs.append(mesh_obj('ducktail', v, t, None, M[k.get('mat', 'paint')], 35))
def loft(B, M, k, objs):
    """free form lofted across the car: rows (y, [(x, z) ...]) of equal length, each an open outline from the root over the top, round the tip and back under; splined both ways"""
    Y = np.array([r[0] for r in k['rows']], float); S_ = np.array([r[1] for r in k['rows']], float); m = pq(44, 22); n = pq(60, 28); O = []
    for sec in S_:
        D = surf.cs([(x, z, 0) for x, z in sec])[:, :2]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]); j = np.array([np.abs(D-q).sum(1).argmin() for q in sec]); u = np.interp(np.linspace(0, len(sec)-1, m), np.arange(len(sec)), L[j]); O.append(np.stack([np.interp(u, L, D[:, i]) for i in (0, 1)], 1))
    ys = np.linspace(0, 1, n)**k.get('pow', 1.)*(Y[-1]-Y[0])+Y[0]; q = hermite(Y, np.array(O).reshape(len(Y), -1), ys).reshape(n, m, 2)
    v, t = skin(np.array([np.stack([a[:, 0], np.full(m, y), a[:, 1]], 1) for y, a in zip(ys, q)])); v, t, _ = mirror(v, t); objs.append(mesh_obj('loft', v, t, None, M[k.get('mat', 'paint')], 35))
def lip(B, M, k, objs):
    """splitter / valance blade following the measured bumper edge"""
    z, out, th = k['z'], k['out'], k.get('th', .012); y1 = k['ymax']; view = k.get('view', 'front'); ys = np.linspace(0, y1, pq(90, 40)); D = surf.cs([(x, y, 0) for x, y in k['line']]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]); s = np.linspace(0, L[-1], pq(120, 50)); C = np.stack([np.interp(s, L, D[:, i]) for i in (0, 1)], 1); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0]], 1); N *= np.sign((N*C).sum(1).mean()*1.)
    prof = np.array([(-.10, .5), (-.02, .5), (.55, .5), (.86, .42), (.97, .22), (1., 0), (.97, -.22), (.86, -.42), (.55, -.5), (-.10, -.5)]); R = []; fade = np.interp(s/L[-1], [0, .80, 1], [1, 1, k.get('tip', .55)]); rise = np.interp(s/L[-1], [0, .6, 1], [0, 0, k.get('rise', 0)])
    for i in range(len(C)): o = out*fade[i]; R.append(np.stack([C[i, 0]+N[i, 0]*prof[:, 0]*o, C[i, 1]+N[i, 1]*prof[:, 0]*o, z+rise[i]+prof[:, 1]*th], 1))
    v, t = skin(np.array(R)); v[:, 1] = np.maximum(v[:, 1], 0); v, t, _ = mirror(v, t); objs.append(mesh_obj('aero', v, t, None, M[k.get('mat', 'carbon')], 40))
    if 'bolts' in k and not Q['prev']:
        for f in k['bolts']: i = int(f*(len(C)-1)); objs.append(turned([(.010, 0), (.0095, .0022), (.006, .0034), (0, .0036)], 6, np.array([C[i, 0]+N[i, 0]*out*.45, C[i, 1]+N[i, 1]*out*.45, z+rise[i]+th*.5]), frame([0, 0, 1], (0, 1, 0)), 'lugnut', M, ang=20, hi=True))

def bar(B, M, k, objs):
    """free-standing bumper blade: path of (x, y, z, height) from the centre outwards, section in (outward, up) with height 1"""
    P = np.array(k['path'], float); C = surf.cs(P[:, :3]); d = lambda q: np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); L = d(C); C = np.stack([np.interp(np.linspace(0, L[-1], pq(130, 50)), L, C[:, i]) for i in range(3)], 1)
    s = d(C); j = [np.abs(C-q).sum(1).argmin() for q in P[:, :3]]; hh = np.interp(s, s[j], P[:, 3]); T = np.gradient(C, axis=0); T[:, 2] = 0; T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([-T[:, 1], T[:, 0], T[:, 0]*0], 1); N *= np.sign((N*C).sum(1).mean()) or 1.
    if P[0, 1] == 0: N[0] = [np.sign(C[0, 0]), 0, 0]
    dp = k.get('d', .045); of = k.get('off', 0.); r = k.get('r', .16); th = np.linspace(0, math.pi/2, 7); q = [(-1., .5)]+[(-r+r*math.sin(a), .5-r*.7+r*.7*math.cos(a)) for a in th]+[(k.get('belly', .06), .0)]+[(-r+r*math.cos(a), -.5+r*.7-r*.7*math.sin(a)) for a in th]+[(-1., -.5)]; q = np.array(q)
    R = [np.array([c+n*(of+u*dp)+[0, 0, v*h] for u, v in q]) for c, n, h in zip(C, N, hh)]
    e = R[-1]; m_ = e.mean(0); tip = (C[-1]-C[-2])/np.linalg.norm(C[-1]-C[-2]); R += [m_+(e-m_)*.96+tip*.004, m_+(e-m_)*.86+tip*.007, m_+(e-m_)*.02+tip*.007]
    v, t = skin(np.array(R)); v[:, 1] = np.maximum(v[:, 1], 0); v, t, _ = mirror(v, t); objs.append(mesh_obj('bar', v, t, None, M[k.get('mat', 'chrome')], 38))
def fmirror(B, M, k, objs):
    """classic bullet mirror on a stalk, standing on the front wing"""
    c = np.array(k['c'], float); r = k.get('r', .052); L_ = k.get('l', .115); F = frame((-1, -.10, .02)); lab = k.get('mat', 'satin')
    G = frame(-F[1]); objs.append(turned([(r*.93, .004), (r*.955, -.003), (r, -.003), (r*1.01, .004), (r*.99, .018)]+[(r*(1-t**1.7*.86), .018+(L_-.018)*t) for t in np.linspace(.08, .97, 12)]+[(r*.07, L_), (0, L_)], pq(56, 28), c, G, lab, M, ang=40)); objs.append(turned([(r*.95, -.003), (0, -.001)], pq(56, 28), c, F, 'mirror', M))
    f = np.array(B.drape('top', [k['foot'][0]], [k['foot'][1]])[0], float); b = c-F[1]*L_*.45; P = surf.cs(np.array([f-[0, 0, .006], f+(b-f)*.45+[.004, 0, 0], b])); u = np.linspace(0, 1, len(P)); a = np.arange(16)/16*2*math.pi; R = [p+np.stack([np.cos(a)*(.013+.016*(1-t)**6), np.sin(a)*(.0065+.012*(1-t)**6), a*0], 1) for p, t in zip(P, u)]
    v, t = skin(np.array(R)); v, t, _ = mirror(v, t); objs.append(mesh_obj('mirstalk', v, t, None, M[lab], 40))

def exhaust(B, M, e, objs):
    x, y, z, r = e['at']; s = np.array(e.get('tilt', (-1, .0, .03)), float); F = frame(s); at = np.array([x, y, z]); N = pq(64, 32)
    objs.append(turned([(r*.55, -.42), (r*.98, -.30), (r, -.08), (r+.0010, -.006), (r+.0022, -.001), (r+.0016, .0016), (r-.0006, .0014), (r-.0024, -.002), (r-.0030, -.020), (r-.004, -.14)], N, at, F, 'exhaust', M, (1,), ang=40)); objs.append(turned([(r-.004, -.12), (r*.80, -.17), (r*.5, -.20), (0, -.20)], 32, at, F, 'soot', M, (1,)))
    if e.get('can', True): objs.append(turned([(r*.9, -.30), (r*1.7, -.33), (r*1.85, -.345), (r*1.85, -.72), (r*1.7, -.74), (.02, -.76)], 40, at, F, 'exhaust', M, (1,), ang=30))

def wipers(B, M, w, objs):
    """tandem wipers resting at the screen base: arm, spring box, bridge and a rubber blade that hugs the glass"""
    for (px, py), (ax_, ay_), (bx, by) in w:   # pivot, blade tips (x,y) in top view
        S_ = np.linspace(0, 1, 16); X, Y = ax_+(bx-ax_)*S_+.012*np.sin(S_*math.pi)*0, ay_+(by-ay_)*S_; Zg = np.array([B.drape('top', [x], [abs(y)])[0][2] for x, y in zip(X, Y)]); G = np.stack([X, Y, Zg], 1); N = B.normals(G*[1, 0, 1]+np.abs(G)*[0, 1, 0]); N[:, 1] *= np.where(Y < 0, -1, 1)
        for lo, hi, wd, lab in ((-.002, .0045, .0011, 'rubber'), (.0040, .0062, .0034, 'trim'), (.0062, .0125, .0016, 'trim')):
            tn = np.gradient(G, axis=0); sd = np.cross(tn, N); sd /= np.linalg.norm(sd, axis=1, keepdims=True); R = np.stack([G+N*a+sd*q for a, q in ((lo, -wd), (lo, wd), (hi, wd*.7), (hi, -wd*.7))], 1); v, t = skin(R); objs.append(mesh_obj('wiper', v, t, None, M[lab], 30))
        m = 8; hub = np.array([px, py, float(B.drape('top', [px], [abs(py)])[0][2])+.004]); tip = G[m]+N[m]*.016; mid_ = hub+(tip-hub)*.35+[0, 0, .012]; A = surf.cs([hub+[0, 0, .012], mid_, tip])[::8]; R = []
        for i, p in enumerate(A): k = i/(len(A)-1); q = np.gradient(A, axis=0)[i]; sd = np.cross(q, [0, 0, 1]); sd /= np.linalg.norm(sd); wd = .0085*(1-k)+.0038*k; h_ = .0055*(1-k)+.0028*k; R.append([p-sd*wd, p+sd*wd, p+sd*wd*.7+[0, 0, h_], p-sd*wd*.7+[0, 0, h_]])
        v, t = skin(np.array(R)); objs.append(mesh_obj('wiper', v, t, None, M['trim'], 30)); v, t = lathe_vt([(.013, -.012), (.013, .006), (.011, .015), (.006, .019), (0, .019)], 24, 'z'); objs.append(mesh_obj('wiper', v+hub, t, None, M['trim'], 30))
def extras(c, B, M, h, lamps):
    o = []
    if h.get('wipers'): wipers(B, M, h['wipers'], o)
    for q in h.get('tail', []): o += taillamp(B, M, *q)
    if h.get('head'): o += headlamp(B, M, h['head'], deep=h.get('deep', .026))
    if h.get('fogs'): o += headlamp(B, M, h['fogs'], deep=.014)
    if h.get('mir'): mirrors(B, M, dict(eye=(c['ws'][1]-.50, -.365, c['H']-.255), **h['mir']), o)
    for q in h.get('handle', []): handle(B, M, q, o)
    for q in h.get('bars', []): bar(B, M, q, o)
    for x, z, r in h.get('caps', []):   # race style fuel cap on the wing
        P = B.drape('side', [x], [z])[0]; F = frame(B.normals([P])[0]); q = pq(48, 24); o.append(turned([(r*1.22, -.004), (r*1.22, .004), (r*1.12, .0065), (r*1.04, .004), (r*1.02, .010), (r*.96, .0175), (r*.80, .0215), (r*.56, .0225), (r*.54, .0205)], q, P, F, 'chrome', M, ang=30)); o.append(turned([(r*.55, .0205), (r*.3, .0212), (0, .0214)], q, P, F, 'trim', M))
    if h.get('fmir'): fmirror(B, M, h['fmir'], o)
    if h.get('strips'): strips(B, M, h['strips'], o)
    if h.get('slats'): slats(B, M, h['slats'], o)
    if h.get('wing'): wing(B, M, h['wing'], o)
    if h.get('duck'): ducktail(B, M, h['duck'], o)
    for q in h.get('loft', []): loft(B, M, q, o)
    for k in h.get('plates', []): plate(M, k['o'], k['y'], k['t'], o, k.get('mat', 'carbon'))
    for q in h.get('lip', []): lip(B, M, q, o)
    for q in h.get('ex', []): exhaust(B, M, q, o)
    for x, y0, z0, z1, L_ in h.get('fins', []):   # diffuser strakes
        v = np.array([(x, y0, z0), (x-L_, y0, z1), (x-L_, y0, z1-.055), (x-.02, y0, z0-.022)]); V = np.concatenate([v-[0, .0022, 0], v+[0, .0022, 0]]); T = np.array([(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 5, 1), (0, 4, 5), (1, 6, 2), (1, 5, 6), (2, 7, 3), (2, 6, 7), (3, 4, 0), (3, 7, 4)]); V, T, _ = mirror(V, T); o.append(mesh_obj('fin', V, T, None, M['carbon'], 30))
    if h.get('diff'):   # diffuser tray
        x0, x1, y1, z0, z1 = h['diff']; xs = np.linspace(x0, x1, 12); ys = np.linspace(-y1, y1, 9); V = np.array([(x, y*(1-.16*(x-x0)/(x1-x0)), z0+(z1-z0)*((x-x0)/(x1-x0))**1.5) for x in xs for y in ys]); i, j = [q.ravel() for q in np.meshgrid(np.arange(11), np.arange(8), indexing='ij')]; T = np.concatenate([np.stack([i*9+j, i*9+9+j, i*9+10+j], 1), np.stack([i*9+j, i*9+10+j, i*9+1+j], 1)]); o.append(mesh_obj('tray', np.concatenate([V, V-[0, 0, .006]]), np.concatenate([T, T[:, ::-1]+len(V)]), None, M['under'], 30))
    return [q for q in o if q]
