"""Writing helpers shared by the pieces: they realise written harmony, they do not invent any."""
from engine import *
def ladder(c, lo=38, n=9):
    """chord tones rising from the bass, no thirds down in the mud"""
    b = near(c['bass'], lo+3); out = [b]; x = b+6; third = {(c['root']+3) % 12, (c['root']+4) % 12}
    while len(out) < n:
        x += 1
        if x % 12 in c['pcs'] and not (x < 50 and x % 12 in third) and not (x < 48 and (x-b) % 12 not in (0, 7)) and x-out[-1] > 1: out.append(x)
    return out
def arp(cs, pat, step=.5, lo=38, v=.42, acc=None, swell=0):
    """pat: ladder indexes, '-' rest, restarts with each chord; one string or a list of patterns used chord by chord"""
    out = []
    for i, c in enumerate(cs):
        L = ladder(c, lo); q = (pat if isinstance(pat, str) else pat[i % len(pat)]).split(); k = int(round(c['d']/step))
        for j in range(k):
            t = q[j % len(q)]
            if t == '-': continue
            n = [L[int(z)] for z in t.split('+')]; out.append(dict(b=c['b']+j*step, d=step, n=n, v=v+(acc[j % len(acc)] if acc else (.07 if j == 0 else 0))+swell*(c['b']-cs[0]['b'])/16, f='', g=[]))
    return out
def pedal(cs): return [c['b'] for c in cs]+[cs[-1]['b']+cs[-1]['d']]
def block(cs, vs, v=.5, f='_'): return [dict(b=c['b'], d=c['d'], n=list(x), v=v, f=f, g=[]) for c, x in zip(cs, vs)]
def bassn(c, lo=28): b = lo+((c['bass']-lo) % 12); return b
def merge(ev):
    """tie repeated notes in held parts, so that common tones are not re-bowed"""
    out = []
    for e in ev:
        if out and out[-1]['n'] == e['n'] and abs(out[-1]['b']+out[-1]['d']-e['b']) < .01 and e['d']+out[-1]['d'] <= 8: out[-1] = {**out[-1], 'd': out[-1]['d']+e['d']}
        else: out.append(e)
    return out
def strings(p, cs, v=.5, dyn=None, lo=50, hi=79, top=None, bass=True, oct=False, art='sus', parts=('vl', 'va', 'vc', 'cb'), f='_', n=4):
    """string choir: four voice-led parts, basses doubling the root an octave down"""
    vs = voice(cs, n, lo, hi, top); P = p.pl
    def one(i): return merge([dict(b=c['b'], d=c['d'], n=[x[i]], v=v, f=f, g=[]) for c, x in zip(cs, vs)])
    if 'vl' in parts: P['vl'].play(one(-1), art, dyn); P['vl2'].play(one(-2), art, dyn)
    if 'va' in parts: P['va'].play(one(1 if n > 3 else 0), art, dyn)
    if 'vc' in parts: P['vc'].play(merge([dict(b=c['b'], d=c['d'], n=[36+((c['bass']-36) % 12)], v=v, f=f, g=[]) for c in cs]), art, dyn)
    if 'vc' in parts and n > 3: P['va'].play(one(0), art, dyn)
    if bass and 'cb' in parts: P['cb'].play(merge([dict(b=c['b'], d=c['d'], n=[bassn(c)], v=v, f=f, g=[]) for c in cs]), 'sus', dyn)
    return vs
def orchestra(p):
    """seats: first violins left, seconds inside, violas and celli right, basses far right; each desk borrows a neighbouring recording so the group is wide"""
    p.pl = dict(vl=Bow(p, 'vl', 'violins', -.5, [(0, 0, 0, 0, 0), (2, .013, -.15, 5, -3), (-1, .021, .2, -6, -4)]), vl2=Bow(p, 'vl2', 'violins', -.2, [(0, .004, 0, -3, 0), (-2, .017, .15, 6, -3)]), va=Bow(p, 'va', 'violas', .2, [(0, 0, 0, 0, 0), (2, .015, .15, -5, -3)]), vc=Bow(p, 'vc', 'celli', .4, [(0, 0, 0, 0, 0), (-2, .012, .12, 5, -3)]), cb=Bow(p, 'cb', 'bassi', .5)); return p.pl
