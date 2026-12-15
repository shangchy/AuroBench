# -*- coding: utf-8 -*-
"""Context insights: aggregate token usage, cache hits and duration statistics per evaluation."""
import json
import math
import os
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.services.eval_runner import _parse_command_events, _parse_dsh_events


def _num(v):
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _int(v) -> int:
    n = _num(v)
    return int(n) if n is not None else 0


def _maybe_int(v):
    if v is None:
        return None
    n = _num(v)
    return int(n) if n is not None else None


def _avg(vals: list[float | None]) -> float | None:
    vals = [v for v in vals if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if not vals:
        return None
    return round(sum(vals) / len(vals), 1)


def _p95(vals: list[float]) -> float | None:
    vals = sorted(v for v in vals if v is not None)
    if not vals:
        return None
    idx = int((len(vals) - 1) * 0.95)
    return round(vals[idx], 1)


def _parse_event_text(text: str) -> dict[str, Any] | None:
    if not text or not text.strip():
        return None
    has_json_event = False
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("{"):
            continue
        try:
            obj = json.loads(s)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and (obj.get("type") or isinstance(obj.get("part"), dict)):
            has_json_event = True
            break
    if not has_json_event:
        return None
    try:
        if '"type": "status"' in text or '"type":"status"' in text or '"phase": "step_end"' in text:
            return _parse_dsh_events(text)
        return _parse_command_events(text)
    except Exception:  # noqa: BLE001
        return None


def _parse_event_file(ev_dir: str | None, model: str, task_id: str, run_index: int) -> dict[str, Any] | None:
    if not ev_dir:
        return None
    safe_model = str(model).replace(":", "_").replace("/", "_")
    safe_tid = str(task_id or "item").replace(":", "_")
    path = os.path.join(ev_dir, "events", f"{safe_model}_{safe_tid}_run{run_index}.jsonl")
    if not os.path.isfile(path):
        return None
    try:
        if os.path.getsize(path) == 0:
            return None
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return _parse_event_text(f.read())
    except Exception:  # noqa: BLE001
        return None


def _row_from_item(item: dict[str, Any], run: dict[str, Any], parsed: dict[str, Any] | None) -> dict[str, Any]:
    tokens_in = _int(run.get("tokens_in"))
    tokens_out = _int(run.get("tokens_out"))
    prompt = _maybe_int(run.get("prompt_tokens_total"))
    completion = _maybe_int(run.get("completion_tokens_total"))
    total = _maybe_int(run.get("total_tokens"))
    cache_hit = _maybe_int(run.get("cache_hit_tokens"))
    cache_miss = _maybe_int(run.get("cache_miss_tokens"))
    cache_write = _maybe_int(run.get("cache_write_tokens"))
    reasoning = _maybe_int(run.get("reasoning_tokens")) or 0

    if parsed:
        if parsed.get("prompt_tokens_total") is not None:
            prompt = _maybe_int(parsed.get("prompt_tokens_total"))
        if parsed.get("completion_tokens_total") is not None:
            completion = _maybe_int(parsed.get("completion_tokens_total"))
        if parsed.get("total_tokens") is not None:
            total = _maybe_int(parsed.get("total_tokens"))
        if parsed.get("cache_hit_tokens") is not None:
            cache_hit = _maybe_int(parsed.get("cache_hit_tokens"))
            cache_miss = _maybe_int(parsed.get("cache_miss_tokens"))
            cache_write = _maybe_int(parsed.get("cache_write_tokens"))
        if parsed.get("reasoning_tokens") is not None:
            reasoning = _int(parsed.get("reasoning_tokens"))

    if prompt is None:
        prompt = tokens_in
    if completion is None:
        completion = tokens_out
    if total is None:
        total = prompt + completion
    if cache_hit is not None and cache_miss is None:
        cache_miss = max(prompt - cache_hit, 0)
    if cache_hit is not None and cache_write is None:
        cache_write = 0

    total_ms = _num(run.get("e2e_ms"))
    if total_ms is None:
        total_ms = _num(item.get("e2e_ms"))
    if (total_ms is None or total_ms == 0) and isinstance(run.get("context"), dict):
        levels = run["context"].get("concurrency") or []
        req_total = sum(_int(x.get("requests")) for x in levels if isinstance(x, dict))
        if req_total > 0:
            total_ms = sum(
                (_num(x.get("avg_ms")) or 0) * _int(x.get("requests"))
                for x in levels if isinstance(x, dict)
            ) / req_total
    latency = _num(run.get("latency_ms"))
    if (latency is None or latency == 0) and total_ms and item.get("type") == "concurrency":
        latency = total_ms
    model_ms = _num(run.get("model_ms"))
    tool_ms = _num(run.get("tool_ms"))
    if parsed and parsed.get("tool_ms") is not None:
        tool_ms = _num(parsed.get("tool_ms"))
    if model_ms is None:
        if latency is not None and latency > 0:
            model_ms = latency
        elif total_ms is not None and tool_ms is not None:
            model_ms = max(total_ms - tool_ms, 0)
    if tool_ms is None and latency is not None and latency > 0 and not parsed:
        tool_ms = 0
    first_token = _num(run.get("first_token_ms"))
    output_speed = _num(run.get("output_speed"))
    if output_speed is None and model_ms and model_ms > 0 and completion:
        output_speed = round(completion / (model_ms / 1000.0), 2)

    return {
        "model": item.get("model"),
        "task_id": item.get("task_id") or item.get("qid"),
        "type": item.get("type") or item.get("dimension"),
        "difficulty": item.get("difficulty"),
        "status": item.get("status"),
        "fail_mode": item.get("fail_mode"),
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "reasoning_tokens": reasoning,
        "cache_hit_tokens": cache_hit,
        "cache_miss_tokens": cache_miss,
        "cache_write_tokens": cache_write,
        "total_tokens": total,
        "cache_available": cache_hit is not None,
        "cache_hit_rate": (
            round(cache_hit / (cache_hit + (cache_miss or 0)), 4)
            if cache_hit is not None and (cache_hit + (cache_miss or 0)) > 0
            else None
        ),
        "total_ms": round(total_ms, 1) if total_ms is not None else None,
        "model_ms": round(model_ms, 1) if model_ms is not None else None,
        "tool_ms": round(tool_ms, 1) if tool_ms is not None else None,
        "first_token_ms": round(first_token, 1) if first_token is not None else None,
        "output_speed": round(output_speed, 2) if output_speed is not None else None,
    }


def _merge_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    first = rows[0]
    total_prompt = sum(r["prompt_tokens"] or 0 for r in rows)
    total_completion = sum(r["completion_tokens"] or 0 for r in rows)
    total_reasoning = sum(r["reasoning_tokens"] or 0 for r in rows)
    total_tokens = sum(r["total_tokens"] or 0 for r in rows)
    cache_rows = [r for r in rows if r.get("cache_available")]
    cache_hit = sum(r["cache_hit_tokens"] or 0 for r in cache_rows) if cache_rows else None
    cache_miss = sum(r["cache_miss_tokens"] or 0 for r in cache_rows) if cache_rows else None
    cache_write = sum(r["cache_write_tokens"] or 0 for r in cache_rows) if cache_rows else None
    cache_denom = (cache_hit or 0) + (cache_miss or 0)
    return {
        "model": first["model"],
        "task_id": first["task_id"],
        "type": first["type"],
        "difficulty": first["difficulty"],
        "status": first["status"],
        "fail_mode": first["fail_mode"],
        "runs": len(rows),
        "prompt_tokens": total_prompt,
        "completion_tokens": total_completion,
        "reasoning_tokens": total_reasoning,
        "cache_hit_tokens": cache_hit,
        "cache_miss_tokens": cache_miss,
        "cache_write_tokens": cache_write,
        "total_tokens": total_tokens,
        "cache_available": bool(cache_rows),
        "cache_coverage": round(len(cache_rows) / len(rows), 2) if rows else 0,
        "cache_hit_rate": round(cache_hit / cache_denom, 4) if cache_rows and cache_denom > 0 else None,
        "total_ms": _avg([r["total_ms"] for r in rows]),
        "model_ms": _avg([r["model_ms"] for r in rows]),
        "tool_ms": _avg([r["tool_ms"] for r in rows]),
        "first_token_ms": _avg([r["first_token_ms"] for r in rows]),
        "output_speed": _avg([r["output_speed"] for r in rows]),
    }


def _aggregate_by_model(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    models = []
    for m in sorted({str(r["model"]) for r in rows}):
        mrows = [r for r in rows if str(r["model"]) == m]
        cache_rows = [r for r in mrows if r.get("cache_available")]
        hit = sum(r["cache_hit_tokens"] or 0 for r in cache_rows) if cache_rows else None
        miss = sum(r["cache_miss_tokens"] or 0 for r in cache_rows) if cache_rows else None
        denom = (hit or 0) + (miss or 0)
        models.append({
            "model": m,
            "tasks": len(mrows),
            "success": sum(1 for r in mrows if r.get("status") == "success"),
            "prompt_tokens": sum(r["prompt_tokens"] or 0 for r in mrows),
            "completion_tokens": sum(r["completion_tokens"] or 0 for r in mrows),
            "reasoning_tokens": sum(r["reasoning_tokens"] or 0 for r in mrows),
            "cache_hit_tokens": hit,
            "cache_miss_tokens": miss,
            "cache_write_tokens": sum(r["cache_write_tokens"] or 0 for r in cache_rows) if cache_rows else None,
            "total_tokens": sum(r["total_tokens"] or 0 for r in mrows),
            "cache_available_tasks": len(cache_rows),
            "cache_coverage": round(len(cache_rows) / len(mrows), 2) if mrows else 0,
            "cache_hit_rate": round(hit / denom, 4) if cache_rows and denom > 0 else None,
            "avg_total_ms": _avg([r["total_ms"] for r in mrows]),
            "avg_model_ms": _avg([r["model_ms"] for r in mrows]),
            "avg_tool_ms": _avg([r["tool_ms"] for r in mrows]),
            "avg_first_token_ms": _avg([r["first_token_ms"] for r in mrows]),
            "avg_output_speed": _avg([r["output_speed"] for r in mrows]),
            "p95_total_ms": _p95([r["total_ms"] for r in mrows if r["total_ms"] is not None]),
        })
    return models


def _summary(rows: list[dict[str, Any]], by_model: list[dict[str, Any]]) -> dict[str, Any]:
    cache_rows = [r for r in rows if r.get("cache_available")]
    hit = sum(r["cache_hit_tokens"] or 0 for r in cache_rows) if cache_rows else None
    miss = sum(r["cache_miss_tokens"] or 0 for r in cache_rows) if cache_rows else None
    denom = (hit or 0) + (miss or 0)
    return {
        "models": len(by_model),
        "tasks": len(rows),
        "success_tasks": sum(1 for r in rows if r.get("status") == "success"),
        "prompt_tokens": sum(r["prompt_tokens"] or 0 for r in rows),
        "completion_tokens": sum(r["completion_tokens"] or 0 for r in rows),
        "reasoning_tokens": sum(r["reasoning_tokens"] or 0 for r in rows),
        "cache_hit_tokens": hit,
        "cache_miss_tokens": miss,
        "cache_write_tokens": sum(r["cache_write_tokens"] or 0 for r in cache_rows) if cache_rows else None,
        "total_tokens": sum(r["total_tokens"] or 0 for r in rows),
        "cache_tasks_with_data": len(cache_rows),
        "cache_coverage": round(len(cache_rows) / len(rows), 2) if rows else 0,
        "cache_hit_rate": round(hit / denom, 4) if cache_rows and denom > 0 else None,
        "avg_total_ms": _avg([r["total_ms"] for r in rows]),
        "avg_model_ms": _avg([r["model_ms"] for r in rows]),
        "avg_tool_ms": _avg([r["tool_ms"] for r in rows]),
        "avg_first_token_ms": _avg([r["first_token_ms"] for r in rows]),
        "avg_output_speed": _avg([r["output_speed"] for r in rows]),
        "p95_total_ms": _p95([r["total_ms"] for r in rows if r["total_ms"] is not None]),
    }


def build_context_insights(ev) -> dict[str, Any]:
    result = ev.result or {}
    items = result.get("items", []) or []
    ev_dir = result.get("evidence_dir") or os.path.join(os.path.abspath(settings.EVIDENCE_DIR), f"eval_{ev.id}")
    if not os.path.isdir(ev_dir):
        ev_dir = None

    rows: list[dict[str, Any]] = []
    for item in items:
        runs = item.get("runs") or []
        if not runs:
            runs = [item]
        run_rows = []
        for idx, run in enumerate(runs):
            parsed = _parse_event_file(ev_dir, item.get("model"), item.get("task_id") or item.get("qid"), idx)
            run_rows.append(_row_from_item(item, run, parsed))
        rows.append(_merge_rows(run_rows))

    rows.sort(key=lambda r: (str(r.get("model")), str(r.get("task_id"))))
    by_model = _aggregate_by_model(rows)
    summary = _summary(rows, by_model)
    return {
        "evaluation": {
            "id": ev.id,
            "name": ev.name,
            "dataset_id": ev.dataset_id,
            "models": ev.models or [],
            "judge_model": ev.judge_model,
            "repeats": ev.repeats,
            "status": ev.status,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "by_model": by_model,
        "rows": rows,
        "notes": [
            "キャッシュ命中は provider / Ollama の usage が返す場合のみ集計します（DSH/OpenCode はイベントログから集計）。",
            "キャッシュ未返却のタスクは「—」と表示し、数値を推測しません。",
            "TTFT（初回トークン遅延）はストリーミング計測が必要なため、未計測の場合は「—」です。",
        ],
    }
