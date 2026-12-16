# -*- coding: utf-8 -*-
"""全テストケースを 1 ラウンド分（反復 3 回のうち第 N 回）実行する。

- 1 ラウンド = P-02, P-01, G-01/G-02, 軸1, 軸4, 軸5, 軸6, S07 を直列実行
- 各評価は repeats=1。3 ラウンドを別々に実行し、ラウンド間は
  _gencoderepo の作業ツリーを git で初期化して干渉を防ぐ。
- 他の評価が running の間は開始しない。
- 結果は console/backend/evidence/round_{N}_summary.json に保存。
"""
import json
import os
import subprocess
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
REPO = os.path.abspath(os.path.join(HERE, ".."))
BACKEND = os.path.join(REPO, "console", "backend")
DB = os.path.join(BACKEND, "aurbench.db")
EVIDENCE = os.path.join(BACKEND, "evidence")
BASE = "http://127.0.0.1:8000/api/v1"
USER, PASS = "admin", "admin123"
JUDGE = "deepseek-v4-pro"
TOKEN = None
ROUND = int(sys.argv[1]) if len(sys.argv) > 1 else 1
ROUND_TAG = os.environ.get("ROUND_TAG") or ""
ROUND_PREFIX = os.environ.get("ROUND_PREFIX") or f"第{ROUND}回"
_FILE_SUFFIX = f"_{ROUND_TAG}" if ROUND_TAG else ""
OUT = os.path.join(EVIDENCE, f"round_{ROUND}{_FILE_SUFFIX}_summary.json")
DONE = os.path.join(EVIDENCE, f"ROUND_{ROUND}{_FILE_SUFFIX.upper()}_DONE.txt")


def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}][R{ROUND}] {msg}", flush=True)


def login():
    global TOKEN
    r = httpx.post(f"{BASE}/auth/login", json={"username": USER, "password": PASS}, timeout=30)
    r.raise_for_status()
    TOKEN = r.json()["access_token"]


def request_json(url, method="get", **kw):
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


def wait_no_running_evals():
    deadline = time.time() + 6 * 3600
    while time.time() < deadline:
        try:
            evs = request_json(f"{BASE}/evaluations")
        except Exception as e:  # noqa: BLE001
            log(f"  waiting API: {e}")
            time.sleep(15)
            continue
        running = [e for e in evs if e.get("status") == "running"]
        if not running:
            return
        ids = [e.get("id") for e in running]
        log(f"  waiting other running evaluations: {ids}")
        time.sleep(15)
    raise RuntimeError("timed out waiting for running evaluations")


def verify_web_console_reset():
    """Web コンソールの「テスト前リセット」で作成されたリセット記録を確認する。"""
    log_path = os.path.join(EVIDENCE, "env_reset_log.jsonl")
    if not os.path.exists(log_path):
        raise RuntimeError("Web コンソールの「テスト前リセット」が未実行です（env_reset_log.jsonl なし）")
    lines = [l for l in open(log_path, encoding="utf-8").read().splitlines() if l.strip()]
    if not lines:
        raise RuntimeError("Web コンソールのリセット記録が空です")
    rec = json.loads(lines[-1])
    if not rec.get("ok") or rec.get("executed_via") != "web_console":
        raise RuntimeError("最新のリセット記録が Web コンソール実行ではありません")
    reset_at = datetime.fromisoformat(rec["reset_at"])
    now = datetime.now(timezone.utc)
    age = (now - reset_at).total_seconds()
    if age > 6 * 3600 or age < -60:
        raise RuntimeError(f"リセット記録が古すぎます/未来です: age={age:.0f}s")
    if rec.get("remaining_changes"):
        raise RuntimeError(f"リセット後も残留変更があります: {rec.get('remaining_changes')}")
    log(f"Web コンソール reset verified: at={rec['reset_at']} removed={len(rec.get('removed_files') or [])} unloaded={rec.get('unloaded_models')}")
    return rec


