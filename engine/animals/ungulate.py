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
    rise = S["body"].get("withers_rise", {}).get("base", 0.0) * H   # a deer stands higher at the shoulder
    if rise:
        for n, k in (("withers", 1.0), ("chest", 0.6)):
            x, y, z = P[n]
            P[n] = (x, y, z + rise * k)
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
    pt("shoulder", (fx, fy + 0.04 * L, zc + 0.04 * H + rise * 0.6), (W * 0.42, D * 0.3), "chest")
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
    # the legs keep a gap between left and right, so each moves on its own (the rig needs it)
    for n in ("elbow", "knee", "ffetlock", "fhoof", "stifle", "hock", "hfetlock", "hhoof"):
        side, up = R[n]
        R[n] = (min(side, P[n][0] * 0.8), up)
    # and a gap between the front and hind legs (owner, 16 Dec 2026: the alpaca's legs merged front to back)
    for f, h in (("elbow", "stifle"), ("knee", "hock"), ("ffetlock", "hfetlock"), ("fhoof", "hhoof")):
        gap = abs(P[f][1] - P[h][1])
        for n in (f, h):
            side, up = R[n]
            R[n] = (min(side, gap * 0.36), up)
    return P, R, E


def _tine(bm, a, b, r0, r1):
    """A tapering cone from a to b."""
    d = b - a
    cone = bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r0, radius2=r1, depth=d.length)
    rot = d.normalized().to_track_quat("Z", "Y")
    for vt in cone["verts"]:
        vt.co = rot @ vt.co + (a + b) / 2


def _fork_antlers(bm, sk, HL, base_z, spread):
    """A deer's forked antlers (the huemul's: one beam up and back that splits once into two tines, a front
    tine and a longer rear one; owner's field-guide rule, a simple fork)."""
    for side in (1, -1):
        root = Vector((side * HL * 0.14, sk.y - HL * 0.1, base_z))
        fork = root + Vector((side * spread * 0.22, -HL * 0.12, spread * 0.32))
        _tine(bm, root, fork, 0.022, 0.016)
        _tine(bm, fork, fork + Vector((side * spread * 0.08, HL * 0.32, spread * 0.36)), 0.016, 0.004)
        _tine(bm, fork, fork + Vector((side * spread * 0.16, -HL * 0.2, spread * 0.55)), 0.016, 0.004)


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
    if "belly" in C and co.z < H * (1.0 - v(S, "body", "chest_depth_to_height") * 0.55):
        return C["belly"]                  # a pale underside (the guanaco's white belly)
    if "face" in C and (Vector(co) - Vector(P["skull"])).length < v(S, "head", "length") * 0.55:
        return C["face"]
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
    if S["parts"].get("antler_style") == "fork":
        _fork_antlers(bm, sk, HL, base_z, spread)
    for side in ((1, -1) if S["parts"].get("antler_style") != "fork" else ()):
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
    me = meta_mesh(P, R, E, ratio=0.07, res=max(0.01, v(S, "body", "withers_height") * 0.012), upright_y=True)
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


# --- the rig and its animations (owner, 16 Dec 2026: the alpaca and the moose share one rig) -------------
BONES = [   # name, from point, to point, parent; legs and ears per side (_L, _R)
    ("Hips", "croup", "loin", None), ("Spine", "loin", "ribs", "Hips"), ("Chest", "ribs", "chest", "Spine"),
    ("Neck0", "neck0", "neck1", "Chest"), ("Neck1", "neck1", "neck2", "Neck0"), ("Head", "neck2", "nose", "Neck1"),
    ("Tail", "tail0", "tail1", "Hips"),
]
SIDE_BONES = [
    ("Ear", "ear_base", "ear_tip", "Head"),
    ("Upperarm", "shoulder", "elbow", "Chest"), ("Forearm", "elbow", "knee", "Upperarm"),
    ("Cannon", "knee", "ffetlock", "Forearm"), ("Pastern", "ffetlock", "fhoof", "Cannon"),
    ("Thigh", "hip", "stifle", "Hips"), ("Gaskin", "stifle", "hock", "Thigh"),
    ("Hindcannon", "hock", "hfetlock", "Gaskin"), ("Hindpastern", "hfetlock", "hhoof", "Hindcannon"),
]


