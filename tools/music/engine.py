"""Players: turn written music into performances with the measured sample bank. Everything is deterministic."""
import os, re, json, math, hashlib, collections
from fractions import Fraction
import numpy as np, soundfile as sf, scipy.signal as ss
from dsp import *
ROOT = os.environ.get('MUSIC_SCRATCH', '/private/tmp/claude-501/s/903620751922/scratchpad/music')
B = json.load(open(ROOT+'/bank.json')); HOP = 48
_cache = collections.OrderedDict(); _size = [0]; LIMIT = 1.6e9
def load(s):
    f = s['f']
    if f in _cache: _cache.move_to_end(f); return _cache[f]
    x, sr = sf.read(f, dtype='float32', always_2d=True)
    if sr > 60000: x = ss.resample_poly(x, 1, 2, axis=0).astype(np.float32); sr /= 2
    x = np.ascontiguousarray(x[:, :2]); _cache[f] = (x, sr); _size[0] += x.nbytes
    while _size[0] > LIMIT: _, (y, _s) = _cache.popitem(last=False); _size[0] -= y.nbytes
    return _cache[f]
def h01(*k): return int.from_bytes(hashlib.md5(repr(k).encode()).digest()[:6], 'big')/2**48
def drift(part, t, amt=.006):
    """a player's slow push and pull around the beat (seconds), plus a tiny per-note looseness"""
    a = h01(part)*6.28; return amt*(.55*math.sin(t*.71+a)+.35*math.sin(t*1.93+a*3)+.25*math.sin(t*4.7+a*7))+amt*.35*(h01(part, round(t, 3))-.5)

# ---------- written music ----------
NM = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def m(n):
    q = re.match(r'^([A-G])([#b]*)(-?\d)$', n)
    if not q: raise ValueError('bad note '+n)
    return NM[q[1]]+q[2].count('#')-q[2].count('b')+12*(int(q[3])+1)
def num(s): return float(Fraction(s))
def mel(text, at=0., bar=4, vel=.6, tr=0):
    """'C4:1 E4:.5> [G4+B4]:2~ r:1 |'  durations in beats, kept until changed; '|' asserts a bar line.
    flags after the duration: > accent  < soft  . short  _ full  ~ slide in  - slurred to the next  * trill  = tremolo  ^ harmonic;  {C4} grace before the next note;  / rise into the note from a semitone below  \\ let it sag at the end  @.7 sets velocity"""
    out = []; b = 0.; d = 1.; gr = []; v = vel; text = text.replace('[', '').replace(']', '')
    for k in text.split():
        if k == '|':
            if abs(b/bar-round(b/bar)) > 1e-3: raise ValueError(f'bar line off at beat {b}: …{text[:60]}')
            continue
        if k[0] == '@': v = float(k[1:]); continue
        if k[0] == '{': gr.append([m(x)+tr for x in k[1:-1].split('+')]); continue
        q = re.match(r'^(r|[A-G][#b]*-?\d(?:\+[A-G][#b]*-?\d)*)(?::([\d./]+?))?([><_~\-*=^/\\]|\.(?!\d))*$', k)
        if not q: raise ValueError('bad token '+k)
        fl = re.sub(r'^(r|[^:><_~*=^/\\]+?)(:(\d*\.?\d+(/\d+)?))?(?=[><._~\-*=^/\\]*$)', '', k); mm = re.match(r'^[^:]+:(\d*\.?\d+(?:/\d+)?)', k)
        if mm: d = num(mm[1])
        if q[1] != 'r': out.append(dict(b=at+b, d=d, n=[m(x)+tr for x in q[1].split('+')], v=v+(.14 if '>' in fl else 0)-(.14 if '<' in fl else 0), f=fl, g=gr)); gr = []
        b += d
    return out
def beats(text): return sum(0 if k in '|' or k[0] in '@{' else 0 for k in text.split())
def shift(ev, by=0, tr=0, dv=0): return [{**e, 'b': e['b']+by, 'n': [x+tr for x in e['n']], 'v': max(.05, min(1, e['v']+dv)), 'g': [[y+tr for y in g] for g in e['g']]} for e in ev]
QUAL = {'': [0, 4, 7], '13': [0, 4, 10, 14, 21], '7#9': [0, 4, 7, 10, 15], '7#11': [0, 4, 10, 14, 18], 'm': [0, 3, 7], '7': [0, 4, 7, 10], 'maj7': [0, 4, 7, 11], 'm7': [0, 3, 7, 10], 'm9': [0, 3, 7, 10, 14], 'maj9': [0, 4, 7, 11, 14], '9': [0, 4, 7, 10, 14], 'add9': [0, 4, 7, 14], 'madd9': [0, 3, 7, 14], 'sus4': [0, 5, 7], 'sus2': [0, 2, 7], '7sus4': [0, 5, 7, 10], '9sus4': [0, 5, 7, 10, 14], '6': [0, 4, 7, 9], 'm6': [0, 3, 7, 9], '69': [0, 4, 7, 9, 14], 'dim': [0, 3, 6], 'dim7': [0, 3, 6, 9], 'm7b5': [0, 3, 6, 10], 'aug': [0, 4, 8], '5': [0, 7], '7b9': [0, 4, 7, 10, 13], 'm11': [0, 3, 7, 10, 14, 17], 'maj7#11': [0, 4, 7, 11, 18], 'mmaj7': [0, 3, 7, 11], '7#5': [0, 4, 8, 10], 'm7add11': [0, 3, 7, 10, 17]}
def chords(text, at=0., bar=4):
    """'Dm9:4 Bbmaj7:2 A7/C#:2 |' -> [{b,d,root,pcs,bass,name}]"""
    out = []; b = 0.; d = bar
    for k in text.split():
        if k == '|':
            if abs(b/bar-round(b/bar)) > 1e-3: raise ValueError('bar line off in chords '+text)
            continue
        q = re.match(r'^([A-G][#b]?)([^:/]*)(?:/([A-G][#b]?))?(?::([\d.]+))?$', k)
        if q[4]: d = float(q[4])
        r = m(q[1]+'0') % 12; out.append(dict(b=at+b, d=d, root=r, pcs=[(r+i) % 12 for i in QUAL[q[2]]], ext=[r+i for i in QUAL[q[2]]], bass=m(q[3]+'0') % 12 if q[3] else r, name=k.split(':')[0])); b += d
    return out
