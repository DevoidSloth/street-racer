"""LAST ONE TO LEAVE (garage, opening A). D flat, 66, a noir ballad for piano, double bass and stirred brushes.
Motif: a rising sixth, held, then a step down. The minor fourth and flat seventh (G flat minor, C flat) sigh and fall home in the A; in the bridge the same two chords open a door to E major."""
from jazz import *
RD, RP = .70, .62
IN = "Gbm9 Cb13 Gbm9 Cb13:2 Ab7b9:2"; A = "Dbmaj9:4 Gbmaj9:2 Cb13:2 Fm7:2 Bb7b9:2 Ebm9:4 Cm7b5:2 F7b9:2 Bbm9:2 Eb13:2 Ebm9:2 Ab7b9:2 Dbmaj9:4"; BR = "Gbmaj9:4 F#m9:2 B13:2 Emaj9:4 Emaj9:4"
T0 = "r:1 Ab4:.5 E5:1.5 C#5:1 | Eb5:2 r:2 | r:1 A4:.5 Ab5:1.5 E5:1 | Eb5:1.5 r:.5 C5:1 r:1 |"
TA = "r:1 Ab4:.5 F5:1.5 Eb5:.5 C5:.5 | Db5:1.5 r:.5 Ab4:1.5 r:.5 | r:.5 Bb4:.5 C5:.5 Ab5:1.5 F5:1 | Gb5:1 F5:1 r:2 | r:.5 Eb5:.5 Gb5:1 Eb5:.5 C5:.5 A4:1 | C5:2 r:2 | r:.5 Bb4:.5 Gb5:1 F5:.5 C5:.5 A4:1 | Ab4:2 r:2 |"
TB = "r:.5 Bb4:.5 Ab5:1.5 F5:.5 r:1 | r:.5 E5:.5 A5:1 G#5:1.5 r:.5 | r:.5 G#4:.5 B4:.5 G#5:1.5 F#5:.5 r:.5 | B5:3 r:1 |"
# left hand: written shells and inner voices (bar, offset, length, notes)
LH = [(0, 0, 4, 'F3+C4'), (1, 0, 1.5, 'F3+Bb3'), (1, 2, 1.5, 'Eb3+A3'), (2, 0, 2, 'Ab3+Eb4'), (2, 2.5, 1.5, 'D3+B3'), (3, 0, 2.5, 'Gb3+Db4'), (3, 2.5, 1.5, 'Bb3+Db4+F4'), (4, 0, 1, 'Bb3+Eb4'), (4, 2, 1, 'A3+Eb4'), (5, 0, 1, 'Ab3+Db4+F4'), (5, 2, 1.5, 'G3+Db4'), (6, .5, 1.5, 'Gb3+Db4'), (6, 2, 2, 'Gb3+C4'), (7, 0, 4, 'F3+C4'), (7, 2.5, 1.5, 'Eb4+F4')]
INN = "r:4 | r:4 | r:4 | r:2.5 Gb4:.5 Ab4:.5 Bb4:.5 | r:4 | r:2 G4:.5 F4:.5 Db4:1 | r:4 | r:2.5 C5:.5 Eb5:.5 Bb4:.5 |"
LB = [(0, 0, 2, 'F3+Bb3+Db4'), (0, 2.5, 1.5, 'Ab3+Db4'), (1, 0, 1.5, 'A3+E4'), (1, 2, 1.5, 'A3+D#4+F#4'), (2, 0, 4, 'G#3+D#4'), (2, 2.5, 1.5, 'B3+D#4'), (3, 0, 4, 'G#3+D#4+F#4'), (3, 1.5, 2.5, 'E4+G#4')]
BA = "Db2:1.5 Ab1:.5< F2:2 | Gb1:2 B1:1.5 E1:.5< | F1:2 Bb1:1.5 D2:.5< | Eb2:2 Bb1:1.5 Db2:.5< | C2:2 F1:1.5 A1:.5< | Bb1:2 Eb2:2 | Eb2:1.5 Bb1:.5< Ab1:1.5 C2:.5< | Db2:2 Ab1:1 F1:1< |"
BB = "Gb1:2 Db2:1.5 G1:.5< | F#1:2 B1:1.5 D#2:.5< | E2:2 B1:1 G#1:1 | E1:4 |"
def ev(L, b0, v): return [dict(b=b0+a*4+o, d=d, n=[m(x) for x in n.split('+')], v=v, f='', g=[]) for a, o, d, n in L]
def build(end=None):
    p = Piece('09a', 'Last One to Leave', [(0, 58), (12, 60), (16, 66), (56, 66), (60, 64), (64, 54)], 64, tail=6, ferm={3: .25, 7.5: .5, 11: .2, 15: .5}); R_ = Piano(p); L_ = Piano(p, 'left'); bs = Pluck(p, 'ubass', 'ubass', strings=OPEN['b'], rng=12, rel=.12); kit = Drums(p, 'brush', BRUSH, 22); st = Stir(p)
    def sing(t, b0, v, lag=(.038, .006)): 
        e = mel(t, b0, vel=v); q = [{**x, 'v': x['v']+(.04 if x['b'] % 1 else 0)} for x in lay(e, p.T, RP, *lag)]; R_.play(q, ped(b0), hum=.004); return e
    def ped(b0): return   sorted({c['b'] for c in p.harm if c['b'] >= b0} | {p.harm[-1]['b']+p.harm[-1]['d']})
    # 1-4 piano alone, out of time: the two sighing chords, twice, not resolved
    h = chords(IN, 0); p.harm += h; e0 = sing(T0, 0, .5, (0, 0)); L_.play(ev([(0, 0, 4, 'Gb2+E3+A3'), (0, 2.5, 1.5, 'C#4'), (1, 0, 4, 'B2+A3+C#4'), (1, 2, 2, 'E4'), (1, 2.5, 1.5, 'G#4'), (1, 3, 1, 'C#5'), (2, 0, 4, 'Gb2+E3+A3'), (3, 0, 2, 'B2+Eb3+A3'), (3, 2, 2, 'C3+Gb3+A3')], 0, .36), ped(0), hum=.012, spread=.02); bs.line([dict(b=15, d=1, n=[m('Ab1')], v=.5, f='', g=[])], let=.1)
    # 5-12 the tune, bass in two, stirs
    h = chords(A, 16); p.harm += h; e1 = sing(TA, 16, .62); c1 = ev(LH, 16, .34); L_.play(swing(c1, RP), ped(16), hum=.004); R_.play(swing(mel(INN, 16, vel=.36), RP), None, hum=.005); bs.line(swing(mel(BA, 16, vel=.58), RD), let=.08, hum=.003)
    st.bars(16, 8, .55, 2)
    for i in range(8):
        b = 16+i*4; [kit.hit(b+q, 'p', .3) for q in (1, 3)]; kit.hit(b, 'k', .13)
        for q, w in (((1, .3), (3, .32)), ((1, .28), (2.5, .16), (3, .33)), ((1, .3), (3, .3), (3.5, .18)), ((1, .32), (3, .28)))[i % 4]: kit.hit(swung(b+q, RD), 's' if q % 1 == 0 else 'e', w)
    # 13-16 the door to E major: the stir stops for one beat, the ride brush comes in, the phrase climbs to its top and stays there
    h = chords(BR, 48); p.harm += h; e2 = sing(TB, 48, .7); c2 = ev(LB, 48, .42); L_.play(swing(c2, RP), ped(48), hum=.004)
    R_.play(swing(mel("r:1 Db5+F5:1.5 r:1.5 | r:1 C#5+E5:1 B4+D#5:1.5 r:.5 | r:1.5 B4+D#5:1.5 r:1 | D#5+F#5:3 r:1 |", 48, vel=.44), RP, p.T, (.038, .006)), ped(48), hum=.004); bs.line(swing(mel(BB, 48, vel=.64), RD), let=.1, hum=.003)
    st.bars(49, 1, .6, 2, bar=3, beats=(0, 2)); st.bars(52, 3, .62, 3)
    for i in range(4):
        b = 48+i*4; [kit.hit(swung(b+q, RD), 'r', w) for q, w in (((0, .42), (1, .38), (1.5, .26), (2, .4), (3, .4), (3.5, .28)) if i < 3 else ((0, .44),))]; [kit.hit(b+q, 'p', .3) for q in (1, 3)]; kit.hit(b, 'k', .16)
    kit.hit(48, 'c', .4); kit.hit(60, 'c', .42)
    finish(bs); p.fade = 1.5; checks(p, e0+e1+e2, c1+c2, 16); checks(p, e1, c1, 8); report_drums(kit); return p
def mixit(p, **k):
    E = [('hp', 45, 0, .7), ('pk', 260, -2, .9), ('pk', 2500, 4, .7), ('hs', 6000, 4, .7)]; p.mix('piano', 'lead', -20, eq=E, send=-15, verb='plate', room=-13, wid=.7); p.mix('left', 'bed', -26, eq=E, send=-16, verb='plate', room=-13, wid=.7); p.mix('ubass', 'bed', -23.5, eq=[('hp', 36, 0, .7), ('pk', 220, -1.5, .9), ('pk', 850, 2, .8), ('pk', 2400, 3, .8)], comp=(-19, 2, .015, .15), room=-16, send=None)
    p.mix('brush', 'rhythm', -28.5, eq=[('hp', 40, 0, .7), ('pk', 400, -2, .9)], send=None, room=-13); p.mix('stir', 'rhythm', -28, eq=[('hp', 250, 0, .7), ('hs', 7000, 1, .7)], send=None, room=-14); return mixdown(p, target=-19.5, glue=(-10, 1.1), master=[('ls', 100, 1.5, .7)], **k)
if __name__ == '__main__': mixit(build())
