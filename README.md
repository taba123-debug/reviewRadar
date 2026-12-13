# ReviewRadar 📡

**What Lahore is saying about your restaurant, read from live reviews across the web in about a minute.**

ReviewRadar is a free AI agent for small and mid-size restaurant and cafe owners in Lahore. Type your restaurant name and area: the agent finds your reviews across the live web with **Olostep**, reads them, and uses **Gemini** to tell you your top 3 problems (with real quotes and source links), what customers love, and what to fix this week.

Built for the **Olostep × Dev Weekends hackathon** (Lahore, Dec 12–13 2026).

- 🌐 Live demo: `https://YOUR-APP.vercel.app` ← replace after deploying
- 🎥 Demo video: `LINK` ← replace

## The problem
Restaurant owners in Lahore get reviews on Foodpanda, Google, Reddit, food blogs and Facebook groups. Nobody has time to read them all, so the same complaint ("cold fries", "late delivery") quietly repeats and costs orders and rating points. Most owners have no marketing team.

## What the agent does
| Step | What happens | Powered by |
|---|---|---|
| 1. **Find** | Runs 4 live web searches in parallel: general reviews, Foodpanda, Reddit, food blogs | Olostep `/v1/searches` |
| 2. **Choose** | Picks the pages that are really about *this* restaurant (not a similar name or another city) | Gemini (call 1) |
| 3. **Read** | Scrapes up to 6 pages in parallel as clean markdown | Olostep `/v1/scrapes` |
| 4. **Backup** | If fewer than 2 pages are readable, asks for a sourced review summary | Olostep `/v1/answers` |
| 5. **Understand** | Extracts each review, groups them into themes with counts, scores sentiment, writes actions, as strict JSON | Gemini (call 2) |
| 6. **Verify** | Checks every quote really appears on its source page and drops any that don't (no made-up reviews) | our code |

Every step streams live to the browser, so you can watch the agent work.

## How we use Olostep
- **Search (`POST /v1/searches`)**: the agent's eyes. 4 queries per run (`"<name> <area> Lahore reviews"`, `"<name> Lahore foodpanda"`, `"<name> Lahore reddit"`, `"<name> Lahore food blog review"`), 5 results each, merged and de-duplicated.
- **Scrape (`POST /v1/scrapes`, `formats: ["markdown"]`)**: reads each chosen review page live, so the analysis is always based on today's reviews, not stale data.
- **Answers (`POST /v1/answers` with `json_format`)**: a fallback when review sites block scraping; returns quotes with source URLs.
- Results are cached during development so repeat runs cost 0 credits.

Code: [`backend/app/olostep.py`](backend/app/olostep.py) (API helpers) and [`backend/app/agents/analyzer.py`](backend/app/agents/analyzer.py) (the agent).

## Architecture
```
Browser (Next.js on Vercel)  ──POST /api/analyze──▶  FastAPI backend (Render)
        ▲                                               │  Olostep: search → scrape → answers
        └──── live steps + report (Server-Sent Events) ◀┘  Gemini: pick pages → analyze (2 calls)
```
- `frontend/`: Next.js + TypeScript + Tailwind. No secrets.
- `backend/`: Python FastAPI. Holds the agent and all API keys.
- Everything runs on free tiers: Gemini API free tier, Vercel Hobby, Render free.

## Run it locally
You need Python 3.11+, Node 20+, an [Olostep API key](https://www.olostep.com) and a free [Gemini API key](https://aistudio.google.com).

```bash
# 1. Backend
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then put your keys in .env
uvicorn app.main:app --reload      # http://localhost:8000/docs

# 2. Frontend (new terminal)
cd frontend
npm install
cp .env.example .env.local
npm run dev                        # http://localhost:3000
```
Offline tests (no keys, no credits): `cd backend && pip install pytest && pytest -q`

## Deploy (free)
1. **Backend on Render:** New → Blueprint → this repo (uses `render.yaml`). Fill in `OLOSTEP_API_KEY`, `GEMINI_API_KEY`, and `FRONTEND_URL` (your Vercel URL). Check `https://<your-api>.onrender.com/health`.
2. **Frontend on Vercel:** New Project → this repo → Root Directory `frontend` → env `NEXT_PUBLIC_API_URL=https://<your-api>.onrender.com` → Deploy.
3. Render's free tier sleeps when idle: open the site a minute before demoing.

## What's next
Owner dashboard with saved reviews, a reply agent that drafts responses in the restaurant's voice, weekly re-runs and competitor comparison.
