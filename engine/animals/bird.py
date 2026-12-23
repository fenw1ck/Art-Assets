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


FAMILY_POSTURE = {"penguin": "upright", "seabird": "level", "woodpecker": "cling"}


def skeleton(S, pose):
    """By family (research/subjects/birds/_birds.md, Families by silhouette): penguins stand upright, seabirds
    are level, woodpeckers cling upright to a trunk, propped on their tails."""
    if S.get("family") == "woodpecker":
        return _cling(S)
    return _skeleton(S, pose)


def _cling(S):
    """A woodpecker on a trunk (the trunk's face at y = 0, in front of the bird): the level skeleton pitched
    up, the feet gripping the bark, the stiff tail braced against it below, the head held out from it."""
    import copy
    T = copy.deepcopy(S)
    T["posture"] = "level"
    P, R, E, W = _skeleton(T, "stand")
    pivot = Vector(P["hip"])
    ang = math.radians(58)
    for n in P:
        q = Vector(P[n]) - pivot
        q = Vector((q.x, q.y * math.cos(ang) - q.z * math.sin(ang), q.y * math.sin(ang) + q.z * math.cos(ang)))
        P[n] = tuple(q + pivot)
    front = max(P[n][1] + R[n][1] for n in ("chest", "belly"))
    lowest = min(P[n][2] - R[n][1] for n in P)
    shift = Vector((0, -front - 0.01, 0.35 - lowest))    # the trunk's face at y = 0; clinging 35 cm up it
    for n in P:
        P[n] = tuple(Vector(P[n]) + shift)
    hc = Vector(P["head"])                 # the head turned back level, the bill at the bark
    hr, bl = v(S, "head", "radius"), v(S, "head", "bill_length")
    P["bill0"] = tuple(hc + Vector((0, hr * 0.9, -hr * 0.1)))
    P["bill1"] = tuple(hc + Vector((0, hr * 0.9 + bl * 0.85, -hr * 0.12)))
    P["bill2"] = tuple(hc + Vector((0, hr * 0.9 + bl, -hr * 0.16)))
    hip = Vector(P["hip"])
    P["knee"] = tuple(hip + Vector((0.005, 0.03, -0.02)))
    P["ankle"] = tuple(hip + Vector((0.01, 0.05, -0.035)))
    P["toe"] = (P["ankle"][0], -0.004, P["ankle"][2] - 0.01)          # gripping the bark
    t1 = Vector(P["tail1"])
    P["tail1"] = (t1.x, -0.006, t1.z)                                 # the tail braced on the trunk
    if v(S, "head", "crest") > 0:                                     # the crest, swept back
        hc = Vector(P["head"])
        hr = v(S, "head", "radius")
        P["crest"] = tuple(hc + Vector((0, -hr * 0.9, hr * 0.7)))
        R["crest"] = (hr * 0.35, hr * 0.3)
        E.append(("head", "crest"))
    return P, R, E, W


def _skeleton(S, pose):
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
    S.setdefault("posture", FAMILY_POSTURE.get(S.get("family", ""), "level"))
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
    if pose == "glide":                    # in flight the legs trail back under the tail
        pt("knee", (g * 0.4, -L * 0.16, hb - d * 0.55), (0.02, 0.022), "hip")
        pt("ankle", (g * 0.35, -L * 0.3, hb - d * 0.45), (0.012, 0.012), "knee")
        pt("toe", (g * 0.3, -L * 0.3 - foot, hb - d * 0.4), (foot * 0.3, 0.007), "ankle")
        return P, R, E, W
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
    if "crest" in P and (p - Vector(P["crest"])).length < hr * 0.7:
        return C.get("crest", C["head"])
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
        if S["posture"] != "upright":     # folded against the body: only the upper side shows
            return C["wing_top"]
        return C["wing_top"] if abs(co.x) >= P[near][0] else C["wing_under"]     # a flipper: dark outside, pale inside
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


