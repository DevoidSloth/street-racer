"""HALF PAST NEVER — garage and late Shinko. F major, 60, a ballad. Harmon-muted trumpet very close, piano trio, brushes on the snare head.
The theme's hook in the major with a jazz ground under it: F C D C over Fmaj9, Em7b5 A7b9, Dm9."""
from parts import *
SW = .66
HA = "Fmaj9 Em7b5:2 A7b9:2 Dm9 Cm9:2 F13:2 Bbmaj9 Bbm9:2 Eb13:2 Am7:2 Ab13:2 Gm9:2 C7b9:2"; HA2 = "Fmaj9 Em7b5:2 A7b9:2 Dm9 Cm9:2 F13:2 Bbmaj9 Bbm9:2 Eb13:2 Gm9:2 C7b9:2 F69"
M1 = r"r:1 F4:.5 C5:1.5~ D5:.5- C5:.5 | Bb4:1.5 A4:.5- G4:.5 Bb4:.5- A4:.5- C#5:.5 | D5:2.5/ r:.5 A4:.5 D5:.5- | Eb5:1 D5:1/3- C5:1/3- Bb4:1/3 A4:1.5 r:.5 | r:.5 A4:.5 C5:.5- D5:.5 F5:2/ | F5:.5- Db5:.5- Bb4:.5 Ab4:.5- C5:1.5 r:.5 | C5:1 G4:1 Bb4:.5- C5:.5- F4:1 | A4:1.5 Bb4:.5- Db5:1 C5:.5 r:.5 |"
M2 = r"r:1 F4:.5 C5:1.5~ D5:.5- E5:.5 | D5:1 Bb4:.5- G4:.5 C#5:1.5/ Bb4:.5- | A4:2 r:.5 F4:.5- A4:.5- E5:.5 | D5:1.5~ C5:.5- Eb5:.5- D5:.5- A4:1 | C5:1/3- D5:1/3- F5:1/3 A5:2/ F5:.5- D5:.5 | Db5:1.5 C5:.5- Bb4:.5- G4:.5- F4:1 | r:.5 A4:.5- Bb4:.5- D5:.5 E5:.5- Db5:.5- Bb4:.5- G4:.5 | A4:3\ r:1 |"
BL = ["F2:2 C3:1.5 F2:.5< | E2:1.5 Bb2:.5< A2:1 C#3:1 | D3:2 A2:1 D2:1 | C3:1.5 G2:.5< F2:1 A2:1 | Bb2:2 F2:1.5 Bb2:.5< | Bb2:1 Db3:1 Eb3:1 Bb2:1 | A2:1.5 E2:.5< Ab2:2 | G2:1 Bb2:1 C3:1 E2:1 |", "F2:2 A2:1 C3:1 | E3:1 Bb2:1 A2:1.5 C#2:.5< | D2:2 D3:1 A2:1 | C3:1 G2:1 F2:1.5 Eb2:.5< | Bb1:2 D2:1 F2:1 | Bb2:1 F2:1 Eb2:1.5 G2:.5< | G2:1 D2:1 C2:1 E2:1 | F2:3.5 r:.5 |"]
def build(end=None):
    p = Piece('garage_b', 'Half Past Never', [(0, 52), (6, 56), (8, 61), (68, 61), (72, 54)], 72, tail=5, ferm={7: .4, 68: .6}); pn = Piano(p); bs = Pluck(p, 'ubass', 'ubass', strings=OPEN['b'], rng=14, rel=.12); kit = Kit(p, 'kit', .7); tp = Bow(p, 'trumpet', 'trumpet', -.05, glide=.045, rng=15); tp.fall = 1.6
    # --- two bars of piano, thinking
    h = chords("Bbmaj9:2 Bbm9:2 Gm9:2 C7b9:2", 0); p.harm += h; pn.play(mel("D5:1.5 F5:.5 | Db5:1 C5:1 | A4:1 D5:1/3 F5:1/3 A5:1/3 | G5:.5 E5:.5 Db5:1 |", 0, 2, vel=.44), pedal(h), hum=.018); pn.play(mel("Bb2+A3+C4:2~ | Bb2+Ab3+C4:2~ | G2+F3+Bb3:2~ | C3+E3+Bb3:2~ |", 0, 2, vel=.34), pedal(h), hum=.018, spread=.03)
    def brushes(b0, bars, v=1., ride=False):
        for i in range(bars):
            b = b0+i*4; [kit.hit(b+q, 'bw', (.5 if q % 2 == 0 else .62)*v, late=-.01) for q in range(4)]; [kit.hit(b+q, 'p', .4*v) for q in (1, 3)]; [kit.hit(b+q, 'bs', .36*v) for q in (1, 3)]; [kit.hit(swung(b+q, SW), 'bs', .2*v) for q in ((1.5,), (3.5,), (.5, 2.5), (2.5, 3.5))[i % 4]]; kit.hit(b, 'k2', .2*v)
            if ride: [kit.hit(swung(b+q, SW), 'br', w*v) for q, w in ((0, .5), (1, .55), (1.5, .35), (2, .5), (3, .55), (3.5, .35))]
    CP = [[(0, 1.8), (2.5, 1.2)], [(0, 1.5), (2, 1.7)], [(.5, 2.8)], [(0, 1.7), (1.5, .4), (2, 1.7)], [(0, 1.3), (1.5, 2.2)], [(0, 1.8), (2.5, 1.2)], [(0, 1.8), (2, 1.8)], [(.5, 1.2), (2, 1.3), (3.5, .4)]]
    F1 = "r:4 | r:4 | r:2.75 F5:.25 A5:.5- C6:.5 | r:3 Eb5:1/3 G5:1/3 A5:1/3 | r:4 | r:3 G5:.5 F5:.5< | r:3 C5:.5 F5:.5< | r:3.5 G5:.5< |"; F2 = "r:4 | r:4 | r:2 C5:.5< F5:.5 r:1 | r:4 | r:4 | r:4 | r:4 | r:1 E5:.5 G5:.5 C6:.5- D6:.5 G6:1< |"
    for k, (b0, hs, m, f) in enumerate(((8, HA, M1, F1), (40, HA2, M2, F2))):
        h = chords(hs, b0); p.harm += h; comp(pn, h, CP, SW, .42+.03*k); pn.play(swing(mel(f, b0, vel=.36), SW), hum=.012); bs.line([{**e, 'b': p.T.inv(p.T(e['b'])+.004)} for e in swing(mel(BL[k], b0, vel=.56), SW)], let=.06); brushes(b0, 8 if k == 0 else 7, .9+.1*k, ride=k == 1)
        tp.play(swing(mel(m, b0, vel=.6+.05*k), SW, p.T, (.05, .025)), 'harm', swell=3.5, rel=.14, vib=(5., .16, .55), hum=.012, port=.11)
    kit.hit(68, 'bc', .5); finish(bs); return p
def mixit(p, **k):
    p.mix('piano', 'bed', -21.5, eq=[('hp', 70, 0, .7), ('pk', 280, -2, .9), ('pk', 2600, 4, .7), ('hs', 5000, 4.5, .7)], comp=(-19, 1.6, .02, .2), send=-13, verb='plate', room=-14); p.mix('ubass', 'bed', -20.5, eq=[('hp', 40, 0, .7), ('ls', 70, -2, .7), ('pk', 220, -2, .9), ('pk', 850, 2.5, .8), ('pk', 2400, 4, .8)], comp=(-20, 2.5, .01, .15), room=-18, send=None); p.mix('kit', 'rhythm', -27, eq=[('hp', 60, 0, .7), ('pk', 400, -2, .9), ('hs', 9000, .5, .7)], comp=(-18, 1.8, .02, .15), send=-20, verb='plate', room=-14); p.mix('trumpet', 'lead', -19, eq=[('hp', 180, 0, .7), ('pk', 380, 2, .9), ('pk', 3200, -5.5, .8), ('hs', 9000, 1, .7)], comp=(-19, 2, .01, .12), send=-9, verb='plate', room=-14); return mixdown(p, **k)
if __name__ == '__main__': mixit(build())
