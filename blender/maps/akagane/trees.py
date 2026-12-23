"""Trees grown by space colonisation (broadleaf) or whorls (conifers); foliage as bent cards from leaves.py -> flora.bin"""
import numpy as np, sys
from scipy.spatial import cKDTree
from pack import Pack; from mesh import B, nrm, q8, L; from layout import OUT, W
CARD = {n: i for i, n in enumerate(['maple0', 'maple1', 'maple2', 'gold0', 'sugi0', 'sugi1', 'pine0', 'gold1', 'grass', 'susuki', 'fern', 'sasa'])}
def rot(v, ax, a): ax = nrm(ax); return v*np.cos(a)+np.cross(ax, v)*np.sin(a)+ax*(ax@v)*(1-np.cos(a))
def colonize(seeds, A, step=.26, kill=.42, infl=2.2, it=140, trop=(0, .04, 0), seed=0):
    r = np.random.default_rng(seed); P = [np.array(p, float) for p in seeds]; par = [-1]+list(range(len(seeds)-1)); A = A.copy(); alive = np.ones(len(A), bool)
    for _ in range(it):
        X = np.array(P); t = cKDTree(X); d, i = t.query(A[alive]); m = d < infl
        if not m.any(): infl *= 1.5; continue
        g = np.zeros_like(X); np.add.at(g, i[m], nrm(A[alive][m]-X[i[m]])); k = np.nonzero(np.linalg.norm(g, axis=1) > .05)[0]
        if len(k) == 0: break
        new = X[k]+step*nrm(nrm(g[k])+np.array(trop)+r.normal(0, .16, (len(k), 3))); dd, _ = t.query(new); ok = dd > step*.35
        if not ok.any(): break
        for q, p in zip(new[ok], k[ok]): P.append(q); par.append(int(p))
        dd, _ = cKDTree(new[ok]).query(A); alive &= dd > kill
        if alive.sum() < 5: break
    return np.array(P), np.array(par)
def radii(P, par, tip=.0055, e=2.35, trunk=None):
    n = len(P); s = np.zeros(n); ch = np.bincount(par[1:], minlength=n)
    for i in range(n-1, -1, -1):
        if s[i] == 0: s[i] = tip**e
        if par[i] >= 0: s[par[i]] += s[i]
    r = s**(1/e)
    if trunk: r = r*np.interp(r/r[0], [0, .25, 1], [1, max(1, trunk/r[0]*.8), trunk/r[0]])
    return r, ch
def relax(P, par, it=2):
    P = P.copy(); n = len(P)
    for _ in range(it):
        c = np.zeros_like(P); k = np.zeros(n); np.add.at(c, par[1:], P[1:]); np.add.at(k, par[1:], 1); m = (k > 0) & (par >= 0); P[m] = P[m]*.5+.25*P[par[m]]+.25*c[m]/k[m, None]
    return P
def chains(P, par, r):
    n = len(P); big = -np.ones(n, int)
    for i in range(1, n):
        p = par[i]
        if big[p] < 0 or r[i] > r[big[p]]: big[p] = i
    out = []
    for i in range(n):
        if par[i] < 0 or big[par[i]] != i:
            c = [par[i]] if par[i] >= 0 else []; j = i
            while j >= 0: c.append(j); j = big[j]
            out.append(np.array(c))
    return out
def bark(P, r, ch, rmin, sides, sub, layer, tint, tall=1.):
    b = B()
    for c in ch:
        rr = r[c].copy(); rr[0] = min(rr[0], rr[1]*1.15) if len(c) > 1 else rr[0]; k = rr >= rmin
        if k.sum() < 2: continue
        c = c[:k.sum()+1]; rr = rr[:len(c)]; q = P[c]; idx = np.unique(np.r_[np.arange(0, len(c), sub), len(c)-1]); q = q[idx]; rr = rr[idx]; n = 3+int(sides*np.clip(rr.max()/.10, 0, 1)); T = nrm(np.gradient(q, axis=0)); a = np.zeros_like(T); a[0] = nrm(np.cross(T[0], [.3, .1, 1]))
        for i in range(1, len(q)): a[i] = nrm(a[i-1]-T[i]*(a[i-1]@T[i]))
        w = np.cross(T, a); th = np.linspace(0, 2*np.pi, n+1); G = q[:, None]+rr[:, None, None]*(np.cos(th)[None, :, None]*a[:, None]+np.sin(th)[None, :, None]*w[:, None]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; UV = np.stack([np.broadcast_to(th[None]*max(.05, rr.max()), G.shape[:2]), np.broadcast_to(s[:, None], G.shape[:2])], -1); f = np.cross(G[1, 0]-G[0, 0], G[0, 1]-G[0, 0])@(G[0, 0]-q[0])
        b.grid(G, UV, flip=False, layer=layer, tint=tint, rough=210, ao=np.clip(np.broadcast_to(120+110*(1-np.clip(q[:, 1:2]/(tall*.9), 0, 1))*1., G.shape[:2]), 90, 235), moss=np.broadcast_to(np.clip(150*np.exp(-q[:, 1:2]/1.4)+30, 0, 255), G.shape[:2]), glow=np.broadcast_to(np.clip(q[:, 1:2]/tall*160, 0, 200), G.shape[:2]))
    return b
def outward(b):
    P, N, *_ , I = b.arrays(); fn = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]); bad = (fn*(N[I].mean(1))).sum(1) < 0; I[bad] = I[bad][:, ::-1]
