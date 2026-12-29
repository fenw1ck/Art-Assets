"""Garments for every town as single sewn pieces (owner, 28-29 Dec 2026), built the way the approved Henley,
trousers, sweater and coat are (garments.py): on the body as it stands in the game's idle, one half mirrored,
held outside the body by a backstop, saved with the body's bone weights, then carried back to the rest pose. The
game only puts them on (Balance BodyWrap.kit_garment).

Two kinds, each from a short description of the garment (a spec):
  top(key, spec)   a shirt, tunic, bodice, waistcoat or kuspuk: the body's own surface from the hem up to its
                   neckline and out to its cuffs, its loose edges rounded (curled under), its own map of where it
                   covers the body; optionally a hood, up over the head or down on the back.
  skirt(key, spec) a skirt, apron, wrap, sash, ruffle or a coat's tails: a sheet hanging from a line round the
                   body, falling straight down past the hips and legs and never into them, flaring to its hem.

Run with Blender's Python:  GARMENTS=all python3.11 engine/people/sewn.py [-- bodies]
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import garments as G  # noqa: E402  (bpy first, through garments)
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

OUT = G.OUT
ARM_ALL = ("upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r")


def mir_bone(b):
    return b[:-2] + "_r" if b.endswith("_l") else (b[:-2] + "_l" if b.endswith("_r") else b)


class Body:
    """The body as it stands in the idle: its points, faces, weights and landmarks."""

    def __init__(self, key):
        self.key = key
        self.body, self.arm = G.load(key)
        self.me = self.body.data
        self.bw = G.weights_of(self.body)
        self.rest = [Vector(self.body.matrix_world @ v.co) for v in self.me.vertices]
        self.SK = G.skin_matrices(key)
        self.posed = [G.pose_point(p, self.bw[i], self.SK) for i, p in enumerate(self.rest)]
        self.polys = [tuple(p.vertices) for p in self.me.polygons]
        self.bvh = BVHTree.FromPolygons(self.posed, self.polys)
        bh = lambda n: G.bone_head(self.arm, n)  # noqa: E731
        self.neck = self.SK["neck_01"] @ bh("neck_01")
        self.hand = self.SK["hand_l"] @ bh("hand_l")
        self.elbow = self.SK["lowerarm_l"] @ bh("lowerarm_l")
        self.shoulder = self.SK["upperarm_l"] @ bh("upperarm_l")
        self.pelvis = bh("pelvis")
        self.arm_dir = (self.hand - self.elbow).normalized()
        self.up_dir = (self.elbow - self.shoulder).normalized()
        co = np.array([tuple(p) for p in self.rest])
        self.co = co
        nb = co[(np.abs(co[:, 0]) < 0.02) & (co[:, 2] > self.neck.z - 0.04) & (co[:, 2] < self.neck.z)]
        self.yf, self.yb = float(nb[:, 1].min()), float(nb[:, 1].max())
        self.axis = Vector((0.0, (self.yf + self.yb) / 2))
        self.rn = (self.yb - self.yf) / 2
        G._AXIS[1] = self.axis.y
        # each point's normal, as posed (the fit test measures by these)
        pn = [Vector((0, 0, 0)) for _ in self.posed]
        for vs in self.polys:
            a_, b_, c_ = self.posed[vs[0]], self.posed[vs[1]], self.posed[vs[2]]
            fn = (b_ - a_).cross(c_ - a_)
            for vi in vs:
                pn[vi] += fn
        self.pn = [n.normalized() for n in pn]
        self.armw_b = [sum(x for b, x in self.bw[i].items() if b in ARM_ALL) for i in range(len(self.posed))]
        self.tv = [i for i in range(len(self.posed)) if self.armw_b[i] < 0.5]
        self.av = [i for i in range(len(self.posed)) if self.armw_b[i] >= 0.5]
        self.kd_t = KDTree(len(self.tv))
        for k, i in enumerate(self.tv):
            self.kd_t.insert(self.posed[i], k)
        self.kd_t.balance()
        self.kd_a = KDTree(len(self.av))
        for k, i in enumerate(self.av):
            self.kd_a.insert(self.posed[i], k)
        self.kd_a.balance()
        m3 = self.body.matrix_world.to_3x3()
        self.rest_n = [(m3 @ v.normal).normalized() for v in self.me.vertices]
        self.kd_r = KDTree(len(self.rest))
        for k, p in enumerate(self.rest):
            self.kd_r.insert(p, k)
        self.kd_r.balance()
        ez = [(o.matrix_world @ v.co).z for o in G.bpy.data.objects if o.type == "MESH" and o.name.startswith("eyes")
              for v in o.data.vertices]
        self.eye_z = float(np.mean(ez)) if ez else self.neck.z + 0.17

    def surf_w(self, p):
        loc, no, fi, d = self.bvh.find_nearest(p)
        if fi is None:
            return {"spine_01": 1.0}
        vs = self.polys[fi]
        fs = [1 / max((self.posed[vi] - loc).length, 1e-5) for vi in vs]
        s_ = sum(fs)
        return G.blend([self.bw[vi] for vi in vs], [f_ / s_ for f_ in fs])

    def _kd_b(self):
        """A tree of the body's points that no arm, hand or finger moves."""
        if getattr(self, "_kdb", None) is None:
            arm_keys = ("clavicle", "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
            self._bv = [i for i in range(len(self.posed))
                        if sum(w for b, w in self.bw[i].items() if b.startswith(arm_keys)) < 0.02]
            self._kdb = KDTree(len(self._bv))
            for k, i in enumerate(self._bv):
                self._kdb.insert(self.posed[i], k)
            self._kdb.balance()
        return self._kdb

    def surf_w_torso(self, p, n=4):
        """Weights from the nearest points of the body itself, never an arm's or a hand's (a skirt hangs by the
        hands in the idle pose; weighted to them, it flew off when unposed)."""
        got = self._kd_b().find_n(p, n)
        fs = [1 / max(d_, 1e-5) for _, _, d_ in got]
        s_ = sum(fs)
        return G.blend([self.bw[self._bv[k]] for _, k, _ in got], [f_ / s_ for f_ in fs])

    def clear_torso(self, p, gap):
        """p moved out until it is gap off the body's own surface (not the hands beside it)."""
        for _ in range(2):
            got = self._kd_b().find_n(p, 3)
            for _, k, d_ in got:
                if d_ < 0.06:
                    j = self._bv[k]
                    h = (p - self.posed[j]).dot(self.pn[j])
                    if h < gap:
                        p = p + self.pn[j] * (gap - h)
        return p

    def clear(self, p, gap, arm=None):
        """p moved out until it is gap off the body, by the nearest face and by its part's nearest point."""
        loc, no, _, d = self.bvh.find_nearest(p)
        if loc is not None and d < 0.05:
            h = (p - loc).dot(no)
            if h < gap:
                p = p + no * (gap - h)
        on_arm = arm if arm is not None else False
        _, k, d_ = (self.kd_a if on_arm else self.kd_t).find(p)
        if d_ < 0.03:
            j = (self.av if on_arm else self.tv)[k]
            h = (p - self.posed[j]).dot(self.pn[j])
            if h < gap:
                p = p + self.pn[j] * (gap - h)
        return p


def boundary_loops(P, F, skip=lambda e: False):
    """The open edges of a mesh as loops of points, walked edge by edge (rule 64)."""
    edges = {}
    for f in F:
        for k in range(len(f)):
            e = tuple(sorted((f[k], f[(k + 1) % len(f)])))
            edges[e] = edges.get(e, 0) + 1
    nbr = {}
    for e, c in edges.items():
        if c == 1 and not skip(e):
            nbr.setdefault(e[0], []).append(e[1])
            nbr.setdefault(e[1], []).append(e[0])
    loops, seen = [], set()
    starts = [v for v, ns in nbr.items() if len(ns) == 1] + list(nbr)
    for s in starts:
        if s in seen:
            continue
        loop, prev, cur = [], None, s
        while cur is not None and cur not in seen:
            loop.append(cur)
            seen.add(cur)
            nx = [w for w in nbr[cur] if w != prev and w not in seen]
            prev, cur = cur, (nx[0] if nx else None)
        if len(loop) >= 2:
            loops.append(loop)
    return loops


def curl_edges(P, F, UV, loops, normal_of, depth_of, extra=None):
    """Each loose edge rounded (owner, 28 Dec 2026): it curls under, a few millimetres across, back in towards the
    body. Returns {new point: the edge point it came from}."""
    copy_of = {}
    nb = {}
    for f in F:
        for k in range(len(f)):
            nb.setdefault(f[k], set()).update(f)
    for loop in loops:
        along, out = {}, {}
        for v in loop:
            inner = [w for w in nb.get(v, ()) if w != v and w not in loop]
            c = sum((P[w] for w in inner), Vector((0, 0, 0))) / max(len(inner), 1) if inner else P[v]
            n = normal_of(v)
            a = P[v] - c
            a = a - n * a.dot(n)
            along[v] = a.normalized() if a.length > 1e-6 else Vector((0, 0, -1))
            out[v] = n
        rows = [loop]
        for (dn, ot) in [(0.002, 0.25), (0.0015, 0.75), (-0.008, 1.0)]:
            row = []
            for v in loop:
                q = P[v] + along[v] * dn - out[v] * (ot * depth_of(v))
                if abs(P[v].x) < 2e-4:
                    q.x = 0.0
                row.append(len(P))
                P.append(q)
                UV.append(UV[v])
                copy_of[len(P) - 1] = v
                if extra is not None:
                    extra(len(P) - 1, v)
            rows.append(row)
        closed = len(loop) > 2 and (P[loop[0]] - P[loop[-1]]).length < 0.03 and abs(P[loop[0]].x) > 2e-4
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(len(loop) - (0 if closed else 1)):
                j2 = (j + 1) % len(loop)
                qd = [r0[j], r0[j2], r1[j2], r1[j]]
                nn = (P[qd[1]] - P[qd[0]]).cross(P[qd[3]] - P[qd[0]])
                cc = (P[qd[0]] + P[qd[2]]) / 2
                centre = P[loop[j]] - out[loop[j]] * 0.6 * depth_of(loop[j])
                if nn.dot(cc - centre) < 0:
                    qd.reverse()
                F.append(qd)
    return copy_of


def raster_uv(polys_uv, res=1024):
    """Polygons in texture space filled into a mask (1 inside)."""
    m = np.zeros((res, res), np.float32)
    for uv in polys_uv:
        uv = np.array(uv) * (res - 1)
        for k in range(1, len(uv) - 1):
            tri = np.array([uv[0], uv[k], uv[k + 1]])
            x0, y0 = np.floor(tri.min(0)).astype(int)
            x1, y1 = np.ceil(tri.max(0)).astype(int)
            if x1 - x0 > 300 or y1 - y0 > 300:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
            (ax, ay), (bx, by), (cx, cy) = tri
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
            ins = (l1 >= -0.01) & (l2 >= -0.01) & (1 - l1 - l2 >= -0.01)
            yy, xx = gy[ins], gx[ins]
            ok = (yy >= 0) & (yy < res) & (xx >= 0) & (xx < res)
            m[yy[ok], xx[ok]] = 1.0
    return m


def finish(B, name, P, F, UV, WW, curl_set, extra, gap, slot="base", rib=None, hides="top", map_=True):
    """Mirror, carry back to rest, hold its curls and lowest rows off the body at rest too, and save."""
    N = len(P)
    mi = {}
    RIB = dict(rib or {})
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
    F = F + [[mi[i] for i in reversed(f)] for f in F]
    tris = [[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1) if len({f[0], f[k], f[k + 1]}) == 3]
    nrms = [Vector((0, 0, 0)) for _ in P]
    for t in tris:
        nn = (P[t[1]] - P[t[0]]).cross(P[t[2]] - P[t[0]])
        for k in t:
            nrms[k] += nn
    for i in range(len(P)):
        M = Matrix(((0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0)))
        for b, x in G.top4(WW[i]):
            if x > 0:
                M = M + B.SK.get(b, Matrix.Identity(4)) * x
        Mi = M.inverted_safe()
        P[i] = Mi @ P[i]
        nrms[i] = Mi.to_3x3() @ nrms[i]
    # (its curls and edges held off the body at rest too, by the body's own points' normals, as the fit test
    # measures: the idle sways the hips and swings the arms a little more than it was built on)
    held = set(curl_set) | {mi[i] for i in curl_set}
    for i in held:
        _, j, d = B.kd_r.find(P[i])
        if d > 0.04:
            continue
        h = (P[i] - B.rest[j]).dot(B.rest_n[j])
        need = gap + 0.003 if gap > 0.004 else 0.0075
        need = max(need, 0.0075)
        if h < need:
            P[i] = P[i] + B.rest_n[j] * (need - h)
    data = {
        "name": name, "body": B.key, "slot": slot, "gap": gap,
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n.normalized().x, n.normalized().z, -n.normalized().y] for n in nrms],
        "shade": [1.0] * len(P), "crease": [1.0] * len(P), "inside": [0.9] * len(P),
        "uv": [list(u) for u in UV],
        "arm": [1 if sum(x for b, x in WW[i].items() if b in ARM_ALL) > 0.5 else 0 for i in range(len(P))],
        "bones": [[b for b, _ in G.top4(w)] for w in WW],
        "weights": [[x for _, x in G.top4(w)] for w in WW],
        "index": [i for t in tris for i in (t[0], t[2], t[1])],
        "tips": [],
        "shadowed": [0.0] * len(P),
    }
    if RIB:
        data["rib"] = [[RIB[i][0], RIB[i][1]] if i in RIB else [0.0, 0.0] for i in range(len(P))]
    if map_:
        data["map"] = "garment_" + name
        data["plain"] = 0.64
        data["hides"] = hides
        data["hide_erode"] = 4.0
    with open(os.path.join(OUT, "garment_%s_%s.json" % (name, B.key)), "w") as fh:
        json.dump(data, fh)
    print(name, B.key, "points", len(P), "triangles", len(tris))
    return P, tris


