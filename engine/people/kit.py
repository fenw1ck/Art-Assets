"""The character creator's kit (owner, 17 Dec 2026: the creator on the new figures).

One game file per body: female and male, thin, medium and large. Each holds the body with a neutral face
painted on (the design's lids, lashes, brows, nose, lips and blush over a white skin, so the game tints it
to any of the ten skin tones by multiplying), the eyes, every hair style (the game shows one and tints it),
beards for the men, and the town outfits (Good Road: a turtleneck sweater with a knit chart, trousers,
boots; Crystal: a kuspuk with its trim, trousers, boots) in light neutral colours the game tints. Plus one
small iris texture per eye colour.

    python3.11 engine/people/kit.py          # engine/out/kit/body_<sex>_<build>.glb, eye_<colour>.png
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cast3d as K  # noqa: E402
import concept as C  # noqa: E402

OUT = os.path.join(HERE, "..", "out", "kit")
STYLES = ["straight", "straight_framed", "braid", "pixie", "spiked", "bun", "ponytail", "curly", "curly_short", "bob", "half_up"]
NEUTRAL = "#a3a3a3"          # garments: tinted in the game (the knit pattern stays half again lighter)
KNIT = {k: "#ffffff" for k in "GBWMAS"}


def outfit(town, sex):
    if town == "goodroad":
        chart = {"rows": C.stack(C.BORDER, C.TREE_OF_LIFE, C.BORDER), "colours": KNIT,
                 "top": C.Y["shoulder"] + 0.06, "bottom": C.Y["waist"] - 0.05}
        return {"top": {"kind": "sweater", "colour": NEUTRAL, "turtleneck": True, "ribs": True, "chart": chart},
                "trousers": "#bdbdbd", "boots": "#4a3426"}
    return {"top": {"kind": "kuspuk", "colour": NEUTRAL, "trim": "#efe4cc", "rickrack": "#c0392b"},
            "trousers": "#bdbdbd", "boots": "#5a4230", "boot_height": 0.5}


def tag(new, prefix):
    for o in new:
        o.name = prefix + "_" + o.name


def main():
    os.makedirs(OUT, exist_ok=True)
    K.OUT = OUT
    only = [a for a in sys.argv[sys.argv.index("--") + 1:] if not a.startswith("--")] if "--" in sys.argv else []
    for sex in ("f", "m"):
        for build in ("thin", "medium", "large"):
            key = "%s_%s" % (sex, build)
            if only and key not in only:
                continue
            f = C.Figure(sex, build, skin="#ffffff", hair="straight", hair_col="#ffffff", eyes="brown",
                         lips="#c98a80", brows=1.0, name="kit " + key)
            f.outfit = {"brow_col": "#5a4436"}
            arm, body, eyes, brows = K.load(sex)
            K.stylize(arm, [body, eyes, brows], build)
            K.soften(body, arm)
            K.bigger_eyes(body, eyes, brows)
            K.open_lids(body, eyes)
            L = K.landmarks(body, eyes)
            maps = K.bake_maps(body)
            img = K.paint_skin(body, f, L, maps)
            K.skin_material(body, img)
            K.eye_material(eyes, f)
            body.name = "body"
            eyes.name = "eyes"
            for town in ("goodroad", "crystal"):
                f.outfit = outfit(town, sex)
                f.name = "kit %s %s" % (key, town)          # each outfit's textures under their own names
                before = set(bpy.data.objects)
                K.dress(f, arm, body, L)
                tag([o for o in bpy.data.objects if o not in before], "outfit_" + town)
            f.outfit = {}
            for st in STYLES:
                f.hair = st
                before = set(bpy.data.objects)
                K.hair(f, body, L, arm)
                tag([o for o in bpy.data.objects if o not in before], "hair_" + st)
            if sex == "m":
                for b in ("short", "full"):
                    f.beard = "#ffffff" + ("" if b == "full" else ":short")
                    before = set(bpy.data.objects)
                    K.beard(f, body, L, arm)
                    tag([o for o in bpy.data.objects if o not in before], "beard_" + b)
            K.export(f, arm, os.path.join(OUT, "body_%s.glb" % key), tex=512)
            print("kit", key)


if __name__ == "__main__" and "--eyes" not in sys.argv:
    main()


def eyes():
    """One iris texture per eye colour (the game swaps it on the eyes' material)."""
    os.makedirs(OUT, exist_ok=True)
    K.OUT = OUT
    for name in C.EYES:
        f = C.Figure("f", eyes=name, name="eye " + name)
        K.eye_texture(f)


if __name__ == "__main__" and "--eyes" in sys.argv:
    eyes()
