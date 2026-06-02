"""Watchdog 目录监控模块（加分项）"""
import time
from pathlib import Path
from typing import Callable, Optional

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileSystemEvent


class AutoOrganizeHandler(FileSystemEventHandler):
    """文件系统事件处理器，自动整理新增文件"""

    def __init__(self, organizer_callback: Callable[[str], None], debounce_seconds: float = 2.0):
        super().__init__()
        self.organizer_callback = organizer_callback
        self.debounce_seconds = debounce_seconds
        self._pending: dict[str, float] = {}  # 待处理文件路径 → 触发时间

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        filepath = event.src_path
        # 防抖：等待文件写入完成
        self._schedule_organize(filepath)

    def on_modified(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        filepath = event.src_path
        self._schedule_organize(filepath)

    def _schedule_organize(self, filepath: str) -> None:
        self._pending[filepath] = time.time()

    def process_pending(self) -> None:
        """处理待整理的文件（由外部定时调用）"""
        now = time.time()
        to_process = [
            fp for fp, t in list(self._pending.items())
            if now - t >= self.debounce_seconds
        ]
        for fp in to_process:
            del self._pending[fp]
            try:
                if Path(fp).exists() and Path(fp).is_file():
                    self.organizer_callback(fp)
            except Exception as e:
                print(f"  [监控] 整理失败 {fp}: {e}")


class DirectoryMonitor:
    """目录监控器"""

    def __init__(self, watch_path: str, organizer_callback: Callable[[str], None], recursive: bool = True):
        self.watch_path = watch_path
        self.recursive = recursive
        self.callback = organizer_callback
        self.handler = AutoOrganizeHandler(organizer_callback)
        self.observer: Optional[Observer] = None

    def start(self) -> None:
        """启动监控"""
        self.observer = Observer()
        self.observer.schedule(self.handler, self.watch_path, recursive=self.recursive)
        self.observer.start()
        print(f"  [监控] 已启动，监听目录: {self.watch_path}")

    def stop(self) -> None:
        """停止监控"""
        if self.observer:
            self.observer.stop()
            self.observer.join()
            print("  [监控] 已停止")

    def is_running(self) -> bool:
        return self.observer is not None and self.observer.is_alive()

    def process_loop(self, interval: float = 1.0) -> None:
        """在主线程中处理待整理文件（配合 start 使用）"""
        try:
            while self.is_running():
                self.handler.process_pending()
                time.sleep(interval)
        except KeyboardInterrupt:
            self.stop()
