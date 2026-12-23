"""DOWNSHIFT — Shinko, third track. C minor, 208, straight-ahead swing. Tenor saxophone, walking bass, piano, ride; trumpet and trombone answer in the high stem.
Head AABA: the theme's hook as a bop phrase. Up a fifth, lean on the flat sixth, back; then the same shape opened to a seventh and a tenth. Everything is written in D minor and sounds a tone lower."""
from parts import *
SW = .61
HA = "Dm9 Em7b5:2 A7b9:2 Dm9 Am7:2 D7b9:2 Gm9 C13 Fmaj9:2 Bb7#11:2 Em7b5:2 A7b9:2"; HA2 = "Dm9 Em7b5:2 A7b9:2 Dm9 Am7:2 D7b9:2 Gm9 C13 Em7b5:2 A7b9:2 Dm6"; HB = "Gm9 C13 Fmaj9 Fmaj9 Fm9 Bb13 Em7b5 A7b9"
A = "D4:.5 A4:1> Bb4:.5- A4:.5. r:.5 F4:.5 G4:.5- | G#4:.5- A4:1 r:.5 E4:.5 G4:.5- F4:.5- C#4:.5 | D4:.5 C5:1> D5:.5- C5:.5. r:.5 A4:.5 B4:.5- | C5:1.5 r:.5 Eb5:.5> D5:.5- C5:.5- F#4:.5 | G4:.5 F5:1.5/ D5:.5- Bb4:.5 A4:.5- F4:.5 | E4:1 r:.5 A4:.5 Bb4:.5- A4:.5- G4:.5- E4:.5 | "
A1 = A+"F4:.5 A4:.5- C5:.5- E5:.5 D5:1>. r:1 | r:1 Bb4:.5 G4:.5- E4:.5- C#4:.5. r:1 |"; A2 = A+"Bb4:.5- G4:.5- E4:.5 Bb4:1> A4:.5- G4:.5- C#4:.5 | D4:1. r:.5 A4:.5 D5:1>. r:1 |"
B = "D5:2/ Bb4:1 A4:.5- G4:.5 | A4:3 r:1 | C5:1.5 A4:.5- G4:.5- E4:.5. r:1 | r:1 C4:.5 E4:.5- G4:.5- B4:.5- C5:1. | C5:2/ Ab4:1 G4:.5- F4:.5 | G4:3 r:1 | Bb4:1.5 G4:.5- E4:.5- D4:.5. r:1 | r:.5 C#4:.5 E4:.5- G4:.5- Bb4:1> A4:.5. r:.5 |"
S1 = r"r:1 A4:.5- Bb4:.5- A4:1. r:1 | r:.5 A4:.5- Bb4:.5- A4:.5 G4:.5- E4:.5- C#4:1. | r:1 D4:.5 F4:.5- A4:.5- C5:.5- E5:1/ | D5:.5- C5:.5- A4:.5 C5:.5 Eb5:.5>- D5:.5- C5:.5- A4:.5 | Bb4:1.5> r:1 D5:.5 F5:1/ | E5:.5- D5:.5- Bb4:.5- A4:.5 G4:1. r:1 | r:.5 A4:.5- C5:.5- E5:.5 F5:1> E5:.5- D5:.5 | Bb4:.5- G4:.5- E4:.5- D4:.5 C#4:.5- E4:.5- G4:.5- Bb4:.5 |"
S2 = r"A4:2/ r:2 | r:1 E5:1/3- D5:1/3- Bb4:1/3 A4:.5- G4:.5- F4:.5- E4:.5 | D4:.5- F4:.5- A4:.5- D5:.5 F5:1.5/ E5:.5- | C5:1. r:.5 C5:.5- F#4:.5- A4:.5- C5:.5- Eb5:.5> | D5:.5- Bb4:.5- G4:.5- A4:.5 Bb4:.5- D5:.5- F5:.5- D5:.5 | E5:2/ D5:.5- C5:.5- Bb4:.5- G4:.5 | G4:.5- Bb4:.5- D5:.5- E5:.5 C#5:.5- Bb4:.5- G4:.5- E4:.5 | F4:.5- E4:.5- D4:1>. r:2 |"
W = ["D2:1 E2 F2 A2 | Bb2 E2 A2 C#2 | D2 F2 A2 D3 | C3 A2 D2 F#2 | G2 A2 Bb2 D3 | C3 Bb2 G2 E2 | F2 A2 Bb2 D2 | E2 Bb2 A2 C#2 |", "D2:1 A1 D2 F2 | E2 G2 A1 C#2 | D2 C2 B1 A1 | A1 E2 F#2 D2 | G1 Bb1 D2 F2 | E2 G2 C2 E2 | E2 G2 A2 C#2 | D2 A2 F2 D2 |", "D3:1 C3 A2 F2 | E2 Bb1 A1 C#2 | D2 E2 F2 F#2 | A2 C3 D3 C3 | Bb2 A2 G2 F2 | E2 D2 C2 E2 | E2 Bb2 A2 G2 | D2 A2 D2 A1 |"]
WB = ["G2:1 A2 Bb2 B2 | C3 Bb2 G2 E2 | F2 E2 D2 C2 | F2 A2 C3 Eb3 | F3 Eb3 C3 Ab2 | Bb2 Ab2 F2 D2 | E2 G2 Bb2 D3 | C#3 A2 G2 E2 |"]
RIDE = ["7.857.85", "7.857.85", "7.8.7.85", "7.857.8."]
CP = [[(1.5, .4)], [(0, .9), (2.5, .4)], [(.5, .4), (3.5, 1.2)], [(2, 1.3)], [(0, .4), (1.5, 1.3)], [(2.5, .4), (3.5, .4)], [(1, .4), (2.5, 1.)], [(.5, .4), (2.5, .4)]]
SN = [{'s': '...2....'}, {'s': '.....3.2'}, {'s': '..2..4..'}, {'s': '.2....3.', 'k': '.......5'}, {'s': '...3.2..'}, {'s': '.....2..', 'k': '...5....'}, {'s': '.3..2..4'}, {'s': '.2.3.45.', 'k': '.......6'}]
def build(end=None):
    N = 56 if end else 56; p = Piece('shinko_c', 'Downshift', [(0, 204), (32, 208), (900, 210)], N*4, tail=4); pn = Piano(p); bs = Pluck(p, 'ubass', 'ubass', strings=OPEN['b'], rng=12, rel=.05); kit = Kit(p, 'kit', .8); tn = Bow(p, 'tenor', 'tenor', -.08, glide=.03, rng=16); tn.fall = 4; tp = Bow(p, 'trumpet', 'trumpet', .3, glide=.03, rng=20); tb = Bow(p, 'bone', 'trombone', .4, glide=.04, rng=18)
    H = lambda t, b: up(chords(t, b), -2)
    def horn(t, b0, v=.68, pl=None, tr=0, lay=(.024, .008)): (pl or tn).play(swing(mel(t, b0, vel=v, tr=-2+tr), SW, p.T, lay), swell=1.8, rel=.07, vib=(5.3, .16, .3), hum=.005)
    def walk(t, b0, v=.66, skips=()):
        ev = mel(t, b0, vel=v, tr=-2); out = []
        for e in ev: e = {**e, 'v': e['v']+(.05 if e['b'] % 2 == 1 else 0), 'd': .97}; out.append(e); out.append(dict(b=swung(e['b']+.5, SW), d=.2, n=e['n'], v=.38, f='.', g=[])) if (e['b']-b0) in skips else None
        for e in out:
            if e['b']+e['d'] > e['b']//1+swung(.5, SW) and any(q is not e and e['b'] < q['b'] < e['b']+e['d'] for q in out): e['d'] = min(q['b'] for q in out if q['b'] > e['b'])-e['b']
        bs.line([{**e, 'b': p.T.inv(p.T(e['b'])-.003)} for e in out], let=.02)
    # --- 1-8: bass and a closed hi-hat, piano drops two notes, the ride comes in on five
    h = H(HA, 0); p.harm += h; walk(W[1].replace('E2 G2 A2 C#2 | D2 A2 F2 D2', 'F2 A2 Bb2 D2 | E2 Bb2 A2 C#2'), 0, .7, (3, 14, 22)); [kit.hit(b, 'p', .62) for b in range(1, 16, 2)]; [kit.hit(swung(b, SW), 'h', .25) for b in (6.5, 10.5, 14.5)]; jazzkit(kit, 16, 4, RIDE, SW, [{}, {'s': '.....2..'}, {}, {'s': '.2.3.456', 'k': '.......7'}], .85); comp(pn, H("Gm9 C13 Fmaj9:2 Bb7#11:2 Em7b5:2 A7b9:2", 16), [[(2.5, .4)], [(1.5, .4)], [(.5, .4), (3.5, .4)], [(1.5, .4), (2.5, .6)]], SW, .4)
    # --- 9-40: the head. A alone, A with muted trumpet a sixth above, B, A with everybody
    def sec(b0, hs, w, v=1., skips=(5, 18, 29), c=CP): h = H(hs, b0); p.harm += h; walk(w, b0, .68, skips); jazzkit(kit, b0, 8, RIDE, SW, SN, v); comp(pn, h, c, SW, .58*v); return h
    h = sec(32, HA, W[0]); horn(A1, 32); kit.hit(32, 'c', .5); h = sec(64, HA2, W[1], 1.02, (7, 21)); horn(A2, 64, .7)
    def third(t, b0, h, pl, v=.5): pl.play(swing([{**e, 'f': e['f'].replace('/', '')} for e in inter(mel(t, b0, vel=v, tr=-2), h, pl is tp)], SW, p.T, (.018, .006)), 'str' if pl is tp else 'sus', swell=1.6, rel=.06, hum=.007)
    third(A2, 64, h, tp); kit.fill(94.66, 's s 1 3', .3333, .35, .7)
    h = sec(96, HB, WB[0], .95, (10, 26), CP[4:]+CP[:4]); horn(B, 96, .64)
    BG = "r:4 | r:1.5 E4:.5> r:2 | r:4 | r:2.5 E4:.5> r:1 | r:4 | r:1.5 D4:.5> r:2 | r:4 | r:2.5 C#4:.5> r:1 |"; [pl.play(swing(mel(t, 96, vel=.6, tr=-2), SW, p.T, (.01, .01)), hum=.006) for pl, t in ((tb, BG), (tp, BG.replace('E4', 'A4').replace('D4', 'G4').replace('C#4', 'G4')))]
    h = sec(128, HA2, W[2], 1.06, (6, 15, 27)); horn(A2, 128, .74); third(A2, 128, h, tp, .6); third(A2, 128, h, tb, .5); kit.fill(158, 's - 1 s 3 k+s', .3333, .45, .85)
    # --- 41-56: tenor solo, first half. It starts from the lean alone (A Bb A) and keeps turning it over
    h = sec(160, HA, W[0], 1., (5, 19, 30)); horn(S1, 160, .7, lay=(.028, .01)); kit.hit(160, 'c', .55); h = sec(192, HA2, W[2], 1.04, (9, 22)); horn(S2, 192, .74, lay=(.028, .01))
    finish(bs); return p
