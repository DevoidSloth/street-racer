"""Driver figure shared by all cars: head, torso, two-bone arms and legs (built straight along x, bent in the game), gripping gloves, boots.
blender -b -P blender/cabin_driver.py -- [--view]"""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cabin_kit import *
SUIT, TRIM, GLOVE, SHELL, ACC, BLACK = (.022, .024, .030), (.42, .012, .016), (.020, .020, .022), (.62, .63, .65), (.42, .010, .014), (.010, .010, .011)
UP_, FORE, THIGH, SHIN, EYE_Z, NECK = .290, .262, .412, .388, .670, .515
def vnoise(P, f, seed=0):
    r = np.random.default_rng(seed); s = 0
    for i in range(7): d = nrm(r.normal(size=3)); s = s+np.sin((P@d)*f*(.7+.6*r.random())+r.random()*6.28+1.3*np.sin((P@nrm(r.normal(size=3)))*f*.6))
    return s/3.
def crease(x, a, f, seed, n=5, sharp=.55):
    """cloth pulled into folds running around a limb: x along it (m), a around it; ridges round, valleys tight, each fading out part way round"""
    r = np.random.default_rng(seed); s = 0
    for i in range(n): w = f*(.75+.5*r.random()); ph = r.random()*6.28; q = np.sin(x*w+ph+r.normal()*1.1*np.sin(a+r.random()*6.28)+.5*np.sin(2*a+r.random()*6.28)); s = s+(np.abs(q)**sharp-.68)*(.35+.65*np.clip(np.cos(a-r.random()*6.28), 0, 1))
    return s/n*4.4
