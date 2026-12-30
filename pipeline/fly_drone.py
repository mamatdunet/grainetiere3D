"""Fly a racing drone through the abbey: a first lap as it stands today, a second one through what has been rebuilt.

The coloured model (the one the page shows) is turned into a grid of obstacles, once for each state. For each lap, ROUTES
names the places to go through; the shortest free way between them is found, then bent into a smooth flight that keeps
off the walls, and flown as fast as its turns and the room around it allow. The drone leans into its turns.
Both laps start and end at the same spot, so that the second follows the first without a cut.
Reads app/src/color, writes app/src/drone.json: python pipeline/fly_drone.py [folder for the opened model] [the lap to fly again, the other being kept]
"""
import heapq
import json
import math
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import binary_opening, distance_transform_edt, gaussian_filter1d, label, map_coordinates
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
COLOR = ROOT / "app" / "src" / "color"
COS, SIN = 0.94552, 0.32556      # the abbey's own axes: u to the east, v to the north
STEP = 0.2                       # metres, side of a cell
LOW, CELLS = np.array([-60.0, -64.0, -4.0]), np.array([610, 680, 180])
SPACING = 0.4                    # metres between two points of the way
ROOM = 1.3                       # metres: what is kept from the walls where there is space
ABBEY, OVER_SHARE = (2, 14, 2), 0.85    # what is looked at from high up, and how much
STRAIGHT = 20                    # points flown straight on at both ends of a lap
TIGHT = 0.3                      # metres: never less
SEARCHED = 400_000               # cells looked at before giving up on a way
HOLD = 3                       # how much the way keeps to its stops
SPIN = 2.1                       # radians per second: no faster turn, the eye would not follow
LEAN, MOST_LEAN = 0.3, 0.16       # share of a real drone's lean kept, and radians: more makes one seasick
RATE = 10                        # positions per second in the file
GRAVITY = 9.81

