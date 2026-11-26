"""
make_icon.py
============
fig/icon.png から、exe とインストーラーに埋め込む Windows アイコン（.ico）を作る。

使い方：python packaging/make_icon.py <icon.png> <out.ico>

Explorer・タスクバー・デスクトップが場面ごとに大きさを選べるよう、複数サイズを1つの
.ico に入れる。各画像はPNGのまま格納する（Windows Vista以降が読める形式）。Pillowを
ビルド依存に増やさないため、画像の縮小はPyQt5で行い、.icoのヘッダは手で組む。
"""

from __future__ import annotations

import struct
import sys

from PyQt5.QtCore import QBuffer, QByteArray, QIODevice, Qt
from PyQt5.QtGui import QGuiApplication, QImage

SIZES = (16, 24, 32, 48, 64, 128, 256)


def _png_bytes(image: QImage, size: int) -> bytes:
    scaled = image.scaled(size, size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.WriteOnly)
    scaled.save(buf, "PNG")
    return bytes(data)


def make_ico(src: str, dst: str) -> None:
    image = QImage(src)
    if image.isNull():
        raise SystemExit(f"cannot read image: {src}")
    images = [(size, _png_bytes(image, size)) for size in SIZES]

    header = struct.pack("<HHH", 0, 1, len(images))  # reserved, type=1(icon), count
    offset = len(header) + 16 * len(images)
    entries, blobs = b"", b""
    for size, png in images:
        dim = 0 if size >= 256 else size  # 256は0で表す
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png), offset)
        blobs += png
        offset += len(png)

    with open(dst, "wb") as f:
        f.write(header + entries + blobs)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    app = QGuiApplication(["make_icon", "-platform", "offscreen"])
    make_ico(sys.argv[1], sys.argv[2])
