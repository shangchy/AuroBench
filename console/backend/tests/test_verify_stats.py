# -*- coding: utf-8 -*-
"""verify_stats.py 纯函数单元测试：成功判定/分层/配对比较/CI。"""
import os
import sys

_STATS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "stats"))
if _STATS_DIR not in sys.path:
    sys.path.insert(0, _STATS_DIR)

from verify_stats import (  # noqa: E402
    _cliffs_delta,
    _mcnemar_exact,
    aggregate,
    bootstrap_ci,
    task_success,
    wilson,
)


def _run(status, **kw):
    r = {"status": status, "is_retry": False, "difficulty": "medium"}
    r.update(kw)
    return r


def test_wilson_bounds():
    lo, hi = wilson(2, 3)
    assert 0.0 <= lo <= hi <= 1.0


def test_wilson_perfect():
    lo, hi = wilson(10, 10)
    assert hi == 1.0 and lo > 0.0


def test_bootstrap_ci_perfect():
    lo, hi = bootstrap_ci([1, 1, 1, 1], 42, 100)
    assert (lo, hi) == (1.0, 1.0)


def test_task_success_majority():
    assert task_success([_run("success"), _run("success"), _run("fail")]) is True
    assert task_success([_run("fail"), _run("fail"), _run("success")]) is False
    assert task_success([_run("success"), _run("success")]) is True


def test_task_success_ignores_retries():
    runs = [
        _run("success", is_retry=False),
        _run("fail", is_retry=False),
        _run("success", is_retry=True),
    ]
    # 仅主尝试 2 次：1 成功 < ceil(2/2)=1 → 成功
    assert task_success(runs) is True


def test_mcnemar_exact():
    assert _mcnemar_exact(0, 0) is None
    assert _mcnemar_exact(0, 5) == 0.0625  # 2 * 0.5^5
    assert _mcnemar_exact(3, 3) == 1.0


def test_cliffs_delta():
    assert _cliffs_delta([1, 1, 0], [1, 1, 1]) == -0.3333
    assert _cliffs_delta([1, 1, 1], [1, 1, 1]) == 0.0


def test_aggregate_stratified_weighted():
    runs = []
    for _ in range(3):
        runs.append(_run("success", difficulty="easy"))
    for _ in range(3):
        runs.append(_run("fail", difficulty="hard"))
    models, task_rows, metrics, excluded = aggregate(
        [{"model": "m", "task_id": "T1", **r} for r in runs[:3]]
        + [{"model": "m", "task_id": "T2", **r} for r in runs[3:]],
        min_runs=3,
        seed=42,
        bootstrap=50,
    )
    mm = metrics["m"]
    assert mm["success"] == 1
    assert mm["stratified"]["easy"] == 1.0
    assert mm["stratified"]["hard"] == 0.0
    # 缺 medium 层，重归一化：0.3*1 + 0.3*0 = 0.3 / 0.6 = 0.5
    assert round(mm["weighted_rate"], 4) == 0.5
    assert excluded == 0


def test_aggregate_min_runs_exclusion():
    runs = [
        {"model": "m", "task_id": "T1", "status": "success", "difficulty": "easy"},
        {"model": "m", "task_id": "T1", "status": "success", "difficulty": "easy"},
    ]
    models, task_rows, metrics, excluded = aggregate(runs, min_runs=3, seed=42, bootstrap=50)
    assert excluded == 1
    assert metrics == {}
