"""Jazz tools: two real jazz kits (Virtuosity sticks, Swirly brushes with a modelled stir), voiced comping, and the brief's measurable checks."""
from parts import *
import glob
VD = ROOT+'/dl/virtuosity_drums/Samples/'; SD = ROOT+'/dl/karoryfer.swirly-drums/Samples/'
# voice: (folder, name stem, pan, trim)
STICKS = {'r': ('ride', 'ride_ride', .3, 1.), 'b': ('ride', 'ride_bell', .3, .9), 'f': ('flatride', 'flatride_ride', .3, 1.), 'h': ('hh', 'hh_closed', -.3, 1.), 'o': ('hh', 'hh_half', -.3, .9), 'p': ('hh', 'hh_pedal', -.3, 1.), 's': ('snare', 'snare_center', -.05, 1.), 'x': ('snare', 'snare_crossstick', -.05, 1.), 'z': ('snare', 'snare_buzz', -.05, .8), 'k': ('kick', 'kick_snoff', 0, 1.), 'c': ('crash', 'crash_sizzle', -.2, .8), 'C': ('crash', 'crash_crash', .25, .8), '1': ('htom', 'htom_center', -.2, 1.), '3': ('ltom', 'ltom_center', .3, 1.)}
BRUSH = {'r': ('ride', 'ride', .3, 1.), 's': ('snare_main', 'snare_hit', 0, 1.), 'e': ('snare_edge', 'snare_edge', .05, 1.), 'p': ('hat_foot', 'hh_foot', -.3, 1.), 'h': ('hat_closed', 'hh_closed', -.3, 1.), 'k': ('marching_kick', 'marching_kick', 0, 1.), 'c': ('crash', 'crash', -.25, .9), '3': ('tom_floor', 'tom_floor', .3, 1.)}
class Drums(Player):
    """every stroke is the recording whose own loudness is nearest to the one asked for; the same file never sounds twice running"""
    _c = {}
    def __init__(s, p, name, voices, rng=26): super().__init__(p, name); s.v = voices; s.sticks = voices is STICKS; s.rng = rng; s.last = {}; s.files = []
    def layers(s, vc):
        fo, st, pan, trim = s.v[vc]; k = (s.sticks, vc)
        if k not in s._c:
            G = {}
            if s.sticks: 
                for f in glob.glob(f'{VD}oh/{fo}/oh_{st}_vl*.flac'): G[os.path.basename(f)[3:-5]] = [(f, 1.), (f.replace('/oh/', '/mid/').replace('/oh_', '/mid_'), .7)]
            else:
                for f in glob.glob(f'{SD}{fo}/{st}_vl*.wav'):
                    b = os.path.basename(f)[:-4]; m = re.match(r'(.+_rr\d+)(?:_(top|btm|beater|reso))?$', b); G.setdefault(m[1], []).append((f, {'top': 1., 'btm': .45, 'beater': .6, 'reso': 1., None: 1.}[m[2]]))
            L = []
            for n, mics in G.items():
                y = None
                for f, g in mics:
                    if not os.path.exists(f): continue
                    x, sr = sf.read(f, dtype='float32', always_2d=True); x = x*g if x.shape[1] == 2 else np.repeat(x*g, 2, 1)
                    if sr != SR: x = ss.resample_poly(x, SR, sr, axis=0).astype(np.float32)
                    if y is None: y = x.copy()
                    else: q = min(len(x), len(y)); y[:q] += x[:q]
                e = np.abs(y).max(1); pk = e.max(); on = max(0, int(np.argmax(e > pk*.12))-24); y = y[on:]; w = 1024; q = len(y)//w; en = np.sqrt((y[:q*w].reshape(q, -1)**2).mean(1)); z = np.where(en > max(en.max()*.0015, np.percentile(en, 8)*1.6))[0]; y = y[:(z[-1]+2)*w].copy() if len(z) else y; fd = min(len(y)//2, 9600); y[-fd:] *= np.linspace(1, 0, fd)[:, None]**2; L.append((float(np.sqrt((y[:9600]**2).mean())), n, y))
            L.sort(key=lambda a: a[0]); s._c[k] = L
        return s._c[k]
    def hit(s, b, vc, v=.6, late=0., choke=None, hum=.003):
        L = s.layers(vc); pan, trim = s.v[vc][2:]; top = L[-1][0]; want = top*vamp(v, s.rng); o = sorted(range(len(L)), key=lambda i: abs(math.log(L[i][0]/want))); c = [i for i in o[:4] if L[i][1] != s.last.get(vc)]; i = c[int(h01(s.name, vc, b)*min(3, len(c)))]; s.last[vc] = L[i][1]; s.files.append((vc, L[i][1])); y = L[i][2]*(want/L[i][0])*trim
        if not s.sticks: a = (pan+1)*np.pi/4; y = y*np.array([np.cos(a), np.sin(a)], np.float32)*1.41
        if choke: n = min(len(y), int(choke*SR)); y = y[:n].copy(); f = min(n, 2400); y[-f:] *= np.linspace(1, 0, f)[:, None]
        t = s.t(b, hum)+late; m0 = max(0, int(t*SR)); e = min(len(s.tr.x), m0+len(y)); s.tr.x[m0:e] += y[:e-m0]; s.tr.log.append((t, len(y)/SR, vc))
    def eighths(s, b0, pats, r, v=1., late=0., T=1):
        """{voice: 'one digit per eighth'}, swung at r"""
        for vc, q in pats.items():
            for j, c in enumerate(q.replace(' ', '').replace('|', '')):
                if c != '.': s.hit(swung(b0+j*.5, r), vc, int(c)/9*v, late)
