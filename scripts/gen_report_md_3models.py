# -*- coding: utf-8 -*-
"""生成概要版 Markdown 测试结果报告（读取本次运行 summary JSON）。

环境变量：
- REPORT_SUMMARY_JSON：summary JSON 路径（默认 evidence/run_all_3models_v2_summary.json）
- REPORT_MD_OUT：输出 md 路径（默认 docs/测试结果报告_3模型.md）
"""
import json
import os
import sys
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.abspath(os.path.join(HERE, "..", "console", "backend"))
DOCS = os.path.abspath(os.path.join(HERE, "..", "docs"))

SUMMARY_JSON = os.environ.get("REPORT_SUMMARY_JSON") or os.path.join(BACKEND, "evidence", "run_all_3models_v2_summary.json")
OUT = os.environ.get("REPORT_MD_OUT") or os.path.join(DOCS, "测试结果报告_3模型.md")

MODELS = ["deepseek-r1:14b", "qwen2.5:14b", "deepseek-v4-pro"]


def pct(v):
    return f"{v * 100:.1f}%" if isinstance(v, (int, float)) else "-"


def main():
    if not os.path.exists(SUMMARY_JSON):
        raise SystemExit(f"summary not found: {SUMMARY_JSON}")
    with open(SUMMARY_JSON, encoding="utf-8") as f:
        summary = json.load(f)

    today = datetime.now().strftime("%Y-%m-%d")
    lines = []
    lines.append("# AuraBench 三模型测试结果报告（修复版）")
    lines.append("")
    lines.append(f"> 日期：{today}")
    lines.append("> 模型：deepseek-r1:14b（ollama 直连）、qwen2.5:14b（LiteLLM 网关）、deepseek-v4-pro（云端 API）")
    lines.append("> 方式：Web 控制台任务型评测，repeats=1 冒烟")
    lines.append("> 判定阈值：Go ≥ 0.8，条件付 Go ≥ 0.7，否则 No-Go")
    lines.append("> 统计口径：仅自动判定结果，人工评审（needs_review）不计入成功率分母；verify 以 pytest 等命令校验为唯一权威。")
    lines.append("")

    # 总览表
    lines.append("## 一、总览")
    lines.append("")
    lines.append("| 轴 | " + " | ".join(MODELS) + " | 判定 |")
    lines.append("|----|" + "|".join([":--:"] * (len(MODELS) + 1)) + "|")
    for axis_entry in summary:
        axis = axis_entry.get("axis")
        ranking = {r.get("model"): r for r in (axis_entry.get("ranking") or [])}
        cells = []
        concl = "-"
        for m in MODELS:
            r = ranking.get(m)
            if r:
                cells.append(f"{pct(r.get('success_rate'))} ({r.get('success_count')}/{r.get('total')})")
                if concl == "-":
                    concl = r.get("judgment", {}).get("conclusion", "-")
            else:
                cells.append("-")
        lines.append(f"| {axis} | " + " | ".join(cells) + f" | {concl} |")
    lines.append("")

    # 逐轴结论
    lines.append("## 二、逐轴结果")
    lines.append("")
    for axis_entry in summary:
        axis = axis_entry.get("axis")
        eid = axis_entry.get("evaluation_id")
        status = axis_entry.get("status")
        lines.append(f"### {axis}（eval={eid}, status={status}）")
        ranking = axis_entry.get("ranking") or []
        if not ranking:
            lines.append("- 无有效结果")
            lines.append("")
            continue
        for r in ranking:
            j = r.get("judgment", {}) or {}
            ci = ""
            if r.get("ci_lower") is not None:
                ci = f"，95%CI [{pct(r.get('ci_lower'))}, {pct(r.get('ci_upper'))}]"
            lines.append(
                f"- {r.get('model')}：{pct(r.get('success_rate'))} "
                f"({r.get('success_count')}/{r.get('total')})，判定 {j.get('conclusion', '-')}{ci}"
            )
        fm = axis_entry.get("fail_modes") or {}
        if fm:
            lines.append(f"- 失败模式：{ '、'.join(f'{k}×{v}' for k, v in fm.items()) }")
        hrs = axis_entry.get("needs_human_review_tasks") or []
        if hrs:
            lines.append(f"- 自动判定置信度低、建议补充人工评审：{ '、'.join(hrs) }")
        lines.append("")

    # 证据
    lines.append("## 三、证据与产物")
    lines.append("")
    lines.append(f"- 本次 summary：`{os.path.relpath(SUMMARY_JSON, os.path.abspath(os.path.join(HERE, '..')))}`")
    lines.append("- 评测 id：" + "、".join(str(s.get("evaluation_id")) for s in summary))
    lines.append("- 证据目录：`console/backend/evidence/eval_<id>/`（runs.jsonl / manifest.json / summary.md）")
    lines.append("")
    lines.append("## 四、说明")
    lines.append("")
    lines.append("- 本报告为修复 harness 后的重跑结果（verify 使用可用 Python 解释器，且以 verify 返回码为唯一权威）。")
    lines.append("- 人工评审任务仍保留在逐条明细中，但不参与成功率统计。")
    lines.append("- repeats=1 为冒烟验证，正式结论建议 repeats≥3。")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("已生成:", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
