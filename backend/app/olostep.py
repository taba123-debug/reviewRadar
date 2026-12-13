"""Olostep helpers: live web search, page scraping, and researched answers.

Docs: https://docs.olostep.com  ·  Base URL: https://api.olostep.com/v1
"""
import asyncio
import json
import logging
from typing import Any

import httpx

from . import cache, config

log = logging.getLogger("reviewradar.olostep")
BASE = "https://api.olostep.com/v1"


class OlostepError(Exception):
    pass


async def _post(path: str, body: dict[str, Any], timeout: float = 45) -> dict[str, Any]:
    if not config.OLOSTEP_API_KEY:
        raise OlostepError("OLOSTEP_API_KEY is missing in backend/.env")
    headers = {"Authorization": f"Bearer {config.OLOSTEP_API_KEY}", "Content-Type": "application/json"}
    last_error = ""
    for attempt in range(2):  # one retry for flaky errors
        try:
            async with httpx.AsyncClient(timeout=timeout) as http:
                r = await http.post(f"{BASE}{path}", headers=headers, json=body)
        except httpx.HTTPError as e:
            last_error = f"network error: {e}"
        else:
            if r.status_code == 200:
                data = r.json()
                log.info("olostep %s ok, credits=%s", path, data.get("credits_consumed"))
                return data
            last_error = f"HTTP {r.status_code}: {r.text[:300]}"
            if r.status_code in (400, 401, 402, 403, 404):
                break  # retrying won't help
        if attempt == 0:
            await asyncio.sleep(2)
    raise OlostepError(f"Olostep {path} failed ({last_error})")


async def search(query: str, limit: int = config.SEARCH_LIMIT) -> list[dict[str, str]]:
    """Search the live web. Returns [{url, title, description}]."""
    key = {"q": query, "limit": limit}
    if (hit := cache.get("search", key)) is not None:
        return hit
    data = await _post("/searches", {"query": query, "limit": limit})
    links = [
        {"url": l.get("url", ""), "title": l.get("title") or "", "description": l.get("description") or ""}
        for l in (data.get("result") or {}).get("links", [])
        if l.get("url")
    ]
    cache.put("search", key, links)
    return links


async def scrape(url: str) -> dict[str, str]:
    """Read one page as markdown (truncated). Returns {url, title, content}."""
    key = {"url": url}
    if (hit := cache.get("scrape", key)) is not None:
        return hit
    data = await _post("/scrapes", {"url_to_scrape": url, "formats": ["markdown"]}, timeout=60)
    result = data.get("result") or {}
    content = (result.get("markdown_content") or "")[: config.MAX_PAGE_CHARS]
    page = {"url": url, "title": (result.get("page_metadata") or {}).get("title") or "", "content": content}
    if content.strip():
        cache.put("scrape", key, page)
    return page


async def answers(task: str, json_format: dict[str, Any] | None = None) -> dict[str, Any]:
    """Researched answer with sources. Returns {data, sources}."""
    key = {"task": task, "fmt": json_format}
    if (hit := cache.get("answers", key)) is not None:
        return hit
    body: dict[str, Any] = {"task": task}
    if json_format:
        body["json_format"] = json_format
    data = await _post("/answers", body, timeout=90)
    result = data.get("result") or {}
    raw = result.get("json_content")
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
    except json.JSONDecodeError:
        parsed = {"text": raw}
    out = {"data": parsed, "sources": result.get("sources") or []}
    cache.put("answers", key, out)
    return out
