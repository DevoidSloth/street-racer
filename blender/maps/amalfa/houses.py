"""Stage 4 (CPU): every ordinary building as a real shell with cut openings; windows, balconies, awnings... become instances. -> work/m_houses.npz, work/i_houses.json"""
import numpy as np, json
from geo import Mesh, LAY, hexc
import layout as L, lots as LT
from terrain import H
from layout import drive_sd, poly_sd
rng = np.random.default_rng(23); Y = np.array([0, 1., 0]); INST = {}
def inst(name, p, yaw, tint='#ffffff', s=1., seed=None): INST.setdefault(name, []).append([round(float(p[0]), 3), round(float(p[1]), 3), round(float(p[2]), 3), round(float(yaw), 4), s, int(tint.lstrip('#'), 16) if isinstance(tint, str) else tint])
WALLS = ['#f7ecd6','#fbf3e2','#f3e3c4','#f6dfc8','#efe9dc','#e4e6dc','#f4e2a8','#f2d9a8','#efc48a','#f0b98f','#e8a07c','#f5e6c8','#eedfc6','#f3c9b2','#e9b7a4','#f7efe0','#f1d08c','#e6946f','#d9836a','#f4dcc6','#eac7a0','#f6e3b4','#cfd8c4','#d6dbe0','#f0cdbd','#fbf4e6','#edb76f','#de8f63']
SHUT = ['#3f6b52','#2f5a4a','#4d7d78','#5a8a94','#3d6a86','#6d7f5a','#8a5a3c','#6a3f2c','#cfd6d2','#4a5f4c','#2d6f6a','#7b4a35']
FAB = ['#e9dcc0','#c8553d','#2f6f73','#d9a441','#e7e2d6','#7e9a6b','#b8433a','#355c7d']
OP = dict(win=(.96, 1.46, .95), fd=(1.06, 2.28, .06), small=(.66, .8, 1.35), door=(1.16, 2.34, 0.), shop=(2.5, 2.55, 0.), awin=(1.0, 1.72, .85))
POSTERS = []; SIGNS = []; LOTS = LT.lots; RCT = [LT.rect(l) for l in LOTS]; CEN = np.array([r.mean(0) for r in RCT])
import colorsys
def hsv(h, s_, v): return np.array(colorsys.hsv_to_rgb(h % 1, min(max(s_, 0), 1), min(v, 1)))*255
def lab(c): c = (np.asarray(c)/255)**2.2; x = np.cbrt(np.array([[.412, .358, .18], [.213, .715, .072], [.019, .119, .95]])@c); return np.array([116*x[1]-16, 500*(x[0]-x[1]), 200*(x[1]-x[2])])
DONE = []
def DOORC(): return '#%02x%02x%02x' % tuple(int(v) for v in np.clip(hexc(['#6a4630', '#5a3a26', '#7d5a3a', '#8f6b45', '#3f5f4e', '#2f4f66', '#7a3528', '#d8cfb8', '#4a4640', '#86907c'][rng.integers(10)])*rng.uniform(.8, 1.2, 3), 0, 255))
def POT(): return '#%02x%02x%02x' % tuple(int(v) for v in np.clip(hexc(['#c0714a', '#b8653f', '#d08a5c', '#a8583a', '#2f5f86', '#e8e0cc', '#4f7a5c', '#d9b04a', '#8a4a36'][rng.choice(9, p=[.2, .16, .14, .1, .1, .1, .08, .06, .06])])*rng.uniform(.8, 1.12), 0, 255))
def wallcolour(l):
    """a colour of its own: best of many candidates, far from every painted neighbour in view"""
    p = np.array([l['x'], l['z']]); nb = [(np.linalg.norm(p-q), c) for q, c in DONE if np.linalg.norm(p-q) < 75]; best = None
    for _ in range(26):
        r = rng.random(); c = hexc(WALLS[rng.integers(len(WALLS))]); h, sa, v = colorsys.rgb_to_hsv(*(c/255)); c = hsv(h+rng.normal(0, .014)+.012, min(sa*rng.uniform(.55, 1.0), .40), max(v, .86)*rng.uniform(.93, 1.04)); c = hexc('#faf3e4')*rng.uniform(.94, 1.) if l.get('zone') in (2, 5) and r < .35 else c; q = lab(c); sc = min([np.linalg.norm(q-e)+d*.28 for d, e in nb] or [99])+rng.uniform(0, 6)
        if best is None or sc > best[0]: best = (sc, c, q)
    DONE.append((p, best[2])); return best[1]
