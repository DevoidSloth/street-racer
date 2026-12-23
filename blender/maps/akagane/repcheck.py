"""Repetition check. python3 repcheck.py [--before]
Camera every 25 m along the lap, both directions, 66 deg fov, 120 m. Counts pairs of items in view that a player could recognise as the same thing.
Signature: buildings (whole trait set), written fronts (text cell), props (variant + tint + size step), trees (species mesh + size step + yaw step + warp seed cell + hue step)."""
import json, sys, collections, numpy as np
from layout import *; from pack import load
before = '--before' in sys.argv; it = json.load(open(W+'items.json')); PL = load(OUT+'plants.bin'); GEN = {'chevR', 'chevL', 'hairL', 'hairR', 'curve', 'rock', 'deer', 'slip', 'snow', 'lamp', 'mirror', 'pole'}      # contract: road signs and lamps may recur
gh = lambda p, k: np.floor(((np.sin(p[:, 0]*12.9898+p[:, 1]*78.233+k)*43758.5453) % 1)*4).astype(int)
X = []; S_ = []; K = []; Hh = []
for a in it:
    if a['type'] == 'inn':
        X.append((a['x'], a['z'])); S_.append('inn:'+('/'.join(map(str, a['sig'].values())) if not before else a['sig']['roof'])); K.append('building'); Hh.append(a['r'])
        for t, c in a.get('front', []): X.append((a['x'], a['z'])); S_.append(f'text:{t}{c}' if not before else f'text:{t}{c%6}'); K.append('text'); Hh.append(a['r'])
    elif a['type'] in GEN: continue
    else: X.append((a['x'], a['z'])); K.append('prop'); Hh.append(a['r']); S_.append(a['variant'] if before else f"{a['variant']}|{a['scale']}|{a['tint']}|{int(a['yaw']*4)}")
for n, e in PL.items():
    if not n.endswith('.i') or n[:-2].rstrip('0123456789') in ('far', 'grass', 'grassB', 'fern', 'fernB', 'sasa', 'susuki', 'susukiB', 'bush', 'bushB', 'bushG', 'pile', 'stone', 'twig'): continue
    q = e['i']; p = q[:, [0, 2]]; base = n[:-2]
    if before: base = base.replace('mapleD', 'mapleA').replace('mapleE', 'mapleC').replace('beechB', 'beech').replace('birchB', 'birch').replace('sugiD', 'sugiA').replace('sugiE', 'sugiB')
    yw = np.floor(q[:, 4]/(2*np.pi)*8).astype(int) % 8; sc = np.round(q[:, 3]/.12).astype(int); hu = np.floor(q[:, 5]*3).astype(int); w = [gh(p, k) for k in range(4)]
    for i in range(len(p)): X.append(tuple(p[i])); K.append('tree'); Hh.append(3.); S_.append(f'{base}|{yw[i]}|{sc[i]}|{hu[i]}' + ('' if before else f'|{w[0][i]}{w[1][i]}{w[2][i]}{w[3][i]}'))
X = np.array(X); K = np.array(K); S_ = np.array(S_); u, code = np.unique(S_, return_inverse=True); res = []; tot = collections.Counter(); worst = collections.Counter(); views = 0; seen = collections.Counter()
for i in range(0, R.n, 25):
    for sg in (1, -1):
        d = X-R.C[i]; f = R.T[i]*sg; a = d@f; l = np.hypot(*d.T); m = np.nonzero((l < 120) & (l > 4) & (a > l*np.cos(np.radians(40))))[0]; views += 1
        # keep what is not buried in the woods: trees within 45 m of the camera or first rows along the road
        m = m[(K[m] != 'tree') | (l[m] < 60)]; c, n = np.unique(code[m], return_counts=True); dup = n > 1; pairs = int((n*(n-1)//2).sum()); kinds = collections.Counter()
        for q, k in zip(c[dup], n[dup]): kinds[S_[np.nonzero(code == q)[0][0]].split('|')[0]] += int(k*(k-1)//2); worst[u[q]] += 1
        for k in ('building', 'text', 'prop', 'tree'): mm = m[K[m] == k]; seen[k] += len(mm); cc = np.unique(code[mm], return_counts=True)[1]; tot[k] += int((cc*(cc-1)//2).sum())
        res.append((pairs, i, sg, len(m), dict(kinds.most_common(3))))
res.sort(key=lambda r: -r[0]); print('BEFORE' if before else 'AFTER', 'views', views, 'items per view', round(sum(seen.values())/views, 1), 'repeated pairs per view', {k: round(tot[k]/views, 2) for k in seen}, 'views with any repeat', sum(r[0] > 0 for r in res)); print('worst', res[:4]); print('offenders', worst.most_common(6))

T = [(n[:-2], e['i'][:, [0, 2]]) for n, e in PL.items() if n.endswith('.i') and n[:-2].rstrip('0123456789') not in ('far', 'grass', 'grassB', 'fern', 'fernB', 'sasa', 'susuki', 'susukiB', 'bush', 'bushB', 'bushG', 'pile', 'stone', 'twig')]; P_ = np.concatenate([p for n, p in T]); N_ = np.concatenate([[n]*len(p) for n, p in T]); o = []
for i in range(0, R.n, 25): d = P_-R.C[i]; l = np.hypot(*d.T); m = (l < 60) & (d@R.T[i] > l*.766); o.append((m.sum(), len(set(N_[m])), np.unique(N_[m], return_counts=True)[1].max() if m.any() else 0))
print('trees within 60 m in view', np.mean(o, 0)[0].round(1), 'distinct base meshes', np.mean(o, 0)[1].round(1), 'most of one mesh', np.mean(o, 0)[2].round(1), 'species', len(T))
