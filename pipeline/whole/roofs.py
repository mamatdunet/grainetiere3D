"""The roofs. First the slopes of the ranges drawn here, each cut where another rises above it, so that they meet in ridges and valleys without a gap.
Then the tiles, laid one by one on every slope of the abbey, those of the church and of the farm included : hollow tiles, covers on the joints
between the channels, ridge tiles, and flat tiles on the pointed roofs.
Usage : python3 roofs.py <folder of the unpacked church> -> roofs.npz (slopes, boards), tiles.npz (place, direction, slope, kind of each tile)"""
import sys

import shapely
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from plan import *
from tools import *

HOLLOW, FLAT, RIDGE = 0, 1, 2
WIDE, LONG = .215, .36                          # a cover and its channel ; what is seen of each
FW, FL = .19, .13                               # the flat ones


class Slope:
    def __init__(s, points, foot, over=()):
        """points : three or more places on it ; foot : what it covers, seen from above ; over : names of slopes that do not cut it."""
        p = np.array(points, 'f8')
        s.k = np.linalg.lstsq(np.column_stack([p[:, :2], np.ones(len(p))]), p[:, 2], rcond=None)[0]
        s.foot, s.over = Polygon(foot) if not hasattr(foot, 'area') else foot, over

    def z(s, u, v):
        return s.k[0] * u + s.k[1] * v + s.k[2]


OV = .42
G0, G1 = -14.97, 29.34
R = {}
half = lambda v: (ug(v) - uw(v)) / 2
drop = lambda v: SLOPE_W(v) * OV
SLOPE_W = lambda v: (W_RIDGE - EAVE) / half(v)
tower = Point(*TOWER).buffer(T_OUT + .1, 64)
vv = np.linspace(-14.9, 29.2, 5)
R['west, front'] = Slope([(uw(v), v, EAVE) for v in vv] + [(W_MID(v), v, W_RIDGE) for v in vv], Polygon([(uw(G0) - OV, G0), (W_MID(G0), G0), (W_MID(G1), G1), (uw(G1) - OV, G1)]).difference(tower))
R['west, back'] = Slope([(ug(v), v, EAVE) for v in vv] + [(W_MID(v), v, W_RIDGE) for v in vv], [(W_MID(G0), G0), (ug(G0) + OV, G0), (ug(G1) + OV, G1), (W_MID(G1), G1)])
rv = (S_NORTH[1] - S_SOUTH[1]) / (S_SOUTH[0] - S_NORTH[0])
sv, nv = -14.42, -2.86
for name, k, a, b in (('south', S_SOUTH, sv, rv), ('north', S_NORTH, rv, nv)):
    R['south range, ' + name] = Slope([(u, v, k[0] * v + k[1]) for u in (-20, 10) for v in (a, b)], [(-25.6, a), (16.8, a), (16.8, b), (-25.6, b)])
W_ = lambda v: wl(v) - OV
VN, VE, VG, VH = 20.16, -8.62, -14.35, -13.75
west = Polygon([(W_(-3.25), -3.25), (11.95, -3.25), (11.78, VG), (15.27, VG), (15.27, VH), (E_RIDGE, VH), (E_RIDGE, VN), (W_(VN), VN)])
east = Polygon([(E_RIDGE, VH), (22.25, VH), (el(-13.7) + OV, VH), (el(VN) + OV, VN), (E_RIDGE, VN)])
se = Point(*SE_TOWER).buffer(SE_OUT + .3, 64)
R['east range, west'] = Slope([(E_RIDGE, 0, E_TOP), (E_RIDGE, 9, E_TOP), (12, 0, e_roof(12, 0))], west)
R['east range, east'] = Slope([(E_RIDGE, 0, E_TOP), (E_RIDGE, 9, E_TOP), (24, 0, e_roof(24, 0))], east)
g = [(ug(v) - .01, v) for v in (-3.95, 29.45)]
edge = [(ua(29.45) + .5, 29.45), (ua(25.) + .5, 25.05), (ua(25.) + .62, 25.05), (ua(.1) + .62, .1), (ua(.1) + .5, .1), (ua(-3.95) + .5, -3.95)]
R['west gallery'] = Slope([(ug(v) + d, v, g_roof(ug(v) + d, v)) for v in (-3, 10, 29) for d in (0, 5)], [g[0], *edge[::-1], g[1]], over='all')
n0 = lambda v: .58744 * v - 13.0469 + .05
R['north gallery'] = Slope([(u, v, n0(v)) for u in (-17, -15) for v in (25, 29)], [(-16.75, 24.65), (-15.1, 24.65), (-15.1, 29.45), (-16.75, 29.45)], over='all')

