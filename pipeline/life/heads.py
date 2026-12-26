"""The heads and the skins. Faces mixed at random from generic shapes (human.py), with their eyes, hair and what covers them.

  python3 heads.py <folder>      writes <folder>/h_*.npz and <folder>/peaux.webp
A head: v, n, f, uv, m (material), w (skin: how much hair shades it; hair: its length over 25 mm), and the hair apart (hv, hn, hf, huv, hw).
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import open3d as o3d
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes

import human
from figures import DARK, HAIR, LEATHER, MAIN, SECOND, SKIN, STRAW, A, Figure, blend, egg, limb, step

EYE = 11
HAIR_LONGEST = .025
# Sex, age, weight, seed of the shapes, skin: as many faces as tiles.
FACES = {
    'm0': ('male', .05, .4, 11, 'young_caucasian_male'), 'm1': ('male', .25, .45, 27, 'young_caucasian_male2'), 'm2': ('male', .45, .55, 32, 'middleage_caucasian_male'),
    'm3': ('male', .85, .35, 43, 'old_caucasian_male'), 'm4': ('male', .55, .75, 54, 'middleage_caucasian_male'), 'm5': ('male', .7, .5, 65, 'old_caucasian_male'),
    'm6': ('male', .35, .3, 76, 'middleage_caucasian_male'), 'm7': ('male', .15, .6, 87, 'young_caucasian_male'), 'm8': ('male', .95, .5, 98, 'old_caucasian_male'),
    'w0': ('female', .15, .5, 101, 'young_caucasian_female'), 'w1': ('female', .5, .6, 112, 'middleage_caucasian_female'), 'w2': ('female', .85, .45, 123, 'old_caucasian_female'),
}
HEADS = {
    'h_tonsure': ('tonsure', False, None, ['m0', 'm2', 'm4', 'm3', 'm1']), 'h_beard': ('tonsure', True, None, ['m5', 'm6', 'm2', 'm8']),
    'h_hood': ('none', False, 'hood', ['m1', 'm4', 'm8']), 'h_hood_beard': ('none', True, 'hood', ['m3', 'm6']),
    'h_veil': ('none', False, 'veil', ['w0', 'w1', 'w2']), 'h_coif': ('full', False, 'coif', ['m7', 'm2']),
    'h_hat': ('full', True, 'hat', ['m5', 'm6']), 'h_straw': ('full', False, 'straw', ['m7', 'm4']),
}
# The part of the skins that is used, and where it goes: heads in two rows of six, hands under them. Nothing else is kept.
TILE = (384, 704)
SHEET = (6 * TILE[0], 2 * TILE[1] + 256)
HEAD_BOX, HANDS_BOX = (.632, .172, 1., .862), (.355, .79, .775, 1.)
ORIGIN = A(0, .018, .165)


def place(uv, name=None):
    """From the coordinates of the body's skin to those of the sheet."""
    if name is None:
        x0, y0, x1, y1 = HANDS_BOX
        size, corner = (512, 256), (0, 2 * TILE[1])
    else:
        x0, y0, x1, y1 = HEAD_BOX
        k = list(FACES).index(name)
        size, corner = TILE, (k % 6 * TILE[0], k // 6 * TILE[1])
    q = (np.stack([uv[..., 0], 1 - uv[..., 1]], -1) - (x0, y0)) / (x1 - x0, y1 - y0)
    return (q * size + corner) / SHEET


def normals(v, f):
    n = np.zeros_like(v)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], c)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def borrowed(v, f, rim, t):
    """Triangles of another part of the skin, given the places of the nearest points of this one; whole ones never cross it."""
    near = rim[cKDTree(v[rim[:, 0]]).query(v[f[..., 0]].reshape(-1, 3))[1], 1].reshape(-1, 3)
    wide = np.ptp(t[near], axis=1).max(1) > .06
    near[wide] = near[wide][:, :1]
    return np.stack([f[..., 0], near], -1)


