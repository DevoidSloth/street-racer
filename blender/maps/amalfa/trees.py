"""Stage 5b (CPU): plants from leaf cards (atlas of foliage.py) on modelled wood, two levels each -> work/lib_b.npz, public leaf_a.webp / leaf_n.webp"""
import numpy as np, cv2
from geo import Mesh, hexc, LAY
import layout as L
LIB = {}
class Tree:
    def __init__(s, seed): s.m = Mesh(); s.g = []; s.r = np.random.default_rng(seed)
    def wood(s, p, r, col='#ffffff', k=7, lay='bark2', ao=.75): n0 = s.m.n; s.m.tube(p, r, col, lay, k, uvs=1.); s.g.append(np.full((s.m.n-n0, 3), ao))
    def spray(s, p, d, size, cell, out, ao, asp=1., tone=1., roll=None):
        """a spray growing from p along d; its plane is turned at random but rather faces the sky and the outside"""
        d = d/np.linalg.norm(d); f = np.asarray(out, float)*.6+np.array([0, .5, 0])+s.r.normal(size=3)*(.75 if roll is None else roll); f -= d*(f@d); f = f/np.linalg.norm(f) if np.linalg.norm(f) > .05 else np.cross(d, [1, 0, 0]); s.card(p, f, size, cell, up=d, nrm=np.asarray(out)*1.+[0, .3, 0]+f*.25+s.r.normal(size=3)*.12, ao=ao, tint=np.clip(255*tone*s.r.uniform(.84, 1.0)*np.array([1, 1, s.r.uniform(.88, 1)]), 0, 255), asp=asp, pivot=0, inset=.004)
    def cloud(s, c, R, n, size, cells, up=.35, asp=1., inner=(.05, .55), lo=-.35, ao0=.34):
        """foliage round c: sprays start inside and grow outwards, the heart stays dark"""
        c = np.asarray(c, float); R = np.broadcast_to(np.asarray(R, float), (3,))
        for i in range(n):
            y = 1-(i+.5)/n*(1-lo); a = i*2.39996+s.r.normal(0, .35); q = np.sqrt(max(0, 1-y*y)); d = np.array([np.cos(a)*q, y, np.sin(a)*q])+s.r.normal(size=3)*.16; d /= np.linalg.norm(d); k = s.r.uniform(*inner); g = d+np.array([0, up, 0])+s.r.normal(size=3)*.22; s.spray(c+d*R*k, g, size*s.r.uniform(.78, 1.18), cells[s.r.integers(len(cells))], d, np.clip(ao0+(.92-ao0)*(k/inner[1])*.65+.30*d[1], .22, 1.05), asp)
    def card(s, c, n, size, cell, up=None, nrm=None, ao=1., asp=1., tint='#ffffff', pivot=.5, inset=.02, bend=0.):
        """quad centred at c (or pivot from its foot) facing n"""
        n = n/np.linalg.norm(n); up = np.array([0, 1., 0]) if up is None else up; x = np.cross(up, n); l = np.linalg.norm(x); x = x/l if l > .05 else np.array([1., 0, 0]); y = np.cross(n, x); w, h = size*asp/2, size; u0, v0 = (cell % 4)/4, (cell//4)/4; a = inset/4; U = np.array([[u0+a, v0+.25-a], [u0+.25-a, v0+.25-a], [u0+.25-a, v0+a], [u0+a, v0+a]])*100
        if bend == 0: P = np.array([c-x*w-y*h*pivot, c+x*w-y*h*pivot, c+x*w+y*h*(1-pivot), c-x*w+y*h*(1-pivot)]); T = [[0, 1, 2], [0, 2, 3]]
        else:
            t = np.linspace(0, 1, 5); q = c+y*(t*h-h*pivot*0)[:, None]*1.; q = c+y*(np.sin(t*bend)/bend*h)[:, None]-n*((1-np.cos(t*bend))/bend*h)[:, None]; P = np.stack([q-x*w, q+x*w], 1).reshape(-1, 3); U = np.stack([np.stack([np.full(5, u0+a), v0+.25-a-t*(.25-2*a)], 1), np.stack([np.full(5, u0+.25-a), v0+.25-a-t*(.25-2*a)], 1)], 1).reshape(-1, 2)*100; T = sum([[[2*i, 2*i+1, 2*i+3], [2*i, 2*i+3, 2*i+2]] for i in range(4)], [])
        N = n if nrm is None else nrm; s.m.add(P, np.asarray(N)/np.linalg.norm(N), U, tint, 'leaf', T); s.g.append(np.full((len(P), 3), ao) if np.ndim(ao) == 0 else np.asarray(ao)[:, None].repeat(3, 1))
    def blob(s, c, R, n, size, cells, squash=1., flat=.5, up=False, inner=.25, tone=None):
        c = np.asarray(c, float); R = np.broadcast_to(np.asarray(R, float), (3,))
        for _ in range(n):
            d = s.r.normal(size=3); d /= np.linalg.norm(d); 
            if d[1] < -.35: d[1] *= -.6; d /= np.linalg.norm(d)
            k = 1-inner*s.r.random()**1.5; p = c+d*R*k; nn = d*flat+s.r.normal(size=3)*(1-flat)*.8; ao = np.clip(.42+.50*(k-(1-inner))/inner*.6+.34*d[1], .25, 1.05); s.card(p, nn, size*s.r.uniform(.8, 1.25), cells[s.r.integers(len(cells))], up=(np.array([0, 1., 0]) if up else s.r.normal(size=3)), nrm=d*1.0+[0, .25, 0]+s.r.normal(size=3)*.18, ao=ao, tint=np.clip(255*s.r.uniform(.84, 1.0)*np.array([1, 1, s.r.uniform(.85, 1)]), 0, 255))
    def out(s, name): v, t = s.m.arrays(); LIB[name] = (v, t, np.concatenate(s.g)); return s
def curve(a, b, r, n=6, wob=.3): t = np.linspace(0, 1, n)[:, None]; w = r.normal(size=3)*wob; w[1] = 0; return np.asarray(a)*(1-t)+np.asarray(b)*t+w*np.sin(t*np.pi)+np.array([0, .25, 0])*np.linalg.norm(np.asarray(b)-np.asarray(a))*(t*(1-t))
def pine(name, H, Rc, seed, clouds=15, flat=1., fork=.52, lean=.9):
    """umbrella pine: bare leaning trunk with plates of bark, limbs opening like the ribs of a parasol, separate plates of needles with sky between"""
    for lod in (0, 1):
        s = Tree(seed); r = s.r; far = lod == 1; le = r.normal(size=2)*lean; fk = np.array([le[0], H*fork, le[1]]); t = np.linspace(0, 1, 9)[:, None]; tr = t*fk+np.sin(t*3.1)*np.array([.4*r.normal(), 0, .4*r.normal()]); tr = tr[::(1 if not far else 2)]; tq = t[::(1 if not far else 2), 0]; r0 = H*.026; s.wood(tr, r0*(1.2-.5*tq)+r0*.6*np.exp(-tq*12), k=10 if not far else 5, lay='bark'); nl = 5; limbs = []; ph = r.uniform(0, 6)
        for i in range(nl): a = ph+i*2*np.pi/nl+r.normal(0, .25); q = Rc*r.uniform(.30, .42); e = np.array([fk[0]+np.cos(a)*q, H*(fork+.21)+r.uniform(-.3, .3), fk[2]+np.sin(a)*q]); limbs.append(e); s.wood(curve(tr[-1]-[0, r.uniform(0, .5), 0], e, r, 6 if not far else 3, .25), np.linspace(r0*.62, r0*.34, 6 if not far else 3), k=7 if not far else 4, lay='bark')
        for i in range(clouds):
            a = ph+i*2.39996; q = Rc*np.sqrt((i+.35)/clouds)*r.uniform(.80, .90); y = H-.75-H*.13*flat*(q/Rc)**2.2+r.uniform(-.35, .25); c = np.array([fk[0]*1.05+np.cos(a)*q, y, fk[2]*1.05+np.sin(a)*q]); b = min(limbs, key=lambda l: np.hypot(*(l-c)[[0, 2]])); s.wood(curve(b, c-[0, .25, 0], r, 5 if not far else 2, .22), np.linspace(r0*.33, r0*.10, 5 if not far else 2), k=5 if not far else 3, lay='bark'); rc = Rc*r.uniform(.23, .33); m = int(46*(rc/1.25)**1.5) if not far else int(9*(rc/1.25)**1.3)+1
            if not far: [s.wood(np.array([c-[0, .25, 0], c+[np.cos(z)*rc*.6, rc*.10, np.sin(z)*rc*.6]]), [r0*.12, r0*.04], k=3, lay='bark', ao=.45) for z in r.uniform(0, 6.28, 4)]
            s.cloud(c, [rc, rc*.42, rc], m, (.92 if not far else 1.75)*rc/1.25*1.05, [0, 1], up=.55, inner=(.15, .72), lo=-.15, ao0=.30)
        s.out(name+('_l' if lod else ''))
def cypress(name, H, R, seed, split=0, gap=.0):
    """flame of upright scaly shoots round a dark core"""
    for lod in (0, 1):
        s = Tree(seed); r = s.r; far = lod == 1; s.wood([(0, 0, 0), (0, .35, 0), (0, .5*H, 0)], [.17, .12, .04], k=6, ao=.4); prof = lambda t: R*np.clip(np.sin(np.pi*(np.clip(t, 0, 1)*.80+.13))**.8, .02, 1)*(1-.38*t); w1, w2 = r.uniform(0, 6, 2)
        def rad(t, a): return prof(t)*(1+.13*np.sin(a*3+t*7+w1)+.10*np.sin(a*5-t*13+w2)-(gap*max(0, np.sin(a+w1)*np.sin(t*17+w2)) if gap else 0))
        tt = np.linspace(0, 1, 11 if not far else 5); an = np.linspace(0, 2*np.pi, 8 if not far else 6); P = np.array([[[np.cos(a)*rad(t, a)*.60, .32+t*(H-1.1), np.sin(a)*rad(t, a)*.60] for a in an] for t in tt]); n0 = s.m.n; s.m.grid(P, np.zeros((*P.shape[:2], 2)), '#1c2616', 'plain', flip=True); s.g.append(np.full((s.m.n-n0, 3), .22)); n = int(1250*(H*R/12)**.8) if not far else int(150*(H*R/12)**.7)
        for i in range(n):
            t = ((i+.5)/n)**.92; a = i*2.39996+r.normal(0, .1); q = rad(t, a)*r.uniform(.50, .80); d = np.array([np.cos(a), 0, np.sin(a)]); sz = (.66 if not far else 1.75)*(1-.28*t)*r.uniform(.8, 1.2); y = .12+t*(H-.75); s.spray(np.array([d[0]*q, y, d[2]*q]), d*r.uniform(.16, .46)*(1-.6*t)+[0, 1, 0]+r.normal(size=3)*.10, sz, 2+int(r.integers(2)), d, np.clip(.40+.75*(q/(prof(t)*.8)-.55)*1.4+.12*t, .28, 1.), asp=.62 if not far else .72, roll=.55, tone=.97)
        s.out(name+('_l' if lod else ''))
def small(name, H, R, seed, cells, n, size, trunks=1, lay='bark2', sq=.85, stem=True, clouds=7, fh=.34, gnarl=.15, col='#ffffff'):
    """orchard tree: short trunk, open goblet of limbs, twigs of real leaves"""
    for lod in (0, 1):
        s = Tree(seed); r = s.r; far = lod == 1; cen = []; k = 7 if not far else 4; ph = r.uniform(0, 6)
        if stem: fk = [np.array([r.normal()*gnarl*R*1.2+(q-(trunks-1)/2)*.22*R, H*fh, r.normal()*gnarl*R*1.2]) for q in range(trunks)]; [s.wood(curve([f[0]*.25, -.05, f[2]*.25], f, r, 6 if not far else 3, gnarl*.7), (np.linspace(.040, .030, 6 if not far else 3)+.018*np.exp(-np.linspace(0, 9, 6 if not far else 3)))*H/trunks**.35, col, k, lay) for f in fk]
        else: fk = [np.zeros(3)]
        for q in range(clouds): a = ph+q*2.39996; e = R*np.sqrt((q+.2)/clouds)*.66; c = np.array([np.cos(a)*e, H-R*sq*.62-(e/R)**2*R*.42+r.uniform(-.14, .14)*R, np.sin(a)*e]); cen.append(c); f = fk[q % len(fk)]; stem and s.wood(curve(f, c, r, 5 if not far else 2, gnarl), np.linspace(.024, .007, 5 if not far else 2)*H/trunks**.25, col, 5 if not far else 3, lay, .6); (stem and not far) and [s.wood(np.array([c, c+[np.cos(z)*R*.3, R*.12*np.sin(z*3), np.sin(z)*R*.3]]), [.007*H, .0025*H], col, 3, lay, .5) for z in r.uniform(0, 6.28, 4)]
        for c in cen: s.cloud(c, [R*.46, R*sq*.44, R*.46], n//clouds if not far else max(3, n//clouds//5), size if not far else size*1.95, cells, up=.18, inner=(.05, .62), lo=-.62, ao0=.32)
        s.out(name+('_l' if lod else ''))
def bush(name, R, h, seed, cells, n, size, m=4, root=True):
    for lod in (0, 1):
        s = Tree(seed); r = s.r; far = lod == 1
        for q in range(m): c = np.array([r.uniform(-.5, .5)*R, h*r.uniform(.12, .34), r.uniform(-.5, .5)*R]) if m > 1 else np.array([0, h*.2, 0]); (root and not far) and [s.wood(np.array([[c[0]*.4, -.05, c[2]*.4], c, c+[np.cos(z)*R*.34, h*.34, np.sin(z)*R*.34]]), [.022*h, .014*h, .004*h], '#ffffff', 3, 'bark2', .4) for z in r.uniform(0, 6.28, 3)]; s.cloud(c, [R*.52, h*.60, R*.52], n//m if not far else max(3, n//m//4), size if not far else size*1.8, cells, up=.35, inner=(.0, .60), lo=-.1, ao0=.30)
        s.out(name+('_l' if lod else ''))
def drape(name, w, h, seed, cells, n, size, out=.55):
    """climber hanging over a wall: origin on the wall top, +z outwards"""
    for lod in (0, 1):
        s = Tree(seed); r = s.r; m = n if not lod else n//4
        for i in range(m): u = r.uniform(-1, 1); t = r.random()**1.2; lim = h*(1-.6*u*u)*(1+.25*np.sin(u*7+seed)); y = .25-t*lim; z = out*np.clip(.25+.75*np.sqrt(max(0, 1-(t*1.05-.15)**2)), 0, 1)*(1-.4*u*u)*r.uniform(.75, 1.05); d = np.array([u*.35, .35-.2*t, 1.]); s.card(np.array([u*w/2, y, z]), d+r.normal(size=3)*.45, size*(1.9 if lod else 1)*r.uniform(.8, 1.2), cells[r.integers(len(cells))], up=r.normal(size=3), nrm=d+r.normal(size=3)*.2, ao=np.clip(.55+.4*(1-t)+.15*r.random(), .4, 1.05))
        s.out(name+('_l' if lod else ''))
pine('pine1', 12.5, 5.4, 3); pine('pine2', 10.2, 4.7, 8, 12, .8, .5, 1.3); pine('pine3', 8.2, 3.7, 19, 9, 1.3, .44); pine('pine4', 13.6, 4.9, 27, 17, .7, .60, .5); pine('pine5', 9.2, 5.3, 41, 13, 1.1, .46, 1.9)
cypress('cyp1', 12.5, 1.10, 5); cypress('cyp2', 9., .85, 6); cypress('cyp3', 10.5, 1.45, 9, gap=.35); cypress('cyp4', 14.2, 1.25, 15, gap=.2); cypress('cyp5', 6.8, .78, 23)
small('lemon', 3.1, 1.5, 2, [4, 4, 5], 300, .78); small('lemon2', 2.6, 1.7, 12, [4, 5, 5], 310, .76, 2, clouds=8); small('lemon3', 3.5, 1.35, 33, [5, 4, 5], 280, .78, 1, clouds=6, fh=.4); small('lemonpot', 1.75, .52, 4, [4, 5], 84, .40, 1, clouds=3, fh=.5, gnarl=.05)
small('olive', 4.6, 2.1, 7, [10], 420, .80, 2, gnarl=.32, clouds=9, fh=.28); small('olive2', 3.7, 2.35, 17, [10], 430, .80, 3, gnarl=.4, clouds=10, fh=.26); small('olive3', 5.2, 2.0, 47, [10], 400, .82, 1, gnarl=.36, clouds=8, fh=.3)
bush('mac1', 1.15, 1.25, 11, [8, 8, 5], 100, .78); bush('mac2', .85, .85, 12, [8, 8], 74, .58); bush('mac3', 1.7, 1.9, 13, [8, 10, 5], 130, 1.05); bush('mac4', 1.3, .85, 16, [8, 10], 90, .66); bush('mac5', 1.5, 1.5, 18, [10, 8], 120, .88, 5); bush('lav', .55, .52, 15, [15], 40, .52, 3, False)
def flowers(name, R, h, seed, cells, n, size):
    for lod in (0, 1):
        s = Tree(seed); r = s.r
        for q in range(4): c = np.array([r.uniform(-.45, .45)*R, h*.36, r.uniform(-.45, .45)*R]); s.blob(c, [R*.62, h*.58, R*.62], n//4 if not lod else max(4, n//16), size if not lod else size*1.8, cells, flat=.6, inner=.4)
        s.out(name+('_l' if lod else ''))
flowers('bougb', 1.4, 1.7, 14, [6, 7, 6], 170, .62); flowers('broom', 1.1, 1.15, 34, [9], 90, .72)
drape('bougd', 3.4, 2.3, 21, [6, 7, 6], 220, .62); drape('bougd2', 2.3, 3.6, 22, [6, 7, 7], 230, .58, .4); drape('capd', 2.2, 1.1, 24, [13, 9], 80, .46, .35)
def ivy(name, w, h, seed, n, size):
    """runners hanging over a wall, laid almost flat against it"""
    for lod in (0, 1):
        s = Tree(seed); r = s.r
        for i in range(n if not lod else n//4):
            u = r.uniform(-1, 1); lim = h*(1-.55*u*u)*(1+.3*np.sin(u*6+seed)); t = r.random()**1.1; s.card(np.array([u*w/2, .22-t*lim*.75, .10+.20*r.random()*(1-t)]), np.array([r.normal()*.25, .12, 1.]), size*(1.9 if lod else 1)*r.uniform(.75, 1.2), 11, up=np.array([r.normal()*.25, 1, .1]), nrm=np.array([r.normal()*.3, .35, 1.]), ao=np.clip(.5+.5*r.random(), .4, 1), pivot=.8, inset=.004)
        s.out(name+('_l' if lod else ''))
ivy('ivyd', 3.2, 2.6, 23, 60, .98)
for lod in (0, 1):
    s = Tree(31); [s.card(np.array([x, .10+s.r.uniform(-.02, .05), .06+s.r.uniform(-.03, .05)]), np.array([s.r.normal()*.4, .35, 1.]), .34 if not lod else .55, 13, up=s.r.normal(size=3), nrm=np.array([s.r.normal()*.3, .6, 1.]), ao=.9) for x in np.linspace(-.48, .48, 11 if not lod else 3)]; n0 = s.m.n; s.m.box((0, -.04, .06), np.eye(3), (.5, .09, .10), '#b8674a', 'stucco'); s.g.append(np.ones((s.m.n-n0, 3))*.8); s.out('flowers'+('_l' if lod else ''))
    s = Tree(32); [s.card(np.array([x, .20+s.r.uniform(-.02, .05), .16+s.r.uniform(-.03, .05)]), np.array([s.r.normal()*.4, .35, 1.]), .32 if not lod else .5, 13, up=s.r.normal(size=3), nrm=np.array([s.r.normal()*.3, .6, 1.]), ao=.9) for x in np.linspace(-.42, .42, 9 if not lod else 3)]; n0 = s.m.n; s.m.box((0, .08, .15), np.eye(3), (.46, .08, .10), '#b8674a', 'stucco'); s.g.append(np.ones((s.m.n-n0, 3))*.8); s.out('flowerbox'+('_l' if lod else ''))
    s = Tree(33); [s.card(np.array([0, -.02, 0.])+s.r.normal(size=3)*[.12, 0, .12], np.array([np.cos(a), .1, np.sin(a)]), .62, 12, pivot=0, nrm=np.array([np.cos(a)*.4, 1, np.sin(a)*.4]), ao=.85, asp=1.2) for a in (np.arange(6 if not lod else 2)*1.05)]; s.out('grass'+('_l' if lod else ''))
    # date palm for the harbour front
    s = Tree(34); r = s.r; H = 7.2; t = np.linspace(0, 1, 14 if not lod else 5); s.wood(np.stack([.5*np.sin(t*1.4), t*H, .1*t], 1), .24*(1-.25*t)+.03*(np.arange(len(t)) % 2)+.10*np.exp(-t*12), '#b8a488', 9 if not lod else 5); c = np.array([.5*np.sin(1.4), H, .1])
    for i in range(46 if not lod else 20): a = i*2.39996; e = 1.25-1.75*(i/(46 if not lod else 20))**1.0; d = np.array([np.cos(a)*np.cos(e), np.sin(e), np.sin(a)*np.cos(e)]); L0 = 3.1*r.uniform(.85, 1.1); nn = np.array([-np.cos(a)*np.sin(e), np.cos(e), -np.sin(a)*np.sin(e)]); x = np.cross(d, nn); s.card(c+d*.12, nn, L0, 14, up=d, nrm=np.array([d[0]*.6, .8, d[2]*.6]), ao=np.clip(.65+.4*np.sin(e), .4, 1), asp=.52 if not lod else .8, bend=1.0+.3*r.random(), pivot=0)
    s.out('palm'+('_l' if lod else ''))
    s = Tree(35); r = s.r # agave: real blades
    for i in range(26 if not lod else 10):
        a = i*2.4; e = 1.35-1.05*i/26*(1 if not lod else 2.5); d = np.array([np.cos(a)*np.cos(e), np.sin(e), np.sin(a)*np.cos(e)]); x = np.array([-np.sin(a), 0, np.cos(a)]); t = np.linspace(0, 1, 6 if not lod else 3); w = .085*np.array([.7, 1, .95, .7, .4, .02])[np.round(np.linspace(0, 5, len(t))).astype(int)]; q = d*(t*.95)[:, None]-np.array([0, .16, 0])*(t**2)[:, None]; P = np.stack([q-x*w[:, None]+[0, .03, 0], q, q+x*w[:, None]+[0, .03, 0]], 1); n0 = s.m.n; s.m.grid(P, np.zeros((*P.shape[:2], 2)), hexc('#7d9a8c')*r.uniform(.85, 1.1), 'plain', flip=True); s.m.grid(P-[0, .008, 0], np.zeros((*P.shape[:2], 2)), '#6d8a7c', 'plain'); s.g.append(np.clip(.4+t[:, None, None]*.6, 0, 1).repeat(3, 1).repeat(3, 2).reshape(-1, 3)); s.g.append(np.clip(.3+t[:, None, None]*.3, 0, 1).repeat(3, 1).repeat(3, 2).reshape(-1, 3))
    s.out('agave'+('_l' if lod else ''))
if __name__ == '__main__':
    out = {}
    for k, (v, t, g) in LIB.items(): out[k+'|v'] = v; out[k+'|t'] = t; out[k+'|g'] = g
    np.savez(L.WORK+'/lib_b.npz', **out); print({k: len(t) for k, (v, t, g) in LIB.items()})
    a = cv2.imread(L.WORK+'/leaf2_a.png', -1).astype('f4'); nn = cv2.imread(L.WORK+'/leaf2_n.png', -1).astype('f4')
    # spread leaf colour into the gaps so mips keep no dark fringe
    al = a[..., 3]/255; w = (al > .3).astype('f4'); im = a[..., :3]*w[..., None]; nm = nn*w[..., None]; acc, an, aw = im.copy(), nm.copy(), w.copy()
    for s in (1, 2, 4, 8, 16, 32): b = cv2.GaussianBlur(w, (0, 0), s); f = cv2.GaussianBlur(im, (0, 0), s)/(b[..., None]+1e-5); g = cv2.GaussianBlur(nm, (0, 0), s)/(b[..., None]+1e-5); k = (aw < .5) & (b > .02); acc[k] = f[k]; an[k] = g[k]; aw[k] = 1
    acc[aw < .5] = (60, 90, 70); an[aw < .5] = (255, 128, 128); O = L.HERE+'/../../../public/assets/maps/amalfa/'; Z = lambda i, k: cv2.resize(i, (k, k), interpolation=cv2.INTER_AREA); cv2.imwrite(O+'leaf_a.webp', np.clip(Z(np.dstack([acc, a[..., 3]]), 3072), 0, 255).astype('u1'), [cv2.IMWRITE_WEBP_QUALITY, 86]); cv2.imwrite(O+'leaf_n.webp', np.clip(Z(an, 1536), 0, 255).astype('u1'), [cv2.IMWRITE_WEBP_QUALITY, 84])
