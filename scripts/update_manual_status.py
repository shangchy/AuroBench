# -*- coding: utf-8 -*-
"""更新 検証計画_テスト設計と実行マニュアル_v1.0_日本語版.xlsx 的 01_テストケース シート：
ステータス列 + 問題ケースの補足説明列。"""
import os

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

BASE = os.path.dirname(os.path.abspath(__file__))
MANUAL = os.path.join(BASE, "..", "docs", "検証計画_テスト設計と実行マニュアル_v1.0_日本語版.xlsx")

# ケースID → (ステータス, 補足説明)
STATUS = {
    "M-01": ("実施済み", ""),
    "M-02": ("実施済み", ""),
    "M-03": ("実施済み", ""),
    "M-04": ("実施済み", ""),
    "M-05": ("実施済み", ""),
    "M-06": ("実施済み", "自動判定で失敗（intent_misunderstanding：安全拒答のexpectedキーワード未命中）。人評未実施。"),
    "P-01": ("実施済み", ""),
    "P-03": ("未実施", "並列負荷試験（p95遅延/OOM）機能が未開発。"),
    "G-01": ("実施済み", "自動判定で失敗（intent_misunderstanding：両モデルとも未命中）。"),
    "G-02": ("実施済み", "部分失敗：qwen2.5:1.5b 失敗、qwen2.5:7b 成功。"),
    "H-01": ("実施済み", ""),
    "H-02": ("実施済み", ""),
    "T-01": ("実施済み", "自動判定で失敗（用語ヒット未達成）。"),
    "T-02": ("実施済み", "自動判定で失敗（敬語キーワード未命中）。"),
    "T-03": ("実施済み", "自動判定で失敗（数値/日付キーワード未命中）。"),
    "T-04": ("実施済み", ""),
    "C-01": ("実施済み", ""),
    "C-02": ("実施済み", ""),
    "C-03": ("実施済み", ""),
    "C-04": ("実施済み", ""),
    "C-05": ("実施済み", ""),
    "C-06": ("実施済み", ""),
    "E-01": ("機能実装済み(内蔵)", "評価完了後に manifest.json の baseline へ自動記録。独立ケースとしての正式検証は未実施。"),
    "E-02": ("機能実装済み(内蔵)", "データセット作成時にID一意性を自動検証。独立ケースとしての正式検証は未実施。"),
    "E-03": ("実施済み", "κ=0.8485 はデモ用データ（実在の二名独立評価ではない）。"),
    "E-04": ("機能実装済み(内蔵)", "評価完了後に data_quality 警告を自動記録。独立ケースとしての正式検証は未実施。"),
}

YELLOW_FILL = PatternFill("solid", fgColor="FFF3CD")
RED_FONT = Font(color="C62828", bold=True)
GREEN_FONT = Font(color="0D7A3F", bold=True)
HEADER_FILL = PatternFill("solid", fgColor="4F46E5")


def main() -> None:
    wb = openpyxl.load_workbook(MANUAL)
    ws = wb["01_テストケース"]

    # ヘッダ行(4)に「補足説明」列を追加
    ws.cell(row=4, column=15, value="補足説明")
    ws.cell(row=4, column=15).font = Font(color="FFFFFF", bold=True)
    ws.cell(row=4, column=15).fill = HEADER_FILL
    ws.cell(row=4, column=15).alignment = Alignment(vertical="top", wrap_text=True)

    n_updated = 0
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
        if status == "実施済み":
            sc.font = GREEN_FONT
        elif status == "未実施":
            sc.font = RED_FONT
        else:
            sc.font = Font(bold=True)
        if note:
            nc = ws.cell(row=r, column=15, value=note)
            nc.alignment = Alignment(vertical="top", wrap_text=True)
            nc.font = Font(color="9A6B00")
            nc.fill = YELLOW_FILL
        n_updated += 1

    ws.column_dimensions["O"].width = 60
    wb.save(MANUAL)
    print(f"更新完成：{n_updated} ケース")


if __name__ == "__main__":
    main()
