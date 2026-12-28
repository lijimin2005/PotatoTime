# -*- coding: utf-8 -*-
"""数据库：sqlite3 三张表（task 任务、record 打卡记录、setting 设置）及增删改查、搜索、统计、日历、校验。

说明：任务的“今日状态”（未完成 / 当日已完成）不存库，按今天的打卡数 ≥ 任务自己的 goal 现算，第二天自动归零。
"""
import os
import sqlite3
import sys

if getattr(sys, "frozen", False):          # 打包成 exe 后：数据放 exe 旁边
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "study.db")

SUBJECTS = ["Python", "数学", "英语", "专业课", "其他"]

FOCUS_MINUTES = 25
BREAK_MINUTES = 5
DEFAULT_GOAL = 4
DEFAULT_TASK_GOAL = 1
MAX_GOAL = 50
STATE_UNDONE = "未完成"
STATE_DONE = "当日已完成"


def connect(db_path=None):
    """连接数据库，没有表就建表。"""
    path = db_path or DB_PATH
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS task (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        subject TEXT NOT NULL,
        goal INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS record (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        task_id INTEGER,
        task_name TEXT NOT NULL,
        subject TEXT NOT NULL,
        minutes INTEGER NOT NULL,
        day TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS setting (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL)""")
    conn.commit()
    return conn


def check_name(name):
    """任务名称：去掉首尾空格后 1~30 个字，否则 ValueError。"""
    name = (name or "").strip()
    if not name:
        raise ValueError("任务名称不能为空")
    if len(name) > 30:
        raise ValueError("任务名称不能超过 30 个字")
    return name


def check_subject(subject):
    """科目必须在 SUBJECTS 列表里。"""
    if subject not in SUBJECTS:
        raise ValueError("科目只能从：Python、数学、英语、专业课、其他 里选")
    return subject


def check_minutes(value):
    """时长：1~180 的整数，否则 ValueError。"""
    try:
        minutes = int(str(value).strip())
    except ValueError:
        raise ValueError("时长要填数字")
    if not 1 <= minutes <= 180:
        raise ValueError("时长要在 1~180 分钟之间")
    return minutes


def check_goal(value):
    """目标番茄数：1~50 的整数，否则 ValueError。"""
    try:
        goal = int(str(value).strip())
    except ValueError:
        raise ValueError("目标番茄数要填数字")
    if not 1 <= goal <= MAX_GOAL:
        raise ValueError(f"目标番茄数要在 1~{MAX_GOAL} 个之间")
    return goal


def add_task(conn, name, subject, goal=DEFAULT_TASK_GOAL):
    """新增任务（goal = 这个任务每天要做几个番茄），返回新编号。"""
    cur = conn.execute("INSERT INTO task (name, subject, goal) VALUES (?, ?, ?)",
                       (check_name(name), check_subject(subject), check_goal(goal)))
    conn.commit()
    return cur.lastrowid


def get_task(conn, tid):
    return conn.execute("SELECT * FROM task WHERE id = ?", (tid,)).fetchone()


def list_tasks(conn, keyword="", subject=""):
    """多条件搜索任务：参数化拼接 WHERE，条件留空表示不限。"""
    sql = "SELECT * FROM task WHERE 1=1"
    args = []
    if keyword:
        sql += " AND name LIKE ?"
        args.append(f"%{keyword.strip()}%")
    if subject:
        sql += " AND subject = ?"
        args.append(subject)
    sql += " ORDER BY id DESC"
    return conn.execute(sql, args).fetchall()


def update_task(conn, tid, name, subject, goal):
    """修改任务的名称、科目、每天目标番茄数。"""
    conn.execute("UPDATE task SET name = ?, subject = ?, goal = ? WHERE id = ?",
                 (check_name(name), check_subject(subject), check_goal(goal), tid))
    conn.commit()


def delete_task(conn, tid):
    """删除任务（已有打卡记录保留）。"""
    conn.execute("DELETE FROM task WHERE id = ?", (tid,))
    conn.commit()


def add_record(conn, task_id, task_name, subject, minutes, day):
    """写一条打卡记录；task_id 为 None 表示自由专注。"""
    if not isinstance(minutes, int) or minutes <= 0:
        raise ValueError("专注分钟必须是正整数")
    conn.execute("INSERT INTO record (task_id, task_name, subject, minutes, day) VALUES (?, ?, ?, ?, ?)",
                 (task_id, task_name or "自由专注", subject, minutes, day))
    conn.commit()


def list_records(conn, limit=30):
    """最近 limit 条打卡记录，新的在前。"""
    return conn.execute("SELECT * FROM record ORDER BY id DESC LIMIT ?", (limit,)).fetchall()


def day_records(conn, day):
    """某一天的全部打卡记录。"""
    return conn.execute("SELECT * FROM record WHERE day = ? ORDER BY id", (day,)).fetchall()


def day_counts(conn):
    """每天完成几个番茄：{日期: 个数}。"""
    rows = conn.execute("SELECT day, COUNT(*) c FROM record GROUP BY day").fetchall()
    return {r["day"]: r["c"] for r in rows}


def summary(conn, today):
    """统计：今日 / 累计 的番茄数与分钟数，以及各科目番茄数。"""
    one = conn.execute("SELECT COUNT(*) c, COALESCE(SUM(minutes), 0) m FROM record WHERE day = ?",
                       (today,)).fetchone()
    total = conn.execute("SELECT COUNT(*) c, COALESCE(SUM(minutes), 0) m FROM record").fetchone()
    subjects = conn.execute(
        "SELECT subject, COUNT(*) c FROM record GROUP BY subject ORDER BY c DESC").fetchall()
    return {"today_count": one["c"], "today_minutes": one["m"],
            "total_count": total["c"], "total_minutes": total["m"],
            "subjects": subjects}


def task_day_counts(conn, day):
    """某天每个任务打卡了几个番茄：{任务编号: 个数}。"""
    rows = conn.execute("SELECT task_id, COUNT(*) c FROM record WHERE day = ? AND task_id IS NOT NULL "
                        "GROUP BY task_id", (day,)).fetchall()
    return {r["task_id"]: r["c"] for r in rows}


def task_states(conn, day):
    """某天每个任务的状态：{任务编号: (今日数, 每天目标, 状态)}；打卡数 ≥ goal 即当日已完成。"""
    counts = task_day_counts(conn, day)
    states = {}
    for r in list_tasks(conn):
        cnt = counts.get(r["id"], 0)
        states[r["id"]] = (cnt, r["goal"], STATE_DONE if cnt >= r["goal"] else STATE_UNDONE)
    return states


def get_goal(conn):
    """日历页每日目标番茄数，没设置过返回默认 4。"""
    row = conn.execute("SELECT value FROM setting WHERE key = 'goal'").fetchone()
    return int(row["value"]) if row else DEFAULT_GOAL


def set_goal(conn, value):
    """设置日历页每日目标番茄数（先校验 1~50），返回整数。"""
    goal = check_goal(value)
    conn.execute("INSERT INTO setting (key, value) VALUES ('goal', ?) "
                 "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (str(goal),))
    conn.commit()
    return goal


def today_state(conn, today):
    """当天总达标情况：(今日番茄数, 每日目标, 状态)。"""
    count = day_counts(conn).get(today, 0)
    goal = get_goal(conn)
    state = STATE_DONE if count >= goal else STATE_UNDONE
    return count, goal, state
