"""The cast in 3D from the approved 2D designs (owner, 16 Dec 2026).

Each person starts from Quaternius's CC0 base body (engine/references/people/universal-base-characters),
reshaped to the design's build with the larger stylized head, and the design is mapped onto it: the face
the 2D drawing paints (lash lines, lids, brows, nose, lips, blush, freckles) is projected from the front
onto the model's own texture, the eyes get the design's large iris, the skin its colour. Lit with the
flattering light (Balance-RPG docs/characters.md): a warm key from the front and to one side about 40
degrees up, a cool soft fill from the sky, a rim light from behind.

    python3.11 engine/people/cast3d.py            # engine/out/cast3d/*.png, *.glb
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cairocffi as cairo  # noqa: E402
import concept as C  # noqa: E402

REF = os.path.join(HERE, "..", "references", "people", "universal-base-characters")
OUT = os.path.join(HERE, "..", "out", "cast3d")
TEX = 2048
HEAD_SCALE = 1.22

BUILD_SCALE = {   # sideways scale of the trunk and limbs per build (the base bodies are "medium" heroes)
    "thin": dict(trunk=0.9, hips=0.95, limb=0.86),
    "medium": dict(trunk=1.0, hips=1.0, limb=0.96),
    "large": dict(trunk=1.28, hips=1.25, limb=1.22),
}


def linear(c):
    c = C.rgb(c) if isinstance(c, str) else c
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


def load(sex):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    name = "Superhero_Female_FullBody" if sex == "f" else "Superhero_Male_FullBody"
    bpy.ops.import_scene.gltf(filepath=os.path.join(REF, name + ".gltf"))
    for o in list(bpy.data.objects):
        if o.name.startswith("Icosphere"):
            bpy.data.objects.remove(o)
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.lower().startswith("superhero"))
    eyes = next(o for o in bpy.data.objects if o.name.startswith("Eyes"))
    brows = next(o for o in bpy.data.objects if o.name.startswith("Eyebrows"))
    return arm, body, eyes, brows


def _apply_pose(arm, meshes):
    """Make the current pose the rest pose, the meshes following."""
    for m in meshes:
        bpy.context.view_layer.objects.active = m
        for o in bpy.data.objects:
            o.select_set(o == m)
        mod = next(md for md in m.modifiers if md.type == "ARMATURE")
        name = mod.name
        bpy.ops.object.modifier_apply(modifier=name)
        nm = m.modifiers.new("Armature", "ARMATURE")
        nm.object = arm
    bpy.context.view_layer.objects.active = arm
    for o in bpy.data.objects:
        o.select_set(o == arm)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.armature_apply()
    bpy.ops.object.mode_set(mode="OBJECT")


def stylize(arm, meshes, build):
    """The design's proportions: a larger head; the build's width in trunk and limbs (lengths kept)."""
    k = BUILD_SCALE[build]
    for b in arm.data.bones:
        b.inherit_scale = "NONE"
    side = lambda s: (s, 1.0, s)
    pb = arm.pose.bones
    pb["Head"].scale = (HEAD_SCALE,) * 3
    pb["neck_01"].scale = side(1.0 + (k["trunk"] - 1) * 0.6)
    for n in ("spine_01", "spine_02", "spine_03"):
        pb[n].scale = side(k["trunk"])
    pb["pelvis"].scale = side(k["hips"])
    for s in ("l", "r"):
        for n in ("upperarm", "lowerarm"):
            pb["%s_%s" % (n, s)].scale = side(k["limb"])
        for n in ("thigh", "calf"):
            pb["%s_%s" % (n, s)].scale = side(k["limb"] * (1.04 if build == "large" else 1.0))
    bpy.context.view_layer.update()
    _apply_pose(arm, meshes)
    for b in arm.data.bones:
        b.inherit_scale = "FULL"


def soften(body, arm):
    """Soften the heroes' muscle (the designs have soft, simple forms): smooth the trunk and limbs, not the
    face, hands or feet."""
    import bmesh
    # join the texture's seams first (they are split vertices): smoothed apart they open into slits down
    # the legs and at the shoulders
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)
    bm.to_mesh(body.data)
    bm.free()
    vg = body.vertex_groups.new(name="soften")
    keep = ("spine", "pelvis", "clavicle", "upperarm", "lowerarm", "thigh", "calf")
    names = {g.index: g.name for g in body.vertex_groups}
    for v in body.data.vertices:
        w = sum(g.weight for g in v.groups if names.get(g.group, "").startswith(keep))
        if w > 0.05:
            vg.add([v.index], min(1.0, w), "REPLACE")
    sm = body.modifiers.new("soften", "SMOOTH")
    sm.factor = 0.6
    sm.iterations = 6
    sm.vertex_group = "soften"
    bpy.context.view_layer.objects.active = body
    for o in bpy.data.objects:
        o.select_set(o == body)
    # the smooth must come before the armature in the stack, then be applied
    bpy.ops.object.modifier_move_to_index(modifier="soften", index=0)
    bpy.ops.object.modifier_apply(modifier="soften")


def eye_centres(eyes):
    ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
    out = []
    for side in (-1, 1):
        vs = [v for v in ev if v.x * side > 0]
        c = sum(vs, Vector()) / len(vs)
        r = (max(v.x for v in vs) - min(v.x for v in vs)) / 2
        out.append((c, r))
    return out


EYE_SCALE = 1.32


def bigger_eyes(body, eyes, brows):
    """The designs' big eyes: the eyeballs and the lids round them grow about each eye's centre, fading
    out so the brow, cheek and nose keep their places."""
    cents = eye_centres(eyes)
    def grow(ob, full):
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            for c, r in cents:
                d = (p - c).length
                k = 1.0 if full else max(0.0, 1.0 - max(0.0, d - r * 1.1) / (r * 1.3))
                if k > 0 and (full is False or (p.x - c.x) * c.x >= -r * 1.5):
                    if full and abs(p.x - c.x) > r * 1.6:
                        continue
                    np_ = c + (p - c) * (1 + (EYE_SCALE - 1) * k)
                    v.co = ob.matrix_world.inverted() @ np_
                    break
    grow(eyes, True)
    grow(body, False)


LID_LIFT = 0.22          # of the eyeball's radius: the upper lid raised off the iris (heavy lids read as tired)
LID_DROP = 0.06          # the lower lid, a touch lower


def open_lids(body, eyes):
    """Wide, sweet eyes (owner, 17 Dec 2026): the upper lid lifted off the iris and the lower lid eased
    down, fading out by the brow and the cheek so they keep their places."""
    cents = eye_centres(eyes)
    inv = body.matrix_world.inverted()
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        for c, r in cents:
            d = (p - c).length
            if d > r * 2.0 or p.y > c.y or abs(p.x - c.x) > r * 1.5:
                continue
            k = 1.0 if d < r * 1.25 else max(0.0, 1.0 - (d - r * 1.25) / (r * 0.75))
            k *= max(0.0, 1.0 - max(0.0, abs(p.x - c.x) - r * 0.6) / (r * 0.9))    # less at the corners
            dz = r * (LID_LIFT if p.z > c.z else -LID_DROP) * k
            v.co = inv @ (p + Vector((0, 0, dz)))
            break


def lid_box(body, eyes):
    """The eye openings as the model has them: the lid margin, the skin closest round each eyeball in
    front. Returns per eye (centre x, centre z, half width, half height)."""
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    out = []
    for c, r in eye_centres(eyes):
        ring = [p for p in bv if r * 0.8 < (p - c).length < r * 1.2 and p.y < c.y - r * 0.35]
        xs = [p.x for p in ring]
        zs = [p.z for p in ring]
        # the opening's corners are the ring's ends across; its height from the points near the middle
        mid = [p for p in ring if abs(p.x - c.x) < r * 0.3]
        up = max((p.z for p in mid), default=c.z + r * 0.5)
        lo = min((p.z for p in mid), default=c.z - r * 0.5)
        out.append(((min(xs) + max(xs)) / 2, (up + lo) / 2, (max(xs) - min(xs)) / 2, (up - lo) / 2))
    return out


def landmarks(body, eyes):
    """Where the face's features are on the model (world, the face towards -y)."""
    ev = [eyes.matrix_world @ v.co for v in eyes.data.vertices]
    right = [v for v in ev if v.x < 0]
    left = [v for v in ev if v.x > 0]
    cr = sum(right, Vector()) / len(right)
    cl = sum(left, Vector()) / len(left)
    er = (max(v.x for v in right) - min(v.x for v in right)) / 2
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    face = [v for v in bv if abs(v.x) < 0.006 and v.y < cr.y + 0.02 and cr.z - 0.17 < v.z < cr.z + 0.05]
    nose = min(face, key=lambda v: v.y)
    chin = min((v for v in face if v.y < nose.y + 0.05), key=lambda v: v.z)
    top = max(v.z for v in bv)
    mouth = nose.z - 0.42 * (nose.z - chin.z)
    box = lid_box(body, eyes)
    return dict(eye_x=(cl.x - cr.x) / 2, eye_z=(cl.z + cr.z) / 2, eye_y=min(cr.y, cl.y), eye_r=er, nose=nose.z,
                mouth=mouth, chin=chin.z, top=top, lids=box)


def bake_maps(body):
    """The world position and normal of every texel of the body's texture (Cycles bake)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    sc.cycles.device = "CPU"
    out = {}
    uv = body.data.uv_layers[0].name
    body.data.uv_layers.active = body.data.uv_layers[0]
    for kind in ("Position", "Normal"):
        img = bpy.data.images.new("bake_" + kind, TEX, TEX, float_buffer=True)
        mat = bpy.data.materials.new("bake")
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        em = nt.nodes.new("ShaderNodeEmission")
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(geo.outputs[kind], em.inputs["Color"])
        nt.links.new(em.outputs[0], o.inputs["Surface"])
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img
        nt.nodes.active = tn
        old = list(body.data.materials)
        body.data.materials.clear()
        body.data.materials.append(mat)
        for o_ in bpy.data.objects:
            o_.select_set(o_ == body)
        bpy.context.view_layer.objects.active = body
        sc.render.bake.margin = 8
        bpy.ops.object.bake(type="EMIT", uv_layer=uv)
        out[kind] = np.array(img.pixels[:], dtype=np.float32).reshape(TEX, TEX, 4)[::-1, :, :3]
        body.data.materials.clear()
        for m in old:
            body.data.materials.append(m)
    return out


def face_canvas(f, L, px=1024, span=0.2):
    """The design's painted face features drawn in the model's front view: x across, z up, centred on the
    eyes. Returns the RGBA canvas and its mapping."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, px, px)
    c = cairo.Context(s)
    m_per_px = span / px
    cx, cz = 0.0, L["eye_z"] - 0.02
    def to_px(x, z):
        return (px / 2 + (x - cx) / m_per_px, px / 2 - (z - cz) / m_per_px)
    ox = sum(abs(b[0]) for b in L["lids"]) / 2               # the openings' centres, half widths and heights
    oz = sum(b[1] for b in L["lids"]) / 2
    hw = sum(b[2] for b in L["lids"]) / 2
    hh = sum(b[3] for b in L["lids"]) / 2
    sx = ox / 0.17                                          # metres per design unit across
    sz = (oz - L["mouth"]) / (0.845 - 0.56)                 # and down
    ew, eh = (0.118, 0.085) if f.sex == "f" else (0.11, 0.07)
    kx, kz = hw / (ew * sx), hh / (eh * 0.75 * sz)          # the drawn eye fitted to the opening
    def T(p):
        x, y = p
        for ex in (-0.17, 0.17):
            dx, dy = x - ex, y - 0.56
            w = max(0.0, 1.0 - max(abs(dx) / 0.2, abs(dy) / 0.11)) if abs(dy) < 0.11 else 0.0
            if w > 0:
                w = min(1.0, w * 2.5)
                x = ex + dx * (1 + (kx - 1) * w)
                y = 0.56 + dy * (1 + (kz - 1) * w)
        return to_px(x * sx, oz - (y - 0.56) * sz)
    H = (sx + sz) / 2 / m_per_px
    P = C.Pen(c, H)
    P.u = H * 0.4                                         # painted lines finer than the drawing's
    C.draw_head(c, P, f, 0, 0, H * 0.4, paint=True, T=T)
    buf = np.frombuffer(s.get_data(), np.uint8).reshape(px, px, 4).astype(np.float32) / 255.0
    rgba = buf[:, :, [2, 1, 0, 3]].copy()                   # cairo is premultiplied BGRA
    a = np.maximum(rgba[:, :, 3:4], 1e-6)
    rgba[:, :, :3] = np.where(rgba[:, :, 3:4] > 0, rgba[:, :, :3] / a, 0)
    return rgba, (cx, cz, m_per_px, px)


def paint_skin(body, f, L, maps):
    """The body's new colour: the design's skin (keeping a little of the base texture's painted form), and
    the face features projected from the front."""
    mat = body.data.materials[0]
    src = None
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE" and "BaseColor" in n.image.name or (n.type == "TEX_IMAGE" and n.image.name.endswith("Dark")):
            src = n
    base = np.array(src.image.pixels[:], np.float32).reshape(src.image.size[1], src.image.size[0], 4)[::-1, :, :3]
    if base.shape[0] != TEX:
        from PIL import Image
        base = np.asarray(Image.fromarray((base * 255).astype(np.uint8)).resize((TEX, TEX)), np.float32) / 255
    lum = base.mean(-1, keepdims=True)
    form = np.clip(lum / np.median(lum[lum > 0.15]), 0.75, 1.15) ** 0.6       # a little of the painted form
    skin = np.array(C.rgb(f.skin), np.float32)
    col = np.clip(skin * form, 0, 1)
    # the underwear's dark cloth stays (clothes go over it)
    dark = (lum < 0.18)[..., 0]
    col[dark] = base[dark]
    canvas, (cx, cz, mpp, px) = face_canvas(f, L)
    pos, nrm = maps["Position"], maps["Normal"]
    # where the eyes meet the face: the base texture's dark socket shading is lifted (it read as tired)
    for (ex, ez, hw, hh) in L["lids"]:
        d = np.sqrt(((pos[..., 0] - ex) / (hw * 2.0)) ** 2 + ((pos[..., 2] - ez) / (hh * 2.6)) ** 2)
        near = (d < 1.0) & (nrm[..., 1] < 0.3)
        lift = np.clip(1.0 - d, 0, 1)[..., None] * 0.9
        col = np.where(near[..., None], col * (1 - lift) + skin * lift, col)
    front = (nrm[..., 1] < -0.2) & (pos[..., 2] > L["chin"] - 0.04)
    u = ((pos[..., 0] - cx) / mpp + px / 2).astype(np.int32)
    v = (px / 2 - (pos[..., 2] - cz) / mpp).astype(np.int32)
    ok = front & (u >= 0) & (u < px) & (v >= 0) & (v < px)
    samp = np.zeros((TEX, TEX, 4), np.float32)
    samp[ok] = canvas[v[ok], u[ok]]
    a = samp[..., 3:4]
    col = col * (1 - a) + samp[..., :3] * a
    # the lash line painted from the 3D eye itself, along the upper edge of the opening, corner to corner of the
    # whole eye (owner, 26 Dec 2026: the drawn one, projected, only spanned the pupil); heavier in the middle and
    # at the outer corner, a small flick out there if the design has lashes
    lash = np.array([0.165, 0.10, 0.086], np.float32)
    r_eye = L["eye_r"]
    for sx_ in (-1.0, 1.0):
        c_eye = np.array([sx_ * L["eye_x"], L["eye_y"], L["eye_z"]])
        dd = np.linalg.norm(pos - c_eye, axis=-1) - r_eye      # the lid's margin is where the skin meets the ball
        up = np.clip((pos[..., 2] - c_eye[2]) / r_eye, 0.0, 1.0)
        outer = np.clip((pos[..., 0] - c_eye[0]) * sx_ / r_eye, 0.0, 1.0)
        near = (nrm[..., 1] < 0.35) & (np.abs(pos[..., 0] - c_eye[0]) < r_eye * 1.4) & (np.abs(pos[..., 2] - c_eye[2]) < r_eye * 1.3)
        band = near & (dd > -0.007) & (dd < 0.0016 + 0.0014 * up + 0.0008 * outer) & (pos[..., 2] > c_eye[2] - r_eye * 0.3)
        if f.lashes:                                   # the flick past the outer corner, up and out
            fx = (pos[..., 0] - c_eye[0]) * sx_ - r_eye * 0.95
            fz = pos[..., 2] - (c_eye[2] - r_eye * 0.05)
            band |= near & (fx > 0) & (fx < 0.006) & (np.abs(fz - fx * 0.7) < 0.0012)
        col = np.where(band[..., None], lash, col)
    img = bpy.data.images.new(f.name + "_skin", TEX, TEX)
    img.pixels[:] = np.concatenate([col[::-1], np.ones((TEX, TEX, 1), np.float32)], -1).ravel()
    path = os.path.join(OUT, f.name.replace(" ", "_") + "_skin.png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def skin_material(body, img):
    mat = bpy.data.materials.new("skin")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = img
    nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55
    bsdf.inputs["Subsurface Weight"].default_value = 0.12
    bsdf.inputs["Subsurface Radius"].default_value = (0.9, 0.45, 0.3)
    bsdf.inputs["Subsurface Scale"].default_value = 0.01
    body.data.materials.clear()
    body.data.materials.append(mat)


def eye_texture(f):
    """The design's eyes: a large iris with a darker rim, a round pupil, a catchlight (matches the eye
    model's planar texture, the iris at its centre)."""
    n = 256
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, n, n)
    c = cairo.Context(s)
    c.set_source_rgb(0.96, 0.95, 0.93)
    c.paint()
    col = C.rgb(f.eyes)
    g = cairo.RadialGradient(128, 134, 4, 128, 128, 46)
    g.add_color_stop_rgb(0, *C.shade(col, 1.45))
    g.add_color_stop_rgb(0.7, *col)
    g.add_color_stop_rgb(1, *C.shade(col, 0.45))
    c.set_source(g)
    c.arc(128, 128, 46, 0, math.tau)
    c.fill()
    c.set_source_rgb(0.04, 0.03, 0.03)
    c.arc(128, 128, 19, 0, math.tau)
    c.fill()
    c.set_source_rgb(1, 1, 1)
    c.arc(112, 112, 9, 0, math.tau)
    c.fill()
    c.arc(142, 143, 4, 0, math.tau)
    c.fill()
    path = os.path.join(OUT, f.name.replace(" ", "_") + "_eyes.png")
    s.write_to_png(path)
    return bpy.data.images.load(path)


