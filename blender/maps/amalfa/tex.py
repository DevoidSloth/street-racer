"""Stage T (CPU): 16 tileable 1024 px surfaces -> public surf_a.webp (albedo srgb) + surf_n.webp (normal xy, roughness, ao in alpha)"""
import numpy as np, cv2, sys, os
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter as gf, map_coordinates
n = 1024; OUT = os.path.dirname(os.path.abspath(__file__))+'/../../../public/assets/maps/amalfa/'; WORK = os.path.dirname(os.path.abspath(__file__))+'/work/'
yy, xx = np.mgrid[0:n, 0:n]/n; G = lambda a, s: gf(a, s, mode='wrap'); L2 = lambda c: (np.array(c, float)/255)
def hx(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)])/255.
def fbm(beta, seed, lo=1, hi=512, an=(1, 1)):
    r = np.random.default_rng(seed); fy = np.fft.fftfreq(n)[:, None]*n*an[1]; fx = np.fft.rfftfreq(n)[None]*n*an[0]; k = np.hypot(fx, fy); k[0, 0] = 1; a = k**(-beta/2); a[(k < lo) | (k > hi)] = 0; v = np.fft.irfft2(a*np.exp(2j*np.pi*r.random(a.shape)), (n, n)); return v/v.std()
def st(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def vor(m, seed, asp=1., jit=.42, warp=.0):
    """periodic voronoi on an m x m jittered grid: F1, F2-F1 edge distance, cell id, offset"""
    r = np.random.default_rng(seed); my = int(m*asp); gx, gy = np.meshgrid(np.arange(m), np.arange(my)); p = np.stack([((gx+.5*(gy % 2)+.5+r.uniform(-jit, jit, gx.shape))/m).ravel() % 1, ((gy+.5+r.uniform(-jit, jit, gx.shape))/my).ravel() % 1*1.], 1); q = np.stack([(xx+warp*fbm(3.5, seed+5)/m) % 1, (yy+warp*fbm(3.5, seed+6)/m) % 1], -1).reshape(-1, 2)
    s = np.array([1., asp]); t = cKDTree(p*s % s, boxsize=s); d, i = t.query(q*s, k=2, workers=3); return (d[:, 0]*m).reshape(n, n), ((d[:, 1]-d[:, 0])*m).reshape(n, n), i[:, 0].reshape(n, n), r
def mixc(a, b, t): return a*(1-t[..., None])+b*t[..., None]
def layer(h, alb, rough, k=1., ao=1.):
    """height in pixels -> normal; cavity ao from two blurs"""
    gx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*.5*k; gy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*.5*k; l = np.sqrt(gx*gx+gy*gy+1); A = np.clip(1-ao*(np.clip(G(h, 6)-h, 0, None)*.09+np.clip(G(h, 22)-h, 0, None)*.05), .15, 1)
    N = np.stack([-gx/l*.5+.5, gy/l*.5+.5, np.broadcast_to(rough, h.shape), A], -1); return np.clip(np.broadcast_to(alb, (n, n, 3)), 0, 1), np.clip(N, 0, 1)
F1, F2, F3 = fbm(2.0, 1), fbm(3.0, 2), fbm(1.2, 3, 30); W = np.ones(3)
def stucco():
    tr = fbm(3.2, 11, 3, 200, (1, 1.8)); h = tr*1.3+fbm(1.6, 12, 40)*.55; a = .86+.035*fbm(3, 13)+.02*F3; a -= .05*st(.8, 2.2, -h*.5); return layer(h, a[..., None]*np.array([1., .985, .96]), .86+.05*F1*.3, .9)
def stucco2():
    h0 = fbm(2.6, 21, 2)*1.2+F3*.4; m = fbm(2.6, 22, 2, 200); peel = st(1.75, 1.83, m); rim = st(1.55, 1.75, m)*(1-peel); a = np.repeat((.85+.04*fbm(3, 23)+.02*F3)[..., None], 3, 2)*np.array([1, .98, .95]); under = np.array([.70, .62, .52])*(1+.12*F1[..., None]); a = mixc(a, under, peel); a = mixc(a, a*.88, rim); d1, e, _, _ = vor(5, 24, warp=1.4); cr = st(.035, .0, e)*st(.6, 1.4, fbm(3, 25)); a = mixc(a, a*.62, cr*.5); return layer(h0-peel*5-cr*3, a, .88, .8)
def tiles():
    nc, nr = 8, 5; u = xx*nc; c = np.floor(u); r = np.random.default_rng(31); off = r.uniform(-.06, .06, (nc,)); v = (1-yy)*nr+off[c.astype(int) % nc]; row = np.floor(v); fv = v-row; fu = u-c-.5; id = (row.astype(int) % nr)*nc+c.astype(int); jx = r.uniform(-.03, .03, 40)[id]; w = .335-.05*fv; x = (fu-jx)/w; cover = np.abs(x) < 1; hc = np.sqrt(np.clip(1-x*x, 0, 1)); pan = -.55*np.sqrt(np.clip(1-((np.abs(fu)-.5)/.3)**2, 0, 1)); step = (1-fv)*.62*0+(1-fv)*.45; h = np.where(cover, hc*1.0+step+.12, pan+step*.8); h = h*30+fbm(1.8, 32, 20)*.5
    pal = np.array([hx(k) for k in ('#bd7450', '#b0674a', '#c9875f', '#a25d44', '#c89470', '#b77152', '#985a45', '#d2a580', '#b38263')]); pid = r.integers(0, len(pal), 40); a = pal[pid[id]]*(1+.12*F1[..., None]*.5); a = np.where(cover[..., None], a, a*.62); li = st(.7, 1.5, fbm(2.2, 33, 3))*cover; a = mixc(a, np.array([.66, .62, .50]), li*.55); a = mixc(a, a*.45, st(.10, .0, fv)*.8); return layer(G(h, .8), a, .82, .55, .35)
def rubble():
    d, e, i, r = vor(9, 41, 1.45, .36, .35); k = st(.03, .30, e); f = fbm(2.2, 42, 6); h = k*13*(.8+.2*np.cos(d*2))+f*1.5*k+(1-k)*F3*.8; pal = np.array([hx(c) for c in ('#cbbd9f', '#b9ac93', '#d6c7a6', '#a99f8c', '#c8b08a', '#bfb5a4', '#9e9483', '#d9cdb4')]); a = pal[r.integers(0, 8, i.max()+1)[i]]*(r.uniform(.85, 1.1, i.max()+1)[i])[..., None]*(1+.07*f[..., None]); a = mixc(np.array([.56, .51, .43])*(1+.08*F3[..., None]), a, st(.02, .10, e)); a = mixc(a, np.array([.42, .43, .30]), .35*st(.9, 2., fbm(2.4, 43, 3))); return layer(h, a, .9, .55, .8)
def blocks(rows, seed, lo, hi, mort=2.2):
    r = np.random.default_rng(seed); v = yy*rows; row = np.floor(v).astype(int); fv = (v-row)*n/rows; dx = np.full((n, n), 1e9); idm = np.zeros((n, n), int); k = 0; X = np.arange(n)
    for q in range(rows):
        cuts = []; x = 0
        while x < 1: cuts.append(x); x += r.uniform(lo, hi)
        cuts = np.array(cuts)*(1/x if x > 1.02 else 1); cuts = (cuts/ (cuts[-1]+r.uniform(lo, hi)) if len(cuts) > 1 else cuts); cuts = (cuts+r.random()) % 1; cuts.sort(); m = row[:, 0] == q; j = np.searchsorted(cuts, X/n, 'right')-1; j = j % len(cuts); a = cuts[j]*n; b = cuts[(j+1) % len(cuts)]*n; dl = (X-a) % n; dr = (b-X) % n; dx[m] = np.minimum(dl, dr); idm[m] = k+j; k += len(cuts)
    dy = np.minimum(fv, n/rows-fv); return np.minimum(dx, dy), idm, k, r
def ashlar():
    d, i, k, r = blocks(8, 51, .16, .34); w = d+fbm(2.4, 52, 8)*.9; b = st(1.2, 7, w); f = fbm(2.0, 53, 8); h = b*6+f*.7*b+r.uniform(-1, 1, k)[i]*b; a = (np.array([.80, .755, .665])*(r.uniform(.88, 1.08, k)[i])[..., None])*(1+.045*f[..., None]); a = mixc(a, a*np.array([.93, .86, .74]), st(.3, 1.6, fbm(3, 54))*.7); a = mixc(np.array([.55, .50, .42])*W, a, st(.8, 3, w)); return layer(h, a, .84, .7, .8)
def basolato():
    d, i, k, r = blocks(8, 61, .20, .42); w = d+fbm(2.2, 62, 10)*1.1; b = st(1.5, 12, w); f = fbm(2.6, 63, 4); pit = st(1.4, 2.4, fbm(1.2, 64, 60)); h = b*7+f*.9+r.uniform(-1.4, 1.4, k)[i]*b-pit*1.2; tone = r.uniform(.80, 1.12, k)[i]; a = np.array([.60, .575, .54])*tone[..., None]*(1+.05*f[..., None]); a = mixc(np.array([.36, .33, .28])*W, a, st(1.5, 5, w)); return layer(h, a, .50+.14*(1-b)+.06*np.clip(f, -1, 1), .55, .8)
def pebble():
    d, e, i, r = vor(26, 71, 1., .40); d2, e2, i2, r2 = vor(60, 72); k = st(.04, .5, e); k2 = st(.04, .5, e2); big = r.random(i.max()+1)[i] < .72; h = np.where(big, 5+k*9, k2*4); pal = np.array([hx(c) for c in ('#b8b0a2', '#8f8a82', '#cfc7b6', '#a08e78', '#77736e', '#d8d2c6', '#94867a')]); a = np.where(big[..., None], pal[r.integers(0, 7, i.max()+1)[i]], pal[r2.integers(0, 7, i2.max()+1)[i2]])*(.55+.45*np.where(big, k, k2))[..., None]; return layer(h, a, .7, .5, .8)
def rock():
    base = fbm(2.9, 81, 1); rid = -np.abs(fbm(2.6, 82, 2)); wx = fbm(3.2, 83, 1); s = (yy*7+wx*.42+.25*base) ; strat = np.abs((s % 1)-.5)*2; strat = strat**.6; strat = np.where(True, strat, 0); fr = fbm(1.9, 84, 8); d, e, _, _ = vor(6, 85, 1., .45, 1.6); cr = st(.07, 0, e); h = base*14+rid*16+strat*9+fr*2.2-cr*13; t = st(-1.5, 1.5, base+.6*fr); a = mixc(np.array([.50, .455, .39])*W, np.array([.76, .70, .60]), t); a = mixc(a, np.array([.66, .47, .29]), .5*st(.5, 2., fbm(2.8, 86, 2))); a = mixc(a, np.array([.33, .31, .27]), .55*st(.7, 2.2, fbm(2.4, 87, 3, 200, (2.5, .5)))); a = mixc(a, a*.42, cr*.8); a = a*(1+.05*F3[..., None]); return layer(h, a, .9, .42, .5)
def strokes(num, ln, seed, pal, wd=2, bend=.5, base=None, dirn=None):
    r = np.random.default_rng(seed); img = (np.ones((n, n, 3))*base).astype('f4'); hgt = np.zeros((n, n), 'f4')
    for q in range(num):
        p = r.random(2)*n; a = r.uniform(0, 2*np.pi) if dirn is None else dirn+r.normal(0, .5); l = r.uniform(*ln); t = np.linspace(0, 1, 5); aa = a+bend*r.normal()*t; pts = p+np.cumsum(np.stack([np.cos(aa), np.sin(aa)], 1)*l/5, 0); c = pal[r.integers(len(pal))]*r.uniform(.7, 1.2); z = q/num
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                Q = pts+[ox, oy]
                if Q.max() < 0 or Q[:, 0].min() > n or Q[:, 1].min() > n or (Q[:, 0].max() < 0) or (Q[:, 1].max() < 0): continue
                I = np.round(Q*16).astype('i4').reshape(-1, 1, 2); cv2.polylines(img, [I], False, tuple(float(v) for v in c), wd, cv2.LINE_AA, 4); cv2.polylines(hgt, [I], False, float(2+z*14), wd, cv2.LINE_AA, 4)
    return img, hgt
def soil():
    d, e, i, r = vor(34, 91, 1., .45); stn = (r.random(i.max()+1)[i] < .22)*st(.05, .4, e); f = fbm(2.3, 92, 2); a = np.array([.56, .465, .335])*(1+.12*f[..., None]); a = mixc(a, np.array([.70, .65, .56])*W, stn); im, hg = strokes(2600, (30, 80), 93, np.array([hx(c) for c in ('#c2a86c', '#a58d55', '#8b7d4a', '#d2bd84')]), 1, base=(0, 0, 0)); k = im.sum(2) > .05; a = np.where(k[..., None], im*.95, a); return layer(f*3+stn*7+hg*.2, a, .95, .6, .7)
def grass():
    im, hg = strokes(15000, (28, 80), 101, np.array([hx(c) for c in ('#66693d', '#777a48', '#565a34', '#97905a', '#b5a56c', '#5d6238', '#85834d', '#4a4d2e', '#a3946a')]), 2, base=hx('#3a3a24')); return layer(hg*1.2, im*(1+.10*fbm(3, 102)[..., None]), .9, .5, .8)
def wood():
    u = xx*8; c = np.floor(u).astype(int); f = u-c; e = np.minimum(f, 1-f)*128; r = np.random.default_rng(111); g = fbm(2.2, 112, 2, 512, (1, 14.)); g2 = np.roll(g, 0); off = r.integers(0, n, 8)[c]; g = g2[(np.arange(n)[:, None]+off) % n, np.arange(n)[None]]; k = st(1.5, 5, e); a = (.80+.09*g)*r.uniform(.86, 1.06, 8)[c]; a = a*(.35+.65*k); return layer(k*7+g*.8, a[..., None]*np.array([1, .965, .91]), .72, .6)
def slats():
    v = (1-yy)*10; f = v-np.floor(v); h = np.where(f < .86, f*13, 0); a = .50+.40*st(0, .5, f); a = np.where(f > .86, .22, a); g = fbm(2, 121, 3, 512, (14., 1)); return layer(G(h, 1.0), (a*(1+.03*g))[..., None]*np.array([1, .99, .97]), .55, .8, .4)
def majolica():
    nr, nc = 8, 8; best = np.full((n, n), -1e9); a = np.zeros((n, n, 3)); pal = [hx(c) for c in ('#e9b72c', '#1f8a5b', '#2563a8', '#f0e6cf')]; r = np.random.default_rng(131); h = np.zeros((n, n))
    for row in range(nr+2, -3, -1):
        v = (1-yy)*nr-row; sh = .5*(row % 2); u = xx*nc+sh; c = np.floor(u); fu = u-c-.5; bot = -np.sqrt(np.clip(.2501-fu*fu, 0, 1))*1.1; inside = (v > bot+0*fu) & (v < 1.05); lv = np.where(inside, -row, -1e9); m = lv > best; idc = (c.astype(int)+row*0) % nc; col = np.array(pal)[np.where((c+np.floor(row/2)) % 4 < 1, 1, np.where((c+np.floor(row/2)) % 4 < 2, 3, np.where((c+np.floor(row/2)) % 4 < 3, 0, 2))).astype(int)]; edge = np.minimum(v-bot, .5-np.abs(fu)); best = np.where(m, lv, best); a = np.where(m[..., None], col*(.45+.55*st(0, .07, edge))[..., None], a); h = np.where(m, st(0, .12, edge)*4+(1.2-v)*7, h)
    return layer(h, a*(1+.05*F1[..., None]), .16+.05*np.clip(F1, 0, 1), .5, .4)
def quay():
    d, i, k, r = blocks(4, 141, .28, .5); w = d+fbm(2.4, 142, 6)*1.6; b = st(2, 12, w); f = fbm(2.2, 143, 3); pit = st(1.2, 2.2, fbm(1.4, 144, 40)); h = b*9+f*1.6-pit*3; a = np.array([.70, .655, .575])*(r.uniform(.86, 1.06, k)[i])[..., None]*(1+.07*f[..., None]); a = mixc(a, a*np.array([.72, .70, .62]), st(.2, 1.8, fbm(2.8, 145, 2, 300, (3., .6)))*.8); a = mixc(np.array([.40, .37, .31])*W, a, st(1, 5, w)); return layer(h, a, .85, .5, .8)
def fabric():
    f = np.sin(xx*2*np.pi*128)*np.sin(yy*2*np.pi*128); return layer(f*.8+fbm(3, 151, 2)*3, (.90+.05*f+.02*F2)[..., None]*W, .9, .5)
def metal():
    f = fbm(2, 161, 6); chip = st(1.7, 1.9, fbm(2.2, 162, 4)); a = np.repeat((.86+.03*f)[..., None], 3, 2); a = mixc(a, np.array([.36, .22, .14])*(1+.2*F3[..., None]), chip); return layer(f*.35-chip*2.5, a, .42+.4*chip, .7)
def scan(name, gain, rough, sat=1., k=1., rot=0, tint=(1, 1, 1), flat=.0):
    """photo-scanned CC0 surface (scans/, see CREDITS.md) brought to this map's light: even exposure, own colour"""
    p = os.path.dirname(os.path.abspath(__file__))+'/scans/'+name; a = cv2.imread(p+'_d.jpg')[..., ::-1].astype('f4')/255; m = cv2.imread(p+'_n.jpg')[..., ::-1].astype('f4')/255; q = cv2.imread(p+'_r.jpg', 0).astype('f4')/255; l = a.mean(2); big = cv2.GaussianBlur(np.tile(l, (3, 3)), (0, 0), 90)[n:2*n, n:2*n]; a = a*((l.mean()/big)**flat)[..., None]; g = a.mean(2, keepdims=True); a = (g+(a-g)*sat)*np.array(tint); a = np.clip(a*gain/a.mean(), 0, 1); nx = np.clip((m[..., 0]*2-1)*k, -.98, .98); ny = np.clip((m[..., 1]*2-1)*k, -.98, .98); cav = np.clip(1-1.6*np.clip(cv2.GaussianBlur(l, (0, 0), 12)-l, 0, 1), .35, 1); return a, np.stack([nx*.5+.5, ny*.5+.5, np.clip(rough*(.6+.4*q/q.mean()), 0, 1), cav], -1)
rockA = lambda: scan('marble_cliff_03', .60, .86, .62, 1.25, tint=(1.0, .985, .95), flat=.7); rockB = lambda: scan('rock_face_03', .58, .88, .60, 1.3, tint=(1.0, 1.0, .97), flat=.6); barkA = lambda: scan('pine_bark', .40, .9, .8, 1.4, tint=(1.06, .98, .92), flat=.4); barkB = lambda: scan('bark_willow_02', .42, .9, .7, 1.3, flat=.4); wallS = lambda: scan('old_stone_wall', .56, .86, .9, 1.4, tint=(1.06, 1., .88), flat=.6); plaS = lambda: scan('yellow_plaster', .86, .84, .25, 1.6, tint=(1.0, 1., 1.06), flat=.5)
FN = [stucco, stucco2, tiles, rubble, ashlar, basolato, pebble, rock, soil, grass, wood, slats, majolica, quay, fabric, metal, rockA, rockB, barkA, barkB, wallS, plaS]
if __name__ == '__main__':
    A = np.zeros((len(FN)//2*n, 2*n, 3), 'u1'); B = np.zeros((len(FN)//2*n, 2*n, 4), 'u1')
    for q, f in enumerate(FN): a, b = f(); a = a*b[..., 3:]**.6; y, x = q//2*n, q % 2*n; A[y:y+n, x:x+n] = np.round(a*255); B[y:y+n, x:x+n] = np.round(b*255)
    cv2.imwrite(OUT+'surf_a.webp', A[..., ::-1], [cv2.IMWRITE_WEBP_QUALITY, 86]); cv2.imwrite(OUT+'surf_n.webp', np.concatenate([B[..., 2::-1]], -1), [cv2.IMWRITE_WEBP_QUALITY, 86])
    pass
    p = np.concatenate([np.concatenate([A[r*n:r*n+n] for r in range(q, q+2)], 1) for q in range(0, 10, 2)], 0); cv2.imwrite('/private/tmp/claude-501/s/903620751922/scratchpad/amalfa/tex.png', cv2.resize(p, (1600, 1600), interpolation=cv2.INTER_AREA)[..., ::-1]); p = np.concatenate([np.concatenate([B[r*n:r*n+n, :, :3] for r in range(q, q+2)], 1) for q in range(0, 10, 2)], 0); cv2.imwrite('/private/tmp/claude-501/s/903620751922/scratchpad/amalfa/texn.png', cv2.resize(p, (1200, 1200), interpolation=cv2.INTER_AREA)[..., ::-1])
