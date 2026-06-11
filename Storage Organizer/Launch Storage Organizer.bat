@echo off
setlocal
set "APP_DIR=%~dp0"
set "PYTHON=C:\Users\Garrett\Desktop\HIERARCHY\Projects\Essential Programs\Python_3.12\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
cd /d "%APP_DIR%"
start "Storage Organizer" "%PYTHON%" "%APP_DIR%storage_organizer.py"
