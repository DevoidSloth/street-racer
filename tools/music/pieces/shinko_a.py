"""WET NEON — Shinko, first track. E minor, 132. Palm-muted and delayed clean guitars, live kit, bass, piano, nervous strings.
Chorus stands on C D Bm Em; the hook (leap, lean, settle) stretched over two bars and thrown up an octave the second time."""
from parts import *
VERSE = "Em9 Em9 Cmaj7 Cmaj7 Am9 Am9 Bsus4 B7"
CH1 = "Cmaj7 D Bm7 Em Cmaj7 D Em G/B"; CH2 = "Cmaj7 D Bm7 Em Am9 D Em Em"
HOOK1 = "E4:1 B4:2 C5:.5 B4:.5 | A4:2.5 F#4:.5 G4:.5 A4:.5 | F#4:1~ D5:2 E5:.5 D5:.5 | B4:3 G4:.5 B4:.5 | E4:1 G5:2 F#5:.5 E5:.5 | F#5:1.5 E5:.5 D5:1 A4:1 | B4:1.5 A4:.5 G4:1 F#4:1 | D5:3 r:1 |"
HOOK2 = "E4:1 B4:2 C5:.5 B4:.5 | A4:2.5 F#4:.5 G4:.5 A4:.5 | F#4:1~ D5:2 E5:.5 D5:.5 | B4:3 G4:.5 B4:.5 | C5:1 E5:1 G5:1.5 F#5:.5 | A5:1.5 G5:.5 F#5:1 D5:1 | E5:4_ | E5:2 r:2 |"
R1 = ["E2:.5> E2:.25. E2. B2:.5. E2:.25. E2. G2:.5> E2:.25. E2. A2:.5. G2:.5.", "E2:.5> E2:.25. E2. B2:.5. E2:.25. E2. D3:.5> B2:.5. A2:.25. G2. F#2:.5."]
def riff(p8):
    """palm-muted part for the eight verse chords: same hand, new notes for each harmony"""
    a, b = R1; return [a, b, "C3:.5> C3:.25. C3. G3:.5. C3:.25. C3. E3:.5> C3:.25. C3. B2:.5. G2:.5.", "C3:.5> C3:.25. C3. G3:.5. C3:.25. C3. B3:.5> G3:.5. E3:.25. D3. B2:.5.", "A2:.5> A2:.25. A2. E3:.5. A2:.25. A2. C4:.5> A2:.25. A2. B3:.5. G3:.5.", "A2:.5> A2:.25. A2. E3:.5. A2:.25. A2. G3:.5> E3:.5. C3:.25. B2. A2:.5.", "B2:.5> B2:.25. B2. F#3:.5. B2:.25. B2. E3:.5> B2:.25. B2. F#3:.5. B2:.5.", "B2:.5> B2:.25. B2. F#3:.5. B2:.25. B2. D#3:.5> F#3:.5> B2:.25> C3> D3:.5>"][p8 % 8]
