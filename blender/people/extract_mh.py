"""MakeHuman base mesh, rig, weights and morph targets (all CC0) -> one clean .npz.   python3 -I extract_mh.py <makehuman repo> <out.npz>"""
import json, sys, os, glob, numpy as np
R = sys.argv[1]+'/makehuman/data/'; out = {}
V, T, F, FT, G, names = [], [], [], [], [], []; g = 0
for l in open(R+'3dobjs/base.obj'):
    p = l.split()
    if not p: continue
    if p[0] == 'v': V.append([float(x) for x in p[1:4]])
    elif p[0] == 'vt': T.append([float(x) for x in p[1:3]])
    elif p[0] == 'g': names.append(p[1]) if p[1] not in names else None; g = names.index(p[1])
    elif p[0] == 'f': q = [x.split('/') for x in p[1:]]; F.append([int(x[0])-1 for x in q]); FT.append([int(x[1])-1 for x in q]); G.append(g)
assert all(len(f) == 4 for f in F)
out.update(v=np.array(V, 'f4'), vt=np.array(T, 'f4'), f=np.array(F, 'i4'), ft=np.array(FT, 'i4'), g=np.array(G, 'i2'), gnames=np.array(names))
# ---- 163 bones -> 24
B = ['pelvis', 'spine1', 'spine2', 'chest', 'neck', 'head']+[b+s for s in 'LR' for b in ('clav', 'upper', 'fore', 'hand', 'fing')]+[b+s for s in 'LR' for b in ('thigh', 'shin', 'foot', 'toe')]
def m(n):
    s = n[-1] if n[-2:] in ('.L', '.R') else ''; b = n[:-2] if s else n
    if b in ('root', 'pelvis'): return 'pelvis'
    if b in ('spine05', 'spine04'): return 'spine1'
    if b == 'spine03': return 'spine2'
    if b in ('spine02', 'spine01', 'breast'): return 'chest'
    if b.startswith('neck'): return 'neck'
    if b in ('clavicle', 'shoulder01'): return 'clav'+s
    if b.startswith('upperarm'): return 'upper'+s
    if b.startswith('lowerarm'): return 'fore'+s
    if b in ('wrist',) or b.startswith('metacarpal') or b.startswith('finger1'): return 'hand'+s
    if b.startswith('finger'): return 'fing'+s
    if b.startswith('upperleg'): return 'thigh'+s
    if b.startswith('lowerleg'): return 'shin'+s
    if b == 'foot': return 'foot'+s
    if b.startswith('toe'): return 'toe'+s
    return 'head'
W = np.zeros((len(V), len(B)), 'f4')
for n, l in json.load(open(R+'rigs/default_weights.mhw'))['weights'].items():
    for i, w in l: W[i, B.index(m(n))] += w
W /= np.maximum(W.sum(1, keepdims=True), 1e-6); out.update(w=W, bones=np.array(B))
rig = json.load(open(R+'rigs/default.mhskel')); J = rig['joints']; bn = rig['bones']
head = {'pelvis': 'root', 'spine1': 'spine05', 'spine2': 'spine03', 'chest': 'spine02', 'neck': 'neck01', 'head': 'head', 'clav': 'clavicle', 'upper': 'upperarm01', 'fore': 'lowerarm01', 'hand': 'wrist', 'fing': 'finger3-1', 'thigh': 'upperleg01', 'shin': 'lowerleg01', 'foot': 'foot', 'toe': 'toe2-1'}
jv = []
for b in B: s = b[-1] if b[-1] in 'LR' and b[:-1] in head else ''; k = head[b[:-1] if s else b]+('.'+s if s else ''); jv.append(J[bn[k]['head']][:8])
ends = {'headtop': J[bn['head']['tail']], **{'fingtip'+s: J[bn['finger3-3.'+s]['tail']] for s in 'LR'}, **{'toetip'+s: J[bn['toe2-3.'+s]['tail']] for s in 'LR'}}
for k, v in ends.items(): B.append(k); jv.append(v[:8])
out['jv'] = np.array([(list(j)*8)[:8] for j in jv], 'i4'); out['jnames'] = np.array(B)
# ---- targets, adults only
tn, off, idx, dv = [], [0], [], []
for p in sorted(glob.glob(R+'targets/**/*.target', recursive=True)):
    n = os.path.relpath(p, R+'targets')[:-7]
    if any(k in n for k in ('baby', 'child', 'genital', 'nipple', 'asym', 'expression/units', 'breast')) and not n.startswith('macrodetails/proportions'): continue
    if 'baby' in n or 'child' in n: continue
    n0 = len(idx)
    for l in open(p):
        if l[0] == '#' or not l.strip(): continue
        q = l.split(); idx.append(int(q[0])); dv.append([float(x) for x in q[1:4]])
    tn.append(n); off.append(len(idx))
out.update(tn=np.array(tn), to=np.array(off, 'i4'), ti=np.array(idx, 'i4'), td=np.array(dv, 'f4'))
np.savez(sys.argv[2], **out); print(len(tn), 'targets', len(idx), 'deltas', out['v'].min(0), out['v'].max(0))
