"""World map generator, version 2 (8 Dec 2026): the designer's outlines become a whole world.

    python3 tools/worldmap/world.py            -> tools/worldmap/out/physical.png, biomes.png, climate.png

Built in the order the real world is, each layer read from the one before (the approach of map
generators such as Red Blob Games' mapgen4, and of physical geography):

 1. Continents: the designer's outlines, roughened by fractal noise (tools/noise.py). Where a mountain
    range runs along a coast (an "active" margin, a plate edge) the coast stays straighter; elsewhere
    ("passive" margins) it is free to wander.
 2. Mountains: ridged noise along the designer's ranges, foothills around them, plains rising inland.
 3. Seafloor: a shallow continental shelf (to about 140 m deep), then the steep continental slope, then
    abyssal plains near 4,000 m. Shelves are wide on passive margins and on glaciated polar coasts and
    narrow on active ones, where a trench can follow offshore. A mid-ocean ridge lifts the far ocean.
 4. Climate: temperature from latitude (and altitude, 6.5 C colder per km); rain from latitude bands
    (wet equator, dry belts near 30 degrees, wet westerlies near 50-60, dry poles) carried by the
    prevailing winds (trade winds, westerlies, polar easterlies), which drop their rain on the windward
    side of mountains and leave a rain shadow behind them.
 5. Rivers: water runs downhill (depressions filled first), gathering rain into ever larger rivers;
    rivers carve their valleys; then a small rise in sea level drowns the river mouths into estuaries
    and rias, so the coast takes its shape from the land behind it.
 6. Biomes: temperature and rainfall looked up on a Whittaker diagram (ice, tundra, taiga, temperate
    forest and rainforest, grassland, desert, savanna, tropical forests), plus wetlands and alpine.
"""
import heapq
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import noise as NZ  # noqa: E402

OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE))
import outline as OL  # noqa: E402
W, E, B, U = OL.W, OL.E, OL.B, OL.U

S = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5          # pixels per map unit
X0, Y0, X1, Y1 = 20, 30, 660, 430
w, h = int((X1 - X0) * S), int((Y1 - Y0) * S)
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
ux, uy = xx / S + X0, yy / S + Y0
LAT = 90 * (250 - uy) / 216.0                                   # equator at y = 250, north pole at y = 34

RANGES = {  # designer mountain ranges: points (map units), peak height factor, half-width (units)
    "western spine": ([(178, 92), (174, 140), (169, 190), (166, 228), (170, 248)], 1.0, 8),
    "northern range": ([(236, 93), (270, 91), (305, 95), (332, 113), (344, 140), (349, 176), (348, 206)], 0.95, 7),
    "untouched diagonal": ([(530, 206), (548, 262), (566, 318), (584, 372)], 0.85, 8),  # continues the line from the pole through Bird
    "untouched north": ([(540, 90), (560, 120), (590, 140)], 0.55, 7),
}
RIDGE = [(418, 40), (414, 140), (426, 240), (418, 330), (424, 440)]  # mid-ocean ridge in the far ocean
CITIES = {"Acorn": (90, 226), "Cotyledon": (112, 264), "Ruby": (182, 172), "Crystal": (226, 116),
          "Capital": (222, 236), "Good Road": (214, 398), "Research Station": (276, 116), "Basket": (304, 175),
          "Bird": (354, 206), "Tidal": (293, 281), "Coldspot": (284, 400), "Pirate's Cove": (246, 283)}
# designer rivers: Cotyledon's river rises on the wet, windward side of the spine and crosses the dry
# rain-shadow plain to a delta at Cotyledon, a green ribbon of irrigated farmland like the Nile's
RIVERS = {"Cotyledon river": OL.fractal([(169, 198), (160, 210), (152, 226), (140, 240), (129, 254), (114, 264)], 4, 0.22, 41)}  # meanders


def px(pts):
    return [((x - X0) * S, (y - Y0) * S) for x, y in pts]


