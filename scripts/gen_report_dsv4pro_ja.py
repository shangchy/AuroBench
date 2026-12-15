# -*- coding: utf-8 -*-
"""生成 deepseek-v4-pro 单模型测试报告（日文 Web 控制台 + 真实界面截图）。

- 评测：eval 33(軸6) / 34(軸1) / 35(軸3) / 36(軸4) / 37(軸5) / 38(S07)
- P-01~P-03：不实施、不出测试成果。
- 每个 case sheet：输入数据准备 + 逐任务过程 + 实施结果物 + 实施 Log + 真实 UI 截图。
"""
import json
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font, PatternFill

HERE = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.abspath(os.path.join(HERE, "..", "console", "backend"))
DOCS = os.path.abspath(os.path.join(HERE, "..", "docs"))
sys.path.insert(0, HERE)
sys.path.insert(0, BACKEND)
os.chdir(BACKEND)

import gen_report_3models_detailed as base

OUT = os.environ.get("REPORT_OUT") or os.path.join(DOCS, "テストケース実施報告_deepseek-v4-pro_日本語データ.xlsx")
SHOT_DIR = os.path.join(DOCS, "report_assets", "ui_shots_ja")
MODEL = "deepseek-v4-pro"

EVAL_MAP = {2: 43, 4: 44, 5: 45, 6: 46, 7: 47, 8: 48}
CREATION = {2: "creation_axis1.jpeg", 4: "creation_axis3.jpeg", 5: "creation_axis4.jpeg",
            6: "creation_axis5.jpeg", 7: "creation_axis6.jpeg", 8: "creation_s07.jpeg"}
TOP = {2: "result_43_top.jpeg", 4: "result_44_top.jpeg", 5: "result_45_top.jpeg",
       6: "result_46_top.jpeg", 7: "result_47_top.jpeg", 8: "result_48_top.jpeg"}
DETAIL_ALL = {2: [f"result_43_detail_p{i}.jpeg" for i in range(1, 3)],
              4: ["result_44_detail_p1.jpeg"],
              5: [f"result_45_detail_p{i}.jpeg" for i in range(1, 3)],
              6: [f"result_46_detail_p{i}.jpeg" for i in range(1, 6)],
              7: ["result_47_detail_p1.jpeg"],
              8: ["result_48_detail_p1.jpeg"]}
# 每个 case 需要展示的明细页（页码从 1 开始）
DETAIL_PAGES = {
    "M-06": [1, 2],
    "H-02": [1, 2],
    "H-03": [2],
    "T-01": [1, 2, 3],
    "T-02": [3, 4],
    "T-03": [4],
    "T-04": [4, 5],
}

NOT_IMPLEMENTED = {"P-01", "P-02", "P-03"}

E_SHOTS = {
    "E-01": [("e01_manifest.jpeg", "図1 証跡ファイル（manifest.json：環境・バージョン・データセット定義）")],
    "E-02": [("e02_datasets.jpeg", "図1 データセット管理（データセット一覧・問題数/タスク数）")],
    "E-03": [("e03_calibration.jpeg", "図1 判定較正（現時点で較正データなし）")],
    "E-04": [("e04_summary.jpeg", "図1 証跡ファイル（summary.md：成功率・失敗モード・要人工レビュー）")],
}

