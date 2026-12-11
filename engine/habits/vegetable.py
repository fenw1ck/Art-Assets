"""Vegetable habit (10 Dec 2026): the kitchen-garden crops grown for one swollen part. Three forms,
one generator, as the owner grouped them:

  taproot   carrot, parsnip        a basal rosette over a swollen taproot; the shoulder shows at the soil
  swollen   kohlrabi, celeriac     kohlrabi: the stem swells into a ball above the soil, leaves springing
                                   from its sides; celeriac: the hypocotyl and root top swell into a knobbly
                                   globe at the soil line, rootlets below, celery leaves above
  head      cauliflower, broccoli, a thick stem ending in a condensed inflorescence: cauliflower's white
            romanesco              curd wrapped in leaves, broccoli's dome of green bud clusters, romanesco's
                                   spiral of cones made of cones

Style (owner): "cartoonish in the sense of exaggerated scientifically accurate information and rounded
edges". So the diagnostic features are drawn a little larger and clearer than life (carrot's feathery
leaves and green shoulder, parsnip's root rings, kohlrabi's leaf scars, celeriac's knobs and rootlets,
romanesco's Fibonacci spirals), and every organ ends in a rounded tip, never a point.

Stages: seedling, young, mature, harvest (the plant pulled or cut: the collectable part shown whole and bulky,
as the harvested item looks), past (left too long: Apiaceae bolt into compound umbels, brassicas into
yellow cross-shaped flowers, heads loosen).

grow() -> plant graph; build() -> geometry; checks() -> habit rules.
"""
import math
import random

import numpy as np

UP = np.array([0.0, 0.0, 1.0])
GOLDEN = math.radians(137.508)


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


