"""The measures the pieces of the whole abbey share. Axes u (east), v (north), z up, in metres, those of the survey."""
import numpy as np

# The west range : its two faces lean a little on the axes. ug is the wall that stands today, on the side of the gallery.
SLOPE = .52
EAVE = 7.5
uw = lambda v: -30.0 - .0235 * (v + 11)
ug = lambda v: -20.5 - .0357 * v
W_MID = lambda v: (uw(v) + ug(v)) / 2
W_RIDGE = 9.95
W_FLOOR = 1.8                                   # the rooms upstairs
T_FRONT = .95
U_FLOOR = 1.38                                  # the gallery upstairs, as measured


def w_roof(u, v):
    half = (ug(v) - uw(v)) / 2
    return W_RIDGE - (W_RIDGE - EAVE) * np.abs(u - W_MID(v)) / half


# The arcade of the west gallery : the middle of its columns.
ua = lambda v: max(-17.02, -16.17 - .0375 * v) if v > 0 else -16.17 - .0375 * v
g_roof = lambda u, v: 6.45 - (u - ug(v)) * .46   # the lean-to over it
F0 = lambda v: min(-1.82, -2.06 + .0115 * v)

# The abbot's tower, and the stair in the thickness of its wall, where the survey has what is left of one.
TOWER, T_OUT, T_IN = (-31.4, -16.5), 4.72, 2.45
T_FLOORS = (-2.62, 1.27, 5.42)
STAIR, S_IN, S_OUT = (-29.36, -13.6), .95, 1.45
KITCHEN_Z = -2.3
STAIR_WEST = 1.27 + 5 * (5.42 - 1.27) / 24


STAIR_TO_WEST = np.radians(27.8)                # square to the wall across the corner of the range


def STAIR_DOOR_X(wall):
    """Where the wall across the corner of the range passes nearest to the stair."""
    return float((np.array(STAIR) - wall.a) @ wall.d)


# The south range : the refectory and the monks' room, under one roof.
S_SOUTH, S_NORTH = (.52060, 14.4826), (-.51079, 4.8608)
s_roof = lambda u, v: np.minimum(S_SOUTH[0] * v + S_SOUTH[1], S_NORTH[0] * v + S_NORTH[1])

# The east range.
E_RIDGE, E_TOP, E_SLOPE = 18.2, 10.75, .46
wl = lambda v: 11.22 + (19.9 - v) * (12.38 - 11.22) / 23.15 if v > -3.25 else 12.38
el = lambda v: 25.44 - (v + 8.6) * (25.44 - 24.03) / 28.5
e_roof = lambda u, v: E_TOP - E_SLOPE * np.abs(u - E_RIDGE)
SE_TOWER, SE_OUT, SE_IN = (25.6, -13.3), 3.84, 2.5
D_FLOOR = 2.75                                  # the dormitory
