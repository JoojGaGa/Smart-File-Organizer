# -*- coding: utf-8 -*-
import subprocess, sys, os, time
LOG = r'D:\work\python\p_work\_flask_launch.log'
PY = r'D:\work\python\p_work\.venv\Scripts\python.exe'

startup = (
    'import sys, os\n'
    'sys.path.insert(0, r"D:\\work\\python\\p_work")\n'
    'os.chdir(r"D:\\work\\python\\p_work")\n'
    'import web_app\n'
    'web_app.app.run(host="0.0.0.0", port=5000, threaded=True, use_reloader=False)\n'
)

with open(r'D:\work\python\p_work\_flask_runner.py', 'w', encoding='utf-8') as f:
    f.write(startup)

proc = subprocess.Popen(
    [PY, r'D:\work\python\p_work\_flask_runner.py'],
    stdout=open(LOG, 'w', encoding='utf-8'),
    stderr=subprocess.STDOUT,
    cwd=r'D:\work\python\p_work',
    creationflags=0x00000008 if sys.platform == 'win32' else 0,
)
print(f'PID={proc.pid}')
time.sleep(4)
print('Done')
