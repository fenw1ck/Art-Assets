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
sys.path.insert(0, HERE)
import coat as coat_regions
import fur
import random


def skeleton(S):
    """Points (x, y, z), skin radii (side-to-side, up-and-down) and edges, from the schema.
    Only x >= 0 is listed; the Mirror modifier makes the other side."""
    H = S["body"]["withers_height"]["base"]
    L = H * S["body"]["body_length_to_height"]["base"]      # point of shoulder to rear of croup
    D = H * S["body"]["chest_depth_to_height"]["base"]      # chest depth at the withers
    HL = S["head"]["length"]["base"]
    k = H / 0.62                                            # everything below scales with height
    SH = S.get("shape", {})                                 # other canids (23 Dec 2026): ears, snout, tail
    ear = SH.get("ears", 1.0)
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
    # ears: high, close, erect
    pt("ear_base", (0.056 * k, hy + sk * 0.35, H + 0.145 * k), (0.045 * k * ear, 0.016 * k), "skull")
    pt("ear_tip", (0.068 * k + 0.012 * k * (ear - 1), hy + sk * 0.37, H + (0.145 + 0.1 * ear) * k), (0.009 * k, 0.006 * k), "ear_base")
    # tail: round fox brush in a sickle over the back
    if SH.get("tail") == "brush":            # a fox's brush, hanging back and down, thickest in the middle
        pt("tail0", (0, cr_y - 0.03 * k, H - 0.06 * k), (0.045 * k, 0.045 * k), "croup")
        pt("tail1", (0, cr_y - 0.11 * k, H - 0.12 * k), (0.07 * k, 0.07 * k), "tail0")
        pt("tail2", (0, cr_y - 0.17 * k, H - 0.21 * k), (0.08 * k, 0.08 * k), "tail1")
        pt("tail3", (0, cr_y - 0.21 * k, H - 0.30 * k), (0.065 * k, 0.065 * k), "tail2")
        pt("tail4", (0, cr_y - 0.23 * k, H - 0.37 * k), (0.03 * k, 0.03 * k), "tail3")
    else:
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
    # the mouth line (the smile): where the muzzle splits into the upper lip and the lower jaw. It dips
    # a little behind the nose and sweeps up to the corner, which is the jaw's hinge (owner, 15 Dec 2026)
    fy, cy = hy + sk * 2.0, hy + sk * 1.05
    def smile_z(y):
        t = min(1.0, max(0.0, (fy - y) / (fy - cy)))
        return H + (0.034 - 0.005 * math.sin(math.pi * t) + 0.026 * t ** 2.2) * k
    # the lower jaw: the same muzzle volume (so the halves match at the line) plus the chin under it
    J = {"hinge": (0, cy - 0.008 * k, smile_z(cy)), "smile": smile_z, "front_y": fy, "corner_y": cy,
         "P": {"occiput": P["occiput"], "skull": P["skull"], "stop": P["stop"], "muzzle": P["muzzle"], "nose": P["nose"],
               "j0": (0, hy + sk * 1.0, H + 0.03 * k), "j1": (0, hy + sk * 1.45, H + 0.024 * k),
               "chin": (0, hy + sk * 1.85, H + 0.026 * k)},
         "R": {"occiput": R["occiput"], "skull": R["skull"], "stop": R["stop"], "muzzle": R["muzzle"], "nose": R["nose"],
               "j0": (0.038 * k, 0.024 * k), "j1": (0.031 * k, 0.019 * k), "chin": (0.021 * k, 0.015 * k)},
         "E": [("occiput", "skull"), ("skull", "stop"), ("stop", "muzzle"), ("muzzle", "nose"), ("j0", "j1"), ("j1", "chin")],
         "tongue": ((0, hy + sk * 1.45, smile_z(hy + sk * 1.45) - 0.004 * k), (0.019 * k, 0.05 * k, 0.006 * k))}
    # built face parts (centre, radius): eyes set a trifle obliquely between stop and skull; nose leather
    F = {"eye": ((0.028 * k, hy + sk * 1.0, H + 0.094 * k), 0.0205 * k),
         "nose": ((0, hy + sk * 2.0 + 0.028 * k, H + 0.06 * k), 0.017 * k)}
    # the line drawn: philtrum down from the nose, then along the smile to the corner
    M = [(0, fy + 0.02 * k, H + z * k) for z in (0.048, 0.043, 0.038)]
    M += [(0, fy - (fy - cy) * t, smile_z(fy - (fy - cy) * t)) for t in [i / 15 for i in range(16)]]
    F["mouth"] = M
    F["jaw"] = J
    return P, R, E, F


