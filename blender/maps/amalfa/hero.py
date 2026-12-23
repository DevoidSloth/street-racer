"""Stage 5c (CPU): boats, little cars, scooters, lamps, market and beach furniture -> work/lib_c.npz. Vehicles and boats point along +x. E=1 takes the instance tint."""
import numpy as np
from geo import Mesh, hexc
from props import LIB as _A, IRON, lamp, crate, potg, cloth
import layout as L
LIB = {}; I3 = np.eye(3); Y = np.array([0, 1., 0]); P = np.pi
def both(name):
    def d(f):
        for lod in (0, 1): m = Mesh(); f(m, lod); LIB[name+('_l' if lod else '')] = m.arrays()
        return f
    return d
def bx(m, x0, x1, y0, y1, z0, z1, c, la='plain', E=0, f='xXyYzZ'): m.box(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2), I3, ((x1-x0)/2, (y1-y0)/2, (z1-z0)/2), c, la, 0, f, E=E)
def sm(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def hull(m, Lh, B, D, lod, sheer=.45, tr=.75, wale='#f4efe2', bot='#7a2f28', dpt=.35, deck=None):
    """clinker-ish launch: stations along x, keel to gunwale; tint above the waterline"""
    n, k = (26, 9) if not lod else (9, 5); s = np.linspace(0, 1, n); x = (s-.5)*Lh; bw = B/2*np.where(s < .45, tr+(1-tr)*np.sin(s/.45*P/2), np.clip(1-np.clip((s-.45)/.55, 0, 1)**2.3, 0, 1)**.75); g = D-dpt+sheer*(np.abs(s-.38)/.62)**2; kl = -dpt+(dpt+.25)*np.clip((s-.80)/.2, 0, 1)**2.2; q = np.linspace(0, 1, k)
    def side(sg, inset=0.): w = np.maximum(bw-inset, .012); return np.stack([np.repeat(x[:, None], k, 1)+(.35*q**1.5)[None]*np.clip((s-.7)/.3, 0, 1)[:, None], kl[:, None]*(1-q)+g[:, None]*q+inset*.9*(1-q), sg*w[:, None]*(1-(1-q)**2.3)**.62], -1)
    for sg in (1, -1):
        G = side(sg); wl = .06; col = np.where((G[..., 1] < wl)[..., None], hexc(bot), 255.); m.grid(G, np.stack([G[..., 0], G[..., 1]], -1), col, 'metal' if False else 'plain', flip=sg < 0, E=np.where(G[..., 1] < wl, 0, 1.)); G2 = side(sg, .06); m.grid(G2, np.stack([G2[..., 1], G2[..., 0]], -1), '#c9a26c', 'wood', flip=sg > 0)
        top = np.stack([side(sg)[:, -1]+[0, .02, sg*.03], side(sg, .10)[:, -1]+[0, .02, 0]], 1); m.grid(top, top[..., [0, 2]], wale, 'wood', N=Y, flip=sg < 0); o = side(sg)[:, -1]; m.grid(np.stack([o+[0, -.10, sg*.03], o+[0, .02, sg*.03]], 1), np.stack([o[:, [0, 1]]]*2, 1), wale, 'plain', N=(0, 0, sg), flip=sg < 0)
    a = side(1)[0]; b = side(-1)[0]; m.grid(np.stack([b, a], 1), np.stack([b[:, [2, 1]], a[:, [2, 1]]], 1), '#ffffff', 'plain', N=(-1, 0, 0), flip=True, E=1)
    fl = np.stack([np.stack([x[:-1], np.full(n-1, .02), z*np.maximum(bw[:-1]-.16, .01)], 1) for z in (-1, 1)], 1); m.grid(fl, fl[..., [2, 0]], '#b88c58', 'wood', N=Y, flip=True); return x, bw, g
@both('gozzo')
def _(m, lod):
    x, bw, g = hull(m, 5.4, 1.95, .95, lod)
    for xs in (-1.6, -.2, 1.1): w = np.interp(xs, x, bw)-.05; bx(m, xs-.14, xs+.14, .34, .38, -w, w, '#d3a86e', 'wood')
    if lod: return
    for sg in (-1, 1): m.tube([(-1.4, .62, sg*.5), (1.6, .60, sg*.62)], .022, '#e4c896', 'wood', 5); m.tube([(1.5, .61, sg*.6), (2.0, .60, sg*.66)], .05, '#e4c896', 'wood', 5)
    bx(m, -2.72, -2.60, -.05, .62, -.10, .10, '#3a3d3f', 'metal'); bx(m, -2.95, -2.60, .60, .92, -.14, .14, '#e8e6df', 'metal'); m.tube([(2.62, .95, 0), (3.4, .7, .2), (4.2, .1, .3)], .016, '#cbb893', 'plain', 4); m.lathe((.5, .02, 0), [(.0, 0), (.42, .05), (.36, .22), (0, .3)], '#3f7a78', 'fabric', 10)
@both('gozzo2')
def _(m, lod):
    x, bw, g = hull(m, 7.6, 2.5, 1.15, lod, .55, .7, '#e7cf9e'); bx(m, .1, 1.9, .3, 1.55, -.72, .72, '#f6f0e2', 'plain'); bx(m, -.15, 2.05, 1.55, 1.63, -.86, .86, '#ffffff', 'wood', 1)
    for sg in (-1, 1): bx(m, .4, 1.6, .95, 1.42, sg*.721, sg*.73, '#10161a', 'dark')
    bx(m, 1.9, 1.91, .95, 1.42, -.55, .55, '#10161a', 'dark')
    if lod: return
    for sg in (-1, 1): m.tube([(-3.3, .8, sg*.75), (-3.3, 2.0, sg*.7), (-.2, 2.05, sg*.8)], .02, '#d9d2c2', 'metal', 5)
    G = np.stack([np.stack([np.linspace(-3.3, -.1, 5), 2.06+.08*np.sin(np.linspace(0, P, 5)), np.full(5, z)], 1) for z in (-.8, 0, .8)]); G[1, :, 1] += .12; m.grid(G, G[..., [0, 2]], '#f3e8cf', 'fabric', flip=False); m.grid(G-[0, .01, 0], G[..., [0, 2]], '#f3e8cf', 'fabric', flip=True); m.tube([(1.2, 1.6, 0), (1.2, 3.0, 0)], .025, '#d9d2c2', 'metal', 5); m.lathe((-2., .1, .2), [(0, 0), (.5, .06), (.4, .3), (0, .42)], '#c98a3c', 'fabric', 10)
@both('sail')
def _(m, lod):
    x, bw, g = hull(m, 10.2, 3.1, 1.6, lod, .35, .72, '#c89a5c', '#22364a', .4); n = len(x); dk = np.stack([np.stack([x, g+.02, z*np.maximum(bw-.05, .01)], 1) for z in (-1, 1)], 1); m.grid(dk, dk[..., [2, 0]], '#c9a06a', 'wood', N=Y, flip=True); bx(m, -1.5, 2.2, 1.2, 1.72, -.75, .75, '#f8f4ea', 'plain')
    for sg in (-1, 1): [bx(m, u, u+.55, 1.40, 1.58, sg*.751, sg*.76, '#10161a', 'dark') for u in (-1.1, -.2, .7)]
    m.tube([(.9, 1.2, 0), (.9, 14.2, 0)], [.085, .05], '#e9e2d2', 'metal', 7); m.tube([(.9, 2.6, 0), (-3.6, 2.7, 0)], .06, '#e9e2d2', 'metal', 6); s = np.linspace(0, 1, 8); m.tube(np.stack([.7-4.1*s, 2.82+.03*np.sin(s*20), 0*s], 1), .17*np.sin(P*np.clip(s*.9+.08, 0, 1))**.4, '#ffffff', 'fabric', 7, E=1)
    for q in ((5.2, 1.7, 0), (-4.9, 1.5, 0), (.6, 1.3, 1.45), (.6, 1.3, -1.45)): m.tube([q, (.9, 14.0, 0)], .009, '#cfcac0', 'metal', 3)
    if not lod: [m.tube([(.9, h, -w), (.9, h, w)], .022, '#e9e2d2', 'metal', 4) for h, w in ((6.2, 1.0), (10., .75))]; m.tube([(5.0, 1.7, 0), (4.9, 2.4, 0), (4., 2.35, .9), (4., 1.65, .95)], .016, '#d8d8d8', 'metal', 4); m.tube([(4.9, 2.4, 0), (4., 2.35, -.9), (4., 1.65, -.95)], .016, '#d8d8d8', 'metal', 4)
def wheel(m, x, y, z, r, w, lod, sg):
    k = 20 if not lod else 9; pr = [(r*.62, -w/2), (r*.93, -w/2), (r, -w*.32), (r, w*.32), (r*.93, w/2), (r*.62, w/2)]
    def ring(pr, c, la): an = np.linspace(0, 2*P, k+1); p = np.array(pr); G = np.stack([x+p[:, 0][:, None]*np.cos(an), y+p[:, 0][:, None]*np.sin(an), np.repeat(z+sg*p[:, 1][:, None], k+1, 1)], -1); m.grid(G, G[..., :2], c, la, flip=sg > 0)
    ring(pr, '#1b1b1c', 'plain'); ring([(r*.62, w*.42), (r*.5, w*.30), (r*.28, w*.40), (.012, w*.46)], '#d9d6cf', 'metal')
def shell(m, X, W, H0, H1, lod, e=2.6, k=22, paint=None, la='plain', E=1, crown=1., rake=None):
    """superellipse sections along x; W half width, H0..H1 vertical range"""
    k = k if not lod else 10; a = np.linspace(-P/2, 1.5*P, k+1); c, s = np.cos(a), np.sin(a); cz = np.sign(c)*np.abs(c)**(2/e); cy = np.sign(s)*np.abs(s)**(2/e); G = np.stack([np.repeat(X[:, None], k+1, 1), ((H0+H1)/2)[:, None]+((H1-H0)/2)[:, None]*cy, W[:, None]*cz], -1); d_ = np.sign(X[0]-X[-1])
    def cap(g, sg): c_ = g.mean(0); return [c_+(g-c_)*q+[sg*d_*b, 0, 0] for q, b in ((.03, .05), (.55, .045), (.88, .028), (.97, .012))]
    G = np.stack(cap(G[0], 1)+list(G)+cap(G[-1], -1)[::-1]); lx = abs(X[0]-X[-1]); rk = rake or (0, 0, 0)
    def shear(x, y): f = np.clip((X[0]-x)*d_/lx, 0, 1); return x-d_*np.clip(y-rk[2], 0, None)*(rk[0]*np.clip(1-2.2*f, 0, 1)-rk[1]*np.clip(2.2*f-1.2, 0, 1))
    if rake: G[..., 0] = shear(G[..., 0], G[..., 1])
    xs = np.linspace(X[0], X[-1], 400); o_ = np.argsort(X); it = lambda A: np.interp(xs, X[o_], np.broadcast_to(A, X.shape)[o_]); m.sh = (xs, it(W), it(H0), it(H1), e, shear, d_); m.grid(G, G[..., [0, 1]], paint if paint is not None else '#ffffff', la, flip=True, E=E); return G
def under(m, l, w): # the dark a parked car keeps beneath itself
    a = np.linspace(0, 2*P, 20, endpoint=False); f = lambda k, y: np.stack([np.sign(np.cos(a))*np.abs(np.cos(a))**.5*l*k, a*0+y, np.sign(np.sin(a))*np.abs(np.sin(a))**.5*w*k], 1); n = 20
    V = np.r_[f(1, .004), f(.86, .006), [[0, .007, 0]]]; C_ = np.r_[np.tile(hexc('#5e564c'), (n, 1)), np.tile(hexc('#1c1916'), (n+1, 1))]; T = [[i, n+i, n+(i+1) % n] for i in range(n)]+[[i, n+(i+1) % n, (i+1) % n] for i in range(n)]+[[n+i, 2*n, n+(i+1) % n] for i in range(n)]; m.add(V, (0, 1, 0), V[:, [0, 2]], C_, 'dark', T)
def pane_(m, q, nrm):
    """glass lies on the last shell: the quad is cut up and every point laid onto the body"""
    q = np.array(q, float); u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 5), indexing='ij'); u, v = u[..., None], v[..., None]; G = (q[0]*(1-u)+q[1]*u)*(1-v)+(q[3]*(1-u)+q[2]*u)*v; xs, W, H0, H1, e, shear, d_ = m.sh; x, y, z = (G[..., i, None] for i in range(3)); yc, h = (H0+H1)/2, (H1-H0)/2; room = np.clip(1-np.abs((y-yc)/h)**e, 0, None)**(1/e)*W
    if abs(nrm[2]) > .5: i = np.abs(xs-x).argmin(-1); G[..., 2] = np.sign(nrm[2])*(np.take_along_axis(room, i[..., None], -1)[..., 0]+.007)
    else:
        ins = room >= np.abs(z)*.985; sc = np.where(ins, xs*np.sign(nrm[0]), -9.); k = sc.argmax(-1); X_ = xs[k]; edge = (k == 0) | (k == len(xs)-1); G[..., 0] = shear(X_, G[..., 1])+np.sign(nrm[0])*np.where(edge, .064, .034)
    f = (np.cross(G[1:, :-1]-G[:-1, :-1], G[:-1, 1:]-G[:-1, :-1])@np.array(nrm, float)).sum() < 0; m.grid(G, np.concatenate([u, v], -1), '#10161a', 'dark', flip=bool(f), E=.9)