class Cards:
    def __init__(s): s.P = []; s.N = []; s.U = []; s.C = []; s.I = []; s.k = 0; s.cen = []
    def add(s, base, d, n, size, card, bend=.18, seg=(2, 2), cen=None, wid=1., phase=0., puff=.36, cy=0.):
        """card grows from base along d with face normal n"""
        d = nrm(np.asarray(d, float)); n = nrm(n-d*(n@d)); x = np.cross(d, n); a, b = seg; u = np.linspace(0, 1, a+1); v = np.linspace(0, 1, b+1); U, V = np.meshgrid(u, v, indexing='ij'); q = np.asarray(base)+((U-.5)*size*wid)[..., None]*x+(V*size)[..., None]*d-((V**2+(2*np.abs(U-.5))**2*.35)*bend*size)[..., None]*n
        nn = np.broadcast_to(n, q.shape).copy(); o = nrm(q-(cen if cen is not None else q-n)); nn = nrm(nn*(1-puff)+o*puff+n*.15); m = (a+1)*(b+1); i = np.arange(m).reshape(a+1, b+1); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); cx, cz = card % 4, card//4; e = .004
        s.P.append(q.reshape(-1, 3)); s.N.append(nn.reshape(-1, 3)); s.U.append(np.stack([(cx+e+(1-2*e)*U)/4, (cz+1-e-(1-2*e)*V)/4], -1).reshape(-1, 2)); c = np.zeros((m, 4)); c[:, 1] = phase*255; c[:, 2] = np.clip(V.ravel()*160+60, 0, 255); s.C.append(c); s.I.append(np.vstack([f[:, :3], f[:, [0, 2, 3]]])+s.k); s.k += m; s.cen.append(np.r_[np.asarray(base)+d*size*.5, m])
    def finish(s, ao_k=.05, rad=2.2, up=1.2, floor=.30):
        P, N, U, C, I = (np.concatenate(a) for a in (s.P, s.N, s.U, s.C, s.I)); cen = np.array(s.cen); t = cKDTree(cen[:, :3]); cnt = np.array([len(q) for q in t.query_ball_point(cen[:, :3]+[0, up, 0], rad)]); ao = floor+(1-floor)*np.exp(-ao_k*cnt); C[:, 0] = np.repeat(ao, cen[:, 3].astype(int))*255; C[:, 3] = np.clip(P[:, 1]*6, 0, 255); return P, N, U, C.astype(np.uint8), I
