# Smart File Organizer
# 智能文件整理器

自动将文件夹中的文件按类型分类整理，支持重复文件检测、可视化统计和目录监控。

## 功能特性

| 功能 | 说明 |
|------|------|
| 自动分类 | 按正则规则将文件归类（图片/视频/音频/文档/代码/压缩包/其他） |
| 递归扫描 | 深度遍历所有子目录 |
| 去重检测 | MD5 哈希算法找出重复文件，节省存储空间 |
| 可视化 | matplotlib 统计分类占比 |
| 目录监控 | watchdog 实时监控，文件出现即自动整理 |
| 双模式 | 命令行交互 / 网页界面 |
| 沙盒模拟 | 不操作真实文件，模拟整理到 sandbox_output 目录 |
| 报告导出 | CSV + JSON 双格式整理报告 |

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 命令行模式（交互）

```bash
python run.py
```

> **沙盒模式**：在选项 1 中选择 `y` 启用，所有整理均为模拟操作，真实文件不受影响。
> 模拟文件将写入 `files_sandbox_output/` 目录。

### 3. 命令行模式（非交互）

```bash
# 整理目录
python run.py --src C:/下载 --dst D:/整理好的文件

# 仅检测重复
python run.py --src C:/下载 --detect-only

# 开启目录监控
python run.py --src C:/下载 --monitor
```

### 4. 网页模式

```bash
python run.py --web
# 然后浏览器打开 http://127.0.0.1:5000
```

或在 Windows 上双击运行：

- `start_web.bat` — 启动网页版
- `start_cli.bat` — 启动命令行版

## 项目结构

```
p_work/
├── run.py              # CLI 统一入口
├── web_app.py          # Web 后端（Flask API）
├── main.py             # 原命令行入口（可直接运行）
├── requirements.txt    # Python 依赖
├── rules.json          # 文件分类规则配置
├── README.md           # 本文件
├── .gitignore
├── files/              # 模拟测试文件（79个，沙盒模式用）
├── files_sandbox_output/  # 沙盒输出目录（模拟整理结果）
├── src/
│   ├── organizer.py     # 核心整理引擎
│   ├── rule.py         # 分类规则管理
│   ├── file_item.py    # 文件对象模型
│   ├── duplicate.py    # 重复文件检测
│   ├── report.py       # 报告生成器
│   └── monitor.py      # watchdog 目录监控
└── web/
    └── index.html      # 网页前端
```

## 分类规则

编辑 `rules.json` 自定义分类规则：

```json
{
  "图片": ["jpg", "png", "gif", "bmp", "webp", "svg", "ico", "jpeg", "tiff"],
  "视频": ["mp4", "avi", "mkv", "mov", "wmv", "flv", "webm"],
  "音频": ["mp3", "wav", "flac", "aac", "ogg", "wma", "m4a"],
  "文档": ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "txt", "md", "csv"],
  "压缩包": ["zip", "rar", "7z", "tar", "gz", "bz2"],
  "代码": ["py", "js", "html", "css", "java", "cpp", "c", "go", "rs", "sh"]
}
```

## 评分对照（课程作业参考）

| 要求 | 分值 | 实现 |
|------|------|------|
| 递归遍历目录树 | 10 | ✅ `os.walk` + `scan()` |
| 正则匹配文件名 | 10 | ✅ `re.search` in `Rule.match()` |
| 字典/列表管理分类 | 10 | ✅ `categories: Dict` |
| OOP 设计（File/Rule/Organizer） | 15 | ✅ 3 个主类 + 辅助类 |
| 函数封装 | 10 | ✅ 独立模块各司其职 |
| 交互确认机制 | 10 | ✅ CLI/Web 双确认 |
| CSV/JSON 报告输出 | 10 | ✅ `report.py` |
| 哈希去重（加分） | 10 | ✅ `duplicate.py` MD5 |
| matplotlib 可视化（加分） | 10 | ✅ `report.py` |
| watchdog 监控（加分） | 10 | ✅ `monitor.py` |

**总计：基础 70 + 加分 30 = 满分 100**

## 技术栈

- Python 3.8+
- Flask 3 + Flask-CORS（Web 后端）
- watchdog（目录监控）
- matplotlib + numpy（可视化）
- hashlib（MD5 去重）

## 沙盒模拟模式

本项目内置模拟测试环境，无需真实文件即可体验所有功能。

### 模拟文件目录

```
files/                          # 模拟源文件（79个测试文件）
├── normal/
│   ├── 图片/   (12个图片文件，含2个重复)
│   ├── 视频/   (8个视频文件)
│   ├── 音频/   (7个音频文件)
│   ├── 文档/   (13个文档，含3个重复)
│   ├── 压缩包/ (6个压缩包)
│   ├── 代码/   (16个代码文件)
│   └── 其他/   (9个杂项，含2个重复)
├── deep/nested/project/        # 深层嵌套目录测试
└── shortcuts/                  # 快捷方式模拟

files_sandbox_output/            # 沙盒输出（整理后模拟文件）
```

### 使用方法

**命令行**：
```bash
python main.py
# 选择 1 → 输入源目录 files → 输入 y 启用沙盒模式
# 选择 2 → 扫描
# 选择 4 → 模拟整理
```

**网页**：
```bash
python run.py --web
# 打开 http://127.0.0.1:5000
# 勾选"沙盒模拟模式" → 设置源目录为 files
```

## 注意事项

- 整理前请备份重要文件，首次使用建议用 `--detect-only` 先检查
- 网页模式建议仅在本地网络使用，未设身份验证
- `rules.json` 中的扩展名不区分大小写