VB = ["E1:.5> E1. r E1 r:.5 E1:.25. E1. G1:.5 A1", "E1:.5> E1. r E1 r:.5 D2:.25 B1 A1:.5 G1", "C2:.5> C2. r C2 r:.5 C2:.25. C2. B1:.5 G1", "C2:.5> C2. r C2 r:.5 G1:.5 A1 B1", "A1:.5> A1. r A1 r:.5 A1:.25. A1. G1:.5 E1", "A1:.5> A1. r A1 r:.5 E2:.25 D2 C2:.5 A1", "B1:.5> B1. r B1 r:.5 B1:.25. B1. F#1:.5 B1", "B1:.5> B1. r B1 D#2:.5 F#2 B1:.25 A1 F#1:.5"]
G1 = {'k': '9..9 ..8. .9.. ..7.', 's': '.... 9..2 .2.. 9...', 'h': '7363 7363 7363 73.3', 'o': '.... .... .... ..7.'}; G2 = {'k': '9..9 ..8. .98. ....', 's': '..2. 9... .2.2 9..2', 'h': '7363 7363 7363 7363'}
C1 = {'k': '9... ..98 .... 98..', 's': '.... 9... .... 9...', 'b': '8... 7... 8... 7...', 'R': '..6. ..6. ..6. ..6.'}; C2 = {'k': '9.8. ..98 ..9. .8..', 's': '.... 9... ...2 9...', 'b': '8... 7... 8... 7...', 'R': '..6. ..6. ..6. ..6.'}
def build(end=None):
    p = Piece('shinko_a', 'Wet Neon', [(0, 132), (400, 132)], 392, tail=6); P = orchestra(p); pn = Piano(p); kit = Kit(p, 'kit', .55); bs = Pluck(p, 'bass', 'ebass', 0, strings=OPEN['b'], rng=14, rel=.06); cl = Pluck(p, 'clean', 'stratn', .1, rel=.3); pm = Pluck(p, 'mute', 'egtr', 0, rng=12, rel=.04); ld = Pluck(p, 'lead', 'stratb', 0, rng=14, rel=.12); rh = Pluck(p, 'rhy', 'egtr', 0, rng=12, rel=.08); im = Hits(p, 'impact', 'taiko')
    def groove(b0, bars, A, Bp, v=1., crash=True):
        for i in range(bars): kit.bar(b0+i*4, (A if i % 2 == 0 else Bp) if i % 8 != 7 else {k: x[:x.rfind(' ')]+' ....' if k in 'hbRo' else x for k, x in A.items()}, v=v)
        if crash: kit.hit(b0, 'c', .85)
    # --- 1-8: guitar in the rain, the delay plays the answers. A piano drops single notes; strings hold their breath
    CL = ["E4:.75 B4 F#4 B3 G4:.5 F#4", "E4:.75 B4 F#4 B3 D5:.5 B4", "E4:.75 B4 G4 C4 B4:.5 G4", "E4:.75 B4 G4 C4 F#4:.5 G4"]
    for i in range(8): cl.line(mel(CL[i % 4] if i < 7 else "D#4:.75 B4 F#4 B3 A4:.5 F#4", i*4, vel=.46+.02*i), ring=True, let=.7)
    pn.play(mel("r:4 | r:2 B5:1< E6:1< | r:4 | r:2 G5:1< B5:1< | r:4 | r:1 F#6:1 E6:1 B5:1 | E3+E2:4> | r:4 |", 0, vel=.4), [0, 8, 16, 24, 28, 32], hum=.01)
    pn.play(mel("G5:.5 F#5 E5 D#5 C5 B4 A4 F#4 |", 28, vel=.46))
    h0 = chords("Em:16 Cmaj7:8 Am9:4 B7:4", 0); P['vl'].play(mel("B4:16= | B4:8= | E5:4= | F#5:2= D#5:2= |", 0, vel=.35), dyn=hairpin((0, -14), (24, -6), (32, 3)), rel=.1); P['va'].play(mel("E4:16= | E4:8= | E4:4= | D#4:2= F#4:2= |", 0, vel=.35), dyn=hairpin((0, -14), (24, -6), (32, 3)), rel=.1)
    for i in range(4, 8): kit.bar(i*4, {'x': '..5. ..5. ..5. .5.5', 'k': '9... .... 7... ....' if i < 7 else '9... 9... 9.9. 9999', 'p': '.... 6... .... 6...'}, v=.6+.08*(i-4))
    kit.fill(30, 's s 1 1 2 2 3 3', .25, .6, .95)
    # --- 9-24: verse. Muted guitars left and right, bass locked to the kick, piano says the hook an octave up
    h = chords(VERSE, 32); p.harm += h0+h+chords(VERSE, 64)
    for r in range(2):
        b0 = 32+r*32; groove(b0, 8, G1, G2, .82+.06*r)
        for i in range(8): pm.line(mel(riff(i), b0+i*4, vel=.62), 'mute', ring=False); bs.line(mel(VB[i], b0+i*4, vel=.66))
        kit.fill(b0+31, ['s s 3 3', 's+3 s 1 2'][r], .25, .7, .98)
    pn.play(mel("E5+E4:1 B5+B4:2 C6+C5:.5 B5+B4:.5 | G5+G4:3 r:1 | E5+E4:1 G5+G4:2 A5+A4:.5 G5+G4:.5 | E5+E4:3 r:1 | r:1 C5:.5 E5 A5:1 B5:1 | C6:1.5 B5:.5 A5:1 G5:1 | F#5+E5:2 E5+B4:2 | D#5+B4:3 r:1 |", 32, vel=.6), pedal(h))
    P['vl'].play(ost(chords("Em Em Cmaj7 Cmaj7 Am7 Am7 Bsus4 B7", 64), '0 1 2 1 3 2 1 2', .5, 64, .62)); P['vl2'].play(ost(chords("Em Em Cmaj7 Cmaj7 Am7 Am7 Bsus4 B7", 64), '2 1 0 1 2 1 0 1', .5, 57, .55)); P['vc'].play(ost(chords("Em Em C C Am Am B B", 64), '0 - 0 0 - 0 0 0', .5, 45, .6))
    cl.line(mel("r:4 | r:2.5 B4:.5 D5:.5 E5:.5- | F#5:1/ E5:3 | r:4 | r:2.5 C5:.5 E5 G5- | A5:1/ G5:2 E5:1 | F#5:2 E5:2 | D#5:3 r:1 |", 64, vel=.6), ring=True, let=.5)
    # --- 25-40: chorus
    for r, (cc, hk) in enumerate(((CH1, HOOK1), (CH2, HOOK2))):
        b0 = 96+r*32; h = chords(cc, b0); p.harm += h; groove(b0, 8, C1, C2, .92+.05*r); im.hit(b0, 'odaiko', .75); ld.line(mel(hk, b0, vel=.7), let=.05); P['vl'].play(shift(mel(hk.replace('~', ''), b0, vel=.68), 0, 12 if r else 0), vel=0); P['vl2'].play(mel(hk.replace('~', ''), b0, vel=.6))
        strings(p, h, .5, None, 50, 70, parts=('va', 'vc', 'cb'))
        for i, c in enumerate(h):
            for k, dd, v in ((0, 1.5, .8), (1.5, 1.0, .72), (2.5, .5, .66), (3, 1, .74)): rh.strum(c['b']+k, dd*.95, power(c), v, up=k == 2.5, ms=7)
            r0 = 28+((c['bass']-28) % 12); q = [r0, r0, r0+12, r0, r0+7, r0, r0+12, r0+7] if i % 2 == 0 else [r0, r0, r0+7, r0+12, r0, r0+7, r0+10 if c['root'] in (4, 11, 9) else r0+7, r0+12]; bs.line([dict(b=c['b']+j*.5, d=.48, n=[n], v=.72+(.1 if j == 0 else 0), f='', g=[]) for j, n in enumerate(q)])
        pn.play(arp(h, ['0+3 4 5 6 5 4 5 6', '0+3 5 6 7 6 5 6 7'], .5, 40, .55), pedal(h)); kit.fill(b0+30, ['s 1 s 1 2 2 3 3', 's s 1 1 2 3 2+3 k+s'][r], .25, .65, 1.)
    if end: finish(cl, pm, ld, rh, bs); return p
    # --- 41-48: half time. The piano has the hook to itself, the guitar echoes it; nobody plays on the one
    h = chords("Am9 Bm7 Cmaj7 G/B Am9 Bm7 Cmaj7 D", 160); p.harm += h; pn.play(mel("E5:1 B5:2 C6:.5 B5:.5 | A5:3 r:1 | E5:1 G5:2 A5:.5 G5:.5 | D5:3 r:1 | E5:1 B5:2 C6:.5 B5:.5 | D6:2 A5:1 F#5:1 | G5:3 E5:1 | F#5:2 A5:2 |", 160, vel=.46), pedal(h)); pn.play(arp(h, '0 2 3 4', 1, 41, .34), pedal(h))
    strings(p, h, .4, hairpin((160, -8), (180, -3), (192, 0)), 52, 74, bass=False); cl.line(mel("r:3 E4:.5 G4 | D5:.75 B4 F#4 D4 B4:.5 F#4 | r:3 C5:.5 B4 | G4:.75 D5 B4 G4 D4:.5 G4 | r:3 E4:.5 G4 | D5:.75 B4 F#4 D4 B4:.5 F#4 | G4:.75 B4 E5 B4 G4:.5 B4 | A4:.75 D5 F#5 D5 A4:.5 D5 |", 160, vel=.46), ring=True, let=.6)
    beatbox(kit, 160, 8, [{'k': '7... .... ..6. ....', 'x': '.... .... 7... ....', 'r': '5.3. 4.3. 5.3. 4.3.'}, {'k': '7... ...5 .... ....', 'x': '.... .... 7... ..4.', 'r': '5.3. 4.3. 5.3. 4.3.'}], .8, crash=True); bs.line(degs(h, ['r _ _ _ - - 5 8', 'r _ _ _ - 5 r l'], .5, 28, .52)); im.hit(160, 'odaiko', .5)
    # --- 49-56: the climb. Toms, muted guitar on one string, seconds and violas tighten
    h = chords("Am9 Bm7 Cmaj7 D Am9 Bm7 Cmaj7 Bsus4:2 B7:2", 192); p.harm += h; pm.line(degs(h, 'r> r. r. r. 5> r. r. 8.', .5, 40, .6, 'root'), 'mute'); bs.line(degs(h, 'r r r r r r r l', .5, 28, .66)); P['vl2'].play(ost(h, '0 1 2 1 0 1 2 3', .5, 64, .6), dyn=hairpin((192, -8), (224, 2))); P['va'].play(ost(h, '0 0 1 0', .5, 57, .6), dyn=hairpin((192, -8), (224, 2)))
    P['vl'].play(mel("E5:4_ | F#5:4_ | G5:4_ | A5:4_ | B5:4_ | D6:4_ | E6:4_ | F#6:2 D#6:2 |", 192, vel=.6), dyn=hairpin((192, -9), (216, 0), (224, 3)))
    for i in range(8): kit.bar(192+i*4, {'k': '9... 9... 9... 9...', '3': '6.6. 66.6 6.6. 6.66' if i < 4 else '6.66 6.66 6.66 6666', '2': '..5. .... ..5. ..5.', 's': '.... .... .... ....' if i < 6 else '4.4. 5.5. 6.6. 7.7.' if i == 6 else '7777 7777 8888 9...'}, v=.6+.05*i)
    im.roll(216, 223, 'odaiko', .15, .9, .5); T2 = 2
    # --- 57-72: chorus a tone higher, twin guitars, violins on top, then the last pass with everything
    CC = [CH1, CH2]
    def chorus(b0, r, v=1., horns=True):
        h = [{**c, 'root': (c['root']+T2) % 12, 'bass': (c['bass']+T2) % 12, 'pcs': [(x+T2) % 12 for x in c['pcs']], 'name': c['name']+'(+2)'} for c in chords(CC[r], b0)]; p.harm += h; mm = mel([HOOK1, HOOK2][r], b0, vel=.72, tr=T2); beatbox(kit, b0, 8, [C1, C2], v, fill=['s 1 s 1 2 2 3 3', 's s s s 1 2 3 k+s'][r]); im.hit(b0, 'odaiko', .8)
        ld.line(mm, let=.05); P['vl'].play([{**e, 'f': e['f'].replace('~', '')} for e in shift(mm, 0, 12)]); P['vl2'].play([{**e, 'f': '_'} for e in inter(shift(mm, 0, 12), h, False)], vel=-.08); strings(p, h, .56, None, 50, 71, parts=('va', 'vc', 'cb')); powers(rh, h, [(0, 1.5, 1, 0), (1.5, 1, .9, 0), (2.5, .5, .82, 1), (3, 1, .95, 0)], .8); bs.line(degs(h, ['r> r 8 r 5 r 8 5', 'r> r 5 8 r 5 7 l'], .5, 28, .72)); pn.play(arp(h, ['0+3 4 5 6 5 4 5 6', '0+3 5 6 7 6 5 6 7'], .5, 40, .58), pedal(h))
        if horns: hn.play([dict(b=c['b'], d=c['d'], n=[near(c['pcs'][1 if i % 2 else 2], 57)], v=.6, f='_', g=[]) for i, c in enumerate(h)])
        return h
    hn = Bow(p, 'horn', 'horn', .25, [(0, 0, 0, 0, 0), (-3, .02, -.15, 6, -3)]); chorus(224, 0); chorus(256, 1)
    # --- 73-80: guitar solo over the verse, written out; the band drops to bass and kit for two bars, then grows
    vs = [{**c, 'root': (c['root']+T2) % 12, 'bass': (c['bass']+T2) % 12, 'pcs': [(x+T2) % 12 for x in c['pcs']], 'name': c['name']+'(+2)'} for c in chords(VERSE, 288)]; p.harm += vs; ld.line(mel("r:1 F#4:.5/ A4 C#5:1.5/ B4:.25 A4 | F#4:1.5 E4:.5 F#4:1/ A4:.5 B4 | C#5:.5- D5- C#5 A4 F#5:1.5/ E5:.5 | D5:.5 C#5 A4 F#4 A4:2~ | B4:.5 D5 F#5 A5 G#5:1/ F#5:.5 E5 | D5:.25 E5 F#5 E5 D5 B4 A4 F#4 B4:1.5/ C#5:.5 | F#5:.5 F#5 G#5:.5/ F#5 C#5:1 B4:1 | C#5:.25 E#5 G#5 B5 C#6:3/ |".replace('E#5', 'F5'), 288, vel=.76), let=.04)
    beatbox(kit, 288, 8, [G1, G2], .85, fill='s s 1 1 2 2 3 3', vend=1.); [pm.line(mel(riff(i), 288+i*4, vel=.62, tr=2), 'mute') for i in range(8)]; [bs.line(mel(VB[i], 288+i*4, vel=.68, tr=2)) for i in range(8)]; P['va'].play(ost(vs, '0 2 1 2', .5, 57, .55), dyn=hairpin((288, -10), (320, 0))); P['vc'].play(ost(vs, '0 - 0 0', .5, 45, .6), dyn=hairpin((288, -8), (320, 0)))
    chorus(320, 1, 1.05)
    # --- 89-97: the rain again. Same guitar, a tone up; three hits and the echo is all that is left
    for i in range(6): cl.line(mel(CL[[0, 1, 2, 3, 0, 1][i]], 352+i*4, vel=.5-.02*i, tr=2), ring=True, let=.7)
    beatbox(kit, 352, 4, [{'k': '9..9 ..8. .9.. ....', 'x': '.... 7... .... 7...', 'h': '6353 6353 6353 63.3'}], .75, crash=True); bs.line(degs(chords("F#m:4 F#m Dmaj7 Bm7", 352), 'r r - r - r r l', .5, 28, .6)); p.harm += chords("F#m9:8 Dmaj7:4 Bm9:4 F#m9:20", 352); pn.play(mel("r:2 C#6:1 F#6:1 | r:4 | r:2 A5:1 C#6:1 | r:4 | r:1 F#5:1 C#6:1.5 D6:.5 | C#6:2 A5:2 | F#5:4 | r:4 |", 352, vel=.4), [352, 360, 364, 368, 372, 376, 388]); P['vl'].play(mel("C#5:16= | C#5:8= |", 352, vel=.35), dyn=hairpin((352, -4), (376, -20)))
    for b in (376, 376.75, 377.5): kit.hit(b, 'k', .9); kit.hit(b, 'c', .8, choke=.35 if b < 377 else None); rh.strum(b, .5 if b < 377 else 6, [None, None, 42, 49, 54, None], .8, ms=6); bs.line([dict(b=b, d=.5 if b < 377 else 6, n=[30], v=.8, f='', g=[])])
    im.hit(377.5, 'odaiko', .8); finish(cl, pm, ld, rh, bs); return p
def mixit(p, **k):
    mix_band(p, verb='warm'); p.mix('clean', 'bed', -22, eq=[('hp', 160, 0, .7), ('pk', 400, -2, 1), ('hs', 5000, 2, .7)], fn=clean(4, 60/132*750, .42, .5), send=-13); p.mix('lead', 'lead', -20, pan=.05, fn=leadamp(25, 60/132*750), eq=[('hp', 200, 0, .7), ('pk', 3200, -1.5, 1)], send=-10)
    mix_orch(p, {'vl': 'lead', 'vl2': 'high', 'va': 'bed', 'vc': 'bed', 'cb': 'bed'}, -23.5, -10, 'warm'); return mixdown(p, **k)
if __name__ == '__main__': import sys; mixit(build('a' if len(sys.argv) > 1 else None))
