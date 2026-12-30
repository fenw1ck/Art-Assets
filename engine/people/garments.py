"""Garments built the way games build them (owner, 27 Dec 2026; RULES.md "How garments are built").

Each garment is a single piece: its parts are pattern pieces sewn together along shared rows of points (the coat's
skirts to its real waist, its collar to its real neckline), shaped once over the layers beneath, held outside them by
a backstop against the true surface, built on one half and mirrored, and saved for the game with the body's own bone
weights. The game only puts it on (Balance BodyWrap.kit_garment).

    python3.11 engine/people/garments.py [-- m_thin f_medium ...]   # engine/out/kit/garment_<name>_<body>.json

Coordinates written for Godot: (x, z, -y) of Blender's, the glTF convention the body comes in with.
"""
import json
import math
import os
import sys

import bpy  # noqa: I001  (bpy first: it provides bmesh and mathutils)
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "out", "kit")
BODIES = ["f_thin", "f_medium", "f_large", "m_thin", "m_medium", "m_large"]

COAT_GAP = 0.013          # the outer layer's gap over the body (the Henley 5 mm, the trousers 3 mm beneath it)
CUFF_EXTRA = 0.005        # the turned-back cuff stands a little further out
BACKSTOP = 0.004          # a collar or skirt point at least this far outside the coat body or the body under it
WAIST_Z = 1.0             # where the coat's skirts are sewn to its body
TORSO_BONES = {"pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "clavicle_l", "upperarm_l", "lowerarm_l"}
LEG_BONES = {"thigh_l", "calf_l", "foot_l", "ball_l", "thigh_r", "calf_r", "foot_r", "ball_r"}


def load(key):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, "body_%s.glb" % key))
    body = bpy.data.objects["body"]
    arm = bpy.data.objects["Armature"]
    return body, arm


def bone_head(arm, name):
    return arm.matrix_world @ arm.data.bones[name].head_local


def weights_of(body):
    """Per body vertex: {bone: weight}."""
    names = [g.name for g in body.vertex_groups]
    out = []
    for v in body.data.vertices:
        out.append({names[g.group]: g.weight for g in v.groups if g.weight > 1e-4})
    return out


def blend(ws, fs):
    acc = {}
    for w, f in zip(ws, fs):
        for b, x in w.items():
            acc[b] = acc.get(b, 0.0) + x * f
    return acc


def top4(w):
    items = sorted(w.items(), key=lambda kv: -kv[1])[:4]
    s = sum(x for _, x in items) or 1.0
    items = [(b, x / s) for b, x in items]
    while len(items) < 4:
        items.append(("root", 0.0))
    return items


def _ang(p):
    """The angle round the body from the front, on the half x >= 0 (abs: the middle's -0.0 sorted as -pi, first)."""
    return math.atan2(abs(p.x), -(p.y - _AXIS[1]))


_AXIS = [0.0, 0.0]
V_EDGE = []                            # the front edge: (half-width, height) from the waist up to the neck


IDLE = os.path.join(HERE, "idle_pose.json")   # Balance tools/idle_pose_dump.gd: each bone's matrix at the idle's start
C_GB = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))   # Blender to Godot: (x, z, -y)


def skin_matrices(key):
    """Per bone, the matrix taking a rest-pose point to where the game's idle carries it (owner, 27 Dec 2026:
    garments are built on the body as it stands, arms down, as games build them; built with the arms out, the
    armpits bunched and crushed when they came down)."""
    with open(IDLE) as fh:
        d = json.load(fh)[key]
    raw = {}
    for b, m in d.items():
        G = Matrix(((m[0], m[1], m[2], m[3]), (m[4], m[5], m[6], m[7]), (m[8], m[9], m[10], m[11]), (0, 0, 0, 1)))
        raw[b] = C_GB.inverted() @ G @ C_GB
    # only the arms, as they hang from the chest, and the same on both sides (the garment is built on one half and
    # mirrored; the idle's own sway and turn of the body move body and garment together in the game)
    chest = raw["spine_03"].inverted()
    Mx = Matrix.Diagonal((-1, 1, 1, 1))
    out = {b: Matrix.Identity(4) for b in raw}
    for b in raw:
        if b.endswith("_l") and not any(b.startswith(x) for x in ("thigh", "calf", "foot", "ball")):
            rel = chest @ raw[b]
            out[b] = rel
            out[b[:-2] + "_r"] = Mx @ rel @ Mx
    return out


def pose_point(p, w, SK):
    acc = Vector((0, 0, 0))
    for b, x in w.items():
        acc += (SK.get(b, Matrix.Identity(4)) @ p) * x
    s = sum(w.values()) or 1.0
    return acc / s