HOME, HEADING, HOME_SPEED = (-40, -42, 22), (0.44, 0.88, -0.12), 7.0    # facing the abbey: it rises there between the laps
# In metres along the abbey's axes. First down between the big trees and the west wall. The church is entered by its front. From the transept, one leaps over the wall that is
# left into the garth today; rebuilt, a door leads down to the galleries.
CHURCH_IN = [HOME, (-28, -16, 14), (-25.4, 0, 4), (-25.2, 12, 2.4), (-26.5, 22, 3), (-32, 30, 4.5), (-33.5, 34.5, 3.2), (-29, 35.8, 1.8), (-23.4, 35.8, 1.2)]
ROUTES = {
    # The chapter house, in and out by its door since its windows are glazed, and the passage to the fields, over the roofs, the west gallery, the shop, and the top of the
    # abbot's tower, in and out by its only open window.
    "today": [*CHURCH_IN, (-6, 35.8, 1.6), (12, 35.8, 2.5), (22.5, 35.8, 3.5), (18, 27, 5), (11.6, 25, 9), (3, 21, 2),
              (3, 11, -0.3), (9.5, 9, -0.3), (13.4, 9, -0.2), (15, 12.2, 0), (18, 12.6, 0), (21.2, 10.4, 0), (21.2, 7, 0),
              (18, 5.9, 0), (15, 6.2, 0), (13.4, 8.9, -0.2), (9.8, 8.4, -0.3), (10, 4.4, -0.4), (13.6, 2.1, -0.4),
              (18.7, 2.1, -0.3), (22.4, 2.2, -0.2), (24.6, 2.0, 0), (26.6, 2.3, 0.9), (35, 7, 6), (27, 17, 12), (10, 20, 10), (-8, 19, 1.5),
              (-19.4, 20, -0.4), (-19.4, 9, -0.4), (-19.2, 1, -0.4), (-16.6, -2.4, -0.6), (-15.8, -4.4, -0.7), (-15.8, -5.8, -0.6),
              (-15.6, -8.5, 0.9), (-15.6, -11, 1.5), (-17.2, -12, 1.6), (-18.3, -10, 1.4), (-17.2, -7.8, 0.6), (-15.8, -5.8, -0.6),
              (-15.8, -4.4, -0.7), (-14.5, -1, 0.5), (-8, 0, 6), (-6, -10, 12), (-13, -26, 11), (-22, -31, 8), (-26.9, -25.7, 7),
              (-29.2, -20.1, 6.9), (-30.2, -17.8, 6.9), (-31.4, -14.6, 6.8), (-33.2, -15.4, 6.8), (-32.6, -17.4, 6.8),
              (-30.4, -17.4, 6.9), (-29.2, -20.1, 6.9), (-26.9, -25.7, 7), (-20, -42, 14), (-24, -61, 23), HOME],
    # Along the front of the west range, the church, slowly around the censer hung before the altar, along the four
    # apsidal chapels, the chapter house, the monks' warmed room and its fireplace, the refectory, the old kitchen and the other rooms of
    # the west range, the north gallery by the corner, back through the church; then around it, and into the bell chamber by its
    # east window, around the bell, and out over the cloister.
    "rebuilt": [HOME, (-41, -22, 11), (-39, -4, 3.5), (-37.8, 10, 1.8), (-36.5, 24, 2.4), (-33.5, 33.5, 2.8), (-29, 35.8, 1.8), (-23.4, 35.8, 1.2), (-6, 35.8, 5), (10, 35.8, 5.5),
                (18, 36.6, 4.4), (22.6, 38, 3.7), (26, 38.6, 3.5), (29, 37.3, 3.4), (29.8, 35.6, 3.4), (28.8, 33.7, 3.4), (25.6, 32.8, 3.5), (21.6, 34.2, 3.6),
                (17.2, 39.5, 3.4), (15.2, 44, 2.8), (15.6, 47.6, 2.5), (18, 47.9, 2.3), (18.4, 43.2, 2.3), (17.6, 39.6, 3), (17.4, 35.6, 3.3), (16.8, 31.4, 3), (15.4, 28.6, 2.6), (17.6, 27.9, 2.3), (17.8, 23.6, 2.2),
                (15.6, 23, 1.9), (13.9, 25.4, 1.2), (11.9, 27.8, 0.8), (9.7, 20, -0.6),
                (9.5, 11, -0.3), (11, 9, -0.2), (13.4, 9, -0.2), (15, 12.2, 0), (18, 12.6, 0), (21.2, 10.4, 0), (21.2, 7, 0), (18, 5.9, 0), (15, 6.2, 0), (13.4, 8.9, -0.2), (11, 8.6, -0.3), (9.9, 5, -0.6),
                (9.3, -2, -0.7), (9.2, -3.9, -0.75), (8.4, -5.6, -0.6), (7.4, -8, -0.3), (8.2, -10.6, -0.3), (10.6, -10.3, -0.4), (10.7, -7.6, -0.5), (10.2, -5.4, -0.65), (9.2, -3.9, -0.75), (8, -2.2, -0.65),
                (4, -2, -0.6), (-14, -2, -0.6), (-16.3, -4.9, -1.3), (-14, -9.5, 0.5), (-2, -9.5, 2),
                (1, -7.8, 2), (-13, -8.5, 0), (-16.3, -4.9, -1.3), (-18.4, -2.6, -0.8), (-21.5, -2.5, -0.85), (-24.6, -2.7, -0.8), (-26.2, -3.8, -0.9), (-26.2, -5.3, -0.95),
                (-25.2, -6.9, -0.2), (-23.2, -8.2, 0), (-22.6, -10.2, 0.1), (-23.6, -12.3, 0.2), (-26, -12.2, 0.2), (-27.4, -10, 0.1), (-27, -7.4, -0.2), (-26.2, -5.3, -0.95), (-26.2, -3, -0.85), (-26.2, -0.4, -0.9),
                (-26.6, 1.8, -0.3), (-27.4, 4.4, 0), (-25.6, 6, 0), (-24.2, 3.4, -0.1), (-25.8, 0.8, -0.5), (-26.2, -0.4, -0.9), (-25, -2.3, -0.8), (-21.5, -2.5, -0.85), (-19.2, -0.5, -0.6),
                (-19.4, 9, -0.5), (-19.9, 18.6, -0.6), (-21.8, 20.5, -0.75), (-23.6, 20.2, -0.5), (-24.4, 16, -0.2), (-26.4, 12.6, -0.1), (-28.3, 16, -0.2), (-28, 22, -0.2), (-25.2, 22.8, -0.3), (-23.6, 20.8, -0.5), (-21.8, 20.5, -0.75), (-19.8, 22.4, -0.6),
                (-18.6, 26, -0.6), (-15.6, 27.4, -0.5), (-6.2, 27.2, -0.5), (4, 27.2, -0.4), (11.9, 27.8, 0.8), (16.5, 32, 3), (10, 35.8, 4.5), (-8, 35.8, 3.5), (-23.4, 35.8, 1.2),
                (-30, 37, 2.5), (-34, 48, 11), (-16, 62, 20), (14, 64, 25), (40, 52, 26.5), (43, 38, 25), (30, 35.7, 23.2), (22.4, 35.6, 22.8), (20, 34.8, 22.75),
                (18.4, 33, 22.8), (16.4, 32.6, 22.8), (14, 32.8, 22.65), (12.6, 31.4, 22.5), (4, 20, 17), (-3, 0, 15.5), (-12, -34, 19),
                (-24, -61, 23), HOME],
}
# Real openings that the grid is too coarse for, or that the survey left half closed: from, to, and half the width cleared.
OPENINGS = {
    # The east door of the passage, the door of the shop, the window of the tower.
    "today": [((23.9, 2.0, -0.1), (25.6, 2.3, 0.3), 0.4), ((-15.8, -4.0, -0.7), (-15.8, -6.4, -0.6), 0.6),
              ((-28.7, -21.4, 6.9), (-30.0, -18.3, 6.9), 0.5)],
    # Two windows of the bell chamber; the doors of the west range: to the cloister, to the guest house, of the store-room.
    "rebuilt": [((20.3, 35.6, 22.8), (22.6, 35.6, 22.8), 0.35), ((14.3, 33.1, 22.65), (12.7, 31.5, 22.6), 0.35),
                ((-22.6, -2.5, -0.9), (-20.2, -2.5, -0.9), 0.45), ((-26.2, -1, -0.9), (-26.2, 0.2, -0.9), 0.4), ((-23, 20.5, -0.8), (-20.8, 20.5, -0.8), 0.45),
                ((-26.2, -4.6, -1), (-26.2, -6, -1), 0.35), ((9.2, -2.8, -0.75), (9.2, -4.8, -0.75), 0.45), ((11.6, 9, -0.2), (13.6, 9, -0.2), 0.5)],
}
# What the screen says there: from, to. Where two overlap, the first one is told. Nothing outside, nor high above.
NAMES = {
    "today": [("La galerie ouest", (-21.6, -1.8, -3), (-16.9, 22.6, 2)), ("La boutique", (-20, -14.5, -3), (-13, -5, 4)),
              ("Le dernier étage de la tour de l’abbé", (-35.5, -20.4, 5), (-26.5, -11.5, 8)), ("La salle capitulaire", (12.2, 4, -3), (24, 15, 3)),
              ("Le passage aux champs", (12.2, 0.2, -3), (24.8, 3.8, 2)), ("Le chœur de l’église", (20.5, 31, -1), (32, 41, 9)),
              ("Le transept de l’église", (12.2, 20.5, -1), (20.5, 50.5, 9)), ("La nef de l’église", (-23.4, 31, -1), (12.2, 41, 9)),
              ("Le cloître", (-16.9, -0.4, -3), (12.2, 25.6, 4))],
    "rebuilt": [("La chambre des cloches, au sommet du clocher", (11.8, 30.6, 20.4), (21.8, 40.6, 25.5)), ("L’hôtellerie de l’aile ouest", (-30, -0.4, -3), (-22, 8.6, 1.5)),
                ("Le cellier de l’aile ouest", (-31, 9, -3), (-22.2, 28.5, 1.5)), ("L’entrée de l’abbaye", (-31, -5.2, -3), (-21, -0.4, 1.5)), ("L’ancienne cuisine", (-29.6, -13.8, -3), (-21.2, -5.2, 1.6)),
                ("La galerie ouest", (-21.6, -1.8, -3), (-16.9, 25.6, 2)), ("Le grand réfectoire", (-17.5, -15, -3), (5, -5.2, 9)), ("La salle commune et sa cheminée", (5, -13, -3), (13.4, -4, 1.6)),
                ("La salle capitulaire", (12.2, 4, -3), (24, 15, 3)), ("La galerie nord", (-21, 25.6, -3), (8.4, 29.2, 2)), ("La galerie sud", (-15.5, -4.5, -3), (8, -0.4, 2)),
                ("La galerie est", (8, -4.5, -3), (12.4, 25.6, 2)), ("Le chœur de l’église", (20.5, 31, -1), (32, 41, 9)), ("Le transept nord et ses absidioles", (12.6, 40.5, 0), (20.9, 50.4, 6)),
                ("La croisée du transept", (12.2, 30.8, -1), (20.5, 40.5, 9)), ("Le transept sud et ses absidioles", (11, 20.8, -1), (20.9, 30.8, 9)),
                ("La nef de l’église", (-22.6, 31, -1), (12.2, 41, 12)), ("Le jardin du cloître", (-16.9, -0.4, -3), (8, 25.6, 4))],
}
# Slower in the rooms, to have the time to look around: from, to, metres per second.
CALM = {
    "today": [((-20, -14.5, -3), (-13, -5, 4), 2.3), ((-35, -20, 5), (-27, -12, 8), 2.3)],
    # The choir, the apsidal chapels, the bell chamber; the chapter house, the warmed room; the kitchen, the guest house, the store-room.
    "rebuilt": [((20.8, 31, 1), (32, 40.4, 9), 1.5), ((12.6, 21, 1.5), (20.9, 50.4, 6), 1.5), ((11.8, 30.6, 20.4), (21.8, 40.6, 25.5), 0.9), ((13, 4, -3), (24, 15, 3), 2.0), ((5, -13, -3), (13.4, -4.2, 1.6), 1.4),
                ((-29.6, -13.8, -3), (-21.2, -5.2, 1.6), 1.5), ((-30, -0.4, -3), (-22, 8.6, 1.5), 2.3), ((-31, 9, -3), (-22.2, 28.5, 1.5), 2.3)],
}
CALM_SPIN = 1.3
# What the camera keeps to while the drone goes round it: from, to, and the spot, or a direction for the chapels, all to the east.
LOOKS = {
    "today": [],
    "rebuilt": [((20.6, 31, 2), (32, 40.4, 6), (25.0, 35.6, 3.1), None), ((12.6, 34.8, 0), (20.6, 50.4, 6), None, (1, 0, -0.12)), ((14.4, 22.8, 1.95), (20.9, 34.8, 6), None, (1, 0, -0.12)),
                ((5, -13, -3), (12, -5.2, 1.6), (12.8, -7.4, -1.1), None), ((-29.6, -13.8, -3), (-21.2, -6.4, 1.6), (-24.4, -10.8, -0.9), None),
                ((15.9, 32, 20.4), (27, 40, 25.5), (16.8, 35.6, 22.95), None)],
}
LOOK_TIME = 0.9                  # seconds: how gently it turns to it, and back
# The bell rings while the drone is there: from, to.
BELL = ((11, 27, 20), (36, 42, 27))
# Almost still at the window of the bell chamber: from, to, and the speed.
STILL, STILL_SPEED = ((13.5, 32.3, 21), (14.35, 33.15, 24)), 0.42
# There the camera looks where the drone goes, although it is high up: from the east into the bell chamber, then away
# over the garth: turning back towards the abbey would make one dizzy: from, to.
AHEAD = [((14.9, 30.6, 20), (42, 41, 27)), ((-20, -70, 8), (34, 31.8, 27))]
# The shop has a model of its own, shown alone (see color.js): when the flight is in it, below its ceiling.
SHOP = {"place": "boutique", "low": (-20, -14.5, -3), "high": (-13, -5.0, 4)}