@both('car60')
def _(m, lod): # rear-engined city car, 1960s proportions, no maker
    under(m, 1.42, 0.62)
    n = 26 if not lod else 11; s = np.linspace(0, 1, n); x = 1.48-2.96*s; W = .64*np.clip(np.sin(P*np.clip(s*.93+.035, 0, 1)), 0, 1)**.22; h1 = .47+.34*sm(-.02, .16, s)+.06*sm(.1, .4, s)-.32*sm(.86, 1.02, s); h0 = .24+.10*sm(.12, 0, s)+.12*sm(.88, 1, s); shell(m, x, W, h0, h1, lod, 3.2)
    n2 = 18 if not lod else 9; s = np.linspace(0, 1, n2); x = .62-1.72*s; w = .555*np.clip(np.sin(P*np.clip(s*.88+.07, 0, 1)), .02, 1)**.22; top = .80+.53*np.clip(np.sin(P*np.clip(s*.80+.10, 0, 1)), 0, 1)**.62-.0; G = shell(m, x, w, np.full(n2, .55), top, lod, 3.0, rake=(.40, .30, .84))
    pane = lambda q, n: pane_(m, q, n)
    for sg in (-1, 1): pane([(.42, .84, sg*.565), (-.12, .84, sg*.580), (-.12, 1.20, sg*.545), (.20, 1.19, sg*.535)], (0, .1, sg)); pane([(-.17, .84, sg*.580), (-.78, .86, sg*.565), (-.66, 1.16, sg*.525), (-.17, 1.20, sg*.545)], (0, .1, sg))
    pane([(.60, .87, -.40), (.60, .87, .40), (.30, 1.19, .33), (.30, 1.19, -.33)], (.8, .6, 0)); pane([(-1.05, .92, .36), (-1.05, .92, -.36), (-.80, 1.12, -.30), (-.80, 1.12, .30)], (-.8, .5, 0))
    for xs in (.95, -.92):
        for sg in (-1, 1): wheel(m, xs, .255, sg*.57, .255, .14, lod, sg); a = np.linspace(-.1, P+.1, 9); G = np.stack([np.stack([xs+.31*np.cos(a), .255+.31*np.sin(a), np.full(9, sg*.60)], 1), np.stack([xs+.31*np.cos(a), .255+.31*np.sin(a), np.full(9, sg*.655)], 1)], 0); m.grid(G, G[..., :2], '#ffffff', 'plain', E=1, flip=sg > 0); m.grid(G, G[..., :2], '#1a1a1a', 'plain', flip=sg < 0)
    if lod: return
    for sg in (-1, 1): m.tube([(1.34, .60, sg*.44), (1.43, .60, sg*.44)], [.115, .105], '#e8e6e0', 'metal', 12); m.tube([(1.425, .60, sg*.44), (1.435, .60, sg*.44)], [.092, .06], '#fff4da', 'emit', 12, E=.10); bx(m, -1.47, -1.43, .50, .60, sg*.46-.05, sg*.46+.05, '#c2201c', 'plain')
    for xs, z in ((1.50, .60), (-1.50, .60)): m.tube([(xs-np.sign(xs)*.16, .36, -.62), (xs, .36, -.45), (xs, .36, .45), (xs-np.sign(xs)*.16, .36, .62)], .035, '#e4e2dc', 'metal', 7)
