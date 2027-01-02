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
        # the crotch: the lowest point of the body on its centre line (owner, 30 Dec 2026: no top may reach below
        # it, or it closes between the legs as a onesie does)
        mid = co[(np.abs(co[:, 0]) < 0.004) & (co[:, 2] > 0.4) & (co[:, 2] < self.pelvis.z + 0.05)]
        self.crotch_z = float(mid[:, 2].min()) if len(mid) else self.pelvis.z - 0.08
        self._layers = {}
        # (the head's bone as the skeleton names it: "Head"; a hood weighted to "head" was bound to the root)
        self.head_bone = "Head" if any("Head" in w for w in self.bw) else "head"

    def layer(self, name):
        """A garment already built for this body (sewn here or in garments.py), as it stands in the idle: its
        points and faces and a tree of them, its outward side found from the body beneath."""
        if name in self._layers:
            return self._layers[name]
        fn = os.path.join(OUT, "garment_%s_%s.json" % (name, self.key))
        if not os.path.exists(fn):
            self._layers[name] = None
            return None
        d = json.load(open(fn))
        P = []
        for v, bs, ws in zip(d["vertex"], d["bones"], d["weights"]):
            w = {b: x for b, x in zip(bs, ws) if x > 0}
            P.append(G.pose_point(Vector((v[0], -v[2], v[1])), w or {"spine_01": 1.0}, self.SK))
        ix = d["index"]
        tris = [(ix[k], ix[k + 2], ix[k + 1]) for k in range(0, len(ix), 3)]
        W = [{b: x for b, x in zip(bs, ws) if x > 0} for bs, ws in zip(d["bones"], d["weights"])]
        arm = d.get("arm", [0] * len(P))
        # (its sleeves and its body apart: a sleeve is fitted over a sleeve, a body over a body; owner, 30 Dec 2026,
        # a coat's sleeves pushed off the shirt's side folded into the arm)
        parts = {}
        for part in (0, 1):
            # (a face with two or three sleeve points is the sleeve's, else the body's: 30 Dec 2026, the body's had
            # held only the faces touching a sleeve, so nothing was fitted over the rest of the body beneath)
            na_ = [sum(arm[i] for i in t) for t in tris]
            tp = [t for t, a_ in zip(tris, na_) if (a_ >= 2) == (part == 1)]
            idx_ = [i for i in range(len(P)) if arm[i] == part]
            kd = KDTree(max(len(idx_), 1))
            for i in idx_:
                kd.insert(P[i], i)
            kd.balance()
            parts[part] = {"bvh": BVHTree.FromPolygons(P, tp) if tp else None, "kd": kd if idx_ else None}
        L = {"P": P, "tris": tris, "bvh": BVHTree.FromPolygons(P, tris), "pts": np.array([tuple(p) for p in P]),
             "W": W, "arm": arm, "parts": parts}
        kd = KDTree(len(P))
        for k, p in enumerate(P):
            kd.insert(p, k)
        kd.balance()
        L["kd"] = kd
        self._layers[name] = L
        return L

    def follow_w(self, p, w, names, near=0.015, far=0.04, arm=0):
        """Weights taken over from the garment beneath where a piece lies close over it (owner, 30 Dec 2026: an
        outer piece weighted its own way drifted through the one under it in the idle): within near of it, that
        garment's own weights at its nearest point; out to far, a blend; beyond, its own."""
        best = None
        for nm in names:
            L = self.layer(nm)
            if L is None:
                continue
            kdp = L["parts"][arm]["kd"]
            if kdp is None:
                continue
            _, k, d = kdp.find(p)
            if best is None or d < best[0]:
                best = (d, L["W"][k])
        if best is None or best[0] >= far:
            return w
        f = 1.0 if best[0] <= near else (far - best[0]) / (far - near)
        return G.blend([best[1], w], [f, 1.0 - f])

    def clear_over(self, p, gap, names, reach=0.05, arm=0):
        """p moved out until it lies gap outside every garment named beneath it (as posed), by its nearest face,
        on the side away from the body (owner, 30 Dec 2026: each layer fitted over the ones under it)."""
        for _ in range(2):
            for nm in names:
                L = self.layer(nm)
                if L is None:
                    continue
                bv_ = L["parts"][arm]["bvh"]
                if bv_ is None:
                    continue
                loc, no, fi, d = bv_.find_nearest(p)
                if loc is None or d > reach:
                    continue
                bl, bn, _, _ = self.bvh.find_nearest(loc)
                if bl is not None and no.dot(loc - bl) < 0:
                    no = -no
                if bl is not None and (loc - bl).length < 1e-4:
                    no = bn
                h = (p - loc).dot(no)
                if h < gap:
                    p = p + no * (gap - h)
        return p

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
    directed = set()
    for f in F:
        for k in range(len(f)):
            nb.setdefault(f[k], set()).update(f)
            directed.add((f[k], f[(k + 1) % len(f)]))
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
        # (each roll quad wound as the cloth beside it is, through the edge they share, so every quad faces the
        # same way as the garment: owner, 30 Dec 2026, every other one had faced in and the edges looked torn)
        for r0, r1 in zip(rows, rows[1:]):
            for j in range(len(loop) - (0 if closed else 1)):
                j2 = (j + 1) % len(loop)
                a_, b_ = loop[j], loop[j2]
                if (a_, b_) in directed:
                    qd = [r0[j2], r0[j], r1[j], r1[j2]]
                elif (b_, a_) in directed:
                    qd = [r0[j], r0[j2], r1[j2], r1[j]]
                else:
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