def pack_leaf(pk, name, c): P, N, U, C, I = c; pk.add(name, p=(np.round(P*256)/256).astype(np.float32), n=q8(N), uv=(np.round(U*4096)/4096).astype(np.float32), c=C, i=I.astype(np.uint16 if len(P) < 65536 else np.uint32).ravel()); return len(I)
def pack_bark(pk, name, b): outward(b); P, N, U, C, M, I = b.arrays(); pk.add(name, p=(np.round(P*512)/512).astype(np.float32), n=q8(N), uv=(np.round(U*1024)/1024).astype(np.float32), c=C, m=M, i=I.astype(np.uint16 if len(P) < 65536 else np.uint32).ravel()); return len(I)
def blob(r, c, rad, n): q = nrm(r.normal(size=(n, 3)))*r.uniform(0, 1, n)[:, None]**(1/2.4); return np.array(c)+q*np.array(rad)
def broadleaf(seed, H, crown, trunk, lean=(0, 0), cards=('maple0', 'maple1', 'maple2'), size=1.10, ncard=620, flat=.26, natt=1500, tint=(255, 255, 255), layer='bark', fork=.28, upb=0., ao_k=.045):
    ncard = int(ncard*1.3); r = np.random.default_rng(seed); A = np.concatenate([blob(r, c, q, int(natt*w)) for c, q, w in crown]); h0 = H*fork; k = int(h0/.26)+1; y = np.linspace(-.35, h0, k); sd = np.stack([lean[0]*np.maximum(y/H, 0)**1.4+.05*np.sin(y*2.1+seed), y, lean[1]*np.maximum(y/H, 0)**1.4+.05*np.cos(y*1.7+seed)], 1)
    P, par = colonize(sd, A, seed=seed); rr, chn = radii(P, par, trunk=trunk); P = relax(P, par, 2); base = P[:, 1] < .9; rr = rr*(1+.55*np.exp(-np.maximum(P[:, 1], 0)/.30)); C = chains(P, par, rr); cen = np.array([lean[0]*.7, H*.45, lean[1]*.7])
    b0 = bark(P, rr, C, .0065, 8, 1, L[layer], tint, H); b1 = bark(P, rr, C, .020, 3, 3, L[layer], tint, H); par_ = np.maximum(par, 0); D_ = nrm(P-P[par_]+1e-6)
    cand = np.nonzero((rr < .020) & (P[:, 1] > h0*.9))[0]; tips = cand[chn[cand] == 0]; oth = cand[chn[cand] > 0]; r.shuffle(oth); r.shuffle(tips); sel = np.r_[tips, oth][:ncard]
    def build(sel, k, seg):
        c = Cards()
        for i in sel:
            o = P[i]-cen; o[1] *= .4; d = D_[i]*.8+nrm(o)*.55+r.normal(0, .28, 3); d[1] = d[1]*(1-flat*.7)+upb-.06; q = r.random(); n = np.array([0, 1., 0])*(flat+.05)+nrm(P[i]-cen)*.5+r.normal(0, .60*(1.25-flat), 3); card = cards[int(q*len(cards))]
            c.add(P[i]-nrm(d)*size*k*.22, d, n, size*k*r.uniform(.8, 1.2), CARD[card], r.uniform(.08, .30), seg, cen, phase=r.random())
        return c.finish(ao_k)
    return b0, b1, build(sel, 1., (2, 2)), build(sel[::2], 1.36, (1, 1))
def sugi(seed, H, start, rad, trunk, nb=150, size=1.7):
    r = np.random.default_rng(seed); ys = np.linspace(-.4, H, 22); sw = np.stack([.10*np.sin(ys*.35+seed), ys, .10*np.cos(ys*.28+seed)], 1); rr = trunk*(1-np.clip(ys/H, 0, 1))**.85+.012; rr *= 1+.6*np.exp(-np.maximum(ys, 0)/.5); b = [bark(sw, rr, [np.arange(22)[::1]], .0, s, k, L['cedar'], (255, 250, 245), H) for s, k in ((9, 1), (4, 3))]
    c0 = Cards(); c1 = Cards()
    for i in range(nb):
        t = (i+r.random())/nb; y = H*(start+(1-start)*t**.92); env = np.sin(np.pi*min(1, (t*.80+.20)))**.75 if t < .5 else (1-((t-.5)/.5)**1.35)*.96+.06; l = rad*max(env, .10)*r.uniform(.72, 1.12); a = i*2.399+r.normal(0, .3); h = np.array([np.cos(a), 0, np.sin(a)]); p0 = np.array([np.interp(y, ys, sw[:, 0]), y, np.interp(y, ys, sw[:, 2])]); dr = -.42*(1-t)-.05; p1 = p0+h*l*.62+[0, l*dr*.62, 0]
        if l > .8: b[0].cyl(p0, p1, .022+.012*l, .010, 4, cap=False, layer=L['cedar'], tint=(200, 190, 185), ao=120, rough=210)
        n = max(1, int(round(l/.62))); cen = p0-[0, 1.2, 0]
        for j in range(n):
            f = (j+.35)/n; q = p0+h*l*f*.85+[0, l*dr*f*.85, 0]; az = r.normal(0, .55); d = np.array([np.cos(a+az), dr*.7+.30*f, np.sin(a+az)]); s = size*(.72+.35*r.random())*(.75+.35*(1-t)); nn = np.array([h[0]*.5, 1., h[2]*.5])+r.normal(0, .38, 3); c0.add(q-nrm(d)*s*.15, d, nn, s, CARD['sugi0' if r.random() < .5 else 'sugi1'], r.uniform(.10, .34), (1, 2), cen, phase=r.random(), puff=.7)
            if (i+j) % 3 == 0: c1.add(q-nrm(d)*s*.3, d, nn, s*1.55, CARD['sugi1'], .25, (1, 1), cen, phase=r.random(), puff=.75)
    for k in range(6): a = k*1.05; d = np.array([np.cos(a)*.35, 1, np.sin(a)*.35]); c0.add([sw[-1, 0], H-1.1, sw[-1, 2]], d, [np.cos(a), .2, np.sin(a)], 1.35, CARD['sugi0'], .1, (1, 2), np.array([0, H-2, 0]), phase=.5)
    c1.add([0, H-1.4, 0], [0, 1, 0], [1, 0, 0], 1.7, CARD['sugi0'], 0, (1, 1)); c1.add([0, H-1.4, 0], [0, 1, 0], [0, 0, 1], 1.7, CARD['sugi0'], 0, (1, 1)); return b[0], b[1], c0.finish(.06, 1.8, .9, .28), c1.finish(.16, 1.8, .9, .28)
