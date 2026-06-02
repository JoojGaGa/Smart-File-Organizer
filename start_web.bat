@echo off
title Smart File Organizer - Web
cd /d "D:\work\python\p_work"
if exist ".venv\Scripts\python.exe" (
    set PY=.venv\Scripts\python.exe
) else (
    set PY=python
)
echo ======================================
echo   Smart File Organizer - Web UI
echo ======================================
echo.
echo Starting server...
echo URL: http://127.0.0.1:5000
echo Ctrl+C to stop
echo.
%PY% start_server.py
pause
