#!/usr/bin/env python3
"""B0 of the plan to use Blender's own tools (11 Dec 2026): the approved engine art, kept as the reference
that every later stage (B1 to B6) is compared with, so a change to how the art is made can't quietly change
how it looks.

  python3 tools/art_reference.py record     write engine/reference.json from the art committed now
  python3 tools/art_reference.py compare    compare the art in the folder with the reference:
                                            images by pixels (against the reference commit's copy),
                                            game models by triangles, and every index.json's checks

The reference covers art/plants/*/: images (.webp, .png), game models (.glb) and index.json files.
compare exits 1 when an image differs in more than 0.5% of its pixels, a model's triangles grow by
more than 5%, a file is missing, or a target's checks no longer pass. Needs Pillow (with WebP).
"""
import hashlib, json, pathlib, struct, subprocess, sys, io

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = ROOT / "art" / "plants"
REF = ROOT / "engine" / "reference.json"
PIXEL_LIMIT = 0.005     # share of pixels that may differ
CHANNEL_STEP = 8        # a pixel differs when any channel moves by more than this (0-255)
TRI_GROWTH = 0.05       # game models may grow this much


def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


def glb_stats(b):
    """Triangles, vertices and materials of a binary glTF, read from its JSON chunk."""
    length = struct.unpack_from("<I", b, 12)[0]
    gltf = json.loads(b[20:20 + length])
    acc = gltf.get("accessors", [])
    tris = verts = 0
    for mesh in gltf.get("meshes", []):
        for p in mesh.get("primitives", []):
            if p.get("mode", 4) != 4:
                continue
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            else:
                tris += acc[p["attributes"]["POSITION"]]["count"] // 3
            verts += acc[p["attributes"]["POSITION"]]["count"]
    return {"triangles": tris, "vertices": verts, "materials": len(gltf.get("materials", []))}


def scan():
    from PIL import Image
    out = {}
    for f in sorted(ART.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(ROOT).as_posix()
        b = f.read_bytes()
        if f.suffix in (".webp", ".png"):
            im = Image.open(io.BytesIO(b))
            out[rel] = {"kind": "image", "sha": sha(b), "size": list(im.size)}
        elif f.suffix == ".glb":
            out[rel] = {"kind": "model", "sha": sha(b), **glb_stats(b)}
        elif f.name == "index.json":
            j = json.loads(b)
            out[rel] = {"kind": "index", "sha": sha(b), "checks_passed": j.get("checks_passed"),
                        "engine": j.get("engine"), "blender": j.get("blender")}
    return out


def record():
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    files = scan()
    REF.write_text(json.dumps({"commit": commit, "note": "B0 reference: the approved engine art (tools/art_reference.py)",
                               "files": files}, indent=1) + "\n")
    kinds = {}
    for v in files.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    tris = sum(v.get("triangles", 0) for v in files.values())
    print(f"recorded {len(files)} files at {commit[:10]}: {kinds}; {tris:,} game-model triangles in all")


def pixels_differ(old_bytes, new_bytes):
    from PIL import Image, ImageChops
    a = Image.open(io.BytesIO(old_bytes)).convert("RGBA")
    b = Image.open(io.BytesIO(new_bytes)).convert("RGBA")
    if a.size != b.size:
        return 1.0
    d = ImageChops.difference(a, b).point(lambda v: 255 if v > CHANNEL_STEP else 0)
    r, g, bl, al = d.split()
    m = ImageChops.lighter(ImageChops.lighter(r, g), ImageChops.lighter(bl, al))
    return 1.0 - m.histogram()[0] / (a.size[0] * a.size[1])


def compare():
    ref = json.loads(REF.read_text())
    now = scan()
    bad = []
    same = changed = 0
    for rel, r in ref["files"].items():
        n = now.get(rel)
        if n is None:
            bad.append(f"missing: {rel}")
            continue
        if n["sha"] == r["sha"]:
            same += 1
            continue
        changed += 1
        if r["kind"] == "image":
            old = subprocess.run(["git", "show", f"{ref['commit']}:{rel}"], cwd=ROOT, capture_output=True).stdout
            share = pixels_differ(old, (ROOT / rel).read_bytes()) if old else 1.0
            line = f"image {rel}: {share:.2%} of pixels differ"
            (bad if share > PIXEL_LIMIT else []).append(line)
            print(line)
        elif r["kind"] == "model":
            g = n["triangles"] / max(r["triangles"], 1) - 1
            line = f"model {rel}: triangles {r['triangles']:,} -> {n['triangles']:,} ({g:+.1%})"
            (bad if g > TRI_GROWTH else []).append(line)
            print(line)
        elif r["kind"] == "index" and r.get("checks_passed") and not n.get("checks_passed"):
            bad.append(f"checks no longer pass: {rel}")
    new = [k for k in now if k not in ref["files"]]
    print(f"{same} unchanged, {changed} changed, {len(new)} new since the reference ({ref['commit'][:10]})")
    for line in bad:
        print("FAIL", line)
    return not bad


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "record":
        record()
    elif what == "compare":
        sys.exit(0 if compare() else 1)
    else:
        print(__doc__)
        sys.exit(2)
