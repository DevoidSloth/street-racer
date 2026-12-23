"""Clothes: shells cut from the wearer's own body, tailored, then draped with Blender's cloth solver so every fold is a real one."""
import bpy, numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from tri import Mesh, grid, merge, sstep
import body as B_
TAU = np.pi*2
BONES = B_.D['bones'] if B_.D else None
SK = 24 # skirt bones: 12 = 6 round x 2 down, start index 24
def seg(p, a, b): d = b-a; return np.clip(((p-a)@d)/(d@d), -.5, 1.5)
class Wearer:
    def __init__(s, body):
        s.b = body; J = body.J; f, _ = body.faces('body'); t = np.concatenate([f[:, :3], f[:, [0, 2, 3]]]); s.full = Mesh(body.v, t, {'w': body.W}); s.full.compact(); m = s.full; bn = B_.D['bones']; W = m.at['w']; ix = lambda *n: [bn.index(k) for k in n]
        arm = np.zeros(len(m.v)); leg = np.zeros(len(m.v)); s.side = np.sign(m.v[:, 0])
        for S in 'LR':
            aw = W[:, ix('upper'+S, 'fore'+S, 'hand'+S, 'fing'+S)].sum(1); u = seg(m.v, J['upper'+S], J['fore'+S]); l = seg(m.v, J['fore'+S], J['hand'+S]); h = W[:, ix('hand'+S, 'fing'+S)].sum(1); up = W[:, ix('upper'+S)[0]]; t = np.where(l > .0, 1+l, np.minimum(u, 1.)); arm = np.where(aw > .35, np.maximum(t, .02), arm); arm = np.where((aw > .35) & (h > .6), np.maximum(arm, 2.02), arm)
            u = seg(m.v, J['thigh'+S], J['shin'+S]); l = seg(m.v, J['shin'+S], J['foot'+S]); lw = W[:, ix('thigh'+S, 'shin'+S, 'foot'+S, 'toe'+S)].sum(1); t = np.where(l > 0, 1+l, np.minimum(u, 1)); leg = np.where(lw > .3, t, leg); leg = np.where(W[:, ix('foot'+S, 'toe'+S)].sum(1) > .7, 2.1, leg)
        m.at['arm'] = arm; m.at['leg'] = leg; m.at['aw'] = W[:, [i for i, b in enumerate(bn) if b[:-1] in ('upper', 'fore', 'hand', 'fing')]].sum(1); m.at['hw'] = W[:, bn.index('head')]
        s.J = J; s.crotch = m.v[(np.abs(m.v[:, 0]) < .012) & (m.v[:, 2] < J['pelvis'][2]) & (m.v[:, 2] > J['shinL'][2]), 2].min(); s.waist = J['spine1'][2]*.35+J['spine2'][2]*.65; s.hip = J['thighL'][2]
        bod = m.copy(); bod.keep(~(bod.at['arm'][bod.f] > 2.0).any(1)); s.collide = [bod]; T = m.v[m.at['aw'] < .3]; s.torso = T; s.zs = np.arange(0, s.b.height, .02); s.tab = s.radial(T)
    def radial(s, T, n=48):
        """convex outline of torso + legs for each height: R[z, angle]; angle 0 = front (-Y), + towards the wearer's left"""
        th = np.linspace(0, TAU, n, endpoint=False); dirs = np.stack([np.sin(th), -np.cos(th)], 1); out = np.zeros((len(s.zs), n))
        for i, z in enumerate(s.zs):
            q = T[np.abs(T[:, 2]-z) < .022, :2]
            if len(q) < 3: out[i] = out[i-1] if i else 0; continue
            h = (q@dirs.T).max(0); c = np.stack([np.min([h[k]/max(1e-3, np.cos(th[k]-th[j])) for k in range(n) if np.cos(th[k]-th[j]) > .25]) for j in range(n)]); out[i] = c
        return out
    def R(s, z, a, tab=None):
        t = s.tab if tab is None else tab; n = t.shape[1]; i = np.clip(np.asarray(z)/.02, 0, len(t)-1.001); k = (np.asarray(a) % TAU)/TAU*n; i0 = i.astype(int); k0 = k.astype(int) % n; u, v = i-i0, k-np.floor(k); k1 = (k0+1) % n; return (t[i0, k0]*(1-v)+t[i0, k1]*v)*(1-u)+(t[i0+1, k0]*(1-v)+t[i0+1, k1]*v)*u
    # ---- patterns
    def top(s, sleeve=1.9, hem=None, off=.012, neck=.0, vneck=None, boxy=.4, sleeve_r=0., sub=1, neckw=1., drop=0.):
        """shirt, knit, jacket ... sleeve: 0 none, 1 elbow, 2 wrist; hem: height; neck: how far the neckline sits below the neck; vneck: depth"""
        m = s.full.copy(); J = s.J; hem = s.crotch+.03 if hem is None else hem; hc = max(hem, s.crotch+.095); n0 = J['neck']+np.array([0, .0, .012-neck])
        m.clip(np.where(m.at['aw'] > .35, -1., np.where(m.at['hw'] > .5, 1., (m.v-n0)@np.array([0, .50, .866])/neckw)))
        if sleeve > .05: m.clip(np.where(m.at['aw'] > .35, m.at['arm']-sleeve, -1.))
        else:
            for S, g in (('L', 1), ('R', -1)): c = J['upper'+S]; d = np.array([g*1., 0, .22]); m.clip(np.maximum((m.v-c)@d/np.linalg.norm(d)+.012-drop, np.where((m.v[:, 2] < c[2]-.13) & (m.at['aw'] > .35), .01, -1.)))
        m0 = m
        for k in range(8): # one single edge round the hips, not two round the legs
            m = m0.copy(); m.clip(np.where(m.at['aw'] > .3, -1., hc-m.v[:, 2])); m.largest(); low = [l for l in m.loops() if m.v[l, 2].max() < s.waist-.01 and np.median(m.at['aw'][l]) < .3]
            if len(low) == 1 and abs(m.v[low[0], 0].mean()) < .03 and np.ptp(m.v[low[0], 0]) > .2: break
            hc += .012
        m.sub(sub); m.smooth(2, .5)
        m.at['off'] = np.full(len(m.v), off); s.shape(m, off, boxy, sleeve_r)
        if vneck: m.clip(s.vee(m, vneck))
        m.largest(); s.trim(m)
        # cloth spans the hollow between the hips instead of following it
        an = np.arctan2(m.v[:, 0], -m.v[:, 1]); r = np.hypot(m.v[:, 0], m.v[:, 1]); k = sstep(hc+.13, hc+.04, m.v[:, 2])*(m.at['aw'] < .1)*(np.abs(m.v[:, 0]) < .16); q = np.maximum(s.R(m.v[:, 2], an)+off-r, 0)*k; m.v[:, 0] += np.sin(an)*q; m.v[:, 1] -= np.cos(an)*q; m.smooth(3, .5, mask=k)
        if hem < hc-.02: s.lengthen(m, hem, hc)
        return m
    def vee(s, m, depth, w=.075, back=.0): z0 = s.J['neck'][2]-.0; z = m.v[:, 2]-(z0-depth); half = np.clip(z/depth, 0, 1.4)**.85*w; return np.where((m.v[:, 1] < s.J['neck'][1]+.01) & (m.at['aw'] < .3), half-np.abs(m.v[:, 0]), -1.)*np.where(z > 0, 1, 0)-1e-5
    def shape(s, m, off, boxy, sleeve_r):
        J = s.J; n = m.normals(); a = m.at['aw']; v0 = m.v.copy(); m.v = m.v+n*(off*(1-.15*a[:, None]))
        # torso: hang from chest and shoulder blades instead of following the waist
        env = s.tab.copy(); i1 = int((J['upperL'][2]-.05)/.02)
        for i in range(min(i1, len(env)-2), 0, -1): env[i] = np.maximum(env[i], env[i+1]*.997)
        ang = np.arctan2(m.v[:, 0], -m.v[:, 1]); r = np.hypot(m.v[:, 0], m.v[:, 1]); want = s.R(m.v[:, 2], ang, env)+off; k = (1-sstep(.15, .5, a))*sstep(J['upperL'][2]+.0, J['upperL'][2]-.12, m.v[:, 2])*boxy; q = np.maximum(want-r, 0)*k; m.v[:, 0] += np.sin(ang)*q; m.v[:, 1] -= np.cos(ang)*q
        if sleeve_r:
            for S, g in (('L', 1), ('R', -1)):
                for A, C, t0 in ((J['upper'+S], J['fore'+S], 0), (J['fore'+S], J['hand'+S], 1)):
                    M = (a > .4) & (np.sign(v0[:, 0]) == g) & (np.floor(np.clip(m.at['arm'], 0, 1.99)) == t0); d = (C-A)/np.linalg.norm(C-A); t = (m.v[M]-A)@d; ax = A+t[:, None]*d; rr = m.v[M]-ax; L = np.linalg.norm(rr, axis=1, keepdims=True); w = sstep(.25, .6, np.clip(m.at['arm'][M], 0, 3))[:, None]; m.v[M] = ax+rr/np.maximum(L, 1e-5)*(L+np.maximum(sleeve_r*(1 if np.isscalar(sleeve_r) else 1)-L, 0)*w)
        m.smooth(6, .5, mask=np.where(m.at['aw'] > .1, .6, 1.)); return m
    def lengthen(s, m, hem, hc, flare=.10, rows=None, off=.012, straight=.6):
        """grow the bottom edge downwards into a coat, dress or tunic"""
        L = min(m.loops(), key=lambda l: m.v[l, 2].mean()+(abs(m.v[l, 0].mean()) > .06)*9); rows = rows or max(3, int((hc-hem)/.022)); P = m.v[L]; ang = np.unwrap(np.arctan2(P[:, 0], -P[:, 1])); r = np.hypot(P[:, 0], P[:, 1]); env = s.tab.copy(); 
        zt = np.linspace(0, 1, rows+1)[1:]; new = []
        for t in zt: z = P[:, 2]*(1-t)+hem*t; rr = np.maximum(r+flare*(hc-hem)*t, s.R(np.full(len(L), hem*t+hc*(1-t)), ang)+off); new.append(np.stack([np.sin(ang)*rr, -np.cos(ang)*rr, z], 1))
        new = np.array(new); n0 = len(m.v); k = len(L); ids = np.concatenate([L[None], np.arange(rows*k).reshape(rows, k)+n0]); f = []
        for i in range(rows): a, b = ids[i], ids[i+1]; f += [np.stack([np.roll(a, -1), a, b], 1), np.stack([np.roll(a, -1), b, np.roll(b, -1)], 1)]
        m.f = np.concatenate([m.f, *f]); m.v = np.concatenate([m.v, new.reshape(-1, 3)])
        for q, A in m.at.items(): m.at[q] = np.concatenate([A, np.tile(A[L], (rows,)+(1,)*(A.ndim-1))])
        m.at['aw'][n0:] = 0; m.at['skirt'] = np.concatenate([np.zeros(n0), np.ones(rows*k)]); return m
    def legs(s, end=1.96, waist=None, off=.010, knee=0., hem=0., seat=0., sub=1, high=0.):
        """trousers or shorts. knee / hem: tube radius there"""
        m = s.full.copy(); J = s.J; waist = (s.waist-.02 if waist is None else waist)+high; m.clip(np.where(m.at['aw'] > .3, 1., m.v[:, 2]-waist)); m.clip(np.where(m.at['leg'] > 0, m.at['leg']-end, -1.)); m.largest(); m.sub(sub); m.smooth(2, .5); n = m.normals(); m.v += n*off
        for S, g in (('L', 1), ('R', -1)):
            K = J['shin'+S]; H = J['foot'+S]; T = J['thigh'+S]; M = np.sign(m.v[:, 0]) == g; z = m.v[M, 2]; ax = np.where((z > K[2])[:, None], K+(T-K)*((z-K[2])/(T[2]-K[2]))[:, None], H+(K-H)*((z-H[2])/(K[2]-H[2]))[:, None]); ax[:, 1] -= .012; rr = m.v[M]-ax; rr[:, 2] = 0; L = np.linalg.norm(rr, axis=1, keepdims=True); t = np.where(z > K[2], (T[2]-z)/(T[2]-K[2]), 1+(K[2]-z)/(K[2]-H[2])); top = s.crotch-.05; prof = np.interp(t, [.30, 1, 2], [knee*1.18, knee, hem]) if knee else 0*t; w = sstep(s.crotch+.0, s.crotch-.16, z); add = np.maximum(prof[:, None]-L, 0)*w[:, None] if knee else 0; m.v[M] += rr/np.maximum(L, 1e-4)*add
        m.smooth(8, .5); return m
    def tube(s, z1, z0, off=.01, flare=.25, n=112, rows=44, fold=.0, nf=9, tab=None, seed=0, weight_top='spine1'):
        """free-hanging skirt from height z1 down to z0. fold: extra cloth as waves"""
        th = np.linspace(0, TAU, n, endpoint=False); t = np.linspace(0, 1, rows)[:, None]; z = z1+(z0-z1)*t+0*th; r0 = s.R(np.full(n, z1), th)+off; hull = s.R(z, np.broadcast_to(th, z.shape))+off; hull = np.maximum.accumulate(hull, 0); rng = np.random.RandomState(seed); ph = np.interp(th, np.linspace(0, TAU, nf+1), np.concatenate([[0], np.cumsum(rng.uniform(.6, 1.4, nf))/1])) ; ph = ph/ph[-1]*TAU*nf if ph[-1] else ph
        ph = np.interp(th, np.linspace(0, TAU, nf+1), np.r_[0, np.cumsum((q := rng.uniform(.6, 1.4, nf)))/q.sum()])*TAU*nf; r = np.maximum(hull, r0+flare*(z1-z0)*t)+fold*np.sin(ph)*sstep(0, .5, t); P = np.stack([np.sin(th)*r, -np.cos(th)*r, z], 2); W = np.zeros((rows, n, 24)); W[..., B_.D['bones'].index('spine1')] = 1; m = grid(P, True, {'w': W, 'skirt': np.ones((rows, n)), 'aw': np.zeros((rows, n))}, flip=True); return m
    # ---- draping
    def drape(s, m, pin, frames=36, stiff=1., grow=.02, mass=.22, bend=.4, gap=.004, selfcol=False, long=0., air=1., seed=1, hold=None):
        """pin: 0..1 per vertex. Collides with everything already worn."""
        rng = np.random.RandomState(seed); from head import fbm; m.v = m.v+(np.stack([fbm(m.v*9, 2, seed*7+k) for k in range(3)], 1)-.5)*.012*(1-np.clip(pin, 0, 1))[:, None]; sc = bpy.context.scene; me = bpy.data.meshes.new('cloth'); me.from_pydata(m.v.tolist(), [], m.f.tolist()); o = bpy.data.objects.new('cloth', me); sc.collection.objects.link(o); g = o.vertex_groups.new(name='pin'); lv = np.round(np.clip(pin, 0, 1)*20).astype(int)
        for q in np.unique(lv):
            if q: g.add(np.where(lv == q)[0].tolist(), q/20, 'REPLACE')
        c = merge(s.collide); cm = bpy.data.meshes.new('col'); cm.from_pydata(c.v.tolist(), [], c.f.tolist()); co = bpy.data.objects.new('col', cm); sc.collection.objects.link(co); co.modifiers.new('c', 'COLLISION'); co.collision.thickness_outer = gap; co.collision.cloth_friction = 12; co.collision.damping = .5
        
        if long: # more cloth than leg or sleeve, so it stacks up in folds
            r = m.v.copy(); ar, lg, z = m.at['arm'], m.at['leg'], m.v[:, 2]; J = s.J
            for q in 'LR':
                g = 1 if q == 'L' else -1; M = (np.sign(m.v[:, 0]) == g) & (m.at['aw'] > .5); d = J['hand'+q]-J['upper'+q]; d /= np.linalg.norm(d); r[M] += d*np.maximum((m.v[M]-J['upper'+q])@d-.12, 0)[:, None]*long
            M = m.at['aw'] < .1; r[M, 2] -= np.maximum(s.crotch-.08-z[M], 0)*long*(lg[M] > .1); o.shape_key_add(name='b'); k = o.shape_key_add(name='rest'); k.data.foreach_set('co', r.astype('f4').ravel()); k.value = 0
        x = o.modifiers.new('cl', 'CLOTH'); S = x.settings;
        if long: S.rest_shape_key = o.data.shape_keys.key_blocks['rest']
        S.quality = 7; S.mass = mass; S.air_damping = air; S.tension_stiffness = S.compression_stiffness = 18*stiff; S.shear_stiffness = 6*stiff; S.bending_stiffness = bend; S.tension_damping = S.compression_damping = 8; S.bending_damping = .6; S.vertex_group_mass = 'pin'; S.pin_stiffness = 1; S.shrink_min = -grow; S.shrink_max = -grow; K = x.collision_settings; K.collision_quality = 3; K.distance_min = gap; K.use_self_collision = selfcol; K.self_distance_min = .003; x.point_cache.frame_start = 1; x.point_cache.frame_end = frames+1; sc.frame_start = 1; sc.frame_end = frames+1
        for f in range(1, frames+1): sc.frame_set(f)
        ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); q = ev.to_mesh(); v = np.empty(len(q.vertices)*3, 'f4'); q.vertices.foreach_get('co', v); ev.to_mesh_clear(); m.v = v.reshape(-1, 3).astype(float); sc.frame_set(1)
        for a, b in ((o, me), (co, cm)): bpy.data.objects.remove(a); bpy.data.meshes.remove(b)
        s.unpoke(m); return m
    def unpoke(s, m, gap=.0035):
        """cloth that ended up inside the body or an inner layer comes back out"""
        c = merge(s.collide); bv = BVHTree.FromPolygons(c.v.tolist(), c.f.tolist())
        for _ in range(3):
            q = [bv.find_nearest(Vector(p), .045) for p in m.v]; d = np.array([((p-np.array(a[0]))@np.array(a[1])) if a[0] is not None else 1. for p, a in zip(m.v, q)]); N = np.array([a[1] if a[0] is not None else (0, 0, 0) for a in q], float); push = np.where(d < gap, gap-d, 0)
            if not (push > 0).any(): break
            m.at['push'] = push; m.v = m.v+N*push[:, None]
        m.at.pop('push', None); return m
    def trim(s, m, it=8):
        """cut edges run smooth"""
        for L in m.loops():
            if len(L) < 8: continue
            for _ in range(it): P = m.v[L]; m.v[L] = P*.5+(np.roll(P, 1, 0)+np.roll(P, -1, 0))*.25
        return m
    def wear(s, m): s.collide.append(m.copy()); return m
    def bvh(s, ms=None): c = merge(ms or s.collide); return BVHTree.FromPolygons(c.v.tolist(), c.f.tolist()), c

    # ---- finishing
    def carry(s, m, src):
        """skin weights and marks from the nearest point of another mesh"""
        bv = BVHTree.FromPolygons(src.v.tolist(), src.f.tolist()); idx = np.array([bv.find_nearest(Vector(p))[2] for p in m.v]); T = src.f[idx]; d = np.linalg.norm(src.v[T]-m.v[:, None], axis=2); w = 1/(d+.002)**2; w /= w.sum(1, keepdims=True)
        for k, a in src.at.items():
            if k not in m.at: m.at[k] = (a[T]*w.reshape(w.shape+(1,)*(a.ndim-1))).sum(1)
        return m
    def neckloop(s, m, z=None): return min(m.loops(), key=lambda l: abs(np.linalg.norm(m.v[l].mean(0)-s.J['neck'])))
    def ring(s, m, n=72, L=None, smooth=5):
        """neckline (or any edge) as n even points starting at the front, going to the wearer's left"""
        L = s.neckloop(m) if L is None else L; P = m.v[L]; c = P.mean(0); a = np.arctan2(P[:, 0]-c[0], -(P[:, 1]-c[1])); i = np.argmin(np.abs(P[:, 0])+(P[:, 1] > c[1])*9); P = np.roll(P, -i, 0); P = P[::-1] if P[min(5, len(P)-1), 0] < P[0, 0] else P; Q = np.concatenate([P, P[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; t = np.linspace(0, d[-1], n, endpoint=False); R = np.stack([np.interp(t, d, Q[:, k]) for k in range(3)], 1)
        for _ in range(smooth): R[1:-1] = R[1:-1]*.5+(R[:-2]+R[2:])*.25
        return R
    def collar(s, m, prof, gap=.0, point=0., n=72, src=None):
        """prof: [(out, up), ...] swept round the neckline. gap: opening at the front in radians; point: collar tips longer by this much"""
        R = s.ring(m, n); c = s.J['neck']*.6+R.mean(0)*.4; d = R-c; a = np.arctan2(d[:, 0], -d[:, 1]); k = np.abs(np.angle(np.exp(1j*a))) >= gap; o = d.copy(); o[:, 2] = 0; o /= np.linalg.norm(o, axis=1, keepdims=True); up = np.array([0, -.10, 1.]); G = []
        idx = np.where(k)[0]; tip = np.exp(-((np.abs(a[idx])-gap)/.35)**2)
        for j, (x, y) in enumerate(prof): e = R[idx]+o[idx]*x+up*y; e[:, 2] -= tip*point*(j/(len(prof)-1))**2; e[:, 1] -= tip*point*.35*(j/(len(prof)-1))**2; G.append(e)
        G = np.array(G); L = np.linspace(0, 1, len(idx)); m2 = grid(G, gap == 0, {'bu': np.broadcast_to(L*.45, G.shape[:2]), 'bv': np.broadcast_to(np.linspace(0, .06*len(prof)/3, len(prof))[:, None], G.shape[:2])}); c2 = m2.v[m2.f].mean(1)-m2.v.mean(0); c2[:, 2] = 0; k2 = len(m2.f)//(len(prof)-1); m2.f = m2.f if (m2.fn()*c2)[-k2*2:].sum() > 0 else m2.f[:, ::-1]; return s.carry(m2, src or s.full)
    def flap(s, m, P, width, lift=.005, closed=False, side=None, k=4, src=None, thick=.004, over=()):
        """a facing, band or lapel laid on the garment along the edge polyline P. width: number or per-point array"""
        def sm(A):
            for _ in range(8): A[1:-1] = A[1:-1]*.5+(A[:-2]+A[2:])*.25
            return A/np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-9)
        n = len(P); w = np.broadcast_to(width, (n,)); bv = BVHTree.FromPolygons(m.v.tolist(), m.f.tolist()); T = np.roll(P, -1, 0)-np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); N = np.array([bv.find_nearest(Vector(p))[1] for p in P]); N = sm(N) if over else N; D = np.cross(N, T); D /= np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9); sg = np.zeros(n)
        for i in range(n): a, b = (bv.find_nearest(Vector(P[i]+D[i]*.02*q))[3] for q in (1, -1)); sg[i] = 1 if a < b else -1
        sg = np.sign(np.median(sg)+1e-9) if side is None else side; D = D*sg; D = sm(D) if over else D; own = bv; bv = BVHTree.FromPolygons(np.concatenate([q.v for q in (m, *over)]).tolist(), np.concatenate([q.f+o for q, o in zip((m, *over), np.cumsum([0, len(m.v)]+[len(q.v) for q in over[:-1]]))]).tolist()) if over else bv; G = [P-D*.002-N*.003, P-D*.003+N*(lift+thick)*.8]
        for j in range(1, k+1):
            q = P+D*(w*j/k)[:, None]; r = np.array([(lambda h: np.array(h[0])+np.array(h[1])*(lift+thick*np.sin(np.pi*min(1, .3+.6*j/k))))(bv.find_nearest(Vector(p))) for p in q]); G.append(r)
        q = P+D*(w*1.01)[:, None]; G.append(np.array([(lambda h: np.array(h[0])-np.array(h[1])*.001)(bv.find_nearest(Vector(p))) for p in q])); G = np.array(G); G[2:-1] = (G[2:-1]*2+np.roll(G[2:-1], 1, 1)+np.roll(G[2:-1], -1, 1))/4 if closed else G[2:-1]; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        o = grid(G, closed, {'bu': np.broadcast_to(L, G.shape[:2]), 'bv': np.linspace(0, 1, len(G))[:, None]*w[None]}, flip=sg > 0); fn = o.fn().mean(0); c = grid(G, closed); nn = c.fn()/2; 
        ok = np.einsum('ij,ij->i', o.fn(), np.array([bv.find_nearest(Vector(p))[1] for p in o.v[o.f].mean(1)])).sum(); o.f = o.f if ok > 0 else o.f[:, ::-1]; return s.carry(o, src or m)
    def belt(s, m, z, h=.035, out=.004, tilt=0., n=96, k=4, src=None):
        """band round the body at height z, resting on what is under it"""
        v = m.v[(m.at['aw'] < .35)] if 'aw' in m.at else m.v; tab = s.radial(v) ; th = np.linspace(0, TAU, n, endpoint=False); G = []
        for y, x in [(-h/2, -.002)]+[(-h/2+h*j/k, out) for j in range(k+1)]+[(h/2, -.002)]: zz = z+y+tilt*np.cos(th); r = np.maximum(s.R(zz, th, tab), s.R(np.full(n, z), th, tab)*.985)+x; G.append(np.stack([np.sin(th)*r, -np.cos(th)*r, zz], 1))
        G = np.array(G); o = grid(G, True, {'bu': np.broadcast_to(th/TAU*.9, G.shape[:2]), 'bv': np.broadcast_to(np.linspace(0, h, len(G))[:, None], G.shape[:2])}); from build import orient; return s.carry(orient(o), src or s.full)
    def shoes(s, kind='sneaker', sole=.024):
        out = []; J = s.J
        for S, g in (('L', 1), ('R', -1)):
            F = s.full.v[(s.full.at['leg'] > 2.05) & (np.sign(s.full.v[:, 0]) == g)]; d = J['toe'+S]-J['foot'+S]; d[2] = 0; d /= np.linalg.norm(d); sd = np.array([d[1], -d[0], 0])*-1; t = F@d; low = F[:, 2] < .05; t0, t1 = t[low].min()-.006, t.max()+.010; L = t1-t0; mid = (F[low]@sd); c0 = np.median(mid); hw = (np.percentile(mid, 99)-np.percentile(mid, 1))/2+.004
            U = np.array([0, .03, .10, .22, .36, .50, .64, .76, .86, .93, .975, 1.]); W = np.interp(U, [0, .03, .10, .25, .45, .66, .8, .9, .96, 1], [.10, .42, .62, .70, .74, 1.0, .98, .80, .52, .12])*hw; off = np.interp(U, [0, .3, .6, .8, 1], [0, 0, .04, .10, .16])*-g*hw*(-1); toe = {'dress': .036, 'boot': .050, 'sneaker': .046, 'flat': .032, 'hiker': .056}.get(kind, .045)
            H = np.interp(U, [0, .04, .12, .30, .45, .62, .8, .93, 1], [.045, .085, .100, .105, .088, .064, toe+.004, toe*.8, .012]); H = np.where(U < .5, H*(1.0 if kind != 'flat' else .62), H); A = np.linspace(0, np.pi, 15); base = J['foot'+S]*0+sd*c0; G = []
            for u, w, h, o in zip(U, W, H, off): G.append(base+d*(t0+u*L)+sd*(o+w*np.sign(np.cos(A))*np.abs(np.cos(A))**.72)[:, None]+np.array([0, 0, 1])*(h*np.sin(A)**.8)[:, None])
            G = np.array(G); up = grid(G); 
            if (up.fn()*np.array([0, 0, 1])).sum() < 0: up.f = up.f[:, ::-1]
            up.at['u'] = np.repeat(U, 15); up.at['sole'] = np.zeros(len(up.v)); up.sub(1); up.smooth(1)
            n = 40; th = np.linspace(0, 1, n); e = .004 if kind in ('dress', 'flat') else .008; W2 = np.interp(th, U, W)+e; O2 = np.interp(th, U, off); lft = base+d*(t0-e+th*(L+2*e))[:, None]+sd*(O2+W2)[:, None]; rgt = base+d*(t0-e+th*(L+2*e))[:, None]+sd*(O2-W2)[:, None]; ol = np.concatenate([lft, rgt[::-1]]); spring = np.r_[th, th[::-1]]; z0 = np.interp(spring, [0, .7, 1], [0, 0, .010]); hl = .012 if kind == 'dress' else 0; tk = sole+hl*(spring < .28); Z = np.array([0, 0, 1.]); R = [ol+Z*(.014 if kind != 'flat' else .006), ol+Z*0.004, ol*1.+Z*(z0-tk+.004)[:, None], (ol-ol.mean(0))*.97+ol.mean(0)+Z*(z0-tk)[:, None], ol.mean(0)+(ol-ol.mean(0))*.05+Z*(z0-tk)[:, None]]; so = grid(np.array(R), True); so.at['u'] = np.tile(spring, 5); so.at['sole'] = np.ones(len(so.v)); c = so.v.mean(0); 
            if ((so.v[so.f].mean(1)-c)*so.fn()).sum() < 0: so.f = so.f[:, ::-1]
            q = merge([up, so]); w = np.zeros((len(q.v), 24)); B = B_.D['bones']; k = sstep(.60, .78, q.at['u']); w[:, B.index('toe'+S)] = k; w[:, B.index('foot'+S)] = 1-k; q.at['w'] = w; q.at['bu'] = q.at['u']*.3; q.at['bv'] = (q.v-base)@sd+.06; q.at['g'] = np.full(len(q.v), g*1.); out.append(q)
        m = merge(out); m.sole = sole; return m
    def skin(s, keep):
        """visible bits of the wearer: keep(mesh) -> bool per vertex"""
        m = s.full.copy(); k = keep(m); m.keep(k[m.f].all(1)); return m
