"""Components 5, 6 and 7: geometry builder, materials, lighting and render passes (Blender).

build_and_render(params, plant, out_exr) turns a grown plant graph into Blender geometry,
lights it, and renders one multilayer EXR with the passes the style layer needs:
Combined, Diffuse Color (albedo), Diffuse Direct (light), Ambient Occlusion, Normal,
Depth, Object Index (one id per part, for edges) and Material Index (part type).

Part types (material pass_index): 1 leaf, 2 stem/petiole, 3 petal, 4 calyx/spur/fruit,
5 pot, 6 soil.
"""
import math
import random
from pathlib import Path

import bpy
import bmesh
import numpy as np

PART = {"leaf": 1, "stem": 2, "petal": 3, "calyx": 4, "pot": 5, "soil": 6, "support": 7, "fruit": 4}
UP = np.array([0.0, 0.0, 1.0])


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def frame_from(normal, hint):
    z = unit(normal)
    x = np.asarray(hint, float) - z * np.dot(hint, z)
    if np.linalg.norm(x) < 1e-6:
        x = np.cross(z, [0, 1, 0]) if abs(z[1]) < .9 else np.cross(z, [1, 0, 0])
    x = unit(x)
    y = np.cross(z, x)
    return x, y, z


# --------------------------------------------------------------------------- materials
def _material(name, part, rough=0.55, sss=0.0, sheen=0.0, backface=None, veins=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.pass_index = PART[part]
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "col"
    attr.attribute_type = "GEOMETRY"
    col_out = attr.outputs["Color"]
    if veins is not None:  # (texture path, vein colour sRGB, strength)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(veins[0]))
        tex.image.colorspace_settings.name = "Non-Color"
        uvn = nt.nodes.new("ShaderNodeUVMap")
        uvn.uv_map = "UVMap"
        nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
        fac = nt.nodes.new("ShaderNodeMath")
        fac.operation = "MULTIPLY"
        fac.inputs[1].default_value = veins[2]
        nt.links.new(tex.outputs["Color"], fac.inputs[0])
        vm = nt.nodes.new("ShaderNodeMix")
        vm.data_type = "RGBA"
        nt.links.new(fac.outputs[0], vm.inputs["Factor"])
        nt.links.new(col_out, vm.inputs[6])
        vm.inputs[7].default_value = (*[c ** 2.2 for c in veins[1]], 1)
        col_out = vm.outputs[2]
    if backface is not None:  # leaf undersides are paler
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        fac = nt.nodes.new("ShaderNodeMath")
        fac.operation = "MULTIPLY"
        fac.inputs[1].default_value = 0.55  # underside: paler, but the veins still show
        nt.links.new(geo.outputs["Backfacing"], fac.inputs[0])
        nt.links.new(fac.outputs[0], mix.inputs["Factor"])
        nt.links.new(col_out, mix.inputs[6])
        mix.inputs[7].default_value = (*[c ** 2.2 for c in backface], 1)
        col_out = mix.outputs[2]
    nt.links.new(col_out, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    if sss:
        bsdf.inputs["Subsurface Weight"].default_value = sss
    if sheen:
        bsdf.inputs["Sheen Weight"].default_value = sheen
    return m


def _mesh_object(name, verts, faces, colours, material, index, smooth=True, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(verts, np.float32).reshape(-1, 3), [], faces)
    me.update()
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        vi = np.empty(len(me.loops), dtype=np.int32)
        me.loops.foreach_get("vertex_index", vi)
        uv = np.asarray(uvs, np.float32)[vi]
        layer.data.foreach_set("uv", uv.ravel())
    attr = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    lin = np.clip(np.asarray(colours, float), 0, 1) ** 2.2  # schema colours are sRGB; shading is linear
    flat = np.concatenate([lin, np.ones((len(lin), 1))], axis=1).ravel()
    attr.data.foreach_set("color", flat)
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(material)
    ob.pass_index = index
    bpy.context.scene.collection.objects.link(ob)
    return ob


# --------------------------------------------------------------------------- stems
def _tube(name, pts, radii, colour_fn, material, index, sides=10):
    pts = np.asarray(pts, float)
    n = len(pts)
    if n < 2:
        return None
    verts, cols, faces = [], [], []
    prev_x = None
    for i in range(n):
        t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        if prev_x is None:
            x = np.cross(t, UP)
            if np.linalg.norm(x) < 1e-6:
                x = np.array([1.0, 0, 0])
        else:
            x = prev_x - t * np.dot(prev_x, t)  # parallel transport, no twisting
        x = unit(x)
        y = np.cross(t, x)
        prev_x = x
        for s in range(sides):
            a = 2 * math.pi * s / sides
            verts.append(pts[i] + (x * math.cos(a) + y * math.sin(a)) * radii[i])
            cols.append(colour_fn(i / (n - 1), a))
    for i in range(n - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    # close the tip
    verts.append(pts[-1] + unit(pts[-1] - pts[-2]) * radii[-1] * 0.6)
    cols.append(cols[-1])
    tip = len(verts) - 1
    for s in range(sides):
        faces.append(((n - 1) * sides + s, (n - 1) * sides + (s + 1) % sides, tip))
    return _mesh_object(name, verts, faces, cols, material, index)


def _resample(pts, step):
    pts = np.asarray(pts, float)
    out = [pts[0]]
    for a, b in zip(pts[:-1], pts[1:]):
        L = np.linalg.norm(b - a)
        k = max(1, int(L / step))
        for j in range(1, k + 1):
            out.append(a + (b - a) * j / k)
    return np.array(out)


def _catmull(pts, per=4):
    pts = np.asarray(pts, float)
    if len(pts) < 3:
        return pts
    P = np.vstack([pts[0] * 2 - pts[1], pts, pts[-1] * 2 - pts[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for j in range(per):
            t = j / per
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return np.array(out)


def _bezier(p0, p1, p2, p3, n=12):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append(u ** 3 * p0 + 3 * u * u * t * p1 + 3 * u * t * t * p2 + t ** 3 * p3)
    return np.array(out)


# --------------------------------------------------------------------------- leaves
UV_SCALE = 2.3  # leaf local coords (cm) / (UV_SCALE * radius) + 0.5 -> texture space; hub at the centre


def vein_texture(path, nveins, seed=11, size=2048):
    """Palmate-radiate vein pattern of a peltate leaf, drawn once per subject: main veins
    from the hub, forking twice toward the margin, tapering and fading."""
    from PIL import Image, ImageDraw, ImageFilter
    if path.exists():
        return path
    rng = random.Random(seed)
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    c = size / 2
    R = size / UV_SCALE  # one leaf radius in pixels
    reach = R * 1.0
    def vein(x, y, ang, length, w0, w1, depth):
        pts = [(x, y)]
        n = 24
        bend = rng.uniform(-.12, .12)
        for i in range(1, n + 1):
            t = i / n
            a = ang + bend * t
            pts.append((pts[-1][0] + math.cos(a) * length / n, pts[-1][1] + math.sin(a) * length / n))
        for i in range(n):
            w = w0 + (w1 - w0) * i / n
            d.line([pts[i], pts[i + 1]], fill=int(255 * (1 - 0.35 * i / n) * (1 if depth == 0 else .8)), width=max(1, int(w)))
        if depth < 2:
            fx, fy = pts[int(n * .99)]
            for s in (-1, 1):
                vein(fx, fy, ang + bend + s * rng.uniform(.16, .26), length * rng.uniform(.42, .52), w1 * 1.0, max(1.0, w1 * .45), depth + 1)
    for k in range(nveins):
        ang = 2 * math.pi * k / nveins
        vein(c, c, ang, reach * 0.52, size * 0.0075, size * 0.0038, 0)
    im = im.filter(ImageFilter.GaussianBlur(size / 1400))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path

def pinnate_vein_texture(path, n_lateral=6, size=1024, seed=5):
    """Pinnate venation for any blade built with blade(): u runs base->tip along the midrib
    (image x), v across (image y, midrib at 0.5). Laterals leave the midrib at about 40
    degrees, curve toward the tip and fade before the margin (brochidodromous)."""
    from PIL import Image, ImageDraw, ImageFilter
    if path.exists():
        return path
    rng = random.Random(seed)
    im = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(im)
    c = size / 2
    d.line([(0, c), (size * 0.97, c)], fill=255, width=max(2, size // 90))
    for i in range(n_lateral):
        t0 = 0.08 + 0.8 * i / max(1, n_lateral - 1) * 0.92 + rng.uniform(-.02, .02)
        hw = math.sin(math.pi * min(.98, t0 + .1)) ** .8 * 0.42  # reach toward the margin
        for side in (-1, 1):
            pts = []
            n = 20
            for k in range(n + 1):
                f = k / n
                x = t0 + f * (0.10 + 0.18 * f)  # sweeps forward and curves toward the tip
                y = 0.5 + side * hw * math.sin(f * math.pi / 2) * 0.92
                pts.append((x * size, y * size))
            for k in range(n):
                d.line([pts[k], pts[k + 1]], fill=int(200 * (1 - 0.6 * k / n)), width=max(1, int(size / 260 * (1 - .5 * k / n))))
    im = im.filter(ImageFilter.GaussianBlur(size / 900))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path


def blade(base, direction, normal, length, width, half_width, colour_fn, n_t=16, n_s=8,
          fold=0.0, arch=0.0, twist=0.0, curl=0.0):
    """A generic flat organ (leaflet, stipule, petal, moss leaf) in world space.
    half_width(t) -> half width as a fraction of width at t in [0,1] along the length (may
    return (left, right) for an asymmetric blade). fold: V-fold along the midrib (fraction of
    width risen at the margin); arch: midrib bends toward the normal (fraction of length, + up);
    twist: radians of twist from base to tip; curl: margin rolls toward the normal.
    Returns verts, faces, colours, uvs (u along the midrib, v across)."""
    base = np.asarray(base, float)
    x = unit(direction)
    z = unit(np.asarray(normal, float) - x * np.dot(normal, x))
    y = np.cross(z, x)
    verts, cols, uvs = [], [], []
    pos = np.zeros(3)
    for i in range(n_t + 1):
        t = i / n_t
        hw = half_width(t)
        hl, hr = (hw, hw) if not isinstance(hw, tuple) else hw
        ang = arch * math.pi * t  # midrib curvature
        if i:
            pos = pos + np.array([math.cos(ang), 0.0, math.sin(ang)]) * length / n_t
        tw = twist * t
        for j in range(n_s + 1):
            s_ = j / n_s * 2 - 1
            w = (hl if s_ < 0 else hr) * width * abs(s_)
            lift = fold * width * abs(s_) + curl * width * s_ * s_
            off = np.array([0.0, math.copysign(w, s_), lift])
            off = np.array([off[0], off[1] * math.cos(tw) - off[2] * math.sin(tw), off[1] * math.sin(tw) + off[2] * math.cos(tw)])
            p = pos + np.array([-math.sin(ang) * off[2], off[1], math.cos(ang) * off[2]])
            verts.append(base + x * p[0] + y * p[1] + z * p[2])
            cols.append(colour_fn(t, s_))
            uvs.append((t, 0.5 + math.copysign(w, s_) / max(width, 1e-6)))  # half_width peaks at 0.5
    faces = [(i * (n_s + 1) + j, (i + 1) * (n_s + 1) + j, (i + 1) * (n_s + 1) + j + 1, i * (n_s + 1) + j + 1)
             for i in range(n_t) for j in range(n_s)]
    return verts, faces, cols, uvs


def mesh_fast(name, V, F, C, material, index, smooth=True):
    """Build a large mesh straight from numpy arrays (V: n x 3, F: m x 4 quads, C: n x 3 sRGB)."""
    V = np.asarray(V, np.float32)
    F = np.asarray(F, np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(F), 4, dtype=np.int32))
    me.update()
    a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    lin = np.clip(np.asarray(C, np.float32), 0, 1) ** 2.2
    a.data.foreach_set("color", np.concatenate([lin, np.ones((len(lin), 1), np.float32)], 1).ravel())
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(material)
    ob.pass_index = index
    bpy.context.scene.collection.objects.link(ob)
    return ob


class MeshBatch:
    """Collects many small parts into one Blender object (one object index), for speed.
    Parts are kept as compact numpy chunks: a big scene holds millions of vertices."""

    def __init__(self):
        self.v, self.c, self.uv, self.f = [], [], [], []
        self.n = 0

    def add(self, verts, faces, cols, uvs=None):
        if len(verts) == 0:
            return
        V = np.asarray(verts, np.float32).reshape(-1, 3)
        self.v.append(V)
        self.c.append(np.asarray(cols, np.float32).reshape(-1, 3))
        self.uv.append(np.asarray(uvs, np.float32).reshape(-1, 2) if uvs is not None else np.full((len(V), 2), 0.5, np.float32))
        o = self.n
        self.f += [tuple(int(i) + o for i in fc) for fc in faces]
        self.n += len(V)

    def emit(self, name, material, index, smooth=True):
        if not self.n:
            return None
        V, C, UV = np.concatenate(self.v), np.concatenate(self.c), np.concatenate(self.uv)
        self.v = self.c = self.uv = None
        return _mesh_object(name, V, self.f, C, material, index, smooth=smooth, uvs=UV)


def tube_geometry(pts, radii, colour_fn, sides=8, cap=True):
    """Tube as raw geometry (for batching)."""
    pts = np.asarray(pts, float)
    n = len(pts)
    verts, cols, faces = [], [], []
    if n < 2:
        return verts, faces, cols
    prev_x = None
    for i in range(n):
        t = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
        x = np.cross(t, UP) if prev_x is None else prev_x - t * np.dot(prev_x, t)
        if np.linalg.norm(x) < 1e-6:
            x = np.cross(t, [1.0, 0, 0])
        x = unit(x)
        y = np.cross(t, x)
        prev_x = x
        r = radii[i] if hasattr(radii, "__len__") else radii
        for s in range(sides):
            a = 2 * math.pi * s / sides
            verts.append(pts[i] + (x * math.cos(a) + y * math.sin(a)) * r)
            cols.append(colour_fn(i / (n - 1), a))
    for i in range(n - 1):
        for s in range(sides):
            a, b = i * sides + s, i * sides + (s + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    if cap:
        verts.append(pts[-1] + unit(pts[-1] - pts[-2]) * (radii[-1] if hasattr(radii, "__len__") else radii) * 0.6)
        cols.append(cols[-1])
        tip = len(verts) - 1
        for s in range(sides):
            faces.append(((n - 1) * sides + s, (n - 1) * sides + (s + 1) % sides, tip))
    return verts, faces, cols


def _leaf(P, leaf, idx, mat, rng):
    L = P["leaf"]
    D = leaf["diameter"]
    r = D / 2
    attach = np.array(leaf["attach"])
    spin = math.radians(leaf["spin"])
    x, y, z = frame_from(leaf["normal"], [math.cos(spin), math.sin(spin), 0])
    off = L["attachment_offset"] * D
    centre_local = np.array([-off, 0.0])  # the petiole joins off-centre: the blade's centre lies beside it
    nveins = L["main_veins"]
    vphase = 0.0  # the vein texture fixes the vein angles; the leaf's spin rotates the whole blade
    per = 16  # mesh rays per vein sector; one ray lies exactly on each vein
    NR, NS = 18, nveins * per
    vein_angles = [vphase + 2 * math.pi * k / nveins for k in range(nveins)]
    cup = L["cup"] * D
    wav = rng.uniform(0, 6.28)
    sen = leaf["senescence"]
    dead = leaf.get("dead", False)
    young = 1 - min(1, leaf["age"] / 10)
    base = np.array(L["colour_top"]) * (1 - young) + np.array(L["colour_young"]) * young
    base = base * (1 - sen) + np.array(L["colour_senescent"]) * sen
    if dead:
        base = np.array(L.get("colour_dead", [0.47, 0.33, 0.18]))
    base = base * rng.uniform(.92, 1.06)
    verts, cols, uvs = [], [], []

    def outline(th):  # softly angled at the vein endings, sinuate between
        bump = max(math.cos((th - a)) for a in vein_angles) ** 14
        return r * (1 + 0.022 * bump - 0.01 + 0.02 * math.sin(3 * th + wav))

    hub = np.zeros(2)
    for i in range(NR + 1):
        rho = i / NR
        for j in range(NS):
            th = vphase + 2 * math.pi * j / NS
            R = outline(th)
            edge = centre_local + np.array([math.cos(th), math.sin(th)]) * R
            p2 = hub + (edge - hub) * rho  # rays run from the petiole join (hub) to the margin
            pr = np.linalg.norm(p2 - hub) / r
            h = cup * pr * pr - cup * 0.15 * pr ** 4 + 0.03 * D * pr ** 2 * math.sin(2 * th + wav) * (0.5 + sen)
            if sen > 0:  # old leaves cup and curl at the edge
                h += 0.06 * D * sen * pr ** 3
            if dead:  # frost-killed: the shrivelled blade crinkles and rolls in at the margin
                h += 0.16 * D * pr ** 3 + 0.05 * D * pr * math.sin(7 * th + wav)
            verts.append(attach + x * p2[0] + y * p2[1] + z * h)
            uvs.append((p2[0] / (UV_SCALE * r) + 0.5, p2[1] / (UV_SCALE * r) + 0.5))
            # gentle tonal variation: slightly darker at the hub, lighter toward the margin
            c = base * (0.9 + 0.12 * pr) * (1 + 0.04 * math.sin(5 * th + wav * 2))
            if sen > .3 and not dead:  # scattered yellow-brown blotches on old leaves
                if math.sin(th * 7 + wav) * math.cos(pr * 9 + wav) > .82:
                    c = c * .5 + np.array([.62, .45, .2]) * .5
            cols.append(np.clip(c, 0, 1))
    faces = []
    for i in range(NR):
        for j in range(NS):
            a = i * NS + j
            b = i * NS + (j + 1) % NS
            faces.append((a, a + NS, b + NS, b))  # wound so the normal points out of the upper surface
    return _mesh_object(f"leaf{idx}", verts, faces, cols, mat, idx, uvs=uvs)


def _petiole(leaf, idx, mat):
    b = np.array(leaf["base"])
    a = np.array(leaf["attach"])
    sd = np.array(leaf["start_dir"])
    L = np.linalg.norm(a - b)
    pts = _bezier(b, b + sd * L * 0.45, a - np.array(leaf["normal"]) * L * 0.35, a - np.array(leaf["normal"]) * 0.15, 14)
    rad = np.linspace(0.13, 0.09, len(pts)) * (0.7 + 0.3 * min(1, leaf["diameter"] / 7))
    col = lambda t, a_: (np.array([0.42, 0.31, 0.18]) if leaf.get("dead") else
                         np.array([0.50, 0.66, 0.35]) * (1 - leaf["senescence"] * .4) + np.array([.15, .02, .02]) * (1 - t) * .4)
    return _tube(f"petiole{idx}", pts, rad, col, mat, idx, sides=8)


def _apex(ap, idx, leaf_mat, stem_mat, dead=False):
    at = np.array(ap["at"])
    t = unit(ap["tangent"])
    # upturned tip: the stem bends up into a short hook carrying the folded youngest leaf
    up_dir = unit(t * 0.4 + UP * 0.9)
    tip = at + up_dir * 1.4
    pts = _bezier(at, at + t * 0.6, tip - up_dir * 0.5, tip, 10)
    tipc = np.array([0.40, 0.30, 0.17]) if dead else np.array([0.55, 0.70, 0.38])
    if dead:
        up_dir = unit(t * 0.9 - UP * 0.3)  # a dead tip no longer turns up: it flops
        tip = at + up_dir * 1.2
        pts = _bezier(at, at + t * 0.5, tip - up_dir * 0.4, tip, 10)
    _tube(f"apex{idx}", pts, np.linspace(0.13, 0.07, len(pts)), lambda s, a: tipc, stem_mat, idx, sides=8)
    # folded leaf: a half-closed small blade
    d = ap["leaf_diameter"]
    verts, cols = [], []
    x, y, z = frame_from(unit(UP + t * .3), t)
    NR, NS = 6, 24
    for i in range(NR + 1):
        rho = i / NR
        for j in range(NS):
            th = 2 * math.pi * j / NS
            px, py = math.cos(th) * rho * d / 2, math.sin(th) * rho * d / 2
            fold = abs(py) * 0.9  # folded along the midline like a taco
            verts.append(tip + x * px + y * py * 0.45 + z * fold)
            cols.append((np.array([0.40, 0.29, 0.16]) if dead else np.array([0.58, 0.74, 0.40])) * (0.92 + .1 * rho))
    faces = [(i * NS + j, i * NS + (j + 1) % NS, (i + 1) * NS + (j + 1) % NS, (i + 1) * NS + j) for i in range(NR) for j in range(NS)]
    _mesh_object(f"apexleaf{idx}", verts, faces, cols, leaf_mat, idx + 1)


# --------------------------------------------------------------------------- flowers
def _petal_mesh(L, W, claw, tilt_in, tilt_out, fringe, colour_fn, n_t=18, n_s=10):
    """Petal in its own frame: grows along +x from the centre and flares from tilt_in to
    tilt_out degrees (measured from the flower's face plane toward the viewer)."""
    verts, cols = [], []
    x = z = 0.0
    for i in range(n_t + 1):
        t = i / n_t
        if i:
            ang = math.radians(tilt_in + (tilt_out - tilt_in) * min(1.0, (t / 0.6)))
            x += math.cos(ang) * L / n_t
            z += math.sin(ang) * L / n_t
        if t < claw:
            half = W * (0.09 + 0.05 * t / claw)
            if fringe:
                half += W * 0.07 * abs(math.sin(t * 48))  # fringe on the claw
        else:
            u = (t - claw) / (1 - claw)
            half = W / 2 * (0.3 + 0.7 * math.sin(min(1.0, u * 1.25) * math.pi / 2)) * math.sqrt(max(0.0, 1 - max(0.0, u - .55) ** 2 / .2025))
        for j in range(n_s + 1):
            s_ = j / n_s * 2 - 1
            verts.append(np.array([x, s_ * half, z - abs(s_) ** 2 * W * 0.07]))
            cols.append(colour_fn(t, s_))
    faces = [(i * (n_s + 1) + j, i * (n_s + 1) + j + 1, (i + 1) * (n_s + 1) + j + 1, (i + 1) * (n_s + 1) + j)
             for i in range(n_t) for j in range(n_s)]
    return verts, cols, faces


def _flower(P, fl, idx, mats, rng):
    F = P["flower"]
    head = np.array(fl["head"])
    face = unit(fl["facing"])
    up_hint = UP - face * np.dot(UP, face)
    ux, uy, uz = frame_from(face, up_hint)  # ux points 'up' in the flower's own plane
    D = fl["diameter"]
    base_col = np.array(F["colour"]) * rng.uniform(.92, 1.05)
    guide = np.array(F["colour_guides"])
    state = fl["state"]
    # pedicel
    b = np.array(fl["base"])
    ped = _bezier(b, b + UP * np.linalg.norm(head - b) * 0.5, head - face * 2.0, head - face * 0.3, 16)
    pc = np.array([0.42, 0.32, 0.19]) if state == "dry fruit" else np.array([0.52, 0.64, 0.34])
    _tube(f"pedicel{idx}", ped, np.linspace(0.10, 0.07, len(ped)), lambda t, a: pc, mats["stem"], idx, sides=6)
    if state in ("fruit", "dry fruit"):
        fc = (0.45, 0.36, 0.22) if state == "dry fruit" else (0.55, 0.66, 0.32)
        for k in range(3):
            a = 2 * math.pi * k / 3
            c = head + (ux * math.cos(a) + uy * math.sin(a)) * 0.45 - UP * 0.3
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=tuple(c), segments=16, ring_count=10)
            ob = bpy.context.active_object
            ob.data.materials.append(mats["calyx"])
            ob.pass_index = idx
            ca = ob.data.color_attributes.new("col", "FLOAT_COLOR", "POINT")
            for d in ca.data:
                d.color = (fc[0] ** 2.2, fc[1] ** 2.2, fc[2] ** 2.2, 1)
        return
    openness = fl["open"] if state != "wilt" else max(.2, fl["open"])
    scale = D / 5.0 * (0.45 + 0.55 * openness) if state != "bud" else D / 5.0 * 0.5
    def place(verts, rot, lift=0.0):
        out = []
        ca, sa = math.cos(rot), math.sin(rot)
        for v in verts:
            px, py, pz = v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca, v[2] + lift
            out.append(head + (ux * px + uy * py + uz * pz) * scale)
        return out
    # spur: from the back of the flower, sweeping back and curving
    sp = _bezier(head - uz * 0.2 * scale, head - uz * 1.5 * scale + ux * 0.6 * scale, head - uz * 2.8 * scale + ux * 0.6 * scale,
                 head - uz * 3.1 * scale - ux * 0.4 * scale - UP * 0.3, 14)
    _tube(f"spur{idx}", sp, np.linspace(0.42, 0.05, len(sp)) * scale, lambda t, a: np.array(F["colour_spur"]) * (1 - .3 * t), mats["calyx"], idx, sides=10)
    # sepals: five short pointed sepals tucked behind the petals (folded back, mostly hidden)
    for k in range(5):
        rot = 2 * math.pi * k / 5 + 0.3
        v, c, f = _petal_mesh(1.1, 0.5, 0.0, -25, -45, False, lambda t, s: np.array(F["colour_spur"]) * (0.9 - .1 * t), 8, 4)
        _mesh_object(f"sepal{idx}_{k}", place(v, rot, -0.35), f, c, mats["calyx"], idx)
    if state == "bud":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.75 * scale, location=tuple(head + uz * 0.4 * scale), segments=16, ring_count=10)
        ob = bpy.context.active_object
        ob.scale = (1, 1, 1.4)
        ob.data.materials.append(mats["calyx"])
        ob.pass_index = idx
        ca = ob.data.color_attributes.new("col", "FLOAT_COLOR", "POINT")
        for d in ca.data:
            d.color = (0.70 ** 2.2, 0.62 ** 2.2, 0.25 ** 2.2, 1)
        return
    wilt = state == "wilt"
    out_tilt = (8 + 14 * (1 - openness)) if not wilt else -35  # open flowers flare almost flat; wilting ones droop
    # two larger upper petals (entire), three lower with fringed claws; colour guides on the upper
    specs = [(math.radians(90 + 34), 2.9, 2.5, False, True), (math.radians(90 - 34), 2.9, 2.5, False, True),
             (math.radians(270), 2.4, 2.2, True, False), (math.radians(270 + 62), 2.4, 2.2, True, False),
             (math.radians(270 - 62), 2.4, 2.2, True, False)]
    for k, (rot, L_, W_, fringe, guides) in enumerate(specs):
        def colf(t, s, guides=guides):
            c = base_col * (0.88 + 0.14 * t)
            if guides and 0.18 < t < 0.62 and min(abs(s - g) for g in (-.45, -.15, .15, .45)) < .05:
                c = c * .35 + guide * .65  # dark nectar guide lines on the two upper petals
            if t < .15:
                c = c * .8 + np.array([.95, .75, .2]) * .2
            if wilt:
                c = c * .6 + np.array([.45, .2, .1]) * .4
            return c
        v, c, f = _petal_mesh(L_ * (0.85 if wilt else 1), W_, 0.22, 55, out_tilt, fringe, colf)
        _mesh_object(f"petal{idx}_{k}", place(v, rot + rng.uniform(-.06, .06), 0.05 * k), f, c, mats["petal"], idx)


# --------------------------------------------------------------------------- pot, scene
def _pot(cfg, mats):
    R, Ri, H, soil, Rb = cfg["rim_radius"], cfg["inner_radius"], cfg["height"], cfg["soil"], cfg["base_radius"]
    prof = [(Rb, 0.0), (R - 0.4, H - 2.2), (R + 0.25, H - 2.1), (R + 0.25, H), (Ri, H), (Ri - 0.4, soil - 0.5)]
    S = 72
    verts, cols, faces = [], [], []
    for (r, z) in prof:
        for j in range(S):
            a = 2 * math.pi * j / S
            verts.append((r * math.cos(a), r * math.sin(a), z))
            shade = 0.95 if z > H - 2.3 and r > R - 1 else 1.0
            cols.append(np.array([0.84, 0.52, 0.34]) * shade)
    for i in range(len(prof) - 1):
        for j in range(S):
            a, b = i * S + j, i * S + (j + 1) % S
            faces.append((a, b, b + S, a + S))
    _mesh_object("pot", verts, faces, cols, mats["pot"], 1)
    sv = [(0, 0, soil)] + [((Ri - 0.4) * math.cos(2 * math.pi * j / S), (Ri - 0.4) * math.sin(2 * math.pi * j / S), soil) for j in range(S)]
    sf = [(0, 1 + j, 1 + (j + 1) % S) for j in range(S)]
    _mesh_object("soil", sv, sf, [np.array([0.28, 0.20, 0.13])] * len(sv), mats["soil"], 2, smooth=False)


def setup(res, aspect, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.film_transparent = True
    sc.render.resolution_x = int(round(res * aspect))
    sc.render.resolution_y = res
    sc.view_settings.view_transform = "Standard"


def build_subject(P, plant, rng, offset=(0.0, 0.0, 0.0), index_offset=0):
    """Build one subject's geometry; in a composed scene it is moved to its place and its part
    ids are shifted so parts of different subjects never share an id."""
    before = set(bpy.data.objects)
    kind = P["habit"]["type"]
    if kind != "trailing":
        import importlib
        importlib.import_module(f"habits.{kind}").build(P, plant, rng)
    else:
        _build_trailing(P, plant, rng)
    for ob in bpy.data.objects:
        if ob not in before:
            ob.location = (ob.location[0] + offset[0], ob.location[1] + offset[1], ob.location[2] + offset[2])
            ob.pass_index += index_offset


GAME_LEAVES = 40000      # leaves kept in a game model (each as one two-triangle diamond)
GAME_LEAF_WIDEN = 1.8    # kept leaves are widened a little to make up for the ones left out
GAME_WOOD_TRIS = 60000   # wood and twigs are decimated to about this many triangles

# The game-model rules, per growth habit (owner, 10 Dec 2026: many trees on screen at once, e.g. Acorn's
# mixed woods, so every plant must be cheap to store and draw). A schema can override any of these in a
# "game" block. cards: the leaf-cluster card kind; leaves: single leaves kept beside the cards (0: none);
# wood_tris: the wood's triangle budget; every: use every n-th leafy shoot for cards (wider cards make up);
# darken: how much darker the inside of the crown is (0: none, 1: strong).
# Budgets (owner, 10 Dec 2026: an interactable living-layer object gets a fixed maximum size, small next to
# the whole game). tris: the whole model's triangle budget; budget_kb: the largest .glb allowed; the exporter
# thins the cards (and widens the ones it keeps) until the model fits, and reports any file over budget.
GAME_RULES = {
    "tree": {"cards": "strands", "leaves": 0, "wood_tris": 2400, "tris": 6000, "every": 2, "darken": 0.25, "budget_kb": 500},
    # small plants keep real leaves (their shapes are what make them readable: a pea's leaflets, a
    # nasturtium's round shields), thinned to a budget, instead of cards
    "climbing": {"cards": "none", "leaves": 500, "wood_tris": 800, "tris": 2000, "every": 1, "darken": 0.15, "budget_kb": 200},
    "trailing": {"cards": "none", "leaves": 400, "wood_tris": 800, "tris": 2000, "every": 1, "darken": 0.15, "budget_kb": 200},
    "shrub": {"cards": "strands", "leaves": 0, "wood_tris": 1000, "tris": 3000, "every": 1, "darken": 0.2, "budget_kb": 250},
    "herb": {"cards": "strands", "leaves": 200, "wood_tris": 400, "tris": 1000, "every": 1, "darken": 0.1, "budget_kb": 100},
    "colony": {"cards": "none", "leaves": 200, "wood_tris": 500, "tris": 1000, "every": 1, "darken": 0.0, "budget_kb": 100},
    # kitchen vegetables (habits/vegetable.py): part-built like the pea, so the whole plant shares one
    # triangle budget; held to the herb's 100 KB
    "vegetable": {"cards": "none", "leaves": 0, "wood_tris": 1800, "tris": 1800, "every": 1, "darken": 0.0, "budget_kb": 100},
}


def game_rules(P):
    r = dict(GAME_RULES.get(P.get("habit", {}).get("type", ""), GAME_RULES["tree"]))
    r.update(P.get("game", {}))
    return r


def _game_leaves(obs, budget=None):
    """Rebuild leaf meshes for a game model. A rendered leaf is 15 vertices and 8 quads (a keeled,
    tapered blade); a game needs thousands of leaves, not a few detailed ones, so each kept leaf becomes
    one diamond (base, left, tip, right) in its own colour, and leaves are thinned evenly to the budget.
    (Decimating the full leaves instead left a willow with a few hundred shreds of leaf.)"""
    total = sum(len(ob.data.vertices) // 15 for ob in obs)
    keep_every = max(1, int(math.ceil(total / (budget or GAME_LEAVES)))) if total else 1
    for ob in obs:
        me = ob.data
        n = len(me.vertices)
        if n == 0 or n % 15:
            continue
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 15, 3)[::keep_every]
        col = None
        if "col" in me.color_attributes:
            c = np.empty(n * 4, np.float32)
            me.color_attributes["col"].data.foreach_get("color", c)
            col = c.reshape(-1, 15, 4)[::keep_every][:, 7]
        base, tip, mid = co[:, 1], co[:, 13], co[:, 7]
        left = mid + (co[:, 6] - mid) * GAME_LEAF_WIDEN
        right = mid + (co[:, 8] - mid) * GAME_LEAF_WIDEN
        V = np.stack([base, left, tip, right], 1).reshape(-1, 3)
        m = len(base)
        F = (np.arange(m)[:, None] * 4 + np.array([0, 1, 2, 3])[None, :]).astype(np.int32)
        new = bpy.data.meshes.new(me.name + "_game")
        new.vertices.add(len(V))
        new.vertices.foreach_set("co", V.ravel())
        new.loops.add(F.size)
        new.loops.foreach_set("vertex_index", F.ravel())
        new.polygons.add(m)
        new.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
        new.polygons.foreach_set("loop_total", np.full(m, 4, dtype=np.int32))
        new.update()
        if col is not None:
            a = new.color_attributes.new("col", "FLOAT_COLOR", "POINT")
            a.data.foreach_set("color", np.repeat(col, 4, axis=0).ravel())
            new.color_attributes.active_color = a  # the glTF exporter writes only the active colours
            new.color_attributes.render_color_index = 0
        for mat in me.materials:
            new.materials.append(mat)
        ob.data = new


GAME_STRAND = (70.0, 160.0)   # a hanging-strand card: width and length, cm
GAME_TUFT = 90.0               # a tuft card on the inner limbs, cm across


def _card_texture(kind, path):
    """Paint a leaf-cluster texture (RGBA): 'strand' is a hanging willow twig with its leaves, 'tuft' a
    clump of leaves. Cluster cards carry many leaves on one quad, the way games fake a full crown."""
    from PIL import Image, ImageDraw
    W, H = (256, 512) if kind == "strand" else (256, 256)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = random.Random(11 if kind == "strand" else 23)

    def leaf(x, y, ang, L, w, shade):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for t in [i / 10 for i in range(11)]:
            hw = w * math.sin(math.pi * t) ** 0.8
            pts.append((x + ca * L * t - sa * hw, y + sa * L * t + ca * hw))
        for t in [i / 10 for i in range(10, -1, -1)]:
            hw = w * math.sin(math.pi * t) ** 0.8
            pts.append((x + ca * L * t + sa * hw, y + sa * L * t - ca * hw))
        g = int(150 + 70 * shade)
        d.polygon(pts, fill=(int(g * 0.62), g, int(g * 0.28), 255))
        d.line([(x, y), (x + ca * L * 0.9, y + sa * L * 0.9)], fill=(int(g * 0.5), int(g * 0.85), int(g * 0.2), 255), width=1)

    if kind == "twigs":  # winter: three bare hanging twigs, golden like the willow's winter shoots
        for cx, end in ((W * 0.2, H * 0.8), (W * 0.5, H - 8), (W * 0.8, H * 0.65)):
            for k in range(3):
                d.line([(cx + k * 3 - 3, 0), (cx + k * 5 - 5 + r.uniform(-4, 4), end - k * 20)], fill=(196, 164, 70, 255), width=2)
    elif kind == "strand":  # three hanging twigs side by side, of different lengths: one card, many leaves
        for cx, end in ((W * 0.2, H * 0.8), (W * 0.5, H - 8), (W * 0.8, H * 0.65)):
            d.line([(cx, 0), (cx + 3, end)], fill=(120, 110, 40, 255), width=2)
            y = 6 + r.uniform(0, 10)
            while y < end - 8:
                side = 1 if int(y / 9) % 2 else -1
                ang = math.radians(90 - side * r.uniform(25, 50))  # leaves point down and out
                leaf(cx + y / H * 3, y, ang, r.uniform(22, 36), r.uniform(3.2, 4.6), r.random())
                y += r.uniform(6, 10)
    else:
        for i in range(70):
            a = r.uniform(0, 2 * math.pi)
            rr = r.uniform(0, 80)
            x, y = W / 2 + math.cos(a) * rr, H / 2 + math.sin(a) * rr * 0.9
            leaf(x, y, r.uniform(0, 2 * math.pi), r.uniform(24, 40), r.uniform(4, 6), r.random())
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path


def _card_material(name, tex_path):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(tex_path))
    tex.image.pack()
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "col"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs[6])
    nt.links.new(attr.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    cut = nt.nodes.new("ShaderNodeMath")  # a hard cut-out: the glTF exporter writes it as alphaMode MASK
    cut.operation = "GREATER_THAN"
    cut.inputs[1].default_value = 0.5
    nt.links.new(tex.outputs["Alpha"], cut.inputs[0])
    nt.links.new(cut.outputs[0], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.6
    try:
        m.blend_method = "CLIP"
    except Exception:
        pass
    m.use_backface_culling = False
    return m


def _cards_mesh(name, quads, mat):
    """quads: list of (4 corners (cm), 4 uvs, rgb). One object, one material."""
    if not quads:
        return None
    V = np.array([c for q in quads for c in q[0]], np.float32)
    UV = np.array([u for q in quads for u in q[1]], np.float32)
    C = np.array([q[2] for q in quads for _ in range(4)], np.float32)
    n = len(quads)
    F = (np.arange(n)[:, None] * 4 + np.array([0, 1, 2, 3])[None, :]).astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size)
    me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, F.size, 4, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n, 4, dtype=np.int32))
    me.update()
    uvl = me.uv_layers.new(name="UVMap")
    uvl.data.foreach_set("uv", UV[F.ravel()].ravel())
    a = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([np.clip(C, 0, 1) ** 2.2, np.ones((len(C), 1), np.float32)], 1).ravel())
    me.color_attributes.active_color = a
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _game_canopy(P, plant):
    """Fake a full crown for the game model with cluster cards: a crossed pair of hanging-strand cards
    along every leafy branchlet, and tufts of leaves along the limbs and their side branches from the
    base up (the inside and top of the crown, which real branchlets leave bare in a model this coarse).
    Cards are shaded darker toward the inside of the crown (a baked ambient occlusion), so the crown
    reads as a mass with depth rather than a mesh of separate leaves."""
    if "leaf" not in P:
        return []
    bare = plant.get("season") == "winter" or plant.get("dead")
    shoots = plant["shoots"]
    allp = np.array([p for s in shoots for p in s["points"]], np.float32)
    if len(allp) == 0:
        return []
    R = float(np.max(np.hypot(allp[:, 0], allp[:, 1]))) or 1.0
    Htop = float(np.max(allp[:, 2])) or 1.0
    rules_dark = game_rules(P)["darken"]
    if game_rules(P)["cards"] == "none":
        return []
    top = np.array(P["leaf"]["colour_top"], np.float32)
    if plant.get("season") == "autumn":
        top = top * (1 - plant.get("season_t", 0)) + np.array(P["leaf"].get("colour_autumn", top), np.float32) * plant.get("season_t", 0)

    def shade(p, inner=1.0):
        out = min(1.0, math.hypot(p[0], p[1]) / R)
        hz = min(1.0, max(0.0, p[2] / Htop))
        # the texture carries the leaf colour; the vertex colour only darkens toward the inside and bottom,
        # with a little of the species' own tint (top / its brightest channel)
        tint = (np.ones(3, np.float32) if bare else 0.75 + 0.25 * top / max(float(np.max(top)), 1e-6))
        dk = rules_dark
        return np.clip(tint * ((1 - dk) + dk * (0.5 * out + 0.5 * hz) + 0.08) * inner, 0, 1)

    def walk(pts, step):
        pts = np.asarray(pts, np.float32)
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        cum = np.concatenate([[0], np.cumsum(seg)])
        for s0 in np.arange(0, max(cum[-1] - 1, 0), step):
            i = int(np.clip(np.searchsorted(cum, s0) - 1, 0, len(seg) - 1))
            f = (s0 - cum[i]) / max(seg[i], 1e-6)
            yield pts[i] + (pts[i + 1] - pts[i]) * f, (pts[i + 1] - pts[i]) / max(seg[i], 1e-6)

    rng = random.Random(5)
    rules = game_rules(P)
    groups, tufts = [], []  # groups: one list of cards per branchlet or limb, kept or dropped whole
    w, L = GAME_STRAND
    w = w * (1 + 0.35 * (rules["every"] - 1))  # fewer, wider cards keep the same fullness

    def hang(p, tg, out):
        down = np.array([0, 0, -1.0], np.float32) * 0.7 + tg * 0.3
        down /= np.linalg.norm(down)
        radial = np.array([p[0], p[1], 0], np.float32)
        radial = radial / (np.linalg.norm(radial) + 1e-6)
        side1 = np.cross(down, radial)
        side1 /= np.linalg.norm(side1) + 1e-6
        for side in (side1, radial):  # a crossed pair, so the strand has volume from every side
            a, b = p - side * w / 2, p + side * w / 2
            e = down * L
            out.append(([a, b, b + e, a + e], [(0, 1), (1, 1), (1, 0), (0, 0)], shade(p + e / 2)))

    k = 0
    for s in shoots:
        g = []
        if s.get("order") == 9 and (s.get("leafy") or bare):  # hanging branchlets: a chain of strand cards
            k += 1
            if k % rules["every"]:
                continue
            for p, tg in walk(s["points"], L * 0.9):
                hang(p, tg, g)
        elif s.get("order") in (1, 2, 3):  # limbs and side branches: strands hang from them too
            for p, tg in walk(s["points"], L * 1.3):
                hang(p, tg, g)
            if not bare:  # and tufts the whole way along, so the crown's top and inside are leafy
                for p, tg in walk(s["points"], GAME_TUFT * 0.6):
                    c = shade(p)
                    for j in range(3):
                        ang = j * math.pi / 3 + rng.uniform(0, 0.5)
                        u = np.array([math.cos(ang), math.sin(ang), rng.uniform(-0.3, 0.3)], np.float32)
                        u /= np.linalg.norm(u)
                        v = np.cross(u, np.array([0, 0, 1.0], np.float32))
                        v = v / (np.linalg.norm(v) + 1e-6) * 0.4 + np.array([0, 0, 1.0], np.float32) * 0.6
                        v /= np.linalg.norm(v)
                        h = GAME_TUFT / 2
                        tufts.append(([p - u * h - v * h, p + u * h - v * h, p + u * h + v * h, p - u * h + v * h],
                                      [(0, 0), (1, 0), (1, 1), (0, 1)], c))
        if g:
            groups.append(g)
    # fit the budget: tufts get up to a third of the room; strands the rest, dropping whole chains
    room = max(200, (rules["tris"] - rules["wood_tris"]) // 2)  # quads the cards may use
    if len(tufts) > room // 3:
        tufts = tufts[::int(math.ceil(len(tufts) / (room // 3)))]
    left = room - len(tufts)
    n = sum(len(g) for g in groups)
    strands = []
    if n > left:
        stride = int(math.ceil(n / left))
        grow = min(1.6, stride ** 0.5)
        for g in groups[::stride]:
            for (q, uv, c) in g:
                mid, e = (q[0] + q[1]) / 2, q[3] - q[0]
                a2, b2 = mid + (q[0] - mid) * grow, mid + (q[1] - mid) * grow
                strands.append(([a2, b2, b2 + e, a2 + e], uv, c))
    else:
        strands = [q for g in groups for q in g]
    out = Path(__file__).parent / "out" / "cards"
    obs = []
    if strands:
        kind = "twigs" if bare else "strand"
        obs.append(_cards_mesh("cards_strands", strands, _card_material("leaf_" + kind, _card_texture(kind, out / f"{kind}.png"))))
    if tufts:
        obs.append(_cards_mesh("cards_tufts", tufts, _card_material("leaf_tuft", _card_texture("tuft", out / "tuft.png"))))
    return [o for o in obs if o]


def _simplify_parts(obs, budget):
    """For plants built part by part (each leaf, petal and stem its own smooth surface): merge the seams,
    drop texture coordinates and image textures (the game colours them by vertex colour), and decimate
    every part by the same share so the whole plant fits its triangle budget. Collapse decimation stalls
    at UV and colour seams, which is why the seams go first."""
    import bmesh
    total = 0
    for ob in obs:
        me = ob.data
        if "sharp_face" in me.attributes:
            me.attributes.remove(me.attributes["sharp_face"])
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
        bm.to_mesh(me)
        bm.free()
        total += sum(len(p.vertices) - 2 for p in me.polygons)
        for mat in me.materials:
            if mat and mat.use_nodes:
                for n in [n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]:
                    mat.node_tree.nodes.remove(n)
    ratio = min(1.0, budget / max(total, 1))
    if ratio >= 1.0:
        return
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in obs:
        if len(ob.data.polygons) < 12:
            continue
        mod = ob.modifiers.new("game", "DECIMATE")
        mod.ratio = max(ratio, 8 / max(len(ob.data.polygons), 1))
        dg.update()
        new = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        ob.modifiers.remove(mod)
        old = ob.data
        ob.data = new
        bpy.data.meshes.remove(old)


def _join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def _moss_texture(path, dry=False):
    """Shoot tips seen from above: many small green stars (each a shoot's spreading leaves) on a
    transparent ground, for the moss shells."""
    from PIL import Image, ImageDraw
    W = 128  # small: the texture is most of the file
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = random.Random(31)
    for i in range(120):
        x, y = r.uniform(0, W), r.uniform(0, W)
        rad = r.uniform(3.5, 6)
        g = r.uniform(0.75, 1.1)
        base = (0.52, 0.45, 0.24) if dry else (0.36, 0.58, 0.2)
        col = tuple(int(255 * min(1, c * g)) for c in base) + (255,)
        n = r.randint(7, 10)
        a0 = r.uniform(0, 6.283)
        for k in range(n):  # leaves radiating from the tip (narrow: a dry shoot's are shorter)
            a = a0 + 6.283 * k / n
            L = rad * (0.55 if dry else 1.0)
            for ox in (0, W, -W):
                for oy in (0, W, -W):
                    d.line([(x + ox, y + oy), (x + ox + math.cos(a) * L, y + oy + math.sin(a) * L)], fill=col, width=2)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
    return path


def _export_colony_shells(path, P, plant):
    """A moss colony as a game model (owner, 10 Dec 2026: under 100 KB): instead of thousands of shoots,
    a few textured shells stacked over the colony's dome (the way games fake fur and grass), darker
    toward the bottom, plus the sporophytes as thin stalks with capsules. Shells: 5 layers of a 14 x 14
    grid cut to the colony's outline."""
    for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
        bpy.data.objects.remove(ob, do_unlink=True)
    sh = plant["shoots"]
    if not sh:
        return
    tips = np.array([[s["points"][-1][0], s["points"][-1][1], s["points"][-1][2]] for s in sh], np.float32)
    # a polar mesh (rings x sectors) so the colony's outline is smooth, not stepped: each sector reaches
    # as far as the shoots go that way, and the height follows the tallest shoots near each point
    NA, NR = 24, 6
    ang = np.arctan2(tips[:, 1], tips[:, 0])
    rad = np.hypot(tips[:, 0], tips[:, 1])
    edge = np.zeros(NA)
    for a in range(NA):
        th = 2 * math.pi * a / NA
        dth = np.abs((ang - th + math.pi) % (2 * math.pi) - math.pi)
        sel = rad[dth < 2 * math.pi / NA * 1.5]
        edge[a] = (sel.max() if len(sel) else rad.max() * 0.5) + 0.3
    edge = (np.roll(edge, 1) + 2 * edge + np.roll(edge, -1)) / 4  # smooth the outline
    G = [(0.0, 0.0)]
    for r in range(1, NR + 1):
        for a in range(NA):
            th = 2 * math.pi * a / NA
            G.append((math.cos(th) * edge[a] * r / NR, math.sin(th) * edge[a] * r / NR))
    G = np.array(G, np.float32)
    dd = np.linalg.norm(G[:, None, :] - tips[None, :, :2], axis=2)
    near = dd < 1.4
    H = np.where(near.any(1), np.max(np.where(near, tips[None, :, 2], 0), axis=1), 0.0)
    H[1 + (NR - 1) * NA:] = 0.05  # the rim comes down to the ground
    dry = bool(plant.get("dead"))
    tex = _moss_texture(Path(str(path)).with_suffix(".moss.png"), dry)
    mat = _card_material("moss_shell", tex)
    L = 4
    V, UV, C, F = [], [], [], []

    def ring_faces(o):
        out = []
        for a in range(NA):
            b = (a + 1) % NA
            out.append([o, o + 1 + a, o + 1 + b])  # the centre fan (triangles)
        for r in range(1, NR):
            for a in range(NA):
                b = (a + 1) % NA
                i0, i1 = 1 + (r - 1) * NA, 1 + r * NA
                out.append([o + i0 + a, o + i1 + a, o + i1 + b, o + i0 + b])
        return out
    for k in range(L):
        f = (k + 1) / L
        shade = 0.5 + 0.5 * f  # baked occlusion: deep layers darker
        o = len(V)
        for q in range(len(G)):
            V.append((G[q][0], G[q][1], H[q] * f))
            UV.append((G[q][0] / 2.5 + k * 0.37, G[q][1] / 2.5 + k * 0.53))
            C.append((shade, shade, shade))
        F += ring_faces(o)
    V, UV, C = np.array(V, np.float32), np.array(UV, np.float32), np.array(C, np.float32)
    me = bpy.data.meshes.new("moss_shells")
    me.from_pydata(V.tolist(), [], F)
    me.update()
    loop_v = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loop_v)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[loop_v].ravel())
    me.shade_smooth()  # shared normals: flat faces would split every vertex in the file

    ca = me.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    ca.data.foreach_set("color", np.concatenate([C ** 2.2, np.ones((len(C), 1), np.float32)], 1).ravel())
    me.color_attributes.active_color = ca
    me.materials.append(mat)
    shells = bpy.data.objects.new("moss_shells", me)
    bpy.context.scene.collection.objects.link(shells)
    # the solid floor of the colony (old brown stems and dense lower leaves): no gaps to see through
    fl_ = [f for f in F if max(f) < len(G)]
    floor = bpy.data.meshes.new("moss_floor")
    base = np.array(V[: len(G)]) * np.array([1, 1, 0.12], np.float32)
    floor.from_pydata(base.tolist(), [], fl_)
    floor.shade_smooth()
    fc = floor.color_attributes.new("col", "FLOAT_COLOR", "POINT")
    g0 = np.array([0.4, 0.34, 0.2] if dry else [0.2, 0.3, 0.12], np.float32) ** 2.2
    fc.data.foreach_set("color", np.tile(np.append(g0, 1.0), len(base)).astype(np.float32))
    floor.materials.append(_material("moss_floor", "soil", 0.9))
    fob = bpy.data.objects.new("moss_floor", floor)
    bpy.context.scene.collection.objects.link(fob)
    obs = [shells, fob]
    # sporophytes: a three-sided seta and a capsule each
    stalk = _material("seta", "stem", 0.5)
    B = MeshBatch()
    fls = plant.get("flowers", [])
    for fl in fls[:: max(1, len(fls) // 40)]:  # at most about 40: enough to read as a fruiting colony
        seta = np.array(fl["seta"]) if len(np.array(fl["seta"]).shape) == 2 else np.array([fl["base"], fl["head"]])
        pts = np.array([seta[0], seta[-1]])
        B.add(*tube_geometry(pts, [0.04, 0.03], lambda t, a: (0.56, 0.24, 0.12), sides=3, cap=False))
        c = np.array(fl["head"])
        ax = np.array(fl.get("axis", [0, 0, 1.0]))
        B.add(*tube_geometry(np.array([c, c + ax * 0.45]), [0.11, 0.08], lambda t, a: (0.64, 0.46, 0.2), sides=3))
    ob = B.emit("setae", stalk, 12)
    if ob:
        obs.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.location = tuple(c * 0.01 for c in ob.location)
        ob.scale = tuple(c * 0.01 for c in ob.scale)
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_apply=True,
                              export_cameras=False, export_lights=False,
                              export_vertex_color="NAME", export_vertex_color_name="col", export_all_vertex_colors=False,
                              export_image_format="JPEG" if False else "AUTO")
    kb = Path(str(path)).stat().st_size / 1024
    if kb > game_rules(P).get("budget_kb", 1e9):
        print(f"OVER BUDGET: {path} is {kb:.0f} KB (budget {game_rules(P)['budget_kb']} KB)")


def export_glb(path, P=None, plant=None):
    """Save the plant as a glTF binary for game engines (Godot): metres, y up (the exporter turns
    Blender's z-up into glTF's y-up). The engine works in centimetres, so the plant is scaled by
    0.01 for the export and put back afterwards. Leaves are kept in bulk as simple diamonds
    (_game_leaves); only the wood is decimated."""
    if P is not None and plant is not None and P.get("habit", {}).get("type") == "colony":
        return _export_colony_shells(path, P, plant)
    obs = [ob for ob in bpy.data.objects if ob.type == "MESH" and not ob.is_shadow_catcher]
    if not obs:
        return
    stem = Path(str(path)).stem
    cards = _game_canopy(P, plant) if P is not None and plant is not None else []
    litter = [o for o in obs if o.name.startswith("litter")]
    obs = [o for o in obs if not o.name.startswith("litter")]
    for ob in litter:
        bpy.data.objects.remove(ob, do_unlink=True)
    leaves = [ob for ob in obs if ob.name.startswith("leaves")]
    if cards:  # the thin twigs vanish under the cards at game distances: leave them out
        for ob in [o for o in obs if o.name.startswith("twigs")]:
            bpy.data.objects.remove(ob, do_unlink=True)
        obs = [o for o in bpy.data.objects if o.type == "MESH" and not o.is_shadow_catcher and o not in cards]
    rest = [ob for ob in obs if ob not in leaves and ob not in cards]
    parts = list(cards)
    rules = game_rules(P) if P is not None else {"leaves": 0, "wood_tris": GAME_WOOD_TRIS}
    if leaves and rules["leaves"] == 0 and cards:  # the cards carry the foliage
        for ob in leaves:
            bpy.data.objects.remove(ob, do_unlink=True)
        leaves = []
    if leaves:
        _game_leaves(leaves, rules["leaves"] or GAME_LEAVES)
        parts.append(_join(leaves, stem + "_leaves"))
    if rest and not leaves and not cards and len(rest) < 2000:  # a part-built plant (not a colony of
        # thousands of tiny shoots, which per-part limits would inflate): simplify every part on its own first
        _simplify_parts(rest, rules.get("tris", rules["wood_tris"]))
    if rest:  # one mesh (with one slot per material) instead of thousands: a game draws it in a few calls
        ob = _join(rest, stem)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        # plants built part by part (pea, nasturtium: each leaf its own smooth surface) have no leaf
        # batches to thin, so the whole plant shares the triangle budget and is decimated together
        cap = rules["wood_tris"] if (leaves or cards) else rules.get("tris", rules["wood_tris"])
        if tris > cap:
            mod = ob.modifiers.new("game", "DECIMATE")
            mod.ratio = cap / tris
        parts.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.location = tuple(c * 0.01 for c in ob.location)
        ob.scale = tuple(c * 0.01 for c in ob.scale)
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_apply=True,
                              export_cameras=False, export_lights=False,
                              export_vertex_color="NAME", export_vertex_color_name="col", export_all_vertex_colors=False)
    kb = Path(str(path)).stat().st_size / 1024
    if P is not None and kb > rules.get("budget_kb", 1e9):
        print(f"OVER BUDGET: {path} is {kb:.0f} KB (budget {rules['budget_kb']} KB)")


def build_and_render(P, plant, out_exr, res=1024, samples=48, seed=7, glb=None):
    rng = random.Random(seed * 101 + int(plant["day"]))
    setup(res, P["presentation"]["camera"].get("aspect", 1.0), samples)
    build_subject(P, plant, rng)
    _camera_light_render(P, out_exr)
    if glb:  # after the render: the export joins the meshes, which would change the render's part ids
        export_glb(glb, P, plant)


def build_and_export(P, plant, glb, seed=7):
    """Only the 3D model (when the images are already rendered and cached)."""
    rng = random.Random(seed * 101 + int(plant["day"]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_subject(P, plant, rng)
    export_glb(glb, P, plant)
    return {"objects": len(bpy.data.objects)}


def _build_trailing(P, plant, rng):
    from pathlib import Path
    vtex = vein_texture(Path(__file__).parent / "cache" / f"{P['id']}_veins_{P['leaf']['main_veins']}.png", P["leaf"]["main_veins"])
    mats = {"leaf": _material("leaf", "leaf", 0.45, backface=tuple(P["leaf"]["colour_under"]),
                              veins=(vtex, tuple(P["leaf"]["colour_vein"]), 0.85)),
            "stem": _material("stem", "stem", 0.5),
            "petal": _material("petal", "petal", 0.6, sheen=0.4),
            "calyx": _material("calyx", "calyx", 0.5),
            "pot": _material("pot", "pot", 0.8),
            "soil": _material("soil", "soil", 0.95)}
    pres = P["presentation"]
    if plant.get("setting", "pot") == "pot":
        _pot(pres["pot"], {"pot": mats["pot"], "soil": mats["soil"]})
    dead = plant.get("dead", False)
    stem_col = ((lambda t, a: np.array([0.42, 0.31, 0.18]) * (1 - .1 * t)) if dead else
                (lambda t, a: np.array([0.50, 0.64, 0.33]) * (1 - .1 * t) + np.array([.12, 0, .04]) * (1 - t) * .5))
    idx = 10
    for s in plant["shoots"]:
        pts = _catmull(s["points"], 4)
        rad = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(s["radius"])), s["radius"])
        _tube(f"stem{s['id']}", pts, rad, stem_col, mats["stem"], idx, sides=10)
        idx += 1
    for k, lf in enumerate(sorted(plant["leaves"], key=lambda l: l["attach"][2])):
        _petiole(lf, idx, mats["stem"])
        idx += 1
        _leaf(P, lf, idx, mats["leaf"], rng)
        idx += 1
    for ap in plant["apexes"]:
        _apex(ap, idx, mats["leaf"], mats["stem"], dead)
        idx += 2
    for fl in plant["flowers"]:
        _flower(P, fl, idx, mats, rng)
        idx += 1


def _camera_light_render(P, out_exr):
    sc = bpy.context.scene
    pres = P["presentation"]
    # ground: a shadow catcher so the plant sits on the paper with its own shadow
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.is_shadow_catcher = True

    cam_cfg = pres["camera"]
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = cam_cfg["frame_cm"]
    el, az = math.radians(cam_cfg["elevation_degrees"]), math.radians(cam_cfg["azimuth_degrees"])
    target = np.array(cam_cfg["target"]) if "target" in cam_cfg else np.array([0.0, 0.0, cam_cfg["frame_cm"] * cam_cfg.get("target_height", 0.3)])
    dirv = np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)])
    cam.location = tuple(target + dirv * 300)
    cam.rotation_euler = (math.pi / 2 - el, 0, az)
    cam.data.clip_end = 1000
    sc.camera = cam

    L = pres["light"]
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sc.collection.objects.link(sun)
    sun.data.energy = L.get("sun_energy", 3.2)
    sun.data.angle = math.radians(12)
    se, sa = math.radians(L["sun_elevation_degrees"]), math.radians(L["sun_azimuth_degrees"])
    sun.rotation_euler = (math.pi / 2 - se, 0, sa + math.pi)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.85, 0.86, 0.9, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.55
    sc.world = world

    vl = sc.view_layers[0]
    for p in ("normal", "ambient_occlusion", "z", "object_index", "material_index", "diffuse_color", "diffuse_direct"):
        setattr(vl, f"use_pass_{p}", True)
    vl.cycles.use_pass_shadow_catcher = True
    sc.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    sc.render.filepath = str(out_exr)
    bpy.ops.render.render(write_still=True)
