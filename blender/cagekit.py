"""Compact writing of a body cage: character lines as numbers over common stations (see cage_toro.py)."""
def rows(XS, FY, RY, L):
    """L: bottom..top, each (front xs, front zs, front corner (x,y,z), side ys, side zs, rear corner, rear zs, rear xs); FY / RY = y of the front / rear columns, centre first"""
    out = []
    for fx, fz, fc, ys, zs, rc, rz, rx in L:
        assert len(ys) == len(zs) == len(XS) and len(fx) == len(fz) == len(FY) and len(rx) == len(rz) == len(RY), (len(ys), len(zs), len(XS))
        p = [(x, y, z) for x, y, z in zip(fx, FY, fz)]+[fc]+list(zip(XS, ys, zs))+[rc]+[(x, y, z) for x, y, z in zip(rx[::-1], RY[::-1], rz[::-1])]; out.append(dict(p=p, cf=fc[:2], cr=rc[:2]))
    return out
sym = lambda P: P+[(a, -b) for a, b in P[::-1] if b > 0]

def inside(poly, i, j, sign=0, ax=0, lim=0.):
    """mat rule: True for triangles whose centre lies in the outline; i,j = coordinate indices of the view, sign*c[ax] > lim picks the end of the car"""
    import numpy as np
    P = np.array(poly, float); Q = np.roll(P, -1, 0)
    def f(c):
        x, y = (abs(c[i]) if i == 1 else c[i]), (abs(c[j]) if j == 1 else c[j])
        if sign and sign*c[ax] < lim: return False
        k = (P[:, 1] > y) != (Q[:, 1] > y); return bool(k.any()) and bool((x < (Q[k, 0]-P[k, 0])*(y-P[k, 1])/(Q[k, 1]-P[k, 1])+P[k, 0]).sum() % 2)
    return f
def retune(CAGE, PANELS, SPEC, HERO, fx, fy, fz):
    """move a finished cage and everything drawn on it: fx(x), fy(x, y), fz(z). Returns the new four."""
    P3 = lambda p: (fx(p[0]), fy(p[0], p[1]), fz(p[2])); XZ = lambda p: (fx(p[0]), fz(p[1])); YZ = lambda x: lambda p: (fy(x, p[0]), fz(p[1])); XY = lambda p: (fx(p[0]), fy(p[0], p[1]))
    V = {'front': YZ(1.8), 'rear': YZ(-2.), 'side': XZ, 'top': XY}; num = lambda q: isinstance(q, (int, float))
    def sh(view, s):
        f = V[view]
        if s and s[0] == 'c': return ('c',)+tuple(f(s[1:3]))+tuple(s[3:])
        return type(s)(f(q) if isinstance(q, (tuple, list)) and len(q) == 2 and num(q[0]) and num(q[1]) else q for q in s)
    CAGE = dict(CAGE); C = dict(CAGE['poly']); C['V'] = {k: P3(v) for k, v in C['V'].items()}; CAGE['poly'] = C
    Z = lambda d: {k: (fz(v) if k in ('z0', 'z1') else v) for k, v in d.items()}
    PANELS = dict(PANELS); PANELS['open'] = [(a, v, sh(v, s), Z(d)) for a, v, s, d in PANELS['open']]; PANELS['lines'] = [(l[0], sh(l[0], l[1]))+tuple(Z(d) if 'loop' not in d else d for d in l[2:]) for l in PANELS.get('lines', [])]
    for q in PANELS['open']:
        if 'plate' in q[3]: q[3]['plate'] = [tuple(V[q[1]](p[:2]))+tuple(p[2:]) for p in q[3]['plate']]
    SPEC = dict(SPEC); SPEC['H'] = fz(SPEC['H']); SPEC['roof'] = [XZ(p) for p in SPEC['roof']]; SPEC['top'] = [XZ(p) for p in SPEC['top']]; SPEC['ws'] = tuple(map(fx, SPEC['ws'])); SPEC['rw'] = tuple(map(fx, SPEC['rw']))
    for k in ('plate', 'emb'): SPEC[k] = [(p[0],)+tuple(V[p[0]](p[1:3]))+tuple(p[3:]) for p in SPEC.get(k, [])]
    SPEC['txt'] = [(p[0], p[1])+tuple(V[p[0]](p[2:4]))+tuple(p[4:]) for p in SPEC.get('txt', [])]
    H = dict(HERO); H['wipers'] = [tuple(XY(p) for p in w) for w in H['wipers']]
    for k in ('head', 'fogs'): H[k] = [(p[0],)+tuple(YZ(1.8)(p[1:3]))+tuple(p[3:]) for p in H.get(k, [])]
    H['strips'] = [(p[0], [V[p[0]](q) for q in p[1]])+tuple(p[2:]) for p in H.get('strips', [])]; H['ex'] = [dict(e, at=P3(e['at'][:3])+tuple(e['at'][3:])) for e in H.get('ex', [])]
    H['loft'] = [dict(l, rows=[(fy(l['rows'][0][1][0][0], y), [XZ(p) for p in s]) for y, s in l['rows']]) for l in H.get('loft', [])]
    if H.get('mir'): m = dict(H['mir']); m['c'] = P3(m['c']); m['foot'] = P3(m['foot']); m['sail'] = [XZ(p) for p in m.get('sail', [])] or None; H['mir'] = {k: v for k, v in m.items() if v is not None}
    H['handle'] = [dict(h, x0=fx(h['x0']), x1=fx(h['x1']), z=fz(h['z'])) for h in H.get('handle', [])]
    if H.get('wing'): w = dict(H['wing']); w['le'] = XZ(w['le']); w['hw'] = fy(-2., w['hw']); w['end'] = [XZ(p) for p in w.get('end', [])]; w['endy'] = fy(-2., w['endy']) if 'endy' in w else 0; w['bolts'] = [XZ(p) for p in w.get('bolts', [])]; H['wing'] = w
    return CAGE, PANELS, SPEC, H
