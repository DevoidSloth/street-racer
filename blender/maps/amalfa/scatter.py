"""Stage 7 (CPU): planting, street furniture, boats, beach, lights -> work/i_scatter.json, public lights in map.json"""
import numpy as np, json, contourpy
from scipy.spatial import cKDTree
import layout as L, lots as LT
from layout import C, R, T, S, N, STEP, K, ML, MR, near, poly_sd, drive_sd, PLAZAS
from terrain import H, GAL, TER, T0, T1, SL, NO, LANDSD, STEPF, RI2
rng = np.random.default_rng(17); INST = {}; LIGHTS = json.load(open(L.WORK+'/lights_a.json')); LT2 = json.load(open(L.WORK+'/lots2.json')); OUT = L.HERE+'/../../../public/assets/maps/amalfa/'
def JIT(t): c = np.array([t >> 16 & 255, t >> 8 & 255, t & 255])*rng.uniform(.78, 1.15)+rng.normal(0, 16, 3); c = np.clip(c, 0, 255).astype(int); return int(c[0]*65536+c[1]*256+c[2])
def POT(): return [0xc0714a, 0xb8653f, 0xd08a5c, 0x2f5f86, 0xe8e0cc, 0x4f7a5c, 0xd9b04a, 0x8a4a36][rng.integers(8)]
def put(n, x, y, z, a=None, s=1., tint=0xffffff): (tint := JIT(tint) if n in ('scooter', 'car60', 'van60', 'sedan60', 'spider60', 'bike', 'planter', 'ape', 'parasol', 'beachum', 'stall') else tint); (tint := (POT() if n == 'pot' and tint == 0xffffff else tint)); INST.setdefault(n, []).append([round(float(x), 2), round(float(y), 3), round(float(z), 2), round(float(rng.uniform(0, 6.283) if a is None else a), 3), round(float(s), 3), int(tint) if not isinstance(tint, str) else int(tint.lstrip('#'), 16)])
def light(x, y, z, col='#ffb060', i=2.2, r=10., k='lamp'): LIGHTS.append(dict(x=round(float(x), 2), y=round(float(y), 2), z=round(float(z), 2), color=col, intensity=i, range=r, kind=k))
CENL = np.array([LT.rect(l).mean(0) for l in LT.lots]); LTR = cKDTree(CENL)
def clear(q, m=.6, road=1.2):
    q = np.asarray(q, float).reshape(-1, 2); ok = (drive_sd(q[:, 0], q[:, 1]) < -road) & (poly_sd(LT.LAND, q[:, 0], q[:, 1]) > 1.)
    for i in np.flatnonzero(ok):
        for j in LTR.query_ball_point(q[i], 26):
            l = LT.lots[j]; n = np.array([np.cos(l['a']), np.sin(l['a'])]); d = q[i]-[l['x'], l['z']]; a, b = d@n, d@np.array([-n[1], n[0]])
            if -l['d']-m < a < m and abs(b) < l['w']/2+m: ok[i] = False; break
    return ok
TK = {}
def spaced(q, r, key='t'):
    old = TK.setdefault(key, []); out = []
    for p in q:
        if all((p[0]-o[0])**2+(p[1]-o[1])**2 > r*r for o in old[-4000:]): old.append(p); out.append(p)
    return np.array(out).reshape(-1, 2)
