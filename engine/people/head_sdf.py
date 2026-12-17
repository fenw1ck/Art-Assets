"""The human head as a sculpted distance field (owner, 16 Dec 2026: "more detailed in the face").

The head is built the way a skull is: a round cranium; a brow ridge above the eyes; cheekbones and the
zygomatic arches back to the ears; the upper jaw under the nose; the jawbone (ramus, angle and body) to a
chin; eye sockets with lids around the eyeballs; a nose whose bridge rises between the eyes (the nasion)
to the brow; lips with a cupid's bow, a philtrum and a mouth line; ears. Each is a simple shape and they
are blended smoothly (smooth union), then the surface is taken with marching cubes.

Coordinates are metres relative to the head's centre (the skull's ball, at the eye line): +y forward
(the face), +z up, +x the figure's left. Proportions follow Loomis: the face in thirds (hairline to brow,
brow to the base of the nose, nose to chin); the eyes halfway down the head, an eye's width apart; the
brows a little over two centimetres above the eye's centre; the mouth a third of the way from nose to chin.

Variants (the chin round, square or V; the lips plain, full or wide) are the same field with other
measurements, so blend shapes are made by moving the base surface onto the variant's surface.
"""
import numpy as np

# --- landmarks (m, from the head's centre) --------------------------------------------------------------
# The look (owner, 16 Dec 2026): a classic RPG's handsome heroes in a stylized 3D way: soft bones, big
# sweet eyes, a small nose and mouth, a face that reads its expression from afar. So the eyes are larger
# and lower than life, the lower face shorter, the bones under softer flesh.
EYE = np.array([0.0345, 0.068, -0.010])     # eyeball centre (right eye; mirrored)
EYE_R = 0.0152
BROW_Z = 0.019                              # brow line
NOSE_BASE_Z = -0.041
MOUTH_Z = -0.0615
CHIN_Z = -0.106
CRANIUM_C = np.array([0.0, -0.012, 0.025])
CRANIUM_R = np.array([0.076, 0.098, 0.094])

CHINS = {
    #          gonion (jaw angle)       chin end of jaw body     chin balls (x offsets)  r_chin  r_angle
    "round":  ((0.050, 0.004, -0.070), (0.013, 0.073, -0.097), (0.0,),                0.0135, 0.0110),
    "square": ((0.054, 0.006, -0.075), (0.017, 0.073, -0.099), (-0.006, 0.006),       0.0135, 0.0120),
    "v":      ((0.045, 0.004, -0.064), (0.006, 0.075, -0.098), (0.0,),                0.0100, 0.0098),
}
LIPS = {
    #          upper (x, y, z radii)        lower                    x spread
    "plain": ((0.0140, 0.0052, 0.0038), (0.0155, 0.0060, 0.0047), 1.0),
    "full":  ((0.0145, 0.0066, 0.0052), (0.0160, 0.0076, 0.0064), 1.0),
    "wide":  ((0.0175, 0.0052, 0.0036), (0.0195, 0.0060, 0.0043), 1.22),
}
LIP_Y = 0.0855                               # how far forward the lips sit


# --- shapes -----------------------------------------------------------------------------------------------
def length(p):
    return np.sqrt((p * p).sum(-1))


def sphere(p, c, r):
    return length(p - c) - r


def ellipsoid(p, c, r):
    q = (p - c) / r
    k0 = length(q)
    k1 = length(q / r)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def cone(p, a, b, ra, rb):
    """A capsule whose radius runs from ra at a to rb at b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ba = b - a
    t = np.clip(((p - a) * ba).sum(-1) / (ba @ ba), 0.0, 1.0)
    return length(p - a - t[..., None] * ba) - (ra + (rb - ra) * t)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def mirror(p):
    """Fold the left half onto the right, so shapes are written once."""
    q = p.copy()
    q[..., 0] = np.abs(q[..., 0])
    return q


def bent(p, k=9.0):
    """The mouth follows the curve of the teeth: points further from the middle are moved forward."""
    q = p.copy()
    q[..., 1] = q[..., 1] + k * q[..., 0] ** 2
    return q


# --- parts ------------------------------------------------------------------------------------------------
def lips(p, kind="plain"):
    up, lo, spread = LIPS[kind]
    q = bent(p)
    m = mirror(q)
    # upper lip: two halves meeting in a dip at the top (the cupid's bow), a small tubercle in the middle
    u = ellipsoid(m, np.array([0.0062 * spread, LIP_Y, MOUTH_Z + 0.0042]), np.array(up))
    u = smin(u, sphere(q, np.array([0.0, LIP_Y + 0.0028 + (up[1] - 0.0052), MOUTH_Z + 0.0016]), 0.0027), 0.003)
    l = ellipsoid(q, np.array([0.0, LIP_Y - 0.0012, MOUTH_Z - 0.0046]), np.array(lo))
    d = smin(u, l, 0.0015)
    # the mouth line between them, and the corners tucked in
    d = smax(d, -ellipsoid(q, np.array([0.0, LIP_Y + 0.006, MOUTH_Z]), np.array([0.021 * spread, 0.012, 0.0007])), 0.0012)
    return d


def cranium(p):
    """The skull's ball alone (the hair caps are laid over it)."""
    return smin(ellipsoid(p, CRANIUM_C, CRANIUM_R), sphere(p, np.array([0.0, -0.020, 0.038]), 0.077), 0.02)


