"""What grows on a hillside house over three hundred years: lower rooms with a terrace on top, outside stairs, roofed loggias, roof huts, tanks, dormers, arches thrown across the lanes.
Every house draws from its own random stream."""
import numpy as np
Y = np.array([0, 1., 0])
def setup(g): globals().update(g)
def freebox(c, n, w, d, me, road=1.4):
    """front-right... box whose front edge middle is c, facing n, w wide, d deep: does it touch nothing but its own house"""
    t = np.array([n[2], 0, -n[0]]); P = np.array([(c+t*a+n*b)[[0, 2]] for a, b in ((w/2, 0), (-w/2, 0), (-w/2, -d), (w/2, -d))])
    if (drive_sd(P[:, 0], P[:, 1]) > -road).any() or (poly_sd(LT.LAND, P[:, 0], P[:, 1]) < 2).any(): return False
    cen = P.mean(0)
    for j in np.flatnonzero(np.abs(CEN-cen).max(1) < 20):
        if j != me and LT.sat(P*.97+cen*.03, RCT[j]): return False
    for Q in EXTRA:
        if np.abs(Q.mean(0)-cen).max() < 14 and LT.sat(P, Q): return False
    return True
EXTRA = []
def book(c, n, w, d): t = np.array([n[2], 0, -n[0]]); EXTRA.append(np.array([(c+t*a+n*b)[[0, 2]] for a, b in ((w/2, 0), (-w/2, 0), (-w/2, -d), (w/2, -d))]))
def parapet(M, c, tr, n, w, d, y, col, lay, trim, r, sides='flr', h=.9):
    """low wall round a deck: front edge middle c, deck runs back along -n"""
    E = dict(f=(c-tr*w/2, tr, n, w), r=(c+tr*w/2, -n, tr, d), l=(c-tr*w/2-n*d, n, -tr, d))
    for k in sides: o, t, nn, l = E[k]; M.box(o*[1, 0, 1]+t*l/2-nn*.09+Y*(y+h/2), [t, Y, nn], (l/2, h/2, .09), col, lay, 1.9, faces='zZ', E=.4); M.box(o*[1, 0, 1]+t*l/2-nn*.09+Y*(y+h+.025), [t, Y, nn], (l/2+.03, .03, .13), trim, 'plain', faces='xXYzZ', E=1)
def deckstuff(r, c, tr, n, w, d, y):
    q = c-n*d/2+Y*(y+.02); k = r.random(); yaw = np.arctan2(n[0], n[2])
    if w > 3.8 and d > 2.7 and k < .35: inst('pergola', q, yaw, s=min(1., d/3.1))
    elif w > 3 and k < .6: inst('parasol', q-tr*.3, r.uniform(0, 6), fabj_(r)); inst('tableset', q-tr*.2, r.uniform(0, 6))
    elif w > 4.8 and k < .8: inst('laundryr', q, yaw)
    for _ in range(int(r.integers(1, 5))): a = r.choice([-1, 1]); inst('lemonpot' if r.random() < .3 else 'pot', c+tr*a*(w/2-.5)-n*r.uniform(.4, d-.3)+Y*(y+.02), r.uniform(0, 6), POT(), r.uniform(.7, 1.2))
    if r.random() < .4: inst(['bougb', 'capd', 'ivyd', 'bougd'][r.integers(4)], c+tr*r.uniform(-.35, .35)*w+Y*(y+.85), yaw, s=r.uniform(.45, .75))
