"""Leaf atlas v2 (CPU): sprays composed from scanned leaves (ambientCG LeafSet019/022/029, CC0) and drawn needles, open enough for sky to show.
4 x 4 cells of 1024 px -> work/leaf2_a.png (rgb + alpha), work/leaf2_n.png. Broom, bougainvillea, grass, geranium, palm and lavender come from foliage.py."""
import cv2, numpy as np, os
W = os.path.dirname(os.path.abspath(__file__))+'/'; S = W+'scans/'; r = np.random.default_rng(12); n = 1024
def sprites(name, thr=100, amin=1500):
    c = cv2.imread(S+f'{name}_1K-PNG_Color.png').astype('f4'); o = cv2.imread(S+f'{name}_1K-PNG_Opacity.png', 0); m = cv2.imread(S+f'{name}_1K-PNG_NormalGL.png').astype('f4'); k, lb, st, _ = cv2.connectedComponentsWithStats((o > thr).astype('u1')); out = []
    for i in range(1, k):
        x, y, w, h, a = st[i]
        if a > amin: x0, y0, x1, y1 = max(x-3, 0), max(y-3, 0), x+w+3, y+h+3; q = o[y0:y1, x0:x1]*(lb[y0:y1, x0:x1] == i); out.append((c[y0:y1, x0:x1], q.astype('f4')/255, m[y0:y1, x0:x1]))
    return out
def upright(sp, flip): # base at the bottom, tip up
    return [tuple(np.ascontiguousarray(np.rot90(a, flip)) for a in s) for s in sp] if flip else sp
class Cell:
    def __init__(s): s.c = np.zeros((n, n, 3), 'f4'); s.a = np.zeros((n, n), 'f4'); s.m = np.full((n, n, 3), (255, 128, 128), 'f4')
    def put(s, sp, p, ang, L, sq=1., gain=(1, 1, 1), sh=.38):
        """stamp with its base at p, pointing along ang (0 = up, clockwise), L px long; everything under it falls into shade"""
        c, a, m = sp; h, w = a.shape; k = L/h; ca, sa = np.cos(ang), np.sin(ang); f = 1 if r.random() < .5 else -1; A = np.array([[k*sq*ca*f, -k*sa], [k*sq*sa*f, k*ca]]); t = np.array(p)-A@np.array([w/2, h-2.]); M = np.c_[A, t].astype('f4'); al = cv2.warpAffine(a, M, (n, n), flags=cv2.INTER_AREA if k < .7 else cv2.INTER_LINEAR); ys, xs = np.nonzero(al > .01)
        if not len(ys): return
        d = 14; y0, y1, x0, x1 = max(ys.min()-d, 0), min(ys.max()+d, n), max(xs.min()-d, 0), min(xs.max()+d, n); R = np.s_[y0:y1, x0:x1]; al = al[R]; col = cv2.warpAffine(c, M, (n, n), flags=cv2.INTER_LINEAR)[R]*np.array(gain, 'f4'); nm = cv2.warpAffine(m, M, (n, n), flags=cv2.INTER_LINEAR)[R]-128; nx, ny = nm[..., 2]*f, nm[..., 1]; nr = np.stack([nm[..., 0], -(-ny*ca+nx*sa)*-1, nx*ca+ny*sa], -1)+128
        sd = cv2.GaussianBlur(al, (0, 0), 5)*sh; s.c[R] *= (1-sd)[..., None]; e = np.clip(al*1.5-.25, 0, 1)[..., None]; s.c[R] = s.c[R]*(1-e)+col*e; s.m[R] = s.m[R]*(1-e)+nr*e; s.a[R] = np.maximum(s.a[R], al)
    def line(s, p, q, w, col, w2=None):
        for i in range(4): t0, t1 = i/4, (i+1)/4; a = np.array(p)*(1-t0)+np.array(q)*t0; b = np.array(p)*(1-t1)+np.array(q)*t1; ww = max(1, int(round(w*(1-t0)+(w2 or w)*t0))); A = tuple(int(v*8) for v in a); B = tuple(int(v*8) for v in b); cv2.line(s.c, A, B, col, ww, cv2.LINE_AA, 3); cv2.line(s.a, A, B, 1., ww, cv2.LINE_AA, 3)
