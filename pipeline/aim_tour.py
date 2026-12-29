"""Point the camera of the guided tour at what the voice is saying, and open the tour with a flight over the abbey.

plan_tour.py finds where to walk, and sweeps the gaze over open spaces without knowing the text. Here each cue names
the first words of a sentence and what to look at from then on: a point of the abbey, or a direction in a room.
None gives the gaze back to the plan. The sentences are dated from the recordings (see make_voice.py); those dates
are kept in voice_times.json, as the raw recordings are not in Git.
Reads pipeline/tour_plan.json, writes app/src/tour.json: python pipeline/aim_tour.py
"""
import json
import re

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d

import make_voice as voice

PIPELINE = voice.ROOT / "pipeline"
STEP = 0.1
EARLY = 1.6             # seconds: the turn starts before the sentence, so that it is over when the words are said
MAX_TURN = np.radians(21) * STEP
MAX_TILT = np.radians(9) * STEP
DRIFT = np.radians(4)   # a long look is never quite still
DRIFT_TIME = 22.0
LEFT_OUT = {"sacristie"}  # places of the plan that the visit no longer stops at
LAST_LOOK = 3.0         # seconds in a place after its last word
CUT_EARLY = 0.5         # seconds: a cut comes in the silence before the sentence


def turned(yaw, pitch=0.05):
    """A direction rather than a point, for the rooms: degrees from the east, counterclockwise."""
    return np.radians(yaw), pitch


def abbey(u, v, z=0.0):
    """A point given along the walls (u to the east range, v to the church), as in pipeline/walls."""
    return round(u * 0.94552 + v * 0.32556, 2), round(v * 0.94552 - u * 0.32556, 2), z


GARTH, WELL = (-2, 14, 0), (-7, 13.5, -1.2)
WEST_ARCADE, REFEND = (-11, 14, 0), (-14.5, -5, 2)
READER, TRANSEPT_SOUTH = (-0.6, -12, 0), (22.8, 12, 0)
ALTAR, NICHE = (36.7, 25.1, 0), (35, 20.5, 0.4)
LAST_APSE, DRAGONS = (31, 14, 1.5), (27.62, 13.5, 5.3)
NORTH_APSE, CUPBOARD = (37, 33, 1), (18.3, 17.5, 0)
PRESS, ARCH = (-17.5, 33, 0), (-18.5, 17, -1.2)
CORNER = (-8.5, 37, 2.2)
NAVE_VAULTS = (28, 28, 6)