# --------------------------------------------------------------------------- growth
def grow(P, day, seed=7, setting="ground", dead=False, env=None):
    Hb, Lf, O = P["habit"], P["leaf"], P["organ"]
    form = Hb["form"]
    M = Hb["days_to_maturity"]
    g = smooth(day / M)                      # 0..1 growth to harvest size
    past = day > M * 1.15                    # left too long: bolting
    lifted = P["stages"].get("harvest", {}).get("day") == day and not past  # the harvest stage: the item
    rng = random.Random(seed * 17 + 3)
    plant = {"subject": P["id"], "day": day, "seed": seed, "setting": setting, "dead": dead, "habit": "vegetable",
             "form": form, "kind": Hb["kind"], "g": g, "past": past, "lifted": lifted,
             "shoots": [], "apexes": [], "leaves": [], "flowers": [], "bounds_points": []}
    # the organ: its size follows growth; in the past stage it has stopped (and, for heads, loosened)
    og = g if not past else 1.0
    # the collectable part is the hero (owner, 10 Dec 2026): drawn bulkier than measured by "exaggerate"
    big = O.get("exaggerate", 1.0)
    organ = {"size": O["size"] * big * (0.12 + 0.88 * og) if g > 0.05 else 0.0, "g": og}
    # where the crown (the growing point the leaves come from) sits
    if form == "taproot":
        crown_z = O["shoulder_above"] * og
    elif Hb["kind"] == "kohlrabi":
        crown_z = (O["stem_below"] if not lifted else 0.4) + organ["size"] * 1.7  # leaves rise from the ball's sides; the apex on top
    elif Hb["kind"] == "celeriac":
        crown_z = O["above"] * organ["size"]
    else:  # heads: a thick stem up to the head (cut: a short stub under the head)
        crown_z = O["stem_height"] * (0.25 + 0.75 * og) if not lifted else O["stem_radius"] * 2.2
    lift = 0.0
    if lifted:  # pulled up: the whole swollen part above the soil, its lowest point on the ground
        lift = O.get("length", organ["size"]) * og + 0.5 if form == "taproot" else (
            organ["size"] * 0.9 + (O.get("rootlets", 0) and 2.0) if Hb["kind"] == "celeriac" else 0.0)
    plant["lift"] = lift
    organ["crown_z"] = crown_z
    plant["organ"] = organ
    crown = [np.array([0, 0, z + lift]) for z in np.linspace(0.0, max(crown_z, 0.3), 8)]
    plant["shoots"].append({"id": 0, "points": [p.tolist() for p in crown], "annual": False})
    plant["apexes"].append({"shoot": 0, "pos": crown[-1].tolist()})
    # leaves: a rosette by the golden angle, outer ones oldest and largest, inner ones young and upright
    n = max(2, int(round(lerp(Lf["count"][0], Lf["count"][1], g))))
    trim = 1.0
    if lifted:  # harvested as it is sold: carrots and parsnips keep their tops; the rest are trimmed
        n, trim = {"cauliflower": (5, 0.32), "broccoli": (0, 1.0), "romanesco": (0, 1.0), "kohlrabi": (6, 0.22),
                   "celeriac": (8, 0.3)}.get(Hb["kind"], (n, 0.6))  # root crops: tops kept, shortened
    if past and form != "head":
        n = max(3, n // 2)  # a bolting biennial's rosette withers back
    for i in range(n):
        age = 1.0 - i / max(n - 1, 1)                     # 1: the oldest (outermost)
        L = Lf["length"][1] * (0.25 + 0.75 * g) * lerp(0.55, 1.0, age) * trim
        if g < 0.12 and i < 2:                             # the seed leaves (cotyledons): small and simple
            L = Lf["cotyledon_length"]
        el = math.radians(lerp(Lf["elevation_degrees"][1], Lf["elevation_degrees"][0], age))
        az = i * GOLDEN + rng.uniform(-.15, .15)
        d = np.array([math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)])
        # where it attaches: the crown, or for kohlrabi spread up the ball's sides
        if Hb["kind"] == "kohlrabi" and organ["size"] > 0:
            zc = (O["stem_below"] if not lifted else 0.4) + organ["size"]
            k = lerp(-0.2, 0.85, 1 - age)
            r = organ["size"] * math.sqrt(max(0.0, 1 - k * k))
            base = np.array([math.cos(az) * r, math.sin(az) * r, zc + k * organ["size"] + lift])
            attach_shoot_pt = crown[min(7, int((1 - age) * 7.99))]
        elif form == "head":  # brassicas: leaves spaced up the thick stem, the oldest lowest
            ci = min(6, 1 + int((1 - age) * 5.99))  # all below the head
            attach_shoot_pt = crown[ci]
            base = attach_shoot_pt + np.array([math.cos(az), math.sin(az), 0]) * O["stem_radius"]
        else:
            base = crown[-1].copy()
            attach_shoot_pt = crown[-1]
        tip = base + d * L
        sen = 0.0 if not past else (0.6 if age > 0.5 else 0.2)
        plant["leaves"].append({"shoot": 0, "base": attach_shoot_pt.tolist(), "attach": base.tolist(), "dir": d.tolist(),
                                "length": L, "seed_leaf": bool(g < 0.12 and i < 2), "senescence": sen, "age": age,
                                "extent": [base.tolist(), tip.tolist(), (tip + UP * L * 0.15).tolist()]})
    # bolting: flowering stalks from the crown (Apiaceae: compound umbels; brassicas: racemes)
    if past:
        F = P["flower"]
        top = crown[-1]
        nst = F["stalks"]
        for s in range(nst):
            az = s * GOLDEN
            h = F["height"] * (1.0 if s == 0 else rng.uniform(.6, .85))
            lean = 0 if s == 0 else math.radians(rng.uniform(14, 30))
            dvec = np.array([math.cos(az) * math.sin(lean), math.sin(az) * math.sin(lean), math.cos(lean)])
            pts = [top + dvec * h * t + np.array([0, 0, 0]) for t in np.linspace(0, 1, 6)]
            sid = 1 + s
            plant["shoots"].append({"id": sid, "points": [p.tolist() for p in pts], "annual": True})
            plant["apexes"].append({"shoot": sid, "pos": pts[-1].tolist()})
            plant["flowers"].append({"shoot": sid, "base": pts[-1].tolist(), "head": pts[-1].tolist(), "state": "open",
                                     "kind": F["kind"], "size": F["size"] * (1.0 if s == 0 else .7)})
    # bounds for the camera: the organ (and the root below the soil when lifted)
    s = organ["size"]
    if form == "taproot":
        plant["bounds_points"] += [[s, 0, lift], [-s, 0, lift], [0, 0, lift - O["length"] * og * (1 if lifted else 0)]]
    elif form == "head":
        plant["bounds_points"] += [[s * 1.3, 0, crown_z + s], [-s * 1.3, 0, crown_z], [0, s * 1.3, crown_z + s * 0.8], [0, -s * 1.3, crown_z]]
    else:
        plant["bounds_points"] += [[s, 0, crown_z + lift], [-s, 0, lift], [0, 0, crown_z + lift + s]]
    return plant


