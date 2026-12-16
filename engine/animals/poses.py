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
        "spine0": (8, 0, 0), "spine1": (-6, 0, 0), "spine2": (-6, 0, 0), "spine3": (-4, 0, 0),
        **both("upperarm", 75), **both("forearm", 40), **both("fpaw", -25),
        **both("thigh", 20, 0, 10), **both("shin", -6), **both("meta", 4), **both("hpaw", 0),
        "neck0": (28, 0, 0), "neck1": (10, 0, 0), "head": (6, 0, 14),
        "tail0": (-15, 0, 0), "tail1": (-10, 0, 0), "ear.L": (-8, 0, 0), "ear.R": (-8, 0, 0), "jaw": (-14, 0, 0),
    },
    "jump_up": {
        "root": (58, 0, 0),
        "spine0": (-6, 0, 0), "spine1": (6, 0, 0), "spine2": (6, 0, 0), "spine3": (4, 0, 0),
        **both("upperarm", 25), **both("forearm", 35), **both("fpaw", -10),
        **both("thigh", -40, 0, 14), **both("shin", -22), **both("meta", 4), **both("hpaw", 50),
        "neck0": (-30, 0, 0), "neck1": (-15, 0, 0), "head": (-25, 0, -12),
        "tail0": (40, 0, 0), "ear.L": (-10, 0, 0), "ear.R": (-10, 0, 0), "jaw": (-16, 0, 0),
    },
    "curl": {
        "root": (0, 12, 0),                                    # a little onto its side
        "spine0": (0, 0, 42), "spine1": (0, 0, 44), "spine2": (0, 0, 42), "spine3": (0, 0, 36),
        "neck0": (-40, 0, 48), "neck1": (-15, 0, 40), "head": (-22, 0, 30),
        **both("upperarm", -10), **both("forearm", 92), **both("fpaw", -140),       # folded under the chest
        **both("thigh", 65, 0, 0), **both("shin", -115), **both("meta", 55), **both("hpaw", 20),
        "tail0": (85, 0, 30), "tail1": (10, 0, 40), "tail2": (5, 0, 40), "tail3": (0, 0, 35), "tail4": (0, 0, 30),
        "ear.L": (20, 0, 0), "ear.R": (20, 0, 0), "jaw": (0, 0, 0),
    },
    "lie_straight": {
        **both("upperarm", 20), **both("forearm", 85), **both("fpaw", -40),
        **both("thigh", 85, 0, -12), **both("shin", -120), **both("meta", 70), **both("hpaw", -20),
        "neck0": (-40, 0, 0), "neck1": (-12, 0, 0), "head": (-2, 0, 0),
        "tail0": (80, 0, 0), "tail1": (20, 0, 0), "ear.L": (6, 0, 0), "ear.R": (6, 0, 0), "jaw": (0, 0, 0),
    },
    "lie_crossed": {
        "spine0": (0, -30, 8), "spine1": (0, -10, 0),
        "upperarm.L": (22, 0, 8), "forearm.L": (85, 0, 14), "fpaw.L": (-40, 0, 0),
        "upperarm.R": (18, 0, -2), "forearm.R": (85, 0, -4), "fpaw.R": (-40, 0, 0),
        **both("thigh", 80, 0, 0), **both("shin", -125), **both("meta", 75), **both("hpaw", -20),
        "thigh.L": (70, 0, 35), "thigh.R": (80, 0, 20),
        "neck0": (-40, 0, 4), "neck1": (-12, 0, 0), "head": (-2, 6, 0),
        "tail0": (80, 0, -20), "tail1": (20, 0, -10), "ear.L": (6, 0, 0), "ear.R": (6, 0, 0),
    },
    "sit_straight": {
        "root": (42, 0, 0),
        "spine0": (-10, 0, 0), "spine1": (4, 0, 0), "spine2": (4, 0, 0),
        **both("upperarm", -40), **both("forearm", -6), **both("fpaw", 6),
        **both("thigh", 118, 0, -8), **both("shin", -150), **both("meta", 120), **both("hpaw", -45),
        "neck0": (-30, 0, 0), "neck1": (-8, 0, 0), "head": (-5, 0, 0),
        "tail0": (85, 0, 0), "tail1": (25, 0, 0),
    },
    "sit_cocked": {
        "root": (40, -12, 0),
        "spine0": (-10, -18, 6), "spine1": (4, 0, 0), "spine2": (4, 0, 0),
        **both("upperarm", -40), **both("forearm", -6), **both("fpaw", 6),
        "thigh.L": (100, 0, -38), "shin.L": (-135, 0, 0), "meta.L": (110, 0, 0), "hpaw.L": (-45, 0, 0),
        "thigh.R": (120, 0, 4), "shin.R": (-150, 0, 0), "meta.R": (120, 0, 0), "hpaw.R": (-45, 0, 0),
        "neck0": (-30, 0, 0), "neck1": (-8, 0, 0), "head": (-5, 8, 6),
        "tail0": (85, 0, -15), "tail1": (25, 0, 0),
    },
}


def set_pose(arm, body, spec):
    for pb in arm.pose.bones:
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    for name, (x, y, z) in spec.items():
        arm.pose.bones[name].rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = body.evaluated_get(dg)
    mw = ev.matrix_world
    zs = [(mw @ v.co).z for v in ev.data.vertices]
    arm.pose.bones["root"].location = (0, 0, -min(zs))     # rest the lowest point on the snow
    bpy.context.view_layer.update()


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
        for vn, dirv in (("front", (0.72, 0.62, 0.32)), ("side", (1.0, 0.02, 0.18)), ("above", (0.45, -0.4, 0.8))):
            cam.data.type = "PERSP"
            cam.data.lens = 35
            dv = Vector(dirv).normalized()
            views.look(cam, tuple(c + dv * rad * 2.3), tuple(c))
            fp = os.path.join(pd, f"{name}-{vn}.png")
            views.render(sc, fp, 330, 300)
            row.append(fp)
        cells.append((name, row))
        arm.animation_data.action = None
    sheet = Image.new("RGB", (3 * 336, len(cells) * 322), (255, 255, 255))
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
