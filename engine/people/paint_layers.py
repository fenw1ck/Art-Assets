"""Clothes painted on the body (owner, 26 Dec 2026: "body wrap can have a base layer that is the main colours
for pants or shirt, then the upper layer can be vines or sweater details … so that we never have the blocky
from a side view issue … the boots would just be coloured onto the feet").

For each kit body (engine/people/kit.py's body_<sex>_<build>.glb) and each town outfit, a mask in the body's
own texture layout:

    mask_<body>_<outfit>.png   R = shirt, G = trousers, B = boots, A = the detail on them (grey 0.64 = plain): the shirt's knit or trim, the boots' sole and cuff

so the game paints the body itself in layers (skin, then each garment in its person's colour, then the
detail) and hides the garment shells. Things that change the outline (hair, hats, coat hems, the kuspuk's
skirt) stay as shapes. And the upper layers that some towns add:

    vines_<body>.png           Acorn's vine straps, hip to opposite shoulder, front and back (RGBA)

    python3.11 engine/people/paint_layers.py [f_thin ...]     # engine/out/kit/
"""
import math
import os
import sys

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cast3d as K  # noqa: E402

OUT = os.path.join(HERE, "..", "out", "kit")
PX = 1024
BODIES = ["f_thin", "f_medium", "f_large", "m_thin", "m_medium", "m_large"]


def uv_mask(ob, px=PX, grow=True):
    """Where a mesh's faces lie in the body's texture (garment shells keep the body's UVs). grow: a margin
    round each piece for filtering (the caller keeps it out of other pieces of the body)."""
    im = Image.new("L", (px, px), 0)
    d = ImageDraw.Draw(im)
    uv = ob.data.uv_layers[0].data
    for poly in ob.data.polygons:
        pts = [(uv[li].uv[0] * px, (1.0 - uv[li].uv[1]) * px) for li in poly.loop_indices]
        d.polygon(pts, fill=255)
    if grow:
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.asarray(im, np.float32) / 255.0


def image_of(ob, px=PX):
    for m in ob.data.materials:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                img = n.image
                a = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
                return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((px, px), Image.BILINEAR), np.float32) / 255
    return None


def vine_path(bv, side):
    """Hip (the other side), up the front, over the shoulder beside the neck, down the back to the same hip,
    on the body's surface (Blender: x across, -y front, z up)."""
    def surf(x, z, d):
        for w in (0.006, 0.012, 0.025, 0.05):
            m = (np.abs(bv[:, 0] - x) < w) & (np.abs(bv[:, 2] - z) < w)
            if m.any():
                return bv[m, 1].min() if d < 0 else bv[m, 1].max()
        return -0.1 * d
    neck = bv[(bv[:, 2] > 1.48) & (bv[:, 2] < 1.53) & (np.abs(bv[:, 1] - np.median(bv[(bv[:, 2] > 1.48) & (bv[:, 2] < 1.53), 1])) < 0.03)]
    nx = np.abs(neck[:, 0]).max() if len(neck) else 0.06
    sx = min(max(nx + 0.035, 0.09), 0.14) * side
    col = bv[(np.abs(bv[:, 0] - sx) < 0.006) & (bv[:, 2] < 1.58)]      # the shoulder, below the head and ears
    top = col[:, 2].max()
    zc = top - 0.07
    ring = col[np.abs(col[:, 2] - zc) < 0.03]
    if len(ring) < 2:
        ring = col[col[:, 2] > zc - 0.06]
    yc = (ring[:, 1].min() + ring[:, 1].max()) / 2
    hip_x, hip_z = -0.15 * side, 0.98
    pts = []
    for t in np.linspace(0, 1, 24, endpoint=False):
        x, z = hip_x + (sx - hip_x) * t, hip_z + (zc - hip_z) * t
        pts.append((x, surf(x, z, -1), z))
    for a in np.linspace(0, math.pi, 25):
        d = np.array([-math.cos(a), math.sin(a)])                   # (y, z) from the shoulder's centre
        v = np.stack([col[:, 1] - yc, col[:, 2] - zc], 1)
        ln = np.linalg.norm(v, axis=1)
        ok = (ln > 1e-4) & ((v / np.maximum(ln[:, None], 1e-6)) @ d > 0.97)
        r = ln[ok].max() if ok.any() else 0.07
        pts.append((sx, yc + d[0] * r, zc + d[1] * r))
    for t in np.linspace(0, 1, 25)[1:]:
        x, z = sx + (hip_x - sx) * t, zc + (hip_z - zc) * t
        pts.append((x, surf(x, z, 1), z))
    # round the side at the waist, back to where it started: a loop over the shoulder (owner, 26 Dec 2026:
    # "the vines should join on the sides at the waist … two loops of vine, one crossing each shoulder")
    wr = bv[np.abs(bv[:, 2] - hip_z) < 0.01]
    wc = np.array([np.median(wr[:, 0]) * 0.0, (wr[:, 1].min() + wr[:, 1].max()) / 2])
    def rim(a):
        dv = np.array([math.cos(a), math.sin(a)])
        return (wr[:, :2] - wc) @ dv
    a_back = math.atan2(pts[-1][1] - wc[1], pts[-1][0] - wc[0])
    a_front = math.atan2(pts[0][1] - wc[1], pts[0][0] - wc[0])
    a_side = math.atan2(0.0, -side)
    # go the way round that passes the outer side
    def unwrap(a, ref):
        while a - ref > math.pi:
            a -= 2 * math.pi
        while a - ref < -math.pi:
            a += 2 * math.pi
        return a
    a_b, a_f = unwrap(a_back, a_side), unwrap(a_front, a_side)
    for a in np.linspace(a_b, a_f, 22)[1:-1]:
        r = rim(a).max()
        pts.append((wc[0] + math.cos(a) * r, wc[1] + math.sin(a) * r, hip_z))
    pts.append(pts[0])
    p = np.array(pts)
    for _ in range(3):                                              # smooth the corners
        p[1:-1] = p[:-2] * 0.25 + p[1:-1] * 0.5 + p[2:] * 0.25
    # densely: a point every 2 mm, with its distance along the strap
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    ss = np.arange(0, s[-1], 0.002)
    dense = np.stack([np.interp(ss, s, p[:, k]) for k in range(3)], 1)
    return dense, ss


