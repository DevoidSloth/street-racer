"""Things people carry and wear, modelled in numbers.   python3 props.py <work dir>
Each item sits at the origin of the bone that holds it. Colour of fixed parts is packed into the texture coordinates."""
import sys, json, numpy as np
TAU = np.pi*2; OUT = {}
TINT, SHELL, FIX, CLEAR, GLOW = 6, 4, 7, 9, 10
class M:
    def __init__(s): s.v, s.n, s.uv, s.p, s.f = [], [], [], [], []; s.o = 0
    def add(s, P, part=TINT, col=None, uv=None, closed=(False, True), flip=False, rough=.5):
        """a grid of points (rows, cols, 3)"""
        P = np.asarray(P, float); r, c = P.shape[:2]; a = np.arange(r*c).reshape(r, c); q = []
        for i in range(r-1+(closed[0])):
            for j in range(c-1+(closed[1])): i2, j2 = (i+1) % r, (j+1) % c; q += [[a[i, j], a[i, j2], a[i2, j2]], [a[i, j], a[i2, j2], a[i2, j]]]
        f = np.array(q); v = P.reshape(-1, 3); f = f[:, ::-1] if flip else f; fn = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]]); ok = np.linalg.norm(fn, axis=1) > 1e-10; f, fn = f[ok], fn[ok]; n = np.zeros_like(v); [np.add.at(n, f[:, k], fn) for k in range(3)]; key = np.round(v*1e5).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); g = np.zeros((inv.max()+1, 3)); np.add.at(g, inv.ravel(), n); n = g[inv.ravel()]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        if part in (FIX, GLOW, CLEAR) and col is not None: R, G, B = [int(round(max(0, min(1, x))*255)) for x in col]; u = np.tile([[(R*256+G)/65535*4, (B*256+int(rough*255))/65535*4]], (len(v), 1))
        else: u = np.stack(np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r)), 2).reshape(-1, 2) if uv is None else np.asarray(uv, float).reshape(-1, 2)
        s.v.append(v); s.n.append(n); s.uv.append(u); s.p.append(np.full(len(v), part)); s.f.append(f+s.o); s.o += len(v); return s
    def lathe(s, prof, k=12, ax=2, c=(0, 0, 0), sq=(1, 1), **kw): t = np.linspace(0, TAU, k, endpoint=False); P = np.array([[(np.cos(a)*r*sq[0], np.sin(a)*r*sq[1], h) for a in t] for r, h in prof]); P = P if ax == 2 else P[..., [2, 0, 1]] if ax == 0 else P[..., [1, 2, 0]]; return s.add(P+np.array(c), **kw)
    def tube(s, pts, r, k=6, **kw):
        pts = np.asarray(pts, float); T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.array([.31, .22, .93]); A = np.cross(T, u); A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(T, A); t = np.linspace(0, TAU, k, endpoint=False); r = np.broadcast_to(r, len(pts)); return s.add([[p+rr*(np.cos(x)*a+np.sin(x)*b) for x in t] for p, a, b, rr in zip(pts, A, B, r)], **kw)
    def box(s, c, h, r=.006, k=3, bulge=0, **kw):
        """rounded box: rows run up z"""
        c, h = np.array(c, float), np.array(h, float); t = np.concatenate([np.linspace(0, np.pi/2, k)+i*np.pi/2 for i in range(4)]); sx = np.repeat([1, -1, -1, 1], k); sy = np.repeat([1, 1, -1, -1], k); rows = []
        for z, e in [(-1, .0), (-1, .6), (-1, 1.), (-.4, 1.+bulge), (.3, 1+bulge*.8), (1, 1.), (1, .6), (1, .0)]: zz = z*h[2]*(1 if e > .7 else 1)-(np.sign(z)*r*(e if e == 1. and abs(z) == 1 else 0)); f = max(e, .001); rows.append(np.stack([(sx*(h[0]-r)+np.cos(t)*r)*(f if e < .7 else 1+(e-1)), (sy*(h[1]-r)+np.sin(t)*r)*(f if e < .7 else 1+(e-1)*2), np.full(len(t), zz)], 1)+c)
        return s.add(rows, **kw)
