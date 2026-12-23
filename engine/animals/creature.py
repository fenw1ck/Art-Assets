"""Any creature from a skeleton written as data (23 Dec 2026: mock-ups of the rest of Balance's S Arctic: the
Weddell seal, krill, a copepod, a springtail, the flightless midge, a longhorn beetle, a diatom). Built the
owner's way (blockout.py): blended metaballs along the skeleton's bones for one side and the centre line,
cut at the centre line and mirrored, each vertex coloured by its nearest point's region. The skeleton lives
in engine/subjects/animals/<id>.json: points {name: {at: [x, y, z] metres (x >= 0, y forward, z up),
r: [side, up], parent, colour}}, and colours {region: [r, g, b]}. Optional "spots": a region that gets
paler spots (the seal's silver mottling).

    python3.11 engine/animals/creature.py weddell_seal --views
"""
import argparse, json, math, os, sys

import bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from blockout import meta_mesh, mirrored, ellipsoid   # noqa: E402
from ungulate import material                          # noqa: E402


def skeleton(S):
    P, R, E, C = {}, {}, [], {}
    for n, d in S["points"].items():
        P[n] = tuple(d["at"])
        R[n] = tuple(d["r"])
        C[n] = d.get("colour", "body")
        if d.get("parent"):
            E.append((d["parent"], n))
    return P, R, E, C


def size_of(P):
    lo = Vector((min(p[i] for p in P.values()) for i in range(3)))
    hi = Vector((max(p[i] for p in P.values()) for i in range(3)))
    return max(hi.y - lo.y, hi.z - lo.z, 2 * hi.x)


def colour_of(S, P, R, C, co):
    p = Vector(co)
    near = min(P, key=lambda n: (p - Vector(P[n])).length / max(R[n]))
    region = C[near]
    col = S["colours"][region]
    sp = S.get("spots")
    if sp and region == sp["region"]:       # pale spots: a lattice, jittered, in metres
        k = sp["every"]
        cell = [math.floor(c / k) for c in co]
        jit = Vector([math.sin(cell[0] * 12.9 + cell[1] * 78.2 + cell[2] * 37.7 + i) * 0.3 for i in range(3)])
        cen = Vector([(c + 0.5) * k for c in cell]) + jit * k
        if (p - cen).length < sp["size"]:
            return S["colours"][sp["colour"]]
    return col


def eyes(S, ob):
    if "eyes" not in S:
        return
    e = S["eyes"]
    me = bpy.data.meshes.new(S["id"] + "_eyes")
    bm = bmesh.new()
    for s in (1, -1):
        c = Vector(e["at"])
        c.x *= s
        ellipsoid(bm, c, (e["r"], e["r"], e["r"]), 0, 10, 8)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(S["id"] + "_eyes", me)
    me.materials.append(material("eye", False, tuple(e.get("colour", (0.02, 0.02, 0.02)))))
    bpy.context.scene.collection.objects.link(o)
    o.parent = ob


def build(S):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P0, R0, E, C = skeleton(S)
    sz = size_of(P0)
    k = 1.0 / sz                            # built at about a metre, then scaled back: small legs keep their shape
    P = {n: tuple(c * k for c in p) for n, p in P0.items()}
    R = {n: tuple(c * k for c in r) for n, r in R0.items()}
    me = meta_mesh(P, R, E, ratio=S.get("mesh_ratio", 0.15), res=S.get("res", 0.01), keep_body=S.get("keep", 5000))
    bm = bmesh.new()
    bm.from_mesh(me)
    ob = mirrored(S["id"], me, bm)
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for vt in me.vertices:
        col.data[vt.index].color = (*colour_of(S, P0, R0, C, vt.co / k), 1.0)
    me.materials.append(material(S["id"] + "_skin"))
    if "eyes" in S:
        S = dict(S)
        S["eyes"] = dict(S["eyes"], at=[c * k for c in S["eyes"]["at"]], r=S["eyes"]["r"] * k)
    eyes(S, ob)
    ob.scale = (sz, sz, sz)
    return ob, P0, sz


def views(S, ob, P, sz, out):
    """Side, top and front at one scale, with the true size written on (tiny things are shown enlarged)."""
    from PIL import Image, ImageDraw
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    w = bpy.data.worlds.new("w")
    w.color = (0.88, 0.9, 0.94)
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(45), math.radians(15), math.radians(35))
    sc.collection.objects.link(sun)
    camd = bpy.data.cameras.new("cam")
    camd.type = "ORTHO"
    cam = bpy.data.objects.new("cam", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    camd.ortho_scale = sz * 1.9
    cam.data.clip_start = sz * 0.01
    cam.data.clip_end = sz * 20
    sc.render.resolution_x, sc.render.resolution_y = 700, 500
    zs = [p[2] for p in P.values()]
    zc = (min(zs) + max(zs)) / 2
    ys = [p[1] for p in P.values()]
    yc = (min(ys) + max(ys)) / 2
    d = sz * 5
    shots = []
    for name, loc, rot in (("side", (d, yc, zc), (90, 0, 90)), ("top", (0, yc, zc + d), (0, 0, 0)),
                           ("front", (0, yc + d, zc), (90, 0, 180))):
        cam.location = loc
        cam.rotation_euler = tuple(math.radians(a) for a in rot)
        f = os.path.join(out, "mock_%s.png" % name)
        sc.render.filepath = f
        bpy.ops.render.render(write_still=True)
        shots.append(f)
    ims = [Image.open(f) for f in shots]
    sheet = Image.new("RGB", (sum(i.width for i in ims), ims[0].height + 40), "white")
    x = 0
    for im in ims:
        sheet.paste(im, (x, 40))
        x += im.width
    life = S.get("life_size", sz)
    txt = "%s   true length %s" % (S["name"], ("%.1f mm" % (life * 1000)) if life < 0.1 else ("%.2f m" % life))
    ImageDraw.Draw(sheet).text((12, 12), txt, fill=(20, 20, 20))
    sp = os.path.join(out, "mock_sheet.png")
    sheet.save(sp)
    for f in shots:
        os.remove(f)
    return sp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--views", action="store_true")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    ob, P, sz = build(S)
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = ob
    glb = os.path.join(out, "mock.glb")
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(glb), use_selection=True, export_apply=True, export_vertex_color="ACTIVE")
    dg = bpy.context.evaluated_depsgraph_get()
    res = {"subject": a.subject, "glb": glb, "triangles": sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons) for o in [ob] + list(ob.children))}
    if a.views:
        res["sheet"] = views(S, ob, P, sz, out)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
