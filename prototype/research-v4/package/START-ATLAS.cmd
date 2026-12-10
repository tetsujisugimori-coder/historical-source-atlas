@echo off
cd /d "%~dp0"
where py >nul 2>nul || (echo Python 3 with the py launcher is required. & pause & exit /b 1)
py -3 serve_atlas.py
pause
