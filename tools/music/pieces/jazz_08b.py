"""THIRD-FLOOR WINDOW (Shinko, opening B). G minor, 176, a swinging acoustic piano trio with a real jazz kit played with sticks.
The head is a conversation: one stab off the beat, a falling answer, then two empty bars that belong to the drums and the bass. AABA; the last A in locked hands, then the piano starts its solo from the falling answer."""
from jazz import *
RD, RP = .63, .59
A = "Gm9 C13 Gm9 C13 Ebmaj9 D7#9 Gm9 Am7b5:2 D7b9:2"; BR = "Cm9:4 F13 Bbmaj9 Ebmaj9 Am7b5 D7b9 Gm9 G7b9"
A1 = r"r:1.5 G5:.5> r:.5 F5:.5 D5:.5 C5:.5 | D5:1.5 r:2.5 | r:1.5 G5:.5> r:.5 F5:.5 D5:.5 Bb4:.5 | C5:1.5 r:2.5 | r:1.5 Bb5:.5> r:.5 G5:.5 F5:.5 D5:.5 | F#5:.5 A5:.5 C6:1> r:.5 F5:.5 D5:.5 C5:.5 | Bb4:1 G4:1.5 r:1.5 | r:4 |"
A2 = r"r:1.5 G5:.5> r:.5 F5:.5 D5:.5 C5:.5 | D5:.5 E5:1 r:2.5 | r:1.5 G5:.5> r:.5 A5:.5 G5:.5 D5:.5 | E5:1.5 r:2.5 | r:1.5 D6:.5> r:.5 Bb5:.5 G5:.5 F5:.5 | r:.5 F#5:.5 C6:1> r:.5 Bb5:.5 F#5:.5 F5:.5 | G5:1.5 r:2.5 | r:4 |"
B = r"r:.5 G5:1.5 F5:.5 Eb5:.5 D5:1 | D5:2.5 r:1.5 | r:.5 F5:1.5 D5:.5 C5:.5 A4:1 | Bb4:.5 D5:2 r:1.5 | r:.5 Eb5:1.5 C5:.5 A4:.5 G4:1 | F#4:.5 A4:.5 C5:.5 Eb5:1.5 r:1 | D5:1.5 Bb4:.5 A4:1 r:1 | r:.5 F5:.5 Ab5:.5 B5:1.5> r:1 |"
S1 = r"r:1 F5:.5 D5:.5 C5:1 r:1 | r:4 | r:.5 F5:.5 D5:.5 C5:.5 Bb4:1. r:1 | r:2.5 G4:.5 A4:.5 Bb4:.5 | D5:1.5 r:.5 D5:.5 F5:.5 G5:.5 Bb5:.5 | A5:.5 F#5:.5 Eb5:.5 C5:.5 Bb4:1 r:1 | r:.5 D5:.5 F5:.5 D5:.5 Bb4:.5 A4:.5 G4:1. | r:4 |"
W = ["G2:1 Bb2 D3 Db3 | C3 G2 Bb2 F#2 | G2 A2 Bb2 D3 | C3 Bb2 A2 E2 | Eb2 G2 Bb2 Eb3 | D3 A2 F#2 A2 | G2 D2 G2 Bb2 | A2 Eb3 D3 F#2 |", "G2:1 F2 D2 B1 | C2 E2 G2 Ab2 | G2 D2 Bb1 B1 | C2 D2 E2 F2 | Eb2 F2 G2 Bb2 | D3 C3 A2 F#2 | G2 Bb2 D3 Bb2 | A2 C3 D3 A2 |", "G2:1 A2 Bb2 B2 | C3 E3 G3 E3 | G3 D3 Bb2 Db3 | C3 G2 E2 D2 | Eb2 D3 Bb2 G2 | F#2 A2 C3 D3 | G2 F2 D2 Bb1 | A1 C2 D2 F#2 |", "G2:1 Bb2 A2 Ab2 | C3 D3 E3 F#2 | G2 D2 G2 Db3 | C3 A2 G2 E2 | Eb2 Bb2 G2 Eb2 | D2 F#2 A2 C3 | Bb2 A2 G2 D2 | A2 G2 F#2 D2 |"]
WB = "C3:1 D3 Eb3 G3 | F3 Eb3 C3 A2 | Bb2 C3 D3 F3 | Eb3 D3 Bb2 G2 | A2 C3 Eb3 Eb2 | D2 F#2 A2 Db3 | D3 Bb2 G2 Ab2 | G2 B2 D3 Ab2 |"
RIDE = ["7.836.83", "7.836.8.", "7.8.6.83", "7.836.84", "6.837.83", "7.8.7.8.", "7.836.83", "6.847.83"]
E8 = [{}, {'s': '.3.4..5.', 'k': '.......6'}, {}, {'s': '..4.3.55'}, {'k': '...5....'}, {'s': '...4....'}, {'s': '....4.3.'}, {'s': '34.45.67', '1': '..5.....', 'k': '......5.'}]
E8b = [{'s': '.......2'}, {'x': '..5...5.', 'k': '.......5'}, {}, {'s': '..3.45.4', 'k': '...5....'}, {}, {'s': '...5...3'}, {'s': '..3.4..5'}, {'s': '4.44', '1': '....55..', '3': '......67'}]
EB = [{'s': '...2....'}, {'s': '.....3.2'}, {}, {'s': '..2...3.', 'k': '.......4'}, {'k': '...4....'}, {'s': '...3.3..'}, {}, {'s': '..4.5567', 'k': '...5....'}]
C1 = [[], [(2.5, .4, 3)], [], [(1.5, .4, 4), (3.5, .5, 3)], [], [(3., .4, 3)], [(2., .4, 3), (3.5, .4, 3)], [(1.5, 1., 4), (3.5, .4, 3)]]
C2 = [[(2., .4, 3)], [(1.5, 1.2, 4)], [(.5, .4, 3)], [(2.5, .4, 4), (3.5, .4, 2)], [], [], [(1.5, .4, 3), (2.5, .8, 4)], [(.5, .4, 3), (2.5, .4, 4)]]
CB = [[(0, 1.5, 3)], [(2.5, 1.2, 4)], [(0, 1., 3)], [(2.5, .4, 3), (3.5, .4, 3)], [(0, 2., 3)], [(3., .8, 4)], [(2.5, .4, 3), (3., .4, 3)], [(3., .4, 4), (3.5, .4, 3)]]
CS = [[(3., 1., 3)], [(1.5, .4, 3), (2.5, 1., 4)], [(3.5, .4, 3)], [(.5, 1.5, 3)], [(1.5, .4, 2)], [(2.5, .4, 4)], [(3.5, .5, 3)], [(1.5, .4, 4), (3., .4, 3)]]
def build(end=None):
    N = 44; p = Piece('08b', 'Third-Floor Window', [(0, 174), (16, 176), (900, 176)], N*4, tail=4); pn = Piano(p); lh = Piano(p, 'comp'); bs = Pluck(p, 'ubass', 'ubass', strings=OPEN['b'], rng=11, rel=.05); kit = Drums(p, 'kit', STICKS, 22)
    def walk(t, b0, v=.68, skips=()):
        ev = [{**e, 'd': .96, 'v': e['v']+(.05 if e['b'] % 2 == 1 else 0)} for e in mel(t, b0, vel=v)]; out = list(ev)
        for q in skips:
            i = next(i for i, e in enumerate(ev) if e['b'] == b0+q); s = swung(b0+q+.5, RD); ev[i]['d'] = s-ev[i]['b']; out.append(dict(b=s, d=.2, n=ev[i]['n'], v=.36, f='.', g=[]))
        bs.line(sorted(ev+[o for o in out if o['f'] == '.'], key=lambda e: e['b']), hum=.003, let=.02)
    def time(b0, bars, com, v=1., cym='r', ride=RIDE):
        for i in range(bars):
            b = b0+i*4; kit.eighths(b, {cym: ride[(i+b0//32) % 8]}, RD, .86*v, -.003); [kit.hit(b+q, 'p', .5) for q in (1, 3)]; [kit.hit(b+q, 'k', .1) for q in (0, 2)]; kit.eighths(b, com[i % len(com)], RD, .82*v, .002)
    def head(t, b0, v, off=(.026, .003)): e = mel(t, b0, vel=v); return e, [{**x, 'v': x['v']+(.05 if x['b'] % 1 else 0)} for x in lay(e, p.T, RP, *off)]
    # 1-4: bass alone with the foot, the ride opens on three, a snare pickup into the tune
    h = chords("Gm9 C13 Gm9 Am7b5:2 D7b9:2", 0); p.harm += h; walk(W[3].split(' | ')[0]+" | C3 A2 G2 F#2 | G2 Bb2 D3 Bb2 | A2 C3 D3 F#2 |", 0, .7, (5, 10)); [kit.hit(b, 'p', .5) for b in range(1, 16, 2)]; [kit.hit(swung(b, RD), 'x', .42) for b in (3.5, 6.5, 7.5)]; time(8, 2, [{}, {'s': '..3.45.6', 'k': '.......6'}], .85); c0 = stabs(h, 0, [[], [], [(1.5, .4, 3)], [(1.5, .4, 4), (3.5, .4, 4)]], v=.42); play_dry(lh, swing(c0, RP))
    # 5-12, 13-20: head
    E, C = [], []
    for k, (b0, t, w, cp, com, sk, v) in enumerate(((16, A1, W[0], C1, E8, (6, 13, 27), .66), (48, A2, W[1], C2, E8b, (3, 11, 22, 30), .7))):
        h = chords(A, b0); p.harm += h; e, x = head(t, b0, v); E += e; c = stabs(h, b0, cp, e, .43+.03*k); C += c; play_dry(lh, swing(c, RP)); play_dry(pn, x if k == 0 else [{**q, 'n': q['n']+([q['n'][0]-12] if q['v'] > .8 else [])} for q in x]); walk(w, b0, .68, sk); time(b0, 8, com, .95+.05*k); kit.hit(b0, 'c', .4) if k == 0 else None
    # 21-28: bridge, flat ride, long phrases, softer
    h = chords(BR, 80); p.harm += h; e, x = head(B, 80, .62); E += e; c = stabs(h, 80, CB, e, .4); C += c; play_dry(lh, swing(c, RP)); play_dry(pn, x); walk(WB, 80, .66, (7, 18, 29)); time(80, 8, EB, .9, 'f'); 
    # 29-36: last A in locked hands, kit answers harder
    h = chords(A, 112); p.harm += h; e, x = head(A2.replace("G5:1.5 r:2.5 | r:4 |", "G5:.5 Bb5:.5 D6:1.5> r:1.5 | r:4 |"), 112, .78, (.02, .003)); E += e; walk(W[2], 112, .74, (5, 14, 21, 29)); time(112, 8, E8, 1.12); kit.hit(112, 'C', .7); kit.hit(swung(133.5, RD), 'c', .6)
    voiced(pn, [{**q, 'n': y['n']} for q, y in zip(x, locked(e, h))], under=.13, dry=True, spread=.006, hum=.003); c = stabs(h, 112, [[], [], [], [], [], [], [(3., .4, 4)], [(.5, .4, 4), (1.5, .4, 4), (3.5, .4, 4)]], e, .58); C += c; play_dry(lh, swing(c, RP))
    # 37-44: solo begins with two notes from the head and a lot of air
    h = chords(A, 144); p.harm += h; e, x = head(S1, 144, .62, (.03, .003)); E += e; c = stabs(h, 144, CS, e, .38); C += c; play_dry(lh, swing(c, RP)); play_dry(pn, x); walk(W[3], 144, .66, (9, 19)); time(144, 8, EB[2:]+EB[:2], .92); p.fade = 3.5
    finish(bs); checks(p, E, C, N); report_drums(kit); return p
def mixit(p, **k):
    PE = [('hp', 60, 0, .7), ('pk', 280, -2, .9), ('pk', 1400, 3, .8), ('pk', 2600, 4.5, .7), ('hs', 6000, 4, .7)]; p.mix('piano', 'lead', -20, eq=PE, comp=(-17, 1.5, .02, .15), send=-19, verb='plate', room=-13, wid=.75); p.mix('comp', 'bed', -24.5, eq=PE, comp=(-17, 1.5, .02, .15), send=-20, verb='plate', room=-13, wid=.75)
    p.mix('ubass', 'bed', -21, eq=[('hp', 38, 0, .7), ('pk', 220, -2, .9), ('pk', 850, 3, .8), ('pk', 2400, 4, .8)], comp=(-19, 2.5, .012, .12), room=-19, send=None); p.mix('kit', 'rhythm', -22, eq=[('hp', 38, 0, .7), ('pk', 420, -2, .9), ('hs', 8000, 1.5, .7)], comp=(-15, 1.5, .02, .12), send=-24, verb='plate', room=-14); return mixdown(p, master=[('ls', 100, 1.5, .7)], **k)
if __name__ == '__main__': mixit(build())
