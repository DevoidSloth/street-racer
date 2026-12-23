"""Measure what cannot be heard here: loudness, balance, clicks, clashes, tuning. Usage: qc.py file.wav [out.png] [t0 t1]"""
import sys, numpy as np, soundfile as sf, scipy.signal as ss
from dsp import lufs, SR
BANDS = [(20, 60), (60, 120), (120, 250), (250, 500), (500, 1000), (1000, 2000), (2000, 4000), (4000, 8000), (8000, 16000)]
def balance(x):
    f, P = ss.welch(x.mean(1), SR, nperseg=8192); t = P[(f > 20) & (f < 16000)].sum(); return [round(10*np.log10(P[(f >= a) & (f < b)].sum()/t+1e-12), 1) for a, b in BANDS]
def st(x, w=3., h=1.):
    return np.array([lufs(x[int(i*SR):int((i+w)*SR)], False) for i in np.arange(0, len(x)/SR-w, h)])
def clicks(x):
    """single-sample jumps far above what the surrounding signal does"""
    d = np.abs(np.diff(x.mean(1), 2)); m = ss.medfilt(d[:len(d)//64*64].reshape(-1, 64).max(1), 9); p = d[:len(m)*64].reshape(-1, 64).max(1); i = np.where((p > 12*m+.02))[0]; return [round(k*64/SR, 3) for k in i]
def clash(logs, skip=(), min_s=.35):
    """logs: {part: [(t, dur, note)]}: sounding minor seconds/ninths and thick low intervals"""
    ev = [(t, t+min(d, 12), int(round(n)), k) for k, L in logs.items() for t, d, n in L if k not in skip and isinstance(n, (int, float, np.integer)) and n > 20]; ev.sort(); out = []; mud = []
    for i, a in enumerate(ev):
        for b in ev[i+1:]:
            if b[0] > a[1]: break
            o = min(a[1], b[1])-b[0]; iv = abs(a[2]-b[2])
            if o < min_s: continue
            if iv in (1, 13): out.append((round(b[0], 2), round(o, 2), a[2], b[2], a[3], b[3]))
            if 0 < iv < 5 and min(a[2], b[2]) < 45: mud.append((round(b[0], 2), round(o, 2), a[2], b[2], a[3], b[3]))
    return out, mud
def plot(x, png, title='', t0=0, t1=None):
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    x = x[int(t0*SR):int((t1 or len(x)/SR)*SR)]; f, t, S = ss.stft(x.mean(1), SR, nperseg=8192, noverlap=8192-max(1024, len(x)//2400)); D = 20*np.log10(np.abs(S)+1e-7); g = np.geomspace(27.5, 16000, 420); I = np.clip(np.searchsorted(f, g), 0, len(f)-1)
    fig, ax = plt.subplots(3, 1, figsize=(17, 9.5), gridspec_kw={'height_ratios': [5, 1.3, 1.3]}); ax[0].imshow(D[I], origin='lower', aspect='auto', extent=[t0, t0+t[-1], 0, 420], cmap='magma', vmin=-105, vmax=-35); yt = [27.5*2**k for k in range(10)]; ax[0].set_yticks([np.searchsorted(g, y*.999) for y in yt]); ax[0].set_yticklabels(['A%d' % k for k in range(10)]); ax[0].set_title(title)
    ax[1].plot(t0+np.arange(len(x))[::200]/SR, x[::200, 0], lw=.3); ax[1].set_xlim(t0, t0+t[-1]); l = st(x, min(3, len(x)/SR/4), .5); ax[2].plot(t0+np.arange(len(l))*.5+1.5, l); ax[2].set_ylim(-45, -8); ax[2].set_xlim(t0, t0+t[-1]); ax[2].grid(); fig.tight_layout(); fig.savefig(png, dpi=75); plt.close(fig)
if __name__ == '__main__':
    x, sr = sf.read(sys.argv[1], dtype='float32', always_2d=True); a = [float(v) for v in sys.argv[3:5]]
    print('lufs', round(lufs(x), 2), 'peak', round(20*np.log10(np.abs(x).max()), 2), 'range', [round(v, 1) for v in np.percentile(st(x), [10, 50, 95])], 'corr', round(float(np.corrcoef(x.T)[0, 1]), 2), 'clicks', clicks(x)[:10]); print('bands', dict(zip([b[0] for b in BANDS], balance(x))))
    if len(sys.argv) > 2: plot(x, sys.argv[2], sys.argv[1].split('/')[-1], *a)
