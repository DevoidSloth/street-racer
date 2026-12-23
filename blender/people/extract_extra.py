"""Finger rig (MakeHuman) and lip, eyelid, nail masks (MPFB2), both CC0, added to mh.npz.   python3 -I extract_extra.py <makehuman repo> <mpfb2 repo> <mh.npz>"""
import json, sys, numpy as np
from PIL import Image
R, M, P = sys.argv[1]+'/makehuman/data/', sys.argv[2]+'/src/mpfb/data/textures/', sys.argv[3]; D = dict(np.load(P)); N = len(D['v'])
rig = json.load(open(R+'rigs/default.mhskel')); J, bn = rig['joints'], rig['bones']; W = json.load(open(R+'rigs/default_weights.mhw'))['weights']; fw = np.zeros((N, 30), 'f4'); jv = np.zeros((40, 8), 'i4')
for s, S in enumerate('LR'):
    for f in range(5):
        for k in range(3): i = s*15+f*3+k; n = f'finger{f+1}-{k+1}.{S}'; [fw.__setitem__((a, i), w) for a, w in W[n]]; jv[s*20+f*4+k] = (J[bn[n]['head']]*8)[:8]
        jv[s*20+f*4+3] = (J[bn[n]['tail']]*8)[:8]
D['fw'], D['fjv'] = fw, jv
uv = np.zeros((N, 2)); uv[D['f'].ravel()] = D['vt'][D['ft'].ravel()]
for k, n in (('m_lips', 'mpfb_lips'), ('m_eyelids', 'mpfb_eyelids'), ('m_fingernails', 'mpfb_fingernails')):
    if k in D: continue
    a = np.asarray(Image.open(P and M+n+'.jpg').convert('L'), float)/255; h, w = a.shape; D[k] = a[np.clip(((1-uv[:, 1])*h).astype(int), 0, h-1), np.clip((uv[:, 0]*w).astype(int), 0, w-1)]
np.savez(P, **D); print('fingers', (fw > 0).sum(), {k: float(D[k].sum()) for k in D if k.startswith('m_')})
