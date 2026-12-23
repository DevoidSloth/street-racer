"""BEFORE THE RAIN STOPS — home screen. F major, 76. Piano and clean guitar take turns, brushes, round bass, warm strings.
The theme's hook turns up in the major: leap a fifth, lean on the sixth, settle. Bars 5-72 loop without a seam."""
from parts import *
HA = "Fmaj9 C/E Dm9 Bbmaj9 F/A Gm9 Bbmaj7 Fadd9"; HB = "Bbmaj9 Am7 Gm9 C9sus4 Bbmaj9 Am7 Gm9 C9sus4:2 C9:2"; HC = "Dm9 Bbmaj7 F/A Cadd9 Dm9 Gm9 Bbmaj7 C9sus4"; HD = "Bbm9 Eb9sus4 Abmaj9 Dbmaj7 Gm7 C9sus4 Fmaj9 C9sus4"
MA = "F4:1 C5:1.5 D5:.5 C5:1 | G4:3 E4:.5 G4:.5 | F4:1 E5:1.5 F5:.5 E5:1 | D5:2 C5:1 A4:1 | C5:3 A4:.5 C5:.5 | Bb4:2 A4:1 G4:1 | F4:1.5 G4:.5 A4:1 C5:1 | A4:3 r:1 |"
MB = "D5:1.5 C5:.5 A4:2 | C5:1.5 A4:.5 G4:1 E4:1 | Bb4:1.5 A4:.5 G4:1 Bb4:1 | C5:3 r:1 | D5:1.5 F5:.5 A5:2 | G5:1.5 E5:.5 C5:2 | Bb4:1 D5:1 F5:1 A5:1~ | G5:3 r:1 |"
MC = "D4:1 A4:1.5 Bb4:.5 A4:1 | F4:3 E4:.5 F4:.5 | F4:1 C5:1.5 D5:.5 C5:1 | G4:3 A4:.5 Bb4:.5 | A4:1 F5:1.5 E5:.5 D5:1 | D5:1.5 C5:.5 Bb4:2 | A4:1 Bb4:1 D5:1 F5:1 | G5:3 r:1 |"
MD = "F5:2 Eb5:1 Db5:1 | C5:1.5 Db5:.5 Eb5:2 | C5:1.5 Bb4:.5 G4:1 Bb4:1 | Ab4:3 F4:1 | G4:1 D5:1.5 Eb5:.5 D5:1 | C5:2 G4:1 A4:1 | A4:1 E5:1.5 F5:.5 E5:1 | D5:3 r:1 |"
def bassline(p, bs, h, pats):
    """root on one, a fifth or an approach later in the bar; written per pattern: (offset, length, degree)"""
    for i, c in enumerate(h):
        r = 28+((c['bass']-28) % 12); r = r+12 if r < 31 else r; nx = h[(i+1) % len(h)]; n = 28+((nx['bass']-28) % 12); n = n+12 if n < 31 else n; f = r+7 if r < 38 else r-5; f = f if c['bass'] == c['root'] else r+((c['root']-r) % 12)-(12 if r+((c['root']-r) % 12) > 46 else 0); ap = n+(2 if n < r else -1 if (n-1) % 12 in (0, 2, 4, 5, 7, 9, 10, 11) else -2)
        for o, d, k in pats[i % len(pats)]:
            if o < c['d']: bs.line([dict(b=c['b']+o, d=min(d, c['d']-o), n=[{'r': r, 'f': f, 'o': r+12 if r+12 < 48 else r, 'a': ap}[k]], v=.52+(.06 if o == 0 else -.03), f='', g=[])])
