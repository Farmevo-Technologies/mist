"""
test_session.py
===============
作業状態（session/、docs/developer_guide.md §10）のテスト。

- project_store.write_session / load_session … 往復、壊れたファイル、書き込み途中の残骸
- TreeStore.export_view_snapshot / restore_view_state … 別の TreeStore（＝再起動後）で
  Hide・eye/lock・height_range・選択が同じ点に戻ること。世代が進んでもソースの Hide が
  残り、版が変わった個体のマスクは捨てられること
"""

from __future__ import annotations

import json

import numpy as np

from core import project_store as ps
from core.tree_store import POOL_SOURCE, POOL_TREE, TreeStore


# ──────────────────────────────────────
# project_store
# ──────────────────────────────────────

def test_session_roundtrip(tmp_path):
    masks = {"hide_src_1": np.array([True, False, True] * 7 + [False]),
             "sel_tree_3": np.array([False, True])}
    ps.write_session(tmp_path, {"rev": "r", "clean_exit": False}, masks)

    info, got = ps.load_session(tmp_path)
    assert info["rev"] == "r" and info["clean_exit"] is False
    assert set(got) == set(masks)
    for k, m in masks.items():
        assert got[k].dtype == bool
        np.testing.assert_array_equal(got[k], m)


def test_session_rewrite_leaves_one_masks_file(tmp_path):
    for i in range(3):
        ps.write_session(tmp_path, {"i": i}, {"hide_src_1": np.ones(5, dtype=bool)})
    files = sorted(p.name for p in ps.session_dir(tmp_path).iterdir())
    assert len([f for f in files if f.endswith(".npz")]) == 1
    assert ps.load_session(tmp_path)[0]["i"] == 2


def test_session_missing_or_broken_returns_none(tmp_path):
    assert ps.load_session(tmp_path) is None
    d = ps.session_dir(tmp_path)
    d.mkdir()
    (d / ps.SESSION_JSON_NAME).write_text("{not json", encoding="utf-8")
    assert ps.load_session(tmp_path) is None
    (d / ps.SESSION_JSON_NAME).write_text(json.dumps({"format": 999}), encoding="utf-8")
    assert ps.load_session(tmp_path) is None


def test_session_missing_masks_keeps_info(tmp_path):
    ps.write_session(tmp_path, {"rev": "r"}, {"hide_src_1": np.ones(3, dtype=bool)})
    for p in ps.session_dir(tmp_path).glob("*.npz"):
        p.unlink()
    info, masks = ps.load_session(tmp_path)
    assert info["rev"] == "r" and masks == {}


def test_session_interrupted_write_keeps_previous(tmp_path, monkeypatch):
    """masks を書いた後、session.json の置換前に落ちても前の組がそのまま読める。"""
    ps.write_session(tmp_path, {"n": 1}, {"hide_src_1": np.array([True, False])})

    def boom(*a, **k):
        raise OSError("crash")
    monkeypatch.setattr(ps, "_atomic_write_json", boom)
    try:
        ps.write_session(tmp_path, {"n": 2}, {"hide_src_1": np.array([False, True])})
    except OSError:
        pass
    monkeypatch.undo()

    info, masks = ps.load_session(tmp_path)
    assert info["n"] == 1
    np.testing.assert_array_equal(masks["hide_src_1"], [True, False])


def test_garbage_collection_ignores_session(built_project):
    ps.write_session(built_project.folder, {"x": 1}, {})
    TreeStore.open(built_project.folder)   # ゴミ回収が走る
    assert ps.load_session(built_project.folder)[0]["x"] == 1


# ──────────────────────────────────────
# TreeStore
# ──────────────────────────────────────

def _roundtrip(store: TreeStore, selected=None):
    """export → ディスク → 新しい TreeStore で同じプールをロード → restore。"""
    info, masks = store.export_view_snapshot(selected)
    ps.write_session(store.folder, info, masks)
    info, masks = ps.load_session(store.folder)
    fresh = TreeStore.open(store.folder)
    for e in info["sources"]:
        fresh.load_source(e["id"])
    for e in info["trees"]:
        fresh.load_tree(e["id"])
    sel, skipped = fresh.restore_view_state(info, masks)
    return fresh, sel, skipped


def _visible_xyz(store: TreeStore, key) -> np.ndarray:
    return store.pool_xyz(key)[store.view_state["visible_indices"].get(key, np.empty(0, int))]


