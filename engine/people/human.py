"""The human figure for Balance (owner, 16 Dec 2026; Balance-RPG docs/characters.md): one body and one rig
for everyone, and a face built from parts so the same parts let the player design their own look.

- Body: blended metaballs from proportions (about 7.5 heads tall, 1.70 m), cut at the centre line and
  mirrored, in an A pose for clean skinning; clothes as regions of the body (shirt, trousers, shoes).
- Head: its own finer mesh. Chin as blend shapes (round is the base; chin_square, chin_v). Eyes, nose,
  mouth and ears placed by Loomis proportions (brow, nose and chin lines equally spaced; the eyes halfway
  down the head). Mouth shapes as blend shapes on the lips (lips_full, lips_wide).
- Hair: hairlines (round, bangs, widows_peak; bald is none) and styles (short, bob, bun, long, curls,
  ponytail) as separate meshes the game shows or hides. Colours (skin, hair, eyes, lips) are set in the game.
- Rig: Godot's humanoid bone names (Hips, Spine, Chest, UpperChest, Neck, Head, Left/Right Shoulder,
  UpperArm, LowerArm, Hand, UpperLeg, LowerLeg, Foot, Toes); automatic weights; idle and walk.

    python3.11 engine/people/human.py [--out engine/out/human] [--views]
"""
import argparse, json, math, os

import bpy, bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
import sys
sys.path.insert(0, os.path.join(HERE, "..", "animals"))
H = 1.70                       # height
HEAD = H / 7.5                 # head height (chin to crown)
HC = Vector((0, 0.012, H - HEAD * 0.52))   # the head's centre (the skull's ball)


def mat(name, col, rough=0.8):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m


def metaballs(points, edges, res=0.012, ratio=0.25):
    """Blended ellipsoids along each bone, with three radii (side, front-back, up), as a decimated mesh."""
    mb = bpy.data.metaballs.new("m")
    mb.resolution = mb.render_resolution = res
    mo = bpy.data.objects.new("m", mb)
    bpy.context.scene.collection.objects.link(mo)
    for a, b in edges:
        pa, ra = points[a]
        pb, rb = points[b]
        pa, pb, ra, rb = Vector(pa), Vector(pb), Vector(ra), Vector(rb)
        n = max(2, int((pb - pa).length / (0.3 * min(min(ra), min(rb)))) + 1)
        for i in range(n):
            t = i / (n - 1)
            r = ra.lerp(rb, t)
            e = mb.elements.new(type="ELLIPSOID")
            e.co = pa.lerp(pb, t)
            e.radius = 1.0
            e.size_x, e.size_y, e.size_z = r.x / 0.575 * 0.8, r.y / 0.575 * 0.8, r.z / 0.575 * 0.8
    dg = bpy.context.evaluated_depsgraph_get()
    raw = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
    bpy.data.objects.remove(mo)
    tmp = bpy.data.objects.new("tmp", raw)
    bpy.context.scene.collection.objects.link(tmp)
    d = tmp.modifiers.new("d", "DECIMATE")
    d.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    return me


# the skeleton's joints (x >= 0 is the figure's right side; it faces +y, so its left is -x)
def joints():
    a = math.radians(42)                  # the A pose: arms 42 degrees down from level
    ad = Vector((math.cos(a), 0, -math.sin(a)))
    sh = Vector((0.175, -0.005, H - HEAD * 1.33))
    el = sh + ad * 0.285
    wr = el + ad * 0.255
    hd = wr + ad * 0.085
    J = {"hips": Vector((0, 0, H * 0.555)), "spine": Vector((0, 0.005, H * 0.62)), "chest": Vector((0, 0.01, H * 0.70)),
         "upper_chest": Vector((0, 0.0, H * 0.78)), "neck": Vector((0, 0.005, H - HEAD * 1.18)), "head": Vector((0, 0.01, H - HEAD * 0.98)),
         "crown": Vector((0, 0.01, H)), "clavicle": Vector((0.03, 0.0, H - HEAD * 1.3)), "shoulder": sh, "elbow": el, "wrist": wr,
         "hand_end": hd, "hip": Vector((0.09, 0, H * 0.53)), "knee": Vector((0.095, 0.01, H * 0.29)), "ankle": Vector((0.095, -0.01, 0.075)),
         "toe": Vector((0.1, 0.11, 0.025)), "toe_end": Vector((0.1, 0.17, 0.02))}
    return J


