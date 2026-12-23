"""Cut single notes from the CC0 honkyoku recording (archive.org/details/Iwashimizu) into a playable shakuhachi. Slow pitch drift is evened out, vibrato and breath stay.
Usage: shaku.py <scratch>"""
import sys, os, numpy as np, soundfile as sf
from bank import yin
from dsp import play, TAB, SR
R = sys.argv[1]; x, sr = sf.read(R+'/dl/iwashimizu/i.wav', dtype='float32'); out = R+'/dl/shaku'; os.makedirs(out, exist_ok=True)
PICK = [(4.26, 2.2), (69.18, 1.9), (293.92, 1.74), (9.86, 3.8), (306.26, 1.72), (189.16, 2.0), (330.38, 1.64), (103.9, 2.66), (193.82, 3.76), (353.66, 5.58), (59.54, 2.88), (334.4, 3.96), (47.0, 4.7), (144.04, 3.9), (149.62, 4.2), (321.38, 2.44), (93.22, 5.62), (236.6, 3.62), (240.34, 3.62), (247.72, 3.08), (108.24, 6.8), (245.14, 2.26), (317.16, 3.92), (251.52, 2.36), (263.86, 5.74), (310.14, 5.8), (122.22, 2.62), (33.8, 2.62), (84.4, 4.8), (66.1, 2.4), (225.76, 3.98)]
N = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
for i, (t, d) in enumerate(PICK):
    a = int((t-.05)*sr); s = x[a:int((t+d+.03)*sr)].copy(); h = int(.01*sr); w = int(.05*sr); P = []
    for k in range(0, len(s)-2*w, h): f, c = yin(s[k:k+w], sr, 200, 1300); P.append(69+12*np.log2(f/440) if f > 0 and c < .2 else np.nan)
    P = np.array(P); md = np.nanmedian(P[10:]); n = int(round(md)); P[np.abs(P-md) > 1.6] = np.nan; ok = ~np.isnan(P); P = np.interp(np.arange(len(P)), np.where(ok)[0], P[ok])
    k = np.hanning(33); k /= k.sum(); S = np.convolve(np.pad(P, 16, mode='edge'), k, 'valid'); S = np.append(S, [S[-1]]*(int(len(s)/h)-len(S)+2))
    rat = 2**((n-S)/12); o = np.zeros((int(len(s)*1.05), 2), np.float32); play(o, s[:, None], 0., rat.astype(np.float64), np.ones(len(rat)), 1., 1., h, 0, 0., 0., 1., TAB); o = o[:, 0]; e = np.nonzero(np.abs(o) > 1e-6)[0][-1]; o = o[:e]
    fi = int(.012*sr); fo = int(.09*sr); o[:fi] *= np.linspace(0, 1, fi); o[-fo:] *= np.linspace(1, 0, fo)**1.5; q = 20*np.log10(np.sqrt((o**2).mean()))
    print(i, N[n % 12]+str(n//12-1), 'was', round(md, 2), 'sec', round(len(o)/sr, 2), 'rms dB', round(q, 1)); sf.write(f'{out}/{N[n%12]}{n//12-1}_rr{i}.wav', o*10**((-20-q)/20)*.9, sr, subtype='FLOAT')
