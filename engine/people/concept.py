"""2D character designs for Balance: the drawings come first, the 3D follows them (owner, 16 Dec 2026).

The owner's process for people (Balance-RPG docs/characters.md): a 2D design for each person is approved
before any 3D, the way Coral Island and Dreamlight Valley work. This draws them front on, in one consistent
stylized look: a large head (about 6.5 heads tall), big eyes with a large iris and two catchlights, a small
nose, shaped lips, soft two-tone shading lit from the upper left, a darker line of the same colour round
each part.

Everything is parameters, so the same code draws the base bodies (male and female, thin, medium and large),
head and hair designs (braided, curly, straight, pixie, bun, ponytail, spiked), and the main quest people in
their towns' clothes (Good Road: thick turtleneck sweaters and pea coats; Crystal: kuspuks). Sweater
patterns are knit charts (stitch grids, the UV drawing) wrapped round the body.

    python3 engine/people/concept.py      # writes art/people/concepts/*.png
"""
import math
import os

import cairocffi as cairo

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "art", "people", "concepts")


# --- colour --------------------------------------------------------------------------------------------
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def shade(c, k):
    """Darker (k < 1) or lighter (k > 1), keeping the hue warm in shadow."""
    c = rgb(c) if isinstance(c, str) else c
    if k < 1:
        r, g, b = (x * k for x in c)
        return (min(1, r * 1.04 + 0.01), g, max(0, b * 0.96))
    return tuple(min(1.0, x + (1 - x) * (k - 1)) for x in c)


SKIN_RANGE = [   # the range of skin tones (owner, 17 Dec 2026), light to deep, warm throughout (none chalky)
    "#f0c8a8", "#e8b996", "#dca783", "#cf9670", "#bf8460", "#a96f4c", "#93603f", "#7a4c31", "#623b26", "#4b2c1d"]
SKIN = {"porcelain": SKIN_RANGE[0], "fair": SKIN_RANGE[1], "light": SKIN_RANGE[2], "warm": SKIN_RANGE[3],
        "olive": SKIN_RANGE[4], "tan": SKIN_RANGE[5], "brown": SKIN_RANGE[7], "deep": SKIN_RANGE[9]}
HAIR = {"black": "#22191a", "espresso": "#3e2a20", "brown": "#6b4429", "auburn": "#8e3b22", "copper": "#b4602d",
        "blond": "#d9b166", "platinum": "#e8dcc0", "grey": "#9a958f", "saltpepper": "#6f6b67", "white": "#e9e6df"}
EYES = {"brown": "#5a3a1e", "hazel": "#7c6a2a", "green": "#3f7a4a", "blue": "#3f74b4", "grey": "#6b7b88",
        "amber": "#a8691e", "dark": "#2b1d14"}


# --- paths ---------------------------------------------------------------------------------------------
def smooth(ctx, pts, closed=True, t=0.5):
    """A smooth curve through the points (Catmull-Rom as Bezier)."""
    n = len(pts)
    if n < 2:
        return
    ctx.move_to(*pts[0])
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[0]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else pts[-1]
        c1 = (p1[0] + (p2[0] - p0[0]) * t / 3, p1[1] + (p2[1] - p0[1]) * t / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * t / 3, p2[1] - (p3[1] - p1[1]) * t / 3)
        ctx.curve_to(*c1, *c2, *p2)
    if closed:
        ctx.close_path()


def mirror(right):
    """Right-side points (x >= 0, top to bottom) to a closed outline, the left side mirrored."""
    left = [(-x, y) for x, y in reversed(right)]
    return right + left


def tube(pts):
    """A tapered limb through (x, y, r) points: its outline."""
    left, right = [], []
    for i, (x, y, r) in enumerate(pts):
        a = pts[min(i + 1, len(pts) - 1)]
        b = pts[max(i - 1, 0)]
        dx, dy = a[0] - b[0], a[1] - b[1]
        L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        left.append((x + nx * r, y + ny * r))
        right.append((x - nx * r, y - ny * r))
    end, start = pts[-1], pts[0]
    cap_e = [(end[0] + (end[0] - pts[-2][0]) * 0.35, end[1] + (end[1] - pts[-2][1]) * 0.35 * 0 + end[2] * 0.6)]
    cap_s = [(start[0], start[1] - start[2] * 0.5)]
    return left + cap_e + list(reversed(right)) + cap_s


class Pen:
    """Fill a shape in the house look: base colour, a shadow band on the side away from the light (lower
    right), a soft lit band near the light, and a darker line of the same colour."""

    def __init__(self, ctx, unit):
        self.c = ctx
        self.u = unit
        self.light = (-1.0, -1.0)

    def part(self, draw, colour, line=True, shadow=0.18, lit=0.0, lw=1.0, shadow_k=0.78):
        c = self.c
        col = rgb(colour) if isinstance(colour, str) else colour
        c.save()
        draw(c)
        path = c.copy_path()
        c.set_source_rgb(*col)
        c.fill_preserve()
        c.clip()
        if shadow:
            # the shadow: everything not covered by the shape moved towards the light
            d = self.u * shadow
            c.set_source_rgb(*shade(col, shadow_k))
            c.paint()
            c.translate(-d * 0.75, -d * 0.45)
            c.new_path()
            c.append_path(path)
            c.set_source_rgb(*col)
            c.fill()
            c.translate(d * 0.75, d * 0.45)
        if lit:
            d = self.u * lit
            c.translate(d * 0.9, d * 0.6)
            c.new_path()
            c.append_path(path)
            c.translate(-d * 0.9, -d * 0.6)
            c.new_path()
            c.append_path(path)
            c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        c.restore()
        if line:
            c.save()
            c.new_path()
            c.append_path(path)
            c.set_source_rgb(*shade(col, 0.55))
            c.set_line_width(self.u * 0.022 * lw)
            c.set_line_join(cairo.LINE_JOIN_ROUND)
            c.stroke()
            c.restore()
        c.new_path()
        return path

    def stroke(self, draw, colour, w, cap=cairo.LINE_CAP_ROUND):
        c = self.c
        c.save()
        draw(c)
        c.set_source_rgb(*(rgb(colour) if isinstance(colour, str) else colour))
        c.set_line_width(self.u * w)
        c.set_line_cap(cap)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke()
        c.restore()

    def fill(self, draw, colour, alpha=1.0):
        c = self.c
        c.save()
        draw(c)
        col = rgb(colour) if isinstance(colour, str) else colour
        c.set_source_rgba(*col, alpha)
        c.fill()
        c.restore()

    def soft(self, x, y, rx, ry, colour, alpha):
        """A soft round glow (blush, sheen)."""
        c = self.c
        c.save()
        c.translate(x, y)
        c.scale(rx, ry)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        col = rgb(colour) if isinstance(colour, str) else colour
        g.add_color_stop_rgba(0, *col, alpha)
        g.add_color_stop_rgba(1, *col, 0)
        c.set_source(g)
        c.arc(0, 0, 1, 0, math.tau)
        c.fill()
        c.restore()


# --- bodies --------------------------------------------------------------------------------------------
BUILDS = {
    # half widths in head heights: shoulder, chest, waist, hip, thigh, knee, calf, ankle, arm, forearm, neck
    ("m", "thin"):   dict(sh=0.86, ch=0.64, wa=0.54, hi=0.56, th=0.27, kn=0.15, ca=0.17, an=0.09, ar=0.15, fa=0.12, ne=0.22, belly=0.0),
    ("m", "medium"): dict(sh=0.98, ch=0.80, wa=0.66, hi=0.66, th=0.32, kn=0.18, ca=0.20, an=0.10, ar=0.19, fa=0.15, ne=0.26, belly=0.0),
    ("m", "large"):  dict(sh=1.08, ch=0.96, wa=0.94, hi=0.90, th=0.42, kn=0.24, ca=0.26, an=0.13, ar=0.25, fa=0.19, ne=0.33, belly=0.16),
    ("f", "thin"):   dict(sh=0.74, ch=0.60, wa=0.44, hi=0.64, th=0.28, kn=0.15, ca=0.17, an=0.085, ar=0.13, fa=0.11, ne=0.20, belly=0.0),
    ("f", "medium"): dict(sh=0.80, ch=0.70, wa=0.52, hi=0.80, th=0.34, kn=0.18, ca=0.20, an=0.095, ar=0.15, fa=0.125, ne=0.22, belly=0.0),
    ("f", "large"):  dict(sh=0.92, ch=0.90, wa=0.82, hi=1.02, th=0.44, kn=0.24, ca=0.26, an=0.12, ar=0.21, fa=0.17, ne=0.28, belly=0.12),
}
# heights down from the crown, in heads (a 6.5-head hero)
Y = dict(chin=1.0, neck=1.13, shoulder=1.33, armpit=1.9, chest=2.05, waist=2.72, hip=3.18, crotch=3.42,
         knee=4.72, ankle=6.18, sole=6.5, elbow=2.72, wrist=3.48, hand=3.98)


