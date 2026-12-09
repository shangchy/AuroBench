# -*- coding: utf-8 -*-
"""把 140 任务语料注册为 Web 数据集（按类别拆 5 个数据集）。"""
import json
import os
import sqlite3
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "console", "backend", "aurbench.db")
CORPUS = os.path.join(HERE, "..", "console", "backend", "app", "data", "task_corpus_140.json")

NAMES = {
    "retrieval": ("验证集-语料检索(R01~R20)", "信息检索：Smartrans 内部文档 + 20 问，需给出处。"),
    "extraction": ("验证集-语料抽取(X01~X30)", "文档字段抽取：合同/发票/报价单 30 字段。"),
    "code": ("验证集-语料代码(C01~C20)", "代码生成与修改：20 个有 bug 的函数 + pytest bench。"),
    "tool": ("验证集-语料工具(TO01~TO20)", "多段工具串联：20 个多步文件/API 操作 + 产物校验。"),
    "translation": ("验证集-语料翻译(TR01~TR50)", "翻译实务：日中翻译 50 句 + 术语一致性。"),
}


def main():
    corpus = json.load(open(CORPUS, encoding="utf-8"))
    grouped = {}
    for t in corpus["tasks"]:
        grouped.setdefault(t["type"], []).append(t)

    c = sqlite3.connect(DB)
    now = datetime.now(timezone.utc).isoformat()
    inserted = 0
    for typ, tasks in grouped.items():
        name, desc = NAMES[typ]
        # 已存在则跳过（避免重复）
        existing = c.execute("select id from datasets where name=?", (name,)).fetchone()
        if existing:
            c.execute(
                "update datasets set tasks=?, description=?, created_at=? where id=?",
                (json.dumps(tasks, ensure_ascii=False), desc, now, existing[0]),
            )
            print(f"已更新数据集 {name} (id={existing[0]})，{len(tasks)} 任务")
        else:
            cur = c.execute(
                "insert into datasets (name, description, type, tasks, questions, created_by, created_at) values (?,?,?,?,?,?,?)",
                (name, desc, "task", json.dumps(tasks, ensure_ascii=False), "[]", 1, now),
            )
            print(f"已注册数据集 {name} (id={cur.lastrowid})，{len(tasks)} 任务")
        inserted += 1
    c.commit()
    c.close()
    print(f"完成：{inserted} 个数据集")


if __name__ == "__main__":
    main()
