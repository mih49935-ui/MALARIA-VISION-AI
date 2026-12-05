import time
from threading import Lock

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

_attempts = {}
_lock = Lock()


def _key(email: str, source: str):
    return (str(email or "").strip().lower(), str(source or "unknown"))


def is_blocked(email: str, source: str):
    key = _key(email, source)
    now = time.monotonic()
    with _lock:
        events = [timestamp for timestamp in _attempts.get(key, []) if now - timestamp < WINDOW_SECONDS]
        _attempts[key] = events
        return len(events) >= MAX_FAILURES


def record_failure(email: str, source: str):
    key = _key(email, source)
    now = time.monotonic()
    with _lock:
        events = [timestamp for timestamp in _attempts.get(key, []) if now - timestamp < WINDOW_SECONDS]
        events.append(now)
        _attempts[key] = events
        return len(events)


def clear_failures(email: str, source: str):
    with _lock:
        _attempts.pop(_key(email, source), None)
