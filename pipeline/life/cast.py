"""Who lives in the rebuilt abbey, where, and the light each of them stands in.

  python3 cast.py <figures> <unpacked scene> <newp> <eglise.json> <ground.bin> <out>
figures: from figures.py; newp: from walls/lightbake.py. Writes raw meshes for pack.mjs, and cast.json. Along the abbey's axes:
u to the east, v to the north, z up. Needs sc.py, as lightbake.py does. Everybody here is invented.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, 'stub')
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import open3d as o3d
from sc import merged, plan, uv, xy
from fly_drone import Model
from heads import FACES, HEADS

figures, unpacked, newp, church, ground, out = map(Path, sys.argv[1:7])
out.mkdir(exist_ok=True)
E, N, W, S = 0., 90., 180., 270.

BLACK, BROWN, GREY = '2a2725', '5d4933', '7d7463'
SKINS = ['c99a7c', 'b98768', 'd3a88b', 'a87455', 'c08f73']
HAIRS = ['3a2616', '5e4b38', '33261c', '55402a', '7d6a55']
GREYS = ['8f8a82', 'b5aea3', '6f665c']
MONKS = ['h_tonsure', 'h_beard', 'h_hood', 'h_tonsure', 'h_hood_beard']
SEAT = .46
cast, turn = [], {}


def who(body, at, facing=0., head=None, cloth=BLACK, second=None, move=None, **more):
    """One figure; at: where; move: {'to': the other points of a walk, 'round': whether it closes, 'speed', 'waits'}."""
    k = len(cast)
    kind = head or MONKS[(k * 7 + k // 5) % 5]
    beast = body in ('sheep', 'donkey', 'hen')
    second = second or ('9a8e74' if body in ('pilgrim', 'villager') else 'd8cdb4')
    # The faces of a kind, each in turn.
    if not beast:
        faces = HEADS[kind][3]
        turn[kind] = turn.get(kind, -1) + 1
        kind = f'{kind}_{faces[turn[kind] % len(faces)]}'
        old = FACES[kind.rsplit('_', 1)[1]][1] > .6
    hair = HAIRS[k * 3 % 5] if beast or not old else GREYS[k % 3]
    cast.append(dict(body=body, head=None if beast else kind, at=at, facing=facing, move=move,
                     size=round(1 + .045 * np.sin(k * 2.3), 3), tints=[cloth, SKINS[k * 3 % 5], hair, second], **more))


# ---- the church: one before the altar, the office in the stalls, prayers in the nave
who('kneeler', (24.3, 35.62), E, 'h_tonsure', act='pray')
for k in (0, 2, 3, 5, 6):
    who('reader' if k in (2, 6) else 'walk', (15.43 + .74 * k, 32.14), N, act='office')
for k in (1, 2, 4, 5):
    who('reader' if k == 4 else 'walk', (15.43 + .74 * k, 39.1), S, act='office')
who('sit_book', (17.65, 38.62), S, act='read')
who('talker', (13.68, 38.77), 14, 'h_beard', act='sing')
who('kneeler', (3.72, 33.7), E, 'h_coif', BROWN, act='pray')
who('kneeler', (6.42, 38.9), E, 'h_hood_beard', BROWN, act='pray')
who('sit_rest', (8.6, 32.4), E, 'h_beard', BROWN, act='rest')
who('woman', (10.72, 38.75), N, 'h_veil', '5a3a34', act='stand')
who('walk', (-19, 36.5), E, move={'to': [(-6, 36.45), (1.6, 36.5)], 'speed': .55, 'waits': (5, 9)}, act='walk')
who('sweeper', (-15.9, 34.0), 200, 'h_coif', BROWN, act='sweep')
who('kneeler', (17.2, 46.6), N, act='pray')
# ---- the meal, in silence, while one reads
for u0, ks in ((-18.9, (1, 2, 5)), (-11.6, (1, 2, 4, 6)), (-3.7, (0, 2, 3))):
    for k in ks:
        who('sit_eat', (u0 + .55 + .78 * k, -13.04), N, act='eat')
for u0, ks in ((-13.4, (0, 2, 3, 6, 8)), (-3.7, (1, 3))):
    for k in ks:
        who('sit_eat', (u0 + .55 + .78 * k, -5.8), S, act='eat')
who('sit_eat', (3.1, -9.45), W, 'h_beard', act='eat')
who('reader', (-14.4, -6.35), S, 'h_tonsure', act='recite')
who('bearer', (-19.2, -11.2), E, 'h_tonsure', cloth=BLACK, second='a9713c', move={'to': [(-10, -11.3), (.4, -11.2)], 'speed': .6, 'waits': (6, 10)}, act='walk')
# ---- the galleries: reading, writing, walking, resting
who('reader', (-11.8, -2.95), E, move={'to': [(-2, -2.95), (7.3, -2.95)], 'speed': .42, 'waits': (6, 4)}, act='walk')
who('walk', (10.85, 1.2), N, move={'to': [(10.85, 10), (10.8, 18.6)], 'speed': .55, 'waits': (5, 7)}, act='walk')
who('walk', (10.7, 15.5), S, move={'to': [(10.75, 8), (10.8, -.6)], 'speed': .5, 'waits': (9, 5)}, act='walk')
who('walk', (4.6, 28.35), W, move={'to': [(-5, 28.4), (-14, 28.3)], 'speed': .55, 'waits': (8, 6)}, act='walk')
who('reader', (2.1, 28.45), N, act='read')
for u in (-3.35, -9.9, -13.1):
    who('sit_write', (u, 26.12), N, act='write')
who('sit_book', (-9.4, 29.36), S, act='read')
who('sit_rest', (-5.2, 29.36), S, 'h_beard', act='rest')
who('sit_rest', (-1.7, -3.66), N, act='rest')
who('sit_book', (2.2, -3.66), N, act='read')
who('sit_book', (8.56, 6.9), E, act='read')
who('bearer', (-18.0, 1.5), N, 'h_beard', BROWN, '8a3b1c', move={'to': [(-17.9, 8), (-18.1, 13), (-18.6, 19.2)], 'speed': .62, 'waits': (6, 6)}, act='walk')
who('sit_rest', (-20.3, 8.4), E, 'h_hood_beard', BROWN, act='rest')
# ---- the garth
who('talker', (-3.6, 12.6), 200, 'h_beard', act='talk')
who('walk', (-4.35, 11.75), 35, 'h_tonsure', act='listen')
who('reader', (-5.2, 3.4), N, move={'to': [(-5.2, 11), (-5.3, 19.6), (-1.7, 19.6), (-1.6, 11), (-1.7, 3.4)], 'round': True, 'speed': .4}, act='walk')
who('bearer', (-9.7, 7.9), E, 'h_hood_beard', BROWN, '8b6a45', move={'to': [(-7.0, 7.7), (-4.4, 5.0), (-4.35, 1.8)], 'speed': .55, 'waits': (9, 7)}, act='walk')
who('sit_book', (-3.9, 21.55), S, 'h_tonsure', act='read')
who('sit_rest', (4.84, 6.4), W, 'h_beard', act='rest')
# ---- the west range
who('reader', (-27.8, 1.0), E, 'h_beard', BROWN, act='read')
who('bearer', (-24.6, 26.6), E, 'h_coif', GREY, act='stand')
who('sit_rest', (-23.95, 4.0), E, 'h_hat', '5b4a3a', act='rest')
who('woman', (-23.7, 1.25), 150, 'h_veil', '3f4f5c', act='stand')
who('pilgrim', (-28.5, 2.3), 20, 'h_hat', '6a5a44', act='stand')
who('sit_write', (-28.4, -1.95), N, 'h_tonsure', act='write')
who('villager', (-24.6, -4.15), S, 'h_coif', '6b4a33', act='stand')
who('cook', (-24.36, -11.5), E, 'h_coif', BROWN, act='stir')
who('cook', (-26.28, -9.0), E, 'h_beard', BROWN, act='stir')
# ---- outside: the gate, the fold, the poor at the hatch, the kitchen garden, the hens
who('sweeper', (-34.2, -4.9), 150, 'h_beard', BROWN, act='sweep')
who('villager', (-34.35, 3.0), 200, 'h_straw', '55603f', act='stand')
who('pilgrim', (-46, -6.0), E, 'h_hat', '7a5f42', move={'to': [(-40, -4.6), (-33.6, -3.0)], 'speed': .7, 'waits': (12, 12)}, act='walk')
who('donkey', (-36.6, -2.0), 100, cloth='7d7468', second='cfc7ba', act='graze')
who('pilgrim', (-32.6, 21.9), 80, 'h_hat', '6e5b3e', act='stand')
for u, v, a in ((-34.2, 24.2, 30), (-32.6, 25.2, 200), (-31.4, 23.9, 100), (-33.6, 26.5, 330), (-31.4, 26.4, 250), (-34.7, 25.5, 80)):
    who('sheep', (u, v), a, cloth='c9bda3', second='6b5c4a', act='graze')
who('villager', (-25.65, -15.75), N, 'h_hat', '5c4a3b', act='stand')
who('woman', (-24.75, -16.3), 110, 'h_veil', '6b3d30', act='stand')
who('digger', (28.5, 17.5), E, 'h_straw', BROWN, act='hoe')
who('digger', (32.5, 24.7), S, 'h_beard', BROWN, act='hoe')
who('digger', (35.15, 16.2), W, 'h_straw', BROWN, act='hoe')
who('villager', (-36.5, 15.6), E, 'h_hat', BROWN, act='stand')
who('bearer', (28.7, 15.6), S, 'h_straw', BROWN, '4f8a2a', move={'to': [(28.7, 13.4), (29.3, 11.6), (34.2, 11.6)], 'speed': .6, 'waits': (8, 8)}, act='walk')
who('woman', (-22.7, -19.75), S, 'h_veil', '45566b', act='stand')
who('villager', (26.4, -6.4), 330, 'h_straw', '7a5a3a', act='stand')
for i, (u, v) in enumerate(((26.5, -5.0), (27.2, -6.2), (27.7, -5.2), (28.3, -6.9), (28.9, -5.0), (26.6, -7.6), (29.1, -6.2), (27.5, -7.8))):
    who('hen', (u, v), 47 * i, cloth=('9c4a1f', 'd8cbb0', '4a2f20')[i % 3], second=('6e3115', 'b9a988', '241811')[i % 3], act='peck')
who('reader', (35.0, -9), N, 'h_tonsure', move={'to': [(34.9, -3), (35.3, 2), (35.0, 9.6)], 'speed': .45, 'waits': (8, 8)}, act='walk')

# ---- more of the faithful in the nave: last, for the others to keep the rank dialogues.json knows them by
who('villager', (-16.55, 37.7), 150, 'h_straw', '5b5236', act='stand')
who('sit_rest', (-2.24, 32.6), E, 'h_coif', '6b4a33', act='rest')
who('sit_rest', (-4.68, 38.55), E, 'h_hat', '4f5a4a', act='rest')
who('sit_book', (-1.02, 38.0), E, 'h_beard', '5a3a34', act='read')
who('sit_rest', (-7.12, 33.3), E, 'h_coif', '55603f', act='rest')
who('woman', (-14.05, 37.65), N, 'h_veil', '4a5a48', act='stand')
who('pilgrim', (-16.3, 33.1), 215, 'h_hat', '7a5f42', act='stand')
who('kneeler', (-14.6, 33.0), S, 'h_beard', '6b4a33', act='pray')

# ---- the abbey as one mesh, with the light every point of it holds
P = plan(str(unpacked))
LO, SP = np.array(P['LO'], 'f8'), np.array(P['SP'], 'f8')
SUN = uv(np.array(P['L'], 'f8'))
SUN /= np.linalg.norm(SUN)
CIEL, SOL, FOND = 1.55, np.array([2.9, 2.65, 2.28]), np.array([.115, .108, .095])
ALB = np.full((32, 3), .3)
for m, c in {3: (.36, .17, .09), 10: (.55, .5, .42), 11: (.29, .25, .2), 12: (.40, .35, .28), 13: (.35, .16, .09), 14: (.1,) * 3, 15: (.115, .062, .032), 16: (.02,) * 3, 17: (.27, .24, .19), 18: (.6, .56, .48), 22: (.1, .17, .05), 25: (1, .45, .12)}.items():
    ALB[m] = c
V, F, D, _ = merged(str(unpacked))
F = F[~Model(unpacked).gone(V[F].mean(1))]
light, albedo = [(D['b'] / 255.) ** 2 * 2], [(D['a'] / 255.) ** 2]
parts = json.loads(church.read_text())['parts']


def rows(path):
    w = np.fromfile(path, 'u1').reshape(-1, 16)
    light.append((w[:, 10:16].copy().view('<u2') / 65535.) ** 2 * 2)
    albedo.append(ALB[np.minimum(w[:, 9], 31)])
    return uv(LO + w[:, :6].copy().view('<u2') / 65535 * SP), w[:, 9]


cv, cm = rows(unpacked / 'church.v')
cf = np.fromfile(unpacked / 'church.i', '<u4').reshape(-1, 3)
cf = np.concatenate([cf[parts[n][0] // 3:(parts[n][0] + parts[n][2]) // 3] for n in ('church', 'galleries', 'refectory')])
nv, nm = rows(newp / 'v.bin')
nf = np.fromfile(newp / 'i.bin', '<u4').reshape(-1, 3)
nf = nf[nm[nf[:, 0]] != 14]
g = np.fromfile(ground, 'u1')[:475 * 500 * 9].reshape(475, 500, 9)
heights = g[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8
gx, gy = np.meshgrid(-49.9 + .2 * np.arange(500), -39.9 + .2 * np.arange(475))
step = 3
gv = uv(np.stack([gx, gy, heights], -1)[::step, ::step].reshape(-1, 3))
light.append((g[::step, ::step, 5:8].reshape(-1, 3) / 255.) ** 2 * 2)
albedo.append((g[::step, ::step, 2:5].reshape(-1, 3) / 255.) ** 2)
h, w = gx[::step, ::step].shape
a = (np.arange(h - 1)[:, None] * w + np.arange(w - 1)).ravel()
gf = np.concatenate([np.stack([a, a + 1, a + w + 1], 1), np.stack([a, a + w + 1, a + w], 1)])
n1, n2, n3 = len(V), len(V) + len(cv), len(V) + len(cv) + len(nv)
VV, FF = np.concatenate([V, cv, nv, gv]), np.concatenate([F, cf + n1, nf + n2, gf + n3])
light, albedo = np.concatenate(light), np.concatenate(albedo)
normal = np.cross(VV[FF[:, 1]] - VV[FF[:, 0]], VV[FF[:, 2]] - VV[FF[:, 0]])
normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-12
scene = o3d.t.geometry.RaycastingScene()
scene.add_triangles(VV.astype('f4'), FF.astype('u4'))
# The rebuilt floors alone: today's ground, higher in places, is not drawn above them.
ground_kind = np.concatenate([np.zeros(n1, 'u1'), cm, nm, np.zeros(len(gv), 'u1')])
flat = np.isin(ground_kind[FF[:, 0]], (13, 17)) & (np.abs(normal[:, 2]) > .9)
floors = o3d.t.geometry.RaycastingScene()
floors.add_triangles(VV.astype('f4'), FF[flat].astype('u4'))
rebuilt = o3d.t.geometry.RaycastingScene()
rebuilt.add_triangles(VV.astype('f4'), FF[(FF[:, 0] >= n1) & (FF[:, 0] < n3)].astype('u4'))
cast_rays = lambda o, d: scene.cast_rays(o3d.core.Tensor(np.concatenate([o, np.broadcast_to(d, o.shape)], -1).astype('f4')))


def floor(u, v, seat=False):
    """Under the vaults, the floor; outside, the finer of the grids of the ground."""
    x, y, _ = xy(np.array([[u, v, 0.]]))[0]
    i, j = (x + 49.9) / .2, (y + 39.9) / .2
    a, b = int(i), int(j)
    s, t = i - a, j - b
    land = float((heights[b, a] * (1 - s) + heights[b, a + 1] * s) * (1 - t) + (heights[b + 1, a] * (1 - s) + heights[b + 1, a + 1] * s) * t)
    top = .75 if v > 29.6 and u > -23 else -.75
    if top < 0:                     # a bench for who sits, else the floor
        z = top + .15 - (rebuilt if seat else floors).cast_rays(o3d.core.Tensor(np.array([[u, v, top + .15, 0, 0, -1]], 'f4')))['t_hit'].numpy()[0]
        if np.isfinite(z):
            return float(z)
    hit = [top - cast_rays(np.array([[u + p, v + q, top]]), [0, 0, -1])['t_hit'].numpy()[0] for p, q in ((0, 0), (.09, 0), (-.09, 0), (0, .09), (0, -.09))]
    hit = [z for z in hit if np.isfinite(z)]
    return float(np.median(hit)) if hit else land


i = np.arange(384) + .5
z = 1 - 2 * i / 384
t = i * 2.399963
sphere = np.stack([np.sqrt(1 - z * z) * np.cos(t), np.sqrt(1 - z * z) * np.sin(t), z], 1)


def around(u, v, z):
    """What comes from the six sides of the world's axes, at a height, as the shaders of the walls count it."""
    o = np.broadcast_to([u, v, z], sphere.shape)
    r = cast_rays(o, sphere)
    far, f = r['t_hit'].numpy(), r['primitive_ids'].numpy().astype('i8')
    seen = np.isfinite(far)
    c = np.where(sphere[:, 2:] > 0, [.60, .76, .84], [.075, .075, .055])
    k = f[seen]
    n = normal[k] * -np.sign((normal[k] * sphere[seen]).sum(1))[:, None]
    lit = np.clip(n @ SUN, 0, 1)
    p = o[seen] + sphere[seen] * (far[seen] - .02)[:, None]
    lit *= ~np.isfinite(cast_rays(p + n * .02, SUN)['t_hit'].numpy())
    c[seen] = albedo[FF[k, 0]] * (light[FF[k]].mean(1) + SOL / CIEL * lit[:, None])
    world = xy(sphere)
    six = []
    for axis in range(3):
        for s in (1, -1):
            w = np.clip(world[:, axis] * s, 0, 1)
            six.append((c * w[:, None]).sum(0) / w.sum())
    six = np.array(six)
    church_like = (v > 29.6 and u > -24) or (-15 < v < -4.2 and -21.5 < u < 4.4)
    room = -30 < u < -21.4 and -13.8 < v < 28.5
    # The same eye sees the walls and the people: under the vaults, a little of what the walls send back everywhere.
    if church_like or room:
        six = six * 1.25 + (.016 if church_like else .02) * np.array([1.05, 1., .92])
    return six * [1.09, 1.01, .89] if church_like else (six * CIEL + FOND * .12) * [1.08, 1., .88] if room else six * CIEL + FOND