def tint(b): return tuple(b[::-1])  # given as rgb gains
cyp, lem, ivy = sprites('LeafSet019'), sprites('LeafSet022'), sprites('LeafSet029'); print(len(cyp), len(lem), len(ivy), [s[1].shape for s in cyp])
cyp = upright(cyp, 3)  # scans lie with the stem to the right
ivy = upright(ivy, 1); C = [Cell() for _ in range(16)]; U = lambda a: np.array([np.sin(a), -np.cos(a)])
if np.median([np.argmax(s[1].sum(1)) for s in cyp]) < 0: pass
for q in (0, 1): # umbrella pine: a forked twig, needles in open brushes at the ends
    c = C[q]; tips = []
    def twig(p, a, L, w, d):
        e = np.array(p)+U(a)*L; c.line(p, e, w, (52, 74, 98), w*.7); tips.append((e, a, d)); [tips.append((np.array(p)+U(a)*L*t, a, d)) for t in ((.55, .8) if d else ())]
        if d < 2: [twig(e if k else np.array(p)+U(a)*L*.6, a+s*r.uniform(.45, .8), L*r.uniform(.6, .8), w*.7, d+1) for k, s in enumerate((-1, 1, r.choice([-1, 1])*.3))]
    twig((512+r.uniform(-40, 40), 1000), r.uniform(-.15, .15), 300, 12, 0)
    for z in (0, 1):
        for e, a, d in tips:
            if d == 0: continue
            for _ in range(58): b = a+r.normal(0, .85); L = r.uniform(78, 132)*(1-.12*abs(b-a)); g = r.uniform(.6, 1.25)*(.62 if z == 0 else 1.); o = e+U(a)*r.uniform(-30, 14); f = o+U(b)*L; co = np.array([(58, 128, 98), (70, 146, 120), (48, 106, 78), (84, 160, 142)][r.integers(4)])*g; A = tuple(int(v*8) for v in o); B = tuple(int(v*8) for v in f); cv2.line(c.c, A, B, tuple(float(v) for v in co), 2, cv2.LINE_AA, 3); cv2.line(c.a, A, B, 1., 2, cv2.LINE_AA, 3)
for q in (2, 3): # cypress: scanned sprays climbing a thin shoot
    c = C[q]; x = 512; c.line((x, 1010), (x+r.uniform(-30, 30), 300), 9, (50, 66, 84), 3)
    for i in range(17): t = i/16; y = 990-t*690; sd = 1 if i % 2 else -1; g = r.uniform(.72, 1.12); c.put(cyp[r.integers(len(cyp))], (x+sd*6, y), sd*r.uniform(.25, .85)*(1.05-.7*t), r.uniform(300, 430)*(1.0-.25*t), r.uniform(.75, 1.), tint((1.02*g, .88*g, .72*g)), .30)
def spray(c, sp, L, sq, gains, nb, per, fruit=0, bark=(70, 92, 108), spread=1.):
    ends = []
    for b in range(nb):
        a = r.uniform(-1.25, 1.25)*spread; p = np.array([512+r.uniform(-30, 30), 960-r.uniform(0, 220)]); Lb = r.uniform(420, 780)*(1-.25*abs(a)); m = 7; P = [p]; aa = a*.4
        for i in range(m): aa += (a-aa)*.4+r.normal(0, .12); P.append(P[-1]+U(aa)*Lb/m); c.line(P[-2], P[-1], 7*(1-i/m)+2, bark)
        for i in range(1, m+1):
            for _ in range(per): g = r.uniform(.62, 1.15); gg = gains[r.integers(len(gains))]; ends.append((P[i]+r.normal(0, 8, 2), aa+r.choice([-1, 1])*r.uniform(.3, 1.5) if i < m else aa+r.normal(0, .7), r.uniform(*L), tint(tuple(v*g for v in gg))))
    r.shuffle(ends) if False else None; o = r.permutation(len(ends)); fr = set(r.choice(len(ends), fruit, False).tolist()) if fruit else set()
    for j, i in enumerate(o):
        p, a, l, g = ends[i]; w = sp[r.integers(len(sp))]; c.put(w, p, a, l, sq*r.uniform(.85, 1.1), g)
        if i in fr: lemon(c, p+[0, 22], r.uniform(30, 40))
