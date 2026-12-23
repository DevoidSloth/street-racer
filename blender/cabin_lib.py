"""Cabin architecture shared by all cars except Seiryu: every surface is fitted to the car's own body, every car passes its own sections, modules and materials."""
import numpy as np, math
from cabin_kit import *
from cabin_parts import *
import cabin_parts as CP, cabin_shell as CS
CELL = dict(A=(.25, .25, .25, .25), B=(.75, .25, .25, .25), s0=(.125, .625, .125, .125), s1=(.375, .625, .125, .125), s2=(.625, .625, .125, .125), s3=(.875, .625, .125, .125), t0=(.0625, .8125, .0625, .0625))
WC = dict(hb=0, abs=1, batt=2, oil=3, engine=4, belt=5, fuel=6, beam=7, awd=8, left=9, right=10, shift=11); R_ = math.radians
def ccwf(o, r=.01, n=6, d=.010): return ccw(dens(fillet(o, r, n), d))
class Ctx:
    """k kit, B body, C body queries, H side of the driver (-1 right-hand drive, +1 left), Y0 driver's y, zf floor"""
    def __init__(s, k, B, c, eye, zf=None, **o):
        s.k, s.B, s.c, s.C, s.eye = k, B, c, B.cabin, eye; s.H = 1 if eye[1] > 0 else -1; s.Y0 = eye[1]; s.zf = k.zf = B.cabin.zf if zf is None else zf
        w = s.C.ws; L = [(abs(p[1]), p[0], p[2]) for p in w]; ys = np.linspace(0, max(q[0] for q in L)*.995, 14); s.wy = ys; X, Z = [], []
        for y in ys:   # lower edge of the screen: the foremost crossing at each y
            b = [(p, q) for p, q in zip(w, np.roll(w, -1, 0)) if (p[1]-y)*(q[1]-y) <= 0 and abs(p[1]-q[1]) > 1e-9]; P = [p+(q-p)*(y-p[1])/(q[1]-p[1]) for p, q in b]; P = max(P, key=lambda p: p[0]) if P else w[np.argmin(np.abs(w[:, 1]-y))]; X.append(P[0]); Z.append(P[2])
        s.xs, s.zs = np.array(X), np.array(Z); s.__dict__.update(o)
    def xw(s, y): return float(np.interp(abs(y), s.wy, s.xs))
    def zw(s, y): return float(np.interp(abs(y), s.wy, s.zs))
    def yin(s, x, z): return float(s.C.y_in(np.array(float(x)), np.array(float(z))))
    def belt(s, x): return float(s.C.belt(np.array(float(x))))
    def roof(s, off=.0275): return lambda d, y: np.stack([np.asarray(d, float)*1., np.asarray(y, float)*1., s.C.roof_out(np.asarray(d, float), np.abs(np.asarray(y, float)))-off], -1)

# ---------------------------------------------------------------- dashboard skin
class Dash:
    """secs: |y| (or signed y when `sym` is False) -> control points from the screen foot to the knee edge [(x, z, r) ...]; first point is added at the glass"""
    def __init__(s, X, secs, sym=True, mat='soft', col=(.03, .03, .033), holes=(), step=(.028, .020), scale=.8, start=(-.022, -.026), edge=True, thick=.006):
        s.X = X; P = {}
        for y, q in secs.items():
            for yy in ({y, -y} if sym else {y}): P[yy] = [(X.xw(yy)+start[0], X.zw(yy)+start[1], 0)]+[tuple(p) if len(p) > 2 else tuple(p)+(.02,) for p in q]
        s.L = Loft(P, 'y'); s.y0, s.y1 = min(P), max(P); s.sc = (1, scale); s.pk = {}; s.mat, s.col = mat, col; H = []; D_, R__ = [], []
        for h in holes: o = h['o'] if not callable(h['o']) else h['o'](s); H.append(o); D_.append(h.get('d', .010)); R__.append(h.get('r', .002))
        us = np.arange(s.y0+step[0]/2, s.y1, step[0]); ln = s.L.len(0.); vs = np.arange(step[1]/2/ln, 1, step[1]/ln); s.us, s.vs = us, vs; X.k.sheet(s.L, dens(A((s.y0, 0), (s.y1, 0), (s.y1, 1), (s.y0, 1)), .03), H, mat, .003, thick, us=us, vs=vs, scale=s.sc, hd=D_, hr=R__, col=col); s.holes = H
    def peak(s, y):
        y = round(float(y), 4)
        if y not in s.pk: t = np.linspace(.08, .8, 80); q = s.L.ab(np.full(80, y), t)[:, 1]; s.pk[y] = float(t[int(np.argmax(q-np.linspace(0, .002, 80)))])
        return s.pk[y]
    def t(s, y, z): return float(s.L.find(y, z, 1, s.peak(y), .985).reshape(-1)[0])
    def tt(s, y, x): return float(s.L.find(y, x, 0, .015, s.peak(y)).reshape(-1)[0])
    def front(s, o): return np.array([(y, s.t(y, z)) for y, z in o])
    def top(s, o): return np.array([(y, s.tt(y, x)) for y, x in o])
    def on(s, q, off=0.):
        P, N = s.X.k.on(s.L, q, 0, s.sc); return P, N
    def fr(s, y, z, h=0.):
        """frame on the face: u to the right seen from the seat, v up, z out"""
        t = s.t(y, z); u = np.array([float(y)]); a, b, c = s.L(u, np.array([t-.006]))[0], s.L(u, np.array([t+.006]))[0], s.L(u, np.array([t]))[0]; f = facing(Fr(c, (0, -1, 0), a-b), (-1, 0, .4)); return f.at(0, 0, h)
    def ft(s, y, x, h=0.):
        t = s.tt(y, x); u = np.array([float(y)]); a, b, c = s.L(u, np.array([t-.006]))[0], s.L(u, np.array([t+.006]))[0], s.L(u, np.array([t]))[0]; f = facing(Fr(c, (0, -1, 0), a-b), (0, 0, 1)); return f.at(0, 0, h)
    def seam(s, q, col, pitch=.0056, off=.0002, r=.00046, closed=False): P, N = s.on(even(q, max(12, len(q)*2))); N = N*np.sign(((P-A(9, 0, -9))*N).sum(1))[:, None] if 0 else N*np.where((N@A(-1, 0, 1)) > 0, 1, -1)[:, None]; s.X.k.stitch(P+N*off, N, pitch, pitch*.7, r, col=col, closed=closed)
    def line(s, z, y0, y1, n=50): return np.array([(y, s.t(y, z(y) if callable(z) else z)) for y in np.linspace(y0, y1, n)])
    def crest(s, y0, y1, dx=0., n=50):
        ys = np.linspace(y0, y1, n); t = np.array([s.peak(y) for y in ys])
        for _ in range(60): t[1:-1] = (t[:-2]+2*t[1:-1]+t[2:])/4
        return np.stack([ys, t+dx], 1)
def defrost(X, D, y0, y1, back=.047, w=.011, slats=True):
    """slot under the screen; call with the dash, uses a dark strip lying just above the skin"""
    k = X.k; ys = np.linspace(y0, y1, max(8, int((y1-y0)/.022))); a = np.array([D.tt(y, X.xw(y)-back) for y in ys]); b = np.array([D.tt(y, X.xw(y)-back-w) for y in ys]); P0, N = D.on(np.stack([ys, a], 1)); P1, _ = D.on(np.stack([ys, b], 1)); N = N*np.where(N[:, 2:] > 0, 1, -1); k.grid(np.stack([P0+N*.0006, P1+N*.0006]), 'void', out=(0, 0, 9), col=(.004,)*3); m = (P0+P1)/2
    k.tube(np.concatenate([P0, P1[::-1]])+np.concatenate([N, N])*.0006, .0014, 'hard', 6, True, col=(.014,)*3)
    if slats: [k.box(Fr(p+n*.0002, (0, 1, 0), (1, 0, 0)), .0014, w*.95, .0018, 'hard', .0004, col=(.013,)*3, edges='none', lo=2) for p, n in zip(m, N)]

# ---------------------------------------------------------------- instruments
def housing(k, F, o, L=.16, mat='soft', col=(.02,)*3, lip=.007, drop=.02, taper=.02, d0=.012, shrink=None):
    """hood or tube running away from the driver behind an outline; F z to the driver"""
    zz = [(-d0-.022, -lip-.002, 0), (-d0, -lip-.001, 0), (-.0005, -lip, 0), (.0020, -lip*.62, 0), (.0022, -lip*.30, 0), (0, 0, 0), (-L*.12, .0012, 0), (-L*.4, 0, -drop*.1), (-L*.72, -taper*.4, -drop*.5), (-L, -taper, -drop)]; P = np.stack([F(grow(o, e)[:, 0], grow(o, e)[:, 1], z)+A(0, 0, d) for z, e, d in zz]); k.grid(P, mat, cv=True, out=None, col=col); p = k.parts[-1]; n = p['N'].reshape(len(zz), -1, 3); q = p['V'].reshape(len(zz), -1, 3); s = np.sign(((q[6]-q[6].mean(0))*n[6]).sum()); p['N'] = p['N']*s; fix(p)
def cluster(k, F, o, dials, warn=(), face='void', fcol=(.010,)*3, rings=None, rcol=(.4,)*3, d=.010, glass=True, gd=.012, gauge_d=.010, lcd=(), lens=0., bez='gloss', step=.03):
    """face plate with instruments. dials: (u, v, r, cell, node, a0, a1[, opts]) ; warn: (name, u, v[, size]) ; lcd: (u, v, w, h, uv)"""
    for i, a in enumerate(dials):
        for b in dials[:i]: assert math.hypot(a[0]-b[0], a[1]-b[1]) > a[2]+b[2]+.0035, ('dial holes overlap', a[:3], b[:3])
    hs = [circ((q[0], q[1]), q[2]+.0045, 56) for q in dials]; k.sheet(lambda u, v: F(u, v, 0), o, hs+[rr((u, v), w, h, .002, 3) for u, v, w, h, _ in lcd], face, .0012, .010, step=step, dirn=-F.z, hdir=-F.z, edges='holes', col=fcol)
    for q in dials:
        op = dict(q[7]) if len(q) > 7 else {}; rg = op.pop('ring', rings); dial(k, F.at(q[0], q[1], -d), q[2], CELL[q[3]], q[4], R_(q[5]), R_(q[6]), d=gauge_d, bez=bez, **op)
        if rg: k.lathe(F.at(q[0], q[1], 0), [(q[2]+.0046, .0002), (q[2]+.0052, .0016), (q[2]+.0070, .0022), (q[2]+.0086, .0014), (q[2]+.0090, 0)], rg, 64, col=rcol, ang=80)
    for q in warn: s = q[3] if len(q) > 3 else .0088; i = WC[q[0]]; k.quad(F.at(q[1], q[2], .0005), s, s, 'warn', 0, (i/12, .9167, (i+1)/12, 1.), col=(1, 1, 1))
    for u, v, w, h, uv in lcd: k.quad(F.at(u, v, -.003), w, h, 'screen', 0, uv)
    if glass: k.sheet(lambda u, v: F(u, v, gd+lens*(1-(u/(np.abs(o[:, 0]).max()))**2)), grow(o, .002), [], 'glass', .0005, 0, step=.05, edges='none')