def body(J):
    P = {
        "pelvis": (J["hips"] + Vector((0, 0, 0.02)), (0.155, 0.1, 0.1)),
        "belly": (J["spine"] + Vector((0, 0.01, 0)), (0.135, 0.095, 0.08)),
        "chest": (J["chest"] + Vector((0, 0.01, 0.01)), (0.155, 0.105, 0.1)),
        "upper": (J["upper_chest"], (0.15, 0.09, 0.07)),
        "neck0": (J["neck"] - Vector((0, 0, 0.02)), (0.052, 0.05, 0.04)),
        "trap": (J["clavicle"] + Vector((0.05, -0.012, 0.015)), (0.075, 0.05, 0.04)),
        "neck1": (J["head"] + Vector((0, 0, 0.01)), (0.045, 0.045, 0.03)),
        "shoulder": (J["shoulder"], (0.055, 0.055, 0.06)),
        "elbow": (J["elbow"], (0.042, 0.044, 0.044)),
        "wrist": (J["wrist"], (0.03, 0.024, 0.03)),
        "hand": (J["hand_end"], (0.04, 0.016, 0.05)),
        "hip": (J["hip"], (0.08, 0.085, 0.09)),
        "knee": (J["knee"], (0.052, 0.055, 0.055)),
        "ankle": (J["ankle"], (0.035, 0.038, 0.035)),
        "toe": (J["toe"], (0.042, 0.06, 0.03)),
    }
    E = [("pelvis", "belly"), ("belly", "chest"), ("chest", "upper"), ("upper", "neck0"), ("neck0", "neck1"),
         ("upper", "trap"), ("trap", "neck0"), ("trap", "shoulder"), ("upper", "shoulder"), ("shoulder", "elbow"), ("elbow", "wrist"), ("wrist", "hand"),
         ("pelvis", "hip"), ("hip", "knee"), ("knee", "ankle"), ("ankle", "toe")]
    me = metaballs(P, E, res=0.011, ratio=0.22)
    bm = bmesh.new()
    bm.from_mesh(me)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("body", me)
    bpy.context.scene.collection.objects.link(ob)
    mir = ob.modifiers.new("Mirror", "MIRROR")
    mir.use_clip = mir.use_mirror_merge = True
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="Mirror")
    for m in [mat("skin", (0.8, 0.6, 0.48)), mat("shirt", (0.55, 0.6, 0.66)), mat("trousers", (0.25, 0.27, 0.32)), mat("shoes", (0.2, 0.14, 0.1))]:
        me.materials.append(m)
    for f in me.polygons:            # clothes as regions: shirt to above the elbow, trousers, shoes
        c = f.center
        if c.z < 0.11:
            f.material_index = 3
        elif c.z < J["hips"].z + 0.04 and abs(c.x) < 0.2:
            f.material_index = 2
        elif c.z < J["neck"].z - 0.02 and (abs(c.x) < 0.2 or (c - J["shoulder"] * Vector((math.copysign(1, c.x), 1, 1))).length < 0.17):
            f.material_index = 1
        f.use_smooth = True
    return ob


def chin_offset(co, kind):
    """How the jaw moves for a chin shape (round is the base): square widens the jaw's corners and flattens
    the chin; V draws the jaw in to a point."""
    d = Vector((0, 0, 0))
    below = (HC.z - 0.015) - co.z           # how far under the cheekbones
    if below <= 0:
        return d
    t = min(1.0, below / (HEAD * 0.42))
    front = max(0.0, co.y - HC.y) / 0.1
    if kind == "square":
        d.x = co.x * 0.22 * t * (1.0 - 0.3 * t)
        d.z = 0.012 * t * t * front * (1 if co.z < HC.z - HEAD * 0.4 else 0)
        d.y = -0.006 * t * front
    elif kind == "v":
        d.x = -co.x * 0.32 * t
        d.y = 0.008 * t * t * front
        d.z = -0.008 * t * t * front
    return d


