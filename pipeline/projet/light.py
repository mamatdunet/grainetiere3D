"""The light of the sky in and around the Projet 2030, and what the walls, the floors and the lamps send back of it, for every corner of
what build.py draws ; then how much of its light each place of today's abbey keeps once the new roofs are up.
Usage : python3 light.py <ground.bin> <folder of the unpacked scene> <base.npz's folder> -> new/ : v.bin, i.bin, n.json, shade.bin
Rays are cast with embreex (pip install embreex)."""
import json
import os
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'walls')]
import sc
from foot import cleared, inside
from shape import *

ground, un, folder = sys.argv[1:4]
P = sc.plan(un)
LO, SP = np.array(P['LO'], 'f8'), np.array(P['SP'], 'f8')
SUN = sc.uv(np.array([float(x) for x in os.environ['SUN'].split(',')]))   # the summer sun of main.js, along the survey's axes
SUN /= np.linalg.norm(SUN)
GLASS, LAMP = 5, 14
ALB = np.array([(0, 0, 0), (.20, .08, .05), (.35, .24, .14), (.36, .30, .22), (.21, .205, .19), (0, 0, 0), (.36, .33, .28), (.05, .05, .055), (.40, .275, .16), (.62, .59, .53),
                (.13, .045, .04), (.30, .29, .26), (.6, .57, .5), (.12, .2, .3), (0, 0, 0), (.45, .37, .25), (.4, .28, .1), (.13, .055, .035), (.55, .53, .48), (.36, .30, .22)])
CIEL, SOL = 1.55, np.array([2.9, 2.65, 2.28])
UP, DOWN = np.array([.60, .76, .84]), np.array([.075, .075, .055])

# ---- today
V, T, D, K = sc.merged(un)
raw = np.frombuffer(open(ground, 'rb').read()[:500 * 475 * 9], 'u1').reshape(475, 500, 9)
gx, gy = np.meshgrid(-49.9 + .2 * np.arange(500), -39.9 + .2 * np.arange(475))
G = sc.uv(np.stack([gx, gy, raw[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8], -1).reshape(-1, 3))
i = np.arange(500 * 475).reshape(475, 500)
GF = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
glass = np.array([k.startswith('verre') for k in K])
T = T[~glass[T[:, 0]]]
V0 = np.concatenate([V, G])
T0 = np.concatenate([T, GF + len(V)])
A0 = np.concatenate([(D['a'] / 255.) ** 2, (raw[..., 2:5].reshape(-1, 3) / 255.) ** 2]).astype('f4')
B0 = np.concatenate([(D['b'] / 255.) ** 2 * 2, (raw[..., 5:8].reshape(-1, 3) / 255.) ** 2 * 2]).astype('f4')
soil = np.concatenate([np.isin(D['m'], (5, 6)), np.ones(len(G), bool)])


def halton(n, b):
    r, f = np.zeros(n), 1.
    k = np.arange(1, n + 1)
    while k.any():
        f /= b
        r += f * (k % b)
        k //= b
    return r


class World:
    """All that stands : what one sees along a ray, and the light it sends back."""

    def __init__(s, V, F, alb, B):
        s.V, s.F, s.alb, s.B = V, F, alb, B
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        s.n = (n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)).astype('f4')
        s.scene = rtcs.EmbreeScene()
        s.mesh = TriangleMesh(s.scene, V[F].astype('f4'))

    def blocked(s, O, d, far=None):
        return s.scene.run(O.astype('f4'), np.broadcast_to(d, O.shape).astype('f4').copy(), query='OCCLUDED', **({} if far is None else {'dists': far.astype('f4')})) != -1

    def look(s, O, d):
        """The triangle each ray meets, -1 for the sky, and how much of the sun strikes there."""
        H = s.scene.run(O.astype('f4'), d.astype('f4'), query='INTERSECT', output=True)
        f, th = H['primID'].copy(), H['tfar'].copy()
        sun = np.zeros(len(f), 'f2')
        w = np.flatnonzero(f >= 0)
        n = s.n[f[w]]
        n = n * -np.sign((n * d[w]).sum(1))[:, None]
        c = n @ SUN
        g = c > 0
        w, n, c = w[g], n[g], c[g]
        q = O[w] + d[w] * (th[w] - .02)[:, None] + n * .02
        sun[w] = c * ~s.blocked(q, SUN)
        return f, sun

    def back(s, f, sun):
        tri = s.F[f]
        return s.alb[tri[..., 0]] * (s.B[tri].mean(-2) + (SOL / CIEL).astype('f4') * sun[..., None])


def sky(f, d):
    return ((f < 0) & (d[..., 2] > 0))[..., None] * UP + ((f < 0) & (d[..., 2] <= 0))[..., None] * DOWN


