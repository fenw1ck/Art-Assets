"""Held poses for the sled dog (owner, 15 Dec 2026), on the rig from rig.py.

Rotations are in degrees on each bone's own axes: x bends in the side view (positive swings a leg
forward, lifts the nose, sends the tail back and down, lays the ears back); y rolls a bone about its
length (a head tilt, a twisted pelvis); z bends sideways (positive bends the spine toward the dog's
right; on a leg, positive swings it toward the dog's right). Each pose is settled so its lowest point
rests on the snow.

  play_bow       front end down, front legs stretched out on the ground, back legs straight and
                 spread, rump up, back arched, head up and tilted
  jump_up        up on spread back legs, front legs reaching out (onto a person), back arched, head up
  curl           curled so the nose rests just behind the tail; front legs tucked under; the lower jaw
                 on the thigh as a pillow (a cat curls deeper; a moose or rabbit tucks its legs under)
  lie_straight   lying down, elbows under the shoulders, front legs ahead, jaw on straight paws; back
                 legs tucked, each thigh an arc with its paw beside the ribs
  lie_crossed    the same with crossed paws, and the hips twisted so both back paws are to one side and
                 one thigh carries the weight
  sit_straight   sitting square
  sit_cocked     sitting with the hip cocked to one side

    python3.11 engine/animals/poses.py alaskan_husky      (after rig.py)
"""
import json, os, sys, math
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import views

L, R = ".L", ".R"


def both(name, x=0, y=0, z=0, mirror_z=True):
    """The same bend on both sides (z mirrored, so a splay is outward on both)."""
    return {name + L: (x, y, -z if mirror_z else z), name + R: (x, -y, z)}