VIS = 0.575   # an isolated metaball ellipsoid shows at 0.575 of its size (threshold 0.6)


def meta_mesh(P, R, E, ratio, swell=0.80, res=0.008, keep=None, keep_body=5000, upright_y=False):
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
            # front-to-back size: the larger radius; with upright_y, an upright bone (a leg) takes its side radius,
            # so legs stay apart front to back
            upright = upright_y and abs(pb[2] - pa[2]) > 1.5 * abs(pb[1] - pa[1])
            e.size_y = (r[0] if upright else max(r)) * swell / VIS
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


def split_along(bm, fn, faces=None):
    """Split the mesh exactly where fn(position) changes sign (a curved cut surface), so a later
    cut follows the surface rather than the triangles' edges."""
    faces = faces if faces is not None else bm.faces[:]
    edges = {e for f in faces for e in f.edges}
    new = set()
    for e in list(edges):
        a, b = e.verts
        fa, fb = fn(a.co), fn(b.co)
        if fa * fb >= 0:
            continue
        lo, hi = 0.0, 1.0                    # where along the edge fn is zero
        for _ in range(20):
            m = (lo + hi) / 2
            fm = fn(a.co.lerp(b.co, m))
            lo, hi = (m, hi) if (fm > 0) == (fa > 0) else (lo, m)
        ne, nv = bmesh.utils.edge_split(e, a, (lo + hi) / 2)
        new.add(nv)
    for f in list({f for v in new for f in v.link_faces}):
        vs = [v for v in f.verts if v in new]
        if len(vs) == 2 and not any(vs[1] in (e.other_vert(vs[0]),) for e in vs[0].link_edges):
            bmesh.ops.connect_verts(bm, verts=vs)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])


def cut(bm, faces, mat=None):
    """Delete faces; close the opening they leave with new faces of material mat (None: leave it open)."""
    bmesh.ops.delete(bm, geom=faces, context="FACES")
    if mat is None:
        return
    edges = [e for e in bm.edges if e.is_boundary]
    ret = bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    for f in ret["faces"]:
        f.material_index = mat
    bmesh.ops.triangulate(bm, faces=ret["faces"])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])


def mirrored(name, me, bm, origin=(0, 0, 0)):
    """Cut at the centre line, keep x >= 0, and mirror (the owner's symmetry step)."""
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    for vt in bm.verts:
        vt.co -= Vector(origin)
    bm.to_mesh(me); bm.free()
    me.validate()                           # drop any degenerate faces left by the cuts
    ob = bpy.data.objects.new(name, me)
    ob.location = origin
    bpy.context.scene.collection.objects.link(ob)
    mir = ob.modifiers.new("Mirror", "MIRROR")
    mir.use_clip = mir.use_mirror_merge = True
    for f in me.polygons:
        f.use_smooth = True
    return ob


def tooth(bm, base, tip, r, mi, sides=5):
    """A tooth: a cone from its root (in the gum) to its point."""
    base, tip = Vector(base), Vector(tip)
    d = (tip - base).normalized()
    a = d.cross(Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))).normalized()
    b = d.cross(a)
    ring = [bm.verts.new(base + (a * math.cos(t) + b * math.sin(t)) * r) for t in (2 * math.pi * i / sides for i in range(sides))]
    top = bm.verts.new(tip)
    for i in range(sides):
        f = bm.faces.new((ring[i], ring[(i + 1) % sides], top))
        f.material_index = mi
    f = bm.faces.new(ring[::-1])
    f.material_index = mi


