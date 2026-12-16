"""Bounded, process-local rolling quotas for mutation endpoints."""
from collections import deque
from math import ceil
from threading import Lock
import time

from fastapi import HTTPException


class RollingLimit:
    def __init__(self, limit: int, seconds: int, max_keys: int = 4096):
        self.limit = limit
        self.seconds = seconds
        self.max_keys = max_keys
        self._by_key = {}
        self._lock = Lock()

    def reserve(self, key):
        with self._lock:
            now = time.monotonic()
            cutoff = now - self.seconds
            bucket = self._by_key.get(key)
            if bucket is None:
                if len(self._by_key) >= self.max_keys:
                    self._by_key = {item: entries for item, entries in self._by_key.items()
                                    if entries and entries[-1][0] > cutoff}
                if len(self._by_key) >= self.max_keys:
                    oldest_expiry = min(entries[-1][0] for entries in self._by_key.values())
                    return None, max(1, ceil(oldest_expiry - cutoff))
                bucket = self._by_key[key] = deque()
            while bucket and bucket[0][0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.limit:
                return None, max(1, ceil(bucket[0][0] - cutoff))
            ticket = (now, object())
            bucket.append(ticket)
            return ticket, None

    def refund(self, key, ticket):
        with self._lock:
            bucket = self._by_key.get(key)
            if bucket is not None and ticket in bucket:
                bucket.remove(ticket)
                if not bucket:
                    del self._by_key[key]

    def require(self, key):
        _, delay = self.reserve(key)
        if delay is not None:
            raise rate_exceeded(delay)


def rate_exceeded(delay):
    return HTTPException(429, "Qua nhieu yeu cau. Vui long thu lai sau.", headers={"Retry-After": str(delay)})


def request_source(request):
    # Uvicorn supplies the client address. Do not trust caller-supplied forwarding headers here.
    return request.client.host if request.client else "unknown"