CUES = {
    "entree": [("Nous voici", (-30, 3, 0.3)), ("Ici, on", None), ("L’arrachement", (-13, 13, 1.5)), ("Et dehors", None)],
    "cloitre": [
        ("Dans le cloître", WELL), ("Il n’était pas", None), ("Les belles arcades", WEST_ARCADE),
        ("Le gothique", (14, 5, 0)), ("Levez les yeux", (2, 31, 4.5)), ("Celle de l’ouest", (-9, 19, 1.5)),
        ("Celles du nord", (6, 29.5, 2)), ("L’âge d’or", None), ("Sa dernière", GARTH), ("Ils donnent", (-10, 12, 0.6))],
    "salle_capitulaire": [
        ("Les trois ouvertures", (15.5, 5.5, 0.3)), ("Mais plus d’un siècle", (23, 2.5, 2)),
        ("Admirez les voûtes", (24, 6, 3)), ("Pas de chapiteau", (19, 5, 1.6)), ("Après la Révolution", None)],
    "grand_refectoire": [
        ("Nous sommes", (-7, -7, 0.5)), ("Vers 1200", (-5, -14, 1)), ("Cherchez dans le mur", READER),
        ("Au seizième siècle", None), ("Puis, vers 1620", REFEND), ("Pour cela", (-6, 3, 1)),
        ("Sur ce mur", (-14.5, -5, 3)), ("Et dans les angles", (-15.5, -10.5, 1)), ("Pourquoi un réfectoire", None),
        ("Comme pour l’église", (6, 32, 2))],
    "boutique": [
        ("De l’autre côté", turned(235, 0.12)), ("C’était le petit", turned(285, 0.1)), ("environ soixante-dix", turned(330)),
        ("Au-dessus", turned(328, 0.38)), ("En sortant", turned(48))],
    "galerie_ouest": [
        ("Regardez les corbeaux", (-15.8, 13, 2.8)), ("Le calcaire", (-16.2, 16.6, -1.4)), ("Il représente", (-16.0, 16.0, -1.4)),
        ("Il s’agit", (-12.6, 26, -1)), ("Et le baron", None)],
    "ancienne_cuisine": [("L’un donnait", turned(340)), ("L’autre donnait", turned(265)), ("L’emplacement", None),
                         ("Et une porte", turned(202))],
    "mur_ouest": [
        ("Longeons", (-19, 13, 1)), ("L’autre a été", None), ("Là se trouvait", (-19.5, 11, 0.5)),
        ("On voit encore", (-19.5, 10, 0)), ("Les ouvertures", (-18, 17, 3.2)), ("Regardez maintenant", ARCH),
        ("L’explication", (-17.5, 20, -2)), ("Par sécurité", (-17, 22, 0)), ("Plus loin, un pressoir", PRESS),
        ("Nous sommes ici", None)],
    "nef": [
        ("À l’angle", CORNER), ("Juste en dessous", (-7.5, 36.5, -0.6)), ("À droite", (16, 29.5, 2)),
        ("À gauche", (17, 40, -0.5)), ("Pour le reste", None), ("La nef se composait", NAVE_VAULTS),
        ("Que s’est-il", (37, 25, 3)), ("Et pour venger", None)],
    "croisee": [
        ("Une grille", (32, 27, 0)), ("Au-delà", ALTAR), ("De chaque côté", None), ("Levez les yeux", turned(150, 0.75)),
        ("Elle soutenait", turned(75, 0.7)), ("La corde", turned(40, 0.3)), ("Et pour monter", (36, 34, 2.5)),
        ("Au sol", (29, 21.5, -2.2)), ("Quant aux deux", (30, 17, 2.5)), ("Mais avançons", ALTAR)],
    "abside": [
        ("Nous voici", ALTAR), ("À la Révolution", None), ("Presque deux siècles", ALTAR),
        ("Dans le mur", NICHE), ("Et sous nos pieds", (35.5, 24, -1.8))],
    "transept_nord": [
        ("Combien d’autels", NORTH_APSE), ("un dans l’abside", ALTAR), ("Mais un inventaire", NORTH_APSE),
        ("Sans doute dans une crypte", (28, 28, -2)), ("Et une fouille", (30, 32, -2)), ("L’absidiole qui", NORTH_APSE),
        ("Et c’est de ce côté", (30, 45, 0))],
    "absidioles_sud": [
        ("De l’autre côté", (33, 18, 1)), ("À l’entrée", (32, 17.5, 2.6)), ("Tous, sauf un", LAST_APSE),
        ("En haut à droite", DRAGONS), ("Au douzième siècle", LAST_APSE), ("Imaginez aussi", (31, 13.5, 3)),
        ("Le matin", (33, 13, 1.2)), ("Dans ce bras", (21, 15, 0.5)), ("Une petite porte", TRANSEPT_SOUTH),
        ("La troisième", (20, 23, 0)), ("À côté", CUPBOARD)],
    "cote_est": [
        ("Regardez le chevet", (34.5, 20.5, 2)), ("Le matin", (35, 23, 1.5)), ("Tout près", None),
        ("Le granite cède", (32, 13, 1)), ("À la place", (29, 8, 0)), ("Plus loin, on", (27.5, 1.5, 0)),
        ("Au-dessus", (27, 2, 3.5)), ("Le terrain", (31, 9, 1)), ("En haut", (33, 22, 3)), ("En bas", (31, -25, -3)),
        ("Ce ruisseau", (45, -35, -3)), ("Mais il", (52, -25, -3)), ("Plus loin commence", (30, -60, 0)),
        ("De l’eau", None)],
    "passage_champs": [("Une autre association", (4, 3, 0)), ("Et les moines", (-6, 8, 0.5))],
    "retour_cloitre": [("Nous revoici", GARTH), ("Merci", (-10, 12, 0.6))],
}
# Where the walk waits or hurries: at this second of the place, stand where the plan had put us at that other second.
PACES = {
    # On to the middle of the nave while the church is seen from outside, then through it.
    "nef": [(31, 30), (35.5, 30), (73, 48), (82, 58), (90, 83)],
    "abside": [(13, 13), (33, 13), (41, 41)],
    # Away from the east wall early, to see the reader's pulpit in it.
    "grand_refectoire": [(1, 29), (20, 39), (31, 39.5), (43, 44), (57, 50)],
}

