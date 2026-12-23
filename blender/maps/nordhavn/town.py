"""Stage (python3): houses, roofs, snow, kerbs, quay, canal walls, garlands, mountains -> work/town.npz + work/place.json"""
import math, contourpy
from net import *
SNOW, PLAST, PLANK, BRICK, STONE, TILE, COPPER, TAR, SHING, COBB, GRAN, IRON, CLOTH, BOARD, FIR, BIRCH, PLAIN = range(17)
L = json.load(open(WORK+'layout.json')); Z = np.load(WORK+'raster.npz'); net = Net(); rng = np.random.default_rng(21); AX = -H2+(np.arange(N)+.5)*CELL; R, SQ, IC, CA, LOT = Z['road'], Z['sq'], Z['ice'], Z['canal'], Z['lot']
hexl = lambda h: np.array([((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (1, 3, 5)]); enc = lambda c: np.clip(np.asarray(c)**(1/2.2)*255, 0, 255)
WHITE = hexl('#f4f7fb'); V3 = lambda *a: np.array(a, float)
def samp(A, P):
    P = np.asarray(P, float); q = np.clip((P+H2)/CELL-.5, 0, N-1.001); i = q.astype(int); f = q-i; x, z = i[..., 0], i[..., 1]; fx, fz = f[..., 0], f[..., 1]
    return (A[z, x]*(1-fx)+A[z, x+1]*fx)*(1-fz)+(A[z+1, x]*(1-fx)+A[z+1, x+1]*fx)*fz
# value noise (vectorised, 3D)
TB = rng.random((64, 64, 64)).astype(np.float32)*2-1
def vn(x, y=0., z=0.):
    x, y, z = np.broadcast_arrays(np.asarray(x, float), y, z); i, j, k = (np.floor(q).astype(int) for q in (x, y, z)); f, g, h = x-i, y-j, z-k; f, g, h = (q*q*(3-2*q) for q in (f, g, h)); s = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): s = s+TB[(i+a) & 63, (j+b) & 63, (k+c) & 63]*(f if a else 1-f)*(g if b else 1-g)*(h if c else 1-h)
    return s
def fbm(x, y=0., z=0., o=4): s = 0; a = .5; x, y, z = np.asarray(x, float), np.asarray(y, float), np.asarray(z, float); return sum((.5**(i+1))*vn(x*2.03**i+i*7.1, y*2.03**i+i*3.3, z*2.03**i) for i in range(o))
class Mesh:
    def __init__(s): s.v = []; s.i = []; s.n = 0
    def add(s, P, NR, I, layer, col, emit=0., rough=150, flag=0):
        P = np.asarray(P, np.float32).reshape(-1, 3); m = len(P); c = np.asarray(col, float); c = np.tile(c, (m, 1)) if c.ndim == 1 else c; C = np.concatenate([enc(c), np.full((m, 1), min(255, emit*16)) if np.isscalar(emit) else np.clip(np.asarray(emit)*16, 0, 255)[:, None]], 1).astype(np.uint8); M = np.zeros((m, 4), np.uint8); M[:] = (layer, rough, flag, 255)
        s.v.append((P, np.broadcast_to(np.asarray(NR, np.float32), (m, 3)).astype(np.float32), C, M)); s.i.append(np.asarray(I, np.int64).ravel()+s.n); s.n += m
    def grid(s, P, layer, col, flip=False, smooth=True, N_=None, **k):
        P = np.asarray(P, float); ny, nx = P.shape[:2]; a = (np.arange(ny-1)[:, None]*nx+np.arange(nx-1)).ravel(); I = np.stack([a, a+1, a+nx+1, a, a+nx+1, a+nx], 1); I = I[:, ::-1] if flip else I
        if N_ is None: du = np.gradient(P, axis=1); dv = np.gradient(P, axis=0); N_ = np.cross(du, dv); N_ /= np.linalg.norm(N_, axis=-1, keepdims=True)+1e-9; N_ = -N_ if flip else N_
        s.add(P, np.asarray(N_).reshape(-1, 3) if np.asarray(N_).ndim > 1 else N_, I, layer, col if np.asarray(col).ndim < 3 else np.asarray(col).reshape(-1, 3), **k)
    def quad(s, a, b, c, d, layer, col, **k): P = np.array([a, b, c, d], float); n = np.cross(P[1]-P[0], P[3]-P[0]); s.add(P, n/(np.linalg.norm(n)+1e-9), [0, 1, 2, 0, 2, 3], layer, col, **k)
    def box(s, o, U, Y, W, layer, col, faces='fbudlr', **k):
        """o = centre, half vectors U, Y, W"""
        o, U, Y, W = map(lambda q: np.asarray(q, float), (o, U, Y, W)); F = dict(f=(W, U, Y), b=(-W, -U, Y), r=(U, -W, Y), l=(-U, W, Y), u=(Y, U, -W), d=(-Y, U, W))
        for f in faces: n, a, b = F[f]; s.quad(o+n-a-b, o+n+a-b, o+n+a+b, o+n-a+b, layer, col, **k)
    def tube(s, P, r, layer, col, n=5, caps=False, **k):
        P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-9; a = np.cross(T, [0, 1, 0]); a /= np.linalg.norm(a, axis=1)[:, None]+1e-9; b = np.cross(a, T); t = np.arange(n+1)/n*2*np.pi; r = np.broadcast_to(r, (len(P),))
        Nn = a[:, None]*np.cos(t)[None, :, None]+b[:, None]*np.sin(t)[None, :, None]; s.grid(P[:, None]+Nn*r[:, None, None], layer, col, N_=Nn, flip=True, **k)
    def octa(s, C_, r, col, emit):
        C_ = np.asarray(C_, float).reshape(-1, 3); D = np.array([(1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1), (0, 1.2, 0), (0, -1.2, 0)], float); m = len(C_); P = C_[:, None]+D*np.broadcast_to(r, (m,))[:, None, None]; f = np.array([(0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0), (1, 5, 0), (2, 5, 1), (3, 5, 2), (0, 5, 3)]); I = (np.arange(m)[:, None, None]*6+f).ravel(); s.add(P, np.tile(D/1.05, (m, 1)), I, PLAIN, np.repeat(np.broadcast_to(col, (m, 3)), 6, 0), emit=emit)
    def out(s): P, Nr, C, M = [np.concatenate(q) for q in zip(*s.v)]; return P, Nr, C, M, np.concatenate(s.i)
S = Mesh(); PL = {}; SMOKE = []; WINL = []          # static mesh; kit placements; chimney smoke; window light quads
def put(t, p, yaw, s=(1, 1, 1), a='#ffffff', b='#ffffff', seed=0., lit=1): PL.setdefault(t, []).append([round(float(q), 3) for q in p]+[round(float(yaw), 4)]+[round(float(q), 3) for q in s]+[a, b, round(float(seed), 3), lit])
def snowslab(a, b, c, d, th, nx, ny, seed, bare=0., layer=TILE, col=None, under=True):
    """a,b eave; c,d ridge.  tile plane plus a lumpy slab that thins out to nothing where it slid off"""
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d)); n = np.cross(b-a, d-a); n /= np.linalg.norm(n); u = np.linspace(0, 1, nx+1)[None, :, None]; v = (np.linspace(0, 1, ny+1)**1.15)[:, None, None]
    if col is not None: S.quad(a, b, c, d, layer, col, rough=170); (S.quad(b-n*.12, a-n*.12, d-n*.12, c-n*.12, BOARD, hexl('#6b543f')) if under else None)
    P = (a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v; uu, vv = u[..., 0], v[..., 0]; e = np.minimum(1, np.minimum(uu, 1-uu)/.045)**.5*np.minimum(1, vv/.07+.12)**.5; q = P*.42; k = th*e*(1+.55*vn(q[..., 0]+seed, q[..., 1], q[..., 2]))
    if bare: k = k-bare*np.clip(fbm(q[..., 0]*.8+seed*3, q[..., 1]*.8, q[..., 2]*.8)*2.4+.25, 0, 1)*th*2.2
    P = P+n*(k[..., None]+.012); P[0] += np.array([0, -.07, 0])+(a-d)/np.linalg.norm(a-d)*(.10+.09*vn(np.arange(nx+1)*1.7+seed))[:, None]; S.grid(P, SNOW, WHITE*(.97+.03*vn(q[..., 0]*2))[..., None])
def pillow(o, U, W, h, nx, ny, seed):
    """snow cushion on a ledge: centre o, half vectors U W"""
    x = np.linspace(-1, 1, nx+1); z = np.linspace(-1, 1, ny+1); x = np.sign(x)*np.abs(x)**.7; z = np.sign(z)*np.abs(z)**.7; X, Zz = np.meshgrid(x, z); e = np.maximum(0, (1-np.abs(X)**6)*(1-np.abs(Zz)**4))**.45; P = np.asarray(o, float)+X[..., None]*np.asarray(U, float)+Zz[..., None]*np.asarray(W, float); P[..., 1] += h*e*(1+.3*vn(P[..., 0]*1.9+seed, P[..., 2]*1.9)); S.grid(P, SNOW, WHITE, flip=True)

# ================= every house is drawn from its own dice, then compared with its neighbours =================
import colorsys
G_ = hexl('#5c7a58'); BU = hexl('#ffc277'); IRC = hexl('#1c2024')
def cat(a, b, sag, n): t = np.linspace(0, 1, n)[:, None]; P = np.asarray(a, float)*(1-t)+np.asarray(b, float)*t; P[:, 1] -= sag*4*(t*(1-t))[:, 0]; return P
def rope(P, bulbs=.5, r=.012, garland=0., cols=(BU,), br=.042):
    S.tube(P, r, IRON, IRC, 3); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if garland: q = np.stack([np.interp(np.arange(0, d[-1], .22), d, P[:, k]) for k in range(3)], -1); S.tube(q, garland*(1+.35*vn(np.arange(len(q))*1.9, d[-1])), FIR, G_, 5)
    s = np.arange(bulbs/2, d[-1], bulbs); q = np.stack([np.interp(s, d, P[:, k]) for k in range(3)], -1)+np.array([0, -garland*.8-.05, 0]); len(s) and S.octa(q, br, np.array([cols[i % len(cols)] for i in range(len(s))]), 9.)
SG = json.load(open(WORK+'signs.json')); SIGNS = []; ORN = []; HOUSES = {}
hx = lambda c: '#%02x%02x%02x' % tuple(int(round(min(1, max(0, v))*255)) for v in c)
def jit(h, r, dh=.014, ds=.14, dv=.14): a = colorsys.rgb_to_hsv(*[int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); return hx(colorsys.hsv_to_rgb((a[0]+r.normal(0, dh)) % 1, min(.80, max(.03, a[1]*(1+r.normal(0, ds)))), min(.95, max(.12, a[2]*(1+r.normal(0, dv))))))
PALS = dict(quay=dict(plank='#7c1f17 #8f3a1e #b9762a #d9c79a #1f5a5c #c79a3e #54301f #3b5a3e #a3512a #ddd5c2 #33424a #5e2320'.split(), brick='#7a3426 #9a5a3a #5a2c26 #b98a5a #6b3f3a'.split(), plaster='#c98f3e #b5563a #d8c8a4 #3a6a68 #8a3a30'.split()),
  square=dict(plaster='#d08a3a #b03a2c #2f7072 #c2685a #d8b04e #3f5f86 #e2d8c4 #6d8f7a #c98a74 #7d6a72 #a9b7b0 #d9a27a'.split(), brick='#7d3224 #a8623c #5b3030 #c79a64'.split(), plank='#b9762a #1f5a5c'.split()),
  north=dict(plank='#8a2018 #6f1712 #a8432a #c79a3e #2f5a40 #274a66 #ddd6c6 #1f5254 #5b3a24 #8c9a90 #b0783a #3a3a48'.split(), plaster='#d2c4a0 #a8553f #7c98a0 #c9a060'.split(), brick='#7a3426'.split()),
  town=dict(plaster='#c98f3e #a8553f #2a6466 #37557c #d6b45a #4a6e4e #dcd2bc #b87a5c #7a86a0 #9a4a52 #87a08c #c7b38a'.split(), brick='#6e3325 #8f4a30 #b0774c #4f2a2a #9a6a58'.split(), plank='#7c1f17 #b9762a #2c4766 #3b5a3e #cfc6b4 #5c4038 #2f6468'.split()), ror=dict(plank='#8a2018 #7a1a14 #9c3422 #b9762a #d9cfb8 #6b2018 #35505a #a5532c'.split()))
TRIMS = '#efe9dc #e6dcc4 #f4f1ea #d9c7a0 #5d2b20 #2f4b48 #8a7f6c #c9d3cf #23323c #b98d4c'.split(); DOORC = '#5a1d18 #1c4a3c #24405c #7a5a2a #6a2a30 #3a3530 #8a3a1c #2f6468 #a07a2e #3c3440 #d8cba8 #1a2c30'.split()
GAB = dict(quay=['plain', 'plain', 'hoist', 'hoist', 'step', 'bell', 'gambrel', 'sweep', 'tri', 'half'], square=['step', 'bell', 'bell', 'neck', 'scroll', 'tri', 'step', 'plain', 'side', 'cross', 'mansard'], north=['plain', 'side', 'hoist', 'gambrel', 'half', 'sweep', 'cross', 'plain'], town=['plain', 'step', 'bell', 'side', 'neck', 'half', 'hoist', 'cross', 'scroll', 'gambrel', 'tri', 'sweep', 'mansard'], ror=['plain', 'hoist', 'gambrel', 'half', 'sweep'])
FAM = {'side': 0, 'cross': 1, 'mansard': 2}
def roll(l, r):
    ds = l['dist']; W_ = str(r.choice(dict(quay=['plank']*7+['brick']*3+['plaster'], square=['plaster']*6+['brick']*3, north=['plank']*8+['plaster']*2, town=['plaster']*5+['brick']*2+['plank']*3, ror=['plank'])[ds])); g = str(r.choice(GAB[ds])); g = {'step': 'plain', 'bell': 'half', 'neck': 'sweep', 'scroll': 'gambrel', 'tri': 'hoist'}.get(g, g) if W_ == 'plank' and r.random() < .75 else g; base = str(r.choice(PALS[ds].get(W_) or PALS['town'][W_]))
    return dict(gable=g, wall=W_, col=jit(base, r), fl=max(1, l['fl']+(int(r.integers(-1, 2)) if ds != 'ror' and l['w'] > 5.5 else 0)), roof=int(r.integers(6)), snow=float(r.uniform(.16, .5)), bare=float(max(0, r.uniform(-.4, .75))), pitch=float(r.uniform(0, 1)), rh=int(r.integers(5)), wt=int(r.integers(5)), trim=jit(str(r.choice(TRIMS)), r, .01, .1, .06), door=jit(str(r.choice(DOORC)), r), shut=jit(str(r.choice(DOORC)), r), deco=int(r.integers(1 << 10)))
def lab(h): c = hexl(h); x = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])@c/np.array([.9505, 1, 1.089]); f = np.cbrt(np.maximum(x, 1e-6)); return np.array([116*f[1]-16, 500*(f[0]-f[1]), 200*(f[1]-f[2])])
def assign():
    """best of 40 rolls: as unlike everything within 130 m as possible, nearest first"""
    done = []; X = np.zeros((0, 2))
    for l in sorted((q for q in L['lots'] if q['kind'] != 'back'), key=lambda q: q['seed']):
        r = np.random.default_rng(5000+l['seed']); c = np.array([l['x'], l['z']]); d = np.hypot(*(X-c).T) if len(X) else np.zeros(0); nb = [(done[i], d[i]) for i in np.argsort(d)[:60] if d[i] < 130]; best = None
        for _ in range(40):
            k = roll(l, r); LB = lab(k['col']); sc = 1e9
            for (o, OL, w), dd in nb:
                dE = np.linalg.norm(LB-OL); v = min(dE, 45)/12+(k['gable'] != o['gable'])*1.6+(k['wall'] != o['wall'])*.7+(k['fl'] != o['fl'])*.7+min(abs(l['w']-w), 3)*.35+(k['roof'] != o['roof'])*.4+(k['wt'] != o['wt'])*.4+(k['rh'] != o['rh'])*.3+bin(k['deco'] ^ o['deco']).count('1')*.12; v -= 6*(dE < 9 and k['gable'] == o['gable']); sc = min(sc, v*(1+dd/70))
            if best is None or sc > best[0]: best = (sc, k, LB)
        k = best[1]; l.update(k); done.append((k, best[2], l['w'])); X = np.vstack([X, c]); HOUSES[l['seed']] = dict(k, **{q: l[q] for q in ('w', 'x', 'z', 'fx', 'fz', 'kind')})
