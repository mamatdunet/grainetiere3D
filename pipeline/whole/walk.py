"""Where one can walk when the whole abbey stands, upstairs too: under the feet of whom goes from the garth step after step, by every door and stair.
Usage : python3 walk.py <ground.bin> <folder of the unpacked church> <walk.bin of life/walk.py, or marche.* unpacked> <folder of light.py> -> walk.bin, walk.json
Out of the buildings, what life/walk.py found stays. A place may hold several floors, one above the other: as many maps, the lowest first."""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'walls')]
import rooms_of
import sc
from plan import *

ground, un, before, lit = sys.argv[1:5]
old = json.load(open(before.replace('.bin', '.json')))
W, S, STEP, WIDE, DEEP, LOW, SCALE = (old[k] for k in ('west', 'south', 'step', 'wide', 'deep', 'low', 'scale'))
maps = np.fromfile(before, 'u1').reshape(-1, DEEP, WIDE)
half = len(maps) // 2
OLD, UNDER = maps[0], maps[half]
P = sc.plan(un)
LO, SP = np.array(P['LO'], 'f8'), np.array(P['SP'], 'f8')
place = lambda w: sc.uv(LO + w[:, :6].copy().view('<u2') / 65535 * SP)
e, n = json.load(open(f'{un}/eglise.json'))['parts'], json.load(open(f'{lit}/n.json'))
cv, cf = np.fromfile(f'{un}/church.v', 'u1').reshape(-1, 16), np.fromfile(f'{un}/church.i', '<u4').reshape(-1, 3)
kf = np.concatenate([np.delete(cf[e[k][0] // 3:sum(e[k][:2]) // 3], n['gone'].get(k, []), 0) for k in ('church', 'galleries', 'refectory', 'life', 'chaire', 'farm')])
nv, nf = np.fromfile(f'{lit}/v.bin', 'u1').reshape(-1, 16), np.fromfile(f'{lit}/i.bin', '<u4').reshape(-1, 3)
g = np.frombuffer(open(ground, 'rb').read()[:475 * 500 * 9], 'u1').reshape(475, 500, 9)
gz = g[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8
gx, gy = np.meshgrid(-49.9 + .2 * np.arange(500), -39.9 + .2 * np.arange(475))
gv = sc.uv(np.stack([gx, gy, gz], -1).reshape(-1, 3))
a = (np.arange(474)[:, None] * 500 + np.arange(499)).ravel()
gf = np.concatenate([np.stack([a, a + 1, a + 501], 1), np.stack([a, a + 501, a + 500], 1)])
cloister = shapely.box(-21.4, -3.8, 12.6, 31.2) - shapely.box(-15.5, .3, 8.4, 25.9)      # its ground of today, higher in places than the paving, is not drawn either
gf = gf[~(shapely.contains_xy(rooms_of.FOOT | cloister, gv[:, 0], gv[:, 1]))[gf].any(1)]
V = np.concatenate([place(cv), place(nv), gv])
F = np.concatenate([kf, nf + len(cv), gf + len(cv) + len(nv)])
KIND = np.concatenate([cv[:, 9], nv[:, 9], np.full(len(gv), 5)])[F[:, 0]]
scene = rtcs.EmbreeScene()
TriangleMesh(scene, V[F].astype('f4'))


def rays(o, d):
    return scene.run(o.astype('f4'), np.broadcast_to(d, o.shape).astype('f4').copy(), query='INTERSECT', output=True)


far = lambda o, d: rays(o, d)['tfar'] if len(o) else np.zeros(0)
RISE, BODY, HEAD, MOST = .46, .16, 1.7, 5
gj, gi = np.mgrid[0:DEEP, 0:WIDE]
U_, V_ = W + (gi + .5) * STEP, S + (gj + .5) * STEP
region = shapely.contains_xy(rooms_of.FOOT.buffer(1.1), U_, V_) & (V_ < 29.3)
region |= shapely.contains_xy(shapely.box(11., 19., 24.6, 24.), U_, V_)             # the transept, the night stair
H = np.full((MOST, DEEP, WIDE), np.nan)
H[0] = np.where((OLD > 0) & ~region, LOW + (OLD - 1.) * SCALE, np.nan)
edge = ndimage.binary_dilation(region) & ~region & (OLD > 0)
fj, fi = np.nonzero(edge)
fz = H[0, fj, fi]
# and where it already was free, inside : the door of a room is not always at its edge
sj, si = np.nonzero(region & (OLD > 0) & (V_ > .5) & (U_ > -14) & (U_ < 11))
turn = 0
while len(fi):
    ways = []
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        a, b = fi + di, fj + dj
        k = region[b, a]
        a, b, i, j, z = a[k], b[k], fi[k], fj[k], fz[k]
        k = ~(np.abs(H[:, b, a] - z) < .45).any(0)
        a, b, i, j, z = a[k], b[k], i[k], j[k], z[k]
        if not len(a):
            continue
        here = np.column_stack([W + (i + .5) * STEP, S + (j + .5) * STEP, z])
        there = np.column_stack([W + (a + .5) * STEP, S + (b + .5) * STEP, z])
        ok = np.ones(len(a), bool)
        for up in (.48, .8, 1.2, 1.6):
            ok &= far(here + [0, 0, up], [di, dj, 0]) > STEP * 1.05
        # A little around too : two flagstones may leave a hair between them.
        down = np.stack([z + .8 - far(there + [x, y, .8], [0, 0, -1]) for x, y in ((0, 0), (.04, .02), (-.04, -.02))])
        down = np.where(np.abs(down - z) < RISE, down, -99).max(0)
        ok &= down > -50
        k = np.flatnonzero(ok)
        ok[k] = far(np.column_stack([there[k, :2], down[k] + .4]), [0, 0, 1]) > HEAD - .4
        ways.append(np.column_stack([a[ok], b[ok], down[ok]]))
    if not ways:
        break
    new = np.concatenate(ways)
    _, one = np.unique(np.round(new[:, 1]) * 1e7 + new[:, 0] * 1e2 + np.round(new[:, 2] / .5), return_index=True)
    fi, fj, fz = [], [], []
    for a, b, z in new[one]:
        a, b = int(a), int(b)
        c = H[:, b, a]
        if (np.abs(c - z) < .45).any():
            continue
        k = np.flatnonzero(np.isnan(c))
        if not len(k):
            continue
        H[k[0], b, a] = z
        fi.append(a), fj.append(b), fz.append(z)
    fi, fj, fz = np.array(fi, int), np.array(fj, int), np.array(fz)
    turn += 1
print('steps', turn, 'cells of each floor', (~np.isnan(H)).sum((1, 2)))
# room for the shoulders : floor all around, at about the same height
J, I = slice(int((-22 - S) / STEP), int((32 - S) / STEP)), slice(int((-39 - W) / STEP), int((36 - W) / STEP))
near, whole, H = np.ones(H[:, J, I].shape, bool), H, H[:, J, I]
R = int(np.ceil(BODY / STEP))
for dj in range(-R, R + 1):
    for di in range(-R, R + 1):
        d = np.hypot(di, dj) * STEP
        if d == 0 or d > BODY + .001:
            continue
        o = np.roll(H, (dj, di), (1, 2))
        near &= (np.abs(o[None] - H[:, None]) < .35 + d).any(1)
H = np.where(near | ~region[J, I], H, np.nan)
whole[:, J, I] = H
H = whole
# what can still be reached from the garth
rank = np.full(H.shape, -1)
l, j, i = np.nonzero(~np.isnan(H))
rank[l, j, i] = np.arange(len(l))
A, B = [], []
for dj, di in ((0, 1), (1, 0)):
    for k in range(MOST):
        o, z = rank[k, j + dj, i + di], H[k, j + dj, i + di]
        with np.errstate(invalid='ignore'):
            ok = (o >= 0) & (np.abs(z - H[l, j, i]) < RISE + .05)
        A.append(np.flatnonzero(ok)), B.append(o[ok])
A, B = np.concatenate(A), np.concatenate(B)
_, label = connected_components(coo_matrix((np.ones(len(A), 'i1'), (A, B)), shape=(len(l),) * 2), directed=False)
j0, i0 = int((10. - S) / STEP), int((-5. - W) / STEP)
gone = label != label[rank[0, j0, i0]]
H[l[gone], j[gone], i[gone]] = np.nan
# from the lowest up, no jolt from one flagstone to the next
H = np.sort(H, 0)
layers = int((~np.isnan(H)).any((1, 2)).sum())
H = H[:layers]
soft = H.copy()
tot, cnt = np.nan_to_num(H), (~np.isnan(H)).astype('f8')
for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
    o = np.roll(H, (dj, di), (1, 2))
    for k in range(layers):
        ok = np.abs(o[k] - H) < .25
        tot += np.where(ok, o[k], 0)
        cnt += ok
soft = np.where(np.isnan(H), 0, tot / np.maximum(cnt, 1))
out = np.where(np.isnan(H), 0, np.clip(np.round((soft - LOW) / SCALE), 0, 254) + 1).astype('u1')
under = np.zeros_like(out)
l, j, i = np.nonzero(out)
spot = np.column_stack([W + (i + .5) * STEP, S + (j + .5) * STEP, H[l, j, i]])
kept = ~region[j, i]
under[l[kept], j[kept], i[kept]] = np.maximum(UNDER[j[kept], i[kept]], 1)
l, j, i, spot = l[~kept], j[~kept], i[~kept], spot[~kept]
hit = KIND[rays(spot + [0, 0, .3], [0, 0, -1])['primID']]
SURFACES = ('stone', 'tile', 'wood', 'gravel', 'grass', 'soil', 'straw')
kind = np.zeros(len(spot), 'u1')
for of, name in ((13, 'tile'), (15, 'wood'), (20, 'straw'), (18, 'straw'), (19, 'straw'), (28, 'straw'), (22, 'soil'), (23, 'soil'), (5, 'gravel')):
    kind[hit == of] = SURFACES.index(name)
grass = (hit == 5) & (UNDER[j, i] > 0)
kind[grass] = (UNDER[j, i][grass] - 1) % 8
k = np.arange(48) + .5
z = 1 - 1.15 * k / 48
sky = np.stack([np.sqrt(1 - z * z) * np.cos(2.399963 * k), np.sqrt(1 - z * z) * np.sin(2.399963 * k), z], 1)
cell, one, back = np.unique((l * 1000 + j // 4) * 1000 + i // 4, return_index=True, return_inverse=True)
T = np.stack([far(spot[one] + [0, 0, 1.6], d) for d in sky], 1)
shut, over, room = (T < 1e3).mean(1), (T[:, sky[:, 2] > .75] < 1e3).mean(1), np.minimum(T, 25).mean(1)
ring = np.where((shut < .72) | (over < .7), 0, np.where(room > 8.3, 3, np.where(room > 4, 2, 1)))[back.ravel()]
under[l, j, i] = 1 + kind + 8 * ring
print('floors', layers, 'm2', (out > 0).sum((1, 2)) * STEP ** 2, 'highest', np.nanmax(H))
for r in rooms_of.ROOMS:
    m = shapely.contains_xy(r['shape'], U_, V_)
    with np.errstate(invalid='ignore'):
        got = ((H > r['low'] - .1) & (H < r['high'] - 1.5) & m).sum() * STEP ** 2
    print(f"  {r['name']:12s} {got:6.1f} m2 of {r['shape'].area:6.1f}", '' if got > .25 * r['shape'].area else '   <<<')
# The rooms may all be reached and the stair still be cut, one coming to its two ends by other ways : every step of it must be there.
m = shapely.contains_xy(rooms_of.ROOMS[0]['shape'], U_, V_)
z = np.sort(np.r_[KITCHEN_Z, H[:, m][~np.isnan(H[:, m])], T_FLOORS[2]])
z = z[(z >= KITCHEN_Z) & (z <= T_FLOORS[2])]
print('  the spiral stair, its highest step', np.diff(z).max().round(2), 'm', '' if np.diff(z).max() < RISE else '   <<<')
np.concatenate([out, under]).tofile('walk.bin')
json.dump({**{k: old[k] for k in ('west', 'south', 'step', 'wide', 'deep', 'low', 'scale')}, 'floors': layers, 'sight': old['sight']}, open('walk.json', 'w'))
np.save('floors.npy', H)
