"""Abstract fetcher.

A fetcher takes platform-specific query input and returns a PlatformResult.
Fetchers MUST handle their own errors and return a PlatformResult with
found=False rather than raising, unless the error is unrecoverable.

Each fetcher has its own input signature; the orchestrator knows how to
call each one. We don't try to unify the input shape because each
platform has different query needs.
"""

from abc import ABC, abstractmethod

from app.models.schemas import PlatformResult


class Fetcher(ABC):
    """Marker base class. Each concrete fetcher defines its own fetch signature."""

    platform: str

    @abstractmethod
    async def fetch(self, *args, **kwargs) -> PlatformResult:
        ...
