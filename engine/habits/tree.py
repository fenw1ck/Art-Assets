"""Tree habit (first subject: weeping willow, Salix babylonica).

grow(): a woody framework that grows over years, plus this year's leafy shoots.
  - Height and trunk diameter follow saturating curves of age. The trunk divides low into
    scaffold limbs; limbs carry secondary branches, those carry tertiaries. Each order
    starts at its own elevation and bends down along its length (the wood's set sag under
    its own weight), more for thinner, later orders: the arching dome of a weeping tree.
  - Every branch is drawn from a fixed sequence of random numbers whether or not it exists
    yet, and appears when its parent is old enough, so the same seed grown longer keeps
    every branch it had: stages are one tree.
  - Branchlets (this year's shoots) leave the arching branches and hang straight down under
    gravity, stopping short of the ground. They carry the leaves.
  - Seasons from the day of the year: leaves expand in spring, turn yellow and fall in
    autumn (some lie on the ground), and in winter the tree is bare with golden twigs.
  - A first-year cutting is a single whip whose few shoots arch over and carry leaves.
build(): bark tubes (furrowed, flared at the root), twigs, leaves (numpy, ~100k), litter.
checks(): habit rules for the validator.
"""
import math
import random

import numpy as np

UP = np.array([0.0, 0.0, 1.0])


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def season(P, day, dead):
    Lf = P["leaf"]
    doy = day % 365
    if dead or doy >= Lf["leaf_fall_end_day"]:
        return "winter", 1.0
    if doy < Lf["leaf_out_days"]:
        return "spring", doy / Lf["leaf_out_days"]
    if doy < Lf["autumn_start_day"]:
        return "summer", 0.0
    return "autumn", (doy - Lf["autumn_start_day"]) / (Lf["leaf_fall_end_day"] - Lf["autumn_start_day"])


def _path(p0, az, e0, e1, L, step, rw, power=1.5, floor=8.0):
    n = max(2, int(L / step) + 1)
    pts = [np.asarray(p0, float)]
    a = az
    for i in range(1, n + 1):
        t = i / n
        e = math.radians(e0 + (e1 - e0) * t ** power)
        a += rw.uniform(-0.05, 0.05)
        d = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        q = pts[-1] + d * L / n
        q[2] = max(q[2], floor)
        pts.append(q)
    return np.array(pts)


def _at(pts, t):
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    s = t * cum[-1]
    i = min(len(pts) - 2, max(0, int(np.searchsorted(cum, s) - 1)))
    f = (s - cum[i]) / max(cum[i + 1] - cum[i], 1e-9)
    return pts[i] + (pts[i + 1] - pts[i]) * f, unit(pts[i + 1] - pts[i])


