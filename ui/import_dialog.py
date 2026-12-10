"""
import_dialog.py
================
"Import Cloud": choose, per file, which fields hold the tree instance id and the semantic
class. Returns `ImportSpec`s for `TreeStore.import_point_clouds`; like the other dialogs it
only collects choices and never touches the project.

A file with an instance field is split into one tree per instance on import. Without one
it is imported as a plain source (all points unassigned), exactly like a plain LAS before.

Functions:
──────────────────────────────────────
ImportDialog.get_specs ： show the dialog for `paths`; list of ImportSpec, or None on cancel
"""

from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QHeaderView, QLabel,
    QMessageBox, QTableWidget, QVBoxLayout,
)

from core import cloud_io
from core.tree_store import ImportSpec

_NONE = "(none)"


class ImportDialog(QDialog):

    def __init__(self, parent, headers: list[cloud_io.CloudHeader]):
        super().__init__(parent)
        self.setWindowTitle("Import Point Clouds")
        self.resize(820, 160 + 34 * len(headers))
        self._headers = headers
        self._inst: list[QComboBox] = []
        self._sem: list[QComboBox] = []
        self._zero: list[QCheckBox] = []

        layout = QVBoxLayout(self)
        intro = QLabel(
            "Choose the field that holds the tree instance id and the semantic class.\n"
            "With an instance field, every instance becomes its own tree in the Project list. "
            "Semantic classes: 0 = ground, 1 = wood, 2 = foliage.")
        intro.setWordWrap(True)
        layout.addWidget(intro)

        table = QTableWidget(len(headers), 5)
        table.setHorizontalHeaderLabels(
            ["File", "Points", "Instance field", "Semantic field", "Id 0 = unassigned"])
        table.verticalHeader().setVisible(False)
        table.setSelectionMode(QTableWidget.NoSelection)
        hh = table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for c in range(1, 5):
            hh.setSectionResizeMode(c, QHeaderView.ResizeToContents)

        for row, h in enumerate(headers):
            name = QLabel(h.path.name)
            name.setToolTip(str(h.path))
            table.setCellWidget(row, 0, name)
            pts = QLabel(f"{h.n_points:,}")
            pts.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            table.setCellWidget(row, 1, pts)

            inst = QComboBox()
            inst.addItems([_NONE, *h.fields])
            guess = cloud_io.detect_instance_field(h.fields)
            if guess:
                inst.setCurrentText(guess)
            table.setCellWidget(row, 2, inst)

            sem = QComboBox()
            sem.addItems([_NONE, *h.fields])
            guess = cloud_io.detect_semantic_field(h.fields)
            if guess:
                sem.setCurrentText(guess)
            table.setCellWidget(row, 3, sem)

            zero = QCheckBox()
            zero.setToolTip(
                "Checked: instance id 0 means 'no tree' (negative ids always do).\n"
                "Pre-set by scanning the field: a file that uses -1 for unassigned keeps 0 as a tree.")
            table.setCellWidget(row, 4, zero)
            inst.currentTextChanged.connect(lambda _t, r=row: self._guess_zero(r))

            self._inst.append(inst)
            self._sem.append(sem)
            self._zero.append(zero)
        layout.addWidget(table)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Import")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        for row in range(len(headers)):
            self._guess_zero(row)

    def _guess_zero(self, row: int):
        field = self._field(self._inst[row])
        self._zero[row].setEnabled(field is not None)
        if field is None:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            negative = cloud_io.has_negative(self._headers[row].path, field)
        except Exception:
            negative = False
        finally:
            QApplication.restoreOverrideCursor()
        self._zero[row].setChecked(not negative)

    @staticmethod
    def _field(combo: QComboBox) -> str | None:
        text = combo.currentText()
        return None if text == _NONE else text

    def specs(self) -> list[ImportSpec]:
        return [
            ImportSpec(path=h.path,
                       instance_field=self._field(self._inst[i]),
                       semantic_field=self._field(self._sem[i]),
                       zero_is_unassigned=self._zero[i].isChecked())
            for i, h in enumerate(self._headers)
        ]

    @classmethod
    def get_specs(cls, parent, paths: list[str | Path]) -> list[ImportSpec] | None:
        headers = []
        for p in paths:
            try:
                headers.append(cloud_io.probe(p))
            except Exception as e:
                QMessageBox.critical(parent, "Cannot read file", f"{Path(p).name}:\n{e}")
                return None
        dlg = cls(parent, headers)
        try:
            if dlg.exec_() != QDialog.Accepted:
                return None
            return dlg.specs()
        finally:
            dlg.deleteLater()
