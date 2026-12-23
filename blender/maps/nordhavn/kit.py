"""Stage (Blender): facade modules, street furniture, trees, stalls, ships, tram -> kit.glb.  Models face -Y (= +Z in game)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kitlib import *; import kitlib as K
ONLY = [a for a in sys.argv[sys.argv.index('--')+1:]] if '--' in sys.argv else []
TR = '#ffffff'                                       # tinted parts carry white
# ---------------- windows and doors: y=0 is the wall face, origin bottom centre of the opening
def frame(w, h, nx, nz, t=.10, dep=.13, head=.16, col=TR, arch=0, sill=True, snow=True):
    z1 = h
    for s in (-1, 1): box(s*w/2, -dep, -.02, s*(w/2+t), .02, h+(0 if not arch else -w/2*arch), PLAIN, col, .014, tint=1, rough=120)
    if not arch: box(-w/2-t-.03, -dep-.03, h, w/2+t+.03, .02, h+head, PLAIN, col, .02, tint=1, rough=120)
    else:
        n = 9; r = w/2; zz = h-r*arch; A = np.linspace(0, math.pi, n); V = []; Fc = []
        for a in A:
            for q, y in ((r, 0), (r, -dep), (r+t, -dep), (r+t, .02)): V.append((q*math.cos(a), y, zz+q*arch*math.sin(a)))
        for i in range(n-1):
            for k in range(3): a = i*4+k; Fc.append((a, a+4, a+5, a+1))
        mesh(V, Fc, PLAIN, col, 30, tint=1, rough=120)
    if sill: box(-w/2-t-.06, -dep-.10, -.10, w/2+t+.06, .02, -.01, PLAIN, col, .02, tint=1, rough=120)
    if snow and sill: pillow(-w/2-t-.03, -dep-.09, w/2+t+.03, -.02, -.01, .10, 7, 3, seed=w*7)
    if snow and not arch: pillow(-w/2-t, -dep-.02, w/2+t, 0, h+head, .11, 7, 3, seed=w*9)
    y = -.045; b = .022
    for s in (-1, 1): box(s*w/2, y-.02, 0, s*(w/2-.055), y+.03, h-(w/2*arch if arch else 0), PLAIN, '#efe9dc', 0)
    box(-w/2, y-.02, 0, w/2, y+.03, .06, PLAIN, '#efe9dc', 0); box(-w/2, y-.02, h-.055, w/2, y+.03, h, PLAIN, '#efe9dc', 0) if not arch else None
    for i in range(1, nx): x = -w/2+w*i/nx; q = .034 if nx % 2 == 0 and i == nx//2 else b; box(x-q/1, y-.02, .05, x+q, y+.02, h-.05, PLAIN, '#efe9dc', 0)
    for i in range(1, nz): z = h*i/nz; box(-w/2+.05, y-.015, z-b*.7, w/2-.05, y+.02, z+b*.7, PLAIN, '#efe9dc', 0)
def w_case(): frame(1.0, 1.5, 2, 3); pane(-.5, 0, .5, 1.5, -.03, 0); done('w_case', .5, ground=False)
def w_tall():
    frame(1.1, 1.9, 2, 4, .13, .15, .2); box(-.86, -.26, 2.1, .86, .02, 2.2, PLAIN, TR, .02, tint=1); pillow(-.84, -.25, .84, -.0, 2.2, .13, 8, 3, 3.); pane(-.55, 0, .55, 1.9, -.03, 0); done('w_tall', .5, ground=False)
def w_shut():
    frame(.95, 1.4, 2, 3, .06, .08, .10); pane(-.475, 0, .475, 1.4, -.03, 0)
    for s in (-1, 1):
        box(s*.56, -.07, 0, s*1.02, -.02, 1.42, PLANK, '#ffffff', .01, tint=2); 
        for z in (.2, 1.15): box(s*.58, -.095, z, s*1.0, -.06, z+.09, PLAIN, '#dddddd', .008, tint=2)
    done('w_shut', .5, ground=False)
def w_arch(): frame(.95, 1.75, 2, 4, .12, .14, .1, arch=1.); pane(-.475, 0, .475, 1.75, -.03, 0, arch=1.); done('w_arch', .5, ground=False)
def w_small(): frame(.62, .72, 2, 2, .08, .10, .09); pane(-.31, 0, .31, .72, -.03, 0); done('w_small', .4, ground=False)
def w_shop():
    w, h = 2.3, 2.0; box(-w/2-.16, -.22, -.62, w/2+.16, .02, -.06, PLANK, '#ffffff', .02, tint=2); 
    for s in (-1, 1): box(s*(w/2), -.26, -.62, s*(w/2+.17), .02, h+.05, PLAIN, '#ffffff', .02, tint=2)
    box(-w/2-.22, -.34, h+.02, w/2+.22, .02, h+.42, PLAIN, '#ffffff', .03, tint=2); box(-w/2-.28, -.42, h+.42, w/2+.28, .02, h+.50, PLAIN, '#ffffff', .02, tint=2); pillow(-w/2-.26, -.41, w/2+.26, 0, h+.50, .17, 12, 4, 1.); box(-w/2-.06, -.24, -.08, w/2+.06, .0, 0, PLAIN, '#efe9dc', .015)
    for i in range(1, 4): x = -w/2+w*i/4; box(x-.02, -.10, 0, x+.02, -.03, h, PLAIN, '#efe9dc', 0)
    box(-w/2, -.10, h*.72-.02, w/2, -.03, h*.72+.02, PLAIN, '#efe9dc', 0); pane(-w/2, 0, w/2, h, -.05, 1)
    for i in range(24): x = -w/2-.2+(w+.4)*i/23; octa((x, -.44, h+.44+.03*math.sin(i*2.1)), .022, '#ffc377', 7)
    P = [(-w/2-.2+(w+.4)*i/16, -.42+.02*RND.random(), h+.50-.04*math.sin(i/16*math.pi*4)**2) for i in range(17)]; pipe(P, .055, FIR, '#5c7a58', 0); done('w_shop', .7, ground=False)
def wreath(x, y, z, r=.24):
    for i in range(16): a = i/16*math.tau; octa((x+r*math.cos(a), y+.02*(i % 2), z+r*math.sin(a)), .075, '#2e4a30', 0, FIR)
    for i in range(6): a = i/6*math.tau; octa((x+r*math.cos(a), y-.07, z+r*math.sin(a)), .026, '#c2231b', .6)
    box(x-.07, y-.10, z-r-.12, x+.07, y-.05, z-r+.03, PLAIN, '#b01a16', .02)
def steps(w, n, d=.27, h=.155):
    for i in range(n): box(-w/2-.12*(n-i-1), -d*(n-i)-.25, h*i-.05, w/2+.12*(n-i-1), -.0, h*(i+1), GRAN, '#b9b7b2', .02)
    pillow(-w/2, -d-.2, -w/2+.35, 0, h*n, .10, 4, 5, 3.); pillow(w/2-.35, -d-.2, w/2, 0, h*n, .10, 4, 5, 8.)
def d_panel():                                     # threshold at .31
    z = .31; steps(1.7, 2); box(-.52, -.06, z, .52, .02, z+2.1, PLAIN, '#ffffff', 0, tint=2)
    for s in (-1, 1):
        for a, b in ((.12, .85), (.98, 1.55), (1.66, 2.0)): box(s*.07, -.095, z+a, s*.45, -.05, z+b, PLAIN, '#eeeeee', .03, tint=2)
        box(s*.52, -.18, .31, s*.74, .02, z+2.75, PLAIN, TR, .02, tint=1); box(s*.49, -.21, .31, s*.77, .02, .56, PLAIN, TR, .02, tint=1); box(s*.49, -.21, z+2.55, s*.77, .02, z+2.68, PLAIN, TR, .02, tint=1)
    pane(-.52, z+2.17, .52, z+2.66, -.04, 2); box(-.52, -.10, z+2.1, .52, .0, z+2.17, PLAIN, TR, .01, tint=1); 
    for i in (-1, 0, 1): box(i*.26-.012, -.07, z+2.17, i*.26+.012, -.03, z+2.66, PLAIN, '#efe9dc', 0)
    box(-.86, -.42, z+2.75, .86, .02, z+2.87, PLAIN, TR, .02, tint=1); pillow(-.86, -.42, .86, 0, z+2.87, .2, 9, 4, 5.); wreath(0, -.12, z+1.5); ball((.40, -.12, z+1.05), .032, IRON, '#c79a45', n=8, rough=60); done('d_panel', .8)
def d_plank():
    z = .16; steps(1.5, 1); box(-.62, -.05, z, .62, .02, z+2.15, PLANK, '#ffffff', 0, tint=2)
    for q in (.35, 1.75): box(-.58, -.08, z+q, .45, -.04, z+q+.07, IRON, IR, .008)
    for s in (-1, 1): box(s*.62, -.15, 0, s*.80, .02, z+2.2, PLAIN, TR, .015, tint=1)
    box(-.86, -.18, z+2.15, .86, .02, z+2.38, PLAIN, TR, .015, tint=1); V = [(-1.05, -.62, z+2.45), (1.05, -.62, z+2.45), (1.05, 0, z+2.8), (-1.05, 0, z+2.8)]
    box(-1.0, -.6, z+2.42, 1.0, 0, z+2.5, BOARD, '#c8b8a4', .01); pillow(-1.02, -.62, 1.02, 0, z+2.5, .24, 10, 4, 2.)
    for s in (-1, 1): rod((s*.85, -.5, z+2.42), (s*.85, 0, z+1.95), .035, PLAIN, TR, 6, tint=1)
    wreath(0, -.10, z+1.55); done('d_plank', .8)
def d_hoist(): box(-.7, -.05, 0, .7, .02, 1.9, PLANK, '#ffffff', 0, tint=2); [box(s*.7, -.12, -.05, s*.84, .02, 2.0, PLAIN, TR, .012, tint=1) for s in (-1, 1)]; box(-.9, -.14, 1.95, .9, .02, 2.13, PLAIN, TR, .012, tint=1); box(-.9, -.2, -.12, .9, .02, 0, PLAIN, TR, .012, tint=1); pillow(-.86, -.2, .86, 0, 0, .1, 7, 3, 4.); [box(-.62, -.09, z, .5, -.04, z+.08, IRON, IR, .008) for z in (.3, 1.5)]; box(-.02, -.075, 0, .02, -.04, 1.9, PLAIN, '#333333', 0); done('d_hoist', .6, ground=False)
def hoist():
    box(-.11, -1.35, 0, .11, .3, .24, TAR, '#c0a890', .015); pillow(-.11, -1.35, .11, .1, .24, .14, 3, 9, 2.); rod((0, -1.15, 0), (0, -1.15, -.22), .02, IRON, IR); lathe([(.02, -.06), (.13, -.05), (.10, 0), (.13, .05), (.02, .06)], IRON, IR, 12, (0, 0, 0)) if 0 else None
    ball((0, -1.15, -.30), .10, IRON, IR, (.45, 1, 1), 10); rod((0, -1.15, -.4), (0, -1.15, -1.5), .012, CLOTH, '#b39b73', 5); scroll((0, -1.15, -1.6), .09, -2.6, 1.4, .016, 'xz'); done('hoist', .6, ground=False)
def chimney():
    box(-.42, -.32, -1.4, .42, .32, 1.15, BRICK, '#c9a28e', .012); box(-.49, -.39, .92, .49, .39, 1.08, BRICK, '#b08c7a', .015); pillow(-.47, -.37, .47, .37, 1.14, .26, 7, 6, 6.); [lathe([(.10, 0), (.12, .4), (.09, .42), (.08, .1)], TILE, '#e8b8a0', 10, (x, 0, 1.2)) for x in (-.2, .2)]; done('chimney', .7, ground=False)
def dormer():
    w, h = 1.25, 1.35; mesh([(-w/2, 0, 0), (w/2, 0, 0), (w/2, 0, h), (0, 0, h+.62), (-w/2, 0, h), (-w/2, 2.4, 0), (w/2, 2.4, 0), (w/2, 2.4, h), (0, 2.4, h+.62), (-w/2, 2.4, h)], [(0, 1, 2, 3, 4), (1, 6, 7, 2), (5, 0, 4, 9)], PLANK, '#ffffff', 20, tint=2)
    for s in (-1, 1):
        a = (s*(w/2+.22), -.24, h-.22); b = (0, -.24, h+.66); V = [a, b, (0, 2.5, h+.66), (s*(w/2+.22), 2.5, h-.22)]; n = 8; m = 7; P = []
        for j in range(m+1):
            for i in range(n+1): u, v = i/n, j/m; e = (1-(2*min(u, .5)-1)**6)*(1-(1-v)**8 if v < .5 else 1); e = max(0, min(1, (u/.12)))**.5*max(0, min(1, v/.09))**.5; t = .20*e*(1+.25*mn.noise(Vector((u*4, v*4, s*3)))); P.append((s*(w/2+.26)*(1-u), -.28+v*2.7, h-.26+u*.94+t))
        mesh(P, [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) if s > 0 else (j*(n+1)+i+1, j*(n+1)+i, (j+1)*(n+1)+i, (j+1)*(n+1)+i+1) for j in range(m) for i in range(n)], SNOW, WHITE, 80)
        box(-.5, -.03, -.055, .5, .03, .055, PLAIN, TR, .01, rot=Matrix.Rotation(-s*math.atan2(.88, w/2+.22), 3, 'Y'), tint=1) if 0 else rod((s*(w/2+.2), -.2, h-.24), (0, -.2, h+.64), .055, PLAIN, TR, 4, tint=1)
    place(frame, Matrix.Translation((0, 0, .28)), .72, .95, 2, 2, .08, .09, .09); place(pane, Matrix.Translation((0, 0, .28)), -.36, 0, .36, .95, -.03, 0); done('dormer', .7, ground=False)
def dormer2():                                    # shed dormer, two sashes
    w, h = 2.1, 1.25; mesh([(-w/2, 0, 0), (w/2, 0, 0), (w/2, 0, h), (-w/2, 0, h), (-w/2, 2.4, 0), (w/2, 2.4, 0), (w/2, 2.4, h+.75), (-w/2, 2.4, h+.75)], [(0, 1, 2, 3), (1, 5, 6, 2), (4, 0, 3, 7)], PLANK, '#ffffff', 20, tint=2); n, m = 12, 7; P = []
    for j in range(m+1):
        for i in range(n+1): u, v = i/n, j/m; e = max(0, min(1, min(u, 1-u)/.05))**.5*max(0, min(1, v/.09))**.5; P.append((-w/2-.2+(w+.4)*u, -.3+v*2.8, h-.06+v*.88+.24*e*(1+.4*mn.noise(Vector((u*5, v*4, 7))))))
    mesh(P, [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)], SNOW, WHITE, 80); box(-w/2-.2, -.28, h-.14, w/2+.2, -.18, h-.02, PLAIN, TR, .01, tint=1)
    for x in (-.5, .5): M_ = Matrix.Translation((x, 0, .16)); place(frame, M_, .66, .88, 2, 2, .07, .08, .08); place(pane, M_, -.33, 0, .33, .88, -.03, 0)
    done('dormer2', .7, ground=False)
def dormer3():                                    # round-headed dormer
    w, h, n = 1.15, 1.2, 12; A = np.linspace(0, math.pi, n+1); arc = [(w/2*math.cos(a), h+.52*math.sin(a)) for a in A]; F_ = [(-w/2, 0, 0), (w/2, 0, 0)]+[(x, 0, z) for x, z in arc]; mesh(F_, [tuple(range(len(F_)))], PLANK, '#ffffff', 20, tint=2); [mesh([(q, 0, 0), (q, 2.4, 0), (q, 2.4, h), (q, 0, h)], [(0, 1, 2, 3) if q > 0 else (3, 2, 1, 0)], PLANK, '#ffffff', 20, tint=2) for q in (-w/2, w/2)]
    P = []; m = 7
    for j in range(m+1):
        for i, a in enumerate(A): v = j/m; e = (math.sin(a)+.05)**.4*max(0, min(1, v/.09))**.5; t = .06+.17*e*(1+.4*mn.noise(Vector((i*.4, v*4, 3)))); P.append(((w/2+.10+t*.5)*math.cos(a), -.26+v*2.7, h+(.60+t)*math.sin(a)-.02))
    mesh(P, [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)], SNOW, WHITE, 80); pipe([((w/2+.09)*math.cos(a), -.22, h+.58*math.sin(a)) for a in A], .05, PLAIN, TR, tint=1)
    M_ = Matrix.Translation((0, 0, .22)); place(frame, M_, .7, 1.25, 2, 3, .07, .09, .09, arch=1.); place(pane, M_, -.35, 0, .35, 1.25, -.03, 0, arch=1.); done('dormer3', .7, ground=False)
def ice(n, x0, x1, L, seed):
    r = random.Random(seed)
    for i in range(n): x = x0+(x1-x0)*(i+r.random()*.9)/n; l = L*(.25+.75*r.random()**2)*(1.3 if r.random() < .15 else 1); q = .012+.022*l/L; rod((x, r.uniform(-.02, .02), .03), (x+r.uniform(-.01, .01), 0, -l), q, PLAIN, '#cfe6f2', 5, r2=.002, rough=20)
def icicles(): ice(15, -1, 1, .75, 3); done('icicles', .3, ground=False)
def icicles2(): ice(11, -1, 1, 1.05, 9); done('icicles2', .3, ground=False)
# ---------------- lights
def lant(x, y, z, s=1., e=11):
    """hexagonal lantern, bottom at z"""
    A = lambda r, q: [(x+r*s*math.cos(i/6*math.tau), y+r*s*math.sin(i/6*math.tau), z+q*s) for i in range(6)]
    a, b, c, d = A(.09, 0), A(.17, .42), A(.21, .44), A(.05, .62); 
    for i in range(6): j = (i+1) % 6; quad(a[i], a[j], b[j], b[i], PLAIN, '#ffb462', emit=e); rod(a[i], b[i], .010*s, IRON, IR, 4); quad(c[i], c[j], d[j], d[i], IRON, IR)
    lathe([(.0, -.05), (.10, -.03), (.11, .01), (.09, .02)], IRON, IR, 6, (x, y, z)); lathe([(.17, .40), (.22, .42), (.21, .46)], IRON, IR, 6, (x, y, z)); lathe([(.05, .62), (.07, .66), (.02, .72), (.03, .76), (.0, .82)], IRON, IR, 8, (x, y, z)); lathe([(.225, .455), (.20, .53), (.10, .62), (.0, .65)], SNOW, WHITE, 10, (x, y, z+.012))
def lantern(): box(-.07, -.03, -.35, .07, .02, .35, IRON, IR, .01); pipe([(0, 0, .2), (0, -.25, .34), (0, -.5, .30), (0, -.62, .16)], .018, IRON, IR); scroll((0, -.2, -.02), .16, 3.6, -1.2, .012, 'yz', r1=.05); lant(0, -.62, -.62, .95); rod((0, -.62, .02), (0, -.62, .18), .012, IRON, IR, 5); pillow(-.05, -.55, .05, -.05, .33, .05, 2, 5, 1.); done('lantern', .5, ground=False)
def base(h=.9): lathe([(.24, 0), (.24, .10), (.19, .14), (.17, .45), (.20, .50), (.12, .58), (.10, h), (.13, h+.05), (.075, h+.12)], IRON, IR, 8); blob((0, 0, 0), .55, .22, 3, 10, 4)
def post1(): base(); lathe([(.07, 1.0), (.05, 3.2), (.09, 3.25), (.05, 3.32)], IRON, IR, 8); rod((-.3, 0, 2.9), (.3, 0, 2.9), .018, IRON, IR, 6); lant(0, 0, 3.34, 1.15); done('post1', .8)
def arm(s, z, L, sc=1.): pipe([(0, 0, z-.5), (s*L*.45, 0, z-.1), (s*L*.8, 0, z+.12), (s*L, 0, z)], .024, IRON, IR); scroll((s*L*.42, 0, z-.38), .17, 1.2 if s > 0 else 1.9, 6 if s > 0 else -2.9, .014, r1=.04); rod((s*L, 0, z), (s*L, 0, z-.1), .015, IRON, IR, 5); lant(s*L, 0, z-.92, 1.15); pillow(min(s*L*.4, s*L*.95), -.03, max(s*L*.4, s*L*.95), .03, z+.05, .05, 4, 2, 1.)
def post2(): base(1.1); lathe([(.085, 1.2), (.055, 5.1), (.10, 5.15), (.03, 5.3), (.05, 5.4), (.0, 5.55)], IRON, IR, 8); arm(1, 5.1, .85); arm(-1, 5.1, .85); octa((0, 0, 5.62), .07, '#c79a45', 0); done('post2', .8)
def post3():
    base(1.1); lathe([(.085, 1.2), (.055, 4.6), (.10, 4.65), (.04, 4.75)], IRON, IR, 8); [place(arm, rotz(a), 1, 4.5, .75) for a in (0, 2.094, 4.189)]; lant(0, 0, 4.78, 1.25)
    P = [(.12*math.cos(t*2.2), .12*math.sin(t*2.2), 1.3+t*.26) for t in np.linspace(0, 11, 40)]; pipe(P, .06, FIR, '#5c7a58', 0); [octa((p[0]*1.6, p[1]*1.6, p[2]), .028, '#ffc070', 8) for p in P[::1]]; done('post3', .8)
def hanglamp(): lathe([(.0, .30), (.05, .29), (.06, .18), (.30, .05), (.34, -.04), (.33, -.05)], IRON, '#23413c', 18); lathe([(.31, -.03), (.0, -.10)], PLAIN, '#ffb765', 14, emit=13); lathe([(.31, .06), (.17, .16), (.07, .25), (.0, .30)], SNOW, WHITE, 14, (0, 0, .015)); rod((0, 0, .3), (0, 0, .6), .012, IRON, IR, 5); done('hanglamp', .4, ground=False)
def star(p, r, col='#ffd9a0', e=9, pts=14):
    D = [np.array((math.sin(b)*math.cos(a), math.sin(b)*math.sin(a), math.cos(b))) for b, n in ((0, 1), (math.pi/4, 6), (math.pi/2, 8), (3*math.pi/4, 6), (math.pi, 1)) for a in [i/n*math.tau for i in range(n)]]
    for d in D:
        q = Vector(d).to_track_quat('Z', 'Y').to_matrix(); c = [np.array(q@Vector((math.cos(a)*r*.27, math.sin(a)*r*.27, r*.32))) for a in (0, 1.571, 3.142, 4.712)]; T = d*r
        for i in range(4): P = np.array([c[i], c[(i+1) % 4], T])+np.array(p); tri(P, PLAIN, col, emit=e*(.55 if i % 2 else 1.))
def bigstar(): star((0, 0, 0), .75); rod((0, 0, .7), (0, 0, 1.2), .012, IRON, IR, 5); done('bigstar', .5, ground=False)
def icelamp():
    lathe([(.17, 0), (.19, .10), (.17, .34), (.14, .36), (.12, .16)], PLAIN, '#ffb06a', 12, emit=2.2); ball((0, 0, .17), .06, PLAIN, '#ffd08a', emit=14, n=6); blob((0, 0, -.02), .5, .1, 2, 10, 3); done('icelamp', .3)
def mark_post(): base(1.); lathe([(.09, 1.1), (.05, 5.2)], IRON, IR, 8); star((0, 0, 5.9), .8); P = [(.12*math.cos(t*2.4), .12*math.sin(t*2.4), 1.2+t*.3) for t in np.linspace(0, 13, 46)]; pipe(P, .06, FIR, '#5c7a58', 0); [octa((p[0]*1.6, p[1]*1.6, p[2]), .03, '#ffc070', 9) for p in P]; done('mark_post', .8)
def mpole(): 
    rod((0, 0, 0), (0, 0, 6.4), .075, PLANK, '#d9d2c4', 8, r2=.055); blob((0, 0, 0), .5, .25, 5, 10, 3); P = [(.11*math.cos(t*2.6), .11*math.sin(t*2.6), .5+t*.36) for t in np.linspace(0, 15.5, 52)]; pipe(P, .065, FIR, '#5c7a58', 0); [octa((p[0]*1.7, p[1]*1.7, p[2]), .03, '#ffc070' if i % 3 else '#ff5a3a', 8) for i, p in enumerate(P)]; star((0, 0, 6.8), .42, '#ffcf80', 10); done('mpole', .7)
def brazier():
    lathe([(.30, .55), (.42, .95), (.40, .95), (.27, .58)], IRON, '#2a211c', 10); [rod((.24*math.cos(a), .24*math.sin(a), .58), (.42*math.cos(a), .42*math.sin(a), 0), .022, IRON, IR, 5) for a in (0, 2.1, 4.2)]; [rod((.25*math.cos(i*1.3), .25*math.sin(i*1.3), .8), (-.2*math.cos(i*1.3), -.2*math.sin(i*1.3), 1.05), .05, BIRCH, '#8a6a50', 6) for i in range(5)]
    for i in range(9): a = i*2.4; r = .05+.03*i; h = .55-.045*i; x, y = r*math.cos(a), r*math.sin(a); rod((x, y, .85), (x*1.1, y*1.1, .95+h), .09, PLAIN, ['#ffb040', '#ff7a20', '#ffd070'][i % 3], 5, r2=.004, emit=[11, 7, 14][i % 3])
    done('brazier', .5)
# ---------------- kerb-side dressing
def bollard(): lathe([(.17, 0), (.17, .08), (.12, .14), (.11, .5), (.17, .56), (.18, .66), (.12, .74)], IRON, IR, 12); lathe([(.19, .68), (.16, .80), (.08, .87), (0, .88)], SNOW, WHITE, 12); done('bollard', .5)
def bench():
    for s in (-1, 1): box(s*.85-.04, -.25, 0, s*.85+.04, .25, .42, IRON, IR, .01); rod((s*.85, .22, .4), (s*.85, .36, .95), .03, IRON, IR, 6)
    for i in range(3): box(-1, -.24+i*.17, .42, 1, -.10+i*.17, .46, BOARD, '#b08a64', .008)
    for i in range(3): box(-1, .25+i*.035, .55+i*.15, 1, .28+i*.035, .67+i*.15, BOARD, '#b08a64', .008)
    pillow(-1, -.24, 1, .2, .46, .17, 12, 6, 2.); pillow(-1, .30, 1, .37, .97, .08, 10, 2, 5.); done('bench', .6)
def cask(x, y, z, s=1., snow=True, lay=None):
    lathe([(0, 0), (.24, 0), (.27, .12), (.31, .42), (.27, .74), (.24, .86), (.22, .86), (.22, .82), (0, .82)], BOARD, '#a5815c', 14, (x, y, z)); [lathe([(r, q-.03), (r+.012, q), (r, q+.03)], IRON, IR, 14, (x, y, z)) for r, q in ((.262, .1), (.30, .3), (.30, .55), (.262, .76))]
    if snow: lathe([(.27, .84), (.24, .96), (.13, 1.03), (0, 1.04)], SNOW, WHITE, 12, (x, y, z))
def barrels(): cask(-.35, 0, 0); cask(.32, .06, 0); cask(.02, -.55, 0, snow=True); blob((0, 0, -.02), 1.0, .14, 4, 14, 4); done('barrels', .7)
def crate(x, y, z, w, d, h, a=0, snow=0):
    def f():
        box(-w/2+.02, -d/2+.02, 0, w/2-.02, d/2-.02, h, BOARD, '#b09070', .005)
        for s in (-1, 1):
            for t in (-1, 1): box(s*w/2-.03, t*d/2-.03, 0, s*w/2+.03, t*d/2+.03, h+.01, BOARD, '#c4a584', .006)
            for q in (.03, h-.05): box(-w/2, s*d/2-.02, q, w/2, s*d/2+.015, q+.08, BOARD, '#c4a584', .006); box(s*w/2-.02, -d/2, q, s*w/2+.015, d/2, q+.08, BOARD, '#c4a584', .006)
        if snow: pillow(-w/2, -d/2, w/2, d/2, h, snow, 7, 6, x*3+1)
    place(f, rotz(a, x, y, z))
def crates(): crate(-.45, .05, 0, .8, .6, .55, .05); crate(.42, 0, 0, .75, .6, .6, -.1, .2); crate(-.42, .05, .56, .6, .5, .42, .25, .17); blob((0, -.1, -.02), 1.1, .13, 7, 14, 4); done('crates', .7)
def sled():
    def f():
        for s in (-1, 1): pipe([(s*.22, -.62, .34), (s*.22, -.66, .16), (s*.22, -.5, .03), (s*.22, .5, .03)], .018, IRON, IR); rod((s*.22, -.3, .03), (s*.2, -.3, .24), .02, BOARD, '#a5815c', 5); rod((s*.22, .3, .03), (s*.2, .3, .24), .02, BOARD, '#a5815c', 5)
        for i in range(5): box(-.24+i*.1, -.58, .24, -.16+i*.1, .5, .265, BOARD, '#b8433a' if i % 2 else '#c89a66', .005)
    place(f, Matrix.Translation((0, .1, .55))@Matrix.Rotation(-1.25, 4, 'X')); blob((0, .05, -.02), .6, .16, 9, 12, 4); done('sled', .5)
def bike():
    k = '#1f4f49'
    for x in (-.52, .52): scroll((x, 0, .34), .33, 0, math.tau, .017, r1=.33, n=20, col='#15171a'); [rod((x+.31*math.cos(a), 0, .34+.31*math.sin(a)), (x-.31*math.cos(a), 0, .34-.31*math.sin(a)), .003, IRON, '#888888', 3) for a in np.linspace(0, math.pi, 6)[:-1]]; pillow(x-.2, -.02, x+.2, .02, .67, .05, 4, 2, 2.)
    for a, b in (((-.52, 0, .34), (-.12, 0, .32)), ((-.12, 0, .32), (-.22, 0, .82)), ((-.12, 0, .32), (.38, 0, .78)), ((-.2, 0, .76), (.36, 0, .84)), ((-.52, 0, .34), (-.2, 0, .74)), ((.52, 0, .34), (.36, 0, .98))): rod(a, b, .018, IRON, k, 6)
    pipe([(.22, -.26, 1.02), (.36, -.1, 1.02), (.36, .1, 1.02), (.22, .26, 1.02)], .014, IRON, '#888888'); box(-.36, -.08, .84, -.10, .08, .89, TAR, '#7a4a30', .02); pillow(-.36, -.08, -.10, .08, .89, .09, 5, 3, 2.); box(.42, -.18, .72, .78, .18, .98, BOARD, '#a5815c', .01); pillow(.42, -.18, .78, .18, .96, .12, 5, 4, 7.); blob((-.5, 0, -.02), .5, .16, 2, 10, 3); blob((.5, 0, -.02), .45, .14, 5, 10, 3)
    P, Q = kit_shift(.28); done('bike', .5)
def kit_shift(dy):
    for i, (P, N, C, M) in enumerate(K.parts): K.parts[i] = (P+np.array([0, dy, 0], np.float32), N, C, M)
    return 0, 0
def woodpile():
    r = random.Random(3)
    for j in range(7):
        for i in range(12-(j % 2)): x = -.93+i*.17+(j % 2)*.085; q = .075+r.random()*.012; rod((x, -.22+r.random()*.05, .09+j*.145), (x, .26, .09+j*.145), q, BIRCH, '#b59a80', 7); tri([[(x, -.225, .09+j*.145), (x+q*math.cos(a+.9), -.225, .09+j*.145+q*math.sin(a+.9)), (x+q*math.cos(a), -.225, .09+j*.145+q*math.sin(a))][::-1] for a in np.arange(7)*.8976], PLAIN, '#c9a878')
    for s in (-1, 1): box(s*1.04-.04, -.2, 0, s*1.04+.04, .24, 1.2, BOARD, '#8c6c50', .01)
    pillow(-1.06, -.28, 1.06, .28, 1.08, .22, 13, 5, 4.); done('woodpile', .5)
# ---------------- trees
def bough(o, a, L, droop, w, snow, r, green, n=6):
    """one drooping branch: serrated green underside, thick snow on top"""
    d = np.array([math.cos(a), math.sin(a), 0]); t = np.array([-math.sin(a), math.cos(a), 0]); Pm = []; Ps = []
    for i in range(n+1):
        f = i/n; c = np.array(o)+d*L*f+np.array([0, 0, -droop*L*f**1.6+.10*L*math.sin(f*3.1)]); q = w*L*(math.sin(min(1, f*1.25+.12)*math.pi*.62)**.8)*(1-f**3)*(1.12 if i % 2 else .72)*r.uniform(.85, 1.15); Pm.append((c, q))
    for i in range(n):
        (c0, q0), (c1, q1) = Pm[i], Pm[i+1]; dz = np.array([0, 0, -.30]); s0, s1 = q0*.72, q1*.72; h = np.array([0, 0, .055*L**.5+.02])
        for s in (-1, 1):
            a0, a1 = c0+t*s*q0+dz*q0, c1+t*s*q1+dz*q1; P = [c0, a0, a1, c0, a1, c1] if s < 0 else [c0, a1, a0, c0, c1, a1]; tri(P, FIR, green); tri([P[0], P[2], P[1], P[3], P[5], P[4]], FIR, tuple(.55*q for q in lin(green)))
            if snow > r.random()*.6: u0, u1 = c0+t*s*s0+dz*s0+h*.4, c1+t*s*s1+dz*s1+h*.4; H = h*(1.6 if i < n-1 else .8); P = [c0+H, u0, u1, c0+H, u1, c1+H] if s < 0 else [c0+H, u1, u0, c0+H, c1+H, u1]; nn = flat(P)*.5+np.array([0, 0, .5]); raw(P, nn/np.linalg.norm(nn, axis=1)[:, None], SNOW, WHITE)
def fir(h, R, rows, seed, z0=.7, snow=1., green='#7f9a7c', dens=1., spray=False):
    r = random.Random(seed); rod((0, 0, 0), (0, 0, h*.97), .035*h**.8, TAR, '#6d5140', 7, r2=.01)
    for k in range(rows):
        f = k/(rows-1); z = z0+(h-z0-.15)*f**.92; L = R*(1-f)**.85*(1+.12*math.sin(k*2.3))+.16; n = max(4, int((6+7*(1-f))*dens))
        for i in range(n):
            A_, L_, dr = i/n*math.tau+k*1.1+r.uniform(-.2, .2), L*r.uniform(.8, 1.12), r.uniform(.32, .5)*(1-.4*f); zo = z+r.uniform(-.1, .1)*h/8
            if not spray or L_ < 1.1: bough((0, 0, zo), A_, L_, dr, .30 if L > .6 else .4, snow, r, green); continue
            m = max(3, int(L_*1.7)); d = np.array([math.cos(A_), math.sin(A_), 0])   # long limbs carry sprays of small twigs
            for j in range(m):
                g = .50+.46*(j+.5*r.random())/m; o = np.array([0, 0, zo])+d*L_*g+np.array([0, 0, -dr*L_*g**1.6+.10*L_*math.sin(g*3.1)]); bough(tuple(o), A_+(1 if j % 2 else -1)*r.uniform(.35, .95)*(1.15-g*.6), r.uniform(.75, 1.15), r.uniform(.35, .7), .34, snow, r, r.choice([green, '#5f8060', '#789a70']), 4)
            bough((0, 0, zo), A_, L_*.98, dr, .13, snow, r, green, 5)
    tri([(-.05, 0, h-.3), (.05, 0, h-.3), (0, 0, h+.1), (0, -.05, h-.3), (0, .05, h-.3), (0, 0, h+.1)], FIR, green)
def fir_a(): fir(9.5, 2.5, 11, 1); blob((0, 0, -.03), 1.7, .3, 3, 12, 4); done('fir_a', 1.6, 16)
def fir_b(): fir(6.8, 2.1, 9, 2, .5); blob((0, 0, -.03), 1.5, .3, 6, 12, 4); done('fir_b', 1.4, 16)
def potfir():
    fir(1.95, .58, 8, 5, .62, .55, dens=.8); lathe([(.20, 0), (.27, .42), (.29, .44), (.25, .44)], TILE, '#d9896a', 12); lathe([(.26, .42), (0, .50)], SNOW, WHITE, 10); r = random.Random(1)
    for i in range(46): t = i/46; a = t*22; q = .56*(1-t)**.85+.06; octa((q*math.cos(a), q*math.sin(a), .62+t*1.25-.12*q), .022, '#ffc277', 9)
    star((0, 0, 2.05), .13, '#ffd68a', 10); done('potfir', .5)
def birch(name, h, seed):
    r = random.Random(seed); frost = '#dfe8f0'
    def grow(p, d, L, rad, lev):
        n = 4 if lev < 2 else 3; P = [p]
        for i in range(n): d = (d+Vector((r.uniform(-.16, .16), r.uniform(-.16, .16), .05 if lev < 2 else -.10))).normalized(); P.append(P[-1]+d*L/n)
        for i in range(n): a, b = rad*(1-.75*i/n), rad*(1-.75*(i+1)/n); rod(P[i], P[i+1], a, BIRCH if lev < 2 else PLAIN, '#ffffff' if lev < 1 else ('#cfcac6' if lev < 2 else frost), [7, 4, 3, 3][lev], r2=b)
        if lev == 3: return
        m = [13, 6, 5][lev]
        for k in range(m):
            f = (.30 if lev == 0 else .2)+(.7 if lev == 0 else .8)*(k+r.random()*.6)/m; i = min(n-1, int(f*n)); q = P[i].lerp(P[i+1], f*n-i); a = k*2.4+r.random(); s = Vector((math.cos(a), math.sin(a), .75 if lev == 0 else .25)).normalized(); e = (d*.45+s).normalized() if lev else s; grow(q, e, L*[.40, .52, .5][lev]*(1.15-.55*f), rad*[.36, .42, .5][lev], lev+1)
    grow(Vector((0, 0, 0)), Vector((0, 0, 1)), h, .017*h, 0); blob((0, 0, -.03), .8, .22, seed, 10, 4); done(name, 1.4, 16)
def birch_a(): birch('birch_a', 8.6, 3)
def birch_b(): birch('birch_b', 10.4, 8)
def great_tree():
    r = random.Random(2); H = 17.5; fir(H, 4.9, 30, 7, 1.7, .55, '#6b8c68', 1.35, spray=True); R = lambda z: 4.9*max(0, 1-(z-1.7)/(H-1.85))**.85+.1
    cols = ['#ffb75e', '#ffb75e', '#ffc987', '#ffb75e', '#ff5a36', '#ffe2b0']
    for i in range(1500):
        t = (i+.5)/1500; z = 1.45+(H-2.)*(1-math.sqrt(1-t*.999)); a = i*2.39996; q = R(z)*r.uniform(.86, 1.04); octa((q*math.cos(a), q*math.sin(a), z-.42*q*.5), r.uniform(.034, .052), cols[i % 6], r.uniform(7, 13))
    for i in range(150): t = (i+.5)/150; z = 1.6+(H-3.)*(1-math.sqrt(1-t*.999)); a = i*2.39996*1.7+.5; q = R(z)*.97; ball((q*math.cos(a), q*math.sin(a), z-.24*q), r.uniform(.10, .16), PLAIN, ['#b3121a', '#c8952e', '#c9d3dc'][i % 3], n=8, rough=22)
    star((0, 0, H+.75), 1.05, '#ffdca0', 13)
    lathe([(3.6, 0), (3.6, .55), (3.3, .6), (3.3, .55), (0, .5)], GRAN, '#c4c1bb', 32); pilr = 3.45
    for i in range(9): a = i/9*math.tau; pillow(-.95, -.14, .95, .14, .6, .16, 7, 3, i) if 0 else None
    lathe([(3.7, .54), (3.62, .72), (3.42, .76), (3.25, .62), (1.5, .85), (0, .95)], SNOW, WHITE, 40, ang=60)
    for i in range(26): a = i*2.4; q = 1.3+1.7*r.random(); s = r.uniform(.22, .5); place(gift, rotz(a*1.7, q*math.cos(a), q*math.sin(a), .78), s, r.choice(['#a5181c', '#1d6b4d', '#c8952e', '#dfe3ea', '#254f8a']), r.choice(['#e9c46a', '#f1efe8', '#b3121a']))
    for k in range(36): a = k/36*math.tau; b = (k+1)/36*math.tau; p = lambda a, z: (4.6*math.cos(a), 4.6*math.sin(a), z); rod(p(a, 0), p(a, 1.0), .03, IRON, IR, 5); rod(p(a, .95), p(b, .95), .02, IRON, IR, 4); rod(p(a, .25), p(b, .25), .015, IRON, IR, 4); octa(p(a, 1.05), .05, '#ffc277', 8)
    done('great_tree', 2.0, 24)
def gift(s, c, c2): box(-s/2, -s/2, 0, s/2, s/2, s*.8, PLAIN, c, .01, rough=70); box(-s*.08, -s/2-.006, 0, s*.08, s/2+.006, s*.8+.006, PLAIN, c2, 0, rough=60); box(-s/2-.006, -s*.08, 0, s/2+.006, s*.08, s*.8+.006, PLAIN, c2, 0, rough=60); [ball((x*s*.13, 0, s*.86), s*.12, PLAIN, c2, (1.2, .5, .7), 6) for x in (-1, 1)]
# ---------------- ploughed snow, graves, statue, boat, hut
def pile_a(): blob((0, 0, 0), 1.8, 1.15, 1, 20, 9, rough=.3, sq=1.7); [blob((RND.uniform(-1.3, 1.3), RND.uniform(-1.3, 1.3), 0), RND.uniform(.3, .6), RND.uniform(.25, .5), i+4, 8, 4, rough=.6) for i in range(7)]; done('pile_a', 1.2)
def pile_b(): blob((-.6, 0, 0), 1.7, .9, 11, 18, 8, rough=.5, sq=1.4); blob((1., .3, 0), 1.4, .7, 14, 16, 7, rough=.5); [blob((RND.uniform(-2, 2), RND.uniform(-1.2, 1.2), 0), RND.uniform(.25, .5), RND.uniform(.2, .45), i+24, 8, 4, rough=.6) for i in range(7)]; done('pile_b', 1.2)
def pile_c(): blob((0, 0, 0), 1.5, .8, 21, 18, 8, rough=.55, sq=1.5); [blob((RND.uniform(-1.6, 1.6), RND.uniform(-1.3, 1.3), 0), RND.uniform(.25, .55), RND.uniform(.2, .5), i+44, 8, 4, rough=.6) for i in range(8)]; rod((.35, 0, .3), (.1, .2, 1.75), .022, BOARD, '#a5815c', 6); box(.2, -.22, .25, .62, .16, .62, IRON, '#6a7076', .01, rot=Matrix.Rotation(.25, 3, 'Y')); done('pile_c', 1.2)
def grave_a(): box(-.32, -.09, 0, .32, .09, .85, GRAN, '#8f918f', .03, 2); lathe([(0, 0)], GRAN, '#888888', 6) if 0 else None; pillow(-.32, -.09, .32, .09, .85, .15, 6, 3, 3.); blob((0, -.3, -.02), .8, .2, 5, 12, 4); octa((.0, -.32, .22), .05, '#ff9440', 8); done('grave_a', .6)
def grave_b(): box(-.07, -.05, 0, .07, .05, 1.25, IRON, IR, .012); box(-.32, -.045, .78, .32, .045, .90, IRON, IR, .012); [scroll((s*.13, 0, .97), .09, 0, math.tau, .010, r1=.09) for s in (-1, 1)]; pillow(-.32, -.045, .32, .045, .90, .07, 5, 2, 3.); blob((0, -.1, -.02), .7, .2, 8, 12, 4); done('grave_b', .6)
def statue():
    lathe([(2.5, 0), (2.5, .22), (2.1, .24), (2.1, .46), (1.75, .48), (1.75, .7)], GRAN, '#b9b6b0', 8, ang=20, a0=.3927); box(-.85, -1.25, .7, .85, 1.25, 3.2, GRAN, '#aaa7a1', .06, 2); box(-1, -1.4, .7, 1, 1.4, 1.0, GRAN, '#b5b2ac', .05); box(-1, -1.4, 3.1, 1, 1.4, 3.35, GRAN, '#b5b2ac', .05); pillow(-1, -1.4, 1, 1.4, 3.35, .18, 8, 9, 2.); pillow(-1.5, -1.5, 1.5, 1.5, .68, .14, 10, 10, 6.) if 0 else None
    c = '#7fb9a6'; bz = 3.4                         # rider on a horse, verdigris bronze, built from metaballs
    mb = bpy.data.metaballs.new('h'); mb.resolution = .09; mb.threshold = .35; o = bpy.data.objects.new('h', mb); bpy.context.scene.collection.objects.link(o)
    def e(p, r): q = mb.elements.new(); q.co = p; q.radius = r
    def lim(a, b, r0, r1, n=7): [e(Vector(a).lerp(Vector(b), i/(n-1)), r0+(r1-r0)*i/(n-1)) for i in range(n)]
    lim((0, .85, 1.75), (0, -.75, 1.9), .62, .60, 8); lim((0, -.85, 2.0), (0, -1.5, 2.95), .46, .30); lim((0, -1.5, 2.95), (0, -2.0, 2.62), .30, .20)
    for s in (-1, 1): lim((s*.24, .85, 1.6), (s*.25, 1.0, .75), .36, .19); lim((s*.25, 1.0, .75), (s*.25, .86, .08), .19, .15); 
    lim((-.24, -.75, 1.6), (-.25, -.8, .75), .33, .18); lim((-.25, -.8, .75), (-.25, -.8, .08), .18, .15); lim((.24, -.8, 1.6), (.25, -1.45, 1.35), .33, .18); lim((.25, -1.45, 1.35), (.25, -1.25, .75), .18, .14); lim((0, 1.2, 1.9), (0, 1.65, 1.0), .22, .14)
    lim((0, 0, 2.2), (0, -.05, 3.2), .44, .40); e((0, -.12, 3.62), .30); lim((0, -.12, 3.8), (0, -.12, 3.9), .30, .2, 3)
    for s in (-1, 1): lim((s*.32, -.05, 2.3), (s*.45, -.35, 1.5), .28, .2); lim((s*.34, 0, 3.1), (s*.5, -.35, 2.65), .22, .16)
    lim((.5, -.35, 2.65), (.55, -.9, 3.3), .16, .12); lim((-.5, -.35, 2.65), (-.1, -.8, 2.55), .16, .13); lim((0, .35, 3.0), (0, .75, 2.1), .4, .5, 6)
    o.matrix_world = Matrix.Translation((0, .1, bz)); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bpy.data.objects.remove(o); q = bpy.data.objects.new('hm', me); bpy.context.scene.collection.objects.link(q); m = q.modifiers.new('d', 'DECIMATE'); m.ratio = .5; bpy.context.view_layer.update(); grab(q, COPPER, '#ffffff', ang=70, rough=110)
    P, N, C, M = K.parts[-1]; up = N[:, 2] > .55; M = M.copy(); C = C.copy(); M[up, 0] = SNOW; C[up, :3] = 246; K.parts[-1] = (P, N, C, M); rod((.55, -.8, bz+3.3), (.6, -1.9, bz+4.3), .03, IRON, '#5f8f80', 5, r2=.01)
    done('statue', 1.4, 32)
def hullshape(L, B, D, n=16, m=7, sheer=.6, fine=2.2, transom=.35, keel=0.):
    """half-breadths per station: list of rows (x along length = y axis, bow at -y)"""
    S = []
    for i in range(n+1):
        t = i/n; y = -L/2+L*t; b = B/2*min(1, (1-(1-min(t/.42, 1))**fine))**.75; b *= 1-(1-transom)*max(0, (t-.62)/.38)**2; top = D+sheer*((abs(t-.55)/.55)**2)*(1.4 if t < .55 else .8); row = []
        for j in range(m+1): v = j/m; w = b*(1-(1-v)**2.4)**(.55+.35*(1-min(t/.3, 1))) if v > 0 else 0; row.append((w, y-(1-v)*0.-(v*.9 if t < .02 else v*.55*(1-min(t/.2, 1))), keel+(top-keel)*v))
        S.append(row)
    return S
def hull(S, layer, cols, th=.0, stripe=None, **k):
    n, m = len(S)-1, len(S[0])-1
    for s in (-1, 1):
        for j in range(m):
            V = [(s*S[i][q][0], S[i][q][1], S[i][q][2]) for i in range(n+1) for q in (j, j+1)]; Fc = [(2*i, 2*i+1, 2*i+3, 2*i+2) if s < 0 else (2*i+2, 2*i+3, 2*i+1, 2*i) for i in range(n)]; mesh(V, Fc, layer, cols[min(j, len(cols)-1)], 60, **k)
    T = S[-1]; V = [(s*p[0], p[1], p[2]) for p in T for s in (-1, 1)]; mesh(V, [(2*j, 2*j+1, 2*j+3, 2*j+2) for j in range(m)], layer, cols[-1], 30, **k)
def boat():
    S = hullshape(5.6, 1.9, .62, 12, 5, .28, 2., .55, -.25); hull(S, PLANK, ['#ffffff', '#ffffff', '#ffffff', '#ffffff', '#e8e2d6'], tint=1); I_ = [[(p[0]*.93, p[1]*.985, p[2]) for p in r] for r in S]
    for s in (-1, 1): V = [(s*I_[i][q][0], I_[i][q][1], I_[i][q][2]+.01) for i in range(13) for q in range(2, 6)]; mesh(V, [((i*4+j), (i*4+j+1), (i*4+j+5), (i*4+j+4)) if s > 0 else ((i*4+j+4), (i*4+j+5), (i*4+j+1), (i*4+j)) for i in range(12) for j in range(3)], BOARD, '#a58a6c', 50); pipe([(s*r[-1][0], r[-1][1], r[-1][2]+.02) for r in S], .04, BOARD, '#c8b294', 0)
    V = [(s*r[3][0]*.9, r[3][1]*.97, r[3][2]*.75+.06*mn.noise(Vector((i*.7, s, 0)))+.10*(s == 0)) for i, r in enumerate(S) for s in (-1, 0, 1)]; mesh(V, [(i*3+j, i*3+j+1, i*3+j+4, i*3+j+3) for i in range(12) for j in range(2)], SNOW, WHITE, 80)
    for y in (-.9, .5, 1.6): box(-.8, y-.12, .40, .8, y+.12, .44, BOARD, '#b59a7a', .01); pillow(-.78, y-.12, .78, y+.12, .44, .13, 8, 3, y)
    for a, b, c in ((-1.05, 0, 1), (1.05, .4, 3)): blob((a, b, -.05), .7, .22, c, 10, 4)
    rod((.35, -1.4, .55), (.15, 1.9, .62), .025, BOARD, '#c8b294', 5); done('boat', 1.)
def hut():
    box(-1.3, -1.1, 0, 1.3, 1.1, 1.9, PLANK, '#b04436', .02); box(-.42, -1.15, .05, .42, -1.08, 1.75, PLANK, '#e3dccd', .01); place(frame, Matrix.Translation((.0, 0, 0))@Matrix.Rotation(math.pi/2, 4, 'Z')@Matrix.Translation((0, -1.3, .75)), .7, .7, 2, 2, .08, .08, .08); place(pane, Matrix.Rotation(math.pi/2, 4, 'Z')@Matrix.Translation((0, -1.3, .75)), -.35, 0, .35, .7, -.03, 3)
    mesh([(-1.3, -1.1, 1.9), (1.3, -1.1, 1.9), (0, -1.1, 2.7), (-1.3, 1.1, 1.9), (1.3, 1.1, 1.9), (0, 1.1, 2.7)], [(0, 1, 2), (4, 3, 5)], PLANK, '#b04436', 10); gable_snow(1.3, 1.1, 1.9, .8, .3, .3); rod((.5, .4, 2.2), (.5, .4, 3.3), .09, IRON, IR, 8); blob((0, 0, -.03), 2.4, .3, 6, 18, 5); lant(.0, -1.28, 1.9, .7); done('hut', 1.2)
def gable_snow(hw, hd, z, rise, over=.3, th=.28, nx=6, ny=8, seed=0):
    """two snow slabs over a gable roof with ridge along y"""
    for s in (-1, 1):
        V = []; Fc = []; W_ = hw+over; sl = rise/hw
        for j in range(ny+1):
            for i in range(nx+1): u, v = (i/nx)**.75, j/ny; e = min(1, (1-u)/.10+.02)**.5*min(1, v/.05)**.5*min(1, (1-v)/.05)**.5; V.append((s*W_*u, -hd-over+(2*hd+2*over)*v, z+rise-sl*W_*u-.02+th*e*(1+.35*mn.noise(Vector((u*2.5+s, v*(hd+1)*1.3, seed)))) ))
        for j in range(ny):
            for i in range(nx): a = j*(nx+1)+i; f = (a, a+1, a+nx+2, a+nx+1); Fc.append(f if s > 0 else f[::-1])
        mesh(V, Fc, SNOW, WHITE, 80); a = (s*W_, -hd-over+.05, z-sl*over); b = (0, -hd-over+.05, z+rise)
        for y in (-hd-over+.06, hd+over-.06): rod((a[0], y, a[2]-.04), (0, y, b[2]-.04), .07, PLAIN, '#d9d2c4', 4)
# ---------------- market stalls
def stall(name, kind):
    w, d = (1.65, 1.5, 1.75, 1.6, 1.45, 1.7, 1.55, 1.65)[kind], 1.25; r = random.Random(kind); wood = ('#b08a62', '#9a7350', '#c2a27c', '#8a6a4c', '#b59068', '#a07c5a', '#8f7a66', '#bd9468')[kind]
    for s in (-1, 1):
        for t in (-1, 1): box(s*w-.05, t*d-.05, 0, s*w+.05, t*d+.05, 2.25, BOARD, wood, .01)
        box(s*w-.03, -d, 0, s*w+.03, d, .95, BOARD, wood, .01); box(s*w-.02, -d*.2, .95, s*w+.02, d, 2.2, BOARD, wood, .008)
    box(-w, d-.03, 0, w, d+.03, 2.25, BOARD, wood, .01); box(-w, -d, 0, w, -d+.05, .95, PLANK, '#ffffff', .01, tint=1); box(-w-.12, -d-.28, .95, w+.12, -d+.35, 1.01, BOARD, '#c6a078', .012)
    rise = (.95, 1.25, .7, 1.05, 1.4, .85, 1.15, .75)[kind]; box(-.98, -d-.12, 2.40, .98, -d-.06, 2.74, PLANK, '#ffffff', .012, tint=2); mesh([(-w, -d, 2.25), (w, -d, 2.25), (0, -d, 2.25+rise), (-w, d, 2.25), (w, d, 2.25), (0, d, 2.25+rise)], [(0, 1, 2), (4, 3, 5), (1, 0, 3, 4)], BOARD, wood, 10); gable_snow(w, d, 2.25, rise, .34, .26, 6, 8, kind)
    n = (10, 8, 12, 14, 6, 9, 11, 16)[kind]           # striped valance
    for i in range(n): x0, x1 = -w+2*w*i/n, -w+2*w*(i+1)/n; c = '#ffffff' if i % 2 else '#f2ebdd'; tri([(x0, -d-.06, 2.25), (x0, -d-.10, 1.98), (x1, -d-.10, 1.98), (x0, -d-.06, 2.25), (x1, -d-.10, 1.98), (x1, -d-.06, 2.25), (x0, -d-.10, 1.98), ((x0+x1)/2, -d-.10, 1.88), (x1, -d-.10, 1.98)], CLOTH, c, tint=0 if i % 2 == 0 else 1)
    quad((-w+.05, d-.05, 1.0), (w-.05, d-.05, 1.0), (w-.05, d-.05, 2.2), (-w+.05, d-.05, 2.2), BOARD, '#ffb060', emit=1.1)
    for x in (-.85, .0, .85): ball((x, -.2, 2.02), .07, PLAIN, '#ffc27a', n=8, emit=15); rod((x, -.2, 2.08), (x, -.2, 2.3), .008, IRON, IR, 3)
    P = [(-w-.1+(2*w+.2)*i/28, -d-.30, 2.36-.10*abs(math.sin(i/28*math.pi*4))) for i in range(29)]; pipe(P, .05, FIR, '#5c7a58', 0); [octa((p[0], p[1]-.05, p[2]), .026, '#ffc277' if i % 4 else '#ff5a36', 8) for i, p in enumerate(P)]
    for s in (-1, 1):
        q = [(s*(w+.34)*(1-t), -d-.36, 2.02+t*(rise+.28)) for t in np.linspace(0, 1, 11)]; [octa(p, .03, '#ffd08a', 9) for p in q]
    star((0, -d-.36, 2.25+rise+.42), .24, '#ffd08a', 11) if kind in (0, 3, 5) else ball((0, -d-.3, 2.25+rise+.3), .16, PLAIN, '#ffb566', n=10, emit=9) if kind in (1, 6) else [octa((.19*math.cos(a), -d-.36, 2.25+rise+.42+.19*math.sin(a)), .035, '#ffc27a', 10) for a in np.linspace(0, 6.28, 13)[:-1]]
    if kind == 0:                                    # gingerbread and candles
        for i in range(30): x, y = r.uniform(-1.5, 1.5), r.uniform(-1.4, -.95); ball((x, y, 1.05), r.uniform(.05, .10), PLAIN, r.choice(['#8a5228', '#6e3a1c', '#b56c34', '#e8dcc8']), (1, 1, .45), 7)
        for i in range(14): x = -1.4+i*.215; h = r.uniform(.12, .3); rod((x, -.75, 1.0), (x, -.75, 1.0+h), .03, PLAIN, r.choice(['#e8ddc6', '#b3241c', '#d9b25a']), 7); octa((x, -.75, 1.05+h), .024, '#ffb040', 13)
        for i in range(9): x = -1.35+i*.34; ball((x, .9, 1.7+.12*(i % 2)), .13, PLAIN, r.choice(['#8a5228', '#a5622e']), (1, .2, 1), 8)
    elif kind == 1:                                  # hot drinks: copper kettles, mugs, steam comes from the shader
        for x in (-.9, 0.05, .95): lathe([(0, 0), (.26, 0), (.31, .14), (.29, .34), (.24, .38), (.05, .44), (.05, .5), (0, .52)], IRON, '#d08050', 16, (x, -.85, 1.01), rough=50)
        for i in range(16): x = -1.45+i*.19; lathe([(.04, 0), (.045, .11), (.038, .11), (.035, .02)], PLAIN, r.choice(['#b3241c', '#e8e2d6', '#1f5a5c']), 8, (x, -1.32, 1.01))
        for i in range(12): x = -1.4+i*.25; lathe([(.05, 0), (.06, .2), (.025, .28), (.025, .36), (0, .36)], PLAIN, r.choice(['#3a1f14', '#5a1c1c', '#2f4a2c']), 8, (x, .85, 1.35), rough=40)
        box(-1.55, .7, 1.30, 1.55, 1.1, 1.35, BOARD, wood, .008)
    elif kind == 3:                                  # pretzels on pegs, loaves, baskets
        for i in range(8): x = -1.3+i*.37; pipe([(x+.12*math.cos(a)*(1+.3*math.cos(3*a)), -.3, 1.72+.1*(i % 2)+.1*math.sin(a)*(1+.3*math.cos(2*a))) for a in np.linspace(0, 6.28, 15)], .024, PLAIN, '#a5622e', 1)
        for i in range(26): ball((-1.4+(i % 13)*.23, -1.32+.24*(i//13), 1.07), .10, PLAIN, r.choice(['#b56c34', '#c98a4a', '#8a5228']), (1.25, .8, .65), 7)
        for x in (-1., -.1, .8): lathe([(.22, 0), (.30, .2), (.27, .2), (.2, .12), (0, .12)], CLOTH, '#c2a27c', 12, (x, .4, 1.0)); [ball((x+r.uniform(-.14, .14), .4+r.uniform(-.14, .14), 1.2), .08, PLAIN, '#b56c34', n=6) for _ in range(6)]
    elif kind == 4:                                  # wooden toys: nutcrackers, blocks, horses
        for i in range(9):
            x = -1.2+i*.3; c = r.choice(['#b3121a', '#254f8a', '#1d6b4d', '#c8952e']); lathe([(.05, 0), (.05, .16), (.065, .17), (.065, .34), (.04, .36), (.05, .38), (.05, .47), (.055, .48), (.05, .60), (0, .62)], PLAIN, c, 9, (x, -.8, 1.01), rough=50); ball((x, -.845, 1.43), .04, PLAIN, '#e8c8a8', n=6)
        for i in range(24): x, y, q = r.uniform(-1.3, 1.3), r.uniform(-1.42, -1.05), r.uniform(.04, .07); box(x-q, y-q, 1.01, x+q, y+q, 1.01+2*q, PLAIN, r.choice(['#c8952e', '#b3121a', '#e8e2d6', '#3d6276', '#1d6b4d']), .006)
        for i in range(5): x = -1.1+i*.52; box(x-.13, .5, 1.25, x+.13, .58, 1.42, PLANK, '#c98a4a', .02); box(x+.08, .5, 1.4, x+.17, .58, 1.6, PLANK, '#c98a4a', .02); [box(x+q-.015, .5, 1.05, x+q+.015, .58, 1.25, PLANK, '#c98a4a') for q in (-.1, .1)]
    elif kind == 5:                                  # wreaths, mistletoe and small trees
        for i in range(8): x, z = -1.3+i*.37, 1.62+.22*(i % 2); pipe([(x+.17*math.cos(a), -.35, z+.17*math.sin(a)) for a in np.linspace(0, 6.28, 13)], .05, FIR, r.choice(['#5c7a58', '#6f8a5c', '#4f7060']), 0); [ball((x+.17*math.cos(a), -.41, z+.17*math.sin(a)), .02, PLAIN, '#c01818', n=5) for a in (0.3, 1.9, 3.6, 5.2)]
        for i in range(11): x = -1.45+i*.28; h = r.uniform(.3, .6); lathe([(.13, .06), (.05, h*.5), (.09, h*.5), (0, h)], FIR, r.choice(['#5c7a58', '#4f7060']), 7, (x, -1.05, 1.01)); lathe([(.05, 0), (.06, .08)], PLAIN, '#b0522c', 7, (x, -1.05, 1.0))
        for i in range(5): box(-1.5+i*.62, .2, 1.0, -1.05+i*.62, .8, 1.25, BOARD, '#a07c5a', .01); blob((-1.27+i*.62, .5, 1.22), .22, .2, i, 8, 3)
    elif kind == 6:                                  # lanterns of coloured glass
        for i in range(13): x = -1.3+i*.215; z = 1.62+.2*((i*5) % 3); c = r.choice(['#ffb050', '#ff7038', '#ffd890', '#7fe0c0', '#ff9a5a']); rod((x, -.55+.3*(i % 2), z+.13), (x, -.55+.3*(i % 2), 2.3), .006, IRON, IR, 3); lathe([(0, -.13), (.07, -.09), (.095, 0), (.07, .09), (0, .13)], PLAIN, c, 8, (x, -.55+.3*(i % 2), z), emit=4)
        for i in range(9): x = -1.25+i*.31; h = r.uniform(.16, .30); box(x-.07, -1.25, 1.01, x+.07, -1.11, 1.01+h, IRON, '#3a3026', .01); box(x-.05, -1.255, 1.04, x+.05, -1.105, 1.0+h-.03, PLAIN, r.choice(['#ffb050', '#ff8a48', '#ffd890']), 0, emit=5)
    elif kind == 7:                                  # cheeses, jars and apples
        for i in range(9): x = -1.4+i*.34; q = r.uniform(.11, .17); lathe([(0, 0), (q, 0), (q, .13), (0, .14)], PLAIN, r.choice(['#d9a640', '#b3241c', '#e8d8a8', '#8a5a2c']), 14, (x, -.85, 1.01+.0), rough=80)
        for i in range(34): ball((r.uniform(-1.5, 1.5), r.uniform(-1.45, -1.1), 1.07), .055, PLAIN, r.choice(['#a5181c', '#b3301c', '#7a9a38', '#c8952e']), n=7, rough=45)
        for j in range(2):
            box(-1.55, .75, 1.3+j*.42, 1.55, 1.12, 1.34+j*.42, BOARD, wood, .008)
            for i in range(14): lathe([(.07, 0), (.075, .16), (.05, .19), (.055, .24), (0, .25)], PLAIN, r.choice(['#a5341c', '#d08a2a', '#6a1c34', '#5a7a2c', '#c8b070']), 8, (-1.4+i*.21, .92, 1.34+j*.42), rough=40)
    else:                                            # stars, baubles and wool
        for i in range(9): star((-1.3+i*.325, -.55, 1.62+.14*(i % 2)), .13, r.choice(['#ffcf80', '#ff7a50', '#fff0d0']), 5)
        for i in range(40): ball((r.uniform(-1.5, 1.5), r.uniform(-1.42, -.9), 1.07), .06, PLAIN, r.choice(['#b3121a', '#c8952e', '#c9d3dc', '#1d6b4d', '#254f8a']), n=8, rough=25)
        for i in range(8): box(-1.45+i*.37, .6, 1.02, -1.15+i*.37, .95, 1.02+r.uniform(.15, .4), CLOTH, r.choice(['#b3463c', '#d9d2c4', '#3d6276', '#c79a3e']), .05, 2)
    for s in (-1, 1): blob((s*w, d*.4, -.03), 1.0, .3, kind*3+s, 12, 4)
    blob((0, d, -.03), 1.7, .32, kind+7, 14, 4); done(name, 1.2, 24)
def stall_a(): stall('stall_a', 0)
def stall_b(): stall('stall_b', 1)
def stall_c(): stall('stall_c', 2)
def stall_d(): stall('stall_d', 3)
def stall_e(): stall('stall_e', 4)
def stall_f(): stall('stall_f', 5)
def stall_g(): stall('stall_g', 6)
def stall_h(): stall('stall_h', 7)
# ---------------- tall ships
def ship(name, L, B, masts, hullc, mh, bark):
    D = 2.5; S = hullshape(L, B, D, 22, 9, 1.05, 2.1, .58, -.6); hull(S, TAR, [hullc[0]]*5+[hullc[1]]+[hullc[0]]+[hullc[2]]*2, rough=130)
    for j, c in ((5, '#d9c9a0'), (7, '#d9c9a0'), (9, '#8a6a48')): [pipe([(s*(r[j][0]+.03), r[j][1], r[j][2]) for r in S], .055 if j < 9 else .10, PLAIN, c, 0) for s in (-1, 1)]
    dk = [(r[7][0]*.97, r[7][1], r[7][2]) for r in S]; V = [(s*p[0], p[1], p[2]-.05) for p in dk for s in (-1, 1)]; mesh(V, [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(dk)-1)], BOARD, '#a58a6c', 40)
    V = [(f*p[0]*.93, p[1], p[2]+(.13 if abs(f) < .9 else -.02)+.07*mn.noise(Vector((f*2, p[1]*.6, 1)))) for p in dk for f in (-1, -.5, 0, .5, 1)]; mesh(V, [(i*5+j, i*5+j+1, i*5+j+6, i*5+j+5) for i in range(1, len(dk)-2) for j in range(4)], SNOW, WHITE, 80)
    [pillow_line([(s*r[9][0], r[9][1], r[9][2]+.08) for r in S[1:]], .10, .10) for s in (-1, 1)]
    # deckhouse with lit windows, hatch, wheel
    y0, y1 = L*.20, L*.36; zd = dk[int(22*.78)][2]-.05; box(-1.35, y0, zd, 1.35, y1, zd+1.75, PLANK, '#d9d2c4', .03); box(-1.5, y0-.15, zd+1.75, 1.5, y1+.15, zd+1.85, BOARD, '#8a6a48', .02); pillow(-1.5, y0-.15, 1.5, y1+.15, zd+1.85, .26, 9, 9, 3.)
    for s, a in ((1, math.pi/2), (-1, -math.pi/2)):
        for q in np.linspace(y0+.6, y1-.6, 3): M_ = Matrix.Translation((0, q, zd+.7))@Matrix.Rotation(a, 4, 'Z')@Matrix.Translation((0, -1.35, 0)); place(frame, M_, .5, .6, 2, 2, .06, .05, .06, '#8a6a48', 0, False, False); place(pane, M_, -.25, 0, .25, .6, -.03, 3)
    box(-.8, -L*.02, zd-.2, .8, L*.08, zd+.35, BOARD, '#8a6a48', .02); pillow(-.8, -L*.02, .8, L*.08, zd+.35, .2, 7, 6, 8.)
    st = S[-1]; y = st[0][1]                         # stern gallery
    for x in (-.8, 0, .8): M_ = Matrix.Translation((x, y+.05, D+.35))@Matrix.Rotation(math.pi, 4, 'Z'); place(frame, M_, .5, .55, 2, 2, .06, .06, .06, '#d9c9a0', 0, False, False); place(pane, M_, -.25, 0, .25, .55, -.03, 3)
    lant(0, y+.35, D+1.7, 1.3)
    bow = np.array([0, S[0][-1][1], S[0][-1][2]]); tip = bow+[0, -L*.24, L*.085]; rod(bow+[0, 1.6, -.4], tip, .17, BOARD, '#b08a62', 8, r2=.07); line(bow+[0, 0, -1.6], tip, .02); top = {}
    def bulbs(a, b, sag=.35, n=None, e=8):
        a, b = np.array(a, float), np.array(b, float); n = n or max(4, int(np.linalg.norm(b-a)/.55))
        for i in range(1, n): t = i/n; octa(a+(b-a)*t-np.array([0, 0, sag*4*t*(1-t)]), .05, '#ffc27a', e)
    for k, (f, h) in enumerate(masts):
        y = -L/2+L*f; h = h*mh; zb = zd; rod((0, y, zb-.3), (0, y+.012*h, h*.62), .19, BOARD, '#c6a27a', 10, r2=.14); rod((0, y+.01*h-.16, h*.56), (0, y+.018*h, h), .11, BOARD, '#c6a27a', 8, r2=.05); box(-.62, y-.25, h*.585, .62, y+.65, h*.60, BOARD, '#8a6a48', .02); pillow(-.62, y-.25, .62, y+.65, h*.60, .1, 5, 5, k); top[k] = (y, h)
        hb = S[int(22*f)][9][0]
        for s in (-1, 1):                            # shrouds and ratlines
            foot = [(s*(hb+.12), y+q, S[int(22*f)][9][2]) for q in (-.6, -.05, .5, 1.05)]; head = (s*.18, y+.1, h*.575); [line(a, head, .016) for a in foot]
            for q in np.linspace(.08, .86, 13): a, b = [np.array(p)+(np.array(head)-p)*q for p in (foot[0], foot[-1])]; line(a, b, .009)
            [line((s*.6, y+.2+q, h*.60), (s*.05, y+.02*h, h*.93), .011) for q in (-.2, .3)]
        if bark or k < len(masts)-1:
            for q, wd in ((.36, 1.), (.55, .82), (.74, .62), (.88, .45)):
                hw = B*.98*wd; zy = h*q; yy = y-.30; rod((-hw, yy, zy), (0, yy, zy), .045, BOARD, '#b08a62', 6, r2=.085); rod((0, yy, zy), (hw, yy, zy), .085, BOARD, '#b08a62', 6, r2=.045)
                P = [(x, yy-.02, zy+.15+.02*math.sin(i*1.9)) for i, x in enumerate(np.linspace(-hw*.92, hw*.92, 15))]; pipe(P, .15, CLOTH, '#c9c0ac', 1, taper=[.5+.6*math.sin((i+.5)/15*math.pi)+.12*(i % 2) for i in range(15)]); pillow_line([(p[0], p[1], p[2]+.13) for p in P], .11, .09)
                [line((s*hw*.95, yy, zy), (0, y+.02*h, min(h, zy+h*.14)), .010) for s in (-1, 1)]
        else:
            pass
        yb = y+L*.2; zg = zb+2.6 if k else zb+3.0      # gaff and boom with furled sail
        if k == len(masts)-1 or not bark: rod((0, y+.15, zg), (0, yb, zg+.35), .08, BOARD, '#b08a62', 7, r2=.05); P = [(0, y+.3+(yb-y-.5)*i/12, zg+.26+.35*i/12) for i in range(13)]; pipe(P, .2, CLOTH, '#c9c0ac', 1, taper=[.7+.5*math.sin((i+.5)/13*math.pi)+.12*(i % 2) for i in range(13)]); pillow_line([(p[0], p[1], p[2]+.17) for p in P], .14, .1); line((0, yb, zg+.35), (0, y+.02*h, h*.8), .012)
    ks = sorted(top); y, h = top[0]; line(tip, (0, y, h*.93), .016); line(tip, (0, y, h*.60), .02); line((bow+tip)/2, (0, y, h*.60), .02); bulbs(tip, (0, y, h*.95))
    for a, b in zip(ks, ks[1:]): (y0, h0), (y1, h1) = top[a], top[b]; line((0, y0, h0*.93), (0, y1, h1*.93), .014); line((0, y0+.3, zd+.4), (0, y1, h1*.6), .016); bulbs((0, y0, h0*.96), (0, y1, h1*.96), .5)
    y, h = top[ks[-1]]; bulbs((0, y, h*.96), (0, S[-1][-1][1], S[-1][-1][2]+.3)); line((0, y, h*.95), (0, S[-1][-1][1], S[-1][-1][2]), .014)
    for k in ks: y, h = top[k]; octa((0, y+.02*h, h+.12), .09, '#ffd08a', 12); quad((0, y+.02*h, h-.1), (0, y+.02*h+1.1, h-.2), (0, y+.02*h+1.1, h-.75), (0, y+.02*h, h-.65), CLOTH, '#a02020'); quad((0, y+.02*h, h-.65), (0, y+.02*h+1.1, h-.75), (0, y+.02*h+1.1, h-.2), (0, y+.02*h, h-.1), CLOTH, '#a02020')
    for i in range(22): s = -1 if i % 2 else 1; r = S[i][1]; blob((s*(S[i][3][0]+.35), S[i][3][1], -.04), RND.uniform(.8, 1.3), RND.uniform(.25, .55), i, 10, 4, rough=.5)
    for i in range(1, 22, 2):                        # icicles under the rail
        for s in (-1, 1): p = S[i][8]; [rod((s*(p[0]+.03), p[1]+q*.3, p[2]), (s*(p[0]+.03), p[1]+q*.3, p[2]-RND.uniform(.15, .6)), .022, PLAIN, '#cfe6f2', 4, r2=.002, rough=20) for q in range(4)]
    done(name, 2.5, 24)
def line(a, b, r): rod(a, b, r, CLOTH, '#6e6250', 3)
def pillow_line(P, w, h):
    V = []; Fc = []; n = len(P)
    for i, p in enumerate(P):
        q = np.array(P[min(i+1, n-1)], float)-np.array(P[max(i-1, 0)], float); t = np.array([-q[1], q[0], 0]); t /= np.linalg.norm(t)+1e-9; k = .6 if i in (0, n-1) else 1+.3*mn.noise(Vector(np.array(p)*1.7)); V += [np.array(p)-t*w, np.array(p)-t*w*.6+[0, 0, h*k*.8], np.array(p)+[0, 0, h*k], np.array(p)+t*w*.6+[0, 0, h*k*.8], np.array(p)+t*w]
    for i in range(n-1): Fc += [(i*5+j+1, i*5+j, i*5+j+5, i*5+j+6) for j in range(4)]
    mesh(V, [f[::-1] for f in Fc], SNOW, WHITE, 80)
def ship_a(): ship('ship_a', 34, 7.2, [(.24, .94), (.50, 1.), (.76, .82)], ('#8a6a52', '#e0d3b0', '#4a545c'), 27, True)
def ship_b(): ship('ship_b', 23, 5.6, [(.33, .95), (.66, 1.)], ('#3a7074', '#e0d3b0', '#a83a2a'), 21, False)
def ship_c(): ship('ship_c', 29, 6.6, [(.34, 1.), (.66, .96)], ('#4c545e', '#efe6d0', '#5a2a22'), 24, True)
def ship_d(): ship('ship_d', 37, 7.4, [(.22, .9), (.44, 1.), (.66, .97), (.84, .72)], ('#d8d2c2', '#7c1f17', '#d8d2c2'), 25, True)
def ship_e(): ship('ship_e', 18, 5.2, [(.42, 1.)], ('#7a2a1c', '#d9b25a', '#5a3a26'), 18, False)
def ship_f(): ship('ship_f', 25, 5.8, [(.30, 1.), (.72, .78)], ('#2c4a34', '#e0d8c4', '#8a6a48'), 22, False)
# ---------------- tram (runs along +x/-x: length on the x axis, 12.4 m)
def tram():
    L, w = 6.2, 1.12; red, cr = '#a3231b', '#eee2c4'
    V = []; prof = [(-L, .55), (-L, .8)]
    def shell(z0, z1, col, layer=PLAIN, inset=0., **k):
        A = [(-L+.55, -w), (L-.55, -w), (L-.08, -w*.62), (L, -w*.3), (L, w*.3), (L-.08, w*.62), (L-.55, w), (-L+.55, w), (-L+.08, w*.62), (-L, w*.3), (-L, -w*.3), (-L+.08, -w*.62)]; q = 1-inset; n = len(A); V = [(x*q if abs(x) < 0 else x-math.copysign(inset, x), y-math.copysign(inset, y), z) for z in (z0, z1) for x, y in A]; mesh(V, [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+[tuple(range(n, 2*n))]+[tuple(range(n))[::-1]], layer, col, 25, **k)
    shell(.42, 1.45, red, rough=60); shell(1.43, 1.50, '#d8b45a', inset=-.02, rough=60); shell(1.5, 1.56, cr, rough=60); shell(2.62, 2.92, cr, rough=60); shell(2.9, 2.97, red, inset=-.06, rough=60); shell(1.5, 2.64, '#1a1512', inset=.16)
    for s in (-1, 1):
        for i in range(9): x = -L+.62+i*(2*L-1.24)/8; box(x-.07, s*w-s*.10, 1.5, x+.07, s*w, 2.64, PLAIN, cr, .01, rough=70)
        M_ = Matrix.Rotation(0 if s < 0 else math.pi, 4, 'Z')
        for i in range(8): a = -L+.69+i*(2*L-1.24)/8; place(pane, M_, a, 1.56, a+(2*L-1.24)/8-.14, 2.62, -w+.05, 4)
        box(-2.2, s*(w+.02), .62, 2.2, s*(w+.0), 1.28, PLAIN, '#8a1c15', 0, rough=60); box(-1.9, s*(w+.04), .72, 1.9, s*w, 1.18, PLAIN, '#ead9ae', .01, rough=60); box(-L+.5, s*w*.9, .18, L-.5, s*w, .42, IRON, '#2c2f33', .02)
    for s in (-1, 1):
        M_ = Matrix.Rotation(s*math.pi/2, 4, 'Z'); place(pane, M_, -.62, 1.56, .62, 2.62, -L+.02, 4); [box(s*L-s*.02, y-.04, 1.5, s*L+s*.03, y+.04, 2.64, PLAIN, cr, .01) for y in (-.68, .68)]
        for t in (-1, 1):
            A_ = np.array([s*(L-.55), t*(w-.03)]); B_ = np.array([s*(L-.06), t*(w*.62-.02)]); m_ = (A_+B_)/2; nn = np.array([s*.42, t*.49]); nn /= np.linalg.norm(nn); place(pane, Matrix.Translation((m_[0]+nn[0]*.0, m_[1]+nn[1]*.0, 0))@Matrix.Rotation(math.atan2(nn[0], -nn[1]), 4, 'Z'), -.31, 1.56, .31, 2.62, -.0, 4)
        ball((s*(L+.03), 0, 1.0), .15, PLAIN, '#ffe6b8', (.5, 1, 1), 12, emit=15); lathe([(.17, 0), (.20, .03), (.17, .06)], IRON, '#c9a24a', 14, (0, 0, 0)) if 0 else None; box(s*(L-.05), -.8, .3, s*(L+.28), .8, .46, IRON, '#2c2f33', .03); box(s*(L+.02), -.45, 2.68, s*(L+.08), .45, 2.88, PLAIN, '#ffd890', .01, emit=5)
        [octa((s*(L+.03), y, 1.3), .05, '#ff3020', 5) for y in (-.7, .7)]
        for q in (-1.7, 1.7): [rod((s*3.3+q*.45, t*.72, .34), (s*3.3+q*.45, t*.82, .34), .34, IRON, '#3a3d40', 14) for t in (-1, 1)]
    prof = [(w+.12, 2.95), (w*.9, 3.12), (w*.5, 3.24), (0, 3.28)]; V = [(sx*(L+.12-(.6*(1-y/(w+.12)) if 0 else 0)), sy*y, z) for sx in (-1, 1) for sy, (y, z) in [(-1, p) for p in prof]+[(1, p) for p in prof[::-1][1:]]]; mesh(V, [(i, i+7, i+8, i+1) for i in range(6)], IRON, '#4a4f52', 50); [mesh([V[k*7+i] for i in range(7)], [tuple(range(7))], IRON, '#4a4f52', 10) for k in (0, 1)]
    pillow(-L-.05, -w-.02, L+.05, w+.02, 3.06, .34, 22, 8, 4., .2); rod((0, 0, 3.3), (.5, 0, 3.9), .03, IRON, IR, 5); rod((.5, 0, 3.9), (-.2, 0, 4.9), .025, IRON, IR, 5); rod((-.2, -.7, 4.9), (-.2, .7, 4.9), .025, IRON, IR, 5)
    P = [(-L+(2*L)*i/40, -w-.05, 2.98-.10*abs(math.sin(i/40*math.pi*8))) for i in range(41)]
    for s in (-1, 1): [octa((p[0], p[1]*-s, p[2]), .03, '#ffc277', 8) for p in P]
    done('tram', .9)
names = [n for n in ('w_case w_tall w_shut w_arch w_small w_shop d_panel d_plank d_hoist hoist chimney dormer icicles icicles2 lantern post1 post2 post3 hanglamp bigstar icelamp mark_post mpole brazier bollard bench barrels crates sled bike woodpile fir_a fir_b potfir birch_a birch_b great_tree pile_a pile_b pile_c grave_a grave_b statue boat hut stall_a stall_b stall_c stall_d stall_e stall_f stall_g stall_h ship_a ship_b ship_c ship_d ship_e ship_f dormer2 dormer3 tram').split() if not ONLY or n in ONLY]
for n in names: globals()[n]()
G.save(OUT+'kit.glb' if not ONLY else WORK+'kit_test.glb'); import json; json.dump(INFO, open(WORK+('kit.json' if not ONLY else 'kit_test.json'), 'w')); print('KIT', INFO, os.path.getsize(OUT+'kit.glb')>>10 if not ONLY else '')
