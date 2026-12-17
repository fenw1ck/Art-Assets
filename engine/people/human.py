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
sys.path.insert(0, HERE)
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
        "neck1": (J["head"] - Vector((0, 0.014, 0.03)), (0.044, 0.042, 0.03)),   # inside the head's own neck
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


def sdf_mesh(name, fn, box, step, tris, material):
    """A mesh from a distance field (engine/people/head_sdf.py): marching cubes, then reduced to about
    `tris` triangles. Built at the head's centre (HC)."""
    import head_sdf as S
    v, f = S.surface(fn, box[0], box[1], step)
    return mesh_from(name, v, f, tris, material)


def mesh_from(name, v, f, tris, material):
    import numpy as np
    me = bpy.data.meshes.new(name)
    me.from_pydata((v + np.array(HC)).tolist(), [], f.tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    dec = ob.modifiers.new("reduce", "DECIMATE")
    dec.ratio = min(1.0, tris / max(1, len(me.polygons)))
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me2
    bpy.data.meshes.remove(me)
    me2.name = name
    me2.materials.clear()
    me2.materials.append(material)
    for poly in me2.polygons:
        poly.use_smooth = True
    return ob


def shape_keys(ob, base_fn, variants):
    """Blend shapes: each vertex moved from the base surface to the variant's (head_sdf.project)."""
    import numpy as np
    import head_sdf as S
    co = np.array([v.co for v in ob.data.vertices]) - np.array(HC)
    on_base = S.project(base_fn, co)
    if ob.data.shape_keys is None:
        ob.shape_key_add(name="Basis")
    for name, fn in variants:
        moved = co + (S.project(fn, co) - on_base)
        sk = ob.shape_key_add(name=name)
        for i, c in enumerate(moved + np.array(HC)):
            sk.data[i].co = Vector(c)


def head():
    """The head as a sculpted field: cranium, brow ridge, cheekbones, jaw and chin, sockets and lids, the
    nose rising between the eyes, the lips' skin, ears (head_sdf.py). Chin and mouth are blend shapes."""
    import head_sdf as S
    ob = sdf_mesh("head", lambda p: S.head(p), S.HEAD_BOX, 0.0011, 9000, bpy.data.materials["skin"])
    base = lambda p: S.head(p)
    shape_keys(ob, base, [("chin_square", lambda p: S.head(p, chin="square")), ("chin_v", lambda p: S.head(p, chin="v")),
                          ("lips_full", lambda p: S.head(p, lip="full")), ("lips_wide", lambda p: S.head(p, lip="wide"))])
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
    """What sits on the sculpted head: eyeballs with iris and pupil (looking ahead, the lids over their
    edges), the lips' colour (their own mesh, just proud of the skin that wraps them), and the brows laid on
    the brow ridge in an arch, thick at the inner end and thinning outward, well above the eye."""
    import numpy as np
    import head_sdf as S
    white, iris, pupil = mat("eye_white", (0.95, 0.94, 0.92), 0.12), mat("iris", (0.35, 0.22, 0.12), 0.08), mat("pupil", (0.02, 0.02, 0.02), 0.05)
    for s in (1, -1):
        side = "r" if s > 0 else "l"
        e = HC + Vector((s * S.EYE[0], S.EYE[1], S.EYE[2]))
        part("eye_" + side, e, (S.EYE_R,) * 3, white, parts, 24, 16)
        part("iris_" + side, e + Vector((0, S.EYE_R - 0.0029, 0)), (0.0083, 0.0031, 0.0083), iris, parts, 20, 10)
        part("pupil_" + side, e + Vector((0, S.EYE_R - 0.0009, 0)), (0.0037, 0.0013, 0.0037), pupil, parts, 14, 8)
        brows(side, s, parts)
    lips = mat("lips", (0.68, 0.38, 0.36), 0.5)
    lo = sdf_mesh("lip_mouth", lambda p: S.lips(p) - 0.0003, S.LIP_BOX, 0.0005, 1600, lips)
    shape_keys(lo, lambda p: S.lips(p) - 0.0003, [("lips_full", lambda p: S.lips(p, "full") - 0.0003),
                                                  ("lips_wide", lambda p: S.lips(p, "wide") - 0.0003)])
    parts.append(lo)


def brows(side, s, parts):
    """A brow as a strip on the skin: along an arch from the inner end (over the inner corner of the eye) to
    a peak two thirds out and down to the outer end; thick inside, thin outside."""
    import numpy as np
    import head_sdf as S
    n = 16
    top, bot = [], []
    for i in range(n):
        t = i / (n - 1)
        x = 0.014 + 0.045 * t
        arch = S.BROW_Z - 0.003 + 0.0070 * math.sin(min(1.0, t / 0.65) * math.pi / 2) - (0.0065 * max(0.0, (t - 0.65) / 0.35) ** 1.5)
        hw = 0.0042 * (1 - t) + 0.0014 * t + 0.0009 * math.sin(t * math.pi)   # bold, so they read from afar
        top.append((x, arch + hw))
        bot.append((x, arch - hw * 0.8))
    pts = np.array([(x, 0.13, z) for x, z in top + bot])
    # lay each point on the skin by marching back from in front of the face, then lift it a hair
    fn = lambda p: S.head(p)
    p = pts.copy()
    for _ in range(60):
        p[:, 1] -= np.maximum(fn(p), 0.0)
    g = S.gradient(fn, p)
    p += 0.0007 * g / np.maximum(S.length(g)[:, None], 1e-9)
    bm = bmesh.new()
    vs = [bm.verts.new(Vector((s * c[0], c[1], c[2])) + HC) for c in p]
    for i in range(n - 1):
        q = (vs[i], vs[i + 1], vs[n + i + 1], vs[n + i])
        bm.faces.new(q if s > 0 else q[::-1])
    me = bpy.data.meshes.new("brow_" + side)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("brow_" + side, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat("brow_" + side, (0.12, 0.09, 0.07)))
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.0008
    for f in me.polygons:
        f.use_smooth = True
    parts.append(ob)


def snap_cut(bm, keep):
    """Cut a mesh along keep(co) == 0 with a clean edge: each vertex just past the line slides along an edge
    onto the line, then every face with no vertex inside is removed."""
    k = {v: keep(v.co) for v in bm.verts}
    moves = {}
    for v in bm.verts:
        if k[v] >= 0:
            continue
        ins = [e.other_vert(v) for e in v.link_edges if k[e.other_vert(v)] > 0]
        if not ins:
            continue
        o = max(ins, key=lambda u: k[u])
        lo, hi = 0.0, 1.0                     # 0 at v (outside), 1 at o (inside)
        for _ in range(24):
            m = (lo + hi) / 2
            lo, hi = (lo, m) if keep(v.co.lerp(o.co, m)) > 0 else (m, hi)
        moves[v] = v.co.lerp(o.co, hi)
    for v, c in moves.items():
        v.co = c
        k[v] = 0.0
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(k[v] for v in f.verts) <= 1e-9], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")