def grow(P, day, seed=7, setting="ground", dead=False, env=None):
    T, Lf = P["tree"], P["leaf"]
    Y = day / 365.0
    H = T["start_height"] + (T["height_max"] - T["start_height"]) * (1 - math.exp(-Y / T["height_tau_years"]))
    D = max(1.8, T["trunk_diameter_max"] * (1 - math.exp(-Y / T["trunk_tau_years"])))
    sea, sea_t = season(P, day, dead)
    whip = Y < 1.5
    rng = random.Random(seed)
    plant = {"subject": P["id"], "day": day, "seed": seed, "setting": setting, "dead": dead, "habit": "tree",
             "season": sea, "season_t": sea_t, "years": Y, "height": H, "trunk_diameter": D,
             "shoots": [], "leaves": [], "flowers": [], "apexes": [], "whip": whip}
    step = T["wood_step"]
    # trunk
    lean_az = rng.uniform(0, 2 * math.pi)
    lean = math.radians(T["lean_degrees"]) * rng.uniform(.3, 1)
    fork = min(max(H * T["fork_height_fraction"], T["fork_height_range"][0]), T["fork_height_range"][1])
    trunk = _path([0, 0, 0], lean_az, 90 - math.degrees(lean), 90 - math.degrees(lean) * 1.5, fork, step / 2,
                  random.Random(seed + 1), floor=0)
    def add(points, radius, parent, order, annual=False, leafy=False, sid=None):
        # ids are paths (T, L2, L2.3, L2.3.1, L2.3.b4): the same branch has the same id at every age
        plant["shoots"].append({"id": sid, "parent": parent, "points": points.tolist(), "radius": radius,
                                "order": order, "annual": annual, "leafy": leafy})
        plant["apexes"].append({"shoot": sid, "at": points[-1].tolist(), "tangent": unit(points[-1] - points[-2]).tolist()})
        return sid

    def radii(n, r0, r1, flare=False):
        out = []
        for i in range(n):
            t = i / max(1, n - 1)
            r = r0 * (1 - t) ** 1.25 + r1 * t ** 2
            out.append(r)
        return out

    tid = add(trunk, radii(len(trunk), D / 2, (D / 2 * 0.7) if not whip else D / 2 * 0.85), None, 0, leafy=whip, sid="T")
    top = trunk[-1]
    if whip:  # the cutting's whip above the trunk is the future leading limb
        lead = _path(top, lean_az, 88, 80, H - fork, step / 2, random.Random(seed + 2))
        add(lead, radii(len(lead), D / 2 * 0.85, 0.3), "T", 1, leafy=True, sid="L0")
    L_ = T["limbs"]
    n_limbs = rng.randint(*L_["count"])
    az0 = rng.uniform(0, 2 * math.pi)
    twig_parents = []
    for i in range(6):
        r = [rng.random() for _ in range(8)]
        if i >= n_limbs:
            continue
        az = az0 + 2 * math.pi * i / n_limbs + (r[0] - .5) * 0.6
        if whip:  # the cutting's first shoots, from the top of the whip, arching over
            if i == 0:
                continue
            at, _ = _at(lead, 0.45 + 0.5 * r[1])
            L = H * (0.28 + 0.15 * r[2])
            pts = _path(at, az, 35 + 15 * r[3], -75, L, 6, random.Random(seed * 50 + i), power=1.2)
            add(pts, radii(len(pts), 0.35, 0.15), "L0", 2, annual=True, leafy=True, sid=f"W{i}")
            continue
        birth = 0.0 if i == 0 else lerp(*L_["births"], r[4])
        if Y < birth:
            continue
        g = smooth((Y - birth) / 3.0 + 0.25)
        L = lerp(*L_["length_fraction"], r[2]) * (H - fork) * g * (1.0 if i == 0 else 0.92)
        e0 = lerp(*L_["elevation_start"], r[3]) + (12 if i == 0 else 0)  # one limb leads, more upright
        e1 = lerp(*L_["elevation_end"], r[5]) - 10 * min(1, Y / 20)  # older wood has set further over
        start = top + np.array([math.cos(az), math.sin(az), 0]) * D * 0.25
        if i == 0:
            start = top
        pts = _path(start, az, e0, e1, L, step, random.Random(seed * 50 + i), power=L_.get("power", 1.5))
        r0 = D / 2 * 0.5
        lid = add(pts, radii(len(pts), r0, 0.5), tid, 1, sid=f"L{i}")
        twig_parents.append((lid, pts, 0.72, i))
        _children(P, plant, add, pts, r0, lid, az, Y, birth, H, "secondary", seed * 1000 + i * 37, twig_parents, i)
    # this year's hanging branchlets
    if not whip:
        B = T["branchlet"]
        for (pid, pts, frm, sys_) in twig_parents:
            rb = random.Random(f"{seed}:{pid}")
            Lp = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
            k = 0
            s = frm * Lp
            while k < B["max_per_parent"] and s < Lp - 5:
                rr = [rb.random() for _ in range(6)]
                p, tg = _at(pts, s / Lp)
                hang = p[2] - lerp(*B["clearance"], rr[0])
                Lb = min(B["length_max"], hang) * (0.6 + 0.4 * rr[1] ** 0.5) * min(1.0, 0.25 + Y / 8)  # a ragged hem
                if Lb > 15:
                    side = unit(np.cross(tg, UP)) * (1 if rr[2] > .5 else -1)
                    d0 = unit(tg * 0.6 + side * 0.5 + UP * 0.15)
                    bpts = [p]
                    d = d0
                    ns = max(3, int(Lb / 6))
                    sway = (rr[3] - .5) * 0.06
                    for j in range(ns):
                        f = j / ns
                        d = unit(d * (1 - min(1, 0.35 + f)) + (-UP + side * sway + unit([p[0], p[1], 0]) * 0.04) * min(1, 0.35 + f))
                        q = bpts[-1] + d * Lb / ns
                        q[2] = max(q[2], 5.0)
                        bpts.append(q)
                    bpts = np.array(bpts)
                    add(bpts, [B["diameter"] / 2] * len(bpts), pid, 9, annual=True, leafy=True, sid=f"{pid}.b{k}")
                s += B["spacing"] * (0.7 + 0.6 * rr[4])
                k += 1
    # leaf summaries for the validator (the leaves themselves are built in build())
    if sea != "winter":
        Lmax = min(Lf["leaf_length"][1], Lf["typical_length"] * (1.0 if not whip else 0.75))
        for s in plant["shoots"]:
            if s["leafy"]:
                plant["leaves"].append({"base": s["points"][0], "shoot": s["id"], "leaf": Lmax * (sea_t if sea == "spring" else 1),
                                        "petiole": 0.8, "diameter": Lmax, "senescence": sea_t if sea == "autumn" else 0.0,
                                        "age": 30, "attach": s["points"][-1], "extent": [s["points"][-1]]})
    return plant


