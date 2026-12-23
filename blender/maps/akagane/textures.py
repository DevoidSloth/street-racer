"""Tileable surface arrays (16 layers, 1024 px): surf_c.webp rgb albedo (sRGB) + a height, surf_n.webp rg normal, b AO, a roughness. Also packs the leaf atlas."""
import numpy as np, subprocess, sys, os
from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); W = D+'/work/'; OUT = D+'/../../../public/assets/maps/akagane/'; N = 1024
f = np.fft.fftfreq(N)*N; FY, FX = np.meshgrid(f, f, indexing='ij')
def nz(beta=1.8, lo=1, hi=512, seed=0, ax=1., ay=1.):
    """periodic band-limited power-law noise, unit variance"""
    r = np.random.default_rng(seed); k = np.hypot(FX*ay, FY*ax); a = np.where((k >= lo) & (k <= hi), np.maximum(k, 1)**(-beta), 0); v = np.fft.ifft2(np.fft.fft2(r.normal(size=(N, N)))*a).real; return v/v.std()
Y, X = np.mgrid[0:N, 0:N]/N
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def warp(v, dx, dy): return map_coordinates(v, [(np.arange(N)[:, None]+dy*N) % N, (np.arange(N)[None]+dx*N) % N], order=1, mode='wrap')
def vor(n, seed, sx=1., sy=1., jit=1.):
    r = np.random.default_rng(seed); g = int(np.sqrt(n)); p = (np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2)+.5+r.uniform(-.5, .5, (g*g, 2))*jit)/g % 1; q = np.stack([X, Y], -1).reshape(-1, 2); t = cKDTree(p, boxsize=1); d, i = t.query(q, k=2, workers=3); return d[:, 0].reshape(N, N)*g, (d[:, 1]-d[:, 0]).reshape(N, N)*g, i[:, 0].reshape(N, N), r.uniform(0, 1, (g*g, 4))[i[:, 0]].reshape(N, N, 4)
def mix(a, b, t): return np.asarray(a)*(1-t[..., None])+np.asarray(b)*t[..., None]
def blur(v, s): return gaussian_filter(v, s, mode='wrap')
LAY = []
def put(name, alb, h, strength, rough, size): LAY.append((name, np.clip(alb, 0, 1), h, strength, rough, size))
def lin(hexs): c = np.array([int(hexs[i:i+2], 16) for i in (0, 2, 4)])/255.; return np.where(c < .04045, c/12.92, ((c+.055)/1.055)**2.4)
n1, n2, n3 = nz(1.9, seed=1), nz(1.4, 8, seed=2), nz(.6, 60, seed=3)
# 0 humus soil
d, e, i, r = vor(2500, 5); h = .5+.12*n1+.10*n2+.25*np.clip(.5-d, 0, 1)*(r[..., 0] > .5); put('soil', mix(lin('2e2218'), lin('5a4632'), np.clip(.4+.25*n2+.2*r[..., 1], 0, 1)), h, 5, .92+0*h, 2.)
# 1 moss: cushions made of tiny tufts
d, e, i, r = vor(160, 6); d2, e2, _, r2 = vor(9000, 7); d3, _, _, r3 = vor(2600, 8); c = np.clip(1-d**2*1.1, 0, 1); h = .45*c+.22*np.clip(1-d3, 0, 1)+.22*np.clip(1-d2, 0, 1)+.05*n1; put('moss', mix(mix(lin('1e260c'), lin('4a5619'), np.clip(h*1.1+.12*n3, 0, 1)), lin('6f6c2c'), np.clip(r2[..., 0]*1.6-1.1+.2*n1, 0, 1)*.6), h, 7, .95+0*h, 1.5)
# 2 rock: fractured faces
q = [vor(k, 9+k, jit=1.) for k in (30, 220)]; w = warp(q[0][3][..., 0], .02*n2, .02*nz(1.6, 3, seed=12)); s0 = q[0][3]; pl = (s0[..., 0]-.5)*(X*6 % 1)*0; tilt = (s0[..., 1]-.5)*np.sin(2*np.pi*(X*2+s0[..., 2]))*.4+(s0[..., 3]-.5)*np.cos(2*np.pi*(Y*2+s0[..., 0]))*.4; h = .5+.22*(s0[..., 0]-.5)+.25*tilt+.12*(q[1][3][..., 0]-.5)+.10*n1+.05*n2-.18*np.exp(-q[0][1]*9)-.06*np.exp(-q[1][1]*12); h = warp(h, .010*n2, .010*nz(1.5, 6, seed=13)); h = .5+(h-.5)*1.5; lic = ss(.9, 1.6, nz(1.3, 6, seed=14)+.3*n3); put('rock', mix(mix(lin('4a4743'), lin('8a857c'), np.clip(.45+.22*n1+.14*n3+.5*(h-.5), 0, 1)), lin('9aa08c'), lic*.6), h, 9, .82+0*h, 4.)
# 3 kenchi wall: diagonal square blocks, mossy joints, weep stains
def blocks(u, v, gap, seed, bul=.5):
    iu, iv = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u-iu, v-iv; e = np.minimum(np.minimum(fu, 1-fu), np.minimum(fv, 1-fv)); rr = np.random.default_rng(seed).uniform(0, 1, (64, 64, 4))[iv % 64, iu % 64]; return e, fu, fv, rr
