"""Foliage cards modelled leaf by leaf, rendered top-down with Cycles.  blender -b -P leaves.py -- [name ...]
out: work/leaf_<name>_c.png (R value, G per-leaf hue, B wood, A alpha), work/leaf_<name>_n.png (tangent normal, A ambient occlusion)"""
import bpy, numpy as np, sys, os
D = os.path.dirname(os.path.abspath(__file__))+'/work/'; RES = 1024; TAU = 2*np.pi
class Soup:
    def __init__(s, seed): s.v = []; s.f = []; s.c = []; s.u = []; s.k = 0; s.r = np.random.default_rng(seed)
    def add(s, V, F, C, U=None): s.u.append(np.full((len(V), 2), -1.) if U is None else U); s.v.append(V); s.f.append(np.asarray(F)+s.k); s.c.append(np.broadcast_to(C, (len(V), 3)) if np.ndim(C) == 1 else C); s.k += len(V)
def frame(d, up):
    d = d/np.linalg.norm(d); r = np.cross(d, up); r /= np.linalg.norm(r)+1e-9; return np.stack([r, d, np.cross(r, d)])      # local x right, y along, z up
def tube(S, P, r0, r1, n=6, val=.5):
    P = np.asarray(P, float); m = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; a = np.cross(T, [0, 0, 1.]); a /= np.linalg.norm(a, axis=1)[:, None]+1e-9; b = np.cross(a, T); th = np.arange(n)/n*TAU; rr = np.linspace(r0, r1, m)[:, None, None]
    V = (P[:, None]+rr*(np.cos(th)[None, :, None]*a[:, None]+np.sin(th)[None, :, None]*b[:, None])).reshape(-1, 3); i = np.arange(m-1)[:, None]*n+np.arange(n)[None]; j = np.arange(m-1)[:, None]*n+(np.arange(n)[None]+1) % n
    F = np.concatenate([np.stack([i, j, j+n], -1).reshape(-1, 3), np.stack([i, j+n, i+n], -1).reshape(-1, 3)]); S.add(V, F, np.array([val, .5, 1.]))
def curve(p, d, L, bend, n, r):
    """wandering twig"""
    P = [np.array(p, float)]; d = np.array(d, float)/np.linalg.norm(d)
    for _ in range(n): d = d+np.array(bend)/n+r.normal(0, .10, 3)*[1, 1, .4]; d /= np.linalg.norm(d); P.append(P[-1]+d*L/n)
    return np.array(P)
def maple_outline():
    """7-lobed palmate leaf, unit radius, base at origin, serrated; returns pts and vein flags"""
    lob = [(-2.35, .42), (-1.62, .68), (-.82, .92), (0, 1.), (.82, .92), (1.62, .68), (2.35, .42)]; P = [(0, -.02)]; V = [1.]
    for k, (a, l) in enumerate(lob):
        pr = (lob[k-1][0]+a)/2 if k else a-.45; nx = (lob[k+1][0]+a)/2 if k < 6 else a+.45
        def pt(an, r): return (np.sin(an)*r, np.cos(an)*r)
        if k == 0: P.append(pt(pr, .10)); V.append(.55)
        w = .19 if l > .6 else .22
        for f, ww in ((.45, 1.), (.62, .92), (.60, .74), (.80, .56), (.78, .42)): P.append(pt(a-w*ww*(1.25-f*.5), l*f)); V.append(.55)
        P.append(pt(a, l)); V.append(.85)
        for f, ww in ((.78, .42), (.80, .56), (.60, .74), (.62, .92), (.45, 1.)): P.append(pt(a+w*ww*(1.25-f*.5), l*f)); V.append(.55)
        P.append(pt(nx, .27*l+.05 if k < 6 else .10)); V.append(.55)
    return np.array(P), np.array(V)
MO, MV = maple_outline()
def maple_leaf(S, p, d, up, size, hue, val):
    r = S.r; X = MO*[1+r.normal(0, .08), 1.]; q = np.hypot(*X.T); z = -.34*q**2*r.uniform(.3, 1.3)+.12*np.abs(X[:, 0])*r.uniform(-.5, 1.5)+r.normal(0, .015, len(X)); C = np.array([0, .30, .03]); V = np.vstack([np.column_stack([X, z]), C]); n = len(X); F = [(n, i+1, i) for i in range(n-1)]+[(n, 0, n-1)]
    # vein fans: a mid point on every lobe axis lifts the shading
    M = frame(np.asarray(d, float), np.asarray(up, float)); V = p+V*size@M; c = np.zeros((n+1, 3)); c[:, 0] = np.r_[val*(.80+.36*MV), val*1.12]; c[:, 1] = np.clip(hue+r.normal(0, .05, n+1)+np.r_[q*.10, -.05], 0, 1); S.add(V, F, c)