def near(pc, c):
    x = c+((pc-c) % 12); return x if x-c <= 6 else x-12
def voice(cs, n=4, lo=52, hi=76, top=None, skip_root=False):
    """voice-led block chords from close, drop-2 and drop-3 positions: least movement, no semitone rubs, no thick seconds low down"""
    prev = None; out = []
    for c in cs:
        p = list(dict.fromkeys(c['pcs'])); p = [x for x in p if x != c['root']] if skip_root and len(p) > 3 else p
        if len(p) > n: p = sorted(p, key=lambda x: {0: 3, 7: 4}.get((x-c['root']) % 12, 0))[:n]
        q = sorted(p); best = None
        for base in range(lo-12, hi+1):
            if base % 12 not in q: continue
            i = q.index(base % 12); v = [base]
            while len(v) < n: i = (i+1) % len(q); v.append(v[-1]+(((q[i]-v[-1]) % 12) or 12))
            for drop in (0, 2, 3):
                w = v if not drop or n < drop+1 else sorted(v[:-drop]+[v[-drop]-12]+v[len(v)-drop+1:])
                if w[0] < lo or w[-1] > hi: continue
                g = [y-x for x, y in zip(w, w[1:])]; cost = (sum(abs(x-y) for x, y in zip(w, prev)) if prev else abs(np.mean(w)-(lo+hi)/2)*2)+30*sum(x == 1 for x in g)+5*sum(x < 3 and y < 57 for x, y in zip(g, w))+6*sum(y-x == 13 for x in w for y in w)+abs(np.mean(w)-(lo+hi)/2)*.35+(abs(w[-1]-top)*.5 if top is not None else 0)
                if prev: d = [y-x for x, y in zip(prev, w)]; cost += 5 if all(x > 0 for x in d) or all(x < 0 for x in d) else 0
                if best is None or cost < best[0]: best = (cost, w)
        prev = best[1]; out.append(prev)
    return out
class Time:
    """beat -> seconds. marks: [(beat, bpm)] with straight ramps between; fermatas: {beat: extra seconds}"""
    def __init__(s, marks, end, ferm=None):
        s.R = 48; n = int(end*s.R)+s.R*16; b = np.arange(n)/s.R; bpm = np.interp(b, [x[0] for x in marks], [x[1] for x in marks]); dt = 60/bpm/s.R
        for k, v in (ferm or {}).items(): i = int(k*s.R); w = min(s.R, n-i); dt[i:i+w] += v/w
        s.t = np.concatenate([[0], np.cumsum(dt)[:-1]]); s.b = b
    def __call__(s, b): return float(np.interp(b, s.b, s.t))
    def inv(s, t): return float(np.interp(t, s.t, s.b))

# ---------- choosing and sounding samples ----------
_rr = collections.Counter()
def pick(inst, art, n, v, part='', string=None):
    S = _good(inst, art); L = _layers(inst, art); w = min(len(L)-1, int(max(0, min(.999, v))*len(L))); D = _reach(inst, art, round(n)); lim = min(D.values())+1.6; lay = min((l for l in L if D[l] <= lim), key=lambda l: abs(L.index(l)-w)); c = [s for s in S if s['v'] == lay]
    if string is not None: c = [s for s in c if s.get('s') == string and abs(s['m']-n) < 1.5] or c
    d = min(abs(s['p']-n) for s in c); q = sorted([s for s in c if abs(s['p']-n) < d+.6], key=lambda s: (round(abs(s['p']-n)), s['rr']))
    d0 = round(abs(q[0]['p']-n)); q = [s for s in q if round(abs(s['p']-n)) == d0]; k = (inst, art, n, lay, part); _rr[k] += 1; return q[_rr[k] % len(q)]
_ly = {}; _gd = {}; _rc = {}
def _reach(i, a, n):
    """how far each velocity layer's nearest recording is from the note: a layer with a hole in it must not be stretched across"""
    if (i, a, n) not in _rc: _rc[i, a, n] = {l: min(abs(s['p']-n) for s in _good(i, a) if s['v'] == l) for l in _layers(i, a)}
    return _rc[i, a, n]
def _good(i, a):
    if (i, a) not in _gd: S = B[i][a]['s']; g = [s for s in S if not s.get('un')]; _gd[i, a] = g if len(g) > len(S)*.5 else S
    return _gd[i, a]
def _layers(i, a):
    if (i, a) not in _ly: _ly[i, a] = sorted(set(s['v'] for s in B[i][a]['s']))
    return _ly[i, a]
class Track:
    def __init__(s, secs): s.x = np.zeros((int(secs*SR), 2), np.float32); s.log = []
