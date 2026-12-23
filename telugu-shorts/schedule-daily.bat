@echo off
schtasks /Create /F /SC DAILY /ST 16:00 /TN "Deep Feels daily Short" /TR "\"%~dp0daily.bat\""
echo The Short is made every day at 4 pm while this computer is on and you are signed in.
echo To stop it: schtasks /Delete /TN "Deep Feels daily Short"
pause
