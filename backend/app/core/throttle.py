"""Login throttling: slows password guessing against one account. → D22

Counts failed sign-ins per normalised email address in a sliding window.
Once an address reaches the limit, further attempts are refused until the
oldest failure leaves the window — correct passwords included, otherwise the
refusal would tell an attacker when they had guessed right.

Keyed by address rather than client IP: behind a reverse proxy every request
may come from the same IP, and an attacker spreading guesses over many IPs
still hits the same account. The cost is that anyone can lock an address for
one window by failing on purpose; the window is short for that reason.

State lives in this process. That covers the supported deployment, one
backend process; with several workers each counts on its own, so the
effective limit multiplies by their number.
"""

import threading
import time
from collections import deque
from collections.abc import Callable


class LoginThrottle:
    def __init__(
        self,
        max_failures: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._clock = clock
        self._failures: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float] | None:
        failures = self._failures.get(key)
        if failures is None:
            return None
        while failures and failures[0] <= now - self.window_seconds:
            failures.popleft()
        if not failures:
            del self._failures[key]
            return None
        return failures

    def retry_after(self, key: str) -> int | None:
        """Seconds until `key` may try again, or None if it may try now."""
        with self._lock:
            now = self._clock()
            failures = self._prune(key, now)
            if failures is None or len(failures) < self.max_failures:
                return None
            # The attempt that frees a slot is when the oldest failure expires.
            return max(1, int(failures[0] + self.window_seconds - now) + 1)

    def record_failure(self, key: str) -> None:
        with self._lock:
            now = self._clock()
            self._prune(key, now)
            self._failures.setdefault(key, deque()).append(now)

    def reset(self, key: str) -> None:
        """Forget the failures for `key` — after a successful sign-in."""
        with self._lock:
            self._failures.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()