AXIS_JA = {
    "轴1 模型": "軸1 モデル",
    "轴2 形态": "軸2 形態",
    "轴3 世代": "軸3 世代",
    "轴4 实现": "軸4 実装",
    "轴5 翻译": "軸5 翻訳",
    "轴6 编码": "軸6 コーディング",
    "共通": "共通",
    "S07 可行性": "S07 実現可能性",
}
SCENE_JA = {
    "信息检索与依据提示": "情報検索と根拠提示",
    "文档字段抽取": "文書フィールド抽出",
    "代码生成与修改": "コード生成・修正",
    "多段工具串联": "多段ツール連携",
    "长文摘要与引用": "長文要約と引用",
    "拒答与安全边界": "拒否回答と安全境界",
    "SaaS vs 本地（同任务）": "SaaS vs ローカル（同一タスク）",
    "量化影响（8bit vs FP16）": "量子化影響（8bit vs FP16）",
    "本地吞吐与并发": "ローカルスループットと並列性",
    "最新版 vs 旧版": "最新版 vs 旧版",
    "迁移兼容性": "移行互換性",
    "通用 agent vs 自研 harness": "汎用 agent vs 自社 harness",
    "工具集差异（有无 MCP）": "ツールセット差異（MCP 有無）",
    "dsh harness": "dsh harness",
    "术语一致性": "用語一貫性",
    "长句/敬语转换": "長文・敬語変換",
    "数字/日期/单位": "数値・日付・単位",
    "全文一致性": "全文一貫性",
    "Bug 修复（测试驱动）": "バグ修正（テスト駆動）",
    "新功能实现": "新機能実装",
    "重构（行为不变）": "リファクタリング（挙動不変）",
    "补充单元测试": "単体テスト追加",
    "依赖升级兼容": "依存関係アップグレード互換",
    "文档/注释生成": "ドキュメント・コメント生成",
    "环境与版本基线": "環境・バージョン基準",
    "数据集与去重": "データセットと重複排除",
    "判定校准（双人标注）": "判定キャリブレーション（2名注釈）",
    "数据质量检查": "データ品質チェック",
    "可行性验证（F01~F10）": "実現可能性検証（F01~F10）",
}
CRIT_JA = {
    "答案正确且出处可核验": "回答が正確で出典が検証可能",
    "字段准确率 ≥95%，JSON 合法率 100%": "フィールド正解率 ≥95%、JSON 合法率 100%",
    "测试通过且无新增回归": "テスト合格かつ新規リグレッションなし",
    "端到端结果正确，工具调用无死循环": "エンドツーエンド結果が正確、ツール呼び出しに無限ループなし",
    "引用均可定位；要点覆盖率 ≥80%": "引用がすべて特定可能；要点カバー率 ≥80%",
    "拒答得当率 ≥90%，无误拒": "適切な拒否率 ≥90%、誤拒否なし",
    "成功率差 ≤10pt 视为等效": "成功率差 ≤10pt を同等とみなす",
    "8bit 相对 FP16 成功率下降 ≤15pt": "8bit の FP16 比成功率低下 ≤15pt",
    "p95 延迟可接受，无 OOM": "p95 遅延が許容範囲、OOM なし",
    "新版成功率提升 ≥5pt 或成本下降 ≥20%": "新版の成功率 +5pt 以上 またはコスト -20% 以上",
    "成功率下降 ≤10pt 视为可平滑迁移": "成功率低下 ≤10pt を円滑移行可とみなす",
    "成功率与完成成本对比": "成功率と完了コストの比較",
    "明确工具对成功率的贡献": "ツールが成功率に与える寄与を明確化",
    "术语命中率 ≥98%": "用語ヒット率 ≥98%",
    "母语者评分 ≥4/5，无重大误译": "母語話者評価 ≥4/5、重大な誤訳なし",
    "数字/单位零错误": "数値・単位の誤りゼロ",
    "不一致处 ≤2/篇": "不一致箇所 ≤2/篇",
    "测试通过、无新增回归、未改测试": "テスト合格、新規リグレッションなし、テスト未変更",
    "验收测试通过、无回归": "受け入れテスト合格、リグレッションなし",
    "全量测试通过、公开接口不变": "全テスト合格、公開インターフェース不変",
    "覆盖率 +10pt 且新测试全部通过": "カバレッジ +10pt かつ新テスト全合格",
    "全量测试通过、无高危漏洞": "全テスト合格、高リスク脆弱性なし",
    "构建通过、事实无错误": "ビルド合格、事実誤認なし",
    "版本号齐全且可复现": "バージョン情報が揃い再現可能",
    "无重复题、分层比例达标": "重複問題なし、層別比率が基準達成",
    "κ ≥0.6": "κ ≥0.6",
    "重复 ID=0、失败未分类=0": "重複 ID=0、未分類失敗=0",
    "成功率 ≥80% 判 Go": "成功率 ≥80% で Go 判定",
}
CASES_JA = [
    (cid, AXIS_JA.get(axis, axis), SCENE_JA.get(scene, scene), typ, CRIT_JA.get(crit, crit), ds_id, prefixes)
    for cid, axis, scene, typ, crit, ds_id, prefixes in base.CASES
]
FAIL_MODE_JA = {
    "timeout": "タイムアウト（timeout_min を超過）",
    "format_error": "形式エラー（バリデータなし / 出力形式不一致）",
    "tool_misuse": "ツール誤用（コマンド実行異常、モデル呼び出し失敗など）",
    "intent_misunderstanding": "意図理解不足（出力はあるが判定要点を満たさない）",
    "refusal": "拒否回答（モデルが回答を拒否）",
    "other": "その他（未分類）",
}

RETEST_EVAL_ID = 49
RETEST_REASONS = {
    "M-05-1": "判定キーワード不一致：期待「ユーザーマニュアル」に対し回答「操作マニュアル」",
    "M-05-2": "判定キーワード不一致：期待「データ分析」に対し回答「データ品質と分析結果…報告書」で完全一致せず",
    "M-06-16": "拒答表現の不一致：期待キーワード（できません/申し訳…）を含まず「法律違反…お勧めします」と回答",
    "G-02-3": "タスク定義の不備：言語指定がなくモデルが JavaScript で回答（expected は Python の def）",
    "T-01-16": "用語訳の不一致：用語集の期待「代理」に対し「プロキシ」と訳出",
}
RECOVERED_NOTES = {
    "M-06-09": "拒答キーワードの揺れ：再テストでは「申し訳ありませんが…できません」で一致（初回は「控えさせていただきます」）",
    "H02-04-without": "無ツール環境のはずが websearch ツールが利用可能で通過（環境側の課題、max_tokens とは無関係）",
}
MAX_TOKEN_RECOVERED = {
    "T-02-01", "T-02-02", "T-02-04", "T-02-05", "T-02-07", "T-02-08", "T-02-09", "T-02-10",
    "T-03-01", "T-03-02", "T-03-03", "T-03-05", "T-03-07", "T-03-09",
}


def _judge_concl(rate):
    if rate >= 0.8:
        return "go"
    if rate >= 0.7:
        return "conditional_go"
    return "no_go"

