"""基于文件哈希的重复文件检测模块（加分项）"""
import hashlib
import os
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

from .file_item import FileItem


def compute_file_hash(filepath: str, algorithm: str = "md5", chunk_size: int = 8192) -> Optional[str]:
    """计算文件的哈希值（大文件分块读取，避免内存爆炸）"""
    try:
        h = hashlib.new(algorithm)
        with open(filepath, "rb") as f:
            while chunk := f.read(chunk_size):
                h.update(chunk)
        return h.hexdigest()
    except (OSError, PermissionError, FileNotFoundError):
        return None


class DuplicateDetector:
    """重复文件检测器"""

    def __init__(self, algorithm: str = "md5", min_size: int = 1):
        self.algorithm = algorithm
        self.min_size = min_size  # 最小文件大小（字节），小于此值不检测
        self.hash_map: dict[str, list[FileItem]] = defaultdict(list)
        self.duplicates: list[list[FileItem]] = []
        self.total_checked = 0
        self.total_duplicates = 0

    def scan(self, files: list[FileItem], workers: int = 4) -> list[list[FileItem]]:
        """扫描文件列表，找出重复文件（并行哈希计算）"""
        # 先按大小分组，只有大小相同的文件才可能重复
        size_groups: dict[int, list[FileItem]] = defaultdict(list)
        for f in files:
            if f.size >= self.min_size:
                size_groups[f.size].append(f)

        # 只处理有多个文件的大小组
        candidates = []
        for size, group in size_groups.items():
            if len(group) > 1:
                candidates.extend(group)

        if not candidates:
            return []

        # 并行计算哈希
        hash_map: dict[str, list[FileItem]] = defaultdict(list)
        with ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_file = {
                executor.submit(compute_file_hash, f.path, self.algorithm): f
                for f in candidates
            }
            for future in as_completed(future_to_file):
                f = future_to_file[future]
                try:
                    file_hash = future.result()
                    if file_hash:
                        hash_map[file_hash].append(f)
                        self.total_checked += 1
                except Exception:
                    pass

        # 收集哈希相同的组
        self.duplicates = [group for group in hash_map.values() if len(group) > 1]
        self.total_duplicates = sum(len(g) - 1 for g in self.duplicates)
        return self.duplicates

    def get_duplicate_groups(self) -> list[list[FileItem]]:
        """返回所有重复文件组"""
        return self.duplicates

    def get_total_wasted_space(self) -> int:
        """返回重复文件浪费的总空间（保留一份，其余全算浪费）"""
        return sum(
            sum(g[i].size for i in range(1, len(g)))
            for g in self.duplicates
        )

    def remove_duplicates(self, groups: Optional[list[list[FileItem]]] = None, keep_first: bool = True) -> dict[str, str]:
        """删除重复文件（默认保留第一个），返回 {原路径: 结果} 字典"""
        if groups is None:
            groups = self.duplicates
        results = {}
        for group in groups:
            to_delete = group[1:] if keep_first else group[:-1]
            for f in to_delete:
                try:
                    os.remove(f.path)
                    results[f.path] = "deleted"
                except OSError as e:
                    results[f.path] = f"error: {e}"
        return results
