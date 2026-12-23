"""Stage 5 (CPU): facade and street modules, two levels of detail. Local axes: +z out of the wall, +x right, +y up. E=1 marks verts that take the instance tint. -> work/lib_a.npz"""
import numpy as np
from geo import Mesh, hexc
import layout as L
I3 = np.eye(3); rng = np.random.default_rng(77); LIB = {}
def bx(m, x0, x1, y0, y1, z0, z1, C, La, E=0, faces='xXyYZ', seg=0): m.box(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), I3, ((x1-x0)/2, (y1-y0)/2, (z1-z0)/2), C, La, seg, faces, E=E)
def rotbox(m, piv, ang, x0, x1, y0, y1, z0, z1, C, La, E=0, faces='xXyYzZ'):
    c, s = np.cos(ang), np.sin(ang); A = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]); o = np.array(piv)+A[0]*(x0+x1)/2+A[1]*(y0+y1)/2+A[2]*(z0+z1)/2; m.box(o, A, ((x1-x0)/2, (y1-y0)/2, (z1-z0)/2), C, La, 0, faces, E=E)
TR, FR = '#efe6d4', '#f2ede2'
def glazing(m, w, h, d, lod, mull=True, bars=2):
    m.quad((-w/2, 0, -d+.03), (w, 0, 0), (0, h, 0), '#ffffff', 'glass')
    if lod: return
    f = .055; z0, z1 = -d+.03, -d+.09
    for a, b, c, e in ((-w/2, -w/2+f, 0, h), (w/2-f, w/2, 0, h), (-w/2+f, w/2-f, 0, f+.02), (-w/2+f, w/2-f, h-f, h)): bx(m, a, b, c, e, z0, z1, FR, 'plain', faces='xXyYZ')
    if mull: bx(m, -.035, .035, f, h-f, z0, z1+.015, FR, 'plain', faces='xXZ')
    for k in range(1, bars+1): y = h*k/(bars+1); bx(m, -w/2+f, w/2-f, y-.014, y+.014, z0, z1-.02, FR, 'plain', faces='yYZ')
def surround(m, w, h, lod, sill=True, t=.13):
    z = .035
    for a, b, c, e in ((-w/2-t, -w/2, 0, h+t), (w/2, w/2+t, 0, h+t), (-w/2, w/2, h, h+t)): bx(m, a, b, c, e, -.01, z, TR, 'plain', faces='xXyYZ' if not lod else 'Z')
    if sill: bx(m, -w/2-.18, w/2+.18, -.09, 0., -.02, .12, '#e9dfcb', 'plain', faces='xXyYZ' if not lod else 'YZ')
def shutter(m, side, w, h, ang, lod):
    """leaf hinged on the reveal; ang 0 = shut across the opening, pi = folded back on the wall"""
    s = side; piv = (s*w/2, 0, .045 if ang > 2 else .0); lw = w/2-.005; a = ang if s > 0 else -ang; a0 = np.pi if s > 0 else 0.; an = a0-a if s > 0 else a0-a
    an = (np.pi+ang*-1) if s > 0 else -(-ang)*1.0
    # direction along the leaf from the hinge
    th = np.pi-ang if s > 0 else ang; d = np.array([np.cos(th), 0, np.sin(th)]) if True else 0; n = np.array([-d[2], 0, d[0]]); n = n if s < 0 else -n; o = np.array(piv)
    if lod: m.quad(o if s < 0 else o+d*lw, d*lw*(1 if s < 0 else -1), (0, h, 0), '#ffffff', 'slats', E=1); return
    t = .034
    ax = np.array([d if s < 0 else -d, [0, 1, 0], n]); c = o+d*lw/2; f = .07
    m.box(c+[0, h/2, 0], ax, (lw/2-f*.8, h/2-f*.8, t*.28), '#ffffff', 'slats', faces='zZ', E=1)
    for u in (f/2, lw-f/2): m.box(o+d*u+[0, h/2, 0], ax, (f/2, h/2, t/2), '#f2f2f2', 'plain', E=1)
    for v in (f/2, h/2, h-f/2): m.box(c+[0, v, 0], ax, (lw/2-f, f/2, t/2), '#f2f2f2', 'plain', faces='yYzZ', E=1)