from scipy.spatial import cKDTree
RC = cKDTree(L.C[::6, :2])
def roadview(p, n):
    """does the driver look at this wall: a stretch of road in front of it, no more than 110 m away"""
    i = RC.query_ball_point([p[0], p[2]], 110); d = L.C[::6, :2][i]-[p[0], p[2]]; return len(i) > 0 and int(((d@np.array([n[0], n[2]]))/(np.linalg.norm(d, axis=1)+1e-6) > .35).sum()) > 8
class Wall:
    def __init__(w, M, o, tr, n, W, y0, y1, col, lay, yg, trim='#efe6d6'): w.__dict__.update(M=M, o=np.asarray(o, float), tr=tr, n=n, W=W, y0=y0, y1=y1, col=col, lay=lay, yg=yg, op=[], trim=trim, uo=rng.uniform(0, 40))
    def pt(w, u, y, d=0.): return np.array([w.o[0], 0, w.o[2]])+w.tr*u+Y*y+w.n*d
    def fits(w, u0, u1, v0, v1, g=.18): return u0 > .28 and u1 < w.W-.28 and v0 > w.y0 and v1 < w.y1-.12 and all(u1+g < a or u0-g > b or v1+g < c or v0-g > d for a, b, c, d, *_ in w.op)
    def cut(w, u, v, W, Ht, depth=.24, arch=False):
        if not w.fits(u-W/2, u+W/2, v, v+Ht): return False
        w.op.append((u-W/2, u+W/2, v, v+Ht, depth, arch)); return True
    def emit(w, seg=1.7, plinth=True):
        M = w.M; us = {0., w.W}; vs = {w.y0, w.y1}
        for a, b, c, d, *_ in w.op: us |= {a, b}; vs |= {c, d}
        def fill(s):
            s = sorted(s); r = [s[0]]
            for b in s[1:]:
                if b-r[-1] < 1e-4: continue
                k = max(1, int(np.ceil((b-r[-1])/seg-.15))); a = r[-1]; r += [a+(b-a)*(i+1)/k for i in range(k)]
            return np.array(r)
        U, V = fill(us), fill(vs); uu, vv = np.meshgrid(U, V, indexing='ij'); P = np.array([w.o[0], 0, w.o[2]])+uu[..., None]*w.tr+vv[..., None]*Y; I = np.arange(uu.size).reshape(uu.shape); cu, cv = (U[1:]+U[:-1])/2, (V[1:]+V[:-1])/2; k = np.ones((len(cu), len(cv)), bool)
        for a, b, c, d, *_ in w.op: k &= ~((cu[:, None] > a) & (cu[:, None] < b) & (cv[None] > c) & (cv[None] < d))
        q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1)[k]; T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; ae = np.clip((vv-w.yg)/12, 0, 1)
        M.add(P.reshape(-1, 3), w.n, np.stack([uu+w.uo, vv], -1), w.col, w.lay, T, ae.ravel())
        for a, b, c, d, dp, ar in w.op:
            i = -w.n*dp; h, W = d-c, b-a; g = (c-w.yg)/12; tc = w.trim if not ar else w.col; lay = 'plain' if not ar else w.lay
            M.quad(w.pt(a, c), i, Y*h, tc, lay, 1.7 if ar else 0, E=g); M.quad(w.pt(b, c)+i, -i, Y*h, tc, lay, 1.7 if ar else 0, E=g); M.quad(w.pt(a, c), w.tr*W, i, tc, lay, E=g)
            if not ar: M.quad(w.pt(a, d)+i, w.tr*W, -i, tc, lay, E=g)
            else: # arched head: spandrels front, soffit
                r = W/2; m = 12; an = np.linspace(np.pi, 0, m+1); ce = w.pt((a+b)/2, d-r); arc = ce+np.cos(an)[:, None]*r*w.tr+np.sin(an)[:, None]*r*Y; topv = np.array([w.pt(x, d) for x in np.linspace(a, b, m+1)]); PP = np.stack([arc, topv], 1); rel = PP-w.pt(0, 0); UV = np.stack([rel@w.tr+w.uo, rel@Y], -1); M.grid(PP, UV, w.col, w.lay, N=w.n, E=min(1, (d-w.yg)/12))
                S2 = np.stack([arc+i, arc], 1); nn = -(arc-ce)/r; M.grid(S2, np.stack([np.repeat((an*r)[:, None], 2, 1), np.tile([0, dp], (m+1, 1))], -1), w.trim, 'plain', N=np.repeat(nn[:, None], 2, 1), flip=False)
    def yaw(w): return np.arctan2(w.n[0], w.n[2])
