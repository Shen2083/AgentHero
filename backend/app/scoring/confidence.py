"""Confidence scoring.

Methodology (mirrored on /methodology page):

- Aggregate rating is a weighted average across platforms that have a
  numeric rating, weighted by log10(review_count + 1).
  Reasoning: 10,000 reviews shouldn't drown out 100 reviews 100x; log
  scaling caps the weight a single platform contributes.

- Confidence is a 0 to 1 score derived from four factors, multiplied:

    volume_factor = clamp(log10(total_reviews + 1) / 4, 0, 1)
        100 reviews scores 0.5, 10000 reviews scores 1.0

    breadth_factor = (platforms_with_data / total_platforms_attempted)
        2 of 2 platforms returning data scores 1.0

    consistency_factor = 1 - clamp(rating_variance_across_platforms / 4, 0, 1)
        Platforms agreeing scores high, disagreement scores low.
        Only computed if 2+ platforms have numeric ratings.

    freshness_factor: median age of reviews. 1.0 if median is under 6 months,
        decaying to 0.3 at 36 months.

  Final confidence = volume_factor * breadth_factor * consistency_factor * freshness_factor

Everything here is intentionally simple and explainable. The
methodology page shows the same formula in English. No black-box
weighting.
"""

from __future__ import annotations

import math
import statistics
from datetime import datetime, timezone

from app.models.schemas import PlatformResult


def score(platforms: list[PlatformResult]) -> tuple[float, float, int]:
    """Return (aggregate_rating, confidence, total_reviews)."""
    rated = [p for p in platforms if p.found and p.rating is not None and p.review_count > 0]
    total_reviews = sum(p.review_count for p in platforms if p.found)

    aggregate_rating = _weighted_rating(rated)
    confidence = _confidence(platforms, rated, total_reviews)

    return round(aggregate_rating, 2), round(confidence, 3), total_reviews


def _weighted_rating(rated: list[PlatformResult]) -> float:
    if not rated:
        return 0.0
    weights = [math.log10(p.review_count + 1) for p in rated]
    total_weight = sum(weights)
    if total_weight == 0:
        return statistics.mean([p.rating for p in rated])
    return sum(p.rating * w for p, w in zip(rated, weights)) / total_weight


def _confidence(
    all_platforms: list[PlatformResult],
    rated: list[PlatformResult],
    total_reviews: int,
) -> float:
    if total_reviews == 0:
        return 0.0

    volume_factor = _clamp(math.log10(total_reviews + 1) / 4.0, 0.0, 1.0)

    attempted = len(all_platforms)
    with_data = sum(1 for p in all_platforms if p.found)
    breadth_factor = with_data / attempted if attempted else 0.0

    if len(rated) >= 2:
        variance = statistics.pvariance([p.rating for p in rated])
        consistency_factor = 1.0 - _clamp(variance / 4.0, 0.0, 1.0)
    else:
        consistency_factor = 0.7  # neutral when we can't compare

    freshness_factor = _freshness(all_platforms)

    return volume_factor * breadth_factor * consistency_factor * freshness_factor


def _freshness(platforms: list[PlatformResult]) -> float:
    ages_days = []
    now = datetime.now(timezone.utc)
    for p in platforms:
        for r in p.reviews:
            if r.posted_at:
                posted = r.posted_at if r.posted_at.tzinfo else r.posted_at.replace(tzinfo=timezone.utc)
                ages_days.append((now - posted).days)
    if not ages_days:
        return 0.7  # neutral when no timestamps

    median_age = statistics.median(ages_days)
    if median_age <= 180:
        return 1.0
    if median_age >= 1095:
        return 0.3
    # Linear decay between 6 and 36 months
    return 1.0 - 0.7 * ((median_age - 180) / (1095 - 180))


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))
