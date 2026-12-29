"""Those who live in the whole abbey : the ones of life/cast.py, their feet on its floors and in its light, then some more in the rooms upstairs and in the east range.
Usage : python3 people.py <folder of the unpacked church> <folder of light.py> <walk's floors.npy>   (writes app/src/color/gens.json and gens.bin again, and
in walk.json, next to floors.npy, from how far those who keep still are seen)
The first ones keep their rank, that dialogues.json knows them by. Everybody here is invented."""
import json
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'walls')]
import rooms_of
import sc
import shapely
from plan import *

un, lit, floors = sys.argv[1:4]
COLOR = HERE.parent.parent / 'app/src/color'
told = json.load(open(COLOR / 'gens.json'))
data = open(COLOR / 'gens.bin', 'rb').read()
FIRST, PLACES = 106, 724                         # those of life/cast.py
tail, count = told['places']
where = np.frombuffer(data[tail:tail + PLACES * 12], '<f4').reshape(-1, 3)
cast = told['cast'][:FIRST]
at = sc.uv(where.astype('f8'))
E, N, W, S = 0., 90., 180., 270.
BLACK, BROWN = '2a2725', '5d4933'
SKINS = ['c99a7c', 'b98768', 'd3a88b', 'a87455', 'c08f73']
D, F = D_FLOOR, W_FLOOR

# body, u, v, floor, facing, head, cloth, what it does, the rest of its walk
MORE = [
    ('talker', -32.3, -16.0, 1.27, 0, 'h_beard_m6', BLACK, 'talk', None),                # the abbot, in his study
    ('walk', -30.9, -15.9, 1.27, 180, 'h_tonsure_m2', BLACK, 'listen', None),
    ('villager', -31.4, -15.0, -2.62, 250, 'h_hat_m5', '5c4a3b', 'stand', None),           # the guard room
    ('kneeler', -23.9, -8.0, F, E, 'h_tonsure_m4', BLACK, 'pray', None),                   # the abbot's chamber
    ('bearer', -25.0, 7.0, F, S, 'h_coif_m2', BROWN, 'walk', [(-25.0, 2.5), (-24.8, -1.8)]),        # the hall
    ('pilgrim', -24.2, 13.4, F, 200, 'h_hat_m6', '6a5a44', 'stand', None),                 # the guests' chamber
    ('villager', -25.4, 24.0, F, 250, 'h_straw_m4', '55603f', 'stand', None),              # the granary
    ('reader', -18.4, 25.0, 1.38, S, 'h_hood_m4', BLACK, 'walk', [(-18.6, 12.0), (-18.4, 1.0)]),     # the gallery upstairs
    ('sweeper', 18.2, -1.3 + 6.6, D, 200, 'h_coif_m7', BROWN, 'sweep', None),             # the dormitory
    ('walk', 18.9, 16.6, D, S, 'h_hood_m8', BLACK, 'walk', [(18.9, 10.0), (18.9, 5.5)]),
    ('reader', 10.3, -8.4, D, S, 'h_hood_beard_m6', BLACK, 'read', None),                   # the library
    ('walk', 10.6, -6.9, D, 250, 'h_tonsure_m1', BLACK, 'listen', None),
    ('talker', 20.4, 9.2, -1.94, W, 'h_beard_m8', BLACK, 'talk', None),                    # the chapter house
    ('walk', 17.2, 8.2, -1.94, E, 'h_tonsure_m3', BLACK, 'listen', None),
    ('walk', 17.1, 10.0, -1.94, E, 'h_hood_beard_m3', BLACK, 'listen', None),
    ('walk', 17.0, 17.6, -1.9, 260, 'h_tonsure_m0', BLACK, 'stand', None),                 # the sacristy
    ('reader', 21.5, -8.2, -2.0, W, 'h_beard_m2', BLACK, 'read', None),                    # the monks' day room
    ('talker', 17.6, -10.6, -2.0, 60, 'h_hood_m1', BLACK, 'talk', None),
    ('walk', 18.6, -9.8, -2.0, 215, 'h_beard_m5', BLACK, 'listen', None),
]

