@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul 2>&1
title Windows Admin Policy Builder

REM === Build Script for WinPolicyManager ===

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found! Please install Python 3.x from python.org
    pause
    exit /b 1
)

echo [OK] Python found.

REM Install pyinstaller
echo [INFO] Installing pyinstaller...
pip install pyinstaller --quiet --disable-pip-version-check

echo [INFO] Compiling admin_tool.py to EXE...

REM Build EXE
pyinstaller --onefile --windowed --name "WinPolicyManager" --clean admin_tool.py

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo   BUILD SUCCESSFUL!
    echo ========================================
    echo.
    echo EXE location: .\dist\WinPolicyManager.exe
    echo.
    echo Usage:
    echo 1. Run WinPolicyManager.exe as Administrator
    echo 2. Configure user restrictions in GUI
    echo 3. Click Apply or Export REG for GPO
    echo.
    
    if exist "dist\WinPolicyManager.exe" (
        echo File size:
        dir dist\WinPolicyManager.exe
    )
    
    REM Cleanup option
    echo.
    set /p cleanup="Clean up build files? (Y/N): "
    if /i "!cleanup!"=="Y" (
        if exist "build" rmdir /s /q build
        if exist "WinPolicyManager.spec" del WinPolicyManager.spec
        echo Cleaned up.
    )
    
    echo.
    echo Press any key to exit...
    pause >nul
) else (
    echo.
    echo [ERROR] Build failed!
    echo Try running manually:
    echo   pyinstaller --onefile --windowed admin_tool.py
    echo.
    pause
)