def oval_leaf(S, p, d, up, size, hue, val, w=.32, curl=.2, tip=1.6, n=9):
    r = S.r; t = np.linspace(0, 1, n); wd = w*np.sin(np.pi*t**(1/tip*1.1))**.8; wd[-1] = 0; z = -curl*t**2*r.uniform(.4, 1.6); V = np.concatenate([np.stack([-wd, t, z+wd*.35], 1), np.stack([0*t, t, z], 1), np.stack([wd, t, z+wd*.35], 1)]); F = []
    for i in range(n-1):
        for a in (0, n): F += [(a+i, a+n+i, a+n+i+1), (a+i, a+n+i+1, a+i+1)]
    M = frame(np.asarray(d, float), np.asarray(up, float)); c = np.zeros((3*n, 3)); c[:, 0] = val; c[n:2*n, 0] = val*1.25; c[:, 1] = np.clip(hue+r.normal(0, .04, 3*n), 0, 1); S.add(p+V*size@M, F, c)
PH = np.load(D+'leafphoto.npz')
def photo_leaf(S, p, d, up, size, cell, hoff, val, curl=.25):
    """a photographed leaf cut out along its real outline, curled; colour = hue offset, value gain"""
    r = S.r; o, c = PH['o'][cell], PH['c'][cell]; X = np.vstack([c[None], c+(o-c)*.55, o]); n = len(o); base = np.array([0, o[:, 1].min()]); q = X-base; w = r.uniform(.3, 1.4); z = -curl*w*q[:, 1]**2*.9+.30*np.abs(q[:, 0])*r.uniform(-.6, 1.4)+.03*np.sin(q[:, 0]*14+r.uniform(0, 6))+r.normal(0, .008, len(X)); V = np.column_stack([q, z]); i = np.arange(n); j = (i+1) % n
    F = np.vstack([np.stack([0*i, 1+j, 1+i], 1), np.stack([1+i, 1+j, 1+n+j], 1), np.stack([1+i, 1+n+j, 1+n+i], 1)]); M = frame(np.asarray(d, float), np.asarray(up, float)); y, x = divmod(cell, 8); U = np.stack([(x+.5+X[:, 0])/8, 1-(y+1-X[:, 1])/4], 1); C = np.zeros((len(V), 3)); C[:, 0] = val; C[:, 1] = hoff; S.add(p+V*size@M, F, C, U)
def rdir(a, z=0.): return np.array([np.sin(a), np.cos(a), z])
def broad(seed, leaf, n_side=7, dens=1., droop=.12, L=.93):
    S = Soup(seed); r = S.r; main = curve((0, -.49, 0), (r.normal(0, .06), 1, .05), L, (0, 0, -droop), 14, r); tube(S, main, .0085, .0025); tw = [(main, .30, 1.)]
    for k in range(n_side):
        for sg in (-1, 1):
            t = (k+1.1+r.uniform(-.3, .3))/(n_side+1.2); i = int(t*14); a = sg*r.uniform(.75, 1.05)*(1-.25*t); l = (.50*(1-t)**.75+.10)*r.uniform(.8, 1.12)*(.75+.5*min(1, t*4)); c = curve(main[i], rdir(a, r.uniform(-.12, .14)), l, (0, .25, -droop), 9, r); tube(S, c, .0045, .0014, 5); tw.append((c, .0, l))
            if l > .28:
                for s2 in (-1, 1): j = r.integers(2, 6); c2 = curve(c[j], rdir(a+s2*r.uniform(.5, .9), r.uniform(-.1, .1)), l*r.uniform(.35, .55), (0, .2, -droop), 6, r); tube(S, c2, .003, .001, 4); tw.append((c2, 0., .2))
    for c, t0, l in tw:
        m = len(c); seg = np.linalg.norm(np.diff(c, axis=0), axis=1).sum(); n = max(2, int(seg/.062*dens))
        for q in np.linspace(t0+.12, 1, n):
            i = min(m-2, int(q*(m-1))); f = q*(m-1)-i; p = c[i]*(1-f)+c[i+1]*f; d = c[i+1]-c[i]; a = np.arctan2(d[0], d[1])
            for sg in ((-1, 1) if q < .99 else (0, -1, 1)): leaf(S, p, a+sg*r.uniform(.5, 1.25), r)
    return S
