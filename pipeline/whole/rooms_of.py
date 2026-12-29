"""The rooms of the whole abbey : where each is, under which name the page tells of it, and how far the eye opens there. And the ground it takes."""
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from plan import *

wi = lambda v: uw(v) + T_FRONT
ei = lambda v: ug(v) - 1.35
iw, ie = lambda v: wl(v) + 1.05, lambda v: el(v) - 1.1
west = lambda a, b: Polygon([(wi(a), a), (ei(a), a), (ei(b), b), (wi(b), b)])
east = lambda a, b, u=None: Polygon([(u or iw(a), a), (ie(a), a), (ie(b), b), (u or iw(b), b)])
KITCHEN = Polygon([(wi(-10.), -10.), (-27.9, -13.6), (ei(-13.6), -13.6), (ei(-5.7), -5.7), (wi(-5.7), -5.7)])
SE = Point(*SE_TOWER)
ROOMS = []


def room(name, shape, low, high):
    ROOMS.append(dict(name=name, shape=shape, low=low, high=high, light=None))


# The first that holds a place is the one : the narrow ones come before those around them.
room('stair', Point(*STAIR).buffer(S_IN + .02), -2.4, 8.3)
room('tower_guard', Point(*TOWER).buffer(T_IN + .1), -2.8, 1.1)
room('tower_study', Point(*TOWER).buffer(T_IN + .1), 1.2, 5.3)
room('tower_top', Point(*TOWER).buffer(3.6), 5.35, 18.)
room('se_low', SE.buffer(SE_IN + .1), -2.3, 2.45)
room('se_high', SE.buffer(3.1), 2.7, 14.)
room('kitchen', KITCHEN, -2.5, 1.5)
room('way', west(-5.0, -.75), -2.4, 1.5)
room('guests', west(-.05, 8.45), -2.4, 1.5)
room('store', west(9.25, 28.25), -2.4, 1.5)
room('abbot', KITCHEN, 1.75, 5.2)
room('hall', west(-5.0, 8.45), 1.75, 9.9)
room('chamber', west(9.05, 16.7), 1.75, 5.2)
room('granary', west(17.2, 28.25), 1.75, 9.9)
room('sacristy', east(15.25, 19.35), -2.1, 2.4)
room('chapter', Polygon([(13.3, 4.1), (23.3, 4.5), (22.9, 14.45), (13., 14.0)]), -2.1, 2.4)
room('parlour', Polygon([(12.4, .4), (ie(.9), .8), (ie(3.7), 3.8), (12.4, 3.45)]), -2.1, 2.1)
room('day_stair', Polygon([(13.3, -2.35), (23.8, -2.35), (23.8, -.1), (13.3, -.1)]), -2.1, 2.7)
room('dayroom', east(-12.2, -2.6, 13.95), -2.3, 2.4)
room('benoit', Polygon([(5.1, -4.3), (13.2, -4.3), (13.4, -10.4), (11.9, -12.5), (5.5, -12.75)]), -2.4, 1.55)
room('library', Polygon([(5.15, -12.8), (12.45, -12.8), (12.45, -4.3), (5.15, -4.3)]), 2.6, 9.6)
room('dormitory', Polygon([(13.4, -12.2), (ie(-12.2), -12.2), (ie(19.2), 19.2), (iw(19.2), 19.2), (iw(-3.2), -3.2), (13.4, -3.2)]), 2.6, 10.7)
vs = np.linspace(-3.98, 29.4, 12)
room('west_low', Polygon([(ug(v), v) for v in vs] + [(ua(v) + .1, v) for v in vs[::-1]]), -2.4, 1.3)
room('west_high', Polygon([(ug(v), v) for v in vs] + [(ua(v) + .1, v) for v in vs[::-1]]), 1.33, 6.5)
box = lambda a, b, c, d: Polygon([(a, b), (c, b), (c, d), (a, d)])
room('choir', box(13., 29.6, 34., 42.), -2.4, 9.)
room('nave', box(-22.6, 29.6, 13., 42.), -2.4, 9.)
room('transept', Polygon([(12.2, 21.05), (23.8, 21.05), (23.8, 29.7), (12., 29.7)]), -2.4, 9.)
room('north_transept', box(12., 42., 23.8, 51.), -2.4, 9.)
room('refectory', box(-21.1, -13.6, 4.3, -5.3), -2.6, 6.)
room('galleries', box(-15.4, 26.3, 12.3, 29.4), -2.4, 4.)
room('galleries', box(-15.4, -3.95, 12.3, -.1), -2.4, 4.)
room('galleries', Polygon([(8.6, -3.9), (12.35, -3.9), (11.4, 29.4), (7.7, 29.4)]), -2.4, 4.)
EYE = .115                                      # what the eye wants to see, on the whole


def table():
    out = []
    for r in ROOMS:
        g = min(max(EYE / (1.55 * r['light']), 1.0), 16.) if r['light'] else 2.
        out.append(dict(name=r['name'], low=r['low'], high=r['high'], expo=round(g, 2), shape=[[round(x, 2), round(y, 2)] for x, y in r['shape'].simplify(.05).exterior.coords[:-1]]))
    return out


IN = .3                                         # how far under its outer walls the ground stops
FOOT = unary_union([
    Polygon([(uw(v) + IN, v) for v in np.linspace(-14.6, 29.0, 9)] + [(ua(v) + .1, v) for v in np.linspace(29.6, -4.2, 9)] + [(-20.8, -14.6)]),
    Point(*TOWER).buffer(T_OUT - IN), Point(*STAIR).buffer(S_OUT - .1), Point(*SE_TOWER).buffer(SE_OUT - IN),
    Polygon([(-21.4, -14.3), (4.5, -14.0), (4.5, -3.7), (-21.4, -3.7)]), Polygon([(4.2, -13.6), (15., -13.6), (15., -3.6), (4.2, -3.8)]),
    Polygon([(12.5, -13.4), (15.2, -13.5), (15.2, -13.05), (el(-12.8) - .5, -12.8), (el(20.3) - IN, 20.4), (wl(20.) + IN, 20.4), (wl(-3.) + IN, -3.6)]),
])


def outlines():
    return [[[round(x, 2), round(y, 2)] for x, y in p.simplify(.03).exterior.coords[:-1]] for p in getattr(FOOT, 'geoms', [FOOT])]