def hair(parts):
    """Hairlines (caps cut to a shape at the forehead) and styles (volumes), each its own mesh."""
    hm = mat("hair", (0.12, 0.08, 0.06), 0.7)

    def cap(name, keep):
        """keep(co) is how far above the hairline a point is (negative: below, cut away). The cut is
        made exactly along the line (blockout.split_along), so the hairline is a clean curve."""
        from blockout import split_along
        bm = bmesh.new()
        import numpy as np
        import head_sdf as S
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=1.0)
        co = np.array([tuple(v.co) for v in bm.verts]) * 0.12 + np.array([0.0, -0.012, 0.02])
        co = S.project(lambda p: S.cranium(p) - 0.0045, co)        # laid over the skull's ball
        for v, c in zip(bm.verts, co):
            v.co = Vector(c) + HC
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        snap_cut(bm, keep)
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

    line = HC.z + 0.068                     # where a round hairline meets the forehead (a third of the face up from the brow)
    back = HC.z - HEAD * 0.32               # the nape

    def base(co, front_z):
        fr = max(0.0, min(1.0, (co.y - HC.y + 0.02) / 0.08))     # 0 at the sides and back, 1 at the front
        z = co.z - (back + (front_z - back) * fr ** 0.6)
        # round the ear: hair stops in an arc over and behind it
        ear = (math.hypot((co.y - HC.y + 0.006) / 0.024, (co.z - HC.z + 0.012) / 0.040) - 1.0) * 0.024
        return min(z, ear) if abs(co.x) > 0.045 else z
    cap("hairline_round", lambda co: base(co, line))
    cap("hairline_widows_peak", lambda co: base(co, line + 0.012 - 0.034 * max(0.0, 1.0 - abs(co.x) / 0.045)))   # drawn back, a V to the brow
    cap("hairline_bangs", lambda co: base(co, HC.z + 0.031 + 0.005 * abs(math.sin(co.x * 140))))       # draped: a fringe to the brow
    # styles: sculpted locks (hair_locks.py); the bangs hairline gets its fringe of locks too
    import numpy as np
    import hair_locks as L
    for n, tris in (("short", 6000), ("bob", 7000), ("long", 8000), ("curls", 8000), ("bun", 6000), ("ponytail", 7000)):
        v, f = L.style(n).surface()
        parts.append(mesh_from("style_" + n, v, f, tris, hm))
    v, f = L.style("fringe").surface()
    fr = mesh_from("fringe", v, f, 2500, hm)
    bang = bpy.data.objects["hairline_bangs"]
    bm = bmesh.new()
    bm.from_mesh(bang.data)
    bm.from_mesh(fr.data)
    bm.to_mesh(bang.data)
    bm.free()
    bpy.data.objects.remove(fr)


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


