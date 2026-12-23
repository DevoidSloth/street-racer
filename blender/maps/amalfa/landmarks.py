"""Stage 6 (CPU): duomo, campanile, baptistery, sea gallery, fountain, balustrades, mole, lighthouse, string lights -> work/m_landmarks.npz, work/i_landmarks.json, work/lights.json"""
import numpy as np, json
from geo import Mesh, hexc
import layout as L, houses as HS
from layout import C, R, T, S, N, STEP, ML, MR, near, poly_sd, PLAZAS, SQ, PORTO
from houses import Wall, inst, INST, tiled, roof_pitched
from terrain import H, GAL
Y = np.array([0, 1., 0]); X = np.array([1., 0, 0]); Z = np.array([0, 0, 1.]); M = Mesh(); LIGHTS = []
CR, DK, WH = '#efe3cb', '#57524c', '#f7f0e2'
def light(p, col='#ffb060', i=2.2, r=9., k='lamp'): LIGHTS.append(dict(x=round(float(p[0]), 2), y=round(float(p[1]), 2), z=round(float(p[2]), 2), color=col, intensity=i, range=r, kind=k))
def ringwalls(c, w, d, y0, y1, lay='striped', col=CR, cuts=None, seg=1.8):
    """four walls round a centred box; cuts[k] = list of (u, v, w, h, depth, arch); k 0 front(+z) 1 right(+x) 2 back 3 left"""
    c = np.asarray(c, float); s = [(c+[-w/2, 0, d/2], X, Z, w), (c+[w/2, 0, d/2], -Z, X, d), (c+[w/2, 0, -d/2], -X, -Z, w), (c+[-w/2, 0, -d/2], Z, -X, d)]; out = []
    for k, (o, t, n, l) in enumerate(s):
        wa = Wall(M, o, t, n, l, y0, y1, hexc(col), lay, y0-6, WH); wa.uo = 0
        for q in (cuts or {}).get(k, []): wa.cut(*q[:4], depth=q[4], arch=q[5]); (M.quad(wa.pt(q[0]-q[2]/2, q[1], -q[4]+.01), t*q[2], Y*q[3], '#ffffff', 'glass') if len(q) > 6 else None)
        wa.emit(seg); out.append(wa)
    return out
def band(c, w, d, y, h, o, col=WH):
    M.box(np.asarray(c)*[1, 0, 1]+Y*(y+h/2), np.eye(3), (w/2+o, h/2, d/2+o), col, 'plain', 2.5)
def column(p, h, r, col=WH, k=14):
    M.lathe(p, [(r*1.5, 0), (r*1.5, .12), (r*1.25, .2), (r*1.05, .3), (r, .4), (r*.97, h*.4), (r*.88, h-.45), (r*1.0, h-.42), (r*.95, h-.36), (r*1.35, h-.14), (r*1.55, h-.12), (r*1.55, h)], col, 'ashlar', k)
def dome(c, r, h, y, ribs=8, k=40, lay='majolica'):
    a = np.linspace(0, np.pi/2*.97, 13); prof = np.stack([r*np.cos(a)**.92, h*np.sin(a)], 1); m = round(2*np.pi*r/9.6)*9.6; ln = np.pi/2*(r+h)/2; M.lathe((c[0], y, c[2]), prof, '#ffffff', lay, k, uvs=(m, ln), E=1)
    for i in range(ribs): t = 2*np.pi*i/ribs; M.tube(np.stack([c[0]+(prof[:, 0]+.04)*np.cos(t), y+prof[:, 1]+.02, c[2]+(prof[:, 0]+.04)*np.sin(t)], 1), .11, '#f2ead8', 'plain', 5)
def lantern(c, y, r):
    M.lathe((c[0], y, c[2]), [(r*1.5, 0), (r*1.5, .25), (r*1.2, .3)], WH, 'plain', 16)
    for i in range(6): t = np.pi/3*i; column((c[0]+r*np.cos(t), y+.25, c[2]+r*np.sin(t)), r*2.2, .10, k=7)
    M.lathe((c[0], y+.25+r*2.2, c[2]), [(r*1.45, 0), (r*1.45, .18), (r*1.2, .22), (r*1.0, .7*r+.2), (r*.4, 1.3*r+.2), (.05, 1.7*r+.2)], '#ffffff', 'majolica', 16); M.lathe((c[0], y+.45+r*3.9, c[2]), [(.02, 0), (.16, .1), (.16, .26), (.02, .4)], '#d9a63a', 'metal', 8); b = y+.85+r*3.9; M.box((c[0], b+.5, c[2]), np.eye(3), (.035, .55, .035), '#d9a63a', 'metal'); M.box((c[0], b+.68, c[2]), np.eye(3), (.28, .035, .035), '#d9a63a', 'metal')
