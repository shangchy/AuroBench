# -*- coding: utf-8 -*-
"""运行日语版数据集（6 条轴，仅 deepseek-v4-pro）。"""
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

BASE = "http://127.0.0.1:8000/api/v1"
USER, PASS = "admin", "admin123"
MODEL = "deepseek-v4-pro"
REPEATS = 1
TAG = "日本語データ-v2"
JUDGE_MODEL = "deepseek-v4-pro"
DATASETS = [
    (2, "軸1 モデル"),
    (4, "軸3 世代"),
    (5, "軸4 実装"),
    (6, "軸5 翻訳"),
    (7, "軸6 コーディング"),
    (8, "S07 実現可能性"),
]
EVIDENCE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "console", "backend", "evidence"))
OUT = os.path.join(EVIDENCE, "run_all_ja_v2_dsv4pro_summary.json")
STATUS = os.path.join(EVIDENCE, "ja_v2_run_status.json")
DONE = os.path.join(EVIDENCE, "JA_V2_RUN_DONE.txt")
TOKEN = None


def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def login():
    global TOKEN
    r = httpx.post(f"{BASE}/auth/login", json={"username": USER, "password": PASS}, timeout=30)
    r.raise_for_status()
    TOKEN = r.json()["access_token"]
    log("login ok")


def get_json(url, method="get", **kw):
    global TOKEN
    deadline = time.time() + 120
    while True:
        try:
            r = getattr(httpx, method)(url, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=30, **kw)
            if r.status_code == 401:
                log("token 过期，重新登录...")
                login()
                if time.time() >= deadline:
                    raise RuntimeError("token refresh timeout")
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            if time.time() >= deadline:
                raise RuntimeError(f"request failed(>2min): {method} {url}: {type(e).__name__}")
            log(f"  retry {method} {url}: {type(e).__name__}")
            time.sleep(5)


def save(summary, current, done):
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(STATUS, "w", encoding="utf-8") as f:
        json.dump({"updated_at": time.strftime("%Y-%m-%d %H:%M:%S"), "current": current,
                   "done": done, "total": len(DATASETS)}, f, ensure_ascii=False, indent=2)


def run_axis(ds_id, axis, summary):
    name = f"{axis}-dsv4pro-{TAG}"
    log(f"=== {axis} (dataset_id={ds_id}) ===")
    ev = get_json(f"{BASE}/evaluations", "post", json={
        "name": name, "dataset_id": ds_id, "models": [MODEL],
        "judge_model": JUDGE_MODEL, "repeats": REPEATS,
    })
    eid = ev["id"]
    log(f"  created eval id={eid} name={name}")
    get_json(f"{BASE}/evaluations/{eid}/run", "post")
    last = -1
    deadline = time.time() + 240 * 60
    while time.time() < deadline:
        time.sleep(20)
        try:
            ev = get_json(f"{BASE}/evaluations/{eid}")
        except RuntimeError:
            log("  poll failed, continue...")
            continue
        st = ev.get("status")
        prog = ev.get("progress")
        if prog is not None and prog != last:
            log(f"  [{st}] progress={prog}%")
            last = prog
            save(summary, eid, len(summary))
        if st in ("completed", "failed"):
            result = ev.get("result") or {}
            for x in result.get("ranking") or []:
                log(f"    {x.get('model')}: {x.get('success_count')}/{x.get('total')} = {(x.get('success_rate') or 0)*100:.1f}% {x.get('judgment',{}).get('conclusion')}")
            summary.append({
                "axis": axis, "dataset_id": ds_id, "evaluation_id": eid, "name": name,
                "status": st, "ranking": result.get("ranking") or [],
                "fail_modes": result.get("fail_modes"),
                "stratified": result.get("stratified"),
                "needs_human_review_tasks": result.get("needs_human_review_tasks"),
            })
            save(summary, eid, len(summary))
            return summary
    log(f"  !! timeout {axis} (eval={eid})")
    summary.append({"axis": axis, "dataset_id": ds_id, "evaluation_id": eid, "name": name,
                    "status": "timeout", "ranking": []})
    save(summary, eid, len(summary))
    return summary


def main():
    login()
    summary = []
    for i, (ds_id, axis) in enumerate(DATASETS, 1):
        save(summary, ds_id, i - 1)
        summary = run_axis(ds_id, axis, summary)
    with open(DONE, "w", encoding="utf-8") as f:
        f.write(f"finished={time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        json.dump(summary, f, ensure_ascii=False, indent=2)
    log("=== all done ===")


if __name__ == "__main__":
    main()
