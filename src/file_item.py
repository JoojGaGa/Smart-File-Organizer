"""文件元信息封装类"""
import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class FileItem:
    """封装单个文件的所有元信息"""

    path: str          # 完整路径
    name: str          # 文件名（含扩展名）
    extension: str     # 扩展名（小写，含点）
    size: int          # 文件大小（字节）
    created: float     # 创建时间（时间戳）
    modified: float     # 修改时间（时间戳）
    category: str = ""  # 所属分类

    @classmethod
    def from_path(cls, filepath: str) -> "FileItem":
        """从文件路径构造 FileItem"""
        p = Path(filepath)
        stat = p.stat()
        return cls(
            path=str(p.absolute()),
            name=p.name,
            extension=p.suffix.lower(),
            size=stat.st_size,
            created=stat.st_ctime,
            modified=stat.st_mtime,
        )

    @property
    def size_mb(self) -> float:
        """文件大小（MB）"""
        return self.size / (1024 * 1024)

    @property
    def modified_str(self) -> str:
        """修改时间格式化字符串"""
        return datetime.fromtimestamp(self.modified).strftime("%Y-%m-%d %H:%M:%S")

    @property
    def created_str(self) -> str:
        """创建时间格式化字符串"""
        return datetime.fromtimestamp(self.created).strftime("%Y-%m-%d %H:%M:%S")

    def __repr__(self) -> str:
        return f"FileItem(name={self.name!r}, size={self.size_mb:.2f}MB, category={self.category!r})"