def item(name, build, lods=(1., .6, .35), **info):
    L = []
    for q in list(lods)+[lods[-1]]:
        m = M(); build(m, q); v, n, uv, p, f = [np.concatenate(a) for a in (m.v, m.n, m.uv, m.p, m.f)]; w = np.zeros((len(v), 36)); w[:, 0] = 1; L.append(dict(v=v, n=n, uv=uv, part=p, ao=np.ones(len(v)), w=w, f=f))
    OUT[name] = (L, info); print(name, [len(l['f']) for l in L])
N = lambda k, q, lo=5: max(lo, int(round(k*q)))
BK, ST, WD, LT = (.03, .03, .035), (.62, .63, .65), (.36, .20, .10), (.30, .17, .09)
# umbrella: grip at the origin, straight up
def umbrella(part, dome=False):
    def b(m, q):
        k = 8 if q < .5 else 16; R, H = (.42, .86) if dome else (.53, .80); rows = N(6, q, 4); G = []; uv = []
        for i in range(rows+1):
            t = i/rows; a = t*(1.22 if dome else .92); row = []; ur = []
            for j in range(k+1): th = j/k*TAU; sag = 1-.045*t*t*(1-abs(np.cos(th*4)))*(1 if q > .5 else 0); r = R*np.sin(a)/np.sin(1.22 if dome else .92)*sag; row.append((np.cos(th)*r, np.sin(th)*r, H-(1-np.cos(a))*R*(1.05 if dome else .62)/(1-np.cos(.92) if not dome else .66)*(.46 if not dome else .72)-(1-sag)*-.0)); ur.append((j/k, t))
            G.append(row); uv.append(ur)
        m.add(G, part, uv=uv if part != CLEAR else None, closed=(False, False), col=None)
        if part == CLEAR: m.uv[-1] = np.asarray(uv, float).reshape(-1, 2)
        m.tube([(0, 0, -.09), (0, 0, H*.5), (0, 0, H+.05)], .0045, 5, part=FIX, col=ST, rough=.3)
        if q > .5:
            th = np.linspace(-np.pi/2, np.pi*.62, 8); m.tube([(0, 0, .02), (0, 0, -.06)]+[(.028-.028*np.cos(x+np.pi/2)*1, 0, -.075-.028*np.sin(x+np.pi/2)) for x in th], .0095, 6, part=FIX, col=BK if part != SHELL else WD, rough=.4)
            for j in range(8): a = j/8*TAU; m.tube([(0, 0, H-.18), (np.cos(a)*R*.5, np.sin(a)*R*.5, H-.045 if not dome else H-.10)], .0022, 3, part=FIX, col=ST, rough=.3)
    return b
