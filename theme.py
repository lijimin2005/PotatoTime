# -*- coding: utf-8 -*-
"""界面配色和字体：白天 / 黑夜两套配色，主窗口右上角按钮切换。"""

# ---- 白天（Windows 7 / Aero 风格）----
LIGHT = {
    "BG": "#F0F0F0", "BLUE": "#1F6FB5", "BLUE_DARK": "#0D4F8B",
    "WHITE": "#FFFFFF", "ON_BLUE": "#FFFFFF", "TEXT": "#1E1E1E", "GRAY": "#6D6D6D",
    "HEADER_SUB": "#EAF4FF", "LINE": "#6FA8D6",
    "BANNER_BG": "#E4EEF7", "BANNER_FG": "#1F3B57", "DONE_BG": "#D8F0D2", "DONE_FG": "#1E6B2E",
    "BTN_BG": "#E1E1E1", "BTN_LINE": "#ADADAD", "BTN_LIGHT": "#F5F5F5", "BTN_DARK": "#CFCFCF",
    "BTN_ACTIVE": "#E5F1FB", "BTN_PRESS": "#CCE8FF",
    "BLUE_BTN_BG": "#E8F3FC", "BLUE_BTN_LINE": "#0078D7", "BLUE_BTN_LIGHT": "#F5FAFF",
    "BLUE_BTN_DARK": "#AED6F5", "BLUE_BTN_ACTIVE": "#D6ECFD", "BLUE_BTN_PRESS": "#B8DFFC",
    "TAB_BG": "#DCE6F0", "TAB_FG": "#324A5F",
    "FIELD_BG": "#FFFFFF", "HEAD_BG": "#E4EEF7", "HEAD_FG": "#1F3B57",
    "SEL_BG": "#CCE8FF", "SEL_FG": "#000000", "GREEN": "#06B025", "TROUGH": "#E6E6E6",
    "CAL_DONE_BG": "#C8E6C0", "CAL_DONE_FG": "#1E6B2E",
    "CAL_SOME_BG": "#FDEBC8", "CAL_SOME_FG": "#8A5A00",
    "CAL_NONE_BG": "#FFFFFF", "CAL_NONE_FG": "#1E1E1E", "WEEKEND": "#C0504D",
}

# ---- 黑夜 ----
DARK = {
    "BG": "#202124", "BLUE": "#16324F", "BLUE_DARK": "#8AB4F8",
    "WHITE": "#2B2F36", "ON_BLUE": "#FFFFFF", "TEXT": "#E8EAED", "GRAY": "#9AA0A6",
    "HEADER_SUB": "#BDD5EA", "LINE": "#3C5A7A",
    "BANNER_BG": "#2A3A4A", "BANNER_FG": "#8AB4F8", "DONE_BG": "#1F3D2A", "DONE_FG": "#A8E6A3",
    "BTN_BG": "#3C4043", "BTN_LINE": "#5F6368", "BTN_LIGHT": "#4A4F54", "BTN_DARK": "#2A2D31",
    "BTN_ACTIVE": "#4A5563", "BTN_PRESS": "#3A5A7A",
    "BLUE_BTN_BG": "#2A4A6B", "BLUE_BTN_LINE": "#8AB4F8", "BLUE_BTN_LIGHT": "#36597D",
    "BLUE_BTN_DARK": "#1F3A55", "BLUE_BTN_ACTIVE": "#356092", "BLUE_BTN_PRESS": "#2B5177",
    "TAB_BG": "#2B2F36", "TAB_FG": "#BDC1C6",
    "FIELD_BG": "#2B2F36", "HEAD_BG": "#3C4043", "HEAD_FG": "#E8EAED",
    "SEL_BG": "#3A5A7A", "SEL_FG": "#FFFFFF", "GREEN": "#06B025", "TROUGH": "#3C4043",
    "CAL_DONE_BG": "#1F4D2B", "CAL_DONE_FG": "#A8E6A3",
    "CAL_SOME_BG": "#4D3F1F", "CAL_SOME_FG": "#F5D27A",
    "CAL_NONE_BG": "#2B2F36", "CAL_NONE_FG": "#E8EAED", "WEEKEND": "#E07B75",
}

_dark = False


def is_dark():
    return _dark


def set_dark(flag):
    """切换配色：把当前那套颜色写进模块变量（th.BG / th.TEXT …）。"""
    global _dark
    _dark = bool(flag)
    globals().update(DARK if _dark else LIGHT)


set_dark(False)

FONT = ("Microsoft YaHei", 9)
FONT_B = ("Microsoft YaHei", 9, "bold")
FONT_BIG = ("Segoe UI", 44, "bold")
