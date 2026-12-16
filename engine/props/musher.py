"""The musher for the Crystal dogsledding game (owner, 15 Dec 2026), built and rigged in Blender and
exported as glTF for Godot.

A stylized musher to match the huskies: mukluks, snow pants, a long kuspuk with a fur-ruffed hood, and
thin inner gloves (the giant outer mittens stay on the sled's handlebar; engine/props/sledding.py).
Feet apart, one on each runner (0.54 m), hands forward on the handlebar. Each part rides one bone.

Actions (looping where it makes sense):
  ride   standing on the runners, knees soft, a little bob
  duck   crouched low under a branch, head down, hands still on the bar
  run    running behind the sled holding the handlebar (taking weight off uphill)
  work   at the cook stop: stooped, arms working a shovel's rhythm

Blender +Y is forward (glTF -Z, Godot's forward), Z up, metres; origin between the feet on the board.

    python3.11 engine/props/musher.py
"""
import math, os, sys
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sledding import mat, srgb, OUT


def ellipsoid(bm, c, r, mi, u=12, v=8):
    c = Vector(c)
    rows = []
    for j in range(1, v):
        t = math.pi * j / v
        rows.append([bm.verts.new(c + Vector((math.sin(t) * math.cos(2 * math.pi * i / u) * r[0],
                                                math.sin(t) * math.sin(2 * math.pi * i / u) * r[1],
                                                math.cos(t) * r[2]))) for i in range(u)])
    top, bot = bm.verts.new(c + Vector((0, 0, r[2]))), bm.verts.new(c - Vector((0, 0, r[2])))
    faces = []
    for i in range(u):
        faces.append(bm.faces.new((top, rows[0][i], rows[0][(i + 1) % u])))
        faces.append(bm.faces.new((bot, rows[-1][(i + 1) % u], rows[-1][i])))
    for A, B in zip(rows, rows[1:]):
        for i in range(u):
            faces.append(bm.faces.new((A[i], B[i], B[(i + 1) % u], A[(i + 1) % u])))
    for f in faces:
        f.material_index = mi
    return faces


