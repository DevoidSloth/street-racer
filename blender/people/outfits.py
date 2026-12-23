"""Every outfit: who wears it, how it is cut, what it is made of. Surfaces are painted near white where the game tints them."""
import numpy as np
from tri import sstep, merge, Mesh, grid
from build import Piece, assemble
import body as B_, wear as W_
OUT = {}
def outfit(maps, sex, tall, **k):
    def d(f): OUT[f.__name__] = dict(f=f, maps=maps, sex=sex, tall=tall, **k); return f
    return d
A, C, F = {'asian': 1}, {'caucasian': 1}, {'african': 1}; MIX = {'asian': .34, 'caucasian': .33, 'african': .33}
def neckpin(w, m, d=.05): return sstep(w.J['neck'][2]-d, w.J['neck'][2]-.0, m.v[:, 2])*(m.at['aw'] < .1)
def skin(w, f=lambda m: np.ones(len(m.v), bool), feet=False):
    """hands, and whatever the clothes leave bare"""
    m = w.skin(lambda m: (m.at['hw'] < .9) & f(m) & ((m.at['leg'] < 2.05) | feet)); m.keep(~(m.at['nc'][m.f] > 0).all(1)); hand = m.at['arm'] >= 1.98; h = m.copy(); h.keep(hand[h.f].all(1)); r = m; r.keep(~hand[r.f].all(1)); out = []
    if len(h.f): out.append(Piece(h, 'skin', dict(kind='skin'), 'hand', 1.25))
    if len(r.f): out.append(Piece(r, 'skin', dict(kind='skin'), 'auto', .55))
    return out
def trousers(w, kind='plain', knee=.085, hem=.080, end=1.93, off=.009, long=.05, high=0., part='bottom', pl=None, grow=.012, bend=.6, **pk):
    m = w.legs(end=end, knee=knee, hem=hem, off=off, high=high); z = m.v[:, 2]; w.drape(m, np.maximum(sstep(w.waist+high-.07, w.waist+high-.035, z), .0), grow=grow, long=long, bend=bend, mass=.28, frames=34); w.wear(m); return Piece(m, part, {'kind': kind, 'fly': True, 'dirt': .10, 'wr': .5, **pk})
def topp(w, part='top', kind='plain', grow=.02, long=.05, bend=.4, mass=.2, frames=34, prio=1., paint=None, pinz=.05, **k):
    m = w.top(**k); w.drape(m, neckpin(w, m, pinz), grow=grow, long=long, bend=bend, mass=mass, frames=frames); w.wear(m); return Piece(m, part, {'kind': kind, **(paint or {})}, prio=prio)
def shirtcollar(w, p, part=None, h=.030, fall=.042, gap=.16, point=.028, kind='plain'): m = w.collar(p.m, [(.004, -.006), (.003, h*.5), (.002, h), (.006, h+.006), (.014, h+.001), (.020, h-fall*.5), (.024, h-fall)], gap=gap, point=point); q = Piece(m, part or 'top', dict(kind=kind, sideseam=False), prio=1.); return q
def cuff(w, p, t=1.93, r=.036, L=.05, part='top', kind='plain'):
    out = []
    for S in 'LR':
        a, b = w.J['fore'+S], w.J['hand'+S]; d = (b-a)/np.linalg.norm(b-a); c = a+(b-a)*(t-1); e = np.cross(d, [0, 1, 0]); e /= np.linalg.norm(e); g = np.cross(d, e); th = np.linspace(0, 2*np.pi, 22, endpoint=False); q = p.m.v[(np.sign(p.m.v[:, 0]) == (1 if S == 'L' else -1)) & (p.m.at['aw'] > .5)]; c = c+(q[np.abs((q-c)@d) < .03].mean(0)-c)*.7 if (np.abs((q-c)@d) < .03).sum() > 3 else c
        G = [c+d*y+(np.cos(th)[:, None]*e+np.sin(th)[:, None]*g)*(r+x) for y, x in ((-L*.6, -.006), (-L*.6, .001), (-L*.2, .003), (L*.15, .002), (L*.4, .001), (L*.4, -.005), (L*.1, -.007))]; m = grid(np.array(G), True, {'bu': np.broadcast_to(th*.036, (7, 22)), 'bv': np.broadcast_to(np.linspace(0, L*1.3, 7)[:, None], (7, 22))}); m = m if (m.fn()*(m.v[m.f].mean(1)-m.v.mean(0))).sum() > 0 else Mesh(m.v, m.f[:, ::-1], m.at); out.append(w.carry(m, w.full))
    return Piece(merge(out), part, dict(kind=kind, sideseam=False))
