# -*- coding: utf-8 -*-
"""docs/14_进度状况报告.md を週報 PPT（日文、企業向け）として生成する。"""
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt
from lxml import etree

ACCENT = RGBColor(0x2E, 0x5B, 0x9F)
ACCENT_DARK = RGBColor(0x1F, 0x3D, 0x6B)
DARK = RGBColor(0x22, 0x2A, 0x35)
GRAY = RGBColor(0x66, 0x6E, 0x7A)
MUTED = RGBColor(0x9A, 0xA5, 0xAF)
LIGHT = RGBColor(0xF2, 0xF5, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "メイリオ"

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "中国製モデル検証週報-20261204.pptx")

_PAGE = 0


def _set_ea(run, name):
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = etree.SubElement(rPr, qn("a:ea"))
    ea.set("typeface", name)


def set_run(run, text, size=18, bold=False, color=DARK, name=FONT):
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = name
    _set_ea(run, name)


def add_textbox(slide, left, top, width, height, lines, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    first = True
    for line in lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        if isinstance(line, list):
            for (t, s, b, c) in line:
                r = p.add_run()
                set_run(r, t, size=s, bold=b, color=c)
        else:
            t, s, b, c = line
            r = p.add_run()
            set_run(r, t, size=s, bold=b, color=c)
    return tb


def add_rect(slide, left, top, width, height, fill):
    sh = slide.shapes.add_shape(1, Inches(left), Inches(top), Inches(width), Inches(height))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    sh.line.fill.background()
    return sh


def add_box(slide, left, top, width, height, title, sub="", fill=ACCENT, color=WHITE, title_size=14, sub_size=11):
    add_rect(slide, left, top, width, height, fill)
    lines = [(title, title_size, True, color)]
    if sub:
        lines.append((sub, sub_size, False, color))
    add_textbox(slide, left, top, width, height, lines, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def add_footer(slide, label="AuraBench · 中国製モデル検証 週報"):
    global _PAGE
    _PAGE += 1
    add_textbox(slide, 0.5, 7.08, 8.0, 0.35, [(label, 9, False, MUTED)])
    add_textbox(slide, 12.2, 7.08, 0.7, 0.35, [(str(_PAGE), 9, False, MUTED)], align=PP_ALIGN.RIGHT)


def content_header(slide, title, subtitle=None):
    add_rect(slide, 0, 0, 13.333, 1.0, ACCENT)
    add_textbox(slide, 0.5, 0.14, 12.3, 0.7, [(title, 24, True, WHITE)])
    if subtitle:
        add_textbox(slide, 0.5, 0.70, 12.3, 0.3, [(subtitle, 11, False, RGBColor(0xD8, 0xE4, 0xF2))])
    add_footer(slide)


def set_cell(cell, text, size=14, bold=False, color=DARK, fill=None, align=PP_ALIGN.LEFT):
    cell.margin_left = Inches(0.08)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.03)
    cell.margin_bottom = Inches(0.03)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    set_run(r, text, size=size, bold=bold, color=color)


def add_table(slide, left, top, width, rows_data, col_widths, header_fill=ACCENT, header_color=WHITE, font_size=14):
    n_rows = len(rows_data)
    n_cols = len(rows_data[0])
    tbl = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(0.4 * n_rows)).table
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = Inches(w)
    for ri, row in enumerate(rows_data):
        for ci, val in enumerate(row):
            if ri == 0:
                set_cell(tbl.cell(ri, ci), val, size=font_size, bold=True, color=header_color, fill=header_fill)
            else:
                fill = LIGHT if ri % 2 == 0 else WHITE
                set_cell(tbl.cell(ri, ci), val, size=font_size, fill=fill)
    return tbl


STATUS_COLORS = {
    "已完成": RGBColor(0x0D, 0x7A, 0x3F),
    "疏通完了": RGBColor(0x9A, 0x6B, 0x00),
    "未開始": RGBColor(0xC6, 0x28, 0x28),
}
STATUS_FILLS = {
    "已完成": RGBColor(0xE8, 0xF5, 0xE9),
    "疏通完了": RGBColor(0xFF, 0xF3, 0xCD),
    "未開始": RGBColor(0xFD, 0xEC, 0xEA),
}


def add_status_table(slide, left, top, width, col_widths, rows):
    """rows: list of (状態, タスク, 説明)。"""
    n_rows = len(rows) + 1
    tbl = slide.shapes.add_table(n_rows, 3, Inches(left), Inches(top), Inches(width), Inches(0.31 * n_rows)).table
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = Inches(w)
    for ci, h in enumerate(["タスク", "説明", "状態"]):
        set_cell(tbl.cell(0, ci), h, size=13, bold=True, color=WHITE, fill=ACCENT)
    for ri, (status, task, desc) in enumerate(rows, 1):
        set_cell(tbl.cell(ri, 0), task, size=12, bold=True, color=DARK)
        set_cell(tbl.cell(ri, 1), desc, size=11, color=GRAY)
        set_cell(tbl.cell(ri, 2), status, size=12, bold=True, color=STATUS_COLORS[status], fill=STATUS_FILLS[status], align=PP_ALIGN.CENTER)
    return tbl