def shell(k):
    """head node: origin at the eye point, x forward"""
    k.node = 'head'; ax, ay, az = .154, .124, .131; c0 = A(-.066, 0, .006)
    def S(u, v):
        ce, se = np.cos(v), np.sin(v); X, Y, Z = np.cos(u)*ce, np.sin(u)*ce, se; n = 2.3; q = (np.abs(X)**n+np.abs(Y)**n+np.abs(Z)**n)**(-1/n); X, Y, Z = X*q*ax, Y*q*ay, Z*q*az
        f = np.clip(np.cos(u), 0, 1)**1.6; X = X+f*(.022*np.exp(-((v+.50)/.26)**2)-.006*np.exp(-((v-.06)/.25)**2)); X = X-.012*np.clip(-np.cos(u), 0, 1)*ss(-.3, -.9, v); Y = Y*(1-.10*ss(-.25, -1.0, v)); return c0+np.stack([X, Y, Z], -1)
    sc = (.135, .125); vis = fillet([(-1.20, -.215), (-.55, -.255), (.55, -.255), (1.20, -.215), (1.26, .02), (1.13, .245), (.55, .325), (-.55, .325), (-1.13, .245), (-1.26, .02)], [.10]*10, 6); vis = dens(vis, .05); us = np.linspace(-math.pi, math.pi, 57); vs = np.linspace(-1.0, 1.50, 26)
    i0 = k.mark(); out = dens(A((-math.pi, -1.02), (math.pi, -1.02), (math.pi, 1.54), (-math.pi, 1.54)), .06); k.sheet(S, out, [vis], 'paint', .003, .010, us=us, vs=vs, scale=sc, hd=[.010], col=SHELL)
    for p in k.parts[i0:]: p['uvkeep'] = 1
    k.sheet(S, grow(ccw(vis*sc), -.0018)/sc, [], 'visor', .0015, .004, us=us, vs=np.linspace(-.3, .4, 16), scale=sc, off=-.0012, col=(.020, .018, .030)); P, N = k.on(S, grow(ccw(vis*sc), .0010)/sc, .0002, sc); k.tube(P, .0026, 'rubber', 6, True, up=N, col=BLACK)
    # colour bands lying on the shell, vents, visor pivots, chin intake, top scoop
    for s in (1, -1):
        band = [(s*.10, 1.50), (s*.16, .55), (s*.80, .45), (s*1.50, .38), (s*2.2, .55), (s*2.9, .80), (s*2.95, 1.10), (s*1.8, .72), (s*.9, .72), (s*.42, .85), (s*.34, 1.50)]; k.sheet(S, dens(fillet(np.array(band)[::1 if s > 0 else -1], .08, 4), .05), [], 'paint', .0003, .0004, step=(.07, .07), scale=sc, off=.0011, col=ACC)
        lowb = [(s*.75, -.42), (s*1.6, -.34), (s*2.6, -.20), (s*2.9, -.30), (s*2.5, -.52), (s*1.5, -.62), (s*.9, -.60)]; k.sheet(S, dens(fillet(np.array(lowb), .06, 4), .05), [], 'paint', .0003, .0004, step=(.07, .07), scale=sc, off=.0011, col=BLACK)
        p, n = k.on(S, A((s*1.33, .03)), 0, sc); f = Fr(p[0], np.cross((0, 0, 1), n[0]), (0, 0, 1)); f = f if f.z@n[0] > 0 else Fr(f.o, f.x, f.y, True); k.lathe(f, [(.0165, -.004), (.0165, .0025), (.0135, .0048), (.006, .0052), (.00001, .0045)], 'gloss', 28, col=BLACK, ang=60)
        for u in (.16, .34): p, n = k.on(S, A((s*u, -.47)), 0, sc); f = Fr(p[0], np.cross((0, 0, 1), n[0]), (0, 0, 1)); f = f if f.z@n[0] > 0 else Fr(f.o, f.x, f.y, True); k.box(f, .017, .0065, .0012, 'void', .0004, col=(.003,)*3); k.box(f.at(0, .0052, 0), .021, .0024, .003, 'gloss', .0008, col=BLACK)
        k.sweep(k.on(S, np.stack([np.full(12, s*.13), np.linspace(.78, 1.20, 12)], 1), .001, sc)[0], rr((0, 0), .018, .010, .004, 3), 'gloss', up=(1, 0, 1), col=BLACK, size=np.linspace(.6, 1.1, 12))
    # face behind the visor and balaclava, padding round the neck opening
    a = np.linspace(-math.pi, math.pi, 33); e = np.linspace(-1.2, 1.2, 14); E, U = np.meshgrid(e, a, indexing='ij'); k.grid(np.stack([-.070+.090*np.cos(U)*np.cos(E), .072*np.sin(U)*np.cos(E), -.004+.112*np.sin(E)], -1), 'fabric', cv=False, out=A(-.07, 0, 0), col=(.012,)*3)
    q = np.linspace(0, 2*math.pi, 40, endpoint=False); b = S(q-math.pi, np.full(40, -1.0)); k.tube(b*[.95, .95, 1]+[-.003, 0, .004], .013, 'suede', 10, True, col=(.014,)*3); k.tube(curve([(-.075, 0, -.05), (-.080, 0, -.12), (-.088, 0, -.20)], 10), np.linspace(.060, .064, 10), 'fabric', 24, col=(.012,)*3)
    k.pivots['head'] = dict(o=[0, 0, 0], axis=[0, 0, 1], up=[0, 0, 1])
