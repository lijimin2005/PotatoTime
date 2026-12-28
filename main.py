# -*- coding: utf-8 -*-
"""PotatoTime 程序入口 + 主窗口：样式、标题条、四个页签、白天/黑夜模式切换。

运行方式：python main.py
"""
import tkinter as tk
from tkinter import messagebox, ttk

import db
import theme as th
from calendar_tab import CalendarTab
from stat_tab import StatTab
from task_tab import TaskTab
from timer_tab import TimerTab


class App(tk.Tk):
    """主窗口：样式 + 标题条 + 四个页签；数据操作全调 db.py 里的函数。"""

    def __init__(self, db_path=None):
        super().__init__()
        self.conn = db.connect(db_path)
        self.title("PotatoTime")
        self.geometry("920x620")
        self.minsize(860, 560)
        self.configure(bg=th.BG)
        self._style()
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.refresh_all()

    def _style(self):
        """ttk 样式：Win7 风格按钮、表头、进度条、输入框，颜色都来自 theme。"""
        s = ttk.Style(self)
        try:
            s.theme_use("clam")
        except tk.TclError:
            pass
        s.configure(".", font=th.FONT, background=th.BG)
        s.configure("TFrame", background=th.BG)
        s.configure("TLabel", background=th.BG, foreground=th.TEXT)
        s.configure("TButton", padding=(10, 5), background=th.BTN_BG, bordercolor=th.BTN_LINE,
                    lightcolor=th.BTN_LIGHT, darkcolor=th.BTN_DARK)
        s.map("TButton", background=[("active", th.BTN_ACTIVE), ("pressed", th.BTN_PRESS)],
              bordercolor=[("active", "#0078D7")])
        s.configure("Blue.TButton", font=th.FONT_B, padding=(14, 6), background=th.BLUE_BTN_BG,
                    bordercolor=th.BLUE_BTN_LINE, lightcolor=th.BLUE_BTN_LIGHT,
                    darkcolor=th.BLUE_BTN_DARK)
        s.map("Blue.TButton", background=[("active", th.BLUE_BTN_ACTIVE),
                                          ("pressed", th.BLUE_BTN_PRESS)])
        s.configure("TEntry", fieldbackground=th.FIELD_BG, foreground=th.TEXT)
        s.configure("TCombobox", fieldbackground=th.FIELD_BG, background=th.FIELD_BG,
                    foreground=th.TEXT, arrowcolor=th.TEXT)
        s.map("TCombobox", fieldbackground=[("readonly", th.FIELD_BG)],
              background=[("readonly", th.FIELD_BG), ("active", th.BTN_ACTIVE)],
              foreground=[("readonly", th.TEXT)],
              selectbackground=[("readonly", th.FIELD_BG)],
              selectforeground=[("readonly", th.TEXT)])
        s.configure("TSpinbox", fieldbackground=th.FIELD_BG, foreground=th.TEXT,
                    background=th.FIELD_BG, arrowcolor=th.TEXT)
        self.option_add("*TCombobox*Listbox*Background", th.FIELD_BG)
        self.option_add("*TCombobox*Listbox*Foreground", th.TEXT)
        s.configure("Treeview", rowheight=26, font=th.FONT, background=th.FIELD_BG,
                    fieldbackground=th.FIELD_BG, foreground=th.TEXT)
        s.configure("Treeview.Heading", font=th.FONT_B, background=th.HEAD_BG, foreground=th.HEAD_FG)
        s.map("Treeview", background=[("selected", th.SEL_BG)], foreground=[("selected", th.SEL_FG)])
        s.configure("TNotebook", background=th.BG)
        s.configure("TNotebook.Tab", font=th.FONT_B, padding=(16, 6), background=th.TAB_BG,
                    foreground=th.TAB_FG)
        s.map("TNotebook.Tab", background=[("selected", th.BG)])
        s.configure("Green.Horizontal.TProgressbar", background=th.GREEN, troughcolor=th.TROUGH)

    def _build_ui(self):
        """建标题条和四个页签（切换主题时会删掉重建）。"""
        self.top = tk.Frame(self, bg=th.BLUE)
        self.top.pack(fill="x")
        bar = tk.Frame(self.top, bg=th.BLUE, height=54)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="PotatoTime", font=("Microsoft YaHei", 15, "bold"),
                 bg=th.BLUE, fg=th.ON_BLUE).pack(side="left", padx=14)
        self.theme_btn = tk.Button(bar, text="切换为白天模式" if th.is_dark() else "切换为黑夜模式",
                                   font=th.FONT_B, bg=th.BLUE, fg=th.ON_BLUE,
                                   activebackground=th.BLUE, activeforeground=th.ON_BLUE,
                                   relief="flat", bd=0, cursor="hand2", command=self.toggle_theme)
        self.theme_btn.pack(side="right", padx=12)
        self.summary_var = tk.StringVar(value="")
        tk.Label(bar, textvariable=self.summary_var, font=th.FONT, bg=th.BLUE,
                 fg=th.HEADER_SUB).pack(side="right", padx=6)
        tk.Frame(self.top, bg=th.LINE, height=2).pack(fill="x")

        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True, padx=10, pady=8)
        nb = self.notebook = ttk.Notebook(self.body)
        nb.pack(fill="both", expand=True)
        self.task_tab = TaskTab(nb, self)
        self.timer_tab = TimerTab(nb, self)
        self.calendar_tab = CalendarTab(nb, self)
        self.stat_tab = StatTab(nb, self)
        nb.add(self.task_tab, text="任务管理")
        nb.add(self.timer_tab, text="番茄钟")
        nb.add(self.calendar_tab, text="日历")
        nb.add(self.stat_tab, text="统计")

    def toggle_theme(self):
        """白天 / 黑夜切换：换一套配色后重建界面；专注进行中不让切。"""
        if self.timer_tab.in_round and self.timer_tab.phase == "focus":
            messagebox.showinfo("提示", "专注进行中，结束或重置本轮后再切换主题。", parent=self)
            return
        th.set_dark(not th.is_dark())
        self.configure(bg=th.BG)
        self.top.destroy()
        self.body.destroy()
        self._style()
        self._build_ui()
        self.refresh_all()

    def refresh_all(self):
        """刷新四个页签和顶部概况。"""
        self.task_tab.refresh()
        self.timer_tab.refresh_choices()
        self.calendar_tab.refresh()
        self.stat_tab.refresh()

    def on_close(self):
        if self.timer_tab.running and not messagebox.askyesno(
                "退出确认", "番茄钟正在计时，确定退出吗？\n这次专注不会保存。", parent=self):
            return
        self.timer_tab.close_lock()
        self.conn.close()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
