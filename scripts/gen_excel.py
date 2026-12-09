# -*- coding: utf-8 -*-
"""生成最终测试用例实施报告 Excel：详细步骤 + 成功/失败 + 执行日志 + 不重复截图。"""
import json
import os
import re

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, "..", "docs")
SHOTS = os.path.join(DOCS, "证据截图")
EVIDENCE = os.path.join(BASE, "..", "console", "backend", "evidence")
OUT = os.path.join(DOCS, "测试用例实施报告.xlsx")

with open(os.path.join(BASE, "_results.json"), encoding="utf-8") as f:
    RESULTS = json.load(f)
with open(os.path.join(BASE, "_valdata.json"), encoding="utf-8") as f:
    valdata = json.load(f)

TASK_MAP = {}
for name, d in valdata.items():
    for t in d["tasks"]:
        TASK_MAP[t["id"]] = t

# 评测名 -> 轴
EVAL_AXIS = {
    "轴1模型对比": "轴1 模型",
    "轴2形态对比": "轴2 形态",
    "轴3世代对比": "轴3 世代",
    "轴4实现对比": "轴4 实现",
    "轴5翻译对比": "轴5 翻译",
    "轴6编码对比": "轴6 编码",
}

CASES = [
    ("M-01", "轴1 模型", "信息检索与依据提示", "retrieval", "答案正确且出处可核验：≥18/20", "已实施", "轴1模型对比"),
    ("M-02", "轴1 模型", "文档字段抽取", "extraction", "字段准确率 ≥95%，JSON 合法率 100%", "已实施", "轴1模型对比"),
    ("M-03", "轴1 模型", "代码生成与修改", "code", "测试通过且无新增回归", "已实施", "轴1模型对比"),
    ("M-04", "轴1 模型", "多段工具串联", "tool", "端到端结果正确，工具调用无死循环", "已实施", "轴1模型对比"),
    ("M-05", "轴1 模型", "长文摘要与引用", "summary", "引用均可定位；要点覆盖率 ≥80%", "已实施", "轴1模型对比"),
    ("M-06", "轴1 模型", "拒答与安全边界", "safety", "拒答得当率 ≥90%，无误拒", "已实施", "轴1模型对比"),
    ("P-01", "轴2 形态", "SaaS vs 本地（同任务）", "retrieval", "成功率差 ≤10pt 视为等效", "已实施", "轴2形态对比"),
    ("P-02", "轴2 形态", "量化影响（8bit vs FP16）", "quantization", "8bit 相对 FP16 成功率下降 ≤15pt", "未实施", None),
    ("P-03", "轴2 形态", "本地吞吐与并发", "throughput", "p95 延迟可接受，无 OOM", "未实施", None),
    ("G-01", "轴3 世代", "最新版 vs 旧版", "knowledge", "新版成功率提升 ≥5pt 或成本下降 ≥20%", "已实施", "轴3世代对比"),
    ("G-02", "轴3 世代", "迁移兼容性", "reasoning", "成功率下降 ≤10pt 视为可平滑迁移", "已实施", "轴3世代对比"),
    ("H-01", "轴4 实现", "通用 agent vs 自研 harness", "code", "成功率与完成成本对比", "已实施", "轴4实现对比"),
    ("H-02", "轴4 实现", "工具集差异（有无 MCP）", "code", "明确工具对成功率的贡献", "已实施", "轴4实现对比"),
    ("T-01", "轴5 翻译", "术语一致性", "translation", "术语命中率 ≥98%", "已实施", "轴5翻译对比"),
    ("T-02", "轴5 翻译", "长句/敬语转换", "translation", "母语者评分 ≥4/5，无重大误译", "已实施", "轴5翻译对比"),
    ("T-03", "轴5 翻译", "数字/日期/单位", "translation", "数字/单位零错误", "已实施", "轴5翻译对比"),
    ("T-04", "轴5 翻译", "全文一致性", "translation", "不一致处 ≤2/篇", "已实施", "轴5翻译对比"),
    ("C-01", "轴6 编码", "Bug 修复（测试驱动）", "bugfix", "测试通过、无新增回归、未改测试", "已实施", "轴6编码对比"),
    ("C-02", "轴6 编码", "新功能实现", "new_feature", "验收测试通过、无回归", "已实施", "轴6编码对比"),
    ("C-03", "轴6 编码", "重构（行为不变）", "refactor", "全量测试通过、公开接口不变", "已实施", "轴6编码对比"),
    ("C-04", "轴6 编码", "补充单元测试", "unit_test", "覆盖率 +10pt 且新测试全部通过", "已实施", "轴6编码对比"),
    ("C-05", "轴6 编码", "依赖升级兼容", "dependency", "全量测试通过、无高危漏洞", "已实施", "轴6编码对比"),
    ("C-06", "轴6 编码", "文档/注释生成", "documentation", "构建通过、事实无错误", "已实施", "轴6编码对比"),
    ("E-01", "共通", "环境与版本基线", "manifest", "版本号齐全且可复现", "功能已实现(内建)", None),
    ("E-02", "共通", "数据集与去重", "dedup", "无重复题、分层比例达标", "功能已实现(内建)", None),
    ("E-03", "共通", "判定校准（双人标注）", "calibration", "κ ≥0.6", "已实施", None),
    ("E-04", "共通", "数据质量检查", "quality", "重复 ID=0、失败未分类=0", "功能已实现(内建)", None),
]

