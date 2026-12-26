"""The people and the animals of the rebuilt abbey: invented figures, modelled on nobody.

Each is a volume written as a distance to its surface (robe, folds, sleeves), turned into triangles; the hands are laid on them (hands.py),
the heads come from heads.py. x to the right, y ahead, z up, in metres, feet at the origin. Bodies and heads are apart, to be mixed.
  python3 figures.py <folder> [name...]      writes <folder>/<name>.npz: v, n, f, uv (place on the skins), m (material), b (moving part), w (how much)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from skimage.measure import marching_cubes

MAIN, SKIN, HAIR, SECOND, LEATHER, WOOD, IRON, PAGE, DARK, STRAW, LIPS = range(11)
BODY, RIGHT, LEFT, FOOT_R, FOOT_L, HEAD = range(6)
A = lambda *p: np.array(p, 'f4')


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blend(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def dig(a, b, k):
    return -blend(-a, b, k)


def limb(P, a, b, r0, r1=None):
    r1 = r0 if r1 is None else r1
    a, b = np.asarray(a, 'f4'), np.asarray(b, 'f4')
    d = b - a
    t = np.clip(((P - a) @ d) / max(d @ d, 1e-9), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)


def egg(P, c, r):
    r = np.asarray(r, 'f4')
    q = (P - np.asarray(c, 'f4')) / r
    k = np.linalg.norm(q, axis=-1)
    return k * (k - 1) / np.maximum(np.linalg.norm(q / r, axis=-1), 1e-6)


def block(P, c, h, r=.01, turn=None):
    q = P - np.asarray(c, 'f4')
    if turn is not None:
        q = q @ turn
    q = np.abs(q) - (np.asarray(h, 'f4') - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r


def tilt(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], 'f4')


class Figure:
    """Pieces: a distance, a material, a moving part and how much each point of it moves."""

    def __init__(self, low, high, cell):
        self.low, self.cell = np.array(low, 'f4'), cell
        n = np.ceil((np.array(high) - low) / cell).astype(int) + 1
        g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).astype('f4')
        self.P = self.low + g * cell
        self.pieces = []
        self.thin = []       # too fine for the grid: (vertices, triangles, material, part)
        self.hands = []      # laid whole on the rest: (wrist, towards, palm, side, curl, part, weight)

    def add(self, d, material, part=BODY, weight=None, k=0.):
        self.pieces.append([d.astype('f4'), material, part, weight, k])

    def mesh(self):
        whole = None
        for d, *_, k in self.pieces:
            whole = d if whole is None else (blend(whole, d, k) if k else np.minimum(whole, d))
        v, f, _, _ = marching_cubes(whole, 0)
        i = np.clip(np.round(v).astype(int), 0, np.array(whole.shape) - 1)
        near = np.stack([piece[0][tuple(i.T)] for piece in self.pieces], 1).argmin(1)
        v = self.low + v * self.cell
        m = np.array([piece[1] for piece in self.pieces])[near]
        b = np.array([piece[2] for piece in self.pieces])[near]
        w = np.zeros(len(v), 'f4')
        for j, piece in enumerate(self.pieces):
            if piece[2] != BODY:
                on = near == j
                w[on] = 1 if piece[3] is None else piece[3](v[on])
        return v.astype('f4'), f.astype('u4'), m, b, w


# ---- cloth
HEM = [(0.03, .275, .25), (.25, .245, .225), (.55, .21, .19), (.85, .19, .165), (1.0, .172, .14), (1.12, .178, .14), (1.3, .2, .135), (1.40, .195, .115), (1.47, .14, .09), (1.52, .07, .065)]


def folds(x, y, z, strength, seed=0):
    """Round pleats and sharp hollows between them, that wander a little on their way down."""
    r = np.random.default_rng(seed)
    p = r.uniform(0, 6.28, 9)
    a = np.arctan2(x, y) + .07 * np.sin(3.3 * z + p[6]) + .035 * np.sin(7.9 * z + p[7])
    pleat = lambda k, q: 1 - 2 * np.abs(np.sin(.5 * k * a + q)) ** .75
    s = pleat(9, p[0] + .5 * z) * .5 + pleat(14, p[1] - .7 * z) * .36 * (.6 + .4 * np.sin(2 * z + p[8])) + pleat(23, p[2] + 1.1 * z) * .17
    return -strength * s


def robe(P, rows=HEM, lift=0., centre=lambda z: 0 * z, hem=.03, folded=.024, waist=1.02, seed=0, scapular=True, belt=None):
    """A long garment, by its half widths at each height; lift: how much the whole goes down."""
    z = P[..., 2] + lift
    rows = np.array(rows, 'f4')
    a, b = np.interp(z, rows[:, 0], rows[:, 1]), np.interp(z, rows[:, 0], rows[:, 2])
    x, y = P[..., 0], P[..., 1] - centre(z)
    d = (np.sqrt((x / a) ** 2 + (y / b) ** 2 + 1e-9) - 1) * np.minimum(a, b)
    fall = step(waist + .06, .2, z) * .9 + .1 * step(1.45, 1.1, z)
    d = d - folds(x, y, z, folded, seed) * fall
    if scapular:
        d = d - .009 * step(.165, .15, np.abs(x)) * step(.22, .26, z)
    if belt is not None:
        d = d + .012 * np.exp(-((z - waist) / .02) ** 2)
    d = np.maximum(d, hem - z)
    return np.maximum(d, z - rows[-1, 0])


def bent(P, height, angle, soft=.18):
    """Where points were before the back bent forward, above a height."""
    if not angle:
        return P
    t = step(height - soft, height + soft, P[..., 2] + .25 * np.abs(P[..., 1])) * angle
    y, z = P[..., 1], P[..., 2] - height
    Q = P.copy()
    Q[..., 1] = y * np.cos(t) - z * np.sin(t)
    Q[..., 2] = height + y * np.sin(t) + z * np.cos(t)
    return Q


def bend(p, height, angle):
    x, y, z = p
    z -= height
    return A(x, y * np.cos(angle) + z * np.sin(angle), height - y * np.sin(angle) + z * np.cos(angle))


def elbow(a, b, side, upper=.29, lower=.27, out=A(.55, -.45, -.6)):
    d = b - a
    l = min(np.linalg.norm(d), upper + lower - .004)
    k = (upper ** 2 - lower ** 2 + l * l) / (2 * l)
    h = np.sqrt(max(upper ** 2 - k * k, 0))
    d = d / np.linalg.norm(b - a)
    o = out * A(side, 1, 1)
    o = o - d * (o @ d)
    return a + d * k + o / np.linalg.norm(o) * h


def arm(F, shoulder, wrist, side, to=None, wide=1., cloth=MAIN, k=.05, out=None, curl=.5, palm=A(0, 0, -1), hands=True, moving=True, grip=None):
    """A sleeve from the shoulder to the wrist, wide open, and the hand coming out of it.
    grip: (a point of a handle, its direction) that the hand closes on, instead of the place of the wrist."""
    if grip is not None:
        point, axis = np.asarray(grip[0], 'f4'), np.asarray(grip[1], 'f4')
        axis = axis / np.linalg.norm(axis)
        to = np.asarray(to, 'f4') - axis * (np.asarray(to, 'f4') @ axis)
        to = to / np.linalg.norm(to)
        palm = np.cross(axis, to) * np.sign(np.cross(axis, to) @ palm)
        wrist = point - to * .083 - palm * .031
    e = elbow(shoulder, wrist, side, **({} if out is None else {'out': out}))
    part = RIGHT if side > 0 else LEFT
    axis = e - shoulder
    weight = (lambda v: step(.12, .85, (v - shoulder) @ axis / (axis @ axis))) if moving else (lambda v: 0 * v[:, 0])
    l = wrist - e
    l = l / np.linalg.norm(l)
    P = F.P
    ripple = .004 * np.sin(P[..., 0] * 90 + P[..., 2] * 70) * np.sin(P[..., 1] * 60 - P[..., 2] * 45)
    d = blend(limb(P, shoulder, e, .078, .066 * wide), limb(P, e, wrist, .062 * wide, .066 * wide), .04) + ripple
    if wide > 1.1:      # the edge hangs
        d = blend(d, limb(P, wrist - l * .06, wrist - l * .05 + A(0, 0, -.07), .045, .03), .04)
    d = np.maximum(d, (P - wrist) @ l)
    inside = np.maximum(limb(P, e + l * .1, wrist + l * .1, .04 * wide, .056 * wide), -((P - e) @ l) + .1)
    d = np.maximum(d, -inside)
    F.add(d, cloth, part, weight, k)
    if hands:
        F.hands.append((wrist - l * .012, l if to is None else np.asarray(to, 'f4'), palm, side, curl, part, weight))
    return e


def cowl(P, neck, lean=0.):
    """The hood, thrown back on the shoulders."""
    q = (P - neck) @ tilt(-lean)
    r = np.hypot(q[..., 0] / 1.15, q[..., 1] + .005)
    ring = np.hypot(r - .088, (q[..., 2] + .035 - .035 * np.sin(np.arctan2(-q[..., 1], np.abs(q[..., 0])))) * .85) - .036
    back = egg(q, (0, -.125, -.075), (.115, .06, .12))
    cape = np.maximum((np.sqrt((q[..., 0] / (.12 - .75 * np.minimum(q[..., 2], 0))) ** 2 + (q[..., 1] / (.1 - .42 * np.minimum(q[..., 2], 0))) ** 2) - 1) * .13, np.maximum(-q[..., 2] - .15, q[..., 2] + .01))
    return blend(blend(ring, back, .05), cape, .03)


def feet(F, spread=.085, y=.05, toes=.03):
    for side, part in ((1, FOOT_R), (-1, FOOT_L)):
        x = side * spread
        d = blend(limb(F.P, (x, y - .09, .045), (x + side * toes * .5, y + .09, .035), .04, .036), limb(F.P, (x, y - .07, .06), (x, y - .07, .16), .038), .03)
        F.add(np.maximum(d, .004 - F.P[..., 2]), LEATHER, part)


NECK, SHOULDER = A(0, .005, 1.50), .165


def standing(name, angle=0., scapular=True, seed=0, rows=HEM, belt=None, cowled=True, low=(-.6, -.55, -.01), high=(.6, .95, 1.62), cell=.0105, hip=.98, foot=True, cloth=MAIN):
    F = Figure(low, high, cell)
    Q = bent(F.P, hip, angle)
    F.add(robe(Q, rows, seed=seed, scapular=scapular, belt=belt), cloth)
    neck = bend(NECK, hip, angle)
    if cowled:
        F.add(cowl(Q, NECK), MAIN, k=.02)
    if foot:
        feet(F)
    F.neck, F.lean = neck, angle
    F.shoulders = [bend(A(s * SHOULDER, -.01, 1.405), hip, angle) for s in (1, -1)]
    return F


def seated(name, seat=.46, angle=0., seed=0, scapular=True, high_z=1.32, ahead=.95):
    F = Figure((-.55, -.45, -.01), (.55, ahead, high_z), .0105)
    P, drop = F.P, .96 - (seat + .06)
    Q = bent(P, seat + .12, angle)
    top = np.maximum(robe(Q, lift=drop, folded=.004, seed=seed, scapular=scapular, hem=.86), 0 * P[..., 0] - 9)
    F.add(top, MAIN)
    for s in (1, -1):
        hip, knee, foot = A(s * .085, -.02, seat + .1), A(s * .125, .44, seat + .075), A(s * .125, .45, .1)
        F.add(limb(P, hip, knee, .108, .078) - folds(P[..., 0] * 3, P[..., 2], P[..., 1] * 5, .004, 5), MAIN, k=.05)
        F.add(limb(P, knee, foot, .076, .085), MAIN, k=.05)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    # The robe hangs from the knees, and is stretched between them.
    front = block(P, (0, .43, (seat + .04) / 2 + .01), (.2, .075, (seat + .04) / 2 - .01), .06) - folds(x * 1.0, y - .43, z * 2, .013, seed) * step(seat, .1, z)
    F.add(np.maximum(front, .035 - z), MAIN, k=.05)
    F.add(block(P, (0, .2, seat + .055), (.15, .24, .055), .05), MAIN, k=.05)
    F.add(np.maximum(block(P, (0, -.02, seat + .04), (.21, .17, .07), .06), seat - z), MAIN, k=.06)
    F.add(cowl(Q, NECK - A(0, 0, drop)), MAIN, k=.02)
    feet(F, .125, .5)
    F.neck, F.lean = bend(NECK - A(0, 0, drop), seat + .12, angle), angle
    F.shoulders = [bend(A(s * SHOULDER, -.01, 1.405 - drop), seat + .12, angle) for s in (1, -1)]
    return F


def book(F, c, lean, part=BODY, size=(.13, .09), thick=.012):
    """Open: two pages that swell towards the middle."""
    turn = tilt(lean)
    q = (F.P - np.asarray(c, 'f4')) @ turn
    F.add(block(q, (0, 0, -.008), (size[0] + .008, size[1] + .008, .007), .004), LEATHER, part)
    swell = .012 * np.sin(np.clip(np.abs(q[..., 0]) / size[0], 0, 1) * 3.1) + .004
    F.add(block(q - np.stack([0 * swell, 0 * swell, swell], -1) * .5, (0, 0, .006), (*size, .011), .003), PAGE, part)


def tool(F, a, b, r, material=WOOD, part=RIGHT):
    F.add(limb(F.P, a, b, r), material, part)


def held(F, k=0):
    """Between the thumb and the first finger of a hand already laid."""
    from hands import hand
    wrist, to, palm, side, curl, *_ = F.hands[k]
    return hand(wrist, to, palm, side, curl)[3]


def spun(F, centres, radii, material, part=RIGHT, flat=1.):
    """A thin thing round a line: its radius at each point; flat: how thin it is one way."""
    c, sides = np.array(centres, float), 8
    d = c[-1] - c[0]
    d = d / np.linalg.norm(d)
    x = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0])
    x = x / np.linalg.norm(x)
    y = np.cross(d, x)
    a = np.arange(sides) * 2 * np.pi / sides
    ring = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y * flat
    v = (c[:, None] + np.array(radii)[:, None, None] * ring).reshape(-1, 3)
    f = [t for i in range(len(c) - 1) for j in range(sides) for p, q in [(i * sides + j, i * sides + (j + 1) % sides)] for t in ((p, q, q + sides), (p, q + sides, p + sides))]
    F.thin.append((v, np.array(f), material, part))


# ---- the bodies
def walk():
    F = standing('walk', seed=1)
    R, L = F.shoulders
    arm(F, R, A(-.05, .215, 1.1), 1, wide=1.25, hands=False, moving=False)
    arm(F, L, A(.05, .235, 1.085), -1, wide=1.25, hands=False, moving=False)
    F.add(limb(F.P, (-.13, .2, 1.09), (.13, .2, 1.1), .062, .062), MAIN, k=.05)
    return F


def reader():
    F = standing('reader', seed=2)
    R, L = F.shoulders
    arm(F, R, A(.13, .27, 1.17), 1, to=(-.5, .6, .35), wide=1.25, palm=A(0, 0, 1), moving=False)
    arm(F, L, A(-.13, .27, 1.17), -1, to=(.5, .6, .35), wide=1.25, palm=A(0, 0, 1), moving=False)
    book(F, (0, .36, 1.24), .6)
    return F


def talker():
    F = standing('talker', seed=3)
    R, L = F.shoulders
    arm(F, R, A(.2, .33, 1.2), 1, to=(.15, .8, .5), wide=1.25, palm=A(-.3, 0, 1), curl=.15)
    arm(F, L, A(-.03, .215, 1.06), -1, to=(1, .1, 0), wide=1.25, moving=False)
    return F


def sweeper():
    F = standing('sweeper', .16, seed=4, belt=1)
    R, L = F.shoulders
    top, end = A(.1, .2, 1.36), A(-.12, .78, .05)
    d = end - top
    a, b = top + d * .1, top + d * .42
    arm(F, R, a, 1, to=(-.6, .5, -.1), wide=1.05, curl=.78, palm=A(0, .5, -1), grip=(a, d))
    arm(F, L, b, -1, to=(.6, .5, -.2), wide=1.05, curl=.78, palm=A(0, .5, -1), grip=(b, d))
    tool(F, top, top + d * .84, .0125)
    u = d / np.linalg.norm(d)
    q = (F.P - (top + d * .8))
    t = q @ u
    r = np.linalg.norm(q - t[..., None] * u, axis=-1)
    fan = np.maximum(np.maximum(r - .028 - .3 * np.maximum(t, 0) + .006 * np.sin(np.arctan2(q[..., 0], q[..., 2]) * 14), -t), t - .22)
    F.add(np.maximum(fan, .005 - F.P[..., 2]), STRAW, RIGHT)
    return F


def digger():
    F = standing('digger', .52, seed=5, belt=1, scapular=False, high=(.6, 1.15, 1.55))
    R, L = F.shoulders
    top, end = A(.12, .4, 1.08), A(-.04, 1.0, .06)
    d = end - top
    arm(F, R, top, 1, to=(-.6, .6, -.1), curl=.78, palm=A(0, .3, -1), grip=(top + d * .06, d))
    arm(F, L, top, -1, to=(.6, .5, -.2), curl=.78, palm=A(0, .3, -1), grip=(top + d * .45, d))
    tool(F, top, end, .0135)
    F.add(block(F.P, end + A(0, -.07, -.01), (.075, .085, .006), .004, tilt(.45)), IRON, RIGHT)
    return F


def cook():
    F = standing('cook', .14, seed=6, belt=1, scapular=False)
    R, L = F.shoulders
    arm(F, R, A(.12, .4, 1.02), 1, to=(-.3, .8, -.25), curl=.85, palm=A(-1, 0, -.2), grip=(A(.082, .499, 1.02), A(-.06, .07, -.22)))
    arm(F, L, A(-.17, .4, .97), -1, to=(.5, .7, -.2), curl=.4)
    # The apron, and a long spoon.
    P = F.P
    F.add(np.maximum(robe(bent(P, .98, .14), seed=6, scapular=False, folded=.012) - .013, np.maximum(np.maximum(np.abs(P[..., 0]) - .19, -P[..., 1]), np.maximum(P[..., 2] - 1.04, .32 - P[..., 2]))), SECOND)
    tool(F, A(.09, .49, 1.05), A(.03, .56, .83), .008)
    return F


def bearer():
    F = standing('bearer', .05, seed=7, belt=1, scapular=False)
    R, L = F.shoulders
    arm(F, R, A(.2, .33, .98), 1, to=(-.75, .5, -.1), curl=.7, palm=A(0, 0, 1), moving=False)
    arm(F, L, A(-.2, .33, .98), -1, to=(.75, .5, -.1), curl=.7, palm=A(0, 0, 1), moving=False)
    P = F.P
    q = P - A(0, .38, 1.02)
    r = np.hypot(q[..., 0] / 1.25, q[..., 1])
    a = np.arctan2(q[..., 0], q[..., 1])
    wall = np.abs(r - (.12 + .2 * (q[..., 2] + .1))) - .009 - .003 * np.sin(a * 26 + np.floor(q[..., 2] / .02) * 3.14)
    F.add(np.maximum(np.minimum(wall, np.maximum(r - .125, q[..., 2] + .085)), np.abs(q[..., 2]) - .1), STRAW)
    rng = np.random.default_rng(3)
    d = None
    for _ in range(16):
        x, y = rng.uniform(-.11, .11), rng.uniform(-.09, .09)
        e = egg(P, (x, .38 + y, 1.075 + rng.uniform(0, .035)), rng.uniform(.03, .045, 3))
        d = e if d is None else np.minimum(d, e)
    F.add(d, SECOND)
    return F


def sitter(name, right, left, angle=0., seed=0, rest=None, **more):
    F = seated(name, angle=angle, seed=seed, **more)
    R, L = F.shoulders
    arm(F, R, A(*right[0]), 1, to=right[1], wide=1.2, **right[2])
    arm(F, L, A(*left[0]), -1, to=left[1], wide=1.2, **left[2])
    if rest:
        rest(F)
    return F


def sit_book():
    return sitter('sit_book', ((.14, .3, .74), (-.45, .7, .3), dict(palm=A(0, 0, 1), moving=False)), ((-.14, .3, .74), (.45, .7, .3), dict(palm=A(0, 0, 1), moving=False)), .08, 11, lambda F: book(F, (0, .4, .8), .65))


def sit_rest():
    return sitter('sit_rest', ((.1, .22, .67), (-.8, .5, -.15), dict(moving=False)), ((-.1, .26, .69), (.8, .4, -.15), dict(moving=False)), .06, 12)


def sit_write():
    def quill(F):
        p = held(F)
        up = A(.03, -.055, .15)
        spun(F, [p - up * .32, p - up * .2, p + up * .3, p + up * .6], [.0006, .002, .0022, .0018], PAGE)
        spun(F, [p + up * q for q in (.35, .45, .7, 1., 1.2, 1.3)], [.002, .009, .013, .012, .007, .001], PAGE, flat=.12)
    return sitter('sit_write', ((.17, .36, .83), (-.5, .8, -.1), dict(curl=.5, palm=A(-.5, 0, -1))), ((-.18, .4, .8), (.5, .8, -.1), dict(curl=.2, moving=False)), .2, 13, quill)


def sit_eat():
    def spoon(F):
        p, d = held(F), A(-.12, .06, .01)
        spun(F, [p - d * .45, p, p + d * .6], [.005, .0035, .0035], WOOD)
        spun(F, [p + d * q for q in (.55, .62, .75, .9, 1., 1.03)], [.003, .010, .017, .017, .010, .001], WOOD, flat=.45)
    return sitter('sit_eat', ((.17, .32, .84), (-.6, .7, -.05), dict(curl=.5, palm=A(-.4, 0, -1))), ((-.17, .38, .8), (.5, .8, -.1), dict(curl=.4, moving=False)), .12, 14, spoon)


def kneeler():
    F = Figure((-.5, -.75, -.01), (.5, .65, 1.2), .0105)
    P, drop = F.P, .48
    z = P[..., 2]
    Q = bent(P, .5, .1)
    rows = [(.48, .25, .24), (.7, .235, .22), (.9, .195, .175), *HEM[4:]]
    F.add(robe(Q, rows, lift=drop, hem=.485, folded=.014, seed=21), MAIN)
    back = block(P, (0, -.24, .06), (.2, .36, .11), .09) - folds(P[..., 0], P[..., 1] + .24, z, .014, 22)
    F.add(np.maximum(back, .006 - z), MAIN, k=.1)
    for s in (1, -1):
        F.add(limb(P, (s * .08, -.52, .05), (s * .09, -.64, .06), .036), LEATHER)
    F.add(cowl(Q, NECK - A(0, 0, drop)), MAIN, k=.02)
    F.neck, F.lean = bend(NECK - A(0, 0, drop), .5, .1), .1
    R, L = [bend(A(s * SHOULDER, -.01, 1.405 - drop), .5, .1) for s in (1, -1)]
    F.shoulders = [R, L]
    # The palms joined, the fingers up.
    arm(F, R, A(.035, .3, .8), 1, to=(-.08, .35, 1), wide=1.25, curl=0, palm=A(-1, 0, 0), moving=False, out=A(.9, -.2, -.6))
    arm(F, L, A(-.035, .3, .8), -1, to=(.08, .35, 1), wide=1.25, curl=0, palm=A(1, 0, 0), moving=False, out=A(.9, -.2, -.6))
    return F


TUNIC = [(.42, .235, .21), (.7, .205, .18), (.9, .185, .16), (1.0, .165, .135), (1.12, .172, .135), (1.3, .195, .13), (1.40, .185, .11), (1.47, .13, .085), (1.52, .07, .065)]


def legs(F, r=.06):
    for s, part in ((1, FOOT_R), (-1, FOOT_L)):
        low = lambda v: step(.75, .1, v[:, 2])
        F.add(limb(F.P, (s * .085, 0, .8), (s * .085, -.01, .1), r + .02, .042), SECOND, part, low)


def pilgrim():
    F = standing('pilgrim', .03, scapular=False, rows=TUNIC, belt=1, cowled=False, seed=31, high=(.6, .7, 1.75))
    F.pieces[0][0] = np.maximum(F.pieces[0][0], .42 - F.P[..., 2])
    legs(F)
    P = F.P
    # A short cape, a bag slung across, a staff.
    q = P - NECK
    cape = np.maximum((np.sqrt((q[..., 0] / (.195 - .72 * np.minimum(q[..., 2], 0))) ** 2 + (q[..., 1] / (.135 - .54 * np.minimum(q[..., 2], 0))) ** 2) - 1) * .15 - folds(q[..., 0], q[..., 1], q[..., 2] * 3, .008, 8), np.maximum(-q[..., 2] - .3, q[..., 2] - .01))
    F.add(cape, LEATHER, k=.01)
    F.add(block(P, (-.24, .02, .88), (.05, .11, .1), .04), LEATHER)
    R, L = F.shoulders
    arm(F, R, A(.3, .26, 1.12), 1, to=(-.2, .9, .1), curl=.78, palm=A(-1, 0, 0), k=.03, grip=(A(.29, .35, 1.13), A(0, 0, 1)))
    arm(F, L, A(-.27, .1, .86), -1, to=(0, .3, -1), curl=.4, palm=A(1, 0, 0), k=.03)
    tool(F, A(.29, .35, .01), A(.29, .35, 1.6), .014)
    F.add(egg(P, (.29, .35, 1.61), (.024, .024, .03)), WOOD, RIGHT)
    return F


def villager():
    F = standing('villager', .02, scapular=False, rows=TUNIC, belt=1, cowled=False, seed=32, high=(.6, .6, 1.58))
    F.pieces[0][0] = np.maximum(F.pieces[0][0], .42 - F.P[..., 2])
    legs(F)
    R, L = F.shoulders
    arm(F, R, A(.26, .08, .87), 1, to=(0, .25, -1), curl=.4, palm=A(-1, 0, 0))
    arm(F, L, A(-.26, .08, .87), -1, to=(0, .25, -1), curl=.4, palm=A(1, 0, 0))
    F.add(np.hypot(np.hypot(F.P[..., 0], F.P[..., 1]) - .085, F.P[..., 2] - 1.475) - .022, SECOND, k=.01)
    return F


def woman():
    rows = [(a, b * (1.1 if a < .7 else .94), c * (1.1 if a < .7 else .95)) for a, b, c in HEM]
    F = standing('woman', .02, scapular=False, rows=rows, belt=1, cowled=False, seed=33)
    P = F.P
    R, L = F.shoulders
    arm(F, R, A(.2, .2, .98), 1, to=(1, .1, 0), curl=.8, palm=A(0, 0, 1), moving=False, grip=(A(.2, .27, .985), A(0, 1, 0)))
    arm(F, L, A(-.25, .06, .88), -1, to=(0, .25, -1), curl=.4, palm=A(1, 0, 0))
    F.add(np.maximum(robe(P, rows, seed=33, scapular=False, folded=.014) - .013, np.maximum(np.maximum(np.abs(P[..., 0]) - .17, -P[..., 1]), np.maximum(P[..., 2] - 1.02, .2 - P[..., 2]))), SECOND)
    q = P - A(.2, .27, .8)
    r = np.hypot(q[..., 0], q[..., 1] / 1.25)
    F.add(np.maximum(np.minimum(np.abs(r - .11 - .12 * q[..., 2]) - .008, np.maximum(r - .115, q[..., 2] + .06)), np.abs(q[..., 2]) - .08), STRAW)
    F.add(np.maximum(np.hypot(np.hypot(q[..., 1], q[..., 2] - .06) - .13, q[..., 0]) - .008, .06 - q[..., 2]), STRAW)
    return F


# ---- the animals
def beast(low, high, cell, trunk, limbs, r, face, coat):
    F = Figure(low, high, cell)
    F.add(trunk(F.P), MAIN)
    for k, (hip, knee, hoof) in enumerate(limbs):
        F.add(blend(limb(F.P, hip, knee, r[0], r[1]), limb(F.P, knee, hoof, r[1], r[2]), .02), coat, k=.04)
        F.add(np.maximum(limb(F.P, hoof, A(*hoof) - A(0, -.01, .03), r[2] * 1.15), .002 - F.P[..., 2]), DARK)
    face(F)
    F.neck, F.lean, F.shoulders = A(0, 0, 0), 0, [A(0, 0, 0)] * 2
    return F


def sheep():
    def trunk(P):
        wool = .011 * np.sin(P[..., 0] * 62) * np.sin(P[..., 1] * 57 + 1) * np.sin(P[..., 2] * 66) + .007 * np.sin(P[..., 0] * 121 + 2) * np.sin(P[..., 1] * 113) * np.sin(P[..., 2] * 127)
        return blend(egg(P, (0, -.05, .56), (.19, .4, .21)), egg(P, (0, .3, .62), (.13, .17, .16)), .08) - wool

    def face(F):
        move = lambda v: step(.32, .55, v[:, 1])
        F.shoulder = A(0, .32, .66)
        q = F.P
        m = q.copy()
        m[..., 0] = np.abs(m[..., 0])
        F.add(limb(q, (0, .34, .66), (0, .5, .76), .1, .075) - .008 * np.sin(q[..., 0] * 70) * np.sin(q[..., 2] * 75), MAIN, HEAD, move, .06)
        F.add(blend(egg(q, (0, .54, .78), (.058, .08, .07)), limb(q, (0, .57, .77), (0, .67, .71), .046, .034), .03), SECOND, HEAD, move, .02)
        F.add(limb(m, (.05, .52, .81), (.13, .5, .79), .016, .012), SECOND, HEAD, move, .01)
        F.add(np.linalg.norm(m - A(.045, .59, .795), axis=-1) - .012, DARK, HEAD, move)
    L = [((s * .1, y, .5), (s * .1, y + .01 * d, .26), (s * .1, y, .04)) for s in (1, -1) for y, d in ((.24, 1), (-.32, -1))]
    return beast((-.32, -.62, -.005), (.32, .78, 1.0), .0125, trunk, L, (.06, .028, .024), face, SECOND)


def donkey():
    def trunk(P):
        return blend(blend(egg(P, (0, -.1, .86), (.2, .5, .22)), egg(P, (0, -.45, .9), (.18, .22, .21)), .1), egg(P, (0, .32, .9), (.16, .2, .22)), .1)

    def face(F):
        move = lambda v: step(.4, .75, v[:, 1])
        q = F.P
        m = q.copy()
        m[..., 0] = np.abs(m[..., 0])
        F.add(limb(q, (0, .4, .95), (0, .72, 1.24), .13, .085), MAIN, HEAD, move, .08)
        F.add(blend(egg(q, (0, .78, 1.26), (.075, .11, .1)), limb(q, (0, .83, 1.22), (0, 1.02, 1.02), .068, .052), .04), MAIN, HEAD, move, .03)
        F.add(egg(q, (0, 1.04, 1.0), (.055, .06, .055)), SECOND, HEAD, move, .02)
        F.add(limb(m, (.045, .7, 1.33), (.085, .66, 1.55), .026, .014), MAIN, HEAD, move, .015)
        F.add(np.linalg.norm(m - A(.062, .85, 1.25), axis=-1) - .016, DARK, HEAD, move)
        F.add(limb(q, (0, .38, 1.09), (0, .7, 1.37), .022, .03), DARK, HEAD, move)
        F.add(limb(q, (0, -.66, .98), (0, -.75, .55), .024, .018), MAIN)
        F.add(egg(q, (0, -.76, .48), (.03, .03, .09)), DARK)
        F.add(blend(block(q, (0, -.05, 1.06), (.2, .2, .04), .04), limb(m, (.19, -.05, 1.0), (.2, -.05, .8), .03, .02), .06), LEATHER)
    L = [((s * .11, y, .75), (s * .11, y + .02 * d, .42), (s * .11, y, .05)) for s in (1, -1) for y, d in ((.33, 1), (-.45, -2))]
    return beast((-.32, -.85, -.005), (.32, 1.15, 1.62), .0155, trunk, L, (.085, .042, .034), face, MAIN)


def hen():
    F = Figure((-.13, -.24, -.004), (.13, .2, .42), .0055)
    P = F.P
    m = P.copy()
    m[..., 0] = np.abs(m[..., 0])
    ruffle = .003 * np.sin(P[..., 1] * 150 + P[..., 2] * 90) * np.sin(P[..., 0] * 120)
    F.add(blend(egg(P, (0, -.02, .18), (.072, .115, .078)), limb(P, (0, -.09, .21), (0, -.18, .29), .045, .022), .05) - ruffle, MAIN)
    F.add(egg(m, (.066, -.03, .185), (.018, .085, .05)) - ruffle, SECOND, k=.01)
    F.neck, F.lean, F.shoulders = A(0, 0, 0), 0, [A(0, 0, 0)] * 2
    move = lambda v: step(.02, .1, v[:, 1])
    F.add(limb(P, (0, .06, .21), (0, .1, .31), .042, .022), MAIN, HEAD, move, .03)
    F.add(egg(P, (0, .108, .325), (.02, .026, .022)), MAIN, HEAD, move, .01)
    F.add(limb(P, (0, .13, .322), (0, .155, .314), .0075, .003), STRAW, HEAD, move)
    F.add(np.maximum(egg(P, (0, .108, .352), (.0045, .026, .016)), -.35 + P[..., 2] * 0), LIPS, HEAD, move)
    F.add(egg(P, (0, .13, .3), (.005, .009, .014)), LIPS, HEAD, move)
    F.add(np.linalg.norm(m - A(.018, .116, .328), axis=-1) - .0045, DARK, HEAD, move)
    for s in (1, -1):
        F.add(limb(P, (s * .03, 0, .13), (s * .03, .005, .008), .007), STRAW)
        for a in (-.5, 0, .5):
            F.add(limb(P, (s * .03, .005, .008), (s * .03 + .035 * np.sin(a), .005 + .035 * np.cos(a), .006), .0055, .004), STRAW)
    return F


BODIES = dict(walk=walk, reader=reader, talker=talker, sweeper=sweeper, digger=digger, cook=cook, bearer=bearer, sit_book=sit_book, sit_rest=sit_rest, sit_write=sit_write, sit_eat=sit_eat, kneeler=kneeler, pilgrim=pilgrim, villager=villager, woman=woman)
BEASTS = dict(sheep=sheep, donkey=donkey, hen=hen)
ALL = {**BODIES, **BEASTS}


def make(job):
    from hands import hand
    from heads import normals, smoothed
    name, folder = job
    F = ALL[name]()
    v, f, m, b, w = F.mesh()
    if name in BODIES:
        v = np.where(np.isin(m, (MAIN, SECOND))[:, None], smoothed(v, f, 4), v)
    parts = [(v, normals(v, f), f, np.zeros((len(v), 2)), m, b, w)]
    count = len(v)
    for wrist, to, palm, side, curl, part, weight in F.hands:
        hv, hf, uv, _ = hand(wrist, to, palm, side, curl, sex='female' if name == 'woman' else 'male')
        parts.append((hv, normals(hv, hf), hf + count, uv, np.full(len(hv), SKIN), np.full(len(hv), part), weight(hv)))
        count += len(hv)
    for tv, tf, material, part in F.thin:
        parts.append((tv, normals(tv, tf), tf + count, np.zeros((len(tv), 2)), np.full(len(tv), material), np.full(len(tv), part), np.ones(len(tv))))
        count += len(tv)
    v, n, f, uv, m, b, w = map(np.concatenate, zip(*parts))
    np.savez(Path(folder) / f'{name}.npz', v=v.astype('f4'), n=n, f=f.astype('u4'), uv=uv, m=m, b=b, w=w, neck=F.neck, lean=F.lean, shoulders=np.array(F.shoulders))
    return name, len(v), len(f)


if __name__ == '__main__':
    folder, names = Path(sys.argv[1]), sys.argv[2:] or list(ALL)
    folder.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(4) as pool:
        for done in pool.map(make, [(name, folder) for name in names]):
            print(*done)