POSES = {
    "play_bow": {
        "root": (-24, 0, 0),
        "spine0": (8, 0, 0), "pelvis": (8, 0, 0), "spine1": (-6, 0, 0), "spine2": (-6, 0, 0), "spine3": (-4, 0, 0),
        **both("upperarm", 75), **both("forearm", 40), **both("fpaw", -25),
        **both("thigh", 20, 0, 10), **both("shin", -6), **both("meta", 4), **both("hpaw", 0),
        "neck0": (28, 0, 0), "neck1": (10, 0, 0), "head": (6, 0, 14),
        "tail0": (-15, 0, 0), "tail1": (-10, 0, 0), "ear.L": (-8, 0, 0), "ear.R": (-8, 0, 0), "jaw": (-14, 0, 0),
    },
    "jump_up": {
        "root": (58, 0, 0),
        "spine0": (-6, 0, 0), "pelvis": (-6, 0, 0), "spine1": (6, 0, 0), "spine2": (6, 0, 0), "spine3": (4, 0, 0),
        **both("upperarm", 25), **both("forearm", 35), **both("fpaw", -10),
        **both("thigh", -40, 0, 14), **both("shin", -22), **both("meta", 4), **both("hpaw", 50),
        "neck0": (-30, 0, 0), "neck1": (-15, 0, 0), "head": (-25, 0, -12),
        "tail0": (40, 0, 0), "ear.L": (-10, 0, 0), "ear.R": (-10, 0, 0), "jaw": (-16, 0, 0),
    },
    "curl": {
        # (owner, 15 Dec 2026) think of a box round the dog: its long side, along the flank, lies on the
        # snow: one back leg, the belly, the same-side front leg, the neck, cheek and nose all touch the
        # ground, so the dog lies fully on its side and the back and neck round belly-in into a ring.
        # The paws are bundled tight in front of the belly with the pads showing: the back legs
        # straightened under the body, the front legs curled up. The tail wraps round to the nose.
        "root": (0, 90, 0), "_ik": "curl",
        "pelvis": (25, 0, 0), "spine0": (-40, 0, 0), "spine1": (-45, 0, 0), "spine2": (-45, 0, 0), "spine3": (-35, 0, 0),
        "neck0": (-50, 0, 0), "neck1": (-35, 0, 0), "head": (-20, 0, 0),
        **both("upperarm", -20), **both("forearm", 135), **both("fpaw", -80),
        "tail0": (80, 0, 0), "tail1": (40, 0, 0), "tail2": (40, 0, 0), "tail3": (35, 0, 0), "tail4": (30, 0, 0),
        "ear.L": (25, 0, 0), "ear.R": (25, 0, 0),
    },
    "tangled_down": {
        # (owner, 15 Dec 2026) the dog that needs saving now: down on the snow, caught by the line round its
        # legs or neck, butt up in the air and legs sticking out at odd angles; the most urgent tangle
        "root": (0, 70, 0),
        "pelvis": (-25, -55, 0), "spine0": (0, -20, 10), "spine1": (-10, 0, 10), "spine2": (-10, 0, 0),
        "neck0": (-20, 0, 45), "neck1": (-15, 0, 25), "head": (-10, 35, 10),
        "upperarm.L": (75, 0, 20), "forearm.L": (-10, 0, 0), "fpaw.L": (-20, 0, 0),
        "upperarm.R": (-45, 0, -10), "forearm.R": (60, 0, 0), "fpaw.R": (-40, 0, 0),
        "thigh.L": (-50, 0, 45), "shin.L": (-20, 0, 0), "meta.L": (10, 0, 0),
        "thigh.R": (70, 0, -10), "shin.R": (-90, 0, 0), "meta.R": (60, 0, 0),
        "tail0": (30, 0, 20), "tail1": (10, 0, 15),
        "ear.L": (60, 0, 0), "ear.R": (60, 0, 0), "jaw": (-14, 0, 0),
    },
    "lie_straight": {
        # on the belly, elbows under the shoulders, front legs flat ahead; the cheek rests on the tops of
        # the forearms with the nose pointing off to one side; back legs tucked against the stomach; the
        # tail tucked along one side round the thigh
        "_ik": "lie", **both("upperarm", 18), **both("forearm", 98), **both("fpaw", -64),
        **both("thigh", 85, 0, -12), **both("shin", -120), **both("meta", 70), **both("hpaw", -20),
        "neck0": (-38, 0, 22), "neck1": (-20, 0, 20), "head": (0, 80, 15),
        "tail0": (100, 0, 25), "tail1": (8, 0, 40), "tail2": (4, 0, 40), "tail3": (0, 0, 35), "tail4": (0, 0, 30),
        "ear.L": (6, 0, 0), "ear.R": (6, 0, 0),
    },
    "lie_crossed": {
        # front paws crossed (right over left); the hips tilted: the pelvis rolls so the left thigh lies
        # flat on the snow carrying the back end while the chest stays square; the right leg folds over
        "_ik": "lie_cross", "_tilt": "L", **both("upperarm", 18), **both("forearm", 98), **both("fpaw", -64),
        **both("thigh", 85, 0, -12), **both("shin", -125), **both("meta", 75), **both("hpaw", -20),
        "pelvis": (0, -45, 0), "spine0": (0, -15, 0),
        "neck0": (-35, 0, -20), "neck1": (-20, 0, -20), "head": (0, -80, -15),
        "tail0": (100, 0, 25), "tail1": (8, 0, 40), "tail2": (4, 0, 40), "tail3": (0, 0, 35), "tail4": (0, 0, 30),
        "ear.L": (6, 0, 0), "ear.R": (6, 0, 0),
    },
    "sit_straight": {
        # hips on the snow; back paws planted ahead of the hocks; thighs rounded up; from the front the
        # back legs make a slight V (knees out, paws in); the tail curls forward to hug one back leg
        "root": (56, 0, 0), "_ik": "sit",
        "spine0": (-10, 0, 0), "pelvis": (-10, 0, 0), "spine1": (4, 0, 0), "spine2": (4, 0, 0),
        **both("upperarm", -54), **both("forearm", -6), **both("fpaw", 6),
        **both("thigh", 138, 0, 18), **both("shin", -165, 0, -16), **both("meta", 128), **both("hpaw", -38),
        "neck0": (-30, 0, 0), "neck1": (-8, 0, 0), "head": (-5, 0, 0),
        "tail0": (70, 0, 45), "tail1": (0, 0, 45), "tail2": (0, 0, 42), "tail3": (0, 0, 38), "tail4": (0, 0, 30),
    },
    "sit_cocked": {
        # the tucked-leg sit (owner's photos, 15 Dec 2026): the spine stays upright and square; the
        # pelvis rolls so the right back leg flops out to the side, hock and paw on the snow out wide;
        # the left leg tucks as in the straight sit; the body leans a little toward the flopped leg
        "root": (56, 0, 0), "_ik": "sit", "_splay": "R",
        "spine0": (-10, 0, 0), "pelvis": (-10, 25, 0), "spine1": (4, -6, 0), "spine2": (4, -4, 0),
        **both("upperarm", -52), **both("forearm", -6), **both("fpaw", 6),
        "neck0": (-30, 0, 0), "neck1": (-8, 0, 0), "head": (-5, 14, 6),
        "tail0": (70, 0, -45), "tail1": (0, 0, -45), "tail2": (0, 0, -42), "tail3": (0, 0, -38), "tail4": (0, 0, -30),
    },
}


