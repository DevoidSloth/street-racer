"""Stage 1: lots, street furniture, collision field, surface, map.json -> work/layout.json (python3)"""
import math, sys, contourpy
from net import *
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
rng = np.random.default_rng(11); net = Net(); G = grid(); F = net.fields(G); R = F['road']; AX = G[0, :, 0]; hyp = math.hypot
def samp(A, P):
    P = np.asarray(P, float); q = np.clip((P+H2)/CELL-.5, 0, N-1.001); i = q.astype(int); f = q-i; x, z = i[..., 0], i[..., 1]; fx, fz = f[..., 0], f[..., 1]
    return (A[z, x]*(1-fx)+A[z, x+1]*fx)*(1-fz)+(A[z+1, x]*(1-fx)+A[z+1, x+1]*fx)*fz
P0 = lambda *a: np.array(a, float)
# ---------------- special areas
OPEN = [(26., 148., 62., 174.), (-244., 148., -206., 174.), (150., 148., 184., 174.)]      # slipways from the quay down to the ice
CATH = dict(x=30., z=-84., w=24., l=64.)                                                    # cathedral: middle of the west front, nave runs north
TREE = (30., -14.)
occ = (F['ice'] < 5) | (rect(G, SQUARE) < 0) | ((G[..., 1] > 148) & (G[..., 1] < 172) & (G[..., 0] > -330) & (G[..., 0] < 320)) | ((G[..., 1] > 148.5) & (G[..., 1] < 157.5))
occ |= F['canal'] < 4.6
occ |= rect(G, (2, -156, 58, -72)) < 0
CHR = (np.abs(G[..., 0]-CHURCH[0])/46)**2.4+(np.abs(G[..., 1]-CHURCH[1])/40)**2.4 < 1; occ |= CHR
occ |= (G[..., 1] > 322)
GI = int(np.argmin(np.hypot(net.circ[:, 0]+292, net.circ[:, 1]+158))); gt_ = tangents(net.circ)[GI]; GATE = (float(net.circ[GI][0]), float(net.circ[GI][1]), math.atan2(-gt_[1], gt_[0])-math.pi/2)     # town gate over the circuit
q_ = G-net.circ[GI]; occ |= (np.abs(q_@gt_) < 4.0) & (np.abs(q_@np.array([-gt_[1], gt_[0]])) < 12.)
# ---------------- lots
lots = []
def corners(c, u, f, w, d): return np.array([c+u*a*w/2-f*(0 if b else d) for a, b in ((-1, 1), (1, 1), (1, 0), (-1, 0))])
def inside(c, u, f, w, d, m=0.):
    P = corners(c, u, f, w+2*m, d+m); a = np.clip(((P.min(0)+H2)/CELL-1).astype(int), 0, N-1); b = np.clip(((P.max(0)+H2)/CELL+2).astype(int), 0, N)
    g = G[a[1]:b[1], a[0]:b[0]]-c; x = g@u; y = -(g@f); return (slice(a[1], b[1]), slice(a[0], b[0])), (np.abs(x) < w/2+m) & (y > -m) & (y < d+m)
def perim(c, u, f, w, d):
    t = np.linspace(-.5, .5, 9)[:, None]; return np.vstack([c+u*w*t, c+u*w*t-f*d, c+u*w/2-f*d*(t+.5), c-u*w/2-f*d*(t+.5), c-f*d/2])
def put(c, u, f, w, d, **k):
    s, q = inside(c, u, f, w, d, .1); occ[s] |= q; lots.append(dict(x=float(c[0]), z=float(c[1]), ux=float(u[0]), uz=float(u[1]), fx=float(f[0]), fz=float(f[1]), w=float(w), d=float(d), seed=len(lots), **k))
def fits(A, c, u, f, w, d, front):
    P = perim(c, u, f, w, d)
    if np.abs(P).max() > H2-1 or samp(R, P).min() < front-.4 or samp(A, P[:9]).min() < front-.35: return False
    s, k = inside(c, u, f, w, d); return not (occ[s] & k).any()
RED, OCH, TEAL, WHT, BLU, GRN, PNK, BRK, STN, YEL = '#7c1f17', '#b9762a', '#1f5a5c', '#cfc6b4', '#2c4766', '#3b5a3e', '#a8553f', '#6e3325', '#7d7a74', '#c79a3e'
def district(p):
    x, z = p
    if z > 105: return 'quay'
    if -75 < x < 135 and -110 < z < 95: return 'square'
    if z < -165 or x > 235: return 'north'
    return 'town'
