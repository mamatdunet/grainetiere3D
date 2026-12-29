"""The west range and its gallery, both floors. The ground floor is that of walls/west.py (plan of 1978) ; upstairs, all is supposed :
the abbot's chamber beside his tower, his hall over the gate and the guests, a chamber for guests, the granary at the north end.
The gallery follows the arcades still standing. Usage : python3 west.py <ground.bin>"""
import sys

import numpy as np

import tools
from plan import *
from tools import *

L = tools.furniture(sys.argv[1])
bench, table, stool, candle, stick, book, basket, sack, cloth, jug, bowl, cup, fire, rod, crate, broom, lantern, desk, loaf, onions = (L[k] for k in
    ('bench', 'table', 'stool', 'candle', 'stick', 'book', 'basket', 'sack', 'cloth', 'jug', 'bowl', 'cup', 'fire', 'rod', 'crate', 'broom', 'lantern', 'desk', 'loaf', 'onions'))

# ---- the ground floor and the fronts, as in walls/west.py, under the new roof
src = (HERE.parent / 'walls' / 'west.py').read_text()
start = src.index('# roof : two slopes')
src = src[:start]
for a, b in (('RI=10.3', f'RI={W_RIDGE}'),
             ("ue=lambda v:-22.0-t*(v+1.5) if v>-2.4 else -21.25-t*(v+4)", "ue=lambda v:-20.5-.0357*v"),
             ("win(so,2.9,2.4,.95,1.5,mull=(2,2),frame=.22);", "win(so,1.55,2.5,.95,1.45,mull=(2,2),frame=.22);"),
             ("so=Wall(a,b,G,", "b=(-21.32,vs);so=Wall(a,b,G,"),
             ("tw.hole(tw.L/2-.48,tw.L/2+.48,z,-.25,arch=.4,kind='door',frame=.22)", "x=STAIR_DOOR_X(tw);tw.hole(x-.37,x+.37,z,-.35,arch=.3,kind='open',frame=.2,depth=.02);link(lambda k:tw.a+tw.d*(x+k),on_ring(STAIR,S_IN,STAIR_TO_WEST,-1),.74,z,1.95,.3)"),
             ("box([-24.35,vs-.12,8.2],[1.35,0,0],[0,.95,0],3.0,11);box([-24.43,vs-.2,11.2],[1.51,0,0],[0,1.11,0],.16,12);box([-24.2,vs+.05,11.36],[1.05,0,0],[0,.6,0],.28,12)", "")):
    assert a in src, a
    src = src.replace(a, b)
# What stood above today's wall, and the chimney : drawn again below.
cut = src.index("# above today's wall on the cloister's side")
src = src[:cut]
space = dict(STAIR_DOOR_X=STAIR_DOOR_X, link=link, on_ring=on_ring, STAIR=STAIR, S_IN=S_IN, STAIR_TO_WEST=STAIR_TO_WEST)
exec(compile(src, 'west.py', 'exec'), space)
uw, wi, ei, vn, vs, zc = (space[k] for k in ('uw', 'wi', 'ei', 'vn', 'vs', 'zc'))

# ---- upstairs
F = W_FLOOR
eave = EAVE - .12
roof_in = lambda u, v: w_roof(u, v) - .16           # the underside of the roof
ROOMS = {'abbot': (-13.6, -5.7), 'hall': (-5.0, 8.45), 'guests': (9.05, 16.7), 'granary': (17.2, 28.25)}


def inner_front(v0, v1, holes):
    i = Wall((wi(v0), v0), (wi(v1), v1), F, eave, mat=PLASTER)
    o = space['w']
    for v, w, z, h, seat in holes:
        x = float((np.array([wi(v), v]) - i.a) @ i.d)
        embrasure(i, x, w, z, h, 0., T_FRONT - .45, wide=.3, drop=min(.35, z - F - .45), rise=.14)
        if seat:                                   # two stone seats in the depth of the window
            for s in (-1, 1):
                p, q = i.P(x + s * (w / 2 + .3) - (.3 if s > 0 else 0), F, -.02), i.d
                box([p[0], p[1], F], [*(q * .3), 0], [*(-i.n * .42), 0], z - .35 - F + .001, STONE)
    i.build()