def coat(key):
    body, arm = load(key)
    bw = weights_of(body)
    me = body.data
    co_rest = [Vector(body.matrix_world @ v.co) for v in me.vertices]
    SK = skin_matrices(key)
    posed = [pose_point(p, bw[i], SK) for i, p in enumerate(co_rest)]   # (the body as it stands in the idle)
    bvh_body = BVHTree.FromPolygons(posed, [tuple(p.vertices) for p in me.polygons])
    # landmarks from the skeleton, as posed
    neck = SK["neck_01"] @ bone_head(arm, "neck_01")
    hand = SK["hand_l"] @ bone_head(arm, "hand_l")
    elbow = SK["lowerarm_l"] @ bone_head(arm, "lowerarm_l")
    arm_dir = (hand - elbow).normalized()
    pelvis = bone_head(arm, "pelvis")
    axis = Vector((0.0, neck.y))                                   # the neck's axis, seen from above
    co = np.array([tuple(body.matrix_world @ v.co) for v in me.vertices])
    # the front of the neck at its base, and the back (the body faces -y)
    nb = co[(np.abs(co[:, 0]) < 0.02) & (co[:, 2] > neck.z - 0.04) & (co[:, 2] < neck.z + 0.0)]
    y_front = float(nb[:, 1].min())
    y_back = float(nb[:, 1].max())
    axis = Vector((0.0, (y_front + y_back) / 2))
    _AXIS[1] = axis.y
    r_neck = (y_back - y_front) / 2

    # --- the coat's body and sleeves: the body's own surface over the torso and arms, one half (x >= 0) ---
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = posed[v.index]                                         # (cut and shaped on the body arms down)
    dl = bm.verts.layers.deform.active
    names = [g.name for g in body.vertex_groups]
    keep = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.x < -1e-5:
            continue
        acc = {}
        for v in f.verts:
            for gi, w in v[dl].items():
                acc[names[gi]] = acc.get(names[gi], 0.0) + w
        top = max(acc, key=acc.get) if acc else ""
        # (the thighs' weight reaches up over the hips at the sides: those faces are the coat's too, or the waist
        # had gaps there)
        if top in TORSO_BONES or (top in ("thigh_l", "thigh_r") and c.z > WAIST_Z - 0.04):
            keep.append(f)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in set(keep)], context="FACES")
    # (the body's copies along its UV seams, one point: some sit a fraction of a mm apart and left slits at the hips)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)

    def cut(co_, no_, drop):
        """Split along a plane, then drop the faces on its far side for which drop(centre) is true."""
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co_, plane_no=no_)
        gone = [f for f in bm.faces if (f.calc_center_median() - co_).dot(no_) > 0 and drop(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=gone, context="FACES")

    # the waist, where the skirts are sewn on (level)
    shoulder = SK["upperarm_l"] @ bone_head(arm, "upperarm_l")

    def near_arm(p):
        """On the arm (now lowered beside the hips): within 7 cm of the line from the shoulder to the hand."""
        for a_, b_ in ((shoulder, elbow), (elbow, hand)):
            q = Vector((abs(p.x), p.y, p.z))
            t_ = max(0.0, min(1.0, (q - a_).dot(b_ - a_) / max((b_ - a_).length_squared, 1e-9)))
            if (q - (a_ + (b_ - a_) * t_)).length < 0.07 and q.z < shoulder.z - 0.08:
                return True
        return False
    cut(Vector((0, 0, WAIST_Z)), Vector((0, 0, -1)), lambda c: not near_arm(c))
    # the sleeves end at the wrist (square to the arm)
    cuff_pt = hand - arm_dir * 0.035
    cut(cuff_pt, arm_dir, lambda c: (c - hand).length < 0.25)
    # the neckline: a plane, low in front and high at the back, round the base of the neck (a clean curve, not the
    # body's faces); only near the neck
    # (higher in front than a round neck, owner 27 Dec 2026: the coat sits closer round the neck, a V below)
    z_nf = neck.z - 0.035                                            # in front, at the base of the throat
    z_nb = neck.z - 0.005                                            # at the back
    p0 = Vector((0, y_front, z_nf))
    p1 = Vector((0, y_back, z_nb))
    t = (p1 - p0).normalized()
    nrm = t.cross(Vector((1, 0, 0))).normalized()
    if nrm.z < 0:
        nrm = -nrm
    cut(p0, nrm, lambda c: math.hypot(c.x - axis.x, c.y - axis.y) < r_neck + 0.06)
    # the front opening: a line from the waist (8 cm off the middle) up to the neckline, a little wider above
    # (lapels open); only in front
    # the neck's opening (owner, 27 Dec 2026): round at the back and sides, the same distance from the neck all the
    # way round until the coat drops off the collarbones; from there its front edges run straight down to the
    # point of the V, at the waist (a long coat's lapels; a round neck is the other style); below the waist they
    # fall away from the body as the skirts hang open
    nsl = co[(co[:, 2] > z_nf - 0.01) & (co[:, 2] < z_nf + 0.02) & (np.hypot(co[:, 0] - axis.x, co[:, 1] - axis.y) < r_neck + 0.03)]
    nx = float(np.abs(nsl[:, 0]).max()) if len(nsl) else 0.06
    # (the collar's weight draws the coat's top in onto the chest, owner 27 Dec 2026: its front edges come in to
    # 5 cm off the middle by the collarbones, covering them and leaving the whole of the shirt's V open)
    z_cb = z_nf - 0.06
    pts = [(0.015, WAIST_Z), (0.05, z_cb), (nx + 0.012, z_nf + 0.02)]
    V_EDGE[:] = pts
    for (xa, za), (xb, zb), lo, hi in ((pts[0], pts[1], -1.0, z_cb), (pts[1], pts[2], z_cb, 9.0)):
        qa = Vector((xa, 0, za))
        t = (Vector((xb, 0, zb)) - qa).normalized()
        nrm = Vector((0, 1, 0)).cross(t).normalized()
        if nrm.x > 0:
            nrm = -nrm                                               # pointing to the middle
        cut(qa, nrm, lambda c, lo=lo, hi=hi: c.y < axis.y - 0.01 and lo <= c.z < hi)
    # anything left over that isn't joined to the coat (slivers the cuts left)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    # each point of the coat's body keeps the body's own place in its texture, for the collar's shadow map
    uvl_ = bm.loops.layers.uv.active
    UVB = {}
    for f_ in bm.faces:
        for lp in f_.loops:
            UVB.setdefault(lp.vert.index, (lp[uvl_].uv[0], 1.0 - lp[uvl_].uv[1]))
    # --- the shell: pushed out from the body, with one normal per point ---
    on_waist = {v.index for v in bm.verts if abs(v.co.z - WAIST_Z) < 1e-4 and not near_arm(v.co)}   # (the waist's own row, cut exactly there)
    shade = {}
    for v in bm.verts:
        n = v.normal.copy()
        if abs(v.co.x) < 1e-4:                     # on the middle: pushed straight out, so the mirrored half meets it
            n.x = 0.0
            n.normalize()
        off = COAT_GAP
        along = (v.co - cuff_pt).dot(arm_dir)
        off_line = ((v.co - cuff_pt) - arm_dir * along).length
        cuffness = (along + 0.07) / 0.07 if off_line < 0.08 and (v.co - hand).length < 0.3 else 0.0
        if cuffness > 0:
            off += CUFF_EXTRA * min(1.0, cuffness * 3)
            shade[v.index] = 0.62
        v.co = v.co + n * off
    bm.verts.ensure_lookup_table()

    # --- the coat hangs, it doesn't follow every curve (owner, 27 Dec 2026): from the fullest point of the chest
    # or bust down to the waist each panel drops straight, spanning the hollows under the bust and over the belly,
    # fully in front and mostly at the sides and back (a little shaping at the waist, no pinch) ---
    z_top = z_nf - 0.08                                               # below the collarbones and the armpits' fold
    def armw(v):
        return sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l"))
    AW = {v.index: armw(v) for v in bm.verts}
    torso = [v for v in bm.verts if v.co.z < z_top and AW[v.index] < 0.3]
    cyl = [(v, _ang(v.co), math.hypot(v.co.x - axis.x, v.co.y - axis.y)) for v in torso]
    # ...and over the hips below it: the coat is cut to pass over the hips, easing out to them for the last 12 cm
    # above its waist seam (otherwise the waist row sat inside the hips just under it, and the skirts had to jump
    # out to clear them: owner 27 Dec 2026, "as if the pockets were full of rocks")
    hips = co[(co[:, 2] < WAIST_Z) & (co[:, 2] > WAIST_Z - 0.14) & (np.abs(co[:, 0]) < 0.3)]
    hdx, hdy = hips[:, 0] - axis.x, hips[:, 1] - axis.y
    hang_ = np.arctan2(np.abs(hdx), -hdy)
    hrad = np.hypot(hdx, hdy)
    def hip_r(a):
        m = np.abs(hang_ - a) < 0.15
        return float(hrad[m].max()) + COAT_GAP if m.any() else 0.0
    newr = {}
    for v, a, r in cyl:
        R = r
        for w, a2, r2 in cyl:
            if w.co.z >= v.co.z and abs(a2 - a) < 0.1 and r2 > R:
                R = r2
        if v.co.z < WAIST_Z + 0.12:
            t_ = (WAIST_Z + 0.12 - v.co.z) / 0.12
            R = max(R, hip_r(a) * (t_ * t_ * (3 - 2 * t_)) + r * (1 - t_ * t_ * (3 - 2 * t_)))
        k = 1.0 if a < 0.9 else 0.95                                  # in front fully; elsewhere nearly (a waist barely taken in: below it the hips bulged)
        newr[v.index] = r + k * (R - r)
    # smoothed over its neighbours a few times (the bands it was measured in left ridges)
    tset = {v.index for v, _, _ in cyl}
    for _ in range(4):
        sm = {}
        for v, a, r in cyl:
            nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v).index in tset]
            if nb:
                sm[v.index] = 0.5 * newr[v.index] + 0.5 * sum(newr[w.index] for w in nb) / len(nb)
        for k_, x_ in sm.items():
            newr[k_] = max(x_, 0.0)
    for v, a, r in cyl:
        rn = max(newr[v.index], r)                                    # never in from where it was
        # (fading out toward the top and the sides it leaves alone, so nothing steps)
        fade = min(1.0, (z_top - v.co.z) / 0.04) * min(1.0, (0.3 - AW[v.index]) / 0.15)
        rn = r + (rn - r) * max(0.0, fade)
        v.co.x = axis.x + math.sin(a) * rn
        v.co.y = axis.y - math.cos(a) * rn
    # --- the front edges' facing: the last few cm of each turned back and rolling a little out from the body ---
    FACING = 0.055
    facing_pts = set()
    for v in bm.verts:
        if v.co.y > axis.y or v.co.z > z_nf + 0.03 or v.co.z < WAIST_Z - 0.001:
            continue
        edge_x = float(np.interp(v.co.z, [p[1] for p in V_EDGE], [p[0] for p in V_EDGE]))
        d = v.co.x - edge_x
        if 0 <= d < FACING:
            facing_pts.add(v.index)
            a = _ang(v.co)
            lift = 0.012 * (1 - d / FACING) ** 2
            v.co.x += math.sin(a) * lift
            v.co.y -= math.cos(a) * lift + lift * 0.5

    # boundary loops of the half
    def boundary_verts():
        bv = set()
        for e in bm.edges:
            if len(e.link_faces) == 1:
                bv.update(e.verts)
        return bv

    bvs = boundary_verts()

    def walk(vs):
        """A row of boundary points in the order its own edges join them (sorted by angle, a row that turns back on
        itself was sewn out of order and left holes at the hips), from the end nearest the front."""
        sv = set(vs)
        nbr = {v: [e.other_vert(v) for e in v.link_edges if len(e.link_faces) == 1 and e.other_vert(v) in sv] for v in vs}
        ends = [v for v in vs if len(nbr[v]) <= 1]
        if not vs:
            return []
        start = min(ends or vs, key=lambda v: _ang(v.co))
        out, prev, cur = [start], None, start
        while True:
            nxt = [w for w in nbr[cur] if w is not prev and w not in out]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            out.append(cur)
        if len(out) < len(vs) * 0.8:                                  # (not one row: fall back to the angle)
            return sorted(vs, key=lambda v: _ang(v.co))
        return out
    wb = [v for v in bvs if v.index in on_waist]
    if os.environ.get("GARMENT_DEBUG"):
        side = sorted([v for v in bvs if 0.13 < abs(v.co.x) < 0.22 and 0.98 < v.co.z < 1.05], key=lambda v: v.co.y)
        for v in side:
            print("SIDE", tuple(round(c, 4) for c in v.co), v.index in on_waist, len(v.link_faces))
    wm = [v for v in wb if abs(v.co.x) < 2e-4]               # (of the middle's points only the waist's own, the lowest)
    low_mid = min(wm, key=lambda v: v.co.z) if wm else None
    waist = walk([v for v in wb if abs(v.co.x) >= 2e-4 or v is low_mid])
    collar_base = [v for v in bvs if v.co.z > z_nf - 0.02 and math.hypot(v.co.x - axis.x, v.co.y - axis.y) < r_neck + 0.07
                   and v.co.x < 0.2]
    # (of the points on the back's middle, only the neckline's own: the middle's seam runs on down the back)
    mids = [v for v in collar_base if abs(v.co.x) < 2e-4]
    if mids:
        top_mid = max(mids, key=lambda v: v.co.z)
        collar_base = [v for v in collar_base if abs(v.co.x) >= 2e-4 or v is top_mid]
    collar_base = walk(collar_base)
    # thin each loop to points at least 1 cm apart along it (the cut leaves close pairs)
    def thin(vs, d=0.012):
        out = []
        for v in vs:
            if not out or (v.co - out[-1].co).length > d:
                out.append(v)
        return out
    waist = thin(waist, 0.0)
    collar_base = thin(collar_base, 0.0)

    verts_extra = []          # (co, weights-from-vertex, shade, crease)
    faces_extra = []          # lists of keys: ("b", bm vert index) or ("x", extra index)

    def add(co_, src, sh=1.0, cr=1.0):
        verts_extra.append((co_, src, sh, cr))
        return ("x", len(verts_extra) - 1)

    # --- the skirts, sewn to the waist: columns hanging from each point of the waist row ---
    hem = 0.42
    rows = 14
    sl = co[(co[:, 2] < WAIST_Z) & (co[:, 2] > hem - 0.05)]
    def hull_r(z, a):
        s = sl[np.abs(sl[:, 2] - z) < 0.03]
        if not len(s):
            return 0.0
        dx, dy = s[:, 0] - axis.x, s[:, 1] - axis.y
        ang = np.arctan2(dx, -dy)
        r = np.hypot(dx, dy)
        m = np.abs(np.angle(np.exp(1j * (ang - a)))) < 0.35
        return float(r[m].max()) if m.any() else 0.0
    # Each column's drape (owner, 27 Dec 2026: below the waist it bulged "as if the pockets were full of rocks"):
    # per row it took the most of the coat's flare and the room the hips need, which jumped out just below the waist
    # where the hips are widest. Now two smooth curves joined softly: over the hips, rising to clear them by 30% of
    # the way down and hanging straight past them, H s(f); and the coat's own flare to the hem, A f^1.2. H is the
    # least that clears the hips and legs all the way down; both are smoothed across the columns.
    FH = 0.3
    def s_(f):
        return math.sin(min(1.0, f / FH) * math.pi / 2)
    def soft(h, a_):
        return (h ** 4 + a_ ** 4) ** 0.25
    cols_info = []
    for v in waist:
        a = _ang(v.co)
        r0 = math.hypot(v.co.x - axis.x, v.co.y - axis.y)
        back = (1 - math.cos(a)) / 2                                   # 0 in front, 1 at the back
        Af = 0.08 + 0.2 * back
        H = 0.0
        for k in range(1, rows + 1):
            z = WAIST_Z - (WAIST_Z - hem) * k / rows
            f = (WAIST_Z - z) / (WAIST_Z - hem)
            ak = a + 0.3 * f * max(0.0, 1.0 - a / 0.7)
            need = hull_r(z, ak) + COAT_GAP + BACKSTOP + 0.006 + 0.012 * (1 - back) - r0
            H = max(H, need / max(s_(f), 1e-3))
        cols_info.append([v, a, r0, H, Af])
        if os.environ.get("GARMENT_DEBUG") and abs(a - 1.57) < 0.12:
            print("SIDECOL a %.2f r0 %.3f H %.3f hulls %s" % (a, r0, H, [round(hull_r(WAIST_Z - (WAIST_Z - hem) * k / rows, a), 3) for k in range(0, rows + 1, 2)]))
    for _ in range(4):
        Hs = [c[3] for c in cols_info]
        for i in range(len(cols_info)):
            lo_, hi_ = max(0, i - 1), min(len(Hs) - 1, i + 1)
            cols_info[i][3] = max(Hs[i] * 0.4 + 0.3 * Hs[lo_] + 0.3 * Hs[hi_], Hs[i] * 0.85)
    grid = []
    for v, a, r0, H, Af in cols_info:
        col_ = [("b", v.index)]
        for k in range(1, rows + 1):
            z = WAIST_Z - (WAIST_Z - hem) * k / rows
            f = (WAIST_Z - z) / (WAIST_Z - hem)
            # the front edges open a little as they hang (the panels hang apart, not across each other)
            ak = a + 0.3 * f * max(0.0, 1.0 - a / 0.7)
            r = r0 + soft(max(H, 0.0) * s_(f), Af * f ** 1.2)
            p = Vector((axis.x + math.sin(ak) * r, axis.y - math.cos(ak) * r, z))
            col_.append(add(p, v.index))
        grid.append(col_)
    for i in range(len(grid) - 1):
        for k in range(rows):
            faces_extra.append([grid[i][k], grid[i + 1][k], grid[i + 1][k + 1], grid[i][k + 1]])

    # --- the collar, sewn to the neckline: its base on the coat's own top edge, rising to the fold (at the back to
    # the nape's hairline), then its loose edge falling outside, toward the shoulders; the square tip down onto the
    # collarbone ---
    z_nape = neck.z + 0.045
    z_tip = z_nf - 0.06                                               # the collarbone, below the neckline in front
    ccols = []
    n = len(collar_base)
    if os.environ.get("GARMENT_DEBUG"):
        for v in sorted([v for v in bvs if abs(v.co.x) < 0.02 and v.co.z > 1.4], key=lambda v: v.co.z)[-6:]:
            print("MID", tuple(round(c, 4) for c in v.co), len([e for e in v.link_edges if len(e.link_faces) == 1]))
        for v in collar_base[-5:]:
            print("BASE", tuple(round(c, 4) for c in v.co), round(_ang(v.co), 3))
    FL = []
    LEAF = []
    TIP_N = 5
    for i, v in enumerate(collar_base):
        a = _ang(v.co)
        back = (1 - math.cos(a)) / 2
        out = Vector((math.sin(a), -math.cos(a), 0))
        E = v.co
        fz = (E.z + 0.03) * (1 - back) + max(z_nape, E.z + 0.03) * back
        F = Vector((E.x, E.y, fz)) + out * 0.026
        drop = (fz - E.z) + 0.035 + 0.005 * back
        L = F + Vector((0, 0, -drop)) + out * 0.032
        # the front end lies down onto the chest over its last few points, to the square tip on the collarbone (only
        # the last point pulled down stretched one long, steep triangle across the collar, lit unlike the rest:
        # owner 27 Dec 2026); its stand lowers with it, rising from the coat's front edge to its height at the back
        if i < TIP_N:
            u = i / TIP_N
            u = u * u * (3 - 2 * u)                                    # 0 at the tip, 1 where it's a collar again
            F = E + (F - E) * (0.35 + 0.65 * u)
            # (at its very end the stand rises straight from the seam, not leaning out, so it closes the corner where
            # the lapel meets the front edge instead of leaving the shirt showing in it)
            F = Vector((E.x + (F.x - E.x) * u, E.y + (F.y - E.y) * u, F.z))
            L = Vector((L.x, L.y, z_tip + (L.z - z_tip) * u)) + out * 0.01 * (1 - u)
        # its tip lies on the coat, not past the coat's front edge over the shirt (there the shirt showed in the notch
        # under it, owner 28 Dec 2026): at least 8 mm outside the edge at its height
        if i < TIP_N + 2 and L.y < axis.y:
            ex = float(np.interp(L.z, [q[1] for q in V_EDGE], [q[0] for q in V_EDGE]))
            if L.x < ex + 0.008:
                L = Vector((ex + 0.008, L.y, L.z))
        # ...and its front end runs down along the coat's front edge, just over it, so the corner where they meet is
        # the collar's (left open, the shirt showed in that corner like a seam: 28 Dec 2026)
        # (the collar's front edge parts from the coat's: it runs out from the neck to its tip on the collarbone,
        # 4.5 cm out from the coat's front edge, and the coat between the two edges is what the collar shadows:
        # laid along the coat's edge, there was no room for the shadow, owner 28 Dec 2026)
        if i == 0 and L.y < axis.y:
            ex = float(np.interp(L.z, [q[1] for q in V_EDGE], [q[0] for q in V_EDGE]))
            L = Vector((ex + 0.045, L.y, L.z))
        FL.append([E, F, L])
    # its fold and its loose edge smoothed along it (the neckline's points aren't evenly spaced or quite level, and
    # each column standing on its own rippled it like a ribbon, owner 27 Dec 2026); the tip and the back's middle
    # stay put
    for _ in range(6):
        for j in (1, 2):
            new_ = [FL[i][j].copy() for i in range(len(FL))]
            for i in range(1, len(FL) - 1):
                if i == 1 and j == 2:
                    continue
                new_[i] = FL[i][j] * 0.5 + (FL[i - 1][j] + FL[i + 1][j]) * 0.25
            for i in range(len(FL)):
                FL[i][j] = new_[i]
    for i, v in enumerate(collar_base):
        E, F, L = FL[i]
        # rows across it: the stand, a narrow crease along the fold, the leaf, and a line along its loose edge
        S1 = E.lerp(F, 0.5)
        Fa = F + (E - F).normalized() * 0.004
        Fb = F + (L - F).normalized() * 0.004
        L1 = F.lerp(L, 0.88)
        # (its own copy of the seam's point, not the coat's: shared, the lighting at the seam was averaged between
        # the coat's surface and the collar's upright stand, and a dark wedge ran across the fold, owner 27 Dec
        # 2026; the seam a shadowed line under the fold)
        # its outside (the leaf, from the fold out) the coat's own colour, with only a fine crease at the fold and a
        # faint line along its edge; its stand, under the leaf, in shadow toward the front, where the leaf lies down
        # over it and leaves a gap a finger could slip into (owner, 27 Dec 2026)
        under = 1.0
        ccols.append([add(E.copy(), v.index, under, 0.85), add(S1, v.index, under), add(Fa, v.index, under),
                      add(F, v.index, 1.0, 0.86), add(Fb, v.index), add(L1, v.index), add(L, v.index, 1.0, 0.94)])
        LEAF.extend([ccols[-1][4], ccols[-1][5], ccols[-1][6]])
    for i in range(len(ccols) - 1):
        for j in range(6):
            faces_extra.append([ccols[i][j], ccols[i + 1][j], ccols[i + 1][j + 1], ccols[i][j + 1]])
    # its front end closed: the fold at the end of each lapel is cloth all the way from its seam round to its tip
    # (left open, the shirt showed through the end of the collar, a notch of red under each lapel, 28 Dec 2026)
    if ccols:
        end = ccols[0]
        for j in range(1, 6):
            faces_extra.append([end[0], end[j], end[j + 1]])

    # --- all in one mesh, half, then mirrored ---
    bm.verts.ensure_lookup_table()
    P, S, C, W = [], [], [], []
    idx_b = {}
    for v in bm.verts:
        idx_b[v.index] = len(P)
        P.append(v.co.copy())
        S.append(shade.get(v.index, 1.0))
        C.append(1.0)
        W.append(None)
    for co_, src, sh, cr in verts_extra:
        P.append(co_.copy())
        S.append(sh)
        C.append(cr)
        W.append(src)
    def key_i(k):
        return idx_b[k[1]] if k[0] == "b" else len(bm.verts) + k[1]
    # (the shadow once baked under and outside each lapel's tip is gone: it made a thorn. The collar's shadow is
    # the two triangles on the shirt inside the V, below: owner 28 Dec 2026.)
    F = [[idx_b[v.index] for v in f.verts] for f in bm.faces]
    F += [[key_i(k) for k in q] for q in faces_extra]

    # the sewn parts wound to face out, away from the body's axis (the coat's body keeps the body's own winding)
    def faces_out(f):
        a_, b_, c_ = P[f[0]], P[f[1]], P[f[2]]
        nn = (b_ - a_).cross(c_ - a_)
        cen = (a_ + b_ + c_) / 3
        return nn.dot(Vector((cen.x - axis.x, cen.y - axis.y, 0))) >= 0
    for k in range(len(bm.faces), len(F)):
        if not faces_out(F[k]):
            F[k] = list(reversed(F[k]))

    # the backstop: every skirt and collar point outside the coat's body (its true surface) and the body itself
    shell = bmesh.new()
    for p in P[:len(bm.verts)]:
        shell.verts.new(p)
    shell.verts.ensure_lookup_table()
    for f in bm.faces:
        shell.faces.new([shell.verts[v.index] for v in f.verts])
    bvh_shell = BVHTree.FromBMesh(shell)
    nb_ = len(bm.verts)
    AWP = [AW.get(v.index, 0.0) for v in bm.verts]
    mid0 = [abs(p.x) < 2e-4 for p in P]
    # the coat's own body and sleeves held outside the Henley too (in the armpit a sleeve's inside, pushed out along
    # the arm's own normals, met the side of the chest at an angle and dipped into the arm)
    for i in range(nb_):
        loc, no, _, d = bvh_body.find_nearest(P[i])
        if loc is None:
            continue
        h = (P[i] - loc).dot(no)
        g = 0.012 if AWP[i] > 0.5 else 0.008                         # (a sleeve a little further off the arm: the idle's arms aren't quite even)
        if h < g:
            P[i] = P[i] + no * (g - h)                    # on the back's middle before the backstop moves them
    seam = {key_i(col[0]) for col in ccols}                  # the collar's copies of the seam's points
    for i in range(nb_, len(P)):
        if i in seam:                                          # (they stay exactly on the coat's: moved, the seam
            continue                                           # opened and the shirt showed through, 28 Dec 2026)
        for tree, gap in ((bvh_body, COAT_GAP + BACKSTOP),):
            loc, no, _, d = tree.find_nearest(P[i])
            if loc is None:
                continue
            h = (P[i] - loc).dot(no)
            if h < gap:
                P[i] = P[i] + no * (gap - h)
        if C[i] < 1.0:                                               # the collar also clear of the coat's body
            loc, no, _, d = bvh_shell.find_nearest(P[i])
            if loc is not None:
                h = (P[i] - loc).dot(no)
                if 0 > h > -0.03:
                    P[i] = P[i] + no * (BACKSTOP - h)

    for i in range(len(P)):                                  # kept on the middle, where the halves are sewn
        if mid0[i]:
            P[i].x = 0.0

    # bone weights: the coat's body from the body's surface under it; skirts and collar from the point they're sewn
    # to (the skirts' leg weights to the pelvis: they hang from the hips)
    def surf_w(p):
        loc, no, fi, d = bvh_body.find_nearest(p)
        poly = me.polygons[fi] if fi is not None and fi < len(me.polygons) else None
        if poly is None:
            return {"spine_01": 1.0}
        vs = [me.vertices[i] for i in poly.vertices]
        ds = [max((posed[v.index] - loc).length, 1e-5) for v in vs]
        fs = [1 / d_ for d_ in ds]
        s = sum(fs)
        return blend([bw[v.index] for v in vs], [f_ / s for f_ in fs])
    WW = []
    for i in range(len(P)):
        if W[i] is None:
            WW.append(surf_w(P[i]))
    base_w = {}
    for i in range(len(P)):
        if W[i] is not None:
            src = W[i]
            if src not in base_w:
                base_w[src] = surf_w(bm.verts[src].co)
            w = dict(base_w[src])
            for lb in list(w):
                if lb in LEG_BONES:
                    w["pelvis"] = w.get("pelvis", 0.0) + w.pop(lb)
            if C[i] >= 1.0 and P[i].z < WAIST_Z - 0.03:
                # a skirt point: carried partly by the leg nearest it, more so lower down, so the panels go with
                # the legs instead of letting them through
                f = min(1.0, (WAIST_Z - P[i].z) / (WAIST_Z - 0.42))
                side = "_l" if P[i].x > 0 else "_r"
                lw = {"thigh" + side: 0.6 * f}
                w = blend([w, lw], [1.0 - 0.6 * f, 1.0])
            WW.append(w)
    WW_full = [None] * len(P)
    j = 0
    for i in range(len(P)):
        if W[i] is None:
            WW_full[i] = WW[j]
            j += 1
    for i in range(len(P)):
        if W[i] is not None:
            WW_full[i] = WW[j]
            j += 1

    UV = [UVB.get(v.index, (0.0, 0.0)) for v in bm.verts] + [(0.0, 0.0)] * (len(P) - len(bm.verts))
    INS = [0.72] * len(P)
    for v in bm.verts:
        if v.index in facing_pts:
            INS[idx_b[v.index]] = 0.95
    for col in ccols:
        for k in col:
            INS[key_i(k)] = 0.97
    # and the coat's own cloth just below the collar's seam, whose inside shows at the corner where each lapel meets
    # the front edge (the lining's darker inside there was the last of Dustin's thorn, found with the
    # identification render: 28 Dec 2026)
    seam_pts = [P[key_i(col[0])] for col in ccols]
    for v in bm.verts:
        if min(((v.co - q).length for q in seam_pts), default=1.0) < 0.035:
            INS[idx_b[v.index]] = 0.95
    # THE COLLAR'S SHADOW (owner, 28 Dec 2026; mapped from the darkness in a photo of a shirt collar: two triangles
    # under the collar, one each side). Each: one side the collar's front edge, from where it leaves the neck to its
    # tip; one across the coat's body from the tip in to the coat's front edge; and back up. It falls on the coat
    # itself, darkest against the collar's edge, baked into the coat's own shade.
    shadow_tri = None
    if ccols:
        Nn = verts_extra[ccols[0][3][1]][0].copy()                     # the collar's top front corner, at the neck
        Tt = verts_extra[ccols[0][6][1]][0].copy()                     # its tip on the collarbone
        # (on the coat itself, not the shirt beneath: the coat's collar shadows the coat's own body, as a shirt's
        # collar does the shirt's, owner 28 Dec 2026): across the coat from the tip in to its front edge
        zm = Nn.z + 0.55 * (Tt.z - Nn.z)
        Mm = Vector((float(np.interp(zm, [q[1] for q in V_EDGE], [q[0] for q in V_EDGE])), (Nn.y + Tt.y) / 2, zm))
        shadow_tri = (Nn, Tt, Mm)

    def shadow_at(p):
        """How lit a point is under the collar (1 lit; down to 0.55 against the collar's front edge), seen from the
        front (its height and how far across), either side."""
        if shadow_tri is None or p.y > axis.y:
            return 1.0
        q = Vector((abs(p.x), p.z))
        A, B, Cc = [Vector((t_.x, t_.z)) for t_ in shadow_tri]
        def cr(o, a, b):
            return (a - o).x * (b - o).y - (a - o).y * (b - o).x
        d1, d2, d3 = cr(A, B, q), cr(B, Cc, q), cr(Cc, A, q)
        if (d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0):
            return 1.0
        # nearness to the collar's front edge (A to B), against the triangle's own depth from that edge
        e = (B - A).normalized()
        n_ = Vector((-e.y, e.x))
        dist = abs((q - A).dot(n_))
        depth = abs((Cc - A).dot(n_)) or 1e-3
        t_ = min(1.0, dist / depth)
        return 0.5 + 0.5 * t_ ** 2.5                                 # (dark against the collar's edge, easing off across)

    # drawn into a map in the body's texture (a few of the coat's points fall in the triangle: shade set on them
    # alone washed out), every texel of the faces near it shaded by where it lies on the body as it stands
    from PIL import Image, ImageFilter
    PXS = 1024
    arr = np.full((PXS, PXS), 255.0, np.float32)
    uvl = me.uv_layers[0].data
    if shadow_tri is not None:
        zs = [t_.z for t_ in shadow_tri]
        xs = [t_.x for t_ in shadow_tri]
        zlo, zhi, xlo, xhi = min(zs) - 0.02, max(zs) + 0.02, min(xs) - 0.02, max(xs) + 0.02
        for poly in me.polygons:
            pv = [posed[vi] + (posed[vi] - Vector((axis.x, axis.y, posed[vi].z))).normalized() * COAT_GAP for vi in poly.vertices]
            if all(p.y > axis.y for p in pv) or not any(zlo < p.z < zhi and xlo < abs(p.x) < xhi for p in pv):
                continue
            uv = [(uvl[li].uv[0] * PXS, (1.0 - uvl[li].uv[1]) * PXS) for li in poly.loop_indices]
            x0, x1 = int(min(u[0] for u in uv)), int(max(u[0] for u in uv)) + 1
            y0, y1 = int(min(u[1] for u in uv)), int(max(u[1] for u in uv)) + 1
            (ax, ay), (bx, by), (cx, cy) = uv[0], uv[1], uv[2]
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            for yy in range(max(0, y0), min(PXS, y1 + 1)):
                for xx in range(max(0, x0), min(PXS, x1 + 1)):
                    px_, py_ = xx + 0.5, yy + 0.5
                    w1 = ((by - cy) * (px_ - cx) + (cx - bx) * (py_ - cy)) / den
                    w2 = ((cy - ay) * (px_ - cx) + (ax - cx) * (py_ - cy)) / den
                    w3 = 1 - w1 - w2
                    if min(w1, w2, w3) < -0.02:
                        continue
                    p3 = pv[0] * w1 + pv[1] * w2 + pv[2] * w3
                    arr[yy, xx] = min(arr[yy, xx], 255.0 * shadow_at(Vector((abs(p3.x), p3.y, p3.z))))
    Image.fromarray(arr.astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.7)).save(
        os.path.join(OUT, "garment_coat_shadow_%s.png" % key))


    # mirror: the other half, sewn at the back's middle
    def mir_bone(b):
        return b[:-2] + "_r" if b.endswith("_l") else (b[:-2] + "_l" if b.endswith("_r") else b)
    N = len(P)
    on_mid = [abs(p.x) < 2e-4 for p in P]
    mi = {}
    for i in range(N):
        if on_mid[i]:
            mi[i] = i
        else:
            mi[i] = len(P)
            P.append(Vector((-P[i].x, P[i].y, P[i].z)))
            S.append(S[i])
            C.append(C[i])
            INS.append(INS[i])
            UV.append(UV[i])
            WW_full.append({mir_bone(b): x for b, x in WW_full[i].items()})
    F += [[mi[i] for i in reversed(f)] for f in F[:]]

    # outward winding: the coat's body keeps the body's; the sewn parts face away from the body's axis
    def tri_out(f):
        a_, b_, c_ = P[f[0]], P[f[1]], P[f[2]]
        nn = (b_ - a_).cross(c_ - a_)
        cen = (a_ + b_ + c_) / 3
        rad = Vector((cen.x - axis.x, cen.y - axis.y, 0))
        return nn.dot(rad) >= 0
    tris = []
    for f in F:
        for k in range(1, len(f) - 1):
            t_ = [f[0], f[k], f[k + 1]]
            if len(set(t_)) < 3:
                continue
            tris.append(t_)
    n_body = len(bm.faces)
    # (only the sewn parts are re-wound; the shell's faces are the body's own)
    shell_tris = set()
    out_tris = []
    for t_ in tris:
        out_tris.append(t_)

    # normals per point (area-weighted)
    nrms = [Vector((0, 0, 0)) for _ in P]
    for t_ in out_tris:
        a_, b_, c_ = P[t_[0]], P[t_[1]], P[t_[2]]
        nn = (b_ - a_).cross(c_ - a_)
        for k in t_:
            nrms[k] += nn
    # the leaf lit as the coat's top surface is, facing out and up (lying down onto the chest at its front end, its
    # own faces turned down and it read as a dark thorn)
    leaf_idx = set()
    for k_ in LEAF:
        i0 = key_i(k_)
        leaf_idx.update({i0, mi[i0]})
    for i in leaf_idx:
        out_ = Vector((P[i].x - axis.x, P[i].y - axis.y, 0))
        if out_.length > 1e-6:
            nrms[i] = (out_.normalized() + Vector((0, 0, 0.7))).normalized() * max(nrms[i].length, 1e-6)
    # (no occlusion or cast shadow baked in: dark under and outside the lapels, it read as a thorn and a worm)
    # back to the rest pose the body is skinned from: each point through the inverse of its own blended bone
    # matrix, so the game's skinning brings it back to where it was built
    def to_rest(i):
        M = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        for b, x in top4(WW_full[i]):
            if x > 0:
                M = M + SK.get(b, Matrix.Identity(4)) * x
        return M.inverted_safe()
    for i in range(len(P)):
        Mi = to_rest(i)
        P[i] = Mi @ P[i]
        nrms[i] = (Mi.to_3x3() @ nrms[i])
    ARMB = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    data = {
        "name": "coat", "body": key,
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n_.normalized().x, n_.normalized().z, -n_.normalized().y] for n_ in nrms],
        "shade": S, "crease": C,
        # how dark its inside is: the coat's lining 0.72; its facing (the outer cloth turned back along the front
        # edges, whose inside shows as it rolls out) and the collar's stand, the same cloth, barely darker (28 Dec
        # 2026: dark there it read as a thorn along Dustin's front edge and collar)
        "inside": INS,
        "uv": [list(u) for u in UV],
        # which part of the body each point lies over: 1 an arm (|x| past the shoulder in the T-pose), 0 the rest
        # (the tests check each against its own part: in the armpits a sleeve lies against the side, as cloth does)
        "arm": [1 if sum(x for b, x in WW_full[i].items() if b in ARMB) > 0.5 else 0 for i in range(len(P))],
        "bones": [[b for b, _ in top4(w)] for w in WW_full],
        "weights": [[x for _, x in top4(w)] for w in WW_full],
        # (Godot takes clockwise triangles as their front: the order reversed)
        "index": [i for t_ in out_tris for i in (t_[0], t_[2], t_[1])],
        "tips": [key_i(ccols[0][-1]), mi[key_i(ccols[0][-1])]] if ccols else [],
    }
    with open(os.path.join(OUT, "garment_coat_%s.json" % key), "w") as fh:
        json.dump(data, fh)
    print("coat", key, "points", len(P), "triangles", len(out_tris), "waist", len(waist), "collar", len(collar_base))


