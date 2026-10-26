# 5. Working with MIST

Step-by-step guides for each task. For a first walkthrough, see the
[Quick Start](03-quick-start.md).

- [Projects](#projects)
- [Importing LAS files](#importing-las-files)
- [Loading and unloading](#loading-and-unloading)
- [Loading neighbors](#loading-neighbors)
- [Moving around the 3D view](#moving-around-the-3d-view)
- [Selecting points](#selecting-points)
- [Hiding points](#hiding-points)
- [Limiting the view to a height range](#limiting-the-view-to-a-height-range)
- [Creating a tree](#creating-a-tree)
- [Fixing a tree](#fixing-a-tree)
- [Showing, locking, and coloring](#showing-locking-and-coloring)
- [Checking which tree a point belongs to](#checking-which-tree-a-point-belongs-to)
- [Tracking progress with Advance](#tracking-progress-with-advance)
- [Measuring distance between clouds (C2C)](#measuring-distance-between-clouds-c2c)
- [Exporting LAS files](#exporting-las-files)
- [Deleting a source](#deleting-a-source)

---

## Projects

### Creating a project

1. Click **New Project**.
2. Enter a **Project name** and choose a **Location** (the parent folder).
3. Click **OK**. MIST creates the folder `<Location>\<Project name>` and opens it.

If a folder with that name already exists and is not empty, MIST asks before turning it into
a project. Existing files in it are left alone.

### Opening a project

1. Click **Open Project**.
2. Select the project folder (the folder that contains `project.json`) and click
   **Select Folder**.

If you select a folder that is not a MIST project, MIST tells you so and does nothing.

### Closing a project

Click **Close Project**. Your work is already saved automatically.

To switch to another project, close the current one first. **New Project** and
**Open Project** are unavailable while a project is open.

> **Keep your project folders outside the MIST installation folder.** Store them in
> Documents, on a data drive, or anywhere else you back up.

---

## Importing LAS files

1. Click **Import LAS**.
2. Select one or more `.las` or `.laz` files. You can select many files at once.
3. Click **Open**.

A progress window shows each file as it is read. When it finishes, each file appears as a
source in the **Project** list. Imported sources are **not loaded**; right-click one and choose
**Load** to see it.

Things to know:

- **Only the X, Y, Z coordinates are imported.** Intensity, classification, color, GPS time,
  and other attributes are not kept.
- **Source names must be unique.** If a selected file has the same name as a source already in
  the project — or as another selected file — nothing is imported. Rename the file and try
  again.
- The original LAS/LAZ files are not changed or moved. MIST copies the coordinates into the
  project folder.

---

## Loading and unloading

Opening a project shows the list of sources and trees, but draws nothing. You load only what
you need, which keeps MIST fast and memory use low.

| To | Do this |
|---|---|
| Load a source or tree | Right-click it in the **Project** list → **Load** |
| Unload it | Right-click it → **Unload** |
| Unload everything | Click **Unload All** at the bottom of the **Loaded** list |

Loaded items are listed in the **Loaded** list.

You can load a tree without loading the source it came from. This is useful for checking or
fixing a tree on its own.

---

## Loading neighbors

A tree near the edge of a file often continues into the next file. **Load Neighbors** finds
the sources and trees around the one you are working on.

1. Right-click a source or tree → **Load Neighbors**.
2. Set **Search distance** (in meters; default 1.00 m) and click **Search**.
3. MIST lists every source and tree whose bounding box is within that distance, grouped
   under **Source** and **Tree**. Check the ones you want.
4. Click **Apply** to load them.

📷 *Screenshot: the Load Neighbors dialog (`load-neighbors.png`)*

The search uses bounding boxes, so it may list items that look close on the map but have no
points right next to yours. The search distance is remembered until you quit MIST.

---

## Moving around the 3D view

| To | Do this |
|---|---|
| Rotate | Drag with the left mouse button |
| Pan | Drag with the right mouse button |
| Zoom | Scroll the mouse wheel |
| Look from a fixed direction | Click a view preset (**Top**, **Front**, **Iso**, …) |
| Fit all visible points in the view | Click **Fit** |
| Rotate around a specific point | Click **Set Center**, then click the point |

**Set Center** is the quickest way to inspect one tree closely: set the center on its trunk,
then rotate around it. Press **Esc** to cancel before clicking.

---

## Selecting points

Selection works on what you see on screen. A polygon selects every visible point inside it,
**at any depth** — points in front of and behind your target are included.

1. Click **Start** (or press **Space**). The button turns red.
2. Left-click to place each corner of the polygon.
3. Right-click to finish. You need at least three corners.

Press **Esc** to cancel a polygon you are drawing.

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

---

## Hiding points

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

Hiding is not saved with the project.

---

## Limiting the view to a height range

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

---

## Creating a tree

1. Select the points of the tree.
2. Click **Create Tree**.
3. Enter a name and click **OK**. The default is `tree_` followed by the next number.

The selected points move into the new tree and the project is saved automatically.

If the selection includes points that already belong to another tree, those points move to
the new tree, and the other tree is saved without them. This is how you split a tree or move
branches from one tree to another.

---

## Fixing a tree

### Moving points from one tree to another

1. Load both trees (and the source, if you need unassigned points too).
2. Select the points that belong to the other tree.
3. Click **Create Tree** to make them a new tree.

<!-- TODO(author): there is no "add to existing tree" command yet. If one is planned,
     describe it here; otherwise describe the recommended way to merge two trees. -->

### Renaming a tree

Right-click the tree → **Rename**, type the new name, and press **Enter**.
Tree names must be unique within the project.

### Returning a tree to unassigned

If a tree is wrong, you can dissolve it:

1. Right-click the tree → **Return to Unassigned**.
2. Confirm.

The tree is deleted and its points go back to their sources as unassigned points. If a
source is not loaded, its returned points will appear the next time you load it.

There is no Undo command for this in MIST. Treat it as permanent.

<!-- TODO(author): the dialog says this "can only be undone until the next save". Explain
     how a user would actually recover the previous revision, or remove that sentence. -->

---

## Showing, locking, and coloring

Each row in the **Loaded** list has three toggles.

**Eye — show or hide.** Hides a whole source or tree. Use it to look at one tree on its own.
Click the eye in the list header to show or hide everything.

**Lock — protect from selection.** Points in a locked source or tree cannot be selected,
even when they are visible. Lock finished trees so your next polygon cannot take points
from them by accident.

**Color swatch — change the color.** Click it and choose a color.

Colors, eye, and lock settings are **not saved**. They return to their defaults each time you
open the project.

---

## Checking which tree a point belongs to

1. Click **Identify Point**.
2. Click a point in the 3D view.

The status line shows `source / <name>` or `tree / <name>`, and that source or tree is
highlighted. Press **Esc** to clear the highlight.

You can also click a row in the **Loaded** list to highlight it in the 3D view.

---

## Tracking progress with Advance

Click the table button in the **Project** list header to open **Advance**. It has two tabs:

- **Source** — points, unassigned points, progress (*Done* when every point is assigned),
  size (ΔX, ΔY, ΔZ), position, and memory needed to load
- **Tree** — points, how many sources it spans, its main source, size, position, and whether
  it has unsaved changes

Type part of a name in **Search** to filter the list. Several words separated by spaces must
all match. Use the buttons in the **Actions** column to load, unload, or load neighbors
without leaving the table.

📷 *Screenshot: the Advance window (`advance.png`)*

The table button in the **Loaded** list header opens **Advance (Loaded)**, which shows the
same kind of values measured from what is loaded right now.

---

## Measuring distance between clouds (C2C)

**Advance (Loaded)** can measure the shortest distance between one loaded cloud and each of
the others. This helps you find trees that touch or overlap.

1. Load at least two sources or trees.
2. Click the table button in the **Loaded** list header.
3. Choose a cloud in **C2C target** and click **Compute**.

The **C2C (m)** column shows the shortest distance from each cloud to the target. The same
value can be shown in the Loaded list by choosing **C2C** with the ⇅ button.

Large clouds are thinned to about 10% before measuring, so the result can be slightly larger
than the true distance. The result is cleared when you load or unload anything.

---

## Exporting LAS files

1. Click **Export LAS**.
2. In **Select Clouds to Export**, check the sources and trees you want. Use the checkbox on
   a group header to select or clear the whole group.
3. Click **OK** and choose an output folder.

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

---

## Deleting a source

You can remove a source that was imported by mistake.

1. Right-click the source → **Delete Source**.
2. Confirm.

A source can be deleted only if **none of its points belong to a tree**. If some do, first
return those trees to unassigned. The original LAS file on your disk is not affected.

There is no Undo command for this in MIST. Treat it as permanent.
