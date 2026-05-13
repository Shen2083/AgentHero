"""HTTP routes. The main one is /search which streams SSE events."""

import json

from fastapi import APIRouter, Query
from sse_starlette.sse import EventSourceResponse

from app.agent.orchestrator import orchestrate
from app.models.schemas import SearchRequest

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@router.get("/search")
async def search(
    business_name: str = Query(..., min_length=1, max_length=200),
    domain: str | None = Query(None),
    country: str = Query("GB"),
) -> EventSourceResponse:
    """Stream a verdict for a business as SSE events.

    GET is used (not POST) because EventSource in the browser only does GET.
    For larger payloads use a POST + fetch-based SSE polyfill later.
    """
    request = SearchRequest(business_name=business_name, domain=domain, country=country)

    async def event_generator():
        async for event in orchestrate(request):
            yield {
                "event": event.type.value,
                "data": json.dumps({
                    "payload": event.payload,
                    "message": event.message,
                }),
            }

    return EventSourceResponse(event_generator())
