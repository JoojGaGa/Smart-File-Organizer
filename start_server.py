# -*- coding: utf-8 -*-
"""Smart File Organizer - Web Server Launcher"""
import sys, os
sys.path.insert(0, r"D:\work\python\p_work")
os.chdir(r"D:\work\python\p_work")

try:
    from web_app import app
    print("=" * 45)
    print("  Smart File Organizer - 网页版")
    print("=" * 45)
    print("  访问地址: http://127.0.0.1:5000")
    print("  按 Ctrl+C 停止服务")
    print("=" * 45)
    app.run(host="0.0.0.0", port=5000, debug=False,
            threaded=True, use_reloader=False)
except KeyboardInterrupt:
    print("\n服务已停止。")
except Exception as e:
    import traceback
    traceback.print_exc()
    input("按回车退出...")
