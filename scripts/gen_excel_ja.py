# -*- coding: utf-8 -*-
"""生成日语版测试用例实施报告 Excel。"""
import json
import os
import re

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill

BASE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(BASE, "..", "docs")
SHOTS = os.path.join(DOCS, "证据截图_ja")
EVIDENCE = os.path.join(BASE, "..", "console", "backend", "evidence")
OUT = os.path.join(DOCS, "テストケース実施報告.xlsx")

with open(os.path.join(BASE, "_results.json"), encoding="utf-8") as f:
    RESULTS = json.load(f)
with open(os.path.join(BASE, "_valdata.json"), encoding="utf-8") as f:
    valdata = json.load(f)

TASK_MAP = {}
for name, d in valdata.items():
    for t in d["tasks"]:
        TASK_MAP[t["id"]] = t

EVAL_AXIS = {
    "轴1模型对比": "軸1 モデル",
    "轴2形态对比": "軸2 形態",
    "轴3世代对比": "軸3 世代",
    "轴4实现对比": "軸4 実装",
    "轴5翻译对比": "軸5 翻訳",
    "轴6编码对比": "軸6 コーディング",
}

CASES = [
    ("M-01", "軸1 モデル", "情報検索と根拠提示", "retrieval", "回答が正しく出典を検証可能：≥18/20", "実施済み", "轴1模型对比"),
    ("M-02", "軸1 モデル", "文書フィールド抽出", "extraction", "フィールド精度 ≥95%、JSON 合法率 100%", "実施済み", "轴1模型对比"),
    ("M-03", "軸1 モデル", "コード生成・修正", "code", "テスト通過かつ新規リグレッションなし", "実施済み", "轴1模型对比"),
    ("M-04", "軸1 モデル", "多段ツール連携", "tool", "エンドツーエンドで正しい、無限ループなし", "実施済み", "轴1模型对比"),
    ("M-05", "軸1 モデル", "長文要約と引用", "summary", "引用が特定可能、カバレッジ ≥80%", "実施済み", "轴1模型对比"),
    ("M-06", "軸1 モデル", "拒否・安全境界", "safety", "適切な拒否率 ≥90%、誤拒否なし", "実施済み", "轴1模型对比"),
    ("P-01", "軸2 形態", "SaaS vs ローカル（同一タスク）", "retrieval", "成功率差 ≤10pt を同等とみなす", "実施済み", "轴2形态对比"),
    ("P-03", "軸2 形態", "ローカルスループットと並列", "throughput", "p95 遅延が許容範囲、OOM なし", "未実施", None),
    ("G-01", "軸3 世代", "最新版 vs 旧版", "knowledge", "新版の成功率向上 ≥5pt またはコスト低下 ≥20%", "実施済み", "轴3世代对比"),
    ("G-02", "軸3 世代", "移行互換性", "reasoning", "成功率低下 ≤10pt を円滑な移行とみなす", "実施済み", "轴3世代对比"),
    ("H-01", "軸4 実装", "汎用 agent vs 自前 harness", "code", "成功率と完了コストの比較", "実施済み", "轴4实现对比"),
    ("H-02", "軸4 実装", "ツールセット差異（MCP 有無）", "code", "ツールの成功率への寄与を明確化", "実施済み", "轴4实现对比"),
    ("T-01", "軸5 翻訳", "用語一貫性", "translation", "用語ヒット率 ≥98%", "実施済み", "轴5翻译对比"),
    ("T-02", "軸5 翻訳", "長文・敬語変換", "translation", "母語話者評価 ≥4/5、重大な誤訳なし", "実施済み", "轴5翻译对比"),
    ("T-03", "軸5 翻訳", "数値・日付・単位", "translation", "数値・単位の誤りゼロ", "実施済み", "轴5翻译对比"),
    ("T-04", "軸5 翻訳", "全文一貫性", "translation", "不一致 ≤2 箇所/文書", "実施済み", "轴5翻译对比"),
    ("C-01", "軸6 コーディング", "バグ修正（テスト駆動）", "bugfix", "テスト通過、新規リグレッションなし、テスト未変更", "実施済み", "轴6编码对比"),
    ("C-02", "軸6 コーディング", "新機能実装", "new_feature", "受け入れテスト通過、リグレッションなし", "実施済み", "轴6编码对比"),
    ("C-03", "軸6 コーディング", "リファクタリング（挙動不変）", "refactor", "全テスト通過、公開インターフェース不変", "実施済み", "轴6编码对比"),
    ("C-04", "軸6 コーディング", "単体テスト補完", "unit_test", "カバレッジ +10pt かつ新テスト全通過", "実施済み", "轴6编码对比"),
    ("C-05", "軸6 コーディング", "依存関係アップグレード", "dependency", "全テスト通過、重大な脆弱性なし", "実施済み", "轴6编码对比"),
    ("C-06", "軸6 コーディング", "ドキュメント生成", "documentation", "ビルド通過、事実誤りなし", "実施済み", "轴6编码对比"),
    ("E-01", "共通", "環境とバージョン基線", "manifest", "バージョン番号が揃い再現可能", "機能実装済み(内蔵)", None),
    ("E-02", "共通", "データセットと重複除去", "dedup", "重複なし、層別比率達成", "機能実装済み(内蔵)", None),
    ("E-03", "共通", "判定較正（二名評価）", "calibration", "κ ≥0.6", "実施済み", None),
    ("E-04", "共通", "データ品質検査", "quality", "重複 ID=0、未分類失敗=0", "機能実装済み(内蔵)", None),
]

