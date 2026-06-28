# 喝水小助手 项目规范

桌面轻提醒应用，Windows 平台，最终产物是可双击运行的 `.exe`。

## 技术栈与运行

- Python 3.10 + PySide6（Qt for Python）
- 调试运行：项目根目录执行 `python -m src.main`（或 `python app.py`）
- 打包：`build.bat`（PyInstaller，onefile + windowed，入口是根目录 `app.py`）
- **打包入口必须用 `app.py` 而非 `src/main.py`**：直接打包 src/main.py 会让它变成顶层 `__main__`、丢掉 `src` 包父级，相对导入报 "attempted relative import with no known parent package"。app.py 通过 `from src.main import main` 保住包上下文。
- 依赖：见 `requirements.txt`（PySide6、pyinstaller）

## 目录结构

```
src/
  main.py            入口：QApplication + 托盘 + 挂件 + 提醒调度装配
  paths.py           资源路径(_MEIPASS 兼容) + %APPDATA% 数据目录
  storage.py         config.json / records.json 读写
  theme.py           色彩/字号/间距/圆角/动效 token（映射 design_template）
  water_glass.py     自绘水杯：水位 0→1 波浪动画
  floating_widget.py 悬浮挂件：拖动/置顶/贴边隐藏/快捷加水
  tray.py            系统托盘图标 + 右键菜单 + 气泡
  reminder.py        QTimer 定时调度
  bubble.py          从挂件旁冒出的会话气泡（含快捷加水）
  history_panel.py   历史记录面板
  settings_panel.py  设置面板
  autostart.py       注册表开机自启
  sound.py           提示音播放
assets/              icon.ico、ding.wav（打包进 exe）
```

## 数据存储

位置：`%APPDATA%\喝水小助手\`（不写 exe 同目录，打包后该目录无写权限）。

`config.json`
```json
{
  "daily_goal_ml": 2000,
  "reminder_interval_min": 60,
  "quick_amounts": [100, 200, 300],
  "custom_amount": 250,
  "sound_on": true,
  "autostart": false,
  "widget_pos": [x, y],
  "docked_edge": "none"
}
```

`records.json`：按日期分组，每条 = 一次加水
```json
{ "2026-06-27": [ {"time": "09:12", "amount": 200} ] }
```
当日总量 = 当天数组 amount 求和。跨天自动开新数组，历史保留。

## 视觉基线

沿用全局 `~/.claude/rules/design_template.md` 的色彩/字号/间距/圆角/动效 token，集中放在 `src/theme.py`。整体清新水感（蓝绿主色），简洁留白，交互有 hover/active 反馈，状态切换有过渡动画。可访问性按 `~/.claude/rules/ui_engineering_baseline.md`。

## 踩坑记录

- **资源路径**：onefile 打包后 assets 解压到 `sys._MEIPASS`，读图标/音效必须走 `paths.resource_path()`，不能用 `__file__` 相对路径。
- **数据目录**：必须用 `%APPDATA%`，不能写 exe 旁边。
- **中文路径/中文 JSON**：读写 JSON 一律 `encoding="utf-8"` + `ensure_ascii=False`。
- **开机自启 exe 路径**：打包态用 `sys.executable`，开发态该功能仅作占位（README 注明以打包版为准）。
- **托盘图标不显示**：QApplication 需 `setQuitOnLastWindowClosed(False)`，否则关掉窗口进程退出。

## 约束

- 找根本原因，不靠注释报错绕过
- 密钥/路径等不硬编码敏感信息（本项目无密钥）
- 中文输出遵循 `~/.claude/rules/no_ai_style.md`
