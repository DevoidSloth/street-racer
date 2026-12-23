"""Heads: face mesh with painted skin, eyes, and hair grown as strand cards along a comb field. Every head of a sex ends in the same neck ring, so any head fits any outfit."""
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from tri import Mesh, grid, merge, sstep
import body as B_
TAU = np.pi*2
P_SKIN, P_HAIR, P_EYE = 0, 1, 8
def noise3(p, seed=0):
    """smooth value noise, 0..1"""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p-i; f = f*f*(3-2*f); r = 0
    for k in range(8):
        o = np.array([k & 1, k >> 1 & 1, k >> 2 & 1]); q = i+o; h = (q[..., 0]*73856093 ^ q[..., 1]*19349663 ^ q[..., 2]*83492791 ^ seed*2654435761) & 0xffffffff; h = (h ^ h >> 15)*2246822519 & 0xffffffff; h = (h ^ h >> 13)*3266489917 & 0xffffffff; h = (h ^ h >> 16)/4294967295.
        w = np.prod(np.where(o, f, 1-f), -1); r = r+h*w
    return r
def fbm(p, o=4, seed=0): return sum(noise3(np.asarray(p)*2.03**k, seed+k)*.5**k for k in range(o))/sum(.5**k for k in range(o))
def template():
    """landmarks on the unmorphed mesh, metres, Z up, relative to the eye line"""
    D = B_.D; v = D['v']*.1; v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).astype(float); g = lambda n: np.unique(D['f'][D['g'] == D['gn'].index(n)]); e = v[g('helper-l-eye')].mean(0); o = np.array([0, 0, e[2]]); return v-o, e-o
def ringline(T):
    """where head and outfit meet on the template: round the neck, never out on the shoulders"""
    return np.where(np.abs(T[:, 0]) > .105, 9., -.232+.6*np.clip(T[:, 1]+.02, -.1, .1))
