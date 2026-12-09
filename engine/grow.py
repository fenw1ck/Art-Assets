"""Components 3 and 4: structure generator (growth over time) and physics solver.

grow(params, day, seed) returns a plant graph in centimetres, z up, pot centred at the
origin. The same seed grown to a later day contains everything an earlier day had, so
life stages are consistent by construction: a stage is just a day.

Growth: shoots lay down a node every plastochron; internodes, leaves and flowers expand
with age along smooth curves; leaves senesce and drop with age. Every shoot ends in an
apex (the youngest folded leaf on an upturned tip) - never a bare branch end.

Physics: each shoot is a chain of points solved with position-based dynamics: length
constraints, bending stiffness that falls from the thick base to the soft tip, gravity
scaled by the load each node carries (its leaf and flower), an upward bias on the young
tip (negative gravitropism), and collisions with the soil, the pot rim, the pot wall and
the ground. Leaves are then placed on petioles that turn their blades toward the light,
and crowded blades push each other apart.
"""
import json
import math
import random
from pathlib import Path

import numpy as np

UP = np.array([0.0, 0.0, 1.0])


def load(subject):
    p = Path(__file__).parent / "subjects" / "plants" / f"{subject}.json"
    return json.loads(p.read_text())


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


# --------------------------------------------------------------------------- environment
class Ground:
    """Open ground (a greenhouse bed): soil at z = 0 and nothing else to collide with."""
    kind = "ground"
    R = Ri = H = Rb = 0.0
    soil = 0.0

    def collide(self, p, clearance):
        x, y, z = p
        if z < clearance:
            return np.array([x, y, clearance]), True
        return np.array([x, y, z]), False


def setting_for(P, setting):
    return Ground() if setting == "ground" else Pot(P["presentation"]["pot"])


class Pot:
    kind = "pot"

    def __init__(self, cfg):
        self.R = cfg["rim_radius"]
        self.Ri = cfg["inner_radius"]
        self.H = cfg["height"]
        self.soil = cfg["soil"]
        self.Rb = cfg["base_radius"]

    def wall_radius(self, z):
        return lerp(self.Rb, self.R, max(0.0, min(1.0, z / self.H)))

    def collide(self, p, clearance):
        """Project a point out of the soil, pot and ground. Returns (point, touching)."""
        x, y, z = p
        r = math.hypot(x, y)
        touched = False
        if r < self.Ri:  # inside the pot
            floor = self.soil + clearance
            if z < floor:
                z, touched = floor, True
        elif r < self.R + clearance and z < self.H + clearance:
            # on or in the rim/wall: lift onto the rim if near the top, else push outward
            if z > self.H - 2.0:
                z, touched = self.H + clearance, True
            else:
                rw = self.wall_radius(z) + clearance
                if r < rw:
                    s = rw / max(r, 1e-6)
                    x, y, touched = x * s, y * s, True
        if z < clearance:
            z, touched = clearance, True
        return np.array([x, y, z]), touched


# --------------------------------------------------------------------------- growth
def _shoot_plan(P, rng):
    """Decide the shoot hierarchy once per seed (independent of day)."""
    H = P["habit"]
    shoots = [{"id": 0, "parent": None, "node": None, "birth": 4.0,
               "azimuth": rng.uniform(0, 360), "lean": 0.25, "max_nodes": 26}]
    n_basal = rng.randint(*H["basal_shoots"]["count"])
    az0 = shoots[0]["azimuth"]
    for i in range(n_basal):
        node = rng.randint(*H["basal_shoots"]["from_nodes"])
        az = az0 + 360 * (i + 1) / (n_basal + 1) + rng.uniform(-25, 25)
        shoots.append({"id": len(shoots), "parent": 0, "node": node,
                       "birth": 4.0 + node * P["growth"]["plastochron_days"] + H["basal_shoots"]["start_after_days"] + rng.uniform(0, 6),
                       "azimuth": az, "lean": rng.uniform(0.15, 0.45), "max_nodes": rng.randint(22, 32)})
    return shoots