def clear(p, n, y, me):
    """is the outside of this opening free: neighbours, hillside"""
    q = np.array([p[0]+n[0]*.8, p[2]+n[2]*.8]); near = np.flatnonzero(np.abs(CEN-q).max(1) < 16)
    for j in near:
        if j == me: continue
        l = LOTS[j]; r = RCT[j]; nn = np.array([np.cos(l['a']), np.sin(l['a'])]); d = q-[l['x'], l['z']]; a = d@nn; b = d@np.array([-nn[1], nn[0]])
        if -l['d']-.2 < a < .2 and abs(b) < l['w']/2+.2 and l.get('top', l['y']+9) > y: return False
    return bool(H(q[0], q[1]) < y+.35)
def cornice(M, o, tr, n, W, y, h, out, col, lay='plain'):
    M.box(o*[1, 0, 1]+tr*W/2+Y*y+n*(out/2-.02), [tr, Y, n], (W/2+out*.0, h/2, out/2+.02), col, lay, 2., faces='xXyYZ')
def tiled(M, P0, P1, P2, P3, nm=None):
    """tile field: eave P0->P1, ridge P3->P2"""
    P0, P1, P2, P3 = (np.asarray(p, float) for p in (P0, P1, P2, P3)); e = (P1-P0)/np.linalg.norm(P1-P0); lw = np.linalg.norm(P1-P0); up = ((P3+P2)/2-(P0+P1)/2); up -= e*(up@e); ls = np.linalg.norm(up); up /= ls; a, b = max(1, int(lw/2)), max(1, int(ls/2)); A, B = np.linspace(0, 1, a+1)[:, None, None], np.linspace(0, 1, b+1)[None, :, None]; PP = (P0*(1-A)+P1*A)*(1-B)+(P3*(1-A)+P2*A)*B; rel = PP-P0; M.grid(PP, np.stack([rel@e, rel@up], -1), rcol, 'tiles', N=np.cross(e, up), E=1)
def roof_pitched(M, c, u, v, W, D, y, pitch, hip, ov=.38):
    """u: long axis unit, v: other axis"""
    global rcol; rcol = np.array([255, 255, 255.])*rng.uniform(.74, 1.05)*np.array([1, rng.uniform(.88, 1.02), rng.uniform(.82, 1.02)]); rcol = np.minimum(rcol, 255); a, b = W/2+ov, D/2+ov; h = b*pitch; hp = min(b if hip else 0, a-.4); f = lambda x, z, yy: c+u*x+v*z+Y*(yy)
    E = [f(-a, b, y), f(a, b, y), f(a, -b, y), f(-a, -b, y)]; R0, R1 = f(-a+hp, 0, y+h), f(a-hp, 0, y+h); s = 1 if np.cross(u, v)@Y < 0 else -1
    def face(p0, p1, p2, p3): tiled(M, p0, p1, p2, p3) if s > 0 else tiled(M, p1, p0, p3, p2)
    face(E[0], E[1], R1, R0); face(E[2], E[3], R0, R1)
    if hip:
        face(E[1], E[2], R1, R1); face(E[3], E[0], R0, R0)
        for e in E: M.tube([e+Y*.03, (R0 if (e-R0)@(e-R0) < (e-R1)@(e-R1) else R1)+Y*.05], .10, rcol*.92, 'tiles', 6)
    else:
        for x in (-W/2, W/2): # gable walls
            sg = np.sign(x)*s; P = [f(x, D/2, y-.05), f(x, -D/2, y-.05), f(x, 0, y+h*(D/2)/b)]; M.add(P, u*np.sign(x), [[0, 0], [D, 0], [D/2, h]], gcol, 'stucco', [[0, 1, 2]] if sg > 0 else [[0, 2, 1]], 1)
    M.tube([R0+Y*.06-u*.05, R1+Y*.06+u*.05], .12, rcol*.95, 'tiles', 7, caps=True)
    # soffit + eave edge
    n4 = [f(-a, b, y-.09), f(a, b, y-.09), f(a, -b, y-.09), f(-a, -b, y-.09)]
    for i in range(4): p, q = E[i], E[(i+1) % 4]; d = q-p; M.quad(p-Y*.09, d, Y*.09, '#b07a58', 'plain') if s > 0 else M.quad(q-Y*.09, -d, Y*.09, '#b07a58', 'plain')
    M.add(n4, -Y, [[0, 0], [W, 0], [W, D], [0, D]], '#c9b79c', 'plain', [[0, 2, 1], [0, 3, 2]] if s > 0 else [[0, 1, 2], [0, 2, 3]], 1); return y+h
