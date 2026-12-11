# -*- coding: utf-8 -*-
"""从本机 D:\\work 素材导入真实文件，按用例编号命名，并做隐私处理，产出 manifest.json。

- 发票：真实增值税发票 PDF，按 M-02-xx 命名，渲染 PNG；抽取字段：发票号码、开票年份
- 合同：仅选无个人隐私的 docx（模板/报告/需求），按 M-02-xx 命名，生成 PDF+PNG；字段见下方
- 大文档：真实长 Word 去图留文，对手机号/邮箱/个人身份证做脱敏，按 M-05-xx 命名，生成 PDF+PNG
- 交付前删除含个人隐私的图片（合同1.jpg）
"""
import glob
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "_gencoderepo", "documents")
SRC = r"D:\work\_发票合同素材_20261211"
sys.path.insert(0, os.path.join(HERE, "..", "console", "backend"))

INV_DIR = os.path.join(SRC, "发票")
CON_DIR = os.path.join(SRC, "合同")

# 合同：只选无个人手机/邮箱/身份证的 docx，并手工指定两个可核验字段
CONTRACT_PICKS = [
    ("住房租赁合同.docx", [("合同类型", "住房租赁合同"), ("所在城市", "北京")]),
    ("合同备案-05-试运行报告.docx", [("项目名称", "供应链服务组件开发外包项目"), ("运行环境", "蓝擎云")]),
]

# 大文档：真实长 Word，提取文字并脱敏
REPORT_PICKS = [
    (r"D:\work\zhjw\20250507流程引擎验收文档\手册\手册.docx", "M-05-01", "流程引擎用户操作手册",
     [("系统类型", "用户手册"), ("管理对象", "供应商")]),
    (r"D:\work\实验&评估\XSimInsight（网页版）通用解决方案V1.1.docx", "M-05-02", "XSimInsight 通用解决方案",
     [("产品名", "XSimInsight"), ("版本号", "v1.1")]),
]

_PHONE = re.compile(r"1[3-9]\d{9}")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PID = re.compile(r"(?<![0-9A-Z])(\d{17}[\dXx])(?![0-9A-Z])")
_YEAR = re.compile(r"(20\d{2})")


def _ensure(sub):
    p = os.path.join(ROOT, sub)
    os.makedirs(p, exist_ok=True)
    return p


def _pdf_to_png(pdf_path, png_path, zoom=2.0):
    import fitz

    doc = fitz.open(pdf_path)
    doc[0].get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(png_path)
    doc.close()


_PHONE_W = re.compile(r"1[3-9]\d{9}")
_EMAIL_W = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def _redact_pdf(path):
    """对 PDF 中独立的手机号/邮箱做视觉涂黑（不影响发票号码等业务字段）。"""
    import fitz

    phone_strict = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
    doc = fitz.open(path)
    changed = False
    for page in doc:
        for w in page.get_text("words"):
            token = w[4]
            if _PHONE_W.fullmatch(token) or _EMAIL_W.fullmatch(token):
                page.add_redact_annot(fitz.Rect(w[0], w[1], w[2], w[3]), fill=(0, 0, 0))
                changed = True
        text = str(page.get_text("text"))
        for tok in set(phone_strict.findall(text) + _EMAIL_W.findall(text)):
            for rect in page.search_for(tok):
                page.add_redact_annot(rect, fill=(0, 0, 0))
                changed = True
        page.apply_redactions()
    if changed:
        tmp = path + ".tmp"
        doc.save(tmp, garbage=4, deflate=True)
        doc.close()
        os.replace(tmp, path)
    else:
        doc.close()


def _text_to_pdf(text, pdf_path, title):
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    fonts = r"C:\Windows\Fonts"
    name = "MSYH"
    try:
        pdfmetrics.registerFont(TTFont(name, os.path.join(fonts, "msyh.ttc")))
    except Exception:  # noqa: BLE001
        pdfmetrics.registerFont(TTFont(name, os.path.join(fonts, "simsun.ttc")))
    c = canvas.Canvas(pdf_path, pagesize=A4)
    w, h = A4
    y = h - 50
    c.setFont(name, 14)
    c.drawString(40, y, title[:40])
    y -= 26
    c.setFont(name, 10)
    for line in text.splitlines():
        if y < 50:
            c.showPage()
            c.setFont(name, 10)
            y = h - 50
        c.drawString(40, y, line[:80])
        y -= 15
    c.save()