def _nodes_for(P, shoot, day, rng_shoot):
    G = P["growth"]
    out = []
    k = 0
    while k < shoot["max_nodes"]:
        t0 = shoot["birth"] + k * G["plastochron_days"] * (1 + 0.08 * rng_shoot.uniform(-1, 1))
        if t0 > day:
            break
        age = day - t0
        Lf = lerp(G["internode_length"][0], G["internode_length"][1], min(1, k / 9)) * rng_shoot.uniform(.8, 1.15)
        if shoot["parent"] is None and k < len(G.get("seedling_internodes_cm", [])):
            Lf = G["seedling_internodes_cm"][k]  # the short upright epicotyl of the seedling
        out.append({"k": k, "t0": t0, "age": age, "L": Lf * smooth(age / G["internode_expand_days"] + .15),
                    "r1": rng_shoot.random(), "r2": rng_shoot.random(), "r3": rng_shoot.random(), "r4": rng_shoot.random()})
        k += 1
    return out


def grow(P, day, seed=7, setting="pot", dead=False, env=None):
    """Grow a subject with the generator for its habit (habits/<type>.py); trailing is built in.
    env: optional environment (compose.Env) whose obstacles the growth must respect."""
    kind = P["habit"]["type"]
    if kind != "trailing":
        import importlib
        return importlib.import_module(f"habits.{kind}").grow(P, day, seed, setting, dead, env=env)
    return grow_trailing(P, day, seed, setting, dead, env)


