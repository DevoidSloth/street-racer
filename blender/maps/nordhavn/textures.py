"""16 tileable surfaces -> surf_albedo.webp / surf_nrm.webp (2 x 8 sheet of 1024 px; nrm: RG normal, B roughness)"""
import numpy as np, os
from scipy.ndimage import gaussian_filter as gf
from PIL import Image
from net import OUT, WORK
S = 1024; rng = np.random.default_rng(5); fx = np.fft.fftfreq(S)*S; FR = np.hypot(*np.meshgrid(fx, fx)); Y, X = np.mgrid[0:S, 0:S]/S
def noise(lo, hi, p=1.6, aniso=None):
    W = np.fft.fft2(rng.standard_normal((S, S))); R = FR if aniso is None else np.hypot(fx[None]*aniso[0], fx[:, None]*aniso[1])
    n = np.fft.ifft2(W*np.where((R >= lo) & (R <= hi), 1/np.maximum(R, 1)**p, 0)).real; n -= n.mean(); return n/n.std()
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def tiles(nx, ny, gap, bev, off=0.):
    v = Y*ny; r = np.floor(v); u = X*nx+off*(r % 2); c = np.floor(u) % nx; du = np.minimum(u % 1, 1-u % 1)/nx; dv = np.minimum(v % 1, 1-v % 1)/ny; T = rng.random((ny, nx)); return ss(gap, gap+bev, np.minimum(du, dv)), T[r.astype(int), c.astype(int)], u % 1, v % 1
