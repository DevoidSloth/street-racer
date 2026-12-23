"""Motion capture -> looping walks, idles and gestures on our 24 bones.   python3 -I anims.py <100STYLE.zip> <out.npz> <folder of CMU .bvh>
100STYLE (Mason, Starke, Komura; CC BY 4.0) and the CMU Graphics Lab database (free for all uses, BVH conversion by B. Hahne).
Stored: global bone rotations relative to the T-pose (Y up, facing +Z), hip offset in leg lengths, ground speed in leg lengths per second, foot contacts."""
import sys, zipfile, csv, io, numpy as np
Z = zipfile.ZipFile(sys.argv[1]); cuts = {r['STYLE_NAME']: r for r in csv.DictReader(io.StringIO(Z.read('100STYLE/Frame_Cuts.csv').decode()))}
MAP = ['Hips', 'Chest', 'Chest2', 'Chest4', 'Neck', 'Head']+[S+b for S in ('Left', 'Right') for b in ('Collar', 'Shoulder', 'Elbow', 'Wrist', 'Wrist')]+[S+b for S in ('Left', 'Right') for b in ('Hip', 'Knee', 'Ankle', 'Toe')]
def R(ax, a):
    a = np.radians(a); c, s = np.cos(a), np.sin(a); o, l = np.zeros_like(a), np.ones_like(a); M = {'X': [l, o, o, o, c, -s, o, s, c], 'Y': [c, o, s, o, l, o, -s, o, c], 'Z': [c, -s, o, s, c, o, o, o, l]}[ax]; return np.stack(M, -1).reshape(a.shape+(3, 3))
CM = ['Hips', 'LowerBack', 'Spine', 'Spine1', 'Neck1', 'Head']+[S+b for S in ('Left', 'Right') for b in ('Shoulder', 'Arm', 'ForeArm', 'Hand', 'Hand')]+[S+b for S in ('Left', 'Right') for b in ('UpLeg', 'Leg', 'Foot', 'ToeBase')]
def parse(t, a=0, b=None, step=1, first=False):
    h, m = t.split('MOTION'); names, par, off, ch, st, cur = [], [], [], [], [], -1; end = False
    for l in h.split('\n'):
        p = l.split()
        if not p: continue
        if p[0] in ('ROOT', 'JOINT'): names.append(p[1]); par.append(st[-1] if st else -1); off.append(None); ch.append(None); cur = len(names)-1; end = False
        elif p[0] == 'End': end = True
        elif p[0] == '{': st.append(-9 if end else cur)
        elif p[0] == '}': st.pop(); end = False
        elif p[0] == 'OFFSET' and not end: off[cur] = [float(x) for x in p[1:4]]
        elif p[0] == 'CHANNELS': ch[cur] = p[2:]
    q = m.strip().split('\n')[2:]; q = ([q[0]] if first else [])+q[a:b][::step]; D = np.array([l.split() for l in q], float); F = len(D); off = np.array(off); G, P = np.zeros((F, len(names), 3, 3)), np.zeros((F, len(names), 3)); k = 0
    for i, c in enumerate(ch):
        pos = off[i][None].repeat(F, 0); r = np.tile(np.eye(3), (F, 1, 1))
        for x in c:
            if x[1:] == 'position': pos[:, 'XYZ'.index(x[0])] = D[:, k]
            else: r = r@R(x[0], D[:, k])
            k += 1
        j = par[i]; G[:, i] = r if j < 0 else G[:, j]@r; P[:, i] = pos if j < 0 else P[:, j]+np.einsum('fij,j->fi', G[:, j], off[i])
    return names, G, P
def load(style, mv):
    s0, s1 = int(cuts[style][mv+'_START']), int(cuts[style][mv+'_STOP']); n, G, P = parse(Z.read(f'100STYLE/{style}/{style}_{mv}.bvh').decode(), s0, s1, 2); ix = [n.index(k) for k in MAP]; G, P = G[:, ix], P[:, ix]; return G, P, np.linalg.norm(P[0, 14]-P[0, 13+0])*0+86.958
def cmu(c, t0=.2, t1=None):
    n, G, P = parse(open(f'{sys.argv[3]}/{c}.bvh').read(), 1+int(t0*120), None if t1 is None else int(t1*120), 4, True); ix = [n.index(k) for k in CM]; G, P = G[:, ix], P[:, ix]; leg = np.linalg.norm(P[0, 17]-P[0, 16])+np.linalg.norm(P[0, 18]-P[0, 17]); G = np.einsum('fbij,bkj->fbik', G[1:], G[0]); k = 86.958/leg; return G, P[1:]*k, 86.958