def along(points):
    x, y, z = points.T
    return np.column_stack([x * COS - y * SIN, x * SIN + y * COS, z])


def back(points):
    u, v, z = points.T
    return np.column_stack([u * COS + v * SIN, -u * SIN + v * COS, z])


class Model:
    """Everything solid, as points no further apart than a cell."""

    def __init__(self, folder):
        self.folder = folder
        plan = json.loads((folder / "scene.json").read_text())
        self.low, self.span = np.array(plan["LO"]), np.array(plan["SP"])
        self.parts = [part["n"] for part in plan["parts"] if part["n"] != "far"]
        grids = np.fromfile(folder / "church.grids", np.uint8)
        cells = 630 * 700
        self.mask = grids[cells:3 * cells].reshape(700, 630, 2) / 255

    def shop(self):
        """Already along the abbey's axes."""
        plan = json.loads((self.folder / "boutique.json").read_text())
        words = np.fromfile(self.folder / "boutique.v", np.uint16).reshape(-1, 6)[:, :3]
        yield from self.cover(plan["lo"] + words / 65535 * plan["sp"], "boutique", np.zeros(len(words)))

    def surface(self, name):
        """The points of a part, and their material."""
        words = np.fromfile(self.folder / f"{name}.v", np.uint16).reshape(-1, 8)
        yield from self.cover(along(self.low + words[:, :3] / 65535 * self.span), name, words[:, 4] >> 8)

    def cover(self, vertices, name, material):
        faces = np.fromfile(self.folder / f"{name}.i", np.uint32).reshape(-1, 3)
        corners, material = vertices[faces], material[faces[:, 0]]
        longest = np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).max(1)
        pieces = np.clip(np.ceil(longest / (0.75 * STEP)), 1, 200).astype(int)
        for n in np.unique(pieces):
            a, b, c = corners[pieces == n].transpose(1, 0, 2)
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    yield a + (b - a) * (i / n) + (c - a) * (j / n), material[pieces == n]

    def leaves(self):
        words = np.fromfile(self.folder / "leaves", np.uint8).reshape(-1, 20)[:, :6].copy().view(np.uint16)
        return along(self.low + words / 65535 * self.span)

    def ground(self):
        cells = np.fromfile(COLOR / "ground.bin", np.uint8)[:500 * 475 * 9].reshape(-1, 9)
        height = cells[:, :2].copy().view(np.uint16)[:, 0] / 65535 * 16 - 8
        j, i = np.divmod(np.arange(len(cells)), 500)
        points = np.column_stack([-49.9 + i * 0.2, -39.9 + j * 0.2, height])
        return np.concatenate([along(points + [dx, dy, 0]) for dx in (0, 0.1) for dy in (0, 0.1)])

    def gone(self, points, material=5):
        """What the rebuilt parts hide of today's abbey: as in color-shaders.js, all parts standing."""
        u, v, z = points.T
        i, j = np.floor((u + 27.5) / 0.1).astype(int), np.floor((v + 16.5) / 0.1).astype(int)
        on = (i >= 0) & (j >= 0) & (i < 630) & (j < 700) & (z > -3)
        mask = np.zeros((len(points), 2))
        mask[on] = self.mask[j[on], i[on]]
        rubble = (z > 1.5) & (u > -21.4) & (u < 4.3) & (v > -20) & (v < -15)
        lean = 0.0235 * v
        east = np.where(v > 28.4, -24.8, np.where(v > -2.4, -22.09 - lean, -21.39 - lean))
        west = np.where((v > -6) & (v < 0), -32.4, -30.86 - lean)
        range_ = (z > -2.6) & (v > -15) & (v < 29.35) & (u < east) & (u > west) & (np.hypot(u + 31.4, v + 16.5) > np.where(z > 7.2, 6.6, 4.95)) & ~((u < -28.6) & (v < -10.7))
        # The monks' room was drawn anew: what the laser saw in it goes (creuxAncien, in salles.json).
        room = (np.abs(u - 9.25 + 0.03 * (v + 8.5)) < 4.3) & (np.abs(v + 8.5 - 0.025 * (u - 9.25)) < 4.45) & (np.abs(z + 0.33) < 1.94)
        # Walls keep to where the floor alone is redone; plants and grounds do not.
        return room | (mask[:, 0] > np.where(material == 5, 0.75, 0.24)) | ((mask[:, 1] > 0.5) & (material > 3)) | rubble | range_ | self.corner(u, v, z) | self.roofs(u, v, z) | self.heights(u, v, z)

    @staticmethod
    def corner(u, v, z):
        """Where the kitchen built between the west and the north galleries stands."""
        inside = (v > 22.95) & (v < 29.9) & (u > -21.47) & (u < -14.4) & (z > -2.6)
        roof = (z > 3.9) & (v > 22.33) & (v < 31.5) & (u > -23.4) & (u < -14)
        stub = (v > 22.3) & (v < 29.9) & (u > -15.9) & (u < -14.4) & (z > -1.75)
        foot = (v > 25) & (v < 31.2) & (u > -21.4) & (u < 11.3) & (z > -2.6)
        return inside | roof | stub | foot

    @staticmethod
    def roofs(u, v, z):
        """Today's lower roof over the monks' room, and the slope it meets."""
        own = (z > np.where((v < -13.87) & (u < 12.1), 4.5, 4.85)) & (u > 3) & (u < 13.1) & (v > -15) & (v < -2.6)
        slope = (u >= 13.1) & (u < 17.66) & ((v > -13.6) | (u < 15.4)) & (v > -14.8) & (v < -2.65) & (z > 0.4178 * u + 0.029 * v - 0.4) & (z < 7.75)
        return own | slope

    @staticmethod
    def heights(u, v, z):
        """Today's roofs under those of the two towers and of the higher east range."""
        round_ = np.hypot(u + 31.4, v + 16.5)
        west = (round_ < 6.4) & (z > np.where(round_ > 4.3, 7.3, 8.2))
        east = (z > 4.35) & ((u > 22.4) | (v < -13.1)) & (np.hypot(u - 25.6, v + 13.3) < 5)
        slopes = np.minimum(0.4178 * u + 0.029 * v + 0.2424, 7.97 - 0.44 * (u - 18.3)) - 0.35
        eaves = (z > 4.4) & (v > -3.95) & (((u > -21.4) & (u < 12.5) & (v < -1.5)) | ((u > 9.5) & (u < 13) & (v < 20.4)))
        gable = (z > 4.72) & (u > 12) & (u < 15.4) & (v > -15) & (v < -13.5)
        return west | east | eaves | gable | ((u > 10.9) & (u < 26.4) & (v > -15) & (v < 20.4) & (z > np.maximum(4.4, slopes)))

    def solids(self):
        grids = {name: np.zeros(CELLS, bool) for name in ROUTES}

        def put(name, points):
            cell = np.floor((points - LOW) / STEP).astype(int)
            grids[name][tuple(cell[((cell >= 0) & (cell < CELLS)).all(1)].T)] = True

        def both(points, material=5):
            put("today", points)
            put("rebuilt", points[~self.gone(points, material)])
        for part in self.parts:
            for points, material in self.surface(part):
                both(points, material)
        leaves = self.leaves()
        put("today", leaves)
        # The big trees that hide the west range grow further when it stands (recule, in color-shaders.js).
        u, v, z = leaves.T
        leaves[(u < np.where(z > 2, -25.5, -27.2)) & (u > -58) & (v > np.where(u < -39, -22, np.where(u < -36.5, -13, -7))) & (v < 37), 0] -= 38
        before = (u > -25) & (u < 6) & (v < -20) & (v > -50) & (z > 1)
        leaves = leaves[~before]
        put("rebuilt", leaves[~self.gone(leaves)])
        both(self.ground())
        for points, _ in self.surface("church"):
            put("rebuilt", points)
        for points, _ in self.shop():
            put("today", points)
        for name, grid in grids.items():
            for start, end, half in OPENINGS[name]:
                for spot in np.linspace(start, end, 30):
                    a, b = (np.floor((spot + side - LOW) / STEP).astype(int) for side in (-half, half))
                    grid[a[0]:b[0] + 1, a[1]:b[1] + 1, a[2]:b[2] + 1] = False
        return grids