def embrasure(i, x, w, z, h, arch, t, wide=.25, drop=.3, rise=.12):
    a0 = arch * (w / 2 + wide) / (w / 2) if arch else 0.
    big = (x - w / 2 - wide, x + w / 2 + wide, z - drop, z + h + rise + (a0 - arch if arch else 0), a0)
    i.h.append(big)
    a, b = outline(*big), outline(x - w / 2, x + w / 2, z, z + h, arch)
    with smooth(30):
        for k in range(len(a)):
            j = (k + 1) % len(a)
            quad([i.P(*a[k], 0), i.P(*a[j], 0), i.P(*b[j], -t), i.P(*b[k], -t)], STONE, .4)


KITCHEN = [(wi(-10.), -10.), (-27.9, -13.6), (ei(-13.6), -13.6), (ei(-5.7), -5.7), (wi(-5.7), -5.7)]
box_of = lambda v0, v1: [(wi(v0), v0), (ei(v0), v0), (ei(v1), v1), (wi(v1), v1)]


def cross_wall(v, north, z1, doors=(), mat=PLASTER, u0=None, open_roof=False):
    """One face of a wall across the range. north : it is seen from the north."""
    a, b = (u0 or wi(v), v), (ei(v), v)
    f = Wall(*((b, a) if north else (a, b)), F, (lambda x: roof_in((b[0] - x) if north else (a[0] + x), v)) if open_roof else z1, mat=mat)
    for u, w, h, deep in doors:
        x = abs(u - f.a[0])
        if deep:
            f.hole(x - w / 2, x + w / 2, F, F + h, arch=w * .36, kind='open', frame=.17, depth=deep)
        else:
            f.hole(x - w / 2, x + w / 2, F, F + h, arch=w * .36, kind='open', frame=.17, depth=.01)
    f.build()


def back_wall(v0, v1, z1, doors=()):
    """The wall on the side of the gallery : doors come up three steps from there, through its thickness."""
    a, b = (ei(v1), v1), (ei(v0), v0)
    f = Wall(a, b, F, z1, mat=PLASTER)
    for v, w, h in doors:
        x = float((np.array([ei(v), v]) - f.a) @ f.d)
        f.hole(x - w / 2, x + w / 2, F, U_FLOOR + h, arch=w * .36, kind='open', frame=.18, depth=.01)
    f.build()


GALLERY_DOORS = [(1.0, 1.15, 2.3), (12.9, 1.0, 2.25), (22.0, 1.1, 2.3)]      # to the hall, the guests' chamber, the granary
inner_front(*ROOMS['hall'], [(5.7, 1.15, 2.2, 1.75, True), (2.5, 1.15, 2.2, 1.75, True)])
inner_front(-10., ROOMS['abbot'][1], [(-8.5, .95, 2.3, 1.55, True)])
inner_front(*ROOMS['guests'], [(12.4, .62, 2.35, 1.25, False)])
inner_front(*ROOMS['granary'], [(25.2, .62, 2.35, 1.25, False), (18.7, .62, 2.35, 1.25, False)])
v0, v1 = ROOMS['abbot']
CEIL = 5.15
poly(KITCHEN, F, WOOD)
poly(KITCHEN, CEIL, WOOD, down=True)
for v in np.arange(v0 + .5, v1, .92):
    l = wi(-10.) + (-27.9 - wi(-10.)) * max(0, (-10. - v) / 3.6) if v < -10 else wi(v)
    segment([l - .02, v, CEIL], [ei(v) + .02, v, CEIL], .2, .24, WOOD, div=.5)
