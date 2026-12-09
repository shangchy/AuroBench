#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""S07 小模型可行性验证：10 任务 × 3 次 × 3 小模型（本地 ollama）。

只记录 p95 延迟、OOM 检查、成功率与 token 消耗；不做 Go/No-Go 判定（阈值留待 ④ 阶段实测后冻结）。
用法：python scripts/run_feasibility.py [--models qwen2.5:1.5b,gemma2:2b] [--repeats 3]
"""
import argparse
import json
import math
import os
import sys
import time
from datetime import datetime, timezone

_BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "console", "backend"))
sys.path.insert(0, _BACKEND)
os.chdir(_BACKEND)

from app.core.config import settings  # noqa: E402
from app.data.validation_datasets import FEASIBILITY_TASKS  # noqa: E402
from app.services.eval_runner import _get_ollama_version, run_task_evaluation  # noqa: E402

DEFAULT_MODELS = ["qwen2.5:1.5b", "gemma2:2b", "llama3.2:3b"]
OUT_DIR = os.path.join(settings.EVIDENCE_DIR, "feasibility_s07")


def p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    return s[int(math.ceil(0.95 * len(s)) - 1)]


def detect_oom(result: dict) -> list[str]:
    hits = []
    for it in result.get("items", []):
        for r in it.get("runs", []):
            detail = (r.get("detail") or "").lower()
            if any(k in detail for k in ("out of memory", "oom", "cuda", "insufficient memory")):
                hits.append(f"{it['model']}/{it.get('task_id')}: {detail[:80]}")
    return hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default=",".join(DEFAULT_MODELS))
    ap.add_argument("--repeats", type=int, default=3)
    args = ap.parse_args()

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    repeats = max(1, args.repeats)
    model_configs = {m: {"backend": "ollama_chat", "model_id": m} for m in models}

    print(f"[S07] 模型={models} 任务={len(FEASIBILITY_TASKS)} 重复={repeats} "
          f"总次数={len(models) * len(FEASIBILITY_TASKS) * repeats}")
    t0 = time.time()

    def on_progress(done: int, total: int) -> None:
        print(f"  progress {done}/{total}", flush=True)

    result = run_task_evaluation(
        FEASIBILITY_TASKS, models, model_configs=model_configs,
        repeats=repeats, progress_cb=on_progress,
    )
    wall = round(time.time() - t0, 1)

    os.makedirs(OUT_DIR, exist_ok=True)

    # runs.jsonl（与 export_evidence 同构，含 difficulty）
    with open(os.path.join(OUT_DIR, "runs.jsonl"), "w", encoding="utf-8") as f:
        for it in result["items"]:
            for i, run in enumerate(it.get("runs", [])):
                f.write(json.dumps({
                    "evaluation_id": "feasibility_s07",
                    "model": it["model"],
                    "task_id": it.get("task_id"),
                    "run_index": i,
                    "status": run.get("status"),
                    "fail_mode": run.get("fail_mode"),
                    "difficulty": it.get("difficulty", "medium"),
                    "is_retry": False,
                    "human_edit": False,
                    "human_rerun": False,
                    "steps": run.get("steps", 0),
                    "e2e_ms": run.get("e2e_ms"),
                    "latency_ms": run.get("latency_ms"),
                    "tokens_in": run.get("tokens_in"),
                    "tokens_out": run.get("tokens_out"),
                    "cost": run.get("cost", 0),
                }, ensure_ascii=False) + "\n")

    # 按模型汇总（不做 Go/No-Go 判定）
    summary = []
    for m in models:
        its = [it for it in result["items"] if it["model"] == m]
        tasks = len(its)
        ok = sum(1 for it in its if it["status"] == "success")
        e2e = [r.get("e2e_ms") or 0 for it in its for r in it.get("runs", [])]
        lat = [r.get("latency_ms") or 0 for it in its for r in it.get("runs", []) if r.get("status") == "success"]
        tin = sum(it.get("tokens_in") or 0 for it in its)
        tout = sum(it.get("tokens_out") or 0 for it in its)
        summary.append({
            "model": m,
            "tasks": tasks,
            "success": ok,
            "success_rate": round(ok / tasks, 4) if tasks else 0.0,
            "avg_e2e_ms": round(sum(e2e) / len(e2e), 1) if e2e else 0.0,
            "p95_e2e_ms": round(p95(e2e), 1),
            "avg_latency_ms": round(sum(lat) / len(lat), 1) if lat else 0.0,
            "p95_latency_ms": round(p95(lat), 1),
            "tokens_in": tin,
            "tokens_out": tout,
        })

    oom_hits = detect_oom(result)
    ollama_ver = _get_ollama_version()

    lines = ["# S07 小模型可行性验证报告", ""]
    lines.append(f"- 生成时间：{datetime.now(timezone.utc).isoformat()}")
    lines.append(f"- 任务：{len(FEASIBILITY_TASKS)} 个真实业务任务（Smartrans 场景，题目型）")
    lines.append(f"- 模型：{', '.join(models)}")
    lines.append(f"- 重复次数：{repeats}")
    lines.append(f"- 总耗时（墙钟）：{wall}s")
    lines.append(f"- ollama 版本：{ollama_ver or 'N/A'}")
    lines.append("")
    lines.append("> **注意：本次仅记录 p95 延迟 / OOM / 成功率，不做 Go/No-Go 判定。** 判定阈值留待 ④ 阶段实测后冻结。")
    lines.append("")
    lines.append("## 可行性结果")
    lines.append("| 模型 | 任务数 | 成功 | 成功率 | 平均E2E(ms) | p95 E2E(ms) | 平均生成延迟(ms) | p95生成延迟(ms) | tokens_in | tokens_out |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for s in summary:
        lines.append(
            f"| {s['model']} | {s['tasks']} | {s['success']} | {s['success_rate']:.1%} | "
            f"{s['avg_e2e_ms']} | {s['p95_e2e_ms']} | {s['avg_latency_ms']} | {s['p95_latency_ms']} | "
            f"{s['tokens_in']} | {s['tokens_out']} |"
        )
    lines.append("")
    lines.append("## OOM 检查")
    if oom_hits:
        lines.append("| 位置 | 详情 |")
        lines.append("|---|---|")
        for h in oom_hits:
            lines.append(f"| {h.split(': ')[0]} | {h.split(': ', 1)[1] if ': ' in h else ''} |")
    else:
        lines.append("- 未发现 OOM / CUDA 错误。")
    lines.append("")
    lines.append("## 失败模式")
    for fm, cnt in sorted(result.get("fail_modes", {}).items()):
        lines.append(f"- {fm}: {cnt}")
    if not result.get("fail_modes"):
        lines.append("- 无失败")
    lines.append("")

    with open(os.path.join(OUT_DIR, "feasibility_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("\n=== 可行性汇总 ===")
    for s in summary:
        print(f"{s['model']}: 成功 {s['success']}/{s['tasks']} ({s['success_rate']:.1%}) "
              f"p95_E2E {s['p95_e2e_ms']}ms p95_latency {s['p95_latency_ms']}ms")
    print(f"OOM: {'发现 ' + str(len(oom_hits)) + ' 处' if oom_hits else '无'}")
    print(f"输出目录：{OUT_DIR}")


if __name__ == "__main__":
    main()