class Space:
    def __init__(self, solid):
        # From the side of a cell rather than its middle.
        self.free = (distance_transform_edt(~solid) * STEP - STEP / 2).astype(np.float32)

    def cell(self, point):
        return tuple(np.floor((np.array(point) - LOW) / STEP).astype(int))

    def around(self, points, slope=False):
        """The room left around points, in metres, and which way it grows."""
        at = ((points - LOW) / STEP - 0.5).T
        look = lambda shift: map_coordinates(self.free, at + np.reshape(shift, (3, 1)), order=1, mode="nearest")
        room = look((0, 0, 0))
        if not slope:
            return room
        unit = np.eye(3) * 0.5
        return room, np.column_stack([(look(e) - look(-e)) / STEP for e in unit])

    def way(self, start, end):
        """Straight on in the open, otherwise the shortest free way that would rather keep off the walls (A*)."""
        line = np.linspace(start, end, int(np.linalg.norm(np.subtract(end, start)) / STEP) + 2)
        if self.around(line).min() > 0.7:
            return line
        start, end = self.cell(start), self.cell(end)
        steps = [(i, j, k, (i * i + j * j + k * k) ** 0.5) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if i or j or k]
        best, before, done = {start: 0.0}, {}, set()
        queue = [(0.0, start)]
        while queue:
            _, here = heapq.heappop(queue)
            if here == end:
                way = [here]
                while way[-1] in before:
                    way.append(before[way[-1]])
                return LOW + (np.array(way[::-1]) + 0.5) * STEP
            if here in done:
                continue
            done.add(here)
            if len(done) > SEARCHED:
                break
            for i, j, k, length in steps:
                there = (here[0] + i, here[1] + j, here[2] + k)
                if there in done or min(there) < 0 or any(a >= b for a, b in zip(there, CELLS)):
                    continue
                room = float(self.free[there])
                if room < TIGHT and there != end:
                    continue
                cost = best[here] + length * (1 + 1.2 * max(0.0, 1 - room / ROOM))
                if cost < best.get(there, 1e9):
                    best[there], before[there] = cost, here
                    away = math.dist(there, end)
                    heapq.heappush(queue, (cost + 1.3 * away, there))
        raise SystemExit(f"no way from {np.round(LOW + np.array(start) * STEP, 1)} to {np.round(LOW + np.array(end) * STEP, 1)}")


