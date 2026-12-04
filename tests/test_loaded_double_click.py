"""LoadedTreeView.mouseDoubleClickEvent が2回目の押下を mousePressEvent へ回すことの確認。

Qt標準のダブルクリック処理は選択解除の直後の押下を飲んでしまう（ui/loaded_tree.py の
docstring 参照）。偽 self に unbound メソッドを束ねて呼ぶだけなので、QApplication は立てない。
"""

from __future__ import annotations

from ui.loaded_tree import LoadedTreeView


class _FakeView:
    def __init__(self):
        self.pressed = []

    def mousePressEvent(self, event):
        self.pressed.append(event)


def test_double_click_is_forwarded_as_press():
    view = _FakeView()
    event = object()
    LoadedTreeView.mouseDoubleClickEvent(view, event)
    assert view.pressed == [event]
