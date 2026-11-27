# 3. Quick Start

This chapter takes you from an empty project to your first exported tree. It takes about
five minutes.

You need one LAS or LAZ file that contains at least one tree.

<!-- TODO(author): link the sample LAS on Zenodo (DOI) once it is published. -->

## Step 1. Create a project

1. Start MIST.
2. In the left panel, click **New Project**.
3. Enter a **Project name** (for example `forest_plot_01`) and choose a **Location**.
   The dialog shows the folder it will create.
4. Click **OK**.

![The New Project button in the left panel](images/quick-start-btn-new-project.png)

📷 *Screenshot: the New Project dialog (`new-project.png`)*

## Step 2. Import a LAS file

1. Click **Import LAS**.
2. Select one or more `.las` or `.laz` files and click **Open**.

![The Import LAS button in the left panel](images/quick-start-btn-import-las.png)

The files appear under **Source** in the **Project** list on the right. Nothing is drawn in
the 3D view yet — imported files are not loaded automatically.

## Step 3. Load the source

In the **Project** list, right-click the source and choose **Load**.

![The Project list in the right panel](images/quick-start-btn-load.png)

The points appear in the 3D view. Try moving around:

| To | Do this |
|---|---|
| Rotate | Drag with the left mouse button |
| Pan | Drag with the right mouse button |
| Zoom | Scroll the mouse wheel |
| See everything | Click the **Fit** button in the **View** section |

📷 *Screenshot: one source loaded in the 3D view (`quick-start-loaded.png`)*

## Step 4. Select the points of one tree

1. Turn the view so that the tree you want is clearly separated from its neighbors.
2. Click **Start** in the **Selection** section (or press **Space**).
3. Click with the **left** mouse button around the tree to place the corners of a polygon.
4. Click the **right** mouse button to finish. You need at least three corners.

![The Start button in the Selection section](images/quick-start-btn-start.png)

The points inside the polygon are highlighted. Each new polygon **adds** to the selection,
so you can rotate the view and draw again to pick up more points.

If you selected too much, press **D** (Deselect) and start again.

> **Tip:** Points in front of or behind the tree are selected too — the polygon selects
> everything you see inside it, at any depth. To avoid that, first hide the points in the way
> (Step 5), or limit the height range with [Height Clip](05-tasks.md#limiting-the-view-to-a-height-range).

📷 *Screenshot: a polygon being drawn around a tree (`quick-start-polygon.png`)*

## Step 5. Clean up with Hide and Invert (optional)

A common way to isolate a tree:

1. Select the tree roughly with one polygon.
2. Press **I** (or click **Invert**). Now everything *except* the tree is selected.
3. Press **H** (or click **Hide**). Only the tree remains on screen.
4. Rotate the view. If you see stray points, select them and press **H** again.
5. When only the tree is left, select all of it with one large polygon.

![The Hide and Invert buttons in the Selection section](images/quick-start-btn-invert-hide.png)

Hidden points are not deleted; they are only out of view. Press **Ctrl+Z** to bring back the
last hidden step, or **R** to bring back everything.

## Step 6. Create the tree

1. Click **Create Tree**.
2. Enter a name (the default is `tree_001`, `tree_002`, …) and click **OK**.

![The Create Tree button in the left panel](images/quick-start-btn-create-tree.png)

The points get a new color and the tree appears under **Tree** in the Project list.
The project is saved automatically.

📷 *Screenshot: the new tree in its own color and in the Project list (`quick-start-tree.png`)*

## Step 7. Export the tree

1. Click **Export LAS**.
2. In **Select Clouds to Export**, check the tree and click **OK**.
3. Choose an output folder.

![The Export LAS button in the left panel](images/quick-start-btn-export-las.png)

MIST writes `trees/tree_001.las` inside that folder.

## Next steps

- Read [The Main Window](04-interface.md) for a tour of every button.
- Read [Working with MIST](05-tasks.md) for neighbors, height clipping, fixing trees, and more.
