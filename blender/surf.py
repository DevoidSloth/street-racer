"""Body shells as Catmull-Clark cages.  A ring grid (rows = body lines running round the car, columns = stations) carries bumpers and sides;
a top grid shares the ring's upper edge and carries bonnet, screens, roof and boot.  Everything runs on the limit surface, so highlights are unbroken."""
import math
import numpy as np, math

def cs(P, closed=False):
    """natural cubic spline through points, chord-length parameter; returns dense samples (400) """
    P = np.array(P, float); d = np.linalg.norm(np.diff(P, axis=0), axis=1)**.7; t = np.concatenate([[0], np.cumsum(d)]); n = len(P)
    if n == 2: u = np.linspace(0, 1, 60)[:, None]; return P[0]*(1-u)+P[1]*u
    h = np.diff(t); A = np.zeros((n, n)); r = np.zeros_like(P); A[0, 0] = A[-1, -1] = 1
    for i in range(1, n-1): A[i, i-1], A[i, i], A[i, i+1] = h[i-1], 2*(h[i-1]+h[i]), h[i]; r[i] = 6*((P[i+1]-P[i])/h[i]-(P[i]-P[i-1])/h[i-1])
    A[0, 1] = -1; A[-1, -2] = -1   # not-too-flat ends
    M = np.linalg.solve(A, r); o = []
    for i in range(n-1):
        x = np.linspace(0, 1, 40, endpoint=i == n-2)[:, None]*h[i]; a = (M[i+1]-M[i])/(6*h[i]); o.append(P[i]+x*((P[i+1]-P[i])/h[i]-h[i]*(2*M[i]+M[i+1])/6)+x*x*M[i]/2+a*x**3)
    return np.concatenate(o)
def at(D, ax, v):
    """points of dense curve D where coordinate ax equals v (monotone parts)"""
    q = D[:, ax]; o = np.argsort(q, kind='stable'); return np.stack([np.interp(v, q[o], D[o, i]) for i in range(3)], -1)
def frac(D, f):
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]); return np.stack([np.interp(np.asarray(f)*L[-1], L, D[:, i]) for i in range(3)], -1)

def smooth(P, corners, tail=0):
    """closed 2D outline: a spline between every pair of corner points, corners stay sharp (the shape's radius rounds them)"""
    n = len(P); o = []
    for a, b in zip(corners, list(corners[1:])+[corners[0]+n]):
        q = [P[i % n] for i in range(a, b+1)]; D = cs([(x, y, 0) for x, y in q])[:, :2]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]); m = max(1, int(L[-1]/.016)) if len(q) > 2 else 1; t = np.linspace(0, L[-1], m+1)[:-1]; o += list(zip(np.interp(t, L, D[:, 0]).tolist(), np.interp(t, L, D[:, 1]).tolist()))
    return o
def ramp5(v, a, b): t = np.clip((v-a)/(b-a), 0, 1); return t*t*t*(10-15*t+6*t*t)
def swell(P, N, L):
    """broad C2 forms added along the normal: (amount, (x0,x1,x2,x3), (z0,z1,z2,z3)[, slope]) : rises x0-x1, falls x2-x3, same in z; slope tilts the z window along x"""
    if not L: return P, N
    def h(p):
        t = 0
        for q in L: x, z = p[:, 0], p[:, 2]-(q[3]*(p[:, 0]-q[1][1]) if len(q) > 3 else 0); a, c = q[1], q[2]; t = t+q[0]*ramp5(x, a[0], a[1])*(1-ramp5(x, a[2], a[3]))*ramp5(z, c[0], c[1])*(1-ramp5(z, c[2], c[3]))*ramp5(np.abs(p[:, 1]), .30, .62)
        return t
    e = 5e-4; G = np.stack([(h(P+np.eye(3)[k]*e)-h(P-np.eye(3)[k]*e))/(2*e) for k in range(3)], 1); G -= (G*N).sum(1, keepdims=True)*N; n = N-G; return P+N*h(P)[:, None], n/np.linalg.norm(n, axis=1, keepdims=True)