segment([-25.3, v0 - .05, CEIL - .2], [-25.3, v1 + .05, CEIL - .2], .3, .34, WOOD)
back_wall(v0, v1, CEIL)
cross_wall(v1, False, CEIL, [(-26.2, 1.05, 2.15, .7)])
# its south wall, its window and its hearth
s = Wall((ei(v0), v0), (-27.9, v0), F, CEIL, mat=PLASTER)
embrasure(s, ei(v0) + 25.75, .95, 2.5, 1.45, 0., .85, wide=.3, drop=.3, rise=.14)
s.build()
tw = Wall((-27.9, v0), (wi(-10.), -10.), F, CEIL, mat=PLASTER)          # to the spiral stair : see tower.py
x = STAIR_DOOR_X(tw)
tw.hole(x - .37, x + .37, STAIR_WEST, STAIR_WEST + 1.95, arch=.3, kind='open', frame=.18, depth=.02)
to_stair = lambda w, x: link(lambda k: w.a + w.d * (x + k), on_ring(STAIR, S_IN, STAIR_TO_WEST, -1), .74, *PASS)
PASS = (STAIR_WEST, 1.95, .3)
to_stair(tw, x)
tw.build()
for k in range(2):                              # two steps down from it
    h, d = (STAIR_WEST - F) * (2 - k) / 3, .3 * (k + 1)
    box([*tw.P(x + .55, F, 0)[:2], F + .001 * k], [*(-tw.d * 1.1), 0], [*(tw.n * d), 0], h, STONE)


def hearth(p, d, n, w, z, top, deep=.75, hood=PLASTER, lit=True):
    """A great fireplace against a wall : p its middle, d along the wall, n into the room."""
    p, d, n = np.array([*p, 0.]), np.array([*d, 0.]), np.array([*n, 0.])
    s = 1 if np.cross(d, n)[2] > 0 else -1
    d = d * s
    at = lambda x, y, h: p + d * x + n * y + [0, 0, h]
    for k in (-1, 1):
        with smooth(40):
            q = at(k * (w / 2 - .14), deep - .16, z)
            turn(q, [(.15, 0), (.15, .1), (.1, .16), (.095, 1.1), (.13, 1.2), (.17, 1.32), (.17, 1.42)], STONE, k=14)
        box(at(k * (w / 2 - .14) - .13, 0, z), d * .26, n * (deep - .3), 1.42, STONE)
    box(at(-w / 2 - .08, 0, z + 1.42), d * (w + .16), n * (deep + .08), .34, STONE)
    box(at(-w / 2 - .14, 0, z + 1.76), d * (w + .28), n * (deep + .14), .1, STONE)
    box(at(-w / 2 - .1, 0, z), d * (w + .2), n * (deep + .45), .06, STONE)
    a = [at(-w / 2 - .02, deep, z + 1.86), at(w / 2 + .02, deep, z + 1.86), at(w / 2 - .3, .34, top), at(-w / 2 + .3, .34, top)]
    b = [at(-w / 2 - .02, 0, z + 1.86), at(w / 2 + .02, 0, z + 1.86), at(w / 2 - .3, 0, top), at(-w / 2 + .3, 0, top)]
    quad([a[0], a[1], a[2], a[3]][::-1], hood)
    quad([b[0], a[0], a[3], b[3]][::-1], hood)
    quad([a[1], b[1], b[2], a[2]][::-1], hood)
    m = at(0, .02, z)
    box(at(-w / 2 + .3, .0, z + .06), d * (w - .6), n * .05, 1.2, IRON)
    if lit:
        q = at(0, deep * .5, z + .08)
        fire(q[0], q[1], q[2], .95)
        for k in (-1, 1):
            box(at(k * .42 - .02, .12, z + .06), d * .04, n * .62, .06, IRON)
            box(at(k * .42 - .02, .7, z + .06), d * .04, n * .04, .42, IRON)


hearth((-23.35, v0), (1, 0), (0, 1), 1.9, F, CEIL)


