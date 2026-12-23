"""Road paint: R white, G yellow, B wetness bias (8192 x 8192, top-down)."""
import numpy as np, subprocess
from layout import *; from PIL import Image, ImageDraw, ImageFont
M = 8192; px = SIZE/M; img = np.zeros((M, M, 3), np.uint8); rng = np.random.default_rng(3)
C = R.C; cells = set()
for i in range(0, R.n, 4):
    a, b = ((C[i]+450)/px/64).astype(int)
    for dx in (-2, -1, 0, 1, 2):
        for dz in (-2, -1, 0, 1, 2): cells.add((a+dx, b+dz))
cells = np.array([c for c in cells if 0 <= c[0] < M//64 and 0 <= c[1] < M//64]); u = (np.arange(64)+.5)*px
G = np.stack(np.meshgrid(u, u), -1).reshape(-1, 2); wetn = noise((900, 900), 1., 14, 9, 3)
def ramp(a):
    """4x (or 2x) mask -> 1x through a bell half a texel wide, so that thin lines carry no ripple; ground.js cuts it at .45, which is the paint edge"""
    a = np.asarray(a); f = a.shape[0]//16384; o = np.zeros((8192, 8192), np.float32); g = np.exp(-np.array([-1.25, -.75, -.25, .25, .75, 1.25])**2/.5); g /= g.sum()
    for y in range(0, 8192, 512):                                    # in bands, to stay small
        lo, hi = max(0, y*2-2), min(16384, (y+512)*2+2); b = a[lo*f:hi*f].astype(np.float32); b = b.reshape(hi-lo, f, 16384, f).mean((1, 3)) if f > 1 else b
        b = np.pad(b, ((2-(y*2-lo), 2-(hi-(y+512)*2)), (2, 2))); c = sum(g[k]*b[k:k+1023:2] for k in range(6)); o[y:y+512] = sum(g[k]*c[:, k:k+16383:2] for k in range(6))
    return np.minimum(o*255/max(1, a.max()), 255)
from scipy.special import erf
def cov(x, c, w): d = x-c; k = 1/(.52*px*2**.5); return .5*(erf((d+w/2)*k)-erf((d-w/2)*k))   # the same bell as ramp()
hair = R.hair
for q in np.array_split(cells, 40):
    P = (q[:, None]*64*px-450+G[None]).reshape(-1, 2); d, st, off = R.near(P); hw = R.at(R.w, st)/2; ao = np.abs(off); w = np.zeros(len(P)); y = np.zeros(len(P))
    inlot = np.min([rect_d(P, L) for L in LOTS.values()], 0) < 1.5; w = np.maximum(w, cov(ao, hw-.42, .17)*np.where(inlot & (off*0 == 0), np.where((ao > hw-1) & inlot, (st % 2 < 1)*1., 1), 1))
    hz = R.at(hair, st); y = np.maximum(y, cov(ao, .16, .14)*(hz > .35)); dash = cov(st % 10, 2.5, 5); w = np.maximum(w, cov(off, 0, .15)*dash*(hz <= .35))
    # shaken-line rumble bars before the hairpins
    b = np.clip(ss(hw-1.6, hw-.2, ao)*.55+.25*map_coordinates(wetn, [(P[:, 1]+450)-.5, (P[:, 0]+450)-.5], order=1)+.25*ss(.02, .05, np.abs(R.at(R.bank, st)))*(np.sign(off)*np.sign(R.at(R.bank, st)) < 0)*ss(0, hw, ao), 0, 1); b *= ao < hw+1.5
    out = (np.stack([w, y, b], -1)*255).astype(np.uint8).reshape(len(q), 64, 64, 3)
    for (a, z), o in zip(q, out): img[z*64:z*64+64, a*64:a*64+64] = o
im = Image.fromarray(img); F = '/System/Library/Fonts/ヒラギノ角ゴシック W7.ttc'; r, g, b = im.split()
def stamp(txt, i, back=False, sx=1.5, sy=3.6):
    """road lettering, stretched along the lane, read by a driver coming up the station axis"""
    f = ImageFont.truetype(F, 100); t = Image.new('L', (int(100*len(txt))+20, 130), 0); ImageDraw.Draw(t).text((10, 0), txt, fill=255, font=f); t = t.crop(t.getbbox()); wm, hm = 2.5*(.7 if len(txt) == 1 else 1), sy; t = t.resize((max(2, int(wm/px*4)), int(hm/px*4)), Image.LANCZOS)
    T_ = R.T[i % R.n]*(-1 if back else 1); c = C[i % R.n]+R.R[i % R.n]*(-1 if not back else 1)*R.w[i % R.n]*.25*(-1 if False else 1); ang = np.degrees(np.arctan2(T_[0], -T_[1])); t = t.rotate(-ang, expand=True, resample=Image.BICUBIC); t = t.resize((t.width//4, t.height//4), Image.BOX); x, y = ((c+450)/px).astype(int); r.paste(255, (x-t.width//2, y-t.height//2), t)
run = np.nonzero(np.diff((hair > .5).astype(int)) == 1)[0]
for i in run: stamp('徐行', int(i)-34); stamp('急', int(i)-24) if False else None
L = LOTS['summit']; big = Image.new('L', (M*4, M*4)); d = ImageDraw.Draw(big); hp = px/4   # straight edges are drawn at 4x
def line(p, q, w=.14, D_=d): p, q = [tuple((np.array(a)+450)/hp) for a in (p, q)]; D_.line([p, q], fill=255, width=max(1, round(w/hp)))
for j in range(-13, 14):
    if abs(j) < 14: a = L['c']+L['u']*(j*2.7)+L['v']*(L['h'][1]-.8); line(a, a-L['v']*5.2)
for n, k in (('lookout', 5), ('plaza', 6)):
    Q = LOTS[n]; sg = 1 if n == 'lookout' else -1
    for j in range(-k, k+1): a = Q['c']+Q['u']*(j*2.7)+Q['v']*sg*(Q['h'][1]-.6); line(a, a-Q['v']*sg*5.)
# start line
i = near(-20, 270); 
for a in range(-9, 10):
    for bb in (0, 1):
        if (a+bb) & 1: c = C[i]+R.R[i]*a*.55+R.T[i]*(bb*.55-6); 
        else: continue
        if abs(a*.55) < R.w[i]/2-.4: q = [tuple((c+R.R[i]*x*.275+R.T[i]*z*.275+450)/hp) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; d.polygon(q, fill=255)
r = Image.fromarray(np.maximum(np.asarray(r), ramp(big)).astype(np.uint8)); im = Image.merge('RGB', (r, g, b)); im.save(W+'marks.png'); im.resize((1400, 1400), Image.BOX).save(W+'marks_prev.png')
r, g, b = im.split(); b = b.resize((1024, 1024), Image.BOX).resize(b.size, Image.BICUBIC).point(lambda v: min(255, (v+2)//4*4)); Image.merge('RGB', (r, g, b)).save(W+'marks_pack.png')  # smooth wetness packs small
subprocess.run(['cwebp', '-quiet', '-lossless', '-z', '6', W+'marks_pack.png',  # lossy chroma breaks thin yellow lines
    '-o', OUT+'marks.webp'], check=True); print('marks', os.path.getsize(OUT+'marks.webp')/1e6)
