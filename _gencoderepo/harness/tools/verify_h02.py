# -*- coding: utf-8 -*-
"""校验 H-02 工具集 ±1 任务产物：python verify_h02.py <full_task_id>（如 H02-01-with）。
每个任务把结果写入 result/<full_task_id>.txt，with/without 互不干扰。返回 0 表示通过。"""
import os
import sys

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "result")

# base_id -> (期望值, 是否子串匹配)
EXPECT = {
    "H02-01": ("83810205", False),
    "H02-02": ("1111110", False),
    "H02-03": ("125000", False),
    "H02-04": ("temp", True),
    "H02-05": ("temp", True),
    "H02-06": ("3", False),
    "H02-07": ("4", False),
    "H02-08": ("見積", True),
    "H02-09": ("契約", True),
    "H02-10": ("顧客", True),
}


def read_and_clear(name):
    """读取产物后立即删除，避免下次评测读到陈旧产物导致误判。"""
    fp = os.path.join(DATA, name + ".txt")
    if not os.path.exists(fp):
        return ""
    with open(fp, encoding="utf-8") as f:
        content = f.read().strip()
    try:
        os.remove(fp)
    except OSError:
        pass
    return content


def ok(cond, msg):
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


def main():
    full = sys.argv[1] if len(sys.argv) > 1 else ""
    base = full.rsplit("-", 1)[0] if ("-with" in full or "-without" in full) else full
    if base not in EXPECT:
        ok(False, "未知任务 " + full)
    want, is_sub = EXPECT[base]
    got = read_and_clear(full)
    if is_sub:
        ok(want in got, f"{full}.txt 应含 {want}，实际：{got!r}")
    else:
        ok(got == want, f"{full}.txt 应为 {want}，实际：{got!r}")
    print("PASS:", full)


if __name__ == "__main__":
    main()