K = 5; u, v = (X+Y)*K, (X-Y)*K; u = u+.018*n2; v = v+.018*nz(1.4, 8, seed=16); iu, iv = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = u-iu, v-iv; e = np.minimum(np.minimum(fu, 1-fu), np.minimum(fv, 1-fv)); a_ = (iu+iv) % (2*K); b_ = (iu-iv) % (2*K); rr = np.random.default_rng(17).uniform(0, 1, (2*K, 2*K, 4))[b_, a_]
body = ss(.03, .16, e); h = .16+.62*body*(.75+.25*rr[..., 0])+.12*np.sqrt(np.clip(e, 0, .5)*2)+.05*n1*body+.05*n2*body+.035*n3*body+.10*((fu-.5)*(rr[..., 1]-.5)+(fv-.5)*(rr[..., 2]-.5))*body; st = np.clip(nz(1.4, 2, seed=18, ay=.12)*.5+.5, 0, 1)
al = mix(lin('5c5b55'), lin('8f8c82'), np.clip(.3+.55*rr[..., 3]+.10*n1+.10*n3, 0, 1)); al = mix(al, lin('2f3029'), st*.45); al = mix(al, lin('2a2c20'), 1-body); mo = ss(.25, 1.2, .8*nz(1.7, 2, seed=19)+.9*(1-ss(.02, .22, e))+.25*n3); al = mix(al, mix(lin('28310f'), lin('4f5a20'), np.clip(.5+.3*n3, 0, 1)), mo*.85); put('wall', al, h+.06*mo, 11, .86+.08*mo, 2.4)
# 4 stained concrete
st = np.clip(nz(1.5, 2, seed=20, ay=.10)*.5+.4, 0, 1); d, e, i, r = vor(5000, 21); pit = np.exp(-(d/.22)**2)*(r[..., 0] > .86); h = .6+.03*n1+.03*n3-.35*pit; al = mix(lin('8d8b83'), lin('b5b2a8'), np.clip(.5+.22*n1+.12*n3, 0, 1)); al = mix(al, lin('5a584c'), np.clip(st*.45+.10*n2, 0, .55)); al = mix(al, lin('39392e'), pit*.7); put('concrete', al, h, 4, .85+0*h, 3.)
# 5 dark weathered boards (run along v)
nb = 8; bi = np.floor(X*nb).astype(int); fx = X*nb-bi; rb = np.random.default_rng(22).uniform(0, 1, (nb, 4))[bi % nb]; gr = nz(1.0, 6, seed=23, ay=.035); g2 = nz(.8, 40, seed=24, ay=.03); gap = np.minimum(fx, 1-fx); h = .55+.05*(rb[..., 0]-.5)+.09*gr+.05*g2-.6*np.exp(-(gap/.022)**2); al = mix(lin('2b1e16'), lin('5d4434'), np.clip(.45+.22*gr+.14*g2+.4*(rb[..., 1]-.5), 0, 1)); al = mix(al, lin('0f0a08'), np.exp(-(gap/.03)**2)); put('timber', al, h, 6, .72+.06*g2, 1.6)
# 6 cedar bark: long shaggy strips
c1 = nz(1.1, 4, seed=25, ay=.05); wv = warp(c1, .012*nz(2., 1, 8, seed=26), 0*X); rd = 1-np.abs(wv)*.8; h = .5+.28*np.clip(rd, -1, 1)+.08*nz(.7, 40, seed=27, ay=.06); al = mix(lin('33241c'), lin('75584a'), np.clip(h*1.1-.1+.1*n1, 0, 1)); put('cedar', mix(al, lin('6b6a55'), ss(.8, 2, n1)*.5), h, 9, .92+0*h, 1.2)
# 7 maple bark
d, e, i, r = vor(500, 28); fis = nz(1.3, 5, seed=29, ay=.25); h = .5+.12*fis+.10*n2+.06*n3-.2*ss(.6, 1.6, -fis); al = mix(lin('3b332c'), lin('7d7264'), np.clip(.5+.25*fis+.12*n3, 0, 1)); al = mix(al, lin('9aa38a'), ss(.7, 1.3, nz(1.3, 5, seed=30))*.55); put('bark', al, h, 7, .9+0*h, 1.)
# 8 lime plaster / birch
h = .6+.05*n1+.03*n3; ln = np.exp(-(np.clip(nz(1., 5, seed=31, ax=.2)-1.9, -9, 0)/.12)**2); al = mix(lin('cfc6b4'), lin('e6dfd0'), np.clip(.5+.25*n1, 0, 1)); put('plaster', mix(al, lin('6a5a4c'), np.clip(nz(1.8, 1, seed=32)*.22-.12, 0, .4)), h, 2, .9+0*h, 2.)
# 9 fired clay
put('tile', mix(lin('2c3036'), lin('5a6069'), np.clip(.45+.2*n1+.12*n2+.08*n3, 0, 1)), .6+.04*n1+.03*n3, 3, np.clip(.42+.10*n1, .25, .8), 1.)
# 10 wet gravel shoulder
d, e, i, r = vor(1600, 33); d2, e2, _, r2 = vor(7000, 34); s1 = np.clip(1-d*1.25, 0, 1)**.5*(r[..., 0] > .35); s2 = np.clip(1-d2*1.2, 0, 1)**.5; h = np.maximum(s1*.9*(.6+.4*r[..., 1]), s2*.45)+.05*n1; al = np.where((s1*.9*(.6+.4*r[..., 1]) > s2*.45)[..., None], mix(lin('4c4a46'), lin('9a948a'), r[..., 2]), mix(lin('3c3730'), lin('6e665a'), r2[..., 2])); put('gravel', mix(lin('2a241d'), al, ss(.05, .3, h)), h, 8, .84+0*h, 1.4)
# 11 granite setts of the quay, half bond
ny = 6; nx = 3; iy = np.floor(Y*ny).astype(int); xx = X*nx+(iy % 2)*.5; ix = np.floor(xx).astype(int) % nx; fx = (xx % 1)/nx*ny; fy = Y*ny-iy; fxm = np.minimum(fx, ny/nx-fx); e = np.minimum(fxm, np.minimum(fy, 1-fy))+.006*n2; rr = np.random.default_rng(35).uniform(0, 1, (ny, nx, 4))[iy, ix]; bd = ss(.012, .05, e); d, _, _, r = vor(16000, 36); h = .2+.6*bd+.04*n1+.03*n3+.04*(rr[..., 0]-.5); al = mix(lin('66645f'), lin('95918a'), np.clip(.2+.6*rr[..., 1]+.14*n1, 0, 1)); al = al*(.86+.28*r[..., :1]); al = mix(lin('24251c'), al, bd); put('paving', mix(al, lin('46502a'), (1-bd)*ss(-.3, .8, n1)*.8), h, 6, np.clip(.62+.12*n1, .3, .9), 1.8)
# 12 painted metal with rust
ru = ss(1.35, 2.1, nz(1.4, 4, seed=37)+.3*n3); sk = ss(1.2, 2.4, nz(1.3, 3, seed=38, ay=.06)); al = np.ones((N, N, 3))*.80*(.95+.05*n1[..., None]); al = mix(al, lin('8a6a4c'), sk*.5); put('metal', mix(al, lin('5a2d17'), ru), .6+.01*n1-.05*ru, 2, np.clip(.36+.5*ru+.12*sk+.05*n1, .2, 1), 1.)
# 13 vermilion lacquer on timber
cr = ss(1.5, 2.3, nz(1.2, 6, seed=39, ay=.2)); al = mix(lin('a32414'), lin('c93a1f'), np.clip(.5+.2*n1+.15*nz(1., 8, seed=40, ay=.05), 0, 1)); put('red', mix(al, lin('4a2a20'), cr*.8), .6+.03*nz(1., 8, seed=40, ay=.05)-.06*cr, 3, np.clip(.42+.35*cr+.06*n1, .2, 1), 1.6)
# 14 cypress-bark thatch: overlapping courses
nr = 12; fy = (Y*nr+.10*nz(1.4, 3, 40, seed=41)) % 1; fib = nz(.8, 20, seed=42, ay=.12); h = .25+.55*fy+.10*fib; al = mix(lin('33291f'), lin('78634c'), np.clip(.35+.35*fy+.16*fib, 0, 1)); mo = ss(.3, 1.3, n1+.4*n2); put('thatch', mix(al, lin('55622a'), mo*.75), h, 8, .93+0*h, 1.6)
# 15 washi paper
fb = nz(.9, 10, seed=43, ax=.5); put('paper', mix(lin('e8dcc0'), lin('fff6e2'), np.clip(.5+.2*fb+.1*n1, 0, 1)), .6+.02*fb, 1, .85+0*fb, 1.)
# 16 dry field stone: rounded irregular boulders, dark deep joints, moss in them
def cells2(n, seed, jx=.9):
    d, e, i, r = vor(n, seed, jit=jx); return d, e, i, r
