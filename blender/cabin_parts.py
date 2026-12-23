"""Cabin components: instruments, vents, wheels, seats, controls, belts. All take a Kit first; frames have z towards the viewer."""
import numpy as np, math
from cabin_kit import *
BLK, DK, GREY, SIL = (.012, .012, .013), (.020, .020, .022), (.050, .050, .054), (.42, .42, .43)
UP, FW, LF = A(0, 0, 1), A(1, 0, 0), A(0, 1, 0)
def face(o, lean=0., yaw=0., roll=0.):
    """frame on a panel seen by the driver: u to the driver's right (-y), v up, z towards the seat (-x). lean > 0 tips the top forward"""
    f = Fr(o, (0, -1, 0), (0, 0, 1)); f = f.tilt(-lean, 'x'); f = f.tilt(yaw, 'y'); return f.rot(roll) if roll else f
UVS = {}   # label name -> atlas rect (u0,v0,u1,v1,aspect), filled by cabin.py
def label(k, F, name, h, d=.00025, **q):
    r = UVS.get(name)
    if r is None: return
    u0, v0, u1, v1, asp = r; k.quad(F, h*asp, h, 'print', d, (u0, v0, u1, v1), **q)
def fix(p):
    a = p['V'][p['T']]; g = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); w = (g*p['N'][p['T']].sum(1)).sum(1) < 0; p['T'][w] = p['T'][w][:, ::-1]
def inward(p, c):
    """normals towards c"""
    s = np.sign(((np.asarray(c)-p['V'])*p['N']).sum()) or 1; p['N'] = p['N']*s; fix(p)
def facing(f, n): return f if f.z@np.asarray(n) > 0 else Fr(f.o, f.x, f.y, True)

def vent(k, F, w, h, n=5, r=.006, d=.045, tilt=.35, vanes=7, tab=True, wheel=None, aim=0., frame=.0035, mat='hard', ring=True):
    """rectangular outlet: bezel ring, throat, angled slats with rounded noses, vertical vanes behind, thumb tab"""
    o = rr((0, 0), w, h, r, 6)
    if ring: k.sheet(lambda u, v: F(u, v, .0016), grow(o, frame), [o], mat, .0012, .004, dirn=-F.z, hdir=-F.z)
    P = np.stack([F(o[:, 0]*q, o[:, 1]*q, -z) for z, q in ((0, 1.), (d*.3, 1.), (d, .93))]); k.grid(P, 'void', cv=True, col=(.006,)*3); inward(k.parts[-1], F(0, 0, -d/2)); k.quad(F, w, h, 'void', -d*.98, col=(.002,)*3)
    for i in range(n):
        v = h*((i+.5)/n-.5); f = F.at(0, v, -.0085).tilt(tilt+aim, 'x'); t = .0017; a = np.array([(-.0065, -t/2), (-.0065, t/2), (.0045, t*.62), (.0062, t*.35), (.0066, 0), (.0062, -t*.35), (.0045, -t*.62)]); P = np.stack([f(np.full(len(a), x), a[:, 1], a[:, 0]) for x in w*A(-.498, -.47, -.25, 0, .25, .47, .498)]); k._sweep(P, P.mean(1), mat, False, False, False, dict(col=(.030,)*3))
    for i in range(vanes): k.box(F.at(w*((i+.5)/vanes-.5), 0, -.026).tilt(aim*.8, 'y'), .0011, h*.98, .012, 'hard', .0004, col=(.010,)*3, edges='none', lo=2)
    if tab: f = F.at(0, 0, .0005); k.box(f, .017, .0075, .0065, 'hard', .0012, .0025, col=(.022,)*3); [k.box(f.at(x, 0, .0063), .0009, .0055, .0006, 'hard', .0002, lo=2) for x in (-.004, -.002, 0, .002, .004)]
    if wheel is not None: thumb(k, F.at(*wheel), .010, .020)
def thumb(k, F, w=.008, r=.012):
    """edge of a thumb wheel peeking out of a slot; axis along u"""
    a = np.linspace(-1.1, 1.1, 25); R = r+.0005*(np.arange(25) % 2); P = np.stack([F(np.full(25, x), R*np.sin(a), R*np.cos(a)-r*.62) for x in (-w/2, w/2)]); k.grid(P, 'rubber', out=F(0, 0, -r), col=(.02,)*3)
def key(k, F, w, h, name=None, d=.0022, mat='hard', col=(.018,)*3, r=.0007, lh=None, dish=0., **q):
    """push button with a gap around it"""
    k.box(F, w+.0012, h+.0012, .0001, 'void', .00002, .001, edges='none', col=(.002,)*3); k.slab(F, rr((0, 0), w, h, .0012, 3), d, mat, r, crown=.0004 if not dish else -dish, col=col, **q)
    if name: label(k, F.at(0, 0, d), name, lh or h*.42, .0003 if not dish else .0004)
def rocker(k, F, w, h, name=None, col=(.018,)*3):
    k.sheet(lambda u, v: F(u, v, .0008), rr((0, 0), w+.004, h+.004, .002, 3), [rr((0, 0), w, h, .0012, 3)], 'hard', .0006, .003, dirn=-F.z, hdir=-F.z, col=(.02,)*3)
    v = np.linspace(-h/2, h/2, 9); z = .0042*np.abs(v/(h/2))**1.6*np.where(v > 0, 1, .55)-.0004; P = np.stack([F(np.full(9, x), v*.97, z) for x in (-w*.485, w*.485)]); k.grid(P, 'hard', out=F(0, 0, -.1), col=col)
    if name: label(k, F.at(0, h*.2, .0009).tilt(-.12), name, h*.24, .0008)
def knob(k, F, r=.011, d=.016, mat='hard', cap='alu', flute=28, col=DK, mark=True, skirt=.0):
    if skirt: k.lathe(F, [(r+skirt, 0), (r+skirt, .002), (r+skirt-.0012, .0032), (r, .0032)], mat, 40, col=col)
    k.lathe(F, [(r, 0), (r, d*.45), (r*.965, d-.0018), (r*.90, d-.0006), (r*.80, d)], mat, 56 if flute else 40, flute=flute, fd=.0007, fr=(d*.04, d-.001), col=col, ang=60); k.lathe(F, [(r*.80, d), (r*.78, d-.0007), (r*.35, d-.0010), (.00001, d-.0011)], cap, 40, col=SIL if cap in ('alu', 'satin') else col, ang=60)
    if mark: k.box(F.at(0, r*.80, d-.0004), .0011, r*.34, .0006, 'satin', .0001, col=(.8, .8, .78), edges='none')
