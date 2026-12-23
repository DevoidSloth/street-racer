"""Rewrites a GLB with KHR_mesh_quantization: int16 positions (0.1 mm or better) and normals, 8 bit colours. No decoder needed in the browser."""
import json, struct, numpy as np
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}; NC = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)
def run(path):
    d = open(path, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20+n]); B = d[28+n:]
    def get(i): a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; k = NC[a['type']]; q = np.frombuffer(B, CT[a['componentType']], a['count']*k, v.get('byteOffset', 0)+a.get('byteOffset', 0)); return q.reshape(-1, k)
    acc, views, buf, off = [], [], [], 0
    def put(arr, typ, tgt, stride=None, **kw):
        nonlocal off; b = arr.tobytes(); b += b'\0'*(-len(b) % 4); v = dict(buffer=0, byteOffset=off, byteLength=len(b), target=tgt)
        if stride: v['byteStride'] = stride
        views.append(v); buf.append(b); off += len(b); acc.append(dict(bufferView=len(views)-1, count=len(arr), type=typ, componentType={np.dtype(b): a for a, b in CT.items()}[arr.dtype], **kw)); return len(acc)-1
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        M = J['meshes'][nd['mesh']]; P = [get(p['attributes']['POSITION']) for p in M['primitives']]; lo, hi = np.min([p.min(0) for p in P], 0), np.max([p.max(0) for p in P], 0); c = (lo+hi)/2; s = float((hi-lo).max()/2)*1.0001
        assert not any(k in nd for k in ('scale', 'rotation', 'matrix')), nd
        nd['translation'] = (np.array(nd.get('translation', [0, 0, 0]))+c).tolist(); nd['scale'] = [s]*3
        for p, pos in zip(M['primitives'], P):
            A = p['attributes']; N = get(A['NORMAL']).astype(np.float32); ix = get(p['indices'])[:, 0]; q4 = lambda a: np.concatenate([a, np.zeros((len(a), 1), a.dtype)], 1); q = np.round((pos-c)/s*32767).astype(np.int16)
            out = dict(POSITION=put(q4(q), 'VEC3', 34962, 8, normalized=True, min=q.min(0).tolist(), max=q.max(0).tolist()), NORMAL=put(q4(np.round(N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)*32767).astype(np.int16)), 'VEC3', 34962, 8, normalized=True))
            if 'COLOR_0' in A: a = J['accessors'][A['COLOR_0']]; C = get(A['COLOR_0']).astype(float); C /= {5126: 1, 5123: 65535, 5121: 255}[a['componentType']]; C = np.concatenate([C[:, :3], np.ones((len(C), 1))], 1); out['COLOR_0'] = put(np.round(np.clip(C, 0, 1)*255).astype(np.uint8), 'VEC4', 34962, normalized=True)
            p['attributes'] = out; p['indices'] = put(ix.astype(np.uint16 if len(pos) < 65535 else np.uint32), 'SCALAR', 34963)
    J['accessors'], J['bufferViews'], J['buffers'] = acc, views, [dict(byteLength=off)]; J['extensionsUsed'] = sorted(set(J.get('extensionsUsed', []))|{'KHR_mesh_quantization'}); J['extensionsRequired'] = ['KHR_mesh_quantization']
    j = json.dumps(J, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4); b = b''.join(buf); open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28+len(j)+len(b))+struct.pack('<II', len(j), 0x4E4F534A)+j+struct.pack('<II', len(b), 0x4E4942)+b)
