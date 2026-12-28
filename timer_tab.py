# -*- coding: utf-8 -*-
"""页签 2 番茄钟：选任务、调专注/休息时长、倒计时、专注时全屏锁定（按住 Esc 3 秒紧急解锁）、完成打卡。
"""
import datetime
import tkinter as tk
from tkinter import messagebox, ttk

import db
import theme as th

LOCK_BG = "#0E1116"
LOCK_FG = "#FFFFFF"
LOCK_SUB = "#9FB3C8"
LOCK_OK = "#7FBF7F"
LOCK_HINT = "#5A6B7C"


class TimerTab(ttk.Frame):
    """番茄钟页：选任务和时长 → 大号倒计时 + 进度条 → 开始 / 重置。"""

    def __init__(self, master, app):
        super().__init__(master, padding=10)
        self.app = app
        self.conn = app.conn
        self._title = app.title()
        self._choices = {"自由专注": None}
        self.running = False
        self.in_round = False
        self.phase = "focus"
        self.focus_min = db.FOCUS_MINUTES
        self.break_min = db.BREAK_MINUTES
        self.total = self.left = self.focus_min * 60
        self.lock = None
        self._esc_job = None
        self._lock_guard = None
        self._build()
        self.reset_timer()

    def _build(self):
        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text="本次专注任务").pack(side="left")
        self.task_var = tk.StringVar()
        self.task_cb = ttk.Combobox(top, textvariable=self.task_var, state="readonly", width=30)
        self.task_cb.pack(side="left", padx=8)
        ttk.Label(top, text="专注(分)").pack(side="left", padx=(10, 0))
        self.focus_var = tk.StringVar(value=str(db.FOCUS_MINUTES))
        self.focus_spin = ttk.Spinbox(top, from_=1, to=180, width=4, justify="center",
                                      textvariable=self.focus_var)
        self.focus_spin.pack(side="left", padx=(4, 8))
        ttk.Label(top, text="休息(分)").pack(side="left")
        self.break_var = tk.StringVar(value=str(db.BREAK_MINUTES))
        self.break_spin = ttk.Spinbox(top, from_=1, to=180, width=4, justify="center",
                                      textvariable=self.break_var)
        self.break_spin.pack(side="left", padx=(4, 0))
        self.focus_var.trace_add("write", lambda *a: self.sync_time_display())

        center = ttk.Frame(self)
        center.pack(fill="both", expand=True)
        self.phase_var = tk.StringVar(value="准备开始")
        tk.Label(center, textvariable=self.phase_var, font=th.FONT_B, bg=th.BG,
                 fg=th.BLUE_DARK).pack(pady=(34, 0))
        self.time_var = tk.StringVar(value="25:00")
        tk.Label(center, textvariable=self.time_var, font=th.FONT_BIG, bg=th.BG,
                 fg=th.TEXT).pack()
        self.pb = ttk.Progressbar(center, length=420, maximum=100, style="Green.Horizontal.TProgressbar")
        self.pb.pack(pady=(6, 14))
        row = ttk.Frame(center)
        row.pack()
        self.start_btn = ttk.Button(row, text="开始专注", style="Blue.TButton", command=self.toggle_timer)
        self.start_btn.pack(side="left", padx=6)
        ttk.Button(row, text="重置", command=self.reset_timer).pack(side="left", padx=6)
        tk.Label(center, text="开始专注后整个屏幕会被锁定，计时结束才解除（紧急解锁：按住 Esc 3 秒）；"
                              "时长可在上面改（1~180 分钟）。",
                 font=th.FONT, bg=th.BG, fg=th.GRAY).pack(pady=14)

    def sync_time_display(self):
        """改“专注(分)”时，大号倒计时马上同步（没开始计时才同步）。"""
        if self.in_round:
            return
        try:
            minutes = db.check_minutes(self.focus_var.get())
        except ValueError:
            return
        self.focus_min = minutes
        self.total = self.left = minutes * 60
        self.show_time()

    def refresh_choices(self):
        """下拉框 = 自由专注 + 所有任务（标注科目和每天目标）。"""
        self._choices = {"自由专注": None}
        for r in db.list_tasks(self.conn):
            self._choices[f"{r['name']}（{r['subject']} · 每天{r['goal']}个）"] = r
        self.task_cb["values"] = list(self._choices)
        if self.task_var.get() not in self._choices:
            self.task_var.set("自由专注")

    def read_minutes(self):
        """读并校验“专注(分)/休息(分)”，返回 (专注, 休息)；填错弹窗返回 None。"""
        try:
            return db.check_minutes(self.focus_spin.get()), db.check_minutes(self.break_spin.get())
        except ValueError as exc:
            messagebox.showwarning("输入有误", str(exc), parent=self)
            return None

    def toggle_timer(self):
        """开始 / 暂停 / 继续。"""
        if self.running:
            self.running = False
            self.phase_var.set("已暂停")
            self.start_btn.config(text="继续")
            return
        if not self.in_round:
            got = self.read_minutes()
            if not got:
                return
            self.focus_min, self.break_min = got
            self.in_round = True
            self.phase = "focus"
            self.total = self.left = self.focus_min * 60
            self.task_cb.config(state="disabled")
            self.focus_spin.config(state="disabled")
            self.break_spin.config(state="disabled")
            self.show_time()
        self.running = True
        self.phase_var.set("专注中" if self.phase == "focus" else "休息中")
        self.start_btn.config(text="暂停")
        if self.phase == "focus" and not self.lock:
            self.show_lock()
        self._tick()

    def _tick(self):
        """每秒减 1 秒；减到 0 就结算。"""
        if not self.running:
            return
        self.left -= 1
        self.show_time()
        if self.left <= 0:
            self.running = False
            self.finish_focus() if self.phase == "focus" else self.finish_break()
            return
        self.after(1000, self._tick)

    def show_time(self):
        self.time_var.set(f"{self.left // 60:02d}:{self.left % 60:02d}")
        self.pb["value"] = (self.total - self.left) / self.total * 100
        if self.lock:
            self.lock_time.config(text=self.time_var.get())

    def show_lock(self):
        """专注锁定：全屏无边框置顶遮罩 + 全局抓输入 + 每 0.5 秒重新置顶。"""
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w = self.lock = tk.Toplevel(self)
        w.overrideredirect(True)                 # 无标题栏：不能拖动 / 最小化 / 点 ×
        w.geometry(f"{sw}x{sh}+0+0")             # 铺满主屏幕
        w.configure(bg=LOCK_BG)
        w.attributes("-topmost", True)           # 永远置顶
        task = self._choices.get(self.task_var.get())
        tk.Label(w, text="当前任务：" + (task["name"] if task else "自由专注"),
                 font=("Microsoft YaHei", 16, "bold"), bg=LOCK_BG, fg=LOCK_SUB).pack(pady=(sh // 4, 0))
        self.lock_time = tk.Label(w, text=self.time_var.get(), font=("Segoe UI", 80, "bold"),
                                  bg=LOCK_BG, fg=LOCK_FG)
        self.lock_time.pack(pady=(6, 8))
        tk.Label(w, text="专注中 —— 计时结束之前不能操作电脑", font=("Microsoft YaHei", 13),
                 bg=LOCK_BG, fg=LOCK_OK).pack()
        tk.Label(w, text="紧急解锁：按住 Esc 键 3 秒（会放弃本次专注，不计入打卡）",
                 font=("Microsoft YaHei", 10), bg=LOCK_BG, fg=LOCK_HINT).pack(side="bottom", pady=28)
        w.bind("<KeyPress-Escape>", self._esc_down)
        w.bind("<KeyRelease-Escape>", self._esc_up)
        w.protocol("WM_DELETE_WINDOW", lambda: None)   # 忽略 Alt+F4 / 关闭消息
        w.focus_force()
        try:
            w.grab_set_global()                  # 全局抓输入
        except tk.TclError:
            pass
        self._lock_guard = self.after(500, self._keep_on_top)
        self.app.title("专注中 · 计时结束前不要关电脑")

    def _keep_on_top(self):
        """每 0.5 秒把遮罩重新顶到最前并抢回焦点。"""
        if self.lock:
            self.lock.lift()
            self.lock.focus_force()
            self._lock_guard = self.after(500, self._keep_on_top)

    def _esc_down(self, _e):
        if self._esc_job is None:
            self._esc_job = self.after(3000, self.emergency_unlock)

    def _esc_up(self, _e):
        if self._esc_job:
            self.after_cancel(self._esc_job)
            self._esc_job = None

    def emergency_unlock(self):
        """紧急解锁：解除锁定并放弃本次专注（不计入打卡）。"""
        self._esc_job = None
        self.close_lock()
        self.reset_timer()
        self.app.title(self._title)
        messagebox.showinfo("已紧急解锁", "已解除屏幕锁定，本次专注已取消，不计入打卡。", parent=self)

    def close_lock(self):
        """关闭遮罩、取消置顶循环和 Esc 计时、恢复窗口标题。"""
        if self._lock_guard:
            self.after_cancel(self._lock_guard)
            self._lock_guard = None
        if self._esc_job:
            self.after_cancel(self._esc_job)
            self._esc_job = None
        if self.lock:
            self.lock.destroy()
            self.lock = None
        self.app.title(self._title)

    def finish_focus(self):
        """专注结束：先解锁 → 写打卡记录 → 切到休息并提示今日进度。"""
        self.close_lock()
        task = self._choices.get(self.task_var.get())
        today = datetime.date.today().isoformat()
        db.add_record(self.conn,
                      task["id"] if task else None,
                      task["name"] if task else "自由专注",
                      task["subject"] if task else "其他",
                      self.focus_min, today)
        self.bell()
        self.phase = "break"
        self.total = self.left = self.break_min * 60
        self.show_time()
        self.phase_var.set("休息中")
        self.start_btn.config(text="开始休息")
        self.app.refresh_all()
        if task:
            cnt = db.task_day_counts(self.conn, today).get(task["id"], 0)
            if cnt >= task["goal"]:
                tip = f"任务「{task['name']}」今日目标达成（{cnt}/{task['goal']}），任务页显示“{db.STATE_DONE}”！"
            else:
                tip = f"任务「{task['name']}」今日进度 {cnt}/{task['goal']}，还差 {task['goal'] - cnt} 个。"
        else:
            tip = "这次是自由专注，没有关联任务。"
        total, goal, _ = db.today_state(self.conn, today)
        messagebox.showinfo("番茄完成", f"完成一个番茄（{self.focus_min} 分钟），已记入打卡！\n{tip}\n"
                                        f"今日总打卡 {total}/{goal} 个番茄，休息 {self.break_min} 分钟再继续吧。",
                            parent=self)

    def finish_break(self):
        """休息结束：回到准备状态，解锁任务下拉框和时长输入框。"""
        self.bell()
        self.in_round = False
        self.task_cb.config(state="readonly")
        self.reset_timer()
        messagebox.showinfo("休息结束", "休息好了，开始下一个番茄吧！", parent=self)

    def reset_timer(self):
        """重置成“准备开始”（手动重置 / 休息结束 / 紧急解锁 都走这里）。"""
        self.close_lock()
        self.running = False
        self.in_round = False
        self.phase = "focus"
        try:
            self.focus_min = db.check_minutes(self.focus_spin.get())
        except ValueError:
            self.focus_min = db.FOCUS_MINUTES
        self.break_min = db.BREAK_MINUTES
        self.total = self.left = self.focus_min * 60
        self.task_cb.config(state="readonly")
        self.focus_spin.config(state="normal")
        self.break_spin.config(state="normal")
        self.phase_var.set("准备开始")
        self.start_btn.config(text="开始专注")
        self.show_time()
