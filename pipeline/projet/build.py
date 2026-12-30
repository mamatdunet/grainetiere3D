"""Draws the Projet 2030 : three galleries of the cloister, the refectory, the nave, and in another piece the transept and the choir.
Usage : python3 build.py <ground.bin> -> base.npz, front.npz, choir.npz
What the drawings give (volumes, bays, materials) follows them ; the furniture, the stair and the joinery inside are supposed."""
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon, box as rect

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'whole'), str(HERE.parent / 'walls')]
from shape import *
from foot import NORTH_CHAPELS
from tools import bx, box, poly, quad, save, segment, smooth, turn

COPPER, OAK, CLAD, GRANITE, GLASS, SLABS, STEEL, BOARDS, PLASTER, CLOTH, KERB, PAPER, SCREEN, LAMP, SAND, BRASS, SEAM, MODEL, RUBBLE = range(1, 20)

raw = np.frombuffer(open(sys.argv[1], 'rb').read()[:500 * 475 * 9], 'u1').reshape(475, 500, 9)
HEIGHTS = raw[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8
C, S = .94552, .32556


def ground(u, v):
    x, y = (u * C + v * S + 49.9) / .2, (-u * S + v * C + 39.9) / .2
    i, j = int(np.clip(x, 0, 498)), int(np.clip(y, 0, 473))
    s, t = x - i, y - j
    h = HEIGHTS
    return (h[j, i] * (1 - s) + h[j, i + 1] * s) * (1 - t) + (h[j + 1, i] * (1 - s) + h[j + 1, i + 1] * s) * t


def beam(a, b, w, h, mat=OAK, div=1.2, up=(0, 0, 1)):
    segment(a, b, w, h, mat, up, div)


def post(p, w, d, z0, z1, mat=OAK, angle=TURN, div=.8):
    bx(p[0], p[1], z0, w, d, z1 - z0, mat, angle, div)


def rod(a, b, r=.014, mat=STEEL):
    a, b = np.array(a, 'f8'), np.array(b, 'f8')
    l = np.linalg.norm(b - a)
    turn(a, [(r, 0), (r, l)], mat, b - a, 6, 2.)


def sheet(shape, z, mat, thick=.16, under=BOARDS, div=1.1, edge=None):
    """A roof over a shape on the plan : its skin, the boards one sees from below, its edges."""
    p = shape if hasattr(shape, 'area') else Polygon(shape)
    poly(p, z, mat, div)
    poly(p, lambda u, v: z(u, v) - thick, under, div, down=True)
    for part in getattr(p, 'geoms', [p]):
        ring = np.array(part.exterior.coords if part.exterior.is_ccw else part.exterior.coords[::-1])
        for a, b in zip(ring[:-1], ring[1:]):
            if np.linalg.norm(b - a) < .02:
                continue
            h = lambda q, d: [*q, float(z(*q)) - d]
            quad([h(a, thick), h(b, thick), h(b, -.0), h(a, -.0)], edge or mat, 1.2)


def pane(a, b, z0, z1, div=2.):
    """Glass upright from a to b, its foot and its head level or not."""
    lo, hi = (z0, z0) if np.isscalar(z0) else z0, (z1, z1) if np.isscalar(z1) else z1
    quad([[*a, lo[0]], [*b, lo[1]], [*b, hi[1]], [*a, hi[0]]], GLASS, div)


def framed(a, b, z0, z1, every=2.3):
    """The same, held by thin bars of steel : at its foot, at its head, and across. Without them, glass this tall is not seen."""
    pane(a, b, z0, z1)
    a, b = np.array(a, 'f8'), np.array(b, 'f8')
    h0, h1 = (z1, z1) if np.isscalar(z1) else z1
    for z in [z0 + .04, *np.arange(z0 + every, max(h0, h1) - .5, every)]:
        # as far as the glass goes at that height, under a slope
        t = np.linspace(0, 1, 101)[np.linspace(h0, h1, 101) > z + .02]
        if len(t) > 1:
            beam([*(a + (b - a) * t[0]), z], [*(a + (b - a) * t[-1]), z], .1, .07, STEEL, 1.)
    beam([*a, h0 - .04], [*b, h1 - .04], .1, .07, STEEL, 1.)


def panel(a, b, z0, z1, thick, mat=CLAD, div=.7):
    """An upright panel, a to b along its middle."""
    a, b = np.array(a, 'f8'), np.array(b, 'f8')
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([-d[1], d[0]])
    box([*(a - n * thick / 2), z0], [*(b - a), 0], [*(n * thick), 0], z1 - z0, mat, div)


def seams(line, down, z, gap, w=.07, h=.05, first=0.):
    """The battens that hold the sheets of copper : line, the top of the slope (two points) ; down, how far it runs, along the plan."""
    a, b = np.array(line, 'f8')
    l = np.linalg.norm(b - a)
    for k in np.arange(first, l + 1e-6, gap):
        p = a + (b - a) * min(k / l, 1)
        q = p + np.array(down)
        beam([*p, float(z(*p)) + h], [*q, float(z(*q)) + h], w, h + .02, SEAM, 2.4)


# ---------------------------------------------------------------------------------------------- the galleries
def arcade(origin, along, inward, floor, opening, bays=5, first=0., west=None, corner=True):
    """origin : a pier ; along : towards the next ; inward : towards the gallery. floor : its height at a distance."""
    ang = np.arctan2(along[1], along[0])
    P = lambda t, d=0.: origin + along * t + inward * d
    last = bays * BAY if west is None else west
    # the low wall, open where the paths come
    cuts = [first, *[x for o in opening for x in o], last]
    for a, b in zip(cuts[::2], cuts[1::2]):
        for s in np.arange(a, b, BAY):
            e = min(s + BAY, b)
            if e - s < .05:
                continue
            z1 = floor((s + e) / 2) + .46
            foot = min(ground(*P(t)) for t in np.linspace(s, e, 6)) - .3
            panel(P(s), P(e), min(foot, floor((s + e) / 2) - .1), z1 - .1, .5, GRANITE, .7)
            panel(P(s), P(e), z1 - .1, z1, .6, KERB, .7)
    piers = [t for t in np.arange(0 if corner else BAY, last + .01, BAY)]
    for t in piers:
        z = floor(t)
        post(P(t), .56, .56, min(ground(*P(t)), z) - .3, PLATE - .02, GRANITE, ang, .5)
    # what they carry : a plate, and on the posts between them, arches
    beam([*P(first - .1), PLATE + .16], [*P(last + (.1 if west is None else 0)), PLATE + .16], .26, .2)
    ends = [first if first else 0., *[t for t in piers if t > first + .1], last]
    ends = sorted(set(np.round(ends, 3)))
    for a, b in zip(ends[:-1], ends[1:]):
        if b - a < .6:
            continue
        a_, b_ = a + (.28 if any(abs(a - t) < .02 for t in piers) else 0), b - (.28 if any(abs(b - t) < .02 for t in piers) else 0)
        n = max(1, int(round((b_ - a_) / 1.04)))
        w = (b_ - a_) / n
        for i in range(n + 1):
            t = a_ + i * w + (.06 if i == 0 else -.06 if i == n else 0)
            z = floor(t) + .46
            if any(o[0] + .06 < t < o[1] - .06 for o in opening):
                z = floor(t)
            post(P(t), .12, .16, z, PLATE - .02, OAK, ang)
        r = w / 2 - .06
        for i in range(n):
            c = a_ + (i + .5) * w
            spring = max(floor(c) + 2.0, .22)
            spring = min(spring, PLATE - r - .24)
            ring = np.linspace(np.pi, 0, 13)
            with smooth(35):
                for g, h in zip(ring[:-1], ring[1:]):
                    q = lambda k, x, d: [*P(c + x * np.cos(k), d), spring + x * np.sin(k)]
                    for d0, sg in ((-.06, -1), (.06, 1)):
                        f = [q(g, r, d0), q(h, r, d0), q(h, r + .075, d0), q(g, r + .075, d0)]
                        flip = (np.cross(np.append(along, 0), np.append(inward, 0))[2] > 0) == (sg > 0)
                        quad(f[::-1] if flip else f, OAK, 9)
                    quad([q(g, r, -.06), q(g, r, .06), q(h, r, .06), q(h, r, -.06)], OAK, 9)
                    quad([q(g, r + .075, .06), q(g, r + .075, -.06), q(h, r + .075, -.06), q(h, r + .075, .06)], OAK, 9)


def lean_truss(p, q, top):
    """From the plate at p to the old wall at q."""
    p, q = np.array(p), np.array(q)
    l = np.linalg.norm(q - p)
    r = lambda t: p + (q - p) * t
    z = lambda t: G_EAVE + G_SLOPE * l * t - .34
    beam([*p, PLATE + .1], [*q, PLATE + .1], .16, .24)
    beam([*r(-.04), z(-.04) + .02], [*q, z(1) + .02], .16, .22)
    beam([*r(.62), PLATE + .08], [*r(.9), z(.9) - .1], .12, .14)
    beam([*r(.62), PLATE + .08], [*r(.36), z(.36) - .1], .12, .14)
    post(q - (q - p) / l * .1, .16, .16, PLATE - .5, z(1), OAK, np.arctan2(*(q - p)[::-1]))


def galleries():
    w_s = (SE[0] - WEST_S) / E[0]                # how long the south arcade is, up to the west one
    arcade(SE, -E, -F, lambda t: G_FLOOR, [(10.75, 11.85)], west=w_s - .35)
    arcade(SE, F, E, lambda t: float(e_floor(t)), [(9.85, 10.95)], first=0., corner=False)
    low = lambda t: N_HIGH if t < NE[0] - N_STEPS[1] else N_LOW
    w_n = (NE[0] - WEST_N) / E[0]
    arcade(NE, -E, F, low, [(15.6, 16.7)], west=w_n - .02)
    # floors
    north_line = lambda u: NE[1] + (u - NE[0]) * np.tan(TURN)
    wall_e = lambda b: at(WALL_E, b)
    a, b = at(-w_s, 0), at(WALL_E + .2, 0)
    south = Polygon([at(-w_s + .1, WALL_S - .1), at(WALL_E + .1, WALL_S - .1), at(WALL_E + .1, 0), at(-w_s, 0)])
    poly(south, G_FLOOR, SLABS, .7)
    for s in np.arange(0, E_STEPS[0], 1.03):
        e = min(s + 1.03, E_STEPS[0])
        quad([[*at(-.2, s), e_floor(s)], [*at(WALL_E + .15, s), e_floor(s)], [*at(WALL_E + .15, e), e_floor(e)], [*at(-.2, e), e_floor(e)]], SLABS, .7)
    n = 4
    z0 = float(e_floor(E_STEPS[0]))
    for i in range(n):
        d = (E_STEPS[1] - E_STEPS[0]) / n
        o = at(.28, E_STEPS[0] + i * d)
        box([*o, z0 - .1], [*(E * (WALL_E - .1)), 0], [*(F * (E_STEPS[1] - E_STEPS[0] - i * d)), 0], .1 + (N_HIGH - z0) * (i + 1) / n, GRANITE, .7)
    high = Polygon([(N_STEPS[1], north_line(N_STEPS[1])), at(-.3, SIDE), at(-.3, E_STEPS[1]), at(WALL_E + .2, E_STEPS[1]), at(WALL_E + .2, SIDE + 5.6), (N_STEPS[1], 29.45)])
    poly(high.buffer(0), N_HIGH, SLABS, .7)
    poly([(WEST_N - .1, north_line(WEST_N)), (N_STEPS[0], north_line(N_STEPS[0])), (N_STEPS[0], 29.45), (WEST_N - .1, 29.45)], N_LOW, SLABS, .7)
    for i in range(n):
        d = (N_STEPS[1] - N_STEPS[0]) / n
        u = N_STEPS[0] + i * d
        v = north_line(u) + .28
        box([u, v, N_LOW - .1], [N_STEPS[1] - u, 0, 0], [0, 29.4 - v, 0], .1 + (N_HIGH - N_LOW) * (i + 1) / n, GRANITE, .7)
    # a handrail in the middle of each flight
    for p, q, za, zb in ((at(2.4, E_STEPS[0] - .3), at(2.4, E_STEPS[1] + .2), z0, N_HIGH), ((N_STEPS[0] - .3, 26.6), (N_STEPS[1] + .2, 26.6), N_LOW, N_HIGH)):
        rod([*p, za], [*p, za + .92], .02), rod([*q, zb], [*q, zb + .92], .02), rod([*p, za + .92], [*q, zb + .92], .022)
    # roofs : copper, meeting in two valleys
    o = -.42
    se_in, ne_in = at(o, -o), at(o, SIDE + o)
    se_out, ne_out = at(WALL_E + .05, WALL_S - .7), at(WALL_E + .05, SIDE + WALL_E + .05)
    clip = rect(-40, WEST_S - 60, 40, 29.33)
    walls_s = at(0, WALL_S)[1]
    s_line = lambda u: at((u - SE[0]) / E[0], WALL_S)
    k = -WALL_S
    south = Polygon([at(-w_s + .1, -o), se_in, at(k, -k), at(-w_s + .1, -k)])
    corner_s = Polygon([at(k, -k), at(WALL_E, -k), at(WALL_E, -k + (WALL_E - k))])  # the wall of the south range comes before that of the east one
    east = Polygon([se_in, ne_in, at(WALL_E, SIDE + WALL_E), at(WALL_E, -k), at(k, -k)])
    ne = Polygon([ne_in, at(WALL_E, SIDE + WALL_E), (at(WALL_E, SIDE + WALL_E)[0], 29.33), (WEST_N, 29.33), at(-(NE[0] - WEST_N) / E[0] - SIDE * np.tan(TURN) * 0 - .9, SIDE + o)]).intersection(rect(WEST_N, 0, 40, 29.33))
    for shape in (south, east, ne):
        sheet(shape, gallery_roof, COPPER, .14, BOARDS, 1.1)
    # its ridges against the walls, and the gutters of the valleys
    for a, b in ((se_in, at(k, -k)), (ne_in, at(WALL_E, SIDE + WALL_E))):
        beam([*a, float(gallery_roof(*a)) + .03], [*b, float(gallery_roof(*b)) + .03], .3, .05, SEAM, 1.2)
    # trusses at the piers, rafters between
    for i in range(1, 5):
        lean_truss(at(-i * BAY, 0), at(-i * BAY, WALL_S), 0)
        lean_truss(at(0, i * BAY), at(WALL_E, i * BAY), 0)
        p = NE - E * i * BAY
        lean_truss(p, p + F * (29.3 - p[1]), 0)
    lean_truss(at(0, 0), at(0, WALL_S), 0), lean_truss(at(0, 0), at(WALL_E, 0), 0)
    lean_truss(NE, NE + E * WALL_E, 0), lean_truss(NE, NE + F * (29.3 - NE[1]), 0)
    def rafter(p, q):
        p, q = np.array(p), np.array(q)
        beam([*p, float(gallery_roof(*p)) - .14], [*q, float(gallery_roof(*q)) - .14], .08, .13, OAK, 2.)
    for t in np.arange(-w_s + .5, .01, .59):
        rafter(at(t, .38), at(t, WALL_S))
    for t in np.arange(.59, k, .59):
        rafter(at(t, -t), at(t, WALL_S)), rafter(at(t, -t), at(WALL_E, -t))
    for t in np.arange(.2, SIDE, .59):
        rafter(at(-.38, t), at(WALL_E, t))
    for t in np.arange(-20.6, .01, .59):
        p = at(t, SIDE - .38)
        rafter(p, p + F * (29.28 - p[1]))
    for t in np.arange(.59, WALL_E, .59):
        rafter(at(t, SIDE + t), at(WALL_E, SIDE + t))
        p = at(t, SIDE + t)
        if p[1] < 28.6:
            rafter(p, p + F * (29.28 - p[1]))
    # the paths of the garth, laid on the ground as it is
    for (a, b), w in ((((-4.05, .1), (-4.05, 15.1)), 1.1), (((-9.75, 23.5), (-9.75, 17.7)), 1.1)):
        a, b = np.array(a), np.array(b)
        l = np.linalg.norm(b - a)
        d = (b - a) / l
        s = np.array([d[1], -d[0]]) * w / 2
        ts = np.linspace(0, l, int(l / .4) + 1)
        for t0, t1 in zip(ts[:-1], ts[1:]):
            for s0, s1 in ((1, 0), (0, -1)):
                q = [a + d * t0 + s * s0, a + d * t1 + s * s0, a + d * t1 + s * s1, a + d * t0 + s * s1]
                quad([[*x, ground(*x) + .035] for x in q][::-1], SAND, 9)
    # benches along the old walls
    for b in (3.0, 15.0):
        bench(at(WALL_E - .55, b), TURN + np.pi / 2, 1.9, float(e_floor(b)))
    for u in (-3.5, 2.):
        bench((u, 28.35), 0, 1.9, N_HIGH)


def bench(p, angle, l, z):
    c, s = np.cos(angle), np.sin(angle)
    bx(p[0], p[1], z + .38, l, .42, .07, OAK, angle)
    for k in (-1, 1):
        bx(p[0] + c * k * (l / 2 - .25), p[1] + s * k * (l / 2 - .25), z, .16, .36, .38, GRANITE, angle)


def chair(u, v, z, angle, cloth=CLOTH):
    """angle : the way the one who sits looks."""
    c, s = np.cos(angle), np.sin(angle)
    P = lambda a, b: (u + c * a - s * b, v + s * a + c * b)
    bx(*P(0, 0), z + .42, .42, .44, .05, cloth, angle, 9)
    bx(*P(-.21, 0), z + .52, .035, .44, .34, OAK, angle, 9)
    for a in (-.19, .19):
        for b in (-.19, .19):
            bx(*P(a, b), z, .03, .03, .42 if a > 0 else .84, OAK, angle, 9)


def table(u, v, z, l, w, angle=0., h=.74, mat=OAK):
    bx(u, v, z + h - .05, l, w, .05, mat, angle)
    c, s = np.cos(angle), np.sin(angle)
    for a in (-1, 1):
        for b in (-1, 1):
            x, y = a * (l / 2 - .08), b * (w / 2 - .08)
            bx(u + c * x - s * y, v + s * x + c * y, z, .06, .06, h - .05, STEEL, angle, 9)


def lamp(u, v, z, top):
    rod([u, v, z + .3], [u, v, top], .008)
    turn([u, v, z], [(.02, .32), (.05, .3), (.15, .06), (.16, 0)], STEEL, k=10)
    turn([u, v, z], [(.145, .02), (.001, .02)], LAMP, (0, 0, 1), 10)
    turn([u, v, z + .015], [(.001, 0), (.145, 0)], LAMP, (0, 0, 1), 10)


def shelf(a, b, z, h, deep, side, seed):
    """Shelves of wood along a wall, a to b ; side : towards the room."""
    a, b = np.array(a, 'f8'), np.array(b, 'f8')
    l = np.linalg.norm(b - a)
    d = (b - a) / l
    ang = np.arctan2(d[1], d[0])
    n = np.array(side, 'f8')
    m = (a + b) / 2 + n * deep / 2
    rng = np.random.default_rng(seed)
    for k in range(int(round(l / .95)) + 1):
        p = a + d * l * k / round(l / .95) + n * deep / 2
        bx(*p, z, .035, deep, h, OAK, ang, 1.5)
    levels = np.arange(z + .12, z + h, .42)
    for y in levels:
        bx(*m, y, l, deep, .03, OAK, ang, 1.5)
        if y > z + h - .3:
            continue
        x = .08
        while x < l - .2:
            w = rng.uniform(.03, .22)
            t = rng.uniform(.12, .3)
            if rng.random() < .8:
                bx(*(a + d * (x + w / 2) + n * (deep * .45)), y + .03, w, deep * .6, t, rng.choice([PAPER, KERB, CLOTH, BRASS, PLASTER, PAPER, OAK]), ang, 9)
            x += w + rng.uniform(.01, .12)


# ---------------------------------------------------------------------------------------------- the refectory
def held_truss(u, foot, ridge, z, w=.16, h=.36, cable=.62, axis='u'):
    """Two rafters and, under each, a cable held off by two struts. axis : the truss stands at u, and runs along v ; or the other way."""
    P = (lambda t, y: [u, t, y]) if axis == 'u' else (lambda t, y: [t, u, y])
    for f in foot:
        a, b = P(f, z(f)), P(ridge, z(ridge))
        beam(a, b, w, h, OAK, 1.)
        a, b = np.array(a) - [0, 0, h], np.array(b) - [0, 0, h]
        n = np.cross(b - a, [1, 0, 0] if axis == 'u' else [0, 1, 0])
        n /= np.linalg.norm(n)
        n *= -np.sign(n[2])
        k = [a + (b - a) * .02, a + (b - a) * .33 + n * cable * .8, a + (b - a) * .67 + n * cable, b]
        for p, q in zip(k[:-1], k[1:]):
            for s in (-.05, .05):
                o = np.array([s, 0, 0] if axis == 'u' else [0, s, 0])
                rod(p + o, q + o, .012)
        for i, t in ((1, .33), (2, .67)):
            rod(a + (b - a) * t, k[i], .025)
    p = P(ridge, z(ridge) - h - .1)
    turn(np.array(p) - [0, 0, .12], [(.06, 0), (.06, .3)], STEEL, k=8)


def refectory():
    u0, u1 = R_W, R_E
    roof = lambda u, v: r_roof(u, v)
    n0, s0 = -2.95, -14.55
    for v0, v1 in ((s0, R_RIDGE_V), (R_RIDGE_V, n0)):
        sheet(rect(u0, v0, u1, v1), roof, COPPER, .16, BOARDS, 1.1)
    for down, first in (((0, s0 - R_RIDGE_V), 0), ((0, n0 - R_RIDGE_V), 0)):
        seams([(u0 + .04, R_RIDGE_V), (u1 - .04, R_RIDGE_V)], down, roof, (u1 - u0 - .08) / 9)
    beam([u0, R_RIDGE_V, R_RIDGE + .07], [u1, R_RIDGE_V, R_RIDGE + .07], .3, .08, SEAM, 1.5)
    # glass over the hips of the old roofs, on frames of steel
    for eave, hip in ((u0, R_HIPS[0]), (u1, R_HIPS[1])):
        for v in (s0, n0):
            a, b, c = [eave, v, float(roof(0, v))], [eave, R_RIDGE_V, R_RIDGE], [hip, R_RIDGE_V, R_RIDGE]
            r = [a, b, c, c]
            m = np.cross(np.subtract(b, a), np.subtract(c, a))[2]
            quad([[x, y, z + .03] for x, y, z in (r if m > 0 else [a, c, b, b])], GLASS, 2.)
            for t in np.linspace(0, .92, 8):
                x = eave + (hip - eave) * t
                y = R_RIDGE_V + (v - R_RIDGE_V) * (1 - t)
                beam([x, y, float(roof(0, y)) + .05], [x, R_RIDGE_V, R_RIDGE + .05], .05, .07, STEEL, 2.)
        beam([eave, R_RIDGE_V, R_RIDGE + .07], [hip, R_RIDGE_V, R_RIDGE + .07], .14, .08, STEEL, 2.)
    # trusses, where the plan has them, and purlins
    z = lambda v: float(roof(0, v)) - .32
    for u in (-6.35, -.95):
        held_truss(u, (-13.35, -4.05), R_RIDGE_V, z)
    for u in (u0 + .25, u1 - .2):
        for f in (-13.35, -4.05):
            beam([u, f, z(f)], [u, R_RIDGE_V, z(R_RIDGE_V)], .16, .3, OAK, 1.)
    for v in (-13.4, -11.9, -10.3, -8.95, -8.55, -7.2, -5.6, -4.05):
        beam([u0, v, float(roof(0, v)) - .16], [u1, v, float(roof(0, v)) - .16], .1, .17, OAK, 2.)
    # floors
    room = Polygon([(R_IN_W - .1, -13.3), (R_IN_E + .45, -13.3), (R_IN_E + .45, -3.8), (R_IN_W - .1, -4.35)])
    poly(room, R_FLOOR, SLABS, .6)
    # its sill towards the gallery
    quad([[R_IN_W, -4.35, G_FLOOR], [R_IN_W, -4.6, R_FLOOR + .002], [R_IN_E + .45, -4.03, R_FLOOR + .002], [R_IN_E + .45, -3.73, G_FLOOR]], SLABS, 1.)
    foot, n, go = STAIR, 17, .27
    south, north = foot - .05, foot + (n - 1) * go + .25
    well = rect(1.95, south, R_IN_E + .2, north)
    up = Polygon([(R_IN_W - .05, -13.3), (R_IN_E + .1, -13.2), (R_IN_E + .1, -3.9), (R_IN_W - .05, -4.35)]).difference(well)
    poly(up, R_UP, BOARDS, .6)
    poly(up, R_UP - R_SLAB + .12, BOARDS, .6, down=True)
    for v in np.arange(-12.9, -4.3, .72):
        beam([R_IN_W, v, R_UP - .1], [1.95 if south - .05 < v < north + .05 else R_IN_E, v, R_UP - .1], .1, .26, OAK, 1.5)
    for u in (-6.35, -.95):                      # what carries it
        beam([u, -13.1, R_UP - .34], [u, -4.35, R_UP - .34], .2, .3, OAK, 1.)
        for v in (-10.2, -7.2):
            post((u, v), .2, .2, R_FLOOR, R_UP - .6, OAK, 0)
    quad([[1.95, north, R_UP], [1.95, south, R_UP], [1.95, south, R_UP - R_SLAB], [1.95, north, R_UP - R_SLAB]][::-1], OAK, .8)
    for v, s in ((south, 1), (north, -1)):
        q = [[1.95, v, R_UP], [R_IN_E, v, R_UP], [R_IN_E, v, R_UP - R_SLAB], [1.95, v, R_UP - R_SLAB]]
        quad(q[::-1] if s < 0 else q, OAK, .8)
    # the stair, against the east building, with two metres free before it and after it
    rise = (R_UP - R_FLOOR) / n
    for i in range(n):
        v = foot + i * go
        bx(2.72, v + go / 2, R_FLOOR + rise * (i + 1) - .05, 1.3, go + .02, .05, OAK, 0, 1.5)
    a, b = np.array([0, foot, R_FLOOR]), np.array([0, foot + n * go, R_UP])
    for u in (2.05, 3.38):
        beam(a + [u, 0, .02], b + [u, 0, .02], .06, .3, STEEL, 1.)
    rod(a + [2.02, 0, .95], b + [2.02, 0, .95], .022)
    for t in np.linspace(0, 1, 6):
        rod(a + (b - a) * t + [2.02, 0, 0], a + (b - a) * t + [2.02, 0, .95], .012)
    for a, b in (((1.95, south), (1.95, north)), ((1.95, south), (R_IN_E, south))):
        pane(a, b, R_UP, R_UP + 1.0), rod([*a, R_UP + 1.02], [*b, R_UP + 1.02], .02)
    # a lift, in the other corner
    bx(-10.95, -5.6, R_FLOOR, 1.5, 1.6, R_UP + 2.35 - R_FLOOR, CLAD, 0, .8)
    for y in (R_FLOOR, R_UP):
        bx(-10.19, -5.6, y + .02, .03, .95, 2.05, STEEL, 0, 1.)
    # south, as on the elevation of 2021 : no door. The gate is walled up, a buttress of granite stands in its middle, panels of wood and narrow
    # windows close the front above the old wall.
    v = -13.62
    foot = .1
    a, b = BUTTRESS
    for u0_, u1_ in ((GATE[0] - .45, a), (b, GATE[1] + .5)):
        bx((u0_ + u1_) / 2, -13.55, -3.1, u1_ - u0_, 1.28 if u1_ == a else .98, foot + 3.1, RUBBLE, 0, .5)
    for x0, x1, z0, z1 in ((-7.0, -6.1, -1.62, -.98), (-9.05, -8.6, -1.2, -.55)):          # and two holes of the survey
        bx((x0 + x1) / 2, -13.6, z0, x1 - x0, 1.18, z1 - z0, RUBBLE, 0, .5)
    bx(-12.1, -4.52, -3.1, 1.3, .7, 3.1 + R_UP, RUBBLE, 0, .5)                       # the old wall of the gallery ends in rags: joined to the new front
    lay((a, b), (-14.4, -13.3), -3.1, R_TOP + .1)
    lay((-13.05, -11.15), (-14.15, -13.1), 1.25, R_TOP + .55)                       # raises the old one, to the west
    for x0, x1, front in ((R_IN_W - .1, -11.0, -13.25), (-11.0, R_IN_E, -13.7)):                  # the old wall made good, inside and in its holes
        bx((x0 + x1) / 2, (front - 12.87) / 2, -2.6, x1 - x0, -12.87 - front, foot + 2.59, RUBBLE, 0, .5)
    panels = [(-11.1, -10.6), (-10.07, -8.1), (-7.47, -5.42), (-4.9, a), (b, -1.9), (-1.37, 1.9), (2.57, 3.5)]
    for x0, x1 in panels:
        panel((x0, v), (x1, v), foot, R_TOP, .34)
        panel((x0 + .06, v + .2), (x1 - .06, v + .2), foot + .06, R_TOP - .06, .07, PLASTER)
    panel((a - .05, -13.24), (b + .05, -13.24), foot + .06, R_TOP - .06, .07, PLASTER)
    for (_, x0), (x1, _) in zip(panels[:-1], panels[1:]):
        if (x0, x1) == (a, b):
            continue
        pane((x0, v), (x1, v), foot, R_TOP)
        for x in (x0, x1):
            post((x, v), .07, .3, foot, R_TOP, STEEL, 0)
    for x0, x1 in ((-11.1, a), (b, 3.5)):
        bx((x0 + x1) / 2, v - .16, foot - .03, x1 - x0, .94, .07, KERB, 0, .8)          # covers the uneven top of the old wall
    bx((a + b) / 2, -13.12, foot - .03, b - a + .1, .3, .07, KERB, 0, .8)
    beam([-12.2, v, R_TOP + .16], [3.6, v, R_TOP + .16], .3, .18, OAK, 1.)
    for u in np.arange(-11.9, 3.6, 1.72):
        post((u, v), .1, .14, R_TOP + .1, float(roof(0, v)) - .3, OAK, 0)
    pane((-12.2, v), (3.55, v), R_TOP + .16, float(roof(0, v)) - .28)
    # north : posts and glass on the gallery, under the panels that its roof hides
    N = lambda u: -3.95 + (u - 3.5) * np.tan(TURN)
    g = lambda u: (u, N(u))
    zr = 3.0                                     # the roof of the gallery comes against it
    cols = [-11.6, -10.0, -8.4, -6.8, -5.75, -4.7, -3.0, -1.95, -.35, 1.25, 2.5, 3.45]
    for x in cols:
        thick = .5 if x in (-6.8, -.35) else .14
        post(g(x), thick, .4 if thick > .4 else .26, G_FLOOR, R_TOP, GRANITE if thick > .4 else OAK)
    for a, b in zip(cols[:-1], cols[1:]):
        way = (a, b) == (-4.7, -3.0)               # to the cloister
        pane(g(a), g(b), .33 if way else G_FLOOR, R_UP - R_SLAB)
        panel(g(a), g(b), R_UP - R_SLAB, R_UP + .02, .2, OAK)
        if way:
            panel(g(a), g(b), .25, .33, .12, STEEL)
            for x, k in ((a + .1, 1), (b - .1, -1)):                   # its two leaves
                pane((x, N(x) - .1), (x + k * .06, N(x) - .92), R_FLOOR + .02, .24)
                post((x + k * .06, N(x) - .92), .05, .05, R_FLOOR + .02, .24, STEEL)
                rod([x + k * .11, N(x) - .84, G_FLOOR + .7], [x + k * .11, N(x) - .84, G_FLOOR + 1.7], .018, BRASS)
        panel(g(a), g(b), R_UP, R_TOP, .22, CLAD)
        panel((a, N(a) - .15), (b, N(b) - .15), R_UP + .05, R_TOP, .05, PLASTER)
    beam([-12.2, N(-12.2), R_TOP + .16], [3.6, N(3.6), R_TOP + .16], .3, .18, OAK, 1.)
    pane((-12.2, N(-12.2)), (3.55, N(3.55)), R_TOP + .16, [float(roof(0, N(-12.2))) - .28, float(roof(0, N(3.55))) - .28])
    for u in np.arange(-11.9, 3.6, 1.72):
        post(g(u), .1, .14, R_TOP + .1, float(roof(0, N(u))) - .3, OAK)
    furnish_refectory()


def lay(us, vs, z0, z1, course=.52):
    """Dressed granite, laid in courses with thin open joints."""
    n = int(round((z1 - z0) / course))
    h = (z1 - z0) / n
    bx(sum(us) / 2, sum(vs) / 2, z0, us[1] - us[0] - .05, vs[1] - vs[0] - .05, z1 - z0 - .02, STEEL, 0, 1.)
    for k in range(n):
        cut = us[0] + (us[1] - us[0]) * (.36 if k % 2 else .64)
        for a, b in ((us[0], cut), (cut, us[1])):
            bx((a + b) / 2, sum(vs) / 2, z0 + k * h, b - a - .005, vs[1] - vs[0], h - .005, GRANITE, 0, .5)


def west_way():
    """The way in, as in the study of 2021 : a footbridge of wood to the old door of the west wall, and a portico before it."""
    (u0, u1), v, w = BRIDGE, DOOR_V, 3.1
    ramp = lambda u, v_=0: G_FLOOR + .1 - .14 * np.clip((u0 + 3 - np.asarray(u, 'f8')) / 3, 0, 1)
    a, b, m = v - w / 2, v + w / 2, u0 + 3
    for x0, x1 in ((u0, m), (m, u1)):
        poly(rect(x0, a, x1, b), ramp, BOARDS, .6)
        for y, s in ((a, 1), (b, -1)):
            beam([x0, y, float(ramp(x0)) - .06], [x1, y, float(ramp(x1)) - .06], .12, .2, OAK, 1.2)
            q = [[x0, y, -2.7], [x1, y, -2.7], [x1, y, float(ramp(x1)) - .1], [x0, y, float(ramp(x0)) - .1]]
            quad(q if s > 0 else q[::-1], STEEL, 1.)
    quad([[u0, b, -2.7], [u0, a, -2.7], [u0, a, float(ramp(u0))], [u0, b, float(ramp(u0))]], OAK, 1.)
    for y in (a + .2, b - .2):
        post((-31.2, y), .22, .22, G_FLOOR, G_FLOOR + 1.1, OAK, 0)
    bx(WEST_S, -2.05, -2.3, .5, 4.1, .31, KERB, TURN, .6)                                  # the step into the new gallery
    # the portico : two cheeks and a lintel of wood
    p0, p1, half, top = -24.7, -22.0, 1.82, 2.15
    for s in (-1, 1):
        y = v + s * (half - .15)
        bx((p0 + p1) / 2, y, -2.7, p1 - p0, .3, top + 2.7, CLAD, 0, .6)
        bx(p0 - .03, y, -2.7, .1, .36, top + 2.7, OAK, 0, .8)
    bx((p0 + p1) / 2, v, top - .32, p1 - p0, 2 * half - .6, .3, CLAD, 0, .6)
    bx(p0 - .03, v, top - .36, .1, 2 * half - .66, .36, OAK, 0, .8)


def furnish_refectory():
    z = R_FLOOR
    # who welcomes, by the door
    for u, v, l, w, a in ((-7.6, -10.6, 2.8, .7, np.pi / 2), (-8.65, -9.55, 1.6, .7, 0)):
        bx(u, v, z, l, w, 1.0, CLAD, a, .6), bx(u, v, z + 1.0, l + .06, w + .08, .06, KERB, a, .8)
    bx(-7.55, -11.2, z + 1.06, .05, .5, .34, STEEL, 0), bx(-8.5, -9.55, z + 1.06, .3, .22, .02, PAPER, 0)
    # the shop
    shelf((-11.45, -12.4), (-11.45, -6.7), z, 2.2, .36, (1, 0), 3)
    shelf((-10.6, -12.66), (-7.0, -12.66), z, 2.0, .34, (0, 1), 4)
    rng = np.random.default_rng(6)
    for u, v in ((-9.3, -7.7), (-7.7, -6.0)):
        table(u, v, z, 1.7, .85)
        for _ in range(16):
            bx(u + rng.uniform(-.7, .7), v + rng.uniform(-.3, .3), z + .74, rng.uniform(.1, .22), rng.uniform(.08, .16), rng.uniform(.03, .2), rng.choice([PAPER, CLOTH, BRASS, KERB]), rng.uniform(0, .3), 9)
    # the abbey in small, where the tour starts : what stands is pale, the new roofs are of copper
    bx(-.2, -7.3, z, 2.5, 2.2, .86, CLAD, 0, .6), bx(-.2, -7.3, z + .86, 2.6, 2.3, .04, KERB, 0, .6)
    k, o = .033, np.array([-.2, -7.3]) - np.array([.5, 13.5]) * .033
    y = z + .9
    def small(a, b, h, ridge=None, mat=MODEL, roof=None):
        (x0, y0), (x1, y1) = np.array(a) * k + o, np.array(b) * k + o
        bx((x0 + x1) / 2, (y0 + y1) / 2, y, x1 - x0, y1 - y0, h * k, mat, 0, 9)
        if ridge:
            h, r = y + h * k, y + ridge * k
            if x1 - x0 > y1 - y0:
                m = (y0 + y1) / 2
                quad([[x0, y0, h], [x1, y0, h], [x1, m, r], [x0, m, r]], roof or MODEL, 9), quad([[x1, y1, h], [x0, y1, h], [x0, m, r], [x1, m, r]], roof or MODEL, 9)
                quad([[x0, y1, h], [x0, y0, h], [x0, m, r], [x0, m, r]], MODEL, 9), quad([[x1, y0, h], [x1, y1, h], [x1, m, r], [x1, m, r]], MODEL, 9)
            else:
                m = (x0 + x1) / 2
                quad([[x0, y1, h], [x0, y0, h], [m, y0, r], [m, y1, r]], roof or MODEL, 9), quad([[x1, y0, h], [x1, y1, h], [m, y1, r], [m, y0, r]], roof or MODEL, 9)
                quad([[x0, y0, h], [x1, y0, h], [m, y0, r], [m, y0, r]], MODEL, 9), quad([[x1, y1, h], [x0, y1, h], [m, y1, r], [m, y1, r]], MODEL, 9)
    small((11.9, -13.5), (25.2, 20.4), 7.2, 10.4), small((-22, -3.5), (-16, 26), 6.5, 8), small((-21, -14.5), (-11.4, -4), 6.8, 9), small((3, -14.5), (11.9, -3.5), 6.8, 9)
    small((-11.4, -14), (3, -4), 6.8, 9, CLAD, COPPER), small((-23, 30), (13, 41.4), 7, 10.6, CLAD, COPPER)
    small((-15.7, -3.6), (11.9, .4), 3.4, None, CLAD), small((7, .4), (11.9, 29), 3.4, None, CLAD), small((-14.3, 24), (7, 29), 3.4, None, CLAD)
    for a, b, h in (((20.4, 20.8), (27, 31), 11), ((20.4, 40), (27, 46.5), 11)):
        small(a, b, h)
    for u, v, r in ((-31.4, -16.5, 4.8), (25.6, -13.3, 3.8)):
        turn([u * k + o[0], v * k + o[1], y], [(r * k, 0), (r * k, 8 * k), (.001, 11 * k)], MODEL, k=14)
    for u, v in ((-3.6, -8.9), (-3.6, -6.4)):
        bench((u, v), 0, 1.8, z)
    for u in (-9.4, -3.65, .4):
        for v in (-11.4, -6.1):
            lamp(u, v, z + 2.25, R_UP - R_SLAB + .1)
    # upstairs : one room, for talks and seminars
    z = R_UP
    for i in range(6):
        for v in (-12.0, -11.35, -10.7, -10.05, -7.7, -7.05, -6.4, -5.75):
            chair(-5.9 + i * 1.0, v, z, np.pi)
    bx(-11.45, -8.8, z + .75, .06, 4.2, 2.35, SCREEN, 0, .5), bx(-11.5, -8.8, z + .69, .06, 4.32, 2.47, STEEL, 0, 1.)
    table(-9.6, -11.2, z, .7, 1.9), chair(-10.2, -11.2, z, 0), chair(-10.2, -10.6, z, 0)
    bx(-9.4, -6.6, z, .5, .6, 1.12, CLAD, 0)
    for u in (-9., -3.65, .6):
        for v in (-10.6, -6.9):
            lamp(u, v, z + 2.75, float(r_roof(0, v)) - .2)


# ---------------------------------------------------------------------------------------------- the nave
def nave():
    roof = lambda u, v: n_roof(u, v)
    u0, u1 = -24.2, 13.85
    shape = rect(u0, N_EAVES[0], u1, N_AXIS)
    shape = shape.difference(rect(u0 - 1, 20, STUB[0], STUB[1]))   # around the stub of the old tower
    sheet(shape, roof, COPPER, .16), sheet(rect(u0, N_AXIS, u1, N_EAVES[1]), roof, COPPER, .16)
    gap = (u1 - u0 - .08) / 19
    seams([(u0 + .04, N_AXIS), (u1 - .04, N_AXIS)], (0, N_EAVES[1] - N_AXIS), roof, gap)
    for k in range(20):
        u = u0 + .04 + k * gap
        a, b = (u, N_AXIS), (u, STUB[1] if u < STUB[0] else N_EAVES[0])
        beam([*a, float(roof(*a)) + .05], [*b, float(roof(*b)) + .05], .07, .07, SEAM, 2.4)
    beam([u0, N_AXIS, N_RIDGE + .07], [u1, N_AXIS, N_RIDGE + .07], .34, .09, SEAM, 1.5)
    z = lambda v: float(roof(0, v)) - .34
    for i, u in enumerate(N_BAYS):
        held_truss(u, (32.1 if u < STUB[0] else 29.3, 42.1), N_AXIS, z, .18, .4, .7)
    for v in (29.5, 30.9, 32.3, 33.7, 35.2, 35.8, 37.3, 38.7, 40.1, 41.6):
        beam([STUB[0] if v < STUB[1] + .1 else u0 + .05, v, float(roof(0, v)) - .16], [u1 - .05, v, float(roof(0, v)) - .16], .11, .19, OAK, 2.)
    # the floor, on a base of granite
    poly(rect(N_W - .1, 31.0, N_E + .1, 40.2), N_FLOOR, SLABS, .75)
    panel((N_W - .75, 41.45), (N_E + .1, 41.45), -1.35, N_FLOOR + .16, .1, GRANITE)
    panel((N_W - .7, 31.9), (N_W - .7, 41.4), -1.35, N_FLOOR, .1, GRANITE)
    # south, over the old wall : a band of glass
    v = 30.2
    top = float(roof(0, v)) - .36
    beam([STUB[0], v, 4.02], [N_E, v, 4.02], .3, .16, OAK, 1.)
    pane((STUB[0], v), (N_E, v), 4.0, top)
    for u in np.linspace(STUB[0] + .1, N_E - .1, 19):
        post((u, v), .1, .16, 4.0, top, OAK, 0)
    # and around the old tower
    pane((STUB[0], v), (STUB[0], STUB[1]), 4.0, [top, float(roof(0, STUB[1])) - .2]), pane((N_W, STUB[1]), (STUB[0], STUB[1]), 3.4, float(roof(0, STUB[1])) - .2)
    beam([N_W, STUB[1], 3.4], [STUB[0], STUB[1], 3.4], .16, .16), post(STUB, .16, .16, 3.4, float(roof(0, STUB[1])) - .2, OAK, 0)
    # north : granite every other bay, wood in between, and windows closer and closer towards the altar
    mid, thick = (N_IN_N + N_OUT_N) / 2, N_OUT_N - N_IN_N
    top = float(roof(0, mid)) - .36
    for i, u in enumerate(N_BAYS):
        if i % 2 == 0:
            bx(u, mid, -1.3, 1.3, thick, N_TOP + 1.3 + .3, GRANITE, 0, .5)
        else:
            bx(u, mid, N_FLOOR, .62, .5, N_TOP - N_FLOOR, OAK, 0, .8)
        post((u, mid), .2, .3, N_TOP, z(mid) - .02, OAK, 0)
    for i, count in enumerate((1, 1, 2, 2, 3, 3)):
        a = N_BAYS[i] + (.65 if i % 2 == 0 else .31)
        b = N_BAYS[i + 1] - (.65 if i % 2 else .31)
        slit = .55 if count < 3 else .5
        w = (b - a - count * slit) / (count + 1)
        x = a
        for k in range(count + 1):
            wide = w
            # a panel, with its two faces, deep as the wall ; its returns make the embrasures
            for y, m in ((N_OUT_N - .12, CLAD), (N_IN_N + .16, CLAD)):
                panel((x, y), (x + wide, y), N_FLOOR + .16, N_TOP, .2, m)
            panel((x, mid), (x + wide, mid), N_TOP - .02, N_TOP + .02, thick - .1, OAK)
            for e in ((x + .08,) if k else ()) + ((x + wide - .08,) if k < count else ()):
                bx(e, mid, N_FLOOR + .16, .16, thick - .4, N_TOP - N_FLOOR - .16, OAK, 0, .8)
            x += wide
            if k < count:
                pane((x, mid), (x + slit, mid), N_FLOOR + .16, N_TOP)
                bx(x + slit / 2, mid, N_FLOOR, slit, thick - .1, .16, KERB, 0, .8)
                x += slit
    bx((N_W + N_E) / 2, mid, N_FLOOR - .02, N_E - N_W, thick - .06, .18, GRANITE, 0, .8)
    beam([N_W, mid, N_TOP + .18], [N_E, mid, N_TOP + .18], .5, .18, OAK, 1.)
    pane((N_W, mid), (N_E, mid), N_TOP + .18, top)
    for u in np.arange(N_W + .3, N_E, 1.94):
        post((u, mid), .08, .14, N_TOP + .18, top, OAK, 0)
    # west : a front of upright timbers, glass between them, and the door
    u = N_W
    head = lambda v: float(roof(0, v)) - .36
    vs = np.arange(32.2, 40.5, .44)
    for v in vs:
        if abs(v - N_AXIS) < 1.3:
            if abs(v - N_AXIS) > .3:
                bx(u, v, 3.45, .5, .13, head(v) - 3.45, OAK, 0, .9)
            continue
        bx(u, v, N_FLOOR, .55, .13, head(v) - N_FLOOR, OAK, 0, .9)
    for a, b in zip(np.r_[STUB[1], N_AXIS][:-1], [N_AXIS]):
        pane((u, a), (u, b), 3.45, [head(a), head(b)]), pane((u, b), (u, 40.6), 3.45, [head(b), head(40.6)])
    pane((u, STUB[1]), (u, N_AXIS - 1.2), N_FLOOR, 3.45), pane((u, N_AXIS + 1.2), (u, 40.6), N_FLOOR, 3.45)
    for v in (N_AXIS - 1.28, N_AXIS + 1.28):
        bx(u - .3, v, N_FLOOR, 1.3, .16, 3.6, OAK, 0, .8)
    bx(u - .3, N_AXIS, 3.3, 1.3, 2.72, .18, OAK, 0, .8)
    for s in (-1, 1):                            # its two leaves, open
        a, l = np.radians(100 if s > 0 else -100), 1.16
        bx(u - .1 + np.cos(a) * -l / 2 - .06, N_AXIS + s * 1.18 - .0, N_FLOOR + .02, l, .07, 3.2, CLAD, 0, .6)
    bx(u, (STUB[1] + 40.6) / 2, -1.4, .62, 40.6 - STUB[1], 1.39 + N_FLOOR, GRANITE, 0, .7)      # the sill it stands on
    # what one climbs to it
    for i in range(3):
        h = N_FLOOR - .17 * (i + 1)
        w = 2.3 + .6 * i
        bx(u - .75 - .45 * (i + 1) / 1 + .1, N_AXIS, -1.4, .9 * (i + 1) * .5 + .55, 2 * w, h + 1.4 + .0, GRANITE, 0, .7)
    bx(u - .55, N_AXIS, -1.4, .7, 4., N_FLOOR + 1.4, GRANITE, 0, .7)
    furnish_nave()


def furnish_nave():
    z = N_FLOOR
    # the altar, near the glass and the ruins of the first choir
    bx(9.4, N_AXIS, z, 4.4, 6.6, .16, SLABS, 0, .7)
    bx(9.4, N_AXIS, z + .16, .95, 1.9, .9, GRANITE, 0, .5), bx(9.4, N_AXIS, z + 1.06, 1.05, 2.1, .1, KERB, 0, .6)
    bx(7.9, N_AXIS + 2.4, z + .16, .5, .6, 1.12, OAK, 0)
    for v in (N_AXIS - .75, N_AXIS + .75):
        turn([9.4, v, z + 1.16], [(.05, 0), (.03, .03), (.018, .3), (.001, .3)], BRASS, k=8), turn([9.4, v, z + 1.46], [(.012, 0), (.012, .16), (.001, .17)], PAPER, k=6)
    for i in range(15):
        for s in (-1, 1):
            for k in range(6):
                chair(-15.5 + i * 1.18, N_AXIS + s * (.95 + .56 * k), z, 0)
    for u in N_BAYS[1:-1] + 2.95:
        for v in (N_AXIS - 2.3, N_AXIS + 2.3):
            lamp(u, v, 3.7, float(n_roof(0, v)) - .2)
    for u in (-20.5, -19.0):
        table(u, 38.9, z, 1.3, .6)
    rng = np.random.default_rng(2)
    for _ in range(14):
        bx(rng.uniform(-21, -18.5), rng.uniform(38.7, 39.1), z + .74, .15, .21, rng.uniform(.01, .06), PAPER, rng.uniform(-.2, .2), 9)


def front():
    """The east front of the nave alone : all of glass, on the ruins."""
    u = N_E
    head = lambda v: float(n_roof(0, v)) - .36
    vs = [31.55, N_AXIS - 1.55, N_AXIS + 1.55, 39.95]
    lines = [vs[0], (vs[0] + vs[1]) / 2, vs[1], N_AXIS, vs[2], (vs[2] + vs[3]) / 2, vs[3]]
    for a, b in zip(lines[:-1], lines[1:]):
        pane((u, a), (u, b), N_FLOOR, 2.7), pane((u, a), (u, b), 2.7, [head(a), head(b)])
    for v in lines:
        wide = v in vs
        bx(u, v, N_FLOOR if v != N_AXIS else 2.7, .26 if wide else .14, .14 if wide else .07, head(v) - (N_FLOOR if v != N_AXIS else 2.7), OAK if wide else STEEL, 0, .9)
    beam([u, 31.4, 2.8], [u, 40.1, 2.8], .16, .2)
    bx(u, N_AXIS, 2.1, .1, 3.1, .08, STEEL, 0), bx(u, N_AXIS, N_FLOOR, .05, .05, 2.4, STEEL, 0)
    for v in (-.1, .1):
        rod([u - .08, N_AXIS + v, .5], [u - .08, N_AXIS + v, 1.4], .018, BRASS)
    bx(u + .5, N_AXIS, -.7, 1.1, 5., .38, GRANITE, 0, .7)


# ---------------------------------------------------------------------------------------------- the other version
def choir():
    lo, hi = T_W - .15, T_E + .2                # outside its walls
    over = 1.1
    west, east = lo - over, 2 * T_AXIS - lo + over
    south, north = T_S - .1, T_N + 1.
    cs, cn = C_AXIS - (T_AXIS - west), C_AXIS + (T_AXIS - west)
    half = T_AXIS - west
    # the transept from south to north, the choir from its ridge towards the east
    sheet(rect(west, south, T_AXIS, north), t_roof, COPPER, .16)
    e = Polygon([(T_AXIS, south), (east, south), (east, C_AXIS - half), (T_AXIS, C_AXIS)])
    sheet(e, t_roof, COPPER, .16)
    sheet(Polygon([(T_AXIS, C_AXIS), (east, C_AXIS + half), (east, north), (T_AXIS, north)]), t_roof, COPPER, .16)
    r = APSE_R + .8                              # the ruins of the apse are wider than the choir : its roof widens towards it, to cover them
    sheet(Polygon([(T_AXIS, C_AXIS), (east, C_AXIS - half), (APSE, C_AXIS - r), (APSE, C_AXIS)]), c_roof, COPPER, .16)
    sheet(Polygon([(T_AXIS, C_AXIS), (APSE, C_AXIS), (APSE, C_AXIS + r), (east, C_AXIS + half)]), c_roof, COPPER, .16)
    low = T_RIDGE - T_SLOPE * r
    fan = np.linspace(-np.pi / 2, np.pi / 2, 15)
    P = lambda a, q, z: [APSE + q * np.cos(a), C_AXIS + q * np.sin(a), z]
    for a, b in zip(fan[:-1], fan[1:]):
        quad([P(a, .05, T_RIDGE), P(a, r, low), P(b, r, low), P(b, .05, T_RIDGE)], COPPER, 1.1)
        quad([P(a, .05, T_RIDGE - .16), P(b, .05, T_RIDGE - .16), P(b, r, low - .16), P(a, r, low - .16)], BOARDS, 1.1)
        quad([P(a, r, low - .16), P(b, r, low - .16), P(b, r, low), P(a, r, low)], COPPER, 1.1)
        beam(P(a, .1, T_RIDGE + .05), P(a, r, low + .05), .07, .07, SEAM, 2.4)
    for v in np.linspace(south + .05, north - .05, 16):
        beam([T_AXIS, v, T_RIDGE + .05], [west, v, t_roof(west, 0) + .05], .07, .07, SEAM, 2.4)
        if abs(v - C_AXIS) > half - .3:
            beam([T_AXIS, v, T_RIDGE + .05], [east, v, t_roof(east, 0) + .05], .07, .07, SEAM, 2.4)
    for u in np.linspace(east + .4, APSE, 4):
        for s in (-1, 1):
            v = C_AXIS + s * (half + (r - half) * (u - east) / (APSE - east))
            beam([u, C_AXIS, T_RIDGE + .05], [u, v, float(c_roof(u, v)) + .05], .07, .07, SEAM, 2.4)
    beam([T_AXIS, south, T_RIDGE + .07], [T_AXIS, north, T_RIDGE + .07], .34, .09, SEAM, 1.5), beam([T_AXIS, C_AXIS, T_RIDGE + .07], [APSE, C_AXIS, T_RIDGE + .07], .34, .09, SEAM, 1.5)
    # trusses
    z = lambda t, axis: T_RIDGE - T_SLOPE * abs(t - axis) - .34
    for v in (22.6, 26.6, 30.6, 40.6, 45.0, 48.9):
        held_truss(v, (west + .5, east - .5), T_AXIS, lambda t: z(t, T_AXIS), .18, .4, .7, 'v')
    for u in (22.4, 25.5, 28.5):
        held_truss(u, (C_AXIS - half + .5, C_AXIS + half - .5), C_AXIS, lambda t: z(t, C_AXIS), .18, .4, .7)
    for s, t in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        if s > 0:
            beam([T_AXIS, C_AXIS, T_RIDGE - .3], [east, C_AXIS + t * half, T_RIDGE - T_SLOPE * half - .3], .2, .36, OAK, 1.)
    # the floor, one step above that of the nave
    floor = rect(T_W, 20.9, 21.4, 49.3).union(rect(11.95, 20.2, 21.4, 31.)).union(NORTH_CHAPELS).union(rect(20, 31.4, APSE, 39.9)).union(Polygon([(APSE + APSE_R * np.cos(a), C_AXIS + APSE_R * np.sin(a)) for a in fan]))
    poly(floor, N_FLOOR + .12, SLABS, .75)
    # the crown : a band of glass all round under the roof, on a plate
    top = lambda d: T_RIDGE - T_SLOPE * d - .17
    side = T_AXIS - lo
    def crown(a, b, d, z0=T_TOP):
        a, b = np.array(a, 'f8'), np.array(b, 'f8')
        l = np.linalg.norm(b - a)
        beam([*a, z0 + .18], [*b, z0 + .18], .4, .2, OAK, 1.)
        framed(a, b, z0 + .18, top(d))
        for t in np.linspace(0, 1, max(2, int(l / 2)) + 1):
            post(a + (b - a) * t, .12, .16, z0, top(d) + .1, OAK, 0)
    crown((lo, T_S), (lo, T_N), side), crown((T_E + .1, T_S), (T_E + .1, C_AXIS - 4.6), T_E + .1 - T_AXIS), crown((T_E + .1, C_AXIS + 4.6), (T_E + .1, T_N), T_E + .1 - T_AXIS)
    crown((T_E + .1, C_AXIS - 4.6), (APSE, C_AXIS - 4.6), 4.6), crown((T_E + .1, C_AXIS + 4.6), (APSE, C_AXIS + 4.6), 4.6)
    # the west side of the north arm : granite, panels, narrow windows ; the south arm, over the old wall
    for v in (41.9, 45.4, T_N - .6):
        bx(lo, v, -.9, 1.2, 1.2, T_TOP + .9, GRANITE, 0, .6)
    for a, b in ((42.5, 44.8), (46.0, 48.4)):
        w = (b - a - 1.) / 3
        for k in range(3):
            x = a + k * (w + .5)
            panel((lo, x), (lo, x + w), N_FLOOR, T_TOP, .5)
            if k < 2:
                framed((lo, x + w), (lo, x + w + .5), N_FLOOR, T_TOP)
    vs = np.arange(T_S + .1, 30.2, .46)
    for v in vs:
        bx(lo + .1, v, 4.3, .4, .13, T_TOP - 4.3, OAK, 0, .9)
    framed((lo + .1, T_S), (lo + .1, 30.6), 4.3, T_TOP)
    # over the nave, whose roof comes against it
    a, b = 30.6, 41.3
    n = 24
    for x0, x1 in zip(np.linspace(a, b, n + 1)[:-1], np.linspace(a, b, n + 1)[1:]):
        h0, h1 = float(n_roof(0, x0)) - .1, float(n_roof(0, x1)) - .1
        for s in (.12, -.12):
            q = [[lo + s, x0, h0], [lo + s, x1, h1], [lo + s, x1, T_TOP], [lo + s, x0, T_TOP]]
            quad(q if s > 0 else q[::-1], CLAD, .9)
    for v in (N_IN_S - .2, 40.6):
        bx(lo, v, N_FLOOR, .5, .7, T_TOP - N_FLOOR, GRANITE, 0, .6)
    # the north front : upright timbers between two piers of granite, and a door ; the south gable, over the dormitory
    v = T_N
    g = lambda u: float(t_roof(u, 0)) - .2
    bx((lo + T_E) / 2, v, -.95, T_E - lo, .62, .95 + N_FLOOR + .12, GRANITE, 0, .7)      # the sill they stand on
    for u in np.arange(lo + .9, 20.9, .46):
        if abs(u - 16.9) < 1.1:
            bx(u, v, 3.2, .13, .5, g(u) - 3.2, OAK, 0, .9)
        else:
            bx(u, v, N_FLOOR, .13, .55, g(u) - N_FLOOR, OAK, 0, .9)
    bx(T_E + .3, v, -.9, 1.1, 1.2, T_TOP + .9, GRANITE, 0, .6)
    for a, b in ((lo, T_AXIS), (T_AXIS, T_E + .3)):
        framed((a, v), (b, v), 3.2, [g(a), g(b)])
        framed((a, v) if a < T_AXIS else (T_AXIS + 1.1, v), (T_AXIS - 1.1, v) if a < T_AXIS else (b, v), N_FLOOR, 3.2)
    bx(T_AXIS, v, 3.05, 2.6, .8, .16, OAK, 0)
    for s in (-1, 1):
        bx(T_AXIS + s * 1.2, v, N_FLOOR, .16, .8, 3.4, OAK, 0), bx(T_AXIS + s * 1.08, v + .56, N_FLOOR, .07, 1.06, 3.3, CLAD, 0, .6)    # its leaves stand open
    for u in np.arange(lo + .5, 20.9, .46):
        bx(u, T_S + .1, 7.6, .13, .4, g(u) - 7.6, OAK, 0, .9)
    for a, b in ((lo, T_AXIS), (T_AXIS, T_E + .3)):
        framed((a, T_S + .1), (b, T_S + .1), 7.6, [g(a), g(b)])
    # the apse : panels and glass in turn on its low ruins, between two piers
    fan = np.linspace(-np.pi / 2, np.pi / 2, 31)
    for i, (a, b) in enumerate(zip(fan[:-1], fan[1:])):
        p, q = np.array(P(a, APSE_R, 0)[:2]), np.array(P(b, APSE_R, 0)[:2])
        if i in (9, 20):
            m = (p + q) / 2
            bx(*m, -.9, .8, .75, T_TOP + .9, GRANITE, (a + b) / 2, .6)
        elif i % 2:
            framed(p, q, N_FLOOR, T_TOP)
        else:
            panel(p, q, N_FLOOR - .3, T_TOP, .4)
        d = np.linalg.norm((p + q) / 2 - [APSE, C_AXIS])
        beam([*p, T_TOP + .18], [*q, T_TOP + .18], .4, .2, OAK, 1.)
        framed(p, q, T_TOP + .18, top(d))
    # over the chapels, whose old walls stop short : flat roofs of copper
    for v0, v1, ends in ((21.0, 30.9, (23.6, 28.4)), (40.3, 48.9, (42.8, 47.2))):
        shape = rect(T_E - .1, v0 - .1, 26.4, v1 + (.5 if v0 > 40 else 0))
        from shapely.geometry import Point
        for c in ends:
            shape = shape.union(Point(26.0, c).buffer(2.35))
        sheet(shape, lambda u, v: CHAPELS, COPPER, .22, BOARDS, 1.1)
    # the chapel that has lost its wall, to the north : panels and glass in turn, as on the plan of 2021
    for t in np.linspace(0, 1, 9)[:-1]:
        a, b = np.array([21.4 + 4.4 * t, T_N - .5]), np.array([21.4 + 4.4 * (t + .125), T_N - .5])
        (panel(a, b, N_FLOOR - .3, CHAPELS - .22, .3) if int(t * 8) % 2 == 0 else framed(a, b, N_FLOOR, CHAPELS - .22))
    bend = np.linspace(np.pi / 2, -.5, 12)
    for k, (a, b) in enumerate(zip(bend[:-1], bend[1:])):
        o = np.array([25.8, 46.9])
        p, q = o + 2.2 * np.array([np.cos(a), np.sin(a)]), o + 2.2 * np.array([np.cos(b), np.sin(b)])
        (panel(p, q, N_FLOOR - .3, CHAPELS - .22, .3) if k % 2 == 0 else framed(p, q, N_FLOOR, CHAPELS - .22))
    fill(q)


def fill(end):
    """Glass wherever the old walls have a hole or stop short, so that no wind comes in. It stands in the thickness of the masonry, from the floor
    up : it only shows where the stone is missing. Not on the drawings. end : where the wall of the lost chapel stops."""
    def along(way, z0, z1):
        for a, b in zip(way[:-1], way[1:]):
            framed(a, b, z0, z1)
    top = CHAPELS - .22
    for s in (-1, 1):                            # the two sides of the choir, then what joins them to the apse, which is wider
        v, w = C_AXIS + s * 4.75, C_AXIS + s * APSE_R
        framed((21.4, v), (APSE, v), N_FLOOR, T_TOP + .1)
        framed((APSE, v), (APSE, w), N_FLOOR, [float(c_roof(0, v)) - .17, float(c_roof(0, w)) - .17])
        for y in (v, w):
            post((APSE, y), .2, .2, N_FLOOR - .3, float(c_roof(0, y)) - .12, OAK, 0)
    # the round ends of the chapels, north then south
    along([(26., 40.6), (26.35, 41.9), (26.65, 42.6), (26.75, 43.4), (26.65, 44.2), (26.35, 45.), (26., 45.6), tuple(end)], N_FLOOR, top)
    along([(26.1, 30.6), (26.55, 29.6), (26.75, 28.8), (26.8, 28.), (26.75, 27.2), (26.55, 26.4), (26.15, 25.7), (26.55, 25.), (26.8, 24.2), (26.8, 23.4), (26.6, 22.6),
           (26.1, 21.8), (25.4, 21.25), (24.6, 21.05), (21., 21.05), (21., 20.7)], N_FLOOR, top)
    bx(21.5, 25.9, -1.2, .5, 10., 1.2 + N_FLOOR + .11, GRANITE, 0, .7)      # the step of the two chapels to the south, where their old floor starts
    # the south arm : the doors and the ragged top of its old walls, up to the timbers, which stand on a beam
    framed((11.95, 20.3), (11.95, 31.), N_FLOOR, 4.25)
    bx(12.45, 25.7, 4.2, 1.3, 10.4, .16, OAK, 0, .8)
    framed((11.95, 20.15), (21., 20.75), N_FLOOR, 7.55)
    bx(16.8, 20.5, 7.5, 8.6, .95, .16, OAK, 0, .8)


if __name__ == '__main__':
    galleries(), refectory(), west_way(), nave(), save('base')
    front(), save('front')
    choir(), save('choir')