def henley(key):
    """The Henley as one sewn piece (owner, 28 Dec 2026), keeping the approved look: its crew neck, the V of its open
    placket, its level hem and its cuffs where the approved map (paint_layers.py, garment_henley_<body>.png) has
    them, measured from that map and cut cleanly in 3D; its detail (placket, pockets, yoke, cuff seams, buttons)
    still drawn from the map by the body's own texture coordinates. Built on the body as it stands in the idle, arms
    down, one half mirrored, held 5 mm off the body (over the trousers' 3 mm), then carried back to the rest pose."""
    from PIL import Image
    body, arm = load(key)
    bw = weights_of(body)
    me = body.data
    co_rest = [Vector(body.matrix_world @ v.co) for v in me.vertices]
    SK = skin_matrices(key)
    posed = [pose_point(p, bw[i], SK) for i, p in enumerate(co_rest)]
    bvh_body = BVHTree.FromPolygons(posed, [tuple(p.vertices) for p in me.polygons])
    neck = SK["neck_01"] @ bone_head(arm, "neck_01")
    hand = SK["hand_l"] @ bone_head(arm, "hand_l")
    elbow = SK["lowerarm_l"] @ bone_head(arm, "lowerarm_l")
    arm_dir = (hand - elbow).normalized()
    hand_rest = bone_head(arm, "hand_l")
    co = np.array([tuple(p) for p in co_rest])
    nb = co[(np.abs(co[:, 0]) < 0.02) & (co[:, 2] > neck.z - 0.04) & (co[:, 2] < neck.z)]
    axis = Vector((0.0, (nb[:, 1].min() + nb[:, 1].max()) / 2))
    _AXIS[1] = axis.y
    # the approved map: where the Henley is, by each body point's place in the texture
    mp = np.asarray(Image.open(os.path.join(OUT, "garment_henley_%s.png" % key)).convert("RGBA"))
    Hm, Wm = mp.shape[:2]
    uvl = me.uv_layers[0].data
    vuv = {}
    for poly in me.polygons:
        for li in poly.loop_indices:
            vuv.setdefault(me.loops[li].vertex_index, (uvl[li].uv[0], 1.0 - uvl[li].uv[1]))
    cov = np.zeros(len(co), bool)
    for vi, (u, v) in vuv.items():
        cov[vi] = mp[min(Hm - 1, int(v * Hm)), min(Wm - 1, int(u * Wm)), 0] > 127
    front = co[:, 1] < axis.y
    # its edges, measured from the map
    side = cov & front & (np.abs(co[:, 0]) > 0.035) & (np.abs(co[:, 0]) < 0.06) & (co[:, 2] > neck.z - 0.15)
    crew_f = float(co[side, 2].max())                                  # the crew neck beside the V, in front
    backm = cov & ~front & (np.abs(co[:, 0]) < 0.03) & (co[:, 2] > neck.z - 0.15)
    crew_b = float(co[backm, 2].max())                                 # at the back
    midf = cov & front & (np.abs(co[:, 0]) < 0.012) & (co[:, 2] > neck.z - 0.25) & (co[:, 2] < crew_f)
    v_bot = float(co[midf, 2].max())                                   # the bottom of the open V
    tors = cov & (np.abs(co[:, 0]) < 0.12)
    hem = float(np.percentile(co[tors, 2], 1))                         # its level hem
    armc = cov & (co[:, 2] > 1.3) & (co[:, 0] > 0.3)
    # how far its cuff is short of the hand (less a centimetre: the hidden skin runs on between the points measured)
    # (the hem needn't: the trousers cover it)
    cuff_back = hand_rest.x - float(co[armc, 0].max()) - 0.01
    print("henley", key, "crew front %.3f back %.3f V bottom %.3f hem %.3f cuff %.3f" % (crew_f, crew_b, v_bot, hem, cuff_back))

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = posed[v.index]
    dl = bm.verts.layers.deform.active
    names = [g.name for g in body.vertex_groups]
    keep = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.x < -1e-5:
            continue
        acc = {}
        for v in f.verts:
            for gi, w in v[dl].items():
                acc[names[gi]] = acc.get(names[gi], 0.0) + w
        top = max(acc, key=acc.get) if acc else ""
        if top in TORSO_BONES or (top in ("thigh_l", "thigh_r") and c.z > hem - 0.05):
            keep.append(f)
    ks = set(keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in ks], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)

    def cut(co_, no_, drop):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co_, plane_no=no_)
        gone = [f for f in bm.faces if (f.calc_center_median() - co_).dot(no_) > 0 and drop(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    shoulder = SK["upperarm_l"] @ bone_head(arm, "upperarm_l")

    def near_arm(p):
        for a_, b_ in ((shoulder, elbow), (elbow, hand)):
            q = Vector((abs(p.x), p.y, p.z))
            t_ = max(0.0, min(1.0, (q - a_).dot(b_ - a_) / max((b_ - a_).length_squared, 1e-9)))
            if (q - (a_ + (b_ - a_) * t_)).length < 0.07 and q.z < shoulder.z - 0.08:
                return True
        return False
    cut(Vector((0, 0, hem)), Vector((0, 0, -1)), lambda c: not near_arm(c))            # the level hem
    cuff_pt = hand - arm_dir * cuff_back
    cut(cuff_pt, arm_dir, lambda c: (c - hand).length < 0.25)                          # the cuffs
    # the crew neck: a plane from its front height to its back height, round the neck only
    yf = float(nb[:, 1].min())
    yb = float(nb[:, 1].max())
    p0, p1 = Vector((0, yf, crew_f)), Vector((0, yb, crew_b))
    nrm = (p1 - p0).normalized().cross(Vector((1, 0, 0))).normalized()
    if nrm.z < 0:
        nrm = -nrm
    rn = (yb - yf) / 2
    cut(p0, nrm, lambda c: math.hypot(c.x - axis.x, c.y - axis.y) < rn + 0.06)
    # the V of its open placket, in front
    wv = 0.035
    qa, qb = Vector((0.0, 0, v_bot)), Vector((wv, 0, crew_f + 0.01))
    t = (qb - qa).normalized()
    nrm = Vector((0, 1, 0)).cross(t).normalized()
    if nrm.x > 0:
        nrm = -nrm
    cut(qa, nrm, lambda c: c.y < axis.y - 0.01 and c.z > v_bot - 0.005)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    uvl_ = bm.loops.layers.uv.active
    UVB = {}
    for f_ in bm.faces:
        for lp in f_.loops:
            UVB.setdefault(lp.vert.index, (lp[uvl_].uv[0], 1.0 - lp[uvl_].uv[1]))
    GAP = 0.005
    dl0 = bm.verts.layers.deform.active
    for v in bm.verts:
        n = v.normal.copy()
        if abs(v.co.x) < 1e-4:
            n.x = 0.0
            n.normalize()
        # (its sleeves 3 mm looser: the idle's arms don't hang quite as they're built, and a sleeve fitted at 5 mm
        # dipped into the back of the upper arm)
        aw = sum(w for gi, w in v[dl0].items() if names[gi] in ("upperarm_l", "lowerarm_l"))
        v.co = v.co + n * (GAP + 0.003 * min(1.0, aw))
    bm.verts.ensure_lookup_table()
    P = [v.co.copy() for v in bm.verts]
    UV = [UVB.get(v.index, (0.0, 0.0)) for v in bm.verts]
    F = [[v.index for v in f.verts] for f in bm.faces]
    armw = {v.index: sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l")) for v in bm.verts}
    from mathutils.kdtree import KDTree
    ARM_ALL = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    tv = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) < 0.5]
    torso_kd = KDTree(len(tv))
    for k_, i in enumerate(tv):
        torso_kd.insert(posed[i], k_)
    torso_kd.balance()
    for i in range(len(P)):                                           # held off the body (a backstop)
        loc, no, _, d = bvh_body.find_nearest(P[i])
        if loc is not None:
            h = (P[i] - loc).dot(no)
            g_ = 0.004
            # a sleeve, away from the side, a little further (the idle's arms don't hang quite as built), but not in
            # the armpit's crease, where that pushed it into the side
            if armw.get(i, 0.0) > 0.5 and torso_kd.find(P[i])[2] > 0.022:
                g_ = 0.009
            if h < g_:
                P[i] = P[i] + no * (g_ - h)
        if abs(bm.verts[i].co.x) < 1e-4:
            P[i].x = 0.0
    # and part by part, as the fit test measures it: a sleeve point against the arm's own skin (by the nearest arm
    # point's normal), so a point by the armpit that clears the side doesn't sit inside the arm
    pn = [Vector((0, 0, 0)) for _ in posed]
    for poly in me.polygons:
        vs_ = list(poly.vertices)
        a_, b_, c_ = posed[vs_[0]], posed[vs_[1]], posed[vs_[2]]
        fn = (b_ - a_).cross(c_ - a_)
        for vi in vs_:
            pn[vi] += fn
    av = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) >= 0.5]
    arm_kd = KDTree(len(av))
    for k_, i in enumerate(av):
        arm_kd.insert(posed[i], k_)
    arm_kd.balance()
    for i in range(len(P)):
        if armw.get(i, 0.0) <= 0.5:
            continue
        _, k_, d_ = arm_kd.find(P[i])
        if d_ > 0.02:
            continue
        j = av[k_]
        nj = pn[j].normalized()
        h = (P[i] - posed[j]).dot(nj)
        if h < 0.004:
            P[i] = P[i] + nj * (0.004 - h)

    def surf_w(p):
        loc, no, fi, d = bvh_body.find_nearest(p)
        poly = me.polygons[fi] if fi is not None and fi < len(me.polygons) else None
        if poly is None:
            return {"spine_01": 1.0}
        vs = list(poly.vertices)
        ds = [max((posed[vi] - loc).length, 1e-5) for vi in vs]
        fs = [1 / d_ for d_ in ds]
        s_ = sum(fs)
        return blend([bw[vi] for vi in vs], [f_ / s_ for f_ in fs])
    WW = [surf_w(p) for p in P]

    def mir_bone(b):
        return b[:-2] + "_r" if b.endswith("_l") else (b[:-2] + "_l" if b.endswith("_r") else b)
    N = len(P)
    mi = {}
    for i in range(N):
        if abs(P[i].x) < 2e-4:
            mi[i] = i
        else:
            mi[i] = len(P)
            P.append(Vector((-P[i].x, P[i].y, P[i].z)))
            UV.append(UV[i])
            WW.append({mir_bone(b): x for b, x in WW[i].items()})
    F += [[mi[i] for i in reversed(f)] for f in F[:]]
    tris = [[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1) if len({f[0], f[k], f[k + 1]}) == 3]
    nrms = [Vector((0, 0, 0)) for _ in P]
    for t_ in tris:
        nn = (P[t_[1]] - P[t_[0]]).cross(P[t_[2]] - P[t_[0]])
        for k in t_:
            nrms[k] += nn
    for i in range(len(P)):
        M = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        for b, x in top4(WW[i]):
            if x > 0:
                M = M + SK.get(b, Matrix.Identity(4)) * x
        Mi = M.inverted_safe()
        P[i] = Mi @ P[i]
        nrms[i] = Mi.to_3x3() @ nrms[i]
    ARMB = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    data = {
        "name": "henley", "body": key, "map": "garment_henley", "slot": "base", "gap": GAP,
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n_.normalized().x, n_.normalized().z, -n_.normalized().y] for n_ in nrms],
        "shade": [1.0] * len(P), "crease": [1.0] * len(P), "inside": [0.95] * len(P),
        "uv": [list(u) for u in UV],
        "arm": [1 if sum(x for b, x in WW[i].items() if b in ARMB) > 0.5 else 0 for i in range(len(P))],
        "bones": [[b for b, _ in top4(w)] for w in WW],
        "weights": [[x for _, x in top4(w)] for w in WW],
        "index": [i for t_ in tris for i in (t_[0], t_[2], t_[1])],
        "tips": [],
    }
    with open(os.path.join(OUT, "garment_henley_%s.json" % key), "w") as fh:
        json.dump(data, fh)
    print("henley", key, "points", len(P), "triangles", len(tris))