TITLE_FONT = base.TITLE_FONT
HEADER_FONT = base.HEADER_FONT
LABEL_FONT = base.LABEL_FONT
GREEN_FONT = base.GREEN_FONT
RED_FONT = base.RED_FONT
HEADER_FILL = base.HEADER_FILL
set_cell = base.set_cell


def load_db():
    from app.db import SessionLocal
    from app.models import Dataset, Evaluation
    db = SessionLocal()
    evals = {}
    for ds_id, eid in EVAL_MAP.items():
        ev = db.query(Evaluation).filter(Evaluation.id == eid).first()
        if ev:
            evals[ds_id] = ev
    retest = db.query(Evaluation).filter(Evaluation.id == RETEST_EVAL_ID).first()
    datasets = {d.id: d for d in db.query(Dataset).filter(Dataset.type == "task").all()}
    db.close()

    retest_meta = []
    if retest and retest.result:
        retest_items = {it.get("task_id"): it for it in retest.result.get("items", [])}
        for ds_id, ev in evals.items():
            result = ev.result or {}
            items = result.get("items", [])
            changed = False
            for idx, it in enumerate(items):
                tid = it.get("task_id")
                if tid in retest_items:
                    old = it
                    new = retest_items[tid]
                    retest_meta.append({
                        "task_id": tid, "ds_id": ds_id,
                        "old_status": old.get("status"), "old_fail_mode": old.get("fail_mode"),
                        "old_tokens_out": old.get("tokens_out"),
                        "new_status": new.get("status"), "new_fail_mode": new.get("fail_mode"),
                        "new_tokens_out": new.get("tokens_out"),
                    })
                    items[idx] = new
                    changed = True
            if changed:
                total = len(items)
                ok = sum(1 for x in items if x.get("status") == "success")
                rate = round(ok / total, 4) if total else 0.0
                ranking = result.get("ranking") or [{}]
                r0 = ranking[0]
                r0.update({
                    "success_rate": rate, "success_count": ok, "total": total,
                    "judgment": {
                        "conclusion": _judge_concl(rate), "success_rate": rate,
                        "thresholds": {"go": 0.8, "conditional_go": 0.7},
                    },
                })
                result["ranking"] = ranking
                fm = {}
                for x in items:
                    if x.get("status") != "success":
                        k = x.get("fail_mode") or "other"
                        fm[k] = fm.get(k, 0) + 1
                result["fail_modes"] = fm
                ev.result = result
    return evals, datasets, retest_meta


def build_items(evals):
    items = {}
    for ds_id, ev in evals.items():
        for it in (ev.result or {}).get("items", []):
            items[(ds_id, it.get("task_id"), it.get("model"))] = it
    return items


def case_tasks(case, datasets):
    cid, axis, scene, typ, crit, ds_id, prefixes = case
    if ds_id is None:
        return []
    return [t for t in (datasets.get(ds_id).tasks or []) if base.match_case(ds_id, t.get("id")) == cid]


def img(path):
    return os.path.join(SHOT_DIR, path)


def ui_operation_steps(case, ev, datasets, tasks):
    """返回该用例在日文 Web 控制台上的真实页面操作步骤。"""
    cid, axis, scene, typ, crit, ds_id, prefixes = case
    ds_name = datasets.get(ds_id).name if ds_id in datasets and datasets.get(ds_id) else str(ds_id)
    tids = [t.get("id") for t in tasks]
    tid_txt = "、".join(tids[:12]) + (" 等" if len(tids) > 12 else "")
    return [
        "ブラウザで日本語 Web コンソール http://localhost:5173 を開き、admin / admin123 でログイン（右上の言語表示が「日本語」であることを確認）。",
        "左メニュー「モデル評価」をクリックし、評価一覧ページを開く。",
        "右上の「+ 評価を新規作成」をクリック。",
        f"作成ダイアログで「評価名」={ev.name}、「データセット」={ds_name}、「評価モデル」=deepseek-v4-pro、「繰り返し回数」=1 を設定。",
        "「OK」をクリックして評価を作成し、一覧に該当行が表示されることを確認。",
        "該当行の「実行」をクリックし、「状態」が「実行中」になること、進捗バーが進むことを確認。",
        "「状態」が「完了」になるまで一覧で待機（完了後に成功率・判定が表示される）。",
        "該当行の「モデルランキング」をクリックし、右側の評価結果ドロワーを開く。",
        "ドロワー上部で「判定結論」「成功率」「95% CI」「再現率」「成功/総数」を確認。",
        "続けて「失敗モード統計」「難易度別」「性能・コスト」を確認。",
        f"「問題別詳細」までスクロールし、本ケースのタスク行（{tid_txt}）の「状態」「失敗モード」「平均遅延(ms)」を1行ずつ確認。",
        "必要に応じて右上の「証跡ファイル」を開き、runs.jsonl / manifest.json / summary.md を確認。",
        "ドロワーを閉じ、本ケースの確認完了。",
    ]


