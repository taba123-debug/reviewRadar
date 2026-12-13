"""Tiny JSON-file cache. Same request twice = 0 Olostep credits, 0 Gemini calls."""
import hashlib
import json
from typing import Any

from . import config


def _path(namespace: str, key: Any):
    raw = json.dumps(key, sort_keys=True, ensure_ascii=False)
    digest = hashlib.sha256(raw.encode()).hexdigest()[:24]
    return config.CACHE_DIR / f"{namespace}-{digest}.json"


def get(namespace: str, key: Any) -> Any | None:
    if not config.RR_CACHE:
        return None
    p = _path(namespace, key)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
    return None


def put(namespace: str, key: Any, value: Any) -> None:
    if not config.RR_CACHE:
        return
    try:
        config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        _path(namespace, key).write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass  # cache is optional (e.g. read-only disk)
