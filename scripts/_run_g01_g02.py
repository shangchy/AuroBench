# -*- coding: utf-8 -*-
"""G-01 / G-02 を qwen2.5:7b と qwen2.5:14b で方式確認として実行する。
P-01 の実行が終わってから開始し、ローカル GPU の競合を避ける。
"""
import json
import os
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

import httpx

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.abspath(os.path.join(HERE, "..", "console", "backend"))
EVIDENCE = os.path.join(BACKEND, "evidence")
BASE = "http://127.0.0.1:8000/api/v1"
USER, PASS = "admin", "admin123"
OUT = os.path.join(EVIDENCE, "g01_g02_summary.json")
DONE = os.path.join(EVIDENCE, "G01_G02_DONE.txt")
EVAL_NAME = "G-01/G-02 方式確認-qwen2.5:7b-qwen2.5:14b"
TOKEN = None


def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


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
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            if time.time() >= deadline:
                raise RuntimeError(f"request failed: {method} {url}: {type(e).__name__}: {e}")
            log(f"  retry {method} {url}: {type(e).__name__}")
            time.sleep(5)


def wait_eval(eid, label):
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
            log(f"  {label} eval {eid} [{st}] progress={prog}%")
            last = prog
        if st in ("completed", "failed"):
            return ev
    raise RuntimeError(f"eval {eid} timeout")


def summarize(ev):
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
            "detail": str(r0.get("detail") or it.get("detail") or "")[:1000],
            "answer": str(r0.get("answer") or it.get("answer") or "")[:800],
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
    login()
    # P-01 (eval 51) の完了を待つ
    try:
        ev51 = get_json(f"{BASE}/evaluations/51")
        if ev51.get("status") not in ("completed", "failed"):
            log(f"waiting for P-01 eval 51 (status={ev51.get('status')})...")
            wait_eval(51, "P-01")
    except Exception as e:  # noqa: BLE001
        log(f"P-01 wait skipped/error: {e}")

    # 既存の同名評価があれば再利用せず新規作成（結果の履歴を残す）
    ev = get_json(f"{BASE}/evaluations", "post", json={
        "name": EVAL_NAME, "dataset_id": 4,
        "models": ["qwen2.5:7b", "qwen2.5:14b"],
        "judge_model": "deepseek-v4-pro", "repeats": 1,
    })
    eid = ev["id"]
    log(f"created G-01/G-02 eval id={eid} name={EVAL_NAME}")
    get_json(f"{BASE}/evaluations/{eid}/run", "post")
    ev = wait_eval(eid, "G")
    summary = summarize(ev)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    log("G-01/G-02 finished: " + json.dumps(summary.get("ranking"), ensure_ascii=False))
    for it in summary["items"][:20]:
        log(f"  {it['model']} {it['task_id']} {it['status']} {it['fail_mode']} e2e={it['e2e_ms']}")
    with open(DONE, "w", encoding="utf-8") as f:
        f.write(f"finished={time.strftime('%Y-%m-%d %H:%M:%S')}\neval={eid}\n")
    log("G DONE")


if __name__ == "__main__":
    main()