# ---- the new pieces, glass last in each
p, inward, nn, mm, I, parts = [], [], [], [], [], {}
nv = ni = 0
for name in ('base', 'front', 'choir'):
    z = np.load(f'{folder}/{name}.npz')
    q, n, m = z['q'], z['n'], z['m']
    o = np.argsort(m == GLASS, kind='stable')
    q, n, m = q[o], n[o], m[o]
    key = np.concatenate([np.round(q.reshape(-1, 3) * 1000), np.round(n.reshape(-1, 3) * 40), np.repeat(m, 4)[:, None]], 1).astype('i4')
    _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    a = q.reshape(-1, 3)[ix]
    c, k = np.zeros_like(a), np.zeros(len(a))
    np.add.at(c, inv, np.repeat(q.mean(1), 4, 0)), np.add.at(k, inv, 1)
    c /= k[:, None]
    nx = n.reshape(-1, 3)[ix]
    w = inv.reshape(-1, 4)
    t = np.stack([w[:, [0, 1, 2]], w[:, [0, 2, 3]]], 1).reshape(-1, 3)
    flat = (t[:, 0] == t[:, 1]) | (t[:, 1] == t[:, 2]) | (t[:, 0] == t[:, 2])
    clear = np.repeat(m == GLASS, 2)[~flat]
    t = t[~flat]
    p.append(a), inward.append(a + np.clip(c - a, -.12, .12) * .5 + nx * .03), nn.append(nx), mm.append(np.repeat(m, 4)[ix]), I.append(t + nv)
    parts[name] = [ni, t.size, int((~clear).sum()) * 3, nv, len(a)]
    nv, ni = nv + len(a), ni + t.size
p, inward, nn, mm, I = map(np.concatenate, (p, inward, nn, mm, I))
print('vertices', len(p), 'triangles', len(I), flush=True)

# ---- how much of its light each place keeps, every half metre
STEP, LOW, SIZE = .5, np.array([-26., -21., -3.5]), (112, 144, 34)
gu, gv, gz = np.meshgrid(*[LOW[k] + STEP * (np.arange(SIZE[k]) + .5) for k in range(3)], indexing='ij')
cells = np.stack([gu, gv, gz], -1).reshape(-1, 3)
R1 = 64
t = halton(R1, 2) * 2 - 1
f_ = halton(R1, 3) * 2 * np.pi
ball = np.stack([np.sqrt(1 - t * t) * np.cos(f_), np.sqrt(1 - t * t) * np.sin(f_), t], -1)


def around(world, q):
    out = np.zeros((len(q), 3), 'f4')
    for d in ball:
        D_ = np.broadcast_to(d, q.shape)
        f, sun = world.look(q, D_)
        out += sky(f, D_) + np.where((f >= 0)[:, None], world.back(f, sun), 0)
    return out / R1


