"""Climbing habit (first subject: garden pea, Pisum sativum).

grow(): the shoot climbs a support (a twine net between two canes) by leaf tendrils.
  - Shoots: a main stem and 1-2 basal branches; each lays down a node per plastochron and
    keeps to its own lane on the net, a few cm in front of it. The first nodes carry only
    scale leaves (hypogeal germination).
  - Leaves alternate in two ranks (distichous). Each node: a pair of large leaf-like stipules
    clasping the stem, a petiole, leaflet pairs, then tendril pairs and a terminal tendril.
    Leaf complexity (pairs) and size rise with node number, as in the real plant.
  - Tendrils: once a leaf is a few days old, each tendril reaches for the nearest strand of
    the net within its length; if it finds one it runs to it and coils around it (a helix
    along the strand); if not, it coils freely into a spiral. Young tendrils are straight.
  - Flowers: 1-2 per axil from the first flowering node up, on a peduncle; bud -> open ->
    wilt -> pod that swells and hangs -> dry pod. Lower leaves yellow as the pods fill.
  - Dead: the vine dries in place, still held by its tendrils: straw-coloured, leaflets
    shrivelled and curled, flowers gone, pods dry.
build(): Blender geometry for the graph (support, stems, stipules, leaflets, tendrils,
  flowers, pods, shoot tips).
checks(): habit rules for the validator.
"""
import math
import random

import numpy as np

UP = np.array([0.0, 0.0, 1.0])
LIGHT = np.array([-0.35, -0.55, 0.0])


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def sched(table, k):
    """Linear interpolation of a [[node, value], ...] table."""
    xs, ys = zip(*table)
    return float(np.interp(k, xs, ys))


def step(table, k):
    """Value of the last [[node, value], ...] entry at or below node k."""
    v = 0
    for n, val in table:
        if k >= n:
            v = val
    return v


def bezier(p0, p1, p2, p3, n=12):
    t = np.linspace(0, 1, n + 1)[:, None]
    u = 1 - t
    return u ** 3 * p0 + 3 * u * u * t * p1 + 3 * u * t * t * p2 + t ** 3 * p3


# --------------------------------------------------------------------------- support
class Net:
    """A twine net in the plane y = 0 between two canes, x in [-W/2, W/2], z in [0, H]."""

    def __init__(self, S):
        self.W, self.H, self.m = S["width"], S["height"], S["mesh"]
        self.r = S["twine_radius"]
        n = int(round(self.W / self.m))
        self.xs = [-self.W / 2 + i * self.W / n for i in range(n + 1)]
        self.zs = [self.m * j for j in range(1, int(self.H / self.m) + 1)]

    def nearest(self, base, aim, reach):
        """Nearest strand point to the aim point, among those the tendril can reach."""
        best, bd = None, 1e9
        cands = []
        for x in self.xs[1:-1]:  # vertical strands (the canes themselves are too thick to grip)
            cands.append((np.array([x, 0.0, min(max(aim[2], 2.0), self.H)]), "z"))
        for z in self.zs:
            cands.append((np.array([min(max(aim[0], -self.W / 2 + 1), self.W / 2 - 1), 0.0, z]), "x"))
        for q, ax in cands:
            if np.linalg.norm(q - base) > reach:
                continue
            d = np.linalg.norm(q - aim)
            if d < bd:
                best, bd = (q, ax), d
        return best

    def geometry(self):
        """Canes and strands as point lists, for the scene."""
        canes = [[[x, 0.0, 0.0], [x, 0.0, self.H + 5]] for x in (-self.W / 2, self.W / 2)]
        strands = [[[x, 0.0, 0.0], [x, 0.0, self.H]] for x in self.xs[1:-1]]
        strands += [[[-self.W / 2, 0.0, z], [self.W / 2, 0.0, z]] for z in self.zs]
        return {"canes": canes, "strands": strands}


def coil(q, axis, start_dir, r, turns, pitch, n_per=10):
    """Helix around a strand (axis 'x' or 'z') starting at q."""
    a = np.array([1.0, 0, 0]) if axis == "x" else np.array([0, 0, 1.0])
    e1 = unit(start_dir - a * np.dot(start_dir, a))
    if np.linalg.norm(e1) < 1e-6:
        e1 = np.array([0, -1.0, 0])
    e2 = np.cross(a, e1)
    sgn = 1 if np.dot(start_dir, a) >= 0 else -1
    pts = []
    for i in range(int(turns * n_per) + 1):
        th = 2 * math.pi * i / n_per
        pts.append(q + (e1 * math.cos(th) + e2 * math.sin(th)) * r + a * sgn * pitch * th / (2 * math.pi))
    return np.array(pts)


