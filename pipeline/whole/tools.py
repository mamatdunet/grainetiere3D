"""What the whole abbey is built with, on top of walls/kit.py : walls with two faces and the openings through both, vaults and their ribs,
spiral stairs, roof trusses, balustrades, smooth curves. Axes u (east), v (north), z up, in metres. Materials : see kit.py and life.py."""
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'walls'))
import kit
from kit import Wall, box, quad, slab, turn

TILES, PLASTER, RUBBLE, STONE, FLOOR, GLASS, WOOD, IRON, PAVING = 3, 10, 11, 12, 13, 14, 15, 16, 17
_smooth = []                                    # ranges of pieces whose edges are rounded, and up to what angle
rot = lambda a: (np.array([np.cos(a), np.sin(a), 0]), np.array([-np.sin(a), np.cos(a), 0]))


def furniture(ground):
    """The furniture of walls/life.py : its tools, without what it lays out."""
    source = (HERE.parent / 'walls' / 'life.py').read_text()
    argv, sys.argv = sys.argv, ['life.py', str(ground)]
    space = {}
    exec(compile(source[:source.index('# ---- the church')], 'life.py', 'exec'), space)
    sys.argv = argv
    return space


@contextmanager
def smooth(angle=40):
    first = len(kit.V)
    yield
    _smooth.append((first, len(kit.V), np.cos(np.radians(angle))))


def save(name, cull=None):
    """One normal at each corner, those of the curves rounded."""
    sizes = np.cumsum([0] + [len(q) for q in kit.V])
    q, n, m = np.concatenate(kit.V), np.concatenate(kit.N), np.concatenate(kit.M)
    corner = np.repeat(n[:, None], 4, 1).astype('f8')
    for first, last, least in _smooth:
        a, b = sizes[first], sizes[last]
        p, face, mat = q[a:b].reshape(-1, 3), np.repeat(n[a:b], 4, 0), np.repeat(m[a:b], 4)
        key = np.column_stack([np.round(p * 500), mat]).astype('i8')
        _, same = np.unique(key, axis=0, return_inverse=True)
        same = same.ravel()
        order = np.argsort(same, kind='stable')
        starts = np.flatnonzero(np.r_[True, np.diff(same[order]) > 0, True])
        out = face.copy()
        for s, e in zip(starts[:-1], starts[1:]):
            k = order[s:e]
            if e - s > 1:
                near = face[k] @ face[k].T > least
                out[k] = near @ face[k]
        corner[a:b] = (out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)).reshape(-1, 4, 3)
    k = cull(q, q.mean(1)) if cull else slice(None)
    np.savez(name, q=q[k], n=corner[k], m=m[k])
    print(name, 'quads', len(q[k]))
    kit.V.clear(), kit.N.clear(), kit.M.clear(), _smooth.clear()


def bx(u, v, z, l, w, h, mat, a=0., div=.6):    # by its middle
    e, f = rot(a)
    box(np.array([u, v, z]) - e * l / 2 - f * w / 2, e * l, f * w, h, mat, div)


def poly(points, z, mat, div=.5, down=False):
    """A flat floor or ceiling of any shape, anticlockwise from above, cut in pieces small enough for the light."""
    from shapely.geometry import Polygon, box as cell
    p = points if hasattr(points, 'area') else Polygon(points)
    z = z if callable(z) else (lambda u, v, h=z: h)
    a, b, c, d = p.bounds
    us, vs = np.linspace(a, c, max(1, int(np.ceil((c - a) / div))) + 1), np.linspace(b, d, max(1, int(np.ceil((d - b) / div))) + 1)
    import shapely
    for u0, u1 in zip(us[:-1], us[1:]):
        for v0, v1 in zip(vs[:-1], vs[1:]):
            part = p.intersection(cell(u0, v0, u1, v1))
            for piece in getattr(part, 'geoms', [part]):
                if piece.geom_type != 'Polygon' or piece.area < 1e-5:
                    continue
                if abs(piece.area - (u1 - u0) * (v1 - v0)) < 1e-7:
                    rings = [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]]
                else:
                    rings = [list(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(piece).geoms]
                for r in rings:
                    r = [[x, y, z(x, y)] for x, y in r]
                    s = sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r)))
                    if (s < 0) != down:
                        r = r[::-1]
                    if len(r) == 3:
                        r.append(r[2])
                    quad(r, mat, 9)