def line_dist(pts):
    """Distance (map units) from every cell to a polyline."""
    im = Image.new("L", (w, h), 255)
    ImageDraw.Draw(im).line(px(pts), fill=0, width=max(1, int(S)))
    return ndimage.distance_transform_edt(np.asarray(im) > 0) / S


def isl(cx, cy, r, s):
    return [(cx + r * math.cos(a) * (1 + .3 * math.sin(3 * a + s)), cy + r * .7 * math.sin(a)) for a in [i * math.pi / 6 for i in range(12)]]


def blob(cx, cy, r):
    return np.exp(-((ux - cx) ** 2 + (uy - cy) ** 2) / (2 * r * r))


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


print("1 continents")
mask = Image.new("L", (w, h), 0)
d = ImageDraw.Draw(mask)
for poly in [W, E, B, U] + OL.ISLANDS:
    d.polygon(px(poly), fill=255)
cx, cy = OL.CRESCENT
d.ellipse([(cx - 12 - X0) * S, (cy - 12 - Y0) * S, (cx + 12 - X0) * S, (cy + 12 - Y0) * S], fill=255)
d.ellipse([(cx - 13 - X0) * S, (cy - 8 - Y0) * S, (cx + 3 - X0) * S, (cy + 8 - Y0) * S], fill=0)
m = np.asarray(mask) > 0
sd = (ndimage.distance_transform_edt(m) - ndimage.distance_transform_edt(~m)) / S
range_d = np.min(np.stack([line_dist(p) for p, _, _ in RANGES.values()]), 0)
active = np.exp(-range_d / 14.0)                                # 1 near a range: an active margin
k = int(30 * S)
feature = np.minimum(ndimage.maximum_filter(ndimage.distance_transform_edt(m) / S, size=k),
                     ndimage.maximum_filter(ndimage.distance_transform_edt(~m) / S, size=k))
lat_a = np.abs(LAT)
gain = 0.62 + 0.08 * smooth((lat_a - 50) / 25) + 0.06 * blob(245, 285, 22) - 0.10 * blob(214, 274, 16) - 0.08 * blob(290, 282, 18)
gain = np.clip(gain - 0.08 * active, 0.45, 0.78)
wamp = np.clip(feature * 0.3, 0.5, 10.0) * (1 - 0.55 * active)
wx = NZ.fbm(ux / 60, uy / 60, 1, octaves=5, gain=0.55) * wamp * 2.2
wy = NZ.fbm(ux / 60 + 9.1, uy / 60, 2, octaves=5, gain=0.55) * wamp * 2.2
sd_w = ndimage.map_coordinates(sd, [np.clip(yy + wy * S, 0, h - 1), np.clip(xx + wx * S, 0, w - 1)], order=1)
n = NZ.fbm(ux / 22, uy / 22, 3, octaves=8, gain=gain)
amp = np.clip(feature * 0.33, 0.6, 8.0) * (1 - 0.6 * active)
shape = np.clip(sd_w, -40, 40) + n * amp * 2.4
land = shape > 0
dist_in = ndimage.distance_transform_edt(land) / S

print("2 mountains")
elev = 60 + 520 * smooth(dist_in / 35) + 380 * np.maximum(0, NZ.fbm(ux / 40, uy / 40, 5, octaves=6, gain=0.55)) * smooth(dist_in / 10)
for name, (pts, hf, wd) in RANGES.items():
    dr = line_dist(pts)
    rid = NZ.ridged(ux / 14, uy / 14, 7 + len(name), octaves=6, gain=0.55)
    elev += hf * (3600 * np.exp(-(dr / wd) ** 2) * (0.45 + 0.55 * rid) + 700 * np.exp(-(dr / (2.6 * wd)) ** 2))