# Where the voice leaves the place it is in: other views of the abbey, cut in like in a film. For each, the first words
# it is shown on, then where the camera starts and ends, and what it looks at when it starts and ends.
# None gives the picture back to the walk. With HOLD, the camera arrives early and stays still for that many seconds; words may
# come with a number, for a view shown that many seconds after they start. CHURCH, GALLERIES and REFECTORY raise what is lost as it may have stood
# (see church.js), around the walk or in the view that follows: only while the voice describes it, after it has said that it is a hypothesis.
# ALL raises everything, with its people and its farmyard. A list of (second of the view, where, looking at) is a path of its own, for a
# camera that turns or goes through a door. SLOW: the dissolve that leads to it takes its time.
HOLD = 2.2
CHURCH, GALLERIES, REFECTORY, ALL = REBUILT = ("church", "galleries", "refectory", "all")
SLOW = "slow"
# From over the garth down between two columns of the west gallery to the old door of the refectory, and through it: the same path before and after it rises.
TO_REFECTORY = [
    (0, abbey(-5, 15, 13), abbey(-9, -9, 3)), (2.4, abbey(-5, 15, 13), abbey(-9, -9, 3)), (4.6, abbey(-8, 12, 9.5), abbey(-11, -9, 2.5)),
    (7.2, abbey(-13.4, 3.0, 1.0), abbey(-14.9, -6, 0)), (8.2, abbey(-14.9, 1.97, 0.1), abbey(-15.9, -8, -0.2)), (9.3, abbey(-17.1, 1.95, -0.2), abbey(-15.9, -8, -0.2)),
    (11.4, abbey(-16.25, -4.2, -0.3), abbey(-14.5, -9, 0)),
    (13, abbey(-15.2, -7.2, -0.2), abbey(-9, -11, 1)), (15, abbey(-13.6, -8.4, -0.1), abbey(-5, -13, 2)), (17.5, abbey(-9.5, -8.6, -0.1), abbey(2, -12.2, 0.4))]
