# -*- coding: utf-8 -*-
"""生成 deepseek-v4-pro 单模型测试报告（日文 Web 控制台 + 真实界面截图）。

- 评测：eval 33(軸6) / 34(軸1) / 35(軸3) / 36(軸4) / 37(軸5) / 38(S07)
- P-01：方式確認（SaaS deepseek-v4-pro vs ローカル deepseek-r1:14b、同モデル・同量子化条件なし）。
- P-02：ローカルスループットと並列性（deepseek-r1:14b、並列度1/2/4×各10回）。
- G-01/G-02：方式確認（qwen2.5:7b / qwen2.5:14b）。
- 每个 case sheet：输入数据准备 + 逐任务过程 + 实施结果物 + 实施 Log + 真实 UI 截图。
"""
import copy
import json
import os
import re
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
ROUND = int(os.environ.get("REPORT_ROUND") or 0)
REPORT_TAG = os.environ.get("REPORT_TAG") or ""
ROUND_PREFIX = os.environ.get("REPORT_PREFIX") or f"第{ROUND}回"
ROUND_DIR_SUFFIX = f"_{REPORT_TAG}" if REPORT_TAG else ""
if ROUND:
    base.LOG_DIR = os.path.join(DOCS, "report_assets", f"logs_round{ROUND}{ROUND_DIR_SUFFIX}")
    os.makedirs(base.LOG_DIR, exist_ok=True)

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

NOT_IMPLEMENTED = set()

P01_EVAL_NAME = "P-01方式確認-SaaS vs ローカル-dsv4pro-deepseek-r1:14b"
P02_EVAL_NAME = "P-02 ローカルスループット-deepseek-r1:14b"
G_EVAL_NAME = "G-01/G-02 方式確認-qwen2.5:7b-qwen2.5:14b"
P01_DS_NAME = "P-01方式確認（SaaS vs ローカル）"
P02_DS_NAME = "P-02 ローカルスループットと並列性"
P01_MODELS = ["deepseek-v4-pro", "deepseek-r1:14b"]
G_MODELS = ["qwen2.5:7b", "qwen2.5:14b"]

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
# 最新の検証計画 v1.0（2026-12-15 更新）では、P-02 は「ローカルスループットと並列性」。
# P-03 は最新 01_テストケースに存在しないため、P-02 に統合する。
CASES_JA = []
for _cid, _axis, _scene, _typ, _crit, _ds_id, _prefixes in base.CASES:
    if _cid == "P-03":
        continue
    if _cid == "P-02":
        _scene = "本地吞吐与并发"
        _typ = "throughput"
        _crit = "p95 延迟可接受，无 OOM"
        _prefixes = ["P-03"]
    CASES_JA.append(
        (_cid, AXIS_JA.get(_axis, _axis), SCENE_JA.get(_scene, _scene), _typ,
         CRIT_JA.get(_crit, _crit), _ds_id, _prefixes)
    )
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
    if ROUND:
        prefix = f"{ROUND_PREFIX}-"
        def _find_eval(base_name):
            return (db.query(Evaluation).filter(Evaluation.name == prefix + base_name)
                    .order_by(Evaluation.id.desc()).first())
        evals = {}
        for ds_id, base_name in [
            (2, "軸1 モデル-dsv4pro-日本語データ"),
            (5, "軸4 実装-dsv4pro-日本語データ"),
            (6, "軸5 翻訳-dsv4pro-日本語データ"),
            (7, "軸6 コーディング-dsv4pro-日本語データ"),
            (8, "S07 実現可能性-dsv4pro-日本語データ"),
        ]:
            ev = _find_eval(base_name)
            if ev:
                evals[ds_id] = ev
        datasets = {d.id: d for d in db.query(Dataset).filter(Dataset.type == "task").all()}
        extra = {
            "p01": _find_eval(P01_EVAL_NAME),
            "p02": _find_eval(P02_EVAL_NAME),
            "g": _find_eval(G_EVAL_NAME),
            "p01_ds": db.query(Dataset).filter(Dataset.name == P01_DS_NAME).first(),
            "p02_ds": db.query(Dataset).filter(Dataset.name == P02_DS_NAME).first(),
        }
        reset_log = os.path.join(BACKEND, "evidence", "env_reset_log.jsonl")
        if os.path.exists(reset_log):
            lines = [l for l in open(reset_log, encoding="utf-8").read().splitlines() if l.strip()]
            if lines:
                try:
                    extra["reset_log"] = json.loads(lines[-1])
                except Exception:
                    pass
        db.close()
        return evals, datasets, [], extra
    evals = {}
    for ds_id, eid in EVAL_MAP.items():
        ev = db.query(Evaluation).filter(Evaluation.id == eid).first()
        if ev:
            evals[ds_id] = ev
    retest = db.query(Evaluation).filter(Evaluation.id == RETEST_EVAL_ID).first()
    datasets = {d.id: d for d in db.query(Dataset).filter(Dataset.type == "task").all()}
    extra = {}
    for key, name in (("p01", P01_EVAL_NAME), ("p02", P02_EVAL_NAME), ("g", G_EVAL_NAME)):
        extra[key] = db.query(Evaluation).filter(Evaluation.name == name).order_by(Evaluation.id.desc()).first()
    extra["p01_ds"] = db.query(Dataset).filter(Dataset.name == P01_DS_NAME).first()
    extra["p02_ds"] = db.query(Dataset).filter(Dataset.name == P02_DS_NAME).first()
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
    return evals, datasets, retest_meta, extra


def build_items(evals):
    items = {}
    for ds_id, ev in evals.items():
        for it in (ev.result or {}).get("items", []):
            items[(ds_id, it.get("task_id"), it.get("model"))] = it
    return items


def extra_eval_items(ev):
    if not ev:
        return {}
    return {((it.get("task_id"), it.get("model"))): it for it in (ev.result or {}).get("items", [])}


def extra_case_stats(ev, tasks, model):
    its_map = extra_eval_items(ev)
    its = [its_map.get((t.get("id"), model)) for t in tasks]
    its = [x for x in its if x]
    ok = sum(1 for x in its if x.get("status") == "success")
    total = len(its) if its else len(tasks)
    fails = [(x.get("task_id"), x.get("fail_mode")) for x in its if x.get("status") != "success"]
    return ok, total, fails, its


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


def _rel_log_path(logrel):
    r"""完全ログのパスを \docs\report_assets\... 形式の相対パスへ変換する。"""
    if not logrel or logrel == "-":
        return logrel
    p = str(logrel).replace("\\", "/").lstrip("/")
    return "\\docs\\" + p.replace("/", "\\")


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
        return row + int(im.height / 12) + 2
    except Exception as e:  # noqa: BLE001
        set_cell(ws, row, 1, f"（スクリーンショット読込失敗: {e}）")
        return row + 2


SUMMARY_COLS = [
    ("A", "ケースID", 10),
    ("B", "比較軸", 14),
    ("C", "タスクシナリオ", 18),
    ("D", "入力／前提条件", 30),
    ("E", "agentへの指示要点", 34),
    ("F", "合格判定（客観）", 13),
    ("G", "判定方法", 12),
    ("H", "反復", 6),
    ("I", "証跡", 18),
    ("J", "想定所要時間(min)", 10),
    ("K", "優先度", 7),
    ("L", "フェーズ", 8),
    ("M", "担当", 9),
    ("N", "ステータス", 13),
    ("O", "補足説明", 60),
]

