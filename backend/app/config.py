"""Loads settings from backend/.env (keys never leave the backend)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

OLOSTEP_API_KEY = os.getenv("OLOSTEP_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
GEMINI_LITE_MODEL = os.getenv("GEMINI_LITE_MODEL", GEMINI_MODEL)

# Comma-separated list of websites allowed to call this API (the frontend URL).
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
ALLOWED_ORIGINS = [u.strip().rstrip("/") for u in FRONTEND_URL.split(",") if u.strip()]

RR_CACHE = os.getenv("RR_CACHE", "1") != "0"
CACHE_DIR = BACKEND_DIR / ".cache"

MAX_PAGES = int(os.getenv("MAX_PAGES", "6"))
MAX_PAGE_CHARS = int(os.getenv("MAX_PAGE_CHARS", "12000"))
SEARCH_LIMIT = 5
