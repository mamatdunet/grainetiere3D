"""The west gallery, both floors, from the refectory to the church. Below, the arcades still standing give the measures ; above, a gallery of oak
on the same piers, under the lean-to whose slope the survey has. A straight stair climbs along the church. Usage : python3 gallery.py <ground.bin>"""
import sys

import tools
from plan import *
from tools import *

src = (HERE.parent / 'walls' / 'links.py').read_text()
X = {}
under = "[P(l,zl,-half),P(r,zr,-half),P(r,zr,half),P(l,zl,half)][::-1]"
assert under in src
src = src.replace(under, under[:-6])            # seen from below
exec(compile(src[:src.index('# the last two bays of the west gallery')], 'links.py', 'exec'), X)
L = tools.furniture(sys.argv[1])
bench, stick, book, basket, lantern, rod, sack, bucket = (L[k] for k in ('bench', 'stick', 'book', 'basket', 'lantern', 'rod', 'sack', 'bucket'))
H = .28
V0, V1 = -3.98, 29.42                           # the refectory, the church
SA, NA = (-.0, .36), 25.38                      # where the south and north galleries come in
LOW, UP, MEET = -2.4, U_FLOOR, 1.24
PIERS = [.35, 4.7, 9.3, 13.8, 18.3, 22.95]
f = lambda x, o: (ua(x) + o, x)                 # along the arcade, o towards the garth
nrm = lambda v: (ug(v), v)


def arches(a, b, k):
    """k bays between the middles of two piers."""
    s = np.linspace(a + .27, b - .27, k + 1)
    return [(s[i] + (.085 if i else 0), s[i + 1] - (.085 if i < k - 1 else 0)) for i in range(k)], s[1:-1]


X['S0'] = 0.
for i, (a, b) in enumerate(zip(PIERS, PIERS[1:] + [NA])):
    k = 4 if i < 5 else 2
    ar, cols = arches(a, b if i < 5 else b - .06, k)
    q = lambda x, o, a=a: f(a + x, o)
    X['arcade'](q, [(l - a, r - a) for l, r in ar], MEET, H, b - a)
    X['AX'] = True
    for c in cols:
        X['shaft'](ua(c), c)
    n = 6
    for j in range(n):                           # the low wall they stand on
        p, r = a + (b - a) * j / n, a + (b - a) * (j + 1) / n
        for s in (-1, 1):
            A, B = f(p, s * .4), f(r, s * .4)
            g = [[*A, LOW], [*B, LOW], [*B, -1.2], [*A, -1.2]]
            quad(g if s > 0 else g[::-1], STONE)
        quad([[*f(p, .4), -1.2], [*f(r, .4), -1.2], [*f(r, -.4), -1.2], [*f(p, -.4), -1.2]], STONE)
for v in PIERS:                                 # the piers, and the buttress of each on the garth
    u = ua(v)
    box([u - .33, v - .27, LOW], [.66, 0, 0], [0, .54, 0], MEET - LOW, STONE)
    box([u + .3, v - .24, LOW], [.42, 0, 0], [0, .48, 0], 2.9, STONE)
    p = [[u + .72, v - .24, .5], [u + .72, v + .24, .5], [u + .3, v + .24, 1.0], [u + .3, v - .24, 1.0]]
    quad(p, STONE), quad([p[0], p[3], p[3] - np.array([0, 0, .5]), p[0]], STONE), quad([p[1], p[1], p[2] - np.array([0, 0, .5]), p[2]], STONE)

# the two corners : a wide arch from one gallery to the other, a wall above it up to the roof
for a, b, holes in ((V0, .1, [(V0 + .02, -.28)]), (NA - .33, V1, [(NA + .33, V1 - .25)])):
    top = lambda u, v: g_roof(u, v) - .16
    for s in (1, -1):
        P, Q = f(a, s * H), f(b, s * H)
        w = Wall(P, Q, LOW, lambda x, s=s: top(ua((a + b) / 2) + s * H, (a + b) / 2), mat=STONE) if s > 0 else Wall(Q, P, LOW, lambda x, s=s: top(ua((a + b) / 2) + s * H, (a + b) / 2), mat=PLASTER)
        for l, r in holes:
            z = F0((l + r) / 2) - .02
            x0, x1 = (l - a, r - a) if s > 0 else (b - r, b - l)
            if s > 0:
                w.hole(x0, x1, z, .98, arch=min(.95, (r - l) / 2.6), kind='open', frame=.24, depth=2 * H)
            else:
                w.hole(x0, x1, z, .98, arch=min(.95, (r - l) / 2.6), kind='open', frame=.24, depth=.005)
        w.build()
    for v, s in ((a, -1), (b, 1)):              # its ends
        g = [[*f(v, -H), LOW], [*f(v, H), LOW], [*f(v, H), top(ua(v) + H, v)], [*f(v, -H), top(ua(v) - H, v)]]
        quad(g if s < 0 else g[::-1], STONE)

