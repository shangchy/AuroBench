# -*- coding: utf-8 -*-
"""把 6 轴验证集 + S07 可行性验证集注册（或更新）为 Web 数据集。

按「轴」归并：同一轴的旧数据集若存在，则就地更新（优先保留被评测引用的那条），
并清理同轴下未被引用的重复数据集，避免改名后出现重复项。
"""
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "console", "backend", "aurbench.db")

sys.path.insert(0, os.path.join(HERE, "..", "console", "backend"))
from app.data.validation_datasets import VALIDATION_DATASETS  # noqa: E402

AXIS_KEYS = ["轴1模型", "轴2形态", "轴3世代", "轴4实现", "轴5翻译", "轴6编码", "S07"]


def _axis_key(name: str) -> str:
    for k in AXIS_KEYS:
        if k in (name or ""):
            return k
    return name or ""


def main():
    c = sqlite3.connect(DB)
    now = datetime.now(timezone.utc).isoformat()

    # 收集现有「验证集-*」行，按轴分组
    groups: dict[str, list[tuple[int, str]]] = {}
    for i, n in c.execute("select id, name from datasets"):
        if (n or "").startswith("验证集-"):
            groups.setdefault(_axis_key(n), []).append((i, n))

    for vd in VALIDATION_DATASETS:
        key = _axis_key(vd["name"])
        rows = groups.get(key, [])
        tasks = json.dumps(vd["tasks"], ensure_ascii=False)
        if not rows:
            cur = c.execute(
                "insert into datasets (name, description, type, tasks, questions, created_by, created_at) "
                "values (?,?,?,?,?,?,?)",
                (vd["name"], vd["description"], vd["type"], tasks, "[]", 1, now),
            )
            print(f"已注册 {vd['name']} (id={cur.lastrowid})，{len(vd['tasks'])} 任务")
            continue

        refs = {i: c.execute("select count(*) from evaluations where dataset_id=?", (i,)).fetchone()[0] for i, _ in rows}
        target = max(rows, key=lambda r: refs[r[0]])[0]  # 优先保留被引用的
        # 先删未引用的重复行（避免改名时 UNIQUE 冲突），再更新目标行
        removed = 0
        for i, _n in rows:
            if i != target and refs[i] == 0:
                c.execute("delete from datasets where id=?", (i,))
                removed += 1
        c.execute(
            "update datasets set name=?, description=?, type=?, tasks=? where id=?",
            (vd["name"], vd["description"], vd["type"], tasks, target),
        )
        print(f"已更新 {vd['name']} (id={target})，{len(vd['tasks'])} 任务；清理重复 {removed} 条")

    c.commit()
    c.close()
    print(f"完成：{len(VALIDATION_DATASETS)} 个验证集")


if __name__ == "__main__":
    main()
