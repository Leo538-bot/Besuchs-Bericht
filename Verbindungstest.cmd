@echo off
setlocal
pushd "%~dp0"
set "SCRIPT=verbindungstest.py"
if exist "runtime\python.exe" (
  "runtime\python.exe" -B "%SCRIPT%"
) else (
  where py >nul 2>nul
  if errorlevel 1 (
    python -B "%SCRIPT%"
  ) else (
    py -3 -B "%SCRIPT%"
  )
)
popd
pause
