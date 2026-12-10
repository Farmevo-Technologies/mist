# CLAUDE.md

## What this is

MIST: a PyQt5 + Vispy desktop app for manually segmenting individual trees out of LiDAR
point clouds (LAS/LAZ). Sources are imported into a project folder, loaded on demand,
cut with screen-space polygons, and saved as individuals (auto-save).

## Modules

- `main.py` — `MistApp`: wires signals to `TreeStore`/scene; owns `_selected`, `_redraw`
- `crash_log.py` — per-run log file, excepthook, faulthandler (installed at the top of `main.py`)
- `version.py` — `__version__`, the single source of the release version
- `packaging/` — PyInstaller spec, Inno Setup script, icon/license generators for `build.bat`
- `core/tree_store.py` — `TreeStore`: two point pools, view_state, unsaved edits
- `core/project_store.py` — the only code that reads/writes the project folder
- `core/las_io.py` — `save_las` (export)
- `core/cloud_io.py` — LAS/LAZ/PLY/PCD header probe + chunked reading (pure numpy PLY/PCD, LZF)
- `core/semantic.py` — semantic classes (ground/wood/foliage/unlabelled), colors, tree palette
- `core/labelled_export.py` — whole source + `instance_pred`/`semantic_pred` per point
- `core/smart_lasso.py` — smart lasso: lasso raster/distance, voxel graph + graph cut (scipy)
- `core/format_utils.py` — display / Height Clip bar math
- `core/adjacency.py` — bbox-only neighbor search
- `core/object_table.py` — Advance table rows
- `core/cloud_distance.py` — C2C distance
- `core/text_match.py` — Advance name search
- `core/panel_metrics.py` — right-panel value column
- `core/picking.py` — nearest visible point to a click
- `ui/left_panel.py` — `LeftPanel`: buttons, emits signals only
- `ui/height_clip_bar.py` — `HeightClipBar` floated over the 3D view in Edit
- `ui/right_panel.py` — `RightPanel`: Project / Loaded groups, context menus
- `ui/project_tree.py`, `ui/loaded_tree.py` — the two panel tree views
- `ui/scene.py` — `PointCloudScene`: layers + LOD, pick modes, projection
- `ui/camera_fit.py` — view preset / Zoom to Fit / axis compass math
- `ui/axis_compass.py` — `AxisCompass`: XYZ axis overlay at the 3D view's bottom-right
- `ui/widgets.py` — shared widgets, icon loaders
- `ui/startup_splash.py` — startup splash and `QApplication` creation (before the heavy imports)
- `ui/*_dialog.py`, `ui/select_pane.py` — modal dialogs (`import_dialog.py`: field mapping)

## Main flows

- Selection: `LeftPanel.sig_polygon_select` → `MistApp._on_start_polygon` →
  `PointCloudScene.start_polygon_selection` → `MistApp._on_polygon_selected` → `_redraw`.
  Hide: `_on_hide_selected` → `TreeStore.clip_by_indices_exclude`.
  Create Tree: `_on_create_tree` → `TreeStore.create_tree` → `TreeStore.save`.