def mixit(p, **k):
    p.mix('piano', 'bed', -23.5, eq=[('hp', 90, 0, .7), ('pk', 300, -2, .9), ('pk', 2600, 4, .7), ('hs', 5000, 5, .7)], comp=(-18, 2, .01, .12), send=-18, verb='room', room=-14); p.mix('ubass', 'bed', -20.5, eq=[('hp', 40, 0, .7), ('ls', 70, -2, .7), ('pk', 220, -2, .9), ('pk', 850, 3, .8), ('pk', 2400, 5, .8)], comp=(-20, 3, .008, .12), room=-20, send=None); p.mix('kit', 'rhythm', -23, eq=[('hp', 40, 0, .7), ('pk', 400, -2, .9), ('hs', 9000, 1.5, .7)], comp=(-16, 1.8, .02, .12), send=-22, verb='plate', room=-13)
    p.mix('tenor', 'lead', -18.5, eq=[('hp', 100, 0, .7), ('pk', 350, 1, .9), ('pk', 2800, -1.5, 1), ('hs', 8000, -1, .7)], comp=(-18, 2, .01, .1), send=-14, verb='plate', room=-13); p.mix('trumpet', 'high', -25, eq=[('hp', 200, 0, .7), ('pk', 3000, -2, 1)], send=-13, verb='plate', room=-12); p.mix('bone', 'high', -26, eq=[('hp', 90, 0, .7)], send=-13, verb='plate', room=-12); return mixdown(p, **k)
if __name__ == '__main__': mixit(build())
