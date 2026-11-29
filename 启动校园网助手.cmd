@echo off
where pythonw.exe >nul 2>&1
if not errorlevel 1 (
  start "" pythonw.exe "%~dp0app.py"
  exit /b
)
where python.exe >nul 2>&1
if not errorlevel 1 (
  python.exe "%~dp0app.py"
  if errorlevel 1 pause
  exit /b
)
echo Python 3 with Tkinter was not found in PATH.
pause