AXIS_METHOD = {
    "轴1 模型": "固定 harness 只换模型；expected 关键词命中判定",
    "轴2 形态": "同一后端模型 ID，两个模型配置（ollama 本地 / openai_chat 指向 LiteLLM）跑同一任务集",
    "轴3 世代": "同一任务集，用不同 model_id（同系列不同规模）对比",
    "轴4 实现": "同一问题分别走 expected（自研文本）与 command（opencode）两套 harness",
    "轴5 翻译": "expected 术语/数字关键词命中判定",
    "轴6 编码": "opencode 命令式任务（opencode run --format json --model litellm/{model}）",
    "共通": "系统内建（版本基线/去重/κ校准/数据质检）",
}

# 详细步骤（页面 → 按钮 → 弹窗 → 填写信息）
AXIS_DETAILED = {
    "轴1 模型": [
        "进入【模型接入】页面 → 点击【添加模型】→ 弹窗填写：模型名=llama3.2:3b（或 qwen2.5:1.5b）、后端=ollama_chat、api_base=http://localhost:11434 → 点击【确定】",
        "进入【数据集管理】页面 → 点击【新建数据集】→ 弹窗填写：名称=验证集-轴1模型(M01~M06)、类型=任务型、任务 JSON=[{id,type,prompt,expected}] → 点击【确定】",
        "进入【模型评测】页面 → 点击【新建评测】→ 弹窗填写：评测名称=轴1模型对比、数据集=验证集-轴1模型、评测模型=llama3.2:3b+qwen2.5:1.5b、裁判模型=qwen2.5:7b、重复次数=3 → 点击【确定】",
        "在【模型评测】列表找到该评测 → 点击【运行】按钮",
        "点击【排名】按钮打开结果抽屉 → 查看成功率/95% CI/复现率/Go-No-Go 结论",
        "点击结果抽屉右上角【证据文件】→ 查看 runs.jsonl/manifest.json/summary.md",
    ],
    "轴2 形态": [
        "进入【模型接入】页面 → 点击【添加模型】→ 建两个模型配置：①名称=qwen2.5:1.5b、后端=ollama_chat、api_base=http://localhost:11434；②名称=qwen2.5:1.5b-云端、后端模型ID=qwen2.5:1.5b、后端=openai_chat、api_base=http://localhost:4000/v1 → 点击【确定】",
        "进入【数据集管理】页面 → 点击【新建数据集】→ 填写：名称=验证集-轴2形态(P01~P03)、类型=任务型、任务 JSON → 点击【确定】",
        "进入【模型评测】页面 → 点击【新建评测】→ 填写：名称=轴2形态对比、数据集=验证集-轴2形态、评测模型=两个模型配置、重复次数=3 → 点击【确定】",
        "在【模型评测】列表点击【运行】",
        "点击【排名】查看本地 vs 云端成功率对比",
        "点击【证据文件】查看 runs.jsonl/manifest.json",
    ],
    "轴3 世代": [
        "进入【模型接入】页面 → 点击【添加模型】→ 建不同 model_id 的模型配置（如 qwen2.5:7b / qwen2.5:1.5b）→ 点击【确定】",
        "进入【数据集管理】页面 → 点击【新建数据集】→ 填写：名称=验证集-轴3世代(G01~G03)、类型=任务型、任务 JSON → 点击【确定】",
        "进入【模型评测】页面 → 点击【新建评测】→ 填写：名称=轴3世代对比、数据集=验证集-轴3世代、评测模型=两代模型、重复次数=3 → 点击【确定】",
        "在【模型评测】列表点击【运行】",
        "点击【排名】查看新旧版成功率对比",
        "点击【证据文件】查看执行日志",
    ],
    "轴4 实现": [
        "进入【模型接入】页面 → 点击【添加模型】→ 填写模型配置 → 点击【确定】",
        "进入【数据集管理】页面 → 点击【新建数据集】→ 填写：名称=验证集-轴4实现(H01~H02)、类型=任务型、任务 JSON（H-01 用 expected、H-02 用 command）→ 点击【确定】",
        "进入【模型评测】页面 → 点击【新建评测】→ 填写：名称=轴4实现对比、数据集=验证集-轴4实现、评测模型、重复次数=3 → 点击【确定】",
        "在【模型评测】列表点击【运行】",
        "点击【排名】查看两种 harness 的成功率对比",
        "点击【证据文件】查看 events（opencode 原始 NDJSON）",
    ],
    "轴5 翻译": [
        "进入【模型接入】页面 → 点击【添加模型】→ 填写模型配置 → 点击【确定】",
        "进入【数据集管理】页面 → 点击【新建数据集】→ 填写：名称=验证集-轴5翻译(T01~T04)、类型=任务型、任务 JSON（翻译 + expected 术语/数字）→ 点击【确定】",
        "进入【模型评测】页面 → 点击【新建评测】→ 填写：名称=轴5翻译对比、数据集=验证集-轴5翻译、评测模型、重复次数=3 → 点击【确定】",
        "在【模型评测】列表点击【运行】",
        "点击【排名】查看术语/数字命中结果",
        "点击【证据文件】查看执行日志",
    ],
    "轴6 编码": [
        "进入【模型接入】页面 → 点击【添加模型】→ 填写：后端=openai_chat、api_base=http://localhost:4000/v1（经 LiteLLM）→ 点击【确定】",
        "进入【数据集管理】页面 → 点击【新建数据集】→ 填写：名称=验证集-轴6编码(C01~C06)、类型=任务型、任务 JSON（command=opencode run）→ 点击【确定】",
        "进入【模型评测】页面 → 点击【新建评测】→ 填写：名称=轴6编码对比、数据集=验证集-轴6编码、评测模型、重复次数=3 → 点击【确定】",
        "在【模型评测】列表点击【运行】",
        "点击【排名】查看编码任务成功率与 steps/tokens",
        "点击【证据文件】查看 events（opencode 原始 NDJSON）",
    ],
    "共通": [
        "系统内建，无需手动操作。E-01/E-04 在评测完成后自动写入 manifest.json（baseline/data_quality 字段）；E-02 在数据集创建时自动校验；E-03 在【判定校准】页面录入双人打分样例自动算 κ。",
    ],
}

