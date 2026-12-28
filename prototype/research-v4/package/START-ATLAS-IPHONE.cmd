@echo off
cd /d "%~dp0"
where py >nul 2>nul || (echo Python 3 with the py launcher is required. & pause & exit /b 1)
echo Use your Windows private IPv4 address (ipconfig) and the same trusted home Wi-Fi.
py -3 serve_atlas.py --prompt-lan --no-open
pause