def rig(S, ob, P):
    """An armature on the shared skeleton's points; automatic weights; antlers ride the head."""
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
            e.tail = e.head + Vector((0, 0, 0.05))
        e.roll = 0.0
        if parent:
            e.parent = made[parent]
            e.use_connect = False
        made[name] = e
    for n, a, b, par in BONES:
        bone(n, P[a], P[b], par)
    for side, sx in (("_R", 1), ("_L", -1)):
        for n, a, b, par in SIDE_BONES:
            pa, pb = Vector(P[a]), Vector(P[b])
            pa.x *= sx
            pb.x *= sx
            bone(n + side, pa, pb, par + side if par + side in made else par)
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
    clean_weights(ob, arm, skeleton(S)[1])
    for k in kids:                       # antlers on the head bone, kept where they are
        mw = k.matrix_world.copy()
        k.parent = arm
        k.parent_type = "BONE"
        k.parent_bone = "Head"
        k.matrix_world = mw
    return arm


def clean_weights(ob, arm, R):
    """Automatic weights let a leg pull skin from its neighbours (webbing between the legs): a side's bones
    only move that side, and a leg's bones only the skin near that leg."""
    me = ob.data
    groups = {g.index: g.name for g in ob.vertex_groups}
    legn = ("Upperarm", "Forearm", "Cannon", "Pastern", "Thigh", "Gaskin", "Hindcannon", "Hindpastern")
    segs = {}
    for b in arm.data.bones:
        if b.name.startswith(legn):
            segs[b.name] = (b.head_local, b.tail_local)
    names = {n: (a, b) for n, a, b, _ in SIDE_BONES}
    reach = {}
    for bn in segs:
        a, b = names[bn.rsplit("_", 1)[0]]
        reach[bn] = 1.35 * max(R[a] + R[b]) + 0.015        # just past the skin round this bone
    for vt in me.vertices:
        drop = []
        for ge in vt.groups:
            n = groups[ge.group]
            if (n.endswith("_L") and vt.co.x > 0.02) or (n.endswith("_R") and vt.co.x < -0.02):
                drop.append(ge.group)
            elif n in segs:
                a, b = segs[n]
                ab = b - a
                t = max(0.0, min(1.0, (vt.co - a).dot(ab) / max(ab.length_squared, 1e-9)))
                upper = n.startswith(("Upperarm", "Thigh"))
                if (vt.co - (a + ab * t)).length > reach[n] or (not upper and vt.co.z > a.z + 0.04):
                    drop.append(ge.group)
        for gi in drop:
            ob.vertex_groups[gi].remove([vt.index])
    # renormalise what is left
    for vt in me.vertices:
        tot = sum(ge.weight for ge in vt.groups)
        if tot > 1e-6:
            for ge in vt.groups:
                ge.weight /= tot
        else:
            ob.vertex_groups["Spine"].add([vt.index], 1.0, "REPLACE")


def _calibrate(arm):
    """Each bone's sign so that a positive swing means: legs and tail forward at the foot, neck and head down,
    ears back, spine arched up."""
    want = {}
    for pb in arm.pose.bones:
        n = pb.name
        rest_t = (arm.matrix_world @ pb.bone.tail_local).copy()
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0.2, 0, 0)
        bpy.context.view_layer.update()
        t = arm.matrix_world @ (pb.matrix @ Vector((0, pb.bone.length, 0)))
        pb.rotation_euler = (0, 0, 0)
        d = t - rest_t
        if n.startswith(("Neck", "Head")):
            want[n] = 1.0 if d.z < 0 else -1.0
        elif n.startswith("Ear"):
            want[n] = 1.0 if d.y < 0 else -1.0
        elif n in ("Hips", "Spine", "Chest"):
            want[n] = 1.0 if d.z > 0 else -1.0
        else:
            want[n] = 1.0 if d.y > 0 else -1.0
    bpy.context.view_layer.update()
    return want


