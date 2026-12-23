"""KEYS IN THE BOWL (garage, opening B). A minor, 74, a slow deep pocket: dark hollow-body guitar, Rhodes, double bass, sticks with a cross-stick on two and four.
Blues phrases with long holes in them. Second half: the tune moves into octaves and the harmony starts to travel."""
from jazz import *
R = .58
A = "Am9 Fmaj9 Dm9 Bbmaj7#11:2 E7#9:2 Am9:4 Fmaj9 Dm9:2 E7#9:2 Am9:4"; BB = "Dm9 G13 Cmaj9 Fmaj9 Bbmaj7#11 E7#9 Am9 Am9"
T1 = r"r:.5 C5:.25- D5:.25- E5:1.5/ r:1.5 | r:1 G5:.5 E5:.25- C5:.25 A4:1 r:1 | r:.5 A4:.25- C5:.25 E5:1 F5:.5- E5:.5- C5:.5 r:.5 | D5:1 r:1.25 B4:.25 D5:.25- G5:.25 G#4:1 | A4:1 r:1 E5:.25- G5:.25 A5:1.5/ | r:1 C6:.5- A5:.5 G5:.5- E5:.5 r:1 | F5:.5- E5:.5 C5:.5- A4:.5 r:.5 B4:.25- D5:.25 G#4:1 | r:.5 C5:.5- B4:.5 A4:1.5 r:1 |"
T2 = r"r:.5 A4:.5 F5:1.5 r:.5 E5:.5 D5:.5 | E5:1.5 r:2.5 | r:.5 G4:.5 E5:1.5 r:.5 D5:.5 B4:.5 | r:.5 C5:.5 G5:1.5 E5:.5 r:1 | r:.5 D5:.5 A5:1.5 r:.5 F5:.5 E5:.5 | G#4:1 r:1.25 B4:.25 D5:.5 G5:1 | r:.5 E5:1 C5:.5- B4:.5 G4:.5 r:1 | A4:3 r:1 |"
B1 = r"A1:1.5> r:.25 E2:.25< G2:.5 A2:.75 r:.25 E1:.5< | F1:1.5> r:.25 C2:.25< F2:1 r:.5 C#2:.5< | D2:1.5> r:.25 A1:.25< D2:.5 F2:1 B1:.5< | Bb1:1.5> F2:.5 E2:1.25> r:.25 G#1:.5< | A1:1.5> r:.25 A1:.25< C2:.5 E2:1 F#1:.5< | F1:1.5> r:.25 F1:.25< A1:.5 C2:.75 r:.25 D#2:.5< | D2:1.5> A1:.5 E2:1> r:.5 G#1:.5< | A1:2> r:.5 E2:.5 G2:.5- A2:.5 |"
B2 = r"D2:1.5> r:.25 A2:.25< F2:.5 D2:1 F#1:.5< | G1:1.5> r:.25 G1:.25< D2:.5 F2:1 B1:.5< | C2:1.5> r:.25 G1:.25< C2:.5 E2:1 E1:.5< | F1:1.5> r:.25 C2:.25< E2:.5 F2:1 B1:.5< | Bb1:1.5> r:.25 F2:.25< Bb2:.5 A2:.5 F2:.5 D#2:.5< | E2:1.5> r:.25 E2:.25< B1:.5 G#1:1 G#1:.5< | A1:1.5> r:.25 E2:.25< G2:.5 E2:1 G#1:.5< | A1:4> |"
C1 = [[(2.5, 1.25, 3)], [(3., .9, 3)], [], [(1., 1., 3)], [(.75, 1., 4)], [(0, .75, 3), (3.25, .6, 3)], [(1.75, .5, 2)], [(3., .9, 4)]]
C2 = [[(0, .5, 3), (2., .4, 3)], [(1.75, .25, 3), (2.5, 1.25, 4)], [(1.75, .75, 3)], [(3., 1., 4)], [(0, .4, 3), (2., .5, 3)], [(1., .7, 4)], [(3.25, .5, 3)], []]
AN = "r:4 | r:2 G5+D5:.25 A5+E5:.25 r:.5 E5+C5:.75 r:.25 | r:4 | r:4 | r:4 | r:4 | r:4 | r:2.5 E5:.25 G5:.25 A5+C6:.75 r:.25 |"
def build(end=None):
    p = Piece('09b', 'Keys in the Bowl', [(0, 74), (64, 74), (72, 66)], 72, tail=5); g = Pluck(p, 'gtr', 'egtr2', -.12, rng=15, rel=.09); rh = Piano(p, 'rhodes', 'rhodes'); bs = Pluck(p, 'ubass', 'ubass', strings=OPEN['b'], rng=10, rel=.08); kit = Drums(p, 'kit', STICKS, 22)
    def groove(b0, bars, ride=False, v=1.):
        KK = ('9.....4...7.....', '9......3..7..4..', '9.....4...7....3', '9..3......7.4...'); X = ('....8.......8...', '....8.......8..2', '....8..2....8...', '....8.......82..'); HH = ('6.3.7.3.6.327.3.', '6.327.3.6.3.7.34', '6.3.7.326.3.7.3.', '6.3.7.3.6.4.7...')
        for i in range(bars):
            for vc, q, w in (('k', KK[i % 4], .62), ('x', X[i % 4], .68), ('f' if ride else 'h', HH[(i+1) % 4], .62)):
                for j, c in enumerate(q):
                    if c != '.': kit.hit(swung((b0+i*4+j*.25)*2, R)/2, vc, int(c)/9*w*v)
            if ride: [kit.hit(b0+i*4+q, 'p', .42) for q in (1, 3)]
        [kit.hit(swung((b0+bars*4-1+q)*2, R)/2, vc, w*v) for q, vc, w in ((.25, 's', .22), (.5, 's', .3), (.75, '3', .42))]
    # 1-2 the pocket, and one Rhodes chord to say what key it is
    h = chords("Am9 Am9", 0); p.harm += h; bs.line(sw16(mel("A1:1.5> r:.25 E2:.25< G2:.5 A2:1 r:.5 | A1:1.5> r:.25 A1:.25< C2:.5 E2:1 G#1:.5< |", 0, vel=.48), R), hum=.003); groove(0, 2, v=.6); rh.play([dict(b=.0, d=3, n=[55, 60, 64, 71], v=.42, f='~', g=[])], [0, 3.5], spread=.02)
    # 3-10 the tune
    h = chords(A, 8); p.harm += h; e1 = mel(T1, 8, vel=.58); g.line(sw16(e1, R, p.T, .022), hum=.005); c1 = stabs(h, 8, C1, e1, .4); play_dry(rh, sw16(c1, R, p.T, .008)); bs.line(sw16(mel(B1, 8, vel=.6), R), hum=.003); groove(8, 4, v=.8); groove(12*2, 4, v=.92); play_dry(rh, sw16(mel(AN, 8, vel=.46), R))
    # 11-18 octaves, flat ride, harmony on the move, then it folds back to the first chord
    h = chords(BB, 40); p.harm += h; e2 = mel(T2, 40, vel=.76); oc = sw16(e2, R, p.T, .02); g.line([{**e, 'n': [e['n'][0]-12, e['n'][0]] if e['b'] < 64 else e['n']} for e in oc], hum=.005); c2 = stabs(h, 40, C2, e2, .46); play_dry(rh, sw16(c2, R, p.T, .008)); bs.line(sw16(mel(B2, 40, vel=.7), R), hum=.003); groove(40, 7, True, 1.18); kit.hit(40, 'c', .42); kit.hit(68, 'k', .5); kit.hit(68, 'c', .36); rh.play([dict(b=68, d=4, n=[55, 60, 64, 71], v=.44, f='~', g=[])], [68, 73], spread=.03)
    finish(g, bs); p.fade = 1.5; checks(p, e1+e2, c1+c2, 16); report_drums(kit); return p