old = World(V0, T0, A0, B0)
before = around(old, cells)
print('today', flush=True)
del old
R = 128
k = np.arange(R) + .5
r, a = np.sqrt(k / R), k * 2.399963
h = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], -1)
out = np.zeros((len(p), 3), 'f4')
shades = []
middle = T0.shape and V0[T0].mean(1)
for two in (False, True):
    # what of today goes
    gone = soil[T0[:, 0]] & inside(middle[:, 0], middle[:, 1], two) & (middle[:, 2] < 9) | cleared(middle)
    use = ('base', 'choir') if two else ('base', 'front')
    solid = np.concatenate([I[parts[n][0] // 3:(parts[n][0] + parts[n][2]) // 3] for n in use])
    solid = solid[mm[solid[:, 0]] != LAMP]
    F = np.concatenate([T0[~gone], solid + len(V0)])
    start = np.concatenate([B0, out]).astype('f4')
    if not two:
        start[len(V0):] = .25
    world = World(np.concatenate([V0, p]), F, np.concatenate([A0, ALB[mm]]).astype('f4'), start)
    # the light of what is drawn anew ; in the second version only the choir's is worked out, the rest keeps the first one's
    mine = np.concatenate([np.arange(parts[n][3], parts[n][3] + parts[n][4]) for n in (('choir',) if two else use)])
    q, n_ = inward[mine], nn[mine]
    N = len(mine)
    t = np.where(np.abs(n_[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    x = np.cross(t, n_)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(n_, x)
    HF, HS, base = np.full((N, R), -1, 'i4'), np.zeros((N, R), 'f2'), np.zeros((N, 3), 'f4')
    for j in range(0, N, 6000):
        k = slice(j, j + 6000)
        d = h[None, :, 0, None] * x[k, None] + h[None, :, 1, None] * y[k, None] + h[None, :, 2, None] * n_[k, None]
        O = np.broadcast_to(q[k, None], d.shape).reshape(-1, 3)
        f, sun = world.look(O, d.reshape(-1, 3))
        HF[k], HS[k] = f.reshape(d.shape[:2]), sun.reshape(d.shape[:2])
        base[k] = sky(HF[k], d).mean(1) + .003
    print('gathered', N, flush=True)
    lamps = p[mm == LAMP]
    glow = np.zeros((N, 3), 'f4')
    spots = np.unique(np.round(lamps * 2) / 2, axis=0)
    left, centres = lamps.copy(), []
    while len(left):
        near = np.linalg.norm(left - left[0], axis=1) < .5
        centres.append(left[near].mean(0) - [0, 0, .03])
        left = left[~near]
    for c in centres:
        k = np.flatnonzero((np.abs(p[mine] - c) < 6).all(1))
        d = c - q[k]
        l = np.linalg.norm(d, axis=1)
        cosine, below = (d * n_[k]).sum(1) / np.maximum(l, .05), d[:, 2] / np.maximum(l, .05)
        g = (cosine > 0) & (below > .1) & (l < 6)
        k, d, l, cosine, below = k[g], d[g], l[g], cosine[g], below[g]
        if len(k):
            glow[k] += (.42 * cosine * below * ~world.blocked(q[k], d / l[:, None], l - .1) / (l * l + .2) * (1 - l / 6) ** 2)[:, None] * np.array([1., .78, .5])
    direct = base + glow
    pn = np.hstack([p[mine], n_ * 2])
    _, Kn = cKDTree(pn).query(pn, 12, distance_upper_bound=.9, workers=-1)
    near = Kn < N
    Kn = np.where(near, Kn, 0)
    near &= np.abs(((p[mine][Kn] - p[mine][:, None]) * n_[:, None]).sum(-1)) < .08
    W = near / np.maximum(near.sum(1), 1)[:, None]
    ratio = np.ones(len(cells), 'f4')
    for it in range(4):
        B = np.zeros_like(direct)
        for j in range(0, N, 6000):
            k = slice(j, j + 6000)
            B[k] = np.where((HF[k] >= 0)[..., None], world.back(HF[k], HS[k]), 0).mean(1)
        B = direct + np.einsum('ik,ikc->ic', W, B[Kn])
        world.B[len(V0) + mine] = B
        if it in (0, 3):
            # what today's walls keep of theirs, for the light they send back and for the page
            now = around(world, cells)
            a, b = now @ [.33, .45, .22], before @ [.33, .45, .22]
            sure = np.minimum(b / .02, 1.).reshape(SIZE)
            x_ = (np.clip((a + .004) / (b + .004), 0, 1.25)).reshape(SIZE)
            blur = lambda s: (gaussian_filter(x_ * sure, s) + 1e-4) / (gaussian_filter(sure, s) + 1e-4)
            ratio = blur(.55)
            c = np.clip(((V0 - LOW) / STEP - .5), 0, np.array(SIZE) - 1.001)
            l = np.round(c).astype(int)
            world.B[:len(V0)] = B0 * ratio[l[:, 0], l[:, 1], l[:, 2]][:, None]
        print(it, np.median(B, 0).round(3), float(ratio.min()), flush=True)
    out[mine] = B
    shades.append(np.round(np.sqrt(np.clip(ratio / 1.25, 0, 1)) * 255).astype('u1').transpose(2, 1, 0))      # z, v, u : as a texture reads it

# ---- the rooms, and how bright each is
light = lambda g: float(np.quantile((out[g] * ALB[mm[g]]).mean(1), .7))
within = lambda a, b, c, d, z0, z1: (p[:, 0] > a) & (p[:, 0] < c) & (p[:, 1] > b) & (p[:, 1] < d) & (p[:, 2] > z0) & (p[:, 2] < z1) & (mm != GLASS)
rooms = {'nave': light(within(N_W + .5, 31, N_E, 40, N_FLOOR - .1, 5)), 'ground': light(within(R_IN_W, -13, R_IN_E, -4.4, R_FLOOR - .1, .5)), 'up': light(within(R_IN_W, -13, R_IN_E, -4.4, R_UP - .1, 5)),
         'gallery': light(within(8, 1, 11.4, 20, -2.1, 1.2)), 'choir': light(within(13.2, 21, 20, 49, N_FLOOR - .1, 8))}
print(rooms)
os.makedirs('new', exist_ok=True)
u16 = lambda a: np.round(a).clip(0, 65535).astype('<u2').view('u1').reshape(len(a), -1)
v = np.zeros((len(p), 16), 'u1')
v[:, :6] = u16((sc.xy(p) - LO) / SP * 65535)
wn = sc.xy(nn)
v[:, 6:9] = np.round(wn / np.maximum(np.linalg.norm(wn, axis=1, keepdims=True), 1e-9) * 127).astype('i1').view('u1').reshape(-1, 3)
v[:, 9] = mm
v[:, 10:16] = u16(np.sqrt(np.clip(out / 2, 0, 1)) * 65535)
v.tofile('new/v.bin')
I.astype('<u4').tofile('new/i.bin')
np.stack(shades).tofile('new/shade.bin')
json.dump({'parts': {n: x[:3] for n, x in parts.items()}, 'light': rooms, 'shade': {'low': LOW.tolist(), 'step': STEP, 'size': SIZE}}, open('new/n.json', 'w'))
