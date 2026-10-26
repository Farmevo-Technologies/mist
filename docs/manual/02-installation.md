# 2. Installation

## System requirements

| Item | Requirement |
|---|---|
| OS | Windows 10 or 11, 64-bit |
| Graphics | OpenGL 2.1 or later (integrated graphics such as Intel UHD is enough) |
| Permissions | No administrator rights needed |
| Python | Not needed |

<!-- TODO(author): add recommended memory (e.g. 16 GB), SSD, and a mouse with a wheel. -->

MIST draws the 3D view with OpenGL. **Remote Desktop sessions and virtual machines often do
not provide OpenGL**, and the 3D view may stay blank there. Run MIST on the computer itself.

A mouse with a scroll wheel is strongly recommended. Rotating and zooming with a touchpad is
possible but slow.

## Installing

1. Open the [Releases page](https://github.com/junpei-kariyazono/mist/releases) and download
   `MIST-<version>-setup.exe` from the latest release.
2. Run the installer.
3. If Windows shows **"Windows protected your PC"**, click **More info**, then **Run anyway**.
   This appears because MIST is not code-signed.
4. Start MIST from the **Start menu** (or the desktop shortcut, if you chose one).

📷 *Screenshot: the SmartScreen dialog with "More info" highlighted (`smartscreen.png`)*

MIST is installed for your user account only, in `%LOCALAPPDATA%\Programs\MIST`.

### If you cannot use the installer

Download `MIST-<version>-win64.zip` instead, extract it anywhere, and run `MIST\MIST.exe`.

### Checking the download (optional)

Each release includes `SHA256SUMS.txt`. To check a file, open PowerShell in the download
folder and run:

```powershell
Get-FileHash .\MIST-<version>-setup.exe -Algorithm SHA256
```

The value should match the line for that file in `SHA256SUMS.txt`.

## Updating

Download the new `setup.exe` and run it. If MIST is running, the installer closes it first.
Your projects are stored separately from the application and are not affected.

> **Note:** A newer version of MIST may change the project format. A project saved by a newer
> version may not open in an older one. If several people share projects, update everyone at
> the same time.

<!-- TODO(author): confirm this wording once a format change actually happens. -->

## Uninstalling

Open Windows **Settings → Apps**, find **MIST**, and choose **Uninstall**.
Your project folders are not deleted.
