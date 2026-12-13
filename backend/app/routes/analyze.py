"""POST /api/analyze: runs the Live Analysis Agent and streams each step (Server-Sent Events)."""
import json
import logging

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from ..agents.analyzer import run_analysis
from ..schemas import AnalyzeRequest

router = APIRouter()
log = logging.getLogger("reviewradar.api")


@router.post("/api/analyze")
async def analyze(req: AnalyzeRequest):
    async def events():
        try:
            async for event in run_analysis(req.restaurant, req.area):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception:  # noqa: BLE001 - always end the stream with a friendly message
            log.exception("analysis crashed")
            yield f"data: {json.dumps({'type': 'error', 'message': 'Something went wrong. Please try again.'})}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