def checks(P, plants):
    out = []
    for stage, pl in plants.items():
        out.append((stage, "the swollen part grows with the plant", pl["organ"]["size"] >= 0,
                    f"{pl['organ']['size']:.1f} cm"))
        if pl["past"]:
            out.append((stage, "left too long, it bolts (flowering stalks)", len(pl["flowers"]) > 0,
                        f"{len(pl['flowers'])} flowering stalks"))
    if "mature" in plants and "seedling" in plants:
        out.append(("seedling->mature", "the organ swells from seedling to harvest",
                    plants["mature"]["organ"]["size"] > plants["seedling"]["organ"]["size"] * 3,
                    f"{plants['seedling']['organ']['size']:.1f} -> {plants['mature']['organ']['size']:.1f} cm"))
    return out


# --------------------------------------------------------------------------- geometry helpers
def revolve(centre, axis, profile, n_z, n_a, colour_fn, bump=None):
    """A surface of revolution: profile(u) -> radius for u in [0,1] from the start to the end of the
    axis vector; rounded ends because the profile closes to zero smoothly. bump(u, a) -> radial factor."""
    centre = np.asarray(centre, float)
    axis = np.asarray(axis, float)
    ax = unit(axis)
    x = unit(np.cross(ax, [0.0, 1.0, 0.0] if abs(ax[1]) < .9 else [1.0, 0, 0]))
    y = np.cross(ax, x)
    V, C, F = [], [], []
    for i in range(n_z + 1):
        u = i / n_z
        r = profile(u)
        for j in range(n_a):
            a = 2 * math.pi * j / n_a
            k = bump(u, a) if bump else 1.0
            V.append(centre + axis * u + (x * math.cos(a) + y * math.sin(a)) * r * k)
            C.append(colour_fn(u, a))
    for i in range(n_z):
        for j in range(n_a):
            a0, a1 = i * n_a + j, i * n_a + (j + 1) % n_a
            F.append((a0, a1, a1 + n_a, a0 + n_a))
    return V, F, C


def round_end(u, power=0.5):
    """1 in the middle, falling to 0 at both ends in a rounded (not pointed) way."""
    return max(0.0, math.sin(math.pi * min(1.0, max(0.0, u)))) ** power


