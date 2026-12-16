"""Export the rigged dog for the game with fewer draws (Balance-RPG performance, 16 Dec 2026).

Each dog's small parts (eyes, mouth, tongue, lips and eyelids, nose, pads, pupils, glints, teeth) are
separate materials in Blender, and each material is a separate draw in Godot: about a dozen a dog. For
the game they become one material, "details", with the part's number in a second UV map ("part",
glTF TEXCOORD_1, Godot UV2.x): Godot's dog_details shader colours each part from it (the eyes and
nose and pads per dog from uniforms). The coat stays its own material. Copies are merged and exported;
the Blender file keeps its separate materials for the review renders.
"""
import bpy

DETAIL_SLOTS = {"eyes": 1, "mouth": 2, "tongue": 3, "lips": 4, "nose": 5, "pads": 6, "pupil": 7, "glint": 8, "teeth": 11}


def _merged_copy(ob):
    cp = ob.copy()
    cp.data = ob.data.copy()
    cp.name = ob.name + "_game"
    for c in ob.users_collection:
        c.objects.link(cp)
    me = cp.data
    details = bpy.data.materials.get("details") or bpy.data.materials.new("details")
    details.diffuse_color = (1, 1, 1, 1)
    if "details" not in [m.name for m in me.materials if m]:
        me.materials.append(details)
    di = [m.name if m else "" for m in me.materials].index("details")
    names = [m.name if m else "" for m in me.materials]
    part_of = {}
    for i, n in enumerate(names):
        for key, code in DETAIL_SLOTS.items():
            if n == key or n.startswith(key + "_") or n.startswith(key + ".") or (key == "nose" and n.startswith("nose")) or (key == "pads" and n.startswith("pads")) or (key == "eyes" and n.startswith("eyes")):
                part_of[i] = code
    if len(me.uv_layers) == 0:            # keep "part" second (TEXCOORD_1 / UV2) on every piece
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers.new(name="part")
    for p in me.polygons:
        code = part_of.get(p.material_index, 0)
        for li in p.loop_indices:
            uv.data[li].uv = (float(code), 0.0)
        if code:
            p.material_index = di
    return cp


def export_game(arm, path, extra=()):
    """Export the rig and its children, the body and jaw as merged copies."""
    kids = [o for o in list(arm.children) + list(extra) if o.type == "MESH"]
    copies, keep = [], []
    for o in kids:
        names = [m.name for m in o.data.materials if m]
        if any(n.startswith("teeth") or n.startswith("eyes") for n in names):
            copies.append(_merged_copy(o))
        else:
            keep.append(o)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [arm] + copies + keep:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_vertex_color="ACTIVE", export_animations=True)
    for c in copies:
        me = c.data
        bpy.data.objects.remove(c)
        bpy.data.meshes.remove(me)