class Figure:
    """One person, front on: body measurements, face, hair and clothes."""

    def __init__(self, sex="f", build="medium", skin="warm", hair="straight", hair_col="brown",
                 eyes="brown", lips="#c26a5f", chin="round", face="oval", age="young", brows=1.0,
                 beard=None, outfit=None, name="", note="", freckles=False, lashes=None):
        self.sex, self.build = sex, build
        self.b = BUILDS[(sex, build)]
        self.skin = SKIN.get(skin, skin)
        self.hair, self.hair_col = hair, HAIR.get(hair_col, hair_col)
        self.eyes = EYES.get(eyes, eyes)
        self.lips = lips
        self.chin, self.face, self.age = chin, face, age
        self.brows = brows
        self.beard = beard
        self.outfit = outfit or {}
        self.name, self.note = name, note
        self.freckles = freckles
        self.lashes = (sex == "f") if lashes is None else lashes

    # body parts in head units; the figure's centre line is x = 0, the crown y = 0
    def legs(self):
        b = self.b
        out = []
        for s in (1, -1):
            cx = b["hi"] * 0.48
            pts = [(s * cx, Y["crotch"] - 0.25, b["th"]), (s * cx * 0.92, Y["crotch"] + 0.4, b["th"] * 0.92),
                   (s * cx * 0.72, Y["knee"], b["kn"]), (s * cx * 0.7, Y["knee"] + 0.45, b["ca"]),
                   (s * cx * 0.66, Y["ankle"], b["an"])]
            out.append(pts)
        return out

    def arms(self):
        b = self.b
        out = []
        for s in (1, -1):
            # the arms hang just outside the body, so its shape shows: the elbow clear of the waist, the hand
            # beside the hip
            x0 = b["sh"] - b["ar"] * 0.45
            ex = max(x0 + 0.02, b["wa"] + b["belly"] + b["fa"] + 0.05)
            wx = max(ex + 0.02, b["hi"] + b["fa"] * 0.75 + 0.05)
            pts = [(s * x0, Y["shoulder"] + 0.1, b["ar"] * 1.08), (s * (x0 * 0.6 + ex * 0.4), Y["armpit"] + 0.1, b["ar"]),
                   (s * ex, Y["elbow"], b["fa"] * 1.05), (s * (ex * 0.4 + wx * 0.6), Y["wrist"] - 0.25, b["fa"] * 0.9),
                   (s * wx, Y["wrist"], b["fa"] * 0.72)]
            out.append(pts)
        return out

    def torso(self):
        b = self.b
        f = self.sex == "f"
        r = [(b["ne"] * 0.98, 1.02), (b["ne"] * 1.35, Y["neck"] + 0.04), (b["ne"] * 2.1, Y["neck"] + 0.13), (b["sh"] - 0.08, Y["shoulder"]),
             (b["sh"], Y["shoulder"] + 0.12), (b["ch"] + 0.02, Y["armpit"]), (b["ch"], Y["chest"] + (0.1 if f else 0)),
             (b["wa"] + b["belly"], Y["waist"] - 0.2), (b["wa"], Y["waist"]), (b["hi"], Y["hip"]),
             (b["hi"] * 0.82, Y["crotch"]), (0.02, Y["crotch"] + 0.04)]
        return mirror(r)


def bust(f, P, s, x0, y0):
    """The female chest's soft shapes, inside the torso."""
    pass


def draw_figure(ctx, f, x0, y0, H, show="body", head=True, arms=True):
    """Draw figure f with the crown at (x0, y0) and head height H px."""
    P = Pen(ctx, H)
    T = lambda p: (x0 + p[0] * H, y0 + p[1] * H)
    skin = f.skin
    o = f.outfit
    # hair that falls behind the body
    if head:
        draw_hair(ctx, P, f, x0, y0, H, layer="back")
    # legs and feet
    trousers = o.get("trousers")
    for leg in f.legs():
        pts = [T(p) + (p[2] * H,) for p in leg]
        P.part(lambda c, pts=pts: smooth(c, tube([(a, b, r) for a, b, r in pts])), trousers or skin, shadow=0.12)
        ax, ay, ar = pts[-1]
        boot = o.get("boots", "#4a3426")
        side = 1 if ax > x0 else -1
        def foot(c, ax=ax, ay=ay, ar=ar, side=side):
            tall = o.get("boot_height", 0.35) * H
            tx = ax + side * ar * 0.35                   # toes turned out a little
            c.move_to(ax - ar * 1.2, ay - tall)
            c.line_to(ax + ar * 1.2, ay - tall)
            c.curve_to(ax + ar * 1.3, ay, tx + ar * 1.6, ay + 0.12 * H, tx + ar * 1.55, ay + 0.26 * H)
            c.curve_to(tx + ar * 1.5, ay + 0.33 * H, tx - ar * 1.5, ay + 0.33 * H, tx - ar * 1.55, ay + 0.26 * H)
            c.curve_to(tx - ar * 1.6, ay + 0.12 * H, ax - ar * 1.3, ay, ax - ar * 1.2, ay - tall)
            c.close_path()
        P.part(foot, boot, shadow=0.1)
    # torso: skin or the garment over it
    tor = [T(p) for p in f.torso()]
    top = o.get("top")
    ne = f.b["ne"]
    # the neck is concave: narrowest in the middle, flaring where the trapezius takes it into the shoulders
    neck = [T((ne * 0.98, 0.78)), T((ne * 0.86, 0.96)), T((ne * 1.0, 1.08)), T((ne * 1.5, 1.2)),
            T((-ne * 1.5, 1.2)), T((-ne * 1.0, 1.08)), T((-ne * 0.86, 0.96)), T((-ne * 0.98, 0.78))]
    npath = P.part(lambda c: smooth(c, neck, t=0.35), skin, shadow=0.08, line=False)
    # the jaw's shadow on the neck: the head's outline dropped a little, soft
    ctx.save()
    ctx.new_path()
    ctx.append_path(npath)
    ctx.clip()
    for k, a in ((0.075, 0.16), (0.045, 0.16)):
        ctx.save()
        ctx.translate(0, k * H)
        smooth(ctx, [T(p) for p in head_outline(f)], t=0.48)
        ctx.restore()
        ctx.set_source_rgba(*shade(rgb(skin), 0.62), a)
        ctx.fill()
    ctx.restore()
    for s_ in (1, -1):   # the neck's sides only, no line across
        P.stroke(lambda c, s_=s_: smooth(c, [T((s_ * ne * 0.98, 0.8)), T((s_ * ne * 0.86, 0.96)), T((s_ * ne * 1.0, 1.08))], closed=False), shade(rgb(skin), 0.55), 0.022)
    if not top:
        P.part(lambda c: smooth(c, tor, t=0.45), skin, shadow=0.16)
        base = o.get("base")
        if base:
            draw_base(ctx, P, f, T, H, base)
    else:
        draw_top(ctx, P, f, T, H, tor)
    # arms in front of the body
    sleeve = o.get("sleeve") or (o.get("top", {}).get("colour") if isinstance(o.get("top"), dict) else None)
    f._no_arms = not arms
    for arm in (f.arms() if arms else []):
        pts = [T(p) + (p[2] * H,) for p in arm]
        col = sleeve or skin
        P.part(lambda c, pts=pts: smooth(c, tube(pts)), col, shadow=0.14)
        if sleeve and o.get("cuff"):
            wx, wy, wr = pts[-1]
            P.part(lambda c, wx=wx, wy=wy, wr=wr: (c.rectangle(wx - wr * 1.25, wy - 0.12 * H, wr * 2.5, 0.14 * H)), o["cuff"], shadow=0.1)
        if o.get("cuff_trim"):
            wx, wy, wr = pts[-1]
            P.part(lambda c, wx=wx, wy=wy, wr=wr: (c.rectangle(wx - wr * 1.3, wy - 0.16 * H, wr * 2.6, 0.08 * H)), o["cuff_trim"], shadow=0.05)
        # hand
        wx, wy, wr = pts[-1]
        hx = wx + (pts[-1][0] - pts[-2][0]) * 0.3
        def hand(c, wx=wx, wy=wy, wr=wr, hx=hx):
            smooth(c, [(wx - wr * 0.9, wy), (wx + wr * 0.9, wy), (hx + wr * 1.05, wy + 0.22 * H), (hx + wr * 0.6, wy + 0.46 * H),
                       (hx - wr * 0.1, wy + 0.52 * H), (hx - wr * 0.8, wy + 0.42 * H), (hx - wr * 1.1, wy + 0.2 * H)])
        P.part(hand, o.get("gloves", skin), shadow=0.12)
        inward = -1 if wx > x0 else 1
        P.part(lambda c, wx=wx, wy=wy, wr=wr, inward=inward: smooth(c, [(wx + inward * wr * 0.6, wy + 0.08 * H), (wx + inward * wr * 1.25, wy + 0.2 * H),
                                                                         (wx + inward * wr * 1.05, wy + 0.33 * H), (wx + inward * wr * 0.55, wy + 0.25 * H)]), o.get("gloves", skin), shadow=0.08)
    # garments worn over the arms (an apron, overalls' bib) and the outer coat
    for extra in o.get("over", []):
        draw_over(ctx, P, f, T, H, extra)
    if not head:
        return
    draw_head(ctx, P, f, x0, y0, H)
    draw_hair(ctx, P, f, x0, y0, H, layer="front")
    if o.get("hat"):
        draw_hat(ctx, P, f, T, H, o["hat"])


