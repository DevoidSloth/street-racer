"""Places the onsen town, canal, bridges, shrine, summit and road furniture -> town.bin + work/{obstacles,roofs,clear,trees_extra,lights,items}.json"""
import numpy as np, json
from layout import *; from mesh import *; from pack import Pack
from kit import M, TIMB, railing
rng = np.random.default_rng(42); K_ = dict(np.load(W+'kit.npz')); AO = np.load(W+'kit_ao.npz'); INFO = json.load(open(W+'kit.json')); H = np.load(W+'terrain.npz')['H']; near_h = np.load(W+'terrain.npz')['near']
hs = lambda x, z: float(map_coordinates(H, [[z+449.5], [x+449.5]], order=1, mode='nearest')[0])
S = B(); obst = []; roofs = []; clear = []; trees = []; lights = []; items = []; steam = []; U3 = np.array([0, 1, 0.])
def place(name, p, fwd, sc=1., tint=None, sink=0., log=None, tilt=0.):
    P, N, U, C, Mm, I = (K_[f'{name}/{k}'] for k in 'PNUCMI'); A = basis(fwd)
    if tilt: c, s = np.cos(tilt), np.sin(tilt); A = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])@A
    C = C.copy(); C[:, 3] = AO[name].astype(int)*C[:, 3]//255
    if tint is not None: C[:, :3] = np.clip(C[:, :3]*np.asarray(tint), 0, 255)
    sc = np.broadcast_to(sc, 3); S.p.append(((P*sc)@A+np.array([p[0], p[1]-sink, p[2]])).astype(np.float32)); S.n.append(nrm((N/sc)@A).astype(np.float32)); S.u.append(U); S.c.append(C); S.m.append(Mm); S.i.append(I.astype(np.int64)+S.k); S.k += len(P)
    t = ''.join(q for q in name if not q.isdigit()) or name; h = float(P[:, 1].max()*sc[1]); items.append(dict(type=log or t, variant=name, x=float(p[0]), y=float(p[1]), z=float(p[2]), r=float(np.abs(P[:, [0, 2]]).max()*max(sc)), h=h, scale=round(float(sc[1]), 2), tint=[round(float(q), 2) for q in tint] if tint is not None else None, yaw=float(np.arctan2(fwd[1], fwd[0]))))
    return A
def loc(p, A, q): return np.asarray(p, float)+np.asarray(q, float)@A
def lamp(x, y, z, I=1.6, r=9, c='#ffb468'): lights.append(dict(x=round(float(x), 2), y=round(float(max(1.4, y)), 2), z=round(float(z), 2), color=c, intensity=round(float(I), 2), range=r, kind='lamp'))
def bench_h(x, z): return float(map_coordinates(near_h, [[z+449.5], [x+449.5]], order=1, mode='nearest')[0])
i0, i1 = near(-206, 282), near(206, 258)
# ---- houses
boxes = []
def sat(c, u, h):
    v = np.array([-u[1], u[0]])
    for c2, u2, h2 in boxes:
        v2 = np.array([-u2[1], u2[0]]); d = c2-c; ok = False
        for a in (u, v, u2, v2):
            if abs(d@a) > h[0]*abs(u@a)+h[1]*abs(v@a)+h2[0]*abs(u2@a)+h2[1]*abs(v2@a): ok = True; break
        if not ok: return True
    return False
placed = []
def house(k, c, y, f, gap=.35):
    n = f'inn{k}'; q = INFO[n]; f = np.asarray(f, float)/np.hypot(*f); r = np.array([f[1], -f[0]]); cc = np.asarray(c)-f*(q['d']/2-.6); hh = np.array([q['w']/2+.55+gap, q['d']/2+1.2])
    if sat(cc, r, hh): return False
    boxes.append((cc, r, hh)); placed.append((k, c, y, f, cc, r, q)); A = place(n, (c[0], y, c[1]), f, log='inn'); items[-1].update(sig=q['sig'], front=q['front'], r=q['w']/2, fw=f.tolist()); roofs.append([*cc.tolist(), *r.tolist(), q['w']/2+.6, q['d']/2+.6, y+q['h']-1.2]); clear.append([*cc.tolist(), *r.tolist(), q['w']/2+1.6, q['d']/2+2.2])
    for l in q.get('lamps', []): w = loc((c[0], y, c[1]), A, l); lamp(w[0], 2.3, w[2], 1.5, 7.5, '#ffac5c')
    w = loc((c[0], y, c[1]), A, (0, 0, 2.2)); lamp(w[0], 2.6, w[2], 1.1, 10, '#ffbe7c')
    if 'steam' in q: w = loc((c[0], y, c[1]), A, q['steam']); steam.append([*w.tolist(), 1.])
    return True