def style(ds):
    r = rng.random
    if ds == 'quay': return dict(w=rng.uniform(6.6, 9.6), d=rng.uniform(13, 17), fl=int(rng.choice([3, 3, 4, 4])), wall='plank' if r() < .72 else 'brick', gable=str(rng.choice(['plain', 'plain', 'hoist', 'hoist', 'step', 'bell'])), col=str(rng.choice([RED, OCH, WHT, TEAL, RED, YEL, BRK, GRN])))
    if ds == 'square': return dict(w=rng.uniform(8, 12), d=rng.uniform(12, 15), fl=int(rng.choice([3, 4, 4, 5])), wall='brick' if r() < .35 else 'plaster', gable=str(rng.choice(['step', 'step', 'bell', 'bell', 'plain', 'side'])), col=str(rng.choice([OCH, RED, TEAL, PNK, YEL, BLU, WHT, BRK])))
    if ds == 'north': return dict(w=rng.uniform(7, 11), d=rng.uniform(9, 12), fl=int(rng.choice([2, 2, 3])), wall='plank' if r() < .8 else 'plaster', gable=str(rng.choice(['plain', 'plain', 'side', 'hoist'])), col=str(rng.choice([RED, RED, OCH, WHT, TEAL, BLU, GRN, YEL])))
    return dict(w=rng.uniform(7.2, 11.5), d=rng.uniform(11, 14), fl=int(rng.choice([3, 3, 4, 2])), wall=str(rng.choice(['plaster', 'plaster', 'brick', 'plank'])), gable=str(rng.choice(['plain', 'step', 'bell', 'side', 'side', 'hoist'])), col=str(rng.choice([OCH, RED, TEAL, PNK, YEL, BLU, WHT, BRK, GRN])))
def march(A, front, level, dist=None, minlen=16):
    gz, gx = np.gradient(A, CELL)
    for C in contourpy.contour_generator(AX, AX, A).lines(level):
        closed = np.allclose(C[0], C[-1])
        if np.hypot(*np.diff(C, axis=0).T).sum() < minlen: continue
        C = resample(C[:-1] if closed else C, closed, .5); n = len(C); i = 0; last = None
        while i < n-8:
            p = C[i]; ds = dist or district(p); st = style(ds); ok = False
            while st['col'] == last: st = style(ds)
            for w in (st['w'], st['w']*.8, 6.2, 5.2):
                j = i+int(w/.5)
                if j >= n: continue
                q = C[j]; L = np.linalg.norm(q-p)
                if L < w*.86: continue
                m = (p+q)/2; a = P0(samp(gx, m), samp(gz, m)); a /= np.linalg.norm(a)+1e-9; u = (q-p)/L; f = P0(-u[1], u[0]); f = f if f@a < 0 else -f; u = P0(f[1], -f[0])
                for back in (0, .4, .9, 1.6, 2.4):
                    c = m-f*back
                    if samp(A, c+u*np.linspace(-L/2, L/2, 9)[:, None]).min() >= front-.3: break
                else: continue
                for d in (st['d'], 11, 9, 7.):
                    if fits(A, c, u, f, L-.04, d, front): ok = True; break
                if ok: break
            if not ok: i += 2; last = None; continue
            st.update(w=L-.04, d=d); put(c, u, f, st.pop('w'), st.pop('d'), dist=ds, kind='street', **st); last = st['col']; i = j+(0 if rng.random() < .86 else int(rng.uniform(3, 7)))
march(R, FRONT, FRONT)
n0 = len(lots); march(np.where((G[..., 1] < 128), F['canal'], 99.), 5.2, 5.2, 'town'); print('street lots', n0, 'canal', len(lots)-n0)
# red boathouses round the ice (east shore, west shore)
for x0, zs, fx in ((203., np.arange(184, 320, 11.5), -1), (-277., np.arange(184, 320, 12.5), 1)):
    for z in zs:
        f = P0(fx, 0); u = P0(f[1], -f[0]); c = P0(x0+rng.uniform(-1, 1)*1.2, z+rng.uniform(-.8, .8)); w = rng.uniform(7.2, 9)
        put(c, u, f, w, rng.uniform(11, 14), dist='ror', kind='street', fl=2, wall='plank', gable=str(rng.choice(['plain', 'hoist'])), col=str(rng.choice([RED, RED, RED, OCH, WHT])))
