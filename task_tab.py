# -*- coding: utf-8 -*-
"""页签 1 任务管理：新增 / 编辑 / 删除 / 按关键字、科目、今日状态搜索。

“今日状态”不存库，每天现算：今天这个任务打卡数 ≥ 它自己的每天目标 → 当日已完成，否则未完成。
"""
import datetime
import tkinter as tk
from tkinter import messagebox, ttk

import db
import theme as th


class TaskTab(ttk.Frame):
    """任务管理页：提示条 + 搜索行 + 任务表格 + 操作按钮。"""

    def __init__(self, master, app):
        super().__init__(master, padding=10)
        self.app = app
        self.conn = app.conn
        self.today = datetime.date.today().isoformat()
        self._build()

    def _build(self):
        self.banner = tk.Label(self, text="", font=th.FONT_B, anchor="w", padx=8, pady=4,
                               bg=th.BANNER_BG, fg=th.BANNER_FG)
        self.banner.pack(fill="x", pady=(0, 8))

        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text="关键字").pack(side="left")
        self.kw_var = tk.StringVar()
        kw_entry = ttk.Entry(top, textvariable=self.kw_var, width=14)
        kw_entry.pack(side="left", padx=(4, 10))
        kw_entry.bind("<Return>", lambda e: self.refresh())
        ttk.Label(top, text="科目").pack(side="left")
        self.sub_var = tk.StringVar(value="全部")
        cb1 = ttk.Combobox(top, textvariable=self.sub_var, state="readonly", width=8,
                           values=["全部"] + db.SUBJECTS)
        cb1.pack(side="left", padx=(4, 10))
        cb1.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Label(top, text="今日状态").pack(side="left")
        self.st_var = tk.StringVar(value="全部")
        cb2 = ttk.Combobox(top, textvariable=self.st_var, state="readonly", width=10,
                           values=["全部", db.STATE_UNDONE, db.STATE_DONE])
        cb2.pack(side="left", padx=(4, 10))
        cb2.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Button(top, text="搜索", style="Blue.TButton", command=self.refresh).pack(side="left")
        ttk.Button(top, text="重置", command=self.reset_search).pack(side="left", padx=6)

        wrap = ttk.Frame(self)
        wrap.pack(fill="both", expand=True)
        cols = ("id", "name", "subject", "progress", "status", "created")
        self.tree = ttk.Treeview(wrap, columns=cols, show="headings", selectmode="browse")
        for c, text, w in (("id", "编号", 50), ("name", "任务名称", 290), ("subject", "科目", 80),
                           ("progress", "今日进度", 90), ("status", "今日状态", 100),
                           ("created", "创建时间", 140)):
            self.tree.heading(c, text=text)
            self.tree.column(c, width=w, anchor="w" if c == "name" else "center")
        bar = ttk.Scrollbar(wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self.edit_task())

        btns = ttk.Frame(self)
        btns.pack(fill="x", pady=(8, 0))
        ttk.Button(btns, text="新增任务", style="Blue.TButton", command=self.add_task).pack(side="left")
        ttk.Button(btns, text="编辑", command=self.edit_task).pack(side="left", padx=6)
        ttk.Button(btns, text="删除", command=self.delete_task).pack(side="left")
        self.count_var = tk.StringVar(value="")
        tk.Label(btns, textvariable=self.count_var, bg=th.BG, fg=th.GRAY, font=th.FONT).pack(side="right")

    def refresh(self):
        """刷新提示条和任务表格：多条件搜索 + 按今日状态筛选。"""
        self.today = datetime.date.today().isoformat()
        states = db.task_states(self.conn, self.today)
        total_today = db.day_counts(self.conn).get(self.today, 0)

        done_tasks = sum(1 for v in states.values() if v[2] == db.STATE_DONE)
        all_done = bool(states) and done_tasks == len(states)
        self.banner.config(
            text=f"今日已打卡 {total_today} 个番茄 ｜ 任务 {done_tasks}/{len(states)} 个今日已完成",
            bg=th.DONE_BG if all_done else th.BANNER_BG,
            fg=th.DONE_FG if all_done else th.BANNER_FG)

        sub, st = self.sub_var.get(), self.st_var.get()
        rows = db.list_tasks(self.conn, self.kw_var.get().strip(),
                             "" if sub == "全部" else sub)
        self.tree.delete(*self.tree.get_children())
        shown = 0
        for r in rows:
            cnt, goal, state = states[r["id"]]
            if st != "全部" and st != state:
                continue
            self.tree.insert("", "end", iid=str(r["id"]),
                             values=(r["id"], r["name"], r["subject"], f"{cnt}/{goal}个",
                                     state, r["created_at"][:16]))
            shown += 1
        self.count_var.set(f"共 {shown} 条任务")

    def reset_search(self):
        self.kw_var.set("")
        self.sub_var.set("全部")
        self.st_var.set("全部")
        self.refresh()

    def selected_id(self):
        """取选中的任务编号；没选中就提示并返回 None。"""
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("提示", "请先在列表里选择一条任务", parent=self)
            return None
        return int(sel[0])

    def ask_task(self, title, name="", subject=None, goal=1):
        """新增/编辑共用的小对话框：返回 (名称, 科目, 目标)，取消返回 None。"""
        dlg = tk.Toplevel(self)
        dlg.title(title)
        dlg.configure(bg=th.BG)
        dlg.resizable(False, False)
        dlg.transient(self)
        dlg.grab_set()
        frm = ttk.Frame(dlg, padding=14)
        frm.pack()
        ttk.Label(frm, text="任务名称").grid(row=0, column=0, sticky="w", pady=5)
        name_var = tk.StringVar(value=name)
        entry = ttk.Entry(frm, textvariable=name_var, width=28)
        entry.grid(row=0, column=1, padx=(10, 0), pady=5)
        ttk.Label(frm, text="科目").grid(row=1, column=0, sticky="w", pady=5)
        sub_var = tk.StringVar(value=subject or db.SUBJECTS[0])
        ttk.Combobox(frm, textvariable=sub_var, values=db.SUBJECTS, state="readonly",
                     width=26).grid(row=1, column=1, padx=(10, 0), pady=5)
        ttk.Label(frm, text="每天目标番茄数").grid(row=2, column=0, sticky="w", pady=5)
        goal_var = tk.StringVar(value=str(goal))
        ttk.Spinbox(frm, from_=1, to=db.MAX_GOAL, textvariable=goal_var, width=8,
                    justify="center").grid(row=2, column=1, sticky="w", padx=(10, 0), pady=5)
        result = {}

        def ok():
            try:
                result["data"] = (db.check_name(name_var.get()), db.check_subject(sub_var.get()),
                                  db.check_goal(goal_var.get()))
            except ValueError as exc:
                messagebox.showwarning("输入有误", str(exc), parent=dlg)
                return
            dlg.destroy()

        row = ttk.Frame(frm)
        row.grid(row=3, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(row, text="保存", style="Blue.TButton", command=ok).pack(side="right")
        ttk.Button(row, text="取消", command=dlg.destroy).pack(side="right", padx=6)
        dlg.bind("<Return>", lambda e: ok())
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        dlg.update_idletasks()
        x = self.winfo_rootx() + (self.winfo_width() - dlg.winfo_reqwidth()) // 2
        y = self.winfo_rooty() + (self.winfo_height() - dlg.winfo_reqheight()) // 3
        dlg.geometry(f"+{x}+{y}")
        entry.focus_set()
        self.wait_window(dlg)
        return result.get("data")

    def add_task(self):
        data = self.ask_task("新增任务")
        if data:
            db.add_task(self.conn, *data)
            self.app.refresh_all()

    def edit_task(self):
        tid = self.selected_id()
        if tid is None:
            return
        row = db.get_task(self.conn, tid)
        data = self.ask_task("编辑任务", row["name"], row["subject"], row["goal"])
        if data:
            db.update_task(self.conn, tid, *data)
            self.app.refresh_all()

    def delete_task(self):
        tid = self.selected_id()
        if tid is None:
            return
        if messagebox.askyesno("删除确认", "确定删除选中的任务吗？\n已产生的打卡记录会保留。", parent=self):
            db.delete_task(self.conn, tid)
            self.app.refresh_all()