import annex as AX
def build(M, li, l):
    global gcol
    ex = np.random.default_rng(9000+li); hill = not l.get('street') and l.get('zone') != 5
    n = np.array([np.cos(l['a']), 0, np.sin(l['a'])]); tr = np.array([n[2], 0, -n[0]]); W, D = l['w'], l['d']; col = wallcolour(l); ks = float(np.round(rng.uniform(.90, 1.13), 3)); wfam = [['win', 'winh'], ['winh'], ['winc'], ['wind', 'winh'], ['wine'], ['win']][rng.integers(6)]; dfam = ['fd', 'fdc', 'fdd'][rng.integers(3)]; iron = '#%02x%02x%02x' % tuple(int(v) for v in np.clip(hexc(['#262a29', '#2b3330', '#e8e4d8', '#3d5a4c', '#5a3a2c', '#4a5f6a', '#6b6f66', '#1f2a33'][rng.choice(8, p=[.26, .16, .15, .13, .1, .08, .06, .06])])*rng.uniform(.8, 1.2, 3), 0, 255)); fabj = lambda: '#%02x%02x%02x' % tuple(int(v) for v in np.clip(hexc(FAB[rng.integers(8)])*rng.uniform(.75, 1.15)+rng.normal(0, 14, 3), 0, 255)); bal = ['balcony', 'balcony2', 'balcony3'][rng.choice(3, p=[.42, .33, .25])]; feat = rng.random(8)
    gcol = col; sh = hexc(SHUT[rng.integers(len(SHUT))]); h_, s_, v_ = colorsys.rgb_to_hsv(*(sh/255)); sh = hsv(h_+rng.normal(0, .025), s_*rng.uniform(.7, 1.3), v_*rng.uniform(.82, 1.25)); sh = '#%02x%02x%02x' % tuple(int(v) for v in np.clip(sh, 0, 255)); far = l.get('zone') == 5; lay = 'stucco2' if rng.random() < .16 else 'stucco'; trim = ['#f6efe0', '#e8dcc4', '#ffffff', '#d9c8a8'][rng.integers(4)]
    fh = rng.uniform(3.0, 3.35); gf = rng.uniform(3.4, 3.8) if l.street else fh; y0 = l['y']; y1 = y0+gf+(l['fl']-1)*fh; F = np.array([l['x'], 0, l['z']]); corners = [F-tr*W/2, F+tr*W/2, F+tr*W/2-n*D, F-tr*W/2-n*D]; sides = [(corners[0], tr, n, W), (corners[1], -n, tr, D), (corners[2], -tr, -n, W), (corners[3], n, -tr, D)]
    g = [float(H(c[0], c[2])) for c in corners]; pen = l['fl'] >= 3 and rng.random() < .22 and D > 8 and not far; ytop = y1; wl = []
    grad = np.array([float(H(F[0]+4, F[2])-H(F[0]-4, F[2])), 0, float(H(F[0], F[2]+4)-H(F[0], F[2]-4))])
    pl = AX.plan(ex, li, l, F, tr, n, W, D, y0, fh) if not far else dict(skip=[], door=[], loggia=None, ann=None, stair=None)
    for k, (o, t, nn, w) in enumerate(sides):
        gm = min(g[k], g[(k+1) % 4]); yb = min(gm, y0)-.7 if not (k == 0 and l.street) else y0-.35; wa = Wall(M, o, t, nn, w, yb, y1, col, lay, max(gm, yb) if k else y0, trim); wl.append(wa); front = k == 0; sea = nn[2] > .45 or nn[0] < -.75; seen = roadview(o+t*w/2, nn); rich = front or sea or seen or (k == 2 and l.get('side') == -1)
        if far and not rich: continue
        yaw = wa.yaw(); lo = y0; levels = []
        yy = y0
        for f in range(l['fl']): levels.append((yy, gf if f == 0 else fh, f)); yy += gf if f == 0 else fh
        yy = y0-fh
        while yy > gm-.3: levels.append((yy, fh, -1)); yy -= fh
        nc = max(1, int((w-.7)/rng.uniform(2.3, 3.0))) if rich else (1 if w < 8 or rng.random() < .5 else 2); us = (np.arange(nc)+.5)*(w/nc)+(0 if rich else rng.uniform(-.8, .8)); balc = rng.random(nc) < (.42 if rich else .05); al = rng.random() < .5
        for (yf, h, f) in levels:
            grd = f == 0 and front and l.street
            if front and pl['loggia'] == f and AX.loggia(M, ex, wa, t, nn, w, yf, h, col, lay, trim, sh, yaw): continue
            if front and f >= 1 and any(d[1] == f for d in pl['door']):
                du = [d[0] for d in pl['door'] if d[1] == f][0]
                if wa.cut(du, yf+.06, 1.06*ks, 2.28*ks): inst(dfam, wa.pt(du, yf+.06), yaw, sh, ks)
            if grd and l.get('arcade'):
                m = max(2, int(w/3.3)); bw = w/m-1.0
                for q in range(m): wa.cut((q+.5)*w/m, y0-.0, bw, min(gf-.35, 2.0+bw/2+.35), .55, True)
                dp = 2.6; bc = wa.pt(0, 0, -dp); M.quad(wa.pt(.05, y0, -dp), t*(w-.1), Y*(gf-.15), col*.94, 'stucco', 1.7); M.quad(wa.pt(.05, y0+gf-.15, -dp), t*(w-.1), nn*(dp-.55), '#f4ead6', 'plain', 1.7); M.quad(wa.pt(.05, y0+gf-.15, -.55), t*(w-.1), -Y*0+Y*.0001-nn*.0001, col, lay)
                M.quad(wa.pt(.05, y0+.02, -.5), t*(w-.1), -nn*(dp-.5), '#d8cbb4', 'basolato', 1.7); M.quad(wa.pt(.05, y0, -dp), nn*(dp-.55), Y*(gf-.15), col*.94, 'stucco', 1.7); M.quad(wa.pt(w-.05, y0, -.55), -nn*(dp-.55), Y*(gf-.15), col*.94, 'stucco', 1.7)
                # inner face of the arcade wall
                for q in range(m+1): u = min(max(q*w/m, .27), w-.27); M.quad(wa.pt(u+.5 if q < m else w-.02, y0, -.55), -t*(1.0 if 0 < q < m else .5), Y*(gf-.15), col*.9, 'stucco', 1.7) if 0 < q < m else None
                for q in range(m): inst('shopglow' if rng.random() < .75 else 'door', wa.pt((q+.5)*w/m, y0+.02, -dp+.01), yaw, sh if rng.random() < .3 else DOORC()); inst('lantern', wa.pt((q+.5)*w/m, y0+gf-.2, -1.5), yaw)
                continue
            if grd:
                used = []
                for q, u in enumerate(us):
                    r = rng.random(); p = wa.pt(u, y0)
                    if (r < .42 and w/nc > 2.6 and u-1.25 > .3 and u+1.25 < w-.3) and wa.cut(u, y0+.0, 2.5, 2.55): inst('shop', p, yaw, sh); used.append('s'); SIGNS.append((*(p+Y*3.05+nn*.06), yaw, li)); (inst('awning', p+Y*2.75, yaw, fabj()) if rng.random() < .8 else inst('walllamp', p+Y*2.95, yaw))
                    elif ('d' not in used or r > .85) and wa.cut(u, y0+.0, *OP['door'][:2]): inst('door', p, yaw, sh if rng.random() < .35 else DOORC()); used.append('d'); inst('walllamp', p+Y*2.75, yaw); (inst('pot', p+t*.95+nn*.32, rng.uniform(0, 6), POT()) if rng.random() < .6 else 0)
                    elif wa.cut(u, y0+1.0, OP['win'][0]*ks, OP['win'][1]*ks): inst(wfam[0], p+Y*1.0, yaw, sh, ks)
                continue
            for q, u in enumerate(us):
                if not rich and rng.random() < .35: continue
                if front and l.street and False: pass
                p = wa.pt(u, yf); kind = 'fd' if balc[q] and f != -1 else ('small' if not rich and rng.random() < .4 else 'win'); ow, oh, sill = OP[kind]; ow, oh = ow*ks, oh*ks
                if f == 0 and kind == 'fd' and not l.street and front: pass
                if front and any(a_-.45 < u < b_+.45 and yf+sill < d_ for a_, b_, c_, d_ in pl['skip']): continue
                if not clear(p, nn, yf+sill, li): continue
                if not wa.cut(u, yf+sill, ow, oh): continue
                r = rng.random(); pp = p+Y*sill
                if kind == 'small': inst('winS' if feat[0] < .6 else 'winT', pp, yaw, sh, ks); continue
                if kind == 'fd':
                    inst(dfam, pp, yaw, sh, ks); gy = float(H(p[0]+nn[0], p[2]+nn[2]))
                    if yf-gy > 1.2: inst(bal, p, yaw, iron); (inst('flowers', p+Y*.55+nn*.93, yaw) if rng.random() < .55 else 0); (inst('laundryb', p+Y*1.0+nn*.98, yaw, 0xffffff) if rng.random() < .16 else 0)
                    if rng.random() < .22: inst('awnS', p+Y*2.55, yaw, fabj())
                else:
                    inst(wfam[(f+q) % len(wfam)] if len(wfam) > 1 and feat[1] < .3 else wfam[0], pp, yaw, sh, ks)
                    if r < .5 and rng.random() < .30: inst('flowerbox', pp-Y*.02, yaw)
                    if rich and rng.random() < .10 and yf-l['y'] > -3: inst('laundryw', pp-Y*.25, yaw)
                    elif rng.random() < .03: inst('ac', pp+t*1.25-Y*.3, yaw)
    for wa in wl[:1] if l.street and not l.get('arcade') else []:
        for u in ex.permutation(np.arange(.7, W-.7, .35)):
            pw = ex.uniform(.62, .8); ph = pw*1.42; yb = y0+ex.uniform(.95, 1.15)
            if wa.fits(u-pw/2, u+pw/2, yb, yb+ph, .22) and ex.random() < .8: POSTERS.append((*wa.pt(u, yb, .012), wa.yaw(), pw, ph)); break
    dr_ = RC.query([l['x'], l['z']])[0]
    for k, wa in enumerate(wl): wa.emit(2.6 if far else 2.0 if dr_ < 40 and k == 0 else 2.7)
    AX.emit(M, ex, pl, li, l, F, tr, n, W, D, y0, fh, col, lay, trim, sh)
    for k, (o, t, nn, w) in enumerate(sides):
        if far: break
        cornice(M, o, t, nn, w, y1-.10, .20, .16, trim)
        if k in (0,) and l.street: cornice(M, o, t, nn, w, y0+gf-.05, .12, .07, trim)
        if k == 0: M.quad(wl[0].pt(0, y0-.35, .035), t*W, Y*.95, col*.62, 'rubble' if rng.random() < .25 else 'stucco', 1.7) if (l.street and not l.get('arcade') and False) else None
    if not far:
        dc = col*rng.uniform(.62, .86)*np.array([1, rng.uniform(.93, 1.02), rng.uniform(.88, 1.04)]); dk, qk, bk = feat[2] < .34, .3 < feat[3] < .52, feat[4] < .38; ql = .42*rng.uniform(.85, 1.2)
        for k, (o, t, nn, w) in enumerate(sides):
            if not (k == 0 or nn[2] > .45 or nn[0] < -.75) or (k == 0 and l.get('arcade')): continue
            gy = max(g[k], g[(k+1) % 4], y0) if k else y0
            if bk: # painted or moulded band at every floor
                for f in range(1, l['fl']): cornice(M, o, t, nn, w, y0+gf+(f-1)*fh+.02, .10 if feat[5] < .5 else .20, .045, trim if feat[5] < .7 else dc)
            if qk:
                m = int((y1-.3-gy)/(ql*.9))
                for i in range(m):
                    for e, sg in ((0., 1), (w, -1)): lw = ql*(1.25 if i % 2 else .8); M.box(o*[1, 0, 1]+t*(e+sg*(lw/2-.02))+Y*(gy+ql*.9*(i+.5))+nn*.02, [t, Y, nn], (lw/2, ql*.42, .035), trim, 'ashlar', 2., faces='xXyYZ')
            if dk and k == 0 and l.street: # painted dado between the openings
                hd = rng.uniform(.75, 1.15); ev = sorted([(a, b) for a, b, vv, *_ in wl[0].op if vv < y0+hd]); u0 = 0.
                for a, b in ev+[(w, w)]:
                    if a-u0 > .15: M.quad(wl[0].pt(u0, y0-.3, .022), t*(a-u0), Y*(hd+.3), dc, lay, 1.7, E=.05)
                    u0 = b
    c = F-n*D/2; r = rng.random(); top = y1; kind = 'flat' if (pen or r < (.38 if hill else .30)) else 'vault' if r < (.48 if hill else .40) else 'hip' if r < (.68 if hill else .72) else 'shed' if hill and r > .88 else 'gable'
    if kind in ('hip', 'gable'): u, v, a, b = (tr, n, W, D) if W >= D else (n, tr, D, W); pit = rng.uniform(.28, .46); top = roof_pitched(M, c, u, v, a, b, y1, pit, kind == 'hip'); (AX.dormer(M, ex, c, u, v if (v@n > .5 or ex.random() < .5) else -v, a, b, y1, pit, col, lay, trim, sh) if not far and b > 5.5 and ex.random() < .28 else 0)
    elif kind == 'shed': top = AX.shed(M, ex, c, tr, n, W, D, y1, ex.uniform(.18, .30))
    elif kind == 'vault':
        A = np.linspace(-1, 1, 11); gx, gz = np.meshgrid(A, A, indexing='ij'); rise = min(W, D)*.17; hh = rise*(1-np.abs(gx)**2.6)*(1-np.abs(gz)**2.6); P = c+gx[..., None]*(W/2-.1)*tr+gz[..., None]*(D/2-.1)*n+(y1+hh+.02)[..., None]*Y; M.grid(P, np.stack([gx*W/2, gz*D/2], -1), '#f7f0e2', 'stucco', flip=np.cross(tr, n)@Y < 0, E=1); top = y1+rise
    if kind in ('flat', 'vault'):
        ph = .95 if kind == 'flat' else .3; 
        for (o, t, nn, w) in sides: M.box(o*[1, 0, 1]+t*w/2-nn*.11+Y*(y1+ph/2), [t, Y, nn], (w/2, ph/2, .11), col, lay, 1.7, faces='zZ', E=1); M.box(o*[1, 0, 1]+t*w/2-nn*.11+Y*(y1+ph+.03), [t, Y, nn], (w/2+.03, .035, .15), trim, 'plain', faces='xXyYzZ', E=1)
        if kind == 'flat': M.quad(c-tr*W/2+n*D/2+Y*(y1+.02), tr*W, -n*D, '#d59a78', 'basolato', 2., E=1); top = y1+ph
        if pen:
            pw, pd = W*rng.uniform(.5, .75), D*.5; oc = c-n*(D/2-pd/2)+tr*rng.choice([-1, 1])*(W-pw)/2; top = y1+2.75
            for (o, t, nn, w) in ((oc-tr*pw/2+n*pd/2, tr, n, pw), (oc+tr*pw/2+n*pd/2, -n, tr, pd), (oc+tr*pw/2-n*pd/2, -tr, -n, pw), (oc-tr*pw/2-n*pd/2, n, -tr, pd)):
                w2 = Wall(M, o, t, nn, w, y1, y1+2.7, col, lay, y1-6, trim)
                if nn@n > .9 and w > 2 and w2.cut(w*.5, y1+.06, *OP['fd'][:2]): inst('fd', w2.pt(w*.5, y1+.06), w2.yaw(), sh)
                w2.emit()
            top = roof_pitched(M, oc, *((tr, n, pw, pd) if pw >= pd else (n, tr, pd, pw)), y1+2.7, .3, False, .28)
        elif kind == 'flat' and not far:
            r2 = rng.random(); q = c+tr*rng.uniform(-.2, .2)*W+Y*(y1+.03)
            if r2 < .38: inst('pergola', q, np.arctan2(n[0], n[2]))
            elif r2 < .62: inst('laundryr', q, np.arctan2(n[0], n[2])+(np.pi/2 if W < 6 else 0))
            elif r2 < .85: inst('parasol', q, rng.uniform(0, 6), fabj()); inst('tableset', q+tr*.1, rng.uniform(0, 6))
            for _ in range(rng.integers(1, 5)): a = rng.choice([-1, 1]); inst('pot', c+tr*a*(W/2-.6)+n*rng.uniform(-.4, .42)*D+Y*(y1+.03), rng.uniform(0, 6), POT(), rng.uniform(.8, 1.4))
    if not far and kind == 'flat' and not pen: AX.roofbits(M, ex, kind, c, tr, n, W, D, y1, col, lay, trim, sh, col)
    if kind in ('hip', 'gable', 'shed') and not far:
        for _ in range(rng.integers(1, 3)): x, z = rng.uniform(-.3, .3)*W, rng.uniform(-.3, .3)*D; q = c+tr*x+n*z; M.box(q+Y*(y1+.9), [tr, Y, n], (.28, 1.3, .36), col*.95, lay, faces='xXzZ', E=1); M.box(q+Y*(y1+2.24), [tr, Y, n], (.36, .05, .44), trim, 'plain', E=1); inst('chimtop' if ex.random() < .55 else 'chimpot', q+Y*(y1+2.28), np.arctan2(n[0], n[2]))
        if rng.random() < .35: inst('antenna', c+tr*rng.uniform(-.25, .25)*W+Y*(y1+.6), rng.uniform(0, 6))
    l['top'] = float(top); l['y1'] = float(y1); l['col'] = [float(v) for v in col]; l['roof'] = kind; l['fam'] = [wfam[0], dfam, bal, float(ks), int(feat[2] < .34), int(.3 < feat[3] < .52), int(feat[4] < .38), sh]
