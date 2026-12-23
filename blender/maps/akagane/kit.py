"""Models: every onsen building is generated from its own seed (massing, roof, bays, materials, signs, clutter). Local frame x right, y up, z front. -> work/kit.npz (AO baked by ao.py)"""
import numpy as np, sys
from mesh import *; from signs import CELLS
I3 = np.eye(3); KIT = {}; INFO = {}
TIMB = dict(black=(96, 84, 80), dark=(150, 128, 116), brown=(205, 165, 138), red=(190, 104, 84), grey=(190, 182, 170), fresh=(255, 222, 186))
WALL = dict(white=('plaster', (255, 252, 244)), cream=('plaster', (246, 226, 184)), ochre=('plaster', (226, 178, 104)), bengara=('plaster', (196, 104, 78)), grey=('plaster', (196, 196, 194)), pink=('plaster', (236, 196, 172)), board=('timber', (190, 164, 146)), boardD=('timber', (112, 98, 92)), boardG=('timber', (224, 214, 200)), green=('plaster', (188, 198, 168)))
ROOF = dict(slate=(255, 255, 255), black=(150, 152, 158), copper=(150, 245, 190), sekishu=(560, 260, 150), brown=(330, 230, 180), silver=(380, 385, 395))
class M(B):
    def grid(s, G, UV, flip=False, out=False, **k):
        B.grid(s, G, UV, flip, **k)
        if out and ((s.n[-1]*(s.p[-1]-s.p[-1].mean(0))).sum(1)).mean() < 0: s.n[-1] = -s.n[-1]
    def bx(s, x0, x1, y0, y1, z0, z1, layer='timber', faces=63, vert=True, **k):
        c = np.array(((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); h = (abs(x1-x0)/2, abs(y1-y0)/2, abs(z1-z0)/2); P = []; N = []; U = []; I = []; o = 0; r = (x0*3.7+y0*1.3+z0*2.1) % 1.6; lg = int(np.argmax(h))
        for a in range(3):
            for sg in (1, -1):
                if not faces >> (a*2+(sg < 0)) & 1: continue
                b, d = (a+1) % 3, (a+2) % 3; q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; q = q if sg > 0 else q[::-1]
                for x, y in q:
                    v = np.zeros(3); v[a] = h[a]*sg; v[b] = h[b]*x; v[d] = h[d]*y; w = c+v; P.append(w); n = np.zeros(3); n[a] = sg; N.append(n)
                    if layer != 'timber': U.append((w[2], w[1]) if a == 0 else (w[0], w[1]) if a == 2 else (w[0], w[2]))
                    elif a == lg: U.append((w[b]+r, w[d]))
                    else: o2 = b if d == lg else d; U.append((w[o2]+r, w[lg]+r))
                I += [(o, o+1, o+2), (o, o+2, o+3)]; o += 4
        s.add(P, N, U, I, layer=L[layer], **k)
    def strips(s, G, UV, flip=False, **k):
        a = len(s.p); B.strips(s, G, UV, flip, **k); P = np.concatenate(s.p[a:]); N = np.concatenate(s.n[a:]); c = np.repeat(G[:, :-1].mean(1)[:, None], 2, 1).reshape(-1, 3); c = np.tile(c, (G.shape[1]-1, 1))
        if ((P-c)*N).sum(1).mean() < 0: s.n[a:] = [-q for q in s.n[a:]]
    def quad(s, a, b, c, d, layer='sign', uv=None, **k): P = np.array([a, b, c, d], float); n = nrm(np.cross(P[1]-P[0], P[3]-P[0])); w, h = np.linalg.norm(P[1]-P[0]), np.linalg.norm(P[3]-P[0]); s.add(P, np.tile(n, (4, 1)), uv if uv is not None else [(0, 0), (w, 0), (w, h), (0, h)], [(0, 1, 2), (0, 2, 3)], layer=L[layer], **k)
    def sign(s, name, x0, x1, y0, y1, z, **k): u = CELLS[name]; k.setdefault('rough', 150); s.quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), 'sign', [(u[0], u[3]), (u[2], u[3]), (u[2], u[1]), (u[0], u[1])], **k)
    def lantern(s, x, y, z, r=.19, h=.46, glow=235, tint=(255, 226, 190), shape=.55):
        n = 7; t = np.linspace(0, 1, n); rr = r*(np.sin(np.pi*(t*.72+.14)))**shape; th = np.linspace(0, 2*np.pi, 11); G = np.stack([x+rr[:, None]*np.cos(th), np.broadcast_to((y-h*t)[:, None], (n, 11)), z+rr[:, None]*np.sin(th)], -1); UV = np.stack(np.broadcast_arrays(th[None]*r, (t*h)[:, None]), -1); s.grid(G, UV, out=True, layer=L['paper'], tint=tint, glow=np.broadcast_to((glow*(.72+.28*np.sin(np.pi*t)))[:, None], (n, 11)), rough=230)
        for yy in (y+.02, y-h-.02): s.cyl((x, yy-.025, z), (x, yy+.025, z), r*.62, None, 8, layer=L['timber'], tint=(60, 50, 46))
        s.cyl((x, y+.04, z), (x, y+.20, z), .008, None, 3, False, layer=L['metal'], tint=(50, 46, 44))
    def roofplane(s, a, b, c, d, th=.12, sori=.0, n=6, layer='tile', tint=(255, 255, 255), eave=True, moss=60, tw=(150, 128, 116)):
        a, b, c, d = (np.array(q, float) for q in (a, b, c, d)); v = np.linspace(0, 1, n); u = np.linspace(0, 1, 7); lo = a[None]*(1-u[:, None])+b[None]*u[:, None]; hi = d[None]*(1-u[:, None])+c[None]*u[:, None]; G = lo[None]*(1-v[:, None, None])+hi[None]*v[:, None, None]; G[..., 1] += -sori*np.sin(np.pi*v)[:, None]+sori*.5*((2*np.abs(u-.5))**4)[None]*(1-v)[:, None]**2; W_ = np.linalg.norm(b-a); S_ = np.linalg.norm((d+c)/2-(a+b)/2); up = nrm(np.cross(b-a, d-a)); x = nrm(b-a); UV = np.stack([(G-a)@x, np.broadcast_to((v*S_)[:, None], G.shape[:2])], -1)
        s.grid(G, UV, layer=L[layer], rough=120 if layer == 'tile' else 220, tint=np.minimum(tint, 255) if max(tint) <= 255 else (255, 255, 255), moss=np.broadcast_to((moss*(1.2-v))[:, None], G.shape[:2]), glow=0)
        if max(tint) > 255: s.c[-1][:, :3] = np.round((np.array(tint)/640.)**(1/1.6)*255); s.m[-1][:, 0] = 40; s.m[-1][:, 1] = 80
        s.grid(G-up*th, UV, flip=True, layer=L['timber'], rough=200, tint=tw)
        E = np.stack([G[0], G[0]-up*th], 1); s.grid(E, np.stack([np.stack([u*W_, 0*u], 1), np.stack([u*W_, 0*u+th], 1)], 1), layer=L['timber'], rough=130, tint=tw)
        for k in (0, -1): E = np.stack([G[:, k], G[:, k]-up*th*1.6], 1); s.grid(E, np.stack([np.stack([v*S_, 0*v], 1), np.stack([v*S_, 0*v+th], 1)], 1), layer=L['timber'], rough=190, tint=tw)
        if eave and layer == 'tile':
            m = int(W_/.56); out = nrm(np.cross(x, [0, 1, 0])); out = out if out@up > 0 else -out
            for i in range(m): p = a+(b-a)*(i+.5)/m; p = p+[0, float(np.interp((i+.5)/m, u, G[0, :, 1]))-p[1], 0]; s.cyl(p-out*.05+up*.02, p+out*.035+up*.02, .062, None, 6, layer=L['tile'], tint=(150, 150, 150), rough=100)
    def ridge(s, p, q, r=.15, tint=(200, 200, 200)):
        p, q = np.array(p, float), np.array(q, float); d = nrm(q-p); w = nrm(np.cross(d, [0, 1, 0])); u = np.cross(w, d); l = np.linalg.norm(q-p)/2
        for k, (hw, y0, y1) in enumerate(((r*1.25, -.10, .08), (r*.9, .08, .22))): s.box((p+q)/2+u*(y0+y1)/2, np.stack([w, u, d]), (hw, (y1-y0)/2, l+.05*k), layer=L['tile'], tint=tint, rough=110, moss=70)
        s.cyl(p+u*.24, q+u*.24, r*.62, None, 7, layer=L['tile'], tint=tint, rough=100)
        for e, sg in ((p, -1), (q, 1)): s.box(e+u*.16+d*sg*.10, np.stack([w, u, d]), (r*1.7, .27, .07), layer=L['tile'], tint=tint, rough=110); s.cyl(e+u*.40+d*sg*.02, e+u*.58+d*sg*.13, r*.6, .02, 6, layer=L['tile'], tint=tint)