# ---------- duomo
D = np.array([-48., 0, -169.]); y0 = 50.; ns = 14; rise = .17
for i in range(ns): M.box((D[0], y0+rise*(i+.5)-.0, D[2]-.36*i-3.), np.eye(3), (13.5-.0*i, rise/2, 3.), '#e6dcc8' if i % 2 else '#ddd2bd', 'ashlar', 3., 'xXYZ')
yf = y0+rise*ns; zf = D[2]-.36*ns-.4
for sx in (-1, 1): M.box((D[0]+sx*13.9, y0+1.6, zf+2.6), np.eye(3), (.45, 1.75, 3.2), CR, 'ashlar', 1.6); inst('lemonpot', (D[0]+sx*13.9, y0+3.35, zf+5.2), 0)
# portico
pw, pdp, ph = 24., 5., 8.2; pc = np.array([D[0], 0, zf-pdp/2]); ar = [(pw*(k+.5)/5, yf, 3.6, 5.9 if k != 2 else 6.6, .7, True) for k in range(5)]
ringwalls(pc, pw, pdp, yf-.4, yf+ph, cuts={0: ar, 1: [(2.5, yf, 3.2, 5.6, .7, True)], 3: [(2.5, yf, 3.2, 5.6, .7, True)]}); M.quad((pc[0]-pw/2, yf, pc[2]+pdp/2), X*pw, -Z*pdp, '#e8dcc4', 'basolato', 2.); M.quad((pc[0]-pw/2+.1, yf+ph-.4, pc[2]-pdp/2+.1), X*(pw-.2), Z*(pdp-.2), '#f4ead6', 'stucco', 2.)
band(pc, pw, pdp, yf+ph, .35, .25)
for k in range(6): u = pc[0]-pw/2+pw*k/5; column((u+(.45 if k == 0 else -.45 if k == 5 else 0), yf, pc[2]+pdp/2+.05), 3.4, .20)
for k in range(5): inst('lantern', (pc[0]-pw/2+ar[k][0], yf+ph-.5, pc[2]), 0); light((pc[0]-pw/2+ar[k][0], yf+5, pc[2]), i=2.6)
# nave and aisles
zn = zf-pdp; nd = 32.; ringwalls((D[0], 0, zn-nd/2), 28, nd, yf-4, yf+9., cuts={0: [(14, yf, 2.6, 4.8, .5, False), (5, yf, 1.6, 3.4, .4, False), (23, yf, 1.6, 3.4, .4, False)], 1: [(5+k*5.4, yf+4, 1.1, 3.2, .4, True, 1) for k in range(5)], 3: [(5+k*5.4, yf+4, 1.1, 3.2, .4, True, 1) for k in range(5)]})
for u, w, h in ((0, 2.6, 4.8), (-9, 1.6, 3.4), (9, 1.6, 3.4)): M.quad((D[0]+u-w/2, yf, zn-.42), X*w, Y*h, '#4f7a62', 'wood', E=0)
band((D[0], 0, zn-nd/2), 28, nd, yf+9., .3, .22)
for sx in (-1, 1): HS.rcol = np.array([255, 245, 232.]); a = [np.array([D[0]+sx*14.3, yf+9.3, zn+.2]), np.array([D[0]+sx*14.3, yf+9.3, zn-nd-.2]), np.array([D[0]+sx*8, yf+11.6, zn-nd-.2]), np.array([D[0]+sx*8, yf+11.6, zn+.2])]; tiled(M, *(a if sx > 0 else [a[1], a[0], a[3], a[2]]))
hn = 15.; fr = ringwalls((D[0], 0, zn-nd/2), 16, nd, yf+8., yf+hn, cuts={0: [(3.2, yf+9.6, 1.2, 3.6, .4, True, 1), (12.8, yf+9.6, 1.2, 3.6, .4, True, 1)], 1: [(4+k*6., yf+12., 1.2, 2.2, .35, True, 1) for k in range(5)], 3: [(4+k*6., yf+12., 1.2, 2.2, .35, True, 1) for k in range(5)]})
HS.gcol = hexc(CR); top = roof_pitched(M, np.array([D[0], 0, zn-nd/2]), Z, X, nd, 16, yf+hn, .42, False, .3)
gz = zn+.06; g = 3.6; M.add([(D[0]-8.3, yf+hn-.1, gz), (D[0]+8.3, yf+hn-.1, gz), (D[0], yf+hn+g+.25, gz)], Z, [[0, 0], [16.6, 0], [8.3, g]], CR, 'striped', [[0, 1, 2]], 1)
for sx in (-1, 1): d = np.array([sx*8.6, -(g+.35), 0]); M.box(np.array([D[0], yf+hn+g+.35, gz])+d/2, [d/np.linalg.norm(d)*sx, np.cross(Z, d/np.linalg.norm(d)*sx), Z], (np.linalg.norm(d)/2, .16, .35), WH, 'plain')
# rose window
rc = np.array([D[0], yf+12.0, zn+.10])
for r0, r1, zz, cc in ((1.75, 2.15, .12, WH), (1.35, 1.75, .04, '#d9b04a')): a = np.linspace(0, 2*np.pi, 41); P = np.stack([np.stack([rc[0]+r*np.cos(a), rc[1]+r*np.sin(a), np.full(41, rc[2]+zz)], 1) for r in (r0, r1)]); M.grid(P, P[..., :2], cc, 'plain', N=Z)
a = np.linspace(0, 2*np.pi, 33); M.add(np.r_[np.stack([rc[0]+1.4*np.cos(a), rc[1]+1.4*np.sin(a), np.full(33, rc[2]+.02)], 1), rc[None]+[0, 0, .02]], Z, np.r_[np.stack([np.cos(a), np.sin(a)], 1)*.4+.5, [[.5, .5]]], '#ffffff', 'glass', [[33, i, i+1] for i in range(32)])
for i in range(12): t = np.pi/6*i; d = np.array([np.cos(t), np.sin(t), 0]); M.box(rc+d*.75+[0, 0, .07], [d, np.cross(Z, d), Z], (.65, .05, .05), WH, 'plain')
# crossing dome, seen from the whole bay
dc = np.array([D[0], 0, zn-nd+9.]); yd = yf+hn+1.; M.box((dc[0], yd-1.2, dc[2]), np.eye(3), (7.4, 2.2, 7.4), CR, 'ashlar', 2.); k = 48; M.lathe((dc[0], yd+1., dc[2]), [(6.9, 0), (6.9, .3), (6.5, .4), (6.5, 4.2), (6.9, 4.3), (7.1, 4.6), (7.1, 4.9), (6.6, 5.0)], CR, 'ashlar', k)
for i in range(12): t = 2*np.pi*(i+.5)/12; d = np.array([np.cos(t), 0, np.sin(t)]); tt = np.array([d[2], 0, -d[0]]); M.quad(dc+Y*(yd+2.)+d*6.56-tt*.5, tt*1., Y*2.3, '#ffffff', 'glass'); t2 = 2*np.pi*i/12; d2 = np.array([np.cos(t2), 0, np.sin(t2)]); M.box(dc+Y*(yd+3.2)+d2*6.62, [np.array([d2[2], 0, -d2[0]]), Y, d2], (.3, 1.85, .16), WH, 'plain')
dome(dc, 6.5, 7.6, yd+5.9, 12, 48); lantern(dc, yd+13.3, .95)
# ---------- campanile
c = np.array([-22., 0, -176.]); w = 7.6; y = 49.
tiers = [(9.5, []), (7.2, [(w/2, 2.2, 1.5, 3.4)]), (7.0, [(w*.32, 1.6, 1.5, 3.9), (w*.68, 1.6, 1.5, 3.9)]), (6.6, [(w/2, 1.2, 3., 4.6)])]; ww = w
for i, (h, cu) in enumerate(tiers): cc = {k: [(u/w*ww, y+v, a*ww/w, b, .6, True) for u, v, a, b in cu] for k in range(4)}; ringwalls(c, ww, ww, y, y+h, 'striped' if i else 'ashlar', CR, cc); [M.quad(c+[-ww/2+.7, y+.05-0, ww/2-.7], X*(ww-1.4), -Z*(ww-1.4), '#6a5f50', 'plain')] if cu else None; y += h; band(c, ww, ww, y, .4, .32); y += .4; ww -= .45
inst('bell', c+Y*(y-3.2), 0)
for sx in (-1, 1):
    for sz in (-1, 1): p = c+[sx*(ww/2-.55), 0, sz*(ww/2-.55)]; M.lathe((p[0], y, p[2]), [(.62, 0), (.62, 2.), (.72, 2.1), (.72, 2.3)], CR, 'striped', 12); dome(p, .66, 1.0, y+2.3, 0, 14)
