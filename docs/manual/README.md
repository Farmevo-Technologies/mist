<p align="center">
  <img src="../../fig/icon.png" alt="MIST logo" width="112">
</p>

<h1 align="center">MIST User Manual</h1>

<p align="center">
  <strong>A 3D tool dedicated to manual correction of individual-tree segmentation results.</strong><br>
  Lightweight and intuitive, it provides the essential tools for the task.
</p>

<p align="center">
  <a href="02-installation.md">📦 Installation</a> ·
  <a href="03-quick-start.md">🚀 Quick Start</a> ·
  <a href="06-shortcuts.md">⌨️ Shortcuts</a> ·
  <a href="https://github.com/junpei-kariyazono/mist/issues">💬 Get help</a>
</p>

![MIST interface showing point-cloud inspection, polygon selection, and tree isolation in 3D](../../fig/mist_overview.png)

## 🚀 Start here

MIST is a Windows application for inspecting initial individual-tree segmentation results
in 3D and correcting them manually. Load the point clouds you need, select and reassign
points to correct tree boundaries, and export the corrected result.

1. **Set up MIST** — follow the [installation guide](02-installation.md).
2. **Create your first tree** — work through the [five-minute Quick Start](03-quick-start.md).
3. **Keep the controls handy** — open the [keyboard and mouse reference](06-shortcuts.md).

> [!IMPORTANT]
> In the current version, import initial tree segmentation results as **one LAS/LAZ file per
> tree**. Splitting point clouds during import is planned for a future release.

## 📚 Explore the manual

Read in order for a complete walkthrough, or jump straight to the chapter you need.

| Chapter | Guide | What you'll find |
| :---: | --- | --- |
| 01 | 🌲 [Introduction](01-introduction.md) | What MIST does; projects, sources, trees, and automatic saving |
| 02 | 📦 [Installation](02-installation.md) | System requirements, setup, updates, and uninstalling |
| 03 | 🚀 [Quick Start](03-quick-start.md) | Your first tree, from a new project to an exported LAS file |
| 04 | 🖥️ [The Main Window](04-interface.md) | A tour of the left panel, 3D view, and right panel |
| 05 | 🛠️ [Working with MIST](05-tasks.md) | Step-by-step guides for everyday tasks |
| 06 | ⌨️ [Keyboard and Mouse Reference](06-shortcuts.md) | Selection keys, view controls, and mouse actions |
| 07 | 📖 [Glossary](07-glossary.md) | Short definitions of the terms used throughout MIST |

## 🎯 Jump to a task

| I want to… | Go to |
| --- | --- |
| Bring point clouds into a project | [Importing LAS files](05-tasks.md#importing-las-files) |
| See the points after importing | [Loading and unloading](05-tasks.md#loading-and-unloading) |
| Work on a tree that crosses file boundaries | [Loading neighbors](05-tasks.md#loading-neighbors) |
| Select a tree and clear the view around it | [Selecting points](05-tasks.md#selecting-points) · [Hiding points](05-tasks.md#hiding-points) |
| Focus on trunks or a slice of the canopy | [Limiting the view to a height range](05-tasks.md#limiting-the-view-to-a-height-range) |
| Correct points assigned to the wrong tree | [Fixing a tree](05-tasks.md#fixing-a-tree) |
| Save the results as LAS files | [Exporting LAS files](05-tasks.md#exporting-las-files) |

> [!TIP]
> Imported files are **not loaded automatically**. Right-click a source in the **Project**
> list and choose **Load** to show its points in the 3D view.

<details>
<summary><strong>⌨️ Essential controls at a glance</strong></summary>

| Action | Control |
| --- | --- |
| Rotate / pan / zoom | Left-drag / right-drag / mouse wheel |
| Start a selection polygon | <kbd>Space</kbd> |
| Add a corner / finish the polygon | Left-click / right-click |
| Clear / invert the selection | <kbd>D</kbd> / <kbd>I</kbd> |
| Hide selected points | <kbd>H</kbd> |
| Undo the last Hide | <kbd>Ctrl</kbd> + <kbd>Z</kbd> |
| Show all hidden points again | <kbd>R</kbd> |
| Cancel the current action | <kbd>Esc</kbd> |

See the [full keyboard and mouse reference](06-shortcuts.md) for height clip controls and
right-panel actions.

</details>

## 💬 Help and feedback

Report bugs and ask questions on [GitHub Issues](https://github.com/junpei-kariyazono/mist/issues).
Describe what you were doing and what happened. If MIST shows an error or closes unexpectedly,
include the newest log file.

<details>
<summary><strong>📋 Find and attach a log file</strong></summary>

1. Paste the path below into the File Explorer address bar, or click **Open Log Folder** in
   the error dialog.

   ```text
   %LOCALAPPDATA%\MIST\logs
   ```

2. Attach the newest file to your issue, along with a short description of what you were doing.

</details>

---

📄 MIST is distributed under the [GNU General Public License v3](../../LICENSE).
Return to the [project README](../../README.md) for the project overview.
