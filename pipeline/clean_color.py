"""Clean the coloured model of what was already taken out of the points, and of its own crumbs.

The model was rebuilt from the raw survey: it holds what the masks leave out of the points, above all what was
cleaned by hand on the site (nettoyage.json). Three things go:
- what lies in the cells of those masks, and the pieces that hold on to little else;
- small pieces of surface floating away from everything;
- leaves lying on the ground, alone or in small tufts away from the walls, where they would be ivy.
Tiles are thousands of small pieces of their own: they are never taken for crumbs.
Run again after a new cleaning by hand: python pipeline/clean_color.py
"""
import json
import subprocess
import tempfile
import urllib.request
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse import csgraph
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "app" / "src"
MODEL = SOURCE / "color"
CLEANED = "https://earmm4k9vwqulmnw.public.blob.vercel-storage.com/abbaye/nettoyage.json"
TILES = 3
MOSTLY_CLEANED = 0.3    # a piece with this share of its vertices in cleaned cells goes whole
WALL = 6000             # vertices: from there, a piece is part of the building
CRUMB = 150             # vertices: up to there, a piece floating in the air is a crumb
CRUMB_AWAY = 0.3        # metres from the building
CRUMB_HIGH = 0.3        # metres above the ground
TUFT_LINK = 1.1         # leaves closer than this belong together
TUFT = 40               # leaves: fewer make no plant
LITTER = 0.35           # metres: where no leaf stands higher, they are specks on the paths and the lawn
LITTER_CELL = 0.5
IVY = 0.25              # metres from a wall


