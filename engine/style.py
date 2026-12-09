"""Component 8: the style layer.

A style is a rule set applied to the render passes, never a separate drawing. Each style
function takes the passes (numpy arrays, linear light) and returns an RGB image. Adding a
style adds it to every subject the engine can build.

Passes used: albedo (Diffuse Color), direct light (Diffuse Direct), ao (Ambient
Occlusion), normal (camera-independent world normal), depth (Z), obj (Object Index),
mat (Material Index), alpha, shadow (Shadow Catcher).
"""
import numpy as np
import OpenEXR
from PIL import Image, ImageFilter

PAPER = np.array([0.976, 0.957, 0.902])  # warm ivory, sRGB


def read_passes(path):
    f = OpenEXR.File(str(path), separate_channels=True)
    out = {}
    for part in f.parts:
        name = part.name().split(".", 1)[1]
        ch = part.channels
        keys = sorted(ch.keys())
        arrs = {k.rsplit(".", 1)[1]: np.asarray(ch[k].pixels, dtype=np.float32) for k in keys}
        if set("RGB") <= set(arrs):
            a = np.dstack([arrs["R"], arrs["G"], arrs["B"]])
            if "A" in arrs:
                out[name + ".A"] = arrs["A"]
        elif set("XYZ") <= set(arrs):
            a = np.dstack([arrs["X"], arrs["Y"], arrs["Z"]])
        else:
            a = next(iter(arrs.values()))
        out[name] = a
    p = {"albedo": out["Diffuse Color"], "direct": out["Diffuse Direct"], "ao": out["Ambient Occlusion"][..., 0],
         "normal": out["Normal"], "depth": out["Depth"], "obj": out["Object Index"], "mat": out.get("Material Index"),
         "alpha": out["Combined.A"], "combined": out["Combined"]}
    if "Shadow Catcher" in out:
        p["shadow"] = out["Shadow Catcher"][..., 0]
    return p


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def lum(x):
    return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722


def blur(a, r):
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255


def edges(p, depth_jump=1.5, crease=0.45):
    """Part outlines: where the part id changes, the depth jumps, or the surface creases."""
    obj, dep, nor, al = p["obj"], p["depth"], p["normal"], p["alpha"]
    dep = np.where(al > 0.5, dep, 1e4)
    e = np.zeros(obj.shape, bool)
    for dy, dx in ((0, 1), (1, 0)):
        o2 = np.roll(obj, (dy, dx), (0, 1))
        d2 = np.roll(dep, (dy, dx), (0, 1))
        n2 = np.roll(nor, (dy, dx), (0, 1))
        a2 = np.roll(al, (dy, dx), (0, 1))
        diff = (o2 != obj) | (np.abs(d2 - dep) > depth_jump) | ((nor * n2).sum(-1) < crease)
        diff &= (al > 0.5) | (a2 > 0.5)
        # mark the pixel that is nearer the camera so the line sits on the front part's edge
        near_self = dep <= d2
        e |= diff & near_self
        e |= np.roll(diff & ~near_self, (-dy, -dx), (0, 1))
    return e


