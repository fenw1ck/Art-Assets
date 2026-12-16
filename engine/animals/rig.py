"""The sled dog's rig and run cycle (owner, 15 Dec 2026), on the painted-stroke coat (fur option 1).

Bones are placed from the same measured skeleton as the block-out (blockout.skeleton): spine, neck, head,
jaw, tail, ears and four legs. Every bone's local X is the dog's left-right axis, so bending in the
side view is a rotation about X (positive swings a leg forward). The body is weighted to its nearest
bones by distance relative to each bone's thickness, each side's legs only to their own side; the
lower jaw rides the jaw bone.

Gaits: walk (four beats, lateral sequence), trot (diagonal pairs) and the run, a rotary gallop with
opposite leads and two flights a stride; the head moving in a circle in each (see GAITS).

    python3.11 engine/animals/rig.py alaskan_husky

Writes engine/out/<id>/run/ (<gait>-side.gif, <gait>-sled.gif, <gait>-sheet.png, footfalls.png) and
rigged.glb with an action per gait.
"""
import json, os, sys, math
import bpy, bmesh
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import views, coats, blockout, fur_styles

COAT = fur_styles.COAT


NON_DEFORM = ("root", "chin", "tail_tip")     # end points and controls, no skin of their own


def bones_from_skeleton(P, R, J, k):
    """(name, head, tail, radius, parent, side) for every bone. Left side as built; right mirrored."""
    def r(*names):
        return sum(sum(R[n]) / 2 for n in names) / len(names)
    croup = Vector(P["croup"])
    ischium = croup + Vector((0, -0.03 * k, -0.11 * k))            # the point of the buttock
    tip = Vector(P["tail4"])
    tip_dir = (tip - Vector(P["tail3"])).normalized()
    chin = Vector(J["P"]["chin"])
    B = [
        ("root", (0, 0, 0), (0, 0.1 * k, 0), 0.0, None, "C"),
        # the pelvis is its own bone off the root, carrying the back legs and the tail, so the hips can
        # roll and tilt without turning the chest (owner, 15 Dec 2026)
        ("pelvis", P["croup"], tuple(ischium), r("croup", "hip"), "root", "C"),
        ("spine0", P["croup"], P["loin"], r("croup", "loin"), "root", "C"),
        ("spine1", P["loin"], P["ribs"], r("loin", "ribs"), "spine0", "C"),
        ("spine2", P["ribs"], P["chest"], r("ribs", "chest"), "spine1", "C"),
        ("spine3", P["chest"], P["withers"], r("chest", "withers"), "spine2", "C"),
        ("neck0", P["withers"], P["neck"], r("withers", "neck"), "spine3", "C"),
        ("neck1", P["neck"], P["occiput"], r("neck", "occiput"), "neck0", "C"),
        ("head", P["occiput"], P["nose"], r("skull", "stop", "muzzle"), "neck1", "C"),
        ("jaw", J["hinge"], J["P"]["chin"], 0.02 * k, "head", "C"),
        # end points (owner): under the chin, the cheeks, the tail's base and tip
        ("chin", tuple(chin), tuple(chin + Vector((0, 0.012 * k, -0.025 * k))), 0.012 * k, "jaw", "C"),
        ("tail0", P["croup"], P["tail0"], r("tail0"), "pelvis", "C"),                 # the tail's base
        ("tail1", P["tail0"], P["tail1"], r("tail0", "tail1"), "tail0", "C"),
        ("tail2", P["tail1"], P["tail2"], r("tail1", "tail2"), "tail1", "C"),
        ("tail3", P["tail2"], P["tail3"], r("tail2", "tail3"), "tail2", "C"),
        ("tail4", P["tail3"], P["tail4"], r("tail3", "tail4"), "tail3", "C"),
        ("tail_tip", tuple(tip), tuple(tip + tip_dir * 0.03 * k), 0.01 * k, "tail4", "C"),
    ]
    for side, sx in (("L", 1), ("R", -1)):                         # the cheeks: they can puff, squash, rest
        cheek = Vector((0.055 * k * sx, P["stop"][1] - 0.005 * k, P["stop"][2] - 0.03 * k))
        B.append(("cheek." + side, P["skull"], tuple(cheek), 0.03 * k, "head", side))
    legs = [
        ("upperarm", "shoulder", "elbow", "spine3"), ("forearm", "elbow", "wrist", "upperarm"),
        ("fpaw", "wrist", "ftoe", "forearm"),
        ("thigh", "hip", "stifle", "pelvis"), ("shin", "stifle", "hock", "thigh"),
        ("meta", "hock", "hpaw", "shin"), ("hpaw", "hpaw", "htoe", "meta"),
        ("ear", "ear_base", "ear_mid", "head"), ("ear_tip", "ear_mid", "ear_tip", "ear"),
    ]
    P = dict(P)                               # the ear's middle, where the tip can fold (owner, 15 Dec 2026)
    P["ear_mid"] = tuple((Vector(P["ear_base"]) + Vector(P["ear_tip"])) / 2)
    R = dict(R)
    R["ear_mid"] = tuple((Vector(R["ear_base"]) + Vector(R["ear_tip"])) / 2)

    def r(*names):
        return sum(sum(R[n]) / 2 for n in names) / len(names)
    H = P["withers"][2] + 0.05 * k
    for side, sx in (("L", 1), ("R", -1)):
        # the shoulder blade (owner, 15 Dec 2026: the front leg hangs from higher up): from near the
        # withers down and forward to the shoulder joint, which sits higher than the old leg top
        top = Vector((P["shoulder"][0] * 0.75 * sx, P["withers"][1] - 0.05 * k, H - 0.035 * k))
        joint = Vector((P["shoulder"][0] * sx, P["shoulder"][1] + 0.02 * k, P["shoulder"][2] + 0.05 * k))
        B.append(("scapula." + side, tuple(top), tuple(joint), r("shoulder", "withers"), "spine3", side))
        for name, a, b, parent in legs:
            pa = Vector(P[a]); pa.x *= sx
            pb = Vector(P[b]); pb.x *= sx
            if name == "upperarm":
                pa, parent = joint, "scapula"
            par = parent if parent.startswith(("spine", "head", "pelvis")) else parent + "." + side
            B.append((name + "." + side, tuple(pa), tuple(pb), r(a, b), par, side))
    return B