def fine_bed(u, v, z, a, mat, posts=True):
    """An abbot's bed : four posts, a canopy, curtains drawn back."""
    e, f = rot(a)
    P = lambda x, y, h: np.array([u, v, z + h]) + e * x + f * y
    bx(u, v, z + .22, 2.0, 1.35, .22, WOOD, a)
    bx(u, v, z + .44, 1.92, 1.27, .16, 18, a)
    bx(*(np.array([u, v]) + e[:2] * .22), z + .56, 1.55, 1.42, .06, mat, a)
    bx(*(np.array([u, v]) - e[:2] * .76), z + .6, .32, 1.0, .13, 18, a)
    bx(*(np.array([u, v]) - e[:2] * .99), z, .06, 1.35, 1.25, WOOD, a)
    for x in (-.97, .97):
        for y in (-.65, .65):
            q = P(x, y, 0)
            with smooth(50):
                turn(q, [(.045, 0), (.05, .5), (.032, .55), (.045, .7), (.03, .9), (.03, 1.95)], WOOD, k=8) if posts else None
    if posts:
        bx(u, v, z + 1.95, 2.1, 1.46, .05, WOOD, a)
        for y in (-.72, .72):
            cloth(P(-1.0, y, 1.96), P(1.0, y, 1.96), .0, .26, mat, 9, .012)
            cloth(P(-.98, y, 1.95), P(-.62, y, 1.95), .0, 1.62, mat, 6, .03)
        cloth(P(1.04, -.7, 1.96), P(1.04, .7, 1.96), .0, .26, mat, 7, .012)


def armchair(u, v, z, a, mat=19):
    e, f = rot(a)
    P = lambda x, y: (np.array([u, v]) + e[:2] * x + f[:2] * y)
    bx(u, v, z + .38, .5, .58, .06, WOOD, a)
    bx(*P(.02, 0), z + .44, .42, .5, .05, mat, a)
    for y in (-.28, .28):
        for x in (-.22, .22):
            bx(*P(x, y), z, .06, .06, .7 if x > 0 else 1.25, WOOD, a)
        bx(*P(0, y), z + .7, .5, .07, .05, WOOD, a)
    bx(*P(-.24, 0), z + .44, .04, .54, .8, WOOD, a)


def cupboard(u, v, z, a, l=1.3, h=1.9, d=.5):
    e, f = rot(a)
    P = lambda x, y: (np.array([u, v]) + e[:2] * x + f[:2] * y)
    bx(u, v, z, l, d, h, WOOD, a)
    bx(u, v, z + h, l + .1, d + .1, .07, WOOD, a)
    for x in (-l / 4, l / 4):
        for y0 in (.12, h / 2 + .04):
            bx(*P(x, d / 2 + .012), z + y0, l / 2 - .1, .025, h / 2 - .16, WOOD, a)
            for k in (.15, h / 2 - .4):
                bx(*P(x * 1.75, d / 2 + .03), z + y0 + k, .16, .012, .05, IRON, a)


def coffer(u, v, z, a, l=1.2, w=.52, h=.5):
    bx(u, v, z, l, w, h, WOOD, a)
    bx(u, v, z + h, l + .05, w + .05, .06, WOOD, a)
    e, _ = rot(a)
    for x in (-.32, .32):
        bx(*(np.array([u, v]) + e[:2] * x * l), z, .05, w + .06, h + .066, IRON, a)


# the abbot's chamber
bx(-25.6, -9.6, F, 3.2, 3.6, .012, 19)
fine_bed(-22.75, -7.6, F, np.pi, 19)
coffer(-22.1, -9.9, F, np.pi / 2)
cupboard(wi(-7) + .3, -6.45, F, -np.pi / 2, 1.2)
table(-26.7, -9.5, F, 1.5, .8, np.pi / 2)
armchair(-25.95, -9.5, F, np.pi)
book(-26.75, -9.35, F + .75, np.pi / 2)
stick(-26.95, -9.95, F + .75, .22)
[bx(-26.55 + .02 * i, -10.0, F + .75 + .055 * i, .28, .2, .05, (30, 27, 19)[i], .1 * i) for i in range(3)]
jug(-26.9, -8.98, F + .75, .8, 26), cup(-26.65, -8.95, F + .75, 26)
bench(-23.4, -11.2, F, 1.5, 0.)
bx(ei(-6.0) - .28, -6.05, F, .5, .5, .9, WOOD)              # to kneel at, under a cross
bx(ei(-6.0) - .62, -6.05, F, .3, .5, .16, WOOD)
bx(ei(-6.0) - .03, -6.05, F + 1.5, .03, .05, .5, WOOD), bx(ei(-6.0) - .03, -6.05, F + 1.82, .03, .3, .05, WOOD)