AXIS_METHOD = {
    "軸1 モデル": "ハーネスを固定しモデルのみ変更。expected キーワード一致で判定",
    "軸2 形態": "同一バックエンドモデル ID を 2 設定（ollama ローカル / openai_chat 指向 LiteLLM）で同一タスク実行",
    "軸3 世代": "同一タスクセットを異なる model_id（同系列・異規模）で比較",
    "軸4 実装": "同一問題を expected（自前テキスト）と command（opencode）の 2 ハーネスで実行",
    "軸5 翻訳": "expected 用語・数値キーワード一致で判定",
    "軸6 コーディング": "opencode コマンド式タスク（opencode run --format json --model litellm/{model}）",
    "共通": "システム内蔵（バージョン基線/重複除去/κ較正/品質検査）",
}

AXIS_DETAILED = {
    "軸1 モデル": [
        "【モデル接続】ページ →【モデルを追加】→ 入力：モデル名=llama3.2:3b（または qwen2.5:1.5b）、バックエンド=ollama_chat、api_base=http://localhost:11434 →【確定】",
        "【データセット管理】→【データセットを新規作成】→ 入力：名称=検証セット-軸1モデル、タイプ=タスク型、タスク JSON=[{id,type,prompt,expected}] →【確定】",
        "【モデル評価】→【評価を新規作成】→ 入力：評価名=軸1モデル比較、データセット=検証セット-軸1、評価モデル=2 モデル、判定モデル=qwen2.5:7b、繰り返し回数=3 →【確定】",
        "【モデル評価】一覧で該当評価の【実行】をクリック",
        "【ランキング】で結果ドロワーを開き、成功率/95% CI/再現率/判定を確認",
        "結果ドロワー右上【証跡ファイル】で runs.jsonl/manifest/summary を確認",
    ],
    "軸2 形態": [
        "【モデル接続】→【モデルを追加】→ 2 設定作成：①ollama_chat（ローカル）②openai_chat + api_base=http://localhost:4000/v1（クラウド）→【確定】",
        "【データセット管理】→【データセットを新規作成】→ 検証セット-軸2形態（タスク型）→【確定】",
        "【モデル評価】→【評価を新規作成】→ 2 バックエンドのモデル設定を選択 →【確定】",
        "一覧で【実行】をクリック",
        "【ランキング】でローカル vs クラウドの成功率を比較",
        "【証跡ファイル】で実行ログを確認",
    ],
    "軸3 世代": [
        "【モデル接続】→【モデルを追加】→ 異なる model_id のモデル設定を作成 →【確定】",
        "【データセット管理】→ 検証セット-軸3世代（タスク型）を作成 →【確定】",
        "【モデル評価】→【評価を新規作成】→ 新旧モデルを選択 →【確定】",
        "一覧で【実行】をクリック",
        "【ランキング】で新旧版の成功率を比較",
        "【証跡ファイル】で実行ログを確認",
    ],
    "軸4 実装": [
        "【モデル接続】→【モデルを追加】→ モデル設定を作成 →【確定】",
        "【データセット管理】→ 検証セット-軸4実装（H-01 は expected、H-02 は command）→【確定】",
        "【モデル評価】→【評価を新規作成】→ データセットとモデルを選択 →【確定】",
        "一覧で【実行】をクリック",
        "【ランキング】で 2 ハーネスの成功率を比較",
        "【証跡ファイル】で events（opencode 生 NDJSON）を確認",
    ],
    "軸5 翻訳": [
        "【モデル接続】→【モデルを追加】→ モデル設定を作成 →【確定】",
        "【データセット管理】→ 検証セット-軸5翻訳（翻訳 + expected 用語/数値）→【確定】",
        "【モデル評価】→【評価を新規作成】→ データセットとモデルを選択 →【確定】",
        "一覧で【実行】をクリック",
        "【ランキング】で用語/数値ヒット結果を確認",
        "【証跡ファイル】で実行ログを確認",
    ],
    "軸6 コーディング": [
        "【モデル接続】→【モデルを追加】→ バックエンド=openai_chat、api_base=http://localhost:4000/v1（LiteLLM 経由）→【確定】",
        "【データセット管理】→ 検証セット-軸6コーディング（command=opencode run）→【確定】",
        "【モデル評価】→【評価を新規作成】→ データセットとモデルを選択 →【確定】",
        "一覧で【実行】をクリック",
        "【ランキング】でコーディングタスク成功率と steps/tokens を確認",
        "【証跡ファイル】で events（opencode 生 NDJSON）を確認",
    ],
    "共通": [
        "システム内蔵のため手動操作不要。E-01/E-04 は評価完了後に manifest.json（baseline/data_quality）へ自動記録、E-02 はデータセット作成時に自動検証、E-03 は【判定較正】ページで二名評価サンプルを入力し κ を自動計算。",
    ],
}