def tuft(seed, card, n, size, spread, lean=.3, puff=.0):
    r = np.random.default_rng(seed); c = Cards()
    for k in range(n): a = k*np.pi/n*2+r.normal(0, .3); h = np.array([np.cos(a), 0, np.sin(a)]); s = size*r.uniform(.8, 1.15); c.add(h*spread*r.random()-[0, .04*s, 0], np.array([0, 1, 0])+h*lean*r.uniform(.3, 1.2), h*.8+[0, .8, 0], s, CARD[card], r.uniform(.05, .25), (1, 2), np.array([0, -size, 0]), phase=r.random(), puff=.4)
    P, N, U, C, I = c.finish(.0); y = np.clip(P[:, 1]/size, 0, 1); C[:, 0] = np.clip((.35+.75*y)*255, 0, 255); C[:, 2] = y*255; N[:] = nrm(N+[0, 1.2, 0]); return P, N, U, C, I
SP = {}
def disc(x, y, z, r, h, w): return ((x, y, z), (r, h, r), w)
def make():
    SP['mapleA'] = broadleaf(1, 8.2, [disc(1.6, 3.6, .6, 2.6, .55, .16), disc(-1.9, 4.3, -.5, 2.5, .55, .16), disc(.4, 5.0, -2.0, 2.4, .6, .14), disc(-.3, 5.4, 1.9, 2.5, .6, .14), disc(.8, 6.4, .2, 2.7, .7, .18), disc(-.5, 7.5, -.2, 2.0, .7, .14), disc(0, 8.2, 0, 1.2, .5, .08)], .17, ncard=700, cards=('maple0', 'maple1'))
    SP['mapleB'] = broadleaf(2, 6.0, [disc(2.3, 2.7, -.3, 2.3, .45, .2), disc(-2.2, 3.3, .6, 2.4, .45, .2), disc(.3, 3.9, 2.0, 2.2, .5, .15), disc(-.2, 4.4, -1.9, 2.3, .5, .17), disc(.2, 5.4, .1, 2.4, .6, .28)], .14, ncard=560, fork=.2, cards=('maple1', 'maple0'))
    SP['mapleC'] = broadleaf(3, 11., [disc(1.3, 4.6, .8, 2.1, .7, .13), disc(-1.6, 5.6, -.5, 2.2, .7, .14), disc(.7, 6.9, -1.4, 2.2, .8, .16), disc(-.4, 7.9, 1.2, 2.2, .8, .17), disc(.2, 9.3, 0, 2.2, .9, .22), disc(0, 10.7, 0, 1.4, .9, .18)], .20, ncard=760, cards=('maple2', 'maple2', 'maple1'))
    SP['mapleL'] = broadleaf(4, 7.6, [disc(2.8, 4.4, .4, 2.5, .5, .2), disc(5.0, 5.2, -.5, 2.3, .5, .19), disc(3.3, 6.3, 1.5, 2.3, .55, .17), disc(2.6, 6.6, -1.8, 2.3, .55, .17), disc(1.0, 7.4, .2, 2.4, .6, .19), disc(-1.0, 5.6, .3, 1.7, .5, .08)], .18, lean=(2.2, .2), ncard=720, cards=('maple0', 'maple0', 'maple1'))
    SP['beech'] = broadleaf(5, 12.5, [((.0, 6.0, .3), (2.8, 1.7, 2.8), .28), ((-.4, 8.6, -.2), (3.0, 1.9, 3.0), .36), ((.3, 11., .2), (2.2, 1.8, 2.2), .26), ((1.6, 4.6, -1.), (1.6, .9, 1.6), .10)], .21, cards=('gold0', 'gold1'), size=1.22, ncard=760, flat=.25, upb=.1, layer='bark2')
    SP['birch'] = broadleaf(6, 11.5, [((.0, 5.4, .2), (1.6, 1.3, 1.6), .28), ((-.2, 7.6, -.1), (1.7, 1.5, 1.7), .38), ((.1, 10.2, .1), (1.15, 1.7, 1.15), .34)], .115, cards=('gold1', 'gold1', 'gold0'), size=1.02, ncard=520, flat=.30, tint=(255, 255, 255), layer='plaster')
    SP['sugiA'] = sugi(11, 25, .34, 2.7, .36, 190); SP['sugiB'] = sugi(12, 20, .28, 2.35, .28, 160); SP['sugiC'] = sugi(13, 13, .10, 2.2, .18, 130, 1.5)
    SP['pine'] = broadleaf(7, 10., [disc(1.9, 5.0, .3, 1.6, .35, .17), disc(-1.7, 6.2, -.6, 1.7, .35, .19), disc(.4, 7.4, 1.4, 1.6, .4, .19), disc(1.1, 8.4, -1.1, 1.6, .4, .19), disc(-.1, 9.6, .1, 1.8, .5, .26)], .20, lean=(.9, -.4), cards=('pine0',), size=.95, ncard=560, flat=.35, upb=.35, natt=900, tint=(255, 215, 195), fork=.42)
    SP['bush'] = broadleaf(8, 1.3, [((0, .75, 0), (.95, .55, .95), .7), ((.5, .5, .3), (.7, .4, .7), .3)], .03, cards=('maple1', 'gold1', 'maple0'), size=.55, ncard=150, flat=.25, natt=350, fork=.12, upb=.2, ao_k=.02)
    SP['bushG'] = broadleaf(9, 1.1, [((0, .55, 0), (1.1, .45, .9), 1.)], .03, cards=('gold1', 'gold0'), size=.50, ncard=150, flat=.25, natt=350, fork=.12, upb=.2, ao_k=.02)
