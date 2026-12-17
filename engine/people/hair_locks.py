"""Hair as sculpted locks (owner, 16 Dec 2026: the stylized adventurer references, "the hair will also get a
glow up"): each style is a set of clumps, every clump a tapered tube that grows from the scalp, follows the
style's flow and gravity, keeps off the face and ends in a soft point. The clumps are blended lightly into
one surface (so they read as separate locks) and taken with marching cubes.

Coordinates as head_sdf: metres from the head's centre, +y the face, +z up.
"""
import math

import numpy as np

import head_sdf as S


class Volume:
    """A distance grid that shapes are blended into one at a time, each only inside its own box."""

    def __init__(self, lo, hi, step):
        self.lo, self.hi, self.step = np.asarray(lo, float), np.asarray(hi, float), step
        self.axes = [np.arange(self.lo[i], self.hi[i] + step, step) for i in range(3)]
        self.d = np.full([len(a) for a in self.axes], 1.0, np.float32)

    def add_cone(self, a, b, ra, rb, k):
        a, b = np.asarray(a, float), np.asarray(b, float)
        pad = max(ra, rb) + k + self.step
        lo = np.minimum(a, b) - pad
        hi = np.maximum(a, b) + pad
        sl = []
        for i in range(3):
            i0 = max(0, int((lo[i] - self.lo[i]) / self.step))
            i1 = min(len(self.axes[i]), int((hi[i] - self.lo[i]) / self.step) + 2)
            if i1 <= i0:
                return
            sl.append(slice(i0, i1))
        X, Y, Z = np.meshgrid(self.axes[0][sl[0]], self.axes[1][sl[1]], self.axes[2][sl[2]], indexing="ij")
        P = np.stack([X, Y, Z], -1)
        c = S.cone(P, a, b, ra, rb)
        blk = self.d[sl[0], sl[1], sl[2]]
        self.d[sl[0], sl[1], sl[2]] = S.smin(blk, c, k).astype(np.float32)

    def add_lock(self, pts, rad, k):
        """A lock as one smooth tube (its segments joined exactly, no bulges), blended into the rest."""
        pts = np.asarray(pts, float)
        pad = max(rad) + k + self.step
        lo, hi = pts.min(0) - pad, pts.max(0) + pad
        sl = []
        for i in range(3):
            i0 = max(0, int((lo[i] - self.lo[i]) / self.step))
            i1 = min(len(self.axes[i]), int((hi[i] - self.lo[i]) / self.step) + 2)
            if i1 <= i0:
                return
            sl.append(slice(i0, i1))
        X, Y, Z = np.meshgrid(self.axes[0][sl[0]], self.axes[1][sl[1]], self.axes[2][sl[2]], indexing="ij")
        P = np.stack([X, Y, Z], -1)
        c = np.full(X.shape, 1.0)
        for i in range(len(pts) - 1):
            c = np.minimum(c, S.cone(P, pts[i], pts[i + 1], rad[i], rad[i + 1]))
        blk = self.d[sl[0], sl[1], sl[2]]
        self.d[sl[0], sl[1], sl[2]] = S.smin(blk, c, k).astype(np.float32)

    def add_sphere(self, c, r, k):
        self.add_cone(c, np.asarray(c) + 1e-6, r, r, k)

    def surface(self):
        from skimage.measure import marching_cubes
        v, f, _n, _ = marching_cubes(self.d, 0.0, spacing=(self.step,) * 3)
        return v + self.lo, f[:, ::-1].copy()


def scalp_point(az, polar, lift=0.004):
    """A point on the scalp: az round the head (0 the face, +pi/2 the figure's right), polar down from the top."""
    d = np.array([math.sin(polar) * math.sin(az), math.sin(polar) * math.cos(az), math.cos(polar)])
    p = S.CRANIUM_C + d * 0.12
    p = S.project(lambda q: S.cranium(q) - lift, p[None, :])[0]
    return p