wx, wy = .018*nz(1.6, 3, seed=50), .018*nz(1.6, 3, seed=51); d, e, i, r = vor(64, 52, jit=.85); d, e = warp(d, wx, wy), warp(e, wx, wy); r = np.stack([warp(r[..., k], wx, wy) for k in range(4)], -1); bd = ss(.03, .30, e); h = .10+.66*np.sqrt(np.clip(bd, 0, 1))*(.72+.28*r[..., 0])+.05*n1*bd+.045*n2*bd+.03*n3*bd; al = mix(lin('55524b'), lin('9b958a'), np.clip(.15+.75*r[..., 3]+.10*n1+.10*n3, 0, 1)); al = mix(al, lin('7d6a55'), (r[..., 1] > .72)*.55); al = mix(al, lin('6a7266'), (r[..., 2] > .78)*.5); al = mix(al, lin('1c1c16'), 1-ss(.0, .16, e)); mo = ss(.35, 1.3, .8*nz(1.7, 2, seed=53)+.9*(1-ss(.02, .30, e))+.25*n3); put('field', mix(al, mix(lin('2c3614'), lin('58652a'), np.clip(.5+.3*n3, 0, 1)), mo*.8), h, 12, .88+0*h, 2.6)
# 17 board-formed concrete panels: lifts, tie holes, weep pipes, long black runs
ly = 5; fy = Y*ly % 1; px = X*2 % 1; tie = np.minimum.reduce([np.hypot((X*4 % 1-.5)/4, (Y*ly % 1-.5)/ly)]); board = nz(1.2, 4, seed=54, ax=.05); h = .6+.02*n1+.02*n3+.03*board-.18*np.exp(-(np.minimum(fy, 1-fy)/.03)**2)-.25*np.exp(-(np.minimum(px, 1-px)/.010)**2)-.35*(tie < .010); st = np.clip(nz(1.4, 2, seed=55, ay=.05)*.55+.35, 0, 1); al = mix(lin('7f7c73'), lin('a9a598'), np.clip(.5+.2*n1+.1*n3+.08*board, 0, 1)); al = mix(al, lin('2f2e28'), np.clip(st*.75, 0, .8)); al = mix(al, lin('6e7a4a'), ss(.7, 1.6, nz(1.8, 1, seed=56))*.6); put('panel', mix(al, lin('1d1c18'), (tie < .009)*.9), h, 7, .84+0*h, 4.)
# 18 river cobbles
d, e, i, r = vor(420, 57); d2, _, _, r2 = vor(3600, 58); s1 = np.clip(1-(d*1.18)**2, 0, 1)**.5*(r[..., 0] > .25); s2 = np.clip(1-(d2*1.15)**2, 0, 1)**.5*.45; top = s1*(.6+.4*r[..., 1]); h = np.maximum(top, s2)+.03*n1; al = np.where((top > s2)[..., None], mix(lin('45443f'), lin('a09a8e'), r[..., 2]), mix(lin('34322c'), lin('726c60'), r2[..., 2])); al = mix(al, lin('6b5a45'), (r[..., 3] > .8)*.5*(top > s2)); put('cobble', mix(lin('17150f'), al, ss(.05, .4, h)), h, 9, .75+0*h, 1.8)
# 19 namako wall: dark square tiles set diagonally in fat white plaster joints
u, v = (X+Y)*4, (X-Y)*4; fu, fv = u % 1, v % 1; e = np.minimum(np.minimum(fu, 1-fu), np.minimum(fv, 1-fv)); jn = 1-ss(.055, .10, e+.004*n2); a_ = np.floor(u).astype(int) % 8; b_ = np.floor(v).astype(int) % 8; rr = np.random.default_rng(59).uniform(0, 1, (8, 8))[b_, a_]; h = .35+.5*np.sqrt(np.clip(1-(e/.10)**2, 0, 1))+.02*n3; al = mix(lin('2b2f35'), lin('4a5058'), np.clip(rr+.15*n1, 0, 1)); put('namako', mix(al, lin('ddd6c6'), jn), h, 6, np.where(jn > .5, .9, .45), 1.6)
# ---- photo scans (CC0, credits in public/assets/maps/akagane/CREDITS.md) take over where a scan beats the maths
def scan(name, src, gain, sat, nk, rmul=1., tint=(1, 1, 1), h=None):
    g = lambda k: np.asarray(Image.open(D+f'/src/{src}_{k}.webp').convert('RGB')).astype(np.float32)/255; a = g('d'); a = np.where(a < .04045, a/12.92, ((a+.055)/1.055)**2.4); m = a.mean(-1, keepdims=True); a = np.clip((m+(a-m)*sat)*gain*np.array(tint), 0, 1); n = g('n'); q = g('m'); nx, ny = (n[..., 0]*2-1)*nk, (n[..., 1]*2-1)*nk; l = np.sqrt(1+nx**2+ny**2); SCAN[name] = (a, q[..., 2], nx/l, ny/l, q[..., 0]*(1-.0), np.clip(q[..., 1]*rmul, 0, 1))
