# -*- coding: utf-8 -*-
"""从本机 D:\\work 素材目录导入真实文件到 _gencoderepo/documents/ 作为测试数据。

- 发票：拷贝真实 PDF，并渲染首页为 PNG（图片形式）
- 合同：拷贝真实 docx/pdf/jpg/png
- 大文档：从真实长 Word 提取全文，生成只含文字的长 DOCX + PDF（去除内嵌大图，控制体积），并渲染首页 PNG
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "_gencoderepo", "documents")
SRC = r"D:\work\_发票合同素材_20261211"

INVOICES = [
    "中航金网现场发票-尚-458.pdf",
    "中航金网现场发票-尚-476.pdf",
    "中航金网现场发票-尚-金额 222.pdf",
    "中航金网现场发票-尚-金额 245.pdf",
    "发票(饮料1074).pdf",
    "餐饮发票-中航（356）.pdf",
]

CONTRACTS = [
    "住房租赁合同.docx",
    "合同附件.docx",
    "华创安泰合同（备份监控软件系统开发）.pdf",
    "多源数据分析与情报处理软件采购合同.pdf",
    "合同附件.png",
    "合同1.jpg",
]

# 大文档来源（真实长 Word）：提取全文后重建成纯文字长文档
BIG_DOCS = [
    (r"D:\work\zhjw\20250507流程引擎验收文档\手册\手册.docx", "report_01", "流程引擎用户操作手册"),
    (r"D:\work\实验&评估\XSimInsight（网页版）通用解决方案V1.1.docx", "report_02", "XSimInsight 通用解决方案"),
    (r"D:\work\SaaS多租户方案.docx", "report_03", "SaaS 多租户方案"),
]


def _ensure(sub):
    p = os.path.join(ROOT, sub)
    os.makedirs(p, exist_ok=True)
    return p


def _pdf_to_png(pdf_path, png_path, zoom=2.0):
    import fitz

    doc = fitz.open(pdf_path)
    page = doc[0]
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    pix.save(png_path)
    doc.close()


def copy_invoices():
    dst = _ensure("invoices")
    img = _ensure(os.path.join("invoices", "img"))
    n = 0
    for name in INVOICES:
        src = os.path.join(SRC, "发票", name)
        if not os.path.isfile(src):
            print("  skip(缺失):", name)
            continue
        d = os.path.join(dst, name)
        shutil.copy2(src, d)
        base = os.path.splitext(name)[0]
        try:
            _pdf_to_png(d, os.path.join(img, base + ".png"))
        except Exception as e:  # noqa: BLE001
            print("  png 渲染失败:", name, str(e)[:60])
        n += 1
    return n


def copy_contracts():
    dst = _ensure("contracts")
    n = 0
    for name in CONTRACTS:
        src = os.path.join(SRC, "合同", name)
        if not os.path.isfile(src):
            print("  skip(缺失):", name)
            continue
        shutil.copy2(src, os.path.join(dst, name))
        n += 1
    return n


def _docx_text(path, max_chars=120000):
    from docx import Document
    from docx.document import Document as _Doc
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    d = Document(path)
    parts = []
    total = 0
    for p in d.paragraphs:
        t = p.text.strip()
        if t:
            parts.append(t)
            total += len(t)
            if total >= max_chars:
                return "\n".join(parts)
    for tbl in d.tables:
        for row in tbl.rows:
            cells = [c.text.strip() for c in row.cells]
            parts.append(" | ".join(cells))
            total += sum(len(c) for c in cells)
            if total >= max_chars:
                return "\n".join(parts)
    return "\n".join(parts)


def build_reports():
    from docx import Document
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    fonts_dir = r"C:\Windows\Fonts"
    try:
        pdfmetrics.registerFont(TTFont("MSYH", os.path.join(fonts_dir, "msyh.ttc")))
    except Exception:
        pdfmetrics.registerFont(TTFont("MSYH", os.path.join(fonts_dir, "simsun.ttc")))

    dst = _ensure("reports")
    img = _ensure(os.path.join("reports", "img"))
    n = 0
    for src, rid, title in BIG_DOCS:
        if not os.path.isfile(src):
            print("  skip(缺失):", src)
            continue
        try:
            text = _docx_text(src)
        except Exception as e:  # noqa: BLE001
            print("  读取失败:", src, str(e)[:60])
            continue
        if len(text) < 8000:
            print(f"  跳过（文字过少 {len(text)}）:", os.path.basename(src))
            continue
        # 纯文字 DOCX
        doc = Document()
        doc.add_heading(title, level=0)
        for line in text.splitlines():
            doc.add_paragraph(line)
        docx_path = os.path.join(dst, f"{rid}.docx")
        doc.save(docx_path)
        # PDF（按页排版文字）
        pdf_path = os.path.join(dst, f"{rid}.pdf")
        c = canvas.Canvas(pdf_path, pagesize=A4)
        w, h = A4
        y = h - 50
        c.setFont("MSYH", 10)
        c.drawString(40, y, title)
        y -= 24
        for line in text.splitlines():
            if y < 50:
                c.showPage()
                c.setFont("MSYH", 10)
                y = h - 50
            c.drawString(40, y, line[:80])
            y -= 16
        c.save()
        # 首页 PNG
        try:
            _pdf_to_png(pdf_path, os.path.join(img, f"{rid}.png"), zoom=1.5)
        except Exception:
            pass
        n += 1
        print(f"  生成 {rid}: {len(text)} 字")
    return n


def main():
    os.makedirs(ROOT, exist_ok=True)
    print("导入发票:", copy_invoices(), "件（含 PNG）")
    print("导入合同:", copy_contracts(), "件")
    print("生成大文档:", build_reports(), "件（docx+pdf+png）")
    print("输出目录:", ROOT)


if __name__ == "__main__":
    main()