def outline(x0, x1, z0, z1, arch, n=14):
    p = [(x0, z0), (x1, z0)]
    if not arch:
        return p + [(x1, z1), (x0, z1)]
    c, r = (x0 + x1) / 2, (x1 - x0) / 2
    return p + [(c + r * np.cos(a), z1 - arch + arch * np.sin(a)) for a in np.linspace(0, np.pi, n + 1)]


class Thick:
    """A wall seen from its two sides : its outside runs from a (left) to b (right), its inside is given the same way round, from a's end to b's."""

    def __init__(s, a, b, ia, ib, z0, top, out=RUBBLE, inn=RUBBLE, iz=None, itop=None):
        s.o = Wall(a, b, z0, top, mat=out)
        s.i = Wall(ib, ia, z0 if iz is None else iz, itop if itop is not None else top, mat=inn)

    def across(s, x):
        """Where a place of the outside falls on the inside, and how thick the wall is there."""
        p = s.o.a + s.o.d * x
        d = -s.o.n
        t = ((s.i.a - p) @ s.i.n) / (d @ s.i.n)
        return float((p + d * t - s.i.a) @ s.i.d), float(t)

    def opening(s, x, w, z, h, arch=0., kind='window', mull=(1, 1), frame=.2, hood=False, set_=.32, wide=.22, drop=.3, rise=.12, mat=STONE, leaf=None):
        """x : its middle along the outside. A window opens wide on the inside ; a door goes straight through, leaf ('in', side) stands open."""
        c, t = s.across(x)
        if kind in ('open', 'door'):
            s.o.hole(x - w / 2, x + w / 2, z, z + h, arch=arch, kind='open', frame=frame, depth=t)
            s.i.hole(c - w / 2, c + w / 2, z, z + h, arch=arch, kind='open', frame=frame * .8, depth=.02)
            quad([s.o.P(x - w / 2, z, .03), s.o.P(x + w / 2, z, .03), s.o.P(x + w / 2, z, -t - .01), s.o.P(x - w / 2, z, -t - .01)], mat)
            if kind == 'door':
                side = leaf if leaf is not None else 1
                door(s, x, w, z, h, arch, side, t)
            return
        s.o.hole(x - w / 2, x + w / 2, z, z + h, arch=arch, kind=kind, mull=mull, frame=frame, hood=hood, depth=set_)
        ar = arch * (w / 2 + wide) / (w / 2) if arch else 0.
        ar = min(ar, h + rise + drop - .1)
        big = (c - w / 2 - wide, c + w / 2 + wide, z - drop, z + h + rise + (ar - arch if arch else 0), ar)
        s.i.h.append(big)
        a, b = outline(*big), outline(c - w / 2, c + w / 2, z, z + h, arch)
        with smooth(30):
            for k in range(len(a)):
                j = (k + 1) % len(a)
                quad([s.i.P(*a[k], 0), s.i.P(*a[j], 0), s.i.P(*b[j], -(t - set_)), s.i.P(*b[k], -(t - set_))], mat, .4)
        # A frame of stones laid round it, flush with the wall
        n = s.i.mat
        for k in range(1, len(a)):
            j = (k + 1) % len(a)
            m = np.array([c, big[3] - ar])
            g = lambda q: ((q[0] - m[0]) * (1 + .16 / (w / 2 + wide)) + m[0], max(q[1], big[2]) + (.16 * (q[1] - m[1]) / ar if ar and q[1] > m[1] else (.16 if not ar and q[1] > z else 0)))
            quad([s.i.P(*a[k], .012), s.i.P(*g(a[k]), .012), s.i.P(*g(a[j]), .012), s.i.P(*a[j], .012)], STONE, .4)

    def build(s):
        s.o.build()
        s.i.build()


def door(w, x, wd, z, h, arch, side, t):
    """Its leaf of oak, open against the side of the passage. side : 1 or -1, which jamb carries it."""
    o, d, n = w.o.a + w.o.d * (x + side * (wd / 2 - .07)), w.o.d, -w.o.n
    l = min(wd - .08, t - .06) if t > .5 else wd - .1
    top = z + h - arch * .75 - .03
    e = np.array([*n, 0]) * l
    f = np.array([*(-d * side), 0]) * .055
    p = np.array([*(o + n * .03), z + .02])
    if np.cross(e, f)[2] < 0:
        p, f = p + f, -f
    box(p, e, f, top - z, WOOD)
    for zz in (.3, top - z - .4):
        box(p - f * .12 + [0, 0, zz], e * .94, f * 1.24, .07, IRON)