def screw(k, F, r=.0035, mat='chrome', col=(.35,)*3, hexs=True):
    k.lathe(F, [(r*1.05, 0), (r*1.05, r*.35), (r*.9, r*.75), (r*.58, r*.8)], mat, 20, col=col, lo=1)
    if hexs: a = np.linspace(0, 2*math.pi, 7); P = np.stack([F(r*.58*np.cos(a), r*.58*np.sin(a), z) for z in (r*.8, 0)]); k.grid(P, 'void', col=(.004,)*3, lo=1); inward(k.parts[-1], F(0, 0, r*.4)); k.disc(F, r*.58, 'void', 6, col=(.004,)*3, h=r*.1, lo=1)

def dial(k, F, r, uv, node, a0, a1, needle='red', d=.012, hub=.0075, pts=1., bez='gloss', bcol=(.012,)*3, lip='chrome', nlen=.80, back=.22):
    """one instrument. uv = (cu, cv, ru, rv) circle on the dial atlas; the needle is its own node pivoting on F.z, built pointing up"""
    k.disc(F, r, 'dial', 48, uv=lambda u, v: np.stack([uv[0]+u/r*uv[2], uv[1]+v/r*uv[3]], -1))
    k.lathe(F, [(r, 0), (r+.0012, d*.55), (r+.0030, d)], bez, 56, col=bcol); inward(k.parts[-1], F(0, 0, d/2))
    k.lathe(F, [(r+.0030, d), (r+.0036, d+.0008), (r+.0046, d+.0006), (r+.0052, d-.0006), (r+.0052, d-.004)], lip, 56, col=(.55,)*3 if lip == 'chrome' else (.012,)*3, ang=70)
    nd = k.node; k.node = node; f = F.at(0, 0, .0042); L = r*nlen; w = .0017*pts; P = np.array([(-w*1.25, -L*back), (w*1.25, -L*back), (w, 0), (w*.45, L), (-w*.45, L), (-w, 0)]); k.slab(f, P, .0011, 'needle', .0003, col=(1., .055, .012) if needle == 'red' else (.9, .9, .86) if needle == 'white' else needle); k.lathe(f, [(hub, -.0018), (hub, .0026), (hub*.88, .0038), (.00001, .0042)], 'hard', 28, col=(.014,)*3, ang=55)
    k.pivots[node] = dict(o=F(0, 0, 0).tolist(), axis=F.z.tolist(), up=F.y.tolist(), a0=a0, a1=a1); k.node = nd

# ---------------------------------------------------------------- steering wheels
def rimn(G): g = np.cross(np.roll(G, -1, 0)-np.roll(G, 1, 0), np.roll(G, -1, 1)-np.roll(G, 1, 1)); return nrm(g)*np.sign(((G-G.mean(1, keepdims=True))*g).sum())
def rim(k, F, R, a=.0150, b=.0165, seams=(), mat='leather', col=DK, st=(.45, .015, .02), grips=True, flat=0., n=112):
    """leather rim lying in the frame plane; section slightly oval, thumb swells near the spokes, stitched along the inside"""
    t = np.linspace(0, 2*math.pi, n, endpoint=False); q = R*np.ones(n)
    if flat: y = q*np.sin(t); lim = -R*(1-flat); q = np.where(y < lim, q*(1-(1-lim/(y+1e-9))*.92), q)
    P = F(q*np.cos(t), q*np.sin(t), 0); m = 20; an = np.linspace(0, 2*math.pi, m, endpoint=False); sw = np.zeros(n)
    if grips: sw = sum(.0022*np.exp(-(((t-c+math.pi) % (2*math.pi)-math.pi)/.17)**2) for c in (.62, math.pi-.62))
    ca, sa = np.cos(an), np.sin(an); pa = a*np.sign(ca)*np.abs(ca)**.92; pb = b*np.sign(sa)*np.abs(sa)**.92; dirs = nrm(P-F.o); rad = pa[None]+sw[:, None]*ca[None]; hgt = pb[None]*(1+sw[:, None]/b*.4); G = P[:, None]+rad[..., None]*dirs[:, None]+hgt[..., None]*F.z
    j = m//2-2; N = rimn(G); G[:, j] -= N[:, j]*.0011; k.grid(G, mat, cu=True, cv=True, N=rimn(G), col=col); nn = N[:, j]
    k.stitch(G[:, j]+nn*.0008, nn, .0052, .0040, .00048, closed=True, slant=.9, col=st)
    for c in seams:   # joints between leather sections
        T = -math.sin(c)*F.x+math.cos(c)*F.y; o = F(R*math.cos(c), R*math.sin(c)); dr = nrm(o-F.o); aa = np.linspace(0, 2*math.pi, 25)[:-1]; k.tube(o+np.cos(aa)[:, None]*(a+.0003)*dr+np.sin(aa)[:, None]*(b+.0003)*F.z, .0006, 'thread', 5, True, up=T, col=tuple(x*.5 for x in col))
    return P
