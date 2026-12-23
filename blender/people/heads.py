"""The cast: 28 faces with hair. Skin tones are sRGB albedo. No head is modelled on a real person."""
import numpy as np, bpy
from mathutils.bvhtree import BVHTree
import body as B_, head as H_
from tri import Mesh, merge, sstep
from build import decimate, to_bl, weld, occlude, PART
_canon = {}
def _ring_t(): T, e = H_.template(); return T
def neckfit(b, sex):
    """from the jaw down, every neck of one sex flows into the same standard neck, so heads and outfits are interchangeable without a seam"""
    if sex not in _canon:
        _canon[sex] = 0; c = B_.Body(dict(sex=sex, age=.2, race={'asian': .34, 'caucasian': .33, 'african': .33}, prop=.35)); k = (1.75 if sex else 1.64)/c.height; _canon[sex] = (c.v*k-c.J['neck']*k)
    C = _canon[sex]; T = _ring_t(); D = B_.D; nk = D['w'][:, D['bones'].index('neck')]+D['w'][:, D['bones'].index('head')]; z = T[:, 2]; k = sstep(-.115, -.165, z)*sstep(-.40, -.275, z)*(np.abs(T[:, 0]) < .13); b.v += (C+b.J['neck']-b.v)*k[:, None]
f, m = 0, 1; A, C, F = 'asian', 'caucasian', 'african'
def fc(seed, **k):
    """random but plausible face: many small independent departures from the average"""
    r = np.random.RandomState(seed); g = lambda s=.45: float(np.clip(r.normal(0, s), -.9, .9)); q = {'nose/nose-scale-horiz': g(), 'nose/nose-scale-vert': g(.35), 'nose/nose-hump': g(.35), 'nose/nose-width2': g(.4), 'nose/nose-point-width': g(.4), 'nose/nose-volume': g(.3), 'nose/nose-scale-depth': g(.35), 'mouth/mouth-scale-horiz': g(.4), 'mouth/mouth-upperlip-volume': g(.4), 'mouth/mouth-lowerlip-volume': g(.4), 'mouth/mouth-scale-vert': g(.3), 'chin/chin-width': g(.4), 'chin/chin-height': g(.4), 'chin/chin-prominent': g(.4), 'chin/chin-bones': g(.4), 'head/head-fat': g(.35), 'head/head-scale-horiz': g(.3), 'head/head-scale-vert': g(.25), '{}-cheek/x': 0, 'forehead/forehead-scale-vert': g(.35), 'cheek/{}-cheek-bones': g(.5), 'cheek/{}-cheek-volume': g(.4), 'eyes/{}-eye-scale': g(.25), 'eyes/{}-eye-height2': g(.3)+.38, 'ears/{}-ear-scale': g(.3), 'ears/{}-ear-wing': g(.3), 'eyebrows/eyebrows-trans': (g(.2), 'down', 'up'), 'eyebrows/eyebrows-angle': (g(.08)+.34, 'down', 'up'), 'mouth/mouth-angles': (.62+abs(g(.12)), 'down', 'up'), 'eyes/{}-eye-trans': (g(.25), 'in', 'out')}
    q.pop('{}-cheek/x'); return {a: b for a, b in q.items() if ok(a)}