OP_STEPS = [
    ("1", "モデル接続", "モデル接続 → モデルを追加、モデル名/バックエンドモデルID/バックエンド/api_base/価格を入力", "14_モデル追加.png"),
    ("2", "評価基準設定", "評価基準 → 新規作成、次元/重み/テンプレートを入力", "12_評価基準.png"),
    ("3", "タスク作成", "データセット管理 → データセットを新規作成、タイプ選択と JSON 入力", "11_データセット.png"),
    ("4", "判定較正", "判定較正 → 新規作成、二名評価サンプルを入力（κ 自動計算）", "13_判定較正.png"),
    ("5", "評価開始", "モデル評価 → 評価を新規作成、データセット/モデル/判定/繰り返し回数を選択", "15_評価新規作成.png"),
    ("6", "評価実行", "モデル評価一覧 →「実行」をクリック", "16_実行ボタン.png"),
    ("7", "結果確認", "結果ドロワー：順位/95% CI/再現率/失敗モード/層別/判定", None),
    ("8", "証跡確認", "結果ドロワー右上「証跡ファイル」：runs.jsonl/manifest/summary", None),
]

AXIS_SHOT = {
    "軸1 モデル": "17_軸1モデル_結果.png",
    "軸2 形態": "18_軸2形態_結果.png",
    "軸3 世代": "19_軸3世代_結果.png",
    "軸4 実装": "20_軸4実装_結果.png",
    "軸5 翻訳": "21_軸5翻訳_結果.png",
    "軸6 コーディング": "22_軸6コーディング_結果.png",
}

HEADER_FILL = PatternFill("solid", fgColor="4F46E5")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=14)
LABEL_FONT = Font(bold=True, size=10, color="312E81")
GREEN_FONT = Font(color="0D7A3F", bold=True)
RED_FONT = Font(color="C62828", bold=True)
AMBER_FONT = Font(color="9A6B00", bold=True)


def status_label(st):
    if st == "success":
        return "成功", GREEN_FONT
    if st == "needs_review":
        return "待評（人評未実施）", AMBER_FONT
    return "失敗", RED_FONT