def free_coil(base, d, length, young, rng):
    """A tendril that found nothing: straight while young, then a spiral at the tip."""
    side = unit(np.cross(d, UP)) if abs(np.dot(d, UP)) < .95 else np.array([1.0, 0, 0])
    if young:
        tip = base + d * length
        return bezier(base, base + d * length * .4, tip - UP * .3, tip + side * .25, 10)
    straight = length * 0.55
    p_end = base + d * straight
    pts = list(bezier(base, base + d * straight * .4, p_end - d * straight * .2 + UP * .2, p_end, 8))
    n = unit(np.cross(d, side))
    r0 = 0.55 * rng.uniform(.8, 1.2)
    turns = 2.2
    for i in range(1, 30):
        th = turns * 2 * math.pi * i / 29
        r = r0 * (1 - .65 * i / 29)
        c = p_end + n * r0
        pts.append(c + (-n * math.cos(th) + d * math.sin(th)) * r + side * 0.05 * i / 29)
    return np.array(pts)


# --------------------------------------------------------------------------- growth
def grow(P, day, seed=7, setting="ground", dead=False, env=None):
    rng = random.Random(seed)
    H, G, Lf, Fl = P["habit"], P["growth"], P["leaf"], P["flower"]
    net = Net(P["support"])
    plant = {"subject": P["id"], "day": day, "seed": seed, "setting": setting, "dead": dead, "habit": "climbing",
             "shoots": [], "leaves": [], "flowers": [], "apexes": [], "scales": [],
             "support": net.geometry(),
             "bounds_points": [[-net.W / 2 - 1, 0, 0], [net.W / 2 + 1, 0, 0], [-net.W / 2, 0, net.H + 5], [net.W / 2, 0, net.H + 5]]}
    yoff = -H["stem_offset_from_support_cm"]
    plan = [{"id": 0, "parent": None, "node": None, "birth": G["emergence_day"] - 5, "lane": rng.uniform(-2, 2),
             "max": G["max_nodes_main"]}]
    nb = rng.randint(*H["basal_branches"]["count"])
    for i in range(nb):
        node = rng.randint(*H["basal_branches"]["from_nodes"])
        sgn = 1 if (i + seed) % 2 == 0 else -1
        plan.append({"id": len(plan), "parent": 0, "node": node,
                     "birth": G["emergence_day"] - 5 + node * G["plastochron_days"] + H["basal_branches"]["start_after_days"] + rng.uniform(0, 5),
                     "lane": plan[0]["lane"] + sgn * H["basal_branches"]["lane_cm"] * rng.uniform(.8, 1.25), "max": G["max_nodes_branch"]})
    solved = {}
    for sh in plan:
        r_sh = random.Random(seed * 1000 + sh["id"])
        nodes = []
        k = 0
        while k < sh["max"]:
            t0 = sh["birth"] + k * G["plastochron_days"] * (1 + 0.06 * r_sh.uniform(-1, 1))
            if t0 > day:
                break
            nodes.append({"k": k, "t0": t0, "age": day - t0, "r": [r_sh.random() for _ in range(8)]})
            k += 1
        if not nodes:
            continue
        if sh["parent"] is None:
            root = np.array([sh["lane"], yoff * 1.3, 0.0])
        else:
            par = solved.get(sh["parent"])
            if par is None or sh["node"] >= len(par):
                continue
            root = par[sh["node"]].copy()
        # ---- stem path: up its lane on the net, a few cm in front of it
        pts = [root]
        wander = 0.0
        for j, nd in enumerate(nodes):
            kk = nd["k"] + (2 if sh["parent"] is not None else 0)
            L = sched(G["internode_length"], kk) * (0.85 + 0.3 * nd["r"][0]) * smooth(nd["age"] / G["internode_expand_days"] + .15)
            wander = max(-.3, min(.3, wander * .7 + r_sh.uniform(-.18, .18)))
            p = pts[-1]
            d = np.array([(sh["lane"] - p[0]) * 0.12 + wander, (yoff - p[1]) * 0.35, 1.0])
            if sh["parent"] is not None and j < 2:
                d = d + np.array([np.sign(sh["lane"] - root[0]) * 0.9, 0, 0])  # the branch leaves the main stem sideways
            if p[2] > net.H - 4:
                d = np.array([wander, -0.7, 0.25])  # over the top of the net the stem arches forward
            young = len(nodes) - j <= 2 and nd["age"] < 5
            if young:
                d = d + np.array([0, -0.4, -0.1])  # the free tip nods, searching
            if dead and len(nodes) - j <= 3:
                d = d + np.array([0, -0.6, -1.2])  # a dead tip hangs
            pts.append(p + unit(d) * max(L, 0.05))
        pts = np.array(pts)
        pts[:, 2] = np.maximum(pts[:, 2], 0.0)
        solved[sh["id"]] = pts
        diam = np.array([lerp(H["stem_diameter_base"], H["stem_diameter_tip"], min(1, j / 14)) for j in range(len(pts))])
        if sh["parent"] is not None:
            diam *= 0.85
        plant["shoots"].append({"id": sh["id"], "parent": sh["parent"], "points": pts.tolist(), "radius": (diam / 2).tolist(),
                                "node_age": [0] + [nd["age"] for nd in nodes]})
        # ---- leaves and flowers
        for j, nd in enumerate(nodes):
            node_pt = pts[j + 1]
            tangent = unit(pts[min(j + 2, len(pts) - 1)] - pts[j])
            k = nd["k"] + (2 if sh["parent"] is not None else 0)
            if nd["k"] < G["scale_leaf_nodes"] and sh["parent"] is None:
                plant["scales"].append({"at": node_pt.tolist(), "tangent": tangent.tolist(), "size": 0.45,
                                        "dead": dead or nd["age"] > 30})
                continue
            if j >= len(nodes) - 2 and nd["age"] < 3.0:
                continue  # still folded inside the shoot tip
            leaf = _leaf(P, sh, nd, k, node_pt, tangent, net, day, dead)
            plant["leaves"].append(leaf)
            first = Fl["first_node"] - (3 if sh["parent"] is not None else 0)
            if k >= first:
                plant["flowers"] += _raceme(P, sh, nd, k, node_pt, leaf, dead)
        tip = pts[-1]
        plant["apexes"].append({"shoot": sh["id"], "at": tip.tolist(), "tangent": unit(pts[-1] - pts[-2]).tolist(),
                                "size": 0.9 if sh["parent"] is None else 0.75, "dead": dead})
    for f in plant["flowers"]:  # nothing hangs into the ground
        for key in ("head",):
            f[key][2] = max(f[key][2], 0.4)
    return plant