def sound(tr, s, n, t, dur, amp, att=.002, rel=.12, skip=0., bend=None, curve=None, pan=0., loop=False, raw=False, width=1., damp=None):
    """bend(ts)->semitones and curve(ts)->gain take times since the note began"""
    x, sr = load(s); g = amp if raw else amp*.1/max(s['lv'], 1e-4); T = dur+rel; ts = np.arange(0, T+HOP/SR, HOP/SR); base = sr/SR*2**((n-s.get('p', n))/12)
    r = np.full(len(ts), base) if bend is None else base*2**(np.asarray(bend(ts))/12); e = np.minimum(1, ts/max(att, 1e-4)); e = np.sin(e*np.pi/2)**2 if att > .01 else e
    e = e*np.where(ts > dur, np.exp(-np.maximum(0, ts-dur)/rel*3.2)*np.clip((T-ts)/(rel*.3), 0, 1), 1)
    if damp: e = e*np.exp(-ts/damp)
    if curve is not None: e = e*curve(ts)
    la = lb = 0; xf = 1
    if loop and 'loop' in s: la, lb = s['loop'][0]*sr, s['loop'][1]*sr; xf = min((lb-la)*.4, .4*sr)
    a = (pan+1)*np.pi/4; gl, gr = np.cos(a)*1.414, np.sin(a)*1.414
    if width < 1 and x.shape[1] > 1: mid = x.mean(1, keepdims=True); x = (mid+(x-mid)*width).astype(np.float32)
    p0 = (s['on']+skip)*sr; play(tr.x, x, float(p0), r.astype(np.float64), (e*g).astype(np.float64), gl, gr, HOP, int(round(t*SR)), float(la), float(lb), float(xf), TAB); tr.log.append((t, dur, n))
def db(x): return 10**(x/20)
def vamp(v, rng=30): return db(-(1-max(.02, min(1, v)))*rng*.8)
def arc(notes, T):
    """phrase shape: louder towards the longest/highest point, softer at the ends (dB per note)"""
    if len(notes) < 3: return [0]*len(notes)
    out = []; ph = [[0]]
    for i in range(1, len(notes)):
        gap = notes[i]['b']-(notes[i-1]['b']+notes[i-1]['d'])
        if gap > .4: ph.append([i])
        else: ph[-1].append(i)
    for p in ph:
        k = len(p); w = [max(notes[i]['n'])+2*math.log2(max(.25, notes[i]['d'])) for i in p]; pk = max(range(k), key=lambda j: w[j]+j*.05); 
        for j in range(k): x = j/max(1, pk) if j <= pk else 1-(j-pk)/max(1, k-pk); out.append(-2.6+2.6*math.sin(x*math.pi/2))
    return out

def _rub(ev, i):
    out = {}
    for f in ev[i+1:i+9]:
        if f['b'] <= ev[i]['b']+.01: continue
        for k in ev[i]['n']:
            if k not in out and any(abs(k-n) in (1, 13) for n in f['n']): out[k] = f['b']+.06
    return out
class Player:
    def __init__(s, piece, name): s.P = piece; s.T = piece.T; s.name = name; s.tr = piece.track(name)
    def t(s, b, amt=.006): return s.T(b)+drift(s.name, b, amt)
class Piano(Player):
    """Salamander: natural levels kept, 16 layers; pedal changes just after each written pedal beat"""
    def __init__(s, piece, name='piano', inst='piano', soft=0): super().__init__(piece, name); s.inst = inst; s.soft = soft; s.last = {}
    def play(s, ev, ped=None, vel=0, spread=.012, hum=.006, pan=0, width=1.):
        ped = sorted(ped or []); n = len(_layers(s.inst, 'n'))
        for ei, (e, a) in enumerate(zip(ev, arc(ev, s.T))):
            t0 = s.t(e['b'], hum); end = e['b']+e['d']*(.5 if '.' in e['f'] else .97); nx = [p for p in ped if p > e['b']+.05]
            if ped and nx: end = max(end, nx[0]+.04)
            stop = _rub(ev, ei)  # half-pedal: a note leaves when its semitone neighbour arrives
            for i, g in enumerate(e['g']):
                for k in g: s.hit(k, t0-.075*(len(e['g'])-i), .12, e['v']*.75, pan, width)
            ns = sorted(e['n']); top = ns[-1]
            for i, k in enumerate(ns):
                v = e['v']+vel+a*.02+(.05 if k == top and len(ns) > 1 else -.04 if len(ns) > 1 else 0)+.03*(h01(s.name, e['b'], k)-.5); d = (i-len(ns)+1)*spread*(3 if '~' in e['f'] else .35) if len(ns) > 1 else 0
                s.hit(k, t0+d+.003*(h01(k, e['b'])-.5), s.T(min(end, stop.get(k, 1e9)))-t0-d, v, pan, width)
    def hit(s, k, t, dur, v, pan=0, width=1.):
        v = max(.03, min(.99, v)); L = _layers(s.inst, 'n'); q = pick(s.inst, 'n', k, v); f = v*len(L)-int(v*len(L)); t = max(0, t)
        if s.inst == 'piano': g = 1.9*db((f-.5)*1.6)*db(-s.soft); rl = .16+.25*max(0, (60-k)/40) if k < 89 else 1.5; sound(s.tr, q, k, t, max(.08, dur), g, .001, rl, raw=True, pan=pan, width=width)
        elif s.inst == 'upright': sound(s.tr, q, k, t, max(.08, dur), vamp(v, 26)*db(-s.soft), .002, .22, pan=pan, width=width)
        else: sound(s.tr, q, k, t, max(.08, dur), vamp(v, 20)*db((60-k)*.05), .002, .14, pan=pan, width=width)
        if s.inst == 'piano' and dur < 6 and k < 89:
            r = [z for z in B['piano']['rel']['s'] if z['k'] == str(max(1, min(88, k-20)))]
            if r: sound(s.tr, r[0], 0, t+max(.08, dur), 1, .05*v, raw=True, pan=pan, width=width) if 'p' not in r[0] else None
