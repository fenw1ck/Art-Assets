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


def solids_mesh(S, k):
    """Optional hard shapes the metaballs round off too much (a diatom's drum-shaped cells): "solids":
    [{"at": [x, y, z], "r": radius, "h": height, "colour": region}], cylinders along z with bevelled rims."""
    if not S.get("solids"):
        return None
    me = bpy.data.meshes.new(S["id"] + "_solids")
    bm = bmesh.new()
    cols = []
    for s in S["solids"]:
        c = Vector(s["at"]) * k
        r, h = s["r"] * k, s["h"] * k
        ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=r, radius2=r, depth=h)
        for vt in ret["verts"]:
            vt.co += c
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.verts[0] in ret["verts"] and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9 and abs(abs(e.verts[0].co.z - c.z) - h / 2) < 1e-6],
                        offset=r * 0.18, segments=3, affect="EDGES")
        cols.append((c, h, S["colours"][s["colour"]]))
    bm.to_mesh(me)
    bm.free()
    ca = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for vt in me.vertices:
        c, h, col = min(cols, key=lambda t: abs(vt.co.z - t[0].z))
        ca.data[vt.index].color = (*col, 1.0)
    return me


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
    sm = solids_mesh(S, k)
    if sm:
        sm.materials.append(ob.data.materials[0])
        so = bpy.data.objects.new(S["id"] + "_cells", sm)
        bpy.context.scene.collection.objects.link(so)
        so.parent = ob
    ob.scale = (sz, sz, sz)
    return ob, P0, sz


def rig(S, ob, P0, sz):
    """An armature straight from the skeleton (23 Dec 2026, for the owner's two beetles): one bone per edge,
    named after the point it ends at; points off the centre line get a bone per side (_R at +x, _L at -x).
    Rigged at the build's one-metre size, then the whole rig is scaled back to life size."""
    k = 1.0 / sz
    P = {n: Vector(p) * k for n, p in P0.items()}
    par = {d["parent"]: None for d in S["points"].values() if d.get("parent")}
    parent_of = {n: d.get("parent") for n, d in S["points"].items()}
    ob.scale = (1, 1, 1)
    for c in ob.children:
        c.parent = None
    kids = [o for o in bpy.data.objects if o is not ob and o.type == "MESH"]
    ad = bpy.data.armatures.new(S["id"] + "_rig")
    arm = bpy.data.objects.new(S["id"] + "_rig", ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    made = {}
    root = [n for n, p in parent_of.items() if not p][0]
    e = ad.edit_bones.new("Root")
    e.head, e.tail = P[root], P[root] + Vector((0, 0.12, 0))
    made["Root"] = e
    order = [root]
    while len(order) < len(P):
        for n, p in parent_of.items():
            if p in order and n not in order:
                order.append(n)

    def side_name(n, s):
        return n if P[n].x < 1e-4 else n + s

    for n in order[1:]:
        a = parent_of[n]
        for s, sx in (("_R", 1), ("_L", -1)):
            if P[n].x < 1e-4 and s == "_L":
                continue
            pa, pb = P[a].copy(), P[n].copy()
            pa.x *= sx
            pb.x *= sx
            b = ad.edit_bones.new(side_name(n, s))
            b.head, b.tail = pa, pb
            if (pb - pa).length < 1e-4:
                b.tail = pa + Vector((0, 0, 0.02))
            pn = side_name(a, s) if a != root else "Root"
            b.parent = made.get(pn, made["Root"])
            made[b.name] = b
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in bpy.data.objects:
        o.select_set(False)
    ob.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    # the body moves only with the body: a vertex nearest a centre-line point drops the legs' and feelers'
    # weights (auto weights let a leg bone drag the wing cases with it)
    R = {n: max(d["r"]) * k for n, d in S["points"].items()}
    segs = [(parent_of[n], n) for n in order[1:]]

    body = [(a, n) for a, n in segs if P[n].x < 1e-4]
    limbs = [(a, n) for a, n in segs if P[n].x >= 1e-4]

    def nearest_seg(c):
        b, bn = _near(c, body + [(root, root)], 1.0, rel=True)
        if b < 1.15:                          # on or inside the body's skin (in body radii): it is body
            return bn
        return _near(c, limbs, 0.5)[1] if limbs else bn

    def _near(c, segs, rf, rel=False):
        best, bn = 1e9, None
        for a, n in segs:
            pa, pb = P[a], P[n]
            ab = pb - pa
            t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (c - pa).dot(ab) / ab.length_squared))
            r = R[a] * (1 - t) + R[n] * t
            d = (c - (pa + ab * t)).length / r if rel else (c - (pa + ab * t)).length - r * rf * 0.6
            if d < best:
                best, bn = d, n
        return best, bn
    names = {g.index: g.name for g in ob.vertex_groups}
    for vt in ob.data.vertices:
        c = Vector((abs(vt.co.x), vt.co.y, vt.co.z))
        n = nearest_seg(c)                   # the bone (segment) this bit of skin belongs to
        sd = "_R" if vt.co.x >= 0 else "_L"
        if P[n].x < 1e-4:                     # the body moves only with the body
            ok = {g.name for g in ob.vertex_groups if not g.name.endswith(("_R", "_L"))}
            own = n
        else:                                 # a leg or feeler keeps only its own chain (no bleed between legs)
            pa = parent_of[n]
            kids_ = [m for m, p_ in parent_of.items() if p_ == n]
            ok = {n + sd} | {m + sd for m in kids_} | ({pa + sd} if P[pa].x > 1e-4 else set())
            own = n + sd
        for gi in [ge.group for ge in vt.groups if names[ge.group] not in ok]:
            ob.vertex_groups[gi].remove([vt.index])
        if own in ob.vertex_groups and sum(ge.weight for ge in vt.groups) < 0.5:
            ob.vertex_groups[own].add([vt.index], 1.0, "REPLACE")
        if not vt.groups:
            ob.vertex_groups["Root"].add([vt.index], 1.0, "REPLACE")
        tot = sum(ge.weight for ge in vt.groups)
        for ge in vt.groups:
            ge.weight /= tot
    for kd in kids:                           # eyes and cells ride the root
        mw = kd.matrix_world.copy()
        kd.parent = arm
        kd.parent_type = "BONE"
        kd.parent_bone = "Root"
        kd.matrix_world = mw
    arm.scale = (sz, sz, sz)
    return arm


