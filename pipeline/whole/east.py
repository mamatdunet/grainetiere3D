"""The east range, both floors : sacristy, chapter house, parlour, day stair, monks' day room ; above, the dormitory, its two stairs, the library ;
at the corner, the south-east tower. Outer walls, buttresses, the chapter house (bays, pillars, vaults) and the widths of the rooms are measured ;
the vaults of the day room, the stairs, the upper floor and all the furniture are supposed. Usage : python3 east.py <ground.bin>"""
import sys

import shapely
from shapely.geometry import Point, Polygon

import tools
from plan import *
from tools import *

L = tools.furniture(sys.argv[1])
bench, table, stool, candle, stick, book, basket, sack, cloth, jug, bowl, cup, fire, rod, crate, broom, lantern, desk, loaf, herbs, bucket, plant, ball = (L[k] for k in
    ('bench', 'table', 'stool', 'candle', 'stick', 'book', 'basket', 'sack', 'cloth', 'jug', 'bowl', 'cup', 'fire', 'rod', 'crate', 'broom', 'lantern', 'desk', 'loaf', 'herbs', 'bucket', 'plant', 'ball'))
D = D_FLOOR
N, VS = 20.18, -13.95
G = -2.75
SE = np.array(SE_TOWER)
SEI = 3.3                                       # the round wall as the rooms see it
inside_tower = lambda u, v, r=SEI: np.hypot(u - SE[0], v - SE[1]) < r


class Side:
    """An outside wall, and through it windows and doors to the inner faces of rooms."""

    def __init__(s, a, b, z0, top, mat=RUBBLE):
        s.w = Wall(a, b, z0, top, mat=mat)
        s.doors = []

    def __call__(s, inner, at, *a, **k):         # at : a point (u, v) near the opening, on the outside wall
        t = Thick.__new__(Thick)
        t.o, t.i = s.w, inner
        t.opening(float((np.array(at) - s.w.a) @ s.w.d), *a, **k)


TOP = lambda u: e_roof(u, 0) - .1
W = Side((wl(N), N), (12.385, -3.4), G, EAVE - .08)
W2 = Side((12.38, -3.25), (12.2, VS), 4.95, EAVE - .1)        # over the roof of the south range
E = Side((el(-9.7), -9.7), (el(N), N), G - .3, EAVE - .05)
S1 = Side((14.97, -13.3), (22.6, -13.05), G, lambda x: TOP(14.97 + x))
S0 = Side((12.2, VS), (14.97, -13.88), G, lambda x: TOP(12.2 + x))
iw, ie = lambda v: wl(v) + 1.05, lambda v: el(v) - 1.1


def room_wall(a, b, z0, z1, mat=PLASTER):
    return Wall(a, b, z0, z1, mat=mat)


def pts(*p):
    return [np.array(x, 'f8') for x in p]


# ---------------------------------------------------------------- sacristy
Z = -1.9
v0, v1 = 15.25, 19.35
sw, se_, nw, ne = pts((iw(v0), v0), (ie(v0), v0), (iw(v1), v1), (ie(v1), v1))
SPR, CRO = .35, 2.3
west, eastw = room_wall(sw, nw, Z, SPR), room_wall(ne, se_, Z, SPR)
W(west, (wl(18.1), 18.1), 1.25, Z, 2.05, arch=.5, kind='door', leaf=-1)
west.build()
# its east end is a flat gable under the vault, with one window
eg = Wall(ne, se_, Z, CRO + .05, mat=PLASTER)
E(eg, (el(17.3), 17.3), .7, -.7, 1.9, arch=.35, wide=.3)
eg.build()
wg = Wall(sw, nw, SPR, CRO + .05, mat=PLASTER)
wg.build()
south = room_wall(se_, sw, Z, SPR)
south.build()
north = room_wall(nw, ne, Z, SPR)
HALF, LINTEL = .8, 1.98
DU = 19.57                                      # today's church has this door already ; it is reached by nine steps
x = DU - nw[0]
north.h.append((x - .52, x + .52, -.22, 1.9, .5))
north.top = lambda x_: SPR if abs(x_ - x) > HALF else LINTEL
north.build()
# The vault springs too low for that door : it is cut above it, as over a window.
mid = lambda t: (sw + nw) / 2 * (1 - t) + (se_ + ne) / 2 * t
at_u = lambda u: (u - mid(0)[0]) / (mid(1)[0] - mid(0)[0])
ta, tb = at_u(DU - HALF), at_u(DU + HALF)
barrel(mid(0), mid(ta), v1 - v0, v1 - v0, SPR, CRO, PLASTER), barrel(mid(tb), mid(1), v1 - v0, v1 - v0, SPR, CRO, PLASTER)
arch_at = lambda o: [(v0 + v1) / 2 + o * (v1 - v0) / 2, SPR + (CRO - SPR) * pointed(o, 1.1)]
o_ = np.linspace(0, 1, 200)
cut = float(o_[np.argmax(np.array([arch_at(o)[1] for o in o_]) < LINTEL)])
line = [arch_at(o) for o in np.r_[-np.cos(np.linspace(0, np.pi / 2, 10)), np.linspace(0, cut, 6)[1:]]]
with smooth(30):
    for (va, za), (vb, zb) in zip(line[:-1], line[1:]):
        quad([[DU - HALF, va, za], [DU - HALF, vb, zb], [DU + HALF, vb, zb], [DU + HALF, va, za]], PLASTER, 9)
side_ = [arch_at(o) for o in np.linspace(cut, 1, 8)]
quad([[DU - HALF, side_[0][0], LINTEL], [DU - HALF, v1, LINTEL], [DU + HALF, v1, LINTEL], [DU + HALF, side_[0][0], LINTEL]], PLASTER, 9)
for (va, za), (vb, zb) in zip(side_[:-1], side_[1:]):
    p = [[va, za], [vb, zb], [vb, LINTEL], [va, LINTEL]]
    quad([[DU - HALF, *k] for k in p], PLASTER, 9), quad([[DU + HALF, *k] for k in p[::-1]], PLASTER, 9)
