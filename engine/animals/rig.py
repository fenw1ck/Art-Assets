"""The sled dog's rig and run cycle (owner, 15 Dec 2026), on the painted-stroke coat (fur option 1).

Bones are placed from the same measured skeleton as the block-out (blockout.skeleton): spine, neck, head,
jaw, tail, ears and four legs. Every bone's local X is the dog's left-right axis, so bending in the
side view is a rotation about X (positive swings a leg forward). The body is weighted to its nearest
bones by distance relative to each bone's thickness, each side's legs only to their own side; the
lower jaw rides the jaw bone.

The run is a gallop, the gait sled dogs use at speed: a rotary footfall (hind left, hind right, then
front left, front right) with two flights a stride, stretched out and gathered (a horse has one); the
back stretching and arching with them, two bobs a stride, the head steadier than the body, the tail
streaming back, ears laid back, mouth open to pant.

    python3.11 engine/animals/rig.py alaskan_husky

Writes engine/out/<id>/run/ (frames, run-side.gif, run-sled.gif, run-sheet.png) and rigged.glb.
"""
import json, os, sys, math
import bpy, bmesh
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import views, coats, blockout, fur_styles

FRAMES = 16                 # one stride; at 24 fps that is 1.5 strides a second (a brisk gallop)
COAT = fur_styles.COAT


def bones_from_skeleton(P, R, J, k):
    """(name, head, tail, radius, parent, side) for every bone. Left side as built; right mirrored."""
    def r(*names):
        return sum(sum(R[n]) / 2 for n in names) / len(names)
    B = [
        ("root", (0, 0, 0), (0, 0.1 * k, 0), 0.0, None, "C"),
        ("spine0", P["croup"], P["loin"], r("croup", "loin"), "root", "C"),
        ("spine1", P["loin"], P["ribs"], r("loin", "ribs"), "spine0", "C"),
        ("spine2", P["ribs"], P["chest"], r("ribs", "chest"), "spine1", "C"),
        ("spine3", P["chest"], P["withers"], r("chest", "withers"), "spine2", "C"),
        ("neck0", P["withers"], P["neck"], r("withers", "neck"), "spine3", "C"),
        ("neck1", P["neck"], P["occiput"], r("neck", "occiput"), "neck0", "C"),
        ("head", P["occiput"], P["nose"], r("skull", "stop", "muzzle"), "neck1", "C"),
        ("jaw", J["hinge"], J["P"]["chin"], 0.02 * k, "head", "C"),
        ("tail0", P["croup"], P["tail0"], r("tail0"), "spine0", "C"),
        ("tail1", P["tail0"], P["tail1"], r("tail0", "tail1"), "tail0", "C"),
        ("tail2", P["tail1"], P["tail2"], r("tail1", "tail2"), "tail1", "C"),
        ("tail3", P["tail2"], P["tail3"], r("tail2", "tail3"), "tail2", "C"),
        ("tail4", P["tail3"], P["tail4"], r("tail3", "tail4"), "tail3", "C"),
    ]
    legs = [
        ("upperarm", "shoulder", "elbow", "spine3"), ("forearm", "elbow", "wrist", "upperarm"),
        ("fpaw", "wrist", "ftoe", "forearm"),
        ("thigh", "hip", "stifle", "spine0"), ("shin", "stifle", "hock", "thigh"),
        ("meta", "hock", "hpaw", "shin"), ("hpaw", "hpaw", "htoe", "meta"),
        ("ear", "ear_base", "ear_tip", "head"),
    ]
    for side, sx in (("L", 1), ("R", -1)):
        for name, a, b, parent in legs:
            pa = Vector(P[a]); pa.x *= sx
            pb = Vector(P[b]); pb.x *= sx
            par = parent if parent.startswith(("spine", "head")) else parent + "." + side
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
        eb.use_deform = name != "root"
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
    bones = [(n, Vector(h), Vector(t), max(rad, 0.01), side) for n, h, t, rad, par, side in B if n not in ("root", "jaw")]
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