# his hall : open to the roof, a hearth over that of the guests, the high table
v0, v1 = ROOMS['hall']
poly(box_of(v0, v1), F, FLOOR)
cross_wall(v0, True, 0, [(-26.2, 1.05, 2.15, .7)], open_roof=True)
cross_wall(v1, False, 0, [(-28.4, .95, 2.05, .6)], open_roof=True)
back_wall(v0, v1, eave, [d for d in GALLERY_DOORS if v0 < d[0] < v1])
hearth((ei(4.8), 4.8), (0, 1), (-1, 0), 2.3, F, 6.9)
for v in (-2.6, .75, 4.15, 7.3):
    a, b = (wi(v), v), (ei(v), v)
    truss(a, b, w_roof(W_MID(v), v) - .3, eave - .1)
table(-25.4, -3.6, F, 3.4, .85, 0.)
for u in (-26.4, -25.4, -24.4):
    armchair(u, -4.35, F, np.pi / 2, 27)
cloth([-27.12, -3.17, F + .755], [-23.68, -3.17, F + .755], .0, .5, 18, 12, .01)
bx(-25.4, -3.6, F + .752, 3.44, .87, .006, 18)
for u in (-26.4, -25.4, -24.4):
    bowl(u, -3.85, F + .758, .1, 26), cup(u + .22, -3.75, F + .758, 26), loaf(u - .22, -3.65, F + .758, .07)
stick(-25.9, -3.5, F + .758, .3), stick(-24.9, -3.5, F + .758, .3), jug(-25.4, -3.45, F + .758, 1., 26)
table(-26.9, 2.3, F, 3.0, .75, np.pi / 2), bench(-27.55, 2.3, F, 2.6, np.pi / 2), bench(-26.25, 2.3, F, 2.6, np.pi / 2)
for v in (1.3, 2.2, 3.1):
    bowl(-27.05, v, F + .75), cup(-26.75, v + .2, F + .75)
jug(-26.9, 1.75, F + .75), stick(-26.9, 2.7, F + .75, .2)
cupboard(-24.6, v1 - .3, F, np.pi, 1.7, 1.7)
for u in (-24.9, -24.6, -24.3):
    jug(u, v1 - .3, F + 1.77, .9, 26)
for v, m in ((-1.6, 19), (6.9, 27)):              # hangings
    cloth([ei(v) - .02, v + .8, F + 3.7], [ei(v) - .02, v - .8, F + 3.7], .05, 2.3, m, 7, .035)
armchair(-23.3, 6.3, F, -2.4), armchair(-23.5, 3.2, F, 2.4), bx(-24.0, 4.8, F, 1.4, 2.2, .012, 28)

# the guests' chamber
v0, v1 = ROOMS['guests']
poly(box_of(v0, v1), F, WOOD)
poly(box_of(v0, v1), CEIL, WOOD, down=True)
for v in np.arange(v0 + .45, v1, .85):
    segment([wi(v) - .02, v, CEIL], [ei(v) + .02, v, CEIL], .18, .22, WOOD, div=.5)
