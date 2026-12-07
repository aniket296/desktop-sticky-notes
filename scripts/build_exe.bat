@echo off
setlocal EnableExtensions

cd /d "%~dp0\.."

if not exist ".venv\Scripts\python.exe" (
    echo [Setup] Creating Python virtual environment...
    python -m venv .venv
    if errorlevel 1 exit /b 1
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt pytest pyinstaller
    if errorlevel 1 exit /b 1
)

call ".venv\Scripts\activate.bat"

echo [1/3] Running automated unit tests...
python -m pytest
if errorlevel 1 (
    echo [Error] Unit tests failed. Aborting build.
    exit /b 1
)

echo [2/3] Generating multi-resolution icon asset...
python scripts\generate_icon.py
if errorlevel 1 (
    echo [Error] Icon generation failed.
    exit /b 1
)

echo [3/3] Building standalone Windows executable with PyInstaller...
pyinstaller --clean --noconfirm build_windows.spec
if errorlevel 1 (
    echo [Error] PyInstaller build failed.
    exit /b 1
)

if not exist "dist\DesktopStickyNotes.exe" (
    echo [Error] Expected dist\DesktopStickyNotes.exe was not produced.
    exit /b 1
)

echo [Success] Built standalone executable: %CD%\dist\DesktopStickyNotes.exe
endlocal
exit /b 0
