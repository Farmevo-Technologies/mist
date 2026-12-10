"""
left_panel.py
=============
左サイドパネル（最小構成）。
- New Project / Open Project / Close Project / Import LAS / Export LAS
- Camera: Set Pivot
- Selection & Clip: polygon selection, clip in/out, create tree, clear selection, undo, reset
- Height Clip: 見出し / 有効範囲のMin・Max表示 / 範囲の横棒 / Edit / Reset だけ。見出し行の右端に適用中かどうか（緑● Active / 灰● Inactive）を出す。スライダーとApplyは3Dビュー中央下のHeightClipBar（ui/height_clip_bar.py）へ移った

ソースファイル一覧・個体一覧・個体出力は ui/right_panel.py の RightPanel に分離されている。

関数一覧：
──────────────────────────────────────
[内部処理：UI構築（LeftPanel内部）]
LeftPanel._setup_ui         ：　パネル全体のレイアウト構築
LeftPanel._make_clip_group  ：　ポリゴン選択・クリップ操作のグループ作成
LeftPanel._make_view_group  ：　ビュー操作（プリセット・Fit・回転中心設定・所属表示）のグループ作成
LeftPanel._make_view_preset_grid：　ビュープリセット7個+Fitボタンを2行×4列で並べる
_view_icon（モジュール関数）：　assets/view-<name>.svg をUI色で塗ったQIconを返す（ビュープリセット用の自作アイコン）
LeftPanel._make_height_clip_group：　高さクリップの常設パネル（見出し/Min・Max表示/範囲の横棒/Edit/Reset）を作成。
                          見出し行右端に● Active/Inactive（_apply_height_edit_stateで更新）。
                          スライダー本体（HeightClipBar）はここでは作るだけでレイアウトには入れない
                          （main.pyがscene.attach_bottom_overlayで3Dビュー側へ載せる）

[シグナル]
sig_new_project         ：　プロジェクトを新規作成
sig_close_project       ：　プロジェクトを閉じる
sig_export_las          ：　点群をLAS出力（ExportSelectionDialogを開く）
sig_identify_pick       ：　点をクリックして所属（source/tree）を表示
sig_view_preset         ：　ビュープリセット切替 ("top"/"bottom"/"front"/"back"/"left"/"right"/"iso")
sig_zoom_fit            ：　Zoom to Fit（表示中の点群に合わせてカメラを調整）
sig_height_range_changed：　高さクリップを適用 (z_min, z_max)
sig_height_range_reset  ：　高さクリップを解除
sig_height_range_preview：　高さクリップバー操作中のプレビュー (z_min, z_max)。毎ティック発火
sig_height_range_committed：　範囲外ダークアウトの組み直しタイミング (z_min, z_max)。ハンドルを
                          離したとき／値が止まって150ms後だけ発火
sig_height_edit_toggled ：　Height ClipのEditモード開始/終了 (bool)
sig_height_interaction_toggled：　下部バーの連続操作（ドラッグ/キー操作）中か (bool)。
                          HeightClipBar.sig_interaction_started/finishedの中継
                          （main.pyがscene.begin_overlay_interaction/end_overlay_interactionへ
                          つなぐ）

[公開API（MistAppから呼ばれる、状態更新用）]
LeftPanel.height_clip_bar          ：　HeightClipBarインスタンス（property）。main.pyの_setup_uiが
                          scene.attach_bottom_overlayへ渡して3Dビューへ載せる
LeftPanel.set_project_open         ：　プロジェクトを開いているかを反映（Close Projectを有効化し、New/Open Projectを無効化）
LeftPanel.set_height_bounds        ：　高さクリップバーの範囲をデータのZ範囲に合わせる（currentで現在値を指定可）
LeftPanel.set_height_clip_enabled ：　Height Clipグループの有効/無効を切替（ロード済みプールが無ければFalse）
LeftPanel.cancel_height_edit      ：　Edit中なら取り消して抜ける（Esc・Close Projectからmain.pyが呼ぶ）
LeftPanel.reset_height_clip       ：　Resetボタンと同じく高さクリップを解除（範囲外選択の警告から呼ぶ）
LeftPanel.set_status              ：　ステータスラベルを更新
LeftPanel.set_hide_button_enabled ：　非表示/選択範囲外を非表示/個体作成/選択解除ボタンの有効・無効を切替
LeftPanel.reset_polygon_button    ：　ポリゴン選択ボタンを通常表示に戻す
LeftPanel.reset_center_pick_button：　回転中心設定ボタンを通常表示に戻す
LeftPanel.reset_identify_button   ：　所属表示ピックボタンを通常表示に戻す

[内部スロット：ボタンクリック→見た目変更＋シグナル発火]
LeftPanel._on_polygon_clicked    ：　ポリゴン選択ボタン押下時の見た目変更＋シグナル発火
LeftPanel._on_center_pick_clicked：　回転中心設定ボタン押下時の見た目変更＋シグナル発火
LeftPanel._on_identify_clicked   ：　所属表示ピックボタン押下時の見た目変更＋シグナル発火

[内部処理：Height Clip Editモード]
LeftPanel._apply_height_edit_state：　_height_editをウィジェットの見た目・有効状態へ反映する（唯一の反映点）。
                          下部バーの表示/非表示もここで切り替える
LeftPanel._on_height_edit_clicked ：　Editボタン押下時の分岐（開始/cancel_height_edit）
LeftPanel._begin_height_edit      ：　Editモード開始。sig_height_edit_toggled(True)を発火
LeftPanel._end_height_edit        ：　Editモードを抜ける唯一の出口。sig_height_edit_toggled(False)を発火
LeftPanel._on_height_apply_clicked：　Apply押下。適用してEdit終了
"""

from __future__ import annotations

from pathlib import Path

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QToolButton, QSizePolicy, QScrollArea, QFrame,
    QCheckBox, QDoubleSpinBox, QSlider, QComboBox,
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QIcon, QColor

from ui.widgets import _make_separator, _load_svg_icon
from ui.height_clip_bar import HeightClipBar, RangeIndicator
from core.format_utils import format_height_value
from core.semantic import CLASSES, CLASS_NAMES, CLASS_COLORS

# Depth limit of polygon selection (m). The slider is logarithmic so 0.1 m and 50 m are
# both reachable with fine control near the small end, where QC work happens.
DEPTH_MIN, DEPTH_MAX, DEPTH_DEFAULT = 0.1, 50.0, 2.0
_DEPTH_SLIDER_STEPS = 1000

LASSO_PLAIN = "plain"

COLOR_BY_TREE = "tree"
COLOR_BY_SEMANTIC = "semantic"

_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
_ICON_COLOR = QColor("#ddd")  # Tabler SVG アイコン用のUI基調色

