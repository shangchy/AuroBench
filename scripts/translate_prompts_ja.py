# -*- coding: utf-8 -*-
"""把非翻译用例的任务提示翻译成日语，生成 ja_prompt_map.json。

- 翻译源：validation_datasets.VALIDATION_DATASETS 中所有非 translation 任务的 prompt。
- 保留：文件路径、函数名、代码、JSON 键、数字、URL 等。
- 输出：console/backend/app/data/ja_prompt_map.json（{原文: 日文}）
"""
import json
import os
import re
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import httpx

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "..", "console", "backend"))
from app.data.validation_datasets import VALIDATION_DATASETS  # noqa: E402

OUT = os.path.join(ROOT, "..", "console", "backend", "app", "data", "ja_prompt_map.json")
API = "http://127.0.0.1:4000/v1/chat/completions"
MODEL = "deepseek-v4-pro"
KEY = "sk-local-eval"
BATCH = 12

SKIP_IDS = {"G-02-1", "H01-04", "H01-10", "F-08", "F-09"}


def collect():
    prompts = []
    for ds in VALIDATION_DATASETS:
        for t in ds.get("tasks", []):
            tid = t.get("id", "")
            if t.get("type") == "translation" or tid.startswith("T-") or tid in SKIP_IDS:
                continue
            p = t.get("prompt")
            if p and p not in prompts:
                prompts.append(p)
    return prompts


def translate(batch):
    sys_prompt = (
        "あなたはテスト指示文の翻訳者です。次の中国語のテスト指示文を、自然で簡潔な日本語に翻訳してください。"
        "ファイルパス、URL、関数名・変数名、コード、JSONキー、数値、単位、固有名詞は変更しないでください。"
        "中国語の用語がデータとして引用されている場合（例：「报价」）は、その語をそのまま残してください。"
        "出力は JSON 配列のみとし、各要素は対応する翻訳文にしてください。前後に説明やコードフェンスを付けないでください。"
    )
    user = json.dumps(batch, ensure_ascii=False)
    payload = {
        "model": MODEL,
        "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user}],
        "max_tokens": 4096,
        "temperature": 0.1,
    }
    r = httpx.post(API, json=payload, headers={"Authorization": f"Bearer {KEY}"}, timeout=300)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"].get("content") or ""
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    data = json.loads(text)
    if not isinstance(data, list) or len(data) != len(batch):
        raise ValueError(f"bad translation result: {type(data)} len={len(data) if isinstance(data,list) else '?'}")
    return data


def main():
    prompts = collect()
    print("unique prompts:", len(prompts))
    result = {}
    if os.path.exists(OUT):
        try:
            result = json.load(open(OUT, encoding="utf-8"))
        except Exception:
            result = {}
    todo = [p for p in prompts if not result.get(p)]
    print("todo:", len(todo))
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        for attempt in range(3):
            try:
                translations = translate(batch)
                for src, dst in zip(batch, translations):
                    result[src] = dst
                print(f"  batch {i//BATCH+1}: ok ({len(batch)})")
                break
            except Exception as e:  # noqa: BLE001
                print(f"  batch {i//BATCH+1}: retry {attempt+1} ({type(e).__name__}: {e})")
        else:
            print(f"  batch {i//BATCH+1}: FAILED, keep original")
            for src in batch:
                result.setdefault(src, src)
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        json.dump(result, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("saved:", OUT, len(result))


if __name__ == "__main__":
    main()
