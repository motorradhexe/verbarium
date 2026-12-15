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

Memory stays bounded: expired addresses are swept away at most once a
minute, and at most `max_tracked` addresses are kept. Past that, the address
whose last failure is oldest is forgotten first. Someone attacking one
address keeps it fresh with every guess, so pushing it out would take that
many failures on other addresses after the last guess.
"""

import threading
import time
from collections import OrderedDict, deque
from collections.abc import Callable

#: Seconds between sweeps of expired addresses.
SWEEP_INTERVAL = 60.0


class LoginThrottle:
    def __init__(
        self,
        max_failures: int,
        window_seconds: float,
        clock: Callable[[], float] = time.monotonic,
        max_tracked: int = 10_000,
    ) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self.max_tracked = max_tracked
        self._clock = clock
        # Ordered by last failure, oldest first.
        self._failures: OrderedDict[str, deque[float]] = OrderedDict()
        self._next_sweep = clock() + SWEEP_INTERVAL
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

    def begin_attempt(self, key: str) -> int | None:
        """Check and count an attempt in one step.

        Returns the seconds to wait if `key` is locked. Otherwise the attempt
        is counted as a failure right away, before the password is checked,
        so parallel guesses cannot all slip through between a check and a
        later count. A successful sign-in then calls `reset`.
        """
        with self._lock:
            now = self._clock()
            failures = self._prune(key, now)
            if failures is not None and len(failures) >= self.max_failures:
                return max(1, int(failures[0] + self.window_seconds - now) + 1)
            self._record(key, now)
            return None

    def record_failure(self, key: str) -> None:
        with self._lock:
            self._record(key, self._clock())

    def _record(self, key: str, now: float) -> None:
        """Count a failure for `key`; the caller holds the lock."""
        if now >= self._next_sweep:
            self._sweep(now)
        self._prune(key, now)
        self._failures.setdefault(key, deque()).append(now)
        self._failures.move_to_end(key)
        while len(self._failures) > self.max_tracked:
            self._failures.popitem(last=False)

    def _sweep(self, now: float) -> None:
        """Drop every address whose failures have all left the window."""
        cutoff = now - self.window_seconds
        # Ordered by last failure: stop at the first address still in use.
        while self._failures:
            key, failures = next(iter(self._failures.items()))
            if failures[-1] > cutoff:
                break
            del self._failures[key]
        self._next_sweep = now + SWEEP_INTERVAL

    def tracked(self) -> int:
        """How many addresses are being counted — for tests and monitoring."""
        with self._lock:
            return len(self._failures)

    def reset(self, key: str) -> None:
        """Forget the failures for `key` — after a successful sign-in."""
        with self._lock:
            self._failures.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()
