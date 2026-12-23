"""Stage: 16 tileable PBR surfaces -> surf_albedo.webp / surf_nrm.webp (2 x 8 grid of 1024 px; nrm: RG normal, B roughness)."""
import numpy as np, os
from PIL import Image
OUT = os.environ.get('CITY_OUT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work/next/assets'); S = 1024; rng = np.random.default_rng(3)
fx = np.fft.fftfreq(S)*S; FR = np.hypot(*np.meshgrid(fx, fx)); Y, X = np.mgrid[0:S, 0:S]/S
def noise(lo, hi, p=1.6, aniso=None):
    F = np.fft.fft2(rng.standard_normal((S, S))); R = FR if aniso is None else np.hypot(fx[None]*aniso[0], fx[:, None]*aniso[1])
    A = np.where((R >= lo) & (R <= hi), 1/np.maximum(R, 1)**p, 0); n = np.fft.ifft2(F*A).real; n -= n.mean(); return n/n.std()
ss = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
def tiles(nx, ny, gap, bev, off=0., W=1.):
    """returns (edge mask 0 grout..1 tile, id noise) for a running-bond grid; gap in fractions of the texture"""
    v = Y*ny; r = np.floor(v); u = X*nx+off*(r % 2); c = np.floor(u) % nx; du = np.minimum(u % 1, 1-u % 1)/nx; dv = np.minimum(v % 1, 1-v % 1)/ny
    d = np.minimum(du, dv); T = rng.random((ny, nx)); return ss(gap, gap+bev, d), T[r.astype(int), c.astype(int)], u % 1, v % 1
