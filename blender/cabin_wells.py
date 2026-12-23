"""Wheel wells. Every wheel keeps a clear space: tyre radius plus a margin, from the inner face of the tyre outwards, swept through the steering lock at the front.
Trim that crosses it is folded in towards the middle of the car, which gives the wheel arch bulge a real cabin has; loose black light traps are cut away. The build stops if anything is left inside."""
import json, math, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CLEAR, SIDE, LOCK = .060, .055, 45.
INNER = dict(toge=.075)   # cars whose own wheel tub reaches further in than SIDE
def wheels(cid, c):
    """axle x, centre height in cabin space (body before the suspension drop), radius, half track, tyre width, lock"""
    p = os.path.join(HERE, '..', 'public', 'assets', 'cars', f'{cid}.json'); m = json.load(open(p)); tw = m.get('tw') or list(c['width']); R = m['R']; Rr = m.get('Rr') or R; d = c.get('drop', 0); cam = m.get('camber') or (0, 0)
    return [(m['wb']/2, R+d, R, m['trackF'], tw[0]+2*R*math.sin(math.radians(cam[0])), LOCK), (-m['wb']/2, Rr+d, Rr, m['trackR'], tw[1]+2*Rr*math.sin(math.radians(cam[1]))+2*INNER.get(cid, 0), 0.)]
def bound(w, x, z, clear):
    """half width that is still free at (x, z); inf away from the wheel"""
    X, Z, R, tr, tw, lock = w; r = R+clear; q = np.maximum(r*r-(z-Z)**2, 0); L = np.sqrt(q); a = tw/2+SIDE-(CLEAR-clear); out = np.full(np.shape(x), np.inf); dx = x-X
    for t in np.radians(np.linspace(-lock, lock, 19) if lock else [0.]):
        c, s = math.cos(t), math.sin(t)
        for sg in (1, -1):   # the inner long side of the turned tyre, then its two ends
            C = np.stack([sg*L*c+a*s, sg*L*s-a*c]); D = np.stack([-sg*L*c+a*s, -sg*L*s-a*c]); E = np.stack([sg*L*c-a*s, sg*L*s+a*c])
            for P, Q in ((C, D), (C, E)):
                den = Q[0]-P[0]; f = np.where(np.abs(den) > 1e-9, (dx-P[0])/np.where(np.abs(den) > 1e-9, den, 1), -1); hit = (f >= 0) & (f <= 1) & (q > 0); out = np.where(hit, np.minimum(out, tr+P[1]+f*(Q[1]-P[1])), out)
    return out
def depth(W, V, clear):
    ya = np.abs(V[:, 1]); return np.max([ya-bound(w, V[:, 0], V[:, 2], clear) for w in W], 0)
def refine(p, near, h):
    """split long edges close to a wheel; the choice belongs to the edge, so neighbours stay joined"""
    V, N, UV, T = np.array(p['V'], float), np.array(p['N'], float), np.array(p['UV'], float), np.array(p['T'], int)
    for _ in range(9):
        E = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); U, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.reshape(-1); a, b = V[U[:, 0]], V[U[:, 1]]; m = (np.linalg.norm(a-b, axis=1) > h) & near(a, b)
        if not m.any(): break
        id_ = np.full(len(U), -1); id_[m] = len(V)+np.arange(m.sum()); mix = lambda A: np.concatenate([A, (A[U[m, 0]]+A[U[m, 1]])/2]); V, N, UV = mix(V), mix(N), mix(UV); e = id_[inv].reshape(3, -1).T; O = [T[(e < 0).all(1)]]
        for i, t in zip(e[(e >= 0).any(1)], T[(e >= 0).any(1)]):
            k = int((i >= 0).sum())
            if k == 3: O.append(np.array([[t[0], i[0], i[2]], [i[0], t[1], i[1]], [i[2], i[1], t[2]], [i[0], i[1], i[2]]]))
            elif k == 1: j = int(np.argmax(i >= 0)); A, B, C = t[j], t[(j+1) % 3], t[(j+2) % 3]; O.append(np.array([[A, i[j], C], [i[j], B, C]]))
            else: j = int(np.argmin(i)); A, B, C = t[j], t[(j+1) % 3], t[(j+2) % 3]; mb, mc = i[(j+1) % 3], i[(j+2) % 3]; O.append(np.array([[A, B, mb], [A, mb, mc], [mc, mb, C]]))
        T = np.concatenate(O)
    p['V'], p['T'], p['UV'] = V, T, UV; p['N'] = N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def left(W, p, clear):
    """triangles that still reach into a well, tested at corners, edge middles and centre"""
    t = np.asarray(p['V'], float)[p['T']]; s = np.zeros(len(t))
    for b in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1/3, 1/3, 1/3)): s = np.maximum(s, depth(W, np.einsum('i,tij->tj', np.array(b), t), clear))
    return s