@both('scooter')
def _(m, lod):
    for xs in (.62, -.58): wheel(m, xs, .22, 0, .22, .09, lod, 1); wheel(m, xs, .22, 0, .22, .09, lod, -1)
    n = 10 if not lod else 6; s = np.linspace(0, 1, n); x = -.05-.85*s; shell(m, x, .20*np.sin(P*np.clip(s*.9+.08, 0, 1))**.5+.01, .26+.10*s, .70-.16*s**3, lod, 2.4, 14); bx(m, -.30, .38, .19, .25, -.17, .17, '#ffffff', 'plain', 1)
    a = np.linspace(0, 1, 7); G = np.stack([np.stack([.40+.16*a, .22+.78*a, np.full(7, z)*(1-.45*a**2)], 1) for z in (-.24, -.12, .12, .24)]); G[[0, 3], :, 0] -= .07; m.grid(G, G[..., [2, 1]], '#ffffff', 'plain', E=1); m.grid(G-[.012, 0, 0], G[..., [2, 1]], '#ffffff', 'plain', E=1, flip=True); bx(m, -.72, -.02, .70, .78, -.13, .13, '#4a2f20', 'fabric')
    m.tube([(.62, .24, 0), (.52, 1.0, 0)], .035, '#ffffff', 'plain', 7, E=1); m.tube([(.46, 1.05, -.33), (.54, 1.03, 0), (.46, 1.05, .33)], .02, '#d8d6d0', 'metal', 6); m.tube([(.50, 1.0, 0), (.63, .99, 0)], [.10, .085], '#ffffff', 'plain', 10, caps=True, E=1); m.tube([(.62, .99, 0), (.64, .99, 0)], [.075, .05], '#fff4da', 'emit', 10, E=.08); q = np.linspace(-.3, P+.3, 8); G = np.stack([np.stack([.62+.255*np.cos(q), .22+.255*np.sin(q), np.full(8, z)], 1) for z in (-.075, .075)]); m.grid(G, G[..., :2], '#ffffff', 'plain', E=1, flip=False); m.grid(G, G[..., :2], '#222222', 'plain', flip=True)