def bullet_slide(prs, title, items, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    content_header(slide, title, subtitle)
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(1.3), Inches(12.1), Inches(5.6))
    tf = tb.text_frame
    tf.word_wrap = True
    first = True
    for it in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(10)
        if isinstance(it, tuple):
            head, desc = it
            r = p.add_run()
            set_run(r, "■ " + head, size=18, bold=True, color=ACCENT_DARK)
            if desc:
                r2 = p.add_run()
                set_run(r2, "  " + desc, size=14, color=GRAY)
        else:
            r = p.add_run()
            set_run(r, "■ " + it, size=18, bold=False, color=DARK)
    return slide


def build():
    global _PAGE
    _PAGE = 0
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1. 表紙（企業向け・白地 + ネイビーアクセント）
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_rect(slide, 0, 0, 13.333, 0.28, ACCENT_DARK)
    add_textbox(slide, 0.9, 1.9, 11.5, 1.2, [("中国製モデル検証", 42, True, ACCENT_DARK)])
    add_rect(slide, 0.95, 3.05, 2.6, 0.045, ACCENT)
    add_textbox(slide, 0.9, 3.3, 11.5, 0.7, [("週報（2026-12-04）", 24, False, GRAY)])
    add_textbox(slide, 0.9, 4.05, 11.5, 0.5, [("現在フェーズ：③ オンプレ検証", 14, False, GRAY)])
    add_textbox(slide, 0.9, 6.75, 11.5, 0.35, [("Confidential", 11, True, MUTED)])
    add_footer(slide, "AuraBench · 中国製モデル検証 週報")

    # 2. 概要（中国製モデル検証計画-v1.0 より）
    bullet_slide(
        prs, "概要",
        [
            ("背景と目的", "DeepSeek などを含む中国製高性能 AI モデルについて、SaaS 版／ローカル版の機能・コスト両面から検証を進める。"),
            ("進め方", "①企画 → ②検証設計 → ③オンプレ検証（小規模モデル） → ④クラウド評価（単一モデル） → ⑤クラウド評価（複数モデル）。"),
            ("比較対象", "SaaS 版／ローカル版、米国系 LLM／中国系 LLM、最新モデル／旧モデル、Smartrans 変換精度（実務題材）。"),
            ("進捗", "検証方法論・評価プラットフォーム・統計・小規模モデル実現検証・評価コーパス枠組みまで整備済み（初版）。テストケースの正式実施（実データ・人評）は進行中。"),
        ],
    )

    # 3. 進捗ボード
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    content_header(slide, "進捗ボード", "①②は初版成果であり、③の実検証過程で調整する")
    add_table(
        slide, 0.5, 1.4, 12.3,
        [
            ["フェーズ", "期間", "状態", "備考"],
            ["① 企画", "11/16–11/30", "初版完了", "完了：検証対象・範囲・制約の定義"],
            ["② 検証設計", "12/1–12/31", "初版完了", "完了：比較軸/ケース/SOP/指標/判定基準(案)；未：評価コーパス実データ、人評 κ"],
            ["③ オンプレ検証", "1/1–1/31", "初版完了", "完了：環境構築。進行中：小規模モデル実現検証（仮サンプル疏通確認済み）、テストケース正式実施（実データ・人評未実施）"],
            ["④ クラウド評価（単一）", "2/1–3/31", "未開始", "予定：SaaS 接続、基準値、判定閾値確定"],
            ["⑤ クラウド評価（複数）", "4/1–", "未開始", "予定：正式横評、ブラインド評価、結論"],
        ],
        [2.0, 2.0, 1.6, 6.7],
        font_size=12,
    )

    # 4. タスク進捗一覧
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    content_header(slide, "タスク進捗一覧", "已完成＝完了 / 疏通完了＝フロー確認済み・正式実施は実データ/人評待ち / 未開始＝未着手")
    add_status_table(
        slide, 0.5, 1.25, 12.3,
        [4.3, 6.5, 1.5],
        [
            ("已完成", "検証方法論と設計書", "比較軸＋共通品質ケース；設計書 4 件（全体設計/対外サービス/Webコンソール/ソリューション）"),
            ("已完成", "評価プラットフォーム", "Web コンソール 12 モジュール；RBAC、日中英、Docker"),
            ("已完成", "評価エンジンと統計", "問題型（ルール+LLMジャッジ）/タスク型（expected/verify/command）；統計スクリプトで自動集計"),
            ("已完成", "環境構築", "ollama 8 モデル、LiteLLM ゲートウェイ、MCP Server"),
            ("已完成", "評価コーパス枠組み", "140タスク（検索20/抽出30/コード20/ツール20/翻訳50）、難易度 3:4:3"),
            ("已完成", "共通機能（E-01/E-02/E-04）", "バージョン基線/重複排除/データ品質検査（内蔵実装）"),
            ("疏通完了", "小規模モデル実現検証", "10×3×3・90回生成・OOMなし（成功率70~90%、p95 E2E 25~66s）※仮サンプル"),
            ("疏通完了", "テストケース実行（M-01~C-06）", "フロー疏通確認済み；実データ・人評未実施"),
            ("疏通完了", "評価コーパス実データ準備", "140タスク＋500文翻訳（枠組み済、実データ待ち）"),
            ("疏通完了", "人評判定", "2人独立評価＋κ校正（未実施）"),
            ("未開始", "P-03 並列負荷試験", "機能未開発"),
            ("未開始", "E-03 判定キャリブレーション", "デモ用データのみ"),
            ("未開始", "④ クラウド評価（単一）", "SaaS接続、基準値、判定閾値確定"),
            ("未開始", "⑤ クラウド評価（複数）", "正式横評、ブラインド評価、結論"),
        ],
    )

    # 5. Web 管理コンソール 全体設計
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    content_header(slide, "Web 管理コンソール（全体設計）", "モデル・MCP・評価・データセット・権限・ログを統合管理する可視化管理画面（12 モジュール）")
    add_table(
        slide, 0.7, 1.3, 12.0,
        [
            ["モジュール", "概要", "モジュール", "概要"],
            ["モデル接続", "モデル設定・疎通テスト", "MCP 接続", "状態・ツール管理・起動/停止"],
            ["スクリプト実行", "評価タスクの実行・進捗・結果", "モデル評価", "ランキング・失敗モード・証跡"],
            ["データセット管理", "問題型/タスク型の題集管理", "評価基準", "裁判 rubric（多次元・重み）"],
            ["判定キャリブレーション", "2人採点の κ 一致度", "ユーザー情報", "ユーザー CRUD・ロール割当"],
            ["権限設定", "RBAC（admin/evaluator/viewer）", "アクセス制御", "API Key・レート制限・白名単"],
            ["アクセスログ", "API 呼び出し監査", "操作ログ", "管理操作監査（追記のみ）"],
        ],
        [2.2, 3.8, 2.2, 3.8],
        font_size=12,
    )

    # 6. Web コンソール 技術アーキテクチャ
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    content_header(slide, "Web コンソール 技術アーキテクチャ", "React + FastAPI + PostgreSQL + Docker のレイヤー構成")
    add_box(slide, 0.9, 1.35, 11.5, 0.75, "フロントエンド SPA", "React 18 + TypeScript + Ant Design 5", fill=ACCENT)
    add_textbox(slide, 0.9, 2.12, 11.5, 0.32, [("↓ HTTPS（Nginx）／ JWT", 11, True, GRAY)], align=PP_ALIGN.CENTER)
    add_box(slide, 0.9, 2.45, 11.5, 0.95, "バックエンド API（FastAPI）", "Controller → Service → Repository → ORM｜認証・RBAC・監査ログ", fill=ACCENT_DARK)
    add_textbox(slide, 0.9, 3.42, 11.5, 0.32, [("↓ SQLAlchemy                    ↓ HTTP／サブプロセス", 11, True, GRAY)], align=PP_ALIGN.CENTER)
    add_box(slide, 0.9, 3.75, 5.6, 0.75, "PostgreSQL 16", "ユーザー・ロール・モデル・評価・ログ", fill=RGBColor(0x6A, 0x9B, 0xD1))
    add_box(slide, 6.8, 3.75, 5.6, 0.75, "外部システム統合", "LiteLLM · ollama · MCP · scripts/eval", fill=RGBColor(0x6A, 0x9B, 0xD1))
    add_table(
        slide, 0.9, 4.85, 11.5,
        [
            ["レイヤー", "技術"],
            ["フロントエンド", "React 18 + TypeScript + Ant Design 5 + Vite + Zustand"],
            ["バックエンド", "FastAPI + SQLAlchemy 2 + Alembic"],
            ["データベース", "PostgreSQL 16"],
            ["認証", "JWT + bcrypt + RBAC"],
            ["展開", "Docker Compose + Nginx"],
        ],
        [3.0, 8.5],
        font_size=13,
    )

    # 7. 来週の計画
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    content_header(slide, "来週の計画")
    tb = slide.shapes.add_textbox(Inches(0.9), Inches(1.6), Inches(11.5), Inches(4.0))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, txt in enumerate(["1. 評価コーパス準備（140タスク枠組み済）。", "2. 人評：2人評価＋κ 校正。"], 1):
        p = tf.paragraphs[0] if i == 1 else tf.add_paragraph()
        p.space_after = Pt(18)
        r = p.add_run()
        set_run(r, txt, size=22, bold=False, color=DARK)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print(f"已生成 PPT → {OUT}（{len(prs.slides._sldIdLst)} 页）")


if __name__ == "__main__":
    build()