poly([sw, se_, ne, nw], Z, FLOOR)
link(lambda k: (DU + k, v1), lambda k: (DU + k, 20.25), 1.04, -.22, 2.12, .5)
n = 9
for i in range(n):
    u = 17.0 + .26 * i
    last = 20.35 if i == n - 1 else u + .285
    box([u, v1 - .95, Z], [last - u, 0, 0], [0, .95, 0], (-.22 - Z) * (i + 1) / n, STONE)
for i in range(12):
    u = 17.15 + 3.1 * i / 11
    h = Z + (-.22 - Z) * min(1, max(1, np.floor((u - 17.0) / .26) + 1) / n)
    baluster(u, v1 - .9, h, .95)
segment([17.05, v1 - .9, Z + 1.2], [19.1, v1 - .9, -.22 + .98], .1, .08, WOOD), segment([19.1, v1 - .9, .76], [20.3, v1 - .9, .76], .1, .08, WOOD)
box([19.05, 20.3, -.2], [.055, 0, 0], [0, .62, 0], 1.95, WOOD)
for u in (14.6, 16.6, 18.68, 21.0):
    p = [[u, v0 + (v1 - v0) * (1 - np.cos(a)) / 2, SPR + (CRO - SPR) * pointed(-np.cos(a), 1.1) + .01] for a in np.linspace(0, np.pi, 19)]
    curve(p, .2, .14, STONE), corbel(u, v0, SPR, np.pi / 2)
    corbel(u, v1, SPR, -np.pi / 2) if abs(u - DU) > .9 else None
# the vestments in their long chest, the vessels, the altar cloths
bx(15.3, v0 + .42, Z, 3.2, .8, .95, WOOD), bx(15.3, v0 + .42, Z + .95, 3.3, .86, .06, WOOD)
for i in range(4):
    for k in range(3):
        bx(14.1 + .8 * i, v0 + .83, Z + .1 + .28 * k, .74, .02, .24, WOOD), bx(14.1 + .8 * i, v0 + .85, Z + .2 + .28 * k, .16, .02, .03, IRON)
bx(14.3, v0 + .45, Z + 1.01, 1.0, .6, .05, 19), bx(14.35, v0 + .42, Z + 1.06, .8, .5, .04, 18)
for u in (15.6, 15.9, 16.2):
    turn([u, v0 + .35, Z + 1.01], [(.06, 0), (.065, .015), (.015, .04), (.02, .09), (.012, .12), (.05, .17), (.055, .24), (.048, .24), (0, .17)], 26, k=14)
stick(16.6, v0 + .4, Z + 1.01, .3), stick(13.95, v0 + .3, Z + 1.01, .3)
bx(12.95, 16.4, Z, .55, 1.3, 2.0, WOOD), bx(12.95, 16.4, Z + 2.0, .62, 1.4, .07, WOOD)
for s in (-1, 1):
    bx(13.24, 16.4 + s * .32, Z + .1, .03, .58, 1.8, WOOD)
bx(18.2, v0 + .08, Z + 1.75, 2.6, .04, .08, WOOD)
for i, (u, m) in enumerate(((17.3, 18), (17.9, 19), (18.5, 24), (19.1, 27))):
    rod([u, v0 + .08, Z + 1.79], [u, v0 + .22, Z + 1.83], .012, WOOD), cloth([u + .25, v0 + .14, Z + 1.76], [u - .25, v0 + .14, Z + 1.76], .03, 1.25, m, 3, .05)
bx(ie(16.) - .5, 17.3, Z, .8, 1.7, .9, STONE), bx(ie(16.) - .5, 17.3, Z + .9, .92, 1.84, .1, STONE), bx(ie(16.) - .5, 17.3, Z + 1.0, .94, 1.5, .012, 18)
stick(ie(16.) - .4, 16.7, Z + 1.01, .3), stick(ie(16.) - .4, 17.9, Z + 1.01, .3), box([ie(16.) - .22, 17.28, Z + 1.01], [.03, 0, 0], [0, .05, 0], .5, 26), box([ie(16.) - .22, 17.17, Z + 1.3], [.03, 0, 0], [0, .27, 0], .05, 26)
table(20.0, 16.6, Z, 1.5, .7, 0.), book(19.7, 16.6, Z + .75, np.pi, True, 1.1), book(20.4, 16.65, Z + .75, .3), stool(20.0, 17.3, Z, 0)

# ---------------------------------------------------------------- the chapter house
Z = -1.94
SP_, CR = .42, 2.25
P = [pts((13.42, 4.15), (16.75, 4.3), (20.0, 4.42), (23.2, 4.55)), pts((13.27, 7.55), (16.55, 7.55), (19.8, 7.65), (23.05, 7.8)),
     pts((13.12, 10.75), (16.4, 10.85), (19.65, 10.95), (22.95, 11.1)), pts((13.02, 13.95), (16.25, 14.1), (19.5, 14.27), (22.85, 14.4))]
