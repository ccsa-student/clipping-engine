@echo off
setlocal
where py >nul 2>nul && (set "START=py -3") || set "START=python"
if not exist "%USERPROFILE%\.clipping-engine\venv\ready" (
  echo First run. Installing what this needs, once.
  %START% "%~dp0setup\install.py" || (pause & exit /b 1)
)
"%USERPROFILE%\.clipping-engine\venv\Scripts\python.exe" "%~dp0_tools\studio.py"
pause