def mixit(p, **k):
    p.mix('gtr', 'lead', -20, eq=[('hp', 110, 0, .7), ('pk', 300, -1.5, .9), ('pk', 3000, -8, .8), ('hs', 6500, 2, .7)], fn=clean(2.5, None, tone=(1, 1, 0)), comp=(-19, 1.8, .01, .15), send=-13, verb='plate', room=-14); p.mix('rhodes', 'bed', -24, eq=[('hp', 100, 0, .7), ('pk', 280, -2, .9), ('hs', 3500, 3, .7)], fn=chain(chorus(.5), tremolo(4.6, .28)), sat=1.3, send=-17, verb='plate', room=-16)
    p.mix('ubass', 'bed', -22, eq=[('hp', 36, 0, .7), ('pk', 220, -2, .9), ('pk', 850, 2.5, .8), ('pk', 2400, 3, .8)], comp=(-19, 2.5, .012, .15), room=-18, send=None); p.mix('kit', 'rhythm', -24, eq=[('hp', 36, 0, .7), ('pk', 420, -2, .9), ('hs', 8000, 2, .7)], comp=(-16, 1.8, .02, .12), send=-22, verb='plate', room=-14, wid=1.4); return mixdown(p, glue=(-15, 1.4), master=[('ls', 100, -.5, .7), ('pk', 5500, 2, .7)], **k)
if __name__ == '__main__': mixit(build())