def grow_trailing(P, day, seed=7, setting="pot", dead=False, env=None):
    """dead: the plant was killed (an annual's frost): it keeps its last shape but collapses,
    every leaf shrivels and browns, flowers are gone and only dry fruit remains."""
    rng = random.Random(seed)
    plan = _shoot_plan(P, rng)
    pot = env if env is not None else setting_for(P, setting)
    H, G, Lf, Fl = P["habit"], P["growth"], P["leaf"], P["flower"]
    plant = {"subject": P["id"], "day": day, "seed": seed, "setting": setting, "dead": dead,
             "shoots": [], "leaves": [], "flowers": [], "apexes": []}

    # side shoots from later nodes are planned lazily but deterministically per (shoot, node)
    k_side = 0
    i = 0
    while i < len(plan):
        sh = plan[i]
        nodes = _nodes_for(P, sh, day, random.Random(seed * 1000 + sh["id"]))
        sh["nodes"] = nodes
        for nd in nodes:
            if sh["id"] != 0 and 4 <= nd["k"] <= 14 and nd["r4"] < H["side_shoot_probability"] and len(plan) < 14:
                child = {"id": len(plan), "parent": sh["id"], "node": nd["k"], "birth": nd["t0"] + 16,
                         "azimuth": sh["azimuth"] + (35 if nd["r1"] > .5 else -35), "lean": .4, "max_nodes": 14}
                if not any(c["parent"] == sh["id"] and c["node"] == nd["k"] for c in plan):
                    plan.append(child)
        i += 1

    # ---- build each shoot as a point chain, roots first so children attach to solved parents
    solved = {}
    for sh in plan:
        nodes = sh["nodes"]
        if len(nodes) < 1:
            continue
        if sh["parent"] is None:
            root = np.array([0.0, 0.0, pot.soil])
        else:
            par = solved.get(sh["parent"])
            if par is None or sh["node"] >= len(par["pts"]):
                continue
            root = par["pts"][sh["node"]].copy()
        az = math.radians(sh["azimuth"])
        out_dir = np.array([math.cos(az), math.sin(az), 0.0])
        # rest direction: up at first, leaning outward as the shoot lengthens (stems flop)
        pts = [root]
        for j, nd in enumerate(nodes):
            if sh["parent"] is None and j < len(G.get("seedling_internodes_cm", [])):
                elev = math.radians(86)  # the seedling's epicotyl grows straight up
            else:
                elev = math.radians(lerp(75, 8, min(1, j / 5)) - sh["lean"] * 30)
            d = unit(out_dir * math.cos(elev) + UP * math.sin(elev))
            pts.append(pts[-1] + d * max(nd["L"], 0.05))
        pts = np.array(pts)
        load = np.ones(len(pts))
        for j, nd in enumerate(nodes):
            leafd = _leaf_size(Lf, nd)
            load[j + 1] += 0.012 * leafd ** 2  # blade + petiole weight relative to a stem segment
        diam = np.array([lerp(H["stem_diameter_base"], H["stem_diameter_tip"], j / max(1, len(pts) - 1)) for j in range(len(pts))])
        youth = np.array([0.0] + [max(0.0, 1 - nd["age"] / 9.0) for nd in nodes])
        upright = len(G.get("seedling_internodes_cm", [])) if sh["parent"] is None else 0
        stiff = H["stem_stiffness"] * (0.25 if dead else 1.0)  # dead stems lose turgor and slump
        pts = _solve_chain(pts, load, diam, youth * (0 if dead else 1), pot, stiff, G["shoot_tip_gravitropism"], upright)
        solved[sh["id"]] = {"pts": pts}
        plant["shoots"].append({"id": sh["id"], "parent": sh["parent"], "points": pts.tolist(),
                                "radius": (diam / 2).tolist(), "node_age": [0] + [nd["age"] for nd in nodes]})

        # ---- leaves, flowers and apex along this shoot
        phi0 = random.Random(seed * 7 + sh["id"]).uniform(0, 360)
        for j, nd in enumerate(nodes):
            node_pt = pts[j + 1]
            tangent = unit(pts[min(j + 2, len(pts) - 1)] - pts[j]) if len(pts) > 1 else UP
            if nd["age"] < 2.2 and j == len(nodes) - 1:
                plant["apexes"].append({"shoot": sh["id"], "at": node_pt.tolist(), "tangent": tangent.tolist(),
                                        "leaf_diameter": 0.9 + nd["age"] * .4})
                continue
            if nd["age"] < Lf["senesce_after_days"] + Lf.get("drop_after_senescence_days", 18):
                leaf = _place_leaf(Lf, nd, node_pt, tangent, phi0 + nd["k"] * G["phyllotaxis_degrees"], pot)
                if leaf and dead:
                    _kill_leaf(leaf, node_pt, pot)
                if leaf:
                    leaf["shoot"], leaf["node"] = sh["id"], nd["k"]
                    plant["leaves"].append(leaf)
            fl = _place_flower(Fl, nd, node_pt, tangent, phi0 + nd["k"] * G["phyllotaxis_degrees"] + 180, pot, sh)
            if fl and dead:
                fl = None if fl["state"] != "fruit" else dict(fl, state="dry fruit", head=(np.array(fl["base"]) + (np.array(fl["head"]) - np.array(fl["base"])) * .4).tolist())
            if fl:
                fl["shoot"], fl["node"] = sh["id"], nd["k"]
                plant["flowers"].append(fl)
        # a shoot whose last node is no longer young still ends in an apex: the next primordium
        if not plant["apexes"] or plant["apexes"][-1]["shoot"] != sh["id"]:
            tip = pts[-1]
            tangent = unit(pts[-1] - pts[-2]) if len(pts) > 1 else UP
            plant["apexes"].append({"shoot": sh["id"], "at": tip.tolist(), "tangent": tangent.tolist(), "leaf_diameter": 0.9})

    _uncrowd(plant["leaves"], pot)
    return plant


def _kill_leaf(leaf, node_pt, pot):
    """Frost-killed: the blade shrivels to about two thirds and hangs from a limp petiole."""
    leaf["senescence"] = 1.0
    leaf["dead"] = True
    leaf["diameter"] *= 0.68
    a = np.array(leaf["attach"])
    droop = node_pt + (a - node_pt) * np.array([0.8, 0.8, 0.25])
    leaf["attach"], _ = pot.collide(droop, 0.4)
    leaf["attach"] = leaf["attach"].tolist()
    leaf["normal"] = unit(np.array(leaf["normal"]) + np.array([0.0, 0.0, -0.2]) + np.array([0.3, 0.1, 0.0])).tolist()


