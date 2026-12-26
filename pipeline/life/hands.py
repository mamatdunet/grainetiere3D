"""Hands of the human body (human.py), laid where a gesture wants them: turned at the wrist, the fingers bent bone by bone."""
import functools

import numpy as np

import human
from heads import HANDS_BOX, borrowed, place

unit = lambda q: q / np.linalg.norm(q)


@functools.lru_cache(None)
def rest(sex='male'):
    """The right hand at rest, its wrist at the origin, the fingers along y, the palm down (-z), the thumb to the left (-x)."""
    v = human.shape(sex, .4, .45, .55)
    bones, weights = human.rig()
    _, t, groups = human.base()
    f = groups['body']
    names = ['wrist.R'] + [f'finger{k}-{j}.R' for k in range(1, 6) for j in (1, 2, 3)] + [f'metacarpal{k}.R' for k in range(1, 5)]
    names = [n for n in names if n in weights]
    share = np.zeros((len(v), len(names) + 1))
    for k, n in enumerate(names):
        for i, w in weights[n]:
            share[int(i), k] += w
    wrist = human.joint(v, bones['wrist.R']['head']['cube_name'])
    knuckles = [human.joint(v, bones[f'finger{k}-1.R']['head']['cube_name']) for k in range(2, 6)]
    y = unit(np.mean(knuckles, 0) - wrist)
    x = knuckles[-1] - knuckles[0]
    x = unit(x - y * (x @ y))
    z = np.cross(x, y)
    turn = np.stack([x, y, z])
    at = lambda q: (q - wrist) @ turn.T
    keep = (share[f[..., 0]].sum(2).min(1) > .02) | ((np.linalg.norm(v[f[..., 0]] - wrist, axis=2).max(1) < .075))
    f = f[keep]
    x0, y0, x1, _ = HANDS_BOX
    q = t[f[..., 1]]
    own = ((q[..., 0] > x0) & (q[..., 0] < x1) & (1 - q[..., 1] > y0)).all(1)
    f = np.concatenate([f[own], borrowed(v, f[~own], f[own].reshape(-1, 2), t)])
    pairs, back = np.unique(f.reshape(-1, 2), axis=0, return_inverse=True)
    share = share[pairs[:, 0]]
    share[:, -1] = np.maximum(0, 1 - share[:, :-1].sum(1))
    joints = {n: at(human.joint(v, bones[n]['head']['cube_name'])) for n in names if n.startswith('finger')}
    ends = {k: at(human.joint(v, bones[f'finger{k}-3.R']['tail']['cube_name'])) for k in range(1, 6)}
    return at(v[pairs[:, 0]]), back.reshape(-1, 3), place(t[pairs[:, 1]]), names, share / share.sum(1, keepdims=True), joints, ends


def turned(axis, a):
    x, y, z = unit(axis)
    c, s, d = np.cos(a), np.sin(a), 1 - np.cos(a)
    return np.array([[c + x * x * d, x * y * d - z * s, x * z * d + y * s], [y * x * d + z * s, c + y * y * d, y * z * d - x * s], [z * x * d - y * s, z * y * d + x * s, c + z * z * d]])


def hand(wrist, to, palm, side, curl=.5, spread=-.07, sex='male', size=.97):
    """side: 1 right, -1 left. curl: 0 flat, 1 a fist. Returns vertices, triangles, texture places, and what the thumb and the
    first finger hold between them."""
    v, f, uv, names, share, joints, ends = rest(sex)
    moves = {n: (np.eye(3), np.zeros(3)) for n in names}
    for k in range(1, 6):
        A0, b0 = np.eye(3), np.zeros(3)
        for j in (1, 2, 3):
            n = f'finger{k}-{j}.R'
            c = joints[n]
            nxt = joints.get(f'finger{k}-{j + 1}.R', ends[k])
            along = nxt - c
            if k == 1:      # The thumb closes across the palm.
                bend = turned(np.cross(along, np.array([.55, .25, -.8])), (.25, .45, .55)[j - 1] * curl)
            else:
                most = (1.25, 1.65, 1.0)[j - 1] * (1 + .05 * (k - 3))
                bend = turned(np.cross(along, [0, 0, -1]), most * curl + (.06, .1, .06)[j - 1])
                if j == 1:
                    bend = turned([0, 0, -1], spread * (k - 3.5)) @ bend
            # Around its joint, after the bones before it.
            A1 = A0 @ bend
            b1 = A0 @ (c - bend @ c) + b0
            moves[n] = (A1, b1)
            A0, b0 = A1, b1
    out = v * share[:, -1:]
    for k, n in enumerate(names):
        a, b = moves[n]
        out = out + share[:, k:k + 1] * (v @ a.T + b)
    held = sum(moves[f'finger{k}-3.R'][0] @ ends[k] + moves[f'finger{k}-3.R'][1] for k in (1, 2)) / 2
    to = unit(np.asarray(to, float))
    palm = np.asarray(palm, float)
    palm = unit(palm - to * (palm @ to))
    if side < 0:
        out, held = out * [-1, 1, 1], held * [-1, 1, 1]
        f = f[:, ::-1]
    # x, y, z of the hand in the world: across, along, the back of the hand.
    frame = np.stack([np.cross(to, -palm), to, -palm])
    return out * size @ frame + wrist, f, uv, held * size @ frame + wrist