M.lathe((c[0], y, c[2]), [(2.0, 0), (2.0, 3.4), (2.25, 3.5), (2.25, 3.8), (2.1, 3.85)], CR, 'striped', 28); dome(c, 2.1, 2.6, y+3.85, 8, 28); lantern(c, y+6.3, .38)
# ---------- baptistery
b = np.array([-79., 0, -176.8]); r = 6.
for i in range(8): t = np.pi/4*i+np.pi/8*0+np.pi/2; t0, t1 = t-np.pi/8, t+np.pi/8; p0, p1 = b+r*np.array([np.cos(t1), 0, np.sin(t1)]), b+r*np.array([np.cos(t0), 0, np.sin(t0)]); tr = (p1-p0)/np.linalg.norm(p1-p0); n = np.array([np.cos(t), 0, np.sin(t)]); l = np.linalg.norm(p1-p0); wa = Wall(M, p0, tr, n, l, 49., 58.6, hexc(WH), 'striped', 40, WH); wa.uo = 0; wa.cut(l/2, 50. if i == 0 else 53, 2.2 if i == 0 else 1.3, 4.2 if i == 0 else 3.4, .45, True); wa.emit(1.8); M.quad(wa.pt(l/2-1.1, 50, -.43), tr*2.2, Y*6.4, '#4f7a62' if i == 0 else '#ffffff', 'wood' if i == 0 else 'glass')
M.lathe((b[0], 58.6, b[2]), [(6.5, 0), (6.5, .4), (6.0, .5), (5.4, .55), (5.4, 1.8), (5.7, 1.9), (5.7, 2.1), (5.3, 2.15)], WH, 'plain', 32); dome(b, 5.3, 4.6, 60.75, 8, 40); lantern(b, 65.2, .6)
# ---------- fountain (drift round it)
f = np.array([-50., 50., -128.]); M.lathe(f, [(3.5, 0), (3.5, .18), (3.25, .2), (3.2, .5), (3.35, .56), (3.4, .72), (3.05, .74), (3.0, .5)], '#e9dfca', 'ashlar', 40); M.lathe(f, [(3.02, .55), (.3, .56)], '#2f4a48', 'glass', 40)
M.lathe(f, [(.75, .3), (.5, .5), (.32, .9), (.28, 1.6), (.5, 1.85), (1.35, 2.15), (1.45, 2.3), (1.3, 2.28), (.3, 2.12), (.2, 2.5), (.22, 2.9), (.6, 3.15), (.65, 3.25), (.15, 3.2), (.12, 3.5), (.2, 3.65), (0, 3.85)], '#efe6d4', 'plain', 28)
for i in range(8): t = i*np.pi/4+.2; q = np.linspace(0, 1, 7); M.tube(np.stack([f[0]+np.cos(t)*(1.4+q*1.0), f[1]+2.28+.15*q-1.85*q*q, f[2]+np.sin(t)*(1.4+q*1.0)], 1), .018+.012*q, '#dfeaf0', 'glass', 4)
# ---------- balustrades round the open plaza sides, bollards and chain on the quay
def baluster(p, q, y, every=2.9):
    p, q = np.asarray(p, float), np.asarray(q, float); d = q-p; l = np.linalg.norm(d); d /= l; d3 = np.array([d[0], 0, d[1]]); n3 = np.cross(d3, Y); m = max(1, round(l/every)); P0 = np.array([p[0], y, p[1]]); ax = [d3, Y, np.cross(d3, Y)]
    M.box(P0+d3*l/2+Y*.12, ax, (l/2, .12, .17), '#e9dfca', 'ashlar', 1.5); M.box(P0+d3*l/2+Y*.92, ax, (l/2, .07, .17), '#f4ecda', 'ashlar', 1.5)
    for i in range(m+1): M.box(P0+d3*l*i/m+Y*.52, ax, (.19, .54, .21), '#f1e8d6', 'ashlar'); M.lathe(P0+d3*l*i/m+Y*1.06, [(.12, 0), (.10, .05), (.17, .11), (.21, .20), (.20, .28), (.14, .37), (.06, .43), (0, .46)], '#e6dac0', 'ashlar', 14) if i % 3 == 0 else None
    k = int(l/.30)
    for i in range(k): 
        u = (i+.5)*l/k
        if min(abs(u-l*j/m) for j in range(m+1)) < .24: continue
        M.lathe(P0+d3*u+Y*.24, [(.06, 0), (.06, .05), (.045, .08), (.085, .22), (.075, .32), (.04, .5), (.06, .57), (.06, .61)], '#f4ecda', 'plain', 7)
