"""Cut finished pieces into streamable chunks. pack.py <out dir with wav/json> <public music dir> [id ...]
A chunk is about ten seconds between two bar lines, all stems in one file: 'NDM1', header length, JSON header, then one AAC file per stem.
80 ms of margin on both sides plus a short piece of the original waveform let the player find the exact sample position, whatever the browser does with codec delay."""
import sys, os, json, struct, subprocess, base64, tempfile, shutil, numpy as np, soundfile as sf
SR = 48000; M = .08; STEMS = ('bed', 'rhythm', 'lead', 'high'); RATE = dict(bed=88, rhythm=72, lead=72, high=72, mix=144)
# id: maps, role, stems?, entry bar for a race (long quiet intros are for the grid)
from tracks import TRACKS
def enc(x, k, tmp):
    w = os.path.join(tmp, 'a.wav'); o = os.path.join(tmp, 'a.m4a'); sf.write(w, x, SR, subtype='PCM_24'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', w, '-c:a', 'aac_at', '-b:a', f'{k}k', '-movflags', '+faststart', '-map_metadata', '-1', o], check=True); return open(o, 'rb').read()
def cut(d, secs, n=10.):
    """bar lines nearest to every ten seconds; loop points are always cuts"""
    must = sorted({0.}|set(d['loop'] or [])); out = []
    for a, b in zip(must, must[1:]+[secs]):
        k = max(1, round((b-a)/n)); c = [a]
        for i in range(1, k): x = min(d['bars'], key=lambda t: abs(t-(a+(b-a)*i/k))); (c.append(x) if x-c[-1] > 3 and b-x > 2 else None)
        out += c
    return out+[secs]
def pack(src, dst, id):
    d = json.load(open(f'{src}/{id}.json')); T = TRACKS[id]; full, _ = sf.read(f'{src}/{id}.wav', dtype='float32'); X = {k: sf.read(f'{src}/{id}.{k}.wav', dtype='float32')[0] for k in STEMS if os.path.exists(f'{src}/{id}.{k}.wav')} if T.get('stems') else {'mix': full}
    secs = len(full)/SR; C = cut(d, secs); o = f'{dst}/{id}'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o); size = 0; tmp = tempfile.mkdtemp()
    for i, (a, b) in enumerate(zip(C, C[1:])):
        s0 = int(round((a-M)*SR)); s1 = int(round((b+M)*SR)); hd = []; body = b''
        for k, x in X.items():
            y = np.zeros((s1-s0, 2), np.float32); p0, p1 = max(0, s0), min(len(x), s1); y[p0-s0:p1-s0] = x[p0:p1]
            if np.sqrt((y**2).mean()) < 10**(-70/20): continue
            e = np.array([(y[j:j+512]**2).sum() for j in range(9600, len(y)-9600, 2048)]) if len(y) > 24000 else np.array([1.]); j = 9600+int(e.argmax())*2048 if len(y) > 24000 else 4000; f = y[j:j+512].mean(1); g = np.abs(f).max()+1e-9
            q = enc(y, RATE[k], tmp); hd.append(dict(n=k, o=len(body), l=len(q), at=j, fp=base64.b64encode((f/g*32000).astype('<i2').tobytes()).decode())); body += q
        h = json.dumps(dict(s=hd, len=s1-s0)).encode(); open(f'{o}/{i:02d}.bin', 'wb').write(b'NDM1'+struct.pack('<I', len(h))+h+body); size += 8+len(h)+len(body)
    shutil.rmtree(tmp); r3 = lambda L: [round(v, 3) for v in L]; bt = r3(t for t in d['beats'] if t < secs)
    m = dict(id=id, title=T.get('title', d['title']), role=T['role'], maps=T.get('maps', []), secs=round(secs, 3), stems=list(X), cuts=[round(c, 5) for c in C], bars=[round(b, 4) for b in d['bars'] if b < secs], beats=bt, harmony=[[t, n, p] for t, n, p in d['harmony']], loop=d['loop'], entry=round(d['bars'][T.get('entry', 0)], 4), bytes=size); json.dump(m, open(f'{o}/track.json', 'w'), separators=(',', ':')); print(id, round(secs, 1), 's', len(C)-1, 'chunks', round(size/1e6, 2), 'MB', flush=True)
def index(dst):
    L = []
    for id in TRACKS:
        f = f'{dst}/{id}/track.json'
        if os.path.exists(f): m = json.load(open(f)); L.append({k: m[k] for k in ('id', 'title', 'role', 'maps', 'secs', 'bytes')})
    json.dump(dict(v=1, tracks=L), open(f'{dst}/index.json', 'w'), separators=(',', ':')); print('total', round(sum(t['bytes'] for t in L)/1e6, 1), 'MB in', len(L), 'tracks')
if __name__ == '__main__': [pack(sys.argv[1], sys.argv[2], i) for i in (sys.argv[3:] or [i for i in TRACKS if os.path.exists(f'{sys.argv[1]}/{i}.wav')])]; index(sys.argv[2])