item('umbrella', umbrella(SHELL)); item('umbrella_clear', umbrella(CLEAR), clear=True); item('umbrella_dome', umbrella(CLEAR, True), clear=True)
def folded(m, q): m.lathe([(.001, -.58), (.006, -.56), (.012, -.45), (.020, -.2), (.024, .0), (.012, .05), (.005, .07), (.005, .12)], N(9, q), part=SHELL); m.tube([(0, 0, .10), (0, 0, .16), (.012, 0, .185), (.035, 0, .185), (.045, 0, .16)], .009, 5, part=FIX, col=WD)
item('umbrella_shut', folded)
# bags hang from the hand (origin = grip) or lie on the chest bone (origin = that joint, facing -y)
def strap(m, a, b, sag, r=.0055, col=None, k=7): t = np.linspace(0, 1, k); m.tube([np.array(a)*(1-x)+np.array(b)*x+np.array([0, 0, sag*4*x*(1-x)]) for x in t], r, 4, **(dict(part=FIX, col=col) if col else dict(part=TINT)))
def handbag(m, q): m.box((0, 0, -.27), (.055, .135, .095), .02, N(3, q, 2), .12); m.box((.0, 0, -.225), (.060, .137, .045), .018, 2); [strap(m, (x, -.09, -.18), (x, .09, -.18), .155) for x in (-.03, .03)]; m.box((.064, 0, -.25), (.004, .016, .010), .003, 2, part=FIX, col=(.75, .62, .35), rough=.25)
item('handbag', handbag)
def tote(m, q): m.box((0, 0, -.42), (.045, .185, .17), .015, N(3, q, 2), .25); [strap(m, (x, -.08, -.26), (x, .08, -.26), .24, .007) for x in (-.03, .03)]
item('tote', tote)
def shopper(m, q): m.box((0, 0, -.36), (.05, .13, .16), .004, 2, .02, part=FIX, col=(.90, .88, .84), rough=.7); m.box((0, 0, -.36), (.052, .132, .035), .004, 2, part=TINT); [strap(m, (x, -.05, -.2), (x, .05, -.2), .19, .003, (.8, .78, .7)) for x in (-.03, .03)]
item('shopper', shopper)
def basket(m, q): m.lathe([(.001, -.40), (.12, -.40), (.15, -.30), (.17, -.22), (.175, -.21), (.165, -.21), (.13, -.26), (.001, -.27)], N(14, q, 7), sq=(.72, 1), part=FIX, col=(.62, .44, .24), rough=.8); [strap(m, (x, -.1, -.22), (x, .1, -.22), .20, .008, (.40, .24, .13)) for x in (-.08, .08)]; [m.lathe([(.001, -.02), (.03, -.012), (.036, .008), (.02, .03), (.001, .034)], 7, c=(x, y, -.225), part=FIX, col=c, rough=.4) for x, y, c in ((-.03, -.05, (.75, .35, .08)), (.04, .02, (.72, .52, .10)), (-.02, .07, (.30, .42, .12)))]
item('basket', basket)
def briefcase(m, q): m.box((0, 0, -.22), (.042, .195, .13), .012, N(3, q, 2), .03, part=FIX, col=(.05, .04, .04), rough=.4); strap(m, (0, -.06, -.09), (0, .06, -.09), .085, .009, (.04, .03, .03))
item('briefcase', briefcase)
def backpack(m, q): m.box((0, .185, .07), (.150, .085, .215), .05, N(4, q, 2), .22); m.box((0, .285, -.02), (.115, .030, .105), .03, N(3, q, 2), .1); m.tube([(-.12, .26, .16), (0, .285, .17), (.12, .26, .16)], .004, 3, part=FIX, col=BK); [m.tube([(x, .13, .26), (x*.98, .03, .285), (x*.95, -.075, .24), (x*1.0, -.135, .12), (x*1.15, -.10, -.02), (x*1.3, .06, -.10), (x*1.1, .13, -.11)], .013, 5, part=FIX, col=(.07, .07, .075), rough=.8) for x in (-.105, .105)]; m.tube([(0, .19, .29), (0, .2, .335), (0, .23, .335), (0, .24, .29)], .006, 4, part=FIX, col=BK)
item('backpack', backpack)
def cross(m, q): m.box((.185, -.01, -.26), (.035, .095, .07), .022, N(3, q, 2), .2); m.box((.2, -.01, -.235), (.028, .097, .046), .02, 2); th = np.linspace(0, 1, 9); m.tube([(.185, -.09, -.20), (.12, -.135, -.05), (0, -.145, .09), (-.085, -.085, .245), (-.10, .02, .275), (-.07, .12, .20), (.05, .15, .02), (.15, .10, -.14), (.19, .07, -.20)], .0075, 4, part=FIX, col=LT, rough=.5)
item('crossbag', cross)
def phone(m, q): m.box((0, 0, 0), (.0045, .037, .076), .004, 2, part=FIX, col=(.04, .04, .05), rough=.2); P = [[(.0052, y, z) for y in (-.033, .033)] for z in (-.071, .071)]; m.add(P, GLOW, col=(.55, .68, .85), closed=(False, False))
item('phone', phone, small=True)
def camera(m, q): m.box((0, 0, 0), (.030, .062, .040), .008, 2, part=FIX, col=(.05, .05, .055), rough=.45); m.box((0, 0, .044), (.02, .022, .012), .006, 2, part=FIX, col=(.05, .05, .055)); m.lathe([(.029, .02), (.031, .05), (.029, .075), (.024, .075), (.018, .068), (.001, .066)], N(10, q), ax=0, part=FIX, col=(.03, .03, .035), rough=.2)
item('camera', camera, small=True)
def cup(m, q): m.lathe([(.001, -.055), (.028, -.055), (.038, .045), (.040, .047), (.040, .056), (.032, .060), (.001, .060)], N(10, q), part=FIX, col=(.88, .87, .84), rough=.6); m.lathe([(.0335, -.025), (.0385, .025)], N(10, q), part=TINT)
item('cup', cup, small=True)
def stick(m, q): m.tube([(0, 0, .03), (0, 0, -.4), (0, 0, -.86)], [.010, .009, .007], 5, part=FIX, col=(.24, .13, .07), rough=.5); m.tube([(-.05, 0, .035), (0, 0, .043), (.06, 0, .03)], .011, 5, part=FIX, col=(.24, .13, .07))
item('stick', stick)
def suitcase(m, q): m.box((0, .30, -.42), (.20, .125, .29), .03, N(3, q, 2), .02); m.tube([(-.08, .30, -.14), (-.08, .12, .0), (0, .02, .0), (.08, .12, .0), (.08, .30, -.14)], .006, 4, part=FIX, col=ST); [m.lathe([(.001, -.012), (.025, -.012), (.025, .012), (.001, .012)], 7, ax=0, c=(x, y, -.735), part=FIX, col=BK) for x in (-.15, .15) for y in (.21, .39)]
item('suitcase', suitcase)
# headwear: origin at the middle of the skull between the eyes' height, face towards -y; skull about .078 x .100 x .125 up
RX, RY = .082, .103
def crown(m, prof, k, q, part=TINT, sx=1, c=(0, .012, 0), **kw): m.lathe(prof, N(k, q, 8), sq=(RX/.1*sx, RY/.1), c=c, part=part, **kw)
def sunhat(m, q):
    k = N(26, q, 12); th = np.linspace(0, TAU, k, endpoint=False); P = []
    for r, z in ((.001, .148), (.055, .146), (.085, .128), (.100, .085), (.104, .052), (.135, .046), (.19, .036), (.24, .022)): P.append([(np.cos(a)*r*.86*(1 if r > .11 else .95), np.sin(a)*r*1.04+.012, z+(r > .12)*.018*np.sin(a*2+.6)*(r/.24)-(r > .12)*.02*max(0, -np.sin(a))*(r/.24)) for a in th])
    m.add(P, FIX, col=(.78, .64, .42), rough=.8); m.lathe([(.1045, .056), (.1035, .082)], k, sq=(.835, 1.055), c=(0, .012, 0), part=TINT)