def build(end=None):
    N = 72 if end is None else 24; p = Piece('home', 'Before the Rain Stops', [(0, 70), (12, 74), (16, 76), (400, 76)], N*4, tail=7); P = orchestra(p); pn = Piano(p, soft=1); kit = Kit(p, 'kit', .35, swing=.08); bs = Pluck(p, 'bass', 'ubass', 0, strings=OPEN['b'], rng=16, rel=.12); g = Pluck(p, 'gtr', 'stratn', .18, rel=.35, rng=20); ac = Pluck(p, 'nylon', 'nylon', -.25, rel=.3, rng=22); vc = Bow(p, 'cello', 'cello', .15)
    p.loop = [16, 288]; S1 = [[(0, 2.5, 'r'), (2.5, 1.4, 'f')], [(0, 2.9, 'r'), (3, .9, 'a')]]; S2 = [[(0, 1.5, 'r'), (1.5, .5, 'o'), (2, 1.4, 'f'), (3.5, .5, 'a')], [(0, 1.5, 'r'), (2, 1, 'f'), (3, .9, 'a')]]
    BR1 = {'k2': '6... .... ..4. ....', 'bs': '.... 5... .... 5..2', 'bh': '5.3. 4.3. 5.3. 4.33'}; BR2 = {'k2': '6... ...3 5... ....', 'bs': '.... 5..2 .2.. 5...', 'bh': '5.3. 4.3. 5.33 4.3.'}; RD = {'k2': '6... ..4. 5... ....', 'x': '.... 4... .... 4...', 'r': '5... 4.3. 5... 4.3.', 'p': '.... 4... .... 4...'}
    def drums(b0, bars, a, b, v=1.): [kit.bar(b0+i*4, a if i % 2 == 0 else b, v=v) for i in range(bars)]
    # --- 1-4: guitar alone, a chord letting go
    h = chords("Fmaj9:8 Bbmaj9:4 C9sus4:4", 0); p.harm += h; g.line(mel("F3:.5 C4 G4 A4 C5:2 | r:1 A4:.5 G4 E4:2 | Bb2:.5 F3 D4 A4 C5:2 | C3:.5 G3 Bb3 D4 F4:2 |", 0, vel=.42), ring=True, let=2); pn.play(mel("r:4 | r:2 E5:1 F5:1 | r:4 | r:2 D5:1 C5:1 |", 0, vel=.32), [0, 8, 12, 16], hum=.012)
    def sec(b0, hs, m, who, comp='pn', dr=None, bp=S1, st=None, mv=.5):
        h = chords(hs, b0); p.harm += h; v = voice(h, 4, 52, 70, skip_root=True)
        if who == 'pn': pn.play(mel(m, b0, vel=mv), pedal(h), hum=.012)
        if who == 'g': g.line(mel(m, b0, vel=mv+.05), let=.12, hum=.014)
        if who == 'oct': pn.play([{**e, 'n': [e['n'][0], e['n'][0]+12]} for e in mel(m, b0, vel=mv)], pedal(h), hum=.01)
        if comp == 'arp': pn.play(arp(h, ['0 2 3 4 5 4 3 2', '0 2 3 5 4 3 4 2'], .5, 41, .3), pedal(h), hum=.01)
        if comp == 'pn': [pn.play([dict(b=c['b']+o, d=d, n=x if k else x[1:], v=.30, f='~', g=[]) for o, d, k in (((0, 2.4, 1), (2.5, 1.4, 0)) if i % 2 == 0 else ((.5, 1.4, 1), (2, 1.9, 0))) if o < c['d']], pedal(h), hum=.012) for i, (c, x) in enumerate(zip(h, v))]
        if comp == 'ny': [ac.line([dict(b=c['b']+j*.5, d=.5, n=[([c['bass']+36+(12 if c['bass'] < 4 else 0)]+x)[int(q)]], v=.4+(.08 if j == 0 else 0), f='', g=[]) for j, q in enumerate('01324312' if i % 2 == 0 else '01234231') if j*.5 < c['d']], ring=True, let=1.2, hum=.01) for i, (c, x) in enumerate(zip(h, v))]
        if dr: drums(b0, 8, *dr)
        if bp: bassline(p, bs, h, bp)
        if st: strings(p, h, .36, hairpin((b0, st[0]), (b0+20, st[1]), (b0+32, st[2])), 52, 74, bass=False, parts=st[3] if len(st) > 3 else ('vl', 'va', 'vc'))
    # --- form: A piano | B guitar | A' with strings | C the hook in minor, cello | A nylon and piano | D far keys | B' octaves, full | A'' thinning back to the start
    sec(16, HA, MA, 'pn', 'arp', None, None); [kit.hit(16+b, 'bc', .3) for b in (24,)]
    sec(48, HB, MB, 'g', 'pn', (BR1, BR2, .8), S1)
    if end: 
        for x in (bs, g, ac): x.finish()
        return p
    ac.line(mel("r:3 C5:.5 D5:.5- | E5:2 r:2 | r:4 | r:2 F4:.5 A4 C5 E5 | r:4 | r:2.5 D5:.5 Bb4 G4 | r:4 | r:1 C5:.5 F4 G4 A4 C5:1 |", 80, vel=.45), ring=True, let=.6)
    sec(80, HA, MA.replace('F4:1 E5:1.5 F5:.5 E5:1', 'F4:.5 A4 E5:1.5 F5:.5 E5:1'), 'pn', 'pn', (BR1, BR2, .9), S2, (-8, -3, -6), .54)
    vc.play(mel(MC, 112, vel=.55, tr=-12), dyn=hairpin((112, -3), (132, 1), (144, -4))); sec(112, HC, "r:4 | r:2 D5:1 F5:1 | r:4 | r:1 E5:.5 G5 C6:2 | r:4 | r:2 D5:1 G5:1 | r:4 | r:1 F5:.5 D5 C5 Bb4 G4:1 |", 'pn', 'ny', (RD, RD, .8), S2, (-7, -1, -5), .36)
    sec(144, HA, MA, 'pn', 'ny', (BR2, BR1, .7), S1, (-12, -9, -10, ('va', 'vc')), .46)
    sec(176, HD, MD, 'g', 'arp', (RD, BR2, .85), S2, (-9, -2, -5), .52)
    sec(208, HB, MB, 'oct', 'ny', (BR2, RD, 1.), S2, (-5, 1, -4), .56); g.line(mel("r:3 F5:.5 E5- | E5:1 r:3 | r:2 D5:.5 F5 A5:1/ | G5:1 r:3 | r:4 | r:2.5 G4:.5 A4 C5 | r:4 | r:1 D5:.5 F5 G5:2 |", 208, vel=.5), let=.4)
    sec(240, HA, MA, 'g', 'arp', (BR1, BR1, .65), S1, (-6, -9, -14, ('va', 'vc')), .46)
    h = chords("Dm9 Am7 Bbmaj9 C9sus4", 272); p.harm += h; pn.play(mel("r:1 A4:1 E5:2 | r:1 G4:1 C5:2 | r:1 F4:1 C5:1 D5:1 | r:1 G4:.5 C5 D5:2 |", 272, vel=.40), pedal(h), hum=.012); pn.play(mel("D3+A3:4~ | A2+E3+G3:4~ | Bb2+F3:4~ | C3+G3+Bb3:4~ |", 272, vel=.3), pedal(h)); bassline(p, bs, h, [[(0, 3.8, 'r')]])
    for x in (bs, g, ac): x.finish()
    return p