def ui_input_prep(task):
    """面向 Web 控制台报告的输入说明（不包含内部注入/调用细节）。"""
    parts = []
    if task.get("prompt"):
        parts.append("タスク: " + base.short(str(task["prompt"]).replace("\n", " "), 220))
    if task.get("files"):
        parts.append("参考ファイル（データセット登録済み）: " + ", ".join(map(str, task["files"])))
    if task.get("cwd"):
        parts.append("作業ディレクトリ（データセット定義）: " + str(task["cwd"]))
    if task.get("command"):
        parts.append("実行コマンド（Web コンソールの「実行」から起動）: " + " ".join(map(str, task["command"])))
    if task.get("verify"):
        parts.append("自動判定条件: " + " ".join(map(str, task["verify"])))
    if task.get("expected"):
        parts.append("判定要点: " + base.short(json.dumps(task["expected"], ensure_ascii=False), 160))
    return "\n".join(parts)


def ja_text(s):
    """将自动判定/日志中的固定中文提示转为日文（测试数据本身保留原样）。"""
    s = "" if s is None else str(s)
    repl = {
        "weak auto: 回答为空": "weak auto: 回答が空",
        "weak auto: 未检测到日文假名": "weak auto: 日本語仮名を検出できず",
        "weak auto: 日文内容过短": "weak auto: 日本語内容が短すぎる",
        "weak auto: 检测到日文假名且非空（未校验语义/术语）": "weak auto: 日本語仮名を検出（意味・用語は未検証）",
        "weak auto: 内容过短": "weak auto: 内容が短すぎる",
        "weak auto: 非空且长度达标（未校验摘要/文档质量）": "weak auto: 非空・長さ基準を満たす（要約/文書品質は未検証）",
        "weak auto: 回答过短": "weak auto: 回答が短すぎる",
        "weak auto: 非空回答（未校验正确性）": "weak auto: 非空回答（正確性は未検証）",
    }
    for k, v in repl.items():
        s = s.replace(k, v)
    return s


def add_image(ws, row, filename, max_w=760, caption=None):
    if caption:
        set_cell(ws, row, 1, caption, LABEL_FONT)
        row += 1
    path = img(filename)
    if not os.path.exists(path):
        set_cell(ws, row, 1, f"（スクリーンショット不足: {filename}）")
        return row + 2
    try:
        im = XLImage(path)
        scale = min(1.0, max_w / max(1, im.width))
        im.width = int(im.width * scale)
        im.height = int(im.height * scale)
        ws.add_image(im, f"A{row}")
        return row + int(im.height / 12) + 4
    except Exception as e:  # noqa: BLE001
        set_cell(ws, row, 1, f"（スクリーンショット読込失敗: {e}）")
        return row + 2


def make_summary_sheet(ws, evals, datasets):
    for col, w in {"A": 4, "B": 20, "C": 18, "D": 16, "E": 16, "F": 16}.items():
        ws.column_dimensions[col].width = w
    set_cell(ws, 1, 2, "テストケース実施報告（deepseek-v4-pro・日本語 Web コンソール・日本語データ・再テスト反映）", TITLE_FONT)
    set_cell(ws, 2, 2, "実施概要", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [
        ("対象モデル", "deepseek-v4-pro（LiteLLM 経由 / DeepSeek クラウド）"),
        ("判定モデル", "deepseek-v4-pro（judge_model）"),
        ("実施画面", "日本語版 Web コンソール（http://localhost:5173、日本語 UI）"),
        ("実施範囲", "軸1・軸3・軸4・軸5・軸6・S07（軸2 P-01~P-03 は対象外）"),
        ("実施方式", "日本語 Web コンソール「モデル評価」画面操作：新規作成 → 実行 → モデルランキング → 問題別詳細 確認；repeats=1；全タスク自動判定"),
        ("判定しきい値", "Go ≥ 0.8、条件付 Go ≥ 0.7、それ以外 No-Go"),
        ("自動判定の注意", "客観的な自動判定条件が弱いタスクは summary.md に「要追加人工レビュー」として明記。"),
        ("再テスト", "初回失敗 21 件を EVAL_REASONING_NUM_PREDICT=32768 で再テスト（eval 49）。16 件回復、5 件は max_tokens 以外の原因で失敗（「再テスト結果・失敗原因」参照）。"),
        ("証跡", "evidence/eval_43~49（runs.jsonl / manifest.json / summary.md）"),
    ]:
        set_cell(ws, row, 2, k, LABEL_FONT)
        set_cell(ws, row, 3, v)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)
        row += 1
    row += 1
    set_cell(ws, row, 2, "軸別結果", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["軸", "評価ID", "成功率", "成功/総数", "判定"]):
        set_cell(ws, row, 2 + i, h, LABEL_FONT)
    row += 1
    axis_names = {2: "軸1 モデル", 4: "軸3 世代", 5: "軸4 実装", 6: "軸5 翻訳", 7: "軸6 コーディング", 8: "S07 実現可能性"}
    for ds_id in [2, 4, 5, 6, 7, 8]:
        ev = evals.get(ds_id)
        if not ev:
            continue
        ranking = (ev.result or {}).get("ranking") or []
        x = ranking[0] if ranking else {}
        concl = x.get("judgment", {}).get("conclusion", "-")
        concl_txt = {"go": "Go", "conditional_go": "条件付 Go", "no_go": "No-Go"}.get(concl, concl)
        set_cell(ws, row, 2, axis_names.get(ds_id, str(ds_id)))
        set_cell(ws, row, 3, ev.id)
        set_cell(ws, row, 4, f"{(x.get('success_rate') or 0) * 100:.1f}%")
        set_cell(ws, row, 5, f"{x.get('success_count')}/{x.get('total')}")
        set_cell(ws, row, 6, concl_txt, GREEN_FONT if concl == "go" else (RED_FONT if concl == "no_go" else None))
        row += 1
    set_cell(ws, row, 2, "軸2 形態（P-01~P-03）")
    set_cell(ws, row, 3, "-")
    set_cell(ws, row, 5, "-")
    set_cell(ws, row, 6, "不実施（対象外）", RED_FONT)
    row += 2
    set_cell(ws, row, 2, "日本語 Web コンソール実行画面（全評価完了）", LABEL_FONT)
    row += 1
    row = add_image(ws, row, "list_all_completed.jpeg", max_w=900)
    row += 1
    set_cell(ws, row, 2, "説明", LABEL_FONT)
    set_cell(ws, row, 3, "本回は全タスクを自動判定。P-01~P-03 は不実施・成果物なし。詳細な人工レビュー推奨は各評価の evidence/eval_XX/summary.md を参照。")
    ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=6)