def bare(name):
    """The head alone, its eyes where the other figures have theirs. Returns vertices, normals, skin and eye triangles."""
    sex, age, weight, seed, _ = FACES[name]
    v = human.shape(sex, age, weight, .5, human.face(seed, 1.1))
    _, t, groups = human.base()
    eyes = [np.unique(groups[f'helper-{s}-eye'][..., 0]) for s in 'lr']
    middle = sum(v[e].mean(0) for e in eyes) / 2
    v = v - middle + A(0, .079, .0035) + ORIGIN
    f = groups['body']
    q = t[f[..., 1]].mean(1)
    x0, y0, x1, y1 = HEAD_BOX
    own = (q[:, 0] > x0) & (1 - q[:, 1] > y0) & (1 - q[:, 1] < y1 - .001)
    n = normals(v, groups['body'][..., 0])
    # The nape and the throat belong to the skin of the trunk: they take the tone of the nearest point of the head's.
    neck = f[~own & (v[f[..., 0]][..., 2].min(1) > -.09) & (np.linalg.norm(v[f[..., 0]][..., :2], axis=-1).max(1) < .16) & (q[:, 1] > .12)]
    f = f[own]
    rim = f.reshape(-1, 2)
    rim = rim[(v[rim[:, 0], 2] < .09)]
    neck = borrowed(v, neck, rim, t)
    f = np.concatenate([f, neck])
    # The neck goes down into the collar, no wider than it.
    axis = np.interp(v[:, 2], [-.05, .03, .1], [-.004, .0, .01])
    r = np.hypot(v[:, 0], v[:, 1] - axis)
    most = np.interp(v[:, 2], [-.06, .02, .05, .08], [.056, .06, .066, .5])
    k = np.minimum(1, most / np.maximum(r, 1e-6))
    v[:, 0] *= k
    v[:, 1] = axis + (v[:, 1] - axis) * k
    f = f[(v[f[..., 0]][..., 2].min(1) > -.075) & (r[f[..., 0]].max(1) < .16)]
    return v, n, f, [(e, groups[f'helper-{s}-eye']) for s, e in zip('lr', eyes)]


def masks(p, hair, beard, sex='male'):
    """Where hair grows, 0 to 1: on the head, on the face. p: points, from the middle of the head."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    ax = np.abs(x)
    wave = .004 * np.sin(x * 140 + z * 60) + .003 * np.sin(y * 170 - z * 90 + 1)
    front = .070 + .1 * np.maximum(y - .055, 0) - .35 * np.maximum(ax - .035, 0)      # the line of the forehead, lower at the temples
    side = np.where(y > .014, front, np.where(y > -.012, .012, -.055 + 1.2 * np.maximum(y + .045, 0)))
    line = np.where(y > .014, front, side)
    head = step(-.006, .008, z - line + wave) * step(.2, .19, y)
    # Ears are bare.
    head *= 1 - step(.079, .083, ax) * step(-.035, -.028, y) * step(.02, .012, y) * step(.045, .035, z) * step(-.05, -.04, z)
    if hair == 'tonsure':
        # The crown is bare, not the sides under it, however narrow the head.
        head *= np.maximum(step(-.006, .006, np.hypot(x, y + .03) - .069 + wave), step(.075, .06, z + wave)) * step(.112, .104, z + wave)
    elif hair == 'none':
        head *= 0
    # The beard: under a line from the ear to the corner of the mouth, the moustache under the nose, not the lips.
    edge = np.interp(ax, [0, .012, .026, .04, .06, .075], [-.0545, -.0545, -.052, -.047, -.022, .006])
    chin = step(.004, -.004, z - edge + .7 * wave) * step(-.002, .012, y - .1 * np.maximum(-z - .06, 0)) * step(-.135, -.118, z + .5 * np.maximum(.04 - y, 0))
    lips = step(1.2, .85, np.hypot(ax / .026, (z + .0715) / .0095)) * step(.05, .06, y)
    chin = chin * (1 - lips)
    return head, chin * (1. if beard else 0.)


def smoothed(v, f, times=9):
    """The steps of the grid taken off the edges, without shrinking."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    count = np.bincount(e[:, 0], minlength=len(v))[:, None]
    for k in range(2 * times):
        m = np.stack([np.bincount(e[:, 0], v[e[:, 1], c], len(v)) for c in range(3)], 1) / np.maximum(count, 1)
        v = v + (.5 if k % 2 == 0 else -.53) * (m - v)
    return v