fabj_ = lambda r: '#%02x%02x%02x' % tuple(int(v) for v in np.clip(hexc(FAB[r.integers(8)])*r.uniform(.75, 1.15)+r.normal(0, 14, 3), 0, 255))
def plan(r, li, l, F, tr, n, W, D, y0, fh):
    """decide before the walls are cut -> dict(skip=[(u0,u1,y0,y1)...], door=[(u, floor)], ...)"""
    pl = dict(skip=[], door=[], loggia=None, ann=None, stair=None)
    if l['fl'] >= 2 and W > 5.4 and r.random() < (.16 if not l.get('street') else .10) and not l.get('arcade'): pl['loggia'] = l['fl']-1
    if l.get('street'): return pl
    if r.random() < .58:
        for _ in range(6):
            wa, da = W*r.uniform(.42, .95), r.uniform(1.9, 3.7); uc = r.choice([-1, 1])*(W-wa)/2*r.uniform(.4, 1); c = F+tr*uc+n*da
            if freebox(c, n, wa, da-.1, li): q = c-n*da/2; pl['ann'] = dict(c=c, w=wa, d=da, u=uc+W/2, f=1 if l['fl'] >= 2 and r.random() < .75 else 0); break
    a = pl['ann']
    if a:
        top = y0+(fh if a['f'] else .0); pl['skip'].append((a['u']-a['w']/2-.2, a['u']+a['w']/2+.2, -1e3, top-.05)); book(a['c'], n, a['w'], a['d'])
        if a['f']: pl['door'].append((a['u'], 1))
    elif l['fl'] >= 2 and W > 6 and r.random() < .55:
        sg = r.choice([-1, 1]); ln = fh/.185*.27; L_ = min(ln+1.25, W-.2); c = F+n*1.12+tr*sg*(W/2-L_/2-.1)
        if ln+1.25 < W and freebox(c, n, L_, 1.05, li): pl['stair'] = dict(sg=sg, ln=ln); u1 = W/2+sg*(W/2-.1); ud = u1-sg*.62; pl['door'].append((ud, 1)); lo, hi = sorted((u1, u1-sg*(L_-1.1))); pl['skip'].append((lo-.1, hi+.1, -1e3, y0+fh-.05)); book(c, n, L_, 1.1); pl['u1'] = u1
    return pl