import types as _t
HS = _t.SimpleNamespace(); 
class _HS:
    def __setattr__(s, k, v): globals()[k] = v
    def __getattr__(s, k): return globals()[k]
AX.setup(dict(globals(), HS=_HS()))
if __name__ == '__main__':
    M = Mesh(); seen_ = [] # no two neighbours of one height: a town that grew house by house
    for l in LOTS:
        if l['kind'] != 'house': continue
        p = np.array([l['x'], l['z']]); nb = {f for q, f, y in seen_ if np.linalg.norm(q-p) < 13 and abs(y-l['y']) < 1.5}
        if l['fl'] in nb: o = [f for f in (l['fl']+1, l['fl']-1, l['fl']+2) if 2 <= f <= 6 and f not in nb] if l.street else []; l['fl'] = o[0 if rng.random() < .5 or len(o) < 2 else 1] if o else l['fl']
        seen_.append((p, l['fl'], l['y']))
    for li, l in enumerate(LOTS):
        if l['kind'] == 'house': build(M, li, l)
    AX.arches(M, LOTS)
    v, t = M.arrays(); print('houses', len(v), len(t), {k: len(a) for k, a in INST.items()}); np.savez(L.WORK+'/m_houses.npz', v=v, t=t); json.dump(INST, open(L.WORK+'/i_houses.json', 'w')); json.dump(LOTS, open(L.WORK+'/lots2.json', 'w'), default=float); json.dump(SIGNS, open(L.WORK+'/signs.json', 'w'), default=float); json.dump(POSTERS, open(L.WORK+'/posters.json', 'w'), default=float); print(len(POSTERS), 'posters'); print(len(SIGNS), 'signs')