def animate(arm, S):
    """Insects (six legs: knee<i> and foot<i> per side): idle (feelers searching) and walk (the tripod gait:
    front and hind legs of one side swing with the middle leg of the other)."""
    from mathutils import Quaternion
    fps = 24
    bpy.context.scene.render.fps = fps
    arm.animation_data_create()
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

    def turn(n, *rots):
        pb = arm.pose.bones.get(n)
        if not pb:
            return
        q = Quaternion()
        for ax, deg in rots:
            q = Quaternion(ax, math.radians(deg)) @ q
        r = pb.bone.matrix_local.to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = r.inverted() @ q @ r

    def action(name, secs, fn):
        act = bpy.data.actions.new(name)
        arm.animation_data.action = act
        frames = int(secs * fps)
        for f in range(0, frames + 1):
            t = (f % frames) / frames
            for pb in arm.pose.bones:
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = (1, 0, 0, 0)
            fn(t, 2 * math.pi * t)
            for pb in arm.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=f + 1)
        tr = arm.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, act).name = name
        arm.animation_data.action = None

    ants = [b.name for b in arm.pose.bones if b.name.startswith("ant")]
    style = S.get("anim", "insect")

    def feelers(a, amt):
        for n in ants:
            s = -1 if n.endswith("_L") else 1
            turn(n, (Z, s * amt * math.sin(a + (0.8 if s < 0 else 0))), (X, 0.5 * amt * math.sin(2 * a)))

    if style == "seal":
        # a seal hauled out: idle (lifts its head to look about, breathes); walk (the galumph: the body humps
        # forward in a wave from the chest to the hips, the fore flippers push)
        def idle(t, a):
            turn("neck", (X, 10 + 8 * math.sin(a)), (Z, 14 * math.sin(0.5 * a)))
            turn("head", (X, 6 * math.sin(a + 0.6)))
            turn("chest", (X, 1.5 * math.sin(2 * a)))
            for s, sx in (("_R", 1), ("_L", -1)):
                turn("hflip0" + s, (Z, sx * 5 * math.sin(a)))

        def walk(t, a):
            turn("chest", (X, 9 * math.sin(a)))
            turn("belly", (X, -7 * math.sin(a - 0.9)))
            turn("tail", (X, 8 * math.sin(a - 1.8)))
            turn("neck", (X, 12 - 6 * math.sin(a + 0.5)))
            for s, sx in (("_R", 1), ("_L", -1)):
                turn("fshoulder" + s, (X, 25 * math.sin(a)))
                turn("hflip0" + s, (X, 10 * math.sin(a - 1.8)))
        action("idle", 3.0, idle)
        action("walk", 1.0, walk)
    elif style == "swim":
        # plankton and krill: idle (legs beating to hover, feelers searching); walk = swim (a stronger beat and a
        # flick of the tail)
        legs = sorted({b.name[:-2] for b in arm.pose.bones if b.name.startswith("leg") and b.name[-2:] in ("_R", "_L")})

        def beat(a, amt):
            for i, n in enumerate(legs):
                for s, sx in (("_R", 1), ("_L", -1)):
                    turn(n + s, (X, amt * math.sin(a - i * 0.7)))

        def idle(t, a):
            beat(2 * a, 18)
            feelers(a, 6)

        def walk(t, a):
            beat(2 * a, 32)
            feelers(a, 4)
            for n in ("abd2", "abd3", "fan", "uro1", "uro2", "fork"):
                turn(n, (X, 10 * math.sin(2 * a - 1.0)))
        action("idle", 1.5, idle)
        action("walk", 0.8, walk)
    else:
        legs = [b.name for b in arm.pose.bones if (b.name.startswith("knee") or b.name.startswith("leg")) and b.name[-2:] in ("_R", "_L")]

        def idle(t, a):
            feelers(a, 12)
            for n in [b.name for b in arm.pose.bones if b.name.startswith(("abd", "elytra"))]:
                turn(n, (X, 1.5 * math.sin(2 * a)))

        def walk(t, a):
            feelers(2 * a, 6)
            for n in legs:
                i = int("".join(ch for ch in n if ch.isdigit()) or 0)
                s = n[-2:]
                sx = 1 if s == "_R" else -1
                group = (i % 2 == 0) == (s == "_R")       # tripod: 0R, 1L, 2R together
                ph = a if group else a + math.pi
                turn(n, (Z, sx * 16 * math.sin(ph)), (Y, -sx * 8 * max(0.0, math.cos(ph))))
            turn("Root", (Y, 2 * math.sin(2 * a)))
        action("idle", 2.0, idle)
        action("walk", 0.6, walk)
    for tr in list(arm.animation_data.nla_tracks):
        tr.strips[0].action.use_fake_user = True
        tr.mute = True