def cage(S):
    """S: spec (see cage_*.py) -> (V, quads, crease {(i,j):w})"""
    X = np.array(S['stations'], float); nS = len(X); rows = S['rows']; nR = len(rows)       # rows: bottom .. top edge ; each {front:[..], side:[..], rear:[..]} as one 3d polyline front centre -> rear centre with corner points marked
    sj = S['edge']+[None]                                                                       # inboard distances of the rail rows on bonnet and deck
    ni = S.get('inner', 7); J = len(S['edge'])+ni                                                   # number of top rows (0 = shared edge, J-1 = centreline)
    fr = np.concatenate([[1.], np.array([S['front_y'](d) for d in S['edge'][1:]])]) if callable(S.get('front_y')) else None
    top = rows[-1]; Dt = cs(top['p']); cf, cr = np.array(top['cf']), np.array(top['cr'])
    # fraction of half width of every column on the front / rear faces
    ed = np.array(S['edge']); yf = np.concatenate([1-ed/cf[1], (1-ed[-1]/cf[1])*(1-np.linspace(0, 1, ni+1)[1:])]); yr = np.concatenate([1-ed/cr[1], (1-ed[-1]/cr[1])*(1-np.linspace(0, 1, ni+1)[1:])])
    ring = np.zeros((nR, J+nS+J, 3))
    for r, row in enumerate(rows):
        D = cs(row['p']); a, b = np.array(row['cf']), np.array(row['cr'])   # corner points (x, y)
        ia = np.argmin(np.hypot(D[:, 0]-a[0], D[:, 1]-a[1])); ib = np.argmin(np.hypot(D[:, 0]-b[0], D[:, 1]-b[1]))
        F, M, R = D[:ia+1], D[ia:ib+1], D[ib:]
        k = np.clip((nR-2-r)/2, 0, 1)*.85; e = np.linspace(0, 1, len(ed)+2)[:len(ed)]*S.get('spread', .30); fan = lambda y: y*(1-k)+k*np.concatenate([1-e, (1-e[-1])*(y[len(ed):]/y[len(ed)-1])])   # columns squeezed at the bonnet gap fan out below it
        ring[r, :J] = at(F, 1, fan(yf)[::-1]*D[ia, 1])
        x0, x1 = D[ia, 0], D[ib, 0]; xs = X.copy(); u = np.clip((X-X[2])/(top['cf'][0]-X[2]), 0, 1); xs = np.where(X > X[2], X[2]+u*(x0-X[2]), xs); u = np.clip((X[-3]-X)/(X[-3]-top['cr'][0]), 0, 1); xs = np.where(X < X[-3], X[-3]+u*(x1-X[-3]), xs)
        ring[r, J:J+nS] = at(M, 0, xs); ring[r, J+nS:] = at(R, 1, fan(yr)*D[ib, 1])
    ring[:, 0, 1] = 0; ring[:, -1, 1] = 0
    # ---- top grid: rows j, columns = front edge + stations + rear edge
    T = np.zeros((J, nS+2, 3)); T[:, 0] = ring[-1, J-1::-1]; T[:, -1] = ring[-1, J+nS:]; T[0, 1:-1] = ring[-1, J:J+nS]
    iC, iH, iR, iB = [S['land'][k] for k in ('C', 'H', 'R', 'B')]; ne = len(ed); rail = cs(S['rail']); cen = {k: cs(v) for k, v in S['centre'].items()}; L = {k: cs(v) for k, v in S['cross'].items()}
    st = np.arange(nS)
    for i in st:   # rail rows
        b = T[0, i+1]; n = np.array([0, -1, 0.])
        if iC <= i <= iB:
            q = at(rail, 0, X[i]+(S['railx'](X[i]) if 'railx' in S else 0)); w = q-b; l = np.linalg.norm(w)
            f = np.array([0, min(.012/l, .2), .5, max(1-.016/l, .75), 1.]); P = b+w*f[:, None]; bow = S.get('bow', .008)*np.clip(l/.3, 0, 1); o = np.cross([1., 0, 0], w); o /= np.linalg.norm(o); P[2] += o*bow*(1 if o[1] > 0 else -1); T[:5, i+1] = P
    def patch(i0, i1, Le, Lb, c, ea, round_=0):   # interior rows between two landmark columns
        m = i1-i0; t = (X[i0:i1+1]-X[i0])/(X[i1]-X[i0]) if i0 >= 0 and i1 < nS else None
        if i0 < 0: xs = np.concatenate([[top['cf'][0]], X[:i1+1]]); t = (xs-xs[0])/(xs[-1]-xs[0])
        if i1 >= nS: xs = np.concatenate([X[i0:], [top['cr'][0]]]); t = (xs-xs[0])/(xs[-1]-xs[0])
        s = np.linspace(0, 1, ni+1); E = ea; C = frac(c, t); A = Le(s); B = Lb(s)
        for k in range(ni+1):
            for q in range(len(t)):
                P = (1-s[k])*E[q]+s[k]*C[q]+(1-t[q])*A[k]+t[q]*B[k]-((1-s[k])*(1-t[q])*A[0]+(1-s[k])*t[q]*B[0]+s[k]*(1-t[q])*A[-1]+s[k]*t[q]*B[-1])
                if round_: have = (1-t[q])*(A[k]-A[0]-s[k]*(A[-1]-A[0]))[2]+t[q]*(B[k]-B[0]-s[k]*(B[-1]-B[0]))[2]; P[2] += max(0, (math.sin(s[k]*math.pi/2)-s[k])*(C[q]-E[q])[2]*round_-have)*min(1, 6*t[q]*(1-t[q]))   # a roof is an arch across, never a tent
                T[ne-1+k, i0+1+q] = P
    # bonnet / deck edge rows: inboard offsets on the patch
    def flat(i0, i1, c, Le, Lb):
        xs = np.concatenate([[top['cf'][0]], X[:i1+1]]) if i0 < 0 else np.concatenate([X[i0:], [top['cr'][0]]]); t = (xs-xs[0])/(xs[-1]-xs[0]); C = frac(c, t); E = T[0, i0+1:i0+1+len(t)]
        return t, C, E
    rows_s = np.concatenate([ed/.69, ed[-1]/.69+(1-ed[-1]/.69)*np.linspace(0, 1, ni+1)[1:]])
    for i0, i1, k in ((-1, iC, 'hood'), (iB, nS, 'deck')):
        t, C, E = flat(i0, i1, cen[k], None, None); m = len(t); prof = S['section'][k]
        A, B = T[:, i0+1].copy(), T[:, i0+m].copy()
        if k == 'hood': g = frac(L['C'], np.linspace(0, 1, ni+1)); B[ne-1:] = g; w = B[ne-1]-B[0]; B[1:ne-1] = B[0]+w*np.linspace(0, 1, ne)[1:-1, None]
        else: g = frac(L['B'], np.linspace(0, 1, ni+1)); A[ne-1:] = g; w = A[ne-1]-A[0]; A[1:ne-1] = A[0]+w*np.linspace(0, 1, ne)[1:-1, None]
        sA = np.clip(1-A[:, 1]/A[0, 1], 0, 1); sB = np.clip(1-B[:, 1]/B[0, 1], 0, 1)
        for q in range(m):
            s = (1-t[q])*sA+t[q]*sB; h = np.interp(s, prof[0], prof[1]); P = E[q]+(C[q]-E[q])*s[:, None]; P[:, 2] = E[q][2]+(C[q][2]-E[q][2])*h
            a = (1-t[q])*(A-(A[0]+(A[-1]-A[0])*sA[:, None])); b = t[q]*(B-(B[0]+(B[-1]-B[0])*sB[:, None]))   # what the end curves add to a plain section
            a[:, 2] -= (1-t[q])*((np.interp(sA, *prof)-sA)*(A[-1]-A[0])[2]); b[:, 2] -= t[q]*((np.interp(sB, *prof)-sB)*(B[-1]-B[0])[2])
            T[:, i0+1+q] = P+a+b
    for i0, i1, a, b, k in ((iC, iH, 'C', 'H', 'screen'), (iH, iR, 'H', 'R', 'roof'), (iR, iB, 'R', 'B', 'back')):
        sA, sB = np.linspace(0, 1, ni+1), None; ea = T[ne-1, i0+1:i1+2].copy(); la, lb = L[a].copy(), L[b].copy()
        fa, fb = frac(la, sA), frac(lb, sA); ea[0], ea[-1] = fa[0], fb[0]; patch(i0, i1, lambda s, f=fa: f, lambda s, f=fb: f, cen[k], ea, 1. if k == 'roof' else 0)
    T[-1, :, 1] = 0
    # ---- weld
    n1 = nR*ring.shape[1]; V = np.concatenate([ring.reshape(-1, 3), T[1:, 1:-1].reshape(-1, 3)]); W = ring.shape[1]
    R_ = lambda r, c: r*W+c
    def Tq(j, i):
        if i == 0: return R_(nR-1, J-1-j)
        if i == nS+1: return R_(nR-1, J+nS+j)
        if j == 0: return R_(nR-1, J+i-1)
        return n1+(j-1)*nS+i-1
    Q = [(R_(r, c), R_(r, c+1), R_(r+1, c+1), R_(r+1, c)) for r in range(nR-1) for c in range(W-1)]
    Q += [(Tq(j, i), Tq(j, i+1), Tq(j+1, i+1), Tq(j+1, i)) for j in range(J-1) for i in range(nS+1)]
    cr_ = {}
    for i, w, j0 in ((iC, S.get('cowlw', .9), ne-2), (iB, S.get('decklw', .5), ne-1)):
        for j in range(j0, J-1): cr_[(Tq(j, i+1), Tq(j+1, i+1))] = w
    for i in range(iC+1, S['land'].get('bend', iR)+1): cr_[(Tq(0, i), Tq(0, i+1))] = S.get('beltw', .85)
    for row, where, a, b, w in S.get('creases', []):   # hard feature lines: along a row (row, 'side'|'front'|'rear', from, to, weight; x or column fraction) or down a column ('col', 'front'|'rear'|x, row, row, weight)
        if row == 'col':
            c = J-1 if where == 'front' else J+nS if where == 'rear' else J+int(np.argmin(np.abs(X-where)))
            for r in range(a, b): cr_[(R_(r, c), R_(r+1, c))] = w
        else:
            C_ = {'front': range(J), 'side': range(J-1, J+nS), 'rear': range(J+nS, W-1)}[where]
            for c in C_:
                if where != 'side' or min(a, b) <= (ring[row, c, 0]+ring[row, c+1, 0])/2 <= max(a, b): cr_[(R_(row, c), R_(row, c+1))] = w
    return V, np.array(Q), cr_, dict(ring=ring, T=T)

