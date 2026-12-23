"""Plants every tree and tuft, then sweeps the sun over terrain + canopy + roofs -> plants.bin (instances, sun map)."""
import numpy as np, json
from layout import *; from pack import Pack
T_ = np.load(W+'terrain.npz'); H = T_['H']; edge = T_['edge']; rng = np.random.default_rng(77); r = rng
smp = lambda A, p: map_coordinates(A, [p[:, 1]+449.5, p[:, 0]+449.5], order=1, mode='nearest')
from geometry_far import far_h
nzA = noise((900, 900), 1., 95, 31, 3); nzB = noise((900, 900), 1., 60, 32, 3); nzC = noise((900, 900), 1., 26, 33, 3); nzA, nzB, nzC = (a/a.std() for a in (nzA, nzB, nzC))
gy, gx = np.gradient(gaussian_filter(H, 2)); slope = np.hypot(gx, gy)
SPEC = ['mapleA', 'mapleB', 'mapleC', 'mapleL', 'beech', 'birch', 'sugiA', 'sugiB', 'sugiC', 'pine', 'bush', 'bushG', 'mapleD', 'mapleE', 'beechB', 'birchB', 'sugiD', 'sugiE', 'bamboo', 'mapleF', 'mapleG', 'mapleH', 'mapleI', 'beechC', 'beechD', 'beechE', 'birchC', 'sugiF', 'sugiG', 'sugiH', 'bushB', 'bambooB', 'bambooC', 'bambooD', 'pineB', 'pineC', 'mapleJ', 'mapleK', 'mapleM', 'sugiI', 'sugiJ', 'sugiK']; rad = dict(mapleA=4.2, mapleB=4.2, mapleC=3.6, mapleL=4., beech=3.6, birch=2., sugiA=2.6, sugiB=2.3, sugiC=2.2, pine=3.2, bush=1.1, bushG=1.1, mapleD=4., mapleE=4.2, beechB=3.6, birchB=2.1, sugiD=2.5, sugiE=2.5, bamboo=2.6); hgt = dict(mapleA=8.8, mapleB=6, mapleC=11.8, mapleL=8.4, beech=13.4, birch=12.2, sugiA=25, sugiB=20, sugiC=13, pine=10.6, bush=1.4, bushG=1.2, mapleD=8., mapleE=10.4, beechB=11.4, birchB=10.2, sugiD=28, sugiE=17, bamboo=13.5); bot = dict(mapleA=3., mapleB=2.2, mapleC=4., mapleL=4., beech=3.8, birch=4., sugiA=8., sugiB=5., sugiC=.8, pine=4.4, bush=0, bushG=0, mapleD=2.4, mapleE=3.4, beechB=3.6, birchB=3.4, sugiD=12., sugiE=2.6, bamboo=4.5)
for n_, a_, b_, c_ in (('mapleF', 4., 6., 1.8), ('mapleG', 3.5, 10.4, 2.6), ('mapleH', 4.8, 8, 3.8), ('mapleI', 4.2, 13, 3.4), ('beechC', 4., 15, 4.4), ('beechD', 3.9, 10, 2.8), ('beechE', 3.2, 13, 3.), ('birchC', 2., 13.6, 4.4), ('sugiF', 2.9, 23, 4.6), ('sugiG', 2.3, 30, 15.), ('sugiH', 2., 15, 4.5), ('bushB', 1., 2, 0), ('bambooB', 2.6, 13.5, 4.5), ('bambooC', 2.6, 13.5, 4.5), ('bambooD', 2.6, 13.5, 4.5), ('pineB', 2.8, 8.4, 3.6), ('pineC', 2.6, 13, 6.), ('mapleJ', 4., 11, 2.6), ('mapleK', 4.4, 7, 2.6), ('mapleM', 3.6, 9.4, 3.), ('sugiI', 2.9, 26, 10.), ('sugiJ', 2.2, 19, 8.), ('sugiK', 2.5, 22, 2.6)): rad[n_], hgt[n_], bot[n_] = a_, b_, c_
# each stretch of the pass has its own woods: (from, to, species pool, hue mean, share taken over)
ZONES = [(455, 800, ['beech', 'birch', 'beech', 'mapleB'], .55, .88), (800, 1430, ['mapleL', 'mapleA', 'mapleB', 'mapleC'], .16, .9), (1430, 1790, ['mapleC', 'pine', 'mapleA', 'beech', 'mapleL'], .80, .85), (1790, 2070, ['birch', 'birch', 'birch', 'mapleB'], .6, .92), (2070, 2430, ['pine', 'mapleB', 'pine', 'mapleL'], .5, .85), (2430, 3090, ['sugiA', 'sugiA', 'sugiB', 'sugiA', 'sugiB', 'sugiA', 'mapleL'], .15, .93), (3090, 3420, ['bamboo', 'bamboo', 'bamboo', 'bamboo', 'bamboo', 'mapleA'], .25, .95), (3420, 3541, ['mapleL', 'mapleC', 'mapleA'], .6, .8)]
def zone(p, kind, reach=46.):
    d, st, _ = R.near(p); st = (st+30*np.sin(p[:, 0]*.09+p[:, 1]*.07)) % R.n; kind = np.array(kind).astype('<U8'); hue = np.full(len(p), np.nan)
    for a, b, pool, h, share in ZONES: m = (st >= a) & (st < b) & (d < reach) & (r.random(len(p)) < share*np.where(d < reach*.7, 1, .5)); kind[m] = np.array(pool)[r.integers(0, len(pool), m.sum())]; hue[m] = np.clip(h+r.normal(0, .16, m.sum()), 0, 1)
    return kind, hue
