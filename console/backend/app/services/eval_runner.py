# -*- coding: utf-8 -*-
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from typing import Any

import httpx

from app.core.config import settings
from app.services.env_reset import reset_case_workspace

DEFAULT_TEMPLATE = """你是一名严格的评测裁判。请根据题目要求和参考答案要点，从以下维度评估模型回答的质量。

【题目】
{prompt}

【参考答案要点】
{hints}

【模型回答】
{answer}

【评分维度】
{criteria}

请对每个维度给出 1 到 5 的整数评分（5=完全正确且优质，4=基本正确，3=部分正确，2=大部分错误，1=完全错误），并附一句简短理由。
请严格按以下格式输出，不要输出其他内容：
{dim_output}
理由：<一句话>
"""

DEFAULT_DIMENSIONS = [
    {"code": "correctness", "name": "正确性", "weight": 0.4, "description": "回答是否准确命中答案要点"},
    {"code": "completeness", "name": "完整性", "weight": 0.3, "description": "是否完整覆盖所有要点"},
    {"code": "fluency", "name": "流畅性", "weight": 0.15, "description": "表达是否自然流畅、通顺"},
    {"code": "format", "name": "格式遵循", "weight": 0.15, "description": "是否遵循题目要求的输出格式"},
]


def _clean(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def _resolve_data_file(path: str) -> str:
    """把任务 files 字段的相对路径解析为绝对路径（相对 DATA_ROOT）。"""
    if os.path.isabs(path):
        return path
    return os.path.join(settings.DATA_ROOT, path)


def _strip_html(s: str) -> str:
    s = re.sub(r"(?is)<(script|style).*?</\1>", " ", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    return re.sub(r"[ \t\r\f\v]+", " ", s).strip()


_TEXT_EXT = {".txt", ".md", ".csv", ".tsv", ".json", ".log", ".yaml", ".yml", ".ini", ".xml", ".sql", ".py", ".js", ".ts"}


def _extract_file_text(full: str, limit: int = 200000) -> tuple[str, str | None]:
    """多模态文档文本抽取：txt/md/csv/json/html/pdf/docx/xlsx/doc(尽力)/图片(OCR 尽力)。返回 (text, error)。"""
    ext = os.path.splitext(full)[1].lower()
    try:
        if ext in _TEXT_EXT:
            with open(full, "r", encoding="utf-8", errors="replace") as f:
                return f.read()[:limit], None
        if ext in (".html", ".htm"):
            with open(full, "r", encoding="utf-8", errors="replace") as f:
                return _strip_html(f.read())[:limit], None
        if ext == ".pdf":
            import pdfplumber

            chunks = []
            with pdfplumber.open(full) as pdf:
                for page in pdf.pages:
                    chunks.append(page.extract_text() or "")
            return ("\n".join(chunks))[:limit], None
        if ext == ".docx":
            from docx import Document

            d = Document(full)
            parts = [p.text for p in d.paragraphs if p.text.strip()]
            for tbl in d.tables:
                for row in tbl.rows:
                    parts.append(" | ".join(c.text.strip() for c in row.cells))
            return ("\n".join(parts))[:limit], None
        if ext in (".xlsx", ".xlsm"):
            from openpyxl import load_workbook

            wb = load_workbook(full, read_only=True, data_only=True)
            parts = []
            for ws in wb.worksheets:
                parts.append(f"[Sheet] {ws.title}")
                for row in ws.iter_rows(values_only=True):
                    cells = [str(c) for c in row if c is not None]
                    if cells:
                        parts.append(" | ".join(cells))
            wb.close()
            return ("\n".join(parts))[:limit], None
        if ext == ".doc":
            for cmd in (
                ["antiword", full],
                ["libreoffice", "--headless", "--convert-to", "txt", "--outdir", tempfile.gettempdir(), full],
            ):
                try:
                    r = subprocess.run(cmd, capture_output=True, timeout=90)
                    if r.returncode == 0 and r.stdout:
                        return r.stdout.decode("utf-8", "replace")[:limit], None
                except Exception:  # noqa: BLE001
                    pass
            return "", f"无法解析 .doc（需 antiword/libreoffice）"
        if ext in (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"):
            try:
                import pytesseract
                from PIL import Image

                return pytesseract.image_to_string(Image.open(full), lang="chi_sim+jpn+eng")[:limit], None
            except Exception:  # noqa: BLE001
                return "", "图片需OCR（未安装 tesseract），或改用视觉模型"
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            return f.read()[:limit], None
    except Exception as e:  # noqa: BLE001
        return "", f"解析失败：{str(e)[:80]}"


def _inject_files(task: dict[str, Any], prompt: str) -> tuple[str, list[str]]:
    """读取任务 files 字段引用的文件（支持 txt/pdf/docx/xlsx 等多格式），把文本追加到 prompt。
    返回 (新 prompt, 问题文件列表)。"""
    files = task.get("files") or []
    if not files:
        return prompt, []
    problems: list[str] = []
    parts = [prompt, "", "【参考文件内容】"]
    for fp in files:
        full = _resolve_data_file(str(fp))
        if not os.path.isfile(full):
            problems.append(f"{fp}(缺失)")
            continue
        content, err = _extract_file_text(full)
        if err:
            problems.append(f"{fp}({err})")
            continue
        parts.append(f"--- 文件：{fp} ---")
        parts.append(content)
    return "\n".join(parts), problems


def _generate_ollama(client: httpx.Client, model: str, prompt: str, params: dict[str, Any], api_base: str | None) -> tuple[str, dict[str, Any]]:
    url = f"{api_base or settings.OLLAMA_URL}/api/generate"
    payload = dict(params)
    payload["model"] = model
    payload["prompt"] = prompt
    payload["stream"] = False
    if "r1" in model:
        payload["think"] = False
    t0 = time.time()
    resp = client.post(url, json=payload, timeout=settings.EVAL_TIMEOUT_SECONDS)
    if resp.status_code >= 400 and "r1" in model:
        payload.pop("think", None)
        resp = client.post(url, json=payload, timeout=settings.EVAL_TIMEOUT_SECONDS)
    resp.raise_for_status()
    latency_ms = round((time.time() - t0) * 1000)
    data = resp.json()
    prompt_tokens = int(data.get("prompt_eval_count") or 0)
    completion_tokens = int(data.get("eval_count") or 0)
    total_dur = data.get("total_duration")
    eval_dur = data.get("eval_duration")
    load_dur = data.get("load_duration")
    prompt_dur = data.get("prompt_eval_duration")

    def _ms(v):
        try:
            return round(float(v) / 1e6, 1) if v is not None else None
        except (TypeError, ValueError):
            return None

    cache_hit = data.get("prompt_cache_hit_tokens")
    cache_miss = data.get("prompt_cache_miss_tokens")
    cache_supported = cache_hit is not None or cache_miss is not None
    cache_hit_val = int(cache_hit) if cache_hit is not None else (0 if cache_supported else None)
    cache_miss_val = int(cache_miss) if cache_miss is not None else (
        max(prompt_tokens - cache_hit_val, 0) if cache_supported and cache_hit_val is not None else None
    )
    eval_ms = _ms(eval_dur)
    output_speed = round(completion_tokens / (eval_ms / 1000.0), 2) if eval_ms and eval_ms > 0 else None
    model_ms = _ms(total_dur) or latency_ms
    meta = {
        "latency_ms": latency_ms,
        "tokens_in": prompt_tokens,
        "tokens_out": completion_tokens,
        "prompt_tokens_total": prompt_tokens,
        "completion_tokens_total": completion_tokens,
        "total_tokens": int(data.get("total_tokens") or (prompt_tokens + completion_tokens)),
        "cache_hit_tokens": cache_hit_val,
        "cache_miss_tokens": cache_miss_val,
        "cache_write_tokens": 0 if cache_supported else None,
        "reasoning_tokens": int(data.get("reasoning_tokens") or 0),
        "first_token_ms": None,
        "model_ms": model_ms,
        "tool_ms": 0,
        "load_ms": _ms(load_dur),
        "prompt_eval_ms": _ms(prompt_dur),
        "eval_ms": eval_ms,
        "output_speed": output_speed,
    }
    return _clean(data.get("response", "")), meta


# 推理模型名称特征：这些模型的 thinking 会占用 max_tokens 输出预算
_REASONING_MODEL_HINTS = ("r1", "reasoner", "reasoning", "thinking", "o1", "o3", "v4-pro", "v4_pro")


def _is_reasoning_model(model: str) -> bool:
    m = (model or "").lower()
    return any(h in m for h in _REASONING_MODEL_HINTS)


def _generate_openai(client: httpx.Client, model: str, prompt: str, params: dict[str, Any], api_base: str, api_key: str | None) -> tuple[str, dict[str, Any]]:
    url = f"{api_base.rstrip('/')}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key or settings.LITELLM_MASTER_KEY}"}
    base_max = int(params.get("num_predict") or 0)
    reasoning = _is_reasoning_model(model)
    # 推理模型从更大的预算起步，避免 thinking 把 384 token 全用光、content 为空
    max_tokens = max(base_max, settings.EVAL_REASONING_NUM_PREDICT) if reasoning else base_max
    retry_budget = max(max_tokens * 2, settings.EVAL_REASONING_NUM_PREDICT)

    def _call(mt: int) -> tuple[dict[str, Any], int]:
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": mt,
            "temperature": params.get("temperature"),
        }
        t0 = time.time()
        resp = client.post(url, json=payload, headers=headers, timeout=settings.EVAL_TIMEOUT_SECONDS)
        resp.raise_for_status()
        return resp.json(), round((time.time() - t0) * 1000)

    data, latency_ms = _call(max_tokens)
    text, finish_reason = _extract_openai_text(data)
    # 通用兜底：若因 max_tokens 截断导致 answer 为空（推理模型常见），用更大预算重试一次
    if not _clean(text) and finish_reason == "length" and retry_budget > max_tokens:
        data, latency_ms = _call(retry_budget)
        text, _ = _extract_openai_text(data)

    usage = data.get("usage") or {}
    prompt_tokens = int(usage.get("prompt_tokens") or 0)
    completion_tokens = int(usage.get("completion_tokens") or 0)
    total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))
    p_details = usage.get("prompt_tokens_details") if isinstance(usage.get("prompt_tokens_details"), dict) else {}
    c_details = usage.get("completion_tokens_details") if isinstance(usage.get("completion_tokens_details"), dict) else {}
    cached_raw = p_details.get("cached_tokens")
    hit_raw = usage.get("prompt_cache_hit_tokens")
    miss_raw = usage.get("prompt_cache_miss_tokens")
    cache_supported = any(v is not None for v in (cached_raw, hit_raw, miss_raw))
    cache_hit = None
    cache_miss = None
    cache_write = None
    if cache_supported:
        if hit_raw is not None:
            cache_hit = int(hit_raw)
        elif cached_raw is not None:
            cache_hit = int(cached_raw)
        else:
            cache_hit = 0
        cache_miss = int(miss_raw) if miss_raw is not None else max(prompt_tokens - cache_hit, 0)
        write_raw = usage.get("cache_creation_input_tokens")
        cache_write = int(write_raw) if write_raw is not None else 0
    reasoning_tokens = int(
        c_details.get("reasoning_tokens")
        or usage.get("reasoning_tokens")
        or 0
    )
    meta = {
        "latency_ms": latency_ms,
        "tokens_in": prompt_tokens,
        "tokens_out": completion_tokens,
        "prompt_tokens_total": prompt_tokens,
        "completion_tokens_total": completion_tokens,
        "total_tokens": total_tokens,
        "cache_hit_tokens": cache_hit,
        "cache_miss_tokens": cache_miss,
        "cache_write_tokens": cache_write,
        "reasoning_tokens": reasoning_tokens,
        "first_token_ms": None,
        "model_ms": latency_ms,
        "tool_ms": 0,
        "output_speed": round(completion_tokens / (latency_ms / 1000.0), 2) if latency_ms and latency_ms > 0 else None,
    }
    return _clean(text), meta


