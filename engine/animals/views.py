"""Review views of a block-out: side, front and back at one true scale (orthographic, with the
schema's withers-height range drawn on), plus the sled camera (above and behind, perspective).

    python3.11 engine/animals/views.py alaskan_husky

Reads engine/out/<id>/blockout.blend; writes views/*.png and sheet.png beside it.
"""
import json, os, sys, math
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PX_PER_M = 600            # every orthographic view shares this scale
CZ = 0.45                 # height of the orthographic cameras' centre (m)


def setup(blend, S=None):
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    for m, col in (("coat", (0.55, 0.55, 0.57, 1)), ("eyes", (0.02, 0.02, 0.02, 1)), ("nose", (0.02, 0.02, 0.02, 1)), ("pads", (0.05, 0.04, 0.04, 1)),
                   ("mouth", (0.25, 0.08, 0.09, 1)), ("tongue", (0.85, 0.42, 0.48, 1)),
                   ("lips", (0.04, 0.035, 0.035, 1)), ("pupil", (0.0, 0.0, 0.0, 1)), ("glint", (1.0, 1.0, 1.0, 1)), ("harness", (0.62, 0.07, 0.07, 1))):
        mat = bpy.data.materials[m]
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = col
        b.inputs["Roughness"].default_value = 0.25 if m in ("eyes", "nose", "pupil") else 0.75
        if m == "glint":
            b.inputs["Emission Color"].default_value = col
            b.inputs["Emission Strength"].default_value = 2.0
    mock = (S or {}).get("mock_coat")      # a canid other than the husky: its own coat on the review views
    if mock:
        import coats
        cm = coats.coat_material(dict(mock, id="mock"), (S["coat"]["colours"]), 1)
        for o in bpy.data.objects:
            for i, sl in enumerate(o.material_slots):
                if sl.material and sl.material.name == "coat":
                    sl.material = cm
    snow = bpy.data.materials.new("snow")
    snow.use_nodes = True
    snow.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.88, 0.92, 1)
    bpy.ops.mesh.primitive_plane_add(size=30)
    bpy.context.object.data.materials.append(snow)
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.62, 0.72, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.5
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    sc.collection.objects.link(sun)
    for o in sc.objects:                     # the plain views show the dog without its harness
        if o.name.endswith(("_harness", "_fur", "_fur_under_harness")):   # the plain shape: smooth, no harness
            o.hide_render = True
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def look(cam, pos, target):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def render(sc, path, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    sid = sys.argv[1]
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", sid + ".json")))
    out = os.path.join(HERE, "..", "out", sid)
    vd = os.path.join(out, "views")
    os.makedirs(vd, exist_ok=True)
    sc, cam = setup(os.path.abspath(os.path.join(out, "blockout.blend")), S)
    k = S["body"]["withers_height"]["base"] / 0.62      # every view scales with the animal (23 Dec 2026)
    global CZ, PX_PER_M
    CZ, PX_PER_M = 0.45 * k, 600 / k
    ortho = [("side", (6, 0.0, CZ), 840, 600), ("front", (0, 6, CZ), 360, 600), ("back", (0, -6, CZ), 360, 600)]
    for name, pos, w, h in ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = max(w, h) / PX_PER_M
        look(cam, pos, (0, 0, CZ))
        render(sc, os.path.join(vd, name + ".png"), w, h)
    # the sled camera: above and behind, looking down the course (proposed numbers)
    cam.data.type = "PERSP"
    cam.data.lens = 35
    look(cam, Vector((0.3, -1.9, 1.35)) * k, Vector((0, 0.15, 0.4)) * k)
    render(sc, os.path.join(vd, "sled.png"), 600, 600)
    # the head close up: mouth closed and open (the jaw turns on its hinge, as the jaw bone will)
    jaw = [o for o in sc.objects if o.name.endswith("_jaw")][0]
    head = Vector((0, 0.42, 0.68)) * k
    cam.data.lens = 50
    for name, deg in (("head-closed", 0), ("head-open", -28)):
        jaw.rotation_euler = (math.radians(deg), 0, 0)
        look(cam, head + Vector((0.55, 0.45, 0.08)) * k, head)
        render(sc, os.path.join(vd, name + "-side.png"), 400, 400)
        look(cam, head + Vector((0.12, 0.7, 0.0)) * k, head)
        render(sc, os.path.join(vd, name + "-front.png"), 400, 400)
    jaw.rotation_euler = (0, 0, 0)
    heads = Image.new("RGB", (1630, 400), (255, 255, 255))
    for i, n in enumerate(("head-closed-side", "head-closed-front", "head-open-side", "head-open-front")):
        heads.paste(Image.open(os.path.join(vd, n + ".png")).convert("RGB"), (i * 410, 0))
    heads.save(os.path.join(out, "head.png"))
    cam.data.lens = 35
    if not S.get("sled_dog", True):        # only sled dogs get the team picture
        teamless = True
    else:
        teamless = False
    # the team: 4 pairs on a gangline, wheel dogs nearest the sled (spacing proposed)
    dog = [o for o in sc.objects if o.name.endswith("_blockout")][0]
    team = []
    for i in range(0 if teamless else 4):
        for side in (-1, 1):
            d = dog.copy()
            sc.collection.objects.link(d)
            for c in dog.children:
                cc = c.copy()
                sc.collection.objects.link(cc)
                cc.parent = d
            d.location = (side * 0.38, i * 2.3, 0)
            d.scale = [0.94 + 0.04 * ((i * 2 + side) % 3)] * 3
            team.append(d)
    dog.hide_render = True
    for c in dog.children:
        c.hide_render = True
    line = bpy.data.objects.new("gangline", bpy.data.meshes.new("g"))
    line.data.from_pydata([(0, -2.0, 0.45), (0, 7.6, 0.45)], [(0, 1)], [])
    sc.collection.objects.link(line)
    look(cam, (0.0, -4.6, 2.6), (0, 3.0, 0.2))
    cam.data.lens = 30
    if not teamless:
        render(sc, os.path.join(vd, "team.png"), 900, 600)

    # sheet with the withers-height range from the schema drawn on the orthographic views
    lo, hi = S["body"]["withers_height"]["range"]
    font = ImageFont.load_default()
    panels = []
    for name, _, w, h in ortho:
        im = Image.open(os.path.join(vd, name + ".png")).convert("RGB")
        d = ImageDraw.Draw(im)
        for z, lab in ((lo, f"{lo:.2f} m"), (hi, f"{hi:.2f} m")):
            y = int(h / 2 - (z - CZ) * PX_PER_M)
            d.line([(0, y), (w, y)], fill=(200, 60, 40), width=1)
            d.text((4, y - 12), "withers " + lab, fill=(200, 60, 40), font=font)
        d.text((6, 6), name, fill=(20, 20, 20), font=font)
        panels.append(im)
    sled = Image.open(os.path.join(vd, "sled.png")).convert("RGB")
    ImageDraw.Draw(sled).text((6, 6), "sled camera", fill=(20, 20, 20), font=font)
    panels.append(sled)
    if not teamless:
        teamim = Image.open(os.path.join(vd, "team.png")).convert("RGB")
        ImageDraw.Draw(teamim).text((6, 6), "sled camera, team of 8", fill=(20, 20, 20), font=font)
        teamim.save(os.path.join(out, "team.png"))
    W = sum(p.width for p in panels) + 10 * (len(panels) - 1)
    sheet = Image.new("RGB", (W, 600), (255, 255, 255))
    x = 0
    for p in panels:
        sheet.paste(p, (x, 0))
        x += p.width + 10
    sheet.save(os.path.join(out, "sheet.png"))
    print(os.path.join(out, "sheet.png"))


if __name__ == "__main__":
    main()