# infill behind the rows, seen between and above the street fronts
for size in ((11, 12), (9, 10), (7.5, 8)):
    cand = np.stack(np.meshgrid(np.arange(-H2+7, H2-6, 5.), np.arange(-H2+7, 146, 5.)), -1).reshape(-1, 2); rng.shuffle(cand)
    for p in cand:
        if samp(R, p) < 14: continue
        a = rng.choice([0, 1, 2, 3])*math.pi/2+rng.normal(0, .04); f = P0(math.cos(a), math.sin(a)); u = P0(f[1], -f[0]); w, d = size[0]*rng.uniform(.85, 1.15), size[1]*rng.uniform(.9, 1.2); c = p+f*d/2
        s, k = inside(c, u, f, w, d, 1.4)
        if np.abs(perim(c, u, f, w, d)).max() > H2-1 or samp(R, perim(c, u, f, w, d)).min() < 9 or (occ[s] & k).any(): continue
        st = style('town' if rng.random() < .6 else 'north'); st.pop('w'); st.pop('d'); put(c, u, f, w, d, dist='back', kind='back', **{**st, 'gable': str(rng.choice(['plain', 'side']))})
print('lots', len(lots))
# ---------------- props
props = {}; solids = []; lamps = []
def add(t, p, yaw=0., s=1., y=0., tint='#ffffff', sol=None):
    props.setdefault(t, []).append([round(float(p[0]), 3), round(float(y), 3), round(float(p[1]), 3), round(float(yaw), 4), round(float(s), 3), tint])
    if sol: solids.append(('c', float(p[0]), float(p[1]), sol) if not isinstance(sol, tuple) else ('r', float(p[0]), float(p[1]), sol[0]/2, sol[1]/2, float(yaw)))
yw = lambda f: math.atan2(f[0], f[1])            # model front (+z) looks along f
def lamp(p, y, i=5., r=17., c='#ffb469', kind='lamp'): lamps.append(dict(x=round(float(p[0]), 2), y=round(float(y), 2), z=round(float(p[1]), 2), color=c, intensity=round(float(i), 2), range=r, kind=kind))
T = tangents(net.circ); NR = np.stack([-T[:, 1], T[:, 0]], 1); LC = len(net.circ)
# quay: tram line z=152.6, ships z>160, lamp posts between
isopen = lambda x, m=0: any(o[0]-m < x < o[2]+m for o in OPEN)
for x in np.arange(-296, 300, 21.):
    if not isopen(x, 3): add('post2', (x, 156.6), 0, 1, sol=.35); lamp((x, 156.6), 5.0, 6, 19)
for x in np.arange(-300, 305, 7.):
    if not isopen(x, 1.5): add('bollard', (x+rng.uniform(-.2, .2), 158.3), rng.uniform(0, 6))
SHIPS = [('ship_a', -150., 164.6, math.pi/2), ('ship_b', -62., 164.4, -math.pi/2), ('ship_b', -4., 164.4, math.pi/2), ('ship_a', 108., 164.6, -math.pi/2)]
for t, x, z, a in SHIPS: add(t, (x, z), a, 1, sol=(8.0, 38 if t == 'ship_a' else 27))
add('ship_a', (-96, 262), .62, 1, sol=(8, 38)); add('ship_b', (118, 283), 2.5, 1, sol=(6.6, 27))
for x, z, a in ((-20, 312, 1.3), (12, 306, 1.9), (-230, 300, .4), (170, 214, 2.2), (-246, 206, .2)): add('boat', (x, z), a, 1, sol=(2.2, 6.4))
for x, z in ((-40, 296), (-52, 302), (62, 300)): add('hut', (x, z), rng.uniform(0, 6), 1, sol=1.9); lamp((x, z+2.2), 2.2, 2.6, 9, '#ff9a45')
for k in range(26):                                      # a ring of ice lanterns marks the donut ground
    a = k/26*math.tau; p = (40+34*math.cos(a), 232+34*math.sin(a)); add('icelamp', p, a); lamp(p, .35, 1.5, 6, '#ff9440')
