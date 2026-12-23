"""Birds on one skeleton (23 Dec 2026, Balance's S Arctic: the gentoo penguin, the wandering albatross and the
brown skua; the owner's art plan: each finished asset joins its zone in the game). Built the owner's way
(blockout.py): blended metaballs for one side and the centre line, cut at the centre line and mirrored,
coloured by region in vertex colours. Two postures: upright (penguins) and level (flying birds); two poses
for flying birds: standing with the wings folded along the body, and gliding with them spread. Each
animal's measurements are in engine/subjects/animals/<id>.json, with sources.

    python3.11 engine/animals/bird.py gentoo_penguin --views    # engine/out/<id>/{stand,glide}.glb + views
"""
import argparse, json, math, os, sys

import bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from blockout import meta_mesh, mirrored, ellipsoid   # noqa: E402
from ungulate import v, material                       # noqa: E402


def skeleton(S, pose):
    """Points (x >= 0), radii (side, up) and edges for the body, head, bill, legs and one wing."""
    P, R, E = {}, {}, []
    W = {}                                 # which points are the wing's (for colour)

    def pt(name, xyz, r, parent=None, wing=False):
        P[name] = tuple(xyz)
        R[name] = r if isinstance(r, tuple) else (r, r)
        if parent:
            E.append((parent, name))
        if wing:
            W[name] = True

    g, d = v(S, "body", "girth"), v(S, "body", "depth")
    hr, bl, br = v(S, "head", "radius"), v(S, "head", "bill_length"), v(S, "head", "bill_radius")
    ll, foot = v(S, "legs", "length"), v(S, "legs", "foot")
    tl = v(S, "tail", "length")
    if S["posture"] == "upright":          # a penguin: the body stands, the flippers hang at its sides
        H = v(S, "body", "height")
        pt("rump", (0, -0.03, ll + d * 0.75), (g * 0.85, d * 0.8))
        pt("belly", (0, 0.0, ll + H * 0.3), (g, d), "rump")
        pt("chest", (0, 0.01, H * 0.57), (g * 0.86, d * 0.86), "belly")
        pt("neck", (0, 0.015, H * 0.76), (g * 0.6, d * 0.62), "chest")
        pt("head", (0, 0.025, H - hr), (hr, hr * 1.05), "neck")
        hc = Vector(P["head"])
        bb = hc + Vector((0, hr * 0.85, -hr * 0.1))
        pt("bill0", bb, (br, br * 1.2), "head")
        pt("bill1", bb + Vector((0, bl, -bl * 0.15)), (br * 0.35, br * 0.4), "bill0")
        pt("tail0", (0, -d * 0.7, ll + d * 0.55), (g * 0.4, d * 0.2), "rump")
        pt("tail1", (0, -d * 0.7 - tl * 0.6, ll * 0.4), (g * 0.25, 0.012), "tail0")
        fl, ch = v(S, "wings", "flipper"), v(S, "wings", "chord")
        sh = Vector((g * 0.95, 0.0, H * 0.62))
        pt("shoulder", sh, (0.014, ch * 0.5), "chest", True)
        pt("wingmid", sh + Vector((g * 0.12, -0.01, -fl * 0.55)), (0.012, ch * 0.5), "shoulder", True)
        pt("wingtip", sh + Vector((g * 0.18, -0.025, -fl)), (0.008, ch * 0.22), "wingmid", True)
        hip = Vector((g * 0.45, 0.0, ll + d * 0.4))
        pt("hip", hip, (0.028, 0.03), "belly")
        pt("ankle", (g * 0.45, 0.02, ll * 0.6), (0.018, 0.02), "hip")
        pt("toe", (g * 0.45, 0.02 + foot, 0.012), (0.03, 0.009), "ankle")
        return P, R, E, W
    # a flying bird, level: the body along y (forward), standing on its legs
    L = v(S, "body", "length")
    nl = v(S, "neck", "length")
    hb = ll + d * 0.85                     # the body's centre height when standing
    pt("rump", (0, -L * 0.26, hb + d * 0.05), (g * 0.72, d * 0.62))
    pt("belly", (0, -L * 0.04, hb), (g, d), "rump")
    pt("chest", (0, L * 0.13, hb + d * 0.12), (g * 0.95, d * 0.9), "belly")
    n0 = Vector((0, L * 0.22, hb + d * 0.35))
    pt("neck0", n0, (g * 0.6, d * 0.55), "chest")
    pt("neck1", n0 + Vector((0, nl * 0.45, nl * 0.85)), (g * 0.5, d * 0.45), "neck0")
    hc = Vector(P["neck1"]) + Vector((0, hr * 0.55, hr * 0.45))
    pt("head", hc, (hr * 0.95, hr), "neck1")
    bb = hc + Vector((0, hr * 0.9, -hr * 0.15))
    pt("bill0", bb, (br, br * 1.25), "head")
    pt("bill1", bb + Vector((0, bl * 0.85, -bl * 0.05)), (br * 0.6, br * 0.75), "bill0")
    pt("bill2", bb + Vector((0, bl, -bl * 0.16)), (br * 0.35, br * 0.5), "bill1")      # the hooked tip
    pt("tail0", (0, -L * 0.36, hb + d * 0.15), (g * 0.5, d * 0.25), "rump")
    pt("tail1", (0, -L * 0.36 - tl, hb + d * 0.1), (g * 0.45, 0.012), "tail0")
    span, ch = v(S, "wings", "span"), v(S, "wings", "chord")
    sh = Vector((g * 0.8, L * 0.12, hb + d * 0.45))
    if pose == "glide":                    # spread, a little swept back, the tips raised a touch
        hs = span / 2
        pt("shoulder", sh, (ch * 0.75, 0.03), "chest", True)
        pt("elbow", (hs * 0.22, L * 0.08, sh.z + hs * 0.02), (ch * 0.55, 0.022), "shoulder", True)
        pt("wrist", (hs * 0.5, L * 0.02, sh.z + hs * 0.05), (ch * 0.5, 0.018), "elbow", True)
        pt("wingtip", (hs, -L * 0.1, sh.z + hs * 0.1), (ch * 0.18, 0.01), "wrist", True)
    else:                                  # folded along the body, the primaries crossing over the tail
        pt("shoulder", sh, (0.03, ch * 0.45), "chest", True)
        pt("wrist", (g * 0.95, -L * 0.05, hb + d * 0.5), (0.025, ch * 0.4), "shoulder", True)
        pt("wingtip", (g * 0.5, -L * 0.5, hb + d * 0.45), (0.012, ch * 0.18), "wrist", True)
    hip = Vector((g * 0.45, -L * 0.04, hb - d * 0.35))
    pt("hip", hip, (0.03, 0.035), "belly")
    pt("knee", (g * 0.5, -L * 0.02, ll * 0.95), (0.02, 0.022), "hip")
    pt("ankle", (g * 0.5, 0.0, ll * 0.15), (0.012, 0.012), "knee")
    pt("toe", (g * 0.5, foot, 0.01), (foot * 0.35, 0.007), "ankle")              # webbed: a flat fan
    return P, R, E, W


