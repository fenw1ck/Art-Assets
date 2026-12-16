"""Fur cards and the X-back harness for the sled dogs (owner, 15 Dec 2026).

Fur cards are the usual game trick for fluff: small cut-out cards carrying a tuft texture
(fur_tuft.png, alpha-cut), rooted in the body and lifted off it along the way the fur lies. They grow
on the ruff (neck, cheeks behind the skull, chest), the tail brush, and the "pants" on the back of
the thighs. Each card stores its root position and the body's normal there ("root", "rootn"), so the
coat rules colour it like the fur it grows from.

The harness is its own part, so the game can put it on and take it off. Cards whose roots lie under
a strap go in their own part too ("fur under harness"), hidden while the harness is on, so the
straps lie flat on the coat.

X-back: a collar round the base of the neck, a strap down the chest and between the front legs, side
straps back along the lower ribs that rise over the loin and cross on the back, and a loop above the
tail where the tug line clips on. Only the dog's left half is drawn; the Mirror makes the X.
"""
import math, random
from mathutils import Vector
from PIL import Image, ImageDraw


def tuft_texture(path, w=64, h=128, seed=3):
    """A soft clump of fur, root at the bottom, white (the coat colours it), cut-out alpha: wide
    overlapping locks with rounded tips, fuller in the middle, so cards read fluffy, not spiky."""
    rnd = random.Random(seed)
    S = 4
    im = Image.new("RGBA", (w * S, h * S), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    for i in range(16):
        x0 = (0.12 + 0.76 * rnd.random()) * w * S
        lean = rnd.uniform(-0.12, 0.12) * w * S
        mid = 1 - abs(x0 / (w * S) - 0.5) * 1.4       # longer locks in the middle: a rounded clump
        top = (0.08 + 0.45 * (1 - mid) + rnd.uniform(0, 0.12)) * h * S
        bw = rnd.uniform(0.16, 0.26) * w * S
        pts_l, pts_r = [], []
        for k in range(15):
            t = k / 14
            y = h * S - t * (h * S - top)
            cx = x0 + lean * t * t
            half = bw * math.sqrt(max(0.0, 1 - t ** 3)) / 2      # full body, rounded tip
            pts_l.append((cx - half, y))
            pts_r.append((cx + half, y))
        shade = int(255 * rnd.uniform(0.86, 1.0))
        d.polygon(pts_l + pts_r[::-1], fill=(shade, shade, shade, 255))
    im = im.resize((w, h), Image.LANCZOS)
    px = im.load()                          # roots a little darker (depth in the coat)
    for y in range(h):
        f = 0.8 + 0.2 * min(1.0, (h - y) / (0.5 * h))
        for x in range(w):
            r, g, b, a = px[x, y]
            px[x, y] = (int(r * f), int(g * f), int(b * f), a)
    im.save(path)
    return path


def _seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length, t, ab.normalized()


def card_sites(faces, P, k, H, D, rnd):
    """Where cards grow: (root, normal, flow direction, length, width) on the dog's left half."""
    sh_y = P["withers"][1] + 0.03 * k
    cr_y = P["croup"][1] - 0.04 * k
    tail = [Vector(P[n]) for n in ("tail0", "tail1", "tail2", "tail3", "tail4")]
    want = {"ruff": 150, "tail": 80, "pants": 60}
    pools = {r: [] for r in want}
    for f in faces:
        c, n = f.calc_center_median(), f.normal
        if c.x < 0.004 * k:
            continue
        a = f.calc_area()
        d_tail = min(_seg_dist(c, tail[i], tail[i + 1])[0] for i in range(4))
        if d_tail < 0.075 * k and c.y < cr_y + 0.06 * k and c.z > H - 0.06 * k:
            pools["tail"].append((f, a))
        elif sh_y - 0.08 * k < c.y < sh_y + 0.085 * k and c.z > H - 0.16 * k:
            pools["ruff"].append((f, a))
        elif c.y < cr_y + 0.12 * k and 0.17 * k < c.z < H - 0.08 * k and n.y < -0.15 and c.x > 0.025 * k:
            pools["pants"].append((f, a))
    sites = []
    for region, pool in pools.items():
        if not pool:
            continue
        total = sum(a for _, a in pool)
        for _ in range(want[region]):
            x = rnd.uniform(0, total)
            for f, a in pool:
                x -= a
                if x <= 0:
                    break
            vs = [v.co for v in f.verts]
            w = [rnd.random() for _ in vs]
            s = sum(w)
            p = sum((v * (wi / s) for v, wi in zip(vs, w)), Vector())
            n = f.normal.copy()
            if region == "ruff":
                flow, lift, L, W = Vector((0, -0.75, -0.45)), 0.32, 0.05, 0.048
            elif region == "pants":
                flow, lift, L, W = Vector((0, -0.35, -1.0)), 0.28, 0.045, 0.045
            else:
                i = min(range(4), key=lambda i: _seg_dist(p, tail[i], tail[i + 1])[0])
                axis = (tail[i + 1] - tail[i]).normalized()
                flow, lift, L, W = axis, 0.62, 0.06, 0.05
            t = flow - n * flow.dot(n)
            if t.length < 1e-4:
                t = Vector((0, -1, 0)) - n * (-n.y)
            t.normalize()
            lift += rnd.uniform(-0.1, 0.1)
            dirv = (t * math.cos(lift) + n * math.sin(lift)).normalized()
            s_ = rnd.uniform(0.8, 1.2)
            sites.append((region, p, n, dirv, L * k * s_, W * k * s_))
    return sites


def add_card(bm, uv, root_l, rootn_l, site, mat, rnd):
    region, p, n, d, L, W = site
    side = n.cross(d).normalized()
    ang = rnd.uniform(-0.35, 0.35)          # a little twist, so the cards don't line up
    side = (side * math.cos(ang) + d.cross(side) * math.sin(ang)).normalized()
    r0 = p - n * 0.004
    tip = r0 + d * L
    co = (r0 - side * W / 2, r0 + side * W / 2, tip + side * W * 0.5, tip - side * W * 0.5)
    vs = [bm.verts.new(c) for c in co]
    for v in vs:
        v[root_l] = p
        v[rootn_l] = n
    f = bm.faces.new(vs)
    f.material_index = mat
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    return f


def catmull(points, per=10):
    pts = [Vector(p) for p in points]
    pts = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for j in range(per):
            t = j / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t))
    out.append(pts[-2])
    return out


