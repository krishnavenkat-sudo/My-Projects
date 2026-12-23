@echo off
cd /d "%~dp0"
python --version || (echo Install Python from python.org and tick "Add python.exe to PATH", then run this again. & pause & exit /b 1)
python -m pip install -r requirements.txt || (pause & exit /b 1)
if not exist .env copy .env.example .env
python tools\make.py 001-tiger-step-back --test || (pause & exit /b 1)
echo.
echo Ready. The test video is videos\001-tiger-step-back\preview.mp4
echo Now put your keys in .env
start notepad .env
pause