inst = {s: [] for s in SPEC}; done = []
def blocked(p, m=1.2):
    """no planting: bench, town, river, special plots"""
    e = smp(edge, p); d, st, off = R.near(p); tw = R.at(TOWN, st); rd, ry, rw = river(p); b = (e < m) | (rd < rw+1.8); b |= (tw > .3) & (np.abs(p[:, 0]) < 214) & (off > -23) & (off < 45)
    for q in json.load(open(W+'clear.json')) if os.path.exists(W+'clear.json') else []: b |= rect_d(p, dict(c=np.array(q[:2]), u=np.array(q[2:4]), v=np.array([-q[3], q[2]]), h=np.array(q[4:6]))) < 0
    return b
def put(s, p, sc, yaw=None, hue=None, sink=.12):
    if len(p) == 0: return
    y = np.where(np.abs(p).max(1) < 449, smp(H, p), 0); y -= sink+np.where(np.abs(p).max(1) < 449, np.minimum(smp(slope, p), 1.2)*.16, 0); inst[s].append(np.stack([p[:, 0], y, p[:, 1], sc, r.uniform(0, 2*np.pi, len(p)) if yaw is None else yaw, np.clip(.5+.22*smp(nzB, p)+r.normal(0, .17, len(p)), 0, 1) if hue is None else hue], 1))
# ---- the avenue: one row of show trees along the bench, open where the view is worth it
bd = np.load(W+'bounds.npz'); ave = []
for k in range(int(bd['n'])):
    p, n_, st, off, he, y6, y0, lot = (bd[f'{a}{k}'] for a in ('p', 'n', 'st', 'off', 'he', 'y6', 'y0', 'lot')); s = 0.; i = 0
    while i < len(p):
        q = p[i]; drop = y0[i]-y6[i]; east = n_[i]@np.array([SUN[0], SUN[2]]); view = (drop > 2.5) & (east > .0) & (st[i] < 1950); vi = r.random() < (.62 if view else .10); west = st[i] > 2400; o = r.uniform(1.5, 3.4)
        if not vi and lot[i] != 0 and lot[i] != 1: ave.append((*(q+n_[i]*o), np.arctan2(n_[i, 1], -n_[i, 0]), drop, float(west), st[i]))
        i += int(r.uniform(3.2, 6.8)*(1.3 if west else 1))