def rnd(P, n): lo, hi = P.min(0), P.max(0); q = rng.uniform(lo, hi, (n*3, 2)); return q[poly_sd(P, q[:, 0], q[:, 1]) > 0][:n]
def slope(q): i = np.clip(np.round(q+479.5).astype(int), 0, 959); return SL[i[:, 1], i[:, 0]]
def pt(s, o): k = int(s/STEP) % N; return C[k, 0]+R[k, 0]*o, C[k, 2], C[k, 1]+R[k, 1]*o
# ---- umbrella pines: hand placed where they frame the sea, then loose groves
hand = [(-218,214),(-206,216),(-254,216),(-268,206),(-292,190),(-316,150),(-322,128),(-325,40),(-318,20),(-330,86),(-309,-26),(-286,-80),(-322,-200),(-318,-222),(-262,176),(-240,176),(-214,178),(-120,146),(-138,146),(-250,-236),(-232,-232),(-238,-206),(-276,-222),(-150,-88),(-138,-142),(-118,-96),(280,-122),(286,-108),(272,-98),(326,-120),(322,-90),(284,46),(276,62),(258,50),(328,58),(324,30),(230,138),(240,120)]
q = np.array(hand, float); q = q[clear(q, 1.6, 2.)]; q = spaced(q, 5.); E = np.array([(-290,150),(-290,-190),(-215,-230),(-215,-60),(-120,60),(-120,150)], float); g = rnd(E, 900); g = g[(NO[np.round(g[:, 1]+479).astype(int), np.round(g[:, 0]+479).astype(int)] > .15) & (slope(g) < .7)]; g = g[clear(g, 2.2, 2.5)]; g = spaced(g, 7.5)[:60]
for x, z in np.r_[q, g]: put('pine%d' % rng.integers(1, 6), x, H(x, z)-.15, z, s=rng.uniform(.82, 1.12))
# ---- cypresses: lines on the ridges and beside villas
cy = []
for s in np.arange(1545, 1720, 5.5): k = int(s/STEP) % N; sd = -np.sign(K[k]); cy.append(pt(s, sd*(C[k, 3]/2+3.6))[::2])
for s in np.arange(1010, 1140, 9): cy.append(pt(s, -(C[int(s/STEP), 3]/2+9))[::2])
for l in LT2:
    if l.get('zone') in (2, 3, 4, 5, 0) and rng.random() < .30: a = l['a']+np.pi/2; n = np.array([np.cos(l['a']), np.sin(l['a'])]); t = np.array([-n[1], n[0]]); [cy.append(np.array([l['x'], l['z']])+t*(l['w']/2+1.5)*sg-n*rng.uniform(0, l['d'])) for sg in ((1,) if rng.random() < .6 else (1, -1))]
cy = np.array(cy); cy = cy[clear(cy, .7, 1.2)]; cy = spaced(cy, 2.6)
for x, z in cy: put('cyp%d' % rng.integers(1, 6), x, H(x, z)-.2, z, s=rng.uniform(.72, 1.12))
# ---- lemon and olive terraces: rows on the treads
for ti, (P, st) in enumerate(TER):
    if ti < 3: continue
    ax = np.arange(960)-479.5; cg = contourpy.contour_generator(ax, ax, T0)
    for lv in np.arange(0, 60, st)+st*.42:
        for ln in cg.lines(lv):
            l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ln, axis=0), axis=1))]; u = np.arange(rng.uniform(0, 3), l[-1], 3.7); qq = np.stack([np.interp(u, l, ln[:, 0]), np.interp(u, l, ln[:, 1])], 1)+rng.normal(0, .25, (len(u), 2)); qq = qq[poly_sd(P, qq[:, 0], qq[:, 1]) > 0]
            if not len(qq): continue
            qq = qq[clear(qq, 1.3, 1.6)]; qq = spaced(qq, 2.7)
            for x, z in qq:
                if rng.random() < .10: continue
                k = ('lemon' if ti in (3, 4) or z > 60 else 'olive')+['', '2', '3'][rng.integers(3)]; put(k, x, H(x, z)-.05, z, s=rng.uniform(.8, 1.15))