def L_maple(S, p, a, r):
    pet = p+rdir(a, r.uniform(-.3, .25))*r.uniform(.018, .04); tube(S, np.array([p, (p+pet)/2+[0, 0, .003], pet]), .0011, .0009, 3, .75); maple_leaf(S, pet, rdir(a+r.normal(0, .35), r.uniform(-.55, .05)), [r.normal(0, .35), r.normal(0, .35), 1], r.uniform(.056, .088), np.clip(r.beta(1.3, 1.7), 0, 1), r.uniform(.50, .98))
def L_acer(S, p, a, r):
    pet = p+rdir(a, r.uniform(-.3, .2))*r.uniform(.03, .07); tube(S, np.array([p, (p+pet)/2+[0, 0, .004], pet]), .0014, .0011, 3, .75); photo_leaf(S, pet, rdir(a+r.normal(0, .35), r.uniform(-.6, .05)), [r.normal(0, .4), r.normal(0, .4), 1], r.uniform(.10, .155), r.integers(0, 24), r.uniform(.15, .62), r.uniform(.72, 1.25))
def L_beech(S, p, a, r): photo_leaf(S, p+rdir(a)*.008, rdir(a+r.normal(0, .25), r.uniform(-.5, .1)), [r.normal(0, .45), r.normal(0, .45), 1], r.uniform(.105, .15), r.integers(24, 32), np.clip(r.normal(.32, .22), 0, .8), r.uniform(.70, 1.25))
def L_gold(S, p, a, r): oval_leaf(S, p, rdir(a+r.normal(0, .25), r.uniform(-.5, .1)), [r.normal(0, .4), r.normal(0, .4), 1], r.uniform(.07, .105), np.clip(r.beta(1.5, 2.), 0, 1), r.uniform(.62, .95))
def hang(seed):
    """cluster seen from the side: layered sprays with leaves hanging"""
    S = Soup(seed); r = S.r
    for k in range(9):
        y = .34-.085*k; x = r.uniform(-.12, .12); w = .44*np.sqrt(max(.05, 1-((k-3.6)/5.4)**2))
        for sg in (-1, 1):
            c = curve((x, y, r.uniform(-.12, .12)), (sg, r.uniform(-.05, .25), r.uniform(-.3, .3)), w, (0, -.35, 0), 9, r); tube(S, c, .004, .0012, 4)
            for q in np.linspace(.08, 1, int(w/.030)):
                i = min(8, int(q*9)); p = c[i]+(c[min(9, i+1)]-c[i])*(q*9-i); L_maple(S, p, np.pi+r.normal(0, .8), r)
    return S
def cord(S, c, r, needle=.027, dens=620, hue=.4, val=.6, rad=.004):
    """sugi foliage: a cord wrapped in short forward-curving awl needles"""
    tube(S, c, rad*.7, rad*.4, 4, .45); m = len(c); sl = np.linalg.norm(np.diff(c, axis=0), axis=1).sum(); n = int(sl*dens); q = np.sort(r.uniform(0, .999, n))*(m-1); i = q.astype(int); f = (q-i)[:, None]; p = c[i]*(1-f)+c[i+1]*f; d = c[i+1]-c[i]; d /= np.linalg.norm(d, axis=1)[:, None]; a = np.cross(d, [0, 0, 1.]); a /= np.linalg.norm(a, axis=1)[:, None]+1e-9; b = np.cross(a, d); th = r.uniform(0, TAU, n); o = np.cos(th)[:, None]*a+np.sin(th)[:, None]*b; ln = (needle*r.uniform(.7, 1.2, n)*(1-.45*(q/(m-1))**3))[:, None]; s = np.cross(o, d)*.0026
    V = np.stack([p-s, p+s, p+o*ln*.55+d*ln*.5+s*.8, p+o*ln*.55+d*ln*.5-s*.8, p+o*ln*.72+d*ln*1.15], 1).reshape(-1, 3); k = np.arange(n)[:, None]*5; F = np.concatenate([k+[0, 1, 2], k+[0, 2, 3], k+[3, 2, 4]]); C = np.zeros((len(V), 3)); u = np.repeat(np.clip(hue+r.normal(0, .12, n), 0, 1), 5); C[:, 1] = u; C[:, 0] = np.tile([.55, .55, .85, .85, 1.1], n)*val*np.repeat(r.uniform(.8, 1.15, n), 5); S.add(V, F, C)