def make2():
    SP['mapleD'] = broadleaf(31, 7.4, [disc(-2.6, 3.4, 1.1, 2.4, .5, .22), disc(2.0, 4.6, -1.5, 2.1, .6, .18), disc(-1.0, 5.7, -1.0, 2.3, .6, .20), disc(1.4, 6.4, 1.2, 1.9, .6, .18), disc(-.3, 7.4, .1, 1.8, .7, .22)], .19, lean=(-.9, .5), ncard=620, fork=.16, cards=('maple1', 'maple0'))
    SP['mapleE'] = broadleaf(32, 9.8, [((.6, 4.6, 1.0), (2.9, 1.1, 2.6), .26), ((-1.2, 6.6, -.6), (2.7, 1.2, 2.9), .28), ((.8, 8.2, -.2), (2.5, 1.1, 2.3), .26), ((-.2, 9.7, .3), (1.5, .8, 1.5), .20)], .24, lean=(.7, -.6), ncard=760, fork=.24, cards=('maple2',), layer='bark2')
    SP['beechB'] = broadleaf(33, 10.4, [((1.2, 5.2, -.4), (2.4, 1.5, 2.2), .30), ((-1.5, 6.9, .7), (2.3, 1.6, 2.3), .32), ((.5, 9.2, .1), (2.1, 1.7, 2.1), .38)], .24, lean=(.8, .5), cards=('gold1', 'gold0', 'gold0'), size=1.2, ncard=680, flat=.25, upb=.1, fork=.22, layer='bark2')
    SP['birchB'] = broadleaf(34, 9.4, [((-.5, 4.4, .2), (1.3, 1.1, 1.4), .26), ((.6, 6.5, -.3), (1.7, 1.3, 1.5), .40), ((.1, 8.6, .2), (1.0, 1.3, 1.1), .34)], .10, lean=(.7, -.4), cards=('gold1', 'gold0'), size=1.0, ncard=430, flat=.30, layer='plaster')
    SP['sugiD'] = sugi(35, 28, .46, 2.5, .42, 170); SP['sugiE'] = sugi(36, 17, .16, 2.7, .26, 170, 1.6)
