#!/bin/sh
# Every piece of the whole abbey, each in its own file, in the folder one stands in, then their light.
#   sh build.sh <ground.bin> <folder of the unpacked church> [python]
here=$(cd "$(dirname "$0")" && pwd); py=${3:-python3}
for f in west tower gallery east rooms; do $py $here/$f.py $1 & done; wait
$py $here/roofs.py $2
$py $here/light.py $1 $2 west,tower,gallery,east,rooms,roofs
