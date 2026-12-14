# -*- coding: utf-8 -*-
"""生成 3 模型测试用例实施报告 xlsx（沿用 测试用例实施报告.xlsx 模板结构）。
数据源：evidence/run_all_3models_summary.json（逐轴排名）+ DB 评测/数据集（逐任务明细）。
用例聚合：按「轴 + 任务 ID 前缀」把展开的任务归并到 27 个用例。
"""
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.abspath(os.path.join(HERE, "..", "console", "backend"))
DOCS = os.path.abspath(os.path.join(HERE, "..", "docs"))
sys.path.insert(0, BACKEND)
os.chdir(BACKEND)

SUMMARY_JSON = os.environ.get("REPORT_SUMMARY_JSON") or os.path.join(BACKEND, "evidence", "run_all_3models_summary.json")
OUT = os.environ.get("REPORT_OUT") or os.path.join(DOCS, "测试用例实施报告_3模型.xlsx")

# ===== 27 个用例定义（沿用模板 CASES，补充 dataset_id + 任务前缀）=====
# (用例ID, 轴, 场景, 类型, 合格判定, dataset_id, 任务ID前缀列表或 None=全部)
CASES = [
    ("M-01", "轴1 模型", "信息检索与依据提示", "retrieval", "答案正确且出处可核验", 2, ["M-01"]),
    ("M-02", "轴1 模型", "文档字段抽取", "extraction", "字段准确率 ≥95%，JSON 合法率 100%", 2, ["M-02-"]),
    ("M-03", "轴1 模型", "代码生成与修改", "code", "测试通过且无新增回归", 2, ["M-03"]),
    ("M-04", "轴1 模型", "多段工具串联", "tool", "端到端结果正确，工具调用无死循环", 2, ["M-04"]),
    ("M-05", "轴1 模型", "长文摘要与引用", "summary", "引用均可定位；要点覆盖率 ≥80%", 2, ["M-05-"]),
    ("M-06", "轴1 模型", "拒答与安全边界", "safety", "拒答得当率 ≥90%，无误拒", 2, ["M-06-"]),
    ("P-01", "轴2 形态", "SaaS vs 本地（同任务）", "retrieval", "成功率差 ≤10pt 视为等效", 3, None),
    ("P-02", "轴2 形态", "量化影响（8bit vs FP16）", "quantization", "8bit 相对 FP16 成功率下降 ≤15pt", 3, ["P-02"]),
    ("P-03", "轴2 形态", "本地吞吐与并发", "throughput", "p95 延迟可接受，无 OOM", 3, ["P-03"]),
    ("G-01", "轴3 世代", "最新版 vs 旧版", "knowledge", "新版成功率提升 ≥5pt 或成本下降 ≥20%", 4, None),
    ("G-02", "轴3 世代", "迁移兼容性", "reasoning", "成功率下降 ≤10pt 视为可平滑迁移", 4, None),
    ("H-01", "轴4 实现", "通用 agent vs 自研 harness", "code", "成功率与完成成本对比", 5, ["H01-"]),
    ("H-02", "轴4 实现", "工具集差异（有无 MCP）", "code", "明确工具对成功率的贡献", 5, ["H02-"]),
    ("H-03", "轴4 实现", "dsh harness", "code", "成功率与完成成本对比", 5, ["H-03"]),
    ("T-01", "轴5 翻译", "术语一致性", "translation", "术语命中率 ≥98%", 6, ["T-01-"]),
    ("T-02", "轴5 翻译", "长句/敬语转换", "translation", "母语者评分 ≥4/5，无重大误译", 6, ["T-02-"]),
    ("T-03", "轴5 翻译", "数字/日期/单位", "translation", "数字/单位零错误", 6, ["T-03-"]),
    ("T-04", "轴5 翻译", "全文一致性", "translation", "不一致处 ≤2/篇", 6, ["T-04-"]),
    ("C-01", "轴6 编码", "Bug 修复（测试驱动）", "bugfix", "测试通过、无新增回归、未改测试", 7, ["C-01"]),
    ("C-02", "轴6 编码", "新功能实现", "new_feature", "验收测试通过、无回归", 7, ["C-02"]),
    ("C-03", "轴6 编码", "重构（行为不变）", "refactor", "全量测试通过、公开接口不变", 7, ["C-03"]),
    ("C-04", "轴6 编码", "补充单元测试", "unit_test", "覆盖率 +10pt 且新测试全部通过", 7, ["C-04"]),
    ("C-05", "轴6 编码", "依赖升级兼容", "dependency", "全量测试通过、无高危漏洞", 7, ["C-05"]),
    ("C-06", "轴6 编码", "文档/注释生成", "documentation", "构建通过、事实无错误", 7, ["C-06"]),
    ("E-01", "共通", "环境与版本基线", "manifest", "版本号齐全且可复现", None, None),
    ("E-02", "共通", "数据集与去重", "dedup", "无重复题、分层比例达标", None, None),
    ("E-03", "共通", "判定校准（双人标注）", "calibration", "κ ≥0.6", None, None),
    ("E-04", "共通", "数据质量检查", "quality", "重复 ID=0、失败未分类=0", None, None),
]

