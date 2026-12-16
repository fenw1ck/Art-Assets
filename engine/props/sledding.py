"""Props for the Crystal dogsledding game (owner, 15 Dec 2026), built from measurements in Blender and
exported as glTF for Godot.

  sled.glb    a basket sled: runners (plastic shoes, grooved rubber foot pads) turning up at the front
              into the brushbow, stanchions, a slatted bed with side rails (the basket), a sled bag,
              the handlebar bow; the brake, a rubber drag mat with thick grooves and studs, hinged
              between the runners (`sled_brake`); the ice teeth, the emergency claw brake with two
              long sharp teeth (`ice_teeth`); and the snow hook on its line from the handlebar. Every
              frame piece meets the next (owner: lines stopped in mid-air).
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

    def blob(self, centre, radii, material, u=10, v=6):
        """An ellipsoid (a mitten, a cuff)."""
        mi = self.m(material)
        r = bmesh.ops.create_uvsphere(self.bm, u_segments=u, v_segments=v, radius=1.0)
        vs = r["verts"]
        for vv in vs:
            vv.co = Vector(centre) + Vector((vv.co.x * radii[0], vv.co.y * radii[1], vv.co.z * radii[2]))
        for f in {f for vv in vs for f in vv.link_faces}:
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
    shoe = mat("runner_plastic", srgb("#5fbf3a"), 0.35)      # the bright plastic shoe under each runner
    steel = mat("steel", srgb("#8d9399"), 0.35, 0.9)
    bag = mat("sled_bag", srgb("#2f5d8a"), 0.85)
    rope = mat("rope", srgb("#d8c27a"), 0.9)
    rubber = mat("rubber", srgb("#222224"), 0.95)
    B = Builder("sled")
    half = 0.27                                      # runners 0.54 m apart
    hb_y, bed_z = -0.95, 0.25
    tip = 1.0
    for sx in (-1, 1):
        x = sx * half
        # runner: tail at the back (foot pad), flat under the bed, curving up at the front to the bow
        pts = [(x, -1.55, 0.03), (x, -1.0, 0.03), (x, 0.0, 0.03), (x, 0.55, 0.03), (x, 0.78, 0.07),
               (x, 0.92, 0.16), (x, tip, 0.28), (x, tip + 0.02, 0.38)]
        B.tube(pts, 0.018, ash, sides=6)
        B.box((x, -0.25, 0.006), (0.05, 2.62, 0.012), shoe)
        # grooved rubber foot pad on the runner tail: a strip with raised ribs across it
        B.box((x, -1.28, 0.052), (0.1, 0.5, 0.008), rubber)
        for k in range(12):
            B.box((x, -1.51 + k * 0.042, 0.06), (0.1, 0.016, 0.008), rubber)
        for y in (-0.62, -0.1, 0.38):                                  # stanchions, runner to bed bar
            B.tube([(x, y, 0.03), (x, y, bed_z)], 0.014, wood, sides=5)
        # side rail: from the handlebar upright, along the basket, down into the runner's front curve
        B.tube([(x, hb_y, 0.5), (x, -0.6, 0.42), (x, 0.45, 0.42), (x, 0.8, 0.3), (x, 0.92, 0.17)], 0.012, wood, sides=5)
    # brushbow: a hoop out from one runner tip round the front to the other tip (ends on the tips)
    bow = [(math.sin(a) * half, tip + 0.02 + math.cos(a) * 0.17, 0.38) for a in
           [-math.pi / 2 + math.pi * k / 12 for k in range(13)]]
    B.tube(bow, 0.016, ash, sides=6)
    for y in (-0.62, -0.1, 0.38):                                      # bed cross-bars, runner to runner
        B.tube([(-half, y, bed_z), (half, y, bed_z)], 0.016, wood, sides=5)
    for k in range(6):                                                 # slats on the bars
        B.box((-half + k * half * 2 / 5, -0.12, bed_z + 0.022), (0.06, 1.25, 0.012), ash)
    B.box((0, -0.1, bed_z + 0.19), (half * 1.9, 1.05, 0.32), bag)
    B.box((0, -0.1, bed_z + 0.36), (half * 1.7, 0.95, 0.04), bag)
    # handlebar: uprights from the runners straight up the back of the bed, bent into a bow at hip height
    hb = [(-half, hb_y, 0.03), (-half, hb_y, 0.5), (-half, hb_y - 0.06, 0.85)] + \
         [(-math.cos(a) * half, hb_y - 0.08 - math.sin(a) * 0.05, 0.95) for a in [math.pi * k / 8 for k in range(9)]] + \
         [(half, hb_y - 0.06, 0.85), (half, hb_y, 0.5), (half, hb_y, 0.03)]
    B.tube(hb, 0.016, ash, sides=6)
    B.tube([(-half, hb_y, bed_z), (half, hb_y, bed_z)], 0.016, wood, sides=5)     # rear cross-bar (the brake's hinge)
    # the giant outer mittens (owner, 15 Dec 2026): they stay on the handlebar, cuffs open toward the
    # musher, who slips in wearing thin inner gloves
    mitt = mat("outer_mittens", srgb("#b8262b"), 0.9)
    fur_cuff = mat("mitten_cuff", srgb("#cdb38a"), 1.0)
    for sx in (-1, 1):
        g = Vector((sx * half * 0.78, hb_y - 0.12, 0.95))
        B.blob(g + Vector((0, 0.02, 0.0)), (0.075, 0.13, 0.085), mitt)
        B.blob(g + Vector((sx * -0.05, 0.03, 0.03)), (0.035, 0.05, 0.035), mitt)       # the thumb
        B.blob(g + Vector((0, -0.11, 0.0)), (0.09, 0.035, 0.095), fur_cuff)
    # gangline bridle: a rope from the front bed bar to the brushbow's front, where the main line clips on
    B.tube([(-0.1, 0.38, bed_z), (0, tip + 0.19, 0.38), (0.1, 0.38, bed_z)], 0.008, rope, sides=4, cap=False)
    # the snow hook's line, tied to the handlebar
    B.tube([(half * 0.85, hb_y - 0.07, 0.9), (half * 0.88, hb_y - 0.1, 0.745)], 0.005, rope, sides=4)
    body = B.finish()
    # the brake (owner's photo): a rubber drag mat like a hunk of tyre, hinged at its front on the rear
    # cross-bar, thick grooves across it and rows of spiked bolts (the ice teeth); stepped on to slow
    K = Builder("sled_brake")
    L, W = 0.62, 0.34
    K.box((0, -L / 2, 0), (W, L, 0.03), rubber)
    for k in range(9):                                                 # thick grooves: raised tread bars
        K.box((0, -0.04 - k * (L - 0.08) / 8, 0.02), (W, 0.03, 0.012), rubber)
    for k in range(5):                                                 # rows of spiked bolts
        for j in range(4):
            c = Vector((-W / 2 + 0.05 + j * (W - 0.1) / 3, -0.08 - k * 0.12, 0.0))
            K.box(c + Vector((0, 0, 0.03)), (0.026, 0.026, 0.018), steel)
            K.tube([c + Vector((0, 0, -0.012)), c + Vector((0, 0, -0.04))], 0.008, steel, sides=4, r_end=0.001)
    K.box((0, 0, 0.0), (W, 0.04, 0.05), steel)                           # the hinge plate
    brake = K.finish()
    brake.location = (0, hb_y, 0.07)                                     # trails behind the hinge between the runners
    brake.rotation_euler = (math.radians(4), 0, 0)
    # the ice teeth (owner's photo, 15 Dec 2026): the "I said STOP" brake. A black steel arch over the
    # drag mat, with grip bumps along its top where the foot goes; its two legs pivot on brackets bolted
    # to the runners, and below the pivots each leg ends in a long sharp claw ("vampire teeth") that
    # digs in just inside its runner, either side of the mat, gouging two lines in the trail. Origin on
    # the pivot line, so the game can stamp it down. (The snow hook is the parking brake.)
    black = mat("brake_black", srgb("#141414"), 0.55, 0.4)
    T = Builder("ice_teeth")
    xl = half - 0.03
    arch = [Vector((-xl, 0.0, 0.0)), Vector((-xl, -0.05, 0.1))] + \
           [Vector((-math.cos(a_) * xl, -0.1 - math.sin(a_) * 0.04, 0.12 + math.sin(a_) * 0.1)) for a_ in [math.pi * k / 10 for k in range(1, 10)]] + \
           [Vector((xl, -0.05, 0.1)), Vector((xl, 0.0, 0.0))]
    T.tube(arch, 0.012, black, sides=5)
    for k in range(9):                                                   # grip bumps along the top of the arch
        a_ = math.pi * (k + 0.5) / 9
        T.box((-math.cos(a_) * xl * 0.8, -0.1 - math.sin(a_) * 0.04, 0.12 + math.sin(a_) * 0.1 + 0.012), (0.018, 0.02, 0.01), steel)
    for sx in (-1, 1):
        x = sx * xl
        T.box((sx * (xl + 0.012), 0.0, 0.0), (0.006, 0.07, 0.05), steel)  # bracket on the runner, with its pivot bolt
        T.tube([(x + sx * 0.02, 0, 0), (x - sx * 0.01, 0, 0)], 0.007, steel, sides=5)
        T.tube([(x, 0.0, 0.0), (x, 0.02, -0.06), (x, 0.0, -0.13), (x, -0.04, -0.19)], 0.011, black, sides=5, r_end=0.0015)   # the claw
    teeth = T.finish()
    teeth.location = (0, hb_y + 0.02, 0.17)                              # pivots on the runners just behind the bed
    teeth.rotation_euler = (math.radians(-40), 0, 0)                     # claws held up off the snow

    # the snow hook (owner's photo, 15 Dec 2026): the parking brake. Two flat black steel arms with long
    # slots, joined near the claws by a curved bar, each ending in a big curved claw; the far ends
    # meet at an eye where the line ties on. Hung by its line on the handlebar, claws down.
    black = mat("snow_hook_black", srgb("#141414"), 0.6, 0.4)
    H = Builder("snow_hook")
    for sx in (-1, 1):
        # arm: from the eye at the top down to the claw end, spreading apart
        top, low = Vector((sx * 0.012, 0, 0)), Vector((sx * 0.06, 0.0, -0.34))
        for side in (-1, 1):                                            # two rails make the slotted arm
            off = Vector((0, side * 0.006, 0))
            H.tube([top + off * 0.3, top + (low - top) * 0.15 + off, top + (low - top) * 0.85 + off, low + off * 0.3],
                   0.004, black, sides=4)
        # the claw: curving out and back up from the bottom of the arm
        c0 = low
        claw = [c0, c0 + Vector((sx * 0.01, 0.03, -0.035)), c0 + Vector((sx * 0.012, 0.075, -0.045)),
                c0 + Vector((sx * 0.01, 0.115, -0.02)), c0 + Vector((sx * 0.008, 0.13, 0.025))]
        H.tube(claw, 0.009, black, sides=5, r_end=0.0015)
    bar = [Vector((math.sin(a) * 0.055, -math.cos(a) * 0.03, -0.3)) for a in
           [-math.pi / 2 + math.pi * k / 8 for k in range(9)]]               # the curved bar joining the arms
    H.tube(bar, 0.007, black, sides=5)
    H.tube([(-0.016, 0, 0.004), (0.016, 0, 0.004)], 0.005, steel, sides=5)  # the eye pin
    hook = H.finish()
    hook.location = (half * 0.88, hb_y - 0.1, 0.72 + 0.02)
    return [body, brake, teeth, hook]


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


def half_hook_x(objs):
    return objs[3].location.x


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
        preview([("hook", [s[3]], [((half_hook_x(s) + 0.75, -0.6, 0.62), (half_hook_x(s), -1.05, 0.56), 50)]),
             ("sled", s, [((2.6, 1.2, 1.2), (0, -0.2, 0.35), 40), ((1.4, -3.2, 2.2), (0, -0.1, 0.3), 35),
                              ((0.0, 3.0, 1.4), (0, 0, 0.4), 40), ((0.9, -2.3, 0.35), (0, -0.85, 0.08), 45)]),
                 ("trees", sp + bi, [((30, -22, 5), (30, 0, 3.0), 30), ((20, -14, 3.5), (20, 0, 3), 30),
                                     ((40, -14, 3.5), (40, 0, 3.4), 30)])],
                os.path.join(OUT, "props.png"))
    print(os.path.join(OUT, "props.png"))


if __name__ == "__main__":
    main()
