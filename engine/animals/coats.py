"""Review renders of every coat in the schema on the block-out: each coat from the front three-quarter
(the face mask) and from the sled camera (the view the game shows most), a team of 8 in different
coats, and the paw pads from below.

    python3.11 engine/animals/coats.py alaskan_husky

Reads engine/out/<id>/blockout.blend; writes coats.png, coats-team.png and pads.png beside it.
The colours follow the same rules as godot/dog_coat.gdshader, reading the mesh's "coat" attribute.
"""
import json, os, sys, math
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import views

SLOTS = ("coat", "eyes", "mouth", "tongue", "lips", "nose", "pads", "pupil", "glint", "fur", "harness", "teeth")


def lin(hexcol):
    """sRGB hex to linear RGBA."""
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def principled(name, rough=0.85):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    return m, m.node_tree, b


def mix(nt, a, b, fac):
    """Mix two colour sockets by a factor socket; returns the result socket."""
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = "RGBA"
    nt.links.new(fac, n.inputs["Factor"])
    for sock, src in ((n.inputs[6], a), (n.inputs[7], b)):
        if isinstance(src, tuple):
            sock.default_value = src
        else:
            nt.links.new(src, sock)
    return n.outputs[2]


def ramp(nt, x, lo, hi):
    """A factor going 0 to 1 as x goes lo to hi (clamped, smooth); lo > hi reverses it."""
    n = nt.nodes.new("ShaderNodeMapRange")
    n.interpolation_type = "SMOOTHSTEP"
    nt.links.new(x, n.inputs["Value"])
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
    return n.outputs["Result"]