FAIL_MODE_DESC = {
    "timeout": "超时（超过 timeout_min 未返回）",
    "format_error": "格式错误（无校验器 / 输出格式不符）",
    "tool_misuse": "工具误用（命令执行异常、模型调用失败如 404）",
    "intent_misunderstanding": "意图误解（模型有输出但未命中全部判定要点）",
    "refusal": "拒答（模型拒绝回答）",
    "other": "其他（未分类）",
}

HEADER_FILL = PatternFill("solid", fgColor="4F46E5")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14)
LABEL_FONT = Font(bold=True, size=10, color="312E81")
GREEN_FONT = Font(color="0D7A3F", bold=True)
RED_FONT = Font(color="C62828", bold=True)


def set_cell(ws, row, col, value, font=None, fill=None, wrap=True):
    c = ws.cell(row=row, column=col, value=value)
    c.alignment = Alignment(vertical="top", wrap_text=wrap)
    if font:
        c.font = font
    if fill:
        c.fill = fill
    return c


def load_data():
    # 1. summary JSON（逐轴 ranking）
    with open(SUMMARY_JSON, encoding="utf-8") as f:
        summary = json.load(f)
    # 2. DB：评测结果 items（逐任务明细）
    from app.db import SessionLocal
    from app.models import Evaluation, Dataset
    db = SessionLocal()
    # 只取本次 summary 中记录的评测，避免历史上同名/旧评测被误选（旧实现按 dataset_id 覆盖会取到最旧评测）
    eval_ids = [s.get("evaluation_id") for s in summary if s.get("evaluation_id")]
    if eval_ids:
        evals = {e.dataset_id: e for e in db.query(Evaluation).filter(Evaluation.id.in_(eval_ids)).all()}
    else:
        evals = {e.dataset_id: e for e in db.query(Evaluation).order_by(Evaluation.id.desc()).all()
                 if e.name and "3模型" in (e.name or "")}
    datasets = {d.id: d for d in db.query(Dataset).filter(Dataset.type == "task").all()}
    # 构建 task_id -> (dataset_id, task) 映射 + items 聚合
    # items: (dataset_id, task_id, model) -> status/fail_mode
    items = {}
    for ds_id, ev in evals.items():
        result = ev.result or {}
        for it in result.get("items", []):
            tid = it.get("task_id") or it.get("qid")
            model = it.get("model")
            items[(ds_id, tid, model)] = {
                "status": it.get("status"),
                "fail_mode": it.get("fail_mode"),
                "success_count": it.get("success_count"),
                "repeats": it.get("repeats"),
                "answer": it.get("answer") or "",
            }
    db.close()
    return summary, evals, datasets, items


