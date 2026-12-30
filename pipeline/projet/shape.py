"""The measures of the Projet 2030, read on the drawings of ARCHI TRAV (July 2021) and laid on the laser survey.
Axes u (east), v (north), z up, in metres, those of the survey. Its zero is 98.0 m NGF, from the roofs and floors that both have.
The plan sheets are turned 2.1 degrees from the survey's axes ; the church follows the axes."""
import numpy as np

TURN = np.radians(2.1)
E = np.array([np.cos(TURN), np.sin(TURN)])       # along the south and north galleries
F = np.array([-np.sin(TURN), np.cos(TURN)])      # along the east one
SE = np.array([7.2, .4])                         # the pier at the south-east corner of the garth
SIDE = 23.8                                      # five bays
BAY = SIDE / 5
NE = SE + F * SIDE
at = lambda a, b: SE + E * a + F * b             # a : towards the east from the east arcade ; b : towards the north from the south arcade

# The galleries : a lean-to over oak posts, granite piers and a low wall.
G_EAVE, G_SLOPE = 1.55, .42
PLATE = 1.38
WALL_E, WALL_S, WALL_N = 4.72, -4.02, lambda u: 29.35    # where the old walls are, from the arcades (the church's along v)
WEST_S, WEST_N = -15.75, -14.32                  # the west gallery, the later house in the corner
G_FLOOR = -2.0
N_LOW, N_HIGH = -1.6, -1.0
N_STEPS = (-8.6, -7.4)                           # along u
E_STEPS = (20.6, 22.1)                           # along b


def e_floor(b):
    """It climbs with the sills of the old doors."""
    return G_FLOOR + .5 * np.clip(b / 19.5, 0, 1)


def gallery_roof(u, v):
    p = np.stack(np.broadcast_arrays(u, v), -1) - SE
    a, b = p @ E, p @ F
    return G_EAVE + G_SLOPE * np.maximum(np.maximum(a, -b), b - SIDE)


# The refectory, between the two ends of the south range that still stand.
R_W, R_E = -11.35, 3.0                           # the copper
R_IN_W, R_IN_E = -11.75, 3.55
R_S, R_N = -13.05, -4.25                         # inside
R_RIDGE_V, R_RIDGE, R_SLOPE = -8.75, 7.12, .375
R_FLOOR, R_UP, R_SLAB = -2.15, .95, .32
R_TOP = 3.9                                      # of the panels, under a band of glass
R_HIPS = (-14.7, 7.6)                            # where the old ridges stop
GATE = (-5.35, -1.95)                            # the old gate, walled up again
BUTTRESS = (-4.43, -2.43)
STAIR = -10.85                                   # where it starts, along v
# The way in : a footbridge to the old door of the west wall.
BRIDGE, DOOR_V = (-40.3, -21.6), -2.45
r_roof = lambda u, v: R_RIDGE - R_SLOPE * np.abs(np.asarray(v) - R_RIDGE_V)

# The nave : its south wall is the old one.
N_W, N_E = -23.2, 13.0
N_AXIS, N_RIDGE, N_SLOPE = 35.5, 8.6, .44
N_IN_S, N_IN_N, N_OUT_N = 31.05, 39.95, 41.35
N_FLOOR, N_TOP = -.3, 4.8
N_EAVES = (28.45, 42.55)
N_BAYS = np.linspace(-22.55, 12.35, 7)
STUB = (-21.45, 31.95)                           # the old corner tower rises through the roof, cut around it
n_roof = lambda u, v: N_RIDGE - N_SLOPE * np.abs(np.asarray(v) - N_AXIS)

# The other version : transept, choir and apse too.
T_W, T_E, T_S, T_N = 12.95, 20.7, 20.7, 49.6
T_AXIS, T_RIDGE, T_SLOPE, T_TOP = 16.9, 13.0, .44, 9.3
C_AXIS, APSE, APSE_R = 35.6, 28.6, 5.55
CHAPELS = 9.75
t_roof = lambda u, v: T_RIDGE - T_SLOPE * np.abs(np.asarray(u) - T_AXIS)
c_roof = lambda u, v: T_RIDGE - T_SLOPE * np.abs(np.asarray(v) - C_AXIS)