def sweater(key):
    """Good Road's knit turtleneck sweater as one sewn piece (owner, 28 Dec 2026): its body and sleeves where the
    town's mask has the shirt (level hem with its ribbed band, clean cuffs), its knit and shoulder seams drawn from
    the mask; its turtleneck the same cloth carried up the neck, thicker than the rest (a real fitted roll, taller at
    the nape than in front), its top edge turned down over itself in a rolled fold. Built on the body in the idle,
    one half mirrored, 6 mm off the body (the neck 10 mm), then carried back to rest."""
    # its map, made with the town's mask (paint_layers.py): R the sweater, G its knit and ribbed band, B where it
    # hides the body
    from PIL import Image
    body, arm = load(key)
    bw = weights_of(body)
    me = body.data
    co_rest = [Vector(body.matrix_world @ v.co) for v in me.vertices]
    SK = skin_matrices(key)
    posed = [pose_point(p, bw[i], SK) for i, p in enumerate(co_rest)]
    bvh_body = BVHTree.FromPolygons(posed, [tuple(p.vertices) for p in me.polygons])
    neck = SK["neck_01"] @ bone_head(arm, "neck_01")
    hand = SK["hand_l"] @ bone_head(arm, "hand_l")
    elbow = SK["lowerarm_l"] @ bone_head(arm, "lowerarm_l")
    arm_dir = (hand - elbow).normalized()
    hand_rest = bone_head(arm, "hand_l")
    co = np.array([tuple(p) for p in co_rest])
    nb = co[(np.abs(co[:, 0]) < 0.02) & (co[:, 2] > neck.z - 0.04) & (co[:, 2] < neck.z)]
    axis = Vector((0.0, (nb[:, 1].min() + nb[:, 1].max()) / 2))
    _AXIS[1] = axis.y
    # the approved map: where the Henley is, by each body point's place in the texture
    mp = np.asarray(Image.open(os.path.join(OUT, "garment_sweater_%s.png" % key)).convert("RGBA"))
    Hm, Wm = mp.shape[:2]
    uvl = me.uv_layers[0].data
    vuv = {}
    for poly in me.polygons:
        for li in poly.loop_indices:
            vuv.setdefault(me.loops[li].vertex_index, (uvl[li].uv[0], 1.0 - uvl[li].uv[1]))
    cov = np.zeros(len(co), bool)
    for vi, (u, v) in vuv.items():
        cov[vi] = mp[min(Hm - 1, int(v * Hm)), min(Wm - 1, int(u * Wm)), 0] > 127
    front = co[:, 1] < axis.y
    # its edges, measured from the map
    nk = cov & (np.abs(co[:, 0]) < 0.06) & (co[:, 2] > neck.z - 0.1)
    # the turtleneck's top, in front and at the nape: as tall as a real roll collar (a hand under the jaw in front,
    # higher behind), from the eyes' height; never lower than the town's painted one
    ez = float(np.mean([(o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("eyes")
                        for v in o.data.vertices]))
    tn_f = max(float(co[nk & front, 2].max()), ez - 0.15)
    tn_b = max(float(co[nk & ~front, 2].max()), ez - 0.115)
    tors = cov & (np.abs(co[:, 0]) < 0.12)
    # its level hem: 1.5 cm below the painted one, at the foot of its ribbed band (the map carries the band on down)
    hem = float(np.percentile(co[tors, 2], 1)) + 0.005
    armc = cov & (co[:, 2] > 1.3) & (co[:, 0] > 0.3)
    cuff_back = hand_rest.x - float(co[armc, 0].max()) - 0.015         # (1.5 cm on; 2 cm met the hand)
    print("sweater", key, "neck front %.3f back %.3f hem %.3f cuff %.3f" % (tn_f, tn_b, hem, cuff_back))

    rn0 = (float(nb[:, 1].max()) - float(nb[:, 1].min())) / 2
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = posed[v.index]
    dl = bm.verts.layers.deform.active
    names = [g.name for g in body.vertex_groups]
    keep = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.x < -1e-5:
            continue
        acc = {}
        for v in f.verts:
            for gi, w in v[dl].items():
                acc[names[gi]] = acc.get(names[gi], 0.0) + w
        top = max(acc, key=acc.get) if acc else ""
        if top in TORSO_BONES or (top in ("thigh_l", "thigh_r") and c.z > hem - 0.05):
            keep.append(f)
        elif top in ("head", "Head") and c.z < tn_b + 0.01 and math.hypot(c.x - axis.x, c.y - axis.y) < rn0 + 0.015:
            keep.append(f)                                            # (the neck under the jaw, for its roll)
    ks = set(keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in ks], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)

    def cut(co_, no_, drop):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co_, plane_no=no_)
        gone = [f for f in bm.faces if (f.calc_center_median() - co_).dot(no_) > 0 and drop(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    shoulder = SK["upperarm_l"] @ bone_head(arm, "upperarm_l")

    def near_arm(p):
        for a_, b_ in ((shoulder, elbow), (elbow, hand)):
            q = Vector((abs(p.x), p.y, p.z))
            t_ = max(0.0, min(1.0, (q - a_).dot(b_ - a_) / max((b_ - a_).length_squared, 1e-9)))
            if (q - (a_ + (b_ - a_) * t_)).length < 0.05 and q.z < shoulder.z - 0.08:   # (the sleeve, not the hip beside the hand)
                return True
        return False
    cut(Vector((0, 0, hem)), Vector((0, 0, -1)), lambda c: not near_arm(c))            # the level hem
    cuff_pt = hand - arm_dir * cuff_back
    # the cuffs (the sleeve's own faces only: the hip beside the hand is past the cuff's plane too, and lost a
    # notch out of the hem)
    cut(cuff_pt, arm_dir, lambda c: (c - hand).length < 0.25 and near_arm(c))
    # the turtleneck's top: a plane from its front height to its height at the nape, round the neck only
    yf = float(nb[:, 1].min())
    yb = float(nb[:, 1].max())
    p0, p1 = Vector((0, yf, tn_f)), Vector((0, yb, tn_b))
    nrm = (p1 - p0).normalized().cross(Vector((1, 0, 0))).normalized()
    if nrm.z < 0:
        nrm = -nrm
    rn = (yb - yf) / 2
    cut(p0, nrm, lambda c: math.hypot(c.x - axis.x, c.y - axis.y) < rn + 0.06)
    # (the head isn't part of it: anything left above the neck's top plane, by the face, goes)
    gone = [f for f in bm.faces if (f.calc_center_median() - p0).dot(nrm) > 0]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    uvl_ = bm.loops.layers.uv.active
    UVB = {}
    for f_ in bm.faces:
        for lp in f_.loops:
            UVB.setdefault(lp.vert.index, (lp[uvl_].uv[0], 1.0 - lp[uvl_].uv[1]))
    GAP = 0.006
    dl0 = bm.verts.layers.deform.active
    for v in bm.verts:
        n = v.normal.copy()
        if abs(v.co.x) < 1e-4:
            n.x = 0.0
            n.normalize()
        # (the sleeves 3 mm looser, as the Henley's; the turtleneck thicker, easing in over the shoulders' top)
        aw = sum(w for gi, w in v[dl0].items() if names[gi] in ("upperarm_l", "lowerarm_l"))
        tn = max(0.0, min(1.0, (v.co.z - (neck.z - 0.06)) / 0.04))
        # (and its cuffs eased out over their last 4 cm, so the wrist, which turns with the hand, stays inside them:
        # fitted, the skin came through the cuff's edge in a zigzag)
        dc = (Vector((abs(v.co.x), v.co.y, v.co.z)) - cuff_pt).dot(-arm_dir)
        ease = 0.006 * max(0.0, 1.0 - dc / 0.04) if aw > 0.3 and dc > -0.01 else 0.0
        v.co = v.co + n * (GAP + 0.003 * min(1.0, aw) + 0.004 * tn + ease)
    bm.verts.ensure_lookup_table()
    P = [v.co.copy() for v in bm.verts]
    UV = [UVB.get(v.index, (0.0, 0.0)) for v in bm.verts]
    # (where the sweater runs on past the painted sweater, up the neck, its points take the texture place of the
    # nearest point that's on it: the neck's own lies on another island of the texture, and a face between the two
    # drew a stripe from across the whole texture down the front)
    Hm_, Wm_ = mp.shape[:2]
    on_ = [mp[min(Hm_ - 1, int(u[1] * Hm_)), min(Wm_ - 1, int(u[0] * Wm_)), 0] > 127 for u in UV]
    from mathutils.kdtree import KDTree as _KD
    kd_on = _KD(sum(on_))
    for i_, ok_ in enumerate(on_):
        if ok_:
            kd_on.insert(bm.verts[i_].co, i_)
    kd_on.balance()
    for i_, ok_ in enumerate(on_):
        if not ok_:
            UV[i_] = UV[kd_on.find(bm.verts[i_].co)[1]]
    F = [[v.index for v in f.verts] for f in bm.faces]
    armw = {v.index: sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l")) for v in bm.verts}
    from mathutils.kdtree import KDTree
    ARM_ALL = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    tv = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) < 0.5]
    torso_kd = KDTree(len(tv))
    for k_, i in enumerate(tv):
        torso_kd.insert(posed[i], k_)
    torso_kd.balance()
    for i in range(len(P)):                                           # held off the body (a backstop)
        loc, no, _, d = bvh_body.find_nearest(P[i])
        if loc is not None:
            h = (P[i] - loc).dot(no)
            g_ = 0.004
            # a sleeve, away from the side, a little further (the idle's arms don't hang quite as built), but not in
            # the armpit's crease, where that pushed it into the side
            if armw.get(i, 0.0) > 0.5 and torso_kd.find(P[i])[2] > 0.022:
                g_ = 0.009
            if h < g_:
                P[i] = P[i] + no * (g_ - h)
        if abs(bm.verts[i].co.x) < 1e-4:
            P[i].x = 0.0
    # and part by part, as the fit test measures it: a sleeve point against the arm's own skin (by the nearest arm
    # point's normal), so a point by the armpit that clears the side doesn't sit inside the arm
    pn = [Vector((0, 0, 0)) for _ in posed]
    for poly in me.polygons:
        vs_ = list(poly.vertices)
        a_, b_, c_ = posed[vs_[0]], posed[vs_[1]], posed[vs_[2]]
        fn = (b_ - a_).cross(c_ - a_)
        for vi in vs_:
            pn[vi] += fn
    av = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) >= 0.5]
    arm_kd = KDTree(len(av))
    for k_, i in enumerate(av):
        arm_kd.insert(posed[i], k_)
    arm_kd.balance()
    for i in range(len(P)):
        on_arm = armw.get(i, 0.0) > 0.5                              # (every point: the hem over the seat too)
        _, k_, d_ = (arm_kd if on_arm else torso_kd).find(P[i])
        if d_ > 0.02:
            continue
        j = (av if on_arm else tv)[k_]
        nj = pn[j].normalized()
        h = (P[i] - posed[j]).dot(nj)
        if h < 0.0045:
            P[i] = P[i] + nj * (0.0045 - h)
            if abs(bm.verts[i].co.x) < 1e-4:
                P[i].x = 0.0

    # the turtleneck's rolled top: its top edge turned down over itself, sewn on at that edge (the same loop of
    # points), a rounded rim and then a band lying 7 mm out from it, 3 cm deep
    edges = {}
    top_v = set()
    for f_ in F:
        for k_ in range(len(f_)):
            e = tuple(sorted((f_[k_], f_[(k_ + 1) % len(f_)])))
            edges[e] = edges.get(e, 0) + 1
    # (its top edge alone: the edge points by the top's plane, offset as they are)
    def by_top(v_):
        return abs((P[v_] - p0).dot(nrm)) < 0.02 and math.hypot(P[v_].x - axis.x, P[v_].y - axis.y) < rn + 0.05
    # (not the half's own middle edge, which is open until it's mirrored: walked into, it stood a fin up the front)
    bnd = [e for e, c_ in edges.items() if c_ == 1 and by_top(e[0]) and by_top(e[1])
           and not (abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)]
    nbr = {}
    for e in bnd:
        nbr.setdefault(e[0], []).append(e[1])
        nbr.setdefault(e[1], []).append(e[0])
    ends = [v_ for v_, ns in nbr.items() if len(ns) == 1]
    start = min(ends, key=lambda v_: P[v_].y) if ends else (min(nbr, key=lambda v_: P[v_].y) if nbr else None)
    loop = []
    if start is not None:                                             # walked edge by edge (rule 64)
        prev, cur = None, start
        while cur is not None and cur not in loop:
            loop.append(cur)
            nx = [w_ for w_ in nbr[cur] if w_ != prev and w_ not in loop]
            prev, cur = cur, (nx[0] if nx else None)
    # the rim, then the turned-down band lying 7 mm out over the sweater itself, all the way down past the seam
    # where the collar meets the body (owner, 28 Dec 2026: it stopped up on the neck): its foot 1.5 cm below the
    # neck's base, low in front, higher behind
    from mathutils.bvhtree import BVHTree as _BV
    sw_tree = _BV.FromPolygons(P, F)
    z_nf, z_nb = neck.z - 0.055, neck.z + 0.015                       # the neck's base, in front and behind
    rows = [loop]
    NR_ = 7
    walk = {}                                                         # each column's top and foot on the sweater
    for r_ in range(2 + NR_):
        row = []
        for v_ in loop:
            p = P[v_]
            o = Vector((p.x - axis.x, p.y - axis.y, 0.0))
            o = o.normalized() if o.length > 1e-6 else Vector((0, -1, 0))
            if abs(p.x) < 2e-4:
                o.x = 0.0
                o.normalize()
            if r_ == 0:
                q = p + o * 0.004 + Vector((0, 0, 0.005))
            elif r_ == 1:
                q = p + o * 0.008 + Vector((0, 0, 0.002))
            else:
                f_ = (r_ - 1) / NR_
                back = max(0.0, min(1.0, (p.y - (axis.y - rn)) / (2 * rn)))
                z_end = (z_nf + (z_nb - z_nf) * back) - 0.015
                # down the sweater's own surface, a step at a time (straight across from the neck, rays shot out
                # past the shoulders' slope and stood the band out in flaps)
                # (between the top edge and the foot, each point laid on the sweater's surface beneath it: a column
                # walked down step by step wandered and crossed its neighbours)
                if v_ not in walk or not isinstance(walk[v_], tuple):
                    foot, _, _, _ = sw_tree.find_nearest(Vector((p.x, p.y, z_end)) + o * 0.03)
                    walk[v_] = (p - Vector((0, 0, 0.012)), foot if foot is not None else p + Vector((0, 0, z_end - p.z)))
                a_, b_ = walk[v_]
                tgt = a_ + (b_ - a_) * ((r_ - 2) / (NR_ - 1))
                loc, hn, _, _ = sw_tree.find_nearest(tgt)
                if loc is None:
                    loc, hn = tgt, o
                hn = hn if hn.dot(o) + hn.z * 0.3 > 0 else -hn
                q = loc + hn * 0.007
            if abs(p.x) < 2e-4:
                q.x = 0.0
            row.append(len(P))
            P.append(q)
            UV.append(UV[v_])
            armw[len(P) - 1] = 0.0
            top_v.add(len(P) - 1)
        rows.append(row)
    fold_of = {}
    fold_f = {}
    for ri, r_ in enumerate(rows[1:]):
        for j_, v_ in enumerate(r_):
            fold_of[v_] = loop[j_]
            fold_f[v_] = max(0.0, (ri - 2) / (len(rows) - 4)) if len(rows) > 4 else 0.0
    # its faces facing out (the order checked against the neck's outward direction)
    for r0, r1 in zip(rows, rows[1:]):
        for j_ in range(len(loop) - 1):
            qd = [r0[j_], r0[j_ + 1], r1[j_ + 1], r1[j_]]
            nn = (P[qd[1]] - P[qd[0]]).cross(P[qd[3]] - P[qd[0]])
            c_ = (P[qd[0]] + P[qd[2]]) / 2
            o = Vector((c_.x - axis.x, c_.y - axis.y, 0.0))
            # (the rim and band face out from the neck; the turn faces up)
            if nn.dot(o) + nn.z * 0.2 < 0:
                qd.reverse()
            F.append(qd)
    # (the turned-down band held out over the roll beneath it, where the neck flares to the shoulders at its sides)
    for v_ in top_v:
        loc, no, _, d = bvh_body.find_nearest(P[v_])
        if loc is not None:
            h = (P[v_] - loc).dot(no)
            if h < 0.013:
                P[v_] = P[v_] + no * (0.013 - h)
                if abs(P[v_].x) < 2e-4 or abs(P[fold_of[v_]].x) < 2e-4:
                    P[v_].x = 0.0
    print("sweater", key, "rolled top", len(loop), "points round")

    # its loose edges rounded (owner, 28 Dec 2026: a cut edge read hard, turning at right angles): the fold's foot
    # and the cuffs each roll under in a curl a few millimetres across, back in towards the cloth beneath
    copy_of = {}                                                      # (a curl's point: the edge point it's from)

    def curl(edge, down_of, out_of, steps):
        rows_c = [edge]
        for k_, (dn, ot) in enumerate(steps):
            row = []
            for v_ in edge:
                q = P[v_] + down_of(v_) * dn - out_of(v_) * ot
                if abs(P[v_].x) < 2e-4:
                    q.x = 0.0
                row.append(len(P))
                P.append(q)
                UV.append(UV[v_])
                armw[len(P) - 1] = armw.get(v_, 0.0)
                copy_of[len(P) - 1] = v_
            rows_c.append(row)
        closed = len(edge) > 2 and (P[edge[0]] - P[edge[-1]]).length < 0.02 and abs(P[edge[0]].x) > 2e-4
        for r0, r1 in zip(rows_c, rows_c[1:]):
            for j_ in range(len(edge) - (0 if closed else 1)):
                j2 = (j_ + 1) % len(edge)
                qd = [r0[j_], r0[j2], r1[j2], r1[j_]]
                nn = (P[qd[1]] - P[qd[0]]).cross(P[qd[3]] - P[qd[0]])
                cc_ = (P[qd[0]] + P[qd[2]]) / 2
                centre = P[edge[j_]] - out_of(edge[j_]) * 0.003       # (facing out from the curl's own middle)
                if nn.dot(cc_ - centre) < 0:
                    qd.reverse()
                F.append(qd)
        return rows_c
    # the fold's foot, curling in towards the sweater beneath it
    foot = rows[-1]
    prev_r = rows[-2]
    f_down = {v_: (P[v_] - P[prev_r[j_]]).normalized() for j_, v_ in enumerate(foot)}
    f_out = {}
    for v_ in foot:
        loc, _, _, _ = sw_tree.find_nearest(P[v_])
        f_out[v_] = (P[v_] - loc).normalized() if loc is not None else f_down[v_].cross(Vector((0, 0, 1)))
    foot_curl = curl(foot, lambda v_: f_down[v_], lambda v_: f_out[v_],
                     [(0.002, 0.0015), (0.0015, 0.0045), (-0.006, 0.0055)])
    # the cuffs' edge loop, walked round
    cedges = {}
    for f_ in F:
        for k_ in range(len(f_)):
            e = tuple(sorted((f_[k_], f_[(k_ + 1) % len(f_)])))
            cedges[e] = cedges.get(e, 0) + 1

    def at_cuff(v_):
        return v_ < len(bm.verts) and abs((P[v_] - cuff_pt).dot(arm_dir)) < 0.012 and armw.get(v_, 0.0) > 0.3
    cb = [e for e, c_ in cedges.items() if c_ == 1 and at_cuff(e[0]) and at_cuff(e[1])]
    cn = {}
    for e in cb:
        cn.setdefault(e[0], []).append(e[1])
        cn.setdefault(e[1], []).append(e[0])
    cloop = []
    if cn:
        prev, cur = None, next(iter(cn))
        while cur is not None and cur not in cloop:
            cloop.append(cur)
            nx = [w_ for w_ in cn[cur] if w_ != prev and w_ not in cloop]
            prev, cur = cur, (nx[0] if nx else None)

    def c_out(v_):
        r = P[v_] - cuff_pt
        r = r - arm_dir * r.dot(arm_dir)
        return r.normalized() if r.length > 1e-6 else Vector((0, 0, -1))
    # (the cuff's curl turning in to 7.5 mm off the wrist, however loose the cuff: seen into a sleeve, a gap between
    # its curl and the wrist let the background through; the curl rows as fractions of that depth)
    c_depth = {}
    for v_ in cloop:
        loc, _, _, _ = bvh_body.find_nearest(P[v_])
        c_depth[v_] = max(0.004, ((P[v_] - loc).length if loc is not None else 0.01) - 0.0075)
    def c_in(v_):
        return c_out(v_) * (c_depth[v_] / 0.0042)
    cuff_curl = curl(cloop, lambda v_: arm_dir, c_in, [(0.002, 0.0012), (0.0015, 0.0035), (-0.01, 0.0042)]) if cloop else []
    # the hem: its edge back on its level after the holding off moved its points by different amounts (it stepped,
    # and the band looked uneven, owner 29 Dec 2026), then rounded as the cuffs are
    hedges = {}
    for f_ in F:
        for k_ in range(len(f_)):
            e = tuple(sorted((f_[k_], f_[(k_ + 1) % len(f_)])))
            hedges[e] = hedges.get(e, 0) + 1

    def at_hem(v_):
        return v_ < len(bm.verts) and abs(P[v_].z - hem) < 0.006 and armw.get(v_, 0.0) <= 0.3
    hb = [e for e, c_ in hedges.items() if c_ == 1 and at_hem(e[0]) and at_hem(e[1])
          and not (abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)]
    hn_ = {}
    for e in hb:
        hn_.setdefault(e[0], []).append(e[1])
        hn_.setdefault(e[1], []).append(e[0])
    hloop = []
    if hn_:
        ends_h = [v_ for v_, ns in hn_.items() if len(ns) == 1]
        cur = min(ends_h, key=lambda v_: P[v_].y) if ends_h else next(iter(hn_))
        prev = None
        while cur is not None and cur not in hloop:
            hloop.append(cur)
            nx = [w_ for w_ in hn_[cur] if w_ != prev and w_ not in hloop]
            prev, cur = cur, (nx[0] if nx else None)
    for v_ in hloop:
        P[v_].z = hem
    # (and the points just above it eased onto a smooth line too, a band's depth up)
    for i in range(len(bm.verts)):
        if i not in hloop and armw.get(i, 0.0) <= 0.3 and hem < P[i].z < hem + 0.012:
            P[i].z = max(P[i].z, hem + 0.004)

    def h_out(v_):
        o = Vector((P[v_].x - axis.x, P[v_].y - axis.y, 0.0))
        o = o.normalized() if o.length > 1e-6 else Vector((0, -1, 0))
        if abs(P[v_].x) < 2e-4:
            o.x = 0.0
            o.normalize()
        return o
    hem_curl = curl(hloop, lambda v_: Vector((0, 0, -1)), h_out, [(0.002, 0.001), (0.0015, 0.0025), (-0.008, 0.0028)]) if hloop else []
    print("sweater", key, "hem", len(hloop), "points")
    print("sweater", key, "curls: fold", len(foot), "cuff", len(cloop))

    # ribbed: the turtleneck, its fold and the cuffs (owner, 28 Dec 2026): each point's place round the neck or the
    # arm, for the game to draw the ribs by (in metres round, the same on both halves)
    RIB = {}
    for i in range(len(P)):
        src = copy_of.get(i, fold_of.get(i, i))
        p = P[src]
        back = max(0.0, min(1.0, (p.y - (axis.y - rn)) / (2 * rn)))
        z_base = z_nf + (z_nb - z_nf) * back
        if i in fold_of or i in copy_of and copy_of[i] in set(foot) or (i < len(bm.verts) and p.z > z_base and
                                                                         math.hypot(p.x - axis.x, p.y - axis.y) < rn + 0.03):
            if armw.get(src, 0.0) <= 0.3:
                RIB[i] = abs(math.atan2(p.x - axis.x, -(p.y - axis.y))) * rn
                continue
        # the cuffs' and hem's ribbed bands: every point of the sleeves and lower body carries its distance from
        # the edge (10 + metres), so the band's top is cut cleanly where it falls in a face, 3.5 cm from the edge
        # (a point's own flag made it a zigzag), and its place round at a set radius (so the ribs run straight)
        if armw.get(src, 0.0) > 0.3:
            dc_ = (P[src] - cuff_pt).dot(-arm_dir)
            if i in copy_of:
                dc_ = 0.0
            r = P[src] - cuff_pt
            r = r - arm_dir * r.dot(arm_dir)
            b1 = Vector((0, 0, -1)) - arm_dir * arm_dir.z
            b1.normalize()
            b2 = arm_dir.cross(b1)
            RIB[i] = (abs(math.atan2(r.dot(b2), r.dot(b1))) * 0.045, 10.0 + max(0.0, min(dc_, 0.5)))
        elif i < len(bm.verts) or i in copy_of:
            dz = P[src].z - hem
            RIB[i] = (abs(math.atan2(P[src].x - axis.x, -(P[src].y - axis.y))) * 0.15, 10.0 + max(0.0, min(dz, 0.5)))
    # what takes the collar's shadow: the sweater itself, not the fold or the curls
    # (and only where it has its own texture place: up the neck, under the fold, it borrows one)
    SHAD = [1.0 if (i < len(bm.verts) and on_[i]) else 0.0 for i in range(len(P))]
    foot_pts = list(foot)

    def surf_w(p):
        loc, no, fi, d = bvh_body.find_nearest(p)
        poly = me.polygons[fi] if fi is not None and fi < len(me.polygons) else None
        if poly is None:
            return {"spine_01": 1.0}
        vs = list(poly.vertices)
        ds = [max((posed[vi] - loc).length, 1e-5) for vi in vs]
        fs = [1 / d_ for d_ in ds]
        s_ = sum(fs)
        return blend([bw[vi] for vi in vs], [f_ / s_ for f_ in fs])
    # (each point the weights of the body point it was made from, carried through the cuts: taken from the nearest
    # face instead, the throat took the clavicles' and the neck's, and sank into the body at rest)
    own_w = {}
    for v in bm.verts:
        w_ = {names[gi]: x for gi, x in v[dl].items() if x > 1e-4}
        if w_:
            sw = sum(w_.values())
            own_w[v.index] = {k_: x / sw for k_, x in w_.items()}
    WW = [own_w.get(fold_of.get(i, i)) or surf_w(P[fold_of[i]] if i in fold_of else p) for i, p in enumerate(P)]
    # (the turned-down band moves with the neck at its top and with the shoulders and back it lies on at its foot:
    # carried by the neck alone, its foot sank into the upper back as the head moved)
    for i, f_ in fold_f.items():
        if f_ > 0:
            WW[i] = blend([WW[i], surf_w(P[i])], [1.0 - f_, f_])
    for i, v_ in copy_of.items():                                      # (a curl moves with its edge)
        WW[i] = WW[v_]

    def mir_bone(b):
        return b[:-2] + "_r" if b.endswith("_l") else (b[:-2] + "_l" if b.endswith("_r") else b)
    N = len(P)
    mi = {}
    for i in range(N):
        if abs(P[i].x) < 2e-4:
            mi[i] = i
        else:
            mi[i] = len(P)
            P.append(Vector((-P[i].x, P[i].y, P[i].z)))
            UV.append(UV[i])
            WW.append({mir_bone(b): x for b, x in WW[i].items()})
            if i in RIB:
                RIB[len(P) - 1] = RIB[i]
            SHAD.append(SHAD[i])
    F += [[mi[i] for i in reversed(f)] for f in F[:]]
    tris = [[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1) if len({f[0], f[k], f[k + 1]}) == 3]
    nrms = [Vector((0, 0, 0)) for _ in P]
    for t_ in tris:
        nn = (P[t_[1]] - P[t_[0]]).cross(P[t_[2]] - P[t_[0]])
        for k in t_:
            nrms[k] += nn
    for i in range(len(P)):
        M = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        for b, x in top4(WW[i]):
            if x > 0:
                M = M + SK.get(b, Matrix.Identity(4)) * x
        Mi = M.inverted_safe()
        P[i] = Mi @ P[i]
        nrms[i] = Mi.to_3x3() @ nrms[i]
    # (and the cuffs' and hem's curls, both sides, held 6 mm off the body at rest too, by its own points' normals as the fit test
    # measures: the right arm's, carried back from its mirrored pose, came to sit closer)
    from mathutils.kdtree import KDTree as _KD2
    m3 = body.matrix_world.to_3x3()
    rest_n = [(m3 @ v.normal).normalized() for v in me.vertices]
    rest_p = [Vector(body.matrix_world @ v.co) for v in me.vertices]
    kd_r = _KD2(len(rest_p))
    for k_, p_ in enumerate(rest_p):
        kd_r.insert(p_, k_)
    kd_r.balance()
    curls = set(copy_of) | {mi[i] for i in copy_of}
    curls |= {i for i in range(len(P)) if P[i].z < hem + 0.05 and armw.get(i if i < N else 0, 0.0) <= 0.3}
    for i in curls:                                                   # (the hem's too, and the band above it)
        _, j_, d_ = kd_r.find(P[i])
        h = (P[i] - rest_p[j_]).dot(rest_n[j_])
        if h < 0.0088:                                                # (the idle sways the hips a little more)
            P[i] = P[i] + rest_n[j_] * (0.0088 - h)
    # (a face across a seam of the body's texture spans the whole texture between its corners, and would draw
    # through the collar's shadow there in thin dark lines: its corners don't take the shadow)
    for t_ in tris:
        us = [UV[k] for k in t_]
        if max(abs(us[0][0] - us[1][0]), abs(us[1][0] - us[2][0]), abs(us[0][0] - us[2][0]),
               abs(us[0][1] - us[1][1]), abs(us[1][1] - us[2][1]), abs(us[0][1] - us[2][1])) > 0.05:
            for k in t_:
                SHAD[k] = 0.0
    ARMB = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    data = {
        "name": "sweater", "body": key, "map": "garment_sweater", "slot": "base", "gap": GAP,
        "hide_erode": 22.0,                     # (the body drawn on further in under its eased cuffs: seen into the
                                                # sleeve, the hidden arm let the background through)
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n_.normalized().x, n_.normalized().z, -n_.normalized().y] for n_ in nrms],
        "shade": [1.0] * len(P), "crease": [1.0] * len(P), "inside": [0.95] * len(P),
        "uv": [list(u) for u in UV],
        "arm": [1 if sum(x for b, x in WW[i].items() if b in ARMB) > 0.5 else 0 for i in range(len(P))],
        "bones": [[b for b, _ in top4(w)] for w in WW],
        "weights": [[x for _, x in top4(w)] for w in WW],
        "index": [i for t_ in tris for i in (t_[0], t_[2], t_[1])],
        "tips": [],
        # (its place round, and 1 a collar's rib, or 10 + its distance from the hem or cuff's edge)
        "rib": [[RIB[i][0], RIB[i][1]] if isinstance(RIB.get(i), tuple) else [RIB.get(i, 0.0), 1.0 if i in RIB else 0.0]
                for i in range(len(P))],
        "shadowed": SHAD,
    }
    # the collar's shadow (owner, 28 Dec 2026): on the sweater, along the fold's loose edge where it meets the body
    # of the garment, darkest at that edge and fading over two centimetres, drawn into a map by the body's
    # texture places (as the coat's collar shadow), at rest
    from scipy.spatial import cKDTree
    fp = foot_pts + [mi[v_] for v_ in foot_pts]
    seg = []
    for half in (foot_pts, [mi[v_] for v_ in foot_pts]):
        for j_ in range(len(half) - 1):
            a_, b_ = P[half[j_]], P[half[j_ + 1]]
            for k_ in range(8):
                seg.append(tuple(a_ + (b_ - a_) * (k_ / 8)))
    ftree = cKDTree(np.array(seg))
    RES = 1024
    sh = np.ones((RES, RES), np.float32)
    for t_ in tris:
        if min(SHAD[k] for k in t_) < 0.5:
            continue
        uv3 = np.array([UV[k] for k in t_]) * (RES - 1)
        p3 = np.array([tuple(P[k]) for k in t_])
        x0, y0 = np.floor(uv3.min(0)).astype(int)
        x1, y1 = np.ceil(uv3.max(0)).astype(int)
        if x1 - x0 > 200 or y1 - y0 > 200:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        (ax, ay), (bx, by), (cx, cy) = uv3
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-9:
            continue
        l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
        l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
        l3 = 1 - l1 - l2
        ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not ins.any():
            continue
        pts = l1[ins, None] * p3[0] + l2[ins, None] * p3[1] + l3[ins, None] * p3[2]
        d, _ = ftree.query(pts)
        x = np.clip((d - 0.006) / 0.02, 0, 1)                          # (the fold's foot stands 7 mm off)
        v = 1.0 - 0.3 * (1.0 - x) ** 1.3                                 # (half as dark, owner 28 Dec 2026)
        yy, xx = gy[ins], gx[ins]
        ok = (yy >= 0) & (yy < RES) & (xx >= 0) & (xx < RES)
        cur = sh[yy[ok], xx[ok]]
        sh[yy[ok], xx[ok]] = np.minimum(cur, v[ok])
    from PIL import Image
    Image.fromarray((sh * 255).astype(np.uint8), "L").convert("RGB").save(os.path.join(OUT, "garment_sweater_shadow_%s.png" % key))
    with open(os.path.join(OUT, "garment_sweater_%s.json" % key), "w") as fh:
        json.dump(data, fh)
    print("sweater", key, "points", len(P), "triangles", len(tris))


