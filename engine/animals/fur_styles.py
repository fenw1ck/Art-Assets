"""Three ways to draw the dogs' fur the 2D way, rendered side by side on one coat (owner, 15 Dec 2026:
the fur cards read chunky and "oily"; fur should be suggested, the way Ghibli paints grass).

  1  Painted strokes: the body is unwrapped (UV) and a stroke map is painted into it, strokes following
     the fur's direction (fur.direction); dark strokes are the shadows between clumps, light ones the
     tops. The shader shows them most where light turns to shadow and toward the outline, and keeps
     full light and full shadow calm. One texture for every coat (the coat colours tint it).
  2  Strokes plus a drawn fur edge: the same, plus thin "fins" only where fur makes the outline (ruff,
     cheeks, tail, pants, the back of the legs, the belly line), standing up from the coat along the
     fur and cut by a hard-edged fringe texture, so the outline reads furry without soft locks.
  3  Fur shaped into the outline, flat cartoon shading: pointed tufts built into the shape (blended
     metaballs) at the same places, two-tone-plus-light cel shading, and the strokes lightly.

    python3.11 engine/animals/fur_styles.py alaskan_husky

Reads engine/out/<id>/blockout.blend; writes fur-options.png and the stroke map beside it.
"""
import json, os, sys, math, random
import bpy, bmesh
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import views, coats, fur, blockout, coat as coat_regions

COAT = {"id": "grey_white_heart", "coat": "grey", "points": "white", "heart": "white",
        "pads": "pink", "nose": "black", "eyes": ["blue", "brown"]}


# ---------- where the fur is and which way it lies ----------

def region_of(c, n, P, k, H, D):
    sh_y = P["withers"][1] + 0.03 * k
    cr_y = P["croup"][1] - 0.04 * k
    tail = [Vector(P[x]) for x in ("tail0", "tail1", "tail2", "tail3", "tail4")]
    if min(fur._seg_dist(c, tail[i], tail[i + 1])[0] for i in range(4)) < 0.075 * k and c.y < cr_y + 0.06 * k and c.z > H - 0.06 * k:
        return "tail"
    if sh_y - 0.08 * k < c.y < sh_y + 0.085 * k and c.z > H - 0.16 * k:
        return "ruff"
    if c.y < cr_y + 0.12 * k and 0.17 * k < c.z < H - 0.08 * k and n.y < -0.15 and abs(c.x) > 0.025 * k:
        return "pants"
    if c.y > sh_y + 0.04 * k:
        return "head"
    if c.z < H - D and (abs(c.y - P["elbow"][1]) < 0.09 * k or abs(c.y - P["stifle"][1]) < 0.12 * k):
        return "legs"
    return "body"


def flow_at(c, n, P, k, H, D):
    """(unit direction along the coat, lift, length, region) of the fur at c."""
    reg = region_of(c, n, P, k, H, D)
    flow, lift, L, W = fur.direction(reg, c, n, P, k, H, D)
    if flow is None:
        tail = [Vector(P[x]) for x in ("tail0", "tail1", "tail2", "tail3", "tail4")]
        i = min(range(4), key=lambda i: fur._seg_dist(c, tail[i], tail[i + 1])[0])
        flow = (tail[i + 1] - tail[i]).normalized()
    t = flow - n * flow.dot(n)
    if t.length < 1e-4:
        t = Vector((0, -1, 0)) - n * (-n.y)
    return t.normalized(), lift, L, reg


OUTLINE = ("ruff", "tail", "pants")      # where fur makes the outline (plus leg backs, cheeks, belly)


def outline_site(reg, c, n, P, k, H):
    if reg in OUTLINE:
        return True
    if reg == "legs" and n.y < -0.3:
        return True
    if reg == "head" and c.z < P["stop"][2] + 0.02 * k and c.y < P["stop"][1] - 0.03 * k:
        return True
    if reg == "body" and n.z < -0.45:
        return True                         # the belly line
    return False


# ---------- 1: the stroke map ----------

