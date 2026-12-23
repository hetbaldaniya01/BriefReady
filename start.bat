@echo off
title BriefReady
cd /d "%~dp0"
call :find_python
if not defined PY goto :no_python
%PY% run.py
set "EXITCODE=%ERRORLEVEL%"
echo.
if not "%EXITCODE%"=="0" echo BriefReady could not start. Read the message above.
pause
exit /b %EXITCODE%

:no_python
echo.
echo Python 3.10 or newer is needed but was not found.
echo 1. Go to https://www.python.org/downloads/ and install the latest Python 3.
echo 2. On the first installer screen, tick "Add python.exe to PATH".
echo 3. Run start.bat again.
echo.
pause
exit /b 1

:find_python
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if defined PY goto :eof
python -c "import sys" >nul 2>nul && set "PY=python"
goto :eof
