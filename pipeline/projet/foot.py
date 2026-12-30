"""Where the floors of the project are : there, neither today's ground nor what grows on it is drawn. And the rubble it clears away.
The same in projet() and range() of app/src/color-shaders.js."""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from shape import *

W_S = (SE[0] - WEST_S) / E[0]
north_line = lambda u: NE[1] + (u - NE[0]) * np.tan(TURN)
CLOISTER = Polygon([at(-W_S, 0), at(0, 0), at(0, SIDE), (WEST_N, north_line(WEST_N)), (WEST_N, 29.4), (at(WALL_E + .1, SIDE + 5.6)), at(WALL_E + .1, WALL_S - .1), at(-W_S, WALL_S - .1)])
FOOT = [rect(N_W - .7, 31., N_E, 41.4), CLOISTER, rect(R_IN_W, -13.2, R_IN_E, -3.8), rect(GATE[0], -20.2, GATE[1], -13)]
FOOT2 = FOOT + [rect(T_W, 20.9, 21.4, 49.3), rect(20, 31.2, APSE, 40.1), shapely.Point(APSE, C_AXIS).buffer(APSE_R)]
CLEARED = [((R_IN_W, -13., R_IN_E - .1, -3.9), 1.), ((-15.6, -4.1, 11., .1), -.6)]


def inside(u, v, two=False):
    return np.any([shapely.contains_xy(f, u, v) for f in (FOOT2 if two else FOOT)], 0)


def cleared(p):
    return np.any([(p[:, 0] > a) & (p[:, 1] > b) & (p[:, 0] < c) & (p[:, 1] < d) & (p[:, 2] < z) for (a, b, c, d), z in CLEARED], 0)