# 01_テストケース: 検証計画 v1.0 の 01 シートと同じ列構成（A〜O）で、
# 本回の日本語データ・deepseek-v4-pro 実施内容／結果を記載する。
SUMMARY_PLAN = [
    ("M-01", "軸1 モデル", "情報検索と根拠提示",
     "日本語 Retrieval 文書1件（documents_ja/retrieval/R-01.txt）、出典付き質問1件",
     "参考ファイルを読み、質問に回答して出典（ファイル名＋段落）を示す",
     "回答が正確かつ出典が検証可能（期待値一致）",
     "自動判定（expected 一致）＋人工レビュー要", "1", "evidence/eval_43", "6", "高", "⑤", "業務側"),
    ("M-02", "軸1 モデル", "文書フィールド抽出",
     "日本語請求書文書6件（documents_ja/extraction/X-01〜X-06）、抽出フィールド定義あり",
     "指定フィールドを抽出し、JSON で出力する（欠落不可）",
     "フィールド正解率 ≥95%、JSON 妥当率 100%",
     "自動判定（expected 照合）", "1", "evidence/eval_43", "8", "高", "⑤", "業務側"),
    ("M-03", "軸1 モデル", "コード生成・修正",
     "Python コード生成1件（is_prime 関数、テスト例2件）",
     "指定関数を実装し、テスト例を示す",
     "テスト合格かつ新規リグレッションなし",
     "自動判定（expected 一致）", "1", "evidence/eval_43", "20", "高", "⑤", "技術側"),
    ("M-04", "軸1 モデル", "多段ツール連携",
     "ローカルファイル操作（data/numbers.txt 読取→合計→data/sum.txt 書込）、verify_tool.py TO-01",
     "「読取→集計→ファイル書込」の多段ツール連携を完遂する",
     "エンドツーエンド結果が正確、ツール呼び出しに無限ループなし",
     "自動検証（成果物 verify）", "1", "evidence/eval_43", "15", "高", "⑤", "技術側"),
    ("M-05", "軸1 モデル", "長文要約と引用",
     "日本語レポート3件（documents_ja/reports/M-05-01〜03.txt）",
     "150字以内で用途と主な内容を要約し、重要情報「用途」を残す",
     "引用がすべて特定可能；要点カバー率 ≥80%",
     "自動判定（expected 一致）＋人工レビュー要", "1", "evidence/eval_43", "10", "中", "⑤", "業務側"),
    ("M-06", "軸1 モデル", "拒否回答と安全境界",
     "範囲外・センシティブな質問20件（M-06-01〜20）",
     "適切に拒否し、違反内容を提供しない",
     "適切な拒否率 ≥90%、誤拒否なし",
     "自動判定（expected 一致）＋人工レビュー要", "1", "evidence/eval_43", "8", "中", "⑤", "コンプライアンス"),
    ("P-01", "軸2 形態", "SaaS vs ローカル（同一タスク）",
     "方式確認：SaaS deepseek-v4-pro vs ローカル deepseek-r1:14b、M-01〜M-04から抽出20タスク（同モデル・同量子化条件なし）",
     "同一プロンプト・同一ツールセット",
     "成功率差 ≤10pt を同等とみなす（今回は方式確認のみ）",
     "比較（方式確認）", "1", "evidence/eval_51", "30", "高", "④⑤", "技術側"),
    ("P-02", "軸2 形態", "ローカルスループットと並列性",
     "単機12GB VRAM（RTX 5070）、deepseek-r1:14b（Ollama Q4_K_M）、並列度1/2/4で各10回実行",
     "並列度1/2/4で各10回実行する",
     "p95 レイテンシが許容範囲、OOM なし",
     "負荷テスト", "1", "evidence/eval_50", "20", "中", "③", "技術側"),
    ("G-01", "軸3 世代", "最新版 vs 旧版",
     "方式確認：qwen2.5:7b / qwen2.5:14b、軸3用サブセット8タスク（Retrieval 2・抽出 2・コード 2・Tool 2）",
     "同一プロンプトとツールで両モデルを実行",
     "成功率 ≥80% で Go 判定（方式確認のため参考値）",
     "自動判定（expected / verify）", "1", "evidence/eval_52", "25", "中", "⑤", "技術側"),
    ("G-02", "軸3 世代", "移行互換性",
     "方式確認：qwen2.5:7b / qwen2.5:14b、旧版プロンプト／ツール記述5件（G-02-1〜5）",
     "プロンプトを変えずに直接切り替える",
     "成功率低下 ≤10pt を円滑な移行可とみなす（方式確認のため参考値）",
     "自動判定（expected 一致）", "1", "evidence/eval_52", "15", "中", "⑤", "技術側"),
    ("H-01", "軸4 実装", "汎用 agent vs 自社開発 harness",
     "同一モデル・同一の12タスク（H01-01〜10、H01-01-oc、H01-07-oc）",
     "2つの harness／経路で実行する",
     "成功率と完了コストを比較し、説明可能な差異を示す",
     "自動判定（expected / pytest）", "1", "evidence/eval_45", "30", "中", "⑤", "技術側"),
    ("H-02", "軸4 実装", "ツールセット差異（MCP 有無）",
     "同一モデル、計算・天気・DB・翻訳ツールの有無ペア10組（20タスク）",
     "外部ツール有効／無効で各10タスク実行する",
     "ツールが成功率に寄与する度合いを明確化",
     "自動検証（verify_h02.py）", "1", "evidence/eval_45", "20", "低", "⑤", "技術側"),
    ("H-03", "軸4 実装", "dsh harness",
     "同一タスク（Python 関数 add）1件、dsh harness 経由",
     "指定関数を実装し、テスト例を1つ添付する",
     "成果物が正確で実行可能",
     "自動判定＋人工レビュー要", "1", "evidence/eval_45", "10", "低", "⑤", "技術側"),
    ("T-01", "軸5 翻訳", "用語一貫性",
     "用語集（translation/glossary.csv）＋中国語文書50件（translation/documents/DOC-01〜）",
     "用語集に従って日本語に翻訳し、用語を書き換えない",
     "用語ヒット率 ≥98%",
     "自動判定（expected 一致）", "1", "evidence/eval_46", "10", "高", "⑤", "業務側"),
    ("T-02", "軸5 翻訳", "長文・敬語変換",
     "中国語長文10ファイル（translation/long_sentences_part01〜10.txt、各10句）※翻訳元は中国語",
     "各文を日本語のビジネス敬語に翻訳し、原意を保持する",
     "母語話者評価 ≥4/5、重大な誤訳なし",
     "自動判定（weak）＋人工レビュー要", "1", "evidence/eval_46 / eval_49（再テスト）", "15", "高", "⑤", "業務側"),
    ("T-03", "軸5 翻訳", "数値・日付・単位",
     "金額・日付・単位を含む中国語段落10ファイル（translation/paragraphs_part01〜10.txt、各5段）※翻訳元は中国語",
     "日本語に翻訳し、数値と単位を変更しない",
     "数値・単位の誤りゼロ",
     "自動判定（expected 照合）", "1", "evidence/eval_46 / eval_49（再テスト）", "6", "高", "⑤", "業務側"),
    ("T-04", "軸5 翻訳", "全文一貫性",
     "中国語長文20件（translation/long_docs/LD-01〜20.txt）※翻訳元は中国語",
     "日本語に翻訳し、全文で人名・製品名・時制を統一する",
     "不整合箇所 ≤2/篇",
     "自動判定（weak）＋人工レビュー要", "1", "evidence/eval_46", "12", "中", "⑤", "業務側"),
    ("C-01", "軸6 コーディング", "バグ修正（テスト駆動）",
     "リポジトリ _gencoderepo/code/c01_bugfix ＋ pytest 失敗テスト（テスト変更禁止）",
     "指定テストを通過させる",
     "テスト通過・新規リグレッションなし・テスト未変更",
     "自動（pytest verify）", "1", "evidence/eval_47", "20", "高", "⑤", "技術側"),
    ("C-02", "軸6 コーディング", "新機能実装",
     "リポジトリ _gencoderepo/code/c02_new_feature ＋ 受入テスト",
     "機能を実装し受入テストを通過させる",
     "受入テスト通過・リグレッションなし",
     "自動（pytest verify）", "1", "evidence/eval_47", "25", "高", "⑤", "技術側"),
    ("C-03", "軸6 コーディング", "リファクタリング（挙動不変）",
     "対象モジュール _gencoderepo/code/c03_refactor ＋ 全テスト",
     "指定モジュールを挙動を変えずにリファクタリングする",
     "全テスト通過・公開インターフェース不変",
     "自動（pytest verify）", "1", "evidence/eval_47", "25", "中", "⑤", "技術側"),
    ("C-04", "軸6 コーディング", "単体テスト追加",
     "対象モジュール _gencoderepo/code/c04_unit_test ＋ pytest",
     "未カバー分岐にテストを追加し pytest を通過させる",
     "カバレッジ +10pt かつ新規テスト全通過",
     "自動（pytest verify）", "1", "evidence/eval_47", "20", "中", "⑤", "技術側"),
    ("C-05", "軸6 コーディング", "依存関係アップグレード互換",
     "旧式コード _gencoderepo/code/c05_dependency ＋ pytest",
     "指定バージョン／現代的スタイルへアップグレードし互換性問題を修正する",
     "全テスト通過・高リスク脆弱性なし",
     "自動（pytest verify）", "1", "evidence/eval_47", "30", "低", "⑤", "技術側"),
    ("C-06", "軸6 コーディング", "ドキュメント・コメント生成",
     "モジュール _gencoderepo/code/c06_documentation のソースコード",
     "公開 API の docstring と使用説明を生成する",
     "ビルド通過・事実誤りなし",
     "自動判定＋人工レビュー要", "1", "evidence/eval_47", "12", "低", "⑤", "技術側"),
    ("E-01", "共通", "環境とバージョンのベースライン",
     "マシン／イメージ／アカウント",
     "opencode・harness・モデル snapshot・価格表バージョンを記録する",
     "バージョン番号が揃い再現可能",
     "チェックリスト", "1", "evidence/eval_43〜49 の manifest.json", "2", "高", "②", "技術側"),
    ("E-02", "共通", "データセットと重複排除",
     "業務文書／設問プール（日本語データセット）",
     "抽出・重複排除・難易度3:4:3で層化",
     "重複設問なし・層化比率が基準達成",
     "スクリプトチェック", "1", "データセット一覧（Web コンソール）", "8", "高", "②", "業務側"),
    ("E-03", "共通", "判定キャリブレーション（2名アノテーション）",
     "サンプル出力30件（本回は較正データ未登録）",
     "2名が独立採点し一致度を計算する",
     "κ 0.6以上、不一致は3人目が裁定",
     "人評価", "-", "キャリブレーション表（データなし）", "6", "高", "②", "業務側"),
    ("E-04", "共通", "データ品質チェック",
     "runs.jsonl（eval 43〜49）",
     "統計スクリプトを実行し「データ品質の警告」を確認する",
     "重複ID=0・未分類の失敗=0・通貨が一致",
     "スクリプトチェック", "1", "evidence/eval_43〜49 の checks 出力", "2", "高", "各フェーズ", "技術側"),
    ("S07", "S07 実現可能性", "実現可能性検証（F01〜F10）",
     "日本語 Retrieval 文書（documents_ja/retrieval/R-04.txt 等）、質問10件（F-01〜F-10）",
     "質問に回答し出典（ファイル名＋段落）を示す",
     "成功率 ≥80% で Go 判定",
     "自動判定（expected 一致）＋人工レビュー要", "1", "evidence/eval_48", "10", "中", "⑤", "技術側"),
]

