"""Look at one rendered line: level (dB) and measured pitch against the written notes. solo.py piece part png [t0 t1]"""
import sys, importlib.util, numpy as np
from engine import *; from bank import yin
sp = importlib.util.spec_from_file_location('pc', sys.argv[1]); M = importlib.util.module_from_spec(sp); sp.loader.exec_module(M); p = M.build(None); p = p[0] if isinstance(p, tuple) else p
tr = p.tracks[sys.argv[2]]; x = tr.x.mean(1); L = tr.log; t0 = float(sys.argv[4]) if len(sys.argv) > 4 else L[0][0]-.2; t1 = float(sys.argv[5]) if len(sys.argv) > 5 else t0+16
h = int(.01*SR); T = np.arange(int(t0*SR), int(t1*SR), h); f = []; e = []
for i in T: w = x[i:i+int(.045*SR)*2]; e.append(np.sqrt((w[:h*3]**2).mean())+1e-9); q, c = yin(w, SR, 90, 2500) if e[-1] > 1e-3 else (0, 1); f.append(69+12*np.log2(q/440) if q > 0 and c < .2 else np.nan)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, a = plt.subplots(2, 1, figsize=(16, 7), sharex=True); a[0].plot(T/SR, 20*np.log10(e)-20*np.log10(max(e))); a[0].set_ylim(-45, 2); a[0].grid(); a[1].plot(T/SR, f, '.', ms=2)
for t, d, n in L:
    if t < t1 and t+d > t0: a[1].plot([t, t+d], [n, n], 'r', lw=1); a[0].axvline(t, color='r', lw=.4)
a[1].grid(); a[1].set_xlim(t0, t1); fig.tight_layout(); fig.savefig(sys.argv[3], dpi=70)
F = np.array(f); err = [np.nanmedian(F[(T/SR > t+.15) & (T/SR < t+d-.05)])-n for t, d, n in L if d > .4 and t0 < t < t1-d]; print('cents off per held note', [None if np.isnan(z) else round(z*100) for z in err])