elev -= 520 * blob(212, 276, 12) + 300 * blob(290, 284, 10)    # the marsh and Tidal's estuary are low and flat
elev = np.maximum(elev * smooth(dist_in / 4 + 0.15), 2)
riv_d = np.full((h, w), 1e9, np.float32)
for pts in RIVERS.values():
    dr = line_dist(pts)
    riv_d = np.minimum(riv_d, dr)
    # a valley floor that falls steadily to the sea, so the water must follow the designer's course
    t = np.clip((ux - pts[-1][0]) / max(1, pts[0][0] - pts[-1][0]), 0, 1)
    floor = 15 + 900 * t
    elev = np.where(dr < 6, np.minimum(elev, floor + 60 * dr), elev)
    for k, ang in enumerate((-0.5, 0.0, 0.55)):  # delta: three distributaries fanning to the sea
        mx, my = pts[-1]
        dl = line_dist([(mx + 8, my - 4), (mx - 6 * math.cos(ang) - 2, my + 6 * math.sin(ang))])
        elev = np.where(dl < 1.5, np.minimum(elev, 8), elev)
        riv_d = np.minimum(riv_d, dl)

print("3 seafloor")
dist_sea = ndimage.distance_transform_edt(~land) / S
a_sea = np.exp(-range_d / 22.0)
size = ndimage.maximum_filter(np.where(land, dist_in, 0), size=int(60 * S))   # how big the nearby landmass is
size = ndimage.grey_dilation(size, size=int(20 * S))
shelf_w = (3 + 15 * (1 - a_sea) + 12 * smooth((lat_a - 55) / 20)) * np.clip(size / 25, 0.15, 1)  # wide on passive and polar coasts, narrow round small islands
depth = np.where(dist_sea < shelf_w, 8 + 132 * (dist_sea / np.maximum(shelf_w, 1)) ** 1.3,
                 140 + 3860 * smooth((dist_sea - shelf_w) / 7))
depth += 260 * NZ.fbm(ux / 30, uy / 30, 21, octaves=5) * smooth((dist_sea - shelf_w) / 7)
trench = np.exp(-((dist_sea - shelf_w - 9) / 3.5) ** 2) * np.clip((a_sea - 0.45) / 0.4, 0, 1)
depth += 3200 * trench
ridge = np.exp(-(line_dist(RIDGE) / 16) ** 2) * (0.6 + 0.4 * NZ.ridged(ux / 9, uy / 9, 31, octaves=4))
depth -= 1900 * ridge * smooth((dist_sea - 20) / 20)
rocks = NZ.fbm(ux / 2.5, uy / 2.5, 41, octaves=3)
cove = blob(240, 286, 14)
depth = np.where(cove > 0.25, np.minimum(depth, 3 + 30 * np.maximum(0, -rocks) + 40 * (1 - cove)), depth)
depth = np.maximum(depth, 2)

print("4 climate")
elev_km = np.where(land, elev, 0) / 1000.0
temp = 28 - 47 * (lat_a / 90) ** 1.35 - 6.5 * elev_km
p_lat = 2300 * np.exp(-(LAT / 11) ** 2) + 1150 * np.exp(-((lat_a - 50) / 13) ** 2) + 230 - 180 * np.exp(-((lat_a - 27) / 8) ** 2)
# winds: trade winds blow toward the west below 30 degrees, westerlies toward the east from 30 to 60,
# polar easterlies toward the west above 60; carry moisture along each row
sub = 2
el_s, land_s = elev[::sub, ::sub], land[::sub, ::sub]
lat_s = lat_a[::sub, ::sub]
hh_, ww_ = el_s.shape
east = (lat_s[:, 0] >= 30) & (lat_s[:, 0] < 60)                 # wind blows toward +x (west to east)
moist = np.zeros((hh_, ww_), np.float32)
rain = np.zeros((hh_, ww_), np.float32)
M = np.ones(hh_, np.float32)
for step in range(2 * ww_):  # two passes so moisture wraps around the globe
    j = step % ww_
    col = np.where(east, j, ww_ - 1 - j)
    prev = np.where(east, (col - 1) % ww_, (col + 1) % ww_)
    rr = np.arange(hh_)
    e1, e0, L = el_s[rr, col], el_s[rr, prev], land_s[rr, col]
    up = np.maximum(0, e1 - e0)
    r_here = np.where(L, M * (0.010 + 0.0016 * up), 0.0)
    M = np.where(L, np.maximum(0, M - r_here) * 0.996, np.minimum(1, M + 0.06))
    if step >= ww_:
        moist[rr, col] = M
        rain[rr, col] = r_here
