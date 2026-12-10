"""
smart_lasso.py
==============
Smart lasso: turn a rough screen-space lasso into the 3D structure the user meant.

A 2D lasso catches everything along the line of sight and is sloppy at its edge. Here the
points under the lasso (plus a margin band outside it) are labelled foreground/background
with a graph cut, GrabCut style:

- **Unary term** (per voxel): how likely it is wanted, from cheap cues
    * edge   - signed screen distance to the lasso boundary (inside > 0)
    * front  - metres behind the locally visible surface (per screen tile)
    * class  - agrees with the majority semantic class under the lasso
    * reach  - (object mode) connected to the visible core of the lasso
    * seeds  - user clicks: "this too" / "not this", plus a geodesic halo around them
- **Pairwise term**: neighbouring voxels that look alike (close, same class, same pool)
  prefer the same label, so the cut follows gaps and class boundaries, not the mouse.

Modes
-----
surface : the front-most connected surface (adaptive depth limit)
object  : the structure most of the visible lasso belongs to, including occluded parts
class   : like object, but only the majority semantic class under the lasso

Everything works on voxels (adaptive size, at most `max_voxels`), so a lasso over a few
million points solves in well under a second; the result is mapped back per point.
Pure numpy / scipy; no Qt. The caller (main.py) projects points and builds the features.

Functions:
──────────────────────────────────────
simplify_polygon        : Douglas-Peucker for freehand lasso strokes
rasterize_polygon       : even-odd polygon fill on a pixel grid (numpy)
signed_distance_image   : signed distance (px) to the lasso boundary, inside > 0
behind_front            : depth behind the visible surface, per screen tile
SmartLasso              : voxelize + graph once; `solve(mode, snap, pos, neg)` per change
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import breadth_first_order, connected_components, dijkstra, maximum_flow
from scipy.spatial import cKDTree

MODE_SURFACE, MODE_OBJECT, MODE_CLASS = "surface", "object", "class"
MODES = (MODE_SURFACE, MODE_OBJECT, MODE_CLASS)

UNLABELLED = -1
_FLOW_SCALE = 100.0        # float capacities -> int32 for scipy's max-flow
_FLOW_INF = 10_000_000     # hard constraint (seed) capacity


# ──────────────────────────────────────
# lasso geometry
# ──────────────────────────────────────

def simplify_polygon(pts: np.ndarray, tol: float = 1.0) -> np.ndarray:
    """Douglas-Peucker simplification of a (closed) stroke; keeps at least 3 points."""
    pts = np.asarray(pts, dtype=np.float64)
    if len(pts) <= 3:
        return pts
    keep = np.zeros(len(pts), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        p, q = pts[a], pts[b]
        seg = q - p
        n = np.hypot(*seg)
        mid = pts[a + 1:b]
        if n < 1e-9:
            d = np.hypot(*(mid - p).T)
        else:
            d = np.abs(seg[0] * (mid[:, 1] - p[1]) - seg[1] * (mid[:, 0] - p[0])) / n
        i = int(np.argmax(d))
        if d[i] > tol:
            k = a + 1 + i
            keep[k] = True
            stack += [(a, k), (k, b)]
    out = pts[keep]
    return out if len(out) >= 3 else pts[np.linspace(0, len(pts) - 1, 3).astype(int)]


def rasterize_polygon(poly: np.ndarray, width: int, height: int, scale: float = 1.0) -> np.ndarray:
    """(height, width) bool: pixel centres inside `poly` (even-odd rule, like the ray cast).

    `poly` is in canvas pixels; the grid has one cell per `scale` canvas pixels.
    """
    poly = np.asarray(poly, dtype=np.float64) / scale
    x0, y0 = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    ys = np.arange(height) + 0.5
    Y = ys[:, None]
    cross = (y0[None, :] > Y) != (y1[None, :] > Y)                      # (H, E)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0[None, :] + (Y - y0[None, :]) * (x1 - x0)[None, :] / (y1 - y0)[None, :]
    rows, cols = np.nonzero(cross)
    # an edge crossing at x toggles every pixel centre to its right: x_c > xi
    start = np.clip(np.floor(xi[rows, cols] + 0.5).astype(np.int64), 0, width)
    toggles = np.zeros((height, width + 1), dtype=np.int32)
    np.add.at(toggles, (rows, start), 1)
    return (np.cumsum(toggles[:, :width], axis=1) % 2).astype(bool)


def signed_distance_image(poly: np.ndarray, width: int, height: int, scale: float = 2.0
                          ) -> np.ndarray:
    """Signed distance (canvas px) from each grid cell to the lasso boundary, inside > 0."""
    w = max(1, int(np.ceil(width / scale)))
    h = max(1, int(np.ceil(height / scale)))
    inside = rasterize_polygon(poly, w, h, scale)
    if not inside.any():
        return np.full((h, w), -1e6, dtype=np.float32)
    d_in = ndimage.distance_transform_edt(inside)
    d_out = ndimage.distance_transform_edt(~inside)
    return ((d_in - d_out) * scale).astype(np.float32)


def behind_front(px: np.ndarray, py: np.ndarray, depth: np.ndarray, tile: float = 8.0,
                 quantile: float = 0.05) -> np.ndarray:
    """Metres each point lies behind the visible surface of its screen tile.

    The surface is a low quantile (not the minimum) of depth per `tile`-px tile, so one
    stray point in front does not push a whole tile's surface forward.
    """
    n = len(depth)
    if n == 0:
        return np.zeros(0, dtype=np.float32)
    tx = np.floor(px / tile).astype(np.int64)
    ty = np.floor(py / tile).astype(np.int64)
    tx -= tx.min()
    ty -= ty.min()
    key = tx * (int(ty.max()) + 1) + ty
    order = np.lexsort((depth, key))
    k_sorted = key[order]
    starts = np.flatnonzero(np.r_[True, k_sorted[1:] != k_sorted[:-1]])
    counts = np.diff(np.r_[starts, n])
    pick = starts + np.floor(quantile * (counts - 1)).astype(np.int64)
    front_sorted = np.repeat(depth[order][pick], counts)
    front = np.empty(n, dtype=np.float64)
    front[order] = front_sorted
    return np.maximum(depth - front, 0.0).astype(np.float32)


# ──────────────────────────────────────
# graph cut
# ──────────────────────────────────────

@dataclass
class _ModeWeights:
    edge: float            # inside the lasso
    outside: float         # in the margin band (per margin width); low = may grow past the edge
    front: float
    front_scale: float     # m
    cls: float
    reach: float


_WEIGHTS = {
    MODE_SURFACE: _ModeWeights(edge=2.0, outside=3.0, front=3.0, front_scale=0.25, cls=0.6, reach=0.0),
    MODE_OBJECT: _ModeWeights(edge=2.0, outside=1.5, front=1.0, front_scale=1.5, cls=0.6, reach=1.5),
    MODE_CLASS: _ModeWeights(edge=2.0, outside=1.5, front=1.0, front_scale=1.5, cls=4.0, reach=1.5),
}


def _majority(owner: np.ndarray, values: np.ndarray, n_owner: int) -> np.ndarray:
    """Most frequent value of `values` per owner index (ties -> smallest value)."""
    lo, hi = int(values.min()), int(values.max())
    span = hi - lo + 1
    if span * n_owner <= 20_000_000:       # small codes (classes, pools): one bincount
        counts = np.bincount(owner.astype(np.int64) * span + (values - lo),
                             minlength=n_owner * span).reshape(n_owner, span)
        return np.argmax(counts, axis=1) + lo
    uniq, inv = np.unique(values, return_inverse=True)
    pair = owner.astype(np.int64) * len(uniq) + inv
    pu, pc = np.unique(pair, return_counts=True)
    order = np.lexsort((-pu % len(uniq), pc))       # ascending count; last write wins
    out = np.zeros(n_owner, dtype=np.int64)
    out[pu[order] // len(uniq)] = pu[order] % len(uniq)
    return uniq[out]


class SmartLasso:
    """Voxelized candidates + neighbour graph, solved again cheaply per mode/snap/seed change.

    Parameters (per candidate point, all length K)
    ----------
    xyz      : (K,3) world coordinates (m)
    edge     : signed px distance to the lasso boundary, inside > 0
    behind   : m behind the visible surface (`behind_front`)
    semantic : int8 class, -1 unlabelled
    group    : int pool code (which source/tree the point is in)
    """

    def __init__(self, xyz, edge, behind, semantic, group, margin_px: float = 40.0,
                 voxel: float = 0.03, max_voxels: int = 60_000):
        xyz = np.asarray(xyz, dtype=np.float64)
        self.n_points = len(xyz)
        self.margin_px = float(max(margin_px, 1.0))
        if self.n_points == 0:
            raise ValueError("no candidate points")
        lo = xyz.min(axis=0)
        # Find the voxel size on a subsample first (each full pass is an np.unique over
        # every candidate; a whole-plot lasso has millions), then do one full pass.
        if self.n_points > 400_000:
            sub = xyz[:: self.n_points // 200_000]
            while True:
                q = np.floor((sub - lo) / voxel).astype(np.int64)
                dims = q.max(axis=0) + 1
                if len(np.unique((q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2])) <= 0.6 * max_voxels:
                    break
                voxel *= 1.4
        while True:
            q = np.floor((xyz - lo) / voxel).astype(np.int64)
            dims = q.max(axis=0) + 1
            flat = (q[:, 0] * dims[1] + q[:, 1]) * dims[2] + q[:, 2]
            uniq, inv = np.unique(flat, return_inverse=True)
            if len(uniq) <= max_voxels:
                break
            voxel *= 1.4
        self.voxel = voxel
        self.vox_of_pt = inv.astype(np.int64)
        V = self.n_vox = len(uniq)
        cnt = np.bincount(inv, minlength=V).astype(np.float64)
        self.count = cnt
        self.centroid = np.stack(
            [np.bincount(inv, weights=xyz[:, d], minlength=V) / cnt for d in range(3)], axis=1)
        self.edge = np.bincount(inv, weights=np.asarray(edge, np.float64), minlength=V) / cnt
        self.behind = np.bincount(inv, weights=np.asarray(behind, np.float64), minlength=V) / cnt
        self.semantic = _majority(inv, np.asarray(semantic, np.int64), V)
        self.group = _majority(inv, np.asarray(group, np.int64), V)

        inside = self.edge > 0
        ins_e = self.edge[inside]
        self.edge_scale = float(np.clip(0.25 * np.percentile(ins_e, 95), 6.0, 40.0)) \
            if len(ins_e) else 10.0

        # majority class of the *visible* part of the lasso (what the user is looking at)
        vis = inside & (self.behind < 0.5)
        labelled = vis & (self.semantic != UNLABELLED)
        if labelled.any():
            w = np.bincount(self.semantic[labelled] + 1, weights=cnt[labelled])
            self.lasso_class = int(np.argmax(w)) - 1
        else:
            self.lasso_class = None

        self._build_graph()
        self._reach = self._object_reach(inside)

    # ---- graph ----------------------------------------------------------

    def _build_graph(self):
        r = 1.9 * self.voxel
        tree = cKDTree(self.centroid)
        pairs = tree.query_pairs(r, output_type="ndarray")
        if len(pairs) == 0:
            pairs = np.empty((0, 2), dtype=np.int64)
        i, j = pairs[:, 0], pairs[:, 1]
        d = np.linalg.norm(self.centroid[i] - self.centroid[j], axis=1)
        w = np.exp(-np.maximum(d - self.voxel, 0.0) / self.voxel)
        si, sj = self.semantic[i], self.semantic[j]
        diff_cls = (si != sj) & (si != UNLABELLED) & (sj != UNLABELLED)
        w = w * np.where(diff_cls, 0.25, 1.0) * np.where(self.group[i] != self.group[j], 0.6, 1.0)
        self.ei, self.ej, self.ew, self.ed = i, j, w, d
        V = self.n_vox
        self.dist_graph = coo_matrix((np.r_[d, d], (np.r_[i, j], np.r_[j, i])), shape=(V, V)).tocsr()

    def _object_reach(self, inside, min_share: float = 0.2):
        """+1 for voxels of the connected parts that own a real share of the visible lasso
        (what the user is looking at), -1 for the rest. A part that only peeks through the
        lasso (a trunk behind a branch) gets -1 even though some of it is visible."""
        core = inside & (self.behind < 0.3)
        if not core.any():
            core = inside
        _, comp = connected_components(self.dist_graph, directed=False)
        self._comp = comp
        share = np.bincount(comp[core], weights=self.count[core], minlength=comp.max() + 1)
        share /= max(share.sum(), 1e-9)
        good = share >= min(min_share, share.max())
        return np.where(good[comp], 1.0, -1.0)

    # ---- solve ----------------------------------------------------------

    def logits(self, mode: str, pos=(), neg=()) -> np.ndarray:
        wts = _WEIGHTS[mode]
        z = np.where(self.edge > 0,
                     wts.edge * np.clip(self.edge / self.edge_scale, 0.0, 1.5),
                     -wts.outside * np.clip(-self.edge / self.margin_px, 0.0, 1.0))
        z -= wts.front * np.clip(self.behind / wts.front_scale, 0.0, 4.0)
        if self.lasso_class is not None:
            # a filter, never a reward: the right class must not pull in another object
            other = (self.semantic != self.lasso_class) & (self.semantic != UNLABELLED)
            cls_term = np.where(other, -1.0, 0.0)
            z += wts.cls * cls_term
        reach = self._reach
        pos_arr = np.asarray(list(pos), dtype=np.int64)
        if len(pos_arr):   # "this too" adopts the whole connected part it lands on
            reach = np.where(np.isin(self._comp, self._comp[pos_arr]), 1.0, reach)
        # a part that does not own the lasso is out even where it is deep inside the lasso
        z += np.where(reach > 0, wts.reach, -2.5 * wts.reach)
        for seeds, sign in ((pos, 1.0), (neg, -1.0)):
            seeds = np.asarray(list(seeds), dtype=np.int64)
            if len(seeds):
                halo = dijkstra(self.dist_graph, indices=seeds, min_only=True, limit=1.0)
                near = np.isfinite(halo)
                z[near] += sign * 3.0 * (1.0 - halo[near] / 1.0)
        return z

    def solve(self, mode: str = MODE_OBJECT, snap: float = 0.5, pos=(), neg=()) -> np.ndarray:
        """(K,) bool per candidate point. `snap` 0 = follow the lasso, 1 = follow structure.
        `pos` / `neg` are voxel ids (see `vox_of_pt`) forced in / out."""
        if mode not in _WEIGHTS:
            raise ValueError(f"unknown mode {mode!r}")
        V = self.n_vox
        p = 1.0 / (1.0 + np.exp(-self.logits(mode, pos, neg)))
        p = np.clip(p, 1e-4, 1 - 1e-4)
        u = 1.0 + np.log1p(self.count)
        cost_fg = u * -np.log(p)          # paid when labelled foreground (cut i->t)
        cost_bg = u * -np.log(1.0 - p)    # paid when labelled background (cut s->i)
        lam = 0.3 + 2.7 * float(np.clip(snap, 0.0, 1.0))
        pw = lam * self.ew * np.minimum(u[self.ei], u[self.ej])

        s, t = V, V + 1
        src_cap = np.round(cost_bg * _FLOW_SCALE)
        snk_cap = np.round(cost_fg * _FLOW_SCALE)
        pos = np.asarray(list(pos), dtype=np.int64)
        neg = np.asarray(list(neg), dtype=np.int64)
        src_cap[pos] = _FLOW_INF
        snk_cap[pos] = 0
        snk_cap[neg] = _FLOW_INF
        src_cap[neg] = 0
        pwc = np.round(pw * _FLOW_SCALE)
        nodes = np.arange(V)
        rows = np.r_[np.full(V, s), nodes, self.ei, self.ej]
        cols = np.r_[nodes, np.full(V, t), self.ej, self.ei]
        caps = np.r_[src_cap, snk_cap, pwc, pwc].astype(np.int64)
        keep = caps > 0
        C = csr_matrix((caps[keep].astype(np.int32), (rows[keep], cols[keep])), shape=(V + 2, V + 2))
        C.sum_duplicates()
        flow = maximum_flow(C, s, t, method="dinic").flow
        R = (C - flow).tocsr()
        R.data[R.data < 0] = 0
        R.eliminate_zeros()
        reach = breadth_first_order(R, s, directed=True, return_predecessors=False)
        fg = np.zeros(V + 2, dtype=bool)
        fg[reach] = True
        return fg[:V][self.vox_of_pt]
