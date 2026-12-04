"""
crash_log.py
============
起動ごとのログファイルと、落ちたときの原因の記録。

配布版（PyInstallerのexe）にはコンソールが無く、`sys.stdout`/`sys.stderr` が None に
なるため、そのままでは print もトレースバックもどこにも残らない。起動直後に
`install()` を呼ぶと、以下をすべて1つのログファイルへ集める（docs/distribution.md）。

  - print / 標準エラー出力（開発時はコンソールにも従来どおり出す）
  - 未処理例外のトレースバック（メインスレッド・別スレッド）
  - ネイティブクラッシュ（OpenGLドライバ等）のPythonスタック（faulthandler）
  - Qtの警告メッセージ
  - GDI/USER ハンドル数の推移（窓の破棄漏れによる枯渇の切り分け用）

ログは `%LOCALAPPDATA%\\MIST\\logs\\mist-YYYYmmdd-HHMMSS.log`（起動ごとに1つ、新しい順に
LOG_KEEP 個だけ残す）。

関数一覧：
──────────────────────────────────────
log_dir          ：　ログフォルダのパス
install          ：　ログファイルを開き、出力の差し替えと各フックを仕掛ける。ログのパスを返す
install_qt       ：　Qtの警告をログへ流す（PyQt5のimport後に呼ぶ）
mark_started     ：　メイン窓が出たことを記録する。以後の未処理例外は起動失敗として終了しない
log_gl_info      ：　3Dビューの OpenGL の種類・版をログへ書く
gui_resources    ：　このプロセスの GDI/USER ハンドル数（Windows以外は None）
log_gui_resources：　GDI/USER ハンドル数を、前回から変わっていればログへ書く
prune_logs       ：　古いログを消して新しい keep 個だけ残す
"""

from __future__ import annotations

import faulthandler
import os
import platform
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path

LOG_KEEP = 10
GUI_RESOURCE_LOG_MS = 60_000   # log_gui_resources を呼ぶ間隔（main.py のタイマー）
_LOG_PREFIX = "mist-"

_log_file = None      # install() が開いたログファイル（閉じずにプロセス終了まで持つ）
_log_path: Path | None = None
_in_hook = False      # ダイアログ表示中に再び例外が出たときの再入防止
_started = False      # mark_started() 済み（メイン窓が出た）か。前なら起動失敗として終える
_last_gui_resources: tuple[int, int] | None = None   # 直前に書いた (GDI, USER)


def log_dir() -> Path:
    """ログフォルダ。LOCALAPPDATA が無い環境（Windows以外）はホーム直下。"""
    base = os.environ.get("LOCALAPPDATA")
    root = Path(base) if base else Path.home() / ".local" / "share"
    return root / "MIST" / "logs"


def prune_logs(folder: Path, keep: int = LOG_KEEP) -> None:
    """`mist-*.log` を名前（=起動時刻）の新しい順に keep 個だけ残す。"""
    logs = sorted(folder.glob(f"{_LOG_PREFIX}*.log"), reverse=True)
    for old in logs[keep:]:
        try:
            old.unlink()
        except OSError:
            pass  # 別に起動中のMISTが開いているログは消せない。次回に回す


class _Tee:
    """書き込みを複数のストリームへ流す（開発時のコンソール＋ログファイル）。"""

    def __init__(self, *streams):
        self._streams = streams

    def write(self, text):
        for s in self._streams:
            s.write(text)
        return len(text)

    def flush(self):
        for s in self._streams:
            s.flush()

    def isatty(self):
        return False


def install(app_version: str, folder: Path | None = None) -> Path:
    """ログファイルを開き、標準出力の差し替え・例外フック・faulthandler を仕掛ける。"""
    global _log_file, _log_path
    folder = folder or log_dir()
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{_LOG_PREFIX}{datetime.now():%Y%m%d-%H%M%S}.log"
    # 行バッファリング：強制終了されても直前の行までは残る
    _log_file = open(path, "a", encoding="utf-8", buffering=1, errors="backslashreplace")
    _log_path = path
    prune_logs(folder)

    # exeでは None。開発時はコンソールにも出し続ける
    sys.stdout = _Tee(sys.stdout, _log_file) if sys.stdout is not None else _log_file
    sys.stderr = _Tee(sys.stderr, _log_file) if sys.stderr is not None else _log_file

    faulthandler.enable(file=_log_file)
    sys.excepthook = _excepthook
    threading.excepthook = _thread_excepthook

    _log_file.write(
        f"MIST {app_version}  started {datetime.now():%Y-%m-%d %H:%M:%S}\n"
        f"  OS: {platform.platform()}  ({platform.machine()})\n"
        f"  Python: {sys.version.split()[0]}  frozen={getattr(sys, 'frozen', False)}\n"
        f"  Executable: {sys.executable}\n"
        f"  Args: {sys.argv[1:]}\n"
    )
    return path


def install_qt() -> None:
    """Qtの警告（qWarning等）をログへ流す。既定ではコンソールにしか出ない。"""
    from PyQt5.QtCore import qInstallMessageHandler

    def _handler(mode, context, message):
        sys.stderr.write(f"[Qt] {message}\n")

    qInstallMessageHandler(_handler)