def evenly(points, spacing=SPACING):
    gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    kept = np.concatenate([[True], np.diff(gone) > 1e-6])
    count = int(round(gone[-1] / spacing)) + 1
    return np.column_stack([np.interp(np.linspace(0, gone[-1], count), gone[kept], column) for column in points[kept].T])


def bend(space, points, stops, shares):
    """Rounds the way off, as far as the walls allow."""
    straight = SPACING * np.array(HEADING) / np.linalg.norm(HEADING) * np.arange(STRAIGHT)[:, None]
    fixed = np.r_[0:STRAIGHT, len(points) - STRAIGHT:len(points)]
    ends = np.concatenate([HOME + straight, HOME - straight[::-1]])
    points = points.copy()
    points[fixed] = ends
    ranks = [round(share * (len(points) - 1)) for share in shares]

    def cost(flat):
        p = flat.reshape(-1, 3)
        slope = np.zeros_like(p)
        total = 0.0
        for order, weight in ((2, 60.0), (3, 60.0)):
            d = np.diff(p, order, axis=0)
            total += weight * (d ** 2).sum()
            back_ = 2 * weight * d
            for _ in range(order):
                back_ = -np.diff(np.pad(back_, ((1, 1), (0, 0))), axis=0)
            slope += back_
        # Even steps, or the way would pile up in the open.
        d = np.diff(p, axis=0)
        length = np.linalg.norm(d, axis=1)
        over = length - SPACING
        total += 4 * (over ** 2).sum()
        push = (8 * over / np.maximum(length, 1e-6))[:, None] * d
        slope[1:] += push
        slope[:-1] -= push
        room, grows = space.around(p, slope=True)
        for wanted, weight in ((ROOM, 0.35), (TIGHT + 0.12, 120.0)):
            lack = np.maximum(wanted - room, 0)
            total += weight * (lack ** 2).sum()
            slope -= (2 * weight * lack)[:, None] * grows
        for rank, stop in zip(ranks, stops):
            total += HOLD * ((p[rank] - stop) ** 2).sum()
            slope[rank] += 2 * HOLD * (p[rank] - stop)
        slope[fixed] = 0
        return total, slope.ravel()

    found = minimize(cost, points.ravel(), jac=True, method="L-BFGS-B", options={"maxiter": 3000, "maxfun": 4000, "maxcor": 30})
    p = found.x.reshape(-1, 3)
    p[fixed] = ends
    return p


