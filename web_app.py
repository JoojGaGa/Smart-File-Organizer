"""
Smart File Organizer - Web Application
Flask 后端 REST API
"""
import os
import shutil
import threading
import json
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from src.organizer import Organizer
from src.rule import Rule
from src.file_item import FileItem
from src.duplicate import DuplicateDetector
from src.report import ReportGenerator

app = Flask(__name__, static_folder="web")
CORS(app)

# 全局状态
_state = {
    "status": "idle",
    "message": "就绪",
    "progress": 0,
    "root_dir": "",
    "dest_dir": "",
    "sandbox_dir": "",
    "sandbox_mode": False,
    "files": [],
    "categories": {},
    "duplicate_groups": [],
    "total_size": 0,
    "error": None,
}

_lock = threading.Lock()


def _safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default


# ============================
#  API 端点
# ============================

@app.route("/")
def index():
    return send_from_directory("web", "index.html")


@app.route("/api/state")
def get_state():
    with _lock:
        return jsonify(_state.copy())


@app.route("/api/reset", methods=["POST"])
def reset():
    """重置后端状态为初始空状态"""
    with _lock:
        _state.update({
            "status": "idle",
            "message": "就绪",
            "progress": 0,
            "root_dir": "",
            "dest_dir": "",
            "sandbox_dir": "",
            "sandbox_mode": False,
            "files": [],
            "categories": {},
            "duplicate_groups": [],
            "total_size": 0,
            "error": None,
        })
    return jsonify({"ok": True})


@app.route("/api/set-dirs", methods=["POST"])
def set_dirs():
    """设置源目录和目标目录"""
    data = request.get_json()
    root = data.get("root_dir", "").strip()
    dest = data.get("dest_dir", "").strip()
    sandbox_mode = data.get("sandbox_mode", False)

    if not os.path.isdir(root):
        return jsonify({"ok": False, "error": f"源目录不存在: {root}"}), 400

    sandbox_dir = ""
    if sandbox_mode:
        sandbox_dir = os.path.join(os.path.dirname(root) or ".", "files_sandbox_output")
        os.makedirs(sandbox_dir, exist_ok=True)
        dest = sandbox_dir
    elif not dest:
        return jsonify({"ok": False, "error": "目标目录不能为空"}), 400
    else:
        os.makedirs(dest, exist_ok=True)

    with _lock:
        _state["root_dir"] = root
        _state["dest_dir"] = dest
        _state["sandbox_dir"] = sandbox_dir
        _state["sandbox_mode"] = sandbox_mode
        _state["status"] = "idle"
        _state["message"] = "目录已设置" + ("（沙盒模拟模式）" if sandbox_mode else "") + "，请开始扫描"
        _state["files"] = []
        _state["categories"] = {}
        _state["duplicate_groups"] = []
        _state["error"] = None

    return jsonify({"ok": True, "sandbox_mode": sandbox_mode, "sandbox_dir": sandbox_dir})


