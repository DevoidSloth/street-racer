"""blender -b --factory-startup -P make.py -- <work dir> <what>[,<what>...]     what: an outfit name or head:<name>"""
import sys, os, time, zlib, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.gravity = (0, 0, -9.81)
import body as B_
work, what = sys.argv[sys.argv.index('--')+1:][:2]; B_.load(work+'/mh.npz')
import wear, outfits, heads; from tri import Mesh
os.makedirs(work+'/out', exist_ok=True)
def mhuv(w):
    D = B_.D; uv = np.zeros((len(D['v']), 2)); uv[D['f'].ravel()] = D['vt'][D['ft'].ravel()]; f, _ = w.b.faces('body'); u = np.unique(f); w.full.at['mh'] = uv[u]; w.full.at['nail'] = D['m_fingernails'][u].astype(float); w.full.at['vid'] = u.astype(float); T, _ = heads.H_.template(); T = T[u]; w.full.at['nc'] = T[:, 2]-heads.H_.ringline(T)
def person(o, seed):
    r = np.random.RandomState(seed); b = B_.Body(dict(sex=o['sex'], age=o.get('age', .2), race=o['race'], weight=o.get('weight', 0), muscle=o.get('muscle', 0), prop=o.get('prop', .1), height=o.get('height', 0))); k = o['tall']/b.height; b.v *= k; b.J = {n: v*k for n, v in b.J.items()}; b.height *= k; heads.neckfit(b, o['sex']); return b
for n in what.split(','):
    try:
        t = time.time(); seed = zlib.crc32(n.encode()) % 9999
        if n.startswith('head:'): heads.build(n[5:], work, seed)
        else: o = outfits.OUT[n]; w = wear.Wearer(person(o, seed)); w.full.at; mhuv(w); w.sole = .02; R = outfits.assemble(w, o['f'](w)); np.savez(f'{work}/out/{n}.npz', sole=w.sole, sex=o['sex'], tall=o['tall'], maps=np.array(o['maps']), jn=np.array(list(R['J'])), jp=np.array(list(R['J'].values())), albedo=(R['albedo']*255+.5).astype('u1'), nrm=(np.clip(R['nrm'], 0, 1)*255+.5).astype('u1'), **{f'{k}{i}': a for i, L in enumerate(R['lods']) for k, a in L.items()}); print('BUILT', n, [len(L['f']) for L in R['lods']], [len(L['v']) for L in R['lods']], f'{time.time()-t:.1f}s', flush=True)
    except Exception as e: import traceback; traceback.print_exc(); print('Error in', n, e, flush=True)