def eye_material(eyes, f):
    img = eye_texture(f)
    for m in eyes.data.materials:
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tn = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and "Eye" in n.image.name and "Normal" not in n.image.name), None)
        if tn:
            tn.image = img
        bsdf.inputs["Roughness"].default_value = 0.08
        bsdf.inputs["Coat Weight"].default_value = 0.6


def aim(arm, name, target):
    """Turn a pose bone (about its head) so it points along target (world)."""
    b = arm.pose.bones[name]
    bpy.context.view_layer.update()
    head = b.head.copy()
    q = (b.tail - b.head).normalized().rotation_difference(Vector(target).normalized())
    b.matrix = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ b.matrix
    bpy.context.view_layer.update()


def display_pose(arm, build="medium"):
    """A relaxed stance for showing (owner: the posture was stiff): arms hanging close with the elbows a
    little bent and the hands turned in, the weight on one leg with the other knee eased, the head tilted."""
    out = {"thin": 0.13, "medium": 0.17, "large": 0.3}[build]
    for s, sign in (("l", 1), ("r", -1)):
        aim(arm, "upperarm_%s" % s, (sign * out, 0.05, -1))
        aim(arm, "lowerarm_%s" % s, (sign * out * 0.4, -0.3, -1))
        aim(arm, "hand_%s" % s, (sign * out * 0.1, -0.2, -1))
    aim(arm, "thigh_r", (-0.06, -0.07, -1))                 # the easy leg: knee forward a little
    aim(arm, "calf_r", (-0.03, 0.08, -1))
    aim(arm, "Head", (-0.05, -0.04, 1))


def flattering_light(L):
    """Balance's flattering light: warm key, cool soft fill, rim; AgX."""
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (*linear("#b9c7dc"), 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    sc.world = w
    def area(name, loc, energy, colour, size):
        l = bpy.data.lights.new(name, "AREA")
        l.energy = energy
        l.color = linear(colour)
        l.size = size
        o = bpy.data.objects.new(name, l)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, L["eye_z"] - 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        return o
    area("key", (-1.6, -2.2, L["eye_z"] + 1.6), 230, "#ffe2c6", 2.2)
    area("rim", (1.4, 2.0, L["eye_z"] + 1.0), 260, "#e4ecff", 1.2)
    area("fill", (1.8, -1.8, L["eye_z"] - 0.3), 60, "#d6e2ff", 3.0)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = -0.2
    try:
        sc.view_settings.look = "AgX - Punchy"          # keeps skin warm; base AgX greyed it
    except TypeError:
        pass
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def render(L, path, full=True, frac=1.0):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    camd = bpy.data.cameras.new("cam")
    camd.lens = 85
    cam = bpy.data.objects.new("cam", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    if full:
        tgt = Vector((0, 0, L["top"] * 0.5))
        cam.location = (0.0, -6.4, L["top"] * 0.55)
        sc.render.resolution_x, sc.render.resolution_y = 420, 760
    else:
        tgt = Vector((0, 0, L["eye_z"] - 0.03))
        cam.location = (0.25, -1.55, L["eye_z"] + 0.05)
        sc.render.resolution_x, sc.render.resolution_y = 460, 520
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def to_bone(o, arm, bone):
    bpy.context.view_layer.update()
    mw = o.matrix_world.copy()
    o.parent = arm
    o.parent_type = "BONE"
    o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


# --- clothes: shells grown from the body, the design projected onto them -------------------------------
def weights(body):
    names = {g.index: g.name for g in body.vertex_groups}
    out = []
    for v in body.data.vertices:
        d = {}
        for g in v.groups:
            d[names[g.group]] = d.get(names[g.group], 0) + g.weight
        out.append(d)
    return out


def shell(body, name, keep, inflate, colour, zmin=-1.0, zmax=9.0, cut=None, flat_hem=None):
    """A garment as a copy of the body's skin where keep(weights, position) holds, pushed out by inflate.
    It keeps the body's weights and UVs, so it moves with the rig and takes a texture in the body's layout."""
    import bmesh
    ob = body.copy()
    ob.data = body.data.copy()
    ob.name = name
    bpy.context.scene.collection.objects.link(ob)
    W = weights(body)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    mw = ob.matrix_world
    ok = {}
    torso = bm.verts.layers.int.new("torso")
    lo_z = zmin - 0.06 if flat_hem is not None else zmin           # a little extra, cut level below
    for v in bm.verts:
        p = mw @ v.co
        ok[v] = (lo_z <= p.z <= zmax) and keep(W[v.index], p) and not (cut and cut(p))
        v[torso] = int(sum(x for k, x in W[v.index].items() if k.startswith(("upperarm", "lowerarm", "hand"))) < 0.3)
    # a face stays if most of its corners belong: single stray vertices no longer punch holes
    drop = [f_ for f_ in bm.faces if sum(ok[v] for v in f_.verts) * 2 < len(f_.verts)]
    bmesh.ops.delete(bm, geom=drop, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)    # the texture's seams split vertices: join them, or the shell cracks
    if flat_hem is not None:
        # a straight hem: the torso (not the sleeves) cut by a level plane, everything below it dropped
        inv = mw.inverted()
        body_faces = [f_ for f_ in bm.faces if all(v[torso] for v in f_.verts)]
        geom = list({v for f_ in body_faces for v in f_.verts}) + list({e for f_ in body_faces for e in f_.edges}) + body_faces
        plane = inv @ Vector((0, 0, flat_hem))
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=plane, plane_no=(0, 0, 1), clear_inner=True)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    # push out along normals averaged with every vertex at the same place (seams in the texture leave
    # duplicates whose own normals differ, which opened slits at the shoulders)
    from scipy.spatial import cKDTree
    co = np.array([tuple(v.co) for v in bm.verts])
    nr = np.array([tuple(v.normal) for v in bm.verts])
    tree = cKDTree(co)
    groups = tree.query_ball_point(co, 0.0008)        # true duplicates only: the inner thighs are closer than 4 mm
    for v, g in zip(bm.verts, groups):
        n = nr[g].mean(0)
        n /= max(np.linalg.norm(n), 1e-9)
        v.co += Vector(n) * inflate
    bm.to_mesh(ob.data)
    bm.free()
    # the base mesh's own hard-edged normals along its texture seams showed as lines down the garments
    for o_ in bpy.data.objects:
        o_.select_set(o_ == ob)
    bpy.context.view_layer.objects.active = ob
    try:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except RuntimeError:
        pass
    ob.data.materials.clear()
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*linear(colour), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    ob.data.materials.append(m)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    return ob


def cuffs(ob, arm):
    """Straight cuffs: each sleeve cut across the wrist by a plane square to the forearm (the weight rule
    left them ragged), everything past it toward the hand dropped."""
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    inv = ob.matrix_world.inverted()
    for side in ("l", "r"):
        hb, lb = arm.data.bones["hand_" + side], arm.data.bones["lowerarm_" + side]
        wr = arm.matrix_world @ hb.head_local
        d = (arm.matrix_world.to_3x3() @ (hb.head_local - lb.head_local)).normalized()
        cut_at = wr - d * 0.012
        near = [f_ for f_ in bm.faces if ((ob.matrix_world @ f_.calc_center_median()) - wr).length < 0.13]
        geom = list({v for f_ in near for v in f_.verts}) + list({e for f_ in near for e in f_.edges}) + near
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=inv @ cut_at,
                               plane_no=(inv.to_3x3() @ d).normalized(), clear_outer=True)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def has(*names):
    return lambda w, p: sum(x for k, x in w.items() if k.startswith(names)) > 0.5


def tube(name, body, z_top, z_bot, flare, colour, ease=0.02, gap=None, bone="pelvis", arm=None, front=None):
    """A skirt-like tube round the hips (a kuspuk's or a coat's lower part): its rings follow the body's
    width at the top and flare towards the hem. gap: an opening at the front (radians each side)."""
    import bmesh
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    near = [p for p in bv if abs(p.z - z_top) < 0.03]
    hx = max(abs(p.x) for p in near if abs(p.x) < 0.3) + ease
    fy = min(p.y for p in near) - ease
    by = max(p.y for p in near) + ease
    cy = (fy + by) / 2
    hy = (by - fy) / 2
    bm = bmesh.new()
    rings, segs = 8, 40
    vs = []
    for i in range(rings + 1):
        t = i / rings
        z = z_top + (z_bot - z_top) * t
        k = 1 + flare * t ** 1.3
        row = []
        for j in range(segs + 1):
            th = 2 * math.pi * j / segs                          # 0 at the front (-y)
            if (gap and min(th, 2 * math.pi - th) < gap) or (front and min(th, 2 * math.pi - th) > front):
                row.append(None)
                continue
            row.append(bm.verts.new((hx * k * math.sin(th), cy - hy * k * math.cos(th), z)))
        vs.append(row)
    for i in range(rings):
        for j in range(segs):
            q = [vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]]
            if all(q) and len(set(q)) == 4:
                bm.faces.new(q)
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    sol = ob.modifiers.new("thick", "SOLIDIFY")
    sol.thickness = 0.006
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*linear(colour), 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
    me.materials.append(m)
    for poly in me.polygons:
        poly.use_smooth = True
    if arm and bone == "pelvis" and "thigh_l" in arm.data.bones:
        # skinned: the top rides the pelvis and the lower rings follow the thigh on their side, so a leg
        # stepping forward carries the skirt instead of going through it (owner, 17 Dec 2026: Bess walking)
        xl = (arm.matrix_world @ arm.data.bones["thigh_l"].head_local).x
        gp, gl, gr = (ob.vertex_groups.new(name=n) for n in ("pelvis", "thigh_l", "thigh_r"))
        for v in me.vertices:
            t = (z_top - v.co.z) / max(z_top - z_bot, 1e-6)
            a = 0.85 * min(max(t, 0.0), 1.0) ** 1.1     # more thigh follow: the leg no longer shows through mid-stride
            side = min(max(0.5 + 0.8 * v.co.x / (hx * (1 + flare)) * (1 if xl > 0 else -1), 0.0), 1.0)
            gp.add([v.index], 1.0 - a, "REPLACE")
            if a > 0:
                gl.add([v.index], a * side, "REPLACE")
                gr.add([v.index], a * (1 - side), "REPLACE")
        ob.parent = arm
        mod = ob.modifiers.new("rig", "ARMATURE")
        mod.object = arm
        bpy.context.view_layer.objects.active = ob
        for o_ in bpy.data.objects:
            o_.select_set(o_ == ob)
        bpy.ops.object.modifier_move_to_index(modifier="rig", index=0)
    elif arm:
        to_bone(ob, arm, bone)
    return ob


def trim_band(ob, hem_z, height, trim, rick, base):
    """A kuspuk's hem: a band of trim with a rickrack zigzag, as vertex colours (so the game has them too)."""
    import bmesh
    # enough rings near the hem for the zigzag to show
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-4 and min(v.co.z for v in e.verts) < hem_z + height * 1.6]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=6, use_grid_fill=True)
    bm.to_mesh(me)
    bm.free()
    attr = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    tb, rk, bs = (np.array(linear(c)) for c in (trim, rick, base))     # colour attributes are linear
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            ang = math.atan2(v.x, v.y)
            zz = hem_z + height * 0.45 + 0.03 * abs(((ang * 7.0 / math.pi) % 2.0) - 1.0)
            col = rk if abs(v.z - zz) < 0.006 else (tb if v.z < hem_z + height else bs)
            attr.data[li].color = (*col, 1.0)
    m = me.materials[0]
    nt = m.node_tree
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "Col"
    nt.links.new(ca.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    # the trim band as a piece of its own ("..._trim"): the creator tints the kuspuk, never its trim
    for o_ in bpy.data.objects:
        o_.select_set(o_ == ob)
    bpy.context.view_layer.objects.active = ob
    for poly in me.polygons:
        poly.select = sum(me.vertices[i].co.z for i in poly.vertices) / len(poly.vertices) < hem_z + height
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    for poly in me.polygons:
        poly.select = sum(me.vertices[i].co.z for i in poly.vertices) / len(poly.vertices) < hem_z + height
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    for o_ in bpy.context.selected_objects:
        if o_ != ob:
            o_.name = ob.name + "_trim"
            o_.data.materials[0] = o_.data.materials[0].copy()       # its own material, untinted
            return o_
    return None


def figure_canvas(f, L, body, px=1400):
    """The 2D design's whole figure drawn to the model's scale, front on, for projecting the clothes:
    the crown at the head's top, the soles at the ground, widths matched at the shoulders."""
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    top = L["top"]
    shoulder_z = top - (C.Y["shoulder"] + 0.12) / C.Y["sole"] * top
    near = [p for p in bv if abs(p.z - shoulder_z) < 0.02 and abs(p.x) < 0.35]
    sh = max(abs(p.x) for p in near)
    mz = top / C.Y["sole"]                                   # metres per design unit, up
    mx = sh / (f.b["sh"] + 0.02)                             # and across
    hgt = top * 1.05
    m_per_px = hgt / px
    wpx = int(px * 0.7)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, wpx, px)
    c = cairo.Context(s)
    c.save()
    c.translate(wpx / 2, (hgt - top) / m_per_px)
    c.scale(mx / mz, 1.0)
    C.draw_figure(c, f, 0, 0, mz / m_per_px, head=False, arms=False)   # the 3D has its own head, hair and arms   # the clothes only: the 3D has its own head and hair
    c.restore()
    buf = np.frombuffer(s.get_data(), np.uint8).reshape(px, wpx, 4).astype(np.float32) / 255.0
    rgba = buf[:, :, [2, 1, 0, 3]].copy()
    a = np.maximum(rgba[:, :, 3:4], 1e-6)
    rgba[:, :, :3] = np.where(rgba[:, :, 3:4] > 0, rgba[:, :, :3] / a, 0)
    to_px = lambda x, z: ((wpx / 2 + x / m_per_px), (hgt - z) / m_per_px)
    return rgba, to_px