planes = []                                     # (k, polygon) of every slope, for the tiles
OLD_BOARDS = Polygon([(-21.3, sv), (4.45, sv), (4.45, nv), (-21.3, nv)])
for name, s in R.items():
    p = s.foot
    for other, t in R.items():
        if other == name or s.over == 'all' or t.over == 'all':
            continue
        d = t.k - s.k                           # where the other one is higher
        a, b, c, e = -60, -60, 60, 60
        L = np.hypot(d[0], d[1])
        n = d[:2] / L
        o = -d[2] / L * n
        f = np.array([-n[1], n[0]])
        higher = Polygon([o + f * 200, o - f * 200, o - f * 200 + n * 300, o + f * 200 + n * 300])
        p = p.difference(t.foot.intersection(higher).buffer(1e-4))
    p = p.buffer(-.001).buffer(.001)
    for piece in getattr(p, 'geoms', [p]):
        if piece.area < .3:
            continue
        piece = piece.simplify(.003)
        z = lambda x, y, s=s: s.z(x, y)
        poly(piece, z, TILES, .9)
        boards = piece.difference(OLD_BOARDS) if name.startswith('south range') else piece
        if boards.area > .2:
            poly(boards, lambda x, y: z(x, y) - .1, WOOD, .7, down=True)
        for ring_ in [piece.exterior]:
            c = np.array(ring_.coords)
            if not shapely.is_ccw(ring_):
                c = c[::-1]
            for a, b in zip(c[:-1], c[1:]):
                if np.linalg.norm(b - a) > .05:
                    quad([[*a, z(*a) - .1], [*b, z(*b) - .1], [*b, z(*b)], [*a, z(*a)]], WOOD, .9)
        planes.append((s.k, piece))
        print(name, round(piece.area, 1))
cones = []                                      # (middle, radius and height of the eaves, height of the apex, kink)


def cone(c, q, z, apex, k):
    """A pointed roof that kicks out a little at the eaves."""
    c = np.array(c)
    with smooth(25):
        prof = [(q, z), (q - .62, z + .62)] + [((q - .62) * (1 - t) + .05 * t, z + .62 + (apex - z - .62) * t) for t in np.linspace(0, 1, 12)[1:]]
        turn([*c, 0], prof, TILES, k=k, div=.8)
        turn([*c, 0], [(q - .4, z - .04), (q, z - .08), (q, z)], WOOD, k=k)
    turn([*c, apex - .1], [(.16, 0), (.2, .15), (.08, .35), (.05, .5), (.12, .62), (.12, .72), (.02, .85), (.015, 1.7), (0, 1.7)], IRON, k=12)
    cones.append((c, q, z, apex))


cone(TOWER, T_OUT + .42 + .38, 7.2 + 1.55, 19.2, 64)
cone(SE_TOWER, SE_OUT + .4 + .38, 4.75 + 1.45, 14.8, 56)
box([18.9, -13.45, 9.2], [1.35, 0, 0], [0, .95, 0], 2.9, RUBBLE), box([18.82, -13.53, 12.1], [1.51, 0, 0], [0, 1.11, 0], .16, STONE), box([19.05, -13.28, 12.26], [1.05, 0, 0], [0, .6, 0], .28, STONE)