def quat(M):
    m = M.reshape(-1, 3, 3); K = np.zeros((len(m), 4, 4)); a = m; K[:, 0, 0] = a[:, 0, 0]-a[:, 1, 1]-a[:, 2, 2]; K[:, 1, 1] = a[:, 1, 1]-a[:, 0, 0]-a[:, 2, 2]; K[:, 2, 2] = a[:, 2, 2]-a[:, 0, 0]-a[:, 1, 1]; K[:, 3, 3] = a[:, 0, 0]+a[:, 1, 1]+a[:, 2, 2]
    for i, j, v in ((0, 1, a[:, 0, 1]+a[:, 1, 0]), (0, 2, a[:, 0, 2]+a[:, 2, 0]), (1, 2, a[:, 1, 2]+a[:, 2, 1]), (0, 3, a[:, 2, 1]-a[:, 1, 2]), (1, 3, a[:, 0, 2]-a[:, 2, 0]), (2, 3, a[:, 1, 0]-a[:, 0, 1])): K[:, i, j] = K[:, j, i] = v
    q = np.linalg.eigh(K)[1][:, :, -1]; q = q.reshape(M.shape[:-2]+(4,)); 
    for f in range(1, len(q)): q[f] *= np.where((q[f]*q[f-1]).sum(-1, keepdims=True) < 0, -1, 1)
    return q
def yaw(a): return R('Y', np.degrees(a))
def loop(G, P, leg, lo, hi, walk, seed=0):
    """best stretch of lo..hi frames whose end runs into its start; crossfaded closed"""
    F = len(P); hd = np.unwrap(np.arctan2(G[:, 0, 0, 2], G[:, 0, 2, 2])); rel = np.einsum('fji,fbj->fbi', yaw(hd), P-P[:, :1]*np.array([1, 0, 1])); vel = np.gradient(rel, axis=0)*4; key = np.concatenate([rel, vel], 1).reshape(F, -1); best = (1e18,); step = 2
    for L in range(lo, hi, 1 if walk else 6):
        if F-L-22 <= 0: continue
        d = ((key[:F-L-22]-key[L:F-22])**2).sum(1)
        if walk: tr = np.abs(np.arctan2(np.sin(hd[L:F-22]-hd[:F-L-22]), np.cos(hd[L:F-22]-hd[:F-L-22]))); ds = np.hypot(*(P[L:F-22, 0]-P[:F-L-22, 0])[:, [0, 2]].T); dm = np.array(ds); d = d+(tr*170)**2+((dm/L-np.median(ds/L))*300)**2
        i = d.argmin()
        if d[i] < best[0]: best = (d[i], i, L)
    _, i, L = best; X = 8 if walk else 20; g, p = G[i:i+L+X].copy(), P[i:i+L+X].copy()
    if walk: mv = p[L, 0]-p[0, 0]; a = np.arctan2(mv[0], mv[2]); sp = np.hypot(mv[0], mv[2])/L
    else: a = np.arctan2(np.sin(hd[i:i+L]).mean(), np.cos(hd[i:i+L]).mean()); sp = 0; mv = (p[L, 0]-p[0, 0])
    Y = yaw(-a); g = Y@g; p = p@Y.T; drift = (p[L, 0]-p[0, 0])/L; drift[1] = 0; t = np.arange(L+X)[:, None, None]; p = p-p[:1, :1]*np.array([1, 0, 1])-drift*t; dh = np.arctan2(np.sin(hd[i+L]-hd[i]), np.cos(hd[i+L]-hd[i])) if walk else 0
    q = quat(g); w = (np.arange(X)/X)[:, None, None]; w = w*w*(3-2*w); a0, b0 = q[:X], q[L:L+X]; b0 = b0*np.where((a0*b0).sum(-1, keepdims=True) < 0, -1, 1); q[:X] = b0*(1-w)+a0*w; q = q[:L]; q /= np.linalg.norm(q, axis=-1, keepdims=True); p[:X] = p[L:L+X]*(1-w)+p[:X]*w; p = p[:L]; fz = p[:, [17, 21]]; hip = p[:, 0]/leg; c = p[:, [16, 20]]; toe = p[:, [17, 21]]
    hip = hip-np.array([hip[:, 0].mean(), 0, hip[:, 2].mean()])
    for f in range(1, L): q[f] *= np.where((q[f]*q[f-1]).sum(-1, keepdims=True) < 0, -1, 1)
    # a foot is down when it moves backwards with the ground
    vz = np.gradient(toe[:, :, 2], axis=0)*30/leg+0; h = np.minimum(c[:, :, 1]-c[:, :, 1].min(0), toe[:, :, 1]-toe[:, :, 1].min(0)); down = h/leg < .035; return q, hip, sp*30/leg, down, best[0]**.5