A = np.zeros((8*S, 2*S, 3), np.uint8); B = np.zeros_like(A)
def save(i, col, h, rough, k):
    h = .72*gf(h, 1.6, mode='wrap')+.10*h
    gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*S/2*k; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*S/2*k; n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); sl = (slice((i//2)*S, (i//2+1)*S), slice((i % 2)*S, (i % 2+1)*S))
    A[sl] = np.clip(col, 0, 1)*255; B[sl] = np.stack([n[..., 0]*.5+.5, n[..., 1]*.5+.5, np.broadcast_to(np.clip(rough, .02, 1), (S, S))], -1)*255
g = lambda v, c=(1, 1, 1): v[..., None]*np.array(c)
def vor(n, jit=.9):                                           # tileable worley: F1, F2, id
    P = rng.random((n, n, 2))*jit+(1-jit)/2; I = rng.random((n, n)); u, v = X*n, Y*n; iu, iv = u.astype(int), v.astype(int); f1 = np.full((S, S), 9.); f2 = f1.copy(); d_ = np.zeros((S, S))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            q = P[(iv+b) % n, (iu+a) % n]; d = np.hypot(iu+a+q[..., 0]-u, iv+b+q[..., 1]-v); m = d < f1; f2 = np.where(m, f1, np.minimum(f2, d)); d_ = np.where(m, I[(iv+b) % n, (iu+a) % n], d_); f1 = np.where(m, d, f1)
    return f1, f2, d_
fine, med, big = noise(60, 460, .5), noise(8, 80, 1.2), noise(1, 9, 1.4); streak = noise(1, 200, 1.1, (1, 14))*.55
# 0 snow: wind-packed ripples, fine grain
dune = noise(2, 26, 1.7, (.7, 1.5)); save(0, g(.90+.02*dune+.012*fine, (.985, .995, 1.01)), .0045*dune+.0011*med+.00055*fine, .62+.03*fine, 1.1)
# 1 lime plaster, hairline cracks, damp foot
cr = np.abs(noise(2, 30, 1.3)); ck = ss(0, .025, cr); pl = ss(1.35, 1.6, big*.8+med*.5); col = .80+.035*med+.05*big-.06*np.clip(streak, 0, 3)+.012*fine; col = col*(.86+.14*ck)*(1-.22*pl); save(1, g(col, (1, .985, .95)), .0022*med+.0009*fine+.002*ck-.004*pl, .78+.04*big, 1.4)
# 2 painted vertical boards with cover strips
k = 9; f = (X*k) % 1; bi = np.floor(X*k).astype(int); bid = rng.random(k)[bi]; strip = ss(.40, .36, np.abs(f-.5)*0+np.abs(f-.0)*0+np.minimum(f, 1-f)*4); gn = noise(3, 420, .9, (1, 12)); wear = ss(1.2, 2.1, gn*.7+med*.7); col = (.80+.09*(bid-.5)+.028*gn-.03*np.clip(streak, 0, 3))*(1-.25*wear); edge = ss(0, .02, np.abs(np.minimum(f, 1-f)-.095)); save(2, g(col*(.55+.45*edge), (1, .985, .96)), .011*strip+.0009*gn, .58+.05*gn+.15*wear, 1.1)
# 3 hand-made brick
t, r, u, w = tiles(6, 20, .0024, .004, .5); c = np.stack([.62+.22*r+.04*med, .50+.14*r+.03*med, .44+.10*r+.03*med], -1); col = c*t[..., None]+g(.62+.05*fine, (1, .97, .92))*(1-t)[..., None]*.8; save(3, col*(1-.08*np.clip(streak, 0, 3))[..., None], .0055*t+.0010*fine*t+.0016*med, .74+.12*(1-t), 1.3)
# 4 rough granite masonry
t, r, u, w = tiles(4, 8, .003, .012, .5); col = (.50+.14*(r-.5)+.05*med+.04*fine)*(.42+.58*t); save(4, g(col, (1, .99, .97)), .014*t+.0045*med*t+.0016*fine, .72+.05*fine, 1.1)
# 5 clay pantiles
nx, ny = 10, 8; fu = (X*nx) % 1; fv = (Y*ny) % 1; wave = .5-.5*np.cos(fu*2*np.pi); T = rng.random((ny, nx))[np.floor(Y*ny).astype(int), np.floor(X*nx).astype(int)]; col = (.55+.25*(T-.5)+.04*med)*(.45+.55*ss(0, .12, 1-fv))*(.6+.4*wave); save(5, g(col, (1, .62, .46)), .022*wave+.010*fv, .7, .9)
# 6 verdigris copper, standing seams
k = 6; f = (X*k) % 1; seam = ss(.07, .02, np.minimum(f, 1-f)); lap = ss(0, .006, np.minimum(Y % .5, .5-Y % .5)); v = .5+.10*med+.12*big+.16*np.clip(streak, -2, 2); c = np.stack([.20+.12*v, .42+.22*v, .36+.20*v], -1); br = ss(1.4, 2.4, streak*1.1+med*.6)[..., None]; save(6, (c*(1-br)+np.array([.22, .15, .09])*br)*(.65+.35*lap)[..., None], .010*seam+.0012*med+.003*lap, .52+.06*med, 1.2)
# 7 tarred timber wall boards (dark)
k = 7; f = (X*k) % 1; gap = ss(0, .05, np.minimum(f, 1-f)); bid = rng.random(k)[np.floor(X*k).astype(int)]; gn = noise(3, 420, .85, (1, 14)); c = np.stack([.30+.10*bid+.05*gn, .20+.06*bid+.035*gn, .13+.04*bid+.022*gn], -1); save(7, c*(.2+.8*gap)[..., None], .010*gap+.0014*gn, .52+.07*gn, 1.1)
# 8 scale shingles (stave church)
ny, nx = 12, 12; v = Y*ny; r = np.floor(v); u_ = X*nx+.5*(r % 2); f = u_ % 1; q = v % 1; tip = q-(.55+.42*np.sqrt(np.clip(1-(2*f-1)**2, 0, 1))); T = rng.random((ny, nx))[r.astype(int), (np.floor(u_) % nx).astype(int)]; sh = ss(.0, -.06, tip); gn = noise(3, 420, .9, (1, 10)); col = (.34+.16*(T-.5)+.03*gn)*(.30+.70*sh)*(.6+.4*ss(0, .06, np.minimum(f, 1-f))); save(8, g(col, (1, .78, .60)), .014*q*sh+.0012*gn, .6, 1.2)
# 9 round cobbles with snow in the joints
f1, f2, i_ = vor(12); d = ss(.03, .34, f2-f1); sn = 1-ss(.10, .30, f2-f1+.05*med); col = (.36+.16*(i_-.5)+.03*fine)[..., None]*np.array([1, .98, .95])*(.6+.4*d)[..., None]*(1-sn[..., None])+.86*sn[..., None]; save(9, col, .016*d+.0014*fine, .55+.2*sn, 1.2)
# 10 dressed granite
save(10, g(.56+.05*fine+.03*med+.03*big), .0016*fine+.0012*med, .6+.05*fine, 1.1)
# 11 painted iron
ch = ss(1.5, 1.7, med*.8+big*.4+fine*.1); col = g(.72+.03*big+.02*med)*(1-ch[..., None])+g(.30+.05*fine, (1.3, .72, .4))*ch[..., None]; save(11, col, .0012*med*(1-ch)-.001*ch, .38+.4*ch, 1.2)
# 12 woven canvas
wv = np.sin(X*S*.5*np.pi/2)*np.sin(Y*S*.5*np.pi/2); save(12, g(.80+.03*wv+.03*big), .0006*wv+.003*noise(2, 14, 1.6), .85, 1.1)
# 13 weathered horizontal boards
k = 8; f = (Y*k) % 1; gap = ss(0, .05, np.minimum(f, 1-f)); bid = rng.random(k)[np.floor(Y*k).astype(int)]; gn = noise(3, 420, .85, (14, 1)); c = np.stack([.50+.14*bid+.05*gn, .39+.10*bid+.04*gn, .28+.07*bid+.03*gn], -1); save(13, c*(.25+.75*gap)[..., None], .008*gap+.0013*gn, .68+.05*gn, 1.1)
# 14 fir needles dusted with snow
h = np.zeros((S, S)); c = np.zeros((S, S, 3))
for i in range(5200):
    cx, cy = rng.random(2)*S; a = rng.normal(1.57, .7); L = rng.uniform(16, 34); W_ = 2.4; R_ = int(L)+2; yy, xx = np.mgrid[-R_:R_, -R_:R_]; q = xx*np.cos(a)+yy*np.sin(a); w = -xx*np.sin(a)+yy*np.cos(a); m = (np.abs(w) < W_*(1-(q/L)**2)) & (np.abs(q) < L); iy, ix = (yy+int(cy)) % S, (xx+int(cx)) % S; z = i/5200; h[iy[m], ix[m]] = z; g0 = rng.uniform(.7, 1.3); c[iy[m], ix[m]] = (np.array([.10, .20, .12])*g0*(.3+.8*z) if rng.random() > .20 else np.array([.80, .84, .88])*(.6+.4*z))
save(14, c, .02*h, .6, .9)
# 15 birch bark
gn = noise(2, 300, .9, (5, 1)); ln = ss(1.25, 1.7, noise(6, 200, .7, (1, 9))); col = g(.80+.03*gn, (1, .97, .92))*(1-ln[..., None])+.10*ln[..., None]; save(15, col, .001*gn-.003*ln, .6, 1)
Image.fromarray(A).save(OUT+'surf_albedo.webp', quality=86, method=4); Image.fromarray(B).save(OUT+'surf_nrm.webp', quality=88, method=4); Image.fromarray(A[::4, ::4]).save(WORK+'surf_preview.png'); Image.fromarray(B[::4, ::4]).save(WORK+'nrm_preview.png'); print('textures', os.path.getsize(OUT+'surf_albedo.webp')>>10, os.path.getsize(OUT+'surf_nrm.webp')>>10)
