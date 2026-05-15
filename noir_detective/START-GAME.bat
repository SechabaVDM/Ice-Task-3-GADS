@echo off
cd /d "%~dp0"
echo Noir Detective — starting local server...
echo.

where node >nul 2>&1
if %errorlevel%==0 (
  start "" "http://localhost:8080"
  node serve.js
  goto :done
)

where python >nul 2>&1
if %errorlevel%==0 (
  start "" "http://localhost:8080"
  python -m http.server 8080
  goto :done
)

where py >nul 2>&1
if %errorlevel%==0 (
  start "" "http://localhost:8080"
  py -3 -m http.server 8080
  goto :done
)

echo ERROR: Neither Node.js nor Python was found.
echo.
echo Install one of these, then run this file again:
echo   Node:   https://nodejs.org/
echo   Python: https://www.python.org/downloads/
echo.
pause

:done
