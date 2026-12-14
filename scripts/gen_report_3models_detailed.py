# -*- coding: utf-8 -*-
"""生成详细版 3 模型测试用例实施报告 xlsx（含每个 case 的实施过程）。

每个 case sheet 包含：
- 基本信息
- 输入数据准备（任务 prompt / 参考文件 / 工作目录 / 命令 / verify）
- 执行结果（3 模型）
- 分模型实施过程：任务 / 状态 / 输入数据准备 / 操作步骤 / 实施结果物 / 实施Log摘要 / 完整日志
- 操作步骤截图（执行时间线自动渲染，CLI 任务无人工屏幕截图）
"""
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.abspath(os.path.join(HERE, "..", "console", "backend"))
DOCS = os.path.abspath(os.path.join(HERE, "..", "docs"))
sys.path.insert(0, BACKEND)
os.chdir(BACKEND)

SUMMARY_JSON = os.environ.get("REPORT_SUMMARY_JSON") or os.path.join(BACKEND, "evidence", "run_all_3models_v2_summary.json")
OUT = os.environ.get("REPORT_OUT") or os.path.join(DOCS, "测试用例实施报告_3模型.xlsx")
ASSET_DIR = os.path.join(DOCS, "report_assets")
SHOT_DIR = os.path.join(ASSET_DIR, "shots")
LOG_DIR = os.path.join(ASSET_DIR, "logs")
os.makedirs(SHOT_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

MODELS = ["deepseek-r1:14b", "qwen2.5:14b", "deepseek-v4-pro"]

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
    ("G-01", "轴3 世代", "最新版 vs 旧版", "knowledge", "新版成功率提升 ≥5pt 或成本下降 ≥20%", 4,
     ["R-01", "R-02", "X-01", "X-02", "C-01", "C-02", "TO-01", "TO-02"]),
    ("G-02", "轴3 世代", "迁移兼容性", "reasoning", "成功率下降 ≤10pt 视为可平滑迁移", 4, ["G-02-"]),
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
    ("S07", "S07 可行性", "可行性验证（F01~F10）", "feasibility", "成功率 ≥80% 判 Go", 8, ["F-"]),
]

MAX_PREP_TASKS = 20     # 输入数据准备表最多展示的任务数
MAX_DETAIL_TASKS = 12   # 分模型实施过程/截图最多展示的任务数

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
LINK_FONT = Font(color="1D4ED8", underline="single", size=9)


def set_cell(ws, row, col, value, font=None, fill=None, wrap=True):
    c = ws.cell(row=row, column=col, value=value)
    c.alignment = Alignment(vertical="top", wrap_text=wrap)
    if font:
        c.font = font
    if fill:
        c.fill = fill
    return c


def short(s, n):
    s = "" if s is None else str(s)
    s = s.strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def safe_name(s):
    return re.sub(r"[^0-9A-Za-z_.-]+", "_", str(s))[:80]


def match_case(dataset_id, task_id):
    for cid, axis, scene, typ, crit, ds_id, prefixes in CASES:
        if ds_id != dataset_id:
            continue
        if prefixes is None:
            if task_id in ("P-02", "P-03"):
                continue
            return cid
        for p in prefixes:
            if p.endswith("-") and task_id.startswith(p):
                return cid
            if task_id == p:
                return cid
    return None


# ---------------- 数据加载 ----------------

def load_data():
    with open(SUMMARY_JSON, encoding="utf-8") as f:
        summary = json.load(f)
    from app.db import SessionLocal
    from app.models import Evaluation, Dataset
    db = SessionLocal()
    eval_ids = [s.get("evaluation_id") for s in summary if s.get("evaluation_id")]
    evals = {e.dataset_id: e for e in db.query(Evaluation).filter(Evaluation.id.in_(eval_ids)).all()} if eval_ids else {}
    datasets = {d.id: d for d in db.query(Dataset).filter(Dataset.type == "task").all()}
    items = {}
    for ds_id, ev in evals.items():
        result = ev.result or {}
        for it in result.get("items", []):
            tid = it.get("task_id") or it.get("qid")
            items[(ds_id, tid, it.get("model"))] = it
    db.close()
    return summary, evals, datasets, items


