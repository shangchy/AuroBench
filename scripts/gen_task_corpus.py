#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成/校验「140 任务语料框架」task_corpus_140.json。

框架仅搭好结构与占位符（【待填】），真实业务内容须由业务侧替换（见 docs/15_任务语料框架.md）。
分解：信息检索20 + 文档抽取30 + 代码20 + 多段工具20 + 翻译50 = 140；难度 3:4:3。
用法：python scripts/gen_task_corpus.py [--out PATH] [--check PATH]
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

OUT_DEFAULT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "console", "backend", "app", "data", "task_corpus_140.json"
)

FILL = "【待填】"


def _diff_sequence(n: int) -> list[str]:
    """难度 3:4:3 序列（easy:medium:hard）。"""
    e = round(n * 0.3)
    m = round(n * 0.4)
    h = n - e - m
    return ["easy"] * e + ["medium"] * m + ["hard"] * h


def _retrieval(i: int, difficulty: str) -> dict:
    return {
        "id": f"R-{i:02d}",
        "case": "M-01",
        "type": "retrieval",
        "difficulty": difficulty,
        "source_doc": f"{FILL}内部文档文件名+路径（第 {i} 份）",
        "question": f"{FILL}针对该文档的检索问题（第 {i} 条）",
        "prompt": f"请阅读内部文档后回答问题，并给出出处（文件名+段落）。\n问题：{{{FILL}第 {i} 条问题}}",
        "expected": [f"{FILL}答案要点/可核验出处"],
        "verify": [],
        "judge": "人评+抽查",
        "notes": "判定：答案正确且出处可核验（≥18/20）。",
    }


def _extraction(i: int, difficulty: str) -> dict:
    return {
        "id": f"X-{i:02d}",
        "case": "M-02",
        "type": "extraction",
        "difficulty": difficulty,
        "source_doc": f"{FILL}票据/合同文件路径（第 {i} 份）",
        "field_schema": f"{FILL}字段定义表（JSON schema，第 {i} 份）",
        "prompt": f"按字段定义表从文档提取字段，输出 JSON，不得缺项。\n字段表：{{{FILL}第 {i} 份字段表}}",
        "expected": {f"{FILL}字段名": f"{FILL}期望值"},
        "verify": [],
        "judge": "自动比对",
        "notes": "判定：字段准确率 ≥95%，JSON 合法率 100%。",
    }


def _code(i: int, difficulty: str) -> dict:
    return {
        "id": f"C-{i:02d}",
        "case": "M-03",
        "type": "code",
        "subtype": "bugfix",
        "difficulty": difficulty,
        "repo": f"{FILL}仓库快照路径（第 {i} 个）",
        "prompt": f"{FILL}修复指令：让指定失败测试通过，不得改测试文件（第 {i} 个）",
        "verify": ["python", "-m", "unittest", "discover", "-s", "tests", "-q"],
        "regression": ["python", "-m", "unittest", "discover", "-s", "tests", "-q"],
        "forbid_paths": ["tests/"],
        "timeout_min": 10,
        "judge": "自动（bench）",
        "notes": "判定：verify 通过 + 无新增回归 + 未改 forbid_paths + 未超时。",
    }


def _tool(i: int, difficulty: str) -> dict:
    return {
        "id": f"TO-{i:02d}",
        "case": "M-04",
        "type": "tool",
        "difficulty": difficulty,
        "tools": f"{FILL}3 个 API + 本地文件操作定义（第 {i} 个）",
        "prompt": f"{FILL}完成「取数→清洗→写文件→回报」的指令（第 {i} 个）",
        "verify": [f"{FILL}自动校验产物命令"],
        "timeout_min": 15,
        "judge": "自动校验产物",
        "notes": "判定：端到端结果正确，工具调用无死循环。",
    }