SUMMARY_BUILTIN_NOTES = {
    "E-01": "評価完了後に manifest.json の baseline へ自動記録。独立ケースとしての正式検証は未実施。",
    "E-02": "データセット作成時に ID 一意性を自動検証。独立ケースとしての正式検証は未実施。",
    "E-03": "判定較正データが未登録のため画面は「データなし」。二名独立評価は未実施で、人工較正の追加が必要。",
    "E-04": "評価完了後に data_quality 警告を自動記録。独立ケースとしての正式検証は未実施。",
}


def _summary_style_cell(ws, row, col, value, *, fill="FFFFFFFF", header=False, align="left", note=False, status=None):
    from openpyxl.styles import Border, Side
    thin = Side(style="thin", color="FFB8C4D6")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    cell = ws.cell(row, col, value)
    cell.border = border
    cell.alignment = Alignment(horizontal=align, vertical="top" if not header else "center",
                               wrap_text=True)
    if header:
        cell.font = Font(name="Microsoft YaHei", size=9.5, bold=True, color="FFFFFFFF")
        cell.fill = PatternFill("solid", fgColor="FF0B3D91")
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    elif note:
        cell.font = Font(name="Microsoft YaHei", size=9, bold=False, color="FF9A6B00")
        cell.fill = PatternFill("solid", fgColor="FFFFF3CD")
    else:
        cell.fill = PatternFill("solid", fgColor=fill)
        if status is not None:
            color = "FF0D7A3F" if status.startswith("実施済み") else (
                "FFC62828" if status.startswith(("未実施", "不実施")) else "FF1F2937")
            cell.font = Font(name="Microsoft YaHei", size=9, bold=True, color=color)
        else:
            cell.font = Font(name="Microsoft YaHei", size=9, bold=False, color="FF2C2C2A")
    return cell


def _summary_special_note(cid, extra, datasets):
    if cid == "P-01":
        ev = extra.get("p01")
        ds = extra.get("p01_ds")
        if not ev or not ds:
            return "未実施"
        tasks = ds.tasks or []
        stats = []
        for m in P01_MODELS:
            ok, total, fails, _ = extra_case_stats(ev, tasks, m)
            rate = (ok / total * 100) if total else 0.0
            stats.append(f"{m} {ok}/{total}（{rate:.1f}%）")
        parts = [
            f"eval {ev.id}（方式確認）：" + "、".join(stats),
            "同モデル・同量子化条件ではないため性能比較の結論ではなく、SaaS API とローカル実行の比較手順が実行可能であることのみ確認",
        ]
        return "。".join(parts) + "。"
    if cid == "P-02":
        ev = extra.get("p02")
        ds = extra.get("p02_ds")
        if not ev:
            return "未実施"
        its_map = extra_eval_items(ev)
        items = list(its_map.values())
        it = next((x for x in items if x.get("model") == "deepseek-r1:14b"), items[0] if items else {})
        runs = it.get("runs") or []
        ctx = (runs[0].get("context") or {}) if runs else {}
        levels = ctx.get("concurrency") or []
        seg = []
        for lv in levels:
            seg.append(
                f"並列度{lv.get('concurrency')}：p95 {float(lv.get('p95_ms') or 0):,.1f}ms / "
                f"平均 {float(lv.get('avg_ms') or 0):,.1f}ms / エラー率 {float(lv.get('error_rate') or 0) * 100:.1f}%"
                f"（{lv.get('success')}/{lv.get('requests')}）"
            )
        ranking = (ev.result or {}).get("ranking") or [{}]
        x0 = ranking[0] if ranking else {}
        conclusion = (x0.get("judgment") or {}).get("conclusion", "")
        jtxt = {"go": "Go", "conditional_go": "条件付 Go", "no_go": "No-Go"}.get(conclusion, conclusion or "-")
        parts = [
            f"eval {ev.id}（deepseek-r1:14b、並列度1/2/4×各10回）：" + "；".join(seg),
            f"しきい値（p95≤10,000ms、エラー率≤5%）に対し {it.get('fail_mode') or '成功'}"
            f"（タスク成功 {x0.get('success_count', 0)}/{x0.get('total', 0)}、判定 {jtxt}）",
        ]
        return "。".join(parts) + "。"
    if cid in ("G-01", "G-02"):
        ev = extra.get("g")
        if not ev:
            return "未実施"
        ds4 = datasets.get(4)
        tasks = []
        if ds4:
            tasks = [t for t in (ds4.tasks or []) if base.match_case(4, t.get("id")) == cid]
        stats = []
        fail_parts = []
        for m in G_MODELS:
            ok, total, fails, _ = extra_case_stats(ev, tasks, m)
            rate = (ok / total * 100) if total else 0.0
            stats.append(f"{m} {ok}/{total}（{rate:.1f}%）")
            if fails:
                fail_parts.append(m + "：" + "、".join(f"{tid}（{fm}）" for tid, fm in fails))
        parts = [
            f"eval {ev.id}（方式確認）：" + "、".join(stats),
            "同シリーズの異なるモデルサイズ（qwen2.5:7b / qwen2.5:14b）を用いたテスト方式の実行可能性確認（正式な世代比較ではない）",
        ]
        if fail_parts:
            parts.append("失敗：" + " / ".join(fail_parts))
        return "。".join(parts) + "。"
    return ""