FINISHED = ("play_bow", "jump_up", "sit_straight")       # approved by the owner (15 Dec 2026)


def _ground(arm, body):
    arm.pose.bones["root"].location = (0, 0, 0)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    mw = ev.matrix_world
    zs = [(mw @ v.co).z for v in ev.data.vertices]
    arm.pose.bones["root"].location = (0, 0, -min(zs))     # rest the lowest point on the snow
    bpy.context.view_layer.update()


def _bake_ik(arm, end, target, pole, chain):
    """Solve one leg with Blender's IK (end bone's tail to target, knee or elbow toward the pole), then
    keep the result as plain rotations and remove the constraint, so the other actions are untouched."""
    sc = bpy.context.scene
    objs = []
    for nm, at in (("ik_target", target), ("ik_pole", pole)):
        e = bpy.data.objects.new(nm, None)
        e.location = at
        sc.collection.objects.link(e)
        objs.append(e)
    pb = arm.pose.bones[end]
    c = pb.constraints.new("IK")
    c.target, c.pole_target, c.chain_count = objs[0], objs[1], chain
    c.pole_angle = math.radians(-90)
    bpy.context.view_layer.update()
    bones, b = [], pb
    for _ in range(chain):
        bones.append(b)
        b = b.parent
    mats = {x.name: x.matrix.copy() for x in bones}
    pb.constraints.remove(c)
    for e in objs:
        bpy.data.objects.remove(e)
    for x in reversed(bones):                           # parent first, so each child sees its new parent
        bpy.context.view_layer.update()
        x.matrix_basis = arm.convert_space(pose_bone=x, matrix=mats[x.name], from_space="POSE", to_space="LOCAL")
        x.rotation_euler = x.matrix_basis.to_euler("XYZ")
    bpy.context.view_layer.update()


def _flatten(arm, bone):
    """Turn a paw bone about its X so it lies level on the snow (its world direction horizontal)."""
    pb = arm.pose.bones[bone]
    mw = arm.matrix_world
    d = (mw @ pb.tail) - (mw @ pb.head)
    pb.rotation_euler.x -= math.atan2(d.z, d.y)          # to pointing straight ahead, level
    bpy.context.view_layer.update()