def rounded(points, closed):
    """A path through the points, its corners cut round, a sample every 35 cm."""
    p = np.array(points, 'f8')
    if closed:
        p = np.vstack([p, p[:1]])
    d = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(d)])
    n = int(s[-1] / .35)
    q = np.linspace(0, s[-1], n + (not closed), endpoint=not closed)
    line = np.stack([np.interp(q, s, p[:, k]) for k in (0, 1)], 1)
    for _ in range(5):
        a, b = (np.roll(line, 1, 0), np.roll(line, -1, 0)) if closed else (np.vstack([line[:1], line[:-1]]), np.vstack([line[1:], line[-1:]]))
        m = (a + 2 * line + b) / 4
        if not closed:
            m[0], m[-1] = line[0], line[-1]
        line = m
    return line


samples, lights, told = [], [], []
for one in cast:
    path = rounded([one['at'], *one['move']['to']], one['move'].get('round', False)) if one['move'] else np.array([one['at']])
    start = len(samples)
    z = np.array([floor(*p, one['body'].startswith('sit_')) for p in path])
    if len(z) > 6:
        z = np.convolve(np.pad(z, 1, 'edge'), [.25, .5, .25], 'valid')
    if one['body'].startswith('sit_'):          # what is found under a seated figure is the seat
        z = z - SEAT
    for (u, v), h in zip(path, z):
        samples.append([*xy(np.array([[u, v, h]]))[0]])
        lights.append(around(u, v, h + (1.05 if one['body'] not in ('hen', 'sheep') else .45)))
    d = xy(np.array([[np.cos(np.radians(one['facing'])), np.sin(np.radians(one['facing'])), 0]]))[0]
    more = {} if not one['move'] else {k: one['move'][k] for k in ('speed', 'waits', 'round') if k in one['move']}
    told.append({'b': one['body'], 'h': one['head'], 's': one['size'], 't': one['tints'], 'a': one['act'], 'p': [start, len(path)], 'd': round(float(np.arctan2(d[1], d[0])), 3), **more})
    if '-v' in sys.argv:
        print(one['body'], one['act'], np.round(one['at'], 2), 'floor', z.round(2)[[0, -1]], 'light', lights[start].mean(0).round(3))

