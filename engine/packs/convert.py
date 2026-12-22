"""Free CC0 packs made ready for Balance (owner, 22 Dec 2026: hand-built assets give way to free packs).

Each group of models becomes one GLB, one object per variant, base at the origin, metres, -Z forward,
textures cut down to TEX px for the browser build. Run with Blender's python:

    python3.11 engine/packs/convert.py <pack-root> <out-dir>

Groups and sources are listed in PACKS; credits live in ../../CREDITS.md and Balance's SOURCES.md.
"""
import bpy, sys, os, math
from mathutils import Vector

TEX = 512
NATURE = "ultimate-stylized-nature/sources/FBX"      # Quaternius Ultimate Stylized Nature (CC0)
ANIMALS = "uaa/glTF"                                  # Quaternius Ultimate Animated Animals (CC0)
KAY = "kaykit/addons/kaykit_medieval_hexagon_pack/Assets/gltf"   # KayKit Medieval Hexagon Pack 1.0 (CC0)
HOUSES = ["home_A", "home_B", "tavern", "blacksmith", "market", "church", "well", "windmill", "watermill",
          "lumbermill", "mine"]

PACKS = {
    # name: (folder, [files], target height in m or None to keep, animated)
    "pines": (NATURE, ["PineTree_%d.fbx" % i for i in range(1, 6)], None, False),
    "birches": (NATURE, ["BirchTree_%d.fbx" % i for i in range(1, 6)], None, False),
    "dead_trees": (NATURE, ["DeadTree_%d.fbx" % i for i in range(1, 6)], None, False),
    "rocks": (NATURE, ["Rock_%d.fbx" % i for i in range(1, 6)], None, False),
    "bushes": (NATURE, ["Bush.fbx", "Bush_Large.fbx", "Bush_Small.fbx"], None, False),
    "grass": (NATURE, ["Grass_Large.fbx", "Grass_Small.fbx"], None, False),
    "houses": (KAY + "/buildings/blue", ["building_%s_blue.gltf" % h for h in HOUSES], None, False),
    "town_props": (KAY, ["decoration/props/%s.gltf" % p for p in ["barrel", "crate_A_big", "crate_A_small",
                   "crate_B_big", "sack", "wheelbarrow", "tent", "pallet", "resource_lumber", "resource_stone",
                   "bucket_water", "ladder"]] + ["buildings/neutral/%s.gltf" % p for p in ["fence_wood_straight",
                   "fence_wood_straight_gate", "fence_stone_straight"]], None, False),
    "mountains": (KAY + "/decoration/nature", ["%s.gltf" % m for m in ["mountain_A", "mountain_B", "mountain_C",
                  "mountain_A_grass", "mountain_B_grass", "hills_A", "hills_B", "hills_C", "hill_single_A"]], None, False),
    "wolf": (ANIMALS, ["Wolf.gltf"], 0.85, True),
    "fox": (ANIMALS, ["Fox.gltf"], 0.42, True),
    "deer": (ANIMALS, ["Deer.gltf"], 1.5, True),
    "stag": (ANIMALS, ["Stag.gltf"], 2.0, True),
    "alpaca": (ANIMALS, ["Alpaca.gltf"], 1.5, True),
}


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bounds(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def shrink_images():
    for im in bpy.data.images:
        if im.size[0] > TEX:
            h = max(1, int(im.size[1] * TEX / im.size[0]))
            im.scale(TEX, h)
            im.pack()


TEXTURES = {"Rock": "Rocks"}           # material name -> texture file, where they differ


def link_textures(root):
    """The FBX files name their textures but don't carry them: link each material to its PNG (no normal
    maps: the browser build doesn't need them), leaves cut out by alpha. Duplicates (.001) share one."""
    tex_dir = os.path.join(root, os.path.dirname(NATURE), "Textures")
    by_base = {}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            if slot.material is None:
                continue
            base = slot.material.name.split(".")[0]
            if base not in by_base:
                by_base[base] = slot.material
                slot.material.name = base
            slot.material = by_base[base]
    for base, m in by_base.items():
        png = os.path.join(tex_dir, TEXTURES.get(base, base) + ".png")
        if not os.path.exists(png):
            print("no texture for", base)
            continue
        m.use_nodes = True
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        for l in list(bsdf.inputs["Base Color"].links) + list(bsdf.inputs["Alpha"].links) + list(bsdf.inputs["Normal"].links):
            nt.links.remove(l)
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(png, check_existing=True)
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Metallic"].default_value = 0.0
        if "Leaves" in base or base == "Grass":
            nt.links.new(tn.outputs["Alpha"], bsdf.inputs["Alpha"])
            m.blend_method = "CLIP" if hasattr(m, "blend_method") else None
            m.alpha_threshold = 0.5 if hasattr(m, "alpha_threshold") else None
            m.use_backface_culling = False


def import_one(path):
    before = set(bpy.data.objects)
    if path.endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def nature_group(root, out, name, folder, files):
    clear()
    x = 0.0
    for f in files:
        objs = import_one(os.path.join(root, folder, f))
        meshes = [o for o in objs if o.type == "MESH"]
        names = [o.name for o in objs]
        # one object per variant: apply transforms and join its parts
        bpy.ops.object.select_all(action="DESELECT")
        for o in meshes:
            o.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")   # keep the FBX root's axis turn and scale
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        if len(meshes) > 1:
            bpy.ops.object.join()
        m = bpy.context.view_layer.objects.active
        for name_ in [n for n in names if n != m.name]:
            o = bpy.data.objects.get(name_)
            if o is not None and o.type != "MESH":
                bpy.data.objects.remove(o)
        m.parent = None
        lo, hi = bounds([m])
        if f.endswith(".fbx"):      # the pack's FBX are Y-up: stand them on Z (glTF comes in standing)
            m.data.transform(__import__("mathutils").Matrix.Rotation(-math.pi / 2, 4, "X"))
            m.data.update()
            lo, hi = bounds([m])
        # base at the origin
        c = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
        m.data.transform(__import__("mathutils").Matrix.Translation(-c + m.location * 0))
        m.location = (x, 0, 0)
        m.name = os.path.splitext(os.path.basename(f))[0]
        x += (hi - lo).length * 0.8 + 1
    if folder == NATURE:
        link_textures(root)
    shrink_images()
    export(out, name, animated=False)


def animal(root, out, name, folder, files, height):
    clear()
    objs = import_one(os.path.join(root, folder, files[0]))
    lo, hi = bounds(objs)
    s = height / max(hi.z - lo.z, 1e-4)
    for o in objs:
        if o.parent is None:
            o.scale = o.scale * s
            # Quaternius animals face -Y in Blender (glTF +Z); Balance wants -Z forward in Godot = +Y here
            o.rotation_mode = "XYZ"
            o.rotation_euler.z += math.pi
    shrink_images()
    export(out, name, animated=True)


def export(out, name, animated):
    os.makedirs(out, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, name + ".glb"), export_format="GLB",
                              export_animations=animated, export_apply=not animated,
                              export_image_format="AUTO")


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    root, out = a[0], a[1]
    only = a[2:]
    for name, (folder, files, height, animated) in PACKS.items():
        if only and name not in only:
            continue
        if animated:
            animal(root, out, name, folder, files, height)
        else:
            nature_group(root, out, name, folder, files)
        print("made", name)
        if not animated:
            lo, hi = bounds([o for o in bpy.data.objects if o.type == "MESH"][:1])
            print("   first variant size", tuple(round(v, 2) for v in (hi - lo)))
