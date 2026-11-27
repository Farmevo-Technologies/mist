"""操作中ダイアログ（`MistApp._show_busy`）の破棄と、GDI/USER ハンドル数のログのテスト。

`_show_busy` は操作のたびに親付きの `QProgressDialog` を作る。`close()` は隠すだけなので
`WA_DeleteOnClose` が無いと窓が溜まり続け、Windows の GDI/USER ハンドル上限（各10,000）に
達して描画不能のまま落ちる（数千回の選択・Hide で再現した不具合）。

`QProgressDialog` を偽物に差し替えて偽 self に束ねて呼ぶので、QApplication は立てない。
"""

from __future__ import annotations

import sys

import pytest

import crash_log
import main
from PyQt5.QtCore import Qt


class _FakeProgressDialog:
    instances: list["_FakeProgressDialog"] = []

    def __init__(self, message, cancel_text, minimum, maximum, parent):
        self.parent = parent
        self.attributes: dict = {}
        self.calls: list[str] = []
        _FakeProgressDialog.instances.append(self)

    def setAttribute(self, attr, on=True):
        self.attributes[attr] = on

    def __getattr__(self, name):
        # setWindowTitle / setWindowModality / setMinimumDuration / setCancelButton / show
        def _record(*_args, **_kwargs):
            self.calls.append(name)
        return _record


def test_show_busy_deletes_dialog_on_close(monkeypatch):
    _FakeProgressDialog.instances = []
    monkeypatch.setattr(main, "QProgressDialog", _FakeProgressDialog)
    monkeypatch.setattr(main.QApplication, "processEvents", staticmethod(lambda *a: None))

    class _DummyApp:
        def _dialog_parent(self):
            return "parent"

    dlg = main.MistApp._show_busy(_DummyApp(), "Working...")

    assert dlg is _FakeProgressDialog.instances[0]
    assert dlg.attributes.get(Qt.WA_DeleteOnClose) is True
    assert "show" in dlg.calls


def test_log_gui_resources_writes_only_on_change(monkeypatch, capsys):
    values = iter([(10, 20), (10, 20), (12, 23)])
    monkeypatch.setattr(crash_log, "gui_resources", lambda: next(values))
    monkeypatch.setattr(crash_log, "_last_gui_resources", None)

    for _ in range(3):
        crash_log.log_gui_resources()

    lines = capsys.readouterr().out.splitlines()
    assert lines == ["[GUI] GDI=10  USER=20", "[GUI] GDI=12  USER=23"]


def test_log_gui_resources_silent_when_unavailable(monkeypatch, capsys):
    monkeypatch.setattr(crash_log, "gui_resources", lambda: None)
    monkeypatch.setattr(crash_log, "_last_gui_resources", None)

    crash_log.log_gui_resources()

    assert capsys.readouterr().out == ""


@pytest.mark.skipif(sys.platform != "win32", reason="GetGuiResources は Windows のみ")
def test_gui_resources_reads_real_counts():
    # 取得経路（ctypes の型指定）が例外にならず数を返すことだけを確かめる。窓の無いテスト
    # プロセスでは本当に 0 もあり得るので、値の大きさは見ない
    res = crash_log.gui_resources()
    assert res is not None
    gdi, user = res
    assert gdi >= 0 and user >= 0
