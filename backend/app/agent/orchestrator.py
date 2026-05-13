"""The orchestrator.

Async generator that yields StreamEvent objects. The flow:

1. Plan queries via LLM (one call)
2. Dispatch fetchers in parallel
3. As each fetcher completes, emit a PLATFORM_COMPLETE event
4. Compute confidence score (pure Python, fast)
5. Synthesise themes and red flags via LLM (one call)
6. Emit the final VERDICT

The agentic feel comes from streaming the intermediate events to the
frontend, not from a tool-calling loop. Tool-calling loops would be
slower, less predictable, and harder to reason about.
"""

from __future__ import annotations

import asyncio
import json
from typing import AsyncIterator

from anthropic import AsyncAnthropic

from app.agent.prompts import PLANNER_SYSTEM, SYNTHESISER_SYSTEM
from app.cache.redis_cache import cache_get, cache_set
from app.config import get_settings
from app.fetchers.google import GoogleFetcher
from app.fetchers.reddit import RedditFetcher
from app.models.schemas import (
    EventType,
    PlatformResult,
    RedFlag,
    SearchRequest,
    StreamEvent,
    Theme,
    Verdict,
)
from app.scoring.confidence import score


def _cache_key(req: SearchRequest) -> str:
    return f"verdict:{req.country}:{req.business_name.lower().strip()}:{req.domain or ''}"


async def _plan(client: AsyncAnthropic, req: SearchRequest) -> dict:
    """One LLM call to disambiguate and generate platform queries."""
    settings = get_settings()
    user_msg = json.dumps({
        "business_name": req.business_name,
        "domain": req.domain,
        "country": req.country,
    })
    resp = await client.messages.create(
        model=settings.orchestrator_model,
        max_tokens=1024,
        system=PLANNER_SYSTEM,
        messages=[{"role": "user", "content": user_msg}],
    )
    text = resp.content[0].text
    # Strip any accidental code fences
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(text)


async def _synthesise(
    client: AsyncAnthropic,
    req: SearchRequest,
    platforms: list[PlatformResult],
    aggregate_rating: float,
    confidence: float,
) -> dict:
    """One LLM call to extract themes and red flags from review text."""
    settings = get_settings()
    # Trim reviews to a sample to keep context bounded
    sampled = []
    for p in platforms:
        sample_reviews = [
            {"text": r.text[:500], "rating": r.rating, "posted_at": r.posted_at.isoformat() if r.posted_at else None}
            for r in p.reviews[:25]
        ]
        sampled.append({
            "platform": p.platform,
            "rating": p.rating,
            "review_count": p.review_count,
            "sample_reviews": sample_reviews,
        })

    payload = {
        "business_name": req.business_name,
        "domain": req.domain,
        "aggregate_rating": aggregate_rating,
        "confidence": confidence,
        "platforms": sampled,
    }

    resp = await client.messages.create(
        model=settings.synthesiser_model,
        max_tokens=2048,
        system=SYNTHESISER_SYSTEM,
        messages=[{"role": "user", "content": json.dumps(payload)}],
    )
    text = resp.content[0].text
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(text)


async def orchestrate(req: SearchRequest) -> AsyncIterator[StreamEvent]:
    """Main agent loop. Yields events for SSE streaming."""
    settings = get_settings()

    # Cache check
    cached = await cache_get(_cache_key(req))
    if cached:
        verdict = Verdict(**json.loads(cached))
        yield StreamEvent(
            type=EventType.VERDICT,
            payload=verdict.model_dump(mode="json"),
            message="Served from cache.",
        )
        return

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    # 1. Plan
    yield StreamEvent(type=EventType.PLAN_START, message=f"Thinking about '{req.business_name}'...")
    try:
        plan = await _plan(client, req)
    except Exception as e:
        yield StreamEvent(type=EventType.ERROR, message=f"Planning failed: {e}")
        return

    yield StreamEvent(
        type=EventType.PLAN_COMPLETE,
        payload=plan,
        message=f"Searching as: {plan.get('canonical_name', req.business_name)}",
    )

    # 2. Dispatch fetchers in parallel
    google = GoogleFetcher()
    reddit = RedditFetcher()

    fetcher_tasks = {
        "google": asyncio.create_task(google.fetch(plan["google_query"], req.country)),
        "reddit": asyncio.create_task(reddit.fetch(plan["reddit_queries"])),
    }

    for name in fetcher_tasks:
        yield StreamEvent(type=EventType.PLATFORM_START, payload={"platform": name}, message=f"Checking {name}...")

    platforms: list[PlatformResult] = []
    for name, task in fetcher_tasks.items():
        try:
            result = await task
        except Exception as e:
            result = PlatformResult(platform=name, found=False, error=str(e))
        platforms.append(result)
        yield StreamEvent(
            type=EventType.PLATFORM_COMPLETE,
            payload=result.model_dump(mode="json"),
            message=(
                f"{name}: {result.review_count} reviews, rating {result.rating}"
                if result.found else f"{name}: not found"
            ),
        )

    # 3. Score
    yield StreamEvent(type=EventType.SCORING, message="Weighing the evidence...")
    aggregate_rating, confidence, total_reviews = score(platforms)

    # 4. Synthesise
    yield StreamEvent(type=EventType.SYNTHESISING, message="Extracting themes...")
    try:
        synthesis = await _synthesise(client, req, platforms, aggregate_rating, confidence)
    except Exception as e:
        yield StreamEvent(type=EventType.ERROR, message=f"Synthesis failed: {e}")
        return

    verdict = Verdict(
        business_name=plan.get("canonical_name", req.business_name),
        domain=req.domain,
        aggregate_rating=aggregate_rating,
        confidence=confidence,
        total_reviews=total_reviews,
        praises=[Theme(**t) for t in synthesis.get("praises", [])],
        complaints=[Theme(**t) for t in synthesis.get("complaints", [])],
        red_flags=[RedFlag(**r) for r in synthesis.get("red_flags", [])],
        platforms=platforms,
    )

    # 5. Cache and emit
    await cache_set(_cache_key(req), verdict.model_dump_json(), ttl=settings.cache_ttl_seconds)

    yield StreamEvent(
        type=EventType.VERDICT,
        payload=verdict.model_dump(mode="json"),
        message="Verdict ready.",
    )
