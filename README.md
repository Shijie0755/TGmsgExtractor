# 🛰️ TGmsgExtractor

**TGmsgExtractor** 是一款基于 Python 开发的现代化 Telegram 数据管理工具。它旨在帮助用户轻松备份聊天记录，并安全地提取那些即将在历史中消失的自毁媒体文件。

---

## ✨ 核心功能

* **💬 聊天记录导出**：支持将指定对话（私聊或群组）导出为结构清晰的 **JSON** 格式。
* **🕵️ 幽灵挖掘机 (TTL Recovery)**：自动扫描并下载聊天中的**自毁照片与视频**，在它们消失前完成备份。
* **🎨 现代图形界面**：基于 `CustomTkinter` 设计的 Deep Dark 主题界面，操作直观。
* **🌐 多语言支持**：内置中英文双语切换（`lang/` 目录配置）。
* **⚙️ 灵活配置**：支持自定义 API 凭证、代理服务器以及导出路径。

---

## 📂 项目结构

```text
TGmsgExtractor/
├── app_gui.py           # 程序主入口
├── telegram_worker.py   # Telegram 异步逻辑核心
├── config.py            # 配置管理逻辑
├── gui/                 # UI 组件库 (Export/Settings/Excavator)
├── lang/                # 语言包 (zh/en)
├── requirements.txt     # 项目依赖清单
└── .gitignore           # Git 忽略规则 (保护您的 Session)

```

---

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/Shijie0755/TGmsgExtractor.git
cd TGmsgExtractor

```

### 2. 安装依赖

建议在虚拟环境下运行：

```bash
pip install -r requirements.txt

```

### 3. 获取 Telegram API

1. 前往 [my.telegram.org](https://my.telegram.org)。
2. 登录并创建应用以获取 `API_ID` 和 `API_HASH`。
3. 首次运行程序时，在“设置”面板中填入这些信息。

### 4. 运行程序

```bash
python app_gui.py

```

---

## 🛡️ 安全与隐私说明

* **本地存储**：您的 `API_HASH` 和 `.session` 文件仅保存在您的本地设备上。
* **开源透明**：本项目代码完全开源，您可以检查任何数据传输逻辑。
* **风险提示**：请遵守 Telegram 的服务条款。本项目仅供个人备份与学术研究使用。

---

## 🛠️ 技术栈

* **Language**: Python 3.12
* **GUI**: [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)
* **Async Framework**: [Pyrogram](https://github.com/pyrogram/pyrogram)
* **Data Format**: JSON

---

## 🤝 贡献与反馈

如果您在使用过程中遇到 Bug 或有新的功能建议（例如接入更高级的生成式 AI 接口），欢迎提交 **Issue** 或 **Pull Request**。