P = sc.plan(un)
LO, SP = np.array(P['LO'], 'f8'), np.array(P['SP'], 'f8')
rows = lambda w: sc.uv(LO + w[:, :6].copy().view('<u2') / 65535 * SP)
e, n = json.load(open(f'{un}/eglise.json'))['parts'], json.load(open(f'{lit}/n.json'))
cv, cf = np.fromfile(f'{un}/church.v', 'u1').reshape(-1, 16), np.fromfile(f'{un}/church.i', '<u4').reshape(-1, 3)
cf = np.concatenate([np.delete(cf[e[k][0] // 3:sum(e[k][:2]) // 3], n['gone'].get(k, []), 0) for k in ('church', 'galleries', 'refectory', 'life', 'chaire', 'farm')])
nv, nf = np.fromfile(f'{lit}/v.bin', 'u1').reshape(-1, 16), np.fromfile(f'{lit}/i.bin', '<u4').reshape(-1, 3)
g = np.fromfile(COLOR / 'ground.bin', 'u1')[:475 * 500 * 9].reshape(475, 500, 9)
gz = g[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8
gx, gy = np.meshgrid(-49.9 + .2 * np.arange(500), -39.9 + .2 * np.arange(475))
gv = sc.uv(np.stack([gx, gy, gz], -1).reshape(-1, 3))
a = (np.arange(474)[:, None] * 500 + np.arange(499)).ravel()
gf = np.concatenate([np.stack([a, a + 1, a + 501], 1), np.stack([a, a + 501, a + 500], 1)])
cloister = shapely.box(-21.4, -3.8, 12.6, 31.2) - shapely.box(-15.5, .3, 8.4, 25.9)      # its ground of today is not drawn either
gf = gf[~shapely.contains_xy(rooms_of.FOOT | cloister, gv[:, 0], gv[:, 1])[gf].any(1)]
V, M = np.concatenate([rows(cv), rows(nv), gv]), np.concatenate([cv[:, 9], nv[:, 9], np.full(len(gv), 22)])
T = np.concatenate([cf, nf + len(cv), gf + len(cv) + len(nv)])
T = T[M[T[:, 0]] != 14]
light = np.concatenate([(cv[:, 10:].copy().view('<u2') / 65535.) ** 2 * 2, (nv[:, 10:].copy().view('<u2') / 65535.) ** 2 * 2, (g[..., 5:8].reshape(-1, 3) / 255.) ** 2 * 2])
ALB = np.full((32, 3), .3)
for m, c in {3: (.36, .17, .09), 10: (.55, .5, .42), 11: (.29, .25, .2), 12: (.40, .35, .28), 13: (.35, .16, .09), 15: (.115, .062, .032), 16: (.02,) * 3, 17: (.27, .24, .19), 18: (.6, .56, .48), 22: (.1, .17, .05), 25: (1, .5, .2)}.items():
    ALB[m] = c
N_ = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
N_ /= np.linalg.norm(N_, axis=1, keepdims=True) + 1e-12
back, albedo = light[T].mean(1), ALB[np.minimum(M[T[:, 0]], 31)]
scene = rtcs.EmbreeScene()
TriangleMesh(scene, V[T].astype('f4'))
ray = lambda o, d: scene.run(o.astype('f4'), np.broadcast_to(d, o.shape).astype('f4').copy(), query='INTERSECT', output=True)
SUN = np.array(n['sun'])
SOL, CIEL, FOND = np.array([2.9, 2.65, 2.28]), 1.55, np.array([.115, .108, .095])


def path(points):
    p = np.array(points, 'f8')
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.linspace(0, s[-1], int(s[-1] / .35))
    return np.column_stack([np.interp(q, s, p[:, k]) for k in (0, 1)])


def stand(p, z):
    r = ray(np.column_stack([p, np.full(len(p), 0) + z + .9]), [0, 0, -1])
    return z + .9 - r['tfar']


# the first ones : on the floors there are now
for rank, one in enumerate(cast):
    k = slice(one['p'][0], sum(one['p']))
    seat = .46 if one['b'].startswith('sit_') else 0
    z = stand(at[k, :2], at[k, 2] + (seat if seat else 0))
    d = z - seat - at[k, 2]
    if np.abs(d).max() > .06:
        print(rank, one['b'], one['a'], at[k][0].round(2), 'floor off by', d.min().round(2), d.max().round(2))
        ok = np.abs(d) < .45
        at[k, 2] += np.where(ok, d, 0)
samples, new = [at], []
total = len(at)
for i, (body, u, v, z, facing, head, cloth, act, to) in enumerate(MORE):
    p = path([(u, v), *to]) if to else np.array([[u, v]], 'f8')
    h = stand(p, z)
    free = min(ray(np.column_stack([p, h + up]), [np.cos(t), np.sin(t), 0])['tfar'].min() for up in (.6, 1.2) for t in np.linspace(0, 2 * np.pi, 9)[:-1])
    if np.abs(h - z).max() > .25 or free < .3:
        print('NEW', i, body, act, (u, v, z), 'floor', h.min().round(2), h.max().round(2), 'free', free.round(2))
    samples.append(np.column_stack([p, h]))
    d = sc.xy(np.array([[np.cos(np.radians(facing)), np.sin(np.radians(facing)), 0]]))[0]
    assert head in told['figures'], head
    new.append({'b': body, 'h': head, 's': round(1 + .045 * np.sin(i * 2.3), 3), 't': [cloth, SKINS[i * 3 % 5], ('3a2616', '5e4b38', '8f8a82')[i % 3], 'd8cdb4'], 'a': act, 'p': [total, len(p)],
                'd': round(float(np.arctan2(d[1], d[0])), 3), **({'speed': .5, 'waits': [7, 9]} if to else {})})
    total += len(p)
# and places of nobody, for the light on the visitor's own sleeves
H = np.load(floors)
l, j, i = np.nonzero(~np.isnan(H[:, 12::25, 12::25]))
spot = np.column_stack([-50 + (i * 25 + 12.5) * .1, -35 + (j * 25 + 12.5) * .1, H[:, 12::25, 12::25][l, j, i]])
spot = spot[shapely.contains_xy(shapely.box(-37, -22, 34, 43), spot[:, 0], spot[:, 1])]
samples = np.concatenate([*samples, spot])
if '--dry' in sys.argv:
    sys.exit()

# what comes to each from the six sides of the world's axes
i = np.arange(384) + .5
z = 1 - 2 * i / 384
t = i * 2.399963
ball = np.stack([np.sqrt(1 - z * z) * np.cos(t), np.sqrt(1 - z * z) * np.sin(t), z], 1)
side = np.stack([np.clip(sc.xy(ball)[:, k] * s, 0, 1) for k in range(3) for s in (1, -1)], 1)
low = np.array([.45 if k < len(told['cast']) and 0 else 1.05 for k in range(len(samples))])
six = np.zeros((len(samples), 6, 3))
for k in range(0, len(samples), 200):
    o = samples[k:k + 200] + [0, 0, 1.05]
    O, d = np.repeat(o, 384, 0), np.tile(ball, (len(o), 1))
    r = ray(O, d)
    f, far = r['primID'], r['tfar']
    c = np.where(d[:, 2:] > 0, [.60, .76, .84], [.075, .075, .055])
    w = np.flatnonzero(f >= 0)
    m = N_[f[w]] * -np.sign((N_[f[w]] * d[w]).sum(1))[:, None]
    sun = np.clip(m @ SUN, 0, 1)
    q = O[w] + d[w] * (far[w] - .02)[:, None] + m * .02
    sun *= ray(q, SUN)['primID'] < 0
    c[w] = albedo[f[w]] * (back[f[w]] + SOL / CIEL * sun[:, None])
    c = c.reshape(len(o), 384, 3)
    six[k:k + 200] = np.einsum('ikc,ks->isc', c, side) / side.sum(0)[None, :, None]
# as the walls are painted (see CHURCH_FRAGMENT)
B = six.mean(1) @ [.33, .45, .22]
gain = np.clip(B / .6, 5e-4, 1) ** -.35
air = np.clip((six.mean(1)[:, 1] - .10) / .24, 0, 1)
air = (air * air * (3 - 2 * air))[:, None, None]
six = six * gain[:, None, None] * CIEL * (np.array([1.07, 1., .90]) * (1 - air) + air) + FOND * air
chunks = [data[:tail], sc.xy(samples).astype('<f4').tobytes(), np.round(np.sqrt(np.clip(six, 0, 4) / 4) * 255).astype('u1').tobytes()]
open(COLOR / 'gens.bin', 'wb').write(b''.join(chunks))
json.dump({**told, 'cast': cast + new, 'places': [tail, len(samples)]}, open(COLOR / 'gens.json', 'w'), separators=(',', ':'))
print(len(cast) + len(new), 'figures', len(samples), 'places')

# How far each one who keeps still can be seen from, tenths of a metre in each of these directions (as life/walk.py).
WAYS, FAR = 24, 3.5
turn = 2 * np.pi * np.arange(WAYS) / WAYS
ways = np.stack([np.cos(turn), np.sin(turn), 0 * turn], 1)
sight = {}
for rank, one in enumerate(cast + new):
    if one['p'][1] > 1 or not one['h']:
        continue
    eyes = samples[one['p'][0]] + [0, 0, 1.15 if one['b'].startswith(('sit_', 'kneeler')) else 1.5]
    # From a little ahead, for no beam to start inside what they hold.
    reach = np.minimum(ray(eyes + .1 * ways, ways)['tfar'] + .1, FAR)
    sight[rank] = ''.join('0123456789abcdefghijklmnopqrstuvwxyz'[int(x * 10)] for x in reach)
walk = Path(floors).with_name('walk.json')
walk.write_text(json.dumps({**json.loads(walk.read_text()), 'sight': sight}))
print(len(sight), 'sights')
