"""Props for the Crystal dogsledding game (owner, 15 Dec 2026), built from measurements in Blender and
exported as glTF for Godot.

  sled.glb    a basket sled: two runners turning up at the front into the brushbow (the bumper),
              stanchions, a slatted bed with side rails (the basket), a sled bag, the handlebar bow at
              the back, the brake (a hinged bar between the runners with two steel claws, the ice
              teeth, that dig in when stepped on; its own object, origin at the hinge, so the game can
              swing it down), and the snow hook (ice hook) hanging from the handlebar on its line.
  spruce.glb  three arctic black spruce: tall and narrow, short drooping tiers of branches, a clumped
              top, snow lying on the upper side of each tier.
  birch.glb   three winter birch: white trunks with black marks, bare purple-brown twigs fanning up.

Blender +Y is forward (glTF -Z, Godot's forward), Z is up, metres; the sled's origin is on the snow
between the runner tails' foot boards, the trees' at the foot of the trunk.

    python3.11 engine/props/sledding.py        (writes engine/out/props/*.glb and a preview sheet)
"""
import math, os, random, sys
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out", "props")


def mat(name, rgb, rough=0.7, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*rgb, 1)
    return m


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


class Builder:
    """Collects geometry into one bmesh with a material index per piece."""
    def __init__(self, name):
        self.name, self.bm, self.mats = name, bmesh.new(), []

    def m(self, material):
        if material not in self.mats:
            self.mats.append(material)
        return self.mats.index(material)

    def tube(self, pts, r, material, sides=6, r_end=None, cap=True):
        """A tube along a polyline (radius r, tapering to r_end)."""
        mi = self.m(material)
        pts = [Vector(p) for p in pts]
        rings = []
        n = len(pts)
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
            up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
            a = d.cross(up).normalized()
            b = d.cross(a).normalized()
            rr = r if r_end is None else r + (r_end - r) * i / (n - 1)
            rings.append([self.bm.verts.new(p + (a * math.cos(t) + b * math.sin(t)) * rr)
                          for t in (2 * math.pi * k / sides for k in range(sides))])
        for A, B in zip(rings, rings[1:]):
            for k in range(sides):
                f = self.bm.faces.new((A[k], A[(k + 1) % sides], B[(k + 1) % sides], B[k]))
                f.material_index = mi
        if cap:
            for R in (rings[0], rings[-1][::-1]):
                f = self.bm.faces.new(R[::-1])
                f.material_index = mi

    def box(self, centre, size, material, rot=None):
        mi = self.m(material)
        c, s = Vector(centre), Vector(size) / 2
        M = rot or Matrix.Identity(3)
        vs = [self.bm.verts.new(c + M @ Vector((x * s.x, y * s.y, z * s.z)))
              for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            f = self.bm.faces.new([vs[i] for i in q])
            f.material_index = mi

    def cone(self, base, h, r, material, sides=8, droop=0.0, z_twist=0.0, jitter=0.0, rnd=None):
        """A cone (a spruce tier); droop lowers the rim's midpoints so the branches hang."""
        mi = self.m(material)
        base = Vector(base)
        tip = self.bm.verts.new(base + Vector((0, 0, h)))
        rim = []
        for k in range(sides * 2):
            t = z_twist + math.pi * k / sides
            rr = r * (1.0 if k % 2 == 0 else 0.72) * (1 + (rnd.uniform(-jitter, jitter) if rnd else 0))
            dz = -droop if k % 2 == 0 else 0
            rim.append(self.bm.verts.new(base + Vector((math.cos(t) * rr, math.sin(t) * rr, dz))))
        for k in range(len(rim)):
            f = self.bm.faces.new((tip, rim[k], rim[(k + 1) % len(rim)]))
            f.material_index = mi
        f = self.bm.faces.new(rim[::-1])
        f.material_index = mi

    def finish(self, smooth=False):
        me = bpy.data.meshes.new(self.name)
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        self.bm.to_mesh(me)
        self.bm.free()
        for m_ in self.mats:
            me.materials.append(m_)
        for p in me.polygons:
            p.use_smooth = smooth
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def sled():
    wood = mat("sled_wood", srgb("#9a6a3a"), 0.6)
    ash = mat("sled_ash", srgb("#c9a26b"), 0.6)
    plastic = mat("runner_plastic", srgb("#1c1c1e"), 0.35)
    steel = mat("steel", srgb("#8d9399"), 0.35, 0.9)
    bag = mat("sled_bag", srgb("#2f5d8a"), 0.85)
    rope = mat("rope", srgb("#d8c27a"), 0.9)
    pad = mat("foot_pad", srgb("#2b2b2b"), 0.95)
    B = Builder("sled")
    half = 0.27                                      # runners 0.54 m apart
    for sx in (-1, 1):
        x = sx * half
        # runner: tail at the back (foot board), flat under the bed, curving up at the front
        pts = [(x, -1.55, 0.03), (x, -1.0, 0.03), (x, 0.0, 0.03), (x, 0.55, 0.03), (x, 0.78, 0.07),
               (x, 0.92, 0.16), (x, 1.0, 0.28), (x, 1.02, 0.38)]
        B.tube(pts, 0.018, ash, sides=6)
        B.box((x, -0.25, 0.008), (0.05, 2.7, 0.014), plastic)          # the plastic shoe under the runner
        B.box((x, -1.28, 0.055), (0.11, 0.5, 0.012), pad)               # foot board (where the musher stands)
        for y in (-0.62, -0.1, 0.38):                                  # stanchions up to the bed
            B.tube([(x, y, 0.03), (x * 1.04, y, 0.24)], 0.014, wood, sides=5)
        B.tube([(x * 1.06, -0.75, 0.42), (x * 1.06, 0.45, 0.42), (x * 0.95, 0.85, 0.3)], 0.012, wood, sides=5)   # side rail
    # brushbow: the bumper hoop joining the runner tips round the front
    bow = [(-half, 1.02, 0.38)] + [(math.sin(t) * half * 1.05, 1.02 + math.cos(t) * 0.16, 0.36)
                                   for t in [(-math.pi / 2) + math.pi * k / 10 for k in range(11)]] + [(half, 1.02, 0.38)]
    B.tube(bow, 0.016, ash, sides=6)
    # the bed (basket floor) of slats on cross-bars
    for y in (-0.62, -0.1, 0.38):
        B.box((0, y, 0.25), (half * 2.25, 0.035, 0.03), wood)
    for k in range(6):
        B.box((-half + k * half * 2 / 5, -0.12, 0.275), (0.06, 1.25, 0.012), ash)
    # the sled bag, a soft load on the bed
    B.box((0, -0.1, 0.44), (half * 1.9, 1.05, 0.32), bag)
    B.box((0, -0.1, 0.61), (half * 1.7, 0.95, 0.04), bag)
    # handlebar: two uprights from the runners at the back of the bed, bent into a bow at hip height
    hb = [(-half, -0.95, 0.24), (-half * 1.05, -1.02, 0.62), (-half * 1.0, -1.06, 0.92)] + \
         [(-math.cos(t) * half, -1.06 - math.sin(t) * 0.04, 0.95) for t in [math.pi * k / 8 for k in range(1, 8)]] + \
         [(half * 1.0, -1.06, 0.92), (half * 1.05, -1.02, 0.62), (half, -0.95, 0.24)]
    B.tube(hb, 0.016, ash, sides=6)
    for sx in (-1, 1):
        B.tube([(sx * half, -0.95, 0.03), (sx * half, -0.95, 0.24)], 0.016, ash, sides=6)
    # the gangline bridle at the front: a rope loop from the bed's front bar
    B.tube([(-0.12, 0.42, 0.24), (0, 0.85, 0.2), (0.12, 0.42, 0.24)], 0.008, rope, sides=4, cap=False)
    body = B.finish()
    # the brake: a bar hinged on the rear cross-bar, two steel claws (ice teeth) under its back end
    K = Builder("sled_brake")
    K.box((0, -0.45, 0.0), (0.16, 0.9, 0.03), wood)
    K.box((0, -0.88, 0.02), (0.22, 0.12, 0.02), pad)                     # the step plate
    for sx in (-1, 1):
        K.tube([(sx * 0.05, -0.86, -0.0), (sx * 0.05, -0.9, -0.06), (sx * 0.05, -0.95, -0.1)], 0.01, steel, sides=4, r_end=0.002)
    brake = K.finish()
    brake.location = (0, -0.62, 0.17)                                    # hinge under the bed; rests up on its spring
    brake.rotation_euler = (math.radians(-6), 0, 0)
    # the snow hook (ice hook) on its line, hung from the handlebar
    H = Builder("snow_hook")
    H.tube([(0, 0, 0), (0, 0, -0.18)], 0.008, steel, sides=4)
    for sx in (-1, 1):
        H.tube([(0, 0, -0.18), (sx * 0.05, 0.03, -0.22), (sx * 0.07, 0.07, -0.18), (sx * 0.075, 0.1, -0.1)], 0.006, steel, sides=4, r_end=0.002)
    hook = H.finish()
    hook.location = (half * 0.9, -1.07, 0.88)
    return [body, brake, hook]


def spruce(seed, height):
    rnd = random.Random(seed)
    bark = mat("spruce_bark", srgb("#4a3524"), 0.9)
    needles = mat("spruce_needles", srgb("#1f3b33"), 0.85)
    snow = mat("snow", srgb("#f2f4ff"), 0.4)
    B = Builder(f"spruce_{seed}")
    B.tube([(0, 0, 0), (0, 0, height * 0.97)], 0.05 * height / 5, bark, sides=5, r_end=0.01)
    tiers = int(9 + height)
    for i in range(tiers):
        t = i / (tiers - 1)
        z = height * (0.12 + 0.8 * t)
        r = height * 0.16 * (1 - t) ** 0.9 * rnd.uniform(0.75, 1.15) + 0.08
        h = r * 0.7
        tw = rnd.uniform(0, math.pi)
        B.cone((0, 0, z), h, r, needles, sides=5, droop=r * 0.35, z_twist=tw, jitter=0.15, rnd=rnd)
        if rnd.random() < 0.75:                                          # snow on the tier's upper side
            B.cone((0, 0, z + h * 0.28), h * 0.62, r * 0.7, snow, sides=5, droop=r * 0.2, z_twist=tw + 0.2, jitter=0.2, rnd=rnd)
    B.cone((0, 0, height * 0.9), height * 0.13, height * 0.05, needles, sides=4, droop=0.0, jitter=0.2, rnd=rnd)   # clumped top
    B.cone((0, 0, height * 0.95), height * 0.06, height * 0.035, snow, sides=4, rnd=rnd)
    return B.finish()


def birch(seed, height):
    rnd = random.Random(seed)
    white = mat("birch_bark", srgb("#ece8df"), 0.7)
    mark = mat("birch_mark", srgb("#1e1c1c"), 0.8)
    twig = mat("birch_twig", srgb("#4a2f36"), 0.9)
    B = Builder(f"birch_{seed}")
    lean = Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), 0)) * height / 6
    spine = [Vector((0, 0, 0)) + lean * (k / 6) ** 1.5 + Vector((0, 0, height * k / 6)) for k in range(7)]
    r0 = 0.07 * height / 6
    B.tube(spine, r0, white, sides=6, r_end=0.012)
    for k in range(22):                                                  # black marks across the bark
        t = rnd.uniform(0.04, 0.7)
        p = spine[0].lerp(spine[-1], t)
        a = rnd.uniform(0, 2 * math.pi)
        rr = r0 * (1 - t * 0.8) + 0.003
        B.box(p + Vector((math.cos(a) * rr, math.sin(a) * rr, 0)), (0.006, 0.006, 0.006), mark)
        B.box(p + Vector((math.cos(a) * rr, math.sin(a) * rr, 0)), (rr * 1.2, rr * 1.2, rnd.uniform(0.03, 0.07)), mark,
              rot=Matrix.Rotation(a, 3, "Z"))
    for k in range(16):                                                  # bare branches fanning up, twigs at the ends
        t = 0.3 + 0.62 * k / 15
        p = spine[0].lerp(spine[-1], t)
        a = rnd.uniform(0, 2 * math.pi) + k * 2.4
        L = height * rnd.uniform(0.18, 0.3) * (1.1 - t * 0.6)
        d = Vector((math.cos(a), math.sin(a), rnd.uniform(0.9, 1.6))).normalized()
        e = p + d * L
        B.tube([p, p.lerp(e, 0.5) + Vector((0, 0, L * 0.05)), e], 0.018 * height / 6, twig, sides=4, r_end=0.005)
        for j in range(5):
            q = p.lerp(e, 0.45 + 0.13 * j)
            d2 = (d + Vector((rnd.uniform(-0.7, 0.7), rnd.uniform(-0.7, 0.7), rnd.uniform(0.2, 0.8)))).normalized()
            B.tube([q, q + d2 * L * 0.45], 0.007, twig, sides=3, r_end=0.002, cap=False)
    return B.finish()


