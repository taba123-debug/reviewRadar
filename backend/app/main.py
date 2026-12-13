"""ReviewRadar API. Run locally:  uvicorn app.main:app --reload   (then open http://localhost:8000/docs)"""
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .routes import analyze, dev

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

app = FastAPI(title="ReviewRadar API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_origin_regex=r"https://.*\.vercel\.app",  # Vercel preview URLs
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {
        "ok": True,
        "olostep_key": bool(config.OLOSTEP_API_KEY),
        "gemini_key": bool(config.GEMINI_API_KEY),
        "model": config.GEMINI_MODEL,
    }


app.include_router(analyze.router)
app.include_router(dev.router)