def _translation(i: int, difficulty: str, dimension: str) -> dict:
    return {
        "id": f"TR-{i:02d}",
        "case": "T-01~T-04",
        "type": "translation",
        "dimension": dimension,
        "difficulty": difficulty,
        "source_doc": f"{FILL}源文档（第 {i} 份，约 10 句）",
        "glossary": f"{FILL}术语表引用（200 条术语表中相关条目）",
        "prompt": f"{FILL}翻译指令（按 {dimension} 维度），保留术语/数字/名称",
        "expected": [f"{FILL}必须保留的术语/数字/名称"],
        "verify": [f"{FILL}自动比对命令"],
        "judge": "自动比对 / 人评",
        "notes": f"维度 {dimension}；判定口径见 T-01~T-04。",
    }


def build() -> dict:
    tasks: list[dict] = []

    for i in range(1, 21):
        tasks.append(_retrieval(i, _diff_sequence(20)[i - 1]))
    for i in range(1, 31):
        tasks.append(_extraction(i, _diff_sequence(30)[i - 1]))
    for i in range(1, 21):
        tasks.append(_code(i, _diff_sequence(20)[i - 1]))
    for i in range(1, 21):
        tasks.append(_tool(i, _diff_sequence(20)[i - 1]))

    # 翻译 50：维度分布 terminology20 / number12 / politeness10 / consistency8
    dims = (["terminology"] * 20) + (["number"] * 12) + (["politeness"] * 10) + (["consistency"] * 8)
    tdiff = _diff_sequence(50)
    for i in range(1, 51):
        tasks.append(_translation(i, tdiff[i - 1], dims[i - 1]))

    return {
        "name": "140 任务语料（框架，待业务侧填充真实内容）",
        "version": "0.1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "difficulty_policy": "easy:medium:hard = 3:4:3",
        "breakdown": {"retrieval": 20, "extraction": 30, "code": 20, "tool": 20, "translation": 50},
        "fill_instructions": "所有含【待填】的字段须由业务侧用真实业务内容替换；完成后删除本行说明。",
        "tasks": tasks,
    }


def check(corpus: dict) -> int:
    errors: list[str] = []
    tasks = corpus.get("tasks", [])
    by_type: dict[str, int] = {}
    by_diff: dict[str, int] = {}
    ids = set()
    for t in tasks:
        by_type[t.get("type", "?")] = by_type.get(t.get("type", "?"), 0) + 1
        by_diff[t.get("difficulty", "?")] = by_diff.get(t.get("difficulty", "?"), 0) + 1
        if t.get("id") in ids:
            errors.append(f"重复 ID: {t.get('id')}")
        ids.add(t.get("id", "?"))
    n = len(tasks)
    print(f"任务总数：{n}（期望 140）")
    print(f"按类型：{by_type}")
    print(f"按难度：{by_diff}")
    if n != 140:
        errors.append(f"任务总数 {n} != 140")
    for k, v in {"retrieval": 20, "extraction": 30, "code": 20, "tool": 20, "translation": 50}.items():
        if by_type.get(k) != v:
            errors.append(f"类型 {k} 数量 {by_type.get(k)} != {v}")
    e, m, h = by_diff.get("easy", 0), by_diff.get("medium", 0), by_diff.get("hard", 0)
    if (e, m, h) != (42, 56, 42):
        errors.append(f"难度比例 {e}:{m}:{h} != 42:56:42")
    if errors:
        print("\n校验失败：")
        for e_msg in errors:
            print(f" - {e_msg}")
        return 1
    print("校验通过：140 任务、类型与难度 3:4:3 均符合。")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--check", default=None)
    args = ap.parse_args()

    if args.check:
        with open(args.check, encoding="utf-8") as f:
            corpus = json.load(f)
        sys.exit(check(corpus))

    corpus = build()
    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False, indent=2)
    print(f"已生成 {len(corpus['tasks'])} 个任务框架 → {out}")
    check(corpus)


if __name__ == "__main__":
    main()