def promote():
    """infill houses that face open ground become proper street houses, turned towards it"""
    n = 0
    for l in L['lots']:
        if l['kind'] != 'back': continue
        c, u, f = np.array([l['x'], l['z']]), np.array([l['ux'], l['uz']]), np.array([l['fx'], l['fz']]); m = c-f*l['d']/2; best = None
        for dr, hw, hd in ((f, l['w'], l['d']), (-f, l['w'], l['d']), (u, l['d'], l['w']), (-u, l['d'], l['w'])):
            o = m+dr*hd/2; t = np.arange(1.5, 46, 1.5)[:, None]; sc = 0
            for off in (-.3, 0, .3):
                P_ = o+np.array([dr[1], -dr[0]])*hw*off+dr*t; k = np.clip(((P_+H2)/CELL).astype(int), 0, N-1); hit = np.nonzero(LOT[k[:, 1], k[:, 0]] >= 0)[0]; opn = np.nonzero((R[k[:, 1], k[:, 0]] < -1) | (SQ[k[:, 1], k[:, 0]] < -1))[0]; ice = np.nonzero(IC[k[:, 1], k[:, 0]] < 0)[0]; q = min([v[0] for v in (opn, ice) if len(v)] or [99]); sc += (q < (hit[0] if len(hit) else 98))*(40-q)
            if sc > 30 and (best is None or sc > best[0]): best = (sc, dr, hw, hd, o)
        if best: _, dr, hw, hd, o = best; l.update(kind='yard', dist={0: 'town'}.get(0) if abs(o[0]-30) > 110 or abs(o[1]) > 115 else 'square', x=float(o[0]), z=float(o[1]), fx=float(dr[0]), fz=float(dr[1]), ux=float(dr[1]), uz=float(-dr[0]), w=float(hw), d=float(hd)); n += 1
    print('promoted', n)
promote(); assign()
SI = dict(main=0, goods=SG['main'], stall=SG['main']+SG['goods']); 
def sign(kind, q, yaw, w, h, fg, r, glow=0.):
    i = SI[kind]; end = dict(main=SG['main'], goods=SG['main']+SG['goods'], stall=len(SG['text']))[kind]
    if i >= end: return False
    SI[kind] += 1; SIGNS.append([round(float(v), 3) for v in q]+[round(float(yaw), 4), round(w, 3), round(h, 3), i, fg, glow]); return True