def _children(P, plant, add, pts, r0, pid, az_parent, Y, birth, H, order_name, seed, twig_parents, sys_):
    T = P["tree"]
    C = T[order_name]
    nxt = "tertiary" if order_name == "secondary" else None
    rc = random.Random(seed)
    Lp = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
    spacing = C["spacing_fraction"] * H
    for j in range(C["max"]):
        r = [rc.random() for _ in range(8)]
        t = C["from"] + (j * spacing + r[0] * spacing * 0.4) / max(Lp, 1)
        if t > 0.96:
            continue
        cb = birth + 1 + t * 2.5 + r[1]
        if Y < cb:
            continue
        p, tg = _at(pts, t)
        side = 1 if j % 2 == 0 else -1
        az = math.atan2(tg[1], tg[0]) + side * math.radians(45 + 40 * r[2])
        g = smooth((Y - cb) / 3.0 + 0.3)
        L = lerp(*C["length_fraction"], r[3]) * H * (1 - 0.45 * t) * g
        if L < 20:
            continue
        e0 = lerp(*C["elevation_start"], r[4])
        e1 = lerp(*C["elevation_end"], r[5])
        cpts = _path(p, az, e0, e1, L, T["wood_step"] * 0.8, random.Random(seed * 13 + j))
        rr0 = max(0.6, r0 * (1 - t) * 0.55)
        cid = add(cpts, [max(0.3, rr0 * (1 - k / max(1, len(cpts) - 1)) ** 0.8) for k in range(len(cpts))], pid,
                  2 if order_name == "secondary" else 3, sid=f"{pid}.{j}")
        twig_parents.append((cid, cpts, 0.25 if order_name == "tertiary" else 0.5, sys_))
        if nxt:
            _children(P, plant, add, cpts, rr0, cid, az, Y, cb, H, nxt, seed * 31 + j, twig_parents, sys_)


def checks(P, plants):
    out = []
    for stage, pl in plants.items():
        tw = [s for s in pl["shoots"] if s["order"] == 9]
        if tw:
            up = sum(1 for s in tw if s["points"][-1][2] > s["points"][0][2] - 5)
            out.append((stage, "branchlets hang", up == 0, f"{up} of {len(tw)} branchlets not hanging"))
        low = min([p[2] for s in pl["shoots"] if s["order"] > 0 for p in s["points"]] or [99])
        out.append((stage, "no branch or twig lies on the ground", low >= 4.9, f"lowest {low:.1f} cm"))
        if stage == "mature":
            xs = np.array([p for s in pl["shoots"] for p in s["points"]])
            w = max(np.ptp(xs[:, 0]), np.ptp(xs[:, 1]))
            h = xs[:, 2].max()
            out.append((stage, "crown about as wide as tall", 0.7 < w / h < 1.7, f"width {w / 100:.1f} m, height {h / 100:.1f} m"))
    return out


