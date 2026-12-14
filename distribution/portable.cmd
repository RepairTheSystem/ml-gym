@echo off
setlocal
cd /d "%~dp0"
if not exist "runtime\python.exe" (
  echo Extract the whole archive before starting ML Gym.
  pause
  exit /b 1
)
"runtime\python.exe" -I -B -X utf8 "launch.py" %*
if errorlevel 1 (
  echo See README.txt for troubleshooting.
  pause
  exit /b 1
)
