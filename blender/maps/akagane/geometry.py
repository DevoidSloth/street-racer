"""Terrain, road surface, verges, retaining walls, guard rails -> world.bin; road markings -> marks.webp"""
import numpy as np, sys, json
from layout import *; from mesh import *; from pack import Pack
import contourpy; from scipy.spatial import Delaunay
rng = np.random.default_rng(11); T = np.load(W+'terrain.npz'); H = T['H']; pk = Pack(); S = B(); near_h = T['near']
def hat(P, A=near_h, cell=1.): return map_coordinates(A, [(P[:, 1]+450)/cell-.5, (P[:, 0]+450)/cell-.5], order=1, mode='nearest')
XZ = lambda p, y: np.stack([p[:, 0], y, p[:, 1]], 1)
# ---- asphalt
k = np.r_[np.arange(0, R.n), 0]; o = np.linspace(-1, 1, 11); C = R.C[k]; Rn = R.R[k]; G2 = C[:, None]+Rn[:, None]*(o[None]*(R.w[k]/2)[:, None])[..., None]; y = hat(G2.reshape(-1, 2)).reshape(G2.shape[:2]); road = B(); road.grid(np.stack([G2[..., 0], y, G2[..., 1]], -1), np.zeros(G2.shape))
g = np.arange(-450, 451, 1.); PX = np.stack(np.meshgrid(g, g), -1); f, d, st, off, hw = free_field(PX); lotd = np.minimum.reduce([rect_d(PX, l) for l in LOTS.values()]); e2 = R.at(R.w, st.ravel()).reshape(st.shape)/2
ok = (f > -.42) & (lotd < 26); q = ok[:-1, :-1] & ok[1:, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ~((d < hw-.6)[:-1, :-1] & (d < hw-.6)[1:, 1:]); lotm = (lotd < 6)
jz, jx = np.nonzero(q); n = len(g); ids = np.stack([jz*n+jx, jz*n+jx+1, (jz+1)*n+jx+1, (jz+1)*n+jx], 1); v, inv = np.unique(ids, return_inverse=True); inv = inv.reshape(-1, 4); PV = PX.reshape(-1, 2)[v]
road.add(XZ(PV, hat(PV)-.004), np.tile([0, 1, 0], (len(PV), 1)), PV*0, np.vstack([inv[:, [0, 2, 1]], inv[:, [0, 3, 2]]]))
P, N, _, _, _, I = road.arrays(); fl = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]])[:, 1] < 0; I[fl] = I[fl][:, ::-1]; N[N[:, 1] < 0] *= -1
for key, v, t in chunks(P, I, 112.5): pk.add(f'road_{key}', p=P[v], n=N[v].astype(np.float32), i=t.astype(np.uint16 if len(v) < 65536 else np.uint32).ravel())
print('road tris', len(I))
# ---- boundary loops of the drivable bench
PF = grid(FN); f, *_ = free_field(PF); a = PF[0, :, 0]; loops = contourpy.contour_generator(a, a, f).lines(-.45); loops = [l for l in loops if len(l) > 200]; print('loops', [len(l) for l in loops]); BL = []
for l in loops:
    l = resample(l[:-1], 1.5); l = np.stack([gaussian_filter1d(l[:, i], 1.2, mode='wrap') for i in (0, 1)], 1); l = resample(l, 1.5); t = np.roll(l, -1, 0)-np.roll(l, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; nn = np.stack([t[:, 1], -t[:, 0]], 1); ft = free_field(l+nn*.6)[0]-free_field(l-nn*.6)[0]
    if ft.mean() > 0: l = l[::-1].copy(); t = -t[::-1]; nn = np.stack([t[:, 1], -t[:, 0]], 1)
    d, st, off = R.near(l); y0 = hat(l-nn*.5); y1 = hat(l+nn*.9, H); y6 = np.minimum(hat(l+nn*7, H), hat(l+nn*12, H)); lot = np.argmin([rect_d(l, L_) for L_ in LOTS.values()], 0); lotd = np.min([rect_d(l, L_) for L_ in LOTS.values()], 0)
    he = gaussian_filter1d(y1-y0, 2.0, mode='wrap'); BL.append(dict(p=l, t=t, n=nn, st=st, off=off, y0=y0, y1=y1, he=he, y6=y6, lot=np.where(lotd < 1.6, lot, -1), town=R.at(TOWN, st), side=np.sign(off)))
# ---- verge strip between asphalt and the bench edge
for sg in (-1, 1):
    m = R.at(MARR if sg > 0 else MARL, R.s); inlot = free_field(R.C+R.R*(sg*(R.w/2+m-.1))[:, None])[0] > .9; o1 = np.stack([R.w/2-.30, R.w/2+.5, R.w/2+m+.55], 1)*sg; G2 = R.C[:, None]+R.R[:, None]*o1[..., None]; y = hat(G2.reshape(-1, 2)).reshape(o1.shape); y[:, 0] -= .035; y[:, 1] += .004; y[:, 2] += .01; G = np.stack([G2[..., 0], y, G2[..., 1]], -1)
    he = np.interp(np.arange(R.n), *(lambda b: (b[0], b[1]))((lambda s_, h_: (s_[np.argsort(s_)], h_[np.argsort(s_)]))(np.concatenate([b['st'][b['side'] == sg] for b in BL]), np.concatenate([b['he'][b['side'] == sg] for b in BL]))))
    run = np.split(np.arange(R.n+1), np.nonzero(np.diff(np.r_[~inlot, ~inlot[0]].astype(int)))[0]+1)
    for r in run:
        if inlot[r[0] % R.n] or len(r) < 2: continue
        r = np.r_[r, r[-1]+1] if r[-1] < R.n else r; r = r % R.n; uv = np.stack([np.broadcast_to(np.arange(len(r))[:, None]*1.+r[0], (len(r), 3)), np.abs(o1[r])-R.w[r][:, None]/2], -1); tw = TOWN[r].mean() > .5; up = he[r].mean() > 0
        S.grid(G[r][:, :2], uv[:, :2], flip=sg < 0, layer=L['concrete'], rough=170, tint=(205, 205, 198), ao=225, moss=60); S.grid(G[r][:, 1:], uv[:, 1:], flip=sg < 0, layer=np.where(TOWN[r] > .5, L['paving'], L['gravel']).repeat(2), rough=190, ao=np.tile([235, 170], (len(r), 1)), moss=70)
# ---- walls and rails
FLIP = True
def sweep(b, idx, prof, uvw, closed=False, mode='strips', **k):
    """profile [(outward, up)] along boundary samples idx; prof may be (len(idx), m, 2)"""
    prof = np.asarray(prof, float); prof = np.broadcast_to(prof, (len(idx),)+prof.shape[-2:]); p = b['p'][idx]; n = b['n'][idx]; G = np.stack([p[:, None, 0]+n[:, None, 0]*prof[..., 0], b['y0'][idx][:, None]+prof[..., 1], p[:, None, 1]+n[:, None, 1]*prof[..., 0]], -1)
    seg = np.r_[np.zeros((len(idx), 1)), np.cumsum(np.linalg.norm(np.diff(prof, axis=1), axis=2), 1).reshape(len(idx), -1)] if False else np.concatenate([np.zeros((len(idx), 1)), np.cumsum(np.linalg.norm(np.diff(prof, axis=1), axis=2), 1)], 1); u = np.broadcast_to((idx[0]+np.arange(len(idx)))[:, None]*1.5, seg.shape); UV = np.stack([u, seg], -1); k0 = S.k; getattr(S, mode)(G, UV, flip=FLIP, **k)
def runs(mask):
    n = len(mask)
    if mask.all(): return [np.arange(n+1) % n]
    s0 = int(np.argmin(mask)); m = np.roll(mask, -s0); e = np.diff(np.r_[0, m.astype(int), 0]); return [(np.arange(a, z)+s0) % n for a, z in zip(np.nonzero(e == 1)[0], np.nonzero(e == -1)[0]) if z-a > 2]
def grow(m, k=1): 
    for _ in range(k): m = m | np.roll(m, 1) | np.roll(m, -1)
    return m
lotn = list(LOTS); rails = dict(p=[], a=[]); KINDS = [('wall', (235, 235, 230)), ('field', (236, 230, 218)), ('panel', (225, 224, 216)), ('field', (206, 210, 204)), ('wall', (214, 206, 192))]; nw = 0
def split(r, m=46):
    k = max(1, round(len(r)/m)); return [r[max(0, a-(1 if i else 0)):b] for i, (a, b) in enumerate(zip(np.linspace(0, len(r), k+1).astype(int)[:-1], np.linspace(0, len(r), k+1).astype(int)[1:]))]
def pier(b, j, top, d=.0):
    p = b['p'][j]+b['n'][j]*d; f = b['n'][j]; S.box((p[0], b['y0'][j]+top/2-.3, p[1]), basis(f), (.34, abs(top)/2+.55, .30), layer=L['concrete'], tint=(188, 186, 176), rough=205, moss=170, ao=225)
for b in BL:
    n = len(b['p']); inT = b['town'] > .5; lk = b['lot']; up = b['he'] > .75; up = grow(~grow(~up, 1), 1); dn = b['he'] < -.75; b['up'] = up
    b['h'] = h = np.clip(b['he'], -7, 5.5)
    for r in [q for r_ in runs(up & ~inT) for q in split(r_)]:
        nw += 1; wl, wt = KINDS[(nw*2+nw//4) % 5]; pier(b, r[0], h[r[0]]+.5 if h[r[0]] > .9 else .9, .1)
        hh = h[r]+.22; hh[:2] = np.minimum(hh[:2], [.5, .9]); hh[-2:] = np.minimum(hh[-2:], [.9, .5]); z = 0*hh; ao = lambda *a: np.tile(a, (len(r), 1)); bat = .10*hh
        sweep(b, r, np.stack([np.stack([z-.02, z-.4], 1), np.stack([z, z], 1), np.stack([bat*.5, hh*.5], 1), np.stack([bat, hh], 1)], 1), 1, mode='grid', layer=L[wl], rough=205, tint=wt, ao=ao(90, 120, 225, 250), moss=ao(120, 150, 120, 235))
        sweep(b, r, np.stack([np.stack([bat-.05, hh], 1), np.stack([bat-.05, hh+.16], 1), np.stack([bat+.42, hh+.16], 1), np.stack([bat+.42, hh-.5], 1)], 1), 1, layer=L['concrete'], rough=205, tint=(196, 198, 190), ao=ao(230, 250, 235, 120), moss=ao(60, 130, 170, 200))
    for r in [q for r_ in runs(dn & ~inT) for q in split(r_)]:
        nw += 1; wl, wt = KINDS[(nw*2+nw//4) % 5]
        hh = h[r]; z = 0*hh; ao = lambda *a: np.tile(a, (len(r), 1)); hh = hh-.8
        sweep(b, r, np.stack([np.stack([z-.05, z-.02], 1), np.stack([z-.05, z+.14], 1), np.stack([z+.42, z+.14], 1), np.stack([z+.42, z-.22], 1)], 1), 1, layer=L['concrete'], rough=205, tint=(200, 200, 194), ao=ao(150, 240, 240, 200), moss=ao(40, 60, 90, 140))
        sweep(b, r, np.stack([np.stack([z+.36, z-.22], 1), np.stack([.36-hh*.1, hh*.5], 1), np.stack([.36-hh*.2, hh], 1)], 1), 1, mode='grid', layer=L[wl], rough=205, tint=wt, ao=ao(235, 220, 130), moss=ao(130, 110, 210))
    sa_, sd_ = shrine_axis()[:2]; q_ = b['p']-sa_; need = ~up & ~inT & ~((np.abs(q_@np.array([-sd_[1], sd_[0]])) < 3.1) & (np.abs(q_@sd_) < 7)); b['rail'] = need
    zone = b['st']; brown = (zone > 2350) | (zone < 60); logs = (lk == 0)
    for kind, m in (('w', need & ~brown & ~logs), ('p', need & brown & ~logs), ('l', need & logs)):
        for r in runs(grow(m, 1) if kind != 'l' else m):
            x0 = .12; ao = 245
            if kind == 'w':
                pr = [(x0+.03, .47), (x0-.02, .50), (x0-.055, .545), (x0-.055, .575), (x0-.005, .615), (x0-.005, .655), (x0-.055, .695), (x0-.055, .725), (x0-.02, .77), (x0+.03, .80)]
                sweep(b, r, pr, 1, mode='grid', layer=L['metal'], rough=110, tint=(226, 228, 226), ao=ao, moss=14); sweep(b, r, [(q[0]+.012, q[1]) for q in pr[::-1]], 1, mode='grid', layer=L['metal'], rough=130, tint=(170, 172, 170), ao=190, moss=30)
            elif kind == 'p':
                for hy in (.38, .62, .84): th = np.linspace(0, 2*np.pi, 9); sweep(b, r, np.stack([x0-np.cos(th)*.034, hy+np.sin(th)*.034], 1), 1, mode='grid', layer=L['metal'], rough=120, tint=(74, 52, 40), ao=ao, moss=20)
            else:
                for hy in (.42, .82): th = np.linspace(0, 2*np.pi, 11); sweep(b, r, np.stack([x0-np.cos(th)*.075, hy+np.sin(th)*.075], 1), 1, mode='grid', layer=L['timber'], rough=190, tint=(196, 170, 140), ao=ao, moss=90)
            for j in r[::(1 if kind == 'l' else 1)][:: 2 if kind != 'w' else 2]:
                p = b['p'][j]+b['n'][j]*(x0+(.10 if kind == 'w' else .0)); yy = b['y0'][j]
                if kind == 'l': S.cyl((p[0], yy-.4, p[1]), (p[0], yy+1.02, p[1]), .095, .09, 10, layer=L['timber'], rough=190, tint=(180, 150, 122), ao=235, moss=110)
                else: S.cyl((p[0], yy-.6, p[1]), (p[0], yy+(.86 if kind == 'w' else .92), p[1]), .057 if kind == 'w' else .045, None, 8, layer=L['metal'], rough=130, tint=(222, 224, 222) if kind == 'w' else (74, 52, 40), ao=225, moss=20)
                rails['p'].append((p[0], yy, p[1]))
for b in BL: # skirt under the bench edge: nothing may show through between road, verge, wall and hillside
    n = len(b['p']); r = np.arange(n+1) % n; z = 0*b['he'][r]; hh = np.where(b['town'][r] > .5, 0, np.clip(b['he'][r], -7, 5.5)); o2 = np.where(hh < -.75, .30, np.where(hh > .75, .1, .6)); sweep(b, r, np.stack([np.stack([z-np.where(np.min([rect_d(b['p'][r], q) for q in LOTS.values()], 0) < 7, 1.5, .35), z-.05], 1), np.stack([z+.0+o2*.5, z-.07], 1), np.stack([o2+.75, hh-.16], 1), np.stack([o2+2.2, hh*1.05-.5], 1)], 1), 1, mode='grid', layer=L['litter'], rough=220, tint=(200, 170, 150), ao=170, moss=90)
# ---- terrain: points on the bench edge + graded scatter, Delaunay
bp = np.concatenate([b['p']+b['n']*np.where(b['town'] > .5, .05, np.where(b['up'] | (b['he'] < -.75), .40, .02))[:, None] for b in BL]); by = np.concatenate([np.where(b['town'] > .5, b['y0'], np.where(b['up'], np.clip(b['he'], -7, 5.5)+b['y0']+.12, np.where(b['he'] < -.75, np.clip(b['he'], -7, 5.5)+b['y0']-.25, b['y0']-.03))) for b in BL])
def jit(g, s): return g+rng.uniform(-.28, .28, g.shape)*s
pts = []; edge = T['edge']
for sp, lo, hi in ((1.5, .9, 6), (3., 6, 26), (5., 26, 900)):
    a = np.arange(-450+sp/2, 450, sp); q = jit(np.stack(np.meshgrid(a, a), -1).reshape(-1, 2), sp); e = hat(q, edge); pts.append(q[(e > lo+(.0 if lo < 1 else 0)) & (e <= hi)])
q = pts[0]; tr = cKDTree(bp); pts[0] = q[tr.query(q)[0] > .8]; core = np.concatenate(pts); rd, ry, rw = river(core); core = core[~((np.abs(rd-rw) < .9) & (np.abs(core[:, 0]) < 520))]
_, ii = np.unique(np.round(RIV[:, 0]/1.), return_index=True); rt = np.gradient(RIV, axis=0); rt /= np.linalg.norm(rt, axis=1)[:, None]; rr = np.stack([-rt[:, 1], rt[:, 0]], 1); sel = np.nonzero((RIV[:, 0] > -449) & (RIV[:, 0] < 449))[0]; qs = np.concatenate([RIV[sel]+rr[sel]*(sg*(RIVW[sel]+o_))[:, None] for sg in (-1, 1) for o_ in (-.15, .50, .95)])
qs = qs[hat(qs, edge) > .9]; core = np.concatenate([core, qs])
ch = np.where(True, map_coordinates(H, [core[:, 1]+449.5, core[:, 0]+449.5], order=1, mode='nearest'), 0)
rd, ry, rw = river(core); dq, sq, oq = R.near(core); tz = (core[:, 0] > -232) & (core[:, 0] < 216) & (rd < rw+3); ch = np.where(tz & (rd < rw+.72), ry-1.8, np.where(tz, R.at(R.h, sq)+.10, ch))
far = []
for sp, lo, hi in ((9., 450, 520), (16., 520, 760), (34., 760, 1600)):
    a = np.arange(-hi, hi+1, sp); q = jit(np.stack(np.meshgrid(a, a), -1).reshape(-1, 2), sp); m = np.abs(q).max(1); far.append(q[(m > lo+2) & (m <= hi)])
far = np.concatenate(far); e_ = np.linspace(-450, 450, 181); rim = np.concatenate([np.stack([e_, 0*e_+s_], 1) for s_ in (-450, 450)]+[np.stack([0*e_+s_, e_], 1)[1:-1] for s_ in (-450, 450)]); far = np.concatenate([rim, far])
from geometry_far import far_h
fh = far_h(far); m0 = np.arange(len(rim)); fh[m0] = map_coordinates(H, [far[m0, 1]+449.5, far[m0, 0]+449.5], order=1, mode='nearest')
A = np.concatenate([bp, core, far]); Y = np.concatenate([by, ch, fh]); D_ = Delaunay(A).simplices; c = A[D_].mean(1); inside = np.abs(c).max(1) < 450; keep = np.ones(len(D_), bool); ci = c[inside]; ff = free_field(ci)[0]; keep[inside] = ff < -.47
nb = len(bp); allb = (D_ < nb).all(1); keep &= ~(allb & (np.pad(np.zeros(0), (0, len(D_))) == 0) & (np.where(inside, 0, 1) == 0) & (np.r_[ff, 0][np.where(inside, np.cumsum(inside)-1, -1)] > -.56)); D_ = D_[keep]
P = np.stack([A[:, 0], Y, A[:, 1]], 1).astype(np.float32); fn = np.cross(P[D_[:, 1]]-P[D_[:, 0]], P[D_[:, 2]]-P[D_[:, 0]]); fl = fn[:, 1] < 0; D_[fl] = D_[fl][:, ::-1]; fn[fl] *= -1; N = np.zeros_like(P)
for j in range(3): np.add.at(N, D_[:, j], fn)
N = nrm(N); print('terrain verts', len(P), 'tris', len(D_))
# masks: R moss, G bare rock/soil bias, B town/gravel, A open sky
e = hat(A, edge); ed = np.where(np.abs(A).max(1) < 450, e, 99); st = R.near(A)[1]; tw = np.where((R.at(TOWN, st) > .5) & (np.abs(A[:, 0]) < 212), 1, 0)*(ed < 44); rd, ry, rw = river(A); C = np.zeros((len(A), 4), np.uint8); C[:, 0] = np.clip(40+200*np.exp(-np.maximum(rd-rw, 0)/14.)+60*(A[:, 0] < -150), 0, 255); C[:, 1] = np.where(rd < rw+.3, 255, 0); C[:, 2] = tw*255; C[:, 3] = np.where(np.abs(A).max(1) < 450, 255*ss(0, 3, ed)*.6+100, 255)
for key, v, t in chunks(P, D_, 225.): pk.add(f'terrain_{key}', p=P[v], n=q8(N[v]), c=C[v], i=t.astype(np.uint16 if len(v) < 65536 else np.uint32).ravel())
export(pk, 'solid', S, 150.); pk.save(OUT+'world.bin'); np.savez(W+'bounds.npz', **{f'{k}{i}': v for i, b in enumerate(BL) for k, v in b.items()}, n=len(BL), rails=np.array(rails['p'])); np.savez(W+'mesh.npz', A=A, Y=Y, N=N)
