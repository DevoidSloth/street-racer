"""SLIP ANGLE (REDLINE) — second trailer cue. 174, E minor, cut to a fixed grid: 30 bars, the last hit at 40.000 s.
The theme's leap (E, up a fifth, lean on C, back) is the riff from the first stroke; the whole tune arrives on lead guitar in the second drop and a tone and an octave higher in the last run."""
import sys
from parts import *
import engine
engine.Player.t = lambda s, b, amt=.006: s.T(b)+drift(s.name, b, min(amt, .004)*.35)  # tight: this one is edited to the frame
E1, FS, G1_, A1, B1, C2, D2 = 40, 42, 43, 45, 47, 48, 50
# the riff, two bars: (offset, length, root); between the accents the low string is muted
RA = [[(0, .9, 0), (1.5, .9, 7), (2.5, .45, 8), (3, .7, 7)], [(0, .9, 5), (1.5, .9, 3), (2.5, .45, 2), (3, .45, 3), (3.5, .45, 5)]]
MU = [[1, 1.25, 3.75], [1, 1.25]]
HOOK = "E4:1 B4:2 C5:.5 B4:.5 | A4:2.5 F#4:.5 G4:.5 A4:.5 | F#4:1 D5:2 E5:.5 D5:.5 | B4:3 G4:.5 B4:.5 | E4:1 G5:2 F#5:.5 E5:.5 | F#5:1.5 E5:.5 D5:1 A4:1 | C5:1 E5:1 G5:1.5 F#5:.5 | A5:1.5 G5:.5 F#5:1 D#5:1 |"
HC = "Em D/F# G Em C D C B"
LAST = "E5:1 B5:2 C6:.5 B5:.5 | A5:1.5 G5:.5 F#5:.5 G5:.5 A5:1 | F#5:1 D6:2 E6:.5 D6:.5 | B5:.5 C6:.5 D6:.5 E6:.5 G6:1 F#6:.5 E6:.5 | C6:.5 E6:.5 G6:1.5 F#6:.5 E6:1 | F#6:1.5 E6:.5 D#6:1 B5:1 |"; LC = "Em D G Em C B"
# break patterns, sixteenths
BK = [{'k': '9... .... ..9. ....', 's': '.... 9..2 .2.. 9...', 'h': '8.5. 8.5. 8.5. 8.5.'}, {'k': '9.7. .... ..9. .7..', 's': '.... 9..3 .3.. 9..4', 'h': '8.5. 8.5. 8.5. 8.5.'}, {'k': '9... ..7. .99. ....', 's': '.... 9... 3..2 9.3.', 'h': '8.5. 8.5. 8.5. 8.5.'}]
BIG = [{'k': '9.9. .... ..9. ..7.', 's': '.... 9..3 .3.. 9..3', 'R': '9.6. 9.6. 9.6. 9.6.'}, {'k': '9..9 ..9. .99. ....', 's': '.... 9..3 .4.3 9...', 'R': '9.6. 9.6. 9.6. 9.6.'}, {'k': '9.9. ..9. ..9. .9..', 's': '..3. 9..3 .3.. 9.4.', 'R': '9.6. 9.6. 9.6. 9.6.'}]
def build():
    p = Piece('trailer2', 'Slip Angle (Redline)', [(0, 174), (999, 174)], 116, tail=4.2); P = orchestra(p); kit = Kit(p, 'kit', .55); bs = Pluck(p, 'bass', 'ebass', strings=OPEN['b'], rng=10, rel=.04); rh = Pluck(p, 'rhy', 'egtr', rng=8, rel=.05); pm = Pluck(p, 'mute', 'egtr', rng=8, rel=.03); ld = Pluck(p, 'lead', 'stratb', rng=10, rel=.12); vn = Bow(p, 'violin', 'violin', -.05); hn = Bow(p, 'horn', 'horn', .25); tb = Bow(p, 'bone', 'trombone', .35); tp = Bow(p, 'trumpet', 'trumpet', -.2)
    tk = Hits(p, 'taiko', 'taiko'); im = Hits(p, 'impact', 'taiko'); oc = Hits(p, 'orch', 'orch')
    def pw(r): return [r, r+7, r+12] if r < 45 else [None, r, r+7, r+12]
    def riff(b0, i, base=0, v=.95, bass=True, tr=0):
        for o, d, r in RA[i % 2]:
            n = E1+r+base+tr; rh.strum(b0+o, d*.95, pw(n), v, ms=4)
        for o in MU[i % 2]: pm.line([dict(b=b0+o, d=.2, n=[E1+base+tr, E1+7+base+tr], v=.8*v, f='', g=[])], 'mute')
        if bass:
            ev = [dict(b=b0+o, d=d, n=[28+r+base+tr], v=.86, f='', g=[]) for o, d, r in RA[i % 2]]+[dict(b=b0+o, d=.22, n=[28+base+tr], v=.7, f='.', g=[]) for o in MU[i % 2]]; bs.line(sorted(ev, key=lambda e: e['b']))
    def slam(b, r, v=1., d=1., brass=True, third_=3):
        kit.hit(b, 'k', 1.); kit.hit(b, 's', .85); kit.hit(b, 'c', v); kit.hit(b, 'C', v); im.hit(b, 'odaiko', v); oc.hit(b, 'bd', v); oc.hit(b, 'clash', .8*v); rh.strum(b, d, pw(E1+r), .97, ms=4); bs.line([dict(b=b, d=d, n=[28+r], v=.95, f='', g=[])])
        q = lambda x, n: x.play([dict(b=b, d=min(d, .5), n=[n], v=.95, f='', g=[])], 'stac' if x in (hn, tb, tp) else 'spic')
        if brass: q(hn, 52+r); q(tb, 40+r); q(tp, 59+r+(0)); q(P['vl'], 76+r); q(P['vl2'], 71+r); q(P['va'], 64+r); q(P['vc'], 40+r); q(P['cb'], 28+r)
    def stabs(h, offs, v=.85, brass=True):
        for c in h:
            V = voice([c], 3, 55, 72)[0]
            for o, d in offs:
                if o >= c['d']: continue
                e = lambda n: [dict(b=c['b']+o, d=d, n=[n], v=v, f='.', g=[])]
                if brass: tp.play(e(V[2]), 'stac'); hn.play(e(V[1]-12 if V[1] > 62 else V[1]), 'stac'); tb.play(e(40+((c['bass']-40) % 12)), 'stac')
                P['vl'].play(e(V[2]+12), 'spic'); P['vl2'].play(e(V[1]+12), 'spic'); P['va'].play(e(V[0]), 'spic'); P['vc'].play(e(36+((c['bass']-36) % 12)), 'spic')
    def drums(b0, bars, pats, v, fills, crash=2):
        for i in range(bars):
            P_ = pats[i % len(pats)]; f = fills.get(i)
            if f: n = len(f.split()); cut = 16-n; P_ = {a: x.replace(' ', '')[:cut]+'.'*n for a, x in P_.items()}; kit.fill(b0+i*4+cut*.25, f, .25, .72*v, .98*v)
            kit.bar(b0+i*4, P_, v=v, late={})
            if crash and i % crash == 0: kit.hit(b0+i*4, 'c' if i % 4 == 0 else 'C', .92*v)
    # 1-2: everything on the first sample. The riff is the tune's leap: E, B, C, B
    h = chords("Em:4 Am:1.5 G:1 F#5:.5 G:.5 A5:.5", 0); p.harm += h; slam(0, 0); riff(0, 0); riff(4, 1)
    for i, k in enumerate(('9... .99. ..9. 9...', '9... .99. ..9. 9.9.')): kit.bar(i*4, {'k': k, 's': '.... 9..3 ..9. 9...' if i == 0 else '.... 9..3 .3', 'q': '9.7. 9.7. 9.7. 9.7.' if i == 0 else '9.7. 9.7. ..'}, late={})
    kit.fill(6.5, 's s 1 1 2 s', .25, .8, 1.); [kit.hit(b, 'C', .75) for b in (2.5, 4)]; tk.pat(0, 'odaiko', '9.....9...9.9...9.....9...9.9.9.', v=.9)
    # 3-8: first drop. Break beat, rolling bass, the riff turns under C and D; stop dead on the last beat
    h = chords("Em Em C D Em B:3", 8); p.harm += h; drums(8, 5, BK, .94, {1: '1 1 3 3', 3: 's s 1 1 2 3 3 k'}); slam(8, 0, 1., .4)
    riff(8, 0); riff(12, 1); riff(24, 0)
    for b0, r in ((16, 8), (20, 10)):
        for o, d in ((0, .9), (1.5, .4), (2, .4), (3, .45), (3.5, .45)): rh.strum(b0+o, d, pw(E1+r-(12 if r > 9 and False else 0)), .92, ms=4)
        for o in (1, 1.25, 2.5, 2.75): pm.line([dict(b=b0+o, d=.2, n=[E1+r, E1+r+7], v=.75, f='', g=[])], 'mute')
        q = [0, 0, 12, 0, 0, 12, 0, 7]; bs.line([dict(b=b0+j*.5, d=.46, n=[28+r-(12 if r > 11 else 0)+(x if r < 9 or x < 12 else 0)], v=.74+(.12 if j in (0, 3) else 0), f='', g=[]) for j, x in enumerate(q)])
    P['vc'].play(ost(chords("Em Em C D Em", 8), '0 0 1 0 0 1 0 1', .25, 45, .7)); P['va'].play(ost(chords("Em Em C D Em", 8), '0 1 2 1', .25, 57, .6)); stabs(chords("Em Em C D Em", 8), [(1.5, .3), (3.5, .3)], .85)
    for o in (0, .75, 1.5): kit.hit(28+o, 'k', 1.); kit.hit(28+o, 'c' if o != .75 else 'C', .95, choke=.2); rh.strum(28+o, .5, pw(B1), .97, ms=4); bs.line([dict(b=28+o, d=.5, n=[35], v=.92, f='', g=[])]); im.hit(28+o, 'odaiko', .9); stabs(chords("B:3", 28), [(o, .3)], .9)
    kit.fill(30, 's s 2 3', .25, .85, 1.)
    # 9-12: four slams, E, F sharp, G, A; between them the drums run faster every time
    p.harm += chords("Em F#m G Am", 32)
    RUN = ['. . s . 1 1 . 2 2 . 3 3', '. s 1 1 . s 2 2 . 3 3 3', 's s 1 1 s s 2 2 s 3 3 3', 's s s s 1 1 1 1 2 2 3 3']; TKP = ['....6..6..6.6.66', '....6.66.6.66.66', '....6666.6666666', '....666666667889']
    for i, r in enumerate((0, 2, 3, 5)):
        b = 32+i*4; slam(b, r, 1., .95); f = RUN[i].replace('.', '-').split()
        for j, c in enumerate(f): kit.hit(b+1+j*.25, c, .62+.03*j+.03*i) if c != '-' else None
        tk.pat(b, 'mid', TKP[i], v=.8+.06*i, tune=-2.4+r, pan=.3); [kit.hit(b+q, 'k', .8) for q in (2, 3)]; c = chords(['Em', 'F#m', 'G', 'Am'][i], b); P['vl2'].play([{**e, 'b': e['b']} for e in ost(c, '0 1 2 1', .25, 64+r, .62+.06*i) if e['b'] >= b+1]); P['vc'].play([e for e in ost(c, '0', .25, 40+r, .62+.06*i) if e['b'] >= b+1])
    # 13-14: the floor goes. One slow pulse and a held note, then the run at the wall; cut dead on four
    p.harm += chords("B:4 B7:3", 48); im.hit(48, 'odaiko', .75); kit.hit(48, 'k', .75); kit.hit(50, 'x', .8); im.hit(51, 'odaiko', .4); vn.play(mel("B5:4/_ |", 48, vel=.62), dyn=hairpin((48, -2), (52, 2))); P['vl'].play(mel("F#5:4_ |", 48, vel=.45), dyn=hairpin((48, -8), (52, 0)))
    t, x = 52., 0
    while t < 54.97: d = .5 if t < 53 else .25 if t < 54 else .125; kit.hit(t, 's', .42+.18*(t-52)); (kit.hit(t, '3' if int(t*4) % 2 else '2', .4+.17*(t-52)) if t*4 % 1 == 0 else None); t += d
    tk.roll(52, 54.95, 'mid', .3, 1., .25, tune=-2.4); im.roll(53, 54.95, 'odaiko', .4, 1., .5); q = "B5:.75= D#6:.75= F#6:.75= A6:.7= r:1.05 |"; P['vl'].play(mel(q, 52, vel=.8), dyn=hairpin((52, -3), (55, 6)), rel=.03); P['vl2'].play(mel("F#5:.75= A5:.75= B5:.75= D#6:.7= r:1.05 |", 52, vel=.75), dyn=hairpin((52, -4), (55, 5)), rel=.03); P['vc'].play(ost(chords("B:3", 52), '0', .25, 47, .8), dyn=hairpin((52, -5), (55, 4))); P['va'].play(ost(chords("B:3", 52), '0 1', .25, 59, .75), dyn=hairpin((52, -5), (55, 4))); kit.hit(54, 'q', .5)
    # 15-22: second drop. The tune on lead guitar, violins an octave above, brass off the beat, a fill every second bar
    def full(b0, hs, tune, n, tr, v, fills, octv, offs, crash):
        h = up(chords(hs, b0), tr) if tr else chords(hs, b0); p.harm += h; mm = mel(tune, b0, vel=.82, tr=tr); drums(b0, n, BIG, v, fills, 1); [kit.hit(b0+j, 'C' if j % 2 else 'c', (.62 if j % 4 else .9)*v) for j in range(n*4) if j % 4] if crash else None
        low_ = [{**e, 'n': [x+(0 if octv else 12) for x in e['n']]} for e in mm]
        at = lambda b: next((c for c in h if c['b'] <= b < c['b']+c['d']), h[-1]); low_ = [e if e['n'][0] <= 88 else {**e, 'n': [next(x for x in range(min(88, e['n'][0]-3), 60, -1) if x % 12 in at(e['b'])['pcs'])]} for e in low_]; ld.line(low_, let=.04)  # past the last fret the guitar takes the harmony under the violins; P['vl'].play([{**e, 'f': ''} for e in shift(mm, 0, 0 if octv else 12)]); vn.play([{**e, 'f': ''} for e in shift(mm, 0, 0 if octv else 12)], vel=-.05)
        for i, c in enumerate(h):
            r = (c['bass']-4) % 12; g = E1+r if r < 9 else E1+r; 
            for o, d in ((0, .95), (1, .4), (1.5, .9), (2.5, .4), (3, .45), (3.5, .45)): rh.strum(c['b']+o, d*.95, pw(g), .95 if o in (0, 1.5, 3) else .85, ms=4, up=o in (2.5, 3.5))
            b_ = 28+r; bs.line([dict(b=c['b']+j*.5, d=.46, n=[b_+x if b_+x < 52 else b_], v=.8+(.12 if j in (0, 3, 6) else 0), f='', g=[]) for j, x in enumerate((0, 0, 12, 0, 0, 12, 0, 7))])
        P['vl2'].play(ost(h, '0 1 2 3 2 1 2 1', .25, 64, .74)); P['va'].play(ost(h, '0 1 0 2', .25, 57, .7)); P['vc'].play(ost(h, '0 0 1 0', .25, 45, .74)); strings(p, h, .7, None, 50, 71, parts=('cb',))
        for c in h:
            V = voice([c], 3, 57, 72)[0]
            for o in offs: tp.play([dict(b=c['b']+o, d=.3, n=[V[2]], v=.85, f='.', g=[])], 'stac'); hn.play([dict(b=c['b']+o, d=.3, n=[V[0]-(12 if V[0] > 59 else 0)], v=.85, f='.', g=[])], 'stac'); tb.play([dict(b=c['b']+o, d=.3, n=[40+((c['bass']-40) % 12)], v=.88, f='.', g=[])], 'stac')
        for i in range(n): tk.pat(b0+i*4, 'odaiko', '9..9..9.9..9..9.' if not crash else '9..9..9.9..9.99.', v=.95); tk.pat(b0+i*4, 'mid', '..6..66...6..66.' if not crash else '6.66.6666.66.666', v=.85, tune=-2.4+tr, pan=.3)
    slam(56, 0, 1., .4); full(56, HC, HOOK, 8, 0, 1., {1: 's s 1 2', 3: 's 1 s 1 2 2 3 3', 5: '1 1 2 s 3 s', 7: 's s s s 1 1 2 2 3 3 s s'}, False, (.5, 2.5), False)
    # 23: one low hit, alone
    p.harm += chords("E5", 88); im.hit(88, 'odaiko', 1.); oc.hit(88, 'bd', 1.); kit.hit(88, 'k', 1.); bs.line([dict(b=88, d=2.5, n=[28], v=.9, f='', g=[])])
    # 24-29: a tone and an octave higher, cymbals on every beat, sixteenths everywhere
    slam(92, 2, 1., .4); full(92, LC, LAST, 6, 2, 1.06, {1: 's 1 s 2', 3: 's s 1 1 2 2 3 3', 4: 's 1 2 3', 5: 's s s s s 1 1 1 2 2 2 3 3 3 s s'}, True, (.5, 1.5, 2.5, 3.5), True)
    # 30: the title
    p.harm += chords("F#5:10", 116); slam(116, 2, 1., 8); tk.hit(116, 'odaiko', 1.); [x.play([dict(b=116, d=3, n=[n], v=.8, f='_', g=[])], 'sus', dyn=hairpin((116, 2), (119, -14)), rel=.5) for x, n in ((P['vl'], 78), (P['vl2'], 73), (P['va'], 66), (P['vc'], 42), (tb, 42), (hn, 54))]; ld.line([dict(b=116, d=9.5, n=[78], v=.95, f='/', g=[])])
    finish(bs, rh, pm, ld); p.fade = .8; return p