def mark_started() -> None:
    """メイン窓が出たことを記録する。

    QApplication はスプラッシュのため重いimportより前に作られる（ui/startup_splash.py）ので、
    その有無では起動途中の失敗かを判定できない。
    """
    global _started
    _started = True


def log_gl_info(canvas) -> None:
    """3Dビュー（vispy の canvas）の OpenGL の種類・版をログへ書く。

    描画できない環境（リモートデスクトップ・VM・ドライバ未導入）の切り分けに使う。
    取得に失敗しても起動は止めない。
    """
    try:
        from vispy.gloo import gl
        canvas.set_current()
        info = {name: gl.glGetParameter(getattr(gl, name))
                for name in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}
        print("[GL] " + "  ".join(f"{k[3:]}={v}" for k, v in info.items()))
    except Exception as e:
        print(f"[GL] failed to query OpenGL info: {e!r}")


def gui_resources() -> tuple[int, int] | None:
    """このプロセスの (GDI, USER) ハンドル数。Windows以外、または取得失敗なら None。

    Windows は1プロセスあたり各 10,000 個が上限で、超えると GetDC/CreateDIBSection が
    失敗して描画できなくなる（例外は出ずに固まって落ちる）。
    HANDLE は 64bit なので argtypes を指定する（既定の int 変換だと上位が欠けて常に 0 が返る）。
    """
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        k32, u32 = ctypes.windll.kernel32, ctypes.windll.user32
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        u32.GetGuiResources.argtypes = (ctypes.c_void_p, ctypes.c_uint)
        u32.GetGuiResources.restype = ctypes.c_uint
        h = k32.GetCurrentProcess()
        return int(u32.GetGuiResources(h, 0)), int(u32.GetGuiResources(h, 1))
    except Exception:
        return None


def log_gui_resources() -> None:
    """GDI/USER ハンドル数を、前回書いた値から変わっていればログへ書く。

    操作のたびに増え続けるなら、どこかで窓（ダイアログ・メニュー）を破棄し忘れている。
    """
    global _last_gui_resources
    res = gui_resources()
    if res is None or res == _last_gui_resources:
        return
    _last_gui_resources = res
    print(f"[GUI] GDI={res[0]}  USER={res[1]}")


def _write_traceback(header: str, exc_type, exc, tb) -> None:
    text = "".join(traceback.format_exception(exc_type, exc, tb))
    out = _log_file or sys.__stderr__
    if out is None:
        return
    out.write(f"\n===== {header} {datetime.now():%Y-%m-%d %H:%M:%S} =====\n{text}\n")
    out.flush()


def _excepthook(exc_type, exc, tb) -> None:
    """未処理例外：ログに書き、ユーザーにログの場所を知らせる。

    PyQt5はフックが既定のままだとスロット内の例外でプロセスを即終了させるが、
    フックを差し替えるとここを呼んだあとイベントループを続ける。
    """
    global _in_hook
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc, tb)
        return
    _write_traceback("Unhandled exception", exc_type, exc, tb)
    if _in_hook:
        return
    _in_hook = True
    try:
        _show_error(f"{exc_type.__name__}: {exc}")
    except Exception:
        pass  # ダイアログが出せなくてもログには残っている
    finally:
        _in_hook = False


def _thread_excepthook(args) -> None:
    # 別スレッドからはQtのダイアログを出せないのでログだけ
    _write_traceback(f"Unhandled exception in thread {args.thread.name if args.thread else '?'}",
                     args.exc_type, args.exc_value, args.exc_traceback)


def _hide_windows() -> None:
    """QApplication があれば、出ているトップレベル窓（起動中スプラッシュ等）を隠す。"""
    try:
        from PyQt5.QtWidgets import QApplication
        if QApplication.instance() is None:
            return
        for w in QApplication.topLevelWidgets():
            w.hide()
    except Exception:
        pass  # PyQt5 自体の import 失敗など。隠せなくてもメッセージボックスは出す


def _show_error(summary: str) -> None:
    """ユーザーに要約とログの場所を見せる。起動途中の失敗ならそのままプロセスを終える。"""
    folder = _log_path.parent if _log_path else log_dir()

    if not _started:
        # メイン窓が出る前（重いimport・MistApp構築等）の失敗。Win32のメッセージボックスで
        # 知らせて終わる。戻るとPyInstallerがログの場所を書かない2つ目のダイアログを出すため。
        # スプラッシュがメッセージボックスに被らないよう先に隠す
        _hide_windows()
        message = (
            "MIST could not start.\n\n"
            f"{summary}\n\n"
            "Please send this log file to the developer:\n"
            f"{_log_path or folder}"
        )
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, "MIST - Error", 0x10)
        if _log_file is not None:
            _log_file.flush()
        os._exit(1)

    message = (
        "An unexpected error occurred.\n\n"
        f"{summary}\n\n"
        "MIST may not work correctly from here. If this keeps happening, "
        "please send the log file to the developer:\n"
        f"{_log_path or folder}"
    )
    from PyQt5.QtCore import QUrl
    from PyQt5.QtGui import QDesktopServices
    from PyQt5.QtWidgets import QMessageBox
    box = QMessageBox(QMessageBox.Critical, "MIST - Error", message)
    open_btn = box.addButton("Open Log Folder", QMessageBox.ActionRole)
    box.addButton(QMessageBox.Close)
    box.exec_()
    if box.clickedButton() is open_btn:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