NH = len(INFO); order = list(range(NH)); used = 0; P_ = LOTS['plaza']; hero_x = -62.
def row(side, base, s0, s1, ks, jit):
    global used
    s = s0; put = 0
    while s < s1 and ks:
        k = ks[0]; w = INFO[f'inn{k}']['w']; st = (s+w/2+1.) % R.n; i = int(st); off = base+rng.uniform(0, jit); c = R.C[i]+R.R[i]*side*off; ok = True
        if side < 0 and rect_d(c[None], P_)[0] < 9: ok = False
        if side > 0 and abs(c[0]-hero_x) < w/2+9 and k != 2: ok = False
        for bx in BR: ok &= not (side > 0 and abs(c[0]-bx) < w/2+1.5 and bx != hero_x)
        if ok and house(k, c, R.h[i]+.13, -R.R[i]*side+R.T[i]*rng.normal(0, .025)): ks.pop(0); put += 1; s += w+rng.choice([.9, 1.3, 1.8, 3.4], p=[.45, .25, .18, .12])
        else: s += .8
    return put
BR = [-168., hero_x, 92.]; j = near(hero_x, 270); house(2, R.C[j]+R.R[j]*32.6, R.h[j]+.13, -R.R[j]); ks = [k for k in order if k != 2]; a_, b_ = (i0-6, i1+4)
north = [k for k in ks if k % 2 == 1]; south = [k for k in ks if k % 2 == 0]; print('north', row(-1, 10.6, a_, b_, north, 1.5)); print('south', row(1, 31.4, a_+4, b_-6, south, 1.8), 'left', len(north), len(south))
# round the plaza
L_ = P_; o = -R.R[int(L_['st'])]; pc = L_['c']+o*13.5; yb = L_['y']+.12; rest = north+south
for du in np.arange(-24, 25, 1.):
    if not rest: break
    if house(rest[0], pc+L_['u']*du+o*(14.4+rng.uniform(0, 1)), yb, -o): rest.pop(0)
# second tier on the slope behind: rooftops climbing the hill
tier = 0
for du in np.arange(i0+10, i1-10, 4.):
    if not rest: break
    i = int(du) % R.n
    for sd, of in ((-1, 27.), (1, 48.)):
        if not rest: break
        c = R.C[i]+R.R[i]*sd*(of+rng.uniform(-1, 3)); 
        if rect_d(c[None], P_)[0] < 24 or R.n == 0: continue
        q = INFO[f'inn{rest[0]}']; back = c+R.R[i]*sd*q['d']; y = max(hs(*c), .55*hs(*c)+.45*hs(*back)); 
        if rng.random() < .55 and house(rest[0], c, y+.1, -R.R[i]*sd, .8): rest.pop(0); tier += 1
print('tier', tier, 'left over', len(rest), 'houses', len(boxes))
nf = 0
for k_, c_, y_, f__, cc_, r_, q_ in placed:
    own = [b for b in boxes if b[0] is not cc_ and np.abs(b[0]-cc_).max() > 1e-9]; keep_ = boxes; A_ = None
    for sx in (1, -1):
        n_ = f'side{k_}'+'pm'[sx < 0]
        if n_+'/P' not in K_: continue
        t_ = r_*sx; ce = cc_+t_*(q_['w']/2+.85); boxes = own; bad = sat(ce, r_, np.array([.75, q_['d']/2-.6])); boxes = keep_
        if not bad: place(n_, (c_[0], y_, c_[1]), f__); nf += 1
