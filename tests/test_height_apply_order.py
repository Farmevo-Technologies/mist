"""Height ClipのApply/Resetで、古い点群が一瞬描かれないことの確認。

Apply/Resetは「storeへ適用して描画 → Editを畳む」の順に発火し、Edit終了側
（`MistApp._on_height_edit_toggled(False)`）は、すでに通常描画へ戻っていれば描き直さない。
逆順だとEdit終了の再描画が旧height_rangeで走り、適用が終わるまで古い点群が残って見える。

ダミーのselfに unbound メソッドを束ねて呼ぶだけなので、QApplication/GLは起動しない
（tests/test_scene_flush.py と同じ手口）。
"""

from __future__ import annotations

import types

import main
from ui.left_panel import LeftPanel


class _Sig:
    def __init__(self, log: list, name: str):
        self._log = log
        self._name = name

    def emit(self, *args):
        self._log.append((self._name, args))


class _FakeBar:
    def values(self):
        return (1.0, 5.0)


def _make_panel() -> tuple[object, list]:
    log: list = []

    class _DummyPanel:
        pass

    p = _DummyPanel()
    p._height_edit = True
    p._applied_range = None
    p._z_bounds = (0.0, 10.0)
    p._bar = _FakeBar()
    p.sig_height_range_changed = _Sig(log, "changed")
    p.sig_height_range_reset = _Sig(log, "reset")
    p.sig_height_edit_toggled = _Sig(log, "toggled")
    p._apply_height_edit_state = lambda: None
    p.set_height_bounds = lambda *a, **k: None
    p._end_height_edit = types.MethodType(LeftPanel._end_height_edit, p)
    return p, log


def test_apply_emits_range_before_ending_edit():
    p, log = _make_panel()
    LeftPanel._on_height_apply_clicked(p)
    assert log == [("changed", (1.0, 5.0)), ("toggled", (False,))]
    assert p._height_edit is False


def test_reset_emits_reset_before_ending_edit():
    p, log = _make_panel()
    LeftPanel._on_height_reset_clicked(p)
    assert log == [("reset", ()), ("toggled", (False,))]


class _FakeScene:
    def end_overlay_interaction(self):
        pass

    def hide_height_clip_preview(self):
        pass


def _make_app(height_edit_range) -> object:
    class _DummyApp:
        pass

    app = _DummyApp()
    app.scene = _FakeScene()
    app._clip_xy_bounds = (0.0, 1.0, 0.0, 1.0)
    app._height_edit_range = height_edit_range
    app._draw_cache = {"x": None}
    app.redraws = 0

    def _redraw():
        app.redraws += 1

    app._redraw = _redraw
    return app


def test_edit_end_after_apply_does_not_redraw():
    app = _make_app(None)  # Apply/Resetが先に通常描画を済ませた状態
    main.MistApp._on_height_edit_toggled(app, False)
    assert app.redraws == 0
    assert app._clip_xy_bounds is None


def test_edit_end_on_cancel_redraws():
    app = _make_app((1.0, 5.0))  # Cancel/Esc: Edit描画のまま来る
    main.MistApp._on_height_edit_toggled(app, False)
    assert app.redraws == 1
    assert app._height_edit_range is None
    assert app._draw_cache == {}