def clean(k, cid, c, move=('cabin',)):
    W = wheels(cid, c); R = {}
    def near(a, b):
        r = np.zeros(len(a), bool)
        for X, Z, Rw, tr, tw, lock in W:
            g = Rw+CLEAR+.08+(.06 if lock else 0); lo, hi = np.minimum(a, b), np.maximum(a, b); ym = np.maximum(np.abs(a[:, 1]), np.abs(b[:, 1])); r |= (hi[:, 0] > X-g) & (lo[:, 0] < X+g) & (hi[:, 2] > Z-g) & (lo[:, 2] < Z+g) & (ym > tr-tw/2-SIDE-(.40 if lock else 0))
        return r
    for p in k.parts:
        if not len(p['T']) or not near(p['V'].min(0)[None], p['V'].max(0)[None]).any(): continue
        if left(W, p, CLEAR).max(initial=0) <= 0 and p['mat'] != 'void': continue
        refine(p, near, .020); d = left(W, p, CLEAR); hit = d > 0
        if not hit.any(): continue
        r = R.setdefault((p['node'], p['mat']), [0, 0., p['V'][p['T'][hit]].reshape(-1, 3)[:0]]); r[0] += int(hit.sum()); r[1] = max(r[1], float(d.max())); r[2] = np.concatenate([r[2], p['V'][p['T'][hit]].reshape(-1, 3)])
        if p['mat'] == 'void': p['T'] = p['T'][~hit]; continue   # light traps are cut; folded, they would lie in the same surface as the trim in front of them
        V = np.array(p['V'], float); V0 = V.copy(); ar = np.linalg.norm(np.cross(V[p['T'][:, 1]]-V[p['T'][:, 0]], V[p['T'][:, 2]]-V[p['T'][:, 0]]), axis=1); flat = float((np.abs(p['N'][p['T']].mean(1)[:, 2])*ar).sum()/max(ar.sum(), 1e-12)) > .6; m0 = CLEAR+(.012 if flat else .024)   # floors and shelves stay 12 mm behind the side trim they meet
        e = np.max([depth(W, V, m0+q)-3.2*q for q in np.linspace(0, .054, 10)], 0); mv = e > 0; V[mv, 1] -= np.sign(V[mv, 1])*e[mv]; p['V'] = V
        t0 = V0[p['T']]; g0 = np.cross(t0[:, 1]-t0[:, 0], t0[:, 2]-t0[:, 0]); t = V[p['T']]; g = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]); g *= np.sign((g0*p['N'][p['T']].sum(1)).sum(1))[:, None]; n = np.zeros_like(V); [np.add.at(n, p['T'][:, i], g) for i in range(3)]; ln = np.linalg.norm(n, axis=1); touch = np.zeros(len(V), bool); touch[p['T'][mv[p['T']].any(1)]] = True; touch &= ln > 1e-12; N = np.array(p['N']); N[touch] = n[touch]/ln[touch, None]; p['N'] = N
    for (nd, mt), (n, d, V) in sorted(R.items()): print(f'WELL {cid} {nd} {mt}: {n} triangles, up to {d*1000:.0f} mm in, x {V[:, 0].min():.2f}..{V[:, 0].max():.2f} |y| {np.abs(V[:, 1]).min():.2f}..{np.abs(V[:, 1]).max():.2f} z {V[:, 2].min():.2f}..{V[:, 2].max():.2f}')
    bad = [(p['node'], p['mat'], round(float(q.max())*1000, 1)) for p in k.parts if len(p['T']) for q in [left(W, p, CLEAR-.012)] if q.max(initial=0) > 0]
    assert not bad, f'{cid}: cabin parts inside a wheel well {bad[:8]}'; print('WELL', cid, 'clear')
def finish(cid, c, ms, void, dz, C):
    """the same rule for the thinned meshes that are written out: flat black pieces that were joined across a well go, anything else is folded in"""
    import cabin as M; W = wheels(cid, c)
    for n, m in ms.items():
        V = np.array(m['V'], float); V[:, 2] += dz; V = M.back(C, M.tuck(C, M.lift(C, V, .022)[0], .002)[0]); m['V'] = V
        if getattr(C, 'keep', None): t = V[m['T']]; q = np.stack([np.einsum('i,tij->tj', np.array(b), t) for b in [(i/6, j/6, (6-i-j)/6) for i in range(7) for j in range(7-i)]]); m['T'] = m['T'][~np.any([(q_-M.back(C, q_) > 1e-6).any(1) for q_ in q], 0)]   # thinned triangles span further
        for i in range(12):
            d = left(W, m, .015); h = d > 0
            if not h.any(): break
            b = h & (m['I'][m['T'][:, 0]] == void); m['T'] = m['T'][~b]; T, e = m['T'][h[~b]], d[~b][h[~b]]; g = np.zeros(len(V)); [np.maximum.at(g, T[:, j], e) for j in range(3)]; V[:, 1] -= np.sign(V[:, 1])*np.minimum(g, np.abs(V[:, 1]))
        q = float(left(W, m, .010).max(initial=0)); M.proud(C, [dict(node=n, mat='exported', V=V)]); V[:, 2] -= dz; assert q <= 0, f'{cid}: exported mesh {n} reaches {q*1000:.0f} mm into a wheel well'
    print('WELL', cid, 'exported meshes clear of the wheels and inside the skin')
