# -*- coding: utf-8 -*-
"""评测引擎纯函数单元测试：CI/κ/判定/分层/打分/事件解析/数据质量。"""
from app.services.eval_runner import (
    _check_data_quality,
    _judge,
    _parse_command_events,
    _rule_score,
    _stratify,
    _total,
    _wilson,
    cohens_kappa,
)


def test_wilson_bounds():
    lo, p, hi = _wilson(2, 3)
    assert p == 0.6667
    assert 0.0 <= lo <= p <= hi <= 1.0


def test_wilson_perfect():
    lo, p, hi = _wilson(10, 10)
    assert p == 1.0
    assert hi == 1.0
    assert lo > 0.0


def test_wilson_empty():
    assert _wilson(0, 0) == (0.0, 0.0, 0.0)


def test_cohens_kappa_perfect_agreement():
    kappa, agreement = cohens_kappa([1, 2, 3], [1, 2, 3])
    assert kappa == 1.0
    assert agreement == 1.0


def test_cohens_kappa_partial():
    # 9/10 一致，一处 3 vs 2
    a = [1, 2, 3, 1, 2, 3, 1, 2, 3, 1]
    b = [1, 2, 3, 1, 2, 3, 1, 2, 2, 1]
    kappa, agreement = cohens_kappa(a, b)
    assert agreement == 0.9
    assert 0.8 <= kappa < 1.0


def test_cohens_kappa_empty():
    assert cohens_kappa([], []) == (0.0, 0.0)


def test_judge_go():
    r = _judge(0.85)
    assert r["conclusion"] == "go"


def test_judge_conditional_go():
    assert _judge(0.75)["conclusion"] == "conditional_go"
    assert _judge(0.80)["conclusion"] == "go"


def test_judge_no_go():
    assert _judge(0.60)["conclusion"] == "no_go"
    assert _judge(None)["conclusion"] == "no_go"


def test_judge_custom_thresholds():
    r = _judge(0.9, {"go": 0.95, "conditional_go": 0.85})
    assert r["conclusion"] == "conditional_go"


def test_total_balanced():
    # 0.5*100 + 0.5*5*20 = 100
    assert _total(100, 5) == 100.0


def test_total_no_rule():
    assert _total(None, 5) == 100.0


def test_total_partial():
    assert _total(0, 3) == 30.0


def test_rule_score_full_hit():
    assert _rule_score({"hints": ["8", "4"]}, "苹果 8 个，橙子 4 个") == 100.0


def test_rule_score_partial():
    assert _rule_score({"hints": ["8", "4"]}, "苹果 8 个") == 50.0


def test_rule_score_no_hints():
    assert _rule_score({"hints": []}, "任意") is None


def test_rule_score_case_insensitive():
    assert _rule_score({"hints": ["Tokyo"]}, "首都东京 tokyo") == 100.0


def test_stratify_weighted():
    items = [
        {"difficulty": "easy", "status": "success"},
        {"difficulty": "medium", "status": "fail"},
        {"difficulty": "hard", "status": "success"},
    ]
    r = _stratify(items)
    assert r["easy"]["success_rate"] == 1.0
    assert r["medium"]["success_rate"] == 0.0
    assert r["hard"]["success_rate"] == 1.0
    # 0.3*1 + 0.4*0 + 0.3*1 = 0.6
    assert r["weighted"] == 0.6


def test_stratify_missing_layer_renormalize():
    items = [
        {"difficulty": "easy", "status": "success"},
        {"difficulty": "medium", "status": "success"},
    ]
    r = _stratify(items)
    # 缺 hard 层，重归一化：0.3*1 + 0.4*1 = 0.7 / 0.7 = 1.0
    assert r["weighted"] == 1.0
    assert r["hard"]["success_rate"] is None


def test_parse_command_events():
    stdout = (
        '{"type":"step_start","timestamp":1,"part":{"type":"step-start"}}\n'
        '{"type":"text","timestamp":2,"part":{"type":"text","text":"1+1=2"}}\n'
        '{"type":"step_finish","timestamp":3,"part":{"type":"step-finish",'
        '"tokens":{"input":2050,"output":7},"cost":0.001}}\n'
    )
    ev = _parse_command_events(stdout)
    assert ev["completed"] is True
    assert ev["steps"] == 3
    assert ev["tokens_in"] == 2050
    assert ev["tokens_out"] == 7
    assert ev["cost"] == 0.001


def test_parse_command_events_no_completion():
    stdout = '{"type":"step_start"}\nnot json\n'
    ev = _parse_command_events(stdout)
    assert ev["completed"] is False
    assert ev["steps"] == 2


def test_check_data_quality_clean():
    result = {"items": [{"model": "m", "task_id": "T1", "status": "success"}]}
    assert _check_data_quality(result) == []


def test_check_data_quality_duplicate_and_unclassified():
    result = {
        "items": [
            {"model": "m", "task_id": "T1", "status": "success"},
            {"model": "m", "task_id": "T1", "status": "success"},
            {"model": "m", "task_id": "T2", "status": "fail", "fail_mode": None},
        ]
    }
    warnings = _check_data_quality(result)
    assert any("重复" in w for w in warnings)
    assert any("未分类" in w for w in warnings)
