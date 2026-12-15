# -*- coding: utf-8 -*-
"""P-01 方式確認（SaaS deepseek-v4-pro vs ローカル deepseek-r1:14b）と
P-02 ローカルスループット（deepseek-r1:14b）を順番に実行する。
P-02 のレイテンシ測定に影響しないよう、P-02 → P-01 の順で直列実行する。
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
OUT = os.path.join(EVIDENCE, "p01_p02_summary.json")
DONE = os.path.join(EVIDENCE, "P01_P02_DONE.txt")
P01_DS_NAME = "P-01方式確認（SaaS vs ローカル）"
P02_DS_NAME = "P-02 ローカルスループットと並列性"
TOKEN = None


def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def _upsert_dataset(name, description, tasks):
    c = sqlite3.connect(DB)
    tasks_json = json.dumps(tasks, ensure_ascii=False)
    row = c.execute("select id from datasets where name=?", (name,)).fetchone()
    if row:
        ds_id = row[0]
        c.execute("update datasets set description=?, type='task', tasks=?, questions='[]' where id=?",
                  (description, tasks_json, ds_id))
    else:
        cur = c.execute(
            "insert into datasets (name, description, type, tasks, questions, created_by, created_at) "
            "values (?,?,?,?,?,?,?)",
            (name, description, "task", tasks_json, "[]", 1, datetime.now(timezone.utc).isoformat()),
        )
        ds_id = cur.lastrowid
    c.commit()
    c.close()
    log(f"dataset upserted: id={ds_id} name={name} tasks={len(tasks)}")
    return ds_id


def prepare_datasets():
    c = sqlite3.connect(DB)
    raw = c.execute("select tasks from datasets where id=3").fetchone()
    c.close()
    tasks3 = json.loads((raw[0] if raw else "[]") or "[]")
    p01_tasks = [dict(t) for t in tasks3 if t.get("id") != "P-03"]
    p03_task = next((t for t in tasks3 if t.get("id") == "P-03"), None)
    if not p03_task:
        raise RuntimeError("P-03 concurrency task not found in dataset 3")
    p02_task = dict(p03_task)
    p02_task["id"] = "P-02"
    p01_ds = _upsert_dataset(
        P01_DS_NAME,
        "P-01 方式確認用（同モデル・同量子化条件なし。SaaS deepseek-v4-pro とローカル deepseek-r1:14b で比較手順の実行可能性を確認）",
        p01_tasks,
    )
    p02_ds = _upsert_dataset(
        P02_DS_NAME,
        "P-02 ローカルスループットと並列性（deepseek-r1:14b、並列度1/2/4・各10回、p95/エラー率しきい値判定）",
        [p02_task],
    )
    return p01_ds, p02_ds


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
                raise RuntimeError(f"request failed: {method} {url}: {type(e).__name__}: {e}")
            log(f"  retry {method} {url}: {type(e).__name__}")
            time.sleep(5)


def run_eval(name, dataset_id, models):
    ev = get_json(f"{BASE}/evaluations", "post", json={
        "name": name, "dataset_id": dataset_id, "models": models,
        "judge_model": "deepseek-v4-pro", "repeats": 1,
    })
    eid = ev["id"]
    log(f"created eval id={eid} name={name}")
    get_json(f"{BASE}/evaluations/{eid}/run", "post")
    last = -1
    deadline = time.time() + 180 * 60
    while time.time() < deadline:
        time.sleep(15)
        try:
            ev = get_json(f"{BASE}/evaluations/{eid}")
        except RuntimeError:
            continue
        st = ev.get("status")
        prog = ev.get("progress")
        if prog is not None and prog != last:
            log(f"  eval {eid} [{st}] progress={prog}%")
            last = prog
        if st in ("completed", "failed"):
            log(f"eval {eid} {st}")
            return ev
    raise RuntimeError(f"eval {eid} timeout")


def summarize_eval(ev):
    res = ev.get("result") or {}
    items = []
    for it in res.get("items", []):
        runs = it.get("runs") or []
        r0 = runs[0] if runs else {}
        items.append({
            "model": it.get("model"),
            "task_id": it.get("task_id"),
            "status": it.get("status"),
            "fail_mode": it.get("fail_mode"),
            "e2e_ms": it.get("e2e_ms"),
            "tokens_in": it.get("tokens_in"),
            "tokens_out": it.get("tokens_out"),
            "detail": str(r0.get("detail") or it.get("detail") or "")[:2000],
            "answer": str(r0.get("answer") or it.get("answer") or "")[:1000],
            "context": r0.get("context") or it.get("context"),
            "needs_human_review": it.get("needs_human_review"),
        })
    return {
        "evaluation_id": ev.get("id"),
        "name": ev.get("name"),
        "dataset_id": ev.get("dataset_id"),
        "status": ev.get("status"),
        "models": ev.get("models"),
        "judge_model": ev.get("judge_model"),
        "repeats": ev.get("repeats"),
        "ranking": res.get("ranking"),
        "fail_modes": res.get("fail_modes"),
        "needs_human_review_tasks": res.get("needs_human_review_tasks"),
        "data_quality": res.get("data_quality"),
        "items": items,
    }


def main():
    p01_ds, p02_ds = prepare_datasets()
    login()
    summary = {"p01_dataset_id": p01_ds, "p02_dataset_id": p02_ds}

    # 先に P-02 を単独実行（ローカル GPU を独占させる）
    ev2 = run_eval("P-02 ローカルスループット-deepseek-r1:14b", p02_ds, ["deepseek-r1:14b"])
    summary["p02"] = summarize_eval(ev2)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    log("P-02 finished: " + json.dumps(summary["p02"].get("ranking"), ensure_ascii=False))
    for it in summary["p02"]["items"]:
        log(f"  P-02 {it['model']} {it['task_id']} {it['status']} detail={it['detail'][:300]}")

    # 次に P-01 方式確認（SaaS vs ローカル）
    ev1 = run_eval("P-01方式確認-SaaS vs ローカル-dsv4pro-deepseek-r1:14b", p01_ds, ["deepseek-v4-pro", "deepseek-r1:14b"])
    summary["p01"] = summarize_eval(ev1)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    log("P-01 finished: " + json.dumps(summary["p01"].get("ranking"), ensure_ascii=False))
    for it in summary["p01"]["items"][:10]:
        log(f"  P-01 {it['model']} {it['task_id']} {it['status']} {it['fail_mode']} e2e={it['e2e_ms']}")

    with open(DONE, "w", encoding="utf-8") as f:
        f.write(f"finished={time.strftime('%Y-%m-%d %H:%M:%S')}\np01_eval={ev1.get('id')}\np02_eval={ev2.get('id')}\n")
    log("ALL DONE")


if __name__ == "__main__":
    main()