def poly(S):
    """faceted cage: named vertices of the y>=0 half, faces of 3+ corners, creased polylines (weight, 'a b c'); every face is split once flat, so facets stay flat and only their borders bend"""
    G = S['poly']; nm = list(G['V']); ix = {k: i for i, k in enumerate(nm)}; V = [np.array(G['V'][k], float) for k in nm]; F = [[ix[k] for k in f.split()] for f in G['F']]
    E = {}   # consistent winding by flood fill
    for q, f in enumerate(F):
        for a, b in zip(f, f[1:]+f[:1]): E.setdefault((min(a, b), max(a, b)), []).append(q)
    bad = [(nm[a], nm[b], len(q)) for (a, b), q in E.items() if len(q) > 2]; assert not bad, bad
    seen = {0}; st = [0]
    while st:
        q = st.pop(); f = F[q]
        for a, b in zip(f, f[1:]+f[:1]):
            for r in E[(min(a, b), max(a, b))]:
                if r in seen: continue
                g = F[r]
                if (a, b) in list(zip(g, g[1:]+g[:1])): F[r] = g[::-1]
                seen.add(r); st.append(r)
    assert len(seen) == len(F), [' '.join(nm[i] for i in F[q]) for q in range(len(F)) if q not in seen]
    op = [(nm[a], nm[b]) for (a, b), q in E.items() if len(q) == 1 and (abs(V[a][1])+abs(V[b][1]) > 1e-6)]; S.setdefault('open_', op)
    W = {}
    for w, l in G['cr']:
        l = l.split()
        for a, b in zip(l, l[1:]):
            k = (min(ix[a], ix[b]), max(ix[a], ix[b])); assert k in E, (a, b); W[k] = w
    Q, cr, mid = F, W, None
    for _ in range(G.get('flat', 1)):
        M = {}; V2 = list(V); Q2 = []; c2 = {}
        for f in Q:
            ce = len(V2); V2.append(np.mean([V[i] for i in f], 0)); m = []
            for a, b in zip(f, f[1:]+f[:1]):
                k = (min(a, b), max(a, b))
                if k not in M:
                    M[k] = len(V2); V2.append((V[a]+V[b])/2)
                    if k in cr: c2[tuple(sorted((a, M[k])))] = c2[tuple(sorted((b, M[k])))] = cr[k]
                m.append(M[k])
            for i in range(len(f)): Q2.append((f[i], m[i], ce, m[i-1]))
        V, Q, cr = V2, Q2, c2
    return np.array(V), np.array(Q), cr, {}

