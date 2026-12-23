@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [1/2] Dang tao moi truong ao Python...
    python -m venv .venv
    echo [2/2] Dang cai dat thu vien PySide6 va bleak...
    .venv\Scripts\pip install --upgrade pip
    .venv\Scripts\pip install -r requirements.txt
)

start "" ".venv\Scripts\pythonw.exe" -m src.main %*
