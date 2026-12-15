"""Block-out of a quadruped from its measurements: a stick skeleton for one side plus the centre
line, given a body of blended metaballs, cut at the centre line and mirrored (Mirror modifier).
This is the owner's Blender method done in code: line up the side profile, use symmetry, check the
front and back. Shape only: no fur, rig or coat yet.

    python3.11 engine/animals/blockout.py alaskan_husky [--out engine/out/alaskan_husky]

Writes <out>/blockout.blend and <out>/blockout.glb. engine/animals/views.py renders the review views.
Axes: metres, +Y forward (nose), +Z up, +X the dog's left. Blender's glTF export turns this into
Godot's Y up.
"""
import json, sys, os, argparse
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))


def skeleton(S):
    """Points (x, y, z), skin radii (side-to-side, up-and-down) and edges, from the schema.
    Only x >= 0 is listed; the Mirror modifier makes the other side."""
    H = S["body"]["withers_height"]["base"]
    L = H * S["body"]["body_length_to_height"]["base"]      # point of shoulder to rear of croup
    D = H * S["body"]["chest_depth_to_height"]["base"]      # chest depth at the withers
    HL = S["head"]["length"]["base"]
    k = H / 0.62                                            # everything below scales with height
    sh_y, cr_y = L / 2, -L / 2                              # point of shoulder, rear of croup
    chest_z = H - D / 2                                     # centre of the rib cage
    P, R, E = {}, {}, []

    def pt(name, xyz, r, parent=None):
        P[name] = xyz
        R[name] = r if isinstance(r, tuple) else (r, r)
        if parent:
            E.append((parent, name))

    # spine, rear to front: the body tube's centre follows the middle of the trunk's depth.
    # Radii include the double coat, so the outline reads well furred (block-out of the fur).
    pt("croup", (0, cr_y + 0.04 * k, H - 0.065 * k), (0.085 * k, 0.085 * k))
    pt("loin", (0, cr_y + 0.18 * k, H - 0.085 * k), (0.08 * k, 0.075 * k), "croup")       # tuck-up
    pt("ribs", (0, 0.01 * k, chest_z), (0.11 * k, D / 2 + 0.01 * k), "loin")
    pt("chest", (0, sh_y - 0.07 * k, chest_z + 0.01 * k), (0.11 * k, D / 2 + 0.01 * k), "ribs")
    pt("withers", (0, sh_y - 0.03 * k, H - 0.05 * k), (0.09 * k, 0.09 * k), "chest")
    # neck: medium and arched, with the ruff; head carried up when standing
    pt("neck", (0, sh_y + 0.02 * k, H + 0.02 * k), (0.085 * k, 0.09 * k), "withers")
    pt("ruff", (0.05 * k, sh_y + 0.0 * k, H - 0.02 * k), (0.065 * k, 0.07 * k), "neck")
    pt("occiput", (0, sh_y + 0.06 * k, H + 0.10 * k), (0.072 * k, 0.072 * k), "neck")
    sk = HL / (1 + S["head"]["muzzle_to_skull"]["base"])     # stop to occiput = stop to nose
    hy = sh_y + 0.06 * k
    pt("skull", (0, hy + sk * 0.55, H + 0.11 * k), (0.078 * k, 0.07 * k), "occiput")
    pt("stop", (0, hy + sk, H + 0.095 * k), (0.05 * k, 0.048 * k), "skull")
    pt("muzzle", (0, hy + sk * 1.5, H + 0.075 * k), (0.036 * k, 0.032 * k), "stop")
    pt("nose", (0, hy + sk * 2.0, H + 0.07 * k), (0.022 * k, 0.021 * k), "muzzle")
    # ears: high, close, erect
    pt("ear_base", (0.042 * k, hy + sk * 0.4, H + 0.165 * k), (0.032 * k, 0.013 * k), "skull")
    pt("ear_tip", (0.048 * k, hy + sk * 0.42, H + 0.235 * k), (0.007 * k, 0.005 * k), "ear_base")
    # tail: round fox brush in a sickle over the back
    pt("tail0", (0, cr_y - 0.03 * k, H + 0.0 * k), (0.045 * k, 0.045 * k), "croup")
    pt("tail1", (0, cr_y - 0.10 * k, H + 0.08 * k), (0.065 * k, 0.065 * k), "tail0")
    pt("tail2", (0, cr_y - 0.08 * k, H + 0.18 * k), (0.065 * k, 0.065 * k), "tail1")
    pt("tail3", (0, cr_y + 0.01 * k, H + 0.22 * k), (0.05 * k, 0.05 * k), "tail2")
    pt("tail4", (0, cr_y + 0.09 * k, H + 0.20 * k), (0.022 * k, 0.022 * k), "tail3")
    # front leg: scapula and upper arm equal; elbow at the bottom of the chest
    fx = 0.068 * k
    pt("shoulder", (fx, sh_y - 0.02 * k, H - D * 0.45), (0.055 * k, 0.065 * k), "chest")
    pt("elbow", (fx, sh_y - 0.07 * k, H - D - 0.01 * k), (0.045 * k, 0.048 * k), "shoulder")
    pt("wrist", (fx, sh_y - 0.06 * k, 0.09 * k), (0.032 * k, 0.032 * k), "elbow")
    pt("fpaw", (fx, sh_y - 0.03 * k, 0.03 * k), (0.037 * k, 0.03 * k), "wrist")
    # hind leg: thigh well furred ("pants"), stifle forward, hock back
    hx = 0.072 * k
    pt("hip", (hx, cr_y + 0.06 * k, H - 0.14 * k), (0.07 * k, 0.085 * k), "croup")
    pt("stifle", (hx, cr_y + 0.16 * k, H - 0.33 * k), (0.052 * k, 0.055 * k), "hip")
    pt("hock", (hx, cr_y + 0.0 * k, 0.15 * k), (0.032 * k, 0.034 * k), "stifle")
    pt("hpaw", (hx, cr_y + 0.03 * k, 0.03 * k), (0.037 * k, 0.03 * k), "hock")
    return P, R, E


