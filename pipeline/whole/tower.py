"""The abbot's tower : three rooms one above the other, and the spiral stair in the thickness of its wall, on the side of the west range,
where the survey still has the hollow of one. It starts from the kitchen, serves the abbot's chamber on the way and the two upper rooms.
The round wall, its floors and its lower door are measured ; the stair's steps, the parapet and the furniture are supposed.
Usage : python3 tower.py <ground.bin>"""
import sys

import tools
from plan import *
from tools import *

wi = lambda v: uw(v) + T_FRONT
L = tools.furniture(sys.argv[1])
C, S = np.array(TOWER), np.array(STAIR)
deg = np.radians
TO_ROOM = np.arctan2(*(C - S)[::-1]) % (2 * np.pi)       # from the stair to the middle of the tower
F0, F1, F2 = T_FLOORS
ZP, H, OVER = 7.2, 1.55, .42                            # the parapet on its corbels
R = T_OUT + OVER
R2 = 3.4                                                # the top room, its wall is thinner

# ---- the stair
flat = np.degrees(TO_ROOM) % 360
first = 130.                                            # well past the door : a steeper start leaves room for the head under the next turn
land = 44.                                              # how far round a landing goes
n1 = 20
sweep = (flat - land / 2 - first) % 360 + 360
steps = [(sweep / n1, (F1 - KITCHEN_Z) / n1)] * (n1 - 1)
steps += [(sweep / n1 + land, (F1 - KITCHEN_Z) / n1)]
at = first + sweep + land                               # where the second flight starts
rise = (F2 - F1) / 24
low = (np.degrees(STAIR_TO_WEST) - 25 - at) % 360
steps += [(low / 4, rise)] * 4 + [(50., rise)]
rest = (flat - land / 2 - (np.degrees(STAIR_TO_WEST) + 25)) % 360 + 360
# narrower at first, for the same reason
tight = 26
wide = (rest - 11 * tight) / 8
steps += [(tight, rise)] * 11 + [(wide, rise)] * 7 + [(wide + land, rise)]
spiral(S, S_IN, KITCHEN_Z, first, steps)
end = np.radians(first + sum(s[0] for s in steps))
disc = lambda c, r, k=48: [(c[0] + r * np.cos(a), c[1] + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, k, endpoint=False)]
poly(disc(S, S_IN), KITCHEN_Z, STONE, .4)
e = np.array([np.cos(end), np.sin(end)])
rail(S + e * .15, S + e * (S_IN - .02), F2, .9)
top = F2 + 2.35
W = .74
ring(S, S_IN, KITCHEN_Z - .02, top, STONE, inside=True, k=48, holes=[
    (STAIR_TO_WEST, W / 2, KITCHEN_Z, KITCHEN_Z + 1.95, .3), (STAIR_TO_WEST, W / 2, STAIR_WEST, STAIR_WEST + 1.95, .3),
    (TO_ROOM, W / 2, F1, F1 + 1.95, .3), (TO_ROOM, W / 2, F2, F2 + 1.95, .3)])
with smooth(40):                                       # a small dome over it, seen from below
    k = 28
    P = lambda t, a: [S[0] + S_IN * np.cos(t) * np.cos(a), S[1] + S_IN * np.cos(t) * np.sin(a), top + .5 * np.sin(t)]
    for i in range(k):
        a, b = 2 * np.pi * i / k, 2 * np.pi * (i + 1) / k
        for t0, t1 in zip(np.linspace(0, np.pi / 2, 6)[:-1], np.linspace(0, np.pi / 2, 6)[1:]):
            quad([P(t0, b), P(t0, a), P(t1, a), P(t1, b)], STONE, 9)
for z, a in ((KITCHEN_Z + 1.75, 335), (F1 + 1.7, 180), (F1 + 3.3, 95), (F2 + 1.75, 330), (-.05, 130)):       # lamps in little niches
    e, f = rot(deg(a))
    p = np.array([*S, z]) + e * (S_IN - .02)
    box(p - e * .14 - f * .09, e * .16, f * .18, .04, STONE)
    turn(p - e * .06 + [0, 0, .04], [(.025, 0), (.045, .025), (.04, .03), (0, .015)], IRON, k=10)
    turn(p - e * .06 + [0, 0, .06], [(.004, 0), (.016, .025), (.009, .06), (0, .09)], 25, k=8)


