"""Walking routes between towns, and their times at the agreed scale (8 Dec 2026).

    python3 tools/worldmap/routes.py     (after world.py)  -> out/routes.json

Roads follow the land the way real ones do: the cheapest way over the ground, where climbing and high
ground cost extra, so routes bend round ranges and through passes. Times use the agreed yardstick: walking
Capital to Good Road without stopping takes 20 minutes (about 40 with stops), and every other route is
timed in proportion to its length along the road. Sea and sky routes are listed by hand (ships, Bird's
pilots, the lighthouse lanes) with their own speeds.
"""
import heapq
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).parent
OUT = HERE / "out"
L = np.load(OUT / "layers.npz")
land, elev = L["land"], L["elev"]
step, X0, Y0 = float(L["step"]), float(L["x0"]), float(L["y0"])
H, W = land.shape
ns = {}
src = (HERE / "world.py").read_text()
exec(src[src.index("CITIES = {"):src.index("}", src.index("CITIES = {")) + 1], ns)
CITIES = ns["CITIES"]
YARDSTICK = ("Capital", "Good Road", 20)  # minutes of non-stop walking

# land cells, shifted to the nearest land for coastal towns
_, (ni, nj) = ndimage.distance_transform_edt(~land, return_indices=True)


def cell(nm):
    x, y = CITIES[nm]
    i, j = int(round((y - Y0) / step)), int(round((x - X0) / step))
    return ni[i, j], nj[i, j]


elev_s = ndimage.gaussian_filter(np.where(land, elev, 0), 1.5)
cost_cell = 1 + np.clip(elev_s / 900, 0, 4)  # high ground is slow ground


def path(a, b):
    return path_cells(cell(a), cell(b))


def path_cells(s, g):
    dist = np.full((H, W), np.inf)
    prev = {}
    dist[s] = 0
    heap = [(0.0, s)]
    while heap:
        d, (i, j) = heapq.heappop(heap)
        if (i, j) == g:
            break
        if d > dist[i, j]:
            continue
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                ii, jj = i + di, j + dj
                if (di or dj) and 0 <= ii < H and 0 <= jj < W and land[ii, jj]:
                    climb = abs(elev_s[ii, jj] - elev_s[i, j]) / 60
                    nd = d + math.hypot(di, dj) * (0.5 * (cost_cell[i, j] + cost_cell[ii, jj]) + climb)
                    if nd < dist[ii, jj]:
                        dist[ii, jj] = nd
                        prev[(ii, jj)] = (i, j)
                        heapq.heappush(heap, (nd, (ii, jj)))
    pts, c = [], g
    while c != s:
        pts.append(c)
        c = prev[c]
    pts.append(s)
    pts = pts[::-1]
    xy = [(round(X0 + j * step, 1), round(Y0 + i * step, 1)) for i, j in pts]
    length = sum(math.dist(p, q) for p, q in zip(xy, xy[1:]))
    return xy[::2] + [xy[-1]], length


ROADS = [("Good Road", "Capital"), ("Capital", "Cotyledon"), ("Capital", "Crystal"), ("Research Station", "Basket"),
         ("Basket", "Bird"), ("Basket", "Tidal"), ("Tidal", "Coldspot")]
# The north road (owner, 10 Dec 2026): the Capital to Crystal, the foot of the mountains on the way. It
# splits twice: first a road west to Acorn, then, further north, a road to Ruby. Crystal comes first in
# the story; Acorn's hardwood and Ruby's metals are fetched after, for the summer passage.
BRANCHES = [("Acorn", 0.12), ("Ruby", None)]  # (town, fraction along the north road; None: nearest point)
# Walking times the owner set over the ground's (10 Dec 2026): Acorn is a 15-minute walk from its junction.
# The road is drawn where the ground takes it; only its time is shortened (as Skyrim shrinks distances).
MINUTES = {("Acorn junction", "Acorn"): 15}
SUMMER = [("Crystal", "Research Station")]  # the summer passage: open in calendar summer, level 30 and gear
SEA = [("Good Road", "Cotyledon", "coast"), ("Capital", "Pirate's Cove", "shallows"),
       ("Pirate's Cove", "Tidal", "shortcut"), ("Good Road", "Coldspot", "deep sea"),
       ("Acorn", "Tidal", "deep sea")]
SKY = [("Bird", "Good Road"), ("Bird", "Capital"), ("Bird", "Crystal"), ("Bird", "Tidal")]

if __name__ == "__main__":
    out = {"yardstick": f"{YARDSTICK[0]} to {YARDSTICK[1]}: {YARDSTICK[2]} minutes walking", "roads": [], "sea": [], "sky": []}
    paths = {(a, b): path(a, b) for a, b in ROADS + SUMMER}
    north, _ = paths[("Capital", "Crystal")]
    for town, f in BRANCHES:  # the branch roads leave the north road at a junction
        if f is None:
            tx, ty = CITIES[town]
            k = min(range(len(north)), key=lambda i: math.dist(north[i], (tx, ty)))
        else:
            k = int(len(north) * f)
        jx, jy = north[k]
        j = (int(round((jy - Y0) / step)), int(round((jx - X0) / step)))
        paths[(f"{town} junction", town)] = path_cells(j, cell(town))
    unit = YARDSTICK[2] / paths[YARDSTICK[:2][::-1]][1] if YARDSTICK[:2][::-1] in paths else YARDSTICK[2] / paths[YARDSTICK[:2]][1]
    for (a, b), (pts, ln) in paths.items():
        kind = "summer passage" if (a, b) in SUMMER else "road"
        mins = MINUTES.get((a, b), round(ln * unit))
        out["roads"].append({"a": a, "b": b, "kind": kind, "minutes": mins, "pts": pts})
        print(f"{kind:15s} {a:17s} -> {b:17s} {mins:5.0f} min walking")
    for a, b, kind in SEA:  # ships: about 3 times walking pace in open water, slower in the shallows
        ln = math.dist(CITIES[a], CITIES[b]) * (1.25 if kind != "deep sea" else 1.1)
        sp = {"coast": 3, "shallows": 1.5, "shortcut": 3, "deep sea": 3.5}[kind]
        out["sea"].append({"a": a, "b": b, "kind": kind, "minutes": round(ln * unit / sp)})
    for a, b in SKY:  # Bird's pilots: straight lines, about 6 times walking pace
        out["sky"].append({"a": a, "b": b, "kind": "pilot", "minutes": round(math.dist(CITIES[a], CITIES[b]) * unit / 6)})
    out["metres_per_map_unit_on_roads"] = round(4800 / paths[("Good Road", "Capital")][1], 1)
    (OUT / "routes.json").write_text(json.dumps(out))
    print(json.dumps({k: v for k, v in out.items() if k in ("sea", "sky", "metres_per_map_unit_on_roads")}, indent=0))
