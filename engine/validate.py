"""Component 9: validation. Rules first, then image checks; the review sheet goes to a person
only after these pass.

Structure rules (from the plant graph):
  - every shoot ends in exactly one apex (a valid tip), never a bare branch end
  - every leaf and flower sits on a node of a shoot
  - nothing passes through the soil, pot or ground
  - leaf and petiole sizes stay inside the schema's measured ranges
  - a later stage contains every shoot and node of an earlier one (stages are one plant)
  - trailing habits actually trail: at maturity some stem hangs below the rim outside the pot
Image rules (from the styled image and passes):
  - the subject is framed: not clipped at the sides or top, and fills a sensible share
  - no solid blob: most foliage pixels lie near a part edge, so parts read separately
  - detail survives: leaves carry visible internal contrast (veins, light)
"""
import math

import numpy as np

from grow import setting_for


def check_structure(P, plants):
    """plants: {stage: plant graph}, in stage order."""
    out = []
    setting = next(iter(plants.values())).get("setting", "pot")
    pot = setting_for(P, setting)
    L = P["leaf"]
    for stage, pl in plants.items():
        shoot_ids = [s["id"] for s in pl["shoots"]]
        apex_ids = [a["shoot"] for a in pl["apexes"]]
        missing = sorted(set(shoot_ids) - set(apex_ids))
        dup = sorted({i for i in apex_ids if apex_ids.count(i) > 1})
        out.append((stage, "every shoot ends in one apex", not missing and not dup, f"missing {missing} duplicate {dup}"))
        nodes = {s["id"]: np.array(s["points"]) for s in pl["shoots"]}
        bad = 0
        for item in pl["leaves"] + pl["flowers"]:
            pts = nodes.get(item["shoot"])
            if pts is None or np.min(np.linalg.norm(pts - np.array(item["base"]), axis=1)) > 0.05:
                bad += 1
        out.append((stage, "leaves and flowers sit on nodes", bad == 0, f"{bad} detached"))
        worst = 0.0
        for s in pl["shoots"]:
            for p in s["points"]:
                q, _ = pot.collide(np.array(p), 0.0)
                worst = max(worst, float(np.linalg.norm(q - np.array(p))))
        out.append((stage, "no stem passes through soil, pot or ground", worst < 0.2, f"worst penetration {worst:.2f} cm"))
        if pl.get("dead"):
            green = sum(1 for l in pl["leaves"] if l["senescence"] < 1) + sum(1 for f in pl["flowers"] if f["state"] in ("bud", "open"))
            out.append((stage, "a dead plant has no green leaves or flowers", green == 0, f"{green} still alive"))
        checks = L.get("size_checks", [["diameter", "blade_diameter"], ["petiole", "petiole_length"]])
        ok, parts = True, []
        for key, rng_key in checks:
            m = max([l[key] for l in pl["leaves"]] or [0])
            ok &= m <= L[rng_key][1] * 1.15
            parts.append(f"{key} {m:.1f} cm (max {L[rng_key][1]})")
        out.append((stage, "leaf part sizes within measured ranges", ok, ", ".join(parts)))
    stages = [s for s in plants if not plants[s].get("dead") and plants[s]["seed"] == next(iter(plants.values()))["seed"]]
    for a, b in zip(stages, stages[1:]):
        # annual shoots (a tree's leafy twigs) are renewed each year, so only lasting shoots must persist
        A = {s["id"]: len(s["points"]) for s in plants[a]["shoots"] if not s.get("annual")}
        B = {s["id"]: len(s["points"]) for s in plants[b]["shoots"] if not s.get("annual")}
        lost = [i for i in A if i not in B or B[i] < A[i]]
        out.append((f"{a}->{b}", "later stage contains the earlier plant", not lost, f"lost shoots/nodes {lost}"))
    if P["habit"]["type"] != "trailing":
        import importlib
        mod = importlib.import_module(f"habits.{P['habit']['type']}")
        if hasattr(mod, "checks"):
            out += mod.checks(P, plants)
    elif "mature" in plants and setting == "ground":
        flat = sum(1 for s in plants["mature"]["shoots"] for p in s["points"] if p[2] < 1.5 and math.hypot(p[0], p[1]) > 15)
        out.append(("mature", "trailing stems run along the ground", flat > 0, f"{flat} stem points lying on the ground"))
    elif "mature" in plants:
        R, H = pot.R, pot.H
        hang = sum(1 for s in plants["mature"]["shoots"] for p in s["points"]
                   if math.hypot(p[0], p[1]) > R + 0.5 and p[2] < H - 2)
        out.append(("mature", "trailing stems hang below the rim", hang > 0, f"{hang} stem points below the rim"))
    return out


def check_image(stage, img, passes, card=None, check_fill=True):
    out = []
    al = passes["alpha"] > 0.5
    h, w = al.shape
    border = np.concatenate([al[:3].ravel(), al[:, :3].ravel(), al[:, -3:].ravel()])
    out.append((stage, "subject not clipped at top or sides", border.mean() < 0.002, f"{border.mean() * 100:.2f}% of border covered"))
    ys, xs = np.nonzero(al)
    if len(xs) and check_fill:
        span = (xs.max() - xs.min()) / w
        out.append((stage, "subject fills the frame sensibly", 0.08 < span < 0.97, f"width {span * 100:.0f}% of frame"))
    from style import edges
    e = edges(passes)
    foliage = al & np.isin(np.round(passes["mat"]).astype(int), [1])
    if foliage.sum() > 500:
        # distance-to-edge proxy: dilate edges by 7 px and count foliage covered
        d = e.copy()
        for _ in range(7):
            d = d | np.roll(d, 1, 0) | np.roll(d, -1, 0) | np.roll(d, 1, 1) | np.roll(d, -1, 1)
        near = (d & foliage).sum() / foliage.sum()
        out.append((stage, "no solid foliage blob (parts read separately)", near > 0.35, f"{near * 100:.0f}% of leaf pixels near an edge"))
        lum = img[..., 0] * .2126 + img[..., 1] * .7152 + img[..., 2] * .0722
        inner = foliage & ~e
        contrast = float(np.std(lum[inner])) if inner.sum() else 0
        out.append((stage, "leaves carry visible detail and light", contrast > 0.035, f"leaf luminance spread {contrast:.3f}"))
    return out


def report(rows):
    lines = []
    ok = True
    for stage, rule, passed, detail in rows:
        ok &= bool(passed)
        lines.append(f"{'PASS' if passed else 'FAIL'}  {stage:<16} {rule} ({detail})")
    return ok, "\n".join(lines)