# --- the rig and its animations -----------------------------------------------------------------------
def bones_for(S, pose):
    """(name, from point, to point, parent) on the centre line, and per side (_R at +x, _L mirrored)."""
    if S["posture"] == "upright":
        mid = [("Hips", "rump", "belly", None), ("Spine", "belly", "chest", "Hips"), ("Neck", "chest", "neck", "Spine"),
               ("Head", "neck", "head", "Neck"), ("Bill", "bill0", "bill1", "Head"), ("Tail", "tail0", "tail1", "Hips")]
        side = [("Flipper", "shoulder", "wingmid", "Spine"), ("FlipperTip", "wingmid", "wingtip", "Flipper"),
                ("Leg", "hip", "ankle", "Hips"), ("Foot", "ankle", "toe", "Leg")]
        return mid, side
    mid = [("Hips", "rump", "belly", None), ("Spine", "belly", "chest", "Hips"), ("Neck", "neck0", "neck1", "Spine"),
           ("Head", "neck1", "head", "Neck"), ("Bill", "bill0", "bill2", "Head"), ("Tail", "tail0", "tail1", "Hips")]
    legs = [("Thigh", "hip", "knee", "Hips"), ("Shin", "knee", "ankle", "Thigh"), ("Foot", "ankle", "toe", "Shin")]
    if pose == "glide":
        return mid, [("Arm", "shoulder", "elbow", "Spine"), ("Forearm", "elbow", "wrist", "Arm"), ("Hand", "wrist", "wingtip", "Forearm")] + legs
    return mid, [("Wing", "shoulder", "wrist", "Spine"), ("Primaries", "wrist", "wingtip", "Wing")] + legs