def torso(k):
    """origin at the hip point, z along the spine"""
    k.node = 'torso'; Z = [-.12, -.05, .04, .14, .26, .36, .43, .475, .505, .525]; Q = pchip(Z, [(.158, .13, .105, .00), (.186, .128, .125, .00), (.180, .128, .120, -.005), (.172, .122, .108, -.012), (.198, .138, .110, -.020), (.219, .134, .114, -.030), (.216, .108, .108, -.045), (.150, .080, .085, -.060), (.086, .070, .072, -.070), (.070, .066, .070, -.072)])
    z = np.concatenate([np.linspace(-.12, .44, 84), np.linspace(.447, .525, 14)]); a = np.linspace(-math.pi, math.pi, 81); W = Q(z); n = 2.35; c, s = np.cos(a), np.sin(a); r = (np.abs(c)**n+np.abs(s)**n)**(-1/n); P = np.stack([W[:, 3:4]+r*c*np.where(c > 0, W[:, 1:2], W[:, 2:3]), r*s*W[:, :1], np.repeat(z[:, None], 81, 1)], -1)
    zz_ = z[:, None]; aa_ = a[None]; d = .0034*vnoise(P*[1, 1, 2.2], 26, 2)+.0085*np.exp(-((zz_-.035)/.075)**2)*crease(zz_+.05*np.cos(aa_*2), aa_, 95, 5)+.0060*np.exp(-((zz_-.33)/.07)**2)*np.abs(s)[None]**1.5*crease(zz_-.35*np.abs(c)[None]*.25, aa_, 80, 9)+.0030*np.exp(-((zz_-.18)/.09)**2)*crease(zz_, aa_, 60, 11); d = d*(1-ss(.44, .48, zz_)); d[:, -1] = d[:, 0]; N = nrm(np.stack([c*r, s*r, 0*c], -1)); P = P+N[None]*d[..., None]; P[:, -1] = P[:, 0]; sl_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1))]); uv = np.stack(np.meshgrid(sl_, a*.16, indexing='ij'), -1); G = nrm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))); G = G*np.sign((G*N[None]).sum()); G[:, 0] = G[:, -1] = nrm(G[:, 0]+G[:, -1]); ix = lambda q: int(np.argmin(np.abs(a-q)))
    for q0, q1, col in ((-math.pi, -1.85, SUIT), (-1.85, -1.35, TRIM), (-1.35, 1.35, SUIT), (1.35, 1.85, TRIM), (1.85, math.pi, SUIT)): i, j = ix(q0), ix(q1); h = 68; k.grid(P[:h+1, i:j+1], 'fabric', uv=uv[:h+1, i:j+1], N=G[:h+1, i:j+1], col=col); k.grid(P[h:, i:j+1], 'fabric', uv=uv[h:, i:j+1], N=G[h:, i:j+1], col=SUIT)
    for q in (-1.85, -1.35, 1.35, 1.85): i = ix(q); k.stitch(P[:69, i]+G[:69, i]*.0004, G[:69, i], .007, .0045, .0005, col=(.30, .30, .31))
    m = ix(0.); k.sweep(P[10:-2, m]+G[10:-2, m]*.001, rr((0, 0), .010, .003, .001, 2), 'satin', up=G[10:-2, m], col=(.05,)*3, caps=False)
    q = np.linspace(0, 2*math.pi, 44, endpoint=False); k.tube(np.stack([-.072+.071*np.cos(q), .072*np.sin(q), .527+.006*np.cos(q*1.)], 1), .010, 'fabric', 10, True, col=TRIM, r2=1.6)
    # belts across the chest
    from cabin_parts import web, WEB
    def front(y, zz): i = np.argmin(np.abs(z-zz)); j = np.argmin(np.abs(P[i, 20:61, 1]-y))+20; return P[i, j]+G[i, j]*.0065, G[i, j]
    for s_ in (1, -1):
        L = [front(s_*y, zz) for y, zz in ((.083, .39), (.079, .30), (.060, .18), (.028, .07), (.012, .02))]; path = [A(-.172, s_*.080, .462), A(-.140, s_*.082, .492), A(-.075, s_*.083, .513), A(-.020, s_*.083, .500)]+[p+n_*.003 for p, n_ in L]; w = curve(path, 40); up = nrm(np.stack([np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, 9), np.array([(-1, 0, .6), (-.5, 0, 1), (0, 0, 1), (.5, 0, 1)]+[tuple(n_) for _, n_ in L])[:, q_]) for q_ in range(3)], 1)); k.sweep(w, WEB, 'webbing', up=up, col=(.30, .010, .015)); H = [front(s_*y, zz) for y, zz in ((.012, .015), (.07, .005), (.13, -.01), (.168, -.03))]; w = curve([p for p, _ in H]+[A(-.02, s_*.200, -.065)], 24); k.sweep(w, WEB, 'webbing', up=nrm(np.stack([np.interp(np.linspace(0, 1, 24), np.linspace(0, 1, 5), np.array([tuple(n_) for _, n_ in H]+[(0, s_, .2)])[:, q_]) for q_ in range(3)], 1)), col=(.30, .010, .015))
    p, n_ = front(0, .018); f = Fr(p, (0, -1, 0), (0, 0, 1)); f = f if f.z@n_ > 0 else Fr(f.o, f.x, f.y, True); k.lathe(f, [(.030, -.003), (.030, .010), (.026, .014), (.00001, .015)], 'satin', 32, col=(.02,)*3); k.lathe(f, [(.019, .013), (.019, .020), (.016, .022), (.00001, .022)], 'gloss', 28, col=(.42, .01, .012))