def draw_base(ctx, P, f, T, H, colour):
    """The base layer for the body sheet: a fitted vest and shorts."""
    b = f.b
    vest = mirror([(b["ne"] * 1.3, Y["shoulder"] - 0.02), (b["ch"] * 0.62, Y["shoulder"] + 0.02), (b["ch"] * 0.95, Y["armpit"] + 0.05),
                   (b["ch"], Y["chest"] + 0.1), (b["wa"] + b["belly"], Y["waist"] - 0.2), (b["wa"] * 1.0, Y["waist"]), (b["hi"] * 0.98, Y["hip"] - 0.2)])
    P.part(lambda c: smooth(c, [T(p) for p in vest], t=0.45), colour, shadow=0.14)
    shorts = mirror([(b["hi"] * 0.99, Y["hip"] - 0.22), (b["hi"], Y["hip"]), (b["hi"] * 0.98, Y["crotch"] + 0.4),
                     (b["hi"] * 0.15, Y["crotch"] + 0.4), (0.0, Y["crotch"] + 0.05)])
    P.part(lambda c: smooth(c, [T(p) for p in shorts], t=0.3), shade(rgb(colour), 0.8), shadow=0.12)


def knit_wrap(ctx, P, T, H, chart, colours, cx, cy, top, bottom, half, R):
    """A knit chart (rows of characters: '.' the ground, letters for colours) laid across the body between
    top and bottom (head units), wrapping round it: stitches narrow and darken towards the sides."""
    rows = len(chart)
    cols = len(chart[0])
    sh = (bottom - top) / rows
    sw = sh * 0.9
    n = int(half * 2 / sw) + 2
    for r in range(rows):
        for k in range(-n // 2, n // 2 + 1):
            ch = chart[r][(k + cols * 1000 + cols // 2) % cols]
            if ch == ".":
                continue
            u0, u1 = k * sw, (k + 1) * sw
            if abs(u1) > half * 1.2:
                continue
            x0 = R * math.sin(max(-1.5, min(1.5, u0 / R)))
            x1 = R * math.sin(max(-1.5, min(1.5, u1 / R)))
            y = top + r * sh
            fade = 1.0 - 0.35 * (abs((u0 + u1) / 2) / max(half, 1e-6)) ** 2
            col = shade(rgb(colours[ch]), fade)
            # a knit stitch: a small V
            ctx.save()
            ctx.set_source_rgb(*col)
            ctx.move_to(*T((cx + x0, y)))
            ctx.line_to(*T((cx + (x0 + x1) / 2, y + sh)))
            ctx.line_to(*T((cx + x1, y)))
            ctx.line_to(*T((cx + x1 - (x1 - x0) * 0.2, y)))
            ctx.line_to(*T((cx + (x0 + x1) / 2, y + sh * 0.7)))
            ctx.line_to(*T((cx + x0 + (x1 - x0) * 0.2, y)))
            ctx.close_path()
            ctx.fill()
            ctx.restore()


def draw_top(ctx, P, f, T, H, tor):
    o = f.outfit
    t = o["top"]
    b = f.b
    kind = t.get("kind", "sweater")
    col = t["colour"]
    ease = 0.07 if kind in ("sweater", "kuspuk", "coat") else 0.03
    hem = {"sweater": Y["hip"] - 0.02, "kuspuk": Y["crotch"] + 0.55, "coat": Y["crotch"] + 0.45, "blouse": Y["hip"] - 0.1}[kind]
    hw = max(b["hi"], b["wa"] + b["belly"]) + ease * 1.6 + (0.06 if kind == "kuspuk" else 0)
    body = mirror([(b["ne"] * 1.05, Y["neck"] - (0.16 if t.get("turtleneck") else 0.0)), (b["ne"] * 1.45, Y["neck"] + 0.05),
                   (b["ne"] * 2.15, Y["neck"] + 0.14), (b["sh"] + ease - 0.06, Y["shoulder"]), (b["sh"] + ease, Y["shoulder"] + 0.14),
                   (b["ch"] + ease + 0.03, Y["armpit"]), (b["ch"] + ease, Y["chest"]), (b["wa"] + b["belly"] + ease, Y["waist"] - 0.2),
                   (b["wa"] + ease + (0.06 if kind == "kuspuk" else 0), Y["waist"]),
                   (hw, hem - 0.1), (hw * 0.98 + (0.03 if kind == "kuspuk" else 0), hem), (0.0, hem + 0.02)])
    pts = [T(p) for p in body]
    P.part(lambda c: smooth(c, pts, t=0.42), col, shadow=0.17)
    # its pattern, clipped to it
    if t.get("chart"):
        ctx.save()
        smooth(ctx, pts, t=0.42)
        ctx.clip()
        ch = t["chart"]
        knit_wrap(ctx, P, T, H, ch["rows"], ch["colours"], 0.0, 0, ch["top"], ch["bottom"], b["ch"] + 0.1, (b["ch"] + 0.1) * 1.05)
        ctx.restore()
    if t.get("ribs"):
        # knit ribbing at the hem and a cable or two
        for k in range(-int(hw * 14), int(hw * 14) + 1):
            x = k / 14
            P.stroke(lambda c, x=x: (c.move_to(*T((x, hem - 0.16))), c.line_to(*T((x, hem - 0.01)))), shade(rgb(col), 0.78), 0.012)
    if t.get("turtleneck"):
        roll = [T((b["ne"] * 1.15, Y["neck"] - 0.3)), T((b["ne"] * 1.25, Y["neck"] - 0.02)), T((-b["ne"] * 1.25, Y["neck"] - 0.02)), T((-b["ne"] * 1.15, Y["neck"] - 0.3))]
        P.part(lambda c: smooth(c, roll, t=0.4), shade(rgb(col), 1.06), shadow=0.12)
        for k in range(-6, 7):
            x = k / 6 * b["ne"] * 1.1
            P.stroke(lambda c, x=x: (c.move_to(*T((x, Y["neck"] - 0.27))), c.line_to(*T((x * 1.05, Y["neck"] - 0.05)))), shade(rgb(col), 0.82), 0.012)
    if kind == "kuspuk":
        trim = t.get("trim", "#d8c39a")
        rick = t.get("rickrack", "#f2f0e8")
        # the hem's band of trim with a rickrack zigzag, the front pouch pocket, the hood lying behind the neck
        ctx.save()
        smooth(ctx, pts, t=0.42)
        ctx.clip()
        P.part(lambda c: c.rectangle(*T((-hw * 1.3, hem - 0.3)), hw * 2.6 * H, 0.4 * H), trim, shadow=0.1, line=False)
        ctx.restore()
        n = 26
        def zig(c):
            for i in range(n + 1):
                x = -hw * 1.0 + 2 * hw * 1.0 * i / n
                y = hem - 0.2 + (0.06 if i % 2 else 0)
                (c.move_to if i == 0 else c.line_to)(*T((x, y)))
        P.stroke(zig, rick, 0.022)
        pocket = [T((-b["wa"] * 0.85, Y["waist"] + 0.05)), T((b["wa"] * 0.85, Y["waist"] + 0.05)), T((b["wa"] * 0.95, Y["hip"] + 0.15)), T((-b["wa"] * 0.95, Y["hip"] + 0.15))]
        P.part(lambda c: (c.move_to(*pocket[0]), c.line_to(*pocket[1]), c.line_to(*pocket[2]), c.line_to(*pocket[3]), c.close_path()), shade(rgb(col), 0.95), shadow=0.08)
        P.stroke(lambda c: (c.move_to(*T((-b["wa"] * 0.85, Y["waist"] + 0.09))), c.line_to(*T((b["wa"] * 0.85, Y["waist"] + 0.09)))), trim, 0.03)
        # the hood lies behind the shoulders: its trimmed rim shows round the neck
        rim = [T((b["ne"] * 2.2, Y["shoulder"] + 0.06)), T((b["ne"] * 1.3, Y["neck"] + 0.02)), T((-b["ne"] * 1.3, Y["neck"] + 0.02)), T((-b["ne"] * 2.2, Y["shoulder"] + 0.06))]
        P.stroke(lambda c: smooth(c, rim, closed=False), shade(rgb(col), 0.8), 0.09)
        P.stroke(lambda c: smooth(c, rim, closed=False), trim, 0.035)
        # the neck opening with its placket
        P.part(lambda c: smooth(c, [T((b["ne"] * 0.9, Y["neck"])), T((0, Y["neck"] + 0.32)), T((-b["ne"] * 0.9, Y["neck"]))], t=0.35), t.get("under", "#e9e1cf"), shadow=0.1)
    if kind == "blouse" and t.get("collar"):
        col2 = t["collar"]
        for s in (1, -1):
            P.part(lambda c, s=s: smooth(c, [T((0, Y["neck"] + 0.1)), T((s * b["ne"] * 1.6, Y["neck"] - 0.02)), T((s * b["ne"] * 1.7, Y["neck"] + 0.22))], t=0.3), col2, shadow=0.08)


def draw_over(ctx, P, f, T, H, ex):
    b = f.b
    k = ex["kind"]
    if k == "apron":
        top = Y["chest"] - 0.05 if ex.get("bib") else Y["waist"]
        low = Y["knee"] - (0.15 if ex.get("bib") else 0.75)
        shape = mirror([(b["ch"] * 0.55, top), (b["wa"] * 0.95, Y["waist"]), (b["hi"] * 0.92, Y["hip"] + 0.1), (b["hi"] * 0.86, low - 0.05), (0.0, low)])
        P.part(lambda c: smooth(c, [T(p) for p in shape], t=0.25), ex["colour"], shadow=0.12)
        P.stroke(lambda c: (c.move_to(*T((-b["wa"] - 0.08, Y["waist"]))), c.line_to(*T((b["wa"] + 0.08, Y["waist"])))), shade(rgb(ex["colour"]), 0.75), 0.05)
        if ex.get("bib"):
            for s in (1, -1):
                P.stroke(lambda c, s=s: (c.move_to(*T((s * b["ch"] * 0.5, top))), c.line_to(*T((s * b["ne"] * 1.2, Y["shoulder"] - 0.05)))), shade(rgb(ex["colour"]), 0.75), 0.04)
        if ex.get("pocket"):
            P.part(lambda c: c.rectangle(*T((-0.25, Y["hip"] - 0.05)), 0.5 * H, 0.32 * H), shade(rgb(ex["colour"]), 0.92), shadow=0.06)
    elif k == "overalls":
        col = ex["colour"]
        bib = mirror([(b["ch"] * 0.55, Y["chest"]), (b["ch"] * 0.6, Y["waist"] - 0.1), (b["hi"] + 0.04, Y["hip"]), (b["hi"] * 0.98, Y["crotch"] + 0.1), (0.0, Y["crotch"] + 0.05)])
        P.part(lambda c: smooth(c, [T(p) for p in bib], t=0.25), col, shadow=0.13)
        for s in (1, -1):
            P.stroke(lambda c, s=s: (c.move_to(*T((s * b["ch"] * 0.45, Y["chest"]))), c.line_to(*T((s * b["ne"] * 1.6, Y["shoulder"] - 0.03)))), col, 0.09)
            P.fill(lambda c, s=s: c.arc(*T((s * b["ch"] * 0.45, Y["chest"] + 0.07)), 0.05 * H, 0, math.tau), "#c9a64a")
        P.part(lambda c: c.rectangle(*T((-0.22, Y["chest"] + 0.15)), 0.44 * H, 0.3 * H), shade(rgb(col), 0.92), shadow=0.05)
    elif k == "peacoat":
        col = ex["colour"]
        hem = Y["crotch"] + 0.4
        hw = max(b["hi"], b["wa"] + b["belly"]) + 0.16
        for s in (1, -1):
            # each front panel, open over the sweater from the waist down a little
            panel = [(s * b["ne"] * 1.25, Y["neck"] + 0.02), (s * b["ne"] * 2.2, Y["neck"] + 0.15), (s * (b["sh"] + 0.1), Y["shoulder"]), (s * (b["sh"] + 0.12), Y["shoulder"] + 0.16),
                     (s * (b["ch"] + 0.14), Y["armpit"]), (s * (b["wa"] + b["belly"] + 0.14), Y["waist"]), (s * hw, hem),
                     (s * b["ch"] * 0.62, hem + 0.02), (s * b["ch"] * 0.58, Y["waist"]), (s * b["ch"] * 0.55, Y["chest"] - 0.25)]
            P.part(lambda c, panel=panel: smooth(c, [T(p) for p in panel], t=0.3), col, shadow=0.16)
            lapel = [(s * b["ne"] * 1.25, Y["neck"] + 0.04), (s * (b["ch"] * 0.95), Y["shoulder"] + 0.18), (s * b["ch"] * 0.8, Y["armpit"] + 0.15), (s * b["ch"] * 0.56, Y["chest"] - 0.2)]
            P.part(lambda c, lapel=lapel: smooth(c, [T(p) for p in lapel], t=0.3), shade(rgb(col), 1.12), shadow=0.08)
            for j in range(3):   # double-breasted buttons
                for dx in (0.12, 0.42):
                    P.fill(lambda c, j=j, dx=dx, s=s: c.arc(*T((s * (b["ch"] * 0.66 + dx * 0.45), Y["chest"] + 0.15 + j * 0.3)), 0.045 * H, 0, math.tau), ex.get("buttons", "#2b2b2b"))
        # the coat's sleeves cover the arms
        for arm in ([] if getattr(f, "_no_arms", False) else f.arms()):
            pts = [T(p) + (p[2] * H * 1.18,) for p in arm]
            P.part(lambda c, pts=pts: smooth(c, tube(pts)), col, shadow=0.14)
            wx, wy, wr = pts[-1]
            hx = wx + (pts[-1][0] - pts[-2][0]) * 0.3
            def hand(c, wx=wx, wy=wy, wr=wr / 1.18, hx=hx):
                smooth(c, [(wx - wr * 0.9, wy), (wx + wr * 0.9, wy), (hx + wr * 1.05, wy + 0.22 * H), (hx + wr * 0.6, wy + 0.46 * H),
                           (hx - wr * 0.1, wy + 0.52 * H), (hx - wr * 0.8, wy + 0.42 * H), (hx - wr * 1.1, wy + 0.2 * H)])
            P.part(hand, f.outfit.get("gloves", f.skin), shadow=0.12)
    elif k == "waders":
        col = ex["colour"]
        w = mirror([(b["ch"] * 0.65, Y["chest"] + 0.1), (b["wa"] + b["belly"] + 0.05, Y["waist"]), (b["hi"] + 0.05, Y["hip"]),
                    (b["hi"] * 0.95, Y["crotch"] + 0.3), (b["hi"] * 0.85, Y["knee"]), (b["hi"] * 0.75, Y["ankle"] + 0.1), (0.04, Y["ankle"] + 0.1), (0.04, Y["crotch"] + 0.1)])
        P.part(lambda c: smooth(c, [T(p) for p in w], t=0.2), col, shadow=0.15)
        for s in (1, -1):
            P.stroke(lambda c, s=s: (c.move_to(*T((s * b["ch"] * 0.5, Y["chest"] + 0.1))), c.line_to(*T((s * b["ne"] * 1.5, Y["shoulder"] - 0.03)))), shade(rgb(col), 0.7), 0.05)


def draw_hat(ctx, P, f, T, H, hat):
    k = hat["kind"]
    col = hat["colour"]
    if k == "captain":
        P.part(lambda c: smooth(c, [T((-0.5, -0.02)), T((-0.46, -0.3)), T((0.0, -0.36)), T((0.46, -0.3)), T((0.5, -0.02)), T((0.0, 0.04))], t=0.4), col, shadow=0.12)
        P.part(lambda c: smooth(c, [T((-0.46, -0.06)), T((0.46, -0.06)), T((0.44, 0.06)), T((-0.44, 0.06))], t=0.2), shade(rgb(col), 0.6), shadow=0.05)
        P.part(lambda c: smooth(c, [T((-0.38, 0.05)), T((0.38, 0.05)), T((0.0, 0.2))], t=0.4), "#1d1d22", shadow=0.05)
        P.fill(lambda c: c.arc(*T((0, -0.1)), 0.06 * H, 0, math.tau), "#d4b24c")
    elif k == "beanie":
        P.part(lambda c: smooth(c, [T((-0.47, 0.12)), T((-0.44, -0.2)), T((0.0, -0.34)), T((0.44, -0.2)), T((0.47, 0.12))], t=0.4), col, shadow=0.12)
        P.part(lambda c: smooth(c, [T((-0.48, 0.0)), T((0.48, 0.0)), T((0.48, 0.16)), T((-0.48, 0.16))], t=0.15), shade(rgb(col), 0.85), shadow=0.05)
        for k2 in range(-8, 9):
            P.stroke(lambda c, k2=k2: (c.move_to(*T((k2 * 0.055, 0.01))), c.line_to(*T((k2 * 0.055, 0.15)))), shade(rgb(col), 0.7), 0.01)
    elif k == "headscarf":
        P.part(lambda c: smooth(c, [T((-0.5, 0.35)), T((-0.48, -0.1)), T((0.0, -0.26)), T((0.48, -0.1)), T((0.5, 0.35)), T((0.4, 0.2)), T((0.0, 0.06)), T((-0.4, 0.2))], t=0.4), col, shadow=0.12)
        for i in range(5):
            P.fill(lambda c, i=i: c.arc(*T((-0.32 + i * 0.16, -0.05 + (i % 2) * 0.08)), 0.035 * H, 0, math.tau), hat.get("dots", "#f3e6c8"))


# --- the head ------------------------------------------------------------------------------------------
def head_dims(f):
    w = 0.40 if f.face == "oval" else (0.43 if f.face == "round" else (0.38 if f.face == "long" else 0.42))
    jw, jy, cw = {"round": (0.33, 0.84, 0.17), "square": (0.36, 0.86, 0.22), "v": (0.29, 0.83, 0.11)}[f.chin]
    if f.sex == "m":
        jw += 0.02
    return w, jw, jy, cw


def head_outline(f):
    w, jw, jy, cw = head_dims(f)
    return [(0.0, 0.0), (w * 0.74, 0.07), (w, 0.32), (w * 0.99, 0.55), (jw, jy - 0.1), (cw + 0.03, jy + 0.08),
            (0.0, 1.0), (-(cw + 0.03), jy + 0.08), (-jw, jy - 0.1), (-w * 0.99, 0.55), (-w, 0.32), (-w * 0.74, 0.07)]


def draw_head(ctx, P, f, x0, y0, H, paint=False, T=None):
    """paint: only what is painted onto a 3D face's texture (lids, lashes, brows, nose, lips, blush, freckles);
    the head's shape, ears and eyeballs are the model's own. T may map design units to the canvas."""
    T = T or (lambda p: (x0 + p[0] * H, y0 + p[1] * H))
    m = f.sex == "m"
    w, jw, jy, cw = head_dims(f)
    head = head_outline(f)
    # ears
    for s in ((1, -1) if not paint else ()):
        ear = [(s * (w - 0.03), 0.47), (s * (w + 0.06), 0.45), (s * (w + 0.075), 0.58), (s * (w + 0.03), 0.71), (s * (w - 0.04), 0.69)]
        P.part(lambda c, ear=ear: smooth(c, [T(p) for p in ear], t=0.45), f.skin, shadow=0.06)
        P.stroke(lambda c, s=s: smooth(c, [T((s * (w + 0.015), 0.51)), T((s * (w + 0.045), 0.57)), T((s * (w + 0.015), 0.64))], closed=False), shade(rgb(f.skin), 0.78), 0.016)
    if not paint:
        P.part(lambda c: smooth(c, [T(p) for p in head], t=0.48), f.skin, shadow=0.1, shadow_k=0.86)
    # soft forms: under the cheekbone, the jaw, blush
    P.soft(*T((0.24, 0.68)), 0.1 * H, 0.06 * H, "#e07a6a", 0.28 if not m else 0.14)
    P.soft(*T((-0.24, 0.68)), 0.1 * H, 0.06 * H, "#e07a6a", 0.28 if not m else 0.14)
    if f.freckles:
        import random
        rnd = random.Random(3)
        for _ in range(26):
            s = rnd.choice((1, -1))
            x, y = s * rnd.uniform(0.08, 0.3), rnd.uniform(0.6, 0.74)
            P.fill(lambda c, x=x, y=y: c.arc(*T((x, y)), 0.008 * H, 0, math.tau), shade(rgb(f.skin), 0.7), 0.7)
    # eyes: big and open, an almond tilted up at the outer corner, a large iris with two catchlights
    ey = 0.56
    for s in (1, -1):
        ex = s * 0.17
        ew, eh = (0.118, 0.085) if not m else (0.11, 0.07)
        # a soft hexagon: inner corner, the upper lid in two planes, the outer corner barely higher than the
        # inner, the lower lid in two flatter planes
        ic = T((ex - s * ew, ey + 0.004))
        u1 = T((ex - s * ew * 0.5, ey - eh * 0.88))
        u2 = T((ex + s * ew * 0.42, ey - eh * 0.92))
        oc = T((ex + s * ew, ey - 0.006))
        l1 = T((ex + s * ew * 0.5, ey + eh * 0.52))
        l2 = T((ex - s * ew * 0.45, ey + eh * 0.5))
        top = [ic, u1, u2, oc]
        bot = [oc, l1, l2, ic]
        def eye_shape(c, ic=ic, u1=u1, u2=u2, oc=oc, l1=l1, l2=l2):
            smooth(c, [ic, u1, u2, oc, l1, l2], t=0.22)
        if not paint:
            P.fill(eye_shape, "#fbf8f2")
        ctx.save()
        eye_shape(ctx)
        ctx.clip()
        if paint:
            ctx.new_path()
            ctx.rectangle(0, 0, 0, 0)
            ctx.clip()
        ir = 0.062 if not m else 0.056
        ix, iy = ex + s * 0.004, ey + 0.004
        g = cairo.RadialGradient(*T((ix, iy + 0.02)), 0, *T((ix, iy)), ir * H)
        g.add_color_stop_rgb(0, *shade(rgb(f.eyes), 1.35))
        g.add_color_stop_rgb(0.75, *rgb(f.eyes))
        g.add_color_stop_rgb(1, *shade(rgb(f.eyes), 0.55))
        ctx.set_source(g)
        ctx.arc(*T((ix, iy)), ir * H, 0, math.tau)
        ctx.fill()
        ctx.set_source_rgb(0.06, 0.05, 0.05)
        ctx.arc(*T((ix, iy)), ir * 0.45 * H, 0, math.tau)
        ctx.fill()
        # the upper lid's shadow on the eye
        ctx.set_source_rgba(0.2, 0.12, 0.1, 0.25)
        ctx.rectangle(*T((ex - 0.2, ey - 0.2)), 0.4 * H, (0.2 - eh * 0.45) * H)
        ctx.fill()
        ctx.restore()
        if not paint:
            P.fill(lambda c, ix=ix, iy=iy: c.arc(*T((ix - 0.022, iy - 0.024)), 0.019 * H, 0, math.tau), "#ffffff")
            P.fill(lambda c, ix=ix, iy=iy: c.arc(*T((ix + 0.02, iy + 0.022)), 0.009 * H, 0, math.tau), "#ffffff", 0.85)
        # lash line: heavy on the upper lid, flicked out at the corner for lashes
        lw = 0.03 if not m else 0.024
        if not paint:                    # (a 3D face paints its lash line from the eye itself: cast3d.paint_skin)
            P.stroke(lambda c, top=top: smooth(c, top, closed=False, t=0.22), "#2a1a16", lw)
        if f.lashes and not paint:
            tx, ty = top[3]
            P.stroke(lambda c, tx=tx, ty=ty: (c.move_to(tx, ty), c.line_to(tx + s * 0.045 * H, ty - 0.035 * H)), "#2a1a16", 0.02)
            P.stroke(lambda c, tx=tx, ty=ty: (c.move_to(tx - s * 0.02 * H, ty - 0.02 * H), c.line_to(tx + s * 0.02 * H, ty - 0.055 * H)), "#2a1a16", 0.016)
        # the lower lid: only a faint line (a dark one rings the eye and reads as tired)
        P.stroke(lambda c, bot=bot: smooth(c, bot, closed=False, t=0.22), shade(rgb(f.skin), 0.9 if paint else 0.8), 0.006 if paint else 0.009)
        # the lid crease
        P.stroke(lambda c: smooth(c, [T((ex - s * ew * 0.6, ey - eh * 1.12)), T((ex, ey - eh * 1.4)), T((ex + s * ew * 0.75, ey - eh * 1.2))], closed=False), shade(rgb(f.skin), 0.72), 0.012)
        if f.age == "older":
            P.stroke(lambda c: smooth(c, [T((ex + s * ew * 1.05, ey + 0.0)), T((ex + s * ew * 1.35, ey + 0.035))], closed=False), shade(rgb(f.skin), 0.75), 0.01)
            P.stroke(lambda c: smooth(c, [T((ex - s * 0.04, ey + eh * 1.15)), T((ex + s * 0.05, ey + eh * 1.3))], closed=False), shade(rgb(f.skin), 0.8), 0.009)
        # brow: tapered, arched, well above the eye
        by = ey - 0.135 - (0.01 if not m else 0)
        bw = (0.03 if m else 0.022) * f.brows
        def brow(c, ex=ex, by=by, s=s):
            p0, p1, p2 = T((ex - s * 0.1, by + 0.03)), T((ex + s * 0.02, by - 0.025)), T((ex + s * 0.13, by + 0.012))
            c.move_to(*p0)
            c.curve_to(p0[0], p0[1] - bw * H, p1[0], p1[1] - bw * H * 0.8, p2[0], p2[1])
            c.curve_to(p1[0], p1[1] + bw * H * 0.1, p0[0] + s * 0.02 * H, p0[1] + bw * H * 0.6, p0[0], p0[1] + bw * H * 0.5)
            c.close_path()
        bcol = f.outfit.get("brow_col") or shade(rgb(f.hair_col), 0.8 if f.hair_col not in (HAIR["grey"], HAIR["white"], HAIR["platinum"]) else 0.7)
        P.fill(brow, bcol)
    # nose: small; the bridge only a shadow on one side, the tip a soft round, nostrils hinted
    P.stroke(lambda c: smooth(c, [T((0.035, 0.6)), T((0.045, 0.7)), T((0.04, 0.745))], closed=False), shade(rgb(f.skin), 0.8), 0.012)
    P.soft(*T((0.0, 0.73)), 0.05 * H, 0.03 * H, shade(rgb(f.skin), 1.25), 0.6)
    P.stroke(lambda c: smooth(c, [T((-0.045, 0.75)), T((-0.02, 0.765)), T((0.0, 0.76)), T((0.02, 0.765)), T((0.045, 0.75))], closed=False), shade(rgb(f.skin), 0.68), 0.014)
    # mouth: an upper lip with a cupid's bow, a fuller lower lip with a highlight, a line between
    my = 0.845
    mw = 0.1 if not m else 0.095
    lips = f.lips
    up = [T((-mw, my)), T((-mw * 0.5, my - 0.03)), T((-0.012, my - 0.028)), T((0.0, my - 0.018)), T((0.012, my - 0.028)), T((mw * 0.5, my - 0.03)), T((mw, my))]
    def upper(c):
        c.move_to(*up[0])
        c.curve_to(*up[1], *up[2], *up[3])
        c.curve_to(*up[4], *up[5], *up[6])
        c.curve_to(*T((mw * 0.4, my + 0.006)), *T((-mw * 0.4, my + 0.006)), *up[0])
        c.close_path()
    def lower(c):
        c.move_to(*T((-mw * 0.92, my + 0.003)))
        c.curve_to(*T((-mw * 0.6, my + (0.055 if not m else 0.04))), *T((mw * 0.6, my + (0.055 if not m else 0.04))), *T((mw * 0.92, my + 0.003)))
        c.curve_to(*T((mw * 0.4, my + 0.008)), *T((-mw * 0.4, my + 0.008)), *T((-mw * 0.92, my + 0.003)))
        c.close_path()
    if not m or f.outfit.get("lip_colour"):
        P.fill(upper, shade(rgb(lips), 0.88))
        P.fill(lower, lips)
        P.soft(*T((0.015, my + 0.025)), 0.03 * H, 0.012 * H, "#ffffff", 0.45)
    else:
        P.fill(upper, shade(rgb(f.skin), 0.82), 0.9)
        P.fill(lower, shade(rgb(f.skin), 0.9), 0.8)
    P.stroke(lambda c: (c.move_to(*T((-mw * 0.95, my + 0.002))), c.curve_to(*T((-mw * 0.4, my + 0.012)), *T((mw * 0.4, my + 0.012)), *T((mw * 0.95, my + 0.002)))), "#5a2c26", 0.014)
    # a little smile at the corners
    for s in (1, -1):
        P.stroke(lambda c, s=s: (c.move_to(*T((s * mw * 0.92, my + 0.004))), c.line_to(*T((s * mw * 1.05, my - 0.012)))), "#6a3a30", 0.01)
    P.stroke(lambda c: smooth(c, [T((-0.035, my + 0.085)), T((0.0, my + 0.095)), T((0.035, my + 0.085))], closed=False), shade(rgb(f.skin), 0.85), 0.012)
    if f.beard and not paint:
        draw_beard(ctx, P, f, T, H, w, jw, jy, cw)


def draw_beard(ctx, P, f, T, H, w, jw, jy, cw):
    name, _, style = f.beard.partition(":")
    col = HAIR.get(name, name)
    if style == "short":
        # a close-trimmed beard along the jaw, and a moustache
        shape = [(-w * 0.97, 0.58), (-w * 0.92, 0.72), (-0.15, 0.86), (0.0, 0.9), (0.15, 0.86), (w * 0.92, 0.72), (w * 0.97, 0.58),
                 (jw + 0.01, jy - 0.02), (cw + 0.05, jy + 0.12), (0.0, 1.05), (-(cw + 0.05), jy + 0.12), (-(jw + 0.01), jy - 0.02)]
        P.part(lambda c: smooth(c, [T(p) for p in shape], t=0.45), col, shadow=0.1, lw=0.7)
        P.fill(lambda c: smooth(c, [T((-0.09, 0.85)), T((0.09, 0.85)), T((0.07, 0.885)), T((-0.07, 0.885))], t=0.3), "#8a4a40")
        must = [(-0.13, 0.85), (-0.08, 0.8), (0.0, 0.81), (0.08, 0.8), (0.13, 0.85), (0.05, 0.832), (0.0, 0.836), (-0.05, 0.832)]
        P.part(lambda c: smooth(c, [T(p) for p in must], t=0.4), shade(rgb(col), 1.08), shadow=0.08, lw=0.7)
        return
    shape = [(-w * 0.98, 0.6), (-w * 0.9, 0.72), (-0.16, 0.8), (-0.12, 0.83), (0.0, 0.88), (0.12, 0.83), (0.16, 0.8),
             (w * 0.9, 0.72), (w * 0.98, 0.6), (jw + 0.04, jy), (cw + 0.12, 1.08), (0.0, 1.2), (-(cw + 0.12), 1.08), (-(jw + 0.04), jy)]
    P.part(lambda c: smooth(c, [T(p) for p in shape], t=0.45), col, shadow=0.14)
    # bushy texture: curls of lighter and darker grey
    import random
    rnd = random.Random(11)
    for _ in range(70):
        x = rnd.uniform(-0.38, 0.38)
        y = rnd.uniform(0.8, 1.15) if abs(x) < 0.25 else rnd.uniform(0.68, 0.95)
        k = rnd.choice((0.75, 1.25, 1.45))
        P.stroke(lambda c, x=x, y=y: c.arc(*T((x, y)), 0.03 * H, 0.3, 2.6), shade(rgb(col), k), 0.012)
    # a moustache over the upper lip, the mouth showing beneath
    must = [(-0.15, 0.85), (-0.1, 0.79), (0.0, 0.795), (0.1, 0.79), (0.15, 0.85), (0.06, 0.825), (0.0, 0.83), (-0.06, 0.825)]
    P.part(lambda c: smooth(c, [T(p) for p in must], t=0.4), shade(rgb(col), 1.1), shadow=0.1)
    P.fill(lambda c: smooth(c, [T((-0.07, 0.85)), T((0.07, 0.85)), T((0.05, 0.875)), T((-0.05, 0.875))], t=0.3), "#7a3f37")


# --- hair ----------------------------------------------------------------------------------------------
def draw_hair(ctx, P, f, x0, y0, H, layer):
    T = lambda p: (x0 + p[0] * H, y0 + p[1] * H)
    st = f.hair
    col = f.hair_col
    w = 0.40
    if st == "bald":
        return
    def sheen(y=0.08, wd=0.26):
        P.stroke(lambda c: smooth(c, [T((-wd, y + 0.05)), T((-wd * 0.3, y - 0.02)), T((wd * 0.5, y))], closed=False), shade(rgb(col), 1.45), 0.04)
    def clump(pts, k=1.0):
        P.part(lambda c: smooth(c, [T(p) for p in pts], t=0.45), shade(rgb(col), k), shadow=0.12, lw=0.8)
    if layer == "back":
        if st in ("straight", "long", "braid", "curly"):
            ln = {"straight": 2.15, "long": 2.6, "braid": 1.3, "curly": 1.7}[st]
            wd = 0.62 if st == "curly" else 0.52
            back = [(-w - 0.06, 0.2), (-wd, 0.7), (-wd * 0.95, ln), (0.0, ln + 0.05), (wd * 0.95, ln), (wd, 0.7), (w + 0.06, 0.2), (0.0, -0.08)]
            if st == "curly":
                back = [(-0.5, 0.1), (-0.64, 0.6), (-0.58, 1.0), (-0.4, 1.1), (0.0, 1.12), (0.4, 1.1), (0.58, 1.0), (0.64, 0.6), (0.5, 0.1), (0, -0.14)]
            clump(back, 0.72)
        if st == "ponytail":
            clump([(0.3, 0.15), (0.52, 0.35), (0.58, 0.9), (0.5, 1.5), (0.4, 1.65), (0.38, 1.2), (0.36, 0.5)], 0.85)
        return
    # the cap over the skull, then the style's front clumps
    if st == "spiked":
        cap = [(-w - 0.03, 0.42), (-w - 0.05, 0.12), (-0.25, -0.12), (0.0, -0.16), (0.25, -0.12), (w + 0.05, 0.12), (w + 0.03, 0.42), (w - 0.04, 0.3), (0.0, 0.2), (-w + 0.04, 0.3)]
        clump(cap)
        spikes = [(-0.38, 0.0), (-0.22, -0.1), (-0.04, -0.16), (0.14, -0.13), (0.3, -0.06), (0.4, 0.06)]
        for i, (sx, sy) in enumerate(spikes):
            ang = math.atan2(sy - 0.25, sx) + (0.2 if i % 2 else -0.1)
            tip = (sx + math.cos(ang) * 0.24, sy + math.sin(ang) * 0.24)
            clump([(sx - 0.08, sy + 0.06), tip, (sx + 0.08, sy + 0.04)], 1.0 + 0.06 * (i % 2))
        for i in range(5):
            x = -0.28 + i * 0.14
            clump([(x - 0.07, 0.14), (x + 0.1, 0.32 + 0.03 * (i % 2)), (x + 0.07, 0.12)], 1.05)
        sheen(0.0, 0.2)
        return
    if st == "pixie":
        cap = [(-w - 0.02, 0.45), (-w - 0.04, 0.12), (-0.25, -0.08), (0.0, -0.11), (0.25, -0.08), (w + 0.04, 0.12), (w + 0.02, 0.42), (w - 0.06, 0.3), (0.05, 0.2), (-w + 0.03, 0.32)]
        clump(cap)
        # a side-swept fringe of short tapered locks
        for i in range(5):
            x = -0.3 + i * 0.13
            clump([(x - 0.02, 0.02), (x + 0.2, 0.3 + i * 0.015), (x + 0.12, 0.08)], 1.05 + 0.04 * (i % 2))
        for s in (1, -1):
            clump([(s * (w - 0.02), 0.3), (s * (w + 0.02), 0.52), (s * (w - 0.06), 0.42)], 0.95)
        sheen(0.0, 0.22)
        return
    if st == "curly_short":
        # short tight curls on top, the sides cut close above the ears
        cap = [(-w - 0.02, 0.45), (-w - 0.03, 0.15), (-0.25, -0.06), (0.0, -0.09), (0.25, -0.06), (w + 0.03, 0.15), (w + 0.02, 0.45), (w - 0.06, 0.3), (0.0, 0.2), (-w + 0.06, 0.3)]
        clump(cap, 0.92)
        import random
        rnd = random.Random(5)
        for i in range(22):
            a = math.pi * (1.05 + 0.9 * i / 21)
            r = 0.36 + rnd.uniform(-0.02, 0.03)
            x, y = math.cos(a) * r * 1.12, 0.22 + math.sin(a) * r * 0.85
            P.part(lambda c, x=x, y=y: c.arc(*T((x, y)), 0.075 * H, 0, math.tau), shade(rgb(col), rnd.choice((0.95, 1.0, 1.1))), shadow=0.2, lw=0.7)
        for i in range(6):
            x = -0.22 + i * 0.09
            P.part(lambda c, x=x: c.arc(*T((x, 0.17 + 0.02 * (i % 2))), 0.07 * H, 0, math.tau), shade(rgb(col), 1.05), shadow=0.2, lw=0.7)
        return
    if st == "curly":
        # a cloud of curls framing the face, none over it and none under the chin
        import random
        rnd = random.Random(7)
        ring = []
        for i in range(30):
            a = math.pi * (0.8 + 1.4 * i / 29)
            r = 0.56 + rnd.uniform(-0.03, 0.04)
            ring.append((math.cos(a) * r * 0.98, 0.5 + math.sin(a) * r * 1.05))
        for (x, y) in ring:
            P.part(lambda c, x=x, y=y: c.arc(*T((x, y)), 0.11 * H, 0, math.tau), shade(rgb(col), rnd.choice((0.95, 1.0, 1.08))), shadow=0.18, lw=0.8)
        for i in range(7):
            x = -0.3 + i * 0.1
            y = 0.04 + 0.05 * math.sin(i * 1.7)
            P.part(lambda c, x=x, y=y: c.arc(*T((x, y)), 0.1 * H, 0, math.tau), shade(rgb(col), 1.05), shadow=0.18, lw=0.8)
        for (x, y) in ring[::3]:
            P.stroke(lambda c, x=x, y=y: c.arc(*T((x - 0.02, y - 0.02)), 0.05 * H, 3.6, 5.4), shade(rgb(col), 1.4), 0.015)
        return
    # the shared cap: a parting, the hairline curving round the forehead and temples
    cap = [(-w - 0.04, 0.6), (-w - 0.06, 0.25), (-0.3, -0.07), (0.0, -0.12), (0.3, -0.07), (w + 0.06, 0.25), (w + 0.04, 0.6),
           (w - 0.03, 0.45), (w - 0.06, 0.28), (0.12, 0.15), (0.02, 0.2), (-0.1, 0.16), (-w + 0.06, 0.3), (-w + 0.03, 0.45)]
    clump(cap)
    part_x = 0.1
    # front clumps swept from the parting
    for i in range(4):
        x = part_x - 0.06 - i * 0.12
        clump([(part_x, -0.08), (x - 0.12, 0.22 + i * 0.03), (x - 0.02, 0.18 + i * 0.03)], 1.02 + 0.04 * (i % 2))
    for i in range(2):
        x = part_x + 0.08 + i * 0.12
        clump([(part_x + 0.02, -0.08), (x + 0.12, 0.22), (x + 0.02, 0.17)], 1.06)
    if st in ("straight", "long"):
        for s in (1, -1):
            ln = 1.9 if st == "straight" else 2.4
            clump([(s * (w - 0.02), 0.25), (s * (w + 0.12), 0.8), (s * (w + 0.1), ln), (s * (w - 0.05), ln - 0.15), (s * (w - 0.04), 0.7)], 1.0)
            clump([(s * (w - 0.06), 0.4), (s * (w + 0.02), 1.1), (s * (w - 0.04), ln - 0.4), (s * (w - 0.1), 1.0)], 1.1)
    if st == "braid":
        # a thick braid over one shoulder: overlapping plaits, tied with a band
        bx = -0.34
        for i in range(9):
            y = 0.95 + i * 0.16
            x = bx - 0.06 + (0.04 if i % 2 else 0) - i * 0.015
            w2 = 0.12 - i * 0.004
            clump([(x - w2, y - 0.08), (x + w2 * 0.3, y - 0.12), (x + w2, y + 0.02), (x - w2 * 0.2, y + 0.12)], 1.0 + 0.06 * (i % 2))
        P.fill(lambda c: c.rectangle(*T((bx - 0.25, 2.38)), 0.12 * H, 0.05 * H), "#c0392b")
        clump([(bx - 0.24, 2.42), (bx - 0.12, 2.42), (bx - 0.14, 2.62), (bx - 0.2, 2.66)], 0.95)
        clump([(-w - 0.02, 0.4), (-w + 0.04, 0.95), (-w + 0.12, 0.9), (-w + 0.04, 0.45)], 0.95)
    if st == "bun":
        P.part(lambda c: c.arc(*T((0.0, -0.18)), 0.2 * H, 0, math.tau), shade(rgb(col), 1.02), shadow=0.16, lw=0.8)
        P.stroke(lambda c: c.arc(*T((0.0, -0.18)), 0.12 * H, 3.4, 5.8), shade(rgb(col), 0.75), 0.02)
        P.stroke(lambda c: c.arc(*T((0.0, -0.18)), 0.06 * H, 0.2, 2.5), shade(rgb(col), 0.75), 0.018)
        for s in (1, -1):
            clump([(s * (w - 0.03), 0.3), (s * (w + 0.04), 0.62), (s * (w - 0.02), 0.58)], 1.05)
    if st == "ponytail":
        P.part(lambda c: smooth(c, [T((0.31, 0.1)), T((0.4, 0.13)), T((0.39, 0.2)), T((0.3, 0.17))]), "#2c6e8f", shadow=0.1)
    sheen(0.02, 0.26)


# --- the knit charts (the UV drawings) ------------------------------------------------------------------
TREE_OF_LIFE = [
    "...........G...........",
    "..........GGG..........",
    ".....G...G.G.G...G.....",
    "....GGG.G..G..G.GGG....",
    ".....G.G...G...G.G.....",
    ".......G..GGG..G.......",
    "...G....G.G.G.G....G...",
    "..GGG....GG.GG....GGG..",
    "...G.G....GGG....G.G...",
    ".....G.G...G...G.G.....",
    ".......G.G.G.G.G.......",
    ".........GGGGG.........",
    "...........B...........",
    "...........B...........",
    "..........BBB..........",
    ".........B.B.B.........",
    "........B..B..B........",
    ".......B...B...B.......",
]
MOOSE = [
    "..A.A.A...............A.A.A....",
    "..AAAAA..........S....AAAAA....",
    "....AA.........SSS......AA.....",
    "....MMM.......SSSSS.....MMM....",
    "...MMMMM..MMMMMM.SSS...MMMMM...",
    "..MM.MMMMMMMMMMMMM.S..MM.MMMMMM",
    ".M...MMMMMMMMMMMMM.......MMMMMM",
    ".....MMMMMMMMMMMM........MMMMMM",
    ".....M.M.....M.M.........M.M...",
    ".....M.M.....M.M.........M.M...",
    "....M..M....M..M........M..M...",
]
BORDER = [
    "W.W.W.W.",
    ".W...W..",
    "W.W.W.W.",
]


def stack(*blocks):
    w = max(len(r) for b in blocks for r in b)
    out = []
    for b in blocks:
        for r in b:
            out.append((r * (w // len(r) + 1))[:w] if len(r) < w else r)
    return out


def chart_sheet(path, charts):
    """The knit charts flat, as the UV drawing: one square a stitch."""
    cell = 16
    pad = 30
    wid = sum(len(c[1][0]) * cell + pad for c in charts) + pad
    hei = max(len(c[1]) * cell for c in charts) + pad * 3
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, wid, hei)
    c = cairo.Context(s)
    c.set_source_rgb(0.96, 0.95, 0.92)
    c.paint()
    x = pad
    for name, rows, cols, ground in charts:
        c.set_source_rgb(0.2, 0.2, 0.2)
        c.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        c.set_font_size(16)
        c.move_to(x, pad * 0.8)
        c.show_text(name)
        for r, row in enumerate(rows):
            for k, ch in enumerate(row):
                col = rgb(ground) if ch == "." else rgb(cols[ch])
                c.set_source_rgb(*col)
                c.rectangle(x + k * cell, pad + r * cell, cell - 1, cell - 1)
                c.fill()
                # a stitch's V
                c.set_source_rgba(0, 0, 0, 0.12)
                c.move_to(x + k * cell + 2, pad + r * cell + 2)
                c.line_to(x + k * cell + cell / 2, pad + r * cell + cell - 3)
                c.line_to(x + k * cell + cell - 3, pad + r * cell + 2)
                c.set_line_width(1)
                c.stroke()
        x += len(rows[0]) * cell + pad
    s.write_to_png(path)


# --- sheets --------------------------------------------------------------------------------------------
def sheet(path, figures, H=110, cols=None, label=True, crop=None, bg="#efe9df"):
    """Figures side by side (at most ten). crop: draw only the top of each (a bust), in heads."""
    n = len(figures)
    cols = cols or n
    rows = math.ceil(n / cols)
    heads = crop or 7.2
    cw = int(H * (3.2 if not crop else 1.75))
    ch = int(H * (heads + 1.0))
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, cw * cols, ch * rows)
    c = cairo.Context(s)
    c.set_source_rgb(*rgb(bg))
    c.paint()
    for i, f in enumerate(figures):
        cx = cw * (i % cols) + cw / 2
        cy = ch * (i // cols) + H * 0.5
        c.save()
        c.rectangle(cw * (i % cols), ch * (i // cols), cw, ch)
        c.clip()
        # a soft ground shadow
        if not crop:
            P = Pen(c, H)
            P.soft(cx, cy + Y["sole"] * H + 0.15 * H, 0.9 * H, 0.14 * H, "#000000", 0.18)
        draw_figure(c, f, cx, cy, H)
        c.restore()
        if label:
            c.set_source_rgb(*shade(rgb(bg), 1.4))
            c.rectangle(cw * (i % cols), ch * (i // cols) + ch - H * 0.7, cw, H * 0.7)
            c.fill()
            c.set_source_rgb(0.18, 0.16, 0.15)
            c.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            c.set_font_size(H * (0.2 if not crop else 0.15))
            ty = ch * (i // cols) + ch - H * 0.42
            ext = c.text_extents(f.name)
            c.move_to(cx - ext[2] / 2, ty)
            c.show_text(f.name)
            if f.note:
                c.select_font_face("sans-serif", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                c.set_font_size(H * (0.12 if not crop else 0.085))
                ext = c.text_extents(f.note)
                c.move_to(cx - ext[2] / 2, ty + H * 0.22)
                c.show_text(f.note)
    s.write_to_png(path)


GOOD_ROAD_KNIT = {"G": "#e9e2cf", "B": "#e9e2cf", "W": "#e9e2cf", "M": "#efe7d4", "A": "#efe7d4", "S": "#e9e2cf"}


def cast_figures():
    """The main quest people as designed (Lee, Bud, Ida, Carrie, Ken, Bess)."""
    tree = {"rows": stack(BORDER, TREE_OF_LIFE, BORDER), "colours": GOOD_ROAD_KNIT, "top": Y["shoulder"] + 0.06, "bottom": Y["waist"] - 0.05}
    moose = {"rows": stack(BORDER, MOOSE, BORDER), "colours": GOOD_ROAD_KNIT, "top": Y["armpit"] - 0.05, "bottom": Y["waist"] + 0.25}
    return [
        Figure("m", "medium", skin="fair", hair="pixie", hair_col="saltpepper", eyes="grey", chin="square", age="older",
               beard="saltpepper", brows=1.3, name="Lee Starbeard", note="Good Road captain",
               outfit={"top": {"kind": "sweater", "colour": "#2f4560", "turtleneck": True, "ribs": True, "chart": moose},
                       "trousers": "#3b3a3a", "boots": "#2a211c", "over": [{"kind": "peacoat", "colour": "#1d2536", "buttons": "#c9a64a"}],
                       "hat": {"kind": "captain", "colour": "#1d2536"}}),
        Figure("m", "large", skin="tan", hair="curly_short", hair_col="brown", eyes="hazel", chin="square", freckles=True,
               beard="brown:short", brows=1.35, name="Bud Early", note="Good Road farmer, beekeeper",
               outfit={"top": {"kind": "sweater", "colour": "#6b7d3a", "turtleneck": True, "ribs": True, "chart": tree},
                       "trousers": "#4f6a8a", "boots": "#4a3426"}),
        Figure("f", "large", skin="tan", hair="curly", hair_col="brown", eyes="hazel", chin="round", freckles=True,
               name="Ida Knot", note="Good Road; frazzled, distracted",
               outfit={"top": {"kind": "sweater", "colour": "#a8742a", "turtleneck": True, "ribs": True, "chart": tree},
                       "trousers": "#5a4a3a", "boots": "#4a3426", "over": [{"kind": "apron", "colour": "#c7a46a", "pocket": True}]}),
        Figure("f", "large", skin="warm", hair="bun", hair_col="auburn", eyes="brown", chin="round", lips="#b8524a",
               name="Carrie Drop", note="the Capital's grocer",
               outfit={"top": {"kind": "blouse", "colour": "#e8dcc4", "collar": "#f6f1e6"}, "sleeve": "#8c3b3b", "trousers": "#4d3b52",
                       "boots": "#3a2a22", "over": [{"kind": "apron", "colour": "#2f6b5a", "bib": True, "pocket": True}],
                       "hat": {"kind": "headscarf", "colour": "#c4553a"}}),
        Figure("m", "thin", skin="brown", hair="ponytail", hair_col="black", eyes="dark", chin="v", age="older", brows=1.2,
               name="Ken Nell", note="Crystal musher, breeder",
               outfit={"top": {"kind": "kuspuk", "colour": "#3f7a4a", "trim": "#d8c39a", "rickrack": "#c0392b"},
                       "trousers": "#3a3632", "boots": "#5a4230", "boot_height": 0.5, "gloves": "#6b4a30"}),
        Figure("f", "medium", skin="porcelain", hair="braid", hair_col="copper", eyes="green", chin="v", freckles=True,
               name="Bess Friend", note="Research Station vet",
               outfit={"top": {"kind": "kuspuk", "colour": "#8e2a2a", "trim": "#efe4cc", "rickrack": "#2f5d8a"},
                       "trousers": "#2f3540", "boots": "#4a3426", "boot_height": 0.5}),
    ]


def main():
    os.makedirs(OUT, exist_ok=True)
    base = {"base": "#8a8f98", "boots": "#5b5f66", "boot_height": 0.15}
    bodies = []
    for sex, word in (("f", "Female"), ("m", "Male")):
        for build in ("thin", "medium", "large"):
            bodies.append(Figure(sex, build, skin={"thin": "fair", "medium": "olive", "large": "brown"}[build],
                                 hair="bun" if sex == "f" else "pixie", hair_col="espresso", outfit=dict(base),
                                 name="%s, %s" % (word, build), chin="round" if sex == "f" else "square"))
    sheet(os.path.join(OUT, "bodies.png"), bodies, H=110)

    heads = [
        Figure("f", skin="fair", hair="braid", hair_col="auburn", eyes="green", freckles=True, name="Braided", note="heart face, freckles", chin="v"),
        Figure("f", skin="deep", hair="curly", hair_col="black", eyes="dark", lips="#9e4b45", name="Curly", note="round face", face="round"),
        Figure("f", skin="porcelain", hair="straight", hair_col="blond", eyes="blue", name="Straight", note="oval face"),
        Figure("f", skin="tan", hair="pixie", hair_col="copper", eyes="hazel", name="Pixie", note="V chin", chin="v"),
        Figure("f", skin="olive", hair="bun", hair_col="espresso", eyes="brown", name="Bun", note="soft square jaw", chin="square"),
        Figure("f", skin="warm", hair="ponytail", hair_col="brown", eyes="amber", name="Ponytail", note="round chin"),
        Figure("m", skin="brown", hair="spiked", hair_col="black", eyes="brown", name="Spiked", note="square jaw", chin="square"),
        Figure("m", skin="fair", hair="straight", hair_col="platinum", eyes="grey", name="Straight (m)", note="long face", face="long", chin="v"),
        Figure("m", skin="olive", hair="curly", hair_col="espresso", eyes="green", name="Curly (m)", note="round jaw"),
        Figure("m", skin="warm", hair="pixie", hair_col="copper", eyes="blue", name="Cropped", note="square jaw", chin="square", freckles=True),
    ]
    for h in heads:
        h.outfit = {"top": {"kind": "blouse", "colour": "#7d8c9c"}}
    sheet(os.path.join(OUT, "heads.png"), heads, H=150, cols=5, crop=2.3)

    cast = cast_figures()
    sheet(os.path.join(OUT, "main_cast.png"), cast, H=110)
    sheet(os.path.join(OUT, "main_cast_faces.png"), cast, H=170, crop=2.2)
    chart_sheet(os.path.join(OUT, "knit_charts.png"), [
        ("Tree of life (Bud's sweater)", stack(BORDER, TREE_OF_LIFE, BORDER), {"G": "#e9e2cf", "B": "#e9e2cf", "W": "#e9e2cf"}, "#6b7d3a"),
        ("Moose (Lee's sweater)", stack(BORDER, MOOSE, BORDER), {"M": "#efe7d4", "A": "#efe7d4", "S": "#e9e2cf", "W": "#e9e2cf"}, "#2f4560")])


if __name__ == "__main__":
    main()