def _aim(arm, bone, direction):
    """Turn a bone in place (about its head) so it points along a world direction; children follow."""
    from mathutils import Matrix
    pb = arm.pose.bones[bone]
    d = (pb.tail - pb.head).normalized()
    q = d.rotation_difference(Vector(direction).normalized())
    h = pb.head.copy()
    pb.matrix = Matrix.Translation(h) @ q.to_matrix().to_4x4() @ Matrix.Translation(-h) @ pb.matrix
    bpy.context.view_layer.update()


def _two_bone(arm, upper, lower, target, hint):
    """Place a two-bone limb exactly: the lower bone's tail on the target, the middle joint bent
    toward the hint direction (armature space, which is world space here)."""
    pb = arm.pose.bones
    H = pb[upper].head.copy()
    T = Vector(target)
    a, b = pb[upper].length, pb[lower].length
    d = max(min((T - H).length, a + b - 1e-4), abs(a - b) + 1e-4)
    u = (T - H).normalized()
    hint = Vector(hint)
    side = (hint - u * hint.dot(u)).normalized()
    x = (a * a - b * b + d * d) / (2 * d)
    hgt = math.sqrt(max(a * a - x * x, 0.0))
    K = H + u * x + side * hgt
    _aim(arm, upper, K - H)
    _aim(arm, lower, T - pb[lower].head)


def _tuck_hind(arm, s_, splay=False, reach=0.11):
    """A dog's back leg folded under it (owner's photos, 15 Dec 2026), sitting or lying on its belly: the
    hock lies flat on the snow from the heel, a little ahead of the hip, forward to the paw; the knee
    points forward and out, so the thigh is a disc beside the belly and the leg curls up against the
    stomach (not folded back like a kneeling person's). Splayed: the leg flops out wide to the side."""
    mw = arm.matrix_world
    hip = mw @ arm.pose.bones["thigh." + s_].head
    sx = 1 if hip.x > 0 else -1
    if splay:
        heel, pole = (hip.x * 3.0, hip.y + 0.12, 0.035), (hip.x * 6, hip.y + 0.3, 0.1)
    else:
        heel = (hip.x + sx * max(0.035, abs(hip.x) * 0.5), hip.y + reach, 0.035)
        pole = (hip.x * 2.2, hip.y + 0.6, 0.35)
    _two_bone(arm, "thigh." + s_, "shin." + s_, heel, Vector(pole) - hip)
    out = sx * (0.7 if splay else 0.15)
    _aim(arm, "meta." + s_, (out, 1, 0))
    _aim(arm, "hpaw." + s_, (out, 1, -0.3))     # toes resting, not turned up (owner, 15 Dec 2026)


def _lie_contacts(arm, body, cross):
    """Lying on the belly: elbows under the shoulders, forearms flat ahead; crossed: the right paw over
    the left. The back legs tucked against the stomach, or with the hips tilted the bottom thigh flat on
    the snow and the top leg folded over it."""
    mw = arm.matrix_world
    pb = arm.pose.bones
    _ground(arm, body)
    shL, shR = mw @ pb["forearm.L"].head, mw @ pb["forearm.R"].head
    mid = (shL + shR) / 2
    fl = pb["forearm.L"].length
    if cross:
        wrists = {"L": Vector((mid.x + 0.01, shL.y + fl * 0.95, 0.04)), "R": Vector((mid.x + 0.005, shR.y + fl * 0.85, 0.075))}
    else:
        wrists = {s_: Vector((sh.x * 0.8, sh.y + fl * 0.95, 0.04)) for s_, sh in (("L", shL), ("R", shR))}
    for s_, w in wrists.items():
        _aim(arm, "forearm." + s_, w - (mw @ pb["forearm." + s_].head))
        _aim(arm, "fpaw." + s_, ((0.15 if s_ == "R" else -0.1) if cross else 0, 1, -0.1))
    tilt = arm.get("_tilt") or ""
    for s_ in "LR":
        if s_ == tilt:                        # the bottom thigh flat on the snow, leg forward along the belly
            hip = mw @ pb["thigh." + s_].head
            sx = 1 if hip.x > 0 else -1
            _two_bone(arm, "thigh." + s_, "shin." + s_, (hip.x + sx * 0.22, hip.y + 0.12, 0.04), Vector((sx, 0.6, 0)))
            _aim(arm, "meta." + s_, (sx * 0.2, 1, 0))
            _aim(arm, "hpaw." + s_, (sx * 0.2, 1, -0.2))
        else:
            _tuck_hind(arm, s_, reach=0.14)
    _ground(arm, body)