def finish(B, name, P, F, UV, WW, curl_set, extra, gap, slot="base", rib=None, hides="top", map_=True, under=None,
           edge=None, mirror=True, embroidery=None, lining=False, slit=None, shade=None, opening=False, bare=None,
           face_uv=None):
    """Mirror (unless it's on one side only), carry back to rest, hold its curls and lowest rows off the body at rest too, and save."""
    # (a point of its open edge within 1.5 mm of the middle is on the middle: one a hair off it was mirrored as a
    # second point beside it, and the two halves showed a slit of skin between them down from a V's point;
    # 30 Dec 2026, Hugh Mane's kuspuk)
    ecount = {}
    for f_ in F:
        for k_ in range(len(f_)):
            e_ = tuple(sorted((f_[k_], f_[(k_ + 1) % len(f_)])))
            ecount[e_] = ecount.get(e_, 0) + 1
    for e_, c_ in ecount.items():
        if c_ == 1:
            for v_ in e_:
                if 0.0 < abs(P[v_].x) < 0.004:
                    P[v_].x = 0.0
    N = len(P)
    mi = {}
    RIB = dict(rib or {})
    for i in range(N if mirror else 0):
        if abs(P[i].x) < 2e-4:
            mi[i] = i
        else:
            mi[i] = len(P)
            P.append(Vector((-P[i].x, P[i].y, P[i].z)))
            UV.append(UV[i])
            WW.append({mir_bone(b): x for b, x in WW[i].items()})
            if i in RIB:
                RIB[len(P) - 1] = RIB[i]
    if mirror:
        F = F + [[mi[i] for i in reversed(f)] for f in F]
    if slit:                                              # (an opening up one side only: a wrap's slit up one leg)
        sa_, sw_, sz_ = slit[:3]
        ramp_ = slit[3] if len(slit) > 3 else 0.12              # (how far down it takes to open fully)
        keep = []
        for f_ in F:
            c_ = sum((P[v] for v in f_), Vector((0, 0, 0))) / len(f_)
            a_ = math.atan2(c_.x, -(c_.y - B.axis.y))
            open_w = sw_ * max(0.0, min(1.0, (sz_ - c_.z) / ramp_))     # (narrowing to its top)
            if c_.z < sz_ and abs(a_ - sa_) < open_w:
                continue
            keep.append(f_)
        dropped_v = {v for f_ in F for v in f_} - {v for f_ in keep for v in f_}
        F = keep
        # (its edges straight, not stepped face by face: each point along the opening turned round the body onto the
        # slit's own edge line, as wide as it is at that height)
        kept_v = {v for f_ in F for v in f_}
        near_cut = set()
        for f_ in F:
            for v in f_:
                c_ = P[v]
                a_ = math.atan2(c_.x, -(c_.y - B.axis.y))
                ow = sw_ * max(0.0, min(1.0, (sz_ - c_.z) / ramp_))
                if c_.z < sz_ + 0.01 and abs(a_ - sa_) < ow + 0.12:
                    near_cut.add(v)
        ecount_ = {}
        for f_ in F:
            for k_ in range(len(f_)):
                e_ = tuple(sorted((f_[k_], f_[(k_ + 1) % len(f_)])))
                ecount_[e_] = ecount_.get(e_, 0) + 1
        bverts = {v for e_, c2 in ecount_.items() if c2 == 1 for v in e_} & near_cut
        for v in bverts:
            c_ = P[v]
            a_ = math.atan2(c_.x, -(c_.y - B.axis.y))
            ow = sw_ * max(0.0, min(1.0, (sz_ - c_.z) / ramp_))
            if ow <= 0.0:
                continue
            tgt = sa_ + (ow if a_ > sa_ else -ow)
            r_ = math.hypot(c_.x, c_.y - B.axis.y)
            P[v] = Vector((math.sin(tgt) * r_, B.axis.y - math.cos(tgt) * r_, c_.z))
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
    held = set(curl_set) | {mi[i] for i in curl_set if i in mi}
    edge_all = set(edge or ()) | {mi[i] for i in (edge or ()) if i in mi}       # (its rolled edges, tucked under)
    for i in held:
        _, j, d = B.kd_r.find(P[i])
        if d > 0.04:
            continue
        h = (P[i] - B.rest[j]).dot(B.rest_n[j])
        need = gap + 0.003 if gap > 0.004 else 0.0075
        need = max(need, 0.0075)
        if h < need:
            P[i] = P[i] + B.rest_n[j] * (need - h)
    # (split where the body's texture has a seam: a piece cut from the body kept one texture place a point, so the
    # faces over a seam in the body's map stretched right across the map and, where it's embroidered, drew its
    # flowers' colours in a line along the seam (the waist at Joyce's back); each corner there now has its own point,
    # in the same place, with the same normal and weights, only its texture place its face's own; 1 Jan 2027)
    if face_uv and not slit:
        n0 = len(F) // 2 if mirror else len(F)
        twin = {}
        shade_l = list(shade) if shade is not None and len(shade) == len(P) else None
        for fi in range(min(len(face_uv), n0)):
            cu = face_uv[fi]
            for fj, rev in ((fi, False), (fi + n0, True)) if mirror else ((fi, False),):
                f_ = F[fj]
                if len(f_) != len(cu):
                    continue
                for j in range(len(f_)):
                    uvc = cu[len(cu) - 1 - j] if rev else cu[j]
                    v = f_[j]
                    if abs(UV[v][0] - uvc[0]) + abs(UV[v][1] - uvc[1]) < 0.004:
                        continue
                    key_ = (v, round(uvc[0], 4), round(uvc[1], 4))
                    if key_ not in twin:
                        twin[key_] = len(P)
                        P.append(P[v].copy())
                        nrms.append(nrms[v].copy())
                        WW.append(dict(WW[v]))
                        UV.append(tuple(uvc))
                        if v in RIB:
                            RIB[len(P) - 1] = RIB[v]
                        if v in edge_all:
                            edge_all.add(len(P) - 1)
                        if shade_l is not None:
                            shade_l.append(shade_l[v])
                    f_[j] = twin[key_]
        if shade_l is not None:
            shade = shade_l
        tris = [[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1) if len({f[0], f[k], f[k + 1]}) == 3]
        print(name, B.key, "split at the body's texture seams:", len(twin), "points")
    data = {
        "name": name, "body": B.key, "slot": slot, "gap": gap,
        "vertex": [[p.x, p.z, -p.y] for p in P],
        "normal": [[n.normalized().x, n.normalized().z, -n.normalized().y] for n in nrms],
        "shade": [float(x) for x in shade] if shade is not None and len(shade) == len(P) else [1.0] * len(P),
        "crease": [1.0] * len(P), "inside": [0.9] * len(P),
        "uv": [list(u) for u in UV],
        "arm": [1 if sum(x for b, x in WW[i].items() if b in ARM_ALL) > 0.5 else 0 for i in range(len(P))],
        "bones": [[b for b, _ in G.top4(w)] for w in WW],
        "weights": [[x for _, x in G.top4(w)] for w in WW],
        "index": [i for t in tris for i in (t[0], t[2], t[1])],
        "tips": [],
        "shadowed": [0.0] * len(P),
        "under": list(under or []),
        "edge": [1 if i in edge_all else 0 for i in range(len(P))],
    }
    if RIB:
        data["rib"] = [[RIB[i][0], RIB[i][1]] if i in RIB else [0.0, 0.0] for i in range(len(P))]
    if embroidery:
        data["embroidery"] = embroidery
    if slit or opening:                                   # (made with an opening: a slit, a bow's gaps; the check reads it)
        data["opening"] = 1
    if lining:                                            # (a shirt's inside its own light colour: owner's rule)
        data["lining"] = 1
    if bare:                                              # (what it leaves bare that was painted on: sandals, the legs)
        data["bare"] = list(bare)
    if not map_:
        data["plain"] = 0.64                              # (its cloth shaded as a top's plain cloth)
    if map_:
        data["map"] = "garment_" + name
        data["plain"] = 0.64
        data["hides"] = hides
        data["hide_erode"] = 10.0                      # (wide enough that no skin is cut away beyond a sewn edge: 30 Dec 2026)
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
    hem = max(B.pelvis.z + spec.get("hem", -0.06), B.crotch_z + 0.045)   # (never below the crotch: no onesies)
    under = spec.get("under", [])
    fo = spec.get("front_only")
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
        if spec.get("region") == "overalls":
            # the overalls (owner, 30 Dec 2026: the trousers and bib one garment): the legs to the ankle and the
            # hips, the bib up the front of the chest, two straps over the shoulders to the back's waistband
            if tb not in ("thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r") and \
                    tb not in G.TORSO_BONES:
                continue
            keep.append(f)
        elif tb in G.TORSO_BONES or (tb in ("thigh_l", "thigh_r") and c.z > hem - 0.06):
            keep.append(f)
    ks = set(keep)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in ks], context="FACES")
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=6e-4)

    def arm_face(f):
        aw = 0.0
        for v in f.verts:
            aw += sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l"))
        return aw / max(len(f.verts), 1) > 0.5

    def cut(co_, no_, drop, close=0):
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co_, plane_no=no_)
        gone = {f for f in bm.faces if (f.calc_center_median() - co_).dot(no_) > 0 and drop(f)}
        # (a cut face with kept faces on two sides or more kept: a lone face cut out inside had left a slot, a thin
        # diagonal line of skin at the front of Joy Walking's armpit; owner, 2 Jan 2027)
        for _ in range(close):
            back = {f for f in gone if sum(1 for e in f.edges for g in e.link_faces if g is not f and g not in gone) >= 2}
            if not back:
                break
            gone -= back
        bmesh.ops.delete(bm, geom=list(gone), context="FACES")
    if spec.get("region") == "overalls":
        ankle = float(B.co[:, 2].min()) + 0.11
        waist = B.pelvis.z + 0.1
        bib_top = B.neck.z - 0.16
        cut(Vector((0, 0, ankle)), Vector((0, 0, -1)), lambda f: True)                  # the trouser hems
        # (the straps over the middle of each shoulder, between the neck and the shoulder's tip, by the body: owner,
        # 30 Dec 2026, they had stood up beside the neck on the broader men)
        s0 = B.rn + 0.3 * (B.shoulder.x - B.rn)
        s1 = s0 + 0.032
        bib_x = s1 + 0.004
        # the back high as well (owner, 30 Dec 2026, from a photograph: a back bib rising to a point between the
        # shoulder blades, where the two straps cross and run up over each shoulder): its sides straight lines
        # from the waistband at the bib's width up to the point, each strap a straight band from the point to the
        # top of its shoulder (both sides together make the cross)
        zbt = B.neck.z - 0.25                              # (the back bib's point)
        sm = (s0 + s1) / 2
        z_sh = B.neck.z - 0.05                             # (where a strap turns over the shoulder behind)
        hw_s = (s1 - s0) / 2
        pa, pb = Vector((0.0, 0.0, zbt + 0.02)), Vector((sm, 0.0, z_sh))
        dv = (pb - pa).normalized()
        nv = Vector((dv.z, 0.0, -dv.x))                    # (across the strap, in the back's plane)
        # (at its narrowest, where it meets the straps, as wide as one strap: owner, 30 Dec 2026)
        ve = (Vector((hw_s, 0, zbt)) - Vector((bib_x, 0, waist))).normalized()
        vn = Vector((ve.z, 0.0, -ve.x))
        if vn.z < 0:
            vn = -vn
        planes = [((0, 0, waist), (0, 0, 1)), ((0, 0, bib_top), (0, 0, 1)), ((bib_x, 0, 0), (1, 0, 0)),
                  ((s0, 0, 0), (1, 0, 0)), ((s1, 0, 0), (1, 0, 0)), ((0, 0, z_sh), (0, 0, 1)),
                  (tuple(Vector((bib_x, 0, waist))), tuple(vn)), ((0, 0, zbt), (0, 0, 1)),
                  (tuple(pa + nv * hw_s), tuple(nv)), (tuple(pa - nv * hw_s), tuple(nv))]
        for co_, no_ in planes:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector(co_), plane_no=Vector(no_))
        front_y = B.axis.y

        def strap(c):
            if c.y < front_y or c.z > z_sh:                # (up the front, and over the top of the shoulder)
                return s0 < c.x < s1
            q = Vector((abs(c.x), 0.0, c.z)) - pa          # (down the back: the diagonal to the bib's point)
            t = q.dot(dv)
            return -0.01 < t < (pb - pa).length + 0.02 and abs(q.dot(nv)) < hw_s

        def back_bib(c):
            return c.y >= front_y and (Vector((abs(c.x), 0, c.z)) - Vector((bib_x, 0, waist))).dot(vn) < 0 \
                and abs(c.x) < bib_x and c.z < zbt + 0.005
        gone = []
        for f_ in bm.faces:
            c = f_.calc_center_median()
            if arm_face(f_):
                gone.append(f_)
            elif c.z <= waist:
                continue                                    # (the trousers and the waistband, all round)
            elif c.z <= bib_top and c.y < front_y and c.x < bib_x:
                continue                                    # (the bib)
            elif back_bib(c):
                continue                                    # (the back bib, up to its point)
            elif strap(c):
                continue                                    # (a strap, up the front, over the shoulder, down the back)
            else:
                gone.append(f_)
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        cuff_pt, cuff_dir = B.shoulder, B.up_dir
        sleeve = "none"
        neck = "none"
        hem = ankle
    else:
        cut(Vector((0, 0, hem)), Vector((0, 0, -1)), lambda f: not arm_face(f))         # the level hem
    if spec.get("front_only"):
        # (a waistcoat under a coat: only its front, which the open coat shows; owner, 30 Dec 2026, its back and
        # armholes came through the coat)
        fx = spec["front_only"]
        for co_, no_ in [((fx, 0, 0), (1, 0, 0)), ((0, B.axis.y - 0.01, 0), (0, 1, 0))]:
            geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
            bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector(co_), plane_no=Vector(no_))
        zt = B.neck.z - 0.055                          # (and below the coat's collar, which it peeped over)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector((0, 0, zt)), plane_no=Vector((0, 0, 1)))
        gone = [f_ for f_ in bm.faces if f_.calc_center_median().x > fx or f_.calc_center_median().y > B.axis.y - 0.01
                or f_.calc_center_median().z > zt]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    if spec.get("region") == "overalls":
        pass
    elif sleeve == "none":                                                               # the armhole
        # (owner, 30 Dec 2026: the armholes of a bathing suit came apart from back to front): a clean cut round
        # the shoulder, the arm and the cap of the shoulder taken off by one plane, standing out from the side
        ap = B.shoulder - Vector((0.012, 0, 0))
        an = Vector((1.0, 0.0, -0.3)).normalized()           # (out, and down the hanging arm)
        arm_pit = B.shoulder.z - 0.09
        def arm_any(f):                                # (any of the arm's share: no strips left down the arm)
            aw = 0.0
            for v in f.verts:
                aw += sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l"))
            return aw / max(len(f.verts), 1)
        # (below the armpit only what is mostly the arm's: 30 Dec 2026, the side of a full bust, partly the arm's,
        # was cut out of Joy Walking's bathing suit in holes)
        cut(ap, an, lambda f: f.calc_center_median().z > arm_pit or arm_any(f) > 0.5
            or (arm_any(f) > 0.12 and f.calc_center_median().z > arm_pit - 0.03), close=3)
        cuff_pt, cuff_dir = ap, an
    else:
        if sleeve == "long":
            cuff_pt, cuff_dir = B.hand - B.arm_dir * (0.075 - spec.get("sleeve_longer", 0.0)), B.arm_dir
        elif sleeve == "three_quarter":
            cuff_pt, cuff_dir = B.elbow + B.arm_dir * 0.09, B.arm_dir
        else:                                                                            # short: mid upper arm
            cuff_pt, cuff_dir = B.shoulder + (B.elbow - B.shoulder) * 0.5, B.up_dir
        cut(cuff_pt, cuff_dir, lambda f: arm_face(f))
    # the neckline: a plane from its front height to its back height, round the neck only (a scoop stops above
    # the bust, owner 30 Dec 2026: it had bared it)
    z_f = B.neck.z - 0.045 - (0.035 if neck == "scoop" else 0.0)
    z_b = B.neck.z + 0.005 - (0.02 if neck == "scoop" else 0.0)
    if neck == "boat":
        z_f, z_b = B.neck.z - 0.03, B.neck.z - 0.01
    p0, p1 = Vector((0, B.yf, z_f)), Vector((0, B.yb, z_b))
    nrm = (p1 - p0).normalized().cross(Vector((1, 0, 0))).normalized()
    if nrm.z < 0:
        nrm = -nrm
    wide = 0.1 if neck == "boat" else (0.075 if neck == "scoop" else 0.06)
    if neck != "none":
        # (its sides cut clean too, by an upright plane, not by a distance from the neck, which left ragged corners
        # at the shoulders: owner, 30 Dec 2026, the necklines looked torn)
        xl = B.rn + wide + (0.03 if neck == "crew" else 0.0)      # (a crew's whole neck: no ragged wings left)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=p0, plane_no=nrm)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=Vector((xl, 0, 0)), plane_no=Vector((1, 0, 0)))
        gone = [f for f in bm.faces if (f.calc_center_median() - p0).dot(nrm) > 0 and f.calc_center_median().x < xl
                and not arm_face(f)]
        bmesh.ops.delete(bm, geom=gone, context="FACES")
    if neck == "v":
        v_bot = max(B.neck.z - spec.get("v_depth", 0.14), hem - 0.01)
        qa, qb = Vector((0.0, 0, v_bot)), Vector((spec.get("v_top_x", 0.05), 0, z_f + 0.01))
        t_ = (qb - qa).normalized()
        n_ = Vector((0, 1, 0)).cross(t_).normalized()
        if n_.x > 0:
            n_ = -n_
        cut(qa, n_, lambda f: f.calc_center_median().y < B.axis.y - 0.01 and f.calc_center_median().z > v_bot - 0.005)
    # (the cut edges cleaned: where a cut passed close to a body point it left slivers a millimetre or two wide,
    # which rolled into ragged, torn-looking edges and loose specks; their points merged along the edge)
    bnd = [v for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
    bmesh.ops.remove_doubles(bm, verts=bnd, dist=0.004)
    bmesh.ops.dissolve_degenerate(bm, dist=0.0015, edges=bm.edges[:])
    # (only the one piece: the cuts left specks of cloth cut loose from it, which showed as marks on the skin;
    # owner, 30 Dec 2026)
    bm.faces.ensure_lookup_table()
    seen, comps = set(), []
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, comp = [f0], []
        seen.add(f0.index)
        while stack:
            fc = stack.pop()
            comp.append(fc)
            for e in fc.edges:
                for f2 in e.link_faces:
                    if f2.index not in seen:
                        seen.add(f2.index)
                        stack.append(f2)
        comps.append(comp)
    if len(comps) > 1:
        comps.sort(key=len, reverse=True)
        bmesh.ops.delete(bm, geom=[fc for c_ in comps[1:] for fc in c_], context="FACES")
    lone = [v for v in bm.verts if not v.link_faces]
    if lone:
        bmesh.ops.delete(bm, geom=lone, context="VERTS")
    # (and any small hole the cuts left inside it closed: 30 Dec 2026, Joy Walking's bathing suit had two by the
    # armholes, which rolled their edges and showed as fragments)
    # (only true holes: small loops away from the cuffs, the hem and the neckline, which are openings)
    bnd_e = [e for e in bm.edges if e.is_boundary]
    seen_e, small = set(), []
    for e0 in bnd_e:
        if e0.index in seen_e:
            continue
        comp, stack = [], [e0]
        while stack:
            e = stack.pop()
            if e.index in seen_e:
                continue
            seen_e.add(e.index)
            comp.append(e)
            for v in e.verts:
                for e2 in v.link_edges:
                    if e2.is_boundary and e2.index not in seen_e:
                        stack.append(e2)
        vs = {v for e in comp for v in e.verts}
        per = sum(e.calc_length() for e in comp)
        zs_ = [v.co.z for v in vs]
        armish = any(sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l")) > 0.5
                     for v in vs)
        on_mid = any(abs(v.co.x) < 2e-4 for v in vs)
        if os.environ.get("HOLEDBG"):
            print("loop", len(comp), round(per, 3), armish, on_mid, round(min(zs_), 3), round(max(zs_), 3))
        if (per < 0.2 and not armish or per < 0.1) and not on_mid and min(zs_) > hem + 0.03 and max(zs_) < B.neck.z - 0.06:
            small.extend(comp)
    if small:
        bmesh.ops.holes_fill(bm, edges=small, sides=40)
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
    LUV = [[(lp[uvl].uv[0], 1.0 - lp[uvl].uv[1]) for lp in f.loops] for f in bm.faces]     # (each corner's own)
    armw = {v.index: sum(w for gi, w in v[dl].items() if names[gi] in ("upperarm_l", "lowerarm_l", "hand_l")) for v in bm.verts}
    for i in range(len(P)):
        # (a backstop 2 mm past the gap kept, for the places the idle moves the body against it: the seat, the
        # shoulder blades)
        P[i] = B.clear(P[i], max(0.004, gap * 0.8) + 0.002, armw.get(i, 0.0) > 0.5)
        if fo and abs(P[i].x) > fo - 0.025:              # (a waistcoat's hidden side edge tucked in towards the body)
            bl_, bn_, _, _ = B.bvh.find_nearest(P[i])
            if bl_ is not None:
                t_ = min(1.0, (abs(P[i].x) - (fo - 0.025)) / 0.025)
                hh = (P[i] - bl_).dot(bn_)
                want = hh - 0.005 * t_
                P[i] = P[i] - bn_ * (hh - max(want, 0.0055))
        if under:                                        # (over the garments beneath, by its own layer's gap)
            ai = 1 if armw.get(i, 0.0) > 0.5 else 0
            P[i] = B.clear_over(P[i], spec.get("over_gap", 0.004), under, arm=ai)
            # (and where the sleeve meets the body, over the other part too where it's right beneath: in the fold
            # at the front of the armpit the coat had sat inside the shirt's sleeve top)
            P[i] = B.clear_over(P[i], spec.get("over_gap", 0.004), under, arm=1 - ai, reach=float(os.environ.get("REACH2", "0.02")))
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
    hood_pts, hood_w = set(), {}
    if spec.get("hood"):
        hood_pts, hood_w = add_hood(B, P, F, UV, spec["hood"], gap, own_w)
    # the loose edges rounded: hem, cuffs or armholes, neckline (or the hood's opening)
    tree = BVHTree.FromPolygons(P, F)

    hc_ = head_shape(B)[0] if hood_pts else None

    def nrm_of(v):
        loc, no, _, _ = tree.find_nearest(P[v])
        no = no if no is not None else Vector((0, 0, 1))
        if hc_ is not None and v in hood_pts and P[v].z > B.neck.z:
            # (a hood's, out from the head's middle: out from the body's nearest, which by the ear leaps from one
            # side of it to the other, its rim had rolled in and out there, crumpled; owner, 2 Jan 2027, Hugh's,
            # "extra wrinkling at the ears")
            if no.dot(P[v] - hc_) < 0:
                no = -no
            return no
        bl, _, _, _ = B.bvh.find_nearest(P[v])
        if bl is not None and no.dot(P[v] - bl) < 0:
            no = -no
        return no

    fo = spec.get("front_only")

    def depth_of(v):
        if fo and (abs(P[v].x - fo) < 0.004 or P[v].y > B.axis.y - 0.014 or P[v].z > B.neck.z - 0.059):
            return 0.0004                       # (its cut edges hidden under the coat: barely rolled, so not seen)
        if v in hood_pts:                       # (a hood's opening rolled about 9 mm across: owner, 30 Dec 2026),
            return float(os.environ.get("HOOD_RIM", "-0.009"))   # (rolled outwards, as a turned-back edge: inwards it met the jaw)
        bl, _, _, d = B.bvh.find_nearest(P[v])
        h = (P[v] - bl).length if bl is not None else 0.01
        dep = max(0.0015, min(0.0035, h - max(0.0045, gap * 0.5 + 0.0025)))   # (never under the half gap kept)
        for nm in under:                        # (nor into the garment beneath: owner, 30 Dec 2026, a coat's
            L = B.layer(nm)                     # rolled front edge let the waistcoat show through)
            if L is None:
                continue
            lo, _, _, dd = L["bvh"].find_nearest(P[v])
            if lo is not None and dd < 0.015:
                return 0.0006                   # (over another garment: barely rolled, so it never dips into it)
            if lo is not None and dd < 0.03:
                dep = min(dep, max(0.0004, dd - 0.002))
        return dep
    def cut_edge(v):                            # (a waistcoat's edges hidden under the coat: not rolled at all)
        return fo and (abs(P[v].x - fo) < 0.004 or P[v].y > B.axis.y - 0.014 or P[v].z > B.neck.z - 0.059)
    loops = boundary_loops(P, F, skip=lambda e: (abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)
                           or (cut_edge(e[0]) and cut_edge(e[1])))
    copy_of = curl_edges(P, F, UV, loops, nrm_of, depth_of)
    edge_pts = {v for lp in loops for v in lp}
    WW = []
    for i in range(len(P)):
        src = copy_of.get(i, i)
        if src in hood_pts:                     # (a hood moves with the head when up, the back when down)
            WW.append(hood_w[src])
        else:
            w_ = own_w.get(src) or B.surf_w(P[src])
            if under:
                w_ = B.follow_w(P[src], w_, under, arm=1 if armw.get(src, 0.0) > 0.5 else 0)
            WW.append(w_)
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
    # (its edges as it lies on the body, for embroidery placed by the body: once finished it's carried back to
    # rest, arms out, and the cuffs' flowers had missed the sleeves; 30 Dec 2026 at 20:54)
    P_posed = [p.copy() for p in P]
    F_posed = [list(f_) for f_ in F]
    P2, tris = finish(B, name, P, F, UV, WW, curl_set, None, gap, rib=RIB, hides="top", under=under, edge=set(copy_of),
                      lining=True, embroidery=("garment_%s_emb" % name) if (spec.get("edge_flowers") or spec.get("front_buttons")) else None,
                      face_uv=LUV if spec.get("edge_flowers") else None)
    # the map: R and B where it covers the body (both halves: the other half's faces mirrored in 3D, found by
    # their own texture places), G its plain cloth
    if True:
        from PIL import Image
        cov2 = np.maximum(cov, mirror_texture(B, bm, of))
        img = np.stack([cov2, np.full_like(cov2, 0.64), cov2, np.ones_like(cov2)], -1)
        if spec.get("pockets"):
            img = draw_pockets(B, img, spec["pockets"])
        Image.fromarray((img * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_%s_%s.png" % (name, key)))
        if spec.get("front_buttons"):                     # (a coat's gold front edge and knot buttons)
            draw_coat_front(B, os.path.join(OUT, "garment_%s_emb_%s.png" % (name, key)),
                            B.neck.z - spec.get("v_depth", 0.21), hem)
        if spec.get("edge_flowers"):                      # (embroidered round its neckline and cuffs)
            draw_edge_flowers(B, P_posed, F_posed, os.path.join(OUT, "garment_%s_emb_%s.png" % (name, key)), vee=spec.get("vee", 0.0), sides=spec.get("side_flowers", False))
    bm.free()
    return B


def head_shape(B):
    """The head's middle and half-sizes, from its own points."""
    hp = np.array([tuple(B.posed[i]) for i in range(len(B.posed)) if B.bw[i].get("head", B.bw[i].get("Head", 0.0)) > 0.5])
    lo, hi = hp.min(0), hp.max(0)
    return Vector(tuple((lo + hi) / 2)), Vector(tuple((hi - lo) / 2))


def _smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def add_hood(B, P, F, UV, state, top_gap, own_w):
    """A hood sewn on at the neckline (owner, 26, 29 and 30 Dec 2026), both states built from the same shape.
    Up: the cloth rises smoothly out of the neckline (sewn on at the angle the neckline runs, low in front and high
    at the back), falls out towards the shoulders below the ears, then closes round the back and top of the head
    about 3 cm off it, over the hair; its two front edges meet in a V on the centre line where the collarbones meet,
    and open wide round the face. Its rim is rolled about 9 mm across. Down: the same hood turned back at its seam
    and lying down the upper back, to about the bra line. Returns its points and their bone weights."""
    hc, hr = head_shape(B)
    loops = boundary_loops(P, F, skip=lambda e: abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)
    neck_l = None
    best = -1e9
    for lp in loops:
        if len(lp) < 6:
            continue
        mz = sum(P[v].z for v in lp) / len(lp)
        if mz > best:
            best, neck_l = mz, lp
    if neck_l is None:
        return set(), {}
    if P[neck_l[0]].y > P[neck_l[-1]].y:                             # (from the front round to the back)
        neck_l = neck_l[::-1]
    ax_y = B.axis.y
    hcy = hc.y + 0.008
    rx, ry, rz = hr.x + 0.03, hr.y + 0.032, hr.z + 0.03
    NR = 16
    v_e = 0.32                                                      # (the ring at the height of the ears)
    phi_e = -0.3

    # (wide of the cheeks, as it had touched them, but in front of the ears: up, a hood hides the ears; at 1.8 its
    # edge had run behind them; owner, 30 Dec 2026 at 20:54)
    OPEN = float(os.environ.get("HOOD_OPEN", "1.3"))

    # (its upper edge across the brow at the forehead's hairline, the opening closing there in a rounded curve, not
    # left open to the crown: owner, 31 Dec 2026 at 17:52, Hugh's, "the upper edge of the hood aligns with the
    # forehead hairline"; the hairline about 0.55 of the head's half-height above its middle)
    ph_h = math.asin(max(-0.9, min(0.95, (0.55 * hr.z - 0.005) / rz)))
    v_h = v_e + (1 - v_e) * (ph_h - phi_e) / (math.pi / 2 - phi_e)

    def opening(v):                                                 # the face's opening, as an angle from the front
        if v < v_e:
            return OPEN * _smooth(v / v_e) ** 0.8
        s_ = min(1.0, (v - v_e) / max(v_h - v_e, 1e-6))
        return OPEN * max(0.0, 1.0 - s_ * s_) ** 0.55

    def ell(th, ph):
        # (roomier behind, low down, where the head tips back against it: owner's check, 30 Dec 2026)
        back = 0.022 * max(0.0, math.sin(th - math.pi / 2)) * max(0.0, math.cos(ph)) ** 2 * (1.0 - max(0.0, math.sin(ph)))
        # (roomier over the ears, which stand out from the head: closed over them, they had pushed through)
        # (broad and gentle, rising over them, not a bump at the face's edge: there its rim had creased over them;
        # owner, 2 Jan 2027, Hugh's, "extra wrinkling at the ears")
        ear = 0.04 * math.sin(th) ** 4 * math.exp(-((ph - phi_e) / 0.85) ** 2)
        return Vector(((rx + ear) * math.cos(ph) * math.sin(th), hcy - ry * math.cos(ph) * math.cos(th) + back,
                       hc.z + 0.005 + rz * math.sin(ph)))
    ths = [max(0.0, min(math.pi, math.atan2(P[v].x, -(P[v].y - ax_y)))) for v in neck_l]
    rows = [list(neck_l)]
    new, vv = set(), {}
    for r in range(1, NR + 1):
        v = r / NR
        o = opening(v)
        row = []
        for j, sv in enumerate(neck_l):
            th = o + (math.pi - o) * (ths[j] / math.pi)
            if v >= v_e:
                ph = phi_e + (math.pi / 2 - phi_e) * (v - v_e) / (1 - v_e)
                q = ell(th, ph)
            else:
                t = v / v_e
                sm = _smooth(t)
                q = P[sv].lerp(ell(th, phi_e), sm)
                # (falling out towards the shoulders between the seam and the ears: a cowl, not a tube)
                d = Vector((q.x, q.y - ax_y, 0.0))
                if d.length > 1e-6:                    # (to the sides, not behind: there it comes back in to the seam)
                    # (little of it in front, where it had stood out in a dark shelf over the collarbones: the front
                    # drawn taut from the brow down to the seam by the cloth's and the hoodie's weight; owner, 31 Dec
                    # 2026 at 17:52)
                    # (and drawn in under the ears toward the neck, a streamlined line from the head down to the
                    # seam, not falling straight from the ears' width: owner, 1 Jan 2027, Hugh's, "the fabric in the
                    # front of the hood seems to bulge around [his] upper neck. I want a more streamlined shape";
                    # kept off the jaw below by its own clearance)
                    q = q - d.normalized() * (float(os.environ.get("HOOD_TAPER", "0.03")) *
                                              math.sin(math.pi * t) ** 1.2 * math.sin(th) ** 2)
                # (at the back it hangs down past the seam onto the upper back, towards the bra line, and comes
                # up again to the head: owner, 30 Dec 2026, it had tucked in at the nape)
                # (and back in toward the top of the back as it comes down to the seam, as a pattern's hood piece
                # does, its extra cloth never part of the piece sewn on: in profile it had gone on outward in a
                # shelf; owner, 31 Dec 2026, with the crop-hoodie pattern)
                if state == "up":
                    sag = 0.09 * _smooth((th - 1.9) / 1.0)
                    q = q - Vector((0, 0, sag * math.sin(math.pi * t)))
                    q = q + Vector((0, 0.18 * sag * math.sin(math.pi * t) * (1.0 - t), 0))
            if r == NR or (j == len(neck_l) - 1):
                q.x = 0.0
            # (its two front edges closed on the centre line until the opening is wide enough to be one: just
            # below the V they had stood apart, a slit of skin down Hugh Mane's chest; 30 Dec 2026)
            # (the V's point at the neckline's front, between the collarbones: owner, 31 Dec 2026; it had closed
            # up to the chin)
            if j == 0 and v < v_e:
                q.x *= _smooth((o / OPEN - 0.2) / 0.2)    # (closed a little above the seam, at the neckline's V)
            row.append(len(P))
            P.append(q)
            UV.append(UV[sv])
            new.add(len(P) - 1)
            vv[len(P) - 1] = v
        rows.append(row)
    f_start = len(F)
    for r0, r1 in zip(rows, rows[1:]):
        for j in range(len(neck_l) - 1):
            F.append([r0[j], r0[j + 1], r1[j + 1], r1[j]])
    W = {}
    front_pts = {r_[j] for r_ in rows[1:] for j in range(len(neck_l)) if ths[j] < 1.2}
    head_co = [tuple(B.posed[k]) for k in range(len(B.posed)) if B.bw[k].get("head", B.bw[k].get("Head", 0.0)) > 0.5]
    head_kd = KDTree(len(head_co))
    for k, p_ in enumerate(head_co):
        head_kd.insert(p_, k)
    head_kd.balance()
    col_i = {r_[j]: j for r_ in rows[1:] for j in range(len(neck_l))}
    hair = [n for n in ("hair_pixie", "hair_curly_short") if B.layer(n) is not None]
    if state == "down":
        # down (owner, 30 Dec 2026: rotated back it crumpled into itself): each line of it from its seam rolls
        # out over the neckline, goes round over the shoulder towards the back, and hangs down the upper back to
        # about the bra line, its two halves side by side, the face's edges outermost, lying on the back
        HW = 0.125
        rr_ = B.rn + 0.05

        def ring(th, z):
            return Vector((math.sin(th) * rr_, ax_y - math.cos(th) * rr_, z))

        def on_back(x, z, lie):
            hit = B.bvh.ray_cast(Vector((x, B.yb + 0.4, z)), Vector((0, -1, 0)))
            y = hit[0].y if hit[0] is not None else B.yb
            return Vector((x, y + lie, z))
        cols = [list(c_) for c_ in zip(*rows)]              # each line from the seam outwards
        for j, col in enumerate(cols):
            c = ths[j] / math.pi
            sv = col[0]
            lie = top_gap + 0.012 + 0.009 * (1.0 - c)
            ctrl = [P[sv].copy(), ring(ths[j], P[sv].z + 0.03 * _smooth(c / 0.2))]
            if c < 0.75:                                    # (round over the shoulder first)
                ctrl.append(ring(ths[j] + (math.pi - ths[j]) * 0.55, B.neck.z - 0.005))
            ctrl.append(on_back((1.0 - c) * HW, B.neck.z - 0.07, lie))
            ctrl.append(on_back((1.0 - c) * HW * 0.85, B.neck.z - 0.26, lie))
            # along the line by length, its rows spaced evenly
            seg = [(ctrl[k + 1] - ctrl[k]).length for k in range(len(ctrl) - 1)]
            tot = sum(seg)
            for r, i in enumerate(col[1:], start=1):
                tl = tot * r / NR
                k = 0
                while k < len(seg) - 1 and tl > seg[k]:
                    tl -= seg[k]
                    k += 1
                q = ctrl[k].lerp(ctrl[k + 1], min(1.0, tl / max(seg[k], 1e-6)))
                q = B.clear(q, lie)
                if abs(P[i].x) < 2e-4 or j == len(cols) - 1:
                    q.x = 0.0
                P[i] = q
                lo_ = _smooth((B.neck.z - q.z) / 0.25)
                W_ = G.blend([{"spine_03": 1.0}, {"spine_02": 1.0}], [1.0 - lo_, lo_])
                hi_ = _smooth((q.z - (B.neck.z - 0.02)) / 0.04)
                W[i] = G.blend([W_, {"neck_01": 1.0}], [1.0 - hi_, hi_]) if hi_ > 0 else W_
    else:
        def low_gap(v, th_i):
            # (how far off the body below the ears; in front it comes down into the seam, curving in to the shirt
            # as the hood's cloth slouches just above it, not standing out in a step from it at the seam: owner,
            # 2 Jan 2027, Hugh's, "make the seam in the front where hoodie and torso meet [a] smoother gradient")
            fr = 1.0 - _smooth((th_i - 1.3) / 0.5)              # (in front and at the sides; not behind)
            ramp = 1.0 - fr * (1.0 - (0.35 + 0.65 * _smooth(v / 0.25)))
            return (top_gap + (0.018 + 0.004 * _smooth((th_i - 0.4) / 0.4) * (1.0 - _smooth((th_i - 1.7) / 0.4))
                               * _smooth(v / 0.12)) * ramp
                    + 0.03 * _smooth((th_i - 1.9) / 0.8) + 0.008 * (1.0 - _smooth(v / 0.15)) * (1.0 - fr))
        for i in new:
            v = vv[i]
            th_i = ths[col_i[i]]
            q = B.clear(P[i], 0.022 if v > v_e else low_gap(v, th_i))
            if hair:
                q = B.clear_over(q, 0.008, hair, reach=0.06)
            if abs(P[i].x) < 2e-4:
                q.x = 0.0
            P[i] = q
            # (wholly the head's by the height of the ears: owner, 30 Dec 2026, the ears came through as it turned)
            s_ = _smooth((v - 0.05) / (v_e - 0.12))
            if ths[col_i[i]] > 1.8:                                  # (behind the neck, with the back longer)
                s_ = _smooth((v - 0.14) / (v_e - 0.1))
            # (round the face, as the head: the jaw turns with it, so the opening's edges go with the head)
            if i in front_pts:
                s_ = max(s_, _smooth((v - 0.14) / 0.12))
            if s_ < 0.95:
                # (moving partly with the neck: kept off the jaw and face, which turn and nod with the head; at 3 cm
                # it had bulged out round the upper neck: owner, 1 Jan 2027, Hugh's, "I want a more streamlined
                # shape")
                JAW = float(os.environ.get("HOOD_JAW", "0.018"))
                _, kh, dh = head_kd.find(q)
                if dh is not None and dh < JAW:
                    hp_ = Vector(head_co[kh])
                    dv_ = q - hp_
                    if dv_.length > 1e-6:
                        q = hp_ + dv_.normalized() * JAW
                        P[i] = q
            w_ = G.blend([{"neck_01": 1.0}, {B.head_bone: 1.0}], [1.0 - s_, s_])
            lo_ = _smooth((B.neck.z - 0.01 - q.z) / 0.06)        # (where it hangs on the back: the back's)
            W[i] = G.blend([w_, {"spine_03": 1.0}], [1.0 - lo_, lo_]) if lo_ > 0 else w_
        # (its lower part smoothed, along and up, then held off again: held off point by point, where drawn in
        # toward the neck, it had stood out in steps at the sides; 1 Jan 2027)
        r_e = int(v_e * NR) + 1
        nj = len(neck_l)
        for _ in range(4):
            upd = {}
            for r in range(1, r_e):
                for j in range(nj):
                    i = rows[r][j]
                    nb = [rows[r - 1][j], rows[r + 1][j]] + ([rows[r][j - 1]] if j > 0 else []) + ([rows[r][j + 1]] if j < nj - 1 else [])
                    upd[i] = P[i] * 0.5 + sum((P[k] for k in nb), Vector((0, 0, 0))) * (0.5 / len(nb))
            for i, q in upd.items():
                if abs(P[i].x) < 2e-4:
                    q.x = 0.0
                P[i] = q
        for r in range(1, r_e):
            for j in range(nj):
                i = rows[r][j]
                th_i = ths[j]
                v = vv[i]
                q = B.clear(P[i], low_gap(v, th_i))
                # (and in front, eased down onto the shirt as it nears the seam, so it leaves the chest gradually,
                # curving in to the seam as cloth slouching into it: it had stood 2.6 cm off 3 cm above the seam, a
                # crease where the two met; owner, 2 Jan 2027, Hugh's)
                fr = 1.0 - _smooth((th_i - 0.7) / 0.5)          # (the front only: by the shoulders, where the
                if fr > 0:                                       # nearest of the body leaps, it had crumpled)
                    bl, _, _, _ = B.bvh.find_nearest(q)
                    if bl is not None:
                        dv_ = q - bl
                        d_ = dv_.length
                        k_ = 1.0 - fr * (1.0 - (0.4 + 0.6 * _smooth(v / 0.35)))
                        if d_ > 1e-6:
                            q = bl + dv_ * (max(k_ * d_, top_gap + 0.006) / d_)
                if abs(P[i].x) < 2e-4:
                    q.x = 0.0
                P[i] = q
        # (smoothed again, so the front eased down onto the shirt runs on into the sides with no fold between:
        # dark slivers had stood where they met; then only held off where it's come too close)
        for _ in range(2):
            upd = {}
            for r in range(1, r_e):
                for j in range(nj):
                    i = rows[r][j]
                    nb = [rows[r - 1][j], rows[r + 1][j]] + ([rows[r][j - 1]] if j > 0 else []) + ([rows[r][j + 1]] if j < nj - 1 else [])
                    upd[i] = P[i] * 0.5 + sum((P[k] for k in nb), Vector((0, 0, 0))) * (0.5 / len(nb))
            for i, q in upd.items():
                if abs(P[i].x) < 2e-4:
                    q.x = 0.0
                P[i] = q
        for r in range(1, r_e):
            for j in range(nj):
                i = rows[r][j]
                q = B.clear(P[i], top_gap + 0.006)
                if hair:
                    q = B.clear_over(q, 0.008, hair, reach=0.06)
                if abs(P[i].x) < 2e-4:
                    q.x = 0.0
                P[i] = q
        # (above the ears too, smoothed round and up, the face's edge left where it is, then held off the head and
        # hair again: held off point by point it had creased over the ears; owner, 2 Jan 2027, Hugh's, "extra
        # wrinkling at the ears")
        # (smoothed and held off in turn, four times, so it settles smooth and clear of them: pushed off the spiky
        # hair and the ears point by point, neighbours had gone different ways and folded)
        # (held off by an amount that changes smoothly about the ears' height, not a step: held 1 cm off below and
        # 2.2 cm above, it had folded there, the wrinkling at the ears)
        def g_off(v):
            return top_gap + 0.006 + (0.022 - top_gap - 0.006) * _smooth((v - (v_e - 0.16)) / 0.3)
        for _ in range(int(os.environ.get("HOOD_CYC", "5"))):
            upd = {}
            for r in range(1, NR):
                for j in range(0, nj):
                    i = rows[r][j]
                    # (the face's edge along itself only, so it stays the edge)
                    nb = [rows[r - 1][j], rows[r + 1][j]] + (([rows[r][j - 1]] + ([rows[r][j + 1]] if j < nj - 1 else []))
                                                             if j > 0 else [])
                    upd[i] = P[i] * 0.4 + sum((P[k] for k in nb), Vector((0, 0, 0))) * (0.6 / len(nb))
            for i, q in upd.items():
                if abs(P[i].x) < 2e-4:
                    q.x = 0.0
                P[i] = q
            # (each point's push off the head and hair, smoothed over its neighbours before it's made: made point
            # by point, beside the ear, where the nearest of the head may be the ear's back, neighbours were pushed
            # different ways)
            push = {}
            for r in range(1, NR + 1):
                for j in range(nj):
                    i = rows[r][j]
                    q = B.clear(P[i], g_off(vv[i]))
                    if hair:
                        q = B.clear_over(q, 0.008, hair, reach=0.06)
                    push[i] = q - P[i]
            for _ in range(2):
                sp = {}
                for r in range(1, NR + 1):
                    for j in range(nj):
                        i = rows[r][j]
                        nb = [rows[r - 1][j]] + ([rows[r + 1][j]] if r < NR else []) + ([rows[r][j - 1]] if j > 0 else []) \
                            + ([rows[r][j + 1]] if j < nj - 1 else [])
                        nb = [k for k in nb if k in push]
                        avg = sum((push[k] for k in nb), Vector((0, 0, 0))) / max(len(nb), 1)
                        sp[i] = push[i] * 0.4 + avg * 0.6
                        if sp[i].length < push[i].length * 0.5:        # (never less than half its own)
                            sp[i] = sp[i] + push[i] * 0.5 - sp[i].project(push[i]) if push[i].length > 1e-9 else sp[i]
                push = sp
            for i, d_ in push.items():
                q = P[i] + d_
                if abs(P[i].x) < 2e-4:
                    q.x = 0.0
                P[i] = q
        for r in range(1, NR + 1):                          # (and never left inside: a last, small holding off)
            for j in range(nj):
                i = rows[r][j]
                q = B.clear(P[i], top_gap + 0.004)
                if abs(P[i].x) < 2e-4:
                    q.x = 0.0
                P[i] = q
    if os.environ.get("HOODDBG") and state == "up":
        lap = []
        for r in range(1, NR):
            for j in range(1, len(neck_l) - 1):
                i = rows[r][j]
                avg = (P[rows[r - 1][j]] + P[rows[r + 1][j]] + P[rows[r][j - 1]] + P[rows[r][j + 1]]) / 4
                lap.append(((P[i] - avg).length, r, j, round(ths[j], 2)))
        lap.sort(reverse=True)
        print("HOOD rough", [(round(a, 4), r, j, t) for a, r, j, t in lap[:14]])
    if os.environ.get("HOODDBG"):
        for jj in range(0, len(neck_l), max(1, len(neck_l) // 6)):
            out_ = []
            for r in range(0, NR // 2):
                i = rows[r][jj]
                bl, bn, _, _ = B.bvh.find_nearest(P[i])
                out_.append("%.3f/%.3f" % ((P[i] - bl).length, P[i].z))
            print("HOOD th", round(ths[jj], 2), " ".join(out_))
    # each face facing out, away from the body, as it finally lies (turned back over the shoulders, the hood's
    # faces had turned inside out and showed through)
    for k in range(f_start, len(F)):
        qd = F[k]
        nn = (P[qd[1]] - P[qd[0]]).cross(P[qd[3]] - P[qd[0]])
        cc = (P[qd[0]] + P[qd[2]]) / 2
        bl, _, _, _ = B.bvh.find_nearest(cc)
        ref = (cc - bl) if bl is not None else Vector((cc.x, cc.y - ax_y, 0))
        if state == "up":
            ref = cc - Vector((hc.x, hcy, hc.z)) if cc.z > B.neck.z else ref
        if nn.dot(ref) < 0:
            F[k] = list(reversed(qd))
    return new, W


def raster_pos(B, res=1024):
    """Where on the body (as posed) each texel of its texture lies: x, y, z maps (nan where no face is), so drawn
    details can be placed by where they are on the figure, not by the texture's layout."""
    if getattr(B, "_posmap", None) is not None:
        return B._posmap
    me = B.me
    out = np.full((res, res, 3), np.nan, np.float32)
    uvd = me.uv_layers[0].data
    for pl in me.polygons:
        li = list(pl.loop_indices)
        vs = list(pl.vertices)
        uv = np.array([(uvd[l].uv[0], 1.0 - uvd[l].uv[1]) for l in li]) * (res - 1)
        ps = np.array([tuple(B.posed[v]) for v in vs])
        for k in range(1, len(uv) - 1):
            tri = np.array([uv[0], uv[k], uv[k + 1]])
            pt = np.array([ps[0], ps[k], ps[k + 1]])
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
            l3 = 1 - l1 - l2
            ins = (l1 >= -0.01) & (l2 >= -0.01) & (l3 >= -0.01)
            yy, xx = gy[ins], gx[ins]
            ok = (yy >= 0) & (yy < res) & (xx >= 0) & (xx < res)
            w = np.stack([l1[ins], l2[ins], l3[ins]], -1)[ok]
            out[yy[ok], xx[ok]] = w @ pt
    B._posmap = out
    return out


def draw_pockets(B, img, pockets):
    """Pockets drawn into a garment's map (owner, 30 Dec 2026: the boxes stood off the cloth like blocks): flat
    patches a shade darker with a stitched edge and rounded corners, placed by where they sit on the figure. Each:
    (height from the hip joint, angle round from the front, width, height). Both sides where the angle isn't 0."""
    pm = raster_pos(B)
    x, y, z = pm[..., 0], pm[..., 1], pm[..., 2]
    valid = ~np.isnan(x)
    ang = np.arctan2(np.nan_to_num(x), -(np.nan_to_num(y) - B.axis.y))
    rad = np.hypot(np.nan_to_num(x), np.nan_to_num(y) - B.axis.y)
    g = img[..., 1]
    for (dz, a0, w, h) in pockets:
        for sgn in ((1, -1) if abs(a0) > 1e-3 else (1,)):
            s_ = (ang - sgn * a0) * rad
            t_ = np.nan_to_num(z) - (B.pelvis.z + dz)
            # a rounded rectangle's signed distance, in metres on the cloth
            qx, qy = np.abs(s_) - (w / 2 - 0.01), np.abs(t_) - (h / 2 - 0.01)
            d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - 0.01
            inside = valid & (d < 0) & (img[..., 0] > 0.5)
            g[inside] = np.minimum(g[inside], 0.54)
            stitch = inside & (d > -0.0055) & (d < -0.0035)
            g[stitch] = 0.44
    img[..., 1] = g
    return img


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


class Canvas:
    """An embroidery map measured in metres (W across, H down), stamped a mark at a time, each only where it falls."""
    def __init__(self, W, H, res=1024):
        self.W, self.H, self.res = W, H, res
        self.img = np.zeros((res, res, 4))

    def _box(self, cx, cy, r):
        s = (self.res - 1)
        x0, x1 = int(max(0, (cx - r) / self.W * s)), int(min(s, (cx + r) / self.W * s + 1))
        y0, y1 = int(max(0, (cy - r) / self.H * s)), int(min(s, (cy + r) / self.H * s + 1))
        if x1 <= x0 or y1 <= y0:
            return None
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
        return y0, y1 + 1, x0, x1 + 1, xx / s * self.W - cx, yy / s * self.H - cy

    def disk(self, cx, cy, r, rgb, a=1.0, ring=None):
        b = self._box(cx, cy, r)
        if b is None:
            return
        y0, y1, x0, x1, dx, dy = b
        d = np.hypot(dx, dy)
        m = (d < r) if ring is None else ((d < r) & (d > r - ring))
        sub = self.img[y0:y1, x0:x1]
        sub[m, :3] = rgb
        sub[m, 3] = np.maximum(sub[m, 3], a)

    def save(self, path):
        from PIL import Image
        Image.fromarray((np.clip(self.img, 0, 1) * 255).astype(np.uint8), "RGBA").save(path)


def scroll_band(cv, pts, inward, buttons=True, gold=(0.86, 0.68, 0.3), seed=4):
    """Gold scrollwork along an edge, as on the owner's velvet court coat (30 Dec 2026 at 20:54): a fine line along
    the edge, a vine curling just in from it with a curl and a leaf at each turn, and gilt buttons set in it.
    pts: the edge in the map's metres, ordered; inward: the direction into the cloth at each."""
    gold = np.array(gold)
    dark = gold * 0.62
    hi = np.array([1.0, 0.95, 0.8])
    pts = np.asarray(pts, float)
    inward = np.asarray(inward, float)
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    if L[-1] < 0.02:
        return
    def at(s_):
        j = min(max(int(np.searchsorted(L, s_)) - 1, 0), len(L) - 2)
        u = (s_ - L[j]) / max(L[j + 1] - L[j], 1e-9)
        p = pts[j] + (pts[j + 1] - pts[j]) * u
        n = inward[j] + (inward[j + 1] - inward[j]) * u
        n = n / max(np.linalg.norm(n), 1e-9)
        return p, n
    for s_ in np.arange(0.0, L[-1], 0.0012):            # the line along the edge
        p, n = at(s_)
        q = p + n * 0.004
        cv.disk(q[0], q[1], 0.0017, gold)
        v = p + n * (0.022 + 0.01 * math.sin(2 * math.pi * s_ / 0.07))       # the vine
        cv.disk(v[0], v[1], 0.0024, gold)
    k = 0
    for s_ in np.arange(0.0175, L[-1] - 0.01, 0.035):     # at each turn of the vine: a curl, or a leaf
        p, n = at(s_)
        t_ = np.array([n[1], -n[0]])
        up_ = math.sin(2 * math.pi * s_ / 0.07) > 0
        c = p + n * (0.022 + (0.017 if up_ else -0.007))
        if k % 2 == 0:
            cv.disk(c[0], c[1], 0.0105, dark, ring=0.0034)
            cv.disk(c[0], c[1], 0.0096, gold, ring=0.0024)
            cv.disk(c[0], c[1], 0.0032, gold)
        else:
            for w in np.linspace(-0.011, 0.011, 13):
                q = c + t_ * w
                cv.disk(q[0], q[1], 0.0046 * math.sqrt(max(0.0, 1 - (w / 0.0115) ** 2)) + 0.0008, gold)
        k += 1
    if buttons:                                          # gilt buttons set along it
        for s_ in np.arange(0.035, L[-1] - 0.015, 0.07):
            p, n = at(s_)
            c = p + n * 0.022
            cv.disk(c[0], c[1], 0.0105, dark)
            cv.disk(c[0], c[1], 0.0092, gold)
            cv.disk(c[0], c[1], 0.0062, dark, ring=0.0012)
            cv.disk(c[0] - 0.0026, c[1] - 0.0026, 0.0022, hi)


def draw_embroidery(path, R_m, H_m, band=(0.33, 0.67), res=1024, seed=3):
    """Embroidered flowers down a skirt's sides (owner, 30 Dec 2026, from an embroidered blouse: daisies and asters
    in red, pink, blue, orange and yellow, golden centres, on curling green stems with small leaves; the owner's
    placement, along the sides). The map's u runs round from the front (0) to the back (1) over R_m metres, its v
    down from the top over H_m metres; RGBA, A where it's stitched."""
    from PIL import Image
    rng = np.random.default_rng(seed)
    W_m = math.pi * R_m
    yy, xx = np.mgrid[0:res, 0:res] / (res - 1.0)
    X, Y = xx * W_m, yy * H_m
    img = np.zeros((res, res, 4))
    def put(mask, rgb, a=1.0):
        img[mask, :3] = rgb
        img[mask, 3] = a
    green, leaf = np.array([0.33, 0.45, 0.25]), np.array([0.42, 0.56, 0.3])
    cols = [np.array(c) for c in ([0.88, 0.25, 0.2], [0.94, 0.56, 0.68], [0.36, 0.52, 0.85], [0.95, 0.6, 0.18],
                                  [0.95, 0.79, 0.3])]
    cx0 = (band[0] + band[1]) / 2 * W_m
    hw = (band[1] - band[0]) / 2 * W_m
    # the stem: a curling line down the side, the flowers on short stems off it
    ys = np.linspace(0.02, H_m - 0.04, 400)
    xs = cx0 + 0.25 * hw * np.sin(ys / 0.09)
    for yv, xv in zip(ys[::2], xs[::2]):
        put((X - xv) ** 2 + (Y - yv) ** 2 < 0.0022 ** 2, green)
    flowers = []
    yv = 0.04
    k = 0
    while yv < H_m - 0.05:
        side = 1 if k % 2 else -1
        xv = cx0 + 0.25 * hw * math.sin(yv / 0.09) + side * rng.uniform(0.35, 0.75) * hw
        r = rng.uniform(0.02, 0.032)
        flowers.append((xv, yv, r, cols[k % len(cols)], k))
        # its short stem and a leaf
        for t in np.linspace(0, 1, 30):
            sx = cx0 + 0.25 * hw * math.sin(yv / 0.09) + (xv - cx0 - 0.25 * hw * math.sin(yv / 0.09)) * t
            put((X - sx) ** 2 + (Y - (yv + 0.01 * math.sin(math.pi * t))) ** 2 < 0.0018 ** 2, green)
        lx, ly = (xv + cx0) / 2, yv + 0.012
        put(((X - lx) / 0.011) ** 2 + ((Y - ly) / 0.005) ** 2 < 1, leaf)
        yv += rng.uniform(0.03, 0.042)
        k += 1
    if os.environ.get("EMBDBG"):
        print("EMB skirt H_m", round(H_m, 3), "R_m", round(R_m, 3), "flowers", [round(f_[1], 3) for f_ in flowers])
    for (xv, yv, r, c, k) in flowers:
        dx, dy = X - xv, Y - yv
        d = np.hypot(dx, dy)
        th = np.arctan2(dy, dx)
        npet = 12 if k % 3 else 6
        petal = d < r * (0.55 + 0.45 * np.abs(np.cos(th * npet / 2)) ** 0.6)
        put(petal, c)
        put(petal & (d > r * 0.85) & (np.abs(np.sin(th * npet / 2)) < 0.25), c * 0.75)   # (stitched lines)
        ctr = [0.95, 0.75, 0.2] if k % 4 else [0.85, 0.3, 0.2]
        put(d < r * 0.3, np.array(ctr))
        put((d < r * 0.3) & (d > r * 0.22), np.array(ctr) * 0.8)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA").save(path)


def draw_coat_front(B, path, z_top, z_bot, res=1024):
    """A coat's front below its collar (owner, 31 Dec 2026, Wren): the gold border carried on down its front edge,
    from the base of the breastbone to its hem, and three pairs of gold knot buttons about 13 mm across, the first
    just below the collar's end, the last at the hips. Drawn by where each texel lies on the body."""
    from PIL import Image
    pos = raster_pos(B, res)
    img = np.zeros((res, res, 4))
    ok = ~np.isnan(pos[..., 0])
    Q = pos[ok]
    gold = np.array([0.86, 0.68, 0.3])
    dark = gold * 0.6
    hi = np.array([1.0, 0.95, 0.8])
    front = Q[:, 1] < B.axis.y
    sub = img[ok]
    m = front & (np.abs(Q[:, 0]) < 0.011) & (Q[:, 2] < z_top + 0.004) & (Q[:, 2] > z_bot)
    sub[m, :3] = gold
    sub[m, 3] = 1.0
    m = front & (np.abs(np.abs(Q[:, 0]) - 0.0135) < 0.0011) & (Q[:, 2] < z_top) & (Q[:, 2] > z_bot)
    sub[m, :3] = gold * 0.85
    sub[m, 3] = 1.0
    z_last = B.pelvis.z + 0.02
    for i in range(3):
        bz = (z_top - 0.03) + (z_last - (z_top - 0.03)) * i / 2
        for bx in (0.045, -0.045):
            dx, dz = Q[:, 0] - bx, Q[:, 2] - bz
            r = np.hypot(dx, dz)
            th = np.arctan2(dz, dx)
            disk = front & (r < 0.0066)
            sub[disk, :3] = gold
            sub[disk, 3] = 1.0
            # (a knot: a cord wound round, its turns showing as darker lines crossing it)
            knot = disk & ((np.abs(np.sin(th * 2.0 + r * 900)) < 0.28) | (np.abs(r - 0.0058) < 0.0008))
            sub[knot, :3] = dark
            h_ = disk & (np.hypot(dx + 0.002, dz - 0.002) < 0.0015)
            sub[h_, :3] = hi
    img[ok] = sub
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA").save(path)


def draw_edge_flowers(B, P, F, path, res=1024, seed=5, vee=0.0, sides=False):
    """Embroidery round a top's neckline and cuffs (owner, 30 Dec 2026, Joyce: "some embroidery around her sleeves
    and neckline"), in the same flowers as her skirt's: a vine just in from each edge, small daisies along it.
    Drawn by where each texel lies on the body (the top's map is the body's)."""
    from PIL import Image
    from mathutils.kdtree import KDTree
    pos = raster_pos(B, res)
    rng = np.random.default_rng(seed)
    loops = boundary_loops(P, F, skip=lambda e: abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)
    img = np.zeros((res, res, 4))
    ok = ~np.isnan(pos[..., 0])
    Q = pos[ok]
    cols = [np.array(c) for c in ([0.88, 0.25, 0.2], [0.94, 0.56, 0.68], [0.36, 0.52, 0.85], [0.95, 0.6, 0.18],
                                  [0.95, 0.79, 0.3])]
    green = np.array([0.3, 0.45, 0.22])
    hem_z = min(p.z for p in P) + 0.02
    def flower(c, tg, inn, k, size=1.0):
        """One flower at c (its stem along tg, inn into the cloth); size, as large as the skirt's at about 1.6."""
        hb = B.bvh.find_nearest(c)                    # (on the body beneath: a loose sleeve stands off it)
        if hb[0] is not None:
            c = hb[0]
        dv = Q - np.array(tuple(c))
        d = np.linalg.norm(dv, axis=1)
        m = d < 0.012 * size
        if not m.any():
            return k
        bt = tg.cross(inn.normalized())
        u_ = dv[m] @ np.array(tuple(tg))
        w_ = dv[m] @ np.array(tuple(bt.normalized() if bt.length > 1e-6 else Vector((0, 0, 1))))
        r = np.hypot(u_, w_)
        th = np.arctan2(w_, u_)
        rr = (0.0085 if k % 2 else 0.0075) * size
        petal = r < rr * (0.55 + 0.45 * np.abs(np.cos(th * 4)) ** 0.6)
        col = cols[k % len(cols)]
        idx = np.nonzero(ok)
        sel = np.zeros(len(Q), bool)
        sel[np.nonzero(m)[0][petal]] = True
        ctr = np.zeros(len(Q), bool)
        ctr[np.nonzero(m)[0][r < rr * 0.3]] = True
        sub = img[ok]
        sub[sel, :3] = col
        sub[sel, 3] = 1.0
        sub[ctr, :3] = [0.95, 0.75, 0.2]
        img[ok] = sub
        k += 1
        return k
    k = 0
    neck_lp = max(loops, key=lambda lp: max(P[v].z for v in lp)) if loops else None
    for lp in loops:
        pts = [P[v] for v in lp]
        # (the neckline, and the cuffs, which lie well out from the middle: with the hands by the hips the cuffs are
        # as low as the hem, and had been taken for it and left bare; owner, 30 Dec 2026 at 20:54)
        if os.environ.get("EMBDBG"):
            print("EMB loop", len(pts), "z", round(min(p.z for p in pts), 3), round(max(p.z for p in pts), 3), "minx", round(min(abs(p.x) for p in pts), 3), "neck" if lp is neck_lp else "")
        if lp is not neck_lp and min(abs(p.x) for p in pts) < 0.1:
            continue
        arm = max(abs(p.x) for p in pts) > B.shoulder.x - 0.02
        cen = sum(pts, Vector((0, 0, 0))) / len(pts)
        # inward: down from the neckline, up the arm from the cuff
        for side in (1, -1):
            for i in range(0, len(pts), 1):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                a = Vector((a.x * side, a.y, a.z))
                b = Vector((b.x * side, b.y, b.z))
                L = (b - a).length
                for t in np.arange(0, L, 0.004):
                    c = a + (b - a) * (t / max(L, 1e-6))
                    inn = Vector((0, 0, -1)) if not arm else (Vector((cen.x * side, cen.y, cen.z)) - c)
                    if arm:                       # (up the arm: from the cuff toward the shoulder, however the arm lies)
                        inn = Vector((B.shoulder.x * np.sign(c.x), B.shoulder.y, B.shoulder.z)) - Vector((cen.x * side, cen.y, cen.z))
                    v = c + inn.normalized() * 0.009
                    hb = B.bvh.find_nearest(v)
                    if hb[0] is not None:
                        v = hb[0]
                    d = np.linalg.norm(Q - np.array(tuple(v)), axis=1)
                    m = d < 0.0016
                    sub = img[ok]
                    sub[m, :3] = green
                    sub[m, 3] = 1.0
                    img[ok] = sub
            # the flowers along it, every 2.5 cm
            acc = 0.0
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                a = Vector((a.x * side, a.y, a.z))
                b = Vector((b.x * side, b.y, b.z))
                acc += (b - a).length
                if acc < 0.025:
                    continue
                acc = 0.0
                tg = (b - a).normalized()
                inn = Vector((0, 0, -1)) if not arm else (Vector((B.shoulder.x * np.sign(a.x), B.shoulder.y, B.shoulder.z)) - Vector((cen.x * side, cen.y, cen.z)))
                c = a + inn.normalized() * 0.011
                k = flower(c, tg, inn, k)
    # (and up each side, over the hips and ribs, carrying on the skirt's flowers down its sides: owner, 31 Dec 2026)
    if sides and neck_lp is not None and not os.environ.get("NOSIDES"):
        # (laid out as the skirt's own, carrying it on up the side: its vine centred on the side and waving as the
        # skirt's does, in step with it, its flowers 3 to 4.2 cm apart up it, side to side of the vine as far round
        # as on the skirt (its band 0.17 of the way round on each side of the side); they had been bunched, petal to petal, a third as far out; owner, 1 Jan 2027, Joyce's:
        # "the upper side flowers are spaced differently than the skirt side flowers")
        hem_top = min(P[v].z for v in range(len(P))) + 0.012        # (its hem, as seen: the rolled edge's top)
        z_hi = B.shoulder.z - 0.09
        zt_sk = hem_top + 0.06                                      # (the skirt's top, up under the hem)
        hipr = []                                                   # (the hips' girth, by rays out from the middle:
        for a_h in np.linspace(0.0, math.pi, 13):                   # the hands hang level with them)
            h_ = B.bvh.ray_cast(Vector((0.0, B.axis.y, B.pelvis.z)), Vector((math.sin(a_h), -math.cos(a_h), 0.0)), 0.4)
            if h_[0] is not None:
                hipr.append(math.hypot(h_[0].x, h_[0].y - B.axis.y))
        # (the skirt's own radius where its flowers are drawn: its band's half-width is a fraction of that; it
        # stands about 4.5 cm off the hips, f_thin's 0.182 against hips of 0.137; 2 Jan 2027)
        R_sk = (float(np.mean(hipr)) if hipr else 0.15) + 0.045
        hw_a = 0.17 * math.pi                                       # (the band's half-width, round the body)
        hw_m = hw_a * R_sk
        leafc = np.array([0.42, 0.56, 0.3])

        def vine_a(z):
            return math.pi / 2 + 0.25 * hw_a * math.sin((zt_sk - z) / 0.09)

        mid_c = {}

        def mid_y(z):                                               # (the torso's own middle at that height, between
            zk = round(z, 3)                                        # its front and back: the body's axis lies well
            if zk not in mid_c:                                     # back at the ribs, and rays from it came out on
                fh = B.bvh.ray_cast(Vector((0.0, B.axis.y - 0.5, z)), Vector((0, 1, 0)), 1.0)   # the back)
                bh = B.bvh.ray_cast(Vector((0.0, B.axis.y + 0.5, z)), Vector((0, -1, 0)), 1.0)
                mid_c[zk] = (fh[0].y + bh[0].y) / 2 if fh[0] is not None and bh[0] is not None else B.axis.y
            return mid_c[zk]

        def on_side(side, a_, z):
            return B.bvh.ray_cast(Vector((0.0, mid_y(z), z)), Vector((side * math.sin(a_), -math.cos(a_), 0.0)), 0.4)

        def dab(p3, rad, col):
            d_ = np.linalg.norm(Q - p3, axis=1)
            m_ = d_ < rad
            sub = img[ok]
            sub[m_, :3] = col
            sub[m_, 3] = 1.0
            img[ok] = sub
        for side in (1, -1):
            for z in np.arange(hem_top + 0.004, z_hi, 0.0025):       # the vine
                hit = on_side(side, vine_a(z), z)
                if hit[0] is not None:
                    dab(np.array(tuple(hit[0])), 0.0022, green)
            rng_s = np.random.default_rng(seed + (3 if side > 0 else 7))
            kk = 0
            z = hem_top + 0.04
            while True:
                r = float(rng_s.uniform(0.02, 0.032))
                z = max(z, hem_top + r + 0.006)                     # (clear of the hem by its own size: none cut)
                if z + r > z_hi:
                    break
                sd = 1 if kk % 2 else -1
                av = vine_a(z)
                vh = on_side(side, av, z)
                if vh[0] is None:
                    z += float(rng_s.uniform(0.03, 0.042))
                    kk += 1
                    continue
                # (as far round the side as on the skirt, and as thinly: the band the same share of the way round,
                # and, being narrower round the ribs than the skirt is round, its flowers further apart up it by as
                # much, so there are as many to a hand's breadth of cloth; with the skirt's spacing up a narrower
                # body they had been half again as thick as on the skirt; owner, 2 Jan 2027, Joyce's, "more densely
                # populated from hip to armpit than from hip to bottom of skirt")
                rl = max(math.hypot(vh[0].x, vh[0].y - mid_y(z)), 0.05)
                a_ = av + sd * float(rng_s.uniform(0.35, 0.75)) * hw_a
                stretch = max(1.0, R_sk / rl)
                hit = on_side(side, a_, z)
                if hit[0] is None:
                    z += float(rng_s.uniform(0.03, 0.042))
                    kk += 1
                    continue
                c3 = np.array(tuple(hit[0]))
                inn_ = np.array(tuple(hit[1]))
                tg_ = np.array([0.0, 0.0, 1.0])
                bt_ = np.cross(tg_, inn_)
                bt_ /= max(np.linalg.norm(bt_), 1e-9)
                s3 = np.array(tuple(vh[0]))
                for tt in np.linspace(0, 1, 30):                   # its short stem, bowed a little, and a leaf
                    a_t = av + (a_ - av) * tt
                    ht = on_side(side, a_t, z - 0.01 * math.sin(math.pi * tt))
                    if ht[0] is not None:
                        dab(np.array(tuple(ht[0])), 0.0018, green)
                l3 = (s3 + c3) / 2 - tg_ * 0.012
                dv_ = Q - l3
                ex_, ey_ = dv_ @ bt_, dv_ @ tg_
                m_ = ((ex_ / 0.011) ** 2 + (ey_ / 0.005) ** 2 < 1) & (np.abs(dv_ @ inn_) < 0.01)
                sub = img[ok]
                sub[m_, :3] = leafc
                sub[m_, 3] = 1.0
                img[ok] = sub
                dv_ = Q - c3
                near_ = (np.abs(dv_ @ inn_) < 0.012) & (np.linalg.norm(dv_, axis=1) < r * 1.05)
                ex_, ey_ = dv_ @ bt_, dv_ @ tg_
                d = np.hypot(ex_, ey_)
                th = np.arctan2(ey_, ex_)
                npet = 12 if k % 3 else 6
                petal = near_ & (d < r * (0.55 + 0.45 * np.abs(np.cos(th * npet / 2)) ** 0.6))
                col = cols[k % len(cols)]
                ctr = np.array([0.95, 0.75, 0.2] if k % 4 else [0.85, 0.3, 0.2])
                sub = img[ok]
                sub[petal, :3] = col
                sub[petal, 3] = 1.0
                st_ = petal & (d > r * 0.85) & (np.abs(np.sin(th * npet / 2)) < 0.25)
                sub[st_, :3] = col * 0.75
                cc_ = near_ & (d < r * 0.3)
                sub[cc_, :3] = ctr
                sub[cc_, 3] = 1.0
                sub[cc_ & (d > r * 0.22), :3] = ctr * 0.8
                img[ok] = sub
                k += 1
                kk += 1
                if os.environ.get("EMBDBG"):
                    print("EMB top", side, round(z, 3), round(stretch, 2))
                z += float(rng_s.uniform(0.03, 0.042)) * stretch
            if os.environ.get("EMBDBG"):
                print("EMB side", side, "hem", round(hem_top, 3), "top", round(z_hi, 3), "flowers", kk, "R_sk", round(R_sk, 3))
    # a V of them down the front from the neckline, as on the owner's blouse (30 Dec 2026 at 20:54), on a stem
    if neck_lp is not None and vee:
        zf = min(P[v].z for v in neck_lp if abs(P[v].x) < 0.03 and P[v].y < B.axis.y)
        bottom = None
        for side in (1, -1):
            a3 = Vector((side * 0.055, 0.0, zf - 0.012))
            b3 = Vector((0.0, 0.0, zf - vee))
            for t in np.linspace(0.0, 1.0, 40):           # the stem
                p2 = a3.lerp(b3, t)
                hit = B.bvh.ray_cast(Vector((p2.x, B.yf - 0.4, p2.z)), Vector((0, 1, 0)), 1.0)
                if hit[0] is None:
                    continue
                d = np.linalg.norm(Q - np.array(tuple(hit[0])), axis=1)
                m = d < 0.0016
                sub = img[ok]
                sub[m, :3] = green
                sub[m, 3] = 1.0
                img[ok] = sub
            for t in np.linspace(0.08, 0.92, 4):          # flowers along it
                p2 = a3.lerp(b3, t)
                hit = B.bvh.ray_cast(Vector((p2.x, B.yf - 0.4, p2.z)), Vector((0, 1, 0)), 1.0)
                if hit[0] is None:
                    continue
                k = flower(hit[0], (b3 - a3).normalized(), Vector((0, -1, 0)), k)
        hit = B.bvh.ray_cast(Vector((0.0, B.yf - 0.4, zf - vee - 0.006)), Vector((0, 1, 0)), 1.0)
        if hit[0] is not None:                             # (and one at its point)
            k = flower(hit[0], Vector((1, 0, 0)), Vector((0, -1, 0)), k)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8), "RGBA").save(path)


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
    # the garments beneath, as they stand in the idle (owner, 30 Dec 2026: fitted over them, not the body alone;
    # the old "over" read them at rest and the skirts went through each other)
    under = [n for n in spec.get("under", []) if B.layer(n) is not None]
    base = np.concatenate([B.layer(n)["pts"][np.array(B.layer(n)["arm"]) == 0] for n in under]) if under else None
    sewn = B.layer(spec["sewn_to"]) if spec.get("sewn_to") else None
    if sewn is not None:                                  # (sewn on at the top's own hem: it starts where that ends)
        sp_ = sewn["pts"]
        # (tucked a little up under the hem, so no gap shows at the seam: owner, 30 Dec 2026, the trousers showed)
        # (the shirt beneath is in its own "under" list, so none of it shows at the seam: 30 Dec 2026)
        hz = sp_[np.abs(sp_[:, 0]) < 0.3][:, 2]
        band = hz[hz < hz.min() + 0.05]
        z0 = float(hz.min()) + 0.016
    angs = [a0 + (a1 - a0) * c / NC for c in range(NC + 1)]
    zs = [z0 + (z1 - z0) * r / NR for r in range(NR + 1)]
    rise = spec.get("rise", 0.0)

    # (sewn to a top's hem, its top follows that hem round, a little up under it, where the hem rides higher (a
    # closed coat's front): 30 Dec 2026, a line of shirt had shown at the seam there)
    z0c = [z0] * (NC + 1)
    if sewn is not None:
        sp2 = sewn["pts"]
        sa = np.arctan2(sp2[:, 0], -(sp2[:, 1] - cy))
        for c, a in enumerate(angs):
            selc = (np.abs(((sa - a) + math.pi) % (2 * math.pi) - math.pi) < 0.12) & (np.array(sewn["arm"]) == 0)
            if selc.any():
                z0c[c] = max(z0, float(sp2[selc][:, 2].min()) + spec.get("overlap", 0.035))

    def zcol(r, c):
        """Its height at row r of column c: the top edge rising in a curve toward the sides by rise (a wrap's
        top rising to its knot at the hip: owner, 30 Dec 2026), the hem level."""
        zt = z0c[c] + rise * math.sin(min(angs[c], math.pi / 2)) ** 1.5
        return zt + (z1 - zt) * r / NR
    R = np.zeros((NR + 1, NC + 1))
    for c, a in enumerate(angs):
        run = 0.0
        for r, z in enumerate(zs):
            z = zcol(r, c)
            br = body_r(a, z)
            og = spec.get("over_gap", 0.005)
            if base is not None:
                dd = base[:, :2] - np.array([0.0, cy])
                ang = np.arctan2(dd[:, 0], -dd[:, 1])
                sel = (np.abs(base[:, 2] - z) < 0.02) & (np.abs(((ang - a) + math.pi) % (2 * math.pi) - math.pi) < 0.15)
                if sel.any():
                    br = max(br, float(np.linalg.norm(dd[sel], axis=1).max()) - gap + og)
            t = r / NR
            if r == 0 and sewn is not None:
                dd = sewn["pts"][:, :2] - np.array([0.0, cy])
                ang = np.arctan2(dd[:, 0], -dd[:, 1])
                sel = (np.abs(sewn["pts"][:, 2] - z0c[c]) < 0.012) & (np.array(sewn["arm"]) == 0) & \
                      (np.abs(((ang - a) + math.pi) % (2 * math.pi) - math.pi) < 0.15)
                top_r = float(np.linalg.norm(dd[sel], axis=1).max()) if sel.any() else br + gap
                # (lying over the hem it's sewn to, not tucked under it: 30 Dec 2026, tucked under, a slit opened at
                # the side as the hips moved and the coat's inside and the trousers showed)
                run = max(top_r + 0.002, br + 0.003)
            elif r == 0:                                   # (the waistband snug on what it's sewn round)
                run = br + min(gap, 0.004)
            else:
                run = max(run, br + gap * min(1.0, 0.4 + t * 3))
            R[r, c] = run + flare * t ** 1.3
    # smoothed round and down (no lumps over the hips)
    for _ in range(3):
        R2 = R.copy()
        R2[:, 1:-1] = (R[:, :-2] + 2 * R[:, 1:-1] + R[:, 2:]) / 4
        R2[1:-1, :] = np.maximum(R2[1:-1, :], (R2[:-2, :] + 2 * R2[1:-1, :] + R2[2:, :]) / 4)
        R = np.maximum(R, R2)
    P, UV, F, WW = [], [], [], []
    idx = {}
    col_w = {}
    for r, z in enumerate(zs):
        for c, a in enumerate(angs):
            z = zcol(r, c)
            x, y = math.sin(a) * R[r, c], cy - math.cos(a) * R[r, c]
            if abs(math.sin(a)) < 1e-6:
                x = 0.0
            idx[(r, c)] = len(P)
            p = Vector((x, y, z))
            p = B.clear_torso(p, (gap if r > 0 else min(gap, 0.004)) * 0.8)
            if under and not (r == 0 and sewn is not None):
                p = B.clear_over(p, spec.get("over_gap", 0.005) * 0.8, under, reach=0.04)
            P.append(p)
            UV.append((0.0, 0.0))
            # (its weights by where it is round the body and how far below the waist, the same for every piece:
            # owner, 30 Dec 2026, an apron and the skirt under it moved apart and through each other when each
            # took its share of the thigh by how far down itself it was)
            # (the hips' bone, and the thighs' share by how far down, split between the legs by how far round:
            # the same smooth rule for every skirt, apron and ribbon, so pieces over each other move together)
            # (down to the crotch, the body's own weights where it lies over it, at that height and angle round, so
            # it moves as the body and the top under it do; below, the weights at the crotch and the thighs' share
            # growing with how far down, split between the legs by how far round)
            zc = B.crotch_z + 0.02
            zr = max(z, zc)
            key_ = (c, round(zr, 3))
            if key_ not in col_w:
                rw = body_r(a, zr)
                col_w[key_] = B.surf_w_torso(Vector((math.sin(a) * rw, cy - math.cos(a) * rw, zr)))
            sh = 0.6 * max(0.0, min(1.0, (zc - z) / 0.6))
            lf = 0.5 + 0.5 * max(-1.0, min(1.0, math.sin(a) * 2.5))
            w = G.blend([col_w[key_], {"thigh_l": lf, "thigh_r": 1.0 - lf}], [1.0 - sh, sh]) if sh > 0 else dict(col_w[key_])
            w = {k_: v_ for k_, v_ in w.items() if v_ > 1e-4}
            if under:                                     # (as the garment under it, where it lies close over it)
                w = B.follow_w(p, w, under)
            if spec.get("band"):                          # (a band round the waist moves with the waist alone:
                # owner, 30 Dec 2026, the obi's lower edge rippled where the thighs' share pulled it as they moved)
                w = {k_: v_ for k_, v_ in w.items() if not k_.startswith(("thigh", "calf"))} or {"pelvis": 1.0}
                sw_ = sum(w.values())
                w = {k_: v_ / sw_ for k_, v_ in w.items()}
            # near its top, sewn to a top's hem: that hem's own weights there
            if sewn is not None:
                ft = _smooth((zs[0] - z) / 0.08)
                if ft < 1.0:
                    _, kk, _ = sewn["kd"].find(p)
                    w = G.blend([sewn["W"][kk], w], [1.0 - ft, ft])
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
    if spec.get("sides_sewn"):                            # (a piece sewn on along its top: only its hem free)
        loops = [lp for lp in loops if min(P[v].z for v in lp) < z1 + 0.005]
    copy_of = curl_edges(P, F, UV, loops, nrm_of, lambda v: 0.003 + spec.get("thick", 0.0))
    for i, v in copy_of.items():
        WW.append(WW[v])
    curl_set = set(range(len(P)))
    pk = spec.get("pockets")
    if pk:                                                # (pockets drawn on it, square, laid out from the front)
        UV[:] = [front_uv(B, p) for p in P]
    if spec.get("edge_scroll") and spec.get("slit"):    # (gold scroll along the opening's two edges)
        R_m = float(np.mean(R)) + gap
        # (down from its highest point, so no part of its top lies above the map and wraps round to its foot: the
        # opening's scroll had shown in scraps at the hips; 30 Dec 2026)
        zt_ = max(p.z for p in P) + 0.002
        H_m = max(zt_ - min(p.z for p in P), 0.1)
        UV[:] = [(min(1.0, abs(math.atan2(p.x, -(p.y - cy))) / math.pi), min(1.0, max(0.0, (zt_ - p.z) / H_m))) for p in P]
        sa_, sw_, sz_ = spec["slit"][0], spec["slit"][1], B.pelvis.z + spec["slit"][2]
        ramp_ = spec["slit"][3] if len(spec["slit"]) > 3 else 0.12
        cv = Canvas(math.pi * R_m, H_m)
        ed, inw = [], []
        for y in np.linspace(0.0, H_m - 0.01, 160):
            z = zt_ - y
            if z > sz_ - 0.005:                         # (only down the opening: above it the front panel lies)
                continue
            ow = sw_ * max(0.0, min(1.0, (sz_ - z) / ramp_))
            if ow * R_m < 0.012:                        # (from where it has visibly parted: above, its start had
                continue                                # shown as loose scraps beside the front panel)
            ed.append((ow * R_m, y))
        for k_ in range(len(ed)):
            a_, b_ = ed[max(k_ - 1, 0)], ed[min(k_ + 1, len(ed) - 1)]
            t_ = np.array(b_) - np.array(a_)
            n_ = np.array([t_[1], -t_[0]])
            if n_[0] < 0:
                n_ = -n_
            inw.append(n_ / max(np.linalg.norm(n_), 1e-9))
        scroll_band(cv, ed, inw)
        cv.save(os.path.join(OUT, "garment_%s_emb_%s.png" % (name, key)))
        spec = dict(spec, embroidery=True, _drawn=True)
    emb = spec.get("embroidery")
    if emb and not spec.get("_drawn"):                    # (round from the front and down from its top)
        R_m = float(np.mean(R)) + gap
        # (from its own highest point to its lowest: measured from the line it hangs from, its top had lain above
        # the map and its flowers never reached up the skirt; 30 Dec 2026 at 20:54, Joyce's)
        zt_ = max(p.z for p in P) + 0.002
        H_m = max(zt_ - min(p.z for p in P), 0.1)
        UV[:] = [(min(1.0, abs(math.atan2(p.x, -(p.y - cy))) / math.pi), min(1.0, max(0.0, (zt_ - p.z) / H_m))) for p in P]
        draw_embroidery(os.path.join(OUT, "garment_%s_emb_%s.png" % (name, key)), R_m, H_m)
    finish(B, name, P, F, UV, WW, curl_set, None, gap, slot="outer", map_=bool(pk), hides="none",
           under=list(spec.get("under", [])) + ([spec["sewn_to"]] if spec.get("sewn_to") else []), edge=set(copy_of),
           embroidery=("garment_%s_emb" % name) if emb else None,
           slit=(spec["slit"][0], spec["slit"][1], B.pelvis.z + spec["slit"][2]) + tuple(spec["slit"][3:]) if spec.get("slit") else None)
    if pk:
        front_map(B, name, key, pk, spec.get("soot", 0))
    return B


def collar(key, spec, B=None):
    """A coat's broad collar and lapels (owner, 30 Dec 2026: "a sort of double triangle of collar from the last point
    buttoned", broad, never touching the neck): from the point where the coat's V closes, up its two front edges
    and round behind the neck, a band turned back and lying on the coat. The lapel widens from nothing at that
    point to its broadest below the shoulder, then a notch (the two triangles' meeting), then the collar round
    the back of the neck, standing off it. One sewn piece moving with the coat."""
    B = B or Body(key)
    name = spec["name"]
    C = B.layer(spec["sewn_to"])
    if C is None:
        return
    CP, tris = C["P"], C["tris"]
    loops = boundary_loops(CP, [list(t) for t in tris])
    # the coat's neckline: the loop through the top of it (the V and round the back of the neck)
    neck = max(loops, key=lambda lp: max(CP[v].z for v in lp))
    half = [v for v in neck if CP[v].x >= -1e-4]
    # ordered from the V's point (front, lowest) up the edge and round to the back
    by = sorted(half, key=lambda v: CP[v].z)
    start = min((v for v in half if CP[v].y < B.axis.y), key=lambda v: CP[v].z)
    nb = {}
    for v in neck:
        nb[v] = []
    for t in tris:
        for k in range(3):
            a_, b_ = t[k], t[(k + 1) % 3]
            if a_ in nb and b_ in nb:
                nb[a_].append(b_)
                nb[b_].append(a_)
    path, seen, cur = [start], {start}, start
    while True:
        nx = [w for w in nb[cur] if w not in seen and CP[w].x >= -1e-4]
        if not nx:
            break
        cur = min(nx, key=lambda w: (CP[w] - CP[cur]).length)
        path.append(cur)
        seen.add(cur)
    pts = [CP[v].copy() for v in path]
    if len(pts) < 6:
        return
    # resampled every 5 mm along the edge (fine enough that its points stay sharp)
    L = [0.0]
    for a_, b_ in zip(pts, pts[1:]):
        L.append(L[-1] + (b_ - a_).length)
    n_ = max(8, int(L[-1] / 0.005))
    E = []
    for k in range(n_ + 1):
        tl = L[-1] * k / n_
        j = 0
        while j < len(L) - 2 and L[j + 1] < tl:
            j += 1
        u = (tl - L[j]) / max(L[j + 1] - L[j], 1e-9)
        E.append(pts[j].lerp(pts[j + 1], u))
    E[0].x = 0.0
    E[-1].x = 0.0
    # where the shoulder seam is along it: the highest front point before it turns to the back
    us = [L[-1] * k / n_ for k in range(n_ + 1)]
    k_sh = max(range(len(E)), key=lambda k: E[k].z if E[k].y < B.axis.y + 0.02 else -1)
    u_sh = us[k_sh] / L[-1]
    bv = BVHTree.FromPolygons(CP, [list(t) for t in tris])
    lap_w, col_w = spec.get("lapel", 0.075), spec.get("collar", 0.05)
    def width(u):
        a = u / max(u_sh, 1e-3)
        if a < 0.78:                                    # the lapel: from nothing to its broadest
            return lap_w * _smooth(a / 0.62) ** 0.8
        if a < 0.92:                                    # the notch between lapel and collar
            t = (a - 0.78) / 0.14
            return lap_w * (1.0 - t) + 0.012 * t
        if a < 1.05:                                    # the collar's front point
            return 0.012 + (col_w - 0.012) * _smooth((a - 0.92) / 0.13)
        return col_w
    P, F, UV, WW = [], [], [], []
    rows = 5
    grid = []
    NOs, ACs = [], []
    for k, e in enumerate(E):
        loc, no, fi, _ = bv.find_nearest(e)
        bl, _, _, _ = B.bvh.find_nearest(e)
        if no.dot(e - bl) < 0:
            no = -no
        # across: in the coat's surface, away from the opening (out to the side and down at the back)
        tg = (E[min(k + 1, len(E) - 1)] - E[max(k - 1, 0)]).normalized()
        ac = no.cross(tg).normalized()
        # (away from the opening: out to the side at the front, down over the shoulders and back behind)
        u_ = us[k] / L[-1]
        if u_ <= u_sh * 0.95:
            if ac.x < 0:
                ac = -ac
        elif ac.z > 0:
            ac = -ac
        NOs.append(no)
        ACs.append(ac)
    # (both eased along it: each from the coat's nearest face, they had left the lapel's edge ragged; 30 Dec 2026)
    for _ in range(4):
        NOs = [NOs[0]] + [(NOs[k - 1] + NOs[k] * 2 + NOs[k + 1]).normalized() for k in range(1, len(NOs) - 1)] + [NOs[-1]]
        ACs = [ACs[0]] + [(ACs[k - 1] + ACs[k] * 2 + ACs[k + 1]).normalized() for k in range(1, len(ACs) - 1)] + [ACs[-1]]
    # (its outline set by the owner, 31 Dec 2026: from where it ends at the base of the breastbone on the centre line,
    # out to the lapel's tip where the breast begins, in the inner third toward the centre line; a notch; the collar's
    # point at the collarbone, a third of the way in from the shoulder; then round the back of the neck. Folded down
    # flat against the coat)
    sx_ = B.shoulder.x
    z_cl = B.neck.z - 0.015
    def fy(x, z):
        hit = bv.ray_cast(Vector((x, B.yf - 0.4, z)), Vector((0, 1, 0)), 1.0)
        return hit[0].y if hit[0] is not None else None
    y_cl = fy(sx_ * 0.5, z_cl)
    z_br = B.neck.z - 0.1
    if y_cl is not None:                                  # (where the breast begins: the front starts coming forward)
        for z_ in np.arange(z_cl - 0.06, z_cl - 0.2, -0.005):
            y_ = fy(sx_ * 0.5, z_)
            if y_ is not None and y_ < y_cl - 0.025:
                z_br = float(z_)
                break
    def edge_x(z_):                                       # (the coat's front edge, out from the centre, at a height)
        fr = [E[k] for k in range(len(E)) if us[k] / L[-1] <= u_sh * 0.9]
        return min(fr, key=lambda p_: abs(p_.z - z_)).x if fr else 0.0
    # (each at the owner's place, or a little out from the coat's own edge where that lies wider)
    Lt = (max(sx_ * 0.45, edge_x(z_br) + 0.055), z_br)
    Ct = (max(sx_ * 2.0 / 3.0, edge_x(z_cl) + 0.05), z_cl)
    kz = min((k for k in range(len(E)) if us[k] / L[-1] <= u_sh), key=lambda k: abs(E[k].z - (Lt[1] + Ct[1]) / 2))
    N0 = ((Lt[0] + Ct[0]) / 2, (Lt[1] + Ct[1]) / 2)
    Nt = (N0[0] + (E[kz].x - N0[0]) * 0.7, N0[1] + (E[kz].z - N0[1]) * 0.7)   # (cut deep, so both points read)
    outline = [(E[0].x, E[0].z), Lt, Nt, Ct, (Ct[0] + 0.03, Ct[1] + 0.02)]
    def cut_w(e, ac):
        """How far from the edge point e along ac (front, in x and height) to the outline."""
        ox, oz = e.x, e.z
        dx, dz = ac.x, ac.z
        dn = math.hypot(dx, dz)
        if dn < 1e-6:
            return None
        dx, dz = dx / dn, dz / dn
        best = None
        for (x1, z1), (x2, z2) in zip(outline, outline[1:]):
            ex_, ez_ = x2 - x1, z2 - z1
            den = dx * ez_ - dz * ex_
            if abs(den) < 1e-9:
                continue
            t_ = ((x1 - ox) * ez_ - (z1 - oz) * ex_) / den
            s_ = ((x1 - ox) * dz - (z1 - oz) * dx) / den
            if t_ > 0 and -1e-6 <= s_ <= 1 + 1e-6 and (best is None or t_ < best):
                best = t_
        return None if best is None else best / max(dn / math.hypot(ac.x, ac.z) if False else 1.0, 1e-9)
    # (along the lapels, straight out from the coat's edge, level: tipped down near the bottom, it had hung below the
    # collar's end in a rounded tab; 31 Dec 2026)
    for k in range(len(E)):
        a_ = (us[k] / L[-1]) / max(u_sh, 1e-3)
        if a_ < 0.85:
            h_ = Vector((ACs[k].x, ACs[k].y, 0.0))
            h_ = h_ - NOs[k] * h_.dot(NOs[k])
            if h_.length > 1e-6 and h_.x > 0:
                bl_ = _smooth((0.85 - a_) / 0.15)
                ACs[k] = (ACs[k] * (1.0 - bl_) + h_.normalized() * bl_).normalized()
    WK = []
    for k, e in enumerate(E):
        u = us[k] / L[-1]
        ac = ACs[k]
        a_ = u / max(u_sh, 1e-3)
        wcut = cut_w(e, ac) if a_ < 1.02 else None
        hz = math.hypot(ac.x, ac.z)
        w = (wcut / max(hz, 0.3)) if wcut is not None else (0.008 if a_ < 0.85 else col_w)   # (none on a lapel: its
        # foot at the collar's end, not the collar's width, which had stood out there in a bar)
        if a_ >= 0.9:                                     # (easing into the collar's own width round the back)
            w = w + (col_w - w) * _smooth((a_ - 0.9) / 0.2) if wcut is not None else col_w
        WK.append(max(0.008, min(0.16, w)))
    if os.environ.get("COLDBG"):
        print("COL outline", [(round(a, 3), round(b, 3)) for a, b in outline])
        for k in range(0, len(E), 4):
            print("COL", k, round(us[k] / L[-1] / max(u_sh, 1e-3), 2), "e", round(E[k].x, 3), round(E[k].z, 3), "ac", round(ACs[k].x, 2), round(ACs[k].z, 2), "w", round(WK[k], 3))
    # (no easing: its points sharp, as cut)
    for k, e in enumerate(E):
        u = us[k] / L[-1]
        w = WK[k]
        no, ac = NOs[k], ACs[k]
        col_ = []
        for r in range(rows + 1):
            t = r / rows
            q = e + ac * (w * t)
            l2, n2, _, _ = bv.find_nearest(q)
            b2, _, _, _ = B.bvh.find_nearest(l2)
            if n2.dot(l2 - b2) < 0:
                n2 = -n2
            # (flat on the coat: as near it as stays on top of it through the idle, which moves the coat beneath a few
            # millimetres; at 3 mm the coat had come up through it; a little more over the coat's own rolled edge)
            q = l2 + n2 * (0.0075 + 0.003 * (1.0 - t) ** 3)
            q = q.copy()
            if k == 0 or k == len(E) - 1:
                q.x = 0.0
            col_.append(len(P))
            P.append(q)
            UV.append((u, t))
            if "kd" in C:
                nn_ = C["kd"].find_n(q, 8)
                acc_, tot_ = {}, 0.0
                for (_, j, dj) in nn_:
                    wj = 1.0 / max(dj, 0.002)
                    tot_ += wj
                    for bn, x in C["W"][j].items():
                        acc_[bn] = acc_.get(bn, 0.0) + x * wj
                WW.append({bn: x / tot_ for bn, x in acc_.items()})
            else:
                WW.append({"spine_03": 1.0})
        grid.append(col_)
    for c0, c1 in zip(grid, grid[1:]):
        for r in range(len(c0) - 1):
            F.append([c0[r], c1[r], c1[r + 1], c0[r + 1]])
    # (kept off the neck: never touching it)
    for i, q in enumerate(P):
        hw = sum(x for b, x in WW[i].items() if b.startswith("neck") or b.lower() == "head")
        P[i] = B.clear(q, 0.012 if hw > 0.2 else 0.004)
    def nrm_c(v):                                       # (its outside: away from the coat beneath it)
        l_, n_, _, _ = bv.find_nearest(P[v])
        b_, _, _, _ = B.bvh.find_nearest(l_)
        return -n_ if n_.dot(l_ - b_) < 0 else n_
    # (each face turned to face out, away from the coat: laid flat, they had faced it, so only their backs showed,
    # in the lining's colour and without the gold; 31 Dec 2026)
    for fi_ in range(len(F)):
        q_ = F[fi_]
        nn_ = (P[q_[1]] - P[q_[0]]).cross(P[q_[3]] - P[q_[0]])
        if nn_.dot(nrm_c(q_[0])) < 0:
            F[fi_] = q_[::-1]
    edge_loops = boundary_loops(P, F, skip=lambda e: abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)
    copy_of = curl_edges(P, F, UV, edge_loops, nrm_c, lambda v: 0.003)
    for i, v in copy_of.items():
        WW.append(WW[v])
    # its gold border along the cut line, from the base of the breastbone up, round the neck and down the other side
    # (the map: along it across, and from its sewn edge out to its cut edge down)
    from PIL import Image
    res = 1024
    img = np.zeros((res, res, 4))
    gold = np.array([0.86, 0.68, 0.3])
    vv = np.arange(res) / (res - 1.0)
    for ci in range(res):
        u = ci / (res - 1.0)
        k = min(len(WK) - 1, int(round(u * (len(WK) - 1))))
        wk = WK[k]
        band = 0.011 / wk
        m = (vv > 1.0 - band) & (vv < 1.0 - band * 0.18)
        img[m, ci, :3] = gold
        img[m, ci, 3] = 1.0
        m2 = (vv > 1.0 - band - 0.004 / wk) & (vv < 1.0 - band - 0.002 / wk)      # (a fine line inside it)
        img[m2, ci, :3] = gold * 0.85
        img[m2, ci, 3] = 1.0
    Image.fromarray((img * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_%s_emb_%s.png" % (name, key)))
    finish(B, name, P, F, UV, WW, set(range(len(P))), None, spec.get("gap", 0.02), slot="outer", map_=False,
           under=[spec["sewn_to"]], edge=set(copy_of), embroidery="garment_%s_emb" % name)


def body_uv(B, p):
    """The body's own texture place nearest p (its nearest face's nearest corner), for a piece laid over it."""
    loc, no, fi, d = B.bvh.find_nearest(p)
    if fi is None:
        return (0.0, 0.0)
    pl = B.me.polygons[fi]
    uvd = B.me.uv_layers[0].data
    best, uv = 1e9, (0.0, 0.0)
    for li, vi in zip(pl.loop_indices, pl.vertices):
        dd = (B.posed[vi] - loc).length
        if dd < best:
            best, uv = dd, (uvd[li].uv[0], 1.0 - uvd[li].uv[1])
    return uv


def front_uv(B, p):
    """A piece's own flat place seen from the front (1 m across, from just above the neck down), for drawing
    pockets that stay square on it whatever lies beneath (30 Dec 2026: by the body's own texture they came out
    skewed)."""
    return (0.5 + p.x, (B.neck.z + 0.05 - p.z))


def front_map(B, name, key, pockets, soot=0, res=1024):
    """The map for a piece laid out by front_uv: no hiding (blue 0), its plain cloth, its pockets as flat patches a
    shade darker with a stitched edge, rounded; each (x of its middle, height from the hip joint, width, height),
    both sides where x isn't 0. soot: that many soft dark smudges (a forge's)."""
    from PIL import Image
    yy, xx = np.mgrid[0:res, 0:res] / (res - 1.0)
    X = xx - 0.5
    Z = B.neck.z + 0.05 - yy
    g = np.full((res, res), 0.64)
    for (cx, dz, w, h) in pockets:
        for sx in ((1, -1) if abs(cx) > 1e-3 else (1,)):
            qx = np.abs(X - sx * cx) - (w / 2 - 0.01)
            qy = np.abs(Z - (B.pelvis.z + dz)) - (h / 2 - 0.01)
            d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - 0.01
            g[d < 0] = np.minimum(g[d < 0], 0.54)
            g[(d > -0.0055) & (d < -0.0035)] = 0.44
    rng = np.random.default_rng(7)
    # (soot placed: each (x, height from the hip joint, radius, strength); 30 Dec 2026 at 20:54, the owner's: 40%
    # wider, at the skirt's corners and up the middle above the waist, overlapping, of different strengths)
    spots = []
    if isinstance(soot, int):
        for _ in range(soot):
            spots.append((rng.uniform(-0.12, 0.12), rng.uniform(-0.2, 0.3), rng.uniform(0.02, 0.035) * 1.4, 0.35))
    else:
        spots = list(soot)
    for (cx, dz, r, k) in spots:
        cz = B.pelvis.z + dz
        dd = np.hypot(X - cx, Z - cz) / r
        # (a soft smudge, its edge broken a little)
        th_ = np.arctan2(Z - cz, X - cx)                 # (its edge a little uneven: soft, round, no points)
        n_ = 1.0 + 0.05 * np.sin(th_ + cx * 40 + dz * 30)
        # (dark across most of its width, softening at its edge: as a cone only its middle had shown, a speck)
        g = g * (1.0 - k * np.clip(1.0 - (dd / n_) ** 2, 0.0, 1.0) ** 0.8)
    img = np.stack([np.ones_like(g), g, np.zeros_like(g), np.ones_like(g)], -1)
    Image.fromarray((img * 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, "garment_%s_%s.png" % (name, key)))


def apron_bib(key, spec, B=None):
    """An apron's square bib and its halter (owner, 30 Dec 2026: "the square top of overalls with a halter style
    neckline"): a flat panel up the front from the waist to the chest, as wide as the overalls' bib, lying taut
    over whatever is worn beneath it (bridging the hollows, never following them in), and from its two top
    corners a strap up beside the neck and round behind it, kept off the neck. A pocket drawn on its front.
    Its skirt is the apron below the waist, sewn to it. thick: extra thickness of the cloth (the leather's)."""
    B = B or Body(key)
    name = spec["name"]
    gap = spec.get("gap", 0.008)
    thick = spec.get("thick", 0.0)
    under = [n for n in spec.get("under", []) if B.layer(n) is not None]
    trees = [B.bvh] + [B.layer(n)["bvh"] for n in under]
    s0 = B.rn + 0.3 * (B.shoulder.x - B.rn)
    bib_x = s0 + 0.036
    z_lo = B.pelvis.z + spec.get("waist", 0.06) - 0.012           # (a little down under the skirt's top: sewn there)
    z_hi = B.neck.z - spec.get("bib_down", 0.17)

    # (lying on what's worn on the body, not on a skirt beneath it, whose flare at the waist had stood its corners
    # out from the side in a ragged flap; 30 Dec 2026, Ember's)
    lie_trees = [B.bvh] + [B.layer(n)["bvh"] for n in under if not (SKIRTS.get(n) and not SKIRTS[n].get("sewn_to"))]

    def front_y(x, z):
        best = None
        for t in lie_trees:
            hit = t.ray_cast(Vector((x, B.yf - 0.4, z)), Vector((0, 1, 0)), 1.0)
            if hit[0] is not None and (best is None or hit[0].y < best):
                best = hit[0].y
        return best
    NX, NZ = 10, max(8, int((z_hi - z_lo) / 0.015))
    zs = [z_lo + (z_hi - z_lo) * j / NZ for j in range(NZ + 1)]
    # (a trapezoid: its sides run from the top corners out to the apron's own outer edges at the waist, where its
    # skirt is sewn on; owner, 30 Dec 2026 at 20:54, it had been a square)
    x_w = bib_x
    span = spec.get("span")
    if span:
        d_ = Vector((math.sin(span), -math.cos(span), 0.0))
        o_ = Vector((0.0, B.axis.y, z_lo))
        for t in trees:
            hit = t.ray_cast(o_, d_, 0.5)
            if hit[0] is not None:
                x_w = max(x_w, hit[0].x + gap * math.sin(span))
    x_w = bib_x + 0.55 * (x_w - bib_x)                    # (its bottom corners just inside the skirt's own: at
    # them, it had poked through the skirt's top edge)
    # (its sides curving from the narrow top at the straps out to the waist, not a straight slant: owner, 31 Dec 2026)
    XS = [[(bib_x + (x_w - bib_x) * (1.0 - j / NZ) ** 1.8) * i / NX for i in range(NX + 1)] for j in range(NZ + 1)]
    Y = np.full((NZ + 1, NX + 1), np.nan)
    for j, z in enumerate(zs):
        for i, x in enumerate(XS[j]):
            y = front_y(x, z)
            if y is not None:
                Y[j, i] = y
    Y = np.where(np.isnan(Y), np.nanmin(Y), Y)
    # taut: across each row, as far forward as anything within 6 cm (it bridges the bust and its hollows), then
    # eased up and down
    T = Y.copy()
    for j in range(NZ + 1):
        for i in range(NX + 1):
            lo_, hi_ = max(0, i - 3), min(NX, i + 3)
            T[j, i] = min(Y[j, lo_:hi_ + 1].min(), Y[j, i])
    # (taut as a sheet: down each column and across each row, the line from the front that bridges every hollow,
    # as cloth hung from the bust does, not following the dip beneath it; 30 Dec 2026, from the side Ember's had
    # looked crumpled)
    def envelope(ts, ys):
        hull = []
        for t_, y_ in zip(ts, ys):
            while len(hull) >= 2:
                (t1, y1), (t2, y2) = hull[-2], hull[-1]
                if (y2 - y1) * (t_ - t1) >= (y_ - y1) * (t2 - t1):   # (the middle one is behind the line)
                    hull.pop()
                else:
                    break
            hull.append((t_, y_))
        ht = [h[0] for h in hull]
        hy = [h[1] for h in hull]
        return np.interp(ts, ht, hy)
    # (across, taut between the breasts; but down, it comes back in under the bust and sags against the body, not
    # out from it as a board hung from the bust: owner, 31 Dec 2026)
    for _ in range(2):
        for j in range(NZ + 1):
            T[j, :] = np.minimum(T[j, :], envelope(np.array(XS[j]), T[j, :]))
    for _ in range(3):                                     # (and eased)
        T[1:-1] = np.minimum(T[1:-1], (T[:-2] + 2 * T[1:-1] + T[2:]) / 4)
        T[:, 1:-1] = np.minimum(T[:, 1:-1], (T[:, :-2] + 2 * T[:, 1:-1] + T[:, 2:]) / 4)
    P, F, UV, WW = [], [], [], []
    grid = []
    for j, z in enumerate(zs):
        row = []
        for i, x in enumerate(XS[j]):
            q = Vector((x, T[j, i] - gap - thick, z))
            if i == 0:
                q.x = 0.0
            row.append(len(P))
            P.append(q)
        grid.append(row)
    for j in range(NZ):
        for i in range(NX):
            q = [grid[j][i], grid[j + 1][i], grid[j + 1][i + 1], grid[j][i + 1]]
            nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
            if nn.y > 0:                                   # (facing out, to the front: its inside had shown)
                q.reverse()
            F.append(q)
    # the halter: from the top corner, up beside the neck and round behind it to the middle of the back of the neck
    sw = spec.get("strap", 0.024)
    c0 = P[grid[-1][-1]].copy()
    rr0 = B.rn + 0.02
    def ring_pt(th, z, out):
        # out from the neck's axis at angle th (0 the front, pi the back) and height z: on whatever is there
        d = Vector((math.sin(th), -math.cos(th), 0.0))
        o = Vector((0.0, B.neck.y, z))                     # (from the neck's own middle)
        # (out from inside the neck: the first surface each way is the neck and what's on it, not the shoulder's
        # top beyond it, where it had gone out in a point; 30 Dec 2026)
        best = None
        rb_ = None
        for ti, t in enumerate(trees):
            hit = t.ray_cast(o, d, 0.25)
            if hit[0] is not None:
                r = (Vector((hit[0].x, hit[0].y - B.neck.y, 0))).length
                if ti == 0:
                    rb_ = r
                elif rb_ is not None and r > rb_ + 0.03:
                    continue                              # (a garment open at the neck: its shoulder beyond, not on it)
                best = r if best is None else max(best, r)
        r = max(best or rr0, rr0) + out
        return o + d * r
    th0 = math.atan2(c0.x - sw / 2, -(c0.y - B.neck.y))
    # (round the neck itself, above the slope of the shoulders: as high as it must be for that; on a broad man's
    # shoulders it had gone out over their tops in points; 30 Dec 2026)
    z_neck = B.neck.z - 0.035
    while z_neck < B.neck.z + 0.06:
        side_r = Vector((ring_pt(math.pi / 2, z_neck, 0.0).x, ring_pt(math.pi / 2, z_neck, 0.0).y - B.neck.y, 0)).length
        if side_r < B.rn + 0.03:
            break
        z_neck += 0.005
    path = []
    tk_ = []
    NS = 16
    for k in range(NS + 1):
        t = k / NS
        # (one smooth curve, up the chest and turning round behind the neck as it levels off: in two parts it had a
        # kink where they met, a warp at its top; owner, 30 Dec 2026 at 20:54)
        # (turning only as it comes up beside the neck, not out over the shoulders below it)
        # (turning as it climbs, the two at once, so it comes up to the neck's side on a slant: level first and
        # then turning, its top had run out flat in a hook)
        uz = min(1.0, t / 0.62)
        z = c0.z + (z_neck - c0.z) * (1.0 - (1.0 - uz) ** 2)
        th = th0 + (math.pi - th0) * _smooth(t) ** 1.3
        # (round the neck close on the collar, not the apron's own gap off it: 2.5 cm off, from the front it had
        # stood out past the neck in a hook)
        out_k = (gap + thick + 0.003) + (thick + 0.006 - (gap + thick + 0.003)) * _smooth((t - 0.25) / 0.3)
        path.append(ring_pt(th, z, out_k))
        tk_.append(t)
    path[0] = Vector((c0.x - sw / 2, c0.y, c0.z))
    # (round the neck no further out than it lies at the neck's side and back: in front of the side it had ridden
    # out over the slope of the shoulder, a hook at its top; owner, 30 Dec 2026 at 20:54)
    rcap = max(Vector((ring_pt(a_, z_neck, thick + 0.006).x, ring_pt(a_, z_neck, thick + 0.006).y - B.neck.y, 0)).length
               for a_ in (math.pi / 2, 0.75 * math.pi, math.pi))
    for k in range(1, NS + 1):
        q = path[k]
        d_ = Vector((q.x, q.y - B.neck.y, 0))
        lim = rcap if tk_[k] > 0.4 else rcap + (d_.length - rcap) * (1.0 - _smooth((tk_[k] - 0.2) / 0.2))
        # (but never in under what's beneath it there: where it crosses the shirt's collar, pulled in, specks of
        # skin had shown between them; 30 Dec 2026)
        th_k = math.atan2(q.x, -(q.y - B.neck.y))
        p_min = ring_pt(th_k, q.z, thick + 0.0045)
        lim = max(lim, Vector((p_min.x, p_min.y - B.neck.y, 0)).length)
        if d_.length > lim > 0:
            d_ = d_.normalized() * lim
            path[k] = Vector((d_.x, B.neck.y + d_.y, q.z))
    # (smooth, without a wave where it rises over the shoulder: 30 Dec 2026; eased, and never in toward the neck)
    for _ in range(6):
        sm_ = [path[0]] + [(path[k - 1] + path[k] * 2 + path[k + 1]) / 4 for k in range(1, NS)] + [path[NS]]
        for k in range(1, NS):
            r_old = Vector((path[k].x, path[k].y - B.neck.y, 0)).length
            r_new = Vector((sm_[k].x, sm_[k].y - B.neck.y, 0)).length
            if r_new < r_old:                             # (eased outward only: never pulled in onto the body)
                d_ = Vector((sm_[k].x, sm_[k].y - B.neck.y, 0)).normalized()
                sm_[k] = Vector((d_.x * r_old, B.neck.y + d_.y * r_old, sm_[k].z))
        path = sm_
    srow0 = len(P)
    wd_prev = None
    for k, q in enumerate(path):
        tg = (path[min(k + 1, NS)] - path[max(k - 1, 0)]).normalized()
        out_ = Vector((q.x, q.y - B.axis.y, 0)).normalized()
        wd = tg.cross(out_).normalized()
        # (its width turning smoothly along it, lying flat on the body: flipped it had flared out in points at the
        # shoulders; 30 Dec 2026)
        if wd_prev is not None and wd.dot(wd_prev) < 0:
            wd = -wd
        wd_prev = wd
        a = q - wd * (sw / 2)
        b = q + wd * (sw / 2)
        # (both its edges down on what's under them, not one held up off it: behind the neck its lower edge had
        # stood off the shirt with a sliver of light under it; 30 Dec 2026)
        if 0 < k:
            for e_ in (a, b):
                th_e = math.atan2(e_.x, -(e_.y - B.neck.y))
                p_e = ring_pt(th_e, e_.z, gap + thick + 0.003)
                r_e = Vector((e_.x, e_.y - B.neck.y, 0)).length
                r_p = Vector((p_e.x, p_e.y - B.neck.y, 0)).length
                if r_p < r_e:
                    e_.x, e_.y = p_e.x, p_e.y
        if k == NS:
            a.x = b.x = 0.0
        P.extend([a, b])
    for k in range(NS):
        a0_, b0_ = srow0 + 2 * k, srow0 + 2 * k + 1
        q = [a0_, a0_ + 2, b0_ + 2, b0_]
        nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
        mid = (P[q[0]] + P[q[2]]) / 2
        if nn.dot(Vector((mid.x, mid.y - B.axis.y, 0.0))) < 0:
            q.reverse()
        F.append(q)
    # (kept off the neck and the body: a strap round the neck never touching it)
    for i in range(srow0, len(P)):
        P[i] = B.clear(P[i], gap + thick + 0.004)
    for p in P:
        UV.append(front_uv(B, p))
    for p in P:
        w_ = B.surf_w_torso(p)
        if under:
            w_ = B.follow_w(p, w_, under)
        WW.append(w_)
    loops = boundary_loops(P, F, skip=lambda e: abs(P[e[0]].x) < 2e-4 and abs(P[e[1]].x) < 2e-4)
    def nrm_o(v):                                         # (out from the body under it: over the shoulder, up)
        if v < srow0:
            return Vector((0, -1, 0))
        l_, n_, _, _ = B.bvh.find_nearest(P[v])
        return n_ if n_.dot(P[v] - l_) >= 0 else -n_
    copy_of = curl_edges(P, F, UV, loops, nrm_o, lambda v: 0.003 + thick)
    for i, v in copy_of.items():
        WW.append(WW[v])
    finish(B, name, P, F, UV, WW, set(range(len(P))), None, gap + thick, slot="outer", map_=True, hides="none",
           under=under, edge=set(copy_of))
    pk_ = list(spec.get("pockets", []))
    soot_ = spec.get("soot", 0)
    if spec.get("pocket_frac"):                           # (one big pocket in the middle, covering that much of it)
        f_ = math.sqrt(spec["pocket_frac"])
        wm = 2 * (bib_x + (x_w - bib_x) * 0.5 ** 1.8)
        H_ = z_hi - z_lo
        top_ = z_lo + 0.5 * H_ + 0.5 * f_ * H_ - 0.01
        pk_.append((0.0, (z_lo + 0.5 * H_ - 0.01) - B.pelvis.z, f_ * wm, f_ * H_))
        if not isinstance(soot_, int):                    # (dirty hands and tools at its opening, and just above it)
            dzt = top_ - B.pelvis.z
            soot_ = list(soot_) + [(-0.3 * f_ * wm, dzt, 0.022, 0.42), (0.05 * wm, dzt + 0.004, 0.018, 0.3),
                                   (0.32 * f_ * wm, dzt - 0.004, 0.026, 0.38), (-0.08 * wm, dzt + 0.028, 0.02, 0.22),
                                   (0.22 * f_ * wm, dzt + 0.025, 0.017, 0.27)]
    front_map(B, name, key, pk_, soot_)


BIBS = {
    # (owner, 30 Dec 2026: an apron is its own garment, anyone's; a square bib like the overalls', a halter neck,
    # pockets; the brown one leather for the forge, 4 mm thicker)
    "apronbib": dict(name="apronbib", gap=0.011, under=["bellskirt", "warmtop"], pockets=[]),
    "leatherbib": dict(name="leatherbib", gap=0.01, thick=0.004, under=["workshirt", "trousers"], pockets=[], pocket_frac=0.7,
                       soot=[(0.0, 0.1, 0.049, 0.32), (0.026, 0.15, 0.035, 0.18), (-0.02, 0.2, 0.056, 0.26), (0.012, 0.29, 0.03, 0.14),
                             (-0.008, 0.25, 0.022, 0.3)]),
}


def knot(key, spec, B=None):
    """A wrap's knot at one hip (owner, 30 Dec 2026): a ball a little squared, with shadowed lines where it's tied,
    and two rectangles of cloth hanging from it, lying on the wrap. On one side only; it moves with the wrap."""
    B = B or Body(key)
    W_ = B.layer(spec["sewn_to"])
    if W_ is None:
        return
    WP = W_["pts"]
    side = spec.get("angle", 1.45)
    ang = np.arctan2(WP[:, 0], -(WP[:, 1] - B.axis.y))
    dang = np.abs((ang - side + np.pi) % (2 * np.pi) - np.pi)    # (round the back too, where it wraps at pi)
    near = dang < 0.12
    top = WP[near][np.argmax(WP[near][:, 2])]
    bv = W_["bvh"]
    lay_bvs = [B.layer(nm)["bvh"] for nm in spec.get("over", []) if B.layer(nm) is not None]
    c0 = Vector(tuple(top)) - Vector((0, 0, 0.02))
    if spec.get("at") == "mid":                            # (in the middle of a band, on it: an obi's or a tie's)
        c0 = Vector(tuple(top))
        c0.z = 0.5 * (float(WP[near][:, 2].max()) + float(WP[near][:, 2].min()))
    if side > 3.0 or side < -3.0:                          # (at the back: on the centre line)
        c0.x = 0.0
    loc, no, _, _ = bv.find_nearest(c0)
    bl, _, _, _ = B.bvh.find_nearest(loc)
    if no.dot(loc - bl) < 0:
        no = -no
    no = Vector((no.x, no.y, 0)).normalized()
    # (on a seam down the middle the cloth's own normal can lie along it, sideways: there, straight out from the
    # body; 30 Dec 2026, Ember's apron bow had stood on its side)
    rad_ = Vector((loc.x, loc.y - B.axis.y, 0.0)).normalized()
    if no.dot(rad_) < 0.6:
        no = rad_
    if os.environ.get("KNOTDBG"):
        print("KNOT", spec["name"], "c0", tuple(round(x, 3) for x in c0), "loc", tuple(round(x, 3) for x in loc), "no", tuple(round(x, 3) for x in no))
    up = Vector((0, 0, 1))
    sd = up.cross(no).normalized()
    P, F = [], []
    ball = spec.get("ball", True)
    bow = spec.get("bow")
    # the ball: an ellipsoid a little squared, three tied grooves across it (a bow's knot is small, a band of the
    # ribbon wound round the middle of its two loops)
    rx, ry, rz = (0.042, 0.02, 0.032) if ball else (0.0, 0.0, 0.0)
    if bow:
        rx, ry, rz = bow.get("knot", (0.02, 0.014, 0.022))
    cen = loc + no * (ry + (0.008 if bow else 0.004))     # (a bow's knot clear of its band through the idle)
    NU, NV = (16, 10) if ball else (0, -1)
    base = len(P)
    for j in range(NV + 1):
        v = math.pi * j / NV
        for i in range(NU):
            u = 2 * math.pi * i / NU
            cx, cy_, cz = math.sin(v) * math.cos(u), math.sin(v) * math.sin(u), math.cos(v)
            sq = max(abs(cx) ** 4 + abs(cy_) ** 4 + abs(cz) ** 4, 1e-6) ** -0.25   # (squared a little)
            sq = 0.88 + 0.12 * sq
            groove = 1.0 - 0.14 * max(0.0, math.cos(cx * 3 * math.pi)) ** 6
            r_ = sq * groove
            P.append(cen + sd * (cx * rx * r_) + no * (cy_ * ry * r_) + up * (cz * rz * r_))
    for j in range(NV):
        for i in range(NU):
            a_ = base + j * NU + i
            b_ = base + j * NU + (i + 1) % NU
            F.append([a_, b_, b_ + NU, a_ + NU])
    # a bow's two loops (owner, 30 Dec 2026 at 20:54, with a picture): out from the knot to each side, drooping, each
    # a ribbon folded back on itself, narrow at the knot and broad at its round end, its front and back a little
    # apart, the front swelling
    loop_ranges = []
    SH = {}
    if bow:
        L, w0, w1 = bow.get("loop", (0.075, 0.022, 0.05))
        droop = bow.get("droop", 0.5)
        dth = bow.get("depth", 0.45 * w1)                         # (full, as a ribbon's loop is: about half as deep
        # as it's broad, not pressed flat)
        NS_, NW_ = 24, 4
        for e in (-1, 1):
            dl = (sd * (e * math.cos(droop)) - up * math.sin(droop) + no * 0.25).normalized()   # (and a little out)
            wdir = no.cross(dl).normalized()
            lb = len(P)
            for k in range(NS_):
                s_ = k / NS_
                p_ = 0.5 * (1.0 - math.cos(2 * math.pi * s_))          # (how far out along the loop, 0 to 1)
                sw_ = math.sin(2 * math.pi * s_)                         # (+ its front layer, - its back)
                c_ = cen + dl * (rx * 0.6 + L * p_) + no * (dth * 0.5 * sw_ + 0.006 * max(0.0, sw_) * math.sin(math.pi * p_))
                w_ = w0 + (w1 - w0) * p_ ** 0.7
                if p_ > 0.72:                                            # (its end round, not cut square)
                    tip_ = bow.get("tip", 0.4)                           # (a broad ribbon folds near square)
                    w_ *= math.sqrt(max(0.0, 1.0 - ((p_ - 0.72) / 0.3) ** 2)) * (1.0 - tip_) + tip_
                for m in range(NW_ + 1):
                    a_ = (m / NW_ - 0.5)
                    q_ = c_ + wdir * (a_ * w_) - no * (0.003 * (1.0 - 4 * a_ * a_) * max(0.0, -sw_))
                    # (never into what it lies on: drooping onto a skirt that flares out, it had sunk into it)
                    for bvx in [bv] + lay_bvs + [B.bvh]:
                        hit = bvx.find_nearest(q_)
                        if hit[0] is not None and hit[3] < 0.03:
                            n_ = hit[1] if hit[1].dot(q_ - hit[0]) >= 0 or hit[3] < 1e-6 else -hit[1]
                            b_, _, _, _ = B.bvh.find_nearest(hit[0])
                            if (hit[0] - b_).dot(n_) < -1e-4:
                                n_ = -n_
                            dd_ = (q_ - hit[0]).dot(n_)
                            if dd_ < 0.007:                  # (clear through the idle too: 4 mm had dipped in)
                                q_ = q_ + n_ * (0.007 - dd_)
                    P.append(q_)
                    # (darker in toward the knot and on its back layer, in the loop's own shadow; its fold by the
                    # knot darker still)
                    SH[len(P) - 1] = (0.62 + 0.38 * min(1.0, p_ / 0.6)) * (0.78 if sw_ < -0.2 else 1.0)
            for k in range(NS_):
                for m in range(NW_):
                    a0 = lb + k * (NW_ + 1) + m
                    b0 = lb + ((k + 1) % NS_) * (NW_ + 1) + m
                    F.append([a0, b0, b0 + 1, a0 + 1])
            loop_ranges.append((lb, len(P), dl))
    # two tails of cloth hanging from under it, lying on the wrap
    for (dx, ln, wd) in spec.get("tails", [(-0.02, 0.24, 0.07), (0.022, 0.19, 0.06)]):
        rows = []
        for k in range(9):
            t = k / 8
            mid = cen - up * (0.012 + ln * t) + sd * (dx + dx * 1.5 * t)
            row = []
            for e in (-1, 1):
                q = mid + sd * (e * wd / 2 * (1.0 - 0.25 * t))
                if bow and k == 8:                         # (a ribbon's end cut on the slant)
                    q = q - up * (0.018 * (0.5 + 0.5 * e * (1 if dx > 0 else -1)))
                # (on the piece it hangs from, or below it on what that lies over: the sash's end on the trousers)
                best = None
                for bvx in [bv] + lay_bvs:
                    hit = bvx.find_nearest(q)
                    if hit[0] is not None and (best is None or hit[3] < best[3]):
                        best = hit
                l2, n2 = best[0], best[1]
                b2, _, _, _ = B.bvh.find_nearest(l2)
                if n2.dot(l2 - b2) < 0:
                    n2 = -n2
                off_ = 0.006 + (0.003 if bow else 0.0) + (0.004 if dx > 0 else 0.0) + 0.006 * math.sin(math.pi * t)
                q0_ = q
                q = l2 + n2 * off_
                # (and clear of every piece beneath it there, not the nearest alone: over the obi's lower edge, set
                # off the robe beneath, its ends had lain inside the thicker obi; 30 Dec 2026, Ash Phoenix)
                for bvx in [bv] + lay_bvs:
                    hit = bvx.find_nearest(q, 0.03)
                    if hit[0] is None:
                        continue
                    nh = hit[1]
                    bh, _, _, _ = B.bvh.find_nearest(hit[0])
                    if nh.dot(hit[0] - bh) < 0:
                        nh = -nh
                    dd_ = (q - hit[0]).dot(nh)
                    if dd_ < off_ * 0.8:
                        q = q + nh * (off_ * 0.8 - dd_)
                row.append(len(P))
                P.append(q)
                if bow:
                    SH[len(P) - 1] = 0.7 + 0.3 * min(1.0, t / 0.35)        # (in the knot's shadow where it leaves it)
            rows.append(row)
        for r0, r1 in zip(rows, rows[1:]):
            q = [r0[0], r1[0], r1[1], r0[1]]
            nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
            if nn.dot(no) < 0:                            # (facing out, away from the wrap)
                q.reverse()
            F.append(q)
    # (the loops' faces out, away from each loop's middle)
    for fi_ in range(len(F)):
        q = F[fi_]
        for (lb, le, dl) in loop_ranges:
            if lb <= q[0] < le:
                nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
                mid = sum((P[v] for v in q), Vector((0, 0, 0))) / 4
                axis_pt = cen + dl * (mid - cen).dot(dl)
                if nn.dot(mid - axis_pt) < 0:
                    F[fi_] = q[::-1]
    # (the ball's faces out too)
    for fi_ in range(len(F)):
        q = F[fi_]
        if q[0] < base + (NV + 1) * NU:
            nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
            mid = sum((P[v] for v in q), Vector((0, 0, 0))) / 4
            if nn.dot(mid - cen) < 0:
                F[fi_] = q[::-1]
    UV = [(0.0, 0.0)] * len(P)
    WW = []
    zb = float(WP[near][:, 2].min())                       # (the piece's bottom edge there)
    for p in P:
        _, kk, _ = W_["kd"].find(p)
        w_ = dict(W_["W"][kk])
        # (below the piece it hangs from, it moves as what it lies on: the sash's end with the thigh)
        if spec.get("over") and p.z < zb + 0.02:
            w_ = B.follow_w(p, w_, spec["over"], near=0.02, far=0.05)
        WW.append(w_)
    if bow:                                                 # (the knot's grooves where it's wound)
        for k in range(base, base + (NV + 1) * NU):
            SH.setdefault(k, 0.85)
    finish(B, spec["name"], P, F, UV, WW, set(range(len(P))), None, spec.get("gap", 0.01), slot="outer", map_=False,
           under=[spec["sewn_to"]] + list(spec.get("over", [])), mirror=False,
           shade=[SH.get(i, 1.0) for i in range(len(P))] if bow else None, opening=True)


KNOTS = {
    # (a bow, as in the owner's picture of 30 Dec 2026 at 20:54: a knot, two loops drooping and two ends hanging)
    "wrapknot": dict(name="wrapknot", sewn_to="wrap", over=["swimsuit"], angle=0.6,
                     bow=dict(knot=(0.022, 0.015, 0.024), loop=(0.085, 0.024, 0.056), droop=0.55),
                     tails=[(-0.012, 0.22, 0.05), (0.014, 0.18, 0.046)]),
    # (the same ribbon as the band, tied: the knot as tall as the band, loops and ends as wide; owner, 31 Dec 2026)
    "obibow": dict(name="obibow", sewn_to="obi", over=["robe"], angle=math.pi, at="mid",
                   bow=dict(knot=(0.032, 0.018, 0.05), loop=(0.1, 0.1, 0.1), droop=0.3, depth=0.04, tip=0.85),
                   tails=[(-0.03, 0.2, 0.1), (0.034, 0.17, 0.1)]),
    "apronbow": dict(name="apronbow", sewn_to="aprontie", over=["bellskirt"], angle=math.pi, at="mid",
                     bow=dict(knot=(0.016, 0.012, 0.018), loop=(0.06, 0.018, 0.04), droop=0.55),
                     tails=[(-0.012, 0.16, 0.042), (0.014, 0.13, 0.04)]),
    "leatherbow": dict(name="leatherbow", sewn_to="leathertie", over=["trousers"], angle=math.pi, at="mid",
                       bow=dict(knot=(0.016, 0.012, 0.018), loop=(0.06, 0.018, 0.04), droop=0.55),
                       tails=[(-0.012, 0.16, 0.042), (0.014, 0.13, 0.04)]),
    # (a rectangle of the sash's cloth hanging at the hip on the sword's side: owner, 30 Dec 2026)
    "sashtail": dict(name="sashtail", sewn_to="sash", over=["trousers", "vshirt"], angle=-1.05, ball=False,
                     tails=[(0.0, 0.26, 0.08)]),
}


def sandals(key, spec, B=None):
    """Sandals (owner, 31 Dec 2026, with a picture): a sole under each foot, two bands across the foot, a band along
    the top of its outside from the front band back to the heel, and a strap round the heel. Fitted to the foot as it
    stands, from the body's own foot; built on one foot and mirrored."""
    B = B or Body(key)
    name = spec["name"]
    FB = ("foot_l", "foot_r", "ball_l", "ball_r")
    P, F, WW = [], [], []
    # (each foot its own sandal, fitted to it as it stands: mirrored from one, the other foot, set differently in the
    # pose, had come down through its sole; 31 Dec 2026)
    for sgn in (1.0, -1.0):
        _sandal_foot(B, FB, sgn, spec, P, F, WW)
    if not P:
        print(name, key, "no foot found")
        return
    UV = [(0.0, 0.0)] * len(P)
    finish(B, name, P, F, UV, WW, set(), None, 0.003, slot="outer", map_=False, under=[], mirror=False,
           bare=("trousers", "boots"))


def _sandal_foot(B, FB, sgn, spec, P, F, WW):
    """One foot's sandal (sgn: the side, by x), its points and faces added to P and F."""
    fv = [i for i in range(len(B.posed)) if sum(x for b, x in B.bw[i].items() if b in FB) > 0.4 and B.posed[i].x * sgn > 0]
    if len(fv) < 20:
        return
    FP = np.array([tuple(B.posed[i]) for i in fv])
    z0 = float(FP[:, 2].min())
    toe = FP[np.argmin(FP[:, 1])]
    heel = FP[np.argmax(FP[:, 1])]
    d = Vector((toe[0] - heel[0], toe[1] - heel[1], 0.0))
    Lf = d.length
    d.normalize()
    e = Vector((-d.y, d.x, 0.0))
    if e.x * sgn < 0:
        e = -e                                            # (outward)
    h0 = Vector((heel[0], heel[1], z0))
    S_ = np.array([(Vector(tuple(p)) - h0).dot(d) for p in FP]) / Lf
    U_ = np.array([(Vector(tuple(p)) - h0).dot(e) for p in FP])
    low = FP[:, 2] < z0 + 0.03
    def width_at(s_):
        m = low & (np.abs(S_ - s_) < 0.06)
        if m.sum() < 3:
            m = np.abs(S_ - s_) < 0.1
        return float(U_[m].min()), float(U_[m].max())
    def at(s_, u_):
        return h0 + d * (s_ * Lf) + e * u_
    def top_of(p2, floor_z):
        # (from just above the foot: from higher, by the heel it had found the leg)
        hit = B.bvh.ray_cast(Vector((p2.x, p2.y, z0 + 0.085)), Vector((0, 0, -1)), 0.2)
        if hit[0] is None or hit[0].z < floor_z:
            return Vector((p2.x, p2.y, floor_z)), Vector((0, 0, 1))
        return hit[0], hit[1]
    # (each point moving with the foot alone: weighted from the body's nearest point, those by the ankle had taken
    # the calf's and been carried 20 cm up the leg going back to rest; 31 Dec 2026)
    kd = KDTree(len(fv))
    for i in fv:
        kd.insert(B.posed[i], i)
    kd.balance()
    fb = [i for i in fv if B.posed[i].z < z0 + 0.012]    # (the foot's underside)
    kdb = KDTree(len(fb))
    for i in fb:
        kdb.insert(B.posed[i], i)
    kdb.balance()
    sole_mode = [False]

    def add(q):                                           # (moving as the foot round it does, its nearest points blended;
        P.append(q)                                       # the sole as the foot's underside does)
        acc_, tot_ = {}, 0.0
        for (_, j, dj) in (kdb.find_n(Vector((q.x, q.y, z0)), 3) if sole_mode[0] else kd.find_n(q, 3)):
            wj = 1.0 / max(dj, 0.003)
            tot_ += wj
            for bn, x in B.bw[j].items():
                acc_[bn] = acc_.get(bn, 0.0) + x * wj
        WW.append({bn: x / tot_ for bn, x in acc_.items()})
        return len(P) - 1
    def grid(rows):                                       # (faces between rows of points, each row a list)
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(len(r0) - 1):
                F.append([r0[k], r0[k + 1], r1[k + 1], r1[k]])
    TH = spec.get("sole", 0.016)
    sole_top = z0 - 0.003                                 # (a little under the foot: as the toes press down, clear)
    # the sole: its outline a little wider than the foot, round at the heel and toe; top and bottom and its edge
    NS, NU = 22, 8
    tops, bots = [], []
    sole_mode[0] = True
    for a in range(NS + 1):
        s_ = -0.03 + 1.06 * a / NS
        lo, hi = width_at(min(max(s_, 0.03), 0.97))
        rnd = math.sqrt(max(0.0, 1.0 - ((abs(s_ - 0.5) - 0.38) / 0.15) ** 2)) if abs(s_ - 0.5) > 0.38 else 1.0
        mid_, half_ = (lo + hi) / 2, (hi - lo) / 2 + 0.016
        half_ *= max(rnd, 0.35)
        rt, rb = [], []
        for b in range(NU + 1):
            u_ = mid_ + half_ * (2 * b / NU - 1)
            q = at(s_, u_)
            rt.append(add(Vector((q.x, q.y, sole_top))))
            rb.append(add(Vector((q.x, q.y, sole_top - TH))))
        tops.append(rt)
        bots.append(rb)
    grid(tops)
    for r0, r1 in zip(bots, bots[1:]):
        for k in range(NU):
            F.append([r0[k + 1], r0[k], r1[k], r1[k + 1]])
    edge = [tops[a][0] for a in range(NS + 1)] + [tops[NS][b] for b in range(1, NU + 1)] + \
        [tops[a][NU] for a in range(NS - 1, -1, -1)] + [tops[0][b] for b in range(NU - 1, 0, -1)]
    edgeb = [bots[a][0] for a in range(NS + 1)] + [bots[NS][b] for b in range(1, NU + 1)] + \
        [bots[a][NU] for a in range(NS - 1, -1, -1)] + [bots[0][b] for b in range(NU - 1, 0, -1)]
    for k in range(len(edge)):
        k2 = (k + 1) % len(edge)
        F.append([edge[k], edgeb[k], edgeb[k2], edge[k2]])
    sole_mode[0] = False

    def strap(path, wdirs, w=0.02, off=0.0065, nrms=None, seat=False):
        """A band along path, w wide (across it by wdirs), a little off the foot; seat: each of its edges set on the
        foot beneath it (over the toes' curve, from its middle alone its edges had sunk in through the idle)."""
        r0, r1 = [], []
        for k, p in enumerate(path):
            n_ = nrms[k] if nrms else Vector((0, 0, 1))
            q = p + n_ * off
            a_, b_ = q - wdirs[k] * (w / 2), q + wdirs[k] * (w / 2)
            if seat:
                for j_, e_ in enumerate((a_, b_)):
                    p2, n2 = top_of(e_, sole_top)
                    if n2.z < 0:
                        n2 = -n2
                    e2 = p2 + n2 * off
                    if e2.z > e_.z:
                        e_ = Vector((e_.x, e_.y, e2.z))
                    if j_ == 0:
                        a_ = e_
                    else:
                        b_ = e_
            r0.append(add(a_))
            r1.append(add(b_))
        grid([r0, r1])
        # (and its thickness: a second face behind, joined at its edges)
        b0 = [add(P[i] - (nrms[k] if nrms else Vector((0, 0, 1))) * 0.0025) for k, i in enumerate(r0)]
        b1 = [add(P[i] - (nrms[k] if nrms else Vector((0, 0, 1))) * 0.0025) for k, i in enumerate(r1)]
        grid([b1, b0])
        grid([r0, b0])
        grid([b1, r1])
    # two bands across the foot (toward the toes, and over the instep), from the sole's edge up over and down
    for s_ in spec.get("across", (0.74, 0.52)):
        lo, hi = width_at(s_)
        path, nr = [], []
        for k in range(19):
            u_ = (lo - 0.013) + (hi - lo + 0.026) * k / 18          # (its ends out past the foot's bulges, on the sole)
            p2, n2 = top_of(at(s_, u_), sole_top)
            if n2.z < 0:
                n2 = -n2
            if p2.z <= sole_top + 1e-5:                   # (beside the foot, not on it: out from its side as well)
                side_ = e if u_ > (lo + hi) / 2 else -e
                p2 = p2 + side_ * 0.002
                n2 = (n2 + side_ * 0.45).normalized()
            path.append(p2)
            nr.append(n2)
        strap(path, [d] * len(path), w=0.022, nrms=nr, seat=True, off=0.011)
    # the heel strap's place: round the back of the heel, a little above the sole (its outer end, where the band
    # along the top of the foot comes down to meet it)
    zc = sole_top + spec.get("heel_h", 0.04)
    hc = at(0.2, 0.5 * sum(width_at(0.2)))
    hit_o = B.bvh.ray_cast(Vector((hc.x, hc.y, zc)) + e * 0.12, -e, 0.2)
    q_out = hit_o[0] if hit_o[0] is not None else Vector((hc.x, hc.y, zc)) + e * 0.035
    # a band along the top of the outside, from the front band back and down into the heel strap's outer end, one
    # with it (it had run on up the instep toward the ankle and stopped short of the heel strap: owner, 1 Jan 2027,
    # "the lengthwise piece curl[s] up towards [the] ankle rather than connect to the heel segment")
    path, nr, wd = [], [], []
    for k in range(18):
        t_ = k / 17
        s_ = 0.74 - (0.74 - 0.2) * t_
        lo, hi = width_at(min(max(s_, 0.03), 0.97))
        p2, n2 = top_of(at(s_, lo + (hi - lo) * 0.78), sole_top)
        if n2.z < 0:
            n2 = -n2
        n2 = (n2 + e * 0.6).normalized()                  # (off the foot's side too, out as well as up)
        wb = _smooth((t_ - 0.45) / 0.55)                  # (easing down onto the heel strap's end, on the foot)
        if wb > 0:
            p2 = pa_.lerp(q_out, wb)
            n2 = na_.lerp(e, wb).normalized()
        else:
            pa_, na_, k_a = p2, n2, k
        path.append(p2)
        nr.append(n2)
    # (in one smooth line, set on the foot's surface only where it would be in it: projected point by point over
    # the ankle's bumps it had zigzagged into the heel strap)
    for _ in range(3):
        path = [path[0]] + [(path[i - 1] + path[i] * 2 + path[i + 1]) / 4 for i in range(1, len(path) - 1)] + [path[-1]]
    for i in range(len(path)):
        hb_ = B.bvh.ray_cast(path[i] + nr[i] * 0.06, -nr[i], 0.12)
        if hb_[0] is not None and (hb_[0] - path[i]).dot(nr[i]) > 0:
            path[i] = hb_[0]
    wd = [n_.cross(d).normalized() for n_ in nr]
    strap(path, wd, w=0.018, nrms=nr, seat=True, off=0.0105)
    path, nr = [], []
    for k in range(21):
        a_ = -math.pi / 2 - math.pi * k / 20                # (from the inner side round the back to the outer)
        dirv = (d * math.cos(a_) + e * math.sin(a_)).normalized()
        hit = B.bvh.ray_cast(Vector((hc.x, hc.y, zc)) + dirv * 0.12, -dirv, 0.2)
        q = hit[0] if hit[0] is not None else Vector((hc.x, hc.y, zc)) + dirv * 0.035
        path.append(q)
        nr.append(dirv)
    strap(path, [Vector((0, 0, 1))] * len(path), w=0.016, nrms=nr, off=0.0105)   # (clear of the heel's widening below)
    for k_end in (0, len(path) - 1):                      # (down from its ends to the sole, clear of the heel, which
        q = path[k_end]                                   # widens toward the bottom)
        dirv = nr[k_end]
        dn = []
        for t in np.linspace(0, 1, 5):
            p_ = q.lerp(Vector((q.x, q.y, sole_top + 0.004)), t)
            hit = B.bvh.ray_cast(Vector((hc.x, hc.y, p_.z)) + dirv * 0.12, -dirv, 0.2)
            if hit[0] is not None and (hit[0] - Vector((hc.x, hc.y, p_.z))).dot(dirv) + 0.0005 > (p_ - Vector((hc.x, hc.y, p_.z))).dot(dirv):
                p_ = Vector((hit[0].x, hit[0].y, p_.z))
            dn.append(p_)
        strap(dn, [d] * 5, w=0.016, nrms=[dirv] * 5, off=0.0105)


def placket(key, spec, B=None):
    """A coat's front edge, where one side lies over the other (owner, 30 Dec 2026 at 20:54): a strip down the
    middle of the front from the V's point to where the skirts part, standing a little off the coat, gold scroll and
    buttons on it; beside its edge, flush on the coat beneath, the shadow it casts there (a darker band)."""
    B = B or Body(key)
    name = spec["name"]
    over = [n for n in spec.get("over", []) if B.layer(n) is not None]
    if not over:
        return
    trees = [B.layer(n)["bvh"] for n in over]
    top_ = B.layer(spec["top"]) if spec.get("top") else None
    z_hi = B.neck.z - spec.get("v_depth", 0.27) - 0.012    # (from just below the V's point: over it, nothing to lie on)
    z_lo = B.pelvis.z + spec.get("down_to", -0.04)
    x_e, x_r, x_s = spec.get("edge", -0.004), spec.get("right", 0.05), spec.get("shadow", 0.011)
    def front(x, z):
        best = None
        for t in trees:
            hit = t.ray_cast(Vector((x, B.yf - 0.4, z)), Vector((0, 1, 0)), 1.0)
            if hit[0] is not None and (best is None or hit[0].y < best[0].y):
                best = hit
        return best
    NZ = max(10, int((z_hi - z_lo) / 0.012))
    # (its shadow band close on the coat, the strip itself standing off it: both clear of it through the idle, as
    # the fit test measures; at 1 and 4 mm they had dipped into it)
    cols = [(x_e - x_s, 0.0042, 0.48), (x_e - 0.002, 0.0046, 0.58), (x_e, 0.0075, 0.9), (x_e + 0.004, 0.008, 1.0)]
    cols += [(x_e + 0.004 + (x_r - x_e - 0.004) * k / 6, 0.008, 1.0) for k in range(1, 7)]
    P, F, UV, WW, SH = [], [], [], [], []
    grid = []
    for j in range(NZ + 1):
        z = z_lo + (z_hi - z_lo) * j / NZ
        row = []
        for (x, off, sh) in cols:
            hit = front(x, z)
            if hit is None:
                q = Vector((x, B.yf, z))
                nrm = Vector((0, -1, 0))
            else:
                q, nrm = hit[0], hit[1]
                if nrm.y > 0:
                    nrm = -nrm
            q = q + nrm * off
            row.append(len(P))
            P.append(q)
            UV.append(front_uv(B, q))
            SH.append(sh)
            best = None
            for n in over:
                Ly = B.layer(n)
                _, kk, dd = Ly["kd"].find(q)
                if best is None or dd < best[0]:
                    best = (dd, dict(Ly["W"][kk]))
            WW.append(best[1])
        grid.append(row)
    for j in range(NZ):
        for i in range(len(cols) - 1):
            q = [grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]]
            nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
            if nn.y > 0:
                q.reverse()
            F.append(q)
    # its scroll and buttons, down along its edge (the map laid out from the front, a metre across)
    cv = Canvas(1.0, 1.0)
    ed = [(0.5 + x_e, B.neck.z + 0.05 - (z_hi - (z_hi - z_lo) * k / 60)) for k in range(61)]
    scroll_band(cv, ed, [(1.0, 0.0)] * len(ed))
    cv.save(os.path.join(OUT, "garment_%s_emb_%s.png" % (name, key)))
    finish(B, name, P, F, UV, WW, set(), None, 0.004, slot="outer", map_=False, under=list(over), mirror=False,
           embroidery="garment_%s_emb" % name, shade=SH)


PLACKETS = {
    # (taken off: owner, 31 Dec 2026, "the bar that crosses from the short side to the long side is not meant to be
    # there")

}


def cuffband(key, spec, B=None):
    """A band round the end of each sleeve (owner, 30 Dec 2026: Ember's shirt with a yellow band at the end of each
    sleeve): from the cuff up the sleeve by its width, lying on the sleeve; it moves with it."""
    B = B or Body(key)
    T = B.layer(spec["sewn_to"])
    if T is None:
        return
    TP, tris = T["P"], [list(t) for t in T["tris"]]
    loops = boundary_loops(TP, tris)
    cuffs = [lp for lp in loops if all(T["arm"][v] for v in lp) and min(TP[v].x for v in lp) > 0.0]
    if not cuffs:
        return
    lp = max(cuffs, key=len)
    ring = [TP[v].copy() for v in lp]
    cen = sum(ring, Vector((0, 0, 0))) / len(ring)
    # up the sleeve: toward the sleeve's points away from the cuff (its axis, from the nearby sleeve points)
    arm_pts = [TP[i] for i in range(len(TP)) if T["arm"][i] and 0.04 < (TP[i] - cen).length < 0.09]
    up = (sum(arm_pts, Vector((0, 0, 0))) / max(len(arm_pts), 1) - cen).normalized() if arm_pts else Vector((0, 0, 1))
    bv = T["bvh"]
    w = spec.get("width", 0.035)
    P, F = [], []
    rows = 4
    grid = []
    for q0 in ring:
        col_ = []
        for r in range(rows + 1):
            q = q0 + up * (w * r / rows)
            l2, n2, _, _ = bv.find_nearest(q)
            b2, _, _, _ = B.bvh.find_nearest(l2)
            if n2.dot(l2 - b2) < 0:
                n2 = -n2
            col_.append(len(P))
            P.append(l2 + n2 * 0.0025 + (n2 * 0.0015 if r == 0 else Vector((0, 0, 0))))
        grid.append(col_)
    for c0, c1 in zip(grid, grid[1:] + grid[:1]):
        for r in range(rows):
            q = [c0[r], c1[r], c1[r + 1], c0[r + 1]]
            nn = (P[q[1]] - P[q[0]]).cross(P[q[3]] - P[q[0]])
            mid = (P[q[0]] + P[q[2]]) / 2
            if nn.dot(mid - (cen + up * (w / 2))) < 0:
                q.reverse()
            F.append(q)
    UV = [(0.0, 0.0)] * len(P)
    WW = []
    for p in P:
        _, kk, _ = T["kd"].find(p)
        WW.append(dict(T["W"][kk]))
    finish(B, spec["name"], P, F, UV, WW, set(range(len(P))), None, spec.get("gap", 0.009), slot="outer", map_=False,
           under=[spec["sewn_to"]])


BANDS = {
    "cuffband": dict(name="cuffband", sewn_to="warmtop", width=0.035),
}


COLLARS = {
    # (broad, on the front of the coat: owner, 30 Dec 2026)
    "frockcollar": dict(name="frockcollar", sewn_to="frockcoat", lapel=0.1, collar=0.06, gap=0.02),
}


# the towns' garments (owner, 29 Dec 2026: every town's clothes as sewn pieces; 30 Dec 2026: each fitted over the
# pieces beneath it, named in "under", inside out; tops stop above the crotch; long pieces sewn on at a top's hem)
TOPS = {
    "shirt": dict(name="shirt", neck="crew", sleeve="long", hem=-0.06, gap=0.006),
    "vshirt": dict(name="vshirt", neck="v", v_depth=0.16, sleeve="long", hem=-0.05, gap=0.006, loose=0.006),
    "workshirt": dict(name="workshirt", neck="crew", sleeve="long", hem=-0.06, gap=0.006),
    "linenshirt": dict(name="linenshirt", neck="v", v_depth=0.1, sleeve="long", hem=-0.12, gap=0.007, loose=0.012),
    "warmtop": dict(name="warmtop", neck="crew", sleeve="long", hem=-0.02, gap=0.0075, rib=True),
    "knittop": dict(name="knittop", neck="scoop", sleeve="long", hem=-0.06, gap=0.006, rib=True),
    "knittop_hoodup": dict(name="knittop_hoodup", neck="crew", sleeve="long", hem=-0.06, gap=0.0075, rib=True, hood="up"),
    "knittop_hooddown": dict(name="knittop_hooddown", neck="crew", sleeve="long", hem=-0.06, gap=0.0075, rib=True, hood="down"),
    # (no pockets drawn on it: owner, 30 Dec 2026, those at the breasts and the crotch read as dark patches, and
    # at the sides the body's texture drew them in pieces)
    "tunic": dict(name="tunic", neck="crew", sleeve="long", hem=-0.09, gap=0.007, loose=0.006, edge_flowers=True, vee=0.11, side_flowers=True),
    "kuspuk": dict(name="kuspuk", neck="crew", sleeve="long", hem=-0.08, gap=0.007, loose=0.008),
    # (its neckline a shallow V, so the hood's V comes to its point between the collarbones: owner, 31 Dec 2026)
    "kuspuk_hoodup": dict(name="kuspuk_hoodup", neck="v", v_depth=0.05, v_top_x=0.06, sleeve="long", hem=-0.08, gap=0.007, loose=0.008, hood="up"),
    "kuspuk_hooddown": dict(name="kuspuk_hooddown", neck="crew", sleeve="long", hem=-0.08, gap=0.007, loose=0.008, hood="down"),
    "bodice": dict(name="bodice", neck="scoop", sleeve="short", hem=0.04, gap=0.0055),
    "swimsuit": dict(name="swimsuit", neck="scoop", sleeve="none", hem=-0.02, gap=0.003),
    # the Edwardian suit, inside out: shirt, waistcoat to the top of the hips, the frock coat open down the front
    # to the waist, its tails sewn on at its hem behind
    # (its cuff a little longer than the coat's sleeve, the white showing at its edge: owner, 30 Dec 2026 at 20:54)
    "dressshirt": dict(name="dressshirt", neck="crew", sleeve="long", sleeve_longer=0.063, hem=-0.06, gap=0.007),
    "waistcoat": dict(name="waistcoat", neck="v", v_depth=0.2, sleeve="none", hem=0.0, gap=0.011, under=["dressshirt"], over_gap=0.006,
                      front_only=0.12),
    # (its V to the base of the breastbone, where the collar ends; close round the neck: owner, 31 Dec 2026)
    "frockcoat": dict(name="frockcoat", neck="v", v_depth=0.21, v_top_x=0.068, front_buttons=True, sleeve="long", sleeve_longer=0.055, hem=-0.02, gap=0.017,
                      under=["waistcoat", "dressshirt"], over_gap=0.0105),
    # the overalls: legs, bib and straps as one garment over the shirt
    # (the shirt under overalls tucked well up inside them: its hem had shown through at the hips)
    "tuckshirt": dict(name="tuckshirt", neck="crew", sleeve="long", hem=0.0, gap=0.006),
    "overalls": dict(name="overalls", region="overalls", gap=0.014, under=["tuckshirt"], over_gap=0.015,
                     pockets=[(0.25, 0.0, 0.11, 0.09), (-0.02, 2.6, 0.11, 0.12)]),
}
SKIRTS = {
    "bellskirt": dict(name="bellskirt", top=0.06, bottom=-0.82, flare=0.16, gap=0.012, under=["warmtop"]),
    "ribbon": dict(name="ribbon", top=-0.68, bottom=-0.73, flare=0.0, gap=0.003, over_gap=0.004, under=["bellskirt"],
                   sides_sewn=True),
    "apron": dict(name="apron", top=0.06, bottom=-0.45, flare=0.0, span=1.2, gap=0.008, under=["apronbib", "bellskirt", "warmtop"],
                  bib="apronbib", pockets=[(0.1, -0.17, 0.17, 0.18)], over_gap=0.01),
    "flamenco": dict(name="flamenco", top=0.04, bottom=-0.86, flare=0.12, gap=0.012, under=["bodice"]),
    "ruffle1": dict(name="ruffle1", top=-0.62, bottom=-0.78, flare=0.06, gap=0.006, under=["flamenco"], sides_sewn=True),
    "ruffle2": dict(name="ruffle2", top=-0.42, bottom=-0.64, flare=0.06, gap=0.006, under=["flamenco"], sides_sewn=True),   # (well down over the lower ruffle: 31 Dec 2026, a line of the dress between them at the side)
    # (the frock coat's skirt all round, its front continuous: owner, 30 Dec 2026)
    # (its two sides spreading apart down to the knees: owner, 30 Dec 2026 at 20:54)
    "tails": dict(name="tails", bottom=-0.5, flare=0.035, span=(0.0, math.pi), gap=0.016, sewn_to="frockcoat",
                  under=["trousers", "dressshirt", "waistcoat"], over_gap=0.008, slit=(0.0, 0.3, -0.04, 0.36),
                  edge_scroll=True),
    # (higher, its top rising in a curve to the knot at the hip: owner, 30 Dec 2026)
    # (open in a slit up one leg, below the knot: owner, 30 Dec 2026)
    "wrap": dict(name="wrap", top=0.04, bottom=-0.28, flare=0.04, gap=0.006, under=["swimsuit"], rise=0.08,
                 slit=(0.55, 0.22, -0.1)),
    "sash": dict(name="sash", top=0.08, bottom=-0.02, flare=0.0, gap=0.006, under=["vshirt", "trousers"]),
    # (each apron's tie at the waist: a ribbon from the edge of each side round to the back, where it's tied in a
    # bow; owner, 30 Dec 2026 at 20:54)
    "leatherapron": dict(name="leatherapron", top=0.06, bottom=-0.45, flare=0.03, span=1.4, gap=0.016, thick=0.004,
                         under=["leatherbib", "workshirt", "trousers"], bib="leatherbib", pockets=[(0.1, -0.21, 0.17, 0.26)],
                         # (pockets deeper, not wider, their tops where they were; soot up from the knees along the
                         # thighs to them, and at their openings and just above: dirty tools and hands; 31 Dec 2026)
                         soot=[(0.17, -0.43, 0.049, 0.45), (-0.17, -0.43, 0.049, 0.32), (0.13, -0.38, 0.035, 0.25),
                               (-0.14, -0.36, 0.042, 0.4), (0.17, 0.05, 0.04, 0.3), (-0.17, 0.04, 0.045, 0.22),
                               (0.0, 0.03, 0.045, 0.35),
                               (0.115, -0.4, 0.032, 0.22), (0.105, -0.37, 0.026, 0.3), (-0.12, -0.39, 0.03, 0.26),
                               (-0.1, -0.355, 0.024, 0.2),
                               (0.06, -0.085, 0.02, 0.42), (0.12, -0.078, 0.017, 0.33), (0.09, -0.05, 0.024, 0.28),
                               (-0.07, -0.08, 0.022, 0.36), (-0.13, -0.085, 0.016, 0.4), (-0.1, -0.055, 0.02, 0.22),
                               (0.1, -0.13, 0.02, 0.18), (-0.085, -0.15, 0.018, 0.2)]),
    "aprontie": dict(name="aprontie", top=0.075, bottom=0.05, flare=0.0, span=(1.12, math.pi), gap=0.012, band=True,
                     under=["apron", "bellskirt", "warmtop"], over_gap=0.004),
    "leathertie": dict(name="leathertie", top=0.075, bottom=0.05, flare=0.0, span=(1.3, math.pi), gap=0.02, band=True,
                       under=["leatherapron", "workshirt", "trousers"], over_gap=0.004),
    "kuspukskirt": dict(name="kuspukskirt", bottom=-0.3, flare=0.05, gap=0.012, sewn_to="kuspuk", under=["trousers"]),
    "kuspuktrim": dict(name="kuspuktrim", top=-0.25, bottom=-0.3, flare=0.0, gap=0.003, over_gap=0.004,
                       under=["kuspukskirt"], sides_sewn=True),
    # (embroidered flowers down its sides: owner, 30 Dec 2026)
    # (well up under the tunic's hem, so none of its inside shows between them: 31 Dec 2026, Joyce's)
    "tunicskirt": dict(name="tunicskirt", bottom=-0.25, flare=0.04, gap=0.011, sewn_to="tunic", under=["trousers"], overlap=0.06,
                       embroidery=True),
    "robe": dict(name="robe", top=0.04, bottom=-0.84, flare=0.12, gap=0.014, under=["vshirt"]),
    "obi": dict(name="obi", top=0.1, bottom=-0.0, flare=0.0, gap=0.004, under=["robe", "vshirt"], band=True, over_gap=0.011),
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
                bib = sp.get("bib")                       # (an apron's bib first: its skirt is sewn on over it)
                if bib:
                    apron_bib(key, dict(BIBS[bib], span=sp.get("span")), B)
                    B._layers.pop(bib, None)
                skirt(key, sp, B)
        if which == "all" or "sandals" in which.split(","):
            sandals(key, dict(name="sandals"), B)
        for nm, sp in PLACKETS.items():
            if which == "all" or nm in which.split(","):
                placket(key, sp, B)
        for nm, sp in BANDS.items():
            if which == "all" or nm in which.split(","):
                cuffband(key, sp, B)
        for nm, sp in KNOTS.items():
            if which == "all" or nm in which.split(","):
                knot(key, sp, B)
        for nm, sp in COLLARS.items():
            if which == "all" or nm in which.split(","):
                collar(key, sp, B)


if __name__ == "__main__":
    main()