def fly(space, name):
    stops = [np.array(stop, float) for stop in ROUTES[name]]
    legs = [space.way(a, b) for a, b in zip(stops, stops[1:])]
    lengths = np.cumsum([np.linalg.norm(np.diff(leg, axis=0), axis=1).sum() for leg in legs])
    # How far along the way each stop is: some are passed twice.
    shares = lengths[:-1] / lengths[-1]
    way = evenly(np.concatenate([leg[min(k, 1):] for k, leg in enumerate(legs)]))
    # A first rounding of the stairs left by the grid, then twice over as the length changes.
    for _ in range(3):
        bent = bend(space, way, stops[1:-1], shares)
        gone = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(bent, axis=0), axis=1))])
        shares = np.interp(shares, np.linspace(0, 1, len(gone)), gone / gone[-1])
        way = evenly(bent)
    return way


def pace(space, way, name):
    """How fast at each point: by the room around, the turns, and what a drone can do in between."""
    fine = CubicSpline(np.arange(len(way)) * SPACING, way)
    at = np.arange(0, (len(way) - 1) * SPACING, 0.1)
    spot, first, second = fine(at), fine(at, 1), fine(at, 2)
    size = np.linalg.norm(first, axis=1)
    turn = np.linalg.norm(np.cross(first, second), axis=1) / size ** 3
    room = space.around(spot)
    turn = np.maximum(turn, 1e-4)
    speed = np.minimum.reduce([np.interp(room, [0.3, 0.8, 2, 6, 14], [3.6, 5, 7.5, 12, 15]), np.sqrt(6.5 / turn), SPIN / turn])
    for low, high, slow in CALM[name]:
        calm = ((spot > low) & (spot < high)).all(1)
        speed[calm] = np.minimum.reduce([speed[calm], np.full(calm.sum(), slow), CALM_SPIN / turn[calm]])
    speed[0] = speed[-1] = HOME_SPEED
    for order in (range(1, len(speed)), range(len(speed) - 2, -1, -1)):
        for i in order:
            speed[i] = min(speed[i], np.sqrt(speed[i - order.step] ** 2 + 2 * 5.0 * 0.1))
    speed = gaussian_filter1d(speed, 15, mode="nearest")
    still = ((spot > STILL[0]) & (spot < STILL[1])).all(1)
    if still.any():
        speed[still] = STILL_SPEED
        for order in (range(1, len(speed)), range(len(speed) - 2, -1, -1)):
            for i in order:
                speed[i] = min(speed[i], np.sqrt(speed[i - order.step] ** 2 + 2 * 2.5 * 0.1))
    clock = np.concatenate([[0], np.cumsum(0.1 * size[1:] / speed[1:])])
    return clock, spot, room