cw = room_wall(P[0][0], P[3][0], Z, CR + .05)
ce = room_wall(P[3][3], P[0][3], Z, CR + .05)
W(cw, (wl(8.95), 8.95), 1.75, Z, 3.3, arch=.95, kind='open', frame=.34)
for v in (5.8, 12.15):                          # on either side of the door, twin arches on slender shafts
    t = Thick.__new__(Thick)
    t.o, t.i = W.w, cw
    w = 2.2
    W(cw, (wl(v), v), w, -1.12, 2.62, arch=.95, kind='open', frame=.3)
    uo, ui = wl(v), 13.35 - .043 * (v - 4.15)
    um = (uo + ui) / 2
    f = lambda x, o, v=v, um=um: (um + o, v - w / 2 + x)
    X = globals().setdefault('LINKS', {})
    if not X:
        src = (HERE.parent / 'walls' / 'links.py').read_text()
        under = "[P(l,zl,-half),P(r,zr,-half),P(r,zr,half),P(l,zl,half)][::-1]"
        src = src.replace(under, under[:-6])
        exec(compile(src[:src.index('# the last two bays of the west gallery')], 'links.py', 'exec'), X)
        X['AX'] = True
    X['arcade'](f, [(.02, w / 2 - .11), (w / 2 + .11, w - .02)], 1.52, .17, w)
    X['shaft'](um, v)
for v in (6.55, 9.5, 12.75):
    E(ce, (el(v), v), .72, -1.0, 2.55, arch=.36, wide=.42, drop=.25, rise=.05)
for w in (cw, ce):
    w.build()
room_wall(P[0][3], P[0][0], Z, CR + .05).build(), room_wall(P[3][0], P[3][3], Z, CR + .05).build()
for j in range(3):
    for i in range(3):
        vault((P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]), SP_, CR, PLASTER, (.19, .19), 14, (1, 1 if i == 2 else 0, 1 if j == 2 else 0, 1))
for j in (1, 2):
    for i in (1, 2):
        column(*P[j][i], Z, SP_ + .02, .165, .36)
for j in range(4):
    for i in range(4):
        if i in (0, 3) or j in (0, 3):
            m = P[j][i]
            d = np.array([1. if i == 0 else -1. if i == 3 else 0., 1. if j == 0 else -1. if j == 3 else 0.])
            corbel(*m, SP_ + .02, np.arctan2(d[1], d[0]), 1.15)

# ---------------------------------------------------------------- the parlour, a vaulted way to the gardens
Z = -1.9
a, b, c, d = pts((iw(.6) + .1, .42), (ie(.9), .9), (ie(3.7), 3.72), (iw(3.3) + .1, 3.4))
PSP, PCR = .25, 1.95
pw, pe = Wall(a, d, Z, PCR + .05, mat=PLASTER), Wall(c, b, Z, PCR + .05, mat=PLASTER)
W(pw, (wl(1.85), 1.85), 1.4, Z, 2.3, arch=.6, kind='open', frame=.28)
E(pe, (el(2.35), 2.35), 1.45, Z - .02, 2.35, arch=.6, kind='door', frame=.26, leaf=1)
pw.build(), pe.build(), room_wall(b, a, Z, PSP).build(), room_wall(d, c, Z, PSP).build()
barrel((a + d) / 2, (b + c) / 2, np.linalg.norm(d - a), np.linalg.norm(c - b), PSP, PCR, PLASTER)
poly([a, b, c, d], Z, PAVING)
for u in (15.4, 17.7, 20.0, 22.2):
    t = (u - a[0]) / (b[0] - a[0])
    s0, s1 = a + (b - a) * t, d + (c - d) * t
    p = [[*(s0 + (s1 - s0) * (1 - np.cos(x)) / 2), PSP + (PCR - PSP) * pointed(-np.cos(x), 1.1) + .01] for x in np.linspace(0, np.pi, 19)]
    curve(p, .18, .14, STONE), corbel(*s0, PSP, np.pi / 2), corbel(*s1, PSP, -np.pi / 2)
for s, q in ((a, b), (d, c)):
    k = 1 if s is a else -1
    e = (q - s) / np.linalg.norm(q - s)
    p = s + e * 2.0
    m = np.array([-e[1], e[0]]) * k
    o = p if k > 0 else p + e * 6.
    box([*o, Z], [*(e * 6. * k), 0], [*(m * .42), 0], .46, STONE)
lantern(18.6, 2.05, PCR - .62), rod([18.6, 2.05, PCR - .2], [18.6, 2.05, PCR - .02], .006, IRON)

# ---------------------------------------------------------------- the day stair, from the cloister to the dormitory
Z = -1.95
T0, T1 = -2.3, -.18                             # its two side walls
U0, STEP, n = 15.35, .27, 26
top_u = U0 + STEP * (n - 1)
RISE = (D - Z) / n
EB = 23.75                                      # where the upper landing ends
sw_ = room_wall((iw(T0), T0), (iw(T1), T1), Z, D + .02)
W(sw_, (wl(-1.25), -1.25), 1.2, Z, 2.2, arch=.5, kind='door', leaf=1)
sw_.build()
DOOR_U = 14.55
for v, a, b in ((T1, (13.0, T1), (EB, T1)), (T0, (EB, T0), (13.0, T0))):
    w = Wall(a, b, Z, D, mat=PLASTER)
    if v == T0:
        x = EB - DOOR_U
        w.hole(x - .5, x + .5, Z, Z + 2.1, arch=.4, kind='open', frame=.18, depth=.36)
    w.build()
room_wall((EB, T1), (EB, T0), Z, D).build()
poly([(iw(T0), T0), (U0 + .3, T0), (U0 + .3, T1), (iw(T1), T1)], Z, PAVING)
for i in range(n - 1):
    u = U0 + STEP * i
    box([u, T0, Z], [STEP + .025, 0, 0], [0, T1 - T0, 0], RISE * (i + 1), STONE, .5)
for v in (T0 + .09, T1 - .09):
    segment([U0 - .1, v, Z + RISE + .92], [top_u, v, D + .92], .07, .07, WOOD)
    for u in np.arange(U0 + .3, top_u, 1.6):
        z = Z + RISE + (u - U0) / STEP * RISE + .88
        s = -1 if v < -1 else 1
        rod([u, v, z], [u, v + s * .1, z - .1], .014, IRON)