def slit(a, r_in, z, w=.16, h=1.05, wide=.95):
    return bore(C, T_OUT, r_in, a, w, wide, z, z - .35, h, h + .6, 0, 0, set_=.45, glass=None, frame=.2)


def window(a, r_in, z, w, h, arch=0., wide=1.2, drop=.35, up=.15, mull=True):
    hole = bore(C, T_OUT, r_in, a, w, wide, z, z - drop, h, h + drop + up, arch, arch * wide / w * .8, set_=.34, glass=GLASS)
    e, f = rot(a)
    p = np.array([*C, z]) + e * (np.sqrt(T_OUT ** 2 - w * w / 4) - .4)
    if mull:
        box(p - f * .05, e * .16, f * .1, h - .01, STONE), box(p - f * w / 2 + [0, 0, h * .6], e * .16, f * w, .1, STONE)
    q = np.array([*C, z - .16]) + e * (np.sqrt(T_OUT ** 2 - w * w / 4) - .25)
    box(q - f * (w / 2 + .2), e * .36, f * (w + .4), .16, STONE)
    for s in (-1, 1):                                  # seats in the depth of the wall
        if wide > 1.1:
            k = np.array([*C, 0]) + e * (r_in + .28) + f * s * (wide / 2 - .2 - .05)
            box(k - f * .15 + [0, 0, z - drop], e * .55, f * .3, 0.02, STONE)
    return hole


out, in0, in1, in2 = [], [], [], []
DOOR = deg(94)
for hole, inside in ((bore(C, T_OUT, T_IN, DOOR, 1.05, 1.05, F0, F0, 2.1, 2.1, .45, .45, set_=.5), in0),
                     (slit(deg(200), T_IN, -1.3), in0), (slit(deg(265), T_IN, -1.3), in0), (slit(deg(310), T_IN, -1.3), in0),
                     (window(deg(215), T_IN, 2.35, 1.0, 1.55), in1), (window(deg(300), T_IN, 2.35, 1.0, 1.55), in1),
                     (window(deg(170), R2, 5.95, .7, 1.05, mull=False, wide=1.), in2), (window(deg(232), R2, 5.95, .7, 1.05, mull=False, wide=1.), in2),
                     (window(deg(300), R2, 5.95, .7, 1.05, mull=False, wide=1.), in2)):
    out.append(hole[0]), inside.append(hole[1])
room = (TO_ROOM + np.pi) % (2 * np.pi)
in1.append((room, W / 2, F1, F1 + 1.95, .3))
# The way from the kitchen and the abbot's chamber passes through the round wall ; the hood over the stair, through that of the top room.
away = np.hypot(*(S - C))
side = R2 * np.sin(np.arccos((R2 ** 2 + away ** 2 - (S_IN + .06) ** 2) / (2 * R2 * away)))
in2.append((room, side, F2 - .1, F2 + 2.35, 0.))
way = S + 1.42 * np.array([np.cos(STAIR_TO_WEST), np.sin(STAIR_TO_WEST)]) - C
out.append((np.arctan2(way[1], way[0]) % (2 * np.pi), .85, KITCHEN_Z - .1, STAIR_WEST + 2.3, 0.))
ring(C, T_OUT, -3.2, ZP, RUBBLE, k=72, holes=out, div=.7)
ring(C, T_IN, F0, F1 - .28, RUBBLE, inside=True, k=56, holes=in0)
ring(C, T_IN, F1, F2 - .3, PLASTER, inside=True, k=56, holes=in1)
ring(C, R2, F2, ZP + H, PLASTER, inside=True, k=64, holes=in2)
link(on_ring(S, S_IN, TO_ROOM), on_ring(C, T_IN, room, -1), W, F1, 1.95, .3)
# its bulge on the outside, up to the corbels
ang = np.linspace(0, 2 * np.pi, 97)
a = [x for x in ang if np.hypot(*(S + S_OUT * np.array([np.cos(x), np.sin(x)]) - C)) > T_OUT - .02]
gap = np.argmax(np.diff(a)) if np.diff(a).max() > .1 else -1
a = a[gap + 1:] + [x + 2 * np.pi for x in a[:gap + 1]] if gap >= 0 else a
ring(S, S_OUT, -3.2, ZP, RUBBLE, a[0], a[-1], k=60, holes=[(STAIR_TO_WEST, .62, KITCHEN_Z - .1, STAIR_WEST + 2.3, 0.)])
# in the top room the stair comes out under a little round cap
hood = S_IN + .14
ring(S, hood, F2, top + .02, PLASTER, k=48, holes=[(TO_ROOM, W / 2, F2, F2 + 1.95, .3)])
link(on_ring(S, S_IN, TO_ROOM), on_ring(S, hood, TO_ROOM), W, F2, 1.95, .3)
with smooth(40):
    turn([*S, top + .02], [(hood + .05, -.12), (hood + .05, 0), (hood * .8, .38), (hood * .45, .62), (0, .72)], PLASTER, k=36)