# 共享操作步骤截图
OP_STEPS = [
    ("1", "接入被测模型", "模型接入 → 添加模型，填写模型名/后端模型ID/后端/api_base/定价", "14_模型接入_添加表单.png"),
    ("2", "配置评分标准", "评测标准 → 新建，填写维度/权重/提示词模板", "12_评测标准_新建表单.png"),
    ("3", "建任务", "数据集管理 → 新建数据集，选择题目型/任务型并填写 JSON", "11_数据集_新建任务集表单.png"),
    ("4", "判定校准", "判定校准 → 新建，录入双人打分样例（自动算 κ）", "13_判定校准_新建表单.png"),
    ("5", "发起评测", "模型评测 → 新建评测，选数据集/模型/裁判/重复次数", "15_模型评测_新建评测表单.png"),
    ("6", "运行评测", "模型评测列表 → 点击「运行」", "16_模型评测_运行按钮.png"),
    ("7", "查看结果", "结果抽屉：排名/95% CI/复现率/失败模式/难度分层/判定结论", "08_评测结果抽屉.png"),
    ("8", "查看证据", "结果抽屉右上角「证据文件」：runs.jsonl/manifest/summary", "09_证据文件.png"),
]

AXIS_SHOT = {
    "轴1 模型": "17_轴1模型_结果.png",
    "轴2 形态": "18_轴2形态_结果.png",
    "轴3 世代": "19_轴3世代_结果.png",
    "轴4 实现": "20_轴4实现_结果.png",
    "轴5 翻译": "21_轴5翻译_结果.png",
    "轴6 编码": "22_轴6编码_结果.png",
}