def limb(k, name, L1, L2, prof, col, stripe, seed, tuck=None):
    k.node = name; L = L1+L2; x = np.unique(np.concatenate([prof[0][0]+(L-prof[0][0])*np.linspace(0, 1, 50)**1.15, np.linspace(L1-.10, L1+.10, 54), np.linspace(-.02, .10, 24), np.linspace(L-.09, L, 20)])); R = pchip([p[0]*L if p[0] >= 0 else p[0] for p in prof], [p[1:] for p in prof])(x); a = np.linspace(0, 2*math.pi, 37); c, s = np.cos(a), np.sin(a); P = np.stack([np.repeat(x[:, None], 37, 1), R[:, :1]*c, R[:, 1:2]*s], -1); N = np.stack([0*c, c, s], -1); j = np.exp(-((x-L1)/.075)**2)+.45+.5*ss(L-.12, L-.02, x); X_ = x[:, None]; A_ = a[None]; inn = .35+.65*ss(.35, -.9, c)[None]; tk = .10 if L1 < .35 else .14; d = .0022*j[:, None]*vnoise(P*[2.6, .8, .8], 34, seed)+.0088*tk/.10*np.exp(-((X_-L1)/(tk*.62))**2)*inn*crease(X_, A_, 150 if L1 < .35 else 115, seed)+.0062*np.exp(-((X_-.035)/.055)**2)*crease(X_, A_, 105, seed+30)+.0034*ss(L-.10, L-.02, X_)*crease(X_, A_, 210, seed+50)+.0020*crease(X_*.4+A_*.03, A_, 60, seed+70, 3); d = d*ss(-.07, -.02, X_); d[:, -1] = d[:, 0]; P = P+N[None]*d[..., None]; P[:, -1] = P[:, 0]; i0 = k.mark(); G = nrm(np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))); G = G*np.sign((G*N[None]).sum()); G[:, 0] = G[:, -1] = nrm(G[:, 0]+G[:, -1]); uv = np.stack(np.meshgrid(x, a*.05, indexing='ij'), -1)
    for q0, q1, cc in ((0, 3, stripe), (3, 34, col), (34, 36, stripe)): k.grid(P[:, q0:q1+1], 'fabric', uv=uv[:, q0:q1+1], N=G[:, q0:q1+1], col=cc)
    for q in (3, 34): k.stitch(P[2:-2, q]+G[2:-2, q]*.0004, G[2:-2, q], .007, .0045, .0005, col=(.30, .30, .31))