# floors and their beams
for z, r, mat, under in ((F0, T_IN, PAVING, None), (F1, T_IN, FLOOR, .28), (F2, R2, WOOD, .3)):
    from shapely.geometry import Polygon
    d = Polygon(disc(C, r, 64))
    if z == F2:
        d = d.difference(Polygon(disc(S, S_IN - .01)))
    poly(d, z, mat, .5)
    if under:
        poly(disc(C, T_IN, 56), z - under, WOOD, .5, down=True)
        for y in np.arange(-T_IN + .35, T_IN, .62):
            l = np.sqrt(max(0, (T_IN + .02) ** 2 - y * y))
            segment([C[0] - l, C[1] + y, z - under], [C[0] + l, C[1] + y, z - under], .17, .2, WOOD, div=.5)
        segment([C[0], C[1] - T_IN, z - under - .16], [C[0], C[1] + T_IN, z - under - .16], .26, .3, WOOD, div=.5)

# the parapet
b, t = ZP, ZP + H
with smooth(20):
    turn([*C, 0], [(T_OUT, b), (R, b), (R, t)], RUBBLE, k=72, div=.6)
    turn([*C, 0], [(R + .06, t - .14), (R + .06, t)], STONE, k=72)
n = 42
for i in range(n):
    a = 2 * np.pi * i / n
    e, f = rot(a)
    if any(abs((a - deg(w) + np.pi) % (2 * np.pi) - np.pi) < .13 for w in (170, 232, 300)):
        continue
    for j, (d, h) in enumerate(((.2, .22), (.32, .22), (.42, .22))):
        box(np.array([*C, b - .62 + .22 * j]) + e * (T_OUT - .05) - f * .11, e * (d + .05), f * .22, h - .02, STONE)
    if i % 3 == 0:
        box(np.array([*C, b + .5]) + e * (R - .02) - f * .05, e * .035, f * .1, .55, IRON)
        box(np.array([*C, b + 1.05]) + e * (R - .02) - f * .24, e * .06, f * .48, .14, STONE)
        for s in (-1, 1):
            box(np.array([*C, b + .5]) + e * (R - .02) + f * (s * .1 - .05), e * .055, f * .1, .55, STONE)
# the frame of the roof, open above the top room
APEX = 19.2
rr = lambda z: (R - .36) * (1 - (z - t - .62) / (APEX - t - .62))      # just under the slope of roofs.py
with smooth(30):
    zs = np.linspace(t, APEX - .7, 10)
    for z0, z1 in zip(zs[:-1], zs[1:]):
        for i in range(48):
            a, b = 2 * np.pi * i / 48, 2 * np.pi * (i + 1) / 48
            P = lambda a, z: [C[0] + rr(z) * np.cos(a), C[1] + rr(z) * np.sin(a), z]
            quad([P(a, z0), P(a, z1), P(b, z1), P(b, z0)], WOOD, .9)
turn([*C, 0], [(R, t), (R2, t)][::-1], STONE, k=64, div=.6)      # the top of the wall
for i in range(16):
    e, f = rot(2 * np.pi * i / 16)
    segment(np.array([*C, t]) + e * (R - .05), np.array([*C, APEX - .9]) + e * .1, .13, .17, WOOD, div=1.)
for z, q in ((t + .02, R), (t + 3.6, rr(t + 3.6))):
    for i in range(3 if z > t + 1 else 4):
        e, f = rot(np.pi * i / (3 if z > t + 1 else 4) + .3)
        segment(np.array([*C, z + .22]) - e * (q - .15), np.array([*C, z + .22]) + e * (q - .15), .2, .22, WOOD, div=.8)