def _leaf(P, sh, nd, k, node_pt, tangent, net, day, dead):
    Lf = P["leaf"]
    r = nd["r"]
    age = nd["age"]
    s = smooth(age / Lf["expand_days"] + .12)
    size = sched(Lf["size_by_node"], k)
    sgn = 1 if (nd["k"] + sh["id"]) % 2 == 0 else -1
    a = math.radians(28 + 18 * r[1])  # the two ranks turn toward the viewer side of the net
    h = unit(np.array([sgn * math.cos(a), -math.sin(a), 0.0]))
    e = math.radians(24 + 18 * r[2] + (1 - s) * 45 - (18 if dead else 0))
    d = unit(h * math.cos(e) + UP * math.sin(e))
    sv = unit(np.cross(d, UP))
    sen = max(0.0, min(1.0, (age - Lf["senesce_after_days"]) / 14.0))
    if day > Lf["season_end_day"]:
        sen = max(sen, min(0.6, (day - Lf["season_end_day"]) / 25.0) * (1 if age > 20 else .4))
    if dead:
        sen = 1.0
    shrink = 0.72 if dead else 1.0
    stip_full = min(Lf["stipule_length"][1], lerp(*Lf["stipule_length"], size) * (0.88 + 0.2 * r[3]))
    stip = stip_full * s * (0.85 if dead else 1)
    pet = lerp(*Lf["petiole_length"], size) * s
    spacing = lerp(*Lf["rachis_spacing"], size) * s
    lfl = min(Lf["leaflet_length"][1] / 1.08, lerp(*Lf["leaflet_length"], size) * (0.9 + 0.2 * r[4])) * s
    tlen = lerp(*Lf["tendril_length"], size) * s
    pairs = step(Lf["leaflet_pairs_by_node"], k)
    tpairs = step(Lf["tendril_pairs_by_node"], k)
    p0 = node_pt + h * 0.2
    rach = [p0, p0 + d * pet]
    leaflets, tendrils = [], []
    rd = d
    for i in range(pairs):
        if i:
            rd = unit(rd + UP * 0.12)
            rach.append(rach[-1] + rd * spacing)
        q = rach[-1]
        for side in (-1, 1):
            ld = unit(rd * 0.5 + sv * side * 0.86 + UP * 0.08)
            nrm = unit(UP * 0.85 + LIGHT * 0.45 + sv * side * 0.12)
            L_ = lfl * (0.92 + 0.16 * ((r[5] * 7 + i + side) % 1)) * shrink
            leaflets.append({"base": (q + ld * 0.12).tolist(), "dir": ld.tolist(), "normal": nrm.tolist(),
                             "length": L_, "width": L_ * Lf["leaflet_width_ratio"] * (0.8 if dead else 1),
                             "fold": 0.06 + 0.2 * (1 - s) + (0.12 if dead else 0), "curl": 0.25 if dead else 0.0})
    # tendril pairs, then the terminal tendril
    young = age < Lf["catch_after_days"] + 2
    for i in range(tpairs + 1):
        rd = unit(rd + UP * 0.18)
        rach.append(rach[-1] + rd * spacing * 0.7)
        q = rach[-1]
        sides = (-1, 1) if i < tpairs else (0,)
        for side in sides:
            td = unit(rd * 0.6 + sv * side * 0.7 + UP * 0.5)
            T = tlen * (0.85 + 0.25 * ((r[6] * 5 + i) % 1))
            path, caught = None, False
            if age >= Lf["catch_after_days"]:
                aim = q + td * T * 0.75
                aim[1] = 0.0
                hit = net.nearest(q, aim, T * 1.05)
                if hit is not None:
                    g, axis = hit
                    lead = bezier(q, q + td * T * 0.35, g + (q - g) * 0.25 + UP * 0.3, g, 10)
                    back = unit(q - g)
                    hel = coil(g, axis, back + td * .2, net.r + 0.13, 2.5 + 1.5 * r[7], 0.2)
                    path = np.vstack([lead, hel[1:]])
                    caught = True
            if path is None:
                path = free_coil(q, td, T, young, random.Random(int(r[7] * 1e6) + i))
            tendrils.append({"points": path.tolist(), "caught": caught})
    stipules = []
    for side in (-1, 1):
        sd = unit(h * 0.45 + sv * side * 0.8 + UP * 0.55)
        nrm = unit(h * 0.45 + UP * 0.55 + LIGHT * 0.3 + np.array([0, -0.3, 0]))
        stipules.append({"base": (node_pt + sv * side * 0.1).tolist(), "dir": sd.tolist(), "normal": nrm.tolist(),
                         "length": stip, "width": stip * P["leaf"]["stipule_width_ratio"], "side": side,
                         "fold": 0.08 + 0.35 * (1 - s), "curl": 0.3 if dead else 0.0})
    ext = [np.array(l["base"]) + np.array(l["dir"]) * l["length"] for l in leaflets]
    ext += [np.array(t["points"][-1]) for t in tendrils]
    ext += [np.array(s_["base"]) + np.array(s_["dir"]) * s_["length"] for s_ in stipules]
    return {"base": node_pt.tolist(), "shoot": sh["id"], "node": nd["k"], "age": age, "senescence": sen, "dead": dead,
            "rachis": np.array(rach).tolist(), "leaflets": leaflets, "tendrils": tendrils, "stipules": stipules,
            "young": age < 5, "leaflet": max([l["length"] for l in leaflets] or [0]), "stipule": stip, "petiole": pet,
            "diameter": stip, "attach": node_pt.tolist(), "extent": [p.tolist() for p in ext], "h": h.tolist()}


