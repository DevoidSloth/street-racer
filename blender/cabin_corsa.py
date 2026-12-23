"""Corsa Quaranta : 1987 turbo race car with plates. Bare carbon-kevlar tub, felt-covered dash board, one binnacle, cable door pulls, open sills, dogleg gate, drilled pedals, red cloth shells."""
from cabin_lib import *
META = dict(rpm=10000, speed=360, boost=(0, 2), gears=5, lit=(.55, 1.0, .45), glow=.8, screen='none', ratio=7, lean=.38, dash=.9, foot=(.30, .42, .24))
EYE = (-.33, .370, .960)
DIAL = dict(font='helv', ink=(255, 120, 40), face=(8, 8, 9), lit=(255, 120, 45), red=(255, 40, 20), rpm=10, redline=7.75, speed=360, sub='giri x1000', turned=False, tk=.8, g=dict(A=dict(sz=.10), B=dict(sz=.085, skip=3), s0=dict(k='temp', arc=60), s2=dict(k='boost', n=4, sub=5, names=['0', '.5', '1', '1.5', '2'], title='bar', unit='', red=.7), s3=dict(k='oilp', unit='OLIO')))
CF = (.030, .028, .022); FELT = (.050, .051, .054); BK = (.014,)*3; RD = (.36, .018, .016)
def build(k, B, c):
    X = Ctx(k, B, c, EYE); H, Y0, zf = X.H, X.Y0, X.zf
    # flat grey felt board: a shelf with a rolled edge and nothing behind it
    s = lambda x, z, d=0.: [(.66, z+.012, .10), (x+.015, z, .035), (x, z-.075, .03), (x+.05, z-.105+d, .02), (x+.12, z-.11+d, 0)]
    D = Dash(X, {0: s(.425, .800), .22: s(.425, .800), .45: s(.42, .797), .66: s(.44, .790), .745: s(.48, .785)}, mat='liner', col=FELT)
    defrost(X, D, -.58, .58, .045, .013); dashtop(X, D, ((-.45, .18),), (.10,)*3, -.030, sensor=None)
    for y in (-.62, -.22, -.03, .63): f = D.fr(y, .757, .001); m_round(X, f, .031, lcol=(.03,)*3, lip='hard', blades=0, ring=True); k.lathe(f.at(0, 0, -.006), [(.028, 0), (.024, .004), (.010, .007), (.00001, .0075)], 'hard', 36, col=(.018,)*3); [k.box(f.at(0, 0, .001).rot(i*math.pi/4), .054, .002, .003, 'hard', .0005, col=(.02,)*3, edges='none') for i in range(4)]
    # binnacle: black crackle box, three dials, orange figures
    F = face((.365, Y0, .795), .22); o = ccwf([(-.165, -.064), (.165, -.064), (.172, .030), (.120, .066), (-.120, .066), (-.172, .030)], .022, 6); housing(k, F, o, L=.17, mat='hard', col=BK, lip=.006, drop=.010, taper=.008, d0=.03); k.pivots['cluster'] = dict(o=F.o.tolist(), axis=F.z.tolist(), up=F.y.tolist())
    cluster(k, F.at(0, 0, -.032), grow(o, -.005), [(-.045, .0, .0520, 'A', 'n_rpm', 125, -125, dict(needle=(1., .22, .03), lip='gloss')), (.068, .0, .0520, 'B', 'n_speed', 125, -125, dict(needle=(1., .22, .03), lip='gloss')), (-.130, .006, .0265, 's2', 'n_boost', 135, -135, dict(needle=(1., .22, .03), lip='gloss', pts=.8, hub=.005))], warn=[(n, .143, .036-i*.0165, .0095) for i, n in enumerate(('left', 'right', 'beam', 'oil', 'batt'))], fcol=(.010,)*3, gd=.018)
    # three little gauges standing on the board to the right of the binnacle
    for i, (cl, nd, a) in enumerate((('s0', 'n_temp', 60), ('s3', 'n_oil', 60), ('s1', 'n_fuel', 60))): f = face((.405, Y0-H*(.235+i*.072), .822), .12); pod(k, f, .0260, cl, nd, a, -a, L=.05, lip='gloss', needle=(1., .22, .03), foot=.010)
    # bare board under the shelf: aluminium panel with switches, fan sliders and the ignition
    P = Stack(X, [(.470, .690), (.455, .600), (.440, .520)], [(0, .150), (1, .118)]); P.face(0, P.len, [], 'carbon', CF, inset=0); f = P.fr(.040); k.slab(f, rr((0, 0), .232, .058, .004, 4), .0025, 'alu', .0008, col=(.30,)*3); bolts(k, f.at(0, 0, .0025), [(a*.109, b*.022) for a in (1, -1) for b in (1, -1)], .0028)
    for i, n in enumerate(('pump1', 'pump2', 'fan', 'lights', 'wiper')): g = f.at((i-2)*.041, .004, .0025); toggle(k, g, guard=i < 2, h=.016); label(k, g.at(0, -.0195, .0003), n, .0042, col=(.02,)*3)
    f = P.fr(.108); m_sliders(X, f, .150, .046, 2); f = P.fr(.108, .100); pushbtn(k, f, .0115, (.45, .02, .015), 'alu', 'start', (.3,)*3)
    # tunnel: bare weave, exposed gate, handbrake at the sill side
    top = lambda x: np.interp(x, [-.70, -.30, .10, .30, .48], [.400, .405, .420, .440, .500]); console(X, -.092, .092, .50, -.62, top, mat='carbon', col=CF, flank='carbon')
    g = facing(Fr((.115, 0, .422), (0, -1, 0), (1, 0, 0)), (0, 0, 1)); gate(k, g); lever(k, Fr(g.o, (0, -1, 0), (1, 0, 0)).tilt(-.06), .118)
    handbrake(k, Fr((-.33, .052*H, .412), (1, 0, 0), (0, 1, 0)), .225, st=(.03,)*3, up=.20)
    f = facing(Fr((-.10, -.045*H, .408), (0, -1, 0), (1, 0, 0)), (0, 0, 1)); pushbtn(k, f, .013, (.03,)*3, 'satin', 'heat', (.06,)*3); k.box(f.at(0, .07), .050, .040, .012, 'hard', .002, col=BK); key(k, f.at(0, .07, .012), .030, .018, 'hazard', lh=.012)
    # exposed wiring and hose under the dash
    for i, (r, cc) in enumerate(((.007, BK), (.005, (.25, .02, .01)), (.009, (.02,)*3), (.004, (.02, .03, .12)))): k.tube(curve([(.60, .70, .640-i*.012), (.63, .40, .600-i*.02), (.62, .05, .615-i*.016), (.64, -.35, .590-i*.018), (.60, -.70, .650-i*.01)], 40), r, 'rubber' if i % 2 == 0 else 'webbing', 8, col=cc); 
    for y in (-.5, -.2, .2, .5): k.box(face((.618, y, .592), 0), .012, .085, .006, 'alu', .001, col=(.3,)*3)
    # wheel, pedals
    W = face((.185, Y0, .660), .34); wheel_sport(k, W, .176, .040, mat='alu', col=(.018,)*3, rmat='suede', rcol=(.030,)*3, st=(.12,)*3, slots=1, emblem='emb_forty', mark=(.45, .36, .03)); column(k, W, .18, keyside=-1); pedals(k, .610, Y0-.02, zf)
    # doors: one bare moulding, a cable and a sliding pane
    doors(X, .72, -.58, th=.052, arm=(.40, .030), armx=(.05, .98), mats=('carbon', 'liner', 'hard'), cols=(CF, FELT, BK), ins=[(.10, .93), (.92, .93), (.92, .56), (.12, .56)], stitch=None, spk=None, pocket=True, handle='cable', hx=(.30, .70), pull='strap', win='none', bulge=.0, top=.012)
    for sd in (1, -1): f = facing(Fr((.0, sd*(X.yin(0., .55)-.055), .60), (1, 0, 0), (0, 0, 1)), (0, -sd, 0)); bolts(k, f, [(x, z) for x in np.linspace(-.52, .62, 7) for z in (-.06,)], .0034)
    # wide open sills in bare weave
    for sd in (1, -1): ys = X.yin(0, .35)-.10; S_ = lambda x, y, sd=sd, ys=ys: np.stack([x, sd*y, zf+.150-1.6*np.clip(ys-.075-y, 0, 1)-.10*np.clip(y-ys-.03, 0, 1)], -1); k.sheet(S_, dens(A((-.60, ys-.14), (.66, ys-.14), (.66, ys+.075), (-.60, ys+.075)), .04), [], 'carbon', .003, .01, step=(.06, .018), flipn=sd < 0, dirn=(0, 0, -1), col=CF)
    seats(X, .38, SHELL, harness=RD, both=True, col=RD, ins=RD, acc=(.05, .01, .01), fab='fabric', imat='fabric', back='carbon', rails=True, quilt=(.12, .20), ed=0)
    # bulkhead: weave with a window, padded headrests, extinguisher, rear cage hoop
    quarters(X, -.565, -.74, zf+.05, .66, z1=.85, th=.135, mat='carbon', col=CF); rearwall(X, -.650, 1.050, .72, mat='carbon', col=CF, lean=.04, pads=0, w1=.50, cut=rr((0, .950), .80, .115, .03, 6)); k.sheet(lambda y, z: np.stack([-.658-.04*(z-zf), y, z], -1), rr((0, .950), .83, .14, .03, 6), [], 'glass', .001, 0, edges='none', step=.1); extinguisher(k, Fr((.330, -H*.20, zf+.075), (1, 0, 0), (0, 0, 1)), .27, .045); [k.box(Fr((.330, -H*(.20+q), zf+.02), (1, 0, 0), (0, 1, 0)), .11, .02, .03, 'alu', .002, col=(.3,)*3) for q in (.06, .20)]
    room(X, -.60, zt=.385, tw=.085, sill=zf+.02, ys=.64, xb=-.74, lcol=(.032, .032, .034), pcol=(.020,)*3, roofmat='liner', pmat='hard', carpet=(.012, .012, .013), mats=False); 
    for y in (Y0, -Y0): f = facing(Fr((.40, y, zf+.010), (0, -1, 0), (1, 0, 0)), (0, 0, 1)); k.slab(f, rr((0, 0), .34, .46, .02, 5), .004, 'rubber', .0015, col=(.012,)*3); [k.box(f.at(0, (i-9)*.022, .004), .31, .008, .002, 'rubber', .0006, col=(.013,)*3, lo=1) for i in range(19)]
    mirrorkit(X, .235, .060, .205, .050, .05, rear=1.0); visors(X, .03, .145, .11, .38, col=(.034,)*3, mat='liner', drop=.010, label_=False)
