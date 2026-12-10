# -*- coding: utf-8 -*-
"""把 6 轴验证集 + S07 可行性验证集注册（或更新）为 Web 数据集（按名称 upsert）。"""
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "console", "backend", "aurbench.db")

sys.path.insert(0, os.path.join(HERE, "..", "console", "backend"))
from app.data.validation_datasets import VALIDATION_DATASETS  # noqa: E402


def main():
    c = sqlite3.connect(DB)
    now = datetime.now(timezone.utc).isoformat()
    for vd in VALIDATION_DATASETS:
        name = vd["name"]
        tasks = json.dumps(vd["tasks"], ensure_ascii=False)
        existing = c.execute("select id from datasets where name=?", (name,)).fetchone()
        if existing:
            c.execute(
                "update datasets set tasks=?, description=?, type=? where id=?",
                (tasks, vd["description"], vd["type"], existing[0]),
            )
            print(f"已更新数据集 {name} (id={existing[0]})，{len(vd['tasks'])} 任务")
        else:
            cur = c.execute(
                "insert into datasets (name, description, type, tasks, questions, created_by, created_at) values (?,?,?,?,?,?,?)",
                (name, vd["description"], vd["type"], tasks, "[]", 1, now),
            )
            print(f"已注册数据集 {name} (id={cur.lastrowid})，{len(vd['tasks'])} 任务")
    c.commit()
    c.close()
    print(f"完成：{len(VALIDATION_DATASETS)} 个验证集")


if __name__ == "__main__":
    main()
