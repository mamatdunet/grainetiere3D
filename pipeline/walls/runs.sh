for n in "$@"; do L=$(grep "^$n " slabs.txt); python3 patch.py $L 2>&1 | grep -v -i "warn\|FEMTree\|Extract\|bad av"; done
