"""CORSA AL TRAMONTO — Porto Amalfa, signature. A minor and A major, a tarantella in six-eight. Nylon guitar strums the road, mandolin has the hook, violin has the view.
Hook squeezed into six-eight: A E F E, A G A G, A C B A."""
from parts import *
T1 = "A4:.5 E5:1 F5:.5 E5:1 | C5:1 B4:.5 C5:1.5 | A4:.5 G5:1 A5:.5 G5:1 | E5:1 D5:.5 E5:1.5 | A4:.5 C6:1 B5:.5 A5:1 | A5:1 G5:.5 F5:1 D5:.5 | D5:.5 C5 B4 G#4 B4 D5 | C5:1 B4:.5 A4:1.5 |"; HT = "Am F G C F Dm E7 Am"
T2 = "E5:1.5 G5:1 F5:.5 | E5:1 D5:.5 C5:1.5 | D5:1.5 F5:1 E5:.5 | D5:1 C5:.5 B4:1.5 | C5:1.5 E5:1 D5:.5 | C5:1 B4:.5 A4:1.5 | B4:.5 C5 D5 E5 D5 B4 | A4:3 |"; H2 = "C C G7 G7 Am F E7 Am"
CH = "C#5:2 E5:1 | A5:3_ | G#5:2 F#5:1 | E5:3_ | F#5:2 A5:1 | C#6:2 A5:1 | B5:3_ | B5:1.5 A5:.5 G#5:1 | C#5:2 E5:1 | A5:2 B5:1 | C#6:2 B5:1 | A5:3_ | F#5:2 D5:1 | E5:1.5 D5:1 B4:.5 | A4:3_ | A4:2 r:1 |"; HC = "A A E/G# E D D E7sus4 E7 A A F#m F#m D E7 A A"
RUN = "A4:.5- B4 C5 E5 C5 A4 | F4:.5 A4 C5 F5 C5 A4 | G4:.5 B4 D5 G5 D5 B4 | E5:.5- D5 C5 G4 C5 E5 | F5:.5- E5 F5 A5 F5 C5 | D5:.5 F5 A5 D6 A5 F5 | E5:.5- D5 B4 G#4 B4 D5 | C5:.5- B4 A4:2 | A4:.25 B4 C5:.5 E5 A5 E5 C5 | F5:.25 G5 A5:.5 F5 C5 A4 F4 | G5:.25 A5 B5:.5 G5 D5 B4 G4 | C5:.5 E5 G5 C6 G5 E5 | F5:.5 A5 C6- B5 A5 F5 | D5:.5 F5- E5 D5 A4 F4 | E4:.5 G#4 B4 D5 F5 E5 | A4:3 |"
ST = [(0, .9, 1, 0), (1, .5, .6, 1), (1.5, .9, .85, 0), (2.5, .5, .6, 1)]; ST2 = [(0, .5, 1, 0), (.5, .5, .5, 0), (1, .5, .65, 1), (1.5, .5, .9, 0), (2, .5, .5, 0), (2.5, .5, .65, 1)]
K1 = {'k': '9... ..8. ....', 's': '.... ..7. ....', 'h': '7.4. 5.7. 4.5.'}; K2 = {'k': '9... ..8. ..6.', 's': '.... ..8. ..2.', 'h': '7.4. 5.7. 4.5.'}; K3 = {'k': '9.6. ..9. ....', 's': '.... ..9. .2..', 'R': '8.5. 6.8. 5.6.'}; K4 = {'k': '9... ..9. ..8.', 's': '..2. ..9. ..5.', 'R': '8.5. 6.8. 5.6.'}
def build(end=None):
    p = Piece('amalfa_a', 'Corsa al Tramonto', [(0, 112), (12, 126), (22, 150), (24, 186), (160, 190), (520, 194), (534, 194), (540, 150), (552, 104)], 561, tail=6, bar=3, ferm={12: .35, 24: .15}); P = orchestra(p); ny = Pluck(p, 'nylon', 'nylon', -.3, rel=.12, rng=18); n2 = Pluck(p, 'nysolo', 'nylon', .05, rel=.12, rng=18); md = Mandolin(p); vn = Bow(p, 'violin', 'violin', -.05); bs = Pluck(p, 'ubass', 'ubass', strings=OPEN['b'], rng=14, rel=.06); kit = Kit(p, 'kit', .5); hd = Hits(p, 'hand', 'hand'); tk = Hits(p, 'impact', 'taiko')
    def strum(h, pat=ST, v=.62):
        for c in h:
            for k in range(int(c['d']//3)): [ny.strum(c['b']+k*3+o, d*.9, open_shape(c), v*s, up=u, ms=8 if s > .8 else 6) for o, d, s, u in pat]
    def perc(b0, bars, v=1., tam=True, caj=True, clap=False, cast=False):
        for i in range(bars):
            b = b0+i*3
            if tam: hd.pat(b, 'tamb1' if i % 2 else 'tamb2', '7.3.3.6.3.4.', v=.8*v, pan=.35)
            if caj: hd.pat(b, 'cajon', ['9..... 6..2..', '9...3. 6..23.'][i % 2], v=.75*v, pan=-.1)
            if clap: hd.pat(b, 'clap', ['......9.....', '......9...7.'][i % 2], v=.7*v, pan=.15)
            if cast and i % 4 == 3: hd.pat(b, 'cast', '7.5.7.777.7.', v=.6*v, pan=-.45)
    def low(h, pats=('r> _ . r _ 5', 'r> _ - 5 _ l'), v=.66): bs.line(degs(h, [q.replace(' .', ' -') for q in ([pats] if isinstance(pats, str) else pats)], .5, 28, v, bar=3))
    def third_below(ev, h): return inter(ev, h, False)
    # --- 1-8: a guitar on a wall above the sea
    p.harm += (h := chords("Am:3 F:3 G:3 E7:3 Am:3 Dm:3 E7:6", 0, 3)); ny.line(mel("A2:.5 E3 A3 C4 E4 A4 | F2:.5 C3 A3 C4 F4 A4 | G2:.5 D3 G3 B3 D4 G4 | E2:.5 B2 G#3 B3 D4 E4 | A2:.5 E3 C4 E4 A4 B4 | D3:.5 A3 D4 F4 A4 D5 | E2+B2+G#3+B3+E4:3 | r:3 |", 0, 3, vel=.5), ring=True, let=1.5, hum=.014); n2.line(mel("r:3 | r:1 A4:.5- B4 C5:1 | r:1 B4:.5- C5 D5:1 | {F5} E5:3 | r:1 C5:.5- D5 E5:1 | F5:1.5 E5:.25- D5 C5:.5 D5:.5 | {C5} B4:1.5 A4:.5 G#4:1 | r:1 B4:.25 C5 D5 E5 F5 G#5 A5 B5 |", 0, 3, vel=.55), hum=.014, let=.2)
    # --- 9-24: off. Mandolin twice, claps on the second pass
    h = chords(HT+' '+HT, 24, 3); p.harm += h; strum(h); md.line(mel(T1, 24, 3, vel=.68)); md.line(mel(T1.replace("C5:1 B4:.5 C5:1.5", "C5:.5 A4 B4 C5:1.5="), 48, 3, vel=.72)); perc(24, 8, .8, caj=False); perc(48, 8, .95, clap=True); low(h[8:]); hd.hit(24, 'cajon', .9)
    # --- 25-40: second strain, violin a third under the mandolin, then over it
    h = chords(H2+' '+H2, 72, 3); p.harm += h; strum(h, ST2, .6); low(h); perc(72, 16, .95, cast=True); m1 = mel(T2, 72, 3, vel=.66); md.line(m1); vn.play(third_below(m1, h), vel=-.06); m2 = mel(T2.replace("A4:3 |", "A4:2 r:1 |"), 96, 3, vel=.7); vn.play(shift(m2, 0, 12)); md.line(trem(third_below(shift(m2, 0, 12), h[8:]), p.T)); strings(p, h[8:], .42, hairpin((96, -8), (120, 0)), 50, 70, parts=('va', 'vc'), bass=False)
    # --- 41-56: hook on the violin, drums, the mandolin chases it half a bar behind
    h = chords(HT+' '+HT, 120, 3); p.harm += h; strum(h, ST2); low(h, ('r> _ r r _ 5', 'r> _ r 5 _ l')); perc(120, 16, .8, clap=True); beatbox(kit, 120, 16, [K1, K2], .8, bar=3, fill=['s - s 1 - 2', 's s 1 1 2 2 3 3']); vn.play(mel(T1, 120, 3, vel=.7)); vn.play(shift(mel(T1, 144, 3, vel=.74), 0, 0)); md.line(mel("r:3 | r:1.5 A4:.5 C5 F5 | r:3 | r:1.5 G4:.5 C5 E5 | r:3 | r:1.5 A4:.5 D5 F5 | r:3 | r:1.5 E5:.5 A5 E5 | "*2, 120, 3, vel=.6)); P['va'].play(ost(h[8:], '0 1 2', .5, 57, .56), dyn=hairpin((144, -6), (168, 1))); P['vc'].play(ost(h[8:], '0 - - 0 - -', .5, 45, .6), dyn=hairpin((144, -5), (168, 1)))
    # --- 57-72: the road opens on the water. A major, violins and solo violin, long lines
    def chorus(b0, tr=0, v=1., octv=False, ks=(K3, K4)):
        h = up(chords(HC, b0, 3), tr) if tr else chords(HC, b0, 3); p.harm += h; mm = mel(CH, b0, 3, vel=.68, tr=tr); strum(h, ST2, .62*v); low(h, ('r> _ r 5 _ r', 'r> _ 8 5 _ l'), .7); beatbox(kit, b0, 16, ks, v, bar=3, fill=['s s 1 1 2 3', 's s s s 1 1 2 2 3 3']); perc(b0, 16, .8*v, caj=False, clap=octv); vn.play(mm); P['vl'].play(mm); P['vl2'].play([{**e, 'f': '_'} for e in inter(mm, h, False)]); strings(p, h, .52, hairpin((b0, -2), (b0+48, 1)), 50, 70, parts=('va', 'vc', 'cb')); tk.hit(b0, 'odaiko', .7*v)
        md.line([{**e, 'f': '='} for e in inter([{**e, 'f': ''} for e in mm], h, True)], vel=-.12); return h
    chorus(168)
    # --- 73-88: nylon guitar alone with claps and bass, running
    h = chords(HT+' '+HT, 216, 3); p.harm += h; n2.line(mel(RUN, 216, 3, vel=.68), let=.1); low(h, ('r> . . 5 . .'.replace('.', '-'), 'r> - r 5 - l')); perc(216, 16, .8, tam=False, clap=True, cast=True); strum(h[8:], [(0, .5, .8, 0), (1.5, .5, .7, 0)], .5); strings(p, h[8:], .34, hairpin((240, -10), (264, 0)), 52, 74, bass=False)
    # --- 89-104: second strain, everybody, short bows
    h = chords(H2+' '+H2, 264, 3); p.harm += h; strum(h, ST2, .64); low(h, ('r> _ r r _ 5', 'r> _ r 5 _ l')); beatbox(kit, 264, 16, [K1, K2], .92, bar=3, fill=['s - s 1 - 2', 's s s s 1 1 2 2 3 3']); perc(264, 16, .85, caj=False); m1 = mel(T2, 264, 3, vel=.72); md.line(m1); vn.play(shift(m1, 0, 12)); m2 = shift(m1, 24); vn.play(shift(m2, 0, 12)); P['vl'].play(shift(m2, 0, 12)); md.line(third_below(shift(m2, 0, 12), h[8:])); P['va'].play(ost(h, '0 1 2 1 0 1', .5, 57, .58)); P['vc'].play(ost(h, '0 - 0 0 - -', .5, 45, .6)); P['vl2'].play(ost(h[8:], '0 1 2 3 2 1', .5, 64, .55))
    # --- 105-120: the sun touches the sea. Half speed under trembling mandolins
    h = chords("Dm9:6 Bbmaj7:6 F/A:6 Gm7:6 Dm9:6 Bbmaj7:6 E7sus4:6 E7:6", 312, 3); p.harm += h; md.line([{**e, 'f': '='} for e in mel("F5:4 E5:2 | D5:6 | C5:4 A4:2 | Bb4:4 D5:2 | F5:4 E5:2 | D5:4 F5:2 | A5:4 B5:2 | G#5:6 |".replace('|', ''), 312, 6, vel=.58)]); vn.play(mel("A5:3 D6:3~ | F5:6 | A5:3 C6:3~ | G5:4 Bb5:2 | A5:3 D6:3~ | F6:4 D6:2 | B5:6 | B5:4 D6:2 |", 312, 6, vel=.58), dyn=hairpin((312, -5), (340, 0), (360, 3))); ny.line([dict(b=c['b']+j*.5, d=.5, n=[ladder(c, 40)[int(k)]], v=.5+(.1 if j == 0 else 0), f='', g=[]) for c in h for j, k in enumerate('012343212343')], ring=True, let=1.5); strings(p, h, .42, hairpin((312, -8), (340, -2), (360, 3)), 50, 74); hd.pat(312, 'tamb1', '4') ; [hd.hit(312+i*6, 'cajon', .5) for i in range(8)]; tk.roll(342, 359.5, 'odaiko', .08, .8, .5)
    # --- 121-128: over the wall. Claps and snare on E
    h = chords("E7sus4 E7sus4 E7 E7 F F E7 E7", 360, 3); p.harm += h; strum(h, ST2, .7); low(h, 'r> r r r r r'); P['va'].play(ost(h, '0 1 2 1 0 1', .5, 57, .6), dyn=hairpin((360, -4), (384, 3))); P['vl2'].play(ost(h, '0 1 2 3 2 1', .5, 64, .6), dyn=hairpin((360, -6), (384, 3))); P['vl'].play(mel("B4:3_ | D5:3_ | E5:3_ | G#5:3_ | A5:3_ | C6:3_ | B5:3_ | D6:3_ |", 360, 3, vel=.6), dyn=hairpin((360, -6), (384, 4))); perc(360, 8, 1., clap=True)
    for i in range(8): kit.bar(360+i*3, {'k': '9... ..9. ....', 's': '4.4. 5.4. 4.5.' if i < 6 else '7777 7777 8888'}, v=.6+.05*i)
    n2.line(mel("r:3 | r:3 | r:3 | r:1.5 E5:.5 F5 G#5 | A5:.5- G5 F5 E5 F5 A5 | C6:.5- B5 A5 F5 A5 C6 | B5:.5- A5 G#5 F5 E5 D5 | E5:.25 F5 G#5 A5 B5 D6 E6:1.5 |", 360, 3, vel=.7), let=.05)
    chorus(384, 0, 1., False); chorus(432, 2, 1.06, True)
    # --- 161-178: the hook in B minor, flat out
    h = up(chords(HT+' '+HT, 480, 3), 2); p.harm += h; strum(h, ST2, .7); low(h, ('r> r r r 5 r', 'r> r r 5 8 l'), .74); beatbox(kit, 480, 16, [K4, K3], 1.05, bar=3, fill=['s 1 s 2 3 3', 's s s s 1 1 2 2 3 3 3 k+s']); perc(480, 16, 1., caj=False, clap=True, cast=True); m = mel(T1+' '+T1, 480, 3, vel=.76, tr=2); md.line(m); vn.play(m); P['vl'].play([e for e in m if e['b'] >= 504]); P['vl2'].play(ost(h, '0 1 2 3 2 1', .5, 64, .6)); P['va'].play(ost(h, '0 1 2 1 0 1', .5, 57, .6)); strings(p, h, .56, None, 50, 70, parts=('vc', 'cb')); tk.hit(480, 'odaiko', .8)
    # --- 177-187: four stops, one long look back, one chord
    H = up(chords("Am F Dm E7", 528, 3), 2); p.harm += H
    for i, c in enumerate(H): ny.strum(c['b'], .8, open_shape(c), .85); ny.strum(c['b']+1.5, .6, open_shape(c), .8); [kit.hit(c['b']+o, 'k', .95) for o in (0, 1.5)]; [kit.hit(c['b']+o, 's', .9) for o in (0, 1.5)]; kit.hit(c['b'], 'c', .8, choke=.4); hd.hit(c['b']+1.5, 'clap', .8); bs.line([dict(b=c['b']+o, d=.6, n=[28+((c['bass']-28) % 12)], v=.8, f='', g=[]) for o in (0, 1.5)]); P['vl'].play([dict(b=c['b']+o, d=.5, n=[n], v=.75, f='.', g=[]) for o in (0, 1.5) for n in [near(c['pcs'][0], 74)]])
    md.line(mel("r:2 F#5:.5 B5 | r:2 E5:.5 G5 | r:2 E5:.5 G5 | r:3 |", 528, 3, vel=.7)); p.harm += up(chords("Am F Dm E7", 540, 3), 2)+chords("Bm:9", 552, 3); n2.line(mel("B4:.5- C#5 D5 F#5 D5 B4 | G4:.5 B4 D5 G5 D5 B4 | E4:.5 G4 B4 E5 B4 G4 | F#4:.5 A#4 C#5 E5 G5 F#5 | B4:3 | r:3 | r:3 |", 540, 3, vel=.58), hum=.012, let=.4); vn.play(mel("r:3 | B5:3_ | G5:3_ | {G5} F#5:3_ | F#5:4.5_\\ |".replace('F#5:4.5_\\ |', 'F#5:3_ | F#5:3_ |'), 540, 3, vel=.5), dyn=hairpin((540, -6), (552, -4), (558, -14)), rel=.8); ny.strum(552, 6, [None, 47, 54, 59, 62, 66], .55, ms=45); bs.line([dict(b=552, d=6, n=[35], v=.6, f='', g=[])]); strings(p, chords("Bm:6", 552, 3), .3, hairpin((552, -8), (558, -18)), 50, 72)
    finish(ny, n2, md, bs); return p
def mixit(p, **k):
    mix_band(p, st={'kit': 'high', 'impact': 'high', 'nylon': 'bed', 'violin': 'lead', 'hand': 'rhythm', 'ubass': 'rhythm'}, lv={'hand': 1.5, 'nylon': 1, 'kit': -2}, verb='warm'); p.mix('nysolo', 'lead', -20, eq=[('hp', 110, 0, .7), ('pk', 2500, 1.5, .9), ('hs', 5000, 2.5, .7)], comp=(-19, 2, .006, .1), send=-11, verb='warm')
    for m, l in (('mando', -22), ('mando2', -24.5)): p.mix(m, 'lead', l, eq=[('hp', 260, 0, .7), ('pk', 500, -3, 1), ('pk', 2600, 3, .9), ('hs', 7000, 2.5, .7)], comp=(-18, 2, .004, .08), send=-12, verb='warm')
    mix_orch(p, {'vl': 'high', 'vl2': 'high', 'va': 'bed', 'vc': 'bed', 'cb': 'bed'}, -23.5, -9, 'warm'); return mixdown(p, **k)
if __name__ == '__main__': mixit(build())
