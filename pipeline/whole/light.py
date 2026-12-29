"""The light of the sky in and around the whole abbey, and what the walls, floors and flames send back of it, for every corner of what this folder draws.
Usage : python3 light.py <ground.bin> <folder of the unpacked church> <pieces, comma separated> -> new/ : v.bin, i.bin, n.json, tiles.bin, gone.json
Rays are cast with embreex (pip install embreex)."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import shapely
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from shapely.geometry import Polygon

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'walls')]
import sc
from plan import *

ground, un, names = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
P = sc.plan(un)
LO, SP = np.array(P['LO'], 'f8'), np.array(P['SP'], 'f8')
SUN = sc.uv(np.array([-.34848, -.69506, .62885], 'f8'))                # AUTUMN_LIGHT in main.js, along the survey's axes
SUN /= np.linalg.norm(SUN)
ALB = np.zeros((32, 3))
for i, c in {3: (.36, .17, .09), 10: (.55, .5, .42), 11: (.29, .25, .2), 12: (.40, .35, .28), 13: (.35, .16, .09), 14: (.1, .1, .1), 15: (.115, .062, .032), 16: (.02, .02, .02), 17: (.27, .24, .19),
             18: (.6, .56, .48), 19: (.32, .05, .04), 20: (.42, .3, .13), 21: (.42, .24, .1), 22: (.1, .17, .045), 23: (.11, .07, .045), 24: (.62, .54, .38), 25: (0, 0, 0), 26: (.4, .28, .1), 27: (.08, .13, .24),
             28: (.36, .29, .2), 29: (.4, .14, .05), 30: (.15, .07, .035)}.items():
    ALB[i] = c
CIEL, SOL = 1.55, np.array([2.9, 2.65, 2.28])

# ---- what stays of the church, the galleries, the refectory and the rest, and what goes : see eglise.json
e = json.load(open(f'{un}/eglise.json'))['parts']
w = np.fromfile(f'{un}/church.v', 'u1').reshape(-1, 16)
CV = sc.uv(LO + w[:, :6].copy().view('<u2') / 65535 * SP)
CF = np.fromfile(f'{un}/church.i', '<u4').reshape(-1, 3)
CM = w[:, 9] & 127
CB = (w[:, 10:16].copy().view('<u2') / 65535.) ** 2 * 2
KEPT = ('church', 'galleries', 'refectory', 'belfry', 'life', 'chaire', 'farm')
gone, extra = {}, []
NIGHT, NZ = 13.75, D_FLOOR                      # the door of the night stair, cut through the wall of the church
half = .52
arc = [(NIGHT + half * np.cos(a), NZ + 1.7 + .45 * np.sin(a)) for a in np.linspace(0, np.pi, 13)]
DOOR = Polygon([(NIGHT - half, NZ), (NIGHT + half, NZ), *arc])
for name in KEPT:
    a, c, o = e[name]
    f = CF[a // 3:(a + c) // 3]
    T = CV[f]
    m, g = CM[f[:, 0]], T.mean(1)
    out = np.zeros(len(f), bool)
    if name == 'church':
        out |= (m == 15) & (g[:, 0] > 18.9) & (g[:, 0] < 20.3) & (g[:, 1] > 20.1) & (g[:, 1] < 21.1) & (g[:, 2] > -.4) & (g[:, 2] < 2.1)      # the leaf of the sacristy's door
        for v in (20.2, 20.96):
            near = (np.abs(T[..., 1] - v) < .06).all(1) & (T[..., 0].max(1) > NIGHT - 1) & (T[..., 0].min(1) < NIGHT + 1) & (T[..., 2].max(1) > NZ - .1) & (T[..., 2].min(1) < NZ + 2.3)
            for i in np.flatnonzero(near):
                t = Polygon(T[i][:, [0, 2]])
                if not t.is_valid or t.area < 1e-6 or t.intersection(DOOR).area < 1e-5:
                    continue
                out[i] = True
                A = np.column_stack([T[i][:, 0], T[i][:, 2], np.ones(3)])
                side = np.sign(shapely.signed_area(shapely.linearrings(T[i][:, [0, 2]]))) if hasattr(shapely, 'signed_area') else 0
                rest = t.difference(DOOR)
                for piece in getattr(rest, 'geoms', [rest]):
                    if piece.geom_type != 'Polygon' or piece.area < 1e-5:
                        continue
                    for q in shapely.constrained_delaunay_triangles(piece).geoms:
                        k = np.array(q.exterior.coords)[:3]
                        b = np.linalg.solve(A.T, np.column_stack([k, np.ones(3)]).T).T
                        extra.append((b @ T[i], np.repeat(w[f[i][0], 6:9].copy().view('i1')[None] / 127., 3, 0), m[i], b @ CB[f[i]]))
    elif name == 'galleries':                   # their paving went on under the walls of the east range
        out |= (g[:, 0] > 12.45) & (g[:, 1] < 19.9) & (g[:, 2] < .5)
        out |= (g[:, 0] > 11.45) & (g[:, 1] > 15.) & (g[:, 1] < 19.9) & (m == 17)
        out |= (g[:, 0] < -14.95) & (g[:, 1] > 25.65) & (g[:, 1] < 29.6) & (g[:, 2] < -.9) & (m != 17) & (T[..., 0].min(1) > -15.3)
    elif name == 'refectory':
        out |= m == 3
    gone[name] = np.flatnonzero(out).tolist()
    print(name, 'gone', out.sum(), 'of', len(out))

# ---- the pieces
p, inward, nn, mm, T, parts = [], [], [], [], [], {}
nv = ni = 0
for name in names:
    z = np.load(name + '.npz')
    q, n, m = z['q'], z['n'], z['m']
    if n.ndim == 2:
        n = np.repeat(n[:, None], 4, 1)
    o_ = np.argsort(m == 14, kind='stable')
    q, n, m = q[o_], n[o_], m[o_]
    key = np.concatenate([np.round(q.reshape(-1, 3) * 1000), np.round(n.reshape(-1, 3) * 40), np.repeat(m, 4)[:, None]], 1).astype('i4')
    _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    a = q.reshape(-1, 3)[ix]
    c, k = np.zeros_like(a), np.zeros(len(a))
    np.add.at(c, inv, np.repeat(q.mean(1), 4, 0))
    np.add.at(k, inv, 1)
    c /= k[:, None]
    nx = n.reshape(-1, 3)[ix]
    I = inv.reshape(-1, 4)
    t = np.stack([I[:, [0, 1, 2]], I[:, [0, 2, 3]]], 1).reshape(-1, 3)
    flat = (t[:, 0] == t[:, 1]) | (t[:, 1] == t[:, 2]) | (t[:, 0] == t[:, 2])
    glass = np.repeat(m == 14, 2)[~flat]
    t = t[~flat]
    p.append(a), inward.append(a + np.clip(c - a, -.12, .12) * .5 + nx * .03), nn.append(nx), mm.append(np.repeat(m, 4)[ix]), T.append(t + nv)
    parts[name] = [ni, t.size, int((~glass).sum()) * 3]
    nv += len(a)
    ni += t.size
p, inward, nn, mm, T = map(np.concatenate, (p, inward, nn, mm, T))
print('vertices', len(p), 'triangles', len(T))

# ---- all that stands around them
kf = np.concatenate([np.delete(CF[e[n][0] // 3:(e[n][0] + e[n][2]) // 3], [i for i in gone[n] if i < e[n][2] // 3], 0) for n in KEPT])
kf = kf[CM[kf[:, 0]] != 14]
raw = np.frombuffer(open(ground, 'rb').read()[:500 * 475 * 9], 'u1').reshape(475, 500, 9)[::2, ::2]
gz = raw[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8
gx, gy = np.meshgrid(-49.9 + .4 * np.arange(250), -39.9 + .4 * np.arange(238))
GV = sc.uv(np.stack([gx, gy, gz], -1).reshape(-1, 3))
import rooms_of
under = shapely.contains_xy(rooms_of.FOOT, GV[:, 0], GV[:, 1]) | (GV[:, 1] > 29.6) & (GV[:, 1] < 42.) & (GV[:, 0] > -25) & (GV[:, 0] < 34)
i = np.arange(238 * 250).reshape(238, 250)
GF = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
GF = GF[~under[GF].any(1)]
ex = np.array([x[0] for x in extra]).reshape(-1, 3)
opaque = ~np.isin(mm[T[:, 0]], (14, 25))
V = np.concatenate([CV, GV, ex, p])
o1, o2, off = len(CV), len(CV) + len(GV), len(CV) + len(GV) + len(ex)
F = np.concatenate([kf, GF + o1, np.arange(len(ex)).reshape(-1, 3) + o2, T[opaque] + off])
alb = np.concatenate([ALB[np.minimum(CM, 31)], np.tile([.13, .16, .06], (len(GV), 1)), np.tile(ALB[11], (len(ex), 1)), ALB[mm]]).astype('f4')
B0 = np.concatenate([CB, np.full((len(GV), 3), .7), np.array([x[3] for x in extra]).reshape(-1, 3), np.zeros((len(p), 3))]).astype('f4')
fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
fn = (fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12)).astype('f4')
scene = rtcs.EmbreeScene()
mesh = TriangleMesh(scene, V[F].astype('f4'))


def hit(O, d):
    return scene.run(O.reshape(-1, 3).astype('f4'), d.reshape(-1, 3).astype('f4'), query='INTERSECT', output=True)


def blocked(O, d, far=None):
    kw = {} if far is None else {'dists': far.astype('f4')}
    return scene.run(O.astype('f4'), np.broadcast_to(d, O.shape).astype('f4').copy(), query='OCCLUDED', **kw) != -1


R = 112
i = np.arange(R) + .5
r, a = np.sqrt(i / R), i * 2.399963
h = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], -1)
t = np.where(np.abs(nn[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
x = np.cross(t, nn)
x /= np.linalg.norm(x, axis=1, keepdims=True)
y = np.cross(nn, x)
N = len(p)
base = np.zeros((N, 3), 'f4')
HF = np.full((N, R), -1, 'i4')
HS = np.zeros((N, R), 'f2')
STEP = 6000
for j in range(0, N, STEP):
    k = slice(j, j + STEP)
    d = h[None, :, 0, None] * x[k, None] + h[None, :, 1, None] * y[k, None] + h[None, :, 2, None] * nn[k, None]
    O = np.broadcast_to(inward[k, None], d.shape)
    H = hit(O, d)
    ids = H['primID'].reshape(d.shape[:2])
    th = H['tfar'].reshape(d.shape[:2])
    f, up = ids < 0, d[..., 2] > 0
    base[k] = (f & up).mean(1)[:, None] * np.array([.60, .76, .84]) + (f & ~up).mean(1)[:, None] * np.array([.075, .075, .055]) + .003
    HF[k] = ids
    w_ = np.where(~f)
    q = O[w_] + d[w_] * (th[w_] - .02)[:, None]
    m_ = fn[ids[w_]]
    m_ = m_ * -np.sign((m_ * d[w_]).sum(1))[:, None]
    c_ = m_ @ SUN
    g = c_ > 0
    v = np.zeros(len(q))
    v[g] = c_[g] * ~blocked(q[g] + m_[g] * .02, SUN)
    HS[k][w_] = v
print('gathered')
# ---- the flames : each lights what it sees, a hearth more than a candle
fl = np.flatnonzero(np.concatenate([np.load(n + '.npz')['m'] for n in names]) == 25)
Q = np.concatenate([np.load(n + '.npz')['q'] for n in names])[fl].mean(1)
life = CF[e['life'][0] // 3:(e['life'][0] + e['life'][2]) // 3]
Q = np.concatenate([Q, CV[life[CM[life[:, 0]] == 25]].mean(1)])
lamps = []
left = np.ones(len(Q), bool)
while left.any():
    c = Q[np.flatnonzero(left)[0]]
    near = left & (np.linalg.norm(Q - c, axis=1) < .75)
    pts = Q[near]
    left &= ~near
    size = np.linalg.norm(np.ptp(pts, 0))
    lamps.append((*pts.mean(0) * [1, 1, 0] + [0, 0, pts[:, 2].max() + .05], .035 if size < .25 else .8 if len(pts) > 100 else .1))
    if size >= .25:
        print('fire', pts.mean(0).round(1), size.round(2), len(pts))
print('flames', len(lamps))
glow = np.zeros((N, 3), 'f4')
for u, v, z_, power in lamps:
    c = np.array([u, v, z_])
    reach = 9 if power > .5 else 4.5
    k = np.flatnonzero((np.abs(p - c) < reach).all(1))
    d = c - inward[k]
    l = np.linalg.norm(d, axis=1)
    cosine = (d * nn[k]).sum(1) / np.maximum(l, .05)
    k_ = (cosine > 0) & (l < reach)
    k, d, l, cosine = k[k_], d[k_], l[k_], cosine[k_]
    if not len(k):
        continue
    free = ~blocked(inward[k], d / l[:, None], l - .12)
    glow[k] += (power * cosine * free / (l * l + .06) * (1 - l / reach) ** 2)[:, None] * np.array([1., .52, .2])
B = base + glow
direct = B.copy()
# What the sun throws back falls on few of the rays : each point takes it from its neighbours of the same face.
_, K = cKDTree(np.hstack([p, nn * 2])).query(np.hstack([p, nn * 2]), 14, distance_upper_bound=1.1, workers=-1)
near = (K < N) & (K >= 0)
K = np.where(near, K, 0)
near &= (np.abs(((p[K] - p[:, None]) * nn[:, None]).sum(-1)) < .12)
W = near / np.maximum(near.sum(1), 1)[:, None]
for it in range(4):
    B0[off:] = B
    tB, tA = B0[F].mean(1), alb[F[:, 0]]
    N2 = np.zeros_like(B)
    for j in range(0, N, STEP):
        k = slice(j, j + STEP)
        f = HF[k]
        N2[k] = np.where((f >= 0)[..., None], tA[f] * (tB[f] + (SOL / CIEL).astype('f4') * HS[k][..., None]), 0).mean(1)
    N2 = np.einsum('ik,ikc->ic', W, N2[K])
    B = direct + N2
    print(it, np.median(B, 0).round(3))

# ---- the light of each tile
tiles = np.load('tiles.npz')['t']
up = np.column_stack([np.cos(tiles[:, 3]) * np.sin(tiles[:, 4]), np.sin(tiles[:, 3]) * np.sin(tiles[:, 4]), np.cos(tiles[:, 4])])
q, S = tiles[:, :3] + up * .16, np.zeros((len(tiles), 3), 'f4')
for s in h[::4]:
    t = np.array([[1., 0, 0]])
    x = np.cross(up, [0, 0, 1.]) + 1e-6
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    d = s[0] * x + s[1] * np.cross(up, x) + s[2] * up
    free = ~blocked(q, d)
    S += np.where((d[:, 2] > 0)[:, None], np.array([.60, .76, .84]), np.array([.075, .075, .055])) * free[:, None] + (~free)[:, None] * np.array([.12, .09, .06])
S /= len(h[::4])

# ---- the rooms, how bright each is, and how wide the eye opens there
def eye(B):
    """What the eye keeps of it, used to the dark : the same as oeil() in color-shaders.js."""
    return B * np.clip(B @ [.33, .45, .22] / .6, 5e-4, 1)[:, None] ** -.35


old = np.unique(kf)
where, much = np.concatenate([p, CV[old]]), (eye(np.concatenate([B, CB[old]])) * np.concatenate([ALB[mm], ALB[CM[old]]])).mean(1)
for room in rooms_of.ROOMS:
    g = shapely.contains_xy(room['shape'], where[:, 0], where[:, 1]) & (where[:, 2] > room['low'] - .1) & (where[:, 2] < room['high'])
    if g.sum() > 50:
        room['light'] = float(np.quantile(much[g], .85 if room['name'] == 'galleries' else .7))
    print(f"{room['name']:14s} {g.sum():6d} light {room['light'] or 0:.4f}")

os.makedirs('new', exist_ok=True)
if extra:                                       # what is left of the church around the new door, lit as it was
    k = len(p)
    p, nn = np.concatenate([p, ex]), np.concatenate([nn, np.array([x[1] for x in extra]).reshape(-1, 3)])
    mm = np.concatenate([mm, np.repeat([x[2] for x in extra], 3)])
    B = np.concatenate([B, np.array([x[3] for x in extra]).reshape(-1, 3)])
    parts['wall'] = [T.size, len(ex), len(ex)]
    T = np.concatenate([T, np.arange(len(ex)).reshape(-1, 3) + k])
u16 = lambda a: np.round(a).clip(0, 65535).astype('<u2').view('u1').reshape(len(a), -1)
v = np.zeros((len(p), 16), 'u1')
v[:, :6] = u16((sc.xy(p) - LO) / SP * 65535)
wn = sc.xy(nn)
v[:, 6:9] = np.round(wn / np.maximum(np.linalg.norm(wn, axis=1, keepdims=True), 1e-9) * 127).astype('i1').view('u1').reshape(-1, 3)
v[:, 9] = mm
v[:, 10:16] = u16(np.sqrt(np.clip(B / 2, 0, 1)) * 65535)
v.tofile('new/v.bin')
T.astype('<u4').tofile('new/i.bin')
# a tile : its place, the way it runs down and its slope, its kind, its light
turn = np.arctan2(*sc.xy(np.array([1., 0, 0]))[1::-1])
yaw = (tiles[:, 3] + turn) % (2 * np.pi)
b = np.zeros((len(tiles), 12), 'u1')
b[:, :6] = u16((sc.xy(tiles[:, :3]) - LO) / SP * 65535)
b[:, 6] = np.round(yaw / (2 * np.pi) * 256).astype(int) % 256
b[:, 7] = np.round(tiles[:, 4] / (np.pi / 2) * 255).clip(0, 255)
b[:, 8:11] = np.round(np.sqrt(np.clip(S / 2, 0, 1)) * 255)
b[:, 11] = tiles[:, 5]
# near one another in the file as on the roofs : they are drawn by blocks
kind, cell = tiles[:, 5].astype(int), np.floor((tiles[:, :2] + 100) / 9).astype(int)
order = np.lexsort((cell[:, 1], cell[:, 0], kind))
b, kind, cell, z_ = b[order], kind[order], cell[order], tiles[order, :3]
cut = np.flatnonzero(np.r_[True, (np.diff(kind) != 0) | (np.diff(cell, axis=0) != 0).any(1)])
blocks = []
for s, t in zip(cut, np.r_[cut[1:], len(b)]):
    q = sc.xy(z_[s:t])
    c = (q.min(0) + q.max(0)) / 2
    blocks.append([int(s), int(t - s), int(kind[s]), *c.round(2).tolist(), round(float(np.linalg.norm(q - c, axis=1).max()) + .4, 2)])
b.tofile('new/tiles.bin')
json.dump({'sun': SUN.tolist(), 'parts': parts, 'gone': gone, 'blocks': blocks, 'rooms': rooms_of.table(), 'foot': rooms_of.outlines()}, open('new/n.json', 'w'))
print('blocks of tiles', len(blocks))
