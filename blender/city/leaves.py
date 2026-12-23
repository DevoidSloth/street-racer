"""Stage: leaf-spray atlas (4 x 4 cells of 256 px): broadleaf, ginkgo, maple, pine, willow, cherry blossom, bamboo, camellia -> leaf.webp"""
import os, math, random, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt as edt
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get('CITY_OUT') or os.path.join(HERE, 'work/next/assets'); S = 1024; R = random.Random(4)
def shape(kind, t):
    if kind == 'oval': return [(u, .30*math.sin(math.pi*u**.8)) for u in np.linspace(0, 1, 9)]
    if kind == 'thin': return [(u, .085*math.sin(math.pi*u**.7)) for u in np.linspace(0, 1, 8)]
    if kind == 'ginkgo': return [(0, .02), (.45, .05)]+[(.45+.5*math.cos(a), .62*math.sin(a)*1.0) for a in np.linspace(1.2, .12, 7)]+[(.80, 0)]
    if kind == 'petal': return [(0, .03), (.35, .30), (.7, .42), (.95, .25), (.86, 0)]
def leaf(d, x, y, a, l, kind, c, vein):
    if kind == 'maple':
        P = []
        for k in range(-3, 4): b = a+k*.62; r = l*(1-.13*abs(k)); P += [(x+l*.18*math.cos(b-.31), y+l*.18*math.sin(b-.31)), (x+r*.6*math.cos(b-.13), y+r*.6*math.sin(b-.13)), (x+r*math.cos(b), y+r*math.sin(b)), (x+r*.6*math.cos(b+.13), y+r*.6*math.sin(b+.13))]
        d.polygon(P, c); [d.line([(x, y), (x+l*.7*math.cos(a+k*.62), y+l*.7*math.sin(a+k*.62))], vein, 3) for k in range(-3, 4)]; return
    q = shape(kind, 0); ca, sa = math.cos(a), math.sin(a); f = lambda u, v: (x+l*(u*ca-v*sa), y+l*(u*sa+v*ca)); d.polygon([f(u, v) for u, v in q]+[f(u, -v) for u, v in q[::-1]], c); lo = tuple(int(v*.82) for v in c[:3])+(255,); d.polygon([f(u, v) for u, v in q]+[f(q[-1][0], 0), f(0, 0)], lo)
    if kind != 'thin': d.line([f(0, 0), f(.85, 0)], vein, 3)
def jit(c, k=.25): m = 1+R.uniform(-k, k); return tuple(int(min(255, v*m*(1+R.uniform(-.06, .06)))) for v in c)+(255,)
def cell(i):
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); sp = i//2; bk = (70, 52, 38, 255); c = S/2
    def twig(x, y, a, l, n, f, w=9, bend=.12, sub=0):
        P = [(x, y)]
        for k in range(n): a += R.uniform(-bend, bend); x += l/n*math.cos(a); y += l/n*math.sin(a); P.append((x, y))
        d.line(P, bk, w, 'curve'); [f(p, a, k/n) for k, p in enumerate(P) if k]
        if sub: [twig(*P[k], a+s*R.uniform(.5, .95), l*.55, 6, f, w-3, bend) for k in range(1, n-1, 2) for s in (-1, 1)]
    up = -math.pi/2
    if sp in (0, 7): col = (92, 138, 56) if sp == 0 else (44, 96, 52); twig(c, S-30, up, 760, 9, lambda p, a, t: [leaf(d, *p, a+s*R.uniform(.5, 1.2), R.uniform(130, 200)*(1.1-.4*t), 'oval', jit(col), (150, 180, 100, 255)) for s in (-1, 1)], 11, .12, i % 2 == 0)
    elif sp == 1: twig(c, S-30, up, 700, 7, lambda p, a, t: [leaf(d, *p, a+s*R.uniform(.6, 1.6), R.uniform(150, 215), 'ginkgo', jit((222, 178, 44), .15), (240, 214, 110, 255)) for s in (-1, 1)], 11, .15, i % 2)
    elif sp == 2: twig(c, S-30, up, 720, 7, lambda p, a, t: [leaf(d, *p, a+s*R.uniform(.4, 1.4), R.uniform(130, 205), 'maple', jit((196, 52, 24), .3), (120, 20, 10, 255)) for s in (-1, 1)], 10, .2, i % 2)
    elif sp == 3: twig(c, S-20, up, 640, 12, lambda p, a, t: [d.line([p, (p[0]+R.uniform(150, 250)*math.cos(a+b), p[1]+R.uniform(150, 250)*math.sin(a+b))], jit((58, 104, 62)), 7) for b in np.linspace(-1.25, 1.25, 11)], 16, .1, i % 2)
    elif sp == 4: [twig(c+R.uniform(-230, 230), 30, -up, R.uniform(620, 940), 16, lambda p, a, t: [leaf(d, *p, a+s*R.uniform(.25, .6), R.uniform(90, 140), 'thin', jit((134, 160, 70)), (0, 0, 0, 255)) for s in (-1, 1)], 5, .07) for _ in range(5 if i % 2 else 4)]
    elif sp == 5:
        def bl(p, a, t):
            for _ in range(3):
                x, y = p[0]+R.uniform(-80, 80), p[1]+R.uniform(-80, 80); r = R.uniform(36, 58); b = R.uniform(0, 6); co = jit((246, 196, 214), .1); [leaf(d, x, y, b+k*1.2566, r, 'petal', co, (236, 150, 180, 255)) for k in range(5)]; d.ellipse((x-8, y-8, x+8, y+8), (214, 90, 120, 255))
        twig(c, S-30, up, 760, 9, bl, 14, .15, 1)
    else: twig(c, S-20, up, 780, 8, lambda p, a, t: [leaf(d, *p, a+s*R.uniform(.35, .9), R.uniform(200, 300), 'thin', jit((112, 150, 62)), (0, 0, 0, 255)) for s in (-1, 1, R.choice([-1, 1]))], 12, .08)
    return im.resize((256, 256), Image.LANCZOS)
A = Image.new('RGBA', (1024, 1024)); [A.paste(cell(i), (i % 4*256, i//4*256)) for i in range(16)]
a = np.asarray(A).copy(); idx = edt(a[..., 3] < 128, return_distances=False, return_indices=True); a[..., :3] = a[idx[0], idx[1], :3]
Image.fromarray(a).save(OUT+'/leaf.webp', quality=90, exact=True, method=4); bg = Image.new('RGBA', A.size, (60, 62, 74, 255)); bg.alpha_composite(A); bg.convert('RGB').save(HERE+'/work/leaf_preview.jpg'); print('leaf', os.path.getsize(OUT+'/leaf.webp')//1024, 'KB')
