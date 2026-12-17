"""The cast's animations for the game: the few the cast uses, cut from Quaternius's Universal Animation
Library (CC0; engine/references/people/universal-animation-library), on its rig without the mannequin.

    python3.11 engine/people/cast_anims.py      # engine/out/cast3d/cast_anims.glb
"""
import os

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "references", "people", "universal-animation-library", "UAL1_Standard.glb")
OUT = os.path.join(HERE, "..", "out", "cast3d", "cast_anims.glb")
KEEP = ["Idle_Loop", "Walk_Loop", "Jog_Fwd_Loop", "Idle_Talking_Loop", "Interact", "Fixing_Kneeling",
        "PickUp_Table", "Sitting_Idle_Loop", "Crouch_Idle_Loop", "Hit_Chest"]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
for o in list(bpy.data.objects):
    if o.type == "MESH":
        bpy.data.objects.remove(o)
for a in list(bpy.data.actions):
    if not any(a.name.startswith(k) for k in KEEP):
        bpy.data.actions.remove(a)
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for a in bpy.data.actions:
    a.use_fake_user = True
arm.animation_data.action = None
for o in bpy.data.objects:
    o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_animations=True, export_animation_mode="ACTIONS",
                          export_skins=True)
print("actions", [a.name for a in bpy.data.actions])