item('sunhat', sunhat, hat=.050)
def panama(m, q):
    k = N(22, q, 10); th = np.linspace(0, TAU, k, endpoint=False); P = [[(np.cos(a)*r*.84, np.sin(a)*r*1.05+.012, z-(.014*abs(np.cos(a)) if r < .05 else 0)-(r > .12)*.012*abs(np.sin(a))**2+(r > .12)*.012*abs(np.cos(a))) for a in th] for r, z in ((.001, .128), (.045, .142), (.072, .140), (.092, .115), (.101, .070), (.104, .050), (.135, .046), (.165, .048))]; m.add(P, FIX, col=(.86, .80, .66), rough=.75); m.lathe([(.1045, .052), (.1035, .076)], k, sq=(.835, 1.05), c=(0, .012, 0), part=TINT)
item('panama', panama, hat=.048)
def cap(m, q):
    crown(m, [(.001, .140), (.045, .136), (.078, .118), (.097, .085), (.103, .045), (.103, .036)], 18, q); a = np.linspace(-1.05, 1.05, N(9, q)); m.add([[(np.sin(t)*r*.80, -np.cos(t)*r*1.02+.012+(r-.1)*-.25*np.cos(t), .042-(r-.1)*.22-.010*(1-np.cos(t))) for t in a] for r in (.1, .13, .158)], TINT, closed=(False, False)); m.lathe([(.001, .143), (.007, .142), (.008, .138)], 6, c=(0, .012, 0), part=TINT)
item('cap', cap, hat=.038)
def beanie(m, q):
    k = N(30, q, 12); th = np.linspace(0, TAU, k, endpoint=False); P = [[(np.cos(a)*r*.86*(1+.012*np.cos(a*k/2)), np.sin(a)*r*1.05*(1+.012*np.cos(a*k/2))+.016, z+.012*np.sin(a)) for a in th] for r, z in ((.001, .160), (.035, .156), (.066, .142), (.090, .112), (.102, .078), (.106, .058), (.112, .055), (.114, .030), (.110, .012), (.104, .012))]; m.add(P, TINT)