def head(p, chin="round", lip="plain", with_lips=True):
    m = mirror(p)
    # cranium: a ball, flattened underneath at the level of the ears
    d = cranium(p)
    d = smax(d, -(p[..., 2] + 0.045), 0.025)
    # the face's middle (under the eyes, beside the nose) and the upper jaw under the nose
    d = smin(d, ellipsoid(p, np.array([0.0, 0.038, -0.026]), np.array([0.052, 0.044, 0.036])), 0.016)
    d = smin(d, ellipsoid(p, np.array([0.0, 0.054, -0.058]), np.array([0.030, 0.032, 0.021])), 0.014)
    # brow ridge: soft, a gentle shelf for the brows
    d = smin(d, cone(m, (0.0, 0.077, BROW_Z - 0.004), (0.048, 0.058, BROW_Z + 0.001), 0.0075, 0.0045), 0.02)
    # cheekbones and the arches back to the ears, under soft flesh
    d = smin(d, ellipsoid(m, np.array([0.045, 0.048, -0.022]), np.array([0.022, 0.026, 0.016])), 0.02)
    d = smin(d, cone(m, (0.050, 0.044, -0.018), (0.066, 0.002, -0.018), 0.0055, 0.005), 0.014)
    # the jawbone: ramus up to the ear, the angle, the body to the chin, and the chin
    g, c, balls, rc, ra = CHINS[chin]
    d = smin(d, cone(m, (0.058, -0.004, -0.028), g, 0.010, ra), 0.016)
    d = smin(d, cone(m, g, c, ra, 0.011), 0.016)
    for bx in balls:
        d = smin(d, sphere(p, np.array([bx, 0.076, CHIN_Z + 0.012]), rc), 0.012)
    d = smin(d, ellipsoid(p, np.array([0.0, 0.054, -0.080]), np.array([0.026, 0.028, 0.016])), 0.012)
    # soft flesh over it all: round cheeks down to the jawline, so the bones only show gently
    tissue = ellipsoid(p, np.array([0.0, 0.034, -0.042]), np.array([0.062, 0.056, 0.060]))
    jawline = -(p[..., 2] + 0.074 + 0.43 * p[..., 1]) / 1.089     # above the line from the jaw's angle to the chin
    d = smin(d, smax(tissue, jawline, 0.010), 0.022)
    # neck (cut flat underneath; the body's neck takes over)
    d = smin(d, cone(p, (0.0, -0.018, -0.060), (0.0, -0.026, -0.170), 0.050, 0.054), 0.016)
    d = smax(d, -(p[..., 2] + 0.145), 0.002)
    # eye sockets, then the lids round the big eyeballs with a wide, open almond (outer corner a little higher)
    e = EYE
    d = smax(d, -sphere(m, e + np.array([0.0, 0.004, 0.0]), 0.0156), 0.009)
    r = length(m - e)
    ax = m[..., 0] - e[0]
    az = m[..., 2] - e[2] - 0.0012 * ax / 0.014
    b = np.where(az > 0, 0.0088, 0.0068)
    opening = (np.sqrt((ax / 0.0146) ** 2 + (az / b) ** 2) - 1.0) * 0.004
    # the lids rest on the eyeball: thin at their edge, thicker away from it
    thick = 0.0008 + np.clip(opening * 1.2, 0.0, 0.0032)
    lid = np.maximum(np.maximum(r - (EYE_R + 0.0004 + thick), (EYE_R + 0.0003) - r), (e[1] - 0.003) - m[..., 1])
    lid = np.maximum(lid, -opening)
    d = smin(d, lid, 0.003)
    # the crease of the upper lid
    d = smax(d, -ellipsoid(m, e + np.array([0.0, 0.0128, 0.0108]), np.array([0.0135, 0.003, 0.0006])), 0.0018)
    # nose: small and soft; the bridge rises between the eyes to the brow; a button tip, the wings, nostrils
    nose = cone(p, (0.0, 0.077, 0.004), (0.0, 0.094, -0.028), 0.0048, 0.0056)
    nose = smin(nose, sphere(p, np.array([0.0, 0.0950, -0.0325]), 0.0074), 0.006)
    nose = smin(nose, sphere(m, np.array([0.0105, 0.0855, -0.0375]), 0.0060), 0.005)
    nose = smin(nose, ellipsoid(p, np.array([0.0, 0.084, -0.020]), np.array([0.0090, 0.011, 0.017])), 0.006)
    nose = smin(nose, ellipsoid(p, np.array([0.0, 0.090, -0.0390]), np.array([0.0050, 0.0060, 0.0036])), 0.003)
    d = smin(d, nose, 0.007)
    d = smax(d, -ellipsoid(m, np.array([0.0055, 0.0905, -0.0415]), np.array([0.0024, 0.0034, 0.0018])), 0.0012)
    # philtrum: a shallow groove from the nose to the lip
    d = smax(d, -cone(p, (0.0, 0.0868, NOSE_BASE_Z - 0.003), (0.0, 0.0874, MOUTH_Z + 0.0078), 0.0016, 0.0021), 0.0016)
    # lips; the skin wraps them (the lips' own mesh shows the colour)
    if with_lips:
        d = smin(d, lips(p, lip), 0.0028)
        d = smax(d, -ellipsoid(bent(p), np.array([0.0, LIP_Y + 0.006, MOUTH_Z]), np.array([0.021 * LIPS[lip][2], 0.012, 0.0007])), 0.0012)
        d = smax(d, -sphere(m, np.array([0.0178 * LIPS[lip][2], LIP_Y - 0.003, MOUTH_Z + 0.0008]), 0.002), 0.002)
    # ears: joined to the head along their front edge, the back standing out from the skull and the top
    # leaning back; the rim (helix), the bowl (concha), the hollow inside the rim and the lobe
    q = m - np.array([0.069, -0.012, -0.014])
    cy, sy = np.cos(0.40), np.sin(0.40)          # yaw: the back edge away from the head
    x1, y1 = q[..., 0] * cy + q[..., 1] * sy, -q[..., 0] * sy + q[..., 1] * cy
    ct, st = np.cos(0.22), np.sin(0.22)          # tilt: the top leaning back
    y2, z2 = y1 * ct + q[..., 2] * st, -y1 * st + q[..., 2] * ct
    q = np.stack([x1, y2, z2], -1)
    ear = ellipsoid(q, np.array([0.0, 0.0, 0.003]), np.array([0.0062, 0.0150, 0.0255]))
    ear = smin(ear, sphere(q, np.array([0.0005, 0.002, -0.021]), 0.0068), 0.004)
    ear = smax(ear, -ellipsoid(q, np.array([0.0060, 0.003, -0.004]), np.array([0.0050, 0.0075, 0.0095])), 0.0018)
    ear = smax(ear, -ellipsoid(q, np.array([0.0058, -0.002, 0.011]), np.array([0.0028, 0.0078, 0.0105])), 0.0014)
    d = smin(d, ear, 0.0045)
    return d


