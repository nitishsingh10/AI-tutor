"""In-memory sliding-window rate limiter for API protection."""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Thread/async-safe single-instance sliding window rate limiter.

    Note: For multi-instance horizontal scaling, swap this behind a Redis-backed
    store; single-process deployments use this dependency-free implementation.
    """

    def __init__(self, *, enabled: bool = True) -> None:
        self._enabled = enabled
        self._buckets: dict[tuple[str, str], deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check(self, *, bucket: str, identity: str, limit_per_minute: int) -> tuple[bool, int, int]:
        """Return (allowed, remaining, retry_after_seconds)."""
        if not self._enabled or limit_per_minute <= 0:
            return True, max(limit_per_minute, 0), 0

        now = time.monotonic()
        window_start = now - 60.0
        key = (bucket, identity)

        async with self._lock:
            dq = self._buckets[key]
            while dq and dq[0] <= window_start:
                dq.popleft()
            if len(dq) >= limit_per_minute:
                retry_after = max(1, int(60.0 - (now - dq[0])) + 1)
                return False, 0, retry_after
            dq.append(now)
            remaining = max(0, limit_per_minute - len(dq))
            return True, remaining, 0
