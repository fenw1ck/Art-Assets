"""Balance RPG world map prototype (8 Dec 2026). Usage: python3 tools/worldmap/coast.py [px_per_unit=4] [max_wiggle=7] [roughness=0.66]

Coastlines from a height field: the land is wherever height > sea level.

Height = smooth signed distance from the rough continent outline (the designer's shape)
       + fractal noise (fBm: many octaves, each half the size of the last)
then the sample position itself is pushed around by more noise (domain warping), which
bends bays and headlands instead of only roughening them. Roughness varies by coast type:
rocky and glacial coasts (fractal dimension about 1.3) get more energy in the small
octaves than sedimentary ones (marsh, estuary: close to 1.0).
"""
import math, random, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import noise as NZ
OUT = HERE / 'out'
OUT.mkdir(exist_ok=True)
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

exec(open(HERE / 'outline.py').read().split("def isl")[0].split("def cren")[0])
exec("W=" + open(HERE / 'outline.py').read().split("W=")[1].split("\nE=")[0])
exec("E=" + open(HERE / 'outline.py').read().split("E=")[1].split("\nB=")[0])
exec("U=" + open(HERE / 'outline.py').read().split("U=")[1].split("\ndef isl")[0])
B = [(232, 62), (268, 62), (268, 126), (252, 130), (232, 126)]
S = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0  # pixels per map unit
X0, Y0, X1, Y1 = 20, 30, 660, 430
w, h = int((X1 - X0) * S), int((Y1 - Y0) * S)
rng = np.random.default_rng(7)


def to_px(pts):
    return [((x - X0) * S, (y - Y0) * S) for x, y in pts]


def isl(cx, cy, r, s):
    return [(cx + r * math.cos(a) * (1 + .3 * math.sin(3 * a + s)), cy + r * .7 * math.sin(a)) for a in [i * math.pi / 6 for i in range(12)]]


mask = Image.new("L", (w, h), 0)
d = ImageDraw.Draw(mask)
for poly in (W, E, B, U, isl(418, 140, 9, 1), isl(424, 330, 8, 2), isl(634, 352, 6, 3)):
    d.polygon(to_px(poly), fill=255)
# Pirate's Cove: a crescent
cx, cy, R1, R2 = 248, 283, 12, 8
cres = Image.new("L", (w, h), 0)
dc = ImageDraw.Draw(cres)
dc.ellipse([((cx - R1) - X0) * S, ((cy - R1) - Y0) * S, ((cx + R1) - X0) * S, ((cy + R1) - Y0) * S], fill=255)
dc.ellipse([((cx - 5 - R2) - X0) * S, ((cy - R2) - Y0) * S, ((cx - 5 + R2) - X0) * S, ((cy + R2) - Y0) * S], fill=0)
m = (np.asarray(mask) > 0) | (np.asarray(cres) > 0)

# signed distance in map units (+ inland, - at sea)
sd = (ndimage.distance_transform_edt(m) - ndimage.distance_transform_edt(~m)) / S


def fbm(shape, base_cells, octaves, gain_field, seed):
    """Fractal noise: each octave doubles the frequency and is scaled by gain^k (gain may vary by place)."""
    r = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    amp = np.ones(shape, np.float32)
    cells = base_cells
    for k in range(octaves):
        gh, gw = max(2, int(shape[0] * cells / shape[1])), cells
        g = r.standard_normal((gh + 3, gw + 3)).astype(np.float32)
        up = ndimage.zoom(g, (shape[0] / gh, shape[1] / gw), order=3)[:shape[0], :shape[1]]
        if up.shape != shape:
            up = np.pad(up, ((0, shape[0] - up.shape[0]), (0, shape[1] - up.shape[1])), mode="edge")
        out += amp * up
        amp = amp * gain_field
        cells *= 2
        if cells > shape[1] / 1.5:
            break
    return out


yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
ux, uy = xx / S + X0, yy / S + Y0  # map units


def blob(cx, cy, r):
    return np.exp(-((ux - cx) ** 2 + (uy - cy) ** 2) / (2 * r * r))


# coast type -> roughness (gain per octave). 0.5 ~ D 1.0-1.1 (sediment); 0.62+ ~ D 1.3 (rock, fjord)
gain = np.full((h, w), float(sys.argv[3]) if len(sys.argv) > 3 else 0.66, np.float32)
gain += 0.10 * np.clip((120 - uy) / 60, 0, 1)                  # glaciated north: fjords
gain += 0.09 * blob(245, 285, 22)                                # Pirate's Cove rocky shallows
gain += 0.06 * blob(100, 165, 30)                                # Acorn's rocky finger
gain -= 0.10 * blob(214, 274, 16)                                # the marsh: soft sediment
gain -= 0.08 * blob(290, 282, 18)                                # Tidal's estuary
gain -= 0.05 * blob(120, 275, 25)                                # Cotyledon's farm coast
gain += 0.05 * np.clip((uy - 340) / 60, 0, 1)                    # southern polar coasts
gain = np.clip(gain, 0.5, 0.8)

