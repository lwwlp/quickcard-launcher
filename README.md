# 快捷卡片启动器 (QuickCard Launcher)

<div align="center">

![图标](icon.png)

**一款专为 Windows 打造的轻量级、高颜值、插件化桌面卡片快捷启动与效率工具（1.77）**

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/GUI-PyQt6-green.svg)](https://riverbankcomputing.com/software/pyqt/)
[![Version](https://img.shields.io/badge/Version-1.77.0-gold.svg)](更新.md)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-0078D6.svg)](https://www.microsoft.com/)

</div>

---

## 📖 软件简介

日常办公与开发中，桌面快捷方式杂乱无章、深层文件夹翻找繁琐、多开工具切换不便？  
**快捷卡片启动器**旨在打破传统桌面启动图标的杂乱体验。它基于 **Python + PyQt6** 深度打造，采用现代卡片式视觉风格与自适应流式排版，将您的核心工作区、常用工具、项目目录及核心网页聚合为一个赏心悦目的“控制中枢”。

启动目标程序后自动收拢为桌面悬浮小球，静候桌面一隅；需要时双击即刻唤出，更有独家的大屏“双击 Ctrl 找鼠标”视觉特效，助您从容掌控高效工作流。

> **在线升级说明：** 软件界面包含“在线升级”入口，但 GitHub 公开版目前暂不开放该功能；请从 [Releases 发布页](https://github.com/lwwlp/quickcard-launcher/releases) 手动下载新版本。

---

## ✨ 核心特性

### 1. 🗂️ 模块化插件卡片 (Plugin-based Cards)
- **底层解耦架构**：基于 `BaseCardAction` 抽象基类与策略模式，业务动作与界面完全解耦。
- **原生支持三大类型**：
  - 📁 **本地文件夹 (Folder)**：一键直达常用工作目录、NAS 映射盘、下载缓存区。
  - 🚀 **文件与应用程序 (File)**：一键启动 `.exe`、脚本工具或快速打开特定报表/文档，并自动绑定所在目录为执行工作环境。
  - 🌐 **网页与仪表盘 (URL)**：输入网址自动识别协议，一键调用系统默认浏览器直达软路由后台、内部看板或 AI 助手。
- **动态表单生成**：添加或编辑卡片时，弹窗自动根据所选卡片类型动态渲染对应的配置面板（文件夹选择、文件浏览或网址输入）。
- **组合卡片**：将多个文件夹、文件和网页动作按顺序组合，点击一次依次打开，并可在编辑窗口调整步骤。
- **卡片悬停反馈**：鼠标经过卡片时，边框显示循环流光，卡片表面同时呈现跟随鼠标的局部光亮。
- **标题自适应**：卡片标题会优先保持单行并按可用宽度缩小字号；超长标题会换行完整显示。
- **路径浏览体验**：文件、文件夹和组合卡片的浏览窗口优先从输入框中的有效路径打开，路径无效时回退到用户主目录。

### 2. 🎨 沉浸式主题系统 (Theme Manager)
内置多套视觉风格迥异的暗色与个性化主题，支持实时无缝预览与一键保存：
- **深海星空 (Deep Sea Starlight)**：星空日落山湖全景底纹，搭配青蓝流光高光渐变卡片。
- **深海毛玻璃 (Glassmorphic Midnight)**：半透明亚克力质感，科技感十足的青荧发光描边。
- **工业金属 (Industrial Metal)**：硬朗拉丝金属质感与机械重工业边框风格。
- **北欧极简 (Nordic Charcoal)**：清爽高级的冷灰与冰蓝点缀，极简利落。
- **标准经典 (Standard Dark)**：深邃大气的黑金/暗色沉浸质感。

### 3. 🎈 桌面悬浮球与托盘双重待命 (Stealth & Floating Mode)
- **启动即收起**：点击卡片启动目标程序后，主窗口将在 250 毫秒后自动缩回桌面悬浮球，完全不遮挡刚刚唤起的工作界面。
- **闪烁定位提示**：缩回悬浮球时伴有 5 秒柔光呼吸闪烁，提醒您小球当前所在位置。
- **双击闪电还原**：双击桌面任意位置的透明悬浮小球，或双击右下角系统托盘图标，均可瞬间将主面板置顶唤出。
- **自由拖拽摆放**：悬浮球支持自由拖动至屏幕边缘任意位置，并具备独立右键快捷菜单。

### 4. 🎯 独家大屏利器：双击找鼠标 (Mouse Locator)
针对大尺寸显示器、多屏协同办公时“鼠标光标容易失踪”的普遍痛点打造：
- **三重炫光波纹**：只需在键盘上**双击右侧 Ctrl 键**（400ms 阈值内），鼠标指针所在绝对位置将瞬间绽放约 60FPS 的蓝绿、浅蓝与洋红三色彩晕水波纹动画。
- **不抢输入焦点**：采用系统底层透明无边框渲染，动画播放时绝不抢占前台打字与游戏焦点，鼠标事件完全穿透。
- **顶栏一键开关**：主窗口顶部工具栏配备独立物理开关，可随时开启或关闭全局键盘监听。

### 5. 📐 自适应流式排版 (Adaptive Flow Layout)
- 采用重写的 `FlowLayout` 动态流式布局，无论主窗口如何被自由拉伸，卡片行数与列数自动重新计算排布并自适应居中。
- 支持卡片右键菜单“向前移动”、“向后移动”一键无感排序，自由规划卡片优先级。

---

## 🖼️ 软件界面与效果

<div align="center">

### 主界面

![快捷卡片启动器主界面](docs/images/quickcard-interface-1.77.png)

### 双击 Ctrl 找鼠标

![双击 Ctrl 后的鼠标定位波纹效果](docs/images/mouse-locator-effect.png)

</div>

---

## 🖼️ 界面结构速览

```text
┌──────────────────────────────────────────────────────────────┐
│ [我的卡片 1.77版] [皮肤: 深海星空 ▼] [找鼠标: 开启] [在线升级] [完全退出] [+ 添加卡片] │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │  python  │  │photoshop │  │ 兔子资料 │  │ 软路由   │      │
│  │ (文件夹) │  │  (文件)  │  │ (NAS目录)│  │  (URL)   │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
│                                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │  工作流  │  │ 手机投屏 │  │  IDM下载 │  │ 打包助手 │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

---

## 🚀 快速上手与使用指南

### 1. 基础操作
- **启动卡片**：直接鼠标左键单击目标卡片即可触发。
- **管理卡片**：在任意卡片上右键呼出菜单：
  - **向前移动 / 向后移动**：调整卡片在界面中的显示先后顺序。
  - **编辑**：重新修改标题、目标路径、URL 或卡片背景色。
  - **删除**：确认后永久移除该卡片。
- **收起与唤醒**：
  - 点击窗口右上角 **[X]** 或成功执行卡片动作后，程序会收起到悬浮球模式。
  - 鼠标左键**双击悬浮球**或系统托盘图标，即可瞬间恢复主界面。
  - 鼠标右键单击悬浮球可选择唤出窗口或彻底退出程序。

### 2. 添加新卡片
1. 点击主界面右上角的 **[添加卡片]** 按钮。
2. 输入显示标题（如 `项目代码` 或 `B站首页`）。
3. 选择功能类型：
   - 若选择 **folder**：点击右侧“浏览”直接选取本地或网络文件夹。
   - 若选择 **file**：点击右侧“浏览”选择电脑中的任意可执行文件或文档。
   - 若选择 **url**：输入目标网址（如 `192.168.0.1`，软件将自动校验并补全协议头）。
   - 若选择 **组合卡片**：选择动作类型并输入或浏览路径/网址，点击“添加”加入步骤；可用“上移”“下移”“删除”调整执行顺序。
4. （可选）点击“选择颜色”为卡片定制专属背景色。
5. 点击 **[确定]**，卡片即刻动态渲染至主面板。

---

## 🛠️ 项目结构与架构说明

```text
工作区/
├── main.py                     # 程序主入口与单实例管理
├── clear.py                    # Windows 托盘图标缓存残留清理工具
├── findmouse.py                # 找鼠标功能的独立脚本版（可单独运行）
├── config/
│   └── settings.json           # 卡片数据与用户偏好持久化配置
├── resources/                  # 皮肤底纹、纹理切片与背景图
├── src/
│   ├── core/
│   │   ├── config_manager.py   # 配置管理器（JSON 读写与数据操作）
│   │   └── plugin_interface.py # 卡片抽象基类 BaseCardAction
│   ├── plugins/
│   │   ├── card_implementations.py # 文件夹、文件、URL 具体功能实现
│   │   └── __init__.py         # 插件注册中心 PLUGINS
│   └── ui/
│       ├── main_window.py      # 主界面、添加卡片弹窗、系统托盘管理
│       ├── mouse_locator.py    # 键盘底层监听与水波纹渲染
│       ├── themes.py           # 5 大高颜值 QSS 主题配置
│       └── widgets.py          # 流式布局 FlowLayout、卡片部件与悬浮球部件
└── 快捷卡片启动器1.77.spec      # PyInstaller 打包规格文件（含更新助手）
```

### 🧩 开发者扩展：如何添加新类型的卡片？
本软件采用策略模式插件设计，添加诸如“运行CMD命令”、“执行Python脚本”等新功能无需变动主界面逻辑：
1. 打开 `src/plugins/card_implementations.py`，新建一个类继承 `BaseCardAction`：
   ```python
   from src.core.plugin_interface import BaseCardAction

   class CmdCardAction(BaseCardAction):
       def get_type_name(self) -> str:
           return "cmd"

       def execute(self, payload: dict, parent=None) -> bool:
           command = payload.get("command", "")
           import subprocess
           subprocess.Popen(command, shell=True)
           return True

       def get_config_widget(self, current_payload=None):
           from PyQt6.QtWidgets import QLineEdit
           edit = QLineEdit()
           if current_payload:
               edit.setText(current_payload.get("command", ""))
           return edit

       def get_payload_from_widget(self, widget):
           return {"command": widget.text()}
   ```
2. 在 `src/plugins/__init__.py` 的 `PLUGINS` 字典中注册该实例即可自动支持该类型卡片的添加、配置与执行！

---

## 💻 本地运行与打包分发

### 1. 运行依赖
- Python 3.10+
- 推荐使用专属虚拟环境隔离：
  ```bash
  # 创建并激活虚拟环境
  py -m venv .venv
  .venv\Scripts\activate

  # 安装依赖
  pip install -r requirements.txt
  ```

### 2. 启动开发版本
```bash
python main.py
```

### 3. 打包单文件绿色 EXE 和辅助更新程序
先单独构建更新助手，再运行 1.77 主程序规格；助手会被嵌入主程序，分发时只需主程序 EXE：
```bash
python -m PyInstaller --noconfirm --clean --onefile --noconsole --name 快捷卡片更新助手 src/core/update_helper.py
python -m PyInstaller --noconfirm --clean 快捷卡片启动器1.77.spec
```
打包生成的可执行文件位于 `dist/快捷卡片启动器1.77.exe`。更新助手位于 `dist/快捷卡片更新助手.exe`，并已嵌入主程序。

---

## 🧰 附带辅助工具

- **`clear.py` (Windows 托盘残留清理工具)**：
  - Windows 系统经常因软件强制退出而在任务栏托盘通知区域留下失效的“幽灵图标”。
  - 运行 `python clear.py`，可以智能扫描并清理旧版本托盘历史记录，一键平滑重启资源管理器刷新托盘。
- **`findmouse.py` (独立版找鼠标)**：
  - 如果您只希望单独运行“双击右 Ctrl 找鼠标”功能而无需卡片启动面板，可直接单独启动该脚本，轻巧常驻托盘。

---

## 📝 开源协议与版权
本项目遵循个人与团队内部效率工具开发规范，自由定制，按需扩展。
如有功能建议或架构升级需求，欢迎参与贡献！