def lemon(c, p, R):
    y, x = np.mgrid[0:n, 0:n].astype('f4'); dx, dy = (x-p[0])/R, (y-p[1])/(R*1.28); d2 = dx*dx+dy*dy; tip = np.exp(-((dx/.22)**2))*np.clip(1.16-np.abs(dy), 0, .3); e = np.clip((1-d2)*R*.5+(tip > .02)*0, 0, 1); z = np.sqrt(np.clip(1-d2, 0, 1)); sh = .55+.45*np.clip(.5*z-.45*dx-.55*dy+.25, 0, 1); col = np.array([38, 196, 244])*sh[..., None]*(1+.03*r.standard_normal((n, n, 1)).astype('f4')); sd = cv2.GaussianBlur(e, (0, 0), 6)*.35; c.c *= (1-sd)[..., None]; c.c[:] = c.c*(1-e[..., None])+col*e[..., None]; c.m[:] = c.m*(1-e[..., None])+np.stack([z*127+128, -dy*120+128, dx*120+128], -1)*e[..., None]; c.a[:] = np.maximum(c.a, e)
gl = lem[1:3]+lem[4:6]; spray(C[4], gl, (104, 160), .86, [(.80, .86, .62), (.95, .95, .6), (.62, .74, .5)], 6, 3, 8); spray(C[5], lem, (96, 150), .86, [(.85, .9, .62), (1.05, 1.0, .6), (.66, .78, .5)], 7, 3)
spray(C[8], gl, (44, 72), .95, [(.80, .72, .62), (.66, .62, .52), (1., .84, .6)], 11, 5, bark=(60, 78, 100)); spray(C[10], gl, (84, 128), .40, [(1.05, .82, 1.35), (1.35, .98, 1.6), (.8, .68, 1.05), (.95, .8, 1.0)], 8, 5, bark=(90, 104, 116))
c = C[11]
for i in range(9): # ivy: runners hanging down with overlapping leaves
    x = r.uniform(120, 900); P = np.array([x, 30.]); a = np.pi+r.normal(0, .2)
    for j in range(13): Q = P+U(a)*74; c.line(P, Q, 4, (48, 66, 86)); P = Q; a += r.normal(0, .22); [c.put(ivy[r.integers(len(ivy))], P, np.pi+r.normal(0, .9), r.uniform(84, 140), 1., tint(tuple(v*r.uniform(.6, 1.) for v in (.70, .72, .55)))) for _ in range(2)]
A = np.zeros((4*n, 4*n, 4), 'f4'); N = np.zeros((4*n, 4*n, 3), 'f4'); oa = cv2.imread(W+'work/leaf_a.png', -1).astype('f4'); on = cv2.imread(W+'work/leaf_n.png', -1).astype('f4'); oa /= 257 if oa.max() > 256 else 1; on /= 257 if on.max() > 256 else 1
for i in range(16):
    y, x = i//4, i % 4; R = np.s_[y*n:(y+1)*n, x*n:(x+1)*n]
    if i in (0, 1, 2, 3, 4, 5, 8, 10, 11): A[R] = np.dstack([C[i].c, C[i].a*255]); N[R] = C[i].m
    else: Q = np.s_[y*512:(y+1)*512, x*512:(x+1)*512]; A[R] = np.clip(cv2.resize(oa[Q], (n, n), interpolation=cv2.INTER_CUBIC), 0, 255); N[R] = cv2.resize(on[Q][..., :3], (n, n), interpolation=cv2.INTER_LINEAR)
print('cover', [round(float((A[i//4*n:(i//4+1)*n, i % 4*n:(i % 4+1)*n, 3] > 110).mean()), 2) for i in range(16)])
cv2.imwrite(W+'work/leaf2_a.png', np.clip(A, 0, 255).astype('u1')); cv2.imwrite(W+'work/leaf2_n.png', np.clip(N, 0, 255).astype('u1')); v = cv2.resize(A, (2048, 2048), interpolation=cv2.INTER_AREA); k = v[..., 3:]/255; cv2.imwrite('/private/tmp/claude-501/s/903620751922/scratchpad/amalfa/leaf2.jpg', v[..., :3]*k+np.array([235, 200, 170])*(1-k))