# ---- macchia and dry grass
W = np.array([(-420,-460),(-420,-300),(-360,60),(-355,240),(-60,240),(-60,150),(330,170),(470,120),(470,-460)], float); g = rng.uniform(-478, 478, (60000, 2)); i = np.clip(np.round(g+479.5).astype(int), 0, 959); dn = np.abs(near(g[:, 0], g[:, 1])[0]); hh = T1[i[:, 1], i[:, 0]]; cl = NO[i[:, 1], i[:, 0]]*.5+rng.normal(0, .5, len(g)); keep = (LANDSD[i[:, 1], i[:, 0]] > 3) & (hh > 3.2) & (cl > .0+.55*(dn > 110)) & (rng.random(len(g)) < np.clip(1.25-dn/190, .22, 1)); g = g[keep]; g = g[clear(g, .8, 1.0)]; g = spaced(g, 1.6, 'm')[:9500]
for x, z in g: far = abs(near(np.array([x]), np.array([z]))[0][0]) > 90; put('mac3' if far or rng.random() < .22 else ['mac1', 'mac2', 'mac4', 'mac5', 'broom', 'mac1'][rng.integers(6)], x, H(x, z)-.12, z, s=rng.uniform(.65, 1.35)*(1.55 if far else 1), tint=[0xffffff, 0xf0e8d0, 0xe2ecd2, 0xffe9c8][rng.integers(4)])
gr = []
for s in np.arange(0, L.LEN, .9): k = int(s/STEP); [gr.append(pt(s, sg*(C[k, 3]/2+(MR if sg > 0 else ML)[k]+rng.uniform(.7, 4.5)))[::2]) for sg in (1, -1)]
gr = np.array(gr); gr = gr[clear(gr, .4, .4)]
for x, z in gr: 
    if rng.random() < .55: put('grass', x, H(x, z)-.03, z, s=rng.uniform(.6, 1.3))
# little weeds in the gutter where cars never go
for s in np.arange(0, L.LEN, 2.6):
    k = int(s/STEP); sg = rng.choice([-1, 1]); m = (MR if sg > 0 else ML)[k]; x, y, z = pt(s, sg*(C[k, 3]/2+m-.06))
    if max(poly_sd(P, x, z) for _, P, _ in PLAZAS) < -1 and rng.random() < .7: put('grass', x, y+.02, z, s=rng.uniform(.22, .5))
# ---- climbers
for s in np.arange(6, L.LEN, 7.):
    k = int(s/STEP); 
    for sg in (1, -1):
        m = (MR if sg > 0 else ML)[k]; x, y, z = pt(s, sg*(C[k, 3]/2+m)); 
        if max(poly_sd(P, x, z) for _, P, _ in PLAZAS) > -2 or GAL[0]-4 < s < GAL[1]+4: continue
        xo, _, zo = pt(s, sg*(C[k, 3]/2+m+.5)); rise = H(xo, zo)-y; top = min(max(.82, rise+.4), 4.4); inhouse = not clear([(xo+R[k, 0]*sg*1.2, zo+R[k, 1]*sg*1.2)], .1, .3)[0]; a = np.arctan2(-R[k, 0]*sg, -R[k, 1]*sg); r = rng.random()
        if inhouse: continue
        if rise > 1.6 and r < .5: put(['bougd', 'ivyd', 'bougd2', 'capd'][rng.integers(4)], x, y+top, z, a, rng.uniform(.8, 1.2))
        elif rise <= 1.6 and r < .16: put(['capd', 'bougd', 'ivyd'][rng.integers(3)], x, y+top, z, a, rng.uniform(.38, .5))
        elif r > .93: put('agave', x+R[k, 0]*sg*1.6, H(x+R[k, 0]*sg*1.6, z+R[k, 1]*sg*1.6), z+R[k, 1]*sg*1.6, s=rng.uniform(.7, 1.5))
for l in LT2:
    if l['kind'] != 'house' or 'y1' not in l: continue
    n = np.array([np.cos(l['a']), np.sin(l['a'])]); t = np.array([-n[1], n[0]]); a = np.arctan2(n[0], n[1]); p = np.array([l['x'], l['z']])
    if rng.random() < (.34 if l.get('street') else .16): u = rng.choice([-1, 1])*(l['w']/2-1.25); q = p+t*u+n*.02; put('bougd2' if rng.random() < .75 else 'ivyd', q[0], min(l['y1'], l['y']+rng.uniform(5.0, 7.2)), q[1], a, rng.uniform(.85, 1.25))
    if not l.get('street') and l.get('zone') in (0, 1) and rng.random() < .35: q = p+n*rng.uniform(1.2, 2.2)+t*rng.uniform(-.4, .4)*l['w']; put(['bougb', 'lav', 'mac1', 'lemonpot'][rng.integers(4)], q[0], H(q[0], q[1]), q[1]) if clear([q], .3, .5)[0] else None
