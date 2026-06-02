"""
Smart File Organizer - 主程序入口
自动化文件整理器：扫描、分类、移动、重复检测、报告生成、目录监控、可视化

使用方法：
  python main.py

依赖安装：
  pip install -r requirements.txt
"""

import os
import sys
import time
from pathlib import Path

from src.file_item import FileItem
from src.rule import Rule
from src.organizer import Organizer
from src.duplicate import DuplicateDetector
from src.report import ReportGenerator
from src.monitor import DirectoryMonitor


# ---- 可视化模块（加分项）----
def visualize_disk_usage(org: Organizer) -> None:
    """matplotlib 可视化磁盘空间占用分析图（加分项）"""
    try:
        import matplotlib
        matplotlib.use("Agg")  # 无头模式，不弹窗口
        import matplotlib.pyplot as plt
    except ImportError:
        print("  [错误] 请先安装 matplotlib: pip install matplotlib")
        return

    stats = org.get_category_stats()
    categories = []
    sizes = []
    counts = []
    colors = []

    rule = org.rule
    for cat, info in stats.items():
        if info["count"] > 0:
            categories.append(cat)
            sizes.append(info["total_size"] / (1024 * 1024))  # MB
            counts.append(info["count"])
            colors.append(rule.categories.get(cat, {}).get("color", "#9E9E9E"))

    if not categories:
        print("  没有可展示的数据")
        return

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    fig.suptitle("Smart File Organizer - 磁盘空间分析", fontsize=16, fontweight="bold")

    # 左图：饼图
    axes[0].pie(
        sizes,
        labels=categories,
        colors=colors,
        autopct="%1.1f%%",
        startangle=90,
        pctdistance=0.75,
    )
    axes[0].set_title("各分类文件大小占比")

    # 右图：柱状图
    bars = axes[1].bar(categories, sizes, color=colors, edgecolor="white", linewidth=1.2)
    axes[1].set_title("各分类文件大小 (MB)")
    axes[1].set_xlabel("分类")
    axes[1].set_ylabel("大小 (MB)")
    axes[1].tick_params(axis="x", rotation=30)
    for bar, count in zip(bars, counts):
        axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                     f"{bar.get_height():.1f}MB\n({count}个)", ha="center", va="bottom", fontsize=8)

    plt.tight_layout()
    output_path = os.path.join(org.dest_dir or ".", "disk_usage_chart.png")
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    print(f"  可视化图表已保存: {output_path}")


# ---- 重复文件清理交互 ----
def handle_duplicate_cleanup(org: Organizer) -> None:
    """处理重复文件检测与清理"""
    print("\n--- 重复文件检测 ---")
    print("  正在计算文件哈希，请稍候...")
    detector = DuplicateDetector(workers=4)
    groups = detector.scan(org.all_files, workers=4)

    if not groups:
        print("  未发现重复文件")
        return

    print(f"\n  发现 {len(groups)} 组重复文件：")
    total_wasted = 0
    for i, group in enumerate(groups, 1):
        wasted = sum(f.size for f in group[1:])
        total_wasted += wasted
        size_str = org._format_size(wasted)
        print(f"  组{i}: {group[0].name} 等 {len(group)} 个，浪费 {size_str}")
        for f in group:
            print(f"       - {f.path}")

    print(f"\n  总计浪费空间: {org._format_size(total_wasted)}")

    yn = input("\n  是否删除重复文件（保留每组第一个）？(y/n, 默认n): ").strip().lower()
    if yn == "y":
        results = detector.remove_duplicates(groups, keep_first=True)
        deleted = sum(1 for v in results.values() if v == "deleted")
        print(f"  已删除 {deleted} 个重复文件")


# ---- 目录监控交互 ----
def handle_directory_monitor(org: Organizer) -> None:
    """启动目录监控（加分项）"""
    print("\n--- 目录监控模式 ---")
    watch_dir = input(f"  监控目录（默认: {org.root_dir}）: ").strip() or org.root_dir
    if not os.path.isdir(watch_dir):
        print(f"  目录不存在: {watch_dir}")
        return

    print("  正在初始化监控...")
    monitor = DirectoryMonitor(watch_dir, lambda fp: _auto_organize_one(org, fp))

    try:
        monitor.start()
        print("\n  监控运行中，按 Ctrl+C 停止...\n")
        while True:
            monitor.handler.process_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        monitor.stop()
        print("  监控已停止")


def _auto_organize_one(org: Organizer, filepath: str) -> None:
    """监控回调：整理单个新文件"""
    try:
        item = FileItem.from_path(filepath)
        item.category = org.rule.get_category_by_ext(item.extension)
        if org.dest_dir:
            dest_dir = os.path.join(org.dest_dir, item.category)
            os.makedirs(dest_dir, exist_ok=True)
            dest_path = os.path.join(dest_dir, item.name)
            if not os.path.exists(dest_path):
                os.rename(filepath, dest_path)
                print(f"  [自动整理] {item.name} -> {item.category}/")
    except Exception as e:
        print(f"  [自动整理失败] {filepath}: {e}")


# ---- 主菜单 ----
def print_banner() -> None:
    banner = r"""
    ╔══════════════════════════════════════════════╗
    ║       Smart File Organizer  智能文件整理器      ║
    ║   Python程序设计 2026春 大作业                 ║
    ╚══════════════════════════════════════════════╝
    """
    print(banner)