def beltp(w, p, z, h=.034, part='fixed', col=(.10, .07, .05), out=.004, buckle=True, **k): m = w.belt(p.m, z, h, out, src=w.full, **k); return Piece(m, part, dict(kind='plain', col=col, sideseam=False, bandcol=[] , **({'buttons': (z, z, 1, 0., .016), 'bcol': (.62, .58, .48)} if buckle else {})), rough=.5)
def shoe(w, kind='sneaker', sole=.024, part='shoes', solecol=(.9, .9, .88), laces=(.92, .92, .9), rough=.6, col=None): m = w.shoes(kind, sole); w.sole = sole; return Piece(m, part, dict(kind='plain', solecol=solecol, laces=laces, sideseam=False, rough=rough, col=col, dirt=.12), prio=.8)
def vedge(w, m, gapmax=.16, it=5):
    """the whole front opening as one line, from the bottom of the V up round the neck and down the other side"""
    L = w.neckloop(m); P = m.v[L]; i = np.argmin(P[:, 2]+np.abs(P[:, 0])*.2); P = np.roll(P, -i, 0); P = P if P[len(P)//8, 0] > 0 else np.roll(P[::-1], 1, 0); Q = np.concatenate([P, P[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; n = 96; t = np.linspace(0, d[-1], n); R = np.stack([np.interp(t, d, Q[:, k]) for k in range(3)], 1)
    for _ in range(it): R[1:-1] = R[1:-1]*.5+(R[:-2]+R[2:])*.25
    return R
def lapel(w, p, wide=.075, neckw=.055, notch=True, part='outer', kind='plain', lift=.004, over=()):
    over = over if notch else (w.full, *over); R = vedge(w, p.m, it=5 if notch else 40); t = np.linspace(0, 1, len(R)); u = np.minimum(t, 1-t)*2; wd = np.interp(u, [0, .10, .42, .50, .54, .62, 1], [.012 if notch else wide*.9, .035 if notch else wide, wide, wide*1.04, wide*(.52 if notch else .95), neckw*1.05, neckw]); return Piece(w.flap(p.m, R, wd, lift=lift, side=None, over=over), part, dict(kind=kind, sideseam=False))
# ---------------------------------------------------------------- Shinko
@outfit(['shinko'], 1, 1.76, race=A, age=.22, weight=-.1)
def trench(w):
    J = w.J; tr = trousers(w, knee=.088, hem=.085, long=.05); sh = topp(w, sleeve=1.2, hem=w.waist, off=.007, boxy=.2, paint=dict(under=True)); col = shirtcollar(w, sh); ct = topp(w, 'outer', off=.022, sleeve=1.98, hem=J['shinL'][2]+.06, boxy=.75, sleeve_r=.070, vneck=.24, grow=.012, bend=3., mass=.4, long=.05, paint=dict(placket=(J['shinL'][2], J['neck'][2]-.22), px=.05, buttons=(w.waist+.06, J['neck'][2]-.27, 3, [-.055, .055], .013), pockets=[(.13, w.waist-.16, .02, .15)], cuff=1.80, rough=.6)); lp = lapel(w, ct, .085, .070); b = beltp(w, ct, w.waist+.01, .045, 'outer', (.92, .92, .92), .006); tie = w.flap(sh.m, np.stack([np.zeros(12), np.full(12, -.2), np.linspace(J['neck'][2]-.01, J['neck'][2]-.26, 12)], 1), .05) if 0 else None
    return [ct, lp, b, sh, col, tr, shoe(w, 'dress', .018, solecol=(.05, .05, .05), laces=None, rough=.35)]+skin(w)
@outfit(['shinko'], 0, 1.63, race=A, age=.12, weight=-.1)
def blazer(w):
    J = w.J; sk = w.tube(w.waist+.005, J['shinL'][2]+.03, off=.008, flare=.03, fold=.002, nf=5); w.drape(sk, sstep(w.waist-.06, w.waist-.02, sk.v[:, 2]), grow=.004, bend=2., mass=.25, frames=26); w.wear(sk); skp = Piece(sk, 'bottom', dict(kind='plain', hem=[J['shinL'][2]+.055])); bl = topp(w, sleeve=1.1, hem=w.waist-.03, off=.006, boxy=.1, vneck=.10, paint=dict(under=True)); jk = topp(w, 'outer', off=.014, sleeve=1.93, hem=w.crotch+.07, boxy=.25, sleeve_r=.052, vneck=.23, grow=.010, bend=2.4, mass=.35, paint=dict(placket=(w.crotch, J['neck'][2]-.22), px=.0, buttons=(w.waist+.035, w.waist+.035, 1, 0., .012), pockets=[(.085, w.waist-.075, .10, .012)], cuff=1.8)); lp = lapel(w, jk, .062, .05)
    return [jk, lp, bl, skp, shoe(w, 'flat', .014, solecol=(.06, .05, .05), laces=None, rough=.3)]+skin(w)
# ---------------------------------------------------------------- Amalfa
@outfit(['amalfa'], 1, 1.79, race=C, age=.35, weight=.1)
def linen(w):
    J = w.J; tr = trousers(w, knee=.090, hem=.088, end=1.86, long=.055, bend=.3); sh = topp(w, off=.013, sleeve=1.38, hem=w.crotch+.02, boxy=.75, sleeve_r=.060, vneck=.12, grow=.03, bend=.25, mass=.14, long=.07, paint=dict(placket=(w.crotch, J['neck'][2]-.11), px=.0, buttons=(w.crotch+.10, J['neck'][2]-.14, 5, .0, .0055), bcol=(.85, .82, .75), pockets=[(.075, J['neck'][2]-.19, .095, .11)])); col = shirtcollar(w, sh, gap=.42, h=.022, fall=.040, point=.03); return [sh, col, tr, shoe(w, 'flat', .012, solecol=(.45, .32, .2), laces=None)]+skin(w)
@outfit(['amalfa'], 0, 1.68, race=C, age=.1, weight=0.)
def sundress(w):
    J = w.J; sk = w.tube(w.waist+.012, J['shinL'][2]-.10, off=.008, flare=.24, fold=.018, nf=11, seed=3); w.drape(sk, sstep(w.waist-.02, w.waist-.0, sk.v[:, 2]), grow=.012, bend=.12, mass=.13, frames=40); w.wear(sk); P = dict(kind='floral', c2=(.86, .30, .22), c4=(.95, .62, .20), c3=(.98, .9, .6), p=.075); tp = topp(w, 'bottom', sleeve=0, hem=w.waist-.004, off=.005, boxy=.05, vneck=.15, neck=.02, drop=.03, grow=.006, long=0, paint=P, pinz=.12); tp.paint['kind'] = 'floral'
    b = beltp(w, tp, w.waist+.002, .030, 'bottom', (.8, .8, .8), .004, False); return [tp, b, Piece(sk, 'bottom', {**P, 'hem': [J['shinL'][2]-.08]}), shoe(w, 'flat', .012, solecol=(.55, .40, .26), laces=None)]+skin(w)
# ---------------------------------------------------------------- shared cuts
B1, B2 = (.05, .05, .055), (.90, .89, .86)
def knit(w, part='top', kind='knit', hem=None, sleeve=1.95, off=.016, boxy=.55, roll=True, **pk):
    t = topp(w, part, kind, off=off, sleeve=sleeve, hem=w.crotch+.01 if hem is None else hem, boxy=boxy, sleeve_r=.055, neck=.0, grow=.02, bend=.8, mass=.3, paint=pk); out = [t]
    if roll: out.append(Piece(w.collar(t.m, [(.002, -.008), (.002, .010), (.006, .016), (.011, .008), (.012, -.006)]), part, dict(kind='rib', sideseam=False)))
    return out
def tee(w, part='top', kind='plain', sleeve=.62, hem=None, vneck=None, off=.010, boxy=.6, **pk): return topp(w, part, kind, off=off, sleeve=sleeve, hem=w.crotch+.02 if hem is None else hem, boxy=boxy, sleeve_r=.066, vneck=vneck, grow=.025, bend=.3, mass=.16, paint=pk)
def under(w, vneck=None, hem=None, kind='plain', **pk): return topp(w, 'top', kind, sleeve=1.1, hem=w.waist if hem is None else hem, off=.006, boxy=.15, vneck=vneck, paint=dict(under=True, **pk))
def coat(w, hem, part='outer', off=.022, boxy=.7, sleeve_r=.066, vneck=.20, kind='plain', bend=3., lap=.075, buttons=2, double=False, end=1.97, notch=True, laps=True, **pk):
    J = w.J; zt = J['neck'][2]-(vneck or .02)-.02; pt = dict(placket=(hem, zt), px=.045 if double else .0, cuff=1.82, rough=.8, **pk)
    if buttons: pt['buttons'] = (w.waist+.0, zt-.03, buttons, [-.05, .05] if double else .0, .013)
    c = topp(w, part, kind, off=off, sleeve=end, hem=hem, boxy=boxy, sleeve_r=sleeve_r, vneck=vneck, grow=.012, bend=bend, mass=.4, paint=pt); return [c]+([lapel(w, c, lap, lap*.85, notch, part)] if vneck and laps else [])
def standcollar(w, on, h=.055, out=.008, part='outer', kind='plain', gap=.05, **pk): return Piece(w.collar(on.m, [(-.002, -.008), (out*.5, h*.4), (out, h), (out+.010, h+.004), (out+.014, h*.4), (out+.008, -.004)], gap=gap), part, dict(kind=kind, sideseam=False, **pk))
def hood(w, p, part='outer', fur=None, kind='plain'):
    """hood lying on the shoulders"""
    R = w.collar(p.m, [(.002, -.012), (.012, .022), (.030, .036), (.052, .024), (.060, -.004), (.045, -.030), (.020, -.026)], gap=.30, point=.02); y0 = w.J['neck'][1]; R.v[:, 2] -= .055*sstep(y0, y0+.10, R.v[:, 1]); R.v[:, 1] += .030*sstep(y0, y0+.08, R.v[:, 1]); out = [Piece(R, part, dict(kind=kind, sideseam=False))]
    if fur: q = w.collar(p.m, [(.022, .030), (.040, .050), (.066, .038), (.070, .014), (.046, .016)], gap=.34, point=.03); q.v[:, 2] -= .040*sstep(y0, y0+.10, q.v[:, 1]); q.v += (np.random.RandomState(3).rand(*q.v.shape)-.5)*.010; out.append(Piece(q, 'fixed', dict(kind='knit', col=fur, sideseam=False)))
    return out
def shell(w, hem, kind='plain', off=.026, boxy=.7, p=.07, end=1.95, part='outer', sleeve_r=.070, bend=2.4, zipped=True, **pk):
    """zipped jacket or parka"""
    J = w.J; return topp(w, part, kind, off=off, sleeve=end, hem=hem, boxy=boxy, sleeve_r=sleeve_r, neck=.005, grow=.010, bend=bend, mass=.4, frames=24, paint=dict(p=p, cuff=1.84, **({'zip': (hem, J['neck'][2]), 'zipdark': 1} if zipped else {}), **{'pockets': [(.12, w.waist-.09, .11, .13)], **pk}))
def skirt(w, hem, part='bottom', flare=.10, fold=.006, nf=8, top=None, off=.009, bend=.6, kind='plain', seed=2, mass=.2, **pk):
    z1 = w.waist+.012 if top is None else top; s = w.tube(z1, hem, off=off, flare=flare, fold=fold, nf=nf, seed=seed); w.drape(s, sstep(z1-.04, z1-.01, s.v[:, 2]), grow=.006, bend=bend, mass=mass, frames=30); w.wear(s); return Piece(s, part, dict(kind=kind, hem=[hem+.02], **pk))
def tie(w, sh, kind='plain', **pk):
    J = w.J; z = np.linspace(J['neck'][2]-.028, w.waist+.03, 18); wd = np.interp(np.linspace(0, 1, 18), [0, .09, .13, .85, .94, 1], [.030, .036, .032, .058, .060, .004]); P = np.stack([-wd/2, np.full(18, J['neck'][1]-.12), z], 1); f = w.flap(sh.m, P, wd, lift=.004, side=None); return Piece(f, 'accent', dict(kind=kind, sideseam=False, **pk))
def apron(w, src, hem=None, part='accent', kind='plain', **pk):
    """a flat cloth in front, tied behind"""
    J = w.J; hem = J['shinL'][2]+.02 if hem is None else hem; s = w.tube(w.waist+.02, hem, off=.018, flare=.03, fold=.003, nf=4, seed=5); a = np.arctan2(s.v[:, 0], -s.v[:, 1]); s.keep((np.abs(a)[s.f] < 1.45).all(1)); w.drape(s, sstep(w.waist-.03, w.waist-.0, s.v[:, 2]), grow=.0, bend=2., mass=.3, frames=20); w.wear(s); b = beltp(w, src, w.waist+.012, .026, part, (.85, .85, .85), .010, False); return [Piece(s, part, dict(kind=kind, hem=[hem+.02], pockets=[(.09, w.waist-.16, .13, .12)], **pk)), b]
def kimono(w, part='outer', kind='plain', obih=.075, hem=None, haori=None, collar=(.92, .91, .88), sleeve=1.62, hc=(.85, .85, .82), **pk):
    """yukata: straight wrapped robe, wide sleeves, sash; haori: short open coat over it"""
    J = w.J; hem = J['footL'][2]+.045 if hem is None else hem; sr = .098
    top = topp(w, part, kind, off=.013, sleeve=sleeve, hem=w.crotch+.04, boxy=.35, sleeve_r=sr, vneck=.13, grow=.012, bend=1.4, mass=.26, long=.02, paint=dict(wr=.5, **pk)); z1 = w.waist+.02; sk = w.tube(z1, hem, off=.012, flare=.02, fold=.003, nf=4, seed=4); w.drape(sk, sstep(w.waist-.05, w.waist-.02, sk.v[:, 2]), grow=.0, bend=2.4, mass=.3, frames=22); w.wear(sk); cr = w.crotch
    lp = lapel(w, top, .050, .046, False, 'fixed'); lp.paint['col'] = collar; out = [top, Piece(sk, part, dict(kind=kind, wrap=lambda Z: .075-.03*sstep(cr, hem, Z), hem=[hem+.025], wr=.4, **pk)), lp]
    ob = w.belt(top.m, w.waist+(.015 if obih < .1 else .055), obih, .007, src=w.full)
    if haori: ob.keep((ob.v[ob.f][:, :, 1] < .0).all(1)) # the coat covers its back
    out.append(Piece(ob, 'accent', dict(kind='plain', sideseam=False)))
    if obih > .1 and not haori: # bow behind
        z = w.waist+.07; y = max(ob.v[:, 1])+.012
        from build import orient
        for cx, a, b, c, tilt in ((.062, .062, .040, .017, -.22), (-.062, .062, .040, .017, .22), (0, .021, .030, .024, 0)): # two loops and the knot
            ph = np.linspace(-1.45, 1.45, 7)[:, None]; th = np.linspace(0, 2*np.pi, 14, endpoint=False)[None]; f = lambda q: np.sign(q)*np.abs(q)**.7; X = a*np.sin(ph)/np.sin(1.45)+0*th; Z = b*f(np.cos(th))*np.cos(ph*.55)*(1-.45*(np.sign(cx)*-X/a > .3)); Y = c*f(np.sin(th))*np.cos(ph*.85)
            G = np.stack([cx+X, y+c*.55+Y, z+Z+tilt*np.sign(cx or 1)*0+tilt*X], 2); g = grid(G, True, {'bu': np.broadcast_to(th*.03, X.shape), 'bv': X+0}); out.append(Piece(w.carry(orient(g), w.full), 'accent', dict(kind='plain', sideseam=False)))
    if haori: h2 = topp(w, 'top', haori, off=.024, sleeve=sleeve+.05, hem=w.crotch-.10, boxy=.5, sleeve_r=sr+.012, vneck=.52, grow=.012, bend=1.6, mass=.32, paint=dict(wr=.5, c2=hc)); out += [h2, lapel(w, h2, .042, .040, False, 'top', over=(top.m,))]
    return out
def geta(w): return shoe(w, 'flat', .030, 'fixed', solecol=(.50, .36, .22), laces=None, col=(.84, .82, .78), rough=.8)
def sneaker(w, solecol=(.9, .9, .88)): return shoe(w, 'sneaker', .024, solecol=solecol)
def boot(w, **k): return shoe(w, 'boot', .026, solecol=(.09, .08, .07), laces=(.16, .13, .10), rough=.6, **k)
# ---------------------------------------------------------------- Shinko
@outfit(['shinko'], 1, 1.72, race=A, age=.45, weight=.25)
def suit(w): J = w.J; tr = trousers(w, knee=.092, hem=.090); sh = under(w); c = shirtcollar(w, sh); t = tie(w, sh, 'stripe', c2=(.82, .82, .86), p=.03, lw=.004); jk = coat(w, w.crotch-.02, off=.017, boxy=.55, sleeve_r=.060, vneck=.29, buttons=1, lap=.072, pockets=[(.11, w.waist-.10, .12, .012)]); return jk+[t, c, sh, tr, shoe(w, 'dress', .018, solecol=B1, laces=None, rough=.3)]+skin(w)
@outfit(['shinko'], 0, 1.60, race=A, age=.08)
def raincoat(w): J = w.J; tr = trousers(w, 'denim', knee=.066, hem=.055, off=.006); t = under(w); c = shell(w, w.crotch-.20, off=.026, boxy=.8, rough=.22, wr=.7, pockets=[(.13, w.waist-.18, .13, .02)]); return [c]+hood(w, c)+[t, tr, shoe(w, 'boot', .022, solecol=(.12, .12, .12), laces=None, rough=.25)]+skin(w)
@outfit(['shinko', 'nordhavn'], 1, 1.78, race=MIX, age=.05, weight=-.2)
def hoodie(w): tr = trousers(w, 'denim', knee=.080, hem=.070, long=.07); h = shell(w, w.crotch-.0, 'plain', off=.020, boxy=.75, zipped=False, bend=.9, pockets=[(.0, w.waist-.07, .24, .15)], rough=.95); return [h]+hood(w, h)+[tr, sneaker(w)]+skin(w)
@outfit(['shinko'], 0, 1.66, race=A, age=.25)
def longcoat(w): J = w.J; tr = trousers(w, knee=.080, hem=.085, off=.007); kn = knit(w, off=.008, hem=w.waist, boxy=.2); c = coat(w, J['shinL'][2]-.04, vneck=.30, buttons=1, lap=.085, bend=2.2); return c+kn+[tr, shoe(w, 'dress', .020, solecol=B1, laces=None, rough=.35)]+skin(w)
@outfit(['shinko'], 0, 1.62, race=A, age=.02, weight=-.15)
def bomber(w): J = w.J; sk = skirt(w, J['thighL'][2]-.30, flare=.16, fold=.010, nf=12, kind='check', c2=(.25, .24, .26), c3=(.85, .8, .7)); t = tee(w, hem=w.waist-.02, off=.006); b = shell(w, w.waist-.05, off=.028, boxy=.9, sleeve_r=.082, rough=.45, bend=1.2, pockets=[(.11, w.waist+.03, .02, .10)]); return [b, standcollar(w, b, .028, .006, kind='rib'), t, sk, boot(w)]+skin(w)
@outfit(['shinko'], 1, 1.68, race=A, age=.55, weight=.3)
def cook(w): J = w.J; tr = trousers(w, knee=.092, hem=.085); t = tee(w, sleeve=.9, vneck=.10, off=.012, placket=(w.crotch, J['neck'][2]-.1), px=.05); return [t]+apron(w, t)+[tr, sneaker(w, (.12, .12, .12))]+skin(w)
@outfit(['shinko', 'nordhavn'], 1, 1.70, race=MIX, age=.75, weight=.2)
def cardigan(w): J = w.J; tr = trousers(w, knee=.094, hem=.090); sh = under(w, kind='check', c2=(.42, .48, .55), c3=(.7, .66, .6), p=.03); c = shirtcollar(w, sh); k = topp(w, 'outer', 'knit', off=.019, sleeve=1.95, hem=w.crotch-.02, boxy=.7, sleeve_r=.060, vneck=.24, grow=.02, bend=1., mass=.35, paint=dict(placket=(w.crotch, J['neck'][2]-.24), px=0., buttons=(w.crotch+.04, J['neck'][2]-.28, 5, 0., .009))); return [k, sh, c, tr, shoe(w, 'dress', .018, solecol=B1, laces=None)]+skin(w)
# ---------------------------------------------------------------- Amalfa
@outfit(['amalfa'], 1, 1.81, race=MIX, age=.2, weight=0.)
def polo(w): J = w.J; tr = trousers(w, knee=.082, hem=.076, end=1.88); t = tee(w, sleeve=.66, vneck=.10, placket=(J['neck'][2]-.17, J['neck'][2]-.06), buttons=(J['neck'][2]-.16, J['neck'][2]-.12, 2, 0., .005), bcol=B2); return [t, shirtcollar(w, t, gap=.42, h=.018, fall=.034), beltp(w, tr, w.waist-.03, col=(.30, .18, .10)), tr, shoe(w, 'flat', .012, solecol=(.85, .82, .76), laces=None)]+skin(w)
@outfit(['amalfa'], 1, 1.76, race=MIX, age=.03, weight=-.1)
def shorts(w): J = w.J; tr = trousers(w, knee=.105, hem=.1, end=.90, long=.02); t = tee(w, kind='stripe', c2=(.13, .20, .36), p=.032, lw=.007, boxy=.8); return [t, tr, sneaker(w)]+skin(w)
@outfit(['amalfa'], 0, 1.71, race=MIX, age=.3, weight=.05)
def blouse(w): J = w.J; tr = trousers(w, knee=.115, hem=.135, end=1.97, off=.008, long=.03, bend=.25); t = topp(w, off=.014, sleeve=1.25, hem=w.waist-.06, boxy=.7, sleeve_r=.085, vneck=.15, grow=.04, bend=.2, mass=.12, long=.05, paint=dict(placket=(w.waist-.05, J['neck'][2]-.14), px=0.)); return [t, tr, shoe(w, 'flat', .014, solecol=(.6, .45, .3), laces=None)]+skin(w)
@outfit(['amalfa', 'akagane'], 0, 1.58, race=C, age=.85, weight=.35)
def grandma(w): J = w.J; sk = skirt(w, J['shinL'][2]-.12, flare=.10, fold=.010, nf=9, kind='floral', c2=(.55, .42, .50), c4=(.35, .42, .55), c3=(.9, .85, .7), p=.05); b = under(w, .06); c = topp(w, 'outer', 'knit', off=.016, sleeve=1.80, hem=w.crotch+.02, boxy=.6, sleeve_r=.058, vneck=.18, grow=.02, bend=1., mass=.3, paint=dict(placket=(w.crotch, J['neck'][2]-.18), px=0., buttons=(w.crotch+.05, J['neck'][2]-.2, 5, 0., .008))); return [c, b, sk, shoe(w, 'flat', .018, solecol=B1, laces=None)]+skin(w)
@outfit(['amalfa'], 1, 1.68, race=C, age=.88, weight=.3)
def nonno(w): J = w.J; tr = trousers(w, knee=.096, hem=.092); sh = topp(w, kind='vstripe', off=.009, sleeve=1.55, hem=w.waist-.02, boxy=.6, sleeve_r=.062, grow=.03, bend=.3, mass=.16, long=.04, paint=dict(c2=(.55, .62, .74), p=.020)); c = shirtcollar(w, sh, gap=.3); v = topp(w, 'outer', off=.017, sleeve=0, hem=w.waist-.09, boxy=.6, vneck=.25, drop=-.01, grow=.01, bend=2., mass=.3, paint=dict(placket=(w.waist-.1, J['neck'][2]-.25), px=0., buttons=(w.waist-.05, J['neck'][2]-.29, 4, 0., .008), pockets=[(.09, w.waist-.02, .09, .01)])); return [v, sh, c, tr, shoe(w, 'dress', .016, solecol=B1, laces=None)]+skin(w)
@outfit(['amalfa'], 1, 1.77, race=C, age=.15)
def waiter(w): J = w.J; tr = trousers(w, knee=.084, hem=.078); sh = topp(w, off=.009, sleeve=1.40, hem=w.waist-.02, boxy=.4, sleeve_r=.058, grow=.03, bend=.35, mass=.16, long=.05, paint=dict(placket=(w.waist, J['neck'][2]-.02), px=0., buttons=(w.waist+.05, J['neck'][2]-.05, 5, 0., .0055), bcol=(.8, .8, .8))); return [sh, shirtcollar(w, sh, gap=.12)]+apron(w, sh)+[tr, shoe(w, 'dress', .016, solecol=B1, laces=None, rough=.35)]+skin(w)
@outfit(['amalfa'], 0, 1.74, race=MIX, age=.12, weight=-.1)
def maxi(w): J = w.J; sk = skirt(w, J['footL'][2]+.07, flare=.20, fold=.014, nf=12, bend=.12, mass=.13, off=.007); t = tee(w, sleeve=0, hem=w.waist-.02, off=.005, boxy=.15, vneck=.10); return [t, sk, shoe(w, 'flat', .012, solecol=(.55, .4, .26), laces=None)]+skin(w)
@outfit(['amalfa'], 0, 1.63, race=MIX, age=.4, weight=.2)
def shirtdress(w): J = w.J; d = topp(w, 'top', 'vstripe', off=.012, sleeve=.95, hem=J['shinL'][2]+.10, boxy=.35, sleeve_r=.066, vneck=.13, grow=.025, bend=.35, mass=.17, long=.02, paint=dict(c2=(.35, .50, .68), p=.026, w=.004, placket=(J['shinL'][2], J['neck'][2]-.12), px=0., buttons=(w.crotch-.05, J['neck'][2]-.15, 7, 0., .006), bcol=B2)); return [d, shirtcollar(w, d, gap=.42, h=.02, fall=.036), beltp(w, d, w.waist+.01, .032, 'accent', (1, 1, 1), .006, False), sneaker(w)]+skin(w)
# ---------------------------------------------------------------- Akagane
@outfit(['akagane'], 1, 1.72, race=A, age=.4, weight=.05)
def yukata_m(w): return kimono(w, 'outer', 'vstripe', .075, haori='plain', c2=(.86, .87, .90), p=.022, lw=.0022)+[geta(w)]+skin(w)
@outfit(['akagane'], 0, 1.59, race=A, age=.12)
def yukata_f(w): return kimono(w, 'outer', 'yukata', .165, c2=(.86, .40, .42), c4=(.92, .74, .55), c3=(.98, .92, .7), p=.12)+[geta(w)]+skin(w)
@outfit(['akagane'], 0, 1.57, race=A, age=.5, weight=.1)
def okami(w): return kimono(w, 'outer', 'plain', .165, haori='yukata', hc=(.80, .72, .62))+[geta(w)]+skin(w)
@outfit(['akagane'], 1, 1.70, race=A, age=.7)
def yukata_e(w): return kimono(w, 'outer', 'waves', .075, c2=(.75, .80, .88), p=.06)+[geta(w)]+skin(w)
@outfit(['akagane'], 1, 1.71, race=A, age=.3)
def happi(w): J = w.J; tr = trousers(w, knee=.086, hem=.066); t = under(w); h = topp(w, 'outer', off=.022, sleeve=1.35, hem=w.crotch-.10, boxy=.6, sleeve_r=.088, vneck=.40, grow=.012, bend=1.4, mass=.3, paint=dict(wr=.5, bandcol=[(w.crotch-.10, w.crotch-.04, (.88, .87, .84))])); l = lapel(w, h, .055, .050, False, 'fixed'); l.paint['col'] = (.07, .08, .13); return [h, l, beltp(w, h, w.waist, .05, 'accent', (1, 1, 1), .007, False), t, tr, geta(w)]+skin(w)
@outfit(['akagane', 'nordhavn'], 1, 1.77, race=MIX, age=.35, weight=.05)
def hiker(w): J = w.J; tr = trousers(w, knee=.088, hem=.080, rough=.7); s = shell(w, w.crotch-.02, off=.024, boxy=.65, rough=.55, bandcol=[(J['upperL'][2]-.07, J['neck'][2]+.1, (.32, .33, .36))]); return [s, standcollar(w, s, .058, .008), tr, shoe(w, 'hiker', .030, solecol=(.13, .11, .10), laces=(.75, .30, .12))]+skin(w)
@outfit(['akagane', 'nordhavn'], 0, 1.65, race=MIX, age=.22)
def fleece(w): J = w.J; tr = trousers(w, knee=.066, hem=.056, off=.006); v = shell(w, w.waist-.07, 'puffer', off=.030, boxy=.55, p=.062, sleeve_r=.062); return [v, standcollar(w, v, .050, .010, kind='puffer', p=.05), tr, shoe(w, 'hiker', .028, solecol=(.85, .83, .78), laces=(.85, .82, .75))]+skin(w)
@outfit(['akagane'], 1, 1.80, race=C, age=.6, weight=.25)
def traveller(w): J = w.J; tr = trousers(w, knee=.092, hem=.086); t = knit(w, 'top', hem=w.crotch, off=.012); c = coat(w, w.crotch-.10, vneck=.20, buttons=3, off=.024, pockets=[(.125, w.waist-.14, .13, .14), (.10, J['neck'][2]-.21, .10, .11)]); return c+t+[tr, boot(w)]+skin(w)
# ---------------------------------------------------------------- Nordlys
@outfit(['nordhavn'], 1, 1.82, race=C, age=.3, weight=.1)
def parka(w): J = w.J; tr = trousers(w, 'denim', knee=.088, hem=.082); c = shell(w, w.crotch-.16, off=.034, boxy=.85, sleeve_r=.082, bend=3., rough=.75, pockets=[(.13, w.waist-.17, .15, .16), (.11, J['neck'][2]-.24, .12, .12)]); return [c]+hood(w, c, fur=(.66, .56, .44))+[tr, boot(w)]+skin(w)
@outfit(['nordhavn'], 0, 1.70, race=C, age=.15)
def downcoat(w): J = w.J; tr = trousers(w, knee=.064, hem=.054, off=.006); c = shell(w, J['shinL'][2]+.14, 'puffer', off=.036, boxy=.7, p=.085, sleeve_r=.078, bend=3., pockets=[]); return [c]+hood(w, c)+[tr, boot(w)]+skin(w)
@outfit(['nordhavn'], 1, 1.80, race=C, age=.65, weight=.2)
def peacoat(w): J = w.J; tr = trousers(w, knee=.092, hem=.088); k = knit(w, 'top', hem=w.waist, off=.008, boxy=.3); c = coat(w, w.crotch-.09, double=True, vneck=.16, buttons=3, off=.026, lap=.09); return c+k+[tr, boot(w)]+skin(w)
@outfit(['nordhavn', 'akagane'], 0, 1.68, race=C, age=.45, weight=.1)
def woolcoat(w): J = w.J; tr = trousers(w, knee=.070, hem=.058, off=.007); k = knit(w, 'top', hem=w.waist, off=.008, boxy=.3); c = coat(w, J['shinL'][2]+.06, vneck=.18, buttons=3, off=.024, lap=.08); return c+k+[beltp(w, c[0], w.waist+.01, .045, 'outer', (.94, .94, .94), .006, False), tr, boot(w)]+skin(w)
@outfit(['nordhavn'], 1, 1.76, race=C, age=.18)
def sweater(w): tr = trousers(w, 'denim', knee=.084, hem=.078); return knit(w, 'top', 'nordic', off=.018, boxy=.65, c2=(.90, .88, .84))+[tr, boot(w)]+skin(w)
@outfit(['nordhavn'], 0, 1.60, race=C, age=.80, weight=.3)
def eldercoat(w): J = w.J; sk = skirt(w, J['shinL'][2]-.12, flare=.08, fold=.004); c = coat(w, J['shinL'][2]+.02, vneck=None, buttons=5, off=.028, boxy=.8, laps=False); return c+[standcollar(w, c[0], .045, .014, kind='knit'), sk, boot(w)]+skin(w)
@outfit(['nordhavn'], 0, 1.72, race=MIX, age=.05, weight=-.05)
def skijacket(w): J = w.J; tr = trousers(w, knee=.095, hem=.094, off=.016, rough=.6, wr=.7); s = shell(w, w.crotch-.03, off=.030, boxy=.75, sleeve_r=.078, rough=.5, bandcol=[(J['upperL'][2]-.13, J['upperL'][2]-.07, (.93, .92, .88))]); return [s]+hood(w, s)+[tr, boot(w)]+skin(w)
