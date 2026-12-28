# -*- coding: utf-8 -*-
"""页签 3 日历：月历显示每天番茄数（≥ 每日目标的日子标绿 ✓），点某天看当天记录，每日目标也在本页设置。
"""
import calendar
import datetime
import tkinter as tk
from tkinter import messagebox, ttk

import db
import theme as th


class CalendarTab(ttk.Frame):
    """日历页：翻月 + 目标设置 + 月历格子 + 右侧当天记录。"""

    def __init__(self, master, app):
        super().__init__(master, padding=10)
        self.app = app
        self.conn = app.conn
        today = datetime.date.today()
        self.year, self.month = today.year, today.month
        self.selected = today.isoformat()
        self.counts = {}
        self.goal = db.get_goal(self.conn)
        self._build()

    def _build(self):
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))
        ttk.Button(top, text="← 上月", command=lambda: self.change_month(-1)).pack(side="left")
        self.month_var = tk.StringVar()
        tk.Label(top, textvariable=self.month_var, font=("Microsoft YaHei", 12, "bold"),
                 bg=th.BG, fg=th.BLUE_DARK, width=12).pack(side="left", padx=8)
        ttk.Button(top, text="下月 →", command=lambda: self.change_month(1)).pack(side="left")
        ttk.Button(top, text="回到今天", command=self.back_today).pack(side="left", padx=6)
        ttk.Button(top, text="保存目标", style="Blue.TButton", command=self.save_goal).pack(side="right")
        self.goal_spin = ttk.Spinbox(top, from_=1, to=db.MAX_GOAL, width=4, justify="center")
        self.goal_spin.set(str(self.goal))
        self.goal_spin.pack(side="right", padx=(4, 10))
        ttk.Label(top, text="每日目标番茄数").pack(side="right")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        self.grid_frame = tk.Frame(body, bg=th.BG)
        self.grid_frame.pack(side="left", anchor="n")
        for c, week in enumerate("一二三四五六日"):
            tk.Label(self.grid_frame, text=week, width=9, font=th.FONT_B, bg=th.BG,
                     fg=th.WEEKEND if c >= 5 else th.TEXT).grid(row=0, column=c, pady=(0, 2))
        self.cells = []
        for r in range(1, 7):
            row = []
            for c in range(7):
                btn = tk.Button(self.grid_frame, text="", width=9, height=2, font=th.FONT,
                                relief="groove", bd=1, bg=th.CAL_NONE_BG,
                                activebackground=th.SEL_BG, cursor="hand2")
                btn.grid(row=r, column=c, padx=1, pady=1)
                row.append(btn)
            self.cells.append(row)

        right = ttk.LabelFrame(body, text="当日打卡记录", padding=6)
        right.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.day_var = tk.StringVar()
        tk.Label(right, textvariable=self.day_var, font=th.FONT_B, bg=th.BG, fg=th.BLUE_DARK,
                 anchor="w").pack(fill="x", pady=(0, 4))
        self.rec_tree = ttk.Treeview(right, columns=("task", "subject", "minutes"),
                                     show="headings", height=12)
        for c, text, w in (("task", "任务", 170), ("subject", "科目", 70), ("minutes", "分钟", 50)):
            self.rec_tree.heading(c, text=text)
            self.rec_tree.column(c, width=w, anchor="w" if c == "task" else "center")
        self.rec_tree.pack(fill="both", expand=True)
        tk.Label(right, text="图例：绿=达标(≥每日目标)  黄=有打卡  白=没打卡",
                 font=th.FONT, bg=th.BG, fg=th.GRAY).pack(anchor="w", pady=(6, 0))

    def change_month(self, delta):
        m = self.month + delta
        if m < 1:
            self.year, self.month = self.year - 1, 12
        elif m > 12:
            self.year, self.month = self.year + 1, 1
        else:
            self.month = m
        self.refresh()

    def back_today(self):
        today = datetime.date.today()
        self.year, self.month = today.year, today.month
        self.selected = today.isoformat()
        self.refresh()

    def select_day(self, day):
        self.selected = day
        self.refresh()

    def save_goal(self):
        """保存每日目标番茄数（1~50），保存后各页状态马上跟着变。"""
        try:
            self.goal = db.set_goal(self.conn, self.goal_spin.get())
        except ValueError as exc:
            messagebox.showwarning("输入有误", str(exc), parent=self)
            return
        messagebox.showinfo("已保存", f"每日目标改成 {self.goal} 个番茄。\n"
                                      f"今天达到这个数，任务管理页就显示“{db.STATE_DONE}”。", parent=self)
        self.app.refresh_all()

    def refresh(self):
        """重画月历格子 + 刷新右侧当天记录。"""
        self.goal = db.get_goal(self.conn)
        self.goal_spin.set(str(self.goal))
        self.counts = db.day_counts(self.conn)
        self.month_var.set(f"{self.year} 年 {self.month} 月")

        weeks = calendar.Calendar(firstweekday=0).monthdayscalendar(self.year, self.month)
        for r in range(6):
            for c in range(7):
                btn = self.cells[r][c]
                day = weeks[r][c] if r < len(weeks) else 0
                if day == 0:
                    btn.config(text="", bg=th.BG, state="disabled", relief="flat", bd=0)
                    continue
                ds = f"{self.year:04d}-{self.month:02d}-{day:02d}"
                cnt = self.counts.get(ds, 0)
                done = cnt >= self.goal
                if done:
                    bg, fg = th.CAL_DONE_BG, th.CAL_DONE_FG
                elif cnt > 0:
                    bg, fg = th.CAL_SOME_BG, th.CAL_SOME_FG
                else:
                    bg, fg = th.CAL_NONE_BG, th.CAL_NONE_FG
                mark = " ✓" if done else ""
                btn.config(text=f"{day}{mark}\n{cnt} 个番茄", bg=bg, fg=fg, state="normal",
                           relief="solid" if ds == self.selected else "groove",
                           bd=2 if ds == self.selected else 1,
                           command=lambda d=ds: self.select_day(d))
        self._show_day()

    def _show_day(self):
        """右侧显示选中日期的打卡记录和达标状态。"""
        day = self.selected
        cnt = self.counts.get(day, 0)
        state = db.STATE_DONE if cnt >= self.goal else db.STATE_UNDONE
        self.day_var.set(f"{day}：{cnt} 个番茄（{state}）")
        self.rec_tree.delete(*self.rec_tree.get_children())
        for r in db.day_records(self.conn, day):
            self.rec_tree.insert("", "end", values=(r["task_name"], r["subject"], r["minutes"]))
