"""Scan the downloaded sample libraries once: measure onset, level, true pitch and a loop for every sample, write bank.json.
Usage: python -I bank.py <scratch dir> [instrument ...]   (the scratch dir holds dl/ from fetch.py)"""
import sys, os, re, json, glob
import numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
PC = {'c':0,'d':2,'e':4,'f':5,'g':7,'a':9,'b':11}
NOTE = r'([A-Ga-g])([#sb]?)(-?\d)'
def n2m(l, acc, o): return PC[l.lower()] + (1 if acc in ('#','s') else -1 if acc == 'b' else 0) + 12*(int(o)+1)
V, L = 'VSCO-2-CE/', 'VCSL/'
S = L+'Chordophones/'; I = L+'Idiophones/Struck Idiophones/'; M = L+'Membranophones/Struck Membranophones/'
# instrument: {articulation: (glob, regex with groups note / v / rr, kind)}   kind: sus = bowed or blown, dec = decays, un = unpitched
G = {
 'piano': {'n': ('SalamanderGrandPiano/Samples/*v*.flac', r'^'+NOTE+r'v(?P<v>\d+)', 'dec'), 'rel': ('SalamanderGrandPiano/Samples/rel*.flac', r'^rel(?P<k>\d+)', 'un')},
 'upright': {'n': (S+'Zithers/Upright Piano, Knight/Sustains/*.wav', r'vl(?P<v>\d)_rr\d_'+NOTE, 'dec')},
 'rhodes': {'n': ('jlearman.jRhodes3d/jRhodes3d-st/*.flac', r'A_(?P<m>\d+)__\w+?_(?P<v>\d)', 'dec')},
 'violins': {'sus': (V+'Strings/Violin Section/susVib/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus'), 'spic': (V+'Strings/Violin Section/Spic/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec'), 'trem': (V+'Strings/Violin Section/Trem/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'pizz': (V+'Strings/Violin Section/Pizz/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec')},
 'violas': {'sus': (V+'Strings/Viola Section/susvib/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus'), 'spic': (V+'Strings/Viola Section/spic/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec'), 'trem': (V+'Strings/Viola Section/trem/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'pizz': (V+'Strings/Viola Section/pizz/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec')},
 'celli': {'sus': (V+'Strings/Cello Section/susvib/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus'), 'spic': (V+'Strings/Cello Section/spic/*.wav', NOTE+r'_v(?P<v>\d)_RR(?P<rr>\d)', 'dec'), 'trem': (V+'Strings/Cello Section/trem/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'pizz': (V+'Strings/Cello Section/pizzT/*.wav', NOTE+r'_v(?P<v>\d)_RR(?P<rr>\d)', 'dec')},
 'bassi': {'sus': (V+'Strings/Solo Contrabass/SusVib/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus'), 'spic': (V+'Strings/Solo Contrabass/Spic/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec'), 'pizz': (V+'Strings/Solo Contrabass/Pizz/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec')},
 'violin': {'sus': (V+'Strings/Solo Violin/Arco Vib/*.wav', r'Vib_'+NOTE+r'_(?P<v>p|f)', 'sus'), 'spic': (V+'Strings/Solo Violin/spic/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec'), 'trem': (V+'Strings/Solo Violin/Trem/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'pizz': (V+'Strings/Solo Violin/Pizz/*.wav', r'Pizz_'+NOTE+r'_(?P<v>p|f)_RR(?P<rr>\d)', 'dec')},
 'cello': {'sus': ('karoryfer-bigcat.cello/Samples/sus/*.wav', r'^'+NOTE+r'_(?P<v>p|mp|mf|f)_(?P<s>[a-g])', 'sus'), 'spic': ('karoryfer-bigcat.cello/Samples/staccato/*.wav', r'^'+NOTE+r'_(?P<v>p|mp|mf|f)_?(?P<rr>\d)', 'dec'), 'pizz': ('karoryfer-bigcat.cello/Samples/pizzcato/*.wav', r'^'+NOTE+r'_(?P<rr>\d)', 'dec')},
 'harp': {'n': (S+'Composite Chordophones/Concert Harp/*.wav', NOTE+r'_?(?P<v>pp|p|mp|mf|f|ff)?', 'dec')},
 'horn': {'sus': (V+'Brass/F Horn/sus/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus'), 'stac': (V+'Brass/F Horn/stac/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec')},
 'trombone': {'sus': (V+'Brass/Tenor Trombone/sus/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus'), 'stac': (V+'Brass/Tenor Trombone/stac/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec')},
 'trumpet': {'sus': (V+'Brass/Trumpet/sus/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'vib': (V+'Brass/Trumpet/susvib/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'stac': (V+'Brass/Trumpet/stac/*.wav', NOTE+r'_v(?P<v>\d)_rr(?P<rr>\d)', 'dec'), 'harm': (V+'Brass/Trumpet/harmonM-sus/*.wav', NOTE+r'(?:_v(?P<v>\d))?', 'sus'), 'str': (V+'Brass/Trumpet/straightM-sus/*.wav', NOTE+r'(?:_v(?P<v>\d))?', 'sus')},
 'tenor': {'sus': (L+'Aerophones/Reed Aerophones/Tenor Saxophone/Non-Vibrato/*.wav', NOTE+r'_vl(?P<v>\d)', 'sus'), 'vib': (L+'Aerophones/Reed Aerophones/Tenor Saxophone/Vibrato/*.wav', NOTE+r'(?:_vl?(?P<v>\d))?', 'sus'), 'stac': (L+'Aerophones/Reed Aerophones/Tenor Saxophone/Staccato/*.wav', NOTE+r'_vl(?P<v>\d)_rr(?P<rr>\d)', 'dec')},
 'tuba': {'sus': (V+'Brass/Tuba/sus/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus')},
 'flute': {'sus': (V+'Woodwinds/Flute/susvib/*.wav', NOTE+r'_v(?P<v>\d)(?:_(?P<rr>\d))?', 'sus'), 'exp': (V+'Woodwinds/Flute/expvib/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'nv': (V+'Woodwinds/Flute/susNV/*.wav', NOTE+r'_v(?P<v>\d)', 'sus'), 'stac': (V+'Woodwinds/Flute/stac/*.wav', NOTE+r'_v(?P<v>\d)(?:_rr|_)(?P<rr>\d)', 'dec')},
 'timpani': {'n': (V+'Percussion/Timpani/Timpani*_Hit*.wav', r'Timpani(?P<k>\d)_Hit_v(?P<v>\d)_rr(?P<rr>\d)', 'dec'), 'roll': (V+'Percussion/Timpani/Rolls/*.wav', r'(?P<k>\d)', 'sus')},
 'steel': {'n': ('knifty-guitar/bank/steel/*.flac', None, 'knifty')}, 'nylon': {'n': ('knifty-guitar/bank/nylon/*.flac', None, 'knifty')}, 'stratn': {'n': ('knifty-guitar/bank/strat-neck/*.flac', None, 'knifty')}, 'stratb': {'n': ('knifty-guitar/bank/strat-bridge/*.flac', None, 'knifty')},
 'egtr': {'n': ('karoryfer.black-and-green-guitars/Samples/green/ord/*.wav', r'twang_'+NOTE+r'_(?P<v>f|p)_rr(?P<rr>\d)', 'dec'), 'mute': ('karoryfer.black-and-green-guitars/Samples/green/stac/*.wav', r'staccato_'+NOTE+r'_rr(?P<rr>\d)', 'dec'), 'ham': ('karoryfer.black-and-green-guitars/Samples/green/hammer/*.wav', r'hammer_'+NOTE+r'_rr(?P<rr>\d)', 'dec'), 'rel': ('karoryfer.black-and-green-guitars/Samples/green/rel/*.wav', r'release_'+NOTE+r'_rr(?P<rr>\d)', 'dec')},
 'egtr2': {'n': ('karoryfer.black-and-green-guitars/Samples/black/ord/*.wav', r'twang_'+NOTE+r'_(?P<v>f|p)_rr(?P<rr>\d)', 'dec'), 'mute': ('karoryfer.black-and-green-guitars/Samples/black/stac/*.wav', r'staccato_'+NOTE+r'_rr(?P<rr>\d)', 'dec')},
 'ebass': {'n': ('karoryfer.black-and-blue-basses/Samples/darkblack/reg/*.wav', r'darkblack_'+NOTE+r'_(?P<v>ff|f|mf|mp|p)_rr(?P<rr>\d)', 'dec'), 'stac': ('karoryfer.black-and-blue-basses/Samples/darkblack/stac/*.wav', r'darkblack_'+NOTE+r'_stac_rr(?P<rr>\d)', 'dec')},
 'ubass': {'n': ('karoryfer.meatbass/Samples/pizz/*.wav', r'^'+NOTE+r'_vl(?P<v>\d)_rr(?P<rr>\d)', 'dec')},
 'danso': {'n': (S+'Zithers/Dan Tranh/Normal/*.wav', r'^'+NOTE+r'_(?P<v>mf|f|ff)_', 'dec'), 'vib': (S+'Zithers/Dan Tranh/Vibrato/*.wav', r'^'+NOTE+r'_vib_(?P<v>mf|ff)', 'dec'), 'trem': (S+'Zithers/Dan Tranh/Tremolo/*.wav', NOTE, 'sus'), 'gliss': (S+'Zithers/Dan Tranh/Gliss/*.wav', r'Gliss_(?P<k>\w+)_(?:ff|mf)', 'un')},
 'ganjo': {'n': ('ganjo/Common/*.wav', r'- '+NOTE, 'dec')},
 'accordion': {'sus': ('button-accordion-HN/*.flac', NOTE, 'sus')},
 'voice': {'sus': ('legato_vocal_tutorial/Samples/vowel_sustain/a/*.wav', r'vowel_a_'+NOTE, 'sus'), 'short': ('legato_vocal_tutorial/Samples/vowel_short/a/*.wav', r'vowel_a_'+NOTE+r'_short_rr(?P<rr>\d)', 'dec')},
 'ooh': {'sus': ('SimonePiervergili-VoiceOohs/samples/*.wav', r'Oohs '+NOTE+r' rr(?P<rr>\d)', 'sus')},
 'tbells': {'n': (I+'Tubular Bells 1/*.wav', NOTE+r'.*?(?:v(?P<v>\d))?', 'dec')}, 'chimes': {'n': (I+'Hand Chimes/*.wav', NOTE, 'dec')}, 'glock': {'n': (I+'Glockenspiel/*.wav', NOTE+r'.*?(?:v(?P<v>\d))?', 'dec')}, 'vibes': {'n': (I+'Vibraphone/Soft Mallets/*.wav', NOTE+r'.*?(?:v(?P<v>\d))?', 'dec'), 'bow': (I+'Vibraphone/Bowed/*.wav', NOTE, 'sus')}, 'glass': {'sus': (L+'Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow/*.wav', NOTE, 'sus')}, 'tglock': {'n': (I+'Tubular Glockenspiel/*.wav', NOTE, 'dec')},
 'bflute': {'sus': ('SP-Bamboo-Flute/samples/BambooFlute *L.wav', r'BambooFlute (?P<m>\d+)L', 'sus')},
}
PV = V+'VSCO 1 Percussion/'; ID = I
U = lambda g, rx=r'': (g, rx, 'un')
G['taiko'] = {'mal': U(PV+'drums/other/ethnic/giant/mallet/*.wav'), 'stick': U(PV+'drums/other/ethnic/giant/sticks/*.wav'), 'hand': U(PV+'drums/other/ethnic/giant/hand/*hit*.wav'), 'rim': U(PV+'drums/other/ethnic/giant/*rimshot*.wav'), 'odaiko': U(PV+'drums/bass/bdrum_[fmp]*.wav'), 'damp': U(PV+'drums/bass/bdrum_muted*.wav'), 'shime': U(PV+'drums/tenor/tenor_higher/*.wav'), 'mid': U(PV+'drums/tenor/tenor_lower/*.wav')}
G['orch'] = {'bd': U(M+'Bass Drum 2/*.wav'), 'gong': U(PV+'varMetal/Gong/gong_hit_*.wav'), 'groll': U(PV+'varMetal/Gong/gong_roll*.wav'), 'clash': U(PV+'varMetal/Cymbals/clash/crash_hit*.wav'), 'susp': U(PV+'varMetal/Cymbals/susp/susp_hit_softmall_[fmp]*.wav'), 'sroll': U(PV+'varMetal/Cymbals/susp/*roll*.wav'), 'tri': U(I+'Triangles/*.wav'), 'tree': U(I+'Mark Trees/Legacy/*.wav'), 'btree': U(I+'Bell Tree/Stroke/*.wav'), 'sleigh': U(I+'Sleigh Bells/*.wav')}
G['hand'] = {'frame': U(M+'Frame Drum/*.wav'), 'darb': U(M+'Darbuka/*.wav'), 'conga': U(M+'Conga/*.wav'), 'bongo': U(M+'Bongos/*.wav'), 'cajon': U(I+'Cajon/*.wav'), 'clap': U(I+'Claps/*.wav'), 'shkL': U(I+'Shaker, Large/*.wav'), 'shkS': U(I+'Shaker, Small/*.wav'), 'tamb1': U(I+'Tambourine 1/*.wav'), 'tamb2': U(I+'Tambourine 2/*.wav'), 'claves': U(I+'Claves/*.wav'), 'cast': U('world-percussion/samples/Castanets/*.flac'), 'egg': U('world-percussion/samples/EggShaker/*.*')}
G['shaku'] = {'sus': ('shaku/*.wav', r'^'+NOTE+r'_rr(?P<rr>\d+)', 'sus')}
for k, d in (('xiao', 'BeixiaoRaw'), ('dizi', 'QudiRaw'), ('bansuri', 'BansuriRaw'), ('accord2', 'AccordionRaw')): G[k] = {'sus': ('patting/'+d+'/*.wav', r'_(?P<m>\d+)\.wav', 'sus')}
G['taisho'] = {'n': ('patting/TaishoKoto/*.wav', r'_(?P<m>\d+)\.wav', 'dec')}
DYN = {'pp':1,'p':2,'mp':3,'mf':4,'f':5,'ff':6}
def yin(x, sr, fmin, fmax):
    """refined fundamental of a steady stretch, by normalised difference function"""
    n = int(sr/fmin*2.2); n = min(n, len(x)//2)
    if n < 32: return 0, 1
    w = x[:n*2] - np.mean(x[:n*2]); L = int(min(n, sr/fmin)); N = 1 << int(np.ceil(np.log2(4*n)))
    F = np.fft.rfft(w, N); A = np.fft.irfft(F*np.conj(np.fft.rfft(w[:n], N)), N)[:L+2]
    e = np.concatenate([[0], np.cumsum(w*w)]); E = e[n:n+L+2] - e[:L+2]; E = np.pad(E, (0, max(0, L+2-len(E))), mode='edge')
    d = E[0] + E - 2*A; d[0] = 0; c = np.ones_like(d); cs = np.cumsum(d[1:]); c[1:] = d[1:]*np.arange(1, len(d))/np.maximum(cs, 1e-12)
    a = max(2, int(sr/fmax)); s = c[a:L]
    if len(s) < 3: return 0, 1
    i = np.where(s < .12)[0]; k = a + (int(i[0]) if len(i) else int(np.argmin(s)))
    while k+1 < L and c[k+1] < c[k]: k += 1
    y0, y1, y2 = d[k-1], d[k], d[k+1]; den = y0-2*y1+y2; t = k + (.5*(y0-y2)/den if den else 0)
    return sr/t, float(c[k])
def measure(a):
    path, nom, kind = a
    try: x, sr = sf.read(path, dtype='float32', always_2d=True)
    except Exception as e: return None
    m = x.mean(1) if x.shape[1] == 1 or np.corrcoef(x[:sr*2, 0], x[:sr*2, 1])[0, 1] > -.2 else x[:, 0]
    pk = float(np.abs(x).max()); h = max(1, int(sr*.002)); n = len(m)//h
    if pk < 1e-4 or n < 8: return None
    e = np.sqrt((m[:n*h].reshape(n, h)**2).mean(1)); top = e.max(); thr = max(top*10**(-(26 if kind == 'sus' else 30)/20), 1e-5)
    on = int(np.argmax(e > thr)); on = max(0, on*h - int(.003*sr)); dur = len(m)/sr
    out = {'f': path, 'on': round(on/sr, 4), 'len': round(dur, 3), 'sr': sr, 'pk': round(pk, 4), 'ch': x.shape[1]}
    k = max(1, int(.05*sr)); q = (len(m)-on)//k; r = np.sqrt((m[on:on+q*k].reshape(q, k)**2).mean(1)) if q else np.array([top])
    if kind == 'sus':
        lv = float(np.median(r[r > r.max()*.3])); g = np.where(r > lv*.45)[0]; end = on/sr + (g[-1]+1)*.05; out['end'] = round(end, 3)
        pre = np.where(r > lv*.7)[0]; out['att'] = round(float(pre[0]*.05), 3); b = end - .15; a0 = max(on/sr + .7, b - 3.5)
        if b - a0 > .8: out['loop'] = [round(a0, 3), round(b, 3)]
    else: lv = float(np.sqrt((r[:6]**2).mean()))
    out['lv'] = round(lv, 6)
    if nom is not None or kind != 'un':
        fs = []; c0 = nom if nom is not None else None
        for st in ((.35, .6, .9, 1.3) if kind == 'sus' else (.06, .12, .2, .3)):
            s = on + int(st*sr); lo, hi = (440*2**((c0-14-69)/12), 440*2**((c0+26-69)/12)) if c0 is not None else (25, 1500); w = int(sr/lo*5)
            if s+w > len(m): continue
            f, c = yin(m[s:s+w], sr, lo*.97, min(hi, sr/4))
            if f > 0: fs.append((c, 69+12*np.log2(f/440)))
        if fs: fs.sort(); best = [p for c, p in fs if c < max(.2, fs[0][0]*2)]; out['p'] = round(float(np.median(best)), 3); out['pc'] = round(fs[0][0], 3)
    return out
def main():
    root = os.path.abspath(sys.argv[1]); sel = sys.argv[2:]; bj = os.path.join(root, 'bank.json'); B = json.load(open(bj)) if os.path.exists(bj) else {}
    with ProcessPoolExecutor(3) as ex:
        for name, arts in G.items():
            if sel and name not in sel: continue
            B[name] = {}
            for art, (g, rx, kind) in arts.items():
                fs = sorted(glob.glob(os.path.join(root, 'dl', g), recursive=True)); jobs = []; meta = []
                if kind == 'knifty':
                    bank = json.load(open(os.path.join(os.path.dirname(fs[0]), 'bank.json'))); out = []
                    for s in bank['samples']: out.append({'f': os.path.join(os.path.dirname(fs[0]), s['f']), 'on': s['on'], 'len': s['len']+s['on'], 'sr': 48000, 'v': s['v'], 'rr': 0, 'm': s['n'], 'p': float(s['n']), 's': s['s'], 'fr': s['fr'], 'lv': 10**(-17/20)/s['g'], 'ch': 1})
                    B[name][art] = {'kind': 'dec', 's': out}; print(name, art, len(out)); continue
                for f in fs:
                    b = os.path.basename(f); mm = re.search(rx, b)
                    if not mm: continue
                    d = mm.groupdict(); nom = int(d['m']) if d.get('m') else None
                    if nom is None and mm.re.groups - len(d) >= 3: nom = n2m(*[mm.group(i) for i in range(1, mm.re.groups+1) if i not in mm.re.groupindex.values()][:3])
                    v = d.get('v'); jobs.append((f, nom, kind)); meta.append({'v': int(v) if v and v.isdigit() else DYN.get(v, 1), 'rr': int(d.get('rr') or 0), 'k': d.get('k'), 'nom': nom, 'sx': d.get('s')})
                res = list(ex.map(measure, jobs, chunksize=4)); out = [{**r, **{k: v for k, v in m.items() if v is not None}} for r, m in zip(res, meta) if r]
                # octave naming differs between libraries: the shift most samples agree on wins
                P = [s for s in out if 'nom' in s and 'p' in s]; bad = []
                if P:
                    sh = [round((s['p']-s['nom'])/12)*12 for s in P if abs((s['p']-s['nom']+6) % 12 - 6) < 1.2 and s['pc'] < .25]; o = max(set(sh), key=sh.count) if sh else 0
                    for s in P:
                        want = s['nom']+o; dv = (s['p']-want+6) % 12 - 6
                        if abs(dv) > 1.0 or s['pc'] > .35: bad.append((os.path.basename(s['f']), s['nom']+o, s['p'], s['pc'])); s['p'] = float(want); s['un'] = 1
                        else: s['p'] = round(want + dv, 3)
                        s['m'] = want
                    print(f"{name:10s}{art:6s}{len(out):4d} samples  oct {o:+d}  range {min(s['m'] for s in P)}-{max(s['m'] for s in P)}  layers {sorted(set(s['v'] for s in out))}  detune sd {np.std([s['p']-s['m'] for s in P])*100:.0f}c  len {np.median([s['len'] for s in out]):.1f}s  unsure {len(bad)} {bad[:3]}", flush=True)
                else: print(name, art, len(out), flush=True)
                B[name][art] = {'kind': kind, 's': out}
            json.dump(B, open(bj, 'w'))
if __name__ == '__main__': main()