moist = ndimage.zoom(moist, sub, order=1)[:h, :w]
rain = ndimage.zoom(rain, sub, order=1)[:h, :w]
precip = p_lat * (0.3 + 0.9 * moist) + 60000 * rain
precip = ndimage.gaussian_filter(precip, (9 * S, 3 * S))  # soften the edges between wind belts

print("5 rivers")
q = 4  # hydrology on a coarser grid
eq, lq = ndimage.zoom(elev, 1 / q, order=1), ndimage.zoom(land.astype(float), 1 / q, order=0) > 0.5
eq = eq + 25 * ndimage.zoom(NZ.fbm(ux / 6, uy / 6, 61, octaves=4), 1 / q, order=1)  # break up flats so rivers meander
pq = ndimage.zoom(precip, 1 / q, order=1)
H, Wq = eq.shape
filled = np.where(lq, np.inf, eq * 0 - 1)
done = ~lq
heap = []
nb = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]
edge = lq & ndimage.binary_dilation(~lq)
for i, j in zip(*np.nonzero(edge)):
    filled[i, j] = eq[i, j]
    done[i, j] = True
    heapq.heappush(heap, (eq[i, j], i, j))
while heap:  # priority flood: every depression filled to its spill point, so water always finds the sea
    e, i, j = heapq.heappop(heap)
    for di, dj in nb:
        a, b = i + di, (j + dj) % Wq
        if 0 <= a < H and not done[a, b]:
            done[a, b] = True
            filled[a, b] = max(eq[a, b], e + 0.01 + 0.5 * ((a * 7919 + b * 104729) % 97) / 97)
            heapq.heappush(heap, (filled[a, b], a, b))
order = np.argsort(-np.where(lq, filled, -1), axis=None)
acc = np.where(lq, pq / 1000.0, 0).astype(np.float64).ravel()
fl = np.where(lq, filled, -5).ravel()
down = -np.ones(H * Wq, np.int64)
for idx in order:
    if fl[idx] < 0:
        break
    i, j = divmod(int(idx), Wq)
    best, bi = fl[idx], -1
    for di, dj in nb:
        a, b = i + di, (j + dj) % Wq
        if 0 <= a < H:
            v = fl[a * Wq + b] if lq[a, b] else -1.0
            if v < best:
                best, bi = v, a * Wq + b
    down[idx] = bi
    if bi >= 0:
        acc[bi] += acc[idx]
acc = acc.reshape(H, Wq)
acc_full = ndimage.zoom(acc, q, order=1)[:h, :w]
river = land & (acc_full > 35)
# rivers carve valleys; then the sea rises a little and drowns the river mouths (estuaries, rias)
carve = np.clip(np.log1p(acc_full) * 18, 0, 160) * land
elev2 = elev - carve
land2 = land & (elev2 > 22)
drowned = land & ~land2

print("6 biomes")
P, T = precip, temp
biome = np.full((h, w), "", object)
names = ["ice", "tundra", "taiga", "cold desert", "grassland", "temperate forest", "temperate rainforest",
         "hot desert", "savanna", "tropical seasonal forest", "tropical rainforest", "alpine", "wetland", "river farmland"]
cols = {"ice": (240, 244, 247), "tundra": (190, 196, 170), "taiga": (96, 124, 96), "cold desert": (200, 188, 150),
        "grassland": (196, 196, 120), "temperate forest": (110, 150, 80), "temperate rainforest": (70, 130, 90),
        "hot desert": (226, 200, 140), "savanna": (200, 180, 100), "tropical seasonal forest": (120, 160, 70),
        "tropical rainforest": (50, 120, 60), "alpine": (160, 150, 140), "wetland": (100, 140, 120), "river farmland": (90, 160, 60)}
code = np.zeros((h, w), np.int16)


def setb(mask_, name):
    code[mask_] = names.index(name) + 1


