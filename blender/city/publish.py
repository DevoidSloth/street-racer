"""Stage: check the built set in work/next, then swap it into the game in one go.
Running dev servers list public files at start-up, so a new file name would 404 for everybody until they restart: the set only uses names that already exist
(lettering atlas = signs.webp; tubes, glyph records and the leaf atlas travel inside boxes.bin, offsets in placements.json 'pack')."""
import os, sys, json, shutil
H = os.path.dirname(os.path.abspath(__file__)); N = H+'/work/next/assets'; P = H+'/work/next/pack'; G = H+'/../../public/assets/city'; os.makedirs(P, exist_ok=True)
pl = json.load(open(N+'/placements.json')); b = open(N+'/boxes.bin', 'rb').read(); pack = {}
for k, f in (('tubes', 'tubes.bin'), ('glyphs', 'glyphs.bin'), ('leaf', 'leaf.webp')): b += b'\0'*(-len(b) % 16); d = open(f'{N}/{f}', 'rb').read(); pack[k] = [len(b), len(d)]; b += d
pl['pack'] = pack; open(P+'/boxes.bin', 'wb').write(b); json.dump(pl, open(P+'/placements.json', 'w'), separators=(',', ':')); shutil.copy(N+'/glyphs.webp', P+'/signs.webp')
for f in 'city.glb lib.glb boards.webp rooms.webp city.json field.bin surface.bin road_marks.webp surf_albedo.webp surf_nrm.webp lightvol.webp lightdir.webp'.split(): shutil.copy(f'{N}/{f}', f'{P}/{f}')
new = [f for f in os.listdir(P) if not os.path.exists(f'{G}/{f}')]; assert not new, f'new file names {new}: running dev servers cannot serve them'
print('packed', pack, sum(os.path.getsize(f'{P}/{f}') for f in os.listdir(P))/1e6, 'MB')
if 'go' in sys.argv:
    for f in os.listdir(P): shutil.copy(f'{P}/{f}', f'{G}/{f}.tmp'); os.replace(f'{G}/{f}.tmp', f'{G}/{f}')
    if os.path.isdir(H+'/work/next/src'): [shutil.copy(f'{H}/work/next/src/{f}', f'{H}/../../src/world/'+('maps/' if f == 'shinko.js' else '')+f) for f in os.listdir(H+'/work/next/src')]
    print('live')