add('mark_post', (40, 232), 0, 1, sol=.5); lamp((40, 232), 4.6, 6, 22)
# main square: the great tree in the middle, a ring of stalls, lamps, statue
TX, TZ = TREE; add('great_tree', TREE, 0, 1, sol=4.7); 
for k in range(8): lamp((TX+6.2*math.cos(k*math.pi/4), TZ+6.2*math.sin(k*math.pi/4)), 3.2, 3.6, 17, '#ffb35c')
lamp((TX, TZ), 17, 6, 30, '#ffc680')
poles = []
for k in range(12):
    a = (k+.5)/12*math.tau; p = P0(TX+25.*math.cos(a), TZ+25.*math.sin(a)); poles.append(p.tolist()); add('mpole', p, -a, 1, sol=.3)
for k in range(20):
    a = k/20*math.tau; q = (k % 5)
    if q == 0: continue                          # four gates
    f = P0(-math.cos(a), -math.sin(a)); p = P0(TX, TZ)-f*20.6; add('stall_'+'abc'[k % 3], p, yw(f if k % 2 else -f), 1, tint=str(rng.choice(['#b3241c', '#e8dfd0', '#1f6b52', '#c98a2b'])), sol=(3.4, 2.7)); lamp(p+(f if k % 2 else -f)*1.5, 2.3, 4.2, 12, '#ff9f4a', 'shop')
for x, z, a in ((-21, -56, .7), (-21, 30, 2.3), (81, 30, -2.3), (81, -56, -.7)):     # corners of the square
    f = P0(math.sin(a), math.cos(a)); u = P0(f[1], -f[0])
    for k in (-1, 0, 1): add('stall_'+'cab'[k+1], P0(x, z)+u*k*4.1, a+math.pi if (x+k) % 2 else a, 1, tint=str(rng.choice(['#b3241c', '#e8dfd0', '#1f6b52', '#c98a2b'])), sol=(3.4, 2.7)); lamp(P0(x, z)+u*k*4.1+f*1.5, 2.3, 4.2, 12, '#ff9f4a', 'shop')
add('statue', (30, -60), 0, 1, sol=2.6)
for x, z in ((-26, -10), (86, -10), (30, 36), (3, 34), (57, 34), (-24, -34), (84, -34), (-24, 12), (84, 12), (4, -62), (56, -62)): add('post3', (x, z), 0, 1, sol=.4); lamp((x, z), 4.7, 6.5, 19)
for x, z in ((-12, -30), (72, -30), (-12, 4), (72, 4), (14, 27), (46, 27), (17, -46), (43, -46)): add('potfir', (x, z), rng.uniform(0, 6), 1.5, sol=.9)
for x, z, a in ((-9, -14, 1.57), (69, -14, -1.57), (22, 30, 3.14), (38, 30, 3.14)): add('bench', (x, z), a, 1, sol=(2.1, .8)); add('brazier', (x+math.sin(a)*1.9, z+math.cos(a)*1.9), 0, 1, sol=.5); lamp((x+math.sin(a)*1.9, z+math.cos(a)*1.9), 1.1, 4, 11, '#ff7a2a')
# cathedral and stave church
solids.append(('r', CATH['x'], CATH['z']-CATH['l']/2, CATH['w']/2+3, CATH['l']/2+1, 0.)); 
solids.append(('c', CHURCH[0], CHURCH[1], 13.))
for a in np.linspace(0, math.tau, 9)[:-1]: p = P0(CHURCH[0]+17*math.cos(a+.3), CHURCH[1]+16*math.sin(a+.3)); add('post1', p, 0, .8, sol=.3); lamp(p, 3.0, 4.5, 15)
for x in (4, 56):
    for z in (-92, -112, -132): add('post1', (x, z), 0, .9, sol=.3); lamp((x, z), 3.4, 4.5, 15)
gn_ = P0(-gt_[1], gt_[0])
for s_ in (-1, 1): p = net.circ[GI]+gn_*s_*9.9; solids.append(('r', float(p[0]), float(p[1]), 1.9, 3.7, GATE[2]))
for x in (-111.6, -94.4):
    for z in (131.4, 150.6): solids.append(('r', x, z, .6, .6, 0.))
# facade lanterns, kerb-side dressing, lines hung across the street
for l in lots:
    c = P0(l['x'], l['z']); u, f = P0(l['ux'], l['uz']), P0(l['fx'], l['fz'])
    if l['kind'] == 'back': continue
    l['lan'] = bool(rng.random() < .62); side = rng.choice([-1, 1])
    if l['lan']: p = c+u*side*(l['w']/2-.55)+f*.75; add('lantern', c+u*side*(l['w']/2-.55), yw(f), 1, y=3.05); lamp(p, 2.95, 3.6, 13); l['lanside'] = int(side)
    if l['dist'] == 'ror': continue
    k = rng.random()
    if k < .55:
        t = str(rng.choice(['barrels', 'crates', 'potfir', 'potfir', 'bench', 'sled', 'bike', 'woodpile'])); p = c+u*rng.uniform(-.32, .32)*l['w']+f*.62; add(t, p, yw(f)+(rng.normal(0, .08)), 1 if t != 'potfir' else rng.uniform(.8, 1.1))
