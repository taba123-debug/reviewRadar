# CLAUDE.md: ReviewRadar (Olostep x Dev Weekends hackathon)

**ReviewRadar** is a free review analyzer for Lahore restaurants. An owner types their restaurant name + area; an AI agent finds their reviews on the live web (Olostep), understands them (Gemini), and tells them what to fix first.
Hackathon: Sat Dec 12 10:00 to Sun Dec 13 10:00 (Pakistan time). A working hosted demo beats perfection.
The developer (Tabban) is new to agentic AI: explain each new concept in 1-2 plain sentences.

## Read these first (every new session)
1. `docs/memory.md`: where we are, decisions, **Next up**. Continue from there.
2. `docs/problem.md`: customer, problem, features, scope. **Source of truth.**
3. `docs/v1-scope.md`: the ONLY features allowed until submission (feature freeze).
   `.claude/frozen.txt`: finished, locked files (code freeze, see Freeze rule).
4. `docs/plan.md`: V1 submission timeline. Do one step at a time.
5. `docs/agent-behavior.md`: how both agents work, prompts, output JSON.
6. `docs/reference.md`: Olostep + Gemini API details. Use it instead of guessing.
7. `docs/design.md`: UI layout and copy. 8. `docs/test.md`: test after every change.

## Repo layout: one repo, two apps
```
reviewradar/
├─ frontend/   Next.js + TypeScript + Tailwind website. NO keys. Calls the backend.
├─ backend/    Python + FastAPI API server. Holds the agents and ALL keys.
├─ docs/       context + memory (this folder)
└─ .claude/    freeze hook, commands
```
- **Frontend → Backend:** the website calls `NEXT_PUBLIC_API_URL` (`http://localhost:8000` locally, the Render URL in production).
- **Backend → Olostep + Gemini:** only the backend talks to Olostep and Gemini. Keys live in `backend/.env` (and Render env vars). Never in `frontend/`, never committed, never pasted in chat.

## Stack (everything free)
- **Backend:** Python 3.11+, **FastAPI** + **uvicorn**, `httpx` (async) for Olostep, **`google-genai`** for Gemini, `pydantic` for schemas, `python-dotenv` for keys. Streaming via `StreamingResponse` (Server-Sent Events). Hosted on **Render free web service** (no 60s limit; sleeps after ~15 min idle, so open `/health` before a demo).
- **Frontend:** Next.js (App Router) + TypeScript + Tailwind, hosted on **Vercel free (Hobby)**.
- **Agent brain:** Google **Gemini API free tier** (key from aistudio.google.com). Models from env `GEMINI_MODEL` (main) and `GEMINI_LITE_MODEL` (fast). Not Claude/Anthropic.
- **Live web data:** **Olostep REST API** (`https://api.olostep.com/v1`).
- **Owner space (later):** Supabase free (Postgres + Auth), called from the backend.

## Where code goes
Backend (`backend/app/`):
- `main.py`: FastAPI app, CORS for `FRONTEND_URL`, `GET /health`, includes routers.
- `config.py`: loads `.env` (keys, model names, `RR_CACHE`).
- `cache.py`: tiny JSON file cache in `backend/.cache/` (key = hash of request).
- `olostep.py`: `search()`, `scrape()`, `answers()` (async, cache + retry).
- `gemini.py`: `ask_json(prompt, schema_model, model)` (structured JSON output, retry on 429).
- `schemas.py`: pydantic models (`AnalyzeRequest`, `Report`, `Review`, ...).
- `agents/analyzer.py`: Live Analysis Agent `run_analysis(restaurant, area)` as an **async generator** that yields step events, then the report.
- `agents/replier.py`: Reply Agent `draft_reply(review, profile)` (later).
- `routes/analyze.py`: `POST /api/analyze` → streams events. `routes/dev.py`: test routes. Offline tests: `backend/tests/` (`pytest -q`, fake Olostep + Gemini).
Frontend (`frontend/`):
- `app/page.tsx`: public home (inputs, live steps, report). `app/dashboard/`: owner space (later).
- `lib/api.ts`: the only place that calls the backend. `components/`: StepsTimeline, ReportView. `lib/sample.ts`: labelled fictional sample report.

## Free-tier rules (IMPORTANT)
- Gemini free tier allows only a few requests per minute. **Max 2 Gemini calls per analysis run** (pick pages with the lite model, then ONE big analysis call). Send all page text in one call instead of one call per page.
- On Gemini 429: wait the suggested time (or 20s) and retry once; show "busy, retrying" as a step.
- **Cache everything during development** in `.cache/` (Olostep results AND Gemini results), keyed by request. Same restaurant twice = 0 credits, 0 Gemini calls. `RR_CACHE=0` turns it off.
- Olostep: keep `limit` small (5 per search), max 6 scrapes per run, truncate pages to 12k chars.

## Workflow rules
- **Plan, then build small.** Before coding, write a 3-6 line plan + files you'll touch, and wait for "go".
- **One step at a time** from `docs/plan.md`. Finish it, run it, test it (`docs/test.md`), then `/progress`.
- **Always run it.** Backend: `cd backend && uvicorn app.main:app --reload` + curl the route. Frontend: `cd frontend && npm run dev`, and `npm run build` before saying "done".
- **Real data early.** Call Olostep and Gemini for real as soon as possible.
- **Commit often** after each working step.

## Freeze rule (IMPORTANT)
- Paths in `.claude/frozen.txt` are finished and locked. Do NOT edit, rename, or delete them. A hook blocks it.
- If a new feature seems to need a change in a frozen file: STOP, explain why, ask the developer to unfreeze. Prefer adding a new file or wrapper.
- `/freeze <path>` to lock a finished step (it must build, run, and be logged in memory.md first).

## When something breaks
1. Read the full error; reproduce with the smallest command.
2. Olostep status: 401 bad key, 400 bad params (check reference.md), 402 credits, 429 rate limit, 5xx/504 retry once.
3. Gemini: 400 bad request/schema, 403 bad key, 429 free-tier limit (wait + retry), empty text = safety block or schema problem.
4. Log the raw response (first 500 chars) before blaming the prompt.
5. Stuck after 2 tries: write what you tried in memory.md → "Open problems" and propose 2 alternatives.

## Code style
Python: type hints, small async functions, pydantic models for data. Frontend: TypeScript. Small functions, clear names. Errors visible in the UI (friendly message + retry). Always show **source URLs** in the UI: it's the proof the data is live.

## Commands
`/next` where we are + next step · `/progress` update memory.md · `/freeze <path>` lock a finished step.