def _leaf_size(Lf, nd):
    k = nd["k"]
    dmax = lerp(Lf["blade_diameter"][0] + 0.8, Lf["blade_diameter"][1], min(1, k / 7)) * (0.78 + 0.22 * nd["r1"])
    late = Lf.get("season_end_day")  # leaves made late in the season stay smaller
    if late and nd["t0"] > late - 25:
        dmax *= 0.7
    return min(dmax, Lf["blade_diameter"][1]) * smooth(nd["age"] / Lf["expand_days"] + .1)


def _place_leaf(Lf, nd, node_pt, tangent, phi_deg, pot):
    D = _leaf_size(Lf, nd)
    if D < 0.6:
        return None
    pmax = lerp(Lf["petiole_length"][0], Lf["petiole_length"][1] * .75, min(1, nd["k"] / 8)) * (0.8 + 0.35 * nd["r2"])
    plen = pmax * smooth(nd["age"] / Lf["expand_days"] + .05)
    phi = math.radians(phi_deg)
    side = unit(np.cross(tangent, UP) * math.cos(phi) + np.cross(tangent, np.cross(tangent, UP)) * math.sin(phi) * -1)
    if np.linalg.norm(side) < .1:
        side = np.array([math.cos(phi), math.sin(phi), 0.0])
    # petiole rises from the node, sideways first, then up; the blade faces the light
    start_dir = unit(side * 0.8 + UP * 0.6)
    end = node_pt + side * plen * 0.55 + UP * plen * 0.5  # an arching petiole, not a vertical pole
    end, _ = pot.collide(end, 0.3 + D * 0.1)
    light = unit(np.array([-0.45, -0.55, 1.0]))
    tilt = (nd["r3"] - .5) * 0.5
    normal = unit(light * 0.55 + UP * 0.45 + side * tilt)
    age = nd["age"]
    sen = max(0.0, min(1.0, (age - Lf["senesce_after_days"]) / 14.0))
    if Lf.get("season_end_day") and nd["t0"] + age > Lf["season_end_day"]:
        sen = max(sen, min(0.55, (nd["t0"] + age - Lf["season_end_day"]) / 30.0))
    return {"base": node_pt.tolist(), "start_dir": start_dir.tolist(), "attach": end.tolist(),
            "normal": normal.tolist(), "diameter": D, "petiole": plen, "age": age, "senescence": sen,
            "spin": nd["r1"] * 360, "young": age < 5}


def _place_flower(Fl, nd, node_pt, tangent, phi_deg, pot, sh):
    if nd["k"] < Fl["first_node"] or nd["t0"] + 8 < Fl["first_day"] or nd["r2"] > Fl["probability_per_node"]:
        return None
    age = nd["age"] - 3
    if age < 0:
        return None
    bud, op = Fl["bud_days"], Fl["open_days"]
    if age < bud:
        state, open_t = "bud", age / bud
    elif age < bud + op:
        state, open_t = "open", 1.0
    elif age < bud + op + 3:
        state, open_t = "wilt", 1 - (age - bud - op) / 3
    elif age < bud + op + 30:
        state, open_t = "fruit", 0.0
    else:
        return None
    phi = math.radians(phi_deg)
    side = np.array([math.cos(phi), math.sin(phi), 0.0])
    plen = lerp(*Fl["pedicel_length"], nd["r3"]) * smooth(age / 4 + .3)
    rise = 1.6 if state in ("bud", "open") else -0.2
    end = node_pt + unit(side * 0.35 + UP * rise) * plen
    end, _ = pot.collide(end, 1.5)
    face = unit(side * 0.6 + np.array([-0.25, -0.75, 0.0]) * 0.8 + UP * 0.55)
    return {"base": node_pt.tolist(), "head": end.tolist(), "facing": face.tolist(), "state": state,
            "open": open_t, "diameter": lerp(*Fl["diameter"], nd["r4"]), "spin": nd["r1"] * 40 - 20}