hang = []
LOT = np.full((N, N), -1, int)
for i, l in enumerate(lots): s_, k = inside(P0(l['x'], l['z']), P0(l['ux'], l['uz']), P0(l['fx'], l['fz']), l['w'], l['d']); LOT[s_][k] = i
def facade(p, n):
    for q in np.arange(4, 14, .25):
        P = p+n*q; g = ((P+H2)/CELL).astype(int)
        if (g < 0).any() or (g >= N).any(): return None
        if LOT[g[1], g[0]] >= 0: return P, LOT[g[1], g[0]]
    return None
def string(C, step, start):
    t = tangents(C, False); n = np.stack([-t[:, 1], t[:, 0]], 1); i = start
    while i < len(C)-6:
        a, b = facade(C[i], n[i]), facade(C[i], -n[i])
        if a and b and lots[a[1]]['fl'] > 1 and lots[b[1]]['fl'] > 1:
            hang.append(dict(a=a[0].tolist(), b=b[0].tolist(), y=round(float(rng.uniform(6.6, 7.4)), 2), kind=int(len(hang) % 3))); m = (a[0]+b[0])/2; lamp(m, 5.7, 6.2, 20); i += step
        else: i += 3
string(net.circ, 25, 6)
for _, w, C in net.side: string(C, 21, 8)
# trees: churchyard birches and firs, cathedral close, gaps
def scatter(t, n, box, md, mr=3.4, s=(.8, 1.2)):
    k = 0; pts = []
    for _ in range(n*30):
        p = P0(rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])); g = ((p+H2)/CELL).astype(int)
        if samp(R, p) < mr or samp(F['canal'], p) < 2.5 or LOT[g[1], g[0]] >= 0 or any(hyp(*(p-q)) < md for q in pts) or any((s_[0] == 'c' and hyp(p[0]-s_[1], p[1]-s_[2]) < s_[3]+2.0) or (s_[0] == 'r' and abs(p[0]-s_[1]) < s_[3]+3 and abs(p[1]-s_[2]) < s_[4]+3 and s_[5] == 0) for s_ in solids): continue
        pts.append(p); add(str(rng.choice(t)), p, rng.uniform(0, 6.28), rng.uniform(*s), sol=.45); k += 1
        if k >= n: break
scatter(['birch_a', 'birch_b', 'fir_a', 'fir_b'], 34, (-140, -282, -46, -196), 6.5); scatter(['birch_a', 'birch_b'], 16, (0, -158, 60, -78), 7, 3.6)
for k in range(40):
    a = rng.uniform(0, 6.28); r = rng.uniform(17.5, 34); p = P0(CHURCH[0]+r*math.cos(a), CHURCH[1]+r*.8*math.sin(a))
    if samp(R, p) > 4: add('grave_'+'ab'[k % 2], p, rng.normal(0, .12)+math.pi/2, rng.uniform(.85, 1.15))
back = []                                               # firs in the leftover yards
for _ in range(5200):
    p = rng.uniform(-H2+4, H2-4, 2); g = ((p+H2)/CELL).astype(int)
    if samp(R, p) < 5.5 or samp(F['canal'], p) < 6 or occ[g[1], g[0]] or any(hyp(*(p-q)) < 6 for q in back): continue
    a, b = np.clip(g-7, 0, N), np.clip(g+8, 0, N)
    if (LOT[a[1]:b[1], a[0]:b[0]] >= 0).any() or p[1] > 146 and p[0] < 215 and p[0] > -290: continue
    back.append(p); add(str(rng.choice(['fir_a', 'fir_b', 'fir_a', 'birch_a'])), p, rng.uniform(0, 6.28), rng.uniform(.75, 1.25))