def seams(pos, on):
    """The sweater's shoulder lines (owner, 26 Dec 2026: "have them cross and make a downward facing teardrop
    off the shoulder"): from the neck in front, over the top of the shoulder where the two strands cross, round
    a teardrop that hangs down the outside of the upper arm (along the arm in this T-pose), back to the
    crossing and on to the neck at the back. Returns the texels on the lines."""
    P = pos[on]
    out = np.zeros(pos.shape[:2], bool)
    if len(P) < 100:
        return out
    def front_back(x, z, d):
        for w in (0.006, 0.012, 0.025):
            m = (np.abs(P[:, 0] - x) < w) & (np.abs(P[:, 2] - z) < w)
            if m.any():
                return P[m, 1].min() if d < 0 else P[m, 1].max()
        return 0.0
    neck = P[(P[:, 2] > 1.46) & (np.abs(P[:, 1] - np.median(P[:, 1])) < 0.04)]
    nx = np.abs(neck[:, 0]).max() if len(neck) else 0.06
    nz = (neck[:, 2].min() if len(neck) else 1.46) + 0.004
    for side in (1.0, -1.0):
        x_tip = side * (min(nx, 0.08) + 0.085)
        sec = P[np.abs(P[:, 0] - x_tip) < 0.006]
        if len(sec) < 4:
            continue
        def ring_pt(x, th):
            s_ = P[np.abs(P[:, 0] - x) < 0.006]
            if len(s_) < 4:
                return None
            yc, zc = (s_[:, 1].min() + s_[:, 1].max()) / 2, np.median(s_[:, 2])
            dv = np.array([math.sin(th), math.cos(th)])                  # th 0 = the top (+z), + toward the back (+y)
            r_ = ((s_[:, 1:3] - [yc, zc]) @ dv).max()
            return (x, yc + dv[0] * r_, zc + dv[1] * r_)
        pts = []
        tip = ring_pt(x_tip, 0.0)
        if tip is None:
            continue
        for t in np.linspace(0, 1, 12, endpoint=False):              # the neck in front to the crossing
            x = side * (nx + 0.012) + (x_tip - side * (nx + 0.012)) * t
            z = nz + (tip[2] - nz) * t
            pts.append((x, front_back(x, z, -1), z))
        L, W = 0.12, 1.05
        for ph in np.linspace(0, 2 * math.pi, 48):                    # the teardrop: back side out, front side in
            q = ring_pt(x_tip + side * L * math.sin(ph / 2), W * math.sin(ph))
            if q is not None:
                pts.append(q)
        for t in np.linspace(0, 1, 12)[1:]:                           # the crossing to the neck at the back
            x = x_tip + (side * (nx + 0.012) - x_tip) * t
            z = tip[2] + (nz - tip[2]) * t
            pts.append((x, front_back(x, z, 1), z))
        p = np.array(pts)
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
        sl = np.concatenate([[0], np.cumsum(seg)])
        ss = np.arange(0, sl[-1], 0.0015)
        dense = np.stack([np.interp(ss, sl, p[:, k]) for k in range(3)], 1)
        d, _ = cKDTree(dense).query(pos.reshape(-1, 3), distance_upper_bound=0.01)
        out |= (d.reshape(pos.shape[:2]) < 0.0022)
    return out


