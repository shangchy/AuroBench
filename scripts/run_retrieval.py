# -*- coding: utf-8 -*-
"""跑「检索」完整类别（20 任务 × 3 次）用 qwen2.5:7b，验证 140 语料数据链路。"""
import json
import os
import sys

_BACKEND = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "console", "backend"))
sys.path.insert(0, _BACKEND)
os.chdir(_BACKEND)

from app.services.eval_runner import export_evidence, run_task_evaluation  # noqa: E402

CORPUS = os.path.join(_BACKEND, "app", "data", "task_corpus_140.json")
MODEL = "qwen2.5:7b"
REPEATS = 3


def main():
    corpus = json.load(open(CORPUS, encoding="utf-8"))
    tasks = [t for t in corpus["tasks"] if t["type"] == "retrieval"]
    cfg = {MODEL: {"backend": "ollama_chat", "model_id": MODEL}}

    print(f"[检索] {len(tasks)} 任务 × {REPEATS} 次 × {MODEL}", flush=True)

    def on_progress(done, total):
        if done % 5 == 0 or done == total:
            print(f"  {done}/{total}", flush=True)

    result = run_task_evaluation(tasks, [MODEL], model_configs=cfg, repeats=REPEATS, progress_cb=on_progress)

    # 写证据
    evidence_dir = export_evidence(
        eval_id="retrieval_smoke", name="语料检索冒烟", dataset=dict(name="验证集-语料检索(R01~R20)"),
        criteria=None, result=result,
    )

    ok = sum(1 for it in result["items"] if it["status"] == "success")
    total = len(result["items"])
    print(f"\n完成：{ok}/{total} 成功（{ok/total*100:.1f}%）", flush=True)
    print(f"证据：{evidence_dir}", flush=True)

    # 逐任务明细
    for it in result["items"]:
        print(f"  {it['task_id']} {it['status']} {it.get('fail_mode') or ''}", flush=True)


if __name__ == "__main__":
    main()