def build_armature(B):
    arm_data = bpy.data.armatures.new("rig")
    arm = bpy.data.objects.new("rig", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    X = Vector((1, 0, 0))
    for name, h, t, rad, parent, side in B:
        eb = arm_data.edit_bones.new(name)
        eb.head, eb.tail = Vector(h), Vector(t)
        y = (eb.tail - eb.head).normalized()
        z = X.cross(y)
        if z.length > 1e-4:
            eb.align_roll(z.normalized())       # local X = the dog's left-right axis
        if parent:
            eb.parent = arm_data.edit_bones[parent]
        eb.use_deform = name not in NON_DEFORM
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    return arm


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length


def skin(ob, B, offset=Vector()):
    """Weights by distance to each bone relative to its thickness; legs and ears only on their side."""
    bones = [(n, Vector(h), Vector(t), max(rad, 0.01), side) for n, h, t, rad, par, side in B if n not in NON_DEFORM + ("jaw",)]
    groups = {n: ob.vertex_groups.new(name=n) for n, *_ in bones}
    for v in ob.data.vertices:
        p = v.co + offset
        cand = []
        for n, h, t, rad, side in bones:
            if side == "L" and p.x < -0.004 or side == "R" and p.x > 0.004:
                continue
            d = seg_dist(p, h, t) / rad
            cand.append((d, n))
        cand.sort()
        top = cand[:3]
        ws = [1.0 / (d ** 4 + 1e-3) for d, _ in top]
        s = sum(ws)
        for (d, n), w in zip(top, ws):
            if w / s > 0.02:
                groups[n].add([v.index], w / s, "REPLACE")


def apply_mirror(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)
    old = ob.data
    ob.data = me
    return old


def key(pb, frame, rx=0.0, ry=0.0, rz=0.0):
    pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    pb.keyframe_insert("rotation_euler", frame=frame)


# Gaits (owner, 15 Dec 2026). Footfalls as (start, length) of each foot's stance in the stride.
#  walk: four beats, each foot lands separately, lateral sequence (hind left, fore left, hind right,
#        fore right); each foot down about 65% of the stride, so two and three feet on the ground in
#        turn; the hind foot reaches to near or just ahead of the fore foot's last print.
#  trot: two beats, diagonal pairs (hind left with fore right, then hind right with fore left).
#  gallop: rotary, with opposite leads (hind left, hind right, fore right, fore left: the footfalls go
#        round the dog) and two flights a stride, stretched out and gathered (a horse has one); a
#        flexible back lengthens the stride.
#  In every gait the head moves in a circle, not just up and down.
GAITS = {
    "walk": {"frames": 24, "stance": {"thigh.L": (0.0, 0.65), "upperarm.L": (0.25, 0.65),
                                      "thigh.R": (0.5, 0.65), "upperarm.R": (0.75, 0.65)},
             "front": 24, "hind": 24, "fold": 0.55, "flex": 1.5, "bob": 0.006, "bobs": 2, "head": 4,
             "tail": 0, "ears": 0, "jaw": -3, "flights": None},
    "trot": {"frames": 16, "stance": {"thigh.L": (0.0, 0.42), "upperarm.R": (0.0, 0.42),
                                      "thigh.R": (0.5, 0.42), "upperarm.L": (0.5, 0.42)},
             "front": 30, "hind": 28, "fold": 0.8, "flex": 1.5, "bob": 0.012, "bobs": 2, "head": 4,
             "tail": 25, "ears": 12, "jaw": -10, "flights": None},
    "run": {"frames": 16, "stance": {"thigh.L": (0.02, 0.24), "thigh.R": (0.08, 0.24),
                                     "upperarm.R": (0.47, 0.24), "upperarm.L": (0.54, 0.24)},
            "front": 44, "hind": 40, "fold": 1.0, "flex": 11, "bob": 0.028, "bobs": 2, "head": 5,
            "tail": 55, "ears": 32, "jaw": -16, "flights": (0.41, 0.9)},
}
# Limping (owner, 15 Dec 2026): like walking and running, but one paw is tucked up and never touches,
# so the other three compensate: the other leg of that pair steps a little toward the middle, the sound
# pair stays down longer and takes more of the weight, and the head lifts when the sore leg would land.
# A sore hind leg is lifted up (not held forward), its paw curled a little (owner, 15 Dec 2026).
for _g in ("walk", "trot"):
    for _end, _sound in (("fore", "thigh"), ("hind", "upperarm")):
        _G = dict(GAITS[_g])
        _G["stance"] = {b_: (st, min(0.8, ln + (0.12 if b_.startswith(_sound) else 0.08)))
                        for b_, (st, ln) in GAITS[_g]["stance"].items()}
        _G["lame"] = (_end, "R")         # the right paw of that end held up
        _G["ears"] = 15
        if _end == "fore":
            # owner: the sound front leg reaches further, and the back legs hop together to help
            _G["front"] = GAITS[_g]["front"] * 1.3
            l0 = _G["stance"]["thigh.L"]
            _G["stance"]["thigh.R"] = (l0[0] + 0.03, l0[1])
            _G["bob"] = GAITS[_g]["bob"] * 2.2
            _G["bobs"] = 1
        else:
            _G["hind"] = GAITS[_g]["hind"] * 1.3
        GAITS[_g + "_limp" + ("" if _end == "fore" else "_hind")] = _G


# Crabbing (owner, 15 Dec 2026): running off the gangline, the body angled to one side, the hind end
# swung out and the legs stepping across (often a badly sized harness). Tangled: a front leg caught
# over a line, held out to the side; the dog hobbles at a walk, looking back at it.
GAITS["crab"] = dict(GAITS["trot"], yaw=20, ears=8)
GAITS["tangle"] = dict(GAITS["walk"], lame=("fore", "L"), caught=True, ears=-10)
GAITS["tangle"]["stance"] = {b_: (st, min(0.8, ln + 0.1)) for b_, (st, ln) in GAITS["walk"]["stance"].items()}


def gait_cycle(arm, k, name):
    """One stride of a gait, looping (an action named after the gait)."""
    G = GAITS[name]
    frames = G["frames"]
    pose = arm.pose.bones
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create().action = act

    def smooth(t):
        return t * t * (3 - 2 * t)

    def leg(ph, start, length):
        """(swing angle from -1 back to +1 forward, fold 0..1, planted?)"""
        s_ = (ph - start) % 1
        if s_ < length:
            return 1 - 2 * (s_ / length), 0.0, True
        t = (s_ - length) / (1 - length)
        return -1 + 2 * smooth(t), math.sin(math.pi * t), False

    for f in range(frames + 1):
        ph = (f % frames) / frames
        w = 2 * math.pi * ph
        frame = f + 1
        if G["flights"]:
            ext, gath = G["flights"]
            up = 0.5 + 0.5 * math.cos(4 * math.pi * (ph - ext))          # high in each flight
            flex = math.cos(2 * math.pi * (ph - gath))                   # +1 gathered, -1 stretched
        else:
            up = 0.5 + 0.5 * math.cos(G["bobs"] * w)
            flex = math.sin(G["bobs"] * w)
        pose["root"].location = (0, 0, G["bob"] * k * up)
        pose["root"].keyframe_insert("location", frame=frame)
        fx = G["flex"]
        yaw = G.get("yaw", 0)                 # crabbing: the body angled off the line, the spine bowed back
        key(pose["root"], frame, rx=-0.3 * fx * flex, rz=yaw)
        key(pose["spine0"], frame, rx=-0.75 * fx * flex)
        key(pose["pelvis"], frame, rx=-0.75 * fx * flex)
        key(pose["spine1"], frame, rx=0.55 * fx * flex)
        key(pose["spine2"], frame, rx=0.45 * fx * flex, rz=-yaw * 0.35)
        key(pose["spine3"], frame, rx=-0.35 * fx * flex, rz=-yaw * 0.35)
        # the head in a circle: the neck's two joints a quarter-turn apart
        hb, hw = G["head"], G["bobs"] * w
        reach = -14 if name == "run" else (-8 if name == "trot" else -4)
        look_back = 35 if G.get("caught") else 0      # tangled: looking back at the caught leg
        key(pose["neck0"], frame, rx=reach + hb * math.sin(hw), rz=-yaw * 0.4 - look_back * 0.6)
        key(pose["neck1"], frame, rx=reach * 0.4 + hb * math.cos(hw), rz=-look_back * 0.5)
        key(pose["head"], frame, rx=-reach * 0.9 - hb * 0.8 * math.sin(hw))
        key(pose["jaw"], frame, rx=G["jaw"] - (3 * math.sin(4 * w) if name == "run" else 0))
        for i, n in enumerate(("tail0", "tail1", "tail2", "tail3", "tail4")):
            base = G["tail"] if i == 0 else G["tail"] * 0.4
            key(pose[n], frame, rx=base + 6 * math.sin(w - 0.8 * i), rz=4 * math.sin(w + i))
        for s_ in ("L", "R"):
            key(pose["ear." + s_], frame, rx=G["ears"])
        lame = G.get("lame")              # (end, side): which paw is held up
        if lame:
            # the head lifts as the sore paw would land (its stance starts)
            sore = ("upperarm." if lame[0] == "fore" else "thigh.") + lame[1]
            st = G["stance"][sore][0]
            lift = max(0.0, math.cos(2 * math.pi * (ph - st))) ** 2
            pose["neck0"].rotation_euler.x += math.radians((10 if lame[0] == "fore" else 5) * lift)
            pose["neck0"].keyframe_insert("rotation_euler", frame=frame)
        for side in ("L", "R"):
            # front leg
            if lame and lame == ("fore", side) and G.get("caught"):   # caught over a line: out to the side
                key(pose["upperarm." + side], frame, rx=30 + 8 * math.sin(w), rz=-35 if side == "L" else 35)
                key(pose["forearm." + side], frame, rx=-20)
                key(pose["fpaw." + side], frame, rx=-60)
            elif lame and lame == ("fore", side):               # held up and tucked, swinging a little
                key(pose["upperarm." + side], frame, rx=18 + 6 * math.sin(w))
                key(pose["forearm." + side], frame, rx=-55)
                key(pose["fpaw." + side], frame, rx=-95)
            else:
                a, fold, planted = leg(ph, *G["stance"]["upperarm." + side])
                fold *= G["fold"]
                up_ = G["front"] * a
                fore = -26 * fold
                inward = lame and lame[0] == "fore"           # the other front leg steps toward the middle
                cross = -0.45 * yaw * a                       # crabbing: the step goes across
                key(pose["upperarm." + side], frame, rx=up_, rz=((8 if side == "L" else -8) if inward else 0) + cross)
                key(pose["forearm." + side], frame, rx=fore)
                key(pose["fpaw." + side], frame, rx=-(up_ + fore) if planted else -85 * fold)
            # hind leg
            if lame and lame == ("hind", side):               # lifted up under the body, paw curled a little
                key(pose["thigh." + side], frame, rx=8 + 4 * math.sin(w))
                key(pose["shin." + side], frame, rx=-62)
                key(pose["meta." + side], frame, rx=58)
                key(pose["hpaw." + side], frame, rx=-28)
            else:
                a, fold, planted = leg(ph, *G["stance"]["thigh." + side])
                fold *= G["fold"]
                th = G["hind"] * a
                shin = -42 * fold
                meta = 52 * fold
                inward = lame and lame[0] == "hind"           # the other hind leg steps toward the middle
                cross = 0.45 * yaw * a
                key(pose["thigh." + side], frame, rx=th, rz=((-6 if side == "L" else 6) * -1 if inward else 0) + cross)
                key(pose["shin." + side], frame, rx=shin)
                key(pose["meta." + side], frame, rx=meta)
                key(pose["hpaw." + side], frame, rx=-(th + shin + meta) if planted else -40 * fold)
    return act


def _aim(arm, pb, direction):
    from mathutils import Matrix
    d = (pb.tail - pb.head).normalized()
    q = d.rotation_difference(Vector(direction).normalized())
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def plant_feet(arm, act, name):
    """Pin each paw while it is down (owner: the feet should be on the ground): from landing to lift-off
    the pad stays at snow height and slides straight back at an even speed (the ground going by under a
    dog running in place), the leg's two upper bones re-solved to reach it, the paw kept as it was."""
    G = GAITS[name]
    frames = G["frames"]
    sc = bpy.context.scene
    pose = arm.pose.bones
    arm.animation_data.action = act
    legs = {"upperarm": ("forearm", ("fpaw",)), "thigh": ("shin", ("meta", "hpaw"))}
    lame = G.get("lame")

    def pad(side, top):
        b = pose[legs[top][1][-1] + "." + side]
        return (b.head + b.tail) / 2

    # snow height of each pad at rest
    saved = arm.animation_data.action
    arm.animation_data.action = None
    for pb_ in pose:
        pb_.rotation_euler = (0, 0, 0)
        pb_.location = (0, 0, 0)
    bpy.context.view_layer.update()
    rest = {(s_, t): pad(s_, t).z for s_ in "LR" for t in legs}
    arm.animation_data.action = saved

    def at(ph):
        f = 1 + ph * frames
        sc.frame_set(int(f), subframe=f - int(f))
        bpy.context.view_layer.update()
    ends = {}
    for top in legs:
        for s_ in "LR":
            if lame and lame == (("fore" if top == "upperarm" else "hind"), s_):
                continue
            st, ln = G["stance"][top + "." + s_]
            at(st % 1)
            p0 = pad(s_, top).copy()
            at((st + ln) % 1)
            p1 = pad(s_, top).copy()
            ends[(s_, top)] = (st, ln, p0, p1)
    for f in range(frames + 1):
        ph = (f % frames) / frames
        sc.frame_set(f + 1)
        bpy.context.view_layer.update()
        for (s_, top), (st, ln, p0, p1) in ends.items():
            u = ((ph - st) % 1) / ln
            if u > 1:
                continue
            want = p0.lerp(p1, u)
            want.z = rest[(s_, top)]
            upper, lower = pose[top + "." + s_], pose[legs[top][0] + "." + s_]
            kids = [pose[c + "." + s_] for c in legs[top][1]]
            keep = [c.matrix.copy() for c in kids]
            end0 = lower.tail.copy()
            target = end0 + (want - pad(s_, top))
            H = upper.head.copy()
            a, b = upper.length, lower.length
            d = max(min((target - H).length, a + b - 1e-4), abs(a - b) + 1e-4)
            uu = (target - H).normalized()
            hint = upper.tail - H
            side = hint - uu * hint.dot(uu)
            side = side.normalized() if side.length > 1e-6 else Vector((0, 1, 0))
            x = (a * a - b * b + d * d) / (2 * d)
            K = H + uu * x + side * math.sqrt(max(a * a - x * x, 0.0))
            _aim(arm, upper, K - H)
            _aim(arm, lower, target - lower.head)
            from mathutils import Matrix
            for c, m in zip(kids, keep):             # the paw keeps its angle, moved with the leg
                c.matrix = Matrix.Translation(c.head - m.to_translation()) @ m
                bpy.context.view_layer.update()
            for b_ in [upper, lower] + kids:
                b_.rotation_euler = b_.matrix_basis.to_euler("XYZ")
                b_.keyframe_insert("rotation_euler", frame=f + 1)


def scoop_action(arm):
    """Scooping snow on the run (owner, 15 Dec 2026): the head dips to the inside, mouth open for a bite
    of snow (the spray is a particle effect in the game), then back to the centre with no correction.
    Neck, head and jaw only, to play over a trot or run; 20 frames."""
    pose = arm.pose.bones
    act = bpy.data.actions.new("scoop_snow")
    act.use_fake_user = True
    arm.animation_data_create().action = act
    for f in range(21):
        t = f / 20
        dip = math.sin(math.pi * min(1.0, t / 0.7)) if t < 0.7 else 0.0
        key(pose["neck0"], f + 1, rx=-45 * dip, rz=22 * dip)
        key(pose["neck1"], f + 1, rx=-20 * dip, rz=12 * dip)
        key(pose["head"], f + 1, rx=-15 * dip, ry=10 * dip)
        key(pose["jaw"], f + 1, rx=-24 * max(0.0, math.sin(math.pi * min(1.0, max(0.0, (t - 0.2) / 0.4)))))
    return act


def make_collar(body, arm, width=0.018, thick=0.005):
    import bmesh
    from mathutils import Matrix
    pb = arm.data.bones["neck1"]
    c, d = pb.head_local.copy(), (pb.tail_local - pb.head_local).normalized()
    ring = [v.co for v in body.data.vertices if abs((v.co - c).dot(d)) < 0.015]
    rad = max(((v - c) - d * (v - c).dot(d)).length for v in ring) + 0.006
    me = bpy.data.meshes.new("collar")
    bm = bmesh.new()
    n = 28
    q = d.to_track_quat("Z", "Y")
    rows = []
    for i in range(n):
        a = 2 * math.pi * i / n
        rows.append([bm.verts.new(c + q @ Vector((math.cos(a) * r_, math.sin(a) * r_, z)))
                     for r_, z in ((rad, -width / 2), (rad, width / 2), (rad + thick, width / 2), (rad + thick, -width / 2))])
    for i in range(n):
        A, B = rows[i], rows[(i + 1) % n]
        for j in range(4):
            bm.faces.new((A[j], A[(j + 1) % 4], B[(j + 1) % 4], B[j]))
    # the D-ring under the throat
    low = min(range(n), key=lambda i: (c + q @ Vector((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0))).z)
    a0 = 2 * math.pi * low / n
    rc = c + q @ Vector((math.cos(a0) * (rad + thick + 0.012), math.sin(a0) * (rad + thick + 0.012), 0))
    out = (rc - c).normalized()
    ring_v = []
    for i in range(12):
        t = 2 * math.pi * i / 12
        ring_v.append([bm.verts.new(rc + (out * math.cos(t) + d * math.sin(t)) * 0.012 + (out * math.cos(t) + d * math.sin(t)) * dd)
                       for dd in (-0.002, 0.002)])
    for i in range(12):
        A, B = ring_v[i], ring_v[(i + 1) % 12]
        bm.faces.new((A[0], A[1], B[1], B[0]))
    bm.to_mesh(me)
    bm.free()
    me.materials.append(coats.plain("collar", (0.05, 0.25, 0.55, 1), 0.5))
    ob = bpy.data.objects.new(body.name.replace("_blockout", "") + "_collar", me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = arm
    ob.parent_type = "BONE"
    ob.parent_bone = "neck1"
    bpy.context.view_layer.update()
    ob.matrix_world = Matrix.Identity(4)
    ob.hide_render = True
    return ob


def add_hackles(body, P, k):
    """Hackles (owner, 15 Dec 2026: an angry dog's hackles go up): a shape key that raises the fur along
    the top line from behind the ears to the base of the tail, strongest over the shoulders and the rump,
    in uneven tufts. Exported as a blend shape; the game turns it up with the snarl."""
    if not body.data.shape_keys:
        body.shape_key_add(name="Basis")
    sk = body.shape_key_add(name="hackles")
    cr, nk = Vector(P["croup"]), Vector(P["neck"])
    wi = Vector(P["withers"])
    for v in body.data.vertices:
        c = v.co
        if not (cr.y - 0.02 * k < c.y < nk.y + 0.01 * k) or abs(c.x) > 0.05 * k:
            continue
        t = (c.y - cr.y) / (nk.y - cr.y)
        top = cr.z + (nk.z - cr.z) * t + 0.02 * k * math.sin(math.pi * t)
        if c.z < top - 0.05 * k:
            continue
        across = 1 - abs(c.x) / (0.05 * k)
        along = 0.55 + 0.45 * max(math.exp(-((c.y - wi.y) / (0.12 * k)) ** 2), math.exp(-((c.y - cr.y) / (0.1 * k)) ** 2))
        tuft = 0.6 + 0.4 * ((v.index * 7919) % 11) / 10
        lift = 0.04 * k * across * along * tuft
        sk.data[v.index].co = c + (v.normal * 0.6 + Vector((0, 0, 0.4))).normalized() * lift
    sk.value = 0.0
    return sk


def emotion_actions(arm):
    """How the dogs show what they feel (owner, 15 Dec 2026).
    snarl: angry (owner's photo): a broad stance with all four paws down, the shoulders lower than the
           hips, head down, ears back, tail straight out behind, mouth open on the teeth; a slight shudder
           (the game raises the hackles blend shape with it).
    flinch_paw: a friendly dog caught in a fight: leaning and turning away, ears half back, tail low, one
           front paw circling in the air asking the musher to untie it."""
    pose = arm.pose.bones
    acts = {}
    for name in ("snarl", "flinch_paw"):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data_create().action = act
        acts[name] = act
        for f in range(17):
            w = 2 * math.pi * f / 16
            fr = f + 1
            if name == "snarl":
                sh = math.sin(4 * w)
                key(pose["root"], fr, rx=-12)                # shoulders lower than the hips
                key(pose["spine0"], fr, rx=6)
                key(pose["neck0"], fr, rx=-34 + 1.5 * sh)     # head down and forward
                key(pose["neck1"], fr, rx=-14)
                key(pose["head"], fr, rx=4)
                key(pose["jaw"], fr, rx=-24 - 2 * sh)
                key(pose["ear.L"], fr, 100, 0, -22)          # flat back against the head and neck
                key(pose["ear.R"], fr, 100, 0, 22)
                key(pose["tail0"], fr, rx=88)                # owner: the tail straight out behind
                for i, t in enumerate(("tail1", "tail2", "tail3", "tail4")):
                    key(pose[t], fr, rx=-6, rz=2 * sh)
                # owner's photo: front legs braced wide, head low, hind legs spread, all four paws down
                for sd in ("L", "R"):
                    o = -1 if sd == "L" else 1
                    key(pose["upperarm." + sd], fr, rx=6, rz=18 * o)
                    key(pose["forearm." + sd], fr, rx=-4)
                    key(pose["fpaw." + sd], fr, rx=-2)
                    key(pose["thigh." + sd], fr, rx=-4, rz=10 * o)
            else:
                key(pose["root"], fr, rz=-14)                # turned away (a turn on the snow: feet stay down)
                key(pose["spine2"], fr, rz=-8)
                key(pose["neck0"], fr, rx=-10, rz=-26)
                key(pose["neck1"], fr, rz=-14)
                key(pose["head"], fr, rx=-6, ry=-12)
                key(pose["ear.L"], fr, 40, 0, -10)
                key(pose["ear.R"], fr, 40, 0, 10)
                key(pose["tail0"], fr, rx=45, rz=6 * math.sin(2 * w))
                # owner: the elbow goes round in counterclockwise circles (seen from in front of the dog)
                # while the wrist bends and the paw dangles; the other three feet stay on the snow
                up = 68 + 12 * math.sin(w)
                key(pose["upperarm.L"], fr, rx=up, rz=-14 * math.cos(w))
                key(pose["forearm.L"], fr, rx=-up + 48)      # the forearm reaches forward from the circling elbow
                key(pose["fpaw.L"], fr, rx=-105 - 10 * math.sin(w + 0.8))  # limp at the wrist, the paw dangling
    return acts


def breathe_action(arm):
    """Sleeping (owner, 15 Dec 2026): sleep is one of the lying poses (curled, lying straight, or lying
    with the hip tilted), on a neck collar and chain. This slow breath plays over any of them: the ribs
    (spine1, spine2) rise and fall, the head settles a little; 48 frames at 24 fps (two seconds)."""
    pose = arm.pose.bones
    act = bpy.data.actions.new("breathe")
    act.use_fake_user = True
    arm.animation_data_create().action = act
    for f in range(49):
        b = 0.5 - 0.5 * math.cos(2 * math.pi * f / 48)
        key(pose["spine1"], f + 1, rx=1.5 * b)
        key(pose["spine2"], f + 1, rx=-1.5 * b)
        key(pose["head"], f + 1, rx=-1.0 * b)
    return act


def wag_cycle(arm, k, name, frames, amp, hips=0.0):
    """A wag: driven from the tail's base, each joint following the one before a little later and wider,
    so the tip whips; the tail carried up. hips: the happy wag that swings the hips too."""
    pose = arm.pose.bones
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create().action = act
    for f in range(frames + 1):
        w = 2 * math.pi * (f % frames) / frames
        frame = f + 1
        key(pose["tail0"], frame, rx=-12, rz=amp * math.sin(w))
        for i, n in enumerate(("tail1", "tail2", "tail3", "tail4")):
            key(pose[n], frame, rx=-4, rz=amp * (0.6 + 0.1 * i) * math.sin(w - 0.55 * (i + 1)))
        key(pose["pelvis"], frame, rz=hips * math.sin(w + math.pi))
        key(pose["ear.L"], frame, rx=10)
        key(pose["ear.R"], frame, rx=10)
        key(pose["jaw"], frame, rx=-12)
    return act


# Ear expressions (owner, 15 Dec 2026), small actions on the ear bones (and a head tilt) to play over
# any gait or pose: upright and turned front and centre = concerned or focused; tucked back = upset or
# uncomfortable; a twitching ear = thinking or confused. A bent ear: the tip folded (a dog's own look).
def ear_actions(arm):
    pose = arm.pose.bones
    acts = {}

    def new(name):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data_create().action = act
        acts[name] = act
        return act
    for name, spec in (("ears_focused", {"ear.L": (-22, 0, 14), "ear.R": (-22, 0, -14)}),
                       ("ears_back", {"ear.L": (75, 0, -20), "ear.R": (75, 0, 20), "ear_tip.L": (15, 0, 0), "ear_tip.R": (15, 0, 0)}),
                       ("ear_bent", {"ear_tip.L": (-75, 0, 0)})):
        new(name)
        for f in (1, 2):
            for b in ("ear.L", "ear.R", "ear_tip.L", "ear_tip.R"):
                key(pose[b], f, *spec.get(b, (0, 0, 0)))
    new("ear_twitch")                         # one ear flicks twice, the head tilts (thinking, confused)
    flick = {1: 0, 2: 45, 3: 10, 4: 0, 6: 0, 7: 40, 8: 5, 9: 0, 12: 0}
    for f in range(1, 13):
        v = flick.get(f, 0)
        key(pose["ear.R"], f, v, 0, -v * 0.4)
        key(pose["ear.L"], f, -8, 0, 0)
        key(pose["head"], f, 0, 12, 0)
    return acts


def rig_diagram(sc, cam, arm, path):
    """The rig drawn over the dog at rest: every bone a line, joints dots, end points ringed and named."""
    from bpy_extras.object_utils import world_to_camera_view
    img = Image.open(path).convert("RGB")
    d = ImageDraw.Draw(img)
    W, Hh = img.size

    def px(v):
        c = world_to_camera_view(sc, cam, arm.matrix_world @ v)
        return (c.x * W, (1 - c.y) * Hh)
    ends = {"chin": "under the chin", "cheek.L": "cheek", "tail0": "tail base", "tail_tip": "tail tip",
            "scapula.L": "shoulder blade", "ear_tip.L": "ear tip",
            "fpaw.L": "front paw point", "hpaw.L": "hind paw point", "pelvis": "pelvis", "ear.L": "ear fold"}
    for pb in arm.pose.bones:
        if pb.name == "root":
            continue
        a, b = px(pb.head), px(pb.tail)
        col = (40, 90, 200) if pb.name.endswith(".R") else (210, 60, 40) if pb.name.endswith(".L") else (30, 30, 30)
        d.line([a, b], fill=col, width=2)
        d.ellipse([a[0] - 2, a[1] - 2, a[0] + 2, a[1] + 2], fill=col)
    font = ImageFont.load_default()
    for n, lab in ends.items():
        if n not in arm.pose.bones:
            continue
        pb = arm.pose.bones[n]
        p = px(pb.head if n in ("tail0", "pelvis") else pb.tail)
        d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], outline=(0, 140, 60), width=2)
        d.text((p[0] + 7, p[1] - 6), lab, fill=(0, 110, 50), font=font)
    img.save(path)