def animate(arm, S):
    """idle, walk and graze for both; the alpaca's scamper (a bounding run), the moose's browse is its graze."""
    sign = _calibrate(arm)
    fps = 24
    bpy.context.scene.render.fps = fps
    arm.animation_data_create()
    legs = {"F": ("Upperarm", "Forearm", "Cannon", "Pastern"), "H": ("Thigh", "Gaskin", "Hindcannon", "Hindpastern")}

    def pose(n, x, roll=0.0):
        pb = arm.pose.bones.get(n)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (sign[n] * x, roll, 0)

    def drop(z):
        """Lower (or raise) the whole animal: the Hips bone is the root."""
        pb = arm.pose.bones["Hips"]
        m = pb.bone.matrix_local.to_3x3().inverted()
        pb.location = m @ Vector((0, 0, -z))

    def action(name, secs, fn, step=2, loop=True):
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        frames = int(secs * fps)
        for f in range(0, frames + 1, step):
            t = (f % frames) / frames if loop else f / frames
            for pb in arm.pose.bones:
                pb.rotation_mode = "XYZ"
                pb.rotation_euler = (0, 0, 0)
                pb.location = (0, 0, 0)
            fn(t)
            for pb in arm.pose.bones:
                pb.keyframe_insert("rotation_euler", frame=f + 1)
            arm.pose.bones["Hips"].keyframe_insert("location", frame=f + 1)
        tr = arm.animation_data.nla_tracks.new()
        tr.name = name
        st = tr.strips.new(name, 1, act)
        st.name = name
        arm.animation_data.action = None

    def leg(side, end, ph, swing, lift):
        """One leg through a stride: phase ph (0..1), forward swing amplitude, how much the joints fold."""
        a = 2 * math.pi * ph
        up, lo, ca, pa = [n + side for n in legs[end]]
        pose(up, swing * math.sin(a))
        fold = lift * max(0.0, math.sin(a + 0.9))          # folded while the leg swings forward
        if end == "F":
            pose(lo, -0.3 * fold)
            pose(ca, 1.4 * fold)
            pose(pa, -0.6 * fold + 0.2 * swing * math.sin(a))
        else:
            pose(lo, 0.9 * fold)
            pose(ca, -1.0 * fold)
            pose(pa, 0.5 * fold)

    def idle(t):
        a = 2 * math.pi * t
        pose("Chest", 0.015 * math.sin(a * 2))
        pose("Neck0", -0.05 + 0.04 * math.sin(a))
        pose("Head", 0.05 * math.sin(a + 1))
        flick = 0.6 if 0.55 < t < 0.62 else 0.0
        pose("Ear_R", flick)
        pose("Tail", 0.1 * math.sin(a * 3))

    moose = S["id"] == "moose"

    def walk(t):   # a lateral walk: left hind, left fore, right hind, right fore, a quarter apart
        # the moose (owner, 16 Dec 2026): a rolling, high-stepping gait: the forelegs lift high and fold hard
        # at the knee, flicking the hoof up; the trunk rolls from side to side. The alpaca's is neat and quick.
        fl, fs = (1.35, 0.36) if moose else (0.8, 0.30)
        leg("_L", "H", t, 0.32, 0.9 if moose else 0.8)
        leg("_L", "F", t + 0.25, fs, fl)
        leg("_R", "H", t + 0.5, 0.32, 0.9 if moose else 0.8)
        leg("_R", "F", t + 0.75, fs, fl)
        if moose:
            pose("Hips", 0.0, 0.07 * math.sin(2 * math.pi * t))      # the roll
            pose("Chest", 0.0, -0.05 * math.sin(2 * math.pi * t))
            drop(-0.03 * abs(math.sin(2 * math.pi * t)))
        pose("Neck0", 0.06 * math.sin(4 * math.pi * t))
        pose("Head", -0.04 * math.sin(4 * math.pi * t))
        pose("Tail", 0.08 * math.sin(2 * math.pi * t))

    def scamper(t):   # a bound: forelegs together, hind legs together, the back flexing
        a = 2 * math.pi * t
        for sd, off in (("_L", 0.0), ("_R", 0.06)):
            leg(sd, "F", t + off, 0.42, 0.5)
            leg(sd, "H", t + 0.5 + off, 0.42, 0.5)
        pose("Spine", 0.12 * math.sin(a))
        pose("Hips", -0.06 * math.sin(a))
        pose("Neck0", -0.15 + 0.1 * math.sin(a + 1))
        pose("Tail", -0.4)

    def graze(t):   # head down to the grass, chewing, a step now and then
        a = 2 * math.pi * t
        k = 0.5 if S["id"] == "moose" else 1.0     # the moose browses lower plants, its neck less bent
        pose("Neck0", 1.2 * k)
        pose("Neck1", 0.9 * k)
        pose("Head", (0.5 if k == 1.0 else -0.35) + 0.06 * max(0.0, math.sin(a * 6)))
        pose("Ear_L", 0.3)
        pose("Ear_R", 0.25 + 0.3 * (0.4 < t < 0.45))
        pose("Tail", 0.06 * math.sin(a * 2))

    H = v(S, "body", "withers_height")

    def lie_down(t):
        """The owner's video (16 Dec 2026, a cow moose lying down by her calf): walking on with her head low,
        she folds onto her front knees (wrists) while her hind end is still up, then the hind end drops
        quickly, she settles a little onto one side with her legs tucked, and lifts her head once down."""
        a = min(1.0, t / 0.5)
        b = max(0.0, (t - 0.5) / 0.35)
        c = max(0.0, min(1.0, (t - 0.8) / 0.2))
        ease = lambda x: x * x * (3 - 2 * x)
        a, b, c = ease(a), ease(min(1.0, b)), ease(c)
        for sd in ("_L", "_R"):
            pose("Upperarm" + sd, -0.35 * a)
            pose("Forearm" + sd, -1.25 * a)          # the knee forward and down onto the ground
            pose("Cannon" + sd, 2.7 * a)             # the cannon folded flat behind it
            pose("Pastern" + sd, 0.6 * a)
            pose("Thigh" + sd, 0.9 * b)              # the stifle forward under the belly
            pose("Gaskin" + sd, -2.0 * b)            # folded hard at the stifle: the hock back and low
            pose("Hindcannon" + sd, 2.3 * b)         # the cannon tucked forward along the ground
            pose("Hindpastern" + sd, 0.5 * b)
        pose("Hips", -0.38 * a * (1 - b), 0.12 * c)  # nose down while kneeling; level, then a little onto one side
        drop(H * (0.26 * a + 0.24 * b))
        pose("Neck0", 0.45 * a * (1 - b) - 0.35 * c)  # head low on the way down, up once she is lying
        pose("Head", 0.2 * a * (1 - b) - 0.1 * c)

    def lying(t):
        lie_down(1.0)
        pose("Head", 0.06 * math.sin(2 * math.pi * t))
        pose("Ear_R", 0.5 if 0.3 < t < 0.36 else 0.0)

    action("idle", 4.0, idle)
    if moose:
        action("lie_down", 3.0, lie_down, loop=False)
        action("lying", 5.0, lying)
    action("walk", 1.3 if moose else 1.0, walk)
    action("graze", 3.0, graze)
    if S["id"] == "alpaca":
        action("scamper", 0.5, scamper, step=1)
    # the exporter samples each action on its own: no track may play over it
    for tr in list(arm.animation_data.nla_tracks):
        tr.strips[0].action.use_fake_user = True
        tr.mute = True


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


