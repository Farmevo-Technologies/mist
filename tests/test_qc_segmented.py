"""
test_qc_segmented.py
====================
QC of segmented clouds: PLY/PCD reading, import as one tree per instance, semantic
classes (load, edit, save, reopen), assign / unassign / merge, labelled export and the
depth-limited polygon selection.
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np
import pytest

from core import cloud_io
from core import labelled_export as lx
from core import project_store as ps
from core.semantic import FOLIAGE, GROUND, UNLABELLED, WOOD, normalise_semantic, semantic_rgba
from core.tree_store import POOL_SOURCE, POOL_TREE, ImportSpec, TreeStore


# ──────────────────────────────────────
# synthetic clouds
# ──────────────────────────────────────

def _cloud(n=60, seed=0):
    rng = np.random.default_rng(seed)
    xyz = rng.uniform(0, 10, size=(n, 3))
    inst = np.repeat([-1, 0, 3, 7], n // 4).astype(np.int32)       # -1 and 0 both present
    sem = np.tile([0, 1, 2], n // 3).astype(np.int32)
    return xyz, inst, sem


def _write_ply(path, xyz, inst, sem, fmt="binary_little_endian"):
    n = len(xyz)
    head = (f"ply\nformat {fmt} 1.0\ncomment test\n"
            f"element vertex {n}\nproperty double x\nproperty double y\nproperty double z\n"
            "property int instance_pred\nproperty int semantic_pred\nend_header\n")
    with open(path, "wb") as f:
        f.write(head.encode())
        if fmt == "ascii":
            for p, i, s in zip(xyz, inst, sem):
                f.write(f"{float(p[0])!r} {float(p[1])!r} {float(p[2])!r} {i} {s}\n".encode())
        else:
            o = "<" if fmt == "binary_little_endian" else ">"
            dt = np.dtype([("x", o + "f8"), ("y", o + "f8"), ("z", o + "f8"),
                           ("instance_pred", o + "i4"), ("semantic_pred", o + "i4")])
            rec = np.empty(n, dtype=dt)
            rec["x"], rec["y"], rec["z"] = xyz.T
            rec["instance_pred"], rec["semantic_pred"] = inst, sem
            f.write(rec.tobytes())


def _lzf_literal(data: bytes) -> bytes:
    """Minimal LZF encoder: literal runs only (valid input for any LZF decoder)."""
    out = bytearray()
    for s in range(0, len(data), 32):
        run = data[s:s + 32]
        out.append(len(run) - 1)
        out += run
    return bytes(out)


def _write_pcd(path, xyz, inst, sem, data="binary"):
    n = len(xyz)
    head = ("# .PCD v0.7\nVERSION 0.7\nFIELDS x y z instance_pred semantic_pred\n"
            "SIZE 4 4 4 4 4\nTYPE F F F I I\nCOUNT 1 1 1 1 1\n"
            f"WIDTH {n}\nHEIGHT 1\nVIEWPOINT 0 0 0 1 0 0 0\nPOINTS {n}\nDATA {data}\n")
    cols = [xyz[:, 0].astype("<f4"), xyz[:, 1].astype("<f4"), xyz[:, 2].astype("<f4"),
            inst.astype("<i4"), sem.astype("<i4")]
    with open(path, "wb") as f:
        f.write(head.encode())
        if data == "ascii":
            for k in range(n):
                f.write(" ".join(repr(float(c[k])) if c.dtype.kind == "f" else str(int(c[k]))
                                 for c in cols).encode() + b"\n")
        elif data == "binary":
            dt = np.dtype([(str(i), c.dtype) for i, c in enumerate(cols)])
            rec = np.empty(n, dtype=dt)
            for i, c in enumerate(cols):
                rec[str(i)] = c
            f.write(rec.tobytes())
        else:  # binary_compressed: column-major, LZF
            raw = b"".join(c.tobytes() for c in cols)
            comp = _lzf_literal(raw)
            f.write(struct.pack("<II", len(comp), len(raw)))
            f.write(comp)


def _read_all(path, fields):
    parts = list(cloud_io.read_chunks(path, fields, chunk=17))
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


# ──────────────────────────────────────
# cloud_io
# ──────────────────────────────────────

@pytest.mark.parametrize("fmt", ["ascii", "binary_little_endian", "binary_big_endian"])
def test_ply_roundtrip(tmp_path, fmt):
    xyz, inst, sem = _cloud()
    p = tmp_path / "c.ply"
    _write_ply(p, xyz, inst, sem, fmt)
    h = cloud_io.probe(p)
    assert h.n_points == len(xyz)
    assert cloud_io.detect_instance_field(h.fields) == "instance_pred"
    assert cloud_io.detect_semantic_field(h.fields) == "semantic_pred"
    got = _read_all(p, ["instance_pred", "semantic_pred"])
    np.testing.assert_allclose(np.c_[got["x"], got["y"], got["z"]], xyz)
    np.testing.assert_array_equal(got["instance_pred"], inst)
    np.testing.assert_array_equal(got["semantic_pred"], sem)
    assert cloud_io.has_negative(p, "instance_pred")


@pytest.mark.parametrize("data", ["ascii", "binary", "binary_compressed"])
def test_pcd_roundtrip(tmp_path, data):
    xyz, inst, sem = _cloud()
    p = tmp_path / "c.pcd"
    _write_pcd(p, xyz, inst, sem, data)
    assert cloud_io.probe(p).n_points == len(xyz)
    got = _read_all(p, ["instance_pred", "semantic_pred"])
    np.testing.assert_allclose(np.c_[got["x"], got["y"], got["z"]], xyz.astype(np.float32))
    np.testing.assert_array_equal(got["instance_pred"], inst)
    np.testing.assert_array_equal(got["semantic_pred"], sem)


def test_lzf_back_reference():
    # literal "abc" then a back-reference copying 6 bytes from distance 3 -> "abcabcabc"
    data = bytes([2]) + b"abc" + bytes([(4 << 5) | 0, 2])
    assert cloud_io.lzf_decompress(data, 9) == b"abcabcabc"


def test_missing_field_is_an_error(tmp_path):
    xyz, inst, sem = _cloud()
    p = tmp_path / "c.ply"
    _write_ply(p, xyz, inst, sem)
    with pytest.raises(cloud_io.CloudFormatError):
        list(cloud_io.read_chunks(p, ["nope"]))


def test_normalise_semantic_and_colors():
    s = normalise_semantic(np.array([0, 1, 2, 5, -3, -1]))
    np.testing.assert_array_equal(s, [0, 1, 2, -1, -1, -1])
    assert semantic_rgba(s).shape == (6, 4)


# ──────────────────────────────────────
# import as trees
# ──────────────────────────────────────

@pytest.fixture
def imported(tmp_path):
    xyz, inst, sem = _cloud()
    p = tmp_path / "plot.ply"
    _write_ply(p, xyz, inst, sem)
    store = TreeStore.open(tmp_path / "proj")
    sids, tids = store.import_point_clouds(
        [ImportSpec(p, "instance_pred", "semantic_pred", zero_is_unassigned=False)])
    return store, sids[0], tids, xyz, inst, sem


def test_import_one_tree_per_instance(imported):
    store, sid, tids, xyz, inst, sem = imported
    assert {store.meta.trees[t].instance_id for t in tids} == {0, 3, 7}
    src = store.meta.sources[sid]
    assert src.has_semantic and src.unassigned_id == -1
    assert src.n_assigned == int(np.count_nonzero(inst >= 0))
    assert not store.has_unsaved_changes()
    assert ps.check_refs(store.folder, store.meta) == []

    store.load_source(sid)
    pool = store.loaded_sources[sid]
    np.testing.assert_array_equal(pool.local_id, np.flatnonzero(inst < 0))
    np.testing.assert_array_equal(pool.semantic, sem[pool.local_id])
    for t in tids:
        store.load_tree(t)
        tp = store.loaded_trees[t]
        np.testing.assert_array_equal(inst[tp.local_id], store.meta.trees[t].instance_id)
        np.testing.assert_allclose(tp.xyz, xyz[tp.local_id])
        np.testing.assert_array_equal(tp.semantic, sem[tp.local_id])


def test_import_zero_unassigned_default(tmp_path):
    xyz, inst, sem = _cloud()
    inst[inst < 0] = 0                                  # no negative ids: 0 = unassigned
    p = tmp_path / "plot.ply"
    _write_ply(p, xyz, inst, sem)
    store = TreeStore.open(tmp_path / "proj")
    sids, tids = store.import_point_clouds([ImportSpec(p, "instance_pred", "semantic_pred")])
    assert sorted(store.meta.trees[t].instance_id for t in tids) == [3, 7]
    assert store.meta.sources[sids[0]].unassigned_id == 0


def test_import_without_labels_is_plain_source(tmp_path):
    xyz, inst, sem = _cloud()
    p = tmp_path / "plot.pcd"
    _write_pcd(p, xyz, inst, sem)
    store = TreeStore.open(tmp_path / "proj")
    sids, tids = store.import_point_clouds([ImportSpec(p)])
    assert tids == [] and store.meta.sources[sids[0]].n_assigned == 0
    store.load_source(sids[0])
    assert (store.loaded_sources[sids[0]].semantic == UNLABELLED).all()


def test_import_failure_rolls_back(tmp_path):
    xyz, inst, sem = _cloud()
    good = tmp_path / "a.ply"
    _write_ply(good, xyz, inst, sem)
    bad = tmp_path / "b.ply"
    bad.write_bytes(b"not a ply")
    store = TreeStore.open(tmp_path / "proj")
    rev = store.meta.rev
    with pytest.raises(Exception):
        store.import_point_clouds([ImportSpec(good, "instance_pred"), ImportSpec(bad)])
    assert store.meta.sources == {} and store.meta.trees == {} and store.meta.rev == rev


# ──────────────────────────────────────
# semantic editing
# ──────────────────────────────────────

def test_set_semantic_saved_and_reopened(imported):
    store, sid, tids, xyz, inst, sem = imported
    t = tids[0]
    store.load_tree(t)
    store.load_source(sid)
    store.set_semantic({(POOL_TREE, t): np.arange(3), (POOL_SOURCE, sid): np.arange(2)}, WOOD)
    edited = np.r_[store.loaded_trees[t].local_id[:3], store.loaded_sources[sid].local_id[:2]]
    assert store.has_unsaved_changes()
    store.save()

    again = TreeStore.open(store.folder)
    sem_disk = np.asarray(ps.load_source_semantic(again.folder, again.meta, sid))
    expect = sem.copy()
    expect[edited] = WOOD
    np.testing.assert_array_equal(sem_disk, expect)
    # assignment carried forward unchanged into the new version directory
    np.testing.assert_array_equal(
        np.asarray(ps.load_source_assignment(again.folder, again.meta, sid)),
        np.asarray(ps.load_source_assignment(store.folder, store.meta, sid)))
    assert ps.check_refs(again.folder, again.meta) == []


def test_pending_semantic_applies_on_later_load(imported):
    store, sid, tids, *_ = imported
    t = tids[0]
    store.load_tree(t)
    store.set_semantic({(POOL_TREE, t): np.arange(len(store.loaded_trees[t].xyz))}, FOLIAGE)
    lids = store.loaded_trees[t].local_id.copy()
    # unassign: the points go back to the (unloaded) source with their new class
    store.unassign_points({(POOL_TREE, t): np.arange(len(lids))})
    store.load_source(sid)
    pool = store.loaded_sources[sid]
    assert (pool.semantic[np.isin(pool.local_id, lids)] == FOLIAGE).all()


def test_semantic_filter_hides_classes(imported):
    store, sid, tids, xyz, inst, sem = imported
    store.load_source(sid)
    n_all = len(store.view_state["visible_indices"][(POOL_SOURCE, sid)])
    store.set_semantic_visible(GROUND, False)
    rows = store.view_state["visible_indices"][(POOL_SOURCE, sid)]
    assert len(rows) < n_all
    assert (store.loaded_sources[sid].semantic[rows] != GROUND).all()
    store.set_semantic_visible(GROUND, True)
    assert len(store.view_state["visible_indices"][(POOL_SOURCE, sid)]) == n_all


# ──────────────────────────────────────
# assign / unassign / merge / split
# ──────────────────────────────────────

def _assignment(store, sid):
    return np.asarray(ps.load_source_assignment(store.folder, store.meta, sid))


def test_merge_trees(imported):
    store, sid, tids, xyz, inst, sem = imported
    a, b = tids[0], tids[1]
    n = store.meta.trees[a].n_points + store.meta.trees[b].n_points
    moved = store.merge_trees(a, [b])
    store.save()
    assert moved == n - store.meta.trees[a].n_points + moved
    assert b not in store.meta.trees and store.meta.trees[a].n_points == n
    asg = _assignment(store, sid)
    assert (asg == b).sum() == 0 and (asg == a).sum() == n
    tp = store.loaded_trees[a]
    np.testing.assert_array_equal(tp.semantic, sem[tp.local_id])
    assert ps.check_refs(store.folder, store.meta) == []


def test_split_assign_unassign(imported):
    store, sid, tids, xyz, inst, sem = imported
    a, b = tids[0], tids[1]
    store.load_tree(a)
    store.load_tree(b)
    store.load_source(sid)
    n_a = len(store.loaded_trees[a].xyz)

    new = store.create_tree("split", {(POOL_TREE, a): np.arange(4)})        # split
    store.save()
    assert store.meta.trees[a].n_points == n_a - 4 and store.meta.trees[new].n_points == 4

    store.assign_to_tree(b, {(POOL_TREE, new): np.arange(2), (POOL_SOURCE, sid): np.arange(3)})
    store.save()
    assert store.meta.trees[new].n_points == 2
    asg = _assignment(store, sid)
    assert (asg == b).sum() == store.meta.trees[b].n_points

    n_src = len(store.loaded_sources[sid].xyz)
    store.unassign_points({(POOL_TREE, b): np.arange(5)})
    store.save()
    assert len(store.loaded_sources[sid].xyz) == n_src + 5
    assert store.meta.sources[sid].n_assigned == int(np.count_nonzero(_assignment(store, sid)))
    # every point is in exactly one pool
    total = len(store.loaded_sources[sid].xyz) + sum(len(p.xyz) for p in store.loaded_trees.values())
    assert total == len(xyz) - sum(store.meta.trees[t].n_points for t in store.meta.trees
                                   if t not in store.loaded_trees)


# ──────────────────────────────────────
# labelled export
# ──────────────────────────────────────

@pytest.mark.parametrize("ext", [".ply", ".las"])
def test_labelled_export_roundtrip(imported, tmp_path, ext):
    store, sid, tids, xyz, inst, sem = imported
    a, b = tids[0], tids[1]
    store.merge_trees(a, [b])
    store.save()
    instance, semantic = lx.source_labels(store.folder, store.meta, sid)
    out = lx.write_labelled(tmp_path / f"out{ext}", np.asarray(
        ps.load_source_xyz(store.folder, sid)), instance, semantic)
    got = _read_all(out, ["instance_pred", "semantic_pred"])
    np.testing.assert_allclose(np.c_[got["x"], got["y"], got["z"]], xyz, atol=1e-3)
    iid_a = store.meta.trees[a].instance_id
    expect = inst.copy()
    expect[inst == 3] = iid_a          # tree b (instance 3) merged into a (instance 0)
    assert iid_a == 0                  # 0 is a real instance here (-1 = unassigned)
    np.testing.assert_array_equal(got["instance_pred"], expect)
    np.testing.assert_array_equal(got["semantic_pred"], sem)


def test_instance_labels_fresh_ids():
    cat = ps.Catalog.__new__(ps.Catalog)
    bb = ((0.0, 0.0, 0.0), (1.0, 1.0, 1.0))
    cat.trees = {
        1: ps.TreeEntry(name="a", ref="r", n_points=1, sources={}, bbox=bb, instance_id=5),
        2: ps.TreeEntry(name="b", ref="r", n_points=1, sources={}, bbox=bb, instance_id=None),
        3: ps.TreeEntry(name="c", ref="r", n_points=1, sources={}, bbox=bb, instance_id=5),
    }
    assert lx.instance_labels(cat) == {1: 5, 2: 6, 3: 7}
    # the source's unassigned id is never given to a tree
    assert lx.instance_labels(cat, reserved={5}) == {1: 6, 2: 7, 3: 8}


# ──────────────────────────────────────
# depth-limited polygon selection
# ──────────────────────────────────────

def test_select_in_polygon_depth():
    import main
    # camera looking down -z: w = -z + 10 (scaled by 2), screen x,y = x,y
    M = np.zeros((4, 4))
    M[0, 0] = M[1, 1] = 1.0
    M[2, 3] = -2.0
    M[3, 3] = 20.0
    xyz = np.array([[0.5, 0.5, 9.0], [0.5, 0.5, 5.0], [0.5, 0.5, 0.0], [5.0, 5.0, 9.0]])
    # x,y are divided by w, so pick a polygon around the projected points
    poly = np.array([[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]])
    inside, depth = main._select_in_polygon(xyz, np.arange(4), M, poly, with_depth=True)
    np.testing.assert_array_equal(inside, [True, True, True, False])
    np.testing.assert_allclose(depth[:3], [1.0, 5.0, 10.0])
    assert np.isnan(depth[3])


# ──────────────────────────────────────
# tree emphasis (selection / hover / neighbours)
# ──────────────────────────────────────

def test_styled_rgb_brightens_without_going_white():
    import main
    base = [0.2, 0.4, 0.6]
    sel = main._styled_rgb(base, main.STYLE_SEL)
    hov = main._styled_rgb(base, main.STYLE_HOVER)
    assert all(b < h < s_ < 1.0 for b, h, s_ in zip(base, hov, sel))
    assert sel != [1.0, 1.0, 1.0]
    assert main._styled_rgb(base, None) == base
    # selected semantic classes stay distinguishable
    lut = main._SEM_LUTS[main.STYLE_SEL]
    assert len({tuple(r) for r in lut[:, :3].round(3)}) == len(lut)


def test_pool_style_priority():
    import main

    class _S:
        source_colors = {1: [0.5, 0.5, 0.5]}
        tree_colors = {t: [0.2, 0.3, 0.4] for t in (1, 2, 3, 4)}

    class _A:
        store = _S()
        _highlighted_source_id = None
        _highlighted_tree_id = 1
        _tree_sel = [1, 2]
        _hover_tree = 2
        _neighbours = {2, 3}

    styles = {t: main._pool_style(_A, (POOL_TREE, t))[1] for t in (1, 2, 3, 4)}
    assert styles == {1: main.STYLE_SEL, 2: main.STYLE_SEL, 3: main.STYLE_DIM, 4: None}
    _A._tree_sel = [1]
    assert main._pool_style(_A, (POOL_TREE, 2))[1] == main.STYLE_HOVER