@both('ape')
def _(m, lod): # three-wheeled market truck with lemons
    n = 9; s = np.linspace(0, 1, n); shell(m, 1.35-1.05*s, .60*np.clip(np.sin(P*np.clip(s*.6+.22, 0, 1)), 0, 1)**.3, .30+0*s, 1.52-.38*(1-s)**2.2, lod, 4.5); bx(m, -1.35, .30, .52, .60, -.68, .68, '#ffffff', 'plain', 1)
    for z in (-.67, .67): bx(m, -1.35, .28, .60, .92, z-.02, z+.02, '#ffffff', 'plain', 1)
    bx(m, -1.37, -1.33, .60, .92, -.68, .68, '#ffffff', 'plain', 1); wheel(m, 1.0, .23, 0, .23, .11, lod, 1); wheel(m, 1.0, .23, 0, .23, .11, lod, -1); [wheel(m, -.75, .23, sg*.58, .23, .11, lod, sg) for sg in (-1, 1)]
    for sg in (-1, 1): bx(m, .42, .98, .90, 1.32, sg*.585, sg*.602, '#10161a', 'dark')
    m.add([(1.345, .92, -.46), (1.345, .92, .46), (1.20, 1.34, .44), (1.20, 1.34, -.44)], (.9, .4, 0), [[0, 0], [1, 0], [1, 1], [0, 1]], '#10161a', 'dark', [[0, 2, 1], [0, 3, 2]])
    if not lod: [crate(m, -1.25+i*.40, .60, z, c) for i, c in enumerate(['#e8c22a', '#e8c22a', '#d8642c']) for z in (-.38, 0., .38)]
@both('lamp')
def _(m, lod):
    m.lathe((0, 0, 0), [(.20, 0), (.20, .12), (.15, .2), (.15, .5), (.10, .6), (.07, .75), (.055, 1.4), (.05, 3.7), (.075, 3.75), (.05, 3.85)], IRON, 'metal', 10 if not lod else 5); lamp(m, (0, 4.12, 0), 1.5, lod, .62)
    if not lod: [m.tube(np.stack([np.linspace(0, .5, 7)*sg, 3.45+.25*np.sin(np.linspace(0, P, 7)), np.zeros(7)], 1), .016, IRON, 'metal', 5) for sg in (-1, 1)]; [potg(m, (sg*.5, 3.05, 0), .55, IRON, 8) for sg in (-1, 1)]
@both('lamp2')
def _(m, lod): # corniche lamp, single arm over the parapet, arm along +z
    m.lathe((0, 0, 0), [(.16, 0), (.16, .3), (.08, .5), (.06, 1.2), (.05, 5.0)], '#3b4442', 'metal', 8 if not lod else 5); a = np.linspace(0, 1, 9); m.tube(np.stack([0*a, 4.9+.75*np.sin(a*P*.62), 1.5*a], 1), .035, '#3b4442', 'metal', 6); lamp(m, (0, 5.35, 1.5), 1.35, lod, .62)
@both('bench')
def _(m, lod):
    for i in range(3): bx(m, -.85, .85, .44, .48, -.20+i*.14, -.08+i*.14, '#a8743f', 'wood')
    for i in range(3): bx(m, -.85, .85, .58+i*.13, .68+i*.13, -.27-i*.03, -.24-i*.03, '#a8743f', 'wood')
    for x in (-.7, .7): bx(m, x-.03, x+.03, 0, .44, -.22, .20, IRON, 'metal'); bx(m, x-.03, x+.03, .44, .95, -.33, -.28, IRON, 'metal')
@both('chevron')
def _(m, lod):
    m.tube([(0, 0, 0), (0, 1.5, 0)], .03, '#9a9d9c', 'metal', 5); bx(m, -.33, .33, .75, 1.45, .03, .05, '#f3f1ea', 'metal'); bx(m, -.33, .33, .75, 1.45, .0, .03, '#6a6d6c', 'metal', f='xXyYz')
    for sg in (1, -1): d = np.array([.6, .8*sg, 0]); d /= np.linalg.norm(d); m.box((.0, 1.10-sg*.145, .055), [d, np.cross([0, 0, 1], d), [0, 0, 1]], (.22, .075, .006), '#15161a', 'plain')
@both('mirror')
def _(m, lod):
    m.tube([(0, 0, 0), (0, 2.6, 0)], .035, '#c9c7c0', 'metal', 6); a = np.linspace(0, P/2*.5, 5); an = np.linspace(0, 2*P, 19); rr = .42*np.sin(a)/np.sin(a[-1]); zz = .14*np.cos(a); G = np.stack([rr[:, None]*np.cos(an), 2.45+rr[:, None]*np.sin(an), np.repeat(zz[:, None], 19, 1)], -1); m.grid(G, G[..., :2]*0+.5, '#ffffff', 'glass', flip=False); m.tube(np.stack([.44*np.cos(an), 2.45+.44*np.sin(an), np.full(19, .1)], 1), .03, '#d8432c', 'metal', 6); bx(m, -.3, .3, 2.15, 2.75, .02, .06, '#77736a', 'metal', f='z')
