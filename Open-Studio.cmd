@echo off
cd /d "%~dp0"
set "PYTHONPATH=%CD%\src;%PYTHONPATH%"
where py >nul 2>nul
if errorlevel 1 (python -m codontrace.console.studio) else (py -3 -m codontrace.console.studio)
if errorlevel 1 pause
