"""Component 10: batch runner and export.

  python3.11 engine/run.py nasturtium                    every export target in the schema
  python3.11 engine/run.py nasturtium --target euclid    one target
  python3.11 engine/run.py nasturtium cosmos --target library --samples 24

Needs Blender as a Python module (Python 3.11): pip install bpy==5.0.1 OpenEXR numpy pillow

Each subject's schema lists its export targets under "exports". A target says where the
plant grows (pot or open ground), which stages and how many variants, which styles, the
background, and the sizes. For each target the runner:
  1. grows every stage and variant (same seed per variant, so stages are one plant),
  2. fits ONE camera frame to all of them (constant scale across stages),
  3. renders passes in Blender (cached by a hash of schema, stage, settings and code),
  4. applies the styles, runs the checks, and
  5. saves the finished images to the target's committed folder, with index.json.

Each stage's first variant is also saved as a 3D model, art/plants/<id>/gltf/<stage>.glb (glTF binary,
metres, y up), for game engines such as Godot (set "gltf": false on a target to skip it).

Working files (EXR passes, graphs, sheets, cards) go to engine/out/ (git-ignored).
The committed folder holds only finished images and their index.

Euclid target: images are drawn at the game's sprite scale (euclid game/halls.js: PBIG=384,
plant box width <= 1.3 x height as in PLANTS.drawFit), at 2x and 1x. Every stage shares
one canvas size and one anchor (the point where the plant stands), so the game blits an
image with its anchor on the plant's spot, scaled by s / box_px.
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import grow  # noqa: E402
import style  # noqa: E402
import validate  # noqa: E402

CODE = ["grow.py", "scene.py", "style.py"]


def code_hash(habit=None):
    h = hashlib.sha256()
    files = list(CODE) + ([f"habits/{habit}.py"] if habit and habit != "trailing" else [])
    for f in files:
        h.update((HERE / f).read_bytes())
    return h.hexdigest()[:10]


def camera_axes(cam):
    el, az = math.radians(cam["elevation_degrees"]), math.radians(cam["azimuth_degrees"])
    right = np.array([math.cos(az), math.sin(az), 0.0])
    up = np.array([-math.sin(az) * math.sin(el), math.cos(az) * math.sin(el), math.cos(el)])
    return right, up


def plant_points(P, pl):
    pts = []
    if pl.get("setting", "pot") == "pot":
        pot = P["presentation"]["pot"]
        for a in np.linspace(0, 2 * math.pi, 24):
            for z in (0, pot["height"]):
                pts.append([pot["rim_radius"] * math.cos(a), pot["rim_radius"] * math.sin(a), z])
    else:
        pts.append([0, 0, 0])
    for s in pl["shoots"]:
        pts += s["points"]
    for l in pl["leaves"]:
        if "extent" in l:  # habits that know their leaves' outer points list them
            pts += l["extent"]
            continue
        c = np.array(l["attach"])
        r = l["diameter"] / 2
        pts += [c + d * r for d in (np.eye(3)[0], -np.eye(3)[0], np.eye(3)[1], -np.eye(3)[1], np.eye(3)[2])]
    pts += [f["head"] for f in pl["flowers"]]
    pts += [np.array(f["head"]) + np.array(f["axis"]) * f.get("pod_len", 0) for f in pl["flowers"] if "axis" in f]
    pts += pl.get("bounds_points", [])
    return np.array(pts, float)


def bounds(P, pl):
    right, up = camera_axes(P["presentation"]["camera"])
    pts = plant_points(P, pl)
    u, v = pts @ right, pts @ up
    return u.min(), u.max(), v.min(), v.max()


def plan_frame(P, exp, plants, margin=0.04):
    """One camera for every stage and variant of a target; returns camera overrides and size."""
    cam = P["presentation"]["camera"]
    right, up = camera_axes(cam)
    b = np.array([bounds(P, pl) for pl in plants.values()])
    u0, u1, v0, v1 = b[:, 0].min(), b[:, 1].max(), b[:, 2].min(), b[:, 3].max()
    w, h = (u1 - u0) * (1 + 2 * margin), (v1 - v0) * (1 + 2 * margin)
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    target = right * cu + up * cv
    if exp.get("box_px"):
        # game scale: the mature plant fits the game's sprite box (height box_px, width <= ratio x height)
        S0 = exp["box_px"] * max(exp.get("scales", [1]))
        mats = [bounds(P, pl) for (st, _), pl in plants.items() if st == "mature"] or list(b)
        mw = max(m[1] - m[0] for m in mats)
        mh = max(m[3] for m in mats)  # height above the ground point (0, 0, 0), which projects to v = 0
        ppc = min(S0 / mh, S0 * exp.get("max_width_ratio", 1.3) / mw)
        res_x, res_y = int(math.ceil(w * ppc)), int(math.ceil(h * ppc))
    else:
        aspect = exp.get("aspect", 1.0)
        res_y = exp.get("res", 900)
        res_x = int(round(res_y * aspect))
        ppc = min(res_x / w, res_y / h)
    res_x += res_x % 2
    res_y += res_y % 2
    ortho = max(res_x, res_y) / ppc
    overrides = {"target": target.tolist(), "frame_cm": ortho, "aspect": res_x / res_y}
    anchor = (res_x / 2 + (0 - cu) * ppc, res_y / 2 - (0 - cv) * ppc)  # where the ground point (0,0,0) lands
    return overrides, res_x, res_y, ppc, anchor


def run(subject, targets=None, samples=40, seed=7, card=256):
    import scene  # imports bpy; kept here so the other components run without Blender
    P0 = grow.load(subject)
    ok_all = True
    for tname, exp in P0["exports"].items():
        if targets and tname not in targets:
            continue
        P = json.loads(json.dumps(P0))
        out = HERE / "out" / subject / tname
        for d in ("passes", "graph", "cards"):
            (out / d).mkdir(parents=True, exist_ok=True)
        folder = REPO / exp["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        plants = {}
        for st in exp["stages"]:
            cfg = P["stages"][st]
            for v in range(exp.get("variants", {}).get(st, 1)):
                plants[(st, v)] = grow.grow(P, cfg["day"], seed + v, exp["setting"], cfg.get("dead", False))
        cam_over, res_x, res_y, ppc, anchor = plan_frame(P, exp, plants)
        P["presentation"]["camera"].update(cam_over)
        ch = code_hash(P["habit"]["type"])
        manifest = {"subject": subject, "target": tname, "schema": f"engine/subjects/plants/{subject}.json", "seed": seed,
                    "engine": ch, "setting": exp["setting"], "size": [res_x, res_y], "px_per_cm": ppc,
                    "anchor": anchor, "images": {}}
        imgs, rows = {}, []
        for (st, v), pl in plants.items():
            name = st if exp.get("variants", {}).get(st, 1) == 1 else f"{st}-v{v + 1}"
            (out / "graph" / f"{name}.json").write_text(json.dumps(pl))
            key = hashlib.sha256(json.dumps([P, st, v, res_x, res_y, samples, seed, ch, exp["setting"]], sort_keys=True).encode()).hexdigest()[:12]
            exr, meta = out / "passes" / f"{name}.exr", out / "passes" / f"{name}.key"
            t = time.time()
            glb = None
            if v == 0 and exp.get("gltf", True):  # one 3D model per stage, for Godot's 3D view
                (REPO / "art" / "plants" / subject / "gltf").mkdir(parents=True, exist_ok=True)
                glb = REPO / "art" / "plants" / subject / "gltf" / f"{st}.glb"
            if not (exr.exists() and meta.exists() and meta.read_text() == key):
                scene.build_and_render(P, pl, exr, res=res_y, samples=samples, seed=seed + v, glb=glb)
                meta.write_text(key)
            elif glb and not glb.exists():
                scene.build_and_export(P, pl, glb, seed=seed + v)
            secs = round(time.time() - t, 1)
            passes = style.read_passes(exr)
            for sty in exp["styles"]:
                img = style.render_style(passes, sty, exp.get("background", "paper"), px_per_cm=ppc)
                imgs[(name, sty)] = img
                style.save(img, out / f"{name}-{sty}.png")
                style.save(img, out / "cards" / f"{name}-{sty}.png", size=card)
                if sty == "plate" and v == 0:
                    # every target keeps one scale for all stages (so growth can be compared), so only the
                    # full-grown plant must fill the frame; a tree's first-year cutting is meant to be small
                    fill = st == "mature"
                    rows += validate.check_image(name, img, passes, check_fill=fill)
                files = export_files(img, exp, folder, name, sty)
                manifest["images"][f"{name}-{sty}" if len(exp["styles"]) > 1 else name] = {
                    "stage": st, "variant": v + 1, "style": sty, "day": P["stages"][st]["day"], "render_seconds": secs,
                    "leaves": len(pl["leaves"]), "flowers": sum(f["state"] == "open" for f in pl["flowers"]), "files": files}
        by_seed = {}
        for (st, v), pl in plants.items():
            by_seed.setdefault(v, {})[st] = pl
        rows = validate.check_structure(P, by_seed[0]) + rows
        ok, text = validate.report(rows)
        ok_all &= ok
        (out / "checks.txt").write_text(text + "\n")
        manifest["checks_passed"] = ok
        import bpy
        manifest["blender"] = bpy.app.version_string
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
        index = {k: manifest[k] for k in ("subject", "target", "schema", "engine", "blender", "setting", "checks_passed")}
        if exp.get("box_px"):
            top = max(exp["scales"])
            index["box_px"] = exp["box_px"]
            index["scales"] = {f"{s}x": {"size": [round(res_x * s / top), round(res_y * s / top)],
                                         "anchor": [round(anchor[0] * s / top, 1), round(anchor[1] * s / top, 1)],
                                         "px_per_cm": round(ppc * s / top, 3)} for s in exp["scales"]}
            index["use"] = ("Draw an image with its anchor on the plant's standing point. A plant shown with "
                            f"on-screen box height s is drawn at s/{exp['box_px']} of the 1x image size.")
        index["images"] = {k: {kk: vv for kk, vv in m.items() if kk != "render_seconds"} for k, m in manifest["images"].items()}
        (folder / "index.json").write_text(json.dumps(index, indent=2) + "\n")
        contact_sheet(P, exp, imgs, out / "sheet.png")
        print(text)
        print(("ALL CHECKS PASSED" if ok else "CHECKS FAILED") + f" - {tname}: {folder}")
    return ok_all


def export_files(img, exp, folder, name, sty):
    files = []
    ext = exp.get("format", "webp")
    suffix = "" if len(exp["styles"]) == 1 else f"-{sty}"
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    scales = exp.get("scales") or [None]
    top = max(s for s in scales if s) if exp.get("scales") else None
    for s in scales:
        im = pil
        fn = f"{name}{suffix}.{ext}" if s is None else f"{name}{suffix}@{s}x.{ext}"
        if s is not None and s != top:
            w, h = pil.size
            im = pil.resize((round(w * s / top), round(h * s / top)), Image.LANCZOS)
        if ext == "webp":
            im.save(folder / fn, quality=90, method=6)
        else:
            im.save(folder / fn, optimize=True)
        files.append(fn)
    return files


def contact_sheet(P, exp, imgs, path, cell=360):
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    names = list(dict.fromkeys(n for n, _ in imgs))
    styles = exp["styles"]
    first = next(iter(imgs.values()))
    aspect = first.shape[1] / first.shape[0]
    cw = int(cell * aspect)
    cols = min(len(names), 4)
    rows = math.ceil(len(names) / cols) * len(styles)
    sheet = Image.new("RGB", (cw * cols, (cell + 26) * rows + 34), (246, 243, 232))
    d = ImageDraw.Draw(sheet)
    d.text((8, 8), f"{P['name']} ({P['scientific_name']}) - {exp['setting']}", fill=(60, 60, 45), font=font)
    r = 0
    for sty in styles:
        for i, n in enumerate(names):
            im = imgs[(n, sty)]
            if im.shape[2] == 4:  # show transparent images on a checker so the alpha is visible
                chk = ((np.indices(im.shape[:2]).sum(0) // 16) % 2)[..., None] * 0.06 + 0.9
                im = im[..., :3] * im[..., 3:] + chk * (1 - im[..., 3:])
            pil = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).resize((cw, cell), Image.LANCZOS)
            x, y = (i % cols) * cw, 34 + (r + i // cols) * (cell + 26)
            sheet.paste(pil, (x, y + 22))
            d.text((x + 6, y + 3), f"{n} - {sty}", fill=(60, 60, 45), font=font)
        r += math.ceil(len(names) / cols)
    sheet.save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("subjects", nargs="+")
    ap.add_argument("--target", nargs="*")
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    ok = all(run(s, a.target, a.samples, a.seed) for s in a.subjects)
    sys.exit(0 if ok else 1)