def _raceme(P, sh, nd, k, node_pt, leaf, dead):
    Fl = P["flower"]
    r = random.Random(int(nd["r"][0] * 1e9) + k)
    n = r.randint(*Fl["flowers_per_raceme"])
    h = np.array(leaf["h"])
    out = []
    stip_full = lerp(*P["leaf"]["stipule_length"], sched(P["leaf"]["size_by_node"], k))
    plen = stip_full * r.uniform(*Fl["peduncle_to_stipule"])
    base_age = nd["age"] - 4
    if base_age < 0:
        return out
    bud, op, wl, fill, dry = Fl["bud_days"], Fl["open_days"], Fl["wilt_days"], Fl["pod_fill_days"], Fl["pod_dry_after_days"]
    heavy = base_age > bud + op  # pods pull the peduncle over
    pd = unit(h * 0.7 + UP * (0.25 if heavy else 0.85) + np.array([0, -0.35, 0]))
    pe = node_pt + pd * plen * smooth(base_age / 5 + .3)
    ped = bezier(node_pt, node_pt + UP * plen * .3, pe - pd * plen * .3, pe, 10)
    for i in range(n):
        f_age = base_age - i * 1.5
        if f_age < 0:
            continue
        if f_age < bud:
            state, op_t, pod_t = "bud", f_age / bud, 0.0
        elif f_age < bud + op:
            state, op_t, pod_t = "open", 1.0, 0.0
        elif f_age < bud + op + wl:
            state, op_t, pod_t = "wilt", 1.0, 0.05
        elif f_age < bud + op + wl + dry:
            pod_t = min(1.0, (f_age - bud - op - wl) / fill)
            state, op_t = ("pod" if pod_t < 1 else "pod"), 0.0
        else:
            state, op_t, pod_t = "dry pod", 0.0, 1.0
        if dead:
            if state in ("bud", "open", "wilt") or pod_t < 0.45:
                continue  # unripe flowers and small pods fall
            state = "dry pod"
        spread = (i - (n - 1) / 2) * 0.9
        side = unit(np.cross(h, UP))
        hp = pe + side * spread + pd * 0.3
        if state in ("pod", "dry pod"):
            axis = unit(-UP * 0.85 + h * 0.35 + side * spread * 0.2 + np.array([0, -0.2, 0]))
        else:
            axis = unit(h * 0.45 + np.array([0, -0.85, 0]) + UP * 0.05)  # flowers turn out from the net, toward the light
        out.append({"base": node_pt.tolist(), "shoot": sh["id"], "node": nd["k"], "state": state, "open": op_t, "pod_t": pod_t,
                    "peduncle": ped.tolist(), "draw_peduncle": i == 0, "head": hp.tolist(), "axis": axis.tolist(),
                    "size": lerp(*Fl["corolla_length"], r.random()), "banner": lerp(*Fl["banner_width"], r.random()),
                    "calyx": lerp(*Fl["calyx_length"], r.random()),
                    "pod_len": lerp(*Fl["pod_length"], r.random()), "pod_w": lerp(*Fl["pod_width"], r.random()),
                    "seeds": r.randint(*Fl["seeds_per_pod"]), "spin": r.uniform(-.2, .2)})
    return out