ave = np.array(ave); pa = ave[:, :2]; ok = ~blocked(pa, 1.0); d_, _, o_ = R.near(pa); ok &= d_ > 7.4; ave = ave[ok]; keep = []; t = []
for i, a in enumerate(ave):
    if all((a[0]-b[0])**2+(a[1]-b[1])**2 > 3.6**2 for b in t[-400:]): keep.append(i); t.append(a)
ave = ave[keep]; pa = ave[:, :2]; q = r.random(len(ave)); c = smp(nzB, pa); kind = np.where(q < .40, 'mapleL', np.where(q < .60, 'mapleA', np.where(q < .76, 'mapleB', np.where(q < .88, 'mapleC', 'beech')))); wst = ave[:, 4] > .5; kind = np.where(wst & (r.random(len(ave)) < .38), np.where(q < .5, 'sugiA', 'sugiB'), kind); kind = np.where((ave[:, 5] > 1780) & (ave[:, 5] < 2330) & (r.random(len(ave)) < .55), 'birch', kind); kind = np.where((ave[:, 3] > 3.5) & (r.random(len(ave)) < .16), 'pine', kind)
kind, HU = zone(pa, kind); HU = np.where(np.isnan(HU), np.clip(.5+.25*smp(nzB, pa), 0, 1), HU)
for s in np.unique(kind): m = kind == s; put(s, pa[m], r.uniform(.78, 1.18, m.sum()), ave[m, 2]+r.normal(0, .5, m.sum()) if s in ('mapleL', 'pine') else None, HU[m])
done = [pa]; print('avenue', len(pa))
# ---- the forest
sp = 4.7; a = np.arange(-450+sp/2, 450, sp); p = np.stack(np.meshgrid(a, a), -1).reshape(-1, 2); p = p+r.uniform(-.42, .42, p.shape)*sp; p = p[(np.abs(p).max(1) < 449)]; p = p[~blocked(p, 3.2)]; p = p[cKDTree(pa).query(p)[0] > 3.4]; e = smp(edge, p); A_, B_, C_ = smp(nzA, p), smp(nzB, p), smp(nzC, p); d, st, off = R.near(p); x, z = p.T; y = smp(H, p); u = r.random(len(p))
cedar = 1/(1+np.exp(-(A_*2.4+np.where(x < -120, 2.2, -1.5)-1.2*(y > 78)))); summit = ss(74, 86, y)*ss(-60, 40, x)*ss(70, 20, e); keep = u < np.where(cedar > .5, .80, .60)*(1-.72*summit)*np.where(slope[np.clip((z+450).astype(int), 0, 899), np.clip((x+450).astype(int), 0, 899)] > 1.5, .3, 1)
w_ = R.near(p)[1]; sunward = ((R.C[w_.astype(int) % R.n]-p)*-np.array([SUN[0], SUN[2]])).sum(1); clear_ = (np.sin(w_*.045+np.sin(w_*.013)*2) > .1) & (sunward > 2) & (sunward < 62) & (w_ < 2350); keep &= ~(clear_ & (r.random(len(p)) < .72))
p, cedar, summit, B_, C_, e, y = (v[keep] for v in (p, cedar, summit, B_, C_, e, y)); u, v = r.random(len(p)), r.random(len(p)); K = np.full(len(p), 'mapleC', dtype='<U8'); isC = u < cedar; K[isC] = np.where(v[isC] < .45, 'sugiA', np.where(v[isC] < .82, 'sugiB', 'sugiC')); nb = ~isC; gold = B_+.6*C_ > .55
K[nb & gold] = np.where(v[nb & gold] < .7, 'beech', 'birch'); K[nb & ~gold] = np.where(v[nb & ~gold] < .34, 'mapleC', np.where(v[nb & ~gold] < .66, 'mapleA', np.where(v[nb & ~gold] < .86, 'mapleB', 'beech'))); K[(summit > .4) & nb] = np.where(v[(summit > .4) & nb] < .6, 'birch', 'mapleB'); K[nb & (r.random(len(p)) < .045)] = 'pine'
K, HU = zone(p, K); HU = np.where(np.isnan(HU), np.clip(.5+.22*smp(nzB, p)+r.normal(0, .17, len(p)), 0, 1), HU)
for s in np.unique(K): m = K == s; put(s, p[m], np.clip(r.normal(1., .15, m.sum()), .68, 1.35), None, HU[m])
done.append(p); print('forest', len(p))
# ---- bushes: town edges, wall tops, clearings
q = r.uniform(-449, 449, (90000, 2)); e = smp(edge, q); q = q[(e > 1.1) & (e < 16)]; q = q[~blocked(q, 1.0)]; q = q[r.random(len(q)) < .30]; g = smp(nzC, q) > .3
put('bush', q[~g], r.uniform(.6, 1.3, (~g).sum()), sink=.05); put('bushG', q[g], r.uniform(.6, 1.3, g.sum()), sink=.05)
extra = json.load(open(W+'trees_extra.json')) if os.path.exists(W+'trees_extra.json') else []
for s, xx, zz, sc, yw, hu in extra: put(s, np.array([[xx, zz]]), np.array([sc]), np.array([yw]), np.array([hu]))
MP = ['mapleA', 'mapleB', 'mapleC', 'mapleD', 'mapleE', 'mapleF', 'mapleG', 'mapleH', 'mapleI', 'mapleJ', 'mapleK', 'mapleM']; SG = ['sugiA', 'sugiB', 'sugiD', 'sugiE', 'sugiF', 'sugiG', 'sugiH', 'sugiI', 'sugiJ', 'sugiK']; BE = ['beech', 'beechB', 'beechC', 'beechD', 'beechE']; ALT = dict(mapleA=MP, mapleB=MP, mapleC=MP, mapleL=['mapleL', 'mapleL', 'mapleL', *MP], beech=BE, birch=['birch', 'birchB', 'birchC', 'beechD'], sugiA=SG, sugiB=SG, sugiC=['sugiC', 'sugiH', 'sugiE', 'sugiJ', 'sugiK'], bush=['bush', 'bushB'], bamboo=['bamboo', 'bambooB', 'bambooC', 'bambooD'], pine=['pine', 'pineB', 'pineC']); moved = {s: [] for s in SPEC}
for s, v in inst.items():
    v = np.concatenate(v) if v else np.zeros((0, 6)); al = ALT.get(s, [s]); k = r.integers(0, len(al), len(v)); [moved[a_].append(v[k == j]) for j, a_ in enumerate(al)]