def math(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, src in enumerate((a, b)):
        if src is None:
            continue
        if isinstance(src, (int, float)):
            n.inputs[i].default_value = src
        else:
            nt.links.new(src, n.inputs[i])
    return n.outputs[0]


def heart_factor(nt, hp):
    """The heart on the rear, per pixel (same formula as the Godot shader)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sx.inputs["Vector"])
    x, y, z = sx.outputs["X"], sx.outputs["Y"], sx.outputs["Z"]
    u = math(nt, "DIVIDE", x, hp["size"])
    w = math(nt, "DIVIDE", math(nt, "SUBTRACT", z, hp["centre_z"]), hp["size"])
    uu = math(nt, "MULTIPLY", u, u)
    a = math(nt, "SUBTRACT", math(nt, "ADD", uu, math(nt, "MULTIPLY", w, w)), 1.0)
    f = math(nt, "SUBTRACT", math(nt, "MULTIPLY", math(nt, "MULTIPLY", a, a), a),
             math(nt, "MULTIPLY", uu, math(nt, "MULTIPLY", math(nt, "MULTIPLY", w, w), w)))
    inside = ramp(nt, f, 0.04, -0.04)
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sn = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], sn.inputs["Vector"])
    back = ramp(nt, sn.outputs["Y"], -0.05, -0.35)
    rear = ramp(nt, y, hp["rear_y"], hp["rear_y"] - 0.06)
    heart = math(nt, "MULTIPLY", math(nt, "MULTIPLY", inside, back), rear)
    # the stem: a strip between the hind legs from the heart's point down to the belly
    stem = math(nt, "MULTIPLY", ramp(nt, math(nt, "ABSOLUTE", x), hp["stem_width"], hp["stem_width"] * 0.6),
                math(nt, "MULTIPLY", ramp(nt, z, hp["centre_z"] - hp["size"] * 0.7, hp["centre_z"] - hp["size"] * 0.9),
                     math(nt, "MULTIPLY", ramp(nt, z, hp["stem_bottom_z"] - 0.01, hp["stem_bottom_z"]),
                          ramp(nt, y, hp["rear_y"] + 0.14, hp["rear_y"] + 0.1))))
    return math(nt, "MAXIMUM", heart, stem)


def coat_material(v, C, seed, hp=None):
    m, nt, b = principled("coat_" + v["id"])
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "coat"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(ca.outputs["Color"], sep.inputs["Color"])
    col = lin(C[v["coat"]])
    if v.get("patches"):                                    # piebald: seeded noise in the dog's space
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = 5.0
        nz.inputs["Detail"].default_value = 1.0
        nz.inputs["W"].default_value = seed
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        col = mix(nt, col, lin(C[v["patches"]]), ramp(nt, nz.outputs["Fac"], 0.52, 0.56))
    if v.get("points"):
        col = mix(nt, col, lin(C[v["points"]]), ramp(nt, sep.outputs["Red"], 0.35, 0.6))
    if v.get("heart"):
        col = mix(nt, col, lin(C[v["heart"]]), heart_factor(nt, hp))
    if v.get("socks"):
        h = v.get("socks_height", 0.1) / 0.35
        col = mix(nt, col, lin(C[v["socks"]]), ramp(nt, sep.outputs["Green"], h, h - 0.04))
    if v.get("tail_tip"):
        col = mix(nt, col, lin(C[v["tail_tip"]]), ramp(nt, sep.outputs["Blue"], 0.3, 0.55))
    if isinstance(col, tuple):
        b.inputs["Base Color"].default_value = col
    else:
        nt.links.new(col, b.inputs["Base Color"])
    return m


def fur_material(v, C, seed, hp):
    """The coat, cut out by the tuft texture (alpha), for the fur cards."""
    m = coat_material(v, C, seed, hp)
    m.name = "fur_" + v["id"]
    nt = m.node_tree
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = bpy.data.images["fur_tuft.png"]
    b = nt.nodes["Principled BSDF"]
    nt.links.new(tx.outputs["Alpha"], b.inputs["Alpha"])
    col = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    shade = mix(nt, (0, 0, 0, 1), (1, 1, 1, 1), tx.outputs["Color"])       # darker roots from the texture
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    if col is not None:
        nt.links.new(col, mul.inputs[6])
    else:
        mul.inputs[6].default_value = b.inputs["Base Color"].default_value
    nt.links.new(shade, mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    return m


def eyes_material(v, C):
    m, nt, b = principled("eyes_" + v["id"], 0.2)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sx.inputs["Vector"])
    left = nt.nodes.new("ShaderNodeMath")
    left.operation = "GREATER_THAN"                         # +X is the dog's left
    nt.links.new(sx.outputs["X"], left.inputs[0])
    nt.links.new(mix(nt, lin(C[v["eyes"][1]]), lin(C[v["eyes"][0]]), left.outputs[0]), b.inputs["Base Color"])
    return m


def plain(name, col, rough=0.8):
    m, nt, b = principled(name, rough)
    b.inputs["Base Color"].default_value = col
    return m


HP = {}
TEAM_HARNESS = ((0.62, 0.07, 0.07, 1), (0.05, 0.22, 0.6, 1))


def dress(sc, body, jaw, v, C, seed, harness=False, harness_colour=(0.7, 0.08, 0.08, 1), furred=True):
    """Copies of the dog and its parts wearing coat v (materials on the objects, meshes shared).
    With the harness on, the fur cards that lie under its straps are hidden."""
    hp = HP.get("heart")
    mats = {"coat": coat_material(v, C, seed, hp), "fur": fur_material(v, C, seed, hp), "eyes": eyes_material(v, C),
            "nose": plain("nose_" + v["id"], lin(C[v["nose"]]), 0.3),
            "pads": plain("pads_" + v["id"], lin(C[v["pads"]]), 0.7),
            "harness": plain("harness_" + v["id"], harness_colour, 0.6)}
    d = body.copy()
    sc.collection.objects.link(d)
    parts = [d]
    for c in body.children:
        cc = c.copy()
        sc.collection.objects.link(cc)
        cc.parent = d
        parts.append(cc)
    for o in parts:
        for i, slot in enumerate(o.material_slots):
            name = SLOTS[i]
            if name in mats:
                slot.link = "OBJECT"
                slot.material = mats[name]
        o.hide_render = False
        if o.name.startswith(body.name.replace("_blockout", "") + "_harness"):
            o.hide_render = not harness
        if "_fur_under_harness" in o.name:
            o.hide_render = harness or not furred
        elif o.name.split(".")[0].endswith("_fur"):
            o.hide_render = not furred
    return d, parts


def remove(parts):
    for o in reversed(parts):
        bpy.data.objects.remove(o)


def coat_sheet(sc, cam, body, jaw, V, C, vd, out, sheet_name, furred, font):
    tag = "fur" if furred else "smooth"
    cells = []
    for i, v in enumerate(V):
        d, parts = dress(sc, body, jaw, v, C, seed=1.7 * i, furred=furred)
        cam.data.type = "PERSP"
        cam.data.lens = 40
        views.look(cam, (0.95, 1.55, 0.95), (0, 0.1, 0.45))
        views.render(sc, os.path.join(vd, v["id"] + f"-{tag}-front.png"), 300, 300)
        views.look(cam, (0.3, -1.9, 1.35), (0, 0.15, 0.4))
        cam.data.lens = 35
        views.render(sc, os.path.join(vd, v["id"] + f"-{tag}-sled.png"), 300, 300)
        remove(parts)
        cell = Image.new("RGB", (604, 322), (255, 255, 255))
        cell.paste(Image.open(os.path.join(vd, v["id"] + f"-{tag}-front.png")).convert("RGB"), (0, 22))
        cell.paste(Image.open(os.path.join(vd, v["id"] + f"-{tag}-sled.png")).convert("RGB"), (304, 22))
        extra = ", ".join(f"{k} {v[k]}" for k in ("points", "heart", "socks", "tail_tip", "patches") if v.get(k))
        label = f"{i + 1}. {v['coat']}" + (f" ({extra})" if extra else "") + f" | pads {v['pads']}, nose {v['nose']}, eyes {'/'.join(v['eyes'])}"
        ImageDraw.Draw(cell).text((4, 5), label, fill=(20, 20, 20), font=font)
        cells.append(cell)
    sheet = Image.new("RGB", (604 * 5 + 40, 322 * 2 + 10), (255, 255, 255))
    for i, c in enumerate(cells):
        sheet.paste(c, ((i % 5) * 614, (i // 5) * 332))
    sheet.save(os.path.join(out, sheet_name))


def main():
    sid = sys.argv[1]
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", sid + ".json")))
    C, V = S["coat"]["colours"], S["coat"]["variants"]
    out = os.path.join(HERE, "..", "out", sid)
    vd = os.path.join(out, "coats")
    os.makedirs(vd, exist_ok=True)
    HP.update(json.load(open(os.path.join(out, "coat_params.json"))))
    sc, cam = views.setup(os.path.abspath(os.path.join(out, "blockout.blend")))
    sc.cycles.samples = 20
    body = [o for o in sc.objects if o.name.endswith("_blockout")][0]
    jaw = [o for o in sc.objects if o.name.endswith("_jaw")][0]
    for o in [body] + list(body.children):
        o.hide_render = True
    ground = [o for o in sc.objects if o.name.startswith("Plane")][0]
    font = ImageFont.load_default()

    # each coat: front three-quarter and the sled camera; the smooth set, then the furred set
    for furred, sheet_name in ((False, "coats.png"), (True, "coats-fur.png")):
        coat_sheet(sc, cam, body, jaw, V, C, vd, out, sheet_name, furred, font)


    # fur and harness: three coats, without and with the X-back harness, from the side and from behind
    fur_cells = []
    for vi in (4, 6, 0):
        for on in (False, True):
            d, parts = dress(sc, body, jaw, V[vi], C, seed=2.0, harness=on)
            row = []
            for nm, pos, tgt, lens in (("side", (1.25, 0.55, 0.8), (0, -0.02, 0.48), 40),
                                       ("rear", (0.45, -1.35, 1.0), (0, -0.05, 0.45), 40)):
                cam.data.lens = lens
                views.look(cam, pos, tgt)
                f = os.path.join(vd, f"fur-{V[vi]['id']}-{'harness' if on else 'bare'}-{nm}.png")
                views.render(sc, f, 360, 360)
                row.append(f)
            remove(parts)
            fur_cells.append((V[vi]["id"], on, row))
    furim = Image.new("RGB", (4 * 370, 3 * 382), (255, 255, 255))
    for i, (vid, on, row) in enumerate(fur_cells):
        x0, y0 = (i % 2) * 740, (i // 2) * 382
        for j, f in enumerate(row):
            furim.paste(Image.open(f).convert("RGB"), (x0 + j * 370, y0 + 20))
        ImageDraw.Draw(furim).text((x0 + 4, y0 + 4), f"{vid}, {'X-back harness' if on else 'no harness'}", fill=(20, 20, 20), font=font)
    furim.save(os.path.join(out, "fur.png"))

    # the heart coat, close up from behind and a little below the musher's eye line
    hv = [v for v in V if v.get("heart")]
    if hv:
        d, parts = dress(sc, body, jaw, hv[0], C, seed=0)
        cam.data.lens = 45
        views.look(cam, (0.25, -1.45, 0.75), (0, -0.25, 0.42))
        views.render(sc, os.path.join(out, "heart.png"), 450, 450)
        remove(parts)

    # a team of 8 in different coats, from the sled camera
    order = [3, 7, 4, 5, 9, 2, 8, 0]
    team = []
    for n, vi in enumerate(order):
        pair, side = n // 2, (-1 if n % 2 == 0 else 1)
        d, parts = dress(sc, body, jaw, V[vi], C, seed=3.1 * n, harness=True, harness_colour=TEAM_HARNESS[n % 2])
        d.location = (side * 0.38, pair * 2.3, 0)
        d.scale = [0.94 + 0.04 * ((pair * 2 + side) % 3)] * 3
        team.append(parts)
    cam.data.lens = 30
    views.look(cam, (0.0, -4.6, 2.6), (0, 3.0, 0.2))
    views.render(sc, os.path.join(out, "coats-team.png"), 900, 600)
    for parts in team:
        remove(parts)

    # paw pads from below: black pads and pink pads
    ground.hide_render = True
    pads = []
    for n, vi in enumerate((4, 7)):
        d, parts = dress(sc, body, jaw, V[vi], C, seed=0)
        d.location = (n * 0.5 - 0.25, 0, 0)
        pads.append(parts)
    hind_y = body.data.vertices[0].co.y * 0 + min(v.co.y for v in body.data.vertices if v.co.z < 0.03)
    cam.data.lens = 50
    views.look(cam, (0.0, hind_y - 0.04, -0.6), (0, hind_y + 0.0, 0.0))   # the hind soles, from straight below
    views.render(sc, os.path.join(out, "pads.png"), 700, 450)
    print(os.path.join(out, "coats.png"))


if __name__ == "__main__":
    main()