def subdivide(V, Q, cr, level=3):
    """mirror to a full car, run OpenSubdiv, return the y>=0 half: limit positions, normals, triangles"""
    import bpy
    n = len(V); mid = V[:, 1] < 1e-6; idx = np.arange(n); m = np.where(mid, idx, -1); k = (~mid).nonzero()[0]; m[k] = n+np.arange(len(k)); W = np.concatenate([V, V[k]*[1, -1, 1]]); Q2 = np.concatenate([Q, m[Q][:, ::-1]])
    me = bpy.data.meshes.new('cage'); me.from_pydata(W.tolist(), [], Q2.tolist()); me.update(calc_edges=True); e = {tuple(sorted(x.vertices)): x.index for x in me.edges}
    at_ = me.attributes.new('crease_edge', 'FLOAT', 'EDGE'); c = np.zeros(len(me.edges))
    for (a, b), w in cr.items():
        for u, v in ((a, b), (m[a], m[b])): c[e[tuple(sorted((int(u), int(v))))]] = w
    at_.data.foreach_set('value', c)
    o = bpy.data.objects.new('cage', me); bpy.context.scene.collection.objects.link(o); s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = level; s.use_limit_surface = True; s.boundary_smooth = 'ALL'; s.quality = 5
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); q = ev.to_mesh(); N = len(q.vertices); P = np.empty(N*3); q.vertices.foreach_get('co', P); P = P.reshape(-1, 3); nn = np.empty(N*3); q.vertices.foreach_get('normal', nn); nn = nn.reshape(-1, 3)
    F = np.empty(len(q.loops), int); q.loops.foreach_get('vertex_index', F); F = F.reshape(-1, 4); ev.to_mesh_clear(); bpy.data.objects.remove(o)
    base = P[:n].copy()
    F = F[P[F][:, :, 1].mean(1) > 0]; u, i = np.unique(F, return_inverse=True); F = i.reshape(-1, 4); P, nn = P[u], nn[u]; P[np.abs(P[:, 1]) < 1e-4, 1] = 0; nn[P[:, 1] == 0, 1] = 0; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    if (nn[P[:, 2] > np.percentile(P[:, 2], 97)][:, 2]).mean() < 0: F = F[:, ::-1]; nn = -nn
    d = np.linalg.norm(P[F[:, 0]]-P[F[:, 2]], axis=1) <= np.linalg.norm(P[F[:, 1]]-P[F[:, 3]], axis=1)
    return P, nn, np.concatenate([F[d][:, [0, 1, 2]], F[d][:, [0, 2, 3]], F[~d][:, [0, 1, 3]], F[~d][:, [1, 2, 3]]]), base