turn([*C, t + .1], [(.13, 0), (.13, APEX - t - 1.)], WOOD, k=10, div=1.)

# ---- what is in the rooms
bench, table, stool, candle, stick, book, basket, sack, jug, bowl, cup, fire, rod, lantern, desk, loaf, bucket, crate = (L[k] for k in
    ('bench', 'table', 'stool', 'candle', 'stick', 'book', 'basket', 'sack', 'jug', 'bowl', 'cup', 'fire', 'rod', 'lantern', 'desk', 'loaf', 'bucket', 'crate'))
at = lambda a, r, z=0.: (*(C + r * np.array([np.cos(deg(a)), np.sin(deg(a))])), z)
# the lower room : the men who watch the gate
table(C[0] + .1, C[1] - .1, F0, 1.5, .75, .5)
[stool(*at(a, 1.15, F0), deg(a)) for a in (30, 120, 215, 300)]
bowl(C[0] + .3, C[1], F0 + .75), jug(C[0] - .1, C[1] - .1, F0 + .75), stick(C[0] + .55, C[1] + .1, F0 + .75, .16), cup(C[0] - .35, C[1] - .3, F0 + .75), loaf(C[0], C[1] - .35, F0 + .75, .1)
u, v, _ = at(20, 1.75)
bx(u, v, F0 + .2, 1.8, .7, .2, WOOD, deg(110)), bx(u, v, F0 + .4, 1.74, .64, .1, 20, deg(110)), bx(u, v + .2, F0 + .5, 1.2, .66, .04, 28, deg(110))
for i, a in enumerate((140, 147, 154, 161)):           # spears and a shield against the wall
    p, q = np.array(at(a, 2.1, F0)), np.array(at(a, 2.38, F0 + 2.3))
    rod(p, q, .017, WOOD), turn(q, [(.02, 0), (.045, .06), (0, .28)], IRON, k=6)
e, f = rot(deg(172))
p = np.array(at(172, 2.4, F0 + 1.35))
with smooth(60):
    turn(p, [(.36, 0), (.33, .05), (.18, .1), (.06, .11), (.05, .15), (0, .16)], WOOD, -e, 20), turn(p, [(.37, -.01), (.38, .03), (.35, .05)], IRON, -e, 20), turn(p, [(.08, .1), (.05, .17), (0, .18)], IRON, -e, 12)
crate(*at(245, 1.95, F0), .7, .45, .4, deg(155)), bucket(*at(285, 2.0, F0)), sack(*at(330, 2.0, F0))
# the abbot's study
u, v, _ = at(255, 1.15)
bx(*C, F1, 2.6, 2.0, .012, 19, deg(20))
table(C[0] - .2, C[1] - .75, F1, 1.5, .75, deg(-8))
bx(C[0] - .1, C[1] + .0, F1 + .4, .5, .5, .05, WOOD, deg(-8)), bx(C[0] - .07, C[1] + .24, F1, .52, .05, 1.2, WOOD, deg(-8))
[bx(C[0] - .1 + x, C[1] + y, F1, .06, .06, .7, WOOD, deg(-8)) for x in (-.22, .22) for y in (-.22, .2)]
book(C[0] - .2, C[1] - .7, F1 + .75, deg(-8) + np.pi, True, 1.1), stick(C[0] + .4, C[1] - .8, F1 + .75, .2)
[bx(C[0] - .75 + .01 * i, C[1] - .7, F1 + .75 + .06 * i, .3, .22, .055, (30, 19, 27)[i], .12 * i) for i in range(3)]
turn([C[0] + .25, C[1] - .95, F1 + .75], [(.026, 0), (.03, .03), (.015, .045), (.015, .05), (0, .03)], IRON, k=8)
for i, a in enumerate((262, 340, 358)):                # shelves that follow the wall, and their books
    e, f = rot(deg(a))
    for k in range(4):
        z = F1 + .15 + .5 * k
        p = C + e[:2] * 2.12
        bx(*p, z, .3, 1.0 if a != 262 else .9, .035, WOOD, deg(a))
        x = -.42
        while x < .36:
            w, h = .035 + .035 * ((k * 7 + int(x * 40) + i) % 3) / 2, .26 + .09 * ((k * 5 + int(x * 30)) % 4) / 4
            q = p + f[:2] * (x + w / 2)
            bx(*q, z + .035, .22, w, h, (30, 30, 19, 27, 24, 28)[(k * 3 + int(x * 50) + i) % 6], deg(a))
            x += w + .006 + (.09 if (k + int(x * 20)) % 5 == 0 else 0)
    for s in (-1, 1):
        bx(*(C + e[:2] * 2.12 + f[:2] * s * (.52 if a != 262 else .47)), F1, .32, .04, 2.0, WOOD, deg(a))
