"""
test_smart_lasso.py
===================
Smart lasso (core/smart_lasso.py) on a synthetic scene, lasso geometry helpers, and the
freehand stroke / refine clicks of PointCloudScene.
"""

from __future__ import annotations

import numpy as np
import pytest

from core import smart_lasso as sl


def _scene(seed=0):
    """A horizontal wood branch (with foliage at its tip) 3 m in front of another tree's trunk.
    Orthographic view along +y: screen x = 100 x, screen y = 100 z, depth = y."""
    rng = np.random.default_rng(seed)
    n, m, k = 4000, 1500, 4000
    branch = np.c_[rng.uniform(0, 2, n), rng.normal(0, .03, n), 5 + rng.normal(0, .03, n)]
    leaves = np.c_[rng.uniform(1.6, 2, m), rng.normal(0, .12, m), 5 + rng.normal(.15, .1, m)]
    trunk = np.c_[1 + rng.normal(0, .05, k), 3 + rng.normal(0, .05, k), rng.uniform(3, 7, k)]
    xyz = np.vstack([branch, leaves, trunk])
    sem = np.r_[np.full(n, 1), np.full(m, 2), np.full(k, 1)].astype(np.int8)
    group = np.r_[np.zeros(n + m), np.ones(k)].astype(np.int64)
    part = np.r_[np.zeros(n), np.ones(m), np.full(k, 2)].astype(int)   # branch / leaves / trunk
    return xyz, sem, group, part


# sloppy lasso: misses the branch base (x < 0.3) and crosses the trunk
_POLY = np.array([[30, 470], [190, 470], [190, 540], [30, 540]], float)


@pytest.fixture(scope="module")
def solved():
    xyz, sem, group, part = _scene()
    px, py, depth = xyz[:, 0] * 100, xyz[:, 2] * 100, xyz[:, 1]
    sd = sl.signed_distance_image(_POLY, 300, 800, scale=2.0)
    edge = sd[np.clip((py / 2).astype(int), 0, sd.shape[0] - 1),
              np.clip((px / 2).astype(int), 0, sd.shape[1] - 1)]
    behind = sl.behind_front(px, py, depth)
    cand = edge > -40
    lasso = sl.SmartLasso(xyz[cand], edge[cand], behind[cand], sem[cand], group[cand], margin_px=40)

    def run(mode, snap=0.5, pos=(), neg=()):
        r = np.zeros(len(xyz), bool)
        r[cand] = lasso.solve(mode, snap, pos, neg)
        return r

    return xyz, part, cand, lasso, run


def _count(r, part, p):
    return int((r & (part == p)).sum())


def test_object_mode_takes_branch_not_trunk(solved):
    xyz, part, cand, lasso, run = solved
    r = run(sl.MODE_OBJECT)
    assert _count(r, part, 0) == 4000                     # whole branch, missed base included
    assert _count(r, part, 1) > 1300                      # its leaves
    assert _count(r, part, 2) == 0                        # not the trunk peeking through


def test_class_mode_takes_only_wood_of_the_branch(solved):
    xyz, part, cand, lasso, run = solved
    assert lasso.lasso_class == 1
    r = run(sl.MODE_CLASS)
    assert _count(r, part, 0) > 3900 and _count(r, part, 1) < 200 and _count(r, part, 2) == 0


def test_surface_mode_does_not_grow_past_the_lasso(solved):
    xyz, part, cand, lasso, run = solved
    r = run(sl.MODE_SURFACE)
    assert (r & (part == 0) & (xyz[:, 0] < 0.25)).sum() == 0
    assert _count(r, part, 0) > 2900