HEAD_SCALE = 1.2                 # a stylized hero's head: larger, so the face and its expression read
NECK_PIVOT = HC + Vector((0, -0.02, -0.13))


def enlarge(obs):
    """Scale the head, its face parts and hair about the neck (blend shapes too)."""
    for ob in obs:
        me = ob.data
        f = lambda c: NECK_PIVOT + (Vector(c) - NECK_PIVOT) * HEAD_SCALE
        for v in me.vertices:
            v.co = f(v.co)
        if me.shape_keys:
            for kb in me.shape_keys.key_blocks:
                for d in kb.data:
                    d.co = f(d.co)
        for m in ob.modifiers:
            if m.type == "SOLIDIFY":
                m.thickness *= HEAD_SCALE


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    J = joints()
    bd = body(J)
    hd = head()
    parts = []
    face(parts)
    hair(parts)
    enlarge([hd] + parts)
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
        for kb in head_ob.data.shape_keys.key_blocks[1:]:
            kb.value = 1.0 if kb.name in ("chin_" + chin, "lips_" + lips) else 0.0
        for kb in bpy.data.objects["lip_mouth"].data.shape_keys.key_blocks[1:]:
            kb.value = 1.0 if kb.name == "lips_" + lips else 0.0
        bpy.data.materials["hair"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*hcol, 1)
        sc.render.resolution_x, sc.render.resolution_y = 320, 380
        hc = NECK_PIVOT + (HC - NECK_PIVOT) * HEAD_SCALE
        for tag, pos in (("front", (0, 0.9, hc.z)), ("3q", (0.6, 0.66, hc.z + 0.05))):
            cam.location = Vector(pos)
            camd.lens = 85
            cam.rotation_euler = (hc + Vector((0, 0, -0.01)) - cam.location).to_track_quat("-Z", "Y").to_euler()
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