# --------------------------------------------------------------------------- checks
def checks(P, plants):
    out = []
    for stage, pl in plants.items():
        if stage in ("mature", "past"):
            old = [t for l in pl["leaves"] if l["age"] >= P["leaf"]["catch_after_days"] + 1 for t in l["tendrils"]]
            held = sum(t["caught"] for t in old) / max(1, len(old))
            out.append((stage, "tendrils hold the net", held > 0.45, f"{held * 100:.0f}% of grown tendrils coiled on a strand"))
            far = [abs(p[1]) for s in pl["shoots"] for p in s["points"] if p[2] > 10]
            out.append((stage, "the vine climbs close to its support", max(far or [0]) < 6, f"furthest stem point {max(far or [0]):.1f} cm from the net"))
            pods = [f for f in pl["flowers"] if f["state"] in ("pod", "dry pod")]
            bad = sum(1 for f in pods if f["axis"][2] > -0.3)
            out.append((stage, "pods hang", bad == 0, f"{bad} of {len(pods)} pods not hanging"))
    return out


# --------------------------------------------------------------------------- geometry
def build(P, plant, rng):
    import scene
    from pathlib import Path
    Lf, Fl, S = P["leaf"], P["flower"], P["support"]
    vt = scene.pinnate_vein_texture(Path(scene.__file__).parent / "cache" / "pinnate_veins_6.png", 6)
    mats = {"leaf": scene._material("leaf", "leaf", 0.5, backface=tuple(Lf["colour_under"]), veins=(vt, tuple(Lf["colour_vein"]), 0.45)),
            "stem": scene._material("stem", "stem", 0.45),
            "petal": scene._material("petal", "petal", 0.55, sheen=0.3),
            "calyx": scene._material("calyx", "calyx", 0.5),
            "fruit": scene._material("fruit", "fruit", 0.35),
            "support": scene._material("support", "support", 0.7)}
    dead = plant["dead"]
    idx = 10
    # support
    cc, tc = np.array(S["colour_cane"]), np.array(S["colour_twine"])
    for i, c in enumerate(plant["support"]["canes"]):
        p = scene._resample(c, 4.0)
        scene._tube(f"cane{i}", p, np.full(len(p), S["cane_radius"]), lambda t, a: cc * (0.9 + 0.1 * math.sin(t * 40)), mats["support"], idx, 10)
        idx += 1
    tw = scene.MeshBatch()
    for st in plant["support"]["strands"]:
        p = scene._resample(st, 3.0)
        tw.add(*scene.tube_geometry(p, np.full(len(p), S["twine_radius"]), lambda t, a: tc, sides=5, cap=False))
    tw.emit("net", mats["support"], idx)
    idx += 1
    # stems
    sc = np.array(P["stem"]["colour_dead" if dead else "colour"])
    for s in plant["shoots"]:
        pts = scene._catmull(s["points"], 4)
        rad = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(s["radius"])), s["radius"])
        scene._tube(f"stem{s['id']}", pts, rad, lambda t, a: sc * (0.93 + 0.1 * t), mats["stem"], idx, 10)
        idx += 1
    for i, sl in enumerate(plant["scales"]):
        c = np.array(Lf["colour_dead"]) if sl["dead"] else np.array(Lf["colour_young"])
        tg = np.array(sl["tangent"])
        for side in (-1, 1):
            d = unit(tg * 0.6 + unit(np.cross(tg, [0, 1.0, 0])) * side * 0.8)
            v, f, cl, uv = scene.blade(sl["at"], d, unit(np.cross(d, [0, 1.0, 0])) * side, sl["size"], sl["size"] * .6,
                                       lambda t: 0.5 * math.sin(math.pi * min(1, t * 1.1)) ** .7, lambda t, s_: c, 6, 4, fold=.2)
            scene._mesh_object(f"scale{i}_{side}", v, f, cl, mats["leaf"], idx, uvs=uv)
        idx += 1
    # leaves
    for li, lf in enumerate(plant["leaves"]):
        young = max(0.0, 1 - lf["age"] / 10)
        base_c = np.array(Lf["colour_top"]) * (1 - young) + np.array(Lf["colour_young"]) * young
        base_c = base_c * (1 - lf["senescence"]) + np.array(Lf["colour_senescent"]) * lf["senescence"]
        if lf["dead"]:
            base_c = np.array(Lf["colour_dead"])
        base_c = base_c * rng.uniform(.95, 1.05)
        wav = rng.uniform(0, 6.3)
        # rachis + tendrils: one stem-coloured object
        rb = scene.MeshBatch()
        rc = sc * (0.98 if not lf["dead"] else 1.0)
        rp = scene._catmull(lf["rachis"], 3)
        rb.add(*scene.tube_geometry(rp, np.linspace(0.09, 0.05, len(rp)), lambda t, a: rc, sides=6))
        for t in lf["tendrils"]:
            tp = np.array(t["points"])
            rb.add(*scene.tube_geometry(tp, np.linspace(0.05, 0.03, len(tp)), lambda t_, a: rc * 1.04, sides=5))
        rb.emit(f"rachis{li}", mats["stem"], idx)
        idx += 1
        for si, st in enumerate(lf["stipules"]):
            side = st["side"]

            def hw(t, side=side):  # obliquely ovate, a rounded lobe on the stem side, toothed below
                big = 0.5 * math.sin(math.pi * min(1.0, 0.06 + t * 0.98)) ** 0.55 * (1 + 0.32 * (1 - t) ** 2)
                small = 0.32 * math.sin(math.pi * min(1.0, t * 1.02)) ** 0.8
                if t < 0.5:
                    big *= 1 - 0.07 * (1 + math.sin(t * 70))
                return (big, small) if side > 0 else (small, big)

            def col(t, s_, c=base_c, w=wav):
                fleck = math.sin(t * 23 + w) * math.sin(s_ * 17 + w * 2) > 0.72 and not lf["dead"]
                return c * (0.95 + 0.08 * t) * (1 if not fleck else 1) + (np.array(Lf["colour_stipule_fleck"]) - c) * (0.45 if fleck else 0)
            v, f, cl, uv = scene.blade(st["base"], st["dir"], st["normal"], st["length"], st["width"], hw, col, 14, 10,
                                       fold=st["fold"], arch=-0.06, curl=st["curl"])
            scene._mesh_object(f"stipule{li}_{si}", v, f, cl, mats["leaf"], idx, uvs=uv)
            idx += 1
        for k, lt in enumerate(lf["leaflets"]):
            def colf(t, s_, c=base_c):
                return c * (0.92 + 0.1 * t) * (1 - 0.04 * abs(s_))
            v, f, cl, uv = scene.blade(lt["base"], lt["dir"], lt["normal"], lt["length"], lt["width"],
                                       lambda t: 0.5 * math.sin(math.pi * min(1.0, 0.03 + t ** 0.75 * 0.97)) ** 0.5,  # ovate, obtuse tip
                                       colf, 14, 8, fold=lt["fold"], arch=-0.05 - (0.15 if lf["dead"] else 0), curl=lt["curl"],
                                       twist=rng.uniform(-.15, .15))
            scene._mesh_object(f"leaflet{li}_{k}", v, f, cl, mats["leaf"], idx, uvs=uv)
            idx += 1
    # flowers and pods
    for fi, fl in enumerate(plant["flowers"]):
        pc = sc
        if fl["draw_peduncle"]:
            pp = np.array(fl["peduncle"])
            scene._tube(f"peduncle{fi}", pp, np.linspace(0.07, 0.05, len(pp)), lambda t, a: pc, mats["stem"], idx, 6)
        end = np.array(fl["peduncle"][-1])
        head = np.array(fl["head"])
        scene._tube(f"pedicel{fi}", scene._bezier(end, end + (head - end) * .5 + UP * .2, head - np.array(fl["axis"]) * .3, head, 6),
                    np.full(7, 0.045), lambda t, a: pc, mats["stem"], idx, 6)
        idx += 1
        if fl["state"] in ("pod", "dry pod"):
            _pod(scene, fl, mats, idx, Fl, rng)
        else:
            _pea_flower(scene, fl, mats, idx, Fl, rng)
        idx += 1
    # shoot tips
    for ap in plant["apexes"]:
        _apex(scene, ap, mats, idx, Lf, plant["dead"])
        idx += 1