u, v, _ = at(130, 1.9)
bx(u, v, F1, .55, 1.1, .5, WOOD, deg(130)), bx(u, v, F1 + .5, .6, 1.15, .06, WOOD, deg(130)), bx(u, v, F1, .57, .06, .57, IRON, deg(130))
# a hearth, its flue in the thickness of the wall
a = deg(95)
e, f = rot(a)
p = np.array([*C, F1]) + e * 2.42
for s in (-1, 1):
    box(p + f * (s * .62 - .1) - e * .5, e * .55, f * .2, 1.25, STONE)
box(p - f * .8 - e * .56 + [0, 0, 1.25], e * .62, f * 1.6, .26, STONE)
A = [p - f * .74 - e * .5 + [0, 0, 1.51], p + f * .74 - e * .5 + [0, 0, 1.51], p + f * .42 - e * .12 + [0, 0, 3.83], p - f * .42 - e * .12 + [0, 0, 3.83]]
B = [x + e * d for x, d in zip(A, (.56, .56, .2, .2))]
quad([A[1], A[0], A[3], A[2]], PLASTER), quad([A[0], B[0], B[3], A[3]], PLASTER), quad([B[1], A[1], A[2], B[2]], PLASTER)
box(p - f * .82 - e * .85, e * .9, f * 1.64, .05, STONE), box(p - f * .5 - e * .02, e * .04, f * 1.0, 1.25, IRON)
fire(*(p - e * .28 + [0, 0, .05]), .7)
q = C + e[:2] * 4.05
box([*(q - e[:2] * .35 - f[:2] * .45), t + .6], [*(e[:2] * .7), 0], [*(f[:2] * .9), 0], 3.6, RUBBLE), box([*(q - e[:2] * .42 - f[:2] * .52), t + 4.2], [*(e[:2] * .84), 0], [*(f[:2] * 1.04), 0], .14, STONE)
# the top room : a watcher's, and the abbey's old papers
table(*at(265, 2.3, F2), 1.3, .65, deg(-5)), stool(*at(262, 1.6, F2)), stick(*at(258, 2.2, F2 + .75), .15), book(*at(270, 2.35, F2 + .75), np.pi, True)
for a in (150, 190, 205, 330, 345):
    u, v, _ = at(a, 2.95)
    bx(u, v, F2, .5, .9, .45, WOOD, deg(a)), bx(u, v, F2 + .45, .55, .95, .05, WOOD, deg(a)), bx(u, v, F2, .52, .05, .51, IRON, deg(a))
[turn(np.array(at(190, 2.9, F2 + .5)) + [.05 * i, .07 * i - .2, .035], [(0, -.2), (.032, -.2), (.032, .2), (0, .2)], 24, (1, .3, 0), 8) for i in range(5)]
u, v, _ = at(20, 2.7)
bx(u, v, F2 + .2, 1.8, .75, .2, WOOD, deg(110)), bx(u, v, F2 + .4, 1.74, .7, .1, 20, deg(110)), bx(u, v, F2 + .5, 1.3, .72, .05, 27, deg(110))
import shapely
ROOMS = shapely.Polygon([(wi(-10.) + .02, -10.), (-27.88, -13.58), (-21.3, -13.58), (-21.3, 0), (wi(0), 0)])
save('tower.npz', lambda q, c: ~shapely.contains_xy(ROOMS, q[..., 0], q[..., 1]).any(1) | (np.hypot(q[..., 0] - S[0], q[..., 1] - S[1]).max(1) < S_IN + .02) | (q[..., 2].min(1) > ZP + H - .6))