# --------------------------------------------------------------------------- physics
def _solve_chain(rest, load, diam, youth, pot, stiffness, tip_lift, upright=0, steps=260, iters=4):
    n = len(rest)
    if n < 3:
        return rest
    P = rest.copy()
    prev = P.copy()
    L = np.linalg.norm(np.diff(rest, axis=0), axis=1)
    k_bend = np.clip(stiffness * (diam / diam[0]) ** 3 * 0.9, 0.0015, 0.9)
    k_bend[1] = max(k_bend[1], 0.25)
    k_bend[1:upright + 1] = np.maximum(k_bend[1:upright + 1], 0.7)  # the thick epicotyl holds upright  # the crown holds the first segment's angle
    rest_vec = np.diff(rest, axis=0)
    g = np.array([0, 0, -1.0]) * 0.02
    for step in range(steps):
        vel = (P - prev) * 0.82
        prev = P.copy()
        acc = g[None, :] * load[:, None] + UP[None, :] * 0.02 * tip_lift * youth[:, None] * 1.6
        P = P + vel + acc
        P[0] = rest[0]
        for _ in range(iters):
            # bending: pull each point toward its rest direction from the previous point
            for i in range(1, n - 1):
                d_rest = rest_vec[i] / (np.linalg.norm(rest_vec[i]) + 1e-9)
                d_prev = unit(P[i] - P[i - 1])
                # rest shape is defined relative to the previous segment: rotate rest dir by the
                # change of the previous segment from its own rest
                target = P[i] + _rotate_like(d_rest, rest_vec[i - 1], P[i] - P[i - 1]) * L[i]
                P[i + 1] += (target - P[i + 1]) * k_bend[i]
            # inextensible stem
            for i in range(n - 1):
                d = P[i + 1] - P[i]
                dl = np.linalg.norm(d) + 1e-9
                corr = d * (1 - L[i] / dl)
                if i == 0:
                    P[i + 1] -= corr
                else:
                    P[i] += corr * 0.5
                    P[i + 1] -= corr * 0.5
            P[0] = rest[0]
            for i in range(1, n):
                P[i], _ = pot.collide(P[i], diam[i] * 0.5 + 0.05)
    return P


def _rotate_like(v, a, b):
    """Rotate v by the rotation that takes direction a to direction b."""
    a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float))
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    d = float(np.dot(a, b))
    if s < 1e-8:
        return v if d > 0 else -v
    k = c / s
    ang = math.atan2(s, d)
    return v * math.cos(ang) + np.cross(k, v) * math.sin(ang) + k * np.dot(k, v) * (1 - math.cos(ang))


def _uncrowd(leaves, pot, rounds=40):
    """Blades push each other apart: allow some overlap (they layer), not interpenetration."""
    if not leaves:
        return
    A = np.array([l["attach"] for l in leaves], float)
    B = np.array([l["base"] for l in leaves], float)
    R = np.array([l["diameter"] / 2 for l in leaves])
    PL = np.array([l["petiole"] for l in leaves])
    for _ in range(rounds):
        moved = False
        for i in range(len(A)):
            for j in range(i + 1, len(A)):
                d = A[j] - A[i]
                dist = np.linalg.norm(d) + 1e-9
                need = (R[i] + R[j]) * 0.62
                if dist < need:
                    push = (need - dist) * 0.5
                    dirv = d / dist
                    dirv[2] *= 0.4  # mostly sideways; vertical layering keeps some overlap
                    A[i] -= dirv * push
                    A[j] += dirv * push
                    moved = True
        for i in range(len(A)):  # keep petiole length and stay out of pot/soil
            v = A[i] - B[i]
            n = np.linalg.norm(v) + 1e-9
            if n > PL[i] * 1.05:
                A[i] = B[i] + v / n * PL[i]
            A[i], _ = pot.collide(A[i], 0.3 + R[i] * 0.2)
        if not moved:
            break
    for l, a in zip(leaves, A):
        l["attach"] = a.tolist()


if __name__ == "__main__":
    import sys
    P = load(sys.argv[1] if len(sys.argv) > 1 else "nasturtium")
    for st, cfg in P["stages"].items():
        pl = grow(P, cfg["day"])
        zs = [p[2] for s in pl["shoots"] for p in s["points"]]
        print(st, "shoots", len(pl["shoots"]), "leaves", len(pl["leaves"]), "flowers",
              sum(f["state"] == "open" for f in pl["flowers"]), "/", len(pl["flowers"]),
              "apexes", len(pl["apexes"]), "min z %.1f" % min(zs), "max z %.1f" % max(zs))
