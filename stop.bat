@echo off
title Stop BriefReady
cd /d "%~dp0"
call :find_python
if not defined PY goto :no_python
%PY% run.py stop
echo.
pause
exit /b 0

:no_python
echo Python was not found. Close the BriefReady window to stop the site.
pause
exit /b 1

:find_python
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if defined PY goto :eof
python -c "import sys" >nul 2>nul && set "PY=python"
goto :eof
