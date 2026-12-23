#!/bin/zsh
# Rebuild the people.   blender/people/build.sh nav [maps]        walk areas only: run this whenever a map has changed (needs a game server, URL=http://localhost:5197)
#                       WORK=<folder> blender/people/build.sh all  props, heads, outfits (about ten minutes, three Blenders at a time), packing and walk areas
# The inputs (body data and motion, already extracted from the sources in public/assets/people/CREDITS.md) are in blender/people/data.
set -e; cd "${0:A:h}/../.."; URL=${URL:-http://localhost:5197}; MAPS=${2:-shinko,amalfa,akagane,nordhavn}; OUT=$PWD/public/assets/people
if [ "$1" = all ]; then
  : ${WORK:?set WORK to a work folder}; mkdir -p $WORK/out; cp -n blender/people/data/*.npz $WORK/ || true; python3 blender/people/props.py $WORK
  all=($(grep -oE '^def [a-z_]+\(w\)' blender/people/outfits.py | sed 's/def //;s/(w)//' | grep -v geta) $(python3 -c "import ast;t=ast.parse(open('blender/people/heads.py').read());print(' '.join('head:'+k.value for n in t.body if isinstance(n,ast.Assign) and n.targets[0].id=='CAST' for k in n.value.keys))"))
  a=("" "" ""); k=1; for n in $all; do a[$k]="${a[$k]:+$a[$k],}$n"; k=$((k%3+1)); done
  for w in $a; do blender -b --factory-startup -P blender/people/make.py -- $WORK $w & done; wait
  python3 blender/people/pack.py $WORK $OUT
elif [ "$1" != nav ]; then sed -n 2,4p $0; exit 1; fi
python3 tools/gpu.py node blender/people/nav.mjs $MAPS --url $URL