# 3つのモード開始ボタン（Start/Set Center/Identify）共通の無効時スタイル。
# ウィジェット直書きの背景色は祖先(グループ)の :disabled では上書きできないため、
# 各ボタン自身の stylesheet に :disabled ルールを含めて確実にグレーアウトさせる。
_DISABLED_QSS = " QToolButton:disabled, QPushButton:disabled { background-color: #2a2a2a; color: #555; }"
# Set Center / Identify ボタン（QPushButton）共通のレイアウト指定
_VIEW_BTN_LAYOUT = "text-align: left; padding-left: 8px; spacing: 6px;"


def _svg_icon(name: str) -> QIcon:
    """assets/ti-<name>.svg を _ICON_COLOR で塗ったQIconを返す。"""
    return _load_svg_icon(f"ti-{name}.svg", _ICON_COLOR, size=20)


def _png_icon(name: str) -> QIcon:
    """assets/<name>.png を元色のままQIconで返す。"""
    return QIcon(str(_ASSETS_DIR / f"{name}.png"))


def _view_icon(name: str) -> QIcon:
    """assets/view-<name>.svg を _ICON_COLOR で塗ったQIconを返す。

    ビュープリセット用の自作アイコン（Tablerではない）。等角の立方体の
    「その向きから見える面」を塗ったもので、手前の面は不透明、奥の面は
    半透明にしてある（ビュープリセットの面と対応する）。
    """
    return _load_svg_icon(f"view-{name}.svg", _ICON_COLOR, size=20)