@app.route("/api/scan")
def scan():
    """异步扫描目录"""
    with _lock:
        root_dir = _state["root_dir"]
        dest_dir = _state["dest_dir"]

    if not root_dir:
        return jsonify({"ok": False, "error": "请先设置源目录"}), 400

    def _do_scan():
        with _lock:
            _state["status"] = "scanning"
            _state["message"] = "正在扫描..."
            _state["progress"] = 0

        try:
            rule = Rule()
            org = Organizer(root_dir, rule=rule, dest_dir=dest_dir or None)
            files = org.scan(recursive=True)
            categories = org.get_category_stats()
            total_size = sum(f.size for f in files)

            # 序列化 FileItem -> dict
            files_data = []
            for f in files:
                files_data.append({
                    "name": f.name,
                    "path": f.path,
                    "size": f.size,
                    "extension": f.extension,
                    "category": f.category,
                    "modified": f.modified,
                })

            with _lock:
                _state["status"] = "idle"
                _state["message"] = f"扫描完成，共 {len(files)} 个文件"
                _state["progress"] = 100
                _state["files"] = files_data
                _state["categories"] = categories
                _state["total_size"] = total_size
                _state["error"] = None
        except Exception as e:
            with _lock:
                _state["status"] = "idle"
                _state["message"] = "扫描出错"
                _state["error"] = str(e)

    threading.Thread(target=_do_scan, daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/organize", methods=["POST"])
def organize():
    """执行文件整理（支持沙盒模式）"""
    with _lock:
        root_dir = _state["root_dir"]
        dest_dir = _state["dest_dir"]
        sandbox_dir = _state.get("sandbox_dir", "")
        sandbox_mode = _state.get("sandbox_mode", False)
        if not root_dir or not dest_dir:
            return jsonify({"ok": False, "error": "请先设置目录并扫描"}), 400

    def _do_organize():
        with _lock:
            _state["status"] = "organizing"
            _state["message"] = ("[沙盒模拟] " if sandbox_mode else "") + "正在整理文件..."
            _state["progress"] = 0

        try:
            rule = Rule()
            org = Organizer(root_dir, rule=rule, dest_dir=dest_dir,
                             sandbox_dir=sandbox_dir if sandbox_mode else None)
            files = []
            for fd in _state["files"]:
                f = FileItem(
                    name=fd["name"], path=fd["path"], size=fd["size"],
                    extension=fd["extension"],
                    modified=fd.get("modified", fd.get("modified_time", 0)),
                    created=fd.get("created", 0),
                    category=fd["category"],
                )
                files.append(f)

            total = len(files)
            organized = []
            skipped = []

            for i, f in enumerate(files):
                base, ext = os.path.splitext(f.name)
                dest_cat_dir = os.path.join(dest_dir, f.category)
                dest_path = os.path.join(dest_cat_dir, f.name)
                counter = 1
                while os.path.exists(dest_path):
                    new_name = f"{base}_{counter}{ext}"
                    dest_path = os.path.join(dest_cat_dir, new_name)
                    counter += 1

                try:
                    os.makedirs(dest_cat_dir, exist_ok=True)
                    if sandbox_mode:
                        with open(f.path, "rb") as src:
                            data = src.read()
                        with open(dest_path, "wb") as dst:
                            dst.write(data)
                        log_path = os.path.join(sandbox_dir, "_sandbox_log.txt")
                        with open(log_path, "a", encoding="utf-8") as log:
                            log.write(f"MOVED|{f.path}|{dest_path}\n")
                    else:
                        shutil.move(f.path, dest_path)
                    organized.append(f)
                except Exception:
                    skipped.append(f)

                pct = int((i + 1) / total * 90)
                with _lock:
                    _state["progress"] = pct
                    _state["message"] = f"整理中... {i+1}/{total}"

            categories = org.get_category_stats()

            with _lock:
                _state["status"] = "idle"
                prefix = "[沙盒模拟完成]" if sandbox_mode else "[整理完成]"
                _state["message"] = f"{prefix} 成功 {len(organized)} 个，跳过 {len(skipped)} 个"
                if sandbox_mode:
                    _state["message"] += f"（模拟输出: {sandbox_dir}）"
                _state["progress"] = 100
                _state["categories"] = categories
                # 不要清空 files，保留扫描结果供报告使用
                # _state["files"] = _state["files"]  # 保留原文件列表
                _state["error"] = None
        except Exception as e:
            with _lock:
                _state["status"] = "idle"
                _state["message"] = "整理出错"
                _state["error"] = str(e)

    threading.Thread(target=_do_organize, daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/detect-duplicates", methods=["GET", "POST"])
def detect_duplicates():
    """检测重复文件"""
    with _lock:
        files = _state["files"]
        if not files:
            return jsonify({"ok": False, "error": "请先扫描"}), 400

    def _do_detect():
        with _lock:
            _state["status"] = "detecting"
            _state["message"] = "正在计算哈希..."

        try:
            file_items = []
            for fd in files:
                file_items.append(FileItem(
                    name=fd["name"], path=fd["path"], size=fd["size"],
                    extension=fd["extension"],
                    modified=fd.get("modified", fd.get("modified_time", 0)),
                    created=fd.get("created", 0),
                    category=fd["category"]
                ))

            detector = DuplicateDetector()
            groups = detector.scan(file_items, workers=4)
            groups_data = []
            for group in groups:
                groups_data.append([{
                    "name": f.name, "path": f.path, "size": f.size
                } for f in group])

            with _lock:
                _state["status"] = "idle"
                _state["message"] = f"发现 {len(groups)} 组重复文件"
                _state["duplicate_groups"] = groups_data
                _state["progress"] = 100

        except Exception as e:
            with _lock:
                _state["status"] = "idle"
                _state["error"] = str(e)

    threading.Thread(target=_do_detect, daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/delete-duplicates", methods=["POST"])
def delete_duplicates():
    """删除重复文件"""
    data = request.get_json() or {}
    indices = data.get("groups_to_delete", [])  # 要删除的组索引列表

    def _do_delete():
        with _lock:
            _state["status"] = "organizing"
            _state["message"] = "正在删除..."

        try:
            groups = _state.get("duplicate_groups", [])
            detector = DuplicateDetector()
            deleted_count = 0

            for idx in indices:
                if 0 <= idx < len(groups):
                    group = groups[idx]
                    for file_data in group[1:]:  # 保留第一个，删除其余
                        try:
                            os.remove(file_data["path"])
                            deleted_count += 1
                        except Exception:
                            pass

            with _lock:
                _state["status"] = "idle"
                _state["message"] = f"已删除 {deleted_count} 个重复文件"
                _state["progress"] = 100

        except Exception as e:
            with _lock:
                _state["status"] = "idle"
                _state["error"] = str(e)

    threading.Thread(target=_do_delete, daemon=True).start()
    return jsonify({"ok": True})


@app.route("/api/report")
def report():
    """生成报告"""
    with _lock:
        categories = _state.get("categories", {})
        files = _state.get("files", [])
        duplicate_groups = _state.get("duplicate_groups", [])

    # 把字典转回 FileItem 对象（使用位置参数）
    def dict_to_fileItem(d):
        if hasattr(d, 'name'):  # 已经是 FileItem 对象
            return d
        return FileItem(
            d.get("path", ""),     # path
            d.get("name", ""),     # name
            d.get("extension", ""), # extension
            d.get("size", 0),     # size
            d.get("created", 0),   # created
            d.get("modified", 0), # modified
        )

    file_items = [dict_to_fileItem(f) for f in files] if files else []
    dup_items = [[dict_to_fileItem(f) for f in g] for g in duplicate_groups] if duplicate_groups else []

    def _do_report():
        with _lock:
            _state["status"] = "generating"
            _state["message"] = "正在生成报告..."

        try:
            reporter = ReportGenerator(_state.get("dest_dir", ".") or ".")
            csv_path, json_path = reporter.generate(
                organized_files=file_items,
                duplicate_groups=dup_items,
                category_stats=categories,
                skipped_files=[],
            )
            with _lock:
                _state["status"] = "idle"
                _state["message"] = f"报告已生成：{csv_path}"
                _state["progress"] = 100
        except Exception as e:
            with _lock:
                _state["status"] = "idle"
                _state["error"] = str(e)

    threading.Thread(target=_do_report, daemon=True).start()
    return jsonify({"ok": True})


if __name__ == "__main__":
    os.makedirs("web", exist_ok=True)
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
