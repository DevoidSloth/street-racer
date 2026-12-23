"""Flat binary mesh/array pack: [u32 json length][json][data], read by src/world/akagane/pack.js"""
import json, gzip, numpy as np
T = {'float32': 'f4', 'uint32': 'u4', 'uint16': 'u2', 'int16': 'i2', 'uint8': 'u1', 'int8': 'i1', 'float16': 'f2'}
class Pack:
    def __init__(s): s.b = bytearray(); s.j = {}
    def arr(s, a):
        while len(s.b) % 4: s.b.append(0)
        a = np.ascontiguousarray(a); o = len(s.b); s.b += a.tobytes(); return [T[a.dtype.name], o, int(a.size), int(a.shape[1]) if a.ndim > 1 else 1]
    def add(s, name, **k): s.j[name] = {n: (s.arr(v) if isinstance(v, np.ndarray) else v) for n, v in k.items()}
    def save(s, f):
        j = json.dumps(s.j, separators=(',', ':')).encode(); j += b' '*(-(len(j)+4) % 4)
        z = gzip.compress(np.array([len(j)], '<u4').tobytes()+j+bytes(s.b), 7)
        with open(f, 'wb') as h: h.write(z)
        print(f.split('/')[-1], round(len(s.b)/1e6, 2), '->', round(len(z)/1e6, 2), 'MB')
def load(f):
    d = open(f, 'rb').read(); d = gzip.decompress(d) if d[:2] == b'\x1f\x8b' else d; n = int(np.frombuffer(d, '<u4', 1)[0]); j = json.loads(d[4:4+n]); o = 4+n
    g = lambda a: np.frombuffer(d, '<'+a[0], a[2], o+a[1]).reshape(-1, a[3]) if a[3] > 1 else np.frombuffer(d, '<'+a[0], a[2], o+a[1])
    return {k: {n: (g(v) if isinstance(v, list) and len(v) == 4 and isinstance(v[0], str) else v) for n, v in e.items()} for k, e in j.items()}