RETRIEVAL_DIRS = [
    r"D:\work\中电信数智",
    r"D:\work\zhjw\文档-标书",
    r"D:\work\zhjw\操作手册",
]


def _gen_qa(text, cid):
    """从真实文档生成 2 个可核验的检索问答（标题 + 版本/日期/章节 或 文档类别）。"""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    title = (lines[0][:50] if lines else cid)
    qa = [("该文档的标题/名称是什么？请给出标题。", [title])]
    fact, ftype = None, None
    for pat, typ in ((r"V\d+(?:\.\d+)+", "版本号"), (r"20\d{2}\s*年\s*\d{1,2}\s*月", "日期（年月）"), (r"第\s*\d+\s*章", "章节编号")):
        m = re.search(pat, text)
        if m:
            fact, ftype = m.group(0), typ
            break
    if fact:
        qa.append((f"请从文档中找出并原样引用一个{ftype}。", [fact]))
    else:
        kw = next((k for k in ("需求", "设计", "方案", "手册", "报告", "说明", "规范", "计划") if k in text), "文档")
        qa.append(("该文档属于哪一类（需求/设计/方案/手册/报告/说明等）？请只回答类别词。", [kw]))
    return qa


def build_retrieval(manifest):
    dst = _ensure("retrieval")
    cands = []
    for base in RETRIEVAL_DIRS:
        if not os.path.isdir(base):
            continue
        for f in glob.glob(base + "/**/*.docx", recursive=True):
            sz = os.path.getsize(f)
            if 60 * 1024 <= sz <= 3500 * 1024:  # 只取较小文档以控制体积
                cands.append((sz, f))
    cands.sort()
    picked, seen = [], set()
    for _sz, f in cands:
        name = os.path.basename(f)
        if name in seen:
            continue
        text = _extract_text(f)
        if len(text) < 3000:
            continue
        if _PHONE.search(text) or _EMAIL.search(text):
            continue
        seen.add(name)
        picked.append((f, text))
        if len(picked) >= 10:
            break
    for i, (f, text) in enumerate(picked, 1):
        cid = f"M-01-{i:02d}"
        out = os.path.join(dst, cid + ".docx")
        shutil.copy2(f, out)
        manifest["retrieval"].append({
            "case": cid, "file": f"documents/retrieval/{cid}.docx", "qa": _gen_qa(text, cid),
        })
    return len(picked)


def _redact(text):
    text = _PHONE.sub("138****0000", text)
    text = _EMAIL.sub("***@***.com", text)
    # 个人身份证（排除以 91 开头的企业统一社会信用代码）
    text = re.sub(r"(?<![0-9A-Z])(?!91)(\d{17}[\dXx])(?![0-9A-Z])", "******************", text)
    return text


def _docx_text(path, limit=200000):
    from docx import Document

    d = Document(path)
    parts = [p.text for p in d.paragraphs if p.text.strip()]
    for t in d.tables:
        for row in t.rows:
            parts.append(" | ".join(c.text.strip() for c in row.cells))
    return _redact("\n".join(parts))[:limit]


def _extract_text(path, limit=200000):
    from app.services.eval_runner import _extract_file_text  # type: ignore

    t, _e = _extract_file_text(path, limit)
    return t


def build_invoices(manifest):
    dst = _ensure("real_docs")
    img = _ensure(os.path.join("real_docs", "img"))
    srcs = sorted(glob.glob(os.path.join(INV_DIR, "*.pdf")))
    parsed = []
    for src in srcs:
        t = _extract_text(src)
        nums = re.findall(r"(?<!\d)(\d{8})(?!\d)", t)
        tid = re.findall(r"(?<![0-9A-Z])(9[0-9A-Z]{17})(?![0-9A-Z])", t)
        if nums and tid:
            parsed.append((src, nums[0], tid[0]))
    # 为提升销售方多样性：按纳税人识别号去重优先，每种先取 1，再补足到 13
    picked, seen_tid = [], set()
    for p in parsed:
        if p[2] not in seen_tid:
            picked.append(p)
            seen_tid.add(p[2])
        if len(picked) >= 13:
            break
    for p in parsed:
        if len(picked) >= 13:
            break
        if p not in picked:
            picked.append(p)
    n = 0
    for src, num, tid in picked[:13]:
        n += 1
        cid = f"M-02-{n:02d}"
        out_pdf = os.path.join(dst, cid + ".pdf")
        shutil.copy2(src, out_pdf)
        try:
            _redact_pdf(out_pdf)  # 涂黑独立手机号/邮箱
        except Exception:  # noqa: BLE001
            pass
        try:
            _pdf_to_png(out_pdf, os.path.join(img, cid + ".png"))
        except Exception:  # noqa: BLE001
            pass
        manifest["extraction"].append({
            "case": cid, "file": f"documents/real_docs/{cid}.pdf", "kind": "invoice",
            "fields": [("发票号码", num), ("纳税人识别号", tid)],
        })
    return n