segment([W_MID(12.8), v0 - .05, CEIL - .2], [W_MID(12.8), v1 + .05, CEIL - .2], .28, .32, WOOD)
cross_wall(v0, True, CEIL, [(-28.4, .95, 2.05, 0)])
cross_wall(v1, False, CEIL, [(-28.4, .95, 2.05, .5)])
back_wall(v0, v1, CEIL, [d for d in GALLERY_DOORS if v0 < d[0] < v1])
for i, v in enumerate((9.95, 11.35, 14.6, 15.95)):
    fine_bed(ei(v) - 1.1, v, F, np.pi, (27, 28, 19, 28)[i], posts=False)
    coffer(ei(v) - 2.6, v, F, np.pi / 2, .8, .42, .42)
table(-27.0, 14.6, F, 1.6, .7, np.pi / 2), stool(-26.2, 14.4, F, .3), stool(-27.8, 14.9, F, 1.), jug(-27.0, 14.2, F + .75), bowl(-27.0, 14.75, F + .75, .16), candle(-26.9, 15.1, F + .75)
bx(-25.0, v0 + .02, F + 1.7, 2.4, .03, .09, WOOD)
for u in (-25.9, -25.3, -24.6):
    rod([u, v0 + .03, F + 1.74], [u, v0 + .15, F + 1.78], .012, WOOD), cloth([u + .2, v0 + .06, F + 1.72], [u - .2, v0 + .06, F + 1.72], .02, 1.1, (28, 30, 27)[int(-u) % 3], 3, .04)

# the granary : grain in heaps between boards, sacks, a hoist
v0, v1 = ROOMS['granary']
poly(box_of(v0, v1), F, WOOD)
cross_wall(v0, True, 0, [(-28.4, .95, 2.05, 0)], RUBBLE, open_roof=True)
back_wall(v0, v1, eave, [d for d in GALLERY_DOORS if v0 < d[0] < v1])
n = Wall((wi(v1), v1), (ei(v1), v1), F, lambda x: roof_in(wi(v1) + x, v1), mat=RUBBLE)
n.build()
for v in (20.4, 23.6, 26.7):
    truss((wi(v), v), (ei(v), v), w_roof(W_MID(v), v) - .3, eave - .1)
for i, (u, v) in enumerate(((-28.0, 26.6), (-28.0, 23.6), (-23.6, 26.6), (-23.6, 24.4))):
    w, l = 2.0, 2.4 if i != 3 else 1.6
    for sg in (-1, 1):
        bx(u + sg * w / 2, v, F, .05, l, .6, WOOD), bx(u, v + sg * l / 2, F, w, .05, .6, WOOD)
    k = 9
    P = [[[u - w / 2 + w * x / k, v - l / 2 + l * y / k, F + .3 + .42 * np.sin(np.pi * x / k) ** .7 * np.sin(np.pi * y / k) ** .7 + .02 * ((x * 7 + y * 3) % 3)] for x in range(k + 1)] for y in range(k + 1)]
    with smooth(60):
        for y in range(k):
            for x in range(k):
                quad([P[y][x], P[y][x + 1], P[y + 1][x + 1], P[y + 1][x]], 20, 9)