def top(key, spec, B=None):
    """A top as one sewn piece. spec: name; neck crew | scoop | v | boat (v_depth below the neck's base for a V);
    sleeve long | three_quarter | short | none; hem (metres above or below the hip joint, -0.06 the Henley's);
    gap; loose (more room toward the hem); rib (knit bands at the hem and cuffs); hood None | "up" | "down"."""
    B = B or Body(key)
    name = spec["name"]
    gap = spec.get("gap", 0.005)
    hem = B.pelvis.z + spec.get("hem", -0.06)
    sleeve = spec.get("sleeve", "long")
    neck = spec.get("neck", "crew")
    loose = spec.get("loose", 0.0)
    bm = bmesh.new()
    bm.from_mesh(B.me)
    bm.verts.ensure_lookup_table()
    ov = bm.verts.layers.int.new("ov")
    for v in bm.verts:
        v[ov] = v.index + 1
        v.co = B.posed[v.index]
    dl = bm.verts.layers.deform.active
    names = [g.name for g in B.body.vertex_groups]
    of = bm.faces.layers.int.new("of")
    keep = []
    for f in bm.faces:
        f[of] = f.index + 1
        c = f.calc_center_median()
        if c.x < -1e-5:
            continue
        acc = {}
        for v in f.verts:
            for gi, w in v[dl].items():
                acc[names[gi]] = acc.get(names[gi], 0.0) + w
        tb = max(acc, key=acc.get) if acc else ""
        if tb in G.TORSO_BONES or (tb in ("thigh_l", "thigh_r") and c.z > hem - 0.06):
            keep.append(f)
    ks = set(keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in ks], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)

    def arm_face(f):
        aw = 0.0
        for v in f.verts:
            aw += sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l"))
        return aw / max(len(f.verts), 1) > 0.5

    def cut(co_, no_, drop):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co_, plane_no=no_)
        gone = [f for f in bm.faces if (f.calc_center_median() - co_).dot(no_) > 0 and drop(f)]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    cut(Vector((0, 0, hem)), Vector((0, 0, -1)), lambda f: not arm_face(f))             # the level hem
    if sleeve == "none":                                                                 # the armhole
        # (the arm's faces past the shoulder only: the old test also took every body face below the armpit, so a
        # waistcoat or bathing suit was only a strip across the shoulders)
        ap = B.shoulder + B.up_dir * 0.005
        cut(ap, B.up_dir, lambda f: arm_face(f))
        cuff_pt, cuff_dir = ap, B.up_dir
    else:
        if sleeve == "long":
            cuff_pt, cuff_dir = B.hand - B.arm_dir * 0.075, B.arm_dir
        elif sleeve == "three_quarter":
            cuff_pt, cuff_dir = B.elbow + B.arm_dir * 0.09, B.arm_dir
        else:                                                                            # short: mid upper arm
            cuff_pt, cuff_dir = B.shoulder + (B.elbow - B.shoulder) * 0.5, B.up_dir
        cut(cuff_pt, cuff_dir, lambda f: arm_face(f))
    # the neckline: a plane from its front height to its back height, round the neck only
    z_f = B.neck.z - 0.045 - (0.06 if neck == "scoop" else 0.0)
    z_b = B.neck.z + 0.005 - (0.02 if neck == "scoop" else 0.0)
    if neck == "boat":
        z_f, z_b = B.neck.z - 0.03, B.neck.z - 0.01
    p0, p1 = Vector((0, B.yf, z_f)), Vector((0, B.yb, z_b))
    nrm = (p1 - p0).normalized().cross(Vector((1, 0, 0))).normalized()
    if nrm.z < 0:
        nrm = -nrm
    wide = 0.1 if neck == "boat" else (0.075 if neck == "scoop" else 0.06)
    cut(p0, nrm, lambda f: math.hypot(f.calc_center_median().x, f.calc_center_median().y - B.axis.y) < B.rn + wide)
    gone = [f for f in bm.faces if (f.calc_center_median() - p0).dot(nrm) > 0.002]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    if neck == "v":
        v_bot = B.neck.z - spec.get("v_depth", 0.14)
        qa, qb = Vector((0.0, 0, v_bot)), Vector((0.05, 0, z_f + 0.01))
        t_ = (qb - qa).normalized()
        n_ = Vector((0, 1, 0)).cross(t_).normalized()
        if n_.x > 0:
            n_ = -n_
        cut(qa, n_, lambda f: f.calc_center_median().y < B.axis.y - 0.01 and f.calc_center_median().z > v_bot - 0.005)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()
    # its map: where it covers the body, by the body's texture places (the faces left whole under it)
    uvl = bm.loops.layers.uv.active
    whole = []
    me = B.me
    for f in bm.faces:
        oi = f[of] - 1
        if oi < 0 or oi >= len(me.polygons):
            continue
        op = me.polygons[oi]
        if len(f.verts) != len(op.vertices) or any(v[ov] == 0 for v in f.verts):
            continue
        uvs = [(me.uv_layers[0].data[li].uv[0], 1.0 - me.uv_layers[0].data[li].uv[1]) for li in op.loop_indices]
        whole.append(uvs)
    cov = raster_uv(whole)
    UVB = {}
    for f in bm.faces:
        for lp in f.loops:
            UVB.setdefault(lp.vert.index, (lp[uvl].uv[0], 1.0 - lp[uvl].uv[1]))
    for v in bm.verts:
        n = v.normal.copy()
        if abs(v.co.x) < 1e-4:
            n.x = 0.0
            n.normalize()
        aw = sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l"))
        dc = (Vector((abs(v.co.x), v.co.y, v.co.z)) - cuff_pt).dot(-cuff_dir)
        ease = 0.006 * max(0.0, 1.0 - dc / 0.04) if aw > 0.3 and dc > -0.01 and sleeve != "none" else 0.0
        lz = loose * max(0.0, min(1.0, (B.pelvis.z + 0.25 - v.co.z) / 0.35))
        v.co = v.co + n * (gap + 0.003 * min(1.0, aw) + ease + lz)
    bm.verts.ensure_lookup_table()
    P = [v.co.copy() for v in bm.verts]
    UV = [UVB.get(v.index, (0.0, 0.0)) for v in bm.verts]
    F = [[v.index for v in f.verts] for f in bm.faces]
    armw = {v.index: sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l")) for v in bm.verts}
    for i in range(len(P)):
        P[i] = B.clear(P[i], max(0.004, gap * 0.8), armw.get(i, 0.0) > 0.5)
        if abs(bm.verts[i].co.x) < 1e-4:
            P[i].x = 0.0
    own_w = {}
    for v in bm.verts:
        w_ = {names[gi]: x for gi, x in v[dl].items() if x > 1e-4}
        if w_:
            s_ = sum(w_.values())
            own_w[v.index] = {k: x / s_ for k, x in w_.items()}
    # (the hem's edge back on its level: the holding off moved its points by different amounts)
    for i, v in enumerate(bm.verts):
        if abs(P[i].z - hem) < 0.004 and armw.get(i, 0.0) <= 0.3:
            P[i].z = hem
    hood_pts = set()
    if spec.get("hood"):
        hood_pts = add_hood(B, P, F, UV, spec["hood"])
    # the loose edges rounded: hem, cuffs or armholes, neckline (or the hood's opening)
    tree = BVHTree.FromPolygons(P, F)

    def nrm_of(v):
        loc, no, _, _ = tree.find_nearest(P[v])
        bl, _, _, _ = B.bvh.find_nearest(P[v])
        no = no if no is not None else Vector((0, 0, 1))
        if bl is not None and no.dot(P[v] - bl) < 0:
            no = -no
        return no

    def depth_of(v):
        bl, _, _, d = B.bvh.find_nearest(P[v])
        h = (P[v] - bl).length if bl is not None else 0.01
        return max(0.0015, min(0.0035, h - 0.0045))
    loops = boundary_loops(P, F, skip=lambda e: abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)
    copy_of = curl_edges(P, F, UV, loops, nrm_of, depth_of)
    edge_pts = {v for lp in loops for v in lp}
    WW = []
    for i in range(len(P)):
        src = copy_of.get(i, i)
        if src in hood_pts:                     # (a hood moves with the head when up, the back when down)
            WW.append(hood_pts_w(B, P[src], spec["hood"]))
        else:
            WW.append(own_w.get(src) or B.surf_w(P[src]))
    RIB = {}
    if spec.get("rib"):
        for i in range(len(P)):
            src = copy_of.get(i, i)
            if armw.get(src, 0.0) > 0.3:
                r = P[src] - cuff_pt
                r = r - cuff_dir * r.dot(cuff_dir)
                b1 = Vector((0, 0, -1)) - cuff_dir * cuff_dir.z
                b1.normalize()
                b2 = cuff_dir.cross(b1)
                dc = 0.0 if i in copy_of else max(0.0, min((P[src] - cuff_pt).dot(-cuff_dir), 0.5))
                RIB[i] = (abs(math.atan2(r.dot(b2), r.dot(b1))) * 0.045, 10.0 + dc)
            else:
                dz = 0.0 if i in copy_of else max(0.0, min(P[src].z - hem, 0.5))
                RIB[i] = (abs(math.atan2(P[src].x, -(P[src].y - B.axis.y))) * 0.15, 10.0 + dz)
    curl_set = set(copy_of) | edge_pts | {i for i in range(len(P)) if P[i].z < hem + 0.04}
    P2, tris = finish(B, name, P, F, UV, WW, curl_set, None, gap, rib=RIB, hides="top")
    # the map: R and B where it covers the body (both halves: the other half's faces mirrored in 3D, found by
    # their own texture places), G its plain cloth
    if True:
        from PIL import Image
        cov2 = np.maximum(cov, mirror_texture(B, bm, of))
        img = np.stack([cov2, np.full_like(cov2, 0.64), cov2, np.ones_like(cov2)], -1)
        Image.fromarray((img * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_%s_%s.png" % (name, key)))
    bm.free()
    return B


def head_shape(B):
    """The head's middle and half-sizes, from its own points."""
    hp = np.array([tuple(B.posed[i]) for i in range(len(B.posed)) if B.bw[i].get("head", B.bw[i].get("Head", 0.0)) > 0.5])
    lo, hi = hp.min(0), hp.max(0)
    return Vector(tuple((lo + hi) / 2)), Vector(tuple((hi - lo) / 2))


def hood_pts_w(B, p, state):
    if state == "up":
        hc, hr = head_shape(B)
        t = max(0.0, min(1.0, (p.z - (B.neck.z - 0.02)) / 0.08))
        return G.blend([{"neck_01": 1.0}, {"head": 1.0}], [1.0 - t, t])
    return {"spine_03": 1.0}


def add_hood(B, P, F, UV, state):
    """A hood sewn on at the neckline (owner, 26 and 29 Dec 2026: two states): up, a shell round the back and top
    of the head 2.5 cm off it, open round the face, its sides meeting under the chin; down, the same shell turned
    back over the neckline's back and lying on the upper back. Returns its points."""
    hc, hr = head_shape(B)
    loops = boundary_loops(P, F, skip=lambda e: abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)
    # the neckline: the highest of the open edges (on a large man's shoulders the old test of its size missed it)
    neck_l = None
    best = -1e9
    for lp in loops:
        if len(lp) < 6:
            continue
        mz = sum(P[v].z for v in lp) / len(lp)
        if mz > best:
            best, neck_l = mz, lp
    if neck_l is None:
        return set()
    if P[neck_l[0]].y > P[neck_l[-1]].y:                             # (from the front round to the back)
        neck_l = neck_l[::-1]
    rx, ry, rz = hr.x + 0.025, hr.y + 0.028, hr.z + 0.025
    th_open = 1.2                                                     # (the opening round the face)
    NR = 12
    phi0 = -0.55
    rows = [neck_l]
    new = set()
    for r in range(1, NR + 1):
        f_ = r / NR
        phi = phi0 + (math.pi / 2 - phi0) * f_
        row = []
        for v in neck_l:
            n = P[v]
            th = math.atan2(n.x, -(n.y - hc.y))
            s_ = max(0.0, min(1.0, f_ / 0.35))
            th2 = max(abs(th), th_open * s_) if th >= 0 else -max(abs(th), th_open * s_)
            th2 = abs(th2)
            e = Vector((rx * math.cos(phi) * math.sin(th2), hc.y - ry * math.cos(phi) * math.cos(th2), hc.z + rz * math.sin(phi)))
            e = Vector((e.x, e.y, e.z))
            q = n.lerp(e, min(1.0, f_ / 0.3) ** 0.8) if f_ < 0.3 else e
            if r == NR or abs(n.x) < 2e-4:
                q.x = 0.0
            row.append(len(P))
            P.append(q)
            UV.append(UV[v])
            new.add(len(P) - 1)
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(len(neck_l) - 1):
            qd = [r0[j], r0[j + 1], r1[j + 1], r1[j]]
            nn = (P[qd[1]] - P[qd[0]]).cross(P[qd[3]] - P[qd[0]])
            cc = (P[qd[0]] + P[qd[2]]) / 2
            if nn.dot(cc - hc) < 0:
                qd.reverse()
            F.append(qd)
    if state == "down":
        # turned back over the neckline's back and down onto the upper back, lying on it
        piv = Vector((0.0, B.yb + 0.01, B.neck.z - 0.01))
        ang = math.radians(150)
        rot = Matrix.Rotation(ang, 3, "X")
        for i in new:
            d = P[i] - piv
            q = piv + rot @ d
            q = Vector((q.x, q.y, q.z))
            # flattened onto the back: no taller off it than a folded hood is
            loc, no, _, dd = B.bvh.find_nearest(q)
            if loc is not None:
                h = (q - loc).dot(no)
                if h > 0.03:
                    q = loc + no * (0.03 + (h - 0.03) * 0.3)
            P[i] = B.clear(q, 0.012)
            if abs(P[i].x) < 2e-4:
                P[i].x = 0.0
    else:
        for i in new:
            P[i] = B.clear(P[i], 0.015)
            if abs(P[i].x) < 2e-4:
                P[i].x = 0.0
    return new


def mirror_texture(B, bm, of):
    """The texture places of the faces on the other side matching those left whole on this one."""
    me = B.me
    left = set()
    for f in bm.faces:
        oi = f[of] - 1
        if 0 <= oi < len(me.polygons) and len(f.verts) == len(me.polygons[oi].vertices):
            left.add(oi)
    # each face's centre, mirrored, matched to the nearest face's centre on the other side
    cents = [Vector(B.body.matrix_world @ p.center) for p in me.polygons]
    kd = KDTree(len(cents))
    for k, c in enumerate(cents):
        kd.insert(c, k)
    kd.balance()
    polys = []
    for oi in left:
        c = cents[oi]
        if c.x < 1e-4:
            continue
        _, j, d = kd.find(Vector((-c.x, c.y, c.z)))
        if d < 0.01:
            op = me.polygons[j]
            polys.append([(me.uv_layers[0].data[li].uv[0], 1.0 - me.uv_layers[0].data[li].uv[1]) for li in op.loop_indices])
    return raster_uv(polys)


def skirt(key, spec, B=None):
    """A sheet hanging from a line round the body (a skirt, apron, wrap, sash, ruffle or a coat's tails). spec:
    name; top and bottom (metres from the hip joint); span: the angle round from the front (0) it covers each way
    (math.pi all round; a pair (a0, a1) for a piece from a0 to a1 on each side, as tails behind); flare (how much
    wider at its hem); gap; over: another skirt's name it lies on (a ruffle on a skirt)."""
    B = B or Body(key)
    name = spec["name"]
    gap = spec.get("gap", 0.012)
    z0 = B.pelvis.z + spec.get("top", 0.0)
    z1 = B.pelvis.z + spec.get("bottom", -0.5)
    flare = spec.get("flare", 0.1)
    span = spec.get("span", math.pi)
    a0, a1 = (0.0, span) if not isinstance(span, (tuple, list)) else span
    full = a0 <= 1e-6 and a1 >= math.pi - 1e-6
    NC = max(4, int((a1 - a0) / 0.09))
    NR = max(4, int((z0 - z1) / 0.03))
    pts = np.array([tuple(p) for p in B.posed])
    cy = B.axis.y + 0.005

    B._kd_b()
    body_only = np.zeros(len(pts), bool)
    body_only[B._bv] = True

    def body_r(a, z, band=0.025):
        """How far out the body reaches at angle a (0 in front, increasing to the left) round the axis at z."""
        d = pts[:, :2] - np.array([0.0, cy])
        ang = np.arctan2(d[:, 0], -d[:, 1])
        sel = (np.abs(pts[:, 2] - z) < band) & (np.abs(((ang - a) + math.pi) % (2 * math.pi) - math.pi) < 0.18)
        sel &= body_only                                   # (not the hands hanging beside the hips)
        if not sel.any():
            return 0.1
        return float(np.linalg.norm(d[sel], axis=1).max())
    base = None
    if spec.get("over"):
        od = json.load(open(os.path.join(OUT, "garment_%s_%s.json" % (spec["over"], key))))
        ov_ = np.array(od["vertex"])
        base = np.stack([ov_[:, 0], -ov_[:, 2], ov_[:, 1]], -1)
    angs = [a0 + (a1 - a0) * c / NC for c in range(NC + 1)]
    zs = [z0 + (z1 - z0) * r / NR for r in range(NR + 1)]
    R = np.zeros((NR + 1, NC + 1))
    for c, a in enumerate(angs):
        run = 0.0
        for r, z in enumerate(zs):
            br = body_r(a, z)
            if base is not None:
                dd = base[:, :2] - np.array([0.0, cy])
                ang = np.arctan2(dd[:, 0], -dd[:, 1])
                sel = (np.abs(base[:, 2] - z) < 0.02) & (np.abs(((ang - a) + math.pi) % (2 * math.pi) - math.pi) < 0.15)
                if sel.any():
                    br = max(br, float(np.linalg.norm(dd[sel], axis=1).max()) - gap + 0.006)
            t = r / NR
            run = max(run, br + gap) if r < 3 or spec.get("fitted") else max(run, br + gap)
            R[r, c] = run + flare * t ** 1.3
    # smoothed round and down (no lumps over the hips)
    for _ in range(3):
        R2 = R.copy()
        R2[:, 1:-1] = (R[:, :-2] + 2 * R[:, 1:-1] + R[:, 2:]) / 4
        R2[1:-1, :] = np.maximum(R2[1:-1, :], (R2[:-2, :] + 2 * R2[1:-1, :] + R2[2:, :]) / 4)
        R = np.maximum(R, R2)
    P, UV, F, WW = [], [], [], []
    idx = {}
    for r, z in enumerate(zs):
        for c, a in enumerate(angs):
            x, y = math.sin(a) * R[r, c], cy - math.cos(a) * R[r, c]
            if abs(math.sin(a)) < 1e-6:
                x = 0.0
            idx[(r, c)] = len(P)
            p = Vector((x, y, z))
            p = B.clear_torso(p, gap * 0.8)
            P.append(p)
            UV.append((0.0, 0.0))
            t = r / NR
            w = B.surf_w_torso(Vector((x, y, z0)))
            side = "thigh_l" if x >= 0 else "thigh_r"
            if t > 0:
                w = G.blend([w, {side: 1.0}], [1.0 - 0.6 * t, 0.6 * t])
            WW.append(w)
    for r in range(NR):
        for c in range(NC):
            q = [idx[(r, c)], idx[(r, c + 1)], idx[(r + 1, c + 1)], idx[(r + 1, c)]]
            nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
            mid = (P[q[0]] + P[q[2]]) / 2
            out = Vector((mid.x, mid.y - cy, 0))
            if nn.dot(out) < 0:
                q.reverse()
            F.append(q)
    # its edges rounded (the hem; a piece's sides)

    def nrm_of(v):
        r_, c_ = divmod(v, NC + 1)
        a = angs[c_]
        return Vector((math.sin(a), -math.cos(a), 0.0))
    skip = (lambda e: abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4) if (full or a0 <= 1e-6) else (lambda e: False)
    loops = boundary_loops(P, F, skip=lambda e: skip(e) or (P[e[0]].z > z0 - 0.005 and P[e[1]].z > z0 - 0.005))
    copy_of = curl_edges(P, F, UV, loops, nrm_of, lambda v: 0.003)
    for i, v in copy_of.items():
        WW.append(WW[v])
    curl_set = set(range(len(P)))
    finish(B, name, P, F, UV, WW, curl_set, None, gap, slot="outer", map_=False)
    return B


# the towns' garments (owner, 29 Dec 2026: every town's clothes as sewn pieces, first drafts)
TOPS = {
    "shirt": dict(name="shirt", neck="crew", sleeve="long", hem=-0.06, gap=0.005),
    "vshirt": dict(name="vshirt", neck="v", v_depth=0.16, sleeve="long", hem=-0.05, gap=0.006, loose=0.006),
    "workshirt": dict(name="workshirt", neck="crew", sleeve="long", hem=-0.06, gap=0.006),
    "linenshirt": dict(name="linenshirt", neck="v", v_depth=0.1, sleeve="long", hem=-0.12, gap=0.007, loose=0.012),
    "warmtop": dict(name="warmtop", neck="crew", sleeve="long", hem=-0.02, gap=0.006, rib=True),
    "knittop": dict(name="knittop", neck="scoop", sleeve="long", hem=-0.06, gap=0.006, rib=True),
    "knittop_hoodup": dict(name="knittop_hoodup", neck="crew", sleeve="long", hem=-0.06, gap=0.006, rib=True, hood="up"),
    "knittop_hooddown": dict(name="knittop_hooddown", neck="crew", sleeve="long", hem=-0.06, gap=0.006, rib=True, hood="down"),
    "tunic": dict(name="tunic", neck="crew", sleeve="long", hem=-0.09, gap=0.007, loose=0.006),
    "kuspuk": dict(name="kuspuk", neck="crew", sleeve="long", hem=-0.08, gap=0.007, loose=0.008),
    "kuspuk_hoodup": dict(name="kuspuk_hoodup", neck="crew", sleeve="long", hem=-0.08, gap=0.007, loose=0.008, hood="up"),
    "kuspuk_hooddown": dict(name="kuspuk_hooddown", neck="crew", sleeve="long", hem=-0.08, gap=0.007, loose=0.008, hood="down"),
    "bodice": dict(name="bodice", neck="scoop", sleeve="short", hem=0.04, gap=0.004),
    "waistcoat": dict(name="waistcoat", neck="v", v_depth=0.2, sleeve="none", hem=-0.05, gap=0.009),
    "swimsuit": dict(name="swimsuit", neck="scoop", sleeve="none", hem=-0.02, gap=0.003),
    "bib": dict(name="bib", neck="boat", sleeve="none", hem=0.02, gap=0.009),
}
SKIRTS = {
    "bellskirt": dict(name="bellskirt", top=0.06, bottom=-0.82, flare=0.16, gap=0.012),
    "ribbon": dict(name="ribbon", top=-0.68, bottom=-0.74, flare=0.0, gap=0.004, over="bellskirt"),
    "apron": dict(name="apron", top=0.06, bottom=-0.45, flare=0.04, span=1.25, gap=0.008, over="bellskirt"),
    "flamenco": dict(name="flamenco", top=0.04, bottom=-0.86, flare=0.12, gap=0.012),
    "ruffle1": dict(name="ruffle1", top=-0.62, bottom=-0.78, flare=0.06, gap=0.008, over="flamenco"),
    "ruffle2": dict(name="ruffle2", top=-0.42, bottom=-0.6, flare=0.06, gap=0.008, over="flamenco"),
    "tails": dict(name="tails", top=0.02, bottom=-0.5, flare=0.06, span=(1.9, math.pi), gap=0.016),
    "wrap": dict(name="wrap", top=0.02, bottom=-0.28, flare=0.04, gap=0.008),
    "sash": dict(name="sash", top=0.08, bottom=-0.02, flare=0.0, gap=0.008),
    "leatherapron": dict(name="leatherapron", top=0.3, bottom=-0.45, flare=0.03, span=1.4, gap=0.012),
    "kuspukskirt": dict(name="kuspukskirt", top=-0.06, bottom=-0.3, flare=0.05, gap=0.012),
    "kuspuktrim": dict(name="kuspuktrim", top=-0.25, bottom=-0.3, flare=0.0, gap=0.004, over="kuspukskirt"),
    "tunicskirt": dict(name="tunicskirt", top=-0.07, bottom=-0.25, flare=0.04, gap=0.011),
    "robe": dict(name="robe", top=0.04, bottom=-0.84, flare=0.1, gap=0.014),
}


def main():
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    which = os.environ.get("GARMENTS", "all")
    for key in G.BODIES:
        if only and key not in only:
            continue
        B = Body(key)
        for nm, sp in TOPS.items():
            if which == "all" or nm in which.split(","):
                top(key, sp, B)
        for nm, sp in SKIRTS.items():                    # (in order: a ribbon or apron after its skirt)
            if which == "all" or nm in which.split(","):
                skirt(key, sp, B)


if __name__ == "__main__":
    main()