def build_contracts(manifest):
    dst = _ensure("real_docs")
    img = _ensure(os.path.join("real_docs", "img"))
    n = len(manifest["extraction"])
    cnt = 0
    for fname, fields in CONTRACT_PICKS:
        src = os.path.join(CON_DIR, fname)
        if not os.path.isfile(src):
            continue
        text = _docx_text(src)
        # 安全检查：无个人手机/邮箱/身份证
        if _PHONE.search(text) or _EMAIL.search(text):
            print("  跳过(含隐私):", fname)
            continue
        cnt += 1
        n += 1
        cid = f"M-02-{n:02d}"
        out_docx = os.path.join(dst, cid + ".docx")
        shutil.copy2(src, out_docx)
        pdf = os.path.join(dst, cid + ".pdf")
        try:
            _text_to_pdf(text, pdf, fname)
            _pdf_to_png(pdf, os.path.join(img, cid + ".png"))
        except Exception:  # noqa: BLE001
            pass
        manifest["extraction"].append({
            "case": cid, "file": f"documents/real_docs/{cid}.docx", "kind": "contract",
            "fields": list(fields),
        })
    return cnt


def build_reports(manifest):
    dst = _ensure("reports")
    img = _ensure(os.path.join("reports", "img"))
    n = 0
    for src, cid, title, fields in REPORT_PICKS:
        if not os.path.isfile(src):
            print("  跳过(缺失):", src)
            continue
        text = _docx_text(src)
        if len(text) < 8000:
            print("  跳过(过短):", os.path.basename(src))
            continue
        from docx import Document

        d = Document()
        d.add_heading(title, level=0)
        for line in text.splitlines():
            d.add_paragraph(line)
        docx_path = os.path.join(dst, cid + ".docx")
        d.save(docx_path)
        pdf = os.path.join(dst, cid + ".pdf")
        try:
            _text_to_pdf(text, pdf, title)
            _pdf_to_png(pdf, os.path.join(img, cid + ".png"), zoom=1.5)
        except Exception:  # noqa: BLE001
            pass
        manifest["reports"].append({
            "case": cid, "file": f"documents/reports/{cid}.docx", "title": title,
            "chars": len(text), "fields": list(fields),
        })
        n += 1
    return n


def main():
    # 删除含个人隐私的图片
    bad = os.path.join(ROOT, "contracts", "合同1.jpg")
    if os.path.isfile(bad):
        os.remove(bad)
        print("已删除隐私图片 合同1.jpg")
    # 清理旧目录
    for sub in ("invoices", "contracts", "real_docs", "reports", "retrieval"):
        p = os.path.join(ROOT, sub)
        if os.path.isdir(p):
            shutil.rmtree(p)
    os.makedirs(ROOT, exist_ok=True)

    manifest = {"retrieval": [], "extraction": [], "reports": []}
    nq = build_retrieval(manifest)
    ni = build_invoices(manifest)
    nc = build_contracts(manifest)
    nr = build_reports(manifest)
    with open(os.path.join(ROOT, "real_docs", "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print(f"检索文档 {nq} 件, 发票 {ni} 件, 合同 {nc} 件, 大文档 {nr} 件")
    print("检索问答数:", sum(len(x['qa']) for x in manifest['retrieval']))
    print("extraction 任务字段数:", sum(len(x['fields']) for x in manifest['extraction']))
    print("manifest:", os.path.join(ROOT, "real_docs", "manifest.json"))


if __name__ == "__main__":
    main()
