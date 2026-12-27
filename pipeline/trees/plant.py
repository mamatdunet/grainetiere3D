"""Where the trees stand: takes the leaves of the trees out of the coloured model, for whole trees (see grow.mjs) to take
their place, at the place, height and width measured by the laser.

  python3 plant.py <unpacked scene>
The scene as opened by scene_codec.mjs. Writes the leaves of scene.bin (hedges and low plants first, then what grows on the walls,
which the rebuilt abbey does without) and app/src/color/arbres-places.json. Axes: u to the east, v to the north, in metres.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

COLOR = Path(__file__).resolve().parents[2] / 'app' / 'src' / 'color'
SCENE = Path(sys.argv[1])
# Model, u, v, height, half width; then whether it stands in the rebuilt abbey: moved west, away, or as it is.
OAKS = [('chene', -40.5, 19, 25, 10.5), ('chene2', -38.8, 5.5, 24, 9.3), ('chene', -8.5, -35.5, 19.5, 8.8), ('chene2', -55.5, 52, 16, 8.5),
        ('chene', 67.6, -9.5, 18, 7.5), ('chene2', -47.3, -66.6, 17, 6)]
POPLARS = [('tremble', *p) for p in ((24.2, -43.8, 29.5, 3.2), (21.2, -49.5, 28, 2.4), (27.6, -49, 27.5, 2.4), (18.9, -55.4, 28.5, 2.6), (41.3, -47.5, 28, 2.5), (49, -41.5, 29, 3.3), (46, -46.5, 27, 2.4))]
ASHES = [('frene' if k % 2 else 'frene2', *p) for k, p in enumerate((
    (-43.3, -11.8, 13.5, 5.2), (-43, -21, 8, 3.6), (-5.5, -44, 14, 5), (-13, -45, 12.5, 5), (-31.4, -67.4, 13, 5.5), (-24.4, -69.2, 13.5, 4.5), (-18.6, -65.4, 15, 6),
    (-2.9, -61.6, 9.5, 4), (14, -55, 7.5, 4), (44, -22.5, 8.6, 4), (43.5, -29.5, 8, 3.6), (44.2, -36, 8, 3.2), (54.3, -23.3, 11.5, 4.6), (61.7, -3.6, 13, 5.5),
    (54.9, 1.3, 10.8, 4.2), (55.4, 9, 10.5, 3.8), (64.7, 15.4, 8.7, 3.3), (46.4, 5, 8, 4), (45.4, -1.5, 8, 3.3), (45.6, 11.8, 7.4, 3.7), (44.8, 21.5, 6.4, 3.2),
    (44.6, 28.8, 7.4, 3.3), (43.9, 35.2, 8, 3.4), (44.4, 42.7, 5.6, 2.8), (44.7, 50.1, 6.3, 2.7), (31.6, 62, 7.2, 4.5), (36, 56, 6, 3), (44.8, 62.5, 7, 3.2),
    (29.9, 75, 7, 4), (26.8, 84.3, 10.7, 5), (35.6, 89.7, 13, 5.2), (23.1, 90.7, 12.5, 4.6), (-66, 59, 9, 4), (-81.2, 39.6, 10, 4.6)))]
BUSHES = [('buisson', *p) for p in ((29.4, 6.2, 4.2, 2), (28.2, 9.6, 2.8, 1.7), (-42, 30.5, 6, 3))]
TREES = OAKS + POPLARS + ASHES + BUSHES

COS, SIN = .94552, .32556
plan = json.loads((SCENE / 'scene.json').read_text())
LO, SP = np.array(plan['LO'], 'f8'), np.array(plan['SP'], 'f8')
along = lambda p: np.stack([p[:, 0] * COS - p[:, 1] * SIN, p[:, 0] * SIN + p[:, 1] * COS, p[:, 2]], 1)
back = lambda u, v: (u * COS + v * SIN, -u * SIN + v * COS)
ground = np.frombuffer((COLOR / 'ground.bin').read_bytes()[:475 * 500 * 9], 'u1').reshape(475, 500, 9)
heights = ground[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8


def corners(name, low, span):
    return low + np.fromfile(SCENE / f'{name}.v', 'u1').reshape(-1, 16)[:, :6].copy().view('<u2') / 65535 * span


far = corners('far', np.array(plan['R0'], 'f8'), np.array(plan['RS'], 'f8'))
far = far[(np.abs(far[:, :2]) < 260).all(1)]
around = cKDTree(far[:, :2])


def land(x, y):
    """The ground: from its grid, or from the fields around."""
    i, j = (x + 49.9) / .2, (y + 39.9) / .2
    if 0 <= i <= 499 and 0 <= j <= 474:
        return float(heights[int(j), int(i)])
    return float(np.percentile(far[around.query([x, y], 12)[1], 2], 20))


leaves = np.fromfile(SCENE / 'leaves', 'u1').reshape(-1, 20)
place = LO + leaves[:, :6].copy().view('<u2') / 65535 * SP
u, v, z = along(place).T
high = z - heights[np.clip(((place[:, 1] + 39.9) / .2).round().astype(int), 0, 474), np.clip(((place[:, 0] + 49.9) / .2).round().astype(int), 0, 499)]
CELL, SIDE = .5, 400
cell = lambda a, b: (((b + 100) / CELL).astype(int), ((a + 100) / CELL).astype(int))
built = np.zeros((SIDE, SIDE), bool)
for part in plan['parts']:
    if part['n'] != 'far':
        p = along(corners(part['n'], LO, SP))
        # But for the bush by the way to the fields (material 6), which is no wall.
        bush = np.fromfile(SCENE / f"{part['n']}.v", 'u1').reshape(-1, 16)[:, 9] == 6
        built[cell(*p[(p[:, 2] > .5) & ~(bush & (p[:, 2] < 3))][:, :2].T)] = True
close = np.where(high > 2.1, ndimage.binary_dilation(built, iterations=2)[cell(u, v)], ndimage.binary_dilation(built)[cell(u, v)])
gone = (high > 2.1) & ~close
for _, a, b, tall, wide in TREES:
    gone |= (np.hypot(u - a, v - b) < wide * 1.05) & (high > (.2 if tall < 5 else 1.5)) & (~close | (tall < 5))
# What hung over the west wall, from trees that are whole now.
gone |= (u < -25) & (v > -11) & (v < 32) & (high > 1.4)
kept = ~gone
# No leaf hangs alone in the air.
tree = cKDTree(place[kept])
alone = tree.query(place[kept], 7)[0][:, -1] > .38
kept[np.flatnonzero(kept)[alone]] = False
climbing = kept & close & (high > .5)
# A hedge of loose leaves would float: a bush stands for each step of it, as high as measured there, and only what lies on the ground is kept.
hedge = kept & ~climbing & (high > .4)
rows, which, many = np.unique(np.floor(np.stack([u, v], 1)[hedge] / 1.15).astype(int), axis=0, return_inverse=True, return_counts=True)
which = which.ravel()
HEDGES = []
for k in np.argsort(-many):
    mine = np.flatnonzero(hedge)[which == k]
    tall = np.percentile(high[mine], 92) + .12
    a, b = u[mine].mean(), v[mine].mean()
    if many[k] >= 10 and tall > .62 and all(np.hypot(a - p, b - q) > .85 for _, p, q, *_ in HEDGES):
        HEDGES.append(('haie', a, b, tall, min(.72 + .26 * tall, 1.2)))
kept &= ~hedge
print('bushes in the hedges', len(HEDGES))
order = np.concatenate([np.flatnonzero(kept & ~climbing), np.flatnonzero(climbing)])
print('leaves', len(leaves), 'kept', len(order), 'of which on the walls', climbing.sum())
leaves[order].tofile(SCENE / 'leaves.kept')

laps = json.loads((COLOR.parent / 'drone.json').read_text())


def in_the_way(lap, x, y, z, wide, tall):
    """When, along a drone's way, it would fly through this tree."""
    way = np.array(laps[lap])[:, :3]
    return np.flatnonzero((way[:, 2] < z + tall + .6) & (np.hypot(way[:, 0] - x, way[:, 1] - y) < wide + .6))