for s in np.arange(3, L.LEN, 3.3):
    k = int(s/STEP)
    for sg in (1, -1):
        m = (MR if sg > 0 else ML)[k]; x, y, z = pt(s, sg*(C[k, 3]/2+m+.35)); xo, _, zo = pt(s, sg*(C[k, 3]/2+m+.6)); rise = H(xo, zo)-y
        if rise > 6.5 and rng.random() < .75 and max(poly_sd(P, x, z) for _, P, _ in PLAZAS) < -2: put(['mac1', 'mac2', 'capd', 'mac4', 'ivyd', 'lav'][rng.integers(6)], x, y+4.55, z, np.arctan2(-R[k, 0]*sg, -R[k, 1]*sg), rng.uniform(.5, 1.05))
# ---- furniture on the squares
FAB = [0xc8553d, 0x2f6f73, 0xd9a441, 0xe9dcc0, 0xf2ede0]
for n, x, z, a, r in LT.FURN:
    y = 50. if z < 0 else 3.
    if n == 'cafe': put('parasol', x, y, z, a, tint=FAB[2] if z < 0 else FAB[1]); put('tableset', x+.25, y, z+.1, a, .95)
    elif n == 'stall': put('stall', x, y, z, a, tint=FAB[rng.integers(3)])
    else: put(n, x, y, z, a, tint=[0xd8c49a, 0x9fc3c0, 0xc8452f, 0xf0e6d0][rng.integers(4)] if n in ('car60', 'ape', 'van60', 'sedan60', 'spider60', 'bike', 'scooter') else 0xffffff)
    if n == 'lamp': light(x, y+4.2, z, i=3., r=13)
for x in np.arange(-62, 196, 16.): put('lamp', x, 3., 213.2, 0); light(x, 7.2, 213.2, i=2.6, r=12)
for x in np.arange(-58, 192, 7.3): r = rng.random(); r < .7 and put('nets' if r < .4 else 'crates' if r < .7 else 'buoy', x+rng.uniform(-1, 1), 3. if r < .7 else 3.2, 212.95, s=.85 if r < .7 else .8, tint=(0xe0662c if r >= .7 else [0x3f7f7a, 0xb3733a, 0x6a7f4a, 0xa8493a, 0x5a6f8a, 0xc9b27a, 0x4a4f4c][rng.integers(7)]))
# ---- roadside
for a, b in L.TOWN:
    for i, s in enumerate(np.arange(a+6, b-4, 23.)): k = int(s/STEP); sg = 1 if i % 2 else -1; m = (MR if sg > 0 else ML)[k]; x, y, z = pt(s, sg*(C[k, 3]/2+m-.24)); put('lamp', x, y+.14, z, 0, .92); light(x, y+4, z, i=2.8, r=12)
    for s in np.arange(a+3, b-3, 4.6):
        k = int(s/STEP); sg = rng.choice([-1, 1]); m = (MR if sg > 0 else ML)[k]; r = rng.random(); hd = np.arctan2(-T[k, 1], T[k, 0]); x, y, z = pt(s, sg*(C[k, 3]/2+m-.42))
        if r < .20: put('scooter', x, y+.14, z, hd+rng.normal(0, .08)+(np.pi if rng.random() < .5 else 0), tint=[0x9fc3c0, 0xd8432c, 0xf0e2c0, 0x3f5f7a, 0xe8b23a][rng.integers(5)])
        elif r < .50: put('lemonpot' if r < .30 else 'pot', *pt(s, sg*(C[k, 3]/2+m-.25))[:1], y+.14, pt(s, sg*(C[k, 3]/2+m-.25))[2], s=rng.uniform(.7, 1.0)); r < .5 and r >= .30 and put('lav' if r < .4 else 'mac2', pt(s, sg*(C[k, 3]/2+m-.25))[0], y+.44, pt(s, sg*(C[k, 3]/2+m-.25))[2], s=.42)