class LeftPanel(QWidget):

    # シグナル
    sig_new_project       = pyqtSignal()            # プロジェクトを新規作成
    sig_open_project      = pyqtSignal()            # プロジェクトを開く
    sig_close_project     = pyqtSignal()            # プロジェクトを閉じる
    sig_import_las        = pyqtSignal()            # LASをインポート
    sig_export_las        = pyqtSignal()            # 点群をLAS出力
    sig_polygon_select    = pyqtSignal()            # ポリゴン選択開始
    sig_clip_undo         = pyqtSignal()
    sig_clip_reset        = pyqtSignal()
    sig_hide_selected     = pyqtSignal()            # 選択点を非表示（Hide）
    sig_invert_selection  = pyqtSignal()            # 選択範囲を反転（Invert）
    sig_create_tree       = pyqtSignal()            # 選択範囲から個体を作成
    sig_clear_selection   = pyqtSignal()            # 選択を解除
    sig_center_pick       = pyqtSignal()            # 回転中心をクリックで設定
    sig_identify_pick     = pyqtSignal()            # 点をクリックして所属(source/tree)を表示
    sig_view_preset       = pyqtSignal(str)         # ビュープリセット切替
    sig_zoom_fit          = pyqtSignal()            # Zoom to Fit
    sig_height_range_changed = pyqtSignal(float, float)  # 高さクリップを適用 (z_min, z_max)
    sig_height_range_reset   = pyqtSignal()              # 高さクリップを解除
    sig_height_range_preview = pyqtSignal(float, float)  # バー操作中のプレビュー (z_min, z_max)
    sig_height_range_committed = pyqtSignal(float, float)  # 範囲外ダークアウトの組み直しタイミング
    sig_height_edit_toggled  = pyqtSignal(bool)          # Height ClipのEditモード開始/終了
    sig_height_interaction_toggled = pyqtSignal(bool)    # 下部バーの連続操作中か
    sig_export_labelled   = pyqtSignal()            # whole source + instance/semantic labels
    sig_depth_changed     = pyqtSignal(bool, float) # (limit on, depth m) for polygon selection
    sig_assign_to_tree    = pyqtSignal()            # move selection into an existing tree
    sig_unassign_selection = pyqtSignal()           # selected tree points -> unassigned
    sig_color_mode        = pyqtSignal(str)         # COLOR_BY_TREE / COLOR_BY_SEMANTIC
    sig_semantic_visible  = pyqtSignal(int, bool)   # (class, shown)
    sig_set_semantic      = pyqtSignal(int)         # set the selection's class
    sig_tree_step         = pyqtSignal(int)         # -1 / +1: isolate previous / next tree
    sig_isolate_current   = pyqtSignal()            # isolate the highlighted tree
    sig_show_all          = pyqtSignal()            # every loaded pool visible again
    sig_neighbours_changed = pyqtSignal(bool, float)  # (show neighbours of the isolated tree, radius m)
    sig_merge_selected    = pyqtSignal()            # merge the trees selected by click / panel
    sig_delete_selected   = pyqtSignal()            # return the selected trees to unassigned
    sig_lasso_mode        = pyqtSignal(str)         # LASSO_PLAIN or a core.smart_lasso mode
    sig_snap_changed      = pyqtSignal(float)       # smart lasso: 0 follow lasso .. 1 follow structure

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(256)   # 220 + room for the scrollbar and the QC rows
        self._setup_ui()

    def _setup_ui(self):
        # The groups no longer fit 900 px, so they scroll; the status line stays pinned below.
        outer = QVBoxLayout(self)
        outer.setSpacing(4)
        outer.setContentsMargins(0, 0, 0, 8)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        layout = QVBoxLayout(content)
        layout.setSpacing(6)
        layout.setContentsMargins(8, 8, 8, 8)

        # タイトル
        title = QLabel("MIST")
        title.setStyleSheet("font-size: 14pt; font-weight: bold; color: #4a9eff;")
        layout.addWidget(title)

        sub = QLabel("Manual Individual tree\nSegmentation Tool")
        sub.setStyleSheet("font-size: 8pt; color: #888;")
        layout.addWidget(sub)

        layout.addWidget(_make_separator())

        # ── プロジェクト ──
        def _project_btn(text: str, icon_name: str) -> QPushButton:
            btn = QPushButton(text)
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setIcon(_svg_icon(icon_name))
            btn.setIconSize(QSize(20, 20))
            # QPushButton{} で包むのは、宣言列のままでは :disabled を連結できないため
            btn.setStyleSheet(
                "QPushButton { text-align: left; padding-left: 8px; spacing: 6px; }"
                + _DISABLED_QSS)
            return btn

        # New / Open はプロジェクトを開いている間は無効になる（set_project_open）。
        # 乗り換えは必ず Close Project を経由させるため、理由をツールチップに書く。
        self._btn_new_project = _project_btn("New Project", "folder-plus")
        self._btn_new_project.setToolTip("Available after the current project is closed")
        self._btn_new_project.clicked.connect(self.sig_new_project.emit)
        layout.addWidget(self._btn_new_project)

        self._btn_open_project = _project_btn("Open Project", "folder-open")
        self._btn_open_project.setToolTip("Available after the current project is closed")
        self._btn_open_project.clicked.connect(self.sig_open_project.emit)
        layout.addWidget(self._btn_open_project)

        self._btn_close_project = _project_btn("Close Project", "folder-x")
        self._btn_close_project.clicked.connect(self.sig_close_project.emit)
        layout.addWidget(self._btn_close_project)

        layout.addWidget(_make_separator())

        # ── LASの入出力 ──
        btn_import = _project_btn("Import Cloud", "file-import")
        btn_import.setToolTip("Import LAS / LAZ / PLY / PCD. Instance labels become trees.")
        btn_import.clicked.connect(self.sig_import_las.emit)
        layout.addWidget(btn_import)

        btn_export = _project_btn("Export LAS", "file-export")
        btn_export.setToolTip("Export sources (unassigned points) and trees as separate LAS files")
        btn_export.clicked.connect(self.sig_export_las.emit)
        layout.addWidget(btn_export)

        btn_export_lab = _project_btn("Export Labelled", "file-export")
        btn_export_lab.setToolTip(
            "Export a whole cloud with corrected instance_pred / semantic_pred per point")
        btn_export_lab.clicked.connect(self.sig_export_labelled.emit)
        layout.addWidget(btn_export_lab)

        layout.addWidget(_make_separator())

        # ── ビュー操作（回転中心・所属表示） ──
        layout.addWidget(self._make_view_group())

        layout.addWidget(_make_separator())

        # ── ポリゴン選択・クリップ ──
        layout.addWidget(self._make_clip_group())

        layout.addWidget(_make_separator())

        # ── Semantic classes ──
        layout.addWidget(self._make_semantic_group())

        layout.addWidget(_make_separator())

        # ── QC: one tree at a time ──
        layout.addWidget(self._make_qc_group())

        layout.addWidget(_make_separator())

        # ── 高さクリップ ──
        layout.addWidget(self._make_height_clip_group())

        layout.addStretch()

        # ステータス表示
        self._lbl_status = QLabel("")
        self._lbl_status.setStyleSheet("color: #aaa; font-size: 8pt; padding: 0 8px;")
        self._lbl_status.setWordWrap(True)
        outer.addWidget(self._lbl_status)

    def _make_clip_group(self) -> QWidget:
        group = QWidget()
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        lbl = QLabel("Selection")
        lbl.setStyleSheet("font-weight: bold; color: #aaa; font-size: 8pt;")
        layout.addWidget(lbl)

        def _clip_tool_btn() -> QToolButton:
            btn = QToolButton()
            btn.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            btn.setIconSize(QSize(24, 24))
            btn.setFixedHeight(54)
            btn.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
            # Space などのショートカットがフォーカスされたボタンに吸われて
            # 二重発火するのを防ぐため、キーボードフォーカスを取らせない
            btn.setFocusPolicy(Qt.NoFocus)
            return btn

        self._btn_polygon = _clip_tool_btn()
        self._btn_polygon.setText("Start (Space)")
        self._btn_polygon.setToolTip("Start selection (Space)")
        self._btn_polygon.setIcon(_png_icon("start_selection"))
        self._btn_polygon.setStyleSheet(
            "QToolButton { background-color: #1e4d1e; }" + _DISABLED_QSS
        )
        self._btn_polygon.clicked.connect(self._on_polygon_clicked)

        self._btn_clear_selection = _clip_tool_btn()
        self._btn_clear_selection.setText("Deselect (D)")
        self._btn_clear_selection.setToolTip("Clear selection (D)")
        self._btn_clear_selection.setIcon(_png_icon("cancel_selection"))
        self._btn_clear_selection.setEnabled(False)
        self._btn_clear_selection.clicked.connect(self.sig_clear_selection.emit)

        row_start_clear = QHBoxLayout()
        row_start_clear.addWidget(self._btn_polygon, 1)
        row_start_clear.addWidget(self._btn_clear_selection, 1)
        layout.addLayout(row_start_clear)

        # Hide=選択点を非表示、Invert=選択範囲を反転。
        # 「選択範囲だけ残す」は Invert→Hide の2手で行う。
        self._btn_hide = _clip_tool_btn()
        self._btn_hide.setText("Hide (H)")
        self._btn_hide.setToolTip("Hide selection (H)")
        self._btn_hide.setIcon(_png_icon("hide"))
        self._btn_hide.setEnabled(False)
        self._btn_hide.clicked.connect(self.sig_hide_selected.emit)

        self._btn_invert = _clip_tool_btn()
        self._btn_invert.setText("Invert (I)")
        self._btn_invert.setToolTip("Invert selection (I)")
        self._btn_invert.setIcon(_png_icon("invert"))
        self._btn_invert.setEnabled(False)
        self._btn_invert.clicked.connect(self.sig_invert_selection.emit)

        row_clip = QHBoxLayout()
        row_clip.addWidget(self._btn_hide, 1)
        row_clip.addWidget(self._btn_invert, 1)
        layout.addLayout(row_clip)

        btn_undo = _clip_tool_btn()
        btn_undo.setText("Undo (Ctrl+Z)")
        btn_undo.setToolTip("Undo one clip step (Ctrl+Z)")
        btn_undo.setIcon(_svg_icon("arrow-back-up"))
        btn_undo.clicked.connect(self.sig_clip_undo.emit)

        btn_reset = _clip_tool_btn()
        btn_reset.setText("Reset (R)")
        btn_reset.setToolTip("Reset all clips (R)")
        btn_reset.setIcon(_svg_icon("refresh"))
        btn_reset.clicked.connect(self.sig_clip_reset.emit)

        row_undo_reset = QHBoxLayout()
        row_undo_reset.addWidget(btn_undo, 1)
        row_undo_reset.addWidget(btn_reset, 1)
        layout.addLayout(row_undo_reset)

        self._btn_create_tree = _clip_tool_btn()
        self._btn_create_tree.setText("New Tree / Split")
        self._btn_create_tree.setToolTip(
            "Move the selection into a new tree.\n"
            "Select part of one tree to split it.")
        self._btn_create_tree.setIcon(_png_icon("export_tree"))
        self._btn_create_tree.setEnabled(False)
        self._btn_create_tree.clicked.connect(self.sig_create_tree.emit)
        layout.addWidget(self._btn_create_tree)

        self._btn_assign = QPushButton("Assign to Tree…")
        self._btn_assign.setToolTip(
            "Move the selection into an existing tree\n(defaults to the highlighted / isolated tree)")
        self._btn_unassign = QPushButton("Unassign")
        self._btn_unassign.setToolTip("Return the selected tree points to unassigned")
        for b in (self._btn_assign, self._btn_unassign):
            b.setFocusPolicy(Qt.NoFocus)
            b.setEnabled(False)
            b.setStyleSheet("QPushButton { font-size: 8pt; }" + _DISABLED_QSS)
        self._btn_assign.clicked.connect(self.sig_assign_to_tree.emit)
        self._btn_unassign.clicked.connect(self.sig_unassign_selection.emit)
        row_assign = QHBoxLayout()
        row_assign.addWidget(self._btn_assign, 3)
        row_assign.addWidget(self._btn_unassign, 2)
        layout.addLayout(row_assign)

        layout.addWidget(self._make_lasso_row())
        layout.addWidget(self._make_depth_row())

        group.setStyleSheet("""
            QToolButton {
                background-color: #2d2d2d;
                border: 1px solid #555;
                border-radius: 3px;
                color: #ddd;
                padding: 4px 2px;
                font-size: 8pt;
            }
            QToolButton:hover   { background-color: #3a3a3a; }
            QToolButton:pressed { background-color: #444; }
            QToolButton:disabled { color: #555; border-color: #444; }
        """)

        return group

    # 表示名 / ツールチップ(軸併記) / グリッド上の位置(row, col)。LiDAR座標系に絶対的な
    # 「正面」は無いため、ツールチップに視線の軸を併記する。
    _VIEW_PRESET_BUTTONS = [
        ("top",    "Top",    "Top (−Z → center)",    0, 0),
        ("bottom", "Bottom", "Bottom (+Z → center)", 0, 1),
        ("front",  "Front",  "Front (−Y → +Y)",    0, 2),
        ("back",   "Back",   "Back (+Y → −Y)",     0, 3),
        ("left",   "Left",   "Left (+X → −X)",      1, 0),
        ("right",  "Right",  "Right (−X → +X)",     1, 1),
        ("iso",    "Iso",    "Iso (isometric)",      1, 2),
    ]

    def _make_view_preset_grid(self) -> QGridLayout:
        """ビュープリセット7個 + Fitを2行×4列で並べる。"""
        grid = QGridLayout()
        grid.setSpacing(4)

        def _preset_btn(icon_name: str, text: str, tooltip: str) -> QPushButton:
            # ラベルはツールチップに逃がし、ボタンはアイコンのみにする（220pxの
            # パネル幅に4列を収めるため）。名前も視線の軸もツールチップで読める。
            btn = QPushButton()
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setIcon(_view_icon(icon_name))
            btn.setIconSize(QSize(20, 20))
            btn.setToolTip(f"{text} — {tooltip}")
            btn.setStyleSheet("QPushButton { padding: 3px; }")
            return btn

        for name, text, tooltip, row, col in self._VIEW_PRESET_BUTTONS:
            btn = _preset_btn(name, text, tooltip)
            btn.clicked.connect(lambda _checked=False, n=name: self.sig_view_preset.emit(n))
            grid.addWidget(btn, row, col)

        btn_fit = _preset_btn("fit", "Fit", "Zoom to Fit (fit the visible points)")
        btn_fit.clicked.connect(self.sig_zoom_fit.emit)
        grid.addWidget(btn_fit, 1, 3)

        for col in range(4):
            grid.setColumnStretch(col, 1)

        return grid

    def _make_view_group(self) -> QWidget:
        group = QWidget()
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        lbl = QLabel("View")
        lbl.setStyleSheet("font-weight: bold; color: #aaa; font-size: 8pt;")
        layout.addWidget(lbl)

        layout.addLayout(self._make_view_preset_grid())

        self._btn_center_pick = QPushButton("Set Center")
        self._btn_center_pick.setFocusPolicy(Qt.NoFocus)
        self._btn_center_pick.setIcon(_svg_icon("focus-2"))
        self._btn_center_pick.setIconSize(QSize(20, 20))
        self._btn_center_pick.setStyleSheet(
            f"QPushButton {{ background-color: #1e3a4d; {_VIEW_BTN_LAYOUT} }}" + _DISABLED_QSS
        )
        self._btn_center_pick.clicked.connect(self._on_center_pick_clicked)
        layout.addWidget(self._btn_center_pick)

        self._btn_identify = QPushButton("Identify Point")
        self._btn_identify.setFocusPolicy(Qt.NoFocus)
        self._btn_identify.setIcon(_svg_icon("pointer"))
        self._btn_identify.setIconSize(QSize(20, 20))
        self._btn_identify.setStyleSheet(
            f"QPushButton {{ background-color: #1e3a4d; {_VIEW_BTN_LAYOUT} }}" + _DISABLED_QSS
        )
        self._btn_identify.clicked.connect(self._on_identify_clicked)
        layout.addWidget(self._btn_identify)

        return group

    # ──────────────────────────────────────
    # Lasso mode (plain / smart)
    # ──────────────────────────────────────

    def _make_lasso_row(self) -> QWidget:
        """Lasso mode + Snap. Smart modes refine the drawn lasso to the 3D structure meant
        (core/smart_lasso.py); Shift+click adds, Shift+right-click removes afterwards."""
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 2, 0, 0)
        v.setSpacing(2)
        row = QHBoxLayout()
        row.addWidget(QLabel("Lasso"))
        self._cmb_lasso = QComboBox()
        self._cmb_lasso.setFocusPolicy(Qt.NoFocus)
        for text, data, tip in (
            ("Plain", LASSO_PLAIN, "Exactly the points inside the outline (optionally depth-limited)"),
            ("Smart: surface", "surface", "The visible surface under the outline; stops at depth gaps"),
            ("Smart: object", "object",
             "The structure the outline mostly covers, including hidden parts and bits the\n"
             "outline missed; other objects peeking through are left out"),
            ("Smart: class", "class", "Like object, but only the main semantic class under the outline"),
        ):
            self._cmb_lasso.addItem(text, data)
            self._cmb_lasso.setItemData(self._cmb_lasso.count() - 1, tip, Qt.ToolTipRole)
        self._cmb_lasso.setToolTip(
            "Draw: drag to draw freely (closes on release), or click vertices and right-click.\n"
            "Smart modes: Shift+click = this too, Shift+right-click = not this.")
        row.addWidget(self._cmb_lasso, 1)
        v.addLayout(row)

        self._snap_row = QWidget()
        r2 = QHBoxLayout(self._snap_row)
        r2.setContentsMargins(0, 0, 0, 0)
        lbl = QLabel("Snap")
        lbl.setToolTip("Left: follow the outline. Right: follow the structure (gaps, class edges)")
        r2.addWidget(lbl)
        self._slider_snap = QSlider(Qt.Horizontal)
        self._slider_snap.setRange(0, 100)
        self._slider_snap.setValue(50)
        self._slider_snap.setFocusPolicy(Qt.NoFocus)
        self._slider_snap.setToolTip(lbl.toolTip())
        r2.addWidget(self._slider_snap, 1)
        v.addWidget(self._snap_row)
        self._snap_row.setVisible(False)

        self._cmb_lasso.currentIndexChanged.connect(self._on_lasso_mode_changed)
        self._slider_snap.valueChanged.connect(
            lambda val: self.sig_snap_changed.emit(val / 100.0))
        return box

    def _on_lasso_mode_changed(self, _i):
        mode = self._cmb_lasso.currentData()
        smart = mode != LASSO_PLAIN
        self._snap_row.setVisible(smart)
        # the smart modes find the depth themselves; the fixed depth limit is for Plain
        if hasattr(self, "_chk_depth"):
            for w in (self._chk_depth, self._spin_depth, self._slider_depth):
                w.setEnabled(not smart and (w is self._chk_depth or self._chk_depth.isChecked()))
        self.sig_lasso_mode.emit(mode)

    def lasso_mode(self) -> str:
        return self._cmb_lasso.currentData()

    def snap(self) -> float:
        return self._slider_snap.value() / 100.0

    # ──────────────────────────────────────
    # Depth limit (polygon selection)
    # ──────────────────────────────────────

    def _make_depth_row(self) -> QWidget:
        """Depth limit for polygon selection: only points from the front-most point inside
        the polygon to `depth` metres behind it are selected (front to back along the view).
        The slider acts as a ruler: moving it re-applies the last polygon live."""
        box = QWidget()
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 2, 0, 0)
        v.setSpacing(2)

        top = QHBoxLayout()
        self._chk_depth = QCheckBox("Depth limit")
        self._chk_depth.setFocusPolicy(Qt.NoFocus)
        self._chk_depth.setToolTip(
            "Select only points within this depth of the front-most point inside the polygon.\n"
            "Change the depth after a selection to resize it live.")
        top.addWidget(self._chk_depth)
        top.addStretch()
        self._spin_depth = QDoubleSpinBox()
        self._spin_depth.setRange(DEPTH_MIN, DEPTH_MAX)
        self._spin_depth.setDecimals(2)
        self._spin_depth.setSingleStep(0.1)
        self._spin_depth.setSuffix(" m")
        self._spin_depth.setValue(DEPTH_DEFAULT)
        self._spin_depth.setFocusPolicy(Qt.ClickFocus)
        top.addWidget(self._spin_depth)
        v.addLayout(top)

        self._slider_depth = QSlider(Qt.Horizontal)
        self._slider_depth.setRange(0, _DEPTH_SLIDER_STEPS)
        self._slider_depth.setFocusPolicy(Qt.NoFocus)
        self._slider_depth.setValue(self._depth_to_slider(DEPTH_DEFAULT))
        v.addWidget(self._slider_depth)

        self._depth_syncing = False
        self._chk_depth.toggled.connect(self._on_depth_control_changed)
        self._spin_depth.valueChanged.connect(self._on_depth_spin)
        self._slider_depth.valueChanged.connect(self._on_depth_slider)
        self._on_depth_control_changed()
        return box

    @staticmethod
    def _depth_to_slider(d: float) -> int:
        import math
        t = (math.log(d) - math.log(DEPTH_MIN)) / (math.log(DEPTH_MAX) - math.log(DEPTH_MIN))
        return int(round(max(0.0, min(1.0, t)) * _DEPTH_SLIDER_STEPS))

    @staticmethod
    def _slider_to_depth(v: int) -> float:
        import math
        t = v / _DEPTH_SLIDER_STEPS
        return math.exp(math.log(DEPTH_MIN) + t * (math.log(DEPTH_MAX) - math.log(DEPTH_MIN)))

    def _on_depth_spin(self, value: float):
        if self._depth_syncing:
            return
        self._depth_syncing = True
        self._slider_depth.setValue(self._depth_to_slider(value))
        self._depth_syncing = False
        self._on_depth_control_changed()

    def _on_depth_slider(self, v: int):
        if self._depth_syncing:
            return
        self._depth_syncing = True
        self._spin_depth.setValue(round(self._slider_to_depth(v), 2))
        self._depth_syncing = False
        self._on_depth_control_changed()

    def _on_depth_control_changed(self, *_):
        on = self._chk_depth.isChecked()
        plain = not hasattr(self, "_cmb_lasso") or self._cmb_lasso.currentData() == LASSO_PLAIN
        self._spin_depth.setEnabled(on and plain)
        self._slider_depth.setEnabled(on and plain)
        self.sig_depth_changed.emit(on, float(self._spin_depth.value()))

    def depth_limit(self) -> float | None:
        """Current depth limit in metres, or None when the limit is off."""
        return float(self._spin_depth.value()) if self._chk_depth.isChecked() else None

    def nudge_depth(self, factor: float):
        """Scale the depth (keyboard [ / ]); turns the limit on."""
        self._chk_depth.setChecked(True)
        self._spin_depth.setValue(min(DEPTH_MAX, max(DEPTH_MIN, self._spin_depth.value() * factor)))

    # ──────────────────────────────────────
    # Semantic classes
    # ──────────────────────────────────────

    def _make_semantic_group(self) -> QWidget:
        group = QWidget()
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        header = QHBoxLayout()
        lbl = QLabel("Semantic")
        lbl.setStyleSheet("font-weight: bold; color: #aaa; font-size: 8pt;")
        header.addWidget(lbl)
        header.addStretch()
        header.addWidget(QLabel("Color"))
        self._cmb_color = QComboBox()
        self._cmb_color.addItem("by tree", COLOR_BY_TREE)
        self._cmb_color.addItem("by class", COLOR_BY_SEMANTIC)
        self._cmb_color.setFocusPolicy(Qt.NoFocus)
        self._cmb_color.setToolTip("Color points by tree instance or by semantic class (C)")
        self._cmb_color.currentIndexChanged.connect(
            lambda _i: self.sig_color_mode.emit(self._cmb_color.currentData()))
        header.addWidget(self._cmb_color)
        layout.addLayout(header)

        self._sem_checks: dict[int, QCheckBox] = {}
        self._sem_set_buttons: dict[int, QPushButton] = {}
        for i, cls in enumerate(CLASSES):
            row = QHBoxLayout()
            row.setSpacing(4)
            chk = QCheckBox()
            chk.setChecked(True)
            chk.setFocusPolicy(Qt.NoFocus)
            chk.setToolTip(f"Show {CLASS_NAMES[cls].lower()} points")
            chk.toggled.connect(lambda on, c=cls: self.sig_semantic_visible.emit(c, on))
            row.addWidget(chk)
            r, g, b = (int(255 * v) for v in CLASS_COLORS[cls])
            sw = QLabel()
            sw.setFixedSize(12, 12)
            sw.setStyleSheet(f"background-color: rgb({r},{g},{b}); border: 1px solid #555;")
            row.addWidget(sw)
            key = f"{i + 1}" if cls != CLASSES[-1] else "0"
            name = QLabel(f"{CLASS_NAMES[cls]}")
            name.setStyleSheet("font-size: 8pt;")
            row.addWidget(name, 1)
            btn = QPushButton(f"Set ({key})" if cls in (0, 1, 2) else "Set")
            btn.setToolTip(f"Set the selection's class to {CLASS_NAMES[cls].lower()}")
            btn.setFocusPolicy(Qt.NoFocus)
            btn.setEnabled(False)
            btn.setStyleSheet("QPushButton { font-size: 8pt; padding: 2px 6px; }" + _DISABLED_QSS)
            btn.clicked.connect(lambda _c=False, c=cls: self.sig_set_semantic.emit(c))
            row.addWidget(btn)
            layout.addLayout(row)
            self._sem_checks[cls] = chk
            self._sem_set_buttons[cls] = btn
        return group

    def set_color_mode(self, mode: str):
        i = self._cmb_color.findData(mode)
        if i >= 0 and i != self._cmb_color.currentIndex():
            self._cmb_color.setCurrentIndex(i)

    def color_mode(self) -> str:
        return self._cmb_color.currentData()

    def set_semantic_checks(self, shown: dict[int, bool]):
        """Reflect the class filter (session restore) without emitting signals."""
        for cls, chk in self._sem_checks.items():
            chk.blockSignals(True)
            chk.setChecked(bool(shown.get(cls, True)))
            chk.blockSignals(False)

    # ──────────────────────────────────────
    # QC navigation
    # ──────────────────────────────────────

    def _make_qc_group(self) -> QWidget:
        group = QWidget()
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        lbl = QLabel("QC — one tree at a time")
        lbl.setStyleSheet("font-weight: bold; color: #aaa; font-size: 8pt;")
        layout.addWidget(lbl)

        def _btn(text, tip):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.setFocusPolicy(Qt.NoFocus)
            b.setStyleSheet("QPushButton { font-size: 8pt; }" + _DISABLED_QSS)
            return b

        btn_prev = _btn("◀ Prev (,)", "Isolate the previous loaded tree and zoom to it (,)")
        btn_next = _btn("Next (.) ▶", "Isolate the next loaded tree and zoom to it (.)")
        btn_prev.clicked.connect(lambda: self.sig_tree_step.emit(-1))
        btn_next.clicked.connect(lambda: self.sig_tree_step.emit(1))
        row = QHBoxLayout()
        row.addWidget(btn_prev)
        row.addWidget(btn_next)
        layout.addLayout(row)

        btn_iso = _btn("Isolate (O)", "Show only the highlighted tree (O)")
        btn_all = _btn("Show All (A)", "Show every loaded source and tree again (A)")
        btn_iso.clicked.connect(self.sig_isolate_current.emit)
        btn_all.clicked.connect(self.sig_show_all.emit)
        row2 = QHBoxLayout()
        row2.addWidget(btn_iso)
        row2.addWidget(btn_all)
        layout.addLayout(row2)

        row3 = QHBoxLayout()
        self._chk_neighbours = QCheckBox("Neighbours")
        self._chk_neighbours.setFocusPolicy(Qt.NoFocus)
        self._chk_neighbours.setToolTip(
            "With an isolated tree, also show the trees whose footprint is within this distance (m)\n"
            "(drawn darker). Ctrl+click two trees, then Merge Selected.")
        self._spin_neighbours = QDoubleSpinBox()
        self._spin_neighbours.setRange(0.0, 50.0)
        self._spin_neighbours.setDecimals(1)
        self._spin_neighbours.setSingleStep(0.5)
        self._spin_neighbours.setSuffix(" m")
        self._spin_neighbours.setValue(2.0)
        self._spin_neighbours.setFocusPolicy(Qt.ClickFocus)
        row3.addWidget(self._chk_neighbours)
        row3.addStretch()
        row3.addWidget(self._spin_neighbours)
        layout.addLayout(row3)
        emit_nb = lambda *_: self.sig_neighbours_changed.emit(
            self._chk_neighbours.isChecked(), float(self._spin_neighbours.value()))
        self._chk_neighbours.toggled.connect(emit_nb)
        self._spin_neighbours.valueChanged.connect(emit_nb)

        hint = QLabel("Click a tree to select it, Ctrl+click to add more")
        hint.setStyleSheet("color: #888; font-size: 7pt;")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self._btn_merge_sel = _btn("Merge (M)", "Merge the selected trees into one")
        self._btn_delete_sel = _btn("Delete (Del)",
                                    "Delete the selected trees (their points become unassigned)")
        self._btn_merge_sel.clicked.connect(self.sig_merge_selected.emit)
        self._btn_delete_sel.clicked.connect(self.sig_delete_selected.emit)
        self._btn_merge_sel.setEnabled(False)
        self._btn_delete_sel.setEnabled(False)
        row4 = QHBoxLayout()
        row4.addWidget(self._btn_merge_sel)
        row4.addWidget(self._btn_delete_sel)
        layout.addLayout(row4)
        return group

    def set_tree_selection_count(self, n: int):
        self._btn_merge_sel.setEnabled(n >= 2)
        self._btn_delete_sel.setEnabled(n >= 1)
        self._btn_merge_sel.setText(f"Merge {n} (M)" if n >= 2 else "Merge (M)")

    def neighbour_radius(self) -> float | None:
        return float(self._spin_neighbours.value()) if self._chk_neighbours.isChecked() else None

    _HEIGHT_EDIT_QSS_OFF = "QPushButton { background-color: #1e3a4d; font-size: 8pt; }" + _DISABLED_QSS
    _HEIGHT_EDIT_QSS_ON  = "QPushButton { background-color: #4d1e1e; font-size: 8pt; }" + _DISABLED_QSS
    # 見出し行右端の適用状態表示（緑● Active / 灰● Inactive）
    _HEIGHT_DOT_QSS_ACTIVE     = "color: #4caf50; font-size: 9pt;"
    _HEIGHT_DOT_QSS_INACTIVE   = "color: #666; font-size: 9pt;"
    _HEIGHT_STATE_QSS_ACTIVE   = "color: #ddd; font-size: 8pt;"
    _HEIGHT_STATE_QSS_INACTIVE = "color: #888; font-size: 8pt;"
    # Min/Max表示：小さな灰色キャプション + 等幅の値（未適用は暗く "—"）
    _HEIGHT_CAPTION_QSS = "color: #888; font-size: 7pt; font-weight: bold;"
    _HEIGHT_VALUE_MONO = "font-family: 'Consolas', 'DejaVu Sans Mono', monospace; font-size: 10pt;"
    _HEIGHT_VALUE_QSS_ACTIVE   = "color: #ddd; " + _HEIGHT_VALUE_MONO
    _HEIGHT_VALUE_QSS_INACTIVE = "color: #666; " + _HEIGHT_VALUE_MONO

    def _make_height_clip_group(self) -> QWidget:
        """常設パネルは見出し/Min・Max表示/範囲の横棒/Edit/Resetだけ。

        Min・Max は1行で左寄せ/右寄せに並べる（横棒の両端に対応）。その下に、Z範囲全体を灰色・適用中の区間を青で描く横棒（`RangeIndicator`）を
        幅いっぱいに置く。Edit と Reset はその下に横並び・等幅で置く。見出し行の右端には
        適用中かどうか（`_applied_range is not None`）を緑●Active / 灰●Inactive で出す。
        スライダーとApplyは`HeightClipBar`（`self._bar`）へ移ったが、ここでは作るだけで
        このレイアウトには入れない（`setVisible(False)`）。`main.py`の`_setup_ui`が
        `scene.attach_bottom_overlay(panel.height_clip_bar)`で3Dビュー側へ載せる。
        """
        group = QWidget()
        self._height_clip_group = group
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        self._height_edit = False
        self._applied_range: tuple[float, float] | None = None
        self._z_bounds = (0.0, 0.0)

        # 見出し行：左に "Height Clip"、右端に適用中かどうか（● Active / ● Inactive）
        header = QHBoxLayout()
        header.setSpacing(4)
        lbl = QLabel("Height Clip")
        lbl.setStyleSheet("font-weight: bold; color: #aaa; font-size: 8pt;")
        header.addWidget(lbl)
        header.addStretch()
        self._lbl_height_dot = QLabel("●")
        header.addWidget(self._lbl_height_dot)
        self._lbl_height_active = QLabel()
        header.addWidget(self._lbl_height_active)
        layout.addLayout(header)

        # Min/Max行：左に "MIN 8.30 m"、右に "MAX 18.40 m"
        minmax = QHBoxLayout()
        minmax.setSpacing(6)
        self._lbl_height_min = QLabel()
        self._lbl_height_max = QLabel()
        for caption, value in (("MIN", self._lbl_height_min), ("MAX", self._lbl_height_max)):
            if caption == "MAX":
                minmax.addStretch()
            lbl_caption = QLabel(caption)
            lbl_caption.setStyleSheet(self._HEIGHT_CAPTION_QSS)
            minmax.addWidget(lbl_caption, 0, Qt.AlignBaseline)
            minmax.addWidget(value, 0, Qt.AlignBaseline)
        layout.addLayout(minmax)

        self._height_range_indicator = RangeIndicator()
        layout.addWidget(self._height_range_indicator)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self._btn_height_edit = QPushButton("Edit")
        self._btn_height_edit.setFocusPolicy(Qt.NoFocus)
        self._btn_height_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._btn_height_edit.clicked.connect(self._on_height_edit_clicked)
        btn_row.addWidget(self._btn_height_edit, 1)

        self._btn_height_reset = QPushButton("Reset")
        self._btn_height_reset.setFocusPolicy(Qt.NoFocus)
        self._btn_height_reset.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._btn_height_reset.clicked.connect(self._on_height_reset_clicked)
        btn_row.addWidget(self._btn_height_reset, 1)
        layout.addLayout(btn_row)

        self._bar = HeightClipBar()
        self._bar.setVisible(False)
        self._bar.sig_preview.connect(self.sig_height_range_preview.emit)
        self._bar.sig_committed.connect(self.sig_height_range_committed.emit)
        self._bar.sig_apply.connect(self._on_height_apply_clicked)
        self._bar.sig_cancel.connect(self.cancel_height_edit)
        self._bar.sig_interaction_started.connect(
            lambda: self.sig_height_interaction_toggled.emit(True))
        self._bar.sig_interaction_finished.connect(
            lambda: self.sig_height_interaction_toggled.emit(False))

        self._apply_height_edit_state()

        return group

    @property
    def height_clip_bar(self) -> HeightClipBar:
        """main.pyがscene.attach_bottom_overlayへ渡すためのHeightClipBar。"""
        return self._bar

    def _apply_height_edit_state(self):
        """_height_edit をウィジェットの見た目・有効状態へ反映する（唯一の反映点）。

        下部バーの表示/非表示もここで切り替える（不変条件）。
        """
        on = self._height_edit
        self._bar.setVisible(on)
        self._btn_height_edit.setEnabled(True)
        self._btn_height_edit.setText("Cancel" if on else "Edit")
        self._btn_height_edit.setToolTip(
            "Cancel editing (same as the bar's Cancel / Esc)" if on
            else "Edit the height clip (shows the layers above and below)")
        self._btn_height_edit.setStyleSheet(
            self._HEIGHT_EDIT_QSS_ON if on else self._HEIGHT_EDIT_QSS_OFF)
        self._btn_height_reset.setEnabled(self._applied_range is not None)
        active = self._applied_range is not None
        lo, hi = self._applied_range if active else (None, None)
        value_qss = self._HEIGHT_VALUE_QSS_ACTIVE if active else self._HEIGHT_VALUE_QSS_INACTIVE
        for value_label, value in ((self._lbl_height_min, lo), (self._lbl_height_max, hi)):
            value_label.setText(format_height_value(value))
            value_label.setStyleSheet(value_qss)
        self._height_range_indicator.set_range(self._z_bounds, self._applied_range)
        self._lbl_height_dot.setStyleSheet(
            self._HEIGHT_DOT_QSS_ACTIVE if active else self._HEIGHT_DOT_QSS_INACTIVE)
        self._lbl_height_active.setText("Active" if active else "Inactive")
        self._lbl_height_active.setStyleSheet(
            self._HEIGHT_STATE_QSS_ACTIVE if active else self._HEIGHT_STATE_QSS_INACTIVE)

    def _on_height_edit_clicked(self):
        if self._height_edit:
            self.cancel_height_edit()
        else:
            self._begin_height_edit()

    def _begin_height_edit(self):
        self._height_edit = True
        self._apply_height_edit_state()
        # 先に toggled を出す。main側がここでXY範囲を確定してからpreviewを受ける
        self.sig_height_edit_toggled.emit(True)
        if self._height_edit:        # mainが範囲を取れずにcancelした場合に備える
            self.sig_height_range_preview.emit(*self._bar.values())

    def _end_height_edit(self, restore: bool):
        """Editを抜ける唯一の出口。restore=Trueなら適用中の値へバーを戻す。"""
        if not self._height_edit:
            return
        self._height_edit = False
        if restore:
            self.set_height_bounds(*self._z_bounds, self._applied_range)
        self._apply_height_edit_state()
        self.sig_height_edit_toggled.emit(False)

    def cancel_height_edit(self):
        """Edit中なら取り消して抜ける（Esc・Close Projectからmain.pyが呼ぶ公開API）。"""
        self._end_height_edit(restore=True)

    def reset_height_clip(self):
        """Resetボタンと同じく高さクリップを解除する（範囲外選択の警告からmain.pyが呼ぶ公開API）。
        Edit中ならEditも抜ける。"""
        self._on_height_reset_clicked()

    def _on_height_apply_clicked(self):
        z_min, z_max = self._bar.values()
        self._applied_range = (z_min, z_max)
        # 先に適用させてからEditを畳む。逆順だとEdit終了の再描画が旧height_rangeで走り、
        # 適用が終わるまで古い点群が残って見える
        self.sig_height_range_changed.emit(z_min, z_max)
        self._end_height_edit(restore=False)     # 値は確定済みなので戻さない

    def _on_height_reset_clicked(self):
        self._applied_range = None
        self.sig_height_range_reset.emit()       # Applyと同じく解除を先に（Edit中のReset）
        self._end_height_edit(restore=False)
        self.set_height_bounds(*self._z_bounds)  # バーを全開に戻す（従来どおり）

    def set_height_bounds(self, z_min: float, z_max: float,
                           current: tuple[float, float] | None = None):
        """高さクリップバーの範囲をデータのZ範囲(z_min, z_max)に合わせる。

        current を渡すと、バーの現在値をその範囲に設定する（クランプ後のheight_range適用中の
        値を渡す想定）。Noneなら現在値も全範囲(z_min, z_max)にする（フィルタ未適用のとき）。
        Cancelの戻し先として使う _applied_range もここで更新し、Resetの有効状態と
        Rangeラベルも合わせて更新する。
        """
        self._applied_range = current
        self._z_bounds = (z_min, z_max)
        self._bar.set_bounds(z_min, z_max, current)
        self._apply_height_edit_state()

    def set_height_clip_enabled(self, enabled: bool):
        """Height Clipグループ全体の有効/無効を切り替える（何もロードされていない場合）。"""
        if not enabled:
            # 全アンロード等でグループが死ぬとき、Editを残すとレイヤが空中に残る
            self._end_height_edit(restore=False)
        self._height_clip_group.setEnabled(enabled)
        self._apply_height_edit_state()   # 再有効化後もバーは非Editのまま隠しておく

    def set_project_open(self, is_open: bool):
        """プロジェクトが開いているかをプロジェクト3ボタンに反映する。

        `Close Project` は開いているときだけ押せる。`New Project` / `Open Project`
        はその逆で、**開いている間は押せない** —— 乗り換えを必ず `Close Project`
        経由にして、ロード済みプールの破棄と未保存分の保存が、ユーザーの意図しない
        タイミングで暗黙に走らないようにするため。
        起動直後と Close 直後は False で、`MistApp._open_project` が成功したときに
        True になる。
        `Import LAS` / `Export LAS` は従来どおり押せて、押したときに
        警告ダイアログで断る。
        """
        self._btn_close_project.setEnabled(is_open)
        self._btn_new_project.setEnabled(not is_open)
        self._btn_open_project.setEnabled(not is_open)

    def set_status(self, text: str):
        self._lbl_status.setText(text)

    def set_hide_button_enabled(self, enabled: bool):
        self._btn_hide.setEnabled(enabled)
        self._btn_invert.setEnabled(enabled)
        self._btn_create_tree.setEnabled(enabled)
        self._btn_clear_selection.setEnabled(enabled)
        self._btn_assign.setEnabled(enabled)
        self._btn_unassign.setEnabled(enabled)
        for b in self._sem_set_buttons.values():
            b.setEnabled(enabled)

    # ──────────────────────────────────────
    # 内部スロット
    # ──────────────────────────────────────

    def _set_mode_buttons(self, active: str | None):
        """active('polygon'|'center'|'identify'|None) のボタンだけ有効、他は無効化する。

        3つのモード(ポリゴン選択/回転中心ピック/所属表示ピック)は同時に1つしか
        アクティブにできないため、いずれかが開始したら残り2つを押下不可にする。
        active=None で全ボタンを再有効化する。
        """
        self._btn_polygon.setEnabled(active in (None, "polygon"))
        self._btn_center_pick.setEnabled(active in (None, "center"))
        self._btn_identify.setEnabled(active in (None, "identify"))

    def _on_polygon_clicked(self):
        self._btn_polygon.setStyleSheet(
            "QToolButton { background-color: #4d1e1e; }" + _DISABLED_QSS
        )
        self._set_mode_buttons("polygon")
        self.sig_polygon_select.emit()

    def reset_polygon_button(self):
        """選択終了・キャンセル後にボタンを戻す"""
        self._btn_polygon.setStyleSheet(
            "QToolButton { background-color: #1e4d1e; }" + _DISABLED_QSS
        )
        self._set_mode_buttons(None)

    def _on_center_pick_clicked(self):
        self._btn_center_pick.setStyleSheet(
            f"QPushButton {{ background-color: #4d1e1e; {_VIEW_BTN_LAYOUT} }}" + _DISABLED_QSS
        )
        self._btn_center_pick.setText("Pick point... (Esc to cancel)")
        self._set_mode_buttons("center")
        self.sig_center_pick.emit()

    def reset_center_pick_button(self):
        """ピック終了・キャンセル後にボタンを戻す"""
        self._btn_center_pick.setStyleSheet(
            f"QPushButton {{ background-color: #1e3a4d; {_VIEW_BTN_LAYOUT} }}" + _DISABLED_QSS
        )
        self._btn_center_pick.setText("Set Center")
        self._set_mode_buttons(None)

    def _on_identify_clicked(self):
        self._btn_identify.setStyleSheet(
            f"QPushButton {{ background-color: #4d1e1e; {_VIEW_BTN_LAYOUT} }}" + _DISABLED_QSS
        )
        self._btn_identify.setText("Pick point... (Esc to cancel)")
        self._set_mode_buttons("identify")
        self.sig_identify_pick.emit()

    def reset_identify_button(self):
        """所属表示ピック終了・キャンセル後にボタンを戻す"""
        self._btn_identify.setStyleSheet(
            f"QPushButton {{ background-color: #1e3a4d; {_VIEW_BTN_LAYOUT} }}" + _DISABLED_QSS
        )
        self._btn_identify.setText("Identify Point")
        self._set_mode_buttons(None)