def segment(a, b, w, h, mat, up=(0, 0, 1), div=.6):
    """A beam from a to b, w wide and h high, its top on the line."""
    a, b = np.array(a, 'f8'), np.array(b, 'f8')
    d = (b - a) / np.linalg.norm(b - a)
    s = np.cross(d, up)
    s /= np.linalg.norm(s)
    y = np.cross(s, d)
    if y @ np.array(up, 'f8') < 0:
        y = -y
    c = [s * w / 2, -s * w / 2, -s * w / 2 - y * h, s * w / 2 - y * h]
    p, q = [a + x for x in c], [b + x for x in c]
    for i in range(4):
        j = (i + 1) % 4
        quad([p[j], p[i], q[i], q[j]], mat, div)
    quad(p, mat, div)
    quad(q[::-1], mat, div)


def curve(points, w, h, mat, up=(0, 0, 1), angle=40):
    """A rib : a bevelled bar along points, below them."""
    p = np.array(points, 'f8')
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    chord = p[-1] - p[0]
    s = np.cross(chord, up)
    s /= np.linalg.norm(s)
    y = np.cross(t, s)
    y *= np.sign(y[:, 2:].sum() or 1)
    shape = [(-.5, 0), (-.5, -.55), (-.26, -1), (.26, -1), (.5, -.55), (.5, 0)]
    ring = [p + s * a * w + y * b * h for a, b in shape]
    with smooth(angle):
        for a, b in zip(ring[:-1], ring[1:]):
            for i in range(len(p) - 1):
                q = np.array([a[i], b[i], b[i + 1], a[i + 1]])
                out = q.mean(0) - (p[i] + p[i + 1]) / 2 + (y[i] + y[i + 1]) * h / 4
                quad(q if np.cross(q[1] - q[0], q[3] - q[0]) @ out > 0 else q[::-1], mat, 9)


def pointed(x, rise=1.13):
    """The height, from 0 to 1, of an arch of half width 1 : round if rise is 1, more and more pointed above."""
    e = (rise * rise - 1) / 2
    return np.sqrt(np.maximum((1 + e) ** 2 - (np.abs(x) + e) ** 2, 0)) / np.sqrt(1 + 2 * e)


def vault(corners, spring, crown, mat=PLASTER, rib=(.17, .17), n=14, walls=(1, 1, 1, 1), rise=1.13, ribs=STONE):
    """A bay under crossed ribs. corners : south-west, south-east, north-east, north-west. walls : whether to rib its south, east, north, west sides."""
    c = [np.array(x, 'f8') for x in corners]
    at = lambda x, y: (1 - y) * ((1 - x) * c[0] + x * c[1]) + y * ((1 - x) * c[3] + x * c[2])
    h = lambda x, y: spring + (crown - spring) * np.maximum(pointed(2 * x - 1, rise), pointed(2 * y - 1, rise))
    g = (1 - np.cos(np.linspace(0, np.pi, n + 1))) / 2
    P = [[np.array([*at(x, y), h(x, y)]) for x in g] for y in g]
    with smooth(24):
        for j in range(n):
            for i in range(n):
                q = [P[j][i], P[j][i + 1], P[j + 1][i + 1], P[j + 1][i]]
                # Cut along the groin, where two cells meet.
                if i == j:
                    quad([q[0], q[2], q[1], q[1]], mat, 9), quad([q[0], q[3], q[2], q[2]], mat, 9)
                elif i == n - 1 - j:
                    quad([q[1], q[0], q[3], q[3]], mat, 9), quad([q[1], q[3], q[2], q[2]], mat, 9)
                else:
                    quad(q[::-1], mat, 9)
    if not ribs:
        return
    s = (1 - np.cos(np.linspace(0, np.pi, 25))) / 2
    for f in (lambda t: (t, t), lambda t: (1 - t, t)):
        curve([[*at(*f(t)), h(*f(t)) + .01] for t in s], *rib, ribs)
    sides = ((lambda t: (t, 0)), (lambda t: (1, t)), (lambda t: (t, 1)), (lambda t: (0, t)))
    for k, f in enumerate(sides):
        if walls[k]:
            curve([[*at(*f(t)), h(*f(t)) + .01] for t in s], rib[0] * walls[k], rib[1] * 1.1, ribs)
    m = at(.5, .5)
    with smooth(50):
        turn([*m, crown - rib[1] - .05], [(0, 0), (.1, .01), (.15, .05), (.15, .16), (.1, .2)], ribs, k=14)