def sugi(seed, droop):
    S = Soup(seed); r = S.r; main = curve((0, -.49, 0), (r.normal(0, .08), 1, .02), .95, (0, -.0, -.1), 12, r); tube(S, main, .010, .003, 6, .5); cord(S, main[5:], r, hue=.5)
    for k in range(15):
        for sg in (-1, 1):
            t = (k+.8+r.uniform(-.3, .3))/15.6; i = int(t*12); l = (.60*(1-t)**.6+.09)*r.uniform(.75, 1.1)*(.6+.4*min(1, t*5)); a = sg*r.uniform(.7, 1.05); c = curve(main[i], rdir(a, r.uniform(-.2, .2)), l, (0, .45-droop, -.1), 9, r); hu = r.uniform(.2, .75); cord(S, c, r, hue=hu)
            for j in range(2, 9):
                for s2 in (-1, 1):
                    if r.random() < .82: c2 = curve(c[j], rdir(a+s2*r.uniform(.4, .8), r.uniform(-.2, .2)), l*(.50*(1-j/11))*r.uniform(.6, 1.2)+.02, (0, .3-droop, -.1), 5, r); cord(S, c2, r, .023, 560, hu+r.normal(0, .08))
    return S
def pine(seed):
    S = Soup(seed); r = S.r; tips = []; main = curve((0, -.49, 0), (.05, 1, 0), .62, (0, 0, .1), 9, r); tube(S, main, .013, .007, 6, .6); tips.append((main[-1], main[-1]-main[-2]))
    for k in range(9): i = r.integers(2, 9); a = r.uniform(-1.35, 1.35); c = curve(main[i], rdir(a, r.uniform(-.2, .4)), r.uniform(.12, .33), (0, .3, .2), 6, r); tube(S, c, .008, .005, 5, .6); tips.append((c[-1], c[-1]-c[-2])); tips.append((c[3], c[3]-c[2]))
    for p, d in tips:
        d = d/np.linalg.norm(d); n = 190; q = r.normal(size=(n, 3)); q /= np.linalg.norm(q, axis=1)[:, None]; q = q*.95+d*.62+[0, 0, .15]; q /= np.linalg.norm(q, axis=1)[:, None]; l = r.uniform(.085, .14, n)[:, None]; b = p-d*r.uniform(0, .07, n)[:, None]; s = np.cross(q, [0, 0, 1.]); s /= np.linalg.norm(s, axis=1)[:, None]; s *= .0014
        V = np.stack([b-s, b+s, b+q*l+s*.4, b+q*l-s*.4], 1).reshape(-1, 3); V[2::4, 2] -= .012; V[3::4, 2] -= .012; k = np.arange(n)[:, None]*4; C = np.zeros((len(V), 3)); C[:, 0] = np.tile([.45, .45, .95, .95], n); C[:, 1] = np.repeat(r.uniform(.1, .8, n), 4); S.add(V, np.concatenate([k+[0, 1, 2], k+[0, 2, 3]]), C)
    return S
def blade(S, p, d, L, w, sag, hue, val, n=10, r=None, fold=.3):
    """upright grass blade in the card plane (x, y), bending over"""
    r = S.r; t = np.linspace(0, 1, n); a = d+sag*t**1.6*np.sign(d+r.normal(0, .02)); step = L/(n-1); x = np.r_[0, np.cumsum(np.sin(a[:-1])*step)]; y = np.r_[0, np.cumsum(np.cos(a[:-1])*step)]; z = r.uniform(-.1, .1)*t; W_ = w*np.minimum(1, (1-t)*2.4)*np.minimum(1, .45+t*3); nx, ny = np.cos(a), -np.sin(a)
    V = np.concatenate([np.stack([x+nx*W_*s, y+ny*W_*s, z+(0 if s == 0 else W_*fold)], 1) for s in (-1, 0, 1)])+[p[0], p[1], p[2] if len(p) > 2 else r.uniform(-.1, .1)]; F = []
    for i in range(n-1):
        for q in (0, n): F += [(q+i, q+n+i, q+n+i+1), (q+i, q+n+i+1, q+i+1)]
    c = np.zeros((3*n, 3)); c[:, 0] = np.tile(val*(.55+.5*t), 3); c[n:2*n, 0] *= 1.25; c[:, 1] = np.clip(hue+np.tile(t, 3)*.25, 0, 1); S.add(V, F, c); return np.array([x[-1]+p[0], y[-1]+p[1]]), a[-1]