SCAN = {}
scan('soil', 'soil', .62, .85, 1.3); scan('moss', 'moss', .80, .72, 1.3, tint=(1.15, 1., .8)); scan('rock', 'rock', .95, .8, 1.3); scan('cedar', 'cedar', 1.9, .85, 1.6, tint=(1.05, .95, .88)); scan('bark', 'bark', 1.9, .55, 1.6); scan('field', 'field', .80, .7, 1.4); scan('gravel', 'gravel', .62, .6, 1.2); put('bark2', np.full((N, N, 3), .5), n1*0+.5, 1, n1*0+.9, 1.8); put('floor', np.full((N, N, 3), .5), n1*0+.5, 1, n1*0+.9, 3.); scan('bark2', 'bark2', .62, .5, 1.5); scan('floor', 'floor', .55, .75, 1.3)
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x*12.92, 1.055*x**(1/2.4)-.055)
def webp(a, name, q): Image.fromarray(a).save(W+name+'.png'); subprocess.run(['cwebp', '-quiet', '-q', str(q), '-alpha_q', '90' if name in ('leaf_c', 'litter_c') else '40', '-m', '4', '-exact', W+name+'.png', '-o', OUT+name+'.webp'], check=True); print(name, a.shape, os.path.getsize(OUT+name+'.webp')/1e6)
if 'leaves' not in sys.argv:
    A = np.zeros((N*6, N*4, 4), np.uint8); B = np.zeros_like(A)
    for k, (name, al, h, st, ro, size) in enumerate(LAY):
        y, x = divmod(k, 4); h = np.clip(h, 0, 1); s = slice(y*N, y*N+N), slice(x*N, x*N+N); hs = h*st; gx = (np.roll(hs, -1, 1)-np.roll(hs, 1, 1))*.5*6; gy = (np.roll(hs, -1, 0)-np.roll(hs, 1, 0))*.5*6; l = np.sqrt(1+gx**2+gy**2); ao = np.clip(1-2.2*np.clip(blur(h, 5)-h, 0, 1)-1.4*np.clip(blur(h, 18)-h, 0, 1), .15, 1)
        A[s] = np.dstack([srgb(al)*255, h*255]).astype(np.uint8); B[s] = np.dstack([127.5-127.5*gx/l, 127.5+127.5*gy/l, ao*255, np.clip(ro, 0, 1)*255]).astype(np.uint8)
        if name in SCAN: al, h, nx, ny, ao, ro = SCAN[name]; A[s] = np.dstack([srgb(al)*255, h*255]).astype(np.uint8); B[s] = np.dstack([127.5+127.5*nx, 127.5+127.5*ny, ao*255, ro*255]).astype(np.uint8)
    B[N*5:, N*2:] = 128; webp(A, 'surf_c', 50); webp(B, 'surf_n', 36); Image.fromarray(A[..., :3]).resize((1600, 2400)).save(W+'surf_prev.jpg')
