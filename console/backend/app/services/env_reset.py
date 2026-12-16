# -*- coding: utf-8 -*-
"""测试前环境重置：恢复 _gencoderepo 基线、清理残留产物、卸载本地 Ollama 模型。"""
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone

import httpx

from app.core.config import settings
from app.models import Evaluation, OperationLog

RESET_DIRS = ["_gencoderepo/code", "_gencoderepo/harness", "_gencoderepo/tool"]


def _repo_root() -> str:
    return os.path.abspath(os.path.join(settings.DATA_ROOT, ".."))


def _evidence_dir() -> str:
    path = settings.EVIDENCE_DIR
    if not os.path.isabs(path):
        path = os.path.abspath(path)
    os.makedirs(path, exist_ok=True)
    return path


def _unload_ollama_models() -> list[str]:
    unloaded: list[str] = []
    try:
        resp = httpx.get(f"{settings.OLLAMA_URL}/api/ps", timeout=10)
        resp.raise_for_status()
        models = resp.json().get("models") or []
        for item in models:
            name = item.get("name") or item.get("model")
            if not name:
                continue
            try:
                httpx.post(
                    f"{settings.OLLAMA_URL}/api/generate",
                    json={"model": name, "keep_alive": 0},
                    timeout=30,
                )
                unloaded.append(name)
            except Exception:  # noqa: BLE001
                pass
    except Exception:  # noqa: BLE001
        pass
    return unloaded


def reset_case_workspace() -> bool:
    """各テストケース実行前に作業領域をベースラインへ戻し、残留ファイルを削除する。
    DB・証跡・Ollama モデルには触れない軽量リセット。
    """
    try:
        repo_root = _repo_root()
        existing_dirs = []
        for rel in RESET_DIRS:
            full = os.path.abspath(os.path.join(repo_root, rel))
            if os.path.isdir(full) and full.startswith(os.path.abspath(repo_root) + os.sep):
                existing_dirs.append(rel)
        if not existing_dirs:
            return False
        subprocess.run(
            ["git", "checkout", "--", *existing_dirs],
            cwd=repo_root, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        subprocess.run(
            ["git", "clean", "-fd", "--", *existing_dirs],
            cwd=repo_root, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60,
        )
        for rel in existing_dirs:
            base_dir = os.path.join(repo_root, rel)
            for root, dirs, _files in os.walk(base_dir):
                if ".omo" in dirs:
                    shutil.rmtree(os.path.join(root, ".omo"), ignore_errors=True)
                    dirs.remove(".omo")
        return True
    except Exception:  # noqa: BLE001
        return False


def reset_test_environment(db, user_id: int | None = None) -> dict:
    running = (
        db.query(Evaluation)
        .filter(Evaluation.status.in_(("running", "queued")))
        .order_by(Evaluation.id)
        .all()
    )
    if running:
        ids = [e.id for e in running]
        raise ValueError(f"実行中の評価があるためリセットできません: ids={ids}")

    repo_root = _repo_root()
    if not os.path.isdir(repo_root):
        raise RuntimeError(f"リポジトリが見つかりません: {repo_root}")

    existing_dirs = []
    for rel in RESET_DIRS:
        full = os.path.abspath(os.path.join(repo_root, rel))
        root_abs = os.path.abspath(repo_root)
        if not full.startswith(root_abs + os.sep):
            raise RuntimeError(f"不正なパス: {rel}")
        if os.path.isdir(full):
            existing_dirs.append(rel)
    if not existing_dirs:
        raise RuntimeError("リセット対象ディレクトリが見つかりません")

    checkout = subprocess.run(
        ["git", "checkout", "--", *existing_dirs],
        cwd=repo_root, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if checkout.returncode != 0:
        raise RuntimeError(f"git checkout 失敗: {(checkout.stderr or checkout.stdout).strip()[:500]}")

    clean = subprocess.run(
        ["git", "clean", "-fd", "--", *existing_dirs],
        cwd=repo_root, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if clean.returncode != 0:
        raise RuntimeError(f"git clean 失敗: {(clean.stderr or clean.stdout).strip()[:500]}")
    removed_files: list[str] = []
    for line in (clean.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("Removing "):
            removed_files.append(line[len("Removing "):])

    # 念のため残存 .omo ディレクトリを削除
    for rel in existing_dirs:
        base_dir = os.path.join(repo_root, rel)
        for root, dirs, _files in os.walk(base_dir):
            if ".omo" in dirs:
                target = os.path.join(root, ".omo")
                shutil.rmtree(target, ignore_errors=True)
                dirs.remove(".omo")

    unloaded = _unload_ollama_models()
    status_proc = subprocess.run(
        ["git", "status", "--porcelain", "--", *existing_dirs],
        cwd=repo_root, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    remaining = [x for x in (status_proc.stdout or "").splitlines() if x.strip()]

    record = {
        "ok": True,
        "reset_at": datetime.now(timezone.utc).isoformat(),
        "repo_root": repo_root,
        "reset_dirs": existing_dirs,
        "removed_files": removed_files,
        "unloaded_models": unloaded,
        "remaining_changes": remaining,
        "executed_via": "web_console",
    }
    log_path = os.path.join(_evidence_dir(), "env_reset_log.jsonl")
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    try:
        db.add(OperationLog(
            user_id=user_id,
            action="reset",
            resource="environment",
            resource_id="baseline",
            detail=json.dumps({
                "removed_files": len(removed_files),
                "unloaded_models": unloaded,
                "remaining_changes": len(remaining),
            }, ensure_ascii=False),
        ))
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()

    return record