def barrel(a, b, w0, w1, spring, crown, mat, rise=1.1, n=18, div=.7):
    """A long vault from a to b, w0 and w1 wide at its ends."""
    a, b = np.array(a, 'f8'), np.array(b, 'f8')
    d = (b - a) / np.linalg.norm(b - a)
    s = np.array([-d[1], d[0]])
    x = -np.cos(np.linspace(0, np.pi, n + 1))
    k = max(1, int(np.linalg.norm(b - a) / div))
    P = [[[*(a + (b - a) * t + s * o * (w0 + (w1 - w0) * t) / 2), spring + (crown - spring) * pointed(o, rise)] for o in x] for t in np.linspace(0, 1, k + 1)]
    with smooth(30):
        for p, q in zip(P[:-1], P[1:]):
            for i in range(n):
                quad([p[i], p[i + 1], q[i + 1], q[i]], mat, 9)


def column(u, v, z0, z1, r=.17, cap=.34, k=20):
    """A round pillar on its base, under a carved head."""
    bx(u, v, z0, 3 * r, 3 * r, .12, STONE)
    with smooth(35):
        turn([u, v, z0 + .12], [(1.42 * r, 0), (1.45 * r, .05), (1.3 * r, .08), (1.12 * r, .11), (1.24 * r, .16), (1.18 * r, .2), (r, .23), (r * .96, z1 - z0 - .12 - cap)], STONE, k=k)
        turn([u, v, z1 - cap], [(r * .96, 0), (1.14 * r, .02), (1.14 * r, .05), (r, .07), (1.1 * r, .13), (1.45 * r, cap - .1), (1.6 * r, cap - .09)], STONE, k=k)
    for a in range(8):                          # leaves under the corners of its head
        e, f = rot(a * np.pi / 4 + np.pi / 8)
        p = np.array([u, v, z1 - cap + .08])
        o = [p + e * r * 1.0, p + e * r * 1.32 + [0, 0, .1], p + e * r * 1.72 + [0, 0, cap - .2]]
        for x, y, wa, wb in ((o[0], o[1], .05, .055), (o[1], o[2], .055, .02)):
            quad([x - f * wa, x + f * wa, y + f * wb, y - f * wb], STONE, 9)
    bx(u, v, z1 - .09, 3.5 * r, 3.5 * r, .09, STONE)


def corbel(u, v, z, a, s=1., mat=STONE):
    """Under the foot of ribs, against a wall that faces a."""
    e, f = rot(a)
    p = np.array([u, v, z])
    box(p - f * .2 * s, e * .24 * s, f * .4 * s, .09 * s, mat)
    w = [(.2, .17, 0), (.15, .13, -.13), (.08, .07, -.26), (.015, .02, -.36)]
    with smooth(60):
        for (d0, h0, z0), (d1, h1, z1) in zip(w[:-1], w[1:]):
            A = [p + f * -h0 * s + [0, 0, z0 * s], p + e * d0 * s + f * -h0 * s * .8 + [0, 0, z0 * s], p + e * d0 * s + f * h0 * s * .8 + [0, 0, z0 * s], p + f * h0 * s + [0, 0, z0 * s]]
            B = [p + f * -h1 * s + [0, 0, z1 * s], p + e * d1 * s + f * -h1 * s * .8 + [0, 0, z1 * s], p + e * d1 * s + f * h1 * s * .8 + [0, 0, z1 * s], p + f * h1 * s + [0, 0, z1 * s]]
            for i in range(3):
                quad([B[i], B[i + 1], A[i + 1], A[i]], mat, 9)