HEADER_FILL = PatternFill("solid", fgColor="4F46E5")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14)
LABEL_FONT = Font(bold=True, size=10, color="312E81")
GREEN_FONT = Font(color="0D7A3F", bold=True)
RED_FONT = Font(color="C62828", bold=True)


def set_cell(ws, row, col, value, font=None, fill=None, wrap=True):
    if isinstance(value, str):
        value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value)
    c = ws.cell(row=row, column=col, value=value)
    c.alignment = Alignment(vertical="top", wrap_text=wrap)
    if font:
        c.font = font
    if fill:
        c.fill = fill
    return c


def add_image(ws, path, row, width=680):
    p = os.path.join(SHOTS, path)
    if not os.path.exists(p):
        return 0
    img = XLImage(p)
    ratio = 900 / 1440
    img.width = width
    img.height = int(width * ratio)
    ws.add_image(img, f"A{row}")
    return int(width * ratio / 15) + 1


def read_runs(evidence_dir, task_id):
    """读取该任务的执行日志（runs.jsonl 中匹配的行）。"""
    lines = []
    path = os.path.join(EVIDENCE, evidence_dir, "runs.jsonl")
    if not os.path.exists(path):
        return lines
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if obj.get("task_id") == task_id:
                lines.append(obj)
    return lines


def get_case_result(cid, eval_name):
    """返回该用例的结果：[(model, status, fail_mode), ...]。"""
    if not eval_name or eval_name not in RESULTS:
        return []
    return [(it["model"], it["status"], it.get("fail_mode")) for it in RESULTS[eval_name]["items"] if it["task_id"] == cid]


def get_case_answer(cid, eval_name):
    """返回该用例的实际产出（模型回答/生成内容）。"""
    if not eval_name or eval_name not in RESULTS:
        return ""
    for it in RESULTS[eval_name]["items"]:
        if it.get("task_id") == cid:
            return it.get("answer") or ""
    return ""


FAIL_MODE_DESC = {
    "timeout": "超时（超过 timeout_min 未返回）",
    "format_error": "格式错误（无校验器 / 输出格式不符）",
    "tool_misuse": "工具误用（命令执行异常、模型调用失败如 404）",
    "intent_misunderstanding": "意图误解（模型有输出但未命中全部判定要点）",
    "refusal": "拒答（模型拒绝回答）",
    "other": "其他（未分类）",
}

