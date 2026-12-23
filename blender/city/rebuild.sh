#!/bin/zsh
# Rebuild every city asset: blender/city/rebuild.sh [fast]   (needs blender, node + playwright chromium, python3 with numpy scipy pillow contourpy)
# "fast" reuses the Cycles renders (interiors, adverts). Everything is built in work/next/assets; public/assets/city is only replaced when the set is complete.
# Renders and the browser go through tools/gpu.py. Tune signs in signs.py, words in lexicon.py, buildings in build.py.
set -e; cd "${0:A:h}/../.."; N=blender/city/work/next/assets; mkdir -p $N; export CITY_OUT=$PWD/$N
python3 blender/city/layout.py                                  # roads, lots, furniture, field.bin, surface.bin, markings
cp $N/city.json blender/city/work/city_base.json; cp $N/field.bin blender/city/work/field_base.bin   # build.py adds parked cars to a copy of these
python3 blender/city/textures.py; python3 blender/city/leaves.py                                     # tileable surfaces, leaf sprays
[[ "$1" == fast && -f blender/city/work/room_31.png ]] || python3 tools/gpu.py blender -b -P blender/city/rooms.py
blender -b -P blender/city/props.py                             # props in all their variants, trees, parked cars -> lib.glb, work/variants.json
python3 tools/gpu.py node blender/city/art.mjs; python3 blender/city/pack.py                         # screens, vending fronts, plates; road_marks.webp
python3 blender/city/build.py                                   # buildings, shops, signs, streets -> city.glb boxes.bin tubes.bin glyphs.* placements.json city.json
python3 blender/city/lightvol.py                                # occluded light volume
python3 blender/city/repcheck.py $N blender/city/work/items_new.json                                 # repetition check
python3 blender/city/publish.py go                             # pack and swap into public/assets/city