def read_mask(name):
    raw = (SOURCE / name).read_bytes()
    size = int(np.frombuffer(raw, "<u4", 1)[0])
    return json.loads(raw[4:4 + size]), np.frombuffer(raw, "<u4", offset=4 + (size + 3) // 4 * 4).astype(np.int64)


def in_cells(points, header, cells, around=0):
    at = np.floor((points - header["low"]) / header["voxel"]).astype(np.int64)
    width, depth = header["shape"][:2]
    found = np.zeros(len(points), bool)
    reach = range(-around, around + 1)
    for offset in ((x, y, z) for x in reach for y in reach for z in reach):
        x, y, z = (at + offset).T
        found |= np.isin(x + y * width + z * width * depth, cells)
    return found


def pieces_of(triangles, count):
    links = sparse.coo_matrix((np.ones(2 * len(triangles), np.int8), (triangles[:, [0, 1]].T.ravel(), triangles[:, [1, 2]].T.ravel())), shape=(count, count))
    return csgraph.connected_components(links, directed=False)


def main():
    header, crew = read_mask("people-mask.bin")
    by_hand = json.loads(urllib.request.urlopen(CLEANED).read())
    cleaned = np.setdiff1d(np.union1d(crew, by_hand["added"]), by_hand["restored"])
    masks = [read_mask("air-mask.bin"), read_mask("speck-mask.bin")]

    def dirty(points, around=0):
        found = in_cells(points, header, cleaned, around)
        for mask in masks:
            found |= in_cells(points, *mask)
        return found

    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        codec = ["node", ROOT / "pipeline" / "scene_codec.mjs"]
        subprocess.run([*codec, "unpack", MODEL, folder], check=True)
        plan = json.loads((folder / "scene.json").read_text())
        low, span = np.array(plan["LO"], float), np.array(plan["SP"], float)
        near = [part for part in plan["parts"] if part["n"] != "far"]
        vertices = [np.fromfile(folder / f"{part['n']}.v", np.uint8).reshape(-1, 16) for part in near]
        triangles = [np.fromfile(folder / f"{part['n']}.i", "<u4").reshape(-1, 3) for part in near]
        starts = np.cumsum([0, *map(len, vertices)])
        every = np.concatenate(vertices)
        steps = every[:, :6].copy().view("<u2").reshape(-1, 3).astype(np.int64)
        points = low + steps / 65535 * span
        # Parts are cut from one surface: what has the same place is the same vertex.
        _, same = np.unique(steps @ [1 << 32, 1 << 16, 1], return_inverse=True)
        faces = np.concatenate([t.astype(np.int64) + start for t, start in zip(triangles, starts)])

        gone = dirty(points)[faces].any(axis=1)
        close = dirty(points, 1)
        count, piece = pieces_of(same[faces[~gone]], same.max() + 1)
        piece = piece[same]
        size = np.bincount(piece, minlength=count)
        share = np.bincount(piece, close, minlength=count) / np.maximum(size, 1)
        building = size[piece] >= WALL
        away = np.minimum(cKDTree(points[building]).query(points, distance_upper_bound=2, workers=-1)[0], 2)
        ground = np.frombuffer((MODEL / "ground.bin").read_bytes(), np.dtype([("height", "<u2"), ("rest", "u1", 7)]), 500 * 475)
        ground = ground["height"].reshape(475, 500) / 65535 * 16 - 8

        def height(at):
            i, j = np.round((at[:, :2] + [49.9, 39.9]) / 0.2).astype(int).T
            return at[:, 2] - ground[np.clip(j, 0, 474), np.clip(i, 0, 499)]

        nearest, lowest = np.full(count, np.inf), np.full(count, np.inf)
        np.minimum.at(nearest, piece, away)
        np.minimum.at(lowest, piece, height(points))
        tiles = np.zeros(count, bool)
        tiles[piece[every[:, 9] == TILES]] = True
        crumb = (size <= CRUMB) & (nearest > CRUMB_AWAY) & (lowest > CRUMB_HIGH) & ~tiles
        unwanted = crumb | ((share >= MOSTLY_CLEANED) & (size < WALL))
        print(f"cleaned by hand or by the masks: {gone.sum()} triangles, {((share >= MOSTLY_CLEANED) & (size < WALL)).sum()} pieces; floating crumbs: {crumb.sum()}")
        keep = ~(gone | unwanted[piece[faces[:, 0]]])
        at = 0
        kept = []
        for part, own, corners in zip(near, vertices, triangles):
            left = corners[keep[at:at + len(corners)]]
            at += len(corners)
            used, left = np.unique(left, return_inverse=True)
            own[used].tofile(folder / f"{part['n']}.v")
            left.astype("<u4").tofile(folder / f"{part['n']}.i")
            part["v"], part["i"] = len(used), left.size
            if left.size:
                kept.append(part)

        leaves = np.fromfile(folder / "leaves", np.uint8).reshape(-1, 20)
        where = low + leaves[:, :6].copy().view("<u2").reshape(-1, 3) / 65535 * span
        pairs = cKDTree(where).query_pairs(TUFT_LINK, output_type="ndarray")
        count, tuft = csgraph.connected_components(sparse.coo_matrix((np.ones(len(pairs), np.int8), pairs.T), shape=(len(where),) * 2), directed=False)
        small = np.bincount(tuft, minlength=count)[tuft] < TUFT
        wall = cKDTree(points[building]).query(where, distance_upper_bound=1, workers=-1)[0]
        spot = np.unique(np.floor(where[:, :2] / LITTER_CELL).astype(int), axis=0, return_inverse=True)[1].ravel()
        tallest = np.full(spot.max() + 1, -np.inf)
        np.maximum.at(tallest, spot, height(where))
        lost = dirty(where) | (small & (wall > IVY)) | (tallest[spot] < LITTER)
        print(f"triangles: {len(keep)} -> {keep.sum()}; leaves: {len(leaves)} -> {(~lost).sum()}")
        leaves[~lost].tofile(folder / "leaves")
        plan["leaves"] = int((~lost).sum())
        plan["parts"] = kept + [part for part in plan["parts"] if part["n"] == "far"]
        (folder / "scene.json").write_text(json.dumps(plan, separators=(",", ":")))
        subprocess.run([*codec, "pack", MODEL, folder], check=True)
    print(f"scene.bin: {(MODEL / 'scene.bin').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
