"""Component 10: batch runner and export.

  python engine/run.py nasturtium                       all stages, plate + shadow styles
  python engine/run.py nasturtium --stages mature --styles plate --res 1024 --samples 48
  python engine/run.py nasturtium cosmos sweet_pea      several subjects in one run

Needs Blender as a Python module (Python 3.11): pip install bpy==5.0.1 OpenEXR numpy pillow
Writes engine/out/<subject>/: <stage>-<style>.png (full size), cards/<stage>-<style>.png
(256 px), passes/<stage>.exr, graph/<stage>.json, sheet.png, checks.txt, manifest.json.
Renders are cached by a hash of the schema, stage, render settings and engine code, so a
re-run only redoes what changed.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import grow  # noqa: E402
import style  # noqa: E402
import validate  # noqa: E402

CODE = ["grow.py", "scene.py", "style.py"]


def code_hash():
    h = hashlib.sha256()
    for f in CODE:
        h.update((HERE / f).read_bytes())
    return h.hexdigest()[:10]


def run(subject, stages=None, styles=("plate", "shadow"), res=1024, samples=40, seed=7, card=256):
    import scene  # imports bpy; kept here so the other components run without Blender
    P = grow.load(subject)
    out = HERE / "out" / subject
    for d in ("passes", "graph", "cards"):
        (out / d).mkdir(parents=True, exist_ok=True)
    stages = stages or list(P["stages"])
    ch = code_hash()
    manifest = {"subject": subject, "schema": f"engine/subjects/plants/{subject}.json", "seed": seed, "engine": ch,
                "blender": None, "stages": {}, "styles": list(styles)}
    plants, imgs, rows = {}, {}, []
    if P["presentation"]["camera"].get("auto_frame"):
        frame_all(P, [grow.grow(P, P["stages"][s]["day"], seed) for s in P["stages"]])
        manifest["frame"] = {k: P["presentation"]["camera"][k] for k in ("frame_cm", "target")}
    for st in stages:
        day = P["stages"][st]["day"]
        key = hashlib.sha256(json.dumps([P, st, res, samples, seed, ch], sort_keys=True).encode()).hexdigest()[:12]
        exr = out / "passes" / f"{st}.exr"
        meta = out / "passes" / f"{st}.key"
        pl = grow.grow(P, day, seed)
        plants[st] = pl
        (out / "graph" / f"{st}.json").write_text(json.dumps(pl))
        t = time.time()
        if not (exr.exists() and meta.exists() and meta.read_text() == key):
            info = scene.build_and_render(P, pl, exr, res=res, samples=samples, seed=seed)
            meta.write_text(key)
            rendered = round(time.time() - t, 1)
        else:
            info, rendered = {"cached": True}, 0
        import bpy
        manifest["blender"] = bpy.app.version_string
        passes = style.read_passes(exr)
        manifest["stages"][st] = {"day": day, "render_seconds": rendered, "key": key, "leaves": len(pl["leaves"]),
                                  "flowers": len(pl["flowers"]), "shoots": len(pl["shoots"])}
        for sty in styles:
            img = style.render_style(passes, sty)
            imgs[(st, sty)] = img
            style.save(img, out / f"{st}-{sty}.png")
            style.save(img, out / "cards" / f"{st}-{sty}.png", size=card)
            if sty == "plate":
                rows += validate.check_image(st, img, passes)
    rows = validate.check_structure(P, plants) + rows
    ok, text = validate.report(rows)
    (out / "checks.txt").write_text(text + "\n")
    manifest["checks_passed"] = ok
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    contact_sheet(P, stages, styles, imgs, out / "sheet.png")
    print(text)
    print(("ALL CHECKS PASSED" if ok else "CHECKS FAILED") + f" - {out}")
    return ok


def frame_all(P, plants, margin=1.08):
    """One camera for every stage, fitted to the largest: growth reads at a constant scale."""
    import math
    cam = P["presentation"]["camera"]
    el, az = math.radians(cam["elevation_degrees"]), math.radians(cam["azimuth_degrees"])
    right = np.array([math.cos(az), math.sin(az), 0.0])
    fwd = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    up = np.cross(right, -fwd)
    up = up / np.linalg.norm(up)
    pts = []
    pot = P["presentation"]["pot"]
    for a in np.linspace(0, 2 * math.pi, 24):
        for z in (0, pot["height"]):
            pts.append([pot["rim_radius"] * math.cos(a), pot["rim_radius"] * math.sin(a), z])
    for pl in plants:
        for s in pl["shoots"]:
            pts += s["points"]
        for l in pl["leaves"]:
            c = np.array(l["attach"])
            r = l["diameter"] / 2
            pts += [c + right * r, c - right * r, c + up * r, c - up * r]
        pts += [f["head"] for f in pl["flowers"]]
    pts = np.array(pts, float)
    u, v = pts @ right, pts @ up
    w, h = u.max() - u.min(), v.max() - v.min()
    cu, cv = (u.max() + u.min()) / 2, (v.max() + v.min()) / 2
    centre = right * cu + up * cv
    # place the target on the ground-plane line through the centre so the camera geometry stays simple
    cam["target"] = (centre).tolist()
    aspect = cam.get("aspect", 1.0)
    cam["frame_cm"] = float(max(w, h * aspect) * margin)  # ortho scale spans the wider image side


def contact_sheet(P, stages, styles, imgs, path, cell=420):
    aspect = P["presentation"]["camera"].get("aspect", 1.0)
    cw = int(cell * aspect)
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    W, Hh = cw * len(stages), (cell + 30) * len(styles) + 40
    sheet = Image.new("RGB", (W, Hh), (246, 243, 232))
    d = ImageDraw.Draw(sheet)
    d.text((10, 10), f"{P['name']} ({P['scientific_name']})", fill=(60, 60, 45), font=font)
    for j, sty in enumerate(styles):
        for i, st in enumerate(stages):
            im = Image.fromarray((np.clip(imgs[(st, sty)], 0, 1) * 255).astype(np.uint8)).resize((cw, cell), Image.LANCZOS)
            y = 40 + j * (cell + 30)
            sheet.paste(im, (i * cw, y + 26))
            d.text((i * cw + 8, y + 4), f"{st} (day {P['stages'][st]['day']}) - {sty}", fill=(60, 60, 45), font=font)
    sheet.save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("subjects", nargs="+")
    ap.add_argument("--stages", nargs="*")
    ap.add_argument("--styles", nargs="*", default=["plate", "shadow"])
    ap.add_argument("--res", type=int, default=1024)
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    ok = all(run(s, a.stages, a.styles, a.res, a.samples, a.seed) for s in a.subjects)
    sys.exit(0 if ok else 1)