def _extract_openai_text(data: dict[str, Any]) -> tuple[str, str | None]:
    """从 OpenAI 兼容响应中提取答案正文与 finish_reason（忽略 reasoning_content）。"""
    choices = data.get("choices") or []
    if not choices:
        return "", None
    choice = choices[0] or {}
    msg = choice.get("message") or {}
    return str(msg.get("content") or ""), choice.get("finish_reason")


OPENAI_BACKENDS = {"openai", "openai_chat", "litellm", "saas", "vllm"}


def _generate(client: httpx.Client, model: str, prompt: str, params: dict[str, Any], cfg: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    cfg = cfg or {}
    backend = cfg.get("backend") or "ollama_chat"
    api_base = cfg.get("api_base") or None
    model_id = cfg.get("model_id") or model
    if backend in OPENAI_BACKENDS and api_base:
        return _generate_openai(client, model_id, prompt, params, api_base, cfg.get("api_key"))
    return _generate_ollama(client, model_id, prompt, params, api_base)


def _rule_score(q: dict[str, Any], answer: str) -> float | None:
    hints = q.get("hints", [])
    if not hints:
        return None
    a = answer.lower()
    hit = sum(1 for h in hints if str(h).lower() in a)
    return round(hit / len(hints) * 100, 1)


def _render(template: str, **vals: Any) -> str:
    for k, v in vals.items():
        template = template.replace("{" + k + "}", str(v))
    return template


def _normalize_criteria(criteria: dict[str, Any] | None) -> dict[str, Any]:
    if not criteria:
        return {"dimensions": list(DEFAULT_DIMENSIONS), "template": DEFAULT_TEMPLATE}
    dims = criteria.get("dimensions") or list(DEFAULT_DIMENSIONS)
    template = criteria.get("template") or DEFAULT_TEMPLATE
    return {"dimensions": dims, "template": template}


def _build_judge_prompt(criteria: dict[str, Any], q: dict[str, Any], answer: str) -> str:
    dims = criteria["dimensions"]
    criteria_text = "\n".join(f"- {d['name']}：{d['description']}" for d in dims)
    dim_output = "\n".join(f"{d['name']}：<1-5>" for d in dims)
    return _render(
        criteria["template"],
        prompt=q["prompt"],
        hints="、".join(str(h) for h in q.get("hints", [])),
        answer=answer[:1500],
        criteria=criteria_text,
        dim_output=dim_output,
    )


def _judge_score(
    client: httpx.Client,
    judge_model: str,
    q: dict[str, Any],
    answer: str,
    criteria: dict[str, Any],
    judge_cfg: dict[str, Any] | None = None,
) -> tuple[float, dict[str, int], str]:
    dims = criteria["dimensions"]
    prompt = _build_judge_prompt(criteria, q, answer)
    judge_params = {"temperature": 0.0, "num_predict": settings.EVAL_JUDGE_NUM_PREDICT}
    try:
        text, _ = _generate(client, judge_model, prompt, judge_params, judge_cfg)
    except Exception as e:  # noqa: BLE001
        return 3.0, {}, f"judge error: {e}"

    if not dims:
        m = re.search(r"分数\s*[:：]\s*([1-5])", text)
        if not m:
            m = re.search(r"([1-5])", text)
        return float(int(m.group(1)) if m else 3), {}, text.strip()

    scores: dict[str, int] = {}
    for d in dims:
        m = re.search(rf"{re.escape(str(d['name']))}\s*[:：]\s*([1-5])", text)
        scores[str(d["code"])] = int(m.group(1)) if m else 3

    total_w = sum(float(d.get("weight", 0)) for d in dims)
    if total_w > 0:
        weighted = sum(float(d.get("weight", 0)) * scores.get(str(d["code"]), 3) for d in dims) / total_w
    else:
        weighted = sum(scores.values()) / len(scores) if scores else 3.0
    weighted = round(weighted, 2)

    reason_m = re.search(r"理由\s*[:：]\s*(.+)", text)
    reason = reason_m.group(1).strip() if reason_m else text.strip()
    return weighted, scores, reason


def _total(rule: float | None, judge: float) -> float:
    if rule is None:
        return round(judge * 20, 1)
    return round(0.5 * rule + 0.5 * judge * 20, 1)


def run_evaluation(
    questions: list[dict[str, Any]],
    models: list[str],
    judge_model: str,
    criteria: dict[str, Any] | None = None,
    model_configs: dict[str, dict[str, Any]] | None = None,
    progress_cb: Any = None,
) -> dict[str, Any]:
    crit = _normalize_criteria(criteria)
    configs = model_configs or {}
    gen_params = {
        "temperature": settings.EVAL_GEN_TEMPERATURE,
        "top_p": settings.EVAL_GEN_TOP_P,
        "num_predict": settings.EVAL_GEN_NUM_PREDICT,
    }
    total = len(models) * len(questions)
    done = 0
    items: list[dict[str, Any]] = []
    with httpx.Client(timeout=settings.EVAL_TIMEOUT_SECONDS) as client:
        for model in models:
            for q in questions:
                qid = q["id"]
                dimension = q.get("dimension", "general")
                try:
                    answer, meta = _generate(client, model, q["prompt"], gen_params, configs.get(model))
                    rule = _rule_score(q, answer)
                    judge, judge_scores, reason = _judge_score(client, judge_model, q, answer, crit, configs.get(judge_model))
                    items.append(
                        {
                            "model": model,
                            "qid": qid,
                            "dimension": dimension,
                            "rule": rule,
                            "judge": judge,
                            "judge_scores": judge_scores,
                            "judge_reason": reason,
                            "total": _total(rule, judge),
                            "answer": answer[:500],
                            "latency_ms": meta["latency_ms"],
                            "tokens_in": meta["tokens_in"],
                            "tokens_out": meta["tokens_out"],
                        }
                    )
                except Exception as e:  # noqa: BLE001
                    items.append(
                        {
                            "model": model,
                            "qid": qid,
                            "dimension": dimension,
                            "rule": None,
                            "judge": None,
                            "judge_scores": {},
                            "judge_reason": "",
                            "total": None,
                            "answer": "",
                            "latency_ms": 0,
                            "tokens_in": 0,
                            "tokens_out": 0,
                            "error": str(e),
                        }
                    )
                done += 1
                if progress_cb:
                    progress_cb(done, total)

    ranking: list[dict[str, Any]] = []
    model_avg: dict[str, list[float]] = {}
    for it in items:
        if it["total"] is not None:
            model_avg.setdefault(it["model"], []).append(it["total"])
    for model, vals in sorted(model_avg.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
        ranking.append({"model": model, "average": round(sum(vals) / len(vals), 1)})

    dim_map: dict[str, list[float]] = {}
    for it in items:
        if it["total"] is not None:
            dim_map.setdefault(it["dimension"], []).append(it["total"])
    dim_avg = {d: round(sum(v) / len(v), 1) for d, v in dim_map.items()}

    perf: list[dict[str, Any]] = []
    perf_map: dict[str, dict[str, Any]] = {}
    for it in items:
        p = perf_map.setdefault(it["model"], {"lat": [], "tin": 0, "tout": 0, "err": 0, "n": 0})
        p["n"] += 1
        if it.get("error"):
            p["err"] += 1
        else:
            p["lat"].append(it.get("latency_ms") or 0)
            p["tin"] += it.get("tokens_in") or 0
            p["tout"] += it.get("tokens_out") or 0
    for model, p in perf_map.items():
        lat = p["lat"]
        avg_lat = round(sum(lat) / len(lat)) if lat else 0
        pr = configs.get(model, {})
        in_price = float(pr.get("input_price") or 0)
        out_price = float(pr.get("output_price") or 0)
        cost = round(p["tin"] / 1e6 * in_price + p["tout"] / 1e6 * out_price, 6)
        perf.append(
            {
                "model": model,
                "avg_latency_ms": avg_lat,
                "tokens_in": p["tin"],
                "tokens_out": p["tout"],
                "total_tokens": p["tin"] + p["tout"],
                "error_count": p["err"],
                "error_rate": round(p["err"] / p["n"], 4),
                "cost": cost,
            }
        )

    return {
        "mode": "question",
        "items": items,
        "ranking": ranking,
        "dimensions": dim_avg,
        "criteria_dimensions": crit["dimensions"],
        "performance": perf,
    }


def _run_subprocess(cmd: list[str], timeout: int, cwd: str | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    """Windows 下 npm 等 CLI 是 .cmd shim，需 shell=True；强制 UTF-8 解码（opencode 输出 UTF-8）。"""
    if os.name == "nt" and cmd and not os.path.isabs(str(cmd[0])):
        return subprocess.run(
            subprocess.list2cmdline([str(c) for c in cmd]),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, cwd=cwd, env=env, shell=True,
        )
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, cwd=cwd, env=env,
    )


def _resolve_verify_python() -> str:
    """返回可用的 Python 解释器命令，规避 Windows 商店版 python.exe 存根。

    优先选择能运行 pytest 的解释器（编码 bench 需要），否则退化为任意可运行的解释器；
    结果缓存，避免每个任务重复探测。
    """
    global _VERIFY_PYTHON, _VERIFY_PYTHON_RESOLVED
    if _VERIFY_PYTHON_RESOLVED:
        return _VERIFY_PYTHON or "python"
    _VERIFY_PYTHON_RESOLVED = True

    candidates: list[str] = []
    if os.name == "nt":
        candidates += ["py", "python3", "python"]
    candidates.append(sys.executable)
    if os.name != "nt":
        candidates += ["python3", "python"]

    def _probe(cand: str, args: list[str]) -> bool:
        try:
            r = subprocess.run(
                [cand, *args], capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=20,
            )
        except Exception:  # noqa: BLE001
            return False
        return r.returncode == 0

    for cand in candidates:
        if cand and _probe(cand, ["-m", "pytest", "--version"]):
            _VERIFY_PYTHON = cand
            return cand
    for cand in candidates:
        if cand and _probe(cand, ["-c", "import sys"]):
            _VERIFY_PYTHON = cand
            return cand
    _VERIFY_PYTHON = "python"
    return "python"


_VERIFY_PYTHON: str | None = None
_VERIFY_PYTHON_RESOLVED = False
_PYTHON_TOKENS = {"python", "python3", "python.exe", "python3.exe"}


def _resolve_verify_cmd(cmd: list[str]) -> list[str]:
    """把 verify 命令首位的 python/python3 替换为可用解释器（Windows 商店存根修复）。"""
    if not cmd:
        return cmd
    first = str(cmd[0])
    if os.path.basename(first).lower() in _PYTHON_TOKENS:
        return [_resolve_verify_python(), *[str(c) for c in cmd[1:]]]
    return [str(c) for c in cmd]


def _verify_task(answer: str, task: dict[str, Any]) -> tuple[bool, str, str]:
    """校验任务输出：规则命中（expected）优先，其次命令校验（verify）。返回 (成功, 失败模式, 详情)。"""
    expected = task.get("expected") or []
    if isinstance(expected, dict):
        # 抽取：expected 为 {字段: 值}，检查「值」是否出现在回答中
        expected = [str(v) for v in expected.values()]
    if expected:
        a = answer.lower()
        # 归一化：去掉逗号与空白（金额 150,000 vs 150000）
        a_norm = a.replace(",", "").replace(" ", "")
        hit = 0
        for e in expected:
            e_norm = str(e).lower().replace(",", "").replace(" ", "")
            if e_norm and e_norm in a_norm:
                hit += 1
        if task.get("match") == "any":
            ok = hit >= 1
        else:
            ok = hit >= len(expected)
        return ok, ("" if ok else "intent_misunderstanding"), f"rule {hit}/{len(expected)}"

    verify = _resolve_verify_cmd(task.get("verify") or [])
    if verify:
        with tempfile.TemporaryDirectory() as tmp:
            ans_file = os.path.join(tmp, "answer.txt")
            with open(ans_file, "w", encoding="utf-8") as f:
                f.write(answer)
            env = {**os.environ, "ANSWER_FILE": ans_file}
            timeout = int(task.get("timeout_min", 10) or 10) * 60
            try:
                r = _run_subprocess(verify, timeout, cwd=task.get("cwd") or tmp, env=env)
            except subprocess.TimeoutExpired:
                return False, "timeout", "verify timeout"
            except Exception as e:  # noqa: BLE001
                return False, "tool_misuse", f"verify error: {e}"
            detail = (r.stdout or "")[:200] + (r.stderr or "")[:200]
            if r.returncode == 0:
                return True, "", detail
            return False, "intent_misunderstanding", detail
    return False, "format_error", "no verifier configured"


_JP_KANA_RE = re.compile(r"[\u3040-\u30ff]")


def _fallback_auto_judge(task: dict[str, Any], answer: str) -> tuple[bool, str, str]:
    """无 expected/verify 时的弱自动判定（结果仅供参考，需人工复核）。"""
    ans = (answer or "").strip()
    ttype = task.get("type", "")
    if not ans:
        return False, "format_error", "weak auto: 回答为空"
    if ttype == "translation":
        if not _JP_KANA_RE.search(ans):
            return False, "intent_misunderstanding", "weak auto: 未检测到日文假名"
        if len(ans) < 10:
            return False, "intent_misunderstanding", "weak auto: 日文内容过短"
        return True, "", "weak auto: 检测到日文假名且非空（未校验语义/术语）"
    if ttype in ("summary", "documentation"):
        if len(ans) < 20:
            return False, "intent_misunderstanding", "weak auto: 内容过短"
        return True, "", "weak auto: 非空且长度达标（未校验摘要/文档质量）"
    if len(ans) < 2:
        return False, "format_error", "weak auto: 回答过短"
    return True, "", "weak auto: 非空回答（未校验正确性）"


def _parse_command_events(stdout: str) -> dict[str, Any]:
    """尽力解析 opencode --format json 的 NDJSON 事件，提取 steps/tokens/cache/cost/completed。"""
    steps = 0
    tokens_in = 0
    tokens_out = 0
    reasoning = 0
    cache_read = 0
    cache_write = 0
    has_cache = False
    tool_ms = 0.0
    has_tool_time = False
    cost = 0.0
    completed = False
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        steps += 1
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        part = obj.get("part") if isinstance(obj.get("part"), dict) else {}
        if obj.get("type") in ("step_finish", "step-finish") or part.get("type") in ("step_finish", "step-finish"):
            completed = True
        if part.get("type") == "tool":
            st = ((part.get("state") or {}).get("time") or {}) if isinstance(part.get("state"), dict) else {}
            s0, s1 = st.get("start"), st.get("end")
            if isinstance(s0, (int, float)) and isinstance(s1, (int, float)) and s1 >= s0:
                tool_ms += float(s1 - s0)
                has_tool_time = True
        for c in (obj.get("cost"), part.get("cost")):
            if c is not None:
                try:
                    cost += float(c)
                except (TypeError, ValueError):
                    pass
        for t in (obj.get("tokens"), obj.get("usage"), part.get("tokens")):
            if isinstance(t, dict):
                tokens_in += int(t.get("input") or t.get("prompt_tokens") or 0)
                tokens_out += int(t.get("output") or t.get("completion_tokens") or 0)
                reasoning += int(t.get("reasoning") or t.get("reasoning_tokens") or 0)
                cache = t.get("cache") if isinstance(t.get("cache"), dict) else None
                if cache is not None:
                    has_cache = True
                    cache_read += int(cache.get("read") or 0)
                    cache_write += int(cache.get("write") or 0)
    prompt_total = tokens_in + cache_read
    completion_total = tokens_out + reasoning
    return {
        "steps": steps, "tokens_in": tokens_in, "tokens_out": tokens_out,
        "cost": cost, "completed": completed,
        "prompt_tokens_total": prompt_total,
        "completion_tokens_total": completion_total,
        "total_tokens": prompt_total + completion_total,
        "cache_hit_tokens": cache_read if has_cache else None,
        "cache_miss_tokens": tokens_in if has_cache else None,
        "cache_write_tokens": cache_write if has_cache else None,
        "reasoning_tokens": reasoning,
        "tool_ms": round(tool_ms, 1) if has_tool_time else None,
    }


def _extract_opencode_text(stdout: str) -> str:
    """从 opencode NDJSON 提取 agent 文本产出（text 事件 + 工具调用摘要）。"""
    texts: list[str] = []
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        part = obj.get("part") if isinstance(obj.get("part"), dict) else {}
        if part.get("type") == "text" and part.get("text"):
            t = str(part["text"]).strip()
            if not t:
                continue
            if t.startswith("{"):
                try:
                    tc = json.loads(t)
                    if isinstance(tc, dict) and tc.get("name"):
                        texts.append(f"[工具调用: {tc['name']}]")
                        continue
                except json.JSONDecodeError:
                    pass
            texts.append(t)
        elif part.get("type") == "tool" and part.get("tool"):
            texts.append(f"[工具: {part['tool']}]")
    return "\n".join(texts).strip()


def _detect_command_failure(text: str) -> tuple[bool, str]:
    """检测命令式任务输出的失败/反问信号。返回 (是否失败, 失败模式)。"""
    t = (text or "").lower()
    for kw in ("permission", "rejected", "denied", "auto-reject", "请提供", "提供该", "无法提供", "不能提供"):
        if kw in t:
            return True, "refusal"
    for kw in ("failed", "error:", "exception", "traceback", "syntax error", "失败", "错误"):
        if kw in t:
            return True, "tool_misuse"
    return False, ""


def _parse_dsh_events(stdout: str) -> dict[str, Any]:
    """解析 dsh（DeepSeek Harness）headless --json 的 NDJSON 事件。"""
    steps = 0
    tokens_in = 0
    tokens_out = 0
    reasoning = 0
    cache_read = 0
    has_cache = False
    completed = False
    texts: list[str] = []
    ctx: dict[str, int] = {}
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict):
            continue
        t = obj.get("type")
        if t:
            ctx[t] = ctx.get(t, 0) + 1
        if t == "status":
            phase = obj.get("phase")
            if phase in ("step_start", "step_end"):
                steps += 1
            usage = obj.get("usage") or {}
            tokens_in += int(usage.get("inputTokens") or 0)
            tokens_out += int(usage.get("outputTokens") or 0)
            reasoning += int(usage.get("reasoningTokens") or 0)
            if "cacheReadTokens" in usage:
                has_cache = True
                cache_read += int(usage.get("cacheReadTokens") or 0)
            if phase == "turn_end":
                reason = obj.get("reason") or {}
                if reason.get("kind") == "completed":
                    completed = True
        elif t == "text":
            txt = str(obj.get("text") or "").strip()
            if txt and txt.lower() != "none":
                texts.append(txt)
        elif t == "final":
            reason = obj.get("reason") or {}
            if reason.get("kind") == "completed":
                completed = True
            txt = str(obj.get("text") or "").strip()
            if txt and txt.lower() != "none":
                texts.append(txt)
    prompt_total = tokens_in + cache_read
    completion_total = tokens_out + reasoning
    return {
        "steps": steps, "tokens_in": tokens_in, "tokens_out": tokens_out,
        "completed": completed, "answer": "\n".join(texts).strip(), "context": ctx,
        "prompt_tokens_total": prompt_total,
        "completion_tokens_total": completion_total,
        "total_tokens": prompt_total + completion_total,
        "cache_hit_tokens": cache_read if has_cache else None,
        "cache_miss_tokens": tokens_in if has_cache else None,
        "cache_write_tokens": 0 if has_cache else None,
        "reasoning_tokens": reasoning,
        "tool_ms": None,
    }


def _run_command_task(task: dict[str, Any], model: str) -> dict[str, Any]:
    """命令式任务：直接执行 command（如 opencode），命令内部自行调用模型。"""
    cmd = task.get("command") or []
    prompt = task.get("prompt", "")
    cmd = [str(c).replace("{prompt}", prompt).replace("{model}", model) for c in cmd]
    cwd = task.get("cwd")
    harness = task.get("harness", "opencode")
    timeout = int(task.get("timeout_min", 10) or 10) * 60
    t0 = time.time()
    # 若在 git 仓库内执行，先复位工作区，保证可重复
    if cwd:
        try:
            _run_subprocess(["git", "checkout", "--", "."], 60, cwd=cwd)
        except Exception:  # noqa: BLE001
            pass
    try:
        r = _run_subprocess(cmd, timeout, cwd=cwd)
    except subprocess.TimeoutExpired:
        return {
            "status": "fail", "fail_mode": "timeout", "detail": "command timeout", "output": "",
            "steps": 0, "tokens_in": 0, "tokens_out": 0, "cost": 0.0,
            "e2e_ms": round((time.time() - t0) * 1000),
        }
    except Exception as e:  # noqa: BLE001
        return {
            "status": "fail", "fail_mode": "tool_misuse", "detail": str(e), "output": "",
            "steps": 0, "tokens_in": 0, "tokens_out": 0, "cost": 0.0,
            "e2e_ms": round((time.time() - t0) * 1000),
        }
    if harness == "dsh":
        ev = _parse_dsh_events(r.stdout or "")
        answer = ev["answer"]
    else:
        ev = _parse_command_events(r.stdout or "")
        answer = _extract_opencode_text(r.stdout or "")
    detail = (r.stdout or "") + (r.stderr or "")
    # 命令是否正常跑完（exit code 会因 EPIPE 噪音非 0，以完成事件兜底）
    ran_ok = (r.returncode == 0) or ev["completed"]
    # bench 校验：配置了 verify 时以 verify 为唯一权威（前提是命令跑完），
    # 不再用关键词预判——否则工具中间输出（RemoteException / 中间测试失败等）会误杀，
    # 且在旧逻辑下还会因误判直接跳过 verify。
    verify = _resolve_verify_cmd(task.get("verify") or [])
    if verify:
        if not ran_ok:
            ok = False
            fail_mode = "tool_misuse"
        else:
            ok = True
            fail_mode = ""
            try:
                vr = _run_subprocess(verify, timeout, cwd=cwd)
                detail += "\n[verify] " + ((vr.stdout or "") + (vr.stderr or ""))[:400]
                if vr.returncode != 0:
                    ok = False
                    fail_mode = "intent_misunderstanding"
            except subprocess.TimeoutExpired:
                ok = False
                fail_mode = "timeout"
            except Exception as e:  # noqa: BLE001
                ok = False
                fail_mode = "tool_misuse"
                detail += f"\n[verify] error: {e}"
    else:
        # 无 verify：退回失败信号检测，且只扫描模型最终答案（不扫原始 NDJSON/工具输出）
        if not ran_ok:
            ok = False
            fail_mode = "tool_misuse"
        else:
            fail, fail_mode = _detect_command_failure(answer)
            ok = not fail
    return {
        "status": "success" if ok else "fail",
        "fail_mode": "" if ok else (fail_mode or "intent_misunderstanding"),
        "detail": detail,
        "output": r.stdout or "",
        "answer": answer,
        "steps": ev["steps"],
        "tokens_in": ev["tokens_in"],
        "tokens_out": ev["tokens_out"],
        "cost": ev.get("cost", 0.0),
        "context": ev.get("context"),
        "prompt_tokens_total": ev.get("prompt_tokens_total", ev["tokens_in"]),
        "completion_tokens_total": ev.get("completion_tokens_total", ev["tokens_out"]),
        "total_tokens": ev.get("total_tokens", ev["tokens_in"] + ev["tokens_out"]),
        "cache_hit_tokens": ev.get("cache_hit_tokens"),
        "cache_miss_tokens": ev.get("cache_miss_tokens"),
        "cache_write_tokens": ev.get("cache_write_tokens"),
        "reasoning_tokens": ev.get("reasoning_tokens", 0),
        "first_token_ms": None,
        "model_ms": None,
        "tool_ms": ev.get("tool_ms"),
        "output_speed": None,
        "e2e_ms": round((time.time() - t0) * 1000),
    }


def _run_concurrency_task(
    client: httpx.Client,
    task: dict[str, Any],
    model: str,
    cfg: dict[str, Any] | None,
) -> dict[str, Any]:
    """P-03 并发负载：以 1/2/4 并发打同一问题，统计 p95 延迟与错误率，按阈值判定。"""
    import concurrent.futures

    levels = task.get("concurrency_levels") or [1, 2, 4]
    per_level = int(task.get("requests_per_level") or 10)
    prompt = task.get("prompt", "")
    params = {
        "temperature": settings.EVAL_GEN_TEMPERATURE,
        "top_p": settings.EVAL_GEN_TOP_P,
        "num_predict": settings.EVAL_GEN_NUM_PREDICT,
    }
    results: list[dict[str, Any]] = []
    for level in levels:
        lat: list[float] = []
        err = 0

        def one(_: int) -> None:
            nonlocal err
            t0 = time.time()
            try:
                _generate(client, model, prompt, params, cfg)
                lat.append((time.time() - t0) * 1000)
            except Exception:  # noqa: BLE001
                err += 1

        with concurrent.futures.ThreadPoolExecutor(max_workers=level) as ex:
            list(ex.map(one, range(per_level)))
        lat.sort()
        p95 = lat[int(len(lat) * 0.95)] if lat else 0
        results.append(
            {
                "concurrency": level,
                "requests": per_level,
                "success": per_level - err,
                "errors": err,
                "error_rate": round(err / per_level, 4) if per_level else 0,
                "p95_ms": round(p95, 1),
                "avg_ms": round(sum(lat) / len(lat), 1) if lat else 0,
            }
        )

    exp = task.get("expected") or {}
    ok = True
    fail_mode = ""
    if isinstance(exp, dict):
        p95_max = exp.get("p95_ms_max")
        err_max = exp.get("error_rate_max")
        if p95_max is not None:
            for r in results:
                if r["p95_ms"] > float(p95_max):
                    ok = False
                    fail_mode = "p95_exceeded"
        if err_max is not None:
            for r in results:
                if r["error_rate"] > float(err_max):
                    ok = False
                    fail_mode = fail_mode or "error_rate_exceeded"
    return {
        "status": "success" if ok else "fail",
        "fail_mode": fail_mode or None,
        "e2e_ms": 0,
        "latency_ms": 0,
        "tokens_in": 0,
        "tokens_out": 0,
        "detail": json.dumps(results, ensure_ascii=False),
        "context": {"concurrency": results},
    }


def _wilson(x: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    """Wilson 95% 置信区间，返回 (下界, 点估计, 上界)。"""
    if n == 0:
        return 0.0, 0.0, 0.0
    p = x / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return round(max(0.0, center - margin), 4), round(p, 4), round(min(1.0, center + margin), 4)


def _judge(success_rate: float | None, thresholds: dict[str, float] | None = None) -> dict[str, Any]:
    """Go / 条件付 Go / No-Go 判定（阈值可配置，默认 ≥0.8 Go，≥0.7 条件付 Go）。"""
    th = thresholds or {"go": 0.8, "conditional_go": 0.7}
    if success_rate is None:
        return {"conclusion": "no_go", "success_rate": None, "thresholds": th}
    if success_rate >= th["go"]:
        conclusion = "go"
    elif success_rate >= th["conditional_go"]:
        conclusion = "conditional_go"
    else:
        conclusion = "no_go"
    return {"conclusion": conclusion, "success_rate": success_rate, "thresholds": th}


DIFFICULTY_WEIGHTS = {"easy": 0.3, "medium": 0.4, "hard": 0.3}


def _stratify(items: list[dict[str, Any]]) -> dict[str, Any]:
    """难度分层成功率（易0.3/中0.4/难0.3 加权，缺失层重归一化）。"""
    result: dict[str, Any] = {}
    for d in ("easy", "medium", "hard"):
        group = [
            it for it in items
            if it.get("difficulty") == d
            and (it.get("status") in ("success", "fail") or not settings.EVAL_AUTO_ONLY)
        ]
        if group:
            ok = sum(1 for it in group if it["status"] == "success")
            result[d] = {"total": len(group), "success": ok, "success_rate": round(ok / len(group), 4)}
        else:
            result[d] = {"total": 0, "success": 0, "success_rate": None}
    available = {d: v for d, v in result.items() if v["success_rate"] is not None}
    total_w = sum(DIFFICULTY_WEIGHTS[d] for d in available)
    if available and total_w > 0:
        weighted = sum(DIFFICULTY_WEIGHTS[d] * available[d]["success_rate"] for d in available) / total_w
        result["weighted"] = round(weighted, 4)
    else:
        result["weighted"] = None
    return result


def cohens_kappa(a: list[Any], b: list[Any]) -> tuple[float, float]:
    """Cohen's κ 一致性系数，返回 (κ, 观察一致率 Po)。"""
    n = len(a)
    if n == 0:
        return 0.0, 0.0
    cats = sorted(set(a) | set(b))
    idx = {c: i for i, c in enumerate(cats)}
    m = len(cats)
    matrix = [[0] * m for _ in range(m)]
    for x, y in zip(a, b):
        matrix[idx[x]][idx[y]] += 1
    po = sum(matrix[i][i] for i in range(m)) / n
    pe = 0.0
    for i in range(m):
        row = sum(matrix[i])
        col = sum(matrix[j][i] for j in range(m))
        pe += (row / n) * (col / n)
    kappa = (po - pe) / (1 - pe) if abs(1 - pe) > 1e-9 else 0.0
    return round(kappa, 4), round(po, 4)


def run_task_evaluation(
    tasks: list[dict[str, Any]],
    models: list[str],
    model_configs: dict[str, dict[str, Any]] | None = None,
    repeats: int = 3,
    progress_cb: Any = None,
) -> dict[str, Any]:
    configs = model_configs or {}
    repeats = max(1, repeats)
    gen_params = {
        "temperature": settings.EVAL_GEN_TEMPERATURE,
        "top_p": settings.EVAL_GEN_TOP_P,
        "num_predict": settings.EVAL_GEN_NUM_PREDICT,
    }
    total = len(models) * len(tasks) * repeats
    done = 0
    items: list[dict[str, Any]] = []
    with httpx.Client(timeout=settings.EVAL_TIMEOUT_SECONDS) as client:
        for model in models:
            for task in tasks:
                tid = task["id"]
                ttype = task.get("type", "general")
                difficulty = task.get("difficulty", "medium")
                is_human = task.get("judge") == "human"
                # 全部自动判定：默认忽略 judge:"human" 分流；EVAL_FORCE_AUTO_JUDGE=False 时恢复人工评审
                treat_human = is_human and not settings.EVAL_FORCE_AUTO_JUDGE
                runs: list[dict[str, Any]] = []
                for _ in range(repeats):
                    # 各テストケース（各試行）の実行前に作業領域の残留物を初期化し、相互干渉を防ぐ
                    reset_case_workspace()
                    t0 = time.time()
                    if ttype == "concurrency":
                        r = _run_concurrency_task(client, task, model, configs.get(model))
                        runs.append(r)
                    elif task.get("command"):
                        r = _run_command_task(task, model)
                        r["latency_ms"] = 0
                        # dsh 等 harness 无 cost 事件，按 token × 单价补算成本
                        cfg = configs.get(model) or {}
                        if not r.get("cost"):
                            in_price = float(cfg.get("input_price") or 0)
                            out_price = float(cfg.get("output_price") or 0)
                            r["cost"] = round(
                                (r.get("tokens_in") or 0) / 1e6 * in_price
                                + (r.get("tokens_out") or 0) / 1e6 * out_price,
                                6,
                            )
                        r["auto_judge"] = "rule" if task.get("verify") else "weak"
                        r["needs_human_review"] = bool(is_human or not task.get("verify"))
                        if treat_human:
                            r["status"] = "needs_review"
                            r["fail_mode"] = None
                        runs.append(r)
                    else:
                        try:
                            prompt, missing = _inject_files(task, task["prompt"])
                            answer, meta = _generate(client, model, prompt, gen_params, configs.get(model))
                            if treat_human:
                                runs.append(
                                    {
                                        "status": "needs_review",
                                        "fail_mode": None,
                                        "e2e_ms": round((time.time() - t0) * 1000),
                                        "latency_ms": meta["latency_ms"],
                                        "tokens_in": meta["tokens_in"],
                                        "tokens_out": meta["tokens_out"],
                                        "detail": "human evaluation required",
                                        "answer": answer,
                                        "files": task.get("files") or [],
                                        "auto_judge": "human",
                                        "needs_human_review": True,
                                    }
                                )
                            else:
                                has_auto = bool(task.get("expected")) or bool(task.get("verify"))
                                if has_auto:
                                    ok, fail_mode, detail = _verify_task(answer, task)
                                    auto_kind = "rule"
                                else:
                                    ok, fail_mode, detail = _fallback_auto_judge(task, answer)
                                    auto_kind = "weak"
                                if missing:
                                    detail = f"{detail} [文件问题: {','.join(missing)}]"
                                runs.append(
                                    {
                                        "status": "success" if ok else "fail",
                                        "fail_mode": fail_mode or None,
                                        "e2e_ms": round((time.time() - t0) * 1000),
                                        "latency_ms": meta["latency_ms"],
                                        "tokens_in": meta["tokens_in"],
                                        "tokens_out": meta["tokens_out"],
                                        "prompt_tokens_total": meta.get("prompt_tokens_total", meta["tokens_in"]),
                                        "completion_tokens_total": meta.get("completion_tokens_total", meta["tokens_out"]),
                                        "total_tokens": meta.get("total_tokens", meta["tokens_in"] + meta["tokens_out"]),
                                        "cache_hit_tokens": meta.get("cache_hit_tokens"),
                                        "cache_miss_tokens": meta.get("cache_miss_tokens"),
                                        "cache_write_tokens": meta.get("cache_write_tokens"),
                                        "reasoning_tokens": meta.get("reasoning_tokens", 0),
                                        "first_token_ms": meta.get("first_token_ms"),
                                        "model_ms": meta.get("model_ms", meta["latency_ms"]),
                                        "tool_ms": meta.get("tool_ms"),
                                        "output_speed": meta.get("output_speed"),
                                        "detail": detail[:200],
                                        "answer": answer,
                                        "files": task.get("files") or [],
                                        "auto_judge": auto_kind,
                                        "needs_human_review": bool(is_human or auto_kind == "weak"),
                                    }
                                )
                        except Exception as e:  # noqa: BLE001
                            runs.append(
                                {
                                    "status": "fail",
                                    "fail_mode": "tool_misuse" if "404" in str(e) else "other",
                                    "e2e_ms": round((time.time() - t0) * 1000),
                                    "latency_ms": 0,
                                    "tokens_in": 0,
                                    "tokens_out": 0,
                                    "detail": str(e)[:200],
                                    "auto_judge": "rule",
                                    "needs_human_review": is_human,
                                }
                            )
                    done += 1
                    if progress_cb:
                        progress_cb(done, total)

                ok_count = sum(1 for r in runs if r["status"] == "success")
                if treat_human:
                    majority = False
                    item_status = "needs_review"
                else:
                    majority = ok_count >= math.ceil(repeats / 2)
                    item_status = "success" if majority else "fail"
                reproducible = ok_count == 0 or ok_count == repeats
                fm = next((r["fail_mode"] for r in runs if r["fail_mode"]), None)
                lat = [r["latency_ms"] for r in runs if r["status"] == "success"]
                kinds = {r.get("auto_judge") for r in runs if r.get("auto_judge")}
                auto_kind_item = "weak" if "weak" in kinds else ("human" if "human" in kinds else "rule")
                needs_hr = any(r.get("needs_human_review") for r in runs)
                items.append(
                    {
                        "model": model,
                        "task_id": tid,
                        "type": ttype,
                        "difficulty": difficulty,
                        "status": item_status,
                        "success_count": ok_count,
                        "repeats": repeats,
                        "reproducible": reproducible,
                        "fail_mode": fm,
                        "steps": sum(r.get("steps", 0) for r in runs),
                        "e2e_ms": round(sum(r["e2e_ms"] for r in runs) / repeats),
                        "latency_ms": round(sum(lat) / len(lat)) if lat else 0,
                        "tokens_in": sum(r["tokens_in"] for r in runs),
                        "tokens_out": sum(r["tokens_out"] for r in runs),
                        "human_intervention": 0,
                        "auto_judge": auto_kind_item,
                        "needs_human_review": needs_hr,
                        "answer": (runs[0].get("answer") or runs[0].get("detail") or "")[:500],
                        "runs": runs,
                    }
                )

    fail_modes: dict[str, int] = {}
    perf_map: dict[str, dict[str, Any]] = {}
    for it in items:
        m = it["model"]
        # 仅统计自动判定结果：EVAL_AUTO_ONLY 开启时，needs_review（人工评审）不计入成功率分母
        if settings.EVAL_AUTO_ONLY and it.get("status") == "needs_review":
            continue
        p = perf_map.setdefault(m, {"total": 0, "ok": 0, "lat": [], "tin": 0, "tout": 0, "repro": 0})
        p["total"] += 1
        if it["status"] == "success":
            p["ok"] += 1
            p["lat"].append(it.get("latency_ms") or 0)
            p["tin"] += it.get("tokens_in") or 0
            p["tout"] += it.get("tokens_out") or 0
        if it.get("reproducible"):
            p["repro"] += 1
        if it.get("fail_mode"):
            fail_modes[it["fail_mode"]] = fail_modes.get(it["fail_mode"], 0) + 1

    ranking: list[dict[str, Any]] = []
    for m, p in perf_map.items():
        lo, _, hi = _wilson(p["ok"], p["total"])
        rate = round(p["ok"] / p["total"], 4)
        ranking.append(
            {
                "model": m,
                "success_rate": rate,
                "ci_lower": lo,
                "ci_upper": hi,
                "success_count": p["ok"],
                "total": p["total"],
                "reproducibility": round(p["repro"] / p["total"], 4) if p["total"] else 0.0,
                "judgment": _judge(rate),
            }
        )
    ranking.sort(key=lambda r: -r["success_rate"])

    performance: list[dict[str, Any]] = []
    for m, p in perf_map.items():
        lat = p["lat"]
        avg_lat = round(sum(lat) / len(lat)) if lat else 0
        pr = configs.get(m, {})
        in_price = float(pr.get("input_price") or 0)
        out_price = float(pr.get("output_price") or 0)
        cost = round(p["tin"] / 1e6 * in_price + p["tout"] / 1e6 * out_price, 6)
        performance.append(
            {
                "model": m,
                "success_rate": round(p["ok"] / p["total"], 4),
                "reproducibility": round(p["repro"] / p["total"], 4) if p["total"] else 0.0,
                "avg_latency_ms": avg_lat,
                "tokens_in": p["tin"],
                "tokens_out": p["tout"],
                "total_tokens": p["tin"] + p["tout"],
                "cost": cost,
                "cost_per_success": round(cost / p["ok"], 6) if p["ok"] > 0 else None,
            }
        )

    stratified = _stratify(items)
    best = ranking[0]["success_rate"] if ranking else None
    overall_judgment = _judge(best)
    overall_judgment["best_model"] = ranking[0]["model"] if ranking else None
    needs_hr_tasks = sorted({it["task_id"] for it in items if it.get("needs_human_review")})

    return {
        "mode": "task",
        "items": items,
        "ranking": ranking,
        "fail_modes": fail_modes,
        "performance": performance,
        "stratified": stratified,
        "judgment": overall_judgment,
        "needs_human_review_tasks": needs_hr_tasks,
    }


def _build_summary(result: dict[str, Any]) -> str:
    lines = ["# 评测结果摘要", "", f"- 模式：{result.get('mode')}", ""]
    if result.get("mode") == "task":
        lines.append("## 成功率排名")
        lines.append("| 模型 | 成功率 | 95% CI | 复现率 | 成功/总数 |")
        lines.append("|------|--------|--------|--------|-----------|")
        for r in result.get("ranking", []):
            ci = f"[{r['ci_lower']*100:.1f}%, {r['ci_upper']*100:.1f}%]"
            lines.append(
                f"| {r['model']} | {r['success_rate']*100:.1f}% | {ci} | "
                f"{r['reproducibility']*100:.1f}% | {r['success_count']}/{r['total']} |"
            )
        if result.get("fail_modes"):
            lines.append("")
            lines.append("## 失败模式")
            for k, v in result.get("fail_modes", {}).items():
                lines.append(f"- {k}: {v}")
        weak_tasks = result.get("needs_human_review_tasks") or []
        if weak_tasks:
            lines.append("")
            lines.append("## 需补充人工评审（自动判定置信度低）")
            lines.append("> 本轮所有任务均使用自动判定。以下任务缺少可靠的自动判定条件，或原设计为人工评审，自动结果仅供参考，建议补充人工复核。")
            agg: dict[str, dict[str, set]] = {}
            for it in result.get("items", []):
                if not it.get("needs_human_review"):
                    continue
                e = agg.setdefault(it.get("task_id"), {"models": set(), "kinds": set()})
                e["models"].add(it.get("model"))
                e["kinds"].add(it.get("auto_judge"))
            for tid in weak_tasks:
                e = agg.get(tid, {"models": set(), "kinds": set()})
                reasons = []
                if "weak" in e["kinds"]:
                    reasons.append("无 expected/verify，采用弱自动判定")
                if "rule" in e["kinds"] or "human" in e["kinds"]:
                    reasons.append("原设计为人工评审")
                if not reasons:
                    reasons.append("自动判定置信度低")
                lines.append(f"- {tid}（{len(e['models'])} 个模型）：{'；'.join(reasons)}")
        if result.get("stratified"):
            lines.append("")
            lines.append("## 难度分层")
            for d in ("easy", "medium", "hard"):
                g = result["stratified"].get(d, {})
                if g.get("total"):
                    lines.append(f"- {d}: {g['success']}/{g['total']} = {g['success_rate']*100:.1f}%")
            if result["stratified"].get("weighted") is not None:
                lines.append(f"- 加权成功率: {result['stratified']['weighted']*100:.1f}%")
        if result.get("judgment"):
            j = result["judgment"]
            lines.append("")
            lines.append(f"## 判定结论：{j['conclusion']}（最佳模型 {j.get('best_model')}，成功率 {j['success_rate']*100:.1f}%）")
    else:
        lines.append("## 模型排名")
        lines.append("| 模型 | 平均综合分 |")
        lines.append("|------|-----------|")
        for r in result.get("ranking", []):
            lines.append(f"| {r['model']} | {r['average']} |")
        if result.get("dimensions"):
            lines.append("")
            lines.append("## 分维度平均分")
            for k, v in result.get("dimensions", {}).items():
                lines.append(f"- {k}: {v}")
    lines.append("")
    lines.append("## 性能与成本")
    lines.append("| 模型 | 平均延迟(ms) | tokens_in | tokens_out | 成本 |")
    lines.append("|------|-------------|-----------|------------|------|")
    for p in result.get("performance", []):
        lines.append(
            f"| {p['model']} | {p.get('avg_latency_ms', 0)} | {p.get('tokens_in', 0)} | "
            f"{p.get('tokens_out', 0)} | {p.get('cost', 0)} |"
        )
    return "\n".join(lines) + "\n"


def _get_opencode_version() -> str | None:
    try:
        r = _run_subprocess(["opencode", "--version"], 30)
        return (r.stdout or "").strip() or None
    except Exception:  # noqa: BLE001
        return None


def _get_ollama_version() -> str | None:
    try:
        r = httpx.get(f"{settings.OLLAMA_URL}/api/version", timeout=10)
        if r.status_code == 200:
            return r.json().get("version")
    except Exception:  # noqa: BLE001
        pass
    return None


def _check_data_quality(result: dict[str, Any]) -> list[str]:
    """E-04 数据质量检查：返回告警列表（重复ID/失败未分类/货币等）。"""
    warnings: list[str] = []
    seen: set[str] = set()
    duplicates = 0
    unclassified = 0
    for item in result.get("items", []):
        key = f"{item['model']}|{item.get('task_id') or item.get('qid')}"
        if key in seen:
            duplicates += 1
        seen.add(key)
        if item.get("status") == "fail" and not item.get("fail_mode"):
            unclassified += 1
    if duplicates:
        warnings.append(f"重复 ID={duplicates}")
    if unclassified:
        warnings.append(f"失败未分类={unclassified}")
    return warnings


def export_evidence(
    eval_id: int,
    name: str,
    dataset: dict[str, Any] | None,
    criteria: dict[str, Any] | None,
    result: dict[str, Any],
    models: list[str] | None = None,
    price_map: dict[str, dict[str, float]] | None = None,
    evidence_dir: str | None = None,
) -> str:
    """导出证据链到 evidence_dir/eval_{id}/，返回目录绝对路径。"""
    base = evidence_dir or settings.EVIDENCE_DIR
    ev_dir = os.path.abspath(os.path.join(base, f"eval_{eval_id}"))
    os.makedirs(ev_dir, exist_ok=True)

    runs_path = os.path.join(ev_dir, "runs.jsonl")
    with open(runs_path, "w", encoding="utf-8") as f:
        for item in result.get("items", []):
            if item.get("runs"):
                for i, run in enumerate(item["runs"]):
                    f.write(json.dumps({
                        "evaluation_id": eval_id,
                        "model": item["model"],
                        "task_id": item.get("task_id") or item.get("qid"),
                        "run_index": i,
                        "status": run.get("status"),
                        "fail_mode": run.get("fail_mode"),
                        "difficulty": item.get("difficulty", "medium"),
                        "is_retry": run.get("is_retry", False),
                        "human_edit": run.get("human_edit", False),
                        "human_rerun": run.get("human_rerun", False),
                        "steps": run.get("steps", 0),
                        "e2e_ms": run.get("e2e_ms"),
                        "latency_ms": run.get("latency_ms"),
                        "tokens_in": run.get("tokens_in"),
                        "tokens_out": run.get("tokens_out"),
                        "prompt_tokens_total": run.get("prompt_tokens_total"),
                        "completion_tokens_total": run.get("completion_tokens_total"),
                        "total_tokens": run.get("total_tokens"),
                        "cache_hit_tokens": run.get("cache_hit_tokens"),
                        "cache_miss_tokens": run.get("cache_miss_tokens"),
                        "cache_write_tokens": run.get("cache_write_tokens"),
                        "reasoning_tokens": run.get("reasoning_tokens"),
                        "first_token_ms": run.get("first_token_ms"),
                        "model_ms": run.get("model_ms"),
                        "tool_ms": run.get("tool_ms"),
                        "output_speed": run.get("output_speed"),
                        "cost": run.get("cost", 0),
                        "context": run.get("context"),
                    }, ensure_ascii=False) + "\n")
            else:
                f.write(json.dumps({
                    "evaluation_id": eval_id,
                    "model": item["model"],
                    "task_id": item.get("task_id") or item.get("qid"),
                    "dimension": item.get("dimension"),
                    "status": "success" if item.get("total") is not None else "fail",
                    "rule": item.get("rule"),
                    "judge": item.get("judge"),
                    "total": item.get("total"),
                    "latency_ms": item.get("latency_ms"),
                    "tokens_in": item.get("tokens_in"),
                    "tokens_out": item.get("tokens_out"),
                }, ensure_ascii=False) + "\n")

    events_dir = os.path.join(ev_dir, "events")
    os.makedirs(events_dir, exist_ok=True)
    for item in result.get("items", []):
        for i, run in enumerate(item.get("runs", [])):
            output = run.get("output") or run.get("detail") or ""
            if output.strip():
                tid = (item.get("task_id") or item.get("qid") or "item").replace(":", "_")
                safe_model = item["model"].replace(":", "_").replace("/", "_")
                ev_file = os.path.join(events_dir, f"{safe_model}_{tid}_run{i}.jsonl")
                with open(ev_file, "w", encoding="utf-8") as f:
                    f.write(output)

    manifest = {
        "evaluation_id": eval_id,
        "name": name,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset": dataset,
        "criteria": criteria,
        "baseline": {
            "opencode_version": _get_opencode_version(),
            "ollama_version": _get_ollama_version(),
            "litellm_base_url": settings.LITELLM_BASE_URL,
            "ollama_url": settings.OLLAMA_URL,
            "models": models or [],
            "price_table": price_map or {},
        },
        "data_quality": _check_data_quality(result),
        "result_summary": {
            "mode": result.get("mode"),
            "ranking": result.get("ranking"),
            "fail_modes": result.get("fail_modes"),
            "dimensions": result.get("dimensions"),
            "performance": result.get("performance"),
            "stratified": result.get("stratified"),
            "judgment": result.get("judgment"),
        },
    }
    with open(os.path.join(ev_dir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    with open(os.path.join(ev_dir, "summary.md"), "w", encoding="utf-8") as f:
        f.write(_build_summary(result))

    return ev_dir
