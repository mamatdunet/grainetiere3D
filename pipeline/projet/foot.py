"""Where the floors of the project are : there, neither today's ground nor what grows on it is drawn. And the rubble it clears away.
The same in projet() and ote() of app/src/color-shaders.js ; cache() there also takes away the bushes on both sides of the footbridge."""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from shape import *

W_S = (SE[0] - WEST_S) / E[0]
north_line = lambda u: NE[1] + (u - NE[0]) * np.tan(TURN)
CLOISTER = Polygon([at(-W_S, 0), at(0, 0), at(0, SIDE), (WEST_N, north_line(WEST_N)), (WEST_N, 29.4), (at(WALL_E + .1, SIDE + 5.6)), at(WALL_E + .1, WALL_S - .1), at(-W_S, WALL_S - .1)])
FOOT = [rect(N_W - .7, 31., N_E, 41.4), CLOISTER, rect(R_IN_W, -13.2, R_IN_E + .35, -3.8), rect(BRIDGE[0] + .1, DOOR_V - 1.5, BRIDGE[1] - .1, DOOR_V + 1.5)]
NORTH_CHAPELS = rect(21.2, 40.9, 25.7, 49.1).union(shapely.Point(25.8, 46.9).buffer(2.1)).union(shapely.Point(25.6, 42.8).buffer(1.9))
SOUTH_CHAPELS = rect(21.2, 21.2, 24.6, 30.6).union(shapely.Point(24.6, 28.1).buffer(2.1)).union(shapely.Point(24.6, 23.4).buffer(2.1))
FOOT2 = FOOT + [NORTH_CHAPELS, SOUTH_CHAPELS, rect(T_W, 20.9, 21.4, 49.3), rect(20, 31.2, APSE, 40.1), shapely.Point(APSE, C_AXIS).buffer(APSE_R)]
TILT = np.tan(TURN)


def inside(u, v, two=False):
    return np.any([shapely.contains_xy(f, u, v) for f in (FOOT2 if two else FOOT)], 0)


def cleared(p):
    """In the refectory, up to the masonry that makes the old wall good ; in the south gallery, up to the face of the old wall behind it ;
    and the uneven top of the old south wall, under the new sill."""
    u, v, z = p.T
    room = (u > R_IN_W) & (v > -12.87) & (u < np.where(v > -5.5, 2.8, R_IN_E - .1)) & (v < -3.9) & (z < 1.)
    gallery = (u > -15.6) & (u < 11.) & (v - TILT * u > SE[1] - TILT * SE[0] - 3.55) & (v < .1) & (z < -.6)
    ragged = (u > -10.6) & (u < 3.45) & (v > -14.4) & (v < -12.8) & (z > .1) & (z < 1.2)
    return room | gallery | ragged
