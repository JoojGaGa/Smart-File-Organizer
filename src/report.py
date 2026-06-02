"""整理报告生成模块（CSV/JSON）"""
import csv
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from .file_item import FileItem


class ReportGenerator:
    """生成整理报告，支持 CSV 和 JSON 两种格式"""

    def __init__(self, output_dir: str = "."):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.stats: dict = {}

    def generate(
        self,
        organized_files: list[FileItem],
        duplicate_groups: Optional[list[list[FileItem]]] = None,
        category_stats: Optional[dict[str, dict]] = None,
        skipped_files: Optional[list[FileItem]] = None,
    ) -> tuple[str, str]:
        """生成报告，返回 (csv_path, json_path)"""
        # 构建统计数据
        self.stats = {
            "report_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_files": len(organized_files),
            "skipped_files": len(skipped_files) if skipped_files else 0,
            "duplicate_groups": len(duplicate_groups) if duplicate_groups else 0,
            "duplicate_count": sum(len(g) - 1 for g in (duplicate_groups or [])),
        }
        if category_stats:
            self.stats["category_stats"] = category_stats

        csv_path = self._write_csv(organized_files, skipped_files)
        json_path = self._write_json(organized_files, duplicate_groups, skipped_files)
        return csv_path, json_path

    def _write_csv(self, organized: list[FileItem], skipped: Optional[list[FileItem]]) -> str:
        """生成 CSV 报告"""
        csv_path = os.path.join(self.output_dir, f"organize_report_{self.timestamp}.csv")
        with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["文件名", "原路径", "新路径", "分类", "大小(MB)", "修改时间", "状态"])
            for f_item in organized:
                writer.writerow([
                    f_item.name,
                    "",  # 原路径留空，避免路径过长
                    os.path.dirname(f_item.path),
                    f_item.category,
                    f"{f_item.size_mb:.4f}",
                    f_item.modified_str,
                    "已整理",
                ])
            if skipped:
                for f_item in skipped:
                    writer.writerow([
                        f_item.name,
                        "",
                        "",
                        f_item.category or "未分类",
                        f"{f_item.size_mb:.4f}",
                        f_item.modified_str,
                        "跳过",
                    ])
        return csv_path

    def _write_json(self, organized: list[FileItem], duplicates: Optional[list[list[FileItem]]], skipped: Optional[list[FileItem]]) -> str:
        """生成 JSON 报告"""
        json_path = os.path.join(self.output_dir, f"organize_report_{self.timestamp}.json")
        report = {
            "report_time": self.stats["report_time"],
            "summary": {
                "total_organized": len(organized),
                "total_skipped": len(skipped) if skipped else 0,
                "duplicate_groups": len(duplicates) if duplicates else 0,
            },
            "files": [
                {
                    "name": f_item.name,
                    "path": f_item.path,
                    "category": f_item.category,
                    "size_mb": round(f_item.size_mb, 4),
                    "modified": f_item.modified_str,
                    "extension": f_item.extension,
                }
                for f_item in organized
            ],
            "skipped": [
                {"name": f_item.name, "path": f_item.path, "reason": "file_conflict"}
                for f_item in (skipped or [])
            ],
        }
        if duplicates:
            report["duplicates"] = [
                {
                    "hash": "",  # hash 已在内部分析中计算，JSON 里只保留文件信息
                    "group": [{"name": f_item.name, "path": f_item.path, "size_mb": round(f_item.size_mb, 4)} for f_item in group]
                }
                for group in duplicates
            ]
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        return json_path

    def print_summary(self) -> None:
        """打印统计摘要"""
        print("\n========== 整理报告摘要 ==========")
        print(f"  报告时间: {self.stats.get('report_time', 'N/A')}")
        print(f"  整理文件: {self.stats.get('total_files', 0)} 个")
        print(f"  跳过文件: {self.stats.get('skipped_files', 0)} 个")
        print(f"  重复组数: {self.stats.get('duplicate_groups', 0)} 组")
        print(f"  重复文件: {self.stats.get('duplicate_count', 0)} 个")
        cs = self.stats.get("category_stats", {})
        if cs:
            print("\n  --- 分类统计 ---")
            for cat, info in cs.items():
                print(f"  [{cat}] {info.get('count', 0)} 个文件, {info.get('size_mb', 0):.2f} MB")
        print("==================================\n")
