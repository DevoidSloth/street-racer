"""SODIUM LIGHTS (Shinko, opening A). F minor, 126, night-drive fusion. Hollow-body guitar has the tune, Rhodes answers, electric bass and a tight kit; brass only stabs.
One cell: two short notes and a long one that lands just after two. Its top note climbs F, A flat, B flat; the second half throws the whole thing up a semitone."""
from jazz import *
R = .54
A = "Fm9 Fm9 Dbmaj9 Eb13 Fm9 Abmaj9 Dbmaj9:2 C7#9:2 Fm9:4"; BB = "Bbm9 Eb13 Abmaj9 Dbmaj9 Bm9 E13 Amaj9 C9sus4:2 C7b9:2"
T1 = r"r:.5 C5:.25 Eb5:.5- F5:1.25 r:1.5 | r:2.25 Ab5:.25 G5:.5- Eb5:.25- C5:.75 | r:.5 C5:.25 Eb5:.5- Ab5:1.25 r:1.5 | r:1.5 G5:.25- F5:.25- Db5:.5 C5:1 r:.5 | r:.5 C5:.25 Eb5:.5- Bb5:1.75/ r:1 | G5:.5- Eb5:.25- C5:.75 r:2.5 | r:.5 F5:.25 Eb5:.25- C5:.5- Ab4:.5 r:.25 G4:.25 Bb4:.5- E5:.5- Eb5:.5 | C5:1.5 r:2.5 |"
T2 = r"r:.5 C5:.25 Eb5:.5- F5:1.25 r:1.5 | r:1.25 C5:.25 Eb5:.5- G5:1.25 r:.75 | r:.5 C5:.25 Eb5:.5- Ab5:1.25 r:1.5 | r:1.5 G5:.25- F5:.25- Db5:.5 F5:1 r:.5 | r:.5 C5:.25 Eb5:.5- C6:1.75/ r:1 | Bb5:.5- G5:.25- Eb5:.75 r:2.5 | r:.5 Ab5:.25 F5:.25- Eb5:.5- C5:.5 r:.25 Bb4:.25 E5:.5- Bb5:.5- G5:.5 | F5:1.5 r:2.5 |"
TB = r"r:.5 Db5:.5 Ab5:2.5/ r:.5 | r:1 F5:.5- G5:.5- C6:1.5 r:.5 | Bb5:1- G5:.5- Eb5:1.5 r:1 | r:2.25 C5:.25 Eb5:.5- F5:.5 r:.5 | r:.5 D5:.5 A5:2.5/ r:.5 | r:1 F#5:.5- G#5:.5- C#6:1.5 r:.5 | B5:2.5 r:1.5 | Bb5:.75- G5:.25- F5:.5 r:.75 E5:.25 Db5:.5- E5:.5 r:.5 |"
TC = r"r:.5 C5:.25 Eb5:.5- F5:1.25 r:1.5 | r:.5 C5:.25 Eb5:.5- G5:1.25 r:1.5 | r:.5 C5:.25 Eb5:.5- Ab5:.75 r:.5 Bb5:.5- G5:.5- E5:.5 | F5:3 r:1 |"
L1 = "F1:.75> r:.5 F1:.25. Ab1:.5 Bb1:.25. r:.25 C2:.5 Eb2:.5 E1:.5< | F1:.75> r:.5 F1:.25. C2:.5 r:.5 Eb2:.25. F2:.5 C2:.25 D2:.5< | "; L1b = "F1:.75> r:.5 F1:.25. Ab1:.5 Bb1:.25. r:.75 C2:.25. Eb2:.25 G1:.5< | "
BA = L1+"Db2:.75> r:.5 Db2:.25. Ab1:.5 r:.25 F1:.25 Ab1:.5 C2:.5 D2:.5< | Eb2:.75> r:.75 Eb2:.25. Db2:.5 Bb1:.5 G1:.5 r:.25 E1:.5< | "+L1b+"Ab1:.75> r:.5 Ab1:.25. Eb2:.5 r:.5 C2:.5 Ab1:.5 D2:.5< | Db2:.75> r:.25 Ab1:.5 Db2:.5 C2:.75> r:.25 Bb1:.5 E1:.5< | F1:.5> r:1 F1:.25. C2:.25. Eb2:.25 F2:.5 Eb2:.25 C2:.25 Bb1:.25 Ab1:.25 E1:.25< |"
BA2 = L1.replace("C2:.5 Eb2:.5 E1:.5<", "Eb2:.25. F2:.75 E1:.5<")+"Db2:.75> r:.5 Db2:.25. Db2:.5 r:.25 C2:.25 Ab1:.5 F1:.5 D2:.5< | Eb2:.75> r:.5 Bb1:.25 Eb2:.5 Db2:.25. r:.25 Bb1:.5 G1:.5 E1:.5< | F1:.75> r:.25 C2:.25. r:.25 Eb2:.5 F2:.5 r:.5 C2:.5 G1:.5< | Ab1:.75> r:.75 Eb2:.5 G2:.5 Eb2:.5 C2:.5 D2:.5< | Db2:.75> r:.25 F1:.5 Ab1:.5 C2:.75> r:.25 G1:.5 E1:.5< | F1:.5> r:1.5 r:.5 C2:.25. D2:.25. Eb2:.5 A1:.5< |"
BC = "Bb1:1> r:.25 Bb1:.25. F2:.5 r:.5 Db2:.5 Bb1:.5 D2:.5< | Eb2:1> r:.25 Eb2:.25. Bb1:.5 r:.5 Db2:.5 Eb2:.5 G1:.5< | Ab1:1> r:.25 Ab1:.25. Eb2:.5 r:.5 C2:.5 Eb2:.5 C2:.5< | Db2:1> r:.25 Ab1:.25. Db2:.5 r:.25 C2:.25 Ab1:.5 F1:.5 A#1:.5< | B1:1> r:.25 B1:.25. F#2:.5 r:.5 D2:.5 B1:.5 D#2:.5< | E2:1> r:.25 E2:.25. B1:.5 r:.5 D2:.5 E1:.5 G#1:.5< | A1:1> r:.25 E2:.25. A2:.5 r:.5 E2:.5 C#2:.5 B1:.5< | C2:1.5> r:.5 C2:.5 r:.25 C2:.25. G1:.5 E1:.5< |"
BD = L1+"Db2:.75> r:.5 Ab1:.25 Db2:.5 C2:.75> r:.25 G1:.5 E1:.5< | F1:4> |"
# Rhodes: one entry per bar, no two alike; it speaks where the guitar is silent
C0 = [[], [(2.75, 1.2, 3)], [(2.5, .5, 3), (3.25, .25, 2)], [(1.5, 1.25, 4), (3.25, .6, 3)]]
C1 = [[(2.75, .75, 3)], [(1.25, .5, 3)], [(2.5, .25, 2), (3., 1., 3)], [], [(3.25, .5, 3)], [(1.75, .25, 3), (2.75, 1.2, 4)], [(3.75, .25, 3)], []]
C2 = [[(2.75, .25, 2), (3.25, .25, 2)], [(.5, .5, 3)], [], [(.75, .5, 4)], [(3.25, .75, 4)], [], [(1.75, .5, 3)], [(2.25, .25, 3), (3., .75, 4)]]
C3 = [[(0, 2., 4), (3.5, .5, 3)], [(.5, 2.5, 3)], [(3., 1., 4)], [(.25, 1.75, 3)], [(0, 2.25, 4), (3.5, .5, 2)], [(.5, 2.75, 4)], [(2.75, 1.25, 3)], []]
FILL1 = "r:4 | r:4 | r:4 | r:4 | r:4 | r:4 | r:4 | r:2.25 Eb5:.25 F5:.25 Ab5:.25 G5:.5 C5:.5 |"
FILL2 = "r:2.75 C5+Eb5:.25 Bb4+Db5:.25 Ab4+C5:.25 G4+Bb4:.5 | r:4 | r:2.75 F5:.25 Ab5:.25 C6:.5 Bb5:.25 | r:4 | r:4 | r:1.75 Eb5:.25 G5:.25 Bb5:.25 C6:.5 G5:.5 Eb5:.5 | r:4 | r:2 Ab5:.25 G5:.25 Eb5:.25 C5:.25 D5:.5 Eb5:.5 |"
H16 = ['5272 5372 5272 5374', '5273 5272 5372 5.o2', '5272 5374 5272 5273', '5372 5272 5273 5372']
def drums(kit, b0, bars, sec, v=1.):
    K = {'A': ['9... ..7. .... .7..', '9..5 ..7. .... ....', '9... ..7. ..5. .7..', '9... .... .7.. ..6.'], 'B': ['9... ..7. ..7. ....', '9... ..7. .5.. ..7.', '9... ..7. ..7. ...4', '9..5 ..7. .... .7..']}['A' if sec == 'A' else 'B']
    S = ['.... 8..2 .2.. 8...', '..1. 8... .2.1 8..2', '.... 8.2. .1.. 8.1.', '...2 8..1 .3.. 8..3', '.1.. 8..2 ..1. 8...', '.... 8.1. .2.. 8.2.', '..2. 8..1 ...2 8...', '.... 8..2 .1.3 8...']
    for i in range(bars):
        b = b0+i*4; last = i % 8 == 7; mid = i % 8 == 3
        for vc, p in (('k', K[i % 4]), ('s', S[i % 8])):
            for j, c in enumerate(p.replace(' ', '')):
                if c != '.' and not (last and j >= 8): kit.hit(swung((b+j*.25)*2, R)/2, vc, int(c)/9*.9*v, hum=.0025)
        if sec == 'A':
            for j, c in enumerate(H16[(i+b0//4) % 4].replace(' ', '')):
                if c == '.' or (last and j >= 8): continue
                q = swung((b+j*.25)*2, R)/2; kit.hit(q, 'o' if c == 'o' else 'h', (.6 if c == 'o' else int(c)/9*.62)*v, hum=.0025, choke=.17 if c == 'o' else None)
        else:
            for j, c in enumerate(('6.4.6.5.6.4.6.5.', '6.5.6.4.6.436.5.')[i % 2]):
                if c != '.' and not (last and j >= 8): kit.hit(swung((b+j*.25)*2, R)/2, 'r', int(c)/9*.95*v, hum=.0025)
            if not last: [kit.hit(b+q, 'p', .4*v) for q in (1, 3)]
        if last:
            for j, c in enumerate(('s . s s 1 1 3 k'.split(), 's s . 1 . 3 3 3'.split(), '. s s s 1 . 3 3'.split())[(i//8+b0//32) % 3]):
                if c != '.': kit.hit(swung((b+2+j*.25)*2, R)/2, c, (.4+.055*j)*v, hum=.0025)
def build(end=None):
    p = Piece('08a', 'Sodium Lights', [(0, 126), (900, 126)], 128, tail=4); g = Pluck(p, 'gtr', 'egtr', -.12, rng=16, rel=.07); g.ham = True; bs = Pluck(p, 'bass', 'ebass', strings=OPEN['b'], rng=12, rel=.04); rh = Piano(p, 'rhodes', 'rhodes'); rl = Piano(p, 'rhodes2', 'rhodes'); kit = Kit(p, 'kit', .35)
    mt = Pluck(p, 'mute', 'egtr', .35, rng=16, rel=.04); tp = Bow(p, 'trumpet', 'trumpet', -.25, rng=16); tb = Bow(p, 'bone', 'trombone', .25, rng=16)
    def low(t, b0): bs.line(sw16(mel(t, b0, vel=.6), R), hum=.003)
    def tune(t, b0, v=.68, oct=False): 
        e = mel(t, b0, vel=v); g.line(sw16(e, R, p.T, .006), hum=.004)
        if oct: play_dry(rl, sw16(shift(e, 0, 12, -.16), R)) 
        return e
    def brass(t, b0, v=.7):
        for pl, w in zip((tp, tb), t): pl.play(sw16(mel(w, b0, vel=v), R), 'stac', hum=.003, rel=.05)
    # 1-4 bass hook and a closed hat; the Rhodes opens one eye
    h = chords("Fm9 Fm9 Dbmaj9 C7#9", 0); p.harm += h; low(L1+"Db2:.75> r:.5 Db2:.25. Ab1:.5 r:.25 F1:.25 Ab1:.5 C2:.5 B1:.5< | C2:.75> r:.5 C2:.25. E2:.5 r:.5 Bb1:.5 G1:.5 E1:.5< |", 0); c = stabs(h, 0, C0, v=.4); play_dry(rh, sw16(c, R, p.T, .01))
    for i in range(4):
        for j, q in enumerate(H16[i].replace(' ', '').replace('o', '4')):
            if q != '.' and not (i == 3 and j > 7): kit.hit(swung((i*4+j*.25)*2, R)/2, 'h', int(q)/9*.5, hum=.0025)
        [kit.hit(i*4+q, 'x', .5) for q in (1, 3) if not (i == 3 and q == 3)]; kit.hit(i*4, 'k', .72); kit.hit(i*4+1.5, 'k', .5)
    for j, q in enumerate('s . s 1 . 1 3 3'.split()): kit.hit(swung((14+j*.25)*2, R)/2, q, .35+.06*j) if q != '.' else None
    # 5-12 the tune, alone on top
    h = chords(A, 16); p.harm += h; e1 = tune(T1, 16); c1 = stabs(h, 16, C1, e1, .42); play_dry(rh, sw16(c1, R, p.T, .01)); low(BA, 16); drums(kit, 16, 8, 'A', .92); kit.hit(16, 'c', .5); play_dry(rl, sw16(mel(FILL1, 16, vel=.52), R))
    # 13-20 again with two new turns; the Rhodes talks back
    h = chords(A, 48); p.harm += h; e2 = tune(T2, 48, .7); c2 = stabs(h, 48, C2, e2, .45); play_dry(rh, sw16(c2, R, p.T, .01)); low(BA2, 48); drums(kit, 48, 8, 'A'); play_dry(rl, sw16(mel(FILL2, 48, vel=.6), R)); mu = "r:.5 C5:.25. r:.5 C5:.25. r:.25 Eb5:.25. r:1 C5:.25. r:.25 Bb4:.25. r:.25 | "
    mt.line(sw16(mel(mu*2+mu.replace('Eb5', 'F5')+mu.replace('C5', 'Db5').replace('Bb4', 'G4')+mu*2, 48, vel=.5), R), 'mute', hum=.003)
    # 21-28 long notes, ride cymbal; the fifth bar lifts everything a semitone
    h = chords(BB, 80); p.harm += h; e3 = tune(TB, 80, .74); c3 = stabs(h, 80, C3, e3, .45); play_dry(rh, sw16(c3, R, p.T, .008)); low(BC, 80); drums(kit, 80, 8, 'B', 1.05); kit.hit(80, 'c', .7); kit.hit(96, 'C', .75)
    brass(("r:3.25 Ab4:.25 r:.5 | r:3.25 G4:.25> r:.5 | r:3.25 C5:.25 r:.5 | r:1.25 C5:.25 r:.5 Eb5:.25> r:1.75 | r:3.25 A4:.25 r:.5 | r:3.25 G#4:.25> r:.5 | r:2.75 C#5:.25 r:.25 E5:.25> r:.5 | r:4 |", "r:3.25 Db4:.25 r:.5 | r:3.25 Db4:.25> r:.5 | r:3.25 G3:.25 r:.5 | r:1.25 F3:.25 r:.5 Ab3:.25> r:1.75 | r:3.25 D4:.25 r:.5 | r:3.25 D4:.25> r:.5 | r:2.75 G#3:.25 r:.25 B3:.25> r:.5 | r:4 |"), 80)
    # 29-32 the tune comes home in octaves with the brass, and stops dead
    h = chords("Fm9 Fm9 Dbmaj9:2 C7#9:2 Fm9:4", 112); p.harm += h; e4 = tune(TC, 112, .78, True); c4 = stabs(h, 112, [[(0, .5, 4), (2.75, .5, 4)], [(2.5, .25, 4), (3.25, .5, 3)], [], []], e4, .55); play_dry(rh, sw16(c4, R)); low(BD, 112); drums(kit, 112, 3, 'A', 1.1); kit.hit(112, 'C', .8); brass(("r:2.75 C5:.25> r:.25 Eb5:.25 r:.5 | r:2.75 C5:.25> r:.25 G4:.25 r:.5 | r:4 | C5:.5> r:3.5 |", "r:2.75 Ab3:.25> r:.25 G3:.25 r:.5 | r:2.75 Ab3:.25> r:.25 Eb4:.25 r:.5 | r:4 | Ab3:.5> r:3.5 |"), 112)
    kit.hit(124, 'k', .9); kit.hit(124, 'c', .8); voiced(rh, [dict(b=124, d=4, n=[56, 63, 67, 70], v=.6, f='~', g=[])], [124, 130])
    p.fade = 1.6; finish(g, bs, mt); checks(p, e1+e2+e3+e4, c1+c2+c3+c4, 32); checks(p, e1+e2, c1+c2, 16); return p
def mixit(p, **k):
    ms = 60/126*750; p.mix('gtr', 'lead', -20, eq=[('hp', 150, 0, .7), ('pk', 350, -1.5, .9), ('pk', 2800, -2.5, .8), ('hs', 6000, 3, .7)], fn=clean(3, ms, .3, .13, (0, 1, 3)), comp=(-19, 2, .008, .12), send=-15, verb='plate', room=-15, auto=hairpin((78, 0), (80, 2.6), (111, 2.6), (112, .5)))
    p.mix('rhodes', 'bed', -23, eq=[('hp', 120, 0, .7), ('pk', 280, -2, .9), ('hs', 3500, 3, .7)], fn=chain(chorus(), tremolo(5, .25)), sat=1.3, send=-19, verb='plate', room=-16); p.mix('rhodes2', 'lead', -24, eq=[('hp', 150, 0, .7), ('hs', 3500, 3, .7)], fn=tremolo(5, .1), sat=1.4, send=-16, verb='plate', room=-16)
    p.mix('bass', 'bed', -21, eq=[('hp', 36, 0, .7), ('pk', 85, 1, .8), ('pk', 280, -2.5, .9), ('pk', 1000, 3, .8), ('pk', 2600, 2, .8)], comp=(-19, 3.5, .012, .12), sat=1.4, send=None); p.mix('kit', 'rhythm', -21.5, eq=[('hp', 34, 0, .7), ('pk', 70, 2, 1), ('pk', 420, -3, .9), ('hs', 9000, 2.5, .7)], comp=(-18, 2.2, .018, .1, 4, .5), sat=1.4, send=-24, verb='plate', room=-15, wid=1.45)
    p.mix('mute', 'high', -29, eq=[('hp', 250, 0, .7), ('pk', 2500, 2, .8)], fn=clean(3), send=-20, verb='plate'); p.mix('trumpet', 'high', -27, eq=[('hp', 200, 0, .7), ('pk', 3000, -1.5, 1)], send=-14, verb='plate', room=-14); p.mix('bone', 'high', -27.5, eq=[('hp', 100, 0, .7)], send=-14, verb='plate', room=-14); return mixdown(p, **k)
if __name__ == '__main__': mixit(build())
