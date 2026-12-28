# -*- coding: utf-8 -*-
"""页签 4 统计：今日/累计概况、各科目番茄数、最近打卡记录。
"""
import datetime
import tkinter as tk
from tkinter import ttk

import db
import theme as th


class StatTab(ttk.Frame):
    """统计页：汇总文字 + 科目标 / 最近记录两张表。"""

    def __init__(self, master, app):
        super().__init__(master, padding=10)
        self.app = app
        self.conn = app.conn
        self._build()

    def _build(self):
        self.stat_var = tk.StringVar(value="")
        tk.Label(self, textvariable=self.stat_var, font=("Microsoft YaHei", 11, "bold"),
                 bg=th.BG, fg=th.BLUE_DARK).pack(anchor="w", pady=(0, 8))
        row = ttk.Frame(self)
        row.pack(fill="both", expand=True)

        left = ttk.LabelFrame(row, text="各科目番茄数", padding=6)
        left.pack(side="left", fill="both", expand=True, padx=(0, 6))
        self.sub_tree = ttk.Treeview(left, columns=("subject", "count"), show="headings", height=10)
        for c, text, w in (("subject", "科目", 130), ("count", "番茄数", 80)):
            self.sub_tree.heading(c, text=text)
            self.sub_tree.column(c, width=w, anchor="center")
        self.sub_tree.pack(fill="both", expand=True)

        right = ttk.LabelFrame(row, text="最近打卡记录", padding=6)
        right.pack(side="left", fill="both", expand=True, padx=(6, 0))
        self.rec_tree = ttk.Treeview(right, columns=("day", "task", "subject", "minutes"),
                                     show="headings", height=10)
        for c, text, w in (("day", "日期", 88), ("task", "任务", 150), ("subject", "科目", 70),
                           ("minutes", "分钟", 50)):
            self.rec_tree.heading(c, text=text)
            self.rec_tree.column(c, width=w, anchor="w" if c == "task" else "center")
        self.rec_tree.pack(fill="both", expand=True)

    def refresh(self):
        """刷新统计页，同时更新标题条上的今日/累计概况。"""
        s = db.summary(self.conn, datetime.date.today().isoformat())
        self.stat_var.set(f"今日 {s['today_count']} 个番茄 · {s['today_minutes']} 分钟　｜　"
                          f"累计 {s['total_count']} 个番茄 · {s['total_minutes']} 分钟")
        self.app.summary_var.set(f"今日 {s['today_count']} 番茄 · {s['today_minutes']} 分钟　｜　"
                                 f"累计 {s['total_count']} 番茄")
        self.sub_tree.delete(*self.sub_tree.get_children())
        for r in s["subjects"]:
            self.sub_tree.insert("", "end", values=(r["subject"], r["c"]))
        self.rec_tree.delete(*self.rec_tree.get_children())
        for r in db.list_records(self.conn, 30):
            self.rec_tree.insert("", "end",
                                 values=(r["day"], r["task_name"], r["subject"], r["minutes"]))