def test_restore_hide_eye_lock_height(built_project):
    store = TreeStore.open(built_project.folder)
    store.load_source(1)
    store.load_source(2)
    store.load_tree(1)
    src1 = (POOL_SOURCE, 1)
    store.clip_by_indices_exclude({src1: np.array([0, 3]), (POOL_TREE, 1): np.array([1])})
    store.set_source_visible(2, False)
    store.set_tree_locked(1, True)
    store.set_height_range((-1.0, 1e9))

    fresh, sel, skipped = _roundtrip(store)

    assert skipped == [] and sel == {}
    assert fresh.view_state["source_visible"][2] is False
    assert fresh.view_state["tree_locked"][1] is True
    assert fresh.view_state["height_range"] == (-1.0, 1e9)
    for key in [src1, (POOL_SOURCE, 2), (POOL_TREE, 1)]:
        np.testing.assert_array_equal(_visible_xyz(fresh, key), _visible_xyz(store, key))
    assert set(fresh.view_state["selectable_indices"]) == {src1}


def test_restore_selection(built_project):
    store = TreeStore.open(built_project.folder)
    store.load_source(1)
    store.load_tree(2)
    key_s, key_t = (POOL_SOURCE, 1), (POOL_TREE, 2)
    selected = {key_s: np.zeros(store.pool_len(key_s), dtype=bool),
                key_t: np.array([True, False])}
    selected[key_s][[1, 4]] = True

    fresh, sel, _ = _roundtrip(store, selected)

    assert set(sel) == {key_s, key_t}
    np.testing.assert_array_equal(fresh.pool_xyz(key_s)[sel[key_s]],
                                  store.pool_xyz(key_s)[selected[key_s]])
    np.testing.assert_array_equal(sel[key_t], [True, False])


def test_source_hide_survives_new_generation(built_project):
    """スナップショットの後に別の点が個体へ移っても、ソースの Hide は同じ点に残る。"""
    store = TreeStore.open(built_project.folder)
    store.load_source(1)
    key = (POOL_SOURCE, 1)
    hidden_xyz = store.pool_xyz(key)[[2]]
    store.clip_by_indices_exclude({key: np.array([2])})
    info, masks = store.export_view_snapshot()

    store.create_tree("t", {key: np.array([0, 1])})  # 行0,1が抜け、世代が進む
    store.save()

    fresh = TreeStore.open(built_project.folder)
    fresh.load_source(1)
    _, skipped = fresh.restore_view_state(info, masks)
    assert skipped == []
    xyz = fresh.pool_xyz(key)
    hidden_rows = np.flatnonzero(~fresh.view_state["clip_mask"][key])
    np.testing.assert_array_equal(xyz[hidden_rows], hidden_xyz)


def test_changed_tree_mask_is_dropped(built_project):
    store = TreeStore.open(built_project.folder)
    store.load_tree(1)
    store.clip_by_indices_exclude({(POOL_TREE, 1): np.array([0])})
    info, masks = store.export_view_snapshot()

    store.create_tree("t", {(POOL_TREE, 1): np.array([3])})  # tree1 の版が変わる
    store.save()

    fresh = TreeStore.open(built_project.folder)
    fresh.load_tree(1)
    _, skipped = fresh.restore_view_state(info, masks)
    assert any("tree 1" in s for s in skipped)
    assert fresh.view_state["clip_mask"][(POOL_TREE, 1)].all()


def test_restore_skips_pools_not_loaded(built_project):
    store = TreeStore.open(built_project.folder)
    store.load_source(1)
    store.clip_by_indices_exclude({(POOL_SOURCE, 1): np.array([0])})
    info, masks = store.export_view_snapshot()

    fresh = TreeStore.open(built_project.folder)
    _, skipped = fresh.restore_view_state(info, masks)
    assert skipped == ["source 1 (not loaded)"]
    assert fresh.view_state["visible_indices"] == {}


def test_export_skips_untouched_masks_and_uses_cache(built_project):
    store = TreeStore.open(built_project.folder)
    store.load_source(1)
    _, masks = store.export_view_snapshot()
    assert masks == {}   # 全表示・未選択は書かない

    store.clip_by_indices_exclude({(POOL_SOURCE, 1): np.array([0])})
    _, m1 = store.export_view_snapshot()
    _, m2 = store.export_view_snapshot()
    assert m1["hide_src_1"] is m2["hide_src_1"]   # clip_mask が同じなら作り直さない
    assert len(m1["hide_src_1"]) == built_project.meta.sources[1].n_points

    store.unload_source(1)
    store.export_view_snapshot()
    assert store._snap_cache == {}   # アンロードしたプールの配列を抱え続けない