inst = moved
core = {s: np.concatenate(v) if v else np.zeros((0, 6)) for s, v in inst.items()}; pk = Pack()
# ---- distant woods (always impostors)
FR = []
for sp, lo, hi in ((6.2, 450, 640), (9.5, 640, 1000), (15., 1000, 1560)):
    a = np.arange(-hi, hi, sp); p = np.stack(np.meshgrid(a, a), -1).reshape(-1, 2); p = p+r.uniform(-.45, .45, p.shape)*sp; m = np.abs(p).max(1); p = p[(m > lo) & (m < hi)]; y = far_h(p); rd, ry, rw = river(p); k = (y > -46) & (rd > rw+3) & (r.random(len(p)) < .86); p, y = p[k], y[k]; n = np.sin(p[:, 0]*.013+1.)+np.sin(p[:, 1]*.017+p[:, 0]*.006)+r.normal(0, .8, len(p))+(p[:, 0] < -450)*.35; u = r.random(len(p))
    kd = np.where(n > .55, np.where(u < .6, 6, 7), np.where(u < .34, 2, np.where(u < .56, 0, np.where(u < .70, 4, np.where(u < .76, 5, 1))))); v_ = r.random(len(p)); kd = np.where((kd == 6) & (v_ < .5), 16, np.where((kd == 7) & (v_ < .5), 17, np.where((kd == 0) & (v_ < .5), 12, np.where((kd == 2) & (v_ < .5), 13, np.where((kd == 4) & (v_ < .5), 14, np.where((kd == 5) & (v_ < .5), 15, kd)))))); v2 = r.random(len(p)); [kd.__setitem__((kd == a_) & (v2 < .4), b_) for a_, b_ in ((0, 19), (12, 21), (2, 20), (13, 22), (4, 23), (14, 25), (5, 26), (6, 27), (16, 28), (7, 29))]; FR.append(np.stack([p[:, 0], y-.4, p[:, 1], r.uniform(.8, 1.25, len(p))*(1+.35*(sp > 14)+.15*(sp > 8)), kd, np.clip(.5+.25*np.sin(p[:, 0]*.021+p[:, 1]*.014)+r.normal(0, .18, len(p)), 0, 1)], 1))