def limb(bm, a, b, ra, rb, mi, sides=10):
    """A tapered capsule from a to b."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    x = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))).normalized()
    y = d.cross(x)
    faces = []
    rings = []
    for k in range(5):
        t = k / 4
        p = a.lerp(b, t)
        r = ra + (rb - ra) * t
        rings.append([bm.verts.new(p + (x * math.cos(2 * math.pi * i / sides) + y * math.sin(2 * math.pi * i / sides)) * r)
                      for i in range(sides)])
    for A, B in zip(rings, rings[1:]):
        for i in range(sides):
            faces.append(bm.faces.new((A[i], A[(i + 1) % sides], B[(i + 1) % sides], B[i])))
    for f in faces:
        f.material_index = mi
    faces += ellipsoid(bm, a, (ra, ra, ra), mi, 8, 5) + ellipsoid(bm, b, (rb, rb, rb), mi, 8, 5)
    for f in faces:
        f.material_index = mi
    return faces


# joints (standing on the runners, hands on the handlebar 0.25 m ahead of the feet, at hip height)
J = {"hips": (0, 0, 0.95), "chest": (0, 0.03, 1.3), "neck": (0, 0.04, 1.5), "head": (0, 0.05, 1.62),
     "shoulder.L": (0.2, 0.03, 1.42), "elbow.L": (0.25, 0.2, 1.18), "hand.L": (0.25, 0.3, 1.0),
     "hip.L": (0.12, 0, 0.93), "knee.L": (0.22, 0.06, 0.5), "ankle.L": (0.27, 0.0, 0.09), "toe.L": (0.27, 0.16, 0.04)}
for k in list(J):
    if k.endswith(".L"):
        x, y, z = J[k]
        J[k[:-2] + ".R"] = (-x, y, z)
BONES = [("hips", "hips", "chest", None), ("chest", "chest", "neck", "hips"), ("head", "neck", "head", "chest")]
for s in ("L", "R"):
    BONES += [("upperarm." + s, "shoulder." + s, "elbow." + s, "chest"), ("forearm." + s, "elbow." + s, "hand." + s, "upperarm." + s),
              ("thigh." + s, "hip." + s, "knee." + s, "hips"), ("shin." + s, "knee." + s, "ankle." + s, "thigh." + s),
              ("foot." + s, "ankle." + s, "toe." + s, "shin." + s)]


def build():
    kuspuk = mat("kuspuk", srgb("#1f6f78"), 0.85)
    trim = mat("kuspuk_trim", srgb("#e8b437"), 0.8)
    ruff = mat("fur_ruff", srgb("#cdb38a"), 1.0)
    pants = mat("snow_pants", srgb("#23232a"), 0.8)
    boots = mat("mukluks", srgb("#7a5235"), 0.9)
    gloves = mat("inner_gloves", srgb("#3a3a40"), 0.8)
    skin = mat("face", srgb("#e7b99a"), 0.7)
    dark = mat("eyes_dark", srgb("#1a1414"), 0.5)
    mats = [kuspuk, trim, ruff, pants, boots, gloves, skin, dark]
    bm = bmesh.new()
    parts = {}      # bone -> faces

    def add(bone, faces):
        parts.setdefault(bone, []).extend(faces)
    V = {k: Vector(v) for k, v in J.items()}
    # body: a long kuspuk over the hips, a trim band at its hem
    add("hips", ellipsoid(bm, (0, 0.0, 1.0), (0.23, 0.18, 0.22), 0, 14, 9))
    add("chest", ellipsoid(bm, (0, 0.03, 1.3), (0.25, 0.19, 0.24), 0, 14, 9))
    add("hips", ellipsoid(bm, (0, 0.0, 0.82), (0.24, 0.19, 0.06), 1, 14, 5))
    # head: face, hood, the fur ruff round the face, two dark eyes
    add("head", ellipsoid(bm, (0, 0.06, 1.62), (0.1, 0.1, 0.12), 6))
    add("head", ellipsoid(bm, (0, 0.0, 1.65), (0.15, 0.15, 0.16), 0, 12, 8))
    ring = []
    for i in range(14):
        a = 2 * math.pi * i / 14
        ring += ellipsoid(bm, (math.cos(a) * 0.12, 0.12, 1.62 + math.sin(a) * 0.14), (0.05, 0.04, 0.05), 2, 6, 4)
    add("head", ring)
    for sx in (-1, 1):
        add("head", ellipsoid(bm, (sx * 0.035, 0.155, 1.64), (0.014, 0.008, 0.018), 7, 6, 4))
    for s in ("L", "R"):
        add("upperarm." + s, limb(bm, V["shoulder." + s], V["elbow." + s], 0.075, 0.065, 0))
        add("forearm." + s, limb(bm, V["elbow." + s], V["hand." + s] - (V["hand." + s] - V["elbow." + s]).normalized() * 0.05, 0.065, 0.058, 0))
        add("forearm." + s, ellipsoid(bm, V["hand." + s], (0.045, 0.06, 0.04), 5, 8, 5))          # the inner glove
        add("thigh." + s, limb(bm, V["hip." + s], V["knee." + s], 0.1, 0.08, 3))
        add("shin." + s, limb(bm, V["knee." + s], V["ankle." + s] + Vector((0, 0, 0.08)), 0.08, 0.07, 3))
        add("foot." + s, ellipsoid(bm, (V["ankle." + s].x, 0.06, 0.07), (0.07, 0.15, 0.07), 4, 10, 6))   # mukluk
        add("shin." + s, ellipsoid(bm, (V["ankle." + s].x, 0.0, 0.2), (0.085, 0.085, 0.07), 2, 8, 5))  # fur cuff
    me = bpy.data.meshes.new("musher")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    face_bone = {}
    for bone, fs in parts.items():
        for f in fs:
            face_bone[f.index] = bone
    bm.to_mesh(me)
    for m_ in mats:
        me.materials.append(m_)
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("musher", me)
    bpy.context.scene.collection.objects.link(ob)
    # armature
    ad = bpy.data.armatures.new("musher_rig")
    arm = bpy.data.objects.new("musher_rig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for n, h, t, par in BONES:
        b = ad.edit_bones.new(n)
        b.head, b.tail = V[h], V[t]
        b.align_roll(Vector((0, 0, 1)) if abs((V[t] - V[h]).normalized().z) < 0.9 else Vector((0, 1, 0)))
        if par:
            b.parent = eb[par]
        eb[n] = b
    bpy.ops.object.mode_set(mode="OBJECT")
    groups = {n: ob.vertex_groups.new(name=n) for n, *_ in BONES}
    for p in me.polygons:
        groups[face_bone[p.index]].add(list(p.vertices), 1.0, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    ob.parent = arm
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return ob, arm


def key(pb, f, rx=0.0, ry=0.0, rz=0.0):
    pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    pb.keyframe_insert("rotation_euler", frame=f)


def actions(arm):
    P = arm.pose.bones
    out = {}
    for name, frames in (("ride", 24), ("duck", 2), ("run", 16), ("work", 24)):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data_create().action = act
        out[name] = act
        for f in range(frames + 1):
            w = 2 * math.pi * f / frames
            fr = f + 1
            P["hips"].location = (0, 0, 0)   # the hips bone points up: its Y is up
            if name == "ride":           # knees soft, a little bob with the trail
                b = math.sin(w)
                P["hips"].location = (0, -0.03 + 0.012 * b, 0)   # the hips bone points up: its Y is up
                key(P["hips"], fr, 4)
                for s in ("L", "R"):
                    key(P["thigh." + s], fr, 10 + 2 * b)
                    key(P["shin." + s], fr, -16 - 3 * b)
                    key(P["foot." + s], fr, 6)
            elif name == "duck":         # crouched low, head down, hands still forward
                P["hips"].location = (0, -0.38, 0)   # the hips bone points up: its Y is up
                key(P["hips"], fr, 38)
                key(P["chest"], fr, 30)
                key(P["head"], fr, -20)
                for s in ("L", "R"):
                    key(P["upperarm." + s], fr, -30)
                    key(P["forearm." + s], fr, 25)
                    key(P["thigh." + s], fr, 80)
                    key(P["shin." + s], fr, -110)
                    key(P["foot." + s], fr, 30)
            elif name == "run":          # running behind the sled, holding the bar
                P["hips"].location = (0, -0.06 + 0.04 * abs(math.sin(w)), 0)   # the hips bone points up: its Y is up
                key(P["hips"], fr, 14)
                for s, ph in (("L", 0.0), ("R", math.pi)):
                    a = math.sin(w + ph)
                    key(P["thigh." + s], fr, 15 + 35 * a)
                    key(P["shin." + s], fr, -20 - 45 * max(0.0, -math.cos(w + ph)))
                    key(P["foot." + s], fr, 10)
                    key(P["upperarm." + s], fr, 10)
            else:                        # work: stooped, shovelling
                b = math.sin(w)
                P["hips"].location = (0, -0.12, 0)   # the hips bone points up: its Y is up
                key(P["hips"], fr, 20)
                key(P["chest"], fr, 25 + 10 * b)
                for s in ("L", "R"):
                    key(P["upperarm." + s], fr, -10 + 25 * b)
                    key(P["forearm." + s], fr, 30)
                    key(P["thigh." + s], fr, 25)
                    key(P["shin." + s], fr, -35)
            P["hips"].keyframe_insert("location", frame=fr)
            if name != "run":            # feet stay on the board: lift or lower the hips to suit
                bpy.context.scene.frame_set(fr)
                bpy.context.view_layer.update()
                low = min((arm.matrix_world @ P["foot." + s].head).z for s in ("L", "R"))
                P["hips"].location.y += J["ankle.L"][2] - low
                P["hips"].keyframe_insert("location", frame=fr)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob, arm = build()
    acts = actions(arm)
    arm.animation_data.action = acts["ride"]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "musher.glb"), use_selection=True, export_animations=True)
    if "--no-preview" in sys.argv:
        return
    from PIL import Image, ImageDraw
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.66, 0.78, 1)
    sc.world = world
    bpy.ops.mesh.primitive_plane_add(size=20)
    bpy.context.object.data.materials.append(mat("ground", srgb("#eef1fa"), 0.5))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), 0, math.radians(35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.lens = 45
    cells = []
    for name, f in (("ride", 1), ("duck", 1), ("run", 1), ("run", 9), ("work", 6)):
        arm.animation_data.action = acts[name]
        sc.frame_set(f)
        for vn, pos in (("3/4", (2.4, 2.2, 1.6)), ("behind", (0.6, -3.2, 1.9))):
            cam.location = pos
            cam.rotation_euler = (Vector((0, 0.05, 0.85)) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            fp = os.path.join(OUT, f"musher-{name}-{f}-{len(cells)}.png")
            sc.render.resolution_x, sc.render.resolution_y = 260, 320
            sc.render.filepath = fp
            bpy.ops.render.render(write_still=True)
            cells.append((f"{name} ({vn})", fp))
    sheet = Image.new("RGB", (5 * 266, 2 * 340), "white")
    d = ImageDraw.Draw(sheet)
    for i, (lb, fp) in enumerate(cells):
        x, y = (i // 2) * 266, (i % 2) * 340
        sheet.paste(Image.open(fp).convert("RGB"), (x, y + 18))
        d.text((x + 4, y + 3), lb, fill=(20, 20, 20))
    sheet.save(os.path.join(OUT, "musher.png"))
    print(os.path.join(OUT, "musher.png"))


if __name__ == "__main__":
    main()
