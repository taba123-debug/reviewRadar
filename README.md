# ReviewRadar 📡

**What Lahore is saying about your restaurant, read from live reviews across the web in about a minute.**

ReviewRadar is a free AI agent for small and mid-size restaurant and cafe owners in Lahore. Type your restaurant name and area: the agent finds your reviews across the live web with **Olostep**, reads them, and uses **Gemini** to tell you your top problems (with real quotes and source links), what customers love, and what to fix this week.

Built for the **Olostep × Dev Weekends hackathon** (Lahore, Dec 12–13 2026).

- 🌐 Live demo: `https://YOUR-APP.vercel.app` ← replace after deploying
- 🎥 Demo video: `LINK` ← replace

![ReviewRadar home screen](assets/screenshots/home.png)

## The problem
Restaurant owners in Lahore get reviews on Foodpanda, Google, food blogs, listing sites and Facebook groups. Nobody has time to read them all, so the same complaint ("cold fries", "late delivery") quietly repeats and costs orders and rating points. Most owners have no marketing team.

## What the agent does
| Step | What happens | Powered by |
|---|---|---|
| 1. **Find** | Runs 3 live web searches in parallel: general reviews, Foodpanda, food blogs | Olostep `/v1/searches` |
| 2. **Choose** | Picks the pages that are really about *this* restaurant (not a similar name or another city) | Gemini (call 1, lite model) |
| 3. **Read** | Scrapes up to 6 pages in parallel as clean markdown | Olostep `/v1/scrapes` |
| 4. **Backup** | If fewer than 2 pages are readable, asks for a sourced review summary instead | Olostep `/v1/answers` |
| 5. **Understand** | Extracts each review, groups them into themes with counts, scores sentiment, writes actions, as strict JSON | Gemini (call 2) |
| 6. **Verify** | Checks every quote really appears on its source page and drops any that don't | our code |

Every step streams to the browser over Server-Sent Events, so the owner watches the agent work instead of staring at a spinner.

### A real run

![A live report for a real Lahore restaurant](assets/screenshots/live-report.png)

Note what the agent does **not** do here: only one real customer review was found, so it says so — `1 reviews analyzed · data quality: poor`, with the reason. It reports the single quote it can prove, links to the page it came from, and stops. It does not pad the report to look impressive.

### Sample report

![The labelled sample report](assets/screenshots/sample-report.png)

A clearly labelled fictional report, reachable from the home page. It exists so the product can be demonstrated even if a free-tier quota is exhausted mid-demo — and it is labelled on screen so nobody mistakes it for real data.

## How we use Olostep

Olostep is the agent's only connection to the live web. Three endpoints, each for a different job.

### 1. Search — `POST /v1/searches`
The agent's eyes. **Three queries per run, fired in parallel**, 5 results each, then merged and de-duplicated by URL:

| Query | Why |
|---|---|
| `"<name> <area> Lahore reviews"` | the broad net: Google, TripAdvisor, listing sites |
| `"<name> Lahore foodpanda"` | Foodpanda is where Lahore delivery reviews actually live |
| `"<name> <area> Lahore food blog review"` | local food bloggers write the longest, most useful reviews |

We search rather than hardcode a site list, because a small Lahore cafe has no predictable URL — it might be reviewed on Foodpanda, a blog, a listing site, or nowhere.

### 2. Scrape — `POST /v1/scrapes` with `formats: ["markdown"]`
Reads each chosen page live, so the analysis is based on today's reviews and not a stale index. Markdown matters: it strips navigation and ads, so the page text we hand to Gemini is mostly review content, which keeps the prompt small enough for the free tier.

Limits we apply: at most **6 pages** per run, **12,000 characters** per page, all scraped in parallel. Each page's result is streamed to the UI as it lands (`Read foodpanda.pk ✓` / `Couldn't read … ✕`), so a slow page never blocks the others.

**Sites that refuse us are skipped, not retried.** Reddit returns `403` to the scraper, so `reddit.com` is on a blocklist in the agent and never takes one of the six page slots — a dead page slot is worse than a missing source.

### 3. Answers — `POST /v1/answers` with `json_format`
The safety net. If fewer than 2 pages come back readable, the agent asks Olostep Answers for a researched summary of the restaurant's reviews, requesting quotes **with the URL each came from**. Those quotes then go through the same verification as scraped ones. This is what keeps the product useful for a restaurant whose reviews sit behind sites that block scraping.

### Cost and caching
One analysis costs **3 searches + up to 6 scrapes** (+1 answers call only when needed), and exactly **2 Gemini calls**. Every Olostep and Gemini response is cached in `backend/.cache/`, keyed by a hash of the request, so analysing the same restaurant twice costs **zero credits**. Set `RR_CACHE=0` to disable.

### Error handling
`olostep.py` retries once on network errors and 5xx, and never retries `400 / 401 / 402 / 403 / 404`, where a retry only burns time. Each failure surfaces in the UI as a red step with the reason, rather than a silent gap.

Code: [`backend/app/olostep.py`](backend/app/olostep.py) (API helpers) and [`backend/app/agents/analyzer.py`](backend/app/agents/analyzer.py) (the agent).

## Why a "guided" agent
Our code fixes the order of the six steps; Gemini makes only two judgment calls (*which pages are really about this restaurant*, and *what do these reviews say*). We chose this over a free-form tool-calling loop for two reasons: the Gemini free tier allows only a few requests per minute, and a fixed number of calls is predictable on stage. The agent still degrades gracefully — if Gemini is busy, page selection falls back to keyword matching and the run continues.

**No invented reviews.** After Gemini returns the report, every quote is checked character-by-character against the text actually scraped from its source page, and any quote that is not there is dropped. An AI that fabricates customer complaints would be worse than useless to an owner.

## Architecture
```
Browser (Next.js on Vercel)  ──POST /api/analyze──▶  FastAPI backend (Render)
        ▲                                               │  Olostep: search → scrape → answers
        └──── live steps + report (Server-Sent Events) ◀┘  Gemini: pick pages → analyze (2 calls)
```
- `frontend/`: Next.js + TypeScript + Tailwind. **No secrets** — it only knows `NEXT_PUBLIC_API_URL`.
- `backend/`: Python FastAPI. Holds the agent and all API keys.
- Everything runs on free tiers: Olostep, Gemini API free tier, Vercel Hobby, Render free.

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
```

```bash
# 2. Frontend (new terminal)
cd frontend
npm install
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm run dev                        # http://localhost:3000
```

Check `http://localhost:8000/health` first — it reports whether both keys were loaded.

Offline tests (no keys, no credits): `cd backend && pip install pytest && pytest -q` → `3 passed`.

## Deploy (free)
1. **Backend on Render:** New → Blueprint → this repo (uses `render.yaml`). Fill in `OLOSTEP_API_KEY`, `GEMINI_API_KEY`, and `FRONTEND_URL` (your Vercel URL). Check `https://<your-api>.onrender.com/health`.
2. **Frontend on Vercel:** New Project → this repo → Root Directory `frontend` → env `NEXT_PUBLIC_API_URL=https://<your-api>.onrender.com` → Deploy.
3. Render's free tier sleeps when idle: open the site a minute before demoing.

## What's next
Owner dashboard with saved reviews and review trends over time, a reply agent that drafts responses in the restaurant's voice, weekly re-runs, and competitor comparison.