def head():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=20, radius=1.0)
    for v in bm.verts:              # the skull's ball and the jaw below it (Loomis)
        x, y, z = v.co
        sx, sy, sz = 0.074, 0.093, HEAD * 0.5
        if z < 0:                   # the jaw narrows to the chin
            t = -z
            sx *= 1.0 - 0.38 * t * t
            sy *= 1.0 - 0.12 * t
        if y > 0.4 and -0.2 < z < 0.25:   # the face is flatter than the skull's back
            sy *= 0.96
        v.co = Vector((x * sx, y * sy, z * sz)) + HC
    me = bpy.data.meshes.new("head")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("head", me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(bpy.data.materials["skin"])
    for f in me.polygons:
        f.use_smooth = True
    ob.shape_key_add(name="Basis")
    for kind in ("square", "v"):
        sk = ob.shape_key_add(name="chin_" + kind)
        for i, v in enumerate(me.vertices):
            sk.data[i].co = v.co + chin_offset(v.co, kind)
    return ob


def part(name, center, radii, material, parent_list, u=12, v=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1.0)
    for vt in bm.verts:
        vt.co = Vector((vt.co.x * radii[0], vt.co.y * radii[1], vt.co.z * radii[2])) + Vector(center)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(material)
    for f in me.polygons:
        f.use_smooth = True
    parent_list.append(ob)
    return ob


def face(parts):
    """Eyes, nose, mouth and ears by Loomis: the eye line halfway down the head, the nose line a third of
    the way from the brow to the chin and the mouth a third under that."""
    brow = HC.z + HEAD * 0.08
    chin = HC.z - HEAD * 0.5
    nose_z = brow - (brow - chin) / 3.0
    mouth_z = nose_z - (nose_z - chin) * 0.4
    eye_z = HC.z - HEAD * 0.0
    white, iris = mat("eye_white", (0.95, 0.94, 0.92), 0.3), mat("iris", (0.35, 0.22, 0.12), 0.3)
    for s in (1, -1):
        part("eye_%s" % ("r" if s > 0 else "l"), (s * 0.031, HC.y + 0.072, eye_z), (0.013, 0.01, 0.009), white, parts)
        part("iris_%s" % ("r" if s > 0 else "l"), (s * 0.031, HC.y + 0.0815, eye_z), (0.0062, 0.0015, 0.0062), iris, parts, 10, 6)
        part("ear_%s" % ("r" if s > 0 else "l"), (s * 0.076, HC.y - 0.005, eye_z - 0.01), (0.009, 0.018, 0.03), bpy.data.materials["skin"], parts)
        part("brow_%s" % ("r" if s > 0 else "l"), (s * 0.032, HC.y + 0.083, brow - 0.006), (0.017, 0.004, 0.0035), mat("brow_" + ("r" if s > 0 else "l"), (0.12, 0.09, 0.07)), parts, 10, 4)
    part("nose", (0, HC.y + 0.09, nose_z + 0.004), (0.0115, 0.013, 0.015), bpy.data.materials["skin"], parts)
    lips = mat("lips", (0.68, 0.38, 0.36), 0.5)
    up = part("lip_upper", (0, HC.y + 0.085, mouth_z + 0.0035), (0.019, 0.006, 0.004), lips, parts, 14, 6)
    lo = part("lip_lower", (0, HC.y + 0.084, mouth_z - 0.004), (0.017, 0.007, 0.005), lips, parts, 14, 6)
    for lip in (up, lo):           # mouth shapes as blend shapes: full and wide
        lip.shape_key_add(name="Basis")
        full = lip.shape_key_add(name="lips_full")
        wide = lip.shape_key_add(name="lips_wide")
        c = Vector(lip.data.vertices[0].co) * 0
        for v in lip.data.vertices:
            c += v.co
        c /= len(lip.data.vertices)
        for i, v in enumerate(lip.data.vertices):
            d = v.co - c
            full.data[i].co = c + Vector((d.x, d.y * 1.3, d.z * 1.7))
            wide.data[i].co = c + Vector((d.x * 1.35, d.y, d.z * 0.85))


def hair(parts):
    """Hairlines (caps cut to a shape at the forehead) and styles (volumes), each its own mesh."""
    hm = mat("hair", (0.12, 0.08, 0.06), 0.7)

    def cap(name, keep):
        """keep(co) is how far above the hairline a point is (negative: below, cut away). The cut is
        made exactly along the line (blockout.split_along), so the hairline is a clean curve."""
        from blockout import split_along
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=30, radius=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x * 0.081, v.co.y * 0.1, v.co.z * HEAD * 0.53)) + HC + Vector((0, -0.004, 0.006))
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        split_along(bm, keep)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if keep(v.co) < -1e-6], context="VERTS")
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(hm)
        sol = ob.modifiers.new("thick", "SOLIDIFY")
        sol.thickness = 0.006
        for f in me.polygons:
            f.use_smooth = True
        parts.append(ob)
        return ob

    line = HC.z + HEAD * 0.2                # where a round hairline meets the forehead
    back = HC.z - HEAD * 0.32               # the nape

    def base(co, front_z):
        fr = max(0.0, min(1.0, (co.y - HC.y + 0.02) / 0.08))     # 0 at the sides and back, 1 at the front
        return co.z - (back + (front_z - back) * fr ** 0.6)
    cap("hairline_round", lambda co: base(co, line))
    cap("hairline_widows_peak", lambda co: base(co, line + 0.028 - 0.055 * max(0.0, 1.0 - abs(co.x) / 0.05)))   # drawn back, a V to the brow
    cap("hairline_bangs", lambda co: base(co, HC.z + HEAD * 0.015 + 0.007 * abs(math.sin(co.x * 140))))       # draped: a fringe to the brow
    # styles: volumes over the cap
    part("style_bob", HC + Vector((0, -0.012, -0.02)), (0.1, 0.11, 0.1), hm, parts, 20, 12)
    part("style_bun", HC + Vector((0, -0.07, HEAD * 0.42)), (0.045, 0.045, 0.045), hm, parts)
    part("style_long", HC + Vector((0, -0.05, -0.16)), (0.095, 0.05, 0.2), hm, parts, 16, 12)
    # curls: a cloud of small round curls on a shell round the head, the face left open
    curls = bmesh.new()
    n = 0
    for i in range(140):
        u = math.acos(1 - 2 * (i + 0.5) / 140)
        a = math.pi * (1 + 5 ** 0.5) * i
        dv = Vector((math.sin(u) * math.cos(a), math.sin(u) * math.sin(a), math.cos(u)))
        c = HC + Vector((dv.x * 0.115, dv.y * 0.12, dv.z * 0.12 + 0.03))
        if c.y > HC.y + 0.03 and c.z < HC.z + HEAD * 0.2:
            continue
        rr = 0.03
        r = bmesh.ops.create_icosphere(curls, subdivisions=2, radius=rr)
        for vt in r["verts"]:
            vt.co += c
        n += 1
    cm = bpy.data.meshes.new("style_curls")
    curls.to_mesh(cm)
    curls.free()
    co_ob = bpy.data.objects.new("style_curls", cm)
    bpy.context.scene.collection.objects.link(co_ob)
    cm.materials.append(hm)
    for f in cm.polygons:
        f.use_smooth = True
    parts.append(co_ob)
    part("style_ponytail", HC + Vector((0, -0.11, -0.06)), (0.03, 0.035, 0.11), hm, parts)
    # the bob and long volumes leave the face open: cut away what would cover it
    for n in ("style_bob", "style_long"):
        ob = bpy.data.objects[n]
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        face_cut = [v for v in bm.verts if v.co.y > HC.y + 0.035 and v.co.z < HC.z + HEAD * 0.18]
        bmesh.ops.delete(bm, geom=face_cut, context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()


def armature(J):
    ad = bpy.data.armatures.new("rig")
    arm = bpy.data.objects.new("rig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, a, b, parent=None):
        e = ad.edit_bones.new(name)
        e.head, e.tail = Vector(a), Vector(b)
        if parent:
            e.parent = ad.edit_bones[parent]
            e.use_connect = (e.parent.tail - e.head).length < 1e-4
        return e
    bone("Hips", J["hips"], J["spine"])
    bone("Spine", J["spine"], J["chest"], "Hips")
    bone("Chest", J["chest"], J["upper_chest"], "Spine")
    bone("UpperChest", J["upper_chest"], J["neck"], "Chest")
    bone("Neck", J["neck"], J["head"], "UpperChest")
    bone("Head", J["head"], J["crown"], "Neck")
    for side, s in (("Right", 1), ("Left", -1)):     # facing +y, the figure's left is -x
        m = Vector((s, 1, 1))
        bone(side + "Shoulder", J["clavicle"] * m, J["shoulder"] * m, "UpperChest")
        bone(side + "UpperArm", J["shoulder"] * m, J["elbow"] * m, side + "Shoulder")
        bone(side + "LowerArm", J["elbow"] * m, J["wrist"] * m, side + "UpperArm")
        bone(side + "Hand", J["wrist"] * m, J["hand_end"] * m, side + "LowerArm")
        bone(side + "UpperLeg", J["hip"] * m, J["knee"] * m, "Hips")
        bone(side + "LowerLeg", J["knee"] * m, J["ankle"] * m, side + "UpperLeg")
        bone(side + "Foot", J["ankle"] * m, J["toe"] * m, side + "LowerLeg")
        bone(side + "Toes", J["toe"] * m, J["toe_end"] * m, side + "Foot")
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def animate(arm):
    """Idle (breathing) and walk (one second a cycle: legs swing, arms counter)."""
    arm.animation_data_create()
    pb = arm.pose.bones
    for b in pb:
        b.rotation_mode = "XYZ"

    def key(name, frame, rx=0.0, ry=0.0, rz=0.0):
        b = pb[name]
        b.rotation_euler = (rx, ry, rz)
        b.keyframe_insert("rotation_euler", frame=frame)

    def action(name, fn, frames):
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        for b in pb:
            b.rotation_euler = (0, 0, 0)
        fn()
        tr = arm.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, act)
        arm.animation_data.action = None
    def idle():
        for f, a in ((1, 0.0), (31, 0.03), (61, 0.0)):
            key("Chest", f, a)
            key("Head", f, -a * 0.5)
            for s in ("Left", "Right"):
                key(s + "UpperArm", f, 0, 0, a * 0.5 * (1 if s == "Right" else -1))
    def walk():
        for f, p in ((1, 0.0), (8, 0.5), (16, 1.0), (23, 1.5), (31, 2.0)):
            sw = math.sin(p * math.pi)
            for s, sg in (("Left", 1), ("Right", -1)):
                key(s + "UpperLeg", f, 0.45 * sw * sg)
                key(s + "LowerLeg", f, -0.5 * max(0.0, -sw * sg) - 0.05)
                key(s + "Foot", f, 0.15 * sw * sg)
                key(s + "UpperArm", f, -0.35 * sw * sg)
                key(s + "LowerArm", f, -0.25)
            key("Hips", f, 0, 0, 0.05 * sw)
            key("Chest", f, 0, 0, -0.07 * sw)
    action("idle", idle, 61)
    action("walk", walk, 31)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    J = joints()
    bd = body(J)
    hd = head()
    parts = []
    face(parts)
    hair(parts)
    arm = armature(J)
    for o in bpy.data.objects:
        o.select_set(False)
    bd.select_set(True)
    hd.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")          # automatic (heat) weights
    for ob in parts:                                          # face parts and hair ride on the head bone
        ob.parent = arm
        ob.parent_type = "BONE"
        ob.parent_bone = "Head"
        hb = arm.data.bones["Head"]          # bone parents sit at the bone's tail: keep the part where it is
        ob.matrix_parent_inverse = (arm.matrix_world @ hb.matrix_local @ Matrix.Translation((0, hb.length, 0))).inverted()
    animate(arm)
    for n in ("hairline_widows_peak", "hairline_bangs", "style_bob", "style_bun", "style_long", "style_curls", "style_ponytail"):
        bpy.data.objects[n].hide_render = False
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "human.blend")))
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "human.glb")), use_selection=True,
                              export_apply=False, export_animations=True, export_morph=True, export_nla_strips=True)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    return {"triangles": tris, "parts": sorted(o.name for o in parts), "bones": [b.name for b in arm.data.bones]}


