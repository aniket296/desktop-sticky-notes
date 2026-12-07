@echo off
setlocal EnableExtensions

cd /d "%~dp0\.."

echo [Step 1] Building standalone Windows executable...
call scripts\build_exe.bat
if errorlevel 1 (
    echo [Error] Standalone executable build failed. Aborting installer pipeline.
    exit /b 1
)

echo [Step 2] Locating Inno Setup 6 compiler ^(ISCC.exe^)...
set "ISCC_PATH="

if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if "%ISCC_PATH%"=="" if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if "%ISCC_PATH%"=="" if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC_PATH=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if "%ISCC_PATH%"=="" (
    for /f "delims=" %%I in ('where ISCC.exe 2^>nul') do set "ISCC_PATH=%%I"
)

if "%ISCC_PATH%"=="" goto :no_iscc

echo [Step 3] Compiling Windows Installer with "%ISCC_PATH%"...
"%ISCC_PATH%" "installer\setup.iss"
if errorlevel 1 (
    echo [Error] Inno Setup compilation failed.
    exit /b 1
)

echo [Success] Windows Installer built at: %CD%\dist_installer\DesktopStickyNotes_Setup.exe
endlocal
exit /b 0

:no_iscc
echo.
echo ============================================================================
echo [Notice] Inno Setup 6 (ISCC.exe) was not found on this machine.
echo Your standalone executable is ready to run directly at:
echo   %CD%\dist\DesktopStickyNotes.exe
echo.
echo To build the Windows Setup Installer (DesktopStickyNotes_Setup.exe), install
echo Inno Setup 6 from: https://jrsoftware.org/isdl.php
echo and re-run scripts\build_installer.bat
echo ============================================================================
endlocal
exit /b 0