for i in range(13):
    sack(-28.7 + .55 * (i % 4), 20.0 + .5 * (i // 4), F, .95 + .05 * (i % 3), i * 1.3)
for i in range(5):
    sack(-24.0 + .5 * (i % 3), 18.2 + .5 * (i // 3), F, 1., i * 2.1)
bx(-25.8, 22.3, F, .5, .5, .3, WOOD), rod([-25.6, 22.3, F], [-25.4, 22.9, F + 1.4], .02, WOOD), bx(-25.35, 23.0, F + 1.2, .3, .3, .03, WOOD)
basket(-26.6, 21.2, F, .28, .3), basket(-26.0, 20.9, F, .25, .26), broom(ei(19.5) - .3, 19.5, F, (.2, 0)), lantern(-25.7, 23.6, F + 1.9), rod([-25.7, 23.6, F + 2.35], [-25.7, 23.6, eave - .3], .008, IRON)

for u, a, b in ((-26.2, -5.72, -4.98), (-28.4, 8.43, 9.07), (-28.4, 16.68, 17.22)):      # thresholds
    quad([[u - .6, a, F], [u + .6, a, F], [u + .6, b, F], [u - .6, b, F]], STONE)

# the outside of the range towards the gallery : both floors, doors on the ground and three steps up above
E0, E1 = -3.95, 29.3
o = Wall((ug(E0), E0), (ug(E1), E1), -2.75, EAVE - .05, mat=RUBBLE)
X = lambda v: (v - E0) / (E1 - E0) * o.L
for a, b, z0_, h, ar in ((19.85, 21.2, -2.1, .8, .12), (-3.2, -1.8, -2.28, .15, 0.)):
    t = ug((a + b) / 2) - ei((a + b) / 2)
    o.hole(X(a), X(b), z0_, h, arch=ar, kind='open', frame=.22, depth=t - .13)
    if a < 0:                                   # the way in : its floor through the thickness of the wall, up to the step of the door
        box([-21.3, a, -2.7], [ug(a) + .06 + 21.3, 0, 0], [0, b - a, 0], .625, STONE)
    if a > 0:
        box([ei(b) - .03, a, -2.2], [ug(a) + .05 - ei(b), 0, 0], [0, b - a, 0], .29, STONE)
for v, w, h in GALLERY_DOORS:
    t = ug(v) - ei(v)
    o.hole(X(v) - w / 2, X(v) + w / 2, U_FLOOR, U_FLOOR + h, arch=w * .36, kind='open', frame=.2, depth=t)
    quad([[ei(v) - .02, v - w / 2, U_FLOOR + .004], [ug(v) + .04, v - w / 2, U_FLOOR + .004], [ug(v) + .04, v + w / 2, U_FLOOR + .004], [ei(v) - .02, v + w / 2, U_FLOOR + .004]], STONE)
    for k in range(3):
        d = t * (1 - k / 3)
        box([ei(v) - .02, v - w / 2, U_FLOOR - .1], [d + .02 - (.25 if k else .3), 0, 0], [0, w, 0], .1 + (F - U_FLOOR) * (k + 1) / 3, STONE)
    box([ei(v), v - w / 2 + .05, F + .02], [t * .62, 0, 0], [0, .055, 0], h - .8, WOOD)
for v in (7.0, 17.6, 26.4):                      # small windows that light the back of the rooms, under the lean-to
    o.hole(X(v) - .3, X(v) + .3, 2.5, 3.6, arch=.22, kind='window', frame=.16)
o.build()
Wall((-30.0, -10.96), (-29.98, -12.1), -2.75, 7.5, mat=RUBBLE).build()      # joins the west front to the tower
# the chimneys of the hall and of the abbot's chamber
for u, v, l, w in ((-22.75, 3.95, .95, 1.75), (-24.1, -14.75, 1.55, .85)):
    z = w_roof(u + l / 2, v + w / 2) - 1.2
    box([u, v, z], [l, 0, 0], [0, w, 0], 11.4 - z, RUBBLE), box([u - .08, v - .08, 11.4], [l + .16, 0, 0], [0, w + .16, 0], .16, STONE)
    box([u + .12, v + .12, 11.56], [l - .24, 0, 0], [0, w - .24, 0], .3, RUBBLE), box([u + .05, v + .05, 11.86], [l - .1, 0, 0], [0, w - .1, 0], .08, STONE)
# the end of the gable over the refectory's roof
quad([[-21.32, vs, 6.3], [-18.2, vs, 6.3], [-18.2, vs, w_roof(-18.2, vs) - .05], [-21.32, vs, w_roof(-21.32, vs) - .05]], RUBBLE)
rr = lambda q: np.hypot(q[..., 0] + 31.4, q[..., 1] + 16.5)
in_tower = lambda q, c: ((rr(q).max(1) > 4.6) | (np.hypot(q[..., 0] + 28.2, q[..., 1] + 13.05).max(1) < 1.)) & (np.hypot(q[..., 0] - STAIR[0], q[..., 1] - STAIR[1]).max(1) > S_IN + .02)
save('west.npz', in_tower)