def rig_frames(S, arm, sz, out):
    """Four frames of each action from the side and from above, one strip per action."""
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
    camd.ortho_scale = sz * 1.6
    camd.clip_start, camd.clip_end = sz * 0.01, sz * 20
    cam = bpy.data.objects.new("cam", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 360, 300
    files = []
    for tr in arm.animation_data.nla_tracks:
        act = tr.strips[0].action
        arm.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        for i in range(4):
            sc.frame_set(f0 + (f1 - f0) * i // 4)
            for view, loc, rot in (("side", (sz * 5, 0, sz * 0.15), (90, 0, 90)), ("top", (0, 0, sz * 5), (0, 0, 0))):
                cam.location = loc
                cam.rotation_euler = tuple(math.radians(x) for x in rot)
                f = os.path.join(out, "anim_%s_%d_%s.png" % (act.name, i, view))
                sc.render.filepath = f
                bpy.ops.render.render(write_still=True)
                files.append(f)
    arm.animation_data.action = None
    ims = [Image.open(f) for f in files]
    sheet = Image.new("RGB", (360 * 8, 300 * ((len(ims) + 7) // 8)), "white")
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % 8) * 360, (i // 8) * 300))
    sp = os.path.join(out, "anim_sheet.png")
    sheet.save(sp)
    for f in files:
        os.remove(f)
    return sp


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
    ap.add_argument("--rig", action="store_true", help="rig and animate (idle, walk): rigged.glb for the game")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    ob, P, sz = build(S)
    if a.rig:
        arm = rig(S, ob, P, sz)
        animate(arm, S)
        bpy.ops.object.select_all(action="SELECT")
        glb = os.path.join(out, "rigged.glb")
        bpy.ops.export_scene.gltf(filepath=os.path.abspath(glb), use_selection=True, export_apply=False,
                                  export_vertex_color="ACTIVE", export_animations=True, export_animation_mode="ACTIONS")
        res = {"subject": a.subject, "glb": glb, "actions": [t.name for t in arm.animation_data.nla_tracks]}
        if a.views:
            res["frames"] = rig_frames(S, arm, sz, out)
        print(json.dumps(res))
        return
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