def under(q, c):                                # the tower's roof stops where it would come out inside the dormitory
    inside = shapely.contains_xy(Polygon([(12, -13.2), (ie_(-13), -13.2), (ie_(-8), -8), (12, -8)]), q[..., 0], q[..., 1]).any(1)
    return ~((np.hypot(c[:, 0] - SE_TOWER[0], c[:, 1] - SE_TOWER[1]) < 5) & inside & (q[..., 2].max(1) < e_roof(c[:, 0], 0) - .1) & (np.abs(c[:, 2] - e_roof(c[:, 0], 0)) > .16))


ie_ = lambda v: el(v) - 1.1
save('roofs.npz', under)

# ---- the tiles of the other buildings : their slopes, found again from the triangles
import json
sys.path.insert(0, str(HERE.parent / 'walls'))
import sc

un = sys.argv[1]
Pj = sc.plan(un)
LO, SP = np.array(Pj['LO'], 'f8'), np.array(Pj['SP'], 'f8')
w = np.fromfile(f'{un}/church.v', 'u1').reshape(-1, 16)
V = sc.uv(LO + w[:, :6].copy().view('<u2') / 65535 * SP)
F = np.fromfile(f'{un}/church.i', '<u4').reshape(-1, 3)
parts = json.load(open(HERE.parent.parent / 'app/src/color/eglise.json'))['parts']
round_ = []
for name in ('church', 'galleries', 'farm'):
    a, c, _ = parts[name]
    f = F[a // 3:(a + c) // 3]
    f = f[w[f[:, 0], 9] == TILES]
    T = V[f]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = np.linalg.norm(n, axis=1) / 2
    ok = area > 1e-5
    T, n, area = T[ok], n[ok] / (2 * area[ok, None]), area[ok]
    up = n[:, 2] > .3
    T, n, area = T[up], n[up], area[up]
    left = np.ones(len(T), bool)
    order = np.argsort(-area)
    small = []
    while left.any():                           # one plane after the other, from the largest triangle left
        i = order[left[order]][0]
        d = np.abs((T - T[i, 0]) @ n[i]).max(1)
        same = left & (n @ n[i] > .9995) & (d < .035)
        left[same] = False
        p = unary_union([Polygon(t[:, :2]).buffer(.004, join_style=2) for t in T[same]]).buffer(-.004, join_style=2)
        k = np.array([-n[i, 0] / n[i, 2], -n[i, 1] / n[i, 2], n[i] @ T[i, 0] / n[i, 2]])
        m = np.linalg.lstsq(np.column_stack([T[same][..., :2].reshape(-1, 2), np.ones(3 * same.sum())]), T[same][..., 2].ravel(), rcond=None)[0] if area[same].sum() > 3 else k
        for q in getattr(p, 'geoms', [p]):
            (planes if q.area > 1.6 else small).append((m, q))
    print(name, 'slopes', len(planes), 'small pieces', len(small), round(sum(q.area for _, q in small), 1), 'm2')
    round_ += small

# ---- laying them
tiles = []                                      # u, v, z, direction it runs down to, slope, kind


def lay(k, p, wide, long_, kind, first=None, up=.0):
    g = k[:2]
    L = np.hypot(*g)
    if L < .03:
        return
    d = -g / L                                  # down the slope, on plan
    s = np.array([-d[1], d[0]])
    c = np.array(shapely.get_coordinates(p))
    cos = 1 / np.sqrt(1 + L * L)
    y, x = c @ d, c @ s
    step = long_ * cos
    ys = np.arange(y.max() - step * .5 + .05, y.min() - step, -step)
    xs = np.arange(x.min() - wide, x.max() + wide, wide) + wide / 2
    X, Y = np.meshgrid(xs, ys)
    q = X[..., None] * s + Y[..., None] * d
    ok = shapely.contains_xy(p.buffer(.035), q[..., 0], q[..., 1])
    q = q[ok]
    z = q @ g + k[2] + up
    tiles.append(np.column_stack([q, z, np.full(len(q), np.arctan2(d[1], d[0])), np.full(len(q), np.arctan(L)), np.full(len(q), kind)]))


for k, p in planes:
    lay(k, p, WIDE, LONG, HOLLOW)
for k, p in round_:                             # the facets of round roofs : flat tiles follow them better
    if p.area > .02:
        lay(k, p, FW, FL * 1.6, FLAT)
for c, q, z, apex in cones:
    segs = [((q, z), (q - .62, z + .62)), ((q - .62, z + .62), (.05, apex))]
    for (r0, z0), (r1, z1) in segs:
        l = np.hypot(r1 - r0, z1 - z0)
        slope = np.arctan2(z1 - z0, r0 - r1)
        n = int(l / FL)
        for i in range(n):
            t = (i + .5) / n
            r, h = r0 + (r1 - r0) * t, z0 + (z1 - z0) * t
            m = max(6, int(2 * np.pi * r / FW))
            a = (np.arange(m) + .5 * (i % 2)) * 2 * np.pi / m
            tiles.append(np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(m, h), np.arctan2(np.sin(a), np.cos(a)), np.full(m, slope), np.full(m, FLAT)]))