def wheel_sport(k, F, R=.175, dish=.048, spokes=(0, math.pi, -math.pi/2), mat='alu', col=(.030, .030, .032), rmat='leather', rcol=DK, st=(.50, .012, .018), slots=3, sw=(.052, .034), emblem='emb_dragon', flat=0., grips=True, mark=None):
    """aftermarket three-spoke: machined plate with slots, six bolts, horn push. F at the rim plane centre, z to the driver"""
    k.node = 'wheel'; rim(k, F, R, seams=[s+d for s in spokes for d in (-.21, .21)], mat=rmat, col=rcol, st=st, flat=flat, grips=grips)
    hz = lambda r: -dish*(1-ss(.046, R-.012, r))-.0012; rh = .0405
    for a in spokes:
        f = F.rot(a); S = lambda u, v, f=f: f(u, v, hz(np.hypot(u, v))); L = R-.006; w0, w1 = sw[0]/2, sw[1]/2
        out = [(rh-.004, -w0*1.05), (.060, -w0), (.100, -w1*1.02), (L-.02, -w1), (L, -w1*1.35), (L, w1*1.35), (L-.02, w1), (.100, w1*1.02), (.060, w0), (rh-.004, w0*1.05)]; o = dens(fillet(out, [0, .02, .03, .01, .002, .002, .01, .03, .02, 0], 5), .006); H = []
        if slots == 3:
            for x0, x1 in ((.066, .088), (.095, .117), (.124, .147)): q = np.interp((x0+x1)/2, [.05, .1, .16], [w0, w1, w1])*.46; H.append(dens(rr(((x0+x1)/2, 0), x1-x0, q*2, q*.75, 6), .004))
        elif slots == 1: H.append(dens(fillet([(.070, -w0*.50), (.142, -w1*.42), (.142, w1*.42), (.070, w0*.50)], .007, 6), .005))
        k.sheet(S, o, H, mat, .0009, .0032, seg=2, step=.009, dirn=-F.z, hdir=-F.z, col=col); k.sheet(lambda u, v, S=S: S(u, v)-F.z*.0042, o, H, mat, .0004, .0, seg=1, step=.013, flipn=True, edges='none', col=col, lo=1)
    k.sheet(lambda u, v: F(u, v, hz(np.hypot(u, v))+.0002), circ((0, 0), .0455, 48), [circ((0, 0), .0265, 36)], mat, .001, .004, step=.02, dirn=-F.z, hdir=-F.z, col=col)
    f = F.at(0, 0, hz(0))
    for i in range(6): a = i*math.pi/3+.52; screw(k, f.at(.0365*math.cos(a), .0365*math.sin(a), .0002), .0040, col=(.5,)*3)
    k.lathe(f, [(.0268, -.002), (.0268, .0052), (.0258, .0066), (.0243, .0066), (.0236, .0052)], 'chrome', 48, col=(.10,)*3); k.lathe(f, [(.0236, .0050), (.0225, .0072), (.0150, .0092), (.00001, .0100)], 'gloss', 48, col=(.010,)*3, ang=70)
    label(k, f.at(0, 0, .0101), emblem, .026, .0002)
    k.lathe(f, [(.0445, -.012), (.0445, -.030), (.0380, -.040), (.0365, -.085)], 'hard', 40, col=BLK, ang=70); k.lathe(f, [(.030, -.003), (.030, -.012), (.0445, -.012)], 'alu', 40, col=(.25,)*3)   # boss kit behind the plate
    if mark: a = np.linspace(-.055, .055, 7)+math.pi/2; o = F(R*np.cos(a), R*np.sin(a)); an = np.linspace(0, 2*math.pi, 20, endpoint=False); d = nrm(o-F.o); G = o[:, None]+.0158*np.cos(an)[None, :, None]*d[:, None]+.0173*np.sin(an)[None, :, None]*F.z; k._sweep(G, o, rmat, False, False, False, dict(col=mark))
    k.pivots['wheel'] = dict(o=F(0, 0, 0).tolist(), axis=F.z.tolist(), up=F.y.tolist(), R=R); k.node = 'cabin'
def column(k, F, L=.20, stalks=True, keyside=1, hz=.085):
    """shroud split along its side, stalks with printed grips, ignition barrel with key. F as for the wheel"""
    f = F.at(0, 0, -hz); sec = [(-.052, -.030, .016), (.030, -.052, .02), (.052, -.030, .016), (.047, .024, .020), (.020, .040, .02), (-.020, .040, .02), (-.047, .024, .020)]; o = fillet([(a, b) for a, b, _ in sec], [r for *_, r in sec], 5)
    q = dens(o, .012); zs = np.array([0, .0015, .006, .05, .10, L]); sc = np.array([.90, .97, 1., 1.02, 1.05, 1.12]); P = np.stack([f(q[:, 0]*s, q[:, 1]*s, -z) for z, s in zip(zs, sc)]); k.grid(P, 'hard', cv=True, out=f(0, 0, -L/2), col=DK); k.sheet(lambda u, v: f(u, v, 0), q*.90, [circ((0, 0), .030, 28)], 'hard', .0008, .012, dirn=-f.z, col=DK)
    for sg in (1, -1): k.tube([f(sg*.0525, -.010, -.003), f(sg*.0545, -.010, -.10), f(sg*.0585, -.010, -L)], .0006, 'void', 5, col=(.003,)*3, lo=1)
    if stalks:
        for sg, nm in ((1, 'stalk_l'), (-1, 'stalk_w')):
            g = Fr(f(sg*.046, .012, -.030), f.x*sg+f.z*.10-f.y*.04, f.y); c = curve([(0, 0, 0), (.035, 0, .001), (.065, 0, .004), (.125, 0, .012)], 14); zz = 1 if g.z@f.z > 0 else -1; P = g(c[:, 0], c[:, 1], c[:, 2]*zz); r = np.interp(c[:, 0], [0, .05, .058, .11, .122, .125], [.0052, .0056, .0088, .0098, .0092, .0070]); k.tube(P, r, 'hard', 16, up=g.y, r2=.78, col=(.016,)*3)
            for x in (.088, .102): i = np.argmin(np.abs(c[:, 0]-x)); a = np.linspace(0, 2*math.pi, 17)[:-1]; k.tube(P[i]+np.cos(a)[:, None]*(r[i]*.78+.0002)*g.y+np.sin(a)[:, None]*(r[i]+.0002)*g.z, .0005, 'void', 4, True, up=g.x, col=(.004,)*3, lo=1)
            label(k, Fr(P[9]+f.z*(r[9]+.0004), g.x*sg, g.y), nm, .007, .0001)
    s = keyside; g = Fr(f(s*.056, -.020, -.055), -f.z*s, f.y); k.lathe(g, [(.017, -.006), (.017, .006), (.0155, .009), (.0125, .010), (.0125, .0085), (.00001, .0085)], 'satin', 32, col=(.10,)*3); h = g.at(0, 0, .009).rot(.5); k.box(h, .0025, .010, .014, 'chrome', .0004, col=(.5,)*3)
    b = Fr(h(-.0018, 0, .012), h.y, h.z); k.slab(b, fillet([(-.010, 0), (.010, 0), (.014, .022), (.008, .032), (-.008, .032), (-.014, .022)], .005, 4), .0036, 'rubber', .0010, [circ((0, .024), .003, 12)], col=(.012,)*3, back=True); ring = b(0, .024+.009, .0018); a = np.linspace(0, 2*math.pi, 29)[:-1]; k.tube(ring+np.cos(a)[:, None]*.011*nrm(np.cross(UP, b.z))+(np.sin(a)-.6)[:, None]*.011*UP, .0007, 'chrome', 6, True, up=b.z, col=(.6,)*3)
    c = curve([ring-UP*.016, ring-UP*.036+LF*.003, ring-UP*.058], 8); k.sweep(c, [(-.008, -.0009), (.008, -.0009), (.008, .0009), (-.008, .0009)], 'webbing', up=b.z, col=(.45, .02, .02))

