"""Naturalist's-plate constructors for the eight flowering garden plants.

Each plant is built from the morphology on its infocard (plant-art/garden-infocards.json,
research/subjects/plants/garden-species-dossiers-01.md). Drawing happens at 2x and is
downsampled, which gives the crisp, closed shapes and thin same-hue edges of the
naturalist's-plate style. Light comes from the upper left.

Construction rules per species (see the dossier for sources):
  nasturtium  trailing stems; alternate long-petioled PELTATE leaves (petiole joins the
              blade inside its outline, ~9 veins radiate from there); solitary axillary
              flowers on long pedicels: 2 upper petals, 3 lower fringed-claw petals, spur.
  calendula   branched from base; alternate sessile half-clasping oblong leaves;
              solitary terminal heads, 2-3 rows of 3-toothed rays, sticky phyllaries.
  pansy       low mound; crenate leaves with large PINNATIFID LEAFY STIPULES; solitary
              flowers on peduncles hooked at the top; 2 upper, 2 bearded lateral, 1 lower
              spurred petal.
  sweet_pea   climber on a cane; WINGED stem; 1 pair of leaflets + branched tendril;
              half-arrow stipules; long axillary peduncles with 1-4 papilionaceous flowers.
  cosmos      tall, airy; OPPOSITE bipinnate thread leaves; long bare peduncles; usually
              8 broad rays with truncate toothed tips; spreading calyculus bracts.
  petunia     spreading/trailing; alternate soft ovate entire leaves; solitary axillary
              funnel flowers with 5 linear calyx lobes and a 5-lobed limb.
  fuchsia     arching woody shrub; OPPOSITE toothed leaves on red petioles; pendent axillary
              flowers: ovary, red hypanthium, 4 spreading red sepals, purple petal skirt,
              8 exserted stamens, longer style.
  zinnia      upright; OPPOSITE SESSILE CLASPING 3-nerved leaves; one head per stem tip on a
              thickened neck; overlapping rays; raised conical disc ringed with yellow stars.
"""
import math
import random
from PIL import Image, ImageDraw, ImageFilter

SS = 2  # supersampling factor
PAPER = (249, 246, 231)


# ----------------------------------------------------------------- colour + geometry
def hexrgb(h, fallback=(120, 140, 90)):
    if not h or not isinstance(h, str) or len(h) != 7:
        return fallback
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def edge_of(c):
    return mix(c, (30, 40, 25), .45)


def rot(x, y, a):
    ca, sa = math.cos(a), math.sin(a)
    return x * ca - y * sa, x * sa + y * ca


def cubic(p0, p1, p2, p3, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def along(pts, t):
    """Point and unit tangent at fraction t of a polyline."""
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg) or 1
    goal = t * total
    acc = 0
    for i, s in enumerate(seg):
        if acc + s >= goal or i == len(seg) - 1:
            f = (goal - acc) / s if s else 0
            x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f
            y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f
            dx, dy = pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]
            L = math.hypot(dx, dy) or 1
            return (x, y), (dx / L, dy / L)
        acc += s
    return pts[-1], (0, -1)


def stroke(d, pts, w0, w1, col, edge=True):
    """Tapered stem: a closed polygon with a thin same-hue edge, lit on the left."""
    if len(pts) < 2:
        return
    left, right = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        w = (w0 + (w1 - w0) * i / (n - 1)) / 2
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    d.polygon(left + right[::-1], fill=col, outline=edge_of(col) if edge else None)
    # a fine highlight line on the lit side
    if w0 > 4:
        hl = [(x + (l[0] - x) * .45, y + (l[1] - y) * .45) for (x, y), l in zip(pts, left)]
        d.line(hl, fill=mix(col, (235, 238, 200), .35), width=max(1, int(w0 * .18)))


# ----------------------------------------------------------------- leaves
def _profile(shape, t):
    if shape == "ovate":
        return (t ** .55) * ((1 - t) ** .95)
    if shape == "lanceolate":
        return (t ** .5) * ((1 - t) ** 1.4)
    if shape == "elliptic":
        return math.sin(math.pi * t) ** .9
    if shape == "oblong":
        return min(1, (t / .18)) ** .7 * (1 - t ** 5) ** .8
    if shape == "obovate":
        return (t ** .9) * ((1 - t) ** .45)
    if shape == "linear":
        return min(1, t / .08) * (1 - t ** 3) ** .6
    if shape == "clasping":  # sessile with broad rounded base (zinnia, calendula upper)
        return (.55 + .45 * math.sin(math.pi * min(1, t * 1.6) / 2)) * ((1 - t) ** .8) if t > 0 else .5
    return math.sin(math.pi * t)


def leaf(d, base, angle, L, W, col, shape="ovate", margin="entire", teeth=10, depth=.08,
         veins="pinnate", nveins=5, curl=0.0, light=True):
    """Draw a simple leaf from `base` pointing along `angle` (radians, 0 = right)."""
    n = 64
    raw = [_profile(shape, i / n) for i in range(n + 1)]
    mx = max(raw) or 1
    half = []
    for i in range(n + 1):
        t = i / n
        w = raw[i] / mx * W / 2
        if margin == "serrate":
            ph = (t * teeth) % 1
            w *= 1 - depth * (1 - ph) * (t > .06)
        elif margin == "crenate":
            w *= 1 - depth * (1 - abs(math.sin(math.pi * t * teeth)) ** .6) * (t > .05)
        elif margin == "wavy":
            w *= 1 + depth * math.sin(math.pi * t * teeth)
        bend = curl * L * t * t
        half.append((t * L, w, bend))
    def P(u, v, bend):
        x, y = rot(u, v + bend, angle)
        return base[0] + x, base[1] + y
    left = [P(u, -v, b) for u, v, b in half]
    right = [P(u, v, b) for u, v, b in half]
    mid = [P(u, 0, b) for u, v, b in half]
    shade = mix(col, (24, 48, 30), .18)
    lit = mix(col, (236, 240, 190), .16)
    # which side faces the upper-left light?
    nx, ny = rot(0, -1, angle)
    upper_is_left = (nx * -.7 + ny * -.7) > 0
    d.polygon(left + right[::-1], fill=shade)
    d.polygon(left + mid[::-1], fill=lit if upper_is_left else col)
    d.polygon(mid + right[::-1], fill=col if upper_is_left else shade)
    d.line(left + right[::-1] + [left[0]], fill=edge_of(col), width=max(1, int(W * .035)))
    vein = mix(col, (230, 235, 180), .5)
    d.line(mid[1:int(n * .92)], fill=vein, width=max(1, int(W * .045)))
    if veins == "pinnate":
        for k in range(nveins):
            t = .14 + .72 * k / max(1, nveins - 1)
            i = int(t * n)
            j = min(n, i + int(n * .16))
            for side in (left, right):
                d.line([mid[i], (mid[i][0] * .3 + side[j][0] * .7, mid[i][1] * .3 + side[j][1] * .7)],
                       fill=vein, width=max(1, int(W * .02)))
    elif veins == "3-nerved":
        for side in (left, right):
            pts = [(mid[i][0] * .55 + side[i][0] * .45, mid[i][1] * .55 + side[i][1] * .45)
                   for i in range(2, int(n * .8))]
            d.line(pts, fill=vein, width=max(1, int(W * .025)))
    return mid


