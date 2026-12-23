"""Repetition check.  Camera every 25 m along the circuit, both directions, 80 deg cone, 120 m, occluded by houses.
 Two houses repeat when they share gable family, storeys, wall material, width class (1.5 m) and a colour closer than dE 7.
 Two props repeat when they share model, size class (8 %) , tint (dE 7) and shape seed (organic models are deformed per instance by the shader).
 usage: check.py place.json [houses.json]   Dormers on one roof (within 13 m) are one row and do not count against each other.  Lamps, bollards, icicles and hoists are generic items and are left out."""
import sys, math, collections
from net import *
PL = json.load(open(sys.argv[1])); L = json.load(open(WORK+'layout.json')); HS = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else None; LOT = np.load(WORK+'raster.npz')['lot']; net = Net()
def lab(h):
    r = np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)]); r = np.where(r > .04045, ((r+.055)/1.055)**2.4, r/12.92); x = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])@r/np.array([.9505, 1, 1.089]); f = np.where(x > .008856, np.cbrt(x), 7.787*x+16/116); return np.array([116*f[1]-16, 500*(f[0]-f[1]), 200*(f[1]-f[2])])
SKIP = {'lantern', 'post1', 'post2', 'post3', 'bollard', 'icicles', 'icicles2', 'hoist', 'd_hoist', 'mark_post', 'mpole', 'hanglamp', 'great_tree', 'statue'} | {t for t in PL['props'] if t[:2] in ('w_', 'd_')}; WARP = set(PL.get('warp', []))
I = []
for l in (list(HS.values()) if HS else L['lots']):
    if l['kind'] == 'back': continue
    h = l; I.append((l['x'], l['z'], ('house', h['gable'], h['fl'], h['wall'], round(h['w']/1.5)), lab(h['col']), l['fx'], l['fz']))
for t, v in PL['props'].items():
    if t in SKIP: continue
    for q in v: I.append((q[0], q[2], (t, round(math.log(q[5])/.08), round(math.log(q[4]/q[5])/.08), round(q[9]*12) if t in WARP else 0), lab(q[7]), 0, 0))
for q in PL.get('orn', []): I.append((q[0], q[1], ('ornament', q[2], round(math.log(q[3])/.08)), lab(q[4]), 0, 0))
for q in PL.get('signs', []): I.append((q[0], q[2], ('sign', q[6]), np.zeros(3), 0, 0))
X = np.array([[i[0], i[1]] for i in I]); C = resample(net.circ, True, 25.); T = tangents(C, True); res = []; tot = collections.Counter(); pairs = 0; seen = 0; worst = {}
def vis(p, q):
    n = max(2, int(np.linalg.norm(q-p)/1.5)); t = np.linspace(0, 1, n)[:, None]; P = p+(q-p)*t; P = P[np.linalg.norm(P-q, axis=1) > 2.5]; k = np.clip(((P+H2)/CELL).astype(int), 0, N-1); return not (LOT[k[:, 1], k[:, 0]] >= 0).any()
for ci, (c, t) in enumerate(zip(C, T)):
    for s in (1, -1):
        d = X-c; r = np.linalg.norm(d, axis=1); k = np.nonzero((r < 120) & (d@(t*s) > r*math.cos(math.radians(40))))[0]; g = collections.defaultdict(list)
        for i in k:
            if I[i][2][0] == 'house' and (I[i][4]*d[i, 0]+I[i][5]*d[i, 1]) > 0: continue
            if vis(c, X[i]): g[I[i][2]].append(i); seen += 1
        n = 0
        for key, v in g.items():
            for a in range(len(v)):
                for b in range(a): 
                    if np.linalg.norm(I[v[a]][3]-I[v[b]][3]) < 7 and not (key[0][:6] == 'dormer' and np.hypot(*(X[v[a]]-X[v[b]])) < 13) and np.hypot(*(X[v[a]]-X[v[b]])) > 1: n += 1; tot[key[0]] += 1; worst[(ci, s)] = worst.get((ci, s), [])+[(key, I[v[a]][:2], I[v[b]][:2])]
        res.append((n, ci, s)); pairs += n
res.sort(reverse=True); print('cameras', len(res), 'visible items/camera %.1f' % (seen/len(res)), 'REPEATED PAIRS total', pairs, 'per camera %.2f' % (pairs/len(res)), 'worst', res[0][0], 'cameras with none', sum(r[0] == 0 for r in res)); print('by type', tot.most_common(12))
for n, ci, s in res[:3]: print('  worst camera', ci*25, 'm dir', s, 'pairs', n, collections.Counter(w[0][0] for w in worst.get((ci, s), [])).most_common(4))
if '-v' in sys.argv: [print(w) for r in res[:4] for w in worst.get((r[1], r[2]), [])[:6]]
