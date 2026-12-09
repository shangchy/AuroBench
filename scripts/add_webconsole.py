# -*- coding: utf-8 -*-
"""以 中国製モデル検証週報-20261204(1).pptx 为基础，追加 Web 控制台设计/架构/截图（日文、图文并茂）。"""
import importlib.util
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("gpp", os.path.join(HERE, "gen_progress_ppt.py"))
gpp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gpp)

BASE = os.path.join(HERE, "..", "docs", "中国製モデル検証週報-20261204(1).pptx")
SHOTS = os.path.join(HERE, "..", "docs", "证据截图_ja")

MODULES = [
    ("モデル接続", "モデル設定・疎通テスト", "MCP 接続", "状態・ツール管理・起動/停止"),
    ("スクリプト実行", "評価タスク実行・進捗・結果", "モデル評価", "ランキング・失敗モード・証跡"),
    ("データセット管理", "問題型/タスク型の題集管理", "評価基準", "裁判 rubric（多次元・重み）"),
    ("ユーザー情報", "ユーザー CRUD・ロール割当", "権限設定", "RBAC（admin/evaluator/viewer）"),
    ("アクセス制御", "API Key・レート制限・白名単", "アクセスログ", "API 呼び出し監査"),
    ("操作ログ", "管理操作監査（追記のみ）", "", ""),
]

SHOT_LIST = [
    ("02_ダッシュボード.png", "ダッシュボード"),
    ("14_モデル追加.png", "モデル接続"),
    ("15_評価新規作成.png", "モデル評価（新規作成）"),
    ("17_軸1モデル_結果.png", "評価結果"),
]


def fix_name(prs):
    for slide in prs.slides:
        for sh in slide.shapes:
            if sh.has_text_frame:
                for par in sh.text_frame.paragraphs:
                    for run in par.runs:
                        if "AuroBench" in run.text:
                            run.text = run.text.replace("AuroBench", "AuraBench")


def add_slide_design(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    gpp.content_header(slide, "Web 管理コンソール（全体設計・機能構成）", "モデル・MCP・評価・データセット・権限・ログを統合管理する可視化管理画面（11 モジュール）")
    gpp.add_table(
        slide, 0.7, 1.3, 12.0,
        [["モジュール", "概要", "モジュール", "概要"]] + MODULES,
        [2.2, 3.8, 2.2, 3.8],
        font_size=12,
    )
    gpp.add_textbox(
        slide, 0.7, 5.9, 12.0, 0.9,
        [
            ("・評価エンジン（問題型＝ルール+LLMジャッジ／タスク型＝expected/verify/command）をバックエンドに内蔵。", 12, False, gpp.GRAY),
            ("・モデル接続は ollama（ローカル）／ LiteLLM（ゲートウェイ）／ クラウド API に対応。", 12, False, gpp.GRAY),
        ],
    )


def add_slide_arch(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    gpp.content_header(slide, "Web コンソール 技術アーキテクチャ", "React + FastAPI + PostgreSQL + Docker のレイヤー構成")
    gpp.add_box(slide, 0.9, 1.35, 11.5, 0.75, "フロントエンド SPA", "React 18 + TypeScript + Ant Design 5", fill=gpp.ACCENT)
    gpp.add_textbox(slide, 0.9, 2.12, 11.5, 0.32, [("↓ HTTPS（Nginx）／ JWT", 11, True, gpp.GRAY)], align=PP_ALIGN.CENTER)
    gpp.add_box(slide, 0.9, 2.45, 11.5, 0.95, "バックエンド API（FastAPI）", "Controller → Service → Repository → ORM｜認証・RBAC・監査ログ", fill=gpp.ACCENT_DARK)
    gpp.add_textbox(slide, 0.9, 3.42, 11.5, 0.32, [("↓ SQLAlchemy                    ↓ HTTP／サブプロセス", 11, True, gpp.GRAY)], align=PP_ALIGN.CENTER)
    gpp.add_box(slide, 0.9, 3.75, 5.6, 0.75, "PostgreSQL 16", "ユーザー・ロール・モデル・評価・ログ", fill=RGBColor(0x6A, 0x9B, 0xD1))
    gpp.add_box(slide, 6.8, 3.75, 5.6, 0.75, "外部システム統合", "LiteLLM · ollama · MCP · scripts/eval", fill=RGBColor(0x6A, 0x9B, 0xD1))
    gpp.add_table(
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


def add_slide_shots(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    gpp.content_header(slide, "代表的な画面（スクリーンショット）", "Web 管理コンソールの主要画面")
    positions = [(1.5, 1.32), (7.0, 1.32), (1.5, 4.3), (7.0, 4.3)]
    w = 4.4
    for (fname, cap), (x, y) in zip(SHOT_LIST, positions):
        gpp.add_textbox(slide, x, y, w, 0.28, [(cap, 11, True, gpp.ACCENT_DARK)], align=PP_ALIGN.CENTER)
        path = os.path.join(SHOTS, fname)
        if os.path.exists(path):
            slide.shapes.add_picture(path, Inches(x), Inches(y + 0.3), width=Inches(w))


def main():
    prs = Presentation(BASE)
    fix_name(prs)
    gpp._PAGE = len(prs.slides._sldIdLst)
    add_slide_design(prs)
    add_slide_arch(prs)
    add_slide_shots(prs)
    prs.save(BASE)
    print("done, slides:", len(prs.slides._sldIdLst))


if __name__ == "__main__":
    main()
