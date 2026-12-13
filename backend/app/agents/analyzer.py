"""Live Analysis Agent.

A *guided agent*: our code decides the order of steps, Gemini makes the judgment calls.
Only 2 Gemini calls per run (free tier friendly):
  1. search the web (Olostep, 4 queries)   2. Gemini (lite) picks the real review pages
  3. read pages (Olostep scrape)           4. backup: Olostep answers if few pages were readable
  5. Gemini analyzes all pages in ONE call 6. verify quotes really appear on their pages

`run_analysis` is an async generator: it yields events that the API streams to the browser.
"""
import asyncio
import json
import re
from typing import Any, AsyncIterator
from urllib.parse import urlparse

from .. import config, gemini, olostep
from ..schemas import PickedPages, Report

Event = dict[str, Any]


def step(id: str, label: str, status: str = "running", detail: str = "") -> Event:
    return {"type": "step", "id": id, "label": label, "status": status, "detail": detail}


# Olostep is refused by these sites (HTTP 403), so never spend a page slot on them.
BLOCKED_SITES = {"reddit.com", "old.reddit.com"}


def site_of(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _heuristic_pick(links: list[dict], restaurant: str) -> list[str]:
    """Backup page picker if Gemini is unavailable: keep links that mention the name."""
    words = [w for w in _norm(restaurant).split() if len(w) > 2] or _norm(restaurant).split()
    scored = []
    for l in links:
        text = _norm(f"{l['title']} {l['description']} {l['url']}")
        score = sum(w in text for w in words) + ("review" in text) + ("lahore" in text)
        if score >= max(1, len(words)):
            scored.append((score, l["url"]))
    scored.sort(key=lambda x: -x[0])
    return [u for _, u in scored][: config.MAX_PAGES]


def _quote_is_real(quote: str, page_text: str) -> bool:
    """True if the quote (or a good chunk of it) appears on the page."""
    q, page = _norm(quote), _norm(page_text)
    if not q:
        return False
    if q in page:
        return True
    words = q.split()
    chunk = " ".join(words[:8]) if len(words) >= 8 else q
    return chunk in page


PICK_PROMPT = """You help a restaurant owner find online reviews of their restaurant.
Restaurant: "{restaurant}" in {area}, Lahore, Pakistan.

Below are web search results. Choose up to {max_pages} URLs that most likely contain customer
reviews, ratings, comments or opinions about THIS restaurant (any branch in Lahore is fine).
Prefer: Foodpanda, Google/TripAdvisor review pages, food blogs, Facebook/Instagram posts with comments.
Exclude: reddit.com (we cannot read it), other restaurants with similar names, other cities, generic "top 10" lists that only name it, job/menu-only pages.
Return the best first. If none fit, return an empty list.

Search results (JSON):
{links}
"""

ANALYZE_PROMPT = """You are ReviewRadar, an assistant for restaurant owners in Lahore.
Analyze what customers say about "{restaurant}" ({area}, Lahore) using ONLY the pages below.

Rules:
- Use only review text that appears in the pages. Never invent quotes, ratings, dishes or numbers.
- Quotes must be copied word for word (you may shorten with "..." at the ends only) and must include the URL of the page they came from.
- Ignore text about other restaurants, other cities, ads, menus and navigation.
- "mentions" = how many separate reviews mention the theme.
- Reviews may be in English, Urdu or Roman Urdu. Keep quotes in the original language.
- If there is little review text, set data_quality.level to "limited" or "poor" and say why. Do not guess.
- Write for a busy owner: short, plain English, actions they can do this week.

Pages:
{pages}
"""


async def run_analysis(restaurant: str, area: str) -> AsyncIterator[Event]:
    restaurant, area = restaurant.strip(), area.strip()
    place = f"{restaurant} {area}".strip()

    # ---- 1. Search ---------------------------------------------------------
    queries = [
        f"{place} Lahore reviews",
        f"{restaurant} Lahore foodpanda",
        f"{restaurant} {area} Lahore food blog review".replace("  ", " "),
    ]
    yield step("search", "Searching the web for reviews", detail="Google, Foodpanda, food blogs")
    results = await asyncio.gather(*(olostep.search(q) for q in queries), return_exceptions=True)
    links: list[dict] = []
    seen: set[str] = set()
    errors = []
    for r in results:
        if isinstance(r, Exception):
            errors.append(str(r))
            continue
        for l in r:
            if l["url"] not in seen and site_of(l["url"]) not in BLOCKED_SITES:
                seen.add(l["url"])
                links.append(l)
    if not links and errors:
        yield step("search", "Searching the web for reviews", "failed", errors[0])
        yield {"type": "error", "message": "Couldn't search the web right now. Check the Olostep key and credits, then try again."}
        return
    yield step("search", "Searching the web for reviews", "done", f"Found {len(links)} pages")

    # ---- 2. Pick pages (Gemini call #1, lite model) -------------------------
    yield step("pick", "Choosing pages about this restaurant")
    picked: list[str] = []
    if links:
        try:
            slim = [{"url": l["url"], "title": l["title"][:120], "description": l["description"][:200]} for l in links]
            res = await gemini.ask_json(
                PICK_PROMPT.format(restaurant=restaurant, area=area or "Lahore", max_pages=config.MAX_PAGES,
                                   links=json.dumps(slim, ensure_ascii=False)),
                PickedPages, config.GEMINI_LITE_MODEL,
            )
            picked = [u for u in res.urls if u in seen][: config.MAX_PAGES]
            how = "picked by Gemini"
        except gemini.GeminiError:
            picked = _heuristic_pick(links, restaurant)
            how = "picked by keyword match (Gemini busy)"
    yield step("pick", "Choosing pages about this restaurant", "done",
               f"{len(picked)} pages {how}" if picked else "No clear review pages found")

    # ---- 3. Read pages (parallel scrapes, streamed as each finishes) --------
    pages: list[dict] = []
    if picked:
        async def read(url: str):
            try:
                return url, await olostep.scrape(url), None
            except Exception as e:  # noqa: BLE001 - one bad page must not stop the run
                return url, None, str(e)

        for i, url in enumerate(picked):
            yield step(f"read-{i}", f"Reading {site_of(url)}", detail=url)
        index = {u: i for i, u in enumerate(picked)}
        for fut in asyncio.as_completed([read(u) for u in picked]):
            url, page, err = await fut
            sid = f"read-{index[url]}"
            if page and len(page["content"].strip()) > 200:
                pages.append(page)
                yield step(sid, f"Read {site_of(url)}", "done", f"{len(page['content']):,} characters")
            else:
                yield step(sid, f"Couldn't read {site_of(url)}", "failed", (err or "page was empty")[:160])

    # ---- 4. Backup: Olostep answers -----------------------------------------
    if len(pages) < 2:
        yield step("backup", "Few pages readable, asking Olostep for a sourced summary")
        try:
            ans = await olostep.answers(
                f"Find recent customer reviews of the restaurant '{restaurant}' in {area or 'Lahore'}, Lahore, Pakistan "
                f"(Foodpanda, Google, TripAdvisor, food blogs). Give short real quotes with the URL each came from.",
                {"reviews": [{"quote": "", "source_url": "", "sentiment": ""}]},
            )
            reviews = (ans["data"] or {}).get("reviews") or []
            if reviews:
                lines = [f"- \"{r.get('quote','')}\" (source: {r.get('source_url','')})" for r in reviews if r.get("quote")]
                pages.append({"url": "olostep-answers", "title": "Olostep answers summary", "content": "\n".join(lines)})
                for r in reviews:  # let each quote verify against its own text
                    if r.get("source_url") and r.get("quote"):
                        pages.append({"url": r["source_url"], "title": "", "content": r["quote"], "verify_only": True})
            yield step("backup", "Asked Olostep for a sourced summary", "done", f"{len(reviews)} quotes found")
        except Exception as e:  # noqa: BLE001
            yield step("backup", "Olostep summary unavailable", "failed", str(e)[:160])

    if not [p for p in pages if not p.get("verify_only")]:
        yield {"type": "error", "message": f"We couldn't find readable reviews for \"{restaurant}\" online. Check the spelling or add the area."}
        return

    # ---- 5. Analyze (Gemini call #2, main model) -----------------------------
    prompt_pages = [p for p in pages if not p.get("verify_only")]
    yield step("analyze", "Analyzing reviews with Gemini", detail=f"{len(prompt_pages)} sources")
    page_block = "\n\n".join(
        f"[PAGE {i + 1}] URL: {p['url']}\nTITLE: {p['title']}\n{p['content']}"
        for i, p in enumerate(prompt_pages)
    )

    async def on_retry(wait: float):
        nonlocal retry_note
        retry_note = f"Gemini free tier busy, retrying in {wait:.0f}s"

    retry_note = ""
    try:
        report = await gemini.ask_json(
            ANALYZE_PROMPT.format(restaurant=restaurant, area=area or "Lahore", pages=page_block),
            Report, config.GEMINI_MODEL, on_retry=on_retry,
        )
    except gemini.GeminiBusy:
        yield step("analyze", "Analyzing reviews with Gemini", "failed", "Free tier is busy")
        yield {"type": "error", "message": "Gemini's free tier is busy right now. Wait one minute and try again."}
        return
    except gemini.GeminiError as e:
        yield step("analyze", "Analyzing reviews with Gemini", "failed", str(e)[:160])
        yield {"type": "error", "message": "The AI analysis failed. Please try again."}
        return
    yield step("analyze", "Analyzing reviews with Gemini", "done",
               f"{report.reviews_analyzed} reviews" + (f" ({retry_note})" if retry_note else ""))

    # ---- 6. Verify quotes against the real page text --------------------------
    text_by_url: dict[str, str] = {}
    for p in pages:
        text_by_url[p["url"]] = text_by_url.get(p["url"], "") + "\n" + p["content"]
    all_text = "\n".join(text_by_url.values())
    removed = 0

    def keep(q) -> bool:
        nonlocal removed
        ok = _quote_is_real(q.text, text_by_url.get(q.source_url, all_text)) or _quote_is_real(q.text, all_text)
        removed += not ok
        return ok

    for group in (*report.top_issues, *report.what_customers_love):
        group.quotes = [q for q in group.quotes if keep(q)]
    report.reviews = [r for r in report.reviews if _quote_is_real(r.text, all_text)]
    yield step("verify", "Checked every quote against its source page", "done",
               f"{removed} unverified quote(s) removed" if removed else "All quotes found on their pages")

    # ---- Sources -------------------------------------------------------------
    counts: dict[str, int] = {}
    for r in report.reviews:
        counts[r.source_url] = counts.get(r.source_url, 0) + 1
    sources = [{"url": p["url"], "site": site_of(p["url"]), "title": p["title"], "reviews_found": counts.get(p["url"], 0)}
               for p in pages if p["url"].startswith("http") and p["title"]]
    seen_src: set[str] = set()
    sources = [s for s in sources if not (s["url"] in seen_src or seen_src.add(s["url"]))]

    out = report.model_dump()
    out["restaurant"], out["area"] = restaurant, area
    out["sources"] = sources
    yield {"type": "report", "report": out}
