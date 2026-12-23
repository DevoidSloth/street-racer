"""SLIP ANGLE — main theme. D minor, later E minor. The hook: a leap, a lean past the note, a settle; each time the leap is wider (fifth, seventh, tenth)."""
from parts import *
A = "D4:1 A4:1.5 Bb4:.5 A4:1 | F4:3 E4:.5 F4:.5 | D4:1 C5:1.5 D5:.5 C5:1 | A4:3 G4:.5 A4:.5 | D4:1 F5:1.5 E5:.5 D5:1 | C5:2 A4:1 G4:1 | A4:1.5 G4:.5 F4:1 E4:1 |"
A1 = A+" E4:2 D4:1 C#4:1 |"; A2 = A+" D4:4 |"
HA = "Dm Bbmaj7 Gm9 F/A Bbmaj7 C/E Gm9"; HA1 = HA+" A7sus4:3 A7:1 |"; HA2 = HA+" Dm:4 |"
C = "D5:1.5 C5:.5 F5:2 | E5:1.5 D5:.5 G5:2 | A5:2 G5:1 E5:1 | F5:1.5 E5:.5 D5:2 | D5:1.5 C5:.5 F5:2 | G5:1.5 F5:.5 D5:2 | E5:2 D5:2 | C#5:3 r:1 |"
HC = "Bbmaj7 C Am7 Dm Bbmaj7 Gm7 A7sus4 A7"
def build(end=None):
    p = Piece('theme', 'Slip Angle', [(0, 69), (16, 70), (80, 74), (112, 76), (124, 70), (127, 60), (128, 88), (188, 90), (192, 82), (220, 80), (224, 90), (284, 92), (297, 88), (299, 80), (300, 60), (308, 58), (316, 44)], 316, tail=7, ferm={16: .25, 79: .35, 126: .5, 127: .4, 300: .4})
    P = orchestra(p); pn = Piano(p); vn = Bow(p, 'violin', 'violin', -.08, glide=.06); vc = Bow(p, 'cello', 'cello' if B.get('cello', {}).get('sus', {}).get('s') else 'celli', .12)
    # --- 1-4: one hand, the hook half remembered
    pn.play(mel("D4:1 A4:3< | r:1 A3:1 D4:1 E4:1 | D4:1 A4:1.5 Bb4:.5 A4:1 | F4:4 |", 0, vel=.36), [0, 8, 16], hum=.012)
    pn.play(mel("r:2 [D3+A3]:2 | [D3+A3]:4~ | r:2 [Bb2+F3]:2 | [Bb2+F3]:4 |", 0, vel=.26), [0, 4, 8, 12, 14, 16], hum=.012)
    # --- 5-12: the whole melody, left hand in slow eighths
    h = chords(HA1, 16); p.harm += h; pn.play(shift(mel(A1, 16, vel=.50), 0), pedal(h), hum=.010); pn.play(arp(h, ['0 1 2 3 4 3 2 1', '0 1 2 3 4 3 2 3'], .5, 38, .30), pedal(h), hum=.010)
    pn.play(mel("r:4 | r:2 D4:1 Bb3:1 | r:4 | r:2 C4:1 F4:1 | r:4 | r:2 E4:2 |", 16, vel=.28), pedal(h))
    # --- 13-20: solo violin sings it low; piano answers above; strings breathe in at 17
    h = chords(HA2, 48); p.harm += h; d = hairpin((48, -3), (56, 0), (64, -1), (72, 2), (78, 0), (80, -4)); vn.play(mel(A2.replace('D4:1 C5:1.5', 'D4:1 C5:1.5~').replace('D4:1 F5:1.5', 'D4:1 F5:1.5~'), 48, vel=.62), dyn=d)
    pn.play(arp(h, ['0 1 2 3 4 3 2 3', '0 2 3 4 5 4 3 2'], .5, 38, .33), pedal(h), hum=.008)
    pn.play(mel("r:3 D5:.5 F5:.5 | A5:1.5 F5:.5 D5:2 | r:3 Bb4:.5 D5:.5 | F5:2 C5:2 | r:3 A5:1 | G5:2 E5:2 | r:2 Bb4:1 D5:1 | F5:1 E5:1 D5:1 A4:1 |", 48, vel=.34), pedal(h))
    strings(p, h[4:], .34, hairpin((64, -9), (72, -3), (80, 0)), 50, 72, bass=False)
    # --- 21-28: the chorus, strings carry, violin an octave over, horns underneath
    h = chords(HC, 80); p.harm += h; d = hairpin((80, -2), (88, 1), (96, 0), (104, 3), (108, 2), (112, -8)); hn = Bow(p, 'horn', 'horn', .25, [(0, 0, 0, 0, 0), (-3, .02, -.15, 6, -3)])
    P['vl'].play(mel(C, 80, vel=.62), dyn=d); vn.play(mel(C, 80, vel=.66), dyn=hairpin((80, 0), (96, 1.5), (104, 2), (112, -8))); strings(p, h, .5, d, 50, 72, parts=('va', 'vc', 'cb'))
    vc.play(mel("D3:2 F3:2 | G3:3 E3:1 | C4:2 A3:1 G3:1 | A3:2 F3:2 | Bb3:2 A3:2 | G3:2 Bb3:2 | A3:2 G3:2 | E3:3 r:1 |", 80, vel=.55), dyn=d)
    hn.play(mel("F3:4 | G3:4 | G3:4 | F3:2 A3:2 | F3:4 | G3:4 | A3:4 | A3:3 r:1 |", 80, vel=.4), dyn=d)
    pn.play(arp(h, ['0+2 3 4 5 6 5 4 3', '0+2 4 5 6 5 4 3 4'], .5, 34, .44), pedal(h)); T = Hits(p, 'orch', 'orch'); T.hit(80, 'susp', .35); T.hit(112, 'susp', .3); D = Hits(p, 'bd', 'taiko'); D.hit(80, 'odaiko', .45); D.hit(96, 'odaiko', .5); D.roll(108, 111, 'odaiko', .1, .5)
    # --- 29-32: everything stops; piano alone with the leap, then one beat of nothing
    h = chords("Dm Bbmaj7 Gm9 A7sus4:2 A7:2", 112); p.harm += h; pn.play(mel("r:1 A5:2< Bb5:.5 A5:.5 | F5:4 | D5:1 C6:1.5 D6:.5 C6:1 | A5:2 r:2 |", 112, vel=.36), pedal(h)[:-1]+[126.5], hum=.012); pn.play(mel("[D3+A3]:4~ | [Bb2+F3+D4]:4~ | [G2+D3+Bb3]:4~ | [A2+E3]:2~ r:2 |", 112, vel=.28), pedal(h)[:-1]+[126.5])
    if end: return p
    kit = Kit(p, 'kit', .6); bs = Pluck(p, 'bass', 'ebass', strings=OPEN['b'], rng=14, rel=.06); rh = Pluck(p, 'rhy', 'egtr', rng=12, rel=.08); ld = Pluck(p, 'lead', 'stratb', rng=14, rel=.12); st = Pluck(p, 'steel', 'steel', .1, rel=.2, rng=18); tb = Bow(p, 'bone', 'trombone', .3)
    H1 = {'k': '9... ..8. .... ..7.', 's': '.... .... 9... ....', 'R': '7... 6... 7... 6...'}; H2 = {'k': '9... ..8. ..8. ....', 's': '.... .... 9... ..3.', 'R': '7... 6... 7... 6.6.'}; F1 = {'k': '9..8 .... ..9. .8..', 's': '.... 9... .2.. 9...', 'R': '7.6. 7.6. 7.6. 7.6.'}; F2 = {'k': '9..8 ..8. ..9. ....', 's': '.... 9..2 .2.. 9..2', 'R': '7.6. 7.6. 7.6. 7.6.'}
    # --- 33-40: the band falls in, half time under the melody: guitar and violins in octaves
    def full(b0, hs, m, pats, v=1., tr=0, fill='s s 1 1 2 2 3 3', top=12, chop=None, pianos=True):
        h = chords(hs, b0); h = [{**c, 'root': (c['root']+tr) % 12, 'bass': (c['bass']+tr) % 12, 'pcs': [(x+tr) % 12 for x in c['pcs']], 'name': c['name']+(f'(+{tr})' if tr else '')} for c in h]; p.harm += h; mm = mel(m, b0, vel=.68, tr=tr)
        beatbox(kit, b0, 8, pats, v, fill=fill); D.hit(b0, 'odaiko', .7); ld.line(mm, let=.05); P['vl'].play(shift(mm, 0, top), dyn=hairpin((b0, 0), (b0+20, 2), (b0+32, 1))); strings(p, h, .56, None, 50, 71, parts=('va', 'vc', 'cb'))
        powers(rh, h, chop or [(0, 1.9, 1, 0), (2, 1.4, .9, 0), (3.5, .5, .8, 1)], .74*v); bs.line(degs(h, ['r> _ r r - r 5 l', 'r> _ r r - 8 7 5'] if chop is None else ['r> r 8 r 5 r 8 5', 'r> r 5 8 r 5 7 l'], .5, 28, .68))
        if pianos: pn.play(arp(h, ['0+3 4 5 6 5 4 5 6', '0+3 5 6 7 6 5 6 7'], .5, 38, .54), pedal(h))
        return h
    h = full(128, HA1, A1, [H1, H2], .9, fill='- - s s 1 2 3 3'); hn.play(mel("D3:2 F3:2 | D3:2 F3:2 | G3:2 Bb3:2 | A3:4 | F3:2 Bb3:2 | G3:4 | Bb3:2 A3:2 | G3:2 E3:2 |", 128, vel=.5))
    h = full(160, HA2, A2, [F1, F2], .95); vn.play(mel("r:2 D6:1 C6:1 | A5:4 | r:2 D6:1 F6:1 | C6:4 | r:2 F6:1 E6:1 | C6:2 G5:2 | D6:1.5 C6:.5 Bb5:2 | A5:4 |", 160, vel=.62)); hn.play(mel("A3:4 | Bb3:2 D4:2 | D4:2 Bb3:2 | C4:4 | D4:2 Bb3:2 | C4:4 | D4:2 Bb3:2 | A3:4 |", 160, vel=.5))
    # --- 49-56: let go. Cello sings the chorus line inside out while the ground moves up a tone
    h = chords("Bbmaj7 C Am7 Dm Gm9 A7/C# Dm Cmaj7:2 B7:2", 192); p.harm += h; vc.play(mel("D3:1 F3:1.5 G3:.5 A3:1~ | G3:3 E3:1 | C4:1.5 B3:.5 A3:1 G3:1 | F3:2 A3:2~ | D4:1.5 C4:.5 Bb3:2 | E4:1.5~ D4:.5 C#4:1 A3:1 | F4:2~ E4:1 D4:1 | E4:2 D#4:2 |", 192, vel=.66), dyn=hairpin((192, -2), (212, 2), (224, 3)))
    pn.play(arp(h, ['0 2 3 4 5 4 3 2', '0 2 4 5 6 5 4 3'], .5, 38, .38), pedal(h)); pn.play(mel("r:2 A5:1 F5:1 | r:4 | r:2 G5:1 E5:1 | r:4 | r:2 Bb5:1 A5:1 | r:4 | r:2 A5:1 D6:1 | G5:2 F#5:2 |", 192, vel=.36), pedal(h)); strings(p, h, .42, hairpin((192, -10), (212, -3), (223, 3)), 52, 76, bass=False)
    D.roll(216, 223.5, 'odaiko', .1, .85, .25); beatbox(kit, 208, 4, [{'k': '7... .... 5... ....', 'x': '.... .... 7... ....', 'r': '5... 4... 5... 4...'}], .7, crash=False, fill='s s s s 1 1 2 2 3 3 3 3', every=4); bs.line(degs(h[4:], 'r _ _ _ _ _ 5 l', .5, 28, .5))
    # --- 57-72: the chorus, twice, in E minor. Second time the hook itself rides underneath in the horns
    ch = [(0, 1.5, 1, 0), (1.5, 1, .9, 0), (2.5, .5, .82, 1), (3, 1, .95, 0)]; h = full(224, HC, C, [F1, F2], 1., 2, chop=ch, top=0); vn.play(shift(mel(C, 224, vel=.66, tr=2), 0, 0)); T.hit(224, 'clash', .6); st.finish()
    h = full(256, HC, C, [F2, F1], 1.05, 2, 's 1 s 1 2 2 3 3', chop=ch, top=12 if False else 0); vn.play([{**e, 'f': '_'} for e in inter(mel(C, 256, vel=.66, tr=2), h)]); hk = mel("E3:1 B3:1.5 C4:.5 B3:1 | F#3:3 E3:.5 F#3:.5 | E3:1 D4:1.5 E4:.5 D4:1 | B3:3 A3:.5 B3:.5 | E3:1 G4:1.5 F#4:.5 E4:1 | D4:2 B3:1 A3:1 | B3:4 | A3:3 r:1 |", 256, vel=.66); hn.play(hk); tb.play(shift(hk, 0, -12), vel=-.05); T.hit(256, 'clash', .75)
    # --- 73-75: the leap once more, everybody, then the floor goes
    h = chords("Em Cmaj7 Am9", 288); p.harm += h; u = mel("E4:1 B4:1.5 C5:.5 B4:1 | G4:3 F#4:.5 G4:.5 |", 288, vel=.8); ld.line(u, let=.05); P['vl'].play(shift(u, 0, 12)); P['vl2'].play(u); vn.play(shift(u, 0, 12)); strings(p, h[:2], .65, hairpin((288, 1), (296, 3)), 50, 71, parts=('va', 'vc', 'cb')); beatbox(kit, 288, 2, [{'k': '9... 9... 9... ....', '3': '.... ..6. .... 6666', 'R': '8... 8... 8... 8...'}], 1.); powers(rh, h[:2], [(0, 3.9, 1, 0)], .85); bs.line(degs(h[:2], 'r _ _ _ _ _ _ _', .5, 28, .75)); hn.play(shift(u, 0, -12)); pn.play(arp(h[:2], '0+3 4 5 6 7 6 5 4', .5, 38, .62), pedal(h[:2]))
    ld.line(mel("E4:1 G5:2.8/ |".replace(' |', ' r:.2 |'), 296, vel=.85)); P['vl'].play(mel("E5:1 G6:3_ |", 296, vel=.8)); vn.play(mel("E5:1 G6:3_ |", 296, vel=.8)); strings(p, h[2:], .7, None, 50, 71, parts=('va', 'vc', 'cb')); powers(rh, h[2:], [(0, 3.6, 1, 0)], .85); bs.line(mel("A1:3.6 r:.4 |", 296, vel=.8)); kit.hit(296, 'k', 1.); kit.hit(296, 'c', .95); kit.hit(296, 'C', .9); D.hit(296, 'odaiko', .95); D.hit(300, 'odaiko', .6)
    # --- 76-79: one piano. The lean becomes a major sixth, and it is morning
    h = chords("Cmaj9 G/B Em9 Eadd9", 300); p.harm += h; pn.play(mel("r:1 E5:3< | r:1 D5:1 B4:2 | E4:1 B4:1.5 C#5:.5 B4:1 | G#4:4~_ |", 300, vel=.36), [304, 308, 310, 324], hum=.014); pn.play(mel("C3+G3+E4:4~ | B2+G3+D4:4~ | E3:2 E3+B3:2~ | E2+B2+F#3+B3:4~ |", 300, vel=.28), [304, 308, 310, 324], hum=.014); vn.play(mel("r:4 | r:4 | r:4 | B5:4_ |", 300, vel=.25), dyn=hairpin((312, -14), (314, -8), (316, -16)), rel=1.2)
    finish(bs, rh, ld); return p
def mixit(p, **k):
    mix_band(p); p.mix('piano', 'bed', -20.5, eq=[('hp', 32, 0, .7), ('pk', 240, -1.5, .9), ('pk', 3200, 1.5, .8), ('hs', 8000, 2.5, .7)], send=-15, comp=(-18, 1.6, .02, .2), auto=lambda b: 2.5 if b < 80 or 112 < b < 128 or b > 300 else 0 if b < 128 or 192 < b < 224 else -3.5); p.mix('horn', 'bed', -24, eq=[('hp', 90, 0, .7)], send=-7); p.mix('orch', 'bed', -29, send=-8); p.mix('bd', 'bed', -25, eq=[('hp', 38, 0, .7)], send=-9); mix_orch(p, 'bed', -22.5)
    return mixdown(p, **k)
if __name__ == '__main__': import sys; mixit(build('a' if len(sys.argv) > 1 else None))