# leaf atlas 4x4 cells + two litter tiles
NM = ['maple0', 'maple1', 'maple2', 'gold0', 'sugi0', 'sugi1', 'pine0', 'gold1', 'grass', 'susuki', 'fern', 'sasa', 'scat0', 'scat1', 'single', 'scat2', 'litterA', 'litterB']; im = lambda n, k: np.asarray(Image.open(W+f'leaf_{n}_{k}.png').convert('RGBA'))
def bleed(c, a):
    """push-pull: fill colour under transparent texels so mips stay clean"""
    c = c.astype(np.float32); w = (a > 8).astype(np.float32)[..., None]; P = [(c*w, w)]
    while P[-1][0].shape[0] > 1: q, k = P[-1]; m = q.shape[0]//2; f = lambda v: v.reshape(m, 2, m, 2, -1).sum((1, 3)); P.append((f(q), f(k)))
    out = P[-1][0]/np.maximum(P[-1][1], 1e-6)
    for q, k in P[-2::-1]: up = out.repeat(2, 0).repeat(2, 1); out = np.where(k > 0, q/np.maximum(k, 1e-6), up)
    return out
A = np.zeros((N*4, N*4, 4), np.uint8); B = np.zeros_like(A); LC = np.zeros((N, N*2, 4), np.uint8); LN = np.zeros_like(LC)
for k, n in enumerate(NM):
    c, nn, ao = im(n, 'c'), im(n, 'n'), im(n, 'a'); a = c[..., 3]; full = bleed(np.dstack([c[..., :3], nn[..., :3], ao[..., :1]]), a); C_ = np.dstack([full[..., :3], a]).astype(np.uint8); N_ = np.dstack([full[..., 3:6], full[..., 6]]).astype(np.uint8)
    if k < 16: y, x = divmod(k, 4); A[y*N:y*N+N, x*N:x*N+N] = C_; B[y*N:y*N+N, x*N:x*N+N] = N_
    else: LC[:, (k-16)*N:(k-15)*N] = C_; LN[:, (k-16)*N:(k-15)*N] = N_
webp(A, 'leaf_c', 86); webp(B, 'leaf_n', 58); webp(LC, 'litter_c', 84); webp(LN, 'litter_n', 74)