for s in np.r_[np.arange(300, 680, 46.), np.arange(820, 1000, 46.), np.arange(1520, 1860, 48.), np.arange(2440, 2690, 46.)]: k = int(s/STEP); x, y, z = pt(s, C[k, 3]/2+MR[k]+.75); put('lamp2', x, y+.2, z, np.arctan2(-R[k, 0], -R[k, 1])); x2, _, z2 = pt(s, C[k, 3]/2-.6); light(x2, y+5.2, z2, i=2.8, r=13)
for s in np.arange(0, L.LEN, 5.5):
    k = int(s/STEP)
    if abs(K[k]) > 1/27 and not any(a-10 < s < b for a, b in L.TOWN) and max(poly_sd(P, *C[k, :2]) for _, P, _ in PLAZAS) < -6: sg = -np.sign(K[k]); m = (MR if sg > 0 else ML)[k]; x, y, z = pt(s, sg*(C[k, 3]/2+m+.72)); put('chevron', x, y+.32, z, np.arctan2(-T[k, 0]*.55-R[k, 0]*sg*.8, -T[k, 1]*.55-R[k, 1]*sg*.8))
for s in (985, 1665, 2112, 1235-200): k = int(s/STEP); sg = -np.sign(K[k]) or 1; x, y, z = pt(s, sg*(C[k, 3]/2+(MR if sg > 0 else ML)[k]+.8)); put('mirror', x, y+.3, z, np.arctan2(-R[k, 0]*sg, -R[k, 1]*sg))
# ---- beach club under the corniche
for row in range(3):
    for i, x in enumerate(np.arange(-182, -84, 3.6)): z = 203.5+row*3.7+1.2*np.sin(x/14); y = H(x, z); (put('beachum', x, y-.05, z, 0, tint=[0xe07a2a, 0x2f7f7a, 0xe07a2a][row]), put('sunbed', x+.85, y, z+.3, 0, tint=0xf4e7cc), put('sunbed', x-.85, y, z+.3, 0, tint=0xf4e7cc)) if .25 < y < 4 and clear([(x, z)], 0, .6)[0] else None
for x in (-80, -76.5, -73): put('gozzo', x, H(x, 208)+.22, 208, np.pi/2+rng.normal(0, .1), tint=[0x2f6f9a, 0xd8432c, 0xf0e2c0][int(-x) % 3])
# ---- boats: stern lines to the quay, yachts on the mole, the rest swinging in the bay
BT = [0x2b6c9c, 0xf4efe2, 0xc8402e, 0x2f8a7a, 0xe8b53a, 0x9ec6cf, 0xf4efe2, 0x35506e]
for x in np.arange(-58, 176, 3.9):
    if rng.random() < .82: b = 'gozzo' if rng.random() < .62 else 'gozzo2'; put(b, x+rng.normal(0, .25), .0, 219.2+(1.0 if b == 'gozzo2' else 0)+rng.uniform(-.2, .5), np.pi/2+rng.normal(0, .06), tint=BT[rng.integers(8)])
mp = np.array([(203,236),(204,262),(192,282),(168,295),(138,300.5)], float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mp, axis=0), axis=1))]
for u in np.arange(3, s[-1], 5.2): x, z = np.interp(u, s, mp[:, 0]), np.interp(u, s, mp[:, 1]); d = np.array([np.interp(u+.5, s, mp[:, 0])-x, np.interp(u+.5, s, mp[:, 1])-z]); n = np.array([-d[1], d[0]]); n /= np.linalg.norm(n)+1e-9; n = n if n@(np.array([110, 250])-[x, z]) > 0 else -n; put('sail', x+n[0]*5.2, 0, z+n[1]*5.2, np.arctan2(-n[1], n[0])+rng.normal(0, .03), rng.uniform(.8, 1.08), BT[rng.integers(8)])
b = []
for _ in range(400):
    x, z = rng.uniform(-130, 175), rng.uniform(236, 345)
    if len(b) < 34 and np.linalg.norm((np.array([x, z])-[60, 285])/[1.5, 1.]) < 95 and all(np.hypot(x-p, z-q) > 14 for p, q in b) and not (z > 292 and x > 90) and x < 178: b.append((x, z)); r = rng.random(); k = 'sail' if r < .34 else 'gozzo2' if r < .7 else 'gozzo'; put(k, x, 0, z, 2.75+rng.normal(0, .16), rng.uniform(.85, 1.1), BT[rng.integers(8)]); put('buoy', x+5.5*np.cos(2.75)*1.3, .05, z-5.5*np.sin(2.75)*1.3, tint=0xe0662c)