def unwrap(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")


def stroke_map(me, P, k, H, D, path, size=2048, seed=5):
    """Strokes painted in UV space along the fur: dark ones (the shadows between clumps) and fewer
    light ones (the tops of the clumps), on a neutral 0.5 grey."""
    rnd = random.Random(seed)
    S = 2
    im = Image.new("L", (size * S, size * S), 128)
    d = ImageDraw.Draw(im)
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    tris = [t for t in me.loop_triangles if me.polygons[t.polygon_index].material_index == 0]
    areas = [t.area for t in tris]
    total = sum(areas)
    cum, acc = [], 0.0
    for a in areas:
        acc += a
        cum.append(acc)
    import bisect

    def stroke(value, count, wpx, lmul):
        for _ in range(count):
            t = tris[min(bisect.bisect_left(cum, rnd.uniform(0, total)), len(tris) - 1)]
            vs = [Vector(me.vertices[i].co) for i in t.vertices]
            us = [Vector(uvl[l].uv) for l in t.loops]
            a_, b_ = rnd.random(), rnd.random()
            if a_ + b_ > 1:
                a_, b_ = 1 - a_, 1 - b_
            c = vs[0] + (vs[1] - vs[0]) * a_ + (vs[2] - vs[0]) * b_
            u = us[0] + (us[1] - us[0]) * a_ + (us[2] - us[0]) * b_
            n = Vector(t.normal)
            dirv, lift, L, reg = flow_at(c, n, P, k, H, D)
            ang = rnd.uniform(-0.18, 0.18)
            dirv = (dirv * math.cos(ang) + n.cross(dirv) * math.sin(ang)).normalized()
            # 3D direction to UV direction through this triangle
            e1, e2 = vs[1] - vs[0], vs[2] - vs[0]
            g11, g12, g22 = e1.dot(e1), e1.dot(e2), e2.dot(e2)
            det = g11 * g22 - g12 * g12
            if abs(det) < 1e-14:
                continue
            r1, r2 = dirv.dot(e1), dirv.dot(e2)
            ca, cb = (g22 * r1 - g12 * r2) / det, (g11 * r2 - g12 * r1) / det
            du = (us[1] - us[0]) * ca + (us[2] - us[0]) * cb
            length = L * k * lmul * rnd.uniform(0.6, 1.1)
            p0 = Vector((u.x * size * S, (1 - u.y) * size * S))
            p1 = p0 + Vector((du.x, -du.y)) * size * S * length
            seg = p1 - p0
            if seg.length < 2 or seg.length > size * S * 0.08:
                continue
            side = Vector((-seg.y, seg.x)).normalized() * wpx * S / 2
            d.polygon([tuple(p0 - side), tuple(p0 + side), tuple(p1)], fill=value)

    stroke(48, 26000, 5.0, 0.55)            # shadows between clumps
    stroke(200, 11000, 3.5, 0.45)           # tops of clumps
    im = im.resize((size, size), Image.LANCZOS)
    im.save(path)
    return path


def modulated(base_mat, img, sun_dir, contrast=0.55, cel=False):
    """The coat material with the stroke map laid over it: strongest where light turns to shadow and
    toward the outline. cel: flat stepped shading (unlit emission) instead of the Principled BSDF."""
    m = base_mat.copy()
    m.name = base_mat.name + ("_cel" if cel else "_strokes")
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    src = b.inputs["Base Color"].links[0].from_socket if b.inputs["Base Color"].links else None
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.image.colorspace_settings.name = "Non-Color"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0])
    dot.inputs[1].default_value = sun_dir
    ndl = dot.outputs["Value"]
    M = coats.math
    band = M(nt, "SUBTRACT", 1.0, M(nt, "DIVIDE", M(nt, "ABSOLUTE", M(nt, "SUBTRACT", ndl, 0.15)), 0.55))
    band = M(nt, "MAXIMUM", band, 0.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    edge = lw.outputs["Facing"]
    f = M(nt, "ADD", 0.22, M(nt, "MULTIPLY", M(nt, "MAXIMUM", band, edge), 0.78))
    v = M(nt, "SUBTRACT", tex.outputs["Color"] if False else M(nt, "ADD", tex.outputs["Color"], 0.0), 0.5)
    scale = M(nt, "ADD", 1.0, M(nt, "MULTIPLY", M(nt, "MULTIPLY", v, f), 2 * contrast))
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    if src is not None:
        nt.links.new(src, mul.inputs[6])
    else:
        mul.inputs[6].default_value = b.inputs["Base Color"].default_value
    comb = nt.nodes.new("ShaderNodeCombineColor")
    for ch in ("Red", "Green", "Blue"):
        nt.links.new(scale, comb.inputs[ch])
    nt.links.new(comb.outputs["Color"], mul.inputs[7])
    col = mul.outputs[2]
    if not cel:
        nt.links.new(col, b.inputs["Base Color"])
        return m
    # cel: three flat tones from the light, plus a cool shadow, unlit
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.5, 0.52, 0.62, 1)
    els[1].position, els[1].color = 0.35, (0.8, 0.8, 0.84, 1)
    e = els.new(0.62)
    e.color = (1.0, 0.98, 0.95, 1)
    nt.links.new(M(nt, "MULTIPLY", M(nt, "ADD", ndl, 1.0), 0.5), ramp.inputs["Fac"])
    tone = nt.nodes.new("ShaderNodeMix")
    tone.data_type = "RGBA"
    tone.blend_type = "MULTIPLY"
    tone.inputs["Factor"].default_value = 1.0
    nt.links.new(col, tone.inputs[6])
    nt.links.new(ramp.outputs["Color"], tone.inputs[7])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(tone.outputs[2], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    if "Alpha" in [l.to_socket.name for l in b.inputs["Alpha"].links] or b.inputs["Alpha"].links:
        mixs = nt.nodes.new("ShaderNodeMixShader")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(b.inputs["Alpha"].links[0].from_socket, mixs.inputs["Fac"])
        nt.links.new(tr.outputs[0], mixs.inputs[1])
        nt.links.new(em.outputs[0], mixs.inputs[2])
        out_sock = mixs.outputs[0]
    else:
        out_sock = em.outputs[0]
    nt.links.new(out_sock, nt.nodes["Material Output"].inputs["Surface"])
    return m


# ---------- 2: fins with a hard fringe ----------

def fringe_texture(path, w=256, h=64, seed=9):
    """A solid base with sharp, uneven teeth along the top: a drawn fur edge, cut-out alpha."""
    rnd = random.Random(seed)
    S = 4
    im = Image.new("RGBA", (w * S, h * S), (255, 255, 255, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, int(h * S * 0.55), w * S, h * S], fill=(255, 255, 255, 255))
    x = 0.0
    while x < w * S:
        tw = rnd.uniform(0.05, 0.11) * w * S
        th = rnd.uniform(0.2, 0.42) * h * S
        lean = rnd.uniform(0.15, 0.45) * tw
        base = h * S * 0.6
        d.polygon([(x, base), (x + tw, base), (x + tw * 0.5 + lean, base - th)], fill=(255, 255, 255, 255))
        x += tw * rnd.uniform(0.55, 0.85)
    im = im.resize((w, h), Image.LANCZOS)
    im.save(path)
    return path


def fins(body_me, P, k, H, D, seed=3):
    rnd = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()
    rl = bm.verts.layers.float_vector.new("root")
    rnl = bm.verts.layers.float_vector.new("rootn")
    faces = [p for p in body_me.polygons if p.material_index == 0 and p.center.x > 0.004 * k]
    pool = []
    for p in faces:
        c, n = Vector(p.center), Vector(p.normal)
        reg = region_of(c, n, P, k, H, D)
        if outline_site(reg, c, n, P, k, H):
            pool.append((p, p.area))
    total = sum(a for _, a in pool)
    for _ in range(260):
        x = rnd.uniform(0, total)
        for p, a in pool:
            x -= a
            if x <= 0:
                break
        vs = [Vector(body_me.vertices[i].co) for i in p.vertices]
        wts = [rnd.random() for _ in vs]
        s = sum(wts)
        c = sum((v * (wi / s) for v, wi in zip(vs, wts)), Vector())
        n = Vector(p.normal)
        t, lift, L, reg = flow_at(c, n, P, k, H, D)
        Lb = 0.05 * k * rnd.uniform(0.8, 1.2)
        hgt = (0.02 if reg in ("ruff", "tail", "pants") else 0.013) * k * rnd.uniform(0.8, 1.2)
        r0 = c - n * 0.004 * k
        up = (n * math.cos(0.85) + t * math.sin(0.85)).normalized()      # lying back along the fur
        co = (r0 - t * Lb / 2, r0 + t * Lb / 2, r0 + t * Lb / 2 + up * hgt, r0 - t * Lb / 2 + up * hgt)
        vv = [bm.verts.new(q) for q in co]
        for v in vv:
            v[rl] = c
            v[rnl] = n
        f = bm.faces.new(vv)
        for loop, (u_, v_) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
            loop[uv].uv = (u_, v_)
    return bm


# ---------- 3: tufts shaped into the outline ----------

def tufts(body_me, P, R, k, H, D, seed=4, swell=0.8):
    rnd = random.Random(seed)
    mb = bpy.data.metaballs.new("tufts")
    mb.resolution = mb.render_resolution = 0.006
    mo = bpy.data.objects.new("tufts_meta", mb)
    bpy.context.scene.collection.objects.link(mo)
    faces = [p for p in body_me.polygons if p.material_index == 0 and p.center.x > 0.004 * k]
    pool = []
    for p in faces:
        c, n = Vector(p.center), Vector(p.normal)
        reg = region_of(c, n, P, k, H, D)
        if outline_site(reg, c, n, P, k, H):
            pool.append((p, p.area))
    total = sum(a for _, a in pool)
    for _ in range(170):
        x = rnd.uniform(0, total)
        for p, a in pool:
            x -= a
            if x <= 0:
                break
        c, n = Vector(p.center), Vector(p.normal)
        t, lift, L, reg = flow_at(c, n, P, k, H, D)
        big = reg in ("ruff", "tail", "pants")
        length = (0.05 if big else 0.032) * k * rnd.uniform(0.8, 1.2)
        dirv = (t * math.cos(0.55) + n * math.sin(0.55)).normalized()
        r0 = (0.017 if big else 0.012) * k
        for i in range(4):                     # a tapered chain: a pointed lobe of fur
            q = c - n * 0.008 * k + dirv * length * i / 3
            e = mb.elements.new(type="BALL")
            e.co = q
            e.radius = r0 * (1 - 0.7 * i / 3) / blockout.VIS * swell
    dg = bpy.context.evaluated_depsgraph_get()
    raw = bpy.data.meshes.new_from_object(mo.evaluated_get(dg))
    bpy.data.objects.remove(mo)
    tmp = bpy.data.objects.new("tmp", raw)
    bpy.context.scene.collection.objects.link(tmp)
    dmod = tmp.modifiers.new("Decimate", "DECIMATE")
    dmod.ratio = 0.045
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    bpy.data.objects.remove(tmp)
    bm = bmesh.new()
    bm.from_mesh(me)
    # colour the tufts like the coat they grow from: each takes the nearest coat point's place and normal
    from mathutils.bvhtree import BVHTree
    src = bmesh.new()
    src.from_mesh(body_me)
    bmesh.ops.delete(src, geom=[f for f in src.faces if f.material_index != 0], context="FACES")
    tree = BVHTree.FromBMesh(src)
    rl = bm.verts.layers.float_vector.new("root")
    rnl = bm.verts.layers.float_vector.new("rootn")
    for v in bm.verts:
        hit = tree.find_nearest(v.co)
        if hit[0] is not None:
            v[rl] = hit[0]
            v[rnl] = hit[1]
    src.free()
    return bm


def make_part(name, bm, mat, parent, smooth=True):
    me = bpy.data.meshes.new(name)
    ob = blockout.mirrored(name, me, bm)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    ob.parent = parent
    return ob, me


# ---------- the comparison ----------

def main():
    sid = sys.argv[1]
    S = json.load(open(os.path.join(HERE, "..", "subjects", "animals", sid + ".json")))
    C = S["coat"]["colours"]
    out = os.path.join(HERE, "..", "out", sid)
    vd = os.path.join(out, "fur-options")
    os.makedirs(vd, exist_ok=True)
    coats.HP.update(json.load(open(os.path.join(out, "coat_params.json"))))
    sc, cam = views.setup(os.path.abspath(os.path.join(out, "blockout.blend")))
    sc.cycles.samples = 24
    P, R, E, F = blockout.skeleton(S)
    k = S["body"]["withers_height"]["base"] / 0.62
    H = S["body"]["withers_height"]["base"]
    D = H * S["body"]["chest_depth_to_height"]["base"]
    body = [o for o in sc.objects if o.name.endswith("_blockout")][0]
    jaw = [o for o in sc.objects if o.name.endswith("_jaw")][0]
    for o in [body] + list(body.children):
        o.hide_render = True
    bpy.context.view_layer.update()
    sun = [o for o in sc.objects if o.name == "sun"][0]
    sun_dir = (sun.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()

    # 1: unwrap and paint the strokes
    unwrap(body)
    smap = bpy.data.images.load(stroke_map(body.data, P, k, H, D, os.path.join(out, "fur_strokes.png")))
    smap.pack()

    # the dog in this coat, without fur cards or harness
    d, parts = coats.dress(sc, body, jaw, COAT, C, seed=2.0, furred=False)
    base = coats.coat_material(COAT, C, 2.0, coats.HP.get("heart"))
    mats = {"strokes": modulated(base, smap, sun_dir), "cel": modulated(base, smap, sun_dir, contrast=0.3, cel=True)}
    djaw = [o for o in parts if o.name.startswith(jaw.name)][0]

    # 2: fins
    fimg = bpy.data.images.load(fringe_texture(os.path.join(out, "fur_fringe.png")))
    fimg.pack()
    fin_mat = mats["strokes"].copy()
    fin_mat.name = "fins"
    fnt = fin_mat.node_tree
    ftx = fnt.nodes.new("ShaderNodeTexImage")
    ftx.image = fimg
    fb = fnt.nodes["Principled BSDF"]
    fnt.links.new(ftx.outputs["Alpha"], fb.inputs["Alpha"])
    # lit like the coat beside them, not like a card turned away from the sun
    if fb.inputs["Base Color"].links:
        fnt.links.new(fb.inputs["Base Color"].links[0].from_socket, fb.inputs["Emission Color"])
    fb.inputs["Emission Strength"].default_value = 0.45
    fin_ob, fin_me = make_part("fins", fins(body.data, P, k, H, D), fin_mat, d, smooth=False)
    coat_regions.write(fin_me, P, R, H, D, k)

    # 3: tufts with cel shading
    tuft_ob, tuft_me = make_part("tufts", tufts(body.data, P, R, k, H, D), mats["cel"], d)
    coat_regions.write(tuft_me, P, R, H, D, k)

    def setup_option(opt):
        mat = mats["cel"] if opt == 3 else mats["strokes"]
        for o in (d, djaw):
            o.material_slots[0].link = "OBJECT"
            o.material_slots[0].material = mat
        fin_ob.hide_render = opt != 2
        tuft_ob.hide_render = opt != 3

    shots = (("side", (1.25, 0.55, 0.8), (0, -0.02, 0.48), 40),
             ("rear", (0.45, -1.35, 1.0), (0, -0.05, 0.45), 40),
             ("sled camera", (0.25, -3.0, 1.8), (0, 0.2, 0.35), 35))
    names = {1: "1. Painted strokes (UV)", 2: "2. Strokes + drawn fur edge", 3: "3. Fur shaped into the outline, cel shading"}
    font = ImageFont.load_default()
    grid = Image.new("RGB", (3 * 410, 3 * 432), (255, 255, 255))
    for row, opt in enumerate((1, 2, 3)):
        setup_option(opt)
        for col, (nm, pos, tgt, lens) in enumerate(shots):
            cam.data.type = "PERSP"
            cam.data.lens = lens
            views.look(cam, pos, tgt)
            f = os.path.join(vd, f"option{opt}-{nm.replace(' ', '-')}.png")
            views.render(sc, f, 400, 400)
            grid.paste(Image.open(f).convert("RGB"), (col * 410, row * 432 + 26))
        ImageDraw.Draw(grid).text((6, row * 432 + 8), names[opt] + "  (grey and white, heart; side / rear / sled camera)", fill=(20, 20, 20), font=font)
    grid.save(os.path.join(out, "fur-options.png"))
    tri = {n: sum(len(p.vertices) - 2 for p in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
           for n, o in (("fins", fin_ob), ("tufts", tuft_ob))}
    print(json.dumps(tri))
    print(os.path.join(out, "fur-options.png"))


if __name__ == "__main__":
    main()