# ---------------------------------------------------------------- hand controls
def boot(k, F, w, d, h, top=.012, folds=5, lean=(0, 0), mat='leather', col=BLK, r=.02, seams=4, st=(.35, .012, .016)):
    """gathered gaiter from a rounded rectangle up to a collar"""
    n = 60; m = 24; q = dens(rr((0, 0), w, d, r, 8), .004); o = even(np.concatenate([q, q[:1]]), n+1)[:n]; a = np.arctan2(o[:, 1], o[:, 0]); s = np.linspace(0, 1, m); P = np.empty((m, n, 3)); ph = np.random.default_rng(5).uniform(0, 6.28, 5)
    for i, t in enumerate(s):
        q = o*(1-t)**1.25+np.stack([np.cos(a), np.sin(a)], 1)*top*(1-(1-t)**1.25); w_ = np.sin(math.pi*t)**.8; wr = 1+w_*(.075*np.sin(a*2+t*9+ph[0])+.05*np.sin(a*5-t*7+ph[1])+.03*np.sin(a*9+t*13+ph[2])); fold = w_*.10*np.sin(t*folds*6.28+.7*np.sin(a*2+ph[3])+.4*np.sin(a*3+ph[4])); q = q*(wr+fold)[:, None]; z = h*(t**.80)+.004*w_*np.sin(a*3+ph[3]+t*4); P[i] = F(q[:, 0]+lean[0]*t**1.3, q[:, 1]+lean[1]*t**1.3, z)
    k.grid(P, mat, cv=True, out=F(0, 0, h*.4), col=col, uv=np.stack(np.meshgrid(s*h*1.6, np.linspace(0, (w+d)*2, n+1), indexing='ij'), -1)); N = k.parts[-1]['N'].reshape(m, n+1, 3)
    for j in range(seams): i = int((j+.5)*n/seams); k.stitch(P[:, i]+N[:, i]*.0004, N[:, i], .0048, .0034, .0004, col=st)
def shifter(k, F, L=.135, kind='alu', boot_=(.092, .110), col=(.55,)*3, st=(.35, .012, .016)):
    """F at the gate, z up along the lever, u right, v forward"""
    k.node = 'shift'; k.lathe(F, [(.0062, -.03), (.0062, L-.045), (.0052, L-.04)], 'chrome', 20, col=(.55,)*3); g = F.at(0, 0, L-.040)
    if kind == 'alu':
        k.lathe(g, [(.0085, -.008), (.0095, -.002), (.0112, .000), (.0128, .010), (.0160, .024), (.0192, .038), (.0200, .048), (.0188, .057), (.0155, .0625), (.0135, .0632)], 'alu', 44, col=col, ang=70); k.lathe(g, [(.0135, .0632), (.0130, .0624), (.00001, .0628)], 'gloss', 40, col=(.012,)*3); label(k, g.at(0, 0, .0629), 'gate6', .0200, .0002)
        for z in (.006, .0085): k.lathe(g, [(.0122, z), (.0131, z+.0008), (.0122, z+.0016)], 'alu', 44, col=(.12,)*3, lo=1)
    elif kind == 'ball': th = np.linspace(-1.25, math.pi/2, 14); k.lathe(g.at(0, 0, .030), [(.0235*math.cos(t)+1e-5, .0235*math.sin(t)) for t in th], 'gloss', 40, col=col, ang=80); label(k, g.at(0, 0, .0536), 'gate5', .020, .0002)
    elif kind == 'wood': k.lathe(g, [(.010, -.004), (.0135, .004), (.0195, .024), (.0215, .038), (.0190, .050), (.0120, .056), (.00001, .057)], 'wood', 44, col=(.16, .055, .018), ang=80); label(k, g.at(0, 0, .0571), 'gate4', .018, .0002)
    k.pivots['shift'] = dict(o=F(0, 0, -.05).tolist(), axis=F.x.tolist(), up=F.z.tolist()); k.lathe(F, [(.0063, L*.60), (.0125, L*.605), (.0145, L*.62), (.0140, L*.645), (.0110, L*.655), (.0063, L*.655)], 'leather', 28, col=BLK, ang=80); k.node = 'gaiter'; k.pivots['gaiter'] = dict(o=F(0, 0, 0).tolist(), axis=F.x.tolist(), up=F.z.tolist(), h=L*.63); boot(k, F.at(0, 0, .001), *boot_, L*.63, .0125, st=st); k.node = 'cabin'
def handbrake(k, F, L=.235, col=BLK, st=(.35, .012, .016), up=.30):
    """F at the pivot, x-dir forward along the lever, z up"""
    d = nrm(F.x*math.cos(up)+F.z*math.sin(up)); n = nrm(np.cross(F.y, d)); n = n if n@F.z > 0 else -n; k.node = 'hand'; at = lambda s, h=0: F.o+d*s+n*h
    s = np.array([.05, .10, .13, .135, .142, .17, .20, .228, .240, .245]); r = np.array([.0100, .0105, .0110, .0140, .0158, .0165, .0160, .0158, .0150, .0128]); P = np.array([at(q, .010*math.sin(q*9)) for q in s*(L/.245)]); k.tube(P, r, 'leather', 20, up=n, r2=1.08, col=col); e = nrm(P[-1]-P[-2]); g = Fr(P[-1], np.cross(n, e), n); g.z = e; k.lathe(g, [(.0125, -.001), (.0128, .0022), (.0105, .0032), (.0070, .0032), (.0070, .0105), (.0058, .0125), (.00001, .0130)], 'chrome', 28, col=(.6,)*3)
    q = P[3:9]+n*(r[3:9]*1.08+.0003)[:, None]; k.stitch(curve(q, 30), n, .0050, .0036, .0005, slant=.5, col=st)
    k.pivots['hand'] = dict(o=F.o.tolist(), axis=np.cross(d, n).tolist(), up=n.tolist()); k.node = 'cabin'; boot(k, Fr(F.o+F.x*.05+F.z*.012, F.y, F.x), .062, .130, .075, .014, folds=4, lean=(0, .055), seams=2, st=st)