# --------------------------------------------------------------------------- geometry
def _bark_tube(pts, radii, B, rng, flare=False, sides=16, base_col=None):
    pts = np.asarray(pts, float)
    n = len(pts)
    V, C, F = [], [], []
    prev = None
    nf = B["furrows"]
    ph = rng.uniform(0, 6.28)
    bc = np.array(base_col if base_col is not None else B["colour"])
    fc = np.array(B["colour_furrow"])
    for i in range(n):
        t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        x = np.cross(t, UP) if prev is None else prev - t * np.dot(prev, t)
        if np.linalg.norm(x) < 1e-6:
            x = np.array([1.0, 0, 0])
        x = unit(x)
        y = np.cross(t, x)
        prev = x
        z = pts[i][2]
        for s in range(sides):
            a = 2 * math.pi * s / sides
            r = radii[i]
            if flare:
                r *= 1 + 0.55 * math.exp(-z / (radii[0] * 1.4)) * (0.75 + 0.25 * math.cos(5 * a + ph))
            fur = 0.5 + 0.5 * math.sin(nf * a + ph + 0.04 * z + 0.6 * math.sin(0.11 * z + a * 3))
            depth = fur ** 3
            r *= 1 - 0.07 * depth * min(1, radii[i] / 4)
            V.append(pts[i] + (x * math.cos(a) + y * math.sin(a)) * r)
            C.append(bc * (1 - depth * min(1, radii[i] / 4)) + fc * depth * min(1, radii[i] / 4))
    for i in range(n - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            F.append((a, b, b + sides, a + sides))
    return V, F, C


def _leaves_for(P, plant, shoots, rng):
    """Numpy leaf geometry for a group of leafy shoots."""
    Lf = P["leaf"]
    sea, st = plant["season"], plant["season_t"]
    if sea == "winter":
        return None
    n_t = 5
    ts = np.linspace(0, 1, n_t)
    hw = 0.5 * np.sin(np.pi * np.clip(ts ** 0.6, 0, 1)) ** 0.8
    hw[-1] = 0.0
    xs, ys, zs, tt = [], [], [], []
    for i, t in enumerate(ts):
        for sgn in (-1, 0, 1):
            xs.append(t)
            ys.append(sgn * hw[i])
            zs.append(0.18 * hw[i] * (1 - abs(sgn)))  # raised midrib (keeled)
            tt.append(t)
    xs, ys, zs, tt = map(np.array, (xs, ys, zs, tt))
    nv = len(xs)
    tF = []
    for i in range(n_t - 1):
        for j in range(2):
            a = i * 3 + j
            tF.append((a, a + 3, a + 4, a + 1))
    tF = np.array(tF)
    bases, X, Z, Ls, cols = [], [], [], [], []
    ph = math.radians(Lf["phyllotaxis_degrees"])
    top, young, aut = np.array(Lf["colour_top"]), np.array(Lf["colour_young"]), np.array(Lf["colour_autumn"])
    for s in shoots:
        pts = np.array(s["points"])
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        Ltot = cum[-1]
        start = 3.0 if s["order"] == 9 else Ltot * (0.35 if s["order"] == 0 else 0.1)
        pos = np.arange(start, Ltot - 0.5, Lf["spacing"])
        if len(pos) == 0:
            continue
        idx = np.clip(np.searchsorted(cum, pos) - 1, 0, len(seg) - 1)
        f = (pos - cum[idx]) / np.maximum(seg[idx], 1e-6)
        P_ = pts[idx] + (pts[idx + 1] - pts[idx]) * f[:, None]
        Tg = (pts[idx + 1] - pts[idx]) / np.maximum(seg[idx], 1e-6)[:, None]
        k = np.arange(len(pos)) + rng.randint(0, 9)
        ref = np.where(np.abs(Tg[:, 2:3]) > 0.9, np.array([[1.0, 0, 0]]), np.array([[0, 0, 1.0]]))
        e1 = np.cross(Tg, ref)
        e1 /= np.linalg.norm(e1, axis=1, keepdims=True)
        e2 = np.cross(Tg, e1)
        th = k * ph
        R = e1 * np.cos(th)[:, None] + e2 * np.sin(th)[:, None]
        u = (pos - start) / max(Ltot - start, 1)
        ang = np.radians(Lf["angle_to_shoot"][0] + (Lf["angle_to_shoot"][1] - Lf["angle_to_shoot"][0]) * np.array([rng.random() for _ in pos]))
        Xd = Tg * np.cos(ang)[:, None] + R * np.sin(ang)[:, None] - UP[None, :] * 0.3
        Xd /= np.linalg.norm(Xd, axis=1, keepdims=True)
        Cc = np.cross(Tg, R)
        Zn = np.cross(Xd, Cc)
        Zn *= np.sign(np.sum(Zn * R, axis=1, keepdims=True) + 1e-6)
        Zn += UP[None, :] * 0.25
        Zn -= Xd * np.sum(Zn * Xd, axis=1, keepdims=True)
        Zn /= np.linalg.norm(Zn, axis=1, keepdims=True) + 1e-9
        size = Lf["typical_length"] * (0.45 + 0.55 * np.sin(np.pi * np.clip(u * 1.15 + 0.1, 0, 1)) ** 0.6)
        size *= np.array([rng.uniform(.85, 1.15) for _ in pos])
        if plant["whip"]:
            size *= 0.75
        size = np.minimum(size, Lf["leaf_length"][1])
        yfac = u > 0.93  # the youngest leaves at the tip
        c = np.tile(top, (len(pos), 1)) * np.array([rng.uniform(.9, 1.1) for _ in pos])[:, None]
        c[yfac] = young
        keep = np.ones(len(pos), bool)
        if sea == "spring":
            size *= st
            c = c * st + young * (1 - st)
        elif sea == "autumn":
            thr = np.array([rng.random() for _ in pos])
            turn = np.clip((st * 1.6 - thr * 0.8), 0, 1)
            c = c * (1 - turn[:, None]) + aut * turn[:, None]
            keep = thr > st ** 1.4 * 0.9
        bases.append((P_ + Xd * 0.8)[keep])
        X.append(Xd[keep])
        Z.append(Zn[keep])
        Ls.append(size[keep])
        cols.append(c[keep])
    if not bases:
        return None
    B_, X_, Z_, L_, C_ = map(np.concatenate, (bases, X, Z, Ls, cols))
    Yv = np.cross(Z_, X_)
    W_ = L_ * Lf["width_ratio"]
    V = (B_[:, None, :] + X_[:, None, :] * (xs[None, :, None] * L_[:, None, None])
         + Yv[:, None, :] * (ys[None, :, None] * W_[:, None, None])
         + Z_[:, None, :] * (zs[None, :, None] * W_[:, None, None] - 0.12 * (xs[None, :, None] ** 2) * L_[:, None, None]))
    N = len(B_)
    F = (tF[None, :, :] + (np.arange(N) * nv)[:, None, None]).reshape(-1, 4)
    col = C_[:, None, :] * (0.9 + 0.14 * tt[None, :, None]) * np.where(np.abs(ys) < 1e-6, 1.06, 1.0)[None, :, None]
    return V.reshape(-1, 3), F, col.reshape(-1, 3), N


def build(P, plant, rng):
    import scene
    Lf, B = P["leaf"], P["bark"]
    mats = {"leaf": scene._material("leaf", "leaf", 0.4, backface=tuple(Lf["colour_under"])),
            "bark": scene._material("bark", "stem", 0.85),
            "twig": scene._material("twig", "stem", 0.5),
            "litter": scene._material("litter", "soil", 0.9)}
    idx = 10
    sh = {s["id"]: s for s in plant["shoots"]}
    # group by scaffold limb so each limb system is one object (edges between systems)
    def system(s):
        while s["parent"] is not None and s["order"] > 1:
            s = sh[s["parent"]]
        return s["id"]
    groups = {}
    for s in plant["shoots"]:
        groups.setdefault(0 if s["order"] == 0 else system(s), []).append(s)
    winter = plant["season"] == "winter"
    for gid, ss in groups.items():
        wood = scene.MeshBatch()
        twig = scene.MeshBatch()
        for s in ss:
            pts = np.array(s["points"])
            if s["order"] == 9 or (s["annual"] and s["order"] < 9):
                c = np.array(B["colour_twig_winter"] if winter else B["colour_twig"])
                twig.add(*scene.tube_geometry(pts, s["radius"], lambda t, a: c * (0.95 + .1 * t), 4))
            else:
                if len(pts) > 2 and s["order"] < 3:
                    pts = scene._catmull(pts, 2)
                rad = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(s["radius"])), s["radius"])
                sides = 20 if s["order"] == 0 else (12 if s["order"] == 1 else 7)
                base_col = B["colour"] if rad[0] > 6 else (np.array(B["colour"]) * 0.5 + np.array(B["colour_branch"]) * 0.5 if rad[0] > 2.5 else B["colour_branch"])
                if plant["whip"]:
                    base_col = B["colour_twig_winter"] if winter else B["colour_twig"]
                v, f, c = _bark_tube(pts, rad, B, rng, flare=(s["order"] == 0 and not plant["whip"]), sides=sides, base_col=base_col)
                wood.add(v, f, c)
        wood.emit(f"wood{gid}", mats["bark"], idx)
        idx += 1
        twig.emit(f"twigs{gid}", mats["twig"], idx)
        idx += 1
        leafy = [s for s in ss if s["leafy"]]
        res = _leaves_for(P, plant, leafy, rng)
        if res is not None:
            V, F, C, n = res
            scene.mesh_fast(f"leaves{gid}", V, F, C, mats["leaf"], idx)
            idx += 1
    # leaf litter under the crown in autumn and winter
    if plant["season"] in ("autumn", "winter") and not plant["whip"]:
        n = int(4000 * (1.0 if plant["season"] == "winter" else plant["season_t"]))
        if n > 0:
            R = max(abs(p[0]) for s in plant["shoots"] for p in s["points"])
            ang = np.array([rng.uniform(0, 6.283) for _ in range(n)])
            rad = R * np.sqrt(np.array([rng.uniform(0.02, 1.0) for _ in range(n)])) * 1.05
            base = np.stack([np.cos(ang) * rad, np.sin(ang) * rad, np.full(n, 0.25)], 1)
            rot = np.array([rng.uniform(0, 6.283) for _ in range(n)])
            Xd = np.stack([np.cos(rot), np.sin(rot), np.zeros(n)], 1)
            Yd = np.stack([-np.sin(rot), np.cos(rot), np.zeros(n)], 1)
            L = np.array([rng.uniform(7, 12) for _ in range(n)])
            W = L * 0.13
            loc = np.array([[0, -.5], [0.5, -.5], [1, 0], [0.5, .5], [0, .5]])
            V = base[:, None, :] + Xd[:, None, :] * (loc[None, :, 0:1] * L[:, None, None]) + Yd[:, None, :] * (loc[None, :, 1:2] * W[:, None, None] * 2)
            F = np.array([[0, 1, 3, 4], [1, 2, 2, 3]])
            F = (F[None] + (np.arange(n) * 5)[:, None, None]).reshape(-1, 4)
            lc = np.array(Lf["colour_litter"] if plant["season"] == "winter" else Lf["colour_autumn"])
            C = np.repeat(lc[None] * np.array([rng.uniform(.8, 1.1) for _ in range(n)])[:, None], 5, 0) if False else \
                np.repeat((lc[None, :] * np.array([[rng.uniform(.75, 1.1)] for _ in range(n)])), 5, axis=0)
            scene.mesh_fast("litter", V.reshape(-1, 3), F, C, mats["litter"], 4, smooth=False)


def obstacles(plant):
    """The trunk as a solid for other subjects' growth: radius(z) with the root flare."""
    tr = next(s for s in plant["shoots"] if s["order"] == 0)
    pts = np.array(tr["points"])
    r0 = tr["radius"][0]
    zs, rs = pts[:, 2], np.array(tr["radius"])

    def radius(z):
        r = float(np.interp(z, zs, rs)) if z <= zs[-1] else 0.0
        return r * (1 + 0.55 * math.exp(-max(z, 0) / (r0 * 1.4))) if r > 0 else 0.0
    return [{"x": float(pts[0][0]), "y": float(pts[0][1]), "top": float(zs[-1]), "radius": radius}]