far = np.concatenate(FR); print('far', len(far))
# ---- ground cover beside the road
QZ = np.array([64, 64, 64, 128, 64, 64.])
def quant(a): return (np.round(np.asarray(a)*QZ)/QZ).astype(np.float32)
def cover(s, n, lo, hi, prob, sc, sink=.03, hue=None):
    q = r.uniform(-449, 449, (n, 2)); e = smp(edge, q); m = (e > lo) & (e < hi); q = q[m]; q = q[(r.random(len(q)) < prob(q, e[m])) & ~blocked(q, lo)]; y = smp(H, q); st_ = np.max([np.abs(smp(H, q+np.array(d_)*.9)-y) for d_ in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))], 0); q, y = q[st_ < .55], y[st_ < .55]-sink; pk.add(s+'.i', i=quant(np.stack([q[:, 0], y, q[:, 1], r.uniform(*sc, len(q)), r.uniform(0, 6.283, len(q)), np.clip(.5+.2*smp(nzB, q)+r.normal(0, .2, len(q)), 0, 1) if hue is None else hue(q)], 1))); print(s, len(q))
su = lambda q: ss(66, 80, smp(H, q))*(q[:, 0] > -80)
gr_ = lambda q, e: np.clip(.18+.34*smp(nzC, q), .02, .8)*np.exp(-e/6)*1.3*(1-.5*su(q)); fe_ = lambda q, e: np.clip(.16+.30*smp(nzA, q)+.16*(q[:, 0] < -120), 0, .7)*np.exp(-e/7)
cover('grass', 900000, .35, 13, gr_, (.5, 1.3)); cover('grassB', 1400000, .15, 7, lambda q, e: np.clip(.45+.4*smp(nzC, q), .06, 1)*np.exp(-e/4.6), (.5, 1.25)); cover('fern', 520000, .7, 12, fe_, (.6, 1.35)); cover('fernB', 700000, .4, 12, fe_, (.55, 1.4)); cover('susukiB', 300000, .8, 16, lambda q, e: np.clip(.05+.26*smp(nzC, q), 0, .5)*(.05+1.6*su(q))*np.exp(-e/10), (.6, 1.3))
allt = [(s, v) for s, v in core.items() if hgt[s] > 3 and s[:4] != 'sugi' and s[:4] != 'bamb' and s[:4] != 'pine']; TT = cKDTree(np.concatenate([v[:, [0, 2]] for s, v in allt])); TG = np.concatenate([np.full(len(v), .92 if s[:3] in ('bee', 'bir') else .0) + (0 if s[:3] in ('bee', 'bir') else .6*v[:, 5]**2) for s, v in allt])
def gold(q): d, i = TT.query(q); return np.clip(TG[i]+r.normal(0, .12, len(q)), 0, 1)
for k_, (n_, w_) in enumerate(((900000, 1.), (900000, .8), (500000, .7))): cover(f'pile{k_}', n_, .02, 14, lambda q, e: w_*np.clip(.55+.45*smp(nzC, -q), .05, 1)*np.exp(-e/3.8), (.6, 1.7), .015, gold)
for k_ in range(4): cover(f'stone{k_}', 260000, .1, 12, lambda q, e: np.clip(.10+.25*smp(nzB, -q), .01, .5)*np.exp(-e/4), (.05, .15) if k_ < 2 else (.12, .42), .02)
for k_ in range(3): cover(f'twig{k_}', 300000, .1, 10, lambda q, e: .30*np.exp(-e/5), (.5, 1.5), .0)
cover('sasa', 520000, .8, 14, lambda q, e: np.clip(.6*smp(nzB, q)-.25, 0, .8)*np.exp(-e/9), (.7, 1.4)); cover('susuki', 420000, .8, 20, lambda q, e: np.clip(.08+.28*smp(nzC, q), 0, .5)*(.02+1.9*su(q))*np.exp(-e/12), (.65, 1.25))
for s, v in core.items(): pk.add(s+'.i', i=quant(v)); print(s, len(v), end='  ')
NH = T_['near']; st = np.repeat(np.arange(0, R.n, 1), 5) + r.uniform(0, 1, R.n*5); den = np.clip(.40+.35*np.sin(st*.031)*np.sin(st*.0113+1)+.25*(1-R.at(TOWN, st)), .04, .85); st = st[r.random(len(st)) < den]; sg = np.where(r.random(len(st)) < .5, -1, 1); hw = R.at(R.w, st)/2; o_ = sg*(hw+.4-np.abs(r.normal(0, 1., len(st)))**1.3*.95); mid = r.random(len(st)) < .10; o_[mid] = r.uniform(-1, 1, mid.sum())*hw[mid]*.7; i_ = st.astype(int) % R.n; c = R.C[i_]+R.T[i_]*(st-np.floor(st))[:, None]+R.R[i_]*o_[:, None]
for L_ in LOTS.values(): m = 700 if L_['h'][0] > 30 else 160; a = r.uniform(-1, 1, (m, 2)); a[:, 1] = np.sign(a[:, 1])*np.abs(a[:, 1])**.35; c = np.vstack([c, L_['c']+a[:, :1]*L_['h'][0]*L_['u']+a[:, 1:]*L_['h'][1]*L_['v']])
n = len(c); sz = r.uniform(.42, .95, n)*np.where(r.random(n) < .2, 1.4, 1); ya = r.uniform(0, 2*np.pi, n); cell = np.array([12, 13, 15])[r.integers(0, 3, n)]; q_ = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)]); cs, sn = np.cos(ya), np.sin(ya); PX = c[:, None]+np.stack([q_[None, :, 0]*cs[:, None]-q_[None, :, 1]*sn[:, None], q_[None, :, 0]*sn[:, None]+q_[None, :, 1]*cs[:, None]], -1)*sz[:, None, None]; yy = map_coordinates(NH, [PX[..., 1]+449.5, PX[..., 0]+449.5], order=1, mode='nearest')+.016+np.linspace(0, .012, n)[:, None]; uv = np.stack([(cell % 4)[:, None]+(q_[None, :, 0]*.496+.5), (cell//4)[:, None]+(q_[None, :, 1]*.496+.5)], -1)/4.
i4 = np.arange(n)[:, None]*4; pk.add('scat', p=np.stack([PX[..., 0], yy, PX[..., 1]], -1).reshape(-1, 3).astype(np.float32), uv=uv.reshape(-1, 2).astype(np.float32), c=np.repeat((np.stack([r.uniform(0, 1, n), smp(nzB, c)*.2+.5, r.uniform(.5, 1, n), 0*sz], 1)*255).clip(0, 255), 4, 0).astype(np.uint8), i=np.hstack([i4, i4+2, i4+1, i4, i4+3, i4+2]).astype(np.uint32).ravel()); print('leaf decals', n)
pk.add('far.i', i=(np.round(far*[8, 8, 8, 64, 1, 32])/[8, 8, 8, 64, 1, 32]).astype(np.float32))
# ---- sun map: height above which a point is lit; canopy cover
SW = 1200; g = np.arange(SW)-SW/2+.5; PG = np.stack(np.meshgrid(g, g), -1); inn = np.abs(PG).max(-1) < 449.5; Tg = np.zeros((SW, SW)); Tg[inn] = smp(H, PG[inn]); Tg[~inn] = far_h(PG[~inn]); occ = Tg.copy(); cov = np.zeros((SW, SW))
allp = [(s, a) for s, a in core.items() if hgt[s] > 3]+[(SPEC[k], far[(far[:, 4] == k) & (np.abs(far[:, [0, 2]]).max(1) < 590)]) for k in range(len(SPEC)) if (far[:, 4] == k).any()]; gap = nz_ = noise((SW, SW), 1., 5, 51, 2); gap = gap/gap.std()
for s, a in allp:
    con = s.startswith('sugi')
    for x, y, z, sc, *_ in a:
        R_ = rad[s]*sc; i0, i1 = int(x+SW/2-R_), int(x+SW/2+R_)+1; j0, j1 = int(z+SW/2-R_), int(z+SW/2+R_)+1
        if i0 < 0 or j0 < 0 or i1 >= SW or j1 >= SW: continue
        dd = np.hypot(g[i0:i1][None]-x, g[j0:j1][:, None]-z)/R_; m = dd < 1; top = y+sc*(bot[s]+(hgt[s]-bot[s])*(1-dd if con else np.sqrt(np.clip(1-dd**2, 0, 1)))); q = occ[j0:j1, i0:i1]; mm = m & (gap[j0:j1, i0:i1] < .75); q[mm] = np.maximum(q, top)[mm]; c = cov[j0:j1, i0:i1]; c += m*(1-dd**2)*(.9 if con else .7)
for b in json.load(open(W+'roofs.json')) if os.path.exists(W+'roofs.json') else []: m = rect_d(PG, dict(c=np.array(b[:2]), u=np.array(b[2:4]), v=np.array([-b[3], b[2]]), h=np.array(b[4:6]))) < 0; occ[m] = np.maximum(occ[m], b[6])
def sweep_sun(O):
    """march rows perpendicular to the sun: S = max(own occluder upwind, S_prev - step*tan)"""
    az = np.array([SUN[0], SUN[2]]); az /= np.linalg.norm(az); tan = SUN[1]/np.hypot(SUN[0], SUN[2]); n = int(SW*1.45); s = np.arange(n)-n/2+.5; U_, V_ = np.meshgrid(s, s, indexing='ij'); X = -az[0]*U_-az[1]*V_; Z = -az[1]*U_+az[0]*V_; o = map_coordinates(O, [Z+SW/2-.5, X+SW/2-.5], order=1, mode='constant', cval=-400.); S = np.full_like(o, -400.); cur = np.full(n, -400.)
    for i in range(n): S[i] = cur; cur = np.maximum(cur, o[i])-tan
    u = -(PG[..., 0]*az[0]+PG[..., 1]*az[1]); v = -PG[..., 0]*az[1]+PG[..., 1]*az[0]; return map_coordinates(S, [u+n/2-.5, v+n/2-.5], order=1, mode='nearest')
S = sweep_sun(occ); S = gaussian_filter(S, .7); ST = gaussian_filter(sweep_sun(Tg), 1.); ga = np.zeros((SW, SW)); gb = np.zeros((SW, SW))
for s, a in allp:
    i = np.clip((a[:, 0]+SW/2).astype(int), 0, SW-1); j = np.clip((a[:, 2]+SW/2).astype(int), 0, SW-1); w = 0. if s.startswith('sugi') or s[:4] == 'pine' else 1.; np.add.at(gb, (j, i), w+.15); np.add.at(ga, (j, i), w*np.where(s[:5] in ('beech', 'birch'), .95, .05+.55*a[:, 5]))
ga = gaussian_filter(ga, 4)/(gaussian_filter(gb, 4)+1e-6); cov = np.clip(gaussian_filter(cov, 1.4), 0, 1.5)/1.5; sm = np.stack([np.round(S*4)/4, np.round(cov*48)/48, np.round(ST*4)/4, np.round(ga*20)/20], -1).astype(np.float16); pk.add('sun', d=sm.reshape(-1, 4), n=SW); np.savez(W+'sun.npz', S=S.astype(np.float32), cov=cov.astype(np.float32), T=Tg.astype(np.float32)); pk.save(OUT+'plants.bin')
from PIL import Image
lit = ss(-1.5, 1.5, Tg+.5-S); Image.fromarray((np.dstack([lit*255, lit*200+cov*50, cov*255])).astype(np.uint8)).save(W+'sun_prev.png'); print('lit ground', lit[inn].mean())