def calm(P, N, T, pts, it=60):
    """fairing of the skin around cage poles: weighted bi-Laplacian flow, normals rebuilt from the faired faces"""
    if not pts: return P, N
    w = np.zeros(len(P))
    for x, y, z, r in pts: u = np.clip(1-np.linalg.norm(P-[x, y, z], axis=1)/r, 0, 1); w = np.maximum(w, u*u*(3-2*u))
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); dg = np.bincount(E.ravel(), minlength=len(P))[:, None].astype(float); w = w[:, None]*(P[:, 1:2] > 0)
    def L(F): a = np.zeros_like(F); np.add.at(a, E[:, 0], F[E[:, 1]]); np.add.at(a, E[:, 1], F[E[:, 0]]); return a/dg-F
    P = P.copy()
    for _ in range(it): d = L(P); P = P+w*(.5*d-.0*L(d)); P = P-w*.42*L(P)
    n = np.zeros_like(P); f = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); [np.add.at(n, T[:, k], f) for k in range(3)]; n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12; k = np.minimum(w*4, 1); N = N*(1-k)+n*k; return P, N/np.linalg.norm(N, axis=1, keepdims=True)
def shell(S, level=3, fit=2):
    if 'poly' in S:
        V, Q, cr, inf = poly(S); P, N, T, base = subdivide(V, Q, cr, max(1, level+S['poly'].get('up', 1))); inf['err'] = np.zeros(1); inf['cage'] = (V, Q); return (*calm(P, N, T, S.get('calm', [])), T, inf)
    V, Q, cr, inf = cage(S); tgt = V.copy(); lock = np.zeros(len(V), bool)
    for _ in range(fit):   # pull the limit surface back onto the measured lines
        *_, base = subdivide(V, Q, cr, 1); d = tgt-base; l = np.linalg.norm(d, axis=1, keepdims=True); V = V+d*np.minimum(1, .012/(l+1e-9))*.7; V[tgt[:, 1] < 1e-6, 1] = 0
    P, N, T, base = subdivide(V, Q, cr, level); P, N = calm(P, N, T, S.get('calm', [])); inf['err'] = np.linalg.norm(tgt-base, axis=1); inf['cage'] = (V, Q); P, N = swell(P, N, S.get('swell', [])); return P, N, T, inf
