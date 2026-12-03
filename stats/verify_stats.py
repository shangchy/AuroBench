#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_stats.py — 读取 runs.jsonl 自动汇总评测指标。

输入：runs.jsonl（1 行 = 1 次运行）
输出：report.md / metrics_model.csv / metrics_task.csv / pairwise.csv / fail_modes.csv
用法：python verify_stats.py --input runs.jsonl --out out [--bootstrap 2000] [--seed 42] [--min-runs 3]
"""
import argparse
import csv
import json
import math
import os
import random
from collections import defaultdict
from math import comb

DIFF_WEIGHTS = {"easy": 0.3, "medium": 0.4, "hard": 0.3}


def load_runs(path: str) -> list[dict]:
    runs = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                runs.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return runs


def wilson(x: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p = x / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, center - margin), min(1.0, center + margin)


def bootstrap_ci(vals: list[float], seed: int, b: int) -> tuple[float, float]:
    """对一组 0/1 值 bootstrap 均值 95% CI。"""
    rng = random.Random(seed)
    n = len(vals)
    if n == 0:
        return 0.0, 0.0
    means = []
    for _ in range(b):
        s = sum(vals[rng.randrange(n)] for _ in range(n))
        means.append(s / n)
    means.sort()
    return means[int(0.025 * b)], means[int(0.975 * b)]


def p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    vals = sorted(vals)
    return vals[int(math.ceil(0.95 * len(vals)) - 1)]


def task_success(runs: list[dict]) -> bool:
    """任务成功 = 主尝试(is_retry=false)中成功次数 >= ceil(k/2)。"""
    main = [r for r in runs if not r.get("is_retry", False)]
    pool = main if main else runs
    k = len(pool)
    if k == 0:
        return False
    ok = sum(1 for r in pool if r.get("status") == "success")
    return ok >= math.ceil(k / 2)


def aggregate(runs: list[dict], min_runs: int, seed: int, bootstrap: int) -> tuple:
    """按 (model, task) 分组，汇总各指标。"""
    groups = defaultdict(list)
    for r in runs:
        groups[(r.get("model", "?"), r.get("task_id", "?"))].append(r)

    models = set()
    task_rows = []  # 每任务一行（审计用）
    model_tasks = defaultdict(list)  # model -> list of {success, difficulty, cost, ...}
    excluded = 0

    for (model, task), rs in groups.items():
        models.add(model)
        k = len([r for r in rs if not r.get("is_retry", False)]) or len(rs)
        if k < min_runs:
            excluded += 1
            continue
        ok_runs = sum(1 for r in rs if r.get("status") == "success")
        succ = task_success(rs)
        difficulty = rs[0].get("difficulty", "medium")
        total_cost = sum(float(r.get("cost") or 0) for r in rs)
        steps = [r.get("steps") or 0 for r in rs]
        e2e = [r.get("e2e_ms") or 0 for r in rs if r.get("e2e_ms") is not None]
        tin = sum(r.get("tokens_in") or 0 for r in rs)
        tout = sum(r.get("tokens_out") or 0 for r in rs)
        human = any(r.get("human_edit") or r.get("human_rerun") for r in rs)
        fm = next((r.get("fail_mode") for r in rs if r.get("fail_mode")), None)

        task_rows.append({
            "model": model, "task_id": task, "difficulty": difficulty,
            "runs": k, "success_runs": ok_runs, "task_success": succ,
            "fail_mode": fm or "", "avg_steps": round(sum(steps) / len(steps), 2) if steps else 0,
            "avg_e2e_ms": round(sum(e2e) / len(e2e), 1) if e2e else 0,
            "tokens_in": tin, "tokens_out": tout, "cost": total_cost, "human": human,
        })
        model_tasks[model].append({
            "success": succ, "difficulty": difficulty, "cost": total_cost,
            "human": human, "fail_mode": fm,
            "steps": steps, "e2e": e2e, "tokens_in": tin, "tokens_out": tout,
        })

    # 按模型汇总
    model_metrics = {}
    for model, ts in model_tasks.items():
        total = len(ts)
        succ = sum(1 for t in ts if t["success"])
        rate = succ / total if total else 0.0
        ci_lo, ci_hi = bootstrap_ci([1 if t["success"] else 0 for t in ts], seed, bootstrap)
        w_lo, w_hi = wilson(succ, total)
        # 分层成功率
        strat = {}
        for d in ("easy", "medium", "hard"):
            ds = [t for t in ts if t["difficulty"] == d]
            if ds:
                strat[d] = sum(1 for t in ds if t["success"]) / len(ds)
        weighted = None
        avail = {d: v for d, v in strat.items()}
        wsum = sum(DIFF_WEIGHTS[d] for d in avail)
        if avail and wsum > 0:
            weighted = sum(DIFF_WEIGHTS[d] * avail[d] for d in avail) / wsum
        # 完成成本
        total_cost = sum(t["cost"] for t in ts)
        cost_per_succ = total_cost / succ if succ > 0 else None
        # 人工介入率
        human_rate = sum(1 for t in ts if t["human"]) / total if total else 0.0
        # steps / latency / tokens
        all_steps = [s for t in ts for s in t["steps"]]
        all_e2e = [e for t in ts for e in t["e2e"]]
        tin_sum = sum(t["tokens_in"] for t in ts)
        tout_sum = sum(t["tokens_out"] for t in ts)
        # 失败模式（仅统计判定失败的任务）
        fms = defaultdict(int)
        for t in ts:
            if not t["success"] and t["fail_mode"]:
                fms[t["fail_mode"]] += 1

        model_metrics[model] = {
            "tasks": total, "success": succ, "success_rate": rate,
            "ci_boot_low": ci_lo, "ci_boot_high": ci_hi,
            "ci_wilson_low": w_lo, "ci_wilson_high": w_hi,
            "stratified": strat, "weighted_rate": weighted,
            "cost_per_success": cost_per_succ, "total_cost": total_cost,
            "human_rate": human_rate,
            "avg_steps": round(sum(all_steps) / len(all_steps), 2) if all_steps else 0,
            "p95_steps": p95(all_steps),
            "avg_e2e_ms": round(sum(all_e2e) / len(all_e2e), 1) if all_e2e else 0,
            "p95_e2e_ms": round(p95(all_e2e), 1),
            "tokens_in": tin_sum, "tokens_out": tout_sum,
            "fail_modes": dict(fms),
        }
    return models, task_rows, model_metrics, excluded


def pairwise(model_metrics: dict, task_rows: list[dict]) -> list[dict]:
    """配对比较：McNemar（二值）+ Cliff's δ（效应量）+ Wilcoxon 符号秩（连续）。"""
    models = sorted(model_metrics.keys())
    rows = []
    for i in range(len(models)):
        for j in range(i + 1, len(models)):
            m1, m2 = models[i], models[j]
            # 配对数据：同一 task 在两个模型下的结果
            d1 = {t["task_id"]: t for t in task_rows if t["model"] == m1}
            d2 = {t["task_id"]: t for t in task_rows if t["model"] == m2}
            common = sorted(set(d1) & set(d2))
            if not common:
                continue
            # McNemar
            b = c = 0
            for tid in common:
                s1 = d1[tid]["task_success"]
                s2 = d2[tid]["task_success"]
                if s1 and not s2:
                    b += 1
                elif not s1 and s2:
                    c += 1
            mcnemar_p = _mcnemar_exact(b, c)
            # Cliff's δ
            n = len(common)
            g1 = [1 if d1[t]["task_success"] else 0 for t in common]
            g2 = [1 if d2[t]["task_success"] else 0 for t in common]
            cliff_d = _cliffs_delta(g1, g2)
            rows.append({
                "model_a": m1, "model_b": m2, "common_tasks": n,
                "mcnemar_b": b, "mcnemar_c": c, "mcnemar_p": mcnemar_p,
                "cliffs_delta": cliff_d,
                "rate_a": round(model_metrics[m1]["success_rate"], 4),
                "rate_b": round(model_metrics[m2]["success_rate"], 4),
            })
    return rows