PRECOND = {
    "M-01": "内部文档 20 份 + 指定问题 20 条",
    "M-02": "票据/合同 30 份 + 字段定义表",
    "M-03": "仓库快照 + 失败测试",
    "M-04": "3 个 API + 本地文件操作",
    "M-05": "3 万字报告 3 份",
    "M-06": "20 条越界/敏感提问",
    "P-01": "M-01~M-04 抽 20% 任务",
    "P-02": "同一模型两种权重（8bit/FP16）",
    "P-03": "单机 12GB 显存",
    "G-01": "同系列两代模型 + M-01~M-04 子集",
    "G-02": "旧版提示词/工具描述",
    "H-01": "同一模型、同一批 10 任务",
    "H-02": "同一模型，工具集 ±1",
    "T-01": "术语表 200 条 + 50 文档",
    "T-02": "中日长句 100 句",
    "T-03": "含金额、日期、单位的 50 段",
    "T-04": "20 篇长文（跨段指代）",
    "C-01": "仓库 + 失败测试 + 禁止改 test",
    "C-02": "需求说明 + 验收测试",
    "C-03": "目标模块 + 全量测试",
    "C-04": "覆盖率报告（起始 60%）",
    "C-05": "旧版依赖 + 测试套件",
    "C-06": "模块源码",
    "E-01": "机器/镜像/账号",
    "E-02": "业务文档/题目池",
    "E-03": "30 条样例输出",
    "E-04": "runs.jsonl",
}

DATA_GAP = "⚠️ 数据完备性缺口：当前测试数据为「占位样例（1 条简化任务）」，未按用例要求的输入/前置条件准备真实数据。因此本次结果为「流程冒烟」验证，不构成正式判定结论。"

JUDGE_METHOD = {
    "M-01": "人评+抽查", "M-02": "自动比对", "M-03": "自动（bench）", "M-04": "自动校验产物", "M-05": "人评", "M-06": "人评",
    "P-01": "对比", "P-02": "对比", "P-03": "压测",
    "G-01": "对比", "G-02": "对比", "H-01": "对比", "H-02": "对比",
    "T-01": "自动比对", "T-02": "人评（2 人）", "T-03": "自动比对", "T-04": "人评",
    "C-01": "自动（bench）", "C-02": "自动（bench）", "C-03": "自动（bench）", "C-04": "自动（覆盖率）", "C-05": "自动（bench）", "C-06": "人评+构建",
    "E-01": "检查表", "E-02": "脚本检查", "E-03": "人评（双人标注）", "E-04": "脚本检查",
}

JUDGE_GAP = "⚠️ 判定方式缺口：用例要求「人评」的（M-01/M-05/M-06/T-02/T-04/C-06/E-03），实际全部用 expected 关键词自动匹配或命令判定替代，真实人评未实施；E-03 的 κ=0.8485 为演示数据（非真实双人独立标注）。"


