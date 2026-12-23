@echo off
title Allow phone access to BriefReady
net session >nul 2>&1
if errorlevel 1 (
  echo Administrator permission is needed. Click Yes in the window that appears.
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b 0
)
netsh advfirewall firewall delete rule name="BriefReady phone access" >nul 2>&1
netsh advfirewall firewall add rule name="BriefReady phone access" dir=in action=allow protocol=TCP localport=8000 profile=private
echo.
echo Done. Phones on this Wi-Fi can now open BriefReady on port 8000.
echo Your Wi-Fi network must be set to Private in Windows Settings.
echo.
pause
exit /b 0