def glove(k, name, sd):
    """gripping hand: rim runs along x through the origin (radius 16 mm), y outwards from the wheel centre, z towards the driver ; sd = side for the thumb"""
    k.node = name; r0 = .0165; rf = .0092
    for i in range(4):
        x = (i-1.5)*.0205; rf_ = rf*(1, 1.03, 1., .90)[i]; rr_ = r0+rf_+.0005; th = np.linspace(math.radians(50), math.radians(-175+i*4), 15); P = np.stack([np.full(15, x), rr_*1.05*np.cos(th), rr_*np.sin(th)], 1); P = np.concatenate([[(x*.92, .046, .034), (x*.96, .034, .032)], P]); P = curve(P, 26); t = np.linspace(0, 1, 26); kn = 1+.10*np.exp(-((t-.30)/.05)**2)+.08*np.exp(-((t-.62)/.05)**2); rad = rf_*np.interp(t, [0, .2, .9, .97, 1], [1.12, 1.08, .90, .72, .25])*kn; k.tube(P, rad, 'fabric', 12, up=(1, 0, 0), col=GLOVE); k.box(Fr((x*.95, .0435, .0385), (1, 0, 0), (0, -.9, .5)), .013, .018, .0045, 'carbon', .002, col=(.014,)*3)
    # back of the hand to the wrist
    T = [(0, .024, .026, .042, .013), (.25, .038, .036, .0425, .0155), (.6, .058, .052, .040, .0180), (.85, .073, .066, .034, .0190), (1.0, .082, .076, .030, .0215), (1.35, .100, .094, .034, .0290)]; q = pchip([t[0] for t in T], [t[1:] for t in T])(np.linspace(0, 1.35, 22)); a = np.linspace(0, 2*math.pi, 29); d = nrm(np.gradient(q[:, :2], axis=0)); G = np.stack([q[:, 2:3]*np.sign(np.cos(a))*np.abs(np.cos(a))**.8, q[:, :1]+q[:, 3:4]*np.sin(a)*-d[:, 1:2], q[:, 1:2]+q[:, 3:4]*np.sin(a)*d[:, :1]], -1); k.grid(G, 'fabric', cv=False, out=G.mean((0, 1)), col=GLOVE); p = k.parts[-1]
    b = 16; k.tube(G[b, :-1], .0032, 'webbing', 6, True, up=(0, .7, .7), col=TRIM)
    # thumb hooks over the near side
    P = curve([(sd*.030, .046, .042), (sd*.044, .026, .038), (sd*.050, .004, .0285), (sd*.044, -.014, .0245), (sd*.038, -.022, .019)], 18); k.tube(P, .0112*np.interp(np.linspace(0, 1, 18), [0, .5, .9, 1], [1.15, 1.0, .85, .3]), 'fabric', 12, up=(1, 0, 0), col=GLOVE)
def boot(k, name):
    """x towards the toe, z up, origin at the ankle, sole at z=-.085"""
    k.node = name; X = np.linspace(-.075, .205, 30); f = pchip([-.075, -.06, -.02, .03, .10, .16, .195, .205], [(.020, -.050, .012), (.032, -.078, .040), (.036, -.082, .070), (.040, -.083, .040), (.048, -.083, -.012), (.045, -.082, -.030), (.026, -.078, -.044), (.008, -.068, -.056)]); q = f(X); a = np.linspace(0, 2*math.pi, 33); c, s = np.cos(a), np.sin(a); n = 2.6; r = (np.abs(c)**n+np.abs(s)**n)**(-1/n); m = (q[:, 1:2]+q[:, 2:3])/2; h = (q[:, 2:3]-q[:, 1:2])/2; P = np.stack([np.repeat(X[:, None], 33, 1), q[:, :1]*r*c, m+h*r*s], -1); k.grid(P, 'suede', out=P.mean((0, 1)), col=(.018, .018, .020))
    o = np.stack([X, q[:, 0]*1.04], 1); o = np.concatenate([o, o[::-1]*[1, -1]]); k.slab(Fr((0, 0, -.090), (1, 0, 0), (0, 1, 0)), o[::1], .011, 'rubber', .002, col=(.30, .30, .31)); k.tube(curve([(-.012, 0, -.03), (-.010, 0, .03), (-.006, 0, .085)], 10), [.050, .049, .048, .047, .047, .047, .048, .049, .050, .052], 'suede', 26, col=(.018, .018, .020), r2=1.0)
    for x in (.045, .068, .091): k.sweep(curve([(x, y, z_) for y, z_ in ((-.040, -.045), (-.026, -.008+(.07-x)*.4), (0, .006+(.07-x)*.45), (.026, -.008+(.07-x)*.4), (.040, -.045))], 14), rr((0, 0), .0055, .003, .001, 2), 'webbing', up=(0, 0, 1), col=(.35,)*3)
