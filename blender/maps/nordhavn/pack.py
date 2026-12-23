"""Stage (python3): baked.npz -> town.bin (chunks of <65k verts, 16-bit indices), far.bin, light volume and light map sheets, map.json"""
import json, os, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
from net import *
B = np.load(WORK+'baked.npz'); P, N, C, M, I, E, Sk = (B[k] for k in ('P', 'N', 'C', 'M', 'I', 'E', 'S')); I = I.reshape(-1, 3).astype(np.int64); MAXE = 6.
# vertices that touch other geometry bake black: borrow light from the brighter neighbours of the same triangle
lum = E.max(1)+Sk*.2; t = I; mx = np.zeros(len(P)); 
for a, b in ((0, 1), (1, 2), (2, 0)): np.maximum.at(mx, t[:, a], lum[t[:, b]]); np.maximum.at(mx, t[:, b], lum[t[:, a]])
acc = np.zeros((len(P), 4)); cn = np.zeros(len(P)); ES = np.concatenate([E, Sk[:, None]], 1)
for a, b in ((0, 1), (1, 2), (2, 0)): np.add.at(acc, t[:, a], ES[t[:, b]]); np.add.at(cn, t[:, a], 1); np.add.at(acc, t[:, b], ES[t[:, a]]); np.add.at(cn, t[:, b], 1)
avg = acc/np.maximum(cn, 1)[:, None]; dark = lum < .35*mx; ES[dark] = .45*avg[dark]+.55*ES[dark]; ES = .82*ES+.18*np.where(cn[:, None] > 0, avg, ES); E, Sk = ES[:, :3], ES[:, 3]
cen = P[I].mean(1); K = np.clip(((cen[:, [0, 2]]+H2)/90).astype(int), 0, 7); key = K[:, 1]*8+K[:, 0]; blob = bytearray(); chunks = []
def put(a):
    while len(blob) % 4: blob.append(0)
    o = len(blob); blob.extend(a.tobytes()); return o
for k in np.unique(key):
    T_ = I[key == k]; T_ = T_[np.argsort(cen[key == k][:, 0], kind='stable')]
    parts = [T_]
    while max(len(np.unique(q)) for q in parts) > 65000: parts = [h for q in parts for h in np.array_split(q, 2)]
    for q in parts:
        u, inv = np.unique(q, return_inverse=True); p = P[u]; lo, hi = p.min(0), p.max(0); c = (lo+hi)/2; s = max((hi-lo).max()/2, .01); a = np.zeros((len(u), 4), np.int16); a[:, :3] = np.round((p-c)/s*32767); a[:, 3] = M[u, 0].astype(np.int16)*256+M[u, 1]
        n = np.zeros((len(u), 4), np.int8); n[:, :3] = np.round(N[u]*127); n[:, 3] = np.clip(Sk[u], 0, 1)*127; l = np.zeros((len(u), 4), np.uint8); l[:, :3] = np.round(np.sqrt(np.clip(E[u]/MAXE, 0, 1))*255); I2 = inv.reshape(-1).astype(np.uint16)
        chunks.append(dict(c=[round(float(x), 4) for x in c], s=float(s), nv=len(u), ni=len(I2), p=put(a), n=put(n), l=put(l), k=put(C[u]), i=put(I2), h=[round(float(x), 2) for x in (hi-lo)/2]))
