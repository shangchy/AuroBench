# -*- coding: utf-8 -*-
"""对日语数据版 21 个失败任务做定向重测（EVAL_REASONING_NUM_PREDICT=32768）。

- 从数据集 2/4/5/6 中取出失败任务，构建一个“再テスト”数据集；
- 创建并执行评测（仅 deepseek-v4-pro，judge_model=deepseek-v4-pro）；
- 输出 evidence/retest_ja_summary.json。
"""
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import httpx

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.abspath(os.path.join(HERE, "..", "console", "backend"))
DB = os.path.join(BACKEND, "aurbench.db")
EVIDENCE = os.path.join(BACKEND, "evidence")
BASE = "http://127.0.0.1:8000/api/v1"
USER, PASS = "admin", "admin123"
MODEL = "deepseek-v4-pro"
TAG = "再テスト-失敗タスク(日本語データ)"
OUT = os.path.join(EVIDENCE, "retest_ja_summary.json")
DONE = os.path.join(EVIDENCE, "RETEST_JA_DONE.txt")

FAILED = {
    2: ["M-05-1", "M-05-2", "M-06-09", "M-06-16"],
    4: ["G-02-3"],
    5: ["H02-04-without"],
    6: [
        "T-01-16",
        "T-02-01", "T-02-02", "T-02-04", "T-02-05", "T-02-07", "T-02-08", "T-02-09", "T-02-10",
        "T-03-01", "T-03-02", "T-03-03", "T-03-05", "T-03-07", "T-03-09",
    ],
}
TOKEN = None


def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def build_dataset():
    c = sqlite3.connect(DB)
    tasks = []
    for ds_id, ids in FAILED.items():
        raw = c.execute("select tasks from datasets where id=?", (ds_id,)).fetchone()
        if not raw:
            continue
        by_id = {t["id"]: t for t in json.loads(raw[0] or "[]")}
        for tid in ids:
            if tid in by_id:
                t = dict(by_id[tid])
                t["_src_dataset_id"] = ds_id
                tasks.append(t)
            else:
                log(f"WARN task not found: ds={ds_id} {tid}")
    tasks_json = json.dumps(tasks, ensure_ascii=False)
    row = c.execute("select id from datasets where name=?", (TAG,)).fetchone()
    if row:
        ds_id = row[0]
        c.execute("update datasets set description=?, type='task', tasks=? where id=?",
                  ("初回失敗タスクの再テスト（EVAL_REASONING_NUM_PREDICT=32768）", tasks_json, ds_id))
    else:
        cur = c.execute(
            "insert into datasets (name, description, type, tasks, questions, created_by, created_at) values (?,?,?,?,?,?,?)",
            (TAG, "初回失敗タスクの再テスト（EVAL_REASONING_NUM_PREDICT=32768）", "task", tasks_json, "[]", 1,
             datetime.now(timezone.utc).isoformat()),
        )
        ds_id = cur.lastrowid
    c.commit()
    c.close()
    log(f"retest dataset id={ds_id}, tasks={len(tasks)}")
    return ds_id


def login():
    global TOKEN
    r = httpx.post(f"{BASE}/auth/login", json={"username": USER, "password": PASS}, timeout=30)
    r.raise_for_status()
    TOKEN = r.json()["access_token"]


def get_json(url, method="get", **kw):
    global TOKEN
    deadline = time.time() + 120
    while True:
        try:
            r = getattr(httpx, method)(url, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=30, **kw)
            if r.status_code == 401:
                login()
                if time.time() >= deadline:
                    raise RuntimeError("token timeout")
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            if time.time() >= deadline:
                raise RuntimeError(f"request failed: {method} {url}: {type(e).__name__}")
            log(f"  retry {method} {url}: {type(e).__name__}")
            time.sleep(5)


def main():
    ds_id = build_dataset()
    login()
    ev = get_json(f"{BASE}/evaluations", "post", json={
        "name": "失敗タスク再テスト-dsv4pro-日本語データ",
        "dataset_id": ds_id, "models": [MODEL],
        "judge_model": MODEL, "repeats": 1,
    })
    eid = ev["id"]
    log(f"created eval id={eid}")
    get_json(f"{BASE}/evaluations/{eid}/run", "post")
    last = -1
    deadline = time.time() + 180 * 60
    while time.time() < deadline:
        time.sleep(20)
        try:
            ev = get_json(f"{BASE}/evaluations/{eid}")
        except RuntimeError:
            continue
        st = ev.get("status")
        prog = ev.get("progress")
        if prog is not None and prog != last:
            log(f"  [{st}] progress={prog}%")
            last = prog
        if st in ("completed", "failed"):
            result = ev.get("result") or {}
            summary = {
                "evaluation_id": eid, "dataset_id": ds_id, "status": st, "name": ev.get("name"),
                "ranking": result.get("ranking"),
                "items": [
                    {
                        "model": it.get("model"), "task_id": it.get("task_id"),
                        "status": it.get("status"), "fail_mode": it.get("fail_mode"),
                        "tokens_in": it.get("tokens_in"), "tokens_out": it.get("tokens_out"),
                        "e2e_ms": it.get("e2e_ms"),
                        "detail": ((it.get("runs") or [{}])[0].get("detail") or "")[:400],
                        "answer": ((it.get("runs") or [{}])[0].get("answer") or it.get("answer") or "")[:600],
                        "needs_human_review": it.get("needs_human_review"),
                    }
                    for it in result.get("items", [])
                ],
            }
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
            log(f"done: status={st} items={len(summary['items'])}")
            for it in summary["items"]:
                log(f"  {it['task_id']:12} {it['status']:8} {str(it.get('fail_mode')):22} tokens_out={it.get('tokens_out')}")
            with open(DONE, "w", encoding="utf-8") as f:
                f.write(f"finished={time.strftime('%Y-%m-%d %H:%M:%S')}\neval={eid}\n")
            return
    log("!! timeout")


if __name__ == "__main__":
    main()