def export(objs, path):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True)


def preview(groups, path):
    """One sheet: the sled from the side, from behind and above, and the trees."""
    from PIL import Image
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.66, 0.78, 1)
    sc.world = world
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.data.materials.append(mat("ground", srgb("#eef1fa"), 0.5))
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(55), 0, math.radians(35))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cells = []
    for name, objs, views in groups:
        for o in [x for g in groups for x in g[1]]:
            o.hide_render = o not in objs
        for k, (pos, tgt, lens) in enumerate(views):
            cam.location = pos
            cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
            cam.data.lens = lens
            fp = os.path.join(OUT, f"{name}-{k}.png")
            sc.render.resolution_x, sc.render.resolution_y = 400, 320
            sc.render.filepath = fp
            bpy.ops.render.render(write_still=True)
            cells.append(fp)
    sheet = Image.new("RGB", (4 * 400, ((len(cells) + 3) // 4) * 320), "white")
    for i, fp in enumerate(cells):
        sheet.paste(Image.open(fp).convert("RGB"), ((i % 4) * 400, (i // 4) * 320))
    sheet.save(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = sled()
    export(s, os.path.join(OUT, "sled.glb"))
    sp = [spruce(i, h) for i, h in ((1, 5.0), (2, 6.5), (3, 4.0))]
    for i, o in enumerate(sp):
        o.location.x = (i - 1) * 3.0 + 20
    export(sp, os.path.join(OUT, "spruce.glb"))
    bi = [birch(10 + i, h) for i, h in enumerate((6.0, 7.5, 5.0))]
    for i, o in enumerate(bi):
        o.location.x = (i - 1) * 3.0 + 40
    export(bi, os.path.join(OUT, "birch.glb"))
    for o in sp + bi:                               # glbs keep each tree at its own origin
        pass
    if "--no-preview" not in sys.argv:
        preview([("sled", s, [((2.6, 1.2, 1.2), (0, -0.2, 0.35), 40), ((1.4, -3.2, 2.2), (0, -0.1, 0.3), 35),
                              ((0.0, 3.0, 1.4), (0, 0, 0.4), 40), ((2.2, -0.2, 0.25), (0, -0.4, 0.1), 50)]),
                 ("trees", sp + bi, [((30, -22, 5), (30, 0, 3.0), 30), ((20, -14, 3.5), (20, 0, 3), 30),
                                     ((40, -14, 3.5), (40, 0, 3.4), 30)])],
                os.path.join(OUT, "props.png"))
    print(os.path.join(OUT, "props.png"))


if __name__ == "__main__":
    main()