def crown(r, H, R, lo, n, th=.55, up=.9):
    """layered crown: n uneven pads winding up the stem"""
    out = []; a = r.uniform(0, 6.28)
    for i in range(n): t = i/(n-1); a += r.uniform(1.6, 2.9); q = R*(1-t**1.6*up)*r.uniform(.35, .75); w = R*(.62-.22*t)*r.uniform(.85, 1.2); out.append(((np.cos(a)*q, H*(lo+(1-lo)*t)+r.normal(0, .15), np.sin(a)*q), (w, th*r.uniform(.8, 1.4), w*r.uniform(.8, 1.15)), 1/n))
    return out
def make3():
    r = np.random.default_rng(501); M_ = ('maple0', 'maple1')
    SP['mapleF'] = broadleaf(51, 5.2, crown(r, 5.2, 3.6, .42, 7, .42), .15, lean=(.5, -.7), ncard=600, fork=.10, cards=M_)
    SP['mapleG'] = broadleaf(52, 9.6, crown(r, 9.6, 2.9, .36, 8, .7), .19, lean=(-.8, .3), ncard=760, fork=.22, cards=('maple0', 'maple2'))
    SP['mapleH'] = broadleaf(53, 7.2, crown(r, 7.2, 4.3, .55, 6, .5, .7), .20, lean=(.4, .9), ncard=760, fork=.32, cards=('maple1', 'maple1', 'maple0'))
    SP['mapleI'] = broadleaf(54, 12.2, crown(r, 12.2, 3.4, .30, 9, .85), .24, lean=(.3, .4), ncard=880, fork=.2, cards=('maple2', 'maple2', 'maple0'), layer='bark2')
    SP['beechC'] = broadleaf(55, 14., crown(r, 14., 3.5, .34, 7, 1.5), .27, lean=(-.5, .4), ncard=860, flat=.24, upb=.12, cards=('gold0', 'gold1'), size=1.2, layer='bark2', fork=.24)
    SP['beechD'] = broadleaf(56, 9., crown(r, 9., 3.3, .36, 6, 1.1), .18, lean=(.9, .2), ncard=640, flat=.25, upb=.1, cards=('gold1', 'gold1', 'gold0'), size=1.15, layer='bark2', fork=.14)
    SP['beechE'] = broadleaf(57, 12., crown(r, 12., 2.6, .28, 8, 1.2), .20, lean=(.2, -.8), ncard=720, flat=.24, upb=.14, cards=('gold0', 'gold0', 'gold1'), size=1.15, layer='bark2', fork=.2)
    SP['birchC'] = broadleaf(58, 12.6, crown(r, 12.6, 1.6, .36, 7, 1.2), .11, lean=(-.6, .5), ncard=480, flat=.30, upb=0, cards=('gold1', 'gold0'), size=.98, layer='plaster')
    SP['sugiF'] = sugi(61, 23, .20, 3.1, .34, 210, 1.75); SP['sugiG'] = sugi(62, 30, .52, 2.3, .46, 170, 1.6); SP['sugiH'] = sugi(63, 15, .30, 1.9, .20, 130, 1.45); SP['bushB'] = broadleaf(64, 1.7, crown(r, 1.7, .9, .35, 5, .3), .03, cards=('maple0', 'maple1'), size=.62, ncard=130, flat=.3, natt=350, fork=.12, upb=.15, ao_k=.02)
# ---- things that lie on the forest floor
def stone(seed, flat=.6):
    r = np.random.default_rng(seed); n, m = 7, 11; th = np.linspace(0, np.pi, n); ph = np.linspace(0, 2*np.pi, m); D = np.stack([np.sin(th)[:, None]*np.cos(ph)[None], np.cos(th)[:, None]*np.ones(m)[None], np.sin(th)[:, None]*np.sin(ph)[None]], -1); rad = np.ones((n, m))
    for _ in range(14): a = nrm(r.normal(size=3)); d = r.uniform(.62, .95); k = D@a; rad = np.minimum(rad, np.where(k > .05, d/np.maximum(k, .05), 9))      # planes chip a sphere into a rock
    P = D*rad[..., None]*[1, flat, .8]; b = B(); q = P.reshape(-1, 3); i = np.arange(n*m).reshape(n, m); F = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); F = np.vstack([F[:, :3], F[:, [0, 2, 3]]]); T = q[F]; N = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); ok = np.linalg.norm(N, axis=1) > 1e-6; T, N = T[ok], nrm(N[ok]); N *= np.sign((N*T.mean(1)).sum(1))[:, None]; ax = np.abs(N).argmax(1); uv = np.stack([np.where((ax == 0)[:, None], T[..., 2], T[..., 0]), np.where((ax == 1)[:, None], T[..., 2], T[..., 1])], -1)*1.3
    sm = nrm(T.reshape(-1, 3)); b.add(T.reshape(-1, 3), nrm(np.repeat(N, 3, 0)+sm*.5), uv.reshape(-1, 2), np.arange(len(T)*3).reshape(-1, 3), layer=L['rock'], ao=np.clip(150+110*T.reshape(-1, 3)[:, 1], 70, 255), moss=np.clip(110+100*T.reshape(-1, 3)[:, 1], 0, 200), rough=200); return b
