"""Stage: pack atlases and wear the road paint -> public/assets/city/*.webp"""
import os, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
H = os.path.dirname(os.path.abspath(__file__)); W = H+'/work/'; O = (os.environ.get('CITY_OUT') or H+'/work/next/assets')+'/'
def ex(*f): return all(os.path.exists(W+q) for q in f)
if ex('room_31.png'):
    R = Image.new('RGB', (2048, 4096))
    for i in range(32): R.paste(Image.open(W+f'room_{i:02d}.png').convert('RGB'), (i % 4*512, i//4*512))
    R.save(O+'rooms.webp', quality=88)
for n in ('boards',):
    if ex(n+'.png'): Image.open(W+n+'.png').convert('RGB').save(O+n+'.webp', quality=86, method=4)
def ramp(a):
    """4x (or 2x) mask -> 1x through a bell half a texel wide, so that thin lines carry no ripple; ground.js cuts it at .45, which is the paint edge"""
    a = np.asarray(a); f = a.shape[0]//16384; o = np.zeros((8192, 8192), np.float32); g = np.exp(-np.array([-1.25, -.75, -.25, .25, .75, 1.25])**2/.5); g /= g.sum()
    for y in range(0, 8192, 512):                                    # in bands, to stay small
        lo, hi = max(0, y*2-2), min(16384, (y+512)*2+2); b = a[lo*f:hi*f].astype(np.float32); b = b.reshape(hi-lo, f, 16384, f).mean((1, 3)) if f > 1 else b
        b = np.pad(b, ((2-(y*2-lo), 2-(hi-(y+512)*2)), (2, 2))); c = sum(g[k]*b[k:k+1023:2] for k in range(6)); o[y:y+512] = sum(g[k]*c[:, k:k+16383:2] for k in range(6))
    return np.minimum(o*255/max(1, a.max()), 255)
if ex('marks2_3_3.png'):
    rng = np.random.default_rng(5); z = np.load(W+'raster.npz')
    def noise(n, lo, p):
        fx = np.fft.fftfreq(n)*n; r = np.hypot(*np.meshgrid(fx, fx)); a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n)))*np.where(r > lo, 1/np.maximum(r, 1)**p, 0)).real; return (a-a.mean())/a.std()
    hi = np.zeros((16384, 16384, 2), np.uint8)
    for y in range(4):
        for x in range(4): hi[y*4096:(y+1)*4096, x*4096:(x+1)*4096] = np.asarray(Image.open(W+f'marks2_{x}_{y}.png').convert('RGB'))[..., :2]
    A = np.stack([ramp(hi[..., 0]), ramp(hi[..., 1])], -1); del hi
    up = lambda a, s=8192: np.asarray(Image.fromarray(a.astype(np.float32)).resize((s, s), Image.BICUBIC))
    RD = z['RD']; big = noise(1280, 5, 1.55); med = noise(1280, 30, 1.2)
    gut = np.exp(-((RD+.55)/.55)**2)+.35*np.exp(-((RD+1.6)/1.4)**2)          # gutters along the kerb
    wet = np.clip((.55*big+.33*med+.55*gut-.42)*1.5+.35, 0, 1); 
    ax = (np.arange(1280)+.5)*.6-384; X, Z = np.meshgrid(ax, ax); wet = np.where((Z > 332.6) & (X > -205) & (X < 75), 1, wet)
    M = np.stack([A[..., 0], A[..., 1], np.round(up(np.clip(wet, 0, 1))*63.75)*4], -1).clip(0, 255).astype(np.uint8)  # no wear here: ground.js thresholds the lines and wears them itself
    Image.fromarray(M).save(O+'road_marks.webp', lossless=True, quality=80, method=4);  # lossy chroma breaks the thin yellow lines into lumps
    Image.fromarray(M[::8, ::8]).save(W+'marks_preview.png')
print('packed', {f: os.path.getsize(O+f)//1024 for f in sorted(os.listdir(O))})
