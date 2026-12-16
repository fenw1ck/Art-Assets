"""Block-out of a quadruped from its measurements: a stick skeleton for one side plus the centre
line, given a body of blended metaballs, cut at the centre line and mirrored (Mirror modifier).
This is the owner's Blender method done in code: line up the side profile, use symmetry, check the
front and back. Shape only: no fur, rig or coat yet.

    python3.11 engine/animals/blockout.py alaskan_husky [--out engine/out/alaskan_husky]

Writes <out>/blockout.blend and <out>/blockout.glb. engine/animals/views.py renders the review views.
Axes: metres, +Y forward (nose), +Z up, +X the dog's left. Blender's glTF export turns this into
Godot's Y up.
"""
import json, sys, os, argparse, math
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))


def skeleton(S):
    """Points (x, y, z), skin radii (side-to-side, up-and-down) and edges, from the schema.
    Only x >= 0 is listed; the Mirror modifier makes the other side."""
    H = S["body"]["withers_height"]["base"]
    L = H * S["body"]["body_length_to_height"]["base"]      # point of shoulder to rear of croup
    D = H * S["body"]["chest_depth_to_height"]["base"]      # chest depth at the withers
    HL = S["head"]["length"]["base"]
    k = H / 0.62                                            # everything below scales with height
    sh_y, cr_y = L / 2, -L / 2                              # point of shoulder, rear of croup
    chest_z = H - D / 2                                     # centre of the rib cage
    P, R, E = {}, {}, []

    def pt(name, xyz, r, parent=None):
        P[name] = xyz
        R[name] = r if isinstance(r, tuple) else (r, r)
        if parent:
            E.append((parent, name))

    # spine, rear to front: the body tube's centre follows the middle of the trunk's depth.
    # Radii include the double coat, so the outline reads well furred (block-out of the fur).
    pt("croup", (0, cr_y + 0.04 * k, H - 0.065 * k), (0.085 * k, 0.085 * k))
    pt("loin", (0, cr_y + 0.18 * k, H - 0.085 * k), (0.08 * k, 0.075 * k), "croup")       # tuck-up
    pt("ribs", (0, 0.01 * k, chest_z), (0.11 * k, D / 2 + 0.01 * k), "loin")
    pt("chest", (0, sh_y - 0.07 * k, chest_z + 0.01 * k), (0.11 * k, D / 2 + 0.01 * k), "ribs")
    pt("withers", (0, sh_y - 0.03 * k, H - 0.05 * k), (0.09 * k, 0.09 * k), "chest")
    # neck: medium and arched, with the ruff; head carried up when standing
    pt("neck", (0, sh_y + 0.025 * k, H + 0.02 * k), (0.09 * k, 0.095 * k), "withers")
    pt("ruff", (0.045 * k, sh_y + 0.02 * k, H + 0.02 * k), (0.07 * k, 0.08 * k), "neck")
    pt("occiput", (0, sh_y + 0.06 * k, H + 0.075 * k), (0.085 * k, 0.08 * k), "neck")
    sk = HL / (1 + S["head"]["muzzle_to_skull"]["base"])     # stop to occiput = stop to nose
    hy = sh_y + 0.065 * k
    pt("skull", (0, hy + sk * 0.55, H + 0.09 * k), (0.096 * k, 0.078 * k), "occiput")
    pt("stop", (0, hy + sk, H + 0.075 * k), (0.056 * k, 0.052 * k), "skull")
    pt("muzzle", (0, hy + sk * 1.5, H + 0.055 * k), (0.04 * k, 0.036 * k), "stop")
    pt("nose", (0, hy + sk * 2.0, H + 0.05 * k), (0.026 * k, 0.025 * k), "muzzle")
    # flews: the loose upper lips, hanging a little over the lower jaw's sides when resting
    pt("flew0", (0.03 * k, hy + sk * 1.2, H + 0.036 * k), (0.012 * k, 0.014 * k))
    pt("flew1", (0.025 * k, hy + sk * 1.7, H + 0.036 * k), (0.011 * k, 0.012 * k), "flew0")
    # ears: high, close, erect
    pt("ear_base", (0.056 * k, hy + sk * 0.35, H + 0.145 * k), (0.045 * k, 0.016 * k), "skull")
    pt("ear_tip", (0.068 * k, hy + sk * 0.37, H + 0.245 * k), (0.009 * k, 0.006 * k), "ear_base")
    # tail: round fox brush in a sickle over the back
    pt("tail0", (0, cr_y - 0.03 * k, H + 0.0 * k), (0.045 * k, 0.045 * k), "croup")
    pt("tail1", (0, cr_y - 0.10 * k, H + 0.08 * k), (0.065 * k, 0.065 * k), "tail0")
    pt("tail2", (0, cr_y - 0.08 * k, H + 0.18 * k), (0.065 * k, 0.065 * k), "tail1")
    pt("tail3", (0, cr_y + 0.01 * k, H + 0.22 * k), (0.05 * k, 0.05 * k), "tail2")
    pt("tail4", (0, cr_y + 0.09 * k, H + 0.20 * k), (0.022 * k, 0.022 * k), "tail3")
    # front leg: scapula and upper arm equal; elbow at the bottom of the chest
    fx = 0.068 * k
    pt("shoulder", (fx, sh_y - 0.02 * k, H - D * 0.45), (0.055 * k, 0.065 * k), "chest")
    pt("elbow", (fx, sh_y - 0.07 * k, H - D - 0.01 * k), (0.045 * k, 0.048 * k), "shoulder")
    pt("wrist", (fx, sh_y - 0.06 * k, 0.09 * k), (0.032 * k, 0.032 * k), "elbow")
    pt("fpaw", (fx, sh_y - 0.04 * k, 0.03 * k), (0.037 * k, 0.03 * k), "wrist")
    pt("ftoe", (fx, sh_y + 0.0 * k, 0.025 * k), (0.035 * k, 0.025 * k), "fpaw")
    # hind leg: thigh well furred ("pants"), stifle forward, hock back
    hx = 0.072 * k
    pt("hip", (hx, cr_y + 0.06 * k, H - 0.13 * k), (0.075 * k, 0.10 * k), "croup")
    pt("thigh", (hx, cr_y + 0.06 * k, H - 0.24 * k), (0.07 * k, 0.095 * k), "hip")
    pt("stifle", (hx, cr_y + 0.09 * k, H - 0.35 * k), (0.05 * k, 0.055 * k), "thigh")
    pt("hock", (hx, cr_y - 0.02 * k, 0.15 * k), (0.032 * k, 0.036 * k), "stifle")
    pt("hpaw", (hx, cr_y - 0.01 * k, 0.03 * k), (0.037 * k, 0.03 * k), "hock")
    pt("htoe", (hx, cr_y + 0.03 * k, 0.025 * k), (0.035 * k, 0.025 * k), "hpaw")
    # the lower jaw is its own piece on a hinge (the jaw joint, below and behind the eye), so it can
    # open for panting, howling and eating; the tongue rides on it
    J = {"hinge": (0, hy + sk * 0.8, H + 0.045 * k),
         "P": {"j0": (0, hy + sk * 0.95, H + 0.028 * k), "j1": (0, hy + sk * 1.4, H + 0.025 * k),
               "chin": (0, hy + sk * 1.85, H + 0.024 * k)},
         "R": {"j0": (0.04 * k, 0.022 * k), "j1": (0.032 * k, 0.018 * k), "chin": (0.021 * k, 0.015 * k)},
         "E": [("j0", "j1"), ("j1", "chin")],
         "tongue": ((0, hy + sk * 1.35, H + 0.038 * k), (0.019 * k, 0.05 * k, 0.006 * k))}
    # built face parts (centre, radius): eyes set a trifle obliquely between stop and skull; nose leather
    F = {"eye": ((0.026 * k, hy + sk * 1.0, H + 0.09 * k), 0.012 * k),
         "nose": ((0, hy + sk * 2.0 + 0.028 * k, H + 0.06 * k), 0.017 * k)}
    # mouth: philtrum down from the nose, then the lip line back to the corner (below the eye)
    M = [(0, hy + sk * 2.0 + 0.02 * k, H + z * k) for z in (0.048, 0.043, 0.038)]
    M += [(0, hy + sk * (2.0 - 0.95 * t), H + (0.034 - 0.005 * math.sin(math.pi * t) + 0.017 * t ** 2.2) * k) for t in [i / 15 for i in range(16)]]
    F["mouth"] = M
    F["jaw"] = J
    return P, R, E, F