@both('stall')
def _(m, lod): # market stall: striped canopy, crates of lemons, oranges, tomatoes
    for x in (-1.4, 1.4):
        for z in (-.8, .8): m.tube([(x, 0, z), (x, 2.3 if z < 0 else 2.05, z)], .025, '#b99a6a', 'wood', 5)
    k = 12
    for i in range(k): x0, x1 = -1.6+3.2*i/k, -1.6+3.2*(i+1)/k; o = np.array([x0, 2.36, -1.0]); [m.quad(o+[0, dy, 0], (0, -.42, 2.1) if f else (x1-x0, 0, 0), (x1-x0, 0, 0) if f else (0, -.42, 2.1), '#ffffff' if i % 2 else '#f6f0e0', 'fabric', E=float(i % 2)) for f, dy in ((True, 0), (False, -.01))]; m.quad((x0, 1.76, 1.1), (x1-x0, 0, 0), (0, .18, 0), '#ffffff' if i % 2 else '#f6f0e0', 'fabric', E=float(i % 2))
    m.quad((-1.4, 0, .78), (2.8, 0, 0), (0, .78, 0), '#e4d6b8', 'fabric'); m.quad((-1.4, .78, .8), (2.8, 0, 0), (0, .12, -1.2), '#b98a5a', 'wood')
    if not lod: [crate(m, -1.32+i*.45, .80+j*.05, .55-j*.42, c, .40, 12) for j in range(2) for i, c in enumerate([['#ecc92e', '#ecc92e', '#e27a2a', '#c93a26', '#7f9a3c', '#ecc92e'], ['#e27a2a', '#8a2f4a', '#ecc92e', '#5c7a34', '#ecc92e', '#c93a26']][j])]
@both('sunbed')
def _(m, lod):
    bx(m, -.32, .32, .28, .33, -.55, .85, '#ffffff', 'fabric', 1); d = np.array([0, .5, -.86]); d /= np.linalg.norm(d); m.box((0, .52, -.86), [[1, 0, 0], np.cross(d, [1, 0, 0]), d], (.32, .025, .38), '#ffffff', 'fabric', E=1); [bx(m, x-.02, x+.02, 0, .28, z-.02, z+.02, '#e9e2d2', 'wood') for x in (-.3, .3) for z in (-.5, .8)]
@both('nets')
def _(m, lod): r = np.random.default_rng(2); [m.lathe((x, 0, z), [(0, 0), (s, .02), (s*.85, .22), (s*.4, .40), (0, .46)], '#ffffff', 'fabric', 11, E=1) for x, z, s, c in ((0, 0, .62, '#3f7f7a'), (.7, .3, .45, '#b3733a'))]; [m.lathe((x, .3, z), [(0, 0), (.09, .03), (.09, .13), (0, .16)], '#e06a2c', 'plain', 7) for x, z in ((.2, .1), (-.25, .2), (.1, -.3), (.75, .3))]
@both('crates')
def _(m, lod): [crate(m, x, y, z, c, .42, 9) for x, y, z, c in ((-.45, 0, 0, '#ecc92e'), (0, 0, 0, '#e27a2a'), (-.22, .2, 0, '#ecc92e'), (-.4, 0, .4, '#c9d0d4'))]
@both('buoy')
def _(m, lod): m.lathe((0, -.25, 0), [(0, 0), (.26, .08), (.32, .28), (.22, .48), (.05, .56), (.04, .72), (0, .74)], '#ffffff', 'plain', 12, E=1)
@both('bell')
def _(m, lod): m.lathe((0, 0, 0), [(.62, 0), (.55, .12), (.42, .45), (.36, .85), (.2, 1.0), (0, 1.02)], '#8a6a30', 'metal', 18); bx(m, -1.4, 1.4, 1.05, 1.25, -.08, .08, '#5a3f28', 'wood')
@both('bulb')
def _(m, lod): m.lathe((0, -.03, 0), [(.0, -.045), (.04, -.02), (.046, .015), (.02, .055)], '#ffb45c', 'emit', 6 if not lod else 4, E=.95)
@both('cone')
def _(m, lod): m.lathe((0, 0, 0), [(.2, 0), (.2, .03), (.14, .04), (.03, .5), (0, .5)], '#e2582a', 'plain', 10)
def lights_(m, xf, xr, y, z, r=.1):
    for sg in (-1, 1): m.tube([(xf-.09, y, sg*z), (xf, y, sg*z)], [r*1.12, r*1.05], '#e8e6e0', 'metal', 12); m.tube([(xf-.002, y, sg*z), (xf+.012, y, sg*z)], [r*.9, r*.6], '#fff4da', 'emit', 12, E=.10); bx(m, xr-.02, xr+.02, y-.09, y+.05, sg*z-.05, sg*z+.05, '#c2201c', 'plain')