def grass(seed, n=150, L=(.35, .85), w=.006, sag=1.1):
    S = Soup(seed); r = S.r
    for _ in range(n): blade(S, (r.normal(0, .13), -.49), r.normal(0, .32), r.uniform(*L), w*r.uniform(.6, 1.3), r.uniform(.2, sag), r.uniform(0, .7), r.uniform(.6, .95))
    return S
def susuki(seed):
    S = Soup(seed); r = S.r
    for _ in range(80): blade(S, (r.normal(0, .06), -.49), r.normal(0, .35), r.uniform(.4, .8), .0045, r.uniform(.6, 1.7), r.uniform(0, .4), r.uniform(.55, .85))
    for _ in range(11):
        q, a = blade(S, (r.normal(0, .05), -.49), r.normal(0, .20), r.uniform(.58, .74), .0022, .25, .3, .8); a = a+r.uniform(-.1, .1)
        for k in range(20):
            u = k/19; L = .20*(1-u*.55); b = np.array([q[0]+np.sin(a)*u*.13, q[1]+np.cos(a)*u*.13, r.uniform(-.05, .05)]); aa = a+(r.uniform(.12, .5)+.25)*np.sign(a+r.normal(0, .3)); c = curve(b, (np.sin(aa), np.cos(aa), r.uniform(-.2, .2)), L, (.35*np.sign(aa), -.35, 0), 7, r); n = 90; i = r.integers(0, 7, n); p = c[i]+(c[i+1]-c[i])*r.uniform(0, 1, n)[:, None]; dd = (c[i+1]-c[i]); dd /= np.linalg.norm(dd, axis=1)[:, None]; dd = dd+r.normal(0, .45, (n, 3)); s = np.cross(dd, [0, 0, 1.])*.0011; l = r.uniform(.008, .018, n)[:, None]
            V = np.stack([p-s, p+s, p+dd*l], 1).reshape(-1, 3); C = np.zeros((len(V), 3)); C[:, 0] = np.tile([.8, .8, 1.15], n); C[:, 1] = .97; S.add(V, np.arange(3*n).reshape(-1, 3), C)
    return S
def fern(seed):
    S = Soup(seed); r = S.r
    for k in range(9):
        a = (k-4)*.30+r.normal(0, .08); L = r.uniform(.62, .92)*(1-.05*abs(k-4)); n = 26; c = curve((r.normal(0, .02), -.49, r.uniform(-.1, .1)), rdir(a, r.uniform(-.2, .3)), L, (np.sign(a)*.5, -.35, 0), n, r); tube(S, c, .0032, .001, 4, .7); hu = r.uniform(.1, .8)
        for i in range(3, n):
            u = i/n; l = .19*np.sin(np.pi*min(1, u*.86+.14))**.8*(1.05-u*.35)
            for sg in (-1, 1):
                d = c[i]-c[i-1]; aa = np.arctan2(d[0], d[1])+sg*1.15; e = curve(c[i], rdir(aa, -.1), l, (0, 0, -.1), 6, r)
                for j in range(1, 7):
                    for s2 in (-1, 1): oval_leaf(S, e[min(6, j)], rdir(aa+s2*.95, 0), [0, 0, 1], .030*(1.1-j/8), hu, r.uniform(.6, .9), .30, .1, 1.3, 4)
    return S
def sasa(seed):
    S = Soup(seed); r = S.r
    for k in range(16):
        c = curve((r.normal(0, .15), -.49, r.uniform(-.15, .15)), rdir(r.normal(0, .3), r.uniform(-.2, .2)), r.uniform(.4, .85), (r.normal(0, .3), 0, 0), 8, r); tube(S, c, .0035, .0018, 5, .8)
        for i in range(3, 9):
            for _ in range(3): a = r.normal(0, 1.05); oval_leaf(S, c[i], rdir(a, r.uniform(-.5, .2)), [r.normal(0, .5), r.normal(0, .5), 1], r.uniform(.15, .25), r.uniform(0, 1), r.uniform(.55, .9), .13, .4, 1.25, 9)
    return S