def _sit_contacts(arm, body):
    """Sitting (owner, 15 Dec 2026): the rump on the snow (the point of the buttock pinned there), the
    body at the angle that puts the shoulder joints one front leg above the snow, then each leg solved:
    wrists just above the snow under the shoulders with the front paws flat, and the balls of the back
    feet on the snow ahead of the hips with the hocks down."""
    mw = arm.matrix_world
    root = arm.pose.bones["root"]
    reach = sum((arm.pose.bones[b].tail - arm.pose.bones[b].head).length for b in ("upperarm.L", "forearm.L")) + 0.065

    def pin():
        root.location.z = 0.0
        bpy.context.view_layer.update()
        root.location.z = 0.015 - (mw @ arm.pose.bones["pelvis"].tail).z
        bpy.context.view_layer.update()
    pin()
    for _ in range(60):
        sh = max((mw @ arm.pose.bones["upperarm." + s_].head).z for s_ in ("L", "R"))
        if abs(sh - reach * 0.97) < 0.008:
            break
        root.rotation_euler.x += math.radians(-1.0 if sh > reach * 0.97 else 1.0)
        pin()
    splay = arm.get("_splay")
    for s_ in ("L", "R"):
        sh = mw @ arm.pose.bones["upperarm." + s_].head
        _bake_ik(arm, "forearm." + s_, (sh.x, sh.y + 0.03, 0.065), (sh.x, sh.y - 0.4, 0.3), 2)
        fp_ = arm.pose.bones["fpaw." + s_]       # toes resting on the snow, not turned up (owner)
        w_ = fp_.head
        drop = max(0.0, w_.z - 0.015)
        _aim(arm, "fpaw." + s_, (0, math.sqrt(max(fp_.length ** 2 - drop ** 2, 1e-6)), -drop))
        _tuck_hind(arm, s_, splay=(s_ == splay))


def _curl_contacts(arm, body):
    """The back legs straightened forward under the body, each in its own level plane (the box's side),
    so the paws bundle with the front paws in front of the belly."""
    mw = arm.matrix_world
    pb = arm.pose.bones
    cen = sum((mw @ pb[b].head for b in ("pelvis", "spine1", "spine2", "spine3", "neck0")), Vector()) / 5
    front = (mw @ pb["fpaw.L"].tail + mw @ pb["fpaw.R"].tail) / 2
    for s_ in "LR":
        hip = mw @ pb["thigh." + s_].head
        d = Vector((front.x - hip.x, front.y - hip.y, 0)).normalized()
        a, b = pb["thigh." + s_].length, pb["shin." + s_].length
        _two_bone(arm, "thigh." + s_, "shin." + s_, hip + d * 0.88 * (a + b), Vector((cen.x - hip.x, cen.y - hip.y, 0)))
        _aim(arm, "meta." + s_, d)
        _aim(arm, "hpaw." + s_, d)
    # the big bushy tail wraps round so its tip touches the tip of the nose (owner, 15 Dec 2026)
    nose = mw @ pb["head"].tail
    tails = ("tail0", "tail1", "tail2", "tail3", "tail4")
    best = None
    for base in range(40, 125, 8):
        for bend in range(0, 60, 4):
            for side in (-20, -10, 0, 10, 20):
                pb["tail0"].rotation_euler = (math.radians(base), 0, math.radians(side))
                for t in tails[1:]:
                    pb[t].rotation_euler = (math.radians(bend), 0, math.radians(side * 0.5))
                bpy.context.view_layer.update()
                dist = ((mw @ pb["tail_tip"].tail) - nose).length
                if best is None or dist < best[0]:
                    best = (dist, base, bend, side)
    _, base, bend, side = best
    pb["tail0"].rotation_euler = (math.radians(base), 0, math.radians(side))
    for t in tails[1:]:
        pb[t].rotation_euler = (math.radians(bend), 0, math.radians(side * 0.5))
    bpy.context.view_layer.update()
    print("curl: tail tip %.3f m from the nose" % best[0])
    _ground(arm, body)