@both('van60')
def _(m, lod): # forward-control delivery van, two-tone, no maker
    under(m, 1.9, 0.76)
    n = 22 if not lod else 9; s = np.linspace(0, 1, n); x = 1.95-3.95*s; W = .80*np.clip(np.sin(P*np.clip(s*.95+.03, 0, 1)), 0, 1)**.12; shell(m, x, W, np.full(n, .32)+.1*sm(.1, 0, s), .98+.02*s, lod, 5.); shell(m, x*.985-.02, W*.965, np.full(n, .9), .98+.90*np.clip(np.sin(P*np.clip(s*.93+.045, 0, 1)), 0, 1)**.30, lod, 4.5, paint='#f4ecd8', E=0, rake=(.22, .08, .98))
    for sg in (-1, 1): pane_(m, [(1.50, 1.10, sg*.800), (.80, 1.10, sg*.803), (.80, 1.58, sg*.800), (1.36, 1.56, sg*.790)], (0, .1, sg)); [pane_(m, [(a, 1.14, sg*.806), (a-.62, 1.14, sg*.806), (a-.62, 1.56, sg*.803), (a, 1.56, sg*.803)], (0, .1, sg)) for a in (.68, -.10, -.88)]
    pane_(m, [(1.93, 1.10, -.60), (1.93, 1.10, .60), (1.80, 1.50, .55), (1.80, 1.50, -.55)], (.95, .25, 0)); pane_(m, [(-1.99, 1.15, .5), (-1.99, 1.15, -.5), (-1.90, 1.46, -.46), (-1.90, 1.46, .46)], (-1, .2, 0))
    for xs in (1.25, -1.25):
        for sg in (-1, 1): wheel(m, xs, .31, sg*.70, .31, .17, lod, sg); a = np.linspace(-.05, P+.05, 9); G = np.stack([np.stack([xs+.38*np.cos(a), .31+.38*np.sin(a), np.full(9, sg*z)], 1) for z in (.74, .835)]); m.grid(G, G[..., :2], '#ffffff', 'plain', E=1, flip=sg > 0); m.grid(G, G[..., :2], '#161616', 'plain', flip=sg < 0)
    if lod: return
    lights_(m, 2.02, -2.03, .72, .56, .11); [m.tube([(xs-np.sign(xs)*.12, .40, -.80), (xs, .40, -.62), (xs, .40, .62), (xs-np.sign(xs)*.12, .40, .80)], .045, '#e4e2dc', 'metal', 7) for xs in (2.09, -2.10)]; [m.tube([(-1.5, 1.98, z), (1.2, 1.98, z)], .018, '#d8d4c8', 'metal', 5) for z in (-.5, .5)]; [m.tube([(x_, 1.98, -.5), (x_, 1.98, .5)], .016, '#d8d4c8', 'metal', 5) for x_ in (-1.4, -.6, .2, 1.)]; [bx(m, a, a+.6, 2.0, 2.0+h, -.34, .3, c, 'wood') for a, h, c in ((-1.2, .26, '#b98a52'), (-.45, .36, '#a07040'), (.35, .2, '#c79a62'))]; m.tube([(1.99, .82, 0), (2.02, .82, 0)], [.10, .09], '#d8d4c8', 'metal', 14)
@both('sedan60')
def _(m, lod): # three-box family saloon with small fins, no maker
    under(m, 1.92, 0.74)
    n = 30 if not lod else 12; s = np.linspace(0, 1, n); x = 1.98-3.96*s; W = .76*np.clip(np.sin(P*np.clip(s*.955+.022, 0, 1)), 0, 1)**.13; h1 = .64+.17*sm(-.02, .06, s)+.05*sm(.1, .5, s)-.05*sm(.75, .9, s)-.14*sm(.965, 1.01, s); h0 = .28+.08*sm(.08, 0, s)+.09*sm(.93, 1, s); shell(m, x, W, h0, h1, lod, 4.4); k = 14 if not lod else 7; s = np.linspace(0, 1, k); x = .72-1.98*s; w = .64*np.clip(np.sin(P*np.clip(s*.86+.08, 0, 1)), .02, 1)**.16; shell(m, x, w, np.full(k, .72), .86+.52*np.clip(np.sin(P*np.clip(s*.84+.08, 0, 1)), 0, 1)**.42, lod, 4., paint='#f6f0e0', E=0, rake=(.62, .50, .84))
    for sg in (-1, 1): pane_(m, [(.50, .91, sg), (-.18, .91, sg), (-.18, 1.25, sg), (.26, 1.24, sg)], (0, .15, sg)); pane_(m, [(-.24, .91, sg), (-.96, .91, sg), (-.78, 1.23, sg), (-.24, 1.25, sg)], (0, .15, sg)); bx(m, -1.7, 1.75, .70, .72, sg*.752, sg*.768, '#e4e2dc', 'metal')
    pane_(m, [(.76, .91, -.49), (.76, .91, .49), (.42, 1.25, .42), (.42, 1.25, -.42)], (.75, .65, 0)); pane_(m, [(-1.26, .93, .47), (-1.26, .93, -.47), (-.98, 1.22, -.40), (-.98, 1.22, .40)], (-.75, .6, 0))
    for xs in (1.22, -1.18):
        for sg in (-1, 1): wheel(m, xs, .29, sg*.655, .29, .15, lod, sg); a = np.linspace(-.05, P+.05, 9); G = np.stack([np.stack([xs+.345*np.cos(a), .29+.345*np.sin(a), np.full(9, sg*z)], 1) for z in (.70, .772)]); m.grid(G, G[..., :2], '#ffffff', 'plain', E=1, flip=sg > 0); m.grid(G, G[..., :2], '#161616', 'plain', flip=sg < 0)
    if lod: return
    lights_(m, 2.03, -2.03, .62, .56, .095); bx(m, 2.0, 2.035, .50, .70, -.42, .42, '#8f918e', 'metal'); [bx(m, 2.03, 2.046, y, y+.012, -.42, .42, '#f0eee6', 'metal') for y in (.53, .57, .61, .65)]; [m.tube([(xs-np.sign(xs)*.2, .40, -.78), (xs, .40, -.6), (xs, .40, .6), (xs-np.sign(xs)*.2, .40, .78)], .045, '#e4e2dc', 'metal', 7) for xs in (2.10, -2.10)]
