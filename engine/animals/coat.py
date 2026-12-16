"""Coat regions, written onto the mesh as one colour attribute ("coat", exported to glTF as COLOR_0),
so one model takes any coat: the game's shader (godot/dog_coat.gdshader) and the review renders
(coats.py) read it and pick colours per dog.

    R  points: 1 where a two-tone dog is light (muzzle and cheeks, throat and chest, belly and
       underside, inner and lower legs, under the tail); 0 where it takes the main coat colour
    G  height above the ground, 0 to 0.35 m as 0 to 1: socks are drawn below a per-dog height
    B  tail tip: 1 at the tip of the tail, fading to 0 about 9 cm up it
    A  spare (1)

The heart on the rear (owner, 15 Dec 2026) is drawn per pixel by the shaders from the dog's own
coordinates, so its outline stays crisp on large triangles; heart_params() gives its place and size.

Paw pads, nose, eyes, lips, mouth and tongue are their own materials, coloured per dog too.
"""
import math
from mathutils import Vector


def smooth(e0, e1, x):
    """Smoothstep from e0 to e1 (either order)."""
    if e0 == e1:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def regions(co, n, P, R, H, D, k):
    """(points, height, tail tip) for one vertex at co with normal n, from the skeleton P."""
    x, y, z = co
    stop, eye_z = Vector(P["stop"]), P["stop"][2] + 0.015 * k
    under = smooth(-0.15, -0.55, n.z)
    # the mask: muzzle and cheeks below the eyes, the bridge of the nose staying dark
    face = smooth(stop.y - 0.045 * k, stop.y - 0.015 * k, y) * smooth(eye_z + 0.004 * k, eye_z - 0.016 * k, z)
    face *= 1 - smooth(0.45, 0.8, n.z) * smooth(0.022 * k, 0.008 * k, abs(x))
    # throat and chest, facing forward below the head
    neck = P["neck"]
    chest = (smooth(0.25, 0.6, n.y) * smooth(0.06 * k, 0.035 * k, abs(x))       # a bib down the front
             * smooth(neck[2] + 0.02 * k, neck[2] - 0.05 * k, z) * smooth(P["chest"][1], P["withers"][1] + 0.03 * k, y))
    # legs: light on the inner side and all round toward the feet
    elbow_z = H - D
    inner = smooth(0.0, 0.5, -n.x if x > 0 else n.x) * smooth(elbow_z + 0.03 * k, elbow_z - 0.05 * k, z)
    lower = smooth(0.30 * k, 0.18 * k, z)
    pts = max(under, face, chest, inner, lower)
    height = max(0.0, min(1.0, z / 0.35))
    tip = max(0.0, min(1.0, 1 - (Vector(co) - Vector(P["tail4"])).length / (0.09 * k)))
    return pts, height, tip, 1.0


def write(me, P, R, H, D, k, offset=(0, 0, 0)):
    """Write the "coat" colour attribute on a mesh (coordinates + offset are the dog's space)."""
    if "coat" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["coat"])
    att = me.color_attributes.new("coat", "FLOAT_COLOR", "POINT")
    off = Vector(offset)
    root = me.attributes.get("root")
    rootn = me.attributes.get("rootn")
    for v in me.vertices:
        co, nrm = v.co + off, v.normal
        if rootn is not None and Vector(rootn.data[v.index].vector).length > 0.5:
            co, nrm = Vector(root.data[v.index].vector) + off, Vector(rootn.data[v.index].vector)   # a fur card: its root's colour
        p, h, t, hrt = regions(co, nrm, P, R, H, D, k)
        att.data[v.index].color = (p, h, t, hrt)
    me.color_attributes.active_color = att
    me.color_attributes.render_color_index = me.color_attributes.find("coat")


def heart_params(P, k):
    """Where the heart sits, seen from behind: (u^2 + v^2 - 1)^3 - u^2 v^3 <= 0 with u = x / size and
    v = (z - centre_z) / size, on rear-facing fur behind rear_y; a stem joins its point to the belly."""
    return {"centre_z": P["hip"][2] - 0.035 * k, "size": 0.066 * k, "rear_y": P["croup"][1] + 0.06 * k,
            "stem_width": 0.018 * k, "stem_bottom_z": 0.26 * k}
