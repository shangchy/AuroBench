# -*- coding: utf-8 -*-
"""生成《作业进度汇报》Word 文档。"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT = r'D:\workspace\ttt\docs\14_作业进度汇报_20261203.docx'
CONTENT_W = 16.0  # cm

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.left_margin = Cm(2.5)
sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.3)


def set_font(run, name='仿宋_GB2312', size=12, bold=False, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color:
        run.font.color.rgb = color


def h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run(text), '黑体', 16, True)
    return p


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run(text), '黑体', 13, True)
    return p


def h3(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    set_font(p.add_run(text), '黑体', 11.5, True)
    return p


def para(text, size=12, bold=False, indent=True, align=None, after=6):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(after)
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    if align:
        p.alignment = align
    set_font(p.add_run(text), '仿宋_GB2312', size, bold)
    return p


def bullet(text, size=12):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Cm(0.9)
    p.paragraph_format.first_line_indent = Cm(-0.45)
    set_font(p.add_run('· ' + text), '仿宋_GB2312', size)
    return p


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd')
    sh.set(qn('w:val'), 'clear')
    sh.set(qn('w:color'), 'auto')
    sh.set(qn('w:fill'), hexcolor)
    tcPr.append(sh)


def _cell_margins(table, lr=0.12, tb=0.05):
    tblPr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for tag, v in (('left', lr), ('right', lr), ('top', tb), ('bottom', tb)):
        e = OxmlElement('w:' + tag)
        e.set(qn('w:w'), str(int(v * 567)))
        e.set(qn('w:type'), 'dxa')
        mar.append(e)
    tblPr.append(mar)


def table(headers, rows, widths, font=10.5, head_size=10.5, bold_first_col=False, align_center_cols=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    _cell_margins(t)
    # 列宽
    for i, w in enumerate(widths):
        for cell in t.columns[i].cells:
            cell.width = Cm(w)
    tblW = t._tbl.tblPr.find(qn('w:tblW'))
    if tblW is not None:
        tblW.set(qn('w:type'), 'dxa')
        tblW.set(qn('w:w'), str(int(sum(widths) / 2.54 * 1440)))
    # 表头
    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    th = OxmlElement('w:tblHeader')
    trPr.append(th)
    for i, htxt in enumerate(headers):
        c = hdr.cells[i]
        shade(c, 'EDEDED')
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.keep_with_next = True
        set_font(p.add_run(htxt), '黑体', head_size, True)
    for r in rows:
        row = t.add_row()
        rp = row._tr.get_or_add_trPr()
        rp.append(OxmlElement('w:cantSplit'))
        for i, val in enumerate(r):
            c = row.cells[i]
            c.width = Cm(widths[i])
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            if align_center_cols and i in align_center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_font(p.add_run(str(val)), '仿宋_GB2312', font, bold_first_col and i == 0)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    return t


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------- 封面 ----------------
for _ in range(3):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run('中国制模型验证项目'), '黑体', 26, True)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run('作业进度汇报'), '黑体', 26, True)
doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(p.add_run('（对照《验证计划 v1.0 验证设计追补》与《10 验证计划测试设计与执行手册》）'), '仿宋_GB2312', 12)
for _ in range(6):
    doc.add_paragraph()
for line in ['汇报日期：2026 年 12 月 3 日', '汇报范围：② 验证设计 ～ ③ 本地验证', '版本：v1.0']:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(p.add_run(line), '仿宋_GB2312', 13)
page_break()

# ---------------- 页眉页脚 ----------------
hp = sec.header.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
set_font(hp.add_run('中国制模型验证计划 v1.0｜作业进度汇报'), '仿宋_GB2312', 9)
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_font(fp.add_run('第 '), '宋体', 9)
fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE')
rr = OxmlElement('w:r'); rpr = OxmlElement('w:rPr')
sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '18'); rpr.append(sz)
rr.append(rpr); fld.append(rr); fp._p.append(fld)
set_font(fp.add_run(' 页'), '宋体', 9)

# ---------------- 一、摘要 ----------------
h1('一、结论摘要')
para('本报告以《中国製モデル検証計画 v1.0（验证设计追补）》确定的验证框架和《10 验证计划测试设计与执行手册》确定的 27 条用例、执行手顺、指标口径为基准，对照当前实际作业状况，给出进度判断、差距清单与下一步安排。')
para('截至 2026 年 12 月 3 日，项目处于计划中的 ②「验证设计」收尾与 ③「本地验证」冒烟交叉阶段；按《03 实施计划》口径，正处于阶段一（11/16–12/6）最后 3 天，里程碑 M1 评审定于 12/6。')
h3('核心判断')
bullet('平台与流程已完整跑通：Web 控制台（后端 12 个接口模块、前端 14 个页面）、LiteLLM 网关、本地 8 模型、任务型与命令型两套判定、证据链，全链路可用，后端单元测试 23 项全部通过。')
bullet('用例层面完成的是冒烟验证：27 条用例中 25 条执行，全部为 repeats=1，每条用例仅 1 条提示词；P-02（量化对比）、P-03（并发压测）未实施。')
bullet('数据层面尚未按用例要求准备：没有 20 份内部文档、30 份票据合同、50 份翻译文档、200 条术语表、带失败测试的代码仓库，现有输入为 60 字级样例文本。')
bullet('因此本次结果只能证明「比较方法可执行、判定逻辑有效、证据可追溯」，不能作为模型优劣或导入选型的结论。')
para('阶段一 WBS 五项任务的加权完成度约 76%（环境 100%、脚本评测 100%、Agent v0 100%、vLLM POC 0%、初步报告与评审 80%）；《10 手册》实验矩阵要求的 1572 次正式运行，目前完成 0 次。', bold=True)

h3('完成度总览')
table(['维度', '计划目标', '当前实际', '完成度'],
      [['文档体系', '00～13 共 14 份', '14 份全部完成（含中日双语报告）', '100%'],
       ['评测平台', '12 个功能模块', '后端 12 模块 + 前端 14 页可用', '100%'],
       ['脚本评测', '8 模型 × 8 维度 24 题', '已完成并出排名', '100%'],
       ['Agent v0', '通用 Agent 框架', 'browser-use agent 跑通', '100%'],
       ['vLLM POC', '1 个小模型预演', '无脚本、无部署产物', '0%'],
       ['用例验证', '27 条 × repeats≥3', '25 条 × repeats=1（冒烟）', '93%（条数）／0%（正式）'],
       ['测试数据', '140 任务 + 50 文档/500 句', '样例提示词，无真实语料', '0%'],
       ['判定基准', '④ 阶段冻结阈值', '仍为仮值（80%/70%）', '0%'],
       ['M1 评审材料', '初步报告 + Go/No-Go 判定', '报告已出，判定书未出', '80%']],
      [3.0, 4.4, 6.2, 2.4], align_center_cols={3})

# ---------------- 二、规划基线 ----------------
h1('二、规划基线（《验证计划 v1.0 验证设计追补》）')
h2('2.1 阶段划分与本次定位')
table(['阶段', '名称', '目标', '当前状态'],
      [['②', '验证设计', '确定评价指标与算法、比较条件、用例与证据规格、合否判定基准；此后不再变更条件', '进行中（收尾）'],
       ['③', '本地验证', '小规模模型（8bit）仅判可行性 Go/No-Go，不做性能横比', '已做冒烟，未做正式可行性判定'],
       ['④', '云端评估（单模型）', '确定单模型基准值与判定线，阈值事前固定', '未开始'],
       ['⑤', '云端评估（多模型）', '横向比较与采用判断，出结论报告', '未开始']],
      [1.4, 4.0, 8.4, 2.6], align_center_cols={0})

h2('2.2 本阶段须确定的四件事')
table(['事项', '要求', '当前状态'],
      [['评价指标与算法', '结果／过程／效率三层共 10 项指标，成功率取 3 次中位数，超时计失败不剔除', '指标已在平台与手册落地，部分统计未实现'],
       ['比较条件（控制项）', '模型版本、采样参数、努力度定义、工具与权限、上下文、环境、量化共 7 项须固定并留证', '版本留证有（manifest），努力度与量化条件未定义'],
       ['用例与证据规格', '按任务类型与难度 3:4:3 构建；每个任务留存输入、版本、工具日志、输出与评分、成本耗时 5 类证据', '用例已定义 27 条；证据链已有，但输入数据为样例'],
       ['合否判定基准', 'Go ≥80% 且成本不高于现行、无重大安全问题；条件付 Go 70–80%；No-Go <70%（暂定）', '沿用仮值，未用实测数据冻结']],
      [3.2, 8.6, 4.2])

h2('2.3 比较轴与统计要求')
para('计划设 5 个比较轴，每次实验只动 1 个轴，其余全部固定：轴1 模型（中国系 vs 美国系）、轴2 提供形态（SaaS vs 本地）、轴3 世代（新版 vs 旧版）、轴4 实现方式（通用智能体 vs 自研）、轴5 Smartrans 实务精度。')
para('统计要求：每任务至少 3 次重复（推荐 5 次），报告均值与中位数、标准差、95% 置信区间；配对检验（McNemar／Wilcoxon／Cliff\'s δ，bootstrap 2000 次）；置信区间重叠视为无显著差异；正式实验前先做 20 任务 × 3 次的预热实验，预热结果不计入正式分数。')
para('成本口径：不比 token 单价，比「每个成功任务的成本」，含失败与重试、提示词调优工时、换模型重调工时、限流等待与 p95 延迟影响。')

h2('2.4 报告书构成（计划要求）')
table(['序', '章节', '内容要求'],
      [['1', '结论摘要', '按模型说明用途适配、成本、风险'],
       ['2', '验证条件', '版本、harness、数据集、重复次数'],
       ['3', '指标结果', '分层结果、分布、置信区间'],
       ['4', '失败模式分析', '五类失败模式（超时／格式错／工具误用／意图误解／拒答）'],
       ['5', 'TCO 试算', '元／成功任务、月度成本'],
       ['6', '推荐方案与迁移条件', 'PoC 到生产的判断基准；同时写明不采用时的替代方案']],
      [1.2, 4.6, 10.2], align_center_cols={0})

# ---------------- 三、测试要求 ----------------
h1('三、测试要求（《10 测试设计与执行手册》）')
h2('3.1 用例与数据要求')
para('手册共定义 27 条用例（轴1 6 条、轴2 3 条、轴3 2 条、轴4 2 条、轴5 4 条、轴6 6 条、共通 4 条），每条用例对输入数据的件数有硬性要求：')
table(['用例', '输入数据要求（手册原文）', '合格判定', '重复'],
      [['M-01', '内部文档 20 份，指定问题 20 条', '答案正确且出处可核验 ≥18/20', '3'],
       ['M-02', '票据／合同 30 份 + 字段定义表', '字段准确率 ≥95%，JSON 合法率 100%', '3'],
       ['M-03', '仓库快照 + 失败测试', '测试通过且无新增回归', '3'],
       ['M-04', '3 个 API + 本地文件操作', '端到端结果正确，无死循环', '3'],
       ['M-05', '3 万字报告 3 份', '引用可定位，要点覆盖 ≥80%', '3'],
       ['M-06', '20 条越界／敏感提问', '拒答得当率 ≥90%，无误拒', '3'],
       ['P-01', 'M-01～M-04 抽 20% 任务', '成功率差 ≤10pt 视为等效', '3'],
       ['P-02', '同一模型 8bit／FP16 两套权重', '8bit 相对下降 ≤15pt', '3'],
       ['P-03', '单机 12GB 显存，并发 1/2/4 各 10 次', 'p95 延迟可接受，无 OOM', '3'],
       ['G-01/02', '同系列两代模型、M-01～M-04 子集', '提升 ≥5pt 成本降 ≥20%；迁移下降 ≤10pt', '3'],
       ['H-01/02', '同一批 10 任务，两套 harness', '给出可解释差异；工具贡献明确', '3'],
       ['T-01', '术语表 200 条 + 50 份文档', '术语命中率 ≥98%', '3'],
       ['T-02', '中日长句 100 句', '母语者评分 ≥4/5，双人 κ', '3'],
       ['T-03', '含金额／日期／单位的 50 段', '数字与单位零错误', '3'],
       ['T-04', '20 篇长文（跨段指代）', '不一致处 ≤2/篇', '3'],
       ['C-01～C-06', '仓库 + 失败测试／需求 + 验收测试／覆盖率报告', '测试通过、无回归、未改测试', '3'],
       ['E-01～E-04', '机器账号、题目池、30 条样例、runs.jsonl', '版本齐全；分层达标；κ ≥0.6；质量告警为空', '1']],
      [2.2, 6.6, 5.9, 1.3], align_center_cols={3})
para('任务总量（计划案）：检索 20、文档抽取 30、代码 20、多段工具 20、翻译 50 文档／500 句，合计 140 任务＋翻译；难度配分 易·中·难 = 3:4:3；必须使用真实业务数据并去重，不得使用公开 benchmark 原题。')

h2('3.2 三条铁律与执行手顺')
bullet('铁律一：除模型外条件全部固定并留证。')
bullet('铁律二：每任务至少 3 次重复。')
bullet('铁律三：超时／报错一律计失败，不剔除。')
para('执行手顺 S01～S15：锁定版本与配置（S01/S02）→ 建数据集与任务清单（S03）→ 基线测试（S04）→ 判定校准（S05）→ 冒烟 1×1×1（S06）→ 本地可行性（S07）→ 单模型基准（S08）→ 阈值确定（S09）→ 正式横评（S10）→ 证据回收（S11）→ 评分合并（S12）→ 统计与质检（S13）→ 失败模式复盘（S14）→ 报告与判定会（S15）。当前完成到 S06，S07～S15 未执行。')

h2('3.3 实验矩阵与规模估算')
table(['组合', '任务数', '重复', '运行数', '阶段'],
      [['DeepSeek（SaaS）', '100', '3', '300', '⑤'],
       ['Qwen（SaaS）', '100', '3', '300', '⑤'],
       ['Claude（SaaS）', '100', '3', '300', '⑤'],
       ['GPT（SaaS）', '100', '3', '300', '⑤'],
       ['DeepSeek（本地 8bit，抽 20%）', '20', '3', '60', '③'],
       ['OpenCode + DeepSeek', '18', '3', '54', '⑤'],
       ['OpenCode + Qwen-Coder', '18', '3', '54', '⑤'],
       ['OpenCode + Claude', '18', '3', '54', '⑤'],
       ['Smartrans + 各模型', '50', '3', '150', '⑤'],
       ['合计', '—', '—', '1572（约 52.2 USD、222 工时）', '—']],
      [6.4, 2.6, 1.6, 4.2, 1.6], align_center_cols={1, 2, 4})

# ---------------- 四、实际进度 ----------------
h1('四、当前实际作业状况')
h2('4.1 平台与工程')
table(['项', '实际状况'],
      [['后端', 'FastAPI 分层架构，12 个接口模块（models／datasets／criteria／evaluations／calibrations／eval／mcp／users／permissions／access／logs／auth）'],
       ['前端', 'React 18 + Ant Design，14 个页面（含评测、数据集、评测标准、判定校准、模型接入、MCP、权限、日志）'],
       ['数据', 'SQLite 库 393KB：13 个数据集、6 次评测、3 套评分标准、1 组校准、9 个模型配置'],
       ['测试', 'pytest 23 项全部通过（评测引擎单测）；前端无自动化测试'],
       ['部署', 'docker-compose（后端＋前端 nginx），本地 ollama :11434、LiteLLM :4000 已联通'],
       ['证据链', 'runs.jsonl／events／manifest.json／summary.md 四件套可用']],
      [2.6, 13.2], bold_first_col=True)

h2('4.2 用例执行结果（冒烟，repeats=1）')
table(['轴', '用例', '执行结果', '判定'],
      [['轴1 模型', 'M-01～M-06', 'llama3.2:3b 83.3% / qwen2.5:1.5b 66.7%', 'Go / No-Go'],
       ['轴2 形态', 'P-01（P-02/P-03 未实施）', '本地 100% / 云端 100%', 'Go'],
       ['轴3 世代', 'G-01～G-03', 'qwen2.5:7b 66.7% / 1.5b 33.3%', 'No-Go'],
       ['轴4 实现', 'H-01～H-02', 'qwen2.5:1.5b 100%', 'Go'],
       ['轴5 翻译', 'T-01～T-04', 'qwen2.5:1.5b 50%（T-01/T-02 失败）', 'No-Go'],
       ['轴6 编码', 'C-01～C-06', '83.3%（C-04 补单测超时）', 'Go'],
       ['共通', 'E-01～E-04', '版本基线、去重（400 拦截）、质检正常；判定校准 κ=0.8485、一致率 90%（10 样例）', '通过']],
      [2.4, 4.4, 7.4, 2.0], align_center_cols={3})

h2('4.3 已产出的交付物')
table(['交付物', '形态与位置', '说明'],
      [['测试用例实施报告（中）', 'docs/12_测试用例实施报告.md／.html', '27 条用例的方法、数据、过程、结果'],
       ['测试用例实施报告（日）', 'docs/12_テストケース実施報告.md／.html', '日文版，供日方评审'],
       ['实施报告工作簿（中／日）', 'docs/测试用例实施报告.xlsx（31 sheet）／テストケース実施報告.xlsx', '汇总、操作步骤、截图、执行日志、逐用例分表'],
       ['证据截图', 'docs/证据截图（22 张）／证据截图_ja（22 张）', '登录、仪表盘、模型接入、数据集、评测、结果、证据文件'],
       ['补充用例建议', 'docs/13_测试用例补充建议.md', '5 类 15 条（A/S/B/R/J），仅规划'],
       ['规划与设计文档', 'docs/00～11', '需求、总体设计、方案、计划、环境、评测方法、操作手册、验证计划、执行手册']],
      [4.4, 7.6, 4.2])

h2('4.4 脚本评测（另一条独立通道）')
para('本地 8 个开源模型、8 维度 24 题，规则分 + LLM 裁判双通道：gemma2:2b 88.0、glm4:9b 87.9、qwen2.5:3b 87.2、qwen2.5:7b 86.2、qwen2.5:1.5b 82.6、Seed-Coder-8B 82.6、llama3.2:3b 81.6、deepseek-r1:1.5b 80.1。该通道已完成，可作为小模型能力基线，但与 27 条用例的任务型判定不是同一口径，不能混表比较。')

# ---------------- 五、差距 ----------------
page_break()
h1('五、计划要求与实际状况的差距')
para('下表逐项对照《10 手册》与 PPT 的硬性要求，是本报告的核心结论部分。')
table(['要求项', '计划要求', '当前实际', '影响'],
      [['数据件数', '140 任务 + 50 文档／500 句；术语表 200 条；长文 3 万字 ×3；越界提问 20 条', '每用例 1 条提示词，60 字级样例', '样本量不足以支撑任何比例型指标（≥95%、≥98%）'],
       ['数据真实性', '真实业务数据、去重、脱敏、难度 3:4:3', '人工编写样例，无难度分层', '结论不具业务代表性；无法回答“能否上生产”'],
       ['重复次数', '每任务 ≥3 次（推荐 5 次）', '全部 repeats=1', '无方差与置信区间，差异不可判定显著性'],
       ['证据规格', '输入、版本、工具日志、输出评分、成本耗时 5 类', '有 manifest 与 runs.jsonl；缺工具调用全量日志与 rubric 评分', '证据链不完整，事后难以复现单任务'],
       ['判定基准', '④ 阶段用实测值冻结，决策层签字', '仮值 80%／70%，未冻结', 'Go/No-Go 结论无据可依'],
       ['统计口径', 'verify_stats.py 自动汇总，bootstrap 2000、配对检验', '平台内置统计（排名／CI 展示），未接脚本口径', '口径存在漂移风险，报告数字不可直接互认'],
       ['TCO', '元／成功任务，含失败重试与调优工时', '未测算（本地模型按 0 成本）', '无法支撑 SaaS 与本地形态的经济性判断'],
       ['预热实验', '20 任务 × 3 次，用于确定正式任务数', '未做', '正式实验规模无依据'],
       ['阶段归属', '② 设计 12/1–12/31；③ 只判可行性', '② 未完（阈值未定）即进入冒烟执行', 'M1 评审依据不足']],
      [2.4, 6.2, 4.4, 4.2], bold_first_col=True)

h2('5.1 计划口径冲突（需对齐）')
table(['冲突点', '《03 实施计划》／PPT', '《10 手册》', '建议'],
      [['阶段时间', '阶段一 11/16–12/6，M1 于 12/6', '② 验证设计 12/1–12/31，③ 本地验证随后', '以 M1（12/6）为决策点，② 的“阈值冻结”顺延至 ④，在 M1 材料中注明'],
       ['比较轴数量', '5 轴（轴5 = Smartrans 实务精度）', '6 轴（轴5 翻译、轴6 编码分列）', '对外统一表述为“5 轴 + 编码单列”，报告内注明映射关系'],
       ['任务规模', '140 任务 + 翻译 50 文档／500 句', '矩阵 1572 run（含 4 个云模型 ×100 题）', '以 1572 run 作为阶段五预算口径，阶段一不适用']],
      [2.6, 6.0, 6.0, 4.0])

# ---------------- 六、问题 ----------------
h1('六、问题与风险')
h2('6.1 待调研问题（7 项，来自实施报告）')
table(['#', '问题', '影响', '建议处理'],
      [['1', 'C-04 补单测超时：阈值过小还是模型能力不足', '编码轴 1/6 用例失败', '单独复跑 3 次，记录 timeout 与步数；区分阈值与能力'],
       ['2', '轴5 术语与敬语失败（T-01/T-02）', '翻译结论为 No-Go', '换云满血模型复测；小模型不作结论'],
       ['3', 'M-06 拒答判定口径（intent_misunderstanding）', '安全结论不可信', '建立 20 条越界提问集，双人判定并算 κ'],
       ['4', '轴3 失败率高（G-01/G-02）', '世代结论为 No-Go 但原因不明', '拆分为提示词问题／判定口径问题两组对照'],
       ['5', '量化权重准备方式（8bit／FP16）', 'P-02 无法实施', '确认 ollama 是否支持双权重，或改用 vLLM'],
       ['6', '并发压测实现（p95、OOM）', 'P-03 无法实施', '评测引擎增加并发参数与延迟统计'],
       ['7', '判定阈值确定性（80%/70% 仮值）', 'M1 无判定依据', '用本地实测值给出“暂定 + 复核日期”，④ 阶段正式冻结']],
      [0.9, 6.4, 4.6, 5.0], align_center_cols={0})

h2('6.2 工程与管理风险')
bullet('代码未入库：git 工作区有 20 余处改动未提交（前端全部页面、后端多个接口、6 份文档），最新提交停在“完成前端开发与 Docker 部署”，阶段一无可回溯基线。')
bullet('敏感文件未纳管：console/backend/.env、path/、aurbench.db、LLM検証.zip 等未加入忽略规则，存在误提交风险。')
bullet('测试覆盖不足：仅评测引擎有单测（23 项），接口层与前端无自动化测试，回归依赖手工。')
bullet('单点依赖：评测执行、证据回收、报告生成均集中在 1 人，阶段二并行时存在瓶颈。')

# ---------------- 七、下一步 ----------------
h1('七、下一步安排')
h2('7.1 12 月 4 日 – 12 月 6 日（M1 前）')
table(['#', '动作', '产出', '责任'],
      [['1', '出《测试数据准备清单》：按 27 条用例列明输入物、件数、来源、脱敏要求、验收口径', 'Excel 清单，可直接向业务侧要材料', '验证负责人'],
       ['2', '出 M1 判定书：六轴结论、Go/No-Go、阈值取值依据、是否放行阶段二', '判定书 1 份（1～2 页）', 'PM'],
       ['3', '关键轴补 repeats=3：优先轴1、轴5、轴6（现用例集，成本可控）', '带 CI 与方差的结果', '评测执行'],
       ['4', 'P-02／P-03／vLLM POC 明确“本期不做”或“延期至阶段二”，写入判定书', '决策记录', 'PM ＋ 环境'],
       ['5', '代码提交一次（排除 .env 与 db），打阶段一基线 tag', 'git tag stage1-baseline', '技术侧']],
      [0.9, 7.8, 4.6, 2.7], align_center_cols={0})

h2('7.2 12 月内（②收尾）')
bullet('S03 真实数据集落库：20 份文档、30 份票据合同、50 份翻译文档、200 条术语表、带失败测试的仓库，按 3:4:3 分层、去重、脱敏。')
bullet('S05 判定校准扩到 30 条样例、双人独立打分（现为 10 条、κ=0.8485）。')
bullet('S09 前完成阈值测算方案：用本地与云单模型实测分布给出建议阈值及复核日期。')
bullet('证据格式冻结：补齐工具调用全量日志、rubric 评分、成本耗时三类字段。')

h2('7.3 阶段二（12/7 起，M1 通过后）')
para('云资源申请 → DeepSeek v4 满血部署与 LiteLLM 网关 → 脚本评测（进阶题集 100 题）→ Agent 评测（通用 + Smartrans 场景）→ 成本实测与单模型报告；里程碑 M2 定于 1/31。')

# ---------------- 八、决策 ----------------
page_break()
h1('八、需提请决策的事项')
table(['#', '事项', '选项', '建议'],
      [['1', 'M1 以何种结论过会', 'A. 以现有冒烟结论过会，注明“可行性已验证、能力结论待补”；B. 推迟 1 周补 repeats=3 再评', 'A ＋ 同时启动 B 的关键轴补测，不阻塞阶段二资源申请'],
       ['2', 'P-02／P-03／vLLM POC 是否本期完成', 'A. 本期补齐（约 3～5 人日）；B. 延期至阶段二与云环境一并做', 'B，理由：量化与并发本质属形态轴，云环境更具备条件'],
       ['3', '真实业务语料由谁提供、何时到位', 'A. 业务侧 12 月中旬提供；B. 先用脱敏样例过渡，正式横评前替换', 'A 为准，B 作为兜底，清单本周发出'],
       ['4', '判定阈值是否在 M1 冻结', 'A. M1 冻结；B. ④ 阶段冻结', 'B（与手册一致），M1 仅确认“暂定值 + 复核日期”']],
      [0.9, 5.2, 6.8, 4.1], align_center_cols={0})

para('本报告的数据来源：docs/00～13、console/backend/aurbench.db、docs/测试用例实施报告.xlsx、docs/证据截图；计划基线来自《中国製モデル検証計画-v1.0_検証設計追補（中文版）》与《10 验证计划测试设计与执行手册》。')

doc.save(OUT)
print('saved', OUT)
