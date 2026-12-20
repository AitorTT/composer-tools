@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\pythonw.exe" (
    echo [Composer] venv not found. Recreate it first with:
    echo     py -3.12 -m venv venv ^&^& venv\Scripts\pip install music21 ttkbootstrap
    pause
    exit /b 1
)
start "" "venv\Scripts\pythonw.exe" gui.py