def twig(seed):
    r = np.random.default_rng(seed); b = B()
    def run(p, a, l, rd, k):
        for i in range(k):
            q = p+np.array([np.cos(a), 0, np.sin(a)])*l/k+[0, r.normal(0, .012), 0]; q[1] = max(q[1], .012); b.cyl(p, q, rd*(1-i/k*.6), rd*(1-(i+1)/k*.6), 4, cap=False, layer=L['bark'], tint=(225, 215, 200), ao=200, rough=220); p = q; a += r.normal(0, .22)
            if rd > .006 and i > 0: run(p, a+r.choice([-1, 1])*r.uniform(.5, .9), l*r.uniform(.25, .5), rd*.55, 3)
    run(np.array([-.35, .02, 0]), 0, r.uniform(.6, .95), r.uniform(.009, .016), 5); return b
def pile(seed, n, R, hgt):
    """a drift of single curled leaves, cut from the four big leaves of the atlas"""
    r = np.random.default_rng(seed); P, N, U, C, I = [], [], [], [], []
    for i in range(n):
        q = R*np.sqrt(r.random())*r.uniform(.6, 1.1); a = r.uniform(0, 6.28); y = hgt*max(0, 1-(q/R)**2)*r.uniform(.5, 1.)+.012; s = r.uniform(.055, .095); up = nrm(np.array([r.normal(0, .55), 1, r.normal(0, .55)])); d = nrm(np.cross(up, [np.cos(a*3), 0, np.sin(a*3)])); x = np.cross(d, up); c = np.array([np.cos(a)*q, y, np.sin(a)*q]); w = r.uniform(.1, .45); g = np.array([(-1, -1, w), (0, -1, 0), (1, -1, w), (-1, 1, w), (0, 1, 0), (1, 1, w)]); V = c+(g[:, :1]*x+g[:, 1:2]*d+g[:, 2:]*up)*s; k = r.integers(0, 4); u = (2+((k & 1)+(g[:, 0]*.47+.5))*.5)/4; v = (3+((k >> 1)+(.5-g[:, 1]*.47))*.5)/4
        o = len(P)*6; P.append(V); N.append(np.array([nrm(up-x*w*.8*g_[0]) for g_ in g])); U.append(np.stack([u, v], 1)); ao = 255*np.clip(.45+.55*y/hgt+r.normal(0, .1), .3, 1); C.append(np.tile([ao, r.uniform(0, 255), 0, 0], (6, 1))); I.append(np.array([[0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4]])+o)
    return tuple(np.concatenate(v) if k_ != 3 else np.concatenate(v).clip(0, 255).astype(np.uint8) for k_, v in enumerate((P, N, U, C, I)))