def run_cycle(arm, k):
    """A dog's gallop, one stride over FRAMES frames, looping: the rotary gallop has TWO moments of flight
    a stride (owner, 15 Dec 2026; a horse's has one): stretched out after the hind legs push off (fronts
    reaching, hinds trailing), and gathered after the front legs push off (all four under the body).
    Each leg is on the ground for about a quarter of the stride, the left a little before the right."""
    pose = arm.pose.bones
    act = bpy.data.actions.new("run")
    arm.animation_data_create().action = act
    stance = {"thigh.L": (0.02, 0.26), "thigh.R": (0.07, 0.26),          # (starts, length) in the stride
              "upperarm.L": (0.47, 0.25), "upperarm.R": (0.52, 0.25)}
    ext, gath = 0.4, 0.89                                                 # the two flights

    def smooth(t):
        return t * t * (3 - 2 * t)

    def leg(ph, start, length):
        """(swing angle from -1 back to +1 forward, fold 0..1, planted?)"""
        s = (ph - start) % 1
        if s < length:
            return 1 - 2 * (s / length), 0.0, True
        t = (s - length) / (1 - length)
        return -1 + 2 * smooth(t), math.sin(math.pi * t), False

    for f in range(FRAMES + 1):
        ph = (f % FRAMES) / FRAMES
        frame = f + 1
        # two bobs a stride: high in each flight
        up = 0.5 + 0.5 * math.cos(4 * math.pi * (ph - ext))
        pose["root"].location = (0, 0, 0.026 * k * up)
        pose["root"].keyframe_insert("location", frame=frame)
        # the back: stretched in the first flight, arched (gathered) in the second
        flex = math.cos(2 * math.pi * (ph - gath))                       # +1 gathered, -1 stretched
        key(pose["root"], frame, rx=-3 * flex)
        key(pose["spine0"], frame, rx=-8 * flex)
        key(pose["spine1"], frame, rx=6 * flex)
        key(pose["spine2"], frame, rx=5 * flex)
        key(pose["spine3"], frame, rx=-4 * flex)
        # neck and head steadier than the body, reaching forward and down a little
        key(pose["neck0"], frame, rx=-14 + 4 * flex)
        key(pose["neck1"], frame, rx=-6 + 2 * flex)
        key(pose["head"], frame, rx=12 - 4 * flex)
        key(pose["jaw"], frame, rx=-16 - 3 * math.sin(4 * math.pi * ph))   # open, panting
        for i, n in enumerate(("tail0", "tail1", "tail2", "tail3", "tail4")):   # streaming back, a lag
            key(pose[n], frame, rx=(55 if i == 0 else 22) + 6 * math.sin(2 * math.pi * ph - 0.8 * i),
                rz=3 * math.sin(math.pi * ph * 2 + i))
        for s_ in ("L", "R"):
            key(pose["ear." + s_], frame, rx=32)                         # ears back
        for side in ("L", "R"):
            a, fold, planted = leg(ph, *stance["upperarm." + side])
            up_ = 38 * a
            fore = -26 * fold
            key(pose["upperarm." + side], frame, rx=up_)
            key(pose["forearm." + side], frame, rx=fore)
            key(pose["fpaw." + side], frame, rx=-(up_ + fore) if planted else -85 * fold)
            a, fold, planted = leg(ph, *stance["thigh." + side])
            th = 34 * a
            shin = -42 * fold
            meta = 52 * fold
            key(pose["thigh." + side], frame, rx=th)
            key(pose["shin." + side], frame, rx=shin)
            key(pose["meta." + side], frame, rx=meta)
            key(pose["hpaw." + side], frame, rx=-(th + shin + meta) if planted else -40 * fold)
    return act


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
    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    body.parent = arm
    jaw.parent = arm
    jaw.parent_type = "BONE"
    jaw.parent_bone = "jaw"
    bpy.context.view_layer.update()
    jaw.matrix_world = jaw_world
    run_cycle(arm, k)
    sc.frame_start, sc.frame_end = 1, FRAMES
    sc.render.fps = 24

    # renders: side and sled camera, every frame
    font = ImageFont.load_default()
    seqs = {}
    for nm, pos, tgt, lens in (("side", (1.7, 0.05, 0.55), (0, 0.0, 0.42), 40),
                               ("sled", (0.4, -1.5, 1.05), (0, 0.05, 0.4), 35)):
        cam.data.type = "PERSP"
        cam.data.lens = lens
        views.look(cam, pos, tgt)
        files = []
        for f in range(1, FRAMES + 1):
            sc.frame_set(f)
            fp = os.path.join(rd, f"{nm}-{f:02d}.png")
            views.render(sc, fp, 420, 360)
            files.append(fp)
        seqs[nm] = files
        ims = [Image.open(x).convert("RGB") for x in files]
        ims[0].save(os.path.join(rd, f"run-{nm}.gif"), save_all=True, append_images=ims[1:], duration=1000 // 24 * 2, loop=0)
    sheet = Image.new("RGB", (8 * 210, 4 * 180), (255, 255, 255))
    for row, nm in enumerate(("side", "sled")):
        for i, fp in enumerate(seqs[nm]):
            im = Image.open(fp).convert("RGB").resize((210, 180))
            sheet.paste(im, ((i % 8) * 210, (row * 2 + i // 8) * 180))
    sheet.save(os.path.join(rd, "run-sheet.png"))

    # export for Godot: body, jaw, rig and the run
    bpy.ops.object.select_all(action="DESELECT")
    for o in (arm, body, jaw):
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "rigged.glb")), use_selection=True,
                              export_vertex_color="ACTIVE", export_animations=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "rigged.blend")))
    print(os.path.join(rd, "run-sheet.png"))


if __name__ == "__main__":
    main()
