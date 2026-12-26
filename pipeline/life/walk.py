"""Where one can walk in the rebuilt abbey: the height of the floor under each step, nothing where a wall, a table or a hedge stands;
and what each step falls on.

  python3 walk.py <unpacked scene> <newp> <eglise.json> <ground.bin> <leaf.bin> <rooms.f32> <cast.json> <out.bin> [picture.png]
The first four as for cast.py; leaf.bin: the leaves of scene.bin, 20 bytes each; rooms.f32: from rooms.mjs;
cast.json: from cast.py, whose people one may talk to where no wall stands between. From the garth, step after step, on the
ground floor and wherever stairs lead. For pack_walk.mjs. Along the abbey's axes: u to the east, v to the north.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, 'stub')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import open3d as o3d
from scipy import ndimage
from sc import merged, plan, uv, xy
from fly_drone import Model

unpacked, newp, church, ground, leaves, rooms, people, out = map(Path, sys.argv[1:9])
WEST, SOUTH, STEP, WIDE, DEEP = -50., -35., .1, 940, 860
START = (-5., 10., -1.9)
RISE = .40                  # the highest step
BODY = .22                  # half the width of a monk
HEAD = 1.7

P = plan(str(unpacked))
LO, SP = np.array(P['LO'], 'f8'), np.array(P['SP'], 'f8')
model = Model(unpacked)
# On the walls, half of what the rebuilt parts hide stays: see SURFACE_FRAGMENT.
masonry = Model(unpacked)
masonry.mask = masonry.mask * [1, 0]
V, F, D, _ = merged(str(unpacked))
kind = D['m'][F[:, 0]]
kind = (kind <= 3) | (kind >= 10)


def small(t, size=.4):
    """Walls drawn as two triangles, cut into pieces: only a part of one may be gone."""
    done = []
    while len(t):
        side = np.linalg.norm(t - np.roll(t, -1, 1), axis=2)
        fine = side.max(1) < size
        done.append(t[fine])
        t, k = t[~fine], side[~fine].argmax(1)
        n = np.arange(len(t))
        a, b, c = t[n, k], t[n, (k + 1) % 3], t[n, (k + 2) % 3]
        m = (a + b) / 2
        t = np.concatenate([np.stack([a, m, c], 1), np.stack([m, b, c], 1)])
    return np.concatenate(done)


def hollow(p):
    """Inside a room that has a model of its own (see openRoom in color.js)."""
    u, v, z = p.T
    inside = np.zeros(len(p), bool)
    for room in json.loads(ground.with_name('salles.json').read_text()):
        for box in room.get('creux', ()) if room['f'] != 'boutique' else ():
            (x, y, w), (a, b, h), (k, l) = box['at'], box['half'], box.get('lean', (0, 0))
            p, q = (u - k * v + k * y - x) / a, (v - l * u + l * x - y) / b
            inside |= (np.abs(z - w) < h) & ((p * p + q * q < 1) if box.get('round') else (np.maximum(np.abs(p), np.abs(q)) < 1))
    return inside


def kept(t, gone):
    middle = t.mean(1)
    return t[~(gone(middle) | hollow(middle))]


T = np.concatenate([kept(small(V[F[kind]]), masonry.gone), kept(small(V[F[~kind]]), model.gone), np.fromfile(rooms, '<f4').reshape(-1, 3, 3)])
parts = json.loads(church.read_text())['parts']


def rows(path):
    w = np.fromfile(path, 'u1').reshape(-1, 16)
    return uv(LO + w[:, :6].copy().view('<u2') / 65535 * SP)


cv, nv = rows(unpacked / 'church.v'), rows(newp / 'v.bin')
cf = np.fromfile(unpacked / 'church.i', '<u4').reshape(-1, 3)
cf = np.concatenate([cf[parts[n][0] // 3:sum(parts[n][:2]) // 3] for n in ('church', 'galleries', 'refectory')])
nf = np.fromfile(newp / 'i.bin', '<u4').reshape(-1, 3)
g = np.fromfile(ground, 'u1')[:475 * 500 * 9].reshape(475, 500, 9)
heights = g[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8
gx, gy = np.meshgrid(-49.9 + .2 * np.arange(500), -39.9 + .2 * np.arange(475))
gv = uv(np.stack([gx, gy, heights], -1).reshape(-1, 3))
a = (np.arange(474)[:, None] * 500 + np.arange(499)).ravel()
gf = np.concatenate([np.stack([a, a + 1, a + 501], 1), np.stack([a, a + 501, a + 500], 1)])
middle = gv[gf].mean(1)
soil = Model(unpacked)
soil.mask = soil.mask * [.24 / .75, 1]
gf = gf[~(soil.gone(middle) | hollow(middle))]
V, F = T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3)
n1, n2, n3 = len(V), len(V) + len(cv), len(V) + len(cv) + len(nv)
scene = o3d.t.geometry.RaycastingScene()
scene.add_triangles(np.concatenate([V, cv, nv, gv]).astype('f4'), np.concatenate([F, cf + n1, nf + n2, gf + n3]).astype('u4'))
rays = lambda o, d: scene.cast_rays(o3d.core.Tensor(np.concatenate([o, np.broadcast_to(d, o.shape)], -1).astype('f4')))['t_hit'].numpy()

# What grows at the height of a man. Where the garth is a lawn and the big trees make way, nothing (see recule in color-shaders.js).
q = uv(np.fromfile(leaves, 'u1').reshape(-1, 20)[:, :6].copy().view('<u2') / 65535 * SP + LO)
u, v, z = q.T
garth = (u > -15.6) & (u < 8.4) & (v > .2) & (v < 26.3)
west = (u < -25.5) & (v > -22) & (v < 37)
south = (u > -25) & (u < 6) & (v < -20) & (v > -50)
q = q[~(garth | west | south | model.gone(q))]
green = np.zeros((DEEP, WIDE), 'f4')
i, j = ((q[:, 0] - WEST) / STEP).astype(int), ((q[:, 1] - SOUTH) / STEP).astype(int)
x, y, _ = xy(q).T
land = heights[np.clip(((y + 39.9) / .2).round().astype(int), 0, 474), np.clip(((x + 49.9) / .2).round().astype(int), 0, 499)]
ok = (i >= 0) & (j >= 0) & (i < WIDE) & (j < DEEP) & (q[:, 2] - land > .35) & (q[:, 2] - land < 1.7)
np.add.at(green, (j[ok], i[ok]), 1)
hedge = ndimage.uniform_filter(green, 5) * 25 > 9
# Not to be entered: the rooms the monks of today live in, dark inside, and the garage where the sacristy was.
CLOSED = ((4.7, -14.2, 24.6, -3.7), (12.8, -3.7, 24.6, -.05), (12.7, 14.9, 24.6, 20.3))
shut = np.zeros((DEEP, WIDE), bool)
for a, b, c, d in CLOSED:
    shut[int((b - SOUTH) / STEP):int((d - SOUTH) / STEP), int((a - WEST) / STEP):int((c - WEST) / STEP)] = True
hedge |= shut

floor = np.full((DEEP, WIDE), np.nan)
wall = np.zeros((DEEP, WIDE), bool)
at = lambda i, j: (WEST + (i + .5) * STEP, SOUTH + (j + .5) * STEP)
i0, j0 = int((START[0] - WEST) / STEP), int((START[1] - SOUTH) / STEP)
floor[j0, i0] = START[2]
front = (np.array([i0]), np.array([j0]))
while len(front[0]):
    ways = []
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        i, j = front
        a, b = i + di, j + dj
        k = (a >= 1) & (b >= 1) & (a < WIDE - 1) & (b < DEEP - 1)
        k[k] &= np.isnan(floor[b[k], a[k]])
        i, j, a, b = i[k], j[k], a[k], b[k]
        if not len(i):
            continue
        z = floor[j, i]
        here, there = np.stack([*at(i, j), z], 1), np.stack([*at(a, b), z], 1)
        free = np.ones(len(i), bool)
        for up in (.48, .8, 1.2, 1.6):
            free &= rays(here + [0, 0, up], [di, dj, 0]) > STEP * 1.05
        down = z + 1. - rays(there + [0, 0, 1.], [0, 0, -1])
        free &= np.abs(down - z) < RISE
        free[free] &= rays(np.column_stack([there[free, :2], down[free] + .4]), [0, 0, 1]) > HEAD - .4
        free &= ~hedge[b, a]
        wall[b[~free], a[~free]] = True
        ways.append((a[free], b[free], down[free]))
    a, b, z = (np.concatenate(w) for w in zip(*ways)) if ways else (np.array([], int),) * 3
    if not len(a):
        break
    _, one = np.unique(b * WIDE + a, return_index=True)
    a, b, z = a[one], b[one], z[one]
    floor[b, a] = z
    front = (a, b)

np.save('floor.npy', floor)
wall |= np.isnan(floor)
reach = int(np.ceil(BODY / STEP))
gy, gx = np.mgrid[-reach:reach + 1, -reach:reach + 1]
wide = ndimage.binary_dilation(wall & ndimage.binary_dilation(~np.isnan(floor), iterations=1), np.hypot(gx, gy) * STEP <= BODY + .001) | np.isnan(floor)
label, _ = ndimage.label(~wide)
free = label == label[j0, i0]
# No jolt from one flagstone to the next.
z = np.where(free, floor, 0)
weight = ndimage.gaussian_filter(free.astype('f8'), 1.2)
smooth = ndimage.gaussian_filter(z, 1.2) / np.maximum(weight, 1e-6)
low = float(np.floor(smooth[free].min() * 10) / 10)
print('walkable m2', free.sum() * STEP ** 2, 'from', smooth[free].min().round(2), 'to', smooth[free].max().round(2))
scale = .04
grid = np.where(free, np.clip(np.round((smooth - low) / scale), 0, 254) + 1, 0).astype('u1')
# What is underfoot, and how much the place rings: for the sound of the steps (see steps.js).
SURFACES = ('stone', 'tile', 'wood', 'gravel', 'grass', 'soil', 'straw')
kinds = np.concatenate([np.zeros(n1, 'u1'), np.fromfile(unpacked / 'church.v', 'u1').reshape(-1, 16)[:, 9], np.fromfile(newp / 'v.bin', 'u1').reshape(-1, 16)[:, 9], np.zeros(len(gv), 'u1')])
corner = np.concatenate([F[:, 0], cf[:, 0] + n1, nf[:, 0] + n2, gf[:, 0] + n3])
j, i = np.nonzero(free)
spot = np.stack([*at(i, j), floor[j, i]], 1)
hit = scene.cast_rays(o3d.core.Tensor(np.concatenate([spot + [0, 0, .3], np.broadcast_to([0, 0, -1.], spot.shape)], 1).astype('f4')))['primitive_ids'].numpy().astype('i8')
hit = corner[np.minimum(hit, len(corner) - 1)]
under = np.zeros(len(spot), 'u1')
for of, name in ((13, 'tile'), (15, 'wood'), (20, 'straw'), (18, 'straw'), (19, 'straw'), (28, 'straw'), (22, 'soil'), (23, 'soil')):
    under[kinds[hit] == of] = SURFACES.index(name)
k = np.arange(64) + .5
z = 1 - 1.15 * k / 64
sky = np.stack([np.sqrt(1 - z * z) * np.cos(2.399963 * k), np.sqrt(1 - z * z) * np.sin(2.399963 * k), z], 1)
coarse = np.unique((j // 4) * WIDE + i // 4, return_index=True, return_inverse=True)
some = spot[coarse[1]] + [0, 0, 1.6]
far = np.stack([rays(some, np.broadcast_to(d, some.shape)) for d in sky], 1)
shut_in, over = np.isfinite(far).mean(1), np.isfinite(far[:, sky[:, 2] > .75]).mean(1)
room = np.minimum(far, 25).mean(1)
# 0: under the sky, 1: a room, 2: a gallery or a hall, 3: the church.
ring = np.where((shut_in < .72) | (over < .7), 0, np.where(room > 8.3, 3, np.where(room > 4, 2, 1)))
ring = ring[coarse[2].ravel()]
u, v = spot[:, 0], spot[:, 1]
lawn = (u > -15.6) & (u < 8.4) & (v > .2) & (v < 26.3)
x, y, _ = xy(spot).T
bare = g[np.clip(((y + 39.9) / .2).round().astype(int), 0, 474), np.clip(((x + 49.9) / .2).round().astype(int), 0, 499), 8]
soft = ((hit >= n3) | (lawn & (u > -14.6))) & (ring == 0)
under[soft] = np.where(lawn[soft] | (bare[soft] < 90), SURFACES.index('grass'), SURFACES.index('gravel'))
np.savez('under.npz', i=i, j=j, under=under, ring=ring)
ground_kind = np.zeros((DEEP, WIDE), 'u1')
ground_kind[j, i] = 1 + under + 8 * ring
print('underfoot, m2', {name: int((under == k).sum() * STEP ** 2) for k, name in enumerate(SURFACES)}, 'rings, m2', (np.bincount(ring, minlength=4) * STEP ** 2).astype(int))
out.write_bytes(grid.tobytes() + ground_kind.tobytes())
# How far each one who keeps still can be seen from, tenths of a metre in each of these directions.
WAYS, FAR = 24, 3.5
cast = json.loads(people.read_text())
sight = {}
for rank, one in enumerate(cast['cast']):
    if one['p'][1] > 1 or not one['h']:
        continue
    eyes = uv(np.array([cast['samples'][one['p'][0]][:3]], 'f8'))[0] + [0, 0, 1.15 if one['b'].startswith(('sit_', 'kneeler')) else 1.5]
    turn = 2 * np.pi * np.arange(WAYS) / WAYS
    d = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1)
    # From a little ahead, for no beam to start inside what they hold.
    far = np.minimum(rays(eyes + .1 * d, d) + .1, FAR)
    sight[rank] = ''.join('0123456789abcdefghijklmnopqrstuvwxyz'[int(x * 10)] for x in far)
out.with_suffix('.json').write_text(json.dumps({'west': WEST, 'south': SOUTH, 'step': STEP, 'wide': WIDE, 'deep': DEEP, 'low': low, 'scale': scale, 'sight': sight}))
if len(sys.argv) > 9:
    from PIL import Image
    im = np.zeros((DEEP, WIDE, 3), 'u1')
    im[~np.isnan(floor)] = (90, 60, 60)
    im[free] = np.stack([grid[free]] * 3, 1) // 2 + 110
    im[hedge & ~shut] = (0, 90, 0)
    Image.fromarray(im[::-1]).resize((WIDE * 2, DEEP * 2)).save(sys.argv[9])