def pod(k, F, r, cell, node, a0=125, a1=-125, L=.06, mat='gloss', col=(.012,)*3, lip='chrome', needle='red', glass=True, back=True, rim=.004, foot=0., **q):
    """single round gauge in its own can"""
    R1 = r+rim*2; k.lathe(F, [(r+rim*.6, .004), (r+rim, .0052), (r+rim*1.7, .0040), (R1, .0005), (R1, -.010), (R1-.0014, -.0112), (R1-.0014, -.0128), (R1-.0002, -.0140), (R1-.0006, -L*.52), (r*.93, -L*.74), (r*.70, -L*.93), (r*.62, -L*.985), (r*.55, -L), (.00001, -L)][::-1], mat, 56, col=col, ang=34); k.lathe(F, [(R1+.0009, -.0150), (R1+.0009, -.0205)], 'satin', 56, col=(.10,)*3, ang=30)
    b = F.at(0, 0, -L); k.lathe(Fr(b.o, b.x, -b.y), [(.0085, -.001), (.0085, .006), (.0060, .008), (.0050, .013), (.00001, .013)], 'rubber', 20, col=(.012,)*3, ang=40); k.tube(curve([b(0, 0, -.010), b(0, -.004, -.026), b(0, -.022, -.036), b(0, -.050, -.034)], 14), .0032, 'rubber', 8, col=(.010,)*3)
    if foot:   # clamp band, neck and a screwed plate standing on the dash
        g = F.at(0, 0, -.026); a = np.linspace(0, 2*math.pi, 49); k.sweep(np.stack([g((R1+.0008)*math.cos(t), (R1+.0008)*math.sin(t), 0) for t in a]), rr((0, 0), .0024, .011, .0008, 2), 'satin', up=g.z, col=(.05,)*3); p0 = g(0, -R1, 0); p1 = p0-UP*foot; k.sweep(np.stack([p0+UP*.004, (p0+p1)/2, p1]), rr((0, 0), .020, .012, .003, 3), 'satin', up=(0, 1, 0), col=(.045,)*3); h = Fr(p1, (0, -1, 0), (1, 0, 0)); k.slab(facing(h, (0, 0, 1)), rr((0, 0), .042, .034, .006, 4), .0035, 'satin', .001, col=(.05,)*3); bolts(k, facing(h.at(0, 0, .0035), (0, 0, 1)), [(.014, 0), (-.014, 0)], .0024)
    dial(k, F.at(0, 0, -.010), r, CELL[cell], node, R_(a0), R_(a1), needle=needle, d=.013, lip=lip, hub=max(.004, r*.14), pts=max(.7, r/.05), **q)
    if glass: k.disc(F.at(0, 0, .0020), r+rim*.8, 'glass', 40)
def shiftlamp(k, F, s=.0048): k.box(F, .036, .015, .012, 'gloss', .003, .006, col=(.012,)*3); k.disc(F.at(0, 0, .0123), s, 'warn', 24, uv=lambda u, v: np.stack([11.5/12+u/s*.040, .9583+v/s*.040], -1), col=(1, 1, 1))

# ---------------------------------------------------------------- centre stack: a face following a path in x,z ; modules stacked down it
class Stack:
    def __init__(s, X, path, w, n=300, skew=0.):
        """path: [(x, z) ...] top to bottom; w: half width as number or [(s01, w) ...]"""
        s.X = X; s.sk = skew*X.H; s.P = curve([(x, 0, z) for x, z in path], n); s.L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))]); s.len = s.L[-1]; w = [(0, w), (1, w)] if np.isscalar(w) else w; s.w = lambda q: np.interp(np.asarray(q)/s.len, [a for a, _ in w], [b for _, b in w]); s.mods = []
    def S(s, y, q): return np.stack([np.interp(q, s.L, s.P[:, 0])+(s.sk*np.asarray(y, float)-abs(s.sk)*.122)*np.interp(q, [s.len*.35, s.len*.75], [1, 0]), np.broadcast_to(np.asarray(y, float), np.shape(q)), np.interp(q, s.L, s.P[:, 2])], -1)
    def fr(s, q, y=0., h=0.): a, b = s.S(np.array([y]), np.array([q-.002]))[0], s.S(np.array([y]), np.array([q+.002]))[0]; u = s.S(np.array([y-.01]), np.array([q]))[0]-s.S(np.array([y+.01]), np.array([q]))[0]; f = facing(Fr((a+b)/2, u, a-b), (-1, 0, .3)); return f.at(0, 0, h)
    def at(s, z): return float(np.interp(-z, -s.P[:, 2], s.L))
    def cheeks(s, q0=0., q1=None, depth=.10, mat='hard', col=(.022,)*3, lip=.006):
        """side walls running forward and down behind the face"""
        qs = np.linspace(q0, s.len if q1 is None else q1, 40)
        for sg in (1, -1):
            a = s.S(sg*s.w(qs), qs); n = np.stack([-np.gradient(a[:, 2]), 0*qs, np.gradient(a[:, 0])], 1); n = nrm(n); n = n*np.where(n[:, :1]*-1+n[:, 2:] > 0, -1, 1); P = np.stack([a+n*d+A(0, sg*o, 0) for d, o in ((-lip*.4, .000), (-lip*.35, .0022), (.0, .0042), (depth*.4, .0050), (depth, .0060))]); s.X.k.grid(P, mat, col=col); p = s.X.k.parts[-1]; p['N'] = p['N']*np.sign(p['N'][:, 1].mean()*sg); fix(p)
    def blend(s, D, flare=(.035, .025), top=.028, mat='soft', col=(.022,)*3, joint=True, sink=.0015):
        """grows the face out of the dash: rolled edge, hollow curve, thin shadow line where it meets the skin. flare = (passenger side, driver side)"""
        k, H = s.X.k, s.X.H; zb = float(D.L(np.array([0.]), np.array([.93]))[0, 2])+.012; dash = lambda y, z: D.on(D.front([(y, max(z, zb))]))[0][0]; E, G, F_ = [], [], []; ln = s.len
        def add(y, q, a, f): E.append(s.S(np.array([y]), np.array([q]))[0]); G.append((math.cos(a), math.sin(a))); F_.append(f)
        w0 = float(s.w(0)); qs = np.linspace(ln*.86, .004, 46); fl, fr_ = (flare[1], flare[0]) if H > 0 else (flare[0], flare[1])
        for q in qs: add(float(s.w(q)), q, 0., fl)
        for a in np.linspace(0, math.pi/2, 9)[1:-1]: add(w0, 0., a, fl+(top-fl)*ss(0, math.pi/2, a))
        for y in np.linspace(w0, -w0, 23): add(y, 0., math.pi/2, top)
        for a in np.linspace(math.pi/2, math.pi, 9)[1:-1]: add(-w0, 0., a, top+(fr_-top)*ss(math.pi/2, math.pi, a))
        for q in qs[::-1]: add(-float(s.w(q)), q, math.pi, fr_)
        E = np.array(E); T = []; fade = ss(zb-.01, zb+.07, E[:, 2])
        for e, (dy, dz), f, v in zip(E, G, F_, fade): t = dash(e[1]+dy*(.006+f*v), min(e[2]+dz*(.006+f), D.L(np.array([e[1]]), np.array([D.peak(e[1])]))[0, 2]-.002)); t[0] = max(t[0]+sink, e[0]+.010); t[1] = e[1]+dy*(.006+f*v); t[2] = max(e[2]+dz*(.006+f), t[2]) if dz < .3 else t[2]; t[2] = e[2] if e[2] < zb else t[2]; T.append(t)
        T = np.array(T); d = np.array([(0, a, b) for a, b in G])
        for _ in range(5): T[1:-1, 0] = (T[:-2, 0]+2*T[1:-1, 0]+T[2:, 0])/4
        T[:, 0] += (1-fade)*.10; b0 = E+d*.0052+A(.0052, 0, 0); c = np.stack([T[:, 0]-(T[:, 0]-b0[:, 0])*.06, b0[:, 1]+(T[:, 1]-b0[:, 1])*.10, b0[:, 2]+(T[:, 2]-b0[:, 2])*.10], 1)
        P = [E+A(.0012, 0, 0)-d*.0004, E+d*.0018+A(-.0002, 0, 0), E+d*.0040+A(.0016, 0, 0)]+[b0*(1-u)**2+c*2*u*(1-u)+T*u*u for u in np.linspace(0, 1, 13)]; k.grid(np.stack(P), mat, out=None, col=col); p = k.parts[-1]; o = (np.tile(d*.7+A(-.7, 0, 0), (len(P), 1))*p['N']).sum(1); p['N'] = p['N']*np.sign(o.mean()); fix(p)
        v = fade > .55
        if joint and v.sum() > 4: k.tube(T[v]-A(.0012, 0, 0), .0013, 'void', 6, col=(.0015,)*3)
    def face(s, q0, q1, holes, mat, col, r=.0014, depth=.006, step=.022, hd=None, hmat=None, inset=0.):
        qs = np.linspace(q0, q1, max(4, int((q1-q0)/.012))); o = [(-(s.w(q)-inset), q) for q in qs]+[(s.w(q)-inset, q) for q in qs[::-1]]; s.X.k.sheet(s.S, dens(np.array(o), .02), holes, mat, r, depth, step=(step, step*.7), hd=hd, col=col, hmat=hmat)
def m_vent(X, f, w, h, **q): vent(X.k, f.at(0, 0, -.003), w, h, max(3, int(h/.0115)), .0045, ring=False, **q)
def m_round(X, f, r, col=(.02,)*3, lip='satin', lcol=(.30,)*3, blades=5, ring=True):
    """eyeball outlet"""
    k = X.k
    if ring: k.lathe(f, [(r+.0075, -.002), (r+.0075, .0025), (r+.0050, .0055), (r+.0018, .0050), (r, .0010), (r-.002, -.020)], lip, 56, col=lcol, ang=60)
    a = np.linspace(0, 6.2832, 41); k.grid(np.stack([f(q*np.cos(a), q*np.sin(a), z) for q, z in ((r-.001, .001), (r-.003, -.030))]), 'void', col=(.006,)*3); inward(k.parts[-1], f(0, 0, -.015)); k.disc(f.at(0, 0, -.030), r-.002, 'void', 32, col=(.002,)*3); g = f.at(0, 0, -.007).tilt(.10)
    for i in range(blades): v = r*2*((i+.5)/blades-.5)*.97; w = math.sqrt(max(r*r-v*v, 1e-6))*1.93; k.box(g.at(0, v, 0).tilt(.35), w, .0022, .008, 'hard', .0008, col=col, edges='all', lo=1)
    k.box(g.at(0, 0, .001), .0045, r*1.9, .006, 'hard', .001, col=col, lo=1); k.lathe(g.at(0, 0, .006), [(.006, 0), (.006, .004), (.0045, .0055), (.00001, .006)], 'hard', 24, col=col)