def ok(n): t = B_.D['tn']; n = n.format('l'); return any(n+s in t for s in ('-incr', '-up', '-out'))
K, DB, MB, LB, BL, AU, GR, WH = (.030, .026, .026), (.10, .065, .045), (.20, .13, .085), (.36, .25, .16), (.62, .48, .30), (.38, .16, .075), (.36, .34, .32), (.66, .62, .56)
CAST = {
 # name: sex, race, age, tone, hair colour, style
 'aoi': (f, A, .06, (.86, .69, .58), K, dict(comb='part', len=.20, n=360, bangs=.055, part=0, lift=.012, grav=.8, width=.016, sides=.17)),
 'ren': (m, A, .08, (.80, .62, .50), K, dict(comb='fwd', len=.060, n=420, bangs=.055, lift=.016, grav=.35, sides=.030, root=.7, width=.012, rough=.05)),
 'yuki': (f, A, .18, (.88, .72, .62), DB, dict(comb='tie', tie=[0, .105, -.015], bun=.034, n=300, lift=.006, width=.016, part=.02)),
 'kenji': (m, A, .42, (.74, .56, .44), K, dict(comb='side', len=.055, n=420, part=.035, lift=.010, sides=.018, grav=.3, width=.011)),
 'luca': (m, C, .12, (.72, .53, .41), DB, dict(comb='back', len=.075, n=420, lift=.020, sides=.028, grav=.35, root=.7, width=.012, curl=.0022, beard=.55)),
 'sofia': (f, C, .08, (.76, .57, .45), DB, dict(comb='part', len=.36, n=380, part=.02, lift=.016, grav=.75, width=.018, curl=.005, sides=.33)),
 'haru': (m, A, .02, (.84, .67, .55), DB, dict(comb='fwd', len=.095, n=440, bangs=.075, lift=.020, grav=.55, sides=.055, root=.6, width=.013, rough=.06)),
 'mei': (f, A, .02, (.90, .74, .64), K, dict(comb='tie', tie=[0, .110, .035], tail=.30, n=300, lift=.006, width=.016, part=0, bangs=.05)),
 'takeshi': (m, A, .68, (.76, .57, .45), GR, dict(comb='back', len=.045, n=400, lift=.008, sides=.015, grav=.3, root=.35, width=.010, weight=.3)),
 'fumiko': (f, A, .82, (.84, .68, .57), GR, dict(comb='tie', tie=[0, .10, -.01], bun=.030, n=300, lift=.008, width=.016, part=.0)),
 'shoji': (m, A, .90, (.78, .60, .48), WH, dict(style='buzz', cap=1)),
 'naomi': (f, A, .30, (.80, .61, .49), DB, dict(comb='part', len=.12, n=380, part=-.03, lift=.014, grav=.8, width=.016, sides=.11, curl=.003)),
 'marco': (m, C, .45, (.68, .49, .37), K, dict(comb='side', len=.05, n=420, part=-.035, lift=.012, sides=.018, grav=.3, width=.011, beard=.35, weight=.2)),
 'giulia': (f, C, .30, (.80, .62, .50), MB, dict(comb='tie', tie=[0, .112, .02], bun=.036, n=320, lift=.012, width=.017, part=.01, curl=.003)),
 'nonna': (f, C, .88, (.80, .63, .52), WH, dict(comb='part', len=.09, n=380, part=.02, lift=.022, grav=.6, width=.016, sides=.075, curl=.006, weight=.2)),
 'aldo': (m, C, .90, (.70, .51, .40), WH, dict(comb='side', len=.04, n=260, part=.03, lift=.008, sides=.020, grav=.35, width=.011, beard=.25)),
 'amara': (f, F, .10, (.42, .27, .19), K, dict(comb='coil', len=.060, n=640, lift=.02, width=.020, curl=.010)),
 'kwame': (m, F, .25, (.36, .23, .16), K, dict(style='buzz', cap=1, beard=.3)),
 'zola': (f, F, .28, (.50, .34, .24), DB, dict(comb='tie', tie=[0, .095, .065], bun=.048, n=340, lift=.004, width=.014, part=.0)),
 'jonas': (m, F, .05, (.46, .31, .22), K, dict(comb='coil', len=.026, n=640, lift=.01, width=.014, curl=.006)),
 'erik': (m, C, .28, (.86, .68, .58), BL, dict(comb='back', len=.085, n=430, lift=.018, sides=.030, grav=.35, root=.6, width=.013, beard=.6, light=1)),
 'ingrid': (f, C, .15, (.90, .73, .63), BL, dict(comb='part', len=.32, n=380, part=0, lift=.012, grav=.8, width=.018, sides=.30, light=1)),
 'freja': (f, C, .04, (.89, .71, .61), AU, dict(comb='tie', tie=[0, .112, .03], tail=.26, n=320, lift=.008, width=.016, part=.02, light=1)),
 'lars': (m, C, .62, (.82, .63, .53), GR, dict(comb='side', len=.05, n=420, part=.03, lift=.010, sides=.022, grav=.3, width=.012, beard=.75, light=1, weight=.2)),
 'astrid': (f, C, .66, (.87, .70, .60), GR, dict(comb='part', len=.13, n=380, part=-.02, lift=.014, grav=.8, width=.016, sides=.12, light=1)),
 'olav': (m, C, .06, (.88, .70, .60), LB, dict(comb='fwd', len=.05, n=430, bangs=.045, lift=.012, grav=.35, sides=.016, root=.6, width=.011, rough=.05, light=1)),
 'priya': (f, {'caucasian': .6, 'asian': .4}, .20, (.60, .42, .30), K, dict(comb='part', len=.34, n=380, part=0, lift=.010, grav=.85, width=.017, sides=.32)),
 'omar': (m, {'caucasian': .7, 'african': .3}, .35, (.60, .43, .32), K, dict(comb='side', len=.04, n=440, part=.03, lift=.010, sides=.016, grav=.3, width=.011, beard=.7)),
}
def build(n, work, seed):
    sex, race, age, tone, hc, st = CAST[n]; b = B_.Body(dict(sex=sex, age=age, race=race if isinstance(race, dict) else {race: 1}, prop=.35, face={**fc(seed), **st.get('face', {})}, weight=st.get('weight', 0))); k = (1.75 if sex else 1.64)/b.height; k = .5*k+.5*(.232/((b.J['headtop']-b.J['head'])[2]+.07))*1.0 if 0 else k; b.v *= k; b.J = {a: v*k for a, v in b.J.items()}; b.height *= k; neckfit(b, sex)
    look = dict(tone=tone, hair=hc, age=age, sex=sex, seed=seed, **{a: v for a, v in st.items()}); T, e = H_.template(); D = B_.D
    h = H_.Head(b, look, seed); vid = np.unique(np.concatenate([h.vid])); 
    # carry the lip mask through (Head.compact keeps vertex order)
    from scipy_free import nearest_index
    h.m.at['lip'] = D['m_lips'][nearest_index(T, h.m.at['t'])].astype(float); alb = h.paint(512); parts = [(h.m, PART['skin'], h.m.at['uv'], h.m.normals(), np.ones(len(h.m.v)))]
    for S in 'lr': # eyes: uv = position on the iris disc
        ef, _ = b.faces(f'helper-{S}-eye'); t = np.concatenate([ef[:, :3], ef[:, [0, 2, 3]]]); q = Mesh(b.v, t); q.compact(); c = q.v.mean(0); d = (q.v-c); r = np.linalg.norm(d, axis=1).max(); q.at['uv'] = np.stack([d[:, 0]/r*.5+.5, d[:, 2]/r*.5+.5], 1); kf = d[q.f][:, :, 1].mean(1) < r*.15; n0 = d/np.linalg.norm(d, axis=1, keepdims=True); q.at['n'] = n0; q.keep(kf); parts.append((q, PART['eye'], q.at['uv'], q.at['n'], np.ones(len(q.v))))
    cap = h.cap(); cards = h.hair(); neck = b.J['neck']; hair = []
    if cap is not None and look.get('cap', 1): hair.append((cap, PART['hair'], cap.at['uv'], cap.at['n'], np.full(len(cap.v), .62)))
    if cards is not None: hair.append((cards, PART['hair'], cards.at['uv']+np.array([2., 0]), cards.at['n'], cards.at['sh']))
    allm = merge([p[0] for p in parts]+([cards] if cards is not None else [])); bv = BVHTree.FromPolygons(allm.v.tolist(), allm.f.tolist()); fa = occlude(h.m.v, h.m.normals(), bv, 26, .12)[0]; fa = np.clip(fa*1.25, .12, 1); parts[0] = (*parts[0][:4], fa)
    W = b.W; bn = D['bones']; ni, hi = bn.index('neck'), bn.index('head'); out = []
    def wt(m, p):
        w = np.zeros((len(m.v), 36))
        if p == PART['skin'] and 'w' in m.at: q = m.at['w'].copy(); w[:, :24] = q
        else: w[:, hi] = 1
        w[:, 3] += np.delete(w, [3, ni, hi], 1).sum(1); s = w[:, [3, ni, hi]].copy(); w[:] = 0; w[:, [3, ni, hi]] = s; z = m.v[:, 2]; low = sstep(neck[2]+.02, neck[2]-.06, z) if p == PART['hair'] else 0*z; w = w*(1-low[:, None]); w[:, 3] += low; return w/np.maximum(w.sum(1, keepdims=True), 1e-6)
    def lod(level):
        L = []
        T0 = [3400, 1300, 420, 110][level]
        fm, p, uv, nn, ao = parts[0]
        o = to_bl(fm, h.corners()); v, t, uu = decimate(o, T0); bpy.data.objects.remove(o); vi, uvv, ff = weld(v, t, uu); vv = v[vi]; sb = BVHTree.FromPolygons(fm.v.tolist(), fm.f.tolist()); wn = wt(fm, p); q = [sb.find_nearest(tuple(x)) for x in vv]; tri = fm.f[[a[2] for a in q]]; d = np.linalg.norm(fm.v[tri]-vv[:, None], axis=2); w = 1/(d+1e-4)**2; w /= w.sum(1, keepdims=True); G = lambda a: (a[tri]*w.reshape(w.shape+(1,)*(a.ndim-1))).sum(1); n1 = G(nn); L.append((vv, n1/np.linalg.norm(n1, axis=1, keepdims=True), uvv, G(wn), np.full(len(vv), p), G(ao), ff))
        if level < 2:
            for m2, p2, uv2, n2, a2 in parts[1:]: L.append((m2.v, n2, uv2, wt(m2, p2), np.full(len(m2.v), p2), a2, m2.f))
        if level < 2 and h.hairy:
            cp = hair[0] if cap is not None else None
            if cp: L.append((cp[0].v, cp[3], cp[2]*0+np.array([2.02, .5]), wt(cp[0], cp[1]), np.full(len(cp[0].v), 1), cp[4], cp[0].f)) if level == 0 else None
            if level == 1 and cp: o = to_bl(cp[0], cp[2][cp[0].f]); v, t, uu = decimate(o, 260); bpy.data.objects.remove(o); n3 = Mesh(v, t).normals(); L.append((v, n3, np.tile([2.02, .5], (len(v), 1)), wt(Mesh(v, t), 1), np.full(len(v), 1), np.full(len(v), .62), t))
            hc2 = h.hair(1, 1) if level == 0 else h.hair(.45, 1.7)
            if hc2 is not None: L.append((hc2.v, hc2.at['n'], hc2.at['uv']+np.array([2., 0]), wt(hc2, 1), np.full(len(hc2.v), 1), hc2.at['sh'], hc2.f))
        elif h.hairy:
            s = hair[-1][0]; hu = h.hull(s, *((18, 11) if level == 2 else (10, 6))); n3 = hu.normals(); 
            if (n3*(hu.v-h.c)).sum() < 0: hu.f = hu.f[:, ::-1]; n3 = -n3
            L.append((hu.v, n3, np.tile([2.02, .5], (len(hu.v), 1)), wt(hu, 1), np.full(len(hu.v), 1), np.full(len(hu.v), .85), hu.f))
        F_, o = [], 0
        for q in L: F_.append(q[6]+o); o += len(q[0])
        return dict(zip(('v', 'n', 'uv', 'w', 'part', 'ao', 'f'), [np.concatenate([q[i] for q in L]) for i in range(6)]+[np.concatenate(F_)]))
    R = [lod(i) for i in range(4)]
    for r in R: r['v'] = r['v']-neck
    np.savez(f'{work}/out/head_{n}.npz', light=st.get('light', 0), sex=sex, tone=tone, hair=hc, age=age, headj=b.J['head']-neck, top=b.J['headtop']-neck, eye=h.c-neck, albedo=(alb*255+.5).astype('u1'), **{f'{k}{i}': a for i, L in enumerate(R) for k, a in L.items()}); print('BUILT head', n, [len(r['f']) for r in R], [len(r['v']) for r in R], flush=True)
