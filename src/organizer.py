"""核心文件组织器"""
import os
import shutil
from pathlib import Path
from typing import Optional

from .file_item import FileItem
from .rule import Rule
from .duplicate import DuplicateDetector
from .report import ReportGenerator


class Organizer:
    """核心文件组织器：扫描 → 分类 → 移动 → 报告"""

    def __init__(
        self,
        root_dir: str,
        rule: Optional[Rule] = None,
        dest_dir: Optional[str] = None,
        dry_run: bool = False,
        sandbox_dir: Optional[str] = None,
    ):
        self.root_dir = os.path.abspath(root_dir)
        self.dest_dir = os.path.abspath(dest_dir) if dest_dir else None
        self.rule = rule or Rule()
        self.dry_run = dry_run  # 预演模式，不实际移动文件
        self.sandbox_dir = os.path.abspath(sandbox_dir) if sandbox_dir else None  # 沙盒模拟目录

        # 统计信息
        self.all_files: list[FileItem] = []
        self.organized: list[FileItem] = []
        self.skipped: list[FileItem] = []
        self.category_stats: dict[str, dict] = {}

        self._init_category_stats()

    def _init_category_stats(self) -> None:
        """初始化分类统计字典"""
        for cat in self.rule.list_categories():
            self.category_stats[cat] = {"count": 0, "total_size": 0, "files": []}

    # ---- 扫描 ----
    def scan(self, recursive: bool = True) -> list[FileItem]:
        """递归遍历目录树，收集所有文件"""
        self.all_files = []
        if recursive:
            for dirpath, _, filenames in os.walk(self.root_dir):
                for fname in filenames:
                    fpath = os.path.join(dirpath, fname)
                    try:
                        item = FileItem.from_path(fpath)
                        self.all_files.append(item)
                    except Exception:
                        pass
        else:
            for entry in os.scandir(self.root_dir):
                if entry.is_file():
                    try:
                        item = FileItem.from_path(entry.path)
                        self.all_files.append(item)
                    except Exception:
                        pass

        # 为每个文件分配分类
        for f in self.all_files:
            f.category = self.rule.get_category_by_ext(f.extension)

        print(f"  扫描完成，共发现 {len(self.all_files)} 个文件")
        return self.all_files

    # ---- 分类统计 ----
    def get_category_stats(self) -> dict[str, dict]:
        """按分类统计"""
        self._init_category_stats()
        for f in self.all_files:
            if f.category in self.category_stats:
                self.category_stats[f.category]["count"] += 1
                self.category_stats[f.category]["total_size"] += f.size
                self.category_stats[f.category]["files"].append(f)
        return self.category_stats

    def print_stats(self) -> None:
        """打印分类统计（表格式）"""
        stats = self.get_category_stats()
        total_size = sum(s["total_size"] for s in stats.values())
        print("\n  " + "=" * 55)
        print(f"  {'分类':<10} {'文件数':>8} {'总大小':>12} {'占比':>8}")
        print("  " + "-" * 55)
        for cat, info in sorted(stats.items(), key=lambda x: x[1]["total_size"], reverse=True):
            pct = (info["total_size"] / total_size * 100) if total_size else 0
            size_str = self._format_size(info["total_size"])
            print(f"  {cat:<10} {info['count']:>8} {size_str:>12} {pct:>7.1f}%")
        print("  " + "-" * 55)
        print(f"  {'合计':<10} {len(self.all_files):>8} {self._format_size(total_size):>12}")
        print("  " + "=" * 55 + "\n")

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        if size_bytes >= 1024 * 1024 * 1024:
            return f"{size_bytes / (1024*1024*1024):>10.2f} GB"
        elif size_bytes >= 1024 * 1024:
            return f"{size_bytes / (1024*1024):>10.2f} MB"
        elif size_bytes >= 1024:
            return f"{size_bytes / 1024:>10.2f} KB"
        else:
            return f"{size_bytes:>10} B"

    # ---- 移动整理 ----
    def organize(self, confirm: bool = True) -> tuple[list[FileItem], list[FileItem]]:
        """
        执行文件整理（交互确认机制）
        返回 (organized_list, skipped_list)
        """
        if not self.all_files:
            print("  请先调用 scan() 扫描文件")
            return [], []

        if not self.dest_dir:
            print("  未设置目标目录，跳过整理")
            return [], []

        self.organized = []
        self.skipped = []

        if confirm:
            if self.sandbox_dir:
                print(f"\n  [沙盒模式] 文件将写入模拟目录: {self.sandbox_dir}（不操作真实文件）")
                print("  实际文件不受任何影响！")
            else:
                print(f"\n  即将整理文件到: " + self.dest_dir)
            yn = input("  确认执行？(y/n, 默认n): ").strip().lower()
            if yn != "y":
                print("  已取消整理")
                return [], []

        for f in self.all_files:
            self._organize_file(f)

        return self.organized, self.skipped

    def _organize_file(self, f: FileItem) -> bool:
        """移动单个文件到分类目录（沙盒模式：写入模拟文件）"""
        if self.sandbox_dir:
            # ── 沙盒模式：写入模拟输出文件 ──────────────────
            dest_category_dir = os.path.join(self.sandbox_dir, f.category)
            dest_path = os.path.join(dest_category_dir, f.name)
            base, ext = os.path.splitext(f.name)
            counter = 1
            while os.path.exists(dest_path):
                new_name = f"{base}_{counter}{ext}"
                dest_path = os.path.join(dest_category_dir, new_name)
                counter += 1
            try:
                os.makedirs(dest_category_dir, exist_ok=True)
                # 读取源文件内容，写入目标位置（沙盒模拟）
                with open(f.path, "rb") as src:
                    data = src.read()
                with open(dest_path, "wb") as dst:
                    dst.write(data)
                # 写入模拟整理记录
                sim_log = os.path.join(
                    self.sandbox_dir, "_sandbox_log.txt"
                )
                with open(sim_log, "a", encoding="utf-8") as log:
                    log.write(f"MOVED|{f.path}|{dest_path}\n")
                f.path = dest_path
                self.organized.append(f)
                return True
            except Exception as e:
                self.skipped.append(f)
                print(f"  [跳过] {f.name}: {e}")
                return False

        # ── 真实模式 ─────────────────────────────────────
        dest_category_dir = os.path.join(self.dest_dir, f.category)
        dest_path = os.path.join(dest_category_dir, f.name)
        base, ext = os.path.splitext(f.name)
        counter = 1
        while os.path.exists(dest_path):
            new_name = f"{base}_{counter}{ext}"
            dest_path = os.path.join(dest_category_dir, new_name)
            counter += 1

        if self.dry_run:
            print(f"  [预演] {f.path}  →  {dest_path}")
            f.path = dest_path
            self.organized.append(f)
            return True

        try:
            os.makedirs(dest_category_dir, exist_ok=True)
            shutil.move(f.path, dest_path)
            f.path = dest_path
            self.organized.append(f)
            return True
        except Exception as e:
            f.path = f.path
            self.skipped.append(f)
            print(f"  [跳过] {f.name}: {e}")
            return False

    # ---- 重复文件检测 ----
    def find_duplicates(self, workers: int = 4) -> list[list[FileItem]]:
        """检测重复文件"""
        detector = DuplicateDetector()
        groups = detector.scan(self.all_files, workers=workers)
        print(f"  发现 {len(groups)} 组重复文件（共 {detector.total_duplicates} 个重复）")
        wasted = detector.get_total_wasted_space()
        if wasted > 0:
            print(f"  重复文件共浪费空间: {self._format_size(wasted)}")
        return groups

    def remove_duplicates(self, groups: list[list[FileItem]], confirm: bool = True) -> dict[str, str]:
        """删除重复文件"""
        detector = DuplicateDetector()
        results = detector.remove_duplicates(groups, keep_first=True)
        deleted = sum(1 for v in results.values() if v == "deleted")
        errors = sum(1 for v in results.values() if v.startswith("error"))
        print(f"  已删除 {deleted} 个重复文件，{errors} 个失败")
        return results

    # ---- 报告生成 ----
    def generate_report(
        self,
        duplicate_groups: Optional[list[list[FileItem]]] = None,
        output_dir: Optional[str] = None,
    ) -> tuple[str, str]:
        """生成 CSV 和 JSON 报告"""
        reporter = ReportGenerator(output_dir or self.dest_dir or ".")
        csv_path, json_path = reporter.generate(
            organized_files=self.organized,
            duplicate_groups=duplicate_groups,
            category_stats=self.category_stats,
            skipped_files=self.skipped,
        )
        reporter.print_summary()
        return csv_path, json_path