print('dressed end walls', nf)
# ---- plaza: hot-spring field
q = pc+o*6.4; A = place('yubatake', (q[0], yb, q[1]), -o); steam += [[*loc((q[0], yb, q[1]), A, (x, .6, z)).tolist(), 1.9] for x in np.linspace(-6.5, 6.5, 6) for z in (-2, 1.6)]; obst.append([*q.tolist(), *L_['u'].tolist(), 9.4, 4.8]); clear.append([*q.tolist(), *L_['u'].tolist(), 11, 7]); q = pc+o*3.+L_['u']*15.4; 
place('ashiyu', (q[0], yb, q[1]), -o-L_['u']*.5); steam.append([q[0], yb+.6, q[1], .7]); obst.append([*q.tolist(), 1, 0, 4.4, 2.8]); lamp(q[0], 2.4, q[1], 2.6, 10)
for k, (a, b) in enumerate(((-17, 1.6), (-19, -8.), (18.6, -9), (-9.6, 1.0), (10.2, 1.0))): q = pc+L_['u']*a+o*b; place(f'lamp{k%3}', (q[0], yb-.05, q[1]), -o, rng.uniform(.95, 1.08)); lamp(q[0], 3., q[1], 2.6, 12); obst.append([*q.tolist(), .35])
for k, (a, b) in enumerate(((-15, 2.6), (-12.2, 2.2), (12.6, 7.2))): q = pc+L_['u']*a+o*b; place(f'bench{k}', (q[0], yb, q[1]), -o+L_['u']*rng.normal(0, .2))
for a, b, s_ in ((-19.5, 4.5, 'mapleB'), (19.8, 8., 'mapleA')): q = pc+L_['u']*a+o*b; trees.append([s_, *q.tolist(), .95, rng.uniform(0, 6), .45])
# ---- quay: low barrier on the road side, promenade with lamps, benches and maples, balustrade over the canal, canal walls
s_ = np.arange(a_+2, b_-2); s_ = s_ % R.n; C, N2 = R.C[s_], R.R[s_]; hw = R.w[s_]/2; yq = R.h[s_]+.12
def strip_wall(line, nn, y0, y1, x0, x1, layer, tint, **k):
    """box-section wall along line; nn outward; x0..x1 across, y0..y1"""
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; pr = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]; y0a, y1a = (np.broadcast_to(v, len(line)) for v in (y0, y1)); X_ = [x0, x0, x1, x1]; Y_ = [y0a, y1a, y1a, y0a]; G = np.stack([np.stack([line[:, 0]+nn[:, 0]*x, y, line[:, 1]+nn[:, 1]*x], 1) for x, y in zip(X_, Y_)], 1); seg = np.concatenate([np.zeros((len(line), 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1); UV = np.stack([np.broadcast_to(s[:, None], seg.shape), seg], -1); S.strips(G, UV, layer=L[layer], tint=tint, **k)
    if S.n[-2][:, 1].mean() < 0:
        for j in (1, 2, 3): S.n[-j] = -S.n[-j]
def rail_run(line, nn, y, h, tint, layer, post, style):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; q = np.arange(0, s[-1], post); px = np.stack([np.interp(q, s, line[:, i]) for i in (0, 1)], 1); py = np.interp(q, s, y); g = 0
    for a, b, ya, yb_ in zip(px[:-1], px[1:], py[:-1], py[1:]):
        d = b-a; l = np.hypot(*d); d = d/l; ax = np.array([[d[0], 0, d[1]], [0, 1, 0], [-d[1], 0, d[0]]]); m = (a+b)/2; ym = (ya+yb_)/2
        for hh, hw_ in ((h, .055), (h*.55, .035)): S.box((m[0], ym+hh, m[1]), ax, (l/2, hw_, hw_), layer=L[layer], tint=tint, rough=170, moss=50)
        if style: [S.box((a[0]+d[0]*l*f, ym+h*.5, a[1]+d[1]*l*f), ax, (.014, h*.48, .014), layer=L[layer], tint=tint, rough=170, faces=51) for f in np.linspace(0, 1, int(l/.19)+1)[1:-1]]
        S.box((a[0], ya+h*.55, a[1]), ax, (.075, h*.55+.06, .075), layer=L[layer], tint=tint, rough=170, moss=60); g += 1
gap = lambda x, w: np.all([np.abs(x-b) > w for b in BR], 0)
def segs(mask): e = np.diff(np.r_[0, mask.astype(int), 0]); return [(a, b) for a, b in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0]) if b-a > 3]
e1 = hw+R.at(MARR, s_*1.); ln = C+N2*(e1+.10)[:, None]
for a, b in segs(gap(C[:, 0], 2.4)): strip_wall(ln[a:b], N2[a:b], yq[a:b]-.4, yq[a:b]+.42, 0, .34, 'field', (240, 236, 226), moss=120, rough=210); strip_wall(ln[a:b], N2[a:b], yq[a:b]+.42, yq[a:b]+.52, -.04, .38, 'concrete', (206, 202, 192), moss=140, rough=210)
e2 = -(hw+R.at(MARL, s_*1.)); ln2 = C+N2*(e2-.05)[:, None]; mk = (rect_d(ln2, P_) > 1.2); mk &= np.array([rect_d(ln2, dict(c=pc, u=P_['u'], v=P_['v'], h=np.array([20, 20]))) > 0]).ravel()
for a, b in segs(mk): strip_wall(ln2[a:b], -N2[a:b], yq[a:b]-.4, yq[a:b]+.10, 0, .22, 'concrete', (200, 198, 190), moss=80, rough=200)
ri = np.nonzero((RIV[:, 0] > -238) & (RIV[:, 0] < 222))[0]; rt = np.gradient(RIV, axis=0); rt /= np.linalg.norm(rt, axis=1)[:, None]; rn = np.stack([-rt[:, 1], rt[:, 0]], 1); LV = RIV[ri]; NV = rn[ri]; WV = RIVW[ri]; st = R.near(LV)[1]; top = R.at(R.h, st)+.10; bed = RIVY[ri]-1.7
for sg in (-1, 1):
    # canal wall with batter, then coping, then balustrade
    Q = np.linspace(0, 1, 5); nn = NV*sg; G = np.stack([np.stack([LV[:, 0]+nn[:, 0]*(WV-.55*(1-t)+.12), bed*(1-t)+(top+.02)*t, LV[:, 1]+nn[:, 1]*(WV-.55*(1-t)+.12)], 1) for t in Q], 1); s = np.arange(len(LV))*2.; UV = np.stack([np.broadcast_to(s[:, None], G.shape[:2]), G[..., 1]], -1)
    S.grid(G, UV, flip=sg < 0, layer=L['field'], tint=(238, 234, 224), rough=205, moss=np.broadcast_to([240, 190, 130, 110, 170], G.shape[:2]), ao=np.broadcast_to([90, 130, 200, 240, 235], G.shape[:2])); ln = LV+nn*(WV-.05)[:, None]; strip_wall(ln, nn, top-.05, top+.16, 0, .85, 'concrete', (204, 200, 190), moss=130, rough=205)
    for a, b in segs(gap(LV[:, 0], 2.2)): rail_run(ln[a:b]+nn[a:b]*.3, nn[a:b], top[a:b]+.14, .86, (120, 74, 60) if sg < 0 else (170, 150, 132), 'timber', 1.85, sg < 0)
# promenade furniture between barrier and balustrade; far bank path
s = i0+4; k = 0
while s < i1-6:
    i = int(s) % R.n; o_ = R.w[i]/2+2.8+rng.uniform(1.0, 2.0); p = R.C[i]+R.R[i]*o_; y = R.h[i]+.12
    if gap(p[:1], 3.4)[0]:
        t = k % 5
        if t in (0, 3): place(f'lamp{(k//2)%3}', (p[0], y, p[1]), R.T[i], rng.uniform(.93, 1.1), tilt=rng.normal(0, .008)); lamp(p[0], 3., p[1], 2.8, 12)
        elif t == 1: trees.append([['mapleB', 'mapleA', 'mapleL', 'mapleC'][k//5 % 4], *p.tolist(), rng.uniform(.62, .88), rng.uniform(0, 6.2), rng.uniform(.1, .95)])
        elif t == 2: place(f'bench{k//3%3}', (p[0], y, p[1]), R.R[i]+R.T[i]*rng.normal(0, .1), rng.uniform(.9, 1.12, 3), (1, rng.uniform(.8, 1), rng.uniform(.75, 1)))
        else: place(f'toro{k//5%6}', (p[0], y, p[1]), R.R[i], rng.uniform(.9, 1.15)); lamp(p[0], 1.6, p[1], 1.2, 6)
        k += 1
    s += rng.uniform(6.2, 9.8)
s = i0+8; k = 0
while s < i1-8:
    i = int(s) % R.n; p = R.C[i]+R.R[i]*rng.uniform(28.4, 29.0); y = R.h[i]+.12
    if gap(p[:1], 3.)[0]:
        if k % 3 == 1: trees.append([['mapleA', 'birch', 'mapleB', 'mapleL'][k//3 % 4], *p.tolist(), rng.uniform(.6, .85), rng.uniform(0, 6.2), rng.uniform(.1, .95)])
        else: place(f'lamp{k%3}', (p[0], y, p[1]), R.T[i], rng.uniform(.92, 1.1)); lamp(p[0], 3., p[1], 2.4, 11)
        k += 1
    s += rng.uniform(9, 15)
for k in range(6): i = int(i0+38+k*61+rng.uniform(-9, 9)) % R.n; p = R.C[i]+R.R[i]*(R.w[i]/2+3.5); place(f'nobori{k}', (p[0], R.h[i]+.12, p[1]), -R.T[i]+R.R[i]*.5, rng.uniform(.95, 1.1))
clear.append([0, 270, 1, 0, 0, 0])
# ---- bridges
for bx, n in zip(BR, ('bridge3', 'bridge', 'bridge2')): i = int(np.argmin(np.abs(RIV[:, 0]-bx))); p = RIV[i]; y = float(R.at(R.h, R.near(p[None])[1])[0])+.12; place(n, (p[0], y, p[1]), rn[i]); [lamp(*(p+rn[i]*a)[[0]], 2., (p+rn[i]*a)[1], 1.6, 8) for a in (-8, 8)]
for a in (-1, 1): i = int(np.argmin(np.abs(RIV[:, 0]-hero_x))); p = RIV[i]-rn[i]*9.2+rt[i]*a*2.4; place(f'toro{(a+1)//2+2}', (p[0], y, p[1]), -rn[i], 1.15)
# ---- river: water ribbon, stepped by low weirs
sel = np.nonzero((RIV[:, 0] > -470) & (RIV[:, 0] < 470))[0]; c = RIV[sel]; wy = RIVY[sel]-.62; intown = (c[:, 0] > -225) & (c[:, 0] < 212); q = wy.copy(); d = .38; q = np.where(intown, np.round(wy/d)*d, wy); q = np.where(intown, gaussian_filter1d(q, .55), q); fall = np.clip(-np.gradient(q)*1.0/.10, 0, 1); fall = np.where(intown, fall, np.clip(-np.gradient(wy)*4, .15, 1)); foam = np.maximum(fall, gaussian_filter1d(fall, 2.2)*.9); lat = np.linspace(-1, 1, 9); G = np.stack([c[:, None, 0]+rn[sel][:, None, 0]*lat*(RIVW[sel][:, None]+.1), np.broadcast_to(q[:, None], (len(sel), 9)), c[:, None, 1]+rn[sel][:, None, 1]*lat*(RIVW[sel][:, None]+.1)], -1); UV = np.stack([np.broadcast_to(np.arange(len(sel))[:, None]*2., G.shape[:2]), np.broadcast_to(lat[None]*7.2, G.shape[:2])], -1); wat = B(); wat.grid(G, UV, layer=0, glow=np.broadcast_to((foam*255)[:, None], G.shape[:2])); P, N, U, C_, M_, I = wat.arrays(); I = I if (np.cross(P[I[0, 1]]-P[I[0, 0]], P[I[0, 2]]-P[I[0, 0]])[1] > 0) else I[:, ::-1]; water = dict(p=P, uv=U, m=M_, i=I.astype(np.uint32).ravel())
for i in np.nonzero((fall[1:-1] > .5) & (fall[1:-1] >= fall[:-2]) & (fall[1:-1] > fall[2:]) & intown[1:-1])[0]+1:
    p = c[i]; nn_ = rn[sel][i]; tt = rt[sel][i]; ax = np.array([[nn_[0], 0, nn_[1]], [0, 1, 0], [-nn_[1], 0, nn_[0]]]); S.box((p[0], q[i-1]-1.0, p[1]), ax, (RIVW[sel][i]-.3, .96, .30), layer=L['field'], tint=(200, 196, 180), moss=200, rough=120)
    for _ in range(7): a = p+nn_*rng.uniform(-6.3, 6.3)+tt*rng.uniform(1, 9)*np.sign(tt@tt); nme = f'rock{rng.integers(0, 6)}'; place(nme, (a[0], q[i]-.5, a[1]), (np.cos(rng.uniform(0, 6)), np.sin(rng.uniform(0, 6))), rng.uniform(.5, 1.1, 3))
for _ in range(120):
    i = rng.integers(0, len(sel)); 
    if intown[i] and rng.random() < .6: continue
    a = c[i]+rn[sel][i]*rng.uniform(-1, 1)*RIVW[sel][i]; place(f'rock{rng.integers(0, 6)}', (a[0], q[i]-.55, a[1]), (np.cos(rng.uniform(0, 6)), np.sin(rng.uniform(0, 6))), rng.uniform(.6, 1.6, 3))
# ---- shrine: torii tunnel up the stairs, stone lanterns, hall in the cedars
a, d, y0, l, rs = shrine_axis(); r_ = np.array([-d[1], d[0]]); n = int(rs/.17); ax = np.array([[r_[0], 0, r_[1]], [0, 1, 0], [d[0], 0, d[1]]]); ax[0] *= -1 if np.linalg.det(ax) < 0 else 1
for k in range(n): u = (k+.5)*l/n; p = a+d*u; S.box((p[0], y0+(k+1)*rs/n-.30+rng.normal(0, .004), p[1]), ax, (1.55+rng.normal(0, .01), .30, l/n/2+.02), layer=L['concrete'], tint=tuple(int(v) for v in np.array((190, 187, 176))*rng.uniform(.85, 1.08)), moss=int(rng.uniform(110, 210)), rough=220, ao=225)
for sg in (-1, 1): q = np.linspace(0, l, 30); ln = a+d*q[:, None]+r_*sg*1.62; strip_wall(ln, np.tile(r_*sg, (30, 1)), y0+rs*q/l-1.2, y0+rs*q/l+.30, 0, .34, 'field', (220, 216, 204), moss=210, rough=220)
u = 2.4; k = 0
while u < l-.6: p = a+d*u; nm = f'torii{(k*3+k//5)%5}'; place(nm, (p[0], y0+rs*u/l-.06, p[1]), -d, (rng.uniform(1.0, 1.1), rng.uniform(.92, 1.1), 1), (1, rng.uniform(.82, 1.08), rng.uniform(.8, 1.08)), tilt=rng.normal(0, .012)); u += rng.uniform(1.25, 1.75) if u < l*.72 else rng.uniform(2.4, 3.6); k += 1
p = a+d*.3; place('toriiStone', (p[0], y0-.05, p[1]), -d)
for k in range(12): u = 1.2+k*3.5+rng.uniform(-.5, .5); sg = 1 if k % 2 else -1; p = a+d*u+r_*sg*2.75; place(f'toro{(k*5+k//6)%6}', (p[0], max(hs(*p), y0+rs*u/l-.6)-.05, p[1]), -r_*sg, rng.uniform(.85, 1.2), tilt=rng.normal(0, .02)); lamp(p[0], 1.6, p[1], 1.6, 6, '#ffa850')
p = a+d*(l+9.6); place('shrine', (p[0], y0+rs, p[1]), -d); roofs.append([*p.tolist(), *r_.tolist(), 4.5, 4, y0+rs+6]); clear.append([*(a+d*(l/2+8)).tolist(), *d.tolist(), l/2+12, 3.9]); clear.append([*(a+d*(l+9)).tolist(), *d.tolist(), 9, 8.5]); lamp(p[0]-d[0]*4, 2.6, p[1]-d[1]*4, 3.2, 11)
i = near(-238, -205); i = int(LOTS['shrine']['st'])-52; place('toriiBig', (R.C[i, 0], R.h[i]-.02, R.C[i, 1]), -R.T[i]); items[-1]['r'] = 7
# ---- summit: tea house, vending machines, deck, monument
Ls = LOTS['summit']; out = R.R[int(Ls['st'])]; uu = Ls['u']*np.sign(Ls['u']@R.T[int(Ls['st'])]); cs, yl = Ls['c'], Ls['y']; at = lambda a, b: cs+uu*a+out*b; ly = lambda p: yl+Ls['g']*float((p-cs)@Ls['u'])
for k in range(8): p = at(-31+k*1.22+rng.uniform(-.05, .05), 22.5); place(f'vend{(k*3+1)%8}', (p[0], ly(p), p[1]), -out+uu*rng.normal(0, .015)); lamp(p[0]-out[0], 1.6, p[1]-out[1], 1.5, 6, ['#dfeaff', '#fff2dc', '#cfe2ff'][k % 3])
p = at(-26.6, 22.9); obst.append([*p.tolist(), *uu.tolist(), 5.6, 1.3])
p = at(14, 19.); place('toge', (p[0], ly(p), p[1]), -out-uu*.35); obst.append([*p.tolist(), 1.9]); p = at(20, 21.6); place('board', (p[0], ly(p), p[1]), -out); p = at(-14, 22.7); place('dir', (*at(34, -19.5)[:1], ly(at(34, -19.5)), at(34, -19.5)[1]), -uu)
for k in range(6): p = at(-12+k*3.9+rng.uniform(-.6, .6), 22.4+rng.uniform(-.3, .3)); place(f'bench{k%3}', (p[0], ly(p), p[1]), out+uu*rng.normal(0, .2), rng.uniform(.94, 1.06)) if k != 5 else None
for k in range(4): p = at(-19+k*17+rng.uniform(-1, 1), 23.4); place(f'lamp{(k+1)%3}', (p[0], ly(p)-.05, p[1]), out, rng.uniform(1.2, 1.35)); lamp(p[0], 4., p[1], 2.4, 14)
for k in range(3): p = at(-20-k*.9, 21.8); place(f'nobori{(k*2+5)%6}', (p[0], ly(p), p[1]), -out+uu*rng.normal(0, .3))
for a_2, b2, s2 in ((-36, 20, 'mapleA'), (36.4, 20.5, 'mapleL'), (30, 23.5, 'birch')): p = at(a_2, b2); trees.append([s2, *p.tolist(), 1., rng.uniform(0, 6), rng.uniform(0, 1)])
# ---- road furniture
hp = [i for i in range(R.n) if abs(R.k[i]) > 1/30 and abs(R.k[i]) == np.abs(R.k[(i+np.arange(-45, 45)) % R.n]).max()]; print('hairpins', len(hp)); f_ = 0
def side_pt(i, sg, o=.62): i = int(i) % R.n; m = (MARR if sg > 0 else MARL)[i]; return R.C[i]+R.R[i]*sg*(R.w[i]/2+m+o)
def fy(p): return max(bench_h(*p), 0)
for i in hp:
    sg = np.sign(R.k[i]); os2 = -sg; tight = abs(R.k[i]) > 1/22; L2 = int((26 if tight else 20)); base = 9.0
    for k in range(-L2, L2+1, 7):
        jj = (i+k) % R.n; p = side_pt(jj, os2, .52)
        if min(rect_d(p[None], q_)[0] for q_ in LOTS.values()) < 1.5: continue
        n = 'chevR' if sg > 0 else 'chevL'; place(n, (p[0], R.h[jj]+rng.normal(0, .02), p[1]), -R.T[jj]*.9-R.R[jj]*os2*.45, rng.uniform(.97, 1.04), tint=(rng.uniform(.86, 1),)*3, tilt=rng.normal(0, .014))
    p = side_pt(i, os2, .75); w = -R.R[i]*os2
    if min(rect_d(p[None], q_)[0] for q_ in LOTS.values()) > 2: place('mirror1' if f_ % 3 == 1 else 'mirror0', (p[0]+R.T[i, 0]*3.4, R.h[i], p[1]+R.T[i, 1]*3.4), w, rng.uniform(.95, 1.05), tilt=rng.normal(0, .01))
    jj = (i-52) % R.n; p = side_pt(jj, -1, .45); nm = ('hairR' if sg > 0 else 'hairL') if tight else ['curve', 'rock', 'deer', 'slip'][f_ % 4]; f_ += 1
    if min(rect_d(p[None], q_)[0] for q_ in LOTS.values()) > 1.5: place(nm, (p[0], R.h[jj], p[1]), -R.T[jj]+R.R[jj]*.12, rng.uniform(.96, 1.04), tilt=rng.normal(0, .015))
for st0, nm in ((520, 'rock'), (1310, 'deer'), (2200, 'slip'), (2700, 'deer'), (3280, 'rock')): p = side_pt(st0, -1, .45); place(nm, (p[0], R.h[st0], p[1]), -R.T[st0]+R.R[st0]*.1)
p = side_pt(i1+18, -1, .9); place('dir', (p[0], R.h[(i1+18) % R.n], p[1]), -R.T[(i1+18) % R.n])
for st0 in range(1660, 2330, 27):
    for sg in (-1, 1):
        p = side_pt(st0+(9 if sg > 0 else 0), sg, .5); 
        if min(rect_d(p[None], q_)[0] for q_ in LOTS.values()) > 1.5: place('snow', (p[0], R.h[st0], p[1]), -R.R[st0]*sg if False else R.R[st0]*-sg@np.array([[0, 1], [-1, 0]]), rng.uniform(.94, 1.05), tilt=rng.normal(0, .02))
# utility line along the lower snake: poles of different kinds, sagging wires
pl = []; s = 3080; k = 0
while s < 3520+i0-10: jj = int(s) % R.n; p = side_pt(jj, 1, 1.5); y = min(R.h[jj], hs(*p)); A = place(f'pole{[0, 1, 3, 2, 0, 3, 1, 2][k%8]}', (p[0], y, p[1]), R.T[jj], rng.uniform(.94, 1.06), tilt=rng.normal(0, .018)); pl.append((p, y, R.R[jj])); s += rng.uniform(27, 35); k += 1
for (p, y, n1_), (q, y2, n2_) in zip(pl[:-1], pl[1:]):
    for o_, h_ in ((-.9, 10.0), (.9, 10.0), (.35, 10.0), (0, 7.2)): t = np.linspace(0, 1, 8); a = np.array([p[0]+n1_[0]*o_, y+h_, p[1]+n1_[1]*o_]); b = np.array([q[0]+n2_[0]*o_, y2+h_, q[1]+n2_[1]*o_]); w = a[None]*(1-t[:, None])+b[None]*t[:, None]; w[:, 1] -= 1.1*4*t*(1-t); [S.cyl(w[i], w[i+1], .013 if h_ > 8 else .022, None, 3, False, layer=L['metal'], tint=(30, 30, 32)) for i in range(7)]
pk = Pack(); S.p = [np.round(v*512)/512 for v in S.p]; S.u = [np.round(v*1024)/1024 for v in S.u]; export(pk, 'town', S, 112.5); pk.add('water', **water); pk.add('steam', a=np.array(steam, np.float32)); pk.save(OUT+'town.bin')
for n, v in dict(obstacles=obst, roofs=roofs, clear=clear, trees_extra=trees, lights=lights, items=items).items(): json.dump(v, open(W+n+'.json', 'w'), default=float)
print('items', len(items), 'lights', len(lights), 'steam', len(steam), 'trees', len(trees))