@both('spider60')
def _(m, lod): # little open two-seater
    n = 28 if not lod else 12; s = np.linspace(0, 1, n); x = 1.75-3.5*s; W = .70*np.clip(np.sin(P*np.clip(s*.93+.035, 0, 1)), 0, 1)**.28; h1 = .42+.30*sm(-.03, .22, s)+.03*np.sin(s*7)-.20*sm(.80, 1.02, s); shell(m, x, W, .22+.12*sm(.12, 0, s)+.14*sm(.9, 1, s), h1, lod, 2.7); m.lathe((-.30, .745, 0), [(.02, .0), (.50, .012), (.545, .02)], '#3a231a', 'plain', 18)
    for z in (-.25, .25): bx(m, -.62, -.52, .66, .95, z-.19, z+.19, '#8a4a2c', 'fabric'); bx(m, -.55, -.15, .74, .78, z-.18, z+.18, '#8a4a2c', 'fabric')
    pane_(m, [(.30, .76, -.52), (.30, .76, .52), (.12, 1.04, .47), (.12, 1.04, -.47)], (.8, .6, 0)); pane_(m, [(.115, 1.04, -.47), (.115, 1.04, .47), (.295, .76, .52), (.295, .76, -.52)], (-.8, -.6, 0))
    for xs in (1.12, -1.05):
        for sg in (-1, 1): wheel(m, xs, .285, sg*.60, .285, .15, lod, sg); a = np.linspace(-.05, P+.05, 9); G = np.stack([np.stack([xs+.335*np.cos(a), .285+.335*np.sin(a), np.full(9, sg*z)], 1) for z in (.62, .715)]); m.grid(G, G[..., :2], '#ffffff', 'plain', E=1, flip=sg > 0); m.grid(G, G[..., :2], '#161616', 'plain', flip=sg < 0)
    if lod: return
    lights_(m, 1.63, -1.72, .55, .50, .09); m.tube([(.30, .75, -.53), (.12, 1.05, -.48), (.12, 1.05, .48), (.30, .75, .53)], .014, '#e4e2dc', 'metal', 5); m.tube([(1.60, .35, -.6), (1.76, .35, -.4), (1.76, .35, .4), (1.60, .35, .6)], .03, '#e4e2dc', 'metal', 7); a = np.linspace(0, 2*P, 15); m.tube(np.stack([.02+.06*np.sin(a), .86+.15*np.sin(a), -.25+.16*np.cos(a)], 1), .012, '#4a2a1a', 'wood', 5)
@both('bike')
def _(m, lod):
    a = np.linspace(0, 2*P, 19 if not lod else 9)
    for x in (.52, -.52): m.tube(np.stack([x+.33*np.cos(a), .34+.33*np.sin(a), a*0], 1), .017, '#22211f', 'plain', 5); (not lod) and [m.tube([(x, .34, 0), (x+.32*np.cos(t), .34+.32*np.sin(t), 0)], .003, '#c9c7c0', 'metal', 3) for t in np.arange(10)*.628]
    B, S_, H_ = np.array([-.08, .30, 0]), np.array([-.22, .82, 0]), np.array([.34, .82, 0]); [m.tube([p, q], .016, '#ffffff', 'metal', 5, E=1) for p, q in ((B, S_), (B, H_-[0, .1, 0]), (S_-[-.02, .06, 0], H_), (B, (-.52, .34, 0)), (S_-[0, .1, 0], (-.52, .34, 0)), (H_, (.52, .34, 0)))]; m.tube([S_, S_+[-.03, .1, 0]], .012, '#c9c7c0', 'metal', 4); bx(m, -.37, -.13, .91, .96, -.07, .07, '#4a2c1c', 'fabric'); m.tube([H_, H_+[-.03, .14, 0]], .013, '#c9c7c0', 'metal', 4); m.tube([(.18, .95, -.26), (.31, .97, -.2), (.31, .97, .2), (.18, .95, .26)], .011, '#c9c7c0', 'metal', 5)
    if not lod: m.lathe((.52, .72, 0), [(.12, 0), (.16, .2), (.15, .2), (.11, .02)], '#b98a52', 'wood', 10)
def cat(name, lie):
    for lod in (0, 1):
        m = Mesh(); k = 9 if not lod else 5
        if lie: m.tube([(-.22, .07, 0), (-.14, .10, 0), (0, .10, .0), (.12, .09, 0), (.18, .08, 0)], [.02, .085, .095, .08, .03], '#ffffff', 'fabric', k, E=1); m.tube([(-.2, .05, 0), (-.28, .03, .08), (-.22, .025, .18), (-.10, .025, .2)], [.022, .02, .018, .012], '#ffffff', 'fabric', 5, E=1); h = np.array([.21, .13, .03]); [m.tube([(.1, .03, z), (.26, .02, z)], [.022, .018], '#ffffff', 'fabric', 5, E=1) for z in (-.05, .06)]
        else: m.tube([(-.10, .03, 0), (-.08, .12, 0), (0, .24, 0), (.05, .33, 0)], [.06, .10, .075, .045], '#ffffff', 'fabric', k, E=1); m.tube([(-.13, .03, 0), (-.2, .025, .08), (-.12, .02, .17), (.0, .02, .18)], [.022, .02, .018, .01], '#ffffff', 'fabric', 5, E=1); h = np.array([.085, .39, .01]); [m.tube([(.05, .22, z), (.075, .01, z)], [.026, .018], '#ffffff', 'fabric', 5, E=1) for z in (-.035, .035)]
        m.lathe(h-[0, .055, 0], [(.0, 0), (.045, .015), (.062, .05), (.05, .09), (0, .108)], '#ffffff', 'fabric', k, E=1); [m.tube([h+[0, .03, z], h+[.005, .085, z*1.25]], [.026, .002], '#ffffff', 'fabric', 4, E=1) for z in (-.036, .036)]; LIB[name+('_l' if lod else '')] = m.arrays()
cat('cat', False); cat('catl', True)
@both('barrel')
def _(m, lod): m.lathe((0, 0, 0), [(.23, 0), (.29, .25), (.305, .43), (.29, .61), (.235, .86), (.20, .84), (0, .84)], '#a87c50', 'wood', 16 if not lod else 7); (not lod) and [m.lathe((0, y, 0), [(r_, 0), (r_, .045)], '#4a4642', 'metal', 16) for y, r_ in ((.07, .258), (.24, .294), (.57, .298), (.75, .266))]
@both('board')
def _(m, lod): # chalk board outside a kitchen, folding
    for sg in (-1, 1): d = np.array([0, .95, -sg*.2]); d /= np.linalg.norm(d); ax = np.array([[1, 0, 0], d, np.cross([1, 0, 0], d)]); c = np.array([0, .46, sg*.12]); m.box(c, ax, (.30, .47, .018), '#8a5c34', 'wood'); m.box(c+ax[2]*np.sign(ax[2][2]*sg)*.012+[0, .02, 0], ax, (.25, .38, .010), '#26302c', 'plain'); (not lod) and [m.box(c+ax[2]*np.sign(ax[2][2]*sg)*.024+ax[1]*(.28-.075*i), ax, (.17-.05*((i*7) % 3), .010, .002), '#e9e6da' if i else '#e8b23a', 'plain') for i in range(8)]
