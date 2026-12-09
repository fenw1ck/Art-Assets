"""The Grime's spread across the world map, day by day (8 Dec 2026).

    python3 tools/worldmap/world.py     (first: writes out/layers.npz)
    python3 tools/worldmap/grime.py     -> out/grime.png (arrival day / 4 per land cell), out/grime-days.json

The Grime starts at Coldspot on the night of the explosion (Year 1, Spring 1) and creeps over land only.
Its speed rises with the local temperature on that day: it stops below -6 C, crawls in the cold and runs in
the heat. Each place's temperature follows the seasons: the yearly mean from the climate model plus a swing
that grows toward the poles, with the hemispheres opposite. The calendar is the game's: 4 seasons of 28
days, named for the north, so calendar summer is winter at Good Road and Coldspot.

The speed constants are fitted so that the two story dates hold (docs/world.md in Balance-RPG):
  - the Grime crosses the summer passage on Year 2, Summer 13
  - it reaches Good Road on Year 3, Winter 13
Arrival times come from a shortest-time search (Dijkstra) over the land grid; because waiting never helps
the Grime arrive earlier, the search stays exact with speeds that change through the year.
"""
import heapq
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
OUT = HERE / "out"
L = np.load(OUT / "layers.npz")
land, tmean, lat = L["land"], L["temp"], L["lat"]
step, X0, Y0 = float(L["step"]), float(L["x0"]), float(L["y0"])
H, W = land.shape
YEAR, SEASON = 112, 28
DAYS = 4 * YEAR
SEASONS = ["Spring", "Summer", "Fall", "Winter"]


def cell(x, y):
    return int(round((y - Y0) / step)), int(round((x - X0) / step))


def date(d):
    d = int(d)
    return f"Year {d // YEAR + 1}, {SEASONS[d % YEAR // SEASON]} {d % SEASON + 1}"


def day_of(year, season, n):
    return (year - 1) * YEAR + SEASONS.index(season) * SEASON + n - 1


CITIES = {"Acorn": (90, 226), "Cotyledon": (112, 264), "Ruby": (182, 172), "Crystal": (226, 116),
          "Capital": (222, 236), "Good Road": (214, 398), "Research Station": (276, 116), "Basket": (304, 175),
          "Bird": (354, 206), "Tidal": (293, 281), "Coldspot": (284, 400), "Pirate's Cove": (246, 283)}  # as world.py
COLDSPOT, GOOD_ROAD, PASSAGE = cell(*CITIES["Coldspot"]), cell(*CITIES["Good Road"]), cell(250, 114)
# Seasonal temperature: the north is warmest mid-Summer (day 42 of the year), the south mid-Winter.
t = np.arange(DAYS)
LAG = 0  # days the warmest weather trails mid-season (set by fit)
north_wave = np.cos(2 * np.pi * (t - 42) / YEAR)


def groups():
    """Cells share a speed curve when their mean temperature (0.5 C) and latitude (2 degrees) match."""
    key = np.round(tmean * 2).astype(np.int32) * 1000 + np.round(lat / 2).astype(np.int32)
    uniq, inv = np.unique(key[land], return_inverse=True)
    gid = -np.ones((H, W), np.int32)
    gid[land] = inv
    return uniq, gid


uniq, gid = groups()


def curves(k, p, thr=-6):
    """Cumulative distance the Grime can cover in each group by the start of each day."""
    tm = (uniq // 1000) / 2.0
    la = (uniq % 1000)
    la = np.where(la > 500, la - 1000, la) * 2.0
    amp = 2 + 16 * (np.abs(la) / 90) ** 1.2
    wave = np.cos(2 * np.pi * (t - 42 - LAG) / YEAR)
    T = tm[:, None] + amp[:, None] * np.sign(la)[:, None] * wave[None, :]
    v = k * np.clip((T - thr) / 30, 0, None) ** p
    return np.concatenate([np.zeros((len(uniq), 1)), np.cumsum(v, 1)], 1)


def spread(k, p, stop=None, thr=-6):
    cum = curves(k, p, thr)
    arr = np.full((H, W), np.inf)
    i0, j0 = COLDSPOT
    arr[i0, j0] = 0
    heap = [(0.0, i0, j0)]
    nb = [(di, dj, math.hypot(di, dj) * step) for di in (-1, 0, 1) for dj in (-1, 0, 1) if di or dj]
    while heap:
        a, i, j = heapq.heappop(heap)
        if a > arr[i, j]:
            continue
        if stop and (i, j) == stop:
            break
        for di, dj, dd in nb:
            ii, jj = i + di, j + dj
            if not (0 <= ii < H and 0 <= jj < W) or not land[ii, jj]:
                continue
            c = cum[gid[ii, jj]]
            # progress available at day a (interpolated), then the day the distance is covered
            d0 = int(a)
            base = c[d0] + (c[d0 + 1] - c[d0]) * (a - d0) if d0 < DAYS else math.inf
            k_ = np.searchsorted(c, base + dd)
            if k_ > DAYS:
                continue
            na = k_ - 1 + (base + dd - c[k_ - 1]) / max(c[k_] - c[k_ - 1], 1e-9)
            if na < arr[ii, jj]:
                arr[ii, jj] = na
                heapq.heappush(heap, (na, ii, jj))
    return arr


def fit():
    want_p, want_g = day_of(2, "Summer", 13), day_of(3, "Winter", 13)
    best = None
    global LAG
    for p, thr, LAG in [(0.85, -6, lag) for lag in (0, 8, 16, 24, 32)]:
        lo, hi = 0.05, 40.0
        for _ in range(22):  # find k so the passage date holds
            k = math.sqrt(lo * hi)
            a = spread(k, p, PASSAGE, thr)[PASSAGE]
            lo, hi = (k, hi) if a > want_p else (lo, k)
        arr = spread(k, p, thr=thr)
        err = abs(arr[GOOD_ROAD] - want_g)
        print(f"lag={LAG} p={p} thr={thr}: k={k:.3f}  passage {date(arr[PASSAGE])}  Good Road {date(arr[GOOD_ROAD])}  off by {err:.0f} days")
        if best is None or err < best[0]:
            best = (err, k, p, arr, thr, LAG)
    return best


if __name__ == "__main__":
    err, k, p, arr, thr, LAG = fit()
    print(f"chosen p={p} k={k:.3f} stops below {thr} C")
    img = np.where(np.isfinite(arr), np.clip(arr / 4, 0, 254), 255).astype(np.uint8)
    Image.fromarray(img).save(OUT / "grime.png")
    from scipy import ndimage
    _, (ni, nj) = ndimage.distance_transform_edt(~np.isfinite(arr), return_indices=True)
    days = {}
    for nm, xy in CITIES.items():  # coastal and island towns: the nearest reached land
        i, j = cell(*xy)
        i, j = ni[i, j], nj[i, j]
        days[nm] = round(float(arr[i, j])) if math.hypot(i - cell(*xy)[0], j - cell(*xy)[1]) < 6 else None
    info = {"k": k, "p": p, "stops_below_C": thr, "season_lag_days": LAG, "passage": round(float(arr[PASSAGE])), "cities": days,
            "dates": {nm: (date(d) if d is not None else "never") for nm, d in days.items()}}
    (OUT / "grime-days.json").write_text(json.dumps(info, indent=1))
    for nm, d in info["dates"].items():
        print(f"  {nm:18s} {d}")
