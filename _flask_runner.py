import sys, os
sys.path.insert(0, r"D:\work\python\p_work")
os.chdir(r"D:\work\python\p_work")
import web_app
web_app.app.run(host="0.0.0.0", port=5000, threaded=True, use_reloader=False)