def emit(M, r, pl, li, l, F, tr, n, W, D, y0, fh, col, lay, trim, sh):
    a = pl['ann']
    if a:
        c, w, d = a['c'], a['w'], a['d']; top = y0+(fh if a['f'] else .0); q = [c-tr*w/2, c+tr*w/2, c-tr*w/2-n*d, c+tr*w/2-n*d]; gb = min(float(H(p[0], p[2])) for p in q)-.6; c2 = col*r.uniform(.90, 1.05)*np.array([1, r.uniform(.96, 1.02), r.uniform(.92, 1.04)]) if r.random() < .6 else hexc(WALLS[r.integers(len(WALLS))])*r.uniform(.9, 1.0); c2 = np.clip(c2, 0, 255); lay2 = 'rubble' if r.random() < .16 else lay; gy = max(float(H(*(c+n*.3)[[0, 2]])), gb)
        for k, (o, t, nn, ww) in enumerate(((c-tr*w/2, tr, n, w), (c+tr*w/2, -n, tr, d), (c-tr*w/2-n*d, n, -tr, d))):
            wa = Wall(M, o, t, nn, ww, gb, top, c2 if lay2 != 'rubble' else hexc('#ffffff'), lay2, gb+.5, trim); yw = wa.yaw()
            if k == 0 and top-gy > 2.5:
                m = max(1, int(ww/2.6)); st = r.random()
                for i in range(m):
                    u = (i+.5)*ww/m; hh = top-gy
                    if st < .4 and wa.cut(u, gy+.05, min(1.9, ww/m-.7), min(hh-.4, 2.5), .5, True): M.quad(wa.pt(u-1., gy, -.49), t*2., Y*min(hh-.2, 2.6), ['#4a3a2c', '#5d6f62', '#2a2420', '#6a4630'][r.integers(4)], 'wood', E=0)
                    elif wa.cut(u, max(gy+.9, top-2.3), .96, 1.46): inst(['win', 'winc', 'wine', 'winh'][r.integers(4)], wa.pt(u, max(gy+.9, top-2.3)), yw, sh)
            elif k and top-gy > 2.4 and ww > 1.8 and r.random() < .5 and wa.cut(ww/2, top-1.7, .66, .8): inst('winS', wa.pt(ww/2, top-1.7), yw, sh)
            wa.emit(1.9)
        M.quad(c-tr*w/2+Y*(top+.015), tr*w, -n*d, ['#d59a78', '#d8cbb4', '#c98a6a', '#cfc4b0'][r.integers(4)], ['basolato', 'ashlar'][r.integers(2)], 2., E=1)
        if a['f'] and r.random() < .28: # a lean-to roof instead of a terrace
            P0, P1 = c-tr*(w/2+.2)+n*.3+Y*(top+.12), c+tr*(w/2+.2)+n*.3+Y*(top+.12); up = -n*(d+.25)+Y*.95; HS.rcol = roofcol(r); tiled(M, P0, P1, P1+up, P0+up); M.quad(P0-Y*.1, P1-P0, Y*.1, '#b07a58', 'plain'); pl['lean'] = 1
            for s in (-1, 1): e = c+tr*s*w/2; M.add([e+Y*top, e-n*d+Y*top, e-n*d+Y*(top+.95)], tr*s, [[0, 0], [d, 0], [d, .95]], c2, lay, [[0, 1, 2]] if s < 0 else [[0, 2, 1]], .5)
        else: parapet(M, c, tr, n, w, d-.02, top, c2, lay, trim, r); deckstuff(r, c, tr, n, w, d, top)
    s = pl['stair']
    if s:
        sg, ln = s['sg'], s['ln']; ns = int(round(fh/.185)); st = ln/ns; hs = fh/ns; e1 = F+tr*(pl['u1']-W/2); wd = 1.08; pt = lambda u, y, o: e1-tr*sg*u+n*o+Y*(y-0) # u from the landing end down
        q = [pt(u, 0, o) for u in (0, ln/2, ln+1.2) for o in (0, wd)]; gb = min(float(H(p[0], p[2])) for p in q)-.5; f = lambda M, a, b, c_, d_, cc, la, nn: M.add([a, b, c_, d_], nn, np.array([[(p-F)@tr, p[1]] if abs(nn@n) > .5 else [(p-F)@n, (p-F)@tr] for p in (a, b, c_, d_)]), cc, la, [[0, 1, 2], [0, 2, 3]], .3)
        f(M, pt(0, y0+fh, 0), pt(1.2, y0+fh, 0), pt(1.2, y0+fh, wd), pt(0, y0+fh, wd), '#d8cbb4', 'ashlar', Y)
        for i in range(ns): u = 1.2+i*st; y = y0+fh-(i+1)*hs; f(M, pt(u, y, 0), pt(u+st, y, 0), pt(u+st, y, wd), pt(u, y, wd), '#d8cbb4', 'ashlar', Y); f(M, pt(u, y, 0), pt(u, y+hs, 0), pt(u, y+hs, wd), pt(u, y, wd), '#c9bda6', 'ashlar', -tr*sg)
        us = np.array([0, 1.2, 1.2+ln/2, 1.2+ln]); yt = np.array([y0+fh, y0+fh, y0+fh/2, y0])+.88; ol = np.stack([[pt(u, gb, wd+.1), pt(u, (gb+y)/2, wd+.1), pt(u, y, wd+.1)] for u, y in zip(us, yt)]); uv = np.stack([[(p-F)@tr, p[1]] for p in ol.reshape(-1, 3)]).reshape(4, 3, 2); M.grid(ol, uv, col, lay, N=n, E=.3); il = np.stack([[pt(u, y-.95, wd-.08), pt(u, y, wd-.08)] for u, y in zip(us, yt)]); M.grid(il, il[..., [0, 1]], col, lay, N=-n, E=.3); cp = np.stack([[pt(u, y+.02, wd-.11), pt(u, y+.02, wd+.13)] for u, y in zip(us, yt)]); M.grid(cp, cp[..., [0, 2]], trim, 'plain', N=Y); cs = cp[:, 1]; M.grid(np.stack([cs-Y*.06, cs], 1), np.zeros((4, 2, 2)), trim, 'plain', N=n)
        M.add([pt(0, gb, 0), pt(0, gb, wd+.1), pt(0, y0+fh+.88, wd+.1), pt(0, y0+fh+.88, 0)], tr*sg, [[0, 0], [1.1, 0], [1.1, 4], [0, 4]], col, lay, [[0, 1, 2], [0, 2, 3]], .3)
        for i in range(0, ns, 3): (inst('pot', pt(1.2+i*st+st/2, y0+fh-(i+1)*hs, wd-.32), r.uniform(0, 6), POT(), r.uniform(.6, .9)) if r.random() < .55 else 0)
