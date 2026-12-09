# -*- coding: utf-8 -*-
"""跑 140 语料指定类别（qwen2.5:7b）。用法: python run_category.py <retrieval|extraction|code|tool|translation> [--repeats N]"""
import argparse
import json
import os
import sys

_BACKEND = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "console", "backend"))
sys.path.insert(0, _BACKEND)
os.chdir(_BACKEND)

from app.services.eval_runner import export_evidence, run_task_evaluation  # noqa: E402

CORPUS = os.path.join(_BACKEND, "app", "data", "task_corpus_140.json")
MODEL = "qwen2.5:7b"

TYPE_NAME = {
    "retrieval": "检索", "extraction": "抽取", "code": "代码", "tool": "工具", "translation": "翻译",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("category", choices=TYPE_NAME.keys())
    ap.add_argument("--repeats", type=int, default=3)
    args = ap.parse_args()

    corpus = json.load(open(CORPUS, encoding="utf-8"))
    tasks = [t for t in corpus["tasks"] if t["type"] == args.category]
    cfg = {MODEL: {"backend": "ollama_chat", "model_id": MODEL, "input_price": 0.1, "output_price": 0.2}}

    print(f"[{TYPE_NAME[args.category]}] {len(tasks)} 任务 × {args.repeats} 次 × {MODEL}", flush=True)

    def on_progress(done, total):
        if done % 5 == 0 or done == total:
            print(f"  {done}/{total}", flush=True)

    result = run_task_evaluation(tasks, [MODEL], model_configs=cfg, repeats=args.repeats, progress_cb=on_progress)

    evidence_dir = export_evidence(
        eval_id=f"corpus_{args.category}", name=f"语料{TYPE_NAME[args.category]}冒烟",
        dataset=dict(name=f"验证集-语料{TYPE_NAME[args.category]}"), criteria=None, result=result,
    )

    ok = sum(1 for it in result["items"] if it["status"] == "success")
    total = len(result["items"])
    print(f"\n完成：{ok}/{total} 成功（{ok/total*100:.1f}%）", flush=True)
    print(f"证据：{evidence_dir}", flush=True)
    for it in result["items"]:
        print(f"  {it['task_id']} {it['status']} {it.get('fail_mode') or ''}", flush=True)


if __name__ == "__main__":
    main()
