"""分类规则类"""
import json
import re
from pathlib import Path
from typing import Optional


class Rule:
    """管理文件分类规则，支持正则匹配"""

    def __init__(self, config_path: str = "rules.json"):
        self.config_path = config_path
        self.categories: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        """从 JSON 配置文件加载规则"""
        if Path(self.config_path).exists():
            with open(self.config_path, "r", encoding="utf-8") as f:
                self.categories = json.load(f).get("categories", {})
        else:
            # 默认规则
            self.categories = {
                "图片": {"extensions": [".jpg", ".png", ".gif", ".bmp", ".webp"], "color": "#4CAF50"},
                "视频": {"extensions": [".mp4", ".avi", ".mkv", ".mov"], "color": "#F44336"},
                "音频": {"extensions": [".mp3", ".wav", ".flac", ".aac"], "color": "#9C27B0"},
                "文档": {"extensions": [".pdf", ".doc", ".docx", ".txt", ".xlsx"], "color": "#2196F3"},
                "压缩包": {"extensions": [".zip", ".rar", ".7z", ".tar", ".gz"], "color": "#FF9800"},
                "代码": {"extensions": [".py", ".js", ".java", ".cpp", ".html", ".css"], "color": "#607D8B"},
                "其他": {"extensions": [], "color": "#9E9E9E"},
            }

    def match(self, filename: str, extension: str) -> Optional[str]:
        """用正则表达式匹配文件名模式，返回匹配的分类名，未匹配返回 None"""
        # 第 9 页要求：正则匹配文件名模式
        for category, info in self.categories.items():
            if category == "其他":
                continue
            exts = info.get("extensions", [])
            if extension.lower() in exts:
                return category

        # 如果没按扩展名匹配，尝试按正则规则匹配
        custom_patterns = self.categories.get("_patterns", {})
        for pattern_name, pattern in custom_patterns.items():
            if re.search(pattern, filename, re.IGNORECASE):
                return pattern_name

        return None

    def get_category_by_ext(self, extension: str) -> str:
        """根据扩展名获取分类"""
        ext = extension.lower()
        for category, info in self.categories.items():
            if category == "其他":
                continue
            if ext in info.get("extensions", []):
                return category
        return "其他"

    def add_category(self, name: str, extensions: list[str], color: str = "#9E9E9E") -> None:
        """添加自定义分类"""
        self.categories[name] = {"extensions": extensions, "color": color}

    def list_categories(self) -> list[str]:
        """列出所有分类名"""
        return list(self.categories.keys())

    def save(self) -> None:
        """保存规则到配置文件"""
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump({"categories": self.categories}, f, ensure_ascii=False, indent=4)
