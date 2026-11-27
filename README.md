<p align="center">
  <img src="fig/icon.png" alt="MIST logo" width="144">
</p>

<h1 align="center">MIST</h1>

<p align="center">
  Manual Individual tree Segmentation Tool
</p>

<p align="center">
  <strong>A 3D tool dedicated to manual correction of individual-tree segmentation results.</strong><br>
  Lightweight and intuitive, it provides the essential tools for the task.
</p>

<p align="center">
  <a href="https://github.com/junpei-kariyazono/mist/releases">📦 Download</a> ·
  <a href="docs/manual/03-quick-start.md">🚀 Quick Start</a> ·
  <a href="docs/manual/README.md">📚 User Manual</a> ·
  <a href="https://github.com/junpei-kariyazono/mist/issues">💬 Get help</a>
</p>

![MIST interface showing point-cloud inspection, polygon selection, and tree isolation in 3D](fig/mist_overview.png)

## 🌲 Key features

- ☁️ **On-demand loading:** Work with large LiDAR datasets by loading only the clouds you need.
- 🧊 **3D inspection:** Check tree boundaries and overlaps with neighboring trees from
  different viewpoints to find segmentation errors.
- ✂️ **Manual correction:** Select and reassign points with polygons. Hide obstructing
  points and limit the visible height range to isolate the tree you are correcting.

## 📦 Download and install

Requires **Windows 10 / 11 (64-bit)** and **OpenGL 2.1 or later**.
No complicated setup required—just download and run the installer.

Download `MIST-<version>-setup.exe` from the
[Releases page](https://github.com/junpei-kariyazono/mist/releases) and run it.
See the [installation guide](docs/manual/02-installation.md) for Windows security
prompts, the ZIP version, and updates.

## 🚀 Quick start

> [!IMPORTANT]
> In the current version, import initial tree segmentation results as **one LAS/LAZ file per tree**.
> Splitting point clouds during import is planned for a future release.

Use the buttons in the left panel:

1. **New Project** — Create a project.
2. **Import LAS** — Import LAS/LAZ files, then choose **Load** from the
   **Project** list's context menu.
3. **Start** — Draw a polygon around the points of one tree in the 3D view.
4. **Create Tree** — Save the selection as a corrected tree.
5. **Export LAS** — Export the corrected trees.

![Quick start buttons: the numbers match the steps above](fig/quick_start_buttons.png)

See the [Quick Start guide](docs/manual/03-quick-start.md) for detailed selection steps, or
browse the [User Manual](docs/manual/README.md) for the full workflow and controls.

## 💻 Tested on everyday hardware

MIST has been used to process a **1-ha TLS dataset (~64 GB)** with the following hardware:

| Component | Tested configuration |
|---|---|
| Processor | Intel Core i5 |
| Memory | 16 GB RAM |

> [!TIP]
> Clouds are loaded on demand, so **the full dataset does not need to fit in memory**.
>
> Loading is controlled per file, so we recommend splitting the remaining unsegmented
> point cloud into **small tiles** before import.

## 💬 Help and feedback

Report bugs or ask questions on [GitHub Issues](https://github.com/junpei-kariyazono/mist/issues).
If MIST shows an error or closes unexpectedly, include what you were doing and the newest log file.

<details>
<summary><strong>📋 Where to find your log file</strong></summary>

Paste `%LOCALAPPDATA%\MIST\logs` into the File Explorer address bar, or click
**Open Log Folder** in the error dialog. Attach the newest file to your issue.

</details>

## 📄 License

MIST is distributed under the [GNU General Public License v3](LICENSE).
Third-party library licenses are included in `_internal\THIRD_PARTY_LICENSES.txt`
in the installation folder.

Internal specifications (code layout and project file format) are documented separately in the
[developer guide](docs/developer_guide.md).