class Bow(Player):
    """bowed strings, winds, voice: true legato by crossfade with a glide, note swells, dynamics that follow a written curve.
    desks: [(pitch offset of the borrowed sample, delay s, pan, cents, gain dB)] builds a bigger section from different recordings"""
    def __init__(s, piece, name, inst, pan=0., desks=None, att=None, glide=.05, rng=24, breath=0): super().__init__(piece, name); s.inst = inst; s.pan = pan; s.desks = desks or [(0, 0, 0, 0, 0)]; s.att = att; s.glide = glide; s.rng = rng; s.breath = breath; s.fall = .9
    def play(s, ev, art='sus', dyn=None, vel=0, leg=True, swell=3.6, rel=.18, hum=.008, vib=None, port=.13, lead=None):
        """dyn(beat)->dB; '~' portamento, '=' tremolo, '.' short bow, '*' trill"""
        S = B[s.inst]; A = arc(ev, s.T)
        for iv in range(max(len(e['n']) for e in ev) if ev else 0):
            prev = None
            for i, e in enumerate(ev):
                if iv >= len(e['n']): prev = None; continue
                n = sorted(e['n'])[iv]; v = max(.05, min(.99, e['v']+vel)); nxt = ev[i+1] if i+1 < len(ev) and iv < len(ev[i+1]['n']) else None; t0 = s.t(e['b'], hum); joined = nxt is not None and nxt['b']-(e['b']+e['d']) < .02 and '.' not in e['f'] and leg
                d = s.T(e['b']+e['d'])-s.T(e['b']); ld = db(dyn(e['b'])) if dyn else 1; base = vamp(v, s.rng)*db(A[i]*1.2)
                for q, gn in enumerate(e['g']): s._one(gn[0], t0-.085*(len(e['g'])-q), .10, base*.75, v, 'sus', .02, .05, .06, None, None)
                if '.' in e['f'] and ('spic' in S or 'stac' in S): s._one(n, t0, min(d, .5), base*ld*1.15, v, 'spic' if 'spic' in S else 'stac', .001, .12, 0, None, None); prev = None; continue
                a = 'trem' if '=' in e['f'] and 'trem' in S else art; leg_in = prev is not None and leg and prev[1] and '=' not in e['f'] and '>' not in e['f']; long = d > .7
                T0 = t0; b0 = e['b']
                def curve(ts, d=d, b0=b0, long=long, hold=joined, dip=leg_in and not (ev[i-1]['f'] and '-' in ev[i-1]['f'])):
                    x = np.clip(ts/max(d, .05), 0, 1); c = -swell*(np.cos(np.clip(x*1.6, 0, 1)*np.pi)*.5+.5)*(1 if long else .3)-(0 if hold else swell*.8*np.clip((x-.75)/.25, 0, 1)*(1 if long else .2)); c = 10**(c/20)*((1-.3*np.exp(-(ts/.055)**2)) if dip else 1)
                    if dyn: bb = [s.T.inv(T0+z) for z in ts[::20]]; c = c*10**(np.interp(ts, ts[::20], [dyn(z) for z in bb])/20)
                    return c
                iv0 = (prev[0]-n) if prev else 0; sl = '~' in e['f'] and prev is not None
                def bend(ts, iv0=iv0, sl=sl, leg_in=leg_in, d=d, tr='*' in e['f'], up='/' in e['f'], dn='\\' in e['f']):
                    y = np.zeros_like(ts)
                    if up: y -= 1.1*(1-np.clip((ts-.03)/min(.26, d*.5), 0, 1))**1.6
                    if dn: y -= s.fall*np.clip((ts-d*.72)/(d*.3), 0, 1.2)**1.7
                    if sl: g = port; y += iv0*(.5-.5*np.cos(np.pi*np.clip(1-ts/g, 0, 1)))
                    elif leg_in: y += np.clip(iv0, -2, 2)*np.clip(1-ts/s.glide, 0, 1)**1.5
                    if vib: r, dp, dl = vib; y += dp*np.clip((ts-dl)/.5, 0, 1)*np.sin(2*np.pi*(r*ts+.3*np.sin(ts*1.1))+h01(b0)*6)
                    if tr: y += np.where((ts*7.5 % 1) > .5, 1.0, 0)
                    y += .03*np.sin(ts*2.1+h01(b0, 1)*6); return y
                over = .09 if joined else rel; dd = d*(1.0 if joined or '_' in e['f'] else .93)
                if leg_in: s._one(n, t0-(.05 if sl else .02), dd+.03, base, v, a, .07, over, 1, bend, curve)
                else: s._one(n, t0, dd, base, v, a, s.att or .004, over, 0, bend, curve, lead)
                prev = (n, joined)
    def _one(s, n, t, d, g, v, art, att, rel, leg, bend, curve, lead=None):
        for off, dl, pan, ct, gd in s.desks:
            q = pick(s.inst, art, n+off, v, s.name+str(off)); a = q.get('att', 0); at = q['on']
            sk = min(a+.12, .35) if leg == 1 else 0 if not leg else .05; early = 0 if leg else (min(a*.55, .07) if lead is None else lead)
            sound(s.tr, q, n+ct/100, max(0, t+dl-early), d+early, g*db(gd), att, rel, sk, bend, curve, max(-1, min(1, s.pan+pan)), loop=True)