def _calyx(scene, at, axis, L, col, mat, idx, batch=None):
    side = unit(np.cross(axis, UP)) if abs(np.dot(axis, UP)) < .95 else np.array([1.0, 0, 0])
    up = unit(np.cross(side, axis))
    b = batch or scene.MeshBatch()
    b.add(*scene.tube_geometry([at - axis * 0.1, at + axis * L * 0.35], [0.16 * L / 1.1, 0.24 * L / 1.1], lambda t, a: col, 8, cap=False))
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        rad = side * math.cos(a) + up * math.sin(a)
        d = unit(axis * 0.85 + rad * 0.35)
        v, f, c, uv = scene.blade(at + axis * L * 0.3 + rad * 0.2 * L, d, rad, L * 0.6, L * 0.24,
                                  lambda t: 0.5 * math.sin(math.pi * min(1, .1 + t * .9)) ** 1.2 * (1 - t * .6), lambda t, s_: col, 6, 3, fold=0.1)
        b.add(v, f, c, uv)
    if batch is None:
        b.emit(f"calyx{idx}", mat, idx)
    return b


def _pea_flower(scene, fl, mats, idx, Fl, rng):
    head, axis = np.array(fl["head"]), unit(fl["axis"])
    side = unit(np.cross(axis, UP))
    up = unit(np.cross(side, axis))
    Lc, Wb = fl["size"], fl["banner"]
    white, base = np.array(Fl["colour"]), np.array(Fl["colour_base"])
    _calyx(scene, head, axis, fl["calyx"], np.array(Fl["colour_calyx"]), mats["calyx"], idx)
    pb = scene.MeshBatch()
    if fl["state"] == "bud":
        s = 0.45 + 0.4 * fl["open"]
        tipc = base * (1 - fl["open"]) + white * fl["open"]
        d = unit(axis * 0.7 + up * 0.7)
        for sd in (-1, 1):
            v, f, c, uv = scene.blade(head + axis * fl["calyx"] * 0.3, d, side * sd, Lc * s, Lc * s * 0.55,
                                      lambda t: 0.5 * math.sin(math.pi * min(1, .05 + t)) ** .8, lambda t, s_: base * (1 - t) + tipc * t, 8, 4, fold=0.35)
            pb.add(v, f, c, uv)
        pb.emit(f"bud{idx}", mats["petal"], idx)
        return
    wilt = fl["state"] == "wilt"
    sh = 0.7 if wilt else 1.0
    wc = (white * 0.6 + np.array([0.75, 0.62, 0.45]) * 0.4) if wilt else white
    at = head + axis * fl["calyx"] * 0.35
    # banner (standard): broad, upright, reflexed back, notched at the tip
    bd = unit(up * 0.9 - axis * 0.25)
    v, f, c, uv = scene.blade(at, bd, axis, Lc * 0.95 * sh, Wb * sh,
                              lambda t: (0.06 if t < .12 else 0.5 * math.sin(math.pi * min(1, (t - .1) / .95 * .55 + .45 * min(1, (t - .1) / .95))) ** .5)
                              * (1 - 0.18 * max(0, t - .93) / .07),
                              lambda t, s_: base * max(0, 1 - t * 4) + wc * min(1, t * 4) * (1 - .04 * abs(s_)), 14, 10,
                              fold=0.12, arch=-0.12 if not wilt else 0.15)
    pb.add(v, f, c, uv)
    # wings: two, forward on either side of the keel
    for sd in (-1, 1):
        wd = unit(axis * 0.9 + up * 0.25 + side * sd * 0.18)
        v, f, c, uv = scene.blade(at + side * sd * 0.12, wd, side * sd + up * 0.3, Lc * 0.82 * sh, Lc * 0.5 * sh,
                                  lambda t: 0.5 * math.sin(math.pi * min(1, .1 + t * .9)) ** .6, lambda t, s_: wc * (0.97 + .03 * t), 10, 6,
                                  fold=0.05, arch=0.08)
        pb.add(v, f, c, uv)
    # keel: a small boat between the wings, curving up
    for sd in (-1, 1):
        v, f, c, uv = scene.blade(at - up * 0.05, unit(axis + up * 0.1), side * sd, Lc * 0.68 * sh, Lc * 0.3 * sh,
                                  lambda t: 0.5 * math.sin(math.pi * min(1, .1 + t * .9)) ** .9, lambda t, s_: base * .4 + wc * .6, 8, 4,
                                  arch=0.2)
        pb.add(v, f, c, uv)
    pb.emit(f"flower{idx}", mats["petal"], idx)


