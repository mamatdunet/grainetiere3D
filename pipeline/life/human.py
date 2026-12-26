"""The human body the people of the abbey are made from: MakeHuman's base mesh and shapes, released under CC0 1.0.

The files come from the Python package `anny` (folder data/mpfb2), the skins from the npm package `ara3d-data`; both are only
read, nothing of their code is used. Every face is mixed here from generic shapes, at random: nobody's portrait.
x to the right of the person, y ahead, z up, in metres.
"""
import functools
import gzip
import json
import os
from pathlib import Path

import numpy as np

ROOT = Path(os.environ.get('MAKEHUMAN', 'hum/an/anny/data/mpfb2'))
SKINS = Path(os.environ.get('MAKEHUMAN_SKINS', 'hum/npm/package/assets/textures'))
axes = lambda v: np.stack([-v[..., 0], v[..., 2], v[..., 1]], -1) * .1


@functools.lru_cache(None)
def base():
    """Vertices, texture coordinates, and for each group its triangles: (vertex, texture) pairs."""
    v, t, groups, name = [], [], {}, None
    for line in open(ROOT / '3dobjs/base.obj'):
        k = line.split()
        if not k:
            continue
        if k[0] == 'v':
            v.append([float(x) for x in k[1:4]])
        elif k[0] == 'vt':
            t.append([float(x) for x in k[1:3]])
        elif k[0] == 'g':
            name = k[1]
        elif k[0] == 'f':
            c = [tuple(int(x) - 1 for x in q.split('/')[:2]) for q in k[1:]]
            groups.setdefault(name, []).extend([[c[0], c[i], c[i + 1]] for i in range(1, len(c) - 1)])
    return np.array(v), np.array(t), {k: np.array(f) for k, f in groups.items()}


@functools.lru_cache(None)
def target(name):
    d = np.zeros_like(base()[0])
    with gzip.open(ROOT / 'targets' / f'{name}.target.gz', 'rt') as lines:
        for line in lines:
            k = line.split()
            if len(k) == 4 and k[0][0] != '#':
                d[int(k[0])] = [float(x) for x in k[1:]]
    return d


def shape(sex='male', age=.5, weight=.5, muscle=.5, local=None):
    """age: 0 at 25, 1 at 90; weight, muscle: 0 thin, 1 heavy; local: {target: how much}, both sides at once for l-/r- targets."""
    v = base()[0].copy()
    for years, share in (('young', 1 - age), ('old', age)):
        v += share * target(f'macrodetails/caucasian-{sex}-{years}')
        fat = {'minweight': max(0, 1 - 2 * weight), 'averageweight': 1 - abs(2 * weight - 1), 'maxweight': max(0, 2 * weight - 1)}
        strong = {'minmuscle': max(0, 1 - 2 * muscle), 'averagemuscle': 1 - abs(2 * muscle - 1), 'maxmuscle': max(0, 2 * muscle - 1)}
        for f, a in fat.items():
            for m, b in strong.items():
                if a * b * share > 1e-4:
                    v += share * a * b * target(f'macrodetails/universal-{sex}-{years}-{m}-{f}')
    for name, k in (local or {}).items():
        folder, one = name.split('/')
        for side in (('l-', 'r-') if (ROOT / 'targets' / folder / f'l-{one}.target.gz').exists() else ('',)):
            v += k * target(f'{folder}/{side}{one}')
    return axes(v)


# What makes a face one's own: pairs of opposite shapes, one drawn either way.
TRAITS = [('nose/nose-hump-decr', 'nose/nose-hump-incr', .7), ('nose/nose-scale-vert-decr', 'nose/nose-scale-vert-incr', .6), ('nose/nose-scale-horiz-decr', 'nose/nose-scale-horiz-incr', .55),
          ('nose/nose-scale-depth-decr', 'nose/nose-scale-depth-incr', .4), ('nose/nose-point-down', 'nose/nose-point-up', .35), ('nose/nose-point-width-decr', 'nose/nose-point-width-incr', .7),
          ('nose/nose-curve-concave', 'nose/nose-curve-convex', .6), ('nose/nose-width2-decr', 'nose/nose-width2-incr', .6), ('head/head-fat-decr', 'head/head-fat-incr', .45),
          ('head/head-scale-horiz-decr', 'head/head-scale-horiz-incr', .3), ('head/head-scale-vert-decr', 'head/head-scale-vert-incr', .3), ('head/head-oval', 'head/head-square', .5),
          ('head/head-round', 'head/head-rectangular', .5), ('head/head-triangular', 'head/head-invertedtriangular', .4), ('cheek/cheek-bones-decr', 'cheek/cheek-bones-incr', .7),
          ('cheek/cheek-volume-decr', 'cheek/cheek-volume-incr', .7), ('chin/chin-width-decr', 'chin/chin-width-incr', .6), ('chin/chin-prominent-decr', 'chin/chin-prominent-incr', .6),
          ('chin/chin-height-decr', 'chin/chin-height-incr', .5), ('chin/chin-bones-decr', 'chin/chin-bones-incr', .5), ('eyes/eye-bag-decr', 'eyes/eye-bag-incr', .6),
          ('eyes/eye-trans-in', 'eyes/eye-trans-out', .35), ('eyes/eye-corner1-down', 'eyes/eye-corner1-up', .4), ('eyes/eye-eyefold-angle-down', 'eyes/eye-eyefold-angle-up', .5),
          ('eyebrows/eyebrows-trans-down', 'eyebrows/eyebrows-trans-up', .5), ('eyebrows/eyebrows-angle-down', 'eyebrows/eyebrows-angle-up', .5), ('forehead/forehead-scale-vert-decr', 'forehead/forehead-scale-vert-incr', .5),
          ('forehead/forehead-temple-decr', 'forehead/forehead-temple-incr', .5), ('mouth/mouth-scale-horiz-decr', 'mouth/mouth-scale-horiz-incr', .5), ('mouth/mouth-lowerlip-volume-decr', 'mouth/mouth-lowerlip-volume-incr', .5),
          ('mouth/mouth-upperlip-volume-decr', 'mouth/mouth-upperlip-volume-incr', .5), ('mouth/mouth-angles-down', 'mouth/mouth-angles-up', .35), ('mouth/mouth-laugh-lines-out', 'mouth/mouth-laugh-lines-in', .6),
          ('ears/ear-scale-decr', 'ears/ear-scale-incr', .5), ('ears/ear-wing-decr', 'ears/ear-wing-incr', .5), ('ears/ear-lobe-decr', 'ears/ear-lobe-incr', .5)]


def face(seed, strength=1.):
    r = np.random.default_rng(seed)
    out = {}
    for low, high, most in TRAITS:
        k = np.clip(r.normal(0, .5), -1, 1) * most * strength
        out[high if k > 0 else low] = abs(k)
    out.pop('mouth/mouth-angles-down', None)
    out['mouth/mouth-angles-up'] = .25 + .2 * r.random()
    # Lids that rest, as on a face at peace.
    out['eyes/eye-height2-decr'] = .25 + .2 * r.random()
    return out


@functools.lru_cache(None)
def rig():
    """The bones: name → parent, head and tail as sets of vertices; and how much each vertex follows each."""
    b = json.load(open(ROOT / 'rigs/standard/rig.default.json'))
    w = json.load(open(ROOT / 'rigs/standard/weights.default.json'))['weights']
    return b.get('bones', b), w


def joint(v, name):
    f = base()[2][name]
    return v[np.unique(f[..., 0])].mean(0)
