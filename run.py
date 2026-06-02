#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Smart File Organizer - CLI 统一入口
用法:
    python run.py                          # 交互模式
    python run.py --src <路径> --dst <路径>   # 无交互模式
    python run.py --web                    # 启动网页版
    python run.py --help                   # 帮助
"""
import sys
import os

# 确保 src 在路径中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Smart File Organizer - 智能文件整理器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run.py
  python run.py --src C:/Users/Downloads --dst D:/整理好的文件
  python run.py --web
  python run.py --detect-only --src C:/Users/Downloads
        """
    )
    parser.add_argument("--src",  help="源目录路径")
    parser.add_argument("--dst",  help="目标目录路径（默认: 源目录/整理好的文件）")
    parser.add_argument("--web",  action="store_true", help="启动网页版界面")
    parser.add_argument("--detect-only", action="store_true", help="仅检测重复文件，不整理")
    parser.add_argument("--no-report",  action="store_true", help="跳过报告生成")
    parser.add_argument("--monitor",  action="store_true", help="开启目录监控模式")
    args = parser.parse_args()

    # 网页模式
    if args.web:
        print("正在启动网页版...")
        from web_app import app
        print("  访问 http://127.0.0.1:5000 打开浏览器")
        app.run(host="0.0.0.0", port=5000, debug=False)
        return

    # 命令行模式
    if not args.src:
        # 交互模式
        from src.organizer import Organizer
        from src.rule import Rule
        from src.duplicate import DuplicateDetector
        from src.report import ReportGenerator

        print("=" * 50)
        print("  Smart File Organizer - 智能文件整理器")
        print("=" * 50)

        root_dir = input("\n请输入要整理的目录路径: ").strip()
        if not root_dir:
            print("未输入路径，退出。")
            return
        if not os.path.isdir(root_dir):
            print(f"路径不存在: {root_dir}")
            return

        dest_dir = input("请输入整理后的目标目录路径（直接回车则在源目录创建）: ").strip()
        if not dest_dir:
            dest_dir = os.path.join(root_dir, "整理好的文件")
        os.makedirs(dest_dir, exist_ok=True)

        interactive = True
    else:
        # 非交互模式
        root_dir = args.src
        dest_dir = args.dst or os.path.join(args.src, "整理好的文件")
        os.makedirs(dest_dir, exist_ok=True)
        interactive = False

    rule = Rule()
    org = Organizer(root_dir, rule=rule, dest_dir=dest_dir)

    print(f"\n正在扫描: {root_dir}")
    files = org.scan(recursive=True)
    print(f"共发现 {len(files)} 个文件\n")

    cats = org.get_category_stats()
    print("分类统计:")
    for cat, info in sorted(cats.items()):
        if info["count"] == 0:
            continue
        print(f"  {cat:<6}: {info['count']:>4} 个  {info['total_size']:>12} bytes")

    if not interactive:
        confirm = "y"
    else:
        confirm = input("\n确认开始整理？(y/n): ").strip().lower()

    if confirm != "y":
        print("取消。")
        return

    organized, skipped = org.organize()

    print(f"\n整理完成！")
    print(f"  成功: {len(organized)} 个")
    print(f"  跳过: {len(skipped)} 个")

    if not args.detect_only and not args.no_report:
        reporter = ReportGenerator(dest_dir)
        csv_path, json_path = reporter.generate(
            organized_files=organized,
            duplicate_groups=None,
            category_stats=cats,
            skipped_files=skipped,
        )
        print(f"\n报告已生成:")
        print(f"  CSV: {csv_path}")
        print(f"  JSON: {json_path}")

    # 重复文件检测
    if args.detect_only or interactive:
        want_dup = True
        if interactive:
            ans = input("\n是否检测重复文件？(y/n): ").strip().lower()
            want_dup = ans == "y"

        if want_dup:
            print("\n正在计算文件哈希（请稍候）...")
            detector = DuplicateDetector(workers=4)
            groups = detector.scan(files, workers=4)
            wasted = 0
            for group in groups:
                for f in group[1:]:
                    wasted += f.size
            print(f"\n发现 {len(groups)} 组重复文件")
            print(f"可节省空间: {wasted:,} bytes ({wasted/1024/1024:.2f} MB)")

            for i, group in enumerate(groups):
                print(f"\n  组{i+1} ({len(group)} 个副本):")
                for f in group[:3]:
                    print(f"    {f.path}")
                if len(group) > 3:
                    print(f"    ... 还有 {len(group)-3} 个")

    # 目录监控
    if args.monitor:
        print("\n启动目录监控（Ctrl+C 停止）...")
        from src.monitor import FileMonitor
        monitor = FileMonitor(root_dir, org)
        monitor.start()


if __name__ == "__main__":
    main()
