"""A person's body from MakeHuman morph targets, in metres, Z up, facing -Y, posed relaxed (arms down) which is also the bind pose of everything they wear."""
import numpy as np
D = None
def load(p):
    global D; z = np.load(p); D = {k: z[k] for k in z.files}; D['tn'] = {str(n): i for i, n in enumerate(D['tn'])}; D['bones'] = [str(b) for b in D['bones']]; D['jn'] = {str(b): i for i, b in enumerate(D['jnames'])}; D['gn'] = [str(g) for g in D['gnames']]; return D
PAR = [-1, 0, 1, 2, 3, 4, 3, 6, 7, 8, 9, 3, 11, 12, 13, 14, 0, 16, 17, 18, 0, 20, 21, 22]
def target(v, n, k):
    if abs(k) < 1e-4: return
    i = D['tn'].get(n)
    if i is None: raise KeyError(n)
    a, b = D['to'][i], D['to'][i+1]; v[D['ti'][a:b]] += D['td'][a:b]*k
def pair(v, n, k, lo='decr', hi='incr'):
    """k -1..1 between two opposite targets; n may contain {} for l/r"""
    for s in ('l', 'r') if '{}' in n else ('',): target(v, n.format(s)+'-'+(hi if k > 0 else lo), abs(k))
def rot(axis, a):
    x, y, z = np.asarray(axis, float)/np.linalg.norm(axis); c, s = np.cos(a), np.sin(a); C = 1-c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])
def between(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); c = np.cross(a, b); s = np.linalg.norm(c)
    return np.eye(3) if s < 1e-7 else rot(c, np.arctan2(s, a@b))
def hands(v, J, jn, k):
    """from the splayed modelling pose to a hand at rest: fingers together and curling more towards the little finger"""
    FJ = v[D['fjv']].mean(1); d2 = np.pi/180
    for s, S in enumerate('LR'):
        o = s*20; w = J[jn['hand'+S]]; b = FJ[o:o+20:4]; u = b[2]-w; u = u/np.linalg.norm(u); n = np.cross(b[1]-b[4], u); n /= np.linalg.norm(n); n = n if n[2] > 0 else -n; pa = -n; c = np.cross(u, pa); FW = D['fw'][:, s*15:s*15+15]; nv = v.copy(); acc = np.zeros(len(v)); new = np.zeros_like(v); tip = None
        for f in range(5):
            jj = FJ[o+f*4:o+f*4+4].copy(); R = np.eye(3); t = np.zeros(3); fd = jj[3]-jj[0]; fd /= np.linalg.norm(fd); flat = fd-n*(fd@n); flat /= np.linalg.norm(flat)
            if f: a = between(flat, u*1.0+(flat-u*(flat@u))*.22); cur = [(10, 24, 12), (15, 30, 16), (20, 35, 20), (24, 40, 22)][f-1]; ax = c
            else: a = between(fd, fd*.8+u*.55+pa*.16); cur = (0, 14, 18); ax = np.cross(fd, u*.8+pa*.6); ax /= np.linalg.norm(ax)
            for i in range(3):
                q = rot(ax, cur[i]*d2*k); Rn = (q@a if i == 0 else R@q); piv = jj[i]; base = R@piv+t if i else piv; R, t = Rn, base-Rn@piv; g = FW[:, f*3+i]; new += g[:, None]*(v@R.T+t); acc += g
            if f == 2: tip = R@jj[3]+t; J[jn['fingtip'+S]] = tip
        v += new-acc[:, None]*v
