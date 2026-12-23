"""CC0 scans (see public/assets/maps/akagane/CREDITS.md) -> src/*.webp surface maps and work/leafphoto.png (R value, G hue red..yellow..green, A mask).  python3 photo.py <download dir>"""
import numpy as np, sys, os, colorsys
from PIL import Image
from scipy.ndimage import label, find_objects, binary_opening, gaussian_filter, rotate
T = sys.argv[1]+'/tex/'; D = os.path.dirname(os.path.abspath(__file__))+'/'; Image.MAX_IMAGE_PIXELS = None
def load(f, m='RGB'): return Image.open(T+f).convert(m)
def tilev(a, n):
    """crop a tall scan to a square and hide the new horizontal seam"""
    b = n//5; q = a[:n+b].astype(np.float32); w = np.linspace(0, 1, b)[:, None, None]; w = w*w*(3-2*w); q[:b] = q[n:n+b]*(1-w)+q[:b]*w; return q[:n].astype(np.uint8)
for name, src in dict(cedar='japanese_cedar_bark', bark='trident_maple_bark', bark2='japanese_zelkova_bark', rock='mossy_rock', field='japanese_stone_wall', soil='dry_decay_leaves', floor='forest_leaves_02', moss='Moss002', gravel='Gravel022').items():
    ph = not src[0].isupper(); f = (lambda k: f'{src}_{k}.jpg') if ph else (lambda k: f'{src}/{src}_2K-JPG_'+dict(d='Color', n='NormalGL', r='Roughness', o='AmbientOcclusion', h='Displacement')[k]+'.jpg')
    g = lambda k, m='RGB': np.asarray(load(f(k), m))
    try: ims = [g('d'), g('n'), np.dstack([np.asarray(load(f(k)).convert('L')) if os.path.exists(T+f(k)) else np.zeros(g('d').shape[:2], np.uint8) for k in 'orh'])]
    except Exception as e: print(name, e); continue
    if ims[0].shape[0] != ims[0].shape[1]: ims = [tilev(a, a.shape[1]) for a in ims]
    for k, a in zip('dnm', ims): Image.fromarray(a).resize((1024, 1024), Image.LANCZOS).save(f'{D}src/{name}_{k}.webp', quality=95)
    print(name, ims[0].mean((0, 1)).round(), 'aux', ims[2].mean((0, 1)).round())
# leaves: one 256 px cell each, stem at the bottom centre
C = 256; cells = []
for s, rot in (('027', 0), ('028', 90), ('007', 90), ('015', 0)):
    c = np.asarray(load(f'LeafSet{s}/LeafSet{s}_2K-JPG_Color.jpg')).astype(np.float32); a = np.asarray(load(f'LeafSet{s}/LeafSet{s}_2K-JPG_Opacity.jpg', 'L')); m = binary_opening(a > 128, iterations=2); lb, n = label(m); k = 0
    for i, o in enumerate(find_objects(lb)):
        mm = lb[o] == i+1
        if mm.sum() < 9000 or (s == '015' and k == 3): continue
        q = np.dstack([c[o], np.where(mm, a[o], 0)]).astype(np.uint8); im = Image.fromarray(q)
        if rot: im = im.rotate(rot, expand=True)
        w, h = im.size; sc = (C-8)/max(w, h); im = im.resize((max(1, int(w*sc)), max(1, int(h*sc))), Image.LANCZOS); cv = Image.new('RGBA', (C, C)); x = np.asarray(im); base = x[-max(6, int(h*sc*.05)):, :, 3].sum(0); bx = int((base*np.arange(len(base))).sum()/max(1, base.sum())); cv.paste(im, (max(0, min(C-im.size[0], C//2-bx)), C-4-im.size[1])); cells.append((s, np.asarray(cv).astype(np.float32))); k += 1
    print(s, k)
cells = [q for q in cells if q[0] in ('027', '028')][:24]+[q for q in cells if q[0] in ('007', '015')][:8]; A = np.zeros((C*4, C*8, 4), np.uint8)
for i, (s, q) in enumerate(cells):
    r, g, b = q[..., 0]/255, q[..., 1]/255, q[..., 2]/255; lum = np.sqrt(np.maximum(r, g)); rg = np.arctan2(g, r)/(np.pi/2); hue = np.clip((rg-.10)/.50, 0, 1); med = np.median(lum[q[..., 3] > 128]); val = np.clip(lum/med*.72, 0, 1); y, x = divmod(i, 8); A[y*C:y*C+C, x*C:x*C+C] = np.dstack([val*255, hue*255, 0*val, q[..., 3]]).astype(np.uint8)
Image.fromarray(A).save(D+'work/leafphoto.png'); print('cells', len(cells))
from scipy.ndimage import binary_dilation, center_of_mass, binary_fill_holes
OUTL = np.zeros((32, 56, 2)); CEN = np.zeros((32, 2)); yy, xx = np.mgrid[-7:8, -7:8]; disk = xx**2+yy**2 <= 49
for i, (s, q) in enumerate(cells):
    m = binary_fill_holes(q[..., 3] > 128); b = binary_opening(m, disk if i < 24 else disk[2:-2, 2:-2]); b = binary_dilation(b, iterations=4) & m; cy, cx = center_of_mass(b); a = np.arange(56)/56*2*np.pi; r = np.arange(0, 180, .5); X = (cx+np.sin(a)[:, None]*r).round().astype(int).clip(0, 255); Y = (cy-np.cos(a)[:, None]*r).round().astype(int).clip(0, 255); on = b[Y, X]; last = np.array([np.nonzero(o)[0].max() for o in on]); R = np.maximum(r[last]-1.5, 2); OUTL[i] = np.stack([(cx+np.sin(a)*R)/256-.5, 1-(cy-np.cos(a)*R)/256], 1); CEN[i] = [cx/256-.5, 1-cy/256]
np.savez(D+'work/leafphoto.npz', o=OUTL, c=CEN)