OPEN = {'g': [40, 45, 50, 55, 59, 64], 'b': [28, 33, 38, 43]}
class Pluck(Player):
    """guitars, bass, koto, harp: strings are allocated, a new note on a string stops the old one"""
    def __init__(s, piece, name, inst, pan=0., strings=None, rng=22, tilt=0., rel=.09): super().__init__(piece, name); s.inst = inst; s.pan = pan; s.open = strings or OPEN['g']; s.rng = rng; s.end = {}; s.pos = 3; s.ev = []; s.tilt = tilt; s.rel = rel; s.ham = False; s.per = 's' in B[inst][list(B[inst])[0]]['s'][0]
    def string(s, n, busy=()):
        c = [(i, n-o) for i, o in enumerate(s.open) if 0 <= n-o <= 20 and i not in busy]
        if not c: return max(0, len(s.open)-1)
        i, f = min(c, key=lambda q: abs(q[1]-s.pos)*(1 if q[1] else .35)+(.2*q[1] if q[1] > 12 else 0)); s.pos = s.pos*.7+f*.3; return i
    def add(s, n, t, d, v, st, art='n', bend=None, att=.001, skip=0, damp=None, ring=False, wr=None): s.ev.append([t, d, n, v, st, art, bend, att, skip, damp, ring and n is not None, wr])
    def line(s, ev, art='n', vel=0, ring=False, hum=.006, damp=None, let=0.):
        """'~' slides up from the last note, '-' hammers the next one on; chords are plucked together, ring lets notes sound on"""
        pv = None; ham = False
        for ei, (e, a) in enumerate(zip(ev, arc(ev, s.T))):
            t = s.t(e['b'], hum); d = s.T(e['b']+e['d']+let)-t; busy = []; stop = _rub(ev, ei)
            for q, gn in enumerate(e['g']): st = s.string(gn[0]); s.add(gn[0], t-.07*(len(e['g'])-q), .07, e['v']*.7, st, art)
            for i, n in enumerate(sorted(e['n'])):
                st = s.string(n, busy); busy.append(st); v = e['v']+vel+a*.012+.05*(h01(s.name, e['b'], n)-.5); b = None; sk = 0
                if '~' in e['f'] and pv is not None: iv = max(-5, min(5, pv-n)); b = lambda ts, iv=iv: iv*np.clip(1-ts/.07, 0, 1)
                elif '/' in e['f']: b = lambda ts: -1+np.clip((ts-.06)/.16, 0, 1)**.8
                elif '\\' in e['f']: b = lambda ts: -.95*np.sin(np.clip((ts-.18)/.5, 0, 1)*np.pi)
                elif '*' in e['f']: b = lambda ts: -2+2*np.clip((ts-.02)/.14, 0, 1)**.7
                use = art
                if ham and s.ham and 'ham' in B[s.inst]: use = 'ham'; v -= .06
                elif ham: v -= .12; sk = .012
                s.add(n, t+i*.007, (min(d, s.T(stop[n])-t) if n in stop else d)*(.45 if '.' in e['f'] else 1), v, st, use, b, .004 if ham and use != 'ham' else .001, sk, damp if '.' not in e['f'] else (damp or .25), ring, s.T(e['b']+e['d']) if let > .3 or ring else None)
            pv = e['n'][-1]; ham = '-' in e['f']
    def strum(s, b, d, shape, v=.6, up=False, ms=11, art='n', damp=None, mute=False):
        """shape: one midi note or None per string, low to high"""
        q = [(i, n) for i, n in enumerate(shape) if n is not None]; q = q[::-1] if up else q; t = s.t(b, .005); L = len(q)
        for i, (st, n) in enumerate(q): s.add(n, t+(i-(0 if up else L*.35))*ms/1000*(1-.05*i), s.T(b+d)-t, v*(1-.035*i if up else .9+.02*i)+.04*(h01(b, n)-.5), st, art, None, .001, 0, .055 if mute else damp)
    def finish(s):
        s.ev.sort(key=lambda e: e[0]); nxt = {}; H = sorted((s.T(c['b']), tuple(c['pcs'])) for c in s.P.harm)
        for e in s.ev:
            # a string left ringing is stopped by the hand when the next chord has no room for it
            if e[11] is not None:
                for tb, pcs in H:
                    if tb > e[0]+.12 and tb >= e[11]-.03 and (e[10] or tb < e[0]+e[1]) and int(round(e[2])) % 12 not in pcs and any((int(round(e[2]))+k) % 12 in pcs for k in (1, -1)): e[1] = tb-e[0]+.04; e[10] = False; break
        for e in reversed(s.ev):
            k = e[4]; e.append(nxt.get(k)); nxt[k] = e[0]
        for t, d, n, v, st, art, bend, att, skip, damp, ring, _w, nx in s.ev:
            if nx is not None and (ring or t+d > nx): d = max(.03, nx-t-.004)
            v = max(.03, min(.99, v)); q = pick(s.inst, art, n, v, s.name, st if s.per else None); sound(s.tr, q, n, max(0, t), d, vamp(v, s.rng)*db((n-60)*s.tilt), att, s.rel if not (nx and t+d >= nx-.01) else .02, skip, bend, pan=max(-1, min(1, s.pan+(st-2.5)*.03)), damp=damp)
        s.ev = []

