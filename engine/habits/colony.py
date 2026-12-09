"""Colony habit (first subject: common haircap moss, Polytrichum commune).

A moss is a colony of separate upright leafy shoots (gametophytes), not one plant.
grow():
  - Shoot sites fill a disc (jittered grid). The colony starts as a green thread felt
    (protonema) spreading from the centre; shoots rise from it, the central ones first,
    so a young colony is a small central tuft and a mature one a low dome.
  - Each shoot grows from its tip: the top few cm are green with spreading leaves (a star
    seen from above); below, the old leaves are brown and pressed to the stem.
  - Shoots are male, female or sterile (dioicous). Old male shoots end in a coppery splash
    cup. Each female shoot old enough at the season's start grows one sporophyte: the seta
    lengthens under a hairy calyptra (spear stage), the capsule swells, then leans over to
    horizontal; later the calyptra falls.
  - Dry ('dead' stage): leaves fold up against the stem and turn olive-brown; sporophytes stay.
build(): one mesh per shoot (stem and all its leaves), cups, setae, capsules, calyptras, felt.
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


def sites(R, spacing, seed):
    rng = random.Random(seed * 31 + 5)
    out = []
    n = int(R / spacing) + 1
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x = (i + rng.uniform(-.42, .42)) * spacing
            y = (j + rng.uniform(-.42, .42)) * spacing
            d = math.hypot(x, y)
            edge = R * (1 + 0.08 * math.sin(3 * math.atan2(y, x) + seed) + 0.05 * math.sin(5 * math.atan2(y, x)))
            if d < edge:
                out.append((x, y, d / edge, rng.random(), rng.random(), rng.random(), rng.random()))
    return out


def grow(P, day, seed=7, setting="ground", dead=False, env=None):
    Hb, Lf, M, S = P["habit"], P["leaf"], P["male"], P["sporophyte"]
    R = Hb["colony_radius"]
    plant = {"subject": P["id"], "day": day, "seed": seed, "setting": setting, "dead": dead, "habit": "colony",
             "shoots": [], "leaves": [], "flowers": [], "apexes": [], "cups": [],
             "protonema": {"radius": (R * smooth(day / Hb["protonema_radius_days"]) * 0.4 + 0.6) if day < 60 else R * 0.88,
                           "felt": day < 120}}
    ph = math.radians(Lf["phyllotaxis_degrees"])
    for sid, (x, y, rr, a, b, c, e) in enumerate(sites(R, Hb["shoot_spacing"], seed)):
        if env is not None and env.inside(np.array([x, y, 1.0]), 0.3):
            continue
        birth = 18 + Hb["shoot_birth_spread_days"] * rr ** 1.4 + 28 * a
        age = day - birth
        hmax = lerp(Hb["shoot_height"][1], Hb["shoot_height"][0] * 0.75, rr ** 2) * (0.85 + 0.25 * b)
        h = hmax * min(1.0, age / Hb["shoot_grow_days"]) ** 0.8 if age > 0 else 0  # tip growth, slowing as it nears full height
        if h < 0.12:
            continue
        sex = "male" if c < Hb["male_fraction"] else ("female" if c < Hb["male_fraction"] + Hb["female_fraction"] else "sterile")
        out = unit(np.array([x, y, 0.0])) if rr > 0.02 else np.array([1.0, 0, 0])
        lean = math.radians(lerp(*Hb["lean_outward_degrees"], rr) + 6 * (e - .5))
        side = np.array([-out[1], out[0], 0.0]) * (e - .5) * 0.3
        base = np.array([x, y, 0.0])
        pts = [base]
        n = 7
        for i in range(1, n + 1):
            t = i / n
            d = unit(out * math.sin(lean * (0.6 + 0.6 * t)) + side + UP * math.cos(lean * (0.6 + 0.6 * t)))
            pts.append(pts[-1] + d * h / n)
        pts = np.array(pts)
        tip, tg = pts[-1], unit(pts[-1] - pts[-2])
        plant["shoots"].append({"id": sid, "parent": None, "points": pts.tolist(), "radius": [Hb["stem_radius"]] * len(pts),
                                "height": h, "age": age, "sex": sex, "rr": rr, "phase": a * 6.283})
        Lmax = lerp(*Lf["leaf_length"], b) * (0.75 + 0.25 * smooth(age / 120))
        plant["leaves"].append({"base": tip.tolist(), "shoot": sid, "leaf": Lmax, "diameter": Lmax, "age": age,
                                "senescence": 1.0 if dead else 0.0, "dead": dead,
                                "spread": Lf["spread_dry_degrees"] if dead else Lf["spread_moist_degrees"],
                                "attach": tip.tolist(), "extent": [(tip + tg * 0.3).tolist(), (tip + out * Lmax).tolist()]})
        cup = sex == "male" and age > M["after_shoot_age_days"]
        if cup:
            plant["cups"].append({"shoot": sid, "at": tip.tolist(), "tangent": tg.tolist(),
                                  "diameter": lerp(*M["cup_diameter"], e), "dead": dead})
        plant["apexes"].append({"shoot": sid, "at": tip.tolist(), "tangent": tg.tolist(), "cup": cup})
        # one sporophyte per fertile female shoot
        st = day - S["start_day"] - 25 * e
        if sex == "female" and st > 0 and (S["start_day"] - birth) > S["min_shoot_age_days"] and (a * 7.31) % 1 < S["fraction_of_females"]:
            el = smooth(st / S["elongate_days"])
            seta = lerp(*S["seta_length"], e) * el
            capsule = smooth((st - S["elongate_days"] * .6) / S["capsule_days"])
            incline = smooth((st - S["incline_after_days"]) / 20)
            fall = lerp(*S["calyptra_falls_after_days"], b)
            # the seta rises nearly straight, leaning a little outward, with a slight sway
            sd = unit(out * 0.18 + side * 0.4 + UP)
            sp = np.array([tip + sd * seta * k / 10 + out * 0.05 * seta * (k / 10) ** 2 for k in range(11)])
            head = sp[-1]
            cap_axis = unit(sd * (1 - incline) + unit(np.cross(UP, side + out * .3) + out * .4) * incline + UP * 0.05 * incline)
            plant["flowers"].append({"base": tip.tolist(), "shoot": sid, "state": "capsule" if capsule > 0 else "spear",
                                     "seta": sp.tolist(), "head": head.tolist(), "axis": cap_axis.tolist(), "capsule": capsule,
                                     "calyptra": st < fall, "dead": dead, "spear": 1 - capsule})
    if plant["shoots"] and day >= 60:  # the base mat lies under the shoots, not beyond them
        reach = max(math.hypot(*s["points"][0][:2]) for s in plant["shoots"])
        plant["protonema"]["radius"] = min(plant["protonema"]["radius"], reach - 0.2)
    return plant


def checks(P, plants):
    out = []
    for stage, pl in plants.items():
        sh = pl["shoots"]
        if stage in ("mature", "past") and sh:
            inner = [s["height"] for s in sh if s["rr"] < .35]
            outer = [s["height"] for s in sh if s["rr"] > .75]
            ok = inner and outer and np.mean(inner) > np.mean(outer) * 1.15
            out.append((stage, "the colony is a low dome (centre taller than edge)", bool(ok),
                        f"centre {np.mean(inner or [0]):.1f} cm, edge {np.mean(outer or [0]):.1f} cm"))
        per = {}
        for f in pl["flowers"]:
            per[f["shoot"]] = per.get(f["shoot"], 0) + 1
        sexes = {s["id"]: s["sex"] for s in sh}
        bad = sum(1 for k, n in per.items() if n > 1 or sexes.get(k) != "female")
        out.append((stage, "one sporophyte per female shoot, none on males", bad == 0, f"{len(per)} sporophytes, {bad} misplaced"))
        if pl.get("dead"):
            spread = max([l["spread"] for l in pl["leaves"]] or [0])
            out.append((stage, "dry leaves pressed to the stem", spread <= 15, f"leaf angle {spread} degrees"))
    return out


# --------------------------------------------------------------------------- geometry
def _leaf_geom(base, d, nrm, L, W, sheath, cols, arch, n_t=6):
    """A moss leaf: clasping sheath, then a narrow tapering blade ending in an awn."""
    x = unit(d)
    z = unit(nrm - x * np.dot(nrm, x))
    y = np.cross(z, x)
    verts, colsv, faces = [], [], []
    pos = np.zeros(3)
    for i in range(n_t + 1):
        t = i / n_t
        ang = arch * math.pi * t
        if i:
            pos = pos + np.array([math.cos(ang), 0, math.sin(ang)]) * L / n_t
        if t <= sheath:
            hw = W * 0.55
            c = cols[0]
        else:
            u = (t - sheath) / (1 - sheath)
            hw = W * 0.45 * (1 - u) ** 0.85 + 0.004
            c = cols[2] if t > 0.9 else cols[1]
        for s_ in (-1, 0, 1):
            lift = 0.35 * W * (1 - abs(s_)) if t > sheath else -0.25 * W * abs(s_)  # keeled midrib; the sheath wraps the stem
            p = pos + np.array([-math.sin(ang) * lift, s_ * hw, math.cos(ang) * lift])
            verts.append(base + x * p[0] + y * p[1] + z * p[2])
            colsv.append(c)
    for i in range(n_t):
        for j in range(2):
            a = i * 3 + j
            faces.append((a, a + 3, a + 4, a + 1))
    return verts, faces, colsv


def build(P, plant, rng):
    import scene
    Hb, Lf, M, S = P["habit"], P["leaf"], P["male"], P["sporophyte"]
    mats = {"leaf": scene._material("leaf", "leaf", 0.55, backface=tuple(Lf["colour_under"])),
            "stem": scene._material("stem", "stem", 0.5),
            "petal": scene._material("cup", "petal", 0.6),
            "calyx": scene._material("calyptra", "calyx", 0.75, sheen=0.6),
            "fruit": scene._material("capsule", "fruit", 0.4),
            "soil": scene._material("felt", "soil", 0.9)}
    dead = plant["dead"]
    idx = 10
    # protonema felt / colony base mat
    pr = plant["protonema"]
    R = pr["radius"]

    def disc(cx, cy, r, z, col_fn, n=40, wob=0.12, seed=0):
        V, C, F = [(cx, cy, z)], [col_fn(0)], []
        for j in range(n):
            th = 2 * math.pi * j / n
            rr = r * (1 + wob * (math.sin(5 * th + seed) + 0.6 * math.sin(9 * th + 2 * seed)))
            V.append((cx + rr * math.cos(th), cy + rr * math.sin(th), z))
            C.append(col_fn(1))
            F.append((0, 1 + j, 1 + (j + 1) % n))
        return V, F, C

    if pr["felt"]:
        # bare damp soil first: the protonema is a thin haze of threads lying on it
        soil_c = np.array([0.33, 0.24, 0.16])
        sb = scene.MeshBatch()
        sb.add(*disc(0, 0, R * 1.35, 0.01, lambda e: soil_c * (1.0 - 0.12 * e), 64, 0.08, plant["seed"]))
        for k in range(26):  # crumbs and darker damp patches
            a, r_ = rng.uniform(0, 6.283), R * 1.25 * math.sqrt(rng.random())
            sb.add(*disc(r_ * math.cos(a), r_ * math.sin(a), rng.uniform(.15, .5), 0.015,
                         lambda e, s=rng.uniform(.75, 1.15): soil_c * s, 12, 0.2, k))
        sb.emit("soil", mats["soil"], 2, smooth=False)
        # the felt: overlapping translucent-looking green blotches, densest at the centre, broken at the edge
        fb = scene.MeshBatch()
        green = np.array(Lf["colour_protonema"])
        for k in range(70):
            a = rng.uniform(0, 6.283)
            r_ = R * 0.95 * rng.random() ** 0.8
            size = rng.uniform(.25, .75) * (1.2 - 0.6 * r_ / max(R, 1e-6))
            mix = r_ / max(R, 1e-6)
            fb.add(*disc(r_ * math.cos(a), r_ * math.sin(a), size, 0.02 + 0.004 * (k % 5),
                         lambda e, g=green * rng.uniform(.75, 1.1), m=mix: g * (1 - 0.25 * e) * (1 - 0.15 * m) + soil_c * 0.15 * e,
                         16, 0.1, k))
        fb.emit("felt", mats["soil"], 3, smooth=False)
        th_b = scene.MeshBatch()  # branched threads creeping over the soil beyond the felt
        for k in range(1400):
            a = rng.uniform(0, 6.283)
            r0 = R * rng.uniform(0.1, 1.05)
            p = np.array([r0 * math.cos(a), r0 * math.sin(a), 0.035])
            d = np.array([math.cos(a + rng.uniform(-.9, .9)), math.sin(a + rng.uniform(-.9, .9)), 0.0])
            pts = [p]
            for j in range(4):
                d = unit(d + np.array([rng.uniform(-.6, .6), rng.uniform(-.6, .6), 0]))
                pts.append(pts[-1] + d * rng.uniform(.05, .12))
            g = green * rng.uniform(.8, 1.25)
            th_b.add(*scene.tube_geometry(np.array(pts), np.full(len(pts), 0.01), lambda t, a_, g=g: g * (1.05 - .25 * t), 3))
        th_b.emit("protonema", mats["soil"], 4)
    else:
        # under an established colony: a dark mat of rhizoids and old stems
        base_c = np.array(Lf["colour_dry"]) * 0.7 if dead else np.array(Lf["colour_old"]) * 0.75
        mb = scene.MeshBatch()
        mb.add(*disc(0, 0, R, 0.03, lambda e: base_c * (1 - 0.15 * e), 90, 0.08, plant["seed"]))
        mb.emit("felt", mats["soil"], 3, smooth=False)
    ph = math.radians(Lf["phyllotaxis_degrees"])
    sheath, awn = np.array(Lf["colour_sheath"]), np.array(Lf["colour_awn"])
    sheath = sheath * 0.45 + np.array(Lf["colour_top"]) * 0.55  # the sheath clasps the stem: mostly hidden, only a golden tinge shows
    for s in plant["shoots"]:
        pts = np.array(s["points"])
        h = s["height"]
        L = next(l for l in plant["leaves"] if l["shoot"] == s["id"])["leaf"]
        b = scene.MeshBatch()
        sc = np.array(Lf["colour_old"]) * 0.8 if h > 1.2 else np.array(Lf["colour_young"]) * 0.85  # a new bud is green to the base
        b.add(*scene.tube_geometry(pts, np.full(len(pts), Hb["stem_radius"]), lambda t, a: sc, 5))
        # leaf insertions from the base to the tip
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        pos = []
        z = h
        k = 0
        hidden_below = h - Lf["green_zone"] - 0.6 if (s["rr"] < 0.8 and not dead) else -1  # buried in the turf
        while z > max(0.05, hidden_below):
            pos.append((z, k))
            u = h - z  # distance below the tip
            z -= Lf["spacing_green"] if u < Lf["green_zone"] else Lf["spacing_old"]
            k += 1
        green_c = np.array(Lf["colour_top"]) * rng.uniform(.9, 1.1)
        young_c = np.array(Lf["colour_young"])
        for z, k in pos:
            u = h - z
            i = min(len(cum) - 2, int(np.searchsorted(cum, z) - 1))
            f = (z - cum[i]) / max(cum[i + 1] - cum[i], 1e-6)
            at = pts[i] + (pts[i + 1] - pts[i]) * f
            tg = unit(pts[i + 1] - pts[i])
            th = k * ph + s["phase"]
            e1 = unit(np.cross(tg, [0.0, 1.0, 0.0]) if abs(tg[1]) < .9 else np.cross(tg, [1.0, 0, 0]))
            e2 = np.cross(tg, e1)
            radial = e1 * math.cos(th) + e2 * math.sin(th)
            old = u > Lf["green_zone"]
            if dead:
                ang, arch = Lf["spread_dry_degrees"] + 4 * math.sin(th * 3), 0.0
                Lk = L * (0.92 if not old else 0.7)
                cl = (sheath * .85, np.array(Lf["colour_dry"]) * rng.uniform(.9, 1.08), awn)
            elif u < 0.3:  # the bud at the tip: short, erect leaves
                ang, arch = 12 + 40 * u / 0.3, 0.0
                Lk = L * (0.45 + 0.5 * u / 0.3)
                cl = (sheath, young_c, awn)
            elif not old:
                ang, arch = Lf["spread_moist_degrees"] * (0.8 + 0.2 * rng.random()), -0.12  # spreading, recurved
                Lk = L * (0.9 + 0.15 * rng.random())
                mix = min(1, u / 1.2)
                cl = (sheath, young_c * (1 - mix) + green_c * mix, awn)
            else:  # old leaves below: brown, pressed to the stem, worn
                ang, arch = 18, 0.0
                Lk = L * 0.62
                cl = (sheath * .7, np.array(Lf["colour_old"]) * rng.uniform(.85, 1.1), awn * .8)
            a = math.radians(ang)
            d = unit(tg * math.cos(a) + radial * math.sin(a))
            nrm = unit(tg - d * np.dot(tg, d))
            v, fc, c = _leaf_geom(at + radial * Hb["stem_radius"], d, nrm, Lk, Lf["leaf_width"], Lf["sheath_fraction"], cl, arch)
            b.add(v, fc, c)
        b.emit(f"shoot{s['id']}", mats["leaf"], idx)
        idx += 1
    for cp in plant["cups"]:  # male splash cups: a rosette of broad coppery bracts
        at, tg = np.array(cp["at"]), unit(cp["tangent"])
        e1 = unit(np.cross(tg, [0.0, 1.0, 0.0]))
        e2 = np.cross(tg, e1)
        col = np.array(M["colour"]) * (0.7 if cp["dead"] else 1.0)
        b = scene.MeshBatch()
        for k in range(9):
            th = 2 * math.pi * k / 9 + rng.random() * .3
            r_ = e1 * math.cos(th) + e2 * math.sin(th)
            d = unit(tg * 0.55 + r_ * 0.85)
            v, f, c, uv = scene.blade(at - tg * 0.05, d, unit(tg - d * np.dot(tg, d)), cp["diameter"] * 0.5, cp["diameter"] * 0.42,
                                      lambda t: 0.5 * math.sin(math.pi * min(1, .1 + t)) ** .6, lambda t, s_: col * (0.75 + 0.35 * t), 5, 4,
                                      fold=0.05, arch=0.06)
            b.add(v, f, c, uv)
        b.emit(f"cup{idx}", mats["petal"], idx)
        idx += 1
    for sp in plant["flowers"]:
        seta = np.array(sp["seta"])
        if len(seta) > 1 and np.linalg.norm(seta[-1] - seta[0]) > 0.05:
            c0, c1 = np.array(S["colour_seta"]), np.array(S["colour_seta_top"])
            scene._tube(f"seta{idx}", seta, np.full(len(seta), S["seta_radius"]), lambda t, a: c0 * (1 - t) + c1 * t,
                        mats["stem"], idx, 6)
        head, ax = np.array(sp["head"]), unit(sp["axis"])
        cap = sp["capsule"]
        if cap > 0.02:  # four-angled capsule with a disc-like apophysis at its base
            cc = np.array(S["colour_capsule_young"]) * (1 - cap) + np.array(S["colour_capsule"]) * cap
            if sp["dead"]:
                cc = cc * 0.85
            Lc, Wc = S["capsule_length"] * (0.4 + 0.6 * cap), S["capsule_width"] * (0.35 + 0.65 * cap)
            e1 = unit(np.cross(ax, UP) if abs(np.dot(ax, UP)) < .95 else np.cross(ax, [1.0, 0, 0]))
            e2 = np.cross(ax, e1)
            verts, cols, faces = [], [], []
            n_t, n_s = 10, 16
            for i in range(n_t + 1):
                t = i / n_t
                prof = (0.55 if t < 0.12 else 1.0) * (1 - 0.35 * max(0, t - .85) / .15)
                for j in range(n_s):
                    th = 2 * math.pi * j / n_s
                    sq = 1 / max(abs(math.cos(th)), abs(math.sin(th))) ** 0.75  # four-angled cross-section
                    r_ = Wc / 2 * prof * min(sq, 1.35)
                    verts.append(head + ax * Lc * t + (e1 * math.cos(th) + e2 * math.sin(th)) * r_)
                    cols.append(cc * (0.9 + 0.15 * t))
            for i in range(n_t):
                for j in range(n_s):
                    a, b2 = i * n_s + j, i * n_s + (j + 1) % n_s
                    faces.append((a, b2, b2 + n_s, a + n_s))
            scene._mesh_object(f"capsule{idx}", verts, faces, cols, mats["fruit"], idx + 1)
        if sp["calyptra"]:  # hairy golden hood over the capsule (or the spear tip)
            Lh = S["calyptra_length"] * (0.6 + 0.4 * max(cap, 0.3))
            tip = head + ax * (S["capsule_length"] * (0.4 + 0.6 * cap) + 0.08)
            e1 = unit(np.cross(ax, UP) if abs(np.dot(ax, UP)) < .95 else np.cross(ax, [1.0, 0, 0]))
            e2 = np.cross(ax, e1)
            b = scene.MeshBatch()
            cc = np.array(S["colour_calyptra"]) * (0.8 if sp["dead"] else 1.0)
            hood = scene._bezier(tip + ax * 0.05, tip - ax * Lh * 0.3, tip - ax * Lh * 0.7, tip - ax * Lh, 8)
            rad = [0.02, 0.09, 0.14, 0.16, 0.17, 0.17, 0.165, 0.16, 0.15]
            b.add(*scene.tube_geometry(hood, [r_ * Lh / 0.75 for r_ in rad], lambda t, a: cc * (1.05 - .15 * t), 10, cap=False))
            for k in range(22):  # matted hairs lying along the hood and hanging below it
                th = 2 * math.pi * k / 22 + rng.random() * .2
                r_ = e1 * math.cos(th) + e2 * math.sin(th)
                p0 = tip - ax * Lh * 0.1 + r_ * 0.05
                p3 = tip - ax * Lh * (1.08 + 0.15 * rng.random()) + r_ * Lh * 0.2 - UP * 0.04
                hp = scene._bezier(p0, p0 - ax * Lh * .35 + r_ * Lh * .2, p3 + ax * Lh * .3 + r_ * Lh * .04, p3, 6)
                b.add(*scene.tube_geometry(hp, np.linspace(0.03, 0.015, len(hp)), lambda t, a: cc * (1.0 - 0.18 * t), 4))
            b.emit(f"calyptra{idx}", mats["calyx"], idx + 2)
        idx += 3
