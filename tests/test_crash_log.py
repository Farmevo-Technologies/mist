"""crash_log（配布版のログファイル・未処理例外の記録）のテスト。GUIは出さない。"""

from __future__ import annotations

import faulthandler
import sys
import threading

import pytest

import crash_log


@pytest.fixture
def restore(monkeypatch):
    """install() が書き換えるグローバル状態をテスト後に戻す。ダイアログの代わりに要約を集める。

    install() はテスト本体で呼ぶ（pytestの出力キャプチャはフェーズの境目で sys.stdout を
    差し戻すので、フィクスチャ内で差し替えても本体の print には効かない）。
    """
    for name in ("stdout", "stderr", "excepthook"):
        monkeypatch.setattr(sys, name, getattr(sys, name))
    monkeypatch.setattr(threading, "excepthook", threading.excepthook)
    shown = []
    monkeypatch.setattr(crash_log, "_show_error", shown.append)
    yield shown
    faulthandler.disable()
    if crash_log._log_file is not None:
        crash_log._log_file.close()
    monkeypatch.setattr(crash_log, "_log_file", None)
    monkeypatch.setattr(crash_log, "_log_path", None)


def test_install_writes_header_and_captures_print(restore, tmp_path):
    path = crash_log.install("9.9.9", folder=tmp_path)
    print("hello from print")
    sys.stdout.flush()
    text = path.read_text(encoding="utf-8")
    assert text.startswith("MIST 9.9.9")
    assert "hello from print" in text


def test_install_without_console_streams(restore, tmp_path, monkeypatch):
    """exeでは sys.stdout / sys.stderr が None。ログファイルそのものに差し替わる。"""
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", None)
    path = crash_log.install("9.9.9", folder=tmp_path)
    assert sys.stdout is crash_log._log_file
    print("no console")
    assert "no console" in path.read_text(encoding="utf-8")


def test_excepthook_logs_traceback_and_notifies(restore, tmp_path):
    shown = restore
    path = crash_log.install("9.9.9", folder=tmp_path)
    try:
        raise ValueError("boom")
    except ValueError:
        sys.excepthook(*sys.exc_info())

    text = path.read_text(encoding="utf-8")
    assert "Unhandled exception" in text
    assert "ValueError: boom" in text
    assert "test_excepthook_logs_traceback_and_notifies" in text  # スタックも残る
    assert shown == ["ValueError: boom"]


def test_thread_exception_is_logged_without_dialog(restore, tmp_path):
    shown = restore
    path = crash_log.install("9.9.9", folder=tmp_path)

    def _fail():
        raise RuntimeError("in thread")

    t = threading.Thread(target=_fail, name="worker")
    t.start()
    t.join()

    text = path.read_text(encoding="utf-8")
    assert "thread worker" in text
    assert "RuntimeError: in thread" in text
    assert shown == []


def test_prune_logs_keeps_newest(tmp_path):
    for i in range(5):
        (tmp_path / f"mist-20260101-00000{i}.log").write_text("x")
    (tmp_path / "other.txt").write_text("keep me")

    crash_log.prune_logs(tmp_path, keep=2)

    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "mist-20260101-000003.log", "mist-20260101-000004.log", "other.txt",
    ]


class _Exited(Exception):
    """os._exit の代わりに投げる（テストのプロセスを終わらせない）。"""


class _FakeMessageBox:
    """QMessageBox の代わり。exec_ で止まらず、出した本文を記録する。"""
    Critical = ActionRole = Close = 0
    shown: list[str] = []

    def __init__(self, icon, title, text):
        _FakeMessageBox.shown.append(text)

    def addButton(self, *args):
        return object()

    def exec_(self):
        return 0

    def clickedButton(self):
        return None


@pytest.fixture
def dialogs(monkeypatch):
    """_show_error の出口（Win32メッセージボックス・os._exit・QMessageBox）を差し替える。"""
    native = []
    if sys.platform == "win32":
        import ctypes
        monkeypatch.setattr(ctypes.windll.user32, "MessageBoxW",
                            lambda hwnd, text, title, flags: native.append(text))

    def _exit(code):
        raise _Exited(code)

    monkeypatch.setattr(crash_log.os, "_exit", _exit)
    import PyQt5.QtWidgets
    monkeypatch.setattr(PyQt5.QtWidgets, "QMessageBox", _FakeMessageBox)
    monkeypatch.setattr(_FakeMessageBox, "shown", [])
    monkeypatch.setattr(crash_log, "_started", False)
    # 前のテストが閉じたログファイルが残っていることがある（ログ無しで動かす）
    monkeypatch.setattr(crash_log, "_log_file", None)
    monkeypatch.setattr(crash_log, "_log_path", None)
    return native


def test_error_before_started_exits_as_startup_failure(dialogs):
    """メイン窓が出る前の失敗は、QApplication の有無によらず「起動できない」で終える。"""
    with pytest.raises(_Exited):
        crash_log._show_error("ImportError: boom")
    assert _FakeMessageBox.shown == []
    if sys.platform == "win32":
        assert len(dialogs) == 1
        assert "MIST could not start." in dialogs[0]
        assert "ImportError: boom" in dialogs[0]


def test_error_after_started_shows_dialog_and_continues(dialogs):
    crash_log.mark_started()
    crash_log._show_error("ValueError: boom")  # 終了しない
    assert dialogs == []
    assert len(_FakeMessageBox.shown) == 1
    assert "An unexpected error occurred." in _FakeMessageBox.shown[0]
    assert "ValueError: boom" in _FakeMessageBox.shown[0]