# --- surfaces ---------------------------------------------------------------------------------------------
def surface(fn, lo, hi, step):
    """Marching cubes over the box lo..hi; returns vertices (n, 3) and triangles (m, 3)."""
    from skimage.measure import marching_cubes
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    axes = [np.arange(lo[i], hi[i] + step, step) for i in range(3)]
    X, Y, Z = np.meshgrid(*axes, indexing="ij")
    P = np.stack([X, Y, Z], -1)
    vol = np.empty(X.shape, np.float32)
    for i in range(X.shape[0]):                   # a slab at a time keeps memory small
        vol[i] = fn(P[i])
    v, f, _n, _ = marching_cubes(vol, 0.0, spacing=(step, step, step))
    v += lo
    return v, f[:, ::-1].copy()                  # outward-facing winding


def gradient(fn, p, h=0.0003):
    g = np.zeros_like(p)
    for i in range(3):
        o = np.zeros(3)
        o[i] = h
        g[:, i] = (fn(p + o) - fn(p - o)) / (2 * h)
    return g


def project(fn, p, steps=8):
    """Move points onto fn's surface along its gradient (for blend shapes and for laying things on skin)."""
    p = np.array(p, float)
    for _ in range(steps):
        g = gradient(fn, p)
        n = g / np.maximum(length(g)[:, None], 1e-9)
        p = p - fn(p)[:, None] * n
    return p


HEAD_BOX = ((-0.088, -0.118, -0.146), (0.088, 0.122, 0.124))
LIP_BOX = ((-0.030, 0.070, -0.076), (0.030, 0.100, -0.050))