HOLE = Polygon([(17.6, T0), (top_u, T0), (top_u, T1), (17.6, T1)])
poly([(iw(T0), T0), (17.6, T0), (17.6, T1), (iw(T1), T1)], D - .3, PLASTER, down=True)
quad([[17.6, T1, D - .3], [17.6, T0, D - .3], [17.6, T0, D], [17.6, T1, D]][::-1], PLASTER)

# ---------------------------------------------------------------- the monks' day room : two pillars, six vaulted bays
Z = -2.1
R0, R1 = -12.15, -2.68
UW = 14.02
xs = [UW, 17.4, 20.78, ie(-6.)]
vm = (R0 + R1) / 2
SP_, CR = .3, 2.2
P = [[np.array([x if i < 3 else ie(v), v]) for i, x in enumerate(xs)] for v in (R0, vm, R1)]
dw, de = room_wall(P[0][0], P[2][0], Z, CR + .05), room_wall(P[2][3], P[0][3], Z, CR + .05)
ds, dn = room_wall(P[0][3], P[0][0], Z, CR + .05), room_wall(P[2][0], P[2][3], Z, CR + .05)
S1(ds, (15.95, -13.27), .75, -.75, 2.1, arch=.37, wide=.4, rise=.05), S1(ds, (19.05, -13.17), .75, -.75, 2.1, arch=.37, wide=.4, rise=.05)
E(de, (el(-6.0), -6.0), .75, -.75, 2.1, arch=.37, wide=.4, rise=.05)
x = DOOR_U - P[2][0][0]
dn.hole(x - .5, x + .5, Z, Z + 2.2, arch=.4, kind='open', frame=.18, depth=.02)
box([DOOR_U - .5, R1 - .02, Z], [1.0, 0, 0], [0, T0 - R1 + .04, 0], -1.95 - Z, STONE)
SBV = -5.2                                      # to the monks' other room, now called Saint-Benoit
x = SBV - R0
dw.hole(x - .48, x + .48, Z, Z + 2.05, arch=.35, kind='open', frame=.18, depth=UW - 13.19 + .02)
for w in (dw, de, ds, dn):
    w.build()
poly(Polygon([P[0][0], P[0][3], P[2][3], P[2][0]]).difference(Point(*SE).buffer(SEI - .02)), Z, FLOOR)
for j in range(2):
    for i in range(3):
        vault((P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]), SP_, CR, PLASTER, (.18, .18), 14, (1, 1 if i == 2 else 0, 1 if j == 1 else 0, 1), rise=1.08)
for i in (1, 2):
    column(*P[1][i], Z, SP_ + .02, .19, .36)
for j in range(3):
    for i in range(4):
        if (i in (0, 3) or j in (0, 2)) and not inside_tower(*P[j][i]):
            d = np.array([1. if i == 0 else -1. if i == 3 else 0., 1. if j == 0 else -1. if j == 2 else 0.])
            corbel(*P[j][i], SP_ + .02, np.arctan2(d[1], d[0]), 1.1)
# work is done here : copying, sewing, binding ; and a fire
for u, v, a in ((15.6, -11.1, 0.), (18.9, -11.1, 0.), (22.9, -5.4, -np.pi / 2), (22.9, -7.1, -np.pi / 2)):
    desk(u, v, Z, a + np.pi if a == 0 else a)
table(19.1, -5.3, Z, 2.6, .9, 0.), bench(19.1, -4.5, Z, 2.2), bench(19.1, -6.1, Z, 2.2)
for i, (u, m) in enumerate(((18.2, 28), (18.9, 18), (19.6, 27))):
    bx(u, -5.3, Z + .75, .5, .42, .05, m, .2 * i)
basket(20.15, -5.35, Z + .75, .15, .12, 28), candle(18.55, -5.0, Z + .75), candle(19.9, -5.0, Z + .75)
table(16.1, -8.6, Z, 1.9, .8, np.pi / 2), stool(15.4, -8.4, Z, .2), stool(16.9, -8.9, Z, 1.)
for i in range(4):
    bx(16.05, -9.3 + .02 * i, Z + .75 + .06 * i, .34, .25, .055, (30, 27, 30, 19)[i], .1 * i)
book(16.1, -8.5, Z + .75, np.pi / 2, True, 1.1), rod([16.0, -8.0, Z + .75], [16.0, -8.0, Z + 1.15], .02, WOOD), rod([16.3, -8.0, Z + .75], [16.3, -8.0, Z + 1.15], .02, WOOD), bx(16.15, -8.0, Z + 1.1, .4, .05, .05, WOOD)
for v in (-9.0, -10.4):
    bench(UW + .28, v, Z, 1.3, np.pi / 2)
bx(20.4, -11.9, Z, 1.6, .4, 1.6, WOOD), bx(20.4, -11.9, Z + 1.6, 1.7, .46, .06, WOOD), jug(20.0, -11.9, Z + 1.66), basket(20.7, -11.9, Z + 1.66, .16, .16, 24)

# ---------------------------------------------------------------- upstairs : the dormitory, its roof timbers in sight
z1 = EAVE - .12
A0, A1 = -12.15, 19.2
LOW2 = lambda v: 13.45 if v < -3.2 else iw(v)
di = [room_wall((13.45, A0), (13.45, -3.25), D, z1), room_wall((13.43, -3.25), (iw(A1), A1), D, z1)]
do = room_wall((ie(A1), A1), (ie(A0), A0), D, z1)
for v in (17.6, 13.6, 9.6, 5.6, 1.6):
    W(di[1], (wl(v), v), .72, 5.7, 1.35, arch=.36, wide=.3, drop=.75, rise=.05)
for v in (17.55, 12.85, 8.0, 3.05, -1.95, -6.85):
    E(do, (el(v), v), .78, 4.0, 1.75, arch=.39, wide=.35, drop=.35)
