# -*- coding: utf-8 -*-
"""全量重跑（修复版 harness）：7 轴 × 3 模型。

与 _run_all_3models.py 的差异：
- 使用全新运行标签「3模型-修复版」，不会复用旧的（有 bug 的）评测；
- 仅复用同名「3模型-修复版」且已完成的评测（断点续跑）；
- 每轴最长等待 240 分钟（推理模型 + 更大 token 预算更慢）；
- token 过期自动重登；轮询请求失败总时长 ≤ 2 分钟；
- 每轴完成即落盘 summary + status。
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

BASE = "http://127.0.0.1:8000/api/v1"
USER, PASS = "admin", "admin123"
MODELS = ["deepseek-r1:14b", "qwen2.5:14b", "deepseek-v4-pro"]
REPEATS = 1
TAG = "3模型-全自动判定"

DATASETS = [
    (2, "轴1模型"),
    (3, "轴2形态"),
    (4, "轴3世代"),
    (5, "轴4实现"),
    (6, "轴5翻译"),
    (7, "轴6编码"),
    (8, "S07可行性"),
]

EVIDENCE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "console", "backend", "evidence"))
OUT = os.path.join(EVIDENCE, "run_all_3models_auto_summary.json")
STATUS = os.path.join(EVIDENCE, "run_all_3models_auto_status.json")
TOKEN = None


def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def login():
    global TOKEN
    r = httpx.post(f"{BASE}/auth/login", json={"username": USER, "password": PASS}, timeout=30)
    r.raise_for_status()
    TOKEN = r.json()["access_token"]
    log("login ok (token refreshed)")


def get_json(url, method="get", **kw):
    global TOKEN
    deadline = time.time() + 120  # 轮询请求失败总时长上限 2 分钟
    while True:
        try:
            r = getattr(httpx, method)(url, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=30, **kw)
            if r.status_code == 401:
                log("    token 过期，重新登录...")
                login()
                if time.time() >= deadline:
                    raise RuntimeError("token 刷新超时")
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            if time.time() >= deadline:
                raise RuntimeError(f"请求失败(超2分钟): {method} {url}: {type(e).__name__}")
            log(f"    请求失败重试 {method} {url}: {type(e).__name__}")
            time.sleep(5)


def eval_name(axis):
    return f"{axis}对比-{TAG}"


def find_completed_eval(dataset_id, axis):
    """仅查找本次运行的已完成评测（同名标签），用于断点续跑。"""
    try:
        evs = get_json(f"{BASE}/evaluations")
    except RuntimeError:
        return None
    want = eval_name(axis)
    for ev in evs:
        if (ev.get("dataset_id") == dataset_id and ev.get("status") == "completed"
                and (ev.get("name") or "") == want):
            return ev
    return None


def save_summary(summary):
    os.makedirs(EVIDENCE, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)


def save_status(current, done, total):
    os.makedirs(EVIDENCE, exist_ok=True)
    with open(STATUS, "w", encoding="utf-8") as f:
        json.dump({
            "tag": TAG, "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "current": current, "done": done, "total": total,
        }, f, ensure_ascii=False, indent=2)


def collect(ev, axis, dataset_id, summary):
    result = ev.get("result") or {}
    ranking = result.get("ranking") or []
    log(f"  完成: status={ev.get('status')} (id={ev.get('id')})")
    for item in ranking:
        log(f"    {item.get('model')}: 成功率 {item.get('success_rate')} ({item.get('success_count')}/{item.get('total')}) 判定 {item.get('judgment', {}).get('conclusion')}")
    summary.append({
        "axis": axis, "dataset_id": dataset_id, "evaluation_id": ev.get("id"),
        "name": ev.get("name"), "status": ev.get("status"), "ranking": ranking,
        "evidence_dir": result.get("evidence_dir"),
        "fail_modes": result.get("fail_modes"), "stratified": result.get("stratified"),
        "needs_human_review_tasks": result.get("needs_human_review_tasks"),
    })
    return summary


def run_axis(dataset_id, axis, summary):
    existing = find_completed_eval(dataset_id, axis)
    if existing:
        log(f"\n=== {axis} (dataset_id={dataset_id}) —— 复用本次已完成评测 id={existing['id']} ===")
        return collect(existing, axis, dataset_id, summary)

    log(f"\n=== {axis} (dataset_id={dataset_id}) ===")
    ev = get_json(f"{BASE}/evaluations", "post", json={
        "name": eval_name(axis), "dataset_id": dataset_id,
        "models": MODELS, "repeats": REPEATS,
    })
    eid = ev["id"]
    log(f"  创建评测 id={eid} name={eval_name(axis)}")
    get_json(f"{BASE}/evaluations/{eid}/run", "post")
    log("  已触发，开始轮询...")

    last_prog = -1
    deadline = time.time() + 240 * 60  # 每轴最多 240 分钟
    while time.time() < deadline:
        time.sleep(20)
        try:
            ev = get_json(f"{BASE}/evaluations/{eid}")
        except RuntimeError:
            log("    轮询请求失败，稍后重试...")
            continue
        st = ev.get("status")
        prog = ev.get("progress")
        if st in ("completed", "failed"):
            return collect(ev, axis, dataset_id, summary)
        if prog is not None and prog != last_prog:
            log(f"    [{st}] progress={prog}%")
            last_prog = prog
    log(f"  !! 超时：{axis}（评测 id={eid} 仍在后台运行，未收集结果）")
    summary.append({
        "axis": axis, "dataset_id": dataset_id, "evaluation_id": eid,
        "name": eval_name(axis), "status": "timeout", "ranking": [],
    })
    return summary


def main():
    login()
    summary = []
    save_status("starting", 0, len(DATASETS))
    for i, (dataset_id, axis) in enumerate(DATASETS, 1):
        save_status(axis, i - 1, len(DATASETS))
        try:
            summary = run_axis(dataset_id, axis, summary)
        except Exception as e:  # noqa: BLE001
            log(f"  !! {axis} 异常: {type(e).__name__}: {e}")
            summary.append({"axis": axis, "dataset_id": dataset_id, "evaluation_id": None,
                            "name": eval_name(axis), "status": "error", "ranking": [], "error": str(e)})
        save_summary(summary)
        save_status(axis, i, len(DATASETS))

    log("\n=== 全部完成 ===")
    for s in summary:
        log(f"{s['axis']}: {s['status']} (eval={s.get('evaluation_id')})")


if __name__ == "__main__":
    main()