def bamboo(seed):
    r = np.random.default_rng(seed); b0, b1 = B(), B(); c0, c1 = Cards(), Cards()
    for k in range(9):
        a = r.uniform(0, 6.28); q = np.array([np.cos(a), 0, np.sin(a)])*r.uniform(.1, 1.5); H = r.uniform(10.5, 14.5); a = a+r.normal(0, .8); h = np.array([np.cos(a), 0, np.sin(a)]); rd = r.uniform(.045, .075); y = np.linspace(-.3, H, 16); t = np.clip(y/H, 0, 1); P = q+np.stack([h[0]*t**3*2.9+.02*y, y-t**5*1.6, h[2]*t**3*2.9], 1); tint = tuple(int(v) for v in np.array((128, 168, 74))*r.uniform(.8, 1.15)+np.array([r.uniform(-10, 40), 0, 0]))
        for b, s, st in ((b0, 7, 1), (b1, 4, 4)):
            idx = np.unique(np.r_[np.arange(0, 16, st), 15])
            for i, j in zip(idx[:-1], idx[1:]): b.cyl(P[i], P[j], rd*(1-t[i]*.8), rd*(1-t[j]*.8), s, False, layer=L['plaster'], tint=tint, rough=90, ao=int(90+130*(1-abs(.35-t[i]))), glow=int(t[i]*160))
        n = 34
        for i in range(n):
            f = .34+.66*(i+r.random())/n; p = np.array([np.interp(f*H, y, P[:, m]) for m in range(3)]); az = r.uniform(0, 6.28); d = np.array([np.cos(az), r.uniform(-.55, .25), np.sin(az)]); s = r.uniform(.85, 1.35)*(1.15-.35*f); nn = np.array([d[0]*.4, 1, d[2]*.4])+r.normal(0, .4, 3); cen = q+[0, H*.55, 0]; cd = CARD['sasa']; c0.add(p-nrm(d)*.05, d, nn, s, cd, r.uniform(.2, .45), (1, 2), cen, phase=r.random(), puff=.6)
            if i % 3 == 0: c1.add(p-nrm(d)*.2, d, nn, s*1.75, cd, .3, (1, 1), cen, phase=r.random(), puff=.6)
    return b0, b1, c0.finish(.05, 1.6, .8, .34), c1.finish(.13, 1.6, .8, .34)
if __name__ == '__main__':
    make(); make2(); SP['bamboo'] = bamboo(40); make3(); SP['bambooB'] = bamboo(71); SP['bambooC'] = bamboo(72); SP['bambooD'] = bamboo(73); r_ = np.random.default_rng(77); PK = dict(cards=('pine0',), size=.95, flat=.25, upb=.35, natt=1700, tint=(255, 215, 195)); SP['pineB'] = broadleaf(81, 8., crown(r_, 8., 2.7, .5, 5, .55), .19, lean=(-1.3, .6), ncard=430, fork=.36, **PK); SP['pineC'] = broadleaf(82, 12.4, crown(r_, 12.4, 2.4, .5, 7, .6), .23, lean=(.5, .9), ncard=520, fork=.46, **PK); r_ = np.random.default_rng(909)
    for n_, sd, H_, R_, lo, k_, th, tr_, ln, fk, cd in (('mapleJ', 91, 10.4, 3.8, .28, 9, .6, .21, (1.1, .3), .14, ('maple0', 'maple1')), ('mapleK', 92, 6.1, 4.4, .5, 6, .4, .17, (-1.2, -.5), .24, ('maple1', 'maple0')), ('mapleM', 93, 8.4, 3.2, .4, 7, .8, .18, (.2, -1.), .12, ('maple2', 'maple0'))): SP[n_] = broadleaf(sd, H_, crown(r_, H_, R_, lo, k_, th), tr_, lean=ln, ncard=640, fork=fk, cards=cd)
    SP['sugiI'] = sugi(94, 26.5, .40, 3.3, .40, 180, 1.8); SP['sugiJ'] = sugi(95, 19, .42, 2.2, .24, 130, 1.55); SP['sugiK'] = sugi(96, 22, .12, 2.6, .31, 200, 1.6); pk = Pack()
    for n, (b0, b1, l0, l1) in SP.items():
        t = [pack_bark(pk, n+'.b0', b0), pack_bark(pk, n+'.b1', b1), pack_leaf(pk, n+'.l0', l0), pack_leaf(pk, n+'.l1', l1)]; P = l0[0]; print(n, 'tris', t, 'size', P.min(0).round(1), P.max(0).round(1), 'ao', l0[3][:, 0].mean().round())
    for n, a in dict(grassB=(24, 'grass', 9, .40, .34, .55), fernB=(25, 'fern', 7, .62, .06, 1.05), susukiB=(26, 'susuki', 4, 1.35, .15, .35), grass=(20, 'grass', 5, .62, .18), susuki=(21, 'susuki', 5, 1.75, .22, .22), fern=(22, 'fern', 5, .85, .10, .75), sasa=(23, 'sasa', 6, .95, .35, .35)).items(): pack_leaf(pk, n+'.l0', tuft(*a))
    for i in range(4): pack_bark(pk, f'stone{i}.b0', stone(80+i, (.55, .75, .4, .65)[i]))
    for i in range(3): pack_bark(pk, f'twig{i}.b0', twig(90+i))
    for i, (n, R_, h_) in enumerate(((70, .34, .07), (44, .5, .035), (95, .42, .12))): pack_leaf(pk, f'pile{i}.l0', pile(95+i, n, R_, h_))
    pk.save(OUT+'flora.bin')
