
import time
from collections import defaultdict, deque
from threading import Lock


class LoginProtection:
    MAX_ATTEMPTS = 5
    WINDOW_SECONDS = 15 * 60

    _attempts = defaultdict(deque)
    _lock = Lock()

    @classmethod
    def _cleanup(cls, identifier, now):
        attempts = cls._attempts[identifier]

        while attempts and now - attempts[0] >= cls.WINDOW_SECONDS:
            attempts.popleft()

        if not attempts:
            cls._attempts.pop(identifier, None)

    @classmethod
    def is_blocked(cls, identifier):
        now = time.monotonic()

        with cls._lock:
            cls._cleanup(identifier, now)

            return len(cls._attempts.get(identifier, ())) >= cls.MAX_ATTEMPTS

    @classmethod
    def record_failure(cls, identifier):
        now = time.monotonic()

        with cls._lock:
            cls._cleanup(identifier, now)
            cls._attempts[identifier].append(now)

    @classmethod
    def clear_failures(cls, identifier):
        with cls._lock:
            cls._attempts.pop(identifier, None)