oct_n = int(math.log2(w / 6)) + 1
# domain warp: bend the sample position (bays, headlands, drowned valleys)
m_land_w = ndimage.maximum_filter(ndimage.distance_transform_edt(m) / S, size=int(30 * S))
m_sea_w = ndimage.maximum_filter(ndimage.distance_transform_edt(~m) / S, size=int(30 * S))
warp_amp = np.clip(np.minimum(m_land_w, m_sea_w) * 0.3, 0.5, 9.0)
wx = fbm((h, w), 12, oct_n, np.full((h, w), 0.58, np.float32), 1) * warp_amp
wy = fbm((h, w), 12, oct_n, np.full((h, w), 0.58, np.float32), 2) * warp_amp
sd_w = ndimage.map_coordinates(sd, [np.clip(yy + wy * S, 0, h - 1), np.clip(xx + wx * S, 0, w - 1)], order=1)
n = fbm((h, w), 22, oct_n, gain, 3)
# the wiggle may not be bigger than about a third of the feature it sits on (a finger of land,
# a strait, the crescent), so designed shapes survive while open coasts get the full roughness
k = int(30 * S)
land_w = ndimage.maximum_filter(ndimage.distance_transform_edt(m) / S, size=k)
sea_w = ndimage.maximum_filter(ndimage.distance_transform_edt(~m) / S, size=k)
feature = np.minimum(land_w, sea_w)
amp = np.clip(feature * 0.33, 0.6, float(sys.argv[2] if len(sys.argv) > 2 else 7))
height = np.clip(sd_w, -40, 40) + n * amp
# rocky shallows around the Cove: scattered rocks (only where shallow)
rocks = fbm((h, w), 60, 4, np.full((h, w), 0.6, np.float32), 4)
height = np.where((blob(242, 285, 18) > 0.25) & (height < 0) & (height > -14), np.maximum(height, rocks * 2.2 - 5.5), height)
land = height > 0
np.save(OUT / 'land.npy', land)

# render: ocean shades with depth (distance to land), land shaded by height, a thin darker shoreline
dist_sea = ndimage.distance_transform_edt(~land) / S
dist_land = ndimage.distance_transform_edt(land) / S
img = np.zeros((h, w, 3), np.float32)
deep, shallow = np.array([0.66, 0.79, 0.88]), np.array([0.83, 0.91, 0.94])
t = np.clip(dist_sea / 10, 0, 1)[..., None]
img[:] = shallow * (1 - t) + deep * t
lc0, lc1 = np.array([0.80, 0.86, 0.69]), np.array([0.70, 0.79, 0.58])
lt = np.clip(dist_land / 25, 0, 1)[..., None]
img = np.where(land[..., None], lc0 * (1 - lt) + lc1 * lt, img)
edge = land & (ndimage.binary_erosion(land, iterations=max(1, int(S / 3))) == 0)
img[edge] = [0.36, 0.47, 0.28]
# polar ice edges get the coastline treatment too: a height field (distance past the ice line plus
# fractal noise, warped) cut at zero, so the pack-ice margin breaks into floes and leads
ice_n = NZ.fbm(ux / 14.0, uy / 14.0, 31, octaves=9, gain=0.7) * 12.0
ice_w = NZ.fbm(ux / 45.0 + 7.1, uy / 45.0, 33, octaves=4) * 55.0
ice = ((80 + ice_w) - uy + ice_n) > 0
south = (uy - (412 + ice_w * 0.6) + ice_n * 0.8) > 0       # southern polar sea ice
ice = ice | (south & ~land)
img[ice] = [0.96, 0.975, 0.985]
Image.fromarray((img * 255).astype(np.uint8)).save(OUT / 'coast.png')
# coast length at two rulers: the coastline paradox, measured
from skimage import measure
cont = max(measure.find_contours(land.astype(float), 0.5), key=len)
def length(c, step):
    L, i = 0, 0
    while i + step < len(c):
        L += np.linalg.norm(c[i + step] - c[i]); i += step
    return L / S
print("pixels", w, h, "contour points", len(cont), "length at 1px:", round(length(cont, 1)), "at 32px:", round(length(cont, 32)), "units")
