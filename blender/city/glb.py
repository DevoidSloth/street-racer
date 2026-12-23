"""Minimal GLB writer (numpy only): quantised positions, custom attributes, one mesh per node."""
import json, numpy as np
CT = {np.dtype('float32'): 5126, np.dtype('uint16'): 5123, np.dtype('uint32'): 5125, np.dtype('int16'): 5122, np.dtype('uint8'): 5121, np.dtype('int8'): 5120}
class GLB:
    def __init__(s): s.bin = bytearray(); s.j = dict(asset=dict(version='2.0', generator='neon-drift city'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[dict(name=n) for n in ('solid', 'window', 'sign', 'panel', 'glyph', 'leaf')], extensionsUsed=['KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'])
    def acc(s, a, typ, norm=False, target=34962, mm=False):
        while len(s.bin) % 4: s.bin.append(0)
        o = len(s.bin); b = a.tobytes(); s.bin += b; bv = dict(buffer=0, byteOffset=o, byteLength=len(b), target=target)
        if target == 34962: bv['byteStride'] = a.shape[1]*a.dtype.itemsize
        s.j['bufferViews'].append(bv); k = dict(bufferView=len(s.j['bufferViews'])-1, componentType=CT[a.dtype], count=len(a), type=typ)
        if norm: k['normalized'] = True
        if mm: k['min'] = [float(x) if a.dtype.kind == 'f' else int(x) for x in a[:, :3].min(0)]; k['max'] = [float(x) if a.dtype.kind == 'f' else int(x) for x in a[:, :3].max(0)]
        s.j['accessors'].append(k); return len(s.j['accessors'])-1
    def mesh(s, name, prims):
        """prims: list of dict(P, N, C(u8x4), M(u8x4), UV?, W?, I, mat)"""
        lo = np.min([p['P'].min(0) for p in prims], 0); hi = np.max([p['P'].max(0) for p in prims], 0); c = (lo+hi)/2; sc = max((hi-lo).max()/2, 1e-3); out = []
        for p in prims:
            q = np.zeros((len(p['P']), 4), np.int16); q[:, :3] = np.round((p['P']-c)/sc*32767); n = np.zeros((len(q), 4), np.int8); n[:, :3] = np.round(p['N']*127)
            def pad(a, t): 
                return a.astype(t)
            at = {'POSITION': s.acc3(q, 'int16'), 'NORMAL': s.acc3(n, 'int8'), 'COLOR_0': s.acc(p['C'].astype(np.uint8), 'VEC4', True), '_M': s.acc(p['M'].astype(np.uint8), 'VEC4')}
            if p.get('UV') is not None: at['TEXCOORD_0'] = s.acc(p['UV'].astype(np.float32), 'VEC2')
            if p.get('W') is not None: at['_W'] = s.acc(p['W'].astype(np.float32), 'VEC4')
            I = p['I'].astype(np.uint16 if len(q) < 65535 else np.uint32).ravel()
            out.append(dict(attributes=at, indices=s.acc(I[:, None], 'SCALAR', target=34963), material=p['mat']))
        s.j['meshes'].append(dict(name=name, primitives=out)); s.j['nodes'].append(dict(name=name, mesh=len(s.j['meshes'])-1, translation=[float(x) for x in c], scale=[float(sc)]*3)); s.j['scenes'][0]['nodes'].append(len(s.j['nodes'])-1)
    def acc3(s, a, t):
        k = s.acc(a, 'VEC3', True, mm=(t == 'int16')); return k
    def save(s, f):
        while len(s.bin) % 4: s.bin.append(0)
        s.j['buffers'] = [dict(byteLength=len(s.bin))]; j = json.dumps(s.j, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4)
        with open(f, 'wb') as h: h.write(b'glTF'+np.array([2, 12+8+len(j)+8+len(s.bin), len(j)], '<u4').tobytes()+b'JSON'+j+np.array([len(s.bin)], '<u4').tobytes()+b'BIN\0'+s.bin)
