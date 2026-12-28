# -*- coding: utf-8 -*-
"""界面冒烟测试：自动建两个任务 → 番茄钟跑 1 分钟 → 校验打卡、任务状态、日历、锁屏与主题切换。

运行（项目根目录）：python tests/gui_smoke.py
弹窗约 5 秒自动关闭，打印 GUI_SMOKE OK / FAIL（失败退出码 1）。
"""
import datetime
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import db             # noqa: E402
import theme as th    # noqa: E402
import main as app_mod  # noqa: E402


def run():
    path = os.path.join(tempfile.mkdtemp(), "smoke.db")
    app = app_mod.App(path)
    app.geometry("+40+40")
    timer = app.timer_tab
    task = app.task_tab
    calendar = app.calendar_tab
    app_mod.messagebox.showinfo = lambda *a, **k: None
    app_mod.messagebox.showwarning = lambda *a, **k: None
    result = {}

    def step1():
        t1 = db.add_task(app.conn, "背单词", "英语", 1)
        t2 = db.add_task(app.conn, "复习高数", "数学", 2)
        db.set_goal(app.conn, 1)
        app.refresh_all()
        result["task_ids"] = (t1, t2)
        result["rows"] = len(task.tree.get_children())
        result["state_before"] = task.tree.item(str(t1))["values"][4]
        label = next(k for k, v in timer._choices.items() if v and v["id"] == t1)
        timer.task_var.set(label)
        timer.focus_spin.set("1")
        result["sync_time"] = timer.time_var.get()
        timer.break_spin.set("1")
        timer.start_btn.invoke()
        result["start_time"] = timer.time_var.get()
        result["locked"] = timer.lock is not None
        timer.left = 2
        app.after(2600, step2)

    def step2():
        rows = db.list_records(app.conn)
        today = datetime.date.today().isoformat()
        t1, t2 = result["task_ids"]
        result["records"] = len(rows)
        result["minutes"] = rows[0]["minutes"] if rows else None
        result["rec_task"] = rows[0]["task_id"] if rows else None
        result["phase"] = timer.phase
        result["btn"] = timer.start_btn.cget("text")
        result["time"] = timer.time_var.get()
        result["t1_after"] = task.tree.item(str(t1))["values"][3:5]
        result["t2_after"] = task.tree.item(str(t2))["values"][3:5]
        result["cal_today"] = calendar.counts.get(today)
        result["unlocked"] = timer.lock is None
        result["summary"] = app.stat_tab.stat_var.get()
        app.toggle_theme()
        result["dark_on"] = th.is_dark()
        result["rows_dark"] = len(app.task_tab.tree.get_children())
        app.toggle_theme()
        result["dark_off"] = th.is_dark()
        app.destroy()

    app.after(500, step1)
    app.mainloop()
    ok = (result.get("rows") == 2 and result.get("records") == 1 and result.get("minutes") == 1
          and result.get("rec_task") == result.get("task_ids", (None,))[0]
          and result.get("phase") == "break" and result.get("btn") == "开始休息"
          and result.get("time") == "01:00" and result.get("start_time") in ("01:00", "00:59")
          and result.get("state_before") == db.STATE_UNDONE
          and result.get("t1_after") == ["1/1个", db.STATE_DONE]
          and result.get("t2_after") == ["0/2个", db.STATE_UNDONE]
          and result.get("cal_today") == 1
          and result.get("sync_time") == "01:00"
          and result.get("locked") is True and result.get("unlocked") is True
          and result.get("dark_on") is True and result.get("dark_off") is False
          and result.get("rows_dark") == 2)
    print("GUI_SMOKE", "OK" if ok else "FAIL", result)
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
