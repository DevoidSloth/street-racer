"""Repetition check: a viewer every 25 m along the circuit, both ways; which things within 120 m and in view look the same?
python3 repeat.py before|after    A signature holds what the eye can tell apart: type, colour, and the state the shader derives from the instance seed.
No occlusion is applied, so the numbers are pessimistic."""
import numpy as np, json, sys, glob, gzip, collections
import layout as L
from layout import C, T, N, STEP
MODE = sys.argv[1]; W = L.WORK+('/before' if MODE == 'before' else ''); OUT = L.HERE+'/../../../public/assets/maps/amalfa/'
SMALL = {'drain', 'manhole', 'chimpot', 'bulb', 'grass', 'walllamp', 'lantern', 'chimtop', 'antenna', 'chevron', 'mirror', 'lamp', 'lamp2', 'ac', 'bell', 'winS', 'sunbed', 'beachum', 'buoy'}  # street furniture and generic hardware the brief exempts, plus things under 1 m
LEAF = set('pine4 pine5 cyp4 cyp5 lemon3 olive3 mac5 broom pine1 pine2 pine3 cyp1 cyp2 cyp3 lemon lemon2 olive olive2 palm mac1 mac2 mac3 mac4 bougb bougd bougd2 ivyd capd lav lemonpot flowers flowerbox agave'.split()); SHUT = set('win winh winc wind wine winT fd fdc fdd'.split())
def hs(p): p = np.float32(p)*np.float32(.1031); p = p-np.floor(p); p = p*(p+np.float32(33.33)); p = p*(p+p); return p-np.floor(p)
def seeds(n, m):
    h = 7
    for c in n: h = (h*31+ord(c)) & 65535
    return ((h*.0137+np.arange(m)*.61803398875) % 1).astype('f4')
import re
VARY = {a: [float(x) for x in b.split(',')] for a, b in re.findall(r'(\w+): \[([-\d., ]+)\]', re.search(r'const VARY = \{(.*?)\};', open(L.HERE+'/../../../src/world/maps/amalfa.js').read()).group(1))}
def sd64(n, m):
    h = 7
    for c in n: h = (h*31+ord(c)) & 65535
    return (h*.0137+np.arange(m)*.61803398875) % 1
def q(v, s): return np.floor(np.asarray(v)/s).astype(int)
P, SG, TY = [], [], []
src = {}
if MODE == 'before':
    for f in sorted(glob.glob(W+'/i_*.json')):
        for k, a in json.load(open(f)).items(): src.setdefault(k, []).extend(a)