def _pod(scene, fl, mats, idx, Fl, rng):
    head, axis = np.array(fl["head"]), unit(fl["axis"])
    dry = fl["state"] == "dry pod"
    side = unit(np.cross(axis, UP)) if abs(np.dot(axis, UP)) < .97 else np.array([1.0, 0, 0])
    depth = unit(np.cross(axis, side))
    t_ = fl["pod_t"]
    L = fl["pod_len"] * (0.25 + 0.75 * t_ ** 0.6)
    W = fl["pod_w"] * (0.3 + 0.7 * t_)
    fill = max(0.0, (t_ - 0.4) / 0.6)
    col = np.array(Fl["colour_pod_dry"] if dry else Fl["colour_pod"])
    n_t, n_s = 30, 14
    verts, cols, faces = [], [], []
    curve = 0.12 * L
    for i in range(n_t + 1):
        t = i / n_t
        c = head + axis * L * t + side * curve * math.sin(math.pi * t) * 0.6 + depth * curve * (t ** 2) * 0.4
        prof = math.sin(math.pi * min(1, 0.03 + t * 0.97)) ** 0.42 * (1 - 0.55 * max(0, t - .9) / .1)
        bump = 1 + 0.1 * fill * abs(math.sin(fl["seeds"] * math.pi * t)) ** 1.5
        r = W / 2 * prof * bump
        ry = r * (0.52 if dry else 0.8)
        tw = (0.6 * t) if dry else 0.0
        for j in range(n_s):
            a = 2 * math.pi * j / n_s
            ca, sa = math.cos(a + tw), math.sin(a + tw)
            ridge = 1 + (0.06 if abs(math.sin(a)) > 0.97 else 0)  # sutures
            verts.append(c + side * r * math.cos(a) * ridge + depth * ry * math.sin(a))
            cols.append(col * (0.92 + 0.12 * (0.5 + 0.5 * math.sin(a))) * (1 - (0.15 * math.sin(t * 31) ** 8 if dry else 0)))
            _ = (ca, sa)
    for i in range(n_t):
        for j in range(n_s):
            a, b = i * n_s + j, i * n_s + (j + 1) % n_s
            faces.append((a, b, b + n_s, a + n_s))
    pb = scene.MeshBatch()
    pb.add(verts, faces, cols)
    beak = head + axis * L * 1.0
    pb.add(*scene.tube_geometry([beak - axis * .1, beak + axis * 0.35 + side * 0.1], [0.05, 0.02], lambda t, a: col * .9, 5))
    pb.emit(f"pod{idx}", mats["fruit"], idx)
    cal = np.array(Fl["colour_pod_dry"]) * 0.9 if dry else np.array(Fl["colour_calyx"])
    _calyx(scene, head - axis * 0.25, axis, fl["calyx"] * 0.9, cal, mats["calyx"], idx)
    if fl["state"] == "pod" and t_ < 0.3:  # the withered corolla still clings to a young pod
        v, f, c, uv = scene.blade(head + axis * 0.2, unit(axis + side * .3), side, 1.0, 0.7,
                                  lambda t: 0.5 * math.sin(math.pi * min(1, .1 + t)) ** .8, lambda t, s_: np.array([0.82, 0.74, 0.6]), 6, 4,
                                  fold=0.3, curl=0.3)
        scene._mesh_object(f"oldpetal{idx}", v, f, c, mats["petal"], idx, uvs=uv)


