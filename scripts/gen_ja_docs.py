# -*- coding: utf-8 -*-
"""生成日语版测试数据文档（非翻译用例专用）。

输出到 _gencoderepo/documents_ja/：
- retrieval/R-01..R-10.txt（检索）
- extraction/X-01..X-15.txt（抽取：请求书/合同）
- reports/M-05-01..02.txt（摘要）
- manifest.json（事实清单：title/category/date/fields/qa）
"""
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_gencoderepo"))
OUT = os.path.join(ROOT, "documents_ja")

RETRIEVAL = [
    ("R-01", "バックアップ監視ソフトウェア開発技術サービス仕様書", "要件", "2024年6月",
     "本仕様書は、バックアップ監視ソフトウェアの開発技術サービスについて定める。対象システムは、企業の重要データを日次でバックアップし、監視画面から状態を確認できる。"),
    ("R-02", "技術提案書", "要件", "2024年7月",
     "本提案書は、顧客のデータ基盤刷新に向けた技術提案をまとめたものである。クラウド移行、運用監視、セキュリティ強化の三つを柱とする。"),
    ("R-03", "災害対策バックアップ管理システム監視ソフトウェア", "要件", "2024年8月",
     "本要件定義書は、災害対策用バックアップ管理システムの監視ソフトウェアに求められる機能を定義する。遠隔地への複製と復旧手順の自動化を含む。"),
    ("R-04", "技術設計書", "設計", "2024年9月",
     "本設計書は、監視エージェントと管理サーバ間の通信方式、データ保存方式、障害時のフェイルオーバー手順を記述する。"),
    ("R-05", "ICTプロジェクト計画書", "提案", "2024年6月",
     "本計画書は、ICT基盤整備プロジェクトの目的、範囲、スケジュール、体制を整理したものである。2024年6月に策定された。"),
    ("R-06", "機密文書", "報告", "2024年6月",
     "本報告書は、システム監査の結果をまとめた機密文書である。指摘事項と改善計画を記載する。"),
    ("R-07", "【正本】運用引継書", "報告", "2024年11月",
     "本引継書は、運用チームの交代に伴う引継ぎ事項をまとめた正本である。監視手順、連絡体制、既知の障害を記載する。"),
    ("R-08", "別紙13：サービス提案", "提案", "2024年10月",
     "本別紙は、サービス提案の詳細として、SLA、サポート体制、料金体系を示す。"),
    ("R-09", "別紙13：サービス提案（改訂版）", "提案", "2024年10月",
     "本別紙は、サービス提案の改訂版であり、前版のSLA条件と料金体系を更新したものである。"),
    ("R-10", "運用マニュアル", "マニュアル", "2024年12月",
     "本マニュアルは、監視システムの日常運用、アラート対応、バックアップ確認の手順を説明する。"),
]

EXTRACTION = [
    ("X-01", "59585171", "株式会社サンプル", "911101085603814894", "150000", "2024-06-01"),
    ("X-02", "76327003", "株式会社テスト", "91110105MA0052U868", "230000", "2024-06-15"),
    ("X-03", "86227634", "株式会社オーロラ", "91110108MA01ABCD12", "98000", "2024-07-02"),
    ("X-04", "01870315", "株式会社みらい", "91110105MA02EFGH34", "450000", "2024-07-20"),
    ("X-05", "45544258", "株式会社さくら", "91110106MA03IJKL56", "120000", "2024-08-05"),
    ("X-06", "45544257", "株式会社ひかり", "91110107MA04MNOP78", "76000", "2024-08-18"),
    ("X-07", "33221100", "株式会社そら", "91110109MA05QRST90", "310000", "2024-09-01"),
    ("X-08", "77889900", "株式会社かぜ", "91110110MA06UVWX12", "52000", "2024-09-12"),
    ("X-09", "11223344", "株式会社もり", "91110111MA07YZAB34", "640000", "2024-10-03"),
    ("X-10", "55667788", "株式会社うみ", "91110112MA08CDEF56", "87000", "2024-10-21"),
    ("X-11", "99001122", "株式会社やま", "91110113MA09GHIJ78", "195000", "2024-11-06"),
    ("X-12", "33445566", "株式会社かわ", "91110114MA10KLMN90", "260000", "2024-11-19"),
    ("X-13", "66778899", "株式会社にじ", "91110115MA11OPQR12", "41000", "2024-12-02"),
    ("X-14", "12345678", "株式会社ほし", "91110116MA12STUV34", "580000", "2024-12-16"),
    ("X-15", "87654321", "株式会社つき", "91110117MA13WXYZ56", "73000", "2025-01-08"),
]

REPORTS = [
    ("M-05-01", "サプライヤー管理システム ユーザーガイド",
     "本書は、調達担当者およびサプライヤーがサプライヤーライフサイクル管理システムを理解し、操作するためのユーザーマニュアルである。調達、契約、サプライヤー評価、変更管理の各機能を説明する。",
     [("用途", "ユーザーマニュアル"), ("対象", "サプライヤー")]),
    ("M-05-02", "データ分析レポート",
     "本レポートは、データ品質と分析結果をまとめた報告書である。データの完全性、重複、欠損の状況と、改善施策の効果を記載する。",
     [("用途", "データ分析"), ("種別", "レポート")]),
]


def main():
    os.makedirs(os.path.join(OUT, "retrieval"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "extraction"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "reports"), exist_ok=True)

    manifest = {"retrieval": [], "extraction": [], "reports": []}

    for rid, title, cat, date, body in RETRIEVAL:
        path = os.path.join(OUT, "retrieval", f"{rid}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"{title}\n\n分類: {cat}\n日付: {date}\n\n{body}\n")
        qa = [
            ["この文書のタイトル（名称）は何ですか？タイトルだけを答えてください。", [title]],
            ["この文書はどの種類（要件/設計/提案/マニュアル/報告/説明など）ですか？種類の言葉だけを答えてください。", [cat]],
        ]
        if rid in ("R-05", "R-06", "R-07"):
            qa[1] = ["文書中から日付（年月）を1つそのまま引用してください。", [date]]
        manifest["retrieval"].append({
            "case": rid, "file": f"documents_ja/retrieval/{rid}.txt",
            "title": title, "category": cat, "date": date, "qa": qa,
        })

    for xid, inv, company, tax, amount, date in EXTRACTION:
        path = os.path.join(OUT, "extraction", f"{xid}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(
                "請求書\n\n"
                f"請求書番号: {inv}\n"
                f"発行日: {date}\n"
                f"会社名: {company}\n"
                f"税番号: {tax}\n"
                f"金額: {amount} 円\n\n"
                "上記の金額を請求します。\n"
            )
        manifest["extraction"].append({
            "case": xid, "file": f"documents_ja/extraction/{xid}.txt",
            "fields": [["請求書番号", inv], ["会社名", company], ["税番号", tax], ["金額", amount]],
        })

    for mid, title, body, fields in REPORTS:
        path = os.path.join(OUT, "reports", f"{mid}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"{title}\n\n{body}\n\nキーワード: {', '.join(v for _, v in fields)}\n")
        manifest["reports"].append({
            "case": mid, "file": f"documents_ja/reports/{mid}.txt",
            "title": title, "fields": fields,
        })

    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print("generated:", OUT)
    print("retrieval", len(manifest["retrieval"]), "extraction", len(manifest["extraction"]), "reports", len(manifest["reports"]))


if __name__ == "__main__":
    main()