# ---------------- 过程抽取 ----------------

def tool_desc(tool, inp):
    inp = inp or {}
    if tool == "bash":
        cmd = inp.get("command") or ""
        return short(str(cmd).replace("\n", " ; "), 150)
    if tool in ("read", "write", "edit", "filesystem_read_file", "filesystem_write_file"):
        fp = inp.get("filePath") or inp.get("path") or ""
        base = os.path.basename(str(fp).replace("\\", "/"))
        if tool == "edit":
            return f"编辑 {base}: {short(inp.get('oldString'), 50)} → {short(inp.get('newString'), 50)}"
        return f"{'写入' if tool == 'write' else '读取'} {base}"
    if tool == "filesystem_directory_tree":
        return "列目录 " + short(inp.get("path"), 80)
    title = inp.get("title") or ""
    return short(title or json.dumps(inp, ensure_ascii=False), 140)


def extract_steps(item, task):
    run = (item.get("runs") or [{}])[0]
    steps = []
    if task.get("command"):
        out = run.get("output") or ""
        for line in out.splitlines():
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            part = obj.get("part") if isinstance(obj.get("part"), dict) else {}
            ptype = part.get("type") or obj.get("type")
            if ptype in ("tool", "tool_use"):
                tool = part.get("tool") or "tool"
                st = part.get("state") if isinstance(part.get("state"), dict) else {}
                steps.append(f"{tool}: {tool_desc(tool, st.get('input'))}")
            elif ptype in ("text", "final"):
                t = (part.get("text") or obj.get("text") or "").strip()
                if t:
                    steps.append("模型: " + short(t.replace("\n", " "), 120))
        if task.get("verify"):
            steps.append("校验: " + " ".join(map(str, task["verify"])))
        if not steps:
            steps = ["执行命令: " + short(" ".join(map(str, task.get("command") or [])), 140)]
        return steps

    if task.get("type") == "concurrency":
        levels = task.get("concurrency_levels") or [1, 2, 4]
        per = task.get("requests_per_level") or 10
        return [
            f"并发级别 {levels}，每个级别 {per} 次请求",
            "统计 p95 延迟 / 错误率",
            "按阈值判定（p95、错误率）",
        ]

    if task.get("files"):
        steps.append("读取并注入参考文件: " + short(", ".join(task["files"]), 180))
    steps.append(f"调用模型 {item.get('model')} 生成回答")
    exp = task.get("expected")
    if exp:
        steps.append("按判定要点自动校验: " + short(json.dumps(exp, ensure_ascii=False), 140))
    else:
        steps.append("按任务类型记录结果（人工评审项除外）")
    return steps


def input_prep(task):
    parts = []
    if task.get("prompt"):
        parts.append("任务: " + short(task["prompt"].replace("\n", " "), 220))
    if task.get("files"):
        parts.append("参考文件: " + ", ".join(map(str, task["files"])))
    if task.get("cwd"):
        parts.append("工作目录: " + str(task["cwd"]))
    if task.get("command"):
        parts.append("命令: " + " ".join(map(str, task["command"])))
    if task.get("verify"):
        vc = " ".join(map(str, task["verify"]))
        if vc.split(" ", 1)[0].lower() in ("python", "python3", "python.exe", "python3.exe"):
            vc += "（执行时自动解析为可用 Python 解释器）"
        parts.append("校验命令: " + vc)
    if task.get("expected"):
        parts.append("判定要点: " + short(json.dumps(task["expected"], ensure_ascii=False), 160))
    if task.get("files") and not task.get("command"):
        parts.append("数据准备: 由 _inject_files 读取 DATA_ROOT 下文件并拼入 prompt")
    if task.get("command"):
        parts.append("数据准备: 任务开始前 git checkout 复位基准仓库")
    return "\n".join(parts)


def result_artifact(item, task):
    run = (item.get("runs") or [{}])[0]
    d = run.get("detail") or ""
    idx = d.find("[verify]")
    if idx >= 0:
        return "verify: " + short(d[idx + 8: idx + 8 + 320].replace("\n", " "), 320)
    if task.get("type") == "concurrency":
        return "压测结果: " + short(d or item.get("answer"), 320)
    if task.get("expected"):
        return f"{short(d, 60)}｜答案: " + short(run.get("answer") or item.get("answer"), 260)
    return "输出: " + short(run.get("answer") or item.get("answer"), 320)