def flat_leaf(S, x, y, z, r, k=1., tilt=.22):
    a = r.uniform(0, TAU); up = [r.normal(0, tilt), r.normal(0, tilt), 1]
    if r.random() < .34: photo_leaf(S, np.array([x, y, z]), rdir(a, 0), up, r.uniform(.085, .13)*k, r.integers(0, 24), r.uniform(.05, .6), r.uniform(.5, 1.15), .12)
    elif r.random() < .25: photo_leaf(S, np.array([x, y, z]), rdir(a, 0), up, r.uniform(.08, .12)*k, r.integers(24, 32), r.uniform(.1, .6), r.uniform(.45, 1.1), .12)
    elif r.random() < .9: maple_leaf(S, np.array([x, y, z]), rdir(a, 0), up, r.uniform(.046, .072)*k, np.clip(r.beta(1.3, 1.6), 0, 1), r.uniform(.45, .95))
    else: oval_leaf(S, np.array([x, y, z]), rdir(a, 0), up, r.uniform(.07, .11)*k, np.clip(r.beta(2., 1.2), 0, 1), r.uniform(.40, .9), .3, .1)
def scatter(seed, n, sx=.2, k=.62):
    S = Soup(seed); r = S.r
    for i in range(n): x, y = np.clip(r.normal(0, sx, 2), -.43, .43); flat_leaf(S, x, y, i*.0004, r, k)
    return S
def singles(seed):
    S = Soup(seed); r = S.r
    for i, (x, y) in enumerate([(-.25, -.42), (.25, -.42), (-.25, .08), (.25, .08)]):
        if i in (1, 3): photo_leaf(S, np.array([x, y-.03, 0]), rdir(0), [.1*(i-2), .15, 1], .46, 14 if i == 1 else 27, .5, 1., .15)
        elif i < 3: maple_leaf(S, np.array([x, y, 0]), rdir(0), [.1*i, .2, 1], .36, .3+.2*i, .85); tube(S, np.array([[x, y, 0], [x+.01, y-.03, 0], [x+.03, y-.06, 0]]), .005, .004, 4, .8)
        else: oval_leaf(S, np.array([x, y-.03, 0]), rdir(.1), [0, .1, 1], .40, .6, .85, .3)
    return S
def litter(seed, n, k=1., layers=.02):
    """tileable 1 x 1 floor (stands for 1.6 m): leaves repeated across the borders"""
    S = Soup(seed); r = S.r
    for i in range(n):
        x, y = r.uniform(-.5, .5, 2); st = r.bit_generator.state; z = layers*i/n
        for dx in ((0,) if abs(x) < .36 else (0, -np.sign(x))):
            for dy in ((0,) if abs(y) < .36 else (0, -np.sign(y))): r.bit_generator.state = st; flat_leaf(S, x+dx, y+dy, z, r, k, .30)
    for i in range(int(n*.05)): x, y = r.uniform(-.38, .38, 2); a = r.uniform(0, TAU); tube(S, curve((x, y, layers+.004), rdir(a), r.uniform(.05, .12), (0, 0, 0), 5, r), .0022, .0012, 4, .7)
    return S