SEC = [('opening riff', 0, 8), ('first drop', 8, 31), ('stop', 31, 32), ('slam 1', 32, 36), ('slam 2', 36, 40), ('slam 3', 40, 44), ('slam 4', 44, 48), ('fake-out', 48, 52), ('roll', 52, 55), ('silence', 55, 56), ('second drop', 56, 88), ('engine alone', 88, 92), ('last run', 92, 116), ('final hit', 116, 126.15)]
RIDE = [(0, 3.2), (7.9, 3), (8, 4.5), (12, 3), (20, 2), (31, 2.4), (32, 3.4), (36, 3.4), (47.9, 3.8), (48, 2), (52, 1), (55, 2.5), (56, 1.6), (88, 1.8), (88.1, 3), (92, 2.2), (115.7, 2.2), (115.76, -9), (115.992, -9), (116, 6), (118, 5.5), (127, 5)]
HITS = [0, 8, 28, 28.75, 29.5, 32, 36, 40, 44, 48, 56, 64, 72, 80, 88, 92, 100, 108, 116]
def mixit(p):
    from qc import clash
    log = {k: t.log for k, t in p.tracks.items()}; bad = clash(log, ('kit', 'taiko', 'impact', 'orch', 'violin', 'mute'), .16)[0]; H = sorted((p.T(c['b']), c['name'], c['pcs']) for c in p.harm); out = []
    for z in bad:
        h = [q for q in H if q[0] <= z[0]+.05][-1]; w = [n for n in z[2:4] if n % 12 not in h[2]]
        if w: out.append((int(z[0]*174/240)+1, h[1], z[4], z[5], z[2], z[3], z[1]))
    print('foreign semitone rubs', len(out), out[:14]); print('strokes per second', round(sum(len(t) for t in log.values())/43.5, 1))
    W = 'warm'; mix_band(p, st={'bone': 'high'}, verb=W)
    p.mix('kit', 'rhythm', -14.8, eq=[('hp', 34, 0, .7), ('pk', 62, 3, 1), ('pk', 300, -4, .8), ('pk', 6500, 3, .8), ('hs', 10000, 3.5, .7)], comp=(-18, 4, .012, .08, 4, .6), sat=2., send=-24, verb='plate', room=-15)
    p.mix('bass', 'rhythm', -20, eq=[('hp', 36, 0, .7), ('pk', 75, 2, .9), ('pk', 260, -4, .8), ('pk', 1200, 2, .8)], fn=bassamp, comp=(-20, 4, .006, .08), send=None)
    p.mix('rhy', 'bed', -19.5, fn=double(30, (1, -1, 1)), eq=[('hp', 90, 0, .7), ('pk', 260, -3, .8), ('pk', 1300, 1.5, .8), ('pk', 3000, -2, .9), ('hs', 6000, 1, .7)], send=-24, verb='plate', room=-18); p.mix('mute', 'bed', -21, fn=double(26, (2, -2, 1)), eq=[('hp', 85, 0, .7), ('pk', 300, -2, 1)], send=-26, room=-18)
    p.mix('lead', 'lead', -18.5, pan=.04, fn=leadamp(28, 60/174*750, .2), eq=[('hp', 250, 0, .7), ('pk', 1500, 2, .8), ('pk', 3200, -2, 1)], send=-14, verb='plate'); p.mix('violin', 'lead', -23, eq=[('hp', 250, 0, .7), ('hs', 7000, 2, .7)], send=-10, verb=W); mix_orch(p, {'vl': 'lead', 'vl2': 'high', 'va': 'high', 'vc': 'high', 'cb': 'bed'}, -22, -12, W)
    for k, l in (('trumpet', -23), ('horn', -24), ('bone', -23)): p.mix(k, 'high', l, eq=[('hp', 110, 0, .7), ('pk', 1800, 2, .8)], send=-12, verb=W)
    p.mix('taiko', 'rhythm', -22, eq=[('hp', 42, 0, .8), ('pk', 85, 2, .9), ('pk', 350, -4, .8), ('hs', 5000, 2, .7)], comp=(-16, 2.5, .012, .1), send=-17, verb=W, room=-14); p.mix('impact', 'high', -25, eq=[('hp', 34, 0, .7), ('pk', 60, 2, .9)], send=-10, verb=W); p.mix('orch', 'high', -26, send=-10, verb=W)
    for k, e in EARLY.items(): t_ = p.tracks[k]; j = int(e*SR); t_.x[:-j] = t_.x[j:].copy()
    raw = p.render(target=-18, glue=(-6, 1.05), master=[('pk', 210, -2, .8), ('pk', 2900, -2, .9), ('hs', 10000, 1.5, .7)])[0]
    # final stage: section ride, glue, rounded peaks, limiter; then the holes are cut
    n = int(43.5*SR); lag = int(LAG*SR); x = np.zeros((n, 2), np.float32); m_ = raw[lag:lag+n]; x[:len(m_)] = m_; tt = np.arange(n)/SR; x *= np.interp(tt, [p.T(b) for b, _ in RIDE], [db(g) for _, g in RIDE])[:, None].astype(np.float32); x = x*db(-14-lufs(x)); x *= engine.comp(x, -12, 2.2, .02, .12, gain_only=True)[:, None].astype(np.float32); c = db(-1.6)
    def holes(y):
        g = np.ones(n, np.float32)
        for a, b in ((31, 32), (55, 56)): i, j = int(round(p.T(a)*SR)), int(round(p.T(b)*SR)); f = int(.012*SR); g[i-f:i] = np.linspace(1, 0, f); g[i:j] = 0
        f = int(.9*SR); g[-f:] *= np.linspace(1, 0, f)**1.5; return y*g[:, None]
    x = holes(x); g = 1.
    for _ in range(5):
        y = x*g; k = c*.6; a = np.abs(y); y = np.where(a > k, np.sign(y)*(k+(c-k)*np.tanh((a-k)/(c-k))), y).astype(np.float32); y = y*limit(y, ceil=-1.6)[:, None]; g *= db(-12-lufs(y))
    y = holes(y).astype(np.float32); out = ROOT+'/out/trailer2'; sf.write(out+'.wav', y, SR, subtype='PCM_24'); t = lambda b: round(b*60/174, 6)
    json.dump(dict(title=p.title, file='trailer2', duration=n/SR, tempo=[dict(beat=0, bpm=174.0)], sections=[dict(name=a, start=t(b), end=min(t(z), n/SR)) for a, b, z in SEC], cues=dict(riff=0., drop=t(8), stop=t(31), slam1=t(32), slam2=t(36), slam3=t(40), slam4=t(44), fakeout=t(48), roll=t(52), silence=t(55), drop2=t(56), engine=t(88), last_run=t(92), hit=t(116), end=n/SR), hits=[t(b) for b in HITS], silence=[t(55), t(56)], silences=[[t(31), t(32)], [t(55), t(56)]], bars=[dict(bar=i+1, beat=i*4, time=t(i*4)) for i in range(30)], beats=[dict(beat=b, time=t(b)) for b in range(127)], end=n/SR), open(out+'.cues.json', 'w'), indent=1); return y
LAG = 0.
EARLY = dict(rhy=.007, mute=.006, bass=.0085, taiko=.0075, impact=.007, orch=.006, vl=.007, vl2=.012, va=.012, vc=.012, cb=.012, trumpet=.0085, bone=.009, horn=.012)  # how late each player's sound speaks after his stroke, measured on the bar lines
if __name__ == '__main__': y = mixit(build()); print('lufs', lufs(y), 'peak', 20*np.log10(np.abs(y).max()), {a: round(lufs(y[int(b*60/174*SR):int(min(43.5, z*60/174)*SR)], False), 1) for a, b, z in SEC if a not in ('stop', 'silence')})
