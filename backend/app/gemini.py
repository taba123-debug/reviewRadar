"""Gemini helper: one function that returns validated JSON (free tier friendly)."""
import asyncio
import logging
import re
from typing import TypeVar

from google import genai
from pydantic import BaseModel

from . import cache, config

log = logging.getLogger("reviewradar.gemini")
T = TypeVar("T", bound=BaseModel)
_client: genai.Client | None = None


class GeminiError(Exception):
    pass


class GeminiBusy(GeminiError):
    """Free-tier rate limit (429)."""


def _get_client() -> genai.Client:
    global _client
    if not config.GEMINI_API_KEY:
        raise GeminiError("GEMINI_API_KEY is missing in backend/.env")
    if _client is None:
        _client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _client


def _retry_seconds(err: Exception) -> float:
    m = re.search(r"retry(?:Delay)?['\": ]+(\d+(?:\.\d+)?)s", str(err), re.I)
    return min(float(m.group(1)) + 1, 40) if m else 20


async def ask_json(prompt: str, schema: type[T], model: str, on_retry=None) -> T:
    """Send one prompt, get back an instance of `schema` (pydantic). Retries once on 429."""
    key = {"m": model, "p": prompt, "s": schema.__name__}
    if (hit := cache.get("gemini", key)) is not None:
        return schema.model_validate(hit)

    client = _get_client()
    for attempt in range(2):
        try:
            resp = await client.aio.models.generate_content(
                model=model,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_json_schema": schema.model_json_schema(),
                },
            )
            text = resp.text or ""
            if not text.strip():
                reason = resp.candidates[0].finish_reason if resp.candidates else "unknown"
                raise GeminiError(f"Gemini returned no text (finish_reason={reason})")
            result = schema.model_validate_json(text)
            cache.put("gemini", key, result.model_dump())
            return result
        except GeminiError:
            raise
        except Exception as e:  # SDK raises different classes per version; inspect the message
            msg = str(e)
            busy = "429" in msg or "RESOURCE_EXHAUSTED" in msg
            if busy and attempt == 0:
                wait = _retry_seconds(e)
                log.warning("Gemini busy, retrying in %.0fs", wait)
                if on_retry:
                    await on_retry(wait)
                await asyncio.sleep(wait)
                continue
            if busy:
                raise GeminiBusy("Gemini free tier is busy (rate limit). Try again in a minute.") from e
            raise GeminiError(f"Gemini call failed: {msg[:300]}") from e
    raise GeminiError("Gemini call failed")
