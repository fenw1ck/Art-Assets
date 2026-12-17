"""Hoofed animals on one skeleton: the alpaca and the moose (owner, 16 Dec 2026: "the alpaca and moose may
have similar rigs/builds so I put them as a pair"). One skeleton with the same named points and edges for
both, so one rig fits both; each animal's measurements (engine/subjects/animals/<id>.json) set the sizes,
and its parts switch on: the alpaca's fluffy topknot and fleece-thick legs, the moose's shoulder hump,
bell (dewlap) and palmate antlers. Built the owner's way (blockout.py): blended metaballs for one side and
the centre line, cut at the centre line and mirrored; parts that are not mirrored (antlers) built per side.

    python3.11 engine/animals/ungulate.py alpaca      # engine/out/alpaca/blockout.{blend,glb}
    python3.11 engine/animals/ungulate.py moose --views   # and the shape check: art/animals/moose/blockout/
"""
import argparse, json, math, os, sys

import bpy, bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from blockout import meta_mesh, mirrored, ellipsoid   # noqa: E402

PX_PER_M = 300            # every orthographic view shares this scale (half the dog's: these are taller)


def v(S, *path):
    d = S
    for p in path:
        d = d[p]
    return d["base"] if isinstance(d, dict) and "base" in d else d


def skeleton(S):
    """The shared skeleton: points (x, y, z) for x >= 0, skin radii (side, up), edges. y is forward."""
    H = v(S, "body", "withers_height")
    L = H * v(S, "body", "body_length_to_height")
    D = H * v(S, "body", "chest_depth_to_height")
    W = v(S, "body", "girth")
    NL, na = v(S, "neck", "length"), math.radians(v(S, "neck", "angle_deg"))
    nr = v(S, "neck", "radius")
    HL, hd = v(S, "head", "length"), math.radians(v(S, "head", "droop_deg"))
    EL = v(S, "head", "ear_length")
    lr, hoof = v(S, "legs", "radius"), v(S, "legs", "hoof")
    TL, puff = v(S, "tail", "length"), v(S, "tail", "puff")
    hump, bell = v(S, "parts", "hump"), v(S, "parts", "bell")
    topknot = v(S, "parts", "topknot")
    moose = hump > 0
    sh_y, cr_y = L / 2, -L / 2
    top = H - hump                         # the back's line (the hump stands above it, to the withers height)
    P, R, E = {}, {}, []

    def pt(name, xyz, r, parent=None):
        P[name] = tuple(xyz)
        R[name] = r if isinstance(r, tuple) else (r, r)
        if parent:
            E.append((parent, name))

    zc = top - D / 2                       # the trunk's centre line
    pt("croup", (0, cr_y + 0.06 * L, top - 0.05 * H), (W * 0.75, D * 0.36))
    pt("loin", (0, cr_y + 0.3 * L, top - 0.04 * H), (W * 0.9, D * 0.42), "croup")
    pt("ribs", (0, 0.02 * L, zc + 0.02 * H), (W, D / 2), "loin")
    pt("chest", (0, sh_y - 0.14 * L, zc + 0.02 * H), (W * 0.95, D / 2), "ribs")
    pt("withers", (0, sh_y - 0.18 * L, top - 0.06 * H), (W * 0.7, D * 0.3), "chest")
    if moose:                              # the shoulder hump, up to the withers height
        pt("hump", (0, sh_y - 0.24 * L, H - hump * 0.55), (W * 0.45, hump * 0.6), "withers")
    # the neck, from the front of the chest, forward and up at its angle
    nb = Vector((0, sh_y - 0.02 * L, top - 0.12 * H))
    nd = Vector((0, math.cos(na), math.sin(na)))
    pt("neck0", nb, (nr * 1.25, nr * 1.4), "chest")
    pt("neck1", nb + nd * NL * 0.5, (nr, nr * 1.15), "neck0")
    pt("neck2", nb + nd * NL, (nr * 0.85, nr * 0.95), "neck1")
    occ = nb + nd * NL
    hdv = Vector((0, math.cos(hd), -math.sin(hd)))      # the head, forward and drooping
    bulb = 1.25 if moose else 1.0                       # the moose's overhanging muzzle
    pt("skull", occ + hdv * HL * 0.28 + Vector((0, 0, HL * 0.06)), (HL * 0.27, HL * 0.3), "neck2")
    pt("muzzle", occ + hdv * HL * 0.68, (HL * 0.19, HL * 0.23), "skull")
    pt("nose", occ + hdv * HL * 0.95, (HL * 0.17 * bulb, HL * 0.2 * bulb), "muzzle")
    sk = Vector(P["skull"])
    ear_up = Vector((0.55, -0.25, 0.8)).normalized() if moose else Vector((0.25, -0.15, 0.95)).normalized()
    eb = sk + Vector((HL * 0.2, -HL * 0.05, HL * 0.2))
    pt("ear_base", eb, (EL * 0.22, EL * 0.12), "skull")
    pt("ear_tip", eb + ear_up * EL, (EL * 0.05, EL * 0.04), "ear_base")
    if topknot > 0:                        # the alpaca's fluffy topknot over the brow
        pt("topknot", sk + Vector((0, HL * 0.05, HL * 0.28)), (topknot, topknot * 0.85), "skull")
    if bell > 0:                           # the moose's bell, hanging from the throat
        throat = occ + Vector((0, HL * 0.1, -nr * 0.9))
        pt("bell0", throat, (nr * 0.25, nr * 0.35), "neck2")
        pt("bell1", throat + Vector((0, -0.04, -bell)), (nr * 0.12, nr * 0.3), "bell0")
    # the tail, from the croup, down and back
    tb = Vector((0, cr_y - 0.02 * L, top - 0.06 * H))
    pt("tail0", tb, (puff * 0.6, puff * 0.6), "croup")
    pt("tail1", tb + Vector((0, -TL * 0.6, -TL * 0.7)), (puff, puff), "tail0")
    # the legs: front (shoulder, elbow, knee (carpus), fetlock, hoof) and hind (hip, stifle, hock, fetlock, hoof)
    fx, hx = W * 0.55, W * 0.6
    fy = sh_y - 0.12 * L
    thick = 1.0 if moose else 1.15         # fleece left on the alpaca's legs: no taper
    pt("shoulder", (fx, fy + 0.04 * L, zc + 0.04 * H), (W * 0.42, D * 0.3), "chest")
    pt("elbow", (fx, fy - 0.03 * L, top - D - 0.02 * H), (lr * 1.8 * thick, lr * 1.9), "shoulder")
    pt("knee", (fx, fy + 0.0 * L, H * 0.27), (lr * (1.05 if moose else thick), lr * 1.15), "elbow")
    pt("ffetlock", (fx, fy + 0.01 * L, hoof * 1.6), (lr * (0.85 if moose else thick * 0.95), lr * 0.9), "knee")
    pt("fhoof", (fx, fy + 0.04 * L, hoof * 0.55), (hoof * 0.85, hoof * 0.6), "ffetlock")
    hy = cr_y + 0.1 * L
    pt("hip", (hx, hy, zc + 0.04 * H), (W * 0.55, D * 0.38), "croup")
    pt("stifle", (hx, hy + 0.06 * L, top - D - 0.02 * H), (lr * 1.8 * thick, lr * 1.9), "hip")
    pt("hock", (hx, hy - 0.05 * L, H * 0.3), (lr * (1.0 if moose else thick), lr * 1.1), "stifle")
    pt("hfetlock", (hx, hy - 0.04 * L, hoof * 1.6), (lr * (0.85 if moose else thick * 0.95), lr * 0.9), "hock")
    pt("hhoof", (hx, hy - 0.01 * L, hoof * 0.55), (hoof * 0.85, hoof * 0.6), "hfetlock")
    return P, R, E


