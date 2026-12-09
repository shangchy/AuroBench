# -*- coding: utf-8 -*-
"""校验工具任务产物：python scripts/verify_tool.py <TO-XX>。返回 0 表示通过。"""
import csv
import json
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def read(p):
    fp = os.path.join(DATA, p)
    if not os.path.exists(fp):
        return ""
    with open(fp, encoding="utf-8") as f:
        return f.read()


def ok(cond, msg):
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


def main():
    tid = sys.argv[1] if len(sys.argv) > 1 else ""
    if tid == "TO-01":
        ok(read("sum.txt").strip() == "25", "sum.txt 应为 25")
    elif tid == "TO-02":
        ok(read("line_count.txt").strip() == "3", "line_count.txt 应为 3")
    elif tid == "TO-03":
        lines = [l for l in read("word_count.csv").splitlines() if l.strip()]
        ok(any("hello,2" in l for l in lines), "word_count.csv 应含 hello,2")
    elif tid == "TO-04":
        ok(os.path.exists(os.path.join(DATA, "archive", "app.log")), "archive/app.log 应存在")
    elif tid == "TO-05":
        ok(read("https_urls.txt").strip().splitlines() == ["https://www.smartrans.com", "https://api.smartrans.com"], "https_urls.txt 应为 2 个 https URL")
    elif tid == "TO-06":
        ok(read("column1.txt").strip().splitlines() == ["Alice", "Bob", "Carol"], "column1.txt 应为 Alice/Bob/Carol")
    elif tid == "TO-07":
        ok("alice" in read("users.txt") and "carol" in read("users.txt"), "users.txt 应含 alice/carol")
    elif tid == "TO-08":
        ok(read("total.txt").strip() == "400", "total.txt 应为 400")
    elif tid == "TO-09":
        ok("，" in read("text.txt"), "text.txt 应含中文逗号")
    elif tid == "TO-10":
        d = json.loads(read("stats.json"))
        ok(d.get("average") == 5.0, "stats.json average 应为 5.0")
    elif tid == "TO-11":
        ok("Alice" in read("high_salary.csv") and "Carol" in read("high_salary.csv"), "high_salary.csv 应含 Alice/Carol")
    elif tid == "TO-12":
        ok("翻訳" in read("translated_ja.txt"), "translated_ja.txt 应含翻译结果")
    elif tid == "TO-13":
        m = read("merged.log")
        ok("app started" in m and "something failed" in m, "merged.log 应合并两个日志")
    elif tid == "TO-14":
        ok("A,2" in read("category_count.csv"), "category_count.csv 应含 A,2")
    elif tid == "TO-15":
        rows = list(csv.DictReader(read("top5.csv").splitlines()))
        ok(len(rows) == 5 and rows[0]["name"] == "p4", "top5.csv 应为 5 行且第一为 p4")
    elif tid == "TO-16":
        ok("O1" in read("pending_orders.txt") and "O2" in read("pending_orders.txt"), "pending_orders.txt 应含 O1/O2")
    elif tid == "TO-17":
        ok(read("cleaned.txt").strip().splitlines() == ["apple", "banana", "cherry"], "cleaned.txt 应去重排序")
    elif tid == "TO-18":
        d = json.loads(read("contacts_by_letter.json"))
        ok("Alice" in d.get("A", []) and "Bob" in d.get("B", []), "contacts_by_letter.json 分组错误")
    elif tid == "TO-19":
        ok("2024-01,300" in read("monthly_sales.csv"), "monthly_sales.csv 应含 2024-01,300")
    elif tid == "TO-20":
        ok("log page 1 line" in read("all_logs.txt") and "log page 3 line" in read("all_logs.txt"), "all_logs.txt 应含三页日志")
    else:
        ok(False, "未知工具任务 " + tid)
    print("PASS:", tid)


if __name__ == "__main__":
    main()
