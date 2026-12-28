"""Take sharp still pictures of the laser survey, for the details of masonry the voice speaks of.

The page could load the points itself, but it would take hundreds of megabytes to be this fine: here every point of the
survey around a detail is read, down to 4 mm, and drawn once and for all. The grey is what the laser measured (how much of its light came
back); the relief is lit from one side, from the shape of the points themselves. Nothing is drawn or filled in by hand.
Writes data/photos/releve/<name>.jpg, which make_photos.py then sizes: python pipeline/shoot_cloud.py [names]
"""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, median_filter

from coarse_points import BASE_URL, fetch, gunzip, load_manifest, node_box

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "photos" / "releve"
CACHE = ROOT / "data" / "out" / "nodes"
WIDTH = 1200
OVER = 2                # drawn this many times larger, then brought down
FINEST = 10             # the deepest level of the octree, where points are 4 mm apart


def abbey(u, v, z):
    """Along the walls (u to the east range, v to the church), as in aim_tour.py."""
    return np.array([u * 0.94552 + v * 0.32556, v * 0.94552 - u * 0.32556, z])


# Where the camera is and what it looks at (u, v, z), and how many degrees it sees across. near and far leave out what stands
# in the way, people and tripods first; finest 9 (8 mm) is enough for a whole wall.
SHOTS = {
    "voutes": dict(names=["salle_capitulaire"], eye=(14.6, 5.6, -0.2), look=(20, 11, 2.35), across=85, tall=0.58, far=14, finest=9),
    "chaire": dict(names=["cloitre_sud", "ext_sud"], eye=(-2.5, -12.2, 0.6), look=(3.4, -11.9, 1.0), across=42, tall=0.8, far=12, finest=9),
    "pignon": dict(names=["cloitre_sud"], eye=(-3.5, -9.5, 1.5), look=(-12, -9.6, 2.7), across=66, tall=0.6, near=4.5, far=14, finest=9),
    "colonnettes": dict(names=["cloitre_sud"], eye=(-7.5, -11.8, 0.3), look=(-11.8, -14.6, 1.1), across=36, tall=1, far=14),
    "escalier": dict(names=["tour_n0_esc"], eye=(-29.7, -12.5, 1.15), look=(-29.52, -13.0, 2.1), across=95, tall=0.8, near=0.2, far=5),
    "cheminee": dict(names=["ext_ouest"], eye=(-27.6, 4.9, 0.1), look=(-21.5, 4.9, 0.1), across=48, tall=0.7, near=3.2, far=14, finest=9),
    "arc": dict(names=["ext_ouest"], eye=(-28, 11, 0.1), look=(-21.5, 11, -0.35), across=62, tall=0.52, near=3.6, far=16, finest=9),
    "colonne": dict(names=["ext_nord", "ext_ouest"], eye=(-18.2, 34.6, 1.3), look=(-21.7, 31.2, 3.35), across=30, tall=1.1, far=8),
    "dragons": dict(names=["ext_nord"], eye=(20.5, 23, 3.5), look=(22.5, 20.65, 6.95), across=30, tall=0.75, far=12),
    "armoire-releve": dict(names=["ext_nord"], eye=(16.6, 25.2, 0.4), look=(12, 22.6, 0.75), across=46, tall=0.75, near=2, far=14),
    "pressoir": dict(names=["ext_ouest", "ext_nord"], eye=(-33, 20, 0.7), look=(-25.6, 24.6, 0.6), across=62, tall=0.62, near=5, far=18, finest=9),
    "baies-est": dict(names=["ext_est"], eye=(34, 9.7, 1.2), look=(25, 9.7, 1.1), across=52, tall=0.56, near=6.5, far=20, finest=9),
    "tour-defense": dict(names=["ext_est", "ext_sud"], eye=(36, -24, 1.2), look=(25.6, -13.6, 1.9), across=48, tall=0.66, near=6, far=30, finest=9),
    "bec": dict(names=["cloitre_est"], eye=(9.0, 20.8, 0.1), look=(11.11, 22.35, -0.35), across=36, tall=0.66, near=0.6, far=8),
}