def trousers(key):
    """The trousers as one sewn piece (owner, 28 Dec 2026), keeping the approved look: their level waist and their
    hems at the ankles where the approved map (paint_layers.py, garment_trousers_<body>.png) has them, measured from
    that map and cut cleanly in 3D; their fly still drawn from the map. Built on the body as it stands in the idle,
    one leg mirrored, held 3 mm off the body (the base layer, under the Henley's 5 mm), then carried back to rest."""
    from PIL import Image
    body, arm = load(key)
    bw = weights_of(body)
    me = body.data
    co_rest = [Vector(body.matrix_world @ v.co) for v in me.vertices]
    SK = skin_matrices(key)
    posed = [pose_point(p, bw[i], SK) for i, p in enumerate(co_rest)]
    bvh_body = BVHTree.FromPolygons(posed, [tuple(p.vertices) for p in me.polygons])
    neck = SK["neck_01"] @ bone_head(arm, "neck_01")
    hand = SK["hand_l"] @ bone_head(arm, "hand_l")
    elbow = SK["lowerarm_l"] @ bone_head(arm, "lowerarm_l")
    arm_dir = (hand - elbow).normalized()
    hand_rest = bone_head(arm, "hand_l")
    co = np.array([tuple(p) for p in co_rest])
    nb = co[(np.abs(co[:, 0]) < 0.02) & (co[:, 2] > neck.z - 0.04) & (co[:, 2] < neck.z)]
    axis = Vector((0.0, (nb[:, 1].min() + nb[:, 1].max()) / 2))
    _AXIS[1] = axis.y
    # the approved map: where the Henley is, by each body point's place in the texture
    mp = np.asarray(Image.open(os.path.join(OUT, "garment_trousers_%s.png" % key)).convert("RGBA"))
    Hm, Wm = mp.shape[:2]
    uvl = me.uv_layers[0].data
    vuv = {}
    for poly in me.polygons:
        for li in poly.loop_indices:
            vuv.setdefault(me.loops[li].vertex_index, (uvl[li].uv[0], 1.0 - uvl[li].uv[1]))
    cov = np.zeros(len(co), bool)
    for vi, (u, v) in vuv.items():
        cov[vi] = mp[min(Hm - 1, int(v * Hm)), min(Wm - 1, int(u * Wm)), 0] > 127
    front = co[:, 1] < axis.y
    # its edges, measured from the map
    mid = cov & (np.abs(co[:, 0]) < 0.12) & (co[:, 2] > 0.8)
    waist = float(np.percentile(co[mid, 2], 99))                       # its level waist
    legc = cov & (co[:, 2] < 0.5)
    ankle = float(np.percentile(co[legc, 2], 1)) - 0.01                # its hems (a centimetre on: the hidden skin
    print("trousers", key, "waist %.3f hems %.3f" % (waist, ankle))   # runs on between the points measured)

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = posed[v.index]
    dl = bm.verts.layers.deform.active
    names = [g.name for g in body.vertex_groups]
    keep = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.x < -1e-5:
            continue
        acc = {}
        for v in f.verts:
            for gi, w in v[dl].items():
                acc[names[gi]] = acc.get(names[gi], 0.0) + w
        top = max(acc, key=acc.get) if acc else ""
        if top in ("pelvis", "spine_01", "spine_02", "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r") and c.z < waist + 0.05:
            keep.append(f)
    ks = set(keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in ks], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)

    def cut(co_, no_, drop):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co_, plane_no=no_)
        gone = [f for f in bm.faces if (f.calc_center_median() - co_).dot(no_) > 0 and drop(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    cut(Vector((0, 0, waist)), Vector((0, 0, 1)), lambda c: True)                     # the level waist
    cut(Vector((0, 0, ankle)), Vector((0, 0, -1)), lambda c: True)                    # the hems
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    uvl_ = bm.loops.layers.uv.active
    UVB = {}
    for f_ in bm.faces:
        for lp in f_.loops:
            UVB.setdefault(lp.vert.index, (lp[uvl_].uv[0], 1.0 - lp[uvl_].uv[1]))
    GAP = 0.003
    dl0 = bm.verts.layers.deform.active
    for v in bm.verts:
        n = v.normal.copy()
        if abs(v.co.x) < 1e-4:
            n.x = 0.0
            n.normalize()
        # (its sleeves 3 mm looser: the idle's arms don't hang quite as they're built, and a sleeve fitted at 5 mm
        # dipped into the back of the upper arm)
        aw = sum(w for gi, w in v[dl0].items() if names[gi] in ("upperarm_l", "lowerarm_l"))
        v.co = v.co + n * GAP
    bm.verts.ensure_lookup_table()
    P = [v.co.copy() for v in bm.verts]
    UV = [UVB.get(v.index, (0.0, 0.0)) for v in bm.verts]
    F = [[v.index for v in f.verts] for f in bm.faces]
    armw = {v.index: sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l")) for v in bm.verts}
    from mathutils.kdtree import KDTree
    ARM_ALL = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    tv = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) < 0.5]
    torso_kd = KDTree(len(tv))
    for k_, i in enumerate(tv):
        torso_kd.insert(posed[i], k_)
    torso_kd.balance()
    for i in range(len(P)):                                           # held off the body (a backstop)
        loc, no, _, d = bvh_body.find_nearest(P[i])
        if loc is not None:
            h = (P[i] - loc).dot(no)
            g_ = 0.0025
            # a sleeve, away from the side, a little further (the idle's arms don't hang quite as built), but not in
            # the armpit's crease, where that pushed it into the side
            if h < g_:
                P[i] = P[i] + no * (g_ - h)
        if abs(bm.verts[i].co.x) < 1e-4:
            P[i].x = 0.0
    # and part by part, as the fit test measures it: a sleeve point against the arm's own skin (by the nearest arm
    # point's normal), so a point by the armpit that clears the side doesn't sit inside the arm
    pn = [Vector((0, 0, 0)) for _ in posed]
    for poly in me.polygons:
        vs_ = list(poly.vertices)
        a_, b_, c_ = posed[vs_[0]], posed[vs_[1]], posed[vs_[2]]
        fn = (b_ - a_).cross(c_ - a_)
        for vi in vs_:
            pn[vi] += fn
    av = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) >= 0.5]
    arm_kd = KDTree(len(av))
    for k_, i in enumerate(av):
        arm_kd.insert(posed[i], k_)
    arm_kd.balance()
    for i in range(len(P)):
        on_arm = armw.get(i, 0.0) > 0.5                              # (here every point: the hems at the ankle too)
        _, k_, d_ = (arm_kd if on_arm else torso_kd).find(P[i])
        if d_ > 0.02:
            continue
        j = (av if on_arm else tv)[k_]
        nj = pn[j].normalized()
        h = (P[i] - posed[j]).dot(nj)
        g2 = (GAP + 0.0009) if P[i].z > 0.35 else 0.0045     # (at the ankles more: the game's stance isn't quite the idle built on)
        if h < g2:
            P[i] = P[i] + nj * (g2 - h)

    def surf_w(p):
        loc, no, fi, d = bvh_body.find_nearest(p)
        poly = me.polygons[fi] if fi is not None and fi < len(me.polygons) else None
        if poly is None:
            return {"spine_01": 1.0}
        vs = list(poly.vertices)
        ds = [max((posed[vi] - loc).length, 1e-5) for vi in vs]
        fs = [1 / d_ for d_ in ds]
        s_ = sum(fs)
        return blend([bw[vi] for vi in vs], [f_ / s_ for f_ in fs])
    WW = [surf_w(p) for p in P]

    def mir_bone(b):
        return b[:-2] + "_r" if b.endswith("_l") else (b[:-2] + "_l" if b.endswith("_r") else b)
    N = len(P)
    mi = {}
    for i in range(N):
        if abs(P[i].x) < 2e-4:
            mi[i] = i
        else:
            mi[i] = len(P)
            P.append(Vector((-P[i].x, P[i].y, P[i].z)))
            UV.append(UV[i])
            WW.append({mir_bone(b): x for b, x in WW[i].items()})
    F += [[mi[i] for i in reversed(f)] for f in F[:]]
    tris = [[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1) if len({f[0], f[k], f[k + 1]}) == 3]
    nrms = [Vector((0, 0, 0)) for _ in P]
    for t_ in tris:
        nn = (P[t_[1]] - P[t_[0]]).cross(P[t_[2]] - P[t_[0]])
        for k in t_:
            nrms[k] += nn
    for i in range(len(P)):
        M = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        for b, x in top4(WW[i]):
            if x > 0:
                M = M + SK.get(b, Matrix.Identity(4)) * x
        Mi = M.inverted_safe()
        P[i] = Mi @ P[i]
        nrms[i] = Mi.to_3x3() @ nrms[i]
    ARMB = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    data = {
        "name": "trousers", "body": key, "map": "garment_trousers", "slot": "base", "gap": GAP, "plain": 1.0,
        "hides": "trousers",
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n_.normalized().x, n_.normalized().z, -n_.normalized().y] for n_ in nrms],
        "shade": [1.0] * len(P), "crease": [1.0] * len(P), "inside": [0.95] * len(P),
        "uv": [list(u) for u in UV],
        "arm": [1 if sum(x for b, x in WW[i].items() if b in ARMB) > 0.5 else 0 for i in range(len(P))],
        "bones": [[b for b, _ in top4(w)] for w in WW],
        "weights": [[x for _, x in top4(w)] for w in WW],
        "index": [i for t_ in tris for i in (t_[0], t_[2], t_[1])],
        "tips": [],
    }
    with open(os.path.join(OUT, "garment_trousers_%s.json" % key), "w") as fh:
        json.dump(data, fh)
    print("trousers", key, "points", len(P), "triangles", len(tris))