def build():
    k = Kit(); k.col['fabric'] = SUIT; shell(k); torso(k)
    arm = [(-.078, .004, .004), (-.071, .028, .030), (-.052, .050, .053), (-.022, .066, .068), (.0001, .071, .073), (.18, .061, .064), (.38, .054, .057), (.525, .051, .053), (.66, .052, .053), (.85, .040, .041), (.94, .0365, .037), (1., .035, .0355)]; leg = [(-.095, .006, .006), (-.085, .040, .040), (-.05, .074, .076), (.0001, .092, .094), (.2, .088, .088), (.42, .070, .072), (.51, .066, .067), (.62, .064, .067), (.75, .061, .064), (.92, .050, .051), (1., .050, .050)]
    for s, n in ((1, 'L'), (-1, 'R')): limb(k, 'arm'+n, UP_, FORE, arm, SUIT, TRIM, 7+s); limb(k, 'leg'+n, THIGH, SHIN, leg, SUIT, TRIM, 12+s); glove(k, 'glove'+n, s); boot(k, 'boot'+n)
    return k
if __name__ == '__main__':
    import bpy, cabin as M, cabin_bake as CB; bpy.ops.wm.read_factory_settings(use_empty=True); k = build(); print(k.tris('node'), sum(len(p['T']) for p in k.parts)); G = {}
    for p in k.parts: G.setdefault(p['node'], []).append(p)
    ms = {}
    for n, L in G.items(): o = np.cumsum([0]+[len(p['V']) for p in L]); nv = o[-1]; b = np.zeros((nv, 9)); b[:, 8] = 1; ms[n] = dict(V=np.concatenate([p['V'] for p in L]), N=np.concatenate([p['N'] for p in L]), T=np.concatenate([p['T']+a for p, a in zip(L, o)]), UV=np.concatenate([p['UV'] for p in L]), C=np.concatenate([np.tile(p['col'], (len(p['V']), 1)) for p in L]), I=np.concatenate([np.full(len(p['V']), MATS.index(p['mat'])) for p in L]), B=b)
    names = list(ms); full = CB.thin([(ms[n]['V'], ms[n]['T'], ms[n]['N'], ms[n]['B'][:, :1]) for n in names], .00045, .0075); coarse = CB.thin([(ms[n]['V'], ms[n]['T'], ms[n]['N'], ms[n]['B'][:, :1]) for n in names], .0045, .012, lock=False)
    for n, a, b in zip(names, full, coarse): ms[n+'_lo'] = dict(ms[n], T=b); ms[n] = dict(ms[n], T=a)
    print('driver full', sum(len(ms[n]['T']) for n in names), 'light', sum(len(ms[n+'_lo']['T']) for n in names))
    CB.glb(os.path.join(M.OUT, 'driver.glb'), ms, dict(up=UP_, fore=FORE, thigh=THIGH, shin=SHIN, eye=EYE_Z, neck=NECK, shoulder=[-.045, .192, .432], hip=[0, .088, -.03]))
    if '--view' in sys.argv:
        import cabin_render as R; mt = R.mats('seiryu'); 
        for n, L in G.items():
            ob = M.mesh(n, L, mt); ob.location = dict(head=(0, 0, .67), torso=(0, 0, 0), armL=(.0, .5, .4), armR=(0, -.6, .4), legL=(0, .5, .1), legR=(0, -.6, .1), gloveL=(.1, .32, .25), gloveR=(.1, -.30, .25), bootL=(.1, .3, 0), bootR=(.1, -.3, 0))[n]
        s = R.cycles(40); s.view_settings.view_transform = 'AgX'; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.3, .33, .38, 1); s.view_settings.exposure = 1.4; R.area((2, 1.5, 2), (0, 0, .4), 1, 1, 90); cd = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cd); s.collection.objects.link(co); s.camera = co; s.render.resolution_x, s.render.resolution_y = 1000, 800; from mathutils import Vector; M.gpu(True)
        for v, p, t, ln in (('d1', (2.0, .8, .9), (0, 0, .42), 50), ('d2', (.75, .45, .85), (-.03, 0, .66), 60), ('d3', (.28, .75, .5), (.1, .33, .28), 60)): co.location = p; co.rotation_euler = (Vector(t)-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = ln; s.render.filepath = f'{M.SCR}/{v}.png'; bpy.ops.render.render(write_still=True)
        M.gpu(False)