VIS = 0.575   # an isolated metaball ellipsoid shows at 0.575 of its size (threshold 0.6)


def build(S, swell=0.80, res=0.008):
    """Metaball body from the half skeleton (x >= 0): ellipsoids every few cm along each bone,
    radii interpolated, so joints blend without seams. Converted to a mesh, cut at x = 0 and
    mirrored (the owner's symmetry step). swell offsets the extra size where balls overlap."""
    import numpy as np, bmesh
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P, R, E = skeleton(S)
    mb = bpy.data.metaballs.new("dog")
    mb.resolution = mb.render_resolution = res
    mo = bpy.data.objects.new("dog_meta", mb)
    bpy.context.scene.collection.objects.link(mo)

    def ball(c, r):
        e = mb.elements.new(type="ELLIPSOID")
        e.co = c
        e.radius = 1.0
        e.size_x = r[0] * swell / VIS
        e.size_z = r[1] * swell / VIS
        e.size_y = max(r) * swell / VIS
    for a, b in E:
        pa, pb = np.array(P[a]), np.array(P[b])
        ra, rb = np.array(R[a]), np.array(R[b])
        n = max(2, int(np.linalg.norm(pb - pa) / (0.35 * min(ra.min(), rb.min()))) + 1)
        for t in np.linspace(0, 1, n):
            ball(tuple(pa + (pb - pa) * t), tuple(ra + (rb - ra) * t))
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
    bpy.data.objects.remove(mo)
    bm = bmesh.new(); bm.from_mesh(me)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_inner=True)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(S["id"] + "_blockout", me)
    bpy.context.scene.collection.objects.link(ob)
    mir = ob.modifiers.new("Mirror", "MIRROR")
    mir.use_clip = mir.use_mirror_merge = True
    # game-sized version of the block-out shape (the real game mesh is made after approval)
    dec = ob.modifiers.new("Decimate", "DECIMATE")
    dec.ratio = 0.055
    for f in me.polygons:
        f.use_smooth = True
    return ob


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("subject")
    ap.add_argument("--out")
    a = ap.parse_args()
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", a.subject + ".json")))
    out = a.out or os.path.join(HERE, "..", "out", a.subject)
    os.makedirs(out, exist_ok=True)
    ob = build(S)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(out, "blockout.blend")))
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(os.path.join(out, "blockout.glb")),
                              use_selection=True, export_apply=True)
    dg = bpy.context.evaluated_depsgraph_get()
    tris = sum(len(p.vertices) - 2 for p in ob.evaluated_get(dg).data.polygons)
    print(json.dumps({"subject": a.subject, "triangles": tris, "out": out}))


if __name__ == "__main__":
    main()