def boots(key, town="goodroad"):
    """A town's boots as one sewn piece (owner, 28 Dec 2026): the foot and the shaft up to the boot top where the
    town's mask has the boots, cut level there; the sole, welt and cuff drawn from the mask. Built on the body in the
    idle, one boot mirrored, 6 mm off the body, so the trousers' hems (3 mm) tuck inside the shafts."""
    from PIL import Image
    mk = np.asarray(Image.open(os.path.join(OUT, "mask_%s_%s.png" % (key, town))).convert("RGBA")).astype(np.float32) / 255
    bb_ = (mk[..., 2] > 0.5).astype(np.float32)
    gmap = np.stack([bb_, np.where(bb_ > 0.5, np.clip(mk[..., 3] / 0.64, 0, 1), 1.0), bb_, np.ones_like(bb_)], -1)
    Image.fromarray((gmap * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_boots_%s.png" % key))
    body, arm = load(key)
    bw = weights_of(body)
    me = body.data
    co_rest = [Vector(body.matrix_world @ v.co) for v in me.vertices]
    SK = skin_matrices(key)
    posed = [pose_point(p, bw[i], SK) for i, p in enumerate(co_rest)]
    bvh_body = BVHTree.FromPolygons(posed, [tuple(p.vertices) for p in me.polygons])
    neck = SK["neck_01"] @ bone_head(arm, "neck_01")
    hand = SK["hand_l"] @ bone_head(arm, "hand_l")
    elbow = SK["lowerarm_l"] @ bone_head(arm, "lowerarm_l")
    arm_dir = (hand - elbow).normalized()
    hand_rest = bone_head(arm, "hand_l")
    co = np.array([tuple(p) for p in co_rest])
    nb = co[(np.abs(co[:, 0]) < 0.02) & (co[:, 2] > neck.z - 0.04) & (co[:, 2] < neck.z)]
    axis = Vector((0.0, (nb[:, 1].min() + nb[:, 1].max()) / 2))
    _AXIS[1] = axis.y
    # the approved map: where the Henley is, by each body point's place in the texture
    mp = np.asarray(Image.open(os.path.join(OUT, "garment_boots_%s.png" % key)).convert("RGBA"))
    Hm, Wm = mp.shape[:2]
    uvl = me.uv_layers[0].data
    vuv = {}
    for poly in me.polygons:
        for li in poly.loop_indices:
            vuv.setdefault(me.loops[li].vertex_index, (uvl[li].uv[0], 1.0 - uvl[li].uv[1]))
    cov = np.zeros(len(co), bool)
    for vi, (u, v) in vuv.items():
        cov[vi] = mp[min(Hm - 1, int(v * Hm)), min(Wm - 1, int(u * Wm)), 0] > 127
    front = co[:, 1] < axis.y
    top = float(co[cov, 2].max()) + 0.005                              # the boot top, level (as painted, a little on)
    print("boots", key, "top %.3f" % top)

    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    for v in bm.verts:
        v.co = posed[v.index]
    dl = bm.verts.layers.deform.active
    names = [g.name for g in body.vertex_groups]
    keep = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.x < -1e-5:
            continue
        acc = {}
        for v in f.verts:
            for gi, w in v[dl].items():
                acc[names[gi]] = acc.get(names[gi], 0.0) + w
        top_b = max(acc, key=acc.get) if acc else ""
        if top_b in ("calf_l", "foot_l", "ball_l") and c.z < top + 0.05:
            keep.append(f)
    ks = set(keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in ks], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)

    def cut(co_, no_, drop):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co_, plane_no=no_)
        gone = [f for f in bm.faces if (f.calc_center_median() - co_).dot(no_) > 0 and drop(f.calc_center_median())]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    cut(Vector((0, 0, top)), Vector((0, 0, 1)), lambda c: True)                       # the level top
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    uvl_ = bm.loops.layers.uv.active
    UVB = {}
    for f_ in bm.faces:
        for lp in f_.loops:
            UVB.setdefault(lp.vert.index, (lp[uvl_].uv[0], 1.0 - lp[uvl_].uv[1]))
    GAP = 0.006
    dl0 = bm.verts.layers.deform.active
    for v in bm.verts:
        n = v.normal.copy()
        if abs(v.co.x) < 1e-4:
            n.x = 0.0
            n.normalize()
        # (its sleeves 3 mm looser: the idle's arms don't hang quite as they're built, and a sleeve fitted at 5 mm
        # dipped into the back of the upper arm)
        aw = sum(w for gi, w in v[dl0].items() if names[gi] in ("upperarm_l", "lowerarm_l"))
        v.co = v.co + n * GAP
    bm.verts.ensure_lookup_table()
    P = [v.co.copy() for v in bm.verts]
    UV = [UVB.get(v.index, (0.0, 0.0)) for v in bm.verts]
    F = [[v.index for v in f.verts] for f in bm.faces]
    armw = {v.index: sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l")) for v in bm.verts}
    from mathutils.kdtree import KDTree
    ARM_ALL = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    tv = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) < 0.5]
    torso_kd = KDTree(len(tv))
    for k_, i in enumerate(tv):
        torso_kd.insert(posed[i], k_)
    torso_kd.balance()
    for i in range(len(P)):                                           # held off the body (a backstop)
        loc, no, _, d = bvh_body.find_nearest(P[i])
        if loc is not None:
            h = (P[i] - loc).dot(no)
            g_ = 0.0025
            # a sleeve, away from the side, a little further (the idle's arms don't hang quite as built), but not in
            # the armpit's crease, where that pushed it into the side
            if h < g_:
                P[i] = P[i] + no * (g_ - h)
        if abs(bm.verts[i].co.x) < 1e-4:
            P[i].x = 0.0
    # and part by part, as the fit test measures it: a sleeve point against the arm's own skin (by the nearest arm
    # point's normal), so a point by the armpit that clears the side doesn't sit inside the arm
    pn = [Vector((0, 0, 0)) for _ in posed]
    for poly in me.polygons:
        vs_ = list(poly.vertices)
        a_, b_, c_ = posed[vs_[0]], posed[vs_[1]], posed[vs_[2]]
        fn = (b_ - a_).cross(c_ - a_)
        for vi in vs_:
            pn[vi] += fn
    av = [i for i in range(len(posed)) if sum(x for b, x in bw[i].items() if b in ARM_ALL) >= 0.5]
    arm_kd = KDTree(len(av))
    for k_, i in enumerate(av):
        arm_kd.insert(posed[i], k_)
    arm_kd.balance()
    for i in range(len(P)):
        on_arm = armw.get(i, 0.0) > 0.5                              # (here every point: the hems at the ankle too)
        _, k_, d_ = (arm_kd if on_arm else torso_kd).find(P[i])
        if d_ > 0.02:
            continue
        j = (av if on_arm else tv)[k_]
        nj = pn[j].normalized()
        h = (P[i] - posed[j]).dot(nj)
        g2 = GAP + (0.003 if P[i].z < 0.07 else 0.0)      # (round the toes more: they bend in the idle)
        if h < g2:
            P[i] = P[i] + nj * (g2 - h)

    def surf_w(p):
        loc, no, fi, d = bvh_body.find_nearest(p)
        poly = me.polygons[fi] if fi is not None and fi < len(me.polygons) else None
        if poly is None:
            return {"spine_01": 1.0}
        vs = list(poly.vertices)
        ds = [max((posed[vi] - loc).length, 1e-5) for vi in vs]
        fs = [1 / d_ for d_ in ds]
        s_ = sum(fs)
        return blend([bw[vi] for vi in vs], [f_ / s_ for f_ in fs])
    WW = [surf_w(p) for p in P]

    def mir_bone(b):
        return b[:-2] + "_r" if b.endswith("_l") else (b[:-2] + "_l" if b.endswith("_r") else b)
    N = len(P)
    mi = {}
    for i in range(N):
        if abs(P[i].x) < 2e-4:
            mi[i] = i
        else:
            mi[i] = len(P)
            P.append(Vector((-P[i].x, P[i].y, P[i].z)))
            UV.append(UV[i])
            WW.append({mir_bone(b): x for b, x in WW[i].items()})
    F += [[mi[i] for i in reversed(f)] for f in F[:]]
    tris = [[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1) if len({f[0], f[k], f[k + 1]}) == 3]
    nrms = [Vector((0, 0, 0)) for _ in P]
    for t_ in tris:
        nn = (P[t_[1]] - P[t_[0]]).cross(P[t_[2]] - P[t_[0]])
        for k in t_:
            nrms[k] += nn
    for i in range(len(P)):
        M = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        for b, x in top4(WW[i]):
            if x > 0:
                M = M + SK.get(b, Matrix.Identity(4)) * x
        Mi = M.inverted_safe()
        P[i] = Mi @ P[i]
        nrms[i] = Mi.to_3x3() @ nrms[i]
    ARMB = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")
    data = {
        "name": "boots", "body": key, "map": "garment_boots", "slot": "base", "gap": GAP, "plain": 1.0,
        "hides": "boots",
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n_.normalized().x, n_.normalized().z, -n_.normalized().y] for n_ in nrms],
        "shade": [1.0] * len(P), "crease": [1.0] * len(P), "inside": [0.95] * len(P),
        "uv": [list(u) for u in UV],
        "arm": [1 if sum(x for b, x in WW[i].items() if b in ARMB) > 0.5 else 0 for i in range(len(P))],
        "bones": [[b for b, _ in top4(w)] for w in WW],
        "weights": [[x for _, x in top4(w)] for w in WW],
        "index": [i for t_ in tris for i in (t_[0], t_[2], t_[1])],
        "tips": [],
    }
    with open(os.path.join(OUT, "garment_boots_%s.json" % key), "w") as fh:
        json.dump(data, fh)
    print("boots", key, "points", len(P), "triangles", len(tris))