- Height clip: `LeftPanel._begin_height_edit` → `MistApp._on_height_edit_toggled`.
  Drag → `_on_height_range_preview`; release → `_on_height_range_committed` → `_redraw_height_edit`.
  Apply: `LeftPanel._on_height_apply_clicked` → `MistApp._on_height_range_changed` →
  `TreeStore.set_height_range`, then `_end_height_edit` (apply/reset draw first, so Edit exit
  doesn't redraw the old range). Cancel/Esc: `LeftPanel.cancel_height_edit`.
- Open/close: `_on_open_project` / `_on_new_project` → `_close_current_project` →
  `_open_project` → `TreeStore.open`. `_on_close_project` → `_close_current_project`.
- Load: `_on_source_load_requested` / `_on_tree_load_requested` → `_after_load_change`.
- Import: `_on_import_las` → `ImportDialog.get_specs` → `TreeStore.import_point_clouds`
  (one tree per instance id) → optional `_load_many`.
- QC edits: `_on_set_semantic` / `_on_assign_to_tree` / `_on_unassign_selection` /
  `_on_merge_trees` → `TreeStore.set_semantic` / `assign_to_tree` / `unassign_points` /
  `merge_trees` → `_after_edit` (auto-save). Split = Create Tree from part of a tree.
- Tree selection: `PointCloudScene.on_click` (left press/release within `CLICK_SLOP_PX`) →
  `MistApp._on_scene_click` → `_set_tree_selection` (Ctrl toggles), mirrored in both panels;
  Project list Ctrl/Shift selection feeds back via `RightPanel.sig_trees_selected`. Hover:
  `on_hover` → debounced `_do_hover` (tree pools only). Emphasis is `_pool_style`: selected >
  hovered > neighbour (dimmed) — colors are brightened, never replaced, so classes stay visible.
- Isolate: `_isolate_tree` shows the tree plus `_neighbours` (bbox gap ≤ "Neighbours" radius).
- Lasso drawing: in polygon mode a left drag draws freehand and closes on release
  (`PointCloudScene._finish_polygon`); clicks + right-click still work. Long strokes are
  simplified (`smart_lasso.simplify_polygon`) before selection.
- Smart lasso (Lasso ≠ Plain): `_on_polygon_selected` → `_smart_lasso` (candidates = points
  inside + margin band, `SmartLasso` built once) → `_apply_smart` (graph cut). Mode / Snap /
  Shift+click (`_on_refine_click`) only re-solve, while `_smart["result"] is _selected`.
- Depth limit: `_on_polygon_selected` keeps the polygon hits with view depth in `_last_poly`;
  `_on_depth_changed` re-applies them (`_apply_polygon_hits`) while the selection is unchanged.

## Invariants

- A point is in exactly one pool: `loaded_sources` (unclassified) or `loaded_trees`.
  No in-memory assignment array.
- PoolKey is `("src", sid)` / `("tree", tid)`; indices are pool rows, not `local_id`.
- `visible_indices` = clip_mask ∧ eye ∧ height_range; `selectable_indices` = visible minus
  locked pools. Selection reads selectable. Change view_state only via `TreeStore` setters.
- Arrays in `xyz`, `clip_mask`, `_selected` are replaced, never mutated in place (`is` caches).
- Load/unload/create_tree/unassign/assign/merge clear the selection and `clip_history`.
- Every pool carries `semantic` (int8, one per row), sliced/concatenated with `xyz`. Edits go to
  `pending_semantic` per source; `visible_indices` also applies the class filter
  (`_effective_mask`, which returns `clip_mask` itself when every class is shown).
- `loaded_bbox`, `visible_bbox`, `visible_xyz_bounds` answer different questions; don't swap them.
- Height Clip Edit exits only via `_end_height_edit` and never changes `height_range`.
- Height clip changes keep `_selected`. Hide / Create Tree stop and offer a height reset while
  selected points are outside it. Invert ignores the height clip.
- Colors are not saved. The work state (loaded pools, Hide, eye/lock, height range, selection,
  camera) goes to `session/` (developer_guide §10): `TreeStore.export_view_snapshot` /
  `restore_view_state`, written by `MistApp._schedule_session_save` (debounced from `_redraw`).
  Masks are stored in stable ids (source = local_id space, tree = rows + ref), never pool rows.
  `session/` is outside the generations: opening a project never depends on it.
- In the generational store (`docs/developer_guide.md`) only `project.json` is ever replaced; the
  commit is `project_store.commit_catalog`. Only `json_version: 3` opens. Dirty trees can't be unloaded.
- Draw only via `set_layer` + `commit_layers`. Project via `screen_projection_matrix`
  checked by `verify_projection_matrix`; never hand-roll MVP math.

## Development rules

- No git operations (commit, push, branch, ...) unless explicitly asked.
- Run: `python main.py [project_folder]`
- Test: `.venv/Scripts/python.exe -m pytest tests/ -q`
- Build release (setup.exe + zip): `build.bat`; see `docs/distribution.md`. New runtime deps or
  data files must also work in the frozen exe (`packaging/mist.spec`).
- Refer to code by name, never line number. Design history goes in `docs/`, not here.
