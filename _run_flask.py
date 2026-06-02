# -*- coding: utf-8 -*-
"""Flask server launcher - detached subprocess"""
import subprocess
import sys
import os

LOG = r"D:\work\python\p_work\_flask_launch.log"
PYTHON = r"D:\work\python\p_work\.venv\Scripts\python.exe"
APP = r"D:\work\python\p_work\web_app.py"

os.chdir(r"D:\work\python\p_work")
sys.path.insert(0, r"D:\work\python\p_work")

with open(LOG, "a", encoding="utf-8") as f:
    f.write(f"\n=== Launch attempt at ===\n")
    f.flush()
    try:
        # Start Flask as independent subprocess
        proc = subprocess.Popen(
            [PYTHON, "-c",
             "import web_app; web_app.app.run(host='0.0.0.0', port=5000, threaded=True, use_reloader=False)"],
            cwd=r"D:\work\python\p_work",
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0,
        )
        f.write(f"Started PID={proc.pid}\n")
        f.flush()
        # Read first few lines of output
        import time
        for _ in range(20):
            line = proc.stdout.readline()
            if line:
                f.write(f"[{proc.pid}] {line}")
                f.flush()
            time.sleep(0.3)
            if line and "Running on" in line:
                f.write(f"Flask is up!\n")
                f.flush()
                break
        else:
            f.write("Timeout waiting for Flask startup\n")
            f.flush()
    except Exception as e:
        import traceback
        f.write(f"ERROR: {e}\n")
        traceback.print_exc(file=f)
        f.flush()
