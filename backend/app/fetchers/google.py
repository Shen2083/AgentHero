"""Google Places API (New) fetcher.

Uses places:searchText to resolve a business name to a place_id, then
GET /places/{place_id} with fieldMask to retrieve rating and the top
reviews.

Places API New returns at most 5 reviews per place. If you want more
depth, swap this for a SerpAPI Google Maps Reviews call. The interface
stays the same.

Docs: https://developers.google.com/maps/documentation/places/web-service/text-search
"""

from __future__ import annotations

from datetime import datetime

import httpx

from app.config import get_settings
from app.fetchers.base import Fetcher
from app.models.schemas import PlatformResult, Review


class GoogleFetcher(Fetcher):
    platform = "google"

    def __init__(self) -> None:
        self.settings = get_settings()

    async def fetch(self, query: str, country: str = "GB") -> PlatformResult:
        async with httpx.AsyncClient(timeout=15) as client:
            try:
                place = await self._search_place(client, query, country)
            except Exception as e:
                return PlatformResult(platform="google", found=False, error=f"searchText: {e}")

            if not place:
                return PlatformResult(platform="google", found=False, error="no match")

            try:
                detail = await self._get_place_detail(client, place["id"])
            except Exception as e:
                return PlatformResult(platform="google", found=False, error=f"details: {e}")

        rating = detail.get("rating")
        review_count = detail.get("userRatingCount", 0) or 0
        raw_reviews = detail.get("reviews", []) or []

        reviews = []
        for r in raw_reviews:
            posted_at = None
            if r.get("publishTime"):
                try:
                    posted_at = datetime.fromisoformat(r["publishTime"].replace("Z", "+00:00"))
                except ValueError:
                    pass
            reviews.append(
                Review(
                    text=r.get("text", {}).get("text", "") or r.get("originalText", {}).get("text", ""),
                    rating=r.get("rating"),
                    author=r.get("authorAttribution", {}).get("displayName"),
                    posted_at=posted_at,
                )
            )

        return PlatformResult(
            platform="google",
            found=True,
            rating=rating,
            review_count=review_count,
            reviews=reviews,
            metadata={
                "place_id": place["id"],
                "display_name": detail.get("displayName", {}).get("text"),
                "formatted_address": detail.get("formattedAddress"),
            },
        )

    async def _search_place(self, client: httpx.AsyncClient, query: str, country: str) -> dict | None:
        url = f"{self.settings.google_places_endpoint}/places:searchText"
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.settings.google_places_api_key,
            "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress",
        }
        body = {
            "textQuery": query,
            "regionCode": country,
            "maxResultCount": 1,
        }
        resp = await client.post(url, headers=headers, json=body)
        resp.raise_for_status()
        data = resp.json()
        places = data.get("places", [])
        return places[0] if places else None

    async def _get_place_detail(self, client: httpx.AsyncClient, place_id: str) -> dict:
        url = f"{self.settings.google_places_endpoint}/places/{place_id}"
        headers = {
            "X-Goog-Api-Key": self.settings.google_places_api_key,
            "X-Goog-FieldMask": (
                "id,displayName,formattedAddress,rating,userRatingCount,"
                "reviews.rating,reviews.text,reviews.publishTime,reviews.authorAttribution.displayName,"
                "reviews.originalText"
            ),
        }
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        return resp.json()