def set_pose(arm, body, spec):
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    for name, v in spec.items():
        if name.startswith("_"):
            continue
        x, y, z = v
        arm.pose.bones[name].rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
    _ground(arm, body)
    arm["_splay"] = spec.get("_splay") or ""
    arm["_tilt"] = spec.get("_tilt") or ""
    if spec.get("_ik") in ("lie", "lie_cross"):
        _lie_contacts(arm, body, spec["_ik"] == "lie_cross")
    if spec.get("_ik") == "curl":
        _curl_contacts(arm, body)
    if spec.get("_ik") == "sit":
        _sit_contacts(arm, body)


def _capture(arm):
    return {pb.name: (tuple(pb.rotation_euler), tuple(pb.location)) for pb in arm.pose.bones}


def _mix(a, b, t=0.5, take=()):
    """Pose a, with the bones in take copied from pose b and everything else part way (t) toward b."""
    out = {}
    for n, (ra, la) in a.items():
        rb, lb = b[n]
        if any(n.startswith(x) for x in take):
            out[n] = (rb, lb)
        else:
            out[n] = (tuple(x + (y - x) * t for x, y in zip(ra, rb)), tuple(x + (y - x) * t for x, y in zip(la, lb)))
    return out


def transitions(arm, body, got):
    """Lying down and getting up (owner, 15 Dec 2026): the butt goes down first and comes up last. Lying
    down: stand, sit, then drop one shoulder (that front leg folds first), then down onto the belly.
    Getting up: one front paw at a time pushes the chest up into a sit, then the back end rises."""
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    _ground(arm, body)
    stand = _capture(arm)
    sit, lie = got["sit_straight"], got["lie_straight"]
    drop = _mix(sit, lie, 0.35, take=("upperarm.L", "forearm.L", "fpaw.L"))
    drop["root"] = (tuple(a + b for a, b in zip(drop["root"][0], (0, math.radians(-8), 0))), drop["root"][1])
    one_paw = _mix(lie, sit, 0.45, take=("upperarm.R", "forearm.R", "fpaw.R"))
    plans = {"lie_down": [(1, stand), (12, sit), (20, drop), (32, lie)],
             "get_up": [(1, lie), (9, one_paw), (17, sit), (30, stand)]}
    for name, keys in plans.items():
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        for f, pose in keys:
            for n, (r, l) in pose.items():
                pb = arm.pose.bones[n]
                pb.rotation_euler = r
                pb.location = l
                pb.keyframe_insert("rotation_euler", frame=f)
                pb.keyframe_insert("location", frame=f)
    arm.animation_data.action = None