def test_refine_clicks(solved):
    xyz, part, cand, lasso, run = solved
    trunk_in = np.flatnonzero((part[cand] == 2))
    r = run(sl.MODE_OBJECT, pos=[lasso.vox_of_pt[trunk_in[len(trunk_in) // 2]]])
    assert _count(r, part, 2) > 100                       # "this too" brings the trunk part in
    leaf = np.flatnonzero(part[cand] == 1)
    base = run(sl.MODE_OBJECT)
    r = run(sl.MODE_OBJECT, neg=[lasso.vox_of_pt[leaf[0]]])
    assert _count(r, part, 1) < _count(base, part, 1)     # "not this" removes leaves around it


def test_snap_range_and_bad_mode(solved):
    *_, lasso, run = solved
    for snap in (0.0, 1.0):
        run(sl.MODE_OBJECT, snap)
    with pytest.raises(ValueError):
        lasso.solve("nope")


# ──────────────────────────────────────
# geometry helpers
# ──────────────────────────────────────

def test_rasterize_matches_ray_cast():
    import main
    rng = np.random.default_rng(3)
    ang = np.sort(rng.uniform(0, 2 * np.pi, 40))
    rad = rng.uniform(20, 60, 40)
    poly = np.c_[100 + rad * np.cos(ang), 80 + rad * np.sin(ang)]
    mask = sl.rasterize_polygon(poly, 200, 160)
    yy, xx = np.mgrid[0:160, 0:200]
    centres = np.c_[xx.ravel() + 0.5, yy.ravel() + 0.5]
    ref = main._points_in_polygon(centres, poly).reshape(160, 200)
    assert (mask != ref).sum() <= 4                       # only pixels exactly on an edge


def test_signed_distance_and_simplify():
    sq = np.array([[10, 10], [90, 10], [90, 90], [10, 90]], float)
    sd = sl.signed_distance_image(sq, 100, 100, scale=1.0)
    assert sd[50, 50] > 35 and sd[5, 5] < 0
    t = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    circle = np.c_[50 + 30 * np.cos(t), 50 + 30 * np.sin(t)]
    simple = sl.simplify_polygon(circle, tol=0.75)
    assert 10 < len(simple) < 100
    a = sl.rasterize_polygon(circle, 100, 100)
    b = sl.rasterize_polygon(simple, 100, 100)
    assert (a != b).sum() < 0.03 * a.sum()


def test_behind_front_ignores_one_stray_point():
    px = np.r_[np.full(99, 4.0), 4.0]
    py = np.full(100, 4.0)
    depth = np.r_[np.full(99, 5.0), 1.0]                  # one stray point 4 m in front
    b = sl.behind_front(px, py, depth)
    assert np.allclose(b[:99], 0.0)


# ──────────────────────────────────────
# scene: freehand stroke and refine clicks
# ──────────────────────────────────────

class _Ev:
    def __init__(self, pos, button=1, dragging=False, modifiers=()):
        self.pos = pos
        self.button = button
        self.is_dragging = dragging
        self.modifiers = modifiers


class _Mod:
    def __init__(self, name):
        self.name = name


@pytest.fixture
def scene_obj():
    from PyQt5.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from ui.scene import PointCloudScene
    got = {}
    sc = PointCloudScene(on_polygon_selected=lambda pts: got.setdefault("poly", pts))
    sc.on_refine_click = lambda pt, add: got.setdefault("refine", (pt, add))
    return sc, got


def test_freehand_stroke_closes_on_release(scene_obj):
    sc, got = scene_obj
    sc.start_polygon_selection()
    sc._on_mouse_press(_Ev([10, 10]))
    for i in range(1, 30):
        a = i / 30 * 2 * np.pi
        sc._on_mouse_move(_Ev([50 + 40 * np.cos(a), 50 + 40 * np.sin(a)], dragging=True))
    sc._on_mouse_release(_Ev([50, 10]))
    assert "poly" in got and len(got["poly"]) > 10
    assert not sc._polygon_mode


def test_vertex_clicks_still_need_right_click(scene_obj):
    sc, got = scene_obj
    sc.start_polygon_selection()
    for p in ([10, 10], [80, 10], [80, 80]):
        sc._on_mouse_press(_Ev(p))
        sc._on_mouse_release(_Ev(p))
    assert "poly" not in got and sc._polygon_mode
    sc._on_mouse_press(_Ev([0, 0], button=2))
    assert len(got["poly"]) == 3


def test_shift_click_is_a_refine_click(scene_obj):
    sc, got = scene_obj
    sc._on_mouse_press(_Ev([40, 40], button=2, modifiers=(_Mod("Shift"),)))
    sc._on_mouse_release(_Ev([41, 40], button=2, modifiers=(_Mod("Shift"),)))
    assert got["refine"] == ([41, 40], False)
