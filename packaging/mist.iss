; mist.iss
; ========
; Inno Setup 7 (or 6) script for MIST-<version>-setup.exe. build.bat runs:
;   ISCC.exe /DAppVersion=<version> packaging\mist.iss
; It packs dist\MIST (the PyInstaller output, the same folder the zip is made from).
; Per-user install: no administrator rights needed (docs/distribution.md).

#ifndef AppVersion
  #error Pass the version: ISCC /DAppVersion=x.y.z packaging\mist.iss
#endif

#define AppName "MIST"
#define AppExe "MIST.exe"
#define AppUrl "https://github.com/junpei-kariyazono/mist"

[Setup]
; AppId identifies the installed app for upgrades and uninstall. Never change it.
AppId={{6F3B1C2E-8A4D-4E7B-9C51-2D7E0A9F4B13}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher={#AppName}
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}/issues
AppUpdatesURL={#AppUrl}/releases
; Per-user install: {autopf} becomes %LOCALAPPDATA%\Programs
PrivilegesRequired=lowest
DefaultDirName={autopf}\{#AppName}
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=..\build\packaging\mist.ico
UninstallDisplayIcon={app}\{#AppExe}
OutputDir=..\release
OutputBaseFilename={#AppName}-{#AppVersion}-setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "japanese"; MessagesFile: "compiler:Languages\Japanese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; On upgrade, remove the previous version's libraries so stale files never mix in
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\MIST\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