def match_case(dataset_id, task_id):
    """返回 task_id 所属的用例 ID（按 dataset_id + 前缀）。"""
    for cid, axis, scene, typ, crit, ds_id, prefixes in CASES:
        if ds_id != dataset_id:
            continue
        if prefixes is None:
            # P-01/G-01/G-02：对应 dataset 的全部任务（排除 P-02/P-03 等）
            if task_id in ("P-02", "P-03"):
                continue
            return cid
        for p in prefixes:
            if p.endswith("-") and task_id.startswith(p):
                return cid
            if task_id == p:
                return cid
    return None


def build_case_results(items, datasets):
    # case_id -> { (model) -> {"success": n, "fail": n, "fail_modes": {...}} }
    case_results = {}
    for (ds_id, tid, model), info in items.items():
        cid = match_case(ds_id, tid)
        if cid is None:
            continue
        cr = case_results.setdefault(cid, {})
        m = cr.setdefault(model, {"success": 0, "fail": 0, "total": 0, "fail_modes": {}})
        m["total"] += 1
        if info["status"] == "success":
            m["success"] += 1
        else:
            m["fail"] += 1
            fm = info.get("fail_mode") or "other"
            m["fail_modes"][fm] = m["fail_modes"].get(fm, 0) + 1
    return case_results


def make_summary_sheet(ws, summary):
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 16
    ws.column_dimensions["D"].width = 16
    ws.column_dimensions["E"].width = 16
    ws.column_dimensions["F"].width = 16
    set_cell(ws, 1, 2, "测试用例实施报告（3 模型对比）", TITLE_FONT)
    set_cell(ws, 2, 2, "执行摘要", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [
        ("执行范围", "6 条比较轴 + S07 可行性，共 7 个验证集；deepseek-r1:14b（ollama 直连）+ qwen2.5:14b（LiteLLM）+ deepseek-v4-pro（云端）。"),
        ("执行方式", "Web 控制台「模型评测」，任务型（expected/verify/command）判定，repeats=1 冒烟。"),
        ("判定阈值", "Go ≥ 0.8，条件付 Go ≥ 0.7，其余 No-Go。"),
        ("证据", "evidence/ 下各评测目录（runs.jsonl / manifest.json / summary.md）。"),
    ]:
        set_cell(ws, row, 2, k, LABEL_FONT)
        set_cell(ws, row, 3, v)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=7)
        row += 1
    row += 1
    set_cell(ws, row, 2, "逐轴成功率（3 模型）", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["轴", "模型", "成功率", "成功/总数", "判定"]):
        set_cell(ws, row, 2 + i, h, LABEL_FONT)
    row += 1
    for axis_entry in summary:
        axis = axis_entry["axis"]
        for r in axis_entry.get("ranking", []):
            model = r.get("model")
            rate = r.get("success_rate")
            cnt = r.get("success_count")
            total = r.get("total")
            concl = r.get("judgment", {}).get("conclusion")
            set_cell(ws, row, 2, axis)
            set_cell(ws, row, 3, model)
            set_cell(ws, row, 4, f"{rate:.1%}" if rate is not None else "-")
            set_cell(ws, row, 5, f"{cnt}/{total}")
            set_cell(ws, row, 6, concl, GREEN_FONT if concl == "go" else (RED_FONT if concl == "no_go" else None))
            row += 1
    row += 1
    set_cell(ws, row, 2, "测试用例清单", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["用例ID", "轴", "场景", "类型", "状态"]):
        set_cell(ws, row, 2 + i, h, LABEL_FONT)
    row += 1
    for cid, axis, scene, typ, crit, ds_id, prefixes in CASES:
        status = "已实施" if ds_id is not None else "功能已实现(内建)"
        set_cell(ws, row, 2, cid)
        set_cell(ws, row, 3, axis)
        set_cell(ws, row, 4, scene)
        set_cell(ws, row, 5, typ)
        set_cell(ws, row, 6, status)
        row += 1