def main():
    sid = sys.argv[1]
    out = os.path.join(HERE, "..", "out", sid)
    pd = os.path.join(out, "poses")
    os.makedirs(pd, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(os.path.join(out, "rigged.blend")))
    sc = bpy.context.scene
    sc.cycles.samples = 12
    arm = bpy.data.objects["rig"]
    body = [o for o in sc.objects if o.name.endswith("_blockout")][0]
    cam = sc.camera
    arm.animation_data.action = None
    only = sys.argv[2:] or list(POSES)
    font = ImageFont.load_default()
    cells = []
    got = {}
    for name in only:
        set_pose(arm, body, POSES[name])
        got[name] = _capture(arm)
        act = bpy.data.actions.new("pose_" + name)
        act.use_fake_user = True
        arm.animation_data.action = act
        for pb in arm.pose.bones:
            pb.keyframe_insert("rotation_euler", frame=1)
            pb.keyframe_insert("location", frame=1)
        row = []
        dg = bpy.context.evaluated_depsgraph_get()
        ev = body.evaluated_get(dg)
        pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        c, rad = (lo + hi) / 2, (hi - lo).length / 2
        for vn, dirv in (("front", (0.72, 0.62, 0.32)), ("side", (1.0, 0.02, 0.18)), ("above", (0.45, -0.4, 0.8)),
                         ("straight on", (0.02, 1.0, 0.25))):
            cam.data.type = "PERSP"
            cam.data.lens = 35
            dv = Vector(dirv).normalized()
            views.look(cam, tuple(c + dv * rad * 2.3), tuple(c))
            fp = os.path.join(pd, f"{name}-{vn}.png")
            views.render(sc, fp, 330, 300)
            row.append(fp)
        cells.append((name, row))
        arm.animation_data.action = None
    os.makedirs(os.path.join(pd, "finished"), exist_ok=True)
    for name, row in cells:
        if name in FINISHED:
            one = Image.new("RGB", (4 * 336, 322), (255, 255, 255))
            for j, fp in enumerate(row):
                one.paste(Image.open(fp).convert("RGB"), (j * 336, 20))
            ImageDraw.Draw(one).text((4, 4), name.replace("_", " ") + " (approved)", fill=(20, 20, 20), font=font)
            one.save(os.path.join(pd, "finished", name + ".png"))
    cells = [c for c in cells if c[0] not in FINISHED]
    sheet = Image.new("RGB", (4 * 336, max(1, len(cells)) * 322), (255, 255, 255))
    for i, (name, row) in enumerate(cells):
        for j, fp in enumerate(row):
            sheet.paste(Image.open(fp).convert("RGB"), (j * 336, i * 322 + 20))
        ImageDraw.Draw(sheet).text((4, i * 322 + 4), name.replace("_", " "), fill=(20, 20, 20), font=font)
    sheet.save(os.path.join(pd, "poses.png"))
    if "sit_straight" in got and "lie_straight" in got:
        transitions(arm, body, got)
        strips = []
        for name in ("lie_down", "get_up"):
            arm.animation_data.action = bpy.data.actions[name]
            cam.data.lens = 35
            views.look(cam, (1.7, 0.5, 0.6), (0, 0.0, 0.3))
            for f in (1, 7, 12, 16, 20, 26, 32) if name == "lie_down" else (1, 5, 9, 13, 17, 24, 30):
                sc.frame_set(f)
                fp = os.path.join(pd, f"{name}-{f:02d}.png")
                views.render(sc, fp, 240, 200)
                strips.append((name, f, fp))
        tsheet = Image.new("RGB", (7 * 244, 2 * 222), (255, 255, 255))
        for i, (name, f, fp) in enumerate(strips):
            r, c = divmod(i, 7)
            tsheet.paste(Image.open(fp).convert("RGB"), (c * 244, r * 222 + 20))
            if c == 0:
                ImageDraw.Draw(tsheet).text((4, r * 222 + 4), name.replace("_", " "), fill=(20, 20, 20), font=font)
        tsheet.save(os.path.join(pd, "transitions.png"))
        arm.animation_data.action = None
    if not sys.argv[2:]:
        arm.animation_data.action = bpy.data.actions.get("run")
        bpy.ops.object.select_all(action="DESELECT")
        for o in [arm] + list(arm.children):
            o.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "rigged.glb")), use_selection=True,
                                  export_vertex_color="ACTIVE", export_animations=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "rigged.blend")))
    print(os.path.join(pd, "poses.png"))


if __name__ == "__main__":
    main()