def camera(eye, look):
    forward = look - eye
    forward = forward / np.linalg.norm(forward)
    right = np.cross(forward, (0, 0, 1))
    right /= np.linalg.norm(right)
    return np.stack([right, np.cross(right, forward), forward])


def kept(zone, node):
    return CACHE / (hashlib.md5(f"{zone}/{node[0]}/{node[2]}/{node[3]}".encode()).hexdigest() + ".npz")


def fetch_missing(wanted):
    """The nodes not at hand yet: neighbours in a file come in one request."""
    spans = []
    for zone, node in sorted((w for w in wanted if not kept(*w).exists()), key=lambda w: (w[0], w[1][2], w[1][3])):
        last = spans[-1] if spans else None
        if last and last[0] == zone and last[1] == node[2] and node[3] - last[3] < 150_000 and node[3] - last[2] < 6_000_000:
            last[3] = max(last[3], node[3] + node[4])
            last[4].append(node)
        else:
            spans.append([zone, node[2], node[3], node[3] + node[4], [node]])

    def bring(span):
        zone, chunk, start, end, nodes = span
        data = fetch(f"{BASE_URL}/{zone}/chunks/{chunk}.bin", start, end - 1)
        for node in nodes:
            raw, count = gunzip(data[node[3] - start:node[3] - start + node[4]]), node[1]
            low, size = node_box(node[0])
            axes = np.frombuffer(raw, "<u2", count * 3).reshape(3, count).T
            np.savez(kept(zone, node), p=(axes / 65535.0 * size + low).astype("f4"), i=np.frombuffer(raw, "u1", count, count * 6))
    if spans:
        print(f"  {sum(s[3] - s[2] for s in spans) / 1e6:.0f} MB to fetch in {len(spans)} requests", flush=True)
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(bring, spans))


def gather(zones, names, eye, axes, across, tall, near, far, finest):
    """Every point in front of the camera, nodes too small to be seen left out."""
    wanted = []
    for zone in zones:
        if names and zone["id"] not in names:
            continue
        for node in zone["nodes"]:
            low, size = node_box(node[0])
            middle = axes @ (low + size / 2 - eye)
            reach = size * 0.87
            if node[1] == 0 or middle[2] + reach < near or middle[2] - reach > far or len(node[0]) > finest:
                continue
            if abs(middle[0]) - reach * 1.5 > across * max(middle[2], 0.1) or abs(middle[1]) - reach * 1.5 > tall * max(middle[2], 0.1):
                continue
            wanted.append((zone["id"], node))
    fetch_missing(wanted)
    parts = []
    with ThreadPoolExecutor(8) as pool:
        for saved in pool.map(lambda w: np.load(kept(*w)), wanted):
            tones, seen = saved["i"], (saved["p"] - eye) @ axes.T
            ok = (seen[:, 2] > near) & (seen[:, 2] < far) & (abs(seen[:, 0]) < across * seen[:, 2]) & (abs(seen[:, 1]) < tall * seen[:, 2])
            parts.append((seen[ok].astype("f4"), tones[ok]))
    return np.concatenate([p for p, _ in parts]), np.concatenate([t for _, t in parts])


