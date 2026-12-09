# -*- coding: utf-8 -*-
"""从 DB 提取评测结果(_results.json)与验证集(_valdata.json)，供 gen_excel_ja.py 使用。"""
import json
import os
import sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "..", "console", "backend", "aurbench.db")


def main() -> None:
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row

    results = {}
    for row in c.execute("select name, result from evaluations"):
        if not row["result"]:
            continue
        d = json.loads(row["result"])
        results[row["name"]] = d

    valdata = {}
    for row in c.execute("select name, tasks, questions from datasets"):
        src = row["tasks"] or row["questions"]
        if not src:
            continue
        try:
            items = json.loads(src)
        except json.JSONDecodeError:
            continue
        valdata[row["name"]] = {"tasks": items}

    c.close()

    with open(os.path.join(BASE, "_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    with open(os.path.join(BASE, "_valdata.json"), "w", encoding="utf-8") as f:
        json.dump(valdata, f, ensure_ascii=False, indent=2)

    print("results:", list(results.keys()))
    print("valdata:", [(k, len(v["tasks"])) for k, v in valdata.items()])


if __name__ == "__main__":
    main()