def rig(S, ob, P, pose):
    mid, side = bones_for(S, pose)
    ad = bpy.data.armatures.new(S["id"] + "_rig")
    arm = bpy.data.objects.new(S["id"] + "_rig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    made = {}

    def bone(name, a, b, parent):
        e = ad.edit_bones.new(name)
        e.head, e.tail = Vector(a), Vector(b)
        if (e.tail - e.head).length < 1e-4:
            e.tail = e.head + Vector((0, 0, 0.02))
        e.roll = 0.0
        if parent:
            e.parent = made[parent]
        made[name] = e
    for n, a, b, par in mid:
        bone(n, P[a], P[b], par)
    for sd, sx in (("_R", 1), ("_L", -1)):
        for n, a, b, par in side:
            pa, pb = Vector(P[a]), Vector(P[b])
            pa.x *= sx
            pb.x *= sx
            bone(n + sd, pa, pb, par + sd if par + sd in made else par)
    bpy.ops.object.mode_set(mode="OBJECT")
    kids = list(ob.children)
    for k in kids:
        k.parent = None
    for o in bpy.data.objects:
        o.select_set(False)
    ob.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    me = ob.data                           # a side's bones move only that side
    groups = {g.index: g.name for g in ob.vertex_groups}
    for vt in me.vertices:
        drop = [ge.group for ge in vt.groups if groups[ge.group].endswith("_L") and vt.co.x > 0.004]
        for gi in drop:
            ob.vertex_groups[gi].remove([vt.index])
        tot = sum(ge.weight for ge in vt.groups)
        if tot > 1e-6:
            for ge in vt.groups:
                ge.weight /= tot
        else:
            ob.vertex_groups["Spine"].add([vt.index], 1.0, "REPLACE")
    for k in kids:                         # the eyes ride the head
        mw = k.matrix_world.copy()
        k.parent = arm
        k.parent_type = "BONE"
        k.parent_bone = "Head"
        k.matrix_world = mw
    return arm


def animate(arm, S, pose):
    """Penguins: idle, walk (a waddle). Standing flyers: idle, walk, peck. Gliding flyers: glide, flap."""
    from mathutils import Quaternion
    fps = 24
    bpy.context.scene.render.fps = fps
    arm.animation_data_create()
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

    def turn(n, *rots):
        """Turn a bone by world-axis rotations (axis, degrees) about its own head."""
        pb = arm.pose.bones.get(n)
        if not pb:
            return
        q = Quaternion()
        for ax, deg in rots:
            q = Quaternion(ax, math.radians(deg)) @ q
        r = pb.bone.matrix_local.to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = r.inverted() @ q @ r

    def action(name, secs, fn, step=1):
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        frames = int(secs * fps)
        for f in range(0, frames + 1, step):
            t = (f % frames) / frames
            for pb in arm.pose.bones:
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = (1, 0, 0, 0)
            fn(t, 2 * math.pi * t)
            for pb in arm.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=f + 1)
        tr = arm.animation_data.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 1, act)
        st.name = name
        arm.animation_data.action = None

    if S["posture"] == "upright":
        def idle(t, a):
            turn("Head", (Z, 22 * math.sin(a)))
            turn("Spine", (X, 2 * math.sin(2 * a)))
            turn("Flipper_R", (Y, -6 - 4 * math.sin(2 * a)))
            turn("Flipper_L", (Y, 6 + 4 * math.sin(2 * a)))

        def walk(t, a):                    # the waddle: rolling side to side over each foot
            turn("Hips", (Y, 9 * math.sin(a)))
            turn("Spine", (Y, -4 * math.sin(a)))
            turn("Leg_R", (X, -16 * math.sin(a)))
            turn("Leg_L", (X, 16 * math.sin(a)))
            turn("Foot_R", (X, 8 * max(0.0, math.sin(a))))
            turn("Foot_L", (X, 8 * max(0.0, -math.sin(a))))
            turn("Flipper_R", (Y, -18 - 6 * math.sin(a)))
            turn("Flipper_L", (Y, 18 - 6 * math.sin(a)))
            turn("Head", (Y, -5 * math.sin(a)))
        action("idle", 2.0, idle)
        action("walk", 0.7, walk)
    elif pose == "glide":
        beat = 0.5 if v(S, "wings", "span") > 2.0 else 0.32      # an albatross beats slow; a skua quicker

        def glide(t, a):
            turn("Hips", (Y, 5 * math.sin(a)))
            for sd, s in (("_R", -1), ("_L", 1)):
                turn("Arm" + sd, (Y, s * (3 + 2 * math.sin(a + 1))))
                turn("Hand" + sd, (Y, s * 2 * math.sin(a)))
            turn("Head", (Y, -4 * math.sin(a)))

        def flap(t, a):
            for sd, s in (("_R", -1), ("_L", 1)):
                turn("Arm" + sd, (Y, s * 24 * math.sin(a)))
                turn("Forearm" + sd, (Y, s * 8 * math.sin(a - 0.6)))
                turn("Hand" + sd, (Y, s * 10 * math.sin(a - 1.1)))
            turn("Hips", (X, 3 * math.sin(2 * a)))
        action("glide", 3.0, glide)
        action("flap", beat, flap)
    else:
        def idle(t, a):
            turn("Head", (Z, 25 * math.sin(a)))
            turn("Tail", (X, 4 * math.sin(3 * a)))
            turn("Neck", (X, 3 * math.sin(2 * a)))

        def walk(t, a):
            turn("Thigh_R", (X, -24 * math.sin(a)))
            turn("Thigh_L", (X, 24 * math.sin(a)))
            turn("Shin_R", (X, 14 * max(0.0, math.sin(a + 0.9))))
            turn("Shin_L", (X, 14 * max(0.0, -math.sin(a + 0.9))))
            turn("Hips", (Y, 4 * math.sin(a)))
            turn("Neck", (X, -6 * math.sin(2 * a)))      # the head bobs with each step

        def peck(t, a):
            dip = max(0.0, math.sin(a)) ** 2
            turn("Neck", (X, -38 * dip))          # down to the ground (-X tips a forward bone down)
            turn("Head", (X, -14 * dip))
            turn("Tail", (X, -6 * dip))
        action("idle", 2.5, idle)
        action("walk", 0.8, walk)
        action("peck", 1.5, peck)
    for tr in list(arm.animation_data.nla_tracks):
        tr.strips[0].action.use_fake_user = True
        tr.mute = True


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
    size = max(v(S, "body", "height"), S["body"].get("length", 0.0))
    if size < 0.7:                         # small: a close-up from the side and the front as well
        if S["posture"] == "cling":        # with the trunk it clings to
            tm = bpy.data.meshes.new("trunk")
            tb = bmesh.new()
            bmesh.ops.create_cone(tb, cap_ends=True, segments=16, radius1=0.16, radius2=0.15, depth=1.6)
            for vt in tb.verts:
                vt.co += Vector((0, 0.16, 0.8))
            tb.to_mesh(tm)
            tb.free()
            trunk = bpy.data.objects.new("trunk", tm)
            trunk.data.materials.append(material("bark", False, (0.35, 0.27, 0.2)))
            sc.collection.objects.link(trunk)
        person.hide_render = True
        camd.ortho_scale = size * 2.4
        lo = 0.35 if S["posture"] == "cling" else 0.0
        zc = lo + size * 0.62
        for name, loc, rot in (("close_side", (3, 0, zc), (90, 0, 90)), ("close_back", (0, -3, zc), (90, 0, 0))):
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