def keep_off(p, d):
    """Push a growing lock out of the skull and off the face."""
    c = S.cranium(p[None, :])[0]
    if c < 0.006:
        g = S.gradient(S.cranium, p[None, :])[0]
        g /= max(np.linalg.norm(g), 1e-9)
        p = p + g * (0.006 - c)
        d = d + g * 0.6
    if p[1] > 0.035 and p[2] < S.BROW_Z + 0.004 and abs(p[0]) < 0.075:   # the face: lean the lock out to its side
        side = 1.0 if p[0] >= 0 else -1.0
        d = d + np.array([side * 0.9, -0.5, 0.0])
        p = p + np.array([side * 0.002, -0.001, 0.0])
    return p, d / max(np.linalg.norm(d), 1e-9)


def normal(p):
    g = S.gradient(S.cranium, p[None, :])[0]
    return g / max(np.linalg.norm(g), 1e-9)


def lock(vol, root, flow, length, r0, gravity=0.0, curl=0.0, steps=9, k=0.0028, tip=0.25, phase=0.0,
         floor=None, lift=0.15, hug=0.010, flare=0.02):
    """One clump: grows from root along flow, lying along the scalp (it may stand off the skull by `hug`,
    growing by `flare` towards the tip), pulled by gravity, wound by curl."""
    n = normal(root)
    d = n * lift + np.asarray(flow, float)
    d /= np.linalg.norm(d)
    p = root.copy()
    seg = length / steps
    pts, rad = [p.copy()], [r0]
    for i in range(1, steps + 1):
        t = i / steps
        d = d + np.asarray(flow, float) * 0.25 + np.array([0.0, 0.0, -gravity]) * t
        if curl:
            side = np.cross(d, [0.0, 0.0, 1.0])
            if np.linalg.norm(side) < 1e-6:
                side = np.array([1.0, 0.0, 0.0])
            side /= np.linalg.norm(side)
            up = np.cross(side, d)
            a = phase + t * curl * 2 * math.pi
            d = d + (side * math.cos(a) + up * math.sin(a)) * 0.9
        n = normal(p)
        if p[2] > -0.035:                       # over the skull: lie along it
            d = d - n * float(d @ n) * 0.8
        d /= np.linalg.norm(d)
        p = p + d * seg
        c = S.cranium(p[None, :])[0]
        most = hug + flare * t
        if p[2] > -0.035 and c > most:
            p = p - normal(p) * (c - most)
        p, d = keep_off(p, d)
        if floor is not None and p[2] < floor(p):
            break
        pts.append(p.copy())
        rad.append(r0 * (1.0 - (1.0 - tip) * t ** 1.4) * (1.0 + 0.2 * math.sin(math.pi * t)))
    if len(pts) > 1:
        vol.add_lock(pts, rad, k)


def _rng(seed):
    return np.random.default_rng(seed)


