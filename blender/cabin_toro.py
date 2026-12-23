"""Toro V12 : modern mid-engined wedge, left-hand drive. Hexagon theme, virtual cluster under a visor, bridge of toggle switches, start button under a red guard, paddles, no lever, lightweight shells."""
from cabin_lib import *
META = dict(rpm=9000, speed=360, boost=(-1, 2), gears=7, lit=(1.0, .72, .42), glow=.8, screen='tft', accent='#ff8a1a', mode='CORSA', clim='#ffd9a0', radio='#ffd9a0', gearc='#ffffff', ratio=6.5, lean=.42, dash=.9, paddle=True, foot=(.9, .45, .12))
EYE = (-.335, .385, .965)
DIAL = dict(font='dinc', ink=(236, 238, 240), face=(12, 12, 14), lit=(255, 190, 120), red=(235, 38, 20), rpm=9, redline=8.5, speed=360, sub='x1000')
ST = (.62, .24, .02); LE = (.028, .028, .031); AL = (.044, .044, .048); CF = (.016,)*3
def build(k, B, c):
    X = Ctx(k, B, c, EYE); H, Y0, zf = X.H, X.Y0, X.zf
    # long shelf, a sharp crease, then a face leaning away from the knees
    s = lambda top, lip, mid, low, xl=.0: [(.72, top, .12), (.455+xl, lip, .022), (.430+xl, mid, .03), (.500+xl, low, .02), (.56+xl, low-.015, 0)]
    vents = [(y, .735) for y in (.62, .135, -.135, -.62)]; hx = lambda y, z, w, h: [(y-w, z), (y-w*.56, z-h), (y+w*.56, z-h), (y+w, z), (y+w*.56, z+h), (y-w*.56, z+h)]
    D = Dash(X, {0: s(.812, .806, .72, .640), .16: s(.812, .806, .72, .640), .20: s(.808, .796, .715, .632), .45: s(.806, .790, .71, .625), .62: s(.804, .788, .71, .628, .012), .745: s(.798, .782, .71, .635, .05)}, mat='soft', col=LE, holes=[dict(o=lambda q, y=y, z=z: q.front(ccwf(hx(y, z, .062, .036), .006, 4)), d=.02, r=.002) for y, z in vents])
    D.seam(D.crest(-.72, .72, -.035), ST); D.seam(D.line(.655, -.72, .72), ST); defrost(X, D, -.55, .55, .055, .013); dashtop(X, D, ((.47, .20), (-.47, .20)), None, gapdx=.030, sensor=.0)
    for y, z in vents:
        f = D.fr(y, z); k.sheet(lambda u, v, f=f: f(u, v, .003), ccwf(hx(0, 0, .069, .042), .006, 4), [ccwf(hx(0, 0, .055, .030), .004, 4)], 'satin', .002, .008, dirn=-f.z, hdir=-f.z, hd=[.02], col=(.045,)*3); k.quad(f, .11, .062, 'void', -.030, col=(.003,)*3)
        for i in range(5): v = (i-2)*.0125; w = .108-abs(v)*.95; k.box(f.at(0, v, -.006).tilt(.35), w, .0022, .010, 'hard', .0008, col=(.028,)*3, edges='all', lo=1)
        k.slab(f.at(0, 0, -.002), ccwf(hx(0, 0, .012, .0075), .001, 2), .006, 'satin', .001, col=(.35, .16, .02))
    # passenger panel: suede inlay with a carbon rail
    pf = lambda q: D.front(ccwf(q, .012, 5)); sg = -H; q = pf([(sg*.24, .690), (sg*.53, .690), (sg*.51, .775), (sg*.26, .775)]); k.sheet(D.L, grow(ccw(q*D.sc), -.001)/D.sc, [], 'suede', .003, .004, step=(.025, .02), scale=D.sc, off=.0018, col=AL); D.seam(grow(ccw(q*D.sc), .006)/D.sc, ST, closed=True); label(k, D.fr(sg*.385, .735, .0022), 'toro_', .017)
    # visor and virtual cluster
    F = face((.372, Y0, .800), .16); o = ccwf([(-.150, -.060), (.150, -.060), (.182, .0), (.120, .062), (-.120, .062), (-.182, 0)], .016, 6); housing(k, F, o, L=.20, mat='leather', col=LE, lip=.008, drop=.006, taper=.012, d0=.028); k.pivots['cluster'] = dict(o=F.o.tolist(), axis=F.z.tolist(), up=F.y.tolist())
    cluster(k, F.at(0, 0, -.030), grow(o, -.006), [], warn=[('left', -.128, .030), ('right', .128, .030), ('hb', -.142, .006), ('oil', -.128, -.022), ('engine', -.112, -.040), ('beam', .142, .006), ('fuel', .128, -.022), ('belt', .112, -.040)], face='gloss', fcol=(.006,)*3, lcd=[(0, 0, .108, .108, (0, 0, .5, .5))], glass=False); G = F.at(0, 0, -.028)
    for sd in (1, -1): k.slab(G.at(sd*.082, -.002), ccwf(hx(0, 0, .021, .034), .003, 3), .0022, 'carbon', .0005, col=CF)   # carbon wings beside the display
    k.sheet(lambda u, v: F(u, v, -.010), grow(o, -.007), [], 'glass', .0005, 0, step=.06, edges='none'); P, N = k.on(lambda u, v: F(u, v, 0), grow(o, .012)); k.stitch(P[:, :]-F.z*.004+UP*.0008, UP, .0056, .004, .00048, closed=True, col=ST) if 0 else None
    # bridge: a floating arm falling from the dash to the tunnel
    ST_ = Stack(X, [(.440, .690), (.405, .640), (.345, .590), (.235, .545), (.09, .505), (-.06, .488), (-.20, .482)], [(0, .118), (.35, .112), (1, .098)]); L = ST_.len; P0 = ST_
    ql = [L*q for q in (.0, .155, .30, .47, .70, 1.)]; cc = 'carbon'
    ST_.face(0, ql[1], [rr((0, ql[1]*.52), .150, .048, .004, 5)], 'satin', (.035,)*3, hd=[.006])
    f = ST_.fr(ql[1]*.52, 0, -.004); k.quad(f, .149, .047, 'screen', 0, (.505, .02, .995, .098)); k.quad(f.at(0, 0, .002), .150, .048, 'glass')
    ST_.face(ql[1]+.001, ql[2], [], cc, CF)
    for i in range(6): f = ST_.fr((ql[1]+ql[2])/2, (2.5-i)*.034); toggle(k, f, up=i not in (1, 4), h=.017); label(k, f.at(0, -.0165, .0004), ('strada', 'sport_', 'corsam', 'trac', 'lights', 'def_')[i], .0036)
    f = ST_.fr((ql[2]+ql[3])/2); ST_.face(ql[2]+.001, ql[3], [rr((0, (ql[2]+ql[3])/2), .176, .046, .003, 4)], 'satin', (.030,)*3, hd=[.004]); m_radio(X, f.at(0, 0, -.003), .172, .044, brand='brand3')
    ST_.face(ql[3]+.001, ql[4], [], cc, CF); qm = (ql[3]+ql[4])/2; f = ST_.fr(qm); k.slab(f, ccwf(hx(0, 0, .044, .036), .004, 4), .006, 'satin', .0015, col=(.05,)*3); lidbtn(k, f.at(0, 0, .006))
    for i, n in enumerate(('n_', 'rev', 'lock')): f = ST_.fr(qm, (.068, -.068, 0)[i] if i < 2 else -.068); (pushbtn(k, f, .013, (.03,)*3, 'satin', n, (.10,)*3) if i < 2 else None)
    ST_.face(ql[4]+.001, ql[5], [rr((0, (ql[4]+ql[5])/2), .128, .150, .012, 6)], 'leather', LE, hd=[.03]); f = ST_.fr((ql[4]+ql[5])/2, 0, -.028); k.quad(f, .13, .15, 'rubber', 0, col=(.01,)*3); k.slab(f, rr((.028, .0), .058, .118, .010, 5), .012, 'gloss', .003, col=(.010,)*3)
    f = ST_.fr(ql[4]+.035, .078*H, .001); rocker(k, f, .020, .030, 'p_')
    zc = lambda x: np.interp(x, [-.62, -.20, -.0601, .09, .235, .345, .405, .44], [.470, .478, .484, .500, .538, .580, .625, .680]); console(X, -.100, .100, .40, -.60, lambda x: zc(x)-.012, mat='leather', col=LE, flank='leather')
    ar = Fr((-.40, 0, .478), (0, -1, 0), (1, 0, 0)); S = lambda u, v: ar(u, v, .030-.010*np.abs(u/.085)**3); o2 = dens(rr((0, 0), .172, .30, .022, 7), .014); k.sheet(S, o2, [], 'suede', .010, .025, step=.02, seg=4, dirn=-ar.z, col=AL); pp, n = k.on(S, grow(ccw(o2), -.014)); k.stitch(pp, n*np.sign(n[:, 2:]), .0056, .004, .0005, closed=True, col=ST)
    # bridge flying buttresses in carbon
    for sd in (1, -1): p = curve([(.470, sd*.128, .730), (.425, sd*.127, .655), (.35, sd*.122, .600), (.235, sd*.117, .553), (.09, sd*.112, .512), (-.10, sd*.106, .492)], 60); d = np.gradient(p, axis=0); k.sweep(p, fillet([(-.008, -.040), (-.008, .002), (-.003, .008), (.003, .008), (.008, .002), (.008, -.040)], [0, .003, .004, .004, .003, 0], 4), 'carbon', up=nrm(np.cross(d, A(0, 1, 0)))*A(1, 1, 1)*np.sign(nrm(np.cross(d, A(0, 1, 0)))[:, 2:]), col=CF)
    K1 = knee(X, D, .135, .74, [(.56, .56), (.62, .46), (.72, .40)], 0, mat='hard'); K2 = knee(X, D, -.74, -.135, [(.52, .57), (.54, .47), (.64, .41)], 0, mat='suede', col=AL); 
    f = facing(Fr((.512, -H*.42, .585), (0, -1, 0), (-.1, 0, 1)), (-1, 0, 0)); k.lathe(f.at(0, 0, .010), [(.013, -.01), (.013, .002), (.010, .0045), (.00001, .005)], 'chrome', 28, col=(.3,)*3)
    # wheel: flat bottom, suede grips, hex boss, paddles
    W = face((.190, Y0, .668), .36); bs = ccwf(hx(0, -.004, .066, .052), .016, 6); wheel_air(k, W, .176, bs, ((8, .058, .042), (172, .058, .042), (-90, .050, .036)), .034, .16, 'suede', AL, ST, pad='leather', pcol=LE, emblem='emb_bull', esize=.034, insert='carbon', icol=CF, paddles='carbon', buttons=[(-.082, .010, .018, .010, 'src', (.03,)*3), (.082, .010, .018, .010, 'set_', (.03,)*3), (.045, -.050, .015, .015, None, (.45, .02, .02))]); column(k, W, .17, keyside=-1)
    pedals(k, .720, Y0-.02, zf)
    doors(X, .74, -.56, th=.075, arm=(.52, .070), armx=(.16, .97), mats=('leather', 'suede', 'leather'), cols=(LE, AL, LE), ins=[(.20, .95), (.60, .93), (.94, .72), (.94, .66), (.26, .70)], stitch=ST, spk=('round', .26, .27, .062), handle='hex', hx=(.36, .81), hcol=(.45,)*3, pull='bar', strip=[(.585, .012, 'carbon', CF)], tilt=.02, bulge=.004, squeeze=(.130, .14, .33))
    seats(X, .42, SHELL, harness=None, col=LE, ins=AL, acc=ST, fab='leather', imat='suede', back='carbon', quilt=(.06, .12, .18, .24)); belts3(X, -.50, .80, EYE[0]-.05, yo=.045)
    quarters(X, -.545, -.74, zf+.05, .66, z1=.86, th=.13, mat='leather', col=LE); rearwall(X, -.655, 1.065, .72, mat='suede', col=AL, lean=.06, pads=0, w1=.58); backwall(X, -.722, 1.20, w=.86); q = lambda y, z: np.stack([-.694-.10*(z-zf), y, z], -1)
    for i in range(5): f = facing(Fr((-.653-.06*(.56+i*.055-zf), 0, .56+i*.055), (0, -1, 0), (.06, 0, 1)), (1, 0, 0)); k.box(facing(Fr(f.o+A(.004, 0, 0), (0, -1, 0), (0, 0, 1)), (1, 0, 0)), .95-.05*i, .030, .014, 'leather', .005, .012, col=LE)
    room(X, -.60, zt=zf+.20, tw=.10, sill=zf+.13, ys=.70, xb=-.72, lcol=(.030, .030, .032), pcol=LE, roofmat='suede', pmat='leather', carpet=(.014, .014, .016), medge=(.30, .12, .01))
    visors(X, .245, .115, .10, .40, col=(.030, .030, .033), mat='suede', drop=.012) if 0 else visors(X, .105, .235, .10, .40, col=(.030,)*3, mat='suede', drop=.012); mirrorkit(X, .30, .062, .200, .050, .05, rear=1.00); lamp(X, .02, .10, .05, (.02,)*3)
