"""Shared data models for AgentHero.

All inter-component data passes through these schemas. Adding a new
fetcher means adding a new PlatformName literal and ensuring the
fetcher returns a PlatformResult.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


PlatformName = Literal["google", "reddit", "trustpilot", "app_store", "play_store", "bbb"]


# ---------- Input ----------

class SearchRequest(BaseModel):
    """What the user submits from the frontend."""

    business_name: str = Field(..., min_length=1, max_length=200)
    domain: str | None = Field(None, description="Optional. e.g. 'example.com'.")
    country: str = Field("GB", description="ISO 3166-1 alpha-2. Defaults to UK.")


# ---------- Raw platform output ----------

class Review(BaseModel):
    """A single normalised review from any platform."""

    text: str
    rating: float | None = None  # not all platforms give numeric ratings (Reddit does not)
    author: str | None = None
    posted_at: datetime | None = None
    source_url: HttpUrl | None = None
    verified: bool | None = None


class PlatformResult(BaseModel):
    """What a fetcher returns for one platform."""

    platform: PlatformName
    found: bool
    rating: float | None = None  # 1.0 to 5.0 normalised
    review_count: int = 0
    reviews: list[Review] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)  # platform-specific extras
    error: str | None = None  # populated if found is False due to failure
    fetched_at: datetime = Field(default_factory=datetime.utcnow)


# ---------- Synthesis output ----------

class Theme(BaseModel):
    label: str
    description: str
    supporting_review_count: int


class RedFlag(BaseModel):
    code: str  # machine-readable, e.g. "REVIEW_VELOCITY_SPIKE"
    description: str  # human-readable
    severity: Literal["low", "medium", "high"]


class Verdict(BaseModel):
    """The final consolidated result."""

    business_name: str
    domain: str | None
    aggregate_rating: float = Field(..., ge=0, le=5)
    confidence: float = Field(..., ge=0, le=1, description="0 to 1 confidence in the aggregate")
    total_reviews: int
    praises: list[Theme]
    complaints: list[Theme]
    red_flags: list[RedFlag]
    platforms: list[PlatformResult]
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# ---------- SSE events ----------

class EventType(str, Enum):
    PLAN_START = "plan_start"
    PLAN_COMPLETE = "plan_complete"
    PLATFORM_START = "platform_start"
    PLATFORM_COMPLETE = "platform_complete"
    SCORING = "scoring"
    SYNTHESISING = "synthesising"
    VERDICT = "verdict"
    ERROR = "error"


class StreamEvent(BaseModel):
    """One SSE message. The frontend pattern-matches on `type`."""

    type: EventType
    payload: dict = Field(default_factory=dict)
    message: str | None = None  # short human-readable line for the streaming UI
