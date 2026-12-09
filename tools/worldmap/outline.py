"""Designer outlines of the Balance RPG continents (map units on a 680 x 480 sheet), version 3 (8 Dec 2026).

Coasts that were once joined share one curve, so they still fit like torn paper:
  - RIFT_WE: the western continent's east coast; the eastern continent's west coast is the same curve moved
    east (the channel widens southward), with a bite where Pirate's Cove broke away.
  - RIFT_EU: the eastern continent's east coast; the untouched continent's west coast is the same curve
    moved far east across the ocean (put the continents back together and the coasts meet).
Other coasts are free. Acorn's peninsula is a long arm joined along its north end, with a narrow gulf
between it and the mainland that closes to a point in the north (as Baja California does).
coast.py and world.py roughen all of these with fractal noise.
"""
import math
import random


def fractal(ctrl, depth=3, amp=0.15, seed=1):
    """Midpoint displacement along an open polyline: medium-scale bends (bays, capes) between control points."""
    rng = random.Random(seed)
    P = [tuple(p) for p in ctrl]
    for _ in range(depth):
        Q = [P[0]]
        for a, b in zip(P, P[1:]):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1
            d = rng.uniform(-1, 1) * amp * L
            Q += [(mx - dy / L * d, my + dx / L * d), b]
        P = Q
    return P


# the torn seam between the western and eastern continents (the western continent's east coast), north to south
RIFT_WE = fractal([(240, 126), (238, 150), (231, 178), (229, 205), (224, 236), (233, 252), (226, 266), (214, 280),
                   (212, 300), (220, 325), (226, 350), (232, 374), (236, 390)], 3, 0.16, 11)
# the eastern continent's east coast (Bird's cliffs), north to south
RIFT_EU = fractal([(316, 66), (332, 96), (345, 128), (353, 165), (357, 200), (350, 222), (349, 250), (342, 286),
                   (332, 320), (318, 352), (302, 382), (290, 400)], 3, 0.14, 13)


def _gap(y):  # how far the eastern continent has drifted from the western one at height y
    ys, gs = [126, 200, 283, 350, 390], [22, 44, 58, 50, 34]
    for i in range(len(ys) - 1):
        if ys[i] <= y <= ys[i + 1]:
            t = (y - ys[i]) / (ys[i + 1] - ys[i])
            return gs[i] + (gs[i + 1] - gs[i]) * t
    return gs[0] if y < ys[0] else gs[-1]


def _east_west_coast():
    pts = []
    for x, y in RIFT_WE:
        x2 = x + _gap(y)
        if abs(y - 283) < 20:  # the bite the crescent left when it tore away
            x2 += 13 * math.cos(math.pi * (y - 283) / 40) ** 2
        pts.append((x2, y))
    return pts


W = ([(150, 66), (240, 66), (240, 100)] + RIFT_WE +
     [(232, 400), (218, 407), (204, 400)] +
     fractal([(186, 378), (166, 344), (146, 308), (130, 284), (110, 266), (106, 244), (116, 232), (122, 205),
              (124, 175), (118, 150), (112, 136)], 2, 0.14, 21) +       # west coast up to the head of Acorn's gulf
     fractal([(104, 150), (100, 175), (97, 200), (94, 220), (91, 232)], 2, 0.12, 23) +   # the arm's inner shore, down
     [(84, 231)] +
     fractal([(78, 210), (70, 180), (64, 150), (62, 120), (68, 98), (90, 82), (120, 72)], 2, 0.12, 25))  # outer shore, up
E = [(262, 66)] + _east_west_coast() + [(276, 404), (284, 408), (292, 402)] + list(reversed(RIFT_EU))
B = [(232, 62), (268, 62), (268, 126), (252, 130), (232, 126)]  # the summer passage joins the two in the north
DX, DY = 178, 4                                                   # the ocean that opened between E and U
U = ([(x + DX, y + DY) for x, y in RIFT_EU] +
     fractal([(560, 416), (532, 412)], 1, 0.2, 31)[::-1][:0] +
     [(548, 414), (566, 410), (584, 394)] +
     fractal([(600, 372), (622, 380), (642, 372), (652, 350), (640, 320), (654, 290), (648, 250), (624, 232),
              (618, 206), (636, 196), (650, 170), (646, 130), (628, 90), (604, 70)], 2, 0.13, 33) +
     [(500, 70)])


def isl(cx, cy, r, s):
    return [(cx + r * math.cos(a) * (1 + .3 * math.sin(3 * a + s)), cy + r * .7 * math.sin(a)) for a in [i * math.pi / 6 for i in range(12)]]


# two volcanic islands on the mid-ocean ridge, far from every shore, and one off the untouched continent's south-east
ISLANDS = [isl(415, 140, 9, 1), isl(420, 330, 8, 2), isl(640, 392, 6, 3)]
CRESCENT = (246, 283)