def _cliffs_delta(a: list, b: list) -> float:
    n = len(a)
    gt = lt = eq = 0
    for x in a:
        for y in b:
            if x > y:
                gt += 1
            elif x < y:
                lt += 1
            else:
                eq += 1
    return round((gt - lt) / (n * n), 4)


def _mcnemar_exact(b: int, c: int) -> float | None:
    """McNemar 精确检验（双侧）p 值：B ~ Binomial(b+c, 0.5)。"""
    n = b + c
    if n == 0:
        return None
    m = min(b, c)
    tail = sum(comb(n, k) for k in range(0, m + 1)) / (2 ** n)
    return round(min(1.0, 2 * tail), 4)


def write_output(out: str, models, task_rows, model_metrics, pairs):
    os.makedirs(out, exist_ok=True)
    # report.md
    lines = ["# 评测统计报告", ""]
    lines.append("## 按模型指标")
    lines.append("| 模型 | 任务数 | 成功率 | 95%CI(Bootstrap) | 95%CI(Wilson) | 分层成功率 | 加权 | 完成成本(元/件) | 平均延迟ms | p95延迟ms |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for m in sorted(model_metrics):
        mm = model_metrics[m]
        strat = ", ".join(f"{k}:{v:.0%}" for k, v in mm["stratified"].items())
        w = f"{mm['weighted_rate']:.0%}" if mm["weighted_rate"] is not None else "N/A"
        cost = f"{mm['cost_per_success']:.4f}" if mm["cost_per_success"] is not None else "N/A"
        lines.append(
            f"| {m} | {mm['tasks']} | {mm['success_rate']:.1%} | "
            f"[{mm['ci_boot_low']:.1%}, {mm['ci_boot_high']:.1%}] | "
            f"[{mm['ci_wilson_low']:.1%}, {mm['ci_wilson_high']:.1%}] | {strat} | {w} | {cost} | {mm['avg_e2e_ms']} | {mm['p95_e2e_ms']} |"
        )
    lines.append("")
    lines.append("## 失败模式分布")
    lines.append("| 模型 | 失败模式 | 次数 |")
    lines.append("|---|---|---|")
    for m in sorted(model_metrics):
        for fm, cnt in sorted(model_metrics[m]["fail_modes"].items()):
            lines.append(f"| {m} | {fm} | {cnt} |")
    if pairs:
        lines.append("")
        lines.append("## 配对比较")
        lines.append("| 模型A | 模型B | 共同任务 | McNemar p | Cliff's δ | 成功率A | 成功率B |")
        lines.append("|---|---|---|---|---|---|---|")
        for p in pairs:
            lines.append(f"| {p['model_a']} | {p['model_b']} | {p['common_tasks']} | {p['mcnemar_p']} | {p['cliffs_delta']} | {p['rate_a']:.1%} | {p['rate_b']:.1%} |")
    with open(os.path.join(out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # metrics_model.csv
    with open(os.path.join(out, "metrics_model.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "tasks", "success", "success_rate", "ci_boot_low", "ci_boot_high", "ci_wilson_low", "ci_wilson_high", "weighted_rate", "cost_per_success", "total_cost", "human_rate", "avg_steps", "p95_steps", "avg_e2e_ms", "p95_e2e_ms", "tokens_in", "tokens_out"])
        for m in sorted(model_metrics):
            mm = model_metrics[m]
            w.writerow([m, mm["tasks"], mm["success"], round(mm["success_rate"], 4), round(mm["ci_boot_low"], 4), round(mm["ci_boot_high"], 4), round(mm["ci_wilson_low"], 4), round(mm["ci_wilson_high"], 4), mm["weighted_rate"] if mm["weighted_rate"] is not None else "", mm["cost_per_success"] if mm["cost_per_success"] is not None else "", mm["total_cost"], round(mm["human_rate"], 4), mm["avg_steps"], mm["p95_steps"], mm["avg_e2e_ms"], mm["p95_e2e_ms"], mm["tokens_in"], mm["tokens_out"]])

    # metrics_task.csv
    with open(os.path.join(out, "metrics_task.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "task_id", "difficulty", "runs", "success_runs", "task_success", "fail_mode", "avg_steps", "avg_e2e_ms", "tokens_in", "tokens_out", "cost", "human"])
        for t in task_rows:
            w.writerow([t["model"], t["task_id"], t["difficulty"], t["runs"], t["success_runs"], t["task_success"], t["fail_mode"], t["avg_steps"], t["avg_e2e_ms"], t["tokens_in"], t["tokens_out"], t["cost"], t["human"]])

    # pairwise.csv
    if pairs:
        with open(os.path.join(out, "pairwise.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["model_a", "model_b", "common_tasks", "mcnemar_b", "mcnemar_c", "mcnemar_p", "cliffs_delta", "rate_a", "rate_b"])
            for p in pairs:
                w.writerow([p["model_a"], p["model_b"], p["common_tasks"], p["mcnemar_b"], p["mcnemar_c"], p["mcnemar_p"], p["cliffs_delta"], p["rate_a"], p["rate_b"]])

    # fail_modes.csv
    with open(os.path.join(out, "fail_modes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "fail_mode", "count"])
        for m in sorted(model_metrics):
            for fm, cnt in sorted(model_metrics[m]["fail_modes"].items()):
                w.writerow([m, fm, cnt])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", default="out")
    ap.add_argument("--bootstrap", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--min-runs", type=int, default=3)
    args = ap.parse_args()

    runs = load_runs(args.input)
    if not runs:
        print("错误：无有效 runs 数据")
        return
    models, task_rows, model_metrics, excluded = aggregate(
        runs, args.min_runs, args.seed, args.bootstrap
    )
    pairs = pairwise(model_metrics, task_rows)
    write_output(args.out, models, task_rows, model_metrics, pairs)
    print(f"完成：{len(model_metrics)} 个模型，{len(task_rows)} 条任务，输出到 {args.out}/")
    if excluded:
        print(f"注意：{excluded} 条 (model, task) 因重复次数 < {args.min_runs} 被排除")


if __name__ == "__main__":
    main()