VIEWS = {
    "abords": [(("Le chantier", 2.6), ALL), ("Huit siècles", None)],
    "entree": [("Et dehors", ALL, abbey(-31, -9, 10), abbey(-35.5, -5, 7.5), abbey(-55, 7, -1), abbey(-55, 9, -1))],
    "cloitre": [
        ("Celle de l’ouest", (-15.6, 9, 0), (-15.3, 14.5, 0), (-13.6, 24, 0), (-13.2, 27, 0)),
        # The same spot before and after: the galleries rise around the garth, and the refectory behind that of the south.
        ("Et les trois autres", (-10.5, 6.3, 0.2), (-10.2, 6.5, 0.2), (11.9, 19.2, 0.9), (11.9, 19.2, 0.9)),
        ("Relevons-les", ALL, (-10.2, 6.5, 0.2), (-5.6, 8.3, 0.5), (11.9, 19.2, 0.9), (14.0, 13.1, 0.9)),
        ("On pouvait alors", ALL, (9.8, -1.8, -0.2), (11.6, 4.5, -0.2), (16.7, 21.8, -0.2), (16.7, 22.8, -0.2)),
        ("Celles du nord", None),
        ("L’âge d’or", ALL, (30, -34, 27), (46, -14, 23), (1, 9, 0), (3, 11, 0)),
        ("Mais la guerre", ALL, abbey(-46, -31, 4), abbey(-43, -34, 3), abbey(-30, -13, 5), abbey(-27, -13, 5)),
        ("En 1372", ALL, abbey(-42, -38, 14), abbey(-44, -29, 11), abbey(-55, 6, 0), abbey(-55, 7, 0)),
        # One slow turn, from high up, while what the abbey lost goes: see LOSSES.
        ("Puis vient", ALL, [(0, abbey(-62, -28, 36), abbey(-10, 6, 0)), (14, abbey(-52, -37, 34), abbey(-7, 7, 0)), (24, abbey(-39, -43, 33), abbey(-4, 9, 0)),
                             (36, abbey(-26, -46, 32), abbey(-1, 10, 0))]),
        ("Sa dernière", None),
    ],
    # From the garth: from inside, one never sees the three openings together.
    "salle_capitulaire": [("Les trois ouvertures", abbey(3.4, 9.6, 0.5), abbey(5.2, 9.4, 0.5), abbey(12, 10, 0.9), abbey(12, 9.7, 0.7)), ("Mais plus d’un siècle", None)],
    "grand_refectoire": [
        ("Relevons-le", TO_REFECTORY[:1] + [(3, *TO_REFECTORY[0][1:])]),
        (("Relevons-le", 1.6), ALL, SLOW, TO_REFECTORY),
        ("Cherchez dans le mur", ALL, abbey(-3.4, -10.2, -0.2), abbey(-1.2, -10.4, -0.2), abbey(3.4, -11.9, -0.2), abbey(3.4, -11.9, -0.3)),
        ("Au seizième", None),
        ("Ils abattent", ALL, (3.6, 13.6, 0.4), (-1.8, 10.1, 0.2), (-3.8, -1.9, 0.6), (-6.6, -0.9, 0.6)),
        ("Sur ce mur", None),
    ],
    # The same spot before and after, for each of the two hatches.
    "ancienne_cuisine": [
        ("Voici l’ancienne", abbey(-28.2, -5.6, 0.1), abbey(-27.9, -5.9, 0.0), abbey(-21.6, -9.2, -0.4), abbey(-21.6, -9.0, -0.5)),
        (("L’un donnait", 0.3), ALL, abbey(-27.9, -5.9, 0.0), abbey(-23.6, -8.6, -0.6), abbey(-21.6, -9.0, -0.5), abbey(-21.2, -8.9, -0.75)),
        ("L’autre donnait", ALL, abbey(-24.0, -9.6, -0.5), abbey(-24.6, -10.4, -0.6), abbey(-25.3, -14.0, -0.7), abbey(-25.3, -14.0, -0.7)),
        ("L’emplacement", ALL, abbey(-25.6, -6.2, -0.3), abbey(-27.6, -6.6, -0.3), abbey(-23.7, -11.5, -1.2), abbey(-23.4, -11.5, -1.0)),
        ("Et une porte", None),
    ],
    "nef": [
        ("Alors, relevons", CHURCH, (-20, 66, 21), (-33, 48, 13), (12, 33, 5), (-4, 39, 6)),
        ("Elle avait la forme", CHURCH, (0, 86, 30), (82, 34, 26), (12, 33, 4), (24, 29, 5)),
        ("Pourquoi une telle", CHURCH, (-27, 47.5, 3), (-22, 45.3, 2.2), (-8, 40.4, 7), (-8, 40.4, 8)),
        ("La nef se composait", CHURCH),
        ("Et pour venger", None),
    ],
    "croisee": [
        ("Une grille", CHURCH, (14.5, 32.7, 1.3), (18, 31.5, 1.3), (37, 25, 2.5), (37, 25, 2.5)),
        ("Au-delà", CHURCH, (21, 30.3, 1.4), (25, 28.9, 1.4), (37, 25, 2), (37, 25, 2)),
        ("Levez les yeux", CHURCH, (19.5, 30.9, 1.3), (21.5, 30.2, 1.3), (28.5, 27.8, 10), (28, 28, 15)),
        ("Elle soutenait", CHURCH, (46, 52, 13), (38, 57, 15), (27.5, 28, 14), (27, 28.5, 15)),
        ("La corde", CHURCH, (21.5, 30.2, 1.3), (22.5, 29.9, 1.3), (28, 28, 12), (29, 27.6, 7)),
        ("Et pour monter", CHURCH, (4, 56, 9), (9, 57.2, 10.3), (24, 33, 9), (24, 33, 10.2)),
        # Up there, by the bell, then two seconds at the window over the cloister.
        (("Et pour monter", 5), CHURCH, (25.55, 27.21, 22.5), (23.77, 26.35, 22.65), (10.57, 19.95, 15), (4.56, 13.24, 3), HOLD),
        ("Au sol", None),
    ],
}