def draw(seen, tones, across, tall, light, width, finest):
    w = width * OVER
    h = round(w * tall / across)
    focal = w / 2 / across
    x, y = seen[:, 0] / seen[:, 2] * focal + w / 2, h / 2 - seen[:, 1] / seen[:, 2] * focal
    depth = seen[:, 2]
    # Each point covers what the scanner's step covers from here.
    radius = np.clip(0.0034 * 2 ** (FINEST - finest) * focal / depth, 0.7, 9)
    front = np.full(w * h, np.inf, "f4")
    order = np.argsort(-depth)
    x, y, depth, radius, tones = x[order], y[order], depth[order], radius[order], tones[order].astype("f4")
    column, row = np.floor(x).astype("i4"), np.floor(y).astype("i4")
    reach = int(np.ceil(np.percentile(radius, 99)))
    offsets = [(i, j) for i in range(-reach, reach + 1) for j in range(-reach, reach + 1) if i * i + j * j <= (reach + 0.5) ** 2]
    for i, j in offsets:
        c, r = column + i, row + j
        ok = (c >= 0) & (c < w) & (r >= 0) & (r < h) & (np.hypot(c + 0.5 - x, r + 0.5 - y) <= radius + 0.35)
        at = r[ok] * w + c[ok]
        now = np.full(w * h, np.inf, "f4")
        now[at] = depth[ok]     # far to near: the nearest is written last
        np.minimum(front, now, out=front)
    total, weight, deep = (np.zeros(w * h, "f8") for _ in range(3))
    for i, j in offsets:
        c, r = column + i, row + j
        away = np.hypot(c + 0.5 - x, r + 0.5 - y) / (radius + 0.35)
        ok = (c >= 0) & (c < w) & (r >= 0) & (r < h) & (away <= 1)
        at = r[ok] * w + c[ok]
        close = depth[ok] < front[at] + 0.012 + 0.002 * depth[ok]
        at, share = at[close], (1.02 - away[ok][close]) ** 2
        total += np.bincount(at, share * tones[ok][close], w * h)
        deep += np.bincount(at, share * depth[ok][close], w * h)
        weight += np.bincount(at, share, w * h)
    there = weight > 0
    tone, deep = (np.where(there, v / np.maximum(weight, 1e-9), 0).reshape(h, w) for v in (total, deep))
    there = there.reshape(h, w)
    # Pinholes take the value next to them; the sky stays empty.
    gap, nearest = distance_transform_edt(~there, return_indices=True)
    small = gap <= 4
    tone, deep = tone[tuple(nearest)], deep[tuple(nearest)]
    full = there | small
    smooth = gaussian_filter(median_filter(deep, 3), 1.3)
    step = smooth / focal
    dx, dy = np.gradient(smooth, axis=1) / step, np.gradient(smooth, axis=0) / step
    normal = np.stack([dx, -dy, -np.ones_like(dx)], -1)
    normal = -normal / np.linalg.norm(normal, axis=-1, keepdims=True)
    normal[..., :2] *= -1
    light = np.array(light, float) / np.linalg.norm(light)
    lit = np.clip(normal @ light, 0, 1)
    # Hollows are darker: what lies behind its surroundings.
    hollow = np.zeros_like(deep)
    for size in (6, 18, 50):
        around = gaussian_filter(smooth, size)
        hollow += np.clip((smooth - around) / (size * step * 0.9), 0, 1) - 0.35 * np.clip((around - smooth) / (size * step), 0, 1)
    low, high = np.percentile(tone[full], [2, 98])
    grey = np.clip((tone - low) / max(high - low, 1), 0, 1) ** 0.85
    value = (0.34 + 0.66 * grey) * (0.28 + 0.92 * lit) * np.exp(-0.5 * hollow)
    top = np.percentile(value[full], 99.3)
    value = np.clip(value / top, 0, 1) ** 0.8
    warm = np.stack([value ** 0.94, value ** 1.0, value ** 1.1], -1)
    back = np.array([0.085, 0.095, 0.11])
    picture = np.where(full[..., None], warm, back)
    picture = Image.fromarray((picture * 255).astype("u1"))
    return picture.resize((width, round(h / OVER)), Image.LANCZOS)


def shoot(zones, name, names, eye, look, across, tall=0.66, light=(-0.6, 0.6, 0.6), near=0.3, far=60, width=WIDTH, finest=FINEST):
    eye, look = abbey(*eye), abbey(*look)
    half = np.tan(np.radians(across / 2))
    seen, tones = gather(zones, names, eye, camera(eye, look), half, half * tall, near, far, finest)
    print(f"{name}: {len(seen) / 1e6:.1f} M points", flush=True)
    return draw(seen, tones, half, half * tall, light, width, finest)


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    zones = load_manifest()
    for name in sys.argv[1:] or SHOTS:
        shoot(zones, name, **SHOTS[name]).save(OUT / f"{name}.jpg", quality=92)


if __name__ == "__main__":
    main()
