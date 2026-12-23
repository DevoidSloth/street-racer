#!/bin/bash
# Build cars in parallel Blender processes: blender/cars.sh [--preview] [ids...]
cd "$(dirname "$0")/.."; F=(); I=()
for a in "$@"; do [[ $a == --* ]] && F+=("$a") || I+=("$a"); done
[ ${#I[@]} -eq 0 ] && I=(seiryu hayate rota kage toge stutt stallion brawler toro bavar raijin boxa shiden hakone tourer isar corsa hane bosozoku keitora)
printf '%s\n' "${I[@]}" | xargs -P 3 -I{} blender -b -P blender/build_cars.py -- {} "${F[@]}" 2>&1 | grep -E "^CAR|^STATS|Error|rror:|Traceback|File \"|BAKE" | sort -u | cut -c1-700