# What the rebuilt abbey loses while the voice tells of it: at that second of the place, how many of its parts are gone (see etape in
# app/src/color-shaders.js: 1 farmyard, 2 refectory's vaults and south gallery, 3 nave, 4 west range, other galleries and high roofs, 5 choir).
LOSSES = {
    "cloitre": [(0, 0), (89.6, 0), (94.2, 1), (117.0, 1), (119.6, 2), (121.4, 2), (124.4, 3), (125.0, 3), (127.6, 4), (128.0, 4), (130.4, 5), (131.5, 5)],
    "grand_refectoire": [(0, 0), (40, 0), (41, 1), (51.2, 1), (54.6, 2), (60, 2)],
}
# The blows it took and survived: when, and on what (1 the east range, 2 the church and the west and south ranges).
BLOWS = {"cloitre": [(92.6, 1), (111.6, 2), (113.0, 2), (114.4, 2)]}
# Names written over the picture as they are said: when, until when, what, and the point they are about.
NAMES = {
    "entree": [
        (33.8, 41, "Écurie", abbey(-54.6, 26.6, 6.4)), (34.5, 41, "Grange", abbey(-61.6, 12.6, 7.8)), (35.4, 41, "Lavoir", abbey(-52, -2.6, 3.0)),
        (36.2, 41, "Pressoir", abbey(-61.9, -6.3, 5.2)), (37.0, 41, "Forge", abbey(-61.9, 0.55, 5.6)), (37.7, 41, "Atelier", abbey(-51.2, 14.6, 2.6)),
        (39.2, 41, "Glacière", abbey(-54.6, -12.4, 3.2))],
    "cloitre": [
        (86, 94.5, "Basse-cour", abbey(-57, 8, 7)), (117.0, 121, "Vers 1620 : voûtes du réfectoire et galerie sud", abbey(-9, -9, 9)),
        (121.4, 125, "1806-1828 : la nef de l’église", abbey(-4, 35, 14)), (125.0, 128, "Avant 1850 : aile ouest, galeries nord et est", abbey(-26, 8, 10)),
        (128.0, 131, "Avant 1860 : le chœur et le clocher", abbey(17, 35, 25))],
    "grand_refectoire": [(6.2, 11.4, "Réfectoire", abbey(-9, -9, 9)), (48.4, 54.5, "Galerie sud", abbey(-4, -1.5, 3)), (48.4, 54.5, "Réfectoire", abbey(-8, -9, 8))],
}

