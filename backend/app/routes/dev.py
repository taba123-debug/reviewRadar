"""Small test routes to look at real Olostep and Gemini data while building."""
from fastapi import APIRouter, HTTPException

from .. import config, gemini, olostep
from ..schemas import Review
from pydantic import BaseModel

router = APIRouter(prefix="/api/dev", tags=["dev"])


class ReviewList(BaseModel):
    reviews: list[Review]


@router.get("/olostep")
async def dev_olostep(q: str = "Cafe Aylanto Gulberg Lahore reviews"):
    try:
        links = await olostep.search(q)
        first = await olostep.scrape(links[0]["url"]) if links else None
    except olostep.OlostepError as e:
        raise HTTPException(502, str(e))
    if first:
        first = {**first, "content": first["content"][:1500] + "..."}
    return {"links": links, "first_page": first}


@router.get("/gemini")
async def dev_gemini(url: str):
    try:
        page = await olostep.scrape(url)
        res = await gemini.ask_json(
            "Extract every customer review on this page. Copy text word for word. "
            f"Use '{url}' as source_url.\n\n{page['content']}",
            ReviewList, config.GEMINI_MODEL,
        )
    except (olostep.OlostepError, gemini.GeminiError) as e:
        raise HTTPException(502, str(e))
    return res
