# AgentHero

A consumer trust tool. You enter a business name and a domain. An agent searches Google Reviews, Reddit, and other sources in parallel, weighs the evidence, and gives you a verdict in seconds, instead of you opening seven tabs.

## Why

Researching a business today means: open Google, check the rating. Open Trustpilot, check it again. Open Reddit, search for the brand, scroll through threads. Open the App Store if relevant. Compare. Decide.

This pain is universal and unsolved. Fakespot solved it for Amazon products. Nothing solves it for businesses generally. AgentHero is that tool.

## Shape (MVP)

Anonymous web app. No login, no payment. Paste a business name and domain, watch the agent stream through platforms, get a verdict card.

Output shape:
- Aggregate rating (weighted across platforms)
- Confidence score (how reliable that aggregate is)
- Sample size
- Top three praises (synthesised from review text)
- Top three complaints
- Red flags (review velocity spikes, suspicious wording, recent rating crash, anything algorithmically off)
- Per-platform breakdown with raw numbers
- Methodology link

## Architecture

```
                     POST /search (SSE)
User ──── React ───────────────────────► FastAPI
                                              │
                                              ▼
                                       Orchestrator
                                       (Anthropic API)
                                              │
                          ┌───────────────────┼───────────────────┐
                          ▼                   ▼                   ▼
                  Google Fetcher       Reddit Fetcher      [future fetchers]
                  (Places API)         (PRAW)              (Trustpilot, etc.)
                          │                   │                   │
                          └───────────────────┼───────────────────┘
                                              ▼
                                       Confidence Scorer
                                              │
                                              ▼
                                      Synthesiser
                                      (Anthropic API)
                                              │
                                              ▼
                                       Verdict (streamed)
```

The orchestrator is an async Python function, not a tool-calling loop. It uses the LLM for two things only: query planning and final synthesis. The fetchers themselves are deterministic. This keeps the system fast and predictable.

The "agentic feel" comes from Server-Sent Events streaming intermediate progress to the frontend. The user watches platforms light up one by one and the verdict assemble. That is the differentiator vs static rating aggregators.

## Stack

**Backend**
- FastAPI for the API layer
- SSE via `sse-starlette`
- Anthropic Python SDK (`claude-sonnet-4-5` for orchestration, `claude-haiku-4-5` for cheaper synthesis if cost matters)
- `praw` for Reddit
- `httpx` for Google Places
- Redis for 24-hour result caching
- PostgreSQL for stored verdicts (optional for MVP, helpful for analytics)

**Frontend**
- Vite + React + TypeScript + Tailwind
- Native `EventSource` API for SSE consumption
- Fraunces (display) + IBM Plex Mono (data) + IBM Plex Sans (body)

**Deployment**
- Render (Web Service for FastAPI, Redis instance, optional Postgres)
- Vercel for the React frontend

## Local setup

```bash
# Backend
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
cp ../.env.example .env  # fill in API keys
redis-server &  # or use docker
uvicorn app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

## API keys needed

- `ANTHROPIC_API_KEY`
- `GOOGLE_PLACES_API_KEY` (Google Cloud Console, enable Places API New, set billing)
- `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USER_AGENT` (script app at reddit.com/prefs/apps)

## Roadmap

**Phase 1 (this scaffold)**: Google Reviews + Reddit, SSE streaming, verdict card.

**Phase 2**: App Store + Play Store (RSS + google-play-scraper), BBB if expanding to US.

**Phase 3**: Trustpilot. Two paths: apply for partner API access, or accept scraping risk with rotating proxies. Decide based on traction.

**Phase 4**: "Find better alternatives" feature. Category detection plus Reddit-driven competitor discovery.

**Phase 5**: Chrome extension. Thin wrapper over the same API, triggers on retailer/business sites.

## Methodology (the page that earns trust)

The `/methodology` route on the frontend exposes:
- Exactly which platforms are queried and how many reviews are fetched per platform
- The confidence score formula in plain English plus Python pseudocode
- The synthesis prompt used to extract themes
- How red flags are detected
- Update cadence (24-hour cache means data may be up to a day stale)

This page is non-negotiable. A trust tool that hides its methods has no business existing.

## Things explicitly NOT in scope for v1

- User accounts
- Saved searches or watchlists
- Email alerts
- Paid tiers
- Affiliate links to "alternatives" (would destroy the product's credibility)
- Browser extension
- Mobile app

Ship the web app. Validate the pain. Then build the rest.