# What is ringed in the picture while a photograph shows it closer: when, until when, then a ring (its middle, how far it goes to
# each side, along u or v, and up and down), or the line it follows.
def ring(middle, side, up, along="v"):
    turn = np.linspace(0, 2 * np.pi, 33)[:-1]
    u, v, z = middle
    return [abbey(u + (side * np.cos(t) if along == "u" else 0), v + (side * np.cos(t) if along == "v" else 0), round(z + up * np.sin(t), 2)) for t in turn]


def line(*points):
    path = PchipInterpolator(np.arange(len(points)), np.array(points))(np.linspace(0, len(points) - 1, 25))
    return [abbey(u, v, round(z, 2)) for u, v, z in path]


def slopes(*points):
    """The same, with corners."""
    return [abbey(*(round(np.interp(t, range(len(points)), axis), 2) for axis in zip(*points))) for t in np.linspace(0, len(points) - 1, 25)]


FIREPLACE = [ring((-22.2, 6.1, -0.8), 0.6, 1.2), ring((-22.2, 3.45, -0.8), 0.6, 1.2)]
UPRIGHT_STONES = line((-22.45, 13.3, -1.3), (-22.45, 12.65, -0.5), (-22.45, 11.1, -0.05), (-22.4, 9.7, -0.45), (-22.3, 8.9, -1.3))
MARKS = {
    "salle_capitulaire": [(25.3, 29.7, ring((12, v, 0.35), side, 1.6)) for v, side in ((11.95, 1.4), (9.05, 1.2), (6.2, 1.4))],
    "grand_refectoire": [
        (22.1, 29.6, ring((3.85, -11.6, 0.6), 1, 1.5)), (54.8, 62.7, slopes((-12.05, -13, 2.7), (-12.05, -9.4, 4.5), (-12.05, -5.6, 2.6))),
        *((62.8, 68, ring((u, v, 0.4), 0.45, 1.6)) for u, v in ((-11.8, -13.3), (-11.8, -4.9)))],
    "ancienne_cuisine": [(4.2, 6.9, ring((-21.2, -9.2, -0.75), 0.75, 0.7)), (7.4, 12.4, ring((-25.65, -13.95, -1.5), 0.8, 0.75, "u"))],
    "mur_ouest": [*((16, 22, points) for points in FIREPLACE), (28.2, 49.5, UPRIGHT_STONES)],
    "nef": [(9.8, 17.5, ring((-21.9, 31.1, 3.5), 0.5, 1.2, "u"))],
    "absidioles_sud": [(15.1, 25.8, ring((21.7, 21.8, 5.35), 0.55, 0.5, "u")), (63.6, 69.6, ring((12.58, 22.65, 0.95), 1.15, 1.2))],
    "cote_est": [(57.6, 62, ring((24.3, v, 0.2), 0.65, 1.25)) for v in (6.6, 9.5, 12.85)],
}

# The flight, second by second of the first place: where the drone is, then what it looks at.
FLIGHT = [
    (0, (66, -66, 44)), (9, (50, -46, 33)), (22, (54, -4, 29)), (34, (32, 50, 30)), (46, (-6, 66, 31)),
    (57, (-36, 46, 38)), (67, (-42, 14, 43)), (78, (-54, -16, 24)), (90, (-41, -20.5, 5))]
FLIGHT_LOOKS = [
    (0, (0, 4, 0)), (13, (0, 6, 0)), (24, (2, 10, 0)), (33, (-4, 12, -1)), (39, (4, -30, 0)), (44, (12, -34, 0)), (49, (2, 6, 0)),
    (64, (0, 10, 0)), (76, (-8, 8, 0)), (90, (-24, -3, 0.5))]


