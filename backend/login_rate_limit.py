"""Login quotas, deliberately scoped to the caller address rather than to an account alone."""
from rate_limits import RollingLimit

MAX_FAILURES = 5
WINDOW_SECONDS = 15 * 60

login_failures = RollingLimit(MAX_FAILURES, WINDOW_SECONDS)
login_requests = RollingLimit(60, 60)
registration_requests = RollingLimit(20, WINDOW_SECONDS)
