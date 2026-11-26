"""
test_scene_depth_mask_reset.py
===============================
`PointCloudScene._restore_depth_mask` が `glDepthMask(True)` を1回だけ積むことの確認。

高さクリップの板は `depth_mask=False` で描かれるため、戻さないと次フレームの
glClear が深度バッファを消せず黒い残像が出る。`_restore_depth_mask` は
`canvas.events.draw` に `position='first'` で繋がり、毎フレームのクリアより前に走る。

キャンバスも `QApplication` も作らず、偽 self に束ねて呼ぶ。
"""

from __future__ import annotations

import pytest

from ui.scene import PointCloudScene


class _FakeContext:
    """`GLContext.set_state` を GLIR コマンドの記録に置き換えた偽物。"""

    def __init__(self):
        self.commands: list[tuple] = []

    def set_state(self, depth_mask: bool):
        self.commands.append(("FUNC", "glDepthMask", bool(depth_mask)))


class _FakeCanvas:
    def __init__(self):
        self.context = _FakeContext()


class _FakeSelf:
    def __init__(self):
        self.canvas = _FakeCanvas()


@pytest.mark.parametrize("kwargs", [{}, {"event": None}])
def test_restore_depth_mask_queues_depth_mask_true_once(kwargs):
    fake_self = _FakeSelf()

    PointCloudScene._restore_depth_mask(fake_self, **kwargs)

    assert fake_self.canvas.context.commands == [("FUNC", "glDepthMask", True)]