def print_menu() -> None:
    menu = """
    ═════════════════════════════════════════════════
       1.  设置源目录 & 目标目录
       2.  扫描目录文件
       3.  查看分类统计
       4.  执行文件整理（移动到分类目录）
       5.  重复文件检测与清理        【加分项】
       6.  生成整理报告（CSV/JSON）
       7.  可视化磁盘占用            【加分项】
       8.  目录监控（Watchdog）      【加分项】
       0.  退出
    ═════════════════════════════════════════════════
    """
    print(menu)


def main() -> None:
    print_banner()
    print("  欢迎使用智能文件整理器！")
    print("  首次使用请先设置源目录和目标目录（选项 1）\n")

    # 默认路径（用户可自行修改）
    root_dir = ""
    dest_dir = ""
    sandbox_dir = ""
    org: Optional[Organizer] = None

    while True:
        print_menu()
        choice = input("  请选择操作 [0-8]: ").strip()

        if choice == "1":
            # 设置目录
            root_dir = input("  源目录（要整理的文件夹路径）: ").strip() or "files"
            if not os.path.isdir(root_dir):
                print(f"  [错误] 目录不存在: {root_dir}")
                root_dir = ""
                continue

            sandbox_mode = input("  是否启用沙盒模拟模式？(y=模拟/n=真实，默认n): ").strip().lower()
            sandbox_dir = ""
            if sandbox_mode == "y":
                sandbox_dir = os.path.join(os.path.dirname(root_dir) or ".", "files_sandbox_output")
                os.makedirs(sandbox_dir, exist_ok=True)
                dest_dir = sandbox_dir
                print(f"  [沙盒模式] 模拟输出目录={sandbox_dir}")
                print("  文件不会被真实移动，所有操作均为模拟！")
            else:
                dest_dir = input("  目标目录（整理后存放位置）: ").strip()
                if not dest_dir:
                    print("  [错误] 目标目录不能为空")
                    continue
                os.makedirs(dest_dir, exist_ok=True)

            rule = Rule("rules.json")
            org = Organizer(root_dir, rule=rule, dest_dir=dest_dir,
                             sandbox_dir=sandbox_dir if sandbox_mode == "y" else None)
            print(f"  [OK] 已设置：源目录={root_dir}")
            print(f"  [OK] 已设置：目标目录={dest_dir}")
            if sandbox_mode == "y":
                print(f"  [OK] 已启用：沙盒模拟模式")

        elif choice == "2":
            # 扫描
            if not org:
                print("  [错误] 请先设置目录（选项 1）")
                continue
            print(f"\n  正在扫描: {org.root_dir} ...")
            org.scan(recursive=True)

        elif choice == "3":
            # 统计
            if not org or not org.all_files:
                print("  [错误] 请先扫描目录（选项 2）")
                continue
            if org.sandbox_dir:
                print("  [沙盒模式] 当前为模拟整理，真实文件不受影响")
            org.print_stats()

        elif choice == "4":
            # 整理
            if not org or not org.all_files:
                print("  [错误] 请先扫描目录（选项 2）")
                continue
            if not org.dest_dir:
                print("  [错误] 请先设置目录（选项 1）")
                continue

            if org.sandbox_dir:
                print("\n  [沙盒模拟] 即将模拟整理文件到: " + org.sandbox_dir)
                print("  所有操作均为模拟，真实文件完全不受影响！")
            else:
                print(f"\n  预演模式（只显示不移动）...")
                preview_org = Organizer(org.root_dir, rule=org.rule, dest_dir=org.dest_dir, dry_run=True)
                preview_org.all_files = org.all_files
                for f in preview_org.all_files:
                    dest_cat = os.path.join(preview_org.dest_dir, f.category)
                    print(f"       {f.name}  ->  {f.category}/")

            yn = input("\n  确认执行整理？(y/n, 默认n): ").strip().lower()
            if yn == "y":
                org.organize(confirm=False)
                if org.sandbox_dir:
                    print(f"  ✅ 沙盒模拟完成！共模拟整理 {len(org.organized)} 个文件")
                    print(f"  模拟输出目录: {org.sandbox_dir}")
                    sim_log = os.path.join(org.sandbox_dir, "_sandbox_log.txt")
                    if os.path.exists(sim_log):
                        print(f"  操作记录: {sim_log}")
                else:
                    print(f"  ✅ 整理完成！共整理 {len(org.organized)} 个文件，跳过 {len(org.skipped)} 个")

        elif choice == "5":
            # 重复文件
            if not org or not org.all_files:
                print("  [错误] 请先扫描目录（选项 2）")
                continue
            handle_duplicate_cleanup(org)

        elif choice == "6":
            # 报告
            if not org or not org.organized:
                print("  [错误] 请先执行文件整理（选项 4）")
                continue
            output = input("  报告输出目录（默认目标目录）: ").strip() or (org.dest_dir or ".")
            csv_path, json_path = org.generate_report(output_dir=output)
            print(f"  ✅ CSV 报告: {csv_path}")
            print(f"  ✅ JSON 报告: {json_path}")

        elif choice == "7":
            # 可视化
            if not org or not org.all_files:
                print("  [错误] 请先扫描目录（选项 2）")
                continue
            if org.sandbox_dir:
                print("  [沙盒模式] 可视化基于模拟整理结果")
            visualize_disk_usage(org)

        elif choice == "8":
            # 目录监控
            if not org:
                print("  [错误] 请先设置目录（选项 1）")
                continue
            handle_directory_monitor(org)

        elif choice == "0":
            print("\n  感谢使用，再见！👋")
            sys.exit(0)

        else:
            print("  无效选项，请输入 0-8 之间的数字\n")


if __name__ == "__main__":
    main()