def colour_of(S, P, R, W, co, pose):
    C = S["colours"]
    p = Vector(co)
    near = min(P, key=lambda n: (p - Vector(P[n])).length - max(0.0, 0.0))
    for n in ("toe", "ankle", "knee"):
        if n in P and (p - Vector(P[n])).length < 0.05 and co.z < v(S, "legs", "length") + 0.01:
            return C["feet"]
    hr = v(S, "head", "radius")
    for n in ("bill0", "bill1", "bill2"):
        if n in P and (p - Vector(P[n])).length < v(S, "head", "bill_radius") * 1.6:
            return C["bill"]
    hc = Vector(P["head"])
    if (p - hc).length < hr * 1.25:
        if S["posture"] == "upright" and (p - (hc + Vector((0, hr * 0.15, hr * 0.55)))).length < hr * 0.5 and abs(co.x) > hr * 0.25:
            return C["eye_patch"]          # the gentoo's white band over the crown, from eye to eye
        return C["head"]
    if near in W and (p - Vector(P[near])).length < max(R[near]) * 1.4:
        if near == "wingtip" or (pose == "stand" and S["posture"] != "upright" and near == "wrist" and co.y < P["wrist"][1] - 0.02):
            return C["wing_tip"]
        if "flash" in C and near == "wrist" and pose == "glide":     # the skua's white flashes show in flight
            return C["flash"]
        if pose == "glide":
            return C["wing_top"] if co.z >= P[near][2] else C["wing_under"]
        return C["wing_top"] if abs(co.x) >= P[near][0] else C["wing_under"]     # folded: the outside shows
    if S["posture"] == "upright":
        return C["belly"] if co.y > 0.02 and co.z < P["neck"][2] else C["back"]
    return C["belly"] if co.z < P["belly"][2] - v(S, "body", "depth") * 0.2 else C["back"]