HAIR_OVER = float(os.environ.get("HAIR_OVER", "0.004"))


def hair_layer(key, style, under=None):
    """A hairstyle as its own layer (owner, 28 Dec 2026: hair redone the way the garments are): the approved shape,
    unchanged, but moving with the body by the skin's own weights (each point takes those of the body surface
    nearest it: the scalp's the head's, the nape's the neck's), held 2 mm off the scalp on the body as it stands in
    the idle (a backstop), its shading its own. The game only puts it on (Balance BodyWrap.kit_garment)."""
    body, arm = load(key)
    bw = weights_of(body)
    me = body.data
    co_rest = [Vector(body.matrix_world @ v.co) for v in me.vertices]
    SK = skin_matrices(key)
    posed = [pose_point(p, bw[i], SK) for i, p in enumerate(co_rest)]
    bvh_rest = BVHTree.FromPolygons(co_rest, [tuple(p.vertices) for p in me.polygons])
    bvh_body = BVHTree.FromPolygons(posed, [tuple(p.vertices) for p in me.polygons])
    # (its own pieces only: "hair_straight_" also begins "hair_straight_framed_hair", "hair_curly_" the short curls')
    objs = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("hair_%s_" % style)
            and o.name[len("hair_%s_" % style):].split(".")[0] in ("hair", "braid", "bun", "tail", "knot", "tie")]
    P, NR, F = [], [], []
    for o in objs:
        o.data.calc_loop_triangles()
        base = len(P)
        m3 = o.matrix_world.to_3x3()
        for v in o.data.vertices:
            P.append(Vector(o.matrix_world @ v.co))
            NR.append((m3 @ v.normal).normalized())
        F += [[base + i for i in t.vertices] for t in o.data.loop_triangles]

    def surf_w(p, bvh, pts):
        loc, no, fi, d = bvh.find_nearest(p)
        if fi is None:
            return {"head": 1.0}
        vs = list(me.polygons[fi].vertices)
        fs = [1 / max((pts[vi] - loc).length, 1e-5) for vi in vs]
        s_ = sum(fs)
        return blend([bw[vi] for vi in vs], [f_ / s_ for f_ in fs])
    WW = [surf_w(p, bvh_rest, co_rest) for p in P]                    # (weights from the body at rest, as worn)
    Q = [pose_point(p, WW[i], SK) for i, p in enumerate(P)]            # the hair on the body as it stands in the idle
    # (a braid's hair drawn tight over the back of the ear held a little further off: 30 Dec 2026, Alice Well's
    # ear tip came through it from behind)
    GAP = 0.005 if style == "braid" else 0.002
    moved = 0
    for i in range(len(Q)):                                           # held off the scalp (a backstop)
        loc, no, _, d = bvh_body.find_nearest(Q[i])
        if loc is not None and d < 0.02:
            h = (Q[i] - loc).dot(no)
            # (off the head 2 mm; below it, lying on the shirt, outside the Henley's 5 mm too, as a braid down the
            # front)
            g_ = GAP if sum(x for b, x in WW[i].items() if b.lower() == "head" or b.startswith("neck")) > 0.5 else 0.009
            if h < g_:
                Q[i] = Q[i] + no * (g_ - h)
                moved += 1
    # laid over a garment it lies on (under="sweater": Good Road's, its turtleneck and fold standing well off the
    # body): every point within 3 cm of it held 3 mm outside it, on the garment as it stands in the idle
    if under:
        gd = json.load(open(os.path.join(OUT, "garment_%s_%s.json" % (under, key))))
        GP = []
        for gi_, gv in enumerate(gd["vertex"]):
            w_ = {b: x for b, x in zip(gd["bones"][gi_], gd["weights"][gi_]) if x > 0}
            GP.append(pose_point(Vector((gv[0], -gv[2], gv[1])), w_, SK))
        gidx = gd["index"]
        gt = BVHTree.FromPolygons(GP, [(gidx[k], gidx[k + 2], gidx[k + 1]) for k in range(0, len(gidx), 3)])
        # (the whole lock moved out together, not its inside alone: pushing only the points inside the garment
        # folded the hair's surface through itself, and the collar showed through the curls, owner 29 Dec 2026)
        from mathutils.kdtree import KDTree as _KDh
        held = 0
        for _ in range(6):
            need = {}
            for i in range(len(Q)):
                loc, no, _, d = gt.find_nearest(Q[i])
                if loc is None or d > 0.04:
                    continue
                bl, _, _, _ = bvh_body.find_nearest(loc)
                if bl is not None and no.dot(loc - bl) < 0:
                    no = -no                                          # (its outside: away from the body)
                h = (Q[i] - loc).dot(no)
                if h < HAIR_OVER:
                    need[i] = (HAIR_OVER - h, no)
            if not need:
                break
            kdn = _KDh(len(need))
            keys = list(need)
            for k_, i in enumerate(keys):
                kdn.insert(Q[i], k_)
            kdn.balance()
            R_ = 0.035
            moves = {}
            for i in range(len(Q)):
                best_m, dirs = 0.0, Vector((0, 0, 0))
                for (co_, k_, dist) in kdn.find_range(Q[i], R_):
                    m_, n_ = need[keys[k_]]
                    w_ = (1.0 - dist / R_) ** 2
                    best_m = max(best_m, m_ * w_)
                    dirs += n_ * (m_ * w_)
                if best_m > 1e-5 and dirs.length > 1e-9:
                    moves[i] = dirs.normalized() * best_m
            for i, mv in moves.items():
                Q[i] = Q[i] + mv
            held += len(need)
        print("hair", style, key, "over the", under, "held", held)
        # (where it lies on the garment below the head, it moves as the garment does, by the garment's own weights:
        # 30 Dec 2026, Ida Knot's long hair, by the skin's, went 7 mm into her sweater at the shoulder in the idle)
        GW = [{b: x for b, x in zip(gd["bones"][k], gd["weights"][k]) if x > 0} for k in range(len(GP))]
        gpolys = [(gidx[k], gidx[k + 2], gidx[k + 1]) for k in range(0, len(gidx), 3)]
        took = 0
        for i in range(len(Q)):
            hw = sum(x for b, x in WW[i].items() if b.lower() == "head")
            if hw > 0.5:
                continue                                          # (on the head it stays with the head)
            loc, no, fi, d = gt.find_nearest(Q[i])
            if loc is None or d > 0.03:
                continue
            vs = gpolys[fi]
            fs = [1 / max((GP[v] - loc).length, 1e-5) for v in vs]
            s_ = sum(fs)
            gw = blend([GW[v] for v in vs], [f_ / s_ for f_ in fs])
            t_ = max(0.0, min(1.0, (0.03 - d) / 0.015)) * (1.0 - 2.0 * hw)
            WW[i] = blend([WW[i], gw], [1.0 - t_, t_])
            took += 1
        print("hair", style, key, "moving with the", under, took)
    for i in range(len(Q)):                                           # back to the rest pose
        M = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        for b, x in top4(WW[i]):
            if x > 0:
                M = M + SK.get(b, Matrix.Identity(4)) * x
        Mi = M.inverted_safe()
        P[i] = Mi @ Q[i]
        NR[i] = (Mi.to_3x3() @ NR[i]).normalized()
    data = {
        "name": "hair_" + style, "body": key, "slot": "hair", "gap": GAP,
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n_.x, n_.z, -n_.y] for n_ in NR],
        "shade": [1.0] * len(P), "crease": [1.0] * len(P), "inside": [0.8] * len(P),
        "uv": [[0.0, 0.0]] * len(P),
        "arm": [0] * len(P),
        "bones": [[b for b, _ in top4(w)] for w in WW],
        "weights": [[x for _, x in top4(w)] for w in WW],
        "index": [i for t_ in F for i in (t_[0], t_[2], t_[1])],
        "tips": [],
    }
    nm_ = "hair_%s_%s" % (style, under) if under else "hair_" + style
    data["name"] = nm_
    with open(os.path.join(OUT, "garment_%s_%s.json" % (nm_, key)), "w") as fh:
        json.dump(data, fh)
    print("hair", style, key, "points", len(P), "triangles", len(F), "held off the scalp", moved)


def main():
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for key in BODIES:
        if only and key not in only:
            continue
        if os.environ.get("GARMENTS", "coat,henley").find("coat") >= 0:
            coat(key)
        if os.environ.get("GARMENTS", "coat,henley").find("henley") >= 0:
            henley(key)
        if os.environ.get("GARMENTS", "coat,henley").find("sweater") >= 0:
            sweater(key)
        if os.environ.get("GARMENTS", "coat,henley").find("boots") >= 0:
            boots(key)
        if os.environ.get("GARMENTS", "coat,henley").find("trousers") >= 0:
            trousers(key)
        for st in os.environ.get("HAIR", "bun").split(","):
            if st:
                hair_layer(key, st)
                if os.environ.get("HAIR_UNDER"):                      # (and laid over a garment, as the sweater)
                    hair_layer(key, st, os.environ["HAIR_UNDER"])


if __name__ == "__main__":
    main()