VIS = 0.575   # an isolated metaball ellipsoid shows at 0.575 of its size (threshold 0.6)


def meta_mesh(P, R, E, ratio, swell=0.80, res=0.008, keep=None, keep_body=5000):
    """Blended metaball ellipsoids along each bone (radii interpolated), as a decimated mesh.
    keep (a test on a vertex position) marks a region, such as the muzzle, that keeps more detail:
    the rest is reduced first to keep_body triangles, then the whole by ratio."""
    import numpy as np
    mb = bpy.data.metaballs.new("m")
    mb.resolution = mb.render_resolution = res
    mo = bpy.data.objects.new("m", mb)
    bpy.context.scene.collection.objects.link(mo)
    for a, b in E:
        pa, pb = np.array(P[a]), np.array(P[b])
        ra, rb = np.array(R[a]), np.array(R[b])
        n = max(2, int(np.linalg.norm(pb - pa) / (0.35 * min(ra.min(), rb.min()))) + 1)
        for t in np.linspace(0, 1, n):
            r = ra + (rb - ra) * t
            e = mb.elements.new(type="ELLIPSOID")
            e.co = tuple(pa + (pb - pa) * t)
            e.radius = 1.0
            e.size_x = r[0] * swell / VIS
            e.size_z = r[1] * swell / VIS
            e.size_y = max(r) * swell / VIS
    dg = bpy.context.evaluated_depsgraph_get()
    raw = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
    bpy.data.objects.remove(mo)
    tmp = bpy.data.objects.new("tmp", raw)
    bpy.context.scene.collection.objects.link(tmp)
    if keep:
        raw_t = sum(len(p.vertices) - 2 for p in raw.polygons)
        kept = sum(len(p.vertices) - 2 for p in raw.polygons if keep(p.center))
        vg = tmp.vertex_groups.new(name="keep")
        for v in raw.vertices:
            vg.add([v.index], 1.0 if keep(v.co) else 0.0, "REPLACE")
        d0 = tmp.modifiers.new("Decimate body", "DECIMATE")
        d0.ratio = min(1.0, (keep_body + kept) / raw_t)
        d0.vertex_group = "keep"
        d0.invert_vertex_group = True
    d = tmp.modifiers.new("Decimate", "DECIMATE")
    d.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    return me


