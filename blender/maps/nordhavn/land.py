"""Stage (Blender): one-off landmarks in world space -> work/land.npz + previews.  (blender: x east, y north, z up; game z = -y)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kitlib import *; import kitlib as K, json
L = json.load(open(WORK+'layout.json')); r = random.Random(9); LT = []            # extra lights: x y z colour intensity range
JEWEL = ['#ff8a2a', '#ffb03a', '#e0402a', '#3a78d8', '#38a070', '#ffc860', '#c03a68', '#ff9c40']; STC, TRIM, COP = '#a9a49a', '#cfc9bc', '#ffffff'
def lancet(w, h, e=2.2, cols=3, trac=True):
    """pointed stained-glass window on y=0, bottom centre at origin"""
    def half(z): zz = h-w*.95; return w/2 if z < zz else w*math.sqrt(max(0, 1-((z-zz)/(w*.95))**2*.98))-w/2 if z < h else 0
    n = max(4, int(h/.42)); Z = np.linspace(0, h*.995, n+1)
    for i in range(n):
        a, b = half(Z[i]), half(Z[i+1])
        for j in range(cols): u0, u1 = -1+2*j/cols, -1+2*(j+1)/cols; quad((u0*a, -.02, Z[i]), (u1*a, -.02, Z[i]), (u1*b, -.02, Z[i+1]), (u0*b, -.02, Z[i+1]), PLAIN, r.choice(JEWEL), emit=e*r.uniform(.5, 1.25))
    P = [(-half(z), z) for z in Z]+[(half(z), z) for z in Z[::-1]]; V = []
    for x, z in P: k = 1+.16/w*2; V += [(x, -.03, z), (x, -.24, z), (x*k, -.24, z+(.16 if z > h*.8 else 0)), (x*k, 0, z+(.16 if z > h*.8 else 0))]
    mesh(V, [(i*4+k, i*4+k+1, i*4+k+5, i*4+k+4) for i in range(len(P)-1) for k in range(3)], GRAN, TRIM, 30); box(-w/2-.2, -.34, -.2, w/2+.2, 0, 0, GRAN, TRIM, .02); pillow(-w/2-.18, -.33, w/2+.18, -.02, 0, .14, 6, 3, w)
    if trac:
        for j in range(1, cols): x = -w/2+w*j/cols; box(x-.035, -.12, 0, x+.035, -.02, h-w*.55, GRAN, TRIM, 0)
        for z in np.arange(.9, h-w*.7, .9): box(-w/2, -.07, z-.02, w/2, -.02, z+.02, IRON, IR, 0)
def rose(R, e=2.4):
    for i in range(16):
        a0, a1 = i/16*math.tau, (i+1)/16*math.tau
        for q0, q1 in ((.16, .42), (.42, .68), (.68, .95)): p = lambda a, q: (R*q*math.cos(a), -.02, R*q*math.sin(a)); quad(p(a0, q0), p(a0, q1), p(a1, q1), p(a1, q0), PLAIN, r.choice(JEWEL), emit=e*r.uniform(.6, 1.3))
        rod((R*.16*math.cos(a0), -.08, R*.16*math.sin(a0)), (R*.97*math.cos(a0), -.08, R*.97*math.sin(a0)), .05, GRAN, TRIM, 5); am = (a0+a1)/2; scroll((R*.80*math.cos(am), -.1, R*.80*math.sin(am)), R*.14, 0, math.tau, .035, r1=R*.14, layer=GRAN, col=TRIM)
    for q, w in ((.16, .05), (.42, .05), (.68, .05), (.97, .16), (1.1, .12)): scroll((0, -.1, 0), R*q, 0, math.tau, w, r1=R*q, n=40, layer=GRAN, col=TRIM)
    tri([p for i in range(12) for p in ((0, -.02, 0), (R*.16*math.cos((i+1)*.5236), -.02, R*.16*math.sin((i+1)*.5236)), (R*.16*math.cos(i*.5236), -.02, R*.16*math.sin(i*.5236)))][::-1], PLAIN, '#ffc050', emit=e*1.4)
def slope(a, b, c, d, layer, col, th=.0, snow=0., nx=8, ny=5, seed=0., bare=.0):
    """roof plane a,b (eave) c,d (ridge above b,a), with an optional lumpy snow slab"""
    a, b, c, d = map(lambda q: np.array(q, float), (a, b, c, d)); quad(a, b, c, d, layer, col); n = np.cross(b-a, d-a); n /= np.linalg.norm(n)
    if snow:
        V = []; Fc = []
        for j in range(ny+1):
            for i in range(nx+1): u, v = i/nx, .02+.96*(j/ny)*(1-bare); p = (a*(1-u)+b*u)*(1-v)+(d*(1-u)+c*u)*v; e = min(1, u/.05, (1-u)/.05)**.5*min(1, v/.08+.05)**.5*(min(1, (1-j/ny)/.12)**.5 if bare else 1); k = snow*e*(1+.45*mn.noise(Vector(p*.55)+Vector((seed, 0, 0))))*(1 if not bare else max(0, 1.1-1.5*(mn.noise(Vector(p*.35)+Vector((0, seed, 0)))+.4)*bare)); V.append(p+n*(k+.015)-np.array([0, 0, .06 if j == 0 else 0]))
        for j in range(ny):
            for i in range(nx): q = j*(nx+1)+i; Fc.append((q, q+1, q+nx+2, q+nx+1))
        mesh(V, Fc, SNOW, WHITE, 80)
def spire(cx, cy, w, z, h, n=8, layer=COPPER, col=COP, broach=True):
    """tall copper spire with flared foot, snow on the weather side"""
    prof = [(w*.74, 0), (w*.60, h*.05), (w*.47, h*.14), (w*.30, h*.45), (w*.13, h*.8), (.10, h)]; t = [math.pi/n+i/n*math.tau for i in range(n)]
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        for i in range(n):
            p = lambda q, R_, Z_: np.array((cx+R_*math.cos(t[q % n]), cy+R_*math.sin(t[q % n]), z+Z_)); a, b, c, d = p(i, r0, z0), p(i+1, r0, z0), p(i+1, r1, z1), p(i, r1, z1); quad(a, b, c, d, layer, col); m = (a+b+c+d)/4; nn = np.cross(b-a, d-a); nn /= np.linalg.norm(nn)
            if z0 < h*.3 or (i % 3 == 0): f = .92; q = lambda v, k: m+(v-m)*k+nn*.10; quad(q(a, .80), q(b, .80), m+(c-m)*.72+nn*.05, m+(d-m)*.55+nn*.05, SNOW, WHITE)
    rod((cx, cy, z+h-.4), (cx, cy, z+h+2.6), .06, IRON, '#c79a45', 6); ball((cx, cy, z+h+.4), .28, IRON, '#c79a45', n=10, rough=50); box(cx-.55, cy-.04, z+h+1.7, cx+.55, cy+.04, z+h+1.85, IRON, '#c79a45', .01)
def pinn(x, y, z, s=1.): box(x-.32*s, y-.32*s, z, x+.32*s, y+.32*s, z+1.5*s, GRAN, TRIM, .03); rod((x, y, z+1.5*s), (x, y, z+3.6*s), .34*s, GRAN, TRIM, 4, r2=.02); pillow(x-.3*s, y-.3*s, x+.3*s, y+.3*s, z+1.5*s, .22*s, 3, 3, x)
def cathedral():
    W2, LN = 12., 64.; TW = 7.6
    # west towers
    for s in (-1, 1):
        cx = s*8.2; x0, x1 = cx-TW/2, cx+TW/2; box(x0, 0, 0, x1, TW, 31, STONE, STC, 0); 
        for sx in (-1, 1):
            for sy, y in ((-1, 0), (1, TW)): 
                for z0, z1, q in ((0, 12, .85), (12, 22, .62), (22, 31, .42)): box(cx+sx*(TW/2-.7), y, z0, cx+sx*(TW/2+q), y+sy*q, z1, GRAN, TRIM, .03); pillow(min(cx+sx*(TW/2-.7), cx+sx*(TW/2+q)), min(y, y+sy*q), max(cx+sx*(TW/2-.7), cx+sx*(TW/2+q)), max(y, y+sy*q), z1, .3, 4, 4, z0)
                pinn(cx+sx*(TW/2-.1), y-sy*.1, 31)
        for z in (12, 22, 30.6): box(x0-.35, -.35, z-.25, x1+.35, TW+.35, z+.2, GRAN, TRIM, .04); [pillow(x0-.3, -.34, x1+.3, 0, z+.2, .2, 9, 2, z)]
        for M, k in ((Matrix.Translation((cx, 0, 0)), 0), (Matrix.Translation((cx+s*TW/2, TW/2, 0))@Matrix.Rotation(s*math.pi/2, 4, 'Z'), 1)):
            place(lancet, M@Matrix.Translation((0, 0, 3.2)), 1.7, 6.6, 1.9)
            for q in (-1.2, 1.2): place(lancet, M@Matrix.Translation((q, 0, 13.6)), 1.2, 6.2, 1.5, 2)
            for q in (-1.25, 1.25):
                place(lancet, M@Matrix.Translation((q, 0, 23.4)), 1.35, 5.6, .55, 2, False)
                for z in np.arange(23.7, 28, .45): B = M@Matrix.Translation((q, 0, 0)); place(box, B, -.62, -.16, z, .62, -.02, z+.12, BOARD, '#7a6a55', 0)
            if k == 0:
                def clock():
                    n = 32; tri([p for i in range(n) for p in ((0, -.42, 0), (1.35*math.cos(i/n*math.tau), -.42, 1.35*math.sin(i/n*math.tau)), (1.35*math.cos((i+1)/n*math.tau), -.42, 1.35*math.sin((i+1)/n*math.tau)))], PLAIN, '#ffd9a0', emit=3.2); scroll((0, -.44, 0), 1.42, 0, math.tau, .10, r1=1.42, n=36, layer=IRON, col='#c79a45')
                    for i in range(12): a = i/12*math.tau; rod((1.05*math.cos(a), -.45, 1.05*math.sin(a)), (1.25*math.cos(a), -.45, 1.25*math.sin(a)), .035, IRON, IR, 4)
                    rod((0, -.47, 0), (.62, -.47, .45), .05, IRON, IR, 4); rod((0, -.47, 0), (-.25, -.47, 1.05), .035, IRON, IR, 4)
                place(clock, M@Matrix.Translation((0, 0, 21.2)))
        spire(cx, TW/2, TW, 31.2, 27)
    # centre: nested portal, gallery, rose, gable
    box(-4.5, .8, 0, 4.5, 3, 23, STONE, STC, 0); mesh([(-4.5, .8, 23), (4.5, .8, 23), (0, .8, 29.5), (-4.5, 2.2, 23), (4.5, 2.2, 23), (0, 2.2, 29.5)], [(0, 1, 2), (4, 3, 5), (0, 2, 5, 3), (2, 1, 4, 5)], STONE, STC, 10); [rod((s*4.6, .6, 23), (0, .6, 29.8), .22, GRAN, TRIM, 6) for s in (-1, 1)]; [slope((s*4.7, .5, 23.1), (s*4.7, 2.4, 23.1), (0, 2.4, 29.9), (0, .5, 29.9), GRAN, TRIM, snow=.18, nx=3) if s > 0 else slope((s*4.7, 2.4, 23.1), (s*4.7, .5, 23.1), (0, .5, 29.9), (0, 2.4, 29.9), GRAN, TRIM, snow=.18, nx=3) for s in (-1, 1)]
    place(rose, Matrix.Translation((0, .72, 16.6)), 3.1); place(lancet, Matrix.Translation((0, .78, 23.6)), 1.3, 3.0, 2.2, 2)
    for i in range(7): x = -3.6+i*1.2; place(lancet, Matrix.Translation((x, .78, 9.4)), .72, 2.6, 1.7, 1, False)
    for z in (8.8, 12.5): box(-4.5, .45, z-.15, 4.5, .9, z+.15, GRAN, TRIM, .03); pillow(-4.5, .45, 4.5, .8, z+.15, .2, 10, 2, z)
    for k in range(5):                               # receding arches
        hw = 2.9-.34*k; y = -.7+.32*k; zz = 4.2; P = [(-hw, y, 0), (-hw, y, zz)]+[(-hw+2*hw*(1-math.cos(a))/2, y, zz+hw*1.25*math.sin(a)) for a in np.linspace(.2, math.pi-.2, 9)]+[(hw, y, zz), (hw, y, 0)]; pipe(P, .20 if k % 2 == 0 else .13, GRAN, TRIM if k % 2 == 0 else '#8f8a80', 1)
        [lathe([(.16, 0), (.12, .3), (.12, 3.7), (.2, 4.1), (.2, 4.25)], GRAN, TRIM, 8, (s*hw, y+.15, 0)) for s in (-1, 1)]
    quad((-1.55, .72, 0), (1.55, .72, 0), (1.55, .72, 4.1), (-1.55, .72, 4.1), PLANK, '#7a3a22', rough=130); [box(s*.02, .6, 0, s*1.5, .72, 4.0, PLANK, '#6d3220', .02) for s in (-1, 1)]; [box(s*.1, .56, z, s*1.4, .62, z+.12, IRON, IR, .01) for s in (-1, 1) for z in (.7, 2.0, 3.3)]; quad((-1.5, .7, 4.15), (1.5, .7, 4.15), (.9, .7, 5.8), (-.9, .7, 5.8), PLAIN, '#ffb050', emit=2.4)
    for x, z in ((-4.7, 0), (4.7, 0)): pinn(x, -.4, 8.6, 1.0); box(x-.45, -.9, 0, x+.45, .8, 8.6, GRAN, TRIM, .04)
    for i in range(4): box(-5.2-.0+i*.5, -3.2+i*.55, 0, 5.2-i*.5, .8, .16*(i+1), GRAN, '#a9a6a0', .03)
    # nave, aisles, transept, choir
    def body(x0, y0, x1, y1, h, col=STC): box(x0, y0, 0, x1, y1, h, STONE, col, 0)
    body(-7.2, 3, 7.2, 58, 19); body(-12, 7, 12, 54, 8.6)
    for s in (-1, 1):
        a = lambda y0, y1: (slope((s*8., y0, 18.6), (s*8., y1, 18.6), (0, y1, 28), (0, y0, 28), COPPER, COP, snow=.34, nx=22, ny=6, bare=.35, seed=s*3) if s > 0 else slope((s*8., y1, 18.6), (s*8., y0, 18.6), (0, y0, 28), (0, y1, 28), COPPER, COP, snow=.34, nx=22, ny=6, bare=.35, seed=s*3)); a(3, 58)
        (slope((12.5, 7, 8.4), (12.5, 54, 8.4), (7.2, 54, 13), (7.2, 7, 13), COPPER, COP, snow=.36, nx=22, ny=4, seed=4) if s > 0 else slope((-12.5, 54, 8.4), (-12.5, 7, 8.4), (-7.2, 7, 13), (-7.2, 54, 13), COPPER, COP, snow=.36, nx=22, ny=4, seed=5))
        for i in range(8):
            y = 10.5+i*5.7
            if 30 < y < 42: continue
            place(lancet, Matrix.Translation((s*12, y, 2.2))@Matrix.Rotation(s*math.pi/2, 4, 'Z'), 1.9, 5.4, 2.1); place(lancet, Matrix.Translation((s*7.2, y, 13.6))@Matrix.Rotation(s*math.pi/2, 4, 'Z'), 1.5, 4.4, 1.7, 2)
            yb = y+2.85; box(s*12, yb-.45, 0, s*13.7, yb+.45, 6.2, GRAN, TRIM, .04); box(s*12, yb-.4, 6.2, s*13.2, yb+.4, 9.4, GRAN, TRIM, .04); pillow(min(s*12, s*13.7), yb-.45, max(s*12, s*13.7), yb+.45, 6.2, .3, 4, 3, i); pinn(s*12.8, yb, 9.4); pipe([(s*12.6, yb, 10.4), (s*10.6, yb, 13.6), (s*8.6, yb, 15.4), (s*7.2, yb, 16.0)], .24, GRAN, TRIM)
        body(min(0, s*14.4), 31, max(0, s*14.4), 41, 18.4); 
        A = [(s*14.4, 31, 18.4), (s*14.4, 41, 18.4), (s*14.4, 36, 26.6)]; tri(A if s > 0 else A[::-1], STONE, STC)
        for y0, y1 in ((30.6, 36), (41.4, 36)): v = [(0, y0, 18), (s*14.9, y0, 18), (s*14.9, 36, 27), (0, 36, 27)]; v = v if (s > 0) == (y0 < 36) else [v[1], v[0], v[3], v[2]]; slope(*v, COPPER, COP, snow=.34, nx=10, ny=6, bare=.3, seed=y0)
        place(lancet, Matrix.Translation((s*14.4, 36, 4))@Matrix.Rotation(s*math.pi/2, 4, 'Z'), 3.4, 12.5, 2.3, 5); [pinn(s*14.2, y, 18.4) for y in (31.2, 40.8)]
    for i in range(7):                               # polygonal choir
        a0, a1 = -math.pi/2+math.pi*i/7+math.pi/2, -math.pi/2+math.pi*(i+1)/7+math.pi/2; p = lambda a, z, R=7.2: (R*math.cos(a), 57.5+R*.85*math.sin(a), z); quad(p(a1, 0), p(a0, 0), p(a0, 19), p(a1, 19), STONE, STC) if 0 else quad(p(a0, 0), p(a1, 0), p(a1, 19), p(a0, 19), STONE, STC); slope(p(a0, 18.7, 7.9), p(a1, 18.7, 7.9), (0, 57.5, 28), (0, 57.5, 28.01), COPPER, COP, snow=.3, nx=3, ny=4); m = (a0+a1)/2; q = p(m, 0, 7.22); place(lancet, Matrix.Translation((q[0]*.985, 57.5+(q[1]-57.5)*.985, 6))@Matrix.Rotation(m+math.pi/2, 4, 'Z'), 1.5, 9, 1.8, 2)
    spire(0, 36, 4.2, 26.5, 22); lathe([(2.6, 25.2), (2.6, 26.6)], GRAN, TRIM, 8, (0, 36, 0))
def stave():
    """triple-nave stave church: ambulatory, tiers of shingled roofs, dragon heads, tarred timber"""
    tar, ro = '#8d6a4c', '#7c6b5c'
    def tier(hw, hl, z0, z1, rise, over, gable=True, sn=.26, ov2=.5):
        box(-hw, -hl, z0, hw, hl, z1, TAR, tar, .03)
        if gable:
            for s in (-1, 1):
                A = [(-hw, s*hl, z1), (hw, s*hl, z1), (0, s*hl, z1+rise*hw/(hw+over))]; tri(A if s < 0 else A[::-1], TAR, tar); e = (s*(hw+over), z1-rise*over/(hw+over)*1.0)
                v = [(e[0], -hl-ov2, e[1]), (e[0], hl+ov2, e[1]), (0, hl+ov2, z1+rise), (0, -hl-ov2, z1+rise)]; v = v if s > 0 else [v[1], v[0], v[3], v[2]]; slope(*v, SHING, ro, snow=sn, nx=max(6, int(hl*2.4)), ny=7, bare=.4, seed=z0+s); quad(*[np.array(q)-[0, 0, .09] for q in (v[1], v[0], v[3], v[2])], BOARD, tar)
                for y in (-hl-ov2, hl+ov2): rod((e[0], y, e[1]-.05), (0, y, z1+rise+.02), .09, BOARD, '#a08060', 4)
            for y, s in ((-hl-ov2, -1), (hl+ov2, 1)): dragon(y, s, z1+rise)
            pillow_ = [(0, y, z1+rise+.05) for y in np.linspace(-hl-ov2, hl+ov2, 12)]; pipe(pillow_, .13, BOARD, tar); K.pipe
        else: pass
    def dragon(y, s, z): P = [(0, y-s*.3, z-.1), (0, y+s*.35, z+.25), (0, y+s*.7, z+.75), (0, y+s*.75, z+1.25), (0, y+s*1.1, z+1.55), (0, y+s*1.5, z+1.45)]; pipe(P, .11, BOARD, '#a08060', 1, taper=[1.2, 1.3, 1.1, .9, .9, .35]); rod((0, y+s*1.0, z+1.55), (0, y+s*.75, z+1.85), .05, BOARD, '#a08060', 5, r2=.01)
    def skirt(hw, hl, z0, rise, hw1, hl1, sn=.26):   # hipped lean-to roof between two tiers
        z1 = z0+rise; c0 = [(-hw, -hl, z0), (hw, -hl, z0), (hw, hl, z0), (-hw, hl, z0)]; c1 = [(-hw1, -hl1, z1), (hw1, -hl1, z1), (hw1, hl1, z1), (-hw1, hl1, z1)]
        for i in range(4): j = (i+1) % 4; slope(c0[i], c0[j], c1[j], c1[i], SHING, ro, snow=sn, nx=14, ny=4, bare=.25, seed=z0+i); quad(*[np.array(q)-[0, 0, .1] for q in (c0[j], c0[i], c1[i], c1[j])], BOARD, tar)
    # gallery with arcade, lit from inside
    for i in range(5): box(-6.9-.0-(4-i)*.0, -9.4, 0, 6.9, 9.4, .5, STONE, '#aaa49a', .05) if i == 0 else None
    box(-5.2, -7.6, .5, 5.2, 7.6, 3.6, TAR, '#a5784e', 0)
    for (ax, ay, bx, by, n) in ((-6.6, -9., 6.6, -9., 11), (6.6, -9., 6.6, 9., 15), (6.6, 9., -6.6, 9., 11), (-6.6, 9., -6.6, -9., 15)):
        a, b = np.array((ax, ay, 0.)), np.array((bx, by, 0.)); d = (b-a)/n; nrm = np.array((d[1], -d[0], 0)); nrm /= np.linalg.norm(nrm)
        for i in range(n):
            p, q = a+d*i, a+d*(i+1); rod(p+[0, 0, .5], p+[0, 0, 3.05], .09, BOARD, tar, 7); door = (i == n//2 and n == 11)
            if not door: V = [p+[0, 0, .5], q+[0, 0, .5], q+[0, 0, 1.45], p+[0, 0, 1.45]]; quad(*V, TAR, tar); quad(*[v-nrm*.07 for v in V[::-1]], TAR, tar)
            m = 7; P = [p+d*(1-math.cos(t))/2+[0, 0, 2.2+.62*math.sin(t)] for t in np.linspace(0, math.pi, m)]; top = [p+d*(1-math.cos(t))/2*1.+[0, 0, 3.1] for t in np.linspace(0, math.pi, m)]
            for k in range(m-1): quad(P[k], P[k+1], top[k+1], top[k], TAR, tar); quad(P[k+1]-nrm*.07, P[k]-nrm*.07, top[k]-nrm*.07, top[k+1]-nrm*.07, TAR, tar)
            if i % 3 == 1: o = p+d*.5-nrm*.5; octa(o+[0, 0, 2.3], .07, '#ffb050', 13); LT.append((*(CC+np.array((o[0], o[1], 2.2))), '#ff9a40', 2.0, 7))
    skirt(7.3, 9.7, 3.0, 1.9, 4.9, 7.2); box(-4.7, -7., 3.6, 4.7, 7., 7.2, TAR, tar, 0)
    for s in (-1, 1):
        for y in (-5.4, -2.7, 0, 2.7, 5.4): scroll((s*4.73, y, 6.1), .26, 0, math.tau, .05, 'yz', BOARD, '#a08060', r1=.26); M_ = Matrix.Translation((s*4.72, y, 6.1))@Matrix.Rotation(s*math.pi/2, 4, 'Z'); n = 10; P = [M_@Vector((.24*math.cos(i/n*math.tau), -.01, .24*math.sin(i/n*math.tau))) for i in range(n)]; tri([q for i in range(n) for q in (M_@Vector((0, -.01, 0)), P[i], P[(i+1) % n])], PLAIN, '#ffa040', emit=3.4)
    tier(4.7, 7., 7.0, 7.4, 4.6, .7); tier(3.0, 4.6, 9.6, 12.2, 3.6, .55); tier(1.6, 1.6, 14.2, 16.2, 0, 0, False); skirt(2.0, 2.0, 16.0, 1.5, 1.05, 1.05, .16); box(-1.0, -1.0, 17.3, 1.0, 1.0, 19.0, TAR, tar, 0); spire(0, 0, 2.5, 18.9, 7.5, 4, SHING, ro); [quad(*[Matrix.Rotation(a, 4, 'Z')@Vector(q) for q in ((-.35, -1.02, 17.6), (.35, -1.02, 17.6), (.35, -1.02, 18.6), (-.35, -1.02, 18.6))], PLAIN, '#ff9c3c', emit=1.6) for a in (0, 1.571, 3.142, 4.712)]
    # west porch with carved portal, east chancel
    box(-1.9, -10.6, .5, 1.9, -9.0, 3.4, TAR, tar, 0); quad((-.8, -10.63, .5), (.8, -10.63, .5), (.8, -10.63, 2.9), (-.8, -10.63, 2.9), PLANK, '#8a4a2a'); place(tier, Matrix.Translation((0, -9.8, 0)), 1.9, .9, .5, 3.4, 2.4, .5, True, .22, .35); [pipe([(s*.95, -10.7, .5), (s*1.0, -10.7, 2.2), (s*.7, -10.7, 2.9), (0, -10.7, 3.3)], .10, BOARD, '#b08a62') for s in (-1, 1)]; lant(-1.35, -11.0, 2.2, .8); lant(1.35, -11.0, 2.2, .8); LT.append((*(CC+np.array((0, -11.6, 2.4))), '#ffa850', 5, 13)); [box(-1.6+i*.0, -11.5+i*.3, 0, 1.6, -10.4, .17*(i+1), STONE, '#aaa49a', .03) for i in range(3)]
    place(tier, Matrix.Translation((0, 9.6, 0)), 2.6, 3.0, .5, 6.0, 3.6, .6, True, .26, .4); ap = 13.0; lathe([(2.0, .5), (2.0, 4.4)], TAR, tar, 12, (0, ap, 0)); lathe([(2.5, 4.2), (0, 7.4)], SHING, ro, 12, (0, ap, 0)); lathe([(2.55, 4.22), (2.3, 4.8), (1.1, 6.2), (.3, 7.2)], SNOW, WHITE, 12, (0, ap, .06)); rod((0, ap, 7.2), (0, ap, 9), .06, IRON, IR, 5)
    blob((0, 0, -.35), 12.5, .55, 3, 36, 6, rough=.12, sq=3.)
def lant(x, y, z, s=1., e=11):
    A = lambda r_, q: [(x+r_*s*math.cos(i/6*math.tau), y+r_*s*math.sin(i/6*math.tau), z+q*s) for i in range(6)]; a, b, c, d = A(.09, 0), A(.17, .42), A(.21, .44), A(.05, .62)
    for i in range(6): j = (i+1) % 6; quad(a[i], a[j], b[j], b[i], PLAIN, '#ffb462', emit=e); rod(a[i], b[i], .010*s, IRON, IR, 4); quad(c[i], c[j], d[j], d[i], IRON, IR)
    rod((x, y, z+.6*s), (x, y, z+.95*s), .015, IRON, IR, 5); pillow(x-.17*s, y-.17*s, x+.17*s, y+.17*s, z+.50*s, .16*s, 4, 4, 1.)
def lighthouse():
    lathe([(4.2, 0), (3.9, 1.6), (3.9, 2.0), (0, 2.0)], STONE, '#aaa49a', 20, ang=25); lathe([(3.8, 2.0), (3.4, 2.35), (2.4, 2.45)], SNOW, WHITE, 24)
    P = [(2.1, 2.0), (1.95, 5.2)], [(1.95, 5.2), (1.8, 8.4)], [(1.8, 8.4), (1.65, 11.6)], [(1.65, 11.6), (1.5, 14.2)]
    for i, p in enumerate(P): lathe(p, PLAST, '#e8e2d6' if i % 2 == 0 else '#b02a1e', 24)
    lathe([(1.5, 14.1), (2.2, 14.6), (2.2, 14.8), (0, 14.8)], IRON, '#2c2f33', 20); [rod((2.1*math.cos(a), 2.1*math.sin(a), 14.8), (2.1*math.cos(a), 2.1*math.sin(a), 15.8), .03, IRON, IR, 4) for a in np.arange(16)/16*math.tau]; scroll((0, 0, 0), .01, 0, 1, .01) if 0 else None; pipe([(2.1*math.cos(a), 2.1*math.sin(a), 15.8) for a in np.arange(24)/24*math.tau], .035, IRON, IR, cyc=True)
    lathe([(1.05, 14.8), (1.05, 17.0)], PLAIN, '#ffe9c0', 12, emit=9); [rod((1.08*math.cos(a), 1.08*math.sin(a), 14.8), (1.08*math.cos(a), 1.08*math.sin(a), 17.0), .045, IRON, '#b02a1e', 4) for a in np.arange(12)/12*math.tau]; lathe([(1.4, 16.95), (1.25, 17.3), (.3, 18.4), (0, 18.6)], IRON, '#b02a1e', 16); lathe([(1.38, 17.05), (1.1, 17.75), (.35, 18.5), (0, 18.7)], SNOW, WHITE, 16); rod((0, 0, 18.5), (0, 0, 20), .04, IRON, IR, 5)
    for i, z in enumerate((4.2, 7.6, 11.)): a = i*1.9-1.2; M_ = Matrix.Rotation(a, 4, 'Z'); q = 2.02-.05*i-.03*z/3; quad(*[M_@Vector(p) for p in ((-.3, -q, z), (.3, -q, z), (.3, -q+.05, z+.9), (-.3, -q+.05, z+.9))], PLAIN, '#ffb050', emit=3)
def drawbridge():
    """white timber double-leaf bridge over the canal mouth: portals span the quay road (road runs along x, centre y=0)"""
    c = '#e4ded0'
    for s in (-1, 1):
        x = s*8.6
        for t in (-1, 1):
            y = t*9.6; box(x-.32, y-.32, 0, x+.32, y+.32, 8.2, PLAIN, c, .03); box(x-.55, y-.55, 0, x+.55, y+.55, 1.1, GRAN, '#a9a6a0', .05); pillow(x-.55, y-.55, x+.55, y+.55, 1.1, .22, 5, 5, y); rod((x, y, 6.2), (x, y-t*2.0, 8.0), .12, PLAIN, c, 4); lant(x-s*.0, y-t*.75, 4.0, 1.3); box(x-.05, y-t*.35, 5.0, x+.05, y-t*.8, 5.1, IRON, IR, .01); LT.append((CB[0]+x, CB[1]+y-t*.8, 4.3, '#ffb469', 6, 17))
            box(x-7.5*s, y-t*.25-.2, 8.55, x+6.2*s, y-t*.25+.2, 9.05, PLAIN, c, .03); box(x+4.6*s, y-t*.25-.55, 8.2, x+6.4*s, y-t*.25+.55, 9.4, PLAIN, '#8f2a1e', .04); [rod((x-7.2*s, y-t*.25, 8.6), (x-7.2*s, y-t*.25, 1.0), .03, IRON, IR, 4)]; pillow(min(x-7.5*s, x+6.2*s), y-t*.25-.2, max(x-7.5*s, x+6.2*s), y-t*.25+.2, 9.05, .18, 20, 3, x+y)
            [octa((x-7.5*s+13.7*s*i/22, y-t*.25-t*.0, 8.48), .055, '#ffc277', 9) for i in range(23)]
        box(x-.28, -9.6, 7.9, x+.28, 9.6, 8.5, PLAIN, c, .03); pillow(x-.28, -9.6, x+.28, 9.6, 8.5, .22, 3, 26, 3.); [rod((x, y, 7.9), (x, y+1.2*q, 6.9), .07, PLAIN, c, 4) for y in (-3, 3) for q in (-1, 1)] if 0 else None
        P = [(x-s*.34, -9.2+18.4*i/40, 7.75-.38*abs(math.sin(i/40*math.pi*5))) for i in range(41)]; pipe(P, .09, FIR, '#5c7a58', 0); [octa((p[0]-s*.07, p[1], p[2]-.03), .045, '#ffc277', 9) for p in P]; star((x-s*.4, 0, 7.0), .62)
        LT.append((CB[0]+x, CB[1], 7.0, '#ffc277', 4, 16))
def star(p, r_, col='#ffd9a0', e=10):
    D = [np.array((math.sin(b)*math.cos(a), math.sin(b)*math.sin(a), math.cos(b))) for b, n in ((0, 1), (math.pi/4, 6), (math.pi/2, 8), (3*math.pi/4, 6), (math.pi, 1)) for a in [i/n*math.tau for i in range(n)]]
    for d in D:
        q = Vector(d).to_track_quat('Z', 'Y').to_matrix(); c = [np.array(q@Vector((math.cos(a)*r_*.27, math.sin(a)*r_*.27, r_*.32))) for a in (0, 1.571, 3.142, 4.712)]
        for i in range(4): tri(np.array([c[i], c[(i+1) % 4], d*r_])+np.array(p), PLAIN, col, emit=e*(.55 if i % 2 else 1.))
def gate(half=8.0):
    """town gate: the road runs through a round arch under a brick tower (road along y)"""
    th = 3.2; H = 8.2; R = half; top = 13.6; n = 14
    for sy in (-1, 1):
        y = sy*th; P = [(-R*math.cos(a), y, 1.9+(H-1.9)*math.sin(a)) for a in np.linspace(0, math.pi, n)]; P = [(-R, y, 0)]+P+[(R, y, 0)]; x1 = R+3.4; T_ = [(-x1+2*x1*i/(len(P)-1), y, top) for i in range(len(P))]
        for i in range(len(P)-1): q = (P[i], P[i+1], T_[i+1], T_[i]); quad(*(q if sy < 0 else (q[1], q[0], q[3], q[2])), BRICK, '#a9705c')
        for s in (-1, 1): q = ((s*R, y, 0), (s*x1, y, 0), (s*x1, y, top), (s*R, y, 0.01)); 
        tri([(-x1, y, 0), (-R, y, 0), (-x1, y, top)] if sy < 0 else [(-R, y, 0), (-x1, y, 0), (-x1, y, top)], BRICK, '#a9705c'); tri([(R, y, 0), (x1, y, 0), (x1, y, top)] if sy < 0 else [(x1, y, 0), (R, y, 0), (x1, y, top)], BRICK, '#a9705c')
        pipe([(p[0]*1.02, y+sy*.06, p[2]*1.02) for p in P], .34, GRAN, TRIM, 1); box(-x1-.25, y-.2, top-.5, x1+.25, y+sy*.35, top-.05, GRAN, TRIM, .04); pillow(-x1-.2, min(y, y+sy*.35), x1+.2, max(y, y+sy*.35), top-.05, .22, 24, 3, y)
        for i in range(12): x = -x1+.5+i*(2*x1-1)/11; box(x-.55, y-.3, top, x+.35, y+.3, top+1.1, BRICK, '#a9705c', .02); pillow(x-.55, y-.3, x+.35, y+.3, top+1.1, .2, 4, 3, x)
        P = [(-R*.93*math.cos(a), y+sy*.42, 1.9+(H-2.5)*math.sin(a)) for a in np.linspace(.15, math.pi-.15, 40)]; pipe(P, .12, FIR, '#5c7a58', 0); [octa((p[0], p[1]+sy*.1, p[2]), .055, '#ffc277', 9) for p in P]
        [(lant(s*(R+1.6), y+sy*.8, 3.6, 1.4), box(s*(R+1.6)-.04, y, 4.95, s*(R+1.6)+.04, y+sy*.85, 5.03, IRON, IR, .01), LT.append((s*(R+1.6), y+sy*1.1, 3.8, '#ffb469', 6, 15, 'g'))) for s in (-1, 1)]
    A = np.linspace(0, math.pi, n); P = [(-R, 0)]+[(-R*math.cos(a), 1.9+(H-1.9)*math.sin(a)) for a in A]+[(R, 0)]
    for (xa, za), (xb, zb) in zip(P, P[1:]): quad((xa, th, za), (xb, th, zb), (xb, -th, zb), (xa, -th, za), BRICK, '#94604e') if 0 else quad((xa, -th, za), (xa, th, za), (xb, th, zb), (xb, -th, zb), BRICK, '#94604e')
    for s in (-1, 1): x1 = s*(R+3.4); q = ((x1, -th, 0), (x1, th, 0), (x1, th, top), (x1, -th, top)); quad(*(q if s > 0 else (q[1], q[0], q[3], q[2])), BRICK, '#a9705c')
    quad((-R-3.4, -th, top), (R+3.4, -th, top), (R+3.4, th, top), (-R-3.4, th, top), GRAN, '#a9a6a0'); pillow(-R-3.2, -th+.3, R+3.2, th-.3, top, .3, 24, 6, 5.)
    tw = 3.9; box(-tw, -3.0, top, tw, 3.0, 22, BRICK, '#a9705c', 0)
    for z in (17.6, 21.7): box(-tw-.2, -3.2, z, tw+.2, 3.2, z+.35, GRAN, TRIM, .03); pillow(-tw-.18, -3.18, tw+.18, 3.18, z+.35, .12, 10, 8, z) if z < 20 else None
    for a in (0, math.pi):
        M_ = Matrix.Rotation(a, 4, 'Z'); [place(lancet, M_@Matrix.Translation((x, -3.0, 14.2)), .8, 2.6, 2.4, 2, False) for x in (-2, 0, 2)]
        def clock():
            n = 32; tri([p for i in range(n) for p in ((0, -3.1, 0), (1.3*math.cos(i/n*math.tau), -3.1, 1.3*math.sin(i/n*math.tau)), (1.3*math.cos((i+1)/n*math.tau), -3.1, 1.3*math.sin((i+1)/n*math.tau)))], PLAIN, '#ffd9a0', emit=3.4); scroll((0, -3.12, 0), 1.38, 0, math.tau, .11, r1=1.38, n=36, layer=IRON, col='#c79a45'); [rod((1.0*math.cos(b), -3.13, 1.0*math.sin(b)), (1.2*math.cos(b), -3.13, 1.2*math.sin(b)), .04, IRON, IR, 4) for b in np.arange(12)/12*math.tau]; rod((0, -3.15, 0), (.6, -3.15, .4), .05, IRON, IR, 4); rod((0, -3.15, 0), (-.2, -3.15, 1.0), .035, IRON, IR, 4)
        place(clock, M_@Matrix.Translation((0, 0, 19.8)))
    P = [(-tw-.5, -3.5), (tw+.5, -3.5), (tw+.5, 3.5), (-tw-.5, 3.5)]; Q = [(-1.3, -1.2), (1.3, -1.2), (1.3, 1.2), (-1.3, 1.2)]
    for i in range(4): j = (i+1) % 4; slope((*P[i], 21.9), (*P[j], 21.9), (*Q[j], 26.4), (*Q[i], 26.4), COPPER, COP, snow=.24, nx=8, ny=5, bare=.3, seed=i)
    lathe([(1.5, 26.3), (1.5, 26.7), (1.2, 26.8), (1.2, 28.6), (1.6, 28.8), (1.3, 29.6), (.5, 30.4), (.12, 32.5)], COPPER, COP, 8); [box(1.0*math.cos(a)-.18, 1.0*math.sin(a)-.18, 27, 1.0*math.cos(a)+.18+.12*math.cos(a), 1.0*math.sin(a)+.18+.12*math.sin(a), 28.3, PLAIN, '#ffb050', 0, emit=2.4) for a in np.arange(4)*1.571]; rod((0, 0, 32.3), (0, 0, 34.4), .05, IRON, '#c79a45', 5); ball((0, 0, 32.9), .2, IRON, '#c79a45', n=8)
def portal():
    """stone tunnel mouth for the trams at the map edge, faces -y"""
    box(-6, 0, 0, -2.4, 5, 7, STONE, '#aaa49a', .05); box(2.4, 0, 0, 6, 5, 7, STONE, '#aaa49a', .05); box(-2.4, 0, 5.2, 2.4, 5, 7, STONE, '#aaa49a', .05); quad((-2.4, 4.6, 0), (2.4, 4.6, 0), (2.4, 4.6, 5.2), (-2.4, 4.6, 5.2), PLAIN, '#050608'); pillow(-6, 0, 6, 5, 7, .45, 16, 8, 4.); lant(0, -.4, 5.6, 1.2)
BUILD = [('cathedral', cathedral, L['cath']['x'], L['cath']['z'], 0.), ('stave', stave, *L['church'], math.radians(-62)), ('lighthouse', lighthouse, 205., 338., 0.), ('drawbridge', drawbridge, -103., 141., 0.), ('gate', gate, *L['gate'][:2], L['gate'][2]), ('portal', portal, -348., 152.6, math.pi/2), ('portal', portal, 346., 152.6, -math.pi/2)]
only = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []; A = {}; CB = (-103., -141.); Gt = GLB()
for i, (n, f, x, z, a) in enumerate(BUILD):
    if only and n not in only: continue
    M_ = Matrix.Translation((x, -z, 0))@Matrix.Rotation(a, 4, 'Z'); m0 = len(LT); CC = np.array((0., 0., 0.)); K.parts.clear(); f()
    for k in range(m0, len(LT)): l = LT[k]; p = Vector(l[:3]) if n != 'drawbridge' else Vector((l[0]-CB[0], l[1]-CB[1], l[2])); p = M_@p; LT[k] = (p.x, p.z, -p.y, *l[3:6])
    P, N, C, M = [np.concatenate(q) for q in zip(*K.parts)]; R_ = np.array(M_)[:3, :3]; W_ = P@R_.T+np.array(M_)[:3, 3]; A[f'{i}_P'] = F3(W_).astype(np.float32); A[f'{i}_N'] = F3(N@R_.T).astype(np.float32); A[f'{i}_C'] = C.astype(np.uint8); A[f'{i}_M'] = M.astype(np.uint8); print(n, len(P)//3)
    if n not in Gt.__dict__: Gt.mesh(n, [dict(P=F3(P), N=F3(N), C=C, M=M, I=np.arange(len(P)), mat=0)])
for s in (-1, 1):                                    # floodlights on the cathedral
    for y in (-2, 14, 26, 46): LT.append((L['cath']['x']+s*17, .6, L['cath']['z']-y, '#ffa24a', 7, 26))
LT += [(L['cath']['x'], .8, L['cath']['z']+7, '#ffae5c', 8, 26), (L['cath']['x']-8, 1., L['cath']['z']+5, '#ffae5c', 7, 30), (L['cath']['x']+8, 1., L['cath']['z']+5, '#ffae5c', 7, 30)]
for a in np.arange(5)*1.2566: LT.append((L['church'][0]+15*math.cos(a), .7, L['church'][1]+15*math.sin(a), '#ff9c4a', 4.5, 20))
if not only: np.savez_compressed(WORK+'land.npz', **A); json.dump(LT, open(WORK+'land_lights.json', 'w'))
Gt.save(WORK+'land.glb'); print('LAND lights', len(LT))