def window(b, x0, x1, y0, y1, z, kind, r, glow, tm):
    g = int(glow*r.uniform(.62, 1.1)); w = x1-x0; h = y1-y0; fr = .055; warm = (255, int(r.uniform(214, 240)), int(r.uniform(165, 215)))
    b.bx(x0, x1, y0, y0+fr, z-.08, z+.03, tint=tm, faces=16 | 4); b.bx(x0, x1, y1-fr, y1, z-.08, z+.03, tint=tm, faces=16 | 8); b.bx(x0, x0+fr, y0, y1, z-.08, z+.03, tint=tm, faces=17); b.bx(x1-fr, x1, y0, y1, z-.08, z+.03, tint=tm, faces=18)
    if kind == 'dark': b.quad((x0, y0, z-.07), (x1, y0, z-.07), (x1, y1, z-.07), (x0, y1, z-.07), 'metal', tint=(26, 30, 36), rough=20)
    elif kind == 'curtain': q = x0+w*r.uniform(.25, .75); c = [(230, 220, 200), (180, 60, 50), (90, 120, 110), (220, 190, 120)][r.integers(0, 4)]; b.quad((x0, y0, z-.07), (q, y0, z-.07), (q, y1, z-.07), (x0, y1, z-.07), 'paper', tint=c, glow=g//3); b.quad((q, y0, z-.07), (x1, y0, z-.07), (x1, y1, z-.07), (q, y1, z-.07), 'metal', tint=(40, 36, 34), rough=24)
    else:
        n = 3; yy = np.linspace(y0, y1, n); op = r.random(); q = x1 if op < .7 else x0+w*r.uniform(.5, .8); P = np.array([[[x, y, z-.075] for x in (x0, q)] for y in yy]); b.grid(P, np.stack([P[..., 0], P[..., 1]], -1), layer=L['paper'], rough=230, tint=warm, glow=np.broadcast_to((g*np.linspace(.6, 1., n))[:, None], (n, 2)))
        if q < x1: b.quad((q, y0, z-.09), (x1, y0, z-.09), (x1, y1, z-.09), (q, y1, z-.09), 'timber', tint=(120, 80, 54), glow=int(g*.45))
    if kind == 'koshi':
        m = max(4, int(w/r.choice([.10, .13, .17])))
        for i in range(1, m): x = x0+w*i/m; b.bx(x-.016, x+.016, y0+fr, y1-fr, z-.045, z+.012, tint=tm, faces=19)
        b.bx(x0, x1, y0+h*.5-.014, y0+h*.5+.014, z-.05, z-.02, tint=tm, faces=16)
    elif kind == 'shoji':
        m = max(2, int(round(w/.82)))
        for i in range(m+1): x = x0+w*i/m; b.bx(x-.028, x+.028, y0, y1, z-.07, z-.01, tint=tm, faces=19)
        for i in range(m*2): x = x0+w*(i+.5)/(m*2); b.bx(x-.008, x+.008, y0, y1, z-.07, z-.035, tint=tm, faces=16)
        for q in np.linspace(0, 1, r.integers(4, 7))[1:-1]: b.bx(x0, x1, y0+h*q-.008, y0+h*q+.008, z-.07, z-.035, tint=tm, faces=16)
        b.bx(x0, x1, y0, y0+h*.24, z-.07, z-.02, tint=tm, faces=16) if r.random() < .6 else None
    elif kind in ('glass', 'dark', 'curtain'):
        b.bx(x0+w*.5-.03, x0+w*.5+.03, y0, y1, z-.07, z-.01, tint=tm, faces=19)
        for q in ((.5,) if kind == 'dark' else (.33, .66)): b.bx(x0, x1, y0+h*q-.012, y0+h*q+.012, z-.07, z-.03, tint=tm, faces=16)
    elif kind == 'round': pass
def railing(b, x0, x1, y, z, h=.82, tint=(150, 128, 116), layer='timber', style=0, step=1.82):
    b.bx(x0, x1, y+h-.05, y+h+.02, z-.045, z+.045, layer, tint=tint); b.bx(x0, x1, y+.10, y+.15, z-.025, z+.025, layer, tint=tint, faces=60); n = max(1, int(round((x1-x0)/step)))
    for i in range(n+1): x = x0+(x1-x0)*i/n; b.bx(x-.045, x+.045, y, y+h+.09, z-.045, z+.045, layer, tint=tint, faces=55)
    if style == 0:
        m = int((x1-x0)/.17); [b.bx(x0+(x1-x0)*i/m-.013, x0+(x1-x0)*i/m+.013, y+.14, y+h-.05, z-.013, z+.013, layer, tint=tint, faces=19) for i in range(1, m)]
    elif style == 1: [b.bx(x0, x1, y+h*q, y+h*q+.035, z-.015, z+.015, layer, tint=tint, faces=60) for q in (.36, .58, .78)]
    elif style == 2: # diagonal lattice
        c = (x1-x0)/max(1, round((x1-x0)/.9)); k = int(round((x1-x0)/c)); [b.box((x0+c*(i+.5), y+h*.52, z), np.stack([nrm(np.array([c, sg*h*.72, 0])), nrm(np.array([-sg*h*.72, c, 0])), [0, 0, sg]]), (np.hypot(c, h*.72)/2, .014, .012), layer=L[layer], tint=tint, faces=1 | 2 | 4 | 8 | 16 | 32) for i in range(k) for sg in (-1, 1)]
    else: b.bx(x0, x1, y+.14, y+h-.05, z-.012, z+.012, layer, tint=tint, faces=48)
def inn(i, name):
    """building number i: all choices come from its own generator, neighbours are pushed apart by the low-discrepancy sequence"""
    r = np.random.default_rng(1000+i*17); g = lambda k: (i*k+.137*k) % 1.; b = M(); BW = r.uniform(1.62, 2.05); floors = [3, 2, 4, 3, 2, 3, 1, 3, 2, 4, 2, 3][i % 12]; bays = int([6, 4, 7, 5, 5, 8, 4, 6, 3, 5, 6, 4, 7][i % 13]); depth = r.uniform(8.2, 10.6); W_ = bays*BW; X0 = -W_/2
    roof = ['irimoya', 'kiri', 'yose', 'gable', 'irimoya', 'kiri', 'gable'][i % 7]; roof = 'kiri' if roof == 'gable' and W_ > 11.5 else roof; rc = ROOF[['slate', 'sekishu', 'black', 'copper', 'slate', 'brown', 'silver', 'sekishu', 'black', 'slate', 'copper'][i % 11]]; tn = list(TIMB)[(i*5+i//6) % 6]; tm = TIMB[tn]; wl = [list(WALL)[(i*3+f*(i % 3 == 0)*4+i//10) % 10] for f in range(floors)]; t2 = TIMB[['dark', 'brown', 'fresh', 'black'][(i*3+1) % 4]]; ws = [['koshi', 'shoji', 'glass'][(i*2+f*(1+i % 2)) % 3] for f in range(floors)]; rs = (i*3+i//4) % 4; bal = [f for f in range(1, floors) if (i >> (f-1)) & 1 or (floors == 4 and f == 2)]; setb = 1.4 if floors >= 3 and i % 5 == 2 else 0; fh = [r.uniform(2.9, 3.3)]+[r.uniform(2.55, 2.95) for _ in range(floors-1)]; plinth = r.uniform(.16, .46); y = plinth; glow = 215; ctr = int(r.integers(1, max(2, bays-1))); pd = i % 4
    b.bx(X0-.15, -X0+.15, -.8, plinth, -depth-.1, .22, ['concrete', 'field', 'paving'][i % 3], tint=(200, 198, 190), moss=90); zf = 0.; tops = []
    for f in range(floors):
        h = fh[f]; z = zf-(setb if f == floors-1 else 0); wy, wt = WALL[wl[f]]; low = [('timber', tm), ('namako', (255, 255, 255)), (wy, wt), ('field', (235, 232, 224))][(i+(f > 0)*2) % 4] if f == 0 else ('timber', tm) if (i+f) % 2 else (wy, wt)
        for k in range(bays+1): x = X0+k*BW; b.bx(x-.075, x+.075, y, y+h, z-.12, z+.02, tint=tm, faces=19)
        b.bx(X0-.08, -X0+.08, y+h-.26, y+h, z-.12, z+.05, tint=tm, faces=31); b.bx(X0-.05, -X0+.05, y+h-.62, y+h-.52, z-.12, z+.03, tint=tm, faces=28)
        for sx in (-1, 1):
            x = sx*W_/2; F_ = 1 if sx > 0 else 2; b.bx(x-.06, x+.06, y+.95, y+h, -depth, z, wy, faces=F_, tint=wt, moss=20); b.bx(x-.08, x+.08, y, y+.98, -depth, z, low[0], faces=F_ | 4, tint=low[1], moss=30)
            for q in range(int(depth/2.4)+1): zz = z-q*(depth+z)/int(depth/2.4); b.bx(x-.095, x+.095, y, y+h, zz-.07, zz+.07, tint=tm, faces=F_ | 48)
            b.bx(x-.095, x+.095, y+h-.22, y+h, -depth, z, tint=tm, faces=F_ | 8)
            for zz in r.uniform(-depth+1.2, z-1.2, r.integers(1, 3)): hh = r.uniform(.7, 1.1); wd = r.uniform(.4, .7); lit = r.random() < .6; b.bx(x-.10, x+.10, y+1.0, y+1.0+hh, zz-wd, zz+wd, 'paper' if lit else 'metal', faces=F_, glow=int(glow*r.uniform(.4, .8)) if lit else 0, tint=(255, 226, 190) if lit else (30, 34, 40), rough=230 if lit else 24); [b.bx(x-.13, x+.13, y+1.0, y+1.0+hh, zz+q*wd-.02, zz+q*wd+.02, faces=F_ | 48, tint=tm) for q in (-1, 0, 1)]; b.bx(x-.13, x+.13, y+1.0+hh, y+1.06+hh, zz-wd, zz+wd, faces=F_ | 4, tint=tm)
        b.bx(X0, -X0, y, y+h, -depth-.05, -depth+.05, 'timber', faces=32, tint=tm)
        door = (ctr, ctr+1) if bays > 5 and f == 0 else (ctr,)
        for k in range(bays):
            x0, x1 = X0+k*BW+.075, X0+(k+1)*BW-.075; u = r.random()
            if f == 0 and k in door: b.quad((x0, y, z-.9), (x1, y, z-.9), (x1, y+2.35, z-.9), (x0, y+2.35, z-.9), 'paper', tint=(255, 206, 150), glow=int(glow*r.uniform(.7, 1.))); b.bx(x0, x1, y+2.35, y+h-.26, z-.10, z, wy, faces=24, tint=wt); b.bx(x0-.02, x1+.02, y-.02, y+.03, z-.9, z+.1, tint=t2, faces=4); [b.bx(x-.04, x+.04, y, y+2.35, z-.9, z-.06, tint=tm, faces=F) for x, F in ((x0, 1), (x1, 2))]; [b.bx(x0+(x1-x0)*q-.03, x0+(x1-x0)*q+.03, y, y+2.35, z-.9, z-.84, tint=tm, faces=19) for q in (.02, .5, .98)]; continue
            solid = u < (.22 if f == 0 else .10); lo = r.choice([.5, .85, 1.05]) if f == 0 else (.06 if f in bal else [.45, .72, .85][(i+f) % 3]); hi = min(h-.68, lo+[1.95, 1.5, 1.2, 1.7][(i+f) % 4]) if not (f == 0 and i % 3 == 1) else 2.3
            b.bx(x0, x1, hi+y, y+h-.26, z-.09, z-.02, wy, faces=24, tint=wt)
            if lo > .1: b.bx(x0, x1, y, y+lo, z-.09, z-.02, low[0], faces=20, tint=low[1], moss=25*(f == 0))
            if solid: b.bx(x0, x1, y+lo, y+hi, z-.09, z-.02, wy, faces=16, tint=wt)
            else: kd = 'dark' if u < .30 else 'curtain' if u < .42 else ws[f]; window(b, x0, x1, y+lo, y+hi, z, kd, r, glow*(.5 if u < .55 else 1.), tm if i % 3 else t2)
        if f:
            if f in bal:
                bz = r.uniform(.78, 1.15); half = r.random() < .3 and bays > 4; a0, a1 = (X0-.06, X0+BW*(bays//2+1)) if half else (X0-.06, -X0+.06); b.bx(a0-.04, a1+.04, y-.16, y, z-.1, z+bz+.07, tint=tm); railing(b, a0, a1, y, z+bz, r.uniform(.72, .92), t2 if i % 2 else tm, style=(rs+f) % 4)
                for k in range(0, bays+1, 1+i % 2):
                    x = X0+k*BW
                    if x < a1+.1: b.bx(x-.05, x+.05, y-.34, y-.16, z-.1, z+bz, tint=tm, faces=27); b.bx(x-.045, x+.045, y, y+h-.1, z+bz-.05, z+bz+.04, tint=tm, faces=51) if i % 3 else None
                r.random()
        if f < floors-1:
            nb = f+1 in bal; dz = r.uniform(1.15, 1.5)+(.5 if nb else 0); yy = y+h+.02; yo = -.38 if nb else 0; nx = -setb if f == floors-2 else 0; b.roofplane((X0-.45, yy-.40+yo, z+dz), (-X0+.45, yy-.40+yo, z+dz), (-X0+.45, yy+.16+yo, z+nx-.02), (X0-.45, yy+.16+yo, z+nx-.02), .07, .03, 4, tint=rc, tw=tm)
            for k in range(bays*2+1): x = X0+k*BW/2; b.box((x, yy-.19+yo, z+dz*.5), np.stack([[1, 0, 0], nrm(np.array([0, dz, .56])), nrm(np.array([0, -.56, dz]))]), (.035, .045, dz*.53), layer=L['timber'], tint=tm, rough=200, faces=27)
        tops.append(y); y += h
    dp = depth-setb; ztop = -setb-dp/2; e = r.uniform(.8, 1.2); hw = W_/2+e; pitch = r.uniform(.44, .68); ye = y; so = r.uniform(.06, .22)
    for k in range(bays*2+1):
        x = X0-.5+k*(W_+1)/(bays*2)
        for sg in (1, -1): b.box((x, ye+.12, ztop+sg*(dp/2+.35)), np.stack([[1, 0, 0], nrm(np.array([0, 1., pitch*sg])), nrm(np.array([0, -pitch, 1.*sg]))]), (.04, .05, .7), layer=L['timber'], tint=tm, rough=200, faces=27) if roof != 'gable' else None
    kw = dict(tint=rc, tw=tm); rt = tuple(min(255, int(c*.42+40)) for c in rc)
    def gable_wall(x, sx, zc, half, y0, y1, ly, tt): t = [(x, y0, zc+half), (x, y0, zc-half), (x, y1, zc)]; t = t if sx > 0 else [t[1], t[0], t[2]]; b.add(t, [[sx, 0, 0]]*3, [(q[2], q[1]) for q in t], [(0, 1, 2)], layer=L[ly], tint=tt)
    if roof == 'gable': # ridge runs front to back, gable faces the street
        hd = dp/2+e; yr = ye+hw*pitch; z0, z1 = ztop+hd, ztop-hd; b.roofplane((hw, ye, z0), (hw, ye, z1), (0, yr, z1), (0, yr, z0), .13, so, **kw); b.roofplane((-hw, ye, z1), (-hw, ye, z0), (0, yr, z0), (0, yr, z1), .13, so, **kw); b.ridge((0, yr-.02, z0-.05), (0, yr-.02, z1+.05), tint=rt)
        zz = ztop+dp/2; wy, wt = WALL[wl[-1]]; b.add([(X0, ye, zz), (-X0, ye, zz), (0, yr-e*pitch-.02, zz)], [[0, 0, 1]]*3, [(X0, ye), (-X0, ye), (0, yr)], [(0, 1, 2)], layer=L[wy], tint=wt); q = (yr-ye); [b.bx(-W_*k, W_*k, ye+q*yk, ye+q*yk+.16, zz, zz+.06, tint=tm) for k, yk in ((.36, .16), (.20, .44))]; b.bx(-.08, .08, ye, yr-.5, zz, zz+.07, tint=tm); [b.bx(sx*W_*.22-.07, sx*W_*.22+.07, ye, ye+q*.44, zz, zz+.055, tint=tm) for sx in (-1, 1)]; w2 = min(1., W_*.14); window(b, -w2, w2, ye+q*.18+.02, ye+q*.18+.8, zz+.05, 'koshi', r, glow, tm)
    else:
        hd = dp/2+e; rise = hd*pitch; yr = ye+rise
        if roof == 'kiri':
            b.roofplane((-hw, ye, ztop+hd), (hw, ye, ztop+hd), (hw, yr, ztop), (-hw, yr, ztop), .13, so, **kw); b.roofplane((hw, ye, ztop-hd), (-hw, ye, ztop-hd), (-hw, yr, ztop), (hw, yr, ztop), .13, so, **kw); b.ridge((-hw+.05, yr-.02, ztop), (hw-.05, yr-.02, ztop), tint=rt)
            for sx in (-1, 1): x = sx*W_/2; wy, wt = WALL[wl[-1]]; gable_wall(x, sx, ztop, dp/2, ye, yr-e*pitch-.05, wy, wt); b.bx(x-.05, x+.10*sx, ye+rise*.40, ye+rise*.40+.16, ztop-dp*.27, ztop+dp*.27, tint=tm); b.bx(x-.02, x+.10*sx, ye, yr-e*pitch-.2, ztop-.09, ztop+.09, tint=tm)
        elif roof == 'irimoya':
            q = min(hd*.55, W_*.26); rx = max(hw-q, 1.2); yg = ye+rise*q/hd; zi = hd-q; ov = .55; b.roofplane((-hw, ye, ztop+hd), (hw, ye, ztop+hd), (rx, yg, ztop+zi), (-rx, yg, ztop+zi), .13, .07, 4, **kw); b.roofplane((hw, ye, ztop-hd), (-hw, ye, ztop-hd), (-rx, yg, ztop-zi), (rx, yg, ztop-zi), .13, .07, 4, **kw); b.roofplane((-rx-ov, yg, ztop+zi), (rx+ov, yg, ztop+zi), (rx+ov, yr, ztop), (-rx-ov, yr, ztop), .13, .05, 4, eave=False, **kw); b.roofplane((rx+ov, yg, ztop-zi), (-rx-ov, yg, ztop-zi), (-rx-ov, yr, ztop), (rx+ov, yr, ztop), .13, .05, 4, eave=False, **kw)
            for sx in (-1, 1): b.roofplane((sx*hw, ye, ztop+hd*sx), (sx*hw, ye, ztop-hd*sx), (sx*rx, yg, ztop-zi*sx), (sx*rx, yg, ztop+zi*sx), .13, .07, 4, **kw); x = sx*(rx+.02); gable_wall(x, sx, ztop, zi, yg, yr-.1, 'timber', t2); b.bx(x, x+.08*sx, yg+(yr-yg)*.4, yg+(yr-yg)*.4+.13, ztop-zi*.55, ztop+zi*.55, tint=tm); [b.ridge((sx*(hw-.05), ye+.05, ztop+sz*(hd-.05)), (sx*(rx+.05), yg+.02, ztop+sz*(zi+.02)), .10, rt) for sz in (-1, 1)]
            b.ridge((-rx-ov+.05, yr-.02, ztop), (rx+ov-.05, yr-.02, ztop), tint=rt)
        else:
            rx = max(hw-hd, 1.); b.roofplane((-hw, ye, ztop+hd), (hw, ye, ztop+hd), (rx, yr, ztop), (-rx, yr, ztop), .13, so, **kw); b.roofplane((hw, ye, ztop-hd), (-hw, ye, ztop-hd), (-rx, yr, ztop), (rx, yr, ztop), .13, so, **kw)
            for sx in (-1, 1): b.roofplane((sx*hw, ye, ztop+hd*sx), (sx*hw, ye, ztop-hd*sx), (sx*rx, yr, ztop-.01*sx), (sx*rx, yr, ztop+.01*sx), .13, so, **kw); [b.ridge((sx*(hw-.05), ye+.05, ztop+sz*(hd-.05)), (sx*rx, yr-.02, ztop), .10, rt) for sz in (-1, 1)]
            b.ridge((-rx, yr-.02, ztop), (rx, yr-.02, ztop), tint=rt)
    # ---- one-off features
    if i % 9 == 2: # belvedere on the ridge
        tw = r.uniform(1.6, 2.4); hh = r.uniform(1.9, 2.5); wy, wt = WALL[wl[0]]; b.bx(-tw, tw, yr-1.4, yr+hh, ztop-tw, ztop+tw, wy, tint=wt, faces=51); [b.bx(sx-.08, sx+.08, yr-1.4, yr+hh, ztop+zz-.09, ztop+zz+.09, tint=tm) for sx in (-tw, 0, tw) for zz in (-tw, tw)]; [window(b, -tw+.08+k*tw, -tw+.08+k*tw+tw-.16, yr+.5, yr+hh-.45, ztop+tw+.05, ws[-1], r, glow, tm) for k in (0, 1)]; railing(b, -tw-.5, tw+.5, yr+.30, ztop+tw+.62, .7, t2, style=rs); b.bx(-tw-.55, tw+.55, yr+.16, yr+.30, ztop-tw-.6, ztop+tw+.68, tint=tm); q = tw+.9; yy = yr+hh-.05; ap = yy+q*.62
        for (x0, z0), (x1, z1) in (((-q, q), (q, q)), ((q, q), (q, -q)), ((q, -q), (-q, -q)), ((-q, -q), (-q, q))): b.roofplane((x0, yy, ztop+z0), (x1, yy, ztop+z1), (x1*.03, ap, ztop+z1*.03), (x0*.03, ap, ztop+z0*.03), .11, .12, 5, **kw); b.ridge((x0*.98, yy+.05, ztop+z0*.98), (0, ap, ztop), .08, rt)
        b.cyl((0, ap-.1, ztop), (0, ap+.8, ztop), .13, .02, 8, layer=L['metal'], tint=(120, 140, 120))
    if i % 5 == 1 or i % 7 == 3: x = X0+W_*r.uniform(.12, .85); zz = ztop-r.uniform(.6, 1.8); hh = r.uniform(.9, 1.8); ra = r.uniform(.12, .22); b.cyl((x, yr-2.4, zz), (x, yr+hh, zz), ra, None, 9, layer=L['metal'], tint=(130, 118, 108), moss=40); b.cyl((x, yr+hh, zz), (x, yr+hh+.28, zz), ra*1.8, .04, 9, layer=L['metal'], tint=(110, 100, 94)); INFO.setdefault(name, {})['steam'] = (x, yr+hh+.2, zz)
    if i % 4 == 0 and floors > 1 and roof != 'gable': # dormer gable over the entrance side
        q = X0+(ctr+.5)*BW; w2 = r.uniform(1.1, 1.7); yb = ye+.25; z2 = ztop+dp/2+.12; zr = ztop+dp*.1; ap = yb+w2*.75; b.add([(q-w2, yb, z2), (q+w2, yb, z2), (q, ap, z2)], [[0, 0, 1]]*3, [(-w2, 0), (w2, 0), (0, w2)], [(0, 1, 2)], layer=L['plaster'], tint=(250, 244, 232)); o = w2+.35; [b.roofplane(*((q+o, yb-.2, z2+.4), (q+o, yb-.2, zr), (q, ap+.02, zr), (q, ap+.02, z2+.4)), .08, .03, 4, eave=False, **kw), b.roofplane(*((q-o, yb-.2, zr), (q-o, yb-.2, z2+.4), (q, ap+.02, z2+.4), (q, ap+.02, zr)), .08, .03, 4, eave=False, **kw)]; b.ridge((q, ap, z2+.4), (q, ap, zr), .09, rt); b.bx(q-.06, q+.06, yb, ap-.2, z2, z2+.05, tint=tm); b.bx(q-w2*.5, q+w2*.5, yb+w2*.28, yb+w2*.28+.12, z2, z2+.05, tint=tm)
    # ---- entrance
    dc = X0+BW*(ctr+len(door)*.5 if False else ctr+.5+(.5 if bays > 5 else 0)); pw = BW*(1. if bays > 5 else .5)+.12; y0 = plinth; zz = [1.75, 1.3, 0., 1.5][pd]; sg_ = f's{i % 48}'; nc = CELLS[f'n{i % 48}']
    if pd != 2:
        for sx in (-1, 1): b.bx(dc+sx*pw-.09, dc+sx*pw+.09, 0, 2.75, zz-.09, zz+.09, tint=t2); b.bx(dc+sx*pw-.16, dc+sx*pw+.16, -.05, .16, zz-.16, zz+.16, 'concrete')
        b.bx(dc-pw-.3, dc+pw+.3, 2.55, 2.78, zz-.10, zz+.10, tint=t2); b.bx(dc-pw-.2, dc+pw+.2, -.1, .14, .2, zz+.35, 'paving', tint=(220, 218, 210)); ox = pw+.7
        if pd == 3: b.roofplane((dc-ox, 2.76, zz+.6), (dc+ox, 2.76, zz+.6), (dc+ox, 3.35, -.02), (dc-ox, 3.35, -.02), .09, .04, 4, **kw); sy = 2.92; sz = zz+.68
        else: # gable or swept (karahafu) porch
            gg = r.uniform(.8, 1.15); u = np.linspace(-1, 1, 17); pf = (gg*(.5+.5*np.cos(np.pi*u))**.9 if pd == 0 else gg*(1-np.abs(u))); G = np.array([[(dc+q*ox, 2.80+f_, zq) for zq in (zz+.55, -.05)] for q, f_ in zip(u, pf)]); ln = np.r_[0, np.cumsum(np.hypot(np.diff(u*ox), np.diff(pf)))]; UV = np.stack(np.broadcast_arrays(np.array([0, zz+.6])[None], ln[:, None]), -1); b.grid(G, UV, layer=L['tile'], tint=np.minimum(np.array(rc)*.6, 255), rough=90, moss=60); b.grid(G-[0, .11, 0], UV, flip=True, layer=L['timber'], tint=tm); E = np.stack([G[:, 0], G[:, 0]-[0, .2, 0]], 1); b.grid(E, np.stack(np.broadcast_arrays(ln[:, None], np.array([0, .2])[None]), -1), flip=True, layer=L['timber'], tint=t2); b.ridge((dc, 2.80+gg, zz+.60), (dc, 2.80+gg, .0), .10, rt); n = len(u); PP = np.vstack([np.stack([dc+u*ox*.93, 2.76+pf*.92, 0*u+zz+.05], 1), [[dc, 2.74, zz+.05]]]); b.add(PP, [[0, 0, 1]]*(n+1), PP[:, :2], [(k, n, k+1) for k in range(n-1)], layer=L['timber'], tint=t2); sy = 2.86; sz = zz+.10
    else: sy = 2.55; sz = .10
    sw = min(1.5, pw*1.1); sw = max(sw, .85); (b.bx(dc-sw-.04, dc+sw+.04, sy-.02, sy+sw*.36+.02, sz-.06, sz, tint=TIMB['fresh']) if i < 48 else None); (b.sign(sg_, dc-sw, dc+sw, sy, sy+sw*.36, sz+.006, glow=40) if i < 48 else None)
    z2 = zz-.02 if pd != 2 else .06; drop = r.uniform(.55, 1.2); np_ = int(r.integers(3, 6))
    for k in range(np_ if i < 48 else 0):
        w0 = (2*pw-.24)/np_; x0 = dc-pw+.12+k*w0; u = np.linspace(0, 1, 5); G = np.array([[(x0+(w0-.03)*q, 2.50-drop*v, z2+.05*np.sin(q*6.3+k*1.7+i)*v+.06*v*v) for v in np.linspace(0, 1, 4)] for q in u]); f_ = (k+u)/np_; UV = np.stack(np.broadcast_arrays((nc[0]+(nc[2]-nc[0])*f_)[:, None], (nc[1]+(nc[3]-nc[1])*np.linspace(0, 1, 4))[None]), -1); b.grid(G, UV, flip=True, layer=L['sign'], rough=230, glow=30); b.grid(G-[0, 0, .012], UV, layer=L['sign'], rough=230, glow=30)
    b.cyl((dc-pw, 2.52, z2), (dc+pw, 2.52, z2), .018, None, 5, layer=L['timber'], tint=TIMB['fresh'])
    # lanterns: every house has its own kind and number
    lr, lh = r.uniform(.11, .24), r.uniform(.26, .62); lt = [(255, 226, 190), (255, 120, 80), (255, 240, 220), (255, 206, 140)][(i+i//4) % 4]; ls = r.uniform(.35, .8); lz = zz+.32 if pd != 2 else .5; INFO.setdefault(name, {})['lamps'] = []
    for x in ([dc-pw+.05, dc+pw-.05] if i % 3 else [dc+pw+.4]): b.lantern(x, 2.45, lz, lr, lh, 235, lt, ls); INFO[name]['lamps'].append((x, 2.2, lz))
    if i % 2 == 0:
        for k in range(bays+1):
            x = X0+k*BW+r.normal(0, .04)
            if abs(x-dc) > pw+.7 and r.random() < .85: b.lantern(x, fh[0]+plinth-.62, 1.05, lr*.62, lh*.62, int(r.uniform(150, 235)) if r.random() < .85 else 0, lt, ls)
    if floors > 1 and i < 48: # hanging board
        x = X0+.4 if i % 2 else -X0-.4; v = CELLS[f'v{i % 48}']; h = r.uniform(1.6, 2.5); yy = tops[1]+r.uniform(-.1, .5); zq = 1.62 if 1 in bal else 1.0; hw_ = h*.123; b.bx(x-hw_-.03, x+hw_+.03, yy-.03, yy+h+.03, zq-.04, zq+.04, tint=t2)
        for sg, zo in ((1, .046), (-1, -.046)): b.quad((x-sg*hw_, yy, zq+zo), (x+sg*hw_, yy, zq+zo), (x+sg*hw_, yy+h, zq+zo), (x-sg*hw_, yy+h, zq+zo), 'sign', [(v[0], v[3]), (v[2], v[3]), (v[2], v[1]), (v[0], v[1])], rough=160, glow=40)
        b.bx(x-.02, x+.02, yy+h-.1, yy+h-.04, 0, zq, 'metal', tint=(60, 56, 54))
    # street clutter
    for _ in range(int(r.integers(2, 6))):
        x = r.uniform(X0+.3, -X0-.3); t = r.integers(0, 6); q = r.uniform(.7, 1.05)
        if abs(x-dc) < pw+.3: continue
        if t == 0: b.cyl((x, 0, .55), (x, .42*q, .55), .17*q, .22*q, 10, layer=L['tile'], tint=(230, 150, 120), rough=80); r2 = r.uniform(.2, .34); [b.bx(x+dx-.10, x+dx+.10, .42*q+dy, .42*q+dy+.2, .55+dz-.1, .55+dz+.1, 'moss', tint=(150+int(80*q), 200, 120)) for dx, dy, dz in r.uniform(-.14, .14, (6, 3))+[0, .14, 0]]
        elif t == 1: b.cyl((x, 0, .6), (x, .72*q, .6), .28*q, .26*q, 12, layer=L['timber'], tint=TIMB['fresh']); [b.cyl((x, yy, .6), (x, yy+.05, .6), .295*q, None, 12, False, layer=L['metal'], tint=(80, 76, 70)) for yy in (.12, .5*q)]
        elif t == 2: b.bx(x-.55, x+.55, .36, .42, .35, .75, tint=t2); [b.bx(x+dx-.04, x+dx+.04, 0, .36, .38, .72, tint=t2) for dx in (-.42, .42)]
        elif t == 3: b.bx(x-.28, x+.28, 0, .95*q, .42, .50, tint=t2); b.bx(x-.24, x+.24, .2, .9*q, .50, .505, 'paper', tint=(60, 74, 66))
        elif t == 4: [b.bx(x-.24, x+.24, k*.3, k*.3+.27, .35, .8, tint=[(255, 220, 180), (230, 90, 60), (200, 180, 90)][(k+i) % 3]) for k in range(int(r.integers(1, 4)))]
        else: [b.cyl((x+dx, 0, .5), (x+dx*1.3, 1.1*q, .38), .025, None, 5, layer=L['metal'], tint=c) for dx, c in ((-.1, (180, 40, 40)), (0, (40, 60, 120)), (.1, (230, 220, 190)))]
    if floors > 1: [KIT.__setitem__(f'side{i}{"pm"[sx < 0]}', flank(i, sx, sx*W_/2, depth, tops, fh, tm, t2, rc, glow)) for sx in (1, -1)]
    INFO[name].update(w=W_, d=depth, h=yr, front=[('s', i), ('v', i), ('n', i)] if i < 48 else [], sig=dict(roof=roof, rc=str(rc), wall=wl[min(1, floors-1)], timber=tn, floors=floors, bays=bays)); return b
def flank(i, sx, x, depth, tops, fh, tm, t2, rc, glow):
    """what makes an exposed end wall worth looking at: pent roof, side gallery, big lattice windows, outside stair, lanterns, downpipe, firewood"""
    r = np.random.default_rng(7000+i*2+(sx > 0)); b = M(); X = lambda a, c: (min(x+sx*a, x+sx*c), max(x+sx*a, x+sx*c)); z0, z1 = -depth+.5, -.45; F_ = 1 if sx > 0 else 2
    y1 = tops[1]; za, zb = z1-.1, z0+r.uniform(.2, 2.); P = [(x+sx*1.0, y1-.52, za if sx > 0 else zb), (x+sx*1.0, y1-.52, zb if sx > 0 else za), (x+sx*.02, y1-.06, zb if sx > 0 else za), (x+sx*.02, y1-.06, za if sx > 0 else zb)]; b.roofplane(*P, .07, .03, 4, tint=rc, tw=tm)
    for z in np.arange(zb+.3, za, 1.25): b.bx(*X(0, .82), y1-.72, y1-.64, z-.04, z+.04, tint=tm); b.bx(*X(0, .07), y1-1.2, y1-.6, z-.05, z+.05, tint=tm)
    for f in range(1, len(tops)):
        y, h = tops[f], fh[f]; gal = r.random() < .6; w = r.uniform(1.5, 2.3); c = r.uniform(z0+w+.3, z1-w-.2); lit = r.random() < .8; hi = min(h-.5, 2.05); lo = .08 if gal else .75
        b.bx(*X(.02, .125), y+lo, y+hi, c-w, c+w, 'paper', faces=F_, glow=int(glow*r.uniform(.55, .95)) if lit else 0, tint=(255, 224, 184) if lit else (150, 150, 150), rough=230)
        for q in np.linspace(-1, 1, 5): b.bx(*X(.06, .17), y+lo, y+hi, c+q*w-.035, c+q*w+.035, tint=tm)
        for q in np.linspace(-1, 1, int(w/.16) if r.random() < .5 else 9)[1:-1]: b.bx(*X(.10, .145), y+lo, y+hi, c+q*w-.011, c+q*w+.011, tint=t2)
        for yy in (lo, lo+(hi-lo)*.38, hi): b.bx(*X(.05, .18), y+yy-.03, y+yy+.03, c-w-.05, c+w+.05, tint=tm)
        if gal:
            g0, g1 = c-w-.35, c+w+.35; d = r.uniform(.85, 1.1); b.bx(*X(0, d), y-.10, y+.0, g0, g1, tint=t2); [b.bx(*X(0, d-.1), y-.30, y-.10, z-.05, z+.05, tint=tm) for z in (g0+.1, c, g1-.1)]; b.bx(*X(d-.07, d), y+.78, y+.85, g0, g1, tint=tm); b.bx(*X(d-.055, d-.015), y+.14, y+.19, g0, g1, tint=tm)
            for z in np.arange(g0+.06, g1, .19): b.bx(*X(d-.05, d-.022), y, y+.8, z-.014, z+.014, tint=t2)
            for z in (g0+.05, g1-.05): b.bx(*X(d-.09, d+.01), y-.1, y+h-.35, z-.05, z+.05, tint=tm); b.bx(*X(0, d), y+.78, y+.85, z-.03, z+.03, tint=tm)
            Q = [(x+sx*(d+.35), y+h-.62, g1+.2 if sx > 0 else g0-.2), (x+sx*(d+.35), y+h-.62, g0-.2 if sx > 0 else g1+.2), (x+sx*.02, y+h-.22, g0-.2 if sx > 0 else g1+.2), (x+sx*.02, y+h-.22, g1+.2 if sx > 0 else g0-.2)]; b.roofplane(*Q, .05, .02, 3, tint=rc, tw=tm)
            if r.random() < .6: b.bx(*X(d-.02, d+.03), y+.25, y+.80, c-w*.6, c+w*r.uniform(-.2, .5), 'paper', tint=[(200, 60, 50), (70, 90, 150), (230, 220, 200), (90, 130, 100)][int(r.integers(0, 4))], rough=235)      # futon airing over the rail
        else: b.bx(*X(0, .55), y+hi+.12, y+hi+.17, c-w-.15, c+w+.15, tint=t2)
        [b.lantern(x+sx*.72, y-.66, z, .15, .36, 225, (255, 220, 180) if r.random() < .7 else (255, 120, 84), .4) for z in np.arange(c-w, c+w+.1, r.uniform(1.0, 1.7))] if f == 1 else None
    zc = r.choice([z0+.15, z1+.1]); b.cyl((x+sx*.10, 0, zc), (x+sx*.10, tops[-1]+fh[-1], zc), .045, None, 7, layer=L['metal'], tint=(96, 120, 100), rough=150)
    if r.random() < .6: # firewood under the eave
        a = r.uniform(z0+1.2, z1-2.4)
        for k in range(46): row_, col = divmod(k, 12); b.cyl((x+sx*.08, .16+row_*.15, a+col*.155+row_ % 2*.07), (x+sx*r.uniform(.42, .52), .16+row_*.15, a+col*.155+row_ % 2*.07), r.uniform(.055, .078), None, 6, layer=L['cedar'], tint=(255, 225, 190))
    else: b.bx(*X(.04, .6), .05, r.uniform(.8, 1.1), z0+1., z0+2.4, tint=t2); b.bx(*X(.04, .66), 1.1, 1.16, z0+.95, z0+2.45, tint=tm)
    return b
def torii(w=3.0, h=3.4, r=.16, stone=False, plaque=None, base=True, tint=None):
    b = M(); ly = 'concrete' if stone else 'red'; t = (222, 218, 208) if stone else (tint or (255, 255, 255)); k = dict(layer=L[ly], tint=t, rough=150 if stone else 120, moss=110 if stone else 12); inc = .045*h
    for sx in (-1, 1):
        T_ = [-.6/h, 0, .1, .22, .4, .6, .74, .84, .955]; [b.cyl((sx*(w/2+inc*(1-max(ta, 0))), ta*h, 0), (sx*(w/2+inc*(1-max(tb, 0))), tb*h, 0), r*(1.06-.12*ta), r*(1.06-.12*tb), 14, cap=False, **k) for ta, tb in zip(T_[:-1], T_[1:])]; b.cyl((sx*w/2, h*.915, 0), (sx*w/2, h*.955, 0), r*1.32, None, 14, **k)
        if base: b.cyl((sx*(w/2+inc), -.6, 0), (sx*(w/2+inc*.95), h*.085, 0), r*1.32, r*1.26, 14, layer=L['timber'] if not stone else L['concrete'], tint=(44, 40, 40) if not stone else t, rough=140)
    y = h*.76; b.bx(-w/2-r*3.4, w/2+r*3.4, y, y+r*1.55, -r*.55, r*.55, ly, tint=t, rough=130); u = np.linspace(-1, 1, 15); half = w/2+r*4.6; lift = r*1.9*np.abs(u)**2.4
    for y0, y1, d, l2, tt, lay in ((h*.955, h*.955+r*1.25, r*.95, .93, t, ly), (h*.955+r*1.25, h*.955+r*2.6, r*1.25, 1.0, t, ly), (h*.955+r*2.6, h*.955+r*3.1, r*1.75, 1.04, (56, 50, 50) if not stone else t, 'timber' if not stone else ly)):
        ring = [(d, y0), (d, y1), (-d, y1), (-d, y0), (d, y0)]; G = np.array([[(q*half*l2, yy+lf, zz) for zz, yy in ring] for q, lf in zip(u, lift)]); UV = np.stack(np.broadcast_arrays((np.arange(5)*r*2)[None], (u*half)[:, None]), -1); b.strips(G, UV, layer=L[lay], tint=tt, rough=130, moss=60 if tt[0] < 100 else 8)
        for e in (0, -1): q = G[e][:4]; b.add(q, [[np.sign(u[e]), 0, 0]]*4, q[:, [2, 1]], [(0, 1, 2), (0, 2, 3)], layer=L[lay], tint=tt)
    if plaque: b.bx(-r*1.5, r*1.5, y+r*1.55, h*.955, -r*.3, r*.45, 'timber', tint=(60, 52, 50)); b.sign(plaque, -r*1.3, r*1.3, y+r*1.75, h*.955-r*.2, r*.46)
    return b
def rope(b, w, y, r=.09):
    u = np.linspace(-1, 1, 21); rr = r*(1-.55*u**2); p = np.stack([u*w/2, y-.35*(1-u**2), 0*u+.02], 1); [b.cyl(p[i], p[i+1], rr[i], rr[i+1], 8, False, layer=L['thatch'], tint=(255, 226, 160), rough=230) for i in range(20)]
    for q in (-.6, -.2, .2, .6):
        yy = y-.35*(1-q*q)-r; x = q*w/2
        for k in range(4): s = .05*(1 if k % 2 else -1); [b.quad((x+s-f*.08, yy-.16*(k+1), .05+.02*k), (x+s+f*.08, yy-.16*(k+1), .05+.02*k), (x+s+f*.08, yy-.16*k, .05+.02*k), (x+s-f*.08, yy-.16*k, .05+.02*k), 'paper') for f in (1, -1)]
def prism(b, y0, y1, r0, r1, n=6, rot=0., **k):
    th = np.arange(n+1)/n*2*np.pi+rot; G = np.stack([np.stack([np.cos(th)*r0, 0*th+y0, np.sin(th)*r0], 1), np.stack([np.cos(th)*r1, 0*th+y1, np.sin(th)*r1], 1)], 1); [b.grid(G[i:i+2], np.array([[[0, y0], [0, y1]], [[r0, y0], [r0, y1]]]), **k) for i in range(n)]
    for yy, rr, up in ((y1, r1, 1), (y0, r0, -1)): P = np.vstack([[0, yy, 0], np.stack([np.cos(th)*rr, 0*th+yy, np.sin(th)*rr], 1)]); b.add(P, [[0, up, 0]]*len(P), P[:, [0, 2]], [(0, i+1, i+2) for i in range(n)], **k)
def toro(sd=0, rough=False):
    r = np.random.default_rng(sd); s = r.uniform(.85, 1.15); b = M(); n = [6, 4, 8][sd % 3]; k = dict(layer=L['concrete'], tint=tuple(int(v) for v in np.array((196, 192, 182))*r.uniform(.8, 1.05)), rough=220, moss=int(r.uniform(120, 230))); h = r.uniform(.7, 1.15); prism(b, -.4, .14, .40*s, .38*s, n, **k); prism(b, .14, .26, .30*s, .22*s, n, **k); b.cyl((0, .26, 0), (0, h, 0), .13*s, .12*s, 10, **k) if sd % 2 else prism(b, .26, h, .15*s, .12*s, n, **k); prism(b, h, h+.14, .15*s, .32*s, n, **k); prism(b, h+.14, h+.20, .33*s, .33*s, n, **k); [b.box(np.array([np.cos(a), 0, np.sin(a)])*.20*s+[0, h+.36, 0], I3, (.030, .17, .030), **k) for a in np.arange(n)*2*np.pi/n]; prism(b, h+.22, h+.50, .15*s, .15*s, n, layer=L['paper'], tint=(255, 220, 170), glow=235); prism(b, h+.52, h+.60, .46*s, .44*s, n, **k); prism(b, h+.60, h+.84, .44*s, .10*s, n, **k); b.cyl((0, h+.84, 0), (0, h+.94, 0), .07, .10, 8, **k); b.cyl((0, h+.94, 0), (0, h+1.12, 0), .10, .015, 8, **k); return b
def streetlamp(v=0):
    b = M(); k = dict(layer=L['metal'], tint=[(52, 50, 48), (44, 58, 52), (74, 52, 42)][v % 3], rough=130); H = [2.75, 2.6, 2.95][v % 3]; prism(b, -.2, .42, .15, .11, [8, 6, 4][v % 3], **k); b.cyl((0, .4, 0), (0, H, 0), .050, .038, 8, **k); [b.cyl((0, y, 0), (0, y+.07, 0), .075, None, 8, **k) for y in (.95, H-.3)]; n = [6, 4, 8][v % 3]; b.bx(-.34, .34, H-.23, H-.195, -.018, .018, 'metal', tint=k['tint']) if v % 2 == 0 else None
    prism(b, H, H+.07, .10, .16, n, **k); prism(b, H+.08, H+.43, .125, .17, n, layer=L['paper'], tint=(255, 226, 180), glow=255); [b.box((np.cos(a)*.155, H+.25, np.sin(a)*.155), I3, (.010, .19, .010), **k) for a in np.arange(n)*2*np.pi/n]; prism(b, H+.43, H+.49, .24, .23, n, **k); prism(b, H+.49, H+.71, .22, .04, n, **k); b.cyl((0, H+.71, 0), (0, H+.85, 0), .03, .005, 6, **k); return b
def bridge(span=15.6, w=3.0, rise=1.55, red=True, n=28):
    b = M(); u = np.linspace(-1, 1, n+1); y = rise*(1-u**2)+.06; z = u*span/2; m = dict(layer=L['red'], rough=120) if red else dict(layer=L['timber'], rough=190, tint=(190, 150, 122), moss=70); cap = dict(layer=L['metal'], tint=(120, 96, 50), rough=80)
    for i in range(n):
        for k in range(2): p, q = (np.array([0, y[i]*(1-f)+y[i+1]*f, z[i]*(1-f)+z[i+1]*f]) for f in (k/2, (k+.94)/2)); d = nrm(q-p); up = np.cross(d, [1, 0, 0]); up = up if up[1] > 0 else -up; b.box((p+q)/2, np.stack([[1, 0, 0], up, d]), (w/2-.05, .045, np.linalg.norm(q-p)/2), layer=L['timber'], tint=(236, 200, 172), rough=190, moss=30)
    for sx in (-1, 1):
        x = sx*w/2; ring = [(-.10, .16), (-.10, -.44), (.10, -.44), (.10, .16), (-.10, .16)]; G = np.array([[(x+a, yy+c, zz) for a, c in ring] for yy, zz in zip(y, z)]); b.strips(G, np.stack(np.broadcast_arrays((np.arange(5)*.3)[None], z[:, None]), -1), **m)
        for h, r in ((.98, .062), (.62, .038), (.30, .038)): [b.cyl((x, y[i]+h, z[i]), (x, y[i+1]+h, z[i+1]), r, None, 7, False, **m) for i in range(n)]
        for i in range(0, n+1, 4): b.cyl((x, y[i]-.1, z[i]), (x, y[i]+1.18, z[i]), .085, .078, 10, **m); [b.cyl((x, y[i]+a, z[i]), (x, y[i]+c, z[i]), r0, r1, 10, **cap) for a, c, r0, r1 in ((1.18, 1.24, .10, .10), (1.24, 1.36, .085, .105), (1.36, 1.52, .105, .01))] if red else None
        for i in range(2, n, 4): b.cyl((x, y[i]-.1, z[i]), (x, y[i]+.62, z[i]), .04, None, 7, False, **m)
    [b.bx(-w/2, w/2, y[i]-.40, y[i]-.18, z[i]-.10, z[i]+.10, 'red' if red else 'timber') for i in (n//4, n//2, 3*n//4)]
    for i in (n//4, 3*n//4): [b.cyl((sx*(w/2-.25), y[i]-.3, z[i]), (sx*(w/2-.05), -5.4, z[i]), .15, .17, 10, **m) for sx in (-1, 1)]; b.bx(-w/2+.1, w/2-.1, -1.6, -1.35, z[i]-.08, z[i]+.08, 'red' if red else 'timber')
    return b
def stonebridge(span=15.4, w=4.2):
    b = M(); u = np.linspace(-1, 1, 25); top = .55*(1-u**2)+.10; bot = -4.4+4.0*np.sqrt(np.clip(1-(u*1.08)**2, 0, 1)); z = u*span/2; k = dict(layer=L['field'], tint=(236, 232, 222), rough=210, moss=130)
    for sx in (-1, 1): G = np.stack([np.stack([0*u+sx*w/2, bot, z], 1), np.stack([0*u+sx*w/2, top, z], 1)], 1); b.grid(G, G[..., [2, 1]], flip=sx < 0, **k); [b.bx(sx*w/2-.2, sx*w/2+.2, 0, .8, zz-.22, zz+.22, 'concrete', tint=(206, 202, 192), moss=120) for zz in (-span/2+.2, span/2-.2)]; ring = [(-.16, .0), (-.16, .62), (.16, .62), (.16, .0)]; H_ = np.array([[(sx*w/2+a, yy+c, zz) for a, c in ring] for yy, zz in zip(top, z)]); b.strips(H_, np.stack(np.broadcast_arrays((np.arange(4)*.6)[None], z[:, None]), -1), layer=L['concrete'], tint=(200, 196, 186), moss=110, rough=210)
    G = np.stack([np.stack([0*u-w/2, bot, z], 1), np.stack([0*u+w/2, bot, z], 1)], 1); b.grid(G, G[..., [0, 2]], flip=False, **k); G = np.stack([np.stack([0*u-w/2, top, z], 1), np.stack([0*u+w/2, top, z], 1)], 1); b.grid(G, G[..., [0, 2]], flip=True, layer=L['paving'], tint=(230, 226, 216)); return b
def vending(k):
    b = M(); c = [(214, 40, 34), (236, 236, 232), (30, 96, 168), (30, 120, 90), (240, 184, 34), (44, 46, 52), (222, 226, 230), (176, 64, 94)][k]; w = .52+.03*(k % 3); H = 1.82+.04*(k % 4); b.bx(-w, w, .06, H, -.38, .34, 'metal', tint=c, rough=60); b.bx(-w+.03, w-.03, -.1, .06, -.34, .30, 'metal', tint=(50, 50, 50)); u = CELLS['vend'+str(k)]; b.quad((-w+.03, .10, .346), (w-.03, .10, .346), (w-.03, H-.04, .346), (-w+.03, H-.04, .346), 'sign', [(u[0], u[3]), (u[2], u[3]), (u[2], u[1]), (u[0], u[1])], rough=60, glow=165); b.bx(-w+.10, w-.10, .20, .42, .33, .37, 'metal', tint=(20, 20, 22), rough=40); b.bx(-w-.01, w+.01, H, H+.04, -.38, .40, 'metal', tint=c); return b
def mirror(two=False):
    b = M(); o = dict(layer=L['metal'], tint=(255, 120, 24), rough=90); b.cyl((0, -.4, 0), (0, 3.1, 0), .042, None, 10, **o)
    for dx, ry in (((-.36, .5), (.36, -.5)) if two else ((0, 0.),)):
        q = M(); y = 2.62; th = np.linspace(0, 2*np.pi, 21); R_ = .40; rad = np.linspace(0, R_, 5); G = np.stack([rad[:, None]*np.cos(th), y+rad[:, None]*np.sin(th), .16+.12*(1-(rad[:, None]/R_)**2)+0*th], -1); N = nrm(np.stack([rad[:, None]*np.cos(th)*1.4, rad[:, None]*np.sin(th)*1.4, 0*th+.42+0*rad[:, None]], -1)); n = 5*21; i = np.arange(n).reshape(5, 21); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); q.add(G.reshape(-1, 3), N.reshape(-1, 3), np.zeros((n, 2)), np.vstack([f[:, :3], f[:, [0, 2, 3]]]), layer=L['mirror'], rough=0); ring = [(R_, .10), (R_+.05, .10), (R_+.05, .24), (R_, .24), (R_, .10)]; H_ = np.array([[(np.cos(t)*a, y+np.sin(t)*a, z) for a, z in ring] for t in th]); q.strips(H_, np.zeros(H_.shape[:2]+(2,)), **o); q.cyl((0, y, -.02), (0, y, .16), .05, .40, 12, **o); c, s = np.cos(ry), np.sin(ry); b.merge(q, np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]]), (dx, 0, 0))
    return b
def post_sign(name, w, h, y, r=.035, posts=1):
    b = M(); g = dict(layer=L['metal'], tint=(200, 202, 200), rough=100); [b.cyl((x, -.4, 0), (x, y+h/2+.05, 0), r, None, 8, **g) for x in ((0,) if posts == 1 else (-w*.38, w*.38))]; b.sign(name, -w/2, w/2, y-h/2, y+h/2, .055, rough=90); b.quad((w/2, y-h/2, .045), (-w/2, y-h/2, .045), (-w/2, y+h/2, .045), (w/2, y+h/2, .045), 'metal', tint=(150, 152, 150), rough=120); return b
def diamond(name, s=.92, y=2.15):
    b = M(); b.cyl((0, -.4, 0), (0, y+.2, 0), .035, None, 8, layer=L['metal'], tint=(200, 202, 200), rough=100); u = CELLS[name]; m = s*.7071; P = [(-m, y, .055), (0, y-m, .055), (m, y, .055), (0, y+m, .055)]; b.quad(*P, 'sign', [(u[0], u[3]), (u[2], u[3]), (u[2], u[1]), (u[0], u[1])], rough=90); b.quad(P[2][:2]+(.045,), P[1][:2]+(.045,), P[0][:2]+(.045,), P[3][:2]+(.045,), 'metal', tint=(150, 152, 150)); return b
def snowpole():
    b = M(); g = dict(layer=L['metal'], rough=90); [b.cyl((0, -.4+i*.55, 0), (0, .15+i*.55, 0), .030, None, 7, i == 8, tint=(226, 44, 30) if i % 2 else (244, 244, 240), **g) for i in range(9)]; b.bx(0, .95, 4.30, 4.40, -.02, .02, 'metal', tint=(226, 44, 30)); b.add([(.80, 4.35, .021), (.95, 3.92, .021), (1.10, 4.35, .021)], [[0, 0, 1]]*3, [(0, 0)]*3, [(0, 1, 2)], tint=(226, 44, 30), **g); b.add([(1.10, 4.35, -.021), (.95, 3.92, -.021), (.80, 4.35, -.021)], [[0, 0, -1]]*3, [(0, 0)]*3, [(0, 1, 2)], tint=(226, 44, 30), **g); return b
def utility(v=0):
    b = M(); wood = v % 3 == 2; c = dict(layer=L['timber' if wood else 'concrete'], tint=(150, 128, 112) if wood else (208, 204, 194), rough=190); b.cyl((0, -.6, 0), (0, 10.5, 0), .17, .11, 10, moss=20, **c)
    for y, w in ((9.9, 1.0), (9.0, .85))[:2 if v % 2 == 0 else 1]: b.bx(-w, w, y, y+.09, -.045, .045, 'metal', tint=(170, 172, 170)); [b.cyl((x, y+.09, 0), (x, y+.25, 0), .045, .03, 6, layer=L['metal'], tint=(235, 235, 230), rough=60) for x in (-w+.06, -w*.35, w*.35, w-.06)]
    if v % 4 == 0: b.cyl((.42, 7.0, 0), (.42, 7.95, 0), .25, None, 12, layer=L['metal'], tint=(160, 164, 164)); b.bx(.1, .45, 7.2, 7.26, -.05, .05, 'metal')
    if v % 4 == 1: b.cyl((-.40, 6.8, 0), (-.40, 7.5, 0), .19, None, 10, layer=L['metal'], tint=(130, 140, 134)); b.cyl((.40, 6.8, 0), (.40, 7.5, 0), .19, None, 10, layer=L['metal'], tint=(130, 140, 134))
    if v % 4 == 3: b.bx(-.24, .24, 5.6, 6.3, .10, .34, 'metal', tint=(176, 178, 172))
    b.bx(-.10, .10, 2.6-.2*v % .5, 3.4, .13, .18, 'metal', tint=[(236, 200, 40), (230, 230, 226), (60, 90, 150)][v % 3]); return b
def shrine():
    b = M(); w, d = 3.6, 3.0; RAW = TIMB['fresh']; MID = TIMB['brown']; b.bx(-w-.8, w+.8, -1.6, .45, -d-.8, d+.8, 'field', tint=(230, 226, 214), moss=190); [b.bx(-1.6, 1.6, -1.6, .45-.15*k, d+.8+.3*(k-1), d+.8+.3*k, 'concrete', tint=(188, 186, 176), moss=140) for k in (1, 2)]; y = .45
    [b.cyl((x, y, z), (x, y+3.1, z), .15, .14, 12, layer=L['red'], rough=130) for x in (-w, -1.5, 1.5, w) for z in (-d, 0, d)]; [b.bx(-w-.25, w+.25, y+2.85, y+3.15, sz*d-.13, sz*d+.13, 'red') for sz in (-1, 1)]; [b.bx(x-.13, x+.13, y+2.85, y+3.15, -d-.3, d+.3, 'red') for x in (-w, w)]; b.bx(-w, w, y+.55, y+.62, -d, d+.75, tint=RAW); railing(b, -w-.1, -1.6, y+.62, d+.7, .72, (255, 255, 255), 'red', 1); railing(b, 1.6, w+.1, y+.62, d+.7, .72, (255, 255, 255), 'red', 1); b.bx(-w+.1, w-.1, y+.62, y+2.9, -d+.05, .3, 'plaster', tint=(250, 246, 236)); r = np.random.default_rng(1)
    for k in range(3): x0 = -w+.2+k*(2*w-.4)/3; window(b, x0+.08, x0+(2*w-.4)/3-.08, y+.66, y+2.75, .36, 'koshi', r, 190, MID)
    b.bx(-.7, .7, y+.62, y+1.25, 1.2, 1.9, tint=MID); b.cyl((0, y+2.6, d-.5), (0, y+2.25, d-.5), .10, .16, 10, layer=L['metal'], tint=(200, 160, 70), rough=70); rope(b, 3.2, y+2.95, .13); hw, hd = w+1.5, d+1.6; ye = y+3.15; yr = ye+3.3; k = dict(th=.34, sori=.34, n=9, layer='thatch', eave=False, moss=130); b.roofplane((-hw, ye, hd), (hw, ye, hd), (hw*.86, yr, 0), (-hw*.86, yr, 0), **k); b.roofplane((hw, ye, -hd), (-hw, ye, -hd), (-hw*.86, yr, 0), (hw*.86, yr, 0), **k)
    for sx in (-1, 1): x = sx*w; t = [(x, ye, d), (x, ye, -d), (x, yr-1.0, 0)]; t = t if sx > 0 else [t[1], t[0], t[2]]; b.add(t, [[sx, 0, 0]]*3, [(q[2], q[1]) for q in t], [(0, 1, 2)], layer=L['timber'], tint=MID); [b.box((sx*hw*.86, yr+.65, sg*.42), np.stack([[1, 0, 0], nrm(np.array([0, 1, sg*.62])), nrm(np.array([0, -sg*.62, 1.]))]), (.07, 1.15, .11), layer=L['timber'], tint=MID) for sg in (-1, 1)]
    b.bx(-hw*.88, hw*.88, yr-.05, yr+.30, -.24, .24, 'timber', tint=MID, moss=90); [b.cyl((x, yr+.42, -.62), (x, yr+.42, .62), .13, .13, 10, layer=L['timber'], tint=MID) for x in np.linspace(-hw*.6, hw*.6, 5)]; return b
def yubatake(w=17., d=8.):
    b = M(); RAW = (236, 214, 170); b.bx(-w/2, w/2, -.8, .05, -d/2, d/2, 'cobble', tint=(210, 206, 150), moss=60)
    for z in (-d/2, d/2): b.bx(-w/2-.3, w/2+.3, -.8, .55, z-.28, z+.28, 'field', tint=(235, 232, 222), moss=120); railing(b, -w/2-.2, w/2+.2, .55, z, .7, (90, 78, 70), 'timber', 1)
    for x in (-w/2, w/2): b.bx(x-.28, x+.28, -.8, .55, -d/2, d/2, 'field', tint=(235, 232, 222), moss=120)
    ax = np.stack([[1, .045, 0], [-.045, 1, 0], [0, 0, 1]])
    for k in range(7): z = -d/2+1.1+k*.98; [b.box((0, .50, z+sg*.36), ax, (w/2-.9, .16, .035), layer=L['timber'], tint=RAW, rough=200, moss=30) for sg in (-1, 1)]; b.box((0, .38, z), ax, (w/2-.9, .03, .36), layer=L['timber'], tint=(210, 200, 120), rough=60)
    [b.bx(x-.12, x+.12, 0, .34+x*.045, -d/2+.5, d/2-.5, tint=TIMB['brown']) for x in (-w/2+1.2, 0, w/2-1.2)]; return b
def footbath():
    b = M(); RAW = TIMB['fresh']; MID = TIMB['brown']; b.bx(-3.2, 3.2, -.3, .42, -1.1, 1.1, 'paving', tint=(230, 226, 216), moss=60); b.bx(-2.8, 2.8, .30, .425, -.7, .7, 'metal', tint=(110, 140, 130), rough=10); [b.bx(-3.4, 3.4, .40, .50, z-.24, z+.24, tint=RAW) for z in (-1.0, 1.0)]; [b.bx(x-.08, x+.08, 0, 2.6, z-.08, z+.08, tint=MID) for x in (-3.1, 3.1) for z in (-1.3, 1.3)]; [b.bx(-3.4, 3.4, 2.5, 2.68, z-.08, z+.08, tint=MID) for z in (-1.3, 1.3)]
    k = dict(layer='thatch', eave=False, moss=110); b.roofplane((-3.9, 2.62, 2.1), (3.9, 2.62, 2.1), (3.9, 3.75, 0), (-3.9, 3.75, 0), .16, .06, 5, **k); b.roofplane((3.9, 2.62, -2.1), (-3.9, 2.62, -2.1), (-3.9, 3.75, 0), (3.9, 3.75, 0), .16, .06, 5, **k); b.bx(-3.9, 3.9, 3.7, 3.92, -.16, .16, tint=MID); [b.lantern(x, 2.44, 1.3, .15, .4) for x in (-2, 0, 2)]; b.bx(-.9, .9, 2.72, 3.1, 1.36, 1.42, tint=RAW); b.sign('ashiyu', -.85, .85, 2.74, 3.08, 1.425, glow=40); return b
def bench(v=0):
    b = M(); w = [.9, 1.1, .7][v % 3]; b.bx(-w, w, .40, .46, -.22, .22, tint=TIMB[['fresh', 'grey', 'brown'][v % 3]]); [b.bx(x-.05, x+.05, -.1, .40, -.18, .18, tint=TIMB['brown']) for x in (-w+.2, w-.2)]
    if v % 2 == 0: b.bx(-w, w, .45, .475, -.22, .22, 'red', tint=(255, 90, 90), faces=20)
    else: b.bx(-w, w, .62, .82, -.24, -.20, tint=TIMB['grey']); [b.bx(x-.03, x+.03, .4, .85, -.24, -.18, tint=TIMB['grey']) for x in (-w+.2, w-.2)]
    return b
def boulder(sd, sx=1.15, sy=2.9, sz=.42, moss=110):
    b = M(); r = np.random.default_rng(sd); th = np.linspace(0, 2*np.pi, 17); v = np.linspace(0, 1, 8); n = r.normal(0, 1, (8, 16)); n = np.c_[n, n[:, :1]]; rr = (1-.35*v[:, None]**2)*(1+.07*n); rr[-1] *= .12; G = np.stack([np.sign(np.cos(th))*np.abs(np.cos(th))**.7*sx*rr, v[:, None]*sy-.2*sy+.04*sy*n, np.sign(np.sin(th))*np.abs(np.sin(th))**.7*sz*rr], -1); b.grid(G, np.stack(np.broadcast_arrays(th[None]*sx, v[:, None]*sy), -1), layer=L['rock'], rough=220, moss=moss, out=True, tint=(255, 250, 240)); return b
def monument(): b = boulder(3); b.c[-1][:, :3] = 255; b.c.__setitem__(-1, b.c[-1]); b.sign('toge', -.42, .42, .35, 2.0, .47); b.bx(-1.7, 1.7, -.6, .06, -.8, .8, 'field', moss=110); return b
def nobori(k): b = M(); b.cyl((0, -.2, 0), (0, 2.7, 0), .014, None, 5, layer=L['metal'], tint=(240, 240, 240)); u = CELLS[f'nobori{k}']; v = np.linspace(0, 1, 8); G = np.array([[(.02+.44*q, 2.62-1.6*t, .05*np.sin(t*5+k)*q) for q in np.linspace(0, 1, 4)] for t in v]); q = np.linspace(0, 1, 4); UV = np.stack(np.broadcast_arrays((u[0]+(u[2]-u[0])*q)[None], (u[1]+(u[3]-u[1])*v)[:, None]), -1); b.grid(G, UV, layer=L['sign'], rough=230, glow=20); b.grid(G+[0, 0, .006], UV, flip=True, layer=L['sign'], rough=230, glow=20); return b
def make(n):
    K = KIT; [K.__setitem__(f'inn{i}', inn(i, f'inn{i}')) for i in range(n)]
    K['bridge'] = bridge(); K['bridge2'] = bridge(15.2, 2.2, .7, False, 20); K['bridge3'] = stonebridge(); t = torii(13.2, 8.4, .42, False, 'plaque'); rope(t, 9.5, 6.3, .22); K['toriiBig'] = t; t = torii(5.2, 5.0, .26, True, 'plaque'); rope(t, 4.2, 3.7, .13); K['toriiStone'] = t; r = np.random.default_rng(4)
    for i in range(5): K[f'torii{i}'] = torii(r.uniform(2.6, 3.2), r.uniform(3.0, 3.8), r.uniform(.12, .19), False, None, i % 2 == 0, (255, int(r.uniform(190, 255)), int(r.uniform(180, 255))))
    for i in range(6): K[f'toro{i}'] = toro(i)
    for i in range(3): K[f'lamp{i}'] = streetlamp(i); K[f'bench{i}'] = bench(i)
    for i in range(8): K[f'vend{i}'] = vending(i)
    K['mirror0'] = mirror(); K['mirror1'] = mirror(True); K['chevR'] = post_sign('chevR', .62, .80, 1.35); K['chevL'] = post_sign('chevL', .62, .80, 1.35); [K.__setitem__(q, diamond(q)) for q in ('hairL', 'hairR', 'curve', 'rock', 'deer', 'slip')]; K['snow'] = snowpole(); [K.__setitem__(f'pole{i}', utility(i)) for i in range(4)]; K['shrine'] = shrine(); K['yubatake'] = yubatake(); K['ashiyu'] = footbath(); K['toge'] = monument(); K['board'] = post_sign('map', 2.4, 1.5, 1.6, .05, 2); K['dir'] = post_sign('dir', 2.6, 1.3, 3.2, .06, 2); [K.__setitem__(f'nobori{i}', nobori(i)) for i in range(6)]
    for i in range(6): K[f'rock{i}'] = boulder(20+i, r.uniform(.7, 1.3), r.uniform(.8, 1.7), r.uniform(.6, 1.1), 150)
    [K.__setitem__(q, post_sign(q, .5, 2.2, 1.5, .04)) for q in ('shrine_', 'fire_')] if False else None
if __name__ == '__main__':
    import json; make(int(sys.argv[1]) if len(sys.argv) > 1 else 62); o = {}; tot = 0; tv = 0
    for n, b in KIT.items(): P, N, U, C, Mm, I = b.arrays(); fn = np.cross(P[I[:, 1]]-P[I[:, 0]], P[I[:, 2]]-P[I[:, 0]]); bad = (fn*N[I].sum(1)).sum(1) < 0; I[bad] = I[bad][:, ::-1]; q = Mm[:, 0] == L['tile']; C[q, :3] = np.round((C[q, :3]/640.)**(1/1.6)*255); Mm[Mm[:, 0] == 40, 0] = L['tile']; o.update({f'{n}/P': P, f'{n}/N': N, f'{n}/U': U, f'{n}/C': C, f'{n}/M': Mm, f'{n}/I': I.astype(np.int32)}); tot += len(I); tv += len(P)
    print('models', len(KIT), 'tris', tot, 'verts', tv, 'inn avg tris', np.mean([len(KIT[f'inn{i}'].arrays()[5]) for i in range(48)])); np.savez('work/kit.npz', **o); json.dump(INFO, open('work/kit.json', 'w'), default=float)