def roofcol(r): return np.minimum(np.array([255, 255, 255.])*r.uniform(.72, 1.05)*np.array([1, r.uniform(.88, 1.02), r.uniform(.80, 1.02)]), 255)
def loggia(M, r, wa, t, nn, w, yf, h, col, lay, trim, sh, yaw):
    m = max(2, int(round(w/r.uniform(1.9, 2.7)))); bw = w/m-.42; dp = 1.7; ok = [wa.cut((q+.5)*w/m, yf+.92, bw, h-1.28, .32, True) for q in range(m)]
    if not any(ok): return False
    M.quad(wa.pt(.05, yf, -dp), t*(w-.1), Y*(h-.12), col*.96, 'stucco', 1.9); M.quad(wa.pt(.05, yf+h-.12, -dp), t*(w-.1), nn*(dp-.32), '#f4ead6', 'plain', 1.9, N=-Y); M.quad(wa.pt(.05, yf+.05, -.32), t*(w-.1), -nn*(dp-.32), '#d59a78', 'basolato', 1.9, N=Y); M.quad(wa.pt(.05, yf, -dp), nn*(dp-.32), Y*(h-.12), col*.95, 'stucco', 1.9); M.quad(wa.pt(w-.05, yf, -.32), -nn*(dp-.32), Y*(h-.12), col*.95, 'stucco', 1.9); M.quad(wa.pt(w-.05, yf, -.33), -t*(w-.1), Y*.92, col*.9, 'stucco', 1.9)
    for q in range(m): inst('fd' if r.random() < .5 else 'fdc', wa.pt((q+.5)*w/m, yf+.05, -dp+.2), yaw, sh) if r.random() < .7 else None; inst('flowers', wa.pt((q+.5)*w/m, yf+.95, -.1), yaw) if r.random() < .3 else None
    r.random() < .5 and inst('lantern', wa.pt(w/2, yf+h-.15, -1.), yaw); return True
def roofbits(M, r, kind, c, tr, n, W, D, y1, col, lay, trim, sh, wallcol):
    yaw = np.arctan2(n[0], n[2])
    if kind == 'flat' and W > 4.2:
        k = r.random(); q = c+tr*r.choice([-1, 1])*(W/2-1.4)-n*(D/2-1.35)
        if k < .42: # stair hut
            w, d, h = r.uniform(1.7, 2.3), r.uniform(1.6, 2.2), r.uniform(2.1, 2.5); M.box(q+Y*(y1+h/2), [tr, Y, n], (w/2, h/2, d/2), col, lay, 1.9, faces='xXzZ', E=.9); inst('door' if r.random() < .3 else 'winS', q+n*(d/2+.0)+Y*(y1+(.02 if r.random() < 0 else 1.1)), yaw, sh, .8) if r.random() < .6 else None
            if r.random() < .5: HS.rcol = roofcol(r); o = q+n*(d/2+.2)+Y*(y1+h); tiled(M, o-tr*(w/2+.2), o+tr*(w/2+.2), o+tr*(w/2+.2)-n*(d+.4)+Y*.55, o-tr*(w/2+.2)-n*(d+.4)+Y*.55)
            else: M.box(q+Y*(y1+h+.05), [tr, Y, n], (w/2+.1, .06, d/2+.1), trim, 'plain', E=1)
            r.random() < .5 and inst('tank', q+Y*(y1+h+.1), r.uniform(0, 6), ['#d8d2c4', '#8fa6b0', '#b8b09a', '#c9845a', '#6f8a80'][r.integers(5)], r.uniform(.7, 1.))
        elif k < .72: inst('tank', q+Y*(y1+.03), r.uniform(0, 6), ['#d8d2c4', '#8fa6b0', '#b8b09a', '#c9845a', '#6f8a80'][r.integers(5)], r.uniform(.8, 1.25))
        for _ in range(int(r.integers(0, 3))): x, z = r.choice([-1, 1])*(W/2-.5), r.uniform(-.4, .3)*D; h = r.uniform(1.3, 2.4); g = c+tr*x+n*z; M.box(g+Y*(y1+h/2), [tr, Y, n], (.25, h/2, .32), col*.97, lay, faces='xXzZ', E=1); inst('chimtop' if r.random() < .5 else 'chimpot', g+Y*(y1+h), yaw)
        r.random() < .4 and inst('antenna', c+tr*r.uniform(-.4, .4)*W-n*D*.4+Y*(y1+.8), r.uniform(0, 6))
    return