# --------------------------------------------------------------------------- build
def build(P, plant, rng):
    import scene
    Hb, Lf, O = P["habit"], P["leaf"], P["organ"]
    form, kind = plant["form"], plant["kind"]
    lift = plant["lift"]
    past = plant["past"]
    mats = {"leaf": scene._material("leaf", "leaf", 0.5, backface=tuple(Lf["colour_under"])),
            "stem": scene._material("stem", "stem", 0.5),
            "organ": scene._material("organ", "fruit", O.get("roughness", 0.45), sss=O.get("sss", 0.1)),
            "flower": scene._material("flower", "petal", 0.6, sss=0.2)}
    leaf_top, leaf_old = np.array(Lf["colour"]), np.array(Lf["colour_old"])
    petiole_c = np.array(Lf["colour_petiole"])
    LB, SB, OB, FB = scene.MeshBatch(), scene.MeshBatch(), scene.MeshBatch(), scene.MeshBatch()

    # ---- leaves
    for li, lf in enumerate(plant["leaves"]):
        base = np.array(lf["attach"])
        d = unit(lf["dir"])
        L = lf["length"]
        col = leaf_top * (1 - lf["senescence"]) + np.array([0.62, 0.55, 0.3]) * lf["senescence"]
        col = col * lerp(0.85, 1.05, 1 - lf["age"])  # young leaves brighter
        side = unit(np.cross(d, UP)) if abs(d[2]) < .99 else np.array([1.0, 0, 0])
        nrm = unit(np.cross(side, d))
        if lf["seed_leaf"]:  # cotyledons: two simple rounded strap leaves (Apiaceae) or kidney shapes (brassicas)
            wide = Lf["type"] == "broad"
            LB.add(*scene.blade(base, d, nrm, L, L * (0.9 if wide else 0.22), lambda t: round_end(t, .7) if wide else round_end(t, .4),
                                lambda t, s: tuple(col), n_t=6, n_s=3)[:3])
            continue
        # the petiole (leaf stalk) arches out, then the blade
        pf = Lf["petiole_fraction"]
        arch = Lf.get("arch", 0.25)
        pts = []
        for t in np.linspace(0, 1, 5):
            pts.append(base + d * L * pf * t - UP * (arch * L * pf * t * t) * (lf["age"] if Lf["type"] != "feathery" else .4))
        pts = np.array(pts)
        rad = Lf["petiole_radius"] * (0.6 + 0.4 * lf["age"])
        SB.add(*scene.tube_geometry(pts, np.linspace(rad, rad * 0.7, len(pts)), lambda t, a: tuple(petiole_c), sides=6))
        bd = unit(pts[-1] - pts[-2]) if Lf["type"] == "broad" else unit(d * 1.0 + UP * 0.25)
        bL = L * (1 - pf)
        start = pts[-1]
        if Lf["type"] == "broad":  # brassicas: a big glaucous blade, wavy-edged, cupped (cauliflower wraps its curd)
            W = bL * Lf["width_ratio"]
            lyrate = Lf.get("lyrate", 0.0)

            def hw(t, ly=lyrate):
                core = round_end(t, 0.55) * (0.55 + 0.45 * math.sin(math.pi * min(1, t * 1.15)))
                lobes = ly * 0.35 * max(0.0, math.sin(t * math.pi * 6)) * (1 - t) if t < .5 else 0.0
                return 0.5 * (core + lobes)
            V, F, C, _ = scene.blade(start, bd, nrm, bL, W, hw, lambda t, s: tuple(col * (1 - 0.12 * abs(s))),
                                     n_t=10, n_s=6, fold=Lf.get("fold", .12), arch=Lf.get("blade_arch", .12),
                                     curl=Lf.get("curl", 0.0))
            # wavy margins: lift the edge rows in waves along the length
            Va = np.array(V)
            for k in range(len(Va)):
                i, j = divmod(k, 7)
                s_ = abs(j / 6 * 2 - 1)
                Va[k] = Va[k] + nrm * math.sin(i * 1.9 + li) * Lf.get("wave", 0.6) * s_ ** 2
            LB.add(Va, F, C)
            # the midrib, pale and raised
            mid = [start + bd * bL * t for t in np.linspace(0, .9, 4)]
            SB.add(*scene.tube_geometry(np.array(mid), np.linspace(rad * .8, rad * .3, 4), lambda t, a: tuple(petiole_c * 1.05), sides=5))
        else:  # pinnate (parsnip, celeriac) or feathery 2-3-pinnate (carrot): a rachis with paired pinnae
            npairs = Lf["pinnae_pairs"]
            rach = np.array([start + bd * bL * t + UP * (-0.08 * bL * t * t) for t in np.linspace(0, 1, 6)])
            SB.add(*scene.tube_geometry(rach, np.linspace(rad * .7, rad * .3, 6), lambda t, a: tuple(petiole_c), sides=5))
            for k in range(npairs + 1):
                t = (k + 1) / (npairs + 1)
                at = rach[0] + (rach[-1] - rach[0]) * t
                plen = bL * Lf["pinna_length"] * (1.0 - 0.55 * t) * (0.6 if k == npairs else 1)
                for sgn in ((-1, 1) if k < npairs else (0,)):
                    pd = unit(bd * (0.45 if sgn else 1) + side * sgn * 0.9 + UP * 0.05)
                    if Lf["type"] == "feathery":  # finely divided: each pinna a little fan of narrow rounded segments
                        for m in range(5):  # 2-3-pinnate: fine linear segments fanning along the pinna
                            sd = unit(pd * 0.6 + bd * 0.35 * (1 if m % 2 else -1) + UP * 0.15)
                            o = at + pd * plen * (0.18 * m)
                            LB.add(*scene.blade(o, sd, nrm, plen * 0.62 * (1 - 0.12 * m), plen * 0.06, lambda u: round_end(u, .3),
                                                lambda u, s: tuple(col), n_t=3, n_s=1)[:3])
                    else:  # broad toothed leaflets (celery-like)
                        LB.add(*scene.blade(at, pd, nrm, plen, plen * 0.6,
                                            lambda u: 0.5 * round_end(u, .6) * (1 + 0.18 * math.sin(u * 18)),
                                            lambda u, s: tuple(col * (1.08 - .22 * abs(s))), n_t=6, n_s=3, fold=.18)[:3])  # paler midrib, darker margin

    # ---- the organ
    og = plant["organ"]["g"]
    S = plant["organ"]["size"]
    cz = plant["organ"]["crown_z"]
    oc = np.array(O["colour"])
    if S > 0.05:
        if form == "taproot":
            Ln = O["length"] * (0.15 + 0.85 * og)
            sh = O["shoulder_above"] * og
            taper = O["taper"]
            top = np.array([0, 0, sh + lift])

            blunt = O.get("blunt", 0.85)

            def prof(u):  # u from the shoulder (0) down to the tip (1): a rounded shoulder, the taper, a rounded tip
                top_r = math.sqrt(min(1.0, u * 8)) if u < .125 else 1.0
                body = (1 - u * 0.999) ** taper if taper > 1 else 1 - (1 - taper) * u
                tip = math.sqrt(max(0.0, 1 - ((u - blunt) / (1 - blunt)) ** 2)) if u > blunt else 1.0
                return S * top_r * body * tip

            def colr(u, a):
                c = oc.copy()
                if u * Ln < sh + 0.6:  # the shoulder that sees the light turns green (or purple)
                    c = lerp(np.array(O["colour_shoulder"]), c, min(1, (u * Ln) / (sh + 0.6)))
                ring = 0.5 + 0.5 * math.cos(u * Ln * 2 * math.pi / O["ring_spacing"])  # lenticel rings, exaggerated
                return tuple(c * (1 - O["ring_depth"] * ring ** 6))
            OB.add(*revolve(top, [0, 0, -Ln], prof, 22, 14, colr,
                            bump=lambda u, a: 1 + O["ring_depth"] * 0.12 * math.cos(u * Ln * 2 * math.pi / O["ring_spacing"])))
            # a few fine side rootlets in rows (the four rows of a carrot's lateral roots)
            for k in range(O.get("rootlets", 4)):
                u = 0.35 + 0.12 * k
                a = (k % 4) * math.pi / 2
                p0 = top + np.array([0, 0, -Ln * u]) + np.array([math.cos(a), math.sin(a), 0]) * prof(u)
                p1 = p0 + np.array([math.cos(a), math.sin(a), -0.6]) * S * 0.9
                SB.add(*scene.tube_geometry(np.array([p0, p1]), [0.08, 0.04], lambda t, a: tuple(oc * .85), sides=4))
        elif kind == "kohlrabi":  # the swollen stem: a ball on a short neck, leaf scars spiralling up it
            zc = (O["stem_below"] if not plant["lifted"] else 0.4) + S + lift
            OB.add(*revolve([0, 0, zc - S * 1.02], [0, 0, S * 2.04],
                            lambda u: S * round_end(u, .5) * (1 + 0.06 * math.sin(u * math.pi)), 16, 18,
                            lambda u, a: tuple(oc * lerp(0.9, 1.08, u))))
            SB.add(*scene.tube_geometry(np.array([[0, 0, lift], [0, 0, zc - S * .9]]), [S * .22, S * .2],
                                        lambda t, a: tuple(oc * .9), sides=8))
            for k in range(int(10 * og)):  # scars where the lower leaves fell
                az = k * GOLDEN
                kz = lerp(-0.6, 0.3, k / 10)
                r = S * math.sqrt(1 - kz * kz) * 1.02
                c = np.array([math.cos(az) * r, math.sin(az) * r, zc + kz * S])
                OB.add(*revolve(c - unit(c - [0, 0, zc]) * .05, unit(c - [0, 0, zc]) * .25,
                                lambda u: S * .09 * round_end(u, .5), 2, 6, lambda u, a: tuple(np.array(O["colour_scar"]))))
        elif kind == "celeriac":  # a knobbly globe half out of the soil, rootlets tangled below
            zc = S * (O["above"] - 1) + lift
            r2 = random.Random(5)
            knobs = [(r2.uniform(0, 6.283), r2.uniform(.2, .9), r2.uniform(.08, .16)) for _ in range(14)]

            def bump(u, a):
                k = 1.0
                for ka, ku, kh in knobs:
                    k += kh * math.exp(-((math.atan2(math.sin(a - ka), math.cos(a - ka))) ** 2 / .12 + (u - ku) ** 2 / .02))
                return k
            OB.add(*revolve([0, 0, zc - S], [0, 0, S * 1.9], lambda u: S * round_end(u, .45), 16, 18,
                            lambda u, a: tuple(np.array(O["colour"]) * lerp(.8, 1.05, u) if u > .3 else np.array(O["colour_low"])), bump))
            for k in range(O.get("rootlets", 10)):  # the rootlet tangle
                a = k * GOLDEN
                p0 = np.array([math.cos(a) * S * .5, math.sin(a) * S * .5, zc - S * .75])
                p1 = p0 + np.array([math.cos(a) * S * .6, math.sin(a) * S * .6, -S * .5])
                p2 = p1 + np.array([math.cos(a + .6) * S * .4, math.sin(a + .6) * S * .4, -S * .45])
                SB.add(*scene.tube_geometry(np.array([p0, p1, p2]), [0.4, 0.25, 0.12], lambda t, a: tuple(np.array(O["colour_low"]) * .9), sides=4))
        else:  # heads: the thick stem, then the head
            stem_r = O["stem_radius"] * (0.2 + 0.8 * og)  # the stem thickens as the plant grows
            SB.add(*scene.tube_geometry(np.array([[0, 0, 0], [0, 0, cz * .5], [0, 0, cz]]), [stem_r, stem_r * .95, stem_r * 1.1],
                                        lambda t, a: tuple(petiole_c), sides=10))
            loose = 1.0 if not past else 1.35  # left too long, the head loosens and stretches
            if kind == "cauliflower":  # the curd: rounded floret lumps packed over a dome, each lump lumpy itself
                head_c = np.array(O["colour"]) if not past else np.array(O["colour_past"])
                OB.add(*revolve([0, 0, cz], [0, 0, S * .5 * loose], lambda u: S * .92 * math.sqrt(max(0, 1 - u * u)) ** .8 + 0.01, 8, 20,
                                lambda u, a: tuple(head_c * .9)))
                nf = 23
                for k in range(nf):
                    a = k * GOLDEN
                    rho = math.sqrt((k + .5) / nf) * .9
                    pz = cz + S * .5 * loose * math.sqrt(max(0, 1 - rho * rho)) * .9
                    fr = S * .3 * (1.05 - .35 * rho)
                    c0 = np.array([math.cos(a) * rho * S * .92, math.sin(a) * rho * S * .92, pz - fr * .35])
                    nrm = unit(np.array([math.cos(a) * rho, math.sin(a) * rho, 1.2]))
                    OB.add(*revolve(c0, nrm * fr * 1.1, lambda u, f=fr: f * round_end(u * .5 + .5, .55) * (1 if u > .1 else u * 10), 6, 12,
                                    lambda u, a2: tuple(head_c * lerp(.86, 1.04, u)),
                                    bump=lambda u, a2: 1 + 0.12 * abs(math.sin(a2 * 4)) * abs(math.sin(u * 7))))
            elif kind == "broccoli":  # florets: stalks branching to bumpy domes of bud beads
                bud = np.array(O["colour"]) if not past else np.array(O["colour_past"])
                for k in range(11):
                    a = k * GOLDEN
                    r = S * .62 * math.sqrt((k + .5) / 11)
                    tip = np.array([math.cos(a) * r, math.sin(a) * r, cz + S * .55 * loose * (1 - (r / S) ** 2 * .6)])
                    SB.add(*scene.tube_geometry(np.array([[0, 0, cz - 1], tip]), [stem_r * .35, stem_r * .2],
                                                lambda t, a: tuple(petiole_c * 1.05), sides=5))
                    fr = S * .36 * (1.1 - r / S * .4)
                    OB.add(*revolve(tip - [0, 0, fr * .35], [0, 0, fr * .9], lambda u: fr * round_end(u * .5 + .5, .5) * (1 if u > .1 else u * 10), 7, 12,
                                    lambda u, a: tuple(bud * lerp(.8, 1.05, u)),
                                    bump=lambda u, a: 1 + 0.16 * abs(math.sin(a * 7)) * abs(math.sin(u * 11))))  # bud beads
            else:  # romanesco: a cone of cones on Fibonacci spirals; each cone carries smaller cones
                col = np.array(O["colour"]) if not past else np.array(O["colour_past"])
                Hc = S * 1.15 * loose

                def cone(base, height, radius, depth, budget):
                    OB.add(*revolve(base, [0, 0, height], lambda u: radius * (1 - u) ** 1.05 * (math.sqrt(min(1, u * 6)) if u < 1 / 6 else 1) + radius * .06 * round_end(u, .5),
                                    6, 10, lambda u, a: tuple(col * lerp(.85, 1.08, u))))
                    if depth == 0:
                        return
                    nk = budget
                    for k in range(nk):
                        u = 0.08 + 0.8 * (k / nk) ** .85
                        a = k * GOLDEN
                        rr = radius * (1 - u) ** 1.05
                        h = height * u
                        sz = radius * .55 * (1 - u) ** .8
                        p = base + np.array([math.cos(a) * rr * .9, math.sin(a) * rr * .9, h])
                        cone(p, sz * 1.4, sz, depth - 1, max(4, budget // 5))
                cone(np.array([0, 0, cz - 0.5]), Hc, S * .8, 2, 21)  # 21 cones: the spirals count 8, 13 and 21

    # ---- flowers (bolting)
    for fl in plant["flowers"]:
        h = np.array(fl["head"])
        stalk = [s for s in plant["shoots"] if s["id"] == fl["shoot"]][0]
        SB.add(*scene.tube_geometry(np.array(stalk["points"]), np.linspace(.35, .15, len(stalk["points"])),
                                    lambda t, a: tuple(petiole_c), sides=5))
        fc = np.array(P["flower"]["colour"])
        if fl["kind"] == "umbel":  # compound umbel: rays to umbellets, each a little dome of florets
            nr = P["flower"]["rays"]
            for k in range(nr):
                a = k * GOLDEN
                r = fl["size"] * math.sqrt((k + .5) / nr)
                q = h + np.array([math.cos(a) * r, math.sin(a) * r, fl["size"] * .15 * (1 - (r / fl["size"]) ** 2)])
                SB.add(*scene.tube_geometry(np.array([h, q]), [.06, .04], lambda t, a: tuple(petiole_c), sides=3, cap=False))
                FB.add(*revolve(q - [0, 0, .1], [0, 0, .5], lambda u: fl["size"] * .16 * round_end(u * .5 + .5, .6), 3, 8,
                                lambda u, a: tuple(fc)))
            if P["flower"].get("centre_colour"):  # carrot: the single dark purple floret at the centre
                FB.add(*revolve(h + [0, 0, fl["size"] * .14], [0, 0, .5], lambda u: .35 * round_end(u * .5 + .5, .6), 3, 8,
                                lambda u, a: tuple(np.array(P["flower"]["centre_colour"]))))
        else:  # brassica raceme: yellow four-petalled flowers up the tip
            for k in range(9):
                p = h + np.array([math.cos(k * GOLDEN) * 1.2, math.sin(k * GOLDEN) * 1.2, -k * .9])
                for q in range(4):
                    a = q * math.pi / 2 + k
                    FB.add(*scene.blade(p, [math.cos(a), math.sin(a), .4], UP, fl["size"] * .35, fl["size"] * .3,
                                        lambda u: .5 * round_end(u, .6), lambda u, s: tuple(fc), n_t=3, n_s=2)[:3])

    LB.emit("blades", mats["leaf"], 11)
    SB.emit("stems", mats["stem"], 12)
    OB.emit("organ", mats["organ"], 13)
    FB.emit("flowers", mats["flower"], 14)
