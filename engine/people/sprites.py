"""The main cast as sprites for Balance's isometric world (owner, 17 Dec 2026: step 1, the cast in the game
as the new figures). Each person is built by cast3d (the approved designs on the 3D figures), posed in the
relaxed display pose and rendered orthographic from the game's isometric angle (2:1 tiles: about 30 degrees
down), three-quarter towards the viewer, in the flattering light, on a transparent ground; the picture is
trimmed to the figure, feet at the bottom.

    python3.11 engine/people/sprites.py -- "Lee Starbeard" "Bud Early"   # engine/out/sprites/<id>.png
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import concept as C  # noqa: E402
import cast3d as K  # noqa: E402

OUT = os.path.join(HERE, "..", "out", "sprites")
EL = math.radians(30.0)       # the game's view down onto the ground
AZ = math.radians(28.0)       # three-quarter: the face toward the viewer, a little turned


def shoot(L, path, px=384, back=False):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    camd = bpy.data.cameras.new("iso")
    camd.type = "ORTHO"
    camd.ortho_scale = L["top"] * 1.18
    cam = bpy.data.objects.new("iso", camd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    tgt = Vector((0, 0, L["top"] * 0.5))
    d = 6.0
    az = AZ + (math.pi if back else 0.0)      # the back view: seen from behind (the player north of them)
    cam.location = tgt + Vector((d * math.sin(az) * math.cos(EL), -d * math.cos(az) * math.cos(EL), d * math.sin(EL)))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = px, px
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    from PIL import Image
    im = Image.open(path)
    bb = im.getbbox()
    if bb:
        im.crop((bb[0], bb[1], bb[2], bb[3])).save(path)


def main():
    os.makedirs(OUT, exist_ok=True)
    K.OUT = OUT
    cast = {c.name: c for c in C.cast_figures()}
    who = [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("--")] if "--" in sys.argv else list(cast)
    for n in who:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        f = cast[n]
        arm, body, eyes, L = K.build(f)
        K.flattering_light(L)
        shoot(L, os.path.join(OUT, n.lower().replace(" ", "_") + ".png"))
        shoot(L, os.path.join(OUT, n.lower().replace(" ", "_") + "_back.png"), back=True)
        print("sprite", n)


if __name__ == "__main__":
    main()
