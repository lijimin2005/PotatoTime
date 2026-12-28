# -*- coding: utf-8 -*-
"""单元测试：增删改查、搜索、统计、校验、每日目标、日历、任务今日状态（13 条，含正常 / 边界 / 异常）。

运行（项目根目录）：python -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import db  # noqa: E402


class DbTest(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "test.db")
        self.conn = db.connect(self.path)

    def tearDown(self):
        self.conn.close()

    def test_01_add_and_list(self):
        """正常：新增任务后能查出来，默认每天目标 1 个番茄"""
        tid = db.add_task(self.conn, "背单词", "英语")
        rows = db.list_tasks(self.conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], tid)
        self.assertEqual(rows[0]["name"], "背单词")
        self.assertEqual(rows[0]["goal"], db.DEFAULT_TASK_GOAL)

    def test_02_search_and_filter(self):
        """正常 + 边界：按关键字 / 科目筛选，查不到时返回空列表"""
        db.add_task(self.conn, "背单词 Unit 5", "英语")
        db.add_task(self.conn, "复习高数", "数学")
        db.add_task(self.conn, "写实验报告", "Python")
        self.assertEqual(len(db.list_tasks(self.conn, keyword="背单词")), 1)
        self.assertEqual(len(db.list_tasks(self.conn, subject="数学")), 1)
        self.assertEqual(len(db.list_tasks(self.conn, keyword="背单词", subject="英语")), 1)
        self.assertEqual(len(db.list_tasks(self.conn, keyword="不存在")), 0)

    def test_03_update_and_delete(self):
        """正常：改名改科目改目标；删除后查不到"""
        tid = db.add_task(self.conn, "旧名字", "其他", 2)
        db.update_task(self.conn, tid, "新名字", "Python", 5)
        row = db.get_task(self.conn, tid)
        self.assertEqual((row["name"], row["subject"], row["goal"]), ("新名字", "Python", 5))
        db.delete_task(self.conn, tid)
        self.assertIsNone(db.get_task(self.conn, tid))

    def test_04_bad_name(self):
        """异常：空名称 / 全是空格 / 超过 30 个字，都要报 ValueError"""
        for bad in ("", "   ", "长" * 31):
            with self.assertRaises(ValueError):
                db.add_task(self.conn, bad, "英语")

    def test_05_bad_subject_and_goal(self):
        """异常：科目不在列表里 / 目标番茄数乱填 → 报 ValueError"""
        with self.assertRaises(ValueError):
            db.add_task(self.conn, "写代码", "不存在的科目")
        for bad in (0, 51, -1, "abc", ""):
            with self.assertRaises(ValueError):
                db.add_task(self.conn, "写代码", "Python", bad)

    def test_06_global_goal(self):
        """正常 + 边界 + 异常：日历页每日目标默认 4，可改；1~50 合法，0 / 51 / 字母 报错"""
        self.assertEqual(db.get_goal(self.conn), db.DEFAULT_GOAL)
        self.assertEqual(db.set_goal(self.conn, "6"), 6)
        self.assertEqual(db.get_goal(self.conn), 6)
        self.assertEqual(db.set_goal(self.conn, "50"), 50)
        self.assertEqual(db.set_goal(self.conn, "1"), 1)
        for bad in (0, 51, -1, "abc", ""):
            with self.assertRaises(ValueError):
                db.set_goal(self.conn, bad)

    def test_07_record_and_summary(self):
        """正常：写打卡记录后，今日 / 累计 / 各科目统计都对"""
        today = "2026-12-27"
        db.add_record(self.conn, None, "背单词", "英语", 25, today)
        db.add_record(self.conn, None, "背单词", "英语", 25, today)
        db.add_record(self.conn, None, "复习高数", "数学", 25, "2026-12-26")
        s = db.summary(self.conn, today)
        self.assertEqual((s["today_count"], s["today_minutes"]), (2, 50))
        self.assertEqual((s["total_count"], s["total_minutes"]), (3, 75))
        self.assertEqual((s["subjects"][0]["subject"], s["subjects"][0]["c"]), ("英语", 2))

    def test_08_bad_minutes(self):
        """异常：分钟数 0 或负数不能写入"""
        for bad in (0, -5):
            with self.assertRaises(ValueError):
                db.add_record(self.conn, None, "任务", "英语", bad, "2026-12-27")

    def test_09_limit_and_persist(self):
        """边界 + 持久化：只取最近 3 条（新的在前）；重连数据库数据还在"""
        for i in range(5):
            db.add_record(self.conn, None, f"任务{i}", "Python", 25, "2026-12-27")
        rows = db.list_records(self.conn, limit=3)
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[0]["task_name"], "任务4")
        db.set_goal(self.conn, 7)
        self.conn.close()
        self.conn = db.connect(self.path)
        self.assertEqual(len(db.list_records(self.conn)), 5)
        self.assertEqual(db.get_goal(self.conn), 7)

    def test_10_check_minutes(self):
        """正常 + 异常：专注/休息时长必须是 1~180 的整数"""
        self.assertEqual(db.check_minutes("45"), 45)
        self.assertEqual(db.check_minutes(180), 180)
        self.assertEqual(db.check_minutes(1), 1)
        for bad in (0, 181, -3, "abc", ""):
            with self.assertRaises(ValueError):
                db.check_minutes(bad)

    def test_11_day_counts_and_records(self):
        """正常（日历用）：每天番茄数统计正确；某天的记录能单独取出来"""
        db.add_record(self.conn, None, "背单词", "英语", 25, "2026-12-26")
        db.add_record(self.conn, None, "背单词", "英语", 25, "2026-12-26")
        db.add_record(self.conn, None, "写报告", "Python", 25, "2026-12-27")
        counts = db.day_counts(self.conn)
        self.assertEqual(counts, {"2026-12-26": 2, "2026-12-27": 1})
        rows = db.day_records(self.conn, "2026-12-26")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["task_name"], "背单词")
        self.assertEqual(len(db.day_records(self.conn, "2026-12-01")), 0)

    def test_12_task_states_daily(self):
        """正常 + 边界：任务今日状态 = 今天该任务的番茄数 vs 它自己的每天目标；第二天自动归零"""
        today = "2026-12-27"
        t1 = db.add_task(self.conn, "背单词", "英语", 2)
        t2 = db.add_task(self.conn, "写报告", "Python", 3)
        db.add_record(self.conn, t1, "背单词", "英语", 25, today)
        db.add_record(self.conn, None, "自由专注", "其他", 25, today)
        states = db.task_states(self.conn, today)
        self.assertEqual(states[t1], (1, 2, db.STATE_UNDONE))
        self.assertEqual(states[t2], (0, 3, db.STATE_UNDONE))
        db.add_record(self.conn, t1, "背单词", "英语", 25, today)
        states = db.task_states(self.conn, today)
        self.assertEqual(states[t1], (2, 2, db.STATE_DONE))
        self.assertEqual(states[t2][2], db.STATE_UNDONE)
        states_next_day = db.task_states(self.conn, "2026-12-28")
        self.assertEqual(states_next_day[t1], (0, 2, db.STATE_UNDONE))

    def test_13_global_today_state(self):
        """正常 + 边界：日历页的当天总目标状态（今日总数 vs 每日目标）"""
        db.set_goal(self.conn, 2)
        today = "2026-12-27"
        db.add_record(self.conn, None, "任务", "英语", 25, today)
        self.assertEqual(db.today_state(self.conn, today), (1, 2, db.STATE_UNDONE))
        db.add_record(self.conn, None, "任务", "英语", 25, today)
        self.assertEqual(db.today_state(self.conn, today), (2, 2, db.STATE_DONE))
        self.assertEqual(db.today_state(self.conn, "2026-12-28")[2], db.STATE_UNDONE)


if __name__ == "__main__":
    unittest.main(verbosity=2)