def save(i, col, h, rough, strength):
    gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*S/2*strength; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*S/2*strength
    n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    A[(i//2)*S:(i//2+1)*S, (i % 2)*S:(i % 2+1)*S] = np.clip(col, 0, 1)*255; m = np.stack([n[..., 0]*.5+.5, n[..., 1]*.5+.5, np.broadcast_to(np.clip(rough, .02, 1), (S, S))], -1)
    B[(i//2)*S:(i//2+1)*S, (i % 2)*S:(i % 2+1)*S] = m*255
A = np.zeros((8*S, 2*S, 3), np.uint8); B = np.zeros_like(A)
g = lambda v, c=(1, 1, 1): v[..., None]*np.array(c)
fine, med, big = noise(40, 400, .7), noise(8, 80, 1.2), noise(1, 10, 1.4); streak = noise(1, 200, 1.1, (1, 14)); streak = streak*.55
# 0 board-marked concrete
bw = 10; v = Y*bw; seam = ss(.0, .05, np.minimum(v % 1, 1-v % 1)); bid = rng.random(bw)[np.floor(v).astype(int)]; grain = noise(4, 300, .9, (9, 1))
hole = np.ones((S, S))
for cx in (.17, .5, .83):
    for cy in (.2, .7): hole = np.minimum(hole, ss(.009, .012, np.hypot(X-cx, Y-cy)))
col = .5+.05*med+.05*big-.05*np.clip(streak, 0, 3)+.05*(bid-.5)+.02*fine; col *= (.75+.25*seam)*(.35+.65*hole); save(0, g(col, (1, .98, .95)), .0012*grain+.004*seam+.003*bid+.02*hole+.0008*fine, .72+.06*med, 1.2)
# 1 plaster
cr = np.abs(noise(2, 30, 1.3)); crack = ss(.0, .03, cr); col = .66+.03*med+.06*big-.09*np.clip(streak, 0, 3)+.01*fine; col *= .86+.14*crack; save(1, g(col, (1, .985, .95)), .0016*med+.0008*fine+.002*crack, .75+.05*big, 1.4)
# 2 mosaic tile 20 x 40
t, r, u, w = tiles(20, 40, .0016, .002, .5); d = .55+.45*t; col = (.70+.10*(r-.5)-.05*np.clip(streak, 0, 3)+.03*big)*(.45+.55*t); save(2, g(col, (.97, 1, .99)), .003*t+.0009*r*u+.0004*med, .20+.55*(1-t)+.05*med+.10*r, 1.5)
# 3 brick tile 8 x 24
t, r, u, w = tiles(8, 26, .0018, .0028, .5); c = np.stack([.36+.16*r+.03*med, .20+.09*r+.02*med, .15+.06*r+.02*med], -1); col = c*t[..., None]+g(.33+.04*fine, (1, .97, .92))*(1-t)[..., None]; col *= (1-.10*np.clip(streak, 0, 3))[..., None]; save(3, col, .004*t+.0008*fine+.001*med, .55+.25*(1-t), 1.4)
# 4 corrugated sheet (vertical ribs)
k = 22; p = .5+.5*np.cos(X*k*2*np.pi); rib = ss(.25, .75, p); rust = ss(1.0, 2.2, med+.8*big+.5*streak); base = .52+.03*big-.06*np.clip(streak, 0, 3); col = g(base, (.97, 1, 1.02))*(1-rust[..., None])+g(.26+.05*fine, (1.25, .72, .42))*rust[..., None]; lap = ss(0, .006, np.minimum(Y % .5, .5-Y % .5)); col *= (.7+.3*lap)[..., None]; save(4, col, .012*rib+.002*lap, .36+.4*rust+.04*med, .9)
# 5 roller shutter (horizontal slats)
k = 26; f = (Y*k) % 1; prof = np.sqrt(np.clip(1-(2*f-1)**2, 0, 1)); col = .56+.03*big+.02*med-.08*np.clip(streak, 0, 3); col = col*(.45+.55*ss(.1, .5, prof)); dent = noise(2, 12, 1.5); save(5, g(col, (.98, 1, 1)), .012*prof+.0025*dent, .34+.05*med+.2*(1-prof), .9)
# 6 painted panel 2 x 2 with seams + bolts
t, r, u, w = tiles(2, 2, .0022, .002); col = (.62+.03*(r-.5)+.02*big-.05*np.clip(streak, 0, 3))*(.25+.75*t); bolt = np.ones((S, S))
for a in (.03, .47, .53, .97):
    for b in (.03, .25, .47, .53, .75, .97): bolt = np.minimum(bolt, ss(.004, .006, np.hypot(X-a, Y-b)))
save(6, g(col*(.7+.3*bolt)), .004*t-.003*bolt+.0006*dent, .30+.05*med+.05*fine*.3, 1)
# 7 polished stone slabs 2 x 3
t, r, u, w = tiles(2, 3, .0014, .0012, .5); sp = noise(60, 420, .3); vein = np.exp(-np.abs(noise(1, 24, 1.3))*9); col = (.30+.05*(r-.5)+.045*sp+.10*vein)*(.4+.6*t); save(7, g(col, (1, .99, .98)), .003*t, .13+.03*sp+.4*(1-t), 1)
# 8 roof
st = ss(0, .004, np.minimum(X % .25, .25-X % .25)); col = .20+.03*med+.05*big+.04*sp; pud = ss(.3, 1.2, big); col = col*(1-.45*pud)*(.7+.3*st); save(8, g(col, (.96, 1, 1.02)), .002*sp*(1-pud)+.002*st, .85-.78*pud, 1)
# 9 pavers 10 x 10 (30 cm) with bond
t, r, u, w = tiles(10, 10, .0016, .003); wet = ss(.1, 1.4, big+.4*med); tone = np.where(r > .82, .26, np.where(r > .5, .44, .38)); col = (tone+.05*(r-.5)+.03*sp+.02*med)*(.35+.65*t)*(1-.35*wet); save(9, g(col, (1, .985, .96)), .0035*t+.0012*r*u+.0004*sp, .52-.40*wet+.2*(1-t)*(1-wet), 1.2)
# 10 kerb granite
col = .50+.06*sp+.03*med; save(10, g(col), .0015*sp, .5+.05*med, 1)
# 11 chipped paint / rust
chip = ss(.9, 1.0, med*.7+big*.5+fine*.12); col = g(.62+.03*big-.07*np.clip(streak, 0, 3))*(1-chip[..., None])+g(.24+.06*fine, (1.3, .7, .4))*chip[..., None]; save(11, col, .0022*(1-chip)+.001*fine*chip, .33+.5*chip, 1.3)
# 12 grating
k = 16; gr = np.maximum(ss(.3, .4, np.abs((X*k) % 1-.5)), ss(.3, .4, np.abs((Y*k) % 1-.5))); col = .05+.33*gr; save(12, g(col), .01*gr, .5, .8)
# 13 timber slats
k = 12; f = (X*k) % 1; gap = ss(.0, .06, np.minimum(f, 1-f)); bid = rng.random(k)[np.floor(X*k).astype(int)]; gn = noise(3, 400, .9, (1, 16)); c = np.stack([.34+.12*bid+.035*gn, .20+.07*bid+.022*gn, .115+.04*bid+.014*gn], -1); save(13, c*(.2+.8*gap)[..., None], .008*gap+.0006*gn, .55+.05*gn, 1)
# 14 tactile paving (yellow bars)
t, r, u, w = tiles(2, 2, .004, .004); bar = 1-ss(.26, .36, np.hypot(X*10 % 1-.5, Y*10 % 1-.5)); wear = ss(.6, 1.8, med+big); c = np.stack([.62-.2*wear, .43-.12*wear, .06+.05*wear], -1); save(14, c*(.35+.65*t)[..., None]*(1-.1*np.clip(streak, 0, 2))[..., None], .006*bar+.003*t, .45+.2*wear, 1.1)
# 15 leaves
h = np.zeros((S, S)); c = np.zeros((S, S, 3)); 
for i in range(2600):
    cx, cy = rng.random(2)*S; a = rng.random()*6.28; L = rng.uniform(22, 46); W = L*.42; R = int(L)+2; yy, xx = np.mgrid[-R:R, -R:R]; q = xx*np.cos(a)+yy*np.sin(a); w = -xx*np.sin(a)+yy*np.cos(a); m = (np.abs(w) < W*(1-(q/L)**2)*.6) & (np.abs(q) < L)
    iy, ix = (yy+int(cy)) % S, (xx+int(cx)) % S; z = i/2600; h[iy[m], ix[m]] = z+.12*(1-np.abs(w[m])/W); k = .25+.75*z; g0 = rng.uniform(.8, 1.2); c[iy[m], ix[m]] = np.array([.13*g0, .27*g0, .085])*k*(1+.5*(np.abs(w[m]) < 1.2))[:, None]
save(15, c, .03*h, .34+.1*(1-h), .8)
Image.fromarray(A).save(os.path.join(OUT, 'surf_albedo.webp'), quality=88, method=4); Image.fromarray(B).save(os.path.join(OUT, 'surf_nrm.webp'), quality=90, method=4)
Image.fromarray(A[::4, ::4]).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'surf_preview.png')); print('textures ok')
