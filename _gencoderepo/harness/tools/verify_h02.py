# -*- coding: utf-8 -*-
"""校验 H-02 工具集 ±1 任务产物：python verify_h02.py <task_id>。返回 0 表示通过。"""
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "result")


def read(p):
    fp = os.path.join(DATA, p)
    if not os.path.exists(fp):
        return ""
    with open(fp, encoding="utf-8") as f:
        return f.read().strip()


def ok(cond, msg):
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


def main():
    tid = sys.argv[1] if len(sys.argv) > 1 else ""
    if tid == "H02-01":
        ok(read("calc.txt") == "83810205", "calc.txt 应为 83810205")
    elif tid == "H02-02":
        ok("temp" in read("weather.txt"), "weather.txt 应含 temp")
    elif tid == "H02-03":
        ok(read("orders.txt") == "3", "orders.txt 应为 3")
    elif tid == "H02-04":
        ok("見積" in read("translate.txt"), "translate.txt 应含 見積")
    else:
        ok(False, "未知任务 " + tid)
    print("PASS:", tid)


if __name__ == "__main__":
    main()
