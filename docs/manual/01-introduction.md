# 1. Introduction

## What MIST does

Automatic tree segmentation rarely gets every tree right. MIST is built for the part that
still needs a person: looking at the point cloud in 3D, drawing around the points that
belong to one tree, and saving them as that tree.

With MIST you can:

- Import LAS and LAZ files into a project
- View large point clouds in 3D and load only the parts you are working on
- Select points by drawing a polygon on the screen, exactly as you see them
- Hide points that are in the way, and limit the view to a height range
- Save the selected points as a tree, and move points between trees
- Export trees and the remaining unassigned points as LAS files

![MIST main window with colored tree point clouds loaded](images/main-window.png)

## Key ideas

A few concepts make the rest of this manual easier to follow. See the
[Glossary](06-glossary.md) for short definitions.

**Project.** All work happens inside a project folder. You create it once with
**New Project**, then import LAS/LAZ files into it.

**Sources and trees.** Each imported file becomes a **source**. When you save selected points
as a tree, those points move out of the source and into the **tree**. Every point belongs to
exactly one place: its source (as an *unassigned* point) or one tree.

**Loading.** Opening a project does not put any points on screen. You choose which sources
and trees to **load**, so you can work on a small area of a very large dataset.

**Automatic saving.** There is no Save button. MIST saves the project every time you import
files, create a tree, rename one, or return one to unassigned, so you can close the project
at any time. Your work state — what is loaded, hidden points, eye and lock toggles, the height
clip, the selection, and the camera — is kept separately, and MIST offers to resume it the
next time you open the project, even after an unexpected exit. Colors are not kept.

## A typical workflow

1. Create a project and import your LAS/LAZ files.
2. Load one source (and its neighbors, if trees cross file boundaries), then unload the
   clouds you do not need.
3. Draw polygons to select the points of one tree; hide points in the way as you go.
4. Click **Create Tree**.
5. Unload everything and repeat for the next tree, until the source's progress reaches
   *Done*.
6. Export the trees as LAS files.

The [Workflow](04-workflow.md) chapter walks through each step in detail.