def covers(style, solid):
    """Hood, veil, coif or hat, round this very head. solid: distance to the head."""
    size = (-.24, -.27, -.08, .24, .3, .4) if style in ('hat', 'straw') else (-.18, -.23, -.14, .18, .19, .36)
    F = Figure(size[:3], size[3:], .005)
    P = F.P - ORIGIN
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    d = solid(F.P)
    around = np.arctan2(x, y)
    if style == 'hood':
        out = blend(egg(P, (0, -.025, .035), (.112, .138, .135)), egg(P, (0, -.12, .06), (.05, .075, .06)), .09)
        out = blend(out, limb(P, (0, -.03, -.07), (0, -.02, -.2), .098, .125), .06)
        out = blend(out, d - .02, .02) - .003 * np.sin(around * 9 + z * 30) * step(.1, -.1, z)
        inner = np.minimum(np.minimum(egg(P, (0, 0, .03), (.092, .118, .115)), limb(P, (0, .045, -.02), (0, .17, -.045), .08, .09)), d - .004)
        F.add(np.maximum(np.maximum(out, -inner), -.27 - z), MAIN)
    elif style == 'veil':
        out = blend(d - .011, limb(P, (0, -.05, -.05), (0, -.05, -.21), .08, .12), .05) - .0028 * np.sin(around * 11 + z * 20) * step(.05, -.1, z)
        face = egg(P, (0, .1, -.024), (.06, .075, .083))
        F.add(np.maximum(np.maximum(out, -face), -.24 - z), SECOND)
    elif style == 'coif':
        out = d - .008 - .0012 * np.sin(around * 21) * step(.02, .08, z)
        F.add(np.maximum(out, np.maximum(-egg(P, (0, .1, -.012), (.071, .088, .072)), np.maximum(-.058 - z, y - .078))), SECOND)
    else:
        m = STRAW if style == 'straw' else LEATHER
        r = np.hypot(x, y + .012)
        brim = np.abs(z - .068 + .12 * (r - .09) + .012 * np.sin(around * 2 + 1)) - .0045
        F.add(np.maximum(np.maximum(brim, r - .185), .07 - r), m)
        F.add(np.maximum(blend(egg(P, (0, -.012, .066), (.092, .112, .078)), np.maximum(d - .012, .066 - z), .03), .062 - z), m, k=.012)
    v, f, m, _, _ = F.mesh()
    return v, f, m