setb(land2 & (T < -8), "ice")
setb(land2 & (T >= -8) & (T < -1), "tundra")
setb(land2 & (T >= -1) & (T < 5) & (P >= 300), "taiga")
setb(land2 & (T >= -1) & (T < 5) & (P < 300), "tundra")
tmp = land2 & (T >= 5) & (T < 19)
setb(tmp & (P < 280), "cold desert")
setb(tmp & (P >= 280) & (P < 650), "grassland")
setb(tmp & (P >= 650) & (P < 1700), "temperate forest")
setb(tmp & (P >= 1700), "temperate rainforest")
hot = land2 & (T >= 19)
setb(hot & (P < 300), "hot desert")
setb(hot & (P >= 300) & (P < 1000), "savanna")
setb(hot & (P >= 1000) & (P < 2100), "tropical seasonal forest")
setb(hot & (P >= 2100), "tropical rainforest")
setb(land2 & (elev2 > 2600) & (T > -8), "alpine")
slope = np.hypot(*np.gradient(ndimage.gaussian_filter(elev2, 2))) * S
setb(land2 & (elev2 < 60) & (slope < 6) & (acc_full > 15), "wetland")
dry = np.isin(code, [names.index(nm) + 1 for nm in ("hot desert", "savanna", "grassland", "cold desert")])
setb(land2 & dry & (riv_d < 4.5 + 3 * smooth((120 - ux) / 12)), "river farmland")  # flood plain, wider at the delta

print("render")
lx, ly = np.gradient(ndimage.gaussian_filter(np.where(land2, elev2, 0), 1.2))
shade = np.clip(1.0 + (-lx * 0.7 - ly * 0.7) * 0.004 * S, 0.55, 1.35)
ice_sea = (~land2) & ((lat_a > 80 + 4 * NZ.fbm(ux / 20, uy / 20, 51, octaves=6, gain=0.7)))
img = np.zeros((h, w, 3), np.float32)
dep = np.where(land2, 0, depth)
sea_c = np.stack([np.interp(dep, [0, 60, 140, 600, 3000, 5500, 7500], c) for c in
                  ([186, 160, 130, 70, 40, 30, 22], [228, 214, 196, 140, 100, 78, 60], [232, 226, 220, 196, 168, 140, 120])], -1)
e2 = np.where(land2, elev2, 0)
land_c = np.stack([np.interp(e2, [0, 200, 600, 1200, 2000, 3000, 4200], c) for c in
                   ([120, 150, 190, 186, 160, 196, 248], [160, 176, 190, 160, 140, 190, 248], [96, 110, 130, 120, 120, 186, 250])], -1)
land_c *= shade[..., None]
img = np.where(land2[..., None], land_c, sea_c)
img[drowned] = sea_c[drowned] * 0.95
img[ice_sea] = [238, 243, 247]
img[land2 & (T < -8)] = [244, 247, 250]
img[river & land2] = [70, 120, 170]
img[land2 & (riv_d < 1.0)] = [70, 120, 170]
coast = land2 & ~ndimage.binary_erosion(land2)
img[coast] = img[coast] * 0.55
font = ImageFont.truetype("DejaVuSans.ttf", int(5.5 * S)) if Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf").exists() else ImageFont.load_default()


def labels(im):
    dr_ = ImageDraw.Draw(im)
    for nm, (x, y) in CITIES.items():
        X, Y = (x - X0) * S, (y - Y0) * S
        dr_.ellipse([X - 2.2 * S, Y - 2.2 * S, X + 2.2 * S, Y + 2.2 * S], fill=(30, 30, 30), outline=(255, 255, 255))
        dr_.text((X + 3 * S, Y - 3 * S), nm, fill=(25, 25, 25), font=font, stroke_width=2, stroke_fill=(255, 255, 255))
    return im


labels(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))).save(OUT / "physical.png")
WEB = HERE.parent.parent / "wireframes-rpg"  # unlabelled copies for the world map wireframe
WEB.mkdir(exist_ok=True)
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((1200, 750), Image.LANCZOS).save(WEB / "world-physical.jpg", quality=84)
bimg = np.array(sea_c, np.float32)
for i, nm in enumerate(names):
    bimg[code == i + 1] = cols[nm]