class Stir:
    """one circle of the brush per bar: a long rubbed recording, faded up and down, dissolved into the next take; it leans into two and four"""
    def __init__(s, p, name='stir'): s.P = p; s.tr = p.track(name); s.k = 0
    def load(s, layer):
        out = []
        for r in range(1, 5): x, sr = sf.read(f'{SD}snare_stir/stir_dl{layer}_rr{r}.wav', dtype='float32'); y, _ = sf.read(f'{SD}snare_stir/stir_dl{layer}_skin_rr{r}.wav', dtype='float32'); n = min(len(x), len(y)); out.append(ss.resample_poly(x[:n]+.8*y[:n], SR, sr).astype(np.float32))
        return out
    def bars(s, b0, n, v=.5, layer=2, bar=4, beats=(1, 3), skip=()):
        X = s.load(layer); T = s.P.T
        for i in range(n):
            if i in skip: continue
            t0, t1 = T(b0+i*bar)-.07, T(b0+(i+1)*bar)+.07; m = int((t1-t0)*SR); s.k += 1; x = X[s.k % 4]; o = int(h01('stir', b0, i)*max(1, len(x)-m-10)); y = x[o:o+m]; m = len(y); t = t0+np.arange(m)/SR; bt = np.interp(t, np.linspace(t0, t1, 400), [T.inv(z) for z in np.linspace(t0, t1, 400)])-b0-i*bar
            e = .45+.55*np.sin(np.pi*np.clip(bt/bar, 0, 1))**.8
            for q in beats: e = e*(1+.38*np.exp(-((bt-q+.12)/.3)**2))
            f = int(.14*SR); e[:f] *= np.sin(np.linspace(0, np.pi/2, f)); e[-f:] *= np.cos(np.linspace(0, np.pi/2, f)); ph = 2*np.pi*(bt/bar); pan = .22*np.sin(ph); y = y*e*vamp(v, 24)*12; a = (pan+1)*np.pi/4; k = max(0, int(t0*SR)); q = min(m, len(s.tr.x)-k); s.tr.x[k:k+q, 0] += (y*np.cos(a)*1.41)[:q]; s.tr.x[k:k+q, 1] += (y*np.sin(a)*1.41)[:q]; s.tr.log.append((t0, t1-t0, 'stir'))
def voiced(pn, ev, ped=None, under=.14, dry=False, **k):
    """the top note of every chord sings, the rest stays below it"""
    for e in ev:
        n = sorted(e['n']); pp = [e['b'], e['b']+e['d']] if dry else ped; pn.play([{**e, 'n': [n[-1]]}], pp, **k); (pn.play([{**e, 'n': n[:-1], 'v': max(.12, e['v']-under)}], pp, **k) if n[:-1] else None)
def tremolo(rate=5., depth=.25):
    def f(x): t = np.arange(len(x))/SR; m = depth*np.sin(2*np.pi*rate*t); return (x*np.stack([1+m, 1-m], 1)).astype(np.float32)
    return f