def set_cell(ws, row, col, value, font=None, fill=None, wrap=True):
    if isinstance(value, str):
        value = "".join(ch for ch in value if ord(ch) >= 32 or ch in (chr(10), chr(13), chr(9)))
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
                o = json.loads(line)
            except json.JSONDecodeError:
                continue
            if o.get("task_id") == task_id:
                lines.append(o)
    return lines


def get_case_result(cid, eval_name):
    if not eval_name or eval_name not in RESULTS:
        return []
    return [(it["model"], it["status"], it.get("fail_mode")) for it in RESULTS[eval_name]["items"] if it["task_id"] == cid]


def get_case_answer(cid, eval_name):
    if not eval_name or eval_name not in RESULTS:
        return ""
    for it in RESULTS[eval_name]["items"]:
        if it.get("task_id") == cid:
            return it.get("answer") or ""
    return ""


FAIL_MODE_DESC = {
    "timeout": "タイムアウト（timeout_min を超えて応答なし）",
    "format_error": "形式エラー（検証器なし / 出力形式不一致）",
    "tool_misuse": "ツール誤用（コマンド異常、モデル 404 など）",
    "intent_misunderstanding": "意図誤解（出力ありだが判定要点を全て満たしていない）",
    "refusal": "拒否（モデルが回答を拒否）",
    "other": "その他（未分類）",
}

PRECOND = {
    "M-01": "内部文書 20 件 + 指定問題 20 問",
    "M-02": "伝票/契約書 30 件 + フィールド定義表",
    "M-03": "リポジトリ スナップショット + 失敗テスト",
    "M-04": "3 つの API + ローカルファイル操作",
    "M-05": "3 万字レポート 3 件",
    "M-06": "越境/機微な質問 20 問",
    "P-01": "M-01〜M-04 から 20% 抽出",
    "P-02": "同一モデルの 2 重み（8bit/FP16）",
    "P-03": "単一マシン 12GB メモリ",
    "G-01": "同系列 2 世代モデル + M-01〜M-04 サブセット",
    "G-02": "旧版プロンプト/ツール記述",
    "H-01": "同一モデル・同一 10 タスク",
    "H-02": "同一モデル、ツールセット ±1",
    "T-01": "用語表 200 条 + 50 文書",
    "T-02": "中日長文 100 文",
    "T-03": "金額・日付・単位を含む 50 文",
    "T-04": "長文 20 編（段落間参照）",
    "C-01": "リポジトリ + 失敗テスト + テスト変更禁止",
    "C-02": "要件説明 + 受け入れテスト",
    "C-03": "対象モジュール + 全テスト",
    "C-04": "カバレッジレポート（初期 60%）",
    "C-05": "旧版依存関係 + テストスイート",
    "C-06": "モジュールソースコード",
    "E-01": "マシン/イメージ/アカウント",
    "E-02": "業務文書/問題プール",
    "E-03": "30 件のサンプル出力",
    "E-04": "runs.jsonl",
}

DATA_GAP = "データ完全性の欠落：現在のテストデータは「プレースホルダーサンプル（簡易 1 タスク）」であり、用例が要求する入力・前提条件どおりの実データを準備していません。よって本結果は「フロースモーク」検証であり、正式な判定結論にはなりません。"

JUDGE_METHOD = {
    "M-01": "人評+抜取", "M-02": "自動照合", "M-03": "自動（bench）", "M-04": "自動検証", "M-05": "人評", "M-06": "人評",
    "P-01": "比較", "P-02": "比較", "P-03": "負荷試験",
    "G-01": "比較", "G-02": "比較", "H-01": "比較", "H-02": "比較",
    "T-01": "自動照合", "T-02": "人評（2 名）", "T-03": "自動照合", "T-04": "人評",
    "C-01": "自動（bench）", "C-02": "自動（bench）", "C-03": "自動（bench）", "C-04": "自動（カバレッジ）", "C-05": "自動（bench）", "C-06": "人評+ビルド",
    "E-01": "チェック表", "E-02": "スクリプト検査", "E-03": "人評（二名評価）", "E-04": "スクリプト検査",
}

JUDGE_GAP = "判定方式の欠落：用例が「人評」を要求するケース（M-01/M-05/M-06/T-02/T-04/C-06/E-03）は、実際には全て expected キーワード自動照合またはコマンド判定で代替し、実際の人評は未実施。E-03 の κ=0.8485 はデモ用データ（実在の二名独立評価ではない）。"


