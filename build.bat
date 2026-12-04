@echo off
rem build.bat - Build the MIST Windows release (setup.exe + zip) from one PyInstaller build.
rem
rem   Prerequisites: Python 3.12 (py launcher) and Inno Setup 7 (or 6). See docs/distribution.md.
rem   Output:        release\MIST-<ver>-setup.exe, release\MIST-<ver>-win64.zip, release\SHA256SUMS.txt
rem
rem   Optional environment variables:
rem     MIST_PYTHON    Python command used to create the build venv (default: py -3.12)
rem     MIST_ISCC      Full path to ISCC.exe if Inno Setup is installed somewhere unusual
rem     MIST_NO_PAUSE  Set to skip the final "press any key" (for running from a terminal)

setlocal
cd /d "%~dp0"

if not defined MIST_PYTHON set "MIST_PYTHON=py -3.12"

rem ---- Find Inno Setup first, so a missing tool fails before the long build ----
if defined MIST_ISCC set "ISCC=%MIST_ISCC%"
if not defined ISCC if exist "%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 7\ISCC.exe"
if not defined ISCC if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not defined ISCC (
    echo [ERROR] Inno Setup 7 or 6 ^(ISCC.exe^) was not found.
    echo         Install it from https://jrsoftware.org/isdl.php or set MIST_ISCC.
    goto :fail
)
echo Inno Setup: %ISCC%

rem ---- 1. Clean build venv (the development .venv is never touched) ----
echo.
echo === [1/6] Creating build venv ===
if exist .venv-build rmdir /s /q .venv-build
%MIST_PYTHON% -m venv .venv-build || goto :fail
set "PY=%CD%\.venv-build\Scripts\python.exe"
"%PY%" -m pip install --upgrade pip --quiet || goto :fail
"%PY%" -m pip install -r requirements-build.txt --quiet || goto :fail

rem (via a temp file: for /f mangles a command line that has more than one quoted part)
"%PY%" -c "from version import __version__; print(__version__)" > "%TEMP%\mist_version.txt" || goto :fail
set /p VER=<"%TEMP%\mist_version.txt"
del "%TEMP%\mist_version.txt"
if not defined VER goto :fail
echo MIST version: %VER%

rem ---- 2. Tests ----
echo.
echo === [2/6] Running tests ===
"%PY%" -m pytest tests -q -p no:cacheprovider || goto :fail

rem ---- 3. Icon and third-party licenses ----
echo.
echo === [3/6] Generating icon and license notices ===
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
mkdir build\packaging
"%PY%" packaging\make_icon.py fig\icon.png build\packaging\mist.ico || goto :fail
"%PY%" packaging\collect_licenses.py build\packaging\THIRD_PARTY_LICENSES.txt || goto :fail

rem ---- 4. PyInstaller (onedir: dist\MIST) ----
echo.
echo === [4/6] Running PyInstaller ===
"%PY%" -m PyInstaller --noconfirm --clean --distpath dist --workpath build\pyinstaller packaging\mist.spec || goto :fail

rem ---- 5. Installer and zip, both from dist\MIST ----
echo.
echo === [5/6] Building setup.exe and zip ===
if not exist release mkdir release
del /q "release\MIST-%VER%-setup.exe" "release\MIST-%VER%-win64.zip" 2>nul
"%ISCC%" /Q /DAppVersion=%VER% packaging\mist.iss || goto :fail
tar -a -c -f "release\MIST-%VER%-win64.zip" -C dist MIST || goto :fail

rem ---- 6. Checksums ----
echo.
echo === [6/6] Writing SHA256SUMS.txt ===
powershell -NoProfile -Command "Get-FileHash -Algorithm SHA256 'release\MIST-%VER%-setup.exe','release\MIST-%VER%-win64.zip' | ForEach-Object { '{0}  {1}' -f $_.Hash.ToLower(), (Split-Path $_.Path -Leaf) } | Set-Content -Encoding ascii release\SHA256SUMS.txt" || goto :fail
type release\SHA256SUMS.txt

echo.
echo Done. Upload these files from release\ to the GitHub Release v%VER%:
echo   MIST-%VER%-setup.exe
echo   MIST-%VER%-win64.zip
echo   SHA256SUMS.txt
if not defined MIST_NO_PAUSE pause
exit /b 0

:fail
echo.
echo [ERROR] Build failed. See the messages above.
if not defined MIST_NO_PAUSE pause
exit /b 1
