#!/bin/bash
# Builds pieces and their preview pictures, three at a time. From the night-hunter folder:
#   bash blender/_kit/make.sh 04_furniture/chair 05_decor/clock     a new version of each
#   REDO=1 bash blender/_kit/make.sh ...                            the newest version again
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"; export B
one() {
  d="blender/$1"; log=$("$B" -b --factory-startup --python-exit-code 1 --python "$d/build.py" 2>&1) \
    || { echo "FAILED $1: $(echo "$log" | grep -E 'Error|build.py' | tail -3 | tr '\n' ' ')"; return; }
  echo "$log" | grep -E "PIECE|THIN"
  f=$(ls "$d"/*_v[0-9][0-9].blend | tail -1)
  "$B" -b "$f" --python-exit-code 1 --python blender/_kit/preview.py -- "${f%.blend}.png" 2>&1 | grep -q 'PREVIEW ok' || echo "NO PICTURE $1"
}
export -f one
printf '%s\n' "$@" | xargs -P 3 -I{} bash -c 'one {}'