# the end of the north gallery, whose own bays start further east
a, b = src.index('AX=False;u0,u1=UA+H'), src.index('# the corner itself')
exec(compile(src[a:b], 'links.py', 'exec'), X)
quad([[ua(NA), NA - .1, F0(NA)], [-15.05, NA - .1, F0(NA)], [-15.05, V1, F0(V1)], [ua(V1), V1, F0(V1)]], PAVING)
quad([[ua(V0), V0, F0(V0)], [-16.0, V0, F0(V0)], [-16.0, .1, F0(0)], [ua(0), .1, F0(0)]], PAVING)

# floors
K = np.arange(V0, V1 + .01, (V1 - V0) / 28)
STAIR_U = (-16.7, -20.55)                       # the stair along the church
SV = 28.22
for a, b in zip(K[:-1], K[1:]):
    quad([[ug(a) - .02, a, F0(a)], [ua(a), a, F0(a)], [ua(b), b, F0(b)], [ug(b) - .02, b, F0(b)]], PAVING, .55)
EDGE = lambda v: ua(v) - H                      # the upper floor runs over the arcade, up to the balustrade
inner = lambda v: ua(v) + .22
from shapely.geometry import Polygon
A, B = V0, V1
whole = Polygon([(ug(v) - .02, v) for v in np.linspace(A, B, 40)] + [(ua(v) + (.22 if .1 < v < 25.05 else -H + .02), v) for v in np.linspace(B, A, 160)])
whole = whole.difference(Polygon([(STAIR_U[0] - .9, SV), (STAIR_U[0] + 3, SV), (STAIR_U[0] + 3, V1 + 1), (STAIR_U[0] - .9, V1 + 1)]))
hole = Polygon([(STAIR_U[1], SV), (STAIR_U[0] + .2, SV), (STAIR_U[0] + .2, V1 + .5), (STAIR_U[1], V1 + .5)])
floor = whole.difference(hole)
poly(floor, UP, WOOD, .6)
poly(Polygon([(ug(v) - .02, v) for v in np.linspace(A, B, 40)] + [(ua(v) - H + .02, v) for v in np.linspace(B, A, 160)]).difference(hole), UP - .05, WOOD, .6, down=True)
for v in np.arange(V0 + .3, V1 - .1, .56):      # joists
    u1 = ua(v) - H + .02
    if v > SV - .08:
        u1 = STAIR_U[1]
    segment([ug(v) - .03, v, UP - .05], [u1, v, UP - .05], .13, .17, WOOD, div=.7)
segment([STAIR_U[1], SV - .08, UP - .05], [ua(SV) - H, SV - .08, UP - .05], .18, .24, WOOD)
for v in np.arange(.5, 25., .56):               # their ends, seen from the garth, over the arches
    box([ua(v) + H - .02, v - .065, UP - .19], [.2, 0, 0], [0, .13, 0], .14, WOOD)
for a, b in zip(PIERS, PIERS[1:] + [25.05]):
    k = 5
    for j in range(k):
        p, q = a + (b - a) * j / k, a + (b - a) * (j + 1) / k
        segment([ua(p) + .22, p, UP + .02], [ua(q) + .22, q, UP + .02], .06, .2, WOOD)

# the oak gallery : a post on each pier and one between, braces, turned balusters
plate = lambda v: g_roof(ua(v), v) - .3
posts = []
for a, b in zip(PIERS, PIERS[1:] + [25.05]):
    posts += [a, (a + b) / 2] if b - a > 3 else [a]
posts[0] = .2
posts.append(24.96)
for v in posts:
    u = ua(v) + .06
    with smooth(50):
        box([u - .1, v - .1, UP], [.2, 0, 0], [0, .2, 0], 1.02, WOOD)
        turn([u, v, UP + 1.02], [(.098, 0), (.075, .06), (.085, .12), (.07, .2), (.066, 1.1), (.085, 1.2), (.07, 1.25)], WOOD, k=14)
    box([u - .1, v - .1, UP + 2.27], [.2, 0, 0], [0, .2, 0], plate(v) - UP - 2.27, WOOD)
for a, b in zip(posts[:-1], posts[1:]):
    p, q = np.array([ua(a) + .06, a]), np.array([ua(b) + .06, b])
    rail(p, q, UP, .95, WOOD, .15)
    segment([*p, plate(a) + .02], [*q, plate(b) + .02], .2, .24, WOOD)
    d = (q - p) / np.linalg.norm(q - p)
    for s, e in ((p, d), (q, -d)):             # curved braces that make an arch of each bay
        t = np.linspace(0, np.pi / 2, 7)
        l, z0 = np.linalg.norm(q - p) / 2 - .02, plate(a) - .22
        pts = [[*(s + e * (.08 + (l - .08) * (1 - np.cos(x)))), z0 - .62 * (1 - np.sin(x)) + .1] for x in t]
        curve(pts, .11, .13, WOOD)