class Hits(Player):
    """unpitched percussion: recordings ordered by loudness are the velocity layers; hands alternate"""
    def __init__(s, piece, name, inst, pan=0., rng=26): super().__init__(piece, name); s.inst = inst; s.pan = pan; s.rng = rng; s.k = 0
    def hit(s, b, art, v=.7, tune=0., d=None, pan=None, hum=.006, early=0.):
        S = sorted(B[s.inst][art]['s'], key=lambda q: q['lv']); s.k += 1; n = len(S); i = v*(n-1)+(s.k % 2-.5)*min(1.6, n*.12); q = S[int(max(0, min(n-1, round(i))))]
        q = {**q, 'p': 60.}; t = s.t(b, hum)-early; dur = min(d if d else q['len']-q['on']-.02, q['len']-q['on']-.02); sound(s.tr, q, 60+tune+(s.k*37 % 5-2)*.06, max(0, t), max(.02, dur-.1), vamp(v, s.rng), .0008, .1, pan=s.pan if pan is None else pan, width=.8)
    def pat(s, b0, art, text, step=.25, v=1., tune=0., pan=None, **k):
        """digits are strength 1-9, '.' rests, 'f' a flam before the beat"""
        i = 0
        for c in text:
            if c in ' |': continue
            if c.isdigit(): s.hit(b0+i*step, art, int(c)/9*v, tune, pan=pan, **k)
            elif c == 'f': s.hit(b0+i*step, art, .8*v, tune, pan=pan, **k); s.hit(b0+i*step, art, .4*v, tune, pan=pan, early=.032)
            i += 1
    def roll(s, b0, b1, art, v0, v1, rate=.125, tune=0., pan=None):
        n = int((b1-b0)/rate)
        for i in range(n): x = i/max(1, n-1); s.hit(b0+i*rate, art, v0+(v1-v0)*x**1.5, tune, pan=pan, hum=.004)