for x, z in ((-240, 285), (-330, 260), (-300, 330), (20, 420), (-140, 390), (-460, 180), (-520, 60), (-700, 300)): put('sail', x, 0, z, 2.75+rng.normal(0, .3), 1.1, 0xf4efe2)
hs = json.load(open(L.WORK+'/i_houses.json'))
# ==== second pass, own random stream: street life, courts between the houses, plants on the ledges
rng = np.random.default_rng(2024); town = lambda s, pad=0: any(a+pad < s < b-pad for a, b in L.TOWN); CARC = [0x9fc3c0, 0xd8432c, 0xf0e2c0, 0x3f5f7a, 0xe8b23a, 0x6f8a5a, 0xc98a6a, 0x2f3f4a, 0xe9e6dc]; BOX = [0xb8704a, 0xc9b896, 0x9a5a3c, 0xd8ccb2, 0x8a8a78, 0xa87a58]; FUR = [0x2a2624, 0xb8743a, 0xe9e2d4, 0x8a8278, 0x5a4636, 0xd8b88a]; ids = json.load(open(L.WORK+'/shop_ids.json')); ONW = []
def side(x, z, r=.9):
    if any((x-a)**2+(z-b)**2 < r*r for a, b in ONW): return False
    ONW.append((x, z)); return True
for k in ('scooter', 'pot', 'lemonpot', 'lamp'): ONW += [(e[0], e[2]) for e in INST.get(k, [])]
BYT = {**{i: ('crates', 'crates') for i in (6, 7, 0, 1)}, 8: ('fishbox', 'fishbox'), 9: ('fishbox', 'crates'), **{i: ('rack', 'board') for i in (23, 24, 34, 35, 10, 11)}, **{i: ('board', 'barrel') for i in (14, 15, 16, 46, 47, 48, 49, 31)}, **{i: ('barrel', 'crates') for i in (50, 51, 29, 30, 36, 37)}, **{i: ('planter', 'pot') for i in (57, 65, 32, 33)}, **{i: ('rack', 'pot') for i in (25, 26, 54, 64, 40, 41, 66, 67)}, 55: ('board', 'bike'), 56: ('board', 'planter')}
SILL = {**{i: 'D' for i in (0, 1, 2, 3)}, **{i: 'E' for i in (4, 5, 27, 28, 50, 51)}, **{i: 'C' for i in (6, 7)}, **{i: 'AB'[i % 2] for i in (29, 30, 36, 37, 46, 47, 48, 49, 31)}, **{i: 'F' for i in (57, 65, 17, 32, 33, 38, 56)}, **{i: 'G' for i in (10, 11, 23, 24)}}
for e, i in zip(hs.get('shop', []), ids):
    if i in SILL: INST.setdefault('sill'+SILL[i], []).append([*e[:5], int(e[5])])
    n = np.array([np.sin(e[3]), np.cos(e[3])]); t = np.array([n[1], -n[0]]); it = BYT.get(i, ('planter', 'pot'))
    for sg, k in zip((-1, 1), it):
        if rng.random() < .22: continue
        x, z = np.array([e[0], e[2]])+n*(.40 if k not in ('board',) else .5)+t*sg*rng.uniform(1.42, 1.62); infr = [l for l in LT2 if abs(l['x']-x) < 9 and abs(l['z']-z) < 9]
        if not side(x, z, .75): continue
        put(k, x, e[1]+.01, z, e[3]+(rng.normal(0, .12) if k != 'bike' else np.pi/2*0+rng.normal(0, .05)), rng.uniform(.88, 1.1)*(.78 if k == 'planter' else 1), BOX[rng.integers(6)] if k == 'planter' else POT() if k == 'pot' else CARC[rng.integers(9)] if k == 'bike' else 0xffffff); k == 'planter' and put(['lav', 'mac2', 'lemonpot', 'mac4'][rng.integers(4)], x, e[1]+.30, z, s=.45)
