"""
startup_splash.py
=================
起動中スプラッシュ（「MIST を起動しています…」の小窓）と QApplication の生成。

exe をクリックしてからメイン窓が出るまでの重い import（numpy・vispy・laspy 等）と
`MistApp()` の構築の間、画面に何も出ないのを避ける。`main.py` の先頭（重い import より前）で
`create_app()` → `show_splash()` を呼び、メイン窓を出したら `finish()` で閉じる。
このモジュールは PyQt5 だけを import する（重い import を引き込まない）。

import 中はイベントループが回らないので、スプラッシュは静止画。段階ごとに
`show_message()` で文言を差し替えて描き直す。

関数一覧：
──────────────────────────────────────
create_app   ：　QApplication を作り、High-DPI・スタイル・既定フォント・窓アイコンを設定する
show_splash  ：　スプラッシュを出してその場で描き切る
show_message ：　スプラッシュ下部の文言を差し替えて描き直す（スプラッシュが無ければ何もしない）
finish       ：　メイン窓が出たらスプラッシュを閉じる（同上）
"""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import QApplication, QSplashScreen

from version import __version__

# exe では _internal/fig/ 直下（packaging/mist.spec）
_ICON_PATH = Path(__file__).resolve().parent.parent / "fig" / "icon.png"

SPLASH_WIDTH = 360            # スプラッシュの大きさ（論理px）
SPLASH_HEIGHT = 200
SPLASH_ICON_SIZE = 96         # アイコンの一辺（論理px）
SPLASH_MESSAGE_COLOR = QColor(110, 110, 110)

_current: QSplashScreen | None = None   # 表示中のスプラッシュ（finish() で None に戻す）


def create_app() -> QApplication:
    """QApplication を作り、アプリ全体の見た目の既定を設定する。"""
    # High-DPIスケーリングを有効化（QApplication生成前に設定する必要がある）。
    # 環境ごとのディスプレイ拡大率の違いによるフォントサイズのばらつきを揃える。
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # 既定フォント。Qt5の既定はWindowsのDEFAULT_GUI_FONTで、日本語環境ではMS UI Gothic
    # になり古臭く見えるため、種類を明示する。英字はSegoe UI、日本語（ファイル名等）は
    # Meiryo UIにフォールバック（Yu Gothic UIはQt5の小サイズで細くかすれやすい）。
    # px指定と違いptは論理DPI基準なので、環境間で物理サイズが揃う。
    font = app.font()
    font.setFamilies(["Segoe UI", "Meiryo UI"])
    font.setPointSize(10)   # 従来の既定(約9pt)より一段大きく
    app.setFont(font)
    # タイトルバー・タスクバーのアイコン（exe自体のアイコンは packaging/mist.spec が埋め込む）
    app.setWindowIcon(QIcon(str(_ICON_PATH)))
    return app


def _splash_pixmap(app: QApplication) -> QPixmap:
    """白地に薄い枠・アイコン・名前・版を描いた静止画。下部の文言は showMessage が重ねる。"""
    dpr = app.devicePixelRatio()
    pixmap = QPixmap(round(SPLASH_WIDTH * dpr), round(SPLASH_HEIGHT * dpr))
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.white)

    p = QPainter(pixmap)
    p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform
                     | QPainter.TextAntialiasing)
    p.setPen(QPen(QColor(200, 200, 200), 1))
    p.drawRect(QRectF(0.5, 0.5, SPLASH_WIDTH - 1, SPLASH_HEIGHT - 1))

    icon = QPixmap(str(_ICON_PATH))
    icon_x = 36
    icon_y = (SPLASH_HEIGHT - SPLASH_ICON_SIZE) // 2 - 10
    if not icon.isNull():
        p.drawPixmap(QRectF(icon_x, icon_y, SPLASH_ICON_SIZE, SPLASH_ICON_SIZE),
                     icon, QRectF(icon.rect()))

    text_x = icon_x + SPLASH_ICON_SIZE + 24
    text_w = SPLASH_WIDTH - text_x - 16
    title_font = QFont(app.font())
    title_font.setPointSize(24)
    title_font.setBold(True)
    p.setFont(title_font)
    p.setPen(QColor(40, 40, 40))
    p.drawText(QRectF(text_x, icon_y + 8, text_w, 44),
               Qt.AlignLeft | Qt.AlignVCenter, "MIST")

    version_font = QFont(app.font())
    version_font.setPointSize(10)
    p.setFont(version_font)
    p.setPen(SPLASH_MESSAGE_COLOR)
    p.drawText(QRectF(text_x, icon_y + 54, text_w, 24),
               Qt.AlignLeft | Qt.AlignVCenter, f"v{__version__}")
    p.end()
    return pixmap


def show_splash(app: QApplication) -> QSplashScreen:
    """スプラッシュを出し、イベントループを待たずにその場で描き切る。

    WindowStaysOnTopHint は付けない（起動途中のエラーダイアログを隠さないため）。
    """
    global _current
    splash = QSplashScreen(_splash_pixmap(app))
    _current = splash
    splash.show()
    show_message("Starting…")
    return splash


def show_message(text: str) -> None:
    """スプラッシュ下部の文言を差し替え、その場で描き直す。"""
    if _current is None:
        return
    _current.showMessage(text, Qt.AlignBottom | Qt.AlignHCenter, SPLASH_MESSAGE_COLOR)
    QApplication.processEvents()


def finish(window) -> None:
    """メイン窓が出たらスプラッシュを閉じる。"""
    global _current
    if _current is None:
        return
    _current.finish(window)
    _current = None
