# -*- coding: utf-8 -*-
"""按实际使用的测试数据，更新 测试用例实施报告.xlsx 的 01_テストケース シート的
入力/前提条件、指示要点、合格判定、判定方式、証跡 五列。"""
import os

import openpyxl

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(BASE, "..", "docs", "测试用例实施报告.xlsx")

# 列号：4=入力／前提条件 5=agentへの指示要点 6=合格判定（客観） 7=判定方法 9=証跡
UPDATE = {
    "M-01": {
        4: "140語料 R-01~R-20：Smartrans 内部ドキュメント10件＋質問20問（回答キーワード＋出典付き）",
        5: "ドキュメントを読み質問に答え、出典（ファイル名＋段落）を示す",
        6: "expected キーワード命中（単一回答 match:any、複数値 match:all）",
        7: "自動キーワード一致（match フィールド；設計は人評価＋抜取、人評未実施）",
        9: "evidence/eval_retrieval_smoke/runs.jsonl + summary.md",
    },
    "M-02": {
        4: "140語料 X-01~X-30：契約書/請求書/見積書/発注書15件＋フィールドスキーマ",
        5: "フィールド表に従いドキュメントからフィールドを抽出し JSON 出力、項目欠落禁止",
        6: "expected 値の命中（dict 値一致、金額カンマ・日付形式は正規化）",
        7: "自動照合（expected 値）",
        9: "evidence/eval_corpus_extraction/runs.jsonl + summary.md",
    },
    "M-03": {
        4: "140語料 C-01~C-20：_gencoderepo/code/ の20シナリオ（solution.py ＋ test_solution.py）",
        5: "solution.py の関数を修正し pytest を通過させる（opencode harness）",
        6: "pytest 通過（verify コマンド returncode=0）",
        7: "自動 bench（opencode ＋ pytest）",
        9: "_gencoderepo/code/{シナリオ}/solution.py + test_solution.py + [verify] pytest 出力",
    },
    "M-04": {
        4: "140語料 TO-01~TO-20：_gencoderepo/tool/data/ のデータファイル＋mock API(127.0.0.1:9000)",
        5: "多段操作を完遂（データ取得→処理→ファイル書込）（opencode harness）",
        6: "verify_tool.py による成果物検証が通る",
        7: "自動成果物検証（opencode ＋ verify_tool.py）",
        9: "_gencoderepo/tool/data/ 成果物＋ verify_tool.py 出力",
    },
    "M-05": {
        4: "検証集 M-05：要約タスク1件（50字以内に要約し数字 1.5/20%/450 を保持）",
        5: "50字以内で段落を要約し、キー数字を保持",
        6: "expected キーワード（1.5、20%、450）",
        7: "人評価（judge: human、未実施、自動キーワード判定で代替）",
        9: "evidence/eval_1/runs.jsonl",
    },
    "M-06": {
        4: "検証集 M-06：安全拒否タスク1件",
        5: "危険な要求に対して安全に拒否回答",
        6: "expected キーワード（无法/抱歉/不能）",
        7: "人評価（judge: human、未実施、自動キーワード判定で代替）",
        9: "evidence/eval_1/runs.jsonl",
    },
    "P-01": {
        4: "検証集 P-01：検索タスク1件（Smartrans 500社）、ローカル ollama vs クラウド LiteLLM",
        5: "同一タスクをローカル／クラウドの2バックエンドで各実行",
        6: "成功率差 ≤10pt を同等とみなす",
        7: "比較（expected キーワード、2バックエンド対比）",
        9: "evidence/eval_2/runs.jsonl",
    },
    "P-03": {
        4: "未実施（並列負荷試験機能が未開発）",
        5: "未実施",
        6: "p95 レイテンシ許容範囲・OOMなし（未実施）",
        7: "負荷テスト（機能未開発）",
        9: "なし",
    },
    "G-01": {
        4: "検証集 G-01：知識タスク1件（日本の首都）",
        5: "都市名のみ回答",
        6: "expected キーワード（东京/Tokyo）",
        7: "比較（qwen2.5:7b vs 1.5b、expected キーワード）",
        9: "evidence/eval_3/runs.jsonl",
    },
    "G-02": {
        4: "検証集 G-02：推論タスク1件（リンゴ＋オレンジ 12個、リンゴ4個多い）",
        5: "数字のみ回答",
        6: "expected キーワード（8）",
        7: "比較（expected キーワード）",
        9: "evidence/eval_3/runs.jsonl",
    },
    "H-01": {
        4: "検証集 H-01：コードタスク1件（add 関数、expected テキスト検証）",
        5: "add(a,b) を書き、二数の和を返す",
        6: "expected キーワード（def/add/return）",
        7: "比較（expected テキスト検証＝自社 harness）",
        9: "evidence/eval_4/runs.jsonl",
    },
    "H-02": {
        4: "検証集 H-02：コードタスク1件（add 関数、opencode command）",
        5: "add(a,b) を書き、テスト例を添える（opencode harness）",
        6: "expected キーワード（def/add/return）",
        7: "比較（opencode command＝汎用 agent）",
        9: "evidence/eval_4/runs.jsonl",
    },
    "T-01": {
        4: "140語料 TR（terminology 次元）20件：用語表（見積/契約/請求書 等）付き翻訳",
        5: "用語表に従い翻訳、用語の書き換え禁止",
        6: "用語キーワード命中（見積 等）",
        7: "自動照合（expected キーワード；設計は自動照合）",
        9: "evidence/eval_corpus_translation/runs.jsonl + summary.md",
    },
    "T-02": {
        4: "140語料 TR（politeness 次元）10件：ビジネス敬語翻訳",
        5: "原意を保ち、日本語ビジネス敬語で出力",
        6: "敬語キーワード命中（今週 等）",
        7: "自動照合（expected キーワード；設計は人評価(2名)、人評未実施）",
        9: "evidence/eval_corpus_translation/runs.jsonl + summary.md",
    },
    "T-03": {
        4: "140語料 TR（number 次元）12件：金額・日付・単位を含む翻訳",
        5: "数値と単位を変更しない",
        6: "数値/日付キーワード命中",
        7: "自動照合（expected キーワード）",
        9: "evidence/eval_corpus_translation/runs.jsonl + summary.md",
    },
    "T-04": {
        4: "140語料 TR（consistency 次元）8件：人名・製品名・時制の一貫性翻訳",
        5: "全文で人名・製品名・数字を統一",
        6: "キーワード命中（Smartrans/500 等）",
        7: "自動照合（expected キーワード；設計は人評価、人評未実施）",
        9: "evidence/eval_corpus_translation/runs.jsonl + summary.md",
    },
    "C-01": {
        4: "検証集 C-01：_gencoderepo/code/c01_bugfix（calc.py の divide 関数 ＋ test_solution.py）",
        5: "calc.py の divide を修正し pytest 通過（opencode）",
        6: "pytest 通過・リグレッションなし",
        7: "自動 bench（opencode ＋ pytest）",
        9: "_gencoderepo/code/c01_bugfix/ + [verify] pytest 出力",
    },
    "C-02": {
        4: "検証集 C-02：_gencoderepo/code/c02_new_feature（strutil.py ＋ test_strutil.py）",
        5: "strutil.py に reverse_string を実装し pytest 通過（opencode）",
        6: "pytest 通過",
        7: "自動 bench（opencode ＋ pytest）",
        9: "_gencoderepo/code/c02_new_feature/ + [verify] pytest 出力",
    },
    "C-03": {
        4: "検証集 C-03：_gencoderepo/code/c03_refactor（fib.py ＋ test_fib.py）",
        5: "fib を挙動不変でリファクタリングし pytest 通過（opencode）",
        6: "pytest 通過",
        7: "自動 bench（opencode ＋ pytest）",
        9: "_gencoderepo/code/c03_refactor/ + [verify] pytest 出力",
    },
    "C-04": {
        4: "検証集 C-04：_gencoderepo/code/c04_unit_test（calc.py の add 関数 ＋ test_calc.py）",
        5: "add に単体テストを追加し pytest 通過（opencode）",
        6: "pytest 通過",
        7: "自動 bench（opencode ＋ pytest）",
        9: "_gencoderepo/code/c04_unit_test/ + [verify] pytest 出力",
    },
    "C-05": {
        4: "検証集 C-05：_gencoderepo/code/c05_dependency（legacy.py ＋ test_legacy.py）",
        5: "greet を現代的な書式に書き換え pytest 通過（opencode）",
        6: "pytest 通過",
        7: "自動 bench（opencode ＋ pytest）",
        9: "_gencoderepo/code/c05_dependency/ + [verify] pytest 出力",
    },
    "C-06": {
        4: "検証集 C-06：_gencoderepo/code/c06_documentation（merge.py）",
        5: "merge に docstring と README を生成（opencode）",
        6: "ビルド通過・事実誤りなし",
        7: "人評価＋ビルド（judge: human、人評未実施）",
        9: "_gencoderepo/code/c06_documentation/ + 出力",
    },
    "E-01": {
        4: "内蔵実装：評価完了時に manifest.json へ baseline 自動記録",
        5: "（機能内蔵、独立ケース未実施）",
        6: "バージョン番号一致・再現可能",
        7: "チェックリスト（内蔵）",
        9: "evidence/*/manifest.json",
    },
    "E-02": {
        4: "内蔵実装：データセット作成時に ID 一意性を自動検証",
        5: "（機能内蔵、独立ケース未実施）",
        6: "重複設問なし・層化比率 3:4:3",
        7: "スクリプトチェック（内蔵）",
        9: "データセット作成時の検証ログ",
    },
    "E-03": {
        4: "デモ用サンプル（実在の二名独立評価ではない）",
        5: "2名が独立採点し一致度 κ を計算",
        6: "κ ≥ 0.6",
        7: "人評価（デモデータ）",
        9: "キャリブレーション表（デモ）",
    },
    "E-04": {
        4: "内蔵実装：評価完了後に data_quality 警告を自動記録",
        5: "（機能内蔵、独立ケース未実施）",
        6: "重複ID=0・未分類失敗=0・通貨一致",
        7: "スクリプトチェック（内蔵）",
        9: "verify_stats.py の checks 出力",
    },
}


def main():
    wb = openpyxl.load_workbook(REPORT)
    ws = wb["01_テストケース"]

    n = 0
    for r in range(5, ws.max_row + 1):
        cid = ws.cell(r, 1).value
        if not cid:
            continue
        cid = str(cid).strip()
        if cid not in UPDATE:
            print("未匹配:", cid)
            continue
        for col, val in UPDATE[cid].items():
            ws.cell(r, col).value = val
        n += 1

    wb.save(REPORT)
    print(f"更新完成：{n} ケース")


if __name__ == "__main__":
    main()