def log_excerpt(item):
    run = (item.get("runs") or [{}])[0]
    d = run.get("detail") or ""
    lines = []
    for l in d.splitlines():
        ls = l.strip()
        if not ls:
            continue
        if ls.startswith("{") or ls.startswith("[oh-my-aura]"):
            continue
        lines.append(l)
    txt = "\n".join(lines)
    if not txt:
        txt = run.get("answer") or item.get("answer") or ""
    return short(txt, 700)


def write_full_log(cid, model, task_id, item, task):
    run = (item.get("runs") or [{}])[0]
    fn = safe_name(f"{cid}_{model}_{task_id}") + ".txt"
    path = os.path.join(LOG_DIR, fn)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"case={cid} model={model} task={task_id}\n")
        f.write(f"status={item.get('status')} fail_mode={item.get('fail_mode')} steps={item.get('steps')}\n")
        f.write(f"e2e_ms={item.get('e2e_ms')} tokens_in={item.get('tokens_in')} tokens_out={item.get('tokens_out')}\n")
        f.write("\n===== 输入数据准备 =====\n")
        f.write(input_prep(task) + "\n")
        f.write("\n===== 操作步骤 =====\n")
        for i, s in enumerate(extract_steps(item, task), 1):
            f.write(f"{i}. {s}\n")
        f.write("\n===== 实施结果物 =====\n")
        f.write(result_artifact(item, task) + "\n")
        f.write("\n===== stderr/stdout detail =====\n")
        f.write((run.get("detail") or "") + "\n")
        f.write("\n===== output (NDJSON) =====\n")
        f.write((run.get("output") or "") + "\n")
        f.write("\n===== answer =====\n")
        f.write((run.get("answer") or item.get("answer") or "") + "\n")
    return os.path.relpath(path, DOCS).replace("\\", "/")


# ---------------- 截图渲染 ----------------

def _wrap(draw, text, font, max_w):
    lines = []
    for para in (text or "").split("\n"):
        cur = ""
        for ch in para:
            if draw.textlength(cur + ch, font=font) <= max_w:
                cur += ch
            else:
                lines.append(cur)
                cur = ch
        lines.append(cur)
    return lines


def render_shot(cid, scene, model, rows):
    """把某 case/模型的执行步骤渲染成一张终端风格截图。rows: [(task_id, status, steps, result, log)]"""
    W = 1180
    pad = 20
    title_font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 22)
    head_font = ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc", 16)
    body_font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 13)

    # 先用临时 canvas 估算换行与高度
    tmp = Image.new("RGB", (W, 10))
    td = ImageDraw.Draw(tmp)
    blocks = []
    total_h = 70
    for tid, status, steps, result, log in rows:
        lines = []
        lines.append(("head", f"[{tid}]  {status}"))
        for i, s in enumerate(steps[:10], 1):
            lines.extend([("body", f"  {i}. {x}") for x in _wrap(td, s, body_font, W - 2 * pad - 30)])
        lines.append(("body", "  → 结果物: " + short(result, 220)))
        lines.append(("body", "  → 日志: " + short(log.replace("\n", " "), 220)))
        h = sum(24 if k == "head" else 20 for k, _ in lines) + 16
        blocks.append((lines, h))
        total_h += h
    H = max(240, total_h + 20)

    img = Image.new("RGB", (W, H), "#1e1e1e")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 44], fill="#2d2d2d")
    d.text((pad, 10), f"{cid} · {scene} · {model} · 执行步骤截图（自动渲染）", font=title_font, fill="#e5e7eb")

    y = 58
    for tid, status, steps, result, log in rows:
        status_color = "#4ade80" if status.startswith("success") else "#f87171"
        d.text((pad, y), f"[{tid}]", font=head_font, fill="#93c5fd")
        d.text((pad + 110, y), status, font=head_font, fill=status_color)
        y += 26
        for i, s in enumerate(steps[:10], 1):
            for line in _wrap(d, f"{i}. {s}", body_font, W - 2 * pad - 30):
                d.text((pad + 16, y), line, font=body_font, fill="#d4d4d4")
                y += 20
        for line in _wrap(d, "→ 结果物: " + short(result, 220), body_font, W - 2 * pad - 30):
            d.text((pad + 16, y), line, font=body_font, fill="#fbbf24")
            y += 20
        for line in _wrap(d, "→ 日志: " + short(log.replace("\n", " "), 220), body_font, W - 2 * pad - 30):
            d.text((pad + 16, y), line, font=body_font, fill="#a3a3a3")
            y += 20
        d.line([pad, y + 6, W - pad, y + 6], fill="#3f3f46")
        y += 16

    fn = safe_name(f"{cid}_{model}") + ".png"
    out = os.path.join(SHOT_DIR, fn)
    img.save(out)
    return out, W, H