for a, b in L.TOWN: # along the walls of both sides
    for s in np.arange(a+4, b-4, 3.1):
        k = int(s/STEP); sg = rng.choice([-1, 1]); m = (MR if sg > 0 else ML)[k]; hd = np.arctan2(-T[k, 1], T[k, 0]); r = rng.random(); x, y, z = pt(s, sg*(C[k, 3]/2+m-.36)); f = np.arctan2(-R[k, 0]*sg, -R[k, 1]*sg)
        if r > .52 or not side(x, z, 1.25): continue
        if r < .10: put('bike', x, y+.14, z, hd+(np.pi if rng.random() < .5 else 0)+rng.normal(0, .05), 1., CARC[rng.integers(9)])
        elif r < .17: put('cat', x, y+.14, z, rng.uniform(0, 6.28), rng.uniform(.9, 1.1), FUR[rng.integers(6)])
        elif r < .24: put('barrel', x, y+.14, z, None, rng.uniform(.75, 1.05)); rng.random() < .5 and put('lav' if rng.random() < .5 else 'mac2', x, y+.90, z, s=.42)
        elif r < .34: put('planter', x, y+.14, z, f, rng.uniform(.7, .85), BOX[rng.integers(6)]); put(['lav', 'mac2', 'mac4', 'lemonpot'][rng.integers(4)], x, y+.44, z, s=rng.uniform(.42, .55))
        elif r < .40: put('crates', x, y+.14, z, f, rng.uniform(.8, 1.))
        elif r < .46: put('catl', x, y+.14, z, rng.uniform(0, 6.28), rng.uniform(.9, 1.1), FUR[rng.integers(6)])
        else: put('pot', x, y+.14, z, None, rng.uniform(.8, 1.4)); put(['agave', 'mac2', 'lav'][rng.integers(3)], x, y+.48, z, s=rng.uniform(.35, .55))
    for s in np.arange(a+9, b-6, 17.): k = int(s/STEP); sg = rng.choice([-1, 1]); m = (MR if sg > 0 else ML)[k]; x, y, z = pt(s+rng.uniform(-3, 3), sg*(C[k, 3]/2+m*.5)); put('manhole', x, y+.142, z)
for s in np.arange(14, L.LEN, 23.): # drains in the gutter, patches where somebody dug at the kerb
    k = int((s+rng.uniform(-5, 5))/STEP) % N; sg = rng.choice([-1, 1]); hd = np.arctan2(-T[k, 1], T[k, 0]); x, y, z = pt(k*STEP, sg*(C[k, 3]/2-.02)); put('drain', x, float(L.drive_h(np.array([x]), np.array([z]))[0])+.004, z, hd)
    if rng.random() < .62: k = int((s+rng.uniform(4, 14))/STEP) % N; hd = np.arctan2(-T[k, 1], T[k, 0]); x, y, z = pt(k*STEP, rng.choice([-1, 1])*(C[k, 3]/2-rng.uniform(.65, .95))); put('patch%d' % rng.integers(1, 4), x, float(L.drive_h(np.array([x]), np.array([z]))[0])+.003, z, hd+(np.pi if rng.random() < .5 else 0), rng.uniform(.7, 1.05))
for x in np.arange(-54, 190, 5.1): # working quay
    r = rng.random()
    if r < .55 and side(x, 213., 1.2): put('fishbox' if r < .22 else 'barrel' if r < .28 else 'nets' if r < .42 else 'cat' if r < .49 else 'catl', x, 3.02, 212.9, None, .95, FUR[rng.integers(6)] if .42 <= r else [0x3f7f7a, 0xb3733a, 0xc9b27a][rng.integers(3)] if r > .28 else 0xffffff)
for s in np.arange(20, L.LEN, 41.): # a cat on the parapet now and then
    k = int(s/STEP); sg = rng.choice([-1, 1]); m = (MR if sg > 0 else ML)[k]; xo, _, zo = pt(s, sg*(C[k, 3]/2+m+.5))
    if not town(s) and max(poly_sd(P, xo, zo) for _, P, _ in PLAZAS) < -3 and H(xo, zo)-C[k, 2] < .3 and not GAL[0]-5 < s < GAL[1]+5: x, y, z = pt(s, sg*(C[k, 3]/2+m+.2)); put('catl' if rng.random() < .6 else 'cat', x, y+.83, z, None, 1., FUR[rng.integers(6)])