def pedals(k, x, y, zf, kind='drilled', arm=1.):
    """clutch, brake, throttle, dead pedal (clutch towards +y, i.e. the driver's left)"""
    def plate(node, yy, w, h, zc, lean, xx=0., long=False):
        k.node = node; f = facing(Fr((x+xx, yy, zc), (0, -1, 0), (math.sin(lean), 0, math.cos(lean))), (-1, 0, .3)); H = []; nx, ny = max(2, round(w/.018)), max(2, round(h/.018)); q = [((i+.5)/nx-.5, (j+.5)/ny-.5) for i in range(nx) for j in range(ny)]; pts = [(a*(w-.010), b*(h-.012)) for a, b in q]
        if kind == 'drilled': H = [circ(p, .0042, 14) for p in pts]
        k.sheet(lambda u, v: f(u, v, -.0016*(v/(h/2))**2+.004), dens(rr((0, 0), w, h, .008, 5), .012), H, 'alu', .0010, .0035, step=.016, dirn=-f.z, hdir=-f.z, col=(.50,)*3); k.sheet(lambda u, v: f(u, v, -.0008), dens(rr((0, 0), w-.004, h-.004, .007, 4), .02), [], 'rubber', .0005, .006, dirn=-f.z, step=.03, col=(.010,)*3)
        if kind == 'drilled':
            for p in pts: k.lathe(f.at(*p, -.001), [(.0040, 0), (.0034, .0040), (.0028, .0066), (.0020, .0070), (.00001, .0070)], 'rubber', 10, col=(.010,)*3, lo=2)
        top = A(x+.13*arm, yy, zc+.30*arm) if not long else A(x+.10*arm, yy, zc+.22*arm)
        if node != 'cabin': k.sweep(curve([f(0, 0, -.006), f(0, .035, -.020), top-A(.03, 0, .06), top], 10), rr((0, 0), .008, .022, .003, 2), 'satin', up=(1, 0, .3), col=(.02,)*3); k.pivots[node] = dict(o=top.tolist(), axis=[0, 1, 0], up=[0, 0, 1])
        k.node = 'cabin'
    plate('clutch', y+.105, .058, .058, zf+.150, .50); plate('brake', y+.0, .072, .058, zf+.150, .50); plate('throttle', y-.085, .046, .125, zf+.105, .62, .015, True); plate('cabin', y+.205, .056, .185, zf+.115, .62, .02)

# ---------------------------------------------------------------- seats
class SeatS:
    """centre profile (x,z) swept with a section (y,h): flat insert, bolster crest, outer wall"""
    def __init__(s, prof, W, org):
        s.o = A(*org); s.P = curve([(a, b, 0) for a, b in prof], 240)[:, :2]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.P, axis=0), axis=1))]); s.L = L[-1]; s.l = L; T = nrm(np.gradient(s.P, axis=0))
        for _ in range(8): q = np.pad(T, ((1, 1), (0, 0)), 'edge'); T = nrm(q[:-2]+q[1:-1]+q[2:])
        s.T = T; s.N = np.stack([T[:, 1], -T[:, 0]], 1); s.f = pchip([w[0] for w in W], [np.array(w[1:]) for w in W]); s.c = {}
        if s.N[60, 1] < 0: s.N = -s.N
    def frame(s, t): x = np.asarray(t)*s.L; g = lambda Q: np.stack([np.interp(x, s.l, Q[:, 0]), np.interp(x, s.l, Q[:, 1])], -1); return g(s.P), nrm(g(s.T)), nrm(g(s.N))
    def sec(s, t):
        t = round(float(t), 5)
        if t not in s.c: ys, hs, yb, hb, yo, ho, yd, hd, rb = s.f(t)[0]; s.c[t] = np.array([(0, -.004), (ys*.6, -.001), (ys, hs), (yb, hb), (yo, ho), (yd, hd)]), rb
        return s.c[t]
BUCKET = dict(prof=[(.330, .150), (.352, .205), (.330, .262), (.262, .285), (.150, .268), (.020, .240), (-.075, .236), (-.128, .272), (-.158, .360), (-.186, .480), (-.216, .600), (-.248, .705), (-.268, .800), (-.284, .875), (-.306, .905), (-.340, .902)],
    W=[(0., .150, 0, .195, .004, .235, .0, .250, -.03, .03), (.13, .150, 0, .205, .010, .244, .012, .258, -.03, .03), (.22, .150, 0, .205, .048, .246, .052, .262, -.06, .035), (.36, .150, 0, .205, .080, .250, .080, .272, -.075, .04), (.47, .140, 0, .195, .088, .246, .088, .272, -.07, .04), (.56, .125, 0, .180, .100, .232, .102, .262, -.05, .04), (.66, .130, 0, .190, .085, .238, .092, .268, -.05, .04), (.745, .135, 0, .192, .060, .236, .078, .268, -.045, .035), (.795, .120, 0, .172, .038, .216, .056, .247, -.045, .032), (.835, .104, 0, .148, .022, .188, .032, .216, -.045, .03), (.870, .092, 0, .128, .012, .162, .018, .186, -.045, .03), (.905, .084, 0, .115, .009, .145, .010, .164, -.045, .03), (.94, .080, 0, .108, .008, .132, .006, .150, -.045, .03), (.965, .075, -.001, .100, .002, .122, -.004, .138, -.045, .03), (1., .070, -.002, .092, -.002, .110, -.010, .125, -.045, .03)])
