"""
collect_licenses.py
===================
配布物に同梱する THIRD_PARTY_LICENSES.txt を作る。

使い方：python packaging/collect_licenses.py <out.txt>   （ビルド用 venv の python で実行する）

対象は requirements.txt の実行時依存と、その依存を再帰的にたどったパッケージ
（＝exe に入るもの。pytest や PyInstaller は入らないので含めない）。各パッケージの
dist-info にあるライセンス本文をそのまま写す。dist-info に無いものは手で足す：

  - Python 本体（python3xx.dll を同梱する）     … sys.base_prefix/LICENSE.txt
  - Qt（PyQt5-Qt5 の DLL、LGPLv3）              … packaging/licenses/LGPL-3.0.txt
  - Tabler Icons（assets/ti-*.svg、MIT）       … packaging/licenses/tabler-icons.txt
"""

from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parent.parent
LICENSE_DIR = Path(__file__).resolve().parent / "licenses"
_LICENSE_WORDS = ("LICENSE", "LICENCE", "COPYING", "NOTICE")
_RULE = "=" * 78


def runtime_distributions() -> list[metadata.Distribution]:
    """requirements.txt の各行から依存を再帰的にたどった、インストール済みの配布物。"""
    todo = []
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("-"):
            todo.append(Requirement(line).name)

    found: dict[str, metadata.Distribution] = {}
    while todo:
        name = canonicalize_name(todo.pop())
        if name in found:
            continue
        dist = metadata.distribution(name)
        found[name] = dist
        for spec in dist.requires or []:
            req = Requirement(spec)
            if req.marker is None or req.marker.evaluate({"extra": ""}):
                todo.append(req.name)
    return sorted(found.values(), key=lambda d: canonicalize_name(d.metadata["Name"]))


def _license_name(dist: metadata.Distribution) -> str:
    meta = dist.metadata
    if meta.get("License-Expression"):
        return meta["License-Expression"]
    lic = (meta.get("License") or "").strip()
    if lic and "\n" not in lic and len(lic) < 80:
        return lic
    classifiers = [c.rsplit("::", 1)[-1].strip()
                   for c in meta.get_all("Classifier") or [] if c.startswith("License ::")]
    return ", ".join(classifiers) or "see below"


def _license_texts(dist: metadata.Distribution) -> list[tuple[str, str]]:
    texts = []
    for f in dist.files or []:
        if any(w in f.name.upper() for w in _LICENSE_WORDS) and ".dist-info" in str(f):
            texts.append((str(f), dist.locate_file(f).read_text(encoding="utf-8",
                                                                 errors="replace")))
    return texts


def _section(title: str, license_name: str, texts: list[tuple[str, str]]) -> str:
    out = [_RULE, f"{title}", f"License: {license_name}", _RULE, ""]
    if not texts:
        out.append("(No license file is shipped in this package's metadata.)\n")
    for name, text in texts:
        out += [f"--- {name} ---", text.rstrip(), ""]
    return "\n".join(out) + "\n"


def build() -> str:
    parts = [
        "MIST bundles the following third-party software.\n"
        "MIST itself is licensed under the GNU General Public License v3 (see LICENSE).\n\n"
    ]
    py_license = Path(sys.base_prefix) / "LICENSE.txt"
    parts.append(_section(f"Python {sys.version.split()[0]}", "PSF-2.0",
                          [("LICENSE.txt", py_license.read_text(encoding="utf-8"))]))
    for dist in runtime_distributions():
        title = f"{dist.metadata['Name']} {dist.version}"
        texts = _license_texts(dist)
        if canonicalize_name(dist.metadata["Name"]) == "pyqt5" and not texts:
            # PyQt5 の wheel は本文を持たない。MIST と同じ GPLv3 なので LICENSE を指す
            texts.append(("GPL-3.0", "The full text of the GNU GPL v3 is in the LICENSE file."))
        if canonicalize_name(dist.metadata["Name"]) == "pyqt5-qt5":
            # パッケージ同梱の LICENSE はQtのライセンス形態の概要のみ。LGPLv3 の本文を添える
            texts.append(("LGPL-3.0", (LICENSE_DIR / "LGPL-3.0.txt").read_text(encoding="utf-8")))
        parts.append(_section(title, _license_name(dist), texts))
    parts.append(_section("Tabler Icons (assets/ti-*.svg)", "MIT",
                          [("LICENSE", (LICENSE_DIR / "tabler-icons.txt").read_text(
                              encoding="utf-8"))]))
    return "".join(parts)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    Path(sys.argv[1]).write_text(build(), encoding="utf-8")