# courts, lanes and kitchen gardens in what is left between the houses
OBS = cKDTree(np.array(ONW)); cnt = 0
for zi, cnt_, mk in ((0, 5200, 520), (1, 6500, 620), (2, 6000, 420)):
    q = rnd(LT.ZONES[zi][0], cnt_); q = q[clear(q, .75, 1.6)]; q = spaced(q, 1.75, 'court')[:mk]
    for x, z in q:
        r = rng.random(); y = H(x, z); fl = max(abs(H(x+.9, z)-y), abs(H(x-.9, z)-y), abs(H(x, z+.9)-y), abs(H(x, z-.9)-y)); wide = clear([(x, z)], 1.7, 2.4)[0]; j = LTR.query([x, z])[1]; al = np.pi/2-LT.lots[j]['a']
        if wide and fl < .5 and r < .16: put('pergola', x, y-.05, z, al, rng.uniform(.75, 1.)); put('bougb' if rng.random() < .5 else 'ivyd', x, y+2.1, z, al, .7)
        elif wide and r < .42: put(['lemon', 'lemon2', 'lemon3', 'olive', 'olive2', 'cyp5', 'cyp2'][rng.integers(7)], x, y-.08, z, s=rng.uniform(.7, 1.05))
        elif r < .50 and fl < .4: put('laundryr', x, y, z, al, rng.uniform(.6, .9)) if wide else put('tank', x, y-.02, z, None, rng.uniform(.8, 1.1), [0xd8d2c4, 0x8fa6b0, 0xb8b09a][rng.integers(3)])
        elif r < .56: put('barrel' if rng.random() < .5 else 'crates', x, y, z)
        elif r < .66: put('lemonpot', x, y, z, s=rng.uniform(.8, 1.2)); put('pot', x+.5, H(x+.5, z), z+.2, s=rng.uniform(.8, 1.3))
        elif r < .74: put('bougb', x, y-.1, z, s=rng.uniform(.6, 1.))
        else: put(['mac1', 'mac2', 'mac4', 'mac5', 'lav', 'agave', 'broom'][rng.integers(7)], x, y-.08, z, s=rng.uniform(.55, 1.))
for x, y, z, a in json.load(open(L.WORK+'/ledge.json')): put(['capd', 'mac2', 'mac4', 'ivyd', 'agave', 'broom', 'grass', 'mac1'][rng.integers(8)], x, y, z, a, rng.uniform(.4, .85))
for _ in range(9000): # tufts and shrubs on the steps of the big crags
    x, z = rng.uniform(-330, 330), rng.uniform(-430, 60); i, j = int(z+479.5), int(x+479.5)
    if SL[i, j] > .55 and T1[i, j] > 12 and LANDSD[i, j] > 4 and clear([(x, z)], 1., 1.8)[0]: put(['mac3', 'mac5', 'mac4', 'broom', 'mac1'][rng.integers(5)], x, H(x, z)-.18, z, s=rng.uniform(.5, 1.25)*(1.3 if abs(near(np.array([x]), np.array([z]))[0][0]) > 90 else 1))
rd = cKDTree(C[:, :2])
for k, col, i, r, dy in (('walllamp', '#ffb060', 1.7, 7, 0), ('lantern', '#ffb060', 1.7, 7, -.5), ('shopglow', '#ffc880', 1.8, 8, 1.4), ('shop', '#ffcf90', 1.5, 7, 1.5)):
    for e in hs.get(k, []):
        if rd.query([e[0], e[2]])[0] < 26 or drive_sd(np.array([e[0]]), np.array([e[2]]))[0] > -4: light(e[0]+np.sin(e[3])*.9, e[1]+dy, e[2]+np.cos(e[3])*.9, col, i, r, 'shop' if 'shop' in k else 'lamp')
json.dump(INST, open(L.WORK+'/i_scatter.json', 'w')); j = json.load(open(L.WORK+'/map_base.json')); j['lights'] = LIGHTS
from shots import SHOTS; j['shots'] = SHOTS; json.dump(j, open(OUT+'map.json', 'w'), separators=(',', ':')); print({k: len(a) for k, a in INST.items()}, len(LIGHTS), 'lights')