def lay(ev, T, r, on=.028, off=.003): return swing(ev, r, T, (on, off))
def checks(p, lead, comp_, bars, bar=4, swing_=None):
    """the numbers the brief asks for, from the written events"""
    ev = sorted(lead, key=lambda e: e['b']); T = p.T; ph = [[ev[0]]]
    for a, b in zip(ev, ev[1:]): ph.append([b]) if b['b']-(a['b']+a['d']) >= .45 else ph[-1].append(b)
    span = ev[-1]['b']+ev[-1]['d']-ev[0]['b']; snd = sum(q[-1]['b']+q[-1]['d']-q[0]['b'] for q in ph); L = [T(q[-1]['b']+q[-1]['d'])-T(q[0]['b']) for q in ph]
    gap = sum(1 for c in comp_ if not any(e['b']+.02 < c['b'] < e['b']+e['d']-.02 for e in ev) or any(c['b'] >= q[-1]['b']-.02 and c['b'] < q[-1]['b']+q[-1]['d'] for q in ph)); full = {int(c['b']//bar) for c in comp_}; rng = range(int(ev[0]['b']//bar), int((ev[-1]['b']+ev[-1]['d'])//bar)+1); pat = {}; rep = 0
    for c in comp_: pat.setdefault(int(c['b']//bar), []).append((round(c['b'] % bar, 2), round(c['d'], 2), len(c['n'])))
    ks = sorted(pat); rep = [(i+1, j+1) for i in ks for j in ks if i < j < i+16 and pat[i] == pat[j]]; cl = [(round(c['b'], 2), n, m_) for c in comp_ for n in c['n'] for e in ev for m_ in e['n'] if abs(n-m_) in (1, 13, 25) and min(T(c['b']+c['d']), T(e['b']+e['d']))-max(T(c['b']), T(e['b'])) > .15]
    print(p.id, 'rest %d%%' % round(100*(1-snd/span)), 'phrases', len(ph), 'longest %.1f s' % max(L), 'start off the beat %d%%' % round(100*sum(q[0]['b'] % 1 > .05 for q in ph)/len(ph)), 'comp in gaps %d%%' % round(100*gap/max(1, len(comp_))), 'empty comp bars %d%%' % round(100*sum(b not in full for b in rng)/len(rng)), 'repeated comp bars', rep, 'clashes', cl[:6])
def sw16(ev, r=.54, T=None, late=0.):
    """sixteenths leaning a little: the same rule as swing(), at half the note value"""
    out = []
    for e in ev:
        a, z = swung(e['b']*2, r)/2, swung((e['b']+e['d'])*2, r)/2
        if T and late: a = T.inv(T(a)+late); z = T.inv(T(z)+late)
        out.append({**e, 'b': a, 'd': z-a})
    return out
def stabs(h, b0, bars, lead=(), v=.42, bar=4, lo=51, hi=70):
    """written comping, one entry per bar: [(offset, length, how many notes)], empty bars stay empty. A stab on a late off-beat takes the coming chord.
    Notes that rub the tune by a semitone, or sit on top of it, are left out"""
    V = rootless(h, lo, hi); out = []
    for i, q in enumerate(bars):
        for o, d, n in q:
            b = b0+i*bar+o; look = b+(.51 if o % 1 >= .5 and d > .3 else 0); k = next((j for j, c in enumerate(h) if c['b'] <= look < c['b']+c['d']), len(h)-1); on = [x for e in lead if e['b'] < b+d-.05 and e['b']+e['d'] > b+.05 for x in e['n']]; w = [x for x in V[k] if all(abs(x-y) % 12 not in (1, 11) or abs(x-y) == 11 for y in on) and (not on or x < min(on)-1)]
            if len(w) > 1 and w[-1]-w[-2] == 1: w = w[:-2]+w[-1:]
            if len(w) > 1 and w[1]-w[0] == 1: w = w[1:]
            if len(w) > n: w = ([w[0], w[-1]] if n == 2 else w[:1]+w[-(n-1):])
            if len(w) > 1: out.append(dict(b=b, d=d, n=w, v=v+.06*(h01('stab', b)-.5)+(.05 if o % 1 else 0), f='', g=[]))
    return out
def play_dry(pn, ev, **k):
    for e in ev: pn.play([e], [e['b'], e['b']+e['d']], spread=.007, hum=.003, **k)
def locked(ev, h, lo=None):
    """locked hands: the tune, three chord tones close beneath it and the tune again an octave down"""
    out = []
    for e in ev:
        t = e['n'][0]; c = next((c for c in h if c['b'] <= e['b']+(.51 if e['b'] % 1 >= .5 and e['d'] >= 1 else 0) < c['b']+c['d']), h[-1]); g3 = {(c['root']+third(c)) % 12, (c['root']+seventh(c)) % 12}; cand = [t-i for i in range(3, 11) if (t-i) % 12 in c['pcs'] and (t-i) % 12 != c['root']]; pickd = sorted(cand, key=lambda x: (x % 12 not in g3, -x))[:3]; q = [t]
        for x in sorted(pickd, reverse=True):
            if q[-1]-x > 1 and x-(t-12) > 1: q.append(x)
        out.append({**e, 'n': sorted(q+[t-12])})
    return out
def report_drums(*D):
    bad = sum(1 for d in D for vc in d.v for a, b in zip(*(lambda f: (f, f[1:]))([x[1] for x in d.files if x[0] == vc])) if a == b); print('same drum file twice running', bad)
def chorus(rate=.55, ms=9., depth=2.2, mix=.45):
    """two slowly wandering copies, one each side: an electric piano through a stereo amplifier"""
    def f(x):
        m0 = x.mean(1); n = np.arange(len(m0)); o = []
        for s in (0, np.pi*.6): d = (ms+depth*np.sin(2*np.pi*rate*n/SR+s))*SR/1000; o.append(np.interp(n-d, n, m0))
        return (x+mix*np.stack([o[0], -o[1]], 1)).astype(np.float32)
    return f
def chain(*f):
    def g(x):
        for q in f: x = q(x)
        return x
    return g