def along(P, y, skip, close=True):
    q = np.r_[P, P[:1]] if close else P
    for a, b in zip(q[:-1], q[1:]):
        l = np.linalg.norm(b-a); u = np.arange(0, l+.01, .5); pt = a+(b-a)*(u/l)[:, None]; d, fi, _, w = near(pt[:, 0], pt[:, 1]); i = fi.astype(int) % N; m = np.where(d > 0, MR[i], ML[i]); ok = (np.abs(d) > w/2+m-.1) & ~np.array([skip(*p) for p in pt]); runs = np.flatnonzero(np.diff(np.r_[0, ok.astype(int), 0])).reshape(-1, 2)
        for s, e in runs:
            if e-s > 3: baluster(pt[s], pt[e-1], y)
inl = lambda x, z: any(-l['d']-.6 < (np.array([x-l['x'], z-l['z']])@np.array([np.cos(l['a']), np.sin(l['a'])])) < .7 and abs(np.array([x-l['x'], z-l['z']])@np.array([-np.sin(l['a']), np.cos(l['a'])])) < l['w']/2+.05 for l in HS.LOTS if abs(l['x']-x) < 25 and abs(l['z']-z) < 25)
along(SQ, 50., inl)
qz = 213.55
for x in np.arange(-64, 196, 4.): M.lathe((x, 3., qz), [(.17, 0), (.17, .1), (.12, .16), (.11, .5), (.19, .58), (.19, .68), (.08, .76), (0, .77)], '#3a3d3c', 'metal', 10); q = np.linspace(0, 1, 9); M.tube(np.stack([x+4*q, 3.56-.62*(q-q*q), np.full(9, qz)], 1), .022, '#4a4644', 'metal', 4) if x < 190 else None
along(np.array([(82,196),(82,150),(176,150),(196,170),(196,214)]), 3., lambda x, z: inl(x, z) or z > 211 or (x < 82.2 and z > 195), False)
# ---------- sea gallery: arches throw bars of sun over the corniche
k0, k1 = int(GAL[0]/STEP), int(GAL[1]/STEP); hh = 6.3; bays = 16; ks = np.linspace(k0, k1, bays+1).astype(int); wd = 1.5
pt = lambda k, o, y: np.array([C[k, 0]+R[k, 0]*o, C[k, 2]+y, C[k, 1]+R[k, 1]*o])
eL = -(C[ks, 3]/2+ML[ks]); eR = C[ks, 3]/2+MR[ks]
for j in range(bays):
    a, b = ks[j], ks[j+1]; p, q = pt(a, eL[j], 0), pt(b, eL[j+1], 0); d = q-p; dy = d[1]; d3 = d*[1, 0, 1]; l = np.linalg.norm(d3); t3 = d3/l; inn = np.cross(t3, Y); inn = inn if inn@np.array([R[a, 0], 0, R[a, 1]]) > 0 else -inn; ym = min(p[1], q[1])
    for (o, tr, n) in ((p, t3, inn), (q-inn*1.1, -t3, -inn)):  # inner face, sea face
        if np.cross(-n, Y)@tr < 0: o = o+tr*l; tr = -tr
        wa = Wall(M, o, tr, n, l, ym-(.4 if n@inn > 0 else 5.), max(p[1], q[1])+hh, hexc('#f3e6cc'), 'ashlar', ym, WH); wa.cut(l/2, ym+.95, l-wd, 4.75, .56, True); wa.emit(1.6)
    M.box(p+inn*.03+Y*2.6, [t3, Y, inn], (.32, 3.1, .22), WH, 'ashlar', 1.5); M.box((p+q)/2+Y*(hh-.25)+inn*.05, [t3, Y, inn], (l/2, .18, .2), WH, 'plain')
    r0, r1 = pt(a, eR[j]+.4, hh), pt(b, eR[j+1]+.4, hh); s = np.linspace(0, 1, 15)[:, None]; A = pt(a, eL[j]-.0, hh); B = pt(b, eL[j+1]-.0, hh); rv = np.random.default_rng(400+j); vault = lambda e, f, s=s, up=0.: e*(1-s)+f*s+Y*(np.sin(s*np.pi)*.9-.55+up); mid = [vault(A*(1-q)+B*q, r0*(1-q)+r1*q) for q in np.linspace(0, 1, 5)]; G = np.stack(mid); fl_ = np.cross(G[1, 0]-G[0, 0], G[0, 1]-G[0, 0])@Y > 0; dm = np.clip(.16+.13*np.sin(j*2.1+np.linspace(0, 1, 5)*2.)[:, None]*np.cos(s[:, 0]*7+j)[None]+rv.normal(0, .05, (5, 15)), .01, .5); vc = np.clip(hexc('#eadbbd')*(.80+.35*rv.random((5, 15, 1)))*np.where(dm[..., None] < .08, np.array([.72, .66, .56]), 1), 0, 255); M.grid(G, np.stack(np.broadcast_arrays(np.linspace(0, l, 5)[:, None]+j*l, s[:, 0][None]*13), -1), vc, 'stucco', flip=fl_, E=dm)
    wd_ = np.linalg.norm((r0-A)*[1, 0, 1])
    for q, rw, rh, ly in ((0., .30, .26, 'ashlar'), (.5, .13, .11, 'plain')): # a heavy rib on every pier, a slim one between
        e, f = A*(1-q)+B*q, r0*(1-q)+r1*q; lo_, hi_ = vault(e, f, up=-rh), vault(e, f, up=.03)
        for sg in (-1, 1): M.grid(np.stack([lo_, hi_], 1)+t3*sg*rw, np.stack([np.stack([s[:, 0]*wd_, 0*s[:, 0]], 1), np.stack([s[:, 0]*wd_, 0*s[:, 0]+rh], 1)], 1), '#dccbaa', ly, N=t3*sg, E=.3)
        M.grid(np.stack([lo_-t3*rw, lo_+t3*rw], 1), np.stack([np.stack([s[:, 0]*wd_, 0*s[:, 0]], 1), np.stack([s[:, 0]*wd_, 0*s[:, 0]+rw*2], 1)], 1), '#e6d6b6', ly, N=-Y, E=.3)
    for u, cr, sag, cc in ((.30, .022, .16, '#2a2724'), (.325, .016, .10, '#3a3430'), (.70, .035, .0, '#8a8274')): # cables slung from rib to rib, a conduit on clips
        p0, p1 = vault(A, r0, np.array([[u]]))[0]-Y*.30, vault(B, r1, np.array([[u]]))[0]-Y*.30; q = np.linspace(0, 1, 9)[:, None]; M.tube(p0*(1-q)+p1*q-Y*(4*sag*(q-q*q)), cr, cc, 'metal', 5); M.box(p0, [t3, Y, inn], (.05, .05, .06), '#5a544c', 'metal')
    for q, u in ((.25, .5),): # caged bulkhead lamps, one or two of them dead
        c_ = vault(A*(1-q)+B*q, r0*(1-q)+r1*q, np.array([[u]]))[0]; on = j not in (4, 11); M.box(c_-Y*.05, [t3, Y, inn], (.24, .05, .15), '#5f6a66', 'metal'); M.lathe(c_-Y*.24, [(.02, 0), (.09, .03), (.115, .10), (.115, .15)], '#ffcf8a' if on else '#8a8678', 'emit' if on else 'glass', 10, E=.62 if on else 0); [M.tube([c_+t3*.14*np.cos(z)+inn*.14*np.sin(z)-Y*.08, c_+t3*.13*np.cos(z)+inn*.13*np.sin(z)-Y*.2, c_-Y*.28], .008, '#4a5450', 'metal', 4) for z in np.arange(6)*np.pi/3]; on and light(c_-Y*1.2, i=2.3, r=10)
    for z in range(rv.integers(1, 4)): u = rv.uniform(.1, .9); q = rv.uniform(.1, .9); c_ = vault(A*(1-q)+B*q, r0*(1-q)+r1*q, np.array([[u]]))[0]; M.tube([c_+Y*.05, c_-Y*rv.uniform(.15, .5)], [.018, .003], '#efe6d2', 'plain', 5) # lime drips
    o0, o1 = pt(a, eL[j]-1.5, hh), pt(b, eL[j+1]-1.5, hh); e0, e1 = pt(a, eR[j]+7, hh+2.2), pt(b, eR[j+1]+7, hh+2.2); G = np.stack([np.stack([o0+Y*.9, (o0*.5+e0*.5)+Y*1.2, e0]), np.stack([o1+Y*.9, (o1*.5+e1*.5)+Y*1.2, e1])]); M.grid(G, np.array([[[0, 0], [0, 9], [0, 18]], [[l, 0], [l, 9], [l, 18]]]), '#b7a884', 'soil', flip=np.cross(G[1, 0]-G[0, 0], G[0, 1]-G[0, 0])@Y < 0); M.box((o0+o1)/2+Y*.35, [t3, Y, inn], (l/2+.05, .55, .35), WH, 'ashlar', 1.6)
    for u in (.2, .7): inst(['mac1', 'capd', 'mac2', 'agave'][(j+int(u*10)) % 4], o0*(1-u)+o1*u+Y*.95+inn*.8, np.arctan2(-inn[0], -inn[2]))