def peltate_leaf(d, centre, rx, ry, tilt, col, attach=(0.08, 0.1), wobble=.05, rng=None):
    """Round shield leaf seen at an angle; veins radiate from the off-centre petiole join."""
    rng = rng or random.Random(1)
    n = 72
    ph = rng.random() * 6
    pts = []
    for i in range(n):
        a = math.tau * i / n
        r = 1 + wobble * math.sin(a * 7 + ph) + .03 * math.sin(a * 13 + ph)
        x, y = rot(math.cos(a) * rx * r, math.sin(a) * ry * r, tilt)
        pts.append((centre[0] + x, centre[1] + y))
    shade = mix(col, (24, 48, 30), .14)
    lit = mix(col, (236, 240, 190), .18)
    d.polygon(pts, fill=col, outline=edge_of(col))
    # soft upper-left light: a lighter inset crescent
    inner = [(centre[0] + (x - centre[0]) * .9 - rx * .05, centre[1] + (y - centre[1]) * .9 - ry * .06) for x, y in pts]
    d.polygon(inner, fill=lit)
    lower = [(centre[0] + (x - centre[0]) * .9 + rx * .05, centre[1] + (y - centre[1]) * .9 + ry * .07) for x, y in pts]
    d.polygon(lower[n // 8: n // 2 + n // 8], fill=mix(lit, shade, .5))
    ax, ay = rot(attach[0] * rx, attach[1] * ry, tilt)
    hub = (centre[0] + ax, centre[1] + ay)
    vein = mix(col, (238, 242, 196), .6)
    for k in range(9):
        a = math.tau * k / 9 + ph * .2
        ex, ey = rot(math.cos(a) * rx * .94, math.sin(a) * ry * .94, tilt)
        e = (centre[0] + ex, centre[1] + ey)
        mid = ((hub[0] + e[0]) / 2 + (e[1] - hub[1]) * .05, (hub[1] + e[1]) / 2 - (e[0] - hub[0]) * .05)
        d.line(cubic(hub, mid, mid, e, 12), fill=vein, width=max(1, int(rx * .028)))
    r = rx * .05
    d.ellipse((hub[0] - r, hub[1] - r * .8, hub[0] + r, hub[1] + r * .8), fill=mix(col, (238, 242, 196), .7))
    return hub


# ----------------------------------------------------------------- flowers
def _petal(d, base, angle, L, W, col, tip="round", teeth=3, edge=None, sq=1.0, shape=.55):
    """Generic petal or ray in local polar terms, optionally squashed for perspective."""
    n = 30
    left, right = [], []
    prof = [((i / n) ** shape) * ((1 - i / n) ** .25) if tip == "round" else min(1, (i / n / .25)) ** .6
            for i in range(n + 1)]
    pmax = max(prof) or 1
    for i in range(n + 1):
        t = i / n
        w = prof[i] / pmax * W / 2
        u = t * L
        if tip == "toothed" and t > .93:
            u = L * (.93 + .07 * abs(math.sin(math.pi * teeth * (i / n) * 4)))
        left.append((u, -w))
        right.append((u, w))
    outline = left + right[::-1]
    if tip == "toothed":
        # truncate the tip into `teeth` small rounded teeth
        tipline = []
        for k in range(teeth * 6 + 1):
            v = -W / 2 + W * k / (teeth * 6)
            u = L * (.93 + .06 * abs(math.sin(math.pi * teeth * k / (teeth * 6))))
            tipline.append((u, v))
        outline = left[:-2] + tipline + right[::-1][2:]
    pts = []
    for u, v in outline:
        x, y = rot(u, v, angle)
        pts.append((base[0] + x, base[1] + y * sq))
    d.polygon(pts, fill=col, outline=edge or edge_of(col))
    return pts


def composite_head(d, c, R, col, disc, rng, nrays=14, rows=1, sq=.75, tilt=0.0, tip="toothed",
                   ray_w=.32, disc_r=.3, cone=False, florets=(225, 180, 60)):
    """Radiate capitulum seen three-quarter: rays radiate in the head plane, squashed by `sq`."""
    cx, cy = c
    # phyllaries peek below the rays
    for k in range(10):
        a = math.pi * (.15 + .7 * k / 9)
        x, y = rot(R * disc_r * 1.25, 0, a)
        d.ellipse((cx + x - R * .09, cy + y * sq + R * .05 - R * .07, cx + x + R * .09, cy + y * sq + R * .05 + R * .07),
                  fill=(96, 128, 70), outline=(60, 86, 48))
    for row in range(rows):
        Lr = R * (1 - .16 * row) * (1 - disc_r) + R * .02
        off = rng.random() * math.tau + row * .2
        order = sorted(range(nrays), key=lambda k: math.sin(off + math.tau * k / nrays))  # back first
        for k in order:
            a = off + math.tau * k / nrays
            back = math.sin(a) < 0
            shade = .08 + (.12 if back else 0) + row * .05
            pc = mix(col, (90, 40, 30), shade) if back else mix(col, (255, 244, 210), .06 + .02 * row)
            base = (cx + math.cos(a) * R * disc_r * .85, cy + math.sin(a) * R * disc_r * .85 * sq)
            _petal(d, base, a, Lr, R * ray_w * (1 - .1 * row), pc, tip=tip, sq=sq)
    rx, ry = R * disc_r, R * disc_r * sq
    if cone:
        d.ellipse((cx - rx, cy - ry * 1.3, cx + rx, cy + ry), fill=mix(disc, (0, 0, 0), .1), outline=edge_of(disc))
        d.ellipse((cx - rx * .62, cy - ry * 1.5, cx + rx * .62, cy + ry * .2), fill=disc)
        for k in range(16):
            a = math.tau * k / 16
            sx, sy = cx + math.cos(a) * rx * .82, cy - ry * .15 + math.sin(a) * ry * .82
            for j in range(5):
                b = a + math.tau * j / 5
                d.line([(sx, sy), (sx + math.cos(b) * R * .03, sy + math.sin(b) * R * .03)], fill=florets, width=max(1, int(R * .012)))
    else:
        d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=disc, outline=edge_of(disc))
        d.ellipse((cx - rx * .7, cy - ry * .8, cx + rx * .3, cy + ry * .1), fill=mix(disc, (255, 230, 150), .18))
        for _ in range(int(40 * disc_r / .3)):
            a, r = rng.random() * math.tau, math.sqrt(rng.random()) * .88
            x, y = cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r
            d.ellipse((x - R * .012, y - R * .012, x + R * .012, y + R * .012), fill=florets)


def bud(d, c, angle, L, W, col, green=(98, 132, 72)):
    x, y = c
    tip = (x + math.cos(angle) * L, y + math.sin(angle) * L)
    local = []
    for i in range(25):
        a = math.pi * i / 24
        u = (1 - math.cos(a)) / 2 * L
        local.append((u, math.sin(a) * W / 2 * (1 - (u / L) ** 3)))
    local = local + [(u, -v) for u, v in local[::-1]]
    pts = [rot(u, v, angle) for u, v in local]
    poly = [(x + px, y + py) for px, py in pts]
    d.polygon(poly, fill=green, outline=edge_of(green))
    d.polygon([(x + px * .5 + (tip[0] - x) * .5, y + py * .5 + (tip[1] - y) * .5) for px, py in pts], fill=col)


# ----------------------------------------------------------------- canvas
def canvas(size, rng):
    S = size * SS
    im = Image.new("RGB", (S, S), PAPER)
    d = ImageDraw.Draw(im)
    for _ in range(S * S // 2600):
        x, y = rng.randrange(S), rng.randrange(S)
        v = rng.choice((244, 247, 251))
        d.point((x, y), fill=(v, v, max(224, v - 12)))
    return im, d, S


def pot(d, S, front=False):
    cx, base = S * .5, S * .84
    pw, ph = S * .25, S * .18
    if not front:
        d.ellipse((cx - pw * .8, base + ph * .05, cx + pw * .8, base + ph * .24), fill=(220, 209, 180))
        d.polygon([(cx - pw * .55, base - ph * .8), (cx + pw * .55, base - ph * .8), (cx + pw * .42, base + ph * .2), (cx - pw * .42, base + ph * .2)],
                  fill=(188, 112, 70), outline=(112, 69, 46))
        d.polygon([(cx - pw * .55, base - ph * .8), (cx - pw * .2, base - ph * .8), (cx - pw * .17, base + ph * .2), (cx - pw * .42, base + ph * .2)],
                  fill=(202, 128, 84))
        d.ellipse((cx - pw * .58, base - ph * .9, cx + pw * .58, base - ph * .64), fill=(213, 139, 91), outline=(122, 76, 49), width=max(2, S // 300))
        d.ellipse((cx - pw * .48, base - ph * .84, cx + pw * .48, base - ph * .70), fill=(86, 67, 43))
    else:
        # front lip of the rim, drawn over stems that go down into the soil
        bbox = (cx - pw * .58, base - ph * .9, cx + pw * .58, base - ph * .64)
        d.chord(bbox, 15, 165, fill=(213, 139, 91), outline=(122, 76, 49), width=max(2, S // 300))
        d.arc((cx - pw * .48, base - ph * .84, cx + pw * .48, base - ph * .70), 20, 160, fill=(122, 76, 49), width=max(1, S // 500))
    return cx, base - ph * .77  # soil centre


def finish(im, size):
    return im.resize((size, size), Image.LANCZOS)


# ----------------------------------------------------------------- species
def nasturtium(plant, size, seed):
    rng = random.Random(seed * 31 + 7)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (111, 168, 90))
    acc = hexrgb(plant.get("accent_color"), (242, 104, 30))
    stem = (112, 150, 78)
    shoots = []
    for k, (ex, ey, c1, c2) in enumerate([(-.47, .80, (-.16, -.16), (-.42, .45)), (.48, .78, (.18, -.14), (.44, .42)),
                                          (-.36, .30, (-.12, -.28), (-.36, .10)), (.33, .26, (.10, -.30), (.34, .06)),
                                          (-.05, .14, (-.02, -.42), (-.10, .10)), (.40, .55, (.20, -.25), (.46, .25))]):
        p0 = (cx + (k - 2.5) * S * .012, sy)
        pts = cubic(p0, (cx + c1[0] * S, sy + c1[1] * S), (cx + c2[0] * S, sy - (sy / S - c2[1]) * 0 + (c2[1] - .7) * S),
                    (cx + ex * S, ey * S), 50)
        shoots.append(pts)
    leaves, flowers = [], []
    for k, pts in enumerate(shoots):
        nn = 5 + rng.randrange(2)
        for j in range(1, nn + 1):
            t = j / (nn + .4)
            (x, y), (tx, ty) = along(pts, t)
            side = 1 if (j + k) % 2 else -1  # alternate
            nx, ny = -ty * side, tx * side
            plen = S * rng.uniform(.06, .11) * (1 - .3 * t)
            hub = (x + nx * plen + tx * plen * .2, y + ny * plen - plen * .45)
            rx = S * rng.uniform(.043, .062) * (1 - .25 * t)
            leaves.append((x, y, hub, rx, rng.uniform(.62, .9), rng.uniform(-.5, .5)))
            if j in (2, 4) or (j == 3 and rng.random() < .5):
                flen = S * rng.uniform(.09, .14)
                fa = math.atan2(ny - .9, nx) + rng.uniform(-.3, .3)
                flowers.append(((x, y), (x + math.cos(fa) * flen, y + math.sin(fa) * flen), S * rng.uniform(.036, .044)))
    for pts in shoots:
        stroke(d, pts, S * .009, S * .005, stem)
    pot(d, S, front=True)
    leaves.sort(key=lambda L: L[2][1])
    for x, y, hub, rx, sq, tilt in leaves:
        stroke(d, cubic((x, y), (x, y - (y - hub[1]) * .7), hub, hub, 10), S * .0045, S * .0035, stem)
        c = (hub[0] - rx * .1, hub[1] - rx * sq * .12)
        peltate_leaf(d, c, rx, rx * sq, tilt, mix(fol, (130, 170, 100), rng.random() * .3), rng=rng)
    for base, head, r in flowers:
        stroke(d, cubic(base, (base[0], base[1] - r), (head[0], head[1] + r), head, 12), S * .004, S * .003, stem)
        _nasturtium_flower(d, head, r, acc, rng)
    return finish(im, size)


def _nasturtium_flower(d, c, r, col, rng):
    x, y = c
    face = rng.uniform(-.25, .25)
    # spur from the upper sepal, pointing back and up
    sp = cubic((x, y), (x + r * .4, y - r * .9), (x + r * 1.1, y - r * 1.5), (x + r * 1.5, y - r * 1.45), 16)
    stroke(d, sp, r * .32, r * .06, mix(col, (180, 120, 40), .35))
    for k, a in enumerate([-math.pi / 2 - .62, -math.pi / 2 + .62]):  # two upper petals
        _petal(d, (x, y), a + face, r * 1.05, r * 1.05, mix(col, (255, 210, 120), .12), shape=.9)
    for a in (math.pi / 2 - 1.2, math.pi / 2, math.pi / 2 + 1.2):  # three lower fringed petals
        pts = _petal(d, (x, y), a + face, r * .95, r * .85, col, shape=1.1)
        for j in range(5):  # fringe on the claw
            t = .18 + j * .05
            bx, by = x + math.cos(a + face) * r * t, y + math.sin(a + face) * r * t
            for s in (-1, 1):
                ex, ey = rot(0, s * r * .17, a + face)
                d.line([(bx, by), (bx + ex, by + ey)], fill=mix(col, (250, 200, 90), .3), width=1)
    for a in (-1.9, -1.25, -.6, 0, .6, 1.25, 1.9):  # dark nectar guides
        ex, ey = rot(r * .55, 0, a - math.pi / 2 + face)
        d.line([(x, y), (x + ex, y + ey)], fill=mix(col, (120, 20, 20), .55), width=max(1, int(r * .04)))
    d.ellipse((x - r * .14, y - r * .12, x + r * .14, y + r * .12), fill=(246, 210, 96))


def calendula(plant, size, seed):
    rng = random.Random(seed * 17 + 3)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (88, 139, 67))
    acc = hexrgb(plant.get("accent_color"), (238, 154, 34))
    stem = (98, 136, 74)
    tips = []
    spreads = [-.30, -.18, -.06, .07, .19, .31]
    rng.shuffle(spreads)
    for i, sp in enumerate(spreads):
        p0 = (cx + sp * S * .12, sy)
        top = (cx + sp * S * 1.05, S * rng.uniform(.17, .30))
        pts = cubic(p0, (p0[0] + sp * S * .5, sy - S * .15), (top[0] - sp * S * .1, top[1] + S * .2), top, 40)
        stroke(d, pts, S * .011, S * .006, stem)
        for j in range(6):  # alternate sessile, half-clasping leaves, narrower upward
            t = .12 + j * .13
            (x, y), (tx, ty) = along(pts, t)
            side = 1 if (j + i) % 2 else -1
            a = math.atan2(ty, tx) + side * rng.uniform(.75, 1.05)
            L = S * (.12 - .055 * t)
            leaf(d, (x, y), a, L, L * (.34 - .1 * t), mix(fol, (120, 160, 90), rng.random() * .2),
                 shape="oblong" if t < .4 else "lanceolate", margin="wavy", teeth=4, depth=.05, nveins=4)
        tips.append((top, math.atan2(*reversed(along(pts, .99)[1]))))
    pot(d, S, front=True)
    for i, (top, a) in enumerate(sorted(tips, key=lambda t: t[0][1])):
        if i == 2:
            bud(d, top, a, S * .035, S * .026, acc)
            continue
        R = S * rng.uniform(.048, .058)
        composite_head(d, top, R, acc, mix(acc, (150, 70, 20), .5), rng, nrays=16, rows=2,
                       sq=rng.uniform(.62, .82), tip="toothed", ray_w=.24, disc_r=.3, florets=(200, 120, 40))
    return finish(im, size)


def pansy(plant, size, seed):
    rng = random.Random(seed * 13 + 5)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (84, 138, 72))
    acc = hexrgb(plant.get("accent_color"), (112, 66, 160))
    stem = (98, 136, 74)
    # leafy mound: short shoots with alternate crenate leaves, each node with a pinnatifid stipule
    shoots = []
    for k in range(9):
        a = math.pi * (1.08 + .84 * k / 8) + rng.uniform(-.05, .05)
        L = S * rng.uniform(.13, .19)
        end = (cx + math.cos(a) * L * 1.15, sy + math.sin(a) * L * .75)
        shoots.append(cubic((cx, sy), (cx + math.cos(a) * L * .3, sy - S * .02), end, end, 20))
    for pts in shoots:
        stroke(d, pts, S * .007, S * .005, stem)
    for k, pts in enumerate(shoots):
        for j in range(3):
            t = .35 + j * .3
            (x, y), (tx, ty) = along(pts, t)
            side = 1 if (j + k) % 2 else -1
            a = math.atan2(ty, tx) + side * .55
            _stipule(d, (x, y), math.atan2(ty, tx) - side * .7, S * .045, mix(fol, (130, 170, 100), .15))
            stroke(d, [(x, y), (x + math.cos(a) * S * .03, y + math.sin(a) * S * .03)], S * .004, S * .003, stem)
            leaf(d, (x + math.cos(a) * S * .03, y + math.sin(a) * S * .03), a, S * .075, S * .055, fol,
                 shape="ovate", margin="crenate", teeth=6, depth=.12, nveins=4)
    pot(d, S, front=True)
    # flowers: long peduncles from upper axils, hooked at the top so the face looks out
    heads = []
    for k in range(5):
        a = math.pi * (1.18 + .64 * k / 4)
        top = (cx + math.cos(a) * S * .17, sy - S * rng.uniform(.2, .26) + abs(math.cos(a)) * S * .05)
        hook = (top[0] + math.cos(a) * S * .025, top[1] - S * .01)
        stroke(d, cubic((cx + math.cos(a) * S * .03, sy - S * .02), (cx + math.cos(a) * S * .08, sy - S * .12), (top[0], top[1] + S * .04), hook, 24),
               S * .005, S * .004, stem)
        heads.append((hook, S * rng.uniform(.05, .058)))
    for c, r in sorted(heads, key=lambda h: h[0][1]):
        _pansy_flower(d, c, r, acc, rng)
    return finish(im, size)


def _stipule(d, base, a, L, col):
    """Pinnatifid leafy stipule: a leaf-like terminal lobe and 3-5 narrow side lobes."""
    mid = [(base[0] + math.cos(a) * L * t, base[1] + math.sin(a) * L * t) for t in (0, .5, 1)]
    for k, t in enumerate((.25, .45, .62)):
        for s in (-1, 1):
            if s == 1 and k == 0:
                continue
            p = (base[0] + math.cos(a) * L * t, base[1] + math.sin(a) * L * t)
            leaf(d, p, a + s * 1.0, L * .32, L * .1, col, shape="linear", veins="none")
    leaf(d, mid[1], a, L * .55, L * .28, col, shape="lanceolate", margin="crenate", teeth=3, depth=.1, veins="none")


def _pansy_flower(d, c, r, col, rng):
    x, y = c
    upper = mix(col, (255, 255, 255), .08)
    lower = rng.choice((col, col, (246, 206, 64)))
    blotch = mix(col, (30, 15, 45), .55)
    # two upper petals (behind), two lateral, one broad lower petal
    _petal(d, (x - r * .05, y), -math.pi / 2 - .38, r * 1.05, r * 1.0, upper, shape=1.2)
    _petal(d, (x + r * .05, y), -math.pi / 2 + .38, r * 1.05, r * 1.0, mix(upper, (255, 255, 255), .06), shape=1.2)
    for s in (-1, 1):
        a = math.pi / 2 + s * 1.35
        _petal(d, (x, y), a, r * .95, r * .8, lower, shape=1.1)
        for j in range(4):  # beard
            bx, by = x + math.cos(a) * r * (.15 + j * .03), y + math.sin(a) * r * (.15 + j * .03)
            d.line([(bx, by), (bx, by + r * .05)], fill=(250, 248, 236), width=1)
    _petal(d, (x, y), math.pi / 2, r * 1.05, r * 1.15, lower, shape=1.3)
    # face blotches and dark rays
    for a, L in ((math.pi / 2, .7), (math.pi / 2 - 1.3, .45), (math.pi / 2 + 1.3, .45)):
        _petal(d, (x, y), a, r * L, r * L * .9, blotch, shape=1.4, edge=blotch)
    for a in (math.pi / 2 - .3, math.pi / 2, math.pi / 2 + .3):
        d.line([(x, y), (x + math.cos(a) * r * .85, y + math.sin(a) * r * .85)], fill=blotch, width=max(1, int(r * .03)))
    d.ellipse((x - r * .13, y - r * .12, x + r * .13, y + r * .1), fill=(250, 214, 70), outline=(190, 150, 40))


def sweet_pea(plant, size, seed):
    rng = random.Random(seed * 19 + 2)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (98, 150, 76))
    acc = hexrgb(plant.get("accent_color"), (217, 91, 145))
    stem = (110, 150, 90)
    canes = [cx - S * .09, cx + S * .09]
    for x in canes:  # bamboo canes as the support
        d.rectangle((x - S * .006, S * .08, x + S * .006, sy + S * .02), fill=(204, 180, 120), outline=(150, 128, 80))
        for k in range(4):
            yy = S * (.2 + k * .14)
            d.line([(x - S * .006, yy), (x + S * .006, yy)], fill=(150, 128, 80), width=2)
    pal = [acc, mix(acc, (140, 70, 170), .6), mix(acc, (255, 255, 255), .55)]
    for i, base_x in enumerate(canes):
        # winged stem climbs in a slight zig-zag beside the cane
        nodes = []
        x, y = base_x + (1 if i else -1) * S * .02, sy
        while y > S * .16:
            nx = base_x + (1 if (len(nodes) + i) % 2 else -1) * S * .018
            ny = y - S * rng.uniform(.075, .09)
            nodes.append(((x, y), (nx, ny)))
            x, y = nx, ny
        for (a, b) in nodes:  # wing: a pale flange along each internode
            stroke(d, [a, b], S * .011, S * .010, mix(stem, (200, 220, 160), .35))
            stroke(d, [a, b], S * .004, S * .004, stem, edge=False)
        for j, (a, b) in enumerate(nodes):
            side = -1 if (j + i) % 2 else 1
            px, py = b
            # semisagittate stipule
            leaf(d, (px, py), math.pi / 2 + side * .4, S * .028, S * .012, fol, shape="lanceolate", veins="none")
            # petiole -> one pair of leaflets -> branched tendril reaching to the cane
            end = (px + side * S * .05, py - S * .035)
            stroke(d, [(px, py), end], S * .004, S * .003, stem)
            for s in (-1, 1):
                leaf(d, end, math.atan2(-.5, side) + s * .75, S * .07, S * .03, mix(fol, (140, 180, 110), .1 * s + .1),
                     shape="elliptic", nveins=4)
            for k in (-1, 0, 1):  # branched tendril curling round the cane
                t0 = (end[0] + side * S * .012, end[1] - S * .012)
                cane = base_x
                p = [t0, (t0[0] + side * S * .02, t0[1] - S * .03 + k * S * .012), (cane + S * .015 * -side, t0[1] - S * .045 + k * S * .012)]
                curl = [(cane + math.cos(u) * S * .012, p[-1][1] + math.sin(u) * S * .006) for u in [v * .5 for v in range(0, 12)]]
                d.line(cubic(p[0], p[1], p[1], p[2], 10) + curl, fill=mix(stem, (60, 90, 40), .2), width=max(1, S // 600))
            # long axillary peduncle with 1-4 flowers on alternate nodes
            if j >= 2 and j % 2 == i % 2:
                top = (px - side * S * .07, py - S * .11)
                ped = cubic((px, py), (px - side * S * .03, py - S * .05), (top[0], top[1] + S * .03), top, 16)
                stroke(d, ped, S * .004, S * .003, stem)
                col = rng.choice(pal)
                for f in range(rng.randint(2, 4)):
                    fx, fy = top[0] - side * S * .03 * f, top[1] + S * .022 * f
                    stroke(d, [top, (fx, fy)], S * .003, S * .002, stem, edge=False)
                    _pea_flower(d, (fx, fy), S * .042, col, -side)
    pot(d, S, front=True)
    return finish(im, size)


def _pea_flower(d, c, r, col, facing):
    """Papilionaceous flower in side view: calyx, broad upright banner, two wings, keel."""
    x, y = c
    f = facing
    green = (110, 150, 90)
    d.polygon([(x, y - r * .08), (x + f * r * .32, y - r * .16), (x + f * r * .34, y + r * .14), (x, y + r * .08)],
              fill=green, outline=edge_of(green))
    bx = x + f * r * .32
    # banner: a broad rounded standard, notched at the top, held upright behind the wings
    cxb, cyb = bx + f * r * .12, y - r * .42
    pts = []
    for i in range(60):
        u = math.tau * i / 60
        rr = r * .62 * (1 - .12 * math.exp(-((u - 3 * math.pi / 2) % math.tau - math.pi) ** 2 * 0 - (((u - 3 * math.pi / 2 + math.pi) % math.tau - math.pi) / .25) ** 2))
        pts.append((cxb + math.cos(u) * rr * .55, cyb + math.sin(u) * rr))
    d.polygon(pts, fill=mix(col, (255, 255, 255), .12), outline=edge_of(col))
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * .22
        d.line([(bx, y - r * .05), (cxb + math.cos(a) * r * .3, cyb + math.sin(a) * r * .55)],
               fill=mix(col, (120, 40, 80), .25), width=1)
    # wings: two rounded lobes reaching forward
    for dy, sh in ((-.05, 0), (.06, .12)):
        cxw, cyw = bx + f * r * .42, y + r * dy
        d.ellipse((cxw - r * .4, cyw - r * .26, cxw + r * .4, cyw + r * .26), fill=mix(col, (90, 30, 70), sh), outline=edge_of(col))
    # keel: a pale, curved boat below the wings
    kx = bx + f * r * .5
    keel = cubic((bx, y + r * .14), (kx, y + r * .38), (kx + f * r * .3, y + r * .3), (kx + f * r * .36, y + r * .12), 12)
    d.polygon(keel + [(bx + f * r * .3, y + r * .14)], fill=mix(col, (255, 255, 255), .5), outline=edge_of(col))


def cosmos(plant, size, seed):
    rng = random.Random(seed * 23 + 1)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (86, 141, 69))
    acc = hexrgb(plant.get("accent_color"), (223, 108, 155))
    stem = (96, 138, 72)
    main = cubic((cx, sy), (cx - S * .01, sy - S * .2), (cx + S * .01, S * .35), (cx, S * .12), 50)
    branches = [main]
    for t, side in ((.3, -1), (.3, 1), (.5, -1), (.5, 1), (.68, -1), (.68, 1)):  # opposite branching
        (x, y), _ = along(main, t)
        L = S * (.36 - .18 * t)
        end = (x + side * L * .75, y - L * rng.uniform(.8, 1.0))
        branches.append(cubic((x, y), (x + side * L * .3, y - L * .1), (end[0], end[1] + L * .4), end, 30))
    for br in branches:
        stroke(d, br, S * .007, S * .004, stem)
    for br in branches:
        for t in (.2, .45, .7):
            (x, y), (tx, ty) = along(br, t)
            for s in (-1, 1):  # opposite leaves
                _thread_leaf(d, (x, y), math.atan2(ty, tx) + s * 1.05, S * .085 * (1 - .3 * t), fol, rng)
    pot(d, S, front=True)
    heads = []
    for br in branches:
        top, (tx, ty) = along(br, 1)
        heads.append(top)
    rng.shuffle(heads)
    for k, top in enumerate(sorted(heads, key=lambda h: h[1])):
        if k in (1, 5):
            bud(d, top, -math.pi / 2, S * .03, S * .024, acc)
            continue
        col = rng.choice([acc, mix(acc, (255, 255, 255), .7), mix(acc, (150, 30, 90), .3)])
        R = S * rng.uniform(.055, .07)
        for j in range(8):  # spreading calyculus bracts behind
            a = math.tau * j / 8 + .2
            _petal(d, top, a, R * .42, R * .06, (92, 132, 66), shape=.5)
        composite_head(d, top, R, col, (238, 190, 48), rng, nrays=8, rows=1, sq=rng.uniform(.7, .9),
                       tip="toothed", ray_w=.5, disc_r=.22, florets=(200, 150, 30))
    return finish(im, size)


def _thread_leaf(d, base, a, L, col, rng):
    """Bipinnately dissected leaf of thread-like lobes (<=1.5 mm in life)."""
    rach = [(base[0] + math.cos(a) * L * t, base[1] + math.sin(a) * L * t - L * .15 * t * t) for t in [i / 10 for i in range(11)]]
    w = max(1, int(L * .02))
    d.line(rach, fill=col, width=w + 1)
    for i in range(2, 10, 2):
        x, y = rach[i]
        for s in (-1, 1):
            b = a + s * .9
            l1 = L * (.35 - .025 * i)
            e = (x + math.cos(b) * l1, y + math.sin(b) * l1)
            d.line([(x, y), e], fill=col, width=w)
            for k in (.4, .75):
                px, py = x + (e[0] - x) * k, y + (e[1] - y) * k
                c2 = b + s * .7
                d.line([(px, py), (px + math.cos(c2) * l1 * .35, py + math.sin(c2) * l1 * .35)], fill=col, width=w)
    d.line([rach[-1], (rach[-1][0] + math.cos(a) * L * .15, rach[-1][1] + math.sin(a) * L * .15)], fill=col, width=w)


def petunia(plant, size, seed):
    rng = random.Random(seed * 29 + 9)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (84, 142, 73))
    acc = hexrgb(plant.get("accent_color"), (163, 75, 166))
    stem = (102, 140, 80)
    shoots = []
    for k, (ex, ey) in enumerate([(-.44, .86), (.45, .84), (-.38, .55), (.38, .52), (-.2, .40), (.16, .38), (0, .44)]):
        p0 = (cx + (k - 3) * S * .01, sy)
        end = (cx + ex * S, ey * S)
        ctrl = (cx + ex * S * .7, min(sy, end[1]) - S * .12)
        shoots.append(cubic(p0, (p0[0], sy - S * .08), ctrl, end, 40))
    for pts in shoots:
        stroke(d, pts, S * .007, S * .004, stem)
    flowers = []
    for k, pts in enumerate(shoots):
        for j in range(5):
            t = .18 + j * .17
            (x, y), (tx, ty) = along(pts, t)
            side = 1 if (j + k) % 2 else -1
            a = math.atan2(ty, tx) + side * rng.uniform(.6, 1.0)
            L = S * rng.uniform(.055, .075)
            leaf(d, (x, y), a, L, L * .62, mix(fol, (130, 170, 100), rng.random() * .2), shape="ovate", nveins=4)
            if j in (2, 4) and rng.random() < .85:  # solitary axillary flower
                fa = math.atan2(ty, tx) - side * .9 - .5
                flowers.append(((x, y), fa))
    pot(d, S, front=True)
    for (x, y), fa in sorted(flowers, key=lambda f: f[0][1]):
        _trumpet(d, (x, y), fa, S * rng.uniform(.04, .05), acc, rng)
    return finish(im, size)


def _trumpet(d, base, a, r, col, rng):
    x, y = base
    green = (98, 136, 74)
    tube_end = (x + math.cos(a) * r * 1.4, y + math.sin(a) * r * 1.4)
    for k in (-.5, -.25, 0, .25, .5):  # five linear calyx lobes
        b = a + k
        d.line([(x, y), (x + math.cos(b) * r * .6, y + math.sin(b) * r * .6)], fill=green, width=max(2, int(r * .06)))
    nx, ny = -math.sin(a), math.cos(a)
    tube = [(x + nx * r * .12, y + ny * r * .12), (tube_end[0] + nx * r * .45, tube_end[1] + ny * r * .45),
            (tube_end[0] - nx * r * .45, tube_end[1] - ny * r * .45), (x - nx * r * .12, y - ny * r * .12)]
    d.polygon(tube, fill=mix(col, (60, 20, 60), .15), outline=edge_of(col))
    # flared limb seen obliquely: an ellipse with five shallow lobes, darker throat and veins
    sq = rng.uniform(.45, .7)
    pts = []
    for i in range(80):
        u = math.tau * i / 80
        rr = r * (1 + .07 * math.cos(5 * u))
        px, py = math.cos(u) * rr * sq, math.sin(u) * rr
        qx, qy = rot(px, py, a)
        pts.append((tube_end[0] + qx, tube_end[1] + qy))
    d.polygon(pts, fill=mix(col, (255, 255, 255), .1), outline=edge_of(col))
    for k in range(5):
        u = math.tau * k / 5 + .63
        px, py = rot(math.cos(u) * r * sq * .9, math.sin(u) * r * .9, a)
        d.line([tube_end, (tube_end[0] + px, tube_end[1] + py)], fill=mix(col, (50, 10, 50), .45), width=max(1, int(r * .04)))
    tr = r * .3
    qx, qy = rot(0, 0, a)
    d.ellipse((tube_end[0] - tr * sq, tube_end[1] - tr, tube_end[0] + tr * sq, tube_end[1] + tr), fill=mix(col, (40, 10, 40), .55))


def fuchsia(plant, size, seed):
    rng = random.Random(seed * 37 + 4)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (77, 130, 72))
    acc = hexrgb(plant.get("accent_color"), (216, 60, 90))
    wood = (128, 84, 60)
    shoots = []
    for k, (ex, ey) in enumerate([(-.40, .48), (-.25, .22), (-.05, .14), (.15, .16), (.32, .25), (.43, .50)]):
        p0 = (cx + (k - 2.5) * S * .012, sy)
        top = (cx + ex * S * .7, S * .18 + abs(ex) * S * .15)
        end = (cx + ex * S, ey * S)
        shoots.append(cubic(p0, (p0[0] + ex * S * .1, S * .4), top, end, 50))  # arching
    for pts in shoots:
        stroke(d, pts, S * .011, S * .005, wood)
    flowers = []
    for k, pts in enumerate(shoots):
        for j in range(7):
            t = .22 + j * .11
            (x, y), (tx, ty) = along(pts, t)
            ang = math.atan2(ty, tx)
            L = S * rng.uniform(.05, .065) * (1 - .3 * t)
            for s in (-1, 1):  # opposite pairs on short red petioles
                a = ang + s * rng.uniform(1.0, 1.3)
                p = (x + math.cos(a) * S * .01, y + math.sin(a) * S * .01)
                d.line([(x, y), p], fill=(150, 60, 60), width=max(2, S // 450))
                leaf(d, p, a, L, L * .48, mix(fol, (130, 170, 100), rng.random() * .15), shape="ovate",
                     margin="serrate", teeth=9, depth=.07, nveins=4)
            if t > .5 and j % 2 == 0:
                for s in (-1, 1):
                    if rng.random() < .55:
                        flowers.append(((x, y), s))
    pot(d, S, front=True)
    for (x, y), s in sorted(flowers, key=lambda f: f[0][1]):
        _fuchsia_flower(d, (x, y), s, S * rng.uniform(.04, .046), acc, rng)
    return finish(im, size)


def _fuchsia_flower(d, node, s, r, col, rng):
    x, y = node
    hang = (x + s * r * .5, y + r * 1.6)  # thread-like pedicel hangs down
    d.line(cubic((x, y), (x + s * r * .6, y), (hang[0], hang[1] - r * .9), hang, 10), fill=(150, 70, 70), width=max(1, int(r * .05)))
    ov = (hang[0], hang[1] + r * .12)
    d.ellipse((ov[0] - r * .1, ov[1] - r * .14, ov[0] + r * .1, ov[1] + r * .14), fill=(110, 120, 60), outline=(70, 80, 40))
    tube_top, tube_bot = (ov[0], ov[1] + r * .14), (ov[0], ov[1] + r * .7)
    d.polygon([(tube_top[0] - r * .08, tube_top[1]), (tube_top[0] + r * .08, tube_top[1]), (tube_bot[0] + r * .14, tube_bot[1]), (tube_bot[0] - r * .14, tube_bot[1])],
              fill=col, outline=edge_of(col))
    purple = (112, 50, 140)
    # stamens (8) and the longer style hang below everything
    for k in range(8):
        dx = (k - 3.5) * r * .05
        ex, ey = tube_bot[0] + dx * 2.2, tube_bot[1] + r * (1.3 + .15 * (k % 3))
        d.line([tube_bot, (ex, ey)], fill=(230, 150, 170), width=1)
        d.ellipse((ex - r * .03, ey - r * .02, ex + r * .03, ey + r * .04), fill=(180, 60, 90))
    sx, sy_ = tube_bot[0] + r * .03, tube_bot[1] + r * 1.75
    d.line([tube_bot, (sx, sy_)], fill=(232, 160, 180), width=max(1, int(r * .03)))
    d.ellipse((sx - r * .05, sy_ - r * .04, sx + r * .05, sy_ + r * .05), fill=(240, 220, 200))
    # petal skirt: four overlapping purple petals forming a bell
    for k in (-1.5, -.5, .5, 1.5):
        cx_ = tube_bot[0] + k * r * .1
        _petal(d, (cx_, tube_bot[1] - r * .02), math.pi / 2 + k * .12, r * .75, r * .34, mix(purple, (255, 255, 255), .05 * abs(k)), shape=.8)
    # four red sepals spreading out like a skirt frame (side two long, front/back shorter)
    for a, L in ((math.pi * .12, 1.0), (math.pi * .88, 1.0), (math.pi * .4, .7), (math.pi * .6, .7)):
        _petal(d, tube_bot, a, r * L, r * .26, mix(col, (255, 255, 255), .04), shape=.6)


def zinnia(plant, size, seed):
    rng = random.Random(seed * 41 + 6)
    im, d, S = canvas(size, rng)
    cx, sy = pot(d, S)
    fol = hexrgb(plant.get("foliage_color"), (79, 143, 63))
    acc = hexrgb(plant.get("accent_color"), (232, 64, 106))
    stem = (96, 136, 70)
    tips = []
    for i, sp in enumerate((-.26, -.10, .05, .2, .31)):
        p0 = (cx + sp * S * .1, sy)
        top = (cx + sp * S * .95, S * rng.uniform(.14, .24))
        pts = cubic(p0, (p0[0] + sp * S * .3, sy - S * .2), (top[0] - sp * S * .05, top[1] + S * .25), top, 40)
        stroke(d, pts, S * .012, S * .008, stem)
        # opposite, sessile, clasping, 3-nerved leaves; pairs decussate
        for j in range(4):
            t = .14 + j * .19
            (x, y), (tx, ty) = along(pts, t)
            ang = math.atan2(ty, tx)
            L = S * (.105 - .03 * t)
            front = j % 2 == 0
            for s in (-1, 1):
                a = ang + s * (1.25 if front else .85)
                leaf(d, (x, y), a, L if front else L * .8, L * .55, mix(fol, (125, 168, 96), rng.random() * .15),
                     shape="clasping", veins="3-nerved")
        tips.append((top, pts))
    pot(d, S, front=True)
    for top, pts in sorted(tips, key=lambda t: t[0][1]):
        # peduncle thickens just below the head
        (x, y), _ = along(pts, .93)
        stroke(d, [(x, y), top], S * .012, S * .02, stem)
        R = S * rng.uniform(.06, .072)
        composite_head(d, top, R, acc, (70, 45, 30), rng, nrays=14, rows=3, sq=rng.uniform(.6, .78),
                       tip="round", ray_w=.36, disc_r=.25, cone=True, florets=(246, 200, 60))
    return finish(im, size)


CONSTRUCTORS = {
    "nasturtium": nasturtium, "calendula": calendula, "pansy": pansy, "sweet_pea": sweet_pea,
    "cosmos": cosmos, "petunia": petunia, "fuchsia": fuchsia, "zinnia": zinnia,
}


def draw(plant, size=1024, seed=7):
    return CONSTRUCTORS[plant["id"]](plant, size, seed)