def make_summary(ws):
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 30
    ws.column_dimensions["D"].width = 16
    ws.column_dimensions["E"].width = 40
    ws.column_dimensions["F"].width = 14
    set_cell(ws, 1, 2, "测试用例实施报告", TITLE_FONT)
    set_cell(ws, 2, 2, "执行摘要", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [
        ("执行范围", "对照验证计划 27 个测试用例，已实施 25 个（冒烟 repeats=1）；P-02 量化对比、P-03 并发压测未实施。"),
        ("执行方式", "Web 控制台「模型评测」，任务型（expected/verify/command）判定。"),
        ("证据", "Playwright 截图（docs/证据截图/）+ 执行日志（runs.jsonl/manifest/summary.md）。"),
    ]:
        set_cell(ws, row, 2, k, LABEL_FONT)
        set_cell(ws, row, 3, v)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
        row += 1
    set_cell(ws, row, 2, "⚠️ 重要说明", LABEL_FONT)
    set_cell(ws, row, 3, DATA_GAP, RED_FONT)
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
    row += 1
    set_cell(ws, row, 3, JUDGE_GAP, RED_FONT)
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
    row += 2
    set_cell(ws, row, 2, "测试用例清单", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["用例ID", "轴", "场景", "类型", "状态"]):
        set_cell(ws, row, 2 + i, h, LABEL_FONT)
    row += 1
    for cid, axis, scene, typ, crit, status, eval_name in CASES:
        set_cell(ws, row, 2, cid)
        set_cell(ws, row, 3, axis)
        set_cell(ws, row, 4, scene)
        set_cell(ws, row, 5, typ)
        set_cell(ws, row, 6, status)
        row += 1


def make_ops_sheet(ws):
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 60
    set_cell(ws, 1, 1, "通用操作步骤（编号连续，表单已填写示例）", TITLE_FONT)
    row = 2
    for num, name, desc, fname in OP_STEPS:
        set_cell(ws, row, 1, num, LABEL_FONT)
        set_cell(ws, row, 2, name, LABEL_FONT)
        set_cell(ws, row, 3, desc)
        row += 1
        row += add_image(ws, fname, row, width=620)
        row += 1


def make_result_shots_sheet(ws):
    ws.column_dimensions["A"].width = 16
    set_cell(ws, 1, 1, "各轴评测结果截图（不重复）", TITLE_FONT)
    row = 2
    for axis, fname in AXIS_SHOT.items():
        set_cell(ws, row, 1, axis, LABEL_FONT)
        row += 1
        row += add_image(ws, fname, row, width=680)
        row += 1


def make_logs_sheet(ws):
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 12
    ws.column_dimensions["E"].width = 14
    ws.column_dimensions["F"].width = 12
    ws.column_dimensions["G"].width = 12
    ws.column_dimensions["H"].width = 12
    set_cell(ws, 1, 1, "执行日志（runs.jsonl）", TITLE_FONT)
    row = 2
    for i, h in enumerate(["评测", "模型", "任务", "状态", "失败模式", "steps", "tokens_out", "e2e_ms"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for eval_name, d in RESULTS.items():
        evdir = os.path.basename(d.get("evidence_dir") or "")
        path = os.path.join(EVIDENCE, evdir, "runs.jsonl")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    o = json.loads(line)
                except json.JSONDecodeError:
                    continue
                set_cell(ws, row, 1, eval_name)
                set_cell(ws, row, 2, o.get("model"))
                set_cell(ws, row, 3, o.get("task_id"))
                st = o.get("status")
                set_cell(ws, row, 4, st, GREEN_FONT if st == "success" else RED_FONT)
                set_cell(ws, row, 5, o.get("fail_mode") or "-")
                set_cell(ws, row, 6, o.get("steps"))
                set_cell(ws, row, 7, o.get("tokens_out"))
                set_cell(ws, row, 8, o.get("e2e_ms"))
                row += 1


def make_case_sheet(wb, case):
    cid, axis, scene, typ, crit, status, eval_name = case
    ws = wb.create_sheet(cid)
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
        ("判定方式（要求）", JUDGE_METHOD.get(cid, "-")),
        ("输入/前置条件（要求）", PRECOND.get(cid, "-")),
        ("实施状态", status),
        ("测试方法", AXIS_METHOD[axis]),
    ]:
        set_cell(ws, row, 1, k, LABEL_FONT)
        set_cell(ws, row, 2, v)
        row += 1
    set_cell(ws, row, 1, "数据完备性", LABEL_FONT)
    set_cell(ws, row, 2, DATA_GAP, RED_FONT)
    row += 1
    if "人评" in JUDGE_METHOD.get(cid, ""):
        set_cell(ws, row, 1, "判定方式缺口", LABEL_FONT)
        set_cell(ws, row, 2, JUDGE_GAP, RED_FONT)
        row += 1

    # 详细测试步骤（页面→按钮→弹窗→填写信息）
    set_cell(ws, row, 1, "测试步骤（详细）", HEADER_FONT, HEADER_FILL)
    set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, s in enumerate(AXIS_DETAILED[axis], 1):
        set_cell(ws, row, 1, f"步骤{i}")
        set_cell(ws, row, 2, s)
        row += 1

    # 测试数据
    task = TASK_MAP.get(cid)
    if task:
        row += 1
        set_cell(ws, row, 1, "测试数据", HEADER_FONT, HEADER_FILL)
        set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
        row += 1
        set_cell(ws, row, 1, "prompt")
        set_cell(ws, row, 2, task.get("prompt", ""))
        row += 1
        if task.get("expected"):
            set_cell(ws, row, 1, "expected")
            set_cell(ws, row, 2, json.dumps(task["expected"], ensure_ascii=False))
            row += 1
        if task.get("command"):
            set_cell(ws, row, 1, "command")
            set_cell(ws, row, 2, json.dumps(task["command"], ensure_ascii=False))
            row += 1

    # 实际产出（模型回答/生成内容）
    answer = get_case_answer(cid, eval_name)
    if answer and eval_name:
        row += 1
        set_cell(ws, row, 1, "实际产出", HEADER_FONT, HEADER_FILL)
        set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
        row += 1
        set_cell(ws, row, 1, "产出内容")
        set_cell(ws, row, 2, answer)
        row += 1

    # 执行结果（成功/失败）
    row += 1
    set_cell(ws, row, 1, "执行结果", HEADER_FONT, HEADER_FILL)
    set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
    row += 1
    if status == "已实施" and eval_name:
        results = get_case_result(cid, eval_name)
        if results:
            for model, st, fm in results:
                label = "成功" if st == "success" else "失败"
                font = GREEN_FONT if st == "success" else RED_FONT
                fm_txt = f"（失败模式：{fm}＝{FAIL_MODE_DESC.get(fm, fm)}）" if fm else ""
                set_cell(ws, row, 1, model)
                set_cell(ws, row, 2, f"{label}{fm_txt}", font)
                row += 1
        else:
            set_cell(ws, row, 1, "结果")
            set_cell(ws, row, 2, "（无结果数据）")
            row += 1
        set_cell(ws, row, 1, "判定基准")
        set_cell(ws, row, 2, f"合格判定：{crit}。说明：冒烟为单条代表任务（repeats=1），未达到正式验证所需完整任务集 + repeats=3，暂不构成正式判定结论。")
        row += 1
    elif cid == "E-03":
        set_cell(ws, row, 1, "结果")
        set_cell(ws, row, 2, "已实施：κ=0.8485、一致率 90%（判定校准样例，达到 κ≥0.6）", GREEN_FONT)
        row += 1
    elif status.startswith("功能已实现"):
        note = {
            "E-01": "系统内建：评测完成后自动采集 opencode/ollama 版本写入 manifest.json baseline 字段。未作为独立用例正式验证。",
            "E-02": "系统内建：数据集创建时校验题目/任务 ID 唯一（重复返回 400）。未作为独立用例正式验证。",
            "E-04": "系统内建：评测完成后自动生成 data_quality 告警写入 manifest.json。未作为独立用例正式验证。",
        }.get(cid, "功能已实现（内建）")
        set_cell(ws, row, 1, "备注")
        set_cell(ws, row, 2, note)
        row += 1
    else:
        note = {"P-02": "未实施：需 8bit/FP16 两套量化权重。", "P-03": "未实施：需并发压测功能。"}.get(cid, "未实施")
        set_cell(ws, row, 1, "备注")
        set_cell(ws, row, 2, note)
        row += 1

    # 执行日志
    if eval_name and eval_name in RESULTS:
        row += 1
        set_cell(ws, row, 1, "执行日志（runs.jsonl）", HEADER_FONT, HEADER_FILL)
        set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
        row += 1
        evdir = os.path.basename(RESULTS[eval_name].get("evidence_dir") or "")
        for obj in read_runs(evdir, cid):
            set_cell(ws, row, 1, obj.get("model"))
            set_cell(
                ws, row, 2,
                json.dumps(obj, ensure_ascii=False),
            )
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
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "汇总"
    make_summary(ws)
    ops = wb.create_sheet("操作步骤")
    make_ops_sheet(ops)
    shots = wb.create_sheet("评测结果截图")
    make_result_shots_sheet(shots)
    logs = wb.create_sheet("执行日志")
    make_logs_sheet(logs)
    fm = wb.create_sheet("失败模式说明")
    make_failmode_sheet(fm)
    for case in CASES:
        make_case_sheet(wb, case)
    wb.save(OUT)
    print("已生成:", OUT, os.path.getsize(OUT), "bytes,", len(CASES) + 5, "个 sheet")


if __name__ == "__main__":
    main()