def naturalist_plate(p, light_strength=0.5, ambient=0.62, ao_strength=0.55, edge_dark=0.58, background="paper", light_blur=1.2):
    """Soft upper-left light as a gentle gradient, a soft core shadow from occlusion, crisp
    closed shapes, and a thin edge in each part's own darker colour - never black."""
    alb = to_srgb(p["albedo"])
    # irradiance relative to albedo: how much light reaches the surface
    irr = lum(p["direct"]) / np.maximum(lum(p["albedo"]), 1e-4)
    irr = np.clip(irr / 2.2, 0, 1)
    irr = blur(irr, light_blur)  # soften: a gradient, not hard cel shadow (less when leaves are only a few pixels)
    ao = np.clip(p["ao"], 0, 1) ** ao_strength
    shade = (ambient + light_strength * irr) * (0.55 + 0.45 * ao)
    if p.get("mat") is not None:
        # petals are thin and translucent: light comes through them, so they never sink as dark as leaves
        petal = np.round(p["mat"]).astype(int) == 3
        shade = np.where(petal, 0.86 + 0.18 * irr * (0.7 + 0.3 * ao), shade)
    col = alb * shade[..., None]
    # gentle chroma lift so greens stay alive in shadow
    g = lum(col)[..., None]
    col = g + (col - g) * 1.12
    e = edges(p)
    e_soft = np.maximum(e.astype(np.float32), blur(e.astype(np.float32), 0.6) * 0.8)
    if p.get("mat") is not None:  # finer, lighter lines inside a flower so small flowers do not fill with ink
        e_soft = np.where(np.round(p["mat"]).astype(int) == 3, e_soft * 0.55, e_soft)
    col = col * (1 - e_soft[..., None] * (1 - edge_dark))
    al = np.clip(p["alpha"], 0, 1)[..., None]
    if background == "transparent":
        # RGBA for games: the plant over nothing, plus its soft ground shadow as a translucent dark
        shadow_a = np.zeros(al.shape[:2], np.float32)
        if "shadow" in p:
            shadow_a = blur(np.clip(1 - p["shadow"], 0, 1), 3) * 0.32
        a = np.clip(al[..., 0] + shadow_a * (1 - al[..., 0]), 0, 1)
        ink = np.array([0.18, 0.15, 0.10])
        rgb = (col * al + ink * shadow_a[..., None] * (1 - al)) / np.maximum(a[..., None], 1e-4)
        return np.dstack([np.clip(rgb, 0, 1), a])
    # paper and the plant's own soft ground shadow
    paper = np.broadcast_to(PAPER, col.shape).copy()
    if "shadow" in p:
        sh = 1 - np.clip(1 - p["shadow"], 0, 1) * 0.35
        sh = blur(sh, 3)
        paper = paper * (sh[..., None] * np.array([1, .99, .97]) + (1 - sh[..., None]) * np.array([.93, .9, .86]))
    grain = (np.random.default_rng(3).random(col.shape[:2]) - .5)[..., None] * 0.012
    out = col * al + paper * (1 - al) + grain
    return np.clip(out, 0, 1)


def shadow_silhouette(p, rim_colour=(0.75, 0.85, 1.0)):
    """The creatures' shadow style, to show one model rendered in another style: one dark
    back-lit shape with a cool rim on edges facing away from the viewer."""
    al = np.clip(p["alpha"], 0, 1)
    nor = p["normal"]
    n = nor / (np.linalg.norm(nor, axis=-1, keepdims=True) + 1e-6)
    # rim where the surface turns away: approximate with the screen-space edge of the alpha
    inner = blur(al, 3)
    rim = np.clip((al - inner) * 4, 0, 1) * np.clip(n[..., 2] * 0.5 + 0.5, 0, 1)
    ink = np.array([0.06, 0.07, 0.09])
    col = ink + rim[..., None] * (np.array(rim_colour) - ink)
    paper = np.array([0.93, 0.92, 0.89])
    return np.clip(col * al[..., None] + paper * (1 - al[..., None]), 0, 1)


STYLES = {"plate": naturalist_plate, "shadow": shadow_silhouette}


def render_style(passes, style, background="paper", px_per_cm=None):
    if style == "plate":
        if px_per_cm is not None and px_per_cm < 1.0:
            # a big plant drawn small (a tree as a game sprite): each leaf is a pixel or two, so the
            # usual softening would average the light away. Keep the light sharper and stronger, so
            # the canopy still shows its sunlit and shaded masses.
            return naturalist_plate(passes, background=background, light_blur=0.4, light_strength=0.7, ao_strength=0.8)
        return naturalist_plate(passes, background=background)
    return STYLES[style](passes)


def save(img, path, size=None, quality=None):
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    if size:  # card size: the shorter side becomes `size`
        w, h = im.size
        im = im.resize((round(size * w / min(w, h)), round(size * h / min(w, h))), Image.LANCZOS)
    if str(path).endswith(".webp"):
        im.save(path, quality=quality or 90, method=6)
    else:
        im.save(path, optimize=True)