def seat(k, org, spec=BUCKET, col=(.030, .030, .034), ins=(.055, .058, .066), acc=(.45, .012, .018), fab='fabric', imat='weave', harness=None, lean=0., back='carbon', rails=True, quilt=(.10, .16, .22), slots=True, top=.80, crook=.465):
    """one front seat; org = (x, y, floor z)"""
    S = SeatS(spec['prof'], spec['W'], org); z0 = org[2]; tl = np.unique(np.concatenate([np.linspace(0, 1, 62)]+[c+np.array([-.010, -.005, -.0022, 0, .0022, .005, .010]) for c in (crook, top, .30, *[.52+q for q in quilt])])); tl = tl[(tl >= 0) & (tl <= 1)]
    a = np.concatenate([np.linspace(0, .70, 6), [.80, .88, .94, .975, 1.]]); b_ = np.concatenate([[.025, .06, .12], np.linspace(.2, 1, 7)]); n1 = len(a); rows = []; sh = lambda P: -lean*np.maximum(P[..., 1]-.25, 0)
    for t in tl:
        C, rb = S.sec(t); p, T, N = S.frame(t); ys = C[2, 0]; in_ = np.stack([a*ys, np.interp(a*ys, C[:3, 0], C[:3, 1])], 1); out = even(fillet(np.array([C[2], C[3], C[4], C[5]]), [0, rb, rb*.9, 0], 7, False), 60); q = np.concatenate([in_, np.stack([np.interp(b_, np.linspace(0, 1, 60), out[:, i]) for i in range(2)], 1)])
        d = np.zeros(len(q)); dist = np.concatenate([(1-a)*ys, b_*.12]); dt = min(abs(t-s)*S.L for s in [.52+z for z in quilt]+[crook, top, .30]); inside = np.arange(len(q)) < n1   # padding between seams, creases at them
        if .10 < t < .985: d += -.0045*np.exp(-(dist/.0045)**2)
        d[inside] += -.0045*math.exp(-(dt/.0055)**2)+.0052*(1-math.exp(-(dt/.022)**2))*(1-a**6); d[~inside] += .003*(1-np.exp(-(b_*.12/.02)**2))-.0035*math.exp(-(abs(t-crook)*S.L/.0055)**2)
        dn = np.gradient(q, axis=0); dn = nrm(np.stack([-dn[:, 1], dn[:, 0]], 1)); q = q+dn*d[:, None]; rows.append((q[:, 0], q[:, 1], p, T, N))
    def pt(row, sg): y, h, p, T, N = row; P = p+N*h[:, None]; return np.stack([S.o[0]+P[:, 0]+sh(P), S.o[1]+sg*y, S.o[2]+P[:, 1]], 1)
    G = np.stack([np.concatenate([pt(r, 1)[::-1], pt(r, -1)[1:]]) for r in rows]); m = G.shape[1]; mid = (m-1)//2
    kt = ss(.62, .72, tl)[1:-1, None, None]*np.where(np.arange(m)[None, :, None] < mid-n1+1, 1, np.where(np.arange(m)[None, :, None] > mid+n1-1, 1, 0))   # flowing shoulder line
    for _ in range(14): G[1:-1] += kt*.5*((G[:-2]+G[2:])/2-G[1:-1])
    N = nrm(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))); N = N if N[len(N)//4, mid, 2] > 0 else -N
    U = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[:, mid], axis=0), axis=1))]); Vv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).mean(0))]); UV = np.stack(np.meshgrid(U, Vv, indexing='ij'), -1); i0, i1 = mid-n1+1, mid+n1-1; ti = lambda t: int(np.argmin(np.abs(tl-t)))
    def sub(r0, r1, c0, c1, mat, c): k.grid(G[r0:r1+1, c0:c1+1], mat, uv=UV[r0:r1+1, c0:c1+1], N=N[r0:r1+1, c0:c1+1], col=c)
    e = len(tl)-1; h_ = ti(top); sub(0, h_, 0, i0, fab, col); sub(0, h_, i1, m-1, fab, col); sub(0, h_, i0, i1, imat, ins); sub(h_, e, 0, m-1, fab, col); t0 = ti(.12)
    for c, s in ((i0, -1), (i1, 1)): k.stitch(G[t0:h_, c+s], N[t0:h_, c+s], .0060, .0042, .00052, col=acc)
    k.stitch(G[h_+1, i0:i1+1], N[h_+1, i0:i1+1], .006, .0042, .00052, col=acc)
    k.tube(even(np.concatenate([G[:, 0], G[-1, 1:-1], G[::-1, -1]]), 150), .0042, 'rubber', 8, col=BLK)
    # hard shell behind the foam: follows the outer edge of the cushion, bows backwards, ribs and slots, thickness at the rim
    nt, nw = 40, 23; ts = np.linspace(0, 1, nt); ws = np.linspace(-1, 1, nw); g0, g1 = [np.stack([np.interp(ts, tl, G[:, j, i]) for i in range(3)], 1) for j in (0, -1)]
    for _ in range(2): g0[1:-1] = (g0[:-2]+2*g0[1:-1]+g0[2:])/4; g1[1:-1] = (g1[:-2]+2*g1[1:-1]+g1[2:])/4
    mdl = (g0+g1)/2; tg = np.gradient(mdl, axis=0); tg[:, 1] = 0; tg = nrm(tg)
    for _ in range(10): tg[1:-1] = nrm(tg[:-2]+2*tg[1:-1]+tg[2:])
    out_ = np.stack([-tg[:, 2], 0*tg[:, 0], tg[:, 0]], 1); out_ = out_*np.sign((out_[nt//2]@A(-1, 0, 0)) or 1); R = np.empty((nt, nw, 3))
    for i, t in enumerate(ts):
        gap = max(0., (np.stack([np.interp(t, tl, G[:, mid, q]) for q in range(3)])-mdl[i])@out_[i]); dp = (gap+.012+.030*np.interp(t, [0, .15, .5, .85, 1], [.2, 1, 1, .7, .15]))*(1-np.abs(ws)**3.4); rib = .007*np.exp(-((np.abs(ws)-.45)/.09)**2)*ss(.5, .62, t)*(1-ss(.86, .96, t)); w = (ws[:, None]+1)/2; R[i] = g0[i]*(1-w)+g1[i]*w+out_[i]*(dp+rib)[:, None]
    e_ = G[-1]; f_ = np.maximum.accumulate((e_[:, 1]-e_[0, 1])/(e_[-1, 1]-e_[0, 1])); R += (np.stack([np.interp((ws+1)/2, f_, e_[:, q]) for q in range(3)], 1)-R[-1])[None]*ss(.78, 1., ts)[:, None, None]   # the shell closes on the welt over the arched top of the cushion
    k.grid(R, back, col=(.016,)*3 if back == 'carbon' else BLK); p = k.parts[-1]
    if (p['N'].reshape(nt, nw, 3)[nt*2//3, nw//2]@out_[nt*2//3]) < 0: p['N'] *= -1
    fix(p)
    def slot(t, y, w, h_, yaw=0):   # belt slots with a moulded ring
        C, _ = S.sec(t); p, T, Nn = S.frame(t); P = p+Nn*(np.interp(abs(y), C[:, 0], C[:, 1])+.0035); f = facing(Fr((S.o[0]+P[0]+sh(P), S.o[1]+y, S.o[2]+P[1]), (0, -1, 0), (T[0], 0, T[1])), (Nn[0], 0, Nn[1])).rot(yaw); o = rr((0, 0), w, h_, h_*.48, 8); k.sheet(lambda u, v: f(u, v, .002), grow(o, .0065), [o], 'gloss', .002, .006, dirn=-f.z, hdir=-f.z, hd=[.03], col=(.012,)*3); k.sheet(lambda u, v: f(u, v, -.0005), o, [], 'void', .0001, 0., edges='none', col=(.0015,)*3)
    if slots:
        for y in (-.066, .066): slot(.835, y, .062, .020, -.18*np.sign(y))
    if rails:
        for sg in (1, -1): y = S.o[1]+sg*.225; k.slab(facing(Fr((S.o[0]+.06, y, z0+.095), (1, 0, 0), (0, 0, 1)), (0, sg, 0)), fillet([(-.19, -.050), (.24, -.050), (.24, -.020), (.15, .020), (.02, .012), (-.10, .055), (-.17, .055)], .012, 4), .004, 'satin', .0008, [circ((-.12, .02), .007, 12), rr((.13, -.012), .05, .012, .0055, 4)], col=(.025,)*3, back=True); k.box(Fr((S.o[0]+.03, y-sg*.012, z0+.030), (1, 0, 0), (0, 1, 0)), .50, .034, .018, 'satin', .002, col=(.10,)*3); k.box(Fr((S.o[0]+.03, y-sg*.012, z0+.012), (1, 0, 0), (0, 1, 0)), .54, .026, .018, 'alu', .002, col=(.30,)*3)
        o = S.o; c = curve([(o[0]+.24, o[1]-.20, z0+.034), (o[0]+.33, o[1]-.19, z0+.038), (o[0]+.365, o[1]-.12, z0+.045), (o[0]+.37, o[1], z0+.047), (o[0]+.365, o[1]+.12, z0+.045), (o[0]+.33, o[1]+.19, z0+.038), (o[0]+.24, o[1]+.20, z0+.034)], 26); k.tube(c, .0055, 'satin', 8, col=(.02,)*3)
    if harness is not None: belts4(k, S, lean, harness)
    return S
WEB = [(-.0245, -.0006), (0, -.0009), (.0245, -.0006), (.0249, 0), (.0245, .0006), (0, .0009), (-.0245, .0006), (-.0249, 0)]
def web(k, P, up, col, w=1., n=26, mat='webbing', **q):
    P0 = np.asarray(P, float); P = curve(P0, n) if n else P0; up = np.asarray(up, float); U = up if up.ndim == 1 else np.stack([np.interp(np.linspace(0, 1, len(P)), np.linspace(0, 1, len(up)), up[:, i]) for i in range(3)], 1); k.sweep(P, [(a*w, b) for a, b in WEB], mat, up=U, col=col, **q)
def adjuster(k, f, along):
    """three-bar slide; along = webbing direction is v"""
    k.sheet(lambda u, v: f(u, v, .003), rr((0, 0), .066, .034, .004, 4), [rr((0, .008), .050, .006, .002, 3), rr((0, -.008), .050, .006, .002, 3)], 'chrome', .001, .003, dirn=-f.z, hdir=-f.z, col=(.20,)*3)
def belts4(k, S, lean, col):
    """four-point harness lying on the empty seat: shoulder straps with adjusters, lap straps, rotary buckle"""
    def on(t, y, h=.006): C, _ = S.sec(t); p, T, N = S.frame(t); P = p+N*(np.interp(abs(y), C[:, 0], C[:, 1])+h); return A(S.o[0]+P[0]-lean*max(P[1]-.25, 0), S.o[1]+y, S.o[2]+P[1]), A(N[0], 0, N[1])
    B, Bn = on(.415, 0, .016)
    for sg in (1, -1):
        q = [on(t, sg*y, h) for t, y, h in ((.838, .066, -.004), (.830, .066, .010), (.80, .067, .010), (.74, .070, .010), (.66, .074, .010), (.58, .070, .010), (.52, .058, .011), (.47, .040, .014), (.435, .024, .016))]; P, N = np.array([a for a, _ in q]), np.array([b for _, b in q]); web(k, P, N, col, n=34)
        adjuster(k, facing(Fr(P[5]+N[5]*.003, (0, -1, 0), P[4]-P[6]), N[5]), 1); web(k, [P[5]+N[5]*.006, P[6]+N[6]*.006+A(0, sg*.004, 0), P[6]*.4+P[7]*.6+N[6]*.012+A(0, sg*.012, 0)], N[5], col, n=8)
        q = [on(t, sg*y, h) for t, y, h in ((.445, .235, .012), (.43, .200, .012), (.415, .150, .010), (.408, .090, .011), (.412, .030, .016))]; P, N = np.array([a for a, _ in q]), np.array([b for _, b in q]); web(k, P, N, col, n=22)
        d = nrm(P[1]-P[3]); adjuster(k, facing(Fr(P[2]+N[2]*.003, np.cross(N[2], d), d), N[2]), 1)
    f = facing(Fr(B, (0, -1, 0), (.8, 0, .4)), Bn); k.lathe(f, [(.032, -.006), (.032, .004), (.0295, .0075), (.025, .0085)], 'satin', 44, col=(.02,)*3, ang=60); k.lathe(f, [(.0245, .0085), (.0245, .0125), (.022, .0145), (.00001, .0150)], 'satin', 44, col=(.50, .012, .012), ang=60); k.box(f.at(0, 0, .0145), .040, .009, .006, 'satin', .0015, col=(.50, .012, .012)); label(k, f.at(0, -.013, .0150), 'press', .0042, .0003)
def buckle(k, F, col=(.018,)*3):
    """seat belt socket on its stalk; F z up out of the slot"""
    k.box(F, .040, .022, .062, 'hard', .003, .006, col=col); k.box(F.at(0, .002, .0605), .028, .011, .0025, 'satin', .0008, col=(.55, .012, .010)); label(k, F.at(0, .002, .063), 'press', .004, .0003); k.box(F.at(0, -.0075, .0605), .028, .0030, .0020, 'void', .0003, col=(.003,)*3); k.tube([F(0, 0, .005), F(0, 0, -.05), F(-.01, 0, -.12)], .009, 'rubber', 10, r2=.6, col=BLK)

# ---------------------------------------------------------------- roof furniture
def aim(o, eye, rear):
    """yaw and lean of a mirror at o so that the eye looks out of the rear window"""
    n = nrm(nrm(A(*eye)-A(*o))+nrm(A(*rear)-A(*o))); b = (9, 0, 0)
    for y in np.linspace(-.7, .7, 141):
        for l in np.linspace(-.4, .4, 81): e = np.linalg.norm(face(o, l, y).z-n); b = min(b, (e, y, l))
    return b[1], b[2]
def mirror_in(k, o, w=.215, h=.058, yaw=0., pitch=0., stem=None):
    """inside mirror: thin shell, glass is a separate material; o centre, z towards the cabin"""
    k.node = 'mirror'; f = face(o, -pitch, yaw); q = ccw(dens(fillet([(-w/2, -h*.44), (0, -h*.50), (w/2, -h*.44), (w*.46, h*.46), (0, h*.52), (-w*.46, h*.46)], [.020, .3, .020, .018, .3, .018], 6), .012)); g = lambda e: grow(q, e)
    P = np.stack([f(g(e)[:, 0], g(e)[:, 1], z) for z, e in ((.0012, -.0045), (.0022, -.0030), (.0016, -.0008), (-.001, 0), (-.012, -.001), (-.024, -.008), (-.030, -.018))]); k.grid(P, 'hard', cv=True, out=f(0, 0, -.012), col=(.016,)*3); k.sheet(lambda u, v: f(u, v, -.030), g(-.018), [], 'hard', .001, 0, edges='none', flipn=True, col=(.016,)*3); k.sheet(lambda u, v: f(u, v, .0010), g(-.0045), [], 'mirror', .0002, 0, edges='none', col=(.8,)*3)
    k.box(Fr(f(0, -h*.5+.001, -.012), f.x, -f.z), .010, .006, .010, 'hard', .001, col=(.012,)*3); k.pivots['mirror'] = dict(o=f.o.tolist(), axis=f.z.tolist(), up=f.y.tolist(), w=w, h=h); k.node = 'cabin'
    if stem is not None: k.tube(curve([f(0, .008, -.028), f(0, .02, -.045), A(*stem)-A(0, 0, .015), stem], 12), np.interp(np.linspace(0, 1, 12), [0, .15, .9, 1], [.010, .0062, .0070, .016]), 'satin', 14, col=(.02,)*3)
def visor(k, S, y0, y1, d0, d1, th=.016, mat='vinyl', col=(.12, .115, .11), drop=.018, outer=1, label_=True):
    """sun visor hanging clear of the roof: S(d, y) = lining point. outer = sign of the hinge side; the rod runs along the front edge"""
    o = dens(rr(((d0+d1)/2, (y0+y1)/2), d1-d0, y1-y0, .028, 6), .015); mid = lambda u, v: np.clip(np.minimum(np.minimum(u-d0, d1-u), np.minimum(v-y0, y1-v))/.022, 0, 1); dn = A(0, 0, 1)
    f = lambda u, v: S(u, v)-dn*(drop+th*.45*mid(u, v)**.5)[..., None]; g = lambda u, v: S(u, v)-dn*(drop-th*.45*mid(u, v)**.5)[..., None]; u0, v0 = np.array([(d0+d1)/2]), np.array([(y0+y1)/2]); fl = nrm(np.cross(f(u0+.01, v0)-f(u0, v0), f(u0, v0+.01)-f(u0, v0)))[0, 2] > 0
    k.sheet(f, o, [], mat, .003, .003, step=.022, dirn=(0, 0, 1), col=col, flipn=fl); k.sheet(g, o, [], mat, .003, .003, step=.05, dirn=(0, 0, -1), col=col, flipn=not fl)
    k.tube(S(ccw(o)[:, 0], ccw(o)[:, 1])-dn*drop, .0036, mat, 8, True, up=(0, 0, 1), col=tuple(x*.62 for x in col))   # welt round the edge
    P, N = k.on(f, grow(ccw(o), -.0085)); N = np.where(N[:, 2:] > 0, -N, N); k.stitch(P+N*.0003, N, .0062, .0044, .00055, closed=True, col=tuple(x*2.1 for x in col))
    e = y1 if outer > 0 else y0; n_ = y0 if outer > 0 else y1; dr = d1-.012; pt = lambda y, h: S(np.array([dr]), np.array([y]))[0]-dn*h; R_ = np.stack([pt(y, drop) for y in np.linspace(n_-outer*.016, e+outer*.020, 14)]); k.tube(R_, .0042, 'satin', 10, col=(.03,)*3)   # pivot rod
    q = pt(e+outer*.020, 0); hb = Fr(q, (1, 0, 0), (0, 1, 0)); hb = hb if hb.z[2] < 0 else Fr(q, (1, 0, 0), (0, 1, 0), True); k.slab(hb, rr((0, 0), .046, .030, .010, 6), .0075, 'hard', .002, col=(.075, .073, .070)); k.lathe(hb, [(.0085, .006), (.0085, drop-.002), (.0070, drop+.004), (.00001, drop+.005)], 'hard', 20, col=(.055,)*3, ang=60); screw(k, hb.at(.015, 0, .0072), .0032, col=(.2,)*3); screw(k, hb.at(-.015, 0, .0072), .0032, col=(.2,)*3)
    q = pt(n_-outer*.014, 0); cb = Fr(q, (1, 0, 0), (0, 1, 0)); cb = cb if cb.z[2] < 0 else Fr(q, (1, 0, 0), (0, 1, 0), True); k.slab(cb, rr((0, 0), .024, .018, .004, 4), .006, 'hard', .0015, col=(.075, .073, .070)); k.slab(cb.at(0, 0, .005), rr((0, 0), .013, .013, .003, 4), drop+.001, 'hard', .002, col=(.055,)*3)
    if label_:
        c = f(np.array([d0+.030]), v0)[0]; F = Fr(c, (0, -1, 0), nrm(f(np.array([d0+.05]), v0)[0]-c)); F = F if F.z[2] < 0 else Fr(c, (0, 1, 0), F.y); k.slab(F, rr((0, 0), .070, .021, .003, 4), .0004, 'hard', .0002, col=(.55, .53, .47), edges='none'); k.box(F.at(-.027, 0, .0004), .009, .012, .0001, 'hard', .0001, col=(.75, .42, .02), edges='none')
        for i in range(4): k.box(F.at(.005, .0055-i*.0036, .0004), .044-.008*(i == 3), .0011, .0001, 'hard', .0001, col=(.05,)*3, edges='none')
