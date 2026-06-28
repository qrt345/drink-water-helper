"""视觉 token：映射全局 design_template 的色彩/字号/间距/圆角/动效体系。

集中放在这里，挂件、气泡、面板统一引用，改一处全局生效。整体走清新水感蓝绿主色。
"""

# ---- 色彩 ----
COLOR_BG_PRIMARY = "#0f1b2d"        # 主背景（深蓝，挂件/面板底）
COLOR_BG_SECONDARY = "#16263d"      # 次级背景（卡片）
COLOR_BG_TERTIARY = "#1f3550"       # 更深层（输入框）
COLOR_BG_ELEVATED = "#1b2c45"       # 悬浮层（气泡、弹窗）

COLOR_TEXT_PRIMARY = "#eaf2fb"      # 主文字
COLOR_TEXT_SECONDARY = "#a9c0d6"    # 次级文字
COLOR_TEXT_MUTED = "#6f88a0"        # 弱化文字（时间戳）

COLOR_BORDER_DEFAULT = "#2a435f"
COLOR_BORDER_SUBTLE = "#21364f"

COLOR_ACCENT = "#3db8e8"            # 主强调（水感蓝）
COLOR_ACCENT_HOVER = "#54c7f2"
COLOR_ACCENT_SUBTLE = "rgba(61, 184, 232, 0.16)"

COLOR_WATER_TOP = "#5fd0f0"         # 水面亮色
COLOR_WATER_BOTTOM = "#2a8fc4"      # 水底深色
COLOR_WATER_DEEP = "#1f6fa3"        # 高水位更深

COLOR_SUCCESS = "#3ecf8e"
COLOR_WARNING = "#f0b429"
COLOR_DANGER = "#f06363"
COLOR_INFO = "#3db8e8"

# ---- 字号（px）----
TEXT_XS = 10
TEXT_SM = 12
TEXT_BASE = 14
TEXT_LG = 16
TEXT_XL = 20
TEXT_2XL = 28
TEXT_3XL = 36

# ---- 间距（px，4 基准）----
SPACE_1 = 4
SPACE_2 = 8
SPACE_3 = 12
SPACE_4 = 16
SPACE_5 = 20
SPACE_6 = 24
SPACE_8 = 32

# ---- 圆角 ----
RADIUS_SM = 4
RADIUS_MD = 8
RADIUS_LG = 12
RADIUS_XL = 16
RADIUS_FULL = 9999

# ---- 动效（ms）----
DURATION_FAST = 150
DURATION_NORMAL = 250
DURATION_SLOW = 400

# 偏柔和的字体栈：等线(DengXian, Win10 自带，笔画更轻柔) 优先，回退雅黑
FONT_FAMILY = "DengXian, 等线, Microsoft YaHei UI, Segoe UI, sans-serif"


def base_qss() -> str:
    """通用控件样式，挂件/面板统一 setStyleSheet 时拼接使用。"""
    return f"""
    * {{
        font-family: {FONT_FAMILY};
        color: {COLOR_TEXT_PRIMARY};
        outline: none;
    }}
    QPushButton {{
        background: {COLOR_BG_TERTIARY};
        border: 1px solid {COLOR_BORDER_DEFAULT};
        border-radius: {RADIUS_MD}px;
        padding: 6px 12px;
        font-size: {TEXT_BASE}px;
    }}
    QPushButton:hover {{
        background: {COLOR_BG_SECONDARY};
        border-color: {COLOR_ACCENT};
    }}
    QPushButton:pressed {{
        background: {COLOR_ACCENT_SUBTLE};
    }}
    QPushButton[accent="true"] {{
        background: {COLOR_ACCENT};
        border: none;
        color: #06222f;
        font-weight: 600;
    }}
    QPushButton[accent="true"]:hover {{
        background: {COLOR_ACCENT_HOVER};
    }}
    QLineEdit, QSpinBox {{
        background: {COLOR_BG_TERTIARY};
        border: 1px solid {COLOR_BORDER_DEFAULT};
        border-radius: {RADIUS_MD}px;
        padding: 5px 8px;
        font-size: {TEXT_BASE}px;
        selection-background-color: {COLOR_ACCENT};
    }}
    QLineEdit:focus, QSpinBox:focus {{
        border-color: {COLOR_ACCENT};
    }}
    QCheckBox {{ font-size: {TEXT_BASE}px; spacing: 8px; }}
    QToolTip {{
        background: {COLOR_BG_ELEVATED};
        color: {COLOR_TEXT_PRIMARY};
        border: 1px solid {COLOR_BORDER_DEFAULT};
        padding: 4px 8px;
    }}
    """