def module(name, near=None, far=None):
    def deco(f):
        for lod in (0, 1):
            m = Mesh(); r = f(m, lod)
            if r is None: LIB[name+('_l' if lod else '')] = m.arrays()
        return f
    return deco
HNG = {}
def style(m, w, h, st, lod, sill):
    """what sits round the opening: 0 flat band, 1 cornice hood, 2 keystone and ears, 3 pediment, 4 bare with a deep sill"""
    if st in (0, 1): surround(m, w, h, lod, sill)
    if st == 2: surround(m, w, h, lod, sill, .19); bx(m, -.11, .11, h-.02, h+.30, 0, .09, TR, 'plain')
    if st == 3: surround(m, w, h, lod, sill, .10)
    if st == 4: bx(m, -w/2-.10, w/2+.10, -.13, 0, -.02, .17, '#ded2bb', 'ashlar'); return
    if lod: return
    if st == 1: bx(m, -w/2-.26, w/2+.26, h+.22, h+.30, 0, .20, TR, 'plain'); bx(m, -w/2-.17, w/2+.17, h+.12, h+.22, 0, .11, TR, 'plain')
    if st == 3:
        y0 = h+.10; bx(m, -w/2-.24, w/2+.24, y0, y0+.06, 0, .15, TR, 'plain'); t = w/2+.24; m.add([(-t, y0+.06, .10), (t, y0+.06, .10), (0, y0+.36, .10)], (0, 0, 1), [[0, 0], [1, 0], [.5, .3]], TR, 'plain', [[0, 1, 2]])
        for q in (-1, 1): d = np.array([q*t, -.30, 0]); l = np.linalg.norm(d); d /= l; m.box(np.array([q*t/2, y0+.23, .08]), [d, np.cross([0, 0, 1.], d), [0, 0, 1.]], (l/2, .035, .09), TR, 'plain')
def winlike(name, w, h, d, shut, sill=True, bars=2, st=0, mull=True):
    for lod in (0, 1):
        m = Mesh(); glazing(m, w, h, d, lod, mull, bars); style(m, w, h, st, lod, sill); n0 = m.n
        for q in ((-1, 1) if shut else ()): shutter(m, q, w, h, P-.03, lod)
        v, t = m.arrays(); hg = np.zeros(len(v)); hg[n0:] = v[n0:, 0]-np.sign(v[n0:, 0])*w/2; hg[n0:] += np.sign(v[n0:, 0])*.004; k = name+('_l' if lod else ''); LIB[k] = (v, t); HNG[k] = hg
P = np.pi
winlike('win', .96, 1.46, .22, True, st=0); winlike('winh', .96, 1.46, .22, True, st=1, bars=1); winlike('winc', .96, 1.46, .22, True, st=2, bars=3); winlike('wind', .96, 1.46, .22, True, st=3, bars=2); winlike('wine', .96, 1.46, .22, True, st=4, bars=0); winlike('winS', .66, .8, .22, False, bars=1, st=4); winlike('winT', .66, .8, .22, True, bars=0, st=0, mull=False)
winlike('fd', 1.06, 2.28, .22, True, sill=False, bars=3); winlike('fdc', 1.06, 2.28, .22, True, sill=False, bars=2, st=1); winlike('fdd', 1.06, 2.28, .22, True, sill=False, bars=4, st=2)
@module('door')
def _(m, lod):
    w, h = 1.16, 2.34; surround(m, w, h, lod, False, .17); bx(m, -w/2, w/2, 0, .05, -.24, .12, '#cfc5b3', 'plain')
    if lod: m.quad((-w/2, .05, -.16), (w, 0, 0), (0, h-.05, 0), '#e0e0e0', 'wood', E=1); return
    m.quad((-w/2, h-.42, -.17), (w, 0, 0), (0, .42, 0), '#ffffff', 'glass'); bx(m, -w/2, w/2, h-.46, h-.40, -.2, -.10, '#e0e0e0', 'plain', 1)
    for s in (-1, 1):
        x0, x1 = (-w/2, -.006) if s < 0 else (.006, w/2); bx(m, x0, x1, .05, h-.46, -.2, -.14, '#e4e4e4', 'wood', 1, 'xXYZ')
        for y0, y1 in ((.18, .78), (.92, 1.72)): bx(m, x0+.09, x1-.09, y0, y1, -.15, -.118, '#f4f4f4', 'plain', 1); bx(m, x0+.14, x1-.14, y0+.05, y1-.05, -.13, -.10, '#dcdcdc', 'plain', 1)
        m.tube([(s*.07, .98, -.14), (s*.07, .98, -.07), (s*.07, 1.10, -.06)], .014, '#caa24a', 'metal', 5)
