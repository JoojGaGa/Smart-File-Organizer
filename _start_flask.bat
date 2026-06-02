@echo off
cd /d D:\work\python\p_work
title Smart File Organizer Web Server
echo ==================================================
echo  Smart File Organizer - Web Server
echo ==================================================
D:\work\python\p_work\.venv\Scripts\python.exe -c "import web_app; web_app.app.run(host='0.0.0.0', port=5000, threaded=True, use_reloader=False)"
pause