def rig_views(S, arm, out):
    """Frames from each action, side on, for checking the gaits."""
    from PIL import Image
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "CYCLES"
    if sc.render.engine == "CYCLES":
        sc.cycles.samples = 8
    w = bpy.data.worlds.new("w")
    w.color = (0.8, 0.82, 0.86)
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    sc.collection.objects.link(sun)
    camd = bpy.data.cameras.new("cam")
    camd.type = "ORTHO"
    H = v(S, "body", "withers_height")
    camd.ortho_scale = H * 3.2
    cam = bpy.data.objects.new("cam", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (H * 6, 0, H * 0.8)
    cam.rotation_euler = (Vector((0, 0, H * 0.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = 300, 260
    tiles = []
    for tr in arm.animation_data.nla_tracks:
        tr.mute = False
        st = tr.strips[0]
        n = 4
        for i in range(n):
            f = int(st.frame_start + (st.frame_end - st.frame_start) * i / n)
            sc.frame_set(f)
            p = os.path.join(out, "views", "%s_%d.png" % (tr.name, i))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            tiles.append(p)
        tr.mute = True
    ims = [Image.open(p) for p in tiles]
    sheet = Image.new("RGB", (300 * 4, 260 * (len(ims) // 4)), (255, 255, 255))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % 4) * 300, (i // 4) * 260))
    sheet.save(os.path.join(out, "gaits.png"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--out")
    ap.add_argument("--views", action="store_true")
    ap.add_argument("--rig", action="store_true", help="rig, animate and export <id>.glb for the game")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = a.out or os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    S["_out"] = out
    ob, P = build(S)
    if a.rig:
        arm = rig(S, ob, P)
        animate(arm, S)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, S["id"] + ".blend")))
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, S["id"] + ".glb")), use_selection=True,
                                  export_apply=False, export_vertex_color="ACTIVE", export_animations=True,
                                  export_animation_mode="ACTIONS")    # each action its own animation, by its name
        if a.views:
            rig_views(S, arm, out)
        print(json.dumps({"subject": a.subject, "glb": os.path.join(out, S["id"] + ".glb"),
                          "actions": [t.name for t in arm.animation_data.nla_tracks]}))
        return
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
