@echo off
setlocal
cd /d "%~dp0"
python start.py --offline
if errorlevel 1 pause