def summarize_eval(ev):
    res = ev.get("result") or {}
    items = []
    for it in res.get("items", []):
        runs = it.get("runs") or []
        items.append({
            "model": it.get("model"),
            "task_id": it.get("task_id"),
            "status": it.get("status"),
            "fail_mode": it.get("fail_mode"),
            "e2e_ms": it.get("e2e_ms"),
            "tokens_in": it.get("tokens_in"),
            "tokens_out": it.get("tokens_out"),
            "needs_human_review": it.get("needs_human_review"),
            "runs": runs,
            "detail": it.get("detail"),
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


def run_eval(key, name, dataset_id, models):
    try:
        existing = request_json(f"{BASE}/evaluations")
        # exact name match: don't reuse previous rounds; if same round resumed, reuse completed eval
        found = [e for e in existing if e.get("name") == name and e.get("dataset_id") == dataset_id and e.get("status") in ("completed", "running")]
        if found:
            ev = max(found, key=lambda e: e.get("id") or 0)
            eid = ev["id"]
            log(f"resume existing eval {eid} ({ev.get('status')}) for {key}")
            if ev.get("status") == "completed":
                return get_eval(eid)
            # running -> wait
            return wait_eval(eid, key)
    except Exception as e:  # noqa: BLE001
        log(f"  existing lookup failed: {e}")
    ev = request_json(f"{BASE}/evaluations", "post", json={
        "name": name, "dataset_id": dataset_id, "models": models,
        "judge_model": JUDGE, "repeats": 1,
    })
    eid = ev["id"]
    log(f"created eval id={eid} key={key} name={name} dataset={dataset_id} models={models}")
    request_json(f"{BASE}/evaluations/{eid}/run", "post")
    return wait_eval(eid, key)


def get_eval(eid):
    ev = request_json(f"{BASE}/evaluations/{eid}")
    return ev


def wait_eval(eid, key):
    start = time.time()
    last = -1
    deadline = time.time() + 6 * 3600
    while time.time() < deadline:
        time.sleep(20)
        try:
            ev = get_eval(eid)
        except Exception:
            continue
        st = ev.get("status")
        prog = ev.get("progress")
        if prog is not None and prog != last:
            log(f"  {key} eval {eid} [{st}] progress={prog}% elapsed={int((time.time()-start)/60)}m")
            last = prog
        if st in ("completed", "failed"):
            log(f"  {key} eval {eid} {st} elapsed={int((time.time()-start)/60)}m")
            return ev
    raise RuntimeError(f"eval {eid} timeout")


def main():
    login()
    wait_no_running_evals()
    reset_rec = verify_web_console_reset()
    log(f"===== ROUND {ROUND} START =====")
    summary = {
        "round": ROUND,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "web_console_reset": reset_rec,
        "evals": {},
    }
    plan = [
        ("p02", f"{ROUND_PREFIX}-P-02 ローカルスループット-deepseek-r1:14b", 11, ["deepseek-r1:14b"]),
        ("p01", f"{ROUND_PREFIX}-P-01方式確認-SaaS vs ローカル-dsv4pro-deepseek-r1:14b", 10, ["deepseek-v4-pro", "deepseek-r1:14b"]),
        ("g", f"{ROUND_PREFIX}-G-01/G-02 方式確認-qwen2.5:7b-qwen2.5:14b", 4, ["qwen2.5:7b", "qwen2.5:14b"]),
        ("axis1", f"{ROUND_PREFIX}-軸1 モデル-dsv4pro-日本語データ", 2, ["deepseek-v4-pro"]),
        ("axis4", f"{ROUND_PREFIX}-軸4 実装-dsv4pro-日本語データ", 5, ["deepseek-v4-pro"]),
        ("axis5", f"{ROUND_PREFIX}-軸5 翻訳-dsv4pro-日本語データ", 6, ["deepseek-v4-pro"]),
        ("axis6", f"{ROUND_PREFIX}-軸6 コーディング-dsv4pro-日本語データ", 7, ["deepseek-v4-pro"]),
        ("s07", f"{ROUND_PREFIX}-S07 実現可能性-dsv4pro-日本語データ", 8, ["deepseek-v4-pro"]),
    ]
    for key, name, ds_id, models in plan:
        ev = run_eval(key, name, ds_id, models)
        summary["evals"][key] = summarize_eval(ev)
        summary["updated_at"] = datetime.now(timezone.utc).isoformat()
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        log(f"saved {key} eval={ev.get('id')} status={ev.get('status')} ranking={ev.get('result', {}).get('ranking') if ev.get('result') else None}")
    summary["finished_at"] = datetime.now(timezone.utc).isoformat()
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    with open(DONE, "w", encoding="utf-8") as f:
        f.write(f"round={ROUND}\nfinished={time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    log(f"===== ROUND {ROUND} DONE =====")


if __name__ == "__main__":
    main()