def project_design(ob, f, canvas, to_px, colour, back=True, xmax=0.3, name=None, zclamp=None, rib=None):
    """Paint the garment with the design seen from the front (and its mirror on the back where the garment
    is the same all round), its own colour elsewhere."""
    maps = bake_maps(ob)
    pos, nrm = maps["Position"], maps["Normal"]
    H_, W_ = canvas.shape[:2]
    # zclamp: never sample the drawing below this height (below its own hem the drawing has the trousers);
    # the hem's last band of the design (its ribbing) carries straight down to the 3D hem instead
    u, v = to_px(pos[..., 0], pos[..., 2] if zclamp is None else np.maximum(pos[..., 2], zclamp))
    u = u.astype(np.int32)
    v = v.astype(np.int32)
    ok = (u >= 0) & (u < W_) & (v >= 0) & (v < H_) & (np.abs(pos[..., 0]) < xmax)
    front = nrm[..., 1] < -0.45                       # only what faces the viewer (the sides would smear)
    rear = nrm[..., 1] > 0.45
    use = ok & (front | (rear & back))
    col = np.tile(np.array(C.rgb(colour), np.float32), (TEX, TEX, 1))
    samp = np.zeros((TEX, TEX, 4), np.float32)
    samp[use] = canvas[v[use], u[use]]
    a = samp[..., 3:4]
    col = col * (1 - a) + samp[..., :3] * a
    if rib is not None:
        # a knit rib band painted from the 3D position: level all round (projected, it came out ragged)
        z0, z1 = rib
        band = (pos[..., 2] < z1) & (np.abs(nrm).sum(-1) > 0.1)
        ang = np.arctan2(pos[..., 0], -pos[..., 1])
        stripe = (np.mod(ang * 70.0 / np.pi, 1.0) < 0.3)
        c0 = np.array(C.rgb(colour), np.float32)
        rc = np.where(stripe[..., None], c0 * 0.74, c0 * 0.88)
        edge = np.abs(pos[..., 2] - z1) < 0.0035                     # the band's top line
        rc = np.where(edge[..., None], c0 * 0.7, rc)
        col = np.where(band[..., None], rc, col)
    img = bpy.data.images.new((name or ob.name) + "_tex", TEX, TEX)
    img.pixels[:] = np.concatenate([col[::-1], np.ones((TEX, TEX, 1), np.float32)], -1).ravel()
    m = ob.data.materials[0]
    tn = m.node_tree.nodes.new("ShaderNodeTexImage")
    tn.image = img
    m.node_tree.links.new(tn.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    img.filepath_raw = os.path.join(OUT, (name or ob.name).replace(" ", "_") + ".png")
    img.file_format = "PNG"
    img.save()


# --- hair, beards and hats: big simple shapes, as the designs draw them ---------------------------------
def head_fit(body, L):
    """An ellipsoid fitted to the skull (the head above the brow and behind the face)."""
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    hd = [p for p in bv if p.z > L["eye_z"] - 0.01 and abs(p.x) < 0.2]
    lo = Vector((min(p.x for p in hd), min(p.y for p in hd), min(p.z for p in hd)))
    hi = Vector((max(p.x for p in hd), max(p.y for p in hd), max(p.z for p in hd)))
    c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2 + 0.006, L["eye_z"] - 0.005))
    r = Vector(((hi.x - lo.x) / 2, (hi.y - lo.y) / 2, hi.z - c.z))
    return c, r


def sdf_object(name, fn, lo, hi, step, colour, rough=0.45, sheen=True):
    import head_sdf as S
    v, fcs = S.surface(fn, lo, hi, step)
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], fcs.tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    dec = ob.modifiers.new("reduce", "DECIMATE")
    dec.ratio = min(1.0, 6000 / max(1, len(me.polygons)))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*linear(colour), 1)
    b.inputs["Roughness"].default_value = rough
    if sheen:                              # a soft sheen, not plastic (the hair read as moulded)
        b.inputs["Coat Weight"].default_value = 0.08
        b.inputs["Coat Roughness"].default_value = 0.5
        b.inputs["Roughness"].default_value = max(rough, 0.55)
    me.materials.append(m)
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


def surface_samples(body, bv, keep, n=6):
    """The body's surface sampled across its faces (its vertices are ~1 cm apart: a layer that follows them
    closely came out in dots and streaks), for the faces whose middle passes keep(points)."""
    tri = np.array([list(pl.vertices)[:3] for pl in body.data.polygons if len(pl.vertices) >= 3])
    quads = [pl.vertices for pl in body.data.polygons if len(pl.vertices) == 4]
    if quads:
        tri = np.concatenate([tri, np.array([[q[0], q[2], q[3]] for q in quads])])
    tri = tri[keep(bv[tri].mean(1))]
    wts = np.array([(a, b, 1 - a - b) for a in np.linspace(0, 1, n) for b in np.linspace(0, 1, n) if a + b <= 1.0001])
    return np.concatenate([bv, np.einsum("wk,tkd->twd", np.clip(wts, 0, 1), bv[tri]).reshape(-1, 3)])


def ear_box(body, cc, rr):
    """The ear's extent in head units (X across, Y back, Z up from the eyes), measured from the body: its front,
    back, top and bottom (the guesses were too low and too far forward: hair crossed the top of the ear)."""
    bv = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
    X = np.abs(bv[:, 0] - cc[0]) / rr[0]
    Y = (bv[:, 1] - cc[1]) / rr[1]
    Z = (bv[:, 2] - cc[2]) / rr[2]
    e = (X > 0.85) & (np.abs(Y) < 0.6) & (Z > -0.6) & (Z < 0.5)
    if e.sum() < 4:
        return dict(front=-0.1, back=0.28, top=0.18, bottom=-0.32)
    return dict(front=float(Y[e].min()), back=float(Y[e].max()), top=float(Z[e].max()), bottom=float(Z[e].min()))


def scalp_zone(cc, rr, ear=None):
    """Where hair grows on the head (owner, 26 Dec 2026: "a map of where hair goes … zones that hair can go"),
    as a distance outside the zone (negative inside), in head units scaled to metres:
      - above the top of the ear, all round (the front hairline is cut separately);
      - behind the ear, down to just under it, the line falling to the nape at the back;
      - a sideburn in front of the ear that stops high, at the top of the ear (a beard brings its own on down).
    Never in front of the ear below its top, never over the ear, never under the jaw. The hair's edge keeps
    close to the ear, within its shadow (owner, 26 Dec 2026)."""
    ear = ear or dict(front=-0.1, back=0.28, top=0.18, bottom=-0.32)
    top, back, front, bottom = ear["top"], ear["back"], ear["front"], ear["bottom"]
    yc, zc = (front + back) / 2, (top + bottom) / 2
    ey_, ez_ = (back - front) / 2 + 0.07, (top - bottom) / 2 + 0.035          # the ear and a little round it
    import head_sdf as S
    def out(p):
        X = (p[..., 0] - cc[0]) / rr[0]
        Y = (p[..., 1] - cc[1]) / rr[1]
        Z = (p[..., 2] - cc[2]) / rr[2]
        # where hair may not grow, each as a distance (negative inside); smooth, round edges (box cuts left a
        # frame of hair round the ear)
        e_ear = (np.sqrt(((Y - yc) / ey_) ** 2 + ((Z - zc) / ez_) ** 2) - 1.0) * min(ey_ * rr[1], ez_ * rr[2])
        e_front = np.maximum.reduce([(Y - (front - 0.02)) * rr[1], (Z - (top - 0.05)) * rr[2], (0.6 - np.abs(X)) * rr[0]])
        back_line = (bottom - 0.05) - (0.95 + bottom) * np.clip((Y - back - 0.06) / max(1.0 - back, 0.1), 0.0, 1.0)
        e_low = (Z - back_line) * rr[2]
        return -S.smin(S.smin(e_ear, e_front, 0.01), e_low, 0.01)
    return out


