@echo off
setlocal
cd /d "%~dp0"
if not exist "launch.py" (
  echo Extract the whole archive before starting ML Gym.
  pause
  exit /b 1
)
for %%V in (3.13 3.12 3.11) do (
  py -%%V -I -c "import sys;sys.exit(0)" >nul 2>&1
  if not errorlevel 1 (
    py -%%V -I -B -X utf8 "launch.py" %*
    goto done
  )
)
python -I -B -X utf8 "launch.py" %*
:done
if errorlevel 1 (
  echo Use Python 3.11, 3.12 or 3.13. See README.txt for troubleshooting.
  pause
  exit /b 1
)