def film(clock, spot, name):
    """What the camera of the drone sees: ahead, a little into the turn, leaning with it."""
    fps = 50
    now = np.arange(0, clock[-1], 1 / fps)
    p = np.column_stack([np.interp(now, clock, column) for column in spot.T])
    # Straight on for a second before and after, so that the end of a lap is the beginning of the other.
    straight = HOME_SPEED * np.array(HEADING) / np.linalg.norm(HEADING) * (np.arange(1, fps + 1) / fps)[:, None]
    p = np.concatenate([p[0] - straight[::-1], p, p[-1] + straight])
    p = gaussian_filter1d(p, 0.06 * fps, axis=0, mode="nearest")
    speed = np.gradient(p, 1 / fps, axis=0)
    speed = gaussian_filter1d(speed, 0.12 * fps, axis=0, mode="nearest")
    ahead = np.minimum(np.arange(len(p)) + int(0.45 * fps), len(p) - 1)
    aim = p[ahead] - p
    aim[-int(0.45 * fps):] = speed[-int(0.45 * fps):]
    # High up, it turns towards the abbey, as when filming around it.
    high = OVER_SHARE * np.clip((p[:, 2] - 8) / 8, 0, 1)
    for low, up in AHEAD:
        high = np.where(((p > low) & (p < up)).all(1), 0, high)
    high = gaussian_filter1d(high, 0.5 * fps, mode="nearest")[:, None]
    abbey = np.array(ABBEY) - p
    aim = aim / np.linalg.norm(aim, axis=1)[:, None] * (1 - high) + abbey / np.linalg.norm(abbey, axis=1)[:, None] * high
    yaw = np.unwrap(np.arctan2(aim[:, 1], aim[:, 0]))
    pitch = np.arctan2(aim[:, 2], np.hypot(aim[:, 0], aim[:, 1]))
    # It climbs without staring at the sky.
    pitch = np.where(pitch > 0, 0.4 * pitch, pitch)
    yaw, pitch = gaussian_filter1d(yaw, 0.35 * fps, mode="nearest"), gaussian_filter1d(pitch, 0.6 * fps, mode="nearest") * 0.7
    if LOOKS[name]:
        yaw, pitch = keep(p, yaw, pitch, LOOKS[name], fps)
    flat = np.hypot(speed[:, 0], speed[:, 1])
    side = np.gradient(np.unwrap(np.arctan2(speed[:, 1], speed[:, 0])), 1 / fps) * flat
    lean = gaussian_filter1d(np.clip(LEAN * np.arctan(side / GRAVITY), -MOST_LEAN, MOST_LEAN), 0.7 * fps, mode="nearest")
    return np.column_stack([p, yaw, pitch, lean])[fps:-fps][::fps // RATE]


def keep(p, yaw, pitch, looks, fps):
    """Turns to what is worth it, where LOOKS says so, and gently back."""
    goals, held = yaw.copy(), np.zeros(len(p))
    tilts = pitch.copy()
    for low, high, spot, way in looks:
        # The longest stay only: not a corner brushed, nor the way back.
        there = binary_opening(((p > low) & (p < high)).all(1), np.ones(int(1.2 * fps)))
        runs, count = label(there)
        there = runs == 1 + np.argmax([(runs == k + 1).sum() for k in range(count)]) if count else there
        aim = np.array(spot) - p if spot else np.tile(np.array(way, float), (len(p), 1))
        goals[there] = np.arctan2(aim[there, 1], aim[there, 0])
        tilts[there] = np.arctan2(aim[there, 2], np.hypot(aim[there, 0], aim[there, 1]))
        held[there] = 1
    # By the shortest side, then more gently near a change than along the way.
    goals = np.unwrap(goals)
    near = gaussian_filter1d(np.clip(gaussian_filter1d(held, 1.6 * LOOK_TIME * fps, mode="nearest") * 4, 0, 1), 0.5 * fps, mode="nearest")
    soft = lambda values: gaussian_filter1d(values, LOOK_TIME * fps, mode="nearest") * near + values * (1 - near)
    return soft(goals), soft(tilts)


def spans(keys, boxes):
    """When the drone is in each box: name, from, to, in seconds."""
    found = []
    for name, low, high in boxes:
        inside = np.flatnonzero(((keys[:, :3] > low) & (keys[:, :3] < high)).all(1))
        for run in np.split(inside, np.flatnonzero(np.diff(inside) > 1) + 1):
            if len(run):
                found.append([name, round(run[0] / RATE, 1), round(run[-1] / RATE, 1)])
    return found


def named(name, keys):
    """The names to tell along a lap as the file has it, one at a time, but not those crossed in less than a second."""
    keys = np.array(keys)
    keys[:, :3] = along(keys[:, :3])
    told = np.full(len(keys), -1)
    for rank, (_, low, high) in reversed(list(enumerate(NAMES[name]))):
        told[((keys[:, :3] > low) & (keys[:, :3] < high)).all(1)] = rank
    runs = np.split(np.arange(len(told)), np.flatnonzero(np.diff(told)) + 1)
    return [[NAMES[name][told[run[0]]][0], round(int(run[0]) / RATE, 1), round(int(run[-1] + 1) / RATE, 1)] for run in runs if told[run[0]] >= 0 and len(run) >= RATE]


def lap(name, solid):
    space = Space(solid)
    way = fly(space, name)
    clock, spot, room = pace(space, way, name)
    keys = film(clock, spot, name)
    tight = np.argsort(room)[:1][0]
    speed = np.linalg.norm(np.diff(keys[:, :3], axis=0), axis=1) * RATE
    turn = np.degrees(np.abs(np.diff(keys[:, 3]))).max() * RATE
    print(f"{name}: {clock[-1]:.0f} s, {len(way) * SPACING:.0f} m, {speed.min():.1f} to {speed.max():.1f} m/s, turns up to {turn:.0f}°/s, "
          f"at least {room.min():.2f} m from anything (at {np.round(spot[tight], 1)})")
    if room.min() < 0.2:
        print("  TOO CLOSE")
    shop = [(SHOP["place"], SHOP["low"], SHOP["high"])] if name == "today" else []
    marks = {"rooms": spans(keys, shop), "bell": spans(keys, [("bell", *BELL)]) if name == "rebuilt" else []}
    keys[:, :3], keys[:, 3] = back(keys[:, :3]), keys[:, 3] - np.arctan2(SIN, COS)
    return name, np.round(keys, 3).tolist(), marks


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
    if not (folder / "boutique.v").exists():
        subprocess.run(["node", ROOT / "pipeline" / "scene_codec.mjs", "unpack", COLOR, folder], check=True)
    out = ROOT / "app" / "src" / "drone.json"
    again = sys.argv[2:] or list(ROUTES)
    with ProcessPoolExecutor(2) as pool:
        laps = list(pool.map(lap, *zip(*[(name, grid) for name, grid in Model(folder).solids().items() if name in again])))
    kept = json.loads(out.read_text())
    laps += [(name, kept[name], {mark: kept.get(mark, {}).get(name, []) for mark in ("rooms", "bell")}) for name in ROUTES if name not in again]
    laps.sort(key=lambda one: list(ROUTES).index(one[0]))
    flown = {"rate": RATE, **{mark: {name: marks[mark] for name, _, marks in laps} for mark in ("rooms", "bell")}, "names": {name: named(name, keys) for name, keys, _ in laps}, **{name: keys for name, keys, _ in laps}}
    # Those of the Projet 2030 come from projet/fly.py.
    for key, value in kept.items():
        if isinstance(value, dict):
            flown[key] = {**{name: spans for name, spans in value.items() if name not in ROUTES}, **flown.get(key, {})}
        else:
            flown.setdefault(key, value)
    out.write_text(json.dumps(flown, separators=(",", ":")))

if __name__ == "__main__":
    main()