def crate(m, x, y, z, fruit, s=.36, n=9):
    bx(m, x-.03, x+s, y, y+.16, z-.12, z+.16, '#c79a62', 'wood', 0, 'xXZ')
    for i in range(n): a, b = (i % 3+.5)/3, (i//3+.5)/3; m.lathe((x+.03+a*(s-.09), y+.17, z-.1+b*.24), [(.0, -.05), (.05, -.02), (.056, .02), (.03, .055), (0, .062)], hexc(fruit)*rng.uniform(.85, 1.08), 'plain', 6)
@module('shop')
def _(m, lod):
    w, h = 2.5, 2.55; surround(m, w, h, lod, False, .14); bx(m, -w/2, w/2, 0, .42, -.24, -.10, '#e6e6e6', 'wood', 1, 'YZ'); m.quad((-w/2, .42, -.17), (w, 0, 0), (0, h-.42, 0), '#fff1d6', 'glass', E=1)
    if lod: return
    for x in (-w/2+.04, -.52, .52, w/2-.04): bx(m, x-.035, x+.035, .0, h, -.2, -.08, '#ececec', 'plain', 1)
    bx(m, -w/2, w/2, h-.42, h-.36, -.2, -.08, '#ececec', 'plain', 1)
SH = lambda m: bx(m, -1.13, .95, .42, .46, -.1, .20, '#b98a5a', 'wood', 0, 'xXyYZ')
def sill(name, f):
    @module(name)
    def _(m, lod): SH(m); (not lod) and f(m)
def tray(m, x, c, n, r, h, w=.44):
    bx(m, x, x+w, .46, .52, -.08, .19, '#c79a62', 'wood', 0, 'xXZ'); [m.lathe((x+.05+(i % 4)*(w-.1)/3, .50, -.04+(i//4)*.085), [(0, 0), (r, h*.25), (r*.92, h*.7), (0, h)], hexc(c[i % len(c)])*rng.uniform(.85, 1.1), 'plain', 6) for i in range(n)]
sill('sillA', lambda m: [crate(m, -1.13+k*.42, .47, .02, c) for k, c in enumerate(('#e8c22a', '#d8642c', '#7f9a3c'))])
sill('sillB', lambda m: [crate(m, -1.08+k*.52, .47, .02, c, .42) for k, c in enumerate(('#b8261e', '#4a2446', '#d8b84a', '#5f8a34'))])
sill('sillC', lambda m: [crate(m, -1.13+k*.62, .47, .02, '#ecc92e', .5, 9) for k in range(3)])
sill('sillD', lambda m: [tray(m, -1.1+k*.5, c, 12, .045, .05) for k, c in enumerate((['#c98a48', '#b87838'], ['#d8a860'], ['#a8622c', '#c98a48'], ['#e0bc80']))])
sill('sillE', lambda m: [m.lathe((-1.02+k*.24, .46, .05), [(.05, 0), (.075+.02*(k % 2), .05), (.085-.03*(k % 3 == 0), .13+.05*(k % 3)), (.04, .16+.05*(k % 3)), (.05, .18+.05*(k % 3))], ['#2f6f9a', '#f0e8d4', '#e0b83a', '#3f8a7a', '#c8603a'][k % 5], 'plain', 9) for k in range(8)])
sill('sillF', lambda m: [(m.lathe((-.98+k*.30, .46, .05), [(.05, 0), (.075, .12), (.082, .12), (.07, .115), (0, .11)], '#b8623c', 'plain', 9), [m.tube([(-.98+k*.30, .57, .05), (-.98+k*.30+.09*np.cos(t), .72+.03*np.sin(3*t), .05+.08*np.sin(t))], [.012, .035], [['#5f7f3a', '#6f8f46'], ['#4f7f4a', '#7a9a5a']][k % 2][int(t) % 2], 'plain', 4) for t in np.arange(7)*.9]) for k in range(7)])
sill('sillG', lambda m: [bx(m, -1.08+k*.215, -1.08+k*.215+.17, .46, .46+.05+.035*((k*5) % 4), -.05, .13, ['#8a2f26', '#2f4a5f', '#c9a85a', '#4f5f3a', '#e4dcc8', '#5a3a4a'][(k*5) % 6], 'plain', 0) for k in range(9)])
@module('shopglow')
def _(m, lod):
    w, h = 2.0, 2.5; m.quad((-w/2, .40, .03), (w, 0, 0), (0, 2.1, 0), '#ffe2b0', 'glass', E=1); bx(m, -w/2, w/2, 0, .40, .02, .05, '#e6e6e6', 'wood', 1, 'YZ')
    if lod: return
    for x in (-w/2, -.5, .5, w/2): bx(m, x-.04, x+.04, 0, h+.05, 0, .09, '#e8e8e8', 'plain', 1)
    for y in (.02, .62, 1.95, h+.03): bx(m, -w/2, w/2, y-.04, y+.04, 0, .08, '#e8e8e8', 'plain', 1)
def cloth(m, x, y, z, w, h, col, seed, La='fabric', sway=.05, E=0):
    r = np.random.default_rng(seed); a, b = (5, 5) if sway > 0 else (3, 2); u, v = np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing='ij'); ph = r.uniform(0, 6); G = np.stack([x+u*w, y-v*h-.03*np.sin(u*P)*1., z+np.sin(u*7+ph)*sway*v+.04*v*np.sin(ph)], -1); m.grid(G, np.stack([u*w, v*h], -1), col, La, E=E); m.grid(G, np.stack([u*w, v*h], -1), col, La, flip=True, E=E)
IRON = '#232627'
def scroll(m, c, r, s, z, n=9): a = np.linspace(0, 1.65*np.pi, n); rr = r*(1-.55*np.linspace(0, 1, n)); m.tube(np.stack([c[0]+s*np.sin(a)*rr, c[1]+np.cos(a)*rr, np.full(n, z)], 1), .007, IRON, 'metal', 3)
def rail(m, pts, h, lod, fancy):
    rail_(m, pts, h, lod, fancy)
def towels(m, w, dp, y, lod):
    """things people hang over the rail; the shader shows a few and dyes them"""
    HB = []
    for i, x in enumerate((-w*.36, -.12, w*.24)):
        for z, s_ in ((dp+.02, 1), (dp-.10, -1)): n0 = m.n; cloth(m, x-.12, y+.03, z, .42, .62 if s_ > 0 else .4, '#ffffff', 40+i, sway=.02, E=.525+.035*(9+i)); HB.append((n0, m.n, y+.03))
    return HB
def rail_(m, pts, h, lod, fancy):
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.array(a, float), np.array(b, float); d = b-a; l = np.linalg.norm(d); d /= l; ax = np.array([d, [0, 1, 0], np.cross(d, [0, 1, 0])]); mid = (a+b)/2
        for y, t in ((h, .022), (.10, .013)): m.box(mid+[0, y, 0], ax, (l/2+.02, t*.6, t), IRON, 'metal', **({} if not lod else dict(faces='zZY')))
        k = max(2, int(l/(.115 if not lod else .62)))
        for i in range(k+1): p = a+d*l*i/k; m.box(p+[0, h/2+.05, 0], ax, (.0065 if not lod else .016, h/2-.05, .0065), IRON, 'metal', faces='xXzZ' if not lod else 'zZ')
        if fancy and not lod and abs(d[0]) > .5:
            for i in range(0, k-1, 2): p = a+d*l*(i+1)/k; scroll(m, (p[0]-.03, h*.62), .05, 1, p[2]); scroll(m, (p[0]+.03, h*.40), .05, -1, p[2])
def balcony(name, w, dp, fancy, lay):
    for lod in (0, 1):
        m = Mesh(); bx(m, -w/2, w/2, -.13, 0, 0, dp, TR, 'plain'); bx(m, -w/2-.03, w/2+.03, -.05, .0, 0, dp+.03, '#fbf4e6', 'plain')
        if not lod:
            m.quad((-w/2, .003, dp), (w, 0, 0), (0, 0, -dp), '#d8a080', 'basolato')
            for x in (-w/2+.2, 0, w/2-.2):
                t = np.linspace(0, 1, 7); P1 = np.stack([np.full(7, x), -.13-.42*(1-t)**.6*0-.42*(1-np.sin(t*P/2)), .02+(dp-.14)*t], 1); top = P1.copy(); top[:, 1] = -.12
                for s in (-1, 1): G = np.stack([P1+[s*.055, 0, 0], top+[s*.055, 0, 0]], 1); m.grid(G, G[..., [2, 1]], TR, 'plain', N=(s, 0, 0), flip=s > 0)
                G = np.stack([P1-[.055, 0, 0], P1+[.055, 0, 0]], 1); m.grid(G, G[..., [0, 2]], TR, 'plain')
        rail(m, [(-w/2+.04, 0, .02), (-w/2+.04, 0, dp-.04), (w/2-.04, 0, dp-.04), (w/2-.04, 0, .02)], 1.0, lod, fancy); HB = towels(m, w, dp, 1.0, lod) if not lod else []; seal(m, name, lod, HB)
def seal(m, name, lod, HB):
    v, t = m.arrays(); k = name+('_l' if lod else ''); hg = np.where(np.isin(v[:, 11], [15]), v[:, 1]+.002, 0.); v[v[:, 11] == 15, 12] = 1.; v[v[:, 11] == 15, 8:11] = 255
    for a, b, y in HB: hg[a:b] = v[a:b, 1]-y-.001
    LIB[k] = (v, t); HNG[k] = hg
balcony('balcony', 1.75, .92, True, 0); balcony('balcony2', 2.1, .95, False, 0)
for lod in (0, 1): # masonry balcony: balusters under a stone rail
    m = Mesh(); w, dp = 2.0, .95; bx(m, -w/2, w/2, -.16, 0, 0, dp, TR, 'plain'); bx(m, -w/2-.05, w/2+.05, -.05, .02, 0, dp+.05, '#fbf4e6', 'plain'); bx(m, -w/2+.0, w/2, .88, 1.0, dp-.17, dp+.02, TR, 'plain')
    for q in (-1, 1): bx(m, q*(w/2-.08)-.08, q*(w/2-.08)+.08, 0, .9, dp-.16, dp, TR, 'plain'); bx(m, q*(w/2-.08)-.07, q*(w/2-.08)+.07, .88, 1.0, 0, dp-.1, TR, 'plain')
    for x in np.linspace(-w/2+.27, w/2-.27, 7 if not lod else 4): m.lathe((x, 0, dp-.08), [(.06, 0), (.035, .1), (.075, .30), (.03, .58), (.06, .88)], TR, 'plain', 7) if not lod else bx(m, x-.05, x+.05, 0, .88, dp-.13, dp-.03, TR, 'plain', faces='xXZ')
    for x in (-.6, .6): bx(m, x-.09, x+.09, -.42, -.12, 0, .55, TR, 'plain')
    seal(m, 'balcony3', lod, towels(m, w, dp-.02, 1.0, lod) if not lod else [])
CL = ['#f7f4ec', '#e8e4d8', '#7fa3bd', '#c8574a', '#f0d27a', '#ffffff', '#5b7f86', '#e7b7a6', '#31445a', '#dfe6ea']
def laundry(name, w, z, items, seed, posts=False):
    r = np.random.default_rng(seed)
    for lod in (0, 1):
        m = Mesh(); DR = []
        if posts:
            for x in (-w/2, w/2): m.tube([(x, 0, z), (x, 1.9, z)], .03, '#8a8d8c', 'metal', 5)
        x = -w/2+.08; k = 0; y = 1.8 if posts else 0
        while x < w/2-.3 and k < items: ww = r.uniform(.28, .75); ww = min(ww, w/2-.05-x); n0 = m.n; hh = r.uniform(.45, .95); cloth(m, x, y, z, ww, hh, '#ffffff', k+seed, sway=.05 if not lod else 0., E=.525+.035*(k % 12)); DR.append((n0, m.n, y)); x += ww+r.uniform(.03, .12); k += 1
        if not lod: m.tube([(-w/2, y+.01, z), (0, y-.02, z), (w/2, y+.01, z)], .006, '#dddddd', 'plain', 3); [m.tube([(s*w/2, y, 0), (s*w/2, y, z)], .008, IRON, 'metal', 3) for s in (-1, 1) if not posts]
        v, t = m.arrays(); hg = np.zeros(len(v)); 
        for i0, i1, yy in DR: hg[i0:i1] = v[i0:i1, 1]-yy-.001
        k = name+('_l' if lod else ''); LIB[k] = (v, t); HNG[k] = hg
laundry('laundryw', 1.5, .42, 5, 3); laundry('laundryb', 1.8, .05, 5, 9); laundry('laundryr', 4.6, 0, 12, 14, True)
def awn(name, w, dp, drop):
    for lod in (0, 1):
        m = Mesh(); k = 6 if lod else int(w/.22); u = np.linspace(0, 1, k*1+1)
        for i in range(k):
            x0, x1 = -w/2+w*u[i], -w/2+w*u[i+1]; c = '#f6f1e4' if i % 2 else '#ffffff'; e = 0 if i % 2 else 1; t = np.linspace(0, 1, 4 if not lod else 2); zz, yy = dp*t, -drop*t-.06*np.sin(t*P); G = np.stack([np.stack([np.full_like(t, x), yy, zz], 1) for x in (x0, x1)]); UV = np.stack([np.broadcast_to(np.array([[x0], [x1]]), (2, len(t))), np.broadcast_to(t*dp, (2, len(t)))], -1); m.grid(G, UV, c, 'fabric', flip=True, E=e); m.grid(G-[0, .012, 0], UV, c, 'fabric', E=e)
            s = 1 if lod else 5; tt = np.linspace(0, 1, s+1); low = np.stack([x0+(x1-x0)*tt, -drop-.16-.05*np.sin(tt*P), np.full(s+1, dp)], 1); top = low.copy(); top[:, 1] = -drop; G = np.stack([low, top], 1); m.grid(G, G[..., :2], c, 'fabric', N=(0, 0, 1), E=e); m.grid(G, G[..., :2], c, 'fabric', N=(0, 0, -1), flip=True, E=e)
        if not lod: [m.tube([(s*w/2, -.6, .02), (s*w/2, -drop, dp)], .012, '#d8d8d8', 'metal', 4) for s in (-1, 1)]
        LIB[name+('_l' if lod else '')] = m.arrays()
awn('awnS', 1.6, .85, .42); awn('awning', 3.0, 1.35, .55)
def lamp(m, c, s, lod, e=.75):
    x, y, z = c; k = 6 if not lod else 4; m.lathe((x, y, z), [(.05*s, -.20*s), (.085*s, .06*s)], '#ffd08a', 'emit', k, E=e)
    if not lod:
        m.lathe((x, y, z), [(.095*s, .06*s), (.13*s, .065*s), (.06*s, .15*s), (.02*s, .19*s), (.0, .21*s)], IRON, 'metal', 6); m.lathe((x, y, z), [(0, -.24*s), (.055*s, -.22*s), (.058*s, -.19*s)], IRON, 'metal', 6)
        for i in range(6): t = i*P/3; m.tube([(x+.055*s*np.cos(t), y-.2*s, z+.055*s*np.sin(t)), (x+.092*s*np.cos(t), y+.065*s, z+.092*s*np.sin(t))], .006*s, IRON, 'metal', 3)
@module('walllamp')
def _(m, lod):
    a = np.linspace(0, P, 8); 
    if not lod: m.tube(np.stack([a*0, .22+.14*np.sin(a), .26-.24*np.cos(a)*1.0-.02], 1), .013, IRON, 'metal', 5); bx(m, -.05, .05, .05, .32, -.01, .03, IRON, 'metal')
    lamp(m, (0, .02, .48), .8, lod)
@module('lantern')
def _(m, lod): m.tube([(0, 0, 0), (0, -.35, 0)], .008, IRON, 'metal', 3); lamp(m, (0, -.55, 0), 1.0, lod)
@module('ac')
def _(m, lod):
    bx(m, -.4, .4, 0, .56, .06, .36, '#d8d5cc', 'metal')
    if not lod: m.lathe((0, 0, 0), [(.01, 0), (.01, .01)], '#888888', 'plain', 3); [bx(m, -.32, .2, .08+i*.055, .095+i*.055, .36, .365, '#6e6e6a', 'plain') for i in range(8)]
@module('pergola')
def _(m, lod):
    w, d, h = 3.6, 2.8, 2.35
    for x in (-w/2, w/2):
        for z in (-d/2, d/2): bx(m, x-.06, x+.06, 0, h, z-.06, z+.06, '#a87c50', 'wood', faces='xXzZ')
    for z in (-d/2, d/2): bx(m, -w/2-.3, w/2+.3, h, h+.14, z-.05, z+.05, '#a87c50', 'wood', faces='xXyYzZ')
    for i in range(9): x = -w/2+w*i/8; bx(m, x-.035, x+.035, h+.14, h+.23, -d/2-.3, d/2+.3, '#b48a5e', 'wood', faces='xXyYzZ')
    for i in range(3): bx(m, -.9+i*.02, .9, .0, .44, -.3, .3, '#c9b08a', 'wood', faces='xXYzZ') if i == 0 else None
TC = '#c0714a'
def potg(m, c, s, col=TC, k=10, E=0): m.lathe(c, np.array([(.12, 0), (.15, .05), (.20, .30), (.235, .32), (.235, .38), (.20, .38), (.17, .30), (0, .30)])*s, col, 'stucco', k, E=E)
@module('pot')
def _(m, lod): potg(m, (0, 0, 0), 1., '#ffffff', 6 if lod else 12, 1.)
@module('chimtop')
def _(m, lod):
    for x in (-.22, .22): bx(m, x-.05, x+.05, 0, .28, -.32, .32, '#c98a5c', 'stucco', faces='xXzZ')
    G = [(-.34, .28, .42), (.34, .28, .42), (.34, .28, -.42), (-.34, .28, -.42)]; m.quad((-.36, .28, .42), (.36, .22, 0), (0, 0, -.84), '#ffffff', 'tiles'); m.quad((0, .50, .42), (.36, -.22, 0), (0, 0, -.84), '#ffffff', 'tiles')
@module('chimpot')
def _(m, lod):
    bx(m, -.34, .34, 0, .09, -.40, .40, '#e4d6bc', 'plain', faces='xXYzZ')
    for z in (-.17, .17): m.lathe((0, .09, z), [(.13, 0), (.11, .30), (.14, .34), (.12, .42), (.02, .44)], '#c98a5c', 'stucco', 9 if not lod else 5)
@module('tank')
def _(m, lod): # water tank on a cradle
    k = 14 if not lod else 7
    if lod: m.lathe((0, 0, 0), [(.5, .05), (.60, .34), (.60, 1.32), (.18, 1.55), (0, 1.57)], '#ffffff', 'metal', 6, E=1); return
    for x in (-.35, .35): bx(m, x-.05, x+.05, 0, .3, -.45, .45, '#a89c86', 'stucco', faces='xXzZ')
    m.lathe((0, .3, 0), [(.02, 0), (.58, .01), (.60, .06), (.585, .45), (.60, .5), (.585, .55), (.60, 1.0), (.57, 1.08), (.20, 1.20), (.18, 1.27), (0, 1.29)], '#ffffff', 'metal', k, E=1)
    if not lod: m.tube([(.6, .5, 0), (.75, .5, 0), (.75, -.2, 0)], .025, '#8a8f90', 'metal', 5)
def parasol(name, r, h, n, lay='fabric'):
    for lod in (0, 1):
        m = Mesh(); m.tube([(0, 0, 0), (0, h+.12, 0)], .025, '#e8dcc2', 'wood', 5)
        for i in range(n):
            a0, a1 = 2*P*i/n, 2*P*(i+1)/n; t = np.linspace(.01, 1, 4 if not lod else 2); rr = r*t; yy = h-.55*t**1.6*(r/1.4)*.75; G = np.stack([np.stack([rr*np.cos(a), yy+(.03*0), rr*np.sin(a)], 1) for a in (a0, (a0+a1)/2, a1)]); G[1, :, 1] -= .035*t; UV = np.stack([np.stack([rr*0+k*.3, rr], 1) for k in range(3)]); c = '#ffffff' if i % 2 else '#f7f2e6'; e = float(i % 2); m.grid(G, UV, c, lay, flip=False, E=e); m.grid(G-[0, .01, 0], UV, c, lay, flip=True, E=e)
            q = G[:, -1]; F2 = np.stack([q-[0, .14, 0], q], 1); m.grid(F2, F2[..., [0, 1]], c, lay, flip=True, E=e); m.grid(F2, F2[..., [0, 1]], c, lay, E=e)
        LIB[name+('_l' if lod else '')] = m.arrays()
parasol('parasol', 1.45, 2.35, 8); parasol('beachum', 1.15, 2.05, 8)
@module('tableset')
def _(m, lod):
    m.lathe((0, 0, 0), [(.36, .70), (.38, .73), (0, .745)], '#f4efe4', 'fabric', 12); m.tube([(0, 0, 0), (0, .7, 0)], .03, IRON, 'metal', 5); m.lathe((0, 0, 0), [(.25, 0), (.04, .05)], IRON, 'metal', 8)
    for a in (.3, 2.3, 4.2):
        A = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); o = A[0]*.72; m.box(o+[0, .45, 0], A, (.2, .018, .2), '#c98d4e', 'wood')
        m.box(o+A[0]*.19+[0, .72, 0], A, (.014, .13, .2), '#c98d4e', 'wood')
        for sx in (-1, 1):
            for sz in (-1, 1): m.box(o+A[0]*sx*.18+A[2]*sz*.18+[0, .22 if sx < 0 else .42, 0], A, (.013, .22 if sx < 0 else .42, .013), '#8a5c30', 'plain', faces='xXzZ')
@module('antenna')
def _(m, lod):
    m.tube([(0, 0, 0), (0, 2.6, 0)], .018, '#9aa0a2', 'metal', 4); m.tube([(-.6, 2.3, 0), (.6, 2.3, 0)], .01, '#9aa0a2', 'metal', 3)
    if not lod: [m.tube([(x, 2.3, -.3+.02*i), (x, 2.3, .3-.02*i)], .006, '#9aa0a2', 'metal', 3) for i, x in enumerate(np.linspace(-.55, .55, 7))]
if __name__ == '__main__':
    out = {}
    for k, (v, t) in LIB.items(): out[k+'|v'] = v; out[k+'|t'] = t
    for k, h in HNG.items(): out[k+'|h'] = h
    np.savez(L.WORK+'/lib_a.npz', **out); print({k: len(t) for k, (v, t) in LIB.items()})
