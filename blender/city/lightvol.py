"""Stage: occluded 3D light volume from city.json lights -> lightvol.webp (irradiance, sqrt coded) + lightdir.webp (dominant direction)."""
import json, os, sys, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt as edt
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.environ.get('CITY_OUT') or os.path.join(HERE, 'work/next/assets'); WORK = os.path.join(HERE, 'work')
C = json.load(open(OUT+'/city.json')); LY = json.load(open(WORK+'/layout.json')); SZ = C['size']; NX, NY, V = 256, 20, 3.0; H2 = SZ/2; MAXV = 16.0
n = 768; g = (np.arange(n)+.5)*SZ/n-H2; X, Z = np.meshgrid(g, g); sol = np.zeros((n, n), bool); hm = np.zeros((n, n), np.float32)
for l in LY['lots']:
    cx, cz = l['x']-l['fx']*l['d']/2, l['z']-l['fz']*l['d']/2; k = (np.abs((X-cx)*l['ux']+(Z-cz)*l['uz']) < l['w']/2) & (np.abs((X-cx)*l['fx']+(Z-cz)*l['fz']) < l['d']/2); sol |= k; hm[k] = np.maximum(hm[k], l['h'])
c = SZ/n; D = (edt(~sol)-edt(sol)).astype(np.float32)*c; gz, gx = np.gradient(D, c)
def at(A, x, z): return A[np.clip(((z+H2)/c).astype(int), 0, n-1), np.clip(((x+H2)/c).astype(int), 0, n-1)]
ax = (np.arange(NX)+.5)*V-H2; vz, vx = np.meshgrid(ax, ax, indexing='ij'); d = at(D, vx, vz); ok = d > -4.5
px, pz = vx.copy(), vz.copy()
for _ in range(3):
    q = at(D, px, pz); m = (q < 1.0) & ok; s = (1.2-q)*m; px += at(gx, px, pz)*s; pz += at(gz, px, pz)*s
ok &= at(D, px, pz) > .1
E = np.zeros((NY, NX, NX, 3), np.float32); DR = np.zeros((NY, NX, NX, 3), np.float32); lin = lambda h: np.array([((int(h[i:i+2], 16)/255+.055)/1.055)**2.4 for i in (1, 3, 5)])
for L in C['lights']:
    r = min(46., L['range']*1.5); a = np.clip(((np.array([L['x'], L['z']])-r+H2)/V).astype(int), 0, NX); b = np.clip(((np.array([L['x'], L['z']])+r+H2)/V+1).astype(int), 0, NX); y0, y1 = max(0, int((L['y']-r)/V)), min(NY, int((L['y']+r)/V)+1)
    if y1 <= y0: continue
    sl = (slice(a[1], b[1]), slice(a[0], b[0])); x, z = px[sl], pz[sl]; dx, dz = L['x']-x, L['z']-z; vis = np.ones_like(x)
    for t in (.12, .24, .36, .48, .6, .72, .84): vis = np.minimum(vis, np.clip(at(D, x+dx*t, z+dz*t)/.7+.9, 0, 1))
    vis *= ok[sl]; yy = ((np.arange(y0, y1)+.5)*V)[:, None, None]; dy = L['y']-yy; r2 = dx**2+dz**2+dy**2; w = np.clip(1-(r2/r**2)**2, 0, 1)**2; e = L['intensity']*1.15/(r2/6+1.)*w*vis; col = lin(L['color']); col = col/max(col.max(), .2)
    if L['kind'] == 'lamp': e *= np.where(dy > 0, 1.15, .35)
    E[(slice(y0, y1), *sl)] += e[..., None]*col; q = np.sqrt(r2)+1e-3; DR[(slice(y0, y1), *sl)] += (e*col.max())[..., None]*np.stack(np.broadcast_arrays(dx/q, dy/q, dz/q), -1)
print('E mean', E[0][ok].mean(), 'p99', np.percentile(E[0][ok], 99), 'max', E.max())
lum = E.max(-1, keepdims=True)+1e-4; DR /= lum; ln = np.linalg.norm(DR, axis=-1, keepdims=True); DR *= np.minimum(1, 1/np.maximum(ln, 1e-4))
def sheet(A): return A.reshape(4, 5, NX, NX, 3).transpose(0, 2, 1, 3, 4).reshape(4*NX, 5*NX, 3)
Image.fromarray((np.sqrt(np.clip(sheet(E)/MAXV, 0, 1))*255+.5).astype(np.uint8)).save(OUT+'/lightvol.webp', lossless=True, method=4); Image.fromarray((np.clip(sheet(DR)*.5+.5, 0, 1)*255+.5).astype(np.uint8)).save(OUT+'/lightdir.webp', quality=92)
C['lightVolume'] = dict(file='lightvol.webp', dir='lightdir.webp', n=NX, ny=NY, cell=V, height=NY*V, max=MAXV, cols=5); json.dump(C, open(OUT+'/city.json', 'w'), separators=(',', ':')); print({f: os.path.getsize(OUT+'/'+f)//1024 for f in ('lightvol.webp', 'lightdir.webp', 'city.json')})
Image.fromarray((np.clip(E[0]/3, 0, 1)**.45*255).astype(np.uint8)).save(WORK+'/lv0.png')