DEF = dict(scat0=lambda: scatter(21, 46), scat1=lambda: scatter(22, 20, .26), single=lambda: singles(23), scat2=lambda: scatter(24, 90, .17), litterA=lambda: litter(25, 1700, .62, .05), litterB=lambda: litter(26, 330, .62, .01), maple0=lambda: broad(1, L_maple, 7, .72), maple1=lambda: broad(7, L_maple, 5, .62), maple2=lambda: broad(3, L_acer, 5, .50), gold0=lambda: broad(5, L_beech, 6, .62), sugi0=lambda: sugi(2, .05), sugi1=lambda: sugi(9, .75), pine0=lambda: pine(4), gold1=lambda: broad(15, L_beech, 5, .5), grass=lambda: grass(6), susuki=lambda: susuki(8), fern=lambda: fern(10), sasa=lambda: sasa(12))
def mat(name, kind):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; o = N('ShaderNodeOutputMaterial'); e = N('ShaderNodeEmission'); t.links.new(e.outputs[0], o.inputs[0]); ao = N('ShaderNodeAmbientOcclusion'); ao.samples = 12; ao.inputs['Distance'].default_value = .11
    if kind == 'c':
        def Mn(op, a, b, c=None):
            q = N('ShaderNodeMath'); q.operation = op
            for i, v in enumerate((a, b, c)):
                if v is None: continue
                if isinstance(v, (int, float)): q.inputs[i].default_value = v
                else: t.links.new(v, q.inputs[i])
            return q.outputs[0]
        a = N('ShaderNodeVertexColor'); a.layer_name = 'Col'; uv = N('ShaderNodeUVMap'); uv.uv_map = 'UV'; im = N('ShaderNodeTexImage'); im.image = bpy.data.images.get('leafphoto.png') or bpy.data.images.load(D+'leafphoto.png'); im.image.colorspace_settings.name = 'Non-Color'; im.image.alpha_mode = 'CHANNEL_PACKED'; t.links.new(uv.outputs[0], im.inputs[0]); s = N('ShaderNodeSeparateColor'); t.links.new(im.outputs[0], s.inputs[0]); v = N('ShaderNodeSeparateColor'); t.links.new(a.outputs[0], v.inputs[0]); x = N('ShaderNodeSeparateXYZ'); t.links.new(uv.outputs[0], x.inputs[0]); fl = Mn('GREATER_THAN', x.outputs[0], -.5); inv = Mn('SUBTRACT', 1., fl); cb = N('ShaderNodeCombineColor')
        R = Mn('ADD', Mn('MULTIPLY', v.outputs[0], inv), Mn('MULTIPLY', fl, Mn('MULTIPLY', s.outputs[0], v.outputs[0]))); G = Mn('ADD', Mn('MULTIPLY', v.outputs[1], inv), Mn('MULTIPLY', fl, Mn('ADD', Mn('MULTIPLY_ADD', s.outputs[1], .8, -.42), v.outputs[1]))); t.links.new(Mn('MINIMUM', R, 1.), cb.inputs[0]); t.links.new(Mn('MINIMUM', Mn('MAXIMUM', G, 0.), 1.), cb.inputs[1]); t.links.new(v.outputs[2], cb.inputs[2]); t.links.new(cb.outputs[0], e.inputs[0])
    elif kind == 'n':
        g = N('ShaderNodeNewGeometry'); s = N('ShaderNodeVectorMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = (.5,)*3; s.inputs[2].default_value = (.5,)*3; f = N('ShaderNodeVectorMath'); f.operation = 'SCALE'; mm = N('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'; mm.inputs[1].default_value = -2; mm.inputs[2].default_value = 1
        t.links.new(g.outputs['Normal'], s.inputs[0]); t.links.new(s.outputs[0], e.inputs[0])
    else: t.links.new(ao.outputs['AO'], e.inputs[0])
    return m
if __name__ == '__main__':
    sc = bpy.context.scene; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'; sc.cycles.filter_width = 1.2
    try: p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'METAL'; p.get_devices(); [setattr(d, 'use', d.type == 'METAL') for d in p.devices]; sc.cycles.device = 'GPU'
    except Exception as e: print('cpu', e)
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'; sc.render.resolution_x = sc.render.resolution_y = RES; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
    cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 1.; cam = bpy.data.objects.new('c', cd); cam.location = (0, 0, 5); sc.collection.objects.link(cam); sc.camera = cam; M = {k: mat(k, k) for k in 'cna'}
    names = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; names = names or list(DEF)
    for n in names:
        S = DEF[n](); V = np.concatenate(S.v); F = np.concatenate(S.f); C = np.concatenate(S.c); UU = np.concatenate(S.u); k_ = 1. if n.startswith('litter') else min(1, .485/np.abs(V[:, 0]).max(), .97/(V[:, 1].max()+.49)); V = V*k_; V[:, 1] += .49*k_-.49; me = bpy.data.meshes.new(n); me.from_pydata(V.tolist(), [], F.tolist()); a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.column_stack([np.clip(C, 0, 1), np.ones(len(C))]).astype(np.float32).ravel()); ul = me.uv_layers.new(name='UV'); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li); ul.data.foreach_set('uv', UU[li].astype(np.float32).ravel()); ob = bpy.data.objects.new(n, me); sc.collection.objects.link(ob); print(n, 'tris', len(F), 'bounds', V.min(0).round(2), V.max(0).round(2))
        for k in 'cna': me.materials.clear(); me.materials.append(M[k]); sc.render.filepath = D+f'leaf_{n}_{k}.png'; bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(ob)
