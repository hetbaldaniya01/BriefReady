@echo off
title Test BriefReady
cd /d "%~dp0"
call :find_python
if not defined PY goto :no_python
%PY% run.py test
set "EXITCODE=%ERRORLEVEL%"
echo.
if "%EXITCODE%"=="0" (echo ALL TESTS PASSED) else (echo SOME TESTS FAILED - read the messages above)
pause
exit /b %EXITCODE%

:no_python
echo Python 3.10 or newer is needed. Run start.bat first for setup instructions.
pause
exit /b 1

:find_python
py -3 -c "import sys" >nul 2>nul && set "PY=py -3"
if defined PY goto :eof
python -c "import sys" >nul 2>nul && set "PY=python"
goto :eof
