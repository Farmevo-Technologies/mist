<p align="center">
  <img src="../fig/icon.png" alt="MIST logo" width="112">
</p>

<h1 align="center">MIST User Manual</h1>

<p align="center">
  <strong>A 3D tool dedicated to manual correction of individual-tree segmentation results.</strong><br>
  Lightweight and intuitive, it provides the essential tools for the task.
</p>

<p align="center">
  <a href="manual/02-installation.md">📦 Installation</a> ·
  <a href="manual/04-workflow.md">🚀 Workflow</a> ·
  <a href="manual/05-shortcuts.md">⌨️ Shortcuts</a> ·
  <a href="https://github.com/junpei-kariyazono/mist/issues">💬 Get help</a>
</p>

![MIST interface showing point-cloud inspection, polygon selection, and tree isolation in 3D](../fig/mist_overview.png)

## 🚀 Start here

MIST is a Windows application for inspecting initial individual-tree segmentation results
in 3D and correcting them manually. Load the point clouds you need, select and reassign
points to correct tree boundaries, and export the corrected result.

1. **Set up MIST** — follow the [installation guide](manual/02-installation.md).
2. **Create your first tree** — follow the [Workflow](manual/04-workflow.md) step by step (about five minutes).
3. **Keep the controls handy** — open the [keyboard and mouse reference](manual/05-shortcuts.md).

> [!IMPORTANT]
> In the current version, import initial tree segmentation results as **one LAS/LAZ file per
> tree**. Splitting point clouds during import is planned for a future release.

## 📚 Explore the manual

Read in order for a complete walkthrough, or jump straight to the chapter you need.

| Chapter | Guide | What you'll find |
| :---: | --- | --- |
| 01 | 🌲 [Introduction](manual/01-introduction.md) | What MIST does; projects, sources, trees, and automatic saving |
| 02 | 📦 [Installation](manual/02-installation.md) | System requirements, setup, updates, and uninstalling |
| 03 | 🖥️ [The Main Window](manual/03-interface.md) | Every button and list in the left panel, 3D view, and right panel |
| 04 | 🚀 [Workflow](manual/04-workflow.md) | The whole job step by step, from a new project to exported trees |
| 05 | ⌨️ [Keyboard and Mouse Reference](manual/05-shortcuts.md) | Selection keys, view controls, and mouse actions |
| 06 | 📖 [Glossary](manual/06-glossary.md) | Short definitions of the terms used throughout MIST |

## 🎯 Jump to a task

| I want to… | Go to |
| --- | --- |
| Create a project folder | [Setting up a project](manual/04-workflow.md#step-1-set-up-a-project) |
| Bring point clouds into a project | [Importing LAS files](manual/04-workflow.md#step-2-import-las-files) |
| See the points after importing | [Load what you need](manual/04-workflow.md#step-3-load-what-you-need) |
| Work on a tree that crosses file boundaries | [Loading neighbors](manual/04-workflow.md#loading-neighbors) |
| Find which loaded clouds touch my tree | [Keep only the clouds you need](manual/04-workflow.md#step-4-keep-only-the-clouds-you-need) |
| Select a tree and clear the view around it | [Selecting points](manual/04-workflow.md#selecting-points) · [Hiding points](manual/04-workflow.md#hiding-points) |
| Focus on trunks or a slice of the canopy | [Limiting the view to a height range](manual/04-workflow.md#limiting-the-view-to-a-height-range) |
| Save the results as LAS files | [Exporting LAS files](manual/04-workflow.md#step-7-export-las-files) |
| Pick up where I left off | [Resuming previous work](manual/04-workflow.md#resuming-previous-work) |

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

See the [full keyboard and mouse reference](manual/05-shortcuts.md) for height clip controls and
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

📄 MIST is distributed under the [GNU General Public License v3](../LICENSE).
Return to the [project README](../README.md) for the project overview.