done = {}
for name, a, b, tall, wide in TREES + HEDGES:
    x, y = back(a, b)
    moved = a < -25.5 and -22 < b < 37 and a > -58
    hidden = (-25 < a < 6 and -50 < b < -20) or (name == 'buisson' and a < 0)
    if name == 'haie':
        # Nothing grows across the gate to the courtyard.
        if -6.6 < a < -.65 and -21 < b < -6.5:
            continue
        # As for the leaves before them, see recule in color-shaders.js: the west, the garth, the way out to the fields.
        moved = -58 < a < -27.2 and (-22 if a < -39 else -13 if a < -36.5 else -7) < b < 37
        hidden = np.hypot(a + 10.8, b - 10.5) < 5 or np.hypot(a + .8, b - 15.8) < 2.2 or (25 < a < 30.5 and -1.8 < b < 3.8)
    p, q = back(a - 38, b) if moved else (x, y)
    if name == 'haie':
        # A bush makes way for the drone, on each of its two flights.
        if len(in_the_way('today', x, y, land(x, y), wide, tall)):
            continue
        hidden |= len(in_the_way('rebuilt', p, q, land(p, q), wide, tall)) > 0
    done.setdefault(name, []).append([round(float(n), 2) for n in (x, y, land(x, y), p, q, -90 if hidden else land(p, q), wide, tall, (a * 7.3 + b * 3.1) % 6.28)])
(COLOR / 'arbres-places.json').write_text(json.dumps({'grimpe': int(climbing.sum()), 'arbres': done}, separators=(',', ':')) + '\n')
for lap, k in (('today', 0), ('rebuilt', 3)):
    for name, trees in done.items():
        for t in trees:
            met = in_the_way(lap, *t[k:k + 3], *t[6:8])
            if len(met):
                print('IN THE WAY', lap, name, t, 'at', met[[0, -1]] / laps['rate'])
