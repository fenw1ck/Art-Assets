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
        # a ring on the snow, nose just behind the tail: the back bends round, the hips roll so the
        # bottom (right) thigh lies flat with the right elbow planted; the tail curls over the thigh and
        # across the nose to tuck the face in
        "spine0": (0, 0, 46), "pelvis": (0, 35, 46), "spine1": (0, 0, 48), "spine2": (0, 0, 46), "spine3": (0, 0, 40),
        "neck0": (-30, 0, 52), "neck1": (-12, 0, 45), "head": (-20, 0, 35),
        "upperarm.R": (-35, 0, 30), "forearm.R": (95, 0, 0), "fpaw.R": (-130, 0, 0),     # elbow planted
        "upperarm.L": (-15, 0, 0), "forearm.L": (95, 0, 0), "fpaw.L": (-140, 0, 0),
        "thigh.R": (60, 0, 80), "shin.R": (-100, 0, 0), "meta.R": (55, 0, 0), "hpaw.R": (10, 0, 0),    # flat on the snow
        "thigh.L": (75, 0, -10), "shin.L": (-120, 0, 0), "meta.L": (60, 0, 0), "hpaw.L": (10, 0, 0),
        "tail0": (95, 0, 35), "tail1": (10, 0, 42), "tail2": (5, 0, 42), "tail3": (0, 0, 40), "tail4": (0, 0, 35),
        "ear.L": (25, 0, 0), "ear.R": (25, 0, 0), "jaw": (0, 0, 0),
    },
    "lie_straight": {
        # elbows under the shoulders, front legs ahead flat on the snow, a little bend at the wrists;
        # back legs tucked (thighs arcing, paws by the ribs); the tail tucked along one side round the thigh
        **both("upperarm", 18), **both("forearm", 98), **both("fpaw", -64),
        **both("thigh", 85, 0, -12), **both("shin", -120), **both("meta", 70), **both("hpaw", -20),
        "neck0": (-40, 0, 28), "neck1": (-14, 0, 22), "head": (-6, 55, 10),   # cheek on the forearms, nose to one side
        "tail0": (100, 0, 25), "tail1": (8, 0, 40), "tail2": (4, 0, 40), "tail3": (0, 0, 35), "tail4": (0, 0, 30),
        "ear.L": (6, 0, 0), "ear.R": (6, 0, 0), "jaw": (0, 0, 0),
    },
    "lie_crossed": {
        "pelvis": (0, 40, 0),                                                  # hips rolled; the chest stays square
        "upperarm.L": (20, 0, 8), "forearm.L": (98, 0, 16), "fpaw.L": (-64, 0, 0),
        "upperarm.R": (16, 0, -2), "forearm.R": (98, 0, -4), "fpaw.R": (-64, 0, 0),
        **both("shin", -125), **both("meta", 75), **both("hpaw", -20),
        "thigh.L": (75, 0, -10), "thigh.R": (60, 0, 75),                     # the bottom thigh flat on the snow
        "neck0": (-40, 0, -28), "neck1": (-14, 0, -22), "head": (-6, -55, -10),
        "tail0": (100, 0, -25), "tail1": (8, 0, -40), "tail2": (4, 0, -40), "tail3": (0, 0, -35), "tail4": (0, 0, -30),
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
        "root": (56, 0, 0), "_ik": "sit",
        "spine0": (-10, 0, 0), "pelvis": (-10, 35, 0), "spine1": (4, 0, 0), "spine2": (4, 0, 0),
        **both("upperarm", -52), **both("forearm", -6), **both("fpaw", 6),
        "thigh.L": (138, 0, -10), "shin.L": (-165, 0, 10), "meta.L": (128, 0, 0), "hpaw.L": (-38, 0, 0),
        "thigh.R": (100, 0, 70), "shin.R": (-150, 0, 0), "meta.R": (118, 0, 0), "hpaw.R": (-38, 0, 0),
        "neck0": (-30, 0, 0), "neck1": (-8, 0, 0), "head": (-5, 8, 6),
        "tail0": (70, 0, 45), "tail1": (0, 0, 45), "tail2": (0, 0, 42), "tail3": (0, 0, 38), "tail4": (0, 0, 30),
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
    for s_ in ("L", "R"):
        sh = mw @ arm.pose.bones["upperarm." + s_].head
        _bake_ik(arm, "forearm." + s_, (sh.x, sh.y + 0.03, 0.065), (sh.x, sh.y - 0.4, 0.3), 2)
        _flatten(arm, "fpaw." + s_)
        hip = mw @ arm.pose.bones["thigh." + s_].head
        _bake_ik(arm, "meta." + s_, (hip.x * 1.15, hip.y + 0.2, 0.03), (hip.x * 1.3, hip.y + 0.6, 0.25), 3)
        _flatten(arm, "hpaw." + s_)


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
    if spec.get("_ik") == "sit":
        _sit_contacts(arm, body)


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
    for name in only:
        set_pose(arm, body, POSES[name])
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
