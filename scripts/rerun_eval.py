# -*- coding: utf-8 -*-
"""重新跑 6 轴评测（repeats=1）通过后端 API。"""
import time

import httpx

BASE = "http://localhost:8000/api/v1"
USER = "admin"
PASS = "admin123"

EVALS = {
    1: "轴1模型对比",
    2: "轴2形态对比",
    3: "轴3世代对比",
    4: "轴4实现对比",
    5: "轴5翻译对比",
    6: "轴6编码对比",
}


def login() -> str:
    r = httpx.post(f"{BASE}/auth/login", json={"username": USER, "password": PASS}, timeout=30)
    r.raise_for_status()
    return r.json()["access_token"]


def trigger(headers, eid) -> bool:
    for _ in range(5):
        try:
            r = httpx.post(f"{BASE}/evaluations/{eid}/run", headers=headers, timeout=30)
            return r.status_code == 200
        except Exception as e:  # noqa: BLE001
            print("  触发重试:", e, flush=True)
            time.sleep(3)
    return False


def poll(headers, eid):
    while True:
        time.sleep(5)
        for _ in range(5):
            try:
                r = httpx.get(f"{BASE}/evaluations/{eid}", headers=headers, timeout=30)
                r.raise_for_status()
                ev = r.json()
                return ev.get("status"), ev.get("progress")
            except Exception as e:  # noqa: BLE001
                print("  轮询重试:", type(e).__name__, flush=True)
                time.sleep(3)
        time.sleep(5)


def main() -> None:
    token = login()
    headers = {"Authorization": f"Bearer {token}"}
    print("login ok", flush=True)

    for eid in sorted(EVALS):
        name = EVALS[eid]
        print(f"\n=== {name} (id={eid}) 触发重跑 ===", flush=True)
        if not trigger(headers, eid):
            print("  触发失败，跳过", flush=True)
            continue
        while True:
            st, prog = poll(headers, eid)
            print(f"  status={st} progress={prog}", flush=True)
            if st in ("completed", "failed"):
                print(f"  done: {st}", flush=True)
                break

    print("\n全部完成", flush=True)


if __name__ == "__main__":
    main()