def head(job):
    name, folder = job
    kind, face = name.rsplit('_', 1)
    hair, beard, cover, _ = HEADS[kind]
    v, n, f, eyes = bare(face)
    t = human.base()[1]
    solid = o3d.t.geometry.RaycastingScene()
    body = human.base()[2]['body'][..., 0]
    keep = v[body][..., 2].min(1) > -.075
    solid.add_triangles(v.astype('f4'), body[keep].astype('u4'))

    # One vertex for each pair of a point and a place on the skin.
    def split(f, uv):
        pairs, back = np.unique(f.reshape(-1, 2), axis=0, return_inverse=True)
        return pairs[:, 0], uv(t[pairs[:, 1]]), back.reshape(-1, 3)

    i, uv, g = split(f, lambda q: place(q, face))
    on_head, on_face = masks(v[i] - ORIGIN, hair, beard)
    if cover in ('hat', 'straw', 'coif'):       # flattened under what is worn
        on_head = on_head * step(.075, .05, v[i, 2] - ORIGIN[2]) * (.35 if cover == 'coif' else 1)
    length = np.maximum(on_head * (.013 if hair == 'tonsure' else .017), on_face * (.005 + .013 * step(-.045, -.1, v[i, 2] - ORIGIN[2])))
    shade = np.maximum(on_head, on_face)
    V, N, U, M, W, FF = [v[i]], [n[i]], [uv], [np.full(len(i), SKIN)], [shade], [g]
    count = len(i)
    for k, (points, faces) in enumerate(eyes):
        c = v[points].mean(0)
        r = np.linalg.norm(v[points] - c, axis=1).max()
        j, _, g2 = split(faces, lambda q: q)
        d = (v[j] - c) / r
        V.append(v[j])
        N.append(d / np.linalg.norm(d, axis=1, keepdims=True))
        # Where on the eye, seen from the front: its iris at the middle. Behind, far from it.
        U.append(np.clip(np.where(d[:, 1:2] > 0, .5 + .5 * d[:, [0, 2]], .0), 0, 1))
        M.append(np.full(len(j), EYE))
        W.append(np.zeros(len(j)))
        FF.append(g2 + count)
        count += len(j)
    if cover:
        cv, cf, cm = covers(cover, lambda P: solid.compute_signed_distance(o3d.core.Tensor(P.reshape(-1, 3))).numpy().reshape(P.shape[:-1]))
        cv = smoothed(cv, cf)
        V.append(cv), N.append(normals(cv, cf)), U.append(np.zeros((len(cv), 2))), M.append(cm), W.append(np.zeros(len(cv))), FF.append(cf + count)
    h = length > .0008
    grown = g[h[g].any(1)]
    used, grown = np.unique(grown, return_inverse=True)
    grown = grown.reshape(-1, 3)
    np.savez(Path(folder) / f'{name}.npz', v=np.concatenate(V), n=np.concatenate(N), f=np.concatenate(FF), uv=np.concatenate(U), m=np.concatenate(M), b=np.zeros(sum(map(len, V))), w=np.concatenate(W),
             hv=v[i][used], hn=n[i][used], hf=grown, huv=uv[used], hw=np.clip(length[used] / HAIR_LONGEST, 0, 1), neck=np.zeros(3), lean=0, shoulders=np.zeros((2, 3)))
    return name, count, len(f), len(grown)