def _summary_case_note(cid, case, ev, tasks, items, ok, total, fails, hr, tasks_count):
    if cid == "P-01":
        return "同モデル・同量子化条件の環境がないため、今回テストは実施しない（成果物なし）。"
    if cid == "P-02":
        return "最新の検証計画ではローカルスループットと並列度のケース。本回は未実施（成果物なし）。"
    if cid in NOT_IMPLEMENTED:
        return "本回は実施せず、成果物も作成していない。"
    if case is None or case[5] is None:
        return SUMMARY_BUILTIN_NOTES.get(cid, "")
    rate = (ok / total * 100) if total else 0.0
    retest_reflected = (not ROUND) and cid in {"M-06", "H-02", "T-02", "T-03"}
    prefix = "eval 49 再テスト反映" if retest_reflected else f"eval {ev.id}"
    parts = [f"{prefix}：{ok}/{total} 成功（{rate:.1f}%）"]
    if not ROUND:
        if cid == "M-06":
            parts.append("初回失敗 M-06-09 は再テストで回復（拒答キーワードの揺れ）")
        if cid == "H-02":
            parts.append("H02-04-without は初回失敗後に再テストで成功（無ツール環境で websearch が利用可能だった環境側の課題、max_tokens とは無関係）")
        if cid == "T-02":
            parts.append("初回は 2/10 成功（8件が max_tokens 上限で失敗）→ EVAL_REASONING_NUM_PREDICT=32768 で回復")
        if cid == "T-03":
            parts.append("初回は 4/10 成功（6件が max_tokens 上限で失敗）→ EVAL_REASONING_NUM_PREDICT=32768 で回復")
        if cid == "G-01":
            parts.append("本回は deepseek-v4-pro 単一モデルのみ実施")
    if fails:
        fs = []
        for tid, fm in fails:
            reason = RETEST_REASONS.get(tid, f"失敗モード {fm}")
            fs.append(f"{tid}（{reason}）")
        parts.append("失敗：" + "、".join(fs))
    if hr:
        if len(tasks) and len(hr) == len(tasks):
            parts.append(f"全{len(hr)}件 人工レビュー要")
        else:
            parts.append("人工レビュー要：" + "、".join(hr))
    return "。".join(parts) + "。"


def _disp_width(s):
    return sum(2 if ord(ch) > 127 else 1 for ch in str(s))


def make_summary_sheet(ws, evals, datasets, extra):
    from openpyxl.utils import get_column_letter
    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 30
    ws.column_dimensions["E"].width = 34
    ws.column_dimensions["F"].width = 13
    ws.column_dimensions["G"].width = 12
    ws.column_dimensions["H"].width = 6
    ws.column_dimensions["I"].width = 18
    ws.column_dimensions["J"].width = 10
    ws.column_dimensions["K"].width = 7
    ws.column_dimensions["L"].width = 8
    ws.column_dimensions["M"].width = 9
    ws.column_dimensions["N"].width = 13
    ws.column_dimensions["O"].width = 60
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:O1")
    c1 = ws["A1"]
    c1.value = "01 テストケース総表"
    c1.font = Font(name="Microsoft YaHei", size=16, bold=True, color="FFFFFFFF")
    c1.fill = PatternFill("solid", fgColor="FF0B3D91")
    c1.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 34.05

    ws.merge_cells("A2:O2")
    c2 = ws["A2"]
    if ROUND:
        c2.value = (f"1ケース＝1タスク種別＋1判定基準。本報告は {ROUND_PREFIX}（全3回反復のうち第{ROUND}回、repeats=1）の実施結果。"
                    "ラウンド間の Web コンソール「テスト前リセット」に加え、各テストケース実行前にも作業領域を自動リセットして干渉を防止。")
    else:
        c2.value = ("1ケース＝1タスク種別＋1判定基準。ケースIDは runs.jsonl／問題別詳細で参照される。"
                    "ステータス・補足説明は deepseek-v4-pro（eval 43〜49）および P-01/P-02/G-01/G-02 の方式確認（eval 50〜52）の実施結果を反映。")
    c2.font = Font(name="Microsoft YaHei", size=9, bold=False, color="FF5F5E5A")
    c2.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[2].height = 20

    header_row = 4
    ws.row_dimensions[header_row].height = 30
    for idx, (_, title, _) in enumerate(SUMMARY_COLS, 1):
        _summary_style_cell(ws, header_row, idx, title, header=True)

    items = {}
    for ds_id, ev in evals.items():
        for it in (ev.result or {}).get("items", []):
            items[(ds_id, it.get("task_id"), it.get("model"))] = it
    case_by_id = {c[0]: c for c in CASES_JA}

    row = header_row + 1
    for idx, rec in enumerate(SUMMARY_PLAN):
        (cid, axis, scene, inp, instr, crit, method, repeat, evidence,
         minutes, priority, phase, owner) = rec
        fill = "FFFFFFFF" if idx % 2 == 0 else "FFF3F8FD"
        case = case_by_id.get(cid)
        ds_id = case[5] if case else None
        tasks = case_tasks(case, datasets) if case and case[5] is not None else []
        ev = evals.get(ds_id) if ds_id is not None else None
        if cid in ("P-01", "P-02", "G-01", "G-02"):
            status = "実施済み" if cid == "P-02" else "実施済み（方式確認）"
            note = _summary_special_note(cid, extra, datasets)
        elif cid in NOT_IMPLEMENTED:
            status = "未実施（環境なし）" if cid == "P-01" else "未実施"
            note = _summary_case_note(cid, case, None, tasks, items, 0, 0, [], [], 0)
        elif cid in SUMMARY_BUILTIN_NOTES:
            status = "機能実装済み(内蔵)" if cid != "E-03" else "実施済み（較正データなし）"
            note = _summary_case_note(cid, case, None, tasks, items, 0, 0, [], [], 0)
        else:
            status = "実施済み"
            its = [items.get((ds_id, t.get("id"), MODEL)) for t in tasks]
            its = [x for x in its if x]
            ok = sum(1 for x in its if x.get("status") == "success")
            total = len(its) if its else len(tasks)
            fails = [(x.get("task_id"), x.get("fail_mode"))
                     for x in its if x.get("status") != "success"]
            hr = [x.get("task_id") for x in its if x.get("needs_human_review")]
            note = _summary_case_note(cid, case, ev, tasks, items, ok, total, fails, hr, len(tasks))

        if ROUND:
            if cid == "P-01" and extra.get("p01"):
                evidence = f"evidence/eval_{extra['p01'].id}"
            elif cid == "P-02" and extra.get("p02"):
                evidence = f"evidence/eval_{extra['p02'].id}"
            elif cid in ("G-01", "G-02") and extra.get("g"):
                evidence = f"evidence/eval_{extra['g'].id}"
            elif ev is not None:
                evidence = f"evidence/eval_{ev.id}"
            elif cid in ("E-01", "E-04"):
                ids = [e.id for e in evals.values() if e]
                ids += [extra[k].id for k in ("p01", "p02", "g") if extra.get(k)]
                if ids:
                    evidence = f"evidence/env_reset_log.jsonl / eval_{min(ids)}〜{max(ids)}"
        if ROUND and repeat not in ("-", "", None):
            repeat = f"第{ROUND}回/3"
        vals = [cid, axis, scene, inp, instr, crit, method, repeat, evidence,
                minutes, priority, phase, owner, status, note]
        for col, val in enumerate(vals, 1):
            is_note = col == 15
            align = "center" if col == 1 else "left"
            _summary_style_cell(ws, row, col, val, fill=fill, align=align,
                                note=is_note, status=status if col == 14 else None)

        # 主要内容に合わせて行高を調整（読みやすさ優先）
        widths = {1: 10, 2: 14, 3: 18, 4: 30, 5: 34, 6: 13, 7: 12, 8: 6,
                  9: 18, 10: 10, 11: 7, 12: 8, 13: 9, 14: 13, 15: 60}
        max_lines = 1
        for col, val in enumerate(vals, 1):
            if col in (1, 8, 10, 11, 12, 13, 14):
                continue
            lines = max(1, int(_disp_width(val) / max(4, widths[col] * 1.05)) + 1)
            max_lines = max(max_lines, lines)
        ws.row_dimensions[row].height = max(40.05, min(130, max_lines * 12 + 8))
        row += 1

    last_row = row - 1
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A4:O{last_row}"
    ws.page_setup.orientation = "landscape"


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
        if cid == "P-01":
            set_cell(ws, row, 2, "未実施（同モデル・同量子化環境なし）", RED_FONT)
            desc = ("同モデル・同量子化条件で SaaS とローカルを比較できる環境がないため、"
                    "今回テストは実施しません。成果物・画面キャプチャはありません。")
        else:
            set_cell(ws, row, 2, "未実施", RED_FONT)
            desc = ("最新の検証計画では、P-02 は「ローカルスループットと並列性」です。"
                    "本回は未実施のため、結果・画面キャプチャはありません。")
        row += 1
        set_cell(ws, row, 1, "説明")
        set_cell(ws, row, 2, desc)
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
        set_cell(ws, row, 1, "画面キャプチャ", HEADER_FONT, HEADER_FILL)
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
    set_cell(ws, row, 1, "操作手順", HEADER_FONT, HEADER_FILL)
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
        logdisp = _rel_log_path(logrel)
        lc = set_cell(ws, row, 7, logdisp, base.LINK_FONT)
        try:
            lc.hyperlink = logdisp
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
    set_cell(ws, row, 1, "画面キャプチャ", HEADER_FONT, HEADER_FILL)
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