def rig_frames(S, arm, out, pose):
    """Check the animations: a few frames of each action from the side and front, in one strip."""
    from PIL import Image
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 8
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
    span = v(S, "wings", "span") if pose == "glide" else max(v(S, "body", "height"), S["body"].get("length", 0.3))
    camd.ortho_scale = max(0.9, span * 1.25)
    sc.render.resolution_x, sc.render.resolution_y = 360, 300
    zc = camd.ortho_scale * 300 / 360 / 2 - 0.02 if pose != "glide" else v(S, "body", "height")
    if S.get("posture") == "cling":
        zc += 0.35                                   # clinging 35 cm up its trunk
    files = []
    for tr in arm.animation_data.nla_tracks:
        act = tr.strips[0].action
        arm.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        for k in range(4):
            sc.frame_set(f0 + (f1 - f0) * k // 4)
            for view, loc, rot in (("side", (5, 0, zc), (90, 0, 90)), ("front", (0, 5, zc), (90, 0, 180))):
                cam.location = loc
                cam.rotation_euler = tuple(math.radians(x) for x in rot)
                f = os.path.join(out, "anim_%s_%s_%d_%s.png" % (pose, act.name, k, view))
                sc.render.filepath = f
                bpy.ops.render.render(write_still=True)
                files.append(f)
    arm.animation_data.action = None
    ims = [Image.open(f) for f in files]
    per = 8
    rows = (len(ims) + per - 1) // per
    sheet = Image.new("RGB", (360 * per, 300 * rows), "white")
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % per) * 360, (i // per) * 300))
    sp = os.path.join(out, "anim_%s_sheet.png" % pose)
    sheet.save(sp)
    for f in files:
        os.remove(f)
    return sp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--views", action="store_true")
    ap.add_argument("--rig", action="store_true", help="rig and animate each pose: <pose>_rigged.glb for the game")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    S["_out"] = out
    S.setdefault("posture", FAMILY_POSTURE.get(S.get("family", ""), "level"))
    res = {"subject": a.subject}
    for pose in (["stand"] if S["posture"] in ("upright", "cling") else ["stand", "glide"]):
        ob, P = build(S, pose)
        if a.rig:
            arm = rig(S, ob, P, pose)
            animate(arm, S, pose)
            bpy.ops.object.select_all(action="SELECT")
            glb = os.path.join(out, pose + "_rigged.glb")
            bpy.ops.export_scene.gltf(filepath=os.path.abspath(glb), use_selection=True, export_apply=False,
                                      export_vertex_color="ACTIVE", export_animations=True, export_animation_mode="ACTIONS")
            res[pose] = {"glb": glb, "actions": [t.name for t in arm.animation_data.nla_tracks]}
            if a.views:
                res[pose]["frames"] = rig_frames(S, arm, out, pose)
            continue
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