def positions(face):
    """For each point of a face's tile, where it is on the head."""
    v, _, f, _ = bare(face)
    t = human.base()[1]
    q = t[f[..., 1]]
    f = f[(np.ptp(q, axis=1).max(1) > 1e-6) & (np.abs(q[..., 0].mean(1) - .8) < .2)]
    k = list(FACES).index(face)
    corner = np.array([k % 6 * TILE[0], k // 6 * TILE[1]])
    q = place(t[f[..., 1]], face) * SHEET - corner
    out = np.full((TILE[1], TILE[0], 3), 9.)
    for tri, points in zip(q, v[f[..., 0]]):
        lo, hi = np.maximum(np.floor(tri.min(0)).astype(int), 0), np.minimum(np.ceil(tri.max(0)).astype(int) + 1, TILE)
        gx, gy = np.meshgrid(np.arange(lo[0], hi[0]) + .5, np.arange(lo[1], hi[1]) + .5)
        a, b, c = tri
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9 or not gx.size:
            continue
        s = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / den
        u = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / den
        w = 1 - s - u
        on = (s > -.02) & (u > -.02) & (w > -.02)
        out[gy[on].astype(int), gx[on].astype(int)] = s[on][:, None] * points[0] + u[on][:, None] * points[1] + w[on][:, None] * points[2]
    return out - ORIGIN


def tile(face):
    """The skin of a face, as a share of its mean colour, for one skin to take any tone. Eyebrows painted hair by hair."""
    sex, age, _, seed, skin = FACES[face]
    image = np.asarray(Image.open(human.SKINS / f'skin_{skin}.jpg').convert('RGB'), 'f8') / 255
    size = image.shape[0]
    x0, y0, x1, y1 = HEAD_BOX
    gx, gy = np.meshgrid((np.arange(TILE[0]) + .5) / TILE[0], (np.arange(TILE[1]) + .5) / TILE[1])
    at = [(y0 + gy * (y1 - y0)) * size, (x0 + gx * (x1 - x0)) * size]
    c = np.stack([map_coordinates(gaussian_filter(image[..., k], .8), at, order=1, mode='nearest') for k in range(3)], -1) ** 2.2
    p = positions(face)
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]
    front = (y > .03) & (y < 1)
    cheek = front & (x < .055) & (z < -.005) & (z > -.04)
    mean = np.median(c[cheek], 0)
    c = c / mean
    # The scalp comes shaved: hair is grown elsewhere, the crown of a monk stays smooth.
    scalp = (p[..., 0] < 1) & (step(.05, .075, z) + step(.02, -.02, y) > .5)
    smooth = np.stack([gaussian_filter(c[..., k], 9) for k in range(3)], -1)
    soft = gaussian_filter(scalp.astype(float), 6)[..., None]
    tone = np.median(c[front & (x < .03) & (z > .03) & (z < .055)], 0) if front.any() else 1
    c = c * (1 - soft) + (smooth * .25 + tone * .75 * (.96 + .08 * np.random.default_rng(seed).random(z.shape))[..., None]) * soft
    # Eyebrows, from the ridge of the eye outwards.
    r = np.random.default_rng(seed)
    thick = r.uniform(.8, 1.25) * (.7 if sex == 'female' else 1.1)
    arch = .0215 + .0045 * np.sin(np.clip((x - .012) / .042, 0, 1) * 2.4) - .004 * step(.04, .055, x)
    half = .0042 * thick * step(.009, .016, x) * step(.054, .036, x) ** .7
    strands = .55 + .45 * np.sin((x * 1.0 + (z - arch) * 1.6) * 2600 + 6 * gaussian_filter(r.random(z.shape), 1.5) * 9)
    brow = step(1.25, .55, np.abs(z - arch) / np.maximum(half, 1e-5)) * front * (.72 + .28 * strands)
    c *= 1 - (.74 if age < .75 else .36) * brow[..., None] * np.array([.95, .98, 1.])
    # Redder where blood is near: nose, cheeks, ears.
    red = .10 * np.exp(-((x - .037) ** 2 + (z + .022) ** 2) / .00022) * front + .10 * np.exp(-(x ** 2 + (z + .024) ** 2) / .00012) * (y > .085) * front
    c *= 1 + red[..., None] * np.array([.6, -.7, -.7])
    # Where the skin of this face holds nothing, its nearest tone.
    void = p[..., 0] > 5
    c[void] = tone
    return c


def sheet(folder):
    with ProcessPoolExecutor(4) as pool:
        tiles = list(pool.map(tile, FACES))
    out = np.ones((SHEET[1], SHEET[0], 3))
    for k, c in enumerate(tiles):
        out[k // 6 * TILE[1]:(k // 6 + 1) * TILE[1], k % 6 * TILE[0]:(k % 6 + 1) * TILE[0]] = c
    image = Image.open(human.SKINS / 'skin_middleage_caucasian_male.jpg').convert('RGB')
    x0, y0, x1, y1 = HANDS_BOX
    hands = np.asarray(image.crop([round(q * image.size[0]) for q in (x0, y0, x1, y1)]).resize((512, 256), Image.LANCZOS), 'f8') / 255
    hands = hands ** 2.2
    out[2 * TILE[1]:, :512] = hands / np.median(hands.reshape(-1, 3), 0)
    # A share of 1 is written as the middle grey, on a scale of squares.
    Image.fromarray((np.clip(np.sqrt(out / 2), 0, 1) * 255 + .5).astype('u1')).save(folder / 'peaux.webp', quality=86, method=6)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=True, parents=True)
    sheet(folder)
    with ProcessPoolExecutor(4) as pool:
        for done in pool.map(head, [(f'{kind}_{face}', folder) for kind, (*_, faces) in HEADS.items() for face in faces]):
            print(*done)