@both('rack')
def _(m, lod): # postcards and straw bags at a shop door
    m.tube([(0, 0, 0), (0, 1.7, 0)], .02, '#d8d4c8', 'metal', 5); r = np.random.default_rng(3)
    for k in range(4): a = k*P/2+.3; d = np.array([np.cos(a), 0, np.sin(a)]); t = np.array([-d[2], 0, d[0]]); [m.box(d*.15+t*x_+Y*(.55+.2*j), [t, Y, d], (.065, .085, .006), ['#8fb8c4', '#e8a878', '#2a6a8a', '#f0c890', '#6a8a5a', '#d86a4a'][r.integers(6)], 'plain') for j in range(6) for x_ in ((-.075, .075) if not lod else (0,))]
@both('planter')
def _(m, lod): bx(m, -.55, .55, 0, .42, -.2, .2, '#ffffff', 'stucco', 1, 'xXYzZ'); bx(m, -.59, .59, .42, .48, -.24, .24, '#ffffff', 'stucco', 1)
@both('fishbox')
def _(m, lod):
    r = np.random.default_rng(5)
    for j in range(3):
        o = np.array([(j % 2)*.62-.3, .0 if j < 2 else .17, .04*j-.05]); [bx(m, o[0]-.28, o[0]+.28, o[1]+a, o[1]+b, o[2]+z-.008, o[2]+z+.008, '#6f9aa8' if j != 1 else '#e4e2d8', 'wood') for a, b in ((.02, .16),) for z in (-.19, .19)]; [bx(m, o[0]+x-.008, o[0]+x+.008, o[1], o[1]+.16, o[2]-.19, o[2]+.19, '#6f9aa8' if j != 1 else '#e4e2d8', 'wood') for x in (-.28, .28)]; bx(m, o[0]-.27, o[0]+.27, o[1]+.08, o[1]+.10, o[2]-.18, o[2]+.18, '#f2f6f6', 'plain')
        if not lod: [m.tube([o+[x, .12, z], o+[x+.08, .13, z+.01], o+[x+.17, .12, z+.02]], [.008, .028, .006], ['#8fa0a8', '#b8c0c4', '#c98a6a'][r.integers(3)], 'metal', 6) for x, z in zip(r.uniform(-.24, .06, 9), r.uniform(-.14, .14, 9))]
@both('handcart')
def _(m, lod):
    bx(m, -.7, .7, .55, .60, -.42, .42, '#a87c50', 'wood'); [bx(m, -.7, .7, .60, .78, z-.015, z+.015, '#8a5c34', 'wood') for z in (-.41, .41)]; [m.tube([(.6, .57, z), (1.25, .72, z)], .022, '#8a5c34', 'wood', 5) for z in (-.32, .32)]; a = np.linspace(0, 2*P, 17 if not lod else 9)
    for z in (-.50, .50): m.tube(np.stack([-.1+.36*np.cos(a), .37+.36*np.sin(a), a*0+z], 1), .025, '#5a4030', 'wood', 5); (not lod) and [m.tube([(-.1, .37, z), (-.1+.35*np.cos(t), .37+.35*np.sin(t), z)], .014, '#5a4030', 'wood', 4) for t in np.arange(8)*P/4]
    bx(m, -.65, -.6, 0, .55, -.3, -.25, '#8a5c34', 'wood'); (not lod) and [crate(m, -.62+i*.42, .60, z, c, .38) for i, c in enumerate(['#ecc92e', '#e27a2a', '#ecc92e']) for z in (-.18, .18)]
@both('drain')
def _(m, lod):
    bx(m, -.36, .36, 0, .012, -.24, .24, '#6f6a62', 'quay', 0, 'xXYzZ'); bx(m, -.29, .29, .012, .016, -.18, .18, '#23211f', 'plain', 0, 'Y')
    if not lod: [bx(m, -.27+i*.06, -.245+i*.06, .012, .024, -.18, .18, '#4a4a48', 'metal', 0, 'xXY') for i in range(10)]
@both('manhole')
def _(m, lod): m.lathe((0, 0, 0), [(.36, 0), (.36, .012), (.31, .014), (.305, .008), (.30, .016), (.0, .017)], '#4c4a47', 'metal', 24 if not lod else 10); (not lod) and [m.box((x, .018, z), I3, (.03, .003, .03), '#5d5a55', 'metal', faces='xXYzZ') for x in np.arange(-.2, .21, .1) for z in np.arange(-.2, .21, .1) if x*x+z*z < .06]
def patch(name, seed):
    for lod in (0, 1):
        m = Mesh(); r = np.random.default_rng(seed); n = 18 if not lod else 9; a = np.linspace(0, 2*P, n, endpoint=False); q = np.stack([np.clip(np.cos(a)*1.45, -1, 1)*r.uniform(.8, 1.9), a*0, np.clip(np.sin(a)*1.35, -1, 1)*r.uniform(.32, .6)], 1)*(1+.05*r.normal(size=(n, 1))); C_ = hexc('#7c756c')*r.uniform(.86, 1.12); [m.add(np.r_[q*k0+[0, h0, 0], q*k1+[0, h1, 0]], Y, np.r_[q[:, [0, 2]]*k0, q[:, [0, 2]]*k1], c, 'stucco2', [[i, (i+1) % n, n+(i+1) % n] for i in range(n)]+[[i, n+(i+1) % n, n+i] for i in range(n)]) for k0, h0, k1, h1, c in ((1., .002, .955, .011, '#5a544d'), (.955, .011, .02, .013, C_))]; LIB[name+('_l' if lod else '')] = m.arrays()
patch('patch1', 3); patch('patch2', 8); patch('patch3', 21)
if __name__ == '__main__':
    out = {}
    for k, (v, t) in LIB.items(): out[k+'|v'] = v; out[k+'|t'] = t
    np.savez(L.WORK+'/lib_c.npz', **out); print({k: len(t) for k, (v, t) in LIB.items()})