DK = ROOT+'/dl/DrumGizmo.DRSKit/DrumGizmo/DRSKit/Samples/'
class Kit(Player):
    """DRSKit: all microphones of one session, mixed here per drum. room = ambience mics"""
    V = {'k': ('Kdrum_with_contact', {'Kdrum_front': 1.0, 'Kdrum_back': .7, 'OH': .5}), 'k2': ('Kdrum_without_contact', {'Kdrum_front': 1.0, 'Kdrum_back': .6, 'OH': .5}), 's': ('Snare', {'Snare_top': .9, 'Snare_bottom': .45, 'OH': .8}), 'x': ('Snare_rest', {'Snare_top': 1.1, 'OH': .8}), 'S': ('Snare_rim', {'Snare_top': .9, 'Snare_bottom': .4, 'OH': .8}), 'h': ('Hihat_closed', {'Hihat': .9, 'OH': .7}), 'H': ('Hihat_closed_shank', {'Hihat': .9, 'OH': .7}), 'q': ('Hihat_semi_open', {'Hihat': .7, 'OH': .8}), 'o': ('Hihat_open', {'Hihat': .7, 'OH': .8}), 'p': ('Hihat_foot', {'Hihat': 1.0, 'OH': .6}),
         'r': ('Ride_tip', {'Ride': .8, 'OH': .9}), 'R': ('Ride_shank', {'Ride': .7, 'OH': .9}), 'b': ('Ride_shank_bell', {'Ride': .8, 'OH': .8}), 'c': ('Crash_left_shank', {'OH': 1.0}), 'C': ('Crash_right_shank', {'OH': 1.0}), '1': ('Tom1', {'Tom1': 1., 'OH': .7}), '2': ('Tom2', {'Tom2': 1., 'OH': .7}), '3': ('Tom3', {'Tom3': 1., 'OH': .7}),
         'bs': ('Snare_whisker', {'Snare_top': .9, 'OH': 1.}), 'bw': ('Snare_circle_whisker', {'Snare_top': .9, 'OH': 1.}), 'bh': ('Hihat_closed_whisker', {'Hihat': .9, 'OH': .8}), 'br': ('Ride_whisker', {'Ride': .8, 'OH': .9}), 'bc': ('Crash_left_whisker', {'OH': 1.})}
    TRIM = {'k': .7, 'k2': .5, 'c': 1.9, 'C': 2.6, 'x': 2.6, 'S': 2.2, 'p': 1.6, 'H': .7, '1': .6, '2': .4, '3': .45, 'R': .8, 'b': .8, 'bs': 3, 'bw': 8, 'bh': 7, 'br': 10, 'bc': 9}
    _hits = {}; _mix = {}
    def __init__(s, piece, name='kit', room=.5, swing=0., soft=0.): super().__init__(piece, name); s.room = room; s.swing = swing; s.k = collections.Counter(); s.soft = soft; s.open = None; s.recent = collections.defaultdict(list)  # the last strokes of each drum: none of them sounds again at once
    @classmethod
    def hits(c, folder):
        if folder not in c._hits:
            d = {}
            for f in os.listdir(DK+folder):
                q = re.match(r'^(\d+)-'+re.escape(folder)+r'-(.+)\.flac$', f)
                if q: d.setdefault(int(q[1]), {})[q[2]] = DK+folder+'/'+f
            L = []
            for i, mic in d.items():
                x, sr = sf.read(mic.get('OHL') or list(mic.values())[0], dtype='float32', always_2d=True); L.append((float(np.sqrt((x[:sr//4]**2).mean())), i))
            L.sort(); c._hits[folder] = (d, [i for _, i in L], [l for l, _ in L])
        return c._hits[folder]
    def buf(s, voice, i):
        k = (voice, i, s.room)
        if k not in s._mix:
            folder, mix = s.V[voice]; mics = s.hits(folder)[0][i]; out = None
            def add(name, gl, gr):
                nonlocal out
                f = next((p for mn, p in mics.items() if mn.lower().replace('_', '').startswith(name.lower().replace('_', ''))), None)
                if not f: return
                x, sr = sf.read(f, dtype='float32', always_2d=True); x = x[:, 0]
                if sr != SR: x = ss.resample_poly(x, SR, int(sr)).astype(np.float32)
                if out is None: out = np.zeros((len(x)+10, 2), np.float32)
                n = min(len(x), len(out)); out[:n, 0] += x[:n]*gl; out[:n, 1] += x[:n]*gr
            PAN = {'Hihat': -.35, 'Ride': .4, 'Tom1': -.25, 'Tom2': .15, 'Tom3': .45, 'Snare_top': -.05, 'Snare_bottom': -.05}
            for mc, g in mix.items():
                if mc == 'OH': add('OHL', g, g*.08); add('OHR', g*.08, g)
                else: a = (PAN.get(mc, 0)+1)*np.pi/4; add(mc, g*np.cos(a)*1.41, g*np.sin(a)*1.41)
            add('AmbL', s.room, 0); add('AmbR', 0, s.room)
            # stop where the drum has sunk into the hiss of the microphones
            w = 1024; q = len(out)//w; e = np.sqrt((eq(out, [('hp', 1500, 0, .7)] if voice in 'hHpqorRbcCbhbrbc' else [])[:q*w].reshape(q, -1)**2).mean(1)); fl = np.percentile(e, 12)*1.9; z = np.where(e > max(fl, e.max()*.0012))[0]; end = min(len(out), (z[-1]+2)*w) if len(z) else len(out); out = out[:end].copy(); fd = min(end//2, int(.25*SR)); out[-fd:] *= (np.linspace(1, 0, fd)**2)[:, None]; s._mix[k] = out
        return s._mix[k]
    def hit(s, b, voice, v=.7, hum=.0035, late=0., choke=None):
        folder = s.V[voice][0]; d, order, lv = s.hits(folder); n = len(order); s.k[voice] += 1; u = .3+.7*v if folder.startswith(('Hihat', 'Ride', 'Crash')) else .12+.88*v; j = u*(n-1)+[-.6, .5, 0, -.3, .7][s.k[voice] % 5]*min(1.5, n*.08); near_ = [q for q in sorted(range(n), key=lambda q: abs(q-j))[:7] if order[q] not in s.recent[voice]][:4] or [int(max(0, min(n-1, round(j))))]; i = order[near_[int(h01(s.name, voice, b)*len(near_))]]; s.recent[voice] = (s.recent[voice]+[i])[-min(3, n-1):] if n > 1 else []; x = s.buf(voice, i)
        t = s.t(b, hum)+late; q = {'on': 0., 'p': 60., 'lv': 1.}; want = vamp(v, 21); g = want*lv[n-1]*s.TRIM.get(voice, 1)/max(lv[order.index(i)], 1e-5)*6
        N = len(x)/SR-.02; dur = min(N, choke if choke else N); m0 = int(max(0, t)*SR); y = x[:int((dur)*SR)]*g
        if choke: w = min(len(y), int(.05*SR)); y = y.copy(); y[-w:] *= np.linspace(1, 0, w)[:, None]
        e = min(len(s.tr.x), m0+len(y)); s.tr.x[m0:e] += y[:e-m0]; s.tr.log.append((t, dur, voice))
    def bar(s, b0, pats, step=.25, v=1., late=None):
        """pats: {'k': '9...|....', ...}; hats close open hats; swing delays every second step"""
        late = late or {'s': .004, 'S': .004, 'x': .003}; hats = sorted([b0+i*step for vc in 'hHpqo' if vc in pats for i, c in enumerate(pats[vc].replace(' ', '').replace('|', '')) if c != '.'])
        for vc, p in pats.items():
            p = p.replace(' ', '').replace('|', '')
            for i, c in enumerate(p):
                if c == '.': continue
                b = b0+i*step+(s.swing*step if i % 2 else 0); vv = (int(c)/9 if c.isdigit() else .85)*v; ch = None
                if vc in 'oq': nx = [h for h in hats if h > b0+i*step+.01]; ch = s.T(nx[0])-s.T(b) if nx else None
                if c == 'f': s.hit(b-.055, vc, vv*.45)
                s.hit(b, vc, vv, late=late.get(vc, 0), choke=ch)
    def fill(s, b0, seq, step=.25, v0=.6, v1=.95):
        """'s s 1 1 2 2 3 3' one token per step, '-' rests"""
        q = seq.split(); n = len(q)
        for i, c in enumerate(q):
            if c != '-':
                for vc in c.split('+'): s.hit(b0+i*step, vc, v0+(v1-v0)*i/max(1, n-1)-(.08 if i % 2 else 0))

PERC = ('kit', 'taiko', 'hand', 'impact', 'orch', 'bd')
def peaks(x, ceil, clip):
    """each player keeps his own peaks in hand: drums by rounding the top few dB of the stroke, the rest by a fast gain dip"""
    c = db(ceil)
    if np.abs(x).max() <= c*.9: return x
    if not clip: return (x*limit(x/c*db(-3.2))[:, None]).astype(np.float32)
    k = c*.56; a = np.abs(x); return np.where(a > k, np.sign(x)*(k+(c-k)*np.tanh((a-k)/(c-k))), x).astype(np.float32)
STEMS = ('bed', 'rhythm', 'lead', 'high')
_IR = {}
def room_ir(name):
    if name not in _IR: _IR[name] = {'hall': lambda: ir((2.9, 2.5, 2.0, 1.0), 1.25, .026, 3), 'warm': lambda: ir((2.0, 1.8, 1.35, .7), .9, .018, 5), 'room': lambda: ir((.6, .55, .5, .4), .32, .004, 7, early=1.6, build=.004), 'cathedral': lambda: ir((4.8, 4.4, 3.2, 1.4), 1.6, .04, 9, early=.5), 'plate': lambda: ir((1.5, 1.7, 1.8, 1.3), .3, .008, 11, early=.2, build=.003)}[name]()
    return _IR[name]
class Piece:
    def __init__(p, id, title, tempo, beats, tail=5., ferm=None, bar=4): p.id = id; p.title = title; p.T = Time(tempo, beats, ferm); p.beats = beats; p.bar = bar; p.secs = p.T(beats)+tail; p.tracks = {}; p.mixes = {}; p.harm = []; p.cues = {}; p.loop = None; p.gate = []; p.fade = .4
    def track(p, name): return p.tracks.setdefault(name, Track(p.secs))
    def mix(p, name, stem='bed', lv=-22, pan=0., eq=None, comp=None, sat=None, send=-14, verb='hall', room=None, wid=1., fn=None, auto=None): p.mixes[name] = dict(stem=stem, lv=lv, pan=pan, eq=eq, comp=comp, sat=sat, send=send, verb=verb, room=room, wid=wid, fn=fn, auto=auto)
    def render(p, target=-18., master=(), glue=(-17, 1.8), only=None, until=None):
        N = len(next(iter(p.tracks.values())).x); st = {k: np.zeros((N, 2), np.float32) for k in STEMS}; wet = {}; rep = {}
        for name in list(p.tracks):
            tr = p.tracks.pop(name); c = p.mixes[name]; x = tr.x
            if only and name not in only: continue
            if c['fn']: x = c['fn'](x)
            x = eq(x, c['eq']) if c['eq'] else x
            if c['comp']: th, *r = c['comp']; q = lufs(x); x = comp(x*db(-20-q) if q > -90 else x, th, *r)
            if c['sat']: q = lufs(x); x = sat(x*db(-18-q), c['sat'])
            if c['wid'] != 1: mid = x.mean(1, keepdims=True); x = mid+(x-mid)*c['wid']
            if c['pan']: a = (c['pan']+1)*np.pi/4; x = x*np.array([np.cos(a), np.sin(a)], np.float32)*1.414
            q = lufs(x); g = db(c['lv']-q) if q > -90 else 0; x = (x*g).astype(np.float32)
            if q > -90: x = peaks(x, c['lv']+(17 if name in PERC else 15), name in PERC)
            if c['auto']: tb = np.arange(0, N, 480)/SR; x *= np.interp(np.arange(N), np.arange(0, N, 480), [db(c['auto'](p.T.inv(t))) for t in tb]).astype(np.float32)[:, None]
            rep[name] = dict(stem=c['stem'], lufs=c['lv'], peak=round(20*math.log10(np.abs(x).max()+1e-9), 1), notes=len(tr.log)); st[c['stem']] += x
            for v, s in ((c['verb'], c['send']), ('room', c['room'])):
                if v and s is not None: wet.setdefault((v, c['stem']), np.zeros((N, 2), np.float32)); wet[v, c['stem']] += x*db(s)
            tr.x = None; del x
        for (v, k), w in wet.items(): st[k] += conv(eq(w, [('hp', 140, 0, .7), ('pk', 350, -2, .8)]), room_ir(v))
        wet.clear(); base = [('hp', 28, 0, .7)]+list(master)
        for k in st: st[k] = eq(st[k], base)
        mx = sum(st.values()); q = lufs(mx); g0 = db(target-q); gc = comp(mx*g0, glue[0], glue[1], .03, .25, gain_only=True).astype(np.float32); g1 = db(target-lufs(mx*(g0*gc)[:, None])); gl = limit(mx*(g0*g1*gc)[:, None]).astype(np.float32); G = (g0*g1*gc*gl)[:, None].astype(np.float32); e = np.sqrt(ss.oaconvolve((mx*G).mean(1)**2, np.ones(4800)/4800, 'same').clip(0)); N = min(N, int(np.where(e > db(-66))[0][-1]+.3*SR)) if not p.gate else N; mx = mx[:N].copy(); G = G[:N]
        for k in st: st[k] = st[k][:N].copy()
        for a, b in p.gate: a, b = p.T(a), p.T(b); tt = np.arange(N)/SR; G *= np.interp(tt, [a, a+.09, b-.012, b], [1, 0, 0, 1])[:, None].astype(np.float32)
        f = int(p.fade*SR); G[-f:] *= np.linspace(1, 0, f)[:, None].astype(np.float32)
        for k in st: st[k] *= G
        mx *= G; p.report = dict(tracks=rep, lufs=round(lufs(mx), 2), peak=round(20*math.log10(np.abs(mx).max()), 2), glue_max=round(20*math.log10(gc.min()), 1), limit_max=round(20*math.log10(gl.min()), 1), limited_ms=int((gl < .98).sum()/SR*1000)); return mx, st
    def save(p, mx, st=None, out=None):
        out = out or ROOT+'/out'; os.makedirs(out, exist_ok=True); sf.write(f'{out}/{p.id}.wav', mx, SR, subtype='PCM_24')
        if st:
            for k, v in st.items():
                if np.abs(v).max() > 1e-5: sf.write(f'{out}/{p.id}.{k}.wav', v, SR, subtype='PCM_24')
        meta = dict(id=p.id, title=p.title, secs=len(mx)/SR, bars=[round(p.T(b), 4) for b in np.arange(0, p.beats+.01, p.bar)], beats=[round(p.T(b), 4) for b in range(int(p.beats)+1)], harmony=[[round(p.T(c['b']), 3), c['name'], c['pcs']] for c in p.harm], cues={k: ([round(p.T(x), 4) for x in v] if isinstance(v, (list, tuple)) else round(p.T(v), 4)) for k, v in p.cues.items()}, loop=[round(p.T(x), 4) for x in p.loop] if p.loop else None, report=p.report); json.dump(meta, open(f'{out}/{p.id}.json', 'w')); return meta