def mix_orch(p, stem='bed', lv=-24, send=-9, verb='hall'):
    M = {'vl': (0, [('hp', 180, 0, .7), ('pk', 2600, -2, 1), ('hs', 9000, 2, .7)]), 'vl2': (-2, [('hp', 180, 0, .7), ('pk', 2600, -2, 1)]), 'va': (-1, [('hp', 120, 0, .7), ('pk', 450, -1.5, 1)]), 'vc': (0, [('hp', 60, 0, .7), ('pk', 250, -2, 1), ('pk', 1500, 1.5, 1)]), 'cb': (-1, [('hp', 35, 0, .7), ('pk', 160, -2, 1)])}
    for k, (d, e) in M.items():
        if k in p.tracks: p.mix(k, stem if isinstance(stem, str) else stem.get(k, 'bed'), lv+d, eq=e, send=send, verb=verb)
def hairpin(*pts):
    """[(beat, dB)] -> dynamics curve"""
    b = [x[0] for x in pts]; d = [x[1] for x in pts]; return lambda t: float(np.interp(t, b, d))
def ost(cs, pat, step=.5, reg=60, v=.5, acc='9565', f='.'):
    """string ostinato: pat picks tones of the chord near reg (0 = nearest root); acc is the bow accent cycle"""
    out = []
    for c in cs:
        r = near(c['root'], reg); T = sorted({r+i for i in c['pcs_rel']} | {r+12}) if 'pcs_rel' in c else sorted({r+((x-c['root']) % 12) for x in c['pcs']} | {r+12}); q = pat.split(); k = int(round(c['d']/step))
        for j in range(k):
            t = q[j % len(q)]
            if t == '-': continue
            out.append(dict(b=c['b']+j*step, d=step, n=[T[int(t) % len(T)]+12*(int(t)//len(T))], v=v*(.55+.5*int(acc[j % len(acc)])/9), f=f, g=[]))
    return out
MASTER = {'*': [('ls', 100, 1.8, .7)], 'home': [('ls', 100, 1.5, .7), ('pk', 5500, 4.5, .7)], 'garage': [('ls', 100, 2, .7), ('pk', 5500, 4.5, .7)], 'amalfa_a': [('ls', 100, 1.8, .7), ('hs', 9000, -2.5, .7)], 'amalfa_b': [('ls', 100, 2, .7), ('hs', 9000, -2, .7)]}
def mixdown(p, prefix='', **k):
    from qc import clash
    PC = ('kit', 'taiko', 'gong', 'orch', 'bd', 'impact', 'hand', 'perc', 'choirfx'); a, mud = clash({k: t.log for k, t in p.tracks.items()}, PC, .6); H = sorted((p.T(c['b']), c['name'], tuple(c['pcs'])) for c in p.harm); bad = {}
    for z in a:
        # a semitone inside the written chord (major seventh, minor ninth chord) is harmony; report the ones where a note does not belong
        q = [h for h in H if h[0] <= z[0]+.15][-1:]; pcs = q[0][2] if q else (); out = [n for n in z[2:4] if n % 12 not in pcs]
        if out: bad[(p.T.inv(z[0])//p.bar+1, q[0][1] if q else '', z[4], z[5], z[2], z[3])] = z[1]
    F = {}
    for k_, tr in p.tracks.items():
        if k_ in PC: continue
        for t, d, n in tr.log:
            if d < .55 or not isinstance(n, (int, float, np.integer)) or n < 20: continue
            i = max([j for j, h in enumerate(H) if h[0] <= t+.12], default=0); near_ = set(H[i][2]) if H else set(); e = F.setdefault(k_, [0, 0, []]); e[0] += 1
            if int(round(n)) % 12 not in near_: e[1] += 1; e[2].append((int(p.T.inv(t)//p.bar+1), H[i][1], int(round(n))))
    print(p.id, 'held notes outside the chord', {k: (v[1], v[0], v[2][:4]) for k, v in F.items() if v[1] > .22*v[0] and v[1] > 3})
    print(p.id, 'foreign rubs', len(bad), sorted(bad.items(), key=lambda x: -x[1])[:8], 'mud', len(mud)); k.setdefault('master', MASTER.get(p.id, MASTER['*']))
    mx, st = p.render(**k); r = p.save(mx, st); q = r['report']; print(p.id, 'secs', round(r['secs'], 1), 'lufs', q['lufs'], 'peak', q['peak'], 'glue', q['glue_max'], 'lim', q['limit_max'], q['limited_ms'], 'ms'); return mx

# ---------- band writing ----------
def third(c): return 3 if (c['root']+3) % 12 in c['pcs'] else 4 if (c['root']+4) % 12 in c['pcs'] else 5 if (c['root']+5) % 12 in c['pcs'] else 7
def seventh(c): return next((i for i in (10, 11) if (c['root']+i) % 12 in c['pcs']), 12)
def degs(h, pats, step=.5, lo=28, v=.65, on='bass', bar=4, gate=.95):
    """a riff written in degrees, one pattern per bar: r root, 5 fifth, 8 octave, 3 third, 7 seventh, 9 ninth, d fifth below, l step into the next root; > accent, . short, '-' rest, '_' hold"""
    out = []; pats = [pats] if isinstance(pats, str) else pats; nb = 0
    for i, c in enumerate(h):
        r = lo+((c[on]-lo) % 12); nx = h[(i+1) % len(h)]; n = lo+((nx[on]-lo) % 12); dg = {'r': 0, '5': 7 if c[on] == c['root'] else ((c['root']+7-c[on]) % 12 or 12), '8': 12, '3': third(c) if c[on] == c['root'] else 12, '7': seventh(c), '9': 14, 'd': -5 if r-5 >= lo-3 else 7}
        for b in range(max(1, int(round(c['d']/bar)))):
            q = pats[nb % len(pats)].replace('|', '').split(); nb += 1
            for j in range(int(round(min(bar, c['d'])/step))):
                t = q[j % len(q)]
                if t == '-': continue
                if t == '_':
                    if out: out[-1]['d'] += step
                    continue
                k = t[0]; x = (n-1 if n-1 != r and (n-1-r) % 12 else n+1) if k == 'l' else r+dg[k]; out.append(dict(b=c['b']+b*bar+j*step, d=step*(.5 if '.' in t else gate), n=[x], v=v+(.13 if '>' in t else 0), f='.' if '.' in t else '', g=[]))
    return out
def beatbox(kit, b0, bars, pats, v=1., crash=True, fill=None, bar=4, every=8, vend=None):
    """pats cycle bar by bar; the last bar of every `every` makes room for the fill (beats before the bar line, tokens)"""
    fl = [fill] if isinstance(fill, str) else fill; k = 0
    for i in range(bars):
        P = pats[i % len(pats)]; vv = v+((vend-v)*i/max(1, bars-1) if vend else 0)
        if fl and i % every == every-1:
            f = fl[k % len(fl)]; k += 1; n = len(f.split()); cut = int(bar*4-n); P = {a: (x.replace(' ', '').replace('|', '')[:cut]+'.'*n) for a, x in P.items()}; kit.fill(b0+i*bar+cut*.25, f, .25, .62*vv, .98*vv)
        kit.bar(b0+i*bar, P, v=vv)
    if crash: kit.hit(b0, 'c', .85*v)
def powers(g, h, rhythm, v=.75, ms=7, shape=None):
    """rhythm: [(offset, length, strength, up)] inside each chord"""
    for c in h:
        for o, d, s, u in rhythm:
            if o < c['d']: g.strum(c['b']+o, min(d, c['d']-o)*.96, (shape or power)(c), v*s, up=u, ms=ms)
def power(c):
    if c['bass'] != c['root']: b = 40+((c['bass']-40) % 12); return [b, b+((c['root']-b) % 12), None] if b < 45 else [None, b, b+((c['root']-b) % 12)]
    r = 40+((c['root']-40) % 12); return [r, r+7, r+12] if r < 47 else [None, r, r+7, r+12]
def open_shape(c, lo=40):
    """six-string voicing: root (or bass) low, then the nearest chord tone on every string"""
    out = []; pcs = c['pcs']; started = False
    for i, o in enumerate(OPEN['g']):
        fr = [f for f in range(0, 5) if (o+f) % 12 in (pcs if started else [c['bass']])]
        if not fr: out.append(None if not started else next(o+f for f in range(0, 8) if (o+f) % 12 in pcs)); continue
        out.append(o+fr[0]); started = True
    return out
def octave(ev, k=12): return [{**e, 'n': e['n']+[x+k for x in e['n']]} for e in ev]
def inter(ev, h, up=True):
    """a second voice a chord tone above (or below) each melody note, for twin guitars and violins"""
    out = []
    for e in ev:
        c = next((c for c in h if c['b'] <= e['b'] < c['b']+c['d']), h[-1]); n = e['n'][0]; r = range(3, 10) if up else range(-3, -10, -1); q = next((n+i for i in r if (n+i) % 12 in c['pcs']), n+(4 if up else -5)); out.append({**e, 'n': [q]})
    return out
def finish(*pl): [x.finish() for x in pl]
def double(gain, tone, kind='v30', tight=110):
    """two takes: the same part through another amp, a few milliseconds late and wavering, hard left and right"""
    def f(x):
        a = amp(norm(x), gain, tone, kind, tight); n = len(x); t = np.arange(n); m0 = x.mean(1); d = 560+130*np.sin(t/SR*2*np.pi*.17)+60*np.sin(t/SR*2*np.pi*.43); b = amp(norm(np.interp(t-d, t, m0).astype(np.float32)), gain-3, (tone[0], tone[1]+2, tone[2]-1), 'open', tight+20); b *= a.std()/(b.std()+1e-9); return np.stack([a+b*.08, b+a*.08], 1).astype(np.float32)
    return f
def norm(x): q = lufs(x); return x*db(-20-q) if q > -90 else x
def delay(ms, fb=.42, wet=.5, lp=3800):
    """ping-pong echo, each repeat darker"""
    def f(x):
        n = int(ms*SR/1000); y = x.copy(); t = eq(x, [('lp', lp, 0, .7), ('hp', 250, 0, .7)]); g = wet
        for i in range(1, 7): z = np.zeros_like(x); k = n*i; z[k:] = t[:-k]; a = z[:, ::-1] if i % 2 else z; pan = np.array([1.25, .55]) if i % 2 else np.array([.55, 1.25]); y += (a*pan*g).astype(np.float32); g *= fb
        return y
    return f
def st2(m): return np.repeat(m[:, None], 2, 1)
def clean(drive=3, ms=None, fb=.35, wet=.35, tone=(0, -1, 3)):
    def f(x): y = st2(amp(norm(x), drive, tone, 'open', 85, 1, 1)); return delay(ms, fb, wet)(y) if ms else y
    return f
def leadamp(drive=25, ms=340, wet=.22, tone=(-1, 2, 0)): return lambda x: delay(ms, .3, wet)(st2(amp(norm(x), drive, tone, 'v30', 150)))
def bassamp(x): return st2(amp(norm(x), 10, (2, 0, 0), 'bass', 30, .5)+norm(x).mean(1)*.8)
def mix_band(p, st={}, lv={}, verb='hall'):
    """starting balance for the rhythm section; st: stem per part, lv: dB offsets"""
    D = dict(piano=('bed', -23, dict(eq=[('hp', 80, 0, .7), ('pk', 300, -2.5, .9), ('pk', 3500, 2, .8), ('hs', 9000, 2, .7)], comp=(-20, 2.2, .01, .15), send=-12)),
      kit=('rhythm', -18.5, dict(eq=[('hp', 34, 0, .7), ('pk', 70, 2.5, 1), ('pk', 420, -3, .9), ('pk', 4500, 1.5, .8), ('hs', 9500, 2.5, .7)], comp=(-18, 3, .015, .1, 4, .55), sat=1.6, send=-20, room=-14)),
      bass=('rhythm', -21, dict(eq=[('hp', 38, 0, .7), ('pk', 90, 1, .8), ('pk', 280, -3, .9), ('pk', 1200, 2, .8)], fn=bassamp, comp=(-20, 4, .008, .12), send=None)),
      ubass=('rhythm', -22, dict(eq=[('hp', 42, 0, .7), ('ls', 70, -2, .7), ('pk', 200, -2, .9), ('pk', 900, 2.5, .8)], comp=(-22, 4, .008, .15), send=-24, room=-20)),
      mute=('rhythm', -23, dict(fn=double(24, (2, -3, 1)), eq=[('hp', 90, 0, .7), ('pk', 350, -2, 1)], send=-22, room=-16)), rhy=('high', -21.5, dict(fn=double(27, (1, -2, 1)), eq=[('hp', 95, 0, .7), ('pk', 320, -2.5, 1)], send=-20)),
      lead=('lead', -20, dict(fn=leadamp(), eq=[('hp', 200, 0, .7), ('pk', 3200, -1.5, 1)], send=-10)), clean=('bed', -22.5, dict(fn=clean(), eq=[('hp', 150, 0, .7), ('pk', 400, -2, 1), ('hs', 5000, 2, .7)], send=-13)),
      nylon=('bed', -21, dict(eq=[('hp', 85, 0, .7), ('pk', 220, -2, 1), ('hs', 4500, 2, .7)], comp=(-20, 2, .01, .12), send=-13)), steel=('bed', -23, dict(eq=[('hp', 110, 0, .7), ('pk', 260, -2.5, 1), ('hs', 7000, 1.5, .7)], comp=(-20, 2.5, .008, .12), send=-15)),
      violin=('lead', -20, dict(eq=[('hp', 170, 0, .7), ('pk', 1100, 1.5, .8), ('pk', 3000, -2.5, 1.2), ('hs', 8000, 1.5, .7)], send=-9, room=-14)), cello=('lead', -21, dict(eq=[('hp', 60, 0, .7), ('pk', 260, -2, 1), ('pk', 2200, 1, 1)], send=-9)),
      horn=('high', -25, dict(eq=[('hp', 90, 0, .7)], send=-7)), bone=('high', -25, dict(eq=[('hp', 60, 0, .7)], send=-8)), taiko=('rhythm', -21, dict(eq=[('hp', 42, 0, .8), ('pk', 85, 2, .9), ('pk', 380, -3, .9), ('hs', 5000, 2, .7)], comp=(-16, 2.5, .012, .12), send=-13, room=-10)),
      orch=('high', -29, dict(send=-8)), impact=('high', -27, dict(eq=[('hp', 38, 0, .7)], send=-8)), hand=('rhythm', -24, dict(eq=[('hp', 90, 0, .7), ('hs', 8000, 1.5, .7)], comp=(-18, 2, .01, .1), send=-17, room=-13)), rhodes=('bed', -22, dict(eq=[('hp', 70, 0, .7), ('pk', 300, -2, .9), ('hs', 4000, 2, .7)], sat=1.3, send=-15)), harp=('bed', -25, dict(send=-10)), bells=('bed', -27, dict(eq=[('hp', 300, 0, .7)], send=-7)))
    for k in p.tracks:
        if k in D: s, l, o = D[k]; p.mix(k, st.get(k, s), l+lv.get(k, 0), **{'verb': verb, **o})
def trem(ev, T, rate=11., v0=.78):
    """mandolin tremolo: down-up strokes at a steady hand speed, leaning into the note and easing before the next"""
    out = []
    for e in ev:
        if '=' not in e['f']: out.append(e); continue
        n = max(2, int(round((T(e['b']+e['d'])-T(e['b']))*rate))); n += n % 2
        for i in range(n): x = i/n; out.append({**e, 'b': e['b']+e['d']*x, 'd': e['d']/n*1.2, 'v': e['v']*(1 if i == 0 else v0+.2*np.sin(np.pi*x)-(.07 if i % 2 else 0)), 'f': '', 'g': e['g'] if i == 0 else []})
    return out
class Mandolin:
    """steel strings tuned in fifths, every course doubled: two recordings a few milliseconds and cents apart"""
    def __init__(s, p, name='mando', pan=.3): s.T = p.T; s.a = Pluck(p, name, 'steel', pan-.06, strings=[55, 62, 69, 76], rng=17, rel=.05); s.b = Pluck(p, name+'2', 'steel', pan+.1, strings=[55, 62, 69, 76], rng=17, rel=.05)
    def line(s, ev, vel=0, **k): ev = trem(ev, s.T); s.a.line(ev, vel=vel, **k); s.b.line([{**e, 'n': [x+.055 for x in e['n']], 'b': e['b']+.012} for e in ev], vel=vel-.06, **k)
    def chop(s, h, offs, v=.5):
        for c, x in zip(h, voice(h, 3, 62, 78)):
            for o in offs:
                if o < c['d']: s.a.line([dict(b=c['b']+o, d=.2, n=x, v=v, f='.', g=[])]); s.b.line([dict(b=c['b']+o+.01, d=.2, n=[q+.05 for q in x], v=v-.08, f='.', g=[])])
    def finish(s): s.a.finish(); s.b.finish()
def up(h, k): return [{**c, 'root': (c['root']+k) % 12, 'bass': (c['bass']+k) % 12, 'pcs': [(x+k) % 12 for x in c['pcs']], 'name': c['name']+f'(+{k})'} for c in h]

# ---------- jazz ----------
def swung(b, r):
    """the off-beat eighth falls at r of the beat (0.5 straight, 0.667 triplet); triplets written as thirds stay where they are"""
    f = b % 1; k = np.floor(b); return b if abs(f*3-round(f*3)) < .02 and f > .01 else k+(f/.5*r if f <= .5 else r+(f-.5)/.5*(1-r))
def swing(ev, r, T=None, lay=(0, 0)):
    """lay: seconds behind the beat for down-beats and off-beats"""
    out = []
    for e in ev:
        a, z = swung(e['b'], r), swung(e['b']+e['d'], r); l = lay[0] if e['b'] % 1 < .01 else lay[1]
        if T and l: a = T.inv(T(a)+l); z = T.inv(T(z)+l)
        out.append({**e, 'b': a, 'd': z-a})
    return out
def rootless(h, lo=51, hi=70):
    """left-hand jazz voicings without the root: thirds, sevenths, ninths and thirteenths, the inversion that moves least"""
    out = []; prev = None
    for c in h:
        q = {(x-c['root']) % 12 for x in c['pcs']}; mn = 3 in q and 4 not in q; dom = 10 in q and 4 in q
        iv = [3, 6, 10, 0] if 6 in q and mn else [3, 7, 9, 2] if mn and 9 in q and 10 not in q else [3, 7, 10, 2] if mn else [4, 10, 1, 8] if dom and 1 in q else [4, 10, 3, 8] if dom and 3 in q else [4, 10, 2, 6] if dom and 6 in q else [4, 10, 2, 9] if dom else [4, 7, 9, 2] if 9 in q else [4, 7, 11, 2]
        best = None; p = sorted((c['root']+i) % 12 for i in iv)
        for k in range(4):
            for o in range(3, 6):
                v = [p[k]+12*o]
                for j in range(1, 4): v.append(v[-1]+(p[(k+j) % 4]-v[-1]) % 12)
                if v[0] < lo or v[-1] > hi: continue
                cost = (sum(abs(a-b) for a, b in zip(v, prev)) if prev else abs(sum(v)/4-60))+8*(v[1]-v[0] == 1)+4*(v[3]-v[2] == 1)
                if best is None or cost < best[0]: best = (cost, v)
        prev = best[1]; out.append(prev)
    return out
def comp(pn, h, pats, r, v=.42, bar=4):
    """pats: per bar [(offset, length)]; a stab on the last off-beat already belongs to the next chord"""
    V = rootless(h); end = h[-1]['b']+h[-1]['d']; b0 = h[0]['b']; ev = []; i = 0
    while b0+i*bar < end:
        for o, d in pats[i % len(pats)]:
            b = b0+i*bar+o; look = b+(.51 if o % 1 else 0); k = next((j for j, c in enumerate(h) if c['b'] <= look < c['b']+c['d']), len(h)-1); ev.append(dict(b=b, d=d, n=V[k], v=v+.07*(h01('comp', b)-.5)+(.06 if o % 1 else 0), f='.' if d < .5 else '', g=[]))
        i += 1
    ev = swing(ev, r)
    for e in ev: pn.play([e], [e['b'], e['b']+e['d']], spread=.007)
def jazzkit(kit, b0, bars, ride, r, comps, v=1., feather=.22, push=-.005, foot=True, cym='r'):
    """ride patterns per bar as eighth strings, swung and a hair on top of the beat; comps: per bar {voice: eighth string}; feathered bass drum on all four"""
    for i in range(bars):
        b = b0+i*4
        for j, c in enumerate(ride[i % len(ride)].replace(' ', '')):
            if c != '.': kit.hit(swung(b+j*.5, r), cym, int(c)/9*v, late=push)
        if foot: [kit.hit(b+q, 'p', .5*v) for q in (1, 3)]
        if feather: [kit.hit(b+q, 'k2', feather*v) for q in range(4)]
        for vc, p in comps[i % len(comps)].items():
            for j, c in enumerate(p.replace(' ', '')):
                if c != '.': kit.hit(swung(b+j*.5, r), vc, int(c)/9*v, late=.004)