for j, k, sg in ((0, ks[0], -1), (bays, ks[-1], 1)): # portals
    p, q = pt(k, eL[j]-1.1, 0), pt(k, eR[j]+3., 0); d = q-p; l = np.linalg.norm(d); tr = d/l; n = np.array([T[k, 0], 0, T[k, 1]])*sg; o = p
    if np.cross(-n, Y)@tr < 0: o, tr = q, -tr
    wf = Wall(M, o, tr, n, l, p[1]-3, p[1]+hh+1.7, hexc('#f3e6cc'), 'ashlar', p[1], WH); cu = 1.1+(-eL[j]+eR[j])/2; cu = cu if o is p else l-cu; W2 = -eL[j]+eR[j]-.1; wf.cut(cu, p[1]-.02, W2, hh-.1, .9, False); wf.emit(1.8); an = np.linspace(0, 1, 25); hx = cu-W2/2+W2*an; yb = p[1]+hh-.12-1.55*(1-np.sqrt(np.clip(1-(2*an-1)**2*.93, 0, 1)))/(1-np.sqrt(.07)); yt = np.full(25, p[1]+hh-.1); f0 = np.stack([wf.pt(0, 0, .0)*[1, 0, 1]+wf.tr*u+Y*y for u, y in zip(hx, yb)]); f1 = f0*[1, 0, 1]+Y*yt[:, None]; [M.grid(np.stack([f0, f1], 1)+wf.n*o, np.stack([np.stack([hx, yb], 1), np.stack([hx, yt], 1)], 1), '#f3e6cc', 'ashlar', N=wf.n*g_) for o, g_ in ((0., 1), (-.9, -1))]; M.grid(np.stack([f0-wf.n*.9, f0], 1), np.stack([np.stack([hx, 0*hx], 1), np.stack([hx, 0*hx+.9], 1)], 1), WH, 'ashlar', N=-Y)
    for i in range(24): m_ = (f0[i]+f0[i+1])/2; d_ = f0[i+1]-f0[i]; dl = np.linalg.norm(d_); d_ /= dl; up_ = np.cross(wf.n, d_); up_ = up_*np.sign(up_[1]); M.box(m_+up_*.30+wf.n*.03, [d_, up_, wf.n], (dl/2-.012, .32 if i not in (11, 12) else .5, .07), ['#efe0c2', '#dccaa6'][i % 2], 'ashlar', 1.5)
    M.box(p+tr*(l/2 if o is p else -l/2)*1.+Y*(hh+1.8)+(0 if o is p else 1)*tr*0, [d/l, Y, np.cross(d/l, Y)], (l/2+.2, .16, .5), WH, 'plain')