def m_radio(X, f, w=.182, h=.052, style='din', col=(.012,)*3, brand='brand1'):
    k = X.k
    if style == 'din':
        k.sheet(lambda u, v: f(u, v, .0045), rr((0, 0), w, h, .0025, 4), [rr((.004, .006), w*.5, .017, .002, 3)], 'gloss', .0012, .010, dirn=-f.z, hdir=-f.z, hd=[.003], col=col); k.quad(f.at(.004, .006, .002), w*.5, .016, 'screen', 0, (.505, .11, .995, .197)); k.quad(f.at(.004, .006, .0038), w*.5, .0165, 'glass'); knob(k, f.at(-w*.385, .003, .0045), .0125, .015, cap='gloss', col=(.016,)*3, skirt=.002)
        for i in range(6): key(k, f.at(-w*.21+i*w*.085, -.0135, .0045), w*.077, .0068, f'r{i+1}', .0016, lh=.0040)
        for i, n in enumerate(('src', 'band', 'mute', 'disp')): key(k, f.at(w*.338+w*.09*(i % 2), .011-.0125*(i//2), .0045), w*.082, .0080, n, .0016, lh=.0036)
        label(k, f.at(.012, h*.40, .0045), brand, .0040)
    elif style == 'shaft':   # two knobs, five mechanical buttons, printed scale
        k.slab(f, rr((0, 0), w, h, .003, 4), .004, 'chrome', .0012, col=(.42,)*3); k.slab(f.at(0, 0, .003), rr((0, .002), w*.60, h*.80, .003, 4), .0035, 'gloss', .001, col=(.010,)*3); k.quad(f.at(0, h*.17, .0067), w*.55, h*.30, 'screen', 0, (.505, .11, .995, .197))
        for s in (-1, 1): knob(k, f.at(s*w*.40, 0, .004), .0125, .017, cap='alu', flute=36, col=(.014,)*3, skirt=.004, mark=False)
        for i in range(5): k.box(f.at((i-2)*w*.112, -h*.25, .0062), w*.10, h*.20, .006, 'chrome', .0012, col=(.45,)*3)
        label(k, f.at(-w*.24, h*.17, .0070), 'am', .0045); label(k, f.at(w*.24, h*.17, .0070), 'fm', .0045)
    elif style == 'tape':
        k.sheet(lambda u, v: f(u, v, .004), rr((0, 0), w, h, .002, 3), [rr((0, h*.12), w*.56, h*.30, .0015, 3)], 'hard', .001, .010, dirn=-f.z, hdir=-f.z, hd=[.012], col=col); k.box(f.at(0, h*.12, -.002), w*.55, h*.29, .004, 'hard', .0008, col=(.020,)*3); k.box(f.at(0, h*.20, .0022), w*.40, .0016, .0006, 'void', .0002, edges='none', col=(.002,)*3); k.quad(f.at(0, -h*.25, .0045), w*.44, h*.22, 'screen', 0, (.505, .11, .995, .197))
        for s in (-1, 1): knob(k, f.at(s*w*.40, 0, .004), .0110, .014, cap='satin', flute=30, col=(.014,)*3, skirt=.003); [k.box(f.at(s*w*(.315-i*.045), -h*.25, .004), w*.040, h*.17, .003, 'hard', .0006, col=(.022,)*3) for i in range(2)]
        label(k, f.at(0, h*.36, .0042), brand, .0036)
def m_knobs(X, f, w, n=3, r=.017, names=('fan', 'temp_up', 'ac_mode'), col=(.018,)*3, cap='hard', ring='satin', rcol=(.20,)*3, icons=True):
    k = X.k
    for i in range(n):
        g = f.at((i-(n-1)/2)*w/n, 0, 0); k.lathe(g, [(r+.006, -.001), (r+.006, .0018), (r+.004, .0030), (r+.0012, .0030), (r+.0012, 0)], ring, 48, col=rcol, ang=60); knob(k, g, r, .019, cap=cap, col=col, flute=0)
        if icons:
            for a in np.linspace(-2.2, 2.2, 8): k.box(g.at((r+.0105)*math.sin(a), (r+.0105)*math.cos(a), 0).rot(-a), .0010, .0036, .0003, 'print', .0001, edges='none', col=(.8,)*3) if 0 else k.box(g.at((r+.0095)*math.sin(a), (r+.0095)*math.cos(a), 0).rot(-a), .0009, .0030, .0003, 'satin', .0001, edges='none', col=(.65,)*3)
            label(k, g.at(0, -r-.0115, .0002), names[i % len(names)], .0062)
def m_sliders(X, f, w, h, n=2, col=(.014,)*3):
    k = X.k; k.slab(f, rr((0, 0), w, h, .003, 4), .003, 'gloss', .001, col=col)
    for i in range(n): v = h*((i+.5)/n-.5); k.box(f.at(0, v, .003), w*.80, .0030, .0004, 'void', .0001, edges='none', col=(.002,)*3); x = w*(.22 if i % 2 else -.25); k.box(f.at(x, v, .003), .011, h/n*.52, .010, 'hard', .0015, col=(.022,)*3); k.box(f.at(x, v, .0128), .0014, h/n*.46, .0005, 'satin', .0002, col=(.8,)*3, edges='none'); label(k, f.at(-w*.42, v, .0032), ('cool', 'fan')[i % 2], .0040); label(k, f.at(w*.43, v, .0032), ('hot', 'hi')[i % 2], .0040)
def m_climate(X, f, w=.168): k = X.k; k.quad(f.at(0, .009, -.0022), w, .0135, 'screen', 0, (.505, .02, .995, .098)); k.quad(f.at(0, .009, -.0005), w, .0135, 'glass'); [key(k, f.at((i-2.5)*w*.165, -.0095, 0), w*.152, .0085, n, lh=.0044) for i, n in enumerate(('ac_auto', 'ac_off', 'ac_mode', 'ac_front', 'ac_rear', 'ac_rec'))]
def toggle(k, F, guard=True, up=True, col=(.55,)*3, h=.018):
    """bat-handle switch with a wire guard each side"""
    k.lathe(F, [(.0068, -.001), (.0068, .0016), (.0050, .0024), (.0042, .0050), (.0030, .0056)], 'chrome', 20, col=(.4,)*3, ang=50); d = nrm(F.z*.88+F.y*(.48 if up else -.48)); P = np.stack([F.o+F.z*.004+d*t for t in np.linspace(0, h, 7)]); k.tube(P, np.interp(np.linspace(0, 1, 7), [0, .8, 1], [.0015, .0028, .0020]), 'chrome', 10, col=col)
    if guard:
        k.tube(fillet([F(.0125, -.010, -.001), F(.0125, -.010, .015), F(.0125, .010, .015), F(.0125, .010, -.001)], .006, 5, False), .0011, 'chrome', 6, col=(.12,)*3)
def pushbtn(k, F, r=.0105, col=(.5, .02, .02), ring='chrome', name=None, rcol=(.4,)*3, dome=.002): k.lathe(F, [(r+.0050, -.002), (r+.0050, .0025), (r+.0032, .0042), (r+.0008, .0040), (r+.0006, .001)], ring, 40, col=rcol, ang=50); k.lathe(F, [(r, 0), (r, .0032), (r*.92, .0042), (r*.5, .0042+dome*.6), (.00001, .0042+dome)], 'hard', 40, col=col, ang=60); label(k, F.at(0, 0, .0046+dome), name, r*.42) if name else None
def lidbtn(k, F, col=(.42, .012, .012)):
    """start button under a flip-up guard"""
    pushbtn(k, F, .0100, (.05,)*3, name='engine'); o = rr((0, 0), .034, .040, .006, 5); k.sheet(lambda u, v: F(u, v, .020-.10*(np.abs(v)/.02)**2*.03), o, [rr((0, .001), .017, .019, .004, 4)], 'gloss', .003, .015, dirn=-F.z, hdir=-F.z, hd=[.003], step=.012, col=col)
def bolts(k, F, pts, r=.0032, mat='chrome', col=(.35,)*3): [screw(k, F.at(*p), r, mat, col) for p in pts]
def hexo(c, r, ry=None, a0=0.): a = np.arange(6)*math.pi/3+a0; return np.stack([c[0]+r*np.cos(a), c[1]+(ry or r)*np.sin(a)], 1)

# ---------------------------------------------------------------- doors
def doors(X, x0, x1, zs=None, th=.062, arm=(.60, .075), armx=None, top=.016, mats=('vinyl', 'weave', 'vinyl'), cols=((.03,)*3, (.04,)*3, (.03,)*3), ins=None, stitch=None, lower=None, spk=('round', .30, .40), pocket=True, handle='lever', hx=None, hcol=(.4,)*3, pull='arch', win='switch', strip=None, bulge=.012, tilt=.0, seg=.032, waist=.0, winx=None, mirsw=True, dip=.0, extra=None, squeeze=(0, 0, 0)):
    """door cards for both sides, x0 front end, x1 rear end. arm=(height as a share of the card, depth). ins: polygon [(x01, z01)] with 0..1 across the card, measured on the panel above the arm rest"""
    k, C, H = X.k, X.C, X.H; zs = X.zf+.035 if zs is None else zs; sec = {}; xs = np.linspace(x0, x1, 11); ax = armx or (.12, .95)
    for x in xs:
        zb = X.belt(x); q = (x0-x)/(x0-x1); Hh = zb-zs; yT = X.yin(x, zb-.012)-top-.008; ym = min(X.yin(x, zs+Hh*.75)-th, X.yin(x, zs+Hh*.4)-th, yT-.006, X.yin(x, zs+Hh*.85)-.022)-tilt*(1-q)-squeeze[0]*float(ss(squeeze[1], squeeze[2], -x)); a = float(ss(0, ax[0]+1e-3, q)*(1-ss(ax[1]-.08, ax[1]+.02, q)) if ax[1] < .999 else ss(0, ax[0]+1e-3, q))*arm[1]; za = arm[0]+dip*(q-.5); Z = lambda f: zs+Hh*f
        sec[x] = [(yT+.012, Z(1.0), 0), (yT-.006, Z(.997), .006), (min(ym-bulge, X.yin(x, Z(.93))-.026, X.yin(x, Z(.965))-.022), Z(.93-waist*.2), .05), (ym+.010, Z(za+.155), .04), (ym+.010, Z(za+.022), .014), (ym-a+.006, Z(za), .018), (ym-a*.86+.010, Z(za-.075), .03), (ym+.012, Z(za-.16), .04), (ym+.016, Z(.17), .05), (ym-.004, Z(0), 0)]
    kx = sorted(sec); q3 = {x: [(float(np.median([sec[j][i][0] for j in kx[n-1:n+2]])), float(np.median([sec[j][i][1] for j in kx[n-1:n+2]])), sec[x][i][2]) for i in range(len(sec[x]))] for n, x in enumerate(kx) if 0 < n < len(kx)-1}; sec.update(q3)   # one odd reading of the body must not dent the card
    L = Loft(sec, 'x'); sc = (1, .80); XX = lambda q: x0+(x1-x0)*q; zz = lambda x, f: zs+(X.belt(x)-zs)*f; fz = lambda x, z: float(L.find(x, z, 1, 0, 1).reshape(-1)[0]); P2 = lambda q: np.array([(XX(a), fz(XX(a), zz(XX(a), b))) for a, b in q]); za = arm[0]
    ins = [(.22, .90), (.93, .92), (.93, za+.07), (.30, za+.07)] if ins is None else ins; hs = []; hd = []
    I_ = P2(dens(fillet(ins, .035, 7), .012)) if ins else None
    if I_ is not None: hs.append(I_); hd.append(.006)
    SP = None
    if spk: cx, cz = XX(spk[1]), zs+spk[2]*(X.belt(XX(spk[1]))-zs); r = spk[3] if len(spk) > 3 else .070; o_ = circ((cx, cz), r, 48) if spk[0] == 'round' else ccwf([(cx-r*1.3, cz-r), (cx+r*1.2, cz-r), (cx+r*1.3, cz+r*.4), (cx+r*.4, cz+r), (cx-r*1.1, cz+r*.6)], .035, 7, .012); SP = np.array([(a, fz(a, b)) for a, b in o_]); hs.append(SP); hd.append(.005)
    PK = None
    if pocket: PK = P2(dens(fillet([(.44, .30), (.90, .30), (.88, .10), (.46, .10)], .035, 6), .013)); hs.append(PK); hd.append(.030)
    us = np.arange(min(x0, x1)+seg/2, max(x0, x1), seg); vs = np.linspace(.012, .988, 40)
    for sd in (1, -1):
        S = lambda u, v, sd=sd: L(u, v)*A(1, sd, 1); fn = sd > 0; drv = sd == H; k.sheet(S, dens(A((min(x0, x1), 0), (max(x0, x1), 0), (max(x0, x1), 1), (min(x0, x1), 1)), .03), hs, mats[0], .003, .010, us=us, vs=vs, scale=sc, hd=hd, hr=[.003]*len(hs), flipn=fn, col=cols[0])
        def at(x, z, off=0.): u = np.array([[x, fz(x, z)]]); p, n = k.on(S, u, off, sc, fn); return p[0], n[0]
        def F_(x, z, off=0.): p, n = at(x, z, off); f = facing(Fr(p, (1, 0, 0), (0, 0, 1)), n); return f, (1 if f.x[0] > 0 else -1)
        if I_ is not None:
            k.sheet(S, grow(ccw(I_*sc), -.0036)/sc, [], mats[1], .004, .004, us=us, vs=vs, scale=sc, off=.0016, flipn=fn, col=cols[1])
            if stitch: pp, n = k.on(S, grow(ccw(I_*sc), .007)/sc, .0002, sc, fn); k.stitch(pp, n, .0056, .004, .00048, closed=True, col=stitch)
        if SP is not None: k.sheet(S, grow(ccw(SP*sc), -.003)/sc, [], 'grille', .002, .004, step=(.02, .02), scale=sc, off=.003, flipn=fn, col=(.012,)*3)
        if PK is not None: k.sheet(lambda u, v: S(u, v)+A(0, sd*.028, 0), PK, [], 'void', .001, 0, edges='none', flipn=fn, col=(.006,)*3)
        if strip:
            for z_, w_, m_, c_ in strip: q = [(x, zz(x, z_)) for x in np.linspace(x0-.02, x1+.02, 40)]; pp, n = k.on(S, np.array([(x, fz(x, z)) for x, z in q]), .0008, sc, fn); k.sweep(pp, fillet([(-w_/2, -.0015), (w_/2, -.0015), (w_/2*.8, .0024), (-w_/2*.8, .0024)], .0008, 3), m_, up=n, col=c_)
        hx_ = XX(.24) if hx is None else XX(hx[0]); hz_ = zz(hx_, za+.19 if hx is None else hx[1])
        if handle == 'lever': g, u_ = F_(hx_, hz_, -.001); k.sheet(lambda u, v, g=g: g(u, v, .003), rr((0, 0), .112, .046, .014, 7), [rr((0, 0), .100, .034, .010, 6)], 'hard', .0015, .003, dirn=-g.z, hdir=-g.z, hd=[.020], col=(.014,)*3); k.quad(g, .104, .038, 'void', -.012, col=(.004,)*3); lv = curve([(.036*u_, 0, -.008), (.0, .001, .0015), (-.036*u_, .0015, .0055)], 12); k.sweep(g(lv[:, 0], lv[:, 1], lv[:, 2]), rr((0, 0), .0035, .022, .0015, 3), 'chrome', up=g.y, col=hcol)
        elif handle == 'small': g, u_ = F_(hx_, hz_); k.lathe(g, [(.017, -.001), (.017, .003), (.013, .006), (.008, .012), (.00001, .0125)], 'chrome', 36, col=hcol); lv = curve([(0, 0, .010), (-.03*u_, -.002, .014), (-.075*u_, -.006, .012)], 10); k.sweep(g(lv[:, 0], lv[:, 1], lv[:, 2]), rr((0, 0), .005, .013, .002, 4), 'chrome', up=g.y, col=hcol, size=np.stack([np.ones(10), np.linspace(1.1, .75, 10)], 1))
        elif handle == 'cable': g, u_ = F_(hx_, hz_); k.box(g, .030, .018, .006, 'satin', .001, col=(.03,)*3); k.tube(curve([g(0, 0, .005), g(-.05*u_, -.006, .016), g(-.115*u_, -.012, .012), g(-.16*u_, -.012, .003)], 16), .0026, 'webbing', 6, col=cols[1]); k.box(g.at(-.16*u_, -.012), .018, .014, .005, 'satin', .001, col=(.03,)*3)
        elif handle == 'hex': g, u_ = F_(hx_, hz_); o = fillet([(-.055, -.004), (-.030, -.024), (.040, -.024), (.058, .004), (.036, .024), (-.034, .024)], .003, 3); k.sheet(lambda u, v, g=g: g(u, v, .004), o, [grow(ccw(o), -.0065)], 'satin', .0015, .004, dirn=-g.z, hdir=-g.z, hd=[.018], col=(.05,)*3); k.sheet(lambda u, v, g=g: g(u, v, -.010), grow(ccw(o), -.004), [], 'void', .001, 0, edges='none', col=(.004,)*3); k.slab(g.at(-.006*u_, 0, -.006), grow(ccw(np.asarray(o)*[.72, .60]), -.001), .010, 'chrome', .002, col=hcol)
        px = XX(.42); pz = zz(px, za)
        if pull == 'arch':
            Q = [(XX(.36), za+.02, -.012), (XX(.355), za+.035, .014), (XX(.31), za+.09, .036), (XX(.27), za+.17, .040), (XX(.265), za+.25, .034), (XX(.285), za+.30, .012), (XX(.29), za+.315, -.012)]; q = [at(x, zz(x, min(f, .955)), o) for x, f, o in Q]; c_ = curve([a for a, _ in q], 26); k.tube(c_, np.interp(np.linspace(0, 1, 26), [0, .12, .5, .88, 1], [.017, .0125, .0118, .0125, .016]), 'leather', 14, up=q[3][1], r2=1.25, col=(.014,)*3, caps=False)
        elif pull == 'strap':
            a, b = at(XX(.36), zz(XX(.36), za+.13), .003), at(XX(.66), zz(XX(.66), za+.14), .003); m = (a[0]+b[0])/2+a[1]*.030-UP*.012; k.sweep(curve([a[0], m, b[0]], 20), rr((0, 0), .030, .0050, .002, 3), 'leather', up=a[1], col=cols[2]); [k.lathe(facing(Fr(p+n*.002, (1, 0, 0), (0, 0, 1)), n), [(.010, 0), (.010, .004), (.007, .006), (.00001, .0065)], 'chrome', 24, col=(.5,)*3) for p, n in (a, b)]
        elif pull == 'bar':
            q = [at(XX(a), zz(XX(a), f), o) for a, f, o in ((.34, za+.10, .000), (.345, za+.10, .030), (.45, za+.115, .036), (.58, za+.115, .036), (.68, za+.10, .030), (.685, za+.10, .000))]; k.tube(curve([p for p, _ in q], 24), .0095, 'satin' if stitch else 'chrome', 14, up=q[2][1], r2=1.5, col=(.05,)*3)
        if arm[1] > .03:
            xw_ = XX(.46) if winx is None else XX(winx); p, n = at(xw_, zz(xw_, za-.004)); g = facing(Fr((xw_, sd*(L(np.array([xw_]), np.array([fz(xw_, zz(xw_, za+.004))]))[0, 1]+arm[1]*.40), L(np.array([xw_]), np.array([fz(xw_, zz(xw_, za-.004))-.05]))[0, 2]*0+zz(xw_, za)+.0065), (0, sd, 0), (1, 0, 0)), (0, 0, 1))
            if win == 'switch':
                W_ = .120 if drv else .066; k.slab(g, rr((0, 0), .042, W_, .010, 6), .0035, 'gloss', .0012, col=(.014,)*3)
                for a, b, nm in ([(-.0098, .030, 'win'), (.0098, .030, 'win')] if drv else [(0, 0, 'win')]): rocker(k, g.at(a, b, .0035), .0165, .027, nm)
                if drv and mirsw: k.lathe(g.at(0, -.026, .0035), [(.0145, 0), (.0145, .0012), (.0125, .0022), (.0100, .0022), (.0090, .0065), (.0070, .0080), (.00001, .0084)], 'hard', 36, col=(.018,)*3, ang=50); label(k, g.at(0, -.026, .0121), 'mir_lr', .007)
        if win == 'crank':
            xc = XX(.40) if winx is None else XX(winx); g, u_ = F_(xc, zz(xc, max(.20, za-.24))); k.lathe(g, [(.026, -.002), (.026, .003), (.020, .006), (.011, .010), (.011, .022), (.008, .024), (.00001, .024)], 'chrome', 40, col=(.5,)*3, ang=50); k.sweep(np.stack([g(0, 0, .020), g(-.04*u_, .025, .026), g(-.085*u_, .050, .028)]), rr((0, 0), .013, .005, .002, 3), 'chrome', up=g.z, col=(.5,)*3); k.lathe(g.at(-.085*u_, .050, .028), [(.0085, 0), (.0110, .006), (.0115, .018), (.0095, .026), (.00001, .027)], 'hard', 28, col=(.012,)*3, ang=70)
        if extra: extra(sd, S, at, F_, XX, zz)
    # sills
    for sd in (1, -1): xm, wl = (x0+x1)/2, abs(x0-x1)*.94; ys_ = min(X.yin(xm, zs)-th-.030, .75); g = facing(Fr((xm, sd*ys_, zs+.030), (1, 0, 0), (0, 1, 0)), (0, 0, 1)); k.slab(g, rr((0, 0), wl, .070, .008, 4), .003, 'hard', .001, col=(.014,)*3); k.slab(g.at(0, 0, .003), rr((0, 0), wl*.46, .044, .004, 4), .0016, 'alu', .0006, col=(.42,)*3)
    return L
def quarters(X, x0, x1, zs, w1, z1=None, mat='vinyl', col=(.03,)*3, grille=None, th=.055, top=.022):
    """trim behind the doors down to the rear bulkhead; w1 = half width at the rear end"""
    k = X.k; sec = {}
    for x in np.linspace(x0, x1, 6): zb = X.belt(x) if z1 is None else z1; q = (x0-x)/(x0-x1); w = min(X.yin(x, zs+(zb-zs)*.6)-th, (1-q)*9+w1*q if q > .999 else 9, X.yin(x0, zs+.3)-th+(w1-X.yin(x0, zs+.3)+th)*q); wt = X.yin(x, zb-.01)-top; sec[x] = [(wt+.012, zb, 0), (wt-.006, zb-.003, .008), (min(w, wt, X.yin(x, zb-(zb-zs)*.10)-top-.008)-.004, zb-(zb-zs)*.10, .05), (min(w, X.yin(x, zs+(zb-zs)*.75)-.026)-.004, zs+(zb-zs)*.6, .05), (w, zs+(zb-zs)*.3, .05), (w, zs, 0)]
    L = Loft(sec, 'x')
    for sd in (1, -1): S = lambda u, v, sd=sd: L(u, v)*A(1, sd, 1); k.sheet(S, dens(A((x1, 0), (x0-.001, 0), (x0-.001, 1), (x1, 1)), .04), [], mat, .003, .01, us=np.arange(x1+.02, x0, .035), vs=np.linspace(.02, .98, 22), scale=(1, .7), flipn=sd > 0, col=col)

# ---------------------------------------------------------------- shell of the room
def room(X, xe, xfw=None, zt=None, tw=.12, sill=None, ys=.665, xb=None, lcol=(.13, .128, .124), pcol=(.026,)*3, roofmat='liner', pmat='vinyl', carpet=(.020, .020, .023), zback=None, zsplit=None, marg=.004, mats=True, xr=None, mcol=(.012,)*3, medge=(.10, .10, .11), liner=True, kick=.60, zlow=None, matx=.40, side=None, ztop=None):
    """carpet tub, mats, headliner and pillars, kick panels, light traps"""
    k, C, zf = X.k, X.C, X.zf; xfw = X.xw(0)-.055 if xfw is None else xfw; zt = zf+.18 if zt is None else zt; sill = zf+.11 if sill is None else sill; xb = xe-.6 if xb is None else xb; top = X.zw(0)
    CS.tub(k, X.B, zf, zt, tw, xe, sill, ys, xfw, carpet, ztoe=min(top-.16, zf+.42) if ztop is None else ztop-.16, zback=zback)
    if liner: pillarA(X, pmat, pcol)
    if mats:
        for y in (X.Y0, -X.Y0): F = facing(Fr((matx, y, zf+.004), (0, -1, 0), (1, 0, 0)), (0, 0, 1)); wd = min(.205, ys-abs(y)-.02, abs(y)-tw-.02); CS.mat_(k, F, 0, 0, cut=[(-wd, -.40), (wd, -.40), (wd+.01, .10), (wd*.6, .19), (-wd*.6, .19), (-wd-.01, .10)], r=.045, col=mcol, edge=medge)
    zl = min(X.belt(x) for x in np.linspace(xe, xfw-.1, 8))-.03 if zlow is None else zlow
    if liner: CS.liner(k, X.B.coarse, X.c, col=lcol, pcol=pcol, roofmat=roofmat, pmat=pmat, xb=xb, zlow=zl, xf=min(xfw, X.xw(0)-.055)+.02, marg=marg, zsplit=zsplit or (lambda A_: (lambda r: np.where(r < zl+.14, 9., r))(C.roof_out(A_[:, 0], np.zeros(len(A_)))-.10))   # roof cloth stays on the roof, the cowl corners are dark trim
        )
    sd_ = max(ys+.09, max(X.yin(x, z) for x in np.linspace(xe, .5, 6) for z in (.45, .6, .7))-.016) if side is None else side; zc = min(X.zw(0), X.belt(0))-.02 if ztop is None else ztop
    for s in (1, -1):
        KP = lambda u, v, s=s: np.stack([u, s*(np.minimum(np.interp(u, [kick-.05, kick+.12, xfw+.05], [ys+.065, ys+.055, ys-.01]), sd_)-.012*np.sin(np.clip((v-zf)/.6, 0, 1)*3.1)), v], -1); k.sheet(KP, dens(A((kick-.05, zf-.02), (xfw+.05, zf-.02), (xfw+.05, zc), (kick-.05, zc)), .05), [], 'hard', .002, .01, step=.05, flipn=s > 0, dirn=(0, s, 0), col=(.024,)*3)
        k.sheet(lambda u, v, s=s: np.stack([u, np.full(np.shape(u), s*(sd_+.012)), v], -1), A((xr or xe-.05, zf-.03), (xfw+.05, zf-.03), (xfw+.05, zc), (xr or xe-.05, zc)), [], 'void', .001, 0, edges='none', two=True)
    k.sheet(lambda u, v: np.stack([u, v, np.full(np.shape(u), zf-.022)], -1), A((xr or xe-.4, -sd_-.02), (xfw+.05, -sd_-.02), (xfw+.05, sd_+.02), (xr or xe-.4, sd_+.02)), [], 'void', .001, 0, edges='none', two=True); k.sheet(lambda u, v: np.stack([np.full(np.shape(u), xfw+.045), u, v], -1), A((-sd_-.02, zf-.03), (sd_+.02, zf-.03), (sd_+.02, zc+.03), (-sd_-.02, zc+.03)), [], 'void', .001, 0, edges='none', two=True)
def rearwall(X, x, z1, w, z0=None, mat='vinyl', col=(.03,)*3, lean=.10, pads=3, stitch=None, w1=None, pmat=None, pcol=None, cut=None):
    """padded bulkhead behind the seats: raised panels between seams, optional window [(y, z)...]"""
    k = X.k; z0 = X.zf if z0 is None else z0; w1 = w1 or w*.86; S = lambda y, z: np.stack([x-lean*(z-z0), y, z], -1); o = dens(fillet([(-w, z0), (w, z0), (w, z0+(z1-z0)*.6), (w1, z1), (-w1, z1), (-w, z0+(z1-z0)*.6)], [.01, .01, .06, .05, .05, .06], 6), .03); H = [ccw(np.asarray(cut, float))] if cut is not None else []; k.sheet(S, o, H, mat, .006, .02, step=.05, flipn=False, dirn=(1, 0, 0) if 0 else (-1, 0, 0), col=col)
    if pads:
        zt = min(q[1] for q in cut)-.03 if cut is not None else z1-.05
        for i in range(pads): a, b = -w*.93+i*w*1.86/pads+.008, -w*.93+(i+1)*w*1.86/pads-.008; q = dens(rr(((a+b)/2, (z0+.18+zt)/2), b-a, zt-z0-.18, .035, 6), .02); P = lambda y, z, a=a, b=b: S(y, z)+(.004+.012*(np.clip(np.minimum(np.minimum(y-a, b-y), np.minimum(z-z0-.18, zt-z))/.04, 0, 1)**.6))[..., None]*A(1, 0, 0); k.sheet(P, q, [], pmat or mat, .004, .004, step=.018, flipn=False, dirn=(-1, 0, 0), col=pcol or col); pp, n = k.on(P, grow(ccw(q), -.008)); (k.stitch(pp, n*np.sign(n[:, :1]), .006, .0042, .0005, closed=True, col=stitch) if stitch else 0)
def shelf(X, x0, x1, z, w0, w1, mat='carpet', col=(.018,)*3, spk=True, rise=.0):
    k = X.k; S = lambda x, y: np.stack([x, y, z+rise*(x0-x)/(x0-x1)], -1); o = dens(fillet([(x0, w0), (x1, w1), (x1, -w1), (x0, -w0)], .03, 5), .03); xm = (x0+x1)/2; sp = [dens(rr((xm, s*w1*.62), min(.14, (x0-x1)*.6), .20, .04, 7), .012) for s in (1, -1)] if spk else []; k.sheet(S, o, sp, mat, .003, .012, step=.06, col=col, dirn=(0, 0, -1)); [k.sheet(S, grow(ccw(q), -.002), [], 'grille', .003, .003, step=.03, off=.005, col=(.012,)*3) for q in sp]
def mirrorkit(X, x, drop=.085, w=.215, h=.058, stem=.055, rear=None, glued=True):
    k = X.k; p = X.roof(.0)(np.array([x]), np.array([0.]))[0]; mo = (x, 0, p[2]-drop); zr = X.eye[2]-.02+.10 if rear is None else rear; my, ml = aim(mo, X.eye, (x-1.4, 0, zr)); q = X.roof(.010)(np.array([x+stem]), np.array([0.]))[0]; mirror_in(k, mo, w, h, yaw=my, pitch=-ml, stem=tuple(q))
def lamp(X, x, w=.11, d=.07, col=(.10,)*3, lens=(.62, .62, .58), y=0.): k = X.k; S = X.roof(.0285); p = S(np.array([x]), np.array([y]))[0]; g = facing(Fr(p, (0, -1, 0), nrm(S(np.array([x+.015]), np.array([y]))[0]-p)), (0, 0, -1)); k.slab(g, rr((0, 0), w, d, .012, 6), .010, 'hard', .003, [rr((0, 0), w*.78, d*.62, .006, 5)], col=col); k.slab(g, rr((0, 0), w*.77, d*.60, .006, 5), .0085, 'satin', .001, crown=.001, col=lens)
def visors(X, x0, x1, y0=.115, y1=.45, col=(.115, .113, .110), mat='vinyl', drop=.0125, **q):
    """folded flat under the lining and kept short, well behind the head of the screen, so the driver sees over the bonnet"""
    x0, x1 = sorted((x0, x1)); h = X.c['ws'][1]-.070; x1 = min(x1, h); x0 = max(min(x0, x1-.080), x1-.100); [visor(X.k, X.roof(), *sorted((s*y0, s*y1)), x0, x1, th=.011, drop=drop, col=col, mat=mat, outer=s, **q) for s in (1, -1)]
def belts3(X, x, z, seatx, col=(.022,)*3, yo=.028, ztop=None, foot=-.05):
    """inertia reel belts on the B pillar: guide ring, shoulder web, tongue parked at the pillar"""
    k = X.k
    for s in (1, -1): yb = X.yin(x, z)-yo; a = A(x, s*yb, z); f = facing(Fr(a, (1, 0, 0), (0, 0, 1)), (0, -s, 0)); k.slab(f, rr((0, 0), .040, .080, .016, 6), .010, 'hard', .003, col=(.04,)*3); k.sheet(lambda u, v, f=f: f(u, v, .018), rr((0, -.012), .070, .032, .008, 5), [rr((0, -.012), .052, .008, .003, 4)], 'chrome', .0014, .004, dirn=-f.z, hdir=-f.z, col=(.30,)*3); lo = A(x+foot, s*min(X.yin(x+foot, X.zf+.3)-.085, .74), X.zf+.10); web(k, [a+A(0, -s*.018, -.014), a*.6+lo*.4+A(.03, -s*.012, 0), lo], (.1, -s, 0), col); web(k, [a+A(0, -s*.020, -.010), a*.62+lo*.38+A(.050, -s*.026, 0), lo+A(.09, -s*.030, .06)], (.25, -s, 0), col); buckle(k, Fr((X.eye[0]+.090, s*(abs(X.Y0)-.266), X.zf+.235), (s, 0, 0), (0, s, 0)))
def extinguisher(k, F, L=.30, r=.050, col=(.45, .010, .012)):
    """F: z along the bottle"""
    k.lathe(F, [(.00001, 0), (r*.7, .002), (r, .014), (r, L*.80), (r*.86, L*.87), (r*.45, L*.92), (r*.32, L*.93), (r*.32, L*.97)], 'paint', 44, col=col, ang=70); k.lathe(F.at(0, 0, L*.97), [(.014, 0), (.014, .018), (.009, .022), (.00001, .022)], 'chrome', 24, col=(.4,)*3); k.box(F.at(.012, 0, L*1.02), .052, .012, .008, 'satin', .002, col=(.03,)*3); [k.lathe(F.at(0, 0, L*q), [(r+.0002, 0), (r+.0032, .001), (r+.0032, .019), (r+.0002, .020)], 'alu', 44, col=(.3,)*3) for q in (.16, .62)]; k.slab(Fr(F(0, r*.985, L*.42), F.x, F.z) if 0 else Fr(F(0, -r*1.004, L*.42), F.x, F.z), rr((0, 0), r*.9, L*.20, .003, 3), .0004, 'hard', .0002, col=(.6,)*3, edges='none')
def cage(X, tubes, r=.020, mat='paint', col=(.10,)*3, pads=(), padcol=(.014,)*3, feet=(), gus=True):
    """tubes: lists of 3D points with smooth bends"""
    k = X.k
    for q in tubes: P = np.asarray(q[0] if isinstance(q, tuple) else q, float); rd = q[1] if isinstance(q, tuple) else r; C_ = fillet(P, .10, 9, False) if len(P) > 2 else P; C_ = np.concatenate([dens_open(C_, .06)]); k.tube(C_, rd, mat, 18, col=col, up=(.3, .1, .9))
    for a, b in pads: a, b = A(*a), A(*b); P = np.linspace(a, b, 12); k.tube(P, np.interp(np.linspace(0, 1, 12), [0, .04, .96, 1], [r*1.25, r*1.75, r*1.75, r*1.25]), 'vinyl', 18, col=padcol, up=(.3, .1, .9)); [k.tube(P[i:i+1]+np.linspace(-.004, .004, 3)[:, None]*nrm(b-a), r*1.79, 'webbing', 18, col=(.03,)*3, up=(.3, .1, .9)) for i in (3, 8)]
    for p, n in feet: f = Fr(p, nrm(np.cross(n, (.2, 1, .1))), np.cross(n, nrm(np.cross(n, (.2, 1, .1))))); f = facing(f, n); k.slab(f, rr((0, 0), .10, .10, .012, 5), .004, mat, .001, col=col); bolts(k, f.at(0, 0, .004), [(a*.036, b*.036) for a in (1, -1) for b in (1, -1)], .006)
def dens_open(P, d):
    o = []
    for a, b in zip(P[:-1], P[1:]): n = max(1, int(np.ceil(np.linalg.norm(b-a)/d))); o.append(a+(b-a)*np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.concatenate(o+[P[-1:]])

# ---------------------------------------------------------------- seats fitted to the driver's hip point
def bend(prof, a, piv=(-.128, .272), drop=0., squash=1.):
    """tips the backrest of a profile by a (rad) about the crook and lowers the cushion"""
    o = []
    for x, z in prof:
        if x <= piv[0]+1e-6: dx, dz = x-piv[0], (z-piv[1])*squash; x, z = piv[0]+dx*math.cos(a)-dz*math.sin(a), piv[1]+dz*math.cos(a)+dx*math.sin(a)
        o.append((x, z-drop*(1 if z > .2 else max(0, (z-.10)/.10))))
    return o
COMFORT = dict(prof=[(.335, .165), (.352, .215), (.330, .262), (.262, .280), (.150, .266), (.020, .244), (-.075, .240), (-.128, .268), (-.158, .350), (-.186, .460), (-.212, .575), (-.238, .680), (-.255, .735), (-.262, .755), (-.268, .800), (-.284, .880), (-.312, .915), (-.348, .905)],
    W=[(0., .165, 0, .205, .002, .240, -.004, .256, -.035, .03), (.13, .165, 0, .215, .006, .248, .004, .262, -.035, .03), (.22, .165, 0, .215, .022, .250, .022, .266, -.06, .035), (.36, .165, 0, .215, .034, .252, .030, .272, -.075, .04), (.47, .160, 0, .208, .038, .248, .034, .270, -.07, .04), (.56, .150, 0, .198, .046, .240, .042, .262, -.06, .04), (.66, .150, 0, .196, .040, .236, .036, .258, -.06, .04), (.725, .140, 0, .180, .022, .214, .016, .234, -.05, .035), (.765, .105, 0, .140, .006, .165, .002, .180, -.05, .03), (.795, .092, 0, .120, .003, .142, .000, .156, -.05, .03), (.83, .100, 0, .126, .005, .146, .002, .160, -.05, .03), (.90, .100, 0, .126, .004, .146, .001, .160, -.05, .03), (.95, .094, 0, .118, .002, .138, -.003, .150, -.05, .03), (1., .085, -.002, .108, -.004, .124, -.012, .138, -.05, .03)])
SHELL = dict(prof=[(.345, .130), (.366, .190), (.348, .240), (.275, .262), (.150, .240), (.020, .206), (-.075, .206), (-.135, .250), (-.170, .345), (-.205, .470), (-.245, .600), (-.283, .705), (-.312, .800), (-.336, .875), (-.362, .905), (-.394, .902)],
    W=[(0., .140, 0, .190, .010, .238, .006, .254, -.03, .03), (.13, .140, 0, .195, .030, .244, .034, .258, -.03, .03), (.22, .135, 0, .195, .080, .244, .090, .260, -.05, .035), (.36, .130, 0, .192, .120, .246, .126, .268, -.07, .04), (.47, .128, 0, .186, .130, .244, .134, .270, -.07, .04), (.56, .120, 0, .176, .128, .232, .134, .262, -.05, .04), (.66, .125, 0, .186, .110, .240, .120, .270, -.05, .04), (.745, .130, 0, .190, .085, .240, .104, .272, -.045, .035), (.795, .115, 0, .168, .060, .216, .078, .246, -.045, .032), (.835, .100, 0, .146, .040, .190, .052, .216, -.045, .03), (.870, .090, 0, .128, .030, .168, .040, .190, -.045, .03), (.905, .084, 0, .118, .024, .152, .030, .172, -.045, .03), (.94, .080, 0, .110, .018, .138, .020, .156, -.045, .03), (.965, .075, -.001, .102, .008, .128, .004, .142, -.045, .03), (1., .070, -.002, .092, -.002, .110, -.010, .125, -.045, .03)])
# upholstered seat with a square shoulder and a loose headrest on two posts
SEDAN = dict(prof=[(.330, .160), (.350, .212), (.328, .260), (.262, .280), (.150, .264), (.020, .240), (-.075, .238), (-.128, .270), (-.158, .355), (-.186, .465), (-.212, .575), (-.234, .665), (-.246, .720), (-.258, .752), (-.280, .770), (-.312, .766)],
    W=[(0., .160, 0, .205, .002, .240, -.002, .256, -.035, .03), (.14, .160, 0, .212, .012, .248, .012, .264, -.04, .03), (.24, .158, 0, .212, .036, .250, .038, .268, -.06, .035), (.40, .155, 0, .210, .052, .252, .050, .272, -.075, .04), (.52, .150, 0, .204, .058, .248, .056, .270, -.07, .04), (.62, .142, 0, .194, .066, .238, .066, .260, -.06, .04), (.74, .145, 0, .196, .056, .238, .058, .262, -.06, .04), (.84, .150, 0, .200, .036, .236, .038, .258, -.05, .035), (.90, .150, 0, .196, .018, .228, .016, .248, -.05, .03), (.95, .148, 0, .188, .006, .216, .002, .236, -.05, .03), (1., .140, -.002, .178, -.006, .204, -.014, .222, -.05, .03)], head=dict(w=.265, h=.155, d=.080, up=.112, r=.040), crook=.505, top=.925, quilt=(.08, .16, .24))
def headrest(k, p, a, w=.26, h=.15, d=.08, up=.11, r=.04, mat='fabric', col=(.03,)*3, hole=False, imat=None, ins=None, st=None):
    """p: top of the backrest; a: lean"""
    U = A(-math.sin(a), 0, math.cos(a)); F = Fr(A(*p)+U*up, (0, -1, 0), U); F = facing(F, (1, 0, 0)); [k.tube([A(*p)-U*.03+A(0, s*.055, 0), A(*p)+U*(up-h*.3)+A(0, s*.055, 0)], .0058, 'chrome', 12, col=(.35,)*3) for s in (1, -1)]
    k.slab(F.at(0, 0, -d*.55), dens(rr((0, 0), w, h, r, 8), .012), d, mat, min(.026, d*.34, r*.62), [rr((0, .004), w*.50, h*.36, .016, 6)] if hole else [], crown=.008, seg=5, step=.03, col=col, back=True)
    if imat: S = lambda u, v: F(u, v, d*.45+.0072*np.clip(1-(2*np.abs(u)/w)**2, 0, 1)*np.clip(1-(2*np.abs(v)/h)**2, 0, 1)+.0012); o = dens(rr((0, 0), w*.68, h*.68, r*.6, 6), .012); k.sheet(S, o, [], imat, .003, .004, step=.02, dirn=-F.z, col=ins or col); pp, n = k.on(S, grow(ccw(o), .004)); k.stitch(pp, n*np.sign((n@F.z))[:, None], .006, .0042, .0005, closed=True, col=st or col)
def seats(X, lean=.20, spec=BUCKET, ed=.05, psgr=True, squash=1., harness=None, driver=True, sy=None, gap=.234, pback=.05, **q):
    """both front seats round the hip point the driver figure uses; `lean` is META['lean']"""
    e = X.eye; hz = e[2]-math.cos(lean)*.67; hx = e[0]+.088+math.sin(lean)*.67; dz = max(0., (X.zf+gap-(hz-.0)+0.) if X.zf+gap > hz else 0.); z0 = max(X.zf+.006, hz-gap); hd = spec.get('head'); q = {**{a: spec[a] for a in ('crook', 'top', 'quilt') if a in spec}, **q}; hq = q.pop('head', {}); sp = dict(spec, prof=bend(spec['prof'], lean-.20+.02, drop=dz, squash=squash)); o = []
    for y, dx in ((X.Y0, 0.), (-X.Y0, -pback)):
        if y != X.Y0 and not psgr: continue
        o.append(seat(X.k, (hx-.051+dx, y if sy is None else math.copysign(sy, y), z0), sp, harness=harness if y == X.Y0 else (harness if q.get('both') else None), **{a: b for a, b in q.items() if a != 'both'}))
        if hd: s = o[-1]; p = s.P[int(len(s.P)*.955)]; headrest(X.k, (s.o[0]+p[0]-.030, s.o[1], s.o[2]+p[1]-.004), lean-.02, mat=q.get('fab', 'fabric'), col=q.get('col', (.03,)*3), **{**hd, **hq})
    return o

# ---------------------------------------------------------------- more steering wheels
def wheel_air(k, F, R=.182, boss=None, spokes=((0, .070, .040), (180, .070, .040), (-90, .060, .045)), dish=.030, flat=0., rmat='leather', rcol=(.020,)*3, st=None, a=.0150, b=.0170, emblem=None, pad='soft', pcol=(.022,)*3, crown=.012, insert=None, icol=(.35,)*3, buttons=(), paddles=None, bev=.010, esize=.040, grips=True, two=None):
    """wheel with a moulded centre: boss outline (u, v), spokes (angle, width at boss, at rim)"""
    k.node = 'wheel'; rim(k, F, R, a, b, seams=[math.radians(s+d) for s, *_ in spokes for d in (-13, 13)] if rmat != 'hard' else (), mat=rmat, col=rcol, st=st or tuple(x*1.6 for x in rcol), flat=flat, grips=grips)
    boss = rr((0, -.004), .150, .118, .030, 7) if boss is None else np.asarray(boss, float); o = ccw(dens(boss, .010)); c = (o.min(0)+o.max(0))/2; Rb = np.abs(o-c).max(0); h0 = -dish+.018
    edge = lambda q: np.interp(q, np.sort(np.arctan2(o[:, 1], o[:, 0])), np.hypot(o[:, 0], o[:, 1])[np.argsort(np.arctan2(o[:, 1], o[:, 0]))])
    for an, w0, w1 in spokes:
        t = math.radians(an); f = F.rot(t); q = math.atan2(math.sin(t), math.cos(t)); r0 = float(edge(q))-.016; r1 = R*(1-flat*(1 if abs(an+90) < 5 else 0))-.004; zz = lambda u: (h0-.010)*(1-ss(r0, r1-.004, u)); s_ = ccw(dens(fillet([(r0, -w0/2), (r0+(r1-r0)*.35, -w0*.45), (r1-.022, -w1/2), (r1, -w1*.72), (r1, w1*.72), (r1-.022, w1/2), (r0+(r1-r0)*.35, w0*.45), (r0, w0/2)], [0, .03, .02, .002, .002, .02, .03, 0], 5), .010))
        k.sheet(lambda u, v, f=f: f(u, v, zz(u)-.35*v*v/w0), s_, [], pad, .006, .010, step=.014, seg=3, dirn=-F.z, col=pcol); k.sheet(lambda u, v, f=f: f(u, v, zz(u)-.018), s_, [], 'hard', .001, 0, step=.03, edges='none', flipn=True, col=(.012,)*3)
        if insert and abs(an+90) > 5: i_ = ccw(dens(fillet([(r0+.018, -w0*.30), (r1-.030, -w1*.28), (r1-.030, w1*.28), (r0+.018, w0*.30)], .008, 5), .010)); k.sheet(lambda u, v, f=f: f(u, v, zz(u)-.35*v*v/w0), i_, [], insert, .001, .004, step=.012, off=.0016, dirn=-F.z, col=icol)
        elif insert: i_ = ccw(dens(fillet([(r0+.016, -w0*.25), (r1-.020, -w1*.26), (r1-.020, w1*.26), (r0+.016, w0*.25)], .006, 5), .010)); k.sheet(lambda u, v, f=f: f(u, v, zz(u)-.35*v*v/w0), i_, [], insert, .001, .004, step=.012, off=.0016, dirn=-F.z, col=icol)
    f = F.at(0, 0, h0); S = lambda u, v: f(u, v, crown*(1-.5*np.clip(np.abs((u-c[0])/Rb[0]), 0, 1)**2.6-.5*np.clip(np.abs((v-c[1])/Rb[1]), 0, 1)**2.6)); k.sheet(S, grow(o, -bev*.9), [], pad, bev, .030, step=.012, seg=5, dirn=-F.z, col=pcol); k.sheet(lambda u, v: f(u, v, -.024), o, [], 'hard', .001, 0, edges='none', flipn=True, col=(.012,)*3)
    if two: p_, n_ = k.on(S, np.asarray(two, float)); k.tube(p_, .0009, 'void', 5, col=(.003,)*3)
    if emblem: label(k, f.at(0, 0, crown+.0006), emblem, esize, .0002, col=(.75,)*3)
    for u, v, w, h, nm, cc in buttons: k.box(F.at(u, v, h0*(1-ss(.05, R, abs(u)))+.002), w, h, .005, 'hard', .0015, col=cc); label(k, F.at(u, v, h0*(1-ss(.05, R, abs(u)))+.0072), nm, h*.45) if nm else None
    k.lathe(f, [(.050, -.020), (.050, -.034), (.042, -.050), (.040, -.075)], 'hard', 40, col=BLK, ang=70); k.pivots['wheel'] = dict(o=F(0, 0, 0).tolist(), axis=F.z.tolist(), up=F.y.tolist(), R=R); k.node = 'cabin'
    if paddles:
        for sg in (1, -1): g = F.at(0, 0, -dish-.022); q_ = ccw(dens(fillet([(sg*.062, -.020), (sg*(R-.040), -.045), (sg*(R-.016), .010), (sg*(R-.036), .085), (sg*(R-.058), .092), (sg*.075, .024)], .014, 6), .012)); k.sheet(lambda u, v: g(u, v, -.10*(np.abs(u)-.06)*0), q_, [], paddles, .0012, .003, step=.02, dirn=-F.z, col=(.05,)*3); label(k, g.at(sg*(R-.045), .035, .0002), 'temp_up' if sg > 0 else 'temp_dn', .010)
def wheel_wood(k, F, R=.190, dish=.040, col=(.17, .055, .016), n=3, a=.0118, b=.0125, holes=3, emblem='emb_mount', spoke=(.50,)*3, angs=None, rmat='wood', rivets=True, hornc=(.012,)*3, sw=(.036, .026)):
    """thin glossy rim on polished drilled spokes, rivets round the face"""
    k.node = 'wheel'; t = np.linspace(0, 2*math.pi, 120, endpoint=False); P = F(R*np.cos(t), R*np.sin(t), 0); an = np.linspace(0, 2*math.pi, 18, endpoint=False); d = nrm(P-F.o); w = 1+.05*np.cos(t*18)*(np.sin(t*18) > -9); G = P[:, None]+(a*np.cos(an))[None, :, None]*d[:, None]+(b*np.sin(an)*np.where(np.sin(an) < 0, np.repeat(w[:, None], 18, 1), 1))[..., None]*F.z; k.grid(G, rmat, cu=True, cv=True, N=rimn(G), col=col)
    if rivets: [k.lathe(F.at(R*math.cos(q), R*math.sin(q), b*.97), [(.0022, -.001), (.0019, .0006), (.00001, .0010)], 'chrome', 10, col=(.6,)*3, lo=2) for q in np.linspace(0, 2*math.pi, 24, endpoint=False)]
    hz = lambda r: -dish*(1-ss(.045, R-.010, r))-.001; angs = angs or ([0, 180, -90] if n == 3 else [35, 145, -90])
    for q in angs:
        f = F.rot(math.radians(q)); L = R-.004; w0, w1 = sw[0]/2, sw[1]/2; o = dens(fillet([(.036, -w0), (.090, -w1*1.05), (L, -w1), (L, w1), (.090, w1*1.05), (.036, w0)], [0, .03, .001, .001, .03, 0], 5), .008); H = [circ((x, 0), w1*(.62-.10*i), 22) for i, x in enumerate(np.linspace(.078, L-.034, holes))] if holes else []; S = lambda u, v, f=f: f(u, v, hz(u)); k.sheet(S, o, H, 'chrome', .0008, .003, step=.012, dirn=-F.z, hdir=-F.z, col=spoke); k.sheet(lambda u, v, S=S: S(u, v)-F.z*.0036, o, H, 'chrome', .0004, 0, step=.02, flipn=True, edges='none', col=spoke, lo=1)
    f = F.at(0, 0, hz(0)); k.lathe(f, [(.046, -.004), (.046, .001), (.043, .0035), (.034, .0045)], 'chrome', 56, col=spoke, ang=70); k.lathe(f, [(.034, .003), (.034, .010), (.030, .0145), (.018, .0175), (.00001, .0185)], 'gloss', 48, col=hornc, ang=80); label(k, f.at(0, 0, .0187), emblem, .034, .0002)
    [screw(k, f.at(.0395*math.cos(q), .0395*math.sin(q), .0035), .0026, col=(.4,)*3) for q in np.linspace(0, 2*math.pi, 9)[:-1]]; k.lathe(f, [(.044, -.006), (.040, -.030), (.036, -.075)], 'hard', 40, col=BLK, ang=70); k.pivots['wheel'] = dict(o=F(0, 0, 0).tolist(), axis=F.z.tolist(), up=F.y.tolist(), R=R); k.node = 'cabin'
def console(X, y0, y1, x0, x1, ztop, holes=(), mat='hard', col=(.022,)*3, r=.014, flank=None, fcol=None, step=.03, hd=None, zbot=None):
    """tunnel cover between y0..y1 from x0 (front) to x1; ztop(x) height; flanks reach the carpet"""
    k = X.k; S = lambda x, y: np.stack([np.asarray(x, float)*1., np.broadcast_to(np.asarray(y, float), np.shape(x))*1., ztop(np.asarray(x, float))], -1); o = dens(A((x0, y0), (x0, y1), (x1, y1), (x1, y0)), .025); k.sheet(S, o, holes, mat, r, .02, seg=4, step=step, dirn=(0, 0, -1), hdir=(0, 0, -1), hd=hd, col=col, flipn=False)
    if k.parts[-1-len(holes)-1]['N'][:, 2].mean() < 0: pass
    xs = np.linspace(x0+r, x1-r, 24); zb = X.zf if zbot is None else zbot
    for y in (y0, y1):
        s = 1 if y == max(y0, y1) else -1; P = np.stack([np.stack([xs, np.full(24, y+s*(r+d)), ztop(xs)*(1-q)+zb*q-r*.9*(1-q)], 1) for q, d in ((0, 0), (.3, .001), (.65, .003), (1, .008))]); k.grid(P, flank or mat, out=None, col=fcol or col); p = k.parts[-1]; sg = np.sign(p['N'][:, 1].mean())*s; p['N'] = p['N']*sg; fix(p)
    P = np.stack([np.stack([np.full(9, x1-r), np.linspace(y0-r, y1+r, 9), np.full(9, z)], 1) for z in np.linspace(float(ztop(np.array(x1)))-r*.8, zb, 4)]); k.grid(P, flank or mat, col=fcol or col); p = k.parts[-1]; sg = -np.sign(p['N'][:, 0].mean()); p['N'] = p['N']*sg; fix(p)
    return S
def knee(X, D, y0, y1, z1, x1, zb=None, mat='hard', col=(.022,)*3, holes=(), bulge=.01, hd=None, rake=.0, splits=()):
    """lower dash between the bottom edge of the dash skin and the footwell. z1: list of (share, x, z) from the skin edge down"""
    k = X.k; ys = np.linspace(y0, y1, 9); sec = {}
    for y in ys: P, L = D.L.sec(y); a = P[-1]; sec[y] = [(a[0]-.001, a[1]+.004, 0)]+[(x, z, .04) for x, z in z1]
    L = Loft(sec, 'y'); H = [h(L) for h in holes]; k.sheet(L, dens(A((y0, 0), (y1, 0), (y1, 1), (y0, 1)), .03), H, mat, .002, .010, us=np.arange(y0+.02, y1, .04), vs=np.linspace(.04, .97, 16), scale=(1, .35), hd=hd, col=col); return L
def pillarA(X, mat='vinyl', col=(.026,)*3, wmin=.030, wmax=.085, inn=.017, extra=.010):
    """moulded trim swept along the windscreen pillar between the two glass edges, so a thin pillar never opens up"""
    k, C = X.k, X.C; d = np.asarray(C.dlo); w = np.asarray(C.ws); w = dens(w, .006); w = w[w[:, 1] > .2]; j = np.argmin(np.linalg.norm(d-A(d[:, 0].max(), 0, d[:, 2].min()), axis=1)); d2 = dens(d, .006); Q = []
    top = d2[:, 2].max(); xt = d2[np.argmax(d2[:, 2]), 0]; low = d2[d2[:, 0].argmax()]
    for p in d2:
        if p[0] < xt or p[2] < low[2]-.002+.10*(low[0]-p[0])*(p[0] < low[0]-.03): continue
        i = np.argmin(np.linalg.norm(w-p, axis=1)); q = w[i]; l = np.linalg.norm(q-p)
        if l < wmax*1.5: Q.append((p[0], *p, *q, l))
    if len(Q) < 6: return
    Q = np.array(sorted(Q, key=lambda q: -q[0])); n = 40; s = np.linspace(0, len(Q)-1, n).astype(int); P, W = Q[s, 1:4], Q[s, 4:7]; m = (P+W)/2; cr = W-P; cr = nrm(cr+nrm(cr)*0)
    for _ in range(12): m[1:-1] = (m[:-2]+2*m[1:-1]+m[2:])/4; cr[1:-1] = nrm(cr[:-2]+2*cr[1:-1]+cr[2:])
    l = np.clip(Q[s, 7]+extra, wmin, wmax)
    for _ in range(12): l[1:-1] = (l[:-2]+2*l[1:-1]+l[2:])/4
    e = m[0]-m[2]; m = np.concatenate([[m[0]+nrm(e)*.05-UP*.006], m]); cr = np.concatenate([cr[:1], cr]); l = np.append(l[0]*1.25, l); t = nrm(np.gradient(m, axis=0)); up = nrm(np.cross(t, cr)); up = up*np.sign((up*(A(-.4, 0, .75)-m)).sum(1))[:, None]; m = m+up*inn; prof = fillet([(-.5, -.012), (-.47, .002), (-.22, .0085), (.22, .0085), (.47, .002), (.5, -.012)], [0, .15, .2, .2, .15, 0], 4); size = np.stack([l, np.ones(len(l))], 1); i0 = k.mark(); k.sweep(m, prof, mat, up=up, size=size, col=col); k.mirror(i0)
def gate(k, F, n=5, w=.110, l=.120, mat='chrome', col=(.42,)*3, dx=.030, sl=.0135, ln=.078, th=.008):
    """open metal gate with one H-shaped slot; F at the plate centre, u right, v forward"""
    m = (n+1)//2+(1 if n % 2 == 0 and 0 else 0); xs = [(i-(m-1)/2)*dx for i in range(m)]; h, s, c = ln/2, sl/2, .0065; o = []
    for i, x in enumerate(xs):
        if i: o.append((x-s, c))
        o += [(x-s, h), (x+s, h)]
        if i < m-1: o.append((x+s, c))
    for i, x in reversed(list(enumerate(xs))):
        if i < m-1: o.append((x+s, -c))
        o += [(x+s, -h), (x-s, -h)]
        if i: o.append((x-s, -c))
    o = np.array(o); r = [.006 if abs(abs(v)-h) < 1e-6 else .0015 for v in o[:, 1]]; q = dens(fillet(o, r, 5), .006); k.sheet(lambda u, v: F(u, v, th), dens(rr((0, 0), w, l, .016, 6), .010), [q], mat, .0014, th, step=.014, dirn=-F.z, hdir=-F.z, col=col); k.quad(F, w-.006, l-.006, 'void', .0005, col=(.003,)*3); bolts(k, F.at(0, 0, th), [(a*(w/2-.008), b*(l/2-.009)) for a in (1, -1) for b in (1, -1)], .0034)
def lever(k, F, L=.118, r=.0225, kind='gloss', col=(.010,)*3, lab='gate5', rod=.0055, ln=(0, 0)):
    """bare rod with a ball or turned knob, no gaiter"""
    k.node = 'shift'; k.lathe(F, [(rod, -.03), (rod, L-.02)], 'chrome', 20, col=(.6,)*3)
    if kind == 'wood': k.lathe(F.at(0, 0, L-.030), [(.0095, -.006), (.0125, .002), (.0190, .022), (.0215, .036), (.0195, .048), (.0125, .055), (.00001, .056)], 'wood', 44, col=col, ang=80); label(k, F.at(0, 0, L+.0262), lab, .018, .0002)
    else: k.lathe(F.at(0, 0, L), [(r*math.cos(t)+1e-5, r*math.sin(t)) for t in np.linspace(-1.3, 1.5708, 16)], kind, 44, col=col, ang=80); label(k, F.at(0, 0, L+r+.0002), lab, r*.9, .0002)
    k.pivots['shift'] = dict(o=F(0, 0, -.05).tolist(), axis=F.x.tolist(), up=F.z.tolist()); k.node = 'cabin'

def rearbench(X, dx=0., sy=1., sz=1., col=(.040, .042, .049), ins=(.066, .071, .085), acc=(.42, .012, .018), dz=0., heads=False):
    """two-place rear seat, placed and scaled from the moulded one"""
    import cabin_seiryu as SE; k = X.k; i0 = k.mark(); SE.bench(k, X.zf, col, ins, acc); sx = lambda x: np.where(x > -.90, -.90+(x+.90)*.68, x)   # cushion ends behind the front seats, not under them
    f = lambda V, N: (np.stack([sx(V[:, 0]), V[:, 1]*sy, 0*V[:, 0]], 1)+np.stack([0*V[:, 0]+dx, 0*V[:, 0], X.zf+dz+(V[:, 2]-.222)*sz], 1), N); k.move(i0, f)
    if heads:
        for s in (1, -1): F = facing(Fr((-1.155+dx, s*.26*sy, X.zf+dz+(.945-.222)*sz), (0, -1, 0), (0, 0, 1)), (1, 0, 0)); k.slab(F.at(0, .035, -.045), rr((0, 0), .24, .125, .035, 7), .085, 'fabric', .022, crown=.006, seg=4, step=.03, col=col, back=True)
def backwall(X, x, z, w=.80): X.k.sheet(lambda u, v: np.stack([np.full(np.shape(u), x), u, v], -1), A((-w, X.zf-.03), (w, X.zf-.03), (w, z), (-w, z)), [], 'void', .001, 0, edges='none', two=True)
def oval(c, a, b, n=2.6, m=72): t = np.linspace(0, 2*math.pi, m, endpoint=False); return np.stack([c[0]+a*np.sign(np.cos(t))*np.abs(np.cos(t))**(2/n), c[1]+b*np.sign(np.sin(t))*np.abs(np.sin(t))**(2/n)], 1)
def inlay(X, D, q, mat, col, off=.0016, r=.0014, seam=None, step=(.03, .016)):
    """thin panel lying on the dash face; q outline in (y, z)"""
    o = D.front(q); X.k.sheet(D.L, grow(ccw(o*D.sc), -.0008)/D.sc, [], mat, r, .003, step=step, scale=D.sc, off=off, col=col); D.seam(grow(ccw(o*D.sc), .006)/D.sc, seam, closed=True) if seam else None
def gap(X, D, q, r=.0011, closed=False, col=(.002,)*3):
    """dark shut line on the dash face"""
    p, n = D.on(even(D.front(q), 90)); X.k.tube(p, r, 'void', 5, closed, col=col)
def squarevent(X, D, y, z, w, h, d=.045, n=None, frame=.006, mat='hard', col=(.020,)*3, lip=.004):
    """box outlet standing 4 mm proud of the face; needs a hole in the dash"""
    f = D.fr(y, z, lip); k = X.k; k.sheet(lambda u, v: f(u, v, 0), rr((0, 0), w+2*frame, h+2*frame, .005, 5), [rr((0, 0), w, h, .003, 4)], mat, .0016, .012, dirn=-f.z, hdir=-f.z, hd=[.02], col=col); vent(k, f.at(0, 0, -.002), w-.001, h-.001, n or max(3, int(h/.013)), .003, ring=False, vanes=max(4, int(w/.016))); return f
def vhole(y, z, w, h): return dict(o=lambda D: D.front(dens(rr((y, z), w+.002, h+.002, .004, 4), .012)), d=.012, r=.001)
def cup(k, F, h=.085, r0=.027, r1=.037, col=(.62, .60, .56)): k.lathe(F, [(r0, 0), (r1, h), (r1+.0016, h+.001), (r1+.0012, h+.003), (r1-.0008, h+.002), (r0-.001, .003)], 'liner', 36, col=col, ang=60); k.disc(F.at(0, 0, h*.72), r0+(r1-r0)*.72-.001, 'visor', 32, col=(.02, .025, .03))

def dashtop(X, D, grilles=((-.47, .19), (.47, .19)), seam=None, dx=-.030, gapdx=None, y=.70, sensor=0., frame='hard', d=.62, mid=None):
    """dresses the shelf under the screen: speaker grilles in a moulded frame, stitched line, parting line, light sensor"""
    k = X.k; px = lambda yy: float(D.L(np.array([float(yy)]), np.array([D.peak(yy)]))[0, 0])
    for yc, w in list(grilles)+([mid] if mid else []):
        a, b = px(yc)+.030, X.xw(yc)-.072; h = max(.030, (b-a)*d); xc = (a+b)/2; o = D.top(dens(rr((yc, xc), w, h, min(.016, h*.4), 6), .010)); q = ccw(o*D.sc)/D.sc; k.sheet(D.L, grow(ccw(q*D.sc), -.0024)/D.sc, [], 'grille', .0012, .002, step=(.02, .02), scale=D.sc, off=.0012, col=(.016,)*3); fix(k.parts[-1]) if 0 else None
        P, N = D.on(q); N = N*np.where(N[:, 2:] > 0, 1, -1); k.tube(P+N*.0008, .0022, frame, 8, True, col=(.020,)*3)
    if seam:
        for e in ((dx,) if np.isscalar(dx) else dx): D.seam(D.crest(-y, y, e), seam)
    if gapdx is not None: p, n = D.on(D.crest(-y, y, gapdx, 90)); k.tube(p, .0010, 'void', 5, col=(.002,)*3)
    if sensor is not None: f = D.ft(sensor, X.xw(sensor)-.085); k.lathe(f, [(.0085, -.001), (.0085, .0008), (.0070, .0030), (.0040, .0046), (.00001, .0050)], 'gloss', 28, col=(.010,)*3)

def armpad(X, xc, zc, w, l, h, mat, col, st=None, y=0., r=.026):
    """padded lid on the tunnel"""
    k = X.k; F = Fr((xc, y, zc), (0, -1, 0), (1, 0, 0)); S = lambda u, v: F(u, v, h-.010*np.abs(u/(w/2))**3); o = dens(rr((0, 0), w, l, r, 7), .014); k.sheet(S, o, [], mat, .011, .03, step=.02, seg=4, dirn=-F.z, col=col)
    if st: pp, n = k.on(S, grow(ccw(o), -.014)); k.stitch(pp, n*np.sign(n[:, 2:]), .0056, .004, .0005, closed=True, col=st)
def well(X, P, q, y, w, h, d=.018, mat='rubber', col=(.010,)*3): g = P.fr(q, y, -d); X.k.quad(g, w, h, mat, 0, col=col)
def dhole(P_, q, w, h, y=0., r=.014): return dens(rr((y, q), w, h, r, 6), .012)
def saloon(X, col, ins, acc, trim, tcol, lcol, pcol, mat='vinyl', heads=True, bench=True, mirror=(.27, .088), carpet=(.020, .020, .023), medge=(.05,)*3, vis=(.055, .205), roofmat='liner', lampc=(.10,)*3, w=1.):
    """rear half of a two or four seat steel body: quarter trims, bench, shelf, tub, headliner, visors, mirror"""
    rw = X.C.rw; dx, rise = (-1.40, 0.) if rw is None else (max(-1.70, min(-1.40, float(rw[:, 0].min())+.05)), max(0., float(rw[:, 2].min())-.035-.945))   # the shelf runs on to the foot of the rear glass
    quarters(X, -.605, -1.12, X.zf+.05, .57*w, mat=trim, col=tcol, top=.018)
    if bench: rearbench(X, .02, w, .97, col, ins, acc, heads=heads); shelf(X, -1.12, dx, .945, .62*w, .57*w, rise=rise)
    backwall(X, dx, .95+rise, .80*w); room(X, -.60, zt=.385, tw=.082, sill=X.zf+.11, ys=.645*w, xb=dx-.02, xr=-1.42, zback=.38, lcol=lcol, pcol=pcol, mcol=(.012,)*3, medge=medge, carpet=carpet, roofmat=roofmat); visors(X, *vis, .11, .44, col=tuple(.88*a for a in lcol)); mirrorkit(X, mirror[0], mirror[1], .215, .058, .05, rear=1.20); lamp(X, -.12, col=lampc)
def piv(k, F): k.pivots['cluster'] = dict(o=F.o.tolist(), axis=F.z.tolist(), up=F.y.tolist())
def CP_UV():
    import cabin_parts as P; return P.UVS
