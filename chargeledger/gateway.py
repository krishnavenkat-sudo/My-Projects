"""A deliberately unreliable payment gateway, like the real ones on a bad day.

Failure modes:
  TIMEOUT_AFTER_COMMIT  the card WAS charged, but the response never reached us (the dangerous one)
  TIMEOUT_BEFORE_COMMIT nothing happened, the request was lost
  UNAVAILABLE           HTTP 503, try again later
  SOFT_DECLINE          e.g. insufficient funds; may succeed later
  HARD_DECLINE          e.g. stolen / closed card; never retry
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field


class Timeout(Exception):
    pass


class Unavailable(Exception):
    pass


@dataclass
class Capture:
    capture_id: str
    session_id: str
    amount: int        # paise / cents, never floats for money
    idempotency_key: str | None


@dataclass
class Gateway:
    seed: int = 3
    p_timeout_after: float = 0.04
    p_timeout_before: float = 0.03
    p_unavailable: float = 0.05
    captures: list[Capture] = field(default_factory=list)
    _by_key: dict = field(default_factory=dict)
    calls: int = 0
    day: int = 0                 # 0 = session day, 1 = next-day dunning run
    declined_retries: int = 0    # same-day retries of an already-declined card: networks fine excessive ones
    _declined: set = field(default_factory=set)

    def __post_init__(self):
        self.rng = random.Random(self.seed)

    def capture(self, session_id: str, amount: int, card: dict, idempotency_key: str | None = None) -> dict:
        self.calls += 1
        # A replayed key returns the original result and never charges twice.
        if idempotency_key and idempotency_key in self._by_key:
            return {**self._by_key[idempotency_key], "replayed": True}

        r = self.rng.random()
        if r < self.p_timeout_before:
            raise Timeout("request lost before processing")
        if r < self.p_timeout_before + self.p_unavailable:
            raise Unavailable("503")

        if session_id in self._declined and self.day == 0:
            self.declined_retries += 1
        if card["status"] == "hard_decline":
            result = {"status": "declined", "code": "HARD", "reason": "card closed"}
        elif card["status"] == "soft_decline" and not (self.day >= 1 and card["funds_next_day"]):
            result = {"status": "declined", "code": "SOFT", "reason": "insufficient funds"}
        else:
            cap = Capture(f"cap_{len(self.captures) + 1:05d}", session_id, amount, idempotency_key)
            self.captures.append(cap)
            result = {"status": "captured", "capture_id": cap.capture_id}
        if result["status"] == "declined":
            self._declined.add(session_id)
        if idempotency_key:
            self._by_key[idempotency_key] = result
        if result["status"] == "captured" and self.rng.random() < self.p_timeout_after:
            raise Timeout("charged, but the response was lost")
        return result

    def settlement_file(self) -> list[dict]:
        """What the acquirer sends at end of day: every money movement that actually happened."""
        return [{"capture_id": c.capture_id, "session_id": c.session_id, "amount": c.amount}
                for c in self.captures]