# ---------- mole and lighthouse
mp = np.array([(196,212),(212,236),(214,262),(200,288),(172,304),(138,310),(104,308)], float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(mp, axis=0), axis=1))]; u = np.linspace(0, s[-1], 48); mc = np.stack([np.interp(u, s, mp[:, k]) for k in (0, 1)], 1); from scipy.ndimage import gaussian_filter1d as g1; mc = np.stack([g1(mc[:, k], 2.2, mode='nearest') for k in (0, 1)], 1); tt = np.gradient(mc, axis=0); tt /= np.linalg.norm(tt, axis=1)[:, None]; nn = np.stack([-tt[:, 1], tt[:, 0]], 1); prof = [(-3.4, -4), (-3.2, 2.3), (-3.2, 2.5), (2., 2.5), (2., 3.7), (2.9, 3.7), (3.1, 2.), (4.4, -4)]
G = np.stack([np.stack([mc[:, 0]-nn[:, 0]*o, np.full(48, h), mc[:, 1]-nn[:, 1]*o], 1) for o, h in prof], 1); fl = np.cross(G[1, 3]-G[0, 3], G[0, 4]*0+G[0, 3]-G[0, 2])@Y < 0
for k in range(len(prof)-1): w = np.linalg.norm(np.subtract(prof[k+1], prof[k])); m = max(2, int(w/2)+1); q = np.linspace(0, 1, m)[None, :, None]; g2 = G[:, k][:, None]*(1-q)+G[:, k+1][:, None]*q; M.grid(g2, np.stack([np.repeat(u[:, None], m, 1), np.tile(np.linspace(0, w, m), (48, 1))], -1), '#d8ccb4', 'quay', flip=fl)
rg = np.random.default_rng(9)
for i in range(330): # tetrapod-like boulders on the weather side
    k = rg.integers(1, 47); o = rg.uniform(3.2, 7.5); p = np.array([mc[k, 0]-nn[k, 0]*o, 1.7-(o-3.2)*.62+rg.uniform(-.3, .3), mc[k, 1]-nn[k, 1]*o]); a = rg.normal(size=(3, 3)); q, _ = np.linalg.qr(a); q = q if np.linalg.det(q) > 0 else -q; M.box(p, q, rg.uniform(.45, 1.05, 3), hexc('#c3b79f')*rg.uniform(.7, 1.05), 'quay')
