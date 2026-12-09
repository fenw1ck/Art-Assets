"""Scene layer: several subjects grown and rendered together.

  python3.11 engine/compose.py willow_garden

A scene file (engine/scenes/<id>.json) lists subjects with a stage, a seed and a place, or a
ring of copies around the centre. Subjects that are solid (a tree's trunk with its root flare)
become obstacles for everything planted after them: growth physics pushes stems out of them
and colonies do not start inside them. Everything shares one camera and one light, so the
render is one picture. Finished images go to art/scenes/<id>/ with an index.json.
"""
import argparse
import copy
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402

import grow  # noqa: E402
import run  # noqa: E402
import style  # noqa: E402


class Env:
    """Open ground plus solid obstacles, seen from a subject planted at `origin`."""
    kind = "ground"
    R = Ri = H = Rb = 0.0
    soil = 0.0

    def __init__(self, obstacles, origin):
        self.obs = obstacles
        self.o = np.array([origin[0], origin[1], 0.0])

    def collide(self, p, clearance):
        w = np.asarray(p, float) + self.o
        touched = False
        if w[2] < clearance:
            w[2], touched = clearance, True
        for ob in self.obs:
            if w[2] > ob["top"]:
                continue
            rr = ob["radius"](w[2]) + clearance
            dx, dy = w[0] - ob["x"], w[1] - ob["y"]
            d = math.hypot(dx, dy)
            if d < rr:
                s = rr / max(d, 1e-6)
                w[0], w[1] = ob["x"] + dx * s, ob["y"] + dy * s
                touched = True
        return w - self.o, touched

    def inside(self, p, margin=0.0):
        w = np.asarray(p, float) + self.o
        for ob in self.obs:
            if w[2] <= ob["top"] and math.hypot(w[0] - ob["x"], w[1] - ob["y"]) < ob["radius"](w[2]) + margin:
                return True
        return False


def deep_update(d, u):
    for k, v in u.items():
        if isinstance(v, dict) and isinstance(d.get(k), dict):
            deep_update(d[k], v)
        else:
            d[k] = v
    return d


def expand(S):
    """Scene entries -> list of (subject, stage, seed, [x, y], overrides)."""
    out = []
    for e in S["subjects"]:
        if "ring" in e:
            r = e["ring"]
            rng = random.Random(r["seed"])
            a0 = rng.uniform(0, 2 * math.pi)
            for k in range(r["count"]):
                a = a0 + 2 * math.pi * k / r["count"] + rng.uniform(-.25, .25)
                rad = rng.uniform(*r["radius"])
                out.append((r["subject"], r["stage"], r["seed"] + k, [rad * math.cos(a), rad * math.sin(a)], r.get("overrides", {})))
        else:
            out.append((e["subject"], e["stage"], e.get("seed", 7), e.get("at", [0, 0]), e.get("overrides", {})))
    return out


def compose(scene_id, samples=None, res=None):
    import scene
    S = json.loads((HERE / "scenes" / f"{scene_id}.json").read_text())
    items, obstacles = [], []
    for subj, stage, seed, at, ov in expand(S):
        P = deep_update(copy.deepcopy(grow.load(subj)), ov)
        cfg = P["stages"][stage]
        env = Env(obstacles, at)
        pl = grow.grow(P, cfg["day"], seed, "ground", cfg.get("dead", False), env=env)
        if P["habit"]["type"] == "tree":  # a trunk is solid for everything planted after it
            import habits.tree as tree
            for ob in tree.obstacles(pl):
                ob = dict(ob, x=ob["x"] + at[0], y=ob["y"] + at[1])
                obstacles.append(ob)
        items.append((P, pl, at, subj, stage, seed))
    # checks: nothing grows inside a solid
    rows = []
    worst = 0
    for P, pl, at, subj, stage, seed in items:
        if P["habit"]["type"] == "tree":
            continue
        env = Env(obstacles, at)
        bad = sum(1 for s in pl["shoots"] for p in s["points"] if env.inside(p, -0.3))
        worst += bad
    rows.append(("scene", "no stem grows inside a trunk", worst == 0, f"{worst} stem points inside"))
    # one camera for the whole scene
    cam = dict(S["camera"])
    right, up = run.camera_axes(cam)
    pts = np.vstack([run.plant_points(P, pl) + np.array([at[0], at[1], 0.0]) for P, pl, at, *_ in items])
    u, v = pts @ right, pts @ up
    m = 0.03
    w, h = (u.max() - u.min()) * (1 + 2 * m), (v.max() - v.min()) * (1 + 2 * m)
    res_y = res or S["res"]
    res_x = int(round(res_y * cam["aspect"]))
    ppc = min(res_x / w, res_y / h)
    cu, cv = (u.min() + u.max()) / 2, (v.min() + v.max()) / 2
    cam.update({"target": (right * cu + up * cv).tolist(), "frame_cm": max(res_x, res_y) / ppc})
    Pcam = {"presentation": {"camera": cam, "light": S["light"]}}
    out = HERE / "out" / "scenes" / scene_id
    out.mkdir(parents=True, exist_ok=True)
    scene.setup(res_y, cam["aspect"], samples or S["samples"])
    for k, (P, pl, at, subj, stage, seed) in enumerate(items):
        scene.build_subject(P, pl, random.Random(seed * 101 + k), offset=(at[0], at[1], 0.0), index_offset=(k + 1) * 100000)
    exr = out / "scene.exr"
    scene._camera_light_render(Pcam, exr)
    passes = style.read_passes(exr)
    folder = REPO / "art" / "scenes" / scene_id
    folder.mkdir(parents=True, exist_ok=True)
    files = {}
    for sty, bg in (("plate", "paper"), ("plate", "transparent")):
        img = style.render_style(passes, sty, bg)
        name = f"{sty}{'' if bg == 'paper' else '-transparent'}"
        style.save(img, out / f"{name}.png")
        style.save(img, folder / f"{name}.webp")
        files[name] = f"{name}.webp"
    rows += validate_image(passes)
    import validate
    ok, text = validate.report(rows)
    (out / "checks.txt").write_text(text + "\n")
    index = {"scene": scene_id, "title": S["title"], "checks_passed": ok, "size": [res_x, res_y], "px_per_cm": round(ppc, 4),
             "ground_origin_px": [round(res_x / 2 - cu * ppc, 1), round(res_y / 2 + cv * ppc, 1)],
             "subjects": [{"subject": subj, "stage": stage, "seed": seed, "at_cm": [round(at[0], 1), round(at[1], 1)]}
                          for P, pl, at, subj, stage, seed in items],
             "files": files}
    (folder / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    print(text)
    print(("ALL CHECKS PASSED" if ok else "CHECKS FAILED") + f" - scene {scene_id}: {folder}")
    return ok


def validate_image(passes):
    al = passes["alpha"] > 0.5
    border = np.concatenate([al[:3].ravel(), al[:, :3].ravel(), al[:, -3:].ravel()])
    return [("scene", "nothing clipped at the frame edge", border.mean() < 0.002, f"{border.mean() * 100:.2f}% of border covered")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scene")
    ap.add_argument("--samples", type=int)
    ap.add_argument("--res", type=int)
    a = ap.parse_args()
    sys.exit(0 if compose(a.scene, a.samples, a.res) else 1)