def eyes(S, P, ob):
    """Two small dark eyes, seated on the head's sides."""
    me = bpy.data.meshes.new(S["id"] + "_eyes")
    bm = bmesh.new()
    hr = v(S, "head", "radius")
    hc = Vector(P["head"])
    for s in (1, -1):
        c = hc + Vector((s * hr * 0.78, hr * 0.42, hr * 0.22))
        ellipsoid(bm, c, (hr * 0.16, hr * 0.16, hr * 0.16), 0, 8, 6)
    bm.to_mesh(me)
    bm.free()
    e = bpy.data.objects.new(S["id"] + "_eyes", me)
    me.materials.append(material("eye", False, (0.02, 0.02, 0.02)))
    bpy.context.scene.collection.objects.link(e)
    e.parent = ob
    return e


def build(S, pose):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P, R, E, W = skeleton(S, pose)
    size = v(S, "body", "height")
    me = meta_mesh(P, R, E, ratio=S.get("mesh_ratio", 0.12), res=max(0.005, size * 0.012))
    bm = bmesh.new()
    bm.from_mesh(me)
    ob = mirrored(S["id"], me, bm)
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for vt in me.vertices:
        c = colour_of(S, P, R, W, vt.co, pose)
        col.data[vt.index].color = (*c, 1.0)
    me.materials.append(material(S["id"] + "_feathers"))
    eyes(S, P, ob)
    json.dump({"points": {k: list(p) for k, p in P.items()}, "edges": E}, open(os.path.join(S["_out"], "skeleton_%s.json" % pose), "w"), indent=1)
    return ob, P


def views(S, ob, out, pose):
    """The shape check: side, front and top at one true scale, with a 1.75 m person beside it."""
    from PIL import Image
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.device = "CPU"
    w = bpy.data.worlds.new("w")
    w.color = (0.88, 0.9, 0.94)
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(45), math.radians(15), math.radians(35))
    sc.collection.objects.link(sun)
    span = max(v(S, "wings", "span") if pose == "glide" else 0.0, v(S, "body", "length") if "length" in S["body"] else 0.3)
    pm = bpy.data.meshes.new("person")
    bm = bmesh.new()
    px = -(span / 2 + 0.5)                 # beside the bird in every view: to one side and behind
    py = -(span / 2 + 0.5)
    ellipsoid(bm, (px, py, 0.75), (0.18, 0.14, 0.75), 0, 12, 8)
    ellipsoid(bm, (px, py, 1.63), (0.11, 0.11, 0.12), 0, 12, 8)
    bm.to_mesh(pm)
    bm.free()
    person = bpy.data.objects.new("person", pm)
    person.data.materials.append(material("person", False, (0.45, 0.5, 0.6)))
    sc.collection.objects.link(person)
    camd = bpy.data.cameras.new("cam")
    camd.type = "ORTHO"
    cam = bpy.data.objects.new("cam", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    ext = max(3.0, span + 1.6)
    camd.ortho_scale = ext
    sc.render.resolution_x, sc.render.resolution_y = 900, 620
    cz = ext * 620 / 900 / 2 - 0.05        # the ground near the bottom edge
    shots = []
    for name, loc, rot in (("side", (ext + 2, py / 2, cz), (90, 0, 90)), ("front", (px / 2, ext + 2, cz), (90, 0, 180)),
                           ("top", (px / 2, py / 2, ext + 3), (0, 0, 0))):
        cam.location = loc
        cam.rotation_euler = tuple(math.radians(a) for a in rot)
        f = os.path.join(out, "%s_%s.png" % (pose, name))
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        shots.append(f)
    ims = [Image.open(f) for f in shots]
    sheet = Image.new("RGB", (sum(i.width for i in ims), ims[0].height), "white")
    x = 0
    for im in ims:
        sheet.paste(im, (x, 0))
        x += im.width
    sp = os.path.join(out, "%s_sheet.png" % pose)
    sheet.save(sp)
    return sp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--views", action="store_true")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    S["_out"] = out
    res = {"subject": a.subject}
    for pose in (["stand"] if S["posture"] == "upright" else ["stand", "glide"]):
        ob, P = build(S, pose)
        bpy.ops.object.select_all(action="SELECT")
        bpy.context.view_layer.objects.active = ob
        glb = os.path.join(out, pose + ".glb")
        bpy.ops.export_scene.gltf(filepath=os.path.abspath(glb), use_selection=True, export_apply=True, export_vertex_color="ACTIVE")
        dg = bpy.context.evaluated_depsgraph_get()
        res[pose] = {"glb": glb, "triangles": sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons) for o in [ob] + list(ob.children))}
        if a.views:
            res[pose]["sheet"] = views(S, ob, out, pose)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
