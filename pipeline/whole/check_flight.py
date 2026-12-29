"""Does anything of the whole abbey stand in the way of the drone (app/src/drone.json), or of the guided visit where it shows it (app/src/tour.json) ?
Usage : python3 check_flight.py <folder of the unpacked church> <folder of light.py>
Says each time what is crossed (CROSS), and what comes nearer than NEAR metres. fly_drone.py itself only knows the scan and the pieces of eglise.bin."""
import json
import sys
from pathlib import Path

import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'walls')]
import sc

NEAR = .22
un, lit = sys.argv[1:3]
APP = HERE.parent.parent / 'app/src'
P = sc.plan(un)
LO, SP = np.array(P['LO']), np.array(P['SP'])
rows = lambda w: sc.uv(LO + w[:, :6].copy().view('<u2') / 65535 * SP)
e, n = json.load(open(f'{un}/eglise.json'))['parts'], json.load(open(f'{lit}/n.json'))
cv, cf = np.fromfile(f'{un}/church.v', 'u1').reshape(-1, 16), np.fromfile(f'{un}/church.i', '<u4').reshape(-1, 3)
kept, names = [], []
for k in ('church', 'galleries', 'refectory', 'life', 'chaire', 'farm'):
    x = np.delete(cf[e[k][0] // 3:sum(e[k][:2]) // 3], n['gone'].get(k, []), 0)
    kept.append(x)
    names += [k] * len(x)
nv, nf = np.fromfile(f'{lit}/v.bin', 'u1').reshape(-1, 16), np.fromfile(f'{lit}/i.bin', '<u4').reshape(-1, 3)
for k, p in sorted(n['parts'].items(), key=lambda x: x[1][0]):
    names += [k] * (p[1] // 3)
V, F = np.concatenate([rows(cv), rows(nv)]), np.concatenate([*kept, nf + len(cv)])
scene = rtcs.EmbreeScene()
TriangleMesh(scene, V[F].astype('f4'))
ray = lambda o, d: scene.run(o.astype('f4'), d.astype('f4'), query='INTERSECT', output=True)
i = np.arange(200) + .5
z, t = 1 - 2 * i / 200, i * 2.399963
ball = np.stack([np.sqrt(1 - z * z) * np.cos(t), np.sqrt(1 - z * z) * np.sin(t), z], 1)


def check(name, keys):
    p = sc.uv(np.array(keys, 'f8')[:, :3])
    r = ray(np.repeat(p, 200, 0), np.tile(ball, (len(p), 1)))
    far, who = r['tfar'].reshape(-1, 200), r['primID'].reshape(-1, 200)
    way = np.diff(p, axis=0)
    long = np.maximum(np.linalg.norm(way, axis=1), 1e-6)
    c = ray(p[:-1], way / long[:, None])
    cross = np.append((c['tfar'] < long) & (c['primID'] >= 0), False)
    last = -9
    for k in np.flatnonzero(cross | (far.min(1) < NEAR)):
        if k - last > 4:
            print(name, k, p[k].round(2), f'{far[k].min():.2f} m', names[c['primID'][k] if cross[k] else who[k][far[k].argmin()]], 'CROSS' if cross[k] else '')
            last = k
    print(name, len(p), 'places looked at')


check('drone', json.load(open(APP / 'drone.json'))['rebuilt'])
tour = json.load(open(APP / 'tour.json'))
for place in tour['places']:
    for view in place.get('views', []):
        if view.get('church') == 'all' and len(view.get('keys', ())) > 1:
            check(f"{place['id']} {view['from']}", view['keys'])