# canal: moored boats, lamps on both parapets
Tc = tangents(net.canal, False); Nc = np.stack([-Tc[:, 1], Tc[:, 0]], 1)
for i in range(14, len(net.canal)-8, 17):
    p = net.canal[i]
    if samp(R, p) < 7 or p[1] > 118: continue
    sd = rng.choice([-1, 1]); add('boat', p+Nc[i]*sd*3.6, math.atan2(Tc[i][0], Tc[i][1]), rng.uniform(.9, 1.1), tint=str(rng.choice(['#7c1f17', '#1f5a5c', '#cfc6b4', '#2c4766'])))
for i in range(8, len(net.canal)-4, 24):
    for sd in (-1, 1):
        p = net.canal[i]+Nc[i]*sd*(CANW/2+1.3)
        if samp(R, p) > 1.5 and p[1] < 126: add('post1', p, 0, 1); lamp(p, 3.9, 5, 16)
# ploughed piles in the gaps between houses and at the slipway shoulders
pi = 0
for C in contourpy.contour_generator(AX, AX, R).lines(FRONT-.2):
    if np.hypot(*np.diff(C, axis=0).T).sum() < 8: continue
    C = resample(C, False, 1.)
    for i in range(2, len(C)-2, 3):
        g = ((C[i]+H2)/CELL).astype(int); a, b = np.clip(g-6, 0, N), np.clip(g+7, 0, N)
        if (LOT[a[1]:b[1], a[0]:b[0]] >= 0).any() or occ[g[1], g[0]] and rect(C[i], SQUARE) < 3 or samp(F['ice'], C[i]) < 20 and C[i][1] > 146 or samp(F['canal'], C[i]) < 4: continue
        add('pile_'+'abc'[pi % 3], C[i]+rng.normal(0, .3, 2), rng.uniform(0, 6.28), rng.uniform(.8, 1.25), sol=1.2); pi += 1
for o in OPEN:
    for x in (o[0], o[2]): add('pile_a', (x, 152.0), 0, .9, sol=1.3); add('pile_b', (x, 160.5), 1, 1.3, sol=1.9)
print({k: len(v) for k, v in props.items()}, 'lamps', len(lamps), 'hang', len(hang))
# ---------------- collision field (rastered at 0.25 m)
def solid_raster(n=2*N):
    P = grid(n).astype(np.float32); up = lambda A: np.repeat(np.repeat(A.astype(np.float32), 2, 0), 2, 1); x, z = P[..., 0], P[..., 1]; c = SIZE/n; ice = up(F['ice']) < 0; rd = up(R)
    free = rd < FRONT-1.0; free &= ~((z > 149.7) & (x > -318) & (x < 306))
    for o in OPEN: free |= rect(P, (o[0]+.5, 146, o[2]-.5, 178)) < 0
    free |= rect(P, SQUARE, 6) < 0; free |= ice; free &= ~((up(F['canal']) < 1.1) & (rd > .55) & (z < 160)) | ice
    for s in solids:
        r = max(s[3:5])*1.5+1 if s[0] == 'r' else s[3]; a = [int(np.clip((q-r+H2)/c-1, 0, n)) for q in s[1:3]]; b = [int(np.clip((q+r+H2)/c+2, 0, n)) for q in s[1:3]]; sl = (slice(a[1], b[1]), slice(a[0], b[0])); dx, dz = x[sl]-s[1], z[sl]-s[2]
        if s[0] == 'c': m = np.hypot(dx, dz) < r
        else: cs, sn = math.cos(s[5]), math.sin(s[5]); m = (np.abs(dx*cs-dz*sn) < s[3]) & (np.abs(dx*sn+dz*cs) < s[4])
        free[sl] &= ~m
    return free