else: src = json.loads(gzip.open(OUT+'inst.json.z').read())
for k, a in src.items():
    if k in SMALL: continue
    A = np.array([r[:6] for r in a], float); m = len(A); s = seeds(k, m); t = A[:, 5].astype(int); col = np.stack([t >> 16 & 255, t >> 8 & 255, t & 255], 1); cols = [q(col[:, i], 20) for i in range(3)] if k not in LEAF else [q(col[:, 0], 30)]; sc = [q(A[:, 4], .08)]
    if MODE == 'before': st = [q(A[:, 3] % 6.283, .6)] if k in LEAF or k in ('gozzo', 'gozzo2', 'sail') else []
    elif k in SHUT:
        mm = hs(s*113); ang = []
        for sd in (1, -1): j = hs(s*(59 if sd > 0 else 83)); t_ = np.where(mm < .44, j*.16, np.where(mm < .70, .25+j*1.5, np.where(mm < .80, j*.1 if sd > 0 else 3.1, np.where(mm < .90, .4+j*.7 if sd < 0 else 3.1, 3.1-j*.14*(j > .6))))); ang.append(q(t_, .35))
        st = ang+[q(hs(s*29), .34), q(hs(s*17), .34)]  # shutter leaves, fading, room behind
    elif k in LEAF: st = [q(A[:, 3] % 6.283, .6), q(hs(s*91), .34), q(hs(s*47), .34), q(hs(s*133), .5), q(hs(s*211), .34), q(hs(s*17), .5)]
    elif k in ('gozzo', 'gozzo2', 'sail'): st = [q(A[:, 3] % 6.283, .6), q(hs(s*37), .1), q(hs(s*53), .1), q(hs(s*19), .5)]
    elif k.startswith('laundry'): st = [q(hs(s*61+i*5.9), .1)*(hs(s*97+i*3.17) > .24) for i in range(1, 6)]
    elif k in ('shop', 'shopglow'): st = [q(s, .01)] if MODE == 'before' else [(col[:, 0] & 3)+4*(col[:, 1] & 7)+32*(col[:, 2] & 3)]  # which of the 80 interiors
    else: st = []
    if MODE == 'after':
        if k in VARY and k not in LEAF:
            for c_, am, bn in ((127.1, VARY[k][0], .05), (269.5, VARY[k][1], .05)):
                if am: z = np.sin(sd64(k, m)*c_)*43758.5453; st.append(q(((z-np.floor(z))*2-1)*am, bn))
        if k.startswith('balcony'): st += [q(np.maximum(hs((col[:, 0]*31+col[:, 2]*77)/255.+.3)*1.5-.6, 0), .3)]+[q(hs(s*61+i*5.9), .1)*(hs(s*97+i*3.17) > .74) for i in (10, 11, 12)]
        if k in ('awnS', 'awning', 'parasol', 'stall'): h_ = hs(s*71); st.append(np.where(h_ > .8, 3, np.where(h_ > .62, 2, np.where(h_ > .45, 1, 0))))
    keys = np.stack([np.broadcast_to(x, m) for x in cols+sc+st], 1); P.append(A[:, :3]); SG += [(k, *r) for r in keys.tolist()]; TY += [k]*m
for l in json.load(open(W+'/lots2.json')):
    if l['kind'] != 'house' or 'y1' not in l: continue
    c = np.array(l['col']); f = l.get('fam', []); P.append(np.array([[l['x'], l['y1']-2, l['z']]])); SG.append(('house', *q(c, 14).tolist(), int(l['fl']), int(l['w']//1), l['roof'], *[str(v) for v in f[:3]], *f[4:7])); TY.append('house')
P = np.concatenate(P); ids = {}; S = np.array([ids.setdefault(s, len(ids)) for s in SG]); TY = np.array(TY); inv = list(ids)
from scipy.spatial import cKDTree
tr = cKDTree(P[:, [0, 2]]); worst = collections.Counter(); res = []; pt = collections.defaultdict(lambda: [0, 0])
for i in range(0, N, int(25/STEP)):
    for sg in (1, -1):
        o = C[i, :2]; f = T[i]*sg; j = np.array(tr.query_ball_point(o, 120)); d = P[j][:, [0, 2]]-o; u = d@f; v = np.abs(d@np.array([-f[1], f[0]])); j = j[(u > 4) & (v < u*.84)]; un, cn = np.unique(S[j], return_counts=True); dup = cn > 1; res.append((len(j), int(cn[dup].sum()-dup.sum()), int(cn.max()) if len(cn) else 0, i, sg))
        for a, b in zip(un[dup], cn[dup]): worst[a] = max(worst[a], int(b))
        for k in set(TY[j]): n_ = TY[j] == k; pt[k][0] += int(n_.sum()); pt[k][1] += int(n_.sum()-len(np.unique(S[j][n_])))
R_ = np.array([r[:3] for r in res]); print(f'{MODE}: {len(res)} views, {R_[:, 0].mean():.0f} items in view on average, repeated {R_[:, 1].sum()/R_[:, 0].sum()*100:.1f} %, most copies of one look in a view: {R_[:, 2].max()} (mean of the per-view maximum {R_[:, 2].mean():.1f})')
print('worst offenders:'); [print('  x%d' % n, inv[a]) for a, n in worst.most_common(8)]
print('share repeated by type:', {str(k): f'{b/a*100:.0f}%' for k, (a, b) in sorted(pt.items(), key=lambda e: -e[1][1]/max(1, e[1][0]))[:16]}); print('houses repeated: %d of %d sightings' % tuple(pt['house'][::-1]))