def beam(a, b, f, w, dep, layer, col, **k): t = np.asarray(b)-a; n = np.cross(t, f); n /= np.linalg.norm(n)+1e-9; S.box((np.asarray(a)+b)/2, t/2, n*w/2*np.sign((np.cross(t, n))@f), f*dep, layer, col, 'fud', **k)
def ornament(kind, c, u, up, s, col, e=9., r=.024):
    """glowing outline: wire figures strung with light"""
    kind, ci = far_from('orn', c, [(a, b) for a in range(14) for b in range(5)], np.random.default_rng(int(abs(c[0]*31+c[2]*17)*10) % 99991)) if s > .3 else (kind, None); s *= 1+.12*math.sin(c[0]*3.1+c[2]*1.7)
    if ci is not None: col = hexl(['#ffcf80', '#fff0d8', '#ffa850', '#ff7a4a', '#ffdf9a'][ci])
    P = []; t = np.linspace(0, 2*np.pi, 33 if s > .3 else 19); C_, S_ = np.cos(t), np.sin(t); add = lambda x, y: P.append(np.asarray(c)+np.outer(np.asarray(x)*s, u)+np.outer(np.asarray(y)*s, up))
    star = lambda n, q, ph=0: (lambda a, R: (R*np.sin(a), R*np.cos(a)))(np.arange(2*n+1)*np.pi/n+ph, np.where(np.arange(2*n+1) % 2, q, 1.))
    if kind == 0: add(*star(5, .40))
    elif kind == 1:
        for i in range(6): a = i*np.pi/3; add([0, np.sin(a)], [0, np.cos(a)]); [add([.6*np.sin(a), .6*np.sin(a)+.34*np.sin(a+b)], [.6*np.cos(a), .6*np.cos(a)+.34*np.cos(a+b)]) for b in (-.8, .8)]
    elif kind == 2: add(.95*S_**3, .06+.75*C_-.28*np.cos(2*t)-.12*np.cos(3*t)-.06*np.cos(4*t))
    elif kind == 3: a = np.linspace(.9, 5.4, 26); add(np.cos(a), np.sin(a)); b = np.linspace(1.35, 4.93, 22); add(.42+.80*np.cos(b), .80*np.sin(b))
    elif kind == 4: y = np.array([.9, .8, .5, 0, -.45, -.6]); x = np.array([.1, .32, .42, .5, .72, .9]); add(np.r_[x, -x[::-1], x[:1]], np.r_[y, y[::-1], y[:1]]); add(.16*C_, -.78+.16*S_)
    elif kind == 5: add([0, .85, .34, .95, 0, -.95, -.34, -.85, 0], [1.1, .1, .1, -.8, -.8, -.8, .1, .1, 1.1]); add([.12, .12], [-.8, -1.05])
    elif kind == 6: add([-.9, -.9, -.45, 0, .45, .9, .9, -.9], [-.5, .5, .0, .8, .0, .5, -.5, -.5]); add([-.9, .9], [-.25, -.25])
    elif kind == 7: add(.75*C_, .42*S_); add([-.7, -1.1, -1.1, -.7], [.1, .4, -.4, -.1]); add(.45+.05*C_, .1+.05*S_)
    elif kind == 8: add(C_, S_); add(.62*C_, .62*S_); add(*[q*.30 for q in star(6, .5)])
    elif kind == 9: add(*star(8, .45)); add(*[q*.4 for q in star(8, .6, .39)])
    elif kind == 10: add([-.8, .8, .8, -.8, -.8], [-.35, -.35, .05, .05, -.35]); add([0, 0, .7, 0], [.05, 1.0, .2, .2]); add([0, -.55, 0], [.85, .2, .2])
    elif kind == 11: a = np.linspace(0, 2*np.pi, 25); [add(.33*np.cos(b)+.33*np.cos(a), .33*np.sin(b)+.33*np.sin(a)) for b in (1.57, 3.67, 5.76)]
    elif kind == 12: add(*star(4, .30)); add(*[q*.55 for q in star(4, .5, .785)])
    elif kind == 13: a = np.linspace(-1.2, 1.2, 9); add(np.r_[-1, 1, .72, -.72, -1], np.r_[-.1, -.1, -.6, -.6, -.1]); add([0, 0], [-.1, 1.05]); add([.08, .8, .08], [.95, .15, .1]); add([-.08, -.6, -.08], [.8, .15, .1])
    for q in P: S.tube(q, r, PLAIN, col, 3, emit=e)
    ORN.append([round(float(c[0]), 1), round(float(c[2]), 1), kind, round(s, 2), hx(np.asarray(col)**(1/2.2))])
used = {}
def far_from(kind, p, opts, r):
    """choose the option whose last use is farthest away"""
    U = used.setdefault(kind, []); sc = [(min([np.hypot(p[0]-x, p[2]-z) for o, x, z in U if o == q] or [1e4])*r.uniform(.9, 1.1), i) for i, q in enumerate(opts)]; o = opts[max(sc)[1]]; U.append((o, p[0], p[2])); return o
def swags(a, b, f, n, drop, r, bulbs=.35, cols=None):
    t = np.linspace(0, 1, n*8+1); P = np.asarray(a)*(1-t)[:, None]+np.asarray(b)*t[:, None]; P[:, 1] -= drop*np.abs(np.sin(t*n*np.pi)); rope(P+f*.10, bulbs, .01, .06, cols or (hexl('#ffc277'),), .032)
def prism(P, f, d, layer, col, **k):
    """polygon P (counter-clockwise seen from f) extruded back by d"""
    P = np.asarray(P, float); S.add(P, f, [q for i in range(1, len(P)-1) for q in (0, i, i+1)], layer, col, **k)
    for a, b in zip(P, np.roll(P, -1, 0)): S.quad(a-f*d, b-f*d, b, a, layer, col, **k)
def curve(g, w, r):
    """parapet outline: heights 0..1 (of rise) and half widths 0..1, bottom to top"""
    if g == 'step': k = int(r.integers(3, 7)); q = np.sort(np.r_[0, r.uniform(.8, 1.2, k-1).cumsum()/k]); y = np.linspace(0, 1.06, k+1); h = 1.0-q*(.86/q[-1]); return [v for i in range(k) for v in (y[i], y[i+1])], [v for i in range(k) for v in (h[i], h[i])]
    if g == 'bell': a, b, c = r.uniform(.10, .22), r.uniform(.45, .6), r.uniform(.28, .42); return [0, .06, .10, a+.06, a+.18, .5, .66, .76, .77, .83, .90, .95, 1.], [1.02, 1.02, .90, b+.18, b+.04, c+.12, c+.03, c, c+.10, c+.08, c-.02, c*.6, .05]
    if g == 'neck': n = r.uniform(.34, .46); y = r.uniform(.2, .34); return [0, .05, .051, y*.6, y, y+.001, .80, .801, .85, .851, 1.0], [1.02, 1.02, .92, n+.20, n+.08, n, n, n+.10, n+.10, n+.02, .03]
    if g == 'scroll': t = np.linspace(0, 1, 17); k = r.uniform(1.6, 2.6); return list(t*1.02), list(np.clip((1-t)**.9+.10*np.sin(t*k*2*np.pi)*(1-t)**.3, .06, 1.02))
    t = np.linspace(0, 1, 6); return list(t*1.05), list(1.0-.94*t)
def oriel(p, u, f, x, y0, y1, w, dep, wall, col, trim, yaw, put_):
    up = V3(0, 1, 0); q = [p(x-w/2, 0, 0), p(x-w/2+dep*.75, 0, dep), p(x+w/2-dep*.75, 0, dep), p(x+w/2, 0, 0)]; T = hexl(trim)
    for i in range(3): S.quad(q[i]+up*y0, q[i+1]+up*y0, q[i+1]+up*y1, q[i]+up*y1, PLANK if wall == PLANK else PLAST, col); beam(q[i]+up*(y0+.07), q[i+1]+up*(y0+.07), f, .16, .05, PLAIN, T); beam(q[i]+up*(y1-.08), q[i+1]+up*(y1-.08), f, .2, .08, PLAIN, T)
    m = p(x, y0-.75, 0); [S.add([q[i]+up*y0, m, q[i+1]+up*y0], V3(0, -.7, 0)+f*.7, [0, 1, 2], PLAIN, T*.8) for i in range(3)]; top = p(x, y1+.7, 0); [S.add([q[i]+up*y1, q[i+1]+up*y1, top], V3(0, .7, 0)+f*.7, [0, 1, 2], COPPER, V3(.8, .8, .8)) for i in range(3)]; pillow(p(x, y1+.06, dep*.52), u*(w/2-.12), f*dep*.5, .34, 8, 4, x*3+y0)
def shop_awning(p, u, f, x, y, w, dep, c1, c2, r):
    n = int(w/.32); xs = np.linspace(-w/2, w/2, n+1); dr = r.uniform(.30, .48); sag = lambda v: -.05*np.sin(v*np.pi)
    for i in range(n):
        A = np.array([[p(x+a, y-dr*v+sag(v), .06+dep*v) for a in (xs[i], xs[i+1])] for v in np.linspace(1, 0, 4)]); S.grid(A, CLOTH, c1 if i % 2 else c2); S.grid(A[:, ::-1]-V3(0, .01, 0), CLOTH, (c1 if i % 2 else c2)*.8); a, b = A[0]; m = (a+b)/2-V3(0, .30, 0); S.add([a, a-V3(0, .2, 0), m, b-V3(0, .2, 0), b], f, [0, 1, 2, 0, 2, 3, 0, 3, 4], CLOTH, c1 if i % 2 else c2)
    pillow(p(x, y-dr*.42, dep*.45), u*w*.47, f*dep*.40-V3(0, dr*.40, 0), .13, 10, 4, x)