e = np.array([mc[-1, 0]+0, 0, mc[-1, 1]]); M.lathe((e[0], -4, e[2]), [(6.2, 0), (5.8, 6.6), (5.8, 7.0), (0.1, 7.0)], '#d8ccb4', 'quay', 28); M.lathe((e[0], 3., e[2]), [(2.6, 0), (2.6, .5), (2.1, .7), (1.95, 1.2), (1.45, 10.4), (2.0, 10.7), (2.1, 11.0), (2.1, 11.15), (1.2, 11.16)], '#fbf4e6', 'stucco', 28, E=.2)
for yb in (4.2, 7.4): r = 2.02-.0565*(yb-1.2)+.012; M.lathe((e[0], 3+yb, e[2]), [(r, 0), (r-.09, 1.6)], '#c23b2c', 'stucco', 28, E=.3)
M.lathe((e[0], 14.15, e[2]), [(1.0, 0), (1.0, 1.7)], '#ffdc9a', 'emit', 16, E=.55); M.lathe((e[0], 15.85, e[2]), [(1.25, 0), (1.25, .12), (.9, .5), (.25, .95), (.1, 1.3), (0, 1.6)], '#c23b2c', 'metal', 16)
for i in range(12): t = np.pi/6*i; M.box((e[0]+1.95*np.cos(t), 14.6, e[2]+1.95*np.sin(t)), np.eye(3), (.02, .5, .02), '#f4f0e6', 'metal')
a = np.linspace(0, 2*np.pi, 25); M.tube(np.stack([e[0]+1.95*np.cos(a), np.full(25, 15.1), e[2]+1.95*np.sin(a)], 1), .025, '#f4f0e6', 'metal', 5)
# ---------- string lights
def string(p, q, sag=.09, n=None):
    p, q = np.asarray(p, float), np.asarray(q, float); l = np.linalg.norm(q-p); s = np.linspace(0, 1, 13); c = p*(1-s)[:, None]+q*s[:, None]-Y*(4*sag*l*(s-s*s))[:, None]; M.tube(c, .012, '#1c1a18', 'plain', 3); m = int(l/.85)
    for i in range(1, m): u = i/m; b = p*(1-u)+q*u-Y*(4*sag*l*(u-u*u)+.09); INST.setdefault('bulb', []).append([*[round(float(v), 3) for v in b], 0., 1., 0xffffff])
    light(p*.5+q*.5-Y*sag*l, '#ffa850', 1.7, 8.5)
