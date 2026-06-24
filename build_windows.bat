@echo off
REM ===========================================================================
REM build_windows.bat
REM Builds AI-Virtual-Mouse.exe (Windows) with no Python needed by end users.
REM
REM Usage:  double-click, or run from a terminal:  build_windows.bat
REM Output: dist\AI-Virtual-Mouse\AI-Virtual-Mouse.exe
REM         dist\AI-Virtual-Mouse-windows.zip
REM ===========================================================================
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo.
echo ============================================
echo   AI Virtual Mouse - Windows Build
echo ============================================
echo.

REM --- Locate Python -------------------------------------------------------
where python >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=python"
) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
        set "PYTHON=py -3"
    ) else (
        echo [ERROR] Python 3.9+ is required but was not found on PATH.
        echo         Install it from https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

REM --- Create / activate a build virtual environment -----------------------
if not exist ".venv" (
    echo Creating virtual environment...
    %PYTHON% -m venv .venv
    if errorlevel 1 ( echo [ERROR] venv creation failed. & pause & exit /b 1 )
)
call ".venv\Scripts\activate.bat"

REM --- Run the cross-platform orchestrator ---------------------------------
python build_exe.py
if errorlevel 1 (
    echo.
    echo [ERROR] Build failed. See messages above.
    pause
    exit /b 1
)

echo.
echo ============================================
echo   Build finished successfully!
echo   Executable: dist\AI-Virtual-Mouse\AI-Virtual-Mouse.exe
echo   Archive:    dist\AI-Virtual-Mouse-windows.zip
echo ============================================
echo.
pause
endlocal