# ridges and hips : where two slopes meet and both go down
n = 0
tree = shapely.STRtree([p for _, p in planes])
for i, (k, p) in enumerate(planes):
    for j in tree.query(p.buffer(.05)):
        if j <= i:
            continue
        kj, pj = planes[j]
        d = k - kj
        L = np.hypot(*d[:2])
        if L < .08:
            continue
        e = d[:2] / L
        o = -d[2] / L * e
        f = np.array([-e[1], e[0]])
        line = LineString([o - f * 150, o + f * 150])
        both = line.intersection(p.buffer(.06)).intersection(pj.buffer(.06))
        for s in getattr(both, 'geoms', [both]):
            if s.geom_type != 'LineString' or s.length < .6:
                continue
            a, b = np.array(s.coords[0]), np.array(s.coords[-1])
            m = (a + b) / 2
            side = 1 if p.distance(Point(m + e * .15)) < pj.distance(Point(m + e * .15)) else -1
            zm = m @ k[:2] + k[2]
            if (m + e * side * .2) @ k[:2] + k[2] > zm - .015 or (m - e * side * .2) @ kj[:2] + kj[2] > zm - .015:
                continue                        # a valley
            za, zb = a @ k[:2] + k[2], b @ k[:2] + k[2]
            if za < zb:
                a, b, za, zb = b, a, zb, za
            l = np.hypot(np.hypot(*(b - a)), zb - za)
            cnt = max(1, int(round(l / .38)))
            t = (np.arange(cnt) + .5) / cnt
            q = a + (b - a) * t[:, None]
            yaw = np.arctan2(*(b - a)[::-1])
            tiles.append(np.column_stack([q, za + (zb - za) * t, np.full(cnt, yaw), np.full(cnt, np.arcsin((za - zb) / l)), np.full(cnt, RIDGE)]))
            n += cnt
tiles = np.concatenate(tiles)
# none inside the dormitory, where the pointed roof passes
r = np.hypot(tiles[:, 0] - SE_TOWER[0], tiles[:, 1] - SE_TOWER[1])
bad = (r < 5) & (tiles[:, 5] == FLAT) & (tiles[:, 0] < ie_(-10)) & (tiles[:, 1] > -13.2) & (tiles[:, 2] < e_roof(tiles[:, 0], 0) - .1)
bad |= (np.hypot(tiles[:, 0] - TOWER[0], tiles[:, 1] - TOWER[1]) < T_OUT + .4) & (tiles[:, 5] != FLAT)
bad |= (r < SE_OUT) & (tiles[:, 5] != FLAT) & (tiles[:, 2] < 6.2 + (14.8 - 6.2) * (1 - r / 4.6))
tiles = tiles[~bad]
np.savez('tiles.npz', t=tiles)
print('tiles', len(tiles), [int((tiles[:, 5] == i).sum()) for i in range(3)], 'ridge', n)