import zlib; open(OUT+'town.z', 'wb').write(zlib.compress(bytes(blob), 9)); os.path.exists(OUT+'town.bin') and os.remove(OUT+'town.bin'); print('town raw MB', len(blob)/1e6)
F = np.load(WORK+'far.npz'); fb = F['P'].astype('<f4').tobytes()+np.concatenate([np.round(F['N']*127).astype(np.int8), F['K'][:, None].view(np.int8)], 1).tobytes()+F['I'].astype('<u4').tobytes(); open(OUT+'far.bin', 'wb').write(fb)
# light volume: L1 fit of the ambient cube; empty voxels take the nearest lit one
v, Ev, Sv = B['vox'], B['Ev'], B['Sv']; n, ny = 240, 10; ok = np.zeros((ny, n, n), bool); ok[v[:, 0], v[:, 1], v[:, 2]] = True; A = np.zeros((ny, n, n, 3), np.float32); D = np.zeros_like(A); S = np.zeros((ny, n, n), np.float32); avg = Ev.mean(1); L6 = Ev@np.array([.4, .45, .15]); m = L6.mean(1)+1e-4; d = np.stack([(L6[:, 2*i]-L6[:, 2*i+1])/2 for i in range(3)], 1)/m[:, None]; q = tuple(v.T); A[q] = avg; D[q] = np.clip(d, -1, 1); S[q] = Sv.mean(1); good = ok & (A.max(-1)+S > .012)
for j in range(ny): ix = edt(~good[j], return_distances=False, return_indices=True); A[j], D[j], S[j] = A[j][tuple(ix)], D[j][tuple(ix)], S[j][tuple(ix)]
A = np.stack([gf(A[..., k], .45) for k in range(3)], -1); MAXV = 4.
sheet = lambda a: a.reshape(2, 5, n, n, 3).transpose(0, 2, 1, 3, 4).reshape(2*n, 5*n, 3); im = lambda a, f, **k: Image.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8)).save(OUT+f, **k)
im(sheet(np.sqrt(A/MAXV)), 'lv_e.webp', lossless=True, method=4); im(sheet(D*.5+.5), 'lv_d.webp', quality=94); im(sheet(np.repeat(S[..., None], 3, -1)), 'lv_s.webp', quality=92)
MAXL = 6.; lm = B['lm'].astype(np.float32); lm = np.stack([gf(lm[..., k], .8) for k in range(3)], -1); lms = gf(B['lms'].astype(np.float32), 1.); im(np.sqrt(lm/MAXL), 'lm.webp', quality=93); im(np.repeat(lms[..., None], 3, -1), 'lms.webp', quality=88)
# collision field at 0.75 m
F_ = np.fromfile(WORK+'field_hi.bin', '<f4').reshape(N_:=1440, 1440); S_ = np.fromfile(WORK+'surface_hi.bin', np.uint8).reshape(1440, 1440); m_ = 960; q = (np.arange(m_)+.5)*1.5-.5; i = np.clip(np.floor(q).astype(int), 0, 1438); f = (q-i).astype(np.float32); G = F_[i]*(1-f)[:, None]+F_[i+1]*f[:, None]; G = G[:, i]*(1-f)+G[:, i+1]*f; G.astype('<f4').tofile(OUT+'field.bin'); S_[np.ix_(np.round(q).astype(int), np.round(q).astype(int))].tofile(OUT+'surface.bin')
J = json.load(open(WORK+'map_base.json')); J['field'] = dict(file='field.bin', n=m_, cell=.75); J['surface'] = dict(file='surface.bin', n=m_, cell=.75); sh = json.load(open(HERE+'/shots.json')) if os.path.exists(HERE+'/shots.json') else {}; J.update(sh)
J['art'] = dict(maxE=MAXE, maxV=MAXV, maxL=MAXL, vox=dict(n=n, ny=ny, cell=3., cy=2.4, y0=1.1, cols=5), chunks=chunks, far=dict(nv=len(F['P']), ni=len(F['I'])*3)); L2 = json.load(open(WORK+'land_lights.json')); J['lights'] += [dict(x=round(l[0], 2), y=round(l[1], 2), z=round(l[2], 2), color=l[3], intensity=l[4], range=l[5], kind='lamp') for l in L2]
json.dump(J, open(OUT+'map.json', 'w'), separators=(',', ':')); json.dump(json.load(open(WORK+'place.json')), open(OUT+'place.json', 'w'), separators=(',', ':'))
fs = {f: os.path.getsize(OUT+f)//1024 for f in sorted(os.listdir(OUT))}; print('chunks', len(chunks), fs, 'TOTAL MB', sum(fs.values())/1024)