def hair(f, body, L, arm):
    """Hair as silhouette (owner, 17 Dec 2026): it meets or comes past the hairline unless bald, and is made
    of big locks that change the outline, the easiest way to tell people apart at a distance. Long bangs
    cross the forehead to one ear; long hair drapes over the shoulders and makes a V down the back."""
    import head_sdf as S
    c, r = head_fit(body, L)
    cc = np.array(c)
    rr = np.array(r)
    ear_d = ear_box(body, cc, rr)
    zone = scalp_zone(cc, rr, ear_d)
    col = C.HAIR.get(f.hair_col, f.hair_col) if isinstance(f.hair_col, str) else f.hair_col
    style = f.hair
    if style == "bald":
        return []
    def P(x, y, z):                     # a point in head units: x across, y back (+) / face (-), z up
        return cc + np.array([x * rr[0], y * rr[1], z * rr[2]])
    def lock(p, pts, r0, r1, k=0.008):
        d = np.full(p.shape[:-1], 1.0)
        n = len(pts) - 1
        for i in range(n):
            ra = r0 + (r1 - r0) * i / n
            rb = r0 + (r1 - r0) * (i + 1) / n
            d = S.smin(d, S.cone(p, pts[i], pts[i + 1], ra, rb), k)
        return d
    def lock_r(p, pts, radii, k=0.008):
        """A lock whose radius is given at each of its points (thickest where the hair has spread)."""
        d = np.full(p.shape[:-1], 1.0)
        for i in range(len(pts) - 1):
            d = S.smin(d, S.cone(p, pts[i], pts[i + 1], radii[i], radii[i + 1]), k)
        return d
    def ribbon(p, pts, w0, w1, th, k=0.004, pool=None):
        """A flat lock (owner, 30 Dec 2026: loose hair in front, not ropes): a band w across (half-width, from w0 at
        its root to w1 at its end) and th thick (half), lying flat with its face out from the body's axis, along
        the path resampled smooth every 1.5 cm."""
        P_ = np.array(pts, float)
        L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))])
        n_ = max(2, int(L_[-1] / 0.015) + 1)
        sp = np.linspace(0, L_[-1], n_)
        Q = np.stack([np.interp(sp, L_, P_[:, j]) for j in range(3)], -1)
        for _ in range(2):                                            # (eased: no kinks)
            Q[1:-1] = (Q[:-2] + 2 * Q[1:-1] + Q[2:]) / 4
        d = np.full(p.shape[:-1], 1.0)
        for i in range(len(Q) - 1):
            a, b = Q[i], Q[i + 1]
            t = b - a
            ln = max(np.linalg.norm(t), 1e-6)
            t = t / ln
            mid = (a + b) / 2
            nrm = np.array([mid[0] - cc[0], mid[1] - cc[1], 0.0])
            if pool is not None:
                # (a lock hanging in front, its face forward, so it spills wide where it meets the collarbone as
                # seen from the front; owner, 31 Dec 2026, Tina's: the widening had shown only in profile)
                nrm = np.array([0.0, -1.0, 0.0]) * 0.85 + nrm / max(np.linalg.norm(nrm), 1e-6) * 0.15
            nrm = nrm - t * nrm.dot(t)
            nrm = nrm / max(np.linalg.norm(nrm), 1e-6)
            q = p - a
            s_ = np.clip((q @ t) / ln, 0.0, 1.0)
            r = p - (a + s_[..., None] * (b - a))
            dn = np.abs(r @ nrm)
            dl = np.linalg.norm(r - (r @ nrm)[..., None] * nrm, axis=-1)
            w = w0 + (w1 - w0) * (i + s_) / (len(Q) - 1)
            if pool is not None:
                # (pooling a little where it rests on the collarbone, wider there, then narrowing below it to a long
                # oval end: owner, 30 Dec 2026 at 20:54, Tina's)
                zz = a[2] + s_ * (b[2] - a[2])
                bump = np.exp(-((zz - pool) / 0.06) ** 2)
                w = w * (1.0 + 1.1 * bump)
                below = np.clip((pool - zz) / 0.2, 0.0, 1.0)
                w = w * (1.0 - 0.6 * below ** 1.3)              # (tapering below to a rounded point at the breast)
                th_ = th * (1.0 + 0.7 * bump)                   # (and fuller there, as in profile)
            else:
                th_ = th
            ex, ey = dl - w, dn - th_
            seg = np.sqrt(np.maximum(ex, 0) ** 2 + np.maximum(ey, 0) ** 2) + np.minimum(np.maximum(ex, ey), 0) - 0.002
            d = S.smin(d, seg, k)
        return d
    def on_skull(x, z, out=0.2):
        """A point in head units lying just outside the back of the skull at (x, z)."""
        return P(x, math.sqrt(max(0.05, 1.0 - z * z - x * x)) + out, z)
    # the body below the head, for hair that drapes onto it
    torso = surface_samples(body, np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices]),
                            lambda m: (m[:, 2] > cc[2] - 0.75) & (np.abs(m[:, 0]) < 0.3))
    torso = torso[(torso[:, 2] > cc[2] - 0.75) & (np.abs(torso[:, 0]) < 0.3)]
    def drape(x, y0, z0, z_tip, way, r0, r1, steps=24):
        """A lock's path from (x, y0, z0) (offsets from the head's middle) down to z_tip: straight down until it
        meets the body, then over it, eased toward it as it falls (gravity) and lying on it, never in it.
        way +1: down the back; -1: down the front."""
        pts = []
        y = cc[1] + y0
        for j in range(steps + 1):
            t = j / steps
            z = cc[2] + z0 + (z_tip - z0) * t
            r = r0 + (r1 - r0) * t
            near = torso[(np.abs(torso[:, 0] - (cc[0] + x)) < 0.02) & (np.abs(torso[:, 2] - z) < 0.02)]
            if len(near):
                lo_, hi_ = near[:, 1].min(), near[:, 1].max()
                # more room toward the tips: the figure stands with its arms down, its back further out than
                # in this T-pose, and the hair was cut off by the back (owner, 26 Dec 2026)
                gap = 0.003 + 0.05 * t
                if way > 0:
                    y = max(hi_ + r + gap, y - 0.5 * abs(z_tip - z0) / steps if j else y)
                    y = min(y, max(hi_ + r + gap, y))
                else:
                    if lo_ - r < y < hi_ + r:               # landed on the shoulder: over it to the front
                        y = lo_ - r - gap
                    y = min(lo_ - r - gap, y + 0.5 * abs(z_tip - z0) / steps)
            pts.append(np.array([cc[0] + x, y, z]))
        return pts
    # the head and body together, for hair falling past one onto the other
    from scipy.spatial import cKDTree as _KD
    _hb = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
    _hb = surface_samples(body, _hb, lambda m: (m[:, 2] > cc[2] - 0.75) & (np.abs(m[:, 0]) < 0.17))
    _hb = _hb[(_hb[:, 2] > cc[2] - 0.75) & (np.abs(_hb[:, 0]) < 0.17)]
    def fall(x, y0, z0, z_tip, way, r, gap=0.004, dz=0.004):
        """A lock's path as gravity lays it (owner, 26 Dec 2026: "fall straight until hitting the body, then
        conform to the body"): from (x, y0, z0) in metres it drops straight down until the head or body is in its
        way, then lies on that surface at the back (way +1) or front (-1), r + gap off it, following it in and out
        as it goes down. Returns points in metres."""
        sl = _hb[np.abs(_hb[:, 0] - x) < r * 0.5 + 0.006]
        def clear(z_):
            # more room over the base of the neck and the shoulders: a turtleneck's collar lies there, and the
            # shoulders rise and roll back as the arms come down from this pose to the idle (the hair went in)
            # (measured in the idle: the upper back stands up to 2 cm further out than in this pose, down to the
            # shoulder blades' lower edge)
            d_ = cc[2] - z_
            up = min(max((d_ - 0.10) / 0.06, 0.0), 1.0)
            down = min(max((0.46 - d_) / 0.12, 0.0), 1.0)
            trap = math.sin(math.pi * min(max((d_ - 0.14) / 0.2, 0.0), 1.0))     # the tops of the shoulders rise most
            # (no extra room: the hair moves with the skin under it now, sharing its weights)
            return r + gap
        cl = clear(z0)
        def slab(z_):
            q = sl[np.abs(sl[:, 2] - z_) < max(dz, 0.004)]
            return (q[:, 1].min(), q[:, 1].max()) if len(q) else None
        y, z = y0, z0
        sb = slab(z)
        if sb and sb[0] - cl < y < sb[1] + cl:
            y = sb[1] + cl if way > 0 else sb[0] - cl
        pts = [np.array([x, y, z])]
        touching = False
        while z > z_tip:
            z -= dz
            cl = clear(z)
            sb = slab(z)
            if sb:
                surf = sb[1] + cl if way > 0 else sb[0] - cl
                # below the neck long hair rests on the back and chest even where it would hang clear of them
                # (owner, 27 Dec 2026: on the body, moving with it)
                if way > 0 and z < cc[2] - 0.2:
                    touching = True
                if touching or sb[0] - cl < y < sb[1] + cl:
                    # the head only pushes it out: it falls straight from the back of the skull, never hugging the
                    # nape under it; it lies on the body from the shoulders down
                    if z < cc[2] - 0.15 or not (sb[0] - cl < y < sb[1] + cl):
                        touching = touching or z < cc[2] - 0.15
                    y = surf if (touching or (way > 0 and surf > y) or (way < 0 and surf < y)) else y
            pts.append(np.array([x, y, z]))
        # fewer points along it, where it bends (straight runs need two)
        keep = [pts[0]]
        for i in range(1, len(pts) - 1):
            a, b, c_ = keep[-1], pts[i], pts[i + 1]
            u = c_ - a
            off = np.linalg.norm(np.cross(b - a, u)) / max(np.linalg.norm(u), 1e-9)
            if off > 0.0012 or np.linalg.norm(b - a) > 0.05:
                keep.append(b)
        keep.append(pts[-1])
        return keep
    def curtain(x_half, z_start, tip_mid, tip_side, th_top=0.010, th_mid=0.016):
        """Long loose hair down the back as one draped sheet: each column across it falls from the back of the
        head as gravity lays it (fall), so its inside lies on the neck, shoulders and back with no gap; it is
        thickest a little below the head and thins to its tips, in strands, its ends in a V down the back with
        an uneven edge. Returns the sheet's distance function."""
        from scipy.interpolate import RegularGridInterpolator as RGI
        xs = np.linspace(-x_half, x_half, int(2 * x_half / 0.005) + 1)
        zs = np.arange(cc[2] + tip_mid - 0.03, z_start + 0.0201, 0.004)
        ys = np.full((len(xs), len(zs)), np.nan)
        for i, x in enumerate(xs):
            hd = _hb[(np.abs(_hb[:, 0] - (cc[0] + x)) < 0.004) & (np.abs(_hb[:, 2] - z_start) < 0.008)]
            if not len(hd):
                continue
            path = fall(cc[0] + x, hd[:, 1].max() + 0.001, z_start + 0.02, zs[0], +1, 0.002, gap=0.004, dz=0.004)
            pz = np.array([q[2] for q in path])[::-1]
            py = np.array([q[1] for q in path])[::-1]
            ys[i] = np.interp(zs, pz, py)
        good = ~np.isnan(ys).any(1)
        xs, ys = xs[good], ys[good]
        inner = RGI((xs, zs), ys, bounds_error=False, fill_value=None)
        xh = float(np.abs(xs).max())
        def fn(p):
            X = p[..., 0] - cc[0]
            Z = p[..., 2]
            q = np.stack([np.clip(X, xs[0], xs[-1]), np.clip(Z, zs[0], zs[-1])], -1)
            yin = inner(q.reshape(-1, 2)).reshape(X.shape)
            t = np.clip((z_start - Z) / (z_start - (cc[2] + tip_mid)), 0.0, 1.0)
            # more volume (owner, 27 Dec 2026), tapering to the ends, which are a set of rounded locks of uneven
            # length, together making a rough V down the back
            th = np.where(t < 0.25, th_top + (th_mid - th_top) * t / 0.25, th_mid - (th_mid - 0.012) * (t - 0.25) / 0.75)
            lw = 0.026                                                        # a lock's width at the ends
            li = np.floor(X / lw + 0.5)
            u = (X - li * lw) / (lw * 0.5)                                    # -1..1 across the lock
            jit = 0.012 * np.sin(li * 2.7) + 0.008 * np.sin(li * 5.3)          # uneven lengths, the V still smooth
            a = np.clip(np.abs(li * lw) / xh, 0.0, 1.0)
            tip0 = cc[2] + tip_side + (tip_mid - tip_side) * (1.0 - a) + jit
            round_ = lw * 0.5 * (1.0 - np.sqrt(np.clip(1.0 - u * u, 0.0, 1.0)))   # each end a round arc
            tip = tip0 + round_
            near_end = np.clip(1.0 - (Z - tip0) / 0.08, 0.0, 1.0)              # the locks part only near their ends
            # (finer, shallower strands: chunky ones read as ropes, owner 29 Dec 2026)
            th = th * (1.0 - 0.45 * near_end * u * u) * (0.94 + 0.06 * np.abs(np.sin(X / 0.009 * math.pi)))
            d = np.maximum(yin - p[..., 1], p[..., 1] - (yin + th))
            d = np.maximum(d, tip - Z)
            d = np.maximum(d, np.abs(X) - xh)
            return np.maximum(d, Z - (z_start + 0.03))
        return fn
    def long_sheet(th_max, z_start, tip_mid, tip_side, th_top=0.012, th_mid=0.022, firm=False, hug=False):
        """Long hair as one sheet round the back and sides of the head (owner, 30 Dec 2026: it read as a bob from the
        front and side, with ropes beneath): every line round it, from behind one ear round the back to behind the
        other, hangs straight down from the head, resting on the shoulders and lying on the back as it falls, so
        long hair's outline shows past the neck from the front and side. Smooth, fine shallow strands, its ends a
        soft curve higher at the sides. Returns its distance function."""
        from scipy.interpolate import RegularGridInterpolator as RGI
        hb = _hb
        ths = np.linspace(-th_max, th_max, int(2 * th_max / 0.035) + 1)
        z_lo = cc[2] + min(tip_mid, tip_side) - 0.03
        zs = np.arange(z_lo, z_start + 0.0201, 0.004)[::-1]           # (top down)
        dx, dy = hb[:, 0] - cc[0], hb[:, 1] - cc[1]
        h_th = np.arctan2(dx, dy)                                     # 0 straight back, + to the left
        h_r = np.hypot(dx, dy)
        R = np.zeros((len(ths), len(zs)))
        RB = np.zeros((len(ths), len(zs)))
        z_jaw = cc[2] - rr[2] * 0.75
        for i, th in enumerate(ths):
            near = np.abs(((h_th - th) + np.pi) % (2 * np.pi) - np.pi) < 0.06
            r = None
            for k, z in enumerate(zs):
                sel = near & (np.abs(hb[:, 2] - z) < 0.006)
                rb = float(h_r[sel].max()) if sel.any() else 0.0
                RB[i, k] = rb + 0.004
                # (hanging, leaning in only a little; the straight style below the jaw in close to the neck, so that
                # laid over a collar it lies on it, not out in the air beside it, and lands on the shoulder: owner,
                # 31 Dec 2026 at 17:52, Tina's, "will not bow out beyond 3 mm from the collar's surface")
                lean = 2.2 if (hug and z < z_jaw) else 0.55
                if r is None:
                    r = max(rb, 0.05) + 0.004
                else:
                    r = max(rb + 0.004, r - lean * 0.004)
                R[i, k] = r
        if hug:                                           # (and eased up and down, so it rounds onto the shoulder:
            for _ in range(4):                            # the V it made in profile softened)
                R[:, 1:-1] = np.maximum(RB[:, 1:-1], (R[:, :-2] + 2 * R[:, 1:-1] + R[:, 2:]) / 4)
        # smoothed round the head (no notches where a shoulder begins)
        for _ in range(3):
            R[1:-1] = np.maximum(R[1:-1], (R[:-2] + 2 * R[1:-1] + R[2:]) / 4)
        inner = RGI((ths, zs[::-1]), R[:, ::-1], bounds_error=False, fill_value=None)
        def fn(p):
            X = p[..., 0] - cc[0]
            Yb = p[..., 1] - cc[1]
            Z = p[..., 2]
            th = np.arctan2(X, Yb)
            r = np.hypot(X, Yb)
            q = np.stack([np.clip(th, ths[0], ths[-1]), np.clip(Z, zs[-1], zs[0])], -1)
            rin = inner(q.reshape(-1, 2)).reshape(X.shape)
            t = np.clip((z_start - Z) / (z_start - (cc[2] + tip_mid)), 0.0, 1.0)
            th_end = 0.013 if firm else 0.008
            tk = np.where(t < 0.2, th_top + (th_mid - th_top) * t / 0.2, th_mid - (th_mid - th_end) * (t - 0.2) / 0.8)
            tk = np.maximum(tk, th_end)                                      # (never so thin it breaks into shards)
            arc = th * np.maximum(r, 0.05)
            tk = tk * (0.97 + 0.03 * np.abs(np.sin(arc / 0.006 * math.pi)))   # fine, shallow strands
            a = np.clip(np.abs(th) / th_max, 0.0, 1.0)
            tip = cc[2] + tip_mid + (tip_side - tip_mid) * a ** 1.6 + 0.004 * np.sin(arc / 0.021 * math.pi)
            d = np.maximum(rin - r, r - (rin + tk))
            d = S.smax(d, tip - Z, 0.01)                                     # (its ends rounded)
            # (its sides go round behind the shoulders below the jaw, never down over the arms)
            # (round behind the shoulders before it reaches them: owner's check, 30 Dec 2026, it broke up on them)
            # (the straight style only; the half-up as approved)
            if firm:
                u_ = np.clip((cc[2] - rr[2] * 0.7 - Z) / 0.2, 0.0, 1.0)
                lim = th_max - 0.5 * u_ * u_ * (3 - 2 * u_)
            else:
                u_ = np.clip((cc[2] - rr[2] * 1.1 - Z) / 0.16, 0.0, 1.0)
                lim = th_max - 0.45 * u_ * u_ * (3 - 2 * u_)
            d = S.smax(d, (np.abs(th) - lim) * np.maximum(r, 0.05), 0.006)
            return np.maximum(d, Z - (z_start + 0.03))
        return fn
    short = style in ("pixie", "bun", "curly_short", "ponytail", "spiked", "bob")
    from scipy.spatial import cKDTree
    bv = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
    # the skull's surface, sampled across its faces too (its vertices alone are ~1 cm apart: a layer that
    # follows them closely came out in streaks)
    tri = np.array([list(pl.vertices)[:3] for pl in body.data.polygons if len(pl.vertices) >= 3])
    quads = [pl.vertices for pl in body.data.polygons if len(pl.vertices) == 4]
    if quads:
        tri = np.concatenate([tri, np.array([[q[0], q[2], q[3]] for q in quads])])
    wts = np.array([(a, b, 1 - a - b) for a in np.linspace(0, 1, 6) for b in np.linspace(0, 1, 6) if a + b <= 1.0001])
    near = bv[tri].mean(1)
    tri = tri[(near[:, 2] > cc[2] - rr[2] * 0.6) & (np.abs(near[:, 0]) < rr[0] * 1.6)]
    samp = np.einsum("wk,tkd->twd", np.clip(wts, 0, 1), bv[tri]).reshape(-1, 3)
    bv_head = np.concatenate([bv, samp])
    if style == "ponytail":                   # the tapered cap also covers the back of the head to the nape
        sk = bv_head[((bv_head[:, 2] > cc[2] + rr[2] * 0.15) & (bv_head[:, 1] > cc[1] - rr[1] * 0.95))
                     | ((bv_head[:, 2] > cc[2] - rr[2] * 0.75) & (bv_head[:, 1] > cc[1] + rr[1] * 0.1))
                     | ((bv_head[:, 2] > cc[2] - rr[2] * 0.5) & (np.abs(bv_head[:, 0]) > rr[0] * 0.7)
                        & (bv_head[:, 1] > cc[1] - rr[1] * 0.75))]
    else:
        sk = bv_head[(bv_head[:, 2] > cc[2] + rr[2] * 0.15) & (bv_head[:, 1] > cc[1] - rr[1] * 0.95)]
    skull = cKDTree(sk)
    def cap(p, lift=0.008, taper=False):
        dist, _ = skull.query(p.reshape(-1, 3), distance_upper_bound=0.06)
        dist = np.minimum(dist, 0.06).reshape(p.shape[:-1])
        if taper:
            # close to the head at the sides, thickening gradually to the crown (owner, 26 Dec 2026: "a more
            # gradual slope to the highest point … from the beard line"): the skull's own shape, no fitted shell
            t = np.clip((p[..., 2] - (cc[2] - rr[2] * 0.25)) / (rr[2] * 1.1), 0.0, 1.0)
            d = dist - (0.0065 + (lift + 0.004) * t ** 1.5)      # never under 6.5 mm: thinner broke into streaks on the grid
        else:
            d = S.ellipsoid(p, cc + np.array([0, 0.004, 0.016]), rr + np.array([lift, lift + 0.006, lift + 0.012]))
            # never thinner than a layer over the skull itself (the skull showed through at the forehead)
            d = S.smin(d, dist - (lift + 0.006), 0.008)
        # short hair clears the ears: the box out at the sides, below the eyes, around the ear (its signs were
        # backwards and cut a column off the crown instead: Hinta's bald strip, owner 26 Dec 2026)
        ear = np.maximum(rr[0] * 0.78 - np.abs(p[..., 0]), np.maximum(p[..., 2] - (cc[2] + 0.004), np.abs(p[..., 1] - (cc[1] - 0.004)) - rr[1] * 0.40))
        d = S.smax(d, -ear, 0.006) if short else d
        # the hairline: low enough to meet the forehead's top and come down at the temples
        front = (cc[1] - rr[1] * 0.30) - p[..., 1]
        # a rounded hairline, a little higher at the temples than the middle (it peaked up in the middle and left
        # a bare notch on the forehead where no fringe covers it)
        below = (cc[2] + rr[2] * (0.25 + 0.04 * (p[..., 0] / rr[0]) ** 2)) - p[..., 2]   # a soft M (owner, 26 Dec 2026)
        if style not in ("curly", "curly_short", "straight", "half_up"):
            # (straight and half-up hair: none, its crown flowing evenly into its sides, owner 29 Dec 2026)
            q = p - cc                    # big combed locks, fading out at the hairline (they made drips there)
            ang = np.arctan2(q[..., 0], q[..., 2] + rr[2] * 0.6)
            fade = np.clip((-below - 0.004) / 0.03, 0.0, 1.0)
            d = d - (0.002 if taper else 0.0035) * np.cos(ang * 14.0) * fade   # (a crest in the middle: a groove there read as a dimple, owner 27 Dec 2026)
        # the sideburn strip in front of the ear is not cut by the forehead's hairline (the zone sets its length)
        burn = np.maximum(rr[0] * 0.72 - np.abs(p[..., 0]), np.abs(p[..., 1] - (cc[1] + rr[1] * (ear_d["front"] - 0.14))) - rr[1] * 0.1)
        front = np.where(burn < 0, -1.0, front)
        d = S.smax(d, np.minimum(front, below), 0.006)
        return S.smax(d, zone(p), 0.008)
    def fringe(p, side=1.0, reach=1.0, low=0.42, r=(0.024, 0.012)):
        """Long bangs: from the part, across the forehead to the far ear (reach 1), or shorter."""
        d = np.full(p.shape[:-1], 1.0)
        for k, dz in enumerate((0.0, -0.08, -0.16, -0.24)):
            pts = [P(side * 0.4, -0.5, 0.95 + dz * 0.5), P(side * 0.1, -1.12, 0.66 + dz), P(-side * 0.45 * reach, -1.1, low + dz * 0.6),
                   P(-side * 1.0 * reach, -0.6, low - 0.22 + dz * 0.5)]
            d = S.smin(d, lock(p, pts, r[0], r[1]), 0.012)
        return d
    lo = cc - rr - 0.07
    hi = cc + rr + 0.07
    parts = []
    def front_lock(sd, r0=0.02, r1=0.011, hug_locks=False):
        """One lock each side tucked behind the ear and lying in front of the shoulder (owner, 26 Dec 2026): from
        the hairline back over the top of the ear, close to the head, behind it, then straight down past the
        lobe until it meets the shoulder, over it and down the chest, lying on it (fall)."""
        head_path = [P(sd * 0.80, -0.55, 0.85), P(sd * 1.0, -0.05, ear_d["top"] + 0.25),
                     P(sd * 0.99, ear_d["back"] + 0.12, ear_d["top"] - 0.02)]
        s0 = head_path[-1]
        r = (r0 + r1) / 2
        behind = fall(s0[0], s0[1], s0[2], cc[2] + rr[2] * (ear_d["bottom"] - 0.15), +1, r)    # clear of the ear
        e = behind[-1]
        # forward beside the neck before it drops, so it lands on the collarbone in front of the shoulder, not on
        # the shoulder's crest (owner, 27 Dec 2026), and lies on the chest from there
        z_n = cc[2] - 0.16
        x0 = e[0]
        if hug_locks:
            # (close beside the neck as it falls, not out at the head's width in the air: laid over a collar it then
            # lies on it, 3 mm off, lands on the collarbone and spreads there; owner, 31 Dec 2026 at 17:52, Tina's)
            nk = _hb[(np.abs(_hb[:, 2] - (z_n + 0.03)) < 0.008) & (np.abs(_hb[:, 1] - cc[1]) < 0.07)
                     & (np.abs(_hb[:, 0] - cc[0]) < 0.1)]
            if len(nk):
                nx = float(np.abs(nk[:, 0] - cc[0]).max())
                x0 = cc[0] + sd * (nx + 0.012 + r * 0.5)
        col = _hb[(np.abs(_hb[:, 0] - x0) < 0.012) & (np.abs(_hb[:, 2] - z_n) < 0.012)]
        y_f = (col[:, 1].min() - r - 0.004) if len(col) else e[1] - 0.05
        down = fall(x0, y_f, z_n + 0.02, cc[2] - 0.36, -1, r)
        return head_path + behind[1:] + down
    def tendril(sd):
        """A small, light strand in front of the ear (behind any tucked bangs), down to the jawline (owner,
        27 Dec 2026)."""
        # (on the front edge of the hair at the side, part of it, so no skin shows between: owner's check, 30 Dec)
        b_ = 0.0
        return [P(sd * 0.9, ear_d["front"] - 0.2 + b_, ear_d["top"] + 0.22), P(sd * 1.0, ear_d["front"] - 0.12 + b_, ear_d["top"] - 0.1),
                P(sd * 1.02, ear_d["front"] - 0.1 + b_, ear_d["bottom"] + 0.05),
                P(sd * 0.98, ear_d["front"] - 0.16 + b_ * 1.5, ear_d["bottom"] - 0.32)]
    def swept(sd, k, z_end):
        """Hair from the hairline swept back over the top of the ear, as if a hand had been run through it
        (owner, 26 Dec 2026), then down the back as gravity lays it."""
        y0, z0 = ((-0.48, 0.68), (-0.3, 0.88))[k]
        head_path = [P(sd * (0.87 + 0.03 * k), y0, z0), P(sd * (0.99 + 0.01 * k), -0.1, ear_d["top"] + 0.32 + 0.12 * k),
                     P(sd * (0.95 + 0.01 * k), ear_d["back"] + 0.2, ear_d["top"] + 0.02 + 0.1 * k)]
        s0 = head_path[-1]
        return head_path + fall(s0[0], s0[1], s0[2], z_end, +1, 0.014)[1:]
    if style in ("straight", "long", "half_up"):
        # long straight hair, smoothed (owner, 29 Dec 2026: less like ropes, less chunky, the crown flowing evenly
        # into the sides; the tendril in front of the ear kept): one shell over the head falling straight at the
        # sides, close outside the ears, to the jaw, and the sheet down the back from there; the half-up style the
        # same with its upper half drawn back to a knot behind the crown
        # (straight: the sheet down the back alone, the hair at the sides brought forward over the shoulders as
        # loose locks in front, so the back's V isn't broken by a step round the shoulder: owner, 30 Dec 2026)
        curt = long_sheet(1.2 if style == "straight" else 1.62, cc[2] + rr[2] * 0.15, -0.6, -0.4, th_top=0.012,
                         th_mid=0.022, firm=style in ("straight", "half_up"), hug=(style == "straight"))
        ear_x = float(np.abs(_hb[(_hb[:, 2] > cc[2] + rr[2] * (ear_d["bottom"] - 0.05)) & (_hb[:, 2] < cc[2] + rr[2] * (ear_d["top"] + 0.05))
                                 & (np.abs(_hb[:, 1] - cc[1]) < rr[1] * 0.6)][:, 0] - cc[0]).max()) if len(_hb) else rr[0] * 1.15
        sx = max(rr[0] + 0.016, ear_x + 0.01)
        sy = rr[1] + 0.02
        sz = rr[2] + 0.016
        z_side = cc[2] - rr[2] * (1.5 if style == "straight" else 1.35)   # (straight: down past the lobe, its locks in front)
        def side_shell(p):
            q = p - (cc + np.array([0, 0.008, 0.01]))
            zq = np.maximum(q[..., 2], 0.0)
            k = np.sqrt((q[..., 0] / sx) ** 2 + (q[..., 1] / sy) ** 2 + (zq / sz) ** 2)
            outer = (k - 1.0) * min(sx, sy)
            sh = np.abs(outer + 0.007) - 0.007
            sh = np.where(q[..., 2] < 0, sh, np.minimum(sh, outer))
            # (its lower edge sloping down towards the back, into the sheet, so no notch of skin is left between
            # them at the jaw: owner's check, 30 Dec 2026)
            sh = S.smax(sh, z_side - 0.5 * np.maximum(p[..., 1] - cc[1], 0.0) - p[..., 2], 0.01)
            Y = (p[..., 1] - cc[1]) / rr[1]
            Z = (p[..., 2] - cc[2]) / rr[2]
            face = np.maximum(Y + 0.35, Z - 0.48) * rr[1]                     # (the face open; bangs separate)
            return S.smax(sh, -face, 0.008)
        # (straight: its loose locks in front take the tendrils' place; beside them a tendril left slivers of skin at the
        # cheek, 30 Dec 2026)
        locks = [] if style == "straight" else [(tendril(sd), 0.0055, 0.0025) for sd in (1, -1)]
        # (from below the ear, where it comes out of the side, forward over the shoulder: begun behind the ear it
        # left a pocket of skin under the side at the jaw; 30 Dec 2026)
        flat_locks = [[q for q in front_lock(sd, 0.03, 0.026, hug_locks=True) if q[2] < cc[2] + rr[2] * (ear_d["bottom"] - 0.25)]
                      for sd in (1, -1)] if style == "straight" and not os.environ.get("NOFLAT") else []
        if style == "half_up":
            knot = P(0.0, 0.96, 0.42)
            locks += [([P(sd * 0.86, -0.45, 0.62), P(sd * 0.98, 0.1, 0.62), P(sd * 0.7, 0.78, 0.5), knot], 0.016, 0.012)
                      for sd in (1, -1)]
    if style == "straight_framed":
        # the back: one sheet draped from the head onto the neck, shoulders and back (owner, 26 Dec 2026: "the
        # hair would start where the back left off"), its inside on the body with no gap
        # (the framed style much fuller at the back, owner 27 Dec 2026: "10x the volume", growing from the crown)
        framed_ = style == "straight_framed"
        curt = curtain(rr[0] * (0.92 if framed_ else 0.85), cc[2] + rr[2] * 0.35, -0.62, -0.42,
                       th_top=0.012, th_mid=0.065 if framed_ else 0.035)
        locks = [(front_lock(sd), 0.02, 0.011) for sd in (1, -1)]
        locks += [(tendril(sd), 0.007, 0.003) for sd in (1, -1)]
        if style != "straight_framed":
            locks += [(swept(sd, k, cc[2] - 0.09), 0.02, 0.014) for sd in (1, -1) for k in (0, 1)]   # into the sheet
    if style in ("straight", "long", "half_up"):
        def fn(p):
            d = cap(p)
            # the bangs end above the brow on the far side, leaving the temples clear (owner, 26 Dec 2026)
            d = S.smin(d, fringe(p, 1.0, reach=0.55, low=0.5, r=(0.018, 0.009)), 0.01)
            d = S.smin(d, side_shell(p), 0.012)
            # (the side and the sheet joined broadly, with no crease where the side ends at the jaw for the skin to
            # show through: owner's check, 30 Dec 2026)
            d = S.smin(d, curt(p), 0.036)
            for pts in flat_locks:                # (the loose hair in front, from behind the ear over the shoulder)
                d = S.smin(d, ribbon(p, pts, 0.026, 0.02, 0.006, pool=cc[2] - 0.215), 0.016)
            for pts, r0, r1 in locks:             # (the tendrils joined into the sides: no skin between them)
                d = S.smin(d, lock(p, pts, r0, r1), (0.03 if style in ("straight", "half_up") else 0.02) if r0 < 0.01 else 0.012)
            if style == "half_up":                    # the gathered knot behind the crown
                d = S.smin(d, S.ellipsoid(p, knot, np.array([0.03, 0.022, 0.026])), 0.01)
            return d
        parts.append(sdf_object("hair", fn, cc - np.array([rr[0] + 0.14, rr[1] + 0.14, 0.7]), hi + np.array([0.04, 0.12, 0]), 0.004, col))
    elif style == "straight_framed":
        def fn(p):
            d = cap(p)
            # curtain bangs (owner, 26 Dec 2026): long enough to tuck behind the ears; from a centre part they cross
            # just above the ear-side tip of each brow, tuck behind the top of the ear, and their ends flip out below
            # and behind the ear lobe
            for sd in (1, -1):
                for k in range(3):
                    o = k * 0.05
                    pts = [P(sd * (0.08 + o), -0.62 + o, 0.98 - o * 0.3), P(sd * (0.45 + o), -1.05 + o * 0.5, 0.62 - o * 0.4),
                           P(sd * (0.8 + o * 0.3), -0.86 + o, 0.36 + o * 0.2), P(sd * 1.0, ear_d["back"] + 0.02 + o, ear_d["top"] + 0.02),
                           P(sd * 1.02, ear_d["back"] + 0.18 + o, ear_d["bottom"] - 0.12), P(sd * 1.18, ear_d["back"] + 0.38 + o, ear_d["bottom"] - 0.2)]
                    d = S.smin(d, lock(p, pts, 0.022, 0.007), 0.012)
            d = S.smin(d, curt(p), 0.012)
            for pts, r0, r1 in locks:         # the lock to the collarbone and the tendril to the jaw
                d = S.smin(d, lock(p, pts, r0, r1), 0.01)
            return d
        parts.append(sdf_object("hair", fn, cc - np.array([rr[0] + 0.16, rr[1] + 0.14, 0.7]), hi + np.array([0.04, 0.12, 0]), 0.004, col))
    elif style == "braid":
        def fn(p):
            d = cap(p)
            d = S.smin(d, fringe(p, -1.0, reach=0.7, low=0.5), 0.01)
            return d
        parts.append(sdf_object("hair", fn, lo, hi, 0.004, col))
        # a side braid (owner, 26 Dec 2026): the hair gathered from the back of the head round to below the left
        # ear, unbroken from the scalp, then plaited and hanging as gravity lays it: straight down against the
        # neck to the shoulder, over it and down the front, lying on the body
        root = P(0.86, ear_d["back"] + 0.3, ear_d["bottom"] - 0.12)
        gather = []
        for k in range(5):
            x = -0.7 + k * 0.35
            gather.append([on_skull(x, 0.45, 0.06), on_skull((x + 0.86) * 0.5, 0.05, 0.08), root])
        # (and one down the back of the ear on its side, so no tip of the ear shows between the hair and the
        # gathered locks from behind: 30 Dec 2026, Alice Well)
        gather.append([P(0.9, ear_d["back"] + 0.1, ear_d["top"] + 0.05), P(0.92, ear_d["back"] + 0.16, ear_d["bottom"] + 0.1), root])
        behind = fall(root[0], root[1], root[2], cc[2] + rr[2] * (ear_d["bottom"] - 0.6), +1, 0.022)
        e = behind[-1]
        path = behind + fall(e[0], e[1], e[2], cc[2] - 0.44, -1, 0.022)[1:]
        # even plaits along it: the path resampled every 2.2 cm
        seg = np.array(path)
        L_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(seg, axis=0), axis=1))])
        sp = np.arange(0, L_[-1], 0.022)
        bpath = [np.array([np.interp(v, L_, seg[:, j]) for j in range(3)]) for v in sp]
        def bfn(p):
            d = np.full(p.shape[:-1], 1.0)
            for g in gather:
                d = S.smin(d, lock(p, g, 0.02, 0.022), 0.012)
            nb = len(bpath)
            for i in range(nb):
                t = i / max(nb - 1, 1)
                q = bpath[i] + np.array([0.007 * (1 if i % 2 else -1), 0, 0])
                d = S.smin(d, S.ellipsoid(p, q, np.array([0.024 - 0.008 * t, 0.02 - 0.006 * t, 0.017])), 0.005)
            tail = bpath[-1]
            d = S.smin(d, S.cone(p, tail, tail + np.array([0, -0.004, -0.045]), 0.012, 0.004), 0.006)   # the end below the tie
            return d
        parts.append(sdf_object("braid", bfn, cc + np.array([-0.1, -0.3, -0.62]), cc + np.array([0.2, 0.2, 0.12]), 0.003, col))
    elif style in ("curly", "curly_short"):
        rng = np.random.default_rng(4)
        big = style == "curly"
        pts = []
        for i in range(150 if big else 100):
            az = rng.uniform(-math.pi, math.pi)
            el = rng.uniform(-0.55 if big else 0.05, 1.45)
            # the face clear; the curls come down to the hairline, the bangs up off the brows (owner, 29 Dec 2026:
            # the eyebrows show)
            if abs(az) < 0.95 and el < 0.62:
                continue
            # hair stops under and just behind the ear (owner, 26 Dec 2026: curls ran under the chin): in front
            # of the ear no lower than the ear's top, at the ear no lower than just under it
            if abs(az) < 1.45 and el < 0.05:
                continue
            if abs(az) < 1.9 and el < -0.22:
                continue
            if not big:
                continue                              # (short curls: placed on the scalp itself, below)
            pts.append(np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)]))
        # short curls (owner, 29 Dec 2026): all the way down to the hairline wherever the hair grows, in front of
        # the ears, at the sides, the back and the front, touching and overlapping, their round edges breaking up
        # the hairline's straightness (not stopping at a hat's line)
        skin_q = []
        if not big:
            cand = bv_head[(bv_head[:, 2] > cc[2] - rr[2] * 1.0) & (np.abs(bv_head[:, 0] - cc[0]) < rr[0] * 1.3)]
            zin = zone(cand) < 0.003
            Yc = (cand[:, 1] - cc[1]) / rr[1]
            Zc = (cand[:, 2] - cc[2]) / rr[2]
            Xc = (cand[:, 0] - cc[0]) / rr[0]
            hl = (cc[2] + rr[2] * (0.25 + 0.04 * Xc ** 2))                  # the front hairline (cap's)
            front_ok = ~((Yc < -0.3) & (cand[:, 2] < hl - 0.004))
            # none on the ear or its lobe; behind the ear, down to the hairline there, curls too (owner, 29 Dec 2026)
            on_ear = (np.abs(Xc) > 0.6) & (Yc > ear_d["front"] - 0.06) & (Yc < ear_d["back"] + 0.04) & (Zc < ear_d["top"] + 0.02)
            behind = (np.abs(Xc) > 0.45) & (Yc > ear_d["back"] + 0.04) & (Yc < ear_d["back"] + 0.5) & \
                     (Zc > ear_d["bottom"] - 0.12) & (Zc < ear_d["top"] + 0.15)
            cand = cand[(zin | behind) & front_ok & ~on_ear]
            rng2 = np.random.default_rng(11)
            order = rng2.permutation(len(cand))
            taken = []
            for i in order:
                q_ = cand[i]
                if all(np.sum((q_ - t_) ** 2) > 0.018 ** 2 for t_ in taken[-400:]):
                    taken.append(q_)
            # each curl sits on the cap's own surface (owner, 29 Dec 2026: they merged, and the back was smooth
            # where the cap bridges the nape and stands well off the scalp), standing half out of it
            T_ = np.array(taken)
            N_ = T_ - cc
            N_ = N_ / np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-6)
            out_ = np.zeros(len(T_))
            for st_ in np.arange(0.0, 0.05, 0.001):
                inside = cap(T_ + N_ * st_[None] if np.ndim(st_) else T_ + N_ * st_, 0.004) < 0
                out_ = np.where(inside, st_, out_)
            for q_, n_, o_ in zip(T_, N_, out_):
                skin_q.append(q_ + n_ * (o_ + 0.003))
        hang = []
        if big:
            # the underside: no flat shelf round the back (owner, 26 Dec 2026: "a hard flat plane on the underside")
            # but curls hanging lower toward the middle of the back, in an uneven edge, drawn down and in by
            # gravity onto the neck and the top of the back, resting on them (fall)
            for i in range(40):
                az = math.pi + rng.uniform(-0.85, 0.85)
                drop = 0.05 + 0.07 * (1 - abs(az - math.pi) / 0.85) + rng.uniform(0, 0.03)
                x = math.sin(az) * rr[0] * 0.85
                y = cc[1] - math.cos(az) * rr[1] * 0.75
                z = cc[2] - rr[2] * 0.6
                path = fall(cc[0] + x, y, z, z - drop, +1, 0.022, gap=0.002)
                hang.append((path[0], path[-1]))
            # the nape filled behind them (owner, 29 Dec 2026: the collar showed through his curls at the back): one
            # mass from the back of the head down onto the neck, lying on it, under the hanging curls
            nape = fall(cc[0], cc[1] + rr[1] * 0.7, cc[2] - rr[2] * 0.45, cc[2] - rr[2] * 0.6 - 0.09, +1, 0.03, gap=0.002)
        def fn(p):
            d = cap(p, 0.004)
            for u in pts:
                q = cc + np.array([u[0] * (rr[0] + 0.014), u[1] * (rr[1] + 0.014), u[2] * (rr[2] + 0.014)])
                q = q + np.array([0, 0, -0.06 if big and u[2] < 0 else 0.0])
                d = S.smin(d, S.sphere(p, q, 0.027 if big else 0.018), 0.004)
            for q in skin_q:                      # (each curl its own round bump, barely blended into the next)
                d = S.smin(d, S.sphere(p, q, 0.0115), 0.0012)
            if big:
                d = S.smin(d, lock(p, nape, 0.05, 0.036), 0.035)
                # (and one round mass across the nape joining them to the curls above, no gap between)
                d = S.smin(d, S.ellipsoid(p, cc + np.array([0.0, rr[1] * 0.78, -rr[2] * 0.72]), np.array([0.075, 0.045, 0.07])), 0.02)
            for top_, q in hang:              # each one joined up to the head, the curls merging (no gaps)
                d = S.smin(d, lock(p, [top_, q], 0.026, 0.028), 0.016)
                d = S.smin(d, S.sphere(p, q, 0.03), 0.016)
            if not big:                           # (short curls round past the zone's edge: no clean cut)
                Yp = (p[..., 1] - cc[1]) / rr[1]
                Zp = (p[..., 2] - cc[2]) / rr[2]
                Xp = (p[..., 0] - cc[0]) / rr[0]
                bh = (np.abs(Xp) > 0.45) & (Yp > ear_d["back"] + 0.02) & (Yp < ear_d["back"] + 0.55) & \
                     (Zp > ear_d["bottom"] - 0.18) & (Zp < ear_d["top"] + 0.2)
                return S.smax(d, np.where(bh, -1.0, zone(p) - 0.012), 0.006)
            return S.smax(d, zone(p) - 0.12 * (p[..., 1] > cc[1] + rr[1] * 0.3), 0.008)
        ext = np.array([0.09, 0.12, 0.26 if big else 0.07])
        parts.append(sdf_object("hair", fn, cc - rr - ext, cc + rr + 0.07, 0.0035, col, rough=0.6))
    elif style == "bun":
        scarf = (f.outfit.get("hat") or {}).get("kind") == "headscarf"
        at = np.array([0, rr[1] * 0.15, rr[2] + 0.045]) if scarf else np.array([0, rr[1] * 0.6, rr[2] * 0.95])
        # one bun for everyone (owner, 30 Dec 2026): the man's, its knot three times the size, with its bangs
        man = not scarf
        kr = 0.069 if man else 0.048          # (owner, 27 Dec 2026: three times the size, its base as before)
        def fn(p):
            d = cap(p, 0.005)
            if man:
                # bangs all the way across, their lowest point above the brows, a little higher in the middle than
                # at the temples (owner, 27 Dec 2026)
                X = (p[..., 0] - cc[0]) / rr[0]
                Y = (p[..., 1] - cc[1]) / rr[1]
                Z = (p[..., 2] - cc[2]) / rr[2]
                line = 0.42 - 0.125 * np.clip(X, -1.0, 1.0) ** 2
                front = Y < -0.25
                d = np.where(front, S.smax(d, line - Z, 0.006), d)
                ds, _ = skull.query(p.reshape(-1, 3), distance_upper_bound=0.05)
                ds = np.minimum(ds, 0.05).reshape(p.shape[:-1])
                bang = np.maximum.reduce([ds - 0.009, (cc[2] + rr[2] * line) - p[..., 2],
                                          p[..., 1] - (cc[1] - rr[1] * 0.2), np.abs(X) - 0.95])
                d = S.smin(d, bang, 0.008)
            # a defined knot (owner, 27 Dec 2026): it tightens again at the band where it meets the head, and its
            # twists show, instead of melting into the hair
            out_ = at / np.linalg.norm(at)
            c_ = cc + at + out_ * (kr - 0.048)
            band_ = cc + at - out_ * 0.045
            q = p - c_
            tw = 0.004 * np.sin(np.arctan2(q[..., 0], q[..., 1]) * 5.0 + q[..., 2] * 60.0)
            knot = S.sphere(p, c_, kr) + tw
            stalk = S.cone(p, band_ - out_ * 0.02, band_ + out_ * 0.012, 0.03, 0.017)
            d = S.smin(d, stalk, 0.008)
            d = S.smin(d, knot, 0.005)
            # (no loose locks down the face: they made a strip from mid-ear curling under the jaw, owner 26 Dec 2026)
            # (nor any in front of the ear below its middle: 30 Dec 2026, a scrap of it lay in front of Bess
            # Friend's ear lobe, in the corner the zone's round cut round the ear leaves)
            Xc = (p[..., 0] - cc[0]) / rr[0]
            Yc = (p[..., 1] - cc[1]) / rr[1]
            Zc = (p[..., 2] - cc[2]) / rr[2]
            corner = np.maximum.reduce([(Yc - (ear_d["front"] + ear_d["back"]) / 2) * rr[1],
                                        (Zc - (ear_d["top"] + ear_d["bottom"]) / 2) * rr[2], (0.6 - np.abs(Xc)) * rr[0]])
            return S.smax(d, -corner, 0.004)
        parts.append(sdf_object("hair", fn, cc - rr - np.array([0.07, 0.07, 0.12]), hi + np.array([0, 0.1, 0.14]), 0.004, col))
    elif style == "bob":
        # a bob (owner, 28 Dec 2026, from two photos): straight from the crown to just above the shoulders, cut
        # level all round, its ends turning a little in; straight bangs across the brow. The short hair new people
        # wear until their town's clothes are approved: clear of a collar lying on the torso. Its sides fall close
        # outside the ears, within their shadow, never through them; the face stays open.
        ear_x = float(np.abs(_hb[(_hb[:, 2] > cc[2] + rr[2] * (ear_d["bottom"] - 0.05)) & (_hb[:, 2] < cc[2] + rr[2] * (ear_d["top"] + 0.05))
                                 & (np.abs(_hb[:, 1] - cc[1]) < rr[1] * 0.6)][:, 0] - cc[0]).max()) if len(_hb) else rr[0] * 1.15
        sx = max(rr[0] + 0.022, ear_x + 0.012)        # (out past the ears)
        sy = rr[1] + 0.026
        sz = rr[2] + 0.02
        z_end = cc[2] - rr[2] * 1.2                   # (about the jaw's level: clear of a collar, above the shoulders)
        TH = 0.016
        def fn(p):
            d = cap(p)
            q = p - (cc + np.array([0, 0.006, 0.012]))
            # its outside: the head's round above the eyes, then straight down (no taper), the ends turning in
            zq = np.maximum(q[..., 2], 0.0)
            below = np.clip(-q[..., 2], 0.0, None)
            tuck = np.clip((z_end + 0.06 - p[..., 2]) / 0.06, 0.0, 1.0) ** 2 * 0.018
            k = np.sqrt((q[..., 0] / (sx - tuck)) ** 2 + (q[..., 1] / (sy - tuck)) ** 2 + (zq / sz) ** 2)
            outer = (k - 1.0) * min(sx, sy)
            shell = np.abs(outer + TH / 2) - TH / 2
            shell = np.where(below > 0, shell, np.minimum(shell, outer))      # (above the eyes, solid over the cap)
            shell = S.smax(shell, z_end - p[..., 2], 0.006)                    # cut level, its edge rounded
            # the face open: in front of the cheekbones, below the bangs
            Y = (p[..., 1] - cc[1]) / rr[1]
            Z = (p[..., 2] - cc[2]) / rr[2]
            face = np.maximum(Y + 0.32, Z - 0.42) * rr[1]                      # (bangs down to just above the brows)
            shell = S.smax(shell, -face, 0.008)
            return S.smin(d, shell, 0.01)
        parts.append(sdf_object("hair", fn, cc - np.array([sx + 0.03, sy + 0.03, rr[2] * 1.7]), cc + np.array([sx + 0.03, sy + 0.04, sz + 0.05]), 0.004, col))
    elif style == "pixie":
        # a pixie (owner, 26 Dec 2026): from the crown, with a side part; locks lying on the head in every
        # direction from it (no cap with a ledge round it); the top full and flat back to the crown, then a sharp
        # turn down the back, which lies close to the skull to just below the nape hairline; an uneven hairline
        # of rippling locks at the forehead and sides
        def on_head(az, el, out=0.12):
            return cc + np.array([math.sin(az) * math.cos(el) * rr[0], -math.cos(az) * math.cos(el) * rr[1],
                                  math.sin(el) * rr[2]]) * (1.0 + out)
        crown = (math.pi, 1.15)
        part = 0.42                           # the part: a little to the figure's left of the middle
        locks_ = []
        for k in range(7):                    # the long side, swept from the part across the forehead
            e0 = 1.25 - k * 0.06
            end = (part - 0.35 - k * 0.2, 0.36 + 0.07 * (k % 2) + 0.02 * (k % 3))
            locks_.append(([on_head(part - 0.05, e0, 0.16), on_head((part + end[0]) / 2, (e0 + end[1]) / 2 + 0.1, 0.2),
                            on_head(end[0], end[1], 0.1)], 0.017, 0.004))
        for k in range(3):                    # the short side, from the part down to above the ear
            locks_.append(([on_head(part + 0.08, 1.2 - k * 0.12, 0.14), on_head(part + 0.5 + k * 0.25, 0.75 - k * 0.1, 0.16),
                            on_head(part + 0.75 + k * 0.3, 0.42 + 0.05 * (k % 2), 0.08)], 0.015, 0.004))
        for k in range(3):                    # the far side, down to above the other ear
            locks_.append(([on_head(-0.9 - k * 0.3, 1.1 - k * 0.08, 0.14), on_head(-1.2 - k * 0.3, 0.7, 0.14),
                            on_head(-1.45 - k * 0.25, 0.38 + 0.06 * (k % 2), 0.08)], 0.015, 0.004))
        # the back itself: one layer lying close on the whole back of the skull from the crown down, its edge
        # rippling just below the nape hairline (separate locks there read as cords)
        back_pts = bv_head[(bv_head[:, 1] > cc[1] - rr[1] * 0.2) & (bv_head[:, 2] > cc[2] - rr[2] * 1.1)
                           & (bv_head[:, 2] < cc[2] + rr[2] * 0.9)]
        back_tree = cKDTree(back_pts)
        def fn(p):
            dist, _ = skull.query(p.reshape(-1, 3), distance_upper_bound=0.06)
            dist = np.minimum(dist, 0.06).reshape(p.shape[:-1])
            Y = (p[..., 1] - cc[1]) / rr[1]
            Z = (p[..., 2] - cc[2]) / rr[2]
            X = (p[..., 0] - cc[0]) / rr[0]
            # full on top, back to the crown, then dropping quickly down the back (the profile was too round)
            top = np.clip((Z - 0.4) / 0.35, 0.0, 1.0) * np.clip((0.42 - Y) / 0.22, 0.0, 1.0)
            d = dist - (0.006 + 0.012 * top)
            d = d + 0.003 * np.exp(-((X - math.sin(part) * 1.1) / 0.08) ** 2) * (Y < 0.3) * (Z > 0.6)     # the part
            below = (cc[2] + rr[2] * (0.3 + 0.04 * X ** 2)) - p[..., 2]
            front = (cc[1] - rr[1] * 0.30) - p[..., 1]
            d = S.smax(d, np.minimum(front, below), 0.006)
            d = S.smax(d, zone(p), 0.008)
            for pts, r0, r1 in locks_:          # blended well together: one head of hair, not separate cords
                d = S.smin(d, lock(p, pts, r0, r1), 0.014)
            db, _ = back_tree.query(p.reshape(-1, 3), distance_upper_bound=0.05)
            db = np.minimum(db, 0.05).reshape(p.shape[:-1])
            edge = cc[2] + rr[2] * (-0.72 + 0.06 * np.sin(X * 9.0) + 0.04 * np.sin(X * 23.0) + 0.12 * np.abs(X))
            layer = np.maximum(db - 0.009, edge - p[..., 2])
            d = S.smin(d, S.smax(layer, zone(p), 0.012), 0.01)
            # (the ear: kept clear by the zone's smooth ellipse; a box cut left a notch above and behind it)
            return d
        parts.append(sdf_object("hair", fn, lo, hi + np.array([0, 0, 0.06]), 0.0035, col))
    elif style == "spiked":
        rng = np.random.default_rng(7 if style == "pixie" else 9)
        tufts = []
        if style == "pixie":                  # chunky locks swept forward and to one side
            for k in range(6):
                x = -0.7 + k * 0.28
                tufts.append([P(x * 0.6, 0.2, 1.0), P(x * 0.8 + 0.15, -0.6, 0.85), P(x + 0.35, -1.02, 0.45 + 0.05 * (k % 2))])
            for sd in (1, -1):
                tufts.append([P(sd * 0.8, 0.0, 0.8), P(sd * 1.08, -0.3, 0.45), P(sd * 1.0, -0.45, 0.25)])
            # the back: rooted all down the back of the scalp (lying along it from the crown, not springing from one
            # line high on the head), its rippling edge ending just below the hairline at the nape (owner, 26 Dec 2026)
            back = []
            for k in range(7):
                x = -0.8 + k * (1.6 / 6)
                end = -0.62 - 0.06 * (k % 2) + 0.1 * abs(x)
                back.append([on_skull(x * 0.4, 0.92, 0.12), on_skull(x * 0.75, 0.55, 0.16), on_skull(x * 0.85, 0.05, 0.17),
                             on_skull(x * 0.8, -0.35, 0.16), on_skull(x * 0.72, end, 0.1)])
        else:
            # spikes all round the head, their tips touching one sphere round it (owner, 29 Dec 2026: the top ones
            # stood taller than the sides; none from above the ear to the jaw, or at the back): rooted wherever the
            # hair grows, down the back to the nape and in front of the ear down to the jaw, each pointing straight
            # out from the sphere's middle, a little differently placed and sized
            cs = cc + np.array([0.0, 0.006, 0.02])
            Rs = float(rr.max()) + 0.05
            n_ = 185                              # (a little sparser for the broader bases, owner 29 Dec 2026)
            for k in range(n_):
                zz = 1.0 - 2.0 * (k + 0.5) / n_
                az = k * 2.399963 + rng.uniform(-0.12, 0.12)
                rh = math.sqrt(max(0.0, 1.0 - zz * zz))
                dvec = np.array([rh * math.cos(az), rh * math.sin(az), zz])
                base = cs + dvec * (rr * 0.97)
                X_, Y_, Z_ = (base - cc) / rr
                # where the hair grows (the zone), and the sideburn in front of the ear on down to the jaw
                inz = float(zone(base[None])[0]) < 0.004
                burn = (abs(X_) > 0.7 and ear_d["front"] - 0.3 < Y_ < ear_d["front"] + 0.05 and -0.85 < Z_ < ear_d["top"] + 0.1)
                # (the front down to the hairline too: owner, 29 Dec 2026, a flat patch showed on the forehead)
                if not (inz or burn) or (Y_ < -0.55 and Z_ < 0.3):
                    continue
                tip = cs + dvec * (Rs + rng.uniform(-0.004, 0.004))
                tufts.append([base, tip])
        if style != "pixie":
            back = []
        def fn(p):
            d = cap(p, 0.006)
            if style == "spiked":                 # (their roots joined, so no scalp shows between them at the sideburns)
                for t in tufts:
                    d = S.smin(d, S.sphere(p, t[0], 0.019), 0.008)
            for t in tufts:                       # (spikes a little broader, their tips a little rounder)
                d = S.smin(d, lock(p, t, 0.021 if style == "spiked" else 0.03, 0.0055 if style == "spiked" else 0.01),
                           0.006 if style == "spiked" else 0.01)
            if style != "spiked":                 # (spikes stand out past the zone's edge, as hair does)
                d = S.smax(d, zone(p), 0.008)
            for t in back:                    # (hanging hair: past the zone's edge at the nape, as hair does)
                d = S.smin(d, lock(p, t, 0.03, 0.012), 0.012)
            return d
        if style == "spiked":                 # (room for the sphere the tips reach)
            lo_s, hi_s = cs - (Rs + 0.02), cs + (Rs + 0.02)
        else:
            lo_s, hi_s = lo, hi + np.array([0, 0, 0.08])
        parts.append(sdf_object("hair", fn, lo_s, hi_s, 0.0035, col))
    elif style == "ponytail":
        def fn(p):
            d = cap(p, 0.009, taper=True)
            # a low ponytail: tied at the base of the skull, above the hairline and near it (owner, 26 Dec 2026:
            # "the shape of a low ponytail and placement of a high ponytail"), hanging down the back of the neck
            # five times as full (owner, 26 Dec 2026: the cross-section, so 2.2x the radius), and it leaves the skull
            # at 30 degrees, not square to it, so it falls close to the neck
            tie = cc + np.array([0, rr[1] * 0.93, -rr[2] * 0.32])
            dn = np.array([0, math.sin(math.radians(30)), -math.cos(math.radians(30))])
            # then gravity: it hangs down onto the neck and lies on the back (owner, 26 Dec 2026)
            start = tie + dn * 0.045
            pts = [tie] + drape(start[0] - cc[0], start[1] - cc[1], start[2] - cc[2], -0.42, +1, 0.046, 0.02, steps=16)
            # thickest partway down, where it has spread as it falls, not at the tie; tapering with flicks along
            # the way (owner, 26 Dec 2026)
            n = len(pts)
            ts_ = [i / (n - 1) for i in range(n)]
            radii = [0.024 + 0.026 * math.sin(t_ / 0.35 * math.pi / 2) if t_ < 0.35 else 0.05 - 0.038 * (t_ - 0.35) / 0.65
                     for t_ in ts_]
            d = S.smin(d, lock_r(p, pts, radii), 0.02)
            # (no flicks: too small and pointed, owner 27 Dec 2026)
            d = S.smin(d, S.sphere(p, tie + np.array([0, 0.01, 0]), 0.03), 0.012)      # gathered at the tie
            return d
        parts.append(sdf_object("hair", fn, cc - np.array([rr[0] + 0.08, rr[1] + 0.09, 0.5]), hi + np.array([0, 0.16, 0.02]), 0.004, col))
    for o in parts:
        zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]
        if zs and min(zs) < cc[2] - 0.14 and style in ("straight", "straight_framed", "long", "braid", "half_up"):   # (a ponytail hangs from the head)
            # hair that reaches the neck and back moves with them, not only with the head (the figure turns its
            # shoulders a little as it stands, and long hair went into the back, owner 26 Dec 2026): the head
            # carries it down to the neck, the upper spine below the shoulders, blended between
            mw = o.matrix_world.copy()
            o.parent = arm
            o.parent_type = "OBJECT"
            o.matrix_world = mw
            # it moves with the body by sharing its skin's weights (owner, 27 Dec 2026: "the answer is not space
            # from the body but moving with the body"): each point takes the bone weights of the body's surface
            # nearest it, blended over the few nearest, so hair lying on the back or chest moves exactly with them
            from scipy.spatial import cKDTree as _KD2
            bw = body.matrix_world
            bpos = np.array([tuple(bw @ v.co) for v in body.data.vertices])
            gnames = [g.name for g in body.vertex_groups]
            W = np.zeros((len(bpos), len(gnames)), np.float32)
            for v in body.data.vertices:
                for g in v.groups:
                    W[v.index, g.group] = g.weight
            tree2 = _KD2(bpos)
            hp = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
            dd, ii = tree2.query(hp, k=6)
            wts = 1.0 / np.maximum(dd, 0.003)
            hw = (W[ii] * wts[..., None]).sum(1) / wts.sum(1)[:, None]
            # the head carries all that is level with it (hair over the ears is not carried by the jaw or neck)
            head_i = gnames.index("Head") if "Head" in gnames else -1
            hz = hp[:, 2]
            if head_i >= 0:
                up = np.clip((hz - (cc[2] - 0.09)) / 0.04, 0.0, 1.0)[:, None]
                onehot = np.zeros_like(hw)
                onehot[:, head_i] = 1.0
                hw = hw * (1 - up) + onehot * up
            hw = hw / np.maximum(hw.sum(1, keepdims=True), 1e-6)
            groups = {}
            for gi in np.where(hw.max(0) > 0.01)[0]:
                groups[gi] = o.vertex_groups.new(name=gnames[gi])
            for vi in range(len(hp)):
                for gi, vg in groups.items():
                    if hw[vi, gi] > 0.01:
                        vg.add([vi], float(hw[vi, gi]), "REPLACE")
            mod = o.modifiers.new("Armature", "ARMATURE")
            mod.object = arm
            continue
        o.parent = arm
        o.parent_type = "BONE"
        o.parent_bone = "Head"
        o.matrix_parent_inverse = (arm.matrix_world @ arm.pose.bones["Head"].matrix @ Matrix.Translation((0, arm.pose.bones["Head"].length, 0))).inverted()
    return parts