def ring(c, r, z0, z1, mat, a0=0., a1=2 * np.pi, inside=False, k=64, holes=(), div=.55):
    """A round wall seen from outside, or from inside. holes : (middle angle, half width in metres, bottom, top, rise of its arch)."""
    c = np.array(c, 'f8')
    cuts = set(np.linspace(a0, a1, max(2, int(np.ceil(k * (a1 - a0) / 2 / np.pi))) + 1))
    H = []
    for a, w, b, t, ar in holes:
        for turn_ in (-2 * np.pi, 0, 2 * np.pi):
            m, half = a + turn_, np.arcsin(min(w / r, .999))
            if m + half > a0 and m - half < a1:
                H.append((m - half, m + half, b, t, ar))
                cuts = {x for x in cuts if not m - half - .01 < x < m + half + .01} | set(np.clip(np.linspace(m - half, m + half, 13 if ar else 3), a0, a1))
    cuts = sorted(cuts)
    P = lambda a, z: [c[0] + r * np.cos(a), c[1] + r * np.sin(a), z]

    def head(h, a):
        x = ((a - (h[0] + h[1]) / 2) / ((h[1] - h[0]) / 2))
        return h[3] - h[4] + h[4] * np.sqrt(max(0, 1 - x * x)) if h[4] else h[3]
    with smooth(25):
        for a, b in zip(cuts[:-1], cuts[1:]):
            m, za, zb = (a + b) / 2, z0, z0
            for h in sorted((h for h in H if h[0] < m < h[1]), key=lambda h: h[2]):
                piece = [P(a, za), P(b, zb), P(b, h[2]), P(a, h[2])]
                quad(piece[::-1] if inside else piece, mat, div)
                za, zb = head(h, a), head(h, b)
            piece = [P(a, za), P(b, zb), P(b, z1), P(a, z1)]
            quad(piece[::-1] if inside else piece, mat, div)


def bore(c, ro, ri, a, wo, wi, zo, zi, ho, hi, ao, ai, mat=STONE, dc=(0, 0), set_=None, glass=None, frame=.18):
    """An opening through a round wall, from its outside (ro : width wo, foot zo, height ho, arch ao) to its inside (ri, wi, zi, hi, ai). Returns the
    two holes for ring(). set_ : how deep the pane or the shutter stands."""
    c = np.array(c, 'f8')
    e, f = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])

    def edge(r, w, z, h, ar):
        return [np.array([*(c + e * np.sqrt(max(r * r - x * x, 0)) + f * x), y]) for x, y in outline(-w / 2, w / 2, z, z + h, ar)]
    A, B = edge(ro, wo, zo, ho, ao), edge(ri, wi, zi, hi, ai)
    d = set_ or .3
    M = [p * 1. for p in A]
    for p in M:
        p[:2] -= e * d
    with smooth(30):
        for p, q in ((A, M), (M, B)):
            for i in range(len(A)):
                j = (i + 1) % len(A)
                quad([p[i], p[j], q[j], q[i]], mat, .4)
    if glass is not None:
        low = [p for p in M]
        n = len(low)
        if ao:
            m = np.mean(low, 0)
            for i in range(n):
                j = (i + 1) % n
                quad([m, low[i], low[j], low[j]], glass, 9)
        else:
            quad(low, glass, 9)
    if frame:
        m = np.array([*(c + e * ro), zo + ho - ao])
        for i in range(1, len(A)):
            j = (i + 1) % len(A)

            def big(p):
                x = (p - m) @ np.array([*f, 0])
                y = p[2] - m[2]
                s = 1 + frame / (wo / 2)
                z = p[2] + (frame * y / ao if ao and y > 0 else frame if not ao and p[2] > zo + .01 else 0)
                q = c + e * np.sqrt(max((ro + .03) ** 2 - (x * s) ** 2, 0)) + f * x * s
                return np.array([*q, z])
            o = [p + [*(e * .03), 0] for p in (A[i], A[j])]
            quad([o[0], big(A[i]), big(A[j]), o[1]], STONE, .4)
    return (a, wo / 2, zo, zo + ho, ao), (a, wi / 2, zi, zi + hi, ai)


