# -*- coding: utf-8 -*-
"""顺序执行已在日文 Web 控制台创建好的 6 个评测（仅 deepseek-v4-pro）。

不创建新评测、不改模型；只负责触发 /run 与轮询，便于长时间无人值守。
结果：evidence/ui_run_status.json / evidence/UI_RUN_DONE.txt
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
EVALS = [33, 34, 35, 36, 37, 38]
EVIDENCE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "console", "backend", "evidence"))
STATUS = os.path.join(EVIDENCE, "ui_run_status.json")
DONE = os.path.join(EVIDENCE, "UI_RUN_DONE.txt")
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
                    raise RuntimeError("token 刷新超时")
                continue
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001
            if time.time() >= deadline:
                raise RuntimeError(f"请求失败(超2分钟): {method} {url}: {type(e).__name__}")
            log(f"  请求失败重试 {method} {url}: {type(e).__name__}")
            time.sleep(5)


def save_status(current, done, total, detail):
    with open(STATUS, "w", encoding="utf-8") as f:
        json.dump({
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "current": current, "done": done, "total": total,
            "detail": detail,
        }, f, ensure_ascii=False, indent=2)


def run_eval(eid):
    ev = get_json(f"{BASE}/evaluations/{eid}")
    name = ev.get("name")
    status = ev.get("status")
    log(f"=== eval {eid} {name} status={status} ===")
    if status == "completed":
        log("  已完成，跳过")
        return ev
    if status not in ("running", "queued"):
        log("  触发 run...")
        get_json(f"{BASE}/evaluations/{eid}/run", "post")

    last = -1
    deadline = time.time() + 240 * 60
    while time.time() < deadline:
        time.sleep(20)
        try:
            ev = get_json(f"{BASE}/evaluations/{eid}")
        except RuntimeError:
            log("  轮询失败，继续...")
            continue
        st = ev.get("status")
        prog = ev.get("progress")
        if prog is not None and prog != last:
            log(f"  [{st}] progress={prog}%")
            last = prog
            save_status(eid, 0, len(EVALS), {"name": name, "status": st, "progress": prog})
        if st in ("completed", "failed"):
            log(f"  结束: status={st}")
            return ev
    log(f"  !! eval {eid} 超时（后台仍在跑）")
    return ev


def main():
    login()
    results = []
    for i, eid in enumerate(EVALS, 1):
        save_status(eid, i - 1, len(EVALS), {"phase": "start"})
        try:
            ev = run_eval(eid)
            ranking = (ev.get("result") or {}).get("ranking") or []
            results.append({"id": eid, "name": ev.get("name"), "status": ev.get("status"), "ranking": ranking})
        except Exception as e:  # noqa: BLE001
            log(f"  !! eval {eid} 异常: {type(e).__name__}: {e}")
            results.append({"id": eid, "status": "error", "error": str(e)})
        save_status(eid, i, len(EVALS), results)
    log("=== 全部完成 ===")
    for r in results:
        log(f"eval {r['id']}: {r.get('status')}")
    with open(DONE, "w", encoding="utf-8") as f:
        f.write(f"finished={time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        json.dump(results, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
