@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [LOI] Khong tim thay Python. Vui long cai Python 3.10+ tu https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Dang tao moi truong ao Python...
    python -m venv .venv
    if errorlevel 1 (
        echo [LOI] Khong the tao moi truong ao .venv
        pause
        exit /b 1
    )
)

echo [2/3] Dang cai dat thu vien va PyInstaller...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\pip.exe install -r requirements.txt pyinstaller
if errorlevel 1 (
    echo [LOI] Cai dat thu vien that bai.
    pause
    exit /b 1
)

echo [3/3] Dang dong goi AirPodsMonitor.exe (single-file)...
.venv\Scripts\pyinstaller.exe --noconfirm --clean AirPodsMonitor.spec
if errorlevel 1 (
    echo [LOI] Dong goi that bai.
    pause
    exit /b 1
)

echo.
echo ========================================================
echo   HOAN TAT! File .exe doc lap nam tai:
echo   dist\AirPodsMonitor.exe
echo ========================================================
pause