def dormer(M, r, c, u, v, a, b, y1, pitch, col, lay, trim, sh):
    """a gabled dormer on the slope looking along v"""
    x = r.uniform(-.25, .25)*a; z = b/2*.52; w, h = 1.25, 1.35; yb = y1+(b/2+.38)*pitch-(z+.0)*pitch; o = c+u*x+v*(z+.05); base = yb-.15; ax = [u, Y, v] if np.cross(u, Y)@v > 0 else [-u, Y, v]
    M.box(o-v*.8+Y*(base+h/2), ax, (w/2, h/2, .8), col, lay, 2., faces='xXZ', E=1); inst('winS', o+Y*(base+.42), np.arctan2(v[0], v[2]), sh); HS.rcol = roofcol(r); t = ax[0]
    for s in (-1, 1): p0, p1 = o+t*s*(w/2+.18)+v*.2+Y*(base+h-.06), o+t*s*(w/2+.18)-v*1.7+Y*(base+h-.06); r0, r1 = o+v*.2+Y*(base+h+.42), o-v*1.7+Y*(base+h+.42); tiled(M, *((p0, p1, r1, r0) if s > 0 else (p1, p0, r0, r1)))
    M.add([o-t*w/2+Y*(base+h), o+t*w/2+Y*(base+h), o+Y*(base+h+.38)], v, [[0, 0], [w, 0], [w/2, .4]], col, lay, [[0, 1, 2]], 1)
def shed(M, r, c, tr, n, W, D, y1, pitch):
    HS.rcol = roofcol(r); ov = .35; h = (D+2*ov)*pitch; f = lambda x, z, y: c+tr*x+n*z+Y*y; tiled(M, f(-W/2-ov, D/2+ov, y1), f(W/2+ov, D/2+ov, y1), f(W/2+ov, -D/2-ov, y1+h), f(-W/2-ov, -D/2-ov, y1+h)); M.quad(f(-W/2-ov, D/2+ov, y1-.1), tr*(W+2*ov), Y*.1, '#b07a58', 'plain'); g = HS.gcol
    for s in (-1, 1): e = [f(s*W/2, D/2, y1-.03), f(s*W/2, -D/2, y1-.03), f(s*W/2, -D/2, y1+h-ov*pitch)]; M.add(e, tr*s, [[0, 0], [D, 0], [D, h]], g, 'stucco', [[0, 1, 2]] if s < 0 else [[0, 2, 1]], 1); q = [f(s*(W/2+ov), D/2+ov, y1), f(s*(W/2+ov), -D/2-ov, y1+h), f(s*(W/2+ov), -D/2-ov, y1+h-.1), f(s*(W/2+ov), D/2+ov, y1-.1)]; M.add(q, tr*s, np.zeros((4, 2)), '#b07a58', 'plain', [[0, 1, 2], [0, 2, 3]])
    M.quad(f(W/2, -D/2, y1-.03), -tr*W, Y*(h-ov*pitch), g, 'stucco', 2.2, E=1, N=-n); return y1+h