def harness_paths(P, k, H, D):
    """The strap centre lines on the dog's left half (x >= 0), before projection onto the coat."""
    sh_y = P["withers"][1] + 0.03 * k
    cr_y = P["croup"][1] - 0.04 * k
    collar = [(0, sh_y - 0.035 * k, H + 0.075 * k), (0.06 * k, sh_y - 0.005 * k, H + 0.03 * k),
              (0.085 * k, sh_y + 0.03 * k, H - 0.04 * k), (0.06 * k, sh_y + 0.065 * k, H - 0.11 * k),
              (0, sh_y + 0.08 * k, H - 0.15 * k)]
    chest = [(0, sh_y + 0.08 * k, H - 0.15 * k), (0, sh_y + 0.03 * k, H - D + 0.02 * k),
             (0.012 * k, sh_y - 0.06 * k, H - D - 0.005 * k)]
    side = [(0.012 * k, sh_y - 0.06 * k, H - D - 0.005 * k), (0.075 * k, sh_y - 0.15 * k, H - D + 0.03 * k),
            (0.11 * k, 0.0, H - D * 0.62), (0.1 * k, cr_y + 0.26 * k, H - 0.11 * k),
            (0.06 * k, cr_y + 0.2 * k, H - 0.03 * k), (0, cr_y + 0.15 * k, H + 0.0 * k),
            (0.045 * k, cr_y + 0.08 * k, H - 0.02 * k), (0.02 * k, cr_y + 0.035 * k, H - 0.02 * k)]
    return {"collar": collar, "chest": chest, "side": side}


def project(tree, q, P, k, H, D):
    """Put a point onto the coat, casting in from outside, away from the body's centre line there."""
    sh_y = P["withers"][1] + 0.03 * k
    zc = H - D / 2 if q.y < sh_y - 0.02 * k else H - 0.05 * k
    out = Vector((q.x, 0, q.z - zc))
    if out.length < 1e-4:
        out = Vector((0, 0, 1))
    out.normalize()
    hit, nor, _, _ = tree.ray_cast(q + out * 0.25, -out)
    if hit is None:
        return q, out
    return hit, nor


def harness(bm, tree, P, k, H, D, mat, width=0.022, lift=0.0045):
    """Strap ribbons on the coat; returns the strap centre samples (for clearing fur under them)."""
    samples = []
    for name, pts in harness_paths(P, k, H, D).items():
        line = [project(tree, q, P, k, H, D) for q in catmull(pts, per=12)]
        prev = None
        for i, (p, n) in enumerate(line):
            a = line[max(i - 1, 0)][0]
            b = line[min(i + 1, len(line) - 1)][0]
            tan = (b - a).normalized()
            side = n.cross(tan).normalized()
            base = p + n * lift * k
            pair = (bm.verts.new(base + side * width * k / 2), bm.verts.new(base - side * width * k / 2))
            if prev:
                f = bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
                f.material_index = mat
            prev = pair
            samples.append(p)
    # the tug loop above the tail
    end = line[-1][0]
    nrm = line[-1][1]
    ring = []
    for j in range(10):
        a = 2 * math.pi * j / 10
        ring.append(end + nrm * (0.012 * k + 0.01 * k * (1 + math.sin(a))) + Vector((0, -0.012 * k * math.cos(a), 0)))
    outer = [bm.verts.new(v + Vector((0.004 * k, 0, 0))) for v in ring]
    inner = [bm.verts.new(v - Vector((0.004 * k, 0, 0))) for v in ring]
    for j in range(10):
        f = bm.faces.new((outer[j], outer[(j + 1) % 10], inner[(j + 1) % 10], inner[j]))
        f.material_index = mat
    return samples
