"""Noise toolkit (Python twin of the noise in core.js), for textures, terrain and randomised variables.

    from tools.noise import perlin, fbm, ridged, warp, vary, field

All functions take numpy arrays (or plain numbers) and are seeded, so the same seed always
gives the same result.

  perlin(x, y, seed)               Ken Perlin's gradient noise, -1..1, smooth, no blocky grid look
  fbm(x, y, seed, octaves, gain, lacunarity)
                                   fractal noise: octaves of perlin, each `lacunarity` times finer and
                                   `gain` times weaker. gain may be an array (roughness that varies by
                                   place: rocky coasts high, sandy coasts low). Roughly, gain 0.5 gives a
                                   smooth edge (fractal dimension ~1.0-1.1), 0.65+ a rocky one (~1.3)
  ridged(x, y, seed, octaves)      1 - |noise|, layered: sharp crests for mountain ranges, cracks, veins
  warp(x, y, seed, amount)         domain warping: noise sampled at a position pushed by other noise;
                                   bends shapes into bays, swirls, wood grain, marble
  vary(base, spread, key, seed)    randomise a variable: base * (1 + spread * noise), stable per key, so
                                   each plant, tile or NPC gets its own value and neighbours differ smoothly
  field(h, w, scale, ...)          a 2D noise image (0..1) for textures and masks
"""
import numpy as np

_A = np.arange(64) * (2 * np.pi / 64) + 0.0491
_G = np.stack([np.cos(_A), np.sin(_A)], 1)  # 64 gradient directions: no grid-aligned creases
_ROT = [(np.cos(a), np.sin(a)) for a in (0.0, 0.53, 1.37, 2.11, 2.83, 0.91, 1.73, 2.49, 0.27, 1.11, 1.93, 2.67)]


def _hash(xi, yi, seed):
    h = (xi.astype(np.int64) * 0x27D4EB2D) ^ (yi.astype(np.int64) * 0x165667B1) ^ ((int(seed) + 0x9E3779B9) * 0x85EBCA6B)
    h &= 0xFFFFFFFF
    h = ((h ^ (h >> 15)) * 0x2C1B3C6D) & 0xFFFFFFFF
    h = ((h ^ (h >> 12)) * 0x297A2D39) & 0xFFFFFFFF
    return ((h ^ (h >> 15)) >> 7) & 63


def _fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def perlin(x, y, seed=0):
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi

    def grad(ix, iy, dx, dy):
        g = _G[_hash(ix, iy, seed)]
        return g[..., 0] * dx + g[..., 1] * dy
    n00, n10 = grad(xi, yi, xf, yf), grad(xi + 1, yi, xf - 1, yf)
    n01, n11 = grad(xi, yi + 1, xf, yf - 1), grad(xi + 1, yi + 1, xf - 1, yf - 1)
    u, v = _fade(xf), _fade(yf)
    return (n00 + u * (n10 - n00)) + v * ((n01 + u * (n11 - n01)) - (n00 + u * (n10 - n00)))


def fbm(x, y, seed=0, octaves=6, gain=0.5, lacunarity=2.0):
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    total = np.zeros(np.broadcast(x, y).shape)
    amp = np.ones_like(total)
    norm = np.zeros_like(total)
    f = 1.0
    for i in range(octaves):
        c, s_ = _ROT[i % len(_ROT)]  # each octave turned, so lattice lines never stack up
        total += amp * perlin((x * c - y * s_) * f + 3.7 * i, (x * s_ + y * c) * f + 1.9 * i, seed + 101 * i)
        norm += amp
        amp = amp * gain
        f *= lacunarity
    return total / norm


def ridged(x, y, seed=0, octaves=6, gain=0.5, lacunarity=2.0):
    x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
    total = np.zeros(np.broadcast(x, y).shape)
    amp, f, norm = 1.0, 1.0, 0.0
    for i in range(octaves):
        c, s_ = _ROT[i % len(_ROT)]
        r = 1 - np.abs(perlin((x * c - y * s_) * f + 3.7 * i, (x * s_ + y * c) * f + 1.9 * i, seed + 101 * i))
        total += amp * r * r
        norm += amp
        amp *= gain
        f *= lacunarity
    return total / norm


def warp(x, y, seed=0, amount=4.0, octaves=5):
    qx = fbm(x, y, seed + 7, octaves)
    qy = fbm(x + 5.2, y + 1.3, seed + 13, octaves)
    return fbm(x + amount * qx, y + amount * qy, seed + 17, octaves)


def vary(base, spread, key=0.0, seed=0):
    """A variable with a stable, smooth random offset: vary(30, 0.2, plant_index) -> 24..36."""
    return base * (1 + spread * np.clip(perlin(np.asarray(key, np.float64) * 0.618 + 0.5, 0.37, seed) * 1.4, -1, 1))


def field(h, w, scale=64.0, seed=0, octaves=6, gain=0.5, kind="fbm", warp_amount=0.0):
    """A (h, w) noise image in 0..1; scale = pixels per noise cell."""
    yy, xx = np.mgrid[0:h, 0:w] / float(scale)
    if warp_amount:
        dx = warp_amount * fbm(xx, yy, seed + 3, 4)
        dy = warp_amount * fbm(xx + 9.1, yy + 4.7, seed + 5, 4)
        xx, yy = xx + dx, yy + dy
    f = {"fbm": fbm, "ridged": ridged}[kind](xx, yy, seed, octaves, gain)
    return (f - f.min()) / max(float(f.max() - f.min()), 1e-9)


if __name__ == "__main__":  # quick look: python3 tools/noise.py -> tools/noise-sheet.png
    from PIL import Image
    tiles = [field(160, 160, 40, 1), field(160, 160, 40, 1, gain=0.68), field(160, 160, 40, 2, kind="ridged"),
             field(160, 160, 40, 3, warp_amount=1.2), field(160, 160, 8, 4, octaves=3)]
    sheet = np.concatenate([t for t in tiles], 1)
    Image.fromarray((sheet * 255).astype(np.uint8)).save("tools/noise-sheet.png")
    print("perlin range", float(perlin(np.random.rand(10000) * 50, np.random.rand(10000) * 50).min()),
          float(perlin(np.random.rand(10000) * 50, np.random.rand(10000) * 50).max()))
    print("vary(30, .2, i):", [round(float(vary(30, .2, i)), 1) for i in range(8)])