class Head:
    def __init__(s, body, look, seed=0):
        D = B_.D; s.b = body; s.look = look; rng = s.rng = np.random.RandomState(seed); s.T, s.eye = template(); T = s.T; f, ft = body.faces('body'); hw = D['w'][:, D['bones'].index('head')]; nk = D['w'][:, D['bones'].index('neck')]
        s.ring = ringline(T) # neck ring height on the template, lower at the front
        ok = (T[f][:, :, 2] > s.ring[f]).all(1); q = f[ok]; t = np.concatenate([q[:, :3], q[:, [0, 2, 3]]]); s.vid = np.unique(t); m = Mesh(body.v, t, {'w': body.W, 't': T}); m.compact(); lb = m.comps(); u, c = np.unique(lb, return_counts=True); m.keep(lb[m.f[:, 0]] == u[c.argmax()]); s.m = m
        s.c = np.array([0, body.J['head'][1]-.004, body.v[np.unique(D['f'][D['g'] == D['gn'].index('helper-l-eye')]), 2].mean()+.012]); s.bv = BVHTree.FromPolygons(m.v.tolist(), m.f.tolist()); s.paintuv(); s.scalp()
    # ---- skin
    def paintuv(s):
        t = s.m.at['t']; a = np.arctan2(t[:, 0], -(t[:, 1]-.0)-0.0+.02); s.m.at['uv'] = s.uvof(t)
    @staticmethod
    def uvof(t): a = np.arctan2(t[:, 0], -(t[:, 1])+.005); return np.stack([.5+.5*np.sign(a)*(np.abs(a)/np.pi)**.78, np.clip((t[:, 2]+.275)/.45, 0.004, .996)], 1)
    def corners(s):
        q = s.m.at['uv'][s.m.f].copy(); w = np.ptp(q[..., 0], axis=1) > .5; q[..., 0] = np.where(w[:, None] & (q[..., 0] < .5), .998, q[..., 0]); return q
    def paint(s, N=512, lips=None):
        """albedo (sRGB 0..1) of the face tile. Works per texel on template positions."""
        from raster import raster
        L = s.look; rng = np.random.RandomState(L.get('seed', 1)); m = s.m; ff = m.f[np.ptp(m.at['uv'][m.f][:, :, 0], axis=1) < .5]; pos, cov = raster(m.at['uv'], ff, m.at['t'], N); X, Y, Z = pos[..., 0], pos[..., 1], pos[..., 2]; ax = np.abs(X); ex, ez = s.eye[0], 0.
        tone = np.array(L['tone'], float); age = L.get('age', .1); sex = L.get('sex', 1); n1 = fbm(pos*70, 4, 3); n2 = fbm(pos*260, 3, 5); n3 = fbm(pos*22, 3, 9)
        c = np.ones((N, N, 3))*tone; deep = tone.mean() < .42; red = np.array([1.05, .86, .84]) if not deep else np.array([1.10, .93, .90])
        g = lambda x, z, rx, rz: np.exp(-((ax-x)/rx)**2-((Z-z)/rz)**2)
        front = sstep(.02, -.05, Y); k = .55*g(.040, -.048, .022, .020)*front+.65*g(0, -.047, .016, .013)*front+.35*g(.075, -.02, .012, .03); c *= 1+(red-1)*np.clip(k*L.get('blush', 1), 0, 1.3)[..., None]
        c *= (1+(n3-.5)*.10+(n1-.5)*.10+(n2-.5)*.15)[..., None]; c *= 1-(sstep(.42, .66, n3)*.5)[..., None]*np.array([-.01, .035, .045]); fz = sstep(.022, .040, Z)*front; c *= 1-fz[..., None]*np.array([.0, .01, .06]); jz = sstep(-.062, -.085, Z)*front*sex; c *= 1-jz[..., None]*np.array([.075, .045, .02]); c *= 1-(sstep(.50, .62, n1)*.8)[..., None]*np.array([.02, .07, .09])*(.4+age)
        c *= 1-(g(ex, -.017, .017, .008)*front*(.10+.16*age))[..., None]*np.array([.7, 1, .95]) # under the eyes
        c *= 1-(g(ex, .013, .018, .007)*front*.10)[..., None]
        if age > .35: # folds and age spots
            w = sstep(.35, .9, age); nl = np.exp(-((ax-(.017+(-.045-Z)*.62))/.0022)**2)*sstep(-.088, -.075, Z)*sstep(-.036, -.045, Z)*front; fh = sum(np.exp(-((Z-.036-j*.012-.002*np.sin(X*70+j))/.0011)**2) for j in range(3))*sstep(.045, .02, ax)*front; cf = np.exp(-((ax-.050)/.008)**2)*np.exp(-(Z/.012)**2)*(.5+.5*np.sin(Z*1500))*front; c *= 1-np.clip(.24*nl+.16*fh+.18*cf, 0, .5)[..., None]*w; sp = sstep(.70, .80, noise3(pos*150, 31))*w*.14; c *= 1-sp[..., None]*np.array([.5, .9, 1])
        if L.get('freckles'): fr = sstep(.66, .80, noise3(pos*420, 11))*sstep(.0, .5, g(.0, -.030, .055, .022))*front*L['freckles']; c *= 1-fr[..., None]*np.array([.18, .32, .38])
        hc = np.array(L['hair'], float)
        # lips: from the CC0 mask, resampled onto our layout
        lm = np.clip(raster(m.at['uv'], ff, m.at['lip'][:, None], N)[0][..., 0], 0, 1) if 'lip' in m.at else 0*X; lip = np.array(L.get('lips', tone*np.array([.86, .60, .58]))); lm = sstep(.25, .8, lm); c = c*(1-lm[..., None]*.85)+lip*(1+(n2-.5)*.25)[..., None]*lm[..., None]*.85
        mz = s.mouthz; ml = np.exp(-((Z-mz-.0022*(ax/.024)**2)/.0013)**2)*sstep(.025, .013, ax)*front; c *= 1-.42*ml[..., None]
        # brows: strokes following an arch
        bw = L.get('brow', 1.); bx = (ax-ex)/.020; bz = .0195+L.get('browlift', 0)-.0034*(bx-.1)**2-.0010*bx; th = (.0036-.0009*(1-sex))*bw*np.clip(1.15-.45*np.maximum(bx, 0)-.1*np.abs(bx), .2, 1); st = noise3(np.stack([(ax*1.0+Z*.9)*1500, (Z-ax*.45)*300, np.sign(X)*7], -1), 7); br = sstep(1.15, .35, np.abs(Z-bz)/th+(.75-st)*.6)*sstep(-1.05, -.8, bx)*sstep(1.45, 1.05, bx)*front; bc = np.minimum(hc*.8, tone*.55)*(.7+.6*st)[..., None]; bc = bc*.72; c = c*(1-br[..., None]*.95)+bc*br[..., None]*.95
        # lash line round the lids
        ed = np.sqrt(((ax-ex)/.0165)**2+((Z-.0008)/np.where(Z > 0, .0062, .0052))**2); ll = np.exp(-((ed-1)/.16)**2)*front*np.where(Z > 0, 1., .55); c *= 1-ll[..., None]*np.array([.86, .90, .92]); lc = np.exp(-(((Z-.0105+.06*np.maximum(ax-ex, 0))/.0012)**2))*sstep(.021, .012, np.abs(ax-ex))*front; c *= 1-.34*lc[..., None]; c = np.where(((ed < .82) & (front > .5))[..., None], np.array([.42, .34, .31]), c)
        beard = L.get('beard', 0)
        if beard: jaw = sstep(-.040, -.056, Z+.25*np.maximum(ax-.035, 0))*sstep(-.122, -.092, Z)*sstep(.035, .0, Y-.0)+.9*np.exp(-((Z+.052)/.006)**2)*sstep(.034, .024, ax)*front; dots = .35+1.1*noise3(np.stack([X*900, Y*500, Z*260], -1), 21)*noise3(pos*700, 22)*1.6; jw = np.clip(jaw, 0, 1)*(1-lm)*beard*dots; c = c*(1-np.clip(jw, 0, .85)[..., None])+np.minimum(hc*.55, tone*.35)*np.clip(jw, 0, .85)[..., None]
        # hair shadow on the scalp
        if s.hairy: hm = raster(m.at['uv'], ff, s.sc[:, None], N)[0][..., 0]; hm = sstep(.0, .5, hm+(n2-.5)*.5)*s.capk; c = c*(1-hm[..., None])+hc*(.45+.4*n2)[..., None]*hm[..., None]
        c[~cov] = tone; return np.clip(c, 0, 1)
    # ---- hair
    def scalp(s):
        t = s.m.at['t']; L = s.look; rec = L.get('recede', 0); d = t-np.array([0, .012, .022]); a = np.abs(np.arctan2(d[:, 0], -d[:, 1])); front = .066+rec*.030; temple = .040+rec*.055; z = t[:, 2]; hl = np.interp(a, [0, .45, .85, 1.15, 1.42, 1.62, 1.85, 2.2, np.pi], [front, front-.003+rec*.012, temple, .012, -.010, .020, -.030, -.060, -.078]); s.sc = (z-hl)/.02; s.hairy = L.get('style', 'short') != 'bald'; s.capk = L.get('cap', .85)
        e = s.m.v[np.abs(t[:, 0]) > .065] if len(t) else t; s.mouthz = -.0665
    def near(s, p): q = s.bv.find_nearest(Vector(p)); return np.array(q[0]), np.array(q[1]), q[3]
    def grow(s, root, n, d0, L, comb, lift, seg, grav, curl=0, ph=0, tight=.6, rough=.0):
        rng = s.rng; p = root+n*.0015; d = d0; out = [p]; ns = [n]; st = L/seg; amp = curl
        for k in range(seg):
            t = (k+1)/seg; g = comb(p, t) if comb else d; d = d*(1-tight)+g*tight+np.array([0, 0, -1])*grav*t*(1+t)+rng.normal(0, rough, 3); d /= np.linalg.norm(d); p = p+d*st; q, nn, dist = s.near(p); o = p-q; sd = np.linalg.norm(o); inside = o@nn < 0; want = .002+lift*np.sin(min(1, t*1.35)*np.pi*.62)
            if inside or sd < want: p = q+nn*want; d = d-nn*min(0, d@nn); d /= max(np.linalg.norm(d), 1e-6)
            elif sd > want*1.8+.003 and p[2] > s.c[2]-.075: p = q+(o/sd)*(want*1.8+.003)
            w = np.array([0., 0, 0]); 
            if amp: sidev = np.cross(d, nn); w = (sidev*np.sin(ph+t*L*95)+nn*(.7+.7*np.cos(ph+t*L*95)))*amp*min(1, t*2)
            out.append(p+w); ns.append(((p-q)/max(sd, 1e-5) if not inside else nn)*.6+nn*.4)
        return np.array(out), np.array(ns)
    def hair(s, dens=1., wide=1.):
        """-> card mesh with uv (tile 0..1 across, 0 root .. 1 tip), n (shading normal)"""
        L = s.look; st = L.get('style', 'short'); rng = s.rng = np.random.RandomState(L.get('seed', 1)+5); m = s.m; c = s.c; tris = m.f[(s.sc[m.f] > -.02).all(1)]
        if st in ('bald', 'buzz') or not len(tris): return None
        a, b, d = m.v[tris].transpose(1, 0, 2); ar = np.linalg.norm(np.cross(b-a, d-a), axis=1); N = int(L.get('n', 330)*dens); pick = rng.choice(len(tris), N, p=ar/ar.sum()); u = rng.rand(N, 2); fl = u.sum(1) > 1; u[fl] = 1-u[fl]; R = a[pick]+u[:, :1]*(b[pick]-a[pick])+u[:, 1:]*(d[pick]-a[pick]); NN = m.normals(); wn = NN[tris[pick]].mean(1); wn /= np.linalg.norm(wn, axis=1, keepdims=True); tz = s.m.at['t'][tris[pick]].mean(1); sc = s.sc[tris[pick]].mean(1)
        crown = c+np.array([.012, .055, .105]); px = L.get('part', .03); lift = L.get('lift', .012); ln = L.get('len', .05); curl = L.get('curl', 0); wd = L.get('width', .012)*wide; cards = []
        tie = c+np.array(L.get('tie', [0, .115, .02]))
        def away(p): d = p-crown; d[2] -= .02; return d/np.linalg.norm(d)
        def side(p, t): d = np.array([np.sign(p[0]-px+rng.normal(0, .004))*(.9 if p[1] < .02+c[1] else .35), .35 if L.get('back') else -.10, -.10]); return d/np.linalg.norm(d)
        comb = {'side': side, 'back': lambda p, t: np.array([np.sign(p[0])*.12, 1., -.05-.3*(p[2] < c[2]+.05)]), 'fwd': lambda p, t: (lambda d: d/np.linalg.norm(d))(np.array([p[0]*4, -1. if p[1] < c[1]+.05 and p[2] > c[2]+.02 else .2, -.25-1.*(p[2] < c[2]+.04)])), 'fall': lambda p, t: away(p)*.75+np.array([0, 0, -.6]), 'part': lambda p, t: (lambda d: d/np.linalg.norm(d))(np.array([np.sign(p[0]-px)*(1. if p[2] > c[2]+.07 else .15), .30, -.35-.8*(p[2] < c[2]+.08)])), 'tie': lambda p, t: (lambda d: d/np.linalg.norm(d))(tie-p), 'coil': None}[L.get('comb', 'side')]
        for i in range(N):
            r, n, z = R[i], wn[i], tz[i]; low = z[2] < .035; l = ln*rng.uniform(.75, 1.15)
            if L.get('sides') is not None and low: l = L['sides']*rng.uniform(.7, 1.2)
            if L.get('bangs') and z[1] < -.055 and z[2] > .03 and abs(z[0]) < .05: l = L['bangs']*rng.uniform(.85, 1.1); cm = lambda p, t: np.array([p[0]*3+.12*np.sign(p[0]-px), -.35, -1.])/1.1
            else: cm = comb
            if L.get('comb') == 'tie': l = np.linalg.norm(tie-r)*1.12
            if L.get('comb') == 'coil': g = n+rng.normal(0, .55, 3); g /= np.linalg.norm(g); P, Q = s.grow(r, n, g, l, None, lift, 3, .0, curl, rng.rand()*6)
            else: d0 = cm(r, 0)*1.; d0 = d0+n*L.get('root', .5); d0 /= np.linalg.norm(d0); P, Q = s.grow(r, n, d0, l, cm, lift*(1.0 if not low else L.get('lowlift', .6))*rng.uniform(.55, 1.15), max(3, min(8, int(l/.022)+2)), L.get('grav', .5), curl, rng.rand()*6, L.get('tight', .5), L.get('rough', .02))
            if L.get('comb') == 'tie': P[-1] = tie+rng.normal(0, .006, 3)
            F = (np.abs(P[:, 0]) < .050) & (P[:, 1] < c[1]-.050) & (P[:, 2] < c[2]+.026) # hair stops short of the eyes
            if F.any() and not L.get('veil'):
                k = max(1.2, np.argmax(F)-.2); t = np.linspace(0, k, len(P)); P = np.stack([np.interp(t, np.arange(len(P)), P[:, a]) for a in range(3)], 1)
            cards.append((P, Q, wd*rng.uniform(.75, 1.3), rng.randint(4), rng.uniform(.72, 1.15)))
        if L.get('tail'): # pony tail or long bunch from the tie
            for i in range(int(46*dens)):
                o = rng.normal(0, .009, 3); P, Q = [tie+o*.5], []; d = np.array([o[0]*14, 1., .15+rng.normal(0, .2)]); d /= np.linalg.norm(d); K = 8; l = L['tail']*rng.uniform(.8, 1.1)/K
                for k in range(K): d = d+np.array([o[0]*3, -.02, -.62]); d /= np.linalg.norm(d); p = P[-1]+d*l+o*.25*np.sin(k*.5); q, nn, sd = s.near(p); P.append(p if (p-q)@nn > .012 or p[2] < s.m.v[:, 2].min() else q+nn*.014)
                P = np.array(P); ce = P.mean(0)*0; Q = np.stack([P[:, 0]-tie[0]+o[0]*8, np.full(len(P), .02), 0*P[:, 0]], 1); Q /= np.maximum(np.linalg.norm(Q, axis=1, keepdims=True), 1e-4); cards.append((P, Q, wd*1.1, rng.randint(4), rng.uniform(.75, 1.15)))
        if L.get('bun'): # wound knot
            R0 = L['bun']; bc = tie+np.array([0, R0*.6, R0*.35])
            for i in range(int(60*dens)):
                ph = rng.rand()*TAU; lat = rng.normal(0, .55); ax = np.array([np.cos(ph)*.35, 1., .55]); ax /= np.linalg.norm(ax); e1 = np.cross(ax, [0, 0, 1]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); th = np.linspace(0, 2.4, 7)+ph; rr = R0*rng.uniform(.86, 1.04); P = bc+rr*(np.cos(lat)*(np.cos(th)[:, None]*e1+np.sin(th)[:, None]*e2)+np.sin(lat)*ax*.8); Q = (P-bc)/rr; cards.append((P, Q, wd*1.25, rng.randint(4), rng.uniform(.72, 1.12)))
        out = []
        for P, Q, w, tile, sh in cards:
            Q = Q/np.maximum(np.linalg.norm(Q, axis=1, keepdims=True), 1e-6); n = len(P); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-6); W = np.cross(T, Q); W /= np.maximum(np.linalg.norm(W, axis=1, keepdims=True), 1e-6); v = np.linspace(0, 1, n); ww = (w*.5*(1-.45*v**2))[:, None]; G = np.stack([P-W*ww, P+Q*w*.10, P+W*ww], 1); uv = np.stack([np.stack([(tile+.03+0*v)/4, v], 1), np.stack([(tile+.5+0*v)/4, v], 1), np.stack([(tile+.97+0*v)/4, v], 1)], 1); nn = np.stack([Q-W*.45, Q, Q+W*.45], 1); out.append(grid(G, False, {'uv': uv, 'n': nn, 'sh': np.full((n, 3), sh)*np.stack([np.interp(v, [0, .25, 1], [.55, .95, 1.1])]*3, 1)}))
        h = merge(out); h.at['n'] /= np.maximum(np.linalg.norm(h.at['n'], axis=1, keepdims=True), 1e-6); s.cards = h; return h
    def cap(s, thick=.0035):
        """scalp shell under the cards"""
        if not s.hairy: return None
        m = s.m.copy(); m.at['n'] = m.normals(); m.clip(-(s.sc-.14*sstep(.0, -.04, m.at['t'][:, 1]))); m.v += m.at['n']*thick*sstep(0, .5, (m.at['t'][:, 2]-m.at['t'][:, 2].min())/.02)[:, None]; return m
    def hull(s, m, nu=22, nv=14):
        """one closed shape round all the hair, for distance"""
        P = m.v; d = P-s.c; r = np.linalg.norm(d, axis=1); th = np.linspace(0, TAU, nu, endpoint=False); ph = np.linspace(-1.15, np.pi/2, nv); G = np.zeros((nv, nu, 3)); Rr = np.zeros((nv, nu)); dn = d/r[:, None]
        for i, f in enumerate(ph):
            for j, t in enumerate(th): u = np.array([np.cos(f)*np.sin(t), -np.cos(f)*np.cos(t), np.sin(f)]); k = dn@u > .955; Rr[i, j] = np.percentile(r[k], 88) if k.sum() > 5 else .055; G[i, j] = u
        return grid(s.c+G*Rr[..., None], True, None)
