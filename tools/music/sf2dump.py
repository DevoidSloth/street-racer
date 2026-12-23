"""Pull the raw recordings out of a SoundFont as wav files (data only, nothing is executed). Usage: sf2dump.py in.sf2 outdir"""
import sys, struct, os, re, numpy as np, soundfile as sf
d = open(sys.argv[1], 'rb').read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True); i = 12; smpl = b''; shdr = b''
while i < len(d)-8:
    t, n = d[i:i+4], struct.unpack('<I', d[i+4:i+8])[0]
    if t == b'LIST': i += 12; continue
    if t == b'smpl': smpl = d[i+8:i+8+n]
    if t == b'shdr': shdr = d[i+8:i+8+n]
    i += 8+n+(n & 1)
x = np.frombuffer(smpl[:len(smpl)//2*2], '<i2')
R = [struct.unpack('<20sIIIIIBbHH', shdr[k*46:k*46+46]) for k in range(len(shdr)//46-1)]
for k, r in enumerate(R):  # stereo pairs are written once, left channel first
    nm, a, b, la, lb, sr, key, cor, link, ty = r; nm = re.sub(r'[^A-Za-z0-9#_-]', '_', nm.split(b'\0')[0].decode('latin1'))
    if b <= a or (ty == 2 and link < len(R)): continue
    y = x[a:b]
    if ty == 4: q = R[link]; z = x[q[1]:q[2]]; n = min(len(y), len(z)); y = np.stack([y[:n], z[:n]], 1)
    sf.write(f'{out}/{k:03d}_{nm}_{key}.wav', y, sr)