class Body:
    """p: sex 0 f..1 m, age 0 young(25)..1 old(90), race {african, asian, caucasian}, muscle/weight/height/prop -1..1, face {name: k}, extra {target: k}"""
    def __init__(s, p):
        v = D['v'].astype(float).copy(); sex, age = p.get('sex', 1), p.get('age', .1)
        def tri(k, lo, mid, hi): return {lo: max(0, -k), mid: 1-abs(k), hi: max(0, k)}
        G = {'female': 1-sex, 'male': sex}; A = {'young': 1-age, 'old': age}; M = tri(p.get('muscle', 0), 'minmuscle', 'averagemuscle', 'maxmuscle'); W = tri(p.get('weight', 0), 'minweight', 'averageweight', 'maxweight')
        for g, a in G.items():
            for y, b in A.items():
                for r, c in p['race'].items(): target(v, f'macrodetails/{r}-{g}-{y}', a*b*c)
                for m, d in M.items():
                    for w, e in W.items():
                        k = a*b*d*e; target(v, f'macrodetails/universal-{g}-{y}-{m}-{w}', k)
                        h = p.get('height', 0); target(v, f'macrodetails/height/{g}-{y}-{m}-{w}-{"max" if h > 0 else "min"}height', k*abs(h))
                        q = p.get('prop', .4); target(v, f'macrodetails/proportions/{g}-{y}-{m}-{w}-{"ideal" if q > 0 else "uncommon"}proportions', k*abs(q))
        for n, k in p.get('face', {}).items(): (pair(v, n, k) if not isinstance(k, tuple) else pair(v, n, k[0], k[1], k[2]))
        for n, k in p.get('extra', {}).items(): target(v, n, k)
        v *= .1; v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); J = v[D['jv']].mean(1); s.W = D['w'].astype(float)
        # ---- relax: arms hang, elbows and fingers a little bent, feet under the hips
        if 'fw' in D: hands(v, J, D['jn'], p.get('grip', 1.))
        jn = D['jn']; B = D['bones']; R = [np.eye(3) for _ in B]; dirs = {}
        for S, sg in (('L', 1), ('R', -1)):
            o = p.get('abduct', 15)*np.pi/180; dirs['upper'+S] = ('fore'+S, np.array([sg*np.sin(o), .06, -np.cos(o)])); dirs['fore'+S] = ('hand'+S, np.array([sg*.10, -.24, -1.])); dirs['hand'+S] = ('fing'+S, np.array([sg*.02, -.30, -1.])); dirs['thigh'+S] = ('shin'+S, np.array([sg*.035, .0, -1.])); dirs['shin'+S] = ('foot'+S, np.array([sg*.012, .035, -1.]))
        T = [np.zeros(3) for _ in B]; P = J[:len(B)].copy()
        for i, b in enumerate(B):
            q = PAR[i]; P[i] = J[i] if q < 0 else P[q]+R[q]@(J[i]-J[q])
            if b in dirs: c = jn[dirs[b][0]]; R[i] = between(J[c]-J[i], dirs[b][1])
            elif b[:-1] == 'foot': sg = 1 if b[-1] == 'L' else -1; c = jn['toe'+b[-1]]; d = J[c]-J[i]; a = np.arctan2(d[0], -d[1]); R[i] = rot([0, 0, 1], sg*.10-a)
            elif b[:-1] == 'toe': R[i] = R[q]
            elif b[:-1] == 'fing': # curl about the knuckle line
                sg = 1 if b[-1] == 'L' else -1; ax = R[q]@np.cross(J[i]-J[q], J[jn['fingtip'+b[-1]]]-J[q]); R[i] = R[q]
            else: R[i] = R[q] if q >= 0 else np.eye(3)
            T[i] = P[i]-R[i]@J[i]
            if b[:-1] == 'hand': # turn the palm to the thigh
                sg = 1 if b[-1] == 'L' else -1; ax = dirs[b][1]; R[i] = rot(ax, sg*p.get('palm', -.35))@R[i]; T[i] = P[i]-R[i]@J[i]
        Rm, Tm = np.array(R), np.array(T); s.v = np.einsum('vb,bij,vj->vi', s.W, Rm, v)+s.W@Tm; s.J = {n: (Rm[min(i, len(B)-1)]@J[i]+Tm[min(i, len(B)-1)] if i < len(B) else None) for n, i in jn.items()}
        for n, b in (('headtop', 'head'), ('fingtipL', 'fingL'), ('fingtipR', 'fingR'), ('toetipL', 'toeL'), ('toetipR', 'toeR')): i = B.index(b); s.J[n] = Rm[i]@J[jn[n]]+Tm[i]
        body = D['f'][D['g'] == D['gn'].index('body')]; z = s.v[np.unique(body), 2].min(); s.v[:, 2] -= z
        for n in s.J: s.J[n] = s.J[n]-np.array([0, 0, z])
        s.height = s.v[np.unique(body), 2].max(); s.p = p
    def faces(s, g): m = D['g'] == D['gn'].index(g); return D['f'][m], D['ft'][m]