def build(S):
    """The body, with built eyes, nose and lip line; and the lower jaw as its own hinged piece."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P, R, E, F = skeleton(S)
    J = F.pop("jaw")
    k = S["body"]["withers_height"]["base"] / 0.62
    stop = P["stop"]
    eb, et = Vector(P["ear_base"]), Vector(P["ear_tip"])

    def near_ear(c):                         # the ears keep detail too, so a tip can fold (owner, 15 Dec 2026)
        c = Vector((abs(c.x), c.y, c.z))
        u = et - eb
        t = max(0.0, min(1.0, (c - eb).dot(u) / u.length_squared))
        return (c - (eb + u * t)).length < 0.03 * k and c.z > eb.z - 0.01 * k
    me = meta_mesh(P, R, E, 0.19,            # game-sized version; the muzzle and ears keep more detail
                   keep=lambda c: (c.y > stop[1] - 0.01 * k and stop[2] - 0.065 * k < c.z < stop[2] + 0.01 * k) or near_ear(c))
    coat = bpy.data.materials.new("coat")
    coat.diffuse_color = (0.55, 0.55, 0.57, 1)
    dark = bpy.data.materials.new("eyes")
    dark.diffuse_color = (0.03, 0.03, 0.03, 1)
    nose_m = bpy.data.materials.new("nose")
    nose_m.diffuse_color = (0.03, 0.03, 0.03, 1)
    pads_m = bpy.data.materials.new("pads")
    pads_m.diffuse_color = (0.05, 0.04, 0.04, 1)
    mouth_m = bpy.data.materials.new("mouth")
    mouth_m.diffuse_color = (0.25, 0.08, 0.09, 1)
    tongue_m = bpy.data.materials.new("tongue")
    tongue_m.diffuse_color = (0.85, 0.42, 0.48, 1)
    lips_m = bpy.data.materials.new("lips")
    lips_m.diffuse_color = (0.05, 0.04, 0.04, 1)
    pupil_m = bpy.data.materials.new("pupil")
    pupil_m.diffuse_color = (0.0, 0.0, 0.0, 1)
    glint_m = bpy.data.materials.new("glint")
    glint_m.diffuse_color = (1, 1, 1, 1)
    # fur cards: the coat colour, cut out by the tuft texture
    out_dir = S.get("_out", ".")
    tuft = bpy.data.images.load(fur.tuft_texture(os.path.join(out_dir, "fur_tuft.png")))
    tuft.pack()
    fur_m = bpy.data.materials.new("fur")
    fur_m.use_nodes = True
    fb = fur_m.node_tree.nodes["Principled BSDF"]
    tx = fur_m.node_tree.nodes.new("ShaderNodeTexImage")
    tx.image = tuft
    fur_m.node_tree.links.new(tx.outputs["Alpha"], fb.inputs["Alpha"])
    fb.inputs["Base Color"].default_value = (0.55, 0.55, 0.57, 1)
    harness_m = bpy.data.materials.new("harness")
    harness_m.diffuse_color = (0.7, 0.08, 0.08, 1)
    teeth_m = bpy.data.materials.new("teeth")
    teeth_m.diffuse_color = (0.95, 0.93, 0.86, 1)
    mats = (coat, dark, mouth_m, tongue_m, lips_m, nose_m, pads_m, pupil_m, glint_m, fur_m, harness_m, teeth_m)
    for m in mats:   # slots: 0 coat, 1 iris, 2 mouth, 3 tongue, 4 lips and eyelids, 5 nose, 6 pads, 7 pupil, 8 glint, 9 fur, 10 harness, 11 teeth
        me.materials.append(m)
    # seat each face part on the head's real surface: cast a ray from in front and to the side
    bm = bmesh.new(); bm.from_mesh(me)
    tree = BVHTree.FromBMesh(bm)
    seat = {"eye": (Vector((-0.3, -0.95, 0.0)), 0.0), "nose": (Vector((0, -1, 0)), 0.35)}
    mouth = F.pop("mouth")
    eye_out = None
    for name, (c, r) in list(F.items()):
        d, sink = seat[name]
        d.normalize()
        hit, nor, _, _ = tree.ray_cast(Vector(c) - d * 0.3, d)
        if hit is not None:
            F[name] = (tuple(hit + d * r * sink), r)
            if name == "eye":
                eye_out = (hit, nor)
    c, r = F["nose"]
    ellipsoid(bm, c, (r * 1.15, r * 0.8, r * 0.8), 5)
    # the eyes, drawn the cartoon way and laid flat on the face like the lips (owner, 15 Dec 2026): an
    # almond-to-pentagon shape with the outer corner tilted up; a thin black lid border, the iris (brown
    # or blue per dog) filling the shape, a black pupil and a white glint, each a hair above the last.
    hit, nor = eye_out
    r = F["eye"][1]
    o = nor.normalized()
    up = (Vector((0, 0, 1)) - o * o.z).normalized()
    side = up.cross(o).normalized()
    if side.x < 0:
        side = -side                        # u runs toward the outside of the face, v up
    # rounded pentagon, nearly level (a steep outer tilt and a narrow almond read sly; owner, 15 Dec 2026)
    # halfway between the almond and the round (owner, 15 Dec 2026)
    outline = [(-1.125, -0.04), (-0.9, -0.45), (-0.275, -0.645), (0.45, -0.56), (0.99, -0.18),
               (1.17, 0.275), (0.765, 0.59), (0.06, 0.68), (-0.665, 0.49)]
    for _ in range(2):                      # round the corners (Chaikin)
        sm = []
        for i in range(len(outline)):
            (ax, ay), (bx, by) = outline[i], outline[(i + 1) % len(outline)]
            sm += [(0.75 * ax + 0.25 * bx, 0.75 * ay + 0.25 * by), (0.25 * ax + 0.75 * bx, 0.25 * ay + 0.75 * by)]
        outline = sm

    def decal(points, lift, mat, cx=0.0, cy=0.0):
        """A flat fan laid on the head's surface: points in eye units (u out, v up) around (cx, cy)."""
        def on_surface(u, v):
            q = hit + side * u * r + up * v * r
            h2 = tree.ray_cast(q + o * 0.03, -o)[0]
            return (h2 if h2 is not None else q) + o * lift
        centre = bm.verts.new(on_surface(cx, cy))
        ring = [bm.verts.new(on_surface(u, v)) for u, v in points]
        for i in range(len(ring)):
            f = bm.faces.new((centre, ring[i], ring[(i + 1) % len(ring)]))
            f.material_index = mat

    def circle(cx, cy, rad, n=14):
        return [(cx + rad * math.cos(2 * math.pi * i / n), cy + rad * math.sin(2 * math.pi * i / n)) for i in range(n)]
    decal([(u * 1.1, v * 1.13) for u, v in outline], 0.0005 * k, 4)          # lid border
    decal([(u * 0.98, v * 0.98) for u, v in outline], 0.0010 * k, 1)         # iris
    decal(circle(0.0, -0.02, 0.4), 0.0015 * k, 7, 0.0, -0.02)           # pupil, big (young)
    decal(circle(0.3, 0.3, 0.2, 10), 0.0020 * k, 8, 0.3, 0.3)            # main glint, upper outer
    decal(circle(-0.32, -0.34, 0.09, 8), 0.0020 * k, 8, -0.32, -0.34)    # second glint, lower inner
    # paw pads under every foot, sized from the sole: the set spans 90% of the sole (owner, 15 Dec 2026)
    for paw, toe in (("fpaw", "ftoe"), ("hpaw", "htoe")):
        px, py = P[paw][0], (P[paw][1] + P[toe][1]) / 2
        sole = [v.co for v in bm.verts if v.co.z < 0.028 * k and abs(v.co.x - px) < 0.05 * k
                and abs(v.co.y - py) < 0.06 * k]
        x0, x1 = min(v.x for v in sole), max(v.x for v in sole)
        y0, y1 = min(v.y for v in sole), max(v.y for v in sole)
        cx, cyp = (x0 + x1) / 2, (y0 + y1) / 2
        hw, hl = 0.45 * (x1 - x0), 0.45 * (y1 - y0)          # half of 90% of the sole
        tr = hw / 3.6                                        # four toe pads across the front
        ellipsoid(bm, (cx, cyp - hl * 0.42, 0.003 * k), (hw * 0.62, hl * 0.52, 0.0055 * k), 6, u=10, v=2)
        for i, ax in enumerate((-1.0, -0.36, 0.36, 1.0)):
            ty = cyp + hl * (0.55 if abs(ax) < 0.5 else 0.25)
            ellipsoid(bm, (cx + ax * (hw - tr), ty, 0.003 * k), (tr, tr * 1.12, 0.005 * k), 6, u=7, v=2)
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
    w = 0.0055 * k
    prev = None
    for i, (p, n) in enumerate(zip(pts, nors)):
        tan = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = n.cross(tan).normalized()
        lift = n * 0.0008 * k
        up = 1 if side.z > 0 else -1       # keep "upper" edge above the line, more of it hanging below
        pair = (bm.verts.new(p + side * up * w * 0.35 + lift), bm.verts.new(p - side * up * w * 0.65 + lift))
        if prev:
            f = bm.faces.new((prev[0], prev[1], pair[1], pair[0]))
            f.material_index = 4
        prev = pair
    smile, fy, cy = J["smile"], J["front_y"], J["corner_y"]
    # the cut stops at the jaw's underside, so the throat under the jaw stays whole
    H_jaw_floor = min(J["P"][n][2] - J["R"][n][1] * 0.8 for n in ("j0", "j1", "chin")) + 0.006 * k
    def below_line(c):
        return c.y > cy and c.z < smile(c.y) and c.z > H_jaw_floor and abs(c.x) < 0.07 * k
    # the upper half: remove the muzzle below the line; inside it, the mouth cavity (roof and cheeks),
    # the usual way games make a mouth that opens: no lid over the cut to poke out at the corners
    coat_faces = [f for f in bm.faces if f.material_index == 0]
    split_along(bm, lambda c: c.z - smile(c.y), coat_faces)
    split_along(bm, lambda c: c.y - cy, [f for f in bm.faces if f.material_index == 0])
    cut(bm, [f for f in bm.faces if f.material_index == 0 and below_line(f.calc_center_median())])
    mid = (fy + cy) / 2
    ellipsoid(bm, (0, mid - 0.004 * k, smile(mid) + 0.002 * k), (0.03 * k, (fy - cy) / 2 + 0.006 * k, 0.011 * k), 2, u=14, v=8)
    # teeth (owner, 15 Dec 2026: an angry dog shows its teeth): upper canines hanging from just inside the
    # lip line near the front, small incisors between them; hidden behind the lips until the mouth opens
    yc = fy - (fy - cy) * 0.22
    tooth(bm, (0.017 * k, yc, smile(yc) + 0.004 * k), (0.015 * k, yc + 0.003 * k, smile(yc) - 0.02 * k), 0.0055 * k, 11)
    for xi in (0.005, 0.011):
        yi = fy - 0.006 * k
        tooth(bm, (xi * k, yi, smile(yi) + 0.002 * k), (xi * k, yi + 0.001 * k, smile(yi) - 0.009 * k), 0.003 * k, 11, sides=4)
    # fur cards on the ruff, tail and back legs, and the X-back harness as its own part (engine/animals/fur.py)
    H = S["body"]["withers_height"]["base"]
    D = H * S["body"]["chest_depth_to_height"]["base"]
    ftree = BVHTree.FromBMesh(bm)
    sites = fur.card_sites([f for f in bm.faces if f.material_index == 0], P, k, H, D, random.Random(7))
    hb = bmesh.new()
    notail = fur.body_without_tail(bm, P, k, H)
    # only sled dogs wear the harness (a fox does not; 23 Dec 2026)
    straps = fur.harness(hb, BVHTree.FromBMesh(notail), P, k, H, D, 10) if S.get("sled_dog", True) else []
    notail.free()
    ub = bmesh.new()
    fb_ = bmesh.new()                        # the fur is its own part: the smooth models are the dog without it
    parts = []
    for b_ in (fb_, ub):
        parts.append((b_, b_.loops.layers.uv.verify(), b_.verts.layers.float_vector.new("root"),
                      b_.verts.layers.float_vector.new("rootn")))
    rnd = random.Random(11)
    clear = 0.024 * k                        # cards rooted this close to a strap lie under the harness
    for site in sites:
        under = bool(straps) and min((site[1] - q).length for q in straps) < clear
        b_, uvl, rl, rnl = parts[1 if under else 0]
        fur.add_card(b_, uvl, rl, rnl, site, 9, rnd)
    ob = mirrored(S["id"] + "_blockout", me, bm)
    me_u = bpy.data.meshes.new("fur_under_harness")
    me_h = bpy.data.meshes.new("harness")
    for m in mats:
        me_u.materials.append(m)
        me_h.materials.append(m)
    me_f = bpy.data.meshes.new("fur")
    for m in mats:
        me_f.materials.append(m)
    fur_ob = mirrored(S["id"] + "_fur", me_f, fb_)
    fur_under = mirrored(S["id"] + "_fur_under_harness", me_u, ub)
    harness_ob = mirrored(S["id"] + "_harness", me_h, hb)
    for o in (fur_ob, fur_under, harness_ob):
        for f in o.data.polygons:
            f.use_smooth = False
        o.parent = ob
    # the lower jaw: its own mesh, origin at the hinge (the corner of the smile), parented to the body
    jm = meta_mesh(J["P"], J["R"], J["E"], 0.2)
    for m in mats:
        jm.materials.append(m)
    jb = bmesh.new(); jb.from_mesh(jm)
    def above_line(c):                      # and nothing behind the hinge: the jaw ends at the corner
        return c.z > smile(max(c.y, cy)) or c.y < cy - 0.016 * k
    split_along(jb, lambda c: c.z - smile(max(c.y, cy)))
    split_along(jb, lambda c: c.y - (cy - 0.016 * k))
    cut(jb, [f for f in jb.faces if above_line(f.calc_center_median())], 2)    # its top: gums
    lip_w = 0.0045 * k                      # the lower lip: a black band below the line, cut exactly
    split_along(jb, lambda c: c.z - (smile(max(c.y, cy)) - lip_w), [f for f in jb.faces if f.material_index == 0])
    for f in jb.faces:
        c = f.calc_center_median()
        if f.material_index == 0 and c.y > cy and c.z > smile(c.y) - lip_w:
            f.material_index = 4
    ellipsoid(jb, J["tongue"][0], J["tongue"][1], 3, u=12, v=6)
    ylc = fy - (fy - cy) * 0.32                                  # lower canines, just behind the upper ones
    tooth(jb, (0.016 * k, ylc, smile(ylc) - 0.005 * k), (0.017 * k, ylc + 0.003 * k, smile(ylc) + 0.014 * k), 0.005 * k, 11)
    for xi in (0.005, 0.011):
        yi = fy - 0.012 * k
        tooth(jb, (xi * k, yi, smile(yi) - 0.003 * k), (xi * k, yi + 0.001 * k, smile(yi) + 0.007 * k), 0.0028 * k, 11, sides=4)
    jaw = mirrored(S["id"] + "_jaw", jm, jb, origin=J["hinge"])
    jaw.parent = ob
    # coat regions on both pieces (engine/animals/coat.py)
    coat_regions.write(me, P, R, H, D, k)
    coat_regions.write(me_u, P, R, H, D, k)
    coat_regions.write(me_f, P, R, H, D, k)
    coat_regions.write(jm, P, R, H, D, k, offset=J["hinge"])
    return ob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--out")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = a.out or os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    S["_out"] = out
    ob = build(S)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "blockout.blend")))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for c in ob.children:
        c.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "blockout.glb")),
                              use_selection=True, export_apply=True, export_vertex_color="ACTIVE")
    dg = bpy.context.evaluated_depsgraph_get()
    parts_t = {o.name: sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons) for o in [ob] + list(ob.children)}
    tris = {"smooth (body and jaw)": sum(v for n, v in parts_t.items() if not n.endswith(("_fur", "_fur_under_harness", "_harness"))),
            "fur": sum(v for n, v in parts_t.items() if "_fur" in n), "harness": sum(v for n, v in parts_t.items() if n.endswith("_harness"))}
    P, R, E, F = skeleton(S)
    k = S["body"]["withers_height"]["base"] / 0.62
    json.dump({"heart": coat_regions.heart_params(P, k)}, open(os.path.join(out, "coat_params.json"), "w"), indent=2)
    print(json.dumps({"subject": a.subject, "triangles": tris, "out": out}))


if __name__ == "__main__":
    main()
