s=$(python3 - <<'P'
import re;print(re.search(r'per metre (\d+)',open('unfold.log').read()).group(1))
P
)
for d in 158 154 150 146 142; do sed "s/po.padding=3/po.padding=3;po.texels_per_unit=$d/" repack.py > rp.py; python3 rp.py $s | tee rp.log; grep -q 'atlases 1 ' rp.log && break; done
python3 -c "
import numpy as np
a=dict(np.load('cap/atlas_p.npz'));print(a['uv'].max(0));np.savez('cap/atlas.npz',**a)"