def vines(body, pos, nrm, valid):
    """Acorn's vine straps painted on: a twisted green stem with leaves either side."""
    # the surface as the texture's own samples (dense; the mesh's vertices left gaps the path dipped into)
    bv = pos[valid & (np.abs(pos[..., 0]) < 0.3) & (pos[..., 2] > 0.85) & (pos[..., 2] < 1.7)]
    rgba = np.zeros((PX, PX, 4), np.float32)
    stem, light, leaf = np.array([0.20, 0.36, 0.13]), np.array([0.33, 0.52, 0.2]), np.array([0.36, 0.6, 0.24])
    P = pos.reshape(-1, 3)
    N = nrm.reshape(-1, 3)
    out = rgba.reshape(-1, 4)
    ok = valid.reshape(-1)
    for side in (1.0, -1.0):
        dense, ss = vine_path(bv, side)
        tree = cKDTree(dense)
        dist, idx = tree.query(P, distance_upper_bound=0.04)
        hit = np.isfinite(dist) & ok
        i = idx[hit]
        along = ss[i]
        off0 = P[hit] - dense[i]
        # the path's points are the body's vertices, so it cuts chords under a curved chest: measure across the
        # surface only, ignoring how far the path sits under or over it
        h = (off0 * N[hit]).sum(1)
        d = np.sqrt(np.maximum((off0 ** 2).sum(1) - h ** 2, 0.0))
        d = np.where(np.abs(h) < 0.02, d, 1.0)
        twist = 0.5 + 0.5 * np.sin(along * 260.0)                   # a twisted stem, light and dark in turn
        r = 0.011
        on = d < r
        c = stem[None] * (1 - twist[:, None] * 0.5) + light[None] * twist[:, None] * 0.5
        c = c * (1.0 - 0.35 * (d / r)[:, None] ** 2)                # rounder: darker at its edges
        # leaves: every 4.5 cm, alternating sides, an almond shape off the stem
        k = np.round(along / 0.045)
        ctr = k * 0.045
        sgn = np.where(k % 2 == 0, 1.0, -1.0)
        tang = np.gradient(dense, axis=0)[i]
        tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
        off = off0 - N[hit] * h[:, None]
        sidev = np.cross(tang, N[hit])                               # across the strap, on the surface
        sidev /= np.maximum(np.linalg.norm(sidev, axis=1, keepdims=True), 1e-9)
        lat = ((off * sidev).sum(1) * sgn - (r + 0.0045)) / 0.0055   # across the leaf, -1..1
        lt = (along - ctr) / 0.013
        flat = np.abs(h) < 0.02                                      # on the surface by the stem, not across a gap
        inleaf = flat & (d < 0.026) & (np.abs(lt) < 1) & (np.abs(lat) < (1 - lt ** 2) * (0.6 + 0.4 * (1 - np.abs(lt))))
        vein = inleaf & (np.abs(lat) < 0.16)
        lc = np.where(vein[:, None], stem[None] * 1.2, leaf[None] * (0.8 + 0.2 * (1 - np.abs(lat[:, None]))))
        paint = on | inleaf
        col = np.where(on[:, None], c, lc)
        rows = np.nonzero(hit)[0][paint]
        out[rows, :3] = col[paint]
        out[rows, 3] = 1.0
    return rgba