def arches(M, lots):
    """buttresses and little bridges across the lanes, house to house"""
    r = np.random.default_rng(606); cnt = 0; rc = [LT.rect(l) for l in lots]; cen = np.array([q.mean(0) for q in rc]); done = set()
    for i, l in enumerate(lots):
        if l['kind'] != 'house' or l.get('street') or l.get('zone') not in (0, 1, 2) or 'y1' not in l: continue
        n = np.array([np.cos(l['a']), 0, np.sin(l['a'])]); tr = np.array([n[2], 0, -n[0]]); F = np.array([l['x'], 0, l['z']])
        for sg in (-1, 1):
            z = -l['d']*r.uniform(.2, .8); p0 = F+n*z+tr*sg*l['w']/2; hit = None
            for g in np.arange(.5, 4.4, .15):
                q = (p0+tr*sg*g)[[0, 2]]
                for j in np.flatnonzero(np.abs(cen-q).max(1) < 9):
                    if j != i and lots[j]['kind'] == 'house' and 'y1' in lots[j] and poly_sd(rc[j], q[0], q[1]) > .05: hit = (g, j); break
                if hit: break
            if not hit or hit[0] < .8 or (hit[1], i) in done: continue
            g, j = hit; done.add((i, j)); gy = float(H(*(p0+tr*sg*g/2)[[0, 2]])); m = lots[j]; y = max(gy+2.5, l['y']+1.9)+r.uniform(0, .5); ht = min(l['y1'], m['y1'])
            if ht < y+.9 or r.random() < .25 or drive_sd(*(p0+tr*sg*g/2)[[0, 2]].reshape(2, 1))[0] > -2: continue
            room_ = r.random() < .3 and ht > y+2.9 and g > 1.4; dp = r.uniform(1.6, 3.) if room_ else r.uniform(.35, .7); up = 2.7 if room_ else .45; T_ = tr*sg; a = np.linspace(0, 1, 9); so = np.stack([p0-T_*.15+T_*(g+.3)*u+Y*(y-(g/2)*(1-np.sqrt(np.clip(1-(2*u-1)**2, 0, 1)))*.8) for u in a]); tp = so*[1, 0, 1]+Y*(y+up); col = np.array(l['col']) if r.random() < .5 else np.array(m['col'])
            for s in (-1, 1): G = np.stack([so, tp], 1)+n*s*dp/2; M.grid(G, np.stack([np.stack([a*g, so[:, 1]], 1), np.stack([a*g, tp[:, 1]], 1)], 1), col, 'stucco', N=n*s, E=.6)
            G = np.stack([so-n*dp/2, so+n*dp/2], 1); M.grid(G, np.stack([np.stack([a*g, 0*a], 1), np.stack([a*g, 0*a+dp], 1)], 1), col, 'stucco', N=-Y, E=.6); G = np.stack([tp-n*dp/2, tp+n*dp/2], 1); M.grid(G, np.stack([np.stack([a*g, 0*a], 1), np.stack([a*g, 0*a+dp], 1)], 1), '#c98a6a', 'basolato', N=Y, E=1)
            if room_: inst('winT' if g < 2 else 'win', p0+T_*g/2+Y*(y+.8)+n*(dp/2-.0+.23), np.arctan2(n[0], n[2]), SHUT[r.integers(len(SHUT))], .8); HS.rcol = roofcol(r); c = p0+T_*g/2; tiled(M, *[c+t_*sg*tr*0+tr*x*(g/2+.1)+n*w_*(dp/2+.25)+Y*(y+up+h_) for x, w_, h_, t_ in ((-1, 1, 0, 0), (1, 1, 0, 0), (1, -1, .5, 0), (-1, -1, .5, 0))])
            cnt += 1
    print('arches', cnt)