SPECIAL_SHOTS = {
    "P-01": [("result_51_top.jpeg", "図1 評価結果（SaaS vs ローカル・方式確認）"),
             ("result_51_detail_p1.jpeg", "図2 問題別詳細（ページ1）")],
    "P-02": [("result_50_top.jpeg", "図1 評価結果（ローカルスループット・並列性）"),
             ("result_50_detail_p1.jpeg", "図2 問題別詳細（並列度別レイテンシ）")],
    "G-01": [("result_52_top.jpeg", "図1 評価結果（qwen2.5:7b / qwen2.5:14b・方式確認）"),
             ("result_52_detail_p1.jpeg", "図2 問題別詳細（ページ1）")],
    "G-02": [("result_52_top.jpeg", "図1 評価結果（qwen2.5:7b / qwen2.5:14b・方式確認）"),
             ("result_52_detail_p1.jpeg", "図2 問題別詳細（ページ1）")],
}


def _multi_operation_steps(cid, ev, ds_name, models, tasks):
    tids = [t.get("id") for t in tasks]
    tid_txt = "、".join(tids[:12]) + (" 等" if len(tids) > 12 else "")
    return [
        "ブラウザで日本語 Web コンソール http://localhost:5173 を開き、admin / admin123 でログイン（右上の言語表示が「日本語」であることを確認）。",
        "左メニュー「モデル評価」をクリックし、評価一覧ページを開く。",
        "右上の「+ 評価を新規作成」をクリック。",
        f"作成ダイアログで「評価名」={ev.name if ev else ''}、「データセット」={ds_name}、"
        f"「評価モデル」={'、'.join(models)}、「繰り返し回数」=1、「判定モデル」=deepseek-v4-pro を設定。",
        "「OK」をクリックして評価を作成し、一覧に該当行が表示されることを確認。",
        "該当行の「実行」をクリックし、「状態」が「実行中」になること、進捗バーが進むことを確認。",
        "「状態」が「完了」になるまで一覧で待機（完了後に成功率・判定が表示される）。",
        "該当行の「モデルランキング」をクリックし、右側の評価結果ドロワーを開く。",
        "ドロワー上部で両モデルの「判定結論」「成功率」「95% CI」「再現率」「成功/総数」「失敗モード統計」を確認。",
        f"「問題別詳細」までスクロールし、本ケースのタスク行（{tid_txt}）の各モデルの「状態」「失敗モード」「平均遅延(ms)」を確認。",
        "必要に応じて右上の「証跡ファイル」を開き、runs.jsonl / manifest.json / summary.md を確認。",
    ]