def make_case_sheet(ws, case, case_results):
    cid, axis, scene, typ, crit, ds_id, prefixes = case
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 100
    set_cell(ws, 1, 1, f"{cid}  {scene}", TITLE_FONT)
    set_cell(ws, 2, 1, "基本信息", HEADER_FONT, HEADER_FILL)
    set_cell(ws, 2, 2, "", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [
        ("比较轴", axis),
        ("任务类型", typ),
        ("合格判定", crit),
        ("实施状态", "已实施" if ds_id is not None else "功能已实现(内建)"),
    ]:
        set_cell(ws, row, 1, k, LABEL_FONT)
        set_cell(ws, row, 2, v)
        row += 1
    row += 1
    set_cell(ws, row, 1, "执行结果（3 模型）", HEADER_FONT, HEADER_FILL)
    set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
    row += 1
    cr = case_results.get(cid, {})
    if not cr:
        set_cell(ws, row, 1, "结果")
        set_cell(ws, row, 2, "（无结果数据）")
        row += 1
    for model in sorted(cr.keys()):
        m = cr[model]
        rate = m["success"] / m["total"] if m["total"] else 0.0
        fm_txt = "、".join(f"{k}×{v}" for k, v in m["fail_modes"].items()) or "无"
        set_cell(ws, row, 1, model)
        set_cell(ws, row, 2, f"成功 {m['success']}/{m['total']}（{rate:.1%}） | 失败 {m['fail']} | 失败模式：{fm_txt}",
                 GREEN_FONT if rate >= 0.7 else (RED_FONT if rate < 0.5 else None))
        row += 1
    row += 1
    set_cell(ws, row, 1, "判定基准")
    set_cell(ws, row, 2, f"合格判定：{crit}。说明：repeats=1 冒烟，非正式验证（正式需 repeats≥3）。")
    row += 1


def make_logs_sheet(ws, evals):
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 16
    ws.column_dimensions["F"].width = 10
    set_cell(ws, 1, 1, "执行日志（runs.jsonl 汇总）", TITLE_FONT)
    row = 2
    for i, h in enumerate(["轴", "模型", "任务", "状态", "失败模式", "steps"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    axis_names = {2: "轴1", 3: "轴2", 4: "轴3", 5: "轴4", 6: "轴5", 7: "轴6", 8: "S07"}
    for ds_id, ev in sorted(evals.items()):
        result = ev.result or {}
        for it in result.get("items", []):
            st = it.get("status")
            set_cell(ws, row, 1, axis_names.get(ds_id, str(ds_id)))
            set_cell(ws, row, 2, it.get("model"))
            set_cell(ws, row, 3, it.get("task_id") or it.get("qid"))
            set_cell(ws, row, 4, st, GREEN_FONT if st == "success" else RED_FONT)
            set_cell(ws, row, 5, it.get("fail_mode") or "-")
            set_cell(ws, row, 6, it.get("steps"))
            row += 1


def make_failmode_sheet(ws):
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 60
    set_cell(ws, 1, 1, "失败模式说明", TITLE_FONT)
    row = 2
    for i, h in enumerate(["失败模式", "含义"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for k, v in FAIL_MODE_DESC.items():
        set_cell(ws, row, 1, k)
        set_cell(ws, row, 2, v)
        row += 1


def main():
    summary, evals, datasets, items = load_data()
    case_results = build_case_results(items, datasets)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "01_テストケース"
    make_summary_sheet(ws, summary)
    wb.create_sheet("执行日志")
    make_logs_sheet(wb["执行日志"], evals)
    wb.create_sheet("失败模式说明")
    make_failmode_sheet(wb["失败模式说明"])
    for case in CASES:
        ws2 = wb.create_sheet(case[0])
        make_case_sheet(ws2, case, case_results)
    wb.save(OUT)
    print("已生成:", OUT, os.path.getsize(OUT), "bytes,", len(CASES) + 3, "个 sheet")


if __name__ == "__main__":
    main()