# ---------------- Excel 构建 ----------------

def make_summary_sheet(ws, summary, case_results):
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 20
    for col in ("C", "D", "E", "F"):
        ws.column_dimensions[col].width = 18
    set_cell(ws, 1, 2, "测试用例实施报告（3 模型对比 · 详细实施过程版）", TITLE_FONT)
    set_cell(ws, 2, 2, "执行摘要", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [
        ("执行范围", "6 条比较轴 + S07 可行性，共 7 个验证集；deepseek-r1:14b + qwen2.5:14b + deepseek-v4-pro。"),
        ("执行方式", "Web 控制台「模型评测」，任务型判定，repeats=1 冒烟。"),
        ("判定阈值", "Go ≥ 0.8，条件付 Go ≥ 0.7，其余 No-Go。"),
        ("统计口径", "仅自动判定结果；人工评审（needs_review）不计入成功率分母。"),
        ("过程记录", "每个 case sheet 含：输入数据准备、操作步骤、实施结果物、实施 Log、操作步骤截图（自动渲染）。"),
        ("证据", "evidence/eval_25~31（runs.jsonl / manifest.json / summary.md）。"),
    ]:
        set_cell(ws, row, 2, k, LABEL_FONT)
        set_cell(ws, row, 3, v)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
        row += 1
    row += 1
    set_cell(ws, row, 2, "逐轴成功率（3 模型）", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["轴", "模型", "成功率", "成功/总数", "判定"]):
        set_cell(ws, row, 2 + i, h, LABEL_FONT)
    row += 1
    for axis_entry in summary:
        for r in axis_entry.get("ranking", []):
            concl = r.get("judgment", {}).get("conclusion")
            set_cell(ws, row, 2, axis_entry["axis"])
            set_cell(ws, row, 3, r.get("model"))
            set_cell(ws, row, 4, f"{r.get('success_rate', 0) * 100:.1f}%")
            set_cell(ws, row, 5, f"{r.get('success_count')}/{r.get('total')}")
            set_cell(ws, row, 6, concl, GREEN_FONT if concl == "go" else (RED_FONT if concl == "no_go" else None))
            row += 1
    row += 1
    set_cell(ws, row, 2, "测试用例清单", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["用例ID", "轴", "场景", "类型", "状态"]):
        set_cell(ws, row, 2 + i, h, LABEL_FONT)
    row += 1
    for cid, axis, scene, typ, crit, ds_id, prefixes in CASES:
        set_cell(ws, row, 2, cid)
        set_cell(ws, row, 3, axis)
        set_cell(ws, row, 4, scene)
        set_cell(ws, row, 5, typ)
        set_cell(ws, row, 6, "已实施" if ds_id is not None else "功能已实现(内建)")
        row += 1


def make_case_sheet(ws, case, tasks, model_items, evals):
    cid, axis, scene, typ, crit, ds_id, prefixes = case
    widths = {"A": 16, "B": 30, "C": 46, "D": 56, "E": 44, "F": 44, "G": 30}
    for k, v in widths.items():
        ws.column_dimensions[k].width = v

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

    if ds_id is None:
        set_cell(ws, row, 1, "说明")
        set_cell(ws, row, 2, "该用例为内建/共通检查项，无独立任务级实施记录。")
        return
    if not tasks:
        set_cell(ws, row, 1, "说明")
        set_cell(ws, row, 2, "该验证集未包含此用例的任务（未实施 / 无数据）。")
        return

    ev = evals.get(ds_id)
    prep_tasks = tasks[:MAX_PREP_TASKS]
    set_cell(ws, row, 1, f"输入数据准备（共 {len(tasks)} 个任务）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["任务ID", "类型/难度", "输入数据准备", "执行方式"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for task in prep_tasks:
        set_cell(ws, row, 1, task.get("id"))
        set_cell(ws, row, 2, f"{task.get('type')} / {task.get('difficulty')}")
        set_cell(ws, row, 3, input_prep(task))
        mode = "命令式 harness" if task.get("command") else ("并发压测" if task.get("type") == "concurrency" else "模型直连生成 + 自动判定")
        set_cell(ws, row, 4, mode)
        ws.row_dimensions[row].height = max(30, min(140, len(input_prep(task)) // 2))
        row += 1
    if len(tasks) > len(prep_tasks):
        set_cell(ws, row, 1, "注")
        set_cell(ws, row, 2, f"输入数据准备仅展示前 {len(prep_tasks)} 个任务；其余任务见「执行日志」sheet。")
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        row += 1
    row += 1

    set_cell(ws, row, 1, "执行结果（3 模型）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["模型", "成功/总数", "成功率", "失败模式"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for model in MODELS:
        its = [model_items.get((ds_id, t.get("id"), model)) for t in tasks]
        its = [x for x in its if x]
        if not its:
            continue
        auto = [x for x in its if x.get("status") in ("success", "fail")]
        ok = sum(1 for x in auto if x.get("status") == "success")
        fm = {}
        for x in auto:
            if x.get("status") != "success":
                k = x.get("fail_mode") or "other"
                fm[k] = fm.get(k, 0) + 1
        rate = ok / len(auto) if auto else 0.0
        set_cell(ws, row, 1, model)
        set_cell(ws, row, 2, f"{ok}/{len(auto)}" + (f"（人工评审 {len(its) - len(auto)}）" if len(its) > len(auto) else ""))
        set_cell(ws, row, 3, f"{rate * 100:.1f}%", GREEN_FONT if rate >= 0.7 else (RED_FONT if rate < 0.5 else None))
        set_cell(ws, row, 4, "、".join(f"{k}×{v}" for k, v in fm.items()) or "无")
        row += 1
    row += 1

    set_cell(ws, row, 1, "实施过程说明", LABEL_FONT)
    set_cell(ws, row, 2, "下面按模型给出逐任务的输入准备、操作步骤、结果物、日志；最后一图为执行时间线自动渲染截图（CLI 任务无人工屏幕截图）。")
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
    row += 2

    for model in MODELS:
        its_all = [(t, model_items.get((ds_id, t.get("id"), model))) for t in tasks]
        its_all = [(t, it) for t, it in its_all if it]
        if not its_all:
            continue
        its = its_all[:MAX_DETAIL_TASKS]
        set_cell(ws, row, 1, f"实施过程 — {model}（共 {len(its_all)} 个任务，展示 {len(its)} 个）", HEADER_FONT, HEADER_FILL)
        for c in range(2, 8):
            set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
        row += 1
        for i, h in enumerate(["任务ID", "状态 / 失败模式", "输入数据准备", "操作步骤", "实施结果物", "实施Log摘要", "完整日志"]):
            set_cell(ws, row, 1 + i, h, LABEL_FONT)
        row += 1

        shot_rows = []
        for task, it in its:
            steps = extract_steps(it, task)
            res = result_artifact(it, task)
            logx = log_excerpt(it)
            logrel = write_full_log(cid, model, task.get("id"), it, task)
            status = it.get("status") or "-"
            if status == "needs_review":
                status_txt = "needs_review（人工评审，不计入成功率）"
                stfont = None
            elif status == "success":
                status_txt = "success"
                stfont = GREEN_FONT
            else:
                status_txt = f"fail / {it.get('fail_mode') or 'other'}"
                stfont = RED_FONT
            set_cell(ws, row, 1, task.get("id"))
            set_cell(ws, row, 2, status_txt, stfont)
            set_cell(ws, row, 3, input_prep(task))
            set_cell(ws, row, 4, "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
            set_cell(ws, row, 5, res)
            set_cell(ws, row, 6, logx)
            lc = set_cell(ws, row, 7, logrel, LINK_FONT)
            try:
                lc.hyperlink = os.path.join(DOCS, logrel)
            except Exception:
                pass
            # 行高估算
            longest = max(len(input_prep(task)) / 22, len("\n".join(steps)) / 26, len(res) / 20, len(logx) / 22)
            ws.row_dimensions[row].height = max(30, min(150, int(longest * 15) + 20))
            row += 1
            shot_rows.append((task.get("id"), status_txt, steps, res, logx))

        if len(its_all) > len(its):
            set_cell(ws, row, 1, "注")
            set_cell(ws, row, 2, f"详细过程仅展示前 {len(its)} 个任务；其余 {len(its_all) - len(its)} 个任务见「执行日志」sheet 与 evidence 日志。")
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
            row += 1
        row += 1
        set_cell(ws, row, 1, "操作步骤截图（自动渲染）", LABEL_FONT)
        row += 1
        png, w, h = render_shot(cid, scene, model, shot_rows[:8])
        try:
            img = XLImage(png)
            scale = 0.78
            img.width = int(w * scale)
            img.height = int(h * scale)
            ws.add_image(img, f"A{row}")
            # 图片以像素浮层显示；按更保守的 12px/行预留空间，避免覆盖下一个模型区块
            row += int(img.height / 12) + 4
        except Exception as e:  # noqa: BLE001
            set_cell(ws, row, 1, f"截图生成失败: {e}")
            row += 2
        if len(shot_rows) > 8:
            set_cell(ws, row, 1, f"注：截图仅展示前 8 个任务，其余任务见上方表格与完整日志。")
            row += 2
        row += 1


def make_logs_sheet(ws, evals):
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 26
    ws.column_dimensions["F"].width = 10
    ws.column_dimensions["G"].width = 12
    set_cell(ws, 1, 1, "执行日志（runs.jsonl 汇总）", TITLE_FONT)
    row = 2
    for i, h in enumerate(["轴", "模型", "任务", "状态", "失败模式", "steps", "耗时(ms)"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    axis_names = {2: "轴1", 3: "轴2", 4: "轴3", 5: "轴4", 6: "轴5", 7: "轴6", 8: "S07"}
    for ds_id, ev in sorted(evals.items()):
        for it in (ev.result or {}).get("items", []):
            st = it.get("status")
            set_cell(ws, row, 1, axis_names.get(ds_id, str(ds_id)))
            set_cell(ws, row, 2, it.get("model"))
            set_cell(ws, row, 3, it.get("task_id") or it.get("qid"))
            set_cell(ws, row, 4, st, GREEN_FONT if st == "success" else (RED_FONT if st == "fail" else None))
            set_cell(ws, row, 5, it.get("fail_mode") or "-")
            set_cell(ws, row, 6, it.get("steps"))
            set_cell(ws, row, 7, it.get("e2e_ms"))
            row += 1


def make_failmode_sheet(ws):
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 70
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
    tasks_by_ds = {did: (ds.tasks or []) for did, ds in datasets.items()}

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "01_テストケース"
    make_summary_sheet(ws, summary, {})
    wb.create_sheet("执行日志")
    make_logs_sheet(wb["执行日志"], evals)
    wb.create_sheet("失败模式说明")
    make_failmode_sheet(wb["失败模式说明"])

    for case in CASES:
        cid, axis, scene, typ, crit, ds_id, prefixes = case
        tasks = []
        if ds_id is not None:
            tasks = [t for t in tasks_by_ds.get(ds_id, []) if match_case(ds_id, t.get("id")) == cid]
        ws2 = wb.create_sheet(cid)
        make_case_sheet(ws2, case, tasks, items, evals)

    wb.save(OUT)
    print("已生成:", OUT, os.path.getsize(OUT), "bytes,", len(CASES) + 3, "个 sheet")
    print("截图目录:", SHOT_DIR)
    print("日志目录:", LOG_DIR)


if __name__ == "__main__":
    main()