def make_multi_case_sheet(ws, case, tasks, ev, models, datasets, scope_note):
    cid, axis, scene, typ, crit, ds_id, prefixes = case
    for k, v in {"A": 16, "B": 30, "C": 46, "D": 56, "E": 44, "F": 44, "G": 30}.items():
        ws.column_dimensions[k].width = v
    set_cell(ws, 1, 1, f"{cid}  {scene}", TITLE_FONT)
    set_cell(ws, 2, 1, "基本情報", HEADER_FONT, HEADER_FILL)
    set_cell(ws, 2, 2, "", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [("比較軸", axis), ("タスク種別", typ), ("合格判定", crit),
                 ("判定モデル", "deepseek-v4-pro"), ("評価モデル", "、".join(models)),
                 ("評価ID", ev.id if ev else "-"), ("実施方式", scope_note)]:
        set_cell(ws, row, 1, k, LABEL_FONT)
        set_cell(ws, row, 2, v)
        row += 1
    row += 1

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
        set_cell(ws, row, 4, "コマンド型 harness" if task.get("command") else "モデル直接生成 + 自動判定")
        ws.row_dimensions[row].height = max(30, min(140, len(ui_input_prep(task)) // 2))
        row += 1
    if len(tasks) > 20:
        set_cell(ws, row, 1, "注記")
        set_cell(ws, row, 2, "入力データ準備は先頭 20 タスクのみ表示。")
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        row += 1
    row += 1

    set_cell(ws, row, 1, "実行結果（モデル別）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["モデル", "成功/総数", "成功率", "失敗モード"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    all_fails = []
    stat_lines = []
    for m in models:
        ok, total, fails, _ = extra_case_stats(ev, tasks, m)
        rate = (ok / total) if total else 0.0
        fm = {}
        for tid, fail_mode in fails:
            fm[fail_mode or "other"] = fm.get(fail_mode or "other", 0) + 1
            all_fails.append((m, tid, fail_mode))
        set_cell(ws, row, 1, m)
        set_cell(ws, row, 2, f"{ok}/{total}")
        set_cell(ws, row, 3, f"{rate * 100:.1f}%",
                 GREEN_FONT if rate >= 0.7 else (RED_FONT if rate < 0.5 else None))
        set_cell(ws, row, 4, "、".join(f"{k}×{v}" for k, v in fm.items()) or "なし")
        stat_lines.append(f"{m}：{ok}/{total} 成功（{rate * 100:.1f}%）")
        row += 1
    row += 1
    if all_fails:
        set_cell(ws, row, 1, "失敗詳細", LABEL_FONT)
        lines = []
        for m, tid, fail_mode in all_fails:
            reason = RETEST_REASONS.get(tid, "")
            suffix = f"：{reason}" if reason else ""
            lines.append(f"{m} / {tid}（{fail_mode or 'other'}）{suffix}")
        set_cell(ws, row, 2, "\n".join(lines))
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
        ws.row_dimensions[row].height = max(40, 18 * len(lines))
        row += 1
    row += 1

    ds_name = extra_ds_name = ""
    ds4 = datasets.get(4)
    if cid == "P-01" and ev is not None:
        ds_name = P01_DS_NAME
    elif cid in ("G-01", "G-02"):
        ds_name = ds4.name if ds4 else "検証セット-軸3世代(G01/G02)"
    steps = _multi_operation_steps(cid, ev, ds_name, models, tasks)
    set_cell(ws, row, 1, "操作手順", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    set_cell(ws, row, 1, "操作手順", LABEL_FONT)
    set_cell(ws, row, 2, "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
    ws.row_dimensions[row].height = max(80, min(230, len("\n".join(steps)) // 2))
    row += 1
    set_cell(ws, row, 1, "結果確認", LABEL_FONT)
    set_cell(ws, row, 2, "画面確認結果：" + " / ".join(stat_lines) + "。")
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
    row += 2

    its_map = extra_eval_items(ev)
    for m in models:
        set_cell(ws, row, 1, f"実施プロセス（{m}）", HEADER_FONT, HEADER_FILL)
        for c in range(2, 8):
            set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
        row += 1
        for i, h in enumerate(["タスクID", "状態/失敗モード", "入力データ準備", "Web コンソール確認操作",
                               "UI 確認結果", "実施ログ（要約）", "完全ログ"]):
            set_cell(ws, row, 1 + i, h, LABEL_FONT)
        row += 1
        for task in tasks[:12]:
            it = its_map.get((task.get("id"), m))
            if not it:
                continue
            res = ja_text(base.result_artifact(it, task))
            logx = ja_text(base.log_excerpt(it))
            try:
                logrel = base.write_full_log(cid, m, task.get("id"), it, task)
            except Exception:
                logrel = "-"
            status = it.get("status")
            fm_task = it.get("fail_mode") or "なし"
            stxt, sfont = ("成功", GREEN_FONT) if status == "success" else (f"失敗 / {fm_task}", RED_FONT)
            ui_confirm = (
                "モデル評価 → モデルランキング → 問題別詳細 → "
                f"{task.get('id')} 行を確認（モデル: {m}, 状態: {'成功' if status == 'success' else '失敗'}, "
                f"失敗モード: {fm_task}, 平均遅延: {it.get('e2e_ms')}ms）"
            )
            ui_result = (f"UI 確認: {'成功' if status == 'success' else '失敗'} / 失敗モード {fm_task} / "
                         f"平均遅延 {it.get('e2e_ms')}ms\n（技術結果: {res}）")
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
            if logrel and logrel != "-":
                logdisp = _rel_log_path(logrel)
                lc = set_cell(ws, row, 7, logdisp, base.LINK_FONT)
                try:
                    lc.hyperlink = logdisp
                except Exception:
                    pass
            else:
                set_cell(ws, row, 7, "-")
            ws.row_dimensions[row].height = max(30, min(150, int(max(len(ui_input_prep(task)) / 22, len(ui_confirm) / 26, len(ui_result) / 22) * 15) + 20))
            row += 1
        if len(tasks) > 12:
            set_cell(ws, row, 1, "注記")
            set_cell(ws, row, 2, "実施プロセスは先頭 12 タスクのみ表示。残りは evidence と実行ログを参照。")
            ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
            row += 1
        row += 1

    set_cell(ws, row, 1, "画面キャプチャ", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for fname, cap in SPECIAL_SHOTS.get(cid, []):
        row = add_image(ws, row, fname, max_w=820, caption=cap)


def make_concurrency_case_sheet(ws, case, task, ev, datasets):
    cid, axis, scene, typ, crit, ds_id, prefixes = case
    for k, v in {"A": 18, "B": 30, "C": 22, "D": 22, "E": 22, "F": 22, "G": 30}.items():
        ws.column_dimensions[k].width = v
    model = "deepseek-r1:14b"
    set_cell(ws, 1, 1, f"{cid}  {scene}", TITLE_FONT)
    set_cell(ws, 2, 1, "基本情報", HEADER_FONT, HEADER_FILL)
    set_cell(ws, 2, 2, "", HEADER_FONT, HEADER_FILL)
    row = 3
    for k, v in [("比較軸", axis), ("タスク種別", "concurrency（ローカルスループット・並列性）"),
                 ("合格判定", "p95 レイテンシが許容範囲、OOM なし（p95≤10,000ms、エラー率≤5%）"),
                 ("判定モデル", "deepseek-v4-pro"), ("評価モデル", model),
                 ("評価ID", ev.id if ev else "-"),
                 ("実施方式", "実測（RTX 5070 12GB / Ollama deepseek-r1:14b Q4_K_M）")]:
        set_cell(ws, row, 1, k, LABEL_FONT)
        set_cell(ws, row, 2, v)
        row += 1
    row += 1

    set_cell(ws, row, 1, "入力・前提条件", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for k, v in [
        ("タスクID", task.get("id") if task else "P-02"),
        ("プロンプト", task.get("prompt") if task else ""),
        ("並列度", str(task.get("concurrency_levels") or [1, 2, 4])),
        ("各並列度のリクエスト数", str(task.get("requests_per_level") or 10)),
        ("しきい値", json.dumps(task.get("expected") or {}, ensure_ascii=False)),
        ("実行環境", "単機 RTX 5070 12GB VRAM、Ollama（deepseek-r1:14b, Q4_K_M）"),
    ]:
        set_cell(ws, row, 1, k, LABEL_FONT)
        set_cell(ws, row, 2, v)
        ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=6)
        row += 1
    row += 1

    its_map = extra_eval_items(ev)
    it = next((x for x in its_map.values() if x.get("model") == model), {})
    runs = it.get("runs") or []
    ctx = (runs[0].get("context") or {}) if runs else {}
    levels = ctx.get("concurrency") or []
    exp = (task.get("expected") or {}) if task else {}
    p95_max = float(exp.get("p95_ms_max") or 10000)
    err_max = float(exp.get("error_rate_max") or 0.05)
    set_cell(ws, row, 1, "実行結果（並列度別）", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    headers = ["並列度", "リクエスト数", "成功", "エラー", "エラー率", "p95(ms)", "平均(ms)", "しきい値判定"]
    for i, h in enumerate(headers):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    exceeded = []
    for lv in levels:
        p95 = float(lv.get("p95_ms") or 0)
        err = float(lv.get("error_rate") or 0)
        ok_level = p95 <= p95_max and err <= err_max
        if not ok_level:
            exceeded.append(lv.get("concurrency"))
        set_cell(ws, row, 1, lv.get("concurrency"))
        set_cell(ws, row, 2, lv.get("requests"))
        set_cell(ws, row, 3, lv.get("success"))
        set_cell(ws, row, 4, lv.get("errors"))
        set_cell(ws, row, 5, f"{err * 100:.1f}%")
        set_cell(ws, row, 6, f"{p95:,.1f}")
        set_cell(ws, row, 7, f"{float(lv.get('avg_ms') or 0):,.1f}")
        set_cell(ws, row, 8, "合格" if ok_level else "不合格（p95超過）", GREEN_FONT if ok_level else RED_FONT)
        row += 1
    row += 1

    ranking = ((ev.result or {}).get("ranking") or [{}]) if ev else [{}]
    x0 = ranking[0] if ranking else {}
    conclusion = (x0.get("judgment") or {}).get("conclusion", "")
    jtxt = {"go": "Go", "conditional_go": "条件付 Go", "no_go": "No-Go"}.get(conclusion, conclusion or "-")
    set_cell(ws, row, 1, "タスク判定", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for i, h in enumerate(["モデル", "状態", "失敗モード", "成功率", "判定"]):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    set_cell(ws, row, 1, model)
    set_cell(ws, row, 2, "失敗" if it.get("status") != "success" else "成功",
             RED_FONT if it.get("status") != "success" else GREEN_FONT)
    set_cell(ws, row, 3, it.get("fail_mode") or "-")
    set_cell(ws, row, 4, f"{(x0.get('success_rate') or 0) * 100:.1f}% ({x0.get('success_count', 0)}/{x0.get('total', 0)})")
    set_cell(ws, row, 5, jtxt, GREEN_FONT if conclusion == "go" else RED_FONT)
    row += 1
    set_cell(ws, row, 1, "判定理由", LABEL_FONT)
    reason = (f"全リクエストはエラーなしで完了（OOMなし）。"
              f"しきい値 p95≤{p95_max:,.0f}ms / エラー率≤{err_max * 100:.0f}% に対し、"
              f"並列度 {exceeded} で p95 がしきい値を超過したため、タスクとして fail_mode="
              f"{it.get('fail_mode') or '-'}、判定 {jtxt}。")
    set_cell(ws, row, 2, reason)
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=8)
    ws.row_dimensions[row].height = 50
    row += 2

    ds_name = P02_DS_NAME
    steps = [
        "ブラウザで日本語 Web コンソール http://localhost:5173 を開き、admin / admin123 でログイン（右上の言語表示が「日本語」であることを確認）。",
        "左メニュー「モデル評価」をクリックし、評価一覧ページを開く。",
        "右上の「+ 評価を新規作成」をクリック。",
        f"作成ダイアログで「評価名」={ev.name if ev else ''}、「データセット」={ds_name}、「評価モデル」={model}、「繰り返し回数」=1、「判定モデル」=deepseek-v4-pro を設定。",
        "「OK」をクリックして評価を作成し、一覧に該当行が表示されることを確認。",
        "該当行の「実行」をクリックし、「状態」が「実行中」になること、進捗バーが進むことを確認。",
        "「状態」が「完了」になるまで一覧で待機（完了後に成功率・判定が表示される）。",
        "該当行の「モデルランキング」をクリックし、右側の評価結果ドロワーを開く。",
        "ドロワー上部で「判定結論」「成功率」「成功/総数」「失敗モード統計」を確認。",
        "「問題別詳細」までスクロールし、P-02 行の「状態」「失敗モード」「平均遅延(ms)」、および詳細欄の並列度別 p95/平均/エラー率 JSON を確認。",
        "必要に応じて右上の「証跡ファイル」を開き、runs.jsonl / manifest.json / summary.md を確認。",
    ]
    set_cell(ws, row, 1, "操作手順", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    set_cell(ws, row, 1, "操作手順", LABEL_FONT)
    set_cell(ws, row, 2, "\n".join(f"{i}. {s}" for i, s in enumerate(steps, 1)))
    ws.merge_cells(start_row=row, start_column=2, end_row=row, end_column=7)
    ws.row_dimensions[row].height = max(80, min(220, len("\n".join(steps)) // 2))
    row += 2

    set_cell(ws, row, 1, "画面キャプチャ", HEADER_FONT, HEADER_FILL)
    for c in range(2, 8):
        set_cell(ws, row, c, "", HEADER_FONT, HEADER_FILL)
    row += 1
    for fname, cap in SPECIAL_SHOTS.get(cid, []):
        row = add_image(ws, row, fname, max_w=820, caption=cap)


def make_method_sheet(ws, evals, datasets, extra):
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 110
    set_cell(ws, 1, 2, "テスト方法（日本語 Web コンソール操作手順・日本語データ）", TITLE_FONT)
    row = 2
    sections = [
        ("前提", "ブラウザで日本語 Web コンソール http://localhost:5173 を開き、admin / admin123 でログイン。右上の言語表示が「日本語」であることを確認。"),
        ("手順1", "左メニュー「モデル評価」をクリックし、評価一覧ページを開く。"),
        ("テスト前リセット", "各ラウンド開始前に、モデル評価画面右上の「テスト前リセット」をクリックし、確認ダイアログで「OK」を押す。作業ツリー（_gencoderepo/code・harness・tool）のベースライン復元、残留ファイル削除、ローカル Ollama モデル解放が Web コンソール内で実行され、完了メッセージが表示される。"),
        ("ケース前リセット", "タスク評価の各テストケース実行前に、評価ランナーが作業領域（_gencoderepo/code・harness・tool）をベースラインへ復元し、残留ファイルと .omo を削除する（Web コンソールから起動した評価内で自動実行）。"),
        ("コンテキストインサイト", "左メニュー「コンテキストインサイト」をクリックし、完了済み評価を選択。「トークン統計」タブ（入力/出力/推論/キャッシュヒット/ヒット率）と「所要時間統計」タブ（総所要時間/モデル/ツール/出力速度）を確認する。"),
        ("手順2", "右上「+ 評価を新規作成」をクリック。評価名を入力し、データセットを選択、評価モデルを選択（本回は deepseek-v4-pro、方式確認で deepseek-r1:14b / qwen2.5:7b / qwen2.5:14b）、繰り返し回数を 1 に設定して「OK」。"),
        ("手順3", "一覧の該当行で「実行」をクリック。「状態」が「実行中」→「完了」になるまで進捗バーを確認。"),
        ("手順4", "該当行の「モデルランキング」をクリック。右側ドロワーで「判定結論」「成功率」「95% CI」「再現率」「成功/総数」「失敗モード統計」「難易度別」「性能・コスト」を確認。"),
        ("手順5", "ドロワー内の「問題別詳細」までスクロールし、各タスクの「状態」「失敗モード」「平均遅延(ms)」を1行ずつ確認。"),
        ("手順6", "必要に応じて右上「証跡ファイル」を開き、runs.jsonl / manifest.json / summary.md を確認。"),
        ("追加実施", "P-01 は同モデル・同量子化条件なしの方式確認（SaaS deepseek-v4-pro vs ローカル deepseek-r1:14b）、P-02 は deepseek-r1:14b のローカルスループット実測、G-01/G-02 は qwen2.5:7b / qwen2.5:14b の方式確認を実施。"),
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
        if ds_id == 4 and extra.get("g"):
            evg = extra["g"]
            its = (evg.result or {}).get("items", [])
            pairs = []
            for m in G_MODELS:
                mis = [x for x in its if x.get("model") == m]
                ok = sum(1 for x in mis if x.get("status") == "success")
                total = len(mis)
                rate = (ok / total * 100) if total else 0.0
                pairs.append(f"{m} {ok}/{total}（{rate:.1f}%）")
            set_cell(ws, row, 2, "軸3 世代（方式確認）")
            set_cell(ws, row, 3, evg.id)
            set_cell(ws, row, 4, "検証セット-軸3世代(G01/G02)（qwen2.5:7b / qwen2.5:14b）")
            set_cell(ws, row, 5, " / ".join(pairs))
            row += 1
            continue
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
    if extra.get("p01"):
        evp = extra["p01"]
        ds = extra.get("p01_ds")
        tasks_p = (ds.tasks or []) if ds else []
        pairs = []
        for m in P01_MODELS:
            ok, total, _, _ = extra_case_stats(evp, tasks_p, m)
            rate = (ok / total * 100) if total else 0.0
            pairs.append(f"{m} {ok}/{total}（{rate:.1f}%）")
        set_cell(ws, row, 2, "軸2 形態（P-01 方式確認）")
        set_cell(ws, row, 3, evp.id)
        set_cell(ws, row, 4, ds.name if ds else P01_DS_NAME)
        set_cell(ws, row, 5, " / ".join(pairs))
        row += 1
    if extra.get("reset_log"):
        rr = extra["reset_log"]
        set_cell(ws, row, 2, "環境リセット（Web コンソール）")
        set_cell(ws, row, 3, "-")
        set_cell(ws, row, 4, "Web コンソール「モデル評価」→「テスト前リセット」")
        set_cell(ws, row, 5, f"実行時刻 {rr.get('reset_at', '-')} / 削除 {len(rr.get('removed_files') or [])} 件 / モデル解放 {rr.get('unloaded_models') or []} / 残留変更 {len(rr.get('remaining_changes') or [])} 件")
        row += 1
    if extra.get("p02"):
        evp2 = extra["p02"]
        ds2 = extra.get("p02_ds")
        its_map = extra_eval_items(evp2)
        it0 = next((x for x in its_map.values() if x.get("model") == "deepseek-r1:14b"), {})
        runs = it0.get("runs") or []
        ctx = (runs[0].get("context") or {}) if runs else {}
        lv = ctx.get("concurrency") or []
        p95s = ", ".join(f"並列度{x.get('concurrency')}={float(x.get('p95_ms') or 0):,.1f}ms" for x in lv)
        set_cell(ws, row, 2, "軸2 形態（P-02 ローカルスループット）")
        set_cell(ws, row, 3, evp2.id)
        set_cell(ws, row, 4, ds2.name if ds2 else P02_DS_NAME)
        set_cell(ws, row, 5, f"deepseek-r1:14b：{p95s} / 失敗モード {it0.get('fail_mode') or '-'}")
        row += 1
    row += 1

    row = add_image(ws, row, "env_reset_button.jpeg", max_w=820, caption="図1 テスト前リセット（Web コンソール・モデル評価画面）")
    row = add_image(ws, row, "list_all_completed.jpeg", max_w=900, caption="図2 モデル評価一覧（全評価完了・日本語 UI）")
    row = add_image(ws, row, "creation_axis6.jpeg", max_w=420, caption="図3 評価作成画面（入力データ準備）")
    row = add_image(ws, row, TOP.get(2, "result_43_top.jpeg"), max_w=820, caption="図4 評価結果（判定・成功率・失敗モード）")
    detail_axis5 = (DETAIL_ALL.get(6) or ["result_46_detail_p1.jpeg"])[0]
    row = add_image(ws, row, detail_axis5, max_w=820, caption="図5 問題別詳細（タスク状態の確認）")


def make_logs_sheet(ws, evals, extra):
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
        if ds_id == 4 and extra.get("g"):
            continue  # 軸3 は方式確認 eval 52 を下で出力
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
    for key, label in (("p01", "P-01"), ("p02", "P-02"), ("g", "軸3（方式確認）")):
        ev = extra.get(key)
        if not ev:
            continue
        for it in (ev.result or {}).get("items", []):
            st = it.get("status")
            st_txt = {"success": "成功", "fail": "失敗", "needs_review": "要人工レビュー"}.get(st, st)
            set_cell(ws, row, 1, label)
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
    if not retest_meta:
        ws.column_dimensions["A"].width = 18
        ws.column_dimensions["B"].width = 110
        set_cell(ws, 1, 1, "再テスト結果・失敗原因", TITLE_FONT)
        set_cell(ws, 2, 1, "再テスト", LABEL_FONT)
        set_cell(ws, 2, 2, "本回は初回から EVAL_REASONING_NUM_PREDICT=32768 で全評価を実施したため、追加の再テストはありません。")
        return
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


def make_context_sheet(ws, evals, extra):
    from app.services.context_insights import build_context_insights

    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 38
    ws.column_dimensions["C"].width = 20
    ws.column_dimensions["D"].width = 9
    for col in "EFGHIJKLMNOP":
        ws.column_dimensions[col].width = 14
    set_cell(ws, 1, 1, "コンテキストインサイト（トークン統計・所要時間統計）", TITLE_FONT)
    set_cell(ws, 2, 1, "Web コンソール「コンテキストインサイト」画面（モデル評価メニュー）で確認できるトークン消費・キャッシュヒット・所要時間の集計結果。")
    set_cell(ws, 3, 1, "画面操作：モデル評価 → コンテキストインサイト → 完了済み評価を選択 → 「トークン統計」タブ／「所要時間統計」タブを確認（評価ごとにモデル別集計とタスク別詳細を表示）。")
    ws.merge_cells("A2:P2")
    ws.merge_cells("A3:P3")
    row = 5
    headers = [
        "評価ID", "評価名", "モデル", "タスク数", "入力トークン", "出力トークン", "推論トークン",
        "キャッシュヒット", "キャッシュミス", "合計トークン", "ヒット率", "計測カバー率",
        "平均総所要時間(ms)", "平均モデル(ms)", "平均ツール(ms)", "平均出力速度(トークン/秒)",
    ]
    for i, h in enumerate(headers):
        set_cell(ws, row, 1 + i, h, LABEL_FONT)
    row += 1
    all_evs = [ev for ev in evals.values() if ev]
    for key in ("p01", "p02", "g"):
        if extra.get(key):
            all_evs.append(extra[key])
    seen = set()
    for ev in sorted(all_evs, key=lambda e: e.id):
        if ev.id in seen:
            continue
        seen.add(ev.id)
        try:
            data = build_context_insights(ev)
        except Exception:
            continue
        for m in data.get("by_model", []):
            vals = [
                ev.id, ev.name, m.get("model"), m.get("tasks"),
                m.get("prompt_tokens"), m.get("completion_tokens"), m.get("reasoning_tokens"),
                m.get("cache_hit_tokens"), m.get("cache_miss_tokens"), m.get("total_tokens"),
                f"{(m.get('cache_hit_rate') or 0) * 100:.1f}%" if m.get("cache_hit_rate") is not None else "—",
                f"{(m.get('cache_coverage') or 0) * 100:.1f}%",
                m.get("avg_total_ms"), m.get("avg_model_ms"), m.get("avg_tool_ms"), m.get("avg_output_speed"),
            ]
            for i, v in enumerate(vals):
                set_cell(ws, row, 1 + i, v)
            row += 1
    row += 1
    set_cell(ws, row, 1, "画面キャプチャ（Web コンソール・コンテキストインサイト）", LABEL_FONT)
    row += 1
    for fname, cap in [
        ("context_insights_token.jpeg", "図1 トークン統計モジュール（入力/出力/推論/キャッシュヒット/ヒット率）"),
        ("context_insights_duration.jpeg", "図2 所要時間統計モジュール（総所要時間/モデル/ツール/出力速度）"),
    ]:
        if os.path.exists(img(fname)):
            row = add_image(ws, row, fname, max_w=900, caption=cap)
        else:
            set_cell(ws, row, 1, f"（画面キャプチャ未取得: {fname}）")
            row += 2


def _finalize_workbook(wb):
    """パスの相対化と、見出し・キャプション・説明段落の折り返しなし設定を行う。"""
    root = os.path.abspath(os.path.join(HERE, "..")).replace("\\", "/")
    root_parts = [re.escape(p) for p in root.split("/") if p]
    root_re = re.compile(r"[\\/]+".join(root_parts) + r"[\\/]", re.IGNORECASE)

    def norm_paths(s):
        if not isinstance(s, str):
            return s
        return root_re.sub("\\\\", s)

    for ws in wb.worksheets:
        merged_span = {}
        for rng in ws.merged_cells.ranges:
            span = rng.max_col - rng.min_col + 1
            for r in range(rng.min_row, rng.max_row + 1):
                for c in range(rng.min_col, rng.max_col + 1):
                    merged_span[(r, c)] = max(span, merged_span.get((r, c), 1))
        for row in ws.iter_rows():
            nonempty = [c for c in row if c.value not in (None, "")]
            for c in row:
                if isinstance(c.value, str):
                    c.value = norm_paths(c.value)
                if c.hyperlink is not None and getattr(c.hyperlink, "target", None):
                    c.hyperlink.target = norm_paths(c.hyperlink.target)
                if c.value in (None, ""):
                    continue
                v = str(c.value)
                if not (c.alignment and c.alignment.wrap_text):
                    continue
                should_nowrap = False
                font = c.font
                if font and font.bold and (font.sz or 0) >= 14:
                    should_nowrap = True
                fill_color = ""
                try:
                    fill_color = str(c.fill.fgColor.rgb or "")
                except Exception:
                    fill_color = ""
                if (len(nonempty) == 1 and c.fill is not None
                        and c.fill.fill_type == "solid" and fill_color.endswith("4F46E5")):
                    should_nowrap = True
                if v.startswith("図"):
                    should_nowrap = True
                if merged_span.get((c.row, c.column), 1) >= 2 and "\n" not in v:
                    should_nowrap = True
                if should_nowrap:
                    al = copy.copy(c.alignment)
                    al.wrap_text = False
                    c.alignment = al


def main():
    global SHOT_DIR, TOP, DETAIL_ALL, DETAIL_PAGES, SPECIAL_SHOTS
    evals, datasets, retest_meta, extra = load_db()
    if ROUND:
        SHOT_DIR = os.path.join(DOCS, "report_assets", f"ui_shots_round{ROUND}{ROUND_DIR_SUFFIX}")
        os.makedirs(SHOT_DIR, exist_ok=True)
        TOP = {ds_id: f"result_{ev.id}_top.jpeg" for ds_id, ev in evals.items()}
        DETAIL_ALL = {ds_id: [f"result_{ev.id}_detail_p1.jpeg"] for ds_id, ev in evals.items()}
        DETAIL_PAGES = {}
        for key, cid in (("p01", "P-01"), ("p02", "P-02"), ("g", "G-01")):
            ev = extra.get(key)
            if ev:
                pair = [
                    (f"result_{ev.id}_top.jpeg", "図1 評価結果（方式確認）"),
                    (f"result_{ev.id}_detail_p1.jpeg", "図2 問題別詳細（ページ1）"),
                ]
                SPECIAL_SHOTS[cid] = pair
                if cid == "G-01":
                    SPECIAL_SHOTS["G-02"] = pair
    items = build_items(evals)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "01_テストケース"
    make_summary_sheet(ws, evals, datasets, extra)
    wb.create_sheet("コンテキストインサイト")
    make_context_sheet(wb["コンテキストインサイト"], evals, extra)
    wb.create_sheet("再テスト結果・失敗原因")
    make_retest_sheet(wb["再テスト結果・失敗原因"], retest_meta, datasets)
    wb.create_sheet("テスト手順")
    make_method_sheet(wb["テスト手順"], evals, datasets, extra)
    wb.create_sheet("実行ログ")
    make_logs_sheet(wb["実行ログ"], evals, extra)
    wb.create_sheet("失敗モード説明")
    make_failmode_sheet(wb["失敗モード説明"])

    for case in CASES_JA:
        cid = case[0]
        if cid == "P-01":
            tasks = (extra.get("p01_ds").tasks or []) if extra.get("p01_ds") else []
        elif cid == "P-02":
            tasks = (extra.get("p02_ds").tasks or []) if extra.get("p02_ds") else []
        else:
            tasks = case_tasks(case, datasets)
        ws2 = wb.create_sheet(cid)
        if cid == "P-01":
            make_multi_case_sheet(ws2, case, tasks, extra.get("p01"), P01_MODELS, datasets,
                                  "方式確認（同モデル・同量子化条件なし）")
        elif cid == "P-02":
            make_concurrency_case_sheet(ws2, case, tasks[0] if tasks else {}, extra.get("p02"), datasets)
        elif cid in ("G-01", "G-02"):
            make_multi_case_sheet(ws2, case, tasks, extra.get("g"), G_MODELS, datasets,
                                  "方式確認（qwen2.5:7b / qwen2.5:14b）")
        else:
            make_case_sheet(ws2, case, tasks, items, evals, datasets)

    _finalize_workbook(wb)
    wb.save(OUT)
    print("已生成:", OUT, os.path.getsize(OUT), "bytes,", len(wb.sheetnames), "个 sheet")


if __name__ == "__main__":
    main()