def house(l):
    r = np.random.default_rng(1000+l['seed']); c, u, f, up = V3(l['x'], 0, l['z']), V3(l['ux'], 0, l['uz']), V3(l['fx'], 0, l['fz']), V3(0, 1, 0); w, d, back = l['w'], l['d'], l['kind'] == 'back'; yaw = math.atan2(f[0], f[2]); wall = dict(plank=PLANK, plaster=PLAST, brick=BRICK)[l['wall']]; gd = l['gable']; fl = l['fl']; ror = l['dist'] == 'ror'; quay = l['dist'] == 'quay'
    if back: l = dict(l, col=jit(l['col'], r), roof=int(r.integers(6)), snow=r.uniform(.2, .45), bare=max(0, r.uniform(-.25, .8)), pitch=r.random(), rh=0, wt=2, trim='#efe9dc', door='#5a1d18', shut='#5a1d18', deco=0)
    col = np.clip(hexl(l['col'])*(1.15 if wall == BRICK else 1.25), .015, .82); trim, door, shut = l['trim'], l['door'], l['shut']; T = hexl(trim); D = [(l['deco'] >> i) & 1 for i in range(10)]; p = lambda a, y, b: c+u*a+up*y+f*b; stone = wall != PLANK
    shop = (not back and not ror and l['dist'] in ('quay', 'square', 'town') and r.random() < .5); h0 = r.uniform(3.8, 4.1) if shop else (r.uniform(2.8, 3.2) if not ror else 2.8); hf = [h0]+[r.uniform(2.55, 3.1)*(1-.04*i) for i in range(fl-1)]; E = float(sum(hf)); side = gd in FAM; par = gd in ('step', 'bell', 'neck', 'scroll', 'tri') and not back; jet = r.uniform(.12, .22) if (wall == PLANK and fl > 1 and not back and not side and D[0]) else 0.; nx = max(2, int(math.ceil(w/(1.15 if not back else 4)))); y0 = 0.; rough = 165 if stone else 140; ground = np.clip(hexl(jit(l['col'], r, .05, .3, .35)), .02, .8) if stone and D[1] else col
    for i, h in enumerate(hf):                       # street front, floor by floor
        b = jet*i; m = max(1, int(math.ceil(h/(1.0 if not back else 9)))); X, Y = np.meshgrid(np.linspace(-w/2, w/2, nx+1), np.linspace(y0, y0+h, m+1)); S.grid(p(0, 0, b)+X[..., None]*u+Y[..., None]*up, wall if i or not (stone and D[1] and D[2]) else GRAN, col if i else ground, N_=f, rough=rough)
        if i and jet: S.box(p(0, y0-.02, b-.08), u*(w/2+.03), up*.13, f*(jet/2+.10), BOARD, T*.7, 'fdlr'); pillow(p(0, y0+.11, b), u*(w/2), f*.09, .10, max(4, int(w/.8)), 2, i+l['seed'])
        elif i and stone and not back and (i == 1 or D[3]): S.box(p(0, y0, .05), u*(w/2), up*.10, f*.10, GRAN, hexl('#c9c3b6'), 'fudlr'); pillow(p(0, y0+.10, .06), u*(w/2), f*.09, .09, max(4, int(w/.8)), 2, i+l['seed'])
        y0 += h
    bt = jet*(fl-1); jf = lambda i: jet*i
    if not back and not ror: ph = r.uniform(.25, .7); S.box(p(0, ph/2, .05), u*(w/2+.02), up*(ph/2), f*.09, STONE, hexl(jit('#a29d94', r, .02, .3, .12)), 'fulr')
    if not back:
        for s in (-1, 1):                            # corners: boards, quoins or pilasters
            if stone and D[4]:
                for k in range(int(E/.42)): S.box(p(s*(w/2-(.17 if k % 2 else .11)), .21+k*.42, .02), u*(.17 if k % 2 else .11), up*.19, f*.04, GRAN, hexl('#c4beb1')*(.85+.2*r.random()), 'flr')
            else: S.box(p(s*(w/2-.09), E/2, bt/2+.03), u*(.10 if not D[5] else .16), up*(E/2), f*(.05+bt/2), PLAIN if not stone else PLAST, T if not stone else np.clip(col*1.35, 0, .85), 'flr')
        if wall == PLAST and D[6] and fl > 1:        # timber frame over the upper floors
            tb = hexl(str(r.choice(['#3a261a', '#4f3524', '#2a2622', '#5a2a1e']))); y = hf[0]; n = max(3, int(w/1.5)); sty = int(r.integers(3))
            for i in range(1, fl):
                h = hf[i]; xs = np.linspace(-w/2+.1, w/2-.1, n+1)
                for yy in (y+.08, y+.62, y+h-.1): beam(p(-w/2, yy, .0), p(w/2, yy, .0), f, .16, .045, BOARD, tb)
                for j, x in enumerate(xs):
                    beam(p(x, y, .0), p(x, y+h, .0), f, .15, .04, BOARD, tb)
                    if j < n and (sty == 0 or (sty == 1 and j in (0, n-1)) or (sty == 2 and j % 2 == 0)): a, b = (xs[j], xs[j+1]) if j % 2 == 0 else (xs[j+1], xs[j]); beam(p(a, y+.1, .0), p(b, y+.6, .0), f, .12, .035, BOARD, tb)
                y += h
        elif stone and D[6]: [S.box(p(x, E/2+h0/2, .03), u*.14, up*(E-h0)/2, f*.05, PLAST, np.clip(col*1.3, 0, .85), 'flr') for x in np.linspace(-w/2+.1, w/2-.1, 3 if w < 9 else 4)[1:-1] if fl > 1]
    ns = max(2, int(d/2.2)) if not back else 1; ms = max(2, int(E/2.0)) if not back else 1
    for s in (-1, 1): X, Y = np.meshgrid(np.linspace(0, -d, ns+1) if s > 0 else np.linspace(-d, 0, ns+1), np.linspace(0, E, ms+1)); S.grid(p(s*w/2, 0, 0)+X[..., None]*f+Y[..., None]*up, wall, col*.9, N_=u*s, rough=rough)
    X, Y = np.meshgrid(np.linspace(w/2, -w/2, 3), np.linspace(0, E, ms+1)); S.grid(p(0, 0, -d)+X[..., None]*u+Y[..., None]*up, wall, col*.9, N_=-f, rough=rough)
    tl, tc = [(TILE, '#f0c4aa'), (TILE, '#c98f78'), (SHING, '#b8c2cc'), (SHING, '#a48a76'), (TILE, '#8a929c'), (COPPER, '#b8c4bc') if stone and D[7] else (SHING, '#8a949e')][l['roof']]; tc = hexl(jit(tc, r, .012, .15, .15)); th, bare, sd = l['snow'], l['bare'], l['seed']
    slab = lambda a, b, q1, q0, n, m, s: snowslab(a, b, q1, q0, th, n, m, sd+s, bare, tl, tc); wins = []; q_ = l['pitch']
    if side:                                         # ridge along the street
        hw = d/2; zc = -hw; rise = hw*(.72+.36*q_); ov = .42; prof = [(1, 0), (0, 1)] if gd != 'mansard' else [(1, 0), (.70, .62), (0, 1)]; e_ = lambda k: E+rise*k
        for (a0, k0), (a1, k1) in zip(prof, prof[1:]):
            ex = ov/hw if k0 == 0 else 0; sl = (k1-k0)*rise/((a0-a1)*hw)
            for s in (-1, 1):
                A = [p(-w/2-.06, e_(k0)-ex*hw*sl*.6, zc+s*(hw*a0+ex*hw)), p(w/2+.06, e_(k0)-ex*hw*sl*.6, zc+s*(hw*a0+ex*hw)), p(w/2+.06, e_(k1), zc+s*hw*a1), p(-w/2-.06, e_(k1), zc+s*hw*a1)]; A = A if s > 0 else [A[1], A[0], A[3], A[2]]; slab(*A, max(5, int(w)) if not back else 5, (6 if len(prof) == 2 else 4) if not back else 4, s*.3+k0)
        for s in (-1, 1): A = [p(s*w/2, e_(k), zc+hw*a) for a, k in prof]+[p(s*w/2, e_(k), zc-hw*a) for a, k in prof[::-1][1:]]; A = A[::-1] if s < 0 else A; A = np.array(A); I_ = [q for i in range(1, len(A)-1) for q in (0, i, i+1)]; n_ = np.cross(A[1]-A[0], A[2]-A[0])@(u*s); S.add(A, u*s, I_ if n_ > 0 else I_[::-1], wall, col*.9, rough=rough)
        if not back:
            S.box(p(0, E-.12, .14), u*(w/2+.05), up*.14, f*.20, GRAN if stone else PLAIN, T*.9 if not stone else hexl('#cfc9bc'), 'fdlr'); [put('icicles' if r.random() < .5 else 'icicles2', p(x, E-.33, ov+.10), yaw, (1, r.uniform(.5, 1.4), 1), seed=r.random()) for x in np.arange(-w/2+1, w/2-.9, 2.0) if r.random() < .75]
            cw = 0.
            if gd == 'cross':                        # central gabled bay
                cw = w*r.uniform(.36, .46); ch = r.uniform(1.6, 2.6); cr = cw/2*r.uniform(.9, 1.35); B_ = .32; P = [p(-cw/2, 0, B_), p(cw/2, 0, B_), p(cw/2, E+ch, B_), p(0, E+ch+cr, B_), p(-cw/2, E+ch, B_)]; prism(P, f, B_+3.2, wall, col, rough=rough); gb = hw*.9
                for s in (-1, 1): a, b = p(s*(cw/2+.25), E+ch-.25*2*cr/cw, B_+.35), p(s*(cw/2+.25), E+ch-.25*2*cr/cw, -gb); q0, q1 = p(0, E+ch+cr, B_+.35), p(0, E+ch+cr, -gb); slab(*((a, b, q1, q0) if s > 0 else (b, a, q0, q1)), 6, 5, s); beam(a-up*.05-f*.03, q0-up*.05-f*.03, f, .2, .035, PLAIN, T)
                wins += [(s*cw*.2, E+.5, B_, 'w_case', .82, .95) for s in (-1, 1)] if cw > 3.2 else [(0, E+.5, B_, 'w_arch', 1, .95)]; wins.append((0, E+ch+.1, B_, 'w_small', .8, .8))
            dv = ['dormer', 'dormer2', 'dormer3'][int(r.integers(3))]; dw = 2.7 if dv != 'dormer2' else 3.4; nd = int(np.clip((w-1.0)//dw, 1, 4)); z_ = -.45 if gd != 'mansard' else -.05; dy = (rise/hw)*.45 if gd != 'mansard' else .55; ds_ = r.uniform(.82, 1.12), r.uniform(.85, 1.2)
            for x in (np.arange(nd)-(nd-1)/2)*(w/nd): (abs(x) > cw/2+.8 or not cw) and put(dv, p(x+r.normal(0, .05), E+dy, z_), yaw, (ds_[0]*r.uniform(.95, 1.05), ds_[1]*r.uniform(.95, 1.05), 1), jit(trim, r, .01, .08, .05), l['col'], r.random(), int(r.random() < .7))
        ridge = lambda t: (p((t-.5)*w*.7, E+rise, zc))
    else:
        hw = w/2; prof = {'gambrel': [(1, 0), (.62, .60), (0, 1)], 'sweep': [(1, 0), (.70, .20), (0, 1)]}.get(gd, [(1, 0), (0, 1)]); rise = hw*({'gambrel': 1.25, 'sweep': 1.5}.get(gd, 1.1)+.45*q_); ov = .0 if par else r.uniform(.35, .65); os_ = .32 if not par else .12; b0, b1 = (bt+ov, -d-.3) if not par else (-.30, -d-.3); clip = .62 if gd == 'half' else 0; hipb = 1.5; e_ = lambda k: E+rise*k
        for (a0, k0), (a1, k1) in zip(prof, prof[1:]):
            ex = os_ if k0 == 0 else 0; sl = (k1-k0)*rise/((a0-a1)*hw)
            for s in (-1, 1):
                seg = [((a0, k0), (a1, k1), b0, b0, ex)] if not clip else [((1, 0), (1-clip, clip), b0, b0, ex), ((1-clip, clip), (0, 1), b0, b0-hipb, 0)]
                for (x0, y_0), (x1, y_1), z0, z1, e in seg: a, b = p(s*(hw*x0+e), e_(y_0)-e*sl, z0), p(s*(hw*x0+e), e_(y_0)-e*sl, b1); q0, q1 = p(s*hw*x1, e_(y_1), z1), p(s*hw*x1, e_(y_1), b1); slab(*((a, b, q1, q0) if s > 0 else (b, a, q0, q1)), max(5, int(d/1.1)) if not back else 5, (7 if len(prof) == 2 and not clip else 4) if not back else 4, s*.3+k0+z1)
        if clip: q = p(0, e_(1), b0-hipb); slab(p(-hw*(1-clip)-.05, e_(clip)-.05, b0+.06), p(hw*(1-clip)+.05, e_(clip)-.05, b0+.06), q+u*.02, q-u*.02, 6, 4, 9)
        A = [p(-hw*a, e_(k), -d) for a, k in prof]+[p(hw*a, e_(k), -d) for a, k in prof[::-1][1:]]; I_ = [q for i in range(1, len(A)-1) for q in (0, i+1, i)]; S.add(A, -f, I_[::-1] if np.cross(A[1]-A[0], A[2]-A[0])@f < 0 else I_, wall, col*.9, rough=rough)
        if par: ys, hs = curve(gd, w, r); rs = rise*(r.uniform(1.0, 1.12) if gd != 'neck' else 1.12); ys = [E+y*rs for y in ys]; hs = [h*hw for h in hs]
        else: t = np.unique(np.r_[np.linspace(0, 1 if not clip else clip, 6 if not back else 2), [k for a, k in prof if k <= (clip or 1)]]); ys = list(E+t*rise); hs = [hw*np.interp(k, [q[1] for q in prof], [q[0] for q in prof]) for k in t]
        m = 5 if not back else 2; Pg = np.array([[p(h*q, y, bt) for q in np.linspace(-1, 1, m)] for y, h in zip(ys, hs)]); gc = col if back or not D[8] or stone else np.clip(hexl(jit(l['col'], r, .03, .3, .3)), .02, .8); S.grid(Pg, wall if D[8] == 0 or not stone or back else PLAST, gc, N_=f, rough=rough)
        if par:
            S.grid(Pg[:, ::-1]-f*.34, wall, col*.8, N_=-f, rough=rough); cc = hexl(jit('#cfc9bc', r, .02, .3, .1))
            for s in (-1, 1):
                for i in range(len(ys)-1):
                    a, b = p(s*hs[i], ys[i], bt-.17), p(s*hs[i+1], ys[i+1], bt-.17); t_ = b-a; ln = np.linalg.norm(t_)
                    if ln < .03: continue
                    nn = np.cross(t_/ln, f); nn = nn if nn@(u*s*.6+up*.4) > 0 else -nn; S.box((a+b)/2+nn*.05, t_/2*1.04, nn*.07, f*.24*np.sign((np.cross(t_, nn))@f), GRAN, cc, 'fbu')
                    if abs(t_[1]) < ln*.75: tt = t_ if (t_@u) > 0 else -t_; pillow((a+b)/2+nn*.12, tt/2*1.05, f*.22, .1+th*.4, 4, 2, i+sd)
                if gd == 'step':
                    k = len(ys)//2
                    for i in range(k): x0, x1 = hs[2*i], (hs[2*i+2] if i < k-1 else 0); y = ys[2*i+1]; S.box(p(s*(x0+x1)/2, y+.05, bt-.17), u*((x0-x1)/2+.05), up*.06, f*.25, GRAN, cc, 'fbulrd'); pillow(p(s*(x0+x1)/2, y+.11, bt-.17), u*((x0-x1)/2+.04), f*.23, .1+th*.45, 4, 3, i*2+sd)
                if gd in ('tri', 'neck') or D[9]: q = p(s*(hw-.15), E+.1, bt-.17); S.box(q+up*.3, u*.13, up*.35, f*.13, GRAN, cc); S.octa([q+up*.85], .17, cc, 0.); pillow(q+up*.66, u*.15, f*.15, .1, 3, 3, s)
            top = p(0, ys[-1]+.08, bt-.17); k = int(r.integers(4)); S.box(top+up*.2, u*.14, up*.24, f*.14, GRAN, cc)
            if k == 0: S.octa([top+up*.6], .18, hexl('#c79a45'), 0.)
            elif k == 1: S.box(top+up*.75, u*.02, up*.5, f*.02, IRON, IRC); S.box(top+up*1.05+u*.12, u*.3, up*.10, f*.01, IRON, hexl('#c79a45'), rough=70)
            elif k == 2: S.octa([top+up*.52, top+up*.72], [.13, .08], cc, 0.); 
        elif not back:
            for s in (-1, 1):                        # barge boards follow the roof line
                pts = [(hw+os_, -os_*(prof[1][1]*rise/((1-prof[1][0])*hw)))]+[(a*hw, k*rise) for a, k in prof[1:]] if not clip else [(hw+os_, -os_*rise/hw), (hw*(1-clip), clip*rise)]
                for (x0, y_0), (x1, y_1) in zip(pts, pts[1:]): beam(p(s*x0, E+y_0-.10, bt+ov-.03), p(s*x1, E+y_1-.10, bt+ov-.03), f, .24 if not D[9] else .34, .035, PLAIN, T)
            if not clip and D[2]: S.box(p(0, E+rise-.6, bt+ov-.05), u*(.42+.3*q_), up*.05, f*.05, PLAIN, T); S.box(p(0, E+rise+.25, bt+ov-.05), u*.05, up*.6, f*.05, PLAIN, T); [beam(p(0, E+rise-1.3, bt+ov-.05), p(s*.5, E+rise-.6, bt+ov-.05), f, .09, .04, PLAIN, T) for s in (-1, 1)] if D[3] else None
        room = lambda y: np.interp(y, ys, hs)*(1. if not par else .95); yy = E+r.uniform(.3, .6)
        if gd == 'hoist' and not back: put('d_hoist', p(0, yy+.1, bt), yaw, (min(1.15, w/8.5), r.uniform(.9, 1.1), 1), trim, shut, r.random()); put('hoist', p(0, E+rise-.75, bt+.0), yaw, (1, 1, 1)); wins += [(s*min(room(yy+1.)-.6, w*.27), yy, bt, 'w_small', 1, 1) for s in (-1, 1)] if room(yy+1) > 1.9 else []
        elif not back:                               # attic windows wherever the outline leaves room
            k = int(r.integers(4)); y = yy; lv = 0
            while y+1.6 < ys[-1] and lv < 3:
                R_ = room(y+1.7)-.25; n = min(3, int(R_*2/1.45)) if not (k == 0 and lv == 0) else 1
                if n < 1: (y+.95 < ys[-1] and room(y+1.)-.2 > .45) and wins.append((0, y, bt, 'w_small', 1, 1)); break
                t_ = 'w_arch' if (stone and k in (1, 2)) or n == 1 else 'w_case'; [wins.append((x, y, bt, t_, .82, .84)) for x in (np.arange(n)-(n-1)/2)*min(2*R_/n, 1.75)]; y += r.uniform(2.1, 2.7); lv += 1
        else: wins.append((0, E+.4, bt, 'w_small', 1.2, 1.2))
        ridge = lambda t: p(0, E+rise, -1.6-(d-3.2)*t)
    # storeys of windows: five rhythms, five window families
    WT = [('w_tall', 'w_case'), ('w_shut', 'w_shut'), ('w_case', 'w_case'), ('w_arch', 'w_case'), ('w_tall', 'w_arch')][l['wt'] if stone else l['wt'] % 3]; WT = ('w_case',)*2 if back or (ror and WT[0] != 'w_shut') else WT; GW = dict(w_tall=1.95, w_shut=2.3, w_case=1.7, w_arch=1.65); sy_ = r.uniform(.86, 1.12); sx_ = r.uniform(.84, 1.12); used = []
    def xs_(t, rh):
        pit = GW[t]*sx_+.1; n = max(1, int((w-.5)//pit)); X = (np.arange(n)-(n-1)/2)*min(pit*1.18, (w-.5)/n)
        if rh == 1 and n >= 4: X = X+np.where(np.arange(n) % 2, -1, 1)*.16*(n % 2 == 0)
        elif rh == 2 and n >= 4: X = X[np.abs(np.arange(n)-(n-1)/2) != .5] if n % 2 == 0 else np.delete(X, [n//2-1, n//2+1]) if n >= 5 else X
        elif rh == 3 and n >= 3: X = X[::2] if n % 2 else X
        elif rh == 4 and n >= 3: X = X+np.sign(X)*.12
        return X
    y0 = hf[0]; cb = (w*.23 if gd == 'cross' else 0); ob = None
    if not back and not ror and not cb and fl > 2 and w > 6.4 and D[5] and not jet:
        ow = r.uniform(1.9, 2.6); ox = float(r.choice([0, -1, 1]))*(w/2-ow/2-.5); of = (1, min(fl-1, 1+int(r.integers(1, 3)))); y_ = sum(hf[:of[0]]); y1_ = sum(hf[:of[1]+1]) if of[1] < fl-1 else sum(hf[:fl])-.35; oriel(p, u, f, ox, y_+.25, y1_-.15, ow, .75, wall, np.clip(hexl(jit(l['col'], r, .03, .2, .2))*1.25, .02, .8) if D[9] else col, trim, yaw, put); ob = (ox, ow/2+.55, of)
        yq = y_
        for i in range(of[0], of[1]+1): wins.append((ox, yq+.72, .75, 'w_case', 1.0, .9)); yq += hf[i]
    for i in range(1, fl):
        t = WT[0] if i < fl-1 else WT[1]
        for x in xs_(t, l['rh']):
            if (cb and abs(x) < cb+.55) or (ob and ob[2][0] <= i <= ob[2][1] and abs(x-ob[0]) < ob[1]): continue
            wins.append((x, y0+(.62 if t == 'w_tall' else .78), jf(i), t, sx_, min(sy_, (hf[i]-1.0)/1.5) if t != 'w_tall' else min(sy_, (hf[i]-.95)/1.9)))
        if cb: wins.append((0, y0+.78, .32, 'w_case', 1.1, min(1, (hf[i]-1)/1.5)))
        y0 += hf[i]
    if back:
        y0 = 0
        for i in range(fl): [wins.append((x, y0+.9, 0, 'w_case', 1, 1)) for x in xs_('w_case', 0)]; y0 += hf[i]
    elif ror: s = 1 if D[1] else -1; put('d_plank', p(-w*.22*s, 0, 0), yaw, (r.uniform(.9, 1.2), 1, 1), trim, door, r.random()); wins += [(w*.12*s, .95, 0, 'w_case', 1, .95), (w*.33*s, .95, 0, 'w_case', 1, .95)][:2 if w > 7.6 else 1]
    else:                                            # ground floor: shop, workshop or home
        B_ = .32 if cb else 0; slots = max(2, int(w//2.75)) if shop else max(2, int((w-.5)//2.0)); X = (np.arange(slots)-(slots-1)/2)*(w-.2)/slots; k = int(r.integers(slots)) if not shop else int(r.choice([0, slots-1, slots//2])); aw = shop and D[8]; named = False; c1, c2 = hexl(jit(str(r.choice(['#a3271c', '#1f5a4a', '#c98a2b', '#2c4766', '#7a2238', '#5a6a3a'])), r))*1.2, hexl(str(r.choice(['#efe6d2', '#e6d3a4', '#dfe4e2']))); fg = str(r.choice(['#ffd98a', '#f4ead0', '#ffcf70', '#ffffff', '#ffe2a8'])); fdark = sum(hexl(door)) > .9
        for j, x in enumerate(X):
            b = B_ if abs(x) < cb else 0
            if j == k:
                put('d_panel' if stone or shop else 'd_plank', p(x, .02, b), yaw, (r.uniform(.92, 1.08), r.uniform(.95, 1.06), 1), trim, door, r.random(), 1)
                if D[7]: q = p(x, 3.05, b); prism([q-u*.95+f*.95, q+u*.95+f*.95, q+u*.95+f*.95+up*.1, q+f*.95+up*.55, q-u*.95+f*.95+up*.1], f, .95, PLAIN if not stone else COPPER, T if not stone else V3(.8, .8, .8)); pillow(q+up*.33+f*.48, u*.9, f*.47, .3, 7, 4, x); [beam(q+u*s*.8+f*.05-up*.7, q+u*s*.8+f*.85, u, .09, .04, BOARD, hexl('#4a3526')) for s in (-1, 1)]
            elif shop:
                s_ = min(1.15, (w-.2)/slots/2.62); sy = r.uniform(.94, 1.04); wins.append((x, .82, b, 'w_shop', s_, sy)); q = p(x, .82+2.215*sy, b+.352); (sign('main', q, yaw, 2.62*s_, .335*sy, '#2a1c14' if fdark else fg, r) and not named and not (named := False)) if not named else (r.random() < .55 and sign('goods', q, yaw, 2.62*s_, .335*sy, '#2a1c14' if fdark else fg, r)); named = True
                if aw: shop_awning(lambda a_, y_, b_: p(a_, y_, b_+b+.27), u, f, x, .82+2.05*sy, 2.5*s_, r.uniform(.8, 1.1), c1, c2, r)
            else: t = WT[0] if WT[0] != 'w_tall' else 'w_case'; wins.append((x, r.uniform(1.0, 1.1), b, t, sx_*.95, .98))
        y = hf[0]
        if D[4] and fl > 1 and not cb: n = max(2, int(w/2.6)); swags(p(-w/2+.1, y+.18, jf(1)), p(w/2-.1, y+.18, jf(1)), f, n, r.uniform(.18, .4), .06, r.uniform(.3, .5), [(hexl('#ffc277'),), (hexl('#ffc277'), hexl('#ff5a36')), (hexl('#fff0d4'),), (hexl('#ffc277'), hexl('#ffc277'), hexl('#7fe0c0'))][int(r.integers(4))])
        if D[0] and not side and not par and D[6]:   # light curtain hanging from the gable
            for s in (-1, 1):
                a, b = p(s*(hw+os_-.05), E-.4, bt+ov+.02), p(0, E+rise*(clip or 1)-.3, bt+ov+.02)
                if clip: b = p(s*hw*(1-clip), E+rise*clip-.3, bt+ov+.02)
                n = int(np.linalg.norm(b-a)/.34); t = (np.arange(n)+.5)/n; S.octa(a+(b-a)*t[:, None]-up*r.uniform(0, .5, n)[:, None], .035, hexl('#ffd9a0'), 8.)
        if r.random() < .16 and not side: ornament(int(r.integers(12)), p(0, E+rise*.30+.0, bt+.35), u, up, r.uniform(.5, .8), hexl(str(r.choice(['#ffcf80', '#ffe9c4', '#ffb060', '#ff8a5a']))))
        if wall == BRICK and D[3]:                   # wall anchors
            for i in range(1, fl+1): y = sum(hf[:i])-.25; [S.tube([p(x-.12, y-.28, .05), p(x+.08, y-.1, .05), p(x-.08, y+.1, .05), p(x+.12, y+.28, .05)], .022, IRON, IRC, 4) for x in np.linspace(-w/2+.5, w/2-.5, 4)]
        if D[2] and D[9] and fl > 2 and not ob and not cb and r.random() < .8:  # long winter banner
            x = r.choice([-1, 1])*(w/2-.55); y1 = E-.4; ln = r.uniform(2.4, 4.); cb_ = hexl(jit(str(r.choice(['#8a1c18', '#1f4a44', '#24405c', '#b07a24', '#5a2a4a'])), r)); q = lambda v, a: p(x+a, y1-ln*v, .5+bt+.10*math.sin(v*5+sd)); S.tube([p(x, y1+.05, bt), p(x, y1+.05, bt+.95)], .025, IRON, IRC, 5)
            A = np.array([[p(x, y1-ln*v, bt+b+.03*math.sin(v*6+b*4)) for b in np.linspace(.12, .9, 4)] for v in np.linspace(1, 0, 7)]); S.grid(A, CLOTH, cb_); S.grid(A[:, ::-1], CLOTH, cb_); e = p(x, y1-ln*.3, bt+.5); [ornament(k_, e+u*s*.05, f*s, up, .26, hexl('#ffd98a')*.5, 1.2, .018) for s in (-1, 1) for k_ in [int(sd % 12)]]
    for wl in (-1, 1, 0):                            # side and rear walls that nothing hides get windows of their own
        of_ = u*wl if wl else -f; al = f if wl else u; ln_ = d if wl else w; o_ = c-f*d/2+of_*((w if wl else d)/2); pit_ = r.uniform(2.3, 3.4); n_ = max(1, int((ln_-1.4)/pit_)); hs_ = [(sum(hf[:i])+(.95 if i == 0 else .8), i) for i in range(fl)]+([(E+.5, 9)] if not wl and not side else [])
        for y_, i in hs_:
            for t_ in ((np.arange(n_)-(n_-1)/2)*pit_ if i < 9 else [0.]):
                q = o_+al*t_+up*y_; e_q = q+of_*1.6; g_ = [int(np.clip((v+H2)/CELL, 0, N-1)) for v in (e_q[2], e_q[0])]
                if LOT[g_[0], g_[1]] >= 0 or min(R[g_[0], g_[1]], SQ[g_[0], g_[1]]) > 38 or r.random() < .25: continue
                lit = int(r.random() < .6)
                if back: S.box(q+up*.7+of_*.05, np.cross(up, of_)*.45, up*.6, of_*.03, PLAIN, hexl('#ffb055') if lit else hexl('#141a26'), 'f', emit=(r.uniform(.5, 1.1) if lit else 0), rough=60); S.box(q+up*.7+of_*.03, np.cross(up, of_)*.56, up*.72, of_*.03, PLAIN, T*.8, 'f')
                else: put('w_case' if r.random() < .75 else 'w_small', q, math.atan2(of_[0], of_[2]), (r.uniform(.8, 1), r.uniform(.8, .98), 1), trim, shut, r.random(), lit); lit and WINL.append((*q, *of_, .9, 1.3, 1.))
    plit = r.uniform(.35, .92)
    for x, y, b, t, sx, sy in wins:
        lit = int(r.random() < (.98 if t == 'w_shop' else plit if not back else .5)); q = p(x, y, b); acc = door if t == 'w_shop' else shut
        if back: S.box(q+up*.75+f*.05, u*.5, up*.7, f*.03, PLAIN, hexl('#ffb055') if lit else hexl('#141a26'), 'f', emit=(r.uniform(.5, 1.1) if lit else 0), rough=60); S.box(q+up*.75+f*.03, u*.62, up*.83, f*.03, PLAIN, T*.8, 'f')
        else: put(t, q, yaw, (sx, sy, 1), trim, acc, r.random(), lit)
        if lit and not back: WINL.append((*q, *f, sx*(2.3 if t == 'w_shop' else 1.), sy*(2.0 if t == 'w_shop' else 1.5), 2.3 if t == 'w_shop' else 1.))
    for k in range(1 if back or r.random() < .5 else 2+(r.random() < .25)):
        q = ridge(r.uniform(.12, .4)+.3*k); put('chimney', q+up*r.uniform(-.1, .2)+(u if not side else f)*r.normal(0, .15), yaw+(math.pi/2 if r.random() < .5 else 0), (r.uniform(.8, 1.5), r.uniform(.8, 1.5), r.uniform(.8, 1.35)), jit('#ffffff', r, .1, .1, .1), '#ffffff', r.random())
        if r.random() < (.30 if back else .5): SMOKE.append([round(float(q[0]), 2), round(float(q[1]+1.6), 2), round(float(q[2]), 2), round(float(r.random()), 3)])
    if shop and D[1]:                                # wrought-iron hanging sign
        x = r.choice([-1, 1])*(w/2-.35); q = p(x, 3.6, 0); S.tube([q, q+f*.95], .018, IRON, IRC, 5); S.tube([q-up*.35, q+f*.35-up*.12, q+f*.7], .012, IRON, IRC, 4); o = q+f*.62-up*.48; S.tube([q+f*.62, o+up*.25], .008, IRON, IRC, 3); k = int(sd*7 % 12); bc = hexl(door)*1.5
        S.box(o, f*.33, up*.30, u*.015, PLANK, bc, rough=90); [ornament(k, o+u*s*.03, f*s, up, .22, hexl('#e0b050'), .8, .014) for s in (-1, 1)]; pillow(q+f*.5+up*.018, f*.45, u*.03, .05, 5, 2, sd)
for l in L['lots']: house(l)
print('houses', S.n)
# ---------------- pavements and ploughed kerb banks: strips swept along the kerb line
gz, gx = np.gradient(R, CELL)
def nrm(P): g = np.stack([samp(gx, P), samp(gz, P)], -1); return g/(np.linalg.norm(g, axis=-1, keepdims=True)+1e-9)
OPEN = L['open']; isop = lambda P, m=0: np.any([rect(P, (o[0]-m, o[1]-3, o[2]+m, o[3]+4)) < 0 for o in OPEN], 0)
OFF = np.array([-.35, -.12, .05, .25, .5, .8, 1.15, 1.6, 2.2, 3.0, 4.3]); HT = np.array([-.03, .06, .17, .27, .33, .30, .22, .17, .155, .15, .14])
parapets = []
for C in contourpy.contour_generator(AX, AX, R).lines(0.):
    if np.hypot(*np.diff(C, axis=0).T).sum() < 12: continue
    closed = np.allclose(C[0], C[-1]); C = resample(C[:-1] if closed else C, closed, 1.0); C = np.vstack([C, C[:1]]) if closed else C; g = nrm(C); ok = (samp(SQ, C) > .3) & ~isop(C); wat = (samp(CA, C) < 1.0) & (C[:, 1] < 150); 
    for mask, kind in ((ok & ~wat, 'bank'), (ok & wat, 'para')):
        i = 0
        while i < len(C):
            if not mask[i]: i += 1; continue
            j = i
            while j < len(C) and mask[j]: j += 1
            q = slice(max(0, i-1), min(len(C), j+1)); Q, gg = C[q], g[q]; i = j
            if len(Q) < 3: continue
            if kind == 'para': parapets.append(Q+gg*.45); continue
            s = np.arange(len(Q)); P = Q[:, None]+gg[:, None]*OFF[None, :, None]; X, Zz = P[..., 0], P[..., 1]; amp = np.clip(1+.9*fbm(X*.16, 3., Zz*.16)*2+.35*vn(X*.9, 1., Zz*.9), .35, 2.4); amp = np.where(OFF > 2., 1, amp); e = np.minimum(1, np.minimum(s, len(Q)-1-s)/2.)[:, None]; H = np.where(OFF < 2., np.minimum(HT, .15) if 0 else HT, HT)*(amp*e+(1-e)*.4)+.035*vn(X*1.7, 5., Zz*1.7)*(OFF > -.1); south = (Q[:, 1] > 148.5) & (np.abs(Q[:, 0]) < 330); P3 = np.stack([X, np.where(OFF < -.2, -.04, H), Zz], -1)
            kk = 8 if False else len(OFF)
            if south.mean() > .5: P3 = P3[:, :8]; 
            S.grid(P3, SNOW, WHITE*.98, flip=False) if np.cross(P3[1, 0]-P3[0, 0], P3[0, 3]-P3[0, 0])[1] < 0 else S.grid(P3[:, ::-1], SNOW, WHITE*.98)
def wallline(Q, h, t, layer, col, cap=.20):
    """stone parapet swept along a line, coping and snow on top"""
    T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]+1e-9; n = np.stack([-T[:, 1], T[:, 0]], 1); prof = [(-t, 0), (-t, h), (-t-.07, h), (-t-.07, h+.12), (t+.07, h+.12), (t+.07, h), (t, h), (t, 0)]
    for (a, y0), (b, y1) in zip(prof, prof[1:]): P = np.stack([np.concatenate([(Q+n*a), np.full((len(Q), 1), y0)], 1), np.concatenate([(Q+n*b), np.full((len(Q), 1), y1)], 1)], 0)[..., [0, 2, 1]]; S.grid(P, layer if y0 == 0 or y1 == 0 else GRAN, col, smooth=False, flip=True)
    k = np.linspace(-1, 1, 6); P = Q[:, None]+n[:, None]*(k*(t+.06))[None, :, None]; H = h+.11+cap*(1-np.abs(k)**4)**.5*(1+.4*vn(P[..., 0]*1.3, 2., P[..., 1]*1.3)); S.grid(np.stack([P[..., 0], H, P[..., 1]], -1), SNOW, WHITE)
for Q in parapets: wallline(Q, .85, .22, STONE, hexl('#b5b0a5'))
Tc = tangents(net.canal, False); Nc = np.stack([-Tc[:, 1], Tc[:, 0]], 1)
for s in (-1, 1):
    Q = net.canal+Nc*s*(CANW/2+.35); m = (samp(R, Q) > .6) & (Q[:, 1] < 131); i = 0
    while i < len(Q):
        if not m[i]: i += 1; continue
        j = i
        while j < len(Q) and m[j]: j += 1
        if j-i > 4: wallline(Q[i:j], .75, .22, STONE, hexl('#b5b0a5'))
        i = j
# ---------------- quay apron: tram rails, coping, mooring edge
qx = np.arange(-352, 352.1, 1.6)
def runs(m):
    i = 0
    while i < len(m):
        if not m[i]: i += 1; continue
        j = i
        while j < len(m) and m[j]: j += 1
        yield i, j; i = j
qm = ~np.array([isop(np.array([x, 160.]), .8) for x in qx]) & (np.abs(qx) < 349)
for i, j in runs(qm):
    x = qx[i:j]
    for zs, hs in ((np.array([153.95, 154.3, 154.8, 155.6, 156.6, 157.5, 158.5]), np.array([-.02, .12, .26, .20, .16, .15, .17])), (np.array([150.3, 150.6, 151.1]), np.array([.17, .10, -.02]))):
        X, Zz = np.meshgrid(x, zs); H = hs[:, None]*(1+.5*vn(X*.5, 1., Zz*.7))+.02*vn(X*2, 3., Zz*2); S.grid(np.stack([X, H, Zz], -1), SNOW, WHITE*.98, flip=True)
    if x[-1]-x[0] > 3:
        a, b = x[0]-.4, x[-1]+.4; S.box(((a+b)/2, .19, 158.9), ((b-a)/2, 0, 0), (0, .19, 0), (0, 0, .42), GRAN, hexl('#b5b0a5'), 'fblr'); n_ = max(6, int((b-a)/1.1)); pillow(((a+b)/2, .37, 158.9), ((b-a)/2, 0, 0), (0, 0, .43), .13, n_, 3, a)
RAIL = 152.6; steel = hexl('#9aa3ab')
for off in (-.72, .72):
    for w_, y, z_ in ((.035, .030, 0), (.03, .022, .085)): X = np.linspace(-352, 352, 89); S.grid(np.stack([np.stack([X, X*0+y, X*0+RAIL+off+z_*np.sign(off)*-1+q*w_], -1) for q in (-1, 1)]), IRON, steel if z_ == 0 else steel*.12, flip=True, N_=np.array([0, 1., 0]), rough=45)
X = np.arange(-345, 346, 3.); S.tube(np.stack([X, 5.45-.10*np.abs(np.sin((X+296)/21*np.pi)), X*0+RAIL], -1), .012, IRON, hexl('#20242a'), 3)
for q in L['props']['post2']: S.tube([(q[0], 5.15, q[2]), (q[0], 5.62, RAIL+1.6), (q[0], 5.5, RAIL)], .022, IRON, hexl('#1c2024'), 4)
# ---------------- yards, churchyard, shores: one snow blanket on a 2 m grid
g2 = np.arange(-360, 360.1, 2.); GX, GZ = np.meshgrid(g2, g2); Pq = np.stack([GX, GZ], -1); r_, s_, i_, c_ = (samp(A, Pq) for A in (R, SQ, IC, CA)); lotm = LOT[np.clip(((GZ+H2)/CELL).astype(int), 0, N-1), np.clip(((GX+H2)/CELL).astype(int), 0, N-1)] >= 0
H = .13+.10*fbm(GX*.09, 0, GZ*.09)*2+.05*vn(GX*.4, 2., GZ*.4); ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); shore = ss(1.5, 11, i_)*(GZ > 164)*(GZ < 335); H += shore*(.55+.5*vn(GX*.12, 7., GZ*.12)); H = np.where(r_ < 5.5, np.minimum(H, .13), H); H = np.where((i_ < 3) & (GZ > 160), -.02, H)
bw = np.exp(-((GZ-332)/4.2)**2)*ss(-275, -262, GX)*ss(262, 250, GX); H += bw*(1.5+.8*vn(GX*.35, 0, GZ*.35)); H = np.where((GZ > 338), .16+.1*vn(GX*.1, 0, GZ*.1), H)
cc = np.hypot(GX-L['church'][0], (GZ-L['church'][1])*1.1); H += .45*ss(34, 12, cc)*(r_ > 6)
bad = (r_ < 3.35) | (s_ < 1.2) | ((GZ > 164) & (i_ < 1.2)) | (c_ < 1.0) | ((GZ > 148) & (GZ < 165.) & (GZ > 148)) | lotm; cell = ~(bad[:-1, :-1] & bad[1:, :-1] & bad[:-1, 1:] & bad[1:, 1:]); hard = (r_ < 2.4) | (s_ < .2) | ((GZ > 146) & (GZ < 160.)) | (c_ < .3) | ((GZ > 164) & (i_ < .3)); cell &= ~(hard[:-1, :-1] | hard[1:, :-1] | hard[:-1, 1:] | hard[1:, 1:])
P = np.stack([GX, H, GZ], -1); du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); NN = np.cross(dv, du); NN /= np.linalg.norm(NN, axis=-1, keepdims=True); jz, jx = np.nonzero(cell); a = jz*len(g2)+jx; W_ = len(g2); I = np.stack([a, a+W_, a+W_+1, a, a+W_+1, a+1], 1); uq, inv = np.unique(I, return_inverse=True); S.add(P.reshape(-1, 3)[uq], NN.reshape(-1, 3)[uq], inv, SNOW, WHITE*.98); print('ground', len(uq))
# breakwater boulders
for k in range(420):
    x = rng.uniform(-255, 245); z = 332+rng.normal(0, 3.0); q = rng.uniform(.5, 1.3); t = np.linspace(0, 1, 4); a = np.linspace(0, 2*np.pi, 8); y0 = max(0, 1.7*math.exp(-((z-332)/4.2)**2)-.2); rr = np.array([1., .95, .62, 0])[:, None]*q*(1+.28*vn(a*2+k, t[:, None]*2, k*.3)); rr[:, -1] = rr[:, 0]; yy = y0+np.array([-.4, .35, .8, .95])[:, None]*q*np.ones_like(a); P = np.stack([x+rr*np.cos(a), yy, z+rr*np.sin(a)], -1); S.grid(P, GRAN, hexl('#8f8f8c'), flip=True); S.grid(P[1:]+np.array([0, .1, 0]), SNOW, WHITE, flip=True)
# ---------------- things strung over the streets
BC = [(BU,), (BU, BU, hexl('#ff5a36')), (hexl('#fff0d4'),), (BU, hexl('#7fe0c0'), BU), (hexl('#ffb050'), hexl('#fff0d4')), (BU, BU, BU, hexl('#6aa8ff'))]; OC = ['#ffcf80', '#ffe9c4', '#ffb060', '#ff8a5a', '#fff4e0', '#ffc070']
for k, h in enumerate(L['hang']):
    q = np.random.default_rng(900+k); a, b = V3(h['a'][0], h['y']+q.uniform(-.5, .6), h['a'][1]), V3(h['b'][0], h['y']+q.uniform(-.5, .6), h['b'][1]); m = (a+b)/2; yaw = math.atan2((b-a)[0], (b-a)[2]); ln = np.linalg.norm(b-a); U_ = (b-a)*[1, 0, 1]; U_ /= np.linalg.norm(U_); sg = q.uniform(.3, .8); bc = BC[int(q.integers(6))]; g_ = q.uniform(.06, .11)
    if h['kind'] == 0: rope(cat(a, b, sg*.7, 13), 1e3); put('hanglamp', m-V3(0, sg*.7+.62, 0), yaw)
    else:
        rope(cat(a, b, sg, 25), q.uniform(.3, .55), garland=g_ if q.random() < .75 else 0, cols=bc); n = int(q.choice([1, 1, 3, 2, 5])); n = n if ln > 9 else 1
        for i, t in enumerate((np.arange(n)+1)/(n+1)):
            s_ = q.uniform(.75, 1.15)*(1. if n < 3 else .62 if i != n//2 else .95); c_ = a+(b-a)*t; c_[1] -= sg*4*t*(1-t)+s_*1.15; o = int((k*5+i*7+q.integers(3)) % 12); ornament(o, c_, U_, V3(0, 1, 0), s_, hexl(OC[int(q.integers(6))])); S.tube([c_+V3(0, s_*.9, 0), c_+V3(0, s_*1.2, 0)], .012, IRON, IRC, 3)
        if q.random() < .4: [rope(cat(a+(b-a)*t, a+(b-a)*(t+.3), q.uniform(.6, 1.1), 13), q.uniform(.3, .5), cols=bc) for t in (.02, .68)]
tx, tz = L['tree']; pz = [V3(q[0], 6.35, q[1]) for q in L['poles']]
for i, q in enumerate(pz): d = q-V3(tx, 0, tz); d[1] = 0; d /= np.linalg.norm(d); rope(cat(V3(tx, 12.2, tz)+d*1.75, q, 1.5, 33), .5, br=.05); rope(cat(q, pz[(i+1) % 12], .9, 19), .42, garland=.07, br=.045)
print('static', S.n)
P, Nr, C, M, I = S.out(); print('tris', len(I)//3)
np.savez(WORK+'town.npz', P=P, N=Nr, C=C, M=M, I=I.astype(np.uint32)); np.save(WORK+'winl.npy', np.array(WINL, np.float32))
# ---------------- far world: mountains, fjord, hillside houses and forest
NA = 900; ang_ = np.arange(NA)/NA*2*np.pi; sq = 346/np.maximum(np.abs(np.cos(ang_)), np.abs(np.sin(ang_))); rr_ = np.r_[0, np.cumsum(1.052**np.arange(62))]; rr_ = rr_/rr_[-1]; X = np.cos(ang_)*(sq+(2300-sq)*rr_[:, None]); Zz = np.sin(ang_)*(sq+(2300-sq)*rr_[:, None])
def terrain(X, Zz):
    rad = np.hypot(X, Zz); ed = np.maximum(np.abs(X), np.abs(Zz)); wx, wz = X+90*vn(X/420, 1, Zz/420), Zz+90*vn(X/420, 5, Zz/420); ridge = 0; a = 1.; w = 1.
    for o in range(6): n = 1-np.abs(vn(wx/640*2.1**o+o*3.7, o*2.2, wz/640*2.1**o)); n = n*n; ridge = ridge+a*n*w; w = np.clip(n*1.5, 0, 1); a *= .52
    ang = np.arctan2(Zz, X); fj = ss(.95, .30, np.abs(ang-1.45)); start = 380+fj*760; m = ss(start, start+1000, rad)**1.15; foot = ss(352, 700, ed)*(1-fj)*(34+26*vn(X/170, 0, Zz/170)); h = foot+m*(150+430*(ridge/1.9)**1.7)+(1-fj)*ss(352, 420, ed)*6*fbm(X/60, 1, Zz/60); return np.maximum(h, 0)*ss(350, 372, ed)+.22, ridge
Hh, rdg = terrain(X, Zz); rim = np.hypot(X, Zz); Hh = Hh*(1-ss(1750, 2290, rim)**2)-ss(2200, 2300, rim)*8; P = np.stack([X, Hh, Zz], -1); Pw = np.concatenate([P[:, -1:], P, P[:, :1]], 1); du, dv = np.gradient(Pw, axis=1)[:, 1:-1], np.gradient(P, axis=0); NN = np.cross(du, dv); NN /= np.linalg.norm(NN, axis=-1, keepdims=True); NN *= np.sign(NN[..., 1:2]); jz, jx = np.meshgrid(np.arange(len(rr_)-1), np.arange(NA), indexing='ij'); a = (jz*NA+jx).ravel(); b = (jz*NA+(jx+1) % NA).ravel(); I = np.stack([a, b+NA, a+NA, a, b, b+NA], 1); t_ = P.reshape(-1, 3); q = I[NA*20]; I = I[:, ::-1] if np.cross(t_[I[NA*20, 1]]-t_[I[NA*20, 0]], t_[I[NA*20, 2]]-t_[I[NA*20, 0]])[1] < 0 else I; I = I.reshape(-1, 3); rock = np.clip((.80-NN[..., 1])*3.2+.5*fbm(X/50, Hh/40, Zz/50), 0, 1)*(Hh > 25)
np.savez(WORK+'far.npz', P=P.reshape(-1, 3).astype(np.float32), N=NN.reshape(-1, 3).astype(np.float32), K=(rock.ravel()*255).astype(np.uint8), I=I.astype(np.uint32)); print('far', len(P.reshape(-1, 3)), Hh.max())
hs, ts = [], []
for _ in range(26000):
    a = rng.uniform(0, 2*np.pi); rr = rng.uniform(365, 1000); x, z = rr*math.cos(a), rr*math.sin(a)
    if max(abs(x), abs(z)) < 366: continue
    (h,), _ = terrain(np.array([x]), np.array([z])); (h2,), _ = terrain(np.array([x+6]), np.array([z])); (h3,), _ = terrain(np.array([x]), np.array([z+6])); gx_, gz_ = (h2-h)/6, (h3-h)/6; sl = math.hypot(gx_, gz_)
    if h < 1.5: continue
    dens = vn(x/130, 9, z/130)
    if dens > -.15 and h < 85 and sl < .55 and len(hs) < 760 and rng.random() < .5 and rr < 760: hs.append([round(x, 1), round(h-.6, 1), round(z, 1), round(math.atan2(-gx_, -gz_)+rng.normal(0, .3), 2), round(rng.uniform(.85, 1.25), 2), str(rng.choice(['#7c1f17', '#b9762a', '#1f5a5c', '#cfc6b4', '#7c1f17', '#c79a3e', '#2c4766'])), round(rng.random(), 3)])
    elif dens < .25 and h < 210 and len(ts) < 6500: ts.append([round(x, 1), round(h-.4, 1), round(z, 1), round(rng.uniform(.8, 1.5), 2)])
WARP = ['fir_a', 'fir_b', 'birch_a', 'birch_b', 'pile_a', 'pile_b', 'pile_c', 'potfir', 'woodpile', 'icelamp']; TONE = dict(boat='#7c1f17 #1f5a5c #cfc6b4 #2c4766 #b9762a #4a6e4e #8a8478 #5a2a4a #c79a3e #33424a'.split(), sled='#b3241c #c98a2b #2c4766 #8a5a3a #1f5a4a #d8cba8'.split(), bike='#7c1f17 #24405c #c8c0b0 #1f5a4a #a07a2e #2a2c30 #8a4a5a'.split())
AMP = dict(fir_a=.3, fir_b=.32, birch_a=.22, birch_b=.22, potfir=.28, pile_a=.34, pile_b=.34, pile_c=.34); props = {}; cnt_ = {}
for k, v in L['props'].items():
    for i, q in enumerate(v):
        r = np.random.default_rng([i, len(k), ord(k[-1])]); t = k; a = AMP.get(k, .10 if k not in ('lantern', 'post1', 'post2', 'post3', 'mpole', 'bollard', 'mark_post', 'great_tree', 'statue', 'hut') and k[:4] not in ('ship', 'stal') else .02 if k in ('lantern', 'post1', 'bollard') else 0); sc = q[4]*np.exp(r.uniform(-a, a, 3)*[.7, 1, .7]); sc = sc if k not in ('bike', 'sled') else np.full(3, q[4]*r.uniform(.9, 1.1)); tint, sec = q[5], q[5]
        if k[:5] == 'stall': t = 'stall_'+far_from('stall', q, list('abcdefgh'), r); tint = jit(far_from('stallc', q, '#b3241c #d8b25a #1f6b52 #c98a2b #2c5a80 #7a2238 #d8d0bc #5a7a3a #b0562a #3a6a74 #8a5a86'.split(), r), r); sec = jit(str(r.choice(['#5a1d18', '#1c4a3c', '#24405c', '#4a3020', '#2a2c30'])), r)
        elif k in ('ship_a', 'ship_b'): t = dict(ship_a='acd', ship_b='bef')[k][i % 3]; t = 'ship_'+t
        elif k in ('barrels', 'crates', 'bench', 'woodpile'): tint = sec = jit(far_from(k, q, '#ffffff #c9a888 #a8b4bc #d8c090 #8f7a68 #b8a0a0 #9aa88c'.split(), r), r, .02, .2, .08)
        elif k in TONE: tint = jit(far_from(k, q, TONE[k], r), r); sec = tint
        elif k == 'potfir': sec = tint = jit('#ffffff', r, .1, .5, .1)
        if k[:5] == 'stall': f_ = (math.sin(q[3]), math.cos(q[3])); w_ = 1.0; sign('stall', (q[0]+f_[0]*1.377, 2.57, q[2]+f_[1]*1.377), q[3], 1.84, .235, '#ffd98a', r)
        props.setdefault(t, []).append([q[0], q[1], q[2], q[3]]+[round(float(x), 3) for x in sc]+[tint, sec, round(float(r.random()), 3), 1])
for k, v in PL.items(): props.setdefault(k, []).extend(v)
json.dump(HOUSES, open(WORK+'houses.json', 'w')); print('signs', len(SIGNS), 'ornaments', len(ORN)); json.dump(dict(props=props, smoke=SMOKE, farhouses=hs, fartrees=ts, tram=dict(z=RAIL, x0=-338, x1=336), signs=SIGNS, orn=ORN, warp=WARP), open(WORK+'place.json', 'w')); print('verts', len(P), 'windows', len(WINL), 'smoke', len(SMOKE), 'hill', len(hs), len(ts), {k: len(v) for k, v in PL.items()})