def _apex(scene, ap, mats, idx, Lf, dead):
    at, tg = np.array(ap["at"]), unit(ap["tangent"])
    c = np.array(Lf["colour_dead"] if dead else Lf["colour_young"])
    s = ap["size"]
    b = scene.MeshBatch()
    side = unit(np.cross(tg, UP)) if abs(np.dot(tg, UP)) < .97 else np.array([1.0, 0, 0])
    for k, (sd, L) in enumerate([(-1, 1.8), (1, 1.6), (-1, 1.1), (1, 0.8)]):
        d = unit(tg * 0.9 + side * sd * 0.25 + np.array([0, -0.15, 0]))
        v, f, cl, uv = scene.blade(at + tg * 0.25 * k, d, unit(side * -sd + np.array([0, -0.4, 0])), L * s, L * s * 0.75,
                                   lambda t: 0.5 * math.sin(math.pi * min(1, .06 + t)) ** .6, lambda t, s_: c * (0.95 + .1 * t), 8, 6,
                                   fold=0.42, arch=0.12)
        b.add(v, f, cl, uv)
    for sd in (-1, 1):  # the youngest tendrils poke out of the bud
        p0 = at + tg * 0.6 * s
        tp = scene._bezier(p0, p0 + tg * 0.8, p0 + tg * 1.6 + side * sd * 0.5, p0 + tg * 2.0 * s + side * sd * 0.9 - UP * .2, 8)
        b.add(*scene.tube_geometry(tp, np.linspace(0.05, 0.03, len(tp)), lambda t, a: c, 5))
    b.emit(f"apex{idx}", mats["leaf"], idx)