LIB = -7.4                                      # the door of the library
x = LIB - A0
di[0].hole(x - .5, x + .5, D, D + 2.1, arch=.4, kind='open', frame=.2, depth=1.05)
dsw = Wall((ie(A0), A0), (13.45, A0), D, lambda x: e_roof(ie(A0) - x, 0) - .3, mat=PLASTER)
S1(dsw, (18.2, -13.2), .85, 4.3, 2.0, arch=.42, mull=(2, 1), wide=.4, rise=.05)
S1(dsw, (18.2, -13.2), .5, 7.6, 1.0, arch=.25, wide=.2)
dn = Wall((iw(A1), A1), (ie(A1), A1), D, lambda x: e_roof(iw(A1) + x, 0) - .3, mat=PLASTER)
NIGHT = 13.75                                   # the night stair, down to the church
x = NIGHT - iw(A1)
dn.hole(x - .52, x + .52, D, D + 2.15, arch=.45, kind='open', frame=.2, depth=20.98 - A1)
for w in (*di, do, dsw, dn):
    w.build()
deck = Polygon([(13.45, A0), (ie(A0), A0), (ie(A1), A1), (iw(A1), A1), (iw(-3.2), -3.2), (13.45, -3.2)]).difference(HOLE)
poly(deck.difference(Point(*SE).buffer(SEI - .02)), D, WOOD, .6)
for v in np.arange(A0 + 1.6, A1 - .6, 3.05):
    truss((iw(v) if v > -3.2 else 13.45, v), (ie(v), v), E_TOP - .35, z1)
rail((17.6, T1 + .07), (top_u, T1 + .07), D), rail((17.6, T0 - .07), (top_u, T0 - .07), D), rail((17.55, T0 - .07), (17.55, T1 + .07), D)
for u in (17.55, top_u):
    for v in (T0 - .07, T1 + .07):
        box([u - .06, v - .06, D], [.12, 0, 0], [0, .12, 0], 1.05, WOOD)
MATS = (28, 27, 28, 30, 28, 19)


