"""Reddit fetcher.

Uses asyncpraw to search r/all for mentions of the business across the
provided queries. Each query is run separately and results deduped by
submission ID. We pull the submission body plus the top comments, then
treat each comment with non-trivial length as a Review (rating=None
because Reddit posts don't have a 1-5 scale).

For better signal:
- Filter by score >= 2 (drops drive-by comments)
- Filter by length >= 80 chars
- Sort by relevance, cap results per query

Docs: https://asyncpraw.readthedocs.io/
"""

from __future__ import annotations

from datetime import datetime, timezone

import asyncpraw

from app.config import get_settings
from app.fetchers.base import Fetcher
from app.models.schemas import PlatformResult, Review

MAX_RESULTS_PER_QUERY = 10
MAX_COMMENTS_PER_THREAD = 5
MIN_COMMENT_LENGTH = 80
MIN_COMMENT_SCORE = 2


class RedditFetcher(Fetcher):
    platform = "reddit"

    def __init__(self) -> None:
        self.settings = get_settings()

    async def fetch(self, queries: list[str]) -> PlatformResult:
        try:
            reddit = asyncpraw.Reddit(
                client_id=self.settings.reddit_client_id,
                client_secret=self.settings.reddit_client_secret,
                user_agent=self.settings.reddit_user_agent,
            )
        except Exception as e:
            return PlatformResult(platform="reddit", found=False, error=f"auth: {e}")

        try:
            seen_ids: set[str] = set()
            reviews: list[Review] = []
            thread_count = 0

            subreddit_all = await reddit.subreddit("all")

            for query in queries[:4]:  # safety cap
                try:
                    async for submission in subreddit_all.search(query, sort="relevance", time_filter="year", limit=MAX_RESULTS_PER_QUERY):
                        if submission.id in seen_ids:
                            continue
                        seen_ids.add(submission.id)
                        thread_count += 1

                        body = submission.selftext or submission.title
                        posted_at = datetime.fromtimestamp(submission.created_utc, tz=timezone.utc)

                        if body and len(body) >= MIN_COMMENT_LENGTH:
                            reviews.append(
                                Review(
                                    text=body[:2000],
                                    author=str(submission.author) if submission.author else None,
                                    posted_at=posted_at,
                                    source_url=f"https://reddit.com{submission.permalink}",
                                )
                            )

                        # Pull a few top comments
                        await submission.comments()
                        for comment in submission.comments[:MAX_COMMENTS_PER_THREAD]:
                            if not hasattr(comment, "body"):
                                continue
                            if len(comment.body) < MIN_COMMENT_LENGTH:
                                continue
                            if (comment.score or 0) < MIN_COMMENT_SCORE:
                                continue
                            reviews.append(
                                Review(
                                    text=comment.body[:2000],
                                    author=str(comment.author) if comment.author else None,
                                    posted_at=datetime.fromtimestamp(comment.created_utc, tz=timezone.utc),
                                    source_url=f"https://reddit.com{comment.permalink}",
                                )
                            )
                except Exception:
                    # Individual query failure shouldn't sink the whole fetch
                    continue

            await reddit.close()

            return PlatformResult(
                platform="reddit",
                found=thread_count > 0,
                rating=None,  # Reddit doesn't have numeric ratings
                review_count=len(reviews),
                reviews=reviews,
                metadata={"thread_count": thread_count, "queries_run": queries[:4]},
            )
        except Exception as e:
            try:
                await reddit.close()
            except Exception:
                pass
            return PlatformResult(platform="reddit", found=False, error=str(e))