def phrase_times(places):
    """When each sentence starts, in seconds from the beginning of its place."""
    kept = PIPELINE / "voice_times.json"
    if not voice.RAW.exists():
        return json.loads(kept.read_text())
    texts, times = json.loads((PIPELINE / "narration.json").read_text()), {}
    for place in places:
        name, room = place["id"], place["to"] - place["from"]
        text = voice.BREAK.join(texts[name])
        starts, moment = voice.timing(name, text), voice.clock(name, text, room)
        times[name] = [[round(moment(starts[found.start(1)]), 1), found.group(1)]
                       for found in re.finditer(r"\s*([^.!?;:\n]+[.!?;:]*)", text) if found.group(1).strip()]
    kept.write_text(json.dumps(times, ensure_ascii=False, indent=0))
    return times


def calm(values, most, blur):
    """No faster than this either way, then rounded off."""
    values = values.copy()
    for order in (range(1, len(values)), range(len(values) - 2, -1, -1)):
        for i in order:
            before = values[i - order.step]
            values[i] = np.clip(values[i], before - most, before + most)
    return gaussian_filter1d(values, blur / STEP, mode="nearest")


def aim(keys, places, times):
    keys = np.array(keys, float)
    seconds = np.arange(0, len(keys) - 1 + STEP / 2, STEP)
    planned = np.array([np.interp(seconds, np.arange(len(keys)), column) for column in keys.T]).T
    clock = seconds.copy()
    for place in places:
        if place["id"] in PACES:
            now, planned_at = (place["from"] + np.array(column) for column in zip(*PACES[place["id"]]))
            inside = (seconds >= place["from"]) & (seconds <= place["to"])
            clock[inside] = np.interp(seconds[inside], [place["from"], *now, place["to"]], [place["from"], *planned_at, place["to"]])
    clock = gaussian_filter1d(clock, 1.2 / STEP, mode="nearest")
    where = np.array([np.interp(clock, seconds, planned[:, i]) for i in range(3)]).T
    yaw, pitch = planned[:, 3].copy(), planned[:, 4].copy()
    held = np.zeros(len(seconds), bool)
    for place in places:
        cues = CUES.get(place["id"], [])
        dates = []
        for words, target in cues:
            found = [t for t, text in times[place["id"]] if text.startswith(words)]
            if len(found) != 1:
                raise SystemExit(f"{place['id']}: {len(found)} sentences start with {words!r}")
            dates.append(max(place["from"] + found[0] - EARLY, place["from"]))
        for (_, target), begin, end in zip(cues, dates, [*dates[1:], place["to"]]):
            if target is None:
                continue
            now = (seconds >= begin) & (seconds <= end)
            held |= now
            if len(target) == 2:
                yaw[now], pitch[now] = target
            else:
                away = np.array(target) - where[now]
                yaw[now] = np.arctan2(away[:, 1], away[:, 0])
                pitch[now] = np.arctan2(away[:, 2], np.hypot(away[:, 0], away[:, 1]))
            yaw[now] += DRIFT * np.sin((seconds[now] - begin) * 2 * np.pi / DRIFT_TIME)
    if held.any():
        yaw = calm(np.unwrap(yaw), MAX_TURN, 0.8)
        pitch = calm(np.clip(pitch, -0.6, 0.8), MAX_TILT, 0.8)
    return np.column_stack([where, yaw, pitch])[::round(1 / STEP)]


def facing(spot, look):
    """One key per second, from where the camera is and what it looks at."""
    away = look - spot
    return np.column_stack([spot, np.unwrap(np.arctan2(away[:, 1], away[:, 0])), np.arctan2(away[:, 2], np.hypot(away[:, 0], away[:, 1]))])