def views(out, combos):
    """Faces from parts: each combo shown on the head, front and three-quarter."""
    from PIL import Image, ImageDraw
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.device = "CPU"
    w = bpy.data.worlds.new("w")
    w.color = (0.85, 0.86, 0.9)
    sc.world = w
    for rot in ((50, 10, 30), (60, 0, -120)):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = 3.0 if rot[2] > 0 else 1.2
        sun.rotation_euler = tuple(math.radians(r) for r in rot)
        sc.collection.objects.link(sun)
    camd = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    head_ob = bpy.data.objects["head"]
    tiles = []
    vd = os.path.join(out, "views")
    os.makedirs(vd, exist_ok=True)
    allp = [o for o in bpy.data.objects if o.name.startswith(("hairline_", "style_"))]
    for k, (hl, st, chin, lips, hcol) in enumerate(combos):
        for o in allp:
            o.hide_render = o.name not in ("hairline_" + hl, "style_" + st)
        for kb in head_ob.data.shape_keys.key_blocks[1:]:
            kb.value = 1.0 if kb.name == "chin_" + chin else 0.0
        for n in ("lip_upper", "lip_lower"):
            for kb in bpy.data.objects[n].data.shape_keys.key_blocks[1:]:
                kb.value = 1.0 if kb.name == "lips_" + lips else 0.0
        bpy.data.materials["hair"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hcol, 1)
        sc.render.resolution_x, sc.render.resolution_y = 320, 380
        for tag, pos in (("front", (0, 0.75, HC.z)), ("3q", (0.5, 0.55, HC.z + 0.05))):
            cam.location = Vector(pos)
            camd.lens = 85
            cam.rotation_euler = (HC + Vector((0, 0, -0.01)) - cam.location).to_track_quat("-Z", "Y").to_euler()
            p = os.path.join(vd, "face_%d_%s.png" % (k, tag))
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            tiles.append((p, "%s / %s / chin %s / lips %s" % (hl, st, chin, lips)))
    # the whole figure, front and side
    for o in allp:
        o.hide_render = o.name not in ("hairline_round", "style_short")
    sc.render.resolution_x, sc.render.resolution_y = 420, 760
    camd.type = "ORTHO"
    camd.ortho_scale = 1.95
    for tag, pos in (("body_front", (0, 6, H / 2)), ("body_side", (6, 0, H / 2))):
        cam.location = Vector(pos)
        cam.rotation_euler = (Vector((0, 0, H / 2)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(vd, tag + ".png")
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        tiles.append((p, tag))
    ims = [(Image.open(p).convert("RGB"), t) for p, t in tiles]
    faces = ims[:-2]
    cols = 6
    rows = (len(faces) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 330 + 2 * 430, max(rows * 410, 780)), (255, 255, 255))
    dr = ImageDraw.Draw(sheet)
    for i, (im, t) in enumerate(faces):
        x, y = (i % cols) * 330, (i // cols) * 410
        sheet.paste(im, (x, y))
        if i % 2 == 0:
            dr.text((x + 4, y + 384), t, fill=(20, 20, 20))
    for j, (im, t) in enumerate(ims[-2:]):
        sheet.paste(im, (cols * 330 + j * 430, 0))
    sheet.save(os.path.join(out, "sheet.png"))
    return os.path.join(out, "sheet.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "..", "out", "human"))
    ap.add_argument("--views", action="store_true")
    a = ap.parse_args()
    res = build(a.out)
    if a.views:
        combos = [("round", "short", "round", "none", (0.12, 0.08, 0.06)), ("bangs", "bob", "v", "full", (0.55, 0.32, 0.15)),
                  ("widows_peak", "short", "square", "wide", (0.05, 0.04, 0.04)), ("round", "curls", "round", "full", (0.08, 0.06, 0.05)),
                  ("round", "bun", "v", "none", (0.75, 0.6, 0.35)), ("bangs", "long", "round", "wide", (0.35, 0.12, 0.06)),
                  ("round", "ponytail", "square", "full", (0.2, 0.14, 0.1)), ("bald", "none", "square", "none", (0, 0, 0)),
                  ("widows_peak", "long", "v", "full", (0.6, 0.58, 0.55))]
        res["sheet"] = views(a.out, combos)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