for s0 in np.r_[np.arange(1338, 1496, 11.), np.arange(1874, 2084, 12.), np.arange(2166, 2414, 12.)]: k = int(s0/STEP) % N; k2 = int((s0+rg.uniform(-3, 5))/STEP) % N; string(pt(k, -(C[k, 3]/2+ML[k]+.2), 5.7+rg.uniform(-.3, .5)), pt(k2, C[k2, 3]/2+MR[k2]+.2, 5.9+rg.uniform(-.3, .6)), .055)
def wash(p, q): # a line of washing from house to house
    p, q = np.asarray(p, float), np.asarray(q, float); l = np.linalg.norm(q-p); s = np.linspace(0, 1, 13); f = lambda u: p*(1-u)+q*u-Y*(4*.045*l*(u-u*u)); M.tube(np.stack([f(u) for u in s]), .010, '#d8d4c8', 'plain', 3); d = (q-p)/l
    for u in np.arange(.16, .9, 2.05/l): (inst('laundryb', f(u)-Y*.02, np.arctan2(-d[2], d[0])) if rg.random() < .85 else 0)
for s0 in (1352, 1391, 1446, 1893, 1937, 1995, 2041, 2187, 2236, 2283, 2331, 2389): k = int(s0/STEP) % N; wash(pt(k, -(C[k, 3]/2+ML[k]+.1), 7.0+rg.uniform(-.3, .8)), pt(k+int(rg.uniform(-4, 4)/STEP), C[k, 3]/2+MR[k]+.1, 7.2+rg.uniform(-.3, .9)))
for a in range(8): t = a*np.pi/4+.39; p = np.array([-50+19*np.cos(t), 0, -128+17*np.sin(t)])
for x0, z0, x1, z1 in [(84, 154, 128, 190), (128, 152, 128, 190), (172, 154, 128, 190), (84, 172, 128, 190), (178, 160, 128, 190)]: pass
json.dump(LIGHTS, open(L.WORK+'/lights_a.json', 'w')); json.dump(INST, open(L.WORK+'/i_landmarks.json', 'w'))
v, t = M.arrays(); print('landmarks', len(v), len(t), {k: len(a) for k, a in INST.items()}, len(LIGHTS)); np.savez(L.WORK+'/m_landmarks.npz', v=v, t=t)