# ---- the meshes: what light their own folds keep out
for path in sorted(figures.glob('*.npz')):
    m = np.load(path)
    s = o3d.t.geometry.RaycastingScene()
    s.add_triangles(m['v'].astype('f4'), m['f'].astype('u4'))
    some = sphere[::8]

    def kept(v, n, away):
        dirs = n[:, None] * 1.02 + some[None]
        dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
        o = np.broadcast_to((v + n * away)[:, None], dirs.shape)
        far = s.cast_rays(o3d.core.Tensor(np.concatenate([o, dirs], -1).astype('f4')), 4)['t_hit'].numpy()
        return np.clip(far / .45, 0, 1).mean(1)

    # A face is finer than cloth: its own hollows count from nearer.
    near = path.stem.startswith('h_')
    data = np.column_stack([m['v'], m['n'], m['m'], m['b'], m['w'], kept(m['v'], m['n'], .004 if near else .012), m['uv']]).astype('<f4')
    data.tofile(out / f'{path.stem}.v')
    m['f'].astype('<u4').tofile(out / f'{path.stem}.i')
    if near and len(m['hf']):
        k = len(m['hv'])
        hair = np.column_stack([m['hv'], m['hn'], np.full(k, 2), np.zeros(k), m['hw'], kept(m['hv'], m['hn'], .02), m['huv']]).astype('<f4')
        hair.tofile(out / f'{path.stem}.hv')
        m['hf'].astype('<u4').tofile(out / f'{path.stem}.hi')
    (out / f'{path.stem}.json').write_text(json.dumps({'neck': m['neck'].tolist(), 'lean': float(m['lean']), 'shoulders': m['shoulders'].tolist()}))
(out / 'cast.json').write_text(json.dumps({'cast': told, 'samples': np.round(samples, 3).tolist(), 'lights': np.round(lights, 4).reshape(len(lights), -1).tolist()}))
print(len(cast), 'figures', len(samples), 'places')
