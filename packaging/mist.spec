# -*- mode: python ; coding: utf-8 -*-
"""
mist.spec
=========
PyInstaller の設定。build.bat から `pyinstaller packaging/mist.spec` で使う。

onedir 形式で dist/MIST/MIST.exe（+ _internal/）を作る。setup.exe と zip はどちらも
この dist/MIST をそのまま固める（docs/distribution.md）。

前提：build.bat が先に build/packaging/ へ mist.ico と THIRD_PARTY_LICENSES.txt を作っておく。
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct,
    VSVersionInfo,
)

ROOT = Path(SPECPATH).parent
GENERATED = ROOT / "build" / "packaging"

_ns = {}
exec((ROOT / "version.py").read_text(encoding="utf-8"), _ns)
VERSION = _ns["__version__"]
_ver4 = tuple(int(p) for p in (VERSION.split(".") + ["0", "0", "0"])[:4])

version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=_ver4, prodvers=_ver4),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "MIST"),
            StringStruct("FileDescription", "MIST - LiDAR tree segmentation"),
            StringStruct("FileVersion", VERSION),
            StringStruct("InternalName", "MIST"),
            StringStruct("LegalCopyright", "GNU GPL v3"),
            StringStruct("OriginalFilename", "MIST.exe"),
            StringStruct("ProductName", "MIST"),
            StringStruct("ProductVersion", VERSION),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
    ],
)

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[
        # ui/widgets.py・ui/left_panel.py は <ui の親>/assets を、ui/startup_splash.py は
        # <ui の親>/fig/icon.png を読む。_internal/ 直下に同じ並びで置けばコードは開発時と同じパスで動く
        # （fig/ の他の画像は README 用なので入れない）
        (str(ROOT / "assets"), "assets"),
        (str(ROOT / "fig" / "icon.png"), "fig"),
        (str(ROOT / "LICENSE"), "."),
        (str(GENERATED / "THIRD_PARTY_LICENSES.txt"), "."),
        # vispy はシェーダ（vispy/glsl/*.glsl）等をパッケージ内のファイルから読む。
        # PyInstaller に vispy 用のフックが無いので明示的に集める
        *collect_data_files("vispy"),
    ],
    # laspy は lazrs を try-import するだけなので明示する（無いと LAZ が読めない）。
    # vispy のバックエンドは use_app('pyqt5') で名前から読み込まれる
    hiddenimports=["lazrs", "vispy.app.backends._pyqt5"],
    excludes=["tkinter", "pytest", "_pytest", "IPython", "matplotlib"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MIST",
    console=False,   # コンソール無し。出力と例外は crash_log.py がログファイルへ送る
    upx=False,       # UPX 圧縮はウイルス対策ソフトの誤検知を増やすので使わない
    icon=str(GENERATED / "mist.ico"),
    version=version_info,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    upx=False,
    name="MIST",
)