fr = solid_raster(); c2 = SIZE/fr.shape[0]; D = edt(fr).astype(np.float32); D -= edt(~fr).astype(np.float32); D = gf(D*c2, 1.0); FD = (D[::2, ::2]+D[1::2, ::2]+D[::2, 1::2]+D[1::2, 1::2])/4; FD.astype('<f4').tofile(WORK+'field_hi.bin'); del D, fr
sq = rect(G, SQUARE, 6); S = np.zeros((N, N), np.uint8); S[R > 0] = 1; S[(sq < 0) & (R > 0)] = 2; S[F['ice'] < 6] = 2
for o in OPEN: S[(rect(G, (o[0]-2, 145, o[2]+2, 178)) < 0) & (R > 0)] = 2
S.tofile(WORK+'surface_hi.bin')
hd = lambda t: math.atan2(-t[1], t[0]); ci = np.arange(0, LC, 4); r2 = lambda a: np.round(np.asarray(a, float), 2).tolist(); gp = []
for k in range(8): i = -(6+k*7); o = -3.4 if k % 2 == 0 else 3.4; p = net.circ[i]+NR[i]*o; gp.append(dict(x=round(p[0], 2), z=round(p[1], 2), h=hd(T[i])))
cps = [dict(x=round(net.circ[i][0], 2), z=round(net.circ[i][1], 2), h=hd(T[i]), halfWidth=float(net.width[i]/2+3)) for i in np.linspace(0, LC, 18, endpoint=False).astype(int)]
sp = [dict(x=-150., z=141., h=0.), dict(x=44., z=192., h=1.4), dict(x=44., z=100., h=1.57), dict(x=-37., z=20., h=1.57), dict(x=97., z=-50., h=-1.57), dict(x=-13., z=-240., h=1.5), dict(x=-240., z=-203., h=3.2), dict(x=252., z=-262., h=2.1), dict(x=-194., z=30., h=-1.57), dict(x=-90., z=215., h=.2), dict(x=212., z=-34., h=1.5), dict(x=-120., z=-19., h=0.)]
for q in sp+gp:
    d_ = samp(FD, [q['x'], q['z']])
    if d_ < 2: print('TIGHT', q, d_)
print('min clearance on circuit', samp(FD, net.circ).min())
J = dict(size=SIZE, field=dict(file='field.bin', n=N, cell=CELL), surface=dict(file='surface.bin', n=N, cell=CELL), marks='marks.webp', grip=dict(road=.6, sidewalk=.52, lot=.46),
    circuit=dict(points=r2(net.circ[ci]), width=r2(net.width[ci]), length=LC, start=dict(x=float(net.circ[0][0]), z=float(net.circ[0][1]), h=hd(T[0])), grid=gp, checkpoints=cps), spawns=sp, roads=[dict(points=r2(net.circ[ci]), width=14)]+[dict(points=r2(c[::3]), width=w) for _, w, c in net.side],
    driftZones=[dict(name='Tollbod Bend', x=290., z=112., r=46), dict(name='Storetorget', x=30., z=20., r=74), dict(name='Juletreet', x=TX, z=TZ, r=18), dict(name='Nordlys Ice', x=40., z=232., r=70), dict(name='Stavkirke Sweep', x=-60., z=-296., r=58), dict(name='Bispegate', x=-272., z=-40., r=50), dict(name='Reperbanen', x=-296., z=104., r=44), dict(name='Fjellveien', x=278., z=-232., r=60)], lights=lamps)
json.dump(J, open(WORK+'map_base.json', 'w'))
json.dump(dict(lots=lots, props=props, hang=hang, poles=poles, tree=TREE, cath=CATH, church=CHURCH, gate=GATE, open=OPEN, solids=solids), open(WORK+'layout.json', 'w'))
np.savez_compressed(WORK+'raster.npz', road=R.astype(np.float32), circ=F['circ'].astype(np.float32), canal=F['canal'].astype(np.float32), ice=F['ice'].astype(np.float32), sq=sq.astype(np.float32), lot=LOT.astype(np.int16), field=FD)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fg, a = plt.subplots(figsize=(14, 14)); a.imshow(np.where(FD > 0, 1., 0)+.25*S, extent=(-360, 360, 360, -360), cmap='gray', vmin=-1, vmax=2)
from matplotlib.patches import Polygon
for l in lots: a.add_patch(Polygon(corners(P0(l['x'], l['z']), P0(l['ux'], l['uz']), P0(l['fx'], l['fz']), l['w'], l['d']), color=l['col'], alpha=.9 if l['kind'] != 'back' else .5))
a.scatter([l['x'] for l in lamps], [l['z'] for l in lamps], s=6, c='orange'); a.plot(*net.circ.T, 'c-', lw=.6); [a.plot([h['a'][0], h['b'][0]], [h['a'][1], h['b'][1]], 'y-', lw=.8) for h in hang]
for t, c in (('fir_a', 'g'), ('fir_b', 'g'), ('birch_a', 'm'), ('pile_a', 'w')): q = np.array(props.get(t, [[0]*6]), object); a.scatter(q[:, 0].astype(float), q[:, 2].astype(float), s=5, c=c)
plt.tight_layout(); plt.savefig('/private/tmp/claude-501/s/903620751922/scratchpad/nordhavn/layout.png', dpi=80)