def footfall_chart(path, font):
    """Each gait's footfalls as bars (the usual gait diagram), to check the timing at a glance."""
    legs = [("hind left", "thigh.L"), ("fore left", "upperarm.L"), ("hind right", "thigh.R"), ("fore right", "upperarm.R")]
    W, rowh = 600, 18
    im = Image.new("RGB", (W + 110, len(GAITS) * (rowh * 4 + 40)), (255, 255, 255))
    d = ImageDraw.Draw(im)
    y = 6
    for name, G in GAITS.items():
        if "stance" not in G:
            continue
        d.text((4, y), name, fill=(20, 20, 20), font=font)
        y += 16
        for lab, b in legs:
            st, ln = G["stance"][b]
            d.text((4, y + 3), lab, fill=(60, 60, 60), font=font)
            for seg in ((st, min(1.0, st + ln)), (0.0, max(0.0, st + ln - 1))):
                if seg[1] > seg[0]:
                    d.rectangle([100 + seg[0] * W, y + 2, 100 + seg[1] * W, y + rowh - 3], fill=(60, 90, 140))
            y += rowh
        y += 22
    im.save(path)


def main():
    sid = sys.argv[1]
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", sid + ".json")))
    C = S["coat"]["colours"]
    out = os.path.join(HERE, "..", "out", sid)
    rd = os.path.join(out, "run")
    os.makedirs(rd, exist_ok=True)
    coats.HP.update(json.load(open(os.path.join(out, "coat_params.json"))))
    sc, cam = views.setup(os.path.abspath(os.path.join(out, "blockout.blend")))
    sc.cycles.samples = 16
    P, R, E, F = blockout.skeleton(S)
    J = F["jaw"]
    k = S["body"]["withers_height"]["base"] / 0.62
    H = S["body"]["withers_height"]["base"]
    D = H * S["body"]["chest_depth_to_height"]["base"]
    body = [o for o in sc.objects if o.name.endswith("_blockout")][0]
    jaw = [o for o in sc.objects if o.name.endswith("_jaw")][0]
    for o in list(body.children):
        if o is not jaw:
            o.hide_render = True                      # fur option 1: no cards; no harness for this run
    bpy.context.view_layer.update()
    sun = [o for o in sc.objects if o.name == "sun"][0]
    sun_dir = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()

    # the painted-stroke coat (fur option 1)
    fur_styles.unwrap(body)
    smap = bpy.data.images.load(fur_styles.stroke_map(body.data, P, k, H, D, os.path.join(out, "fur_strokes.png")))
    smap.pack()
    base = coats.coat_material(COAT, C, 2.0, coats.HP.get("heart"))
    coat_m = fur_styles.modulated(base, smap, sun_dir)
    mats = {"coat": coat_m, "eyes": coats.eyes_material(COAT, C),
            "nose": coats.plain("nose_c", coats.lin(C[COAT["nose"]]), 0.3),
            "pads": coats.plain("pads_c", coats.lin(C[COAT["pads"]]), 0.7)}
    for o in (body, jaw):
        for i, slot in enumerate(o.material_slots):
            if coats.SLOTS[i] in mats:
                slot.link = "OBJECT"
                slot.material = mats[coats.SLOTS[i]]

    # the rig
    jaw_world = jaw.matrix_world.copy()
    jaw.parent = None
    jaw.matrix_world = jaw_world
    apply_mirror(body)
    apply_mirror(jaw)
    B = bones_from_skeleton(P, R, J, k)
    arm = build_armature(B)
    skin(body, B)
    add_hackles(body, P, k)
    # the X-back harness rides on the rig too (on and off in the game; hidden in these renders)
    harness = [o for o in sc.objects if o.name.endswith("_harness") and "_fur" not in o.name]
    for hz in harness:
        hw_ = hz.matrix_world.copy()
        hz.parent = None
        hz.matrix_world = hw_
        apply_mirror(hz)
        bpy.context.view_layer.update()
        skin(hz, B, offset=hz.matrix_world.translation - body.matrix_world.translation)
        hm = hz.modifiers.new("Armature", "ARMATURE")
        hm.object = arm
        hz.parent = arm
        hz.matrix_world = hw_
        hz.data.materials.clear()
        hz.data.materials.append(coats.plain("harness", (0.7, 0.08, 0.08, 1), 0.6))
        hz.hide_render = True
    # the neck collar (owner, 15 Dec 2026: off the sled the dogs wear a collar on a chain): a flat
    # band round the middle of the neck with a ring underneath for the chain, riding on the neck bone
    collar = make_collar(body, arm)
    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    body.parent = arm
    jaw.parent = arm
    jaw.parent_type = "BONE"
    jaw.parent_bone = "jaw"
    bpy.context.view_layer.update()
    jaw.matrix_world = jaw_world
    # the rig at rest, drawn over the dog: side, above, front
    font = ImageFont.load_default()
    arm.animation_data_create().action = None
    bpy.context.view_layer.update()
    diag = []
    for nm, pos, tgt in (("side", (1.6, 0.0, 0.45), (0, 0.0, 0.4)), ("above", (0.01, 0.0, 2.2), (0, 0.0, 0.4)),
                         ("front", (0.0, 1.8, 0.55), (0, 0.0, 0.4))):
        cam.data.type = "PERSP"
        cam.data.lens = 40
        views.look(cam, pos, tgt)
        fp = os.path.join(rd, f"rig-{nm}.png")
        views.render(sc, fp, 520, 440)
        rig_diagram(sc, cam, arm, fp)
        diag.append(fp)
    sheet = Image.new("RGB", (3 * 530, 450), (255, 255, 255))
    for i, fp in enumerate(diag):
        sheet.paste(Image.open(fp), (i * 530, 0))
    sheet.save(os.path.join(rd, "rig.png"))
    acts = {g: gait_cycle(arm, k, g) for g in GAITS}
    for g, act in acts.items():
        plant_feet(arm, act, g)
    acts["scoop_snow"] = scoop_action(arm)
    GAITS["scoop_snow"] = {"frames": 20}
    acts["breathe"] = breathe_action(arm)
    full = (0.0, 0.999)                      # every paw down for the whole loop, except the circling one
    for nm_, a_ in emotion_actions(arm).items():
        acts[nm_] = a_
        GAITS[nm_] = {"frames": 16, "stance": {b_: full for b_ in ("thigh.L", "thigh.R", "upperarm.L", "upperarm.R")}}
        if nm_ == "flinch_paw":
            GAITS[nm_]["lame"] = ("fore", "L")
        plant_feet(arm, a_, nm_)
    GAITS["breathe"] = {"frames": 48}
    ears = ear_actions(arm)
    acts["wag"] = wag_cycle(arm, k, "wag", 12, 26)
    acts["wag_happy"] = wag_cycle(arm, k, "wag_happy", 8, 36, hips=6)
    GAITS["wag"] = {"frames": 12}
    GAITS["wag_happy"] = {"frames": 8}
    sc.render.fps = 24
    footfall_chart(os.path.join(rd, "footfalls.png"), font)
    render_only = sys.argv[2:] or list(acts)
    for g, act in acts.items():
        if g not in render_only:
            continue
        arm.animation_data.action = act
        frames = GAITS[g]["frames"]
        sc.frame_start, sc.frame_end = 1, frames
        seqs = {}
        for nm, pos, tgt, lens in (("side", (1.7, 0.05, 0.55), (0, 0.0, 0.42), 40),
                                   ("sled", (0.4, -1.5, 1.05), (0, 0.05, 0.4), 35)):
            cam.data.type = "PERSP"
            cam.data.lens = lens
            views.look(cam, pos, tgt)
            files = []
            for f in range(1, frames + 1):
                sc.frame_set(f)
                fp = os.path.join(rd, f"{g}-{nm}-{f:02d}.png")
                views.render(sc, fp, 420, 360)
                files.append(fp)
            seqs[nm] = files
            ims = [Image.open(x).convert("RGB") for x in files]
            ims[0].save(os.path.join(rd, f"{g}-{nm}.gif"), save_all=True, append_images=ims[1:],
                        duration=1000 // 24 * 2, loop=0)
        cols = 8
        rows_side = (frames + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 210, 2 * rows_side * 180), (255, 255, 255))
        for row, nm in enumerate(("side", "sled")):
            for i, fp in enumerate(seqs[nm]):
                im = Image.open(fp).convert("RGB").resize((210, 180))
                sheet.paste(im, ((i % cols) * 210, (row * rows_side + i // cols) * 180))
        sheet.save(os.path.join(rd, f"{g}-sheet.png"))
    # the ears' expressions, close up on the head (front three-quarter)
    if "ears" in render_only:
        cells = []
        head = Vector((0, 0.45, 0.68))
        for name, act in [("rest", None)] + list(ears.items()):
            arm.animation_data.action = act
            frames = [1] if name != "ear_twitch" else list(range(1, 13))
            files = []
            for f in frames:
                sc.frame_set(f)
                cam.data.lens = 60
                pair = []
                for tag, pos in (("front", (0.0, 1.1, 0.8)), ("side", (0.9, 0.45, 0.85))):
                    views.look(cam, pos, (0, 0.45, 0.74))
                    fp = os.path.join(rd, f"{name}-{tag}-{f:02d}.png")
                    views.render(sc, fp, 160, 300)
                    pair.append(fp)
                both = Image.new("RGB", (320, 300))
                for i, x in enumerate(pair):
                    both.paste(Image.open(x).convert("RGB"), (160 * i, 0))
                fp = os.path.join(rd, f"{name}-{f:02d}.png")
                both.save(fp)
                files.append(fp)
            if len(files) > 1:
                ims = [Image.open(x).convert("RGB") for x in files]
                ims[0].save(os.path.join(rd, "ear_twitch.gif"), save_all=True, append_images=ims[1:], duration=80, loop=0)
            cells.append((name, files[1] if len(files) > 1 else files[0]))
        sheet = Image.new("RGB", (len(cells) * 326, 322), (255, 255, 255))
        for i, (name, fp) in enumerate(cells):
            sheet.paste(Image.open(fp).convert("RGB"), (i * 326, 20))
            ImageDraw.Draw(sheet).text((i * 326 + 4, 4), name.replace("_", " "), fill=(20, 20, 20), font=font)
        sheet.save(os.path.join(rd, "ears.png"))
    arm.animation_data.action = acts["run"]

    # export for Godot: body, jaw, rig and the run
    bpy.ops.object.select_all(action="DESELECT")
    for o in [arm, body, jaw, collar] + harness:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "rigged.glb")), use_selection=True,
                              export_vertex_color="ACTIVE", export_animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "rigged.blend")))
    print(os.path.join(rd, "run-sheet.png"))


if __name__ == "__main__":
    main()