def beard(f, body, L, arm):
    import head_sdf as S
    if not f.beard:
        return []
    name, _, style = f.beard.partition(":")
    col = C.HAIR.get(name, name)
    c, r = head_fit(body, L)
    cc, rr = np.array(c), np.array(r)
    bv = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
    def H(q):                          # head units: X across, Y back (+), Z up from the eyes
        return (q[..., 0] - cc[0]) / rr[0], (q[..., 1] - cc[1]) / rr[1], (q[..., 2] - cc[2]) / rr[2]
    top_z = L["nose"] - 0.016
    bv = surface_samples(body, bv, lambda m: (m[:, 2] > L["chin"] - 0.08) & (m[:, 2] < L["eye_z"] + 0.02) & (np.abs(m[:, 0]) < rr[0] * 1.2))
    X, Y, Z = H(bv)
    # where a beard grows: one rounded outline seen from the side (owner, 26 Dec 2026), in head units (Y back,
    # Z up from the eyes): the moustache line in front; the upper line rising to the ear side of the cheekbones;
    # a sideburn curving up the front of the ear, thinnest at the ear's top front edge, where it meets the hair;
    # rounded under the ear lobe (the lobe sits above it) and behind the corner of the jaw; and a neckline that
    # rises in one continuous line from under the chin to there. Never over the ear, never round the neck.
    ear = ear_box(body, cc, rr)
    ef, eb, et, ebot = ear["front"] - 0.04, ear["back"] + 0.06, ear["top"], ear["bottom"]
    Zt = (top_z - cc[2]) / rr[2]
    Zc = (L["chin"] - cc[2]) / rr[2]
    mid = (ef + eb) / 2
    # (the sideburn narrows partway up, then flares wide again toward the crown where it meets the hair: owner,
    # 26 Dec 2026, it was "very pointy")
    zp = (Zt + 0.24 + et) / 2
    outline = np.array([(-1.7, Zt), (ef - 0.35, Zt + 0.05), (ef - 0.2, Zt + 0.24), (ef - 0.1, zp),
                        (ef - 0.28, et + 0.02), (ef - 0.02, et + 0.02), (ef - 0.02, ebot + 0.02), (ef + 0.1, ebot - 0.1),
                        (mid + 0.02, ebot - 0.26), (mid - 0.06, ebot - 0.52), (-0.45, Zc - 0.34), (-1.7, Zc - 0.3)])
    for _ in range(3):                 # rounded: no square corners anywhere on the outline
        nxt = np.roll(outline, -1, axis=0)
        outline = np.stack([0.75 * outline + 0.25 * nxt, 0.25 * outline + 0.75 * nxt], 1).reshape(-1, 2)
    seg_a, seg_b = outline, np.roll(outline, -1, axis=0)
    scale = np.array([rr[1], rr[2]])
    def side_sdf(y, z):
        """Distance (metres, negative inside) from the side-view outline."""
        q = np.stack([y, z], -1)
        d2 = np.full(q.shape[:-1], np.inf)
        inside = np.zeros(q.shape[:-1], bool)
        for A_, B_ in zip(seg_a, seg_b):
            e = (B_ - A_) * scale
            w = (q - A_) * scale
            h = np.clip((w @ e) / max(e @ e, 1e-12), 0.0, 1.0)
            d2 = np.minimum(d2, ((w - h[..., None] * e) ** 2).sum(-1))
            c1 = q[..., 1] >= A_[1]
            c2 = q[..., 1] < B_[1]
            c3 = (e[0] * w[..., 1] - e[1] * w[..., 0]) > 0
            flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
            inside ^= flip
        return np.where(inside, -1.0, 1.0) * np.sqrt(d2)
    face = bv[(side_sdf(Y, Z) < 0.004) & (np.abs(X) < 1.05)]
    thick = 0.010 if style == "short" else 0.018
    near_nose = bv[(np.abs(bv[:, 2] - L["nose"]) < 0.01) & (np.abs(bv[:, 0]) < 0.01)]
    tip_y = near_nose[:, 1].min() if len(near_nose) else L["eye_y"] - 0.03
    near_chin = bv[(np.abs(bv[:, 2] - L["chin"]) < 0.012) & (np.abs(bv[:, 0]) < 0.012)]
    chin_y = near_chin[:, 1].min() if len(near_chin) else tip_y + 0.03
    chin = np.array([0.0, chin_y, L["chin"]])
    from scipy.spatial import cKDTree
    tree = cKDTree(face)
    # the ear: the beard stays clear of it, the lobe always over the beard (owner, 26 Dec 2026)
    bv0 = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
    eX = np.abs(bv0[:, 0] - cc[0]) / rr[0]
    eY = (bv0[:, 1] - cc[1]) / rr[1]
    eZ = (bv0[:, 2] - cc[2]) / rr[2]
    ear_tree = cKDTree(bv0[(eX > 0.85) & (np.abs(eY) < 0.6) & (eZ > -0.6) & (eZ < 0.5)])
    def fn(p):
        d, _ = tree.query(p.reshape(-1, 3))
        x, y, z = H(p)
        sd = side_sdf(y, z)
        # thin at every edge of the outline (the moustache line, the cheek line, the sideburn's top), full
        # inside; the same depth all along the jawline, chin to corner; a beard sits forward
        feather = np.clip(-sd / 0.018, 0.3, 1.0) ** 0.8
        fwd = np.clip((ef - y) / 0.7, 0.0, 1.0)
        jawline = np.maximum(np.clip((L["chin"] + 0.03 - p[..., 2]) / 0.03, 0.0, 1.0),
                             np.clip(((ebot - 0.1) - z) / 0.1, 0.0, 1.0) * np.clip((np.abs(x) - 0.45) / 0.15, 0.0, 1.0))
        depth = np.maximum(0.6 + 0.4 * fwd, jawline)
        d = d.reshape(p.shape[:-1]) - np.maximum(thick * feather * depth, 0.0055)
        # gravity under the chin: a short beard stays on the jaw (it ran over the sweater); a full one hangs
        # down and forward, and may lie over the chest
        if style == "short":
            hang = S.ellipsoid(p, chin + np.array([0, 0.012, 0.003]), np.array([0.05, 0.018, 0.015]))
        else:
            hang = S.smin(S.ellipsoid(p, chin + np.array([0, 0.02, -0.012]), np.array([0.066, 0.034, 0.034])),
                          S.ellipsoid(p, chin + np.array([0, 0.012, -0.038]), np.array([0.05, 0.028, 0.032])), 0.02)
        d = S.smin(d, hang, 0.022)
        d = S.smax(d, sd, 0.01)                                    # inside the outline, its edges rounded
        de, _ = ear_tree.query(p.reshape(-1, 3), distance_upper_bound=0.03)
        d = S.smax(d, 0.006 - np.minimum(de, 0.03).reshape(p.shape[:-1]), 0.004)
        mouth = S.ellipsoid(p, np.array([0.0, L["eye_y"] - 0.03, L["mouth"] - 0.002]), np.array([0.024, 0.05, 0.006]))
        d = S.smax(d, -mouth, 0.003)
        must = S.ellipsoid(p, np.array([0.0, tip_y + 0.024, L["nose"] - 0.022]), np.array([0.03, 0.010, 0.007]))
        return S.smin(d, must, 0.006)
    def lock(p, pts, r0, r1, k=0.008):
        d = np.full(p.shape[:-1], 1.0)
        n = len(pts) - 1
        for i in range(n):
            d = S.smin(d, S.cone(p, pts[i], pts[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n), k)
        return d
    lo = face.min(0) - 0.05
    hi = face.max(0) + 0.05
    lo[2] -= 0.04 if style == "short" else 0.08
    o = sdf_object("beard", fn, lo, hi, 0.003, col, rough=0.7, sheen=False)
    to_bone(o, arm, "Head")
    return [o]


def hat(f, body, L, arm):
    h = f.outfit.get("hat")
    if not h:
        return []
    c, r = head_fit(body, L)
    obs = []
    def prim(op, name, col, **kw):
        op(**kw)
        o = bpy.context.object
        o.name = name
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*linear(col), 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
        o.data.materials.append(m)
        bpy.ops.object.shade_smooth()
        obs.append(o)
        return o
    if h["kind"] == "captain":
        top = c.z + r.z
        crown = prim(bpy.ops.mesh.primitive_cylinder_add, "cap_crown", h["colour"], radius=1, depth=1, vertices=40, location=(c.x, c.y, top - 0.02))
        crown.scale = (r.x * 1.18, r.y * 1.15, 0.05)
        band = prim(bpy.ops.mesh.primitive_cylinder_add, "cap_band", "#151a26", radius=1, depth=1, vertices=40, location=(c.x, c.y, top - 0.06))
        band.scale = (r.x * 1.05, r.y * 1.03, 0.03)
        visor = prim(bpy.ops.mesh.primitive_cylinder_add, "cap_visor", "#111111", radius=1, depth=1, vertices=40, location=(c.x, c.y - r.y * 0.9, top - 0.075))
        visor.scale = (r.x * 0.75, r.y * 0.45, 0.006)
        visor.rotation_euler = (math.radians(-12), 0, 0)
        badge = prim(bpy.ops.mesh.primitive_uv_sphere_add, "cap_badge", "#d4b24c", radius=0.011, location=(c.x, c.y - r.y * 1.06, top - 0.055))
    elif h["kind"] == "headscarf":
        # as drawn: a kerchief over the hair, its front edge back from the hairline so the fringe shows, low at
        # the nape, the bun up through the top; cream polka dots (vertex colours, so the game has them)
        import head_sdf as S
        cc, rr = np.array(c), np.array(r)
        def fn(p):
            # a rounded box over the crown: flat on top and straight at the sides, so with the jaw the head
            # reads as a pentagon (owner, 17 Dec 2026)
            bc = cc + np.array([0, 0.006, rr[2] * 0.45])
            bh = np.array([rr[0] + 0.026, rr[1] + 0.03, rr[2] * 0.62])
            rnd = 0.035
            q = np.abs(p - bc) - bh + rnd
            d = np.sqrt((np.maximum(q, 0.0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0.0) - rnd
            d = S.smin(d, S.ellipsoid(p, cc + np.array([0, 0.004, 0.016]), rr + np.array([0.022, 0.026, 0.024])), 0.01)
            edge = (cc[2] + rr[2] * (0.25 - 0.38 * (p[..., 1] - cc[1]) / rr[1])) - p[..., 2]   # > 0 below the edge
            d = S.smax(d, edge, 0.004)
            # the knot at the nape, its two ends hanging
            kn = cc + np.array([0, rr[1] + 0.02, -rr[2] * 0.05])
            d = S.smin(d, S.sphere(p, kn, 0.022), 0.008)
            for sd in (1, -1):
                d = S.smin(d, S.cone(p, kn, kn + np.array([sd * 0.03, 0.02, -0.08]), 0.014, 0.006), 0.006)
            return d
        o = sdf_object("headscarf", fn, cc - rr - np.array([0.07, 0.07, 0.14]), cc + rr + 0.07, 0.0035, h["colour"], rough=0.75, sheen=False)
        me = o.data
        attr = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
        base, dot = np.array(linear(h["colour"])), np.array(linear(h.get("dots", "#f2e6cf")))
        g = (1 + 5 ** 0.5) / 2
        dirs = []
        for i in range(46):                                  # dots spread evenly over the sphere
            zz = 1 - 2 * (i + 0.5) / 46
            rad = (1 - zz * zz) ** 0.5
            dirs.append((rad * math.cos(2 * math.pi * i / g), rad * math.sin(2 * math.pi * i / g), zz))
        dirs = np.array(dirs)
        for poly in me.polygons:
            for li in poly.loop_indices:
                q = (np.array(me.vertices[me.loops[li].vertex_index].co) - cc) / rr
                q /= max(np.linalg.norm(q), 1e-9)
                on = (dirs @ q).max() > 0.9935
                attr.data[li].color = (*(dot if on else base), 1.0)
        nt = me.materials[0].node_tree
        vc = nt.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        nt.links.new(vc.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
        obs.append(o)
    for o in obs:
        to_bone(o, arm, "Head")
    return obs


def lapels(body, arm, zf, colour):
    """A pea coat's wide lapels: a folded-back wedge each side of the opening, from the collar to the chest."""
    import bmesh
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    out = []
    zs = zf(C.Y["neck"] + 0.05)
    zc = zf(C.Y["chest"])
    def front_y(x, z):
        near = [p.y for p in bv if abs(p.x - x) < 0.02 and abs(p.z - z) < 0.02]
        return (min(near) if near else -0.1) - 0.034
    for s in (1, -1):
        pts = [(s * 0.055, zs), (s * 0.16, zs - 0.06), (s * 0.13, zc), (s * 0.06, zc - 0.03)]
        bm = bmesh.new()
        vs = [bm.verts.new((x, front_y(x, z), z)) for x, z in pts]
        bm.faces.new(vs if s > 0 else vs[::-1])
        me = bpy.data.meshes.new("lapel")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("lapel", me)
        bpy.context.scene.collection.objects.link(ob)
        ob.modifiers.new("thick", "SOLIDIFY").thickness = 0.008
        m = bpy.data.materials.new("lapel")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*linear(C.shade(C.rgb(colour), 1.15)), 1)
        me.materials.append(m)
        to_bone(ob, arm, "spine_03")
        out.append(ob)
    return out


def boots(body, arm, o, top_z):
    """Boots of their own shape: a shaft round the lower leg, a rounded foot with a raised toe, a sole."""
    import head_sdf as S
    col = o.get("boots", "#4a3426")
    pb = arm.pose.bones
    out = []
    bv = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
    for s in ("l", "r"):
        foot = arm.matrix_world @ pb["foot_" + s].head
        ball = arm.matrix_world @ pb["ball_" + s].head
        toe = arm.matrix_world @ pb["ball_" + s].tail
        # the foot's own length from the body: its back (heel) and front (toes) at the ground
        fv = bv[(bv[:, 2] < 0.1) & (np.abs(bv[:, 0] - foot.x) < 0.09)]
        heel = Vector((foot.x, fv[:, 1].max() - 0.035, 0.05))
        tip = Vector((foot.x + (toe.x - foot.x) * 0.5, fv[:, 1].min() + 0.02, 0.045))
        top = Vector((foot.x, foot.y + 0.005, top_z))
        near = bv[(np.abs(bv[:, 2] - top_z) < 0.02) & (np.abs(bv[:, 0] - foot.x) < 0.1)]
        r_top = (near[:, 0].max() - near[:, 0].min()) / 2 + 0.014 if len(near) else 0.06
        # two rigid pieces, so they follow the leg exactly: the shaft on the calf, the foot on the foot
        def shaft(p, foot=foot, top=top, r_top=r_top):
            return S.cone(p, np.array(top), np.array(foot) + np.array([0, 0.0, 0.01]), r_top, 0.05)
        def shoe(p, foot=foot, heel=heel, tip=tip):
            d = S.cone(p, np.array(heel), np.array(tip), 0.052, 0.048)
            d = S.smin(d, S.sphere(p, np.array(foot) + np.array([0, 0.0, 0.0]), 0.055), 0.03)
            return S.smax(d, -p[..., 2], 0.002)                 # flat on the ground
        lo = np.array([foot.x - 0.12, min(tip.y, heel.y) - 0.08, -0.01])
        hi = np.array([foot.x + 0.12, max(tip.y, heel.y) + 0.08, top_z + 0.02])
        for part, fn, bone, rough in (("boot_shaft_" + s, shaft, "calf_" + s, 0.5), ("boot_" + s, shoe, "foot_" + s, 0.5)):
            b = sdf_object(part, fn, lo, hi, 0.004, col, rough=rough, sheen=False)
            if part.startswith("boot_" + s):
                sole = bpy.data.materials.new("sole")
                sole.use_nodes = True
                sole.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*linear("#2a1f19"), 1)
                b.data.materials.append(sole)
                for poly in b.data.polygons:
                    if poly.center.z < 0.022:
                        poly.material_index = 1
            to_bone(b, arm, bone)
            out.append(b)
    return out


def dress(f, arm, body, L):
    """The design's clothes on the model (only what the main cast wears so far)."""
    o = f.outfit
    bv = [body.matrix_world @ v.co for v in body.data.vertices]
    top = L["top"]
    zf = lambda y: top - y / C.Y["sole"] * top              # design heights to the model's
    canvas, to_px = figure_canvas(f, L, body)
    out = []
    trunk = ("spine", "pelvis", "clavicle", "upperarm", "lowerarm", "neck")
    no_hands = lambda p: True
    t = o.get("top") or {}
    if t:
        kind = t.get("kind")
        hem = zf(C.Y["waist"] + 0.1) if kind == "kuspuk" else zf(C.Y["hip"] + 0.05)
        neck_top = L["chin"] - (0.0 if t.get("turtleneck") else 0.06)
        wrist = lambda w, p: sum(x for k, x in w.items() if k.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))) < (0.3 if kind == "kuspuk" else 0.8)
        # the hips' sides are weighted to the thighs: a sweater covers them down to its hem (they were holes)
        keep = lambda w, p: (has(*trunk)(w, p) or (kind != "kuspuk" and p.z > hem - 0.07 and has("thigh")(w, p))) \
            and wrist(w, p) and (p.z < neck_top or w.get("neck_01", 0) < 0.2)
        sh = shell(body, "top", keep, 0.012, t["colour"], zmin=hem, flat_hem=None if kind == "kuspuk" else hem)
        if kind != "kuspuk":
            cuffs(sh, arm)
            for v in sh.data.vertices:                     # the hem eased out a little over the hips
                z = (sh.matrix_world @ v.co).z
                if z < hem + 0.1:
                    v.co += v.normal * 0.008 * (1.0 - (z - hem) / 0.1)
            # the hem moves with the hips only: thigh weight there pulled it into teeth as the legs moved
            pel = sh.vertex_groups.get("pelvis") or sh.vertex_groups.new(name="pelvis")
            for v in sh.data.vertices:
                if (sh.matrix_world @ v.co).z > hem + 0.12:
                    continue
                moved = 0.0
                for g in v.groups:
                    if sh.vertex_groups[g.group].name.startswith("thigh"):
                        moved += g.weight
                        g.weight = 0.0
                if moved > 0:
                    pel.add([v.index], moved, "ADD")
        project_design(sh, f, canvas, to_px, t["colour"], back=True, xmax=0.27, name=f.name + "_top",
                       zclamp=None if kind == "kuspuk" else hem + 0.08,
                       rib=None if kind != "sweater" else (hem, hem + 0.07))
        out.append(sh)
        if kind == "kuspuk":
            hem_z = zf(C.Y["crotch"] + 0.55)
            sk = tube("kuspuk_skirt", body, hem + 0.02, hem_z, 0.22, t["colour"], ease=0.034, arm=arm)   # room over the trousers when moving
            trim = trim_band(sk, hem_z, 0.075, t.get("trim", "#d8c39a"), t.get("rickrack", "#f2f0e8"), t["colour"])
            out.append(sk)
            if trim:
                out.append(trim)
    leg = ("thigh", "calf")
    # the male body weights the crotch partly to the lower spine: include it, or the trousers open in a T
    tr = shell(body, "trousers", lambda w, p: has(*leg, "pelvis", "spine_01")(w, p) and sum(x for k, x in w.items() if k.startswith(("foot", "ball"))) < 0.3,
               0.008, o.get("trousers", "#333333"), zmax=zf(C.Y["waist"]))   # up under the top: no gap
    if t and t.get("kind") != "kuspuk":
        # under the sweater the trousers sit close, so their uneven waist never shows through the hem
        hz = zf(C.Y["hip"] + 0.05)
        for v in tr.data.vertices:
            if (tr.matrix_world @ v.co).z > hz - 0.02:
                v.co -= v.normal * 0.0075
    out.append(tr)
    out += boots(body, arm, o, zf(C.Y["ankle"] - o.get("boot_height", 0.35)))
    for ex in o.get("over", []):
        if ex["kind"] == "apron":
            top_z = zf(C.Y["chest"] - 0.05) if ex.get("bib") else zf(C.Y["waist"])
            low = zf(C.Y["knee"] - (0.15 if ex.get("bib") else 0.75))
            if ex.get("bib"):
                bib = shell(body, "apron_bib", lambda w, p: p.y < -0.02 and abs(p.x) < 0.1, 0.03, ex["colour"], zmin=zf(C.Y["waist"]), zmax=top_z)
                out.append(bib)
            out.append(tube("apron", body, zf(C.Y["waist"]), low, 0.2, ex["colour"], ease=0.075, arm=arm, front=1.25))   # over the legs, the top layer
        if ex["kind"] == "peacoat":
            keep = lambda w, p: has(*trunk)(w, p) and sum(x for k, x in w.items() if k.startswith(("hand", "thumb", "index", "middle", "ring", "pinky"))) < 0.3 and w.get("neck_01", 0) < 0.3
            coat = shell(body, "peacoat", keep, 0.026, ex["colour"], zmin=zf(C.Y["hip"]),
                         cut=lambda p: p.y < 0 and abs(p.x) < 0.055 and p.z < zf(C.Y["armpit"]))
            project_design(coat, f, canvas, to_px, ex["colour"], back=False, xmax=0.3, name=f.name + "_coat")
            out.append(coat)
            out.append(tube("peacoat_skirt", body, zf(C.Y["waist"]), zf(C.Y["crotch"] + 0.45), 0.16, ex["colour"], ease=0.05, gap=0.22, arm=arm))
    return out


