@echo off
setlocal
if "%~1"=="" (
  echo Drag video files, or a folder of them, onto this file.
  pause
  exit /b
)
set "START="
for %%v in (3.14 3.13 3.12) do if not defined START py -%%v -c "" >nul 2>nul && set "START=py -%%v"
if not defined START where py >nul 2>nul && set "START=py -3"
if not defined START set "START=python"
if not exist "%USERPROFILE%\.clipping-engine\venv\ready" (
  echo First run. Installing what this needs, once.
  %START% "%~dp0setup\install.py" || (pause & exit /b 1)
)
set "SHAPE=reel"
if not exist "%~1\run.yaml" (
  choice /c RC /n /t 20 /d R /m "R: one reel of the best moments.  C: a separate clip of each.  [R] "
  if errorlevel 2 set "SHAPE=clips"
)
%START% "%~dp0_tools\clip.py" %* --shape %SHAPE% --open
pause