def cell(u, v, side, i, l=2.35, w=2.0):
    """A bed between two low partitions of oak, a stool, a peg for the habit. side : 1 against the east wall, -1 against the west one."""
    a = np.pi if side > 0 else 0.
    e = np.array([-side, 0.])
    bx(u - side * 1.12, v - .35, D + .2, 1.95, .88, .16, WOOD, a), bx(u - side * 1.12, v - .35, D + .36, 1.88, .82, .12, 20, a)
    bx(u - side * 1.35, v - .35, D + .48, 1.4, .92, .05, MATS[i % 6], a), bx(u - side * .35, v - .35, D + .48, .34, .66, .1, 18, a), bx(u - side * .1, v - .35, D, .06, .95, .95, WOOD, a)
    for s in (-1, 1):
        for x in (.15, 1.85):
            bx(u - side * (x + .1), v - .35 + s * .4, D, .07, .07, .4, WOOD)
    stool(u - side * .5, v + .55, D, .3 * i)
    [None, lambda: candle(u - side * .5, v + .55, D + .44), lambda: book(u - side * .5, v + .55, D + .44, .4 * i, i % 2 == 0, .7)][i % 3 if i % 3 else 1]()
    rod([u - side * .02, v + .75, D + 1.72], [u - side * .16, v + .75, D + 1.77], .012, WOOD)
    if i % 2 == 0:
        p, q = [u - side * .09, v + .93, D + 1.7], [u - side * .09, v + .57, D + 1.7]
        cloth(*((q, p) if side < 0 else (p, q)), .03, 1.2, (18, 30)[i // 2 % 2], 3, .04)
    bx(u - side * .3, v + .2, D, .34, .24, .3, WOOD)


def partition(u, v, side, l=2.35):
    bx(u - side * l / 2, v, D, l, .05, 1.65, WOOD), bx(u - side * l / 2, v, D + 1.65, l + .04, .1, .06, WOOD)
    bx(u - side * l, v, D, .1, .1, 1.85, WOOD), turn([u - side * l, v, D + 1.85], [(.05, 0), (.07, .05), (.04, .12), (0, .14)], WOOD, k=8)


i = 0
for v in np.arange(1.35, 17.2, 2.12):
    cell(ie(v), v, 1, i), partition(ie(v), v - 1.06, 1)
    i += 1
partition(ie(v), v + 1.06, 1)
for v in np.arange(3.5, 17.0, 2.12):
    cell(iw(v), v, -1, i), partition(iw(v), v - 1.06, -1)
    i += 1
partition(iw(v), v + 1.06, -1)
for v in (-9.9, -7.7, -5.5):
    i += 1
    cell(ie(v), v, 1, i) if not inside_tower(ie(v) - 1.2, v - .5, SEI + .2) else None
    partition(ie(v), v + 1.0, 1) if v > -9 else None
for v in (-4.6,):
    cell(13.45, v, -1, i + 1), partition(13.45, v - 1.0, -1)
for v in (12.0, 4.6, -5.0):
    lantern(18.2, v, D + 2.6), rod([18.2, v, D + 3.05], [18.2, v, z1 + .1], .006, IRON)
bench(18.2, 8.6, D, 2.0, np.pi / 2), bench(18.2, 15.2, D, 2.0, np.pi / 2), bx(18.4, -10.9, D, 1.5, .5, .52, WOOD), bx(18.4, -10.9, D + .52, 1.55, .55, .05, WOOD)
[bx(18.0 + .4 * k, -10.9, D + .57, .34, .4, .1 + .04 * k, (18, 28, 18)[k]) for k in range(3)]

# ---------------------------------------------------------------- the library, over the room called Saint-Benoit
B0, B1 = -12.75, -4.35
U1, U2 = 5.2, 12.4
sz = lambda v: float(s_roof(8, v)) - .3
z0 = D
SN = Side((12.38, -3.27), (4.25, -3.5), G, lambda x: float(s_roof(8, -3.4)) - .12)      # its outside, on the side of the cloister
SS = Side((4.35, -13.9), (12.2, -13.66), G, lambda x: float(s_roof(8, -13.8)) - .12)
li_n, li_s = Wall((U1, B1), (U2, B1), z0, sz(B1)), Wall((U2, B0), (U1, B0), z0, sz(B0))
for w in (li_n, li_s):
    w.mat = PLASTER
for u in (6.4, 8.3, 10.2):
    SN(li_n, (u, -3.42), .62, 4.45, 1.1, arch=.31, wide=.3, drop=.6, rise=.05)
for u in (6.5, 8.65, 10.8):
    SS(li_s, (u, -13.8), .8, 3.75, 1.75, mull=(2, 2), wide=.32, drop=.35)
le = Wall((U2, B1), (U2, B0), z0, lambda x: sz(B1 - x), mat=PLASTER)
x = B1 - LIB
le.hole(x - .5, x + .5, D, D + 2.1, arch=.4, kind='open', frame=.2, depth=.02)
lw = Wall((U1, B0), (U1, B1), z0, lambda x: sz(B0 + x), mat=PLASTER)
for w in (li_n, li_s, le, lw):
    w.build()
poly([(U1, B0), (U2, B0), (U2, B1), (U1, B1)], D, FLOOR)
# the ground floor's openings, inside of walls/rooms_then.py : a door and a window to the cloister, two doors to the south
for a, b, z, t, ar in ((5.2, 6.12, -2.17, .22, .4), (8.27, 10.1, -2.17, .42, .85), (11.42, 12.1, -1.0, .32, .3)):
    x = lambda u: (12.38 - u) * SN.w.L / 8.13
    SN.w.hole(x(b), x(a), z, t, arch=ar, kind='open' if z < -2 else 'window', frame=.22, depth=.95)
for a, b, t, ar in ((7.47, 8.64, -.36, .14), (5.72, 6.44, -.5, 0.)):
    x = lambda u: (u - 4.35) * SS.w.L / 7.85
    SS.w.hole(x(a), x(b), -2.17, t, arch=ar, kind='open', frame=.22, depth=1.25)
    box([a - .1, -13.98, G], [b - a + .2, 0, 0], [0, .5, 0], -2.17 - G + .01, STONE)
for u in (6.9, 8.8, 10.7):
    truss((u, B0), (u, B1), float(s_roof(8, (B0 + B1) / 2)) - .32, sz(B1), .2)


def press(u, v, a, l, h=2.15, d=.34):
    """Shelves full of books, against a wall ; they open towards a."""
    e, f = rot(a)
    c = np.array([u, v])
    at = lambda x, y: c + f[:2] * x + e[:2] * y
    b = a + np.pi / 2
    bx(*at(0, -d / 2 + .015), D, l, .03, h, WOOD, b)
    for x in np.linspace(-l / 2, l / 2, max(2, int(l / .95) + 1)):
        bx(*at(x, 0), D, .045, d, h, WOOD, b)
    bx(*at(0, 0), D + h, l + .12, d + .1, .08, WOOD, b)
    for k in range(5):
        z = D + .06 + k * (h - .06) / 5
        bx(*at(0, 0), z, l, d, .032, WOOD, b)
        x = -l / 2 + .06
        rng = np.random.default_rng(int(abs(u * 97 + v * 31 + k * 7)))
        while x < l / 2 - .08:
            if rng.random() < .9:
                w, hh = rng.uniform(.03, .075), rng.uniform(.22, .35)
                bx(*at(x + w / 2, .02), z + .032, w, .23, hh, int(rng.choice([30, 30, 30, 19, 27, 24, 28])), b)
                x += w + .004
            else:
                x += .1


for v in (-11.4, -9.15, -6.0):
    press(U1 + .2, v, 0., 2.05)
press(U2 - .2, -10.6, np.pi, 3.4), press(U2 - .2, -5.5, np.pi, 1.7)
for u in (7.4, 9.4):                            # rows of desks between the windows
    table(u, -11.3, D, 1.9, .85, np.pi / 2), book(u, -11.7, D + .75, -np.pi / 2, True, 1.1), book(u + .05, -10.8, D + .75, -np.pi / 2, True, 1.), candle(u - .25, -11.25, D + .75)
    bench(u + .75, -11.3, D, 1.7, np.pi / 2)
desk(8.0, -6.2, D, 0.), desk(9.9, -6.2, D, 0.)
table(8.6, -8.7, D, 2.0, .9, 0.)
turn([8.2, -8.7, D + .75], [(.1, 0), (.11, .02), (.02, .05), (.02, .12), (0, .12)], 26, k=14)
with smooth(60):
    ball(8.2, -8.7, D + .87, .17, 24)            # a globe
for a in (0, 1.05, 2.1):
    turn([8.2, -8.7, D + 1.04], [(.18, -.006), (.184, 0), (.18, .006)], 26, (np.cos(a), np.sin(a), .4), 20)
[bx(9.0 + .02 * k, -8.6, D + .75 + .06 * k, .34, .25, .055, (30, 19, 27, 30)[k], .12 * k) for k in range(4)]
[turn(np.array([8.9 + .08 * k, -9.0, D + .785]), [(0, -.2), (.032, -.2), (.032, .2), (0, .2)], 24, (.2, 1, 0), 8) for k in range(3)]

# ---------------------------------------------------------------- the south-east tower
MARKS = [sum(len(q) for q in kit.V)]
deg = np.radians
DR = np.arctan2(-11.0 + 13.3, 23.0 - 25.6) % (2 * np.pi)     # its doors, towards the range
F0_, F1_ = Z, D
ZP, HH, R = 4.75, 1.45, SE_OUT + .4
out, i0, i1 = [], [], []


def win(a, z, w, h, r, drop, frame=.18):
    o, i = bore(SE, SE_OUT, r, a, w, .95, z, z - drop, h, h + drop + .1, w / 2, .4, set_=.34, glass=GLASS, frame=frame)
    out.append(o)
    return i


for a in (225, 292, 5):
    i0.append(win(deg(a), -.6, .5, 1.25, SE_IN, .35))
RT = 2.95
for a in (215, 270, 325, 25):
    i1.append(win(deg(a), 3.35, .5, .95, RT, .25, .14))
for z, r, ii, dep in ((F0_, SE_IN, i0, 2.1), (F1_, RT, i1, 1.95)):
    link(on_ring(SE, SEI, DR, -1), on_ring(SE, r, DR, -1), .8, z, dep, .35)
    ii.append((DR, .4, z, z + dep, .35))
    ring(SE, SEI, z, CR + .1 if z < 0 else 8.6, PLASTER, DR - 1.15, DR + 1.15, k=60, holes=[(DR, .4, z, z + dep, .35)])
ring(SE, SEI - .02, ZP + HH, 8.6, WOOD, DR - 1.15, DR + 1.15, inside=True, k=60)
ring(SE, SE_OUT, -3.4, ZP, RUBBLE, k=64, holes=out, div=.7)
ring(SE, SE_IN, F0_, 2.4, RUBBLE, inside=True, k=52, holes=i0)
ring(SE, RT, F1_, ZP + HH, PLASTER, inside=True, k=56, holes=i1)
disc = lambda c, r, k=52: [(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, k, endpoint=False)]
poly(disc(SE, SE_IN), F0_, PAVING), poly(disc(SE, SE_IN), 2.4, WOOD, down=True), poly(disc(SE, RT), F1_, WOOD)
for y in np.arange(-SE_IN + .3, SE_IN, .6):
    l = np.sqrt((SE_IN + .02) ** 2 - y * y)
    segment([SE[0] - l, SE[1] + y, 2.4], [SE[0] + l, SE[1] + y, 2.4], .16, .2, WOOD)
t = ZP + HH
with smooth(20):
    turn([*SE, 0], [(SE_OUT, ZP), (R, ZP), (R, t)], RUBBLE, k=64), turn([*SE, 0], [(R + .06, t - .14), (R + .06, t)], STONE, k=64)
for i in range(36):
    e, f = rot(2 * np.pi * i / 36)
    for j, d in enumerate((.2, .3, .4)):
        box(np.array([*SE, ZP - .6 + .2 * j]) + e * (SE_OUT - .05) - f * .1, e * (d + .05), f * .2, .2, STONE)
    if i % 3 == 0:
        box(np.array([*SE, ZP + .5]) + e * (R - .02) - f * .05, e * .035, f * .1, .5, IRON), box(np.array([*SE, ZP + 1.0]) + e * (R - .02) - f * .22, e * .06, f * .44, .13, STONE)
turn([*SE, 0], [(RT, t), (R, t)], STONE, k=64)
SE_APEX = 14.8
rr = lambda z: (R - .36) * (1 - (z - t - .62) / (SE_APEX - t - .62))
with smooth(30):
    zs = np.linspace(t, SE_APEX - .7, 8)
    for za, zb in zip(zs[:-1], zs[1:]):
        for i in range(44):
            a, b = 2 * np.pi * i / 44, 2 * np.pi * (i + 1) / 44
            q = lambda a, z: [SE[0] + rr(z) * np.cos(a), SE[1] + rr(z) * np.sin(a), z]
            quad([q(a, za), q(a, zb), q(b, zb), q(b, za)], WOOD, .9)
for i in range(12):
    e, f = rot(2 * np.pi * i / 12)
    segment(np.array([*SE, t]) + e * (R - .05), np.array([*SE, SE_APEX - .9]) + e * .1, .12, .16, WOOD, div=1.)
for i in range(3):
    e, f = rot(np.pi * i / 3 + .2)
    segment(np.array([*SE, t + .22]) - e * (R - .2), np.array([*SE, t + .22]) + e * (R - .2), .18, .2, WOOD, div=.8)
turn([*SE, t + .1], [(.12, 0), (.12, SE_APEX - t - 1.)], WOOD, k=10, div=1.)
at = lambda a, r: tuple(SE + r * np.array([np.cos(deg(a)), np.sin(deg(a))]))
# below, remedies are prepared
z = F0_
table(*at(300, .5), z, 1.5, .75, .3)
for k, (dx, dy) in enumerate(((-.4, .1), (-.1, -.12), (.15, .15), (.4, -.05))):
    u, v = at(300, .5)
    [lambda u, v: bowl(u, v, z + .75), lambda u, v: jug(u, v, z + .75, .7), lambda u, v: turn([u, v, z + .75], [(.05, 0), (.03, .03), (.07, .1), (.08, .18), (.07, .18), (0, .08)], STONE, k=12), lambda u, v: book(u, v, z + .75, .3, True, .9)][k](u + dx, v + dy)
for a in (60, 95, 185):
    e, f = rot(deg(a))
    for k in range(4):
        zz = z + .5 + .42 * k
        bx(*at(a, SE_IN - .2), zz, .28, 1.15, .035, WOOD, deg(a))
        for j in range(6):
            u, v = np.array(at(a, SE_IN - .2)) + f[:2] * (-.45 + .18 * j)
            s = .8 + .25 * ((j * 3 + k) % 3) / 2
            turn([u, v, zz + .035], [(.045 * s, 0), (.06 * s, .05), (.055 * s, .13 * s), (.035 * s, .16 * s), (.045 * s, .19 * s), (0, .19 * s)], (FLOOR, 24, FLOOR, 18)[(j + k) % 4], k=9)
    for s in (-1, 1):
        bx(*(np.array(at(a, SE_IN - .2)) + f[:2] * s * .59), z, .3, .04, 2.1, WOOD, deg(a))
for y in (-.9, -.3, .3, .9):
    herbs(SE[0] + y, SE[1] + .5, 2.15), herbs(SE[0] + y, SE[1] - .7, 2.15)
stool(*at(330, 1.2), z, .5), basket(*at(250, 1.9), z, .2, .22, 22), bucket(*at(20, 1.9), z)
# above, the prior's chamber
z = F1_
u, v = at(300, 1.75)
bx(u, v, z + .2, 1.95, .95, .2, WOOD, deg(30)), bx(u, v, z + .4, 1.88, .9, .14, 18, deg(30)), bx(u + .15, v + .1, z + .54, 1.45, 1.0, .05, 27, deg(30))
table(*at(200, 1.7), z, 1.2, .65, deg(110)), stool(*at(190, 1.0), z, .4), book(*at(200, 1.7), z + .75, deg(200), True, 1.), stick(*at(212, 1.75), z + .75, .18)
u, v = at(60, 2.4)
bx(u, v, z, .5, 1.1, .5, WOOD, deg(60)), bx(u, v, z + .5, .55, 1.15, .05, WOOD, deg(60)), bench(*at(100, 2.4), z, 1.2, deg(10))

MARKS.append(sum(len(q) for q in kit.V))

# ---------------------------------------------------------------- outside
W.w.build(), W2.w.build(), E.w.build(), S1.w.build(), S0.w.build(), SN.w.build(), SS.w.build()
quad([[14.97, -13.88, G], [14.97, -13.3, G], [14.97, -13.3, TOP(14.97)], [14.97, -13.88, TOP(14.97)]], RUBBLE)
Wall((11.47, 20.23), (11.2, 20.16), G, 4.3, mat=RUBBLE).build()      # joins the range to the corner of the church
Wall((4.26, -3.49), (4.26, -4.3), G, float(s_roof(4.3, -3.6)) - .12, mat=RUBBLE).build()      # and to the corner of the refectory
box([4.2, -4.24, -2.6], [6.4, 0, 0], [0, .8, 0], .716, STONE)      # under the two doors of the warmed room, through the thickness of its wall
for q, m in (([12.38, -7.92, 13.47, -6.88, D], STONE), ([13.15, -5.7, 14.05, -4.7, -2.1], STONE), ([13.2, 19.18, 14.3, 21.0, D], STONE)):        # thresholds
    quad([[q[0], q[1], q[4]], [q[2], q[1], q[4]], [q[2], q[3], q[4]], [q[0], q[3], q[4]]], m)
quad([[12.2, -13.6, G], [12.2, VS, G], [12.2, VS, TOP(12.2)], [12.2, -13.6, TOP(12.2)]], RUBBLE)
quad([[12.38, -13.0, 5.], [12.38, -3.25, 5.], [12.38, -3.25, 5.01], [12.38, -13.0, 5.01]], RUBBLE)
for v in (14.6, 10.7, 5.6, .8, -4.2):           # the buttresses of the east front, as measured
    u = el(v)
    f = Wall((u + .5, v - .48), (u + .5, v + .48), G - .3, 4.9)
    f.build(), f.quoins(False, 4.85), f.quoins(True, 4.85)
    for s in (-1, 1):
        q = [[u - .02, v + s * .48, G - .3], [u + .5, v + s * .48, G - .3], [u + .5, v + s * .48, 4.9], [u - .02, v + s * .48, 5.6]]
        quad(q if s < 0 else q[::-1], RUBBLE)
    quad([[u + .56, v - .53, 4.85], [u + .56, v + .53, 4.85], [u - .02, v + .53, 5.72], [u - .02, v - .53, 5.72]], STONE)
    quad([[u + .56, v - .53, 4.75], [u + .56, v + .53, 4.75], [u + .56, v + .53, 4.85], [u + .56, v - .53, 4.85]], STONE)
# the night stair, inside the church, along the wall of the transept
n, zf = 17, -.22
s0, s1, wv = 14.45, .272, .98
r = (D - zf) / n
box([12.68, 20.96, zf], [s0 - 12.68, 0, 0], [0, wv, 0], D - zf, STONE)
for i in range(n - 1):
    box([s0 + s1 * i, 20.96, zf], [s1 + .02, 0, 0], [0, wv, 0], D - r * (i + 1) - zf, STONE, .5)
end = s0 + s1 * (n - 1)
v = 20.96 + wv - .08
rail((12.75, v), (s0, v), D, .95, WOOD, .15)
segment([s0, v, D + .95], [end, v, zf + r + .95], .13, .09, WOOD)
for u in np.arange(s0 + .1, end, .15):
    baluster(u, v, D - r * (np.floor((u - s0) / s1) + 1), .93 + (r * (1 - ((u - s0) / s1) % 1)))
for u, z in ((s0, D), (end, zf)):
    box([u - .07, v - .07, z], [.14, 0, 0], [0, .14, 0], 1.2, WOOD), turn([u, v, z + 1.2], [(.09, 0), (.09, .03), (.05, .06), (.075, .12), (.05, .19), (0, .21)], WOOD, k=12)


INSIDE = Polygon([(12.6, A0 - .02), (ie(A0) + .02, A0 - .02), (ie(-8.) + .02, -8.), (12.6, -8.)])


def keep(q, c):
    """Where the range and the round tower run into each other, each stops at the wall between them."""
    r = np.hypot(q[..., 0] - SE[0], q[..., 1] - SE[1])
    tower = np.zeros(len(q), bool)
    tower[MARKS[0]:MARKS[1]] = True
    room = shapely.contains_xy(INSIDE, q[..., 0], q[..., 1]).any(1) & (q[..., 2].max(1) < e_roof(c[:, 0], 0))
    return ~(~tower & (r.max(1) < SEI - .03)) & ~(tower & room & (r.max(1) > SEI + .02))


save('east.npz', keep)