for v in np.arange(V0 + .25, V1, .52):          # rafters
    u0, u1 = ug(v) - .02, ua(v) + .55
    if v < .1 or v > 25.05:
        u1 = ua(v) - H + .02
    segment([u0, v, g_roof(u0, v) - .14], [u1, v, g_roof(u1, v) - .14], .1, .13, WOOD, div=.8)

# the ends : the refectory, the church ; seen from the gallery
w = Wall((ug(V1) - .02, V1 - .03), (-14.9, V1 - .03), LOW, lambda x: min(g_roof(ug(V1) + x, V1), 4.25 if x > 4.6 else 9) - .15, mat=RUBBLE)
w.build()
w = Wall((ua(V0) - H, V0 + .03), (ug(V0) - .02, V0 + .03), UP, lambda x: g_roof(ua(V0) - H - x, V0) - .15, mat=PLASTER)
w.build()

# the stair : seventeen steps of stone, a rail of oak
n = 18
z0, dz, du = F0(28.8), (UP - F0(28.8)) / n, (STAIR_U[1] - STAIR_U[0]) / (n - 1)
for i in range(n - 1):
    u = STAIR_U[0] + du * i
    box([u + du, SV, LOW], [-du + .025, 0, 0], [0, V1 - SV, 0], z0 + dz * (i + 1) - LOW, STONE)
g = lambda u: z0 + dz + (u - STAIR_U[0]) / du * dz
P, Q = np.array([STAIR_U[0] - .1, SV + .07]), np.array([STAIR_U[1], SV + .07])
segment([*P, g(P[0]) + .95], [*Q, g(Q[0]) + .95], .11, .08, WOOD)
for u in np.arange(P[0], Q[0], -.15):
    baluster(u, SV + .07, g(u) - .06, .95)
box([P[0] - .07, P[1] - .07, z0], [.14, 0, 0], [0, .14, 0], 1.35, WOOD)
turn([*P, z0 + 1.35], [(.09, 0), (.09, .03), (.05, .06), (.075, .12), (.05, .19), (0, .21)], WOOD, k=12)
rail((STAIR_U[1] + .05, SV - .04), (ua(SV) - H, SV - .04), UP, .95, WOOD, .15)
box([STAIR_U[1] - .0, SV - .11, UP], [.14, 0, 0], [0, .14, 0], 1.1, WOOD)

# benches, a lantern at each end, and what one reads there
for v in (6.4, 10.2, 16.4, 19.6):
    bench(ug(v) + .3, v, UP, 1.6, np.pi / 2)
book(ug(10.2) + .3, 10.5, UP + .45, np.pi / 2, True)
for v in (-2.0, 8.2, 15.4, 25.6):
    lantern(ug(v) + 2.0, v, UP + 2.25), rod([ug(v) + 2.0, v, UP + 2.7], [ug(v) + 2.0, v, g_roof(ug(v) + 2.0, v) - .2], .006, IRON)
basket(ug(23.2) + .35, 23.4, UP, .22, .25, 28), sack(ug(24.0) + .4, 24.1, UP)
# the well of the garth : its coping, the hoop, the pulley, the bucket
W0 = L['gz'](-10.8, 10.2)
with smooth(40):
    turn([-10.8, 10.2, W0], [(1.0, -.4), (1.0, .66), (1.06, .68), (1.06, .84), (1.0, .88), (.66, .88), (.62, .84), (.62, .2)], STONE, k=28, div=.4)
turn([-10.8, 10.2, W0], [(.63, .24), (0, .24)], IRON, k=24)
curve([[-10.8 - .82 * np.cos(a), 10.2, W0 + 1.55 + .82 * np.sin(a)] for a in np.linspace(0, np.pi, 15)], .05, .05, IRON)
for s_ in (-1, 1):
    rod([-10.8 + s_ * .82, 10.2, W0 + .85], [-10.8 + s_ * .82, 10.2, W0 + 1.57], .028, IRON)
turn([-10.8, 10.15, W0 + 2.16], [(0, 0), (.11, 0), (.08, .05), (.11, .1), (0, .1)], WOOD, axis=(0, 1, 0), k=14)
rod([-10.8, 10.2, W0 + 1.16], [-10.8, 10.2, W0 + 2.3], .011, 23), bucket(-10.8, 10.2, W0 + .9)
# The first arch rests on the wall of the refectory, over its door : nothing of it comes down in front.
save('gallery.npz', lambda q, c: ~((q[..., 1].max(1) < -3.7) & (q[..., 2].max(1) < 1.05) & (q[..., 0].min(1) > -16.6) & (q[..., 0].max(1) < -15.4) & (q[..., 2].max(1) > -1.9)))