item('beanie', beanie, hat=.012)
def bobble(m, q):
    beanie(m, q); r = np.random.RandomState(3); k = N(10, q, 6); P = []
    for i in range(6): a = i/5*np.pi; P.append([np.array([np.sin(a)*np.cos(t), np.sin(a)*np.sin(t), np.cos(a)])*(.036+r.uniform(-.004, .004)*(0 < i < 5))+(0, .016, .188) for t in np.linspace(0, TAU, k, endpoint=False)])
    m.add(P, FIX, col=(.86, .83, .78), rough=.95, flip=True)
item('bobble', bobble, hat=.012)
def kasa(m, q): # woven travelling hat
    crown(m, [(.001, .175), (.05, .155), (.12, .108), (.20, .050), (.225, .030), (.222, .026), (.12, .092), (.001, .150)], 22, q, FIX, sx=1.15, col=(.60, .45, .24), rough=.8)
item('kasa', kasa, hat=.04)
def bucket(m, q): crown(m, [(.001, .140), (.070, .140), (.088, .128), (.101, .062), (.112, .040), (.140, .008), (.138, .006), (.110, .036)], 20, q)
item('bucket', bucket, hat=.030)
def shades(m, q, lens=(.02, .02, .025)): # glasses
    for x in (-1, 1): a = np.linspace(0, TAU, N(10, q, 6), endpoint=False); m.add([[(x*.031+np.cos(t)*.022*r, -.108+.016*(x*.031+np.cos(t)*.022*r)**2/.0028-(0 if r else .001), np.sin(t)*.018*r-.012) for t in a] for r in (.001, 1.)], FIX, col=lens, rough=.12); m.tube([(x*.052, -.098, -.006), (x*.074, -.05, -.006), (x*.076, .0, -.010)], .0018, 3, part=FIX, col=BK)
    m.tube([(-.010, -.108, -.006), (.010, -.108, -.006)], .0018, 3, part=FIX, col=BK)
item('shades', shades, small=True)
def scarf(m, q): # wraps the neck: origin at the neck joint
    k = N(18, q, 9); r = np.random.RandomState(5); jit = r.uniform(-1, 1, (8, 40)); th = np.linspace(0, TAU, k, endpoint=False); P = [[(np.cos(a)*x*(1+.05*jit[i, j % 40]), np.sin(a)*x*.98+y+.006*jit[i, (j*3+5) % 40], z+.010*jit[i, (j*2+9) % 40]-.018*np.cos(a-TAU*.75)) for j, a in enumerate(th)] for i, (x, y, z) in enumerate(((.062, .014, .085), (.086, .012, .080), (.098, .008, .045), (.090, .010, .022), (.104, .006, .000), (.108, .004, -.030), (.085, .008, -.040)))]; m.add(P, TINT, flip=True)
    for x, L, y in ((.038, .34, -.128), (-.012, .26, -.137)): m.add([[(x+np.cos(a)*(.040 if 0 < i else .02)+.005*np.sin(t*7+x*40), y-.014*np.sin(t*2.6)-.008+np.sin(a)*.0095, .02-t*L) for a in np.linspace(0, TAU, N(10, q, 6), endpoint=False)] for i, t in enumerate(np.linspace(0, 1, N(8, q, 4)))], TINT)
item('scarf', scarf)
def headphones(m, q): a = np.linspace(0, np.pi, 11); m.tube([(np.cos(t)*.094, .012, .02+np.sin(t)*.128) for t in a], .006, 5, part=FIX, col=BK); [m.lathe([(.001, -.012), (.034, -.012), (.038, 0), (.030, .012), (.001, .014)], 10, ax=0, c=(x, .012, -.012), part=TINT) for x in (-.088, .088)]
item('headphones', headphones)
def lantern(m, q): m.lathe([(.03, -.12), (.07, -.15), (.085, -.21), (.07, -.27), (.03, -.30)], N(12, q, 7), part=GLOW, col=(1., .55, .22)); [m.lathe([(.001, z-.008), (.04, z-.008), (.04, z+.008), (.001, z+.008)], 8, part=FIX, col=BK) for z in (-.115, -.305)]; strap(m, (0, -.02, -.11), (0, .02, -.11), .11, .002, BK)
item('lantern', lantern)
for n, (L, info) in OUT.items(): np.savez(f'{sys.argv[1]}/out/prop_{n}.npz', info=json.dumps(info), **{f'{k}{i}': a for i, l in enumerate(L) for k, a in l.items()})