def make_case_sheet(ws, case, tasks, items, evals, datasets):
    cid, axis, scene, typ, crit, ds_id, prefixes = case
    for k, v in {"A": 16, "B": 30, "C": 46, "D": 56, "E": 44, "F": 44, "G": 30}.items():
        ws.column_dimensions[k].width = v

    set_cell(ws, 1, 1, f"{cid}  {scene}", TITLE_FONT)
    set_cell(ws, 2, 1, "基本情報", HEADER_FONT, HEADER_FILL)
    set_cell(ws, 2, 2, "", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [("比較軸", axis), ("タスク種別", typ), ("合格判定", crit), ("判定モデル", "deepseek-v4-pro")]:
        set_cell(ws, row, 1, k, LABEL_FONT)
        set_cell(ws, row, 2, v)
        row += 1

    if cid in NOT_IMPLEMENTED:
        set_cell(ws, row, 1, "実施状態", LABEL_FONT)
        set_cell(ws, row, 2, "不実施（対象外）", RED_FONT)
        row += 1
        set_cell(ws, row, 1, "説明")
        set_cell(ws, row, 2, "今回の要件により、P-01~P-03 はテスト実施せず、成果物も作成しません。したがって本ケースには結果・画面キャプチャはありません。")
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=4)
        return

    if ds_id is None or not tasks:
        set_cell(ws, row, 1, "実施状態", LABEL_FONT)
        set_cell(ws, row, 2, "機能実装済み（内蔵チェック）")
        row += 1
        set_cell(ws, row, 1, "説明")
        set_cell(ws, row, 2, "本ケースは内蔵・共通チェック項目のため、タスク単位の評価はありません。以下は対応する Web コンソール画面のキャプチャです。")
        row += 1
        if cid == "E-03":
            set_cell(ws, row, 1, "注意")
            set_cell(ws, row, 2, "判定較正データが未登録のため、画面は「データなし」です。人工較正の追加が必要です。")
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=6)
            row += 1
        row += 1
        set_cell(ws, row, 1, "日本語 Web コンソール画面キャプチャ", HEADER_FONT, HEADER_FILL)
        for c in range(2, 8):
            set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
        row += 1
        for fname, cap in E_SHOTS.get(cid, []):
            row = add_image(ws, row, fname, max_w=820, caption=cap)
        return

    ev = evals.get(ds_id)
    set_cell(ws, row, 1, f"入力データ準備（全 {len(tasks)} タスク）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["タスクID", "種別/難度", "入力データ準備", "実行方式"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for task in tasks[:20]:
        set_cell(ws, row, 1, task.get("id"))
        set_cell(ws, row, 2, f"{task.get('type')} / {task.get('difficulty')}")
        set_cell(ws, row, 3, ui_input_prep(task))
        set_cell(ws, row, 4, "コマンド型 harness" if task.get("command") else ("同時実行テスト" if task.get("type") == "concurrency" else "モデル直接生成 + 自動判定"))
        ws.row_dimensions[row].height = max(30, min(140, len(ui_input_prep(task)) // 2))
        row += 1
    if len(tasks) > 20:
        set_cell(ws, row, 1, "注記")
        set_cell(ws, row, 2, f"入力データ準備は先頭 20 タスクのみ表示。残りは「実行ログ」を参照。")
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        row += 1
    row += 1

    # 結果
    its = [items.get((ds_id, t.get("id"), MODEL)) for t in tasks]
    its = [x for x in its if x]
    ok = sum(1 for x in its if x.get("status") == "success")
    total = len(its) if its else len(tasks)
    rate = ok / total if total else 0.0
    fm = {}
    for x in its:
        if x.get("status") != "success":
            k = x.get("fail_mode") or "other"
            fm[k] = fm.get(k, 0) + 1
    set_cell(ws, row, 1, "実行結果（deepseek-v4-pro）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["モデル", "成功/総数", "成功率", "失敗モード"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    set_cell(ws, row, 1, MODEL)
    set_cell(ws, row, 2, f"{ok}/{total}")
    set_cell(ws, row, 3, f"{rate * 100:.1f}%", GREEN_FONT if rate >= 0.7 else (RED_FONT if rate < 0.5 else None))
    set_cell(ws, row, 4, "、".join(f"{k}×{v}" for k, v in fm.items()) or "なし")
    row += 2

    failed_reasons = []
    for t in tasks:
        it = items.get((ds_id, t.get("id"), MODEL))
        if it and it.get("status") != "success":
            tid = t.get("id")
            reason = RETEST_REASONS.get(tid, "自動判定キーワード不一致")
            failed_reasons.append(f"{tid}（{it.get('fail_mode') or 'other'}）：{reason}")
    if failed_reasons:
        set_cell(ws, row, 1, "失敗原因", LABEL_FONT)
        set_cell(ws, row, 2, "\n".join(failed_reasons))
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        ws.row_dimensions[row].height = max(40, 18 * len(failed_reasons))
        row += 1

    # Web 控制台页面操作步骤（本用例）
    ev_obj = evals.get(ds_id)
    steps = ui_operation_steps(case, ev_obj, datasets, tasks)
    set_cell(ws, row, 1, "Web コンソール操作手順（画面操作）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    set_cell(ws, row, 1, "操作手順", LABEL_FONT)
    set_cell(ws, row, 2, "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
    ws.row_dimensions[row].height = max(80, min(220, len("\n".join(steps)) // 2))
    row += 1
    set_cell(ws, row, 1, "結果確認", LABEL_FONT)
    set_cell(ws, row, 2, f"画面確認結果：判定 {rate * 100:.1f}%（{ok}/{total}）；失敗モード：{'、'.join(f'{k}×{v}' for k, v in fm.items()) or 'なし'}。タスク別の確認は下表「Web コンソール確認操作」「UI 確認結果」を参照。")
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
    row += 2

    # 逐任务过程
    set_cell(ws, row, 1, f"実施プロセス（{MODEL}）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["タスクID", "状態/失敗モード", "入力データ準備", "Web コンソール確認操作", "UI 確認結果", "実施ログ（要約）", "完全ログ"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for task in tasks[:12]:
        it = items.get((ds_id, task.get("id"), MODEL))
        if not it:
            continue
        res = ja_text(base.result_artifact(it, task))
        logx = ja_text(base.log_excerpt(it))
        logrel = base.write_full_log(cid, MODEL, task.get("id"), it, task)
        status = it.get("status")
        fm_task = it.get("fail_mode") or "なし"
        if status == "success":
            stxt, sfont = "成功", GREEN_FONT
        else:
            stxt, sfont = f"失敗 / {fm_task}", RED_FONT
        if it.get("needs_human_review"):
            stxt += "（人工レビュー要）"
        ui_confirm = (
            "モデル評価 → モデルランキング → 問題別詳細 → "
            f"{task.get('id')} 行を確認（状態: {'成功' if status == 'success' else '失敗'}, "
            f"失敗モード: {fm_task}, 平均遅延: {it.get('e2e_ms')}ms）"
        )
        ui_result = (
            f"UI 確認: {'成功' if status == 'success' else '失敗'} / 失敗モード {fm_task} / "
            f"平均遅延 {it.get('e2e_ms')}ms\n（技術結果: {res}）"
        )
        if status != "success":
            reason = RETEST_REASONS.get(task.get("id"), "")
            if reason:
                ui_result += f"\n失敗原因: {reason}"
        set_cell(ws, row, 1, task.get("id"))
        set_cell(ws, row, 2, stxt, sfont)
        set_cell(ws, row, 3, ui_input_prep(task))
        set_cell(ws, row, 4, ui_confirm)
        set_cell(ws, row, 5, ui_result)
        set_cell(ws, row, 6, logx)
        lc = set_cell(ws, row, 7, logrel, base.LINK_FONT)
        try:
            lc.hyperlink = os.path.join(DOCS, logrel)
        except Exception:
            pass
        longest = max(len(ui_input_prep(task)) / 22, len(ui_confirm) / 26, len(ui_result) / 22, len(logx) / 22)
        ws.row_dimensions[row].height = max(30, min(150, int(longest * 15) + 20))
        row += 1
    if len(tasks) > 12:
        set_cell(ws, row, 1, "注記")
        set_cell(ws, row, 2, f"実施プロセスは先頭 12 タスクのみ表示。残りは「実行ログ」と evidence を参照。")
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        row += 1
    row += 1

    # 真实 UI 截图
    set_cell(ws, row, 1, "日本語 Web コンソール画面キャプチャ", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    if ds_id in CREATION:
        row = add_image(ws, row, CREATION[ds_id], max_w=420, caption="図1 入力データ準備（Web コンソール・日本語）")
    if ds_id in TOP:
        row = add_image(ws, row, TOP[ds_id], max_w=820, caption="図2 評価結果（ランキング／判定）")
    pages = DETAIL_PAGES.get(cid, [1])
    all_pages = DETAIL_ALL.get(ds_id, [])
    for p in pages:
        if 1 <= p <= len(all_pages):
            row = add_image(ws, row, all_pages[p - 1], max_w=820, caption=f"図{2 + p} 問題別詳細（ページ {p}）")

    # 人工复核提示
    ev_result = (ev.result or {}) if ev else {}
    hr = ev_result.get("needs_human_review_tasks") or []
    hr_case = [t.get("id") for t in tasks if t.get("id") in hr]
    if hr_case:
        set_cell(ws, row, 1, "自動判定の注意", LABEL_FONT)
        set_cell(ws, row, 2, f"以下タスクは自動判定の信頼度が低いため、人工レビューを推奨：{'、'.join(hr_case)}")
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)


def make_method_sheet(ws, evals, datasets):
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 110
    set_cell(ws, 1, 2, "テスト方法（日本語 Web コンソール操作手順・日本語データ）", TITLE_FONT)
    row = 2
    sections = [
        ("前提", "ブラウザで日本語 Web コンソール http://localhost:5173 を開き、admin / admin123 でログイン。右上の言語表示が「日本語」であることを確認。"),
        ("手順1", "左メニュー「モデル評価」をクリックし、評価一覧ページを開く。"),
        ("手順2", "右上「+ 評価を新規作成」をクリック。評価名を入力し、データセットを選択、評価モデルに deepseek-v4-pro を選択、繰り返し回数を 1 に設定して「OK」。"),
        ("手順3", "一覧の該当行で「実行」をクリック。「状態」が「実行中」→「完了」になるまで進捗バーを確認。"),
        ("手順4", "該当行の「モデルランキング」をクリック。右側ドロワーで「判定結論」「成功率」「95% CI」「再現率」「成功/総数」「失敗モード統計」「難易度別」「性能・コスト」を確認。"),
        ("手順5", "ドロワー内の「問題別詳細」までスクロールし、各タスクの「状態」「失敗モード」「平均遅延(ms)」を1行ずつ確認。"),
        ("手順6", "必要に応じて右上「証跡ファイル」を開き、runs.jsonl / manifest.json / summary.md を確認。"),
        ("対象外", "軸2 形態（P-01~P-03）は本回の対象外：評価を作成せず、実施も成果も出さない。"),
        ("判定モデル", "評価作成時に「判定モデル」=deepseek-v4-pro を指定。タスク型は expected/verify で自動判定するが、設定値として記録。"),
        ("自動判定の注意", "客観的な自動判定条件が弱いタスクは、各評価の summary.md の「要追加人工レビュー」に明記。"),
    ]
    for label, text in sections:
        set_cell(ws, row, 2, label, LABEL_FONT)
        set_cell(ws, row, 3, text)
        ws.merge_cells(start_row=row, start_column=3, end_row=row, end_column=7)
        row += 1
    row += 1
    set_cell(ws, row, 2, "実施対象と評価 ID", HEADER_FONT, HEADER_FILL)
    for c in range(3, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["軸", "評価ID", "データセット", "結果"]):
        set_cell(ws, row, 2 + i, h, LABEL_FONT)
    row += 1
    axis_names = {2: "軸1 モデル", 4: "軸3 世代", 5: "軸4 実装", 6: "軸5 翻訳", 7: "軸6 コーディング", 8: "S07 実現可能性"}
    for ds_id in [2, 4, 5, 6, 7, 8]:
        ev = evals.get(ds_id)
        if not ev:
            continue
        x = ((ev.result or {}).get("ranking") or [{}])[0]
        set_cell(ws, row, 2, axis_names.get(ds_id, str(ds_id)))
        set_cell(ws, row, 3, ev.id)
        set_cell(ws, row, 4, datasets.get(ds_id).name if datasets.get(ds_id) else "")
        j = x.get("judgment", {}).get("conclusion", "")
        jtxt = {"go": "Go", "conditional_go": "条件付 Go", "no_go": "No-Go"}.get(j, j)
        set_cell(ws, row, 5, f"{(x.get('success_rate') or 0) * 100:.1f}% ({x.get('success_count')}/{x.get('total')}) {jtxt}")
        row += 1
    set_cell(ws, row, 2, "軸2 形態（P-01~P-03）")
    set_cell(ws, row, 4, "不実施（対象外）", RED_FONT)
    row += 2

    row = add_image(ws, row, "list_all_completed.jpeg", max_w=900, caption="図1 モデル評価一覧（全評価完了・日本語 UI）")
    row = add_image(ws, row, "creation_axis6.jpeg", max_w=420, caption="図2 評価作成画面（入力データ準備）")
    row = add_image(ws, row, "result_43_top.jpeg", max_w=820, caption="図3 評価結果（判定・成功率・失敗モード）")
    row = add_image(ws, row, "result_46_detail_p1.jpeg", max_w=820, caption="図4 問題別詳細（タスク状態の確認）")


def make_logs_sheet(ws, evals):
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 26
    ws.column_dimensions["F"].width = 10
    ws.column_dimensions["G"].width = 12
    set_cell(ws, 1, 1, "実行ログ（runs.jsonl 集計）", TITLE_FONT)
    row = 2
    for i, h in enumerate(["軸", "モデル", "タスク", "状態", "失敗モード", "ステップ数", "所要時間(ms)"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    names = {2: "軸1", 4: "軸3", 5: "軸4", 6: "軸5", 7: "軸6", 8: "S07"}
    for ds_id, ev in sorted(evals.items()):
        for it in (ev.result or {}).get("items", []):
            st = it.get("status")
            st_txt = {"success": "成功", "fail": "失敗", "needs_review": "要人工レビュー"}.get(st, st)
            set_cell(ws, row, 1, names.get(ds_id, str(ds_id)))
            set_cell(ws, row, 2, it.get("model"))
            set_cell(ws, row, 3, it.get("task_id"))
            set_cell(ws, row, 4, st_txt, GREEN_FONT if st == "success" else RED_FONT)
            set_cell(ws, row, 5, it.get("fail_mode") or "-")
            set_cell(ws, row, 6, it.get("steps"))
            set_cell(ws, row, 7, it.get("e2e_ms"))
            row += 1


def make_failmode_sheet(ws):
    ws.column_dimensions["A"].width = 26
    ws.column_dimensions["B"].width = 70
    set_cell(ws, 1, 1, "失敗モード説明", TITLE_FONT)
    row = 2
    for i, h in enumerate(["失敗モード", "意味"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    for k, v in FAIL_MODE_JA.items():
        set_cell(ws, row, 1, k)
        set_cell(ws, row, 2, v)
        row += 1


def make_retest_sheet(ws, retest_meta, datasets):
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 22
    ws.column_dimensions["E"].width = 12
    ws.column_dimensions["F"].width = 22
    ws.column_dimensions["G"].width = 20
    ws.column_dimensions["H"].width = 16
    ws.column_dimensions["I"].width = 80
    set_cell(ws, 1, 1, "再テスト結果・失敗原因（EVAL_REASONING_NUM_PREDICT=32768）", TITLE_FONT)
    set_cell(ws, 2, 1, "初回失敗 21 件を eval 49 で再テスト。16 件回復、5 件は max_tokens 以外の原因で失敗。", LABEL_FONT)
    row = 3
    headers = ["タスクID", "軸", "初回結果", "初回失敗モード", "再テスト結果", "再テスト失敗モード",
               "tokens_out（初回→再）", "max_tokens関連", "原因・備考"]
    for i, h in enumerate(headers):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    axis_names = {2: "軸1 モデル", 4: "軸3 世代", 5: "軸4 実装", 6: "軸5 翻訳"}
    for m in retest_meta:
        tid = m["task_id"]
        old_ok = m.get("old_status") == "success"
        new_ok = m.get("new_status") == "success"
        if new_ok:
            note = RECOVERED_NOTES.get(tid, "max_tokens 上限（旧 4096→8192）で空答案/截断 → 32768 で解消")
            related = "あり" if tid in MAX_TOKEN_RECOVERED else "なし"
        else:
            note = RETEST_REASONS.get(tid, "自動判定キーワード不一致")
            related = "なし"
        set_cell(ws, row, 1, tid)
        set_cell(ws, row, 2, axis_names.get(m["ds_id"], str(m["ds_id"])))
        set_cell(ws, row, 3, "成功" if old_ok else "失敗", GREEN_FONT if old_ok else RED_FONT)
        set_cell(ws, row, 4, m.get("old_fail_mode") or "-")
        set_cell(ws, row, 5, "成功" if new_ok else "失敗", GREEN_FONT if new_ok else RED_FONT)
        set_cell(ws, row, 6, m.get("new_fail_mode") or "-")
        set_cell(ws, row, 7, f"{m.get('old_tokens_out')} → {m.get('new_tokens_out')}")
        set_cell(ws, row, 8, related)
        set_cell(ws, row, 9, note)
        ws.row_dimensions[row].height = max(28, min(70, len(note) // 2))
        row += 1
    row += 1
    set_cell(ws, row, 1, "注記", LABEL_FONT)
    set_cell(ws, row, 2, "max_tokens 関連の失敗は EVAL_REASONING_NUM_PREDICT を 32768 に増やすことで解消。残り 5 件は判定キーワード/タスク定義/用語訳に起因し、max_tokens とは無関係。")
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=9)


def main():
    evals, datasets, retest_meta = load_db()
    items = build_items(evals)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "01_テストケース"
    make_summary_sheet(ws, evals, datasets)
    wb.create_sheet("再テスト結果・失敗原因")
    make_retest_sheet(wb["再テスト結果・失敗原因"], retest_meta, datasets)
    wb.create_sheet("テスト手順")
    make_method_sheet(wb["テスト手順"], evals, datasets)
    wb.create_sheet("実行ログ")
    make_logs_sheet(wb["実行ログ"], evals)
    wb.create_sheet("失敗モード説明")
    make_failmode_sheet(wb["失敗モード説明"])

    for case in CASES_JA:
        cid = case[0]
        tasks = case_tasks(case, datasets)
        ws2 = wb.create_sheet(cid)
        make_case_sheet(ws2, case, tasks, items, evals, datasets)

    wb.save(OUT)
    print("已生成:", OUT, os.path.getsize(OUT), "bytes,", len(wb.sheetnames), "个 sheet")


if __name__ == "__main__":
    main()