def ellipsoid(bm, c, r, mat, u=10, v=6):
    ret = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for vt in ret["verts"]:
        vt.co = (vt.co.x * r[0] + c[0], vt.co.y * r[1] + c[1], vt.co.z * r[2] + c[2])
    for f in {f for vt in ret["verts"] for f in vt.link_faces}:
        f.material_index = mat


def mirrored(name, me, bm, origin=(0, 0, 0)):
    """Cut at the centre line, keep x >= 0, and mirror (the owner's symmetry step)."""
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    for vt in bm.verts:
        vt.co -= Vector(origin)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = origin
    bpy.context.scene.collection.objects.link(ob)
    mir = ob.modifiers.new("Mirror", "MIRROR")
    mir.use_clip = mir.use_mirror_merge = True
    for f in me.polygons:
        f.use_smooth = True
    return ob


def build(S):
    """The body, with built eyes, nose and lip line; and the lower jaw as its own hinged piece."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P, R, E, F = skeleton(S)
    J = F.pop("jaw")
    k = S["body"]["withers_height"]["base"] / 0.62
    stop = P["stop"]
    me = meta_mesh(P, R, E, 0.32,            # game-sized version; the muzzle keeps more detail
                   keep=lambda c: c.y > stop[1] - 0.01 * k and stop[2] - 0.065 * k < c.z < stop[2] + 0.01 * k)
    coat = bpy.data.materials.new("coat")
    coat.diffuse_color = (0.55, 0.55, 0.57, 1)
    dark = bpy.data.materials.new("eyes_nose")
    dark.diffuse_color = (0.03, 0.03, 0.03, 1)
    mouth_m = bpy.data.materials.new("mouth")
    mouth_m.diffuse_color = (0.25, 0.08, 0.09, 1)
    tongue_m = bpy.data.materials.new("tongue")
    tongue_m.diffuse_color = (0.85, 0.42, 0.48, 1)
    lips_m = bpy.data.materials.new("lips")
    lips_m.diffuse_color = (0.05, 0.04, 0.04, 1)
    for m in (coat, dark, mouth_m, tongue_m, lips_m):   # slots: 0 coat, 1 eyes/nose, 2 mouth, 3 tongue, 4 lips
        me.materials.append(m)
    # seat each face part on the head's real surface: cast a ray from in front and to the side
    bm = bmesh.new(); bm.from_mesh(me)
    tree = BVHTree.FromBMesh(bm)
    seat = {"eye": (Vector((-0.22, -0.97, 0.0)), 0.5), "nose": (Vector((0, -1, 0)), 0.35)}
    mouth = F.pop("mouth")
    for name, (c, r) in list(F.items()):
        d, sink = seat[name]
        d.normalize()
        hit = tree.ray_cast(Vector(c) - d * 0.3, d)[0]
        if hit is not None:
            F[name] = (tuple(hit + d * r * sink), r)
    for name, (c, r) in F.items():
        sx = (1.0, 1.0, 0.8) if name == "eye" else (1.15, 0.8, 0.8)
        ellipsoid(bm, c, [r * q for q in sx], 1)
    # the roof of the mouth: the muzzle's underside, inside the lip line, is mouth-coloured
    y0, y1 = J["P"]["j0"][1], mouth[3][1]
    for f in bm.faces:
        c = f.calc_center_median()
        if f.material_index == 0 and y0 < c.y < y1 and f.normal.z < -0.6 and abs(c.x) < 0.022:
            f.material_index = 2
    # the lip line: a thin black ribbon laid flat on the surface (a decal), from under the nose, down
    # the philtrum and back along the upper lip to the corner. The lower lip is the jaw's black rim.
    k = S["body"]["withers_height"]["base"] / 0.62
    pts, nors = [], []
    n_m = len(mouth)
    for i, c in enumerate(mouth):
        t = max(0.0, (i - 2) / (n_m - 3))           # 0 at the front, 1 at the corner
        d = Vector((-min(1.0, 1.6 * t), -(1 - t), 0.0)).normalized() if i > 2 else Vector((0, -1, 0))
        hit, nor, _, _ = tree.ray_cast(Vector(c) - d * 0.3, d)
        pts.append(hit if hit is not None else Vector(c))
        nors.append(nor if nor is not None else -d)
    w = 0.0042 * k
    prev = None
    for i, (p, n) in enumerate(zip(pts, nors)):
        tan = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = n.cross(tan).normalized()
        lift = n * 0.0008 * k
        pair = (bm.verts.new(p + side * w / 2 + lift), bm.verts.new(p - side * w / 2 + lift))
        if prev:
            f = bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
            f.material_index = 4
        prev = pair
    ob = mirrored(S["id"] + "_blockout", me, bm)
    # the lower jaw: its own mesh, origin at the hinge, parented to the body (bound to a jaw bone later)
    jm = meta_mesh(J["P"], J["R"], J["E"], 0.12)
    for m in (coat, dark, mouth_m, tongue_m, lips_m):
        jm.materials.append(m)
    jb = bmesh.new(); jb.from_mesh(jm)
    for f in jb.faces:                      # gums: the jaw's top faces are mouth-coloured
        c = f.calc_center_median()
        if f.normal.z > 0.8 and abs(c.x) < J["R"]["j1"][0] * 0.4 and c.y < J["P"]["chin"][1]:
            f.material_index = 2            # gums, inside the black lip
        elif f.normal.z > 0.05:
            f.material_index = 4            # the lower lip: black, the edge of the pink
    ellipsoid(jb, J["tongue"][0], J["tongue"][1], 3, u=12, v=6)
    jaw = mirrored(S["id"] + "_jaw", jm, jb, origin=J["hinge"])
    jaw.parent = ob
    return ob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--out")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = a.out or os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    ob = build(S)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "blockout.blend")))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for c in ob.children:
        c.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "blockout.glb")),
                              use_selection=True, export_apply=True)
    dg = bpy.context.evaluated_depsgraph_get()
    tris = sum(len(p.vertices) - 2 for o in [ob] + list(ob.children) for p in o.evaluated_get(dg).data.polygons)
    print(json.dumps({"subject": a.subject, "triangles": tris, "out": out}))


if __name__ == "__main__":
    main()