def views(place, times):
    """The other views of a place: from which second of it, and one key per second like the walk."""
    length = place["to"] - place["from"]
    cues = []
    for words, *shot in VIEWS.get(place["id"], []):
        words, late = words if isinstance(words, tuple) else (words, 0)
        cues.append((late + next(t for t, text in times[place["id"]] if text.startswith(words)), shot))
    shown = []
    for (begin, shot), end in zip(cues, [*(t for t, _ in cues[1:]), length]):
        church = {"church": shot[0]} if shot[0] in REBUILT else {}
        shot = shot[1:] if church else shot
        if shot[:1] == [SLOW]:
            church["slow"] = True
            shot = shot[1:]
        if shot in ([], [None]):
            shown.append({"from": round(begin - CUT_EARLY, 2), **church})
            continue
        begin, end = begin - CUT_EARLY, end - CUT_EARLY
        if isinstance(shot[0], list):
            clock, spots, looks = zip(*shot[0])
            now = np.minimum(np.arange(int(np.ceil(end - begin)) + 2), clock[-1])
            path = PchipInterpolator(clock, np.column_stack([spots, looks]))(now)
            shown.append({"from": round(begin, 2), "keys": np.round(facing(path[:, :3], path[:, 3:]), 3).tolist(), **church})
            continue
        hold = shot[4] if len(shot) > 4 else 0
        start, stop, look, last = map(np.array, shot[:4])
        share = (np.arange(int(np.ceil(end - begin)) + 2) / (end - begin - hold))[:, None]
        share = np.minimum(share, 1) if hold else share
        spot, away = start + (stop - start) * share, look + (last - look) * share
        shown.append({"from": round(begin, 2), "keys": np.round(facing(spot, away), 3).tolist(), **church})
    return shown


def shorten(places, chains):
    """Leaves a place soon after its last word, where the tour goes on elsewhere rather than on foot."""
    for place, following in zip(places, [*places[1:], None]):
        name, room = place["id"], place["to"] - place["from"]
        if following and following["chain"] == place["chain"]:
            continue
        shorter = int(np.ceil(voice.length(voice.OUT / f"{name}.mp3") + LAST_LOOK))
        if shorter < room:
            place["to"] = place["from"] + shorter
            chains[place["chain"]] = chains[place["chain"]][:place["to"] + 1]
            print(f"{name}: {room} s cut down to {shorter}")


def flight(length):
    now = np.arange(length + 1)
    spot, look = (CubicSpline([t for t, _ in points], [at for _, at in points])(now) for points in (FLIGHT, FLIGHT_LOOKS))
    look = gaussian_filter1d(look, 1.5, axis=0, mode="nearest")
    away = look - spot
    return np.column_stack([spot, np.unwrap(np.arctan2(away[:, 1], away[:, 0])), np.arctan2(away[:, 2], np.hypot(away[:, 0], away[:, 1]))])


def main():
    plan = json.loads((PIPELINE / "tour_plan.json").read_text())
    times = phrase_times(plan["places"])
    chains = [aim(keys, [p for p in plan["places"] if p["chain"] == number], times) for number, keys in enumerate(plan["chains"])]
    # The first place is flown over, at its own pace.
    shorten(plan["places"][1:], chains)
    # The walk around the abbey stays, for the headset: nobody should be flown about with their eyes covered.
    first = plan["places"][0]
    first["ground"] = first["chain"]
    first["chain"] = len(chains)
    chains.append(flight(first["to"] - first["from"]))
    for number, keys in enumerate(chains):
        pace = np.linalg.norm(np.diff(keys[:, :3], axis=0), axis=1).max()
        print(f"chain {number}: {len(keys)} s, at most {pace:.1f} m/s, {np.degrees(np.abs(np.diff(keys[:, 3])).max()):.0f}°/s")
    for place in plan["places"]:
        if place["id"] in VIEWS:
            place["views"] = views(place, times)
        for key, kept in (("losses", LOSSES), ("blows", BLOWS), ("names", NAMES), ("marks", MARKS)):
            if place["id"] in kept:
                place[key] = kept[place["id"]]
    plan["places"] = [place for place in plan["places"] if place["id"] not in LEFT_OUT]
    out = {"chains": [np.round(keys, 3).tolist() for keys in chains], "places": plan["places"]}
    (voice.ROOT / "app" / "src" / "tour.json").write_text(json.dumps(out, separators=(",", ":")))


if __name__ == "__main__":
    main()
