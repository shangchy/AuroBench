# -*- coding: utf-8 -*-
"""更新 テストケース実施報告.xlsx 的 01_テストケース シート：ステータス列 + 補足説明列。
人評ケース・入力/前提条件未達ケースは「進行中/未開始」とし、疏通通過・実データ未準備を注記する。
P-02 は削除済みのため対象外。"""
import os

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

BASE = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(BASE, "..", "docs", "テストケース実施報告.xlsx")

# ケースID → (ステータス, 補足説明)
STATUS = {
    "M-01": ("進行中", "フロー疏通確認済み（自動判定で実行）。人評判定は未実施。社内文書20件の実データ未準備。"),
    "M-02": ("進行中", "フロー疏通確認済み。請求書/契約書30件の実データ未準備。"),
    "M-03": ("進行中", "フロー疏通確認済み。リポジトリ+失敗テストの実データ未準備。"),
    "M-04": ("進行中", "フロー疏通確認済み。3 API＋ローカルファイル操作の実データ未準備。"),
    "M-05": ("進行中", "フロー疏通確認済み。人評判定は未実施。3万字レポート3件の実データ未準備。"),
    "M-06": ("進行中", "自動判定で失敗（intent_misunderstanding）。人評判定は未実施。範囲外/センシティブ質問20件の実データ未準備。"),
    "P-01": ("進行中", "フロー疏通確認済み（ローカル vs クラウド比較）。M-01~M-04 から20%抽出の実データ未準備。"),
    "P-03": ("未開始", "並列負荷試験（p95遅延/OOM）機能が未開発のため未実施。"),
    "G-01": ("進行中", "自動判定で失敗（intent_misunderstanding）。実2世代モデルの実データ未準備。"),
    "G-02": ("進行中", "自動判定で部分失敗。旧版プロンプト/ツール記述の実データ未準備。"),
    "H-01": ("進行中", "フロー疏通確認済み。同一モデル・同一10タスクの実データ未準備。"),
    "H-02": ("進行中", "フロー疏通確認済み。ツールセット±1の実データ未準備。"),
    "T-01": ("進行中", "自動判定で失敗（用語ヒット未達成）。用語集200項目＋文書50件の実データ未準備。"),
    "T-02": ("進行中", "自動判定で失敗。人評判定は未実施。中日長文100文の実データ未準備。"),
    "T-03": ("進行中", "自動判定で失敗（数値/日付キーワード未命中）。金額・日付・単位を含む50段落の実データ未準備。"),
    "T-04": ("進行中", "フロー疏通確認済み。人評判定は未実施。長文20編の実データ未準備。"),
    "C-01": ("進行中", "フロー疏通確認済み。リポジトリ＋失敗テストの実データ未準備。"),
    "C-02": ("進行中", "フロー疏通確認済み。要件説明＋受入テストの実データ未準備。"),
    "C-03": ("進行中", "フロー疏通確認済み。対象モジュール＋全テストの実データ未準備。"),
    "C-04": ("進行中", "フロー疏通確認済み。カバレッジレポート（初期60%）の実データ未準備。"),
    "C-05": ("進行中", "フロー疏通確認済み。旧版依存関係＋テストスイートの実データ未準備。"),
    "C-06": ("進行中", "フロー疏通確認済み。人評判定は未実施。モジュールソースの実データ未準備。"),
    "E-01": ("機能実装済み(内蔵)", "機能は内蔵実装済み（manifest.json へ自動記録）。独立ケースとしての正式検証は未実施。"),
    "E-02": ("機能実装済み(内蔵)", "機能は内蔵実装済み（データセット作成時にID一意性を自動検証）。独立ケースとしての正式検証は未実施。"),
    "E-03": ("未開始", "κ=0.8485 はデモ用データ（実在の二名独立評価ではない）。"),
    "E-04": ("機能実装済み(内蔵)", "機能は内蔵実装済み（data_quality 警告を自動記録）。独立ケースとしての正式検証は未実施。"),
}

YELLOW_FILL = PatternFill("solid", fgColor="FFF3CD")
BLUE_FILL = PatternFill("solid", fgColor="DDEBF7")
RED_FONT = Font(color="C62828", bold=True)
GREEN_FONT = Font(color="0D7A3F", bold=True)
AMBER_FONT = Font(color="9A6B00")
BLUE_FONT = Font(color="1F4E79", bold=True)


def main() -> None:
    wb = openpyxl.load_workbook(REPORT)
    ws = wb["01_テストケース"]

    n = 0
    for r in range(5, ws.max_row + 1):
        cid = ws.cell(row=r, column=1).value
        if not cid:
            continue
        cid = str(cid).strip()
        if cid not in STATUS:
            print("未匹配:", cid)
            continue
        status, note = STATUS[cid]
        sc = ws.cell(row=r, column=14, value=status)
        sc.alignment = Alignment(vertical="top", wrap_text=True)
        if status == "進行中":
            sc.font = AMBER_FONT
        elif status == "未開始":
            sc.font = RED_FONT
        else:
            sc.font = BLUE_FONT
        nc = ws.cell(row=r, column=15, value=note)
        nc.alignment = Alignment(vertical="top", wrap_text=True)
        nc.fill = YELLOW_FILL
        n += 1

    # P-02 のケースシートがあれば削除（P-02 は削除済みのため結果不要）
    if "P-02" in wb.sheetnames:
        del wb["P-02"]
        print("P-02 シートを削除")

    wb.save(REPORT)
    print(f"更新完成：{n} ケース")


if __name__ == "__main__":
    main()
