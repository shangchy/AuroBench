# -*- coding: utf-8 -*-
"""把验证集数据集（id 2~8）更新为日语版任务数据。"""
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "console", "backend", "aurbench.db")
sys.path.insert(0, os.path.join(HERE, "..", "console", "backend"))
from app.data.validation_datasets_ja import VALIDATION_DATASETS_JA  # noqa: E402


def main():
    c = sqlite3.connect(DB)
    for i, vd in enumerate(VALIDATION_DATASETS_JA):
        ds_id = 2 + i
        tasks = json.dumps(vd["tasks"], ensure_ascii=False)
        c.execute(
            "update datasets set name=?, description=?, type=?, tasks=? where id=?",
            (vd["name"], vd["description"], vd["type"], tasks, ds_id),
        )
        print(f"updated dataset {ds_id}: {vd['name']} ({len(vd['tasks'])} tasks)")
    c.commit()
    c.close()


if __name__ == "__main__":
    main()