def export(f, arm, path, tex=1024):
    """The person for the game: the armature and everything on it, in the rest pose, textures at tex."""
    for img in bpy.data.images:
        if img.size[0] > tex and not img.name.startswith("bake_"):
            img.scale(tex, tex)
    for o in list(bpy.data.objects):
        if o.name.startswith("Eyebrows"):
            bpy.data.objects.remove(o)                       # painted on instead
    keep = {arm}
    changed = True
    while changed:
        changed = False
        for o in bpy.data.objects:
            if o.parent in keep and o not in keep:
                keep.add(o)
                changed = True
    for o in bpy.data.objects:
        o.select_set(o in keep)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_animations=False,
                              export_skins=True, export_image_format="JPEG", export_jpeg_quality=88)


def build(f, build_name=None, export_to=None):
    arm, body, eyes, brows = load(f.sex)
    meshes = [body, eyes, brows]
    stylize(arm, meshes, build_name or f.build)
    soften(body, arm)
    bigger_eyes(body, eyes, brows)
    open_lids(body, eyes)
    L = landmarks(body, eyes)
    maps = bake_maps(body)
    img = paint_skin(body, f, L, maps)
    skin_material(body, img)
    eye_material(eyes, f)
    brows.hide_render = True                   # the design's brows are painted on
    dress(f, arm, body, L)
    hair(f, body, L, arm)
    beard(f, body, L, arm)
    hat(f, body, L, arm)
    if export_to:
        export(f, arm, export_to)
    display_pose(arm, build_name or f.build)
    return arm, body, eyes, L


def main():
    os.makedirs(OUT, exist_ok=True)
    cast = {c.name: c for c in C.cast_figures()}
    who = [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("--")] if "--" in sys.argv else ["Bess Friend", "Lee Starbeard"]
    for n in who:
        f = cast[n]
        glb = os.path.join(OUT, n.lower().replace(" ", "_") + ".glb") if "--export" in sys.argv else None
        arm, body, eyes, L = build(f, export_to=glb)
        flattering_light(L)
        tag = n.replace(" ", "_")
        render(L, os.path.join(OUT, tag + "_face.png"), full=False)
        render(L, os.path.join(OUT, tag + "_full.png"), full=True)
        print("built", n, L)


if __name__ == "__main__":
    main()
