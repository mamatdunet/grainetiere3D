"""The two ways through the Projet 2030 : a flight, and a guided visit at the pace of a walk, with its text. Written into app/src/drone.json, next to the
flights of fly_drone.py, which it leaves as they are.
Usage : python3 fly.py <ground.bin> <folder of the unpacked scene> <base.npz's folder>
Each stage gives the points it goes through, what is looked at from each, and what is told ; it lasts as long as its text takes to read.
z : None for a walker, whose eyes stay above the floor. What is left between the way and the walls is printed : check it."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'walls')]
import sc
from foot import cleared, inside

ground, un, folder = sys.argv[1:4]
OUT = HERE.parents[1] / 'app/src/drone.json'
RATE, COS, SIN = 10, .94552, .32556
EYES = 1.62
READ, PAUSE = 15.5, 1.1                 # letters a second when a line is not recorded, and seconds more for each line
SPOKEN = {t: b - a for t, _, a, b in json.loads((HERE / 'spoken.json').read_text())} if (HERE / 'spoken.json').exists() else {}    # how long each line lasts, from voice.py

STAGES = {
    'projet-visite': dict(walk=1.5, fly=6.5, turn=.75, smooth=5, stages=[
        ('', [((-46, -40, 24), (-4, 10, 0)), ((-24, -44, 21), (-3, 6, 0)), ((-9, -46, 19), (-3, 0, 0)), ((1, -41, 14), (-3, -8, 1))],
         ['En 2030, l’abbaye de la Grainetière aura neuf cents ans.',
          'Un projet propose de rendre un toit et des murs à trois parties disparues : les galeries du cloître, le réfectoire et la nef de l’église.',
          'Cette visite en est une interprétation, faite pour ce site d’après les esquisses du cabinet ARCHI TRAV. Cette interprétation en 3D n’a pas été soumise à validation au cabinet par l’auteur de ce site.']),
        ('', [((3.6, -35, 7), (-3.4, -12, 1.2)), ((1.6, -30, 3.4), (-3.4, -13, 1.2)), ((-1.2, -28.6, 2.6), (-3.6, -13, 1.2))],
         ['Au sud, le réfectoire des moines retrouverait son volume, sous un toit de cuivre rouge-brun.',
          'L’ancien portail serait muré, avec un contrefort de granit en son milieu.']),
        ('L’entrée, à l’ouest', [((-9, -25, 11), (-26, -10, 2)), ((-22, -23, 17), (-30, -5, 0)), ((-36, -18, 17), (-29, -3, 0)), ((-46, -8, 10), (-26, -2.5, 0)), ((-45, -3.2, 3), (-24, -2.45, 0)), ((-40.5, -2.5, .3), (-22, -2.45, -.3)), ((-37.5, -2.45, -.1), (-22, -2.45, -.4)), ((-32.4, -2.45, None), (-20, -2.45, -.5)), ((-25.6, -2.45, None), (-16, -2.4, -.6))],
         ['L’étude de 2021 place l’entrée à l’ouest, là où elle était autrefois. Une passerelle de bois mènerait à la vieille porte, sous un portique.',
          'Le dossier du projet, soumis pour étude à la direction régionale des affaires culturelles début 2025, préférerait garder l’entrée au sud, mais elle n’est pas illustrée ici.'], 'projet', 1.5),
        ('La galerie sud', [((-22, -2.45, None), (-12, -2.2, -.5)), ((-17.4, -2.35, None), (-6, -1.9, -.4)), ((-12.5, -2.1, None), (-2, 6, .3)), ((-9, -2.0, None), (3, -1.8, -.2)), ((-5.6, -2.0, None), (4, -1.8, -.3))],
         ['Voici la galerie sud : des poteaux et des arcs de bois, entre des piliers de granit.',
          'Ces petits arcs répondent aux arcades de la galerie ouest, la seule encore debout.']),
        ('L’accueil et la boutique', [((-4.0, -2.6, None), (-3.9, -9, -.8)), ((-3.85, -5.6, None), (-5.5, -11, -.8)), ((-4.3, -7.4, None), (-11, -11, -.8)), ((-4.3, -7.6, None), (-11, -8.6, -.7))],
         ['Au rez-de-chaussée du réfectoire, l’accueil et la boutique du monastère. Les visites partiraient d’ici.']),
        ('L’accueil et la boutique', [((-2.5, -9.3, None), (.4, -7.4, -1.3)), ((-2.3, -9.4, None), (.5, -7.3, -1.2))],
         ['Le comptoir, les étagères et la maquette sont inventés pour ce site : l’étude fixe les volumes, pas les meubles.']),
        ('Le réfectoire', [((-1.0, -11.0, None), (2.7, -11.6, -.7)), ((1.2, -11.85, None), (2.8, -11.4, -.5)), ((2.66, -11.75, None), (2.7, -7, 1.3)), ((2.7, -6.1, None), (2.2, -4.6, 2.4)), ((1.5, -5.5, None), (-5, -6.6, 2.6))],
         ['L’escalier et l’ascenseur sont supposés eux aussi.']),
        ('La salle de l’étage', [((.4, -5.6, None), (-11, -9, 2.2)), ((.2, -5.6, None), (-8, -8.8, 5.4)), ((.2, -5.6, None), (-9, -10, 2.6))],
         ['Cette salle servirait aux réunions, aux conférences et aux séminaires.', 'La charpente de bois, tendue par des câbles d’acier, suit les esquisses.']),
        ('Le réfectoire', [((1.5, -5.4, None), (2.8, -7.5, 1.6)), ((2.7, -6.1, None), (2.7, -11, -.2)), ((2.68, -11.4, None), (.4, -11.9, -.7)), ((1.0, -11.6, None), (-3.5, -9, -.8)), ((-2.6, -9.6, None), (-4.2, -4, -.6)), ((-3.85, -6, None), (-3.85, -1, -.5)), ((-3.8, -2.7, None), (3, -1.6, -.4))],
         ['Retour au cloître, par la porte du nord.']),
        ('La galerie sud', [((-2.6, -1.9, None), (9, -1.8, -.2)), ((7.4, -1.9, None), (10.5, 0, -.4))], []),
        ('La galerie est', [((9.2, -.4, None), (9.6, 10, -.3)), ((9.2, 5.5, None), (12.4, 9.4, 0)), ((9.0, 9, None), (12.4, 9.6, 0)), ((8.9, 15, None), (8.4, 26, 0)), ((8.6, 19.6, None), (8.0, 27, .2))],
         ['La galerie de l’est abriterait la façade de la salle capitulaire, où les moines tenaient conseil.',
          'Avec la galerie nord, elle serait construite en premier.']),
        ('La galerie nord', [((8.2, 23.4, None), (6, 27.6, .4)), ((6.4, 26.5, None), (-8, 26.6, .2)), ((-6.6, 26.5, None), (-14, 26.4, -.2)), ((-9.5, 25.9, None), (-9.6, 18, -.6))],
         ['La galerie nord s’adosse au mur de l’église.', 'Elle est un peu plus haute que les autres : quelques marches y mènent.']),
        ('Le jardin du cloître', [((-9.6, 22.4, None), (-6, 10, 0)), ((-8.8, 17, None), (6, 10, .6)), ((-8.4, 15, None), (2, 25, 1.6)), ((-8.4, 14.2, None), (-10, 28, 3))],
         ['Le jardin retrouverait ainsi une galerie sur ses quatre côtés.', 'L’ouest est ancien, le sud, l’est et le nord seraient neufs.']),
        ('', [((-9.5, 16, 7), (-4, 32, 5)), ((-14, 21, 13), (-6, 35, 5)), ((-27, 28, 15), (-12, 36, 4)), ((-37, 33, 7), (-20, 35.6, 3)), ((-32, 35.5, 2.4), (-15, 35.5, 2))],
         ['Reste l’église. Son mur sud est encore debout : le nouveau toit s’y poserait, séparé de lui par une bande de verre.', 'La façade serait de bois et de verre.']),
        ('La nef', [((-25.2, 35.5, 1.35), (-8, 35.5, 2)), ((-14, 35.5, None), (4, 35.5, 3)), ((-6, 35.5, None), (2, 31, 3.4)), ((1.5, 35.5, None), (13, 35.5, 2.6)), ((4.6, 35.4, None), (13, 35.5, 2.4))],
         ['La nef servirait au festival, aux concerts, et à la messe du dimanche en été.', 'À droite, les pierres du Moyen Âge. À gauche, un mur neuf.',
          'Les chaises, l’autel et les lampes sont supposés.', 'Au fond, une paroi de verre regarde les ruines du chœur, qui restent à ciel ouvert.']),
        ('L’autre version : le transept', [((4.8, 35.2, None), (17, 35.6, 4)), ((6.4, 33.3, None), (17, 35, 4)), ((11.6, 33.1, None), (18, 36, 4.4)), ((15.2, 35, None), (17.5, 45, 4)), ((16.4, 35.5, None), (17, 47, 5))],
         ['L’étude de 2021 propose aussi une version plus grande. La paroi de verre disparaît, et la nef s’ouvre sur le transept et le chœur.',
          'Les piles anciennes porteraient de nouveau un toit, à treize mètres du sol.'], 'projet2'),
        ('L’autre version : le chœur', [((18.4, 35.6, None), (30, 35.6, 4)), ((23.6, 35.0, None), (33, 35.8, 4)), ((24.2, 34.6, None), (30, 36.6, 8)), ((24.2, 34.4, None), (27, 39, 3.4)), ((23.4, 34.6, None), (10, 36, 3.4))],
         ['L’abside ronde serait fermée par de hautes lames de bois et de verre, posées sur les murs en ruine.',
          'Ici, la charpente et les vitrages sont simplifiés : les esquisses ne les détaillent pas.',
          'Le dossier soumis début 2025 préfère la nef seule.'], 'projet2'),
        ('L’autre version : l’absidiole nord', [((18.4, 37, None), (21, 47, 2.4)), ((17.8, 43.2, None), (25.4, 47.8, 2)), ((18.3, 46.6, None), (25.5, 47.9, 2.8)), ((16.9, 49, None), (20, 56, 1.8)), ((16.9, 50.4, None), (22, 55, 2))],
         ['Au nord, l’absidiole disparue retrouverait ses murs, en bois et en verre.'], 'projet2', 2.8),
        ('', [((17.4, 54, 2.4), (25, 49, 3)), ((20.5, 58.5, 5), (25, 47, 3.5)), ((27, 61, 8.5), (25, 45, 3.5))], [], 'projet2', 1.7),
        ('L’autre version', [((38, 60, 20), (18, 36, 4)), ((46, 44, 23), (14, 32, 2))],
         ['Vue du ciel, elle rendrait à l’église toute sa longueur.'], 'projet2'),
        ('', [((48, 26, 24), (6, 20, 0)), ((36, -14, 27), (0, 10, 0)), ((8, -36, 28), (-4, 10, 0))],
         ['Les galeries viendraient d’abord, puis le réfectoire, et enfin la nef.', 'Un dossier a été déposé en janvier 2025 pour obtenir l’avis des services de l’État.',
          'Rappelons-le : ces images sont une interprétation. Seuls les dessins d’ARCHI TRAV font foi.']),
    ]),
    'projet': dict(walk=4, fly=8.5, turn=1.5, smooth=7, stages=[
        ('', [((-46, -40, 24), (-4, 10, 0)), ((-24, -44, 21), (-3, 4, 0)), ((-4, -48, 18), (-3, -6, 0)), ((3.4, -34, 7), (-3.6, -12, 1.4)), ((-1.4, -24.4, 4.4), (-7, -12, 1.6)), ((-13, -22.4, 8), (-24, -12, 3)), ((-26, -26, 10.5), (-28, -8, 1)), ((-34.6, -25, 9.4), (-29, -4, 0)), ((-37.2, -15.6, 5), (-25, -2.8, 0)), ((-36.6, -6, 1), (-22, -2.45, -.3))], []),
        ('L’entrée, à l’ouest', [((-34, -2.45, -.25), (-20, -2.45, -.5)), ((-25, -2.45, -.4), (-14, -2.4, -.6)), ((-19, -2.4, -.6), (-9, -2, -.5))], []),
        ('La galerie sud', [((-13, -2.1, -.5), (-2, -1.9, -.4)), ((-4.7, -1.75, -.5), (-3.6, -4.6, -.5))], []),
        ('Le réfectoire', [((-3.88, -2.9, -.55), (-3.85, -8, -.6)), ((-3.85, -4.4, -.55), (-3.85, -9, -.6)), ((-3.85, -5.8, -.55), (-4.4, -11, -.7)), ((-4.6, -8.2, -.5), (-10, -9.5, -.6)), ((-3.4, -9.4, -.5), (0, -12, -.6)), ((.6, -11.6, -.5), (3, -11.6, -.3)), ((2.6, -11.5, -.35), (2.75, -7, 1.6)), ((2.7, -9.4, .75), (2.7, -5, 2.8)), ((2.68, -6.6, 2.55), (1.4, -4.6, 2.9)), ((1.5, -5.7, 2.75), (-6, -8, 2.9))], []),
        ('La salle de l’étage', [((-1.6, -8.2, 3.1), (-11, -8.8, 2.6)), ((-6.4, -9.2, 3.2), (-11, -7.4, 3)), ((-7.8, -8.6, 3.2), (-4, -4.4, 4)), ((-6.2, -8.4, 3.3), (3, -8.6, 3.6)), ((-1.4, -8, 3.1), (3, -7, 2.6)), ((1.3, -5.5, 2.85), (3, -7.4, 1.8))], []),
        ('Le réfectoire', [((2.74, -5.8, 2.75), (2.7, -11, -.2)), ((2.74, -7.6, 1.9), (2.7, -12, -.4)), ((2.7, -9.4, .75), (2.6, -13, -.6)), ((2.5, -11.4, -.3), (-1, -11.8, -.6)), ((.4, -11.55, -.5), (-5, -10, -.6)), ((-1.6, -11.2, -.5), (-5, -8, -.6)), ((-3.1, -9.2, -.5), (-4.2, -4, -.5)), ((-3.75, -7.2, -.5), (-3.85, -2, -.5)), ((-3.85, -5.9, -.55), (-3.8, -1, -.5))], []),
        ('La galerie sud', [((-3.85, -4.2, -.55), (-3.4, -.6, -.4)), ((-3.8, -2.6, -.5), (-1, -.8, -.4)), ((-1.0, -1.8, -.5), (9, -1.6, -.3)), ((6.8, -1.7, -.4), (9.6, 4, -.3))], []),
        ('La galerie est', [((9.3, .8, -.4), (9.2, 10, -.2)), ((9.1, 10, -.2), (8.8, 20, 0)), ((8.7, 19, 0), (8, 27, .4))], []),
        ('La galerie nord', [((8.3, 23.6, .4), (3, 26.8, .5)), ((6.6, 26.3, .7), (0, 26.6, .5)), ((1, 26.6, .7), (-8, 26.5, .5)), ((-6.6, 26.4, .5), (-10, 24, 0)), ((-9.6, 24.4, .1), (-9.4, 16, 0))], []),
        ('Le jardin du cloître', [((-9.2, 20.4, .1), (-5, 9, .4)), ((-6, 13, .4), (4, 6, 1)), ((-1, 9.5, 2.2), (6, 16, 3)), ((2, 15, 5.4), (-4, 32, 7)), ((-5, 22, 10.5), (-20, 34, 7))], []),
        ('', [((-20, 27, 14), (-30, 35, 6)), ((-33, 29, 9), (-30, 37, 3)), ((-35, 35, 4), (-18, 35.5, 2.5))], []),
        ('La nef', [((-26, 35.5, 1.5), (-8, 35.5, 2.4)), ((-20, 35.5, 1.6), (4, 35.5, 3)), ((-6, 35.5, 3.4), (13, 35.5, 3.4)), ((3.4, 35.4, 3.2), (17, 35.6, 3.2))], []),
        ('L’autre version : le transept et le chœur', [((6.6, 35.4, 3), (20, 35.6, 3.4)), ((14, 35.5, 3), (28, 35.6, 4)), ((22, 35.1, 4), (31, 36, 5)), ((27.4, 34.2, 4.8), (29, 40, 5)), ((28, 36.4, 5), (20, 37.4, 5)), ((23, 36.6, 5), (14, 38, 5)), ((18.4, 37.6, 4), (20, 47, 2.6)), ((17.8, 43.2, 2.2), (25.4, 47.8, 2.2)), ((18.3, 46.6, 1.9), (25.5, 47.9, 3)), ((16.9, 49.8, 1.3), (20, 56, 2)), ((17.4, 54, 2.4), (25, 49, 3))], [], 'projet2'),
        ('L’autre version', [((20.5, 58.5, 5), (25, 47, 3.5)), ((27, 61, 8.5), (25, 45, 3.5)), ((37, 57, 18), (18, 35, 4)), ((45, 36, 17), (16, 34, 4)), ((40, 18, 17), (8, 26, 2))], [], 'projet2'),
        ('', [((30, -6, 19), (0, 8, 0)), ((10, -30, 21), (-4, 6, 0)), ((-8, -40, 24), (-4, 8, 0))], []),
    ]),
}

# ---- what stands there
P = sc.plan(un)
V, T, D, K = sc.merged(un)
glass = np.array([k.startswith('verre') for k in K])
T = T[~glass[T[:, 0]]]
raw = np.frombuffer(open(ground, 'rb').read()[:500 * 475 * 9], 'u1').reshape(475, 500, 9)
gx, gy = np.meshgrid(-49.9 + .2 * np.arange(500), -39.9 + .2 * np.arange(475))
G = sc.uv(np.stack([gx, gy, raw[..., :2].copy().view('<u2')[..., 0] / 65535 * 16 - 8], -1).reshape(-1, 3))
i = np.arange(500 * 475).reshape(475, 500)
GF = np.concatenate([np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 3)])
soil = np.concatenate([np.isin(D['m'], (5, 6)), np.ones(len(G), bool)])
V, T = np.concatenate([V, G]), np.concatenate([T, GF + len(V)])


def world(names):
    c = V[T].mean(1)
    keep = ~(cleared(c) | (soil[T[:, 0]] & (c[:, 2] < 9) & inside(c[:, 0], c[:, 1], 'choir' in names)))
    tri = [V[T[keep]]]
    for name in names:
        q = np.load(f'{folder}/{name}.npz')['q']
        tri += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    s = rtcs.EmbreeScene()
    TriangleMesh(s, np.concatenate(tri).astype('f4'))
    return s


def shoot(s, O, d):
    return s.run(np.asarray(O, 'f4').copy(), np.broadcast_to(d, np.shape(O)).astype('f4').copy(), query='DISTANCE')


k = np.arange(300) + .5
z = 1 - 2 * k / 300
ball = np.stack([np.sqrt(1 - z * z) * np.cos(k * 2.399963), np.sqrt(1 - z * z) * np.sin(k * 2.399963), z], -1)
WORLDS = {'projet': world(['base', 'front']), 'projet2': world(['base', 'choir'])}


def eyes_at(p, near, world='projet'):
    """Above the floor found under a walker who comes from the height near ; a foot is wider than a gap between two steps."""
    under = [[p[0] + a, p[1] + b, near + .3] for a, b in ((0, 0), (.08, 0), (-.08, 0), (0, .08), (0, -.08))]
    return near + .3 - float(shoot(WORLDS[world], under, (0, 0, -1)).min()) + EYES


def fly(plan):
    points, looks, times, names, said, parts, clock, walked = [], [], [], [], [], [], 0., []
    for name, way, text, *more in plan['stages']:      # more : which version, and how much quicker than usual
        spans, here, quick = [], *(more + ['projet', 1][len(more):])
        for (u, v, z), target in way:
            on_foot = z is None
            before = np.array(points[-1]) if points else None
            if on_foot:
                # In small steps, so as to climb with the stairs and the ramps.
                z = before[2]
                for t in np.linspace(0, 1, 2 + int(np.hypot(u - before[0], v - before[1]) / .15))[1:]:
                    z = min(eyes_at(before[:2] + t * (np.array([u, v]) - before[:2]), z - EYES + .5, here), z + .3)
            p, to = np.array([u, v, z]), np.array(target) - [u, v, z]
            look = [np.arctan2(to[1], to[0]), np.arctan2(to[2], np.hypot(*to[:2]))]
            if looks:
                look[0] = looks[-1][0] + np.angle(np.exp(1j * (look[0] - looks[-1][0])))
                spans.append(max(np.linalg.norm(p - before) / plan['walk' if on_foot or abs(z) < 5 and name else 'fly'], abs(look[0] - looks[-1][0]) / plan['turn'], .1) / quick)
            else:
                spans.append(0.)
            points.append(p), looks.append(look), walked.append(on_foot)
        lasts = [SPOKEN.get(t, len(t) / READ) + PAUSE for t in text]
        total = max(sum(spans), sum(lasts) + (.8 if text else 0))
        at = clock + np.cumsum(spans) * total / sum(spans)
        if name:
            names.append([name, round(clock + .5, 1), round(clock + total, 1)])
        for line, t, length in zip(text, clock + np.cumsum([0, *lasts]) + .4, lasts):
            said.append([line, round(t, 1), round(t + length - .3, 1)])
        if here != 'projet':
            parts.append([here, round(clock, 1), round(clock + total, 1)])
        times += list(at)
        clock += total
    times = np.array(times)
    t = np.arange(0, clock, 1 / RATE)
    keep = np.r_[True, np.diff(times) > 1e-6]
    way = np.concatenate([np.array(points), np.array(looks)], 1)[keep]
    way = PchipInterpolator(times[keep], way)(t)
    way = gaussian_filter1d(way, plan['smooth'], axis=0, mode='nearest')
    stands = lambda second: next((p for p, a, b in parts if a <= second <= b), 'projet')
    foot = np.interp(t, times, np.array(walked, float)) > .99
    for j in np.flatnonzero(foot):
        way[j, 2] = min(eyes_at(way[j, :2], way[j, 2] - EYES + .5, stands(j / RATE)), way[j, 2] + .3)
    way[:, 2] = np.where(foot, gaussian_filter1d(way[:, 2], 4, mode='nearest'), way[:, 2])
    turn = gaussian_filter1d(np.gradient(way[:, 3]) * RATE, 5)
    speed = np.linalg.norm(np.gradient(way[:, :3], axis=0), axis=1) * RATE
    lean = np.zeros(len(way)) if any(walked) else np.clip(.3 * np.arctan(turn * speed / 9.81), -.16, .16)
    for (name, a, b) in names + [['whole', 0, clock]]:
        w = way[int(a * RATE):int(b * RATE)]
        near = np.full(len(w), 99.)
        who = np.array([stands(a + k / RATE) for k in range(len(w))])
        for which in set(who):
            k = who == which
            for d in ball:
                near[k] = np.minimum(near[k], shoot(WORLDS[which], w[k, :3], d))
        j = near.argmin()
        print(f'{name:34s} {a:6.1f} {b:6.1f}  nearest wall {near[j]:.2f} at', way[int(a * RATE) + j, :3].round(1), f'fastest {speed[int(a * RATE):int(b * RATE)].max():.1f} m/s', flush=True)
    x, y = way[:, 0] * COS + way[:, 1] * SIN, way[:, 1] * COS - way[:, 0] * SIN
    yaw = way[:, 3] - np.arctan2(SIN, COS)
    return np.stack([x, y, way[:, 2], yaw, way[:, 4], lean], 1).round(3).tolist(), names, said, parts


# The crowns of today's trees : how far out of each the way stays, 1 at its edge.
TREES = np.array([t for name in json.loads((OUT.parent / 'color/arbres-places.json').read_text())['arbres'].values() for t in name], 'f8')
TREES = TREES[(TREES[:, 2] > -50) & (TREES[:, 7] > 4)]


def off_trees(keys):
    way = np.array(keys)[:, None, :3]
    out = np.sqrt(((way[..., :2] - TREES[:, :2]) ** 2).sum(-1) / TREES[:, 6] ** 2 + ((way[..., 2] - TREES[:, 2] - TREES[:, 7] * .58) / (TREES[:, 7] * .5)) ** 2)
    for j in np.flatnonzero(out.min(1) < 1.15)[::5]:
        u, v = sc.uv(np.array(keys[j][:3]))[:2]
        print(f'   {j / RATE:.1f} s, near a tree : {out[j].min():.2f}', np.round([u, v, keys[j][2]], 1), 'tree', np.round(sc.uv(TREES[out[j].argmin(), :3]), 1), TREES[out[j].argmin(), 6:8])


laps = json.loads(OUT.read_text())
for name, plan in STAGES.items():
    keys, names, said, parts = fly(plan)
    laps[name], laps['names'][name] = keys, names
    laps['rooms'][name], laps['bell'][name] = [], []
    laps.setdefault('said', {})[name], laps.setdefault('part', {})[name] = said, parts
    print(name, len(keys) / RATE, 's')
    off_trees(keys)
OUT.write_text(json.dumps(laps, separators=(',', ':')))
