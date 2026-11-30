# 4. Workflow

This chapter walks through the whole job, from an empty project to exported trees. The first
time, follow the steps in order. With one LAS or LAZ file that contains at least one tree, your
first tree takes about five minutes. After that, use the steps as a reference.

<!-- TODO(author): link the sample LAS on Zenodo (DOI) once it is published. -->

1. [Set up a project](#step-1-set-up-a-project)
2. [Import LAS files](#step-2-import-las-files)
3. [Load what you need](#step-3-load-what-you-need)
4. [Keep only the clouds you need](#step-4-keep-only-the-clouds-you-need)
5. [Select and isolate one tree](#step-5-select-and-isolate-one-tree)
6. [Create the tree](#step-6-create-the-tree), then repeat Steps 3–6 for the next tree
7. [Export LAS files](#step-7-export-las-files)

For what each button does, see [The Main Window](03-interface.md).

### Workflow at a glance

![Sources load from the project into the session. Create Tree saves the selection back to the project as tree_001. Export LAS reads the saved trees.](images/workflow-session.png)

Each filled dot is a selected point. Here, Sources 1, 3, and 5 contribute points to the
same tree. Source 6 is loaded for context. Click **Create Tree** and name the tree
`tree_001`. MIST saves it in the project with each point’s coordinates and original source and point IDs.

Use **Unload All** and load the sources for the next tree. When you are ready to export,
choose the saved trees in **Export LAS**. MIST reads their coordinates from the project
and writes one LAS file per tree, even if the session is empty.

---

## Step 1. Set up a project

1. Start MIST and click **New Project** in the left panel.
2. In **Project name**, enter a name for your project folder, for example `mist_tky`.
3. Next to **Location**, click **Browse...** and choose the parent folder, for example
   `C:\Users\kariyazono`.
4. Check the path shown under **Will create**. In this example, it is
   `C:\Users\kariyazono\mist_tky`. Click **OK** to create and open the project.

![The New Project dialog with the project name, parent folder, and resulting path](images/new-project.png)

*The screenshot uses `mist_test` as the project name.*

If a folder with that name already exists and is not empty, MIST asks before turning it into
a project. Existing files in it are left alone.

> **Keep your project folders outside the MIST installation folder.** Store them in
> Documents, on a data drive, or anywhere else you back up.

### Opening a project

1. Click **Open Project**.
2. Select the folder that contains `project.json` (`mist_test` in the example below).
3. Click **Select Folder** to open the project.

<img src="images/open-project.png" alt="Select a project folder dialog with mist_test selected" width="760">

If you select a folder that is not a MIST project, MIST tells you so and does nothing.

### Closing a project

Click **Close Project**. Your trees are already saved automatically.

To switch to another project, close the current one first. **New Project** and
**Open Project** are unavailable while a project is open.

### Resuming previous work

While a project is open, MIST also keeps your **work state** in the project folder: the
sources and trees you have loaded, the points you have hidden, eye and lock settings, the
applied height clip, the selection, and the camera. It is written about two seconds after you
stop working, so it survives even if MIST closes unexpectedly.

When you open a project that had something loaded, MIST asks **Resume previous work**. If MIST
did not exit normally last time, the dialog says so.

![Resume previous work dialog showing 12 sources and 0 trees in the saved session, with Yes and No buttons](images/resume-previous-work.png)

- **Yes** loads the same sources and trees again and restores everything listed above.
- **No** opens the project with nothing loaded.

Colors and the **Undo** (Ctrl+Z) history are not restored. If a source or tree changed or was
removed since the work state was written, it is skipped, and the status line says how many
items could not be restored.

---

## Step 2. Import LAS files

1. Click **Import LAS**.
2. Select the `.las` or `.laz` files you want to import. If the folder contains only the
   files for this project, click in the file list and press **Ctrl+A** to select them all.
3. Click **Open**.

<img src="images/select-las-files.png" alt="Multiple LAS files selected together in the file picker" width="760">

A progress window shows each file as it is read. When it finishes, each file appears as a
source under **Source** in the **Project** list on the right. Nothing is drawn in the 3D view
yet. Imported files are **not loaded** automatically.

Things to know:

- **Import all LAS/LAZ files for the project**, including one file per segmented tree and
  any files containing unassigned points. A branch missing from one tree may be in a
  neighboring tree's file or among the unassigned points. You can then load just the
  sources you need for each correction.
- **Tile point clouds that cover a wide area before import.** For example, if unassigned
  points span the whole plot, split them into horizontal tiles (e.g., 20 m × 20 m) so you
  can load just the tiles near the tree. Automatic tiling during import is planned for a
  future release.
- **Only the X, Y, Z coordinates are imported.** Intensity, classification, color, GPS time,
  and other attributes are not kept.
- **Source names must be unique.** If a selected file has the same name as a source already in
  the project — or as another selected file — nothing is imported. Rename the file and try
  again.
- The original LAS/LAZ files are not changed or moved. MIST copies the coordinates into the
  project folder.

---

## Step 3. Load what you need

A branch that belongs to your target tree may be in a neighboring source file. Use
**Load Neighbors** to bring the target and nearby clouds into the same 3D view.

1. In the **Project** list, right-click the source or tree you want to work on and choose
   **Load Neighbors**. This example starts from source `3033`.

   ![Context menu for source 3033 in the Project list showing Load Neighbors](images/load-neighbors-menu.png)

2. Set **Search distance** (the default is 1.00 m), then click **Search**.

   ![Load Neighbors dialog before searching, with the distance set to 1.00 m](images/load-neighbors-search.png)

3. Review the results under **Source** and **Tree**, leave the items you want checked,
   and click **Apply**. The example includes the origin and 28 neighboring sources.

   ![Search results with 29 sources checked and the Apply button below the list](images/load-neighbors.png)

4. Check the **Loaded** list and the 3D view. All 29 sources are now visible in this example.

   ![The 3D view showing the colored point clouds and the Loaded list showing 29 sources](images/load-neighbors-loaded.png)

---

## Step 4. Keep only the clouds you need

Loading neighbors often brings in more than the tree you are about to work on needs. Fewer
clouds on screen means fewer points in the way of your polygons. Use the tools below to see
which loaded sources and trees actually touch your target, then unload the rest.

### Checking which tree a point belongs to

1. Click **Identify Point**.
2. Click a point in the 3D view.

![Orange outlines mark the Identify Point button, the floating label “source / 3036.las” in the 3D view, and the matching 3036 cell in the Loaded list.](images/identify-point.png)

The status line shows `source / <name>` or `tree / <name>`, and that source or tree is
highlighted. Press **Esc** to clear the highlight.

You can also click a row in the **Loaded** list to highlight it in the 3D view, or click its
eye to hide it for a moment and see what is behind it.

### Measuring distance between clouds (C2C)

With at least two clouds loaded, use C2C to estimate the shortest 3D distance from each
cloud to your target. Use the distances to decide which clouds to inspect first.

1. Click the **table icon** at the right of the **Loaded** header to open **Advance (Loaded)**.

   ![Table icon in the Loaded header](images/c2c-advance.png)

2. Under **C2C target**, choose the cloud you are working on (here, `Source / 3036`).
   Click **Compute**. The **C2C (m)** column marks that cloud as **Target** and shows
   the distance in meters for each other cloud. Click **Close** to return to the 3D view.

   ![Target set to Source / 3036, with Compute and the C2C results column outlined](images/c2c-compute.png)

3. In the **Loaded** header, click the **up/down arrows** next to the table icon and
   choose **C2C** to display the distances in the list.

   ![Loaded column menu with the up/down arrows and C2C option outlined](images/c2c-metric.png)

4. Click the **C2C** column header to sort by distance. With the arrow pointing up,
   the nearest clouds appear first and the farthest are at the bottom.

   ![Loaded list sorted by increasing C2C distance, with the target at the top](images/c2c-sort.png)

5. Start at the bottom of the sorted list. In this example, `2342` is farthest from
   the target at **5.481 m**. Click its name to highlight the cloud in the 3D view.
   If it contains no points you need for this tree, click its **eye icon** to hide it.
   Work upward, checking each cloud before hiding it.

   ![Source 2342 at 5.481 m and its eye icon marked at the bottom of the Loaded list](images/c2c-review.png)

For large clouds, MIST samples about 10% of the points, so the reported distance can
exceed the true minimum. Hidden clouds stay loaded. Loading or unloading a cloud clears
the C2C results.

### Unloading what you don't need

Right-click each cloud you do not need → **Unload**, or use **Unload** in the **Actions**
column of **Advance (Loaded)**. If you only want it out of sight for now, turn off its eye
instead.

---

## Step 5. Select and isolate one tree

1. Turn the view so that the tree you want is clearly separated from its neighbors.
2. Click **Start** in the **Selection** section (or press **Space**). The button turns red.
3. Click with the **left** mouse button around the tree to place the corners of a polygon.
4. Click the **right** mouse button to finish. You need at least three corners.

![The Start button in the Selection section](images/quick-start-btn-start.png)

📷 *Screenshot: a polygon being drawn around a tree (`quick-start-polygon.png`)*

The points inside the polygon are highlighted. If you selected too much, press **D**
(Deselect) and start again.

A polygon selects everything inside it, at any depth, so neighbors in front of and behind the
tree come along. A common way to isolate the tree first:

1. Select the tree roughly with one polygon.
2. Press **I** (or click **Invert**). Now everything *except* the tree is selected.
3. Press **H** (or click **Hide**). Only the tree remains on screen.
4. Rotate the view. If you see stray points, select them and press **H** again.
5. When only the tree is left, select all of it with one large polygon.

![The Hide and Invert buttons in the Selection section](images/quick-start-btn-invert-hide.png)

### Selecting points

Selection works on what you see on screen. A polygon selects every visible point inside it,
**at any depth** — points in front of and behind your target are included. Press **Esc** to
cancel a polygon you are drawing.

- **Each polygon adds to the selection.** Rotate the view and draw again to add more points.
- **Press D** (Deselect) to clear the selection.
- **Press I** (Invert) to swap the selection: everything selectable that was not selected
  becomes selected, and the rest is deselected.

You can select points of existing trees as well as unassigned points.

Points are **never** selected if they are:

- hidden (by **Hide**, the eye toggle, or the height clip), or
- in a **locked** source or tree.

> **Invert ignores the height clip.** It also selects points above and below the current
> height range. MIST warns you about this before **Hide** or **Create Tree**.

### Hiding points

**Hide** takes the selected points out of view so you can see what is behind them. It does
not delete anything.

1. Select the points you want out of the way.
2. Click **Hide** (or press **H**).

| To | Do this |
|---|---|
| Bring back the last hidden step | **Undo** (Ctrl+Z) |
| Bring back all hidden points | **Reset** (R) |

**Undo** remembers the last 20 hide steps. Loading or unloading anything, creating a tree,
or returning a tree to unassigned clears the selection and the Undo history. Points you hid
before that stay hidden; use **Reset** to bring them back.

Hidden points are not part of the project and never change your trees. They are kept in the
work state and come back when you [resume](#resuming-previous-work).

### Limiting the view to a height range

**Height Clip** shows only the points between two heights. It is useful for separating crowns
that touch, or for working on trunks without the canopy in the way.

1. Click **Edit** in the **Height Clip** section. A height bar appears over the 3D view.
2. Drag the lower and upper handles. The view updates as you drag.
3. Click **Apply** to keep the range, or **Cancel** (Esc) to leave it unchanged.

📷 *Screenshot: the height bar over the 3D view (`height-clip.png`)*

For fine adjustment, click a handle and use the keyboard:

| Key | Moves the handle |
|---|---|
| ← / → | One small step down / up |
| Home / End | To the lowest / highest point |

When a range is applied, the left panel shows **Active** with the **MIN** and **MAX** heights.
Click **Reset** to remove the limit.

Changing the height range keeps your selection. If part of the selection is outside the
range (and therefore not visible), **Hide** and **Create Tree** stop and offer
**Reset Height Clip** so you can review the whole selection first. After resetting, check
the selection and click the button again.

### Showing, locking, and coloring

Each row in the **Loaded** list has three toggles.

**Eye — show or hide.** Hides a whole source or tree. Use it to look at one tree on its own.
Click the eye in the list header to show or hide everything.

**Lock — protect from selection.** Points in a locked source or tree cannot be selected,
even when they are visible. Lock finished trees so your next polygon cannot take points
from them by accident.

**Color swatch — change the color.** Click it and choose a color.

Eye and lock settings come back when you [resume](#resuming-previous-work). Colors are never
kept; they return to their defaults each time you open the project.

---

## Step 6. Create the tree

1. With the points of the tree selected, click **Create Tree**.
2. Enter a name (the default is `tree_` followed by the next number, such as `tree_001`) and
   click **OK**.

![The Create Tree button in the left panel](images/quick-start-btn-create-tree.png)

The selected points move into the new tree. It gets a new color and appears under **Tree**
in the **Project** list. The project is saved automatically.

📷 *Screenshot: the new tree in its own color and in the Project list (`quick-start-tree.png`)*

If the selection includes points that already belong to another tree, those points move to
the new tree, and the other tree is saved without them. This is how you split a tree or move
branches from one tree to another.

### Moving on to the next tree

1. Click **Unload All** at the bottom of the **Loaded** list to clear the view. The new tree
   is already saved, so nothing is lost.
2. Repeat [Steps 3–6](#step-3-load-what-you-need) for the next tree, until the source's
   **Prog.** in the **Project** list reaches *Done*.

---

## Step 7. Export LAS files

1. Click **Export LAS**.
2. In **Select Clouds to Export**, check the sources and trees you want. Use the checkbox on
   a group header to select or clear the whole group.
3. Click **OK** and choose an output folder.

![The Export LAS button in the left panel](images/quick-start-btn-export-las.png)

MIST writes:

| Selected | Written to | Contents |
|---|---|---|
| A tree | `trees\<tree name>.las` | All points of the tree |
| A source | `sources\<source name>.las` | Only the source's **unassigned** points |

You do not need to load anything before exporting; MIST reads directly from the project.
Trees or sources with no points are skipped.

About the exported files:

- LAS 1.2, point format 3
- **X, Y, Z only.** No intensity, classification, color, or other attributes.
- Coordinates are stored with 1 mm precision.
- **No coordinate reference system (CRS) is written.** Assign it in your GIS software if
  needed.