def main():
    only = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    K.TEX = PX
    K.OUT = OUT
    for key in BODIES:
        if only and key not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, "body_%s.glb" % key))
        obs = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
        body = obs["body"]
        valid = uv_mask(body) > 0.5
        body_raw = uv_mask(body, grow=False)
        maps = K.bake_maps(body)
        pos = maps["Position"]
        for town in ("goodroad", "crystal"):
            top, trousers = obs["outfit_%s_top" % town], obs["outfit_%s_trousers" % town]
            shaft = obs["outfit_%s_boot_shaft_l" % town]
            boot_top = max((shaft.matrix_world @ v.co).z for v in shaft.data.vertices) - 0.01
            # each garment exactly where its faces are; its filtering margin only into empty texture, never into
            # a neighbouring piece of the body (the sweater bled into the hands and face, owner 26 Dec 2026)
            def own(ob):
                raw, grown = uv_mask(ob, grow=False), uv_mask(ob)
                return np.maximum(raw, grown * (1.0 - body_raw))
            m_top, m_tr = own(top), own(trousers)
            # the sweater's hem a little higher, off the crotch (owner, 26 Dec 2026), with its ribbed band moved up
            tv = np.array([tuple(top.matrix_world @ v.co) for v in top.data.vertices])
            hem0 = tv[np.abs(tv[:, 0]) < 0.15, 2].min() if town == "goodroad" else None
            m_boot = ((pos[..., 2] < boot_top) & valid).astype(np.float32)
            m_tr = np.clip(m_tr - m_boot - m_top, 0, 1)
            m_boot = np.clip(m_boot - m_top, 0, 1)
            tex = image_of(top)
            detail = tex.mean(-1) if tex is not None else np.full((PX, PX), 0.64, np.float32)
            tv = np.array([tuple(top.matrix_world @ v.co) for v in top.data.vertices])
            if town == "goodroad":
                # the design's shoulder lines stopped where its projection did: take them out, draw them in 3D
                seam_old = (detail < 0.5) & (pos[..., 2] > 1.28) & (np.abs(pos[..., 0]) < 0.36)
                detail = np.where(seam_old, 0.64, detail)
                # (and none of the design's other lines across the yoke and shoulders and down the upper arms, owner
                # 28 Dec 2026: only the knit on the chest and back, the ribbed collar and cuffs)
                neck_col = (np.abs(pos[..., 0]) < 0.08) & (pos[..., 2] > 1.45)
                lines = (detail < 0.62) & (pos[..., 2] > 1.2) & (np.abs(pos[..., 0]) < 0.5)   # (the neck plain: the sewn collar has its own roll)
                detail = np.where(lines, 0.64, detail)
                # (no shoulder seams any more, owner 28 Dec 2026: the knit on the chest and back only)
            if hem0 is not None:
                hem = hem0 + 0.075             # above the hip joints: lower, the thighs bent the line into a V
                body_only = np.abs(pos[..., 0]) < 0.3                 # the torso, not the arms (out sideways here)
                cut = body_only & (pos[..., 2] < hem)
                trousers_under = cut & (m_top > 0.5)
                m_top = np.where(cut, 0.0, m_top)
                m_tr = np.where(trousers_under & (m_tr < 0.5), 1.0, m_tr)
                rib = body_only & (pos[..., 2] >= hem) & (pos[..., 2] < hem + 0.032) & (m_top > 0.5)
                stripe = (np.mod(np.arctan2(pos[..., 1], pos[..., 0]) * 60.0, 1.0) < 0.5)
                detail = np.where(rib, np.where(stripe, 0.5, 0.58), detail)
                detail = np.where(body_only & (pos[..., 2] >= hem + 0.032) & (pos[..., 2] < hem0 + 0.04) & (m_top > 0.5), 0.64, detail)
                # the sewn sweater's map (garments.py sweater()): its ribbed band carried on 2 cm below the painted hem,
                # level, so the sewn piece's hem, a little lower to cover the skin, ends in the darker band, evenly
                # (owner, 28 Dec 2026: the lighter knit showed below the band in an uneven edge)
                sw_low = body_only & (pos[..., 2] >= hem - 0.02) & (pos[..., 2] < hem) & valid
                sw_rib = np.where(stripe, 0.5, 0.58)
            # the collar (owner, 26 Dec 2026): high at the back, touching the hairline at the nape, and lower in
            # front, just above the Adam's apple (under a beard there): a smooth line round the neck, sloping
            # between the two (level, it sat high on the throat in front and low at the back)
            bvv = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
            fwd = -1.0                                   # the face looks toward -y in these bodies (measured)
            mid = bvv[(np.abs(bvv[:, 0]) < 0.03) & (bvv[:, 2] > 1.35) & (bvv[:, 2] < 1.75)]
            zs_ = np.arange(1.38, 1.72, 0.005)
            def front_at(z):                              # the front of the neck or face at z (both sides seen)
                q = mid[np.abs(mid[:, 2] - z) < 0.008, 1]
                return q.min() if len(q) and q.max() - q.min() > 0.04 else np.nan
            fy = np.array([front_at(z) for z in zs_])
            # the throat: where the front of the neck is furthest back; the chin: the first height above it where
            # the face juts 2.5 cm out in front of it (below the throat the chest juts out too)
            win = (zs_ > 1.40) & (zs_ < 1.58)
            i_t = int(np.nanargmax(np.where(win, fy, -np.inf)))
            neck_y, z_throat = fy[i_t], zs_[i_t]
            jaw = zs_[(zs_ > z_throat) & (neck_y - fy > 0.025)]
            chin = float(jaw.min()) if len(jaw) else z_throat + 0.05
            z_front = chin - 0.045
            z_back = chin + 0.005
            # which way each texel faces round the neck, from its normal (0 in front, pi at the back)
            nm_ = maps["Normal"]
            fr_ = nm_[..., 1] * fwd / np.maximum(np.hypot(nm_[..., 0], nm_[..., 1]), 1e-6)
            collar = z_front + (z_back - z_front) * (1.0 - np.clip(fr_, -1.0, 1.0)) / 2
            # the shirt stops at the collar line round the neck and shoulders (never touching the chest below it)
            near_neck = valid & (np.abs(pos[..., 0]) < 0.12) & (pos[..., 2] > z_front - 0.05)
            fade = np.clip((collar - pos[..., 2]) / 0.002, 0.0, 1.0)
            m_top = np.where(near_neck, m_top * fade, m_top)
            # and covers the neck up to it all round (the shirt's own shape stopped short at the nape)
            nk = bvv[(bvv[:, 2] > z_front + 0.015) & (bvv[:, 2] < z_front + 0.035) & (np.abs(bvv[:, 0]) < 0.05)]
            ncx = float((nk[:, 0].min() + nk[:, 0].max()) / 2)      # (the median leaned 2 cm to one side: an uneven mesh)
            ncy = float((nk[:, 1].min() + nk[:, 1].max()) / 2) * -fwd
            rad = np.hypot(pos[..., 0] - ncx, pos[..., 1] - ncy)
            neck_cyl = valid & (rad < 0.075) & (pos[..., 2] > z_front - 0.03) & (pos[..., 2] < collar)
            m_top = np.where(neck_cyl, 1.0, m_top)
            m_tr = np.where(neck_cyl, 0.0, m_tr)
            print("collar", key, town, "front %.3f back %.3f face toward %+d y" % (z_front, z_back, fwd))
            # clean cuffs (owner, 27 Dec 2026: jagged at some angles): the sleeve ends in a straight line round the
            # wrist, the whole arm covered up to it
            Xc = pos[..., 0]
            tor_ = bvv[(bvv[:, 2] > 1.2) & (bvv[:, 2] < 1.3)]
            xs_ = float(np.percentile(np.abs(tor_[:, 0]), 97)) + 0.015
            on_arm = valid & (np.abs(Xc) > xs_) & (pos[..., 2] > 1.2)
            if (on_arm & (m_top > 0.5)).any():
                x_cut = float(np.percentile(np.abs(Xc[on_arm & (m_top > 0.5)]), 92))
                m_top = np.where(on_arm, np.where(np.abs(Xc) < x_cut, 1.0, 0.0), m_top)
            if town == "goodroad":
                # a second map for shirts and coats (owner, 27 Dec 2026): R the sleeves (0.5 at the cuffs), G a
                # coat's body (all but its open front), B the open neck of a shirt with its top buttons undone,
                # A a shirt's own detail (placket, collar, yoke, pockets, cuff seams) in place of the knit
                X, Y, Z = pos[..., 0], pos[..., 1] * -fwd, pos[..., 2]      # (Y: the face toward -Y)
                on_top = valid & (m_top > 0.5)
                tor = bvv[(bvv[:, 2] > 1.2) & (bvv[:, 2] < 1.3)]
                xs = float(np.percentile(np.abs(tor[:, 0]), 97)) + 0.015      # where the arm begins
                arm = on_top & (np.abs(X) > xs)
                x_wr = float(np.abs(X[arm]).max()) if arm.any() else 0.6
                cuff = arm & (np.abs(X) > x_wr - 0.07)
                R = np.where(arm, 1.0, 0.0)
                R = np.where(cuff, 0.5, R)
                # in front of the body's middle (by position: the normal's facing flipped along the opening's
                # edge, which came out in steps, owner 27 Dec 2026)
                front = (Y - ncy) < -0.01
                # the coat's opening: narrow at the chest, its lapels folded back wider at the top
                zt = np.clip((Z - 1.0) / 0.42, 0.0, 1.0)
                w_open = 0.05 + 0.03 * (1.0 - zt) + 0.05 * np.clip((Z - 1.33) / 0.1, 0.0, 1.0)
                # (up by the shoulders the body's middle is level with the neck: there the front test flipped
                # along the lapel and cut steps into it, so the opening reaches a little past the middle)
                # (only up there: lower down the small of the back is level with the neck too, and it opened the back)
                opening = (front | ((Z > 1.3) & ((Y - ncy) < 0.03))) & (np.abs(X - ncx) < w_open)
                # the coat's body ends at the waist, where its skirts take over (one garment: no overlap to step out
                # at), and at the base of the neck, where its folded collar is attached (owner, 27 Dec 2026)
                neckline = (z_front - 0.03) + 0.04 * (1.0 - np.clip(fr_, -1.0, 1.0)) / 2
                G = np.where(on_top & ~arm & ~opening & (Z > 1.02) & (Z < neckline), 1.0, 0.0)
                # the shirt's open neck: a V from the collar down about 9 cm
                depth = np.clip((Z - (z_front - 0.09)) / 0.09, 0.0, 1.0)
                Bv = np.where(valid & front & (np.abs(X - ncx) < 0.04 * depth) & (Z < collar + 0.01) & (Z > z_front - 0.09), 1.0, 0.0)
                A = np.full(Z.shape, 0.64, np.float32)
                A = np.where(front & (np.abs(np.abs(X - ncx) - 0.012) < 0.0025) & (Z < z_front - 0.09), 0.5, A)   # placket
                A = np.where(np.abs(Z - collar) < 0.004, 0.5, A)                                                  # collar edge
                A = np.where(front & (np.abs(np.abs(X - ncx) - 0.04 * depth) < 0.003) & (depth > 0) & (depth < 1), 0.5, A)  # its V
                A = np.where(~front & (np.abs(Z - (z_front - 0.12)) < 0.003) & ~arm, 0.54, A)                    # back yoke
                for sx in (-1.0, 1.0):                                                                          # pockets
                    # (owner, 27 Dec 2026: larger, higher and further out, over the chest's fullest point)
                    px = ncx + sx * 0.09
                    zt_, zb_ = z_front - 0.12, z_front - 0.22
                    box = (np.abs(X - px) < 0.042) & (Z > zb_) & (Z < zt_) & front
                    rim = box & ((np.abs(np.abs(X - px) - 0.042) < 0.003) | (np.abs(Z - zt_) < 0.003)
                                 | (np.abs(Z - zb_) < 0.003))
                    A = np.where(rim, 0.52, A)
                A = np.where(arm & (np.abs(np.abs(X) - (x_wr - 0.07)) < 0.003), 0.5, A)                         # cuff seam
                ex = np.stack([R, G, Bv, A], -1)
                # necklines (owner, 27 Dec 2026): R a clean scoop (a low U in front, the base of the neck behind),
                # G a V in front (Bird's hooded sweater); both show the skin above them
                back_base = z_front + 0.0
                Xn = X - ncx
                scoop_line = np.where(front, (z_front - 0.075) + 5.0 * Xn ** 2, back_base)
                near = valid & (np.abs(Xn) < 0.16) & (Z > 1.3) & (Z < chin + 0.06)
                Rn = np.where(near & (Z > scoop_line), 1.0, 0.0)
                vdepth = np.clip((Z - (z_front - 0.14)) / 0.14, 0.0, 1.0)
                v_line = front & (np.abs(Xn) < 0.06 * vdepth) & (Z > z_front - 0.14)
                Gn = np.where(near & (v_line | (~front & (Z > back_base)) | (front & (Z > z_front))), 1.0, 0.0)
                # B: under a long coat, the shirt stops at the coat's top edge (its folded collar is joined there),
                # except in front, in the coat's opening, where the shirt and its own collar show
                Bn = np.where(near & (Z > neckline - 0.004) & ~opening & ~(front & (np.abs(Xn) < 0.075)), 1.0, 0.0)
                nk_ = np.stack([Rn, Gn, Bn, np.ones_like(Rn)], -1)
                Image.fromarray((np.clip(nk_, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "neck_%s.png" % key))
                Image.fromarray((np.clip(ex, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "extra_%s.png" % key))
                # GARMENTS AS LAYERS (owner, 27 Dec 2026). The Henley, the first base-layer garment: a map of where
                # it is on the body, for a shell over the body made from the body's own surface (Balance
                # BodyWrap.layer_shell). R: the garment (a crew neck at the base of the neck, its top buttons open
                # in a V, clean cuffs, a level hem); G: its detail (placket, pockets, yoke, cuff seams); B: where it
                # covers the skin fully, a little in from its edges, which the body then doesn't draw.
                from scipy.ndimage import binary_erosion
                # the crew neck is cut by distance from the neck's axis (a ring round the base of the neck), not by
                # height, which left the shoulder crests bare (owner's screenshot, 27 Dec 2026: a scoop out of the
                # collar along the crest of the shoulder)
                crew_z = (z_front - 0.015) + 0.025 * (1.0 - np.clip(fr_, -1.0, 1.0)) / 2
                # the neck's own outline round its axis, measured from the body (it's oval: a fixed radius left a
                # notch at the nape), and the crew neck sits just outside it
                sl = bvv[(bvv[:, 2] > z_front + 0.005) & (bvv[:, 2] < z_front + 0.03)]
                ang_v = np.arctan2(sl[:, 1] * -fwd - ncy, sl[:, 0] - ncx)
                rad_v = np.hypot(sl[:, 0] - ncx, sl[:, 1] * -fwd - ncy)
                bins = np.linspace(-np.pi, np.pi, 25)
                r_ang = np.array([np.percentile(rad_v[(ang_v >= bins[k]) & (ang_v < bins[k + 1]) & (rad_v < 0.1)], 90)
                                  if ((ang_v >= bins[k]) & (ang_v < bins[k + 1]) & (rad_v < 0.1)).sum() > 2 else 0.065
                                  for k in range(24)])
                r_ang = (r_ang + np.roll(r_ang, 1) + np.roll(r_ang, -1)) / 3
                ang_t = np.arctan2(Y - ncy, X - ncx)
                r_t = np.interp(ang_t, (bins[:-1] + bins[1:]) / 2, r_ang, period=2 * np.pi)
                # (the outline at the back also caught the trapezius, which cut a notch at the nape: a ring wide
                # enough for any neck, the height doing the shaping)
                in_neck = (rad < np.maximum(r_t + 0.01, 0.1)) & (Z > crew_z)
                torso = valid & ~arm & (Z > 0.9) & (Z < chin + 0.06) & (np.abs(X) < xs + 0.02)
                # a level hem (untucked, over the trousers' waist): everything on the torso above it
                z_hem = float(np.percentile(Z[on_top & ~arm & (Z > 0.9)], 0.5))
                C = ((torso & (Z > z_hem)) | arm | (on_top & (Z > z_hem))) & ~in_neck & (Z < crew_z + 0.03) & (Bv < 0.5)
                H = binary_erosion(C, iterations=6) & valid
                # its detail: the shirt's, without the old collar line, and a ribbed band along the crew neck
                Ag = np.where(np.abs(Z - collar) < 0.004, 0.64, A)
                Ag = np.where(Ag == 0.64, np.where(front & (np.abs(np.abs(X - ncx) - 0.04 * depth) < 0.003) & (depth > 0) & (depth < 1), 0.5, Ag), Ag)
                # (following the neck's edge itself, a band about 1 cm wide; by height it came out boxy)
                from scipy.ndimage import binary_dilation
                vv = valid[1:, :] & valid[:-1, :]
                mpt = float(np.median(np.linalg.norm(pos[1:, :] - pos[:-1, :], axis=-1)[vv]))
                band_ = C & binary_dilation(in_neck & valid, iterations=max(1, int(round(0.01 / max(mpt, 1e-5)))))
                Ag = np.where(band_ & (Ag == 0.64), 0.58, Ag)
                # its three buttons, on the placket below the open V (white: G above 1 can't be stored, so a flag in
                # A, 0.5, which the shader shows as the button colour)
                Bt = np.zeros_like(A)
                for bi in range(3):
                    bz = z_front - 0.105 - bi * 0.05
                    Bt = np.where(C & front & (np.hypot(X - ncx, Z - bz) < 0.0065), 1.0, Bt)
                # (padded out past the edges of its UV islands, where nothing is drawn: sampling there across a seam
                # cut a dotted crack where the sleeves meet the body)
                from scipy.ndimage import binary_dilation as _bd
                C_pad = C | (_bd(C, iterations=4) & ~valid)
                gm = np.stack([C_pad.astype(np.float32), Ag, H.astype(np.float32), np.where(Bt > 0.5, 0.5, 1.0)], -1)
                Image.fromarray((np.clip(gm, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_henley_%s.png" % key))
                # Trousers, the second base-layer garment (owner, 27 Dec 2026, after the Henley was approved): the
                # legs down to the boot tops, and up past the Henley's hem by 5 cm so the shirt always lies over a
                # waistband and never over skin. Plain cloth, with a seam down the outside of each leg and a fly.
                Ct = ((m_tr > 0.5) | (torso & (Z < z_hem + 0.05))) & (m_boot < 0.5) & valid
                At = np.full(Z.shape, 1.0, np.float32)            # (plain: trousers carry no knit, as painted)
                hip_x = float(np.percentile(np.abs(X[Ct & (Z > 0.85) & (Z < 0.95)]), 98)) if (Ct & (Z > 0.85) & (Z < 0.95)).any() else 0.16
                At = np.where(Ct & front & (np.abs(X - ncx - 0.012) < 0.002) & (Z > z_hem - 0.2) & (Z < z_hem), 0.8, At)   # fly
                Ht = binary_erosion(Ct, iterations=6) & valid
                # (padded out past the edges of its UV islands, where nothing is drawn: sampling there across a seam
                # cut a dotted crack where the sleeves meet the body)
                from scipy.ndimage import binary_dilation as _bd
                Ct_pad = Ct | (_bd(Ct, iterations=4) & ~valid)
                gt = np.stack([Ct_pad.astype(np.float32), At, Ht.astype(np.float32), np.ones_like(A)], -1)
                Image.fromarray((np.clip(gt, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_trousers_%s.png" % key))
                # The long coat's body and sleeves, the outer layer (owner, 27 Dec 2026): its body down to the waist
                # (its skirts take over there), open in front, its top edge at the base of the neck where its folded
                # collar is joined; G its shade (1 cloth, 0.62 the darker leather cuffs); B where it covers what's
                # beneath fully, which isn't drawn
                from scipy.ndimage import binary_closing
                # its body: the whole torso above the waist outside a ring round the neck, as the Henley's crew neck
                # is cut (cut by height, the shoulder crests by the collar were left open: owner, 27 Dec 2026)
                coat_neck_ = (rad < np.maximum(r_t + 0.016, 0.1)) & (Z > crew_z - 0.01)   # (a little wider than the shirt's: room for the collar to stand off the neck)
                body_c = ((G > 0.5) | (torso & (Z > 1.02) & (Z < crew_z + 0.03))) & ~coat_neck_ & ~opening & valid
                Cc = binary_closing(body_c | (R > 0.25), iterations=3) & valid & ~opening & ~coat_neck_   # (no seam between body and sleeves)
                body_c = binary_closing(body_c, iterations=3) & Cc
                Ac = np.where(cuff, 0.62, 1.0).astype(np.float32)
                # (in the sleeves it hides the shirt right to the coat's cuff: the shirt's own cuff showed as a red
                # line inside it)
                Hc = (binary_erosion(Cc, iterations=6) | (Cc & arm)) & valid
                # A: 1 on its body, 0.9 on its sleeves (the collar's base is measured on its body alone)
                # (padded out past the edges of its UV islands, where nothing is drawn: sampling there across a seam
                # cut a dotted crack where the sleeves meet the body)
                from scipy.ndimage import binary_dilation as _bd
                Cc_pad = Cc | (_bd(Cc, iterations=4) & ~valid)
                gc = np.stack([Cc_pad.astype(np.float32), Ac, Hc.astype(np.float32), np.where(body_c, 1.0, 0.9)], -1)
                Image.fromarray((np.clip(gc, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_coat_%s.png" % key))
            # the boots' own detail in the same channel: a dark sole, a welt line and a cuff (laces read as fishnet)
            nrm = maps["Normal"]
            bd = np.full((PX, PX), 0.64, np.float32)
            z = pos[..., 2]
            bd = np.where(np.abs(z - boot_top) < 0.008, 0.5, bd)
            bd = np.where(z < 0.032, 0.45, bd)
            bd = np.where(z < 0.024, 0.28, bd)
            detail = np.where(m_boot > 0.5, bd, detail)
            detail = np.where(m_tr > 0.5, 0.64, detail)
            if town == "goodroad" and hem0 is not None:              # (the sweater's own map, from the finished layers)
                sw_r = np.maximum(m_top, sw_low.astype(np.float32))
                sw_g = np.where(sw_low, sw_rib, detail)
                # (its knit carried on past the edges of its texture islands, so sampling across a seam, as down the
                # front's middle, doesn't draw a dark line)
                from scipy.ndimage import distance_transform_edt
                dd, (iy, ix) = distance_transform_edt(sw_r < 0.5, return_indices=True)
                sw_g = np.where(sw_r > 0.5, sw_g, np.where(dd <= 4, sw_g[iy, ix], 0.64))   # (a few texels; beyond, plain)
                sw = np.stack([sw_r, sw_g, m_top, np.ones_like(m_top)], -1)
                Image.fromarray((np.clip(sw, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_sweater_%s.png" % key))
            rgba = np.stack([m_top, m_tr, m_boot, detail], -1)
            Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "mask_%s_%s.png" % (key, town)))
        Image.fromarray((np.clip(vines(body, pos, maps["Normal"], valid), 0, 1) * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "vines_%s.png" % key))
        print("layers", key)


if __name__ == "__main__":
    main()
