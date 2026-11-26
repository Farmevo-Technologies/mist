<p align="center">
  <img src="fig/icon.png" alt="MIST logo" width="200">
</p>

# MIST

MIST (Manual Individual tree Segmentation Tool) is a Windows application for interactively
inspecting and correcting individual-tree segmentation results in 3D.

- ☁️ **On-demand loading:** Work with large LiDAR datasets by loading only the clouds you need.
- 🧊 **3D inspection:** Inspect tree boundaries and overlaps with neighboring trees in 3D.
- ✂️ **Interactive editing:** Select points with polygons from different viewpoints, hide
  obstructing points, and limit the visible height range.

![MIST interface showing point-cloud inspection, polygon selection, and tree isolation in 3D](fig/mist_overview.png)

## 📦 Download and install

**Stable:** [Download](#)

Requires **Windows 10 / 11 (64-bit)** and **OpenGL 2.1 or later**.
Python and administrator rights are not required.

Download `MIST-<version>-setup.exe` and run it.
See the [installation guide](docs/manual/02-installation.md) for Windows security
prompts, the ZIP version, and updates.

## 🚀 Quick start

> 🔔 **Note**  
> In the current version, import initial tree segmentation results as **one LAS/LAZ file per tree**.
> Splitting point clouds during import is planned for a future release.

Use the buttons in the left panel:

1. **New Project** — Create a project.
2. **Import LAS** — Import LAS/LAZ files, then choose **Load** from the
   **Project** list's context menu.
3. **Start** — Draw a polygon around the points of one tree in the 3D view.
4. **Create Tree** — Save the selection as a corrected tree.
5. **Export LAS** — Export the corrected trees.

See the [Quick Start guide](docs/manual/03-quick-start.md) for detailed selection steps, or
browse the [User Manual](docs/manual/README.md) for the full workflow and controls.

## 💻 Tested on everyday hardware

MIST has been used to process a **1-ha TLS dataset (~64 GB)** with the following hardware:

| Component | Tested configuration |
|---|---|
| Processor | Intel Core i5 |
| Memory | 16 GB RAM |

✨ Clouds are loaded on demand, so **the full dataset does not need to fit in memory!**

## 💬 Help and feedback

Report bugs or ask questions on [GitHub Issues](https://github.com/junpei-kariyazono/mist/issues).
If MIST shows an error or closes unexpectedly, include what you were doing and the newest
log file from `%LOCALAPPDATA%\MIST\logs`. You can also open that folder with **Open Log Folder**
in the error dialog.

## 📄 License

MIST is distributed under the [GNU General Public License v3](LICENSE).
Third-party library licenses are included in `_internal\THIRD_PARTY_LICENSES.txt`
in the installation folder.

Development setup and internal specifications are documented separately in the
[developer guide](docs/developer_guide.md).