def colour_of(S, P, co):
    """A vertex's colour by region: hooves, the pale lower legs, the dark muzzle, the fleece, the body."""
    C = S["colours"]
    H = v(S, "body", "withers_height")
    hoof = v(S, "legs", "hoof")
    if co.z < hoof * 1.05:
        return C["hoof"]
    if (Vector(co) - Vector(P["nose"])).length < v(S, "head", "length") * 0.28:
        return C["muzzle"]
    if co.z < H * 0.42 and abs(co.x) > v(S, "body", "girth") * 0.25:
        return C["lower_leg"]
    if "topknot" in P and (Vector(co) - Vector(P["topknot"])).length < v(S, "parts", "topknot") * 1.3:
        return C["fleece"]
    if (Vector(co) - Vector(P["tail1"])).length < v(S, "tail", "puff") * 1.6:
        return C["fleece"]
    return C["body"]


def material(name, use_vc=True, col=(0.8, 0.8, 0.8)):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    if use_vc:
        ca = m.node_tree.nodes.new("ShaderNodeVertexColor")
        ca.layer_name = "Col"
        m.node_tree.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    return m


def antlers(S, P):
    """The moose's palmate antlers: per side a beam out from the skull, a broad palm tilted up, tines
    along its outer and front edge (spread from the schema)."""
    spread = v(S, "parts", "antlers")
    if spread <= 0:
        return None
    me = bpy.data.meshes.new("antlers")
    bm = bmesh.new()
    sk = Vector(P["skull"])
    HL = v(S, "head", "length")
    base_z = sk.z + HL * 0.22
    for side in (1, -1):
        root = Vector((side * HL * 0.18, sk.y - HL * 0.08, base_z))
        tip_beam = Vector((side * spread * 0.18, sk.y - HL * 0.05, base_z + 0.05))
        ellipsoid(bm, (root + tip_beam) / 2, (abs(tip_beam.x - root.x) / 2 + 0.03, 0.05, 0.05), 0)
        # the palm: a broad plate spanned by "out and up" and "forward and up", like an upturned hand
        u = Vector((side * math.cos(math.radians(35)), 0, math.sin(math.radians(35))))
        w = Vector((0, 0.55, 0.83)).normalized()
        nrm = u.cross(w).normalized()
        pc = tip_beam + u * spread * 0.2 + w * HL * 0.12
        palm = bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
        for vt in palm["verts"]:
            vt.co = pc + u * vt.co.x * spread * 0.21 + w * vt.co.y * HL * 0.42 + nrm * vt.co.z * 0.035
        for t in range(8):                 # tines round the palm's outer and upper rim
            a = -0.2 + t * 0.32
            edge = pc + u * math.cos(a) * spread * 0.2 + w * math.sin(a) * HL * 0.4
            d = (u * math.cos(a) + w * math.sin(a)).normalized()
            cone = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.03, radius2=0.004, depth=0.17)
            rot = d.to_track_quat("Z", "Y")
            for vt in cone["verts"]:
                vt.co = rot @ vt.co + edge + d * 0.07
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("antlers", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(material("antler", False, tuple(S["colours"]["antler"])))
    for f in me.polygons:
        f.use_smooth = True
    return ob


def build(S):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P, R, E = skeleton(S)
    me = meta_mesh(P, R, E, ratio=0.07, res=max(0.01, v(S, "body", "withers_height") * 0.012))
    bm = bmesh.new()
    bm.from_mesh(me)
    ob = mirrored(S["id"], me, bm)
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for vt in me.vertices:
        c = colour_of(S, P, vt.co)
        col.data[vt.index].color = (*c, 1.0)
    me.materials.append(material(S["id"] + "_coat"))
    an = antlers(S, P)
    if an:
        an.parent = ob
    json.dump({"points": {k: list(p) for k, p in P.items()}, "edges": E}, open(os.path.join(S["_out"], "skeleton.json"), "w"), indent=1)
    return ob, P


def views(S, ob, out):
    """The shape check (the owner's process): side, front, back at one true scale, the withers-height
    range drawn on, and a 1.75 m person for scale."""
    from PIL import Image, ImageDraw
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.device = "CPU"
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("w")
    w.color = (0.92, 0.93, 0.96)
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
    sc.collection.objects.link(sun)
    # a person for scale: 1.75 m, beside the animal
    H = v(S, "body", "withers_height")
    L = H * v(S, "body", "body_length_to_height")
    pm = bpy.data.meshes.new("person")
    bm = bmesh.new()
    py = -(L * 0.5 + 0.9)                  # beside the animal, behind its tail in the side view
    ellipsoid(bm, (0, py, 0.75), (0.18, 0.14, 0.75), 0, 12, 8)
    ellipsoid(bm, (0, py, 1.63), (0.11, 0.11, 0.12), 0, 12, 8)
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
    tall = max(H * 1.7, 2.0) + 0.3
    vd = os.path.join(out, "views")
    os.makedirs(vd, exist_ok=True)
    shots = []
    for name, pos, wpx in [("side", (12, -0.5, tall / 2), int((L * 2.2 + 2.2) * PX_PER_M)), ("front", (0, 12, tall / 2), int(max(H * 1.6, 1.4) * PX_PER_M)),
                           ("back", (0, -12, tall / 2), int(max(H * 1.6, 1.4) * PX_PER_M))]:
        person.hide_render = name != "side"
        hpx = int(tall * PX_PER_M)
        cam.location = pos
        d = Vector((0, 0, tall / 2)) - Vector(pos)
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        camd.ortho_scale = max(wpx, hpx) / PX_PER_M
        sc.render.resolution_x, sc.render.resolution_y = wpx, hpx
        p = os.path.join(vd, name + ".png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        shots.append((name, p))
    # three-quarter
    person.hide_render = True
    sc.render.resolution_x, sc.render.resolution_y = 700, 560
    camd.type = "PERSP"
    cam.location = (H * 3.2, H * 3.0, H * 1.5)
    cam.rotation_euler = (Vector((0, 0, H * 0.75)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = os.path.join(vd, "three_quarter.png")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    shots.append(("three_quarter", p))
    ims = [Image.open(p).convert("RGB") for _, p in shots]
    rng = S["body"]["withers_height"].get("range", [H, H])
    side = ims[0]
    dr = ImageDraw.Draw(side)
    for z in rng:                          # the measured withers range, on the side view
        y = side.height / 2 - (z - tall / 2) * PX_PER_M
        dr.line([(0, y), (side.width, y)], fill=(200, 60, 60), width=2)
        dr.text((6, y - 14), "withers %.2f m" % z, fill=(160, 30, 30))
    sheet = Image.new("RGB", (sum(i.width for i in ims[:3]) + 20, max(i.height for i in ims[:3]) + ims[3].height + 30), (255, 255, 255))
    x = 0
    for im in ims[:3]:
        sheet.paste(im, (x, 0))
        x += im.width + 10
    sheet.paste(ims[3], (0, max(i.height for i in ims[:3]) + 20))
    ImageDraw.Draw(sheet).text((ims[3].width + 20, max(i.height for i in ims[:3]) + 30), S["name"] + "\nshape check: side, front, back at one scale; a 1.75 m person; withers range in red", fill=(20, 20, 20))
    sheet.save(os.path.join(out, "sheet.png"))
    return os.path.join(out, "sheet.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--out")
    ap.add_argument("--views", action="store_true")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = a.out or os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    S["_out"] = out
    ob, P = build(S)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "blockout.blend")))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    for c in ob.children:
        c.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "blockout.glb")), use_selection=True,
                              export_apply=True, export_vertex_color="ACTIVE")
    dg = bpy.context.evaluated_depsgraph_get()
    tris = sum(sum(len(p.vertices) - 2 for p in o.evaluated_get(dg).data.polygons) for o in [ob] + list(ob.children))
    res = {"subject": a.subject, "triangles": tris, "out": out}
    if a.views:
        res["sheet"] = views(S, ob, out)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