def spiral(c, r, z0, a0, steps, way=1, newel=.13, inner=None, mat=STONE):
    """A spiral stair. steps : a list of (angle in degrees, rise) from the first one up ; way : 1 anticlockwise. Returns the height and the middle of each."""
    c = np.array(c, 'f8')
    P = lambda q, a, z: [c[0] + q * np.cos(a), c[1] + q * np.sin(a), z]
    a, z, out = np.radians(a0), z0, []
    under = .09
    for k, (turn_, rise) in enumerate(steps):
        b = a + way * np.radians(turn_)
        lo, hi = min(a, b), max(a, b)
        n = max(3, int(np.ceil(turn_ / 9)))
        s = np.linspace(lo, hi, n + 1)
        top = z + rise
        front, back = (lo, hi) if way > 0 else (hi, lo)
        nose = front - way * .035                 # each step comes a little over the one below
        s[0 if way > 0 else -1] = nose
        for x, y in zip(s[:-1], s[1:]):
            quad([P(newel, x, top), P(r, x, top), P(r, y, top), P(newel, y, top)], mat, 9)
        q = [P(newel, nose, top - rise - .03), P(r, nose, top - rise - .03), P(r, nose, top), P(newel, nose, top)]
        quad(q if way > 0 else q[::-1], mat, 9)
        # underneath, a smooth slope
        with smooth(40):
            s[0 if way > 0 else -1] = front
            for x, y in zip(s[:-1], s[1:]):
                h = lambda t: top - rise - under + rise * abs(t - front) / abs(back - front)
                quad([P(newel, y, h(y)), P(r, y, h(y)), P(r, x, h(x)), P(newel, x, h(x))], mat, 9)
        out.append((top, (a + b) / 2))
        a, z = b, top
    with smooth(40):
        turn([*c, z0 - .05], [(newel, 0), (newel, z - z0 + 1.3), (newel * 1.35, z - z0 + 1.36), (newel * 1.3, z - z0 + 1.5), (0, z - z0 + 1.6)], mat, k=14, div=.4)
    return out


def truss(p, q, apex, z, w=.22, mat=WOOD, queen=True):
    """Under a roof, from the head of one wall (p) to the other (q) : a tie beam at z, two rafters up to apex (its height), a post, braces."""
    p, q = np.array(p, 'f8'), np.array(q, 'f8')
    m = (p + q) / 2
    segment([*p, z], [*q, z], w, .3, mat)
    segment([*m, z], [*m, apex - .05], .2, .2, mat, up=[*((q - p) / np.linalg.norm(q - p)), 0])
    for s in (p, q):
        segment([*(s * .985 + m * .015), z + .02], [*m, apex], .18, .2, mat)
        a, b = m + (s - m) * .5, m
        segment([*(m + (s - m) * .04), z + (apex - z) * .2], [*a, z + (apex - z) * .48], .13, .15, mat)
        segment([*(s + (m - s) * .02), z - 1.0], [*(s + (m - s) * .2), z - .27], .15, .16, mat)


def baluster(u, v, z, h, mat=WOOD):
    with smooth(50):
        turn([u, v, z], [(.028, 0), (.028, .08), (.018, .1), (.036, .2 * h / .8), (.038, .27 * h / .8), (.02, .42 * h / .8), (.018, h / 2), (.03, h * .62), (.018, h * .72), (.026, h - .08), (.026, h)], mat, k=8, div=9)


def rail(a, b, z, h=.92, mat=WOOD, every=.17):
    """A balustrade of turned oak between two posts."""
    a, b = np.array(a, 'f8'), np.array(b, 'f8')
    l = np.linalg.norm(b - a)
    segment([*a, z + h], [*b, z + h], .13, .09, mat)
    segment([*a, z + .14], [*b, z + .14], .1, .08, mat)
    k = max(1, int(l / every))
    for i in range(k):
        baluster(*(a + (b - a) * (i + .5) / k), z + .14, h - .22, mat)


def link(A, B, w, z, h, arch, mat=STONE, zb=None):
    """The passage between two walls : A and B give, for x across it (left to right as one walks from A), where each face is."""
    o = outline(-w / 2, w / 2, z, z + h, arch)
    zb = z if zb is None else zb
    p = [np.array([*A(x), y]) for x, y in o]
    q = [np.array([*B(x), y + (zb - z if y < z + .01 else 0)]) for x, y in o]
    with smooth(30):
        for i in range(len(o)):
            j = (i + 1) % len(o)
            quad([p[i], p[j], q[j], q[i]], mat, .4)


def on_ring(c, r, a, flip=1):
    """For link() : a point of a round wall, x metres beside the direction a. flip : 1 if one walks out of the circle there, -1 if into it."""
    c, a = np.array(c, 'f8'), a
    e, f = np.array([np.cos(a), np.sin(a)]), np.array([np.sin(a), -np.cos(a)])
    return lambda x: c + e * np.sqrt(r * r - x * x) + f * x * flip