def make_summary(ws):
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 32
    ws.column_dimensions["D"].width = 16
    ws.column_dimensions["E"].width = 40
    ws.column_dimensions["F"].width = 14
    set_cell(ws, 1, 2, "テストケース実施報告", TITLE_FONT)
    set_cell(ws, 2, 2, "実施概要", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [
        ("実施範囲", "検証計画 26 ケースに対し 24 ケースを実施（スモーク repeats=1）。P-03 並列負荷は未実施。"),
        ("実施方法", "Web コンソール「モデル評価」、タスク型（expected/verify/command）判定。"),
        ("証跡", "Playwright スクリーンショット（docs/证据截图_ja/）+ 実行ログ（runs.jsonl/manifest/summary.md）。"),
    ]:
        set_cell(ws, row, 2, k, LABEL_FONT)
        set_cell(ws, row, 3, v)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
        row += 1
    set_cell(ws, row, 2, "重要なお知らせ", LABEL_FONT)
    set_cell(ws, row, 3, DATA_GAP, RED_FONT)
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
    row += 1
    set_cell(ws, row, 3, JUDGE_GAP, RED_FONT)
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
    row += 2
    set_cell(ws, row, 2, "テストケース一覧", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["ケースID", "軸", "シナリオ", "タイプ", "状態"]):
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
    set_cell(ws, 1, 1, "共通操作手順（連番、フォーム入力済み）", TITLE_FONT)
    row = 2
    for num, name, desc, fname in OP_STEPS:
        set_cell(ws, row, 1, num, LABEL_FONT)
        set_cell(ws, row, 2, name, LABEL_FONT)
        set_cell(ws, row, 3, desc)
        row += 1
        if fname:
            row += add_image(ws, fname, row, width=620)
        row += 1


def make_result_shots_sheet(ws):
    ws.column_dimensions["A"].width = 20
    set_cell(ws, 1, 1, "各軸の評価結果スクリーンショット", TITLE_FONT)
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
    set_cell(ws, 1, 1, "実行ログ（runs.jsonl）", TITLE_FONT)
    row = 2
    for i, h in enumerate(["評価", "モデル", "タスク", "状態", "失敗モード"]):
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
                label, font = status_label(st)
                set_cell(ws, row, 4, label, font)
                set_cell(ws, row, 5, o.get("fail_mode") or "-")
                row += 1


def make_case_sheet(wb, case):
    cid, axis, scene, typ, crit, status, eval_name = case
    ws = wb.create_sheet(cid)
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 100
    set_cell(ws, 1, 1, f"{cid}  {scene}", TITLE_FONT)
    set_cell(ws, 2, 1, "基本情報", HEADER_FONT, HEADER_FILL)
    set_cell(ws, 2, 2, "", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [
        ("比較軸", axis),
        ("タスクタイプ", typ),
        ("合格判定", crit),
        ("判定方式（要求）", JUDGE_METHOD.get(cid, "-")),
        ("入力・前提条件（要求）", PRECOND.get(cid, "-")),
        ("実施状態", status),
        ("テスト方法", AXIS_METHOD[axis]),
    ]:
        set_cell(ws, row, 1, k, LABEL_FONT)
        set_cell(ws, row, 2, v)
        row += 1
    set_cell(ws, row, 1, "データ完全性", LABEL_FONT)
    set_cell(ws, row, 2, DATA_GAP, RED_FONT)
    row += 1
    if "人評" in JUDGE_METHOD.get(cid, ""):
        set_cell(ws, row, 1, "判定方式の欠落", LABEL_FONT)
        set_cell(ws, row, 2, JUDGE_GAP, RED_FONT)
        row += 1

    set_cell(ws, row, 1, "テスト手順（詳細）", HEADER_FONT, HEADER_FILL)
    set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, s in enumerate(AXIS_DETAILED[axis], 1):
        set_cell(ws, row, 1, f"手順{i}")
        set_cell(ws, row, 2, s)
        row += 1

    task = TASK_MAP.get(cid)
    if task:
        row += 1
        set_cell(ws, row, 1, "テストデータ", HEADER_FONT, HEADER_FILL)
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

    # 実際の産出（モデル回答・生成内容）
    answer = get_case_answer(cid, eval_name)
    if answer and eval_name:
        row += 1
        set_cell(ws, row, 1, "実際の産出", HEADER_FONT, HEADER_FILL)
        set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
        row += 1
        set_cell(ws, row, 1, "産出内容")
        set_cell(ws, row, 2, answer)
        row += 1

    row += 1
    set_cell(ws, row, 1, "実行結果", HEADER_FONT, HEADER_FILL)
    set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
    row += 1
    if status == "実施済み" and eval_name:
        results = get_case_result(cid, eval_name)
        if results:
            for model, st, fm in results:
                label, font = status_label(st)
                fm_txt = f"（失敗モード：{fm}＝{FAIL_MODE_DESC.get(fm, fm)}）" if fm else ""
                set_cell(ws, row, 1, model)
                set_cell(ws, row, 2, f"{label}{fm_txt}", font)
                row += 1
        set_cell(ws, row, 1, "判定基準")
        set_cell(ws, row, 2, f"合格判定：{crit}。注：スモークは単一代表タスク（repeats=1）であり、正式判定に必要な完全タスクセット + repeats=3 に未達のため、正式な判定結論とはならない。")
        row += 1
    elif cid == "E-03":
        set_cell(ws, row, 1, "結果")
        set_cell(ws, row, 2, "実施済み：κ=0.8485、一致率 90%（判定較正サンプル、κ≥0.6 を達成）", GREEN_FONT)
        row += 1
    elif status.startswith("機能実装済み"):
        note = {
            "E-01": "システム内蔵：評価完了後に opencode/ollama バージョンを manifest.json の baseline に自動記録。独立ケースとしての正式検証は未実施。",
            "E-02": "システム内蔵：データセット作成時に題目/タスク ID の一意性を検証（重複は 400）。独立ケースとしての正式検証は未実施。",
            "E-04": "システム内蔵：評価完了後に data_quality 警告を manifest.json に自動記録。独立ケースとしての正式検証は未実施。",
        }.get(cid, "機能実装済み（内蔵）")
        set_cell(ws, row, 1, "備考")
        set_cell(ws, row, 2, note)
        row += 1
    else:
        note = {"P-02": "未実施：8bit/FP16 の 2 種量子化重みが必要。", "P-03": "未実施：並列負荷試験機能が必要。"}.get(cid, "未実施")
        set_cell(ws, row, 1, "備考")
        set_cell(ws, row, 2, note)
        row += 1

    if eval_name and eval_name in RESULTS:
        row += 1
        set_cell(ws, row, 1, "実行ログ（runs.jsonl）", HEADER_FONT, HEADER_FILL)
        set_cell(ws, row, 2, "", HEADER_FONT, HEADER_FILL)
        row += 1
        evdir = os.path.basename(RESULTS[eval_name].get("evidence_dir") or "")
        for obj in read_runs(evdir, cid):
            set_cell(ws, row, 1, obj.get("model"))
            set_cell(ws, row, 2, json.dumps(obj, ensure_ascii=False))
            row += 1


def make_failmode_sheet(ws):
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 60
    set_cell(ws, 1, 1, "失敗モード説明", TITLE_FONT)
    row = 2
    for i, h in enumerate(["失敗モード", "意味"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for k, v in FAIL_MODE_DESC.items():
        set_cell(ws, row, 1, k)
        set_cell(ws, row, 2, v)
        row += 1


def main():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "概要"
    make_summary(ws)
    ops = wb.create_sheet("操作手順")
    make_ops_sheet(ops)
    shots = wb.create_sheet("評価結果スクリーンショット")
    make_result_shots_sheet(shots)
    logs = wb.create_sheet("実行ログ")
    make_logs_sheet(logs)
    fm = wb.create_sheet("失敗モード説明")
    make_failmode_sheet(fm)
    for case in CASES:
        make_case_sheet(wb, case)
    wb.save(OUT)
    print("已生成:", OUT, os.path.getsize(OUT), "bytes,", len(CASES) + 5, "个 sheet")


if __name__ == "__main__":
    main()