def style(name):
    """The style's volume: short, bob, long, curls, bun, ponytail; and the fringe for the bangs hairline."""
    if name == "long":
        vol = Volume((-0.14, -0.17, -0.40), (0.14, 0.14, 0.15), 0.0016)
    elif name == "ponytail":
        vol = Volume((-0.11, -0.24, -0.26), (0.11, 0.14, 0.15), 0.0015)
    else:
        vol = Volume((-0.13, -0.17, -0.15), (0.13, 0.15, 0.16), 0.0014)
    rng = _rng(hash(name) % 1000)
    if name == "short":
        # tousled locks swept up and to one side, a few falling forward over the hairline
        for i in range(90):
            az = rng.uniform(-math.pi, math.pi)
            polar = math.acos(1 - rng.uniform(0, 1) * 1.15)
            if polar > 1.55 or (abs(az) < 0.9 and polar > 1.05):
                continue
            root = scalp_point(az, polar)
            flow = np.array([0.45, 0.85, 0.0])        # swept forward and to the figure's right
            lock(vol, root, flow, rng.uniform(0.040, 0.060), rng.uniform(0.0080, 0.0105), gravity=0.05, k=0.0035,
                 lift=0.35, hug=0.009, flare=0.010, tip=0.2)
    elif name in ("bob", "long"):
        end = -0.075 if name == "bob" else -0.33
        for i in range(90 if name == "long" else 75):
            az = rng.uniform(-math.pi, math.pi)
            polar = math.acos(1 - rng.uniform(0, 1) * 1.1)
            if polar > 1.5 or (abs(az) < 1.0 and polar > 0.75):
                continue
            root = scalp_point(az, polar)
            side = math.copysign(1.0, math.sin(az) if abs(math.sin(az)) > 1e-3 else 1.0)
            out = np.array([math.sin(az) + (side * 1.2 if math.cos(az) > 0.3 else 0.0), math.cos(az) * 0.4 - 0.35, 0.0])
            lock(vol, root, out * 0.3 + np.array([0, 0, -0.6]), lift=0.1, hug=0.008, flare=0.012, length= rng.uniform(0.75, 1.0) * (0.17 if name == "bob" else 0.40), r0=
                 rng.uniform(0.012, 0.016), gravity=0.9, steps=12 if name == "long" else 10, k=0.003, tip=0.55 if name == "long" else 0.4,
                 floor=lambda p, e=end: e)
    elif name == "curls":
        # springy curls all over, framing the face and stopping above the jaw in front
        for i in range(120):
            az = rng.uniform(-math.pi, math.pi)
            polar = math.acos(1 - rng.uniform(0, 1) * 1.2)
            if polar > 1.6 or (abs(az) < 0.85 and polar > 0.95):
                continue
            root = scalp_point(az, polar)
            out = np.array([math.sin(az), math.cos(az) * 0.5 - 0.2, 0.25])
            lock(vol, root, out * 0.6, rng.uniform(0.045, 0.07), rng.uniform(0.0075, 0.0095), gravity=0.25, hug=0.016, flare=0.02,
                 curl=1.6, steps=12, k=0.0025, tip=0.45, phase=rng.uniform(0, 6.3),
                 floor=lambda p: -0.045 if p[1] > -0.01 else -0.095)
    elif name == "bun":
        top = np.array([0.0, -0.062, 0.088])
        for i in range(70):
            az = rng.uniform(-math.pi, math.pi)
            polar = math.acos(1 - rng.uniform(0, 1) * 1.1)
            if polar > 1.5 or (abs(az) < 0.9 and polar > 1.05):
                continue
            root = scalp_point(az, polar)
            to = top - root
            lock(vol, root, to / np.linalg.norm(to) * 1.5, min(0.12, np.linalg.norm(to) * 1.05), 0.0085, k=0.003, tip=0.6)
        for i in range(9):          # the bun: a coil of thick locks
            a0 = i * 0.7
            pts = [top + np.array([0.026 * math.cos(a0 + t), -0.012 + 0.004 * math.sin(t * 2), 0.026 * math.sin(a0 + t)]) * (0.6 + 0.4 * (i / 9)) for t in np.linspace(0, 2.4, 7)]
            for a, b in zip(pts, pts[1:]):
                vol.add_cone(a, b, 0.010, 0.010, 0.004)
        vol.add_sphere(top + np.array([0.0, -0.01, 0.0]), 0.022, 0.006)
    elif name == "ponytail":
        tie = np.array([0.0, -0.105, 0.018])
        for i in range(80):
            az = rng.uniform(-math.pi, math.pi)
            polar = math.acos(1 - rng.uniform(0, 1) * 1.1)
            if polar > 1.55 or (abs(az) < 0.9 and polar > 1.05):
                continue
            root = scalp_point(az, polar)
            to = tie - root
            lock(vol, root, to / np.linalg.norm(to) * 1.5, np.linalg.norm(to) * 1.08, 0.0085, k=0.003, tip=0.7)
        vol.add_sphere(tie, 0.016, 0.004)
        for i in range(14):         # the tail: locks falling from the tie, fanning a little
            a = i / 14 * 2 * math.pi
            root = tie + np.array([0.008 * math.cos(a), -0.012, 0.008 * math.sin(a)])
            lock(vol, root, np.array([0.15 * math.cos(a), -0.9, 0.0]), rng.uniform(0.17, 0.22), 0.0095,
                 gravity=0.8, steps=12, k=0.003, tip=0.3)
    elif name == "fringe":
        # the bangs: locks from the front of the crown, falling over the forehead to the brow
        for i in range(26):
            az = rng.uniform(-0.85, 0.85)
            polar = rng.uniform(0.35, 0.8)
            root = scalp_point(az, polar)
            lock(vol, root, np.array([math.sin(az) * 0.5, 0.8, -0.2]), rng.uniform(0.07, 0.09), 0.0085,
                 gravity=0.6, k=0.003, tip=0.3, floor=lambda p: S.BROW_Z + 0.006 if abs(p[0]) < 0.06 else -0.02)
    return vol