bimg[river & land2] = [70, 120, 170]
bimg[land2 & (riv_d < 1.0)] = [70, 120, 170]
img[land2 & (riv_d < 1.0)] = [70, 120, 170]
bimg[ice_sea] = [238, 243, 247]
bimg[land2] = bimg[land2] * (0.8 + 0.2 * shade[land2][:, None])
Image.fromarray(np.clip(bimg, 0, 255).astype(np.uint8)).resize((1200, 750), Image.LANCZOS).save(WEB / "world-biomes.jpg", quality=84)
bim = labels(Image.fromarray(np.clip(bimg, 0, 255).astype(np.uint8)))
leg = Image.new("RGB", (bim.width, int(26 * S)), (250, 250, 248))
dl = ImageDraw.Draw(leg)
for i, nm in enumerate(names):
    X, Y = 6 * S + (i % 7) * 90 * S, 3 * S + (i // 7) * 11 * S
    dl.rectangle([X, Y, X + 7 * S, Y + 7 * S], fill=cols[nm], outline=(80, 80, 80))
    dl.text((X + 9 * S, Y), nm, fill=(30, 30, 30), font=font)
out = Image.new("RGB", (bim.width, bim.height + leg.height))
out.paste(bim, (0, 0))
out.paste(leg, (0, bim.height))
out.save(OUT / "biomes.png")


def ramp(v, lo, hi, c0, c1, c2):
    t = np.clip((v - lo) / (hi - lo), 0, 1)[..., None]
    a, b_, c = map(np.array, (c0, c1, c2))
    return np.where(t < .5, a + (b_ - a) * t * 2, b_ + (c - b_) * (t - .5) * 2)


tim = ramp(np.where(land2, T, T + 3), -25, 30, (60, 90, 200), (240, 240, 220), (200, 50, 40))
pim = ramp(np.log10(np.maximum(P, 50)), np.log10(100), np.log10(4000), (210, 170, 90), (230, 230, 210), (40, 110, 70))
tim[~land2] *= 0.75
pim[~land2] *= 0.75
small = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).resize((w // 2, h // 2))
cl = Image.new("RGB", (w, h // 2 + int(10 * S)), (250, 250, 248))
cl.paste(small(tim), (0, int(10 * S)))
cl.paste(small(pim), (w // 2, int(10 * S)))
ImageDraw.Draw(cl).text((4 * S, 2 * S), "temperature (blue cold, red hot)", fill=(30, 30, 30), font=font)
ImageDraw.Draw(cl).text((w // 2 + 4 * S, 2 * S), "rainfall (tan dry, green wet)", fill=(30, 30, 30), font=font)
cl.save(OUT / "climate.png")

print(f"{'city':18s} lat   temp C  rain mm  elev m  biome")
for nm, (x, y) in CITIES.items():
    i, j = int((y - Y0) * S), int((x - X0) * S)
    if not land2[i, j]:  # a coastal city: read the nearest land
        ii, jj = np.nonzero(land2[max(0, i - 15):i + 16, max(0, j - 15):j + 16])
        if len(ii):
            k_ = np.argmin((ii - 15) ** 2 + (jj - 15) ** 2); i, j = max(0, i - 15) + ii[k_], max(0, j - 15) + jj[k_]
    bn = names[code[i, j] - 1] if code[i, j] else ("sea" if not land2[i, j] else "?")
    print(f"{nm:18s} {LAT[i, j]:5.0f} {T[i, j]:7.1f} {P[i, j]:8.0f} {elev2[i, j]:7.0f}  {bn}")

# Layers for other tools (grime.py, the world map wireframe): every 4th cell, so the file stays small.
np.savez_compressed(OUT / "layers.npz", land=land2[::4, ::4], temp=T[::4, ::4].astype(np.float32),
                    elev=elev2[::4, ::4].astype(np.float32), lat=LAT[::4, ::4].astype(np.float32),
                    river=(river & land2)[::4, ::4], step=4 / S, x0=X0, y0=Y0)