def mixit(p, **k):
    p.mix('piano', 'bed', -20.5, eq=[('hp', 35, 0, .7), ('pk', 260, -1.5, .9), ('pk', 3500, 2, .8), ('hs', 7000, 3, .7)], comp=(-18, 1.6, .02, .2), send=-13, verb='warm'); p.mix('gtr', 'bed', -21, eq=[('hp', 100, 0, .7), ('pk', 380, -1.5, 1), ('hs', 4500, 1.5, .7)], fn=lambda x: delay(60/76*.75*1000, .3, .2)(np.repeat(amp(norm(x), 2, (1, 0, 1), 'open', 80, 1, 1)[:, None], 2, 1)), send=-11, verb='warm'); p.mix('nylon', 'bed', -25, eq=[('hp', 100, 0, .7), ('hs', 5000, 1.5, .7)], send=-13, verb='warm')
    p.mix('bass', 'bed', -24, eq=[('hp', 48, 0, .7), ('ls', 80, -4, .7), ('pk', 200, -2, .9), ('pk', 900, 2.5, .8)], comp=(-24, 5, .004, .12), send=-26); p.mix('kit', 'bed', -30.5, eq=[('hp', 48, 0, .7), ('ls', 90, -4, .7), ('pk', 400, -2, .9), ('hs', 7000, 3, .7)], comp=(-22, 3, .008, .1), send=-18, verb='warm'); p.mix('cello', 'bed', -22, eq=[('hp', 65, 0, .7), ('pk', 260, -2, 1)], send=-9, verb='warm'); mix_orch(p, 'bed', -27, -9, 'warm'); return mixdown(p, **k)
if __name__ == '__main__': import sys; mixit(build('a' if len(sys.argv) > 1 else None))