OUT = {}; names = []
def put(n, q, hip, sp, down): names.append(n); OUT[n+'.q'] = np.round(q*32767).astype('i2'); OUT[n+'.h'] = hip.astype('f4'); OUT[n+'.s'] = sp; OUT[n+'.c'] = down
rep = []
for i, c in enumerate('02_01 05_01 06_01 07_01 07_12 08_01 08_03 12_01 16_15 16_31 17_06 26_01 27_01 29_01 32_01 35_01 37_01 38_01 39_01 43_01 45_01 46_01 49_01 55_04 69_01 81_03 81_04 82_09 82_12 82_13 91_04 91_20 91_22 91_27 91_29 104_02 104_19'.split()):
    try: q, h, sp, dn, e = loop(*cmu(c), 24, 76, True); rep.append((c, len(q), round(sp*.87, 2), round(e, 1))); (e < 24 and sp > .9) and put('w_'+c, q, h, sp, dn)
    except Exception as x: rep.append((c, 'fail', repr(x)[:60]))
print(*rep, sep='\n')
for n, s in dict(pocket='HandsInPockets', phoneL='OnPhoneLeft', phoneR='OnPhoneRight', folded='ArmsFolded', behind='ArmsBehindBack', old='Old', small='FairySteps', lookup='LookUp').items(): q, h, sp, dn, e = loop(*load(s, 'FW'), 28, 80, True); put('w_'+n, q, h, sp, dn); print('walk', n, len(q), round(sp*.87, 2), round(e, 1))
q, h, sp, dn, e = loop(*load('Neutral', 'BW'), 28, 60, True); put('b_neutral', q, h, sp, dn); print('back', len(q), round(sp*.87, 2), round(e, 1))
q, h, sp, dn, e = loop(*load('Neutral', 'FR'), 16, 40, True); put('r_neutral', q, h, sp, dn); print('run', len(q), round(sp*.87, 2), round(e, 1))
for n, s in dict(neutral='Neutral', folded='ArmsFolded', pocket='HandsInPockets', akimbo='Akimbo', behind='ArmsBehindBack', phoneL='OnPhoneLeft', phoneR='OnPhoneRight', lookup='LookUp', old='Old', elated='Elated', waving='Waving').items(): q, h, sp, dn, e = loop(*load(s, 'ID'), 150, 260, False); put('i_'+n, q, h, 0, dn); print('idle', n, len(q), round(e, 1))
for n, c, a, b in (('bus1', '40_10', 1, None), ('bus2', '40_11', 1, None), ('talk1', '18_08', 1, None), ('talk2', '19_08', 1, None), ('coffee', '79_41', 1, None), ('palm', '79_80', 1, None), ('film', '79_78', 1, None), ('happy', '79_69', .5, None), ('laugh', '79_70', .5, None), ('call', '80_25', 1, None), ('direct', '14_24', 1, None), ('sitA', '14_30', 1, None), ('sitB', '13_04', 1, None), ('sitC', '18_12', 1, None), ('sitD', '14_28', 1, None)):
    G, P, leg = cmu(c, a, b); hh = P[:, 0, 1]/leg
    if n[:3] == 'sit': m = np.where(hh < np.percentile(hh, 5)+.05)[0]; r = np.split(m, np.where(np.diff(m) > 1)[0]+1); r = max(r, key=len); G, P = G[r[0]:r[-1]], P[r[0]:r[-1]]
    lo = min(110, max(30, len(P)-60)); q, h, sp, dn, e = loop(G, P, leg, lo, min(300, len(P)-23), False); put(('s_' if n[:3] == 'sit' else 'i_')+n, q, h, 0, dn); print(n, c, 'src', len(P), 'loop', len(q), 'err', round(e, 1), 'hip', round(h[:, 1].mean(), 2), 'sway', np.round(np.ptp(h, 0), 2))
np.savez_compressed(sys.argv[2], names=np.array(names), **OUT)
